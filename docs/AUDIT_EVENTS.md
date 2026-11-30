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

## Normative scoring, dispute and triple statistics requirements (mandatory every run)

C. For every objective confirmed defect classify CRITICAL (broken/missing required image or link, missing/corrupted news/idea, corrupt file/schema/code, breach of explicit core requirement) or MINOR (typo, minor format inconsistency, small metadata/title mismatch). Fix and verify, then append a new immutable issue entry in audit_issues_log.md with unique issue_id, cycle_id, UTC timestamp, discovering_model, offending_model, severity, defect_type, is_repeat_offense boolean (same defect type previously confirmed against same model, excluding overturned entries), affected_files_or_items, evidence_before (exact observed defect, SHA/path/item, source), fix_after (exact verified fix and evidence), and status. Deduplicate by defect identity and root cause; never split a single issue to farm points. Record pending/unfixed issues separately, not scored as found-and-fixed. If both applicable audit tiers are complete and zero attributable objective defects are found, append exactly one CLEAN_RUN for that predecessor cycle (with coverage evidence); no clean award for incomplete audit. Subjective stylistic changes get 0 points and must not be logged as defects.

D. DISPUTE: the penalized task/model on its next run or next reviewer may append a DISPUTE referencing original issue_id, concrete counter-evidence, claimant and UTC. The following reviewer independently verifies against pinned evidence; append DISPUTE_RESOLUTION with upheld/rejected/unresolved and reason. If a false flag is confirmed, reverse the original point changes and associated affected counters, then deduct 1 point and increment false_flags for the false-flagging model. Never delete/overwrite the original entry, double-reverse, or adjudicate your own disputed flag when independent review is possible; unresolved disputes remain pending. Only confirmed objective issues, not subjective rewrites, earn points.

E. Scoring: verified CRITICAL found+fixed gives discoverer +2 and offender -2; MINOR +1/-1. Repeat same defect type against same model doubles offender deduction (-4 critical/-2 minor), discoverer stays +2/+1. CLEAN_RUN +1 stability point to preceding model, once per audited cycle. Verified false flag reverses original points then -1 to false flagger. Style-only 0. Track critical_found, minor_found, critical_caused, minor_caused, repeat_offenses, clean_runs, false_flags from valid events; use event IDs for idempotent scoring, no self-awards or invented attribution. Recalculate scoreboard deterministically from append-only event history, including disputes and reversals. Never reset points or erase history; negative scores allowed. If concurrent writes, refresh latest main, preserve all prior entries, merge append-only events by ID and recompute before PR/merge. No force-push or blind overwrite.

G. Triple statistics, every run: (1) include dedicated "Model Performance & Audit Statistics" in main report with all models' cumulative scores, critical/minor found and caused, repeat offenses, clean runs, false flags, last updated UTC, coverage, run ID and outstanding disputes; (2) maintain root models_scoreboard.md cumulative table plus append-only run-by-run history; (3) update root models_scoreboard.json EXACT schema (no additional keys): {"last_updated":"YYYY-MM-DDTHH:MM:SSZ","models":{"<model_name>":{"score":0,"critical_found":0,"minor_found":0,"critical_caused":0,"minor_caused":0,"repeat_offenses":0,"clean_runs":0,"false_flags":0,"last_run":"YYYY-MM-DDTHH:MM:SSZ"}}. JSON holds current derived totals; full cumulative event/run history remains in Markdown log and scoreboard; preserve every prior model. Record even incomplete/no-content runs with honest status, no fake clean point. Keep these three reporting locations synchronized in a small auditable PR, root audit_issues_log.md append-only. If GitHub write/checks unavailable, provide real proposed audit/scoreboard changes in report with explicit unpersisted status, no claim of saved history. Follow current docs/SCHEDULED_EDITOR_PROMPT.md: new news/project enrichment goes in unique editorial/inbox/ batch, not direct site/data/editorial.json edits; local import only for validation when applicable. No changes to schedules, protected files, workflows or code by routine editorial tasks.

The original rules above are normative. The structured event contract and Python implementation are mandatory, not substitutes for source evidence. Read this file at the pinned SHA. Use the exact scoreboard JSON schema from G; verify Markdown and report against derived totals.

## Compatibility evidence

At main 954219079052e628a2ec4e627060d20fbabc13b8: 802 feed records, 82 use exact collector attribution `صورة المصدر الأصلي`, 720 omit imageSource. The image URL is separate. Inbox allows empty or HTTPS attribution. ComfyUI b37a6534812561ec2b is the sole known legacy project with null publishedAt and absent firstSeenAt. Existing seen IDs need not be hex. No production data changes.


## Production outcome checkpoints

The publisher writes attempt events outside the disposable git checkout, records base SHA and actual content changes, and uploads the outcome artifact even on failure (90-day retention). A rerun regenerates from latest main and immutable inbox batches. The artifact describes publication, not the editorial agent's completed research or public rendering. A deployment action success is not independent browser verification. All-source outages report FAILED_SOURCE_FETCH even when independent imported content deploys. SUCCESS_NO_ELIGIBLE_CONTENT here means no new or updated publisher records; editorial agents must still prove full research and audits before using that outcome for themselves. The git-backed per-task draft checkpoints are validated in CI and on publication; persist actual candidate batches alongside them. No bypass of Tier 2 or exact-head CI.


CI also verifies the audit log and Markdown run history are exact append-only extensions of the pinned PR base and that all prior model identities remain. The known collector imageSource label is the only non-URL, nonempty attribution accepted; URL attribution uses the news-inbox validator itself.
