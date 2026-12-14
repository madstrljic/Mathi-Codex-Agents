"""Übt Übernahme und Update mit dem Werkzeug in zwei lokalen Wegwerf-Repositories. Braucht Git, kein Netz."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
START = b"<!-- Agentenkatalog Entwicklung Anfang -->"
END = b"<!-- Agentenkatalog Entwicklung Ende -->"
TRACKER = "docs/agents/issue-tracker.md"
TEMPLATE = "setups/entwicklung/knowledge/projekteinstieg.md"


def git(directory, *args):
    return subprocess.run(
        ["git", "-c", "user.name=Katalogtest", "-c", "user.email=test@localhost", *args],
        cwd=directory, check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout.strip()


def werkzeug(catalog):
    spec = importlib.util.spec_from_file_location("werkzeug", catalog / "shared/tools/uebernahme.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


class RegeldateiTest(unittest.TestCase):
    tool = werkzeug(ROOT)

    def auswahl(self, agents, claude):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()
            for name, text in (("AGENTS.md", agents), ("CLAUDE.md", claude)):
                if text is not None:
                    (project / name).write_bytes(text.encode())
            return self.tool.rule_file(project, self.tool.Plan())

    def test_eindeutige_einstiege(self):
        for line in ("Lies CLAUDE.md.", "Read CLAUDE.md.", "\ufeffRead `./CLAUDE.md` first.\r\n",
                     "Lies zuerst [CLAUDE.md](./CLAUDE.md).", "Follow the instructions in CLAUDE.md."):
            with self.subTest(line=line):
                self.assertEqual(self.auswahl(line, "Projektregeln."), ("CLAUDE.md", None))
        self.assertEqual(self.auswahl("Codex only.", "Claude only."), ("AGENTS.md", "CLAUDE.md"))
        self.assertEqual(self.auswahl("Codex only.", "\ufeff@./AGENTS.md\r\n"), ("AGENTS.md", None))
        self.assertEqual(self.auswahl("Codex only.", "Eigene Regel.\n@AGENTS.md"), ("AGENTS.md", None))
        rules = "- ```md\n  foo\n  ```\n\nLies CLAUDE.md.\n\nWeitere Regeln."
        self.assertEqual(self.auswahl(rules, "Claude only."), ("CLAUDE.md", None))
        managed = START.decode() + "\nRead CLAUDE.md.\n" + END.decode()
        self.assertEqual(self.auswahl(managed, "@AGENTS.md"), ("AGENTS.md", None))
        with self.assertRaisesRegex(self.tool.Konflikt, "Datei fehlt"):
            self.auswahl("Read CLAUDE.md.", None)

    def test_mehrdeutige_verweise_in_beiden_richtungen(self):
        for line in ("Leave CLAUDE.md untouched. These rules apply to Codex only.",
                     "Do not read CLAUDE.md.", "If needed, read CLAUDE.md.", "Siehe CLAUDE.md.",
                     "Lies CLAUDE.md nicht.", "Lies ../CLAUDE.md.", "Read CLAUDE.md.\nIgnore CLAUDE.md.",
                     "> Read CLAUDE.md.", "```md\nRead CLAUDE.md.\n```", "<!--\nLies CLAUDE.md.\n-->",
                     "Do not\nread CLAUDE.md.", "If necessary,\nread CLAUDE.md.", "Read CLAUDE.md\nonly if needed.",
                     "- ```md\n\n  Read CLAUDE.md.\n\n  ```", "<pre>\n\nRead CLAUDE.md.\n\n</pre>"):
            with self.subTest(line=line), self.assertRaisesRegex(self.tool.Konflikt, "AGENTS.md.*CLAUDE.md"):
                self.auswahl(line, "Claude only.")
        for line in ("Leave AGENTS.md untouched.", "~~~\n@AGENTS.md\n~~~", "<!--\n@AGENTS.md\n-->",
                     "<pre>\n@AGENTS.md\n</pre>"):
            with self.subTest(line=line), self.assertRaisesRegex(self.tool.Konflikt, "CLAUDE.md.*AGENTS.md"):
                self.auswahl("Codex only.", line)


class UebernahmeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.catalog = base / "Katalog mit Leerzeichen"
        self.project = base / "Projekt"
        for area in ("shared", "setups", "upstream", "docs/adr"):
            shutil.copytree(ROOT / area, self.catalog / area, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / ".gitignore", self.catalog / ".gitignore")
        git(self.catalog, "init", "-q")
        self.first = self.commit(self.catalog, "Katalogstand eins")
        self.project.mkdir()
        git(self.project, "init", "-q")
        self.rules = self.project / "AGENTS.md"
        self.rules.write_bytes(b"Projektregel f\xc3\xbcr Eingabedaten.\n")
        self.start = self.commit(self.project, "Projektstart")
        self.sub = self.project / ".agentenkatalog"

    def commit(self, directory, message):
        git(directory, "add", "-A")
        git(directory, "commit", "-qm", message)
        return git(directory, "rev-parse", "HEAD")

    def tool(self, command, *args, code=0, catalog=None):
        script = (catalog or self.catalog) / "shared/tools/uebernahme.py"
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(script), command, "--projekt", str(self.project), *args],
            capture_output=True, text=True, encoding="utf-8")
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        return output

    def pruefe_paketlinks(self):
        helper = ROOT / "setups/architektur/skills/wissenspflege/scripts/pruefe_verweise.py"
        result = subprocess.run([sys.executable, "-I", "-B", str(helper), "--repo", str(self.project),
                                 ".agentenkatalog"], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_eingebettet_clone_offline_und_auswahl(self):
        opts = ("--modus", "eingebettet", "--setups", "entwicklung", "architektur")
        before = self.rules.read_bytes()
        self.assertIn("einbetten", self.tool("plan", *opts))
        self.assertFalse(git(self.project, "status", "--porcelain"))
        self.tool("anwenden", *opts)
        self.assertTrue(self.rules.read_bytes().startswith(before))
        self.assertFalse((self.project / ".gitmodules").exists())
        self.assertFalse(git(self.project, "diff", "--cached", "--stat"))
        self.assertIn("Kein Änderungsbedarf", self.tool("plan"))
        self.assertFalse((self.sub / "setups/repo-pflege").exists())
        self.assertFalse(list(self.sub.rglob("scenarios")))
        original = "upstream/mattpocock-skills/skills/engineering/grill-with-docs/"
        for file in ("SKILL.md", "agents/openai.yaml"):
            self.assertEqual((self.sub / original / file).read_bytes(), (ROOT / original / file).read_bytes())
        self.assertTrue((self.sub / "upstream/mattpocock-skills/LICENSE").is_file())
        self.assertFalse((self.sub / "upstream/mattpocock-skills/skills/misc").exists())
        for name in ("entwicklung", "architektur"):
            path = f"setups/{name}/setup.toml"
            data = tomllib.loads((ROOT / path).read_text(encoding="utf-8"))
            del data["scenarios"]
            self.assertEqual(data, tomllib.loads((self.sub / path).read_text(encoding="utf-8")))
            for key in ("tools", "knowledge", "skills", "upstream", "capabilities"):
                for file in data.get(key, []):
                    self.assertTrue((self.sub / file).is_file(), file)
        self.commit(self.project, "Übernahme")
        clone = self.project.parent / "Klon"
        git(self.project, "clone", "-q", "-c", "core.autocrlf=true", "--no-local", ".", str(clone))
        self.project = clone
        self.sub = clone / ".agentenkatalog"
        self.catalog.rename(self.catalog.with_name("getrennt"))
        self.assertIn(self.first[:12], self.tool("pruefen", catalog=self.sub))
        self.pruefe_paketlinks()
        self.assertFalse(git(clone, "status", "--porcelain"))
        self.assertIn("@AGENTS.md", (clone / "CLAUDE.md").read_text())
        (clone / "CLAUDE.md").write_bytes(b"")
        self.assertIn("Projekteinstieg", self.tool("pruefen", catalog=self.sub, code=1))

    def test_eingebettet_update_und_abbau(self):
        rel = "setups/architektur/skills/wissenspflege/references/beispiel.md"
        source = self.catalog / rel
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"Version 1\n")
        old = self.commit(self.catalog, "Referenz")
        self.tool("anwenden", "--modus", "eingebettet", "--setups", "architektur")
        self.assertFalse((self.sub / "upstream").exists())
        self.assertFalse((self.sub / "setups/entwicklung").exists())
        self.assertIn(old[:12], self.tool("pruefen", catalog=self.sub))
        self.commit(self.project, "Stand eins")
        self.pruefe_paketlinks()
        source.unlink()
        second = self.commit(self.catalog, "Referenz entfällt")
        knowledge = self.project / "architektur/notiz.md"
        knowledge.parent.mkdir()
        knowledge.write_bytes(b"Eigene Entscheidung")
        self.rules.write_bytes(b"Eigene Regel\n" + self.rules.read_bytes())
        self.assertIn("entfernen " + rel, self.tool("plan", "--ziel", second))
        self.assertTrue((self.sub / rel).is_file())
        (self.sub / rel).write_bytes(b"Anders")
        self.assertIn(rel, self.tool("aktualisieren", "--ziel", second, code=1))
        self.assertEqual((self.sub / rel).read_bytes(), b"Anders")
        (self.sub / rel).write_bytes(b"Version 1\n")
        self.tool("aktualisieren", "--ziel", second)
        self.assertFalse((self.sub / rel).exists())
        self.assertIn(second[:12], self.tool("pruefen", catalog=self.sub))
        self.assertEqual(knowledge.read_bytes(), b"Eigene Entscheidung")
        self.assertTrue(self.rules.read_bytes().startswith(b"Eigene Regel\n"))
        self.assertIn("Kein Änderungsbedarf", self.tool("plan"))
        self.assertFalse(git(self.project, "diff", "--cached", "--stat"))

    def test_eingebettet_entwicklung_ohne_partner(self):
        result = self.tool("anwenden", "--modus", "eingebettet", "--setups", "entwicklung")
        self.assertIn("Partner-Setup architektur", result)
        self.assertFalse((self.sub / "setups/architektur").exists())
        self.commit(self.project, "Nur Entwicklung")
        self.pruefe_paketlinks()

    def test_eingebettet_sperren(self):
        opts = ("--modus", "eingebettet", "--setups", "architektur")
        ignore = self.project / ".gitignore"
        ignore.write_bytes(b"*.cjs\n")
        self.assertIn("wirkung.cjs ist im Projekt ignoriert", self.tool("anwenden", *opts, code=1))
        self.assertFalse(self.sub.exists())
        ignore.write_bytes(b"*.lokal\n")
        self.tool("anwenden", *opts)
        self.commit(self.project, "Stand eins")
        extra = self.sub / "eigen.lokal"
        extra.write_bytes(b"privat")
        self.assertIn(extra.name, self.tool("pruefen", code=1))
        self.assertIn(extra.name, self.tool("aktualisieren", "--ziel", self.first, code=1))
        self.assertEqual(extra.read_bytes(), b"privat")
        extra.unlink()
        self.assertIn("Moduswechsel", self.tool("plan", "--modus", "submodul", code=1))
        lock = self.sub / "manifest.lock.json"
        lock.write_bytes(lock.read_bytes() + b" ")
        self.assertIn(lock.name, self.tool("pruefen", code=1))
        self.assertIn(lock.name, self.tool("aktualisieren", "--ziel", self.first, code=1))

    def test_eingebettet_gefaelschter_altbestand_und_hardlink(self):
        import hashlib
        self.tool("anwenden", "--modus", "eingebettet", "--setups", "architektur")
        self.commit(self.project, "Stand eins")
        state = self.project / "agentenkatalog.json"
        lock = self.sub / "manifest.lock.json"
        alias = self.project.parent / "extern"
        os.link(state, alias)
        old = alias.read_bytes()
        self.assertIn("mehrfach verlinkt", self.tool("anwenden", "--setups", "entwicklung", "architektur", code=1))
        self.assertEqual(alias.read_bytes(), old)
        alias.unlink()
        info, data = json.loads(old), json.loads(lock.read_bytes())
        foreign = self.sub / "eigen.md"
        foreign.write_bytes(b"privat")
        data["sha256"]["eigen.md"] = hashlib.sha256(foreign.read_bytes()).hexdigest()
        lock.write_bytes(json.dumps(data).encode())
        info["katalog"]["sha256"] = hashlib.sha256(lock.read_bytes()).hexdigest()
        state.write_bytes(json.dumps(info).encode())
        self.commit(self.project, "Manipulierte Zuordnung")
        self.assertIn("Originalstand", self.tool("aktualisieren", "--ziel", self.first, code=1))
        self.assertEqual(foreign.read_bytes(), b"privat")

    def test_eingebettet_spaeter_fehler_nimmt_eigene_dateien_zurueck(self):
        tool = werkzeug(self.catalog)
        with tempfile.TemporaryDirectory() as tmp:
            plan = tool.planen(self.project, ["architektur"], None, set(), set(), Path(tmp), modus="eingebettet")
            self.assertFalse(plan.konflikte)
            (self.project / "agentenkatalog.json").write_bytes(b"Neue Arbeit seit Plan")
            with self.assertRaisesRegex(ValueError, "zurückgenommen"):
                tool.anwenden(self.project, plan)
        self.assertFalse(self.sub.exists())
        self.assertEqual(git(self.project, "status", "--porcelain"), "?? agentenkatalog.json")

    @unittest.skipIf(os.name == "nt", "Symlink-Test unter Linux")
    def test_eingebettet_symlink_haelt_an(self):
        self.tool("anwenden", "--modus", "eingebettet", "--setups", "architektur")
        self.commit(self.project, "Stand eins")
        path = self.sub / "setups/architektur/setup.toml"
        external = self.project.parent / "extern"
        path.rename(external)
        path.symlink_to(external)
        self.assertIn("Symlink", self.tool("pruefen", code=1))
        self.assertIn("Symlink", self.tool("aktualisieren", "--ziel", self.first, code=1))
        self.assertTrue(path.is_symlink())

    def test_first_install_keeps_rules_and_commits_nothing(self):
        original = self.rules.read_bytes()
        output = self.tool("plan", "--setups", "entwicklung", "architektur")
        self.assertIn("Submodul .agentenkatalog", output)
        self.assertFalse(git(self.project, "status", "--porcelain"))
        self.assertFalse(self.sub.exists())

        self.tool("anwenden", "--setups", "entwicklung", "architektur")
        rules = self.rules.read_bytes()
        self.assertTrue(rules.startswith(original))
        for marker in (START, END, b"<!-- Agentenkatalog Architektur Anfang -->"):
            self.assertEqual(rules.count(marker), 1)
        self.assertEqual((self.project / "CLAUDE.md").read_bytes(), b"@AGENTS.md\n")
        source = "upstream/mattpocock-skills/skills/engineering/setup-matt-pocock-skills/issue-tracker-local.md"
        self.assertEqual((self.project / TRACKER).read_bytes(), (ROOT / source).read_bytes())
        state = json.loads((self.project / "agentenkatalog.json").read_text(encoding="utf-8"))
        self.assertEqual(state["setups"], ["entwicklung", "architektur"])
        self.assertEqual(state["regeldatei"], "AGENTS.md")
        self.assertEqual(git(self.sub, "rev-parse", "HEAD"), self.first)
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), self.start)
        self.assertFalse(git(self.project, "remote"))
        self.assertIn("Kein Änderungsbedarf.", self.tool("plan"))

    def test_rule_file_follows_existing_references(self):
        self.rules.write_bytes(b"Lies CLAUDE.md.\n")
        claude = self.project / "CLAUDE.md"
        claude.write_bytes(b"Regeln des Projekts.\r\n")
        self.commit(self.project, "Verweis auf CLAUDE.md")
        output = self.tool("anwenden", "--setups", "entwicklung")
        self.assertIn("Partner-Setup architektur", output)
        self.assertEqual(self.rules.read_bytes(), b"Lies CLAUDE.md.\n")
        content = claude.read_bytes()
        self.assertTrue(content.startswith(b"Regeln des Projekts.\r\n"))
        self.assertEqual(content.count(START), 1)
        self.assertNotIn(b"@AGENTS.md", content)

    def test_cycle_between_rule_files_is_a_conflict(self):
        self.rules.write_bytes(b"Lies CLAUDE.md.\n")
        (self.project / "CLAUDE.md").write_bytes(b"@AGENTS.md\n")
        self.commit(self.project, "Zyklus")
        self.assertIn("verweisen aufeinander", self.tool("anwenden", "--setups", "entwicklung", code=1))
        self.assertFalse(self.sub.exists())
        self.assertFalse(git(self.project, "status", "--porcelain"))

    def test_regeldatei_konflikt_vor_dem_schreiben(self):
        agents = b"Leave CLAUDE.md untouched. These rules apply to Codex only.\n"
        claude = self.project / "CLAUDE.md"
        self.rules.write_bytes(agents)
        claude.write_bytes(b"Claude only.\n")
        self.commit(self.project, "Getrennte Regeln")
        opts = ("--modus", "eingebettet", "--setups", "architektur")
        for action in ("plan", "anwenden"):
            self.assertRegex(self.tool(action, *opts, code=1), "AGENTS.md.*CLAUDE.md")
            self.assertFalse(self.sub.exists())
            self.assertFalse(git(self.project, "status", "--porcelain"))

        self.rules.write_bytes(b"Read CLAUDE.md.\n")
        self.tool("anwenden", *opts)
        self.assertIn(b"<!-- Agentenkatalog Architektur Anfang -->", claude.read_bytes())
        self.assertIn(self.first[:12], self.tool("pruefen", catalog=self.sub))
        self.commit(self.project, "Gemeinsame Regeln")
        self.rules.write_bytes(agents)
        self.assertRegex(self.tool("pruefen", catalog=self.sub, code=1), "AGENTS.md.*CLAUDE.md")
        self.assertRegex(self.tool("aktualisieren", "--ziel", self.first, code=1), "AGENTS.md.*CLAUDE.md")
        self.assertEqual(git(self.project, "status", "--porcelain"), "M AGENTS.md")
        self.assertEqual(self.rules.read_bytes(), agents)

    def test_foreign_tracker_and_ignored_paths_stop_until_decided(self):
        tracker = self.project / TRACKER
        tracker.parent.mkdir(parents=True)
        tracker.write_bytes(b"# Issue tracker: GitHub\n\nIssues liegen bei GitHub.\n")
        (self.project / ".gitignore").write_bytes(b".scratch/\n")
        self.commit(self.project, "Eigener Tracker")
        output = self.tool("anwenden", "--setups", "entwicklung", code=1)
        self.assertIn(f"--behalten {TRACKER}", output)
        self.assertIn(".scratch ist ignoriert", output)
        self.assertFalse(self.sub.exists())
        self.assertFalse(git(self.project, "status", "--porcelain"))

        (self.project / ".gitignore").write_bytes(b".scratch/\nagentenkatalog.json\n")
        output = self.tool("plan", "--setups", "entwicklung", "--behalten", TRACKER, code=1)
        self.assertIn("agentenkatalog.json ist im Projekt ignoriert", output)
        (self.project / ".gitignore").write_bytes(b".scratch/\n")

        output = self.tool("anwenden", "--setups", "entwicklung", "--behalten", TRACKER)
        self.assertIn("keinen lokalen Markdown-Tracker", output)
        self.assertEqual(tracker.read_bytes(), b"# Issue tracker: GitHub\n\nIssues liegen bei GitHub.\n")
        self.assertTrue((self.project / "docs/agents/domain.md").is_file())
        self.assertIn("Kein Änderungsbedarf.", self.tool("plan"))

    def test_deviating_skill_copy_is_a_conflict(self):
        copy = self.project / ".claude/skills/tdd/SKILL.md"
        copy.parent.mkdir(parents=True)
        copy.write_bytes(b"---\nname: tdd\ndescription: Eigene Fassung.\n---\n")
        self.assertIn("--behalten .claude/skills/tdd/SKILL.md", self.tool("plan", "--setups", "entwicklung", code=1))
        shutil.copy(ROOT / "upstream/mattpocock-skills/skills/engineering/tdd/SKILL.md", copy)
        self.assertIn("gleichnamige Skillkopie", self.tool("plan", "--setups", "entwicklung"))

    def test_update_replaces_block_and_keeps_local_changes(self):
        self.tool("anwenden", "--setups", "entwicklung")
        self.commit(self.project, "Katalog einbinden")
        labels = self.project / "docs/agents/triage-labels.md"
        labels.write_bytes(labels.read_bytes() + b"\nEigene Zeile des Projekts.\n")
        self.rules.write_bytes(self.rules.read_bytes() + b"\nEigene Regel am Ende.\n")
        before, _, rest = self.rules.read_bytes().partition(START)
        after = rest.partition(END)[2]
        head = self.commit(self.project, "Eigene Regeln")

        def release(line, message):
            template = self.catalog / TEMPLATE
            text = template.read_text(encoding="utf-8")
            template.write_text(text.replace(END.decode(), f"{line}\n{END.decode()}"), encoding="utf-8")
            return self.commit(self.catalog, message)

        second = release("Neue Katalogregel zwei.", "Katalogstand zwei")
        tool = self.sub
        self.tool("aktualisieren", "--ziel", second, catalog=tool)
        rules = self.rules.read_bytes()
        self.assertIn("Neue Katalogregel zwei.".encode(), rules)
        self.assertEqual(rules.partition(START)[0], before)
        self.assertEqual(rules.partition(END)[2], after)
        self.assertTrue(labels.read_bytes().endswith(b"\nEigene Zeile des Projekts.\n"))
        self.assertEqual(git(self.sub, "rev-parse", "HEAD"), second)
        self.assertEqual(git(self.project, "rev-parse", "HEAD"), head)

        # Projekt und Vorlage ändern denselben Block: anhalten, alten Stand wiederherstellen, dann entscheiden.
        self.commit(self.project, "Update zwei")
        local = self.rules.read_bytes().replace(b"Neue Katalogregel zwei.", b"Vom Projekt angepasste Regel.")
        self.rules.write_bytes(local)
        third = release("Neue Katalogregel drei.", "Katalogstand drei")
        output = self.tool("aktualisieren", "--ziel", third, code=1, catalog=tool)
        self.assertIn("--behalten block:entwicklung", output)
        self.assertEqual(git(self.sub, "rev-parse", "HEAD"), second)
        self.assertEqual(self.rules.read_bytes(), local)
        self.tool("aktualisieren", "--ziel", third, "--behalten", "block:entwicklung", catalog=tool)
        self.assertEqual(self.rules.read_bytes(), local)
        self.assertEqual(git(self.sub, "rev-parse", "HEAD"), third)

        # Lokale Bearbeitung im Submodul hält das Update an.
        (self.sub / "README.md").write_text("Lokaler Entwurf\n", encoding="utf-8")
        output = self.tool("aktualisieren", "--ziel", second, code=1, catalog=tool)
        self.assertIn("lokale Bearbeitungen", output)
        self.assertEqual(git(self.sub, "rev-parse", "HEAD"), third)


if __name__ == "__main__":
    unittest.main()
