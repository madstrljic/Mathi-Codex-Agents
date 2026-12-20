"""Direkte Belege am selben Git-Stand. Keine Wirkungsanalyse oder Freigabe."""

import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
state = runpy.run_path(str(HERE / "zustandswirkung.py"))


def external_node():
    binary = "node.exe" if os.name == "nt" else "node"
    for folder in map(Path, os.get_exec_path()):
        path = folder / binary
        if (path.is_absolute() and not path.is_relative_to(Path.cwd())
                and path.is_file() and os.access(path, os.X_OK)
                and not path.resolve().is_relative_to(Path.cwd())):
            return path.resolve()
    raise ValueError("Node über absoluten PATH-Eintrag außerhalb des Projekts erforderlich")


def declarations(commit, pinned, gaps):
    node = external_node()
    env = {k: os.environ[k] for k in ("SystemRoot", "PATH", "ARCH_TYPESCRIPT") if k in os.environ}

    def call(*args):
        run = subprocess.run([node, HERE / "wirkung.cjs", *args], env=env, capture_output=True)
        report = json.loads(run.stdout)
        if run.returncode not in (0, 1):
            raise ValueError(report.get("error", "Compileraufruf fehlgeschlagen"))
        side = report.get("I", report)
        if side["commit"] != commit or bool(side["gaps"]) != bool(run.returncode):
            raise ValueError("Widersprüchlicher Compilerbericht")
        gaps.update(side["gaps"])
        return side

    if pinned:
        call("--bindings", commit)
    return call("--stellen", commit, commit)["symbols"]


class Evidence(state["View"]):
    """Im Altbestand nur nachweisbare Dateibindungen weiterreichen."""

    def __init__(self, tree, gaps, missing):
        self.partial, self.missing = gaps, missing
        super().__init__("I", tree, set(), set())

    def read(self, path, sections):
        if path == state["STATES"] and path not in self.tree:
            self.partial.add(f"{path} fehlt, Zustandsrollen offen")
            return {"objects": {}}
        return super().read(path, sections)

    def assignments(self):
        files = self.index["files"]
        pins = self.index.get("fingerprints")
        for path in list(files):
            if path not in self.tree and path not in self.index["symbols"] and state["valid_path"](path):
                self.missing[path] = self.members(path, files.pop(path), True)
                if isinstance(pins, dict):
                    pins.pop(path, None)
        super().assignments()


def original(text, rid, gaps):
    token = re.escape(rid)
    lines = [n for n, line in enumerate(text.split("\n"), 1)
             if re.match(token + r"(?=\s|\||$)", line.strip().lstrip("|").strip())]
    if len(lines) > 1:
        gaps.add(f"{rid} Kriterienzeile mehrdeutig")
        return None
    if lines:
        return lines[0]
    match = re.search(r"(?<![\w.-])" + token + r"(?![\w.-])", text)
    return text.count("\n", 0, match.start()) + 1


def snapshot(commit, gaps, missing):
    fmt, prefix, inside = state["git"]("rev-parse", "--show-object-format", "--show-prefix",
                                       "--is-inside-work-tree").splitlines()
    if prefix or inside != b"true":
        raise ValueError("Aus der Git-Wurzel aufrufen")
    tree = state["entries"](commit, {b"sha1": 40, b"sha256": 64}.get(fmt))
    view = Evidence(state["snapshot"](tree, ()), gaps, missing)
    gaps.update(view.gaps)
    return tree, view


def lookup(commit, query, gaps, missing):
    _, view = snapshot(commit, gaps, missing)
    if view.gaps:
        return {}
    files, symbols = view.index["files"], view.index["symbols"]
    if sum(query in table for table in (view.reqs, view.objects, files, missing, symbols)) > 1:
        raise ValueError(f"{query} mehrdeutig")
    ids = {query} if query in view.reqs else set(files.get(query, symbols.get(query, [])))
    for members in view.probes.get(query, {}).values():
        ids.update(members)
    if not ids:
        raise ValueError(f"{query} unbekannt oder ohne direkte Zuordnung")
    return batch(commit, view, ids, gaps)


def batch(commit, view, ids, gaps):
    """Ein Snapshot und höchstens eine gemeinsame Deklarationsprüfung je Abruf."""
    files, symbols = view.index["files"], view.index["symbols"]

    selected = {key for key, bound in symbols.items() if ids.intersection(bound)}
    locations = declarations(commit, "fingerprints" in view.index, view.gaps) if selected else {}
    if view.gaps:
        gaps.update(view.gaps)
        return {}
    result = {}
    for rid in sorted(ids):
        req = view.reqs[rid]
        ref = req["ref"]
        line = original(view.tree[ref].decode("utf-8-sig"), rid, gaps)
        result[rid] = dict(owner=req["owner"], ref=ref, line=line, roles=[], symbols=[], files=[])
    for obj, roles in sorted(view.probes.items()):
        for role, members in roles.items():
            for rid in sorted(ids & members.keys()):
                result[rid]["roles"].append(dict(state=obj, owner=view.objects[obj]["owner"],
                                                 role=role, purpose=members[rid]))
    for path, bound in sorted(files.items()):
        for rid in ids.intersection(bound):
            result[rid]["files"].append(path)
    for key in sorted(selected):
        location = locations.get(key)
        if not location or set(location["ids"]) != set(symbols[key]):
            raise ValueError(f"{key} Deklaration oder Zuordnung ungeklärt")
        for rid in ids.intersection(symbols[key]):
            result[rid]["symbols"].append({k: location[k] for k in ("file", "name", "start", "end")})
    for rid, row in result.items():
        if not row["files"] and not row["symbols"]:
            gaps.add(f"{rid} ohne Datei- oder Symbolbindung")
    return result


def main(args):
    compact = args[:1] == ["--kurz"]
    if compact:
        args = args[1:]
    gaps, missing = set(), {}
    report = dict(commit="", query="", requirements={})
    try:
        if len(args) != 2 or not state["name"](args[1]):
            raise ValueError("Aufruf mit [--kurz] vollständiger Commit-ID und ID, Pfad#Symbol oder Pfad")
        report["commit"], report["query"] = args
        report["requirements"] = lookup(*args, gaps, missing)
    except (ValueError, OSError, subprocess.SubprocessError, RecursionError) as error:
        gaps.add(str(error))
    gaps.update(f"{p} Datei fehlt" for p in missing)
    if compact:
        # Nur fehlende Fremdpfade kürzen. Betroffene IDs und direkt erfragte Pfade bleiben sichtbar.
        other = sorted(p for p, ids in missing.items() if p != report["query"] and ids.isdisjoint(report["requirements"]))
        report.update(gap_count=len(gaps), omitted_files=len(other[5:]))
        gaps.difference_update(f"{p} Datei fehlt" for p in other[5:])
    return dict(report, gaps=sorted(gaps))


if __name__ == "__main__":
    report = main(sys.argv[1:])
    print(json.dumps(report, sort_keys=True))
    sys.exit(1 if report["gaps"] else 0)
