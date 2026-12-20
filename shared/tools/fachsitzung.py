"""Lokale Zuordnung pro Git-Arbeitskopie. Start und Freigabe bleiben bei der Leitung."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
from contextlib import closing


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_NO_LAZY_FETCH"] = "1"
    result = subprocess.run(["git", "rev-parse", *args], env=env, capture_output=True)
    if result.returncode:
        raise ValueError("Git-Kontext oder Commit fehlt")
    return result.stdout.decode("utf-8").rstrip("\r\n")


def datenbank():
    top, directory = git("--show-toplevel", "--absolute-git-dir").splitlines()
    if Path(top).resolve() != Path.cwd().resolve():
        raise ValueError("An der Projektwurzel aufrufen")
    path = Path(directory) / "fachsitzungen.sqlite3"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError("Unzulässiges Register")
    return sqlite3.connect(path)


def schema(db):
    db.execute("BEGIN IMMEDIATE")
    db.execute("""CREATE TABLE IF NOT EXISTS belegung (
        nr INTEGER PRIMARY KEY, bereich TEXT NOT NULL, sitzung TEXT UNIQUE,
        auftrag TEXT UNIQUE, archiv TEXT, aktiv INTEGER DEFAULT 1,
        UNIQUE (bereich, aktiv))""")
    db.execute("""CREATE TABLE IF NOT EXISTS verlauf (
        bereich TEXT, ticket TEXT, anforderung TEXT, stand TEXT,
        sitzung TEXT, pfad TEXT, sha TEXT, status TEXT)""")


def beleg(pfad):
    root = Path.cwd().resolve()
    p = Path(pfad)
    if p.is_absolute() or p.drive or ".." in p.parts or "\\" in pfad or ":" in pfad:
        raise ValueError("Nur Projektreferenzen verwenden")
    ziel = p.resolve(strict=True)
    rel = ziel.relative_to(root)
    if not ziel.is_file() or ".git" in (x.lower() for x in rel.parts) or ziel != root / p:
        raise ValueError("Ungültiger Belegpfad")
    data = ziel.read_bytes()
    if not data.decode("utf-8-sig").strip():
        raise ValueError("Leerer Beleg")
    return {"pfad": rel.as_posix(), "sha": hashlib.sha256(data).hexdigest()}


def pruefe(ref):
    try:
        drift = beleg(ref["pfad"])["sha"] != ref["sha"]
    except (OSError, ValueError):
        drift = True
    return {**ref, "drift": drift}


def verlauf(db, a):
    rows = db.execute("""SELECT ticket,anforderung,stand,sitzung,pfad,sha,status FROM verlauf
                         WHERE bereich=? AND ticket=? AND anforderung=? ORDER BY rowid DESC""",
                      (a.bereich, a.ticket, a.anforderung))
    return [pruefe(dict(zip([c[0] for c in rows.description], row))) for row in rows]


def start(db, bereich, archiv=None):
    token = secrets.token_hex(16)
    nr = db.execute("INSERT INTO belegung(bereich,auftrag,archiv) VALUES(?,?,?)",
                    (bereich, token, json.dumps(archiv) if archiv else None)).lastrowid
    return dict(aktion="starten", auftrag=token, nr=nr)


def ausfuehren(db, a):
    schema(db)
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", a.bereich):
        raise ValueError("Kanonische Mandats-ID verwenden")
    if hasattr(a, "sitzung") and (not re.fullmatch(r"\S{1,512}", a.sitzung)
                                 or a.sitzung.casefold().startswith("reserviert:")):
        raise ValueError("Konkrete Sitzungskennung fehlt")
    if hasattr(a, "ticket") and (a.ticket is not None or a.anforderung is not None):
        if not all(re.fullmatch(r"\S+", key or "") for key in (a.ticket, a.anforderung)):
            raise ValueError("Ticket und Anforderungs-ID zusammen angeben")
    live = db.execute("SELECT nr,sitzung,auftrag,archiv FROM belegung WHERE bereich=? AND aktiv=1",
                      (a.bereich,)).fetchone()
    if a.aktion == "suche" or (a.aktion == "reserviere" and live):
        if not live:
            return dict(aktion="bestand_pruefen")
        nr, sid, _, archiv = live
        found = dict(aktion="fortsetzen" if sid else "reserviert", sitzung=sid, nr=nr)
        if archiv:
            found["uebergabe"] = pruefe(json.loads(archiv))
        if a.aktion == "suche" and (a.ticket or a.anforderung):
            found.update(kopf=git("--verify", "HEAD"), verlauf=verlauf(db, a))
        return found
    if a.aktion == "bestand" and not live:
        db.execute("INSERT INTO belegung(bereich,sitzung) VALUES(?,?)", (a.bereich, a.sitzung))
        return dict(aktion="erfasst")
    if a.aktion == "reserviere":
        return start(db, a.bereich)
    if not live:
        raise ValueError("Keine Zuordnung")
    nr, sid, token, archiv = live
    if a.aktion == "binde" and not sid and token == a.auftrag:
        if archiv and pruefe(json.loads(archiv))["drift"]:
            raise ValueError("Übergabe prüfen, Archivstand geändert")
        db.execute("UPDATE belegung SET sitzung=?,auftrag=NULL WHERE nr=?", (a.sitzung, nr))
        return dict(aktion="gebunden")
    if a.aktion == "uebergabe" and a.bisher == (sid or f"reserviert:{nr}"):
        ref = beleg(a.beleg)
        db.execute("UPDATE belegung SET aktiv=NULL,auftrag=NULL WHERE nr=?", (nr,))
        return start(db, a.bereich, ref)
    if a.aktion == "merke" and sid == a.sitzung:
        if (not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", a.stand)
                or git("--verify", a.stand + "^{commit}") != a.stand):
            raise ValueError("Vollständigen vorhandenen Git-Commit angeben")
        ref = beleg(a.beleg)
        db.execute("INSERT INTO verlauf VALUES(?,?,?,?,?,?,?,?)",
                   (a.bereich, a.ticket, a.anforderung, a.stand, sid,
                    ref["pfad"], ref["sha"], a.status))
        return dict(aktion="vermerkt")
    raise ValueError("Zuordnung prüfen, kein Start")


def argumente():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="aktion", required=True)
    for name, keys in {
        "suche": "ticket? anforderung?", "bestand": "sitzung", "reserviere": "",
        "binde": "auftrag sitzung", "uebergabe": "bisher beleg",
        "merke": "sitzung ticket anforderung stand beleg status",
    }.items():
        sub = subs.add_parser(name)
        sub.add_argument("bereich")
        for key in keys.split():
            opts = {"nargs": "?"} if key.endswith("?") else {}
            if key == "status":
                opts = {"choices": ("offen", "geklärt")}
            sub.add_argument(key.rstrip("?"), **opts)
        if name in {"reserviere", "uebergabe"}:
            sub.add_argument("--stillgelegt" if name == "uebergabe" else "--bestand-geprueft",
                             required=True, action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        args = argumente()
        with closing(datenbank()) as connection, connection:
            answer = ausfuehren(connection, args)
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(json.dumps(dict(aktion="stop", grund=str(exc))))
        sys.exit(1)
    print(json.dumps(answer))
