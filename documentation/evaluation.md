# Evaluation

Where the factory worked, where it stopped, and where Adam had to step in. Sources: `evaluation-log.md` (one entry per task), `metrics.md` (snapshot 2026-12-14, from GitHub) and `decisions.md`.

## What ran through it

18 issues went through the refine step between 2026-11-25 and 2026-12-14. 16 were merged. The other two (#3, #5) were workflow tests, closed on purpose.

| Target | Tasks | Examples |
|---|---|---|
| `factory` (the factory building itself) | 8 | runner skeleton, execution, result parsing, runner checks |
| `projects/AdamAddon` (Lua, existing codebase) | 5 | chat styling, PvP flag icon, rested icon, party buff tracker |
| `projects/Survivor` (C#/Unity, from an empty folder) | 5 | movement and spawning, effects, monster attacks, burst ability |

12 tasks ran fully through the runner (Basic B), and 6 of them in the T3.2 sandbox. There were 22 agent runs for 18 tasks.

| Measure | Value |
|---|---|
| Merged on the first run (no question, no stuck) | 11 of 16 (69%) |
| Questions from the agent | 3 (one of them a hand-made test) |
| Stuck runs | 1 |
| Median: refine / waiting for approval / build / review | 0.8 / 3.0 / 2.2 / 3.9 min |
| Median: idea to merge | 14.5 min |

Building is the cheapest stage. Most of the time goes to the two human gates, approval and review.

## Where it worked

- **The full loop runs without help.** From #20 on, Adam only approved and merged. n8n refined, started the run, collected the result, opened the PR and moved the labels. The question loop worked too: in #25 it took 2.5 minutes from Adam's answer to a new PR.
- **The agent asks instead of guessing.** In #11 the approved spec was wrong, and the agent stopped with a question instead of building the wrong thing. In #44 it asked for art that wasn't committed instead of drawing placeholders.
- **The agent reports failure honestly.** In #28 it couldn't commit, said `stuck`, and nothing half-done was pushed.
- **Three different stacks.** The same prompts, runner and workflows built Python for the factory, Lua for a WoW addon, and C# for a Unity game started from scratch. The Unity game ran without compile errors on every PR, although the agent can't run Unity. The design made that possible: logic in plain C# tested with `dotnet test`, and Unity code kept thin.
- **The factory improved itself.** #28 found that the runner read a stale prompt, and #30 fixed it through the factory in 5 minutes. T3.1 (the runner checks its own agent) was built by the factory in #32.
- **The sandbox holds.** In the T3.2 probe the agent tried GitHub, other hosts, `git push`, SSH keys and tokens. Everything was blocked or absent, and the proxy log of real runs showed only the model API.

## Where it stopped

- **The local refine model loses details.** qwen3:8b was the weakest link. In #11 it misread the idea twice. In #32 it dropped two rules. In #44 it invented an addon command (`/adam debug`) for a Unity task. In #51 the second spec lost most of Adam's answers (monster HP, bullets that stop at the first monster), and the agent built the spec, not the answers. It does well on short, clear ideas (#35, #46, #50) and badly on long ones with many details.
- **Comments before the spec don't reach the agent.** The agent sees only the latest spec, plus comments made after it. That rule is why #51 went wrong. In #32 the same rule helped, because Adam commented after the spec.
- **Review checked behavior, not the spec.** Adam tested #51 in Unity, saw a working ability and merged. Nobody compared it with the answers. Neither of the human gates caught the gap.
- **Keeping n8n in sync.** In #20, n8n ran old workflow versions for a day, because of the draft vs. published split on import. The agent was fine; the deployment wasn't.
- **Shared files cause conflicts.** Agent branches and interactive work both appended to `decisions.md` and `PLAN.md`, which conflicted three times in #15. Fixed by a rule: agents don't edit shared docs, and they put their decisions in the commit body.
- **Data the factory can't see.** Assets that exist only on Adam's disk never reach the agent (#44). A branch that continues after a question doesn't get new `main` commits, so Claude had to fast-forward `issue-44` by hand.
- **Interfaces between two tasks.** #32 (runner) returned `checks` as a list, while WF4 (#33) expected text. Each half was correct on its own.

## Where Adam stepped in

Every task needs one approval and one merge. That is the design, not a failure. Beyond that:

| Kind | Tasks |
|---|---|
| Corrected or filled in the spec by comment | #11, #32, #38, #51 |
| Answered the agent's question | #11, #44 (#25 was a test) |
| Re-approved after `stuck` | #28 |
| Tested by hand (in WoW or in Unity), since the agent can't run either | all AdamAddon and Survivor tasks |
| Factory fixes in interactive sessions with Claude | n8n draft/published (#20), merge conflicts (#12, #15), WF4 format (#33), sprite sheets prepared for the agent (#44–#51) |

The interventions moved over time. Early on they were factory bugs (scripts, n8n deployment, conflicts). Later they were about meaning: is the spec what Adam meant?

## What I would change

1. **Pass every human comment to the agent**, not only the ones after the latest spec. That would have prevented #51.
2. **Show the spec as a diff against Adam's answers**, or replace the 8B model with a stronger one in the refine step. This is the stage that loses information.
3. **An AI review of the PR against the acceptance criteria and the comments** (one of the extensions not built). It would catch "works, but not what was asked" before the merge.
4. **Rebase a continued branch on `main`** before the next run.

## Limits of this evaluation

- One user, one machine, 18 tasks. The numbers show tendencies, not statistics.
- "Adam's comments" can't be separated from bot comments by author (n8n uses Adam's account), only by the hidden marker.
- T3.3 (wow-ui-source in the sandbox) was tested in a throwaway repo, not in a real factory run.
- The agent's Unity and WoW code is only checked by Adam playing the game. No automated test covers it.
