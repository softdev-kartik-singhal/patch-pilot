import argparse
import json
import re
from typing import NoReturn
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from .index import VERSION, Chunk, build
from .search import Search


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.exit(2, json.dumps({"error": message}) + "\n")


def read_cache(cache: Path) -> tuple[dict, Search]:
    try:
        info = json.loads(cache.read_bytes())
        manifest = info["manifest"]
        if manifest["index_version"] != VERSION or not re.fullmatch(
            "(?:[0-9a-f]{40}|[0-9a-f]{64})", manifest["base_revision"]
        ):
            raise ValueError
        raw = info.pop("chunks")
        if not isinstance(raw, list) or info["chunk_count"] != len(raw):
            raise ValueError
        chunks = [Chunk(**record) for record in raw]
        for item in chunks:
            if (
                not all(
                    isinstance(v, str) and v
                    for v in (item.path, item.symbol, item.digest)
                )
                or not re.fullmatch("[0-9a-f]{64}", item.digest)
                or type(item.start) is not int
                or type(item.end) is not int
                or not 1 <= item.start <= item.end
                or not isinstance(item.terms, list)
                or not all(isinstance(t, str) for t in item.terms)
            ):
                raise ValueError
        return info, Search(chunks)
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ValueError("invalid or incompatible cache; run index again") from exc


def run() -> dict:
    parser = Parser()
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index")
    index.add_argument("--root")
    index.add_argument("--revision")
    search = commands.add_parser("search")
    search.add_argument("issue")
    search.add_argument("-k", type=int, default=5)
    commands.add_parser("evaluate")
    args = parser.parse_args()
    cache = Path(".patchpilot/index.json")
    if args.command == "index":
        if args.revision is not None and args.root is None:
            raise ValueError("specify --root with --revision")
        if args.root is not None and not args.root.strip():
            raise ValueError("provide a nonempty root")
        if args.revision is not None and not args.revision.strip():
            raise ValueError("provide a nonempty revision")
        start = time.perf_counter_ns()
        manifest = (
            dict(
                repository=args.root,
                base_revision=args.revision or "HEAD",
                index_version=VERSION,
                issue_ids=[],
            )
            if args.root
            else json.loads(Path("fixtures/manifest.json").read_text())
        )
        if (
            not isinstance(manifest, dict)
            or manifest.get("index_version") != VERSION
            or not all(
                isinstance(manifest.get(key), str) and manifest[key].strip()
                for key in ("repository", "base_revision")
            )
            or not isinstance(manifest.get("issue_ids"), list)
        ):
            raise ValueError("invalid or incompatible manifest")
        sha, chunks, failures = build(manifest["repository"], manifest["base_revision"])
        manifest["base_revision"] = sha
        info: dict = dict(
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
    info, engine = read_cache(cache)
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
