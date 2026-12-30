# PatchPilot

Find likely Python files for a maintenance report at a committed Git revision. Browse ranked files, inspect matching lines and compare your search with historical fixes. The CLI and browser workspace read local Git objects and run on CPU. The default search needs no model weights, account or API key.

**[Read the project handbook](docs/handbook.md)** · [Download the 27-page PDF](https://github.com/softdev-kartik-singhal/patch-pilot/raw/main/docs/PatchPilot-Handbook.pdf) · [Explore the evaluation matrix](docs/evaluation.csv)

The handbook follows one bug through the system, explains the stack and training data, and compares all 13 historical issues. For interview preparation, start on PDF page 19. Pages 21–27 contain 35 practice questions with model answers, seven whiteboard problems and seven exercises.

![PatchPilot searching the synthetic trip report and highlighting a matching Python function](docs/workspace.png)

## Clean start on macOS

Use a full clone with Python 3.12, Git and Node 22.18 or newer in the 22.x series. Run from the repository root. The shortcut after cloning is `make setup check demo serve`. The explicit commands follow.

```sh
git clone https://github.com/softdev-kartik-singhal/patch-pilot.git
cd patch-pilot
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pytest -q
python -m patchpilot index
python -m patchpilot search "DateFormatter loses labels" -k 3
python -m patchpilot evaluate
```

For a repeatable demo run `python -m patchpilot index && python -m patchpilot evaluate`. Expect 12 chunks and first hits dates.py, distance.py and summary.py. See [observed output](docs/baseline.json). Scores express lexical relevance. They have no probability interpretation.

## Browser demo

From the activated environment in the repository root, build the React client and launch FastAPI.

```sh
npm ci --prefix web
npm run build --prefix web
python -m uvicorn patchpilot.api:create --factory --host 127.0.0.1 --port 8017
```

Open [Issue explorer](http://127.0.0.1:8017) or [interactive API docs](http://127.0.0.1:8017/docs). The first screen searches the synthetic trip report. Choose a file to see the matching source. Open **BM25 baseline** to compare rankings and **Reveal expected files** to check your answer. Review buttons save your latest explicit opinion. The browser accepts only approved samples.

For real examples, run `python -m study.fetch` from the project root, then start or restart the server. This fetches the pinned public SWE-bench subset and shallow Git objects into .patchpilot. Select Requests #2931 to explore a fusion miss, then reveal the historical diff. Changing the report hides the answer. Return to an older revision using the snapshot menu. Stop the server with Ctrl+C.

| Resource | Contents |
|---|---|
| [Study guide](study/README.md) | Data import, optional CodeBERT setup and reproduction |
| [Release study](docs/results.md) | Metrics, trade-offs and failure analysis |
| [API and data model](docs/workspace.md) | Routes, errors, lifetimes and privacy |
| [Portfolio guide](docs/portfolio.md) | Pitch, live demo and deployment |
| [Interview practice](docs/interviews/release.md) | Phases 2–6 |

## CLI contract

* `index` pins the synthetic fixture via fixtures/manifest.json. For another trusted local Git directory use `python -m patchpilot index --root ./fixtures/trailbook --revision HEAD`. The approved directory must exist. Paths are relative to it. Only committed files count. Successful builds atomically replace the current private cache. A failed build leaves the previous snapshot accessible, so check the returned SHA.
* `search "issue" -k 5` returns up to five files with inclusive one-based lines. Example excerpt for DateFormatter is `{"path":"dates.py","lines":[4,8],"symbol":"DateFormatter","evidence":["date","dateformatter","formatter"]}`. Unknown terms alone yield `"files":[]`. Empty input exits 1 with `{"error":"expected 1–4096 characters and k in 1–5"}` on stderr.
* `evaluate` expects the default manifest and outputs one row per issue plus averages. Restore the demo or reset the disposable index with `python -m patchpilot index`. A missing commit yields `{"error":"Git snapshot unavailable"}`. For a shallow clone run `git fetch --unshallow`.

Use approved, non-sensitive UTF-8 Python sources only. Common dependency, generated and secret names and some credential patterns are skipped heuristically. Tokens may retain sensitive strings. Keep .patchpilot local. Shell history can retain query arguments. Limits are 200 KB per file and 4 MB total source. The optional historical study and HTTP service use separate indexes.

If the web route returns 404, build the client before starting the server. If a snapshot fails, verify the pinned commits are present and the export matches the frozen manifest. To reset disposable historical data, stop the server, rename .patchpilot/history to an unused backup name, and rerun the fetch command. Preserve reviews.sqlite and avoid committing local caches.

See [design](docs/design.md), [handoff](PROGRESS.md) and [interview practice](docs/interviews/session.md).

For a full release check, follow [the replay instructions](study/README.md#verify-a-release-replay) and run `make verify-release`. This optional check requires the historical snapshots and ML environment.

For parameter limits and HTTP error recovery see [input validation](docs/workspace.md#input-and-error-handling). The main CLI emits JSON errors on stderr. It exits with 2 for argument syntax errors or 1 for invalid values and runtime errors. Pass an explicit --root whenever using --revision, including HEAD. Run the index command again to replace an incompatible or damaged cache.
