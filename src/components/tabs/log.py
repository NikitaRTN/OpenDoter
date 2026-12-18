"""Port of the match technical event log tab."""

from __future__ import annotations

from ..match_tabs import render_events_match_tab


def _array_values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def render_log_match_tab(match: dict, radiant_players: list, dire_players: list, heroes: dict) -> None:
    events = (
        _array_values(match.get("objectives"))
        + _array_values(match.get("teamfights"))
        + _array_values(match.get("chat"))
        + _array_values(match.get("pauses"))
    )
    render_events_match_tab(events, "Технический журнал событий недоступен.")
