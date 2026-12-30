import json
import platform
import time
from pathlib import Path
from statistics import mean
from patchpilot.search import Search


def metrics(paths: list[str], labels: set[str]) -> dict[str, float]:
    if not labels:
        raise ValueError("missing labels")
    matches = [i for i, p in enumerate(paths[:5], 1) if p in labels]
    return {
        "hit@5": float(bool(matches)),
        "recall@5": len(set(paths[:5]) & labels) / len(labels),
        "rr@5": 1 / matches[0] if matches else 0.0,
    }


def evaluate(engine: Search, manifest: dict) -> dict:
    issues = json.loads(Path("fixtures/issues.json").read_text())
    if manifest != json.loads(Path("fixtures/manifest.json").read_text()):
        raise ValueError("expected fixture snapshot")
    rows = []
    for key in manifest["issue_ids"]:
        start = time.perf_counter_ns()
        files = engine.rank(issues[key])
        rows.append(
            dict(issue_id=key, files=files, elapsed_ns=time.perf_counter_ns() - start)
        )
    labels = json.loads(Path("evaluator/labels.json").read_text())
    for row in rows:
        row["metrics"] = metrics(
            [f["path"] for f in row["files"]], set(labels[row["issue_id"]])
        )
    return dict(
        machine=[
            platform.system(),
            platform.machine(),
            platform.processor(),
            platform.python_version(),
        ],
        inputs="fixtures/issues.json",
        k=5,
        k1=1.2,
        b=0.75,
        n=len(rows),
        rows=rows,
        averages={k: mean(r["metrics"][k] for r in rows) for k in rows[0]["metrics"]},
    )
