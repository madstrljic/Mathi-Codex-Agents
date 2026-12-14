"""Lokale GitHub-Workflow-Inventur am vollständigen Commit, ab Python 3.11.

Aus vertrautem Katalog mit python -I aufrufen. Optional PyYAML im Interpreter.
Exit 0 liefert auch Teilergebnisse, Exit 2 meldet Eingabe- oder Git-Fehler.
match bewertet nur den statischen Trigger für die angegebenen Ereignisdaten.
Kein Runner, keine vollständige Syntaxprüfung, keine Aussage zum Remote-Stand.

Grundlage (undatierte GitHub-Referenzen, geprüft am 12.12.2026):
https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations
"""

import argparse
from fnmatch import fnmatchcase
from graphlib import CycleError, TopologicalSorter
import json
import os
import re
import subprocess

try:
    import yaml
except ImportError:
    yaml = None

PR = {"pull_request", "pull_request_target"}
ISSUE = {"issues", "issue_comment"}
DEFAULT_TYPES = ["opened", "synchronize", "reopened"]
PR_TYPES = {
    *DEFAULT_TYPES, "assigned", "unassigned", "labeled", "unlabeled", "edited", "closed",
    "converted_to_draft", "locked", "unlocked", "enqueued", "dequeued", "milestoned",
    "demilestoned", "ready_for_review", "review_requested", "review_request_removed",
    "auto_merge_enabled", "auto_merge_disabled",
}
ACTIVITIES = {
    "pull_request": PR_TYPES,
    "pull_request_target": PR_TYPES,
    "issue_comment": {"created", "edited", "deleted"},
    "issues": {
        "opened", "edited", "deleted", "transferred", "pinned", "unpinned", "closed", "reopened",
        "assigned", "unassigned", "labeled", "unlabeled", "locked", "unlocked", "milestoned",
        "demilestoned", "typed", "untyped", "field_added", "field_removed", "status_changed",
    },
}
NO_YAML = "PyYAML fehlt im Interpreter. Nur Dateiinventar möglich."
SCOPE = ("Nur statische Trigger am Commit. Lauf, Jobstatus, Berechtigungen, Remote-Stand und "
         "Diff-Grenzen bleiben offen. Risikohinweise sind unvollständig. Keine Freigabe.")


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")
    cmd = ["git", "--no-pager", "--no-replace-objects", "--no-optional-locks",
           "-C", os.fspath(repo), *args]
    try:
        return subprocess.run(cmd, check=True, capture_output=True, env=env,
                              stdin=subprocess.DEVNULL, timeout=30).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"Lokales Git kann {args[0]} nicht ausführen. Repository, Objekte und Git-Version prüfen.") from exc


def _document(data, gaps):
    # BaseLoader erhält insbesondere den Schlüssel „on“ als Text.
    class Loader(yaml.BaseLoader):
        env_anchors = set()

        def compose_node(self, parent, index):
            token = self.peek_event()
            if getattr(token, "tag", None):
                raise ValueError("YAML-Tags nicht unterstützt.")
            if not token.anchor:
                return super().compose_node(parent, index)
            # Nur flaches env zulassen. Einen Verweis nie expandieren.
            if not isinstance(index, yaml.ScalarNode) or index.value != "env":
                raise ValueError("YAML-Anker und Aliase außerhalb env nicht unterstützt.")
            if isinstance(token, yaml.AliasEvent) and token.anchor in self.env_anchors:
                self.get_event()
                return yaml.MappingNode("tag:yaml.org,2002:map", [])
            if not isinstance(token, yaml.MappingStartEvent):
                raise ValueError("Unbekannter oder rekursiver YAML-Verweis.")
            node = super().compose_node(parent, index)
            if any(not isinstance(value, yaml.ScalarNode) for _, value in node.value):
                raise ValueError("Verschachtelter YAML-Anker.")
            self.env_anchors.add(token.anchor)
            gaps.append("env-Anker nicht ausgewertet.")
            return node

        def construct_mapping(self, node, deep=False):
            result = {}
            for key, value in node.value:
                if not isinstance(key, yaml.ScalarNode) or key.value == "<<" or key.value in result:
                    raise ValueError("Komplexer, zusammengeführter oder doppelter YAML-Schlüssel.")
                result[key.value] = self.construct_object(value, deep=deep)
            return result

    try:
        doc = yaml.load(data, Loader=Loader)
    except (yaml.YAMLError, RecursionError, UnicodeError, OverflowError) as exc:
        raise ValueError("YAML unlesbar oder zu tief verschachtelt.") from exc
    if not isinstance(doc, dict):
        raise ValueError("Kein Workflow-Objekt.")
    return doc


