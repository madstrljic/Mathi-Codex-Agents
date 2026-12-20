"""Formale lokale Prüfung einer noch offenen GitHub-Schließung nach der Ticketprüfung.

Die Sichtung bindet Lieferdiff, Anforderungen und Quellen. Ob die Originale vom Aussteller
stammen und inhaltlich tragen und alle nötigen Prüfungen erfasst sind, klärt der Sichter.
"""

import argparse
import json
import os
import sys
from pathlib import Path
import re
import subprocess

if __package__:
    from . import tickets
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tickets


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _scope(values, key):
    _require(tickets.strings(values) and values, f"{key} fehlen, sind unklar oder doppelt")
    return set(values)


def _originale(ticket, gate):
    kind, errors, proof = ticket["proof"]
    _require(ticket["status"] == "resolved" and not ticket["wayfinding"] and not ticket["open"]
             and kind == "Abschlussbeleg" and not errors, "kein abgeschlossenes Umsetzungsticket")
    _require(isinstance(gate, dict) and gate, "Abnahme fehlt")
    basis, ziel = gate.get("basis"), gate.get("ziel")
    _require(all(isinstance(x, str) and re.fullmatch("[0-9a-f]{40}", x) for x in (basis, ziel))
             and basis != ziel and ("Stand", f"{basis}..{ziel}") in proof,
             "Basis und Ziel müssen als vollständige Commit-IDs zum Abschlussbeleg passen")
    _require(tickets.evidence(gate.get("gesichtet_von")), "Sichtung der Originale durch Name oder Rolle fehlt")
    _require(_scope(gate.get("anforderungen"), "Anforderungen") ==
             _scope(ticket.get("anforderungen"), "Ticketanforderungen"), "Anforderungen weichen ab")
    sources = set()
    for row in proof:
        if not row[0].startswith("Votum "):
            continue
        if row[1] in tickets.WAIVED:
            if row[3] == "-":
                continue
        else:
            _require(row[4] == ziel, f"{row[0]} ohne exakten Zielstand")
            _require(tickets.evidence(row[2]), f"{row[0]} ohne Aussteller")
        sources.add(row[3])
    _require(_scope(gate.get("originale"), "Originale") == sources,
             "gesichtete Originale weichen vom Abschlussbeleg ab")
    jobs = gate.get("ci")
    _require(isinstance(jobs, list) and jobs, "CI- oder lokaler Prüfbeleg fehlt")
    names = set()
    for job in jobs:
        _require(isinstance(job, dict) and tickets.evidence(job.get("name")) and job["name"].strip() not in names,
                 "CI-Prüfung fehlt oder ist doppelt")
        names.add(job["name"].strip())
        _require(job.get("stand") == ziel and job.get("status") == "bestanden" and tickets.evidence(job.get("beleg")),
                 f"CI-Prüfung {job['name']} am Ziel nicht als bestanden belegt")
    return sources


def _git_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return env


def _git(root, *args):
    # Auch unter Windows kein git.exe aus dem zu prüfenden Projekt starten.
    root = Path(root).resolve()
    name = "git.exe" if os.name == "nt" else "git"
    exe = next((p / name for p in map(Path, os.get_exec_path())
                if p.is_absolute() and os.access(p / name, os.X_OK)
                and not (p / name).resolve().is_relative_to(root)), None)
    _require(exe, "Git über absoluten PATH-Eintrag außerhalb des Projekts erforderlich")
    cmd = [exe, "--no-pager", "--no-optional-locks", "--no-replace-objects",
           "--literal-pathspecs", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
           "-C", os.fspath(root), *args]
    return subprocess.run(cmd, check=True, capture_output=True, env=_git_env(),
                          stdin=subprocess.DEVNULL, timeout=30).stdout.decode("utf-8")


def _clean(root):
    # Git überspringt solche Pfade bei status. Keine konfigurierten Clean-Filter ausführen.
    flags = _git(root, "ls-files", "-v", "-z").split("\0")
    _require(all(not f or f.startswith("H ") for f in flags),
             "Index enthält ungeprüfte Pfade (skip-worktree, assume-unchanged oder Konflikt)")
    options = []
    for key in set(_git(root, "config", "-z", "--name-only", "--list").split("\0")):
        if key.startswith("filter.") and key.endswith((".clean", ".process", ".required")):
            options.extend(["-c", key + ("=false" if key.endswith(".required") else "=")])
    changes = _git(root, *options, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                   "--ignore-submodules=none")
    _require(not changes, f"Arbeitsbaum oder Index nicht sauber: {changes.split(chr(0))[0]}")


