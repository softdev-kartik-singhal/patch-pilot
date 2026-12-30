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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--encoder", type=Path)
    parser.add_argument("--sklearn", action="store_true")
    args = parser.parse_args()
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
    print(json.dumps(output, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
