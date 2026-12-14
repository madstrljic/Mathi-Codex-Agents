"""Plant und vollzieht die Übernahme ausgewählter Setups in ein Zielprojekt und deren Update.

Benötigt Python ab 3.11 und Git. `plan` liest nur. `anwenden` und `aktualisieren` schreiben im Zielprojekt,
committen und pushen nicht. Jeder Katalogstand ist Daten, auch ein gebundenes Submodul. Ausgeführt wird nur der
Katalogcheck neben dieser gestarteten Kopie. Beschlüsse: docs/adr/0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md
und docs/adr/0012-geschuetzte-projektuebernahme.md
"""

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
from graphlib import CycleError, TopologicalSorter
from pathlib import Path, PurePosixPath

KATALOG = Path(__file__).resolve().parents[2]
ORDNER = ".agentenkatalog"
STAND = "agentenkatalog.json"
SKILLORDNER = (".claude/skills", ".agents/skills")
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
BLOCK = r"(<!-- Agentenkatalog ([^\n>]*?)Anfang -->\n.*?<!-- Agentenkatalog \2Ende -->)"
JUNCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT, als Zahl, weil stat den Namen nur unter Windows kennt


class Konflikt(ValueError):
    """Ein Befund, den der Plan nennt und der Nutzer klärt. Er hält den Plan an dieser Stelle an."""


def git(directory, *args, check=True, env=None, lokal=False, stdin=None):
    """Ruft Git auf und lässt dabei nur die Transporte HTTPS und SSH zu, mit lokal=True zusätzlich file.

    Die Liste gilt je Aufruf über GIT_ALLOW_PROTOCOL und ändert keine Konfiguration. Sie sperrt Fremdhelfer wie
    ext:: und Transporte wie git:// oder http://, die eine URL oder eine Angabe im Repository sonst auswählen
    könnte. Eine engere Vorgabe der Umgebung bleibt enger. Vertrauensanker bleibt die lokale Git-Umgebung: das
    Programm git, die Konfiguration von System, Nutzer und Projekt samt Hooks und Filtern, SSH und Zugangshelfer.
    """
    preset = os.environ.get("GIT_ALLOW_PROTOCOL")
    allowed = [name for name in ("https", "ssh", *(("file",) if lokal else ()))
               if preset is None or name in preset.split(":")]
    result = subprocess.run(["git", "-C", str(directory), *args], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", input=stdin,
                            env={**os.environ, **(env or {}), "GIT_ALLOW_PROTOCOL": ":".join(allowed),
                                 "GIT_NO_LAZY_FETCH": "1"})
    if check and result.returncode != 0:
        raise ValueError(f"git {' '.join(args[:2])}: {result.stderr.strip() or 'fehlgeschlagen'}")
    return result


def arbeitsbaum(path):
    """Ob path selbst die Wurzel eines Git-Arbeitsbaums ist. In einem bloßen Unterordner antwortet Git für das Projekt."""
    top = git(path, "rev-parse", "--show-toplevel", check=False)
    return top.returncode == 0 and os.path.samefile(top.stdout.strip(), path)


def blob(data):
    """Git-Blob-ID nach Angleichung der Zeilenenden, damit ein Checkout mit CRLF nicht als Änderung zählt."""
    data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def utf8(data, name):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise Konflikt(f"{name} ist nicht als UTF-8 lesbar.") from None


def lokale_quelle(url):
    """Ob die Quelle ein vorhandener lokaler Pfad oder eine file-URL ist. Nur dann erhält der Befehl den Transport file."""
    return Path(url).exists() or url.lower().startswith("file://")