def _regular(root, commit, paths):
    for path in paths:
        _require(not re.search(r'[\\:*?"<>|\x00-\x1f]', path) and
                 all(p and not p.endswith((".", " ")) and p.casefold() != ".git" for p in path.split("/")),
                 f"unsicherer Git-Pfad {path!r}")
    rows = _git(root, "ls-tree", "-lz", commit, "--", *sorted(paths)).split("\0")
    regular = set()
    for row in filter(None, rows):
        info, path = row.split("\t", 1)
        mode, kind, _, size = info.split()
        if mode in ("100644", "100755") and kind == "blob" and size.isdigit() and int(size) > 0:
            regular.add(path)
    _require(paths == regular, f"reguläre Git-Datei fehlt oder ist leer an {commit}: {sorted(paths - regular)}")


def _bindungen(view, side):
    """Leere ID-Listen markieren offene Zuordnungen. Genannte IDs müssen auf derselben Seite belegt sein."""
    gaps = set()
    requirements = view.get("requirements")
    _require(isinstance(requirements, dict), f"Wirkung {side} ohne Anforderungen")
    for rid, entry in requirements.items():
        _require(isinstance(entry, dict), f"Wirkung {side} mit ungültiger Anforderung {rid}")
        deps = entry.get("requires", [])
        _require(tickets.strings(deps) and set(deps) <= requirements.keys(),
                 f"Wirkung {side} mit unbelegten Voraussetzungen für {rid}: {deps}")
    for field in ("files", "symbols"):
        entries = view.get(field, {})
        _require(isinstance(entries, dict), f"Wirkung {side} mit ungültigem Feld {field}")
        for key, row in entries.items():
            if field == "symbols":
                _require(isinstance(row, dict), f"Wirkung {side} mit ungültigem Symbol {key}")
                row = row.get("ids")
            _require(tickets.strings(row), f"Wirkung {side} mit ungültigen IDs für {key}")
            if not row:
                gaps.add(f"{key} ohne Zuordnung")
            missing = [rid for rid in row if not isinstance(requirements.get(rid), dict)]
            _require(not missing, f"Wirkung {side} ohne Anforderungen für {key}: {missing}")
    return gaps


def quersuche(root, result, woerter, unter):
    """Gegenprobe ohne Index als Suchquelle. Nur Dateinamen aus den angegebenen Git-Bäumen."""
    _require(_scope(woerter, "Suchbegriffe") and all(
        len(word) <= 256 and not re.search(r"[\x00-\x1f]", word) for word in woerter), "Ungültiger Suchbegriff")
    _require(_scope(unter, "Suchpfade") and all(
        not re.search(r"[\x00-\x1f:\\]", p) and not {"", ".", "..", ".git"} & set(p.lower().split("/"))
        for p in unter), "Relative Git-Pfade angeben")
    report = {}
    for key in ("B", "I"):
        view = result[key]
        _require(isinstance(view, dict), "Vollständiger Wirkungsbericht erforderlich")
        rev = view.get("commit")
        _require(isinstance(rev, str) and re.fullmatch("[0-9a-f]{40}", rev)
                 and isinstance(view.get("files"), dict), "Vollständiger Wirkungsbericht erforderlich")
        _bindungen(view, key)
        args = [arg for word in woerter for arg in ("-e", word)]
        try:
            rows = _git(root, "grep", "--no-textconv", "--no-recurse-submodules", "-l", "-z", "-I",
                        "-F", *args, rev, "--", *unter)
        except subprocess.CalledProcessError as e:
            if e.returncode != 1 or e.stderr:
                raise
            rows = ""
        hits = [line.removeprefix(rev + ":") for line in rows.split("\0") if line]
        report[key] = {"commit": rev, "treffer": hits,
                       "offen": [f for f in hits if not view["files"].get(f)]}
    _require(any(part["treffer"] for part in report.values()), "Keine Fundstelle, Suchraum und Begriffe prüfen")
    return report


