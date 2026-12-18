"""Request context — the Python replacement for PHP's superglobals + echo + header().

PHP views/components call `echo`, `header()` and `http_response_code()` directly. The
Python port routes those calls through a per-thread request object so the ported code
stays structurally identical to the PHP original:

- PHP `echo $x;`            -> `out($x)`
- PHP `header('A: B');`     -> `response_header('A', 'B')`
- PHP `http_response_code(N);` -> `response_status(N)`
- PHP `http_response_code();`  -> `response_status()` (read current status)
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any


class Request:
    """State of a single in-flight HTTP request."""

    __slots__ = (
        "method",
        "raw_path",
        "query_string",
        "query",
        "cookies",
        "raw_body",
        "headers",
        "response_status_code",
        "response_headers",
        "body_parts",
        "early_cache_hit",
        "locals",
    )

    def __init__(
        self,
        method: str,
        raw_path: str,
        query_string: str,
        query: dict[str, str],
        cookies: dict[str, str],
        raw_body: bytes,
        headers: list[tuple[str, str]],
    ) -> None:
        self.method = method
        self.raw_path = raw_path  # exactly as requested (no trailing slash trimming)
        self.query_string = query_string
        self.query = query
        self.cookies = cookies
        self.raw_body = raw_body
        self.headers = headers
        self.response_status_code = 200
        self.response_headers: list[tuple[str, str]] = []
        self.body_parts: list[Any] = []
        self.locals: dict[str, Any] = {}

    # --- body helpers ------------------------------------------------------
    def body(self) -> str:
        return "".join(
            part if isinstance(part, str) else part.decode("utf-8", errors="surrogateescape")
            for part in self.body_parts
        )

    def body_bytes(self) -> bytes:
        return b"".join(
            part if isinstance(part, bytes) else str(part).encode("utf-8")
            for part in self.body_parts
        )


_ctx = threading.local()


def request() -> Request:
    return _ctx.request


def request_has() -> bool:
    return getattr(_ctx, "request", None) is not None


def begin_request(req: Request) -> None:
    _ctx.request = req


def end_request() -> None:
    _ctx.request = None


def out(value: Any) -> None:
    """PHP `echo`. Accepts str (appended verbatim) or bytes."""
    request().body_parts.append(value)


def response_header(name: str, value: str) -> None:
    """PHP `header('Name: value')`. Replaces a previous header of the same name."""
    headers = request().response_headers
    lowered = name.lower()
    for index, (existing_name, _) in enumerate(headers):
        if existing_name.lower() == lowered:
            del headers[index]
            break
    headers.append((name, value))


def response_status(code: int | None = None) -> int:
    """PHP `http_response_code()`. Sets the status, or returns the current one."""
    if code is not None:
        request().response_status_code = code
    return request().response_status_code


def with_request(req: Request, handler: Callable[[], Any]) -> Any:
    """Run a handler with an installed request context."""
    begin_request(req)
    try:
        return handler()
    finally:
        end_request()
