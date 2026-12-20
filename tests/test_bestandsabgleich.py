"""Manuell angelegter Bestand, nur über lokale Eingaben."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from setups.entwicklung.tools import bestandsabgleich as tool, tickets


REPO = "laden/preise"
URL = f"https://github.com/{REPO}/issues/27"
TIME = "2026-12-15T20:54:02Z"
HEAD = "a" * 40
CLAIM = ("Lokale Umsetzung übernommen. Die fachliche Prüfung und die Abnahme stehen noch aus.\n\n"
         f"Status: claimed\nInstanz: bau-1\nBasis: {HEAD}")
NOTE = ("### Einwand E1\n- Stand: abc1234\n- Bisher: App, Web\n"
        "- Betroffen: App\n- Befund: Client-Routenprobe fehlt\n")
SETUP = Path(tool.__file__).parents[1]


class BestandTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.outside = Path(tmp.name).resolve()
        self.folder = self.outside / "projekt/.scratch/preise"
        self.ticket = self.folder / "issues/01-preis.md"
        self.ticket.parent.mkdir(parents=True)
        self.path = self.folder / "plan.json"
        spec = (SETUP / "knowledge/ticketplan.md").read_text(encoding="utf-8")
        self.plan = json.loads(spec.split("```json")[1].split("```")[0])
        self.plan["tickets"].append(dict(self.plan["tickets"][0], id="02", titel="Detailansicht"))
        self.store(self.path, self.plan)
        self.stamp, scopes, *_ = tickets.approval(*tickets.read_plan(self.path))
        item = self.plan["tickets"][0]
        self.plan["freigabe"] = dict(stand=self.stamp, architekt="A", produkt="P", solution="S", nutzer="N")
        check = dict(stand=scopes["01"], R1=f"Auftrag {URL}", R2="B", R3="C", R4="D", R5="E", R6="F",
                     zustimmung={s: dict(ja=True, quelle="Votum") for s in item["systeme"]})
        self.plan["pruefung"] = {"01": check, "02": dict(check, stand=scopes["02"], R1=URL+"1")}
        self.store(self.path, self.plan)
        self.text = (f"# {item['titel']}\nStatus: ready-for-agent\nPlan: {self.stamp}\n"
                     "Blocked by: None\nAnforderungen: L1, L2\nWhat to build: Liste anzeigen\n"
                     "\n## Kriterien\n- [ ] Leere Liste sichtbar\n")
        self.ticket.write_text(self.text, encoding="utf-8")
        (self.ticket.parent / "02-detail.md").write_text(
            self.text.replace(item["titel"], "Detailansicht"), encoding="utf-8")
        body = "Originaltext\r\nÄnderung"
        self.issue = dict(repository_url=f"https://api.github.com/repos/{REPO}", id=94, number=27,
                          title=item["titel"], body=body, state="open", state_reason=None, updated_at=TIME,
                          comments=0, labels=[], assignees=[])
        self.other = dict(self.issue, number=271, id=95, title="Detailansicht")
        self.snapshot = dict(repository=REPO, vollstaendig=True, issues=[self.issue, self.other],
                             vormerkungen={}, bindungen={}, abnahmen={})
        self.original = dict(position="01", nummer=27, github_id=94, url=URL, updated_at=TIME,
                             inhalt_sha256=hashlib.sha256(body.encode()).hexdigest(), kriterien=["L1", "L2"])
        self.source = self.folder / "originale.json"
        self.second = dict(self.original, position="02", nummer=271, github_id=95, url=URL+"1")
        self.store(self.source, [self.original, self.second])

    @staticmethod
    def store(path, obj):
        path.write_text(json.dumps(obj), encoding="utf-8")

    def verify(self):
        return tool.verify(self.folder, self.snapshot, REPO, self.stamp)

    def cli(self, expected):
        snapshot = self.folder / "abruf.json"
        self.store(snapshot, self.snapshot)
        before = {p: p.read_bytes() for p in self.folder.rglob("*") if p.is_file()}
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", tool.__file__, self.folder, snapshot,
               "--repo", REPO, "--plan", self.stamp]
        result = subprocess.run(cmd, encoding="utf-8", capture_output=True)
        self.assertEqual(expected, result.returncode, result.stderr)
        self.assertEqual(before, {p: p.read_bytes() for p in self.folder.rglob("*") if p.is_file()})
        self.assertNotIn("Traceback", result.stderr)
        if expected == 2:
            self.assertFalse(result.stdout)
            return
        for field in ("aktion", "quittung", "payload", "vormerkung", "Originaltext"):
            self.assertNotIn(field, result.stdout)
        return json.loads(result.stdout)

    def test_only_evidence_even_when_all_fields_match(self):
        report = self.cli(0)
        self.assertIs(report["freigabe"], False)
        self.assertEqual(report["plan"], self.stamp)
        self.assertEqual(report["positionen"]["01"]["github_id"], 94)
        self.assertEqual(report["positionen"]["01"]["anforderungen"], ["L1", "L2"])

    def test_changes_need_operator_even_when_body_matches(self):
        self.issue.update(comments=1, updated_at="2026-12-16T20:54:02Z")
        report = self.cli(1)
        self.assertTrue(report["positionen"]["01"]["sperren"])
        self.assertIs(report["freigabe"], False)

    def test_partial_plan_gap_or_objection_preserves_independent_evidence(self):
        for change in (dict(R2="offen"), dict(zustimmung={}), {}):
            with self.subTest(change=change):
                checks = self.plan["pruefung"].copy()
                checks["01"] = checks["01"] | change
                self.store(self.path, self.plan | dict(pruefung=checks))
                if not change:
                    self.ticket.write_text(
                        self.text + "\n## Comments\n### Einwand E1\n- Stand: abc1234\n- Bisher: App, Web\n"
                        "- Betroffen: App\n- Befund: Client-Routenprobe fehlt\n", encoding="utf-8")
                rows = self.cli(1)["positionen"]
                self.assertTrue(rows["01"]["sperren"])
                self.assertEqual(rows["02"]["sperren"], [])

    def test_no_partial_or_operational_state(self):
        for change in (dict(vollstaendig=False), dict(repository="anderes/projekt"), dict(issues=[]),
                       dict(issues=[self.issue, self.issue]), dict(abnahmen={"01": {}}),
                       dict(vormerkungen={"01": {"entwurf": "0"*64}}), dict(bindungen={"01": {}})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                tool.verify(self.folder, self.snapshot | change, REPO, self.stamp)
        del self.snapshot["vormerkungen"]
        self.cli(2)

    def test_wrong_original_or_marker_even_with_matching_hash(self):
        for change in (dict(id=96), dict(number=28), dict(title="Fremd"), dict(body="Originaltext\nÄnderung"),
                       dict(state="closed"), dict(pull_request={"url": self.issue["repository_url"] + "/pulls/27"}),
                       dict(updated_at="2025-01-01T00:00:00Z")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                tool.verify(self.folder, self.snapshot | dict(issues=[self.issue | change, self.other]), REPO, self.stamp)
        for slug in ("preise", "anderes"):
            self.issue["body"] = f"Text\n<!-- katalog:{REPO}/{slug}/01 -->"
            self.original["inhalt_sha256"] = hashlib.sha256(self.issue["body"].encode()).hexdigest()
            self.store(self.source, [self.original, self.second])
            with self.assertRaises(ValueError):
                self.verify()

    def test_originals_and_plan_must_agree(self):
        with self.assertRaises(ValueError):
            tool.verify(self.folder, self.snapshot, REPO, "0"*64)
        self.store(self.source, [self.original])
        with self.assertRaises(ValueError):
            self.verify()
        for change in (dict(position="02"), dict(url=URL + "1"), dict(kriterien=["L1", "X"]), dict(kriterien=[])):
            self.store(self.source, [self.original | change, self.second])
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify()
        self.store(self.source, [dict(self.original, kriterien=["L1"]), self.second])
        self.assertEqual(self.verify()["positionen"]["01"]["nur_im_plan"], ["L2"])
        self.source.write_text('[{"position":"01","position":"02"}]', encoding="utf-8")
        self.cli(2)

    def test_local_gaps_and_unrelated_approvals_block(self):
        for text in (self.text.replace("L1, L2", "L2"), self.text.replace("ready-for-agent", "needs-info"),
                     self.text.replace(self.stamp, "b"*64)):
            self.ticket.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify()
        self.ticket.write_text(self.text, encoding="utf-8")
        for fields in (dict(R1=URL+"1"), dict(R1=URL+"abc"), dict(R1=URL + " " + URL+"1")):
            check = self.plan["pruefung"]["01"] | fields
            self.store(self.path, self.plan | dict(pruefung=self.plan["pruefung"] | {"01": check}))
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.verify()
        self.store(self.path, self.plan | dict(basis="Anderer Stand"))
        self.cli(2)

    def prepare(self):
        comment = dict(id=19, html_url=URL+"#issuecomment-19", body="Interne Rückfrage",
                       updated_at=TIME, user={"login": "gast"})
        self.issue["comments"] = 1
        self.snapshot["kommentare"] = {"01": [comment]}
        self.receipt = self.outside / "sichtung.json"
        self.store(self.receipt, self.example())

    def example(self, previous=None):
        """Nur Testdaten. Hashaufrufe und Quittungsformat für die unabhängige Sichtung."""
        previous = previous or {}
        return dict(repository=REPO, vorhaben="preise", plan=self.stamp, position="01",
                    nummer=27, github_id=94, inhalt_sha256=self.original["inhalt_sha256"],
                    abruf=tickets.digest(self.snapshot), stand=HEAD, instanz="bau-1", betreiber="team",
                    lokal=tickets.digest(self.ticket.read_text(encoding="utf-8-sig")),
                    kontext=tickets.digest([self.plan, tool.read(self.source), previous]),
                    vorleistungen=previous, kommentare=tickets.digest(self.snapshot["kommentare"]),
                    gesichtet_am=self.issue["updated_at"], befund="bestätigt")

    def manual(self, action=None, *, prior=False, pending=(), git=None, inside=False):
        snapshot = (self.folder if inside else self.outside) / "abruf.json"
        self.store(snapshot, self.snapshot)
        cmd = [tool.__file__, self.folder, snapshot, "--repo", REPO, "--plan", self.stamp,
               "--ticket", "01", "--stand", HEAD, "--instanz", "bau-1", "--betreiber", "team",
               "--sichtung", self.receipt]
        if prior:
            cmd += ["--vorher-abruf", self.outside/"alt.json", "--vorher-sichtung", self.outside/"alt-sichtung.json"]
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", list(map(str, cmd))), redirect_stdout(out), redirect_stderr(err), \
                patch.object(tool.lieferstand, "_git", return_value="\n"+HEAD+"\n", side_effect=git):
            code = tool.main()
        for value in ("Interne Rückfrage", "gast", "team", "bau-1", "Originaltext", str(self.outside)):
            self.assertNotIn(value, out.getvalue()+err.getvalue())
        self.assertEqual(code, 0 if action else 2, out.getvalue()+err.getvalue())
        if action:
            self.assertEqual(json.loads(out.getvalue()), dict(aktion=action, freigabe=False, position="01",
                                                              nummer=27, empfaenger="Betreiber",
                                                              abnahmesperren=list(pending)))
        else:
            self.assertEqual(out.getvalue(), "")

    def claim(self):
        self.ticket.write_text(self.text, encoding="utf-8")
        self.issue["updated_at"] = TIME
        self.prepare()
        self.store(self.outside/"alt.json", self.snapshot)
        self.store(self.outside/"alt-sichtung.json", self.example())
        section = "### Übernahme" if "## Comments" in self.text else "## Comments"
        self.claimed = (self.text.replace("ready-for-agent", "claimed") +
                        f"\n{section}\nStartabgleich 2026-12-15: Basis {HEAD}. Instanz bau-1. Keine Blocker.\n")
        self.ticket.write_text(self.claimed, encoding="utf-8")
        self.issue.update(comments=2, updated_at="2026-12-15T20:55:02Z")
        self.snapshot["kommentare"]["01"].append(dict(id=20, html_url=URL+"#issuecomment-20", body=CLAIM,
                                                      updated_at=self.issue["updated_at"], user={"login": "team"}))
        self.store(self.receipt, self.example())

    def test_external_review_binds_all_fields_and_current_head(self):
        self.prepare()
        self.manual("uebergabe_pruefen")
        self.manual(inside=True)
        self.manual(git=["\n"+"c"*40+"\n"])
        receipt = self.example()
        for key in receipt:
            with self.subTest(key=key):
                self.store(self.receipt, receipt | {key: "abweichung"})
                self.manual()
        self.receipt = self.folder.parents[1] / "intern.json"
        self.store(self.receipt, receipt)
        self.manual()
        self.receipt = self.outside / "fehlt.json"
        self.manual()

    def test_assignment_must_be_unique_and_original_unchanged(self):
        self.prepare()
        for rows in ([self.original], [self.original, self.original],
                     [self.original, self.second | {"github_id": self.original["github_id"]}]):
            self.store(self.source, rows)
            self.store(self.receipt, self.example())
            self.manual()
        self.store(self.source, [self.original, self.second])
        self.claim()
        self.issue["body"] = "Geändert"
        self.original["inhalt_sha256"] = hashlib.sha256(self.issue["body"].encode()).hexdigest()
        self.store(self.source, [self.original, self.second])
        self.store(self.receipt, self.example())
        self.manual(prior=True)

    def test_start_veto_malformed_note_missing_comment_or_prior_claim_blocks_even_after_review(self):
        self.prepare()
        comment = self.snapshot["kommentare"]["01"][0]
        for rows in ([], [comment, comment], [dict(comment, body="Status: claimed")],
                     [dict(comment, html_url=URL+"1#issuecomment-19")], [dict(comment, user={})]):
            self.snapshot["kommentare"]["01"] = rows
            self.issue["comments"] = max(len(rows), 1)
            self.store(self.receipt, self.example())
            self.manual()
        self.prepare()
        for veto in ("### Einwand E1\n", "### Einspruch\nOriginal fehlt\n"):
            self.ticket.write_text(self.text+"\n## Comments\n"+veto, encoding="utf-8")
            self.store(self.receipt, self.example())
            self.manual()
        self.ticket.write_text(self.text, encoding="utf-8")
        self.plan["pruefung"]["01"]["R4"] = "offen"
        self.store(self.path, self.plan)
        self.store(self.receipt, self.example())
        self.manual()

    def test_correction_keeps_reviewed_objections_and_blocks_acceptance(self):
        self.text += "\n## Comments\n"+NOTE+NOTE.replace("Einwand E1", "Auflage A1").replace("App\n", "Web\n")
        self.ticket.write_text(self.text, encoding="utf-8")
        self.prepare()
        pending = ["Einwand E1", "Auflage A1"]
        self.manual("uebergabe_pruefen", pending=pending)
        self.claim()
        self.manual("in_arbeit", prior=True, pending=pending)
        self.ticket.write_text(self.claimed.replace(NOTE, ""), encoding="utf-8")
        self.store(self.receipt, self.example())
        self.manual(prior=True)

    def test_claim_needs_matching_prior_review_and_single_operator_reply(self):
        self.claim()
        self.manual("in_arbeit", prior=True)
        self.manual()
        comments = self.snapshot["kommentare"]["01"]
        first, reply = comments
        for rows in ([first], [first, dict(reply, user={"login": "fremd"})],
                     [first, dict(reply, body=CLAIM.replace("bau-1", "bau-2"))],
                     [dict(first, body="Neue Frage"), reply],
                     [first, dict(first, id=21, html_url=URL+"#issuecomment-21"), reply]):
            self.snapshot["kommentare"]["01"] = rows
            self.issue["comments"] = len(rows)
            self.store(self.receipt, self.example())
            self.manual(prior=True)
        self.claim()
        for text in (self.claimed.replace("bau-1", "bau-2"), self.claimed.replace("Liste", "Bestand")):
            self.ticket.write_text(text, encoding="utf-8")
            self.store(self.receipt, self.example())
            self.manual(prior=True)
        self.claim()
        self.issue["labels"] = ["drift"]
        self.store(self.receipt, self.example())
        self.manual(prior=True)
        self.claim()
        self.store(self.outside/"alt-sichtung.json", self.example())
        self.manual(prior=True)

    def test_blocker_requires_resolved_proof_ancestry_and_reviewed_originals(self):
        self.plan["tickets"][0]["blocker"] = ["02"]
        self.store(self.path, self.plan)
        old = self.stamp
        self.stamp, scopes, *_ = tickets.approval(*tickets.read_plan(self.path))
        self.plan["freigabe"]["stand"] = self.stamp
        self.plan["pruefung"]["01"]["stand"] = scopes["01"]
        self.store(self.path, self.plan)
        self.ticket.write_text(self.text.replace(old, self.stamp).replace("by: None", "by: 02"), encoding="utf-8")
        dep = self.ticket.with_name("02-detail.md")
        text = dep.read_text(encoding="utf-8").replace(old, self.stamp)
        dep.write_text(text, encoding="utf-8")
        self.prepare()
        self.snapshot["kommentare"]["02"] = []
        self.store(self.receipt, self.example())
        self.manual()
        target = "b"*40
        proof = (text.replace("ready-for-agent", "resolved").replace("[ ]", "[x]") +
                 f"\n## Comments\n{NOTE}### Abschlussbeleg\n- Stand: {'c'*40}..{target}\n"
                 "- Kriterium 1: bestanden | Probe Leere Liste sichtbar\n" +
                 f"- Gegenprobe E1: bestanden | Stand {target} | Probe Clientroute leere Liste bestanden\n" +
                 "".join(f"- Votum {a}: bestätigt | Aussteller Team {a} | Quelle {a}.md | Stand {target}\n"
                         for a in (*tickets.AXES, "App")))
        dep.write_text(proof, encoding="utf-8")
        self.manual()
        previous = {"02": dict(lokal=tickets.digest(proof), originale="bestätigt")}
        self.store(self.receipt, self.example(previous))
        self.manual("uebergabe_pruefen")
        self.manual(git=["\n"+HEAD+"\n", subprocess.CalledProcessError(1, "git")])
        dep.write_text(proof.replace("Probe Leere", "Probe Andere"), encoding="utf-8")
        self.manual()