def _zustandsbericht(root, basis, ziel):
    # Nur die feste Partnerkopie im selben vertrauenswürdigen Katalog. Keine Projektsuche.
    here = Path(__file__).resolve()
    tool = here.parents[2] / "architektur/tools/zustandswirkung.py"
    _require(here.parent.parts[-3:] == ("setups", "entwicklung", "tools") and tool.is_file()
             and not any(tickets.linked(p) for p in (tool, tool.parent, tool.parent.parent)),
             "Partnerwerkzeug zustandswirkung.py fehlt oder ist verlinkt")
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", tool, basis, ziel],
                          cwd=root, env=_git_env(), capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    _require(proc.returncode in (0, 1) and proc.stdout, "Zustandswirkung nicht ausführbar")
    actual = json.loads(proc.stdout, object_pairs_hook=tickets.unique)
    _require(isinstance(actual, dict) and {"B", "I", "changed", "ids", "states", "owners", "files",
             "effects", "gaps", "reviewable"} <= actual.keys() and bool(actual["gaps"]) == bool(proc.returncode),
             "Unvollständige Ausgabe von zustandswirkung.py")
    return actual


def _befund(value):
    return (tickets.evidence(value) and value.strip().casefold() not in
            {"ja", "ok", "bestätigt", "bestanden", "veto", "gesperrt", "fehlgeschlagen", "nicht bestanden",
             "widerspruch", "ungeklärt", "unklar", "ausstehend", "keine", "n/a", "veraltet"}
            and not re.search(r"(?i)\b(kein(?:e|en)?\s+(?:Mandat|Zustimmung)|offener\s+Einwand|"
                              r"offene\s+Auflage|noch\s+offen|nicht\s+bestanden|fehlgeschlagen|"
                              r"gescheitert|failed|(?:Einwand|Auflage)\b[^.\n]*\boffen)\b", value))


def _einzelbefund(item, path, rid, repair, routes, consumers):
    details = {"alt", "neu", "begruendung", "gegenprobe"}
    if repair["kind"] == "added":
        details.add("herkunft")
    keys = details | {"B", "I", "history", "verbraucherB", "verbraucherI", "pruefpfad", "urteil"}
    _require(isinstance(item, dict) and item.keys() == keys and item["urteil"] == "bestätigt"
             and all(_befund(item[key]) for key in details)
             and all(item[key] == repair[key] for key in ("B", "I", "history"))
             and item["pruefpfad"] in routes[rid],
             f"Historische Bindung {path} an {rid}: Zustimmung, Herkunft, Folge oder Prüfbeleg fehlt")
    for side in ("B", "I"):
        findings = item["verbraucher" + side]
        _require(isinstance(findings, dict) and findings and path not in findings
                 and all(map(_befund, findings.values())),
                 f"Verbraucher {side} am Original für {path} und {rid} prüfen")
        consumers[side].update(findings)


