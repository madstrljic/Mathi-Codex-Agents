"""Erreichbarkeit der Matt-Pocock-Skills ab den Rollen im Setup Entwicklung."""

import re
import unittest
from pathlib import Path, PurePosixPath

from shared.tools.check_catalog import read_toml, section, skill_calls, skill_links


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "upstream/mattpocock-skills"


def reachable(role, documents):
    """Nur nummerierte Schritte ab der Rolle zählen, auch über lokale Folgeskills."""
    pending = [role]
    reached = set()
    while pending:
        source = pending.pop()
        if source in reached:
            continue
        reached.add(source)
        if source in documents:
            prose = re.sub(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$", "", documents[source])
            steps = re.split(r"(?m)^\d+\.[ \t]+", section(prose, "Ablauf"))[1:]
            for step in steps:
                pending.extend(skill_links(ROOT, source, step))
    return reached


class SkillwegeTests(unittest.TestCase):
    def setUp(self):
        manifest = read_toml(ROOT / "setups/entwicklung/setup.toml")
        self.entry = manifest["entry"]
        self.roles = [self.entry, *(item["agent"] for item in manifest["delegates"])]
        self.documents = {
            path: (ROOT / path).read_text(encoding="utf-8-sig")
            for path in [*self.roles, *manifest["skills"]]
        }
        self.active = set(manifest["upstream"])
        self.mapping = read_toml(ROOT / SOURCE / "zuordnung.toml")["skill"]

    def test_originals_and_replacements_have_a_role(self):
        paths = {role: reachable(role, self.documents) for role in self.roles}
        reached = set.union(*paths.values())
        self.assertEqual(self.active, {path for path in reached if path.startswith("upstream/")})
        for item in self.mapping:
            if item["einsatz"] == "ersetzt":
                self.assertIn(item["lokal"], paths[self.entry], item["pfad"])
            elif item["einsatz"] == "auf-auftrag":
                self.assertNotIn(f"{SOURCE}/{item['pfad']}/SKILL.md", reached)

        # Bestehender Diff über PR-Vorbereitung und Lieferbericht eines neuen Tickets.
        pr = f"{SOURCE}/skills/engineering/pr/SKILL.md"
        self.assertIn(pr, paths[self.entry])
        self.assertIn(pr, paths["setups/entwicklung/agents/implementierer/AGENT.md"])

    def test_documented_selection_matches_routes_and_pin(self):
        from docs.entwicklung.skillwege import inventory

        guide = ROOT / "docs/entwicklung/skillwege.md"
        text = guide.read_text(encoding="utf-8")
        parts = re.findall(r"(?s)<!-- Auswahl -->\n(.*?)\n<!-- Ende Auswahl -->", text)
        self.assertEqual(parts, [inventory()], "Tabelle über docs/entwicklung/skillwege.py erneuern")
        manifests = [read_toml(ROOT / f"setups/{name}/setup.toml") for name in ("architektur", "entwicklung")]
        local = {path for setup in manifests for path in setup["skills"]}
        roles = {path for setup in manifests for path in [setup["entry"], *(d["agent"] for d in setup["delegates"])]}
        self.assertIn(f"{len(roles)} Rollen und {len(local | self.active)} Skilltexte", text)
        for title, setup in zip(("Architektur", "Entwicklung"), manifests):
            self.assertIn(f"{title} {1 + len(setup['delegates'])} Rollen und {len(setup['skills'])} lokale Skills", text)
        self.assertIn(f"die {len(self.active)} ausgewählten Originale", text)
        extras = sum(item["einsatz"] == "auf-auftrag" for item in self.mapping)
        self.assertIn(f"Die {extras} Extras", text)
        folders = {PurePosixPath(path).parent.name: ROOT / path for path in self.active}
        interviews = [{name} | skill_calls(folders[name].read_text(encoding="utf-8"), set(folders))
                      for name in ("grill-me", "grill-with-docs")]
        totals = re.findall(r"· (\d+) Originale</summary>", text)
        self.assertEqual(totals, [str(len(group)) for group in interviews])
        self.assertIn(f"{len(set.union(*interviews))} verschiedene Originale", text)
        for path in re.findall(r"\]\(([^)#]+)", text):
            if not path.startswith("https://"):
                self.assertTrue((guide.parent / path).resolve().is_file(), path)

    def test_named_calls_resolve_locally(self):
        # Auch unbekannte Skill-tool-Namen prüfen. Bei Slash-Namen nur Namen der
        # Quelle zählen, denn die Originale nennen auch absolute Pfade wie /tmp.
        names = {PurePosixPath(item["pfad"]).name: item for item in self.mapping}
        self.assertEqual(len(names), len(self.mapping), "Mehrdeutige Skillnamen")
        for path in sorted(self.active):
            folder = (ROOT / path).parent
            body = "\n".join(file.read_text(encoding="utf-8") for file in folder.rglob("*.md"))
            calls = skill_calls(body, set(re.findall(r"[a-z][a-z0-9-]*", body)))
            calls.update(names.keys() & set(re.findall(r"`/([a-z][a-z0-9-]*)`", body)))
            for name in sorted(calls):
                with self.subTest(source=path, target=name):
                    self.assertIn(name, names)
                    self.assertIn(names[name]["einsatz"], ("setup", "ersetzt"))

    def test_extra_needs_a_route_even_after_selection(self):
        # Aktivierung im Speicher nach ADR 0008. Das Extra bleibt bis zum
        # letzten Schritt unerreichbar, obwohl ein lokaler Skill es verlinkt.
        extra = next(item for item in self.mapping if item["einsatz"] == "auf-auftrag")
        target = f"{SOURCE}/{extra['pfad']}/SKILL.md"
        self.active.add(target)
        helper = "setups/entwicklung/skills/probe/SKILL.md"
        self.documents[helper] = f"## Ablauf\n\n1. [Extra](../../../../{target}) ausführen.\n"

        def missing():
            return self.active.difference(*(reachable(role, self.documents) for role in self.roles))

        self.assertEqual(missing(), {target})
        link = "1. [Probe](../../skills/probe/SKILL.md) aufrufen.\n"
        entry = self.documents[self.entry]
        self.documents[self.entry] = entry.replace("## Ablauf\n", "## Ablauf\n" + link, 1)
        self.assertEqual(missing(), set())
