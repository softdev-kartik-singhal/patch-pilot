# Session handoff

## Phase 0

Commit e8e8085 added Trailbook, three reports and evaluator-only labels. The manifest in the following commit pins that SHA. No runtime dependencies. The original synthetic code reproduced 02/13/2025 for 13 February, 0.621371192237334 km for one mile and 0 minutes for 59 seconds. For T3 integer division discards the remainder before the summary appends a fixed plural. The desired display is 1 minute. Keep these bugs intact.

## Phase 1

Commit 3bb02cf added patchpilot, evaluator/score.py, tests, requirements.lock and docs/baseline.json. Python standard library at runtime. pytest checks the CLI and algorithms, Ruff formats and lints, mypy checks types. Use the README commands for both milestones. Commit subjects in Git describe the completed changes.

Observed on Python 3.12.7 with 12 chunks, zero parse failures and four passing tests, none skipped. All returned spans checked against disk. The malformed test file intentionally uses fallback. Labels changed scores in evaluation only. The positions 2 and 8 unit case yielded 1, 0.5 and 0.5. Actual three-case Hit@5, macro Recall@5 and MRR@5 were each 1.0. The report records warm ranking nanoseconds, excluding CLI startup and posting construction. Two extra package docstring matches came from journal and trail. These metrics reward early hits and coverage and do not penalize those trailing errors. Three hand-written cases share vocabulary with the source and give no estimate of performance on unfamiliar repositories.

No local blocker. Next, inspect an authorized historical export and validate its revision fields before building an adapter. No historical data bundled.

## Continuation prompt

Read AGENTS.md and PROGRESS.md. Implement phase 2 only. Start with three authorized resolved maintenance reports. Pin base_commit, use problem_statement alone, isolate patch labels, account for missing revisions, additions and renames, group duplicates before per-repository chronological splitting and document the date proxy. Freeze manifests, test leakage and update the handoff. Ask before large downloads or publication.

## Release handoff · phases 2–6

The historical adapter and subsequent milestones below supersede the earlier continuation prompt. All seven roadmap milestones are implemented. The local demo starts with `make serve` after setup. Open http://127.0.0.1:8017 and expect the synthetic two-file report. For the full study follow study/README.md. No published app, paid services or hosted accounts are required.

| Phase | Changes and input trace | Observed checks |
|---|---|---|
| 2 | study/fetch.py, study/history.py and evaluator/history.py pin Git objects, normalize reports and extract pre-fix paths. Requests 2678 collapses into the earlier 2674. | 14 test snapshots fetched, 13 unique cases ready. Rename, added path, duplicate and unresolved revision tests pass. |
| 3 | patchpilot/hybrid.py combines file ranks. patchpilot/encoder.py optionally encodes the same chunks with frozen PyTorch CodeBERT and FAISS. | Verified model checksum, ran the CPU model without fallback and separately exercised the missing-directory path. |
| 4 | study/train.py and patchpilot/rerank.py fit only the training partition of the development export. Each report produces a candidate union with path, symbol and retrieval features. | 55 offline training candidates, five positives, 100% held-out candidate recall for both runs. Small samples keep this experimental. |
| 5 | patchpilot/api.py and web/ connect FastAPI, SQLite and React. The T3 result opens the source at the index revision and an explicit review upserts one vote. | Chrome passed at 1340 and 390 px, including patch reveal and snapshot rollback. API tests cover session isolation, invalid paths, readiness, failed-build retry and hidden answers. |
| 6 | study/benchmark.py compares identical held-out queries and path-stripped copies. Requests 2931 shows a ranking miss. | Both saved reports verified against evaluator labels. See docs/results.md for observed metrics, timing and limitations. |

**Checks.** `make check` builds the frontend, formats in check mode, lints, checks 17 Python modules and runs 14 passing tests with none skipped. `make demo` retains the original synthetic metrics. `make smoke` uses local Chrome against the running server. API testing initially caught a missing route parameter. The fixed route and actual historical diff were exercised in Chrome. Older benchmark sources emit syntax warnings. No unresolved build blocker.

**Commits.** The implementation history records milestone subjects under 1680ceb, 00416f6, aa646cc, 0a88d63, b75e1ea and 46f0992. The report files include the source revision used by each measurement. For the demo, resume bullets and deployment options see docs/portfolio.md. For phase drills see docs/interviews/release.md.

**Optional follow-up prompt.** Read the release study and design a larger prospective evaluation using new authorized maintenance cases and larger candidate pools. Freeze the split before measuring. Keep these 13 cases out of training and make no external deployment.

## Final validation

Added `make verify-release` to replay both studies and check ranked paths and metrics against the release artifacts. Both runs matched on all 15 validation and test cases, including their path-removed variants. The dense replay used the pinned local model and existing cached source vectors. The regression test rejects reordered files and accidental fallback. The original study artifacts are unchanged.

## Parameter and error handling audit

The latest suite has 67 passing tests and checks 18 Python modules. Ranking rejects coercible limits and unexpected fields. Invalid JSON, duplicate keys and oversized bodies return client errors. Missing reveal data and runtime SQLite failures have retryable responses. CLI checks cover invalid flags, blank roots and revisions, unreadable index structures and preserving a previous index after a failed rebuild. Chrome tests inject one 503 each for ranking, source display, feedback and reveal and verify successful retries at desktop and mobile widths. The earlier counts in the release handoff describe the previous commit.

## Project handbook and interview materials

[Handbook](docs/handbook.md) and [print edition](docs/PatchPilot-Handbook.pdf) cover the implementation through 2e79e9d. The PDF appends the existing interviews/session.md and interviews/release.md drills. Regenerate [evaluation.csv](docs/evaluation.csv) with `python -m study.matrix > docs/evaluation.csv`. Its 208 rows cover both recorded runs, original and path-removed queries, four methods per run and the same 13 held-out issues. The CSV regression test checks that the committed export matches the reports. No new training or timing measurements were used for this documentation.
