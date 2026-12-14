"""Strukturhinweise aus dem Dateibaum eines lokalen Git-Commits."""

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import subprocess
import sys


MANIFESTE = {
    "package.json", "pyproject.toml", "Cargo.toml", "go.mod", "pubspec.yaml",
    "pom.xml", "build.gradle", "build.gradle.kts", "composer.json", "Package.swift",
    "CMakeLists.txt", "Dockerfile", "Gemfile", "mix.exs",
}


def git(*args):
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0")
    # Unter Windows würde CreateProcess sonst zuerst im Zielprojekt nach git.exe suchen.
    name = "git.exe" if os.name == "nt" else "git"
    programm = next((p / name for p in map(Path, os.get_exec_path())
                     if p.is_absolute() and p != Path.cwd() and os.access(p / name, os.X_OK)), None)
    if not programm:
        raise ValueError("Git über absoluten PATH-Eintrag erforderlich.")
    return subprocess.run(
        [programm, "--no-replace-objects", "-c", "core.fsmonitor=false", *args],
        env=env, capture_output=True, check=True,
    ).stdout


def dateibaum(stand, pfad):
    form, ort = git("rev-parse", "--show-object-format", "--show-prefix").splitlines()
    if ort:
        raise ValueError("Aus der Git-Wurzel aufrufen.")
    if (len(stand) != {b"sha1": 40, b"sha256": 64}.get(form)
            or not re.fullmatch("[a-f0-9]+", stand) or git("cat-file", "-t", stand) != b"commit\n"):
        raise ValueError("Vollständige lokale Commit-ID erforderlich.")
    prefix = "" if pfad == "." else pfad + "/"
    dateien, ausgelassen = [], Counter()
    for zeile in git("ls-tree", "-r", "-z", stand).decode("utf-8").split("\0"):
        if not zeile:
            continue
        meta, name = zeile.split("\t", 1)
        if name.startswith(prefix):
            if meta.startswith("100"):
                dateien.append(name[len(prefix):])
            else:
                ausgelassen[meta.split()[0]] += 1
    if not prefix and ".agentenkatalog/manifest.lock.json" in dateien and "agentenkatalog.json" in dateien:
        produkt = [p for p in dateien if not p.startswith(".agentenkatalog/")]
        ausgelassen["agentenkatalog"] = len(dateien) - len(produkt)
        dateien = produkt
    if prefix and not dateien and not ausgelassen:
        raise ValueError("Kein belegter Ordner am angegebenen Stand.")
    return sorted(dateien), ausgelassen


def geschwister(dateien):
    # Pro Elternordner die relativen Pfade jedes Kindes vergleichen.
    eltern = defaultdict(lambda: defaultdict(set))
    for name in dateien:
        teile = name.split("/")
        for i, kind in enumerate(teile[:-1]):
            eltern["/".join(teile[:i]) or "."][kind].add("/".join(teile[i+1:]))
    for ort, kinder in eltern.items():
        if len(kinder) < 2:
            continue
        fundorte = defaultdict(list)
        for kind, inhalt in kinder.items():
            for name in inhalt:
                fundorte[name].append(kind)
        gruppen = {tuple(orte) for orte in fundorte.values() if len(orte) > 1}
        erfasst = set()
        for gruppe in sorted(gruppen, key=lambda g: (-len(g), g)):
            if erfasst.issuperset(gruppe):
                continue
            kern = set.intersection(*(kinder[k] for k in gruppe))
            passend = {k: len(kinder[k]) for k in gruppe if len(kinder[k]) <= 2 * len(kern)}
            if len(kern) >= 2 and len(passend) >= 2:
                erfasst.update(passend)
                yield {"unter": ort, "kinder": passend, "gemeinsam": sorted(kern)}


def woerter(name):
    stamm = name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    stamm = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", stamm)
    return set(re.findall(r"[^\W_\d]{3,}", stamm.casefold())) - {"test", "tests", "spec", "index"}


def kuerzen(daten, **limits):
    for feld, limit in limits.items():
        werte = daten[feld]
        if len(werte) > limit:
            daten.setdefault("weitere", {})[feld] = len(werte) - limit
            daten[feld] = dict(list(werte.items())[:limit]) if isinstance(werte, dict) else werte[:limit]


def inventar(stand, pfad, details, wortfilter=None):
    dateien, ausgelassen = dateibaum(stand, pfad)
    if wortfilter:
        dateien = [name for name in dateien if wortfilter.casefold() in woerter(name)]
    ordner, marker = Counter(), []
    familien = defaultdict(lambda: defaultdict(list))
    for name in dateien:
        *teile, blatt = name.split("/")
        ort = "/".join(teile[:2]) or "."
        ordner[ort] += 1
        if blatt in MANIFESTE or blatt.endswith((".csproj", ".fsproj", ".vcxproj")):
            marker.append(name)
        for wort in woerter(name):
            familien[wort][ort].append(name)

    def rang(wort):
        gruppe = familien[wort]
        return -len(gruppe), -sum(map(len, gruppe.values())), wort

    quer = {}
    for wort in sorted(familien, key=rang):
        gruppe = familien[wort]
        if len(gruppe) >= 2:
            belege = ([p for liste in gruppe.values() for p in liste] if details else
                      [min(liste, key=len) for liste in list(gruppe.values())[:2]])
            quer[wort] = {"anzahl": sum(map(len, gruppe.values())), "orte": len(gruppe), "belege": belege}
    muster = sorted(geschwister(dateien), key=lambda m: -len(m["kinder"]))
    bericht = {"commit": stand, "pfad": pfad, "dateien": len(dateien), "ausgelassen": ausgelassen,
               "status": "Strukturhinweise ohne fachliche Bestätigung oder Mandat",
               "ordner": dict(ordner.most_common()), "marker": marker,
               "geschwister": muster, "wortfamilien": quer}
    if wortfilter:
        bericht["wort"] = wortfilter
    if details:
        bericht["pfade"] = dateien
    else:
        kuerzen(bericht, ordner=40, marker=30, geschwister=20, wortfamilien=16)
        for gruppe in bericht["geschwister"]:
            kuerzen(gruppe, kinder=50, gemeinsam=20)
    return bericht


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit", help="volle Git-Commit-ID")
    parser.add_argument("--pfad", default=".", help="Git-Ordner ab Wurzel")
    parser.add_argument("--wort", help="nur Dateien mit diesem Wort im Dateinamen")
    parser.add_argument("--details", action="store_true", help="alle Treffer und Dateipfade")
    args = parser.parse_args()
    try:
        bericht = inventar(args.commit.lower(), args.pfad, args.details, args.wort)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    json.dump(bericht, sys.stdout, separators=(",", ":"))
    print()


if __name__ == "__main__":
    main()
