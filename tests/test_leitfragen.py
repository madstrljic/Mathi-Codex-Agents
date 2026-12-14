"""Nur eigene Arbeitsabläufe. Die eingebundenen Originale bleiben unverändert."""
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class LeitfragenTests(unittest.TestCase):
    def test_jeder_eigene_schritt_beginnt_mit_der_prueffrage(self):
        for base in ("setups", "shared"):
            for name in ("AGENT.md", "SKILL.md"):
                for file in sorted((ROOT / base).rglob(name)):
                    with self.subTest(path=file.relative_to(ROOT)):
                        content = file.read_text(encoding="utf-8")
                        body = content.split("## Ablauf\n", 1)[1].split("\n## ", 1)[0]
                        steps = re.findall(r"^\d+\. (.+)$", body, re.MULTILINE)
                        self.assertTrue(steps)
                        for step in steps:
                            self.assertRegex(step, r"^\*\*[^*\n]+\?\*\* ")