def verweis(path):
    """Symlink oder Windows-Junction, auch wenn das Ziel fehlt."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == JUNCTION


def stufen(target):
    """Der Pfad und seine Elternpfade, von der Wurzel her."""
    parts = PurePosixPath(target).parts
    return ["/".join(parts[:count]) for count in range(1, len(parts) + 1)]


def textstub(root, target, links):
    """Versionierter Symlink auf dem Weg zu target, den der Checkout als reguläre Datei abgelegt hat, sonst None."""
    return next((name for name in stufen(target)
                 if name in links and os.path.lexists(root / name) and not verweis(root / name)), None)


def stubtext(name=""):
    return (f"Der versionierte Symlink{' ' + name if name else ''} liegt im Arbeitsbaum als reguläre Datei. "
            "Verwende einen Checkout mit funktionierenden Symlinks.")


def gesperrt(root, target, links=()):
    """Nennt, warum target unter root kein gewöhnlicher Pfad ist, sonst None.

    Jede Komponente wird vor dem ersten Lese- oder Schreibzugriff geprüft: kein Symlink, keine Junction, kein
    versionierter Symlink, den der Checkout als reguläre Datei abgelegt hat, kein Elternteil, das kein Ordner ist.
    """
    steps = stufen(target)
    if not steps or "\\" in target or ":" in target or target.startswith("/") or ".." in target.split("/"):
        return "Der Pfad ist nicht relativ zur Wurzel."
    for name in steps:
        path = root / name
        if verweis(path):
            return f"{name} ist ein Symlink oder eine Junction."
        if name in links and os.path.lexists(path):
            return stubtext("" if name == steps[-1] else name)
        if name != steps[-1] and os.path.lexists(path) and not path.is_dir():
            return f"{name} ist kein Ordner."
    return None


def projektdatei(project, target, links):
    """Bytes einer regulären Projektdatei, None wenn sie fehlt. Liest und schreibt nie über einen Verweis."""
    reason = gesperrt(project, target, links)
    path = project / target
    if reason or (os.path.lexists(path) and not path.is_file()):
        raise Konflikt(f"{target} ist keine reguläre Datei im Projekt.{' ' + reason if reason else ''}")
    return path.read_bytes() if path.exists() else None


def innen(project, path):
    """Aufgelöster Pfad, wenn er im Projekt bleibt, sonst None. Für Pfade, die das Werkzeug nur liest."""
    try:
        resolved = path.resolve()
    except (OSError, RuntimeError):
        return None
    return resolved if resolved.is_relative_to(project) else None


def katalogdatei(catalog, source, optional=False):
    """Bytes einer regulären Datei des ausgespielten Katalogstands. Vorlagen sind Daten und folgen keinem Verweis."""
    reason = gesperrt(catalog, source)
    path = catalog / source
    if not reason and optional and not os.path.lexists(path):
        return None
    if reason or not path.is_file():
        raise ValueError(f"Katalogstand: {source} ist keine reguläre Datei. {reason or ''}".strip())
    return path.read_bytes()


def entscheiden(plan, keep, key, text):
    """Ein Befund, den nur der Nutzer entscheidet: Konflikt, nach --behalten <key> ein Hinweis."""
    if key in keep:
        plan.hinweise.append(f"{text} Der Zustand bleibt auf Entscheidung.")
    else:
        plan.konflikte.append(f"{text} Kläre das im Projekt oder bestätige mit --behalten {key}.")


class Plan:
    def __init__(self):
        self.konflikte = []
        self.hinweise = []
        self.schritte = []
        self.dateien = {}     # Ziel -> (gelesene Bytes oder None, neue Bytes oder None für Rückbau)
        self.links = set()    # versionierte Symlinks des Projekts laut Index
        self.submodul = None  # (URL, Commit) einer Erstbindung
        self.wechsel = None   # (bisheriger, neuer Commit) eines Updates
        self.stand = ""       # Commit des geprüften Katalogstands
        self.symlinks = []    # Symlinks im Katalogstand
        self.check = ""       # Ausgabe des Katalogchecks

    def schreiben(self, target, before, data, step):
        self.dateien[target] = (before, data)
        self.schritte.append(step)

    def berichten(self):
        for title, lines in (("Schritte", self.schritte), ("Hinweise", self.hinweise), ("Konflikte", self.konflikte)):
            if lines:
                print(f"{title}:")
                for line in lines:
                    print(f"- {line}")
        if not (self.schritte or self.konflikte):
            print("Kein Änderungsbedarf.")


def without_blocks(text):
    return re.sub(BLOCK, "", text.replace("\r\n", "\n"), flags=re.S)


LESEAUFTRAG = re.compile(
    r" {0,3}(?:[-*+] +)?"
    r"(?i:(?:bitte )?(?:lies(?: zuerst)?|befolge)(?: die (?:anweisungen|regeln) in)?"
    r"|(?:please )?(?:read(?: and follow)?|follow)(?: the (?:instructions|rules) in)?) +"
    r"(?:`(?:\./)?CLAUDE\.md`|(?:\./)?CLAUDE\.md|\[CLAUDE\.md\]\((?:\./)?CLAUDE\.md\))"
    r"(?: first)?[.!]?[ \t]*")
IMPORT = re.compile(r"@(?:\./)?AGENTS\.md[ \t]*")


def einstiegsverweis(text, source, target, directive):
    """Der Leseauftrag braucht einen eigenen Absatz, der Import eine eigene Zeile."""
    mention = re.compile(rf"\b{re.escape(target)}\b", re.I)
    found = False
    closing = None
    lines = ["", *without_blocks(text.removeprefix("\ufeff")).splitlines(), ""]
    for i in range(1, len(lines) - 1):
        line = lines[i]
        if mention.search(line):
            context = lines[i - 1].strip() or lines[i + 1].strip()
            if closing or not directive.fullmatch(line) or (directive is LESEAUFTRAG and context):
                raise Konflikt(f"{source} erwähnt {target} ohne eindeutigen Verweis. "
                               "Kläre die gemeinsame Regeldatei vor der Übernahme.")
            found = True
        # Auch eine syntaktisch passende Zeile kann Teil eines Beispiels sein.
        if closing:
            if closing.search(line):
                closing = None
        elif fence := re.match(r"\s*(?:(?:[-*+]|\d+[.)])\s+)?(`{3,}|~{3,})", line):
            marker = fence[1]
            closing = re.compile(rf"^\s*{marker[0]}{{{len(marker)},}}\s*$")
        elif html := re.search(r"<!--|<(pre|code|script|style|textarea)\b", line, re.I):
            end = re.compile(rf"</{html[1]}\s*>" if html[1] else "-->", re.I)
            if not end.search(line, html.end()):
                closing = end
    return found


def rule_file(project, plan):
    """Bestimmt die gemeinsame Regeldatei nach der Tabelle der README.

    Gibt den Pfad der Regeldatei und den Pfad der Datei zurück, der der Import fehlt. Ein Einstiegs-Symlink
    bleibt erhalten. Gelesen und geschrieben wird sein reguläres Ziel im Projekt.
    """
    found, problems = {}, []
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = project / name
        if verweis(path):
            target = innen(project, path)
            inside = target.relative_to(project).as_posix() if target else ""
            if (not inside or not target.is_file()
                    or {".git", ORDNER} & {part.casefold() for part in inside.split("/")}):
                problems.append(f"{name}: Das Ziel des Symlinks fehlt oder liegt außerhalb des Projekts.")
            else:
                found[name] = inside
        elif name in plan.links and os.path.lexists(path):
            problems.append(f"{name}: {stubtext()}")
        elif path.is_file():
            found[name] = name
        elif os.path.lexists(path):
            problems.append(f"{name} ist keine Datei.")
    if problems:
        plan.konflikte += problems
        return None, None
    texts = {name: utf8(projektdatei(project, inside, plan.links), inside) for name, inside in found.items()}
    agents, claude = found.get("AGENTS.md"), found.get("CLAUDE.md")
    if agents and claude and (project / agents).samefile(project / claude):
        return agents, None
    imports = claude and einstiegsverweis(texts["CLAUDE.md"], "CLAUDE.md", "AGENTS.md", IMPORT)
    refers = agents and einstiegsverweis(texts["AGENTS.md"], "AGENTS.md", "CLAUDE.md", LESEAUFTRAG)
    if refers and imports:
        raise Konflikt("AGENTS.md und CLAUDE.md verweisen aufeinander. Kläre den Zyklus vor der Übernahme.")
    if refers and not claude:
        raise Konflikt("AGENTS.md verweist auf CLAUDE.md, die Datei fehlt.")
    if refers:
        return claude, None
    return agents or "AGENTS.md", None if imports else claude or "CLAUDE.md"


def template_block(catalog, name):
    data = katalogdatei(catalog, f"setups/{name}/knowledge/projekteinstieg.md", optional=True)
    if data is None:
        return None
    blocks = re.findall(BLOCK, data.decode("utf-8").replace("\r\n", "\n"), re.S)
    if len(blocks) != 1:
        raise ValueError(f"setups/{name}/knowledge/projekteinstieg.md: genau ein markierter Block erwartet")
    block, title = blocks[0]
    return block, f"<!-- Agentenkatalog {title}Anfang -->", f"<!-- Agentenkatalog {title}Ende -->"


def place_block(content, rule, name, template, recorded, keep, replace, plan):
    """Setzt den Block eines Setups ein. Text außerhalb der Marker bleibt bytegleich."""
    block, start, end = template
    key = f"block:{name}"
    template_id = blob(block.encode("utf-8"))
    newline = "\r\n" if "\r\n" in content else "\n"
    inserted = block.replace("\n", newline)
    starts, ends = content.count(start), content.count(end)
    if (starts, ends) == (0, 0):
        gap = "" if not content or content.endswith(newline * 2) else newline if content.endswith(newline) else newline * 2
        plan.schritte.append(f"Block {name} in {rule} ergänzen")
        return content + gap + inserted + newline, template_id
    first, last = content.find(start), content.find(end)
    if (starts, ends) != (1, 1) or last < first:
        plan.konflikte.append(f"{rule}: Die Marker des Blocks {name} stehen mehrfach, unvollständig oder verdreht.")
        return content, recorded
    current_id = blob(content[first:last + len(end)].encode("utf-8"))
    if current_id == template_id:
        return content, template_id
    if recorded == template_id and key not in replace:
        plan.hinweise.append(f"Block {name} in {rule} ist im Projekt angepasst, die Vorlage ist unverändert. Er bleibt.")
        return content, template_id
    if current_id == recorded or key in replace:
        plan.schritte.append(f"Block {name} in {rule} durch die neue Vorlage ersetzen")
        return content[:first] + inserted + content[last + len(end):], template_id
    if key in keep:
        plan.hinweise.append(f"Block {name} in {rule}: Die Fassung des Projekts bleibt auf Entscheidung.")
        return content, template_id
    plan.konflikte.append(f"Block {name} in {rule} weicht von der Vorlage ab und ist dem Werkzeug in dieser Fassung "
                          f"nicht bekannt. Entscheide mit --behalten {key} oder --ersetzen {key}.")
    return content, recorded


def projektziel(target):
    """Ob ein Ziel aus einer Katalogvorlage ein zulässiger Projektpfad ist. Die Vorlage ist Daten.

    Ausgeschlossen sind das Git-Verzeichnis in jeder Schreibweise, die Windows oder macOS gleichsetzt, der
    Katalogordner und die Dateien, die das Werkzeug selbst führt.
    """
    if not isinstance(target, str) or not re.fullmatch(r"[\w.-]+(/[\w.-]+)*", target):
        return False
    parts = [part.casefold().rstrip(".") for part in target.split("/")]
    return not ({"", ".git", ORDNER} & set(parts) or any(re.fullmatch(r"git~\d+", part) for part in parts)
                or target.casefold() in (STAND, ".gitmodules", "agents.md", "claude.md"))


def project_files(catalog, name):
    """Liest Vorlagen und Arbeitsordner eines Setups aus knowledge/projektdateien.toml."""
    where = f"setups/{name}/knowledge/projektdateien.toml"
    data = katalogdatei(catalog, where, optional=True)
    if data is None:
        return [], []
    table = tomllib.loads(data.decode("utf-8"))
    files = []
    for entry in table.get("datei", []):
        target, source = (entry.get("ziel"), entry.get("vorlage")) if isinstance(entry, dict) else (None, None)
        if (not projektziel(target) or not isinstance(source, str) or gesperrt(catalog, source)
                or not (catalog / source).is_file()):
            raise ValueError(f"{where}: ungültiger Eintrag {entry!r}")
        files.append((target, source))
    folders = table.get("arbeitsordner", [])
    return files, [folder for folder in folders if isinstance(folder, str)] if isinstance(folders, list) else []


def place_file(project, target, data, recorded, keep, replace, plan):
    """Drei-Wege-Abgleich einer Projektdatei mit ihrer Vorlage. Gibt die Blob-ID der gesehenen Vorlage zurück."""
    template_id = blob(data)
    try:
        current = projektdatei(project, target, plan.links)
    except Konflikt as conflict:
        plan.konflikte.append(str(conflict))
        return recorded
    if current is None:
        if recorded and target not in replace:
            plan.hinweise.append(f"{target} wurde im Projekt entfernt und bleibt entfernt.")
            return template_id
        plan.schreiben(target, None, data, f"{target} aus der Vorlage anlegen")
        return template_id
    current_id = blob(current)
    if current_id == template_id or (recorded == template_id and target not in replace):
        return template_id
    if current_id == recorded or target in replace:
        plan.schreiben(target, current, data, f"{target} durch die neue Vorlage ersetzen")
        return template_id
    if target in keep:
        plan.hinweise.append(f"{target}: Die Fassung des Projekts bleibt auf Entscheidung.")
        return template_id
    plan.konflikte.append(f"{target} existiert und weicht von der Vorlage ab. "
                          f"Entscheide mit --behalten {target} oder --ersetzen {target}.")
    return recorded


def pins(catalog):
    """Bestand je gepinnter Quelle unter upstream/ im Katalogstand."""
    base = catalog / "upstream"
    if verweis(base):
        raise ValueError("Katalogstand: upstream ist ein Symlink oder eine Junction.")
    stocks = {}
    for name in sorted(os.listdir(base)) if base.is_dir() else []:
        data = katalogdatei(catalog, f"upstream/{name}/bestand.json", optional=True) if (base / name).is_dir() else None
        if data is not None:
            stocks[name] = json.loads(data.decode("utf-8"))
    return stocks


def skill_copies(project, stocks, keep, plan):
    """Meldet Skillkopien in den Skillordnern der Werkzeuge, die wie ein gepinntes Original heißen."""
    known = {}
    for stock in stocks.values():
        for path, entry in stock.get("dateien", {}).items():
            parts = PurePosixPath(path).parts
            if len(parts) >= 2 and parts[-1] == "SKILL.md":
                known.setdefault(parts[-2], set()).add(entry.get("blob"))
    for folder in SKILLORDNER:
        base = innen(project, project / folder)
        if textstub(project, folder, plan.links):
            plan.konflikte.append(f"{folder}: {stubtext(textstub(project, folder, plan.links))}")
            continue
        if base is None:
            entscheiden(plan, keep, folder, f"{folder} verweist aus dem Projekt und wird nicht gelesen. "
                                            "Gleichnamige Skillkopien dort sind ungeprüft.")
            continue
        for name in sorted(os.listdir(base)) if base.is_dir() else []:
            if name not in known:
                continue
            target = f"{folder}/{name}/SKILL.md"
            skill = innen(project, base / name / "SKILL.md")
            if textstub(project, target, plan.links):
                plan.konflikte.append(f"{target}: {stubtext(textstub(project, target, plan.links))}")
            elif skill is None:
                entscheiden(plan, keep, target, f"{target} verweist aus dem Projekt und wird nicht gelesen. "
                                                "Die gleichnamige Skillkopie ist ungeprüft.")
            elif not skill.is_file():
                continue
            elif blob(skill.read_bytes()) in known[name] or target in keep:
                plan.hinweise.append(f"{target}: gleichnamige Skillkopie. Das Werkzeug des Projekts lädt sie "
                                     "unabhängig vom Katalog.")
            else:
                plan.konflikte.append(f"{target}: Die gleichnamige Skillkopie weicht vom gepinnten Original ab. "
                                      f"Entferne sie im Projekt oder bestätige mit --behalten {target}.")


def git_quelle(value):
    """Vergleichsform einer Git-Quelle: Host und Pfad ohne Schema, Anmeldung, Endung .git und Großschreibung."""
    text = re.sub(r"^[a-z+]+://", "", str(value).strip().lower())
    return text.split("@")[-1].replace(":", "/").rstrip("/").removesuffix(".git")


def plugins(project, catalog, stocks, keep, plan):
    """Meldet in den Claude-Code-Settings des Projekts aktivierte Plugins, die eine gepinnte Quelle doppelt laden.

    Gelesen werden nur die beiden Settings-Dateien im Projekt, keine Konfiguration des Nutzers oder Rechners.
    Die lokale Datei überschreibt die versionierte je Eintrag. Die Quelle erkennt das Werkzeug am Pluginnamen
    aus dem gepinnten Pluginmanifest. Fremd ist ein anderer Name oder ein Marktplatz, den die Settings des
    Projekts selbst mit einer anderen Git-Quelle als der Pin-URL führen.
    """
    pinned = {}
    for source in stocks:
        origin = tomllib.loads(katalogdatei(catalog, f"upstream/{source}/herkunft.toml").decode("utf-8"))
        manifest = json.loads(katalogdatei(catalog, f"upstream/{source}/{origin.get('plugin')}").decode("utf-8"))
        if isinstance(manifest, dict) and isinstance(manifest.get("name"), str):
            pinned[manifest["name"]] = (source, origin.get("url"))
    if not pinned:
        return
    seen, markets = {}, {}
    for target in SETTINGS:
        try:
            path = innen(project, project / target)
            if textstub(project, target, plan.links):
                raise ValueError(stubtext(textstub(project, target, plan.links)).rstrip("."))
            if path is None:
                raise ValueError("verweist aus dem Projekt und wird nicht gelesen")
            data = json.loads(path.read_bytes().decode("utf-8-sig")) if path.is_file() else {}
            if not isinstance(data, dict):
                raise ValueError("kein JSON-Objekt")
            enabled, declared = data.get("enabledPlugins") or {}, data.get("extraKnownMarketplaces") or {}
            if not isinstance(enabled, dict) or not isinstance(declared, dict):
                raise ValueError("enabledPlugins oder extraKnownMarketplaces ist kein Objekt")
        except (ValueError, OSError) as error:
            entscheiden(plan, keep, target, f"{target} ist nicht auswertbar ({error}). Ob ein Plugin die "
                                            "gepinnten Skills doppelt lädt, bleibt offen.")
            continue
        markets.update(declared)
        for key, value in enabled.items():
            seen.setdefault(key, []).append((target, value))
    for key, values in seen.items():
        name, _, market = key.partition("@")
        if name not in pinned:
            continue
        source, url = pinned[name]
        target, active = values[-1]
        if not active:
            if any(value for _, value in values[:-1]):
                plan.hinweise.append(f"{SETTINGS[0]} aktiviert das Plugin {key}, {target} schaltet es für diesen "
                                     "Checkout ab. In anderen Checkouts lädt es die gepinnten Skills doppelt.")
            continue
        entry = markets.get(market)
        origin = entry.get("source") if isinstance(entry, dict) else None
        origin = origin if isinstance(origin, dict) else {}
        named = origin.get("url") or (origin.get("repo") and f"github.com/{origin['repo']}")
        if named and git_quelle(named) != git_quelle(url):
            plan.hinweise.append(f"{target}: Das Plugin {key} heißt wie das Plugin der gepinnten Quelle "
                                 f"upstream/{source}. Die Settings des Projekts führen seinen Marktplatz {market} "
                                 "mit einer anderen Quelle. Der Eintrag gilt als fremd.")
            continue
        entscheiden(plan, keep, f"plugin:{key}",
                    f"{target}: Das Plugin {key} ist für dieses Projekt aktiviert. Es lädt die Skills der gepinnten "
                    f"Quelle upstream/{source} ein zweites Mal und aktualisiert sich unabhängig vom Katalogstand.")


def eigener_check():
    """Lädt den Katalogcheck neben dieser gestarteten Kopie. Anderen Katalogcode führt das Werkzeug nicht aus.

    Der Code liegt danach im Speicher. Ein späterer Wechsel des Submoduls tauscht ihn nicht aus, auch wenn die
    gestartete Kopie selbst im Submodul liegt. Geladen wird ohne Import, damit kein Bytecode entsteht.
    """
    path = Path(__file__).resolve().with_name("check_catalog.py")
    if verweis(path) or not path.is_file():
        raise ValueError(f"Neben dem gestarteten Werkzeug fehlt {path.name} als reguläre Datei. "
                         "Ohne eigenen Katalogcheck ist kein Katalogstand prüfbar.")
    scope = {"__name__": "check_catalog", "__file__": str(path)}
    try:
        exec(compile(path.read_bytes(), str(path), "exec"), scope)
        return scope["check"]
    except Exception as error:
        raise ValueError(f"Der Katalogcheck neben dem gestarteten Werkzeug ist nicht ladbar: {error}") from None


def linkkette(tree, name):
    """Folgt name im ausgespielten Stand Glied für Glied bis zum Ziel und gibt es zurück.

    Geprüft wird jedes Glied, nicht nur das Ende: Kein Verweis darf absolut sein, über die Wurzel des Standes
    steigen oder ins Leere zeigen. Ein Umweg über Verweise außerhalb des Standes ist damit ausgeschlossen.
    """
    current, rest, links = tree, name.split("/"), 0
    while rest:
        part = rest.pop(0)
        if part in ("", "."):
            continue
        if part == "..":
            if current == tree:
                raise ValueError("führt aus dem ausgespielten Stand heraus")
            current = current.parent
        elif verweis(current / part):
            target = os.readlink(current / part)
            links += 1
            if links > 40:
                raise ValueError("endet nach 40 Verweisen nicht, vermutlich ein Zyklus")
            if target.startswith(("/", "\\")) or (os.name == "nt" and ":" in target):
                raise ValueError(f"zeigt auf den absoluten Pfad {target}")
            rest = re.split(r"[\\/]+" if os.name == "nt" else "/+", target) + rest
        elif os.path.lexists(current / part):
            current = current / part
        else:
            raise ValueError("zeigt auf ein fehlendes Ziel")
    return current


def verweise_begrenzen(tree, names, commit):
    """Belegt vor dem Katalogcheck, dass kein Verweis des ausgespielten Standes etwas außerhalb lesbar macht.

    names sind alle Symlinks des Commits. Andere Verweise enthält der frisch ausgespielte Baum nicht. Interne
    Verweise bleiben nutzbar. Ein Ordnerverweis, über den ein rekursiver Durchlauf wieder bei sich ankäme, zählt
    als Zyklus. Vorlagen selbst liest das Werkzeug weiterhin nur als reguläre Dateien.
    """
    targets, findings = {}, []
    for name in names:
        try:
            targets[name] = linkkette(tree, name)
        except (ValueError, OSError) as error:
            findings.append(f"{name} {error}")
    reached = {name: {other for other in targets if (tree / other).is_relative_to(target)}
               for name, target in targets.items() if target.is_dir()}
    try:
        TopologicalSorter(reached).prepare()
    except CycleError as error:
        findings.append("Ordnerverweise bilden beim Durchlaufen einen Zyklus: " + " -> ".join(error.args[1]))
    if findings:
        raise Konflikt(f"Der Katalogstand {commit[:12]} enthält Verweise, die nicht im Stand enden. Er wird nicht "
                       f"geprüft und nicht gelesen: {'; '.join(findings)}.")


def katalogdaten(repo, commit, tmp, plan):
    """Spielt den Commit aus den Git-Objekten nach tmp aus und prüft ihn mit dem eigenen Katalogcheck.

    Arbeitsbaum und Index von repo bleiben unberührt. Der Stand bleibt Daten. Lässt er sich hier nicht
    vollständig ablegen oder nicht prüfen, hält der Plan vor jedem Schreibschritt an.
    """
    check = eigener_check()
    modes = {}
    for entry in git(repo, "ls-tree", "-r", "-z", commit).stdout.split("\0"):
        if entry:
            meta, name = entry.split("\t", 1)
            modes.setdefault(meta.split(" ", 1)[0], []).append(name)
    if "160000" in modes:
        raise Konflikt(f"Der Katalogstand {commit[:12]} enthält Submodule ({', '.join(modes['160000'])}). "
                       "Ein Submodul im Submodul bindet das Werkzeug nicht.")
    tree = tmp / "stand"
    tree.mkdir()
    env = {"GIT_INDEX_FILE": str(tmp / "stand.index")}
    git(repo, "read-tree", commit, env=env)
    result = git(repo, "checkout-index", "--all", f"--prefix={tree.as_posix()}/", env=env, check=False)
    plan.symlinks = modes.get("120000", [])
    stubs = [name for name in plan.symlinks if not verweis(tree / name)]
    if result.returncode != 0 or stubs:
        detail = result.stderr.strip() or ("Git legt versionierte Symlinks als reguläre Dateien ab: "
                                           f"{', '.join(stubs)}. Verwende einen Checkout mit funktionierenden Symlinks.")
        raise Konflikt(f"Der Katalogstand {commit[:12]} lässt sich hier nicht vollständig als Dateien ablegen. {detail}")
    verweise_begrenzen(tree, plan.symlinks, commit)
    output = io.StringIO()
    try:
        with contextlib.redirect_stdout(output):
            check(tree)
    except Exception as error:
        raise Konflikt(f"Der Katalogstand {commit[:12]} besteht den Katalogcheck der gestarteten Werkzeugkopie nicht "
                       f"oder ist mit ihr nicht prüfbar:\n{error}\nStarte das Werkzeug aus einem Katalog-Checkout, "
                       "dem du vertraust und der diesen Stand prüfen kann.") from None
    plan.stand, plan.check = commit, output.getvalue().strip()
    return tree


def zielstand(sub, old, target, plan):
    """Löst den Ziel-Commit eines Updates auf und merkt den Wechsel vor. Der Arbeitsbaum des Submoduls bleibt stehen."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", target):
        raise ValueError("Ziel als Commit-ID angeben")
    if git(sub, "cat-file", "-e", target + "^{commit}", check=False).returncode != 0:
        url = git(sub, "remote", "get-url", "origin").stdout.strip()
        git(sub, "fetch", "-q", "origin", lokal=lokale_quelle(url))
        plan.hinweise.append("Für den Ziel-Commit wurden Objekte aus origin in das Git-Verzeichnis des Submoduls "
                             "geladen. Sie bleiben dort.")
    found = git(sub, "rev-parse", "--verify", "--end-of-options", target + "^{commit}", check=False)
    if found.returncode != 0:
        raise ValueError(f"Der Ziel-Commit {target} ist im Submodul {ORDNER} auch nach git fetch origin "
                         "nicht eindeutig vorhanden.")
    new = found.stdout.strip()
    print(f"Katalogstand {old[:12]} -> {new[:12]}", flush=True)
    if new != old:
        plan.wechsel = (old, new)
        plan.schritte.append(f"Submodul {ORDNER} von {old[:12]} auf {new[:12]} wechseln")
        # `git branch --contains` zählte den abgelösten HEAD selbst mit. Gefragt sind benannte Stände.
        if not git(sub, "for-each-ref", "--count=1", "--contains", old, "refs/heads", "refs/remotes",
                   "refs/tags").stdout.strip():
            plan.hinweise.append(f"Der bisherige Katalogstand {old[:12]} liegt auf keinem Branch oder Tag. Sichere "
                                 f"ihn bei Bedarf mit git -C {ORDNER} branch <freier-Name> {old}.")
    return new