def _strings(value, key):
    if not isinstance(value, list) or not value or not all(isinstance(s, str) and s.strip() for s in value):
        raise ValueError(f"{key} fehlt oder ist keine gefüllte Textliste.")
    return value


def _events(on):
    if isinstance(on, str):
        on = [on]
    if isinstance(on, list):
        if len(set(_strings(on, "on"))) != len(on):
            raise ValueError("Doppeltes Ereignis.")
        on = dict.fromkeys(on, "")
    if not isinstance(on, dict) or not on:
        raise ValueError("on fehlt oder ist leer.")
    if any(not re.fullmatch("[a-z][a-z0-9_]*", key) for key in on):
        raise ValueError("Ereignisname nicht auswertbar.")
    return {key: {} if value == "" else value for key, value in on.items()}


def _glob(value, pattern):
    # Nur * je Segment und ** als ganzes Segment. Kein Regex aus fremdem Text.
    parts = value.split("/")
    positions = {0}
    segments = pattern.split("/")
    for index, segment in enumerate(segments):
        if segment == "**":
            # „docs/**“ setzt den Schrägstrich voraus, „**/file“ darf im Stamm liegen.
            start = min(positions) + (index == len(segments) - 1)
            positions = range(start, len(parts) + 1)
        else:
            positions = {i + 1 for i in positions if i < len(parts) and fnmatchcase(parts[i], segment)}
        if not positions:
            return False
    return len(parts) in positions


def _validate_filters(config):
    # Widersprüche gelten für das Ereignis, auch wenn z. B. ein Tag den Pfadfilter überspringt.
    for key in ("branches", "tags", "paths"):
        ignore = key + "-ignore"
        if key in config and ignore in config:
            raise ValueError(f"{key} und {ignore} zugleich.")
        if key in config or ignore in config:
            patterns = _strings(config.get(key, config.get(ignore)), key)
            if all(p.startswith("!") for p in patterns):
                raise ValueError(f"Positives Muster für {key} fehlt.")


def _filter(config, key, values):
    ignore = key + "-ignore"
    if key not in config and ignore not in config:
        return True
    if values is None:
        raise ValueError(f"Angabe für {key} fehlt.")
    selected = set(values) if ignore in config else set()
    for raw in config.get(key, config.get(ignore)):
        pattern = raw.removeprefix("!")
        if (not pattern or (raw != pattern and ignore in config) or pattern.startswith("!")
                or any(c in pattern for c in r"[]?+\${}()")
                or any("**" in p and p != "**" for p in pattern.split("/"))):
            raise ValueError(f"Nicht unterstütztes Muster in {key}: {raw}")
        for value in values:
            if _glob(value, pattern):
                if ignore in config or pattern != raw:
                    selected.discard(value)
                else:
                    selected.add(value)
    return bool(selected)