def _reparaturen(root, report, notes, proof, receipt):
    """Ein Votum je Eigentümer. Meldungsumfang aus Git, Einzelbefunde nur aus der Quittung."""
    stand = f"{report['B']}..{report['I']}"
    links, expected, covered = {}, {}, set()
    for path, repair in report["repairs"].items():
        for rid, area in repair["owners"].items():
            expected.setdefault(area, {}).setdefault(path, set()).add(rid)
        for gap, ids in repair["gaps"].items():
            areas = {repair["owners"][rid] for rid in ids}
            note = notes.get(gap)
            _require(gap not in covered and isinstance(note, dict) and note.keys() == {"stand", "originale"}
                     and note["stand"] == stand and isinstance(note["originale"], dict)
                     and note["originale"].keys() == areas, f"Einzelbelege aller Eigentümer fehlen: {gap}")
            covered.add(gap)
            for area, link in note["originale"].items():
                _require(isinstance(link, dict) and link.keys() == {"pfad", "sha256"}
                         and link == links.setdefault(area, link), f"Widersprüchliche Originale für {area}: {gap}")

    votes = {row[0].removeprefix("Votum "): (row[2], row[3]) for row in proof
             if row[0].startswith("Votum ") and row[1] in tickets.PASSED and row[4] == report["I"]}
    roles_by_owner = {area: tickets.SUPPLEMENT + area for area in expected}
    supplements = {role for role in votes if role.startswith(tickets.SUPPLEMENT)}
    _require(receipt and set(roles_by_owner.values()) == supplements and set(tickets.AXES) <= votes.keys(),
             "Bestätigte Voten für Eigentümer und Schlussachsen fehlen")
    # Die Solution kann eine eigene Zusage prüfen und das Schlussurteil der Architektur liefern.
    for roles in (tickets.AXES, ("Standards", "Spec", *supplements)):
        _require(len({votes[role][0].casefold() for role in roles}) == len(roles),
                 "Unabhängige Prüfer für alle Mandate erforderlich")
    sources = {tickets.source_key(votes[role][1]) for role in supplements}
    _require(len(sources) == len(expected) and all(tickets.source_key(source) not in sources
             for role, (_, source) in votes.items() if role not in supplements),
             "Original zur historischen Bindung kann kein weiteres Mandat oder Schlussurteil belegen")
    _regular(root, receipt, {votes[role][1] for role in supplements})
    consumers = {"B": set(), "I": set()}
    for area, paths in expected.items():
        reviewer, source = votes[roles_by_owner[area]]
        _require(links[area]["pfad"] == source, f"Abweichende Originalquelle für {area}")
        data = _git(root, "cat-file", "blob", f"{receipt}:{source}")
        record = json.loads(data.removeprefix("\ufeff"), object_pairs_hook=tickets.unique)
        _require(isinstance(record, dict) and record.keys() == {
            "stand", "bereich", "pruefer", "mandat", "urteil", "einwaende", "auflagen", "befunde"}
            and tickets.digest(record) == links[area]["sha256"]
            and record["stand"] == stand and record["bereich"] == area and record["pruefer"] == reviewer
            and _befund(record["mandat"]) and record["urteil"] == "bestätigt"
            and record["einwaende"] == [] and record["auflagen"] == [],
            f"Originalvotum für {area} mit Stand, Mandat, Einwänden oder Auflagen prüfen")
        findings = record["befunde"]
        _require(isinstance(findings, dict) and findings.keys() == paths.keys(),
                 f"Historische Pfade im Original für {area} unvollständig oder fremd")
        for path, ids in paths.items():
            _require(isinstance(findings[path], dict) and findings[path].keys() == ids,
                     f"Historische IDs im Original für {area} zu {path} unvollständig oder fremd")
            for rid in ids:
                _einzelbefund(findings[path][rid], path, rid, report["repairs"][path], report["routes"], consumers)
    for side, paths in consumers.items():
        _regular(root, report[side], paths)
    return covered


def _abgleich_reparaturen(report, result):
    """Die Korrektur muss auch im Codebericht erkennbar sein."""
    for path, repair in report["repairs"].items():
        old, new = result["B"], result["I"]
        if repair["kind"] == "document":
            _require(old["files"].get(path) == [], f"Ungebundener Dokumentstand fehlt im Codebericht: {path}")
        else:
            _require(f"{path} Datei fehlt" in old["gaps"], f"Frühere Dateilücke fehlt im Codebericht: {path}")
        # Beim unveränderten Indexeintrag zur Neuanlage kann die Basis den Pfad
        # aus dem Codeausschnitt auslassen. Eine genannte Bindung muss immer stimmen.
        if path in old["files"] or repair["previous"] != repair["current"]:
            _require(sorted(old["files"].get(path, [])) == repair["previous"],
                     f"Frühere Dateibindungen weichen vom Codebericht ab: {path}")
        _require(f"{path} Datei fehlt" not in new["gaps"] and f"{path} ohne Zuordnung" not in new["gaps"],
                 f"Ungedeckte Zielwirkung im Codebericht: {path}")
        if repair["current"]:
            _require(sorted(new["files"].get(path, [])) == repair["current"],
                     f"Neue Dateibindung weicht vom Codebericht ab: {path}")
        else:
            _require(path not in new["files"], f"Entfall widerspricht dem Codebericht: {path}")
        for rid, owner in repair["owners"].items():
            _require(new["requirements"].get(rid, {}).get("owner") == owner
                     and (rid not in old["requirements"] or old["requirements"][rid].get("owner") == owner),
                     f"Zuständigkeit im Codebericht für {rid} prüfen")


