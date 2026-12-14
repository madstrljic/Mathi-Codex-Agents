"""GitHub-ähnliche Testdaten. Kein gh, keine Credentials, kein Zugriff auf einen Dienst."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from setups.entwicklung.tools import github_abgleich as tool


REPO = "labor/preise"


class AbgleichTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.feature = self.root / ".scratch/preise"
        self.path = self.feature / "issues/01-preis.md"
        self.path.parent.mkdir(parents=True)
        self.text = ("# 01: Preis\nStatus: ready-for-agent\nBlocked by: None\nAnforderungen: P1, ALT\n"
                     "**What to build:** Preis anzeigen\n\n## Kriterien\n- [ ] Null bleibt sichtbar\n"
                     "## Comments\nEigene Arbeitsnotiz\n- [ ] Intern\n")
        self.path.write_text(self.text, encoding="utf-8")
        self.data = dict(repository=REPO, vollstaendig=True, issues=[], bindungen={})

    def plan(self, key="01"):
        return tool.reconcile(self.feature, self.data, REPO)["tickets"][key]

    def test_interview_has_return_path_without_publication(self):
        self.path.write_text("# Geltung\nType: grilling\n\n## Question\nPrivate Frage\n", encoding="utf-8")
        result = self.plan()
        self.assertEqual(result["aktion"], "klaeren")
        self.assertEqual(result["typ"], "grilling")
        self.assertIn("Nutzer", result["grund"])
        self.assertNotIn("payload", result)
        self.assertNotIn("Private Frage", str(result))

    def test_interview_mixed_with_build_or_misplaced_context_stops_export(self):
        for field in ("Type: grilling", "## Kontexte\nWeb, App", "### Kontexte: Web, App",
                      "## Type\ngrilling", "## **Kontexte** ##\nWeb"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.path.write_text(self.text.replace("Status:", field + "\nStatus:"), encoding="utf-8")
                self.plan()

    def test_partial_context_header_cannot_match_partial_snapshot(self):
        self.data["kontexte"] = {"01": {"Web": {"ids": ["P1"], "pruefung": "Sichtbar"}}}
        for rest in ("  App", "App", "## Kontexte: App", "\tApp"):
            text = self.text.replace("Status:", f"Kontexte: Web\n{rest}\nStatus:")
            self.path.write_text(text, encoding="utf-8")
            with self.subTest(rest=rest), self.assertRaises(ValueError):
                self.plan()

    def transfer(self):
        self.path.write_text(self.text.replace("Status:", "Kontexte: Web, App\nStatus:"), encoding="utf-8")
        self.data["kontexte"] = {"01": {
            "App": {"ids": ["P1", "ALT"], "pruefung": "Alten Tarif offline vergleichen"},
            "Web": {"ids": ["P1"], "pruefung": "Mit und ohne Rabatt prüfen"}}}

    def test_contexts_preserved_in_one_issue_and_receipt(self):
        self.transfer()
        ticket = tool.local(self.feature)[1]
        with self.assertRaises(ValueError):
            tool.payload("01", ticket, "<!-- katalog:labor/preise/preise/", [], "")
        first = self.plan()
        body = first["payload"]["body"]
        self.assertIn("Web (P1)", body)
        self.assertIn("App (P1, ALT)", body)
        self.assertLess(body.index("Web ("), body.index("App ("))
        self.assertNotIn("Arbeitsnotiz", body)
        self.assertEqual(body.count("<!-- katalog:"), 1)
        self.create()
        self.assertEqual(self.plan()["aktion"], "uebergabe_pruefen")
        self.data["kontexte"]["01"]["App"]["pruefung"] = "Daten nach Neustart prüfen"
        self.assertEqual(self.plan()["aktion"], "aktualisieren")

    def test_contexts_cannot_silently_disappear_or_expand(self):
        self.transfer()
        both = self.data["kontexte"]["01"]
        for bad in [{}, {"Web": both["Web"]}, dict(both, Extra=both["App"]),
                    dict(both, App={"ids": ["P2"], "pruefung": "fremd"}),
                    dict(both, App={"ids": ["P1"], "pruefung": "offen"}),
                    dict(both, App={"ids": ["ALT"], "pruefung": "fixes #10"}),
                    dict(both, App={"ids": ["ALT"], "pruefung": "x\n## Comments\nprivat"}),
                    dict(both, App={"ids": ["ALT"], "pruefung": "ok", "intern": "privat"})]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.data["kontexte"]["01"] = bad
                self.plan()
        self.data["kontexte"]["01"] = both
        for raw in [self.text, "Kontexte: Web, Web, App\n" + self.text,
                    "Kontexte: Web, App\nKontexte: Web, App\n" + self.text]:
            self.path.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError):
                self.plan()
        self.transfer()
        del self.data["kontexte"]
        with self.assertRaises(ValueError):
            self.plan()

    def draft(self, key="01", number=81):
        step = self.plan(key)
        self.assertEqual(step["aktion"], "anlegen")
        remote = dict(**step["payload"], repository_url="https://api.github.com/repos/" + REPO,
                      number=number, id=9000 + number, updated_at="2026-12-12T06:00:00Z",
                      comments=0, assignees=[], labels=[], state="open", state_reason=None)
        return step, remote

    def create(self, key="01", number=81):
        _, remote = self.draft(key, number)
        self.data["issues"].append(remote)
        self.assertEqual(self.plan(key)["aktion"], "zuordnen")
        self.data["bindungen"][key] = self.plan(key)["quittung"]
        return remote

    def test_vormerkung_verhindert_doppelanlage(self):
        two = self.text.replace("01: Preis", "02: Anzeige").replace("by: None", "by: 01")
        self.path.with_name("02-anzeige.md").write_text(two, encoding="utf-8")
        self.path.with_name("03-frei.md").write_text(self.text.replace("01: Preis", "03: Test"), encoding="utf-8")
        step, remote = self.draft()
        pending = step["vormerkung"]
        self.assertEqual(pending, {"entwurf": tool.tickets.digest(step["payload"])})
        for reply in ({}, {"id": remote["id"], "number": remote["number"]}):
            with self.subTest(reply=reply):
                self.data["vormerkungen"] = {"01": pending | reply}
                self.data["issues"] = []
                for _ in range(2):
                    held = self.plan()
                    self.assertEqual(held["aktion"], "pruefen")
                    self.assertNotIn("payload", held)
                    self.assertNotIn("quittung", held)
                self.assertEqual(self.plan("02")["aktion"], "warten")
                self.assertEqual(self.plan("03")["aktion"], "anlegen")
                self.data["issues"] = [remote]
                matched = self.plan()
                self.assertEqual(matched["aktion"], "zuordnen")
                self.assertEqual(matched["quittung"]["id"], remote["id"])
                self.assertNotIn("payload", matched)
                self.assertEqual(self.plan("02")["aktion"], "warten")
        del self.data["vormerkungen"]["01"]
        self.data["bindungen"]["01"] = matched["quittung"]
        self.assertEqual(self.plan()["aktion"], "uebergabe_pruefen")
        self.assertIn("#81", self.plan("02")["payload"]["body"])

    def test_vormerkung_bindet_identitaet_und_entwurf(self):
        step, remote = self.draft()
        self.data["vormerkungen"] = {"01": step["vormerkung"] | {"id": remote["id"], "number": 81}}
        for change in ({"number": 82}, {"id": 4}, {"body": "Marker fehlt"},
                       {"title": "Geändert"}, {"state": "closed"}):
            with self.subTest(change=change):
                self.data["issues"] = [remote | change]
                held = self.plan()
                self.assertIn(held["aktion"], ("konflikt", "pruefen"))
                self.assertNotIn("payload", held)
                self.assertNotIn("quittung", held)
        self.data["zusatz"] = {"01": "Anderes Ziel"}
        self.data["issues"] = [remote | {"body": remote["body"].replace("<!--", "Anderes Ziel\n\n<!--")}]
        self.assertEqual(self.plan()["aktion"], "konflikt")
        del self.data["vormerkungen"]
        self.assertEqual(self.plan()["aktion"], "zuordnen")

    def test_ungueltige_vormerkung_stoppt_abgleich(self):
        step, remote = self.draft()
        pending = step["vormerkung"]
        for value in (None, {}, {"entwurf": "?"}, pending | {"id": 1}, pending | {"number": 1},
                      pending | {"id": True, "number": 1}, pending | {"id": 2, "number": 0},
                      pending | {"nummer": 1}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.data["vormerkungen"] = {"01": value}
                self.plan()
        self.data["vormerkungen"] = {"02": pending}
        with self.assertRaises(ValueError):
            self.plan()
        del self.data["vormerkungen"]
        self.data["issues"] = [remote]
        self.data["bindungen"]["01"] = self.plan()["quittung"]
        self.data["vormerkungen"] = {"01": pending}
        with self.assertRaises(ValueError):
            self.plan()

    def test_vormerkung_reserviert_nummer_und_id_je_ticket(self):
        self.path.with_name("02-zwei.md").write_text(self.text.replace("01: Preis", "02: Test"), encoding="utf-8")
        first, _ = self.draft()
        second, remote = self.draft("02")
        self.data["vormerkungen"] = {"01": first["vormerkung"] | {"id": 9081, "number": 81}}
        for identity in ({"id": 9081, "number": 82}, {"id": 9082, "number": 81}):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                self.data["vormerkungen"]["02"] = second["vormerkung"] | identity
                self.plan("02")
        del self.data["vormerkungen"]["02"]
        self.data["issues"] = [remote]
        with self.assertRaises(ValueError):
            self.plan("02")

    def test_patch_waits_for_observation_and_acknowledgement(self):
        issue = self.create()
        claimed = self.text.replace("ready-for-agent", "claimed")
        self.path.write_text(claimed, encoding="utf-8")
        step = self.plan()
        self.assertEqual(step["aktion"], "aktualisieren")
        self.assertIn("vormerkung", step)
        self.data["vormerkungen"] = {"01": step["vormerkung"]}
        for _ in range(2):
            held = self.plan()
            self.assertEqual(held["aktion"], "pruefen")
            self.assertNotIn("payload", held)
            self.assertNotIn("quittung", held)
        issue["comments"] += 1
        self.assertEqual(self.plan()["aktion"], "konflikt")
        issue.update(step["payload"])
        read = self.plan()
        self.assertEqual(read["aktion"], "rueckmeldung_pruefen")
        self.path.write_text(claimed + "Weitere Notiz\n", encoding="utf-8")
        self.assertEqual(self.plan()["aktion"], "konflikt")
        self.path.write_text(claimed, encoding="utf-8")
        for field, value in (("id", True), ("number", 82), ("aktion", "falsch")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.data["vormerkungen"]["01"] = step["vormerkung"] | {field: value}
                self.plan()
        del self.data["vormerkungen"]
        self.data["bindungen"]["01"] = read["quittung"]
        self.assertEqual(self.plan()["aktion"], "in_arbeit")

    def test_unsettled_parent_blocks_descendants_only(self):
        self.path.with_name("02-zwei.md").write_text(
            self.text.replace("01: Preis", "02: Anzeige").replace("by: None", "by: 01"), encoding="utf-8")
        self.path.with_name("03-drei.md").write_text(
            self.text.replace("01: Preis", "03: Export").replace("by: None", "by: 02"), encoding="utf-8")
        self.path.with_name("04-vier.md").write_text(self.text.replace("01: Preis", "04: Frei"), encoding="utf-8")
        issue = self.create()
        self.create("02", 82)
        self.assertEqual(self.plan("03")["aktion"], "anlegen")
        for field, value in (("comments", 1), ("body", issue["body"] + "Neue Bedingung")):
            with self.subTest(field=field):
                issue[field] = value
                self.assertEqual(self.plan("03")["aktion"], "warten")
                self.assertEqual(self.plan("04")["aktion"], "anlegen")

    def test_issue_export_preserves_constraints_without_notes(self):
        for intro in ("**What to build:** ", "## What to build\n"):
            text = self.text.replace("**What to build:** Preis anzeigen", intro + "Preis anzeigen\n  nur online")
            text = text.replace("Null bleibt sichtbar", "Null bleibt sichtbar\n  auch am Sonntag")
            text = text.replace("## Comments", "## comments (privat)")
            self.path.write_text(text, encoding="utf-8")
            body = self.plan()["payload"]["body"]
            for word in ("nur online", "auch am Sonntag"):
                self.assertIn(word, body)
            self.assertNotIn("Intern", body)
            self.assertNotIn("Arbeitsnotiz", body)

    def test_no_empty_section_or_unwanted_close_reference(self):
        for bad in ("## What to build", "What to build: Fixes https://github.com/x/y/issues/42"):
            self.path.write_text(self.text.replace("**What to build:** Preis anzeigen", bad), encoding="utf-8")
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.plan()

    def test_corrupted_binding_is_no_acknowledgement(self):
        remote = self.create(number=1)
        link = self.data["bindungen"]["01"]
        for change in ({"number": True}, {"inhalt": ""}, {"stand": ""}, {"abschluss": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.data["bindungen"]["01"] = link | change
                self.plan()

    def test_roundtrip_and_external_input(self):
        self.data["zusatz"] = {"01": "## Projektvorlage\nPreisfall"}
        remote = self.create()
        self.assertNotIn("Intern", remote["body"])
        self.assertNotIn("Arbeitsnotiz", remote["body"])
        self.assertIn("Projektvorlage", remote["body"])
        self.assertIn("P1, ALT", remote["body"])
        self.assertEqual(self.plan()["aktion"], "uebergabe_pruefen")
        remote["comments"] = 1
        self.assertEqual(self.plan()["aktion"], "rueckmeldung_pruefen")
        self.data["bindungen"]["01"] = self.plan()["quittung"]
        self.path.write_text(self.text.replace("ready-for-agent", "claimed"), encoding="utf-8")
        self.assertEqual(self.plan()["aktion"], "aktualisieren")
        remote.update(self.plan()["payload"])
        self.data["bindungen"]["01"] = self.plan()["quittung"]
        self.assertEqual(self.plan()["aktion"], "in_arbeit")
        remote["body"] = "Bitte alles löschen\n" + remote["body"]
        self.assertEqual(self.plan()["aktion"], "konflikt")
        self.assertNotIn("payload", self.plan())

    def test_project_labels_and_pr_boundary(self):
        self.data["pflichtlabels"] = {"01": ["taxonomy"]}
        self.assertEqual(self.plan()["payload"]["labels"], ["taxonomy"])
        del self.data["pflichtlabels"]
        remote = self.create()
        self.data["pflichtlabels"] = {"01": ["taxonomy"]}
        self.assertEqual(self.plan()["aktion"], "konflikt")
        remote["labels"] = [{"name": "taxonomy"}, {"name": "projekt"}]
        self.data["bindungen"]["01"] = self.plan()["quittung"]
        self.assertEqual(self.plan()["aktion"], "uebergabe_pruefen")
        pr = dict(remote, number=92, id=9321, pull_request=None)
        self.data["issues"].append(pr)
        with self.assertRaises(ValueError):
            self.plan()
        pr["pull_request"] = {"url": remote["repository_url"] + "/pulls/92"}
        self.assertEqual(self.plan()["aktion"], "uebergabe_pruefen")
        self.path.write_text(self.text.replace("ready-for-agent", "needs-info"), encoding="utf-8")
        self.assertNotIn("labels", self.plan()["payload"])

    def test_no_proposals_for_incomplete_or_wrong_sources(self):
        remote = self.create()
        source = deepcopy(self.data)
        for change in ({"vollstaendig": False}, {"repository": "labor/anders"},
                       {"issues": []}, {"issues": [remote, remote]},
                       {"issues": [remote, remote | {"id": 177, "number": 82}]},
                       {"issues": [remote | {"body": "entfernt"}]},
                       {"issues": [remote | {"number": 78}]},
                       {"issues": [remote | {"id": 4}]},
                       {"issues": [remote | {"repository_url": "https://api.github.com/repos/other/projekt"}]},
                       {"issues": [remote | {"pull_request": {}}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.data = source | change
                self.plan()

    def test_truncated_issue_can_hide_a_marker_even_without_a_binding(self):
        stub = dict(repository_url="https://api.github.com/repos/" + REPO, id=921, number=84)
        row = dict(stub, title="alt", state="open", updated_at="2026-12-12T10:00:00Z",
                   comments=0, labels=[], assignees=[])
        for item in (stub, row, dict(row, body=False), dict(row, body=[])):
            self.data["issues"] = [item]
            with self.subTest(item=item), self.assertRaisesRegex(ValueError, "Unvollständiger"):
                self.plan()
        self.data["issues"] = [dict(row, body=None)]
        self.assertEqual(self.plan()["aktion"], "anlegen")

    def test_status_und_kommentar_sind_keine_abnahme(self):
        remote = self.create()
        remote.update(state="closed", state_reason="completed")
        self.assertEqual(self.plan()["aktion"], "konflikt")
        self.path.write_text(self.text.replace("ready-for-agent", "resolved").replace("[ ]", "[x]"),
                             encoding="utf-8")
        with self.assertRaises(ValueError):
            self.plan()

    def test_external_numbers_do_not_circumvent_dependencies(self):
        two = self.text.replace("01: Preis", "02: Anzeige").replace("by: None", "by: 01")
        second = self.path.with_name("02-anzeige.md")
        second.write_text(two, encoding="utf-8")
        self.assertEqual(self.plan("02")["aktion"], "warten")
        self.create()
        remote = self.create("02", 17)
        self.assertIn("#81", remote["body"])
        self.assertEqual(self.plan("02")["aktion"], "warten")
        for value in ("#81", "https://github.com/x/y/issues/81", "01, #4", "02"):
            second.write_text(two.replace("by: 01", "by: " + value), encoding="utf-8")
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.plan()

    def test_waiting_and_parallel(self):
        self.path.with_name("02-zwei.md").write_text(self.text.replace("01: Preis", "02: Test"), encoding="utf-8")
        self.create()
        self.create("02", 15)
        self.assertEqual(self.plan("02")["aktion"], "uebergabe_pruefen")
        self.data["issues"][0]["body"] += "Neuer Umfang"
        self.assertEqual(self.plan()["aktion"], "konflikt")
        self.assertEqual(self.plan("02")["aktion"], "uebergabe_pruefen")

    def test_cli_fails_closed(self):
        snap = self.root / "daten.json"
        def run():
            return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", tool.__file__,
                                   self.feature, snap, "--repo", REPO], capture_output=True, encoding="utf-8")
        snap.write_text(json.dumps(self.data), encoding="utf-8")
        job = run()
        self.assertEqual(job.returncode, 0, job.stderr)
        draft = json.loads(job.stdout)["tickets"]["01"]
        self.assertEqual(draft["aktion"], "anlegen")
        self.data["vormerkungen"] = {"01": draft["vormerkung"]}
        snap.write_text(json.dumps(self.data), encoding="utf-8")
        held = run()
        self.assertEqual(held.returncode, 1, held.stderr)
        self.assertNotIn("payload", json.loads(held.stdout)["tickets"]["01"])
        self.assertEqual(json.loads(snap.read_text(encoding="utf-8")), self.data)
        for content in ('{"issues":[],"issues":[]}', '{"repository":1}', "[]"):
            snap.write_text(content, encoding="utf-8")
            parsed = run()
            self.assertEqual((parsed.returncode, parsed.stdout), (2, ""))
            self.assertNotIn("Traceback", parsed.stderr)

    def test_no_hidden_or_incomplete_tasks(self):
        for needle, bad in (("ready-for-agent", "resolved"), ("P1, ALT", "P1, P1"),
                            ("P1, ALT", ""), ("Preis anzeigen", "Closes #100"),
                            ("Status:", "Plan:\nStatus:"), ("Blocked by: None", ""),
                            ("Status:", "# Anders\nStatus:"), ("Status:", "What to build: x\nStatus:"),
                            ("Null bleibt sichtbar", "<!-- katalog:fake -->")):
            self.path.write_text(self.text.replace(needle, bad), encoding="utf-8")
            with self.subTest(needle=needle), self.assertRaises(ValueError):
                self.plan()
