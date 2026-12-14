"""Reine Offline-Proben an Wegwerf-Repositories. Keine Produkte und keine Actions."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


TOOL = Path(__file__).resolve().parents[1] / "setups/entwicklung/tools/workflowcheck.py"
SPEC = importlib.util.spec_from_file_location("workflowcheck", TOOL)
wc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wc)
JOB = """
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: echo unsafe > executed.txt
"""


class Inventory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.files = self.repo / ".github/workflows"
        self.files.mkdir(parents=True)
        self.git("init", "--template=")

    def git(self, *args, data=b""):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="")
        return subprocess.check_output(
            ["git", "-C", self.repo, "-c", "user.name=Test", "-c", "user.email=t@example.org",
             "-c", "core.autocrlf=false", *args], input=data, env=env, stderr=subprocess.PIPE,
        ).strip().decode()

    def commit(self, **files):
        for name, body in files.items():
            path = self.files / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        self.git("add", ".")
        return self.git("commit-tree", self.git("write-tree"), "-m", "fixture")

    def test_git_transport_disabled_even_on_older_git(self):
        with patch.dict(os.environ, GIT_ALLOW_PROTOCOL="https", GIT_NO_LAZY_FETCH="0"), \
                patch.object(wc.subprocess, "run", wraps=subprocess.run) as run:
            wc._git(self.repo, "rev-parse", "--show-prefix")
        self.assertNotIn("--no-lazy-fetch", run.call_args.args[0])
        self.assertEqual(run.call_args.kwargs["env"]["GIT_ALLOW_PROTOCOL"], "")
        self.assertEqual(run.call_args.kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")

    def test_inventory_without_yaml_and_without_workflows(self):
        empty = wc.inspect_workflows(self.repo, self.commit(**{"nested/file.yml": "", "README.md": ""}))
        self.assertEqual(empty["workflows"], [])
        self.assertIn("Keine Workflow-Datei", empty["open"][-1])
        commit = self.commit(**{"ci.yaml": "on: push" + JOB})
        with patch.object(wc, "yaml", None):
            report = wc.inspect_workflows(self.repo, commit, event="push", branch="dev")
        self.assertIsNone(report["yaml"])
        self.assertIn("PyYAML", report["open"][0])
        item, = report["workflows"]
        self.assertEqual((item["match"], item["events"], item["jobs"]), ("offen", [], {}))
        self.assertEqual(item["blob"], self.git("rev-parse", commit + ":.github/workflows/ci.yaml"))
        self.assertEqual(item["path"], ".github/workflows/ci.yaml")

    def test_cli_and_invalid_commit(self):
        cmd = [sys.executable, "-I", "-B", "-S", str(TOOL), str(self.repo)]
        commit = self.commit(**{"ci.yml": "on: push" + JOB})
        output = subprocess.check_output(cmd + [commit, "--event", "push", "--branch", "dev"])
        report = json.loads(output)
        self.assertEqual((report["commit"], report["yaml"], report["workflows"][0]["match"]),
                         (commit, None, "offen"))
        for invalid in ("HEAD", "--help-me", "0" * 40, self.git("rev-parse", commit + "^{tree}")):
            result = subprocess.run(cmd + [invalid], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
        with self.assertRaises(ValueError):
            wc.inspect_workflows(self.files, commit)
        for invalid in ({"event": "pull-request"}, {"event": "push", "branch": "refs/heads/main"},
                        {"event": "push", "branch": "main", "action": "opened"},
                        {"event": "workflow_dispatch", "action": "opened"},
                        {"event": "workflow_call", "action": "opened"},
                        {"event": "push", "paths": ["./src/a"]}, {"event": "push", "paths": ["src\\a"]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                wc.inspect_workflows(self.repo, commit, **invalid)

    def test_non_regular_entry_is_never_followed(self):
        oid = self.git("hash-object", "-w", "--stdin", data=b"../../elsewhere")
        self.git("update-index", "--add", "--cacheinfo", f"120000,{oid},.github/workflows/link.yml")
        commit = self.git("commit-tree", self.git("write-tree"), "-m", "link")
        item, = wc.inspect_workflows(self.repo, commit)["workflows"]
        self.assertEqual(item["match"], "offen")
        self.assertIn("regulärer", item["reason"])

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_commit_not_worktree_or_replacement(self):
        commit = self.commit(**{"ci.yml": "on: [pull_request, push]" + JOB})
        replacement = self.commit(**{"ci.yml": "on: workflow_dispatch" + JOB})
        self.git("replace", commit, replacement)
        (self.files / "ci.yml").write_text("on: issues" + JOB, encoding="utf-8")
        before = self.git("status", "--porcelain")
        with patch.dict(os.environ, GIT_DIR=str(self.files)):
            item, = wc.inspect_workflows(self.repo, commit)["workflows"]
        self.assertEqual(item["events"], ["pull_request", "push"])
        self.assertEqual(item["match"], "inventar")
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertFalse((self.repo / "executed.txt").exists())

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_malformed_and_unsupported_stay_open(self):
        cases = [
            "on: []", "on: {}", "on: push\non: issues", "on: !custom push", "on: [",
            "on: &anchor [push, *anchor]", "key: &name push\non: *name",
            "env: &loop {env: *loop}\non: push", "on: push\npermissions: {id: 1, id: 2}",
            "on: {push: {paths: ['file?.js']}}", "on: {push: {paths: ['${{ inputs.paths }}']}}",
            "on: {push: {branches: [main], branches-ignore: [main]}}", "on: {push: {unknown: x}}",
        ]
        files = {f"{i}.yml": body + JOB for i, body in enumerate(cases)}
        files["empty.yml"] = "on: push\njobs: {}"
        files["ok.yml"] = "on: push" + JOB
        rows = wc.inspect_workflows(self.repo, self.commit(**files), event="push",
                                    branch="main", paths=["file1.js"])["workflows"]
        self.assertEqual(len(rows), len(files))
        for row in rows:
            if row["path"].endswith("ok.yml"):
                self.assertEqual(row["match"], "ja")
            else:
                self.assertEqual(row["match"], "offen", row)
                self.assertTrue(row["open"], row)

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_manual_reusable_and_conditions(self):
        body = """on:
  workflow_dispatch:
  workflow_call:
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: npm publish
        env: &vars {KEY: value}
      - uses: actions/checkout@v4
        env: *vars
  child:
    if: ${{ always() }}
    needs: deploy
    uses: ./.github/workflows/missing.yml
