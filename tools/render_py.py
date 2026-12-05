"""Python counterpart of tools/render_fixture.php: python tools/render_py.py <fixture.json> <kind> [tab]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from odsite import request_ctx  # noqa: E402
from odsite.php import json_decode  # noqa: E402
from odsite.pages import render_home_full, render_match_page, render_player_page, render_search_page_full  # noqa: E402
from odsite.route import resolve_route  # noqa: E402

fixture = json_decode(open(sys.argv[1], encoding="utf-8").read())
kind = sys.argv[2]
tab = sys.argv[3] if len(sys.argv) > 3 else "overview"
request_ctx.set_request({}, {})
if kind == "match":
    html = render_match_page(fixture, tab, resolve_route(f"/matches/{fixture['match_id']}/{tab}", {}))
elif kind == "player":
    html = render_player_page(fixture, resolve_route(f"/players/{fixture['account_id']}", {}))
elif kind == "search":
    html = render_search_page_full(fixture, resolve_route("/search", {"q": fixture["query"]}))
else:
    html = render_home_full(None, None, resolve_route("/", {}))
sys.stdout.write(html)
