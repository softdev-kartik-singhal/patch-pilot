import json
from evaluator.history import labels
from study.history import inventory, split
import pytest


def test_groups(tmp_path):
    rows = [
        dict(
            instance_id=str(i),
            repo="org/code",
            created_at=f"2020-01-0{i}T00:00:00Z",
            base_commit="a" * 40,
            problem_statement=str(i),
        )
        for i in (3, 2, 1)
    ]
    rows.append({**rows[0], "instance_id": "dup", "problem_statement": " 3 "})
    cases, dup = split(rows)
    assert dup == ["dup"]
    assert [r["split"] for r in cases] == ["train", "validation", "test"]
    path = tmp_path / "data"
    path.write_text(json.dumps(rows))
    assert inventory(path, tmp_path)["cases"][0]["status"].startswith("unresolved")
    with pytest.raises(ValueError):
        split([{**rows[0], "repo": "org/.."}])


def test_patch():
    assert labels(
        "diff --git a/a.py b/b.py\ndiff --git a/new b/new\nnew file mode 100644\ndiff --git a/tests/a.py b/tests/a.py",
        {"a.py"},
    ) == dict(
        relevant=["a.py"], added=["new"], renamed=[["a.py", "b.py"]], unavailable=[]
    )
