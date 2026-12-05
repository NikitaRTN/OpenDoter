"""Advanced stats tab (ported from src/components/tabs/stats.php)."""
from functools import cmp_to_key

from ...helpers import format_stat
from ...php import JSON_UNESCAPED_UNICODE, e, get, json_encode, number_format, php_round, spaceship, to_int, to_str, values
from ..match_tabs import player_match_team_class, player_match_team_label, render_player_match_cells

_SCRIPT = "<script>\n    (function () {\n        var table = document.getElementById(__TABLE_ID__);\n        if (!table) { return; }\n        var tbody = table.querySelector('tbody');\n        if (!tbody) { return; }\n        var headers = table.querySelectorAll('thead th[data-sortable]');\n        Array.prototype.forEach.call(headers, function (th) {\n            th.style.cursor = 'pointer';\n            th.title = (th.title ? th.title + ' · ' : '') + 'Нажмите для сортировки';\n            th.addEventListener('click', function () {\n                var colIndex = th.cellIndex;\n                var type = th.getAttribute('data-type') || 'text';\n                var asc = th.getAttribute('data-sort-dir') !== 'asc';\n                Array.prototype.forEach.call(headers, function (h) {\n                    if (h !== th) { h.removeAttribute('data-sort-dir'); }\n                });\n                th.setAttribute('data-sort-dir', asc ? 'asc' : 'desc');\n                var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));\n                rows.sort(function (a, b) {\n                    var ca = a.cells[colIndex];\n                    var cb = b.cells[colIndex];\n                    var va = ca ? (ca.getAttribute('data-sort') !== null ? ca.getAttribute('data-sort') : ca.textContent) : '';\n                    var vb = cb ? (cb.getAttribute('data-sort') !== null ? cb.getAttribute('data-sort') : cb.textContent) : '';\n                    if (type === 'number') {\n                        var na = parseFloat(va);\n                        var nb = parseFloat(vb);\n                        if (isNaN(na)) { na = 0; }\n                        if (isNaN(nb)) { nb = 0; }\n                        return asc ? na - nb : nb - na;\n                    }\n                    va = String(va).toLowerCase();\n                    vb = String(vb).toLowerCase();\n                    if (va < vb) { return asc ? -1 : 1; }\n                    if (va > vb) { return asc ? 1 : -1; }\n                    return 0;\n                });\n                rows.forEach(function (r) { tbody.appendChild(r); });\n            });\n        });\n    })();\n    </script>"


def render_stats_match_tab(players, heroes) -> str:
    table_id = "stats-table"
    team_kills = {"Свет": 0, "Тьма": 0}
    for p in values(players):
        team_kills[player_match_team_label(p)] += to_int(get(p, "kills", 0))
    rows = []
    for p in values(players):
        r = {k: to_int(get(p, src, 0)) for k, src in (
            ("kills", "kills"), ("deaths", "deaths"), ("assists", "assists"), ("last_hits", "last_hits"),
            ("denies", "denies"), ("gpm", "gold_per_min"), ("xpm", "xp_per_min"), ("level", "level"),
            ("hero_damage", "hero_damage"), ("hero_healing", "hero_healing"), ("tower_damage", "tower_damage"))}
        r["net_worth"] = to_int(get(p, "net_worth", get(p, "total_gold", 0)))
        r["player"] = p
        r["team"] = player_match_team_label(p)
        tk = team_kills[r["team"]]
        r["kp"] = ((r["kills"] + r["assists"]) / tk) * 100 if tk > 0 else 0
        r["kda"] = (r["kills"] + r["assists"]) / max(1, r["deaths"])
        r["fight_score"] = r["hero_damage"] + r["hero_healing"] + r["tower_damage"]
        r["farm_score"] = r["gpm"] + r["xpm"] + r["last_hits"] * 2 + r["denies"]
        rows.append(r)
    rows.sort(key=cmp_to_key(lambda a, b: spaceship(b["fight_score"], a["fight_score"])))
    best_damage = max([1] + [r["hero_damage"] for r in rows])
    best_farm = max([1] + [r["farm_score"] for r in rows])
    o = [f"""<table class="overview-table sortable-table advanced-stats-table" id="{e(table_id)}">
        <thead>
            <tr>
                <th>Игрок</th>
                <th class="col-center" data-sortable="1" data-type="text">Команда</th>
                <th class="col-center" data-sortable="1" data-type="number" title="Убийства / смерти / помощи">K/D/A</th>
                <th class="col-center" data-sortable="1" data-type="number" title="(kills + assists) / deaths">KDA</th>
                <th class="col-center" data-sortable="1" data-type="number" title="Участие в убийствах команды">KP</th>
                <th class="col-center" data-sortable="1" data-type="number">LH/DN</th>
                <th class="col-center" data-sortable="1" data-type="number">GPM/XPM</th>
                <th class="col-center" data-sortable="1" data-type="number">Ур.</th>
                <th data-sortable="1" data-type="number">Боевой вклад</th>
                <th data-sortable="1" data-type="number">Фарм-индекс</th>
                <th class="col-center" data-sortable="1" data-type="number">Net worth</th>
            </tr>
        </thead>
        <tbody>"""]
    for r in rows:
        p = r["player"]
        dmg_pct = max(2, int(php_round(r["hero_damage"] / best_damage * 100)))
        farm_pct = max(2, int(php_round(r["farm_score"] / best_farm * 100)))
        kda = number_format(r["kda"], 2, ".", "")
        o.append(f"""<tr>
                {render_player_match_cells(p, heroes)}
                <td class="col-center {e(player_match_team_class(p))}" data-sort="{e(r["team"])}">{e(r["team"])}</td>
                <td class="col-center" data-sort="{r["kills"]}">{e(f'{r["kills"]}/{r["deaths"]}/{r["assists"]}')}</td>
                <td class="col-center" data-sort="{e(kda)}">{e(kda)}</td>
                <td class="col-center" data-sort="{e(number_format(r["kp"], 1, ".", ""))}">{e(number_format(r["kp"], 0))}%</td>
                <td class="col-center" data-sort="{r["last_hits"]}">{e(f'{r["last_hits"]}/{r["denies"]}')}</td>
                <td class="col-center" data-sort="{r["gpm"]}">{e(f'{r["gpm"]}/{r["xpm"]}')}</td>
                <td class="col-center" data-sort="{r["level"]}">{e(r["level"])}</td>
                <td data-sort="{r["fight_score"]}">
                    <div class="stats-bar-line" title="Урон: {e(number_format(r["hero_damage"]))} · лечение: {e(number_format(r["hero_healing"]))} · строения: {e(number_format(r["tower_damage"]))}">
                        <span>{e(format_stat(r["hero_damage"]))}</span>
                        <i style="width: {dmg_pct}%"></i>
                    </div>
                </td>
                <td data-sort="{r["farm_score"]}">
                    <div class="stats-bar-line farm" title="GPM {e(r["gpm"])} · XPM {e(r["xpm"])} · LH {e(r["last_hits"])} · DN {e(r["denies"])}">
                        <span>{e(str(r["farm_score"]))}</span>
                        <i style="width: {farm_pct}%"></i>
                    </div>
                </td>
                <td class="col-center col-gold" data-sort="{r["net_worth"]}">{e(format_stat(r["net_worth"]))}</td>
            </tr>""")
    o.append("</tbody></table>")
    o.append(render_stats_sort_script(table_id))
    return "\n".join(o)


def render_stats_sort_script(table_id: str) -> str:
    return _SCRIPT.replace("__TABLE_ID__", json_encode(table_id, JSON_UNESCAPED_UNICODE))
