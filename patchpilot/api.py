"""Single-process, same-origin review workspace for approved samples."""

import json
import logging
import re
import sqlite3
import time
from pathlib import Path
from dataclasses import dataclass
from threading import Lock
from typing import Literal
from uuid import uuid4
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict, field_validator
from fastapi import Query as Parameter
from .validation import configure
from evaluator.history import labels
from study.fetch import ROOT
from study.train import verified
from study.history import snapshot
from .index import build, VERSION
from .search import Search
from .hybrid import Cosine, combine


class Input(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    @field_validator("*", mode="after")
    @classmethod
    def valid_text(cls, value):
        if isinstance(value, str) and (not value.strip() or "\x00" in value):
            raise ValueError("empty or invalid text")
        return value


class Build(Input):
    snapshot: str = Field(min_length=1, max_length=128)


class Query(Build):
    issue: str = Field(min_length=1, max_length=4096)
    k: int = Field(default=5, ge=1, le=5)
    method: Literal["fusion", "bm25"] = "fusion"


class Review(Input):
    queryId: str = Field(pattern=r"^[a-f0-9]{32}$")
    path: str = Field(min_length=1, max_length=4096)
    opinion: Literal["useful", "irrelevant", "unsure"]


@dataclass(frozen=True)
class Ready:
    search: Search
    cosine: Cosine
    sources: dict[str, str]
    manifest: dict


def catalog():
    manifest = json.loads(Path("fixtures/manifest.json").read_text())
    issues = json.loads(Path("fixtures/issues.json").read_text())
    samples = {
        "trailbook": dict(
            id="trailbook",
            repo="Trailbook",
            revision=manifest["base_revision"],
            issues=issues,
        )
    }
    if (ROOT / "export.json").is_file():
        try:
            rows = verified(False)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            logging.getLogger(__name__).warning(
                "Historical export unavailable. Verify history and restart."
            )
            return samples
        for row in rows:
            key = row["instance_id"]
            samples[key] = dict(
                id=key,
                repo=row["repo"],
                revision=row["base_commit"],
                issues={key: row["problem_statement"]},
            )
    return samples


def load(key: str, sample: dict) -> Ready:
    if key == "trailbook":
        sources: dict[str, str] = {}
        _, chunks, errors = build(
            "fixtures/trailbook", sample["revision"], sources=sources
        )
    else:
        row = dict(repo=sample["repo"], base_commit=sample["revision"])
        chunks, sources, errors = snapshot(ROOT, row)
    manifest = dict(
        snapshot=key,
        revision=sample["revision"],
        repo=sample["repo"],
        parseFailures=errors,
        chunks=len(chunks),
        version=VERSION,
        encoder=Cosine.name,
    )
    return Ready(Search(chunks), Cosine(chunks), sources, manifest)


def create(db: Path = Path(".patchpilot/reviews.sqlite")) -> FastAPI:
    app = FastAPI(title="PatchPilot")
    configure(app)
    samples = catalog()
    ready: dict[str, Ready] = {}
    states: dict[str, str] = {}
    lock = Lock()
    db.parent.mkdir(exist_ok=True, parents=True)
    with sqlite3.connect(db) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS queries(id TEXT PRIMARY KEY, owner TEXT, snapshot TEXT, revision TEXT, model TEXT, k INTEGER, paths TEXT, elapsed_ns INTEGER);
        CREATE TABLE IF NOT EXISTS feedback(query_id TEXT,path TEXT,opinion TEXT,PRIMARY KEY(query_id,path));
        """)

    def check(key: str):
        if key not in samples:
            raise HTTPException(404, "Unknown snapshot")

    def get(key: str) -> Ready:
        check(key)
        if key not in ready:
            raise HTTPException(409, "Build this snapshot first")
        return ready[key]

    def compile_sample(key: str):
        try:
            item = load(key, samples[key])
        except Exception:
            with lock:
                states[key] = "failed"
            return
        with lock:
            ready[key] = item
            states[key] = "ready"

    @app.get("/samples")
    def options():
        return list(samples.values())

    @app.post("/snapshots", status_code=202)
    def start(body: Build, background: BackgroundTasks):
        key = body.snapshot
        check(key)
        with lock:
            if states.get(key) not in ("building", "ready"):
                states[key] = "building"
                background.add_task(compile_sample, key)
        return dict(buildId=key)

    @app.get("/snapshots/{key}")
    def status(key: str):
        check(key)
        return dict(
            status=states.get(key, "idle"),
            manifest=ready[key].manifest if key in ready else None,
        )

    @app.post("/rank")
    def rank(body: Query, request: Request, response: Response):
        item = get(body.snapshot)
        start = time.perf_counter_ns()
        lexical = item.search.candidates(body.issue)
        fused = (
            combine(lexical, item.cosine.candidates(body.issue))
            if body.method == "fusion"
            else []
        )
        files = (fused if body.method == "fusion" else lexical)[: body.k]
        elapsed = time.perf_counter_ns() - start
        owner = request.cookies.get("reviewer", "")
        if not re.fullmatch("[0-9a-f]{32}", owner):
            owner = uuid4().hex
        response.set_cookie("reviewer", owner, httponly=True, samesite="strict")
        qid = uuid4().hex
        with sqlite3.connect(db) as conn:
            conn.execute(
                "INSERT INTO queries VALUES(?,?,?,?,?,?,?,?)",
                (
                    qid,
                    owner,
                    body.snapshot,
                    item.manifest["revision"],
                    body.method + "-v1",
                    body.k,
                    json.dumps([r["path"] for r in files]),
                    elapsed,
                ),
            )
        return dict(
            queryId=qid,
            snapshot=body.snapshot,
            model=body.method + "-v1",
            elapsedNs=elapsed,
            files=files,
            baseline=lexical[: body.k],
        )

    @app.get("/source/{key}")
    def source(
        key: str, request: Request, path: str = Parameter(min_length=1, max_length=4096)
    ):
        if (
            list(request.query_params.multi_items()) != [("path", path)]
            or not path.strip()
        ):
            raise HTTPException(422, "Specify one file path.")
        item = get(key)
        if path not in item.sources:
            raise HTTPException(404, "Unknown file")
        return dict(source=item.sources[path])

    @app.post("/reveal/{key}/{issue}")
    def reveal(key: str, issue: str, body: Query):
        item = get(key)
        if body.snapshot != key or samples[key]["issues"].get(issue) != body.issue:
            raise HTTPException(404, "Select an unchanged sample report")
        try:
            if key == "trailbook":
                paths = json.loads(Path("evaluator/labels.json").read_text())[issue]
                if (
                    not isinstance(paths, list)
                    or not paths
                    or not all(isinstance(p, str) and p in item.sources for p in paths)
                ):
                    raise ValueError("invalid paths")
                return dict(paths=paths)
            record = next(r for r in verified(False) if r["instance_id"] == issue)
            return dict(
                paths=labels(record["patch"], set(item.sources))["relevant"],
                patch=record["patch"],
            )
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            StopIteration,
            AttributeError,
        ) as exc:
            raise HTTPException(
                503, "Fix data unavailable. Check the local sample files."
            ) from exc

    @app.post("/feedback")
    def feedback(body: Review, request: Request):
        with sqlite3.connect(db) as conn:
            row = conn.execute(
                "SELECT paths FROM queries WHERE id=? AND owner=?",
                (body.queryId, request.cookies.get("reviewer")),
            ).fetchone()
            try:
                paths = json.loads(row[0]) if row else []
                if not isinstance(paths, list):
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise HTTPException(
                    503, "Stored results unavailable. Run the search again."
                ) from exc
            if body.path not in paths:
                raise HTTPException(404, "Result unavailable")
            conn.execute(
                "INSERT OR REPLACE INTO feedback VALUES(?,?,?)",
                (body.queryId, body.path, body.opinion),
            )
        return dict(saved=True)

    if Path("web/dist/index.html").is_file():
        app.mount("/", StaticFiles(directory="web/dist", html=True))
    return app
