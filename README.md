# Factory

A small software factory, built as an exam project. You write a task as a GitHub issue. n8n refines it with a local LLM, and after you approve it, Claude Code builds it on its own branch. Every result comes back as a pull request for review.

**📄 Report: [documentation/report/report.md](documentation/report/report.md)** · [PDF](documentation/report/report.pdf)

## Hand-in

| Deliverable | Where |
|---|---|
| Working factory: n8n workflows | [`n8n/workflows/`](n8n/workflows/) (WF1, WF1b, WF2, WF3, WF4) |
| Working factory: runner | [`runner/`](runner/) ([README](runner/README.md)), sandbox in [`sandbox/`](sandbox/) |
| Architecture diagram | [`documentation/architecture.svg`](documentation/architecture.svg) (also in the report, section 1) |
| Specification template | [`templates/spec-template.md`](templates/spec-template.md) |
| Prompt for the AI step | [`prompts/refine.md`](prompts/refine.md) (agent wrapper: [`prompts/agent.md`](prompts/agent.md)) |
| Tasks run through the factory | 16 merged, listed below; details in [`evaluation-log.md`](documentation/evaluation-log.md) |
| Report (max 5 pages) | [`report.pdf`](documentation/report/report.pdf) ([Markdown source](documentation/report/report.md)) |

Tasks run through the factory (issue → pull request):

| Issue | PR | Task | Target |
|---|---|---|---|
| [#11](https://github.com/AdamHoppe98/Factory/issues/11) | [#13](https://github.com/AdamHoppe98/Factory/pull/13) | Chat window styling | AdamAddon |
| [#12](https://github.com/AdamHoppe98/Factory/issues/12) | [#14](https://github.com/AdamHoppe98/Factory/pull/14) | Runner skeleton (T2.1) | factory |
| [#15](https://github.com/AdamHoppe98/Factory/issues/15) | [#16](https://github.com/AdamHoppe98/Factory/pull/16) | Runner execution (T2.2) | factory |
| [#17](https://github.com/AdamHoppe98/Factory/issues/17) | [#18](https://github.com/AdamHoppe98/Factory/pull/18) | Runner result parsing (T2.3) | factory |
| [#20](https://github.com/AdamHoppe98/Factory/issues/20) | [#22](https://github.com/AdamHoppe98/Factory/pull/22) | Runner README | factory |
| [#25](https://github.com/AdamHoppe98/Factory/issues/25) | [#26](https://github.com/AdamHoppe98/Factory/pull/26) | Runner docstring: env vars | factory |
| [#28](https://github.com/AdamHoppe98/Factory/issues/28) | [#29](https://github.com/AdamHoppe98/Factory/pull/29) | PvP flag icon | AdamAddon |
| [#30](https://github.com/AdamHoppe98/Factory/issues/30) | [#31](https://github.com/AdamHoppe98/Factory/pull/31) | Agent prompt from origin/main | factory |
| [#32](https://github.com/AdamHoppe98/Factory/issues/32) | [#34](https://github.com/AdamHoppe98/Factory/pull/34) | Runner checks the agent's work (T3.1) | factory |
| [#35](https://github.com/AdamHoppe98/Factory/issues/35) | [#36](https://github.com/AdamHoppe98/Factory/pull/36) | Rested area icon | AdamAddon |
| [#38](https://github.com/AdamHoppe98/Factory/issues/38) | [#39](https://github.com/AdamHoppe98/Factory/pull/39) | Track a buff on party tanks | AdamAddon |
| [#44](https://github.com/AdamHoppe98/Factory/issues/44) | [#45](https://github.com/AdamHoppe98/Factory/pull/45) | Player, gun, monsters | Survivor |
| [#46](https://github.com/AdamHoppe98/Factory/issues/46) | [#47](https://github.com/AdamHoppe98/Factory/pull/47) | Effects art | Survivor |
| [#48](https://github.com/AdamHoppe98/Factory/issues/48) | [#49](https://github.com/AdamHoppe98/Factory/pull/49) | Spawn rate | Survivor |
| [#50](https://github.com/AdamHoppe98/Factory/issues/50) | [#52](https://github.com/AdamHoppe98/Factory/pull/52) | Monsters attack, player HP | Survivor |
| [#51](https://github.com/AdamHoppe98/Factory/issues/51) | [#53](https://github.com/AdamHoppe98/Factory/pull/53) | Burst ability | Survivor |


- Evaluation (long version): [documentation/evaluation.md](documentation/evaluation.md), with the raw log in [evaluation-log.md](documentation/evaluation-log.md) and the numbers in [metrics.md](documentation/metrics.md)
- Assignment: [Exam.project.description-version.2.md](Exam.project.description-version.2.md)
- Plan and task status: [PLAN.md](PLAN.md)
- Decisions: [documentation/decisions.md](documentation/decisions.md)

| Folder | Contents |
|---|---|
| `n8n/workflows/` | Exported n8n workflows (JSON) |
| `runner/` | Python runner that starts the coding agent |
| `prompts/`, `templates/` | AI step prompt, agent prompt, spec template |
| `projects/AdamAddon/` | Project the factory builds: a Lua WoW addon (git subtree) |
| `projects/Survivor/` | Project the factory builds from scratch: a 2D Unity game (C#) |
| `documentation/` | Decision log, evaluation log, report |
