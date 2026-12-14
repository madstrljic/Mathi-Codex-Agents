"""Vergleicht und übernimmt gepinnte Originale einer Quelle unter upstream/. Benötigt Python ab 3.11 und Git.

Die Quelle wird nur mit `git ls-tree` und `git cat-file` gelesen. Geschrieben wird unter upstream/<quelle>/,
mit `modus --index` zusätzlich das Modusbit vorgemerkter Originale im Git-Index des Katalogs. Der Zielstand wird
vor der ersten Änderung in einem temporären Ordner geprüft.
Beschluss: docs/adr/0009-pinwechsel-und-projektuebernahme-als-werkzeuge.md
"""

import argparse
import contextlib
import json
import os
import posixpath
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_catalog import (RESERVED, blob_id, check_source, filled, in_selection, items,  # noqa: E402
                           read_toml, require, user_invoked)

ROOT = Path(__file__).resolve().parents[2]
MODES = {"100644": 0o644, "100755": 0o755}
# Pfadteile, die Windows oder Git nicht als gewöhnlichen Namen führen.
UNSAFE = re.compile(r'[<>:"|?*\\\x00-\x1f]|[. ]$|^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)|^(\.git|git~\d+)$', re.I)
# Git sieht nur das genannte Repository, liest keine ersetzten Objekte und ruft nur über https oder ssh ab.
GIT_ENV = {key: value for key, value in os.environ.items()
           if key.upper() not in {"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                                  "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE"}}
GIT_ENV.update(GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="https:ssh", GIT_TERMINAL_PROMPT="0")


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=GIT_ENV)
    require(result.returncode == 0,
            f"git {args[0]}: {result.stderr.decode('utf-8', errors='replace').strip() or 'fehlgeschlagen'}")
    return result.stdout


def linked(path):
    """Symlink, Junction oder anderer Reparse-Punkt. Folgt dem Pfad nicht."""
    info = os.lstat(path)
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def guard(path):
    """Hält an, wenn ein vorhandener Teil des Katalogpfads ein Link ist oder der Pfad den Katalog verlässt."""
    current = ROOT
    for part in path.relative_to(ROOT).parts:
        current /= part
        if not os.path.lexists(current):
            break
        require(not linked(current), f"Link oder Junction im Arbeitsbereich: {current.relative_to(ROOT).as_posix()}")
    require(path.resolve().is_relative_to(ROOT), f"Pfad verlässt den Katalog: {path}")
    return path


def copy_files(directory):
    """Reguläre Dateien der Kopie ohne die Katalogdateien. Ein Link oder eine Sonderdatei ist ein Fehler."""
    files = {}
    pending = [directory]
    while pending:
        for entry in os.scandir(pending.pop()):
            path = Path(entry.path)
            name = path.relative_to(directory).as_posix()
            kind = os.lstat(path).st_mode
            require(not linked(path) and (stat.S_ISDIR(kind) or stat.S_ISREG(kind)),
                    f"Link oder Sonderdatei in der Kopie: upstream/{directory.name}/{name}")
            if stat.S_ISDIR(kind):
                pending.append(path)
            elif name not in RESERVED:
                files[name] = path
    return files


def safe(path):
    """Relativer Pfad aus gewöhnlichen Namen, ohne Wurzel, Laufwerk und Rückschritt."""
    return filled(path) and not path.startswith("/") and not any(
        UNSAFE.search(part) for part in PurePosixPath(path).parts)


def record(decision):
    """Pfad eines Records unter docs/adr/ im Katalog. Ein absoluter oder fremder Pfad und ein Link halten an."""
    parts = PurePosixPath(decision).parts if safe(decision) else ()
    require(parts[:2] == ("docs", "adr") and len(parts) > 2, f"Entscheidung fehlt unter docs/adr/: {decision}")
    return guard(ROOT / decision)


def read_stock(directory):
    path = guard(directory / "bestand.json")
    if not os.path.lexists(path):
        return None
    stock = json.loads(path.read_text(encoding="utf-8"))
    files = stock.get("dateien") if isinstance(stock, dict) else None
    require(isinstance(files, dict) and isinstance(stock.get("verlauf", []), list)
            and all(safe(name) and name.casefold() not in RESERVED and isinstance(entry, dict)
                    and isinstance(entry.get("blob"), str) and entry.get("modus") in tuple(MODES)
                    for name, entry in files.items()),
            f"upstream/{directory.name}/bestand.json: dateien, modus oder verlauf ungültig")
    # Die Katalogprüfung liest den Record des Bestands. Vorher steht fest, dass kein Pfad aus dem Katalog führt.
    for step in [stock, *stock.get("verlauf", [])]:
        require(isinstance(step, dict), f"upstream/{directory.name}/bestand.json: verlauf ungültig")
        record(step.get("entscheidung"))
    return stock


def replace(file, data, mode):
    """Ersetzt eine Datei in einem Schritt. Bei einem Fehler bleibt die bisherige Datei stehen."""
    handle, temp = tempfile.mkstemp(dir=file.parent, prefix=".herkunft-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        if os.name == "posix":
            os.chmod(temp, mode)
        os.replace(temp, file)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


def mode_differs(file, modus):
    """Auf POSIX trägt die Datei das Ausführungsbit. Windows führt den Modus nur im Git-Index."""
    return os.name == "posix" and bool(os.lstat(file).st_mode & 0o100) != (modus == "100755")


@contextlib.contextmanager
def opened(location, commit):
    """Liefert ein Repository mit dem Commit. Eine URL wird flach in ein temporäres Repository geholt."""
    if Path(location).is_dir():
        yield Path(location)
        return
    require(re.match(r"(https|ssh)://", location),
            f"Quelle ist weder ein vorhandener Ordner noch eine https- oder ssh-URL: {location}")
    with tempfile.TemporaryDirectory() as temp:
        git(temp, "init", "-q", "--bare")
        git(temp, "fetch", "-q", "--depth", "1", "--no-tags", "--no-recurse-submodules", "--", location, commit)
        yield Path(temp)


def tree(repo, commit, selection=None):
    resolved = git(repo, "rev-parse", "--verify", "--end-of-options", commit + "^{commit}").decode("ascii").strip()
    require(resolved == commit, f"Commit nicht vorhanden: {commit}")
    files = {}
    for record in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not record:
            continue
        meta, _, raw = record.partition(b"\t")
        mode, kind, blob = meta.decode("ascii").split()
        path = raw.decode("utf-8")
        if selection is None or in_selection(path, selection):
            files[path] = {"blob": blob, "modus": mode, "art": kind}
    return files


def originals(repo, commit, selection):
    files = tree(repo, commit, selection)
    require(files, "Die Auswahl trifft am Commit keine Datei")
    spelled = {}
    for path, entry in files.items():
        parts = PurePosixPath(path).parts
        require(entry.pop("art") == "blob" and entry["modus"] in MODES,
                f"Nur reguläre Dateien werden übernommen, kein Symlink und kein Submodul: {path}")
        require(path.casefold() not in RESERVED and safe(path), f"Pfad nicht übernehmbar: {path}")
        for depth in range(1, len(parts) + 1):
            name = "/".join(parts[:depth])
            require(spelled.setdefault(name.casefold(), name) == name,
                    f"Pfade unterscheiden sich nur in Groß- und Kleinschreibung: {path}")
    return files


def compare(directory, repo, commit):
    origin = read_toml(guard(directory / "herkunft.toml"))
    require(filled(origin.get("url")) and filled(origin.get("plugin")), "herkunft.toml: url oder plugin fehlt")
    selection = items(origin, "auswahl")
    require(selection and all(filled(entry) for entry in selection), "herkunft.toml: auswahl fehlt")
    target = originals(repo, commit, selection)
    stock = read_stock(directory)
    recorded = stock["dateien"] if stock else {}
    present = {path: blob_id(file.read_bytes()) for path, file in copy_files(directory).items()}
    # Verwaltet ist nur, was der Bestand nennt. Eine Datei am Zielpfad mit den Bytes des Zielstands bleibt stehen.
    # Gleiche Bytes am Pin machen eine nicht verwaltete Datei außerhalb des Zielstands nicht zum Eigentum.
    unknown = {path for path, blob in present.items()
               if blob not in (recorded.get(path, {}).get("blob"), target.get(path, {}).get("blob"))}
    report = {
        "neu": sorted(target.keys() - recorded.keys()) if stock else [],
        "geändert": sorted(path for path in target.keys() & recorded.keys()
                           if target[path]["blob"] != recorded[path]["blob"] or target[path]["modus"] != recorded[path]["modus"]),
        "entfernt": sorted(recorded.keys() - target.keys()),
        "lokal geändert": sorted(path for path in unknown if path in recorded),
        "lokal fremd": sorted(path for path in unknown if path not in recorded),
        "lokal fehlend": sorted((recorded.keys() & target.keys()) - present.keys()),
    }
    return origin, stock, target, present, report


def skill_report(directory, repo, origin, target, report):
    """Folgen des Zielstands für Zuordnung, lokale Bausteine und Manifeste."""
    folders = {posixpath.dirname(path) for path in target if posixpath.basename(path) == "SKILL.md"}
    mapping = {}
    if (directory / "zuordnung.toml").is_file():
        mapping = {entry["pfad"]: entry for entry in items(read_toml(directory / "zuordnung.toml"), "skill")
                   if isinstance(entry, dict) and filled(entry.get("pfad"))}

    def local(entry):
        return f"{entry.get('klasse')}, {entry.get('einsatz')}, lokal {entry.get('lokal', '-')}"

    lines = [f"ohne Zuordnung: {folder}" for folder in sorted(folders - mapping.keys())]
    lines += [f"Zuordnung ohne Original: {folder} ({local(mapping[folder])})"
              for folder in sorted(mapping.keys() - folders)]
    documented = set()
    if origin["plugin"] in target:
        plugin = json.loads(git(repo, "cat-file", "blob", target[origin["plugin"]]["blob"]).decode("utf-8"))
        documented = {posixpath.normpath(entry) for entry in plugin.get("skills", [])}
    for folder in sorted(folders & mapping.keys()):
        entry = mapping[folder]
        text = git(repo, "cat-file", "blob", target[folder + "/SKILL.md"]["blob"]).decode("utf-8")
        if entry.get("dokumentiert") is not (folder in documented):
            lines.append(f"dokumentiert wechselt: {folder}")
        if entry.get("aufruf") != ("nutzer" if user_invoked(text) else "modell"):
            lines.append(f"aufruf wechselt: {folder}")
    touched = {}
    for path in report["neu"] + report["geändert"] + report["entfernt"]:
        folder = next((name for name in sorted(mapping, key=len, reverse=True) if path.startswith(name + "/")), None)
        if folder:
            touched.setdefault(folder, []).append(path)
    lines += [f"geänderter Skill: {folder} ({local(mapping[folder])}), {len(paths)} Datei(en)"
              for folder, paths in sorted(touched.items())]
    prefix = f"upstream/{directory.name}/"
    for manifest in sorted(ROOT.glob("setups/*/setup.toml")):
        for ref in items(read_toml(manifest), "upstream"):
            if isinstance(ref, str) and ref.startswith(prefix) and ref[len(prefix):] not in target:
                lines.append(f"{manifest.relative_to(ROOT).as_posix()} wählt ein entferntes Original: {ref}")
    return lines


def show(directory, stock, commit, report, skills):
    print(f"upstream/{directory.name}: {stock.get('commit') if stock else 'ohne Bestand'} -> {commit}")
    for title, paths in report.items():
        print(f"{title}: {len(paths)}")
        for path in paths:
            print(f"  {path}")
    print(f"Skills und Manifeste: {len(skills)} Befund(e)")
    for line in skills:
        print(f"  {line}")


def verify(directory):
    """Prüft eine Kopie: keine Links, Bestand und Zuordnung stimmen, der Bestand nennt je Datei den Modus."""
    copy_files(guard(directory))
    read_stock(directory)
    return check_source(ROOT, directory)


def adopt(directory, repo, commit, decision, discard):
    origin, stock, target, present, report = compare(directory, repo, commit)
    show(directory, stock, commit, report, skill_report(directory, repo, origin, target, report))
    name = f"upstream/{directory.name}"

    # Alle vorhersehbaren Fehler fallen hier, vor der ersten Änderung an der Kopie.
    require(record(decision).is_file(), f"Entscheidung fehlt unter docs/adr/: {decision}")
    text = (ROOT / decision).read_text(encoding="utf-8")
    require(commit in text and origin["url"] in text,
            f"{decision} muss den Commit {commit} und die Quelle {origin['url']} nennen")
    recorded = stock["dateien"] if stock else {}
    unknown = report["lokal geändert"] + report["lokal fremd"]
    foreign = [path for path in unknown if path not in recorded]
    require(not foreign,
            "Lokale Abweichungen in der Kopie. Nicht verwaltete Dateien bleiben unberührt, auch bytegleich mit "
            "dem Pin und auch mit --abweichungen-verwerfen. Sichere oder verschiebe sie selbst: "
            + ", ".join(foreign))
    discarded = {path for path in unknown if path in recorded}
    deviations = sorted(discarded) + report["lokal fehlend"]
    require(discard or not deviations,
            "Lokale Abweichungen in der Kopie. Kläre sie oder wiederhole mit --abweichungen-verwerfen: "
            + ", ".join(deviations))
    writes = {path for path, entry in target.items() if present.get(path) != entry["blob"]}
    removals = sorted(present.keys() - target.keys())
    for path in sorted(writes):
        require(not (directory / path).is_dir() or any(other.startswith(path + "/") for other in removals),
                f"Ordner am Zielpfad einer Datei: {path}")
    # Windows ersetzt und löscht keine schreibgeschützte Datei.
    for path in [*removals, *sorted(writes & present.keys()), "bestand.json"]:
        require(os.name != "nt" or not (directory / path).exists() or os.access(directory / path, os.W_OK),
                f"Schreibgeschützte Datei in der Kopie: {path}")
    contents = {}
    for path, entry in target.items():
        data = git(repo, "cat-file", "blob", entry["blob"]) if path in writes else (directory / path).read_bytes()
        require(blob_id(data) == entry["blob"], f"Inhalt passt nicht zur Blob-ID: {path}")
        contents[path] = data
    step = {"commit": commit, "url": origin["url"], "entscheidung": decision}
    history = list(stock.get("verlauf", [])) if stock else []
    if not history or history[-1] != step:
        history.append(step)
    stock_path = directory / "bestand.json"
    stock_bytes = (json.dumps({"quelle": directory.name, **step, "verlauf": history,
                               "dateien": dict(sorted(target.items()))}, ensure_ascii=False, indent=2)
                   + "\n").encode("utf-8")
    stock_same = stock_path.is_file() and stock_path.read_bytes() == stock_bytes
    require((directory / "zuordnung.toml").is_file(), f"{name}/zuordnung.toml fehlt")
    # Der vollständige Zielstand durchläuft die Katalogprüfung mit der Zuordnung des Arbeitsbaums.
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp, "upstream", directory.name)
        staged = {**contents, "bestand.json": stock_bytes}
        for meta in ("herkunft.toml", "zuordnung.toml"):
            staged[meta] = guard(directory / meta).read_bytes()
        for path, data in staged.items():
            (stage / path).parent.mkdir(parents=True, exist_ok=True)
            (stage / path).write_bytes(data)
        try:
            check_source(ROOT, stage)
        except (ValueError, OSError) as error:
            raise ValueError(f"Der Zielstand besteht die Prüfung nicht. Nichts wurde geändert: {error}") from error

    done = []
    try:
        for path in removals:
            file = directory / path
            require(blob_id(file.read_bytes()) == present[path], f"Während des Laufs geändert, unberührt: {path}")
            file.unlink()
            done.append(f"entfernt: {path}" + (" (lokale Abweichung verworfen)" if path in discarded else ""))
            parent = file.parent
            while parent != directory and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
        for path in sorted(target):
            file = directory / path
            modus = target[path]["modus"]
            if path not in writes:
                if mode_differs(file, modus):
                    bits = stat.S_IMODE(os.lstat(file).st_mode)
                    os.chmod(file, bits | 0o111 if modus == "100755" else bits & ~0o111)
                    done.append(f"Modus gesetzt: {path}")
                continue
            if path in present:
                require(blob_id(file.read_bytes()) == present[path],
                        f"Während des Laufs geändert, unberührt: {path}")
            else:
                require(not os.path.lexists(file), f"Zielpfad ist inzwischen belegt, unberührt: {path}")
            file.parent.mkdir(parents=True, exist_ok=True)
            replace(file, contents[path], MODES[modus])
            done.append(f"geschrieben: {path}" + (" (lokale Abweichung verworfen)" if path in discarded else ""))
        if not stock_same:
            replace(stock_path, stock_bytes, 0o644)
            done.append("geschrieben: bestand.json")
    finally:
        print(f"Eigene Änderungen dieses Laufs: {len(done)}")
        for line in done:
            print(f"  {line}")
    print(f"Bestand {'unverändert' if stock_same else 'geschrieben'}: {len(target)} Datei(en), "
          f"{len(writes)} geschrieben, {len(removals)} entfernt.")
    try:
        verify(directory)
    except (ValueError, OSError) as error:
        raise ValueError(f"Folgeprüfung nach dem Schreiben gescheitert: {error}") from error
    print("Bestand und Zuordnung stimmen überein. Die Manifeste prüft shared/tools/check_catalog.py.")
    executable = sum(entry["modus"] == "100755" for entry in target.values())
    if executable:
        print(f"Ausführbar laut Bestand: {executable} Datei(en). Den Modus im Git-Index vergleicht "
              f"shared/tools/herkunft.py modus {directory.name}")
    print("Rückweg: nur die genannten Pfade einzeln zurücknehmen. Der Git-Index wurde nicht berührt.")


def index_entries():
    entries = {}
    for line in git(ROOT, "ls-files", "-s", "-z").split(b"\0"):
        if line:
            meta, _, raw = line.partition(b"\t")
            entries.setdefault(raw.decode("utf-8", errors="surrogateescape"), []).append(meta.decode("ascii"))
    return entries


def index_modes(directory, apply):
    """Vergleicht je Original den Modus im Git-Index des Katalogs mit dem Bestand. Setzt mit apply nur das Modusbit."""
    stock = read_stock(directory)
    require(stock, f"upstream/{directory.name}/bestand.json fehlt")
    require(not git(ROOT, "rev-parse", "--show-prefix").strip(),
            "Der Katalog ist nicht die Wurzel seines Git-Arbeitsbaums. Ein umgebender Index bleibt unberührt.")
    before = index_entries()
    wanted, absent = {}, []
    for path, entry in sorted(stock["dateien"].items()):
        name = f"upstream/{directory.name}/{path}"
        staged = before.get(name, [])
        # Nur ein vorgemerkter Eintrag mit dem Inhalt des Bestands zählt. Anderes bleibt, wie es ist.
        if len(staged) != 1 or staged[0].split()[1:] != [entry["blob"], "0"]:
            absent.append(name)
        elif staged[0].split()[0] != entry["modus"]:
            wanted[name] = f"{entry['modus']} {entry['blob']} 0"
    total = len(stock["dateien"])
    print(f"upstream/{directory.name}: {total - len(absent) - len(wanted)} von {total} Datei(en) "
          "mit Inhalt und Modus des Bestands im Index")
    for name in absent:
        print(f"  nicht mit dem Inhalt des Bestands im Index: {name}")
    # Ohne vollständig prüfbaren Index wird nichts gesetzt.
    require(not absent, "Nicht jede Datei des Bestands steht mit ihrem Inhalt im Index. Der Index bleibt "
                        "unverändert. Merke fehlende Pfade selbst gezielt vor.")
    if apply:
        for name, line in wanted.items():
            mode, blob, _ = line.split()
            git(ROOT, "update-index", "--cacheinfo", f"{mode},{blob},{name}")
        require(index_entries() == {**before, **{name: [line] for name, line in wanted.items()}},
                "Der Index weicht nach dem Setzen von der Erwartung ab. Vergleiche ihn mit git ls-files -s.")
        for name, line in wanted.items():
            print(f"  Modus im Index gesetzt und nachgelesen: {name} ({line.split()[0]})")
        print("  Alle übrigen Indexeinträge sind unverändert.")
        wanted = {}
    for name, line in wanted.items():
        print(f"  Modus im Index weicht ab: {name} (Bestand {line.split()[0]})")
    require(not wanted, "Der Modus im Index weicht vom Bestand ab. --index setzt nur das Modusbit.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="befehl", required=True)
    commands.add_parser("pruefen", help="jede Kopie mit Bestand und Zuordnung vergleichen")
    for name, text in (("vergleichen", "Unterschiede zu einem Commit der Quelle nennen, ohne zu schreiben"),
                       ("uebernehmen", "den Bestand eines Commits mit Decision Record übernehmen")):
        command = commands.add_parser(name, help=text)
        command.add_argument("name", help="Ordnername der Quelle unter upstream/")
        command.add_argument("--commit", required=True, help="vollständige Commit-ID")
        command.add_argument("--quelle", help="Pfad eines Git-Repositories oder https-/ssh-URL, "
                                              "sonst url aus herkunft.toml")
        if name == "uebernehmen":
            command.add_argument("--entscheidung", required=True, help="Katalogpfad des Records unter docs/adr/")
            command.add_argument("--abweichungen-verwerfen", action="store_true",
                                 help="lokal geänderte und fehlende Dateien des Bestands überschreiben. "
                                      "Nicht verwaltete Dateien bleiben geschützt")
    command = commands.add_parser("modus", help="Modus der Originale im Git-Index mit dem Bestand vergleichen")
    command.add_argument("name", help="Ordnername der Quelle unter upstream/")
    command.add_argument("--index", action="store_true",
                         help="nur das Modusbit bereits vorgemerkter Originale im Index setzen und nachlesen")
    args = parser.parse_args()
    try:
        if args.befehl == "pruefen":
            upstream = ROOT / "upstream"
            copies = sorted(path for path in upstream.iterdir() if path.is_dir()) if upstream.is_dir() else []
            require(copies, "Keine Quelle unter upstream/")
            for directory in copies:
                print(f"upstream/{directory.name}: {len(verify(directory))} Skillordner am Bestand")
            return
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.name), f"Ungültiger Quellenname: {args.name}")
        directory = guard(ROOT / "upstream" / args.name)
        require(guard(directory / "herkunft.toml").is_file(), f"upstream/{args.name}/herkunft.toml fehlt")
        if args.befehl == "modus":
            index_modes(directory, args.index)
            return
        require(re.fullmatch(r"[0-9a-f]{40}", args.commit), "Commit als vollständige 40-stellige ID angeben")
        location = args.quelle or read_toml(directory / "herkunft.toml").get("url")
        require(filled(location), "Quelle fehlt")
        with opened(location, args.commit) as repo:
            if args.befehl == "vergleichen":
                origin, stock, target, _, report = compare(directory, repo, args.commit)
                show(directory, stock, args.commit, report, skill_report(directory, repo, origin, target, report))
            else:
                adopt(directory, repo, args.commit, args.entscheidung, args.abweichungen_verwerfen)
    except (ValueError, OSError) as error:
        sys.exit(f"Herkunftsfehler: {error}")


if __name__ == "__main__":
    main()
