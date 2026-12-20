"""Lokale Lieferprüfung mit echten Git-Ständen und Zustands-CLI, ohne Produktcode."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from setups.entwicklung.tools import github_abgleich, lieferstand, tickets


TOOL = Path(__file__).resolve().parents[1] / "setups/architektur/tools/zustandswirkung.py"
INDEX = "architektur/wirkung.json"
STATES = "architektur/zustaende.json"


class LieferzustandTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Labor", "-c", "user.email=probe@example.invalid",
             "-c", "core.autocrlf=false", *args], cwd=self.root, env=self.env).decode().strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "Labor")
        return self.git("rev-parse", "HEAD")

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def delivery(self, mode="normal"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        self.git("init", "--quiet", "--template=")
        self.feature = self.root / ".scratch/kauf"
        issue = ".scratch/kauf/issues/01-preis.md"
        original = ".scratch/kauf/architektur.md"
        owners = {"PREIS": "katalog", "RABATT": "katalog", "SUMME": "kasse", "SICHT": "web"}
        ids = list(owners)
        if mode == "kurz":
            ids.remove("SICHT")
        claimed = ("# 01: Preis\nStatus: claimed\nBlocked by: None\nAnforderungen: " + ", ".join(ids)
                   + "\nWhat to build: Preis berechnen\n- [ ] Preis mit Rabatt anzeigen\n")
        self.write(issue, claimed)
        reqs = {rid: dict(owner=area, ref=f"architektur/{rid}.md", requires=[])
                for rid, area in owners.items()}
        files = {"preis.txt": ["PREIS", "RABATT"], "summe.txt": ["SUMME"], "anzeige.txt": ["SICHT"]}
        index = dict(version=1, parents={"shop": None, "katalog": "shop", "kasse": "shop", "web": "shop"},
                     requirements=reqs, symbols={}, files=files)
        states = dict(version=1, objects={
            "Angebot": dict(owner="katalog", writers=["PREIS"], guards=["RABATT"], readers=["SUMME"]),
            "Rechnung": dict(owner="kasse", writers=["SUMME"], guards=[], readers=["SICHT"])})
        for rid, row in reqs.items():
            self.write(row["ref"], f"# {rid}\n")
        for path in index["files"]:
            self.write(path, "alt")
        if mode == "cli":
            self.write("regel.ts", "export const grenze = 3;\n")
            index["symbols"]["regel.ts#grenze"] = ["RABATT"]
            self.catalog = self.root / ".agentenkatalog"
            for path in (TOOL, github_abgleich.__file__, lieferstand.__file__, tickets.__file__):
                copy = self.catalog / Path(path).resolve(strict=True).relative_to(TOOL.parents[3])
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, copy)
            for path in ("zustandswirkung.py", "setups/architektur/tools/zustandswirkung.py", "json.py"):
                self.write(path, "from pathlib import Path\nPath('ausgefuehrt').touch()\n")
        if mode == "historisch":
            files["alt.py"] = ["PREIS", "SUMME"]
            files["neu.py"] = ["PREIS"]
            self.write("README.md", "Start alt")
        self.write(INDEX, index)
        if mode != "erst":
            self.write(STATES, states)
        self.base = self.commit()
        self.write("preis.txt", "neu")
        if mode == "historisch":
            archive = "architektur/alt.md"
            files[archive] = files.pop("alt.py")
            files["README.md"] = ["SUMME", "PREIS"]
            self.write(archive, f"{self.base}\n| alt.py | Bestand | PREIS, SUMME |\n| neu.py | lokal | PREIS |")
            self.write("README.md", "Start neu")
            self.write("neu.py", "print(3)")
            self.write(INDEX, index)
        if mode == "leser":
            states["objects"]["Angebot"]["readers"].append("SICHT")
        if mode == "entfall":
            states["objects"]["Rechnung"]["readers"] = []
            self.write(".scratch/kauf/aenderung.md", "Sicht entfällt")
        if mode == "fehler":
            states["objects"]["Angebot"]["guards"] = ["UNBEKANNT"]
        if mode == "ungebunden":
            self.write("verbraucher.txt", "unbekannt")
        if mode == "weg":
            (self.root / STATES).unlink()
        else:
            self.write(STATES, states)
        self.target = self.commit()
        self.write(original, "Testvotum Architektur")
        self.write(issue, claimed.replace("claimed", "resolved").replace("[ ]", "[x]")
                   + f"\n## Comments\n\n### Abschlussbeleg\n- Stand: {self.base}..{self.target}\n"
                   + "- Kriterium 1: bestanden | Probe Preis mit Rabatt\n"
                   + "".join(f"- Votum {a}: bestanden | Aussteller Labor {a} | Quelle {original} | "
                             f"Stand {self.target}\n" for a in tickets.AXES))
        self.head = self.commit()
        self.ticket = github_abgleich.local(self.feature)[1]
        paths = self.git("diff", "--name-only", self.base, self.target).splitlines()
        proc = subprocess.run([sys.executable, "-I", "-B", TOOL, self.base, self.target],
                              cwd=self.root, env=self.env, capture_output=True, timeout=30)
        self.report = json.loads(proc.stdout)
        self.assertEqual(proc.returncode, int(bool(self.report["gaps"])))
        # Der simulierte Codebericht kennt die fachliche Kette bis zur Anzeige noch nicht.
        view = dict(requirements={"PREIS": {}, "RABATT": {}}, gaps=[])
        self.gate = dict(basis=self.base, ziel=self.target, pfade=paths, anforderungen=ids,
                         originale=[original], gesichtet_von="Leitung",
                         ci=[dict(name="Preis", stand=self.target, status="bestanden", beleg="Lauf 3")],
                         wirkung=dict(B=dict(view, commit=self.base), I=dict(view, commit=self.target), diff=paths),
                         zustandswirkung=self.report)
        self.notes = {g: dict(stand=f"{self.base}..{self.target}", pruefer="Labor Architektur",
                              mandat="Architektur Kasse", original=original,
                              begruendung=f"Einzelprüfung am Original zu {g}") for g in self.report["gaps"]}

    def check(self, **changes):
        return lieferstand.pruefen(self.feature, "01", self.ticket, self.gate | changes)

    def repairs(self):
        self.delivery("historisch")
        self.assertEqual(len(self.report["gaps"]), 5)
        self.assertEqual(self.report["gaps"], self.report["reviewable"])
        self.assertEqual({r["kind"] for r in self.report["repairs"].values()}, {"absent", "added", "document"})
        self.assertTrue(self.check(zustandsbelege=self.notes, lueckenbeleg="Global anerkannt"))
        self.gate["zustandsbelege"] = {}
        self.gate["lueckenbeleg"] = "Prüfung der Aufrufer im Labor"
        for data in (self.gate["wirkung"]["B"], self.gate["wirkung"]["I"]):
            data["requirements"] = {"PREIS": {"owner": "katalog"}, "SUMME": {"owner": "kasse"}}
        self.gate["wirkung"]["B"].update(files={"README.md": [], "alt.py": ["SUMME", "PREIS"]},
                                          gaps=["alt.py Datei fehlt", "neu.py Datei fehlt"])
        self.gate["wirkung"]["I"].update(files={"README.md": ["PREIS", "SUMME"], "neu.py": ["PREIS"]})
        issue = self.ticket["path"]
        self.records = {}
        self.links = {}
        for path, repair in self.report["repairs"].items():
            for rid, area in repair["owners"].items():
                if area not in self.records:
                    source = f".scratch/kauf/{area}.json"
                    self.gate["originale"].append(source)
                    self.links[area] = dict(pfad=source)
                    self.records[area] = dict(stand=f"{self.base}..{self.target}", bereich=area,
                        pruefer=f"Labor {area}", mandat=f"{area} laut Karte", urteil="bestätigt",
                        einwaende=[], auflagen=[], befunde={})
                    self.write(issue, issue.read_text(encoding="utf-8") +
                               f"- Votum Altbindung.{area}: bestanden | Aussteller Labor {area} | Quelle {source} | "
                               f"Stand {self.target}\n")
                item = dict(B=repair["B"], I=repair["I"], history=repair["history"],
                            alt=f"{rid} alter Einstieg geprüft", neu=f"{rid} aktueller Prüfweg",
                            verbraucherB={"summe.txt": "Frühere Summe im ersten Absatz"},
                            verbraucherI={"summe.txt": "Summe bleibt lesbar"},
                            gegenprobe="Nullpreis ergab Summe null", begruendung=f"Bindung {path} geklärt",
                            pruefpfad="summe.txt" if area == "kasse" else "preis.txt", urteil="bestätigt")
                if path == "neu.py":
                    item["herkunft"] = "Erst am Ziel entworfene Berechnung"
                self.records[area]["befunde"].setdefault(path, {})[rid] = item
            for gap, ids in repair["gaps"].items():
                self.gate["zustandsbelege"][gap] = dict(stand=f"{self.base}..{self.target}",
                    originale={repair["owners"][rid]: self.links[repair["owners"][rid]] for rid in ids})
        self.write_records()

    def write_records(self):
        for area, source in self.links.items():
            source["sha256"] = tickets.digest(self.records[area])
            self.write(source["pfad"], self.records[area])
        self.head = self.commit()
        self.ticket = github_abgleich.local(self.feature)[1]

    def test_exact_owner_originals_and_history(self):
        self.repairs()
        self.assertEqual(self.check(), [])
        self.assertEqual(lieferstand.historisch(self.feature, self.ticket, self.gate, self.head), (self.head, []))
        code = deepcopy(self.gate["wirkung"])
        code["I"]["files"]["README.md"] = ["SUMME"]
        self.assertIn("Codebericht", self.check(wirkung=code)[0])
        for path in ("alt.py", "neu.py"):
            code = deepcopy(self.gate["wirkung"])
            code["B"]["files"][path] = ["SUMME"]
            self.assertIn("Codebericht", self.check(wirkung=code)[0])
        code = deepcopy(self.gate["wirkung"])
        del code["B"]["requirements"]["SUMME"]["owner"]
        self.assertIn("Codebericht", self.check(wirkung=code)[0])
        notes = self.gate["zustandsbelege"]
        key = next(g for g in notes if "README" in g)
        for change in [{g: n for g, n in notes.items() if g != key},
                       notes | {key: dict(notes[key], originale={"kasse": self.links["kasse"]})},
                       notes | {key: dict(notes[key], stand=self.target)}]:
            self.assertTrue(self.check(zustandsbelege=change))
        self.links["kasse"]["sha256"] = "0" * 64
        self.assertTrue(self.check())

    def test_missing_stale_contradictory_or_unbound_original_blocks(self):
        self.repairs()
        self.assertEqual(self.check(), [])
        valid = deepcopy(self.records)
        for path, change in [(None, {"stand": self.target}), (None, {"einwaende": ["E1"]}),
                             (None, {"auflagen": ["A1"]}), (None, {"bereich": "kasse"}),
                             (None, {"pruefer": "Labor kasse"}), (None, {"mandat": "offen"}),
                             (None, {"urteil": "Veto"}), ("alt.py", {"urteil": "nein"}),
                             ("alt.py", {"pruefpfad": "architektur/alt.md"}),
                             ("alt.py", {"gegenprobe": "Endkontrolle fehlgeschlagen"}),
                             ("README.md", {"gegenprobe": "Probe Rabatt nicht bestanden"}),
                             ("README.md", {"gegenprobe": "Preisprobe failed"}),
                             ("neu.py", {"herkunft": ""}), ("neu.py", {"I": sha256(b"alt").hexdigest()}),
                             ("README.md", {"verbraucherB": {"summe.txt": "Einwand zum Altleser offen"}}),
                             ("README.md", {"verbraucherB": {}}), ("README.md", {"alt": "offen"}),
                             ("README.md", {"verbraucherI": {"fehlt": "Angeblicher Fund"}}),
                             ("README.md", {"B": None}), ("README.md", None)]:
            with self.subTest(path=path, change=change):
                self.records = deepcopy(valid)
                record = self.records["katalog"]
                if change is None:
                    del record["befunde"][path]
                elif path is None:
                    record.update(change)
                else:
                    record["befunde"][path]["PREIS"].update(change)
                self.write_records()
                self.assertTrue(self.check())

    def test_owner_record_cannot_replace_standards_vote(self):
        self.repairs()
        issue = self.ticket["path"]
        text = issue.read_text(encoding="utf-8")
        self.write(issue, text.replace("Labor Standards | Quelle .scratch/kauf/architektur.md",
                                       "Labor Standards | Quelle .scratch/kauf/katalog.json"))
        self.write_records()
        self.assertIn("Schlussurteil", self.check()[0])
        errors = lieferstand.historisch(self.feature, self.ticket, self.gate, self.head)[1]
        self.assertIn("Schlussurteil", errors[0])

    def test_verified_register_explains_only_its_own_code_gap(self):
        self.delivery("leser")
        for side in ("B", "I"):
            self.gate["wirkung"][side]["gaps"] = [STATES + " ohne Zuordnung"]
        self.assertIn(STATES, self.gate["pfade"])
        self.assertEqual(self.check(), [])
        self.assertTrue(self.check(zustandswirkung=None))
        self.gate["wirkung"]["I"]["gaps"].append("preis.txt ohne Zuordnung")
        self.assertTrue(self.check())

    def test_complete_delivery_and_independent_ci(self):
        self.delivery()
        self.assertEqual(self.report["gaps"], [])
        self.assertCountEqual(self.report["ids"], ["PREIS", "RABATT", "SUMME", "SICHT"])
        self.assertCountEqual(self.report["states"], ["Angebot", "Rechnung"])
        self.assertCountEqual(self.report["owners"], ["katalog", "kasse", "web", "shop"])
        self.assertIn("anzeige.txt", self.report["files"])
        self.assertEqual(self.check(), [])
        self.assertEqual(lieferstand.historisch(self.feature, self.ticket, self.gate, self.head), (self.head, []))
        for field in ("wirkung", "zustandswirkung"):
            shortened = self.gate.copy()
            del shortened[field]
            with self.subTest(field=field):
                self.assertTrue(lieferstand.historisch(self.feature, self.ticket, shortened, self.head)[1])
        self.assertIn("CI", self.check(ci=[])[0])
        self.assertTrue(self.check(wirkung=None))
        self.ticket["proof"][2][-1] = ("Votum Architektur", "entfällt", "Nur lokal", "-")
        self.assertIn("Architekturvotum", self.check()[0])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_recomputed_not_just_consistent_with_submitted_ids(self):
        self.delivery()
        for key in ("ids", "states", "owners", "files", "changed", "effects"):
            with self.subTest(key=key):
                cut = self.report | {key: self.report[key][:-1]}
                self.assertIn("Zustandswirkung", self.check(zustandswirkung=cut, lueckenbeleg="Gesichtet")[0])
        for key in ("B", "I"):
            self.assertIn("Stand", self.check(zustandswirkung=self.report | {key: self.head})[0])
        del self.gate["zustandswirkung"]
        self.assertIn("Zustandswirkung", self.check()[0])
        self.delivery("kurz")
        self.assertIn("SICHT", self.check(lueckenbeleg="Alle gesichtet")[0])

    def test_only_exact_individual_notes_from_architecture(self):
        self.delivery("entfall")
        self.assertEqual(len(self.notes), 2)
        self.assertIn("SICHT", self.report["ids"])
        self.assertTrue(self.check(lueckenbeleg="Alle gesichtet"))
        key, other = self.notes
        self.assertTrue(self.check(zustandsbelege={key: self.notes[key]}))
        for change in (dict(stand=self.target), dict(pruefer="Labor Spec"), dict(original="andere.md"),
                       dict(begruendung="offen"), dict(mandat="")):
            with self.subTest(change=change):
                notes = self.notes | {other: self.notes[other] | change}
                self.assertIn("Einzelbeleg", self.check(zustandsbelege=notes)[0])
        self.assertEqual(self.check(zustandsbelege=self.notes), [])

    def test_first_index_requires_specific_review(self):
        self.delivery("erst")
        self.assertTrue(self.notes)
        self.assertTrue(self.check())
        self.assertEqual(self.check(zustandsbelege=self.notes), [])

    def test_hard_gaps_on_each_tree_cannot_be_waived(self):
        for mode in ("weg", "ungebunden", "fehler"):
            with self.subTest(mode=mode):
                self.delivery(mode)
                self.assertTrue(self.report["gaps"])
                self.assertIn("Zustandswirkung klären", self.check(zustandsbelege=self.notes)[0])
                forged = self.report | {"reviewable": self.report["gaps"]}
                self.assertTrue(self.check(zustandsbelege=self.notes, zustandswirkung=forged))

    def test_installed_cli_symbol_and_no_fallback_to_project(self):
        self.delivery("cli")
        self.assertEqual(len(self.notes), 2)  # Symbolprüfung an B und I.
        marker = "<!-- katalog:labor/shop/kauf/"
        contract = github_abgleich.payload("01", self.ticket | {"status": "ready-for-agent"}, marker, [], "")
        remote = dict(contract, repository_url="https://api.github.com/repos/labor/shop", number=12, id=17,
                      state="open", updated_at="2026-12-12T10:00:00Z", comments=0, labels=[], assignees=[])
        link = dict(number=12, id=17, stand=tickets.digest(remote),
                    inhalt=tickets.digest([contract, self.ticket["plan"], []]))
        data = dict(repository="labor/shop", vollstaendig=True, issues=[remote], bindungen={"01": link},
                    abnahmen={"01": self.gate})

        def cli(code):
            self.write(".git/abruf.json", data)
            cmd = [sys.executable, "-I", "-B", "-X", "utf8", self.catalog / "setups/entwicklung/tools/github_abgleich.py",
                   ".scratch/kauf", ".git/abruf.json", "--repo", "labor/shop"]
            proc = subprocess.run(cmd, cwd=self.root, env=self.env, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, code, proc.stderr + proc.stdout)
            return json.loads(proc.stdout)["tickets"]["01"]

        self.assertIn("Einzelbelege", cli(1)["luecken"][0])
        self.gate["zustandsbelege"] = self.notes
        self.assertEqual(cli(0)["aktion"], "schliessen")
        (self.catalog / "setups/architektur/tools/zustandswirkung.py").unlink()
        self.assertIn("Partnerwerkzeug", cli(1)["luecken"][0])
        self.assertFalse((self.root / "ausgefuehrt").exists())
