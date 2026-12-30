import json
import subprocess
import sys
import shutil
import os
from pathlib import Path
import pytest
from patchpilot.index import build, parse, tokenize
from patchpilot.search import Search
from evaluator.score import metrics

ROOT = Path(__file__).resolve().parents[1]


def test_metrics():
    assert metrics(list("abcdefgh"), {"b", "h"}) == {
        "hit@5": 1,
        "recall@5": 0.5,
        "rr@5": 0.5,
    }
    assert metrics([], {"x"})["rr@5"] == 0


def test_search():
    assert {"dateformatter", "date", "formatter", "trip_summary", "summary"} <= set(
        tokenize("DateFormatter trip_summary")
    )
    chunks, failed = parse(
        "x.py",
        "import calendar\nclass CalendarView:\n    def show(self):\n        return calendar\n",
    )
    assert not failed
    engine = Search(chunks)
    assert len(engine.rank("calendar")) == 1
    assert engine.rank("unfindablexyz") == []
    with pytest.raises(ValueError):
        engine.rank("  ")
    with pytest.raises(ValueError):
        engine.rank("date", 6)


def test_revisions(tmp_path):
    def git(*args):
        return (
            subprocess.check_output(["git", "-C", str(tmp_path), *args])
            .decode()
            .strip()
        )

    git("init")
    source = tmp_path / "src"
    source.mkdir()
    (tmp_path / "outside.py").write_text("outside = True")
    (source / "link.py").symlink_to("../outside.py")
    for name in ["secrets.py", "generated.py", "vendor/pkg.py"]:
        p = source / name
        p.parent.mkdir(exist_ok=True)
        p.write_text("omitted=True")
    (source / "bad.py").write_text("def broken(:")
    for term in ["previous", "current"]:
        (source / "x.py").write_text(f"raise Exception('{term}')")
        git("add", "-f", ".")
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            term,
        )
    for rev, term, missing in [
        ("HEAD", "current", "previous"),
        ("HEAD~1", "previous", "current"),
    ]:
        _, chunks, errors = build(str(source), rev)
        assert errors == ["bad.py"]
        assert {c.path for c in chunks} == {"x.py", "bad.py"}
        engine = Search(chunks)
        assert engine.rank("broken")[0]["symbol"] == "<fallback>"
        assert engine.rank(term) and not engine.rank(missing)


def test_cli(tmp_path):
    for name in ["fixtures", "evaluator"]:
        shutil.copytree(ROOT / name, tmp_path / name)

    def cli(*args, status=0):
        p = subprocess.run(
            [sys.executable, "-m", "patchpilot", *args],
            cwd=tmp_path,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
            capture_output=True,
            text=True,
        )
        assert p.returncode == status, p.stderr
        return json.loads(p.stderr if status else p.stdout)

    (tmp_path / "fixtures/manifest.json").write_text(
        json.dumps(
            {
                **json.loads((ROOT / "fixtures/manifest.json").read_text()),
                "repository": str(ROOT / "fixtures/trailbook"),
            }
        )
    )
    cli("index")
    cache = tmp_path / ".patchpilot/index.json"
    first = cache.read_bytes()
    cli("index")
    assert first == cache.read_bytes()
    assert "error" in cli("search", "", status=1)
    assert cli("search", "qzxunknown")["files"] == []
    report = cli("evaluate")
    assert report["averages"] == {"hit@5": 1, "recall@5": 1, "rr@5": 1}
    issues = json.loads((ROOT / "fixtures/issues.json").read_text())
    for row in report["rows"]:
        files = row["files"]
        assert files == cli("search", issues[row["issue_id"]])["files"]
        assert len({f["path"] for f in files}) == len(files)
        for f in files:
            lines = (ROOT / "fixtures/trailbook" / f["path"]).read_text().splitlines()
            a, b = f["lines"]
            assert 1 <= a <= b <= len(lines)
            if not f["symbol"].startswith("<"):
                assert f["symbol"].split(".")[-1] in lines[a - 1]
    (tmp_path / "evaluator/labels.json").write_text(
        json.dumps(dict.fromkeys(issues, ["gear.py"]))
    )
    changed = cli("evaluate")
    assert changed["averages"]["hit@5"] == 0
    assert [r["files"] for r in report["rows"]] == [r["files"] for r in changed["rows"]]

    for args in (
        ("index", "--root", ""),
        ("index", "--revision", "HEAD"),
        ("index", "--root", ".", "--revision", " "),
        ("index", "--root", str(ROOT), "--revision", "no-such-branch"),
    ):
        assert "error" in cli(*args, status=1)
        assert first == cache.read_bytes()
    for args in (("search",), ("search", "date", "-k", "two"), ("index", "--unknown")):
        assert "error" in cli(*args, status=2)
    for broken in [
        b"{",
        b"null",
        first.replace(b'"start": 1', b'"start": 0'),
        first.replace(b'"chunk_count": 12', b'"chunk_count": 13'),
    ]:
        cache.write_bytes(broken)
        assert "run index" in cli("search", "date", status=1)["error"]
