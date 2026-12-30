"""Import authorized SWE-bench-style JSON arrays into a pre-fix inventory."""

import json
import argparse
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
from patchpilot.index import build
from evaluator.history import labels


def split(rows: list[dict], heldout: bool = False) -> tuple[list[dict], list[str]]:
    groups: dict[str, dict[str, dict]] = defaultdict(dict)
    duplicates = []
    seen = set()
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array of issues")
    fields = ("repo", "instance_id", "base_commit", "problem_statement", "created_at")
    for position, row in enumerate(rows, 1):
        if not isinstance(row, dict) or any(
            not isinstance(row.get(k), str) or not row[k].strip() for k in fields
        ):
            raise ValueError(f"missing or invalid required fields at row {position}")
        repo = row["repo"]
        key = row["instance_id"]
        if (
            not re.fullmatch(r"[\w-]+/[\w.-]+", repo)
            or repo.split("/")[1] in (".", "..")
            or not re.fullmatch("[0-9a-f]{40}", row["base_commit"])
            or key in seen
        ):
            raise ValueError("invalid repository, revision or duplicate ID")
        seen.add(key)
        text = " ".join(row["problem_statement"].casefold().split())
        if not text or len(row["problem_statement"]) > 4096:
            raise ValueError("invalid report length")
        try:
            date = datetime.fromisoformat(row["created_at"])
        except ValueError as exc:
            raise ValueError(f"invalid timestamp at row {position}") from exc
        if not date.tzinfo:
            raise ValueError("timezone required")
        item = {**row, "date": date.astimezone(timezone.utc).isoformat()}
        prev = groups[repo].get(text)
        if prev:
            item, other = sorted(
                [prev, item], key=lambda r: (r["date"], r["instance_id"])
            )
            duplicates.append(other["instance_id"])
        groups[repo][text] = item
    result = []
    for repo in sorted(groups):
        values = sorted(
            groups[repo].values(), key=lambda r: (r["date"], r["instance_id"])
        )
        n = len(values)
        for i, row in enumerate(values):
            part = (
                "test"
                if heldout or i >= max(0, n - max(1, n // 5))
                else "train"
                if i < min(n - 2, max(1, 3 * n // 5))
                else "validation"
            )
            result.append({**row, "split": part})
    return result, duplicates


def snapshot(root: Path, row: dict):
    folder = (root / row["repo"]).resolve()
    if not folder.is_relative_to(root.resolve()):
        raise ValueError("outside approved root")
    sources: dict[str, str] = {}
    sha, chunks, errors = build(
        str(folder), row["base_commit"], sources=sources, production=True
    )
    if sha != row["base_commit"]:
        raise ValueError("unexpected revision")
    return chunks, sources, errors


def inventory(path: Path, root: Path, heldout: bool = False) -> dict:
    if path.stat().st_size > 20_000_000:
        raise ValueError("export too large")
    rows, duplicates = split(json.loads(path.read_bytes()), heldout)
    cases = []
    for row in rows:
        info = {
            k: row[k] for k in ("repo", "base_commit", "instance_id", "date", "split")
        }
        try:
            chunks, _, errors = snapshot(root, row)
        except (OSError, subprocess.CalledProcessError, ValueError):
            info.update(status="unresolved or unsupported snapshot")
        else:
            patch = row.get("patch")
            if not isinstance(patch, str) or not re.search(r"(?m)^diff --git ", patch):
                raise ValueError(f"missing or invalid patch for {row['instance_id']}")
            info.update(
                status="ready",
                parse_failures=errors,
                chunks=len(chunks),
                **labels(row["patch"], {c.path for c in chunks}),
            )
        cases.append(info)
    return dict(duplicates=duplicates, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--heldout", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(inventory(args.export, args.root, args.heldout), indent=2))
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(1)