def quelle_belegen(url, commit, tmp):
    """Belegt vor der Bindung, dass die genannte Quelle den Commit dieses Katalogs liefert. Gibt die URL zurück."""
    if re.match(r"\.\.?[/\\]", url):
        raise ValueError("--katalog-url: Eine relative Submodul-URL löst Git gegen das Remote des Projekts auf. "
                         "Der Stand ist dann vor der Bindung nicht prüfbar. Nenne eine absolute URL oder einen Pfad.")
    if Path(url).exists():
        url = str(Path(url).resolve())
    probe = tmp / "quelle.git"
    git(tmp, "init", "-q", "--bare", str(probe))
    fetched = git(probe, "fetch", "-q", "--no-tags", "--", url, "+HEAD:refs/quelle/HEAD",
                  "+refs/heads/*:refs/quelle/heads/*", "+refs/tags/*:refs/quelle/tags/*", check=False,
                  lokal=lokale_quelle(url))
    if fetched.returncode != 0:
        raise ValueError(f"Die Quelle {url} ist nicht abrufbar: {fetched.stderr.strip()}\n"
                         "Zugelassen sind HTTPS, SSH und ein vorhandener lokaler Pfad oder eine file-URL.")
    if git(probe, "cat-file", "-e", commit + "^{commit}", check=False).returncode != 0:
        raise ValueError(f"Die Quelle {url} enthält den Commit {commit[:12]} dieses Katalogs nicht. "
                         "Der gebundene Stand wäre nicht der geprüfte.")
    return url


