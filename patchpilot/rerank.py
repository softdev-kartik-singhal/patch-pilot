"""Train-only standardized logistic regression for the candidate union."""

from math import exp
from statistics import mean, pstdev
from importlib import import_module
from .index import tokenize


def features(query: str, item: dict) -> list[float]:
    terms = set(tokenize(query))
    path = set(tokenize(item["path"])) - {"py"}
    symbol = item["symbol"].split(".")[-1].lower()
    return [
        len(path & terms) / max(1, len(path)),
        float(symbol in terms),
        item["bm25"],
        item["vector"],
    ]


class Logistic:
    def __init__(self, examples: list[tuple[list[float], int]], sklearn: bool = False):
        if {y for _, y in examples} != {0, 1}:
            raise ValueError("need both classes")
        columns = list(zip(*(x for x, _ in examples)))
        self.centers = list(map(mean, columns))
        self.scales = [pstdev(col) or 1.0 for col in columns]
        data = [self.transform(x) for x, _ in examples]
        labels = [y for _, y in examples]
        if sklearn:
            model = import_module("sklearn.linear_model").LogisticRegression(
                fit_intercept=False, class_weight="balanced", max_iter=500
            )
            self.weights = model.fit(data, labels).coef_[0].tolist()
            return
        # Deterministic batch gradient descent with balanced classes and L2.
        self.weights = [0.0] * len(data[0])
        factors = {v: len(labels) / (2 * labels.count(v)) for v in (0, 1)}
        for _ in range(500):
            gradient = self.weights.copy()
            for row, y in zip(data, labels):
                error = (1 / (1 + exp(-self.dot(row))) - y) * factors[y]
                for j, value in enumerate(row):
                    gradient[j] += error * value
            self.weights = [
                w - 0.2 * g / len(data) for w, g in zip(self.weights, gradient)
            ]

    def transform(self, values: list[float]) -> list[float]:
        return [1.0] + [
            (x - m) / s for x, m, s in zip(values, self.centers, self.scales)
        ]

    def dot(self, row: list[float]) -> float:
        return sum(a * b for a, b in zip(self.weights, row))

    def rank(self, query: str, items: list[dict]) -> list[dict]:
        rows = [
            {**r, "score": self.dot(self.transform(features(query, r)))} for r in items
        ]
        return [
            {**r, "rank": i}
            for i, r in enumerate(
                sorted(rows, key=lambda r: (-r["score"], r["path"])), 1
            )
        ]
