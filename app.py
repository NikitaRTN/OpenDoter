"""OpenDoter site — Python front controller.

Port of index.php + the PHP built-in server behaviour:
- serves existing static files directly (php -S router `return false` equivalent);
- routes everything else through the same routing/table logic;
- keeps the early anonymous page cache and the anon page-cache behaviour.

Run:  python app.py [port]        (or SITE_PORT env)
"""

from __future__ import annotations

import os
import re
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from email.utils import formatdate

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from src import errors  # noqa: E402
from src import header as header_module  # noqa: E402
from src import footer as footer_module  # noqa: E402
from src.api import (  # noqa: E402
    app_cache_file,
    app_cache_get_raw,
    app_cache_set_raw,
    proxy_json_request,
)
from src.config import load_config  # noqa: E402
from src.core import Request, begin_request, end_request, out, response_header, response_status  # noqa: E402
from src.helpers import app_url, current_account_id, player_url, resolve_account_input  # noqa: E402
from src.route import resolve_route  # noqa: E402

STATIC_DIR_PREFIXES = ("css/", "assets/", "vision/", "src/assets/")
MAX_REQUEST_BODY_BYTES = 10 * 1024 * 1024
REAL_PROJECT_ROOT = os.path.realpath(PROJECT_ROOT)

STATIC_CONTENT_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".json": "application/json",
    ".map": "application/json",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".txt": "text/plain",
    ".html": "text/html",
    ".htm": "text/html",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".mp4": "video/mp4",
    ".pdf": "application/pdf",
}

EARLY_TAB_VERSIONS = {"teamfights": "v9", "damage": "v7"}


def tab_page_version(tab: str) -> str:
    return EARLY_TAB_VERSIONS.get(tab, "v2")


def redirect(target: str, status: int = 302) -> None:
    response_header("Location", target)
    response_status(status)


def set_cookie(name: str, value: str, expires: int, samesite: str = "Lax", httponly: bool = False) -> None:
    cookie = SimpleCookie()
    cookie[name] = value
    cookie[name]["path"] = "/"
    cookie[name]["expires"] = formatdate(expires, usegmt=True)
    cookie[name]["samesite"] = samesite
    if httponly:
        cookie[name]["httponly"] = True
    response_header("Set-Cookie", cookie[name].OutputString())