def katalogstand():
    status = git(KATALOG, "status", "--porcelain", check=False)
    if not arbeitsbaum(KATALOG) or status.returncode != 0 or status.stdout.strip():
        raise Konflikt("Der Katalog ist kein sauberes Git-Repository. "
                       "Der gebundene Stand enthielte nicht committete Änderungen nicht.")
    return git(KATALOG, "rev-parse", "HEAD").stdout.strip()


def erstbindung(project, url, tmp, plan):
    """Prüft die Voraussetzungen einer Erstbindung, bevor etwas geschrieben wird, und merkt sie vor."""
    commit = katalogstand()
    url = quelle_belegen(url, commit, tmp) if url else str(KATALOG)
    modules = project / git(project, "rev-parse", "--git-path", f"modules/{ORDNER}").stdout.strip()
    if os.path.lexists(modules):
        raise Konflikt(f"Im Git-Verzeichnis des Projekts liegt bereits {modules}. "
                       "Kläre den Rest eines früheren Submoduls vor der Bindung.")
    projektdatei(project, ".gitmodules", plan.links)
    if git(project, "status", "--porcelain", "--", ".gitmodules").stdout.strip():
        raise Konflikt(".gitmodules enthält nicht committete Änderungen. git submodule add merkt die ganze Datei vor. "
                       "Committe oder kläre sie vor der Bindung.")
    plan.submodul = (url, commit)
    plan.schritte.append(f"Submodul {ORDNER} aus {url} am Commit {commit[:12]} binden")
    return commit


