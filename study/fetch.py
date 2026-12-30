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


def fetch():
    ROOT.mkdir(parents=True, exist_ok=True)
    records = {}
    for offset in (1100, 1200):
        page = Path(f".patchpilot/p{offset}")
        if not page.exists():
            url = f"https://datasets-server.huggingface.co/rows?dataset=SWE-bench%2FSWE-bench&config=default&split=test&offset={offset}&length=100"
            page.write_bytes(
                subprocess.check_output(["curl", "-fsSL", "--max-time", "60", url])
            )
        for obj in json.loads(page.read_bytes())["rows"]:
            row = obj["row"]
            records[row["instance_id"]] = row
    frozen = []
    for repo, ids in REPOS.items():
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
        lock = Path("study/cases.json")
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
    (ROOT / "export.json").write_text(
        json.dumps([records[item["instance_id"]] for item in frozen])
    )


if __name__ == "__main__":
    fetch()
