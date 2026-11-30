# P0/P1 operational and audit contract

Routine editorial tasks remain content-only. The five saved prompts were compared after replacing the task identity; they were otherwise identical (25,132 characters each). Use the updated prompt and the actual slot. No schedule changes or paid key are required.

## Events

Append new sections to audit_issues_log.md; each new section must contain one or more single-line comments of the form:

    <!-- NABD-AUDIT-EVENT {"event_id":"unique","event":"RUN","utc":"2026-11-30T02:00:00Z","task":"NABD-task-00","status":"INCOMPLETE_AUDIT"} -->

Use UTC timestamps, unique IDs, evidence and immutable history. ISSUE fields: event_id, event, utc, cycle_id, discovering_model, offending_model, severity, defect_type, is_repeat_offense, affected_files_or_items, evidence_before, fix_after, status=verified_fixed, root_cause_id. root_cause_id identifies a single objective underlying defect, not an arbitrary split. CLEAN_RUN: discovering_model, audited_model, audited_cycle, tier1_complete, tier2_complete, evidence. DISPUTE: issue_id, claimant, counter_evidence. DISPUTE_RESOLUTION: dispute_id, reviewer, outcome (upheld means the dispute was upheld and the original flag was false; rejected means the original flag stands; unresolved has no score change), reason. PENDING, STYLE, INCOMPLETE_AUDIT require evidence and award no points. Every run appends RUN with task and honest status. Keep a human-readable report and all six checklist items as specified in the scheduled prompt. Legacy events are read from the existing historical Markdown sections; do not rewrite them. Run scoreboard --check before work and --write after events. Never delete historical models or reset points.

## Publisher and scheduling

The collector has existing workflow_dispatch support: Actions → Refresh news and deploy Nabdh → Run workflow, main, refresh_feed=true. For an import-only recovery use refresh_feed=false; the existing manual path also refreshes opportunities. GitHub schedule is best effort and its shared concurrency group serializes publication; pending jobs can be superseded. Recorded scheduled starts 2026-11-29 17:46:33, 19:34:53, 2026-11-30 00:08:18, 01:37:55 UTC prove delays, not a specific cause. An external dispatch supervisor would require separately authorized credentials and infrastructure; do not add secrets or change the five schedules. The owner must resolve task-30 requires_user_action=true; its last run returned no content.

Persist independent work units on unique draft branches using editorial_checkpoint.py. Commit the checkpoint with its source evidence and candidate batch; retry from the recorded SHA after inspecting latest main and pending PRs. No checkpoint bypasses Tier 1, Tier 2, exact-head CI, import or deployment. Checkpoints do not provide cross-branch locking; reconcile duplicate units before merge.

## Requirement preservation checklist

- [ ] Full Tier 1 audit of every published dataset and candidate preview passed; no sampling.
- [ ] Tier 2 live review of all previous and current changes, pre-run learning, six preflight checks, exact-head CI, triple statistics verified.
- [ ] Exact historical scoreboard, repeat-offense penalties, disputes and append-only logs preserved; no false clean credit.
- [ ] New news paired inbox and auto-import, Blob fallback, all existing Arabic/project/image/library and 20-source Saudi opportunity requirements retained.
- [ ] Existing UI, data, archival, collector cadence, opportunity cadence and import features untouched; no paid API key.
- [ ] Actual import/index/deployment/publication verified before reporting success.

The draft checklist is intentionally unchecked until verified.