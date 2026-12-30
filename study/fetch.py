"""Fetch a fixed selection of public maintenance cases without checkout."""

import json
import subprocess
from pathlib import Path
from hashlib import sha256

ROOT = Path(".patchpilot/history")
REPOS = {
    "psf/requests": [2413, 2674, 2678, 2873, 2931, 3362, 3738, 5087],
    "pallets/flask": [4074, 4160, 4642, 4935, 4992, 5014],
}


def fetch(dev=False):
    repos = (
        {"marshmallow-code/marshmallow": [1164, 1229, 1252, 1343, 1359, 1810, 2123]}
        if dev
        else REPOS
    )
    split = "dev" if dev else "test"
    ROOT.mkdir(parents=True, exist_ok=True)
    records = {}
    for offset in (0,) if dev else (1100, 1200):
        page = Path(".patchpilot/dev0") if dev else Path(f".patchpilot/p{offset}")
        if not page.exists():
            url = f"https://datasets-server.huggingface.co/rows?dataset=SWE-bench%2FSWE-bench&config=default&split={split}&offset={offset}&length=100"
            page.write_bytes(
                subprocess.check_output(["curl", "-fsSL", "--max-time", "60", url])
            )
        for obj in json.loads(page.read_bytes())["rows"]:
            row = obj["row"]
            records[row["instance_id"]] = row
    frozen = []
    for repo, ids in repos.items():
        folder = ROOT / repo
        rows = [records[repo.replace("/", "__") + "-" + str(i)] for i in ids]
        for row in rows:
            frozen.append(
                {
                    key: row[key]
                    for key in ("instance_id", "repo", "base_commit", "created_at")
                }
                | {
                    key + "_sha256": sha256(row[key].encode()).hexdigest()
                    for key in ("problem_statement", "patch")
                }
            )
        lock = Path("study/train.json") if dev else Path("study/cases.json")
        if lock.exists() and json.loads(lock.read_bytes())[: len(frozen)] != frozen:
            raise ValueError("dataset changed")
        if not folder.exists():
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(folder),
                "fetch",
                "--no-tags",
                "--depth=1",
                f"https://github.com/{repo}.git",
                *[row["base_commit"] for row in rows],
            ],
            check=True,
        )
    if not lock.exists():
        lock.write_text(json.dumps(frozen, indent=2) + "\n")
    (ROOT / ("train.json" if dev else "export.json")).write_text(
        json.dumps([records[item["instance_id"]] for item in frozen])
    )


if __name__ == "__main__":
    fetch(True)
    fetch()
