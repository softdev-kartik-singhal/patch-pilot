"""HTTP input limits and safe error responses for the local workspace."""

import json
import sqlite3
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Scope, Receive, Send

MAX_BYTES = 65536


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate parameter")
    return obj


class BodyLimit:
    """Bound small JSON requests before decoding, including chunked uploads."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(data) + len(chunk) > MAX_BYTES:
                await JSONResponse({"detail": "Request exceeds 64 KiB"}, 413)(
                    scope, receive, send
                )
                return
            data.extend(chunk)
            if not message.get("more_body", False):
                break

        # Standard JSON decoding otherwise silently uses the last repeated key.
        if data:
            try:
                json.loads(data, object_pairs_hook=unique_fields)
            except (ValueError, RecursionError):
                await JSONResponse(
                    {"detail": "Provide valid JSON with unique fields."}, 422
                )(scope, receive, send)
                return
        consumed = False

        async def bounded():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        await self.app(scope, bounded, send)


def configure(app: FastAPI) -> None:
    app.add_middleware(BodyLimit)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        # FastAPI's default errors can include the entire input, even invalid Unicode.
        messages = {
            "snapshot": "Provide a snapshot ID from the samples list.",
            "issue": "Provide a report of 1–4096 characters.",
            "method": "Choose fusion or bm25.",
            "k": "Use an integer from 1 to 5.",
            "queryId": "Use the query ID returned by the search.",
            "path": "Provide a valid file path.",
            "opinion": "Choose useful, irrelevant or unsure.",
        }
        first = exc.errors()[0]
        loc = first.get("loc", ())
        key = loc[-1] if loc else None
        if first.get("type") == "extra_forbidden":
            detail = "Unexpected parameter."
        elif key in messages:
            detail = f"{key}: {messages[key]}"
        else:
            detail = "Provide a valid JSON object."
        return JSONResponse({"detail": detail}, 422)

    @app.exception_handler(sqlite3.Error)
    async def storage_error(request: Request, exc: sqlite3.Error):
        return JSONResponse(
            {"detail": "Review storage unavailable. Retry shortly."}, 503
        )
