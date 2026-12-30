from study.benchmark import without_paths


def test_path_ablation():
    assert without_paths("read src/flask/app.py and foo.py:4").split() == [
        "read",
        "and",
        ":4",
    ]
    assert without_paths("DateFormatter") == "DateFormatter"
