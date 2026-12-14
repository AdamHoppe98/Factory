"""Factory runner skeleton: HTTP API with run state.

Endpoints:
  POST /runs        start a run (202 + run_id, 409 if a run is active)
  GET  /runs/{id}   run state, branch, summary, question, tests, log_tail
  GET  /health      200 {"status": "ok"}

A run executes in a background thread: a fresh checkout runner/checkouts/issue-N
on branch issue-N (fetched from the runner's own repo, with no remote), the prompt
from prompts/agent.md, then the agent. By default the agent runs in a Docker
container on the closed network factory-sandbox (see sandbox/), where it reaches
only the model API through the egress proxy. The runner then fetches issue-N back
into its own repo and pushes it from there: the agent never holds a GitHub token,
and the runner never runs git inside the agent's checkout after the agent touched it. On exit code 0 the runner reads the last ```json block
in the log: {"status": "done|question|stuck", "summary", "question", "tests"}.
done and question -> branch pushed to origin, state set to the status.
stuck, a missing or invalid block, an unknown status, a non-zero exit, a timeout
or a push failure -> state "stuck".
State lives in memory and is saved to runner/state/runs.json.

Runner checks (only when the agent reports "done"; they run before the push, on a
clean checkout of the fetched commit, in a container with no network at all):
  1. No commits on issue-N vs the base (origin/main, else main) -> "stuck",
     "Agent reported done but made no commits".
  2. Changed files outside projects/ (factory) -> `python3 -m unittest`
     (in runner/ if it exists, else the worktree root), 5 minute timeout.
  3. Changed .lua files under projects/AdamAddon/ -> `luajit -b` or `luac -p`
     per file. If neither tool is installed the check is "skipped".
  4. Changed files under projects/Survivor/ (Unity game) -> `dotnet test Tests`
     ("csharp-tests", skipped without dotnet), and, if Assets/ changed, "unity-meta":
     every asset has a .meta, no .meta without its asset, no duplicate GUIDs.
  A failed check -> "stuck", "Runner checks failed: <names>", branch NOT pushed.

Extra run fields:
  checks        list of {"name", "status": passed|failed|skipped, "command", "output"};
                output is the last 30 lines. Empty if no check ran.
  flagged       True if the run changed an existing test file (modified, deleted
                or renamed; new test files do not count) or anything in .github/.
  flag_reasons  list of strings, why the run is flagged.
Flagged only warns: the run is still pushed and ends "done".

Env vars (all optional, defaults in brackets):
  RUNNER_PORT           HTTP port [8787]
  RUNNER_STATE_DIR      folder for runs.json [runner/state]
  RUNNER_SANDBOX        "docker" or "off" (agent and checks on the host) [docker]
  RUNNER_AGENT_IMAGE    image for agent and checks [factory-agent]
  RUNNER_WOW_UI_SOURCE  wow-ui-source clone, mounted read-only at /ref/wow-ui-source
                        in the agent container if it exists [~/Developer/wow-ui-source]
  CLAUDE_CODE_OAUTH_TOKEN  passed into the agent container (`claude setup-token`)
  RUNNER_AGENT_CMD      host command that replaces the agent, prompt on stdin
                        (tests and debugging; bypasses the sandbox) [unset]
  RUNNER_TIMEOUT        run timeout in seconds [1800]
  RUNNER_REPO_ROOT      repo the worktrees are made from [parent of runner/]
  RUNNER_CHECKOUTS_DIR  where run checkouts are created [runner/checkouts]
  RUNNER_LOGS_DIR       where run logs are written [runner/logs]
"""
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("RUNNER_PORT", "8787"))
STATE_DIR = os.environ.get(
    "RUNNER_STATE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")
)
ACTIVE_STATES = ("running",)
HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_PATH = os.path.join(os.path.dirname(HERE), "prompts", "agent.md")
DEFAULT_TIMEOUT = 30 * 60
LOG_TAIL_LINES = 30
TEST_TIMEOUT = 5 * 60
LUA_TIMEOUT = 60
ADDON_DIR = "projects/AdamAddon/"
GAME_DIR = "projects/Survivor/"
SANDBOX_NETWORK = "factory-sandbox"
WOW_UI_SOURCE_MOUNT = "/ref/wow-ui-source"
PROXY_URL = "http://factory-proxy:3128"
# Hardening for every container: no Linux capabilities, no privilege gain, a read-only
# image, and limits so a runaway agent can't take the Mac down.
CONTAINER_FLAGS = [
    "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--read-only",
    "--tmpfs", "/tmp:exec", "--tmpfs", "/home/agent:uid=1500,gid=1500",
    "--pids-limit", "512", "--memory", "4g",
]
# File operations and local git only. No push, no network (no WebFetch/curl).
ALLOWED_TOOLS = ",".join([
    "Read", "Edit", "Write", "Glob", "Grep",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)",
    "Bash(git add:*)", "Bash(git commit:*)", "Bash(git show:*)",
    "Bash(ls:*)", "Bash(mkdir:*)", "Bash(python3 -m unittest:*)",
    "Bash(dotnet test:*)", "Bash(dotnet build:*)",
])


