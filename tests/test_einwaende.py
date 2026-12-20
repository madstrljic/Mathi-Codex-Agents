"""Abnahme mit Einwänden in lokalen Wegwerftickets. Alle Stände und Voten sind synthetisch."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from setups.entwicklung.tools import github_abgleich, lieferstand, tickets


OLD, NEW = "abc1234", "def7890"
HEADER = """# 27: Bildfreigabe
Status: resolved
What to build: Bild freigeben
Blocked by: None
Anforderungen: BILD

- [x] Freigabe am Client sichtbar

## Comments
"""
NOTE = f"""### Einwand E1
- Stand: {OLD}
- Bisher: Mobile, Web
- Betroffen: Mobile
- Befund: Client-Routenprobe fehlt
"""
WEB = NOTE.replace("Einwand E1", "Auflage A1").replace("Betroffen: Mobile", "Betroffen: Web").replace(
    "Client-Routenprobe fehlt", "Web-Vorschau veraltet")


def vote(area, ref=NEW):
    return f"- Votum {area}: bestätigt | Aussteller Team {area} | Quelle {area}.md | Stand {ref}\n"


FINAL = (f"### Abschlussbeleg\n- Stand: a123456..{NEW}\n- Kriterium 1: bestanden | Probe Sichtprüfung OK\n"
         + "".join(vote(axis) for axis in tickets.AXES))
ROUTE = f"- Gegenprobe E1: bestanden | Stand {NEW} | Probe test client-route OK\n"
PREVIEW = f"- Gegenprobe A1: bestanden | Stand {NEW} | Probe test preview OK\n"


class Einwaende(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / ".scratch/bild"
        self.issue = self.folder / "issues/27-freigabe.md"
        self.issue.parent.mkdir(parents=True)

    def write(self, text):
        self.issue.write_text(text, encoding="utf-8")
        items, errors = tickets.load(self.folder)
        self.assertEqual(errors, [])
        return items

    def cli(self, module, *args):
        return subprocess.run([sys.executable, "-IB", "-X", "utf8", module.__file__, *args],
                              capture_output=True, encoding="utf-8")

    def test_late_web_objection_blocks_all_readers_without_changing_status(self):
        text = HEADER + NOTE + FINAL + ROUTE + vote("Mobile") + vote("Web") + WEB
        items = self.write(text)
        self.assertIn("A1", " ".join(tickets.check(items)[0]))
        self.assertIn("A1", " ".join(items[27]["einwaende"]))
        with self.assertRaisesRegex(ValueError, "A1"):
            github_abgleich.local(self.folder)
        with self.assertRaisesRegex(ValueError, "kein abgeschlossenes"):
            lieferstand._originale(items[27], {})
        snapshot = self.folder / "snapshot.json"
        snapshot.write_text("{}", encoding="utf-8")
        for result in (self.cli(tickets, "pruefen", self.folder), self.cli(tickets, "frontier", self.folder),
                       self.cli(github_abgleich, self.folder, snapshot, "--repo", "test/bild")):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("A1", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertNotIn("\tfrei\t", result.stdout)
        self.assertEqual(text, self.issue.read_text(encoding="utf-8"))

    def test_historical_supplement_never_closes_separate_objection(self):
        partial = HEADER + NOTE + FINAL + ROUTE + vote("Altbindung.Mobile")
        self.assertIn("Mobile", " ".join(self.write(partial)[27]["einwaende"]))
        self.assertTrue(self.write(partial.replace("Betroffen: Mobile", "Betroffen: Altbindung.Mobile"))[27]["einwaende"])
        self.assertEqual(self.write(partial + vote("Mobile"))[27]["einwaende"], [])

    def test_only_latest_complete_receipt_at_corrected_target_counts(self):
        full = NOTE + WEB + FINAL + ROUTE + PREVIEW + vote("Mobile") + vote("Web")
        for case in (NOTE, full.replace(ROUTE, ""), full.replace(ROUTE, ROUTE.replace("E1", "E9")),
                     full.replace(NEW, OLD), full.replace(ROUTE, ROUTE.replace(NEW, OLD)),
                     full.replace("test client-route OK", "fehlt"), full.replace("test client-route OK", "OK"),
                     full + ROUTE, full + ROUTE.replace("E1", "E2"),
                     full.replace(vote("Web"), vote("Web", OLD)), full.replace(vote("Web"), ""),
                     full.replace(vote("Web"), "- Votum Web: entfällt | Grund Schon bestätigt\n"),
                     full.replace(vote("Architektur"), "- Votum Architektur: entfällt | Grund Frühvotum\n"),
                     full.replace("### Einwand E1", "### Einwand"), full.replace("Stand: abc1234", "Stand: ?"),
                     full.replace("Bisher: Mobile, Web", "Bisher: offen"), NOTE + full,
                     full + FINAL, NOTE + "```markdown\n" + full + "```\n"):
            with self.subTest(case=case):
                items = self.write(HEADER + case)
                self.assertTrue(tickets.check(items)[0])
                self.assertTrue(items[27]["einwaende"])
        items = self.write(HEADER + full)
        self.assertEqual(tickets.check(items)[0] + items[27]["einwaende"], [])
        self.assertTrue(github_abgleich.local(self.folder))
        self.assertIn("Gegenprobe E1", [row[0] for row in items[27]["proof"][2]])

    def test_claimed_visible_to_lookup_but_not_exported(self):
        text = HEADER.replace("resolved", "claimed") + NOTE
        items = self.write(text)
        errors, hints = tickets.check(items)
        self.assertEqual(errors, [])
        self.assertIn("E1", " ".join(hints))
        ticket = github_abgleich.local(self.folder)[27]
        self.assertIn("E1", " ".join(ticket["einwaende"]))
        self.assertEqual(len(ticket["einwaende"]), 1)
        export = github_abgleich.payload("27", ticket, "<!-- katalog:test/bild/bild/", [], "")
        self.assertNotIn("Client-Routenprobe", export["body"])
        self.assertEqual(text, self.issue.read_text(encoding="utf-8"))

    def test_only_evidence_gap_can_close_at_same_target_with_new_originals(self):
        gap = NOTE.replace(OLD, NEW) + "- Art: Beleglücke\n"
        original = FINAL + vote("Mobile")
        proof = original + ROUTE
        for case in (NOTE.replace(OLD, NEW) + proof, gap + original, original + gap + proof,
                     original + gap + proof.replace("Quelle ", "Quelle ./"),
                     original + gap + proof.replace("Quelle ", "Quelle alte/../"),
                     gap + proof.replace("test client-route OK", "OK | Stand " + OLD),
                     gap.replace("Beleglücke", "Korrektur") + proof):
            with self.subTest(case=case):
                self.assertTrue(tickets.check(self.write(HEADER + case))[0])
        updated = original + gap + proof.replace(".md", "-nachpruefung.md")
        self.assertEqual(tickets.check(self.write(HEADER + updated)), ([], []))

    def test_ambiguous_scope_includes_earlier_votes_and_later_notes(self):
        old = (FINAL + vote("Mobile") + vote("Web") + vote("API")).replace(NEW, OLD)
        unclear = NOTE.replace("Betroffen: Mobile", "Betroffen: unklar")
        proof = FINAL + ROUTE + vote("Mobile") + vote("Web")
        cases = (old + unclear + proof,
                 unclear + WEB.replace("Mobile, Web", "Mobile, Web, API") + proof + PREVIEW,
                 unclear + WEB.replace("Betroffen: Web", "Betroffen: Web, API") + proof + PREVIEW)
        for case in cases:
            with self.subTest(case=case):
                items = self.write(HEADER + case)
                self.assertIn("API", " ".join(items[27]["einwaende"]))
                with self.assertRaisesRegex(ValueError, "API"):
                    github_abgleich.local(self.folder)
                self.assertEqual(tickets.check(self.write(HEADER + case + vote("API"))), ([], []))
        waiver = old.replace(vote("API", OLD), "- Votum API: entfällt | Grund Kein API-Verbraucher\n")
        self.assertEqual(tickets.check(self.write(HEADER + waiver + unclear + proof)), ([], []))

    def test_negative_probe_and_copied_axis_do_not_count(self):
        full = HEADER + NOTE + WEB + FINAL + ROUTE + PREVIEW + vote("Mobile") + vote("Web")
        for case in (full.replace("client-route OK", "client-route nicht bestanden"),
                     full.replace("client-route OK", "client-route FAILED"),
                     full.replace("Team Spec", "Team Standards").replace("Spec.md", "./Standards.md"),
                     full.replace(vote("Standards"), "- Votum Standards: entfällt | Grund Direktauftrag\n"),
                     full.replace(vote("Spec"), "- Votum Spec: entfällt | Grund Direktauftrag\n")):
            with self.subTest(case=case):
                self.assertTrue(tickets.check(self.write(case))[0])
                with self.assertRaises(ValueError):
                    github_abgleich.local(self.folder)

    def test_predeclared_evidence_gap_fits_delivery_receipt(self):
        target = "a" * 40
        note = NOTE.replace(OLD, "Lieferziel")
        proof = (FINAL + ROUTE + vote("Mobile")).replace(NEW, target).replace("a123456", "b" * 40)
        self.assertTrue(tickets.check(self.write(HEADER + note + proof))[0])
        registered = HEADER + note + "- Art: Beleglücke\n"
        claimed = registered.replace("resolved", "claimed").replace("[x]", "[ ]")
        closed = registered + proof
        items = self.write(closed)
        self.assertEqual(tickets.check(items), ([], []))
        with patch.object(lieferstand, "_git", side_effect=[claimed, closed]):
            self.assertEqual(lieferstand._receipt(self.folder, target, "c" * 40, self.issue.name),
                             items[27]["proof"][2])

    def test_uncertain_scope_requires_all_prior_areas_even_with_plan_approval(self):
        doc = Path(tickets.__file__).parents[1] / "knowledge/ticketplan.md"
        plan = json.loads(doc.read_text(encoding="utf-8").split("```json")[1].split("```")[0])
        item = plan["tickets"][0]
        item.update(id="27", titel="Bildfreigabe", systeme=["Mobile", "Web", "API"])
        path = self.folder / "plan.json"
        path.write_text(json.dumps(plan), encoding="utf-8")
        stamp, scopes, _, _ = tickets.approval(*tickets.read_plan(path))
        plan["freigabe"] = dict(stand=stamp, architekt="Prüfung", solution="S2", produkt="P2", nutzer="N2")
        prior = {s: dict(ja=True, quelle=s + "/ADR2") for s in item["systeme"]}
        plan["pruefung"] = {"27": dict(stand=scopes["27"], zustimmung=prior, **{f"R{i}": "Ref" for i in range(1, 7)})}
        path.write_text(json.dumps(plan), encoding="utf-8")
        header = HEADER.replace("Anforderungen: BILD", f"Plan: {stamp}")
        local = header + NOTE + FINAL + ROUTE + vote("Mobile")
        self.write(local)
        self.assertTrue(github_abgleich.local(self.folder))
        unclear = local.replace("Betroffen: Mobile", "Betroffen: unklar")
        for extra, required in (("", "Web"), (vote("Web"), "API")):
            self.write(unclear + extra)
            with self.assertRaisesRegex(ValueError, required):
                github_abgleich.local(self.folder)
        self.write(unclear + vote("Web") + vote("API"))
        self.assertTrue(github_abgleich.local(self.folder))
        self.assertEqual(plan, json.loads(path.read_text(encoding="utf-8")))

    def test_old_ticket_and_fenced_example_do_not_require_migration(self):
        for extra in ("", "Eine Auflage im Freitext\n", "```md\n" + NOTE + "```\n"):
            items = self.write(HEADER + extra + FINAL)
            self.assertEqual(tickets.check(items), ([], []))
