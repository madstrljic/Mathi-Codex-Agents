"""Reine Laborfälle mit lokalen, synthetischen Git-Commits. Keine Actions und kein Projektprogramm."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from setups.entwicklung.tools import lieferstand, tickets


class LieferstandTest(unittest.TestCase):
    def git(self, *args, data=None):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        return subprocess.run(
            ["git", "-c", "user.name=Labor", "-c", "user.email=labor@example.invalid",
             "-c", "init.templateDir=", *args],
            cwd=self.root, env=env, input=data, capture_output=True, check=True,
        ).stdout.decode().strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "Labor")
        return self.git("rev-parse", "HEAD")

    def delivery(self, joint=False, index=None, ids=("TEXT", "ABRUF"), notes=""):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        self.feature = self.root / ".scratch/export"
        self.issue = self.feature / "issues/01-text.md"
        self.issue.parent.mkdir(parents=True)
        self.claimed = (f"# 01: Export\n**Status:** claimed\n**Blocked by:** None\nAnforderungen: {', '.join(ids)}\n"
                        "- [ ] Text lesbar\n" + notes)
        self.issue.write_text(self.claimed)
        if joint:
            self.other = self.feature / "issues/02-text.md"
            self.other.write_text(self.claimed.replace("01:", "02:"))
        self.index = self.root / "architektur/wirkung.json"
        if index == "removed":
            self.index.parent.mkdir()
            self.index.write_text("{}")
        (self.root / "alt").write_text("Inhalt")
        self.base = self.commit()
        (self.root / "alt").rename(self.root / "umzug")
        (self.root / "neu").write_text("Export")
        self.index.unlink(missing_ok=True)
        if index == "new":
            self.index.parent.mkdir()
            self.index.write_text("{}")
        self.target = self.commit()
        self.source = self.feature / "abnahme.md"
        self.source.write_text("Testvoten")
        self.path = self.source.relative_to(self.root).as_posix()
        self.closed = (self.issue.read_text().replace("claimed", "resolved").replace("[ ]", "[x]", 1)
                       + ("" if notes else "\n## Comments\n") + "\n### Abschlussbeleg\n"
                       + f"- Stand: {self.base}..{self.target}\n- Kriterium 1: bestanden | Probe Export OK\n"
                       + "".join(f"- Votum {a}: bestanden | Aussteller Labor | Quelle {self.path} | "
                                 f"Stand {self.target}\n" for a in tickets.AXES))
        self.issue.write_text(self.closed)
        if joint:
            (self.feature / "abnahme2.md").write_text("Weitere Laborvoten")
            self.other.write_text(self.closed.replace("01:", "02:").replace("abnahme.md", "abnahme2.md"))
        (self.feature / "aenderung.md").write_text("Lieferbericht")
        self.head = self.commit()
        self.gate = {
            "basis": self.base, "ziel": self.target, "pfade": ["neu", "umzug", "alt"],
            "anforderungen": list(ids), "gesichtet_von": "Laborleitung",
            "originale": [self.path],
            "ci": [{"name": "Export", "stand": self.target, "status": "bestanden", "beleg": "Lauf 3"}],
        }
        if index:
            self.gate["pfade"].append("architektur/wirkung.json")

    def ticket(self):
        items, errors = tickets.load(self.feature)
        self.assertEqual(errors + tickets.check(items)[0] + tickets.github_findings(items), [])
        items[1]["anforderungen"] = self.gate["anforderungen"][::-1]
        return items[1]

    def check(self, **changes):
        return lieferstand.pruefen(self.feature, "01", self.ticket(), self.gate | changes)

    def replay(self, commit, **changes):
        return lieferstand.historisch(self.feature, self.ticket(), self.gate | changes, commit)

    def test_formal_complete_no_side_effects(self):
        self.delivery()
        self.assertEqual(self.check(), [])
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)

    def test_joint_receipt(self):
        self.delivery(joint=True)
        self.assertEqual(self.check(), [])
        self.other.write_text(self.other.read_text().replace("lesbar", "verändert"), encoding="utf-8")
        self.commit()
        self.assertTrue(self.check())

    def test_receipt_leaves_internal_checkboxes_unchanged(self):
        self.delivery(notes="## comments zur Übergabe\n- [ ] Interne Notiz\n")
        self.assertEqual(self.check(), [])
        self.issue.write_text(self.closed.replace("[ ] Interne", "[x] Interne"))
        self.commit()
        self.assertTrue(self.check())

    def test_joint_receipt_at_different_target(self):
        self.delivery(joint=True)
        self.assertEqual(self.check(), [])
        self.other.write_text(self.other.read_text().replace(self.target, self.head))
        self.commit()
        self.assertTrue(self.check())

    def test_historical_delivery_rechecks_diff_and_receipt_commit(self):
        self.delivery()
        (self.root / "neu").write_text("Folgeauftrag")
        later = self.commit()
        (self.root / "neu").write_text("Noch in Arbeit")
        self.assertEqual(self.replay(self.head), (self.head, []))
        with self.subTest("Lieferdiff verkürzt"):
            self.assertTrue(self.replay(self.head, pfade=["neu"])[1])
        with self.subTest("Fremde Lieferung im Quittungsstand"):
            self.assertTrue(self.replay(later)[1])
        with self.subTest("Neue Quittung trotz ungeprüfter Änderung"):
            self.assertTrue(self.replay(None)[1])

    def test_historical_ticket_and_original_match_index_and_worktree(self):
        self.delivery()
        self.issue.write_text(self.closed.replace("lesbar", "eindeutig"))
        with self.subTest("aktuelles Ticket weicht ab"):
            self.assertTrue(self.replay(self.head)[1])
        self.issue.write_text(self.closed)
        self.source.write_text("ersetzt")
        self.git("add", self.path)
        self.source.write_text("Testvoten")
        with self.subTest("abweichendes Original im Index"):
            self.assertTrue(self.replay(self.head)[1])
        self.git("add", self.path)
        self.assertEqual(self.replay(self.head), (self.head, []))

    def test_historical_merge_and_temporary_replacement(self):
        self.delivery()
        # Der Merge integriert den Beleg unverändert über den zweiten Elterncommit.
        merge = self.git("commit-tree", "HEAD^{tree}", "-p", self.base, "-p", self.head, "-m", "Integration")
        self.git("reset", "--soft", merge)
        self.assertEqual(self.replay(self.head), (self.head, []))
        self.source.write_text("ersetzt")
        self.commit()
        self.source.write_text("Testvoten")
        self.commit()
        self.assertTrue(self.replay(self.head)[1])

    def test_receipt_must_not_remove_record(self):
        self.delivery()
        (self.feature / "aenderung.md").unlink()
        self.commit()
        self.assertTrue(self.check())

    def test_receipt_cannot_exempt_pr_draft_as_original(self):
        self.delivery()
        draft = self.feature / "pr.md"
        draft.write_text("Veröffentlichungsentwurf", encoding="utf-8")
        # Die anderen Achsen behalten ihr Original.
        path = draft.relative_to(self.root).as_posix()
        self.issue.write_text(self.closed.replace(self.path, path, 1))
        self.commit()
        self.assertTrue(self.check(originale=[self.path, path]))

    def test_impact_evidence_without_register(self):
        self.delivery()
        for stale in (dict(zustandswirkung=dict(B=self.base, I=self.head, ids=["FREMD"])),
                      dict(zustandsbelege={"alte Meldung": {"stand": self.head}})):
            with self.subTest(stale=stale):
                self.assertTrue(self.check(**stale))

    def test_blank_original(self):
        self.delivery()
        self.source.write_bytes(b" \r\n\t")
        stand = self.commit()
        with self.subTest("Erstabnahme"):
            self.assertTrue(self.check())
        with self.subTest("Historie"):
            self.assertTrue(self.replay(stand)[1])

    def test_impact_requires_same_side_dependencies_and_architect(self):
        self.delivery()
        b = dict(commit=self.base, requirements={"TEXT": {}}, gaps=[])
        i = dict(commit=self.target, requirements={"ABRUF": {"owner": "Leser"}}, gaps=[])
        report = dict(B=b, I=i, diff=self.gate["pfade"])
        self.assertEqual(self.check(wirkung=report), [])
        for invalid in (None, {"requires": ["TEXT"]}):
            with self.subTest(invalid=invalid):
                bad = i | {"requirements": {"ABRUF": invalid}}
                self.assertTrue(self.check(wirkung=report | {"I": bad}, lueckenbeleg="Gesichtet"))
        waived = self.closed.split("- Votum Architektur:")[0] + "- Votum Architektur: entfaellt | Grund Nur lokal\n"
        self.issue.write_text(waived)
        self.commit()
        self.assertEqual(self.check(), [])
        self.assertTrue(self.check(wirkung=report))

    def test_removed_index_also_requires_report(self):
        self.delivery(index="removed")
        self.assertTrue(self.check())

    def test_new_index_requires_report(self):
        self.delivery(index="new")
        self.assertTrue(self.check())
        b = {"commit": self.base, "requirements": {}, "gaps": ["Index fehlt"]}
        i = {"commit": self.target, "requirements": {"TEXT": {}, "ABRUF": {}}, "gaps": []}
        report = {"B": b, "I": i, "diff": self.gate["pfade"]}
        note = "Export an Basis ohne Index anhand der Altprobe und beider Kriterien abgeglichen"
        self.assertTrue(self.check(wirkung=report))
        self.assertEqual(self.check(wirkung=report, lueckenbeleg=note), [])
        for variant in ({"diff": ["neu"]}, {"B": b | {"commit": self.head}},
                        {"I": i | {"commit": self.head}}, {"I": i | {"gaps": {"total": 0}}},
                        {"B": b | {"requirements": {"FREMD": {}}}}, {"I": i | {"requirements": []}}):
            with self.subTest(variant=variant):
                self.assertTrue(self.check(wirkung=report | variant, lueckenbeleg=note))

    def test_reverse_search_requires_evidence_for_missing_consumer_on_either_tree(self):
        self.delivery()
        report = {"B": {"commit": self.base, "requirements": {"TEXT": {}}, "files": {}, "gaps": []},
                  "I": {"commit": self.target, "requirements": {"ABRUF": {}}, "files": {"umzug": []}, "gaps": []},
                  "diff": self.gate["pfade"]}
        query = {"woerter": ["Inhalt"], "unter": ["alt", "umzug", "neu"]}
        result = lieferstand.quersuche(self.root, report, **query)
        self.assertEqual(result["B"]["offen"], ["alt"])
        self.assertEqual(result["I"]["offen"], ["umzug"])
        self.assertTrue(self.check(wirkung=report, suche=query))
        query["belege"] = {"B": {"alt": "Verbraucher am Altpfad im Test geprüft"}}
        self.assertTrue(self.check(wirkung=report, suche=query))
        report["I"]["files"]["umzug"] = ["ABRUF"]
        self.assertEqual(self.check(wirkung=report, suche=query), [])
        for bad in ({"unter": ["../extern"]}, {"woerter": ["Fehlt"]}, {"woerter": ["a\nb"]}):
            self.assertTrue(self.check(wirkung=report, suche=query | bad))

        # Das verkürzte Ticket und beide requirements stimmen überein. Die Datei belegt die zweite ID.
        self.delivery(ids=("TEXT",))
        report["B"]["commit"], report["I"]["commit"] = self.base, self.target
        report["I"]["requirements"] = {"TEXT": {}}
        self.assertIn("ABRUF", " ".join(self.check(wirkung=report, suche=query, lueckenbeleg="Gesichtet")))
        with self.assertRaisesRegex(ValueError, "ABRUF"):
            lieferstand.quersuche(self.root, report, woerter=query["woerter"], unter=query["unter"])

    def test_file_and_symbol_bindings_must_match_their_own_side(self):
        self.delivery()
        b = dict(commit=self.base, requirements={"TEXT": {}}, files={"alt": ["TEXT"]}, gaps=[])
        i = dict(commit=self.target, requirements={"ABRUF": {}}, symbols={"neu#lesen": {"ids": ["ABRUF"]}},
                 files={"umzug": []}, gaps=["umzug ohne Zuordnung"])
        report = dict(B=b, I=i, diff=self.gate["pfade"])
        note = "Umzug am Original gesichtet"
        self.assertEqual(self.check(wirkung=report, lueckenbeleg=note), [])
        for side, field, value in (("B", "files", {"alt": ["TEXT", "ABRUF"]}),
                                   ("I", "symbols", {"neu#lesen": {"ids": ["ABRUF", "TEXT"]}}),
                                   ("I", "symbols", {"neu#lesen": {"ids": "ABRUF"}}),
                                   ("B", "files", {"alt": "TEXT"}), ("B", "files", []),
                                   ("I", "symbols", {"neu#lesen": []})):
            with self.subTest(side=side, field=field, value=value):
                bad = report | {side: report[side] | {field: value}}
                self.assertTrue(self.check(wirkung=bad, lueckenbeleg=note))

    def test_optional_report_checked_without_index(self):
        self.delivery()
        b = {"commit": self.base, "requirements": {"TEXT": {}}, "gaps": []}
        i = {"commit": self.target, "requirements": {"ABRUF": {}}, "gaps": []}
        report = {"B": b, "I": i, "diff": self.gate["pfade"]}
        self.assertEqual(self.check(wirkung=report), [])
        self.assertTrue(self.check(wirkung=report | {"I": i | {"requirements": {}}}))
        self.assertTrue(self.check(wirkung=report | {"I": i | {"gaps": ["Bindung fehlt"]}}))

    def test_impact_empty_mapping_is_a_gap_even_if_omitted(self):
        self.delivery()
        b = dict(commit=self.base, requirements={"TEXT": {}}, gaps=[])
        i = dict(commit=self.target, requirements={"ABRUF": {}}, gaps=[])
        for missing in (dict(files={"neu": []}), dict(symbols={"neu#lesen": {"ids": []}})):
            with self.subTest(missing=missing):
                report = dict(B=b, I=i | missing, diff=self.gate["pfade"])
                self.assertEqual(self.check(wirkung=report, lueckenbeleg="Datei manuell geprüft"), [])
                self.assertTrue(self.check(wirkung=report))

    def test_placeholder_is_no_delivery_evidence(self):
        self.delivery()
        for change in ({"gesichtet_von": "<Name>"}, {"ci": [self.gate["ci"][0] | {"beleg": "<Lauf>"}]}):
            with self.subTest(change=change):
                self.assertTrue(self.check(**change))

    def test_scope_and_ci(self):
        self.delivery()
        job = self.gate["ci"][0]
        for change in ({"pfade": ["neu", "umzug"]}, {"pfade": ["alt", "umzug", "neu", "mehr"]},
                       {"anforderungen": ["TEXT"]}, {"anforderungen": ["TEXT", "ABRUF", "TEXT"]},
                       {"gesichtet_von": "offen"}, {"originale": []}, {"originale": ["andere.md"]},
                       {"ci": []}, {"ci": [job, job]}, {"ci": [job, job | {"name": "Export "}]},
                       {"ci": [job | {"stand": self.head}]},
                       {"ci": [job | {"beleg": ""}]}, {"ci": [job | {"status": "offen"}]},
                       {"ci": [job, job | {"name": "Sonstige", "status": "rot"}]}):
            with self.subTest(change=change):
                self.assertTrue(self.check(**change))

    def test_short_vote(self):
        self.delivery()
        self.issue.write_text(self.closed.replace("Stand " + self.target, "Stand " + self.target[:10]))
        self.commit()
        self.assertTrue(self.check())

    def test_short_range_and_conflicting_sources(self):
        self.delivery()
        self.issue.write_text(self.closed.replace(self.base, self.base[:9]))
        self.commit()
        self.assertTrue(self.check(basis=self.base[:9]))
        self.issue.write_text(self.closed.replace(" | Quelle ", " | Quelle fehlt.md | Quelle "))
        self.commit()
        items, _ = tickets.load(self.feature)
        self.assertIn("Votum Standards", " ".join(tickets.check(items)[0]))

    def test_unrelated_base_and_unknown_target(self):
        self.delivery()
        foreign = self.git("commit-tree", "HEAD^{tree}", "-m", "anderer Ursprung")
        self.issue.write_text(self.closed.replace(self.base, foreign))
        self.commit()
        self.assertTrue(self.check(basis=foreign))
        self.issue.write_text(self.closed.replace(self.target, "a" * 40))
        self.commit()
        self.assertTrue(self.check(ziel="a" * 40))

    def test_changed_contract_even_in_comments_or_scratch(self):
        self.delivery()
        for text in (self.closed.replace("lesbar", "geteilt"), self.closed + "## Neues Soll\nMehr\n"):
            self.issue.write_text(text)
            self.commit()
            self.assertTrue(self.check())
        self.issue.write_text(self.closed)
        (self.feature / "spec.md").write_text("Nachtrag")
        self.commit()
        self.assertTrue(self.check())

    def test_missing_original_or_link_in_git(self):
        self.delivery()
        self.source.unlink()
        self.commit()
        self.assertTrue(self.check())
        # Auch ohne Symlink-Recht einen regulären Checkout eines Git-Links simulieren.
        self.git("config", "core.symlinks", "false")
        blob = self.git("hash-object", "-w", "--stdin", data=b"../../neu")
        self.git("update-index", "--add", "--cacheinfo", f"120000,{blob},{self.path}")
        self.git("commit", "-qm", "Git-Link")
        self.source.write_bytes(b"../../neu")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertTrue(self.check())

    def test_unsafe_path_even_if_names_agree(self):
        self.delivery()
        for path in ("../neu", "X:/privat", "a\\b", "/tmp/file", ":(glob)**", ".scratch/export/../neu"):
            self.issue.write_text(self.closed.replace(self.path, path))
            self.commit()
            self.assertTrue(self.check(originale=[path]))

    def test_untracked_unstaged_staged_committed_and_reverted(self):
        self.delivery()
        product = self.root / "neu"
        extra = self.root / "andere Datei"
        extra.write_text("untracked")
        self.assertTrue(self.check())
        extra.unlink()
        product.write_text("anders")
        self.assertTrue(self.check())
        self.git("add", "neu")
        self.assertTrue(self.check())
        self.git("commit", "-qm", "später")
        self.assertTrue(self.check())
        product.write_text("Export")
        self.commit()
        self.assertTrue(self.check())

    def test_hidden_local_change(self):
        self.delivery()
        self.git("update-index", "--assume-unchanged", "neu")
        (self.root / "neu").write_text("versteckt")
        self.assertTrue(self.check())
