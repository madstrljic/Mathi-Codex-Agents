"""Fachliche Zustandswirkungen zweier Git-Stände. Keine Produktfreigabe."""

from collections import Counter, defaultdict, deque
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


INDEX = "architektur/wirkung.json"
STATES = "architektur/zustaende.json"
ROLES = ("writers", "readers", "guards")
RELATIONS = {"reports_to", "contains", "reads", "writes", "uses", "observes", "triggers"}
RECORD = re.compile(r"\.scratch/[a-z0-9][a-z0-9-]*/(?:issues/[0-9]{2,}-[a-z0-9][a-z0-9-]*\.md"
                    r"|aenderung(?:/[0-9]{2,})?\.md|plan\.json|spec\.md|map\.md)")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"doppelter Schlüssel {key}")
        result[key] = value
    return result


def invalid_constant(token):
    raise ValueError(f"ungültige JSON-Zahl {token}")


def name(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def names(values):
    return isinstance(values, list) and all(map(name, values))


def valid_path(path):
    return (name(path) and path not in (INDEX, STATES)
            and not re.search(r'[\x00-\x1f\\:*?"<>|]', path)
            and all(p and not p.endswith((".", " ")) and p.casefold() != ".git" for p in path.split("/")))


def valid_transition(t, requires):
    return (isinstance(t, dict) and all(name(t.get(k)) for k in ("from", "event", "to"))
            and names(t.get("guards")) and set(t["guards"]) <= set(requires)
            and names(t.get("steps")) and t["steps"])


def document(tree, path):
    if not isinstance(tree.get(path), bytes):
        raise ValueError("kein lesbarer regulärer Git-Blob")
    data = json.loads(tree[path].decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=invalid_constant)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Schema v1 erforderlich")
    return data


class View:
    """Einseitige Kanten. Erst nach der Traversierung werden die Ergebnisse vereinigt."""

    def __init__(self, side, tree, gaps, reviewable):
        self.side, self.tree, self.gaps = side, tree, gaps
        self.reviewable = reviewable
        self.edges = defaultdict(list)
        self.sources = defaultdict(list)
        self.links = set()
        self.bindings = {}
        self.recheck = {}
        self.probes = {}
        self.reached = set()
        self.index = self.read(INDEX, ("parents", "requirements", "files", "symbols"))
        self.parents = self.index["parents"]
        self.reqs = self.index["requirements"]
        self.objects = self.read(STATES, ("objects",))["objects"]
        self.areas()
        self.requirements()
        self.states()
        self.assignments()

    def gap(self, message):
        self.gaps.add(f"{self.side} {message}")

    def review(self, message):
        self.reviewable.add(f"{self.side} {message}")

    def read(self, path, sections):
        try:
            data = document(self.tree, path)
        except (ValueError, RecursionError) as error:
            if self.side == "B" and path not in self.tree and STATES not in self.tree:
                self.review(f"{path} Erstaufnahme prüfen")
            else:
                self.gap(f"{path} {error}")
            return {k: {} for k in sections}
        if path == STATES and set(data) != {"version", "objects"}:
            self.gap(f"{path} unbekanntes Feld")
        for key in sections:
            if not isinstance(data.get(key), dict):
                self.gap(f"{path} {key} muss ein Objekt sein")
                data[key] = {}
        return data

    def check_cycle(self, key, graph):
        try:
            TopologicalSorter({k: sorted(graph[k]) for k in sorted(graph)}).prepare()
        except CycleError as error:
            self.gap(f"{key} Zyklus {' → '.join(error.args[1])}")

    def areas(self):
        up = {a: set() for a in self.parents}
        for area, parent in self.parents.items():
            if not name(area):
                self.gap(f"{INDEX} ungültige Bereichs-ID {area!r}")
            if parent is not None:
                if not name(parent) or parent not in up:
                    self.gap(f"{area} unbekannter Elternbereich {parent}")
                else:
                    up[area].add(parent)
                    self.edges["owners", area].append(("parent", "owners", parent))
        relations = self.index.get("relations", [])
        if not isinstance(relations, list):
            self.gap(f"{INDEX} relations muss eine Liste sein")
            relations = []
        for i, link in enumerate(relations):
            if not isinstance(link, dict) or not all(name(link.get(k)) for k in ("kind", "from", "to")):
                self.gap(f"{INDEX} relations[{i}] ungültig")
                continue
            kind, a, b = link["kind"], link["from"], link["to"]
            if kind not in RELATIONS or a not in up or b not in up:
                self.gap(f"{INDEX} relations[{i}] unbekannte Beziehung {a} {kind} {b}")
                continue
            self.links.add((kind, a, b))
            if kind in ("contains", "reports_to"):
                child, parent = (b, a) if kind == "contains" else (a, b)
                up[child].add(parent)
                self.edges["owners", child].append(("contained_by" if kind == "contains" else kind,
                                                    "owners", parent))
            else:
                self.edges["area", a].append(("area." + kind, "scope", b))
                self.edges["area", b].append(("inverse." + kind, "scope", a))
        self.check_cycle("parents", up)

    def owner(self, kind, key, row):
        area = row.get("owner")
        if not name(area) or area not in self.parents:
            self.gap(f"{key} unbekannter Eigentümer {area}")
            return
        self.edges[kind, key].append(("owner", "area", area))
        if kind == "impact":
            self.edges["ids", key].append(("owner", "owners", area))
        self.edges["scope", area].append(("owns", kind, key))

    def members(self, key, values, mandatory=False):
        if not names(values) or (mandatory and not values):
            self.gap(f"{key} ungültige ID-Liste")
            return set()
        known = set()
        for value in values:
            if value not in self.reqs:
                self.gap(f"{key} unbekannte ID {value}")
            else:
                known.add(value)
        return known

    def requirements(self):
        refs, deps = {}, {}
        for rid, row in self.reqs.items():
            if not re.fullmatch(r"[\w.-]+", rid) or not isinstance(row, dict):
                self.gap(f"{INDEX} ungültige Anforderung {rid}")
                continue
            self.owner("impact", rid, row)
            if names(row.get("requires")):
                row["requires"] = sorted(set(row["requires"]))
            deps[rid] = self.members(f"{rid} requires", row.get("requires"))
            for other in deps[rid]:
                self.edges["impact", other].append(("consumer", "impact", rid))
                self.edges["ids", rid].append(("requires", "ids", other))
            if "transitions" in row:
                ts = row["transitions"]
                if not isinstance(ts, list) or not ts or not all(valid_transition(t, deps[rid]) for t in ts):
                    self.gap(f"{rid} Übergang oder Vorbedingung ungeklärt")
            ref = row.get("ref")
            if not valid_path(ref):
                self.gap(f"{rid} ungültiger Belegpfad {ref}")
                continue
            self.sources[ref].append(("reference", rid))
            if ref not in refs:
                try:
                    refs[ref] = set(re.findall(r"[\w.-]+", self.tree[ref].decode("utf-8")))
                except (KeyError, AttributeError, UnicodeError):
                    refs[ref] = set()
            if rid not in refs[ref]:
                self.gap(f"{ref} Beleg fehlt für {rid}")
            else:
                self.edges["ids", rid].append(("ref", "files", ref))
        self.check_cycle("requires", deps)

    def role_purposes(self, key, texts, members):
        if not isinstance(texts, dict):
            self.gap(f"{key} erwartet ID und Zweck")
            return dict.fromkeys(members)
        for rid in texts.keys() - members:
            self.gap(f"{key} {rid} ohne Zuordnung")
        result = {}
        for rid in sorted(members):
            text = texts.get(rid)
            if not name(text):
                self.gap(f"{key} {rid} Zweck fehlt oder ungültig")
                text = None
            result[rid] = text
        return result

    def states(self):
        for state, row in self.objects.items():
            if not name(state) or not isinstance(row, dict) or row.keys() - {"purposes"} != {"owner", *ROLES}:
                self.gap(f"{STATES} ungültiger Zustand {state}")
                continue
            self.owner("states", state, row)
            purposes = row.get("purposes")
            if "purposes" in row and not isinstance(purposes, dict):
                self.gap(f"{state} purposes muss ein Objekt sein")
                purposes = None
            if purposes and purposes.keys() - set(ROLES):
                self.gap(f"{state} purposes enthält unbekannte Rollen")
            self.probes[state] = {}
            for role in ROLES:
                # Die Reihenfolge von Beteiligten ändert die Bedeutung einer Rolle nicht.
                if names(row[role]):
                    row[role] = sorted(set(row[role]))
                members = self.members(f"{state} {role}", row[role], role == "writers")
                if purposes is None:
                    self.probes[state][role] = dict.fromkeys(members)
                else:
                    texts = purposes.setdefault(role, {})  # Leere Rollen sind optional.
                    self.probes[state][role] = self.role_purposes(f"{state} purposes {role}", texts, members)
                for rid in members:
                    self.edges["states", state].append((role, "impact", rid))
                    if role != "readers":
                        self.edges["impact", rid].append(("writes" if role == "writers" else "guards",
                                                         "states", state))

    def assignments(self):
        pins = self.index.get("fingerprints", {})
        if not isinstance(pins, dict):
            self.gap(f"{INDEX} fingerprints muss ein Objekt sein")
            pins = {}
        for section in ("files", "symbols"):
            for key, values in self.index[section].items():
                ids = self.members(key, values, True)
                path = key
                if section == "symbols":
                    path, _, symbol = key.rpartition("#")
                    if (not name(symbol) or key in self.index["files"] or not valid_path(path)
                            or not re.search(r"\.(?:[cm]?[jt]s|[jt]sx)$", path, re.I)):
                        self.gap(f"{key} ungültige Symbolbindung")
                    else:
                        # Kein Ersatz für die Deklarations- und Hashprüfung des Compilers.
                        self.review(f"{key} Symbolbindung mit wirkung.cjs prüfen")
                self.bindings[section, key] = (ids, pins.get(key))
                for rid in ids:
                    self.sources[path].append((section, rid))
                content = self.tree.get(path)
                if not valid_path(path) or not isinstance(content, bytes):
                    self.gap(f"{key} Datei fehlt oder ist keine zulässige Bindung")
                    continue
                if "fingerprints" in self.index:
                    pin = pins.get(key)
                    if not isinstance(pin, str) or not re.fullmatch("[0-9a-f]{64}", pin):
                        self.gap(f"{key} Fingerabdruck fehlt oder ungültig")
                    elif section == "files" and pin != sha256(content).hexdigest():
                        self.gap(f"{key} Fingerabdruck veraltet")
                for rid in ids:
                    self.edges["ids", rid].append((section, "files", path))
        for key in pins.keys() - self.index["files"].keys() - self.index["symbols"].keys():
            self.gap(f"{key} Fingerabdruck ohne Zuordnung")

    def seeds(self, other, changed, queries):
        for path, ids in self.recheck.items():
            for rid in ids:
                # Prüfauftrag, keine nachträglich erfundene Bindung im alten Baum.
                yield path, "recheck", "impact", rid
        for path in changed:
            if path not in self.tree or path in (INDEX, STATES):
                continue
            if not isinstance(self.tree[path], bytes):
                self.gap(f"{path} kein lesbarer regulärer Git-Blob")
            if not self.sources.get(path):
                if RECORD.fullmatch(path) and isinstance(self.tree[path], bytes):
                    self.review(f"{path} ohne Zuordnung")
                else:
                    self.gap(f"{path} ohne Zuordnung")
            for kind, rid in self.sources.get(path, ()):
                yield path, kind, "impact", rid
        for query in queries:
            if query in self.reqs:
                yield query, "query", "impact", query
            if query in self.objects:
                yield query, "query", "states", query
            if query not in self.reqs and query not in self.objects:
                self.gap(f"unbekannte ID {query}")
        for rid, row in self.reqs.items():
            if row != other.reqs.get(rid):
                yield INDEX, "requirement", "impact", rid
        for area, parent in self.parents.items():
            if area not in other.parents or parent != other.parents[area]:
                yield INDEX, "parent_changed", "scope", area
        for kind, a, b in self.links - other.links:
            if kind != "contains":
                yield INDEX, kind, "scope", a
            if kind != "reports_to":
                yield INDEX, kind, "scope", b
        for key, binding in self.bindings.items():
            if binding != other.bindings.get(key):
                for rid in binding[0]:
                    yield key[1], "binding", "impact", rid
        for state, row in self.objects.items():
            if row != other.objects.get(state):
                yield STATES, "object", "states", state

    def walk(self, other, changed, queries, result, effects):
        pending = deque(self.seeds(other, changed, queries))
        seen = set()
        while pending:
            source, kind, group, target = pending.popleft()
            if kind:
                effects.add((self.side, kind, source, target))
            if (group, target) in seen:
                continue
            seen.add((group, target))
            # Voraussetzungen und Eltern lösen selbst keine Geschwistersuche aus.
            if group == "impact":
                pending.append((target, None, "ids", target))
            elif group == "scope":
                pending.append((target, None, "area", target))
            elif group == "area":
                pending.append((target, None, "owners", target))
            else:
                result[group].add(target)
                if group == "states":
                    self.reached.add(target)
            for edge in self.edges.get((group, target), ()):
                pending.append((target, *edge))


def probe_report(b, i):
    """Je Objekt und Stand gruppieren, damit die Zahl der Einträge nicht quadratisch wächst."""
    probes, changes = [], []
    for state in sorted(b.reached | i.reached):
        if not any(state in v.probes and "purposes" in v.objects[state] for v in (b, i)):
            continue  # Ohne Zweckangaben bleibt der bisherige Lieferbericht identisch.
        for view in (b, i):
            if state in view.reached and state in view.probes:
                probes.append(dict(side=view.side, state=state, **view.probes[state]))
        for role in ROLES:
            old, new = (v.probes.get(state, {}).get(role, {}) for v in (b, i))
            for rid in sorted(old.keys() | new.keys()):
                if old.get(rid) != new.get(rid):
                    changes.append(dict(state=state, role=role, id=rid, B=old.get(rid), I=new.get(rid)))
    return {"probes": probes, "purpose_changes": changes} if probes else {}


def transfers(view, other):
    return Counter((rid, view.tree[path]) for path, ids in view.index["files"].items()
                   if path not in other.tree and isinstance(view.tree.get(path), bytes) and names(ids)
                   for rid in set(ids))


def losses(b, i):
    """Einzelne weggefallene Pflichten auch bei unverändertem Dateihash erneut öffnen."""
    if "fingerprints" in b.index and "fingerprints" not in i.index:
        i.gap(f"{INDEX} fingerprints entfernt")
    for rid in b.reqs.keys() - i.reqs.keys():
        i.review(f"{INDEX} Anforderung {rid} entfernt, Zustimmung prüfen")
    # Mehrere bytegleiche Kandidaten genügen nicht für einen eindeutigen Umzug.
    removed, added = transfers(b, i), transfers(i, b)
    for (section, key), (old, _) in b.bindings.items():
        path = key if section == "files" else key.rpartition("#")[0]
        for rid in old - i.bindings.get((section, key), (set(), None))[0]:
            pair = rid, b.tree.get(path)
            if section == "files" and path not in i.tree and removed[pair] == added[pair] == 1:
                continue
            i.review(f"{key} Bindung an {rid} entfernt, Zustimmung prüfen")
    for state, old in b.objects.items():
        if state in i.objects:
            new = i.objects[state]
        else:
            i.review(f"{STATES} Zustand {state} entfernt, Zustimmung prüfen")
            # Der Objektbeleg ersetzt keinen der bisherigen Rollenbelege.
            new = {role: [] for role in ROLES}
        if isinstance(old, dict) and isinstance(new, dict):
            for role in ROLES:
                if names(old.get(role)) and names(new.get(role)):
                    for rid in set(old[role]) - set(new[role]):
                        i.review(f"{state} {role} {rid} entfernt, Zustimmung prüfen")


def text_blob(content):
    if not isinstance(content, bytes) or b"\0" in content:
        return ""
    try:
        return content.decode("utf-8-sig").strip()
    except UnicodeError:
        return ""


def histories(base, view):
    """Einzelne Herkunftszeilen in gebundenen Architekturakten am Ziel."""
    rows = defaultdict(list)
    for path, ids in view.index["files"].items():
        if not (path.startswith("architektur/") and path.endswith(".md") and names(ids)):
            continue
        text = text_blob(view.tree.get(path))
        if not any(base.startswith(h) for h in re.findall(r"\b[0-9a-f]{8,64}\b", text)):
            continue
        for line in text.splitlines():
            cells = [s.strip() for s in line.strip().split("|")]
            if len(cells) != 5 or cells[0] or cells[-1]:
                continue
            _, old, origin, labels, _ = cells
            listed = [s.strip() for s in labels.split(",")]
            ok = (origin.casefold() not in ("", "-", "?", "offen", "unbekannt", "fehlt", "tbd")
                  and len(listed) == len(set(listed)) and set(listed) <= set(ids))
            rows[old].append((path, set(listed) if ok else set()))
    return rows


def absence_check(tree, folders):
    # Auch ein Verzeichnis, eine andere Schreibweise oder ein Link im Vorfahren
    # ist keine nachgewiesene Abwesenheit. tree enthält alle Git-Pfade.
    leaves = {p.casefold() for p in tree}
    directories = ({p.casefold() for p in folders} if folders is not None else
                   {p[:m.start()] for p in leaves for m in re.finditer("/", p)})

    def absent(path):
        path = path.casefold()
        return path not in directories and path not in leaves and all(
            path[:m.start()] not in leaves for m in re.finditer("/", path))
    return absent


def repair_candidates(base, b, i, changed, trees):
    """Nur den Prüfauftrag bilden. Originale je Eigentümer prüft die Lieferseite."""
    if not all(INDEX in v.tree and STATES in v.tree for v in (b, i)):
        return {}
    old, new = (v.index["files"] for v in (b, i))
    missing = old.keys() - b.tree.keys()
    documents = {p for p in changed if p not in b.sources and p in new
                 and p.rsplit("/", 1)[-1] in ("README.md", "AGENTS.md", "CLAUDE.md")
                 and not p.startswith(".scratch/")}
    if not missing and not documents:
        return {}
    absent_b, absent_i = (absence_check(*tree) for tree in trees)
    history = histories(base, i)
    routes = defaultdict(list)
    for path, ids in new.items():
        if (names(ids) and valid_path(path) and text_blob(i.tree.get(path))
                and not path.startswith(("architektur/", ".scratch/"))
                and not path.lower().endswith((".md", ".markdown", ".rst"))):
            for rid in set(ids):
                if not any(kind == "reference" and ref == rid for kind, ref in i.sources[path]):
                    routes[rid].append(path)
    repairs, active = {}, {}
    for path in sorted(missing | documents):
        if (not valid_path(path) or any(
                re.fullmatch(r"(?i)(?:aux|con|nul|prn|com[1-9]|lpt[1-9])(?:\..*)?", part)
                for part in path.split("/")) or not all(names(row) and len(row) == len(set(row))
                                                        for row in (old.get(path, []), new.get(path, [])))):
            continue
        previous, current = set(old.get(path, [])), set(new.get(path, []))
        ids = previous | current
        before, after = b.tree.get(path), i.tree.get(path)
        archive = None
        if path in documents:
            if not (current and text_blob(before) and text_blob(after) and before != after):
                continue
            kind = "document"
            message = f"B {path} ohne Zuordnung"
        else:
            if (not previous or not absent_b(path) or len(history[path]) != 1
                    or history[path][0][1] != previous or "fingerprints" in b.index):
                continue
            archive = history[path][0][0]
            if path not in new and absent_i(path):
                kind = "absent"
            elif current and path in changed and text_blob(after):
                kind = "added"
            else:
                continue
            message = f"B {path} Datei fehlt oder ist keine zulässige Bindung"
        owners = {}
        for rid in ids:
            row = i.reqs.get(rid)
            owner = row.get("owner") if isinstance(row, dict) else None
            if not (name(owner) and owner in b.parents and owner in i.parents and routes[rid]):
                break
            if rid in previous or rid in b.reqs:
                prior = b.reqs.get(rid)
                if not isinstance(prior, dict) or prior.get("owner") != owner:
                    break
            owners[rid] = owner
        if owners.keys() != ids:
            continue
        checks = {message: sorted(ids)}
        for rid in previous - current:
            checks[f"I {path} Bindung an {rid} entfernt, Zustimmung prüfen"] = [rid]
        repairs[path] = dict(kind=kind, owners=owners, history=archive, gaps=checks,
                             previous=sorted(previous), current=sorted(current),
                             B=sha256(before).hexdigest() if before else None,
                             I=sha256(after).hexdigest() if after else None)
        for rid in ids:
            active[rid] = sorted(routes[rid])
        for view in (b, i):
            view.recheck[path] = ids & view.reqs.keys()
    return dict(repairs=repairs, routes=active) if repairs else {}


def analyse(B, I, before, after, changed, queries=(), *, trees=None):
    """Analyse zweier Pfad→Bytes-Abbildungen mit vollständiger Git-Diffpfadliste."""
    result = {key: set() for key in ("ids", "states", "owners", "files")}
    effects, gaps, reviewable = set(), set(), set()
    b, i = View("B", before, gaps, reviewable), View("I", after, gaps, reviewable)
    for path in set(changed) - before.keys() - after.keys():
        gaps.add(f"B/I {path} kein regulärer Git-Blob")
    losses(b, i)
    extra = repair_candidates(B, b, i, changed, trees or ((before, None), (after, None))) if B != I else {}
    b.walk(i, changed, queries, result, effects)
    i.walk(b, changed, queries, result, effects)
    for repair in extra.get("repairs", {}).values():
        for gap in repair["gaps"]:
            if gap.startswith("B ") and gap in gaps:
                gaps.remove(gap)
                reviewable.add(gap)
    return {"B": B, "I": I, "changed": sorted(set(changed)),
            "gaps": sorted(gaps | reviewable), "reviewable": sorted(reviewable - gaps),
            **{k: sorted(v) for k, v in result.items()},
            **extra,
            **probe_report(b, i),
            "effects": [dict(zip(("side", "kind", "from", "to"), e)) for e in sorted(effects)]}


def git(*args, data=b""):
    # Unter Windows weder git.exe aus dem Arbeitsbaum noch einen relativen PATH-Eintrag starten.
    name = "git.exe" if os.name == "nt" else "git"
    exe = next((p / name for p in map(Path, os.get_exec_path())
                if p.is_absolute() and os.access(p / name, os.X_OK)
                and not (p / name).resolve().is_relative_to(Path.cwd())), None)
    if not exe:
        raise ValueError("Git über absoluten PATH-Eintrag außerhalb des Projekts erforderlich")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
               GIT_TERMINAL_PROMPT="0")
    return subprocess.run([exe, "--no-replace-objects", "-c", "core.fsmonitor=false", *args],
                          input=data, capture_output=True, check=True, env=env).stdout


