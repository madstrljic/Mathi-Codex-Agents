"""Übt das lesende Ticketwerkzeug des Setups entwicklung an Wegwerfordnern und an den Tickets dieses Katalogs.

Die Abschlussbelege der Wegwerftickets sind synthetisch. Ihre Originale liegen als Dateien im selben Wegwerfprojekt.
So lässt sich der Abgleich nachvollziehen, den das Werkzeug dem Agenten überlässt.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from setups.entwicklung.tools import tickets


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "setups/entwicklung/tools/tickets.py"
# Erfundene Commit-Hashes: Basis, Lieferstand und ein Stand, der zu keinem Beleg gehört.
BASIS, ZIEL, FREMD = "c640c0b", "4f1c2aa", "9c0ffee"
# Standards und Spec urteilt code-review, Architektur der Architekt mit Mandat für den Bereich.
VOTEN = (("Standards", "bestanden", "code-review"), ("Spec", "bestanden", "code-review"),
         ("Architektur", "bestaetigt", "Bereichsarchitekt Export"))
OHNE_BELEG = "resolved ohne Abschlussbeleg"


def rows(stdout):
    return [line.split("\t")[0] for line in stdout.splitlines()]


class TicketTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.feature = self.project / "export"
        (self.feature / "issues").mkdir(parents=True)

    def ticket(self, name, status, blocked="None (can start immediately)", done=False, extra=""):
        box = "x" if done else " "
        text = (f"# {name[:2]}: Ticket {name}\n\n**What to build:** Etwas Sichtbares.\n\n"
                f"**Blocked by:** {blocked}\n\n" + (f"**Status:** {status}\n\n" if status else "")
                + f"- [{box}] Kriterium eins\n- [{box}] Kriterium zwei\n{extra}")
        (self.feature / "issues" / f"{name}.md").write_text(text, encoding="utf-8")

    def votum(self, number, achse, urteil, aussteller, stand=ZIEL, original=None):
        """Legt das Original eines Votums im Wegwerfprojekt ab und liefert die Zeile, die das Ticket abschreibt."""
        quelle = f"originale/{number}-{achse.lower()}.md"
        path = self.project / quelle
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"# Votum {achse} zu Ticket {number}\n\nAussteller: {aussteller}\n"
                        f"Urteil: {original or urteil}\nStand: {stand}\n", encoding="utf-8")
        return f"{urteil} | Aussteller {aussteller} | Quelle {quelle} | Stand {stand}"

    def beleg(self, number, changes=None, before=""):
        """Liefert `## Comments` mit einem Abschlussbeleg. `changes` ersetzt Zeilen, der Wert None lässt eine weg."""
        changes = changes or {}
        lines = {"Stand": f"{BASIS}..{ZIEL}",
                 "Kriterium 1": f"bestanden | Probe `python -m unittest tests.test_export` am Stand {ZIEL}: OK",
                 "Kriterium 2": f"bestanden | Probe `python export.py --probe` am Stand {ZIEL}: Exitcode 0"}
        for achse, urteil, aussteller in VOTEN:
            if f"Votum {achse}" not in changes:
                lines[f"Votum {achse}"] = self.votum(number, achse, urteil, aussteller)
        lines.update(changes)
        return (f"\n## Comments\n\n{before}### Abschlussbeleg 10.12.2026\n\n"
                + "".join(f"- {key}: {value}\n" for key, value in lines.items() if value is not None))

    def run_tool(self, command, directory=None):
        result = subprocess.run([sys.executable, "-IB", "-X", "utf8", str(TOOL), command, str(directory or self.feature)],
                                capture_output=True, text=True, encoding="utf-8")
        return result.returncode, result.stdout, result.stderr

    def contradictions(self, stderr):
        """Spielt den Abgleich des Agenten: öffnet jede genannte Quelle und vergleicht Aussteller, Urteil und Stand."""
        found = []
        for cells in (line.split("\t") for line in stderr.splitlines()):
            if cells[0] != "abgleichen" or not cells[3].startswith("Votum") or cells[4].startswith("entf"):
                continue
            original = (self.project / cells[6]).read_text(encoding="utf-8").splitlines()
            found += [f"{cells[3]}: {expected}" for expected in
                      (f"Aussteller: {cells[5]}", f"Urteil: {cells[4]}", f"Stand: {cells[7]}")
                      if expected not in original]
        return found

    def assert_no_release(self, finding):
        """Weder `frontier` noch `pruefen` nennt ein freies Ticket, der Befund steht auf der Fehlerausgabe."""
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 1, stderr)
        self.assertEqual(stdout, "")
        self.assertIn(finding, stderr)
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual(code, 1, stderr)
        self.assertNotIn("\tfrei\t", stdout)
        self.assertIn(finding, stderr)

    def test_frontier_routes_open_interview_to_user(self):
        question = self.feature / "issues/01-umfang.md"
        question.write_text("# Geltung\nType: grilling\n\n## Question\nAuch Partner?\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["01"]))
        self.assertIn("01\tgrilling", stderr)
        self.assertIn("Nutzer", stderr)
        self.assertIn("kein Bau", stderr)
        self.assertNotIn("Auch Partner?", stderr)
        question.write_text("# Geltung\nType: grilling\nStatus: resolved\n\n## Answer\nNein\n", encoding="utf-8")
        code, _, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0)
        self.assertNotIn("01\tgrilling", stderr)

    def test_grilling_cannot_conceal_a_build_and_contexts_require_a_header(self):
        path = self.feature / "issues/01-umfang.md"
        for extra in ("What to build: Ergebnis\n", "## Kriterien\n- [ ] Probe\n"):
            path.write_text("# Ziel\nType: grilling\n" + extra, encoding="utf-8")
            self.assert_no_release("Type: grilling und Bauauftrag trennen")
        for heading in ("## Kontexte", "### Kontexte", "## Kontexte: Web"):
            path.write_text("# Ziel\nStatus: ready-for-agent\n## Kriterien\n- [ ] Probe\n"
                            + heading + "\nWeb, App\n", encoding="utf-8")
            self.assert_no_release("Kontexte fehlt im Kopf")

    def test_frontier_lists_only_open_unblocked_unclaimed_tickets_in_order(self):
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01"))
        self.ticket("02-export", "ready-for-agent", blocked="01")
        self.ticket("03-einheiten", "ready-for-agent", blocked="02")
        self.ticket("04-kopfzeile", "claimed", blocked="01")
        self.ticket("06-freigabe", "ready-for-human", blocked="01")
        # Wayfinder-Tickets nutzen die einfache Schreibweise und sind ohne Statuszeile offen.
        (self.feature / "issues/05-frage.md").write_text(
            "# Format der Zeitstempel\n\nType: grilling\nBlocked by: 01\n\n## Question\n\nUTC oder lokal?\n",
            encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(rows(stdout), ["02", "05"])
        # Je freiem Ticket nennt die Fehlerausgabe Stand, beide Kriterien und die drei Voten des Blockers.
        for ticket in ("02", "05"):
            self.assertIn(f"abgleichen\t{ticket}\t01\tStand\t{BASIS}..{ZIEL}", stderr)
            self.assertIn(f"abgleichen\t{ticket}\t01\tVotum Architektur\tbestaetigt\tBereichsarchitekt Export\t"
                          f"originale/01-architektur.md\t{ZIEL}", stderr)
            self.assertEqual(len([line for line in stderr.splitlines()
                                  if line.startswith(f"abgleichen\t{ticket}\t01\t")]), 6)
        self.assertEqual(self.contradictions(stderr), [])
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stderr, "")
        states = {line.split("\t")[0]: line.split("\t")[1] for line in stdout.splitlines()}
        self.assertEqual(states, {"01": "resolved", "02": "frei", "03": "blockiert", "04": "claimed",
                                  "05": "frei", "06": "wartet"})

    def test_check_reports_contradictions(self):
        self.ticket("01-schema", "resolved")
        self.ticket("02-export", "fertig", blocked="09")
        self.ticket("03-a", "ready-for-agent", blocked="04")
        self.ticket("04-b", "ready-for-agent", blocked="03")
        self.ticket("05-alt", "wontfix")
        self.ticket("06-folge", "ready-for-agent", blocked="05")
        (self.feature / "issues/notiz.md").write_text("Kein Ticket.\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual(code, 1, stderr)
        for finding in ("01-schema.md: resolved mit 2 offenem Kriterium", "02-export.md: unbekannter Status 'fertig'",
                        "02-export.md: unbekannter Blocker 09", "Zyklus in Blocked by",
                        "06-folge.md: wartet auf das wontfix-Ticket 05", "notiz.md: Dateiname"):
            self.assertIn(finding, stderr)
            self.assertNotIn(finding, stdout)
        self.assertNotIn("\tfrei\t", stdout)
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 1, stderr)
        self.assertEqual(stdout, "")

    def test_unknown_blocker_or_cycle_releases_no_unrelated_ticket(self):
        self.ticket("01-schema", "ready-for-agent")
        self.ticket("02-export", "ready-for-agent", blocked="99")
        self.assert_no_release("02-export.md: unbekannter Blocker 99")
        code, stdout, _ = self.run_tool("pruefen")
        self.assertIn("01\tgesperrt", stdout)
        self.assertIn("02\tblockiert", stdout)
        self.ticket("01-schema", "ready-for-agent", blocked="02")
        self.ticket("02-export", "ready-for-agent", blocked="01")
        self.ticket("03-einheiten", "ready-for-agent")
        self.assert_no_release("Zyklus in Blocked by")

    def test_comments_do_not_change_status_or_open_criteria(self):
        self.ticket("01-schema", "resolved", done=True,
                    extra=self.beleg("01", before="Status: claimed\n- [ ] Nachgedanke ohne Kriterium\n\n"))
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stderr, "")
        self.assertIn("01\tresolved", stdout)

    def test_conflicting_or_misplaced_headers_never_start(self):
        path = self.feature / "issues/01-export.md"
        task = "# 01: Export\nStatus: ready-for-agent\nBlocked by: None\nWhat to build: Export\n"
        for line, finding in (
            ("Type: research\n**Type:** task", "Type"),
            ("  Status: claimed", "Status"),
            ("**Status**: wontfix", "Status"),
            ("## Kriterien\nStatus: claimed", "Status"),
            ("## Kriterien\nBlocked by: 02", "Blocked by"),
            ("## Blocked by\n- 02", "Blocked by"),
            ("## Kriterien\nPlan: alter Stand", "Plan"),
            ("Anforderungen: A1\nAnforderungen: A2", "Anforderungen"),
            ("## What to build\nLöschen", "What to build"),
            ("# 02: Löschen", "Titel"),
        ):
            with self.subTest(line):
                path.write_text(task + line + "\n- [ ] Probe\n", encoding="utf-8")
                self.assert_no_release(finding)
        path.write_text(task + "- [ ] Probe\n## Comments\nStatus: claimed\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["01"]), stderr)

    def test_private_headings_do_not_expose_notes_or_add_criteria(self):
        path = self.feature / "issues/01-export.md"
        task = "# 01: Export\nStatus: ready-for-agent\n## Kriterien\n- [ ] Probe\n"
        for heading in ("## comments", "   ##  Comments  ##", "##\tANSWER", "## Answer 14.12."):
            with self.subTest(heading):
                text = task + heading + "\n- [ ] Interner Hinweis\n"
                path.write_text(text, encoding="utf-8")
                local, findings = tickets.load(self.feature)
                self.assertFalse(findings)
                self.assertEqual(local[1]["open"], 1)
                self.assertEqual(local[1]["body"], task)
                self.assertEqual(local[1]["head"], task.split("## Kriterien")[0])
                self.assertEqual(local[1]["text"], text)

    def test_section_is_also_an_implementation_request(self):
        path = self.feature / "issues/01-export.md"
        self.ticket("02-folge", "ready-for-agent", blocked="01")
        task = "# 01: Export\nType: task\nStatus: resolved\n## What to build\nLiefern\n## Answer\nErledigt\n"
        path.write_text(task, encoding="utf-8")
        self.assert_no_release(OHNE_BELEG)
        path.write_text(task.replace("## What to build", "## Question"), encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)

    def test_hidden_or_empty_criteria_cannot_be_ignored(self):
        self.ticket("02-folge", "ready-for-agent", blocked="01")
        for line in ("+ [ ] Probe", "1. [ ] Probe", "-  [ ] Probe"):
            with self.subTest(line):
                self.ticket("01-schema", "resolved", done=True, extra=line + "\n" + self.beleg("01"))
                self.assert_no_release("Kriterium")
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01"))
        path = self.feature / "issues/01-schema.md"
        valid = path.read_text(encoding="utf-8")
        for line in ("* [x]  ", "- [X]Text"):
            with self.subTest(line):
                path.write_text(valid.replace("- [x] Kriterium eins", line), encoding="utf-8")
                self.assert_no_release("Kriterium")
        path.write_text(valid, encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)

    def test_only_canonical_path_and_matching_heading_identify_the_blocker(self):
        issues = self.feature / "issues"
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01"))
        self.ticket("02-folge", "ready-for-agent", blocked="01")
        path = issues / "01-schema.md"
        valid = path.read_text(encoding="utf-8")
        path.write_text(valid.replace("# 01:", "# 03:"), encoding="utf-8")
        self.assert_no_release("Nummer im Titel")
        path.write_text(valid, encoding="utf-8")
        for name in ("001-schema.md", "00-schema.md"):
            with self.subTest(name):
                path.rename(issues / name)
                try:
                    self.assert_no_release("Dateiname")
                finally:
                    (issues / name).rename(path)
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)

    def test_blocker_is_a_local_number_or_an_unambiguous_title(self):
        issues = self.feature / "issues"
        (issues / "01-schema.md").write_text("# 01: Schema 2026\nStatus: claimed\nBlocked by: None\n",
                                              encoding="utf-8")
        (issues / "123-format.md").write_text("# Format\nType: research\nBlocked by: -\n", encoding="utf-8")
        for value in ("01, 123", "01: Schema 2026, Format", "Schema 2026, 123"):
            with self.subTest(value):
                self.ticket("04-export", "ready-for-agent", blocked=value)
                code, stdout, stderr = self.run_tool("pruefen")
                self.assertEqual(code, 0, stderr)
                self.assertIn("04\tblockiert\tready-for-agent\t01, 123\t", stdout)
        (issues / "02-format.md").write_text("# 02: Format\nStatus: claimed\n", encoding="utf-8")
        self.ticket("04-export", "ready-for-agent", blocked="Format")
        self.assert_no_release("04-export.md: Blocked by")

    def test_does_not_extract_partial_or_foreign_blockers(self):
        self.ticket("01-schema", "ready-for-agent")
        self.ticket("123-format", "ready-for-agent")
        for value in ("#1", "#123", "#123, #4", "01, #4", "01, ", "01, ?", "None, 01", "",
                      "1", "00", "001", "offen", "https://github.com/a/b/issues/123"):
            with self.subTest(value):
                self.ticket("04-export", "ready-for-agent", blocked=value)
                self.assert_no_release("04-export.md: Blocked by")
                local, _ = tickets.load(self.feature)
                self.assertNotIn(123, local[4]["blockers"])

    def test_github_needs_status_and_final_proof_but_wayfinding_can_start_without_status(self):
        self.ticket("01-schema", None, done=True)
        path = self.feature / "issues/02-frage.md"
        path.write_text("# Format\nType: research\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["01", "02"]), stderr)
        local, _ = tickets.load(self.feature)
        self.assertEqual(tickets.github_findings(local), ["01-schema.md: Status fehlt"])
        self.ticket("01-schema", "resolved", done=True)
        path.write_text("# Format\nType: research\nStatus: resolved\n", encoding="utf-8")
        local, _ = tickets.load(self.feature)
        self.assertEqual(tickets.github_findings(local),
                         [f"01-schema.md: {OHNE_BELEG}", "02-frage.md: resolved ohne Antwort unter `## Answer`"])
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01"))
        path.write_text("# Format\nType: research\nStatus: resolved\n## Answer\nUTC\n", encoding="utf-8")
        local, _ = tickets.load(self.feature)
        self.assertEqual(tickets.github_findings(local), [])

    def test_linked_ticket_is_rejected_before_reading(self):
        outside = self.project / "fremd.md"
        outside.write_text("# Fremd\nStatus: ready-for-agent\n", encoding="utf-8")
        link = self.feature / "issues/01-fremd.md"
        try:
            link.symlink_to(outside)
        except OSError as error:
            if getattr(error, "winerror", None) != 1314:
                raise
            link.hardlink_to(outside)
        with patch.object(Path, "read_text", return_value="") as read:
            local, findings = tickets.load(self.feature)
            read.assert_not_called()
        self.assertFalse(local)
        self.assertIn("01-fremd.md: Link", findings[0])
        self.assert_no_release("01-fremd.md: Link")

    def test_only_local_legacy_check_allows_missing_blocker_field_on_implementation(self):
        path = self.feature / "issues/01-schema.md"
        path.write_text("# 01: Schema\nStatus: ready-for-agent\n- [ ] Probe\n", encoding="utf-8")
        local, findings = tickets.load(self.feature)
        self.assertEqual(findings, [])
        self.assertEqual(tickets.github_findings(local), ["01-schema.md: Blocked by fehlt"])

    def test_linked_issues_directory_is_rejected_before_reading(self):
        self.ticket("01-schema", "ready-for-agent")
        link = self.feature / "issues"
        outside = link.rename(self.project / "fremd")
        if sys.platform == "win32":
            import _winapi
            _winapi.CreateJunction(str(outside), str(link))
        else:
            link.symlink_to(outside, target_is_directory=True)
        with patch.object(Path, "read_text") as read, self.assertRaisesRegex(ValueError, "Link im Ticketpfad"):
            tickets.load(self.feature)
        read.assert_not_called()
        self.assert_no_release("Link im Ticketpfad")

    def test_missing_directory_is_reported(self):
        code, stdout, stderr = self.run_tool("pruefen", self.feature / "fehlt")
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Ticketfehler", stderr)

    def test_four_dependent_tickets_without_private_archive(self):
        self.ticket("01-schema", "claimed")
        self.ticket("02-export", "claimed", blocked="01")
        self.ticket("03-import", "claimed", blocked="01, 02")
        self.ticket("04-abnahme", "ready-for-human", blocked="01, 02, 03")
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(rows(stdout), ["01", "02", "03", "04"])
        self.assertNotIn("\tfrei\t", stdout)

    @unittest.skipUnless((ROOT / ".scratch/mattpocock-integration").is_dir(),
                         "Originalprüfung benötigt das lokale Ticketarchiv")
    def test_tickets_of_this_change_are_consistent(self):
        code, stdout, stderr = self.run_tool("pruefen", ROOT / ".scratch/mattpocock-integration")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stderr, "")
        self.assertEqual(len([line for line in stdout.splitlines() if line[:2].isdigit()]), 4)

    def test_resolved_without_proof_or_with_adverse_report_releases_nothing(self):
        reports = {"nur Haken": "",
                   "abweichender Bericht": "\n## Comments\n\nAbschlussbericht: Das Originalvotum belegt eine "
                                           "Abweichung. Korrektur offen.\n"}
        self.ticket("02-export", "ready-for-agent", blocked="01")
        for name, extra in reports.items():
            with self.subTest(name):
                self.ticket("01-schema", "resolved", done=True, extra=extra)
                self.assert_no_release(f"01-schema.md: {OHNE_BELEG}, darauf wartet 02")
                self.assertIn("02\tgesperrt", self.run_tool("pruefen")[1])

    def test_legacy_report_without_original_is_neither_proof_nor_migrated(self):
        # So sah das frühere positive Fixture aus: ein freier Bericht, kein Original dahinter.
        legacy = ("\n## Comments\n\nStand: 21b25ed. Kriterienbeleg: Probe am Ziel bestanden. "
                  "Standards und Spec bestätigt; Architekturvotum am Stand: bestätigt.\n")
        self.ticket("01-schema", "resolved", done=True, extra=legacy)
        path = self.feature / "issues/01-schema.md"
        before = path.read_bytes()
        # Solange nichts daran hängt, bleibt der Altbestand ein Hinweis.
        code, stdout, stderr = self.run_tool("pruefen")
        self.assertEqual(code, 0, stderr)
        self.assertIn("01\tresolved", stdout)
        self.assertIn(f"Hinweis: 01-schema.md: {OHNE_BELEG}, kein offenes Ticket wartet darauf", stderr)
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, stdout), (0, "Kein freies Ticket.\n"), stderr)
        # Ein Nachfolger startet darauf nicht, und das Werkzeug schreibt nichts nach.
        self.ticket("02-export", "ready-for-agent", blocked="01")
        self.assert_no_release(f"01-schema.md: {OHNE_BELEG}, darauf wartet 02")
        self.assertEqual(path.read_bytes(), before)

    def test_unproven_ancestor_blocks_the_whole_path(self):
        # Regression: 01 ohne Beleg, 02 formal belegt, 03 offen. 03 ruht über 02 auf 01.
        self.ticket("01-schema", "resolved", done=True)
        self.ticket("02-export", "resolved", blocked="01", done=True, extra=self.beleg("02"))
        self.ticket("03-einheiten", "ready-for-agent", blocked="02")
        self.assert_no_release(f"01-schema.md: {OHNE_BELEG}, darauf wartet 03")
        self.assertNotIn("Hinweis", self.run_tool("frontier")[2])
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01"))
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(rows(stdout), ["03"])
        self.assertEqual(self.contradictions(stderr), [])

    def test_complete_local_git_ids(self):
        self.ticket("02-export", "ready-for-agent", blocked="01")
        for size in (40, 64):
            with self.subTest(size=size):
                basis, ziel = "a" * size, "b" * size
                votes = {f"Votum {axis}": self.votum("01", axis, verdict, author, ziel)
                         for axis, verdict, author in VOTEN}
                proof = self.beleg("01", {"Stand": f"{basis}..{ziel}", **votes})
                self.ticket("01-schema", "resolved", done=True, extra=proof.replace(ZIEL, ziel))
                code, stdout, stderr = self.run_tool("frontier")
                self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)
                self.assertIn(f"abgleichen\t02\t01\tStand\t{basis}..{ziel}", stderr)
                self.assertEqual(self.contradictions(stderr), [])

    def test_invalid_or_mixed_commit_ids_block_release(self):
        basis, ziel = "a" * 64, "b" * 64
        self.ticket("02-export", "ready-for-agent", blocked="01")
        proof = self.beleg("01").replace(BASIS, basis).replace(ZIEL, ziel)
        for bad in ("a" * 6, "a" * 40, "a" * 41, "a" * 63, "a" * 65, "a" * 63 + "g"):
            for old in (basis, ziel):
                with self.subTest(bad=bad, old=old):
                    self.ticket("01-schema", "resolved", done=True, extra=proof.replace(old, bad, 1))
                    self.assert_no_release("aus Commit-Hashes")
        self.ticket("01-schema", "resolved", done=True, extra=proof.replace(basis, ziel))
        self.assert_no_release("ohne Commit zwischen Basis und Ziel")
        for wrong in (ziel[:7], ziel[:40], ziel[:63], ziel[:63] + "a"):
            with self.subTest(wrong=wrong):
                other = proof.replace("| Stand " + ziel, "| Stand " + wrong, 1)
                self.ticket("01-schema", "resolved", done=True, extra=other)
                self.assert_no_release("Votum Standards")

    def test_open_adverse_or_misdated_votes_release_nothing(self):
        cases = {
            "Architektur weicht ab": (
                {"Votum Architektur": self.votum("01", "Architektur", "abweichung", "Bereichsarchitekt Export")},
                "resolved trotz `Votum Architektur: abweichung`"),
            "Architektur offen": ({"Votum Architektur": "fehlt | Grund Architekt hat nicht geantwortet"},
                                  "resolved trotz `Votum Architektur: fehlt`"),
            # Das frühe Votum zur Spec gilt nicht dem Diff und trägt deshalb keinen Abschluss.
            "frühes Votum statt Votum am Diff": (
                {"Votum Architektur": self.votum("01", "Architektur", "bestaetigt", "Bereichsarchitekt Export", BASIS)},
                f"`Votum Architektur` nennt den Stand {BASIS}, der Lieferstand ist {ZIEL}"),
            "falsches Ziel": ({"Stand": f"{BASIS}..{FREMD}"},
                              f"`Votum Standards` nennt den Stand {ZIEL}, der Lieferstand ist {FREMD}"),
            "Stand ohne Commit": ({"Stand": "Arbeitsbaum, nicht committet"},
                                  "Abschlussbeleg ohne `Stand: <Basis>..<Ziel>` aus Commit-Hashes"),
            "Spec fehlt": ({"Votum Spec": None}, "Abschlussbeleg ohne `Votum Spec`"),
            "Kriterium ohne Beleg": ({"Kriterium 2": None}, "Abschlussbeleg ohne `Kriterium 2: bestanden"),
            "entfaellt ohne Grund": ({"Votum Architektur": "entfaellt"}, "`Votum Architektur: entfaellt` ohne Grund"),
        }
        self.ticket("02-export", "ready-for-agent", blocked="01")
        for name, (changes, finding) in cases.items():
            with self.subTest(name):
                self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01", changes))
                self.assert_no_release(f"01-schema.md: {finding}")

    def test_ambiguous_evidence_or_conflicting_longer_hashes_stop_successor(self):
        self.ticket("02-export", "ready-for-agent", blocked="01")
        good = self.beleg("01")
        for bad, finding in (
            (good.replace("| Stand ", f"| Stand {FREMD} | Stand ", 1), "Votum Standards"),
            (good.replace("| Quelle ", "| Quelle abgelehnt.md | Quelle ", 1), "Votum Standards"),
            (good.replace("| Stand ", "| abweichung | Stand ", 1), "Votum Standards"),
            (good.replace("| Aussteller code-review", "| Aussteller fehlt", 1), "Votum Standards"),
            (self.beleg("01", {"Votum Architektur": "entfaellt | Grund offen"}), "Votum Architektur"),
            (self.beleg("01", {"Kriterium 1": "bestanden | Probe fehlt"}), "Kriterium 1"),
            (good.replace(f"| Stand {ZIEL}\n", f"| Stand {ZIEL}a\n", 1)
                 .replace(f"| Stand {ZIEL}\n", f"| Stand {ZIEL}b\n", 1), "Votum Spec"),
        ):
            with self.subTest(bad=bad):
                self.ticket("01-schema", "resolved", done=True, extra=bad)
                self.assert_no_release(finding)
        self.ticket("01-schema", "resolved", done=True, extra=good.replace(f"| Stand {ZIEL}", f"| Stand {ZIEL}a", 1))
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)

    def test_only_real_comment_receipts_can_clear_an_objection(self):
        self.ticket("02-export", "ready-for-agent", blocked="01")
        good = self.beleg("01")
        for reply in ("   ###  Einspruch\n", "### Einspruch\n" + good.replace("## Comments", "## Beispiel"),
                      "### Einspruch\n```markdown\n" + good + "\n### Ende\n```\n"):
            with self.subTest(reply):
                self.ticket("01-schema", "resolved", done=True, extra=good + reply)
                self.assert_no_release("Einspruch")
        self.ticket("01-schema", "resolved", done=True, extra=good + "### Einspruch\n" + good)
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual((code, rows(stdout)), (0, ["02"]), stderr)

    def test_architecture_axis_follows_the_mandate(self):
        user = self.project / "originale/01-nutzerentscheid.md"
        user.parent.mkdir(exist_ok=True)
        user.write_text("Nutzer, 10.12.2026: Ohne Architekturmandat im Projekt verzichte ich auf das Votum.\n",
                        encoding="utf-8")
        cases = {
            "ohne Architekturbezug": "entfaellt | Grund kein Architekturbezug: keine Aufrufgrenze, kein Vertrag, "
                                     "keine Zusage beruehrt",
            "ohne Architekturmandat": "entfaellt | Grund kein Architekturmandat im Projekt, Nutzer verzichtet "
                                      "| Quelle originale/01-nutzerentscheid.md",
        }
        self.ticket("02-export", "ready-for-agent", blocked="01")
        for name, line in cases.items():
            with self.subTest(name):
                self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01", {"Votum Architektur": line}))
                code, stdout, stderr = self.run_tool("frontier")
                self.assertEqual(code, 0, stderr)
                self.assertEqual(rows(stdout), ["02"])
                # Die Angabe bleibt sichtbar, damit der Agent den Grund prüft. Standards und Spec bleiben Pflicht.
                self.assertIn("abgleichen\t02\t01\tVotum Architektur\tentfaellt\tkein Architektur", stderr)
                self.assertIn("abgleichen\t02\t01\tVotum Standards\tbestanden\tcode-review", stderr)
                self.assertIn("abgleichen\t02\t01\tVotum Spec\tbestanden\tcode-review", stderr)
                self.assertEqual(self.contradictions(stderr), [])
        self.assertIn("\toriginale/01-nutzerentscheid.md", stderr)

    def test_formal_proof_does_not_replace_the_original(self):
        # Das Ticket schreibt `bestaetigt` ab, das Original des Architekten lautet `abweichung`.
        line = self.votum("01", "Architektur", "bestaetigt", "Bereichsarchitekt Export", original="abweichung")
        self.ticket("01-schema", "resolved", done=True, extra=self.beleg("01", {"Votum Architektur": line}))
        self.ticket("02-export", "ready-for-agent", blocked="01")
        # Die Formprüfung sieht das nicht. Sie nennt nur, was abzugleichen ist.
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(rows(stdout), ["02"])
        self.assertEqual(self.contradictions(stderr), ["Votum Architektur: Urteil: bestaetigt"])
        # Der Agent startet nicht und hängt den Einspruch an. Danach sperrt auch das Werkzeug.
        path = self.feature / "issues/01-schema.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n### Einspruch 10.12.2026\n\n"
                        "- Gegen: Votum Architektur im Abschlussbeleg 10.12.2026\n"
                        f"- Original: originale/01-architektur.md lautet abweichung am Stand {ZIEL}\n"
                        "- An: Bereichsarchitekt Export\n- Folge: 02 nicht uebernommen\n", encoding="utf-8")
        self.assert_no_release("01-schema.md: Einspruch gegen den Abschluss ist offen")

    def test_wayfinding_closes_with_answer_instead_of_proof(self):
        question = "# Format der Zeitstempel\n\nType: research\nStatus: resolved\n\n## Question\n\nUTC oder lokal?\n"
        path = self.feature / "issues/01-frage.md"
        path.write_text(question, encoding="utf-8")
        (self.feature / "issues/02-folge.md").write_text("# Folge\n\nType: task\nBlocked by: 01\n", encoding="utf-8")
        self.assert_no_release("01-frage.md: resolved ohne Antwort unter `## Answer`, darauf wartet 02")
        path.write_text(question + "\n## Answer\n\nUTC. Fundstelle: spec.md, Abschnitt Zeit.\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(rows(stdout), ["02"])
        self.assertIn("abgleichen\t02\t01\tAnswer\t", stderr)

    def test_type_line_does_not_waive_proof_of_an_implementation_ticket(self):
        # Regression: Umsetzungsticket mit Haken, nachträglich `Type:` und ein freies `## Answer`.
        mixed = "(`Type: task` befreit ein Ticket mit What to build oder Kriterien nicht)"
        cases = {"feature": ("unbekannter Type 'feature'", f"{OHNE_BELEG}, darauf wartet 02"),
                 "task": (f"{OHNE_BELEG} {mixed}, darauf wartet 02",)}
        path = self.feature / "issues/01-schema.md"
        self.ticket("02-export", "ready-for-agent", blocked="01")
        for kind, findings in cases.items():
            with self.subTest(kind):
                self.ticket("01-schema", "resolved", done=True, extra="\n## Answer\n\nWechsel erledigt\n")
                text = path.read_text(encoding="utf-8")
                path.write_text(text.replace("**Status:**", f"Type: {kind}\n\n**Status:**"), encoding="utf-8")
                for finding in findings:
                    self.assert_no_release(f"01-schema.md: {finding}")
        # `What to build` genügt auch ohne Kriterien, um den Abschlussbeleg zu schulden.
        path.write_text("# 01: Wechsel\n\nType: task\nStatus: resolved\n\n**What to build:** Den Export umstellen.\n"
                        "\n## Answer\n\nWechsel erledigt\n", encoding="utf-8")
        self.assert_no_release(f"01-schema.md: {OHNE_BELEG} {mixed}, darauf wartet 02")
        # Dieselbe Zeile `Type: task` an einer Frage ohne Bauauftrag und Kriterien bleibt Wayfinding.
        path.write_text("# 01: Wer stellt um?\n\nType: task\nStatus: resolved\n\nWer stellt den Export um?\n"
                        "\n## Answer\n\nDas Team Export.\n", encoding="utf-8")
        code, stdout, stderr = self.run_tool("frontier")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(rows(stdout), ["02"])
        # Ein unbekannter Typ wird auch am offenen Ticket gemeldet.
        path.write_text("# 01: Frage\n\nType: feature\n\nWas gilt?\n", encoding="utf-8")
        self.assert_no_release("01-schema.md: unbekannter Type 'feature'")


if __name__ == "__main__":
    unittest.main()
