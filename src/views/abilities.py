"""Port of src/views/abilities.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.abilities import render_abilities_match_tab


def render(ctx: dict) -> None:
    players = ctx["radiant_players"] + ctx["dire_players"]
    tab_abilities = ctx.get("abilities")
    if tab_abilities is None:
        tab_abilities = []
    tab_ability_ids = ctx.get("ability_ids")
    if tab_ability_ids is None:
        tab_ability_ids = []
    render_match_tab_section(
        match_tab_title("abilities"),
        "порядок прокачки",
        lambda: render_abilities_match_tab(players, ctx["heroes"], tab_abilities, tab_ability_ids),
    )