def serve_page(app: "OpenDoterApp", route: dict) -> None:
    from src.core import request as current_request

    if getattr(current_request(), "early_cache_hit", False):
        return  # the index.php prelude already answered this request

    config = app.config

    if route["type"] == "login":
        account = resolve_account_input(str(route.get("account", "")))
        target = app_url()
        if account is not None:
            set_cookie("opendoter_uid", account, int(time.time()) + 60 * 60 * 24 * 365, httponly=False)
            target = player_url(account)
        response_header("Location", target)
        response_status(302)
        return

    if route["type"] == "logout":
        set_cookie("opendoter_uid", "", int(time.time()) - 3600)
        response_header("Location", app_url())
        response_status(302)
        return

    if route["type"] == "api_status":
        api_base = str(config["api_base"]).rstrip("/")
        proxy_json_request(
            f"{api_base}/api/status/{urllib.parse.quote(str(route['match_id']), safe='')}",
            "GET",
            None,
            float(config["request_timeout"]),
        )
        return

    if route["type"] == "api_parse":
        api_base = str(config["api_base"]).rstrip("/")
        body = app.request_raw_body_text() or "{}"
        proxy_json_request(f"{api_base}/api/parse", "POST", body, float(config["request_timeout"]))
        return

    if route["type"] == "home":
        page_title = "OpenDoter"
        home_account_id = current_account_id()
        home_me = None
        if home_account_id is not None:
            try:
                from src.player_data import load_player_context

                home_me = load_player_context(config, home_account_id)
            except Exception:
                home_me = None
        header_module.render_header(route=route, page_title=page_title)
        from src.components.home import render_home_page

        render_home_page(home_account_id, home_me)
        footer_module.render_footer()
        return

    if route["type"] == "match":
        current_tab = str(route["tab"])
        match_id_for_cache = str(route["match_id"])
        page_cache_ttl = int(config.get("match_page_cache_ttl", 0))
        cookies_empty = not bool(app.request_cookies().get("opendoter_uid"))
        can_use_page_cache = (
            page_cache_ttl > 0
            and cookies_empty
            and app.request_method() == "GET"
            and not app.request_query()
        )
        page_version = tab_page_version(current_tab)
        page_cache_key = f"match_{match_id_for_cache}_{current_tab}_anon_{page_version}"

        if can_use_page_cache:
            cached_html = app_cache_get_raw("match_pages", page_cache_key, page_cache_ttl)
            if cached_html is not None:
                response_header("Content-Type", "text/html; charset=utf-8")
                response_header("X-OpenDoter-Cache", "early-page-hit")
                out(cached_html)
                return

        refresh_teamfights = current_tab == "teamfights" and (app.request_query_value("refresh_teamfights", "") == "1")
        if refresh_teamfights:
            try:
                os.unlink(app_cache_file("match_pages", page_cache_key))
            except OSError:
                pass

        from src.match_data import load_match_context

        page = load_match_context(config, match_id_for_cache, refresh_teamfights)
        ctx = dict(page)
        ctx["route"] = route
        ctx["current_tab"] = current_tab

        header_module.render_header(
            route=route,
            current_tab=current_tab,
            match_id=ctx.get("match_id"),
            match=ctx.get("match"),
            match_end_time=ctx.get("match_end_time"),
            radiant_score=ctx.get("radiant_score"),
            dire_score=ctx.get("dire_score"),
            match_duration=ctx.get("match_duration"),
        )

        parse_status = ctx.get("parse_status", "parsed")
        if parse_status == "metadata":
            from src.views import match_unparsed

            match_unparsed.render(ctx)
        elif current_tab == "vision":
            from src.views import vision as vision_view

            vision_view.render(ctx)
        elif current_tab == "overview":
            from src.views import overview as overview_view

            overview_view.render(ctx)
        elif current_tab == "laning":
            from src.views import laning as laning_view

            laning_view.render(ctx)
        elif current_tab in match_tab_keys():
            from importlib import import_module

            import_module(f"src.views.{current_tab}").render(ctx)
        else:
            errors.render_error_box(
                "Раздел не найден",
                "Такой вкладки матча нет.",
                [
                    "Матч доступен: " + match_url_safe(str(match_id_for_cache), "overview"),
                    "Вижен доступен: " + match_url_safe(str(match_id_for_cache), "vision"),
                    "Лейнинг доступен: " + match_url_safe(str(match_id_for_cache), "laning"),
                ],
            )
        footer_module.render_footer()

        if can_use_page_cache:
            if parse_status == "parsed" and response_status() < 400:
                app_cache_set_raw("match_pages", page_cache_key, app.request_body_text())
            response_header("X-OpenDoter-Cache", "page-miss")
        return

    if route["type"] == "player":
        page_title = "Профиль игрока"
        if app.request_query_value("data", "") == "insights":
            api_base = str(config["api_base"]).rstrip("/")
            from src.helpers import php_int as _php_int

            proxy_json_request(
                f"{api_base}/api/players/{_php_int(route['account_id'])}/insights?{app.request_query_string()}",
                "GET",
                None,
                float(config["request_timeout"]),
            )
            return
        from src.helpers import php_int

        matches_page = max(1, php_int(app.request_query_value("page", "1")))
        include_turbo = str(app.request_query_value("turbo", "1")).lower() in ("1", "true", "yes", "on")
        from src.player_data import load_player_context
        from src.components.player import render_player_profile

        page = load_player_context(config, str(route["account_id"]), matches_page, include_turbo)
        header_module.render_header(route=route, page_title=page_title)
        render_player_profile(
            page.get("player_profile"),
            page.get("player_matches"),
            page.get("heroes"),
            page.get("player_stats", []),
        )
        footer_module.render_footer()
        return

    if route["type"] == "search":
        page_title = "Поиск"
        search_query = str(route["query"])
        from src.player_data import load_search_context
        from src.components.search import render_search_page

        page = load_search_context(config, search_query)
        header_module.render_header(route=route, page_title=page_title, search_query=search_query)
        render_search_page(
            page.get("query", ""),
            page.get("search_players"),
            page.get("search_match"),
        )
        footer_module.render_footer()
        return

    # not found
    response_status(404)
    page_title = "404"
    header_module.render_header(route=route, page_title=page_title)
    errors.render_error_box(
        "Страница не найдена",
        "Такого маршрута нет.",
        [
            "Откройте матч через /matches/{match_id}/overview",
            "Или воспользуйтесь поиском сверху.",
        ],
    )
    footer_module.render_footer()


