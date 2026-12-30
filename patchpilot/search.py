from collections import Counter, defaultdict
from math import log
from .index import Chunk, tokenize

STOP = set("a an the in on to of is for and or by with from as at it be up".split())


class Search:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, c in enumerate(chunks):
            for term, count in Counter(c.terms).items():
                self.postings[term].append((i, count))
        self.avg = sum(len(c.terms) for c in chunks) / max(1, len(chunks))

    def rank(self, query: str, k: int = 5) -> list[dict]:
        if (
            not isinstance(query, str)
            or not query.strip()
            or "\x00" in query
            or len(query) > 4096
            or type(k) is not int
            or not 1 <= k <= 5
        ):
            raise ValueError("expected 1–4096 characters and k in 1–5")
        return self.candidates(query)[:k]

    def candidates(self, query: str) -> list[dict]:
        scores: dict[int, float] = defaultdict(float)
        evidence: dict[int, list[str]] = defaultdict(list)
        for term in sorted(set(tokenize(query)) - STOP):
            hits = self.postings.get(term, [])
            idf = log(1 + (len(self.chunks) - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, tf in hits:
                norm = 0.25 + 0.75 * len(self.chunks[i].terms) / self.avg
                scores[i] += idf * tf * 2.2 / (tf + 1.2 * norm)
                evidence[i].append(term)
        files: dict[str, dict] = {}
        for i in sorted(
            scores,
            key=lambda i: (-scores[i], self.chunks[i].path, self.chunks[i].start, i),
        ):
            c = self.chunks[i]
            if c.path not in files:
                files[c.path] = dict(
                    rank=len(files) + 1,
                    path=c.path,
                    lines=[c.start, c.end],
                    symbol=c.symbol,
                    evidence=evidence[i],
                    score=round(scores[i], 6),
                )
        return list(files.values())[:50]
