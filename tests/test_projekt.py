"""Übt die Übernahme aus der README mit zwei lokalen Git-Repositories."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def git(directory, *args, check=True):
    return subprocess.run(
        ["git", "-c", "user.name=Katalogtest", "-c", "user.email=test@localhost", *args],
        cwd=directory, check=check, capture_output=True, text=True, encoding="utf-8",
    )


class ProjectTest(unittest.TestCase):
    def test_install_update_conflict_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp, "Katalog mit Leerzeichen")
            target = Path(tmp, "Projekt")
            source.mkdir()
            target.mkdir()
            # upstream/.gitattributes hält die Originale auch im Submodul bytegleich.
            for name in ("shared", "setups", "upstream", "docs/adr"):
                shutil.copytree(ROOT / name, source / name, ignore=shutil.ignore_patterns("__pycache__"))
            git(source, "init", "-q")
            git(source, "add", ".")
            git(source, "commit", "-qm", "Katalogstand eins")
            old = git(source, "rev-parse", "HEAD").stdout.strip()

            git(target, "init", "-q")
            rules = target / "AGENTS.md"
            rules.write_text("Projektregel für Eingabedaten.\n", encoding="utf-8")
            git(target, "add", ".")
            git(target, "commit", "-qm", "Projektstart")
            git(target, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), ".agentenkatalog")
            sub = target / ".agentenkatalog"
            with rules.open("a", encoding="utf-8") as stream:
                stream.write("Verwende .agentenkatalog/setups/szenario-review/setup.toml für Reviews.\n")
            expected_rules = rules.read_bytes()
            git(target, "add", ".")
            git(target, "commit", "-qm", "Setup auswählen")
            self.assertEqual(git(sub, "rev-parse", "HEAD").stdout.strip(), old)
            clone = target.parent / "weiterer-clone"
            git(target.parent, "clone", "-q", "--no-recurse-submodules", str(target), str(clone))
            self.assertTrue(git(clone, "submodule", "status").stdout.startswith("-"))
            self.assertFalse((clone / ".agentenkatalog/setups/szenario-review/setup.toml").exists())
            git(clone, "-c", "protocol.file.allow=always", "submodule", "update", "--init")
            self.assertTrue((clone / ".agentenkatalog/setups/szenario-review/setup.toml").is_file())

            change = Path("shared/knowledge/katalogformat.md")
            with (source / change).open("a", encoding="utf-8") as stream:
                stream.write("\nGeprüfte Regelerweiterung.\n")
            git(source, "commit", "-qam", "Katalogstand zwei")
            new = git(source, "rev-parse", "HEAD").stdout.strip()
            git(sub, "fetch", "origin")
            self.assertIn("Geprüfte Regelerweiterung", git(sub, "diff", "HEAD", new).stdout)

            local_work = b"Eigener noch nicht abgeschlossener Entwurf.\n"
            (sub / change).write_bytes(local_work)
            self.assertTrue(git(sub, "status", "--short").stdout)
            self.assertNotEqual(git(sub, "switch", "--detach", new, check=False).returncode, 0)
            self.assertEqual((sub / change).read_bytes(), local_work)
            self.assertEqual(git(sub, "rev-parse", "HEAD").stdout.strip(), old)

            # Der lokale Entwurf bleibt im Stash der wegwerfbaren Testkopie verfügbar.
            git(sub, "stash", "push", "-qm", "Lokaler Testentwurf")
            git(sub, "switch", "--detach", new)
            checker = [sys.executable, "-X", "utf8", str(sub / "shared/tools/check_catalog.py")]
            report = subprocess.run([*checker, "--affected", old], cwd=target, capture_output=True,
                                    text=True, encoding="utf-8", check=True)
            selection = next(line for line in report.stdout.splitlines() if line.startswith("Betroffene Setups:"))
            self.assertIn("repo-pflege", selection.partition(":")[2].strip().split(", "))
            git(sub, "switch", "--detach", new)
            self.assertFalse(git(sub, "status", "--short").stdout)
            self.assertEqual(git(sub, "rev-parse", "HEAD").stdout.strip(), new)
            self.assertEqual(rules.read_bytes(), expected_rules)
            git(target, "submodule", "update", "--checkout", "--", ".agentenkatalog")
            self.assertEqual(git(sub, "rev-parse", "HEAD").stdout.strip(), old)
            self.assertFalse(git(target, "status", "--short").stdout)

            git(sub, "switch", "--detach", old)
            (sub / "lokal.md").write_text("Eigene Arbeit\n", encoding="utf-8")
            git(sub, "add", "lokal.md")
            git(sub, "commit", "-qm", "Lokaler Commit im Submodul")
            local = git(sub, "rev-parse", "HEAD").stdout.strip()
            self.assertFalse(git(sub, "status", "--short").stdout)
            self.assertTrue(git(target, "submodule", "status").stdout.startswith("+"))
            git(sub, "branch", "gesicherter-stand", local)
            git(sub, "switch", "--detach", new)
            self.assertEqual(git(sub, "rev-parse", "gesicherter-stand").stdout.strip(), local)
