"""Lokale Tickets gebündelt auf einen Git-Stand abbilden. Nur Navigation, keine Freigabe."""
import argparse
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
T = runpy.run_path(str(HERE / "tickets.py"))
ARCH = HERE.parents[1] / "architektur"
ROOT = ".agentenkatalog/setups/"
ROLES = {"solution": "architektur/agents/architekturleitung/AGENT.md",
         "fach": "architektur/agents/bereichsarchitekt/AGENT.md",
         "bau": "entwicklung/agents/implementierer/AGENT.md"}
TEST = re.compile(r"(?:^|[/._-])(?:_*(?:tests?|specs?)_*|e2e)(?=[/._-]|$)", re.I)


class Problem(ValueError):
    """Diagnose ohne Fremdtext."""


def local(folder, selection, gaps):
    if (not re.fullmatch(r"\.scratch/[a-z0-9][a-z0-9-]*", folder)
            or any(T["linked"](p) for p in (Path(".scratch"), Path(folder), Path(folder) / "plan.json"))):
        raise Problem("Projektpfad .scratch/<vorhaben> ohne Verknüpfungen erforderlich")
    directory = Path(folder)
    tickets, problems = T["load"](directory)
    if not tickets or problems:
        raise Problem("Ticketbestand mit tickets.py pruefen klären")
    source = directory / "plan.json"
    items, plan_id = {}, None
    if source.is_file():
        plan, items, order = T["read_plan"](source)
        verdict = T["approval"](plan, items, order)
        T["apply_plan"](tickets, plan, items, verdict)
        plan_id = verdict[0]
    elif any(t["plan"] for t in tickets.values()):
        raise Problem("Bestätigter Plan fehlt")
    findings, _ = T["check"](tickets)
    if findings:
        gaps.add("Ticketbestand mit tickets.py pruefen klären")
    numbers = {f"{i:02}": row for i, row in tickets.items()}
    keys = sorted(set(selection) if selection else numbers)
    if not set(keys) <= numbers.keys():
        raise Problem("Unbekannte Ticketnummer")
    result = {}
    for key in keys:
        ticket, item = numbers[key], items.get(key, {})
        raw = T["field"](ticket["head"], "Anforderungen")
        ids = [s.strip() for s in raw.split(",")] if raw else item.get("anforderungen", [])
        if not ids or not all(re.fullmatch(r"[\w.-]+", x) for x in ids) or len(set(ids)) != len(ids):
            gaps.add(f"{key} eindeutige Anforderungs-IDs fehlen")
            ids = []
        if ticket.get("held"):
            gaps.add(f"{key} Planprüfung offen")
        if ticket["einwaende"]:
            gaps.add(f"{key} Einwände oder Auflagen prüfen")
        if not all(re.fullmatch(r"[\w.-]+", a) for a in item.get("systeme", [])):
            raise Problem("Ungültige Systemkennung")
        lead = item.get("leitung")
        if lead is not None and not re.fullmatch(r"[\w.-]+", lead):
            raise Problem("Ungültige Federführung")
        result[key] = dict(pfad=ticket["path"].as_posix(), status=ticket["status"], ids=ids, leitung=lead,
                           blocker=[f"{n:02}" for n in ticket["blockers"]],
                           systeme=item.get("systeme", []), einwaende=len(ticket["einwaende"]))
    return result, plan_id, {k: [f"{i:02}" for i in v["blockers"]] for k, v in numbers.items()}