"""
        commit = self.commit(**{"ci.yml": body})
        for event, expected in (("workflow_dispatch", "ja"), ("workflow_call", "ja"), ("push", "nein")):
            item, = wc.inspect_workflows(self.repo, commit, event=event)["workflows"]
            self.assertEqual(item["match"], expected, item)
            self.assertEqual(item["jobs"]["deploy"]["actions"], ["actions/checkout@v4"])
            self.assertEqual(item["jobs"]["child"]["needs"], ["deploy"])
            self.assertIn("always()", item["jobs"]["child"]["if"])
            self.assertIn("missing.yml", item["jobs"]["child"]["uses"])
            self.assertEqual(item["risks"], ["Deploy möglich", "Publish möglich"])
            for gap in ("Standardbranch", "Aufrufer", "env-Anker", "if", "needs", "nicht aufgelöst"):
                self.assertIn(gap, " ".join(item["open"]))

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_dependency_gaps(self):
        body = """on: push
jobs:
  a:
    needs: b
    uses: ./.github/workflows/build.yml
  b:
    needs: [a, missing]
    uses: ./.github/workflows/ship.yml
"""
        commit = self.commit(**{"ci.yml": body})
        item, = wc.inspect_workflows(self.repo, commit, event="push", branch="dev")["workflows"]
        self.assertIn("Zyklus in needs.", item["open"])
        self.assertIn("b: unbekannter Vorgänger.", item["open"])

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_incomplete_or_conflicting_jobs(self):
        jobs = {
            "mixed": "uses: ./.github/workflows/run.yml, steps: [{run: echo}]",
            "runner": "uses: ./.github/workflows/run.yml, runs-on: ubuntu-latest",
            "empty": "uses: ''",
            "missing": "steps: [{run: echo}]",
            "no_step": "runs-on: ubuntu-latest, steps: [{name: Check}]",
            "two_steps": "runs-on: ubuntu-latest, steps: [{run: echo, uses: actions/checkout@v4}]",
            "bad_step": "runs-on: ubuntu-latest, steps: [{uses: [checkout]}]",
            "ok": "runs-on: {group: build}, steps: [{run: echo}, {uses: actions/checkout@v4}]",
        }
        files = {f"{key}.yml": "on: push\njobs:\n  ci: {" + job + "}" for key, job in jobs.items()}
        rows = wc.inspect_workflows(self.repo, self.commit(**files), event="push", branch="main")["workflows"]
        self.assertEqual(len(rows), len(files))
        for row in rows:
            with self.subTest(path=row["path"]):
                if row["path"].endswith("/ok.yml"):
                    self.assertEqual(row["match"], "ja", row)
                    self.assertEqual(row["jobs"]["ci"]["actions"], ["actions/checkout@v4"])
                else:
                    self.assertEqual(row["match"], "offen", row)
                    self.assertIn("ci", row["reason"])

    @unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
    def test_pull_request_target_context(self):
        body = "on: {pull_request_target: {branches: [dev]}}" + JOB
        commit = self.commit(**{"target.yml": body})
        item, = wc.inspect_workflows(self.repo, commit, event="pull_request_target",
                                     action="opened", branch="dev")["workflows"]
        self.assertEqual(item["match"], "ja")
        self.assertIn("Standardbranch", " ".join(item["open"]))
        self.assertIn("Basisprojekt", " ".join(item["risks"]))


@unittest.skipUnless(wc.yaml, "Vollprüfung benötigt PyYAML")
class Triggers(unittest.TestCase):
    def check(self, on, expected, **query):
        events = wc._events(wc._document("on: " + on + JOB, [])["on"])
        params = dict(event="pull_request", action="opened", branch="dev", paths=None, tag=None)
        if query.get("event") == "push":
            params["action"] = None
        try:
            actual, reason = wc._match(events, **(params | query))
        except ValueError as exc:
            actual, reason = "offen", str(exc)
        self.assertEqual(actual, expected, (query, reason))

    def test_activity_type_and_target(self):
        for action in ("opened", "synchronize", "reopened"):
            self.check("pull_request", "ja", action=action)
        self.check("pull_request", "nein", action="closed")
        self.check("pull_request", "offen", action=None)
        self.check("{pull_request_target: {types: [closed]}}", "ja", event="pull_request_target", action="closed")
        self.check("{pull_request: {branches: [main]}}", "nein")
        self.check("{pull_request: {branches: [main]}}", "offen", branch=None)
        self.check("{pull_request: {branches-ignore: [dev]}}", "nein")
        self.check("schedule", "offen", event="schedule")

    def test_issue_activity(self):
        self.check("issues", "ja", event="issues", action="labeled")
        self.check("{issues: {types: [labeled]}}", "nein", event="issues")
        self.check("{issue_comment: {types: [created]}}", "ja", event="issue_comment", action="created")
        self.check("{issue_comment: {types: [created]}}", "offen", event="issue_comment", action=None)

    def test_activity_must_belong_to_event(self):
        for event, action in (("issue_comment", "opened"), ("issues", "created"),
                              ("pull_request", "merged"), ("pull_request_target", "synchronized")):
            with self.subTest(event=event, action=action):
                self.check(event, "offen", event=event, action=action)
            with self.subTest(types=action):
                valid = "created" if event == "issue_comment" else "opened"
                self.check(f"{{{event}: {{types: [{action}]}}}}", "offen", event=event, action=valid)
        self.check("issues", "ja", event="issues", action="status_changed")
        self.check("issue_comment", "ja", event="issue_comment", action="edited")
        self.check("{pull_request: {types: [enqueued]}}", "ja", action="enqueued")

    def test_invalid_filter_pairs_before_short_circuit(self):
        for config, query in (
            ("tags: [v1], tags-ignore: [v2]", {}),
            ("branches: [main], branches-ignore: [dev]", {"branch": None, "tag": "v1"}),
            ("paths: [a], paths-ignore: [b]", {"branch": None, "tag": "v1"}),
            ("branches: [main], paths: [a], paths-ignore: [b]", {}),
            ("branches: [dev], tags: ['!v1']", {}),
        ):
            with self.subTest(config=config):
                self.check("{push: {" + config + "}}", "offen", event="push", **query)
        self.check("{pull_request: {branches: [dev], branches-ignore: [main]}}", "offen", action="closed")
        self.check("{push: {branches: [dev], tags: ['v[0-9]']}}", "ja", event="push")
        self.check("{push: {tags: [v1], paths: ['src/**']}}", "ja", event="push", tag="v1", branch=None)

    def test_paths_and_order(self):
        on = "{pull_request: {branches: [dev], paths: ['src/**', '!src/test/**', 'src/test/keep.*']}}"
        self.check(on, "offen")
        self.check(on, "nein", paths=[])
        self.check(on, "nein", paths=["src/test/drop.py", "docs/a"])
        self.check(on, "ja", paths=["src/test/keep.js"])
        self.check(on, "nein", paths=["src/test/keep.js"], branch="x")
        paths = [f"docs/{i}" for i in range(2999)] + ["src/x"]
        self.check(on, "ja", paths=paths)
        self.check(on, "offen", paths=paths + ["docs/extra"])
        on = "{pull_request: {paths-ignore: ['**/*.md']}}"
        self.check(on, "nein", paths=["README.md", "doc/a.md"])
        self.check(on, "ja", paths=["doc/a.md", "doc/a.txt"])

    def test_push_ref_filter(self):
        tag_only = "{push: {tags: ['v*'], paths: ['src/**']}}"
        self.check(tag_only, "nein", event="push")
        self.check(tag_only, "ja", event="push", tag="v1", branch=None)
        self.check(tag_only, "nein", event="push", tag="v1/b", branch=None)
        self.check(tag_only, "offen", event="push", branch=None)
        self.check("{push: {branches-ignore: [main]}}", "nein", event="push", tag="v1", branch=None)
        self.check("{push: {branches: ['dev/**']}}", "ja", event="push", branch="dev/a/b")
        self.check("{push: {branches: ['dev/**']}}", "nein", event="push", branch="dev")
