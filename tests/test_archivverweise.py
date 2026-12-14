import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "setups/architektur/skills/wissenspflege/scripts/pruefe_verweise.py"


class ArchivverweiseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name) / "projekt"
        self.akte = self.repo / "architektur/kind/akte.md"
        self.akte.parent.mkdir(parents=True)
        self.git("init", "--quiet")
        self.git("config", "core.hooksPath", str(self.repo.parent / "leere-hooks"))
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgSign", "false")

    def git(self, *args, data=None):
        return subprocess.run(
            ["git", "-C", str(self.repo), *args], input=data.encode("utf-8") if data else None,
            capture_output=True, check=True,
        ).stdout.decode("utf-8").strip()

    def put_archive(self, text):
        self.akte.write_text(text, encoding="utf-8")
        self.git("add", "--", "architektur")

    def check_archive(self, *args, archive="architektur"):
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(CHECKER),
             "--repo", str(self.repo), *args, archive],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_only_the_selected_git_snapshot_proves_a_file(self):
        self.put_archive("[Lieferung](../../neu.md)\n[Review](../../neu.md)\n")
        self.git("commit", "-qm", "Ausgangsakte")
        before = self.git("rev-parse", "HEAD")
        (self.repo / "neu.md").write_text("Original\n", encoding="utf-8")
        for mode in [("--rev", before), ("--index",)]:
            with self.subTest(mode=mode):
                result = self.check_archive(*mode)
                self.assertNotEqual(result.returncode, 0)
                lines = (result.stdout + result.stderr).splitlines()
                self.assertEqual(len([line for line in lines if "neu.md" in line]), 2, lines)
        self.git("add", "--intent-to-add", "--", "neu.md")
        self.assertNotEqual(self.check_archive("--index").returncode, 0)
        self.git("add", "--", "neu.md")
        result = self.check_archive("--index")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines()[0].rsplit(", ", 1)[0], "Git-Index")
        self.git("commit", "-qm", "Beleg")
        commit = self.git("rev-parse", "HEAD")
        tree = self.git("rev-parse", "HEAD^{tree}")
        for revision, expected in [("HEAD", f"Git-Commit {commit}, Git-Baum {tree}"),
                                   (tree, f"Git-Baum {tree}")]:
            with self.subTest(revision=revision):
                result = self.check_archive("--rev", revision)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(result.stdout.splitlines()[0].rsplit(", ", 1)[0], expected)
        self.assertNotEqual(self.check_archive("--rev", before).returncode, 0)

    def test_local_file_links_are_relative_to_the_owning_record(self):
        (self.repo / "Zwei Worte.md").write_text("# Beleg\n", encoding="utf-8")
        self.put_archive(
            "[Detail](../../Zwei%20Worte.md#beleg)\n"
            "[Detail](<../../Zwei Worte.md>)\n"
            "[Abschnitt](#ergebnis) und [Quelle](https://example.invalid/a)\n"
            "`[Beispiel](nur-code.md)`\n"
            "[Name]`Text`(kein-link.md)\n\n    [Beispiel](im-codeabsatz.md)\n"
            "```md\n[Beispiel](nur-im-block.md)\n```\n"
        )
        self.git("add", "--", "Zwei Worte.md")
        self.git("commit", "-qm", "Referenzen")
        result = self.check_archive("--rev", "HEAD")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.check_archive("--rev", "HEAD", archive=".").returncode, 0)
        self.assertNotEqual(self.check_archive("--rev", "HEAD", archive="vertauscht").returncode, 0)

    def test_ignored_host_and_non_file_entries_remain_unproven(self):
        self.put_archive("# Start\n")
        (self.repo / ".gitignore").write_text("lokal.log\n", encoding="utf-8")
        self.git("add", "--", ".gitignore")
        self.git("commit", "-qm", "Start")
        (self.repo / "lokal.log").write_text("Nur im Arbeitsbaum\n", encoding="utf-8")
        (self.repo.parent / "aussen.md").write_text("Außerhalb\n", encoding="utf-8")
        link_blob = self.git("hash-object", "-w", "--stdin", data="../aussen.md")
        self.git("update-index", "--add", "--cacheinfo", f"120000,{link_blob},zeiger")
        head = self.git("rev-parse", "HEAD")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{head},externes-repo")
        for target in ["../../lokal.log", "../../zeiger", "../../zeiger/inhalt", "../../zeiger/../.gitignore",
                       "../../externes-repo", "../../../aussen.md"]:
            with self.subTest(target=target):
                self.put_archive(f"[Beleg]({target})\n")
                result = self.check_archive("--index")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(self.akte.name, result.stdout + result.stderr)

    def test_missing_blob_and_unresolved_index_cannot_confirm_evidence(self):
        self.put_archive("[Original](../../ausstehend.txt)\n")
        oid = self.git("hash-object", "--stdin", data="Noch ohne lokales Objekt")
        self.git("update-index", "--add", "--cacheinfo", f"100644,{oid},ausstehend.txt")
        result = self.check_archive("--index")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ausstehend.txt", result.stdout + result.stderr)

        self.git("update-index", "--force-remove", "--", "ausstehend.txt")
        ours = self.git("hash-object", "-w", "--stdin", data="Variante A")
        theirs = self.git("hash-object", "-w", "--stdin", data="Variante B")
        self.git("update-index", "--index-info", data=(
            f"100644 {ours} 2\tausstehend.txt\n100644 {theirs} 3\tausstehend.txt\n"
        ))
        self.assertEqual(len(self.git("ls-files", "--unmerged").splitlines()), 2)
        result = self.check_archive("--index")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
