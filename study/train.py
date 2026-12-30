"""Fit on the chronological training subset only."""

import json
from hashlib import sha256
from pathlib import Path
from patchpilot.encoder import Dense
from patchpilot.search import Search
from patchpilot.hybrid import Cosine, combine
from patchpilot.rerank import features, Logistic
from evaluator.history import labels
from .history import snapshot, split
from .fetch import ROOT


def verified(dev: bool) -> list[dict]:
    lock = Path("study/train.json" if dev else "study/cases.json")
    rows = json.loads((ROOT / ("train.json" if dev else "export.json")).read_bytes())
    expected = json.loads(lock.read_bytes())
    if len(rows) != len(expected):
        raise ValueError("unexpected case count")
    for row, meta in zip(rows, expected):
        for key, value in meta.items():
            actual = (
                sha256(row[key[:-7]].encode()).hexdigest()
                if key.endswith("_sha256")
                else row[key]
            )
            if actual != value:
                raise ValueError("case differs from manifest")
    return split(rows, heldout=not dev)[0]


def fit(encoder=None, sklearn=False):
    examples = []
    counts = {}
    for row in verified(True):
        if row["split"] != "train":
            continue
        chunks, sources, _ = snapshot(ROOT, row)
        positives = set(labels(row["patch"], {c.path for c in chunks})["relevant"])
        q = row["problem_statement"]
        vector = Cosine(chunks) if encoder is None else Dense(chunks, sources, encoder)
        items = combine(Search(chunks).candidates(q), vector.candidates(q))
        counts[row["instance_id"]] = len(items)
        examples.extend((features(q, r), int(r["path"] in positives)) for r in items)
    model = Logistic(examples, sklearn)
    return model, dict(
        candidates=counts,
        positive=sum(y for _, y in examples),
        weights=model.weights,
        centers=model.centers,
        scales=model.scales,
    )


if __name__ == "__main__":
    print(json.dumps(fit()[1], indent=2))
