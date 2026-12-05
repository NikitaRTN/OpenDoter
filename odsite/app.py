"""OpenDoter site — WSGI application (replaces index.php, the PHP front controller)."""
from __future__ import annotations

import mimetypes
import os
import time
import traceback
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlencode, quote

from . import request_ctx
from .api import (ROOT, app_cache_file, app_cache_get_raw, app_cache_set_raw, proxy_json_request)
from .config import CONFIG
from .errors import render_error_page
from .helpers import app_url, player_url, resolve_account_input, current_account_id
from .pages import render_home_full, render_match_page, render_player_page, render_search_page_full
from .route import resolve_route
from .php import to_int, to_str

STATIC_DIRS = ("css/", "assets/", "vision/", "src/assets/")
_STATUS = {200: "200 OK", 302: "302 Found", 400: "400 Bad Request", 404: "404 Not Found",
           500: "500 Internal Server Error", 502: "502 Bad Gateway"}


def _status_line(code: int) -> str:
    return _STATUS.get(code, f"{code} Status")


def _page_version(tab: str) -> str:
    return "v9" if tab == "teamfights" else ("v7" if tab == "damage" else "v2")


def _serve_static(path: str):
    rel = path.lstrip("/")
    if not rel.startswith(STATIC_DIRS) or ".." in rel.split("/"):
        return None
    f = (ROOT / rel).resolve()
    if not str(f).startswith(str(ROOT)) or not f.is_file():
        return None
    ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml"):
        ctype += "; charset=utf-8"
    return 200, [("Content-Type", ctype), ("Cache-Control", "public, max-age=3600")], f.read_bytes()


def handle(method: str, path: str, query_string: str, cookies: dict, body: bytes):
    """Returns (status, headers, body_bytes)."""
    query = {k: v[-1] for k, v in parse_qs(query_string, keep_blank_values=True).items()}
    request_ctx.set_request(cookies, query)
    html_headers = [("Content-Type", "text/html; charset=utf-8"), ("X-OpenDoter-Service", "site")]

    static = _serve_static(path) if method in ("GET", "HEAD") else None
    if static:
        return static

    route = {}
    try:
        route = resolve_route(path, query)
        rtype = route["type"]
        api_base = to_str(CONFIG["api_base"]).rstrip("/")
        timeout = float(CONFIG["request_timeout"])

        if rtype == "login":
            account = resolve_account_input(to_str(route.get("account", "")))
            headers = [("Location", app_url())]
            if account is not None:
                headers = [("Location", player_url(account)),
                           ("Set-Cookie", f"opendoter_uid={account}; Expires={_http_date(time.time() + 31536000)}; "
                                          f"Max-Age=31536000; Path=/; SameSite=Lax")]
            return 302, headers, b""
        if rtype == "logout":
            return 302, [("Location", app_url()),
                         ("Set-Cookie", f"opendoter_uid=deleted; Expires={_http_date(time.time() - 3600)}; "
                                        "Max-Age=0; Path=/; SameSite=Lax")], b""
        if rtype == "api_status":
            return proxy_json_request(f"{api_base}/api/status/{quote(route['match_id'], safe='')}", "GET", None, timeout)
        if rtype == "api_parse":
            return proxy_json_request(f"{api_base}/api/parse", "POST", (body or b"{}").decode("utf-8", "replace") or "{}", timeout)

        if rtype == "home":
            from .player_data import load_player_context
            account_id = current_account_id()
            me = None
            if account_id is not None:
                try:
                    me = load_player_context(CONFIG, account_id)
                except Exception:
                    me = None
            return 200, html_headers, render_home_full(account_id, me, route).encode("utf-8")

        if rtype == "match":
            from .match_data import load_match_context
            tab = route["tab"]
            match_id = route["match_id"]
            ttl = to_int(CONFIG.get("match_page_cache_ttl", 0))
            can_cache = ttl > 0 and not cookies.get("opendoter_uid") and method == "GET" and not query
            cache_key = f"match_{match_id}_{tab}_anon_{_page_version(tab)}"
            if can_cache:
                cached = app_cache_get_raw("match_pages", cache_key, ttl)
                if cached is not None:
                    return 200, html_headers + [("X-OpenDoter-Cache", "page-hit")], cached
            refresh = tab == "teamfights" and query.get("refresh_teamfights", "") == "1"
            if refresh:
                try:
                    app_cache_file("match_pages", cache_key).unlink()
                except OSError:
                    pass
            ctx = load_match_context(CONFIG, match_id, refresh)
            html = render_match_page(ctx, tab, route).encode("utf-8")
            status = request_ctx.status()
            headers = list(html_headers)
            if can_cache:
                if (ctx.get("parse_status") or "parsed") == "parsed" and status < 400:
                    app_cache_set_raw("match_pages", cache_key, html)
                headers.append(("X-OpenDoter-Cache", "page-miss"))
            return status, headers, html

        if rtype == "player":
            from .player_data import load_player_context
            account_id = route["account_id"]
            if query.get("data", "") == "insights":
                return proxy_json_request(f"{api_base}/api/players/{quote(account_id, safe='')}/insights?"
                                          + urlencode(query), "GET", None, timeout)
            page = max(1, to_int(query.get("page", 1)))
            include_turbo = to_str(query.get("turbo", "1")).lower() in ("1", "true", "yes", "on")
            ctx = load_player_context(CONFIG, account_id, page, include_turbo)
            return 200, html_headers, render_player_page(ctx, route).encode("utf-8")

        if rtype == "search":
            from .player_data import load_search_context
            ctx = load_search_context(CONFIG, route["query"])
            return 200, html_headers, render_search_page_full(ctx, route).encode("utf-8")

        from .errors import render_error_box
        from .layout import render_footer, render_header
        html = (render_header({"page_title": "404", "route": route})
                + render_error_box("Страница не найдена", "Такого маршрута нет.",
                                   ["Откройте матч через /matches/{match_id}/overview",
                                    "Или воспользуйтесь поиском сверху."]) + render_footer())
        return 404, html_headers, html.encode("utf-8")
    except Exception as exc:  # mirrors the PHP catch (Throwable)
        if os.environ.get("OPENDOTER_DEBUG"):
            traceback.print_exc()
        html = render_error_page("Ошибка загрузки данных",
                                 "Страница не использует заглушки. Исправьте источник данных и обновите страницу.",
                                 [str(exc), "Проверьте, что локальный API запущен: " + to_str(CONFIG["api_base"]),
                                  "Match ID: " + to_str(route.get("match_id", CONFIG["match_id"]))])
        return 500, html_headers, html.encode("utf-8")


def _http_date(ts: float) -> str:
    from email.utils import formatdate
    return formatdate(ts, usegmt=True)


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/") or "/"
    try:
        path = path.encode("latin-1").decode("utf-8")
    except UnicodeError:
        pass
    cookies = {}
    if environ.get("HTTP_COOKIE"):
        c = SimpleCookie()
        try:
            c.load(environ["HTTP_COOKIE"])
            cookies = {k: m.value for k, m in c.items()}
        except Exception:
            cookies = {}
    body = b""
    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        body = environ["wsgi.input"].read(length) if length > 0 else b""
    status, headers, payload = handle(method, path, environ.get("QUERY_STRING", ""), cookies, body)
    if not any(h[0].lower() == "content-length" for h in headers):
        headers = list(headers) + [("Content-Length", str(len(payload)))]
    start_response(_status_line(status), headers)
    return [b"" if method == "HEAD" else payload]


app = application
