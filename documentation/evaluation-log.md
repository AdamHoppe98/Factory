# Evaluation log

One entry per task that goes through the factory. This is the raw material for the evaluation section of the report.

| Date | Issue | Target | Basic A/B | Result (merged / sent back / stuck / dropped) | Questions asked | Where Adam stepped in | Notes |
|---|---|---|---|---|---|---|---|
| 2026-11-25 | #11 Chat window styling | projects/AdamAddon | A | Merged (PR #13) | 1 by the agent (2 parts): restyle Blizzard's chat frames or build a new window? Background and font too? | Corrected spec 1 by comment. Approved spec 2 although it was still partly wrong. Answered the agent in the CLI. PR opened by hand (script bug). | Spec quality poor, agent caught it. See details. |
| 2026-11-25 | #12 Runner skeleton (T2.1) | factory | A | Merged (PR #14) | 0 by the agent. The spec had 3 open questions, unanswered. | Approved without answering the spec questions. Merge conflict in `decisions.md` fixed by Claude during review. | First factory task built by the factory. See details. |

## Details

### #11 – Chat window styling (AdamAddon)
- **Timeline:** Ideas 09:48 → spec 1 at 09:49 (46 s) → Adam's comment → spec 2 at 09:53 (40 s) → Approved 09:59 → Building 09:59 (WF2, 16 s) → Your QA 10:19 → merged and Done 10:21.
- **Spec (qwen3:8b):** misread the idea twice. Spec 1 removed the 1px outline, the opposite of what Adam wanted. After Adam's comment, spec 2 fixed the goal but kept an acceptance criterion with the same mistake ("no 1px black outline remains"), invented `/adam chat`, and repeated an open question. Adam approved it anyway.
- **Agent (Claude Sonnet):** didn't build the wrong thing. It searched the addon, found no chat window and no `/adam chat`, and stopped with status `question`, giving the two possible readings. After Adam's answer it built `Features/Chat.lua` (208 lines) and one `.toc` line, inside the Target only. The final JSON block was printed but not saved.
- **Adam stepped in:** 1 spec comment, approval, 1 answer in the CLI (copied to the issue afterwards), and the run was started by hand (Basic A).
- **Factory problems found:** `run-manual.sh` couldn't open the PR (`gh` had no default repo, since Factory has two remotes) and showed an empty commit list (`git log` pager). Both fixed in `fa5af43`. The addon repo isn't updated after a merge, so the AdamAddon sync Action was added (T1.8).
- **Takeaway:** the human gate on the spec failed once here (a wrong criterion was approved), and the agent's "ask instead of guessing" rule caught it. Two safety nets, and the second one worked.

### #12 – Runner skeleton (factory, T2.1)
- **Timeline:** Ideas 09:50 → spec at 09:51 (45 s) → Approved 09:59 → waited in Approved while #11 was Building → Building 10:19 (WF2 queue) → Your QA 11:59 → merged and Done 12:04.
- **Spec (qwen3:8b):** good this time. The detailed idea (API copied from PLAN.md) gave a matching spec. Its 3 open questions weren't needed: the agent decided them itself and logged the choices in `decisions.md`.
- **Agent:** stdlib `http.server`, state in `runner/state/runs.json`, 5 unit tests. A good choice it made without being asked: on restart, a `running` run becomes `stuck`, so a crash can't block the factory. At the end it said "the PR is ready for merge" before the PR existed. Fixed in the prompt (`fb74714`).
- **Review (Claude, for Adam):** 5/5 tests pass. Live API test passed: 202/409, run state, restart. n8n reaches the runner from Docker via `host.docker.internal`, even though it listens on 127.0.0.1. Minor gaps moved to T2.2: `POST /runs` doesn't store `title`/`spec`/`qa`, and it accepts a missing `issue`.
- **Adam stepped in:** approval, run started by hand, merge. The script fix from #11 worked: the PR was opened by the script.
- **Factory problem found:** two branches that both append to `decisions.md` conflict. A shared append-only log invites merge conflicts with agent branches.

