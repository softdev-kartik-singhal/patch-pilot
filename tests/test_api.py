from fastapi.testclient import TestClient
from patchpilot.api import create
import sqlite3


def test_review(tmp_path):
    db = tmp_path / "db"
    app = create(db)
    client = TestClient(app)
    sample = client.get("/samples").json()[0]
    body = {"snapshot": "trailbook", "issue": sample["issues"]["T1"]}
    assert client.post("/rank", json=body).status_code == 409
    assert client.post("/snapshots", json={"snapshot": "../"}).status_code == 404
    assert (
        client.post("/snapshots", json={"snapshot": body["snapshot"]}).status_code
        == 202
    )
    assert client.get("/snapshots/trailbook").json()["status"] == "ready"
    for bad in ({"issue": " "}, {"k": 6}):
        assert client.post("/rank", json=body | bad).status_code == 422
    result = client.post("/rank", json=body).json()
    assert result["files"][0]["path"] == "dates.py"
    assert "paths" not in result
    assert client.get("/source/trailbook?path=../labels.json").status_code == 404
    assert client.post("/reveal/trailbook/T1", json=body).json()["paths"] == [
        "dates.py"
    ]
    feedback = dict(queryId=result["queryId"], path="dates.py", opinion="useful")
    assert TestClient(app).post("/feedback", json=feedback).status_code == 404
    assert (
        client.post("/feedback", json=feedback | {"path": "other.py"}).status_code
        == 404
    )
    for vote in ("useful", "unsure"):
        assert client.post("/feedback", json=feedback | {"opinion": vote}).is_success
    with sqlite3.connect(db) as conn:
        assert conn.execute("select opinion from feedback").fetchall() == [("unsure",)]
    assert body["issue"].encode() not in db.read_bytes()


def test_snapshot_retry_and_invalid_reveal(tmp_path, monkeypatch):
    from patchpilot import api

    app = create(tmp_path / "local")
    client = TestClient(app)
    body = {"snapshot": "trailbook", "issue": "custom report"}

    def failed_build(*args):
        raise ValueError("cannot build")

    with monkeypatch.context() as ctx:
        ctx.setattr(api, "load", failed_build)
        client.post("/snapshots", json={"snapshot": body["snapshot"]})
        assert client.get("/snapshots/trailbook").json()["status"] == "failed"
    client.post("/snapshots", json={"snapshot": body["snapshot"]})
    assert client.post("/reveal/trailbook/T1", json=body).status_code == 404
    assert client.post("/rank", json=body | {"method": "bm25"}).json()["files"] == []
