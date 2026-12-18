"""Port of src/views/laning.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.laning import render_laning_page


def render(ctx: dict) -> None:
    render_laning_page(
        ctx["match"], ctx["radiant_players"], ctx["dire_players"], ctx["heroes"]
    )
