# NABD model performance & audit statistics

Last updated (UTC): 2026-11-29T10:59:09Z

Stable task-slot labels are used because distinct underlying model identities have not been established. The initial `last_run` values in JSON are baseline timestamps, not assertions that those tasks completed a run. Replace each with its actual run timestamp when recorded. Scores and counters start at zero, with no clean-run credit for initialization.

| Model/task | Score | Critical found | Minor found | Critical caused | Minor caused | Repeat offenses | Clean runs | False flags | Last run (UTC) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| NABD-task-00 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2026-11-29T10:59:09Z (baseline) |
| NABD-task-10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2026-11-29T10:59:09Z (baseline) |
| NABD-task-20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2026-11-29T10:59:09Z (baseline) |
| NABD-task-30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2026-11-29T10:59:09Z (baseline) |
| NABD-task-40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2026-11-29T10:59:09Z (baseline) |

## Append-only run history

| UTC | Cycle ID | Task | Status | Score change | Evidence |
|---|---|---|---|---|---|
| 2026-11-29T10:59:09Z | bootstrap-20261129T105909Z | Initialization | INITIALIZATION | 0 | Prior task-00 reported incomplete audit; Git Blob fallback verified for feed and editorial. See audit_issues_log.md. |
