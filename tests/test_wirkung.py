import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "setups/architektur/tools/wirkung.cjs"
TRANSLATION = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n<TS version="2.1" language="es_ES">\n'
               '<context><name>Bus</name><message><source>Bus</source><translation>Autobus</translation>'
               '</message></context>\n</TS>\n')


@unittest.skipUnless(shutil.which("node") and os.environ.get("ARCH_TYPESCRIPT"),
                     "Node und ARCH_TYPESCRIPT für den AST-Test erforderlich")
class WirkungTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git("init", "--quiet")
        self.git("config", "core.hooksPath", str(self.repo / ".git/leere-hooks"))
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgSign", "false")
        self.mapping = {
            "version": 1,
            "parents": {"shop": None, "preise": "shop", "rabatt": "preise", "web": "shop"},
            "requirements": {
                key: {"owner": owner, "ref": f"architektur/{owner}.md", "requires": requires}
                for key, owner, requires in [("V1", "rabatt", ["P1"]), ("P1", "preise", ["Q1"]),
                                             ("Q1", "shop", []), ("W1", "web", ["Q1"])]
            },
            "symbols": {"preis.ts#preis": ["V1"], "preis.ts#liste": ["P1"],
                        "preis.ts#eintragen": ["P1"], "web.ts#anzeige": ["W1"],
                        "web.ts#buchen": ["W1"], "web.ts#pruefen": ["W1"]},
            "files": {"probe.txt": ["V1"]},
        }
        for key, req in self.mapping["requirements"].items():
            self.write(req["ref"], f"# Kriterium {key}\n")
        self.write("probe.txt", "10")
        self.source = ("export const liste = {wert: 0}\n"
                       "export function eintragen(x: number) { liste.wert = x }\n"
                       "export function preis(x: number) { eintragen(x); return x > 10 }\n"
                       "function unberuehrt() { const liste = 123; return liste }\n")
        self.write("preis.ts", self.source)
        self.web = ("import {preis as check, liste} from './preis.js'\n"
                    "export const anzeige = () => liste.wert\n"
                    "function pruefen(x: number) { if (check(x)) return true }\n"
                    "export function buchen() { return pruefen(1) }\n")
        self.write("web.ts", self.web)
        self.base = self.commit()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True,
                              check=True).stdout.decode().strip()

    def write(self, name, data):
        target = self.repo / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_text(data, encoding="utf-8")

    def commit(self):
        self.write("architektur/wirkung.json", json.dumps(self.mapping))
        self.git("add", ".")
        self.git("commit", "-qm", "Stand")
        return self.git("rev-parse", "HEAD")

    def run_tool(self, *args, code=0, **env):
        result = subprocess.run([shutil.which("node"), str(TOOL), *args], cwd=self.repo,
                                capture_output=True, encoding="utf-8", env={**os.environ, **env})
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if args[0] in ("--bindings", "--stellen"):
            self.assertEqual(len(result.stdout.splitlines()), 1)
        return json.loads(result.stdout)

    def analyse(self, target, *query, **kwargs):
        return self.run_tool(self.base, target, *query, **kwargs)

    def pin(self):
        self.mapping["fingerprints"] = self.run_tool("--bindings", self.base)["fingerprints"]
        self.base = self.commit()

    def test_binary_bindings_exceed_one_git_response(self):
        # Ein komprimierbarer Blob unter mehreren Pfaden. Die naive Sammelantwort hätte 258 MiB.
        blob = b"\0\xff" * (1024 * 1024)
        sha = hashlib.sha256(blob).hexdigest()
        oid = subprocess.check_output(["git", "hash-object", "-w", "--stdin"], input=blob,
                                      cwd=self.repo).decode().strip()
        names = [f"assets/modell-{i}.bin" for i in range(129)]
        self.mapping["files"].update({name: ["V1"] for name in names})
        self.write("architektur/wirkung.json", json.dumps(self.mapping))
        self.git("add", "architektur/wirkung.json")
        subprocess.run(["git", "update-index", "--index-info"], cwd=self.repo, check=True,
                       input="".join(f"100644 {oid}\t{name}\n" for name in names).encode())
        self.git("commit", "-qm", "Binärzuordnungen")
        result = self.run_tool("--bindings", self.git("rev-parse", "HEAD"))
        self.assertEqual(result["gaps"], [])
        self.assertEqual({name: result["fingerprints"][name] for name in names},
                         dict.fromkeys(names, sha))

    def test_cpp_diff_with_unchanged_translation_needs_a_file_binding(self):
        src, xml = "src/bus.cpp", "i18n/es.ts"
        self.mapping["files"].update({src: ["V1"], xml: ["W1"]})
        self.write(xml, TRANSLATION)
        self.write(src, "int bus() { return 1; }\n")
        self.base = self.commit()
        self.write(src, "int bus() { return 2; }\n")
        report = self.analyse(self.commit())
        self.assertEqual(report["diff"], [src])
        for side in ["B", "I"]:
            self.assertEqual(report[side]["files"], {src: ["V1"]})
            self.assertNotIn("W1", report[side]["requirements"])
        del self.mapping["files"][xml]
        unbound = self.commit()
        self.assertIn(xml + " ohne Zuordnung", self.run_tool(unbound, unbound, code=1)["I"]["gaps"])

    def test_translation_keeps_its_file_query_diff_and_byte_fingerprint(self):
        path = "texte.ts"
        text = "\ufeff" + TRANSLATION.replace("\n", "")
        self.mapping["files"][path] = ["W1"]
        self.write(path, text)
        self.base = self.commit()
        self.pin()
        self.assertEqual(self.mapping["fingerprints"][path], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(self.analyse(self.base, path)["I"]["files"], {path: ["W1"]})
        self.write(path, text.replace("Autobus", "Autobús"))
        target = self.commit()
        report = self.analyse(target, code=1)
        self.assertEqual(report["diff"], [path])
        for side in ["B", "I"]:
            self.assertEqual(report[side]["files"], {path: ["W1"]})
            self.assertEqual(report[side]["levels"], [["web"], ["shop"]])
        self.assertEqual(report["B"]["gaps"], [])
        self.assertEqual(report["I"]["gaps"], [path + " Fingerabdruck veraltet"])
        self.assertEqual(self.run_tool("--bindings", target, code=1)["gaps"], report["I"]["gaps"])

    def test_translation_cannot_provide_a_symbol_or_module(self):
        self.mapping["files"]["texte.ts"] = ["W1"]
        self.mapping["symbols"]["texte.ts#label"] = ["W1"]
        self.write("texte.ts", TRANSLATION)
        self.write("nutzer.ts", "import {label} from './texte'\n")
        target = self.commit()
        pins = self.run_tool("--bindings", target, code=1)
        self.assertNotIn("texte.ts#label", pins["fingerprints"])
        self.assertEqual(pins["gaps"], ["texte.ts#label Deklaration fehlt"])
        gaps = self.analyse(target, code=1)["I"]["gaps"]
        self.assertIn("texte.ts#label Deklaration fehlt", gaps)
        self.assertIn("nutzer.ts:1 Modul fehlt ./texte", gaps)

    def test_ts_content_decides_per_snapshot_and_unclear_sources_stay_open(self):
        path = "i18n/es.ts"
        self.mapping["files"][path] = ["W1"]
        self.write(path, TRANSLATION)
        self.base = self.commit()
        self.write(path, f"export const data = `{TRANSLATION}`\n")
        report = self.analyse(self.commit())
        self.assertEqual(report["B"]["symbols"], {})
        self.assertIn(path + "#data", report["I"]["symbols"])
        self.write(path, TRANSLATION + "export const data = (")
        self.write("defekt.ts", "export const data = (")
        self.mapping["files"]["defekt.ts"] = ["V1"]
        gaps = self.analyse(self.commit(), code=1)["I"]["gaps"]
        for name in [path, "defekt.ts"]:
            self.assertTrue(any(g.startswith(name + ":") and " Syntax TS" in g for g in gaps), gaps)

    def test_catalog_kept_in_diff_outside_product_graph(self):
        path = ".agentenkatalog/werkzeug.cjs"
        self.write("agentenkatalog.json", "{}")
        self.write(".agentenkatalog/manifest.lock.json", "{}")
        self.write(path, "export function werkzeug() { return 1 }")
        report = self.analyse(self.commit(), code=1)
        self.assertIn(path, report["diff"])
        self.assertIn(path + " ohne Zuordnung", report["I"]["gaps"])
        self.assertNotIn(path + "#werkzeug", report["I"]["seeds"])

    def test_graph_keeps_evidence_after_unrelated_bad_encoding_or_missing_git_object(self):
        (self.repo / "fremd.ts").write_bytes(b"// \xff")
        target = self.commit()
        self.git("update-index", "--add", "--cacheinfo", "100644", "a" * len(target), "fehlt.ts")
        tree = self.git("write-tree", "--missing-ok")
        target = self.git("commit-tree", tree, "-m", "Unvollstaendig")
        report = self.run_tool(target, target, "V1", code=1)
        self.assertEqual(report["B"], report["I"])
        view = report["I"]
        self.assertEqual(view["gaps"], ["fehlt.ts Git-Objekt fehlt", "fremd.ts kein UTF-8"])
        self.assertIn("V1", view["requirements"])
        self.assertIn("preis.ts#preis", view["symbols"])
        self.assertIn("web.ts#anzeige", view["symbols"])
        self.assertTrue(view["edges"])
        self.assertEqual(self.run_tool("--bindings", target)["gaps"], [])

    def test_bad_text_never_supplies_a_symbol_pin_or_substitute_index(self):
        self.pin()
        (self.repo / "preis.ts").write_bytes(self.source.encode() + b"// \xff")
        (self.repo / "architektur/rabatt.md").write_bytes(b"V1 \xff")
        target = self.commit()
        pins = self.run_tool("--bindings", target, code=1)
        self.assertNotIn("preis.ts#preis", pins["fingerprints"])
        self.assertIn("web.ts#anzeige", pins["fingerprints"])
        report = self.analyse(target, "V1", code=1)
        self.assertEqual(report["B"]["gaps"], ["preis.ts#unberuehrt ohne Zuordnung"])
        for gaps in [pins["gaps"], report["I"]["gaps"]]:
            self.assertIn("preis.ts kein UTF-8", gaps)
            self.assertIn("preis.ts#preis Deklaration fehlt", gaps)
            self.assertIn("architektur/rabatt.md kein UTF-8", gaps)
            self.assertIn("architektur/rabatt.md Beleg fehlt für V1", gaps)
        index = self.repo / "architektur/wirkung.json"
        index.write_bytes(index.read_bytes().replace(b"shop", b"shop\xff"))
        self.git("add", "architektur/wirkung.json")
        self.git("commit", "-qm", "Index")
        target = self.git("rev-parse", "HEAD")
        pins = self.run_tool("--bindings", target, code=1)
        self.assertEqual(pins["fingerprints"], {})
        self.assertIn("architektur/wirkung.json kein UTF-8", pins["gaps"])
        self.assertIn("architektur/wirkung.json kein UTF-8", self.analyse(target, code=1)["I"]["gaps"])

    def test_bindings_legacy_exact_bytes_and_no_working_tree_or_unrelated_sources(self):
        self.write("fremd.ts", "broken(")
        (self.repo / "probe.txt").write_bytes(b"\xff\x00\r\n")
        target = self.commit()
        self.write("architektur/wirkung.json", "{}")
        self.write("preis.ts", "throw Error('Keine Projektpakete laden')")
        before = self.git("status", "--porcelain")
        result = self.run_tool("--bindings", target)
        self.assertEqual(set(result), {"commit", "fingerprints", "gaps"})
        self.assertEqual(result["commit"], target)
        self.assertEqual(result["gaps"], [])
        pins = result["fingerprints"]
        self.assertEqual(set(pins), self.mapping["symbols"].keys() | self.mapping["files"].keys())
        self.assertEqual(pins["preis.ts#preis"], hashlib.sha256(self.source.splitlines()[2].encode()).hexdigest())
        self.assertEqual(pins["probe.txt"], hashlib.sha256(b"\xff\x00\r\n").hexdigest())
        self.assertEqual(before, self.git("status", "--porcelain"))
        self.run_tool("--bindings", "HEAD", code=2)
        self.run_tool("--bindings", target, "V1", code=2)

    def test_locations_follow_multi_id_bindings_at_each_commit_only(self):
        key = "preis.ts#preis"
        self.mapping["symbols"][key] = ["V1", "P1"]
        self.mapping["files"]["preis.ts"] = ["Q1"]
        self.write("preis.ts", "\n\n" + self.source.replace("return x > 10 }", "\nreturn x > 10\n}"))
        self.write("unbeteiligt.js", "broken(")
        target = self.commit()
        self.write("preis.ts", "broken(")
        self.write("architektur/wirkung.json", "{}")
        before = self.git("status", "--porcelain")
        result = self.run_tool("--stellen", self.base, target)
        for side, commit, start, end, ids in (("B", self.base, 3, 3, ["V1"]), ("I", target, 5, 7, ["V1", "P1"])):
            view = result[side]
            self.assertEqual(view["commit"], commit)
            self.assertEqual(view["gaps"], [])
            self.assertEqual(set(view["symbols"]), set(self.mapping["symbols"]))
            self.assertEqual(view["symbols"][key], dict(file="preis.ts", name="preis", start=start, end=end, ids=ids))
            self.assertEqual(view["files"], {} if side == "B" else {"preis.ts": ["Q1"]})
        self.assertEqual(before, self.git("status", "--porcelain"))

    def test_location_inventory_separates_file_class_method_and_declaration(self):
        path = "src/teil#1.js"
        self.mapping["symbols"].clear()
        self.mapping["files"][path] = ["W1"]
        self.write(path, "const a = 1,\n b = () => {\n return 2\n };\n"
                   "export class Shop {\n  buchen() {\n    function intern() {}\n  }\n}\n")
        base = self.commit()
        self.mapping["symbols"][path + "#Shop"] = ["P1"]
        self.write("web.ts", "broken(")
        self.mapping["symbols"]["web.ts#anzeige"] = ["Q1"]
        target = self.commit()
        result = self.run_tool("--stellen", base, target, path)
        for side in ["B", "I"]:
            view = result[side]
            self.assertEqual(view["gaps"], [])
            self.assertEqual(view["files"], {path: ["W1"]})
            self.assertEqual(view["symbols"], {
                path + "#a": dict(file=path, name="a", start=1, end=1, ids=[]),
                path + "#b": dict(file=path, name="b", start=2, end=4, ids=[]),
                path + "#Shop": dict(file=path, name="Shop", start=5, end=9, ids=[] if side == "B" else ["P1"])})
            self.assertEqual(view["methods"], {
                path + "#Shop.buchen": dict(file=path, name="Shop.buchen", start=6, end=8, ids=[])})

    def test_locations_reject_ambiguous_malformed_and_orphaned_declarations(self):
        self.write("preis.ts", self.source + "function preis() {}\n")
        self.write("web.ts", self.web + "broken(")
        broken = self.commit()
        self.git("rm", "--quiet", "preis.ts")
        deleted = self.commit()
        report = self.run_tool("--stellen", broken, deleted, code=1)
        self.assertIn("preis.ts#preis mehrdeutig", report["B"]["gaps"])
        self.assertIn("preis.ts#preis Deklaration fehlt", report["I"]["gaps"])
        for side in ["B", "I"]:
            self.assertNotIn("preis.ts#preis", report[side]["symbols"])
            self.assertNotIn("web.ts#anzeige", report[side]["symbols"])
            self.assertIn("Syntax TS", str(report[side]["gaps"]))
        self.mapping["symbols"].clear()
        self.write("web.ts", "class Web { static save() {} save() {} run() {} 'run'() {} }\n")
        fixed = self.commit()
        view = self.run_tool("--stellen", fixed, fixed, "web.ts", code=1)["I"]
        self.assertEqual(view["methods"], {})
        self.assertIn("web.ts#Web.save mehrdeutig", view["gaps"])
        self.assertIn("web.ts#Web.run mehrdeutig", view["gaps"])
        report = self.run_tool("--stellen", self.base, fixed)
        self.assertIn("preis.ts#preis", report["B"]["symbols"])
        self.assertEqual(report["I"]["symbols"], {})
        self.run_tool("--stellen", fixed, fixed, "preis.ts", code=1)
        self.run_tool("--stellen", fixed, code=2)

    def test_locations_never_promote_conflicting_or_unknown_ids(self):
        key = "preis.ts#preis"
        self.mapping["symbols"][key] = ["fehlt", "P1"]
        missing = self.commit()
        raw = json.dumps(self.mapping).replace(f'"{key}":', f'"{key}": ["V1"], "{key}":')
        self.write("architektur/wirkung.json", raw)
        self.git("commit", "-qam", "Doppelter Schlüssel")
        report = self.run_tool("--stellen", missing, self.git("rev-parse", "HEAD"), "preis.ts", code=1)
        self.assertIn(key + " unbekannte ID fehlt", report["B"]["gaps"])
        self.assertEqual(report["B"]["symbols"][key]["ids"], ["P1"])
        self.assertIn("doppelter Schlüssel " + key, str(report["I"]["gaps"]))
        self.assertEqual(report["I"]["symbols"][key]["ids"], [])

    def test_locations_destructured_rebinding_never_supplies_a_location_or_pin(self):
        key = "probe.js#buchen"
        self.mapping["symbols"] = {key: ["V1"]}
        self.write("architektur/zustaende.json", '{"version":1,"objects":{}}')
        self.write("probe.js", "var buchen=()=>1;\n")
        self.base = self.commit()
        self.pin()
        self.write("probe.js", "var buchen=()=>1;\nvar {buchen}={buchen:()=>2};\n")
        pinned = self.commit()
        del self.mapping["fingerprints"]
        plain = self.commit()
        for commit in (plain, pinned):
            with self.subTest(commit=commit, path="probe.js"):
                view = self.run_tool("--stellen", commit, commit, "probe.js", code=1)["I"]
                self.assertIn(key + " mehrdeutig", view["gaps"])
                self.assertNotIn(key, view["symbols"])
            with self.subTest(commit=commit, tool="belegpfad.py"):
                run = subprocess.run([sys.executable, "-IB", TOOL.with_name("belegpfad.py"), commit, key],
                                     cwd=self.repo, capture_output=True)
                self.assertEqual(run.returncode, 1, run.stdout)
                report = json.loads(run.stdout)
                self.assertIn(key + " mehrdeutig", report["gaps"])
                self.assertEqual(report["requirements"], {})
        with self.subTest(tool="--bindings"):
            result = self.run_tool("--bindings", pinned, code=1)
            self.assertNotIn(key, result["fingerprints"])
            self.assertIn(key + " mehrdeutig", result["gaps"])
        view = self.analyse(pinned, code=1)["I"]
        self.assertIn(key + " mehrdeutig", view["gaps"])
        self.assertIsNone(view["symbols"][key]["line"])

    def test_locations_destructured_mixed_and_nested_bindings(self):
        key = "probe.js#buchen"
        self.mapping["symbols"] = {key: ["V1"]}
        self.write("probe.js", "const buchen=()=>1, {lesen}=obj;\n")
        base = self.commit()
        self.write("probe.js", "var buchen=()=>1;\nvar {feld: [, {alias: buchen}], buchen: frei, ...rest}=obj;\n")
        target = self.commit()
        with self.subTest(case="mixed"):
            view = self.run_tool("--stellen", base, base, "probe.js")["I"]
            self.assertEqual(view["symbols"][key], dict(file="probe.js", name="buchen", start=1, end=1, ids=["V1"]))
            self.assertEqual(view["symbols"]["probe.js#lesen"]["ids"], [])
            self.assertIn(key, self.run_tool("--bindings", base)["fingerprints"])
        with self.subTest(case="nested"):
            view = self.run_tool("--stellen", target, target, "probe.js", code=1)["I"]
            self.assertEqual(view["gaps"], [key + " mehrdeutig"])
            self.assertEqual(set(view["symbols"]), {"probe.js#frei", "probe.js#rest"})

    def test_locations_class_member_collisions(self):
        self.mapping["symbols"] = {"probe.js#Shop": ["V1"]}
        self.write("probe.js", "class Shop { senden(){return 1} senden = () => 2 }\n")
        field = self.commit()
        self.write("probe.js", "class Shop { senden(){} get ['senden'](){return 1} get x(){} set x(v){} }\n")
        accessor = self.commit()
        report = self.run_tool("--stellen", field, accessor, "probe.js", code=1)
        for side in ["B", "I"]:
            self.assertEqual(report[side]["gaps"], ["probe.js#Shop.senden mehrdeutig"])
            self.assertEqual(report[side]["methods"], {})
            self.assertEqual(report[side]["symbols"]["probe.js#Shop"]["ids"], ["V1"])

    def test_locations_use_external_git_and_ignore_repository_overrides(self):
        executable = self.repo / ("git.exe" if os.name == "nt" else "git")
        executable.write_bytes(b"")
        executable.chmod(0o755)
        local = os.pathsep.join([".", str(self.repo)])
        args = ("--stellen", self.base, self.base, "preis.ts")
        failure = self.run_tool(*args, code=2, PATH=local)
        self.assertIn("absoluten PATH-Eintrag", failure["error"])
        view = self.run_tool(*args, PATH=local + os.pathsep + os.environ["PATH"],
                             GIT_DIR=str(self.repo / "anderes-repo"))["I"]
        self.assertEqual(view["symbols"]["preis.ts#preis"]["ids"], ["V1"])

    def test_compact_retains_full_counts_and_exit_despite_omitted_evidence(self):
        clean = self.run_tool("--kurz", self.base, self.base)
        self.assertEqual(clean["diff"], 0)
        self.assertEqual(clean["I"]["gaps"], {"total": 0, "byKind": {}, "examples": [], "omitted": 0})
        self.run_tool("--kurz", "--bindings", self.base, code=2)
        for n in range(8):
            (self.repo / f"fehler{n}.ts").write_bytes(b"\xff")
        target = self.commit()
        full = self.analyse(target, "V1", code=1)
        short = self.run_tool("--kurz", self.base, target, "V1", code=1)
        self.assertEqual(short["diff"], len(full["diff"]))
        self.assertIn("ohne --kurz", short["route"])
        for side in ["B", "I"]:
            view, summary = full[side], short[side]
            self.assertEqual(summary["commit"], view["commit"])
            self.assertEqual(summary["ids"], list(view["requirements"]))
            self.assertEqual(summary["levels"], view["levels"])
            for key in ["seeds", "edges", "symbols", "files"]:
                self.assertEqual(summary["counts"][key], len(view[key]))
            self.assertEqual(sum(summary["counts"]["edgeKinds"].values()), len(view["edges"]))
            self.assertIn("write", summary["counts"]["edgeKinds"])
            gaps = summary["gaps"]
            self.assertEqual(gaps["total"], len(view["gaps"]))
            self.assertEqual(sum(gaps["byKind"].values()), gaps["total"])
            self.assertLessEqual(len(gaps["examples"]), 5)
            self.assertTrue(set(gaps["examples"]).issubset(view["gaps"]))
            self.assertEqual(gaps["omitted"], gaps["total"] - len(gaps["examples"]))
        self.assertEqual(short["I"]["gaps"]["byKind"], {"encoding": 8, "assignment": 8})
        self.assertGreater(short["I"]["gaps"]["omitted"], 0)

    def test_pins_ignore_line_shifts_but_detect_same_name_change_and_external_markdown(self):
        ref = "vertraege/Preise.md"
        self.mapping["files"][ref] = ["V1"]
        self.write(ref, "# V1\nGrenze 10")
        self.base = self.commit()
        self.pin()
        pins = self.mapping["fingerprints"]
        key = "preis.ts#preis"
        shifted = self.source.replace("export function preis", "\n\nexport function preis")
        self.write("preis.ts", shifted)
        target = self.commit()
        self.assertEqual(self.run_tool("--bindings", target)["fingerprints"], pins)
        self.assertEqual(self.analyse(target)["I"]["symbols"][key]["line"], 5)
        self.write("preis.ts", shifted.replace("10", "20"))
        self.write(ref, "# V1\nGrenze 20")
        # Beide Änderungen sind gleich lang. Der Test braucht die neuen Bytes im Git-Objekt.
        self.git("add", "--renormalize", "--", "preis.ts", ref)
        target = self.commit()
        for path in ("preis.ts", ref):
            self.assertEqual(self.git("rev-parse", f"{target}:{path}"), self.git("hash-object", "--", path))
        result = self.run_tool("--bindings", target, code=1)
        self.assertEqual(result["gaps"], [key + " Fingerabdruck veraltet", ref + " Fingerabdruck veraltet"])
        self.assertEqual({k for k, v in result["fingerprints"].items() if v != pins[k]}, {key, ref})
        report = self.analyse(target, code=1)
        self.assertEqual(report["B"]["gaps"], [])
        self.assertEqual(report["I"]["gaps"], result["gaps"])
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.mapping["fingerprints"] = result["fingerprints"]
        fixed = self.commit()
        self.assertEqual(self.run_tool("--bindings", fixed)["gaps"], [])
        self.assertEqual(self.analyse(fixed)["I"]["gaps"], [])

    def test_pins_malformed_missing_or_removed(self):
        self.pin()
        pins = self.mapping["fingerprints"]
        del pins["preis.ts#preis"]
        pins["probe.txt"] = ["0" * 64]
        pins["weg.ts#alt"] = "0" * 64
        target = self.commit()
        result = self.run_tool("--bindings", target, code=1)
        self.assertEqual(result["gaps"], ["preis.ts#preis Fingerabdruck fehlt",
                                          "probe.txt Fingerabdruck ungültig",
                                          "weg.ts#alt Fingerabdruck ohne Zuordnung"])
        self.assertIn("preis.ts#preis", result["fingerprints"])
        self.assertEqual(self.analyse(target, code=1)["I"]["gaps"], result["gaps"])
        self.mapping["fingerprints"] = None
        self.assertIn("fingerprints muss ein Objekt sein", str(self.run_tool("--bindings", self.commit(), code=1)))
        del self.mapping["fingerprints"]
        self.assertIn("fingerprints entfernt", str(self.analyse(self.commit(), code=1)["I"]["gaps"]))

    def test_pins_no_suggestion_for_ambiguous_deleted_or_moved_declarations(self):
        self.pin()
        key = "preis.ts#preis"
        self.write("preis.ts", self.source + "export function preis() { return false }\n")
        duplicate = self.commit()
        self.write("preis.ts", self.source.replace(self.source.splitlines()[2], ""))
        deleted = self.commit()
        self.write("preis.ts", self.source)
        self.git("mv", "preis.ts", "neu.ts")
        self.git("rm", "--quiet", "probe.txt")
        moved = self.commit()
        for target, reason in [(duplicate, "mehrdeutig"), (deleted, "Deklaration fehlt"),
                               (moved, "Deklaration fehlt")]:
            with self.subTest(target=target):
                result = self.run_tool("--bindings", target, code=1)
                self.assertNotIn(key, result["fingerprints"])
                self.assertIn(key + " " + reason, result["gaps"])
                self.assertIn(key + " " + reason, self.analyse(target, code=1)["I"]["gaps"])
        self.assertIn("probe.txt Datei fehlt", result["gaps"])
        self.assertNotIn("probe.txt", result["fingerprints"])
        for section in ("symbols", "fingerprints"):
            self.mapping[section] = {k.replace("preis.ts#", "neu.ts#"): v
                                     for k, v in self.mapping[section].items() if k != "probe.txt"}
        del self.mapping["files"]["probe.txt"]
        self.write("web.ts", self.web.replace("preis.js", "neu.js"))
        fixed = self.run_tool("--bindings", self.commit())
        self.assertEqual(fixed["fingerprints"], self.mapping["fingerprints"])

    def test_change_reaches_writer_reader_indirect_caller_and_solution(self):
        self.write("preis.ts", self.source.replace("10", "15"))
        target = self.commit()
        first = self.analyse(target)
        self.write("web.ts", "broken(")
        self.write("architektur/wirkung.json", "{}")
        self.write("node_modules/typescript/index.js", "throw Error('Projektcode geladen')")
        self.git("add", ".")
        before = self.git("status", "--porcelain")
        self.assertEqual(first, self.analyse(target))
        self.assertEqual(before, self.git("status", "--porcelain"))
        for side in ["B", "I"]:
            view = first[side]
            self.assertEqual(view["seeds"], ["preis.ts#preis"])
            self.assertEqual(set(view["symbols"]), set(self.mapping["symbols"]))
            self.assertEqual(view["levels"], [["rabatt"], ["preise", "web"], ["shop"]])
            self.assertEqual(set(view["requirements"]), {"V1", "P1", "Q1", "W1"})
            self.assertEqual(view["requirements"]["Q1"]["line"], 1)
            self.assertEqual(view["requirements"]["Q1"]["owner"], "shop")
            edges = {(e["from"], e["kind"], e["to"]): e for e in view["edges"]}
            self.assertIn(("preis.ts#eintragen", "write", "preis.ts#liste"), edges)
            self.assertIn(("web.ts#anzeige", "read", "preis.ts#liste"), edges)
            self.assertIn(("web.ts#buchen", "call", "web.ts#pruefen"), edges)
            cond = edges["web.ts#pruefen", "call", "preis.ts#preis"]
            self.assertEqual(cond["condition"], "check(x)")
            self.assertEqual(cond["line"], 3)

    def test_reverse_search_and_unmapped_change(self):
        by_id = self.analyse(self.base, "Q1")["I"]
        self.assertIn("preis.ts#preis", by_id["symbols"])
        self.assertIn("probe.txt", by_id["files"])
        by_state = self.analyse(self.base, "preis.ts#liste")["I"]
        self.assertIn("web.ts#anzeige", by_state["symbols"])
        self.assertIn("P1", by_state["requirements"])
        self.write("preis.ts", self.source.replace("123", "124"))
        self.write("unbekannt.sql", "select 1")
        target = self.commit()
        for query in [(), ("Q1",)]:
            data = self.analyse(target, *query, code=1)
            gaps = str(data["I"]["gaps"])
            self.assertIn("preis.ts#unberuehrt", gaps)
            self.assertIn("unbekannt.sql", gaps)

    def test_move_keeps_both_paths_and_stale_assignment_is_a_gap(self):
        self.git("mv", "preis.ts", "neu.ts")
        self.write("web.ts", self.web.replace("preis.js", "neu.js"))
        self.mapping["symbols"] = {name.replace("preis.ts", "neu.ts"): ids
                                   for name, ids in self.mapping["symbols"].items()}
        self.mapping["symbols"]["neu.ts#unberuehrt"] = ["V1"]
        data = self.analyse(self.commit(), code=1)
        self.assertIn("preis.ts#preis", data["B"]["symbols"])
        self.assertIn("neu.ts#preis", data["I"]["symbols"])
        self.assertIn("preis.ts#unberuehrt", str(data["B"]["gaps"]))
        self.assertEqual(data["I"]["gaps"], [])
        self.mapping["symbols"]["preis.ts#preis"] = ["V1"]
        self.assertIn("preis.ts#preis", str(self.analyse(self.commit(), code=1)["I"]["gaps"]))

    def test_cycles_and_broken_evidence(self):
        self.mapping["parents"]["preise"] = "rabatt"
        self.mapping["requirements"]["Q1"]["requires"] = ["V1"]
        self.mapping["symbols"]["preis.ts#preis"] = ["fehlt"]
        self.write("architektur/web.md", "# W10")
        gaps = str(self.analyse(self.commit(), code=1)["I"]["gaps"])
        for expected in ["parents", "requires", "fehlt", "W1"]:
            self.assertIn(expected, gaps)

    def test_shared_component_all_parent_paths_once_after_children(self):
        self.mapping["parents"].update({"app": "web", "fremd": "shop", "zweite": None})
        self.mapping["relations"] = [
            {"from": "web", "kind": "contains", "to": "rabatt"},
            {"from": "rabatt", "kind": "reports_to", "to": "app"},
            {"from": "app", "kind": "reports_to", "to": "zweite"},
            {"from": "fremd", "kind": "uses", "to": "web"},
        ]
        self.base = self.commit()
        self.write("probe.txt", "15")
        target = self.commit()
        report = self.analyse(target)
        compact = self.run_tool("--kurz", self.base, target)
        for side in ["B", "I"]:
            view = report[side]
            self.assertEqual(view["levels"], [["rabatt"], ["app"], ["preise", "web"], ["shop", "zweite"]])
            self.assertEqual(compact[side]["levels"], view["levels"])
            self.assertEqual(compact[side]["counts"]["relations"], 3)
            self.assertEqual(view["parents"]["rabatt"], "preise")
            self.assertEqual(view["relations"], self.mapping["relations"][:3])
            self.assertEqual(set(view["requirements"]), {"V1", "P1", "Q1"})
            self.assertEqual(view["edges"], [])
        self.assertIn("Kein Votum", report["route"])

    def test_shared_state_without_code_edges_reaches_indirect_users_and_handles_cycles(self):
        self.mapping["parents"].update({"stand": "preise", "post": "shop", "archiv": "shop",
                                        "a": "shop", "b": "shop"})
        self.mapping["relations"] = [
            {"from": "rabatt", "kind": "writes", "to": "stand"},
            {"from": "web", "kind": "reads", "to": "stand"},
            {"from": "web", "kind": "triggers", "to": "post"},
            {"from": "archiv", "kind": "observes", "to": "post"},
            {"from": "post", "kind": "uses", "to": "archiv"},
            {"from": "a", "kind": "uses", "to": "b"},
        ]
        self.base = self.commit()
        view = self.analyse(self.base, "probe.txt")["I"]
        self.assertEqual(view["edges"], [])
        self.assertEqual(view["relations"], self.mapping["relations"][:-1])
        self.assertEqual(view["levels"], [["rabatt", "stand"], ["archiv", "post", "preise", "web"], ["shop"]])
        self.assertIn("W1", view["requirements"])
        self.mapping["relations"].reverse()
        self.assertEqual(self.analyse(self.commit())["I"]["levels"], [])

    def test_mixed_state_to_requirement_to_observer_and_code(self):
        self.mapping["parents"].update({"stand": "preise", "export": "shop", "post": "shop",
                                        "monitor": "shop", "fremd": "shop"})
        self.mapping["relations"] = [
            {"from": "rabatt", "kind": "writes", "to": "stand"},
            {"from": "web", "kind": "reads", "to": "stand"},
            {"from": "post", "kind": "observes", "to": "export"},
        ]
        for key, owner, deps in [("E1", "export", ["W1"]), ("M1", "monitor", []), ("F1", "fremd", ["Q1"])]:
            self.mapping["requirements"][key] = dict(owner=owner, ref=f"architektur/{owner}.md", requires=deps)
            self.write(f"architektur/{owner}.md", key)
        self.write("export.ts", "export function daten() { return 1 }\n")
        self.write("monitor.ts", "import {daten} from './export.js'\nexport function pruefe() { return daten() }\n")
        self.mapping["symbols"].update({"export.ts#daten": ["E1"], "monitor.ts#pruefe": ["M1"]})
        self.base = self.commit()
        self.write("probe.txt", "15")
        report = self.analyse(self.commit())
        for view in (report["B"], report["I"]):
            self.assertIn("E1", view["requirements"])
            self.assertIn("monitor.ts#pruefe", view["symbols"])
            self.assertNotIn("F1", view["requirements"])
            self.assertEqual(view["levels"], [["rabatt", "stand"],
                             ["export", "monitor", "post", "preise", "web"], ["shop"]])

    def test_index_only_relation_change_reaches_both_paths_without_unrelated_areas(self):
        self.mapping["parents"].update({"alt": "shop", "neu": "shop", "stand": "shop"})
        self.mapping["relations"] = [{"from": "alt", "kind": "reads", "to": "stand"},
                                     {"from": "stand", "kind": "reports_to", "to": "preise"}]
        self.base = self.commit()
        self.mapping["relations"] = [{"from": "neu", "kind": "observes", "to": "stand"}]
        report = self.analyse(self.commit())
        self.assertEqual(report["diff"], ["architektur/wirkung.json"])
        self.assertEqual(report["B"]["levels"], [["stand"], ["alt", "preise"], ["shop"]])
        self.assertEqual(report["I"]["levels"], [["neu", "stand"], ["shop"]])
        self.assertEqual(report["I"]["relations"], self.mapping["relations"])
        self.base = self.git("rev-parse", "HEAD")
        self.mapping["parents"]["stand"] = "preise"
        report = self.analyse(self.commit())
        self.assertEqual(report["B"]["levels"], [["neu", "stand"], ["shop"]])
        self.assertEqual(report["I"]["levels"], [["stand"], ["neu", "preise"], ["shop"]])

    def test_removing_last_extra_parent_keeps_remaining_review_path(self):
        self.mapping["relations"] = [{"from": "web", "kind": "contains", "to": "rabatt"}]
        self.base = self.commit()
        del self.mapping["relations"]
        report = self.analyse(self.commit())
        self.assertEqual(report["B"]["levels"], [["rabatt"], ["preise", "web"], ["shop"]])
        self.assertEqual(report["I"]["levels"], [["rabatt"], ["preise"], ["shop"]])
        self.assertNotIn("relations", report["I"])
        self.assertEqual(set(report["I"]["requirements"]), {"V1", "P1", "Q1"})

    def test_mixed_hierarchy_cycle_and_invalid_relations_are_gaps(self):
        self.mapping["relations"] = [
            {"from": "rabatt", "kind": "contains", "to": "web"},
            {"from": "preise", "kind": "reports_to", "to": "web"},
            {"from": "fehlt", "kind": "uses", "to": "web"},
            {"from": "web", "kind": "uses", "to": "fehlt"},
            {"from": "rabatt", "kind": "reads?", "to": "web"},
            None,
        ]
        target = self.commit()
        gaps = self.run_tool("--bindings", target, code=1)["gaps"]
        self.assertEqual(self.analyse(target, code=1)["I"]["gaps"], gaps)
        self.assertTrue(any("parents Zyklus" in g for g in gaps))
        for i in range(2, 6):
            self.assertIn(f"relations[{i}]", str(gaps))
        self.mapping["relations"] = {}
        self.assertIn("relations", str(self.run_tool("--bindings", self.commit(), code=1)["gaps"]))

    def test_lastenheft_only_and_new_untracked_domain(self):
        self.write("architektur/preise.md", "# P1 neue Grenze")
        self.write(".scratch/ergebnis.txt", "kein Beleg")
        self.write("test/.unbekannt", "kein Beleg")
        data = self.analyse(self.commit(), code=1)
        self.assertIn("preis.ts#preis", data["I"]["symbols"])
        self.assertIn("P1", data["I"]["requirements"])
        self.assertEqual(data["B"]["gaps"], [])
        self.assertEqual(data["I"]["gaps"], [".scratch/ergebnis.txt ohne Zuordnung",
                                             "test/.unbekannt ohne Zuordnung"])

    def test_stale_import_and_mapping_removed_from_unchanged_function(self):
        self.write("web.ts", self.web.replace("preis.js", "alt.js"))
        del self.mapping["symbols"]["preis.ts#preis"]
        report = self.analyse(self.commit(), code=1)["I"]
        self.assertIn("alt.js", str(report["gaps"]))
        self.assertIn("preis.ts#preis ohne Zuordnung", report["gaps"])

    def test_additive_resolved_reexports_keep_barrel_and_targets_without_unrelated_callers(self):
        self.write("basis.ts", "export const alt = 1\nexport function neu() { return 2 }\n"
                   "export type Neu = number\n")
        barrel = "export function fremd() { return 3 }\nexport { alt } from './basis'\n"
        self.write("index.ts", barrel)
        self.write("kunde.ts", "import { fremd } from './index'\nexport const kunde = fremd()\n")
        self.mapping["files"]["index.ts"] = ["P1"]
        self.mapping["symbols"].update({"basis.ts#neu": ["V1"], "basis.ts#Neu": ["V1"]})
        self.base = self.commit()
        self.write("index.ts", barrel.replace("alt", "neu as neuPreis, alt, type Neu"))
        report = self.analyse(self.commit())
        for side in ["B", "I"]:
            view = report[side]
            self.assertEqual(view["seeds"], ["basis.ts#Neu", "basis.ts#neu", "index.ts"])
            self.assertNotIn("index.ts#fremd", view["symbols"])
            self.assertNotIn("kunde.ts#kunde", view["symbols"])
            self.assertIn("V1", view["requirements"])

    def test_changed_export_contract_or_module_effect_keeps_full_barrel_scope(self):
        self.write("basis.ts", "export const alt = 1, neu = 2\n")
        self.write("ersatz.ts", "export const alt = 3, neu = 4\n")
        local = "export function fremd() { return 3 }\n"
        self.write("index.ts", local + "export { alt, neu } from './basis'\n")
        self.write("kunde.ts", "import { fremd } from './index'\nexport const kunde = fremd()\n")
        self.base = self.commit()
        for change in ["export { alt } from './basis'", "export { neu as alt } from './basis'",
                       "export { alt, neu } from './ersatz'", "export { alt, neu, fehlt } from './basis'",
                       "export { alt, neu, alt as preis } from './basis'\nstart()"]:
            with self.subTest(change=change):
                self.write("index.ts", local + change + "\n")
                report = self.analyse(self.commit(), code=1)
                for side in ["B", "I"]:
                    self.assertIn("index.ts#fremd", report[side]["seeds"])
                    self.assertIn("kunde.ts#kunde", report[side]["symbols"])
                if "fehlt" in change:
                    self.assertIn("Reexport offen fehlt", str(report["I"]["gaps"]))

    def test_transition_requires_known_conditions_and_ordered_effects(self):
        change = dict(event="buchen", **{"from": "offen", "to": "erledigt"},
                      guards=["Q1"], steps=["speichern", "Kalender melden"])
        self.mapping["requirements"]["P1"]["transitions"] = [change]
        self.base = self.commit()
        change["steps"].reverse()
        check = self.analyse(self.commit())
        self.assertIn("V1", check["I"]["requirements"])
        self.assertEqual(check["I"]["requirements"]["P1"]["transitions"], [change])
        for key, invalid in [("guards", ["X"]), ("steps", []), ("event", " ")]:
            previous = change[key]
            change[key] = invalid
            bad = self.analyse(self.commit(), code=1)
            self.assertTrue(any("P1 Übergang" in msg for msg in bad["I"]["gaps"]))
            change[key] = previous

    def test_move_across_unbound_statement_needs_file_review(self):
        state = "const log: string[] = []\n"
        save = "const speichern = log.push('DB')\n"
        notify = "log.push('Kalender')\n"
        self.mapping["symbols"]["start.ts#speichern"] = ["P1"]
        self.mapping["symbols"]["start.ts#log"] = ["Q1"]
        self.write("start.ts", state + save + notify)
        self.base = self.commit()
        self.write("start.ts", state + notify + save)
        self.git("add", "--renormalize", "--", "start.ts")
        report = self.analyse(self.commit(), code=1)
        for side in ["B", "I"]:
            self.assertIn("P1", report[side]["requirements"])
            self.assertIn("start.ts ohne Zuordnung", report[side]["gaps"])

    def test_reordered_initializers_reach_log_reader_despite_identical_pins(self):
        state = "const log: string[] = []\n"
        save = "const speichern = log.push('DB')\n"
        notify = "const melden = log.push('Kalender')\n"
        self.write("start.ts", state + save + notify)
        self.write("leser.ts", "const lesen = () => log.join()\n")
        self.mapping["files"].clear()
        self.mapping["requirements"]["V1"]["requires"] = []
        self.mapping["symbols"] = {"start.ts#log": ["Q1"], "start.ts#speichern": ["W1"],
                                   "start.ts#melden": ["P1"], "leser.ts#lesen": ["V1"]}
        self.base = self.commit()
        self.pin()
        self.write("start.ts", state + notify + save)
        self.git("add", "--renormalize", "--", "start.ts")
        target = self.commit()
        self.assertEqual(self.run_tool("--bindings", target)["fingerprints"], self.mapping["fingerprints"])
        report = self.analyse(target)
        self.assertEqual(report["diff"], ["start.ts"])
        for side in ["B", "I"]:
            view = report[side]
            self.assertEqual(view["seeds"], ["start.ts#melden", "start.ts#speichern"])
            self.assertEqual(set(view["symbols"]), set(self.mapping["symbols"]))
            self.assertEqual(set(view["requirements"]), set(self.mapping["requirements"]))
        self.write("start.ts", state + "\n" + save + notify)
        shifted = self.analyse(self.commit())
        for side in ["B", "I"]:
            self.assertEqual(shifted[side]["seeds"], ["start.ts#speichern"])

    def test_conditional_mutation_reaches_calendar(self):
        self.write("hafen.ts", "export const belegung: string[] = []\n"
                   "export function vormerken(frei: boolean) { if (frei) belegung.push('Termin') }\n"
                   "export const kalender = () => belegung.length\n")
        self.mapping["symbols"].update({"hafen.ts#vormerken": ["V1"], "hafen.ts#belegung": ["P1"],
                                        "hafen.ts#kalender": ["W1"]})
        target = self.commit()
        view = self.analyse(target)["I"]
        self.assertIn({"from": "hafen.ts#vormerken", "to": "hafen.ts#belegung", "kind": "read/write",
                       "line": 2, "condition": "frei"}, view["edges"])
        self.base = target
        self.assertIn("hafen.ts#kalender", self.analyse(target, "hafen.ts#vormerken")["I"]["symbols"])
        self.assertEqual(len(self.analyse(target, "hafen.ts")["I"]["symbols"]), 3)

    def test_unknown_dynamic_call_and_host_inputs(self):
        self.write("web.ts", self.web.replace("pruefen(1)", "obj[key](1)"))
        result = self.analyse(self.commit(), code=1)
        self.assertIn("web.ts:4", str(result["I"]["gaps"]))
        self.write("typescript.js", "require('node:fs').writeFileSync('executed', 'yes')")
        for compiler in ["", str(self.repo / "typescript.js")]:
            self.analyse(self.base, ARCH_TYPESCRIPT=compiler, code=2)
        self.assertFalse((self.repo / "executed").exists())
        self.analyse("HEAD", code=2)
