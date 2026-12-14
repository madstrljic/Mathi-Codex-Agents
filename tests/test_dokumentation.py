"""Navigation und Herkunft der dokumentierten Entscheidungen."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream/mattpocock-skills"


class DokumentationTest(unittest.TestCase):
    def test_einstiege_fuehren_zu_versionierten_dateien(self):
        pages = [*ROOT.glob("*.md"), ROOT / "docs/README.md", ROOT / "docs/adr/README.md",
                 ROOT / "docs/adr/0024-taegliche-quellenpflege.md",
                 ROOT / "setups/repo-pflege/knowledge/quellenpflege.md",
                 *ROOT.glob("docs/architektur/katalog/**/*.md")]
        for page in pages:
            for href in re.findall(r"\]\((?!https?://|#)([^)# ]+)", page.read_text(encoding="utf-8-sig")):
                with self.subTest(page=page.relative_to(ROOT), href=href):
                    path = (page.parent / href).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), path)

    def test_register_und_alle_quellstaende_haben_eine_entscheidung(self):
        register = ROOT / "docs/adr/README.md"
        links = re.findall(r"\[(\d{4})\]\(([^)]+\.md)\)", register.read_text(encoding="utf-8"))
        self.assertEqual(len(links), len({number for number, path in links}))
        self.assertEqual({name for number, name in links if name.startswith(number + "-")},
                         {p.name for p in register.parent.glob("[0-9]*.md")})
        stock = json.loads((UPSTREAM / "bestand.json").read_bytes())
        log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for entry in stock["verlauf"]:
            with self.subTest(commit=entry["commit"]):
                record = (ROOT / entry["entscheidung"]).read_text(encoding="utf-8-sig")
                self.assertIn(entry["commit"], record)
                self.assertIn(entry["url"], record)
                self.assertIn(entry["entscheidung"], log)

    def test_dokumentierte_skills_verweisen_auf_die_passende_anleitung(self):
        stock = json.loads((UPSTREAM / "bestand.json").read_bytes())
        plugin = json.loads((UPSTREAM / ".claude-plugin/plugin.json").read_bytes())
        guide = (ROOT / "docs/entwicklung/skillwege.md").read_text(encoding="utf-8")
        links = re.findall(r"\[Anleitung\]\(([^)]+)\)", guide)
        prefix = f"{stock['url']}/blob/{stock['commit']}/docs/"
        self.assertCountEqual(links, [prefix + path.removeprefix("./skills/") + ".md"
                                      for path in plugin["skills"]])