def _zustandswirkung(root, gate, votes, proof=(), receipt=None):
    """Der Partner ermittelt auch die zulässigen Einzelsichtungen aus beiden Git-Bäumen."""
    basis, ziel = gate["basis"], gate["ziel"]
    if not any(_git(root, "ls-tree", "-z", rev, "--", "architektur/zustaende.json")
               for rev in (basis, ziel)):
        _require(not gate.get("zustandswirkung") and not gate.get("zustandsbelege"),
                 "Zustandsnachweise ohne Register an Basis oder Ziel")
        return None
    report = gate.get("zustandswirkung")
    _require(isinstance(report, dict), "Zustandsindex vorhanden, vollständige Zustandswirkung fehlt")
    _require(report.get("B") == basis and report.get("I") == ziel, "Zustandswirkung am falschen Stand")
    actual = _zustandsbericht(root, basis, ziel)
    _require(actual == report, "Zustandswirkung weicht vom vollständigen Ergebnis beider Git-Bäume ab")
    _require(actual["changed"] == sorted(gate["pfade"]), "Zustandswirkung und Lieferpfade weichen ab")
    ids = set(actual["ids"])
    missing = ids - set(gate["anforderungen"])
    _require(not missing, f"Zustandswirkung betrifft weitere Anforderungen: {sorted(missing)}")
    gaps = set(actual["gaps"])
    hard = gaps - set(actual["reviewable"])
    _require(not hard, f"Zustandswirkung klären: {sorted(hard)}")
    _require(not actual["owners"] or votes, "Zustandswirkung ohne bestätigtes Architekturvotum am Ziel")
    notes = gate.get("zustandsbelege", {})
    _require(isinstance(notes, dict) and notes.keys() == gaps,
             f"Einzelbelege zur Zustandswirkung prüfen: {sorted(gaps)}")
    covered = _reparaturen(root, actual, notes, proof, receipt) if "repairs" in actual else set()
    for gap, note in notes.items():
        if gap in covered:
            continue
        _require(isinstance(note, dict) and note.get("stand") == f"{basis}..{ziel}"
                 and tickets.evidence(note.get("mandat")) and tickets.evidence(note.get("begruendung"))
                 and (note.get("pruefer"), note.get("original")) in votes,
                 f"Einzelbeleg mit Architekturvotum, Stand, Mandat und Begründung fehlt: {gap}")
    return ids


def _wirkung(root, gate, paths, ticket=None, receipt=None):
    proof = ticket["proof"][2] if ticket else ()
    votes = {(row[2], row[3]) for row in proof if row[0] == "Votum Architektur"
             and row[1] in tickets.PASSED and row[4] == gate["ziel"]}
    state_ids = _zustandswirkung(root, gate, votes, proof, receipt)
    ids = set(state_ids or ())
    if "wirkung" not in gate:
        _require("suche" not in gate, "Quersuche ohne Wirkungsbericht")
        _require(not any(_git(root, "ls-tree", "-z", gate[key], "--", "architektur/wirkung.json")
                         for key in ("basis", "ziel")), "Wirkungsindex vorhanden, vollständige Wirkung fehlt")
        return
    result = gate["wirkung"]
    _require(isinstance(result, dict) and "error" not in result and _scope(result.get("diff"), "Wirkungspfade") == paths,
             "Wirkung und Lieferdiff weichen ab")
    gaps = []
    for key, stand in (("B", gate["basis"]), ("I", gate["ziel"])):
        view = result.get(key)
        _require(isinstance(view, dict) and view.get("commit") == stand and tickets.strings(view.get("gaps")),
                 f"Wirkung {key} unvollständig oder am falschen Stand")
        reported = set(view["gaps"]) | _bindungen(view, key)
        _require(votes or not (view.get("levels") or any(r.get("owner") for r in view["requirements"].values())),
                 f"Wirkung {key} ohne bestätigtes Architekturvotum am Ziel")
        ids.update(view["requirements"])
        # Nur die Metadatei selbst ist durch den neu berechneten Partnerbericht erklärt.
        verified = state_ids is not None and "architektur/zustaende.json" in paths
        gaps.extend(g for g in reported if not (
            verified and g == "architektur/zustaende.json ohne Zuordnung"))
    if state_ids is not None and "repairs" in gate["zustandswirkung"]:
        _abgleich_reparaturen(gate["zustandswirkung"], result)
    if "suche" in gate:
        query = gate["suche"]
        report = quersuche(root, result, query["woerter"], query["unter"])
        notes = query.get("belege", {})
        for key in ("B", "I"):
            for path in report[key]["offen"]:
                _require(tickets.evidence(notes.get(key, {}).get(path)), f"Verbraucher prüfen an {key}: {path}")
    scope = set(gate["anforderungen"])
    _require(ids <= scope, f"Wirkung betrifft weitere Anforderungen: {sorted(ids - scope)}")
    _require(not (gaps or scope - ids) or tickets.evidence(gate.get("lueckenbeleg")),
             f"Zusatzbeleg für {len(gaps)} Wirkungslücken und manuell ergänzte IDs {sorted(scope - ids)} fehlt")


