import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from .index import VERSION, Chunk, build
from .search import Search


def run() -> dict:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index")
    index.add_argument("--root")
    index.add_argument("--revision", default="HEAD")
    search = commands.add_parser("search")
    search.add_argument("issue")
    search.add_argument("-k", type=int, default=5)
    commands.add_parser("evaluate")
    args = parser.parse_args()
    cache = Path(".patchpilot/index.json")
    if args.command == "index":
        start = time.perf_counter_ns()
        manifest = (
            dict(
                repository=args.root,
                base_revision=args.revision,
                index_version=VERSION,
                issue_ids=[],
            )
            if args.root
            else json.loads(Path("fixtures/manifest.json").read_text())
        )
        if not args.root and args.revision != "HEAD":
            raise ValueError("specify --root with --revision")
        sha, chunks, failures = build(manifest["repository"], manifest["base_revision"])
        manifest["base_revision"] = sha
        info = dict(
            manifest=manifest,
            parse_failures=failures,
            chunk_count=len(chunks),
            parser=sys.version.split()[0],
        )
        cache.parent.mkdir(exist_ok=True)
        with NamedTemporaryFile("w", dir=cache.parent, delete=False) as out:
            json.dump(dict(**info, chunks=[asdict(c) for c in chunks]), out)
        Path(out.name).replace(cache)
        return dict(**info, index_ns=time.perf_counter_ns() - start)
    if not cache.exists():
        raise ValueError("run index first")
    info = json.loads(cache.read_text())
    if info["manifest"]["index_version"] != VERSION:
        raise ValueError("rebuild index")
    engine = Search([Chunk(**c) for c in info.pop("chunks")])
    if args.command == "search":
        return dict(**info, files=engine.rank(args.issue, args.k))
    from evaluator.score import evaluate

    return dict(**info, **evaluate(engine, info["manifest"]))


if __name__ == "__main__":
    try:
        print(json.dumps(run(), indent=2))
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.CalledProcessError,
    ) as exc:
        print(
            json.dumps(
                {
                    "error": "Git snapshot unavailable"
                    if isinstance(exc, subprocess.CalledProcessError)
                    else str(exc)
                }
            ),
            file=sys.stderr,
        )
        sys.exit(1)
