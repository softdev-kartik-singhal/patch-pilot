"""Run the isolated, reproducible local release comparison."""

import argparse
import json
import math
import platform
import re
import resource
import subprocess
import sys
import time
from pathlib import Path
from statistics import mean
from evaluator.history import labels
from evaluator.score import metrics
from patchpilot.encoder import Encoder, Dense
from patchpilot.hybrid import Cosine, combine
from patchpilot.search import Search
from .fetch import ROOT
from .history import snapshot
from .train import fit, verified

clock = time.perf_counter_ns
PATH = re.compile(r"(?i)(?:[\w.:-]*[/\\])*[\w.-]+\.py\b")


def without_paths(text: str) -> str:
    return PATH.sub(" ", text)


def measure(run):
    t = clock()
    result = run()
    return result, clock() - t


def compare(row, encoder, model):
    (chunks, sources, errors), parse_ns = measure(lambda: snapshot(ROOT, row))
    gold = set(labels(row["patch"], {c.path for c in chunks})["relevant"])
    if not gold:
        raise ValueError("no retrievable labels")
    bm, bm_ns = measure(lambda: Search(chunks))
    vec, vec_ns = measure(
        lambda: Cosine(chunks) if encoder is None else Dense(chunks, sources, encoder)
    )
    text = row["problem_statement"]
    runs = []
    for variant, q in (("original", text), ("no_paths", without_paths(text))):
        a, ta = measure(lambda: bm.candidates(q))
        b, tb = measure(lambda: vec.candidates(q))
        c, tc = measure(lambda: combine(a, b))
        d, td = measure(lambda: model.rank(q, c))
        run = dict(
            variant=variant,
            candidates=len(c),
            candidate_recall=len(gold & {r["path"] for r in c}) / len(gold),
            methods={},
        )
        for name, results, ns in (
            ("bm25", a, ta),
            ("vector", b, tb),
            ("fusion", c, ta + tb + tc),
            ("logistic", d, ta + tb + tc + td),
        ):
            paths = [r["path"] for r in results[:5]]
            run["methods"][name] = dict(
                paths=paths, elapsed_ns=ns, **metrics(paths, gold)
            )
        runs.append(run)
    return dict(
        repo=row["repo"],
        issue=row["instance_id"],
        revision=row["base_commit"],
        split=row["split"],
        parse_ns=parse_ns,
        bm25_index_ns=bm_ns,
        vector_index_ns=vec_ns,
        parse_failures=errors,
        files=len(sources),
        chunks=len(chunks),
        paths_removed=len(PATH.findall(text)),
        runs=runs,
    )


def summarize(rows):
    out = {}
    for repo in ["all", *sorted({r["repo"] for r in rows})]:
        out[repo] = {}
        for variant in ("original", "no_paths"):
            runs = [
                x
                for r in rows
                if repo in ("all", r["repo"])
                for x in r["runs"]
                if x["variant"] == variant
            ]
            if not runs:
                continue
            info = dict(
                n=len(runs), candidate_recall=mean(r["candidate_recall"] for r in runs)
            )
            for name in runs[0]["methods"]:
                values = [r["methods"][name] for r in runs]
                times = sorted(r["elapsed_ns"] for r in values)
                info[name] = {
                    k: mean(r[k] for r in values) for k in ["hit@5", "recall@5", "rr@5"]
                }
                for pct in (50, 95):
                    info[name][f"p{pct}_ns"] = times[
                        math.ceil(pct * len(times) / 100) - 1
                    ]
            out[repo][variant] = info
    return out


def verify_replay(actual: dict, expected: dict) -> None:
    """Compare deterministic fields only. Resource timings vary per run."""
    if actual["failures"]:
        raise ValueError("benchmark cases failed")
    for key in ("encoder", "encoder_fallback", "sklearn"):
        if actual[key] != expected[key]:
            raise ValueError(f"unexpected {key}")

    def stable(value):
        if isinstance(value, dict):
            return {k: stable(v) for k, v in value.items() if not k.endswith("_ns")}
        if isinstance(value, list):
            return [stable(v) for v in value]
        return value

    if len(actual["rows"]) != len(expected["rows"]):
        raise ValueError("case count changed")
    for row, reference in zip(actual["rows"], expected["rows"]):
        if stable(row) != stable(reference):
            raise ValueError(f"benchmark mismatch for {reference['issue']}")
    for split in ("validation", "test"):
        if stable(actual[split]) != stable(expected[split]):
            raise ValueError(f"unexpected {split} metrics")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", type=Path)
    parser.add_argument("--sklearn", action="store_true")
    parser.add_argument(
        "--verify", type=Path, help="Compare rankings and scores against a saved report"
    )
    args = parser.parse_args()
    reference = None
    if args.verify:
        reference = json.loads(args.verify.read_bytes())
        if not isinstance(reference, dict) or not isinstance(
            reference.get("rows"), list
        ):
            raise ValueError("invalid verification report")
    start = clock()
    encoder = None
    fallback = None
    if args.encoder:
        try:
            encoder = Encoder(args.encoder)
        except (OSError, ImportError, RuntimeError, ValueError) as exc:
            fallback = type(exc).__name__
    load_ns = clock() - start
    _, cold_ns = measure(
        lambda: subprocess.check_output(
            [sys.executable, "-c", "import study.benchmark"]
        )
    )
    (model, training), train_ns = measure(lambda: fit(encoder, args.sklearn))
    rows = []
    failures = []
    for row in [r for r in verified(True) if r["split"] == "validation"] + verified(
        False
    ):
        try:
            rows.append(compare(row, encoder, model))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            failures.append([row["instance_id"], type(exc).__name__])
    test = [r for r in rows if r["split"] == "test"]
    valid = [r for r in rows if r["split"] == "validation"]
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    output = dict(
        source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        machine=platform.uname()._asdict(),
        python=platform.python_version(),
        encoder=encoder.name if encoder else Cosine.name,
        encoder_fallback=fallback,
        sklearn=args.sklearn,
        encoder_load_ns=load_ns,
        cold_import_ns=cold_ns,
        training=training,
        training_ns=train_ns,
        peak_rss_bytes=rss if sys.platform == "darwin" else rss * 1024,
        elapsed_ns=clock() - start,
        failures=failures,
        validation=summarize(valid),
        test=summarize(test),
        rows=rows,
    )
    del output["machine"]["node"]
    if reference is not None:
        verify_replay(output, reference)
        print(f"Verified {len(rows)} cases against {args.verify}", file=sys.stderr)
    print(json.dumps(output, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        ImportError,
        subprocess.CalledProcessError,
    ) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(1)
