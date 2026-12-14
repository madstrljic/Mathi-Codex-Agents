"""Gibt den aus der lokalen Auswahl abgeleiteten Teil von skillwege.md aus."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path("upstream/mattpocock-skills")


def reference_path(skill):
    return "docs/" + skill["pfad"].removeprefix("skills/") + ".md"


def inventory(repo=None):
    from shared.tools.check_catalog import skill_calls

    base = ROOT / SOURCE
    source = json.loads((base / "bestand.json").read_bytes())
    selection = tomllib.loads((base / "zuordnung.toml").read_text(encoding="utf-8"))["skill"]
    names = {Path(skill["pfad"]).name for skill in selection}
    routes = Counter(item["einsatz"] for item in selection)
    active = [item for item in selection if item["einsatz"] == "setup"]
    documented = sum(item["dokumentiert"] for item in selection)
    triggers = Counter(item["aufruf"] for item in active)
    calls = {}
    for skill in active:
        path = base / skill["pfad"]
        body = "\n".join(f.read_text(encoding="utf-8") for f in path.rglob("*.md"))
        calls[path.name] = sorted(skill_calls(body, names))
    pin = source["commit"]
    if repo is not None:
        files = subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(repo), "ls-tree", "-r", "--name-only", "-z", pin, "docs"]
        ).decode("utf-8").split("\0")
        missing = {reference_path(item) for item in selection if item["dokumentiert"]} - set(files)
        if missing:
            raise ValueError(f"Quellanleitung am Pin fehlt: {sorted(missing)}")
    lines = [
        f"[{source['quelle']} · {pin[:10]}]({source['url']}/tree/{pin}) · "
        f"{len(selection)} Ordner · {documented} dokumentiert · {len(active)} Originale aktiv · "
        f"{routes['ersetzt']} lokal ersetzt · {routes['auf-auftrag']} inaktiv",
        "",
        f"{triggers['nutzer']} durch Nutzerauftrag · {triggers['modell']} für bedarfsweise Modellaufrufe · "
        f"{sum(map(len, calls.values()))} feste Folgeaufrufe über das Skill-Werkzeug",
        "",
        "| Original | Gruppe | Nutzung hier | Feste Folgeaufrufe |",
        "| --- | --- | --- | --- |",
    ]
    for item in selection:
        path = SOURCE / item["pfad"]
        original = f"[{path.name}](../../{path.as_posix()}/SKILL.md)"
        if item["dokumentiert"]:
            original += f" · [Anleitung]({source['url']}/blob/{pin}/{reference_path(item)})"
        if item["einsatz"] == "ersetzt":
            local = item["lokal"]
            usage = f"Ersatz durch [{Path(local).parent.name}](../../{local})"
        elif item["einsatz"] == "setup":
            usage = item["aufruf"].capitalize()
        else:
            usage = "Inaktiv"
        following = ", ".join(calls.get(path.name, [])) or "–"
        lines.append(f"| {original} | {item['gruppe']} | {usage} | {following} |")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quelle", type=Path, help="Quellanleitungen am Pin im lokalen Git-Klon nachweisen")
    print(inventory(parser.parse_args().quelle))
