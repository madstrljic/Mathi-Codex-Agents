import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "shared/tools/fachsitzung.py"
SESSION = "codex:lauf-17:preis"


class Fachsitzung(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.git("init", "-q")
        self.file = self.root / "preis.md"
        self.file.write_text("P1 offen", encoding="utf-8")
        self.first = self.commit()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(self.root / "keine"),
             *args], cwd=self.root, stderr=subprocess.PIPE, text=True).strip()

    def commit(self):
        self.git("add", "preis.md")
        self.git("commit", "-qm", "Stand")
        return self.git("rev-parse", "HEAD")

    def call(self, *args, fail=False, root=None):
        out = subprocess.run([sys.executable, "-IB", "-X", "utf8", str(TOOL), *args],
                             cwd=root or self.root, capture_output=True, env=os.environ.copy())
        self.assertEqual(out.returncode, 1 if fail else 0, out.stderr.decode(errors="replace"))
        return json.loads(out.stdout)

    def test_two_tickets_and_condensed_return(self):
        self.assertEqual(self.call("suche", "preis")["aktion"], "bestand_pruefen")
        self.call("bestand", "preis", SESSION)
        self.call("merke", "preis", SESSION, "07", "P1", self.first, "preis.md", "offen")
        self.assertEqual(self.call("suche", "preis", "08", "P2")["verlauf"], [])
        self.file.write_text("P2", encoding="utf-8")
        second = self.commit()
        self.call("merke", "preis", SESSION, "08", "P2", second, "preis.md", "geklärt")
        ret = self.call("suche", "preis", "07", "P1")
        self.assertEqual(ret["sitzung"], SESSION)
        self.assertEqual(ret["aktion"], "fortsetzen")
        self.assertEqual(ret["kopf"], second)
        self.assertEqual(len(ret["verlauf"]), 1)
        self.assertEqual(ret["verlauf"][0]["stand"], self.first)
        self.assertTrue(ret["verlauf"][0]["drift"])
        self.assertEqual(ret["verlauf"][0]["status"], "offen")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_only_one_permission_to_start(self):
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: self.call("reserviere", "preis", "--bestand-geprueft"), range(4)))
        self.assertCountEqual([row["aktion"] for row in results], ["starten"] + ["reserviert"] * 3)
        token = next(row["auftrag"] for row in results if row["aktion"] == "starten")
        self.assertFalse(any("auftrag" in row for row in results if row["aktion"] == "reserviert"))
        self.call("binde", "preis", "falsch", SESSION, fail=True)
        self.call("bestand", "preis", SESSION, fail=True)
        self.call("binde", "preis", token, SESSION)
        self.call("binde", "preis", token, "claude:andere", fail=True)
        self.assertEqual(self.call("reserviere", "preis", "--bestand-geprueft")["aktion"], "fortsetzen")

    def test_missing_session_and_handover(self):
        self.call("bestand", "preis", SESSION)
        self.call("merke", "preis", SESSION, "07", "P1", self.first, "preis.md", "offen")
        self.call("uebergabe", "preis", "fremd", "preis.md", "--stillgelegt", fail=True)
        self.call("uebergabe", "preis", SESSION, "../weg.md", "--stillgelegt", fail=True)
        replacement = self.call("uebergabe", "preis", SESSION, "preis.md", "--stillgelegt")
        self.assertEqual(self.call("suche", "preis")["aktion"], "reserviert")
        self.call("binde", "preis", replacement["auftrag"], SESSION, fail=True)
        self.call("binde", "preis", replacement["auftrag"], "claude:r2")
        self.call("merke", "preis", SESSION, "07", "P1", self.first, "preis.md", "geklärt", fail=True)
        found = self.call("suche", "preis", "07", "P1")
        self.assertEqual(found["sitzung"], "claude:r2")
        self.assertEqual(found["verlauf"][0]["sitzung"], SESSION)
        self.assertEqual(found["uebergabe"]["pfad"], "preis.md")
        self.assertEqual(found["verlauf"][0]["status"], "offen")

    def test_independent_mandates_and_contexts(self):
        self.call("bestand", "preis", SESSION)
        self.call("bestand", "spec", SESSION, fail=True)
        self.call("bestand", "preis", "claude:neu", fail=True)
        self.call("merke", "preis", SESSION, "07", "P1", "HEAD", "preis.md", "offen", fail=True)
        self.call("merke", "preis", SESSION, "07", "P1", "f"*40, "preis.md", "offen", fail=True)
        other = self.root / "zweites"
        other.mkdir()
        self.call("suche", "preis", root=other, fail=True)
        self.git("init", "-q", "zweites")
        self.assertEqual(self.call("suche", "preis", root=other)["aktion"], "bestand_pruefen")

    def test_require_real_keys_and_nonempty_evidence(self):
        self.call("bestand", "preis", "reserviert:9", fail=True)
        self.call("bestand", "preis", SESSION)
        for ticket, rid in (("", "P1"), ("07", "  "), ("07", " P1")):
            self.call("merke", "preis", SESSION, ticket, rid, self.first, "preis.md", "offen", fail=True)
        for body in (b"", b" \t\r\n", b"\xef\xbb\xbf "):
            self.file.write_bytes(body)
            self.call("merke", "preis", SESSION, "07", "P1", self.first, "preis.md", "offen", fail=True)
            self.call("uebergabe", "preis", SESSION, "preis.md", "--stillgelegt", fail=True)
        self.assertEqual(self.call("suche", "preis", "07", "P1")["verlauf"], [])

    def test_aborted_start_and_stale_handover(self):
        first = self.call("reserviere", "preis", "--bestand-geprueft")
        res = self.call("uebergabe", "preis", "reserviert:" + str(first["nr"]), "preis.md", "--stillgelegt")
        self.call("binde", "preis", first["auftrag"], SESSION, fail=True)
        self.call("binde", "preis", res["auftrag"], "reserviert:2", fail=True)
        self.file.write_text("neuer Auftrag", encoding="utf-8")
        self.call("binde", "preis", res["auftrag"], SESSION, fail=True)
        self.assertTrue(self.call("suche", "preis")["uebergabe"]["drift"])
