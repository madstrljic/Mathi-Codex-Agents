"""Entwurf, Nachweise und Start am selben öffentlichen CLI prüfen."""

from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SETUP = Path(__file__).resolve().parents[1] / "setups/entwicklung"


class PlanTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / "plan.json"
        self.issues = self.root / "issues"
        doc = (SETUP / "knowledge/ticketplan.md").read_text(encoding="utf-8")
        self.plan = json.loads(doc.split("```json")[1].split("```")[0])
        self.ticket = self.plan["tickets"][0]
        self.ticket["systeme"].append("Export")

    def cli(self, verb="frontier", *extra, code=0, save=True):
        if save:
            self.path.write_text(json.dumps(self.plan), encoding="utf-8")
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", SETUP / "tools/tickets.py",
                                 verb, self.root, *extra], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code:
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(result.stdout)
        return result.stdout, result.stderr

    def sign(self):
        _, ref = self.cli("kurz")
        stamp = re.search("Plan ([0-9a-f]{64})", ref)[1]
        scopes = re.findall("Ticketstand ([0-9a-f]{64})", ref)
        self.plan["freigabe"] = dict(stand=stamp, architekt="Prüfung", solution="S2", produkt="P2", nutzer="N2")
        checks = self.plan["pruefung"] = {}
        self.issues.mkdir(exist_ok=True)
        for t, scope in zip(self.plan["tickets"], scopes, strict=True):
            votes = {s: dict(ja=True, quelle=s + "/ADR2") for s in t["systeme"]}
            checks[t["id"]] = dict(stand=scope, zustimmung=votes, **{f"R{i}": "Ref" for i in range(1, 7)})
            (self.issues / (t["id"] + "-ticket.md")).write_text(
                f"# {t['titel']}\nStatus: ready-for-agent\nPlan: {stamp}\n"
                f"Blocked by: {', '.join(t['blocker']) or '-'}\n\n## Acceptance criteria\n- [ ] Ausgabe\n",
                encoding="utf-8")
        return checks["01"]

    def test_execution_note_survives_reload_without_changing_scope_or_gates(self):
        self.plan["tickets"].append({**deepcopy(self.ticket), "id": "02", "blocker": ["01"]})
        first = self.sign()
        before = self.cli()
        gate = self.plan["freigabe"]
        gate["umsetzung"] = dict(stand=gate["stand"], status="aktiv", tickets=["01", "02"],
                                 auftrag="Alle vereinbarten Tickets abarbeiten", quelle="Gespräch 17")
        self.assertIn("Umsetzungsauftrag · 01, 02", self.cli("kurz")[0])
        self.assertIn("Umsetzungsauftrag · 01, 02", self.cli("details", save=False)[0])
        self.assertEqual(self.cli(), before)
        self.assertNotIn("02\tfrei", before[0])
        del first["R4"]
        self.assertNotIn("01\tfrei", self.cli()[0])
        del gate["produkt"]
        self.assertIn("produkt", self.cli(code=1)[1])

    def test_execution_note_never_expands_after_plan_change_or_pause(self):
        self.sign()
        gate = self.plan["freigabe"]
        note = dict(stand=gate["stand"], status="aktiv", tickets=["01"], auftrag="Nur 01", quelle="Antwort 9")
        for change in ({"status": "pausiert"}, {"status": "widerrufen"}, {"tickets": ["02"]},
                       {"quelle": ""}, {"tickets": []}, {"tickets": ["01", "01"]}):
            with self.subTest(change=change):
                gate["umsetzung"] = {**note, **change}
                self.assertIn("kein aktiver Nachweis", self.cli("kurz")[0])
        gate["umsetzung"] = note
        self.plan["zuschnitt"] += " erweitert"
        self.assertIn("kein aktiver Nachweis", self.cli("kurz")[0])

    def test_review_route_change_keeps_instruction_but_requires_current_evidence(self):
        self.sign()
        gate = self.plan["freigabe"]
        old = gate["stand"]
        note = gate["umsetzung"] = dict(stand=old, status="aktiv", tickets=["01"],
                                         auftrag="Alle Tickets abarbeiten", quelle="Gespräch 17")
        self.ticket["rueckweg"] += " über zweiten Bereich"
        out, ref = self.cli("kurz")
        self.assertIn("kein aktiver Nachweis", out)
        current = re.search("Plan ([0-9a-f]{64})", ref)[1]
        self.assertNotEqual(current, old)
        note.update(stand=current, vorher=old, votum="Prüfweg, Review 2")
        self.assertIn("Planstand", self.cli(code=1)[1])
        self.assertIn("kein aktiver Nachweis", self.cli("kurz")[0])
        gate["stand"] = current
        path = self.issues / "01-ticket.md"
        path.write_text(path.read_text(encoding="utf-8").replace(old, current), encoding="utf-8")
        self.assertNotIn("01\tfrei", self.cli()[0])
        self.plan["pruefung"]["01"]["stand"] = re.search("Ticketstand ([0-9a-f]{64})", ref)[1]
        self.assertIn("01\tfrei", self.cli()[0])
        self.assertEqual(gate["nutzer"], "N2")
        self.assertIn("Umsetzungsauftrag · 01", self.cli("kurz")[0])

    def test_autonomous_does_not_replace_mandate_or_system(self):
        self.plan["modus"] = "autonom"
        self.assertIn("Delegation", self.cli("kurz", code=1)[1])
        self.plan["delegation"] = "N1"
        first = self.sign()
        del self.plan["freigabe"]["nutzer"]
        self.assertIn("01\tfrei", self.cli()[0])
        vote = first["zustimmung"]["Export"]
        for invalid in [None, "ja", {**vote, "ja": False}, {**vote, "quelle": ""}]:
            first["zustimmung"]["Export"] = invalid
            out, err = self.cli()
            self.assertNotIn("01\tfrei", out)
            self.assertIn("Zustimmung Export", err)
        for field in ("produkt", "solution", "architekt"):
            self.sign()
            del self.plan["freigabe"][field]
            self.assertIn(field, self.cli(code=1)[1])

    def test_blockers_and_independent_work(self):
        for key, blockers in [("02", ["01"]), ("03", ["02"]), ("04", [])]:
            self.plan["tickets"].append({**deepcopy(self.ticket), "id": key, "blocker": blockers})
        first = self.sign()
        for i in range(1, 7):
            first[f"R{i}"] = "offen"
            out, err = self.cli()
            self.assertEqual([x[:2] for x in out.splitlines()], ["04"])
            self.assertIn("03 gesperrt: Blocker 02", err)
            first[f"R{i}"] = "Ref"
        self.assertIn("01\tfrei", self.cli()[0])
        self.plan["tickets"][0]["blocker"] = ["03"]
        self.cli("kurz", code=1)

    def test_followup_preserves_a_previously_introduced_contract(self):
        follow = {**deepcopy(self.ticket), "id": "02", "titel": "Wiederherstellung"}
        self.plan["tickets"].append(follow)
        self.sign()
        self.assertIn("Gesamtplan · NEW L1", self.cli("details", "--ticket", "02")[0])
        follow["gilt_weiter"] = {"L1": "01"}
        self.assertIn("Planstand", self.cli(code=1)[1])
        before = self.cli("details", "--ticket", "01")[0]
        self.assertIn("NEW L1", before)
        brief = self.cli("kurz")[0].split("02 Wiederherstellung")[1]
        details = self.cli("details", "--ticket", "02")[0]
        for result in (brief, details):
            self.assertIn("REFERENCED L1 · aus 01", result)
            self.assertNotIn("NEW L1", result)
        self.assertIn(self.plan["anforderungen"]["L1"]["nachher"], details)
        self.sign()
        self.assertIn("02\tfrei", self.cli()[0])

    def test_reuse_needs_a_prior_contract(self):
        follow = {**deepcopy(self.ticket), "id": "02"}
        self.plan["tickets"].append(follow)
        for invalid in ([], {"L1": []}, {"L1": "03"}, {"L1": "02"}, {"X": "01"}, {"L2": "01"}):
            follow["gilt_weiter"] = invalid
            self.assertIn("gilt_weiter", self.cli("kurz", code=1)[1])
        follow["gilt_weiter"] = {"L1": "01"}
        self.ticket["anforderungen"].remove("L1")
        self.assertIn("gilt_weiter", self.cli("kurz", code=1)[1])
        self.ticket["anforderungen"].append("L1")
        self.plan["anforderungen"]["L1"] = dict(art="REMOVED", vorher="Alter Vertrag")
        self.assertIn("gilt_weiter", self.cli("kurz", code=1)[1])

    def test_modes_views_and_signals(self):
        self.ticket["signale"] = [
            {"art": "PATTERN CHANGE", "ebene": level, "von": old, "nach": new, "objekt": "Suche"}
            for level, old, new in [("UI", "MVC", "MVVM"), ("Daten", "Active Record", "Data Mapper")]
        ] + [{"art": x, "objekt": "Index"} for x in
             ("NEW SYSTEM", "NEW DATABASE", "NEW CRITICAL LIBRARY", "CRITICAL CHANGE")]
        self.ticket.pop("kein_signal")
        self.plan["anforderungen"].update(L3=dict(art="REMOVED", vorher="CSV"),
                                          L4=dict(art="CHANGED", vorher="A", nachher="B"))
        self.ticket["anforderungen"] += ["L3", "L4"]
        self.plan.pop("modus")
        brief, digest = self.cli("kurz")
        details, stamp = self.cli("details", "--ticket", "01")
        self.assertFalse(self.issues.exists())
        self.assertEqual(digest, stamp)
        for shown in (brief, details):
            for token in ("NEW L1", "REFERENCED L2", "REMOVED L3", "CHANGED L4", "NEW SYSTEM", "NEW DATABASE",
                          "NEW CRITICAL LIBRARY", "CRITICAL CHANGE", "PATTERN CHANGE (from MVC to MVVM) · UI",
                          "PATTERN CHANGE (from Active Record to Data Mapper) · Daten"):
                self.assertIn(token, shown)
        self.assertIn("A2 v1", brief)
        self.assertNotIn("Zugriff prüfen", brief)
        self.assertEqual(details.count("Zugriff prüfen"), 1)
        self.assertIn(self.plan["basis"], details)
        self.assertLess(len(brief), len(details))
        self.assertNotIn("Ohne Rechte", brief)
        self.assertIn("Ohne Rechte", details)
        for mode in ("detailliert", "kurz"):
            self.plan["modus"] = mode
            self.sign()
            del self.plan["freigabe"]["nutzer"]
            self.assertIn("nutzer", self.cli(code=1)[1])

    def test_upstream_ticket_template_and_duplicate_plan(self):
        self.sign()
        issue = self.issues / "01-ticket.md"
        stamp = self.plan["freigabe"]["stand"]
        original = (f"# 01: Leere Liste\n\n**What to build:** Bei null Treffern leere Liste\n\n"
                    f"**Blocked by:** None (can start immediately)\n\n**Status:** ready-for-agent\n"
                    f"**Plan:** {stamp}\n\n- [ ] Ausgabe\n")
        issue.write_text(original, encoding="utf-8")
        self.assertIn("01\tfrei", self.cli()[0])
        issue.write_text(original.replace("# 01:", "# 02:"), encoding="utf-8")
        self.cli(code=1)
        issue.write_text(original + "Plan: anderer Stand\n", encoding="utf-8")
        self.cli(code=1)

    def test_foreign_number_does_not_match_an_empty_blocker_list(self):
        self.sign()
        issue = self.issues / "01-ticket.md"
        issue.write_text(issue.read_text(encoding="utf-8").replace("Blocked by: -", "Blocked by: #4"),
                         encoding="utf-8")
        self.assertIn("01-ticket.md: Blocked by", self.cli(code=1)[1])

    def test_planned_ticket_needs_explicit_status_blockers_and_matching_references(self):
        self.sign()
        issue = self.issues / "01-ticket.md"
        ticket = issue.read_text(encoding="utf-8").replace("Plan:", "Anforderungen: L2, L1\nPlan:")
        for field in ("Status: ready-for-agent", "Blocked by: -", "- [ ] Ausgabe"):
            with self.subTest(field):
                issue.write_text(ticket.replace(field, ""), encoding="utf-8")
                self.assertIn("01", self.cli(code=1)[1])
        for ids in ("L2", "L1, L2, L2", "L1, L3"):
            with self.subTest(ids):
                issue.write_text(ticket.replace("L2, L1", ids), encoding="utf-8")
                self.assertIn("Anforderungen", self.cli(code=1)[1])
        issue.write_text(ticket, encoding="utf-8")
        self.assertIn("01\tfrei", self.cli()[0])

    def test_missing_ticket_from_approved_plan(self):
        self.plan["tickets"].append({**deepcopy(self.ticket), "id": "02"})
        self.sign()
        (self.issues / "02-ticket.md").unlink()
        self.assertIn("02", self.cli(code=1)[1])
        self.sign()
        self.assertIn("02\tfrei", self.cli()[0])

    def test_explicit_dissent_and_template_placeholders_are_not_approvals(self):
        first = self.sign()
        for value in ("abweichung", "<Original zum ADR und Umfang>"):
            for record, key, label, code in ((first["zustimmung"]["Suche"], "quelle", "Zustimmung Suche", 0),
                                             (first, "R3", "R3", 0), (self.plan["freigabe"], "solution", "solution", 1)):
                original, record[key] = record[key], value
                with self.subTest(value=value, key=key):
                    out, err = self.cli(code=code)
                    self.assertIn(label, err)
                    self.assertNotIn("01\tfrei", out)
                record[key] = original
        self.assertIn("01\tfrei", self.cli()[0])

    def test_open_assumptions_are_visible_and_block_only_affected_work(self):
        question = {"frage": "Ist die Offlineanzeige zulässig?", "empfaenger": "Produkt", "blockiert": True}
        self.plan["tickets"].append({**deepcopy(self.ticket), "id": "02"})
        self.ticket["annahmen"] = [question]
        self.sign()
        details = self.cli("details", "--ticket", "01")[0]
        self.assertIn(question["frage"], details)
        self.assertIn(question["empfaenger"], details)
        self.assertNotIn(question["frage"], self.cli("kurz")[0])
        self.assertEqual(self.cli()[0][:2], "02")
        question["blockiert"] = False
        self.assertIn("Planstand", self.cli(code=1)[1])
        self.sign()
        self.assertIn("01\tfrei", self.cli()[0])
        for invalid in [None, "ja", 0]:
            question["blockiert"] = invalid
            self.cli("details", code=1)

    def test_bad_labels_or_unverified_old_state(self):
        self.ticket["signale"] = [dict(art="PATTERN CHANGE", ebene="UI", objekt="Liste", nach="MVC")]
        flag = self.ticket["signale"][0]
        for old in ("offen", "?", "unbekannt", "None", "none", " None ", "NONE", "MVC", "mvc "):
            flag["von"] = old
            self.cli("kurz", code=1)
        flag.update(von="None", beleg="Neuanlage")
        self.cli("kurz")
        flag["art"] = "CHANGE"
        self.cli("kurz", code=1)
        flag["art"] = "PATTERN CHANGE"
        self.plan["anforderungen"]["L2"]["nachher"] = "Etwas anderes"
        self.cli("kurz", code=1)

    def test_full_sha256_is_included_in_plan_and_ticket_scope(self):
        self.plan["basis"] = "a" * 64 + " · Spec 2"
        first = self.sign()
        self.assertIn(self.plan["basis"], self.cli("details")[0])
        self.assertIn("01\tfrei", self.cli()[0])
        self.plan["basis"] = "a" * 63 + "b · Spec 2"
        self.assertIn("Planstand", self.cli(code=1)[1])
        self.assertNotEqual(first["stand"], self.sign()["stand"])

    def test_plan_changed_moved_or_missing(self):
        first = self.sign()
        self.ticket["adr"] = "A2 v2"
        self.assertIn("Planstand", self.cli(code=1)[1])
        self.sign()
        self.plan["pruefung"]["01"] = first
        self.assertIn("Ticketstand", self.cli()[1])
        self.path.unlink()
        self.assertIn("plan.json", self.cli(code=1, save=False)[1])
        self.sign()
        issue = self.issues / "01-ticket.md"
        issue.write_text(issue.read_text(encoding="utf-8").replace("Plan:", "Alt:"), encoding="utf-8")
        self.assertIn("weicht", self.cli(code=1)[1])
        self.path.write_text('{"modus":"autonom","modus":"kurz"}', encoding="utf-8")
        self.assertIn("Doppeltes", self.cli(code=1, save=False)[1])
