"""Hin- und Rückweg über echte Git-Objekte, mit getrennten Datei- und Symbolbindungen."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "setups/architektur/tools/belegpfad.py"
compiler = unittest.skipUnless(shutil.which("node") and os.environ.get("ARCH_TYPESCRIPT"),
                               "Node und ARCH_TYPESCRIPT für den AST-Test erforderlich")


class BelegpfadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet")
        self.git("config", "core.hooksPath", str(self.repo / ".git/leere-hooks"))
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgSign", "false")
        (self.repo / "architektur").mkdir()
        self.index = dict(version=1, parents={"kasse": None, "web": None},
                          requirements={rid: dict(owner="web" if rid == "R" else "kasse",
                                                  ref="plan.md", requires=[]) for rid in "WRG"},
                          files={"app.ts": ["G"]}, symbols={})
        state = dict(owner="kasse", writers=["W"], readers=["R"], guards=["G"],
                     purposes=dict(writers={"W": "Buchen"}, readers={"R": "Anzeigen"},
                                   guards={"G": "Zahlung prüfen"}))
        self.write("architektur/zustaende.json", json.dumps(dict(version=1, objects={"KAUF": state})))
        self.write("plan.md", "R-alt und Verweis #R\nW\n| R | Anzeige |\nG\n")
        self.write("app.ts", "function buchen() {\n}\nfunction lesen() {}\nfunction ohne() {}\n")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo).decode().strip()

    def write(self, name, text):
        (self.repo / name).write_text(text, encoding="utf-8")

    def commit(self):
        self.write("architektur/wirkung.json", json.dumps(self.index))
        self.git("add", ".")
        self.git("commit", "-qm", "Stand")
        return self.git("rev-parse", "HEAD")

    def lookup(self, *args, code=0, **env):
        run = subprocess.run([sys.executable, "-IB", TOOL, *args], cwd=self.repo,
                             env={**os.environ, **env}, capture_output=True)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        report = json.loads(run.stdout)
        self.assertEqual(bool(report["gaps"]), bool(code))
        if not code:
            self.assertEqual([report["commit"], report["query"]], list(args[-2:]))
        return report

    @compiler
    def test_round_trip_with_two_locations_shared_symbol_and_move(self):
        self.index["symbols"] = {"app.ts#buchen": ["W"], "app.ts#lesen": ["R", "W"]}
        base = self.commit()
        self.git("mv", "app.ts", "neu.ts")
        self.index["symbols"] = {key.replace("app.", "neu."): ids for key, ids in self.index["symbols"].items()}
        self.write("neu.ts", "\nfunction buchen() {}\n\nfunction lesen() {}\n")
        stale = self.commit()
        self.index["files"] = {"neu.ts": ["G"]}
        head = self.commit()
        self.write("neu.ts", "broken(")
        self.write("plan.md", "")
        before = self.git("status", "--porcelain")
        result = self.lookup(base, "KAUF")["requirements"]
        self.assertEqual(set(result), set("WRG"))
        self.assertEqual(result["W"]["symbols"], [dict(file="app.ts", name="buchen", start=1, end=2),
                                                  dict(file="app.ts", name="lesen", start=3, end=3)])
        self.assertEqual(result["R"], dict(owner="web", ref="plan.md", line=3, files=[],
                                           roles=[dict(state="KAUF", owner="kasse", role="readers", purpose="Anzeigen")],
                                           symbols=[result["W"]["symbols"][1]]))
        self.assertEqual(result["G"]["symbols"], [])
        self.assertEqual(self.lookup(base, "app.ts#lesen")["requirements"], {k: result[k] for k in "WR"})
        self.assertEqual(self.lookup(base, "app.ts")["requirements"], {"G": result["G"]})
        self.assertEqual(self.lookup(base, "app.ts#ohne", code=1)["requirements"], {})
        self.assertEqual(self.lookup(head, "app.ts#lesen", code=1)["requirements"], {})
        self.assertIn("app.ts Datei fehlt", self.lookup(stale, "R", code=1)["gaps"])
        new = self.lookup(head, "R")["requirements"]
        self.assertEqual(new["R"]["symbols"], [dict(file="neu.ts", name="lesen", start=4, end=4)])
        self.assertEqual(self.lookup(head, "neu.ts#lesen")["requirements"]["R"], new["R"])
        self.assertEqual(before, self.git("status", "--porcelain"))

    def test_partial_file_evidence_without_states_and_with_missing_file(self):
        (self.repo / "architektur/zustaende.json").unlink()
        self.index["files"]["alt.ts"] = ["G"]
        commit = self.commit()
        result = self.lookup(commit, "G", code=1)
        self.assertEqual(result["requirements"]["G"]["roles"], [])
        self.assertEqual(result["requirements"]["G"]["files"], ["app.ts"])
        self.assertIn("alt.ts Datei fehlt", result["gaps"])
        self.assertIn("Zustandsrollen offen", str(result["gaps"]))
        self.assertFalse(self.lookup(commit, "alt.ts", code=1)["requirements"])

    def test_ambiguous_missing_file_and_requirement(self):
        self.index["files"]["G"] = ["W"]
        commit = self.commit()
        for flags in [(), ("--kurz",)]:
            result = self.lookup(*flags, commit, "G", code=1)
            self.assertEqual(result["requirements"], {})
            self.assertCountEqual(result["gaps"], ["G Datei fehlt", "G mehrdeutig"])
        self.assertEqual(set(self.lookup(commit, "app.ts", code=1)["requirements"]), {"G"})

    @compiler
    def test_ambiguous_symbol_in_destructuring(self):
        self.index["symbols"] = {"app.ts#buchen": ["W"]}
        self.write("app.ts", "var buchen=()=>1;\nvar {buchen}={buchen:()=>2};\n")
        result = self.lookup(self.commit(), "app.ts#buchen", code=1)
        self.assertEqual(result["requirements"], {})
        self.assertIn("app.ts#buchen mehrdeutig", result["gaps"])

    def test_compact_keeps_own_missing_files_and_gap_status(self):
        clean = self.commit()
        self.assertEqual(self.lookup("--kurz", clean, "G")["gap_count"], 0)
        self.index["files"].update({f"alt{i}.ts": ["W"] for i in range(12)})
        self.index["files"]["weg.ts"] = ["G"]
        commit = self.commit()
        full = self.lookup(commit, "G", code=1)
        short = self.lookup("--kurz", commit, "G", code=1)
        self.assertEqual(short["requirements"], full["requirements"])
        self.assertEqual(short["gap_count"], len(full["gaps"]))
        self.assertEqual(short["omitted_files"], 7)
        self.assertEqual(len(short["gaps"]), 6)
        self.assertIn("weg.ts Datei fehlt", short["gaps"])
        self.assertIn("alt9.ts Datei fehlt", self.lookup("--kurz", commit, "alt9.ts", code=1)["gaps"])

    @compiler
    def test_symbol_without_states(self):
        (self.repo / "architektur/zustaende.json").unlink()
        self.index["symbols"] = {"app.ts#buchen": ["W"]}
        result = self.lookup(self.commit(), "app.ts#buchen", code=1)
        self.assertEqual(result["requirements"]["W"]["symbols"][0]["start"], 1)
        self.assertIn("Zustandsrollen offen", str(result["gaps"]))

    def test_unbound_id_invalid_inputs_and_bad_reference(self):
        commit = self.commit()
        self.assertIn("ohne Datei", str(self.lookup(commit, "W", code=1)["gaps"]))
        for args in [(), (commit,), (commit, ""), (commit, "unbekannt"), ("HEAD", "G"),
                     ("--help", "G"), (commit, "G", "W"), (self.git("rev-parse", "HEAD:app.ts"), "G")]:
            with self.subTest(args=args):
                self.assertEqual(self.lookup(*args, code=1)["requirements"], {})
        self.write("plan.md", "R\nW\nG-alt\n")
        broken = self.lookup(self.commit(), "G", code=1)
        self.assertEqual(broken["requirements"], {})
        self.assertIn("Beleg fehlt für G", str(broken["gaps"]))

    @compiler
    def test_missing_declaration_and_stale_pin(self):
        self.index["symbols"] = {"app.ts#buchen": ["W"]}
        self.index["files"] = {}
        self.index["fingerprints"] = {"app.ts#buchen": "a" * 64}
        drift = self.lookup(self.commit(), "W", code=1)
        self.assertEqual(drift["requirements"], {})
        self.assertIn("Fingerabdruck veraltet", str(drift["gaps"]))
        del self.index["fingerprints"]
        self.write("app.ts", "function anders() {}\n")
        absent = self.lookup(self.commit(), "app.ts#buchen", code=1)
        self.assertEqual(absent["requirements"], {})
        self.assertIn("Deklaration fehlt", str(absent["gaps"]))

    @compiler
    def test_project_code_and_environment_do_not_control_lookup(self):
        self.index["symbols"] = {"app.ts#buchen": ["W"]}
        commit = self.commit()
        self.write("zustandswirkung.py", "raise RuntimeError('lokaler Import')")
        self.write("local.js", "require('node:fs').writeFileSync('executed', 'yes')")
        self.write("node.exe" if os.name == "nt" else "node", "unbrauchbar")
        env = dict(PATH=os.pathsep.join([str(self.repo), ".", os.environ["PATH"]]),
                   NODE_OPTIONS="--require ./local.js", GIT_DIR="unbekannt")
        self.lookup(commit, "W", **env)
        self.lookup(commit, "W", code=1, ARCH_TYPESCRIPT=str(self.repo / "local.js"))
        self.assertFalse((self.repo / "executed").exists())