def _match(events, event, action, branch, tag, paths):
    if event is None:
        return "inventar", "Kein Ereignis angefragt."
    if event not in events:
        return "nein", f"{event} fehlt in on."
    config = events[event]
    if not isinstance(config, dict):
        raise ValueError(f"Konfiguration für {event} nicht unterstützt.")
    if event in {"workflow_dispatch", "workflow_call"}:
        permitted = {"inputs"} if event == "workflow_dispatch" else {"inputs", "secrets", "outputs"}
        if config.keys() - permitted:
            raise ValueError(f"Unbekannte Angaben für {event}.")
        return "ja", "Manueller Trigger deklariert." if event == "workflow_dispatch" else "Wiederverwendbar."
    if event not in PR | ISSUE | {"push"}:
        raise ValueError(f"{event} ist deklariert, Auswertung nicht unterstützt.")
    allowed = set() if event in ISSUE else {"branches", "branches-ignore", "paths", "paths-ignore"}
    allowed.update({"tags", "tags-ignore"} if event == "push" else {"types"})
    if config.keys() - allowed:
        raise ValueError(f"Unbekannte Filter für {event}.")
    _validate_filters(config)
    if event in ACTIVITIES and action and action not in ACTIVITIES[event]:
        raise ValueError(f"Unbekannte Aktion für {event}: {action}.")
    if event in PR or "types" in config:
        types = _strings(config.get("types", DEFAULT_TYPES), "types")
        if set(types) - ACTIVITIES[event]:
            raise ValueError(f"Unbekannte Aktivität in types für {event}.")
        if not action:
            raise ValueError(f"Aktion für {event} fehlt.")
        if action not in types:
            return "nein", f"Aktion außerhalb von {types}."
    if event in ISSUE:
        return "ja", "Ereignis und Aktivität passen."
    if event == "push" and not (branch or tag):
        raise ValueError("push ohne Branch oder Tag.")
    key, other = ("tags", "branches") if tag else ("branches", "tags")
    if not {key, key + "-ignore"} & config.keys() and {other, other + "-ignore"} & config.keys():
        return "nein", f"Nur {other} definiert."
    ref = tag or branch
    if not _filter(config, key, [ref] if ref else None):
        return "nein", f"{key} schließt {ref} aus."
    if not tag and {"paths", "paths-ignore"} & config.keys():
        if paths is not None and len(paths) > 3000:
            raise ValueError("Diff oberhalb der GitHub-Dateigrenze.")
        if not _filter(config, "paths", paths):
            return "nein", "Kein ausgewählter Pfad."
    return "ja", "Ereignis und ausgewertete Filter passen."


def _jobs(jobs, gaps):
    if not isinstance(jobs, dict) or not jobs:
        raise ValueError("jobs fehlt oder ist leer.")
    result = {}
    for name, job in jobs.items():
        if not isinstance(job, dict) or not re.fullmatch("[a-zA-Z_][a-zA-Z0-9_-]*", name):
            raise ValueError("Job nicht lesbar.")
        needs = job.get("needs", [])
        if "needs" in job:
            needs = _strings([needs] if isinstance(needs, str) else needs, "needs")
            if set(needs) - jobs.keys():
                gaps.append(f"{name}: unbekannter Vorgänger.")
            gaps.append(f"{name}: Ergebnisse von needs offen.")
        steps = job.get("steps", [])
        if not isinstance(steps, list) or not all(isinstance(step, dict) for step in steps):
            raise ValueError(f"{name}: steps nicht lesbar.")
        if "if" in job or any("if" in step for step in steps):
            gaps.append(f"{name}: if nicht ausgewertet.")
        if "uses" in job:
            if "steps" in job or "runs-on" in job:
                raise ValueError(f"{name}: Workflow-Aufruf mit steps oder runs-on.")
            if not isinstance(job["uses"], str) or not job["uses"].strip():
                raise ValueError(f"{name}: Workflow-Aufruf ohne Ziel.")
            gaps.append(f"{name}: aufgerufener Workflow nicht aufgelöst.")
        elif not steps:
            raise ValueError(f"{name}: weder steps noch aufgerufener Workflow.")
        elif not job.get("runs-on"):
            raise ValueError(f"{name}: runs-on fehlt.")
        for index, step in enumerate(steps, 1):
            task = step.get("uses", step.get("run"))
            if len(step.keys() & {"uses", "run"}) != 1 or not isinstance(task, str) or not task.strip():
                raise ValueError(f"{name}: Schritt {index} braucht genau eine Angabe run oder uses mit Inhalt.")
        result[name] = {"needs": needs, "if": job.get("if"), "uses": job.get("uses"),
                        "actions": [s["uses"] for s in steps if "uses" in s]}
    try:
        TopologicalSorter({name: job["needs"] for name, job in result.items()}).prepare()
    except CycleError:
        gaps.append("Zyklus in needs.")
    return result


