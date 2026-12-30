"""Export the two recorded test runs without model downloads or inference."""

import csv
import json
import sys
from pathlib import Path
from typing import TextIO

DOCS = Path(__file__).resolve().parents[1] / "docs"


def rows():
    for run, filename in (("offline", "release"), ("dense", "codebert")):
        report = json.loads((DOCS / f"{filename}.json").read_bytes())
        for case in report["rows"]:
            if case["split"] != "test":
                continue
            for trial in case["runs"]:
                for method, result in trial["methods"].items():
                    rr = result["rr@5"]
                    yield {
                        "repository": case["repo"],
                        "issue": case["issue"],
                        "base_commit": case["revision"],
                        "run": run,
                        "variant": trial["variant"],
                        "method": method,
                        "indexed_files": case["files"],
                        "candidate_files": trial["candidates"],
                        "union_recall": trial["candidate_recall"],
                        "first_hit_rank_at_5": round(1 / rr) if rr else "",
                        "hit_at_5": int(result["hit@5"]),
                        "recall_at_5": result["recall@5"],
                        "rr_at_5": rr,
                        "elapsed_ns": result["elapsed_ns"],
                        **{
                            f"rank_{i + 1}": path
                            for i, path in enumerate((result["paths"] + [""] * 5)[:5])
                        },
                    }


def export(stream: TextIO) -> None:
    records = list(rows())
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)


if __name__ == "__main__":
    export(sys.stdout)
