"""Port of src/route.php (URL → route descriptor)."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from .core import request


def resolve_route(config: dict) -> dict:
    raw = request().raw_path
    split = urlsplit(raw)
    path = split.path or "/"
    path = "/" + path.strip("/")
    if path == "//":
        path = "/"

    if path in ("/", "/index.php"):
        return {"type": "home"}

    if path == "/login":
        return {
            "type": "login",
            "account": (request().query.get("account", "") or "").strip(),
        }

    if path == "/logout":
        return {"type": "logout"}

    if path == "/api/parse":
        return {"type": "api_parse"}

    match = re.search(r"^/api/status/(\d+)$", path)
    if match:
        return {
            "type": "api_status",
            "match_id": match.group(1),
        }

    match = re.search(r"^/matches/(\d+)(?:/([a-z_]+))?$", path)
    if match:
        return {
            "type": "match",
            "match_id": match.group(1),
            "tab": match.group(2) if match.group(2) is not None else "overview",
        }

    match = re.search(r"^/players/(\d+)$", path)
    if match:
        return {
            "type": "player",
            "account_id": match.group(1),
        }

    if path == "/search":
        return {
            "type": "search",
            "query": (request().query.get("q", "") or "").strip(),
        }

    return {"type": "not_found"}
