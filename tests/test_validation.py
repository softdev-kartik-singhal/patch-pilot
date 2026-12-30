import json
import sqlite3
import pytest
from fastapi.testclient import TestClient
from patchpilot import api
from study.history import split

SAMPLE = {"snapshot": "trailbook"}
REPORT = {**SAMPLE, "issue": "date"}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    with TestClient(api.create(tmp_path_factory.mktemp("checks") / "db")) as c:
        assert c.post("/snapshots", json=SAMPLE).status_code == 202
        yield c


@pytest.mark.parametrize("bad", [True, False, 1.0, 2.5, "3", None, 0, -1, 6, [], {}])
def test_limit_type_and_range(client, bad):
    response = client.post("/rank", json={**REPORT, "k": bad})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("k:")


@pytest.mark.parametrize(
    "field,bad",
    [
        ("issue", None),
        ("issue", ""),
        ("issue", " \t\n"),
        ("issue", "x" * 4097),
        ("issue", "a\x00b"),
        ("issue", 123),
        ("snapshot", " "),
        ("snapshot", None),
        ("method", "other"),
        ("method", False),
        ("limit", 2),
    ],
)
def test_invalid_rank(client, field, bad):
    assert client.post("/rank", json={**REPORT, field: bad}).status_code == 422


@pytest.mark.parametrize("method", ["bm25", "fusion"])
@pytest.mark.parametrize("k", [1, 5])
def test_valid_bounds(client, method, k):
    result = client.post(
        "/rank", json={**REPORT, "issue": "date" + " " * 4092, "method": method, "k": k}
    )
    assert result.status_code == 200
    assert 1 <= len(result.json()["files"]) <= k
    assert len(result.json()["baseline"]) <= k


@pytest.mark.parametrize(
    "raw",
    [
        '{"issue":"private note","k":NaN}',
        r'{"issue":"\ud800"}',
        "{broken",
        "null",
        "[]",
    ],
)
def test_invalid_json(client, raw):
    r = client.post("/rank", content=raw, headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    assert "private note" not in r.text


def test_payload_limit(client):
    r = client.post(
        "/rank", content=b"x" * 65537, headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


@pytest.mark.parametrize(
    "suffix", ["", "?path=", "?path=dates.py&path=dates.py", "?path=dates.py&other=1"]
)
def test_source_parameters(client, suffix):
    assert client.get("/source/trailbook" + suffix).status_code == 422


def test_routes(client):
    assert client.get("/snapshots/absent").status_code == 404
    assert client.post("/snapshots", json={**SAMPLE, "typo": 1}).status_code == 422
    assert client.post("/snapshots", json={}).status_code == 422
    assert (
        client.post("/rank", json={**REPORT, "snapshot": "absent"}).status_code == 404
    )
    assert (
        client.post(
            "/reveal/trailbook/T1", json={**REPORT, "snapshot": "different"}
        ).status_code
        == 404
    )
    assert (
        client.post("/reveal/trailbook/T1", json={**REPORT, "issue": " "}).status_code
        == 422
    )
    assert client.get("/source/trailbook?path=dates.py").status_code == 200


@pytest.mark.parametrize(
    "bad",
    [
        {"queryId": "invalid"},
        {"opinion": "yes"},
        {"path": ""},
        {"path": None},
        {"extra": True},
    ],
)
def test_invalid_review(client, bad):
    body = dict(queryId="0" * 32, path="dates.py", opinion="useful")
    assert client.post("/feedback", json=body | bad).status_code == 422


def test_storage_error(client, monkeypatch):
    def fail(*args):
        raise sqlite3.OperationalError("internal path")

    monkeypatch.setattr(sqlite3, "connect", fail)
    r = client.post("/rank", json=REPORT)
    assert r.status_code == 503 and "internal path" not in r.text


def test_unavailable_fix(client, monkeypatch):
    query = {**SAMPLE, "issue": client.get("/samples").json()[0]["issues"]["T1"]}

    def broken(*args):
        raise FileNotFoundError

    monkeypatch.setattr(api.Path, "read_text", broken)
    assert client.post("/reveal/trailbook/T1", json=query).status_code == 503


@pytest.mark.parametrize("rows", [None, {}, [], [None], [{"repo": 123}]])
def test_invalid_export(rows):
    with pytest.raises(ValueError):
        split(rows)


def test_missing_history(tmp_path, monkeypatch):
    (tmp_path / "export.json").write_text("broken")
    monkeypatch.setattr(api, "ROOT", tmp_path)

    def invalid(_):
        raise json.JSONDecodeError("invalid", "", 0)

    monkeypatch.setattr(api, "verified", invalid)
    assert list(api.catalog()) == ["trailbook"]


def test_duplicate_json_key(client):
    response = client.post(
        "/rank",
        content='{"snapshot":"trailbook","issue":"day","k":1,"k":5}',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_chunked_limit(client):
    payload = json.dumps(REPORT).encode()

    def send(n):
        return client.post(
            "/rank",
            content=iter([payload, b" " * (n - len(payload))]),
            headers={"Content-Type": "application/json"},
        )

    assert send(65536).status_code == 200
    assert send(65537).status_code == 413


def test_study_cli_errors(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "invalid.json"
    path.write_text("[]")
    for args in [
        ("study.history", str(path), str(tmp_path)),
        ("study.benchmark", "--verify", str(path)),
    ]:
        result = subprocess.run(
            [sys.executable, "-m", *args], capture_output=True, text=True
        )
        assert result.returncode == 1 and json.loads(result.stderr)["error"]
