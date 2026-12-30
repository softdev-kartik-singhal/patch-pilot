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

Unknown snapshots and inaccessible results return 404. Queries before readiness return 409 `{"detail":"Build this snapshot first"}`. Whitespace returns 422 `{"detail":"Empty report"}`. Invalid limits also return 422. Fix reveal checks for the exact sample text. This prevents accidental viewing during exploration. Public benchmark labels are discoverable elsewhere. Use /docs for live schemas.

For historical samples the reveal response also includes the original patch. The browser renders it as escaped, selectable text under **View historical diff**. It never applies patches. Historical IDs appear next to the revision in the snapshot menu. The production UI uses the offline cosine engine for fusion. The heavy encoder and trained model are isolated in the study command.
