"""Port of src/views/gold.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.tabs.gold import render_gold_page


def render(ctx: dict) -> None:
    players = ctx["radiant_players"] + ctx["dire_players"]
    render_gold_page(ctx["match"], players, ctx["heroes"])
