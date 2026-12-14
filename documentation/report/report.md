# A small software factory

Adam Hoppe · Exam project · December 2026 · Repository: `github.com/AdamHoppe98/Factory`

## 1. Architecture and choice of coding agent

I write a rough idea as a GitHub issue. A local LLM rewrites it into a spec, I approve it, a coding agent builds it on its own branch, and I review the pull request. The factory builds three kinds of projects from one repository: the factory itself (Python, n8n JSON), AdamAddon (an existing Lua addon for World of Warcraft) and Survivor (a 2D Unity game in C#, started from an empty folder).

```
GitHub issues + labels ◄── poll every 1 min ──► n8n (Docker) ── HTTP ──► runner (Python, Mac)
  specs, states, Q&A                            refine with qwen3:8b       one run at a time, 30 min
  pull requests = results                       (Ollama, local)            │ docker run
                                                                           ▼
                                                agent container: claude -p (Sonnet)
                                                closed network → proxy → api.anthropic.com only
```

- **GitHub is the board.** Labels are the states (`Ideas` → `Refining` → `Ready for approval` → `Approved` → `Building` → `Your QA` → `Done`, plus `Waiting for you` and `Stuck`). Comments carry the spec and the Q&A, and every result is a pull request. n8n posts with my account, so every bot comment starts with a hidden marker (`<!-- factory:spec -->`) to tell it apart from my answers.
- **n8n orchestrates** with four workflows: WF1 refine, WF2 start, WF3 track PRs and WF4 collect results. It polls GitHub, since GitHub can't reach my laptop, and reaches the runner and Ollama at `host.docker.internal`.
- **The runner** does what n8n can't. It makes a fresh checkout on branch `issue-N`, starts the agent with the spec, checks the result, pushes and reports `done`, `question` or `stuck`. It answers n8n at once (`202`), and WF4 polls for the result.
- **Projects are folders.** AdamAddon is a git subtree (a GitHub Action pushes it back to its own repo after a merge), and Survivor is a plain folder. Every spec names a `Target`, and the agent may only change files inside it.

**Coding agent: Claude Code (`claude -p`) with Sonnet,** on my Claude subscription. It was already installed and logged in, it runs headless, and it can edit, test and commit on its own. I chose Sonnet over Opus for speed and usage limits: the tasks are small (median build time 2.2 minutes, the largest about 630 lines), and Sonnet handled all of them. The subscription means no cost per run. The limit is the usage cap, which I never hit, but which would stop a busy factory. **The AI step uses qwen3:8b locally in Ollama.** It's free, private and needs no API key. The price is quality, see section 4. Every agent run gets a 30-minute timeout. A run can't loop forever, and a stuck run is visible on the board.

## 2. Specification template and AI step

**The template** (`templates/spec-template.md`) has eight fixed sections: **Target, Goal, Why, Scope (in/out), Constraints, Acceptance criteria, How to test, Open questions.**
- Goal, Why, Constraints and Acceptance criteria are what the assignment asks for.
- Scope "Out" tells the agent what not to touch.
- "How to test" serves both the agent and me. Neither WoW nor Unity can run in the agent's container, so manual QA steps are part of the spec.
- Acceptance criteria must be yes/no checkboxes. They are the agent's definition of done and my QA checklist on the PR.
- "Open questions" lets the AI step ask me things before anything is built. A spec with an assumption may never say "None".
- The template uses Markdown headings with `<placeholders>`, not JSON. qwen3:8b follows a filled-in example more reliably than a schema, and I read the same text on GitHub.
- One constraint is always present: "Only change files inside the Target."

**The prompt** (`prompts/refine.md`) has three parts: a short description of each project with hard facts, the input (`ISSUE`, `PREVIOUS SPEC`, `COMMENTS`), and ten rules. The same prompt handles the first spec and every re-refine after I comment. The key rules:

> Output only the spec. Follow the template exactly. `Target` is `factory`, `projects/AdamAddon` or `projects/Survivor`, nothing else. Don't invent features or facts (no ports, file names or systems that are not in the issue or this prompt). If something important is unclear, write "Assumption: …" and ask about it. Keep it small: one task one agent run can build. Every acceptance criterion is a yes/no check. At most 3 open questions.

The design choices came from testing:
- **Project facts in the prompt.** The first version invented port 8080 for the runner. Once the real facts (port 8787, the addon's `Features/` layout) were in the prompt, the model used them.
- **Thinking mode on.** Without it, qwen ignored the "assume and ask" rule and wrote "Open questions: None" for vague ideas. Thinking mode costs 45–55 s per spec instead of 10–30 s, which doesn't matter with one-minute polling.
- **Temperature 0.2,** for stable output.
- **The spec goes in a comment,** and my original issue stays as written. The latest spec comment is what the agent gets.

**Example** (full version in `documentation/examples/refine-example.md`). Input: *"a page that shows my gear durability, warn me when something is low. Target: projects/AdamAddon"*. In 43 s the model produced a correct spec: a goal, scope in and out, three yes/no criteria (for example "Warning indicator appears when durability < 30%"), in-game test steps, and three good open questions (the threshold, text or bars, the warning style). It also added an unrequested detail ("store durability data in character DB"). That is typical: good structure, small inventions. My review in `Ready for approval` is the control.

## 3. Implementation

I built the factory in phases, using the factory itself as early as possible. The runner (T2.1–T2.3) and its own checks (T3.1) were built by the factory from issues.

- **Basic A:** WF1–WF3 in n8n, plus `run-manual.sh` for the build step.
- **Basic B:** the runner (`runner/main.py`, standard library only, 40 unit tests) and WF4. From then on I only approve and merge. A question from the agent becomes a comment and `Waiting for you`. My answer moves the issue back to `Approved`, and the agent continues on the same branch with the Q&A.
- **The agent prompt** (`prompts/agent.md`) wraps the spec with rules: stay in the Target, ask rather than guess, test your work, commit with the decisions in the commit body, and end with a JSON block such as `{"status":"done","summary":…,"tests":…}`. The runner reads the prompt from `origin/main`, so a merged prompt change applies to the next run (fixed by the factory itself in #30).
- **The runner doesn't trust the agent** (T3.1). After `done`, it checks out the committed branch fresh and runs the checks in a container with no network:
  - The branch must contain commits.
  - Factory changes run the Python tests.
  - Lua files get a `luajit` syntax check.
  - Survivor changes run `dotnet test` and a check that every Unity asset has a valid `.meta` file.

  A failed check means `stuck`, and nothing is pushed. A PR that changes existing tests or `.github/` is labeled `Flagged`.
- **The Unity project** needed a design the agent could work with blind. Game logic is plain C# (an assembly with no engine references), tested with NUnit through `dotnet test`. Unity code stays thin and builds everything in code, so the agent never edits scene files. My sprite sheets are converted once into even grids (`images/make_sheet.py`), so frame rectangles can be computed and tested.
- **Workflows are code.** They're stored as JSON in the repo, changed by PR, and deployed with the n8n MCP server. After deploying, I check that the *published* version matches the repo. That check was added after n8n ran stale drafts for a day.

**Permissions and safety: what the agent may do without me.**

| The agent may (inside its container) | Only the runner / n8n may | Only I may |
|---|---|---|
| read, edit and create files in its checkout | push `issue-N` (it holds the GitHub token) | approve a spec (set `Approved`) |
| run tests and build tools, commit | open the PR, change labels, comment | merge, and push to `main` |
| ask a question or report `stuck` | run the checks and decide `stuck` | answer questions, QA in the game |

In Basic B the agent ran on my Mac with my rights, behind a tool allowlist. Review showed that this was only a guardrail: `python3 -c` could still reach the network. In Advanced (T3.2), the agent runs in a Docker container on an internal network whose only exit is a proxy that allows `api.anthropic.com:443` and nothing else. The container is hardened: no capabilities, a read-only image, a non-root user, pids and memory limits. It gets no home folder, SSH keys, `gh` token or git remote, only its own checkout and the model login token. The runner fetches the agent's commits out and pushes from its own repo. In a probe run, the agent tried GitHub, other hosts, my n8n and runner, `git push`, `~/.ssh` and token variables. All were blocked or absent. The remaining risk: the agent can read its model token and could send it to Anthropic, the one host it can reach. n8n also only acts on issues and comments written by my account, so a stranger can't start a run.

## 4. Evaluation

**What ran through it.** 18 issues between 25 November and 14 December, 16 of them merged. 8 were factory tasks, 5 AdamAddon and 5 Survivor, with 22 agent runs in total. 12 tasks ran fully automatically, 6 of them in the sandbox.

| Measure | Value |
|---|---|
| Merged on the first run (no question, no stuck) | 11 of 16 (69%) |
| Questions from the agent / stuck runs | 3 / 1 |
| Median minutes: refine / waiting for approval / build / review | 0.8 / 3.0 / 2.2 / 3.9 |
| Median minutes from idea to merge | 14.5 |

The numbers come from `scripts/metrics.py`, which reads the label history from GitHub. Building is the fastest stage. The two human gates take most of the time.

**Where it worked.**
- **The loop runs without help.** From the first Basic B task, I only approved and merged. A question and its answer took 2.5 minutes from answer to new PR.
- **The agent asks instead of guessing.** In #11 I approved a spec that was still wrong. The agent searched the addon, found that the spec didn't match the code, and stopped with a question instead of building the wrong thing. In #44 it asked for art I had forgotten to commit, rather than drawing placeholders.
- **It fails honestly.** In #28 it couldn't commit (the allowlist blocked a chained command). It said `stuck`, and nothing half-done was pushed.
- **One factory, three stacks.** The same prompts and runner built Python, Lua and C#. The Unity game compiled on every PR, although the agent can't open Unity. The design (testable logic, thin engine code) made that possible.
- **It improved itself.** #28 found that the runner used a stale prompt, and #30 fixed it through the factory in five minutes.

**Where it stopped.**
- **The local refine model loses details.** On short, clear ideas qwen3:8b wrote good specs (#35, #46, #50). On long ones it misread or dropped things. In #11 it got the goal backwards twice. In #32 it dropped two rules. In #44 it invented an addon command for a Unity task.
- **#51 failed through two gates at once.** I answered the spec's questions in detail (monster HP, bullets that stop at the first monster). The next spec dropped most of it, and I approved it. The agent sees only the latest spec plus comments made *after* it, so it never saw my answers. It built what the spec said. In QA I checked that the ability worked, not that it matched my answers, and merged.
- **Problems outside the agent.**
  - n8n kept running old workflow drafts for a day (#20).
  - Agent branches and my own work both appended to the decision log, which caused three merge conflicts (#15). Since then, agents put their decisions in the commit body.
  - Two tasks that were each correct disagreed on a data format: a list against text (#32/#33).
  - Assets that only existed on my disk never reached the agent (#44).

**Where I stepped in.**
- Every task needed one approval and one merge. That is by design.
- I corrected or completed a spec by comment 4 times, answered the agent twice and re-approved once after `stuck`.
- I tested every addon and game task by hand, since the agent can't run either.
- Fixes to the factory itself (n8n deployment, conflicts, the format mismatch, preparing sprite sheets) were made in interactive sessions with Claude.

Over time my interventions moved from fixing the factory to checking meaning: is this spec what I meant?

**Limits.** One user, one machine and 18 tasks: tendencies, not statistics. The wow-ui-source extension (T3.3) was only tested in a throwaway repository, not in a real run. Game and addon code is only checked by me playing.

## 5. Reflection and future work

The coding agent was not the bottleneck. Sonnet in a closed container built every task, asked when it should, and never claimed success it didn't have. Quality was limited by the two cheap parts of the pipeline: a small local model writing the spec, and me approving and reviewing quickly. The safety work paid off in a way I didn't expect. Once the container, not the agent's goodwill, enforces the boundary, I can give the agent more freedom inside it.

Next steps, in order of value:
1. **Pass every human comment to the agent,** not only those after the latest spec. This would have prevented #51.
2. **A stronger refine model, or a spec diff against my answers,** to make the weakest stage visible.
3. **AI review of each PR against the acceptance criteria and my comments** (advisory). It would catch "works, but not what was asked" before I merge.
4. **Rebase a continued branch on `main`,** and **memory of past tasks** (the Neo4j extension), so the refine step knows what already exists.