def repo_root():
    return os.environ.get("RUNNER_REPO_ROOT") or os.path.dirname(HERE)


def load_prompt_template():
    """Prefer prompts/agent.md from origin/main; fall back to the local file."""
    root = repo_root()
    try:
        git(["fetch", "origin", "main"], root)  # best effort; offline keeps the old origin/main
        r = git(["show", "origin/main:prompts/agent.md"], root)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
    except OSError:
        pass
    with open(PROMPT_PATH) as f:
        return f.read()


def build_prompt(run):
    text = load_prompt_template()
    values = {
        "ISSUE": str(run["issue"]),
        "TITLE": run["title"],
        "SPEC": run["spec"],
        "QA": run["qa"] or "None",
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values.get(m.group(1), m.group(0)), text)


def sandboxed():
    return (os.environ.get("RUNNER_SANDBOX") or "docker") != "off"


def agent_image():
    return os.environ.get("RUNNER_AGENT_IMAGE") or "factory-agent"


def wow_ui_source():
    """The wow-ui-source clone on the host, or None if there is none (T3.3)."""
    path = os.path.expanduser(os.environ.get("RUNNER_WOW_UI_SOURCE") or "~/Developer/wow-ui-source")
    return path if os.path.isdir(path) else None


def docker_run(name, path, network, workdir="/work", extra=()):
    """`docker run` prefix: only `path` is mounted (at /work)."""
    return (["docker", "run", "--rm", "--name", name, "--network", network]
            + CONTAINER_FLAGS + list(extra)
            + ["-v", "%s:/work" % os.path.abspath(path), "-w", workdir, agent_image()])


def agent_command(path, name):
    cmd = os.environ.get("RUNNER_AGENT_CMD")
    if cmd:
        return shlex.split(cmd)
    if not sandboxed():
        return ["claude", "-p", "--model", "sonnet", "--allowedTools", ALLOWED_TOOLS]
    env = ["-i", "-e", "CLAUDE_CODE_OAUTH_TOKEN", "-e", "HTTPS_PROXY=" + PROXY_URL,
           "-e", "HTTP_PROXY=" + PROXY_URL, "-e", "DISABLE_AUTOUPDATER=1",
           "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"]
    source = wow_ui_source()
    if source:  # read-only reference for checking WoW APIs; updated on the host only
        env += ["-v", "%s:%s:ro" % (source, WOW_UI_SOURCE_MOUNT)]
    # The container is the boundary now, so no tool allowlist: the agent may chain
    # commands, run tests and so on, but it can't reach anything but the model.
    return docker_run(name, path, SANDBOX_NETWORK, extra=env) + [
        "claude", "-p", "--model", "sonnet", "--dangerously-skip-permissions"]


def git(args, cwd):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)


def ref_exists(ref, cwd):
    return git(["rev-parse", "--verify", "--quiet", ref + "^{commit}"], cwd).returncode == 0


