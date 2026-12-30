from patchpilot.rerank import Logistic, features
import pytest


def test_train_only():
    a = dict(path="a.py", symbol="format_date", bm25=4, vector=0.2)
    b = dict(path="b.py", symbol="helper", bm25=1, vector=0.2)
    q = "format_date"
    model = Logistic([(features(q, a), 1), (features(q, b), 0)])
    assert model.rank(q, [b, a])[0]["path"] == "a.py"
    assert model.centers == [0, 0.5, 2.5, 0.2]
    with pytest.raises(ValueError):
        Logistic([(features(q, a), 1)])
