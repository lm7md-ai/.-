# NABD cumulative audit issues log

Append-only event history. Never remove or overwrite past entries. Scores are derived from confirmed, verified events and dispute resolutions; incomplete audits and initialization do not award points. Task labels identify scheduled slots, not necessarily different underlying LLMs.

## Initialization — 2026-11-29T10:59:09Z

- cycle_id: `bootstrap-20261129T105909Z`
- event: `INITIALIZATION`
- previous_cycle: `NABD-task-00` reported `INCOMPLETE_AUDIT` at 2026-11-29T10:56:08Z (reported result, not a completed audit)
- pinned_main: `7d4821f1f9c0d8f632b3fcf85c0c08d115f0dba0`
- evidence_before: All three cumulative audit files returned HTTP 404. Primary GitHub reads of `site/data/feed.json` and `site/data/editorial.json` returned zero content characters.
- fallback_test: Git Blob API retrieved and parsed feed (960557 characters, 800 items, blob 52ab2790fdea8bf0c2786ebb76228b89b6851819) and editorial (3086671 characters, 1253 entries, blob b852662604323a17c87790cae70b758d0fef9a4e).
- fix_after: Initialize the three cumulative files with zero baseline scores; enforce fallback reads in scheduled task configuration. No full audit or clean run is claimed.
- scoring: 0; no model fault adjudicated.

## manual-20261129T110442Z-NABD-task-00 — 2026-11-29T11:07:54Z

- event: `INCOMPLETE_AUDIT` (manual inline run; no clean award)
- task: NABD-task-00
- pinned_main: `7c7e1c8df84b3ca3b7b222ca1a611b00893282c2`
- coverage: inventory 971/971 tracked paths, parsed 8/8 published JSON snapshots; structural checks on 800 feed records, 1253 editorial records, 691 editorial ideas and 3792 editorial source references; 22 opportunities retrieved; 4 incoming batches (40 records) matched. Full semantic review, individual link/image requests and remaining tracked files not completed.
- recovery: fetch_file returned zero characters for site/data/feed.json and site/data/editorial.json; fetch_blob succeeded (960557 and 3086671 characters); both parsed. Local git ls-remote failed: Could not resolve host: github.com (exit 128). Raw/ranged fallback not needed for the recovered files.
- findings: 149 exact active enrichments, 651 active feed records without exact enrichment, 501 feed items without image references, 5 editorial entries lacking audience/nextSteps/limitations at least one; 1 URL-only match, no ID mismatch; no duplicate feed IDs/URLs or duplicate proposal titles detected. These are coverage findings, not attributable verified defects; no points assigned.
- editorial: two article-based Arabic entries prepared for the inbox; original source research completed for these entries. No project or opportunity updates; KAUST SRSI application-process page showed outdated 2026 dates, while search indexed 2027 details; direct current registration not verified, no changes made.
- gate: full audit and repository tests incomplete. Draft only; do not merge until verified. No score adjustments, no clean run, no disputes adjudicated.

## manual-20261129T112444Z-NABD-task-10 — 2026-11-29T11:26:46Z

- event_id: `clean-134-task00`
- event: `CLEAN_RUN`
- discovering_model: NABD-task-10
- audited_model: NABD-task-00
- audited_cycle: manual-20261129T110442Z-NABD-task-00
- evidence: PR #134 (head a044cc767e72dfcd250d2734a52fa2b3db7edb3e; merge 142248d50d71eb9f3252fcfe6b6fbcad7d3ae490); all five changed files inspected. CI run 46255911019 succeeded. Both news records imported exactly, source articles opened and factual claims verified against https://huggingface.co/blog/agentic-evals (overview and Raman example) and https://huggingface.co/blog/allenai/robotrack (307 annotated videos and two models). Required fields, Arabic titles and three practical steps per record checked. No project ideas or image fields introduced by the diff. Feed blob unchanged (52ab2790fdea8bf0c2786ebb76228b89b6851819). Inherited images have valid HTTPS syntax, but web image fetch was unsupported and curl failed DNS (exit 6); live renderability remains unverified and is outside the changed-image scope of Tier 2. No defect attributable to task-00 identified.
- Tier 1: 8/8 published JSON parsed, 800 feed, 1255 editorial, 151 active exact matches and index records, 691 ideas, 3794 source links checked structurally, 31 library and 22 opportunity records; no active duplicate IDs/URLs or detected editorial required-field errors. Approved historical URL exception applied. Legacy backlog 649; 299/800 image references; no penalty.
- score_delta: NABD-task-00 +1 stability, NABD-task-10 0. No repeat offenses or false flags.
- current editorial: 2 new exact-match Arabic news entries (c2bd7953104652e48b and 701a571706ec6c00de), original Hugging Face articles read and claims checked. No image changes; original thumbnails retained, direct binary verification unavailable. No project/opportunity additions. CI and merge require verification of this PR head.
