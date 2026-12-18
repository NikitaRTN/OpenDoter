"""Port of src/views/actions.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.actions import render_actions_match_tab
from ..helpers import php_int


def render(ctx: dict) -> None:
    players = ctx["radiant_players"] + ctx["dire_players"]
    duration = php_int(ctx["match"].get("duration"))
    render_match_tab_section(
        match_tab_title("actions"),
        "активность игроков",
        lambda: render_actions_match_tab(players, ctx["heroes"], duration),
    )
