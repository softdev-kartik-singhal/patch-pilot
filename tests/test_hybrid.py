from patchpilot.hybrid import combine, Cosine
from patchpilot.index import parse
from patchpilot.search import Search
from patchpilot.encoder import Encoder
import pytest


def test_rank_union(tmp_path):
    a, b = ({"path": p, "score": 2} for p in ["a", "b"])
    merged = combine([a, b], [b])
    assert merged[0]["path"] == "b"
    assert merged[0]["score"] == 1 / 61 + 1 / 62
    assert merged[1]["score"] == 1 / 61
    chunks, _ = parse("x.py", "class Day:\n    def method(self):pass")
    assert len(Cosine(chunks).candidates("day")) == 1
    assert not Cosine(chunks).candidates("zzzz")
    with pytest.raises(FileNotFoundError):
        Encoder(tmp_path / "absent")
    assert Search(chunks).rank("day")[0]["path"] == "x.py"


def test_reject_unverified_checkpoint(tmp_path):
    (tmp_path / "pytorch_model.bin").write_text("untrusted")
    with pytest.raises(ValueError, match="checkpoint"):
        Encoder(tmp_path)
