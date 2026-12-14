import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import ExitStack, contextmanager, redirect_stdout
from pathlib import Path, PurePosixPath
from unittest import mock

from shared.tools.check_catalog import affected, blob_id, check, check_source, criteria


ROOT = Path(__file__).resolve().parents[1]
# Kleinste Quelle für die Bindungsproben. Alle Namen sind Demonstrationsnamen ohne Bezug zu echten Dateien.
COMMIT = "1" * 40
URL = "https://example.invalid/probe"
RECORD = "docs/adr/0001-probe.md"
EARLIER = "docs/adr/archiv/0000-probe.md"
LOCAL = "shared/skills/ersatz/SKILL.md"
STEP = {"commit": COMMIT, "url": URL, "entscheidung": RECORD}
# Jeder Köder nennt den Commit. Ein ungebundenes Lesen würde ihn deshalb als Record annehmen.
NOTE = f"Quelle {URL}\nCommit {COMMIT}\n".encode("utf-8")
ORIGINALS = {
    "LICENSE": b"MIT\n",
    "plugin.json": b'{"skills": ["./skills/alpha"]}',
    "skills/alpha/SKILL.md": b"---\nname: alpha\ndescription: Demo.\ndisable-model-invocation: true\n---\n\n# alpha\n",
    "skills/beta/SKILL.md": b"---\nname: beta\ndescription: Demo.\n---\n\n# beta\n",
}
ESCAPES = ("../aussen/notiz.md", "..\\aussen\\notiz.md", "{outside}/notiz.md", "docs/adr/../../notiz.md",
           "shared/../notiz.md", "notiz.md")


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def link(path, target):
    """Legt path als Symlink auf target an, für Ordner unter Windows ersatzweise als Junction. False, wenn nichts geht."""
    try:
        os.symlink(target, path, target_is_directory=target.is_dir())
        return True
    except (OSError, NotImplementedError):
        if os.name != "nt" or not target.is_dir():
            return False
    try:
        import _winapi
        _winapi.CreateJunction(str(target), str(path))
        return True
    except (ImportError, OSError):
        return False


