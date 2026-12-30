# PatchPilot

Find likely Python files for a maintenance report at a committed Git revision. This CPU-only CLI reads local Git objects. It needs no model, key or network at runtime.

## Clean start on macOS

Use a full clone with Python 3.12 and Git. Run from the repository root.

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

## CLI contract

* `index` pins the synthetic fixture via fixtures/manifest.json. For another trusted local Git directory use `python -m patchpilot index --root ./fixtures/trailbook --revision HEAD`. The approved directory must exist. Paths are relative to it. Only committed files count. Successful builds atomically replace the current private cache. A failed build leaves the previous snapshot accessible, so check the returned SHA.
* `search "issue" -k 5` returns up to five files with inclusive one-based lines. Example excerpt for DateFormatter is `{"path":"dates.py","lines":[4,8],"symbol":"DateFormatter","evidence":["date","dateformatter","formatter"]}`. Unknown terms alone yield `"files":[]`. Empty input exits 1 with `{"error":"expected 1–4096 characters and k in 1–5"}` on stderr.
* `evaluate` expects the default manifest and outputs one row per issue plus averages. Restore the demo or reset the disposable index with `python -m patchpilot index`. A missing commit yields `{"error":"Git snapshot unavailable"}`. For a shallow clone run `git fetch --unshallow`.

Use approved, non-sensitive UTF-8 Python sources only. Common dependency, generated and secret names and some credential patterns are skipped heuristically. Tokens may retain sensitive strings. Keep .patchpilot local. Shell history can retain query arguments. Limits are 200 KB per file and 4 MB total source. No historical adapter or HTTP service yet.

See [design](docs/design.md), [handoff](PROGRESS.md) and [interview practice](docs/interviews/session.md).
