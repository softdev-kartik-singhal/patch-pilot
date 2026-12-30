# PatchPilot portfolio notes

## 45-second pitch

“PatchPilot helps a maintainer decide where to start reading after a bug report arrives. You choose a Git revision and describe the issue. It ranks up to five files and shows the functions and lines behind each result. I built a Python AST index, compared BM25 with vector search and rank fusion, and trained a small experimental reranker. I evaluated against the actual files changed in historical fixes while keeping the patches out of retrieval. On 13 selected Flask and Requests reports, the offline fusion method found at least one relevant file in 12. The interesting part is where it failed. The UI lets you compare it with keyword search and reveal the patch to diagnose the difference.”

## Two-minute demo

| Time | Action and narration |
|---|---|
| 0–20 s | Start the local app with history installed. Point to the Trailbook revision. The 59-second report needs both a rounding fix and singular text. |
| 20–45 s | Open summary.py and duration.py. Show the highlighted range, matching words and the floor division. Submit an explicit review and reveal expected files. |
| 45–75 s | Select psf/requests #2931. Point to the pinned base revision. Inspect the fusion list before opening the answer. |
| 75–100 s | Expand BM25 baseline. Point out requests/models.py at rank three. Reveal the historical fix and expand its diff. Explain why this is a ranking failure. |
| 100–120 s | Return to Trailbook. Show the held-out comparison and explain why a small training set limits the case for shipping the learned model. |

## System design walkthrough

Start with the [diagram](design.md). Trace a report from the browser to the rank endpoint and the ready snapshot. Explain why immutable Git objects prevent a later checkout from invalidating a line range. BM25 reads postings for matching terms. The CPU vector baseline scans every chunk. Each engine collapses matches to file ranks before fusion. Source lookups stay inside the selected snapshot. Query IDs connect ordered result paths to explicit votes without retaining the report body. A separate evaluation process uses patch labels after candidate generation. To scale, share immutable artifacts by digest, isolate the indexing workers and measure whether approximate retrieval is necessary.

## Debugging story

Requests #2931 had a useful keyword match but the fusion top five missed the fix. I compared the recorded lists in [the offline run](release.json). BM25 placed requests/models.py third, sparse cosine omitted it from its top five and the union covered the label. All 14 files were candidates. That ruled out missing source as the cause. Reciprocal rank fusion promoted files supported by both methods and pushed the relevant file below the cutoff. The experimental reranker restored it to third. I kept the BM25 comparison visible so a reviewer can recover that lead without relying on a trained model. A single example cannot establish that the reranker is better.

## Resume bullets

- Built a Python and React bug-localization workspace with revision-pinned AST indexing, ranked file evidence, historical patch comparison and query-scoped reviews.
- Evaluated four ranking strategies on 13 held-out SWE-bench reports across Flask and Requests, measuring 12/13 Hit@5 for offline rank fusion and tracing a miss through candidate recall and per-engine ranks.

## Deployment options

**Local.** Follow the [README](../README.md) to serve the built client and FastAPI on one loopback port. The baseline uses no paid service. After optional downloads it can run offline.

**Hosted plan only.** Use a single small Linux VM with Python 3.12 and Git, build static assets with Node 22, keep the full fixture history, and run one Uvicorn worker behind a TLS reverse proxy. Start with the synthetic snapshot only. Disable interactive API docs for public access, add authentication, secure cookies, request size and rate limits, and a review retention policy before opening writes. Keep SQLite on persistent storage. Do not mount arbitrary repositories. Start with one or two vCPUs and 2 GB RAM for the sparse baseline and measure under load before increasing capacity. Monthly cost is approximately 730 times the hourly VM rate plus storage GB-months, backup retention and egress. For illustration, an assumed $0.01/hour VM gives $7.30/month before storage and traffic. The rate is illustrative. No hosted service was created.
