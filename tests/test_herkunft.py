"""Übt Vergleich und Übernahme gepinnter Originale mit lokalen Wegwerf-Repositories. Braucht Git, kein Netz."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
URL = "https://example.invalid/probe"
SKILL = "---\nname: {name}\ndescription: Testskill.\n{extra}---\n\n# {name}\n"
ENTRY = ('[[skill]]\npfad = "skills/{name}"\ndokumentiert = {documented}\naufruf = "{call}"\n'
         'gruppe = "test"\nklasse = "original"\neinsatz = "auf-auftrag"\nregel = "Nur im Test."\n\n')
CRASH = "Traceback (most recent call last)"


def git(directory, *args):
    return subprocess.run(
        ["git", "-c", "user.name=Katalogtest", "-c", "user.email=test@localhost", "-c", "core.autocrlf=false", *args],
        cwd=directory, check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout.strip()


class HerkunftTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.catalog = base / "katalog"
        self.source = base / "quelle"
        shutil.copytree(ROOT / "shared/tools", self.catalog / "shared/tools",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (self.catalog / "docs/adr").mkdir(parents=True)
        self.copy = self.catalog / "upstream/probe"
        self.copy.mkdir(parents=True)
        (self.copy / "herkunft.toml").write_text(
            f'url = "{URL}"\nlizenz = "MIT"\nlizenzdatei = "LICENSE"\nplugin = "plugin.json"\n'
            'auswahl = ["LICENSE", "plugin.json", "skills"]\n', encoding="utf-8")
        self.mapping = self.copy / "zuordnung.toml"
        self.mapping.write_text(ENTRY.format(name="alpha", documented="true", call="nutzer")
                                + ENTRY.format(name="beta", documented="false", call="modell"), encoding="utf-8")
        self.source.mkdir()
        git(self.source, "init", "-q")
        self.write("LICENSE", "MIT\n")
        self.write("README.md", "Nicht gewählt.\n")
        self.write("plugin.json", json.dumps({"skills": ["./skills/alpha"]}))
        self.write("skills/alpha/SKILL.md", SKILL.format(name="alpha", extra="disable-model-invocation: true\n"))
        self.write("skills/beta/SKILL.md", SKILL.format(name="beta", extra=""))
        self.write("skills/beta/notiz.md", "alt\n")
        self.first = self.commit("eins")

    def write(self, name, text):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def commit(self, message):
        git(self.source, "add", "-A")
        git(self.source, "commit", "-qm", message)
        return git(self.source, "rev-parse", "HEAD")

    def record(self, name, commit):
        (self.catalog / "docs/adr" / name).write_text(f"Quelle {URL}\nCommit {commit}\n", encoding="utf-8")
        return f"docs/adr/{name}"

    def records(self):
        return {path.name: path.read_bytes() for path in sorted((self.catalog / "docs/adr").iterdir())}

    def run_tool(self, *args):
        result = subprocess.run([sys.executable, "-X", "utf8", str(self.catalog / "shared/tools/herkunft.py"), *args],
                                capture_output=True, text=True, encoding="utf-8")
        return result.returncode, result.stdout + result.stderr

    def tool(self, *args, ok=True):
        code, output = self.run_tool(*args)
        self.assertEqual(code == 0, ok, output)
        return output

    def order(self, commit, decision, *extra):
        return ("uebernehmen", "probe", "--quelle", str(self.source), "--commit", commit,
                "--entscheidung", decision, *extra)

    def adopt(self, commit, decision, *extra, ok=True):
        return self.tool(*self.order(commit, decision, *extra), ok=ok)

    def compare(self, commit):
        return self.tool("vergleichen", "probe", "--quelle", str(self.source), "--commit", commit)

    def snapshot(self):
        """Jede Datei der Kopie mit Inhalt und jeder Ordner, damit auch leere Ordner und Reste auffallen."""
        return {path.relative_to(self.copy).as_posix(): path.read_bytes() if path.is_file() else None
                for path in sorted(self.copy.rglob("*"))}

    def refused(self, *args):
        """Erwartet eine gemeldete Ablehnung ohne Absturz, nach der die Kopie Byte für Byte unverändert ist."""
        before = self.snapshot()
        code, output = self.run_tool(*args)
        self.assertNotEqual(code, 0, output)
        self.assertNotIn(CRASH, output)
        after = self.snapshot()
        self.assertEqual(sorted(after), sorted(before), output)
        for name, data in before.items():
            self.assertEqual(after[name], data, f"{name} wurde trotz Ablehnung verändert\n{output}")
        return output

    def stock(self):
        return json.loads((self.copy / "bestand.json").read_text(encoding="utf-8"))

    def test_first_adoption_into_clean_copy_records_blobs_of_the_selection_only(self):
        # Sauberer Erstimport: Die Kopie enthält nur Herkunft und Zuordnung, noch kein einziges Original.
        self.tool("pruefen", ok=False)
        decision = self.record("0001-probe.md", self.first)
        self.adopt(self.first, decision)
        self.assertFalse((self.copy / "README.md").exists(), "Nicht gewählte Originale werden nicht geholt")
        stock = self.stock()
        self.assertEqual(stock["commit"], self.first)
        self.assertEqual(stock["entscheidung"], decision)
        self.assertEqual([entry["commit"] for entry in stock["verlauf"]], [self.first])
        self.assertEqual(sorted(stock["dateien"]), ["LICENSE", "plugin.json", "skills/alpha/SKILL.md",
                                                    "skills/beta/SKILL.md", "skills/beta/notiz.md"])
        for name, entry in stock["dateien"].items():
            self.assertEqual(entry["blob"], git(self.source, "rev-parse", f"{self.first}:{name}"), name)
            self.assertEqual((self.copy / name).read_bytes(), (self.source / name).read_bytes(), name)
        self.assertIn("2 Skillordner", self.tool("pruefen"))

    def kept_by_first_adoption(self, name, data):
        """U14: Eine nie verwaltete Datei außerhalb der Auswahl hält den Erstbestand an, ohne und mit Schalter.

        Verlangt sind genau Exitcode 1, kein Bestand und eine Kopie, die mit allen Dateien und Ordnern unverändert ist.
        Liegenlassen mit Erfolg und Bestand ist kein zulässiges Ergebnis.
        """
        (self.copy / name).write_bytes(data)
        # Zur Auswahl gehörend und bytegleich zum Original: wie bei einer früheren Handkopie.
        shutil.copy(self.source / "LICENSE", self.copy / "LICENSE")
        decision = self.record("0001-probe.md", self.first)
        plain = self.order(self.first, decision)
        discarding = self.order(self.first, decision, "--abweichungen-verwerfen")
        before = self.snapshot()
        for order in (plain, discarding):
            with self.subTest(schalter=order is discarding):
                code, output = self.run_tool(*order)
                self.assertNotIn(CRASH, output)
                self.assertEqual(code, 1, output)
                self.assertIn(name, output, "Die Ablehnung muss die fremde Datei nennen")
                self.assertFalse((self.copy / "bestand.json").exists(), output)
                self.assertEqual(self.snapshot(), before, output)

    def test_first_adoption_keeps_unselected_original_of_an_earlier_hand_copy(self):
        # Bytegleich zu einem Original des Commits, aber nicht gewählt und nie verwaltet.
        self.kept_by_first_adoption("README.md", (self.source / "README.md").read_bytes())

    def test_first_adoption_keeps_own_file_outside_the_selection(self):
        # Kommt in der Quelle gar nicht vor.
        self.kept_by_first_adoption("NOTIZEN.md", b"eigene Notizen\n")

    def test_decision_must_exist_under_adr_and_name_commit_and_source(self):
        outside = self.catalog / "notiz.md"
        outside.write_text(f"{URL} {self.first}\n", encoding="utf-8")
        self.assertIn("docs/adr", self.adopt(self.first, "notiz.md", ok=False))
        decision = self.record("0001-probe.md", "0" * 40)
        self.assertIn("muss den Commit", self.adopt(self.first, decision, ok=False))
        self.assertFalse((self.copy / "bestand.json").exists())

    def test_local_deviation_stops_until_discarded(self):
        self.adopt(self.first, self.record("0001-probe.md", self.first))
        old_stock = self.stock()
        edited = self.copy / "skills/beta/notiz.md"
        edited.write_bytes(b"lokal bearbeitet\n")
        foreign = self.copy / "skills/beta/eigen.md"
        foreign.write_bytes(b"fremd\n")
        self.assertIn("geändert: skills/beta/notiz.md", self.tool("pruefen", ok=False))
        self.write("skills/beta/notiz.md", "neu\n")
        second = self.commit("zwei")
        decision = self.record("0002-probe.md", second)
        plain = self.order(second, decision)
        discarding = self.order(second, decision, "--abweichungen-verwerfen")

        # Solange die nie verwaltete Datei in der Kopie liegt, wird der Pinwechsel abgelehnt, ohne und mit Schalter.
        # Der Schalter gilt nur verwalteten Abweichungen. Auch diese bleiben stehen, solange abgelehnt wird.
        for order in (plain, discarding):
            with self.subTest(schalter=order is discarding):
                self.assertIn("skills/beta/eigen.md", self.refused(*order))
                self.assertEqual(foreign.read_bytes(), b"fremd\n")
                self.assertEqual(edited.read_bytes(), b"lokal bearbeitet\n")
                self.assertEqual(self.stock(), old_stock)
        self.assertEqual(self.stock()["commit"], self.first)

        # Der Nutzer zieht seine Datei gezielt an einen Ort außerhalb des Katalogs um.
        safe = self.catalog.parent / "gesichert" / "eigen.md"
        safe.parent.mkdir()
        shutil.move(str(foreign), str(safe))
        self.assertFalse(foreign.exists())
        self.assertEqual(safe.read_bytes(), b"fremd\n")

        # Übrig ist die verwaltete Abweichung. Ohne Schalter hält sie den Pinwechsel weiterhin auf.
        self.assertIn("Lokale Abweichungen", self.refused(*plain))
        self.assertEqual(edited.read_bytes(), b"lokal bearbeitet\n")
        self.assertEqual(self.stock(), old_stock)

        # Derselbe Auftrag mit ausdrücklichem Schalter verwirft sie und übernimmt den neuen Pin.
        self.tool(*discarding)
        self.assertEqual(edited.read_bytes(), b"neu\n")
        self.assertFalse(foreign.exists(), "Die umgezogene Datei darf in der Kopie nicht wieder auftauchen")
        self.assertEqual(sorted(path.name for path in (self.copy / "skills/beta").iterdir()), ["SKILL.md", "notiz.md"])
        stock = self.stock()
        self.assertEqual(stock["commit"], second)
        self.assertEqual([entry["commit"] for entry in stock["verlauf"]], [self.first, second])
        self.assertEqual(safe.read_bytes(), b"fremd\n", "Die gesicherte Datei liegt außerhalb jeder Wirkung")
        self.tool("pruefen")

    def test_split_of_original_stops_without_mapping_both_successors(self):
        self.adopt(self.first, self.record("0001-probe.md", self.first))
        before = self.snapshot()
        (self.source / "skills/alpha/SKILL.md").unlink()
        for name in ("analyse", "entscheidung"):
            self.write(f"skills/{name}/SKILL.md", SKILL.format(name=name, extra=""))
        self.write("plugin.json", json.dumps({"skills": ["./skills/analyse", "./skills/entscheidung"]}))
        second = self.commit("teile alpha")
        report = self.compare(second)
        for path in ("skills/alpha/SKILL.md", "skills/analyse/SKILL.md", "skills/entscheidung/SKILL.md"):
            self.assertIn(path, report)
        decision = self.record("0002-teilung.md", second)
        self.refused(*self.order(second, decision))
        self.assertEqual(self.snapshot(), before)
        self.mapping.write_text(ENTRY.format(name="beta", documented="false", call="modell")
                                + ENTRY.format(name="analyse", documented="true", call="modell"), encoding="utf-8")
        self.assertIn("entscheidung", self.refused(*self.order(second, decision)))
        self.assertEqual(self.stock()["commit"], self.first)
        self.mapping.write_text(self.mapping.read_text(encoding="utf-8")
                                + ENTRY.format(name="entscheidung", documented="true", call="modell"), encoding="utf-8")
        self.adopt(second, decision)
        self.assertEqual(self.stock()["commit"], second)
        self.tool("pruefen")

    def test_pin_change_waits_for_mapping_then_handles_new_changed_and_removed_originals(self):
        first_decision = self.record("0001-probe.md", self.first)
        self.adopt(self.first, first_decision)
        old_stock = self.stock()
        old_alpha = (self.copy / "skills/alpha/SKILL.md").read_bytes()
        self.write("skills/alpha/SKILL.md", SKILL.format(name="alpha", extra=""))
        self.write("skills/gamma/SKILL.md", SKILL.format(name="gamma", extra=""))
        (self.source / "skills/beta/notiz.md").unlink()
        second = self.commit("zwei")
        report = self.compare(second)
        for line in ("neu: 1", "skills/gamma/SKILL.md", "geändert: 1", "entfernt: 1", "skills/beta/notiz.md",
                     "ohne Zuordnung: skills/gamma", "aufruf wechselt: skills/alpha"):
            self.assertIn(line, report)
        self.assertEqual(self.stock()["commit"], self.first)
        self.assertTrue((self.copy / "skills/beta/notiz.md").exists())

        # Der Record nennt Commit und Quelle. Allein die Zuordnung kennt den neuen Pin noch nicht.
        decision = self.record("0002-probe.md", second)
        records = self.records()
        order = self.order(second, decision)
        output = self.refused(*order)
        self.assertIn("skills/gamma", output)
        stock = self.stock()
        self.assertEqual(stock["commit"], self.first, "Der ursprüngliche Pin muss bestehen bleiben")
        self.assertEqual(stock["entscheidung"], first_decision)
        self.assertEqual([entry["commit"] for entry in stock["verlauf"]], [self.first],
                         "Ein abgelehnter Pinwechsel darf keinen Verlaufseintrag hinterlassen")
        self.assertEqual(stock, old_stock)
        self.assertEqual((self.copy / "skills/alpha/SKILL.md").read_bytes(), old_alpha)
        self.assertEqual((self.copy / "skills/beta/notiz.md").read_bytes(), b"alt\n")
        self.assertFalse((self.copy / "skills/gamma").exists(), "Vom neuen Skill darf nichts angelegt sein")
        self.assertIn("2 Skillordner", self.tool("pruefen"))

        # Auch mit nachgezogenem aufruf für skills/alpha hält der neue Skill ohne Zuordnung den Pinwechsel auf.
        entries = (ENTRY.format(name="alpha", documented="true", call="modell")
                   + ENTRY.format(name="beta", documented="false", call="modell"))
        self.mapping.write_text(entries, encoding="utf-8")
        self.assertIn("skills/gamma", self.refused(*order))
        self.assertEqual(self.stock(), old_stock)

        # Erst jetzt liegt im Arbeitsbaum die Zuordnung, die zum neuen Pin passt.
        self.mapping.write_text(entries + ENTRY.format(name="gamma", documented="false", call="modell"),
                                encoding="utf-8")
        # Der Record des alten Pins trägt den neuen weiterhin nicht.
        self.assertIn("muss den Commit", self.refused(*self.order(second, first_decision)))
        self.assertEqual(self.stock(), old_stock)

        # Derselbe Auftrag mit demselben Record gelingt, ohne dass sonst etwas nachgereicht wird.
        self.tool(*order)
        stock = self.stock()
        self.assertEqual(stock["commit"], second)
        self.assertEqual(stock["entscheidung"], decision)
        self.assertEqual([entry["commit"] for entry in stock["verlauf"]], [self.first, second],
                         "Die abgelehnten Versuche dürfen im Verlauf nicht auftauchen")
        self.assertEqual(stock["verlauf"][0], old_stock["verlauf"][0], "Der alte Verlaufseintrag bleibt erhalten")
        self.assertEqual([entry["entscheidung"] for entry in stock["verlauf"]], [first_decision, decision])
        self.assertEqual(self.records(), records, "Records werden gelesen, nicht geschrieben")
        self.assertEqual(sorted(stock["dateien"]), ["LICENSE", "plugin.json", "skills/alpha/SKILL.md",
                                                    "skills/beta/SKILL.md", "skills/gamma/SKILL.md"])
        for name, entry in stock["dateien"].items():
            self.assertEqual(entry["blob"], git(self.source, "rev-parse", f"{second}:{name}"), name)
            self.assertEqual((self.copy / name).read_bytes(), (self.source / name).read_bytes(), name)
        self.assertNotEqual((self.copy / "skills/alpha/SKILL.md").read_bytes(), old_alpha)
        self.assertFalse((self.copy / "skills/beta/notiz.md").exists())
        self.assertEqual(sorted(path.name for path in (self.copy / "skills/beta").iterdir()), ["SKILL.md"])
        self.assertEqual(sorted(path.name for path in (self.copy / "skills").iterdir()), ["alpha", "beta", "gamma"])

        # Am neuen Pin bleibt nichts offen: weder Dateien noch Zuordnung noch der aufruf von skills/alpha.
        lines = self.compare(second).splitlines()
        for line in ("neu: 0", "geändert: 0", "entfernt: 0", "lokal geändert: 0", "lokal fremd: 0",
                     "lokal fehlend: 0"):
            self.assertIn(line, lines)
        for line in lines:
            self.assertNotIn("ohne Zuordnung", line)
            self.assertNotIn("aufruf wechselt", line)
        self.assertIn("3 Skillordner", self.tool("pruefen"))

    def daily_base(self):
        self.adopt(self.first, self.record("0001-tag.md", self.first))
        git(self.catalog, "init", "-q", "--initial-branch=pflege")
        git(self.catalog, "add", "-A")
        git(self.catalog, "commit", "-qm", "Ausgang")
        return git(self.catalog, "rev-parse", "HEAD")

    def daily(self, commit, code, *extra):
        before = self.snapshot()
        result = subprocess.run(
            [sys.executable, "-IB", "-X", "utf8", str(self.catalog / "shared/tools/quellencheck.py"),
             "probe", "--quelle", str(self.source), "--commit", commit, *extra],
            capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(before, self.snapshot())
        status = json.loads(result.stdout)
        self.assertEqual(status["status"], {0: "unveraendert", 10: "pruefen", 20: "entscheidung", 30: "fehler"}[code])
        return status

    def test_tageslauf_bindet_branch_basis_und_lokalen_bestand(self):
        base = self.daily_base()
        self.assertEqual(self.daily(self.first, 0, "--basis", base, "--zweig", "pflege")["neu"], self.first)
        self.daily(self.first, 30, "--zweig", "falsch")
        self.daily(self.first, 30, "--basis", "0" * 40)
        self.daily("HEAD", 30)
        self.daily("f" * 40, 30)
        (self.copy / "LICENSE").write_text("abweichend")
        self.daily(self.first, 30)
        git(self.catalog, "add", "-A")
        git(self.catalog, "commit", "-qm", "Abweichung")
        self.daily(self.first, 30)

    def test_tageslauf_prueft_unabhaengige_url_vor_dem_abruf(self):
        self.daily_base()
        self.daily(self.first, 0, "--erwartete-url", URL)
        origin = self.copy / "herkunft.toml"
        other = "https://github.com/example/andere-quelle"
        origin.write_text(origin.read_text(encoding="utf-8").replace(URL, other), encoding="utf-8")
        self.assertIn("Quellenbindung", self.daily(self.first, 30, "--erwartete-url", URL)["grund"])
        for file in (self.copy / "bestand.json", self.catalog / "docs/adr/0001-tag.md"):
            file.write_text(file.read_text(encoding="utf-8").replace(URL, other), encoding="utf-8")
        git(self.catalog, "add", "-A")
        git(self.catalog, "commit", "-qm", "beide internen URLs geändert")
        self.daily(self.first, 0)  # Rein lokaler Vergleich hat keinen externen Vertrauensanker.
        result = self.daily(self.first, 30, "--erwartete-url", URL)
        self.assertEqual(result["grund"], "Quelle weicht vom autorisierten Auftrag ab")

    def test_tageslauf_auch_begleitdokumente_und_freitext_bleiben_pruefpflichtig(self):
        self.daily_base()
        self.write("docs/alpha.md", "Rückweg\n")
        doc = self.commit("nur Doku")
        report = self.daily(doc, 10)
        self.assertEqual(report["auswahl"], [])
        self.assertEqual(report["weitere_pfade"], ["docs/alpha.md"])
        self.write("skills/beta/SKILL.md", SKILL.format(name="beta", extra="") + "Publish directly.\n")
        report = self.daily(self.commit("Prosa"), 10)
        self.assertEqual(report["betroffen"], {"skills/beta": "auf-auftrag"})
        self.assertEqual(report["auswahl"], ["skills/beta/SKILL.md"])
        self.assertEqual(report["gruende"], [])

    def test_tageslauf_haelt_bei_vertragsbruch_und_neuem_folgeaufruf(self):
        self.daily_base()
        self.write("LICENSE", "geändert")
        self.write("plugin.json", json.dumps({"skills": []}))
        self.write("skills/alpha/SKILL.md", SKILL.format(name="alpha", extra="") +
                   'Call the Skill tool for "unknown".\n')
        (self.source / "skills/beta/notiz.md").unlink()
        self.write("skills/neu/beta/SKILL.md", SKILL.format(name="beta", extra=""))
        report = self.daily(self.commit("Vertrag"), 20)
        for word in ("Lizenz", "Pluginvertrag", "entfällt", "Aufrufrecht", "Folgeaufruf", "Mehrdeutige"):
            self.assertTrue(any(word in reason for reason in report["gruende"]), word)

    def test_tageslauf_sieht_reinen_moduswechsel_und_verzweigte_historie(self):
        self.daily_base()
        git(self.source, "update-index", "--chmod=+x", "skills/beta/notiz.md")
        git(self.source, "commit", "-qm", "Modus")
        mode = git(self.source, "rev-parse", "HEAD")
        report = self.daily(mode, 20)
        self.assertIn("Dateimodus geändert: skills/beta/notiz.md", report["gruende"])
        self.assertIn("geändert: 1", self.compare(mode))
        git(self.source, "checkout", "--orphan", "andere-linie")
        self.write("README.md", "andere Historie")
        foreign = self.commit("eigene Wurzel")
        self.assertIn("Kein belegter Nachfolger des bisherigen Commits", self.daily(foreign, 20)["gruende"])


if __name__ == "__main__":
    unittest.main()