def auswahl(data):
    """Liest die Zustandsdatei des Projekts als Daten. None, wenn sie nicht die Form dieses Werkzeugs hat."""
    try:
        loaded = json.loads(data.decode("utf-8"))
    except ValueError:
        return None
    if not isinstance(loaded, dict):
        return None
    state = {"setups": loaded.get("setups"), "regeldatei": loaded.get("regeldatei"),
             "bloecke": loaded.get("bloecke", {}), "dateien": loaded.get("dateien", {})}
    if "katalog" in loaded:
        state["katalog"] = loaded["katalog"]
    tables = all(isinstance(state[key], dict) and all(isinstance(entry, dict) for entry in state[key].values())
                 for key in ("bloecke", "dateien"))
    names = isinstance(state["setups"], list) and all(isinstance(name, str) for name in state["setups"])
    return state if tables and names and isinstance(state["regeldatei"], (str, type(None))) else None


LOCK = "manifest.lock.json"
QUELLE = "Mathi-Codex-Agents"


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def paket(commit, names, version=2):
    """Erzeuge die Laufzeitansicht aus Git-Blobs. Weder Checkout-Filter noch Zeilenenden des Rechners übernehmen."""
    tree = {}
    for entry in git(KATALOG, "ls-tree", "-rz", commit, "--", "setups", "shared", "upstream", "docs/adr").stdout.split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            tree[path] = meta.split()

    def lesen(paths):
        for path in paths:
            if not projektziel(path) or path not in tree or tree[path][0] != "100644":
                raise Konflikt(f"Kein portabler Katalogpfad am Stand {commit[:12]}: {path}")
        ids = [tree[path][2].encode("ascii") for path in paths]
        proc = subprocess.run(["git", "-C", str(KATALOG), "cat-file", "--batch"], capture_output=True,
                              input=b"".join(oid + b"\n" for oid in ids),
                              env=dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1"))
        stream = io.BytesIO(proc.stdout)
        data = {}
        for path, oid in zip(paths, ids):
            header = stream.readline().split()
            if len(header) != 3 or header[:2] != [oid, b"blob"] or not header[2].isdigit():
                raise Konflikt(f"Katalogobjekt fehlt: {path}")
            data[path] = stream.read(int(header[2]))
            if stream.read(1) != b"\n":
                raise Konflikt(f"Katalogobjekt unvollständig: {path}")
        return data

    selected = {"shared/tools/uebernahme.py"}
    sources = set()
    result = {}
    manifests = lesen([f"setups/{name}/setup.toml" for name in names])
    for path, data in manifests.items():
        text = utf8(data, path)
        manifest = tomllib.loads(text)
        # Extraktion nur bei nachweislich identischen übrigen Feldern.
        manifest.pop("scenarios", None)
        short = re.sub(r"(?ms)^scenarios\s*=\s*\[.*?\][ \t]*\r?\n", "", text)
        if tomllib.loads(short) != manifest:
            raise Konflikt(f"{path}: Laufzeitmanifest nicht verlustfrei ableitbar.")
        result[path] = short.encode("utf-8")
        selected.add(manifest["entry"])
        selected.update(delegate["agent"] for delegate in manifest.get("delegates", []))
        for key in ("tools", "capabilities", "knowledge", "skills", "upstream"):
            selected.update(manifest.get(key, []))
        for skill in manifest.get("skills", []) + manifest.get("upstream", []):
            selected.update(p for p in tree if p.startswith(skill.rsplit("/", 1)[0] + "/"))
        templates = path.replace("setup.toml", "knowledge/projektdateien.toml")
        if templates in tree:
            config = tomllib.loads(utf8(lesen([templates])[templates], templates))
            selected.update(item["vorlage"] for item in config.get("datei", []))
    for path in selected:
        if path.startswith("upstream/"):
            sources.add(path.split("/")[1])
    for source in sources:
        selected.update(f"upstream/{source}/{file}" for file in ("herkunft.toml", "zuordnung.toml", "bestand.json"))
    result.update(lesen(sorted(selected)))
    decisions = {p for p in tree if p.startswith("docs/adr/") and p.endswith(".md")}
    if version == 1:
        result.update(lesen(sorted(decisions)))
    else:
        # Nur die im Betrieb benannten Entscheidungen. Historische Protokolle bleiben am Katalogcommit.
        used = {number.decode() for path, data in result.items() if path.endswith((".md", ".toml", ".json"))
                for number in re.findall(rb"docs/adr/([0-9]{4})", data)}
        active = sorted(p for p in decisions if PurePosixPath(p).name[:4] in used)
        for path, data in lesen(active).items():
            result[path] = re.sub(rb"\[([^\]\n]+)\]\(\.\./(pocock-belege/[^)\n]+)\)",
                                  rb"\1 (Katalogpfad `docs/\2`)", data)
    origins = {}
    for source in sorted(sources):
        base = f"upstream/{source}/"
        origin = tomllib.loads(result[base + "herkunft.toml"].decode("utf-8"))
        stock = json.loads(result[base + "bestand.json"])
        license_path = base + origin["lizenzdatei"]
        result.update(lesen([license_path]))
        origins[source] = {"url": stock["url"], "commit": stock["commit"], "lizenz": license_path}
    result[".gitattributes"] = b"* -text -filter -ident -working-tree-encoding\n"
    if len({p.casefold() for p in result}) != len(result):
        raise Konflikt("Mehrdeutige Katalogpfade auf Dateisystemen ohne Groß-/Kleinschreibung.")
    result[LOCK] = json_bytes({"format": version, "quelle": QUELLE, "commit": commit, "setups": names,
                               "upstream": origins, "sha256": {p: sha(data) for p, data in result.items()}})
    return result


def bestand(project, state, plan):
    """Prüfe die lokale Kopie ohne Zugriff auf die Quelle. Unbekannte Dateien nie als verwaltet behandeln."""
    info = state.get("katalog")
    if not isinstance(info, dict) or info.get("modus") != "eingebettet":
        raise Konflikt(f"Keine eingebettete Auswahl in {STAND}.")
    old = info.get("commit")
    if not isinstance(old, str) or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", old):
        raise Konflikt(f"Ungültiger Katalogstand in {STAND}.")
    data = projektdatei(project, f"{ORDNER}/{LOCK}", plan.links)
    if not data or sha(data) != info.get("sha256"):
        raise Konflikt(f"{LOCK} fehlt oder weicht von {STAND} ab.")
    lock = json.loads(data)
    if (not isinstance(lock, dict) or lock.get("format") not in (1, 2) or lock.get("quelle") != QUELLE
            or lock.get("commit") != old or lock.get("setups") != state["setups"]
            or not isinstance(lock.get("sha256"), dict) or not state["setups"]):
        raise Konflikt(f"{LOCK}: falsches Format, Quelle, Stand oder Auswahl.")
    hashes = lock["sha256"]
    required = {"shared/tools/uebernahme.py", ".gitattributes", *(f"setups/{n}/setup.toml" for n in state["setups"])}
    if not required <= hashes.keys() or LOCK in hashes:
        raise Konflikt(f"{LOCK}: unvollständiges Verzeichnis.")
    current = {LOCK: data}
    for path, digest in hashes.items():
        if not projektziel(path):
            raise Konflikt(f"{LOCK}: ungültiger Pfad {path}.")
        item = projektdatei(project, f"{ORDNER}/{path}", plan.links)
        if item is None or sha(item) != digest:
            raise Konflikt(f"{ORDNER}/{path} fehlt oder ist lokal geändert.")
        current[path] = item
    todo = [project / ORDNER]
    while todo:
        for path in todo.pop().iterdir():
            if verweis(path):
                raise Konflikt(f"Verweis im eingebetteten Katalog: {path}")
            if path.is_dir():
                todo.append(path)
            elif path.relative_to(project / ORDNER).as_posix() not in current:
                raise Konflikt(f"Unbekannte Datei im eingebetteten Katalog: {path}")
    return current


def einbetten(project, state, plan, commit, names):
    previous = {}
    if "katalog" in state:
        previous = bestand(project, state, plan)
        old = state["katalog"]["commit"]
        if set(state["setups"]) - set(names):
            raise Konflikt("Eine Abwahl erfordert die Klärung verbleibender Einstiege und Fachakten.")
        if previous != paket(old, state["setups"], json.loads(previous[LOCK])["format"]):
            raise Konflikt(f"Die Kopie entspricht nicht dem gebundenen Originalstand {old}.")
        if git(project, "diff", "--cached", "--name-only", "--", ORDNER, STAND).stdout:
            raise Konflikt(f"{ORDNER} oder {STAND} enthält vorgemerkte Änderungen.")
        if old != commit:
            plan.schritte.append(f"Katalogstand {old[:12]} -> {commit[:12]}")
    content = previous if previous and old == commit and names == state["setups"] else paket(commit, names)
    changes = []
    for path in sorted(previous.keys() | content.keys()):
        before, after = previous.get(path), content.get(path)
        if before == after:
            continue
        target = f"{ORDNER}/{path}"
        if projektdatei(project, target, plan.links) != before:
            raise Konflikt(f"{target} kollidiert mit lokaler Arbeit.")
        plan.dateien[target] = (before, after)
        changes.append(path)
    if changes:
        plan.schritte.append(f"{ORDNER} am Stand {commit[:12]} einbetten, {len(changes)} Änderungen, "
                             f"Zielbestand {len(content)} Dateien einschließlich {LOCK}.")
        if previous:
            plan.schritte.extend(("entfernen " if p not in content else "übernehmen ") + p for p in changes)
    return {"modus": "eingebettet", "commit": commit, "sha256": sha(content[LOCK])}


def pruefen(project):
    if not arbeitsbaum(project):
        raise Konflikt("Git-Wurzel des Projekts erforderlich.")
    plan = Plan()
    entries = git(project, "ls-files", "--stage", "-z", "--", "AGENTS.md", "CLAUDE.md", ORDNER, STAND).stdout.split("\0")
    plan.links = {row.split("\t", 1)[1] for row in entries if row.startswith("120000 ")}
    state = auswahl(projektdatei(project, STAND, plan.links) or b"")
    if not state:
        raise Konflikt(f"Keine Auswahl in {STAND}.")
    data = bestand(project, state, plan)
    rule, importer = rule_file(project, plan)
    if not rule or rule != state["regeldatei"] or importer or not (project / "AGENTS.md").is_file():
        raise Konflikt("Projekteinstieg unvollständig. " + " ".join(plan.konflikte))
    text = utf8(projektdatei(project, rule, plan.links) or b"", rule)
    for name in state["setups"]:
        template = template_block(project / ORDNER, name)
        if not template or any(text.count(marker) != 1 for marker in template[1:]):
            raise Konflikt(f"{rule}: Auswahlblock {name} fehlt oder ist beschädigt.")
        path = f"setups/{name}/setup.toml"
        if f"{ORDNER}/{path}" not in text[text.index(template[1]):text.index(template[2])]:
            raise Konflikt(f"{rule}: Verweis auf {path} fehlt im Auswahlblock.")
        manifest = tomllib.loads(data[path].decode("utf-8"))
        if manifest.get("entry") not in data:
            raise Konflikt(f"{name}: Einstiegsrolle fehlt.")
    tracked = {row.split("\t", 1)[1] for row in entries if row and row.split("\t", 1)[0].endswith(" 0")}
    missing = {STAND, "AGENTS.md", "CLAUDE.md", *(f"{ORDNER}/{path}" for path in data)} - tracked
    if missing:
        print(f"Hinweis: {len(missing)} Dateien fehlen im Projektindex, etwa {min(missing)}. Vor Weitergabe prüfen.")
    print(f"Eingebettet {state['katalog']['commit'][:12]}: {', '.join(state['setups'])}, "
          f"{len(data)} Dateien und beide Einstiege lokal geprüft.")
    return 0


def planen(project, chosen, url, keep, replace, tmp, target=None, modus=None):
    """Erstellt den Plan, ohne im Projekt zu schreiben. Mit target plant es das Update auf diesen Katalogcommit."""
    plan = Plan()
    try:
        entwerfen(plan, project, chosen, url, keep, replace, tmp, target, modus)
    except Konflikt as conflict:
        plan.konflikte.append(str(conflict))
    return plan


def entwerfen(plan, project, chosen, url, keep, replace, tmp, target, modus):
    if not arbeitsbaum(project):
        raise Konflikt(f"{project} ist nicht die Wurzel eines Git-Arbeitsbaums. Das Werkzeug legt kein Repository an.")
    index = [entry.split("\t", 1) for entry in git(project, "ls-files", "--stage", "-z").stdout.split("\0") if entry]
    plan.links = {name for meta, name in index if meta.startswith("120000 ")}

    state = {"setups": [], "regeldatei": None, "bloecke": {}, "dateien": {}}
    recorded = projektdatei(project, STAND, plan.links)
    if recorded is not None:
        state = auswahl(recorded)
        if state is None:
            raise Konflikt(f"{STAND} existiert und ist keine Auswahl dieses Werkzeugs.")

    sub = project / ORDNER
    staged = git(project, "ls-files", "--stage", "--", ORDNER).stdout
    bound = staged.startswith("160000")
    ready = bound and not verweis(sub) and arbeitsbaum(sub)
    embedded = "katalog" in state or modus == "eingebettet"
    if embedded:
        if bound or modus == "submodul" or url:
            raise Konflikt("Moduswechsel oder Submodul-URL bei eingebetteter Auswahl nicht zulässig.")
        if "katalog" not in state and (recorded is not None or staged or os.path.lexists(sub) or target):
            raise Konflikt(f"{ORDNER}: keine freie Erstübernahme oder eingebettete Auswahl.")
        if not arbeitsbaum(KATALOG):
            raise Konflikt("Für Einrichtung und Update das Werkzeug im vertrauten Katalog-Checkout starten. "
                           "Für die lokale Kopie dient pruefen.")
        repo, commit = KATALOG, katalogstand()
        if "katalog" in state:
            info = state["katalog"]
            revision = target or (info.get("commit") if isinstance(info, dict) else None)
            if not isinstance(revision, str) or not re.fullmatch(r"[a-f0-9]{7,64}", revision):
                raise Konflikt("Ziel als lokale Commit-ID angeben.")
            commit = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").stdout.strip()
    elif target and not ready:
        raise ValueError(f"{ORDNER} ist kein initialisiertes Submodul. Für die Erstübernahme dient anwenden.")
    elif bound:
        if not ready:
            raise Konflikt(f"Das Submodul {ORDNER} ist nicht initialisiert. "
                           f"Führe git submodule update --init -- {ORDNER} aus.")
        if git(sub, "status", "--porcelain").stdout.strip():
            raise Konflikt(f"{ORDNER} enthält lokale Bearbeitungen. Kläre sie vor "
                           + ("dem Update." if target else "Übernahme oder Update."))
        repo, commit = sub, git(sub, "rev-parse", "HEAD").stdout.strip()
        if target:
            commit = zielstand(sub, commit, target, plan)
    elif staged or os.path.lexists(sub):
        raise Konflikt(f"{ORDNER} existiert, ist aber kein Submodul dieses Projekts.")
    else:
        repo, commit = KATALOG, erstbindung(project, url, tmp, plan)
    catalog = katalogdaten(repo, commit, tmp, plan)

    names = list(dict.fromkeys(chosen or state["setups"]))
    if not names:
        raise Konflikt("Kein Setup gewählt. Nenne die Setups mit --setups.")
    for name in names:
        if (not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name)
                or katalogdatei(catalog, f"setups/{name}/setup.toml", optional=True) is None):
            plan.konflikte.append(f"Setup fehlt im Katalog: {name}")
    if plan.konflikte:
        return
    for name in sorted(set(state["setups"]) - set(names)):
        plan.hinweise.append(f"Setup {name} ist nicht mehr gewählt. Sein Block und seine Projektdateien bleiben. "
                             "Das Werkzeug entfernt nichts.")
    for name in names:
        manifest = tomllib.loads(katalogdatei(catalog, f"setups/{name}/setup.toml").decode("utf-8"))
        for partner in manifest.get("partners", []):
            other = PurePosixPath(str(partner.get("setup", ""))).parts[1:2]
            if other and other[0] not in names:
                plan.hinweise.append(f"{name} nennt das Partner-Setup {other[0]}. Es ist nicht gewählt. "
                                     "Seine Voten gelten als fehlender Nachweis.")

    rule, importer = rule_file(project, plan)
    if rule is None:
        return
    if state["regeldatei"] not in (None, rule):
        raise Konflikt(f"Die Regeldatei war bisher {state['regeldatei']} und wäre jetzt {rule}. "
                       "Kläre die Verweise zwischen AGENTS.md und CLAUDE.md.")
    seen = projektdatei(project, rule, plan.links)
    original = utf8(seen, rule) if seen is not None else ""
    if re.search(r"(?m)^## Agent skills[ \t]*\r?$", without_blocks(original)):
        plan.hinweise.append(f"{rule} enthält einen Abschnitt „## Agent skills“. Er bleibt unverändert "
                             "und hat als Projektregel Vorrang.")
    content = original
    blocks = dict(state["bloecke"])
    files = dict(state["dateien"])
    folders = []
    for name in names:
        template = template_block(catalog, name)
        if template is None:
            plan.konflikte.append(f"Setup {name} hat keinen Projekteinstieg unter knowledge/projekteinstieg.md. "
                                  "Für dieses Setup gilt der allgemeine Auswahlblock der README.")
            continue
        content, template_id = place_block(content, rule, name, template, blocks.get(name, {}).get("vorlage"),
                                           keep, replace, plan)
        blocks[name] = {"vorlage": template_id}
        entries, work = project_files(catalog, name)
        folders += work
        for path, source in entries:
            template_id = place_file(project, path, katalogdatei(catalog, source),
                                     files.get(path, {}).get("vorlage"), keep, replace, plan)
            files[path] = {"vorlage": template_id, "quelle": source}
    if content != original:
        plan.dateien[rule] = (seen, content.encode("utf-8"))
    if importer:
        seen = projektdatei(project, importer, plan.links)
        old = utf8(seen, importer) if seen is not None else ""
        newline = "\r\n" if "\r\n" in old else "\n"
        gap = "" if not old or old.endswith(newline) else newline
        plan.schreiben(importer, seen, (old + gap + "@AGENTS.md" + newline).encode("utf-8"),
                       "Import @AGENTS.md in CLAUDE.md ergänzen")

    tracker = "docs/agents/issue-tracker.md"
    if tracker in files and tracker not in plan.dateien:
        try:
            data = projektdatei(project, tracker, plan.links)
        except Konflikt:
            data = None
        if data is not None and "Local Markdown" not in data.decode("utf-8", errors="replace").split("\n", 1)[0]:
            plan.hinweise.append("docs/agents/issue-tracker.md beschreibt keinen lokalen Markdown-Tracker. "
                                 "An einem externen Tracker führen die Rollen keine schreibenden Schritte aus.")
    stocks = pins(catalog)
    skill_copies(project, stocks, keep, plan)
    plugins(project, catalog, stocks, keep, plan)

    new_state = {"setups": names, "regeldatei": rule, "bloecke": blocks, "dateien": files}
    if embedded and not plan.konflikte:
        new_state["katalog"] = einbetten(project, state, plan, commit, names)
    encoded = json_bytes(new_state)
    if recorded is None or blob(recorded) != blob(encoded):
        plan.schreiben(STAND, recorded, encoded, f"{STAND} mit Auswahl und Vorlagenstand schreiben")

    # Der Schrägstrich weist den noch fehlenden Ordner als Verzeichnis aus. So greifen auch Muster wie
    # `.agentenkatalog/`, während Dateimuster im Inneren wie `*.py` den Ordner nicht als ignoriert ausweisen.
    planned = [ORDNER + "/", ".gitmodules"] if plan.submodul else []
    paths = [*planned, *plan.dateien]
    if paths:
        ignored = git(project, "check-ignore", "-z", "--stdin", check=False, stdin="\0".join(paths) + "\0")
        if ignored.returncode not in (0, 1):
            raise Konflikt(f"Ignore-Prüfung fehlgeschlagen: {ignored.stderr.strip()}")
        hidden = [p for p in ignored.stdout.split("\0") if p]
        for path in hidden[:5]:
            plan.konflikte.append(f"{path} ist im Projekt ignoriert. Ergänze eine enge Ausnahme in .gitignore "
                                  "oder kläre den Pfad.")
        if len(hidden) > 5:
            plan.konflikte.append(f"{len(hidden) - 5} weitere ignorierte Pfade.")
        for path, (before, _) in plan.dateien.items():
            if before is not None and (project / path).stat().st_nlink > 1:
                raise Konflikt(f"{path} ist mehrfach verlinkt.")
    for folder in dict.fromkeys(folders):
        # Eine Datei im Ordner trifft auch Muster wie `.scratch/`, solange der Ordner noch fehlt.
        if git(project, "check-ignore", "-q", "--", folder.rstrip("/") + "/ticket.md", check=False).returncode == 0:
            plan.hinweise.append(f"{folder} ist ignoriert. Was die Rollen dort ablegen, wird nicht versioniert.")