def match_tab_keys() -> list[str]:
    from src.components.match_tabs import match_tab_keys as keys

    return keys()


def match_url_safe(match_id: str, tab: str) -> str:
    from src.helpers import match_url as mu

    return mu(match_id, tab)


class ThreadingHTTPServerHTTP(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class OpenDoterApp:
    def __init__(self) -> None:
        self.config = load_config()

    # small adapters used by serve_page (request-context aware)
    @staticmethod
    def request_method() -> str:
        from src.core import request

        return request().method

    @staticmethod
    def request_query() -> dict[str, str]:
        from src.core import request

        return request().query

    @staticmethod
    def request_query_string() -> str:
        from src.core import request

        return request().query_string

    @staticmethod
    def request_query_value(key: str, default: str = "") -> str:
        from src.core import request

        return request().query.get(key, default)

    @staticmethod
    def request_cookies() -> dict[str, str]:
        from src.core import request

        return request().cookies

    @staticmethod
    def request_raw_body_text() -> str | None:
        from src.core import request

        return request().raw_body.decode("utf-8", errors="surrogateescape") if request().raw_body else None

    @staticmethod
    def request_body_text() -> str:
        from src.core import request

        return request().body()

    def _resolve_static_path(self, path: str) -> str | None:
        decoded = urllib.parse.unquote(path)
        if "\x00" in decoded:
            return None
        rel = decoded.lstrip("/").replace("\\", "/")
        if not rel or not rel.startswith(STATIC_DIR_PREFIXES):
            return None
        candidate = os.path.realpath(os.path.join(REAL_PROJECT_ROOT, rel.replace("/", os.sep)))
        try:
            if os.path.commonpath([REAL_PROJECT_ROOT, candidate]) != REAL_PROJECT_ROOT:
                return None
        except ValueError:
            return None
        _, ext = os.path.splitext(candidate.lower())
        if ext not in STATIC_CONTENT_TYPES:
            return None
        if not os.path.isfile(candidate):
            return None
        return candidate

    def is_static_file(self, path: str) -> bool:
        return self._resolve_static_path(path) is not None

    def resolve(self, raw_path: str, method: str, query: dict[str, str], cookies: dict[str, str], body: bytes, headers: list[tuple[str, str]]) -> Request:
        """Build a Request and pre-set early-cache content if applicable."""
        split = urllib.parse.urlsplit(raw_path)
        request = Request(method, raw_path, split.query, query, cookies, body, headers)

        # Early anonymous cache for match pages — port of the index.php prelude.
        request_path = split.path or "/"
        request_query = split.query
        page_cache_ttl = int(self.config.get("match_page_cache_ttl", 0))
        if (
            page_cache_ttl > 0
            and method == "GET"
            and not bool(cookies.get("opendoter_uid"))
            and (request_query == "" or request_query is None)
            and re.search(r"^/matches/(\d+)(?:/([a-z_]+))?$", request_path)
        ):
            match_group = re.search(r"^/matches/(\d+)(?:/([a-z_]+))?$", request_path)
            if match_group:
                early_match_id = match_group.group(1)
                early_tab = match_group.group(2) if match_group.group(2) else "overview"
                early_version = tab_page_version(early_tab)
                early_cache_file = app_cache_file("match_pages", f"match_{early_match_id}_{early_tab}_anon_{early_version}")
                if os.path.isfile(early_cache_file) and (time.time() - os.path.getmtime(early_cache_file)) < page_cache_ttl:
                    with open(early_cache_file, "r", encoding="utf-8", errors="surrogateescape") as handle:
                        cached = handle.read()
                    request.response_headers.extend([
                        ("X-OpenDoter-Service", "site"),
                        ("Content-Type", "text/html; charset=utf-8"),
                        ("X-OpenDoter-Cache", "early-page-hit"),
                    ])
                    request.body_parts.append(cached)
                    request.early_cache_hit = True  # type: ignore[attr-defined]
        return request


class Handler(BaseHTTPRequestHandler):
    server_version = "OpenDoter/1.0"
    protocol_version = "HTTP/1.1"

    app: OpenDoterApp

    def do_GET(self) -> None:  # noqa: N802
        self.handle_any("GET")

    def do_POST(self) -> None:  # noqa: N802
        self.handle_any("POST")

    def do_HEAD(self) -> None:  # noqa: N802
        self.handle_any("HEAD")

    def handle_any(self, method: str) -> None:
        try:
            self.serve(method)
        except BrokenPipeError:
            pass
        except Exception as exc:
            import traceback

            self.log_error("internal error: " + str(exc) + "\n" + traceback.format_exc())

    def serve(self, method: str) -> None:
        app: OpenDoterApp = self.app

        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path or "/"

        # static files are served as-is (the `return false` branch of the PHP router)
        if method in ("GET", "HEAD") and app.is_static_file(path):
            self.serve_static(path, method == "HEAD")
            return

        # parse query string (PHP $_GET: last value wins)
        query: dict[str, str] = {}
        for key, value in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
            query[key] = value

        cookies: dict[str, str] = {}
        raw_cookie = self.headers.get("Cookie")
        if raw_cookie:
            jar = SimpleCookie()
            try:
                jar.load(raw_cookie)
            except Exception:
                jar = SimpleCookie()
            for key, morsel in jar.items():
                cookies[key] = morsel.value

        length = self.headers.get("Content-Length")
        body = b""
        if length:
            try:
                content_length = int(length)
                if 0 < content_length <= MAX_REQUEST_BODY_BYTES:
                    body = self.rfile.read(content_length)
            except (ValueError, OSError):
                body = b""

        request = app.resolve(
            self.path, method if method != "HEAD" else "GET", query, cookies, body,
            [(k, v) for k, v in self.headers.items()],
        )

        begin_request(request)
        try:
            if not getattr(request, "early_cache_hit", False):
                serve_page(app, resolve_route(app.config))
        except Exception as exception:
            # Port of the catch (Throwable) block in index.php.
            request.body_parts.clear()
            try:
                route = resolve_route(app.config)
            except Exception:
                route = {}
            errors.render_error_page(
                "Ошибка загрузки данных",
                "Страница не использует заглушки. Исправьте источник данных и обновите страницу.",
                [
                    str(exception),
                    "Проверьте, что локальный API запущен: " + str(app.config["api_base"]),
                    "Match ID: " + str(route.get("match_id", app.config["match_id"])),
                ],
            )

        status = response_status()
        body_text = request.body()
        body_bytes = body_text.encode("utf-8", errors="surrogateescape")
        end_request()

        headers_list = request.response_headers
        has_content_type = any(name.lower() == "content-type" for name, _ in headers_list)
        if not has_content_type:
            headers_list.append(("Content-Type", "text/html; charset=UTF-8"))
        if not any(name.lower() == "x-opendoter-service" for name, _ in headers_list):
            headers_list.append(("X-OpenDoter-Service", "site"))

        self.send_response_only(status)
        for name, value in headers_list:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("Date", formatdate(time.time(), usegmt=True))
        self.send_header("Server", self.server_version)
        self.end_headers()
        if method != "HEAD":
            self.wfile.write(body_bytes)

    def serve_static(self, path: str, head_only: bool) -> None:
        file_path = self.app._resolve_static_path(path)
        if file_path is None:
            self.send_error(404)
            return
        try:
            with open(file_path, "rb") as handle:
                data = handle.read()
        except OSError:
            self.send_error(404)
            return

        _, ext = os.path.splitext(file_path.lower())
        content_type = STATIC_CONTENT_TYPES.get(ext, "application/octet-stream")
        self.send_response_only(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Date", formatdate(time.time(), usegmt=True))
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write("[site] %s - %s\n" % (self.address_string(), format % args))


def main() -> None:
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    elif os.environ.get("SITE_PORT"):
        try:
            port = int(os.environ["SITE_PORT"])
        except ValueError:
            pass

    app = OpenDoterApp()
    Handler.app = app
    server = ThreadingHTTPServerHTTP(("127.0.0.1", port), Handler)
    print(f"OpenDoter site: http://127.0.0.1:{port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