def routes(folder, stamp, blockers, selected, exists, valid, gaps):
    """Der Plan kann weitere geteilte und nachzuprüfende Pfade nennen."""
    path = Path(folder) / "arbeitswege.json"
    if T["linked"](path):
        raise Problem("Verknüpfte Arbeitswege")
    if not path.exists():
        return {}, {}
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=T["unique"])
    if (not stamp or not isinstance(data, dict) or set(data) != {"plan", "folge", "pruefen"}
            or data["plan"] != stamp):
        raise Problem("Arbeitswege am Plan neu prüfen")
    order, checks = {}, {}
    graph = TopologicalSorter(blockers)
    for file, sequence in data["folge"].items():
        if not T["strings"](sequence) or len(sequence) < 2 or not set(sequence) <= blockers.keys():
            raise Problem("Schreibfolge im Plan prüfen")
        for before, after in zip(sequence, sequence[1:]):
            graph.add(after, before)
        if set(sequence) & selected.keys():
            if not exists(file):
                gaps.add(f"Gemeinsamer Pfad fehlt: {file}" if valid(file) else "Ungültiger gemeinsamer Pfad")
            else:
                order[file] = sequence
    try:
        graph.prepare()
    except CycleError:
        raise Problem("Widerspruch zwischen Schreibfolgen oder Vorleistungen") from None
    for key, files in data["pruefen"].items():
        if key not in blockers or not T["strings"](files) or not files:
            raise Problem("Prüfwege zum Ticket fehlen")
        if key in selected:
            checks[key] = []
            for file in files:
                if exists(file):
                    checks[key].append(file)
                else:
                    gaps.add(f"{key} Prüfpfad fehlt: {file}" if valid(file) else f"{key} ungültiger Prüfpfad")
    return order, checks


def ancestry(area, parents):
    path = []
    while area is not None:
        path.append(area)
        area = parents[area]
    return path