def schreibbar(function, path, _):
    """Git legt Objekte schreibgeschützt ab. Unter Windows lässt sich erst danach löschen."""
    os.chmod(path, stat.S_IWRITE)
    function(path)


RMTREE = {"onexc": schreibbar} if sys.version_info >= (3, 12) else {"onerror": schreibbar}


def binden(project, plan, undo):
    """Bindet den Katalog als Submodul. Der Rückschritt entfernt nur, was dieser Lauf angelegt hat.

    Vorher fehlten der Ordner des Submoduls und sein Git-Verzeichnis. Index, Git-Konfiguration und .gitmodules
    erhalten im Rückschritt ihre Bytes von vorher zurück, einschließlich bereits vorgemerkter Eigenarbeit.
    """
    url, commit = plan.submodul
    sub = project / ORDNER
    index, config, modules = (project / git(project, "rev-parse", "--git-path", name).stdout.strip()
                              for name in ("index", "config", f"modules/{ORDNER}"))
    if os.path.lexists(sub) or os.path.lexists(modules):
        raise ValueError(f"{ORDNER} oder {modules} ist seit dem Plan entstanden.")
    saved = {path: path.read_bytes() if path.is_file() else None for path in (index, config)}
    saved[project / ".gitmodules"] = projektdatei(project, ".gitmodules", plan.links)
    fresh = not os.path.lexists(modules.parent)

    def loesen():
        for path, data in saved.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(data)
        for folder in (sub, modules):
            if os.path.lexists(folder):
                shutil.rmtree(folder, **RMTREE)
        if fresh and modules.parent.is_dir():
            modules.parent.rmdir()

    undo.append((f"die Bindung des Submoduls {ORDNER} mit .gitmodules, Index und Git-Konfiguration", loesen))
    git(project, "submodule", "add", "--", url, ORDNER, lokal=lokale_quelle(url))
    if not arbeitsbaum(sub):
        raise ValueError(f"git submodule add hat unter {ORDNER} keinen eigenen Arbeitsbaum angelegt.")
    if git(sub, "rev-parse", "HEAD").stdout.strip() != commit:
        stand_setzen(sub, commit)
        git(project, "add", "--", ORDNER)


