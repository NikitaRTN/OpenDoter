"""Port of the match chat tab."""

from __future__ import annotations

from ...core import out
from ..match_tabs import match_build_slot_lookup, render_chat_messages_tab


def render_chat_match_tab(match: dict, radiant_players: list, dire_players: list, heroes: dict) -> None:
    lookup = match_build_slot_lookup(radiant_players, dire_players)
    chat = match.get("chat")
    if not isinstance(chat, (list, dict)):
        chat = []
    if isinstance(chat, dict):
        chat = list(chat.values())
    render_chat_messages_tab(chat, lookup, heroes)
