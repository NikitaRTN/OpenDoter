"""Port of src/views/cosmetics.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.cosmetics import render_cosmetics_match_tab


def render(ctx: dict) -> None:
    players = ctx["radiant_players"] + ctx["dire_players"]
    render_match_tab_section(
        match_tab_title("cosmetics"),
        "снаряжение игроков",
        lambda: render_cosmetics_match_tab(players, ctx["heroes"]),
    )