def entries(commit, length):
    """Dateikarte für belegpfad.py und den gebündelten Ticketabruf."""
    return tree_entries(commit, length)[0]


def tree_entries(commit, length):
    if len(commit) != length or not re.fullmatch("[0-9a-f]+", commit) or git("cat-file", "-t", commit) != b"commit\n":
        raise ValueError("Vollständige lokale Commit-ID benötigt")
    result, folders = {}, set()
    for row in git("ls-tree", "-rtz", "--full-tree", commit).split(b"\0"):
        if row:
            meta, path = row.split(b"\t", 1)
            if meta.startswith(b"040000 tree "):
                folders.add(path.decode("utf-8"))  # Auch leere Teilbäume belegen den Ort.
            else:
                result[path.decode("utf-8")] = meta
    return result, folders


def blobs(tree, paths):
    """Symlinks, Submodule und fehlende Blobs nie als Beleg verwenden."""
    data = dict.fromkeys(paths & tree.keys())
    wanted = {p: tree[p].split()[2] for p in data if tree[p].startswith(b"100")}
    if not wanted:
        return data
    raw = git("cat-file", "--batch", data=b"".join(oid + b"\n" for oid in wanted.values()))
    pos = 0
    for path, oid in wanted.items():
        start = raw.index(b"\n", pos) + 1
        header = raw[pos:start - 1].split()
        if header == [oid, b"missing"]:
            pos = start
            continue
        if len(header) != 3 or header[:2] != [oid, b"blob"] or not header[2].isdigit():
            raise ValueError(f"{path} ungültige Git-Antwort")
        end = start + int(header[2])
        if raw[end:end + 1] != b"\n":
            raise ValueError(f"{path} unvollständiges Git-Objekt")
        data[path] = raw[start:end]
        pos = end + 1
    return data


