# Review workspace contract

Run one FastAPI process on loopback. The server admits only the pinned synthetic fixture and explicitly selected, hash-verified historical cases. Snapshot IDs resolve through this catalog. The browser cannot submit repository URLs or arbitrary filesystem locations. Build state progresses from idle to building to ready or failed. A ready item contains its own source strings, chunk index, immutable revision, versions and parse failure paths in memory. Selecting a previous snapshot restores its code and ranking while clearing the current query. Restarting rebuilds on demand. The CLI cache is independent.

The browser gets an opaque HttpOnly same-site reviewer cookie. SQLite at .patchpilot/reviews.sqlite stores query IDs, random reviewer IDs, snapshot IDs, revisions, ranking settings, durations and ordered file paths. It stores only explicitly submitted reviews. The most recent vote for each owned query and path wins. Opening a file records no vote. Query text stays out of the database and access logs. This is a local demo with browser sessions, no account system or public write access controls. Use one trusted local user and keep the database private.

| Request | Example result |
|---|---|
| GET /samples | Approved snapshots, revision SHAs and sample issues |
| POST /snapshots with `{"snapshot":"trailbook"}` | 202 `{"buildId":"trailbook"}` |
| GET /snapshots/trailbook | 200 status and manifest when ready |
| POST /rank with `{"snapshot":"trailbook","issue":"DateFormatter","k":5,"method":"fusion"}` | 200 queryId, model, files with symbol, lines, evidence and ranks, plus BM25 baseline |
| GET /source/trailbook?path=dates.py | 200 source string from the same revision |
| POST /feedback with `{"queryId":"<returned ID>","path":"dates.py","opinion":"useful"}` | 200 `{"saved":true}` |
| POST /reveal/trailbook/T1 with the unchanged sample rank request | 200 `{"paths":["dates.py"]}` |

Unknown snapshots and inaccessible results return 404. Queries before readiness return 409 `{"detail":"Build this snapshot first"}`. Blank reports return 422. Invalid limits also return 422. Fix reveal checks for the exact sample text. This prevents accidental viewing during exploration. Public benchmark labels are discoverable elsewhere. Use /docs for live schemas.

For historical samples the reveal response also includes the original patch. The browser renders it as escaped, selectable text under **View historical diff**. It never applies patches. Historical IDs appear next to the revision in the snapshot menu. The production UI uses the offline cosine engine for fusion. The heavy encoder and trained model are isolated in the study command.

## Input and error handling

Send POST requests as JSON objects with unique keys. The request body limit is 65,536 bytes including JSON syntax, also for streamed requests. Unknown body fields are rejected. Text values must contain non-whitespace characters and cannot contain NUL.

| Field | Accepted input |
|---|---|
| snapshot | Catalog ID, up to 128 characters. Send only this field to POST /snapshots. |
| issue | 1–4096 characters. Reveal requires the unchanged report and matching snapshot. |
| k | JSON integer 1–5, default 5. Strings, floats and booleans are rejected. |
| method | fusion (default) or bm25 |
| path | One indexed path up to 4096 characters. The source route accepts exactly one path query parameter. |
| queryId | The 32 lowercase hexadecimal characters returned by rank, paired with the same browser session |
| opinion | useful, irrelevant or unsure |

A 413 response means the body is too large. A 422 indicates an invalid field or body, for example `{"detail":"k: Use an integer from 1 to 5."}`. The validation response omits submitted values. A 503 indicates that review storage or fix data could not be read or written during a request. Retry after checking the database and sample files. If the optional history export fails verification at startup, Trailbook stays available and the server logs a warning. Restore the verified export and restart to re-enable historical samples.

The browser times out each HTTP request after 15 seconds. It allows retries for ranking, source loading, review submission and fix reveal. An edited report clears prior results and hides the old answer.
