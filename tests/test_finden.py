"""Abfrage immer auf dem angegebenen Stand, auch wenn der Arbeitsbaum davon abweicht."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from setups.architektur.tools import finden


class FindenTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Labor")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.hooksPath", str(self.root / ".git/off"))
        self.git("config", "commit.gpgSign", "false")
        (self.root / "architektur").mkdir()
        self.idx = dict(version=1, parents={"x": "y", "y": None}, files={"t.ts": ["V1"]},
                        symbols={"t.ts#lesen": ["V1"]}, requirements={})
        for key in ["V1", "P1", "A1", "A2"]:
            name = "p" if key == "P1" else "v"
            self.idx["requirements"][key] = dict(
                owner="y" if key == "P1" else "x", ref=f"architektur/{name}.md",
                requires=["P1"] if key == "V1" else [], keywords=["Produktsuche"])
        self.file("architektur/p.md", "| P1 | Preis erhalten |\n")
        self.file("architektur/v.md", "V1 | Kündigung\nA1 | Laufzeit\nA2 | Storno\n")
        self.file("t.ts", "export function lesen() {}\n")
        self.base = self.commit()

    def file(self, name, data):
        (self.root / name).write_text(data, encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE).decode().strip()

    def commit(self):
        self.file(finden.INDEX, json.dumps(self.idx))
        self.git("add", ".")
        self.git("commit", "-qm", "Labor")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, rev=None, code=0, stdin=b""):
        cmd = [sys.executable, "-I", finden.__file__, rev or self.base, *args]
        run = subprocess.run(cmd, input=stdin, cwd=self.root, capture_output=True)
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def test_exact_and_free_text(self):
        for term in ("V1", "t.ts#lesen", "t.ts", "Kündigung"):
            response = self.cli(term)
            self.assertEqual(response["treffer"], ["V1"])
            self.assertEqual(response["belege"]["P1"]["wo"], "architektur/p.md:1")
        self.assertEqual(self.cli("Laufzeit", "--index")["treffer"], ["A1"])
        self.assertEqual(self.cli("Vertragsende", "--begriffe", "Kündigung")["treffer"], ["V1"])
        self.assertEqual(self.cli('?"*()', code=1)["belege"], {})

    def test_registered_short_terms(self):
        self.file("architektur/v.md", "V1 | Packets via CAN bus.\nA1 | The device can read IO.\nA2 | Storno\n")
        before = self.commit()
        self.idx["requirements"]["V1"]["keywords"] = ["CAN", "IO", "C++"]
        self.idx["requirements"]["A2"]["keywords"] = ["C#", "V1"]
        target = self.commit()
        for flags in ((), ("--index",)):
            for term in ("CAN", "io", "C++", "V1"):
                with self.subTest(term=term, flags=flags):
                    hit = self.cli(term, *flags, rev=target)
                    self.assertEqual(hit["treffer"], ["V1"])
                    self.assertEqual(hit["belege"]["P1"]["wo"], "architektur/p.md:1")
            self.assertEqual(self.cli("C#", *flags, rev=target)["treffer"], ["A2"])
            self.assertEqual(self.cli("CAN", *flags, rev=before, code=1)["treffer"], [])
            for term in ("the", "wie"):
                self.assertEqual(self.cli(term, *flags, rev=target, code=1)["treffer"], [])
            self.assertEqual(self.cli("Can the device", *flags, rev=target)["treffer"], ["A1"])
            for term in ("CAN", "C++"):
                extra = self.cli("Can the device", "--begriffe", term, *flags, rev=target)
                self.assertEqual(set(extra["treffer"]), {"V1", "A1"})

    def test_shared_short_term(self):
        for key in ("A1", "A2"):
            self.idx["requirements"][key]["keywords"] = ["CAN"]
        hit = self.cli("CAN", "--limit", "1", rev=self.commit())
        self.assertEqual((hit["treffer"], hit["weitere"]), (["A1"], 1))

    def test_brief_and_limits(self):
        hit = self.cli("V1", "--kurz")
        self.assertEqual(hit["nachlesen"], ["P1"])
        self.assertNotIn("P1", hit["belege"])
        self.assertEqual(self.cli("Produktsuche", "--limit", "1")["weitere"], 3)
        cut = self.cli("V1", "--zeichen", "200", code=1)
        self.assertGreater(cut["rest"], 0)
        self.assertLessEqual(len(finden.dump(cut)), 200)

    def test_unavailable_database(self):
        db = finden.Catalog(self.base, self.idx, {
            "architektur/p.md": "P1 | Preis",
            "architektur/v.md": "A1 | Laufzeit\nA2 | Storno\nV1 | Kündigung"}, {"t.ts"})
        with patch.object(finden, "sqlite3", None):
            out = db.answer("Laufzeit", mode="auto")
            self.assertEqual((out["suche"], out["treffer"]), ("index", ["A1"]))

    def test_equal_term_weights_break_ties_by_id(self):
        # Symmetrische Kandidaten, unterschiedliche Häufigkeiten der gemeinsamen Wörter.
        for size in range(4, 40):
            lines = ["A1 | Markt Rabatt Filiale Nord", "A2 | Markt Rabatt Filiale West"]
            for k in range(size - 2):
                shared = " ".join(["Markt", "Rabatt", "Filiale"][:k % 4])
                lines.append(f"B{k} | {shared} Kunde")
            req = {line.split()[0]: dict(owner="xy", ref="a.md", requires=[]) for line in lines}
            data = dict(parents={"xy": None}, requirements=req, symbols={}, files={})
            db = finden.Catalog(self.base, data, {"a.md": "\n".join(lines)}, set())
            query = "Filiale Nord West Rabatt Markt"
            score = db.lexical(query)
            self.assertEqual(score["A1"], score["A2"])
            self.assertEqual(db.rank(query)[:2], ["A1", "A2"])

    def test_missing_and_conflicting_evidence(self):
        (self.root / "architektur/p.md").unlink()
        self.assertFalse(self.cli("V1")["offen"])
        deleted = self.commit()
        self.assertIn("V1", self.cli("V1", rev=deleted, code=1)["belege"])
        self.file("architektur/p.md", "P1 | 12\nP1 | 19\n")
        conflict = self.cli("V1", rev=self.commit(), code=1)
        self.assertNotIn("P1", conflict["belege"])
        self.assertIn("mehrdeutig", conflict["offen"][0])
        self.file("architektur/p.md", "P1 | 19\n")
        (self.root / "t.ts").unlink()
        self.assertIn("t.ts", self.cli("V1", rev=self.commit(), code=1)["offen"][0])

    def test_cycles_and_revision(self):
        self.idx["requirements"]["P1"]["requires"] = ["V1"]
        self.assertIn("zyklisch", self.cli("V1", rev=self.commit(), code=2)["fehler"])
        self.assertIn("Commit-ID", self.cli("V1", rev="HEAD", code=2)["fehler"])

    def test_vectors_private_and_bound(self):
        packet = self.cli("--export")
        packet.update(model="lokal@1", query="Kündigung", vector=[1, 0],
                      docs={k: [1, 0] for k in packet["docs"]})
        def encoded(**kw):
            return json.dumps(dict(packet, **kw), ensure_ascii=False).encode()
        def run(*more, data=None, code=2, rev=None):
            return self.cli("Kündigung", "--vektoren", *more,
                            rev=rev, code=code, stdin=data or encoded())
        self.assertEqual(run(code=0)["suche"], "hybrid")
        for key in ("V1", "t.ts", "t.ts#lesen"):
            args = (key, "--begriffe", "Laufzeit", "--vektoren")
            hit = self.cli(*args, stdin=encoded(query=key+" Laufzeit"))
            self.assertEqual((hit["suche"], hit["treffer"]), ("direkt", ["V1"]))
            self.assertIn("P1", hit["belege"])
            self.assertIn("veraltet", self.cli(*args, code=2, stdin=encoded())["fehler"])
        self.assertIn("Kontext", run("--zeichen", "40")["fehler"])
        for bad in [b"null", b'{"privat":1,"privat":2}', encoded(model=True),
                    encoded(digest="alt"), encoded(query="privat"),
                    encoded(vector=[0, 0]), encoded(vector=[1, 2, 3]),
                    encoded(vector=[1, float("nan")]), encoded(docs={})]:
            error = run(data=bad)["fehler"]
            self.assertNotIn("privat", error)
            self.assertIn("Vektor", error)
        self.file("t.ts", "export function lesen() { return 1 }")
        self.assertIn("veraltet", run(rev=self.commit())["fehler"])


if __name__ == "__main__":
    unittest.main()
