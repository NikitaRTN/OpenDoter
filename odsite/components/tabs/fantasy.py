"""Fantasy tab (ported from src/components/tabs/fantasy.php)."""
from functools import cmp_to_key

from ...php import e, get, spaceship, to_str, values
from ..match_tabs import fantasy_match_score, render_player_match_cells


def render_fantasy_match_tab(players, heroes) -> str:
    players = sorted(values(players), key=cmp_to_key(lambda a, b: spaceship(fantasy_match_score(b), fantasy_match_score(a))))
    o = ['<table class="overview-table"><thead><tr><th>Игрок</th><th class="col-center">Fantasy score</th>'
         '<th class="col-center">Основа</th></tr></thead><tbody>']
    for p in players:
        kda = to_str(get(p, "kills", 0)) + "/" + to_str(get(p, "deaths", 0)) + "/" + to_str(get(p, "assists", 0))
        o.append("<tr>" + render_player_match_cells(p, heroes)
                 + f'<td class="col-center col-gold">{e(str(fantasy_match_score(p)))}</td>'
                 + f'<td class="col-center">{e(kda)}</td></tr>')
    o.append("</tbody></table>")
    return "\n".join(o)
