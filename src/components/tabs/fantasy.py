"""Port of the match fantasy score tab."""

from __future__ import annotations

from ...core import out
from ...helpers import e, php_str
from ..match_tabs import fantasy_match_score, render_player_match_cells


def _q(value, default):
    return value if value is not None else default


def render_fantasy_match_tab(players: list, heroes: dict) -> None:
    players = sorted(players, key=lambda player: -fantasy_match_score(player))
    out('    <table class="overview-table"><thead><tr><th>Игрок</th><th class="col-center">Fantasy score</th><th class="col-center">Основа</th></tr></thead><tbody>\n    ')
    for player in players:
        if not isinstance(player, dict):
            player = {}
        out("<tr>")
        render_player_match_cells(player, heroes)
        out('<td class="col-center col-gold">' + e(php_str(fantasy_match_score(player))) + "</td>")
        base = php_str(_q(player.get("kills"), 0)) + "/" + php_str(_q(player.get("deaths"), 0)) + "/" + php_str(_q(player.get("assists"), 0))
        out('<td class="col-center">' + e(base) + "</td></tr>\n    ")
    out("</tbody></table>\n    ")
