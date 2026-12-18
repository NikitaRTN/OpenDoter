"""Port of src/views/teamfights.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.teamfights import render_teamfights_match_tab
from ..helpers import php_str


def render(ctx: dict) -> None:
    match = ctx["match"]
    teamfights = match.get("teamfights")
    if teamfights is None:
        teamfights = []
    abilities = ctx.get("abilities")
    if abilities is None:
        abilities = []
    items = ctx.get("items")
    if items is None:
        items = []
    render_match_tab_section(
        match_tab_title("teamfights"),
        "командные сражения",
        lambda: render_teamfights_match_tab(
            teamfights,
            ctx["radiant_players"],
            ctx["dire_players"],
            ctx["heroes"],
            {
                "abilities": abilities,
                "items": items,
                "match_id": php_str(ctx["match_id"]),
            },
        ),
    )