def _inspect(repo, entry, query):
    metadata, raw_path = entry.split(b"\t", 1)
    mode, kind, oid, size = metadata.decode("ascii").split()
    path = raw_path.decode("utf-8", "surrogateescape")
    gaps, risks = [], []
    item = dict(path=path, blob=oid if kind == "blob" else None, events=[], filters={},
                jobs={}, risks=risks, open=gaps, match="offen")
    try:
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError("Kein regulärer Workflow-Blob.")
        if yaml is None:
            raise ValueError(NO_YAML)
        if int(size) > 1024 * 1024:
            raise ValueError("Blob größer als 1 MiB.")
        data = _git(repo, "cat-file", "blob", oid).decode("utf-8-sig")
        if re.search(r"\bdeploy\b|terraform\s+apply|kubectl\s+apply", path + data, re.I):
            risks.append("Deploy möglich")
        if re.search(r"publish|gh\s+release|docker\s+push|packages:\s*write|push:\s*true", path + data, re.I):
            risks.append("Publish möglich")
        if "${{" in data:
            gaps.append("Ausdrücke nicht ausgewertet.")
        doc = _document(data, gaps)
        events = _events(doc.get("on"))
        item["events"] = list(events)
        item["filters"] = {key: value for key, value in events.items() if key in PR | ISSUE | {"push"}}
        if ISSUE & events.keys():
            gaps.append("Issue-Ereignis. Standardbranch prüfen.")
        if "workflow_dispatch" in events:
            gaps.append("Manuell. Standardbranch und Eingaben prüfen.")
        if "workflow_call" in events:
            gaps.append("Wiederverwendbar. Aufrufer und Eingaben prüfen.")
        if "pull_request_target" in events:
            risks.append("pull_request_target im Kontext des Basisprojekts")
            gaps.append("pull_request_target: Workflow am Standardbranch des Basisprojekts prüfen.")
        item["jobs"] = _jobs(doc.get("jobs"), gaps)
        item["match"], item["reason"] = _match(events, **query)
    except ValueError as exc:
        item["reason"] = str(exc)
        gaps.append(str(exc))
    return item


def inspect_workflows(repo, commit, *, event=None, action=None, branch=None, tag=None, paths=None):
    """branch ist das PR-Ziel. paths ist die vollständige Liste geänderter Git-Pfade oder None."""
    if not re.fullmatch(r"[a-fA-F0-9]{40}(?:[a-fA-F0-9]{24})?", commit):
        raise ValueError("Vollständige Commit-ID erforderlich.")
    if any(v is not None and not re.fullmatch("[a-z][a-z0-9_]*", v) for v in (event, action)):
        raise ValueError("Ereignis und Aktion in GitHub-Schreibweise angeben.")
    if any(ref is not None and (not ref.strip() or ref.startswith("refs/")) for ref in (branch, tag)):
        raise ValueError("Kurzen Branch- oder Tagnamen ohne refs/ angeben.")
    if (branch and tag) or (tag and event in PR) or (not event and any((action, branch, tag, paths))):
        raise ValueError("Widersprüchliche Ereignisangaben.")
    if action and event in {"push", "workflow_dispatch", "workflow_call"}:
        raise ValueError(f"{event} hat keine eigene Aktivität.")
    if paths is not None and (not isinstance(paths, list) or any(
        not isinstance(p, str) or "\\" in p or re.match("^[a-zA-Z]:/", p) or {"", ".", ".."} & set(p.split("/"))
        for p in paths
    )):
        raise ValueError("Relative Git-Pfade mit / ab Projektwurzel als Liste angeben.")
    commit = commit.lower()
    if _git(repo, "rev-parse", "--show-prefix", "--verify", commit + "^{commit}").splitlines() != [b"", commit.encode()]:
        raise ValueError("Projektwurzel und eindeutigen Commit angeben.")
    query = dict(event=event, action=action, branch=branch, tag=tag, paths=paths)
    tree = _git(repo, "ls-tree", "-lz", commit, "--", ".github/workflows/")
    files = [_inspect(repo, entry, query) for entry in tree.split(b"\0") if entry.endswith((b".yml", b".yaml"))]
    gaps = [] if yaml else [NO_YAML]
    if not files:
        gaps.append("Keine Workflow-Datei unter .github/workflows/ am Commit.")
    return dict(commit=commit, **query, yaml=yaml.__version__ if yaml else None,
                workflows=files, open=gaps, scope=SCOPE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="Lokale Git-Projektwurzel")
    parser.add_argument("commit", help="Vollständige Commit-ID")
    parser.add_argument("--event", help="Ohne Ereignis nur Inventar")
    parser.add_argument("--action", help="Issue- oder PR-Aktion, z. B. opened")
    parser.add_argument("--branch", help="PR-Ziel oder gepushter Branch")
    parser.add_argument("--tag", help="Gepushtes Tag")
    parser.add_argument("--path", action="append", dest="paths", help="Je geändertem Git-Pfad einmal angeben")
    try:
        print(json.dumps(inspect_workflows(**vars(parser.parse_args())), indent=2))
    except ValueError as error:
        parser.error(str(error))
