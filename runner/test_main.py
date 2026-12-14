import json
import os
import re
import subprocess
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request

from main import make_server, build_prompt, parse_status, agent_command, run_check
import main

# Quiet request logs, so the runner's 30-line `checks` output shows the test result.
main.Handler.log_message = lambda self, *args: None

FAKE_AGENT = """#!/bin/sh
# Fake agent. FAKE_MODE: success | fail | timeout.
# FAKE_OUTPUT is printed at the end; it defaults to a "done" status block.
cat > prompt.txt
echo "agent output line"
case "$FAKE_MODE" in
  fail) exit 1 ;;
  timeout) sleep 60 ;;
esac
echo built > built.txt
git add built.txt
# FAKE_SCRIPT: extra shell commands (create and `git add` files) before the commit.
[ -n "$FAKE_SCRIPT" ] && eval "$FAKE_SCRIPT"
[ "$FAKE_MODE" = nocommit ] || git commit -q --allow-empty -m "fake work"
printf '%s\\n' "${FAKE_OUTPUT:-$DONE_BLOCK}"
"""


PASSING_TEST = "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n"
FAILING_TEST = PASSING_TEST.replace("assertTrue(True)", "fail('boom')")

DONE = '```json\n{"status": "done", "summary": "Built it", "question": "", "tests": "ran ok"}\n```'


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def sh(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


class Server:
    def __init__(self, state_dir):
        self.httpd = make_server(0, state_dir)
        self.base = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        # A throwaway repo with a bare "origin", so pushes are real but local.
        self.repo = os.path.join(t, "repo")
        self.origin = os.path.join(t, "origin.git")
        os.makedirs(self.repo)
        sh("git", "init", "-q", "-b", "main", cwd=self.repo)
        sh("git", "config", "user.email", "t@example.com", cwd=self.repo)
        sh("git", "config", "user.name", "Test", cwd=self.repo)
        sh("git", "commit", "-q", "--allow-empty", "-m", "init", cwd=self.repo)
        sh("git", "clone", "-q", "--bare", self.repo, self.origin, cwd=t)
        sh("git", "remote", "add", "origin", self.origin, cwd=self.repo)
        sh("git", "fetch", "-q", "origin", cwd=self.repo)
        agent = os.path.join(t, "fake_agent.sh")
        with open(agent, "w") as f:
            f.write(FAKE_AGENT)
        os.chmod(agent, 0o755)
        # Fake Lua checker on PATH: fails when the file contains SYNTAX_ERROR.
        os.makedirs(os.path.join(t, "bin"))
        checker = os.path.join(t, "bin", "luajit")
        with open(checker, "w") as f:
            f.write('#!/bin/sh\n! grep -q SYNTAX_ERROR "$2" || { echo "bad syntax in $2"; exit 1; }\n')
        os.chmod(checker, 0o755)
        # Fake dotnet: `dotnet test` fails when a file in the project contains TEST_FAIL.
        dotnet = os.path.join(t, "bin", "dotnet")
        with open(dotnet, "w") as f:
            f.write('#!/bin/sh\n! grep -rq TEST_FAIL . || { echo "Failed! 1 test"; exit 1; }\necho "Passed! in $(pwd)"\n')
        os.chmod(dotnet, 0o755)
        # An existing test file on main, so tests can modify it.
        with open(os.path.join(self.repo, "test_old.py"), "w") as f:
            f.write(PASSING_TEST)
        sh("git", "add", "test_old.py", cwd=self.repo)
        sh("git", "commit", "-q", "-m", "add test_old", cwd=self.repo)
        sh("git", "push", "-q", "origin", "main", cwd=self.repo)
        self.env = {
            "RUNNER_REPO_ROOT": self.repo,
            "RUNNER_CHECKOUTS_DIR": os.path.join(t, "checkouts"),
            "RUNNER_SANDBOX": "off",  # the docker path is tested by hand, see sandbox/README.md
            "RUNNER_LOGS_DIR": os.path.join(t, "logs"),
            "RUNNER_AGENT_CMD": agent,
            "RUNNER_TIMEOUT": "30",
            "FAKE_MODE": "success",
            "DONE_BLOCK": DONE,
            "FAKE_OUTPUT": "",
            "FAKE_SCRIPT": "",
            "PATH": os.path.join(t, "bin") + os.pathsep + os.environ["PATH"],
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        self.saved = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.srv = Server(t + "/state")  # dir does not exist yet

    def tearDown(self):
        self.srv.stop()
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def wait_done(self, run_id, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            _, run = call(self.srv.base, "GET", "/runs/" + run_id)
            if run["state"] != "running":
                return run
            time.sleep(0.1)
        self.fail("run still running")

    def start(self, **body):
        body.setdefault("issue", 7)
        code, resp = call(self.srv.base, "POST", "/runs", body)
        self.assertEqual(code, 202)
        return resp["run_id"]

    def test_health(self):
        self.assertEqual(call(self.srv.base, "GET", "/health")[0], 200)

    def test_missing_issue_400(self):
        self.assertEqual(call(self.srv.base, "POST", "/runs", {})[0], 400)
        self.assertEqual(call(self.srv.base, "POST", "/runs", {"issue": "abc"})[0], 400)

    def test_start_and_get(self):
        run_id = self.start(issue=12)
        code, run = call(self.srv.base, "GET", "/runs/" + run_id)
        self.assertEqual(code, 200)
        for key in ("state", "branch", "summary", "question", "tests", "log_tail"):
            self.assertIn(key, run)
        self.assertEqual(run["branch"], "issue-12")
        self.wait_done(run_id)

    def test_success_pushes_branch(self):
        run_id = self.start(title="My title", spec="My spec")
        run = self.wait_done(run_id)
        self.assertEqual(run["state"], "done", run)
        self.assertEqual((run["summary"], run["tests"]), ("Built it", "ran ok"))
        self.assertIn("agent output line", run["log_tail"])
        wt = os.path.join(self.env["RUNNER_CHECKOUTS_DIR"], "issue-7")
        self.assertTrue(os.path.isdir(wt))
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=wt,
                                capture_output=True, text=True).stdout.strip()
        self.assertEqual(branch, "issue-7")
        log = os.path.join(self.env["RUNNER_LOGS_DIR"], "issue-7-%s.log" % run_id)
        self.assertIn("agent output line", open(log).read())
        remote = subprocess.run(["git", "branch", "--list", "issue-7"], cwd=self.origin,
                                capture_output=True, text=True).stdout
        self.assertIn("issue-7", remote)
        prompt = open(os.path.join(wt, "prompt.txt")).read()
        self.assertIn("Issue #7: My title", prompt)
        self.assertIn("My spec", prompt)

    def test_failure_is_stuck_and_not_pushed(self):
        os.environ["FAKE_MODE"] = "fail"
        run = self.wait_done(self.start())
        self.assertEqual(run["state"], "stuck")
        remote = subprocess.run(["git", "branch", "--list", "issue-7"], cwd=self.origin,
                                capture_output=True, text=True).stdout
        self.assertEqual(remote.strip(), "")

    def branch_pushed(self):
        out = subprocess.run(["git", "branch", "--list", "issue-7"], cwd=self.origin,
                             capture_output=True, text=True).stdout
        return "issue-7" in out

    def run_with_output(self, output):
        os.environ["FAKE_OUTPUT"] = output
        return self.wait_done(self.start())

    def run_script(self, script, mode="success"):
        os.environ["FAKE_SCRIPT"] = script
        os.environ["FAKE_MODE"] = mode
        return self.wait_done(self.start())

    def check(self, run, name):
        return [c["status"] for c in run["checks"] if c["name"] == name]

    def test_no_commits_is_stuck(self):
        run = self.run_script("", mode="nocommit")
        self.assertEqual(run["state"], "stuck")
        self.assertEqual(run["summary"], "Agent reported done but made no commits.")
        self.assertFalse(self.branch_pushed())

    def test_new_fields_default(self):
        run = self.run_with_output(
            '```json\n{"status": "question", "summary": "s", "question": "q"}\n```')
        self.assertEqual((run["checks"], run["flagged"], run["flag_reasons"]), ([], False, []))

    def test_factory_change_runs_tests(self):
        os.environ["PASSING"] = PASSING_TEST
        run = self.run_script("printf '%s' \"$PASSING\" > test_new.py; git add test_new.py")
        self.assertEqual(run["state"], "done", run)
        self.assertEqual([(c["name"], c["status"]) for c in run["checks"]], [("tests", "passed")])
        self.assertIn("unittest", run["checks"][0]["command"])
        self.assertIn("Ran", run["checks"][0]["output"])
        self.assertFalse(run["flagged"])  # a new test file is not flagged
        self.assertTrue(self.branch_pushed())

    def test_failing_tests_stuck_not_pushed(self):
        os.environ["PASSING"] = FAILING_TEST
        run = self.run_script("printf '%s' \"$PASSING\" > test_new.py; git add test_new.py")
        self.assertEqual(run["state"], "stuck")
        self.assertEqual(run["summary"], "Runner checks failed: tests")
        self.assertEqual(run["checks"][0]["status"], "failed")
        self.assertIn("boom", run["checks"][0]["output"])
        self.assertFalse(self.branch_pushed())

    def test_lua_change_with_checker(self):
        script = "mkdir -p projects/AdamAddon; echo 'x = 1' > projects/AdamAddon/a.lua; git add projects"
        run = self.run_script(script)
        self.assertEqual(run["state"], "done", run)
        self.assertEqual(self.check(run, "lua-syntax"), ["passed"])
        bad = script.replace("x = 1", "SYNTAX_ERROR")
        run = self.run_script(bad.replace("a.lua", "b.lua"))
        self.assertEqual(run["state"], "stuck")
        self.assertEqual(run["summary"], "Runner checks failed: lua-syntax")
        self.assertIn("bad syntax", [c for c in run["checks"] if c["name"] == "lua-syntax"][0]["output"])

    def test_lua_without_checker_is_skipped(self):
        script = "mkdir -p projects/AdamAddon; echo 'x = 1' > projects/AdamAddon/a.lua; git add projects"
        with mock.patch("main.shutil.which", return_value=None):
            run = self.run_script(script)
        self.assertEqual(run["state"], "done", run)
        self.assertEqual(self.check(run, "lua-syntax"), ["skipped"])
        self.assertTrue(self.branch_pushed())

    GAME = ("mkdir -p projects/Survivor/Assets/Scripts projects/Survivor/Tests; cd projects/Survivor; "
            "echo 'class A {}' > Assets/Scripts/A.cs; "
            "printf 'guid: %s\\n' 0123456789abcdef0123456789abcdef > Assets/Scripts/A.cs.meta; "
            "printf 'guid: %s\\n' fedcba9876543210fedcba9876543210 > Assets/Scripts.meta; "
            "cd ../..; git add projects")

    def test_game_change_runs_csharp_and_meta_checks(self):
        run = self.run_script(self.GAME)
        self.assertEqual(run["state"], "done", run)
        self.assertEqual(self.check(run, "csharp-tests"), ["passed"])
        self.assertEqual(self.check(run, "unity-meta"), ["passed"])
        csharp = [c for c in run["checks"] if c["name"] == "csharp-tests"][0]
        self.assertEqual(csharp["command"], "dotnet test Tests")
        self.assertIn("projects/Survivor", csharp["output"])  # runs in the game folder

    def test_failing_csharp_tests_stuck(self):
        run = self.run_script(self.GAME.replace("class A {}", "TEST_FAIL"))
        self.assertEqual(run["state"], "stuck")
        self.assertEqual(run["summary"], "Runner checks failed: csharp-tests")
        self.assertFalse(self.branch_pushed())

    def test_missing_and_orphan_meta_stuck(self):
        script = self.GAME.replace("Assets/Scripts/A.cs.meta", "Assets/Scripts/Gone.cs.meta")
        run = self.run_script(script)
        self.assertEqual(run["state"], "stuck")
        self.assertEqual(run["summary"], "Runner checks failed: unity-meta")
        out = [c for c in run["checks"] if c["name"] == "unity-meta"][0]["output"]
        self.assertIn("Missing .meta for Assets/Scripts/A.cs", out)
        self.assertIn("Orphan .meta (no asset): Assets/Scripts/Gone.cs.meta", out)

    def test_duplicate_guid_stuck(self):
        run = self.run_script(self.GAME.replace("fedcba9876543210fedcba9876543210", "0123456789abcdef0123456789abcdef"))
        self.assertEqual(run["state"], "stuck")
        self.assertIn("Duplicate guid", [c for c in run["checks"] if c["name"] == "unity-meta"][0]["output"])

    def test_csharp_without_dotnet_is_skipped(self):
        with mock.patch("main.shutil.which", return_value=None):
            run = self.run_script(self.GAME)
        self.assertEqual(run["state"], "done", run)
        self.assertEqual(self.check(run, "csharp-tests"), ["skipped"])

    def test_modified_test_file_is_flagged_but_pushed(self):
        run = self.run_script("echo '# edit' >> test_old.py; git add test_old.py")
        self.assertEqual(run["state"], "done", run)
        self.assertTrue(run["flagged"])
        self.assertIn("test_old.py", run["flag_reasons"][0])
        self.assertTrue(self.branch_pushed())

    def test_deleted_test_file_is_flagged(self):
        run = self.run_script("git rm -q test_old.py")
        self.assertEqual(run["state"], "done", run)
        self.assertTrue(run["flagged"])

    def test_github_change_is_flagged(self):
        run = self.run_script("mkdir -p .github; echo x > .github/ci.yml; git add .github")
        self.assertEqual(run["state"], "done", run)
        self.assertTrue(run["flagged"])
        self.assertIn(".github/ci.yml", run["flag_reasons"][0])

    def test_unflagged_plain_change(self):
        self.assertFalse(self.wait_done(self.start())["flagged"])

    def test_question_status_pushes(self):
        run = self.run_with_output(
            '```json\n{"status": "question", "summary": "s", "question": "Which colour?", "tests": "t"}\n```')
        self.assertEqual(run["state"], "question", run)
        self.assertEqual(run["question"], "Which colour?")
        self.assertTrue(self.branch_pushed())

    def test_stuck_status_does_not_push(self):
        run = self.run_with_output('```json\n{"status": "stuck", "summary": "No tool"}\n```')
        self.assertEqual((run["state"], run["summary"]), ("stuck", "No tool"))
        self.assertFalse(self.branch_pushed())

    def test_missing_block_is_stuck(self):
        run = self.run_with_output("just text")
        self.assertEqual(run["state"], "stuck")
        self.assertIn("No status block", run["summary"])
        self.assertFalse(self.branch_pushed())

    def test_invalid_json_is_stuck(self):
        run = self.run_with_output('```json\n{"status": "done",\n```')
        self.assertEqual(run["state"], "stuck")
        self.assertIn("Invalid JSON", run["summary"])
        self.assertFalse(self.branch_pushed())

    def test_unknown_status_is_stuck(self):
        run = self.run_with_output('```json\n{"status": "maybe"}\n```')
        self.assertEqual(run["state"], "stuck")
        self.assertIn("Unknown status", run["summary"])

    def test_last_block_wins_and_trailing_text_ignored(self):
        run = self.run_with_output(
            '```json\n{"status": "stuck", "summary": "old"}\n```\n'
            '```json\n{"status": "done", "summary": "new"}\n```\nbye {"status": "stuck"}')
        self.assertEqual((run["state"], run["summary"]), ("done", "new"))

    def test_parse_status_missing_file(self):
        self.assertEqual(parse_status("/nonexistent/x.log")["status"], "stuck")

    def test_timeout_kills_agent(self):
        os.environ["FAKE_MODE"] = "timeout"
        os.environ["RUNNER_TIMEOUT"] = "1"
        start = time.time()
        run = self.wait_done(self.start())
        self.assertLess(time.time() - start, 20)
        self.assertEqual(run["state"], "stuck")
        self.assertIn("timeout", run["summary"])

    def test_conflict_when_active(self):
        os.environ["FAKE_MODE"] = "timeout"
        os.environ["RUNNER_TIMEOUT"] = "2"
        run_id = self.start()
        self.assertEqual(call(self.srv.base, "POST", "/runs", {"issue": 8})[0], 409)
        self.wait_done(run_id)

    def test_second_run_continues_pushed_branch(self):
        first = self.run_with_output(
            '```json\n{"status": "question", "summary": "s", "question": "q"}\n```')
        self.assertEqual(first["state"], "question", first)
        os.environ["FAKE_OUTPUT"] = ""
        run = self.wait_done(self.start())  # after the answer, same issue
        self.assertEqual(run["state"], "done", run)
        log = subprocess.run(["git", "log", "--format=%s", "issue-7"], cwd=self.origin,
                             capture_output=True, text=True).stdout.split("\n")
        self.assertEqual(log[:2], ["fake work", "fake work"])  # both runs' commits

    def test_checkout_has_no_remote(self):
        self.wait_done(self.start())
        wt = os.path.join(self.env["RUNNER_CHECKOUTS_DIR"], "issue-7")
        remotes = subprocess.run(["git", "remote"], cwd=wt, capture_output=True, text=True).stdout
        self.assertEqual(remotes.strip(), "")

    def test_checks_ignore_uncommitted_files(self):
        # A failing test the agent left uncommitted must not fail the runner's check.
        os.environ["PASSING"] = PASSING_TEST
        os.environ["FAILING"] = FAILING_TEST
        run = self.run_script("printf '%s' \"$PASSING\" > test_new.py; git add test_new.py; "
                              "printf '%s' \"$FAILING\" > test_loose.py")
        self.assertEqual(run["state"], "done", run)
        self.assertNotIn("test_loose", run["checks"][0]["output"])

    def test_wow_ui_source_mounted_read_only(self):
        os.environ["RUNNER_SANDBOX"] = "docker"
        os.environ.pop("RUNNER_AGENT_CMD")
        source = os.path.join(self.tmp.name, "wow-ui-source")
        os.makedirs(source)
        with mock.patch.dict(os.environ, {"RUNNER_WOW_UI_SOURCE": source}):
            self.assertIn("%s:/ref/wow-ui-source:ro" % source, agent_command("/x", "n"))
        with mock.patch.dict(os.environ, {"RUNNER_WOW_UI_SOURCE": source + "-missing"}):
            self.assertNotIn("/ref/wow-ui-source", " ".join(agent_command("/x", "n")))

    def test_sandbox_without_token_is_stuck(self):
        os.environ["RUNNER_SANDBOX"] = "docker"
        os.environ.pop("RUNNER_AGENT_CMD")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_OAUTH_TOKEN": ""}):
            run = self.wait_done(self.start())
        self.assertEqual(run["state"], "stuck")
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", run["summary"])
        self.assertFalse(self.branch_pushed())

    def test_sandbox_commands(self):
        os.environ["RUNNER_SANDBOX"] = "docker"
        os.environ.pop("RUNNER_AGENT_CMD")
        cmd = agent_command("/x/issue-7", "factory-run-abc")
        self.assertEqual(cmd[:2], ["docker", "run"])
        self.assertIn("factory-sandbox", cmd)
        self.assertIn("/x/issue-7:/work", cmd)
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", cmd)  # name only: the value stays in the env
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN=", " ".join(cmd))
        with mock.patch("main.subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
            check = run_check("tests", ["python3", "-m", "unittest"], "/c/runner", 5, root="/c")
        full = run.call_args[0][0]
        self.assertEqual(full[full.index("--network") + 1], "none")
        self.assertIn("/c:/work", full)
        self.assertEqual(full[full.index("-w") + 1], "/work/runner")
        self.assertEqual(check["status"], "passed")

    def test_unknown_run_404(self):
        self.assertEqual(call(self.srv.base, "GET", "/runs/nope")[0], 404)

    def test_prompt_qa_defaults_to_none(self):
        base = {"issue": 3, "title": "T", "spec": "S"}
        self.assertIn("### Questions and answers since the spec\nNone", build_prompt(dict(base, qa="")))
        self.assertIn("Use blue.", build_prompt(dict(base, qa="Use blue.")))

    def test_persists_after_restart(self):
        os.environ["FAKE_MODE"] = "timeout"
        os.environ["RUNNER_TIMEOUT"] = "2"
        run_id = self.start(issue=5)
        self.srv.stop()
        self.srv = Server(self.tmp.name + "/state")
        code, run = call(self.srv.base, "GET", "/runs/" + run_id)
        self.assertEqual(code, 200)
        self.assertEqual(run["issue"], 5)
        self.assertEqual(run["state"], "stuck")  # interrupted by restart
        time.sleep(2.5)  # let the orphaned thread finish before cleanup


class SurvivorSetupTest(unittest.TestCase):
    def test_csharp_test_files_count_as_tests(self):
        self.assertTrue(main.is_test_file("projects/Survivor/Tests/GameInfoTests.cs"))
        self.assertTrue(main.is_test_file("projects/Survivor/Tests/Survivor.Tests.csproj"))
        self.assertFalse(main.is_test_file("projects/Survivor/Assets/Scripts/Core/GameInfo.cs"))

    def test_sandbox_restores_the_game_test_packages(self):
        """The sandbox has no network: its NuGet cache must hold the test project's exact versions."""
        root = os.path.dirname(main.HERE)
        pattern = r'<PackageReference Include="([^"]+)" Version="([^"]+)"'

        def refs(rel):
            with open(os.path.join(root, rel)) as f:
                return sorted(re.findall(pattern, f.read()))
        game = refs("projects/Survivor/Tests/Survivor.Tests.csproj")
        self.assertTrue(game)
        self.assertEqual(game, refs("sandbox/nuget/Restore.csproj"))
