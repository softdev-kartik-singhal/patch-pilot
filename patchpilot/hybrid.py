"""Exact cosine retrieval and one-based reciprocal rank fusion."""

from collections import Counter
from math import log, sqrt
from .index import Chunk, tokenize
from .search import STOP


def vector(terms: list[str]) -> dict[str, float]:
    weights = {t: 1 + log(n) for t, n in Counter(terms).items() if t not in STOP}
    norm = sqrt(sum(v * v for v in weights.values()))
    return {t: v / norm for t, v in weights.items()}


def grouped(chunks: list[Chunk], scores: list[float], method: str) -> list[dict]:
    best: dict[str, dict] = {}
    for i in sorted(
        range(len(chunks)),
        key=lambda i: (-scores[i], chunks[i].path, chunks[i].start, i),
    ):
        c = chunks[i]
        if c.path not in best and scores[i] > 0:
            best[c.path] = dict(
                path=c.path,
                rank=len(best) + 1,
                symbol=c.symbol,
                lines=[c.start, c.end],
                score=round(scores[i], 7),
                evidence=[method],
            )
            if len(best) == 50:
                break
    return list(best.values())


class Cosine:
    name = "log-tf-v1"

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.rows = [vector(c.terms) for c in chunks]

    def candidates(self, query: str) -> list[dict]:
        q = vector(tokenize(query))
        return grouped(
            self.chunks,
            [sum(row.get(t, 0) * w for t, w in q.items()) for row in self.rows],
            self.name,
        )


def combine(lexical: list[dict], semantic: list[dict]) -> list[dict]:
    pool: dict[str, dict] = {}
    for name, results in (("bm25", lexical), ("vector", semantic)):
        for rank, result in enumerate(results[:50], 1):
            item = pool.setdefault(
                result["path"],
                {**result, "score": 0.0, "bm25": 0.0, "vector": 0.0, "ranks": {}},
            )
            item[name] = result["score"]
            item["ranks"][name] = rank
            item["score"] += 1 / (60 + rank)
    return [
        {**item, "rank": i}
        for i, item in enumerate(
            sorted(pool.values(), key=lambda r: (-r["score"], r["path"])), 1
        )
    ]
