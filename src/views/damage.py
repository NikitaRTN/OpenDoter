"""Port of src/views/damage.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.tabs.damage import render_damage_tab


def render(ctx: dict) -> None:
    render_damage_tab(ctx["radiant_players"], ctx["dire_players"], ctx["heroes"])