def base_ref(root):
    """The base the run starts from and is compared with."""
    return "refs/remotes/origin/main" if ref_exists("refs/remotes/origin/main", root) else "refs/heads/main"


def fresh_checkout(path, branch, start, base):
    """A new repo at path with `branch` at `start` and `main` at `base`, fetched from
    the runner's own repo. It has no remote, so nothing in it can reach GitHub.
    Returns an error string or None."""
    root = repo_root()
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path)
    git(["init", "-q", "-b", "factory-init"], path)
    r = git(["fetch", "-q", "--no-tags", root,
             "%s:refs/heads/%s" % (start, branch), "%s:refs/heads/main" % base], path)
    if r.returncode != 0:
        return "git fetch into the checkout failed: " + r.stderr.strip()
    r = git(["checkout", "-q", branch], path)
    if r.returncode != 0:
        return "git checkout failed: " + r.stderr.strip()
    for key in ("user.name", "user.email"):
        value = git(["config", key], root).stdout.strip()
        if value:
            git(["config", key, value], path)
    return None


def prepare_checkout(issue, path):
    """Start from origin/issue-N (a rerun after a question), else a local issue-N
    (Basic A), else the base. Returns (error or None, base ref)."""
    root = repo_root()
    git(["fetch", "origin"], root)  # best effort; offline falls back to local refs
    base = base_ref(root)
    branch = "issue-%s" % issue
    start = next((ref for ref in ("refs/remotes/origin/" + branch, "refs/heads/" + branch)
                  if ref_exists(ref, root)), base)
    return fresh_checkout(path, branch, start, base), base


def collect_branch(path, branch):
    """Fetch the agent's branch into the runner's repo as refs/factory/<branch>.
    Only `git fetch` touches the agent's repo, and it runs no hooks there."""
    ref = "refs/factory/" + branch
    r = git(["fetch", "-q", "--no-tags", os.path.abspath(path), "+refs/heads/%s:%s" % (branch, ref)],
            repo_root())
    return (None, ref) if r.returncode == 0 else ("Could not collect %s from the agent: %s"
                                                   % (branch, r.stderr.strip()), None)


def tail_of(path, lines=LOG_TAIL_LINES):
    try:
        with open(path, errors="replace") as f:
            return "".join(f.readlines()[-lines:])
    except OSError:
        return ""


JSON_BLOCK = re.compile(r"```json[ \t]*\r?\n(.*?)```", re.DOTALL)
STATUSES = ("done", "question", "stuck")


def parse_status(log_path):
    """Read the last ```json block in the log. Returns a dict with status, summary,
    question, tests. Problems give status "stuck" with the reason as summary."""
    def stuck(summary):
        return {"status": "stuck", "summary": summary, "question": "", "tests": ""}

    try:
        with open(log_path, errors="replace") as f:
            blocks = JSON_BLOCK.findall(f.read())
    except OSError:
        blocks = []
    if not blocks:
        return stuck("No status block found in the agent output.")
    try:
        data = json.loads(blocks[-1])
    except ValueError:
        return stuck("Invalid JSON in the status block.")
    if not isinstance(data, dict):
        return stuck("Invalid JSON in the status block: expected an object.")
    status = data.get("status")
    if status not in STATUSES:
        return stuck("Unknown status %r in the status block." % (status,))
    result = {k: "" if data.get(k) is None else str(data[k]) for k in ("summary", "question", "tests")}
    result["status"] = status
    return result


