"""Prüft Setups, Rollenverträge, Szenarioabdeckung und gepinnte Originale. Benötigt Python ab 3.11."""

import argparse
import hashlib
import json
import os
import posixpath
import re
import stat
import subprocess
import sys
import tomllib
from graphlib import CycleError, TopologicalSorter
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def items(table, key):
    value = table.get(key, [])
    require(isinstance(value, list), f"{key} muss eine Liste sein")
    return value


def read_toml(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


# Katalogdateien neben den Originalen einer Quelle unter upstream/<quelle>/.
RESERVED = frozenset({"herkunft.toml", "zuordnung.toml", "bestand.json"})
# Bereiche unter der Katalogwurzel, in denen ein Bestand Records und eine Zuordnung lokale Bausteine nennt.
RECORDS = (("docs", "adr"),)
BLOCKS = (("shared",), ("setups",))
FOLDER, FILE, LINK = "Ordner", "Datei", "Link oder Junction"
JUNCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT, als Zahl, weil stat den Namen nur unter Windows kennt
# Wurzel, Laufwerk, Rückstrich, Platzhalter, Steuerzeichen und Namen, die auf Punkt oder Leerzeichen enden,
# also auch . und .. als Pfadteil.
UNSAFE = re.compile(r'^/|[\\:<>"|?*\x00-\x1f]|[. ](/|$)')


def blob_id(data):
    """Git-Blob-ID der Bytes, wie sie `git hash-object` ohne Umwandlung liefert."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def in_selection(path, selection):
    return any(path == entry or path.startswith(entry.rstrip("/") + "/") for entry in selection)


def kind_of(path):
    """Art eines Eintrags, ohne einem Link zu folgen. None, wenn er fehlt."""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return None
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == JUNCTION:
        return LINK
    if stat.S_ISDIR(info.st_mode):
        return FOLDER
    return FILE if stat.S_ISREG(info.st_mode) else "Sonderdatei"


def regular(base, name, message, areas=((),), optional=False):
    """Gewöhnliche Datei unter base, die Metadaten als relativen POSIX-Pfad name nennen.

    Hält mit message und Grund an, bevor die Datei gelesen wird: wenn der Pfad über Wurzel, Laufwerk oder
    Rückschritt führt, keinen der Bereiche trifft oder ein Teil ein Link, eine Junction oder eine Sonderdatei ist.
    Geprüft wird jeder Teil unterhalb von base. base selbst verantwortet der Aufrufer. Mit optional darf die
    Datei fehlen, das Ergebnis ist dann None.
    """
    def stop(reason):
        raise ValueError(f"{message} ({reason})")

    if not filled(name) or UNSAFE.search(name):
        stop("kein relativer Pfad aus gewöhnlichen Namen")
    parts = PurePosixPath(name).parts
    area = next((prefix for prefix in areas if parts[:len(prefix)] == prefix and len(parts) > len(prefix)), None)
    if area is None:
        stop("liegt nicht unter " + " oder ".join("/".join(prefix) + "/" for prefix in areas))
    path = base
    for count, part in enumerate(parts, 1):
        path = path / part
        found, wanted = kind_of(path), (FILE if count == len(parts) else FOLDER)
        if found is None and optional:
            return None
        if found != wanted:
            step = "/".join(parts[:count])
            stop(f"{step} fehlt" if found is None else f"{step}: {found} statt {wanted}")
    # Gegenprobe am aufgelösten Pfad, falls das Dateisystem einen Namen anders deutet als die Prüfung oben.
    if not path.resolve().is_relative_to(base.joinpath(*area).resolve()):
        stop("verlässt seinen Bereich")
    return path


def source_files(directory, name):
    """Reguläre Dateien der Kopie ohne die Katalogdateien. Ein Link oder eine Sonderdatei ist ein Fehler."""
    files = {}
    pending = [directory]
    while pending:
        for path in sorted(pending.pop().iterdir()):
            relative = path.relative_to(directory).as_posix()
            found = kind_of(path)
            require(found in (FOLDER, FILE), f"{name}: Link oder Sonderdatei in der Kopie: {relative}")
            if found == FOLDER:
                pending.append(path)
            elif relative not in RESERVED:
                files[relative] = path
    return files


def frontmatter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*\r?\n", text, re.S)
    return match[1] if match else ""


def user_invoked(text):
    return bool(re.search(r"(?m)^disable-model-invocation:[ \t]*true\s*$", frontmatter(text)))


def skill_calls(text, names):
    """Skillnamen der Quelle, die ein Original in einem Satz mit „Skill tool“ aufruft."""
    called = set()
    for sentence in re.findall(r"Skill tool[^.\n]*", text):
        called.update(name for name in re.findall(r"[\"`]([a-z][a-z0-9-]*)[\"`]", sentence) if name in names)
    return called


def check_source(root, directory):
    """Vergleicht eine Originalkopie mit Bestand und Zuordnung. Gibt die Zuordnung je Skillordner zurück.

    root trägt Records und lokale Bausteine, directory die Kopie. directory darf außerhalb von root liegen, etwa
    als vorab zusammengestellter Zielstand. Jeder Pfad aus den Metadaten wird vor dem Lesen an seinen Bereich
    gebunden: Records an docs/adr/, Bausteine an shared/ und setups/, Originale an die durchlaufene Kopie.
    """
    name = f"upstream/{directory.name}"
    require(kind_of(directory) == FOLDER, f"{name}: Die Originalkopie ist kein gewöhnlicher Ordner")

    def own(file, message=None):
        return regular(directory, file, message or f"{name}: {file} ist keine gewöhnliche Datei der Kopie")

    origin = read_toml(own("herkunft.toml"))
    for key in ("url", "lizenz", "lizenzdatei", "plugin"):
        require(filled(origin.get(key)), f"{name}/herkunft.toml: {key} fehlt")
    selection = items(origin, "auswahl")
    require(selection and all(filled(entry) for entry in selection), f"{name}/herkunft.toml: auswahl fehlt")
    stock_path = own("bestand.json",
                     f"{name}: bestand.json fehlt. Erzeuge ihn mit shared/tools/herkunft.py uebernehmen")
    stock = json.loads(stock_path.read_text(encoding="utf-8"))
    require(isinstance(stock, dict), f"{name}: Bestand ist kein Objekt")
    commit = stock.get("commit")
    require(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit), f"{name}: Commit im Bestand ungültig")
    require(stock.get("url") == origin["url"], f"{name}: URL in herkunft.toml und Bestand weichen voneinander ab")
    decision = stock.get("entscheidung")
    record = regular(root, decision, f"{name}: Entscheidung zum Bestand fehlt: {decision}", RECORDS)
    require(commit in record.read_text(encoding="utf-8"),
            f"{name}: {decision} nennt den Commit {commit} nicht")
    history = stock.get("verlauf")
    require(isinstance(history, list) and history and all(isinstance(step, dict) for step in history)
            and history[-1].get("commit") == commit, f"{name}: Verlauf im Bestand endet nicht am aktuellen Commit")
    # Frühere Records liest die Prüfung nicht. Nennt ein Schritt einen, liegt er dennoch gebunden unter docs/adr/.
    for step in history:
        earlier = step.get("entscheidung")
        if earlier is not None:
            regular(root, earlier, f"{name}: Entscheidung im Verlauf ungültig: {earlier}", RECORDS, optional=True)
    recorded = stock.get("dateien")
    require(isinstance(recorded, dict) and recorded, f"{name}: Bestand nennt keine Dateien")
    present = source_files(directory, name)
    findings = [f"fehlt: {path}" for path in sorted(recorded.keys() - present.keys())]
    findings += [f"nicht im Bestand: {path}" for path in sorted(present.keys() - recorded.keys())]
    findings += [f"geändert: {path}" for path in sorted(recorded.keys() & present.keys())
                 if blob_id(present[path].read_bytes()) != recorded[path].get("blob")]
    require(not findings, f"{name}: Originalkopie weicht vom Bestand ab ({'; '.join(findings)})")
    outside = sorted(path for path in recorded if not in_selection(path, selection))
    require(not outside, f"{name}: Bestand enthält Pfade außerhalb der Auswahl: {', '.join(outside)}")
    for key in ("lizenzdatei", "plugin"):
        require(origin[key] in recorded, f"{name}: {origin[key]} fehlt im Bestand")

    # Ab hier stimmen Bestand und Durchlauf überein. Plugin und SKILL.md kommen aus dem Durchlauf der Kopie,
    # nicht aus einem Pfad, den Herkunft oder Zuordnung zusammensetzen.
    plugin = json.loads(present[origin["plugin"]].read_text(encoding="utf-8"))
    documented = {posixpath.normpath(entry) for entry in plugin.get("skills", [])}
    folders = {posixpath.dirname(path) for path in recorded if posixpath.basename(path) == "SKILL.md"}
    unknown = sorted(documented - folders)
    require(not unknown, f"{name}: {origin['plugin']} nennt Skills ohne SKILL.md: {', '.join(unknown)}")
    mapping = {}
    for entry in items(read_toml(own("zuordnung.toml")), "skill"):
        path = entry.get("pfad") if isinstance(entry, dict) else None
        require(filled(path) and path not in mapping, f"{name}/zuordnung.toml: pfad fehlt oder ist doppelt: {path!r}")
        mapping[path] = entry
    gaps = [f"ohne Zuordnung: {path}" for path in sorted(folders - mapping.keys())]
    gaps += [f"ohne Original: {path}" for path in sorted(mapping.keys() - folders)]
    require(not gaps, f"{name}/zuordnung.toml: {'; '.join(gaps)}")
    for path, entry in mapping.items():
        where = f"{name}/zuordnung.toml: {path}"
        require(entry.get("dokumentiert") is (path in documented),
                f"{where}: dokumentiert widerspricht {origin['plugin']}")
        skill = present.get(f"{path}/SKILL.md")
        require(skill is not None, f"{where}: SKILL.md fehlt in der Kopie")
        text = skill.read_text(encoding="utf-8")
        require(entry.get("aufruf") == ("nutzer" if user_invoked(text) else "modell"),
                f"{where}: aufruf widerspricht dem Frontmatter")
        require(entry.get("klasse") in ("original", "anpassung", "inspiration"), f"{where}: klasse ungültig")
        require(entry.get("einsatz") in ("setup", "auf-auftrag", "ersetzt"), f"{where}: einsatz ungültig")
        require(filled(entry.get("gruppe")) and filled(entry.get("regel")), f"{where}: gruppe oder regel fehlt")
        local = entry.get("lokal")
        require((entry["klasse"] == "original") == (entry["einsatz"] != "ersetzt"),
                f"{where}: Ein ersetztes Original ist anpassung oder inspiration, ein verwendetes ist original")
        if entry["einsatz"] == "ersetzt":
            require(filled(local), f"{where}: lokal fehlt")
        if local is not None:
            regular(root, local, f"{where}: Lokaler Baustein fehlt: {local}", BLOCKS)
    return mapping


def reference(root, setup, name, section, filename=None):
    require(filled(name) and "\\" not in name, f"Ungültiger Pfad für {section}: {name!r}")
    path = PurePosixPath(name)
    for prefix in (PurePosixPath("shared", section), PurePosixPath("setups", setup, section)):
        if path.is_relative_to(prefix):
            break
    else:
        raise ValueError(f"Fremder Scope oder falscher Bausteintyp: {name}")
    require(".." not in path.parts and ":" not in name, f"Ungültiger Katalogpfad: {name}")
    if filename:
        require(path.name == filename and len(path.relative_to(prefix).parts) == 2,
                f"Erwartet {prefix}/<name>/{filename}: {name}")
    target = root / path
    require(target.resolve().is_relative_to(root / prefix) and target.is_file(),
            f"Fehlende oder außerhalb ihres Bereichs liegende Datei: {name}")
    return target


def section(content, heading):
    match = re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", content, re.M | re.S)
    return match[1] if match else ""


def checklist(path, content):
    questions = []
    for line in section(content, "Abschlussfragen").splitlines():
        if line.strip():
            item = re.fullmatch(r"[-*+]\s+(.+)", line.strip())
            require(item, f"{path}: Abschlussfragen als Liste angeben")
            questions.append(item[1])
    return questions


def check_questions(path, questions):
    require(questions, f"{path}: Abschlussfragen fehlen")
    for question in questions:
        require(question.endswith("?") and question.count("?") == 1 and question[:-1].strip(),
                f"{path}: Abschlussfrage mit Fragezeichen erwartet: {question!r}")
        require(not re.match(r"(?i)(welch\w*|wie|was|warum|wer|wann|wo)\b", question),
                f"{path}: Abschlussfrage als Ja/Nein-Frage formulieren: {question!r}")


def criteria(path):
    content = path.read_text(encoding="utf-8-sig")
    require(re.search(r"^\d+\.\s+\S", section(content, "Ablauf"), re.M), f"{path}: Ablauf fehlt")
    table = section(content, "Kriterien")
    legacy = not table
    if legacy:
        table = section(content, "Kriterien und Abschlussfragen")
    columns = ["ID", "Kriterium", "Abschlussfrage"] if legacy else ["ID", "Kriterium"]
    rows = [line.strip().strip("|").split("|") for line in table.splitlines()
            if line.strip().startswith("|")]
    require(len(rows) >= 3 and [cell.strip() for cell in rows[0]] == columns,
            f"{path}: Kriterientabelle fehlt")
    require(len(rows[1]) == len(columns) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in rows[1]),
            f"{path}: Tabellenkopf ungültig")
    ids = set()
    questions = []
    for row in rows[2:]:
        require(len(row) == len(columns), f"{path}: Erwartete Spalten: {', '.join(columns)}")
        label, effect = (cell.strip() for cell in row[:2])
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", label) and label not in ids,
                f"{path}: Ungültige oder doppelte Kriterien-ID {label!r}")
        require(effect, f"{path}: {label} braucht ein beobachtbares Kriterium")
        ids.add(label)
        if legacy:
            questions.append(row[2].strip())
    check_questions(path, questions if legacy else checklist(path, content))
    return ids


def decision_outcomes(source, content):
    outcomes = set()
    if re.search(r"^## Ausgänge[ \t]*$", content, re.M):
        for line in section(content, "Ausgänge").splitlines():
            if line.strip():
                item = re.fullmatch(r"[-*+] `([\w-]+)`\s+\S.*", line.strip())
                require(item and item[1] not in outcomes, f"{source}: Ungültiger oder doppelter Ausgang: {line}")
                outcomes.add(item[1])
        require(outcomes, f"{source}: Benannte Ausgänge fehlen")
    return outcomes


def check_skill(source, content):
    if re.search(r"^## (Ablauf|Ausgänge|Abschlussfragen)[ \t]*$", content, re.M):
        require(re.search(r"^\d+\.\s+\S", section(content, "Ablauf"), re.M), f"{source}: Ablauf fehlt")
        check_questions(source, checklist(source, content))
    return decision_outcomes(source, content)


def skill_links(root, source, step):
    prose = re.sub(r"(`+)([^\n]*?)\1", "", step)
    for link in re.finditer(r"(?<!!)\[[^\]\n]*\]\((<[^>\n]+>|[^\s()]+)(?:[ \t]+\"[^\"\n]*\")?\)", prose):
        uri = urlsplit(link[1].strip("<>"))
        path = unquote(uri.path)
        target = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        if PurePosixPath(path.replace("\\", "/")).name.casefold() == "skill.md":
            require(not uri.scheme and not uri.netloc and not path.startswith("/") and "\\" not in path,
                    f"{source}: Relativer Skill-Link erwartet: {link[1]}")
            yield target
        elif path and not (uri.scheme or uri.netloc) and target.startswith(("shared/", "setups/", "upstream/")):
            require((root / target).exists(), f"{source}: Verlinkte Katalogdatei fehlt: {target}")


def check_skill_handoffs(root, agents, skills, originals=()):
    documents = {}
    for name in [*agents, *skills]:
        content = (root / name).read_text(encoding="utf-8-sig")
        # Beispiele können selbst Überschriften und ausführbar aussehende Links enthalten.
        documents[name] = re.sub(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$", "", content)
    outcomes = {name: check_skill(name, documents[name]) for name in skills}
    graph = TopologicalSorter()
    for source, content in documents.items():
        flow = section(content, "Ablauf")
        for step in re.split(r"(?m)^\d+\.[ \t]+", flow):
            handled = set(re.findall(r"`([\w-]+)`", step))
            for target in skill_links(root, source, step):
                if target.startswith("upstream/"):
                    # Originale behalten ihre Gliederung. Ihre Rückgabe prüft der Aufrufer im Szenario.
                    require(target in originals, f"{source}: Original fehlt im aktiven Manifest: {target}")
                    continue
                require(not source.startswith("shared/") or target.startswith("shared/skills/"),
                        f"{source}: Geteilter Baustein verweist auf lokalen Skill: {target}")
                require(target in outcomes, f"{source}: Skill-Ziel fehlt im aktiven Manifest: {target}")
                missing = outcomes[target] - handled
                require(not missing, f"{source}: Ausgänge von {target} im Aufrufschritt fehlen: {', '.join(sorted(missing))}")
                graph.add(source, target)
    try:
        graph.prepare()
    except CycleError as error:
        raise ValueError("Zyklus in Skill-Übergaben: " + " -> ".join(error.args[1])) from error


def check_originals(root, data, sources):
    """Prüft die im Manifest gewählten Originale samt der Originale, die sie aufrufen."""
    originals = []
    for name in items(data, "upstream"):
        require(filled(name) and "\\" not in name and ":" not in name, f"Ungültiger Pfad für upstream: {name!r}")
        path = PurePosixPath(name)
        require(len(path.parts) >= 4 and path.parts[0] == "upstream" and path.name == "SKILL.md"
                and ".." not in path.parts, f"Erwartet upstream/<quelle>/<ordner>/SKILL.md: {name}")
        require(path.parts[1] in sources, f"Unbekannte Quelle: {name}")
        require(PurePosixPath(*path.parts[2:-1]).as_posix() in sources[path.parts[1]] and (root / name).is_file(),
                f"Original fehlt im Bestand: {name}")
        require(name not in originals, f"Doppeltes Original: {name}")
        originals.append(name)
    for name in originals:
        source = PurePosixPath(name).parts[1]
        folders = {posixpath.basename(folder): folder for folder in sources[source]}
        for called in sorted(skill_calls((root / name).read_text(encoding="utf-8"), folders)):
            target = f"upstream/{source}/{folders[called]}/SKILL.md"
            require(target in originals or sources[source][folders[called]]["einsatz"] == "ersetzt",
                    f"{name}: Aufgerufenes Original fehlt im Manifest: {target}")
    return originals


def check_partners(root, setup, data):
    partners = []
    for partner in items(data, "partners"):
        fields = ("setup", "when", "input", "output")
        require(isinstance(partner, dict) and all(filled(partner.get(key)) for key in fields),
                "Partner braucht setup, when, input und output")
        match = re.fullmatch(r"setups/([^/\\:]+)/setup\.toml", partner["setup"])
        require(match and match[1] not in (setup, "..") and (root / partner["setup"]).is_file()
                and partner["setup"] not in partners,
                f"Partner muss ein anderes vorhandenes Setup sein: {partner['setup']}")
        partners.append(partner["setup"])
    return partners


def check_setup(root, manifest, sources=None):
    setup = manifest.parent.name
    data = read_toml(manifest)
    allowed = {"purpose", "entry", "skills", "capabilities", "knowledge", "tools", "scenarios", "delegates",
               "upstream", "partners"}
    require(not data.keys() - allowed, f"Unbekannte Manifestfelder: {sorted(data.keys() - allowed)}")
    require(filled(data.get("purpose")), "Setup-Zweck fehlt")
    agents = [data.get("entry")]
    for delegate in items(data, "delegates"):
        fields = ("agent", "when", "input", "output")
        require(isinstance(delegate, dict) and all(filled(delegate.get(key)) for key in fields),
                "Unteragent braucht agent, when, input und output")
        agents.append(delegate["agent"])
    contracts = {}
    for agent in agents:
        path = reference(root, setup, agent, "agents", "AGENT.md")
        require(agent not in contracts, f"Doppelte Rolle: {agent}")
        contracts[agent] = criteria(path)
    dependencies = set(contracts)
    for section in ("skills", "capabilities", "knowledge", "tools"):
        for name in items(data, section):
            reference(root, setup, name, section, "SKILL.md" if section == "skills" else None)
            dependencies.add(name)

    originals = check_originals(root, data, sources or {})
    dependencies.update(originals)
    dependencies.update(check_partners(root, setup, data))
    check_skill_handoffs(root, contracts, items(data, "skills"), originals)
    coverage = {agent: set() for agent in contracts}
    cases = items(data, "scenarios")
    for name in cases:
        case = read_toml(reference(root, setup, name, "scenarios"))
        agent = case.get("agent")
        kind = case.get("kind")
        require(filled(agent) and agent in contracts, f"{name}: Rolle gehört nicht zum Setup")
        require(not name.startswith("shared/") or agent.startswith("shared/"),
                f"{name}: Geteiltes Szenario verweist auf eine lokale Rolle")
        require(kind in ("normal", "gegenprobe", "grenze"), f"{name}: Unbekannte Fallart")
        require(all(filled(case.get(key)) for key in ("given", "request")), f"{name}: Ausgangslage oder Auftrag fehlt")
        expected = case.get("expect")
        require(isinstance(expected, dict) and expected.keys() == contracts[agent] and
                all(filled(value) for value in expected.values()),
                f"{name}: Soll muss genau die Kriterien {', '.join(sorted(contracts[agent]))} abdecken")
        coverage[agent].add(kind)
    for agent, kinds in coverage.items():
        require({"normal", "gegenprobe"} <= kinds, f"{agent}: Normalfall oder Gegenprobe fehlt")
    return set(contracts), len(cases), dependencies.union(cases)


def check(root):
    root = root.resolve()
    setups = sorted(path for path in (root / "setups").iterdir() if path.is_dir())
    require(setups, "Keine Setups gefunden")
    used = set()
    errors = []
    sources = {}
    upstream = root / "upstream"
    require(kind_of(upstream) != LINK, "upstream ist ein Link oder eine Junction")
    copies = sorted(path for path in upstream.iterdir() if path.is_dir()) if upstream.is_dir() else []
    for directory in copies:
        try:
            sources[directory.name] = check_source(root, directory)
        except (ValueError, OSError) as error:
            errors.append(str(error))
            continue
        print(f"upstream/{directory.name}: {len(sources[directory.name])} Skillordner am Bestand")
    require(not errors, "\n".join(errors))
    dependencies = {}
    for directory in setups:
        try:
            agents, count, dependencies[directory.name] = check_setup(root, directory / "setup.toml", sources)
        except (ValueError, OSError) as error:
            errors.append(f"setups/{directory.name}: {error}")
            continue
        used.update(agents)
        print(f"{directory.name}: {len(agents)} Rolle(n), {count} Szenario-Verknüpfung(en)")
    require(not errors, "\n".join(errors))
    available = {p.relative_to(root).as_posix() for area in ("shared", "setups")
                 for p in (root / area).rglob("AGENT.md")}
    require(not available - used, f"Rollen ohne geprüftes Setup: {', '.join(sorted(available - used))}")
    chosen = {ref for refs in dependencies.values() for ref in refs if ref.startswith("upstream/")}
    for source, mapping in sources.items():
        for folder, entry in mapping.items():
            ref = f"upstream/{source}/{folder}/SKILL.md"
            require((entry["einsatz"] == "setup") == (ref in chosen),
                    f"upstream/{source}/zuordnung.toml: einsatz von {folder} widerspricht den Manifesten")
    return dependencies


def changed_paths(root, base):
    def git(*args):
        result = subprocess.run(["git", *args], cwd=root, capture_output=True)
        require(result.returncode == 0, result.stderr.decode("utf-8", errors="replace").strip())
        return result.stdout.decode("utf-8", errors="surrogateescape")

    revision = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").strip()
    tracked = git("diff", "--no-renames", "--name-only", "-z", revision, "--")
    untracked = git("ls-files", "--others", "--exclude-standard", "-z")
    return {PurePosixPath(path) for path in (tracked + untracked).split("\0") if path}


def affected(dependencies, changes):
    selected = set()
    for path in changes:
        if path.parts[0] == "setups" and len(path.parts) >= 2:
            selected.add(path.parts[1])
        elif path.parts[0] == "shared":
            matches = set()
            for setup, refs in dependencies.items():
                for ref in map(PurePosixPath, refs):
                    if path == ref or (ref.name in ("SKILL.md", "AGENT.md") and path.is_relative_to(ref.parent)):
                        matches.add(setup)
                        break
            # Eine neue oder gelöschte Hilfsdatei kann indirekt genutzt werden.
            selected.update(matches or dependencies)
        elif path.parts[0] == "upstream" and len(path.parts) >= 3:
            prefix = f"upstream/{path.parts[1]}/"
            matches = {setup for setup, refs in dependencies.items() if any(ref.startswith(prefix) for ref in refs)}
            selected.update(matches or dependencies)
        elif path.name in ("AGENTS.md", "CLAUDE.md", "README.md") and len(path.parts) == 1:
            selected.update(dependencies)
    # Ein Setup hängt auch am Manifest seines Partner-Setups.
    grown = True
    while grown:
        grown = False
        for setup, refs in dependencies.items():
            if setup not in selected and any(f"setups/{name}/setup.toml" in refs for name in selected):
                selected.add(setup)
                grown = True
    return sorted(selected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--affected", nargs="?", const="HEAD", metavar="BASIS",
                        help="betroffene Setups aus dem Git-Diff seit BASIS und neuen Dateien ausgeben")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    try:
        catalog = check(root)
        if args.affected is not None:
            selected = affected(catalog, changed_paths(root, args.affected))
            print("Betroffene Setups:", ", ".join(selected) or "keine")
    except (ValueError, OSError) as error:
        sys.exit(f"Katalogfehler: {error}")
    print("Struktur und Sollabdeckung gültig. Verhaltensläufe separat auswerten.")