| Date | Issue | Target | Basic A/B | Result | Questions asked | Where Adam stepped in | Notes |
|---|---|---|---|---|---|---|---|
| 2026-11-25 | #15 Runner execution (T2.2) | factory | A | Merged (PR #16) | 0 | Approved, started the run by hand, merged. Merge conflicts on `decisions.md` (3 times) fixed by Claude. | Good code. Review found that the allowlist is not a security boundary. |
| 2026-11-25 | #17 Result parsing (T2.3) | factory | A | Merged (PR #18) | 0 | Approved, started the run by hand, merged. | First run under the new rules: clean PR, decisions in the commit body. |
| 2026-11-25 | #20 Runner README | factory | **B** | PR #22 in Your QA | 0 | Approved only. The build, push and PR were automatic. | First fully automatic run. Delayed by n8n running old workflow versions. |

### #15 – Runner execution (T2.2)
- **Agent:** background thread, worktree reuse, process-group kill on timeout, a run never stays `running`, only the runner pushes. 11 unit tests with a fake agent.
- **Review (Claude):** 11/11 tests pass. A real `claude -p` smoke run against a sandbox clone (local bare repo as `origin`) was `done` in 15 s. `curl` was blocked by the allowlist, but `Bash(python3:*)` could still run any code, so the allowlist is only a guardrail (fixed in T2.3, the real boundary is T3.2).
- **Problem:** the PR conflicted with `main` three times, because the agent and Claude both appended to `decisions.md`/`PLAN.md`. This led to the rule that agents don't edit shared docs.