class RunStore:
    """In-memory runs, saved to a JSON file after every change."""

    def __init__(self, state_dir):
        self.path = os.path.join(state_dir, "runs.json")
        self.lock = threading.Lock()
        self.runs = {}
        self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path) as f:
            self.runs = json.load(f).get("runs", {})
        # A restart killed whatever was running; don't block new runs forever.
        for run in self.runs.values():
            if run["state"] in ACTIVE_STATES:
                run["state"] = "stuck"
                run["summary"] = "Runner restarted while this run was active."
        self._save()

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"runs": self.runs}, f, indent=2)
        os.replace(tmp, self.path)

    def update(self, run_id, **fields):
        with self.lock:
            self.runs[run_id].update(fields)
            self._save()

    def create(self, issue, title="", spec="", qa=""):
        """Return the new run, or None if a run is already active."""
        with self.lock:
            if any(r["state"] in ACTIVE_STATES for r in self.runs.values()):
                return None
            run_id = uuid.uuid4().hex[:12]
            run = {
                "run_id": run_id,
                "issue": issue,
                "title": title,
                "spec": spec,
                "qa": qa,
                "state": "running",
                "branch": "issue-%s" % issue,
                "summary": "",
                "question": "",
                "tests": "",
                "log_tail": "",
                "checks": [],
                "flagged": False,
                "flag_reasons": [],
            }
            self.runs[run_id] = run
            self._save()
            return dict(run)

    def get(self, run_id):
        with self.lock:
            run = self.runs.get(run_id)
            return dict(run) if run else None


def changed_files(path, base, head="HEAD"):
    """Files changed on the branch since the merge base: (status letter, path, old path)."""
    r = git(["diff", "--name-status", "-z", "-M", base + "..." + head], path)
    tokens = r.stdout.split("\0")
    files, i = [], 0
    while i < len(tokens) and tokens[i]:
        status = tokens[i][0]
        if status in "RC":
            files.append((status, tokens[i + 2], tokens[i + 1]))
            i += 3
        else:
            files.append((status, tokens[i + 1], None))
            i += 2
    return files


def is_test_file(path):
    name = os.path.basename(path)
    folders = [f.lower() for f in path.split("/")[:-1]]
    stem = os.path.splitext(name)[0]
    return (name.startswith("test_") or name.startswith("test.")
            or stem.endswith(("_test", ".test"))
            or (name.endswith(".cs") and stem.endswith(("Test", "Tests")))
            or "tests" in folders or "test" in folders)


def flag_reasons(files):
    """Warnings only: existing test files changed, and .github/ edits."""
    reasons = []
    for status, path, old in files:
        before = old or path  # the path the file had on the base
        if status in "MDR" and is_test_file(before):
            reasons.append("Existing test file changed (%s): %s" % (status, before))
        if path.startswith(".github/") or before.startswith(".github/"):
            reasons.append("Edit in .github/: %s" % path)
    return reasons


def tail_lines(text, lines=LOG_TAIL_LINES):
    return "\n".join(text.splitlines()[-lines:])


def run_check(name, cmd, cwd, timeout, root=None):
    """Run one command and return a check dict with the last 30 lines of output.
    Sandboxed: in a container with no network, with `root` mounted at /work."""
    full = cmd
    container = None
    if sandboxed():
        container = "factory-check-" + uuid.uuid4().hex[:8]
        rel = os.path.relpath(cwd, root) if root else "."
        workdir = "/work" if rel == "." else "/work/" + rel
        full = docker_run(container, root or cwd, "none", workdir=workdir) + cmd
    try:
        r = subprocess.run(full, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=timeout)
        status, output = ("passed" if r.returncode == 0 else "failed"), r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        status, output = "failed", "Timed out after %s seconds." % timeout
        if container:
            subprocess.run(["docker", "rm", "-f", container], capture_output=True)
    except OSError as e:
        status, output = "failed", "Could not run command: %s" % e
    return {"name": name, "status": status, "command": " ".join(cmd), "output": tail_lines(output)}


def lua_command():
    """Return a function file -> command for the first Lua tool on PATH, or None.
    The sandbox image always has luajit."""
    if sandboxed() or shutil.which("luajit"):
        return lambda f: ["luajit", "-b", f, os.devnull]
    if shutil.which("luac"):
        return lambda f: ["luac", "-p", f]
    return None