def _receipt(root, ziel, head, path):
    def text(commit):
        return _git(root, "cat-file", "blob", f"{commit}:{path}").replace("\r\n", "\n").removeprefix("\ufeff")

    def checked(content):
        body = tickets.ticket_body(content)
        changed, count = re.subn(r"(?m)^([ \t]*[-*] )\[[ xX]\]", r"\1[x]", body)
        return changed + content[len(body):], count

    expected, n = re.subn(r"(?mi)^((?:\*\*)?Status:(?:\*\*)?[ \t]*)claimed([ \t]*)$",
                          r"\1resolved\2", text(ziel), count=1)
    expected, count = checked(expected)
    closed = text(head)
    after, _ = checked(closed)
    prefix = expected.rstrip("\n") + "\n"
    appendix = after.removeprefix(prefix).strip("\n")
    _require(n and after.startswith(prefix) and re.fullmatch(
        r"(?:## Comments[ \t]*\n+)?### Abschlussbeleg\b[^\n]*\n+(?:[ \t]*[-*] [^\n]+\n+)+", appendix + "\n"),
        f"Ticket {path} seit Ziel fachlich geändert oder keine reine Abschlussquittung")
    kind, errors, proof = tickets.proof(closed, count, False)
    _require(kind == "Abschlussbeleg" and not errors and proof[0][1].endswith(".." + ziel),
             f"ungültige Quittung oder anderes Ziel für {path}")
    return proof


