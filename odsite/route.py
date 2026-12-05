"""URL routing (ported from src/route.php)."""
import re

from .php import to_str


def resolve_route(path: str, query: dict) -> dict:
    path = "/" + path.strip("/")
    if path in ("/", "/index.php"):
        return {"type": "home"}
    if path == "/login":
        return {"type": "login", "account": to_str(query.get("account", "")).strip()}
    if path == "/logout":
        return {"type": "logout"}
    if path == "/api/parse":
        return {"type": "api_parse"}
    m = re.fullmatch(r"/api/status/(\d+)", path)
    if m:
        return {"type": "api_status", "match_id": m.group(1)}
    m = re.fullmatch(r"/matches/(\d+)(?:/([a-z_]+))?", path)
    if m:
        return {"type": "match", "match_id": m.group(1), "tab": m.group(2) or "overview"}
    m = re.fullmatch(r"/players/(\d+)", path)
    if m:
        return {"type": "player", "account_id": m.group(1)}
    if path == "/search":
        return {"type": "search", "query": to_str(query.get("q", "")).strip()}
    return {"type": "not_found"}