def unity_meta_check(project):
    """Unity needs a .meta (with a unique GUID) next to every file and folder in Assets/."""
    assets = os.path.join(project, "Assets")
    problems, guids = [], {}
    for dirpath, dirnames, filenames in os.walk(assets):
        names = set(dirnames) | set(filenames)
        for name in sorted(names):
            rel = os.path.relpath(os.path.join(dirpath, name), project)
            if name.endswith(".meta"):
                if name[:-5] not in names:
                    problems.append("Orphan .meta (no asset): " + rel)
                    continue
                with open(os.path.join(dirpath, name), errors="replace") as f:
                    m = re.search(r"^guid: *([0-9a-f]{32})\s*$", f.read(), re.M)
                if not m:
                    problems.append("No valid guid in " + rel)
                elif m.group(1) in guids:
                    problems.append("Duplicate guid in %s and %s" % (guids[m.group(1)], rel))
                else:
                    guids[m.group(1)] = rel
            elif not name.startswith(".") and name + ".meta" not in names:
                problems.append("Missing .meta for " + rel)
    return {"name": "unity-meta", "status": "failed" if problems else "passed",
            "command": "runner: .meta check of %s/Assets" % os.path.basename(project),
            "output": tail_lines("\n".join(problems) or "%d assets, all with a .meta." % len(guids))}


def run_checks(path, files):
    checks = []
    if any(not p.startswith("projects/") for _, p, _ in files):
        runner_dir = os.path.join(path, "runner")
        cwd = runner_dir if os.path.isdir(runner_dir) else path
        checks.append(run_check("tests", ["python3", "-m", "unittest"], cwd, TEST_TIMEOUT, root=path))
    lua = [p for s, p, _ in files if s != "D" and p.startswith(ADDON_DIR) and p.endswith(".lua")]
    if lua:
        make_cmd = lua_command()
        if make_cmd is None:
            checks.append({"name": "lua-syntax", "status": "skipped", "command": "luajit -b / luac -p",
                           "output": "No luajit or luac on PATH."})
        else:
            results = [run_check("lua-syntax", make_cmd(f), path, LUA_TIMEOUT, root=path) for f in lua]
            checks.append({
                "name": "lua-syntax",
                "status": "failed" if any(c["status"] == "failed" for c in results) else "passed",
                "command": "; ".join(c["command"] for c in results),
                "output": tail_lines("\n".join(c["output"] for c in results if c["output"])),
            })
    game = [p for _, p, _ in files if p.startswith(GAME_DIR)]
    if game:
        project = os.path.join(path, GAME_DIR.rstrip("/"))
        if sandboxed() or shutil.which("dotnet"):
            checks.append(run_check("csharp-tests", ["dotnet", "test", "Tests"], project, TEST_TIMEOUT, root=path))
        else:
            checks.append({"name": "csharp-tests", "status": "skipped", "command": "dotnet test Tests",
                           "output": "No dotnet on PATH."})
        if any(p.startswith(GAME_DIR + "Assets/") for p in game):
            checks.append(unity_meta_check(project))
    return checks