### #17 – Result parsing (T2.3)
- **Agent:** parses the last ```json block, and anything unclear becomes `stuck` without a push. Allowlist narrowed, env vars renamed. 18 tests.
- **New rules worked on the first try:** the PR touched only `runner/`, its decisions were in the commit body, and it merged cleanly.

### #20 – Runner README (first Basic B run)
- **Timeline:** Approved → WF2 v2 started run `ea86a86485ae` at 13:06 → `claude -p` wrote and committed the README (about a minute) → the runner parsed `done` and pushed → WF4 (activated later) opened PR #22 → `Your QA` at 13:16.
- **Factory problem found:** n8n had been running old versions of WF1 and WF2 since the day before (draft vs. published, swapped on import). The old WF2 posted the manual command twice before the cause was found with the MCP. The T1.4 race fix had never been live. Fixed by creating fresh workflows from the repo JSON.
- **Takeaway:** the automatic path works end to end. The weak spot was keeping n8n in sync with the repo, not the agent.

| Date | Issue | Target | Basic A/B | Result | Questions asked | Where Adam stepped in | Notes |
|---|---|---|---|---|---|---|---|
| 2026-11-25 | #25 Runner docstring | factory | B | Merged (PR #26) | 1 (hand-made test question) | Answered the question. Approved nothing: WF1b moved it to Approved. | First question → answer → automatic rerun. About 2.5 min from answer to PR. |
| 2026-11-25 | #28 PvP flag icon | projects/AdamAddon | B | Merged (PR #29) after 1 retry | 0 | Approved, re-approved after Stuck, merged. | First automatic AdamAddon run. Stuck on the commit (allowlist), fixed in the prompt. |
| 2026-11-25 | #30 Runner reads prompt from origin/main | factory | B | Merged (PR #31) | 0 | Approved, merged, restarted the runner (twice). | Idea came from a gap found in #28. |
| 2026-12-07 | #32 Runner checks the agent's work (T3.1) | factory | B | Merged (PR #34) | 0 | Commented the 2 rules the spec lost, approved at once (before spec 2), merged. | The comment reached the agent as Q&A, so both rules were built. `checks` came back as a list, not text, so WF4 (#33) had to be fixed. |
| 2026-12-07 | #35 Rested area icon | projects/AdamAddon | B | Merged (PR #36) | 0 | Approved and merged. | First run with the T3.1 checks: runner-run `luajit` syntax check passed and appeared in the PR. |
| 2026-12-07 | #38 Track a buff on party tanks | projects/AdamAddon | B + sandbox | Merged (PR #39) | 0 | Answered the spec's gaps in one comment (placement, combat, no tank), approved. | First factory run inside the T3.2 sandbox. All three answers were followed. |

### #25 – question → answer loop (T2.6 test)
- Adam's answer → WF1b `Approved` (23 s) → WF2 v2 run (28 s) → `Your QA` with PR #26 (1 min 40 s). The agent used the answer (it listed defaults, as Adam asked). The setup (spec and question) was hand-made, and the rest was real.

### #28 – PvP flag icon (first Basic B AdamAddon run)
- **Timeline:** Ideas 13:55 → spec 13:56 (64 s) → Approved 13:58 → Building → **Stuck 14:00** → Adam re-approved 14:04 → Building → Your QA 14:05 (38 s, the agent only had to commit) → merged and Done 14:07.
- **Spec (qwen3:8b):** usable, but the test command `/togglepvporp` was wrong. The agent noticed it and wrote `/togglepvp`.
- **Run 1 stuck:** the agent built `Features/PvPFlag.lua`, but `git add`/`git commit` were denied, most likely because of a chained command (the allowlist only allows plain commands). It reported `stuck` instead of claiming success, and nothing half-done was pushed. Fix: `agent.md` now says exactly how to commit.
- **Run 2:** reused the worktree, found its own uncommitted files and committed them. Done in 38 s.
- **Not verified:** game API names (`UnitIsPVP`, `PLAYER_FLAGS_CHANGED`, badge textures), because the agent has no network and no copy of wow-ui-source. Adam's QA in game is the check. A T3.2 candidate: a read-only wow-ui-source in the container.
- **Gap found:** the runner read `agent.md` from the local checkout, so a merged prompt change only applied after a manual pull. → #30.

### #30 – runner reads the prompt from origin/main
- **Timeline:** Ideas 14:09 → Your QA 14:13 → Done 14:14. Five minutes from idea to merge.
- **After the merge:** the runner had to be restarted to load the new code. The first restart didn't pull (local `main` stayed behind), and the second with `scripts/start-runner.sh` did. Lesson: runner code changes need a pull plus a restart, and only the script does both.
- **Takeaway for the report:** the factory improved itself from a problem it found in its own run (#28 → #30).

### #32 – Runner checks the agent's work (T3.1, runner part)
- **Timeline:** Ideas 08:45 → spec 08:46 → Adam's comment and Approved 08:53 → Building 08:53 → PR #34 at 08:58 → merged 09:04. About 20 minutes.
- **Spec (qwen3:8b):** kept the structure of a detailed idea but dropped two rules: no push on a failed check, and "flagged only warns". Adam added them as a comment and approved without waiting for spec 2. The comment still reached the agent as Q&A.
- **Agent:** 126 lines in `main.py`, 10 new tests (28 in total, all pass). Checks before the push, rename-aware diff, fake `luajit` on PATH in the tests.
- **Review (Claude):** the agent returned `checks` as a list of `{name, status, command, output}`, but the idea said "plain text". WF4 (#33) was written for text, which would have printed `[object Object]`, and an empty list counts as true in JS. WF4 was fixed to format the list. Lesson: when two halves of a task are built separately, the shared data format must be pinned in the spec, or checked by one end-to-end test.

### #35 – Rested area icon (AdamAddon, T3.1 end-to-end test)
- **Timeline:** Ideas 09:17 → spec 09:18 → Building 09:19 → PR #36 at 09:21 → merged 09:22. About 5 minutes.
- **Spec (qwen3:8b):** right this time, from a 3-line idea. Its 3 open questions (style, events, texture) were details the agent decided itself.
- **Agent:** copied the `PvPFlag.lua` pattern (module, mover, preview, settings page), `IsResting()` + `PLAYER_UPDATE_RESTING`, Blizzard's `UI-StateIcon` texture. Still couldn't check API names against `wow-ui-source`.
- **Runner checks:** `lua-syntax: passed (luajit -b …)` in the PR body. No factory tests (only `projects/` changed) and not flagged, both correct. This is the end-to-end proof for T3.1.
- **Review (Claude):** small finding, `order = 29` is the same as `ItemText`. Harmless, since the menu has a tie-breaker.

### #38 – Track a buff on party tanks (AdamAddon, first run in the sandbox)
- **Timeline:** Ideas 09:50 → spec 09:51 → Adam's comment 09:55 → Building 09:56 → PR #39 at 09:58. About 8 minutes.
- **Spec (qwen3:8b):** right goal, but it didn't say where the tracker shows, what "alert" means, or what happens with no tank role (Classic often has none). Claude pointed out the gaps, and Adam answered all three in one comment before approving.
- **Agent (in the sandbox):** 538-line `Features/TrackPartyBuff.lua`. It followed all three answers (movable display like Tracked/Missing Buffs, checks only outside combat, nothing shown without a tank) and reused the secret-aura guards from `MissingBuffs`. It ran `luajit` itself, which it can only do in the container.
- **Sandbox evidence:** during the run the proxy saw only `api.anthropic.com`. The checkout has no remote, the runner pushed `issue-38`, and the runner-run `lua-syntax` check passed.
- **Takeaway:** pointing out the spec's gaps before approval took one comment and saved a `question` round trip.

### #44 – Survivor: player moves, gun fires by itself, monsters spawn (first Unity task, T4.0 end-to-end)
- **Flow:** Ideas → spec → Approved → the agent asked a `question`: Adam's monster sheet wasn't committed, so the agent couldn't see it. Claude made the monster grid, committed it to `main` and fast-forwarded `issue-44`. Adam answered → second run → PR #45 → Adam pressed Play: everything worked → merged.
- **Spec (qwen3:8b):** kept all three features in scope (movement, gun, spawning). Asked sensible questions (spawn rate, aiming, camera). One broken checkbox line (`- [`), and an invented AdamAddon-style test step (`/adam debug`) in a Unity task.
- **Agent:** 21 files, about 630 lines. Core helpers (`Vec2`, `SpriteGrid`, `FacingMath`, `Targeting`, `Cooldown`, `SpawnMath`) with 13 NUnit tests. A `GameController` builds everything in code. It didn't guess the missing art, and asked instead.
- **Runner checks:** `csharp-tests` passed, `unity-meta` passed. First run of both in production.
- **Where Adam stepped in:** committing the art, answering the question, testing in Unity. No compile errors in Unity, although the agent never ran Unity.
- **Takeaway:** a new stack (C#/Unity) worked on the first PR. Assets a task depends on must be committed before approval, and a branch that continues after a question doesn't pick up new `main` commits.

### #46 – Survivor: effects art for shots, hits and kills
- **Flow:** idea → spec → Approved → PR #47 on the first run, no question → merged. About 8 minutes.
- **Agent:** +181 lines. Animated bullet that rotates to its direction, plus muzzle flash, impact and explosion that remove themselves. Frame math in `Core/EffectGrid` with tests (17 in total).
- **Takeaway:** the art was committed and documented before the issue (lesson from #44), and the run needed no help.

### #48 – Survivor: spawn rate (Adam's own small tuning task)
- **Flow:** first run, a 2-line PR #49 (fire and spawn interval 0.75 s). Review waited 49 minutes (Adam busy), which explains the long total.
- **Takeaway:** a tiny task costs the same fixed overhead (refine, approve, review) as a big one.

### #50 – Survivor: monsters attack, player has 100 HP
- **Flow:** first run, PR #52, +132 lines → merged. About 12 minutes.
- **Agent:** `Core/Health` with tests (21 in total). Monsters stop within 2 units, play the attack animation and hit once per second. HP label, GAME OVER at 0. The agent chose 10 damage per hit and 1 hit per second itself (the idea left them open), and said so in the PR.

### #51 – Survivor: burst ability on Space
- **Flow:** idea → spec 1 → Adam answered qwen's questions in a comment → spec 2 → Approved → PR #53 on the first run → merged. About 19 minutes.
- **Spec (qwen3:8b):** spec 2 **lost most of Adam's answers**. It kept "50 damage per wave", but dropped monster HP (50, goblin 75) and "real bullets that stop at the first monster". The agent built what the spec said: every monster within 3 units dies, and monsters have no HP.
- **Why nobody caught it:** the agent only sees comments made *after* the latest spec as Q&A, and Adam's comment came before spec 2. The review (QA in Unity) checked that the ability worked, not that it matched the answers.
- **Takeaway:** the weakest link is the local refine model on a spec with many details. A human must compare spec 2 with their own answers before approving. A fix would be to pass every human comment to the agent, not only the ones after the spec.