def stand_setzen(sub, commit):
    """Wechselt das Submodul ohne Zwang und bestätigt den erreichten Stand."""
    result = git(sub, "switch", "-q", "--detach", commit, check=False)
    head = git(sub, "rev-parse", "HEAD").stdout.strip()
    status = git(sub, "status", "--porcelain").stdout.strip()
    if result.returncode != 0 or head != commit or status:
        raise ValueError(f"Der Wechsel des Submoduls {ORDNER} auf {commit[:12]} ist nicht sauber vollzogen. Es steht "
                         f"auf {head[:12]}, git status meldet: {status or 'nichts'}. {result.stderr.strip()}".strip())


def schreiben(project, target, before, data, links, undo):
    """Schreibt eine Projektdatei, wenn sie noch dem gelesenen Stand entspricht, und merkt den Rückschritt vor."""
    if projektdatei(project, target, links) != before:
        raise ValueError(f"{target} hat sich seit dem Plan geändert.")
    for parent in reversed(PurePosixPath(target).parents[:-1]):
        folder = project / parent
        if not folder.exists():
            folder.mkdir()
            undo.append((f"der neue Ordner {parent}", folder.rmdir))
    path = project / target
    if before is not None and path.stat().st_nlink > 1:
        raise ValueError(f"{target} ist mehrfach verlinkt.")
    undo.append((target, (lambda: path.unlink(missing_ok=True)) if before is None else (lambda: path.write_bytes(before))))
    if data is None:
        path.unlink()
    else:
        path.write_bytes(data)