def execute_run(store, run):
    """Run the agent for one run and record the outcome. Never raises."""
    run_id, issue, branch = run["run_id"], run["issue"], run["branch"]
    log_dir = os.environ.get("RUNNER_LOGS_DIR") or os.path.join(HERE, "logs")
    log_path = os.path.join(log_dir, "issue-%s-%s.log" % (issue, run_id))

    def finish(state, summary, **extra):
        store.update(run_id, state=state, summary=summary, log_tail=tail_of(log_path), **extra)

    try:
        os.makedirs(log_dir, exist_ok=True)
        co_dir = os.environ.get("RUNNER_CHECKOUTS_DIR") or os.path.join(HERE, "checkouts")
        path = os.path.join(co_dir, branch)
        err, base = prepare_checkout(issue, path)
        if not err and sandboxed() and not os.environ.get("RUNNER_AGENT_CMD") \
                and not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
            err = "CLAUDE_CODE_OAUTH_TOKEN is not set, so the sandboxed agent can't log in."
        if err:
            with open(log_path, "w") as f:
                f.write(err + "\n")
            return finish("stuck", err)
        timeout = float(os.environ.get("RUNNER_TIMEOUT") or DEFAULT_TIMEOUT)
        container = "factory-run-" + run_id
        with open(log_path, "w") as log:
            proc = subprocess.Popen(
                agent_command(path, container), cwd=path, stdin=subprocess.PIPE, stdout=log,
                stderr=subprocess.STDOUT, text=True, start_new_session=True,
            )
            threading.Thread(target=_feed, args=(proc, build_prompt(run)), daemon=True).start()
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                if sandboxed():  # killing `docker run` doesn't stop the container
                    subprocess.run(["docker", "rm", "-f", container], capture_output=True)
                proc.wait()
                log.write("\n[runner] killed after %s seconds\n" % timeout)
                return finish("stuck", "Agent killed after timeout (%s s)." % timeout)
        if code != 0:
            return finish("stuck", "Agent exited with code %s." % code)
        result = parse_status(log_path)
        extra = {"question": result["question"], "tests": result["tests"]}
        if result["status"] == "stuck":
            return finish("stuck", result["summary"], **extra)
        root = repo_root()
        err, head = collect_branch(path, branch)
        if err:
            return finish("stuck", err, **extra)
        if result["status"] == "done":
            if git(["rev-list", "--count", base + ".." + head], root).stdout.strip() in ("", "0"):
                return finish("stuck", "Agent reported done but made no commits.", **extra)
            files = changed_files(root, base, head)
            # Check what was committed, not the agent's working tree.
            check_path = path + "-check"
            err = fresh_checkout(check_path, branch, head, base)
            if err:
                return finish("stuck", err, **extra)
            checks = run_checks(check_path, files)
            reasons = flag_reasons(files)
            extra.update(checks=checks, flagged=bool(reasons), flag_reasons=reasons)
            failed = [c["name"] for c in checks if c["status"] == "failed"]
            if failed:
                return finish("stuck", "Runner checks failed: %s" % ", ".join(failed), **extra)
        push = git(["push", "origin", "%s:refs/heads/%s" % (head, branch)], root)
        with open(log_path, "a") as log:
            log.write("\n[runner] git push origin %s:\n%s%s" % (branch, push.stdout, push.stderr))
        if push.returncode != 0:
            return finish("stuck", "Agent reported %s but git push failed." % result["status"], **extra)
        finish(result["status"], result["summary"], **extra)
    except Exception as e:  # keep the run from staying "running" forever
        finish("stuck", "Runner error: %s" % e)


def _feed(proc, prompt):
    try:
        proc.stdin.write(prompt)
        proc.stdin.close()
    except (BrokenPipeError, OSError):
        pass


class Handler(BaseHTTPRequestHandler):
    store = None  # set in make_server

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok"})
        m = re.fullmatch(r"/runs/([^/]+)", self.path)
        if m:
            run = self.store.get(m.group(1))
            if run:
                return self._send(200, run)
            return self._send(404, {"error": "run not found"})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/runs":
            return self._send(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw) if raw.strip() else {}
        except ValueError:
            return self._send(400, {"error": "body must be JSON"})
        if not isinstance(body, dict):
            return self._send(400, {"error": "body must be a JSON object"})
        issue = body.get("issue")
        if isinstance(issue, str) and issue.isdigit():
            issue = int(issue)
        if isinstance(issue, bool) or not isinstance(issue, int) or issue < 1:
            return self._send(400, {"error": "issue (positive number) is required"})
        fields = {k: str(body.get(k) or "") for k in ("title", "spec", "qa")}
        run = self.store.create(issue, **fields)
        if run is None:
            return self._send(409, {"error": "a run is already active"})
        threading.Thread(target=execute_run, args=(self.store, run), daemon=True).start()
        self._send(202, {"run_id": run["run_id"], "state": run["state"]})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


def make_server(port=PORT, state_dir=STATE_DIR):
    handler = type("BoundHandler", (Handler,), {"store": RunStore(state_dir)})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


if __name__ == "__main__":
    server = make_server()
    print("runner listening on http://127.0.0.1:%d" % server.server_address[1])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
