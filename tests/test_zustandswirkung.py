"""Fachliche Wirkung in kleinen Bäumen und über den echten Git-Einstieg."""

from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "setups/architektur/tools/zustandswirkung.py"
analyse = runpy.run_path(str(TOOL))["analyse"]
INDEX = "architektur/wirkung.json"
STATES = "architektur/zustaende.json"


def encode(value):
    return json.dumps(value).encode()


class ZustandswirkungTests(unittest.TestCase):
    def setUp(self):
        parents = {"shop": None, "partner": None, "lager": "shop", "web": "shop",
                   "post": "shop", "kasse": "shop", "kontrolle": "partner", "fremd": "shop"}
        owners = {"W": "kasse", "W2": "kasse", "R": "web", "L": "web", "G": "shop",
                  "M": "kasse", "N": "post", "E": "post", "P": "shop", "F": "fremd", "K": "web"}
        # R liest A. Darauf baut der Schreiber N von C auf. L liest A nur lokal.
        deps = {"N": ["R"], "W": ["P"], "L": ["P"], "F": ["P"]}
        reqs = {k: dict(owner=v, ref=f"architektur/{k}.md", requires=deps.get(k, []))
                for k, v in owners.items()}
        files = {f"src/{k}.py": [k] for k in owners}
        files["tests/prüfung.py"] = ["E"]
        self.index = dict(version=1, parents=parents, requirements=reqs, files=files, symbols={},
                          relations=[{"from": "kontrolle", "kind": "contains", "to": "lager"}])
        self.states = dict(version=1, objects={
            "A": dict(owner="lager", writers=["W", "W2"], readers=["R", "L"], guards=["G"]),
            "B": dict(owner="kasse", writers=["M"], readers=[], guards=["G"]),
            "C": dict(owner="post", writers=["N"], readers=["E"], guards=[]),
            "X": dict(owner="fremd", writers=["F"], readers=["K"], guards=[]),
        })
        self.before = {path: b"pass\n" for path in files}
        self.before.update({v["ref"]: f"# {k}\n".encode() for k, v in reqs.items()})
        self.before.update({INDEX: encode(self.index), STATES: encode(self.states)})

    def compare(self, updates, *queries):
        after = self.before.copy()
        for path, data in updates.items():
            if data is None:
                del after[path]
            else:
                after[path] = data
        result = analyse("a" * 40, "b" * 40, self.before, after, list(updates), queries)
        self.assertEqual(result["reviewable"], sorted(set(result["reviewable"]) & set(result["gaps"])))
        return result

    def test_writer_guard_reverse_dependency_second_writer_and_all_owners(self):
        ids = {"G", "W", "W2", "M", "L", "R", "N", "E", "P"}
        paths = {f"src/{k}.py" for k in ids} | {f"architektur/{k}.md" for k in ids}
        for change, query in [({"src/W.py": b"save()"}, ()), ({"architektur/G.md": b"G neu"}, ()),
                              ({}, ("G",)), ({}, ("A",))]:
            with self.subTest(change=change, query=query):
                result = self.compare(change, *query)
                self.assertEqual(result["gaps"], [])
                self.assertCountEqual(result["ids"], ids)
                self.assertCountEqual(result["states"], ["A", "B", "C"])
                self.assertCountEqual(result["files"], paths | {"tests/prüfung.py"})
                self.assertCountEqual(result["owners"], ["shop", "partner", "lager", "web",
                                                         "post", "kasse", "kontrolle"])
                for side in ("B", "I"):
                    for start, kind, end in [("A", "readers", "R"), ("N", "writes", "C"),
                                             ("C", "readers", "E")]:
                        self.assertIn({"side": side, "from": start, "kind": kind, "to": end},
                                      result["effects"])

    def test_context_does_not_activate_sibling_or_read_source(self):
        for query, ids, states in [("L", ["L", "P"], []), ("R", ["R", "N", "E"], ["C"]),
                                   ("N", ["N", "E", "R"], ["C"]), ("K", ["K"], [])]:
            with self.subTest(query=query):
                result = self.compare({f"src/{query}.py": b"changed"})
                self.assertEqual(result["gaps"], [])
                self.assertCountEqual(result["states"], states)
                self.assertCountEqual(result["ids"], ids)
                self.assertCountEqual(result["owners"], ["shop", "web"] + (["post"] if states else []))
        # Ändert sich hingegen P selbst, muss sein zweiter Verbraucher F mitgeprüft werden.
        self.assertCountEqual(self.compare({}, "P")["ids"], self.index["requirements"])
        self.assertTrue(self.compare({}, "unbekannt")["gaps"])

    def test_only_state_binding_changes_and_old_reader_is_still_visible(self):
        self.states["objects"]["A"]["readers"] = ["K", "L"]
        result = self.compare({STATES: encode(self.states)})
        self.assertCountEqual(result["states"], ["A", "B", "C"])
        self.assertTrue({"K", "R", "N", "E"} <= set(result["ids"]))
        self.assertTrue(any("readers" in g and "R" in g and "A" in g for g in result["gaps"]),
                        result["gaps"])
        self.assertEqual(result["reviewable"], result["gaps"])
        edges = [(e["side"], e["to"]) for e in result["effects"]
                 if e["from"] == "A" and e["kind"] == "readers"]
        self.assertCountEqual(edges, [("B", "R"), ("B", "L"), ("I", "K"), ("I", "L")])

    def test_participant_order_does_not_change_effects(self):
        state = self.states["objects"]["A"]
        state["guards"].append("P")
        self.before[STATES] = encode(self.states)
        for role in ["writers", "readers", "guards"]:
            state[role].reverse()
        result = self.compare({STATES: encode(self.states)})
        self.assertEqual(result["changed"], [STATES])
        for key in ["ids", "states", "owners", "files", "effects", "gaps"]:
            self.assertEqual(result[key], [], key)

    def test_partial_loss_on_intact_file_reopens_old_writer(self):
        path = "src/L.py"
        self.index["files"][path] = ["L", "F"]
        self.before[INDEX] = encode(self.index)
        self.index["files"][path] = ["L"]
        result = self.compare({INDEX: encode(self.index)})
        self.assertIn("F", result["ids"])
        self.assertIn("X", result["states"])
        self.assertTrue(any(path in g and "F" in g for g in result["gaps"]), result["gaps"])
        self.assertEqual(result["reviewable"], result["gaps"])

    def test_removed_state_still_has_the_old_review_path(self):
        del self.states["objects"]["X"]
        result = self.compare({STATES: encode(self.states)})
        self.assertCountEqual(result["states"], ["X"])
        self.assertCountEqual(result["ids"], ["F", "K", "P"])
        self.assertIn("src/F.py", result["files"])
        self.assertEqual({e["side"] for e in result["effects"] if e["from"] == "X"}, {"B"})
        self.assertTrue(any(" X " in g for g in result["reviewable"]))
        del self.index["requirements"]["F"], self.index["files"]["src/F.py"]
        retired = self.compare({INDEX: encode(self.index), STATES: encode(self.states), "src/F.py": None})
        self.assertEqual(retired["reviewable"], retired["gaps"])
        self.assertTrue(any(INDEX in g and " F " in g for g in retired["reviewable"]))

    def test_removed_object_requires_one_review_per_role_and_participant(self):
        roles = {"writers": ["A", "B"], "readers": ["C", "D"], "guards": ["G"]}
        parents = {owner: "shop" for owner in ["a", "b", "c", "d", "g", "objekt"]}
        parents["shop"] = None
        reqs = {k: dict(owner=k.lower(), ref="akten.md", requires=[]) for k in "ABCDG"}
        index = dict(version=1, parents=parents, requirements=reqs, files={}, symbols={})
        state = dict(version=1, objects={"K": dict(owner="objekt", **roles)})
        before = {INDEX: encode(index), STATES: encode(state), "akten.md": b"A B C D G"}
        after = {**before, STATES: encode(dict(version=1, objects={}))}
        result = analyse("a" * 40, "b" * 40, before, after, [STATES])
        self.assertCountEqual(result["ids"], reqs)
        self.assertCountEqual(result["owners"], parents)
        self.assertEqual(result["states"], ["K"])
        self.assertEqual(result["reviewable"], result["gaps"])
        self.assertEqual(len(result["reviewable"]), 6, result["reviewable"])
        self.assertTrue(any(STATES in g and " K " in g for g in result["reviewable"]))
        for role, ids in roles.items():
            for rid in ids:
                self.assertTrue(any(f"K {role} {rid} " in g for g in result["reviewable"]))

    def test_two_identical_sources_do_not_share_one_move_target(self):
        old, other, new = "src/E.py", "tests/prüfung.py", "ui/neu.py"
        self.assertEqual(self.before[old], self.before[other])
        files = self.index["files"]
        files[new] = files.pop(old)
        del files[other]
        result = self.compare({old: None, other: None, new: self.before[old], INDEX: encode(self.index)})
        self.assertEqual(result["reviewable"], result["gaps"])
        self.assertEqual(len(result["reviewable"]), 2)
        for path in [old, other]:
            self.assertTrue(any(path in g and " E " in g for g in result["reviewable"]))

    def test_move_deleted_evidence_and_repaired_binding(self):
        old, new = "src/L.py", "ui/neu.py"
        self.index["files"][new] = self.index["files"].pop(old)
        moved = {old: None, new: self.before[old], INDEX: encode(self.index)}
        result = self.compare(moved)
        self.assertEqual(result["gaps"], [])
        self.assertCountEqual(result["ids"], ["L", "P"])
        self.assertTrue({old, new} <= set(result["files"]))
        for updates in [{old: None}, {"architektur/L.md": b"L1"}, {"architektur/L.md": b"L \xff"}]:
            with self.subTest(updates=updates):
                broken = self.compare(updates)
                self.assertTrue(broken["gaps"])
                self.assertEqual(broken["reviewable"], [])
                self.assertIn("L", broken["ids"])
        fixed = self.compare({"architektur/L.md": b"| L | neu |"})
        self.assertEqual(fixed["gaps"], [])
        self.assertCountEqual(fixed["ids"], ["L", "P"])

    def test_fingerprint_drift_and_checked_update_of_test_file(self):
        path = "tests/prüfung.py"
        pins = self.index["fingerprints"] = {p: sha256(self.before[p]).hexdigest()
                                             for p in self.index["files"]}
        self.before[INDEX] = encode(self.index)
        data = b"assert True\n"
        stale = self.compare({path: data})
        self.assertTrue(any(path in g for g in stale["gaps"]), stale)
        self.assertEqual(stale["reviewable"], [])
        pins[path] = sha256(data).hexdigest()
        fixed = self.compare({path: data, INDEX: encode(self.index)})
        self.assertEqual(fixed["gaps"], [])
        self.assertEqual(fixed["ids"], ["E"])

    def test_invalid_assignments_and_unreadable_data_leave_gaps(self):
        state = self.states["objects"]["A"]
        for bad in [None, dict(state, writers=[]), dict(state, readers="R"), dict(state, readers=[{}]),
                    dict(state, guards=["fehlt"]), dict(state, owner="fehlt"), dict(state, writers=[[]]),
                    {"owner": "lager", "writers": ["W"]}]:
            with self.subTest(bad=bad):
                self.states["objects"]["A"] = bad
                self.assertTrue(self.compare({STATES: encode(self.states)})["gaps"])
        for path in [INDEX, STATES]:
            duplicate = b'{"version": 1, ' + self.before[path][1:]
            for data in [None, b"[", b"[]", b"{}", b"\xff", duplicate]:
                with self.subTest(path=path, data=data):
                    result = self.compare({path: data})
                    self.assertTrue(set(result["gaps"]) - set(result["reviewable"]), result)

    def test_reviewable_first_capture_requires_missing_base_state_index(self):
        for missing in [(STATES,), (INDEX, STATES), (INDEX,)]:
            with self.subTest(missing=missing):
                base = {p: v for p, v in self.before.items() if p not in missing}
                result = analyse("a" * 40, "b" * 40, base, self.before, list(missing))
                if STATES in missing:
                    self.assertEqual(len(result["gaps"]), len(missing))
                    self.assertEqual(result["reviewable"], result["gaps"])
                else:
                    self.assertIn(INDEX, str(result["gaps"]))
                    self.assertEqual(result["reviewable"], [])

    def test_only_named_records_are_reviewable_alongside_unassigned_product_files(self):
        folder = ".scratch/neue-kasse/"
        records = {folder + p for p in ["issues/01-start.md", "aenderung.md", "aenderung/102.md",
                                         "plan.json", "spec.md", "map.md"]}
        other = {"src/neu.py", ".scratch/-x/map.md", folder + "issues/1-start.md",
                 folder + "issues/01-start.py", folder + "aenderung/01.md.bak"}
        result = self.compare({p: b"neu" for p in records | other})
        self.assertEqual(len(result["gaps"]), len(records | other))
        self.assertCountEqual([g.split()[1] for g in result["reviewable"]], records)

    def test_cycles_and_broken_assignments_do_not_swallow_valid_paths(self):
        self.index["parents"]["partner"] = "lager"
        self.index["requirements"]["P"]["requires"] = ["W"]
        self.index["files"]["src/F.py"] = ["fehlt"]
        result = self.compare({INDEX: encode(self.index), "neu.txt": b"offen"}, "W")
        for expected in ["parents", "requires", "fehlt", "neu.txt"]:
            self.assertIn(expected, str(result["gaps"]))
        self.assertIn("E", result["ids"])

    def test_unsafe_paths_and_unverified_symbols_are_never_evidence(self):
        for path in ["../x", "/x", "C:/x", "src\\x", "./x", "a//x"]:
            with self.subTest(path=path):
                index = dict(self.index, files={**self.index["files"], path: ["L"]})
                self.assertTrue(self.compare({INDEX: encode(index), path: b"x"})["gaps"])
                reqs = self.index["requirements"]
                index = dict(self.index, requirements={**reqs, "L": dict(reqs["L"], ref=path)})
                self.assertTrue(self.compare({INDEX: encode(index), path: b"L"})["gaps"])
        index = dict(self.index, symbols={"seite.ts#lese": ["L"]})
        result = self.compare({INDEX: encode(index), "seite.ts": b"function lese() {}"})
        self.assertIn("L", result["ids"])
        self.assertIn("seite.ts", result["files"])
        self.assertTrue(result["gaps"])
        self.assertEqual(result["reviewable"], result["gaps"])
        index["symbols"] = {"seite.ts#": ["L"]}
        invalid = self.compare({INDEX: encode(index), "seite.ts": b"function lese() {}"})
        self.assertTrue(invalid["gaps"])
        self.assertEqual(invalid["reviewable"], [])

    def test_cli_reads_only_pinned_commits_at_git_root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")

        def git(*args):
            return subprocess.check_output(
                ["git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                 "-c", "core.autocrlf=false", *args], cwd=root, env=env).decode().strip()

        def cli(*args, code=0, cwd=root):
            proc = subprocess.run([sys.executable, "-I", "-B", TOOL, *args], env=env,
                                  cwd=cwd, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
            result = json.loads(proc.stdout)
            self.assertEqual(bool(result["gaps"]), bool(code), result)
            return result

        git("init", "--quiet", "--template=")
        for path, data in self.before.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(data)
        git("add", ".")
        git("commit", "-qm", "Basis")
        base = git("rev-parse", "HEAD")
        path = "src/W.py"
        (root / path).write_bytes(b"save()\n")
        git("commit", "-qam", "Schreiber")
        end = git("rev-parse", "HEAD")
        git("replace", base, end)
        # Gleicher Blob, aber nur ein symbolischer Link. Kein Symlink im Arbeitsbaum nötig.
        ref = "architektur/L.md"
        oid = git("rev-parse", f"{end}:{ref}")
        git("update-index", "--cacheinfo", "120000", oid, ref)
        link = git("commit-tree", git("write-tree"), "-m", "Link")
        git("update-index", "--cacheinfo", "100644", oid, ref)
        rejected = cli(end, link, code=1)
        self.assertEqual(rejected["changed"], [ref])
        self.assertIn(ref, str(rejected["gaps"]))
        self.assertEqual(rejected["reviewable"], [])
        record = ".scratch/labor/spec.md"
        git("update-index", "--add", "--cacheinfo", "100644", oid, record)
        manual = cli(end, git("commit-tree", git("write-tree"), "-m", "Akte"), code=1)
        self.assertEqual(manual["gaps"], manual["reviewable"])
        self.assertIn(record, str(manual["reviewable"]))
        git("update-index", "--force-remove", "--", record)
        (root / INDEX).write_bytes(b"{}")
        git("add", INDEX)
        (root / STATES).write_bytes(b"[]")
        dirty = git("status", "--porcelain")
        actual = cli(base, end)
        self.assertEqual((actual["B"], actual["I"], actual["changed"]), (base, end, [path]))
        self.assertEqual(actual, analyse(base, end, self.before, {**self.before, path: b"save()\n"}, [path]))
        self.assertCountEqual(cli(base, base, "L")["ids"], ["P", "L"])
        self.assertEqual(dirty, git("status", "--porcelain"))
        for rev in ["HEAD", base[:8], git("rev-parse", "HEAD^{tree}"), "f" * len(base)]:
            with self.subTest(rev=rev):
                cli(base, rev, code=1)
        cli(base, end, cwd=root / "src", code=1)
        git("commit", "-qm", "Index fehlt")
        cli(end, git("rev-parse", "HEAD"), code=1)
