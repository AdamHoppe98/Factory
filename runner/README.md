# Runner

A small Python HTTP server (`runner/main.py`, stdlib only) that runs the coding agent for one issue at a time. n8n calls it to start a run and to poll the result.

Per run it creates a fresh checkout `runner/checkouts/issue-N` on branch `issue-N` (from `origin/issue-N` if it exists, else `origin/main`; no git remote), builds the prompt from `prompts/agent.md`, and runs `claude -p` (Sonnet) **in a sandbox container** that can reach only the model (see `sandbox/README.md`). It then reads the agent's final JSON status block, fetches `issue-N` from the checkout into its own repo and pushes it from there. Only one run is active at a time.

## Start

```bash
scripts/start-runner.sh
```

Keep the terminal open. The script refuses to start if port 8787 is taken, runs `git pull --ff-only`, loads `.env`, starts the sandbox (`docker compose -f sandbox/compose.yml up -d --build`), then starts `python3 runner/main.py`. `.env` must hold `CLAUDE_CODE_OAUTH_TOKEN` (from `claude setup-token`). From n8n in Docker the runner is at `http://host.docker.internal:8787`.

After changing runner/ code, restart the runner with scripts/start-runner.sh.

`prompts/agent.md` is read from `origin/main` (`git show origin/main:prompts/agent.md`) on every run, so merged prompt changes apply without a pull. If that fails (offline, no `origin/main`), the local file is used.

## API

| Endpoint | Description |
| --- | --- |
| `POST /runs` | Start a run. Body: JSON with `issue` (required number) and optional `title`, `spec`, `qa`. Returns `202` with `run_id` and `state`, `400` on a bad body, `409` if a run is active. |
| `GET /runs/{id}` | Run state: `state`, `branch`, `summary`, `question`, `tests`, `log_tail`, `checks`, `flagged`, `flag_reasons`. `404` if unknown. |
| `GET /health` | `200` with `status: ok` |

`state` is `running`, `done`, `question` or `stuck`. A timeout, a non-zero exit, a missing status block or a failed push gives `stuck`.

## Runner checks

The runner does not trust the agent's own "tests pass". When the agent reports `done`, the runner checks the work **before** the push. The checks run on a clean checkout of the committed branch (uncommitted files don't count), in a container with no network:

1. **Commits:** no commit on `issue-N` vs the base (`origin/main`, else `main`) gives `stuck` with "Agent reported done but made no commits."
2. **Tests:** if files outside `projects/` changed, it runs `python3 -m unittest` (in `runner/` if that folder exists, else the repo root), 5 minute timeout.
3. **Lua syntax:** for each changed `.lua` file under `projects/AdamAddon/` it runs `luajit -b <file> /dev/null`, In the sandbox luajit is always there. With `RUNNER_SANDBOX=off` it falls back to `luac -p`, and with neither tool the check is `skipped`.
4. **C# tests (Survivor):** if files under `projects/Survivor/` changed, it runs `dotnet test Tests` in that folder (5 minute timeout). The sandbox image has the .NET SDK and the NuGet packages, since the check has no network. Without `dotnet` on the host (`RUNNER_SANDBOX=off`) the check is `skipped`.
5. **Unity .meta files:** if files under `projects/Survivor/Assets/` changed, the runner itself checks that every file and folder there has a `.meta`, that every `.meta` has its asset, and that no GUID is used twice. Unity breaks references without them, and the agent can't open Unity to notice.

A failed check gives `stuck` with "Runner checks failed: <names>", and the branch is **not** pushed.

New run fields:

- `checks`: list of `{name, status, command, output}`. `name` is `tests`, `lua-syntax`, `csharp-tests` or `unity-meta`, `status` is `passed`, `failed` or `skipped`, `output` is the last 30 lines. Empty if no check ran.
- `flagged`: `true` if the run modified, deleted or renamed an existing test file, or changed anything in `.github/`. New test files do not count.
- `flag_reasons`: list of strings, one per reason.

`flagged` only warns: the branch is still pushed and the state is `done`. Adam sees it in the PR.

```bash
curl http://localhost:8787/health
curl -X POST localhost:8787/runs -d '{"issue": 20, "title": "...", "spec": "..."}'
```

## Environment variables

All are optional except the token:

- `RUNNER_PORT`: listen port (default `8787`)
- `RUNNER_TIMEOUT`: seconds before a run is stopped (default `1800`)
- `CLAUDE_CODE_OAUTH_TOKEN`: the agent's model login, passed into the container by name. Required unless `RUNNER_SANDBOX=off`.
- `RUNNER_SANDBOX`: `docker` (default) or `off` (agent and checks on the host, as in Basic B)
- `RUNNER_AGENT_IMAGE`: image for the agent and the checks (default `factory-agent`)
- `RUNNER_WOW_UI_SOURCE`: wow-ui-source clone (default `~/Developer/wow-ui-source`). If it exists, it is mounted read-only at `/ref/wow-ui-source` in the agent container, and `start-runner.sh` pulls it first.
- `RUNNER_AGENT_CMD`: a host command that replaces the agent, bypassing the sandbox; the prompt goes to stdin (used in tests)
- `RUNNER_REPO_ROOT`: repo root (default: parent of `runner/`)
- `RUNNER_CHECKOUTS_DIR`: checkout folder (default `runner/checkouts`)
- `RUNNER_LOGS_DIR`: log folder (default `runner/logs`)
- `RUNNER_STATE_DIR`: run state folder (default `runner/state`, saved as `runs.json`)
