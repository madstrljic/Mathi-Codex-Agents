import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "setups/architektur/tools/inventar.py"


class InventarTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet")
        self.git("config", "core.hooksPath", str(self.repo / ".git/leer"))
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgSign", "false")
        for kind in ("mond", "meer", "berg"):
            self.write(f"module/{kind}/anker.yml")
            self.write(f"module/{kind}/rollen/farbe.md")
        self.write("module/meer/zusatz.json")
        self.write("module/fremd/anker.yml")
        self.write("apps/nord/FarbeKarte.py")
        self.write("apps/nord/pyproject.toml")
        self.write("apps/süd/karte_farbe.dart")
        self.write("apps/süd/pubspec.yaml")
        self.base = self.commit()

    def write(self, name):
        ziel = self.repo / name
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text("NICHT IM BERICHT", encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo).decode().strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "Stand")
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, cwd=None, code=0):
        result = subprocess.run([sys.executable, "-I", str(TOOL), *args],
                                cwd=cwd or self.repo, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertEqual(result.stdout, b"")
        return result.stdout

    def test_eingebettete_werkzeuge_getrennt_aber_auffindbar(self):
        self.write(".agentenkatalog/beispiel/package.json")
        self.assertIn(".agentenkatalog/beispiel/package.json", json.loads(self.cli(self.commit()))["marker"])
        self.write(".agentenkatalog/manifest.lock.json")
        self.write("agentenkatalog.json")
        end = self.commit()
        report = json.loads(self.cli(end, "--details"))
        self.assertEqual(report["ausgelassen"], {"agentenkatalog": 2})
        self.assertNotIn(".agentenkatalog/beispiel/package.json", report["pfade"])
        self.assertEqual(json.loads(self.cli(end, "--pfad", ".agentenkatalog"))["dateien"], 2)

    def test_struktur_und_querschnitt(self):
        ausgabe = self.cli(self.base)
        self.assertNotIn(b"NICHT IM BERICHT", ausgabe)
        bericht = json.loads(ausgabe)
        self.assertEqual(bericht["geschwister"], [
            {"unter": "module", "kinder": {"berg": 2, "meer": 3, "mond": 2},
             "gemeinsam": ["anker.yml", "rollen/farbe.md"]}])
        self.assertEqual(bericht["marker"], ["apps/nord/pyproject.toml", "apps/süd/pubspec.yaml"])
        self.assertEqual(bericht["wortfamilien"]["farbe"]["orte"], 5)
        self.assertEqual(bericht["wortfamilien"]["farbe"]["anzahl"], 5)
        self.assertNotIn("pfade", bericht)

    def test_fokus_ist_literal_und_relativ(self):
        args = ("--pfad", "apps", "--wort", "Farbe", "--details")
        bericht = json.loads(self.cli(self.base, *args))
        self.assertEqual(bericht["pfade"], ["nord/FarbeKarte.py", "süd/karte_farbe.dart"])
        self.assertEqual(bericht["pfade"], bericht["wortfamilien"]["farbe"]["belege"])
        leer = json.loads(self.cli(self.base, "--wort", "farb"))
        self.assertEqual(leer["dateien"], 0)
        for pfad in ("app", "apps/*", "../apps"):
            self.cli(self.base, "--pfad", pfad, code=2)

    def test_fester_stand_trotz_ersetzung_und_lokaler_arbeit(self):
        vorher = self.cli(self.base)
        self.write("apps/süd/neu.js")
        self.git("replace", self.base, self.commit())
        self.write("noch-neuer.js")
        self.git("add", "noch-neuer.js")
        self.write("unversioniert.js")
        self.assertEqual(vorher, self.cli(self.base))

    def test_nur_lokaler_voller_commit_ab_wurzel(self):
        for falsch in ("HEAD", self.base[:8], self.git("rev-parse", "HEAD^{tree}"), "f" * 40):
            self.cli(falsch, code=2)
        self.cli(self.base, cwd=self.repo / "module", code=2)

    def test_fehlender_commit_wird_nicht_nachgeladen(self):
        lokal = self.repo / "teil"
        lokal.mkdir()
        self.git("-C", "teil", "init", "-q")
        self.git("-C", "teil", "remote", "add", "origin", self.repo.as_uri())
        self.git("-C", "teil", "config", "remote.origin.promisor", "true")
        self.cli(self.base, cwd=lokal, code=2)
        self.assertEqual(self.git("-C", "teil", "count-objects", "-v").splitlines()[0], "count: 0")

    def test_links_werden_nicht_verfolgt(self):
        blob = self.git("rev-parse", "HEAD:apps/nord/FarbeKarte.py")
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob},link")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{self.base},extern")
        self.git("commit", "-qm", "Link und Submodul")
        bericht = json.loads(self.cli(self.git("rev-parse", "HEAD"), "--details"))
        self.assertEqual(bericht["ausgelassen"], {"120000": 1, "160000": 1})
        self.assertEqual(len(bericht["pfade"]), 12)

    def test_kuerzung_sichtbar_und_aufloesbar(self):
        for i in range(52):
            self.write(f"serie/{i}/a.txt")
            self.write(f"serie/{i}/b.txt")
        stand = self.commit()
        kurz = json.loads(self.cli(stand))
        self.assertEqual(kurz["geschwister"][0]["weitere"]["kinder"], 2)
        self.assertGreater(kurz["weitere"]["ordner"], 0)
        lang = json.loads(self.cli(stand, "--details"))
        self.assertEqual(len(lang["geschwister"][0]["kinder"]), 52)
        self.assertNotIn("weitere", lang)


if __name__ == "__main__":
    unittest.main()
