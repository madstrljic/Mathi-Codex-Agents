"""Zwei Lieferungen in lokalem Git. Der Issue-Server, Voten und Laufbelege sind simuliert."""

from copy import deepcopy
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from setups.entwicklung.tools.github_abgleich import reconcile


REPO = "labor/preisblatt"


class IssuefolgeTest(unittest.TestCase):
    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        return subprocess.run(
            ["git", "-c", "user.name=Labor", "-c", "user.email=labor@example.invalid",
             "-c", "init.templateDir=", *args],
            cwd=self.root, env=env, check=True, capture_output=True,
        ).stdout.decode().strip()

    def commit(self, title):
        self.git("add", "-A")
        self.git("commit", "-qm", title)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.folder = self.root / ".scratch/preise"
        (self.folder / "issues").mkdir(parents=True)
        self.paths = {}
        for key, name, blocker in (("01", "Preis", "None"), ("02", "Rabatt", "01")):
            path = self.folder / "issues" / f"{key}-{name.lower()}.md"
            path.write_text(f"# {key}: {name}\nStatus: ready-for-agent\nBlocked by: {blocker}\n"
                            f"Anforderungen: P{key}\n**What to build:** {name} im Preisblatt zeigen\n"
                            f"## Kriterien\n- [ ] {name} sichtbar\n", encoding="utf-8")
            self.paths[key] = path
        self.commit("Zwei aufeinander aufbauende Tickets")
        self.snapshot = dict(repository=REPO, vollstaendig=True, issues=[], bindungen={}, abnahmen={})

    def plan(self):
        return reconcile(self.folder, deepcopy(self.snapshot), REPO)

    def expect(self, key, action):
        step = self.plan()["tickets"][key]
        self.assertEqual(step["aktion"], action, step)
        return step

    def acknowledge(self, key, action):
        # Nur die Quittung aus dem erneuten Abruf übernehmen.
        self.snapshot["bindungen"][key] = self.expect(key, action)["quittung"]

    def create(self, key, number):
        issue = dict(**self.expect(key, "anlegen")["payload"], number=number, id=5000 + number,
                     repository_url="https://api.github.com/repos/" + REPO, comments=0, labels=[],
                     assignees=[], updated_at="2026-12-12T10:00:00Z", state="open", state_reason=None)
        self.snapshot["issues"].append(issue)
        self.acknowledge(key, "zuordnen")
        return issue

    def deliver(self, key, issue, product):
        self.expect(key, "uebergabe_pruefen")
        path = self.paths[key]
        claimed = path.read_text(encoding="utf-8").replace("ready-for-agent", "claimed")
        path.write_text(claimed, encoding="utf-8")
        basis = self.commit(f"Übernahme {key}")
        issue.update(self.expect(key, "aktualisieren")["payload"], updated_at=f"2026-12-12T10:{key}:00Z")
        self.acknowledge(key, "rueckmeldung_pruefen")
        self.expect(key, "in_arbeit")

        (self.root / "preisblatt.txt").write_text(product, encoding="utf-8")
        target = self.commit(f"Lieferung {key}")
        proof = f"\n## Comments\n### Abschlussbeleg\n- Stand: {basis}..{target}\n"
        proof += f"- Kriterium 1: bestanden | Probe Preisblatt {key} im Labor geprüft\n"
        originals = []
        for axis in ("Standards", "Spec", "Architektur"):
            source = self.folder / f"{key}-{axis.lower()}.md"
            source.write_text(f"Labor {axis} bestätigt {key} an {target}", encoding="utf-8")
            originals.append(source.relative_to(self.root).as_posix())
            proof += f"- Votum {axis}: bestanden | Aussteller Labor | Quelle {originals[-1]} | Stand {target}\n"
        path.write_text(claimed.replace("claimed", "resolved").replace("[ ]", "[x]") + proof, encoding="utf-8")
        self.commit(f"Abschluss {key}")
        self.snapshot["abnahmen"][key] = dict(
            basis=basis, ziel=target, pfade=["preisblatt.txt"], anforderungen=["P" + key],
            gesichtet_von="Laborleitung", originale=originals,
            ci=[dict(name="Sichtprobe", stand=target, status="bestanden", beleg=f"Laborlauf {key}")],
        )
        self.before_closing = deepcopy(self.snapshot)
        step = self.expect(key, "schliessen")
        proposal = step["payload"]
        self.assertIn("vormerkung", step)
        self.snapshot["vormerkungen"] = {key: step["vormerkung"]}
        held = self.expect(key, "pruefen")
        self.assertNotIn("payload", held)
        self.assertNotIn("quittung", held)
        self.assertEqual((proposal["state"], proposal["state_reason"]), ("closed", "completed"))
        issue.update(proposal, updated_at=f"2026-12-12T10:{key}:30Z")
        pending = self.plan()
        self.assertFalse(pending["abgeschlossen"])
        self.assertEqual(pending["tickets"][key]["aktion"], "abschluss_pruefen", pending)
        if key == "01":
            self.assertEqual(pending["tickets"]["02"]["aktion"], "warten")
        self.snapshot["abnahmen"][key]["gesichtet_von"] = "Andere Person"
        self.expect(key, "konflikt")
        self.snapshot["abnahmen"][key]["gesichtet_von"] = "Laborleitung"
        del self.snapshot["vormerkungen"]
        self.snapshot["bindungen"][key] = pending["tickets"][key]["quittung"]

    def test_pr_draft_outside_clean_proof_tree(self):
        self.deliver("01", self.create("01", 81), "Preis 10 EUR\n")
        self.snapshot["bindungen"]["01"] = self.before_closing["bindungen"]["01"]
        self.snapshot["issues"] = self.before_closing["issues"]
        self.expect("01", "schliessen")
        draft = self.folder / "pr.md"
        draft.write_text("# Entwurf\n", encoding="utf-8")
        self.expect("01", "pruefen")
        checked = self.git("rev-parse", "HEAD")
        self.commit("Versehentlich den Entwurf aufgenommen")
        self.expect("01", "pruefen")
        self.git("switch", "--detach", checked)
        self.expect("01", "schliessen")

    def test_two_deliveries_replay_and_revocation(self):
        self.expect("02", "warten")
        first = self.create("01", 81)
        second = self.create("02", 93)
        self.assertIn("#81", second["body"])
        self.expect("02", "warten")
        self.deliver("01", first, "Preis 10 EUR\n")
        self.expect("01", "abgeschlossen")
        self.deliver("02", second, "Preis 10 EUR\nRabatt 2 EUR\n")
        finished = self.plan()
        self.assertTrue(finished["abgeschlossen"], finished)
        self.assertEqual([s["aktion"] for s in finished["tickets"].values()], ["abgeschlossen"] * 2)
        self.assertEqual(self.plan(), finished)

        def blocked():
            result = self.plan()
            self.assertFalse(result["abgeschlossen"], result)
            for step in result["tickets"].values():
                self.assertIn(step["aktion"], ("konflikt", "pruefen", "warten"), step)
                self.assertNotIn("payload", step)
            self.assertEqual(self.plan(), result)

        job = self.snapshot["abnahmen"]["01"]["ci"][0]
        job["status"] = "rot"
        blocked()
        job["status"] = "bestanden"
        self.assertEqual(self.plan(), finished)
        self.snapshot["zusatz"] = {"01": "Neu auch den Preis je Kilogramm zeigen"}
        blocked()
        del self.snapshot["zusatz"]
        self.assertEqual(self.plan(), finished)
        first.update(state="open", state_reason="reopened", updated_at="2026-12-12T10:03:00Z")
        blocked()
        self.assertEqual(self.git("status", "--porcelain"), "")
