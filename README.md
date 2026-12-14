# Factory

A small software factory, built as an exam project. You write a task as a GitHub issue. n8n refines it with a local LLM, and after you approve it, Claude Code builds it on its own branch. Every result comes back as a pull request for review.

**📄 Report: [documentation/report/report.md](documentation/report/report.md)**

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
