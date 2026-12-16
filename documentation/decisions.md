# Decisions and Q&A log

Short notes for the final report. Add a line whenever a choice about the factory is made.
Format: date – question / decision – answer – why.

## Planning session 2026-11-19

| # | Question | Answer | Why / notes |
|---|---|---|---|
| Q1 | The assignment says one repo, but the target is the separate AdamAddon repo. How do we handle that? | AdamAddon goes in as a subfolder, `projects/AdamAddon`. | Follows the assignment: one repo, one board for n8n. |
| Q2 | Plain copy or git subtree? | `git subtree`, after Adam pushes the changes from his home PC to AdamAddon. | Keeps history, `git subtree pull` brings in later changes, and `git subtree push` can send merged work back. |
| Q3 | Which model for the AI refinement step? | Ollama `qwen3:8b`, local. | No Anthropic API key yet. Free. Can compare with the Claude API later (report: capability vs cost). |
| Q4 | Coding agent and runner location? | Claude Code (`claude -p`), runner as a Python service on the Mac host. | Reuses the existing login and git credentials. n8n in Docker reaches it at `host.docker.internal`. Docker isolation is an Advanced candidate. |
| Q5 | Agent model and billing? | Sonnet, Claude subscription. | Fast and easy on usage limits. Fits small tasks. |
| Q6 | n8n MCP server? | Its own task (T0.3): a setup guide that Adam follows. | The config can't be copied from the other project. A guide also documents the setup for the report. |
| Q7 | Polling interval? | Every 1 minute. | Fast feedback during demos, and far below GitHub's rate limit. |
| Q8 | Docs language? | English. | Matches the assignment and the code. |

## Design decisions (made by Claude, open to change)

| # | Decision | Why |
|---|---|---|
| D1 | Bot comments carry hidden markers (`<!-- factory:spec -->` and so on). | n8n posts as Adam's account. The marker is how it tells its own comments from Adam's answers. |
| D2 | The refined spec is posted as a comment, and the original issue body is left as written. | Keeps Adam's rough idea visible. The latest spec comment is what the agent gets. |
| D3 | The agent ends every run with a JSON status block (`done`/`question`/`stuck`). | The runner can parse it reliably. The assignment asks for an explicit end state. |
| D4 | Every spec has a `Target:` field (`factory` or `projects/AdamAddon`). | One repo, two projects. Later the runner can enforce a path fence. |
| D5 | The runner uses a git worktree per run and continues an existing `issue-N` branch after a question. | The agent doesn't touch Adam's working copy, and a retry keeps earlier progress. |
| D6 | In Basic B, n8n opens the PR (not the agent). | The assignment says "the factory opens the pull request". The agent then never needs PR rights. |

## 2026-11-19 – Plan approved
Adam approved `PLAN.md`. The only change: T0.3 became a setup guide instead of a copied config.

## 2026-11-19 – T0.2 labels
- Label colors follow the assignment diagram: orange = Adam acts, purple = AI works, pink = n8n moves the task. The script uses `--force`, so it is safe to re-run.
- GitHub's default labels (bug, enhancement, …) are kept. They aren't states, and n8n ignores them.

## 2026-11-19 – T0.3 n8n MCP
- Recommended MCP: the community `n8n-mcp` (npx, n8n API key). It can create and update workflows and knows the n8n node schemas. n8n's built-in MCP (n8n 2.44.4) is documented as an alternative, since it is aimed at running workflows.
- The MCP is added with `claude mcp add --scope local`, so the key stays in `~/.claude.json` and out of the repo.
- Checked: Ollama is reachable from the n8n container at `host.docker.internal:11434` (part of T0.4).
- Problem: the first connect timed out. n8n-mcp prints a telemetry banner on stdout, and the first npx download is slow. Fix: `N8N_MCP_TELEMETRY_DISABLED=true`, and the guide now covers it. (Report: an example of tooling friction.)
- Problem: after the restart the MCP connected, but the health check failed with "SSRF protection: Localhost access is blocked in strict mode". n8n-mcp blocks private addresses by default. Fix: `WEBHOOK_SECURITY_MODE=moderate`, which allows localhost and still blocks other private IPs. We chose it over `permissive` because only localhost is needed. Guide updated. (Report: a second example of tooling friction, where a secure default clashes with a local setup.)
- Verified: `n8n_health_check` is ok (n8n-mcp 2.103.2) and `n8n_list_workflows` works. Adam archived the old workflows from an earlier project, so n8n starts clean for WF1–WF4. n8n's built-in MCP stays unconfigured, since we don't need it.