def report(args, out, gaps):
    rows, stamp, blockers = local(args.vorhaben, args.nummer, gaps)
    out.update(plan=stamp, tickets=rows)
    if not (ARCH / "tools/belegpfad.py").is_file():
        raise Problem("Partner-Setup architektur fehlt")
    bp = runpy.run_path(str(ARCH / "tools/belegpfad.py"))
    state = bp["state"]
    commit = args.stand or state["git"]("rev-parse", "--verify", "HEAD").decode().strip()
    missing = {}
    tree, view = bp["snapshot"](commit, gaps, missing)
    out["stand"] = commit
    if view.gaps:
        gaps.difference_update(view.gaps)
        raise Problem("Git-Index fehlerhaft, zustandswirkung.py prüfen")
    if not all(re.fullmatch(r"[\w.-]+", k) for k in (*view.parents, *view.objects)):
        raise Problem("Ungültige Bereichs- oder Zustands-ID")
    def exists(path):
        return state["valid_path"](path) and tree.get(path, b"").startswith(b"100")

    out["folge"], out["pruefen"] = routes(args.vorhaben, stamp, blockers, rows, exists, state["valid_path"], gaps)
    roles = {k: ROOT + p for k, p in ROLES.items()}
    for key, path in roles.items():
        if not exists(path):
            gaps.add(f"Rolleneinstieg {key} fehlt")
    out["rollen"] = roles
    selected = {i for t in rows.values() for i in t["ids"]}
    for rid in selected - view.reqs.keys():
        gaps.add(f"{rid} ohne Anforderung")
    selected.intersection_update(view.reqs)
    known = bp["batch"](commit, view, selected, gaps)
    if view.gaps:
        gaps.difference_update(view.gaps)
        raise Problem("Symbolzuordnung mit wirkung.cjs prüfen")
    if not known:
        gaps.add("Keine belastbare Zuordnung")
        return
    groups, paths = defaultdict(set), defaultdict(set)
    refs, states = {}, {}
    owners = set()
    for rid, row in known.items():
        owners.add(row["owner"])
        refs[rid] = [row["owner"], row["ref"], row["line"]]
        for path in row["files"]:
            paths[path].add(rid)
        for symbol in row["symbols"]:
            paths[symbol["file"]].add(rid)
            refs[rid].append(symbol)
        for role in row["roles"]:
            name = role["state"]
            if name not in states:
                owners.add(role["owner"])
                states[name] = dict(owner=role["owner"], **{
                    k: sorted(members) for k, members in view.probes[name].items() if members})
    for key, ticket in rows.items():
        areas = {known[i]["owner"] for i in ticket["ids"] if i in known} | set(ticket["systeme"])
        if ticket["leitung"]:
            areas.add(ticket["leitung"])
        if not areas <= view.parents.keys():
            ticket["systeme"] = sorted(set(ticket["systeme"]) & view.parents.keys())
            gaps.add(f"{key} Planbereich ohne Mandat")
        areas.intersection_update(view.parents)
        owners.update(areas)
        chains = [ancestry(a, view.parents) for a in sorted(areas)]
        ticket["gemeinsam"] = next((p for p in chains[0] if all(p in c for c in chains)), None) if chains else None
        if not ticket["gemeinsam"] and areas:
            gaps.add(f"{key} gemeinsame Instanz offen")
        for rid in ticket["ids"]:
            groups[rid].add(key)
    out["anforderungen"] = refs
    out["zustaende"] = states
    guidelines = view.index.get("guidelines", {})
    if not isinstance(guidelines, dict) or set(guidelines) - {"*"} - view.parents.keys():
        raise Problem("Richtlinien ohne bekannten Geltungsbereich")
    active = {a for owner in owners for a in ancestry(owner, view.parents)}
    out["bereiche"] = {a: dict(rolle="solution" if view.parents[a] is None else "fach",
                               eltern=view.parents[a]) for a in sorted(active)}
    out["richtlinien"] = {}
    for area in sorted(active | {"*"}):
        values = guidelines.get(area, [])
        if not isinstance(values, list) or not all(exists(p) for p in values):
            gaps.add(f"{area} Richtlinienpfad fehlt oder ungültig")
        elif values:
            out["richtlinien"][area] = sorted(set(values))
    for owner in owners:
        if not any(a in out["richtlinien"] for a in ["*", *ancestry(owner, view.parents)]):
            gaps.add(f"{owner} Richtlinien offen")
    tests, shared = {}, {}
    for path, bound in sorted(paths.items()):
        touched = sorted(set().union(*(groups[i] for i in bound)))
        if len(touched) > 1:
            shared[path] = touched
        if TEST.search(path):
            tests[path] = sorted(bound)
    for rid in selected - {i for ids in tests.values() for i in ids}:
        gaps.add(f"{rid} kein direkter Testpfad erkannt")
    omitted = {}
    for path, bound in sorted(missing.items()):
        if bound & selected:
            omitted[path] = sorted(bound & selected)
    if omitted:
        gaps.add(f"{len(omitted)} betroffene Dateien fehlen")
    out["fehlende_dateien"] = omitted
    out["weitere_fehlende_dateien"] = len(missing) - len(omitted)
    out["gemeinsame_pfade"] = shared
    out["pfade"] = {p: sorted(ids) for p, ids in sorted(paths.items()) if p not in tests}
    out["testpfade"] = tests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vorhaben")
    parser.add_argument("nummer", nargs="*")
    parser.add_argument("--stand", help="volle Git-Commit-ID, sonst HEAD")
    parser.add_argument("--kurz", action="store_true", help="Pfadlisten als Anzahlen ausgeben")
    args = parser.parse_args()
    out, gaps = {}, set()
    try:
        report(args, out, gaps)
    except (OSError, subprocess.SubprocessError, RecursionError):
        gaps.add("Lokale Quelle oder Git-Werkzeug nicht lesbar")
    except Problem as error:
        gaps.add(str(error))
    except (ValueError, KeyError, TypeError, AttributeError):
        # Aus Fremddaten keine absoluten Pfade, Originaltexte oder Befehle weiterreichen.
        gaps.add("Bindung, Plan und Ticketdaten prüfen")
    if args.kurz:
        for field in ("pfade", "testpfade", "fehlende_dateien", "gemeinsame_pfade"):
            if field in out:
                out[field] = len(out[field])
    out["luecken"] = sorted(gaps)
    print(json.dumps(out, ensure_ascii=True, separators=(",", ":"), sort_keys=True))
    return int(bool(gaps))


if __name__ == "__main__":
    sys.exit(main())