@contextmanager
def observed_reads(*allowed, forbidden=()):
    """Simulierte Lesebeobachtung für pathlib: Öffnen, Lesen und Auflisten.

    Ein Zugriff außerhalb von allowed oder auf einen Pfad aus forbidden scheitert an Ort und Stelle, statt zu
    lesen. Erlaubte Zugriffe laufen unverändert und stehen danach aufgelöst im Ergebnis.
    """
    seen = set()

    def spy(original):
        def method(self, *args, **kwargs):
            path = Path(os.path.realpath(self))
            if path in forbidden or not any(path.is_relative_to(area) for area in allowed):
                raise AssertionError(f"Unzulässiger Lesezugriff: {self}")
            seen.add(path)
            return original(self, *args, **kwargs)
        return method

    with ExitStack() as stack:
        for name in ("open", "read_text", "read_bytes", "iterdir"):
            stack.enter_context(mock.patch.object(Path, name, spy(getattr(Path, name))))
        yield seen


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # Originale und ihre Decision Records gehören zum geprüften Katalog.
        for area in ("shared", "setups", "upstream", "docs/adr"):
            shutil.copytree(ROOT / area, self.root / area, ignore=shutil.ignore_patterns("__pycache__"))
        self.review = self.root / "setups/szenario-review/setup.toml"
        self.development = self.root / "setups/entwicklung/setup.toml"
        self.mapping = self.root / "upstream/mattpocock-skills/zuordnung.toml"

    def verify(self):
        with redirect_stdout(io.StringIO()):
            return check(self.root)

    def test_catalog_accepts_shared_and_local_roles(self):
        self.verify()

    def test_affected_setups_follow_selection_and_skill_resources(self):
        entry = "shared/skills/lesen/SKILL.md"
        catalog = {"archiv": {entry}, "review": {entry}, "ablage": set()}
        shared = PurePosixPath("shared/skills/lesen/scripts/auftrag.py")
        local = PurePosixPath("setups/archiv/capabilities/bearbeiten.md")
        self.assertEqual(affected(catalog, [shared]), ["archiv", "review"])
        self.assertEqual(affected(catalog, [local]), ["archiv"])
        self.assertEqual(affected(catalog, [PurePosixPath("shared/tools/alter-helfer.py")]), sorted(catalog))

    def test_work_order_contains_only_the_inputs(self):
        case_path = self.root / "shared/scenarios/beleg-fehlt.toml"
        with case_path.open("rb") as stream:
            case = tomllib.load(stream)
        command = [sys.executable, "-X", "utf8", str(self.root / "shared/skills/szenario-pruefung/scripts/auftrag.py"),
                   str(case_path)]
        result = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.stdout.strip(), case["given"].strip() + "\n\n" + case["request"].strip())

    def test_handoffs_require_direct_and_indirect_skills_in_the_manifest(self):
        original = self.review.read_text(encoding="utf-8")
        for caller, target in (("szenario-pruefer/AGENT.md", "szenario-pruefung"),
                               ("laufbewertung/SKILL.md", "belegabgleich")):
            with self.subTest(target=target):
                entry = f'  "shared/skills/{target}/SKILL.md",\n'
                self.review.write_text(original.replace(entry, ""), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, rf"{caller}: .*aktiven Manifest: .*/{target}/SKILL.md"):
                    self.verify()

    def test_shared_skill_cannot_call_even_an_activated_local_skill(self):
        caller = self.root / "shared/skills/belegabgleich/SKILL.md"
        link = "../../../setups/repo-pflege/skills/rollen-entwurf/SKILL.md"
        flow = caller.read_text(encoding="utf-8").replace("## Ablauf\n", f"## Ablauf\n\n1. Nutze [Entwurf]({link}).\n")
        caller.write_text(flow, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Geteilter Baustein verweist auf lokalen Skill"):
            self.verify()

    def test_recursive_calls_fail_but_examples_and_return_notes_are_not_calls(self):
        leaf = self.root / "shared/skills/belegabgleich/SKILL.md"
        original = leaf.read_text(encoding="utf-8")
        link = "[Workflow](../szenario-pruefung/SKILL.md)"
        example = f"\n```markdown\n## Beispiel\n{link}\n```\n\n"
        leaf.write_text(original.replace("## Ablauf\n", "## Ablauf\n" + example) +
                        f"\n## Verwendung\n\n{link}\n", encoding="utf-8")
        self.verify()
        for target in ("../szenario-pruefung/SKILL.md", "SKILL.md"):
            with self.subTest(target=target):
                leaf.write_text(original.replace("## Ablauf\n", f"## Ablauf\n{example}1. Nutze [Skill]({target}).\n"),
                                encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Zyklus in Skill-Übergaben"):
                    self.verify()

    def test_nested_skill_changes_select_all_its_consumers(self):
        dependencies = self.verify()
        leaf = "shared/skills/belegabgleich/SKILL.md"
        # Direkte Verbraucher wählen den Skill im eigenen Manifest.
        for setup in ("architektur", "repo-pflege", "szenario-review"):
            self.assertIn(leaf, dependencies[setup])
        # entwicklung wählt ihn nicht. Es hängt nach ADR 0006 allein über seinen Partner architektur an ihm.
        self.assertNotIn(leaf, dependencies["entwicklung"])
        self.assertIn("setups/architektur/setup.toml", dependencies["entwicklung"])
        resource = PurePosixPath(leaf).parent / "references/format.md"
        self.assertEqual(affected(dependencies, [resource]),
                         ["architektur", "entwicklung", "repo-pflege", "szenario-review"])
        # Nutzt der Partner den Skill nicht, entfällt mit ihm auch das abhängige Setup.
        unused = {**dependencies, "architektur": dependencies["architektur"] - {leaf}}
        self.assertEqual(affected(unused, [resource]), ["repo-pflege", "szenario-review"])
        # Gegenkontrolle an den echten Manifesten: Den Nachbarskill wählen weder architektur noch entwicklung.
        sibling = "shared/skills/laufbewertung/SKILL.md"
        for setup in ("architektur", "entwicklung"):
            self.assertNotIn(sibling, dependencies[setup])
        self.assertEqual(affected(dependencies, [PurePosixPath(sibling).parent / "references/format.md"]),
                         ["repo-pflege", "szenario-review"])
        # Partnerschaft setzt sich fort: abnahme hängt über entwicklung und architektur am Skill.
        # ablage nutzt nur den Nachbarskill und ist Partner von abnahme, nicht dessen Abhängiger.
        chained = {
            "abnahme": {"setups/entwicklung/setup.toml", "setups/ablage/setup.toml"},
            "ablage": {"setups/ablage/agents/ablage/AGENT.md", sibling},
            **dependencies,
        }
        selected = affected(chained, [resource])
        self.assertEqual(selected, ["abnahme", "architektur", "entwicklung", "repo-pflege", "szenario-review"])
        self.assertNotIn("ablage", selected)

    def test_new_decision_outcome_needs_a_route_at_the_call_site(self):
        decision = self.root / "shared/skills/laufbewertung/SKILL.md"
        content = decision.read_text(encoding="utf-8").replace("## Ausgänge\n", "## Ausgänge\n\n- `verschieben` – Eine Frist läuft.\n")
        decision.write_text(content, encoding="utf-8")
        caller = self.root / "shared/skills/szenario-pruefung/SKILL.md"
        flow = caller.read_text(encoding="utf-8")
        caller.write_text(flow.replace("4. ", "4. Vermerke `verschieben`. "), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Aufrufschritt fehlen: verschieben"):
            self.verify()
        caller.write_text(flow.replace("`freigeben`", "`verschieben` mit Frist oder `freigeben`"), encoding="utf-8")
        self.verify()

    def test_misspelled_skill_filename_is_reported_at_the_caller(self):
        caller = self.root / "shared/skills/szenario-pruefung/SKILL.md"
        caller.write_text(caller.read_text(encoding="utf-8").replace("../laufbewertung/SKILL.md", "../laufbewertung/SKIL.md"),
                          encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Verlinkte Katalogdatei fehlt: shared/skills/laufbewertung/SKIL.md"):
            self.verify()

    def test_authored_skill_needs_a_decision_question(self):
        skill = self.root / "setups/repo-pflege/skills/rollen-entwurf/SKILL.md"
        body = skill.read_text(encoding="utf-8").split("## Abschlussfragen\n")[0]
        skill.write_text(body, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "rollen-entwurf/SKILL.md: Abschlussfragen fehlen"):
            self.verify()
        skill.write_text(body + "## Abschlussfragen\n\n- Welche Bausteine wurden gewählt?\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Ja/Nein-Frage"):
            self.verify()

    def test_skill_in_an_existing_external_format_can_still_be_selected(self):
        skill = self.root / "shared/skills/importiert/SKILL.md"
        skill.parent.mkdir()
        skill.write_text("---\nname: importiert\ndescription: Vorhandenes Format lesen.\n---\n\n# Datei lesen\n\n"
                         "Lies die angegebene Datei und gib ihre Spalten zurück.\n", encoding="utf-8")
        original = self.review.read_text(encoding="utf-8")
        self.review.write_text(original.replace("skills = [", 'skills = [\n  "shared/skills/importiert/SKILL.md",'),
                               encoding="utf-8")
        self.verify()

    def test_existing_tool_in_sibling_setup_is_out_of_scope(self):
        sibling = self.root / "setups/repo-pflege/tools"
        sibling.mkdir(exist_ok=True)
        (sibling / "nur-lokal.py").touch()
        with self.review.open("a", encoding="utf-8") as file:
            file.write('\ntools = ["setups/repo-pflege/tools/nur-lokal.py"]\n')
        with self.assertRaisesRegex(ValueError, "Fremder Scope"):
            self.verify()

    def test_missing_file_fails_even_when_listed(self):
        skill = "shared/skills/szenario-pruefung/SKILL.md"
        consumers = [name for name, refs in self.verify().items() if skill in refs]
        (self.root / skill).unlink()
        with self.assertRaisesRegex(ValueError, "Fehlende.*SKILL.md") as error:
            self.verify()
        for setup in consumers:
            self.assertIn(f"setups/{setup}:", str(error.exception))

    def test_shared_case_cannot_bind_a_local_role(self):
        case = self.root / "shared/scenarios/ergebnis-belegt.toml"
        content = case.read_text(encoding="utf-8").replace(
            "shared/agents/szenario-pruefer/AGENT.md", "setups/repo-pflege/agents/repo-pfleger/AGENT.md"
        )
        case.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Geteiltes Szenario verweist auf eine lokale Rolle"):
            self.verify()

    def test_every_role_needs_a_counterexample_in_each_setup(self):
        self.review.write_text(
            self.review.read_text(encoding="utf-8").replace('  "shared/scenarios/beleg-fehlt.toml",', ""),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Gegenprobe fehlt"):
            self.verify()

    def test_new_criterion_needs_an_expectation_in_existing_scenarios(self):
        role = self.root / "shared/agents/szenario-pruefer/AGENT.md"
        content = role.read_text(encoding="utf-8")
        content = content.replace("\n## Abschlussfragen", "| ExtraTest | Das Ergebnis datiert den Lauf. |\n\n## Abschlussfragen")
        role.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Soll muss genau die Kriterien .*ExtraTest"):
            self.verify()

    def test_dangling_role_is_reported(self):
        source = self.root / "shared/agents/szenario-pruefer"
        shutil.copytree(source, source.with_name("zweiter-pruefer"))
        with self.assertRaisesRegex(ValueError, "Rollen ohne geprüftes Setup"):
            self.verify()

    def test_one_decision_question_can_cover_multiple_criteria(self):
        role = self.root / "export-rolle.md"
        role.write_text("## Ablauf\n1. Prüfe den Export.\n\n## Kriterien\n"
                        "| ID | Kriterium |\n| --- | --- |\n"
                        "| E1 | UTF-8 ist belegt. |\n| E2 | Die Reihenfolge ist belegt. |\n\n"
                        "## Abschlussfragen\n\n- Erfüllt der Export alle Anforderungen?\n", encoding="utf-8")
        self.assertEqual(criteria(role), {"E1", "E2"})

    def test_legacy_role_keeps_its_decision_questions(self):
        role = self.root / "fruehere-rolle.md"
        role.write_text("## Ablauf\n1. Prüfe die Datei.\n\n## Kriterien und Abschlussfragen\n"
                        "| ID | Kriterium | Abschlussfrage |\n| --- | --- | --- |\n"
                        "| A | UTF-8 ist belegt. | Ist UTF-8 belegt? |\n", encoding="utf-8")
        self.assertEqual(criteria(role), {"A"})

    def test_checklist_needs_a_decision_question(self):
        role = self.root / "shared/agents/szenario-pruefer/AGENT.md"
        content, _ = role.read_text(encoding="utf-8").split("## Abschlussfragen\n")
        role.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Abschlussfragen fehlen"):
            self.verify()
        for item, message in (("Fertig.", "Fragezeichen"), ("Welche Tests liefen?", "Ja/Nein-Frage")):
            with self.subTest(item=item):
                role.write_text(content + f"## Abschlussfragen\n\n- {item}\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    self.verify()

    def test_edited_missing_or_added_original_fails(self):
        skill = self.root / "upstream/mattpocock-skills/skills/engineering/tdd/SKILL.md"
        original = skill.read_bytes()
        skill.write_bytes(original + b"\nLokale Regel.\n")
        with self.assertRaisesRegex(ValueError, "weicht vom Bestand ab.*geändert: skills/engineering/tdd/SKILL.md"):
            self.verify()
        skill.write_bytes(original)
        note = skill.with_name("eigene-notiz.md")
        note.write_bytes(b"Nicht aus der Quelle.\n")
        with self.assertRaisesRegex(ValueError, "nicht im Bestand: skills/engineering/tdd/eigene-notiz.md"):
            self.verify()
        note.unlink()
        (self.root / "upstream/mattpocock-skills/LICENSE").unlink()
        with self.assertRaisesRegex(ValueError, "fehlt: LICENSE"):
            self.verify()

    def test_selected_original_brings_the_originals_it_calls(self):
        original = self.development.read_text(encoding="utf-8")
        for name, message in (("productivity/grilling", "Aufgerufenes Original fehlt im Manifest: .*grilling/SKILL.md"),
                              ("engineering/wizard", "Original fehlt im aktiven Manifest: .*wizard/SKILL.md")):
            with self.subTest(name=name):
                entry = f'  "upstream/mattpocock-skills/skills/{name}/SKILL.md",\n'
                self.assertIn(entry, original)
                self.development.write_text(original.replace(entry, ""), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    self.verify()

    def test_mapping_follows_plugin_frontmatter_and_manifests(self):
        original = self.mapping.read_text(encoding="utf-8")
        head, mark, tail = original.partition('pfad = "skills/misc/setup-pre-commit"')
        self.assertTrue(mark)
        for old, new, message in (
                ("dokumentiert = false", "dokumentiert = true", "setup-pre-commit: dokumentiert widerspricht"),
                ('aufruf = "modell"', 'aufruf = "nutzer"', "setup-pre-commit: aufruf widerspricht dem Frontmatter"),
                ('einsatz = "auf-auftrag"', 'einsatz = "setup"', "einsatz von skills/misc/setup-pre-commit widerspricht")):
            with self.subTest(new=new):
                self.assertIn(old, tail)
                self.mapping.write_text(head + mark + tail.replace(old, new), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    self.verify()
        self.mapping.write_text(head.rpartition("[[skill]]")[0], encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "ohne Zuordnung: skills/misc/setup-pre-commit"):
            self.verify()

    def test_partner_is_another_setup_and_passes_changes_on(self):
        dependencies = self.verify()
        self.assertIn("setups/architektur/setup.toml", dependencies["entwicklung"])
        change = PurePosixPath("setups/architektur/skills/einordnung/SKILL.md")
        self.assertIn("setups/architektur/setup.toml", dependencies["repo-pflege"])
        self.assertEqual(affected(dependencies, [change]), ["architektur", "entwicklung", "repo-pflege"])
        # Ohne die deklarierte Tageslauf-Partnerschaft bliebe der Pfleger ungetestet.
        old = {**dependencies, "repo-pflege": dependencies["repo-pflege"] - {"setups/architektur/setup.toml"}}
        self.assertEqual(affected(old, [change]), ["architektur", "entwicklung"])
        change = PurePosixPath("upstream/mattpocock-skills/skills/engineering/tdd/SKILL.md")
        self.assertEqual(affected(dependencies, [change]), ["entwicklung"])
        original = self.development.read_text(encoding="utf-8")
        own = original.replace('setup = "setups/architektur/setup.toml"', 'setup = "setups/entwicklung/setup.toml"')
        self.development.write_text(own, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Partner muss ein anderes vorhandenes Setup sein"):
            self.verify()

    def test_linked_upstream_folder_is_refused(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        moved = Path(outside.name) / "upstream"
        shutil.move(str(self.root / "upstream"), str(moved))
        if not link(self.root / "upstream", moved):
            self.skipTest("Hier lassen sich weder Symlinks noch Junctions anlegen")
        with self.assertRaisesRegex(ValueError, "upstream ist ein Link oder eine Junction"):
            self.verify()


class SourceBindingTests(unittest.TestCase):
    """Pfade aus bestand.json, herkunft.toml und zuordnung.toml bleiben in ihrem Bereich.

    Jede Probe baut eine eigene Wegwerfkopie: katalog/ mit einer Quelle, zwei Records und einem lokalen Baustein,
    daneben aussen/ mit Ködern. Gelesen wird nur unter Beobachtung.
    """

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name).resolve()
        self.build()

    def build(self):
        base = Path(tempfile.mkdtemp(dir=self.temp))
        self.root, self.outside = base / "katalog", base / "aussen"
        self.copy = self.root / "upstream/probe"
        for name, data in ORIGINALS.items():
            put(self.copy / name, data)
        self.origin()
        self.mapping()
        self.stock()
        put(self.root / LOCAL, b"# Ersatz\n")
        for note in (self.root / RECORD, self.root / EARLIER, self.root / "notiz.md", self.outside / "notiz.md"):
            put(note, NOTE)

    def origin(self, plugin="plugin.json"):
        put(self.copy / "herkunft.toml", (f"url = '{URL}'\nlizenz = 'MIT'\nlizenzdatei = 'LICENSE'\n"
                                          f"plugin = '{plugin}'\nauswahl = ['LICENSE', 'plugin.json', 'skills']\n"
                                          ).encode("utf-8"))

    def mapping(self, local=LOCAL, extra=""):
        put(self.copy / "zuordnung.toml", (
            "[[skill]]\npfad = 'skills/alpha'\ndokumentiert = true\naufruf = 'nutzer'\ngruppe = 'demo'\n"
            "klasse = 'original'\neinsatz = 'auf-auftrag'\nregel = 'Nur im Test.'\n\n"
            "[[skill]]\npfad = 'skills/beta'\ndokumentiert = false\naufruf = 'modell'\ngruppe = 'demo'\n"
            f"klasse = 'anpassung'\neinsatz = 'ersetzt'\nregel = 'Nur im Test.'\nlokal = '{local}'\n\n{extra}"
        ).encode("utf-8"))

    def stock(self, **changes):
        stock = {"quelle": "probe", **STEP,
                 "verlauf": [{"commit": "0" * 40, "url": URL, "entscheidung": EARLIER}, STEP],
                 "dateien": {name: {"blob": blob_id(data), "modus": "100644"} for name, data in ORIGINALS.items()}}
        put(self.copy / "bestand.json", json.dumps({**stock, **changes}).encode("utf-8"))

    def refused(self, message, *baits):
        """Erwartet den begründeten Fehler. Bis dahin liest der Check nur im Katalog und keinen Köder.

        Köder im Katalog sind die Notiz an der Wurzel, der frühere Record und der lokale Baustein. Keinen davon
        darf die Prüfung je öffnen.
        """
        forbidden = {self.root / "notiz.md", self.root / EARLIER, self.root / LOCAL, *baits}
        with observed_reads(self.root, forbidden=forbidden), self.assertRaisesRegex(ValueError, message):
            check_source(self.root, self.copy)

    def test_bound_source_passes_in_the_catalog_and_as_stage_beside_it(self):
        folders = ["skills/alpha", "skills/beta"]
        with observed_reads(self.root) as seen:
            self.assertEqual(sorted(check_source(self.root, self.copy)), folders)
        # Gegenprobe der Beobachtung: Der gebundene Record wurde gelesen, der frühere nicht.
        self.assertIn(self.root / RECORD, seen)
        self.assertNotIn(self.root / EARLIER, seen)
        # Wie bei herkunft.py liegt der Zielstand als vorab zusammengestellte Kopie außerhalb der Wurzel,
        # Records und Bausteine kommen weiter aus dem Katalog.
        stage = self.outside / "stufe/upstream/probe"
        stage.parent.mkdir(parents=True)
        shutil.move(str(self.copy), str(stage))
        self.copy = stage
        # Ein früherer Schritt ohne Record oder mit einem nicht mehr vorhandenen Record hält die Prüfung nicht auf.
        self.stock(verlauf=[{"commit": "0" * 40}, {"commit": "0" * 40, "entscheidung": "docs/adr/archiv/fort.md"},
                            STEP])
        with observed_reads(self.root, stage) as seen:
            self.assertEqual(sorted(check_source(self.root, stage)), folders)
        self.assertIn(self.root / RECORD, seen)
        self.assertIn(stage / "plugin.json", seen)

    def test_named_paths_are_bound_to_their_area_before_reading(self):
        fields = (("entscheidung", "Entscheidung zum Bestand fehlt", ("docs/adr", LOCAL)),
                  ("verlauf", "Entscheidung im Verlauf ungültig", (LOCAL,)),
                  ("lokal", "Lokaler Baustein fehlt", (RECORD,)))
        for field, message, foreign in fields:
            for template in (*ESCAPES, *foreign):
                with self.subTest(field=field, value=template):
                    self.build()
                    value = template.format(outside=self.outside.as_posix())
                    if field == "entscheidung":
                        self.stock(entscheidung=value)
                    elif field == "verlauf":
                        self.stock(verlauf=[{"commit": "0" * 40, "url": URL, "entscheidung": value}, STEP])
                    else:
                        self.mapping(local=value)
                    self.refused(message)

    def test_plugin_and_mapping_only_reach_recorded_originals(self):
        self.origin(plugin="../../../aussen/plugin.json")
        put(self.outside / "plugin.json", ORIGINALS["plugin.json"])
        files = {name: {"blob": blob_id(data), "modus": "100644"} for name, data in ORIGINALS.items()}
        files["../../../aussen/plugin.json"] = files["plugin.json"]
        self.stock(dateien=files)
        self.refused("weicht vom Bestand ab.*fehlt: ../../../aussen/plugin.json")
        self.build()
        put(self.outside / "skills/gamma/SKILL.md", ORIGINALS["skills/beta/SKILL.md"])
        self.mapping(extra="[[skill]]\npfad = '../../../aussen/skills/gamma'\n")
        self.refused("ohne Original: ../../../aussen/skills/gamma")

    def test_links_are_refused_before_reading_through_them(self):
        # Der verlegte Inhalt bleibt jeweils bytegleich. Allein der Link am Katalogpfad begründet die Ablehnung.
        cases = ((RECORD, "Entscheidung zum Bestand fehlt.*0001-probe.md: Link oder Junction"),
                 ("docs/adr", "Entscheidung zum Bestand fehlt.*docs/adr: Link oder Junction"),
                 ("docs/adr/archiv", "Entscheidung im Verlauf ungültig.*docs/adr/archiv: Link oder Junction"),
                 ("shared/skills/ersatz", "Lokaler Baustein fehlt.*shared/skills/ersatz: Link oder Junction"),
                 ("upstream/probe", "upstream/probe: Die Originalkopie ist kein gewöhnlicher Ordner"),
                 ("upstream/probe/herkunft.toml", "herkunft.toml ist keine gewöhnliche Datei der Kopie.*Link oder"),
                 ("upstream/probe/LICENSE", "Link oder Sonderdatei in der Kopie: LICENSE"),
                 ("upstream/probe/skills/beta", "Link oder Sonderdatei in der Kopie: skills/beta"))
        for name, message in cases:
            with self.subTest(name=name):
                self.build()
                target = self.outside / name.replace("/", "-")
                shutil.move(str(self.root / name), str(target))
                if not link(self.root / name, target):
                    self.skipTest("Hier lassen sich weder Symlinks noch Junctions anlegen")
                self.refused(message)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Benannte Pipes als Dateien gibt es hier nicht")
    def test_special_file_is_neither_record_nor_original(self):
        cases = ((RECORD, "Entscheidung zum Bestand fehlt.*0001-probe.md: Sonderdatei"),
                 ("upstream/probe/skills/alpha/rohr", "Link oder Sonderdatei in der Kopie: skills/alpha/rohr"))
        for name, message in cases:
            with self.subTest(name=name):
                self.build()
                pipe = self.root / name
                pipe.unlink(missing_ok=True)
                try:
                    os.mkfifo(pipe)
                except OSError:
                    self.skipTest("Das Dateisystem legt keine benannte Pipe an")
                # Die Beobachtung lässt die Pipe nie öffnen. Ein Rückfall scheitert, statt zu hängen.
                self.refused(message, pipe)


if __name__ == "__main__":
    unittest.main()
