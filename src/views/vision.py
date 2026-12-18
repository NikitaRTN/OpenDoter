"""Port of src/views/vision.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.vision import render_vision_page


def render(ctx: dict) -> None:
    render_vision_page(
        ctx["match"], ctx["radiant_players"], ctx["dire_players"], ctx["heroes"], ctx["items_by_id"]
    )