def _check(vorhaben, nummer, ticket, gate, stand=None):
    sources = _originale(ticket, gate)
    basis, ziel = gate["basis"], gate["ziel"]
    root = vorhaben.parent.parent
    prefix = vorhaben.relative_to(root).as_posix() + "/"
    issue = ticket["path"].relative_to(root).as_posix()
    _require(vorhaben.parent.name == ".scratch" and issue.startswith(prefix + "issues/" + nummer + "-")
             and not _git(root, "rev-parse", "--show-prefix").strip(), "falsches Vorhaben oder Ticket")
    head = _git(root, "rev-parse", "--verify", "HEAD").strip()
    receipt = head if stand is None else stand
    _require(isinstance(receipt, str) and re.fullmatch("[0-9a-f]{40}", receipt), "Quittungsstand fehlt")
    for start, end in ((basis, ziel), (ziel, receipt), (receipt, head)):
        if start == end:
            continue
        _require(_git(root, "cat-file", "-t", start).strip() == "commit"
                 and _git(root, "merge-base", start, end).strip() == start,
                 f"{start} ist kein Vorfahr von {end}")
    flags = ("--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=none", "--name-only", "-z")
    paths = set(_git(root, "diff", *flags, basis, ziel, "--").split("\0")) - {""}
    _require(paths == _scope(gate.get("pfade"), "Lieferpfade"), "Lieferdiff und gesichtete Pfade weichen ab")
    _wirkung(root, gate, paths, ticket, receipt)

    # Auch zwischenzeitliche, wieder zurückgenommene Produktänderungen zählen.
    changes = _git(root, "log", "--format=", "--no-show-signature", "--diff-merges=first-parent",
                   *flags, f"{ziel}..{receipt}", "--")
    later = set(changes.split("\0")) - {""}
    issues = {p for p in later if p.startswith(prefix + "issues/")}
    _require(issue in issues, "Ticketabschluss seit Ziel fehlt")
    _regular(root, ziel, issues)
    own = sources | {issue}
    for path in issues:
        proof = _receipt(root, ziel, receipt, path)
        if path == issue:
            _require(proof == ticket["proof"][2], "Abschlussbeleg weicht vom Quittungsstand ab")
        else:
            # Weitere Quittungen an diesem Ziel erlauben. Ihre Freigabe prüft der Aufrufer separat.
            sources.update(row[3] for row in proof if row[0].startswith("Votum ") and row[3] != "-")
    for path in later - issues:
        rest = path.removeprefix(prefix)
        _require(path.startswith(prefix) and rest not in ("spec.md", "plan.json", "map.md", "pr.md") and
                 (path in sources or re.fullmatch(r"aenderung(?:/[0-9]{2,})?\.md", rest)),
                 f"Änderung nach Ziel außerhalb der Quittung: {path}")
    _regular(root, receipt, later | sources)
    if stand is None:
        _clean(root)
    else:
        # Folgearbeit darf auch denselben Produktpfad betreffen. Nur die eigene Quittung bleibt gebunden.
        paths = sorted(own)
        _require(not _git(root, "diff", "--cached", *flags, receipt, "--", *paths),
                 "Ticket oder Original im Index geändert")
        if receipt != head:
            _require(not _git(root, "log", "-1", "--format=%H", "--no-show-signature",
                              f"{receipt}..{head}", "--", *paths), "Ticket oder Original seit Quittung geändert")
    for path in own:
        file = root / path
        _require(not any(tickets.linked(p) for p in (file, *file.parents)) and file.is_file(),
                 f"Ticket oder Original im Arbeitsbaum prüfen: {path}")
        content = _git(root, "cat-file", "blob", f"{receipt}:{path}")
        _require(content.removeprefix("\ufeff").strip() and
                 file.read_bytes().replace(b"\r\n", b"\n") == content.encode().replace(b"\r\n", b"\n"),
                 f"Ticket oder Original leer oder im Arbeitsbaum geändert: {path}")
    _require(head == _git(root, "rev-parse", "--verify", "HEAD").strip(), "HEAD hat sich geändert")
    return receipt


def historisch(vorhaben, ticket, gate, stand=None):
    """Der quittierte Stand und seine Originale müssen spätere Lieferungen überdauern."""
    try:
        nummer = ticket["path"].name.partition("-")[0]
        return _check(vorhaben, nummer, ticket, gate, stand), []
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, IndexError, ValueError, AttributeError, RecursionError) as error:
        return None, [f"Quittung prüfen: {error}"]


def pruefen(vorhaben: Path, nummer: str, ticket: dict, freigabe: dict) -> list[str]:
    """Erster Sperrgrund oder leere Liste. Aufrufer prüft Tickets und ergänzt deren Anforderungs-IDs."""
    try:
        _check(vorhaben, nummer, ticket, freigabe)
    except (OSError, subprocess.SubprocessError) as error:
        return [f"lokale Git-Prüfung fehlgeschlagen: {error}"]
    except (KeyError, TypeError, IndexError, ValueError, AttributeError, RecursionError) as error:
        return [f"Lieferstand prüfen: {error}"]
    return []


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Wirkungsbericht mit unabhängiger Git-Suche ab Projektwurzel vergleichen")
    cli.add_argument("bericht", type=Path)
    cli.add_argument("--wort", action="append", required=True)
    cli.add_argument("--unter", action="append", required=True)
    args = cli.parse_args()
    try:
        _require(not _git(Path.cwd(), "rev-parse", "--show-prefix").strip(), "Projektwurzel verwenden")
        _require(not tickets.linked(args.bericht) and args.bericht.is_file(), "Regulären Bericht verwenden")
        data = json.loads(args.bericht.read_text(encoding="utf-8-sig"), object_pairs_hook=tickets.unique)
        result = quersuche(Path.cwd(), data, args.wort, args.unter)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(int(any(side["offen"] for side in result.values())))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as error:
        cli.error(str(error))
