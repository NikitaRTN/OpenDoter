"""Vercel Python serverless entrypoint (standard WSGI `app`)."""

from __future__ import annotations

import os
import sys
import traceback
import urllib.parse
from http import HTTPStatus
from http.cookies import SimpleCookie

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import (  # noqa: E402
    MAX_REQUEST_BODY_BYTES,
    STATIC_CONTENT_TYPES,
    OpenDoterApp,
    serve_page,
)
from src import errors  # noqa: E402
from src.core import begin_request, end_request, response_status  # noqa: E402
from src.route import resolve_route  # noqa: E402

_od_app = OpenDoterApp()


def _status_line(code: int) -> str:
    try:
        phrase = HTTPStatus(code).phrase
    except ValueError:
        phrase = "Status"
    return f"{code} {phrase}"


def _serve_static(path: str, head_only: bool, start_response):
    file_path = _od_app._resolve_static_path(path)
    if file_path is None:
        return None
    try:
        with open(file_path, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    _, ext = os.path.splitext(file_path.lower())
    content_type = STATIC_CONTENT_TYPES.get(ext, "application/octet-stream")
    if content_type.startswith("text/") or content_type in ("application/javascript", "image/svg+xml"):
        content_type += "; charset=utf-8"
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(data))),
        ("Cache-Control", "public, max-age=3600"),
    ]
    start_response("200 OK", headers)
    return [b"" if head_only else data]


def app(environ, start_response):
    try:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/") or "/")
        try:
            path = path.encode("latin-1").decode("utf-8")
        except UnicodeError:
            pass
        query_string = str(environ.get("QUERY_STRING", "") or "")
        raw_path = path + ("?" + query_string if query_string else "")

        if method in ("GET", "HEAD"):
            static_resp = _serve_static(path, method == "HEAD", start_response)
            if static_resp is not None:
                return static_resp

        query: dict[str, str] = {}
        for key, value in urllib.parse.parse_qsl(query_string, keep_blank_values=True):
            query[key] = value

        cookies: dict[str, str] = {}
        raw_cookie = environ.get("HTTP_COOKIE")
        if raw_cookie:
            jar = SimpleCookie()
            try:
                jar.load(raw_cookie)
            except Exception:
                jar = SimpleCookie()
            for key, morsel in jar.items():
                cookies[key] = morsel.value

        body = b""
        raw_length = environ.get("CONTENT_LENGTH")
        if raw_length:
            try:
                content_length = int(raw_length)
                if 0 < content_length <= MAX_REQUEST_BODY_BYTES:
                    body = environ["wsgi.input"].read(content_length)
            except (ValueError, KeyError, OSError):
                body = b""

        headers_in = []
        for k, v in environ.items():
            if k.startswith("HTTP_"):
                headers_in.append((k[5:].replace("_", "-").title(), str(v)))

        req = _od_app.resolve(
            raw_path,
            method if method != "HEAD" else "GET",
            query,
            cookies,
            body,
            headers_in,
        )

        begin_request(req)
        try:
            if not getattr(req, "early_cache_hit", False):
                serve_page(_od_app, resolve_route(_od_app.config))
        except Exception as exc:
            req.body_parts.clear()
            try:
                route = resolve_route(_od_app.config)
            except Exception:
                route = {}
            errors.render_error_page(
                "Ошибка загрузки данных",
                "Страница не использует заглушки. Исправьте источник данных и обновите страницу.",
                [
                    str(exc),
                    "Проверьте, что API запущен и доступен: " + str(_od_app.config["api_base"]),
                    "Match ID: " + str(route.get("match_id", _od_app.config["match_id"])),
                ],
            )
        finally:
            status = response_status()
            body_bytes = req.body().encode("utf-8", errors="surrogateescape")
            headers_list = list(req.response_headers)
            end_request()

        if not any(name.lower() == "content-type" for name, _ in headers_list):
            headers_list.append(("Content-Type", "text/html; charset=utf-8"))
        if not any(name.lower() == "x-opendoter-service" for name, _ in headers_list):
            headers_list.append(("X-OpenDoter-Service", "site"))
        headers_list.append(("Content-Length", str(len(body_bytes))))

        start_response(_status_line(status), headers_list)
        return [b"" if method == "HEAD" else body_bytes]
    except Exception:
        tb = traceback.format_exc()
        sys.stderr.write("[vercel] unhandled error:\n" + tb + "\n")
        payload = ("Internal Server Error\n\n" + tb).encode("utf-8", errors="replace")
        start_response(
            "500 Internal Server Error",
            [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(payload)))],
        )
        return [payload]


application = app
