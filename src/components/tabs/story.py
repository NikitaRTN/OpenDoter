"""Port of the match timeline/story tab."""

from __future__ import annotations

from ..match_tabs import match_build_slot_lookup, render_timeline_events_tab


def _array_values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def render_story_match_tab(match: dict, radiant_players: list, dire_players: list, heroes: dict) -> None:
    lookup = match_build_slot_lookup(radiant_players, dire_players)
    events = _array_values(match.get("objectives")) + _array_values(match.get("teamfights"))
    render_timeline_events_tab(
        events,
        lookup,
        heroes,
        "Недостаточно ключевых событий, чтобы собрать историю матча.",
    )
