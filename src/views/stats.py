"""Port of src/views/stats.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.stats import render_stats_match_tab


def render(ctx: dict) -> None:
    players = ctx["radiant_players"] + ctx["dire_players"]
    render_match_tab_section(
        match_tab_title("stats"),
        "сводка по всем игрокам",
        lambda: render_stats_match_tab(players, ctx["heroes"]),
    )