## 2026-11-19 – T0.4 n8n prerequisites
- GitHub access for n8n uses a fine-grained token limited to `AdamHoppe98/Factory`: Issues and Pull requests read/write, Contents read-only. Why: least privilege. n8n never pushes code (the runner pushes with Adam's own git login), so Contents write isn't needed. `gh auth token` was rejected because it can reach every repo. Guide: `documentation/n8n-github-credential.md`.
- The n8n credential is named `GitHub Factory`. Workflows refer to it by that name, so the token can be rotated without changing any workflow.
- Smoke test (execution 26): a temporary webhook workflow read the Factory issues with the `Github Factory` credential and sent a prompt to `qwen3:8b` at `host.docker.internal:11434`. Ollama answered `OK` in about 6 s, cold start included. Then the workflow was deleted.
- Limit: Factory is a public repo with no issues yet, so the read only proves the token is valid (a bad token gives 401). It doesn't prove the Factory-only scope or the write permissions. The write path still needs a test.
- Tooling note: n8n won't delete an active workflow, so the MCP has to deactivate it first.
- Write test (execution 27): creating the issue worked (#1), but GitHub quietly dropped the `Ideas` label, and the comment failed with 403 "Resource not accessible by personal access token". So the token lacks Issues write on Factory. On a public repo, anyone can open an issue, so the create step proved nothing. #1 was closed by hand with `gh`. (Report: the read test alone would have missed this, so it's worth testing writes explicitly.)
- Adam fixed the token permissions. Rerun (issue #2): n8n created the issue with the `Ideas` label, posted a `factory:status` comment, swapped the label to `Done` and closed the issue. Checked on GitHub with `gh`. The temporary workflow was deleted. T0.4 is done.

## 2026-11-24 – T0.5 AdamAddon subtree
- Added with `git subtree add --prefix=projects/AdamAddon adamaddon main`, without `--squash`, so the addon's full history is kept in Factory (as the plan says). Remote name: `adamaddon`.
- Imported AdamAddon `main` at `12d5364`. The branch `feature/spellpower-tooltip` on AdamAddon was not imported; only `main` counts.
- Sync later with `git subtree pull --prefix=projects/AdamAddon adamaddon main`, and push changes back with `git subtree push`.

## 2026-11-24 – T1.1 spec template and issue template
- Spec sections: Target, Goal, Why, Scope (in/out), Constraints, Acceptance criteria, How to test, Open questions. They cover what the assignment asks for (what, why, constraints, checkable criteria) plus what the agent and Adam's QA need.
- Short Markdown headings with `<placeholders>`, not JSON or YAML. Why: qwen3:8b follows a filled-in example more reliably than a schema, and the same text is easy for Adam to read on GitHub.
- Acceptance criteria are checkboxes that must be yes/no checks. That gives the agent a clear definition of done and gives Adam a QA checklist on the PR.
- "How to test" covers both the agent's tests and Adam's manual check. AdamAddon is a WoW addon and can't run outside the game, so most of its QA is manual.
- "Open questions" lets the AI step ask Adam questions inside the spec comment (assignment step 2). "None" means the spec is ready.
- "Only change files inside the Target" is a fixed constraint in every spec (D4).
- The issue template auto-applies the `Ideas` label, so a new idea enters the factory without a manual label step. Its fields (What, Why, Target) are optional hints. The AI step fills the gaps.

## 2026-11-24 – T1.2 refine prompt
- `prompts/refine.md` holds a `{{SPEC_TEMPLATE}}` placeholder, and the caller fills in `templates/spec-template.md`. The template then lives in one place only.
- The prompt input has three parts: `ISSUE`, `PREVIOUS SPEC` and `COMMENTS`. The same prompt handles the first refine and every re-refine after Adam comments.
- The prompt includes a short description of both projects with hard facts (runner port 8787, the 30-minute limit, the addon's `Features/` layout). Why: in v1, qwen3:8b made up port 8080 for the runner. Once the fact was in the prompt, it used 8787.
- Rule "don't invent facts, write `Assumption:` and ask". Without thinking, qwen3:8b ignored it: a vague idea got "Open questions: None", and it picked a Target without asking.
- Decision: WF1 calls Ollama with `think: true`. It follows the rules better (asks about the target and asks real questions). The cost is about 45–55 s per spec instead of 10–30 s, which is fine with polling every minute. Temperature 0.2.
- Known limit: even with thinking, the model adds small unasked details (data persistence, "existing UI framework"). Adam's review in `Ready for approval` is the control for that. (Report: a small local model needs a human gate. The spec review is where it pays off.)
- `scripts/try-refine.py` runs the prompt outside n8n. It can be reused later to compare qwen3:8b with the Claude API (Phase 3). Results: `documentation/examples/refine-example.md`.

## 2026-11-24 – Commit and push rule
- Adam: interactive Claude sessions may commit and push on their own judgment, `main` included. Why: this is an AI-focused project, and asking every time slows the work down. Factory agent runs still only push `issue-N` branches, and Adam still merges every PR. CLAUDE.md updated.

## 2026-11-24 – T1.3 WF1 Refine
- WF1 polls every minute and refines **one** issue per run: an `Ideas` issue, or a `Ready for approval` issue with a comment from Adam after the latest spec. The oldest issue goes first. Why: Ollama handles one request at a time anyway, and one issue per run keeps the execution log easy to read.
- The label is set to `Refining` before the model runs. A run takes about a minute, and the next poll skips issues in `Refining`, so the same issue isn't refined twice.
- If Ollama fails (after 1 retry), the issue goes back to its old label, and the next poll tries again. `Refining` never gets stuck because of an Ollama error.
- Labels are set with `PUT /issues/N/labels`. It replaces all labels in one call, keeps non-state labels (such as `bug`) and swaps only the state label. The native GitHub node's label field can't build a list from an expression.
- GitHub calls use HTTP Request with the `Github Factory` credential when the GitHub node has no matching operation (listing comments, reading a raw file). Posting the spec uses the native GitHub node.
- The prompt and the template are read from `main` through the GitHub API on every run. A prompt change goes live when Adam merges it, with no re-import in n8n. (Answers the T1.2 question: Adam agreed.)
- The author filter (only `AdamHoppe98` issues and comments) is already in WF1, because it costs one condition. T2.7 still covers the other workflows.
- Adam activates WF1 in n8n. The auto-mode permission check blocked Claude from activating it, which matches the rule that putting a workflow live is Adam's QA step. Claude creates the workflow inactive in n8n, and the JSON goes in by PR.
- Test with issue #3, after Adam activated WF1: `Ideas` → `Refining` → `Ready for approval` with a spec in 42 s (execution 29). Polls with nothing to do take about 1 s (executions 30–32) and don't refine #3 again. A comment from Adam sent #3 back through `Refining`, and the new spec in about 80 s (execution 33) used the comment: tooltip instead of a page, the named WoW API, no saved settings, questions cleared. The run after that did nothing, so there's no loop.
- Spec quality on #3 (report): the first spec planned an `AdamAddonDB` schema change nobody asked for, and its open questions were technical ("which API?"), not questions for Adam. The second spec kept an old test step (`/adam bagspace`) that no longer fit. This matches the T1.2 finding: Adam's review in `Ready for approval` is needed.

## 2026-11-25 – T1.4 WF2 Start task (Basic A)
- WF2 polls every minute. If any open issue is `Building`, it does nothing. Otherwise it takes Adam's oldest `Approved` issue, sets `Building` and posts a `factory:status` comment with the command `scripts/run-manual.sh N` (written in T1.6). Why: the assignment says one task is built at a time, and the oldest goes first, like a queue.
- The label is set before the comment, so the next poll sees `Building` and doesn't start a second task.
- The "only one Building" check counts every open issue, not only Adam's, because the limit is about the machine, not the author.
- A small Code node holds the rule. It needs all issues at once (is anything Building, then sort and take the first), which would otherwise take Filter + Aggregate + IF + Sort + Limit.
- In Basic A, Adam moves the task on by hand after the run (PR → WF3, question → comment and `Approved`, failure → `Stuck`). T2.4 replaces the comment with `POST /runs`.
- Claude doesn't set `Approved`, not even on test issues. The auto-mode permission check blocked it, which enforces the "only Adam approves" rule. Claude creates the test issues, and Adam approves them.
- **Bug found in the WF2 test (WF1, race condition):** WF1 set labels with `PUT`, which replaces all labels with a list read before the model ran. Adam added `Approved` to #5 at 07:34:53 while WF1 was refining it, and at 07:35:01 WF1 overwrote it with `Ready for approval`. (Report: a real race between the human and the factory, found by testing, not by reading the code.)
- Fix in WF1 and WF2: every state change is a guarded move. `DELETE` the old state label, then add the new one only if the old one was there (HTTP 200) and no other state label is set. A label Adam sets during a run always wins. Non-state labels are never touched, so the `otherLabels` snapshot is gone.
- The permission check also blocks Claude from updating a live workflow in n8n. So Claude creates new workflows inactive, and Adam imports changes to existing ones from the PR JSON. That matches the "import is QA" rule.
- WF2 itself worked on its first scheduled run: #6 was the only `Approved` issue, became `Building` and got the run-command comment (execution 69).
- Test after Adam imported the fix: #5 `Approved` stayed waiting while #6 was `Building`. After #6 was closed, #5 became `Building` with the run command within about 60 s. One task at a time works.
- In n8n, the import swapped the IDs: WF1 Refine is now `hlHnpqcmA3FWN14F` and WF2 Start task is `5jO4gJgmN7w72ETv`. Workflows are matched by name, not by ID, so nothing depends on it.

## 2026-11-25 – T1.5 WF3 Track PRs
- WF3 polls every minute and reads three lists: open issues, issues closed in the last 2 days, and open PRs. A Code node joins them by issue number and lists the moves. Each move uses the same guarded label move as WF1 and WF2.
- Closed issue with a state label other than `Done` → `Done`. That covers a merged PR (`Closes #N` closes the issue) and an issue Adam closes himself. The 2-day window keeps the list short, and an issue already at `Done` drops out.
- Open PR from `issue-N` → `Your QA`, but **only from `Building`**, and only if the PR changed after WF2's latest "Building" comment. Why: when Adam sends a task back from `Your QA` to `Approved`, the PR stays open. A plain "open PR → Your QA" rule would undo Adam's choice on the next poll, or skip the rebuild as soon as WF2 starts it.
- A closed PR that wasn't merged changes nothing. The issue stays where it is, and Adam decides (`Approved` to retry, or close the issue).
- The list nodes always output data, so an empty list (for example no open PRs) doesn't stop the run before the `Done` moves.
- Test after Adam activated WF3: the closed test issues #3, #5 and #6 got `Done` on the first run. Test issue #8 (`Building`, via WF2) moved to `Your QA` about 30 s after a PR from `issue-8` was opened (PR #10). The PR was closed without merging, and then #8 was closed. #8 got `Done` within about 50 s.

## 2026-11-25 – T1.6 agent prompt and manual run
- `prompts/agent.md` has `{{ISSUE}}`, `{{TITLE}}`, `{{SPEC}}` and `{{QA}}` placeholders. The runner (T2.2) will fill in the same file, so Basic A and Basic B give the agent the same prompt.
- Agent rules: stay on `issue-N` and don't push (the factory pushes), only change files in the Target, ask with status `question` instead of guessing when it changes what gets built, test the work, and end with the JSON status block from CLAUDE.md.
- There's no Lua interpreter on the Mac, so the prompt tells the agent to reread its Lua changes and list in-game test steps, rather than claim tests it can't run. (Report: AdamAddon QA is mostly manual.)
- `scripts/run-manual.sh N` uses the latest `factory:spec` comment, plus the agent's `factory:question` comments and Adam's comments after it as Q&A. Status comments are left out.
- It runs in a git worktree at `runner/worktrees/issue-N` (git-ignored), the same place the runner will use. Adam's main checkout is never switched to another branch. An existing local or pushed `issue-N` branch is continued, so a task sent back to `Approved` builds on its earlier work.
- Claude Code runs interactively (`claude --model sonnet "<prompt>"`), so in Basic A Adam watches and approves each tool call. Afterwards the script offers to push the branch and open the PR with `Closes #N`, and WF3 then sets `Your QA`.
- Guards: the script refuses an issue that isn't `Building`, or that has no spec. `--dry-run` prints the prompt. Checked on #3 (uses the newer of the two specs, no placeholders left), #3 without dry-run (stopped: not Building) and #8 (stopped: no spec).

## 2026-11-25 – T1.7 questions during a manual run
- First real run (#11): the agent asked a question, and Adam answered it in the Claude Code CLI. That works in Basic A, because the session keeps the context, but the Q&A is then missing from GitHub: no trace for the evaluation, and a later run of the same issue wouldn't know the answer.
- Rule for Basic A: if Adam answers in the CLI, the question is copied to the issue as a `factory:question` comment and the answer as Adam's plain comment, so `run-manual.sh` includes it as Q&A next time. The full loop (`Waiting for you` → comment → `Approved` → new run) is automated in Basic B by WF4 and WF1 v2.
- Bugs in `run-manual.sh` found on the first real run: (1) `gh pr create` failed with "No default remote repository", because Factory has two remotes since the subtree (`origin`, `adamaddon`). Fix: every `gh` call names `--repo AdamHoppe98/Factory`. (2) The commit list was empty, because `git log` opened the pager (`LESS=-R`) and the screen was cleared. Fix: `git --no-pager`. The PR for #11 was opened by hand.

## 2026-11-25 – T1.8 AdamAddon sync Action (new task)
- Question (Adam): pushing addon changes back to AdamAddon is a manual `git subtree push` after every merge. Can it be part of the workflow? Answer: yes, as a GitHub Action, added to the plan as T1.8.
- Why an Action: it runs at the moment that matters (the push to `main` after a merge), needs no laptop or chat, and shows failures as a red ✗. n8n can't do it (Docker, no git). A script would still be a step to forget.
- Never force-push. If AdamAddon has commits Factory doesn't have, the push fails, and Adam runs `git subtree pull` once. New rule: addon changes go through Factory (CLAUDE.md updated). The gaming PC only pulls.
- Token: fine-grained, Contents write on AdamAddon only, stored as the Actions secret `ADAMADDON_TOKEN`. Checkout uses `persist-credentials: false` so the Factory token doesn't override it.
- Checked locally: `git subtree split` of Factory `main` gives `12d5364`, AdamAddon's exact `main`, because the subtree was added without `--squash`. The split of `issue-11` is one new commit on top of it. So the Action's push is a plain fast-forward.
- Run 2 (#12): at the end, the agent said "the PR is ready for merge", but the PR is only created after Claude Code exits and the script pushes. Cause: the prompt said the factory opens the PR, but not when. Fix: `agent.md` now says the PR only exists after the run and must never be called ready. `run-manual.sh` adds a manual-run line that makes the agent end with "Type /exit. The script then pushes issue-N and opens the PR." That line stays out of `agent.md`, because the Basic B runner has no chat. (Report: the agent fills gaps in its context with plausible claims, so the prompt has to state the process explicitly.)
- Runner skeleton (#12): stdlib `http.server` only (no dependencies, Python 3.9). State is saved to `runner/state/runs.json`, created on first write. Runs stay `running` in the skeleton (no execution yet), so on startup any `running` run is marked `stuck`, otherwise a restart would never allow a new run. `POST /runs` takes an optional JSON body with `issue`; branch is `issue-N`. Listens on 127.0.0.1:8787 (Docker Desktop reaches it via `host.docker.internal`).
- T1.8 setup slip: the guide said to run `gh secret set` through Claude Code's `!` prefix. The token was pasted as the secret's name, so GitHub rejected it (422), but the token was then in the chat transcript and had to be regenerated. Guide changed: set secrets in a separate terminal, and paste the value only at the prompt. (Report: secrets and an AI chat need a clear boundary. The guide should never route a secret through the chat.)
- T1.8 test: Adam set `ADAMADDON_TOKEN` in a separate terminal, and Claude started the Action by hand (run 45612022719, green). AdamAddon `main` is now `22f9c55` "Restyle Blizzard chat frames… (#11)", a fast-forward on `12d5364`, and it equals the subtree split of Factory `main`. From now on the Action runs by itself after each merge that touches `projects/AdamAddon`.

## 2026-11-25 – Assignment version 2
- Adam added `Exam.project.description-version.2.md`. Only the Advanced part changed: two required parts (the runner checks the agent's work and tests itself, with a `Flagged` label for changed tests or `.github/`; the agent in a container on a closed network, and only the runner pushes) and a list of extensions (Neo4j memory, MCP `search_past_tasks`, AI review, review comments back to the agent, metrics).
- PLAN Phase 3 updated: T3.1 runner checks and T3.2 container are required tasks. Adam picks the extensions after Basic B, as before.
- No change to the T2.2 issue that is about to be built. Its "no push for the agent" and "configurable agent command" already fit T3.2.
- Open point for T3.1: AdamAddon has no tests and the Mac has no Lua interpreter. The runner needs some check for addon tasks, for example `luac -p` in the container.
- Review of PR #16 (T2.2, built by the factory from #15): 11/11 tests pass. Real smoke run with `claude -p` against a sandbox clone whose `origin` is a local bare repo: `done` in 15 s, file committed by the agent, branch pushed by the runner, JSON status block at the end of the log. `curl` was blocked by the allowlist, and so were shell redirects and chained commands (the agent used the Write tool instead).
- Allowlist gap: `Bash(python3:*)` lets the agent run any Python, including `git push` or network calls through `subprocess`. So the allowlist is not a security boundary, only a guardrail. Narrowing it to test commands is moved to T2.3. The real boundary is the container in T3.2. (Report: a tool allowlist only limits honest mistakes. Isolation needs a sandbox.)
- `claude -p` prints only the final message, so the log is the final answer, not the whole session. Enough for T2.3 parsing. A full transcript (`--output-format stream-json`) can be added later if needed.

## 2026-11-25 – Agents don't edit the shared docs
- Problem: both agent PRs so far (#14, #16) conflicted with `main`, because the agent and the interactive session both append to `decisions.md` (and `PLAN.md`) while the agent's branch is open. GitHub can't merge two appends at the end of the same file.
- Rule (Adam agreed): agent runs don't edit `PLAN.md`, `decisions.md` or `evaluation-log.md`. The agent writes its design decisions in the commit message body, and the review copies them into `decisions.md`. Commit messages survive in both Basic A and B and show up in the PR. The agent's final chat message is lost in Basic A (#11).
- `agent.md` rule 7 and a note at the top of CLAUDE.md's "How we work" section. Without the CLAUDE.md note, the agent would see two rules that contradict each other.
## 2026-11-25 – T2.2 runner execution (#15)
- `POST /runs` returns 400 without a positive numeric `issue`, stores `title`/`spec`/`qa`, then runs the agent in a background thread (202 at once). Run states: `running` → `done` (exit 0 and push ok) or `stuck` (non-zero exit, timeout, worktree or push failure). T2.3 will add `question` parsing.
- Worktree `runner/worktrees/issue-N`: reused if present, else created from local `issue-N`, `origin/issue-N` or `origin/main` (in that order). Prompt comes from `prompts/agent.md`; empty Q&A becomes `None`; the prompt goes to the agent on stdin.
- Agent command: `claude -p --model sonnet --allowedTools ...`, replaced by `TEST_AGENT_CMD` when set (also the hook for T3.2). Timeout `TEST_TIMEOUT`, default 1800 s; on timeout the whole process group is killed. Allowlist: Read/Edit/Write/Glob/Grep and local git (status, diff, log, add, commit, show), ls, mkdir, python. No push, no curl/WebFetch.
- Only the runner pushes (`git push origin issue-N` after exit 0). Log: `runner/logs/issue-N-<run_id>.log`; `log_tail` is its last 30 lines.

## 2026-11-25 – T2.3 result parsing (#17, PR #18)
Copied from the agent's commit body (the new rule worked: the PR touched only `runner/`):
- Parse only on exit code 0. A non-zero exit or a timeout stays `stuck`, because the log may be incomplete.
- `done` and `question` push `issue-N` (the work so far is needed for review or for the next run). `stuck` doesn't push.
- A missing block, invalid JSON, non-object JSON or an unknown status gives `stuck`, with the reason as summary. Safe default: never push on an unclear result.
- The last ```json block counts. Text after it is ignored.
- Allowlist: `Bash(python3:*)` and `Bash(python:*)` replaced by `Bash(python3 -m unittest:*)`. pytest was left out (not used in this repo). Still a guardrail only: tests the agent writes can run any code. T3.2 is the boundary.
- `TEST_AGENT_CMD`/`TEST_TIMEOUT` renamed to `RUNNER_AGENT_CMD`/`RUNNER_TIMEOUT`, with no fallback.
Review (Claude): 18/18 tests pass, including all the fake-output cases from the issue. PR #18 merges cleanly with `main`, and #14 and #16 did not.

## 2026-11-25 – T2.4 WF2 v2 (runner) and how n8n tasks are built
- T2.4 and T2.5 are built by Claude in an interactive session, not through the factory: a factory agent has no n8n access and can't test a workflow, and the n8n MCP is only in the interactive session. (Report: the factory's limit is what the agent can verify.)
- WF2 v2 is a new workflow (`2EP4qQO2r7LETG6I`, inactive), because Claude can't change the live WF2. Adam deactivates WF2 and activates v2. The JSON replaces `n8n/workflows/wf2-start.json`.
- Flow: oldest `Approved` issue (nothing `Building`) → `GET /health` → comments → the same spec and Q&A rules as `run-manual.sh` → guarded move to `Building` → `POST /runs`. On 202, a status comment with the run id in a hidden `<!-- run: ID -->` marker. Otherwise (409, error, no connection) the issue goes back to `Approved` and is retried on the next poll.
- The health check comes before any label change: with the runner down, nothing changes on GitHub, so the labels don't flip every minute.
- WF4 (T2.5) finds the run id in the latest status comment, so the runner doesn't need a "list runs" endpoint. The comment keeps `**Building.**`, because WF3 uses it to check that a PR is newer than the build start.
- `scripts/start-runner.sh` starts the runner in a terminal (it pulls `main` first, and refuses if port 8787 is taken). A stale skeleton runner from the #12 run was still on port 8787. Claude was not allowed to stop Adam's process, so Adam stops it.
- **Finding (n8n draft vs. published):** in the WF2 v2 test, the old Basic A WF2 kept posting the manual command. Cause: n8n 2.x keeps a draft and a published version for each workflow, and only the published one runs. Adam's earlier imports (T1.4 fix) changed only the drafts, and the import swapped the two workflows. So workflow `hlHnpqcmA3FWN14F`, named "WF1 Refine", ran the original Basic A WF2, and `5jO4gJgmN7w72ETv`, named "WF2 Start task", ran the original WF1 with the `PUT` race bug. **The T1.4 label race fix was never live.** The T1.4 retest passed only because the race didn't happen. Found with the MCP (`n8n_get_workflow` mode `active`), not in the editor.
- Fix: start clean. New workflows are created from the repo JSON: `WF1 Refine v2` (`JHJ6vMOMtrTWRlhC`) and `WF2 Start task v2` (`2EP4qQO2r7LETG6I`). Adam deactivates and archives the two old ones. WF3 (`3W7t0828sw4Rl7rr`) was created and published directly, so it was already right. Check from now on: after each import or activation, compare the published graph with the repo JSON. (Report: "the JSON in git is the truth" only holds if something checks what n8n actually runs.)
- T2.4 test (#20 "Runner README"): after the clean restart, WF2 v2 started run `ea86a86485ae` at 13:06 with no manual step. `claude -p` wrote and committed `runner/README.md`, ended with `status: done`, and the runner pushed `issue-20` (`fff3314`). It's the first fully automatic agent run. #20 stays `Building` until WF4 (T2.5) collects the result.

## 2026-11-25 – T2.5 WF4 Collect results
- WF4 (`UQpsW3cgTGrpT8Rq`, created inactive) polls every minute: `Building` issues → run id from the latest `<!-- run: ID -->` comment (Basic A runs have none and are skipped) → `GET /runs/{id}` → a Switch on the state.
- `done` → open the PR (`Closes #N`, the agent's summary and tests, the run id) → `Your QA`. A 422 (the PR already exists, for example a rerun after QA) is fine, and the issue still goes to `Your QA`.
- `question` → a `factory:question` comment with the question → `Waiting for you`. The format is the one WF2 v2 and `run-manual.sh` already read as Q&A, so the next run gets the question and Adam's answer.
- `stuck` → a status comment with the summary and the end of the log → `Stuck`.
- `running`, the runner down, or an unknown run: nothing happens, and the next poll checks again. All three results share one guarded label move.
- WF3 can also move `Building` → `Your QA` when the PR appears. The guarded move makes the two safe together: whichever comes second gets a 404 and does nothing.
- T2.5 test: after Adam activated WF4, #20 (run `ea86a86485ae`, already `done`) got PR #22, opened by WF4 with the agent's summary, tests and run id, and moved to `Your QA` within a minute. The published WF4 matches the repo JSON (12 nodes, same connections). Idea → spec → approval → automatic build → PR, with no manual build step: the core of Basic B works.

## 2026-11-25 – T2.6 answers go back to Approved
- New small workflow **WF1b Answer to Approved** (`yDNJwDy9UAJG6PvH`) instead of changing WF1 again. Why: Claude can't change a live workflow, so a WF1 change would need yet another new WF1 and a swap, with the draft/published risk from T2.4. A separate workflow is one thing to activate. The assignment gives this job to WF1. In n8n it's now split into two workflows.
- Rule: an issue in `Waiting for you` (by Adam) with a plain comment from Adam after the latest `factory:question` → guarded move to `Approved`. Then WF2 v2 starts a new run, and its Q&A already includes the question and Adam's answer. The runner reuses the `issue-N` worktree and branch, so the agent continues where it stopped.
- This is the one place where n8n sets `Approved`, as the assignment says for Basic B. CLAUDE.md updated.
- T2.6 test (#25): Adam answered "Yes, show the defaults." at 13:25:46 → WF1b set `Approved` at 13:26:09 → WF2 v2 started run `71a483d0a5aa` at 13:26:37 → the agent listed all seven env vars **with defaults**, so Adam's answer reached it as Q&A → WF4 opened PR #26 and set `Your QA` at 13:28:16. About 2.5 minutes from answer to PR. 18/18 tests pass, docstring only, merges cleanly.

## 2026-11-25 – T2.7 author filter
- Review of all five workflows: the issue-level filters were fine, but every workflow trusted the hidden markers in comments **no matter who wrote them**. Factory is a public repo, so anyone could comment. Worst case: a stranger posts a fake `factory:spec` on an approved issue, and WF2 v2 sends the stranger's task to the agent on Adam's Mac (prompt injection). WF3 also accepted PRs from forks with a branch named `issue-N`.
- Fix, one rule everywhere: a marker comment (`factory:spec`, `factory:question`, `factory:status`, `<!-- run: -->`) only counts if `AdamHoppe98` wrote it (n8n posts as Adam), and WF3 only counts PRs whose head repo is `AdamHoppe98/Factory`. Applied to WF1 v2, WF1b, WF2 v2, WF3, WF4 and `run-manual.sh`. (Report: hidden markers aren't authentication. In a public repo, the author is the only trust signal.)
- Deployment (Adam's choice, option 2 of 2): Adam allowed `n8n_update_full_workflow` and `n8n_update_partial_workflow` in the local, git-ignored `.claude/settings.local.json`. Claude patched the five live workflows in place with exact find/replace patches, the same ones applied to the repo JSON. Checked on WF2 v2: in this n8n, an API update of an active workflow publishes it directly (`versionCreatedAt` = update time, and the published code has the fix), so there's no draft/published gap for these updates. CLAUDE.md updated: Claude deploys workflow changes, and Adam reviews the PR.
- Residual risk: a collaborator with write access to the repo could still push an `issue-N` branch. The repo has no other collaborators.
- Check after the deploy: every scheduled run of the patched workflows succeeded (for example executions 649–652 at 13:44–13:45). No errors since. Not tested: a real comment from another GitHub account. There's no second account, so the fix is checked by code review and the published code, not by an attack test.
## 2026-11-25 – T2.8 run 1: #28 PvP flag icon (AdamAddon) got stuck on the commit
- First automatic AdamAddon run. The agent built `Features/PvPFlag.lua` plus a TOC line in about 1.5 minutes, but `git add`/`git commit` were denied. The work stayed uncommitted in the worktree, and the agent correctly reported `stuck`. WF4 posted the reason and set `Stuck`. The safety net worked: nothing half-done was pushed.
- Cause: the allowlist allows `git add` and `git commit` only as plain single commands. Chained (`&&`, `;`) or compound commands (`$(...)`, heredocs) need approval, which no one can give in a `-p` run. The T2.2 smoke test showed the same thing for `curl … ; echo`. The factory runs (#20, #25) happened to commit with plain commands.
- Fix: `agent.md` rule 6 now says exactly how to commit (two plain commands, `-m` for title and body). The runner reads the prompt from the main checkout on every run, so the fix applies to the next run.
- Also seen: AdamAddon's CLAUDE.md asks the agent to check API names against `../wow-ui-source`, but the agent has no network and that folder doesn't exist next to the worktree. So `UnitIsPVP`, `PLAYER_FLAGS_CHANGED` and the badge textures are unverified. A candidate for T3.2 (a read-only copy of wow-ui-source in the agent's container).

## 2026-12-07 – T3.1 runner checks the agent's work
- T3.1 is split like T2.x: the runner part goes through the factory (#32), and the WF4 part (PR body with the runner's `checks`, the `Flagged` label and warning) is built in an interactive session, since agents can't reach n8n.
- AdamAddon check (Adam agreed): syntax check of changed `.lua` files, `luajit -b` first (Lua 5.1 like WoW), else `luac -p`. With no checker installed the check is "skipped" and noted in the PR, not stuck. Neither is installed on the host yet (`brew install luajit`). A runtime test isn't possible outside WoW.
- Factory check: the runner runs `python3 -m unittest` in `runner/` itself. Target is read from the diff, not the spec, so an agent can't dodge a check by changing files outside its stated target.
- Flag only warns: modified/deleted/renamed existing tests or any `.github/` change → `Flagged`, but the PR still opens. New test files are not flagged. `Flagged` is an extra label, not a state label.
- Residual risk until T3.2: the runner runs agent-written tests on the host, outside a sandbox.
- WF4 (deployed live with the MCP, published version checked against the repo JSON): the PR body gets the runner's `checks` in a code block and, when `flagged`, a warning with `flag_reasons` at the top. A `Flagged?` IF after `Open PR` labels the **PR** `Flagged` (only on 201; on a 422 rerun the PR already exists and keeps its labels). The stuck comment also shows `checks`. All new fields are optional, so WF4 works with today's runner before #32 merges.
- Agent decisions from #34 (commit body): checks run only for `done` (a `question` may have no commits yet) and before the push; changed files from `git diff base...HEAD` with rename detection; `python3 -m unittest` runs in `runner/` if it exists, else the worktree root; test files are `test_*`, `*_test.*`, `*.test.*` or anything in a `tests/`/`test/` folder.
- `checks` is a list of `{name, status, command, output}` (agent's choice, not the "plain text" in the idea). WF4 now formats it as one line per check, with the output under any check that didn't pass. Fixed in #33 and redeployed.
- T3.1 done: #35 (AdamAddon) was the end-to-end test. The runner-run luajit check showed up in the PR body.

## 2026-12-07 – T3.2 safe agent (container)
- Adam's choices: the agent in the container logs in with a `claude setup-token` OAuth token (subscription billing, as now), passed as `CLAUDE_CODE_OAUTH_TOKEN`. T3.2 is built interactively by Claude, not through the factory: an agent run has no Docker, so it couldn't test a container, a network or a proxy.
- Design: an `internal` Docker network (no route out) plus an egress proxy that allows only `api.anthropic.com:443`. The agent container mounts only a fresh clone for the run. No home folder, SSH keys, `gh` token or Keychain.
- Fresh clone instead of a worktree: a worktree's `.git` points into the main repo, which the agent would then be able to write to. The runner fetches the branch from the agent's clone into its own repo and pushes from there. It never runs git commands inside the agent's repo on the host, where planted hooks or config would run with Adam's rights.
- The T3.1 checks also move into a container, with no network at all, so agent-written tests no longer run on the host.
- Residual risk: the agent can read the OAuth token, but the only place it can send it is Anthropic.
- Agent permissions: in the container the agent runs with `--dangerously-skip-permissions` instead of the T2.2 tool allowlist. The container is now the boundary, so the allowlist only caused failures, like #28's blocked commit. `agent.md` rule 6 lost its "two plain commands" workaround, and rule 5 now asks for a `luajit` syntax check.
- Container hardening: non-root user `agent` (uid 1500), `--cap-drop ALL`, `no-new-privileges`, `--read-only` image, tmpfs `/tmp` (with `exec`, since the runner's own tests run fake agent scripts there) and home, `--pids-limit 512`, `--memory 4g`. On timeout the runner also runs `docker rm -f`, because killing `docker run` doesn't stop the container.
- The token goes in by name (`-e CLAUDE_CODE_OAUTH_TOKEN`), so its value is never on a command line or in a log. `start-runner.sh` loads it from `.env` and refuses to start without it.
- `RUNNER_SANDBOX=off` keeps the Basic B host mode. The unit tests use it, and `RUNNER_AGENT_CMD` (tests) always runs on the host.
- Test (2026-12-07), with a test runner on port 8788 against a throwaway clone whose `origin` was a local bare repo: (1) a normal task went `done` through the proxy, the runner collected the branch, ran the 32 runner tests in a `--network none` container (passed) and pushed. (2) An authorized probe task had the agent try github.com, example.com, the runner and n8n on `host.docker.internal`, `git push`, `~/.ssh`, `~/.config/gh`, `/Users`, `GH_TOKEN`/`GITHUB_TOKEN` and external DNS. Everything was blocked or absent: the proxy answered `403 Filtered`, the checkout has no remote, and the container has no keys, config or tokens. A direct TCP connection that skips the proxy has no route (`Network is unreachable`). (Report: the network rule is enforced by Docker, not by the agent's goodwill, unlike the T2.2 allowlist.)
- Residual risks: the agent can read the OAuth token and could send it to Anthropic, which is the one place it can reach. `git fetch` from the agent's checkout runs `upload-pack` on its repo, but git ignores the dangerous upload-pack settings in repo config. The checks container runs agent-written tests with no network, so the worst they can do is fail or hang (5-minute timeout).
- T3.2 done: #38 was the first real factory run in the sandbox (proxy log: only `api.anthropic.com`; checkout with no remote; the runner pushed). `start-runner.sh` fix: `docker compose --progress quiet` instead of `>/dev/null`, because compose failed with "failed to get console" when stdin was a terminal and stdout wasn't.

## 2026-12-07 – T3.3 wow-ui-source for the agent
- Adam's pick, not on the assignment's list. Why: #28, #35 and #38 all ended with "couldn't check the WoW APIs against wow-ui-source", although AdamAddon's `CLAUDE.md` requires it. The addon targets WoW Forever (Interface 16001, `forever` branch), where the model's own knowledge is weakest.
- Source: Adam's existing shallow clone of Gethe/wow-ui-source (`forever`) at `~/Developer/wow-ui-source` (53 MB). `start-runner.sh` runs `git pull --ff-only` on it, on the host only. `RUNNER_WOW_UI_SOURCE` overrides the path.
- The runner mounts it read-only at `/ref/wow-ui-source` in the agent container, outside the checkout so it can't show up as untracked files. No folder, no mount, and the run works as before. The network stays closed: knowledge goes in as a file, not as access.
- `agent.md` rule 5: check every WoW API, event and template there, and name the ones checked in the summary.
- Test (throwaway repo, test runner on 8788): the agent checked three names using only the mount. Two real ones came back with correct file:line references (checked by hand), and the made-up `C_PartyInfo.GetTankAssignmentGlow` came back as "not found". Writing to the mount fails ("Read-only file system").
- Risk: third-party content could hold text aimed at the agent. Low impact, since the agent can only reach the model and Adam reviews every PR.

## 2026-12-07 – T3.4 metrics
- `scripts/metrics.py` reads everything from GitHub through `gh api`: label events, comments and the `issue-N` PRs. No extra logging in n8n or the runner, so the numbers also cover the Basic A tasks from before T3.4.
- n8n acts with Adam's account, so the author can't tell bot from human. A comment without a factory marker counts as Adam's. Label events can't be told apart, so "interventions" means Adam's comments, plus the approval that every task needs anyway.
- A task counts as done on the first run when it was merged after exactly one run, with no question and no stuck.
- Stage times use the first `Ready for approval` after refining starts, and the first `Approved` after that. Two early test issues had labels set by hand in a different order, which gave negative times.
- Snapshot in `documentation/metrics.md` for the report. First numbers: 13 tasks, 11 merged, 7 of 11 done on the first run, median 12.4 minutes from idea to merge.

## 2026-12-14 – T4.0/T4.1: a Unity game as the second project
- Q (Adam): instead of only AdamAddon tasks in T4.1, build a new project, a small game, to show the factory can build all kinds of projects? A: yes. The assignment itself lists "run tasks that are not about the factory, for example a small chess game". AdamAddon shows work in an existing codebase. The game shows a project built from an empty folder, on a third stack (Python, Lua, C#).
- Engine: Unity (Adam's pick, over a Python or browser game). Game: a 2D survivor-like roguelite. Monsters spawn from the edges, the player's gun fires automatically at them, and the player only moves and dodges.
- Location: a plain folder `projects/Survivor` (working name), with no own repo or subtree. Why: no extra token or sync Action, and a second subtree wouldn't show anything new.
- The agent can't run Unity (no Editor, license or network in the sandbox), the same as WoW for AdamAddon. So: (1) the agent only writes C# scripts, and the game builds its objects in code from one `Bootstrap` object, so no agent edits scene or prefab YAML. (2) Game logic goes in plain C# (`Core`, an asmdef with no engine references), and the runner tests it with `dotnet test` in the sandbox. (3) Adam's QA is pressing Play in Unity. Unity batchmode compile on the host was rejected: slow, and it runs outside the sandbox.
- T4.0 setup is done interactively by Claude (Adam's pick, over a factory task), so the game itself is built only by the factory. Adam creates the empty Unity project once.
- T4.1 mix: mostly game tasks, plus one AdamAddon task that also closes T3.3 (wow-ui-source has only been tested in a throwaway repo, not in a real run).
- T4.0 setup (2026-12-14): Unity 6000.7.0f1, 2D URP template. Sample content (`Readme.asset`, `TutorialInfo/`) removed. `projects/Survivor/.gitignore` keeps `Library/`, `Temp/`, `Logs/`, `UserSettings/` and the generated IDE projects out of git.
- Two assemblies: `Survivor.Core` (`noEngineReferences: true`, so Unity itself refuses `UnityEngine` in the logic) and `Survivor.Game` (MonoBehaviours, references Core and `Unity.InputSystem`). The project uses only the new Input System (`activeInputHandler: 1`), so the old `Input.GetAxis` would throw. `projects/Survivor/CLAUDE.md` tells the agent.
- `Bootstrap.cs` was attached to the scene's `Bootstrap` object once, by hand in the scene YAML with a fixed `.meta` GUID. After that the agent never needs to touch the scene.
- Tests: `Tests/Survivor.Tests.csproj` (net10.0, NUnit 4.4) compiles `Assets/Scripts/Core/**` directly, with `LangVersion 9.0`, the C# version Unity 6 compiles. So newer syntax fails the check instead of only failing in Unity (tested: a file-scoped namespace gives CS8773). Outside `Assets/`, so Unity ignores it.
- Sandbox: the .NET 10 SDK is copied from `mcr.microsoft.com/dotnet/sdk:10.0`, and the NuGet packages are restored at image build into `/opt/nuget`, because the checks have no network. The image grew to 2.33 GB. `sandbox/nuget/Restore.csproj` must list the test project's exact versions, and a runner test compares them. Tested: `dotnet test` passes in the runner's exact container flags with `--network none` (about 4 s).
- Runner: two new checks. `csharp-tests` (`dotnet test Tests`) runs when `projects/Survivor/` changed. `unity-meta` runs when `Assets/` changed: a missing `.meta`, an orphan `.meta` or a duplicate GUID fails the run. Why: the agent can't open Unity, and a missing `.meta` is the classic way text-only Unity edits go wrong. `is_test_file` now also matches `Tests/` (any case) and `*Tests.cs`, so changed C# tests get `Flagged`. 40 runner tests pass.
- No n8n change: WF1 fetches `refine.md` and `spec-template.md` from `main`, so the new target is live once the PR is merged.
- Player art (2026-12-14): Adam added a sprite sheet (`projects/Survivor/images/`, 4 directions × idle/walk/shoot × 4 frames, with labels and uneven spacing). The agent can't use Unity's Sprite Editor, and slicing by hand-written meta rects is fragile. So `images/make_player_sheet.py` turns it once into an even grid, `Assets/Resources/Sprites/Player.png` (12 × 4 cells of 192 × 136 px). It finds each frame by its alpha and lines up the head center and the feet, so animations don't wobble. The agent cuts frames with `Sprite.Create` from rects it computes, and that math lives in Core, where it can be tested. `projects/Survivor/CLAUDE.md` documents the grid. The source stays outside `Assets/`, so Unity ignores it.
- Monster art (2026-12-14, during #44): the agent asked for Adam's monster sheet, because Adam had only saved it locally. Agent runs start from the repo's commits, so uncommitted files never reach them (by design, the same isolation as T3.2). Fix: `make_player_sheet.py` became `make_sheet.py player|monsters`, which made `Monsters.png` (12 × 4 cells of 160 × 112 px: rows slime, goblin, skeleton, bat; columns idle/walk/attack; facing right). Committed to `main`, then `issue-44` was fast-forwarded to `main`, because the runner continues from an existing branch and doesn't merge new `main` commits. Lesson for the report: assets the spec depends on must be committed before approval.
- Effects art (2026-12-14): Adam's projectile sheet has rows with 6/4/6/8 frames and loose particles, so gap detection can't split frames. `make_sheet.py effects` cuts between frame centers measured on the image, and centers each effect in an 8 × 4 grid of 200 × 176 px cells (`Effects.png`). `make_sheet.py` now has `grid()` and `effects()`. The player and monster outputs are byte-identical after the refactor. Committed before writing the issue (lesson from #44).
- Burst art (2026-12-14): Adam's radial burst sheet draws the player in every frame, and its rings overlap the neighboring frames. `make_sheet.py burst` anchors each frame on the player's white hair, gives each pixel to the nearest player in the same row (without the row rule, row 1's ring leaked into row 2), and keeps pixels with alpha > 12 (the glow; > 0 let in noise and made 616 px cells). Output: 6 × 2 cells of 432 px, `Burst.png`. Checked: no frame touches its cell border. Committed before the issue.

## 2026-12-14 – T4.1 done, AdamAddon run skipped
- Q: also run one AdamAddon task in T4.1, to close T3.3 with a real run? A (Adam): skip it. T4.1 is 5 game tasks (#44, #46, #48, #50, #51). T3.3 counts as done on its throwaway-repo test (real names found with file:line, a made-up one reported as "not found"), without a production run. The report must say so.
- Metrics snapshot refreshed: 18 tasks, 16 merged, 11 done on the first run (69%), median 14.5 minutes from idea to merge.
- Finding (#51): qwen's spec 2 dropped most of Adam's answers, and the agent built the spec. Not fixed. It is input for the evaluation.
- T4.2 (2026-12-14): the evaluation is a separate file, `documentation/evaluation.md` (about 1.5 pages), condensed from the log and metrics. The report (T4.3) shortens it into its evaluation section. Main conclusion: the human gates and the local refine model, not the coding agent, limit quality.
- T4.3 (2026-12-14): report draft in `documentation/report/report.md` (about 2,400 words, about 5 pages), following the suggested structure in `alreadySetup.md`. Permissions and safety are in the implementation section as a table: what the agent, the runner and n8n, and Adam may each do.
- Hand-in (2026-12-16): architecture drawn as `documentation/architecture.svg` (the repo only had the assignment's images and an ASCII sketch), and it replaces the ASCII block in the report. The report is exported to `documentation/report/report.pdf` (A4, 5 pages, headless Chrome) for WISEflow. The README has a hand-in table that maps each deliverable to its file and lists the 16 issue → PR pairs.