def snapshot(tree, changed):
    # Diff, Indizes und alle von ihnen benannten Dateien genügen. Keine Produktmodule laden.
    data = blobs(tree, {INDEX, STATES})
    wanted = set(changed)
    try:
        index = document(data, INDEX)
    except (ValueError, RecursionError):
        index = {}  # Die ausführliche Lücke meldet View.read.
    for section in ("files", "symbols", "requirements"):
        records = index.get(section)
        if not isinstance(records, dict):
            continue
        for key, row in records.items():
            if section == "requirements":
                if isinstance(row, dict) and name(row.get("ref")):
                    wanted.add(row["ref"])
            else:
                wanted.add(key if section == "files" else key.rpartition("#")[0])
    data.update(blobs(tree, wanted - data.keys()))
    return data


def main(args):
    error = {"B": "", "I": "", "changed": [], "ids": [], "states": [],
             "owners": [], "files": [], "effects": [], "gaps": [], "reviewable": []}
    try:
        if len(args) < 2:
            raise ValueError("Aufruf mit B I [ID ...]")
        fmt, prefix, inside = git("rev-parse", "--show-object-format", "--show-prefix",
                                  "--is-inside-work-tree").splitlines()
        if prefix or inside != b"true":
            raise ValueError("Aus der Git-Wurzel aufrufen")
        length = {b"sha1": 40, b"sha256": 64}.get(fmt)
        B, I, *queries = args
        base, base_dirs = tree_entries(B, length)
        error["B"] = B
        head, head_dirs = (base, base_dirs) if B == I else tree_entries(I, length)
        error["I"] = I
        changed = sorted(p for p in base.keys() | head.keys() if base.get(p) != head.get(p))
        error["changed"] = changed
        before = snapshot(base, changed)
        after = before if B == I else snapshot(head, changed)
        # Bei einer geänderten Zuordnung ist wichtig, ob der ungebundene Pfad fortbesteht.
        for path in (before.keys() & head.keys()) - after.keys():
            after[path] = None
        for path in (after.keys() & base.keys()) - before.keys():
            before[path] = None
        return analyse(B, I, before, after, changed, queries,
                       trees=((base, base_dirs), (head, head_dirs)))
    except (ValueError, OSError, subprocess.SubprocessError, RecursionError) as exc:
        error["gaps"].append(str(exc))
        return error


if __name__ == "__main__":
    report = main(sys.argv[1:])
    print(json.dumps(report, sort_keys=True))
    sys.exit(1 if report["gaps"] else 0)
