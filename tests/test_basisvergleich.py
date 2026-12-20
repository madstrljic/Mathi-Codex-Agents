import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "shared/tools/basisvergleich.py"


class Basisvergleich(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.root = Path(area.name)
        self.git("init", "--quiet", "--template=")
        self.base = self.commit("regel.bin", b"\0alt")
        self.head = self.commit("regel.bin", b"\0neu")
        self.git("switch", "--detach", self.base)

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "core.hooksPath=keine", "-c", "commit.gpgSign=false",
             "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
            cwd=self.root, capture_output=True, check=True,
        ).stdout.decode().strip()

    def commit(self, name, data):
        (self.root / name).write_bytes(data)
        self.git("add", "--", name)
        self.git("commit", "-qm", "Probe")
        return self.git("rev-parse", "HEAD")

    def compare(self, base, head, new, code):
        result = subprocess.run(
            [sys.executable, "-IB", str(TOOL), base, head, new], cwd=self.root,
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def test_same_delta_does_not_grant_release_or_change_checkout(self):
        new = self.commit("zweite datei", b"unrelated")
        (self.root / "regel.bin").write_bytes(b"local")
        before = self.git("status", "--porcelain"), self.git("show-ref")
        data = json.loads(self.compare(self.base, self.head, new, 0).stdout)
        self.assertTrue(data["bytegleich"])
        self.assertEqual(data["vorher"], data["nachher"])
        self.assertFalse(data["freigabe"])
        self.assertEqual(self.git("rev-parse", "HEAD"), new)
        self.assertEqual(before, (self.git("status", "--porcelain"), self.git("show-ref")))
        self.assertEqual((self.root / "regel.bin").read_bytes(), b"local")
        self.assertEqual(self.git("rev-parse", data["baum"] + ":regel.bin"),
                         self.git("rev-parse", self.head + ":regel.bin"))

    def test_same_path_requires_review(self):
        new = self.commit("regel.bin", b"\0andere")
        self.assertIn(b"Gemeinsame Pfade", self.compare(self.base, self.head, new, 2).stderr)

    def test_no_moving_refs_or_false_base_or_empty_contribution(self):
        new = self.commit("zusatz", b"extra")
        self.compare(self.base, "HEAD", new, 2)
        self.compare(self.head, self.head, new, 2)
        self.compare(self.base, self.base, new, 2)
