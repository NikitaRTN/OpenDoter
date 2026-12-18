"""Port of src/views/chat.php.

The PHP view is a pure-code template (require'd with extract($page)); its Python
module defines render(ctx) and calls the same component render functions with the
same arguments.
"""

from __future__ import annotations

from ..components.match_tabs import match_tab_title, render_match_tab_section
from ..components.tabs.chat import render_chat_match_tab


def render(ctx: dict) -> None:
    render_match_tab_section(
        match_tab_title("chat"),
        "сообщения матча",
        lambda: render_chat_match_tab(
            ctx["match"], ctx["radiant_players"], ctx["dire_players"], ctx["heroes"]
        ),
    )
