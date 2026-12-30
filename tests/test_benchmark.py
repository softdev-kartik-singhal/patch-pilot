from study.benchmark import without_paths


def test_path_ablation():
    assert without_paths("read src/flask/app.py and foo.py:4").split() == [
        "read",
        "and",
        ":4",
    ]
    assert without_paths("DateFormatter") == "DateFormatter"


def test_release_data():
    import json
    from pathlib import Path
    from evaluator.score import metrics
    from study.benchmark import summarize

    expected = {
        r["instance_id"]: r
        for r in json.loads(Path("evaluator/inventory.json").read_text())["cases"]
    }
    splits = []
    for file in ("release", "codebert"):
        data = json.loads(Path(f"docs/{file}.json").read_text())
        assert not data["failures"]
        assert data["encoder"].startswith(
            "log-tf" if file == "release" else "codebert-"
        )
        rows = [r for r in data["rows"] if r["split"] == "test"]
        assert summarize(rows) == data["test"]
        ids = {r["issue"] for r in rows}
        assert ids == expected.keys()
        assert ids.isdisjoint(data["training"]["candidates"])
        splits.append([(r["issue"], r["revision"]) for r in rows])
        for row in rows:
            case = expected[row["issue"]]
            assert row["revision"] == case["base_commit"]
            assert len(row["runs"]) == 2
            for trial in row["runs"]:
                for method in trial["methods"].values():
                    paths = method["paths"]
                    assert len(set(paths)) == len(paths) <= 5
                    for name, value in metrics(paths, set(case["relevant"])).items():
                        assert method[name] == value
    assert splits[0] == splits[1]


def test_replay_rejects_rank_changes_and_fallback():
    from study.benchmark import verify_replay
    from pathlib import Path
    from copy import deepcopy
    import json
    import pytest

    expected = json.loads(Path("docs/codebert.json").read_text())
    actual = deepcopy(expected)
    first = actual["rows"][0]["runs"][0]["methods"]["vector"]
    first["elapsed_ns"] += 100
    verify_replay(actual, expected)
    first["paths"].reverse()
    with pytest.raises(ValueError, match="benchmark mismatch"):
        verify_replay(actual, expected)
    with pytest.raises(ValueError, match="fallback"):
        verify_replay(expected | {"encoder_fallback": "FileNotFoundError"}, expected)


def test_evaluation_csv():
    import csv
    from io import StringIO
    from pathlib import Path
    from study.matrix import export

    output = StringIO()
    export(output)
    assert output.getvalue() == Path("docs/evaluation.csv").read_text()
    rows = list(csv.DictReader(StringIO(output.getvalue())))
    keys = {(r["issue"], r["run"], r["variant"], r["method"]) for r in rows}
    assert len(rows) == len(keys) == 13 * 2 * 2 * 4
    for row in rows:
        rank = row["first_hit_rank_at_5"]
        assert float(row["rr_at_5"]) == (1 / int(rank) if rank else 0)