def zuruecknehmen(undo):
    """Führt die Rückschritte in umgekehrter Reihenfolge aus und nennt, was nicht zurückgenommen ist."""
    rest = []
    for text, step in reversed(undo):
        try:
            step()
        except Exception as error:
            rest.append(f"{text}: {error}")
    return rest


def anwenden(project, plan):
    """Vollzieht den geprüften Plan. Nach einem späten Fehler nimmt es die eigenen Schritte zurück oder nennt den Rest."""
    sub = project / ORDNER
    undo = []
    try:
        if plan.submodul:
            binden(project, plan, undo)
        if plan.wechsel:
            old, new = plan.wechsel
            undo.append((f"der Wechsel des Submoduls {ORDNER}, zurück auf {old[:12]}", lambda: stand_setzen(sub, old)))
            stand_setzen(sub, new)
        stubs = [name for name in plan.symlinks if not verweis(sub / name)] if plan.submodul or plan.wechsel else []
        if stubs:
            raise ValueError(f"Git hat versionierte Symlinks des Katalogs als reguläre Dateien abgelegt: "
                             f"{', '.join(stubs)}. Verwende einen Checkout mit funktionierenden Symlinks.")
        for target, (before, data) in plan.dateien.items():
            schreiben(project, target, before, data, plan.links, undo)
        if f"{ORDNER}/{LOCK}" in plan.dateien:
            pruefen(project)
    except BaseException as error:
        rest = zuruecknehmen(undo)
        outcome = ("Die eigenen Schritte sind zurückgenommen. Arbeitsbaum, Index und Submodulstand sind wie vor dem Lauf."
                   if not rest else "Nicht zurückgenommen und weiterhin geändert:\n- " + "\n- ".join(rest))
        if isinstance(error, (ValueError, OSError)):
            raise ValueError(f"{error}\n{outcome}") from None
        print(outcome, file=sys.stderr)
        raise
    changed = sorted(target for target, (before, _) in plan.dateien.items() if before is not None)
    created = sorted(target for target, (before, _) in plan.dateien.items() if before is None)
    if f"{ORDNER}/{LOCK}" in created:
        created = [p for p in created if not p.startswith(ORDNER + "/")]
        created.append(f"die neuen Dateien unter {ORDNER}/ laut {LOCK} einschließlich Lockdatei")
    print("Vollzogen. Nichts ist committet.")
    if changed or created or plan.submodul:
        print("Rückweg vor dem Commit, ohne Eigenarbeit zu verwerfen:")
    if changed:
        print(f"- geändert: {' '.join(changed)}. Nimm die oben genannten Schritte von Hand zurück. git diff zeigt sie "
              "zusammen mit eigener, nicht committeter Arbeit. Ein pauschales Zurücksetzen der Dateien verwürfe auch diese.")
    if created:
        print(f"- neu angelegte Dateien entfernen: {' '.join(created)}")
    if plan.submodul:
        print(f"- Submodul {ORDNER} ist am Commit {plan.submodul[1][:12]} gebunden und mit .gitmodules vorgemerkt. "
              "Das Werkzeug nennt dafür keinen erzwingenden Befehl. Den Weg ohne Zwang beschreibt die Git-Dokumentation "
              "zu git submodule deinit und git rm.")
    if plan.wechsel:
        print(f"Rückweg zum bisherigen Katalogstand {plan.wechsel[0][:12]}: "
              f"git -C {ORDNER} switch --detach {plan.wechsel[0]}")
    if plan.check:
        print(plan.check)
    print(f"Katalogcheck am Stand {plan.stand[:12]} bestanden, geprüft mit der gestarteten Werkzeugkopie.")
    return 0


def ausfuehren(args, tmp):
    project = Path(args.projekt).resolve()
    if not project.is_dir():
        raise ValueError(f"Zielprojekt fehlt: {project}")
    if args.befehl == "pruefen":
        return pruefen(project)
    if args.befehl == "plan" and args.ziel and git(project, "ls-files", "--stage", "--", ORDNER).stdout.startswith("160000"):
        raise ValueError("plan --ziel gilt nur für eingebettete Kataloge.")
    update = args.befehl == "aktualisieren"
    try:
        plan = planen(project, args.setups, None if update else args.katalog_url, set(args.behalten),
                      set(args.ersetzen), tmp, args.ziel, args.modus)
    except (ValueError, OSError) as error:
        raise ValueError(f"{error}\nNichts wurde geändert.") from None
    plan.berichten()
    if plan.konflikte and update:
        raise ValueError("Der Plan am Zielstand meldet Konflikte.\n"
                         "Der alte Katalogstand bleibt bestehen. Nichts wurde geändert.")
    if plan.konflikte:
        return 1
    return 0 if args.befehl == "plan" else anwenden(project, plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="befehl", required=True)
    verify = commands.add_parser("pruefen", help="Eingebetteten Bestand offline mit dem lokalen Lock abgleichen")
    verify.add_argument("--projekt", default=".", help="Wurzel des Zielprojekts")
    for name, text in (("plan", "Schritte, Konflikte und Hinweise nennen, ohne zu schreiben"),
                       ("anwenden", "den Plan vollziehen, wenn er keinen Konflikt enthält"),
                       ("aktualisieren", "den Katalogstand wechseln und Blöcke und Projektdateien abgleichen")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--projekt", default=".", help="Wurzel des Zielprojekts")
        command.add_argument("--setups", nargs="+", default=[], help="Setups, sonst die Auswahl aus " + STAND)
        command.add_argument("--behalten", nargs="+", default=[], metavar="ZIEL",
                             help="Zustand des Projekts erhalten: Dateipfad, block:<setup> oder plugin:<name@marktplatz>")
        command.add_argument("--ersetzen", nargs="+", default=[], metavar="ZIEL",
                             help="Vorlage übernehmen: Dateipfad oder block:<setup>")
        command.add_argument("--modus", choices=("submodul", "eingebettet"), help="Bei Erstübernahme sonst submodul")
        command.add_argument("--ziel", required=name == "aktualisieren", help="Commit eines Updates")
        if name != "aktualisieren":
            command.add_argument("--katalog-url", help="Git-URL des Katalogs für die Erstübernahme, "
                                                      "sonst der Pfad dieses Katalogs")
    args = parser.parse_args()
    if args.befehl == "anwenden" and args.ziel:
        parser.error("--ziel erfordert plan oder aktualisieren")
    try:
        with tempfile.TemporaryDirectory(prefix="agentenkatalog-", ignore_cleanup_errors=True) as tmp:
            code = ausfuehren(args, Path(tmp).resolve())
    except (ValueError, OSError) as error:
        sys.exit(f"Übernahmefehler: {error}")
    sys.exit(code)


if __name__ == "__main__":
    main()
