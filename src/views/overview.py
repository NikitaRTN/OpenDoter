"""Port of src/views/overview.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.overview import render_draft, render_team_overview
from ..helpers import php_empty


def render(ctx: dict) -> None:
    match = ctx["match"]

    render_team_overview(
        "Силы Света",
        "radiant-title",
        ctx["radiant_players"],
        not php_empty(match.get("radiant_win")),
        ctx["heroes"],
        ctx["items_by_id"],
    )

    render_draft(
        "Драфт Сил Света (Radiant)", "radiant-title", ctx["radiant_picks"], ctx["radiant_bans"], ctx["heroes"]
    )

    render_team_overview(
        "Силы Тьмы",
        "dire-title",
        ctx["dire_players"],
        php_empty(match.get("radiant_win")),
        ctx["heroes"],
        ctx["items_by_id"],
    )

    render_draft(
        "Драфт Сил Тьмы (Dire)", "dire-title", ctx["dire_picks"], ctx["dire_bans"], ctx["heroes"]
    )
