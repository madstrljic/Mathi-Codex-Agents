"""Lokale Tickets in einem projektfremden Beispiel, ohne Netz oder Produktstart."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "setups/entwicklung/tools/ticketkontext.py"


class ContextTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=.git/leer",
                                        "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
                                        "-c", "commit.gpgSign=false", *args], cwd=self.repo).decode().strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet")
        self.slug = ".scratch/ausleihe"
        self.folder = self.repo / self.slug
        (self.folder / "issues").mkdir(parents=True)
        for k, rid in (("01", "L1"), ("02", "L2")):
            (self.folder / "issues" / (k + "-fall.md")).write_text(
                f"# {k}: Ausleihe {k}\nStatus: ready-for-agent\nBlocked by: None\nAnforderungen: {rid}\n\n"
                "## What to build\nAusleihe\n\n## Acceptance criteria\n- [ ] Rückgabe\n", encoding="utf-8")
        for role in ["architektur/agents/architekturleitung", "architektur/agents/bereichsarchitekt",
                     "entwicklung/agents/implementierer"]:
            target = self.repo / ".agentenkatalog/setups" / role
            target.mkdir(parents=True)
            (target / "AGENT.md").write_text("Rolle")
        (self.repo / "architektur").mkdir()
        for name in ("fach.md", "regeln.md", "anzeige.ts", "ausleihe.test.ts"):
            (self.repo / name).write_text("L1 Ausleihen\nL2 Anzeigen\n", encoding="utf-8")
        self.index = dict(version=1, parents={"ort": "haus", "haus": None},
                          requirements={"L1": dict(owner="ort", ref="fach.md", requires=[]),
                                        "L2": dict(owner="haus", ref="fach.md", requires=["L1"])},
                          files={"anzeige.ts": ["L1", "L2"], "ausleihe.test.ts": ["L1", "L2"]},
                          symbols={}, guidelines={"*": ["regeln.md"]})
        state = dict(owner="ort", writers=["L1"], readers=["L2"], guards=[])
        (self.repo / "architektur/zustaende.json").write_text(
            json.dumps(dict(version=1, objects={"BESTAND": state})))
        self.base = self.commit()

    def commit(self):
        (self.repo / "architektur/wirkung.json").write_text(json.dumps(self.index))
        self.git("add", "architektur", ".agentenkatalog", "*.md", "*.ts")
        self.git("commit", "-qm", "Labor")
        return self.git("rev-parse", "HEAD")

    def read(self, *args, code=0, slug=None):
        p = subprocess.run([sys.executable, "-IB", TOOL, slug or self.slug, *args], cwd=self.repo,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout)
        self.assertNotIn(str(self.repo), p.stdout)
        return json.loads(p.stdout)

    def test_batch(self):
        result = self.read("01", "02")
        self.assertEqual(result["stand"], self.base)
        self.assertEqual(result["gemeinsame_pfade"]["anzeige.ts"], ["01", "02"])
        self.assertEqual(result["testpfade"]["ausleihe.test.ts"], ["L1", "L2"])
        self.assertEqual(result["anforderungen"]["L1"], ["ort", "fach.md", 1])
        self.assertEqual(result["zustaende"]["BESTAND"]["readers"], ["L2"])
        self.assertEqual(result["bereiche"]["ort"]["eltern"], "haus")
        self.assertEqual(result["bereiche"]["haus"]["rolle"], "solution")
        self.assertEqual(self.read("01", "--kurz")["testpfade"], 1)
        self.assertFalse(result["luecken"])

    def test_pin_and_missing(self):
        (self.repo / "ausleihe.test.ts").unlink()
        self.index["guidelines"]["*"] = ["../extern.md"]
        self.commit()
        self.assertEqual(self.read("--stand", self.base)["luecken"], [])
        result = self.read(code=1)
        self.assertNotIn("../extern.md", json.dumps(result))
        self.assertIn("ausleihe.test.ts", result["fehlende_dateien"])
        self.assertTrue(any("Testpfad" in x for x in result["luecken"]))

    def test_missing_role_and_objection(self):
        (self.repo / ".agentenkatalog/setups/architektur/agents/bereichsarchitekt/AGENT.md").unlink()
        self.commit()
        with (self.folder / "issues/01-fall.md").open("a", encoding="utf-8") as f:
            f.write("\n## Comments\n### Auflage A1\n- Stand: abc1234\n- Bisher: ort\n"
                    "- Betroffen: ort\n- Befund: Leserprobe fehlt\n")
        result = self.read(code=1)
        self.assertEqual(result["tickets"]["01"]["einwaende"], 1)
        self.assertIn("Rolleneinstieg fach fehlt", result["luecken"])

    def test_no_traversal_or_unbound_order(self):
        for path in (".scratch/../ausleihe", "C:/users/privat", ".scratch/x/y"):
            self.assertTrue(self.read(code=1, slug=path)["luecken"])
        (self.folder / "arbeitswege.json").write_text('{"plan":"alt","folge":{},"pruefen":{}}')
        self.assertTrue(self.read(code=1)["luecken"])

    def test_pinned_paths_and_cycle(self):
        helper = runpy.run_path(str(TOOL))
        data = dict(plan="aktuell", folge={"anzeige.ts": ["01", "02"]},
                    pruefen={"01": ["noch.test.ts", "../extern.test.ts", "ausleihe.test.ts"]})
        path = self.folder / "arbeitswege.json"
        path.write_text(json.dumps(data))
        gaps = set()
        def resolve(blocks):
            return helper["routes"](self.folder, "aktuell", blocks, {"01": {}},
                                     lambda p: p in ("anzeige.ts", "ausleihe.test.ts"),
                                     lambda p: ".." not in p and not os.path.isabs(p), gaps)
        order, checks = resolve({"01": [], "02": []})
        self.assertEqual(order, data["folge"])
        self.assertEqual(checks["01"], ["ausleihe.test.ts"])
        self.assertIn("01 Prüfpfad fehlt: noch.test.ts", gaps)
        self.assertNotIn("../extern", str(gaps))
        with self.assertRaisesRegex(ValueError, "Widerspruch"):
            resolve({"01": ["02"], "02": []})
