"""Port of the sortable advanced match statistics table."""

from __future__ import annotations

from ...core import out
from ...helpers import e, format_stat, json_encode_u, number_format, php_int, php_round
from ..match_tabs import player_match_team_class, player_match_team_label, render_player_match_cells


def _qv(value, default):
    return value if value is not None else default


def _number_format_commas(value, decimals: int = 0) -> str:
    rendered = number_format(value, decimals)
    integer, dot, fraction = rendered.partition(".")
    sign = "-" if integer.startswith("-") else ""
    if sign:
        integer = integer[1:]
    groups = []
    while integer:
        groups.insert(0, integer[-3:])
        integer = integer[:-3]
    result = sign + ",".join(groups)
    return result + (dot + fraction if dot else "")


def render_stats_match_tab(players: list, heroes: dict) -> None:
    table_id = "stats-table"
    team_kills = {"Свет": 0, "Тьма": 0}
    for player in players:
        team = player_match_team_label(player)
        team_kills[team] += php_int(player.get("kills"))

    rows = []
    for player in players:
        kills = php_int(player.get("kills"))
        deaths = php_int(player.get("deaths"))
        assists = php_int(player.get("assists"))
        last_hits = php_int(player.get("last_hits"))
        denies = php_int(player.get("denies"))
        gpm = php_int(player.get("gold_per_min"))
        xpm = php_int(player.get("xp_per_min"))
        level = php_int(player.get("level"))
        hero_damage = php_int(player.get("hero_damage"))
        hero_healing = php_int(player.get("hero_healing"))
        tower_damage = php_int(player.get("tower_damage"))
        net_worth = php_int(_qv(player.get("net_worth"), _qv(player.get("total_gold"), 0)))
        team = player_match_team_label(player)
        kp = ((kills + assists) / team_kills[team]) * 100 if team_kills[team] > 0 else 0
        kda = (kills + assists) / max(1, deaths)
        fight_score = hero_damage + hero_healing + tower_damage
        farm_score = gpm + xpm + (last_hits * 2) + denies
        rows.append({"player": player, "kills": kills, "deaths": deaths, "assists": assists,
                     "last_hits": last_hits, "denies": denies, "gpm": gpm, "xpm": xpm,
                     "level": level, "hero_damage": hero_damage, "hero_healing": hero_healing,
                     "tower_damage": tower_damage, "net_worth": net_worth, "team": team,
                     "kp": kp, "kda": kda, "fight_score": fight_score, "farm_score": farm_score})

    rows.sort(key=lambda row: -row["fight_score"])
    best_damage = max([1] + [row["hero_damage"] for row in rows])
    best_farm = max([1] + [row["farm_score"] for row in rows])
    out('    <table class="overview-table sortable-table advanced-stats-table" id="' + e(table_id) + '">\n')
    out('        <thead>\n            <tr>\n'
        '                <th>Игрок</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="text">Команда</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number" title="Убийства / смерти / помощи">K/D/A</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number" title="(kills + assists) / deaths">KDA</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number" title="Участие в убийствах команды">KP</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number">LH/DN</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number">GPM/XPM</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number">Ур.</th>\n'
        '                <th data-sortable="1" data-type="number">Боевой вклад</th>\n'
        '                <th data-sortable="1" data-type="number">Фарм-индекс</th>\n'
        '                <th class="col-center" data-sortable="1" data-type="number">Net worth</th>\n'
        '            </tr>\n        </thead>\n        <tbody>\n        ')
    for row in rows:
        player = row["player"]
        damage_pct = max(2, php_int(php_round(row["hero_damage"] / best_damage * 100)))
        farm_pct = max(2, php_int(php_round(row["farm_score"] / best_farm * 100)))
        out('                                <tr>\n                    ')
        render_player_match_cells(player, heroes)
        team = row["team"]
        out('                    <td class="col-center ' + e(player_match_team_class(player)) + '" data-sort="' + e(team) + '">' + e(team) + "</td>\n")

        out('                <td class="col-center" data-sort="' + str(row["kills"]) + '">' + e(str(row["kills"]) + "/" + str(row["deaths"]) + "/" + str(row["assists"])) + "</td>\n")
        kda = number_format(row["kda"], 2)
        out('                <td class="col-center" data-sort="' + e(kda) + '">' + e(kda) + "</td>\n")
        kp_sort = number_format(row["kp"], 1)
        out('                <td class="col-center" data-sort="' + e(kp_sort) + '">' + e(number_format(row["kp"])) + "%</td>\n")
        out('                <td class="col-center" data-sort="' + str(row["last_hits"]) + '">' + e(str(row["last_hits"]) + "/" + str(row["denies"])) + "</td>\n")
        out('                <td class="col-center" data-sort="' + str(row["gpm"]) + '">' + e(str(row["gpm"]) + "/" + str(row["xpm"])) + "</td>\n")
        out('                <td class="col-center" data-sort="' + str(row["level"]) + '">' + e(str(row["level"])) + "</td>\n")
        out('                <td data-sort="' + str(row["fight_score"]) + '">\n'
            '                    <div class="stats-bar-line" title="Урон: ' + e(_number_format_commas(row["hero_damage"])) + " · лечение: " + e(_number_format_commas(row["hero_healing"])) + " · строения: " + e(_number_format_commas(row["tower_damage"])) + '">\n'
            '                        <span>' + e(format_stat(row["hero_damage"])) + '</span>\n'
            '                        <i style="width: ' + str(damage_pct) + '%"></i>\n'
            '                    </div>\n                </td>\n')
        out('                <td data-sort="' + str(row["farm_score"]) + '">\n'
            '                    <div class="stats-bar-line farm" title="GPM ' + e(str(row["gpm"])) + " · XPM " + e(str(row["xpm"])) + " · LH " + e(str(row["last_hits"])) + " · DN " + e(str(row["denies"])) + '">\n'
            '                        <span>' + e(str(row["farm_score"])) + '</span>\n'
            '                        <i style="width: ' + str(farm_pct) + '%"></i>\n'
            '                    </div>\n                </td>\n')
        out('                <td class="col-center col-gold" data-sort="' + str(row["net_worth"]) + '">' + e(format_stat(row["net_worth"])) + "</td>\n")
        out("            </tr>\n        ")
    out("        </tbody>\n    </table>\n    ")
    render_stats_sort_script(table_id)


def render_stats_sort_script(table_id: str) -> None:
    out('    <script>\n'
        '    (function () {\n'
        '        var table = document.getElementById(' + json_encode_u(table_id) + ');\n'
        '        if (!table) { return; }\n'
        "        var tbody = table.querySelector('tbody');\n"
        '        if (!tbody) { return; }\n'
        "        var headers = table.querySelectorAll('thead th[data-sortable]');\n"
        '        Array.prototype.forEach.call(headers, function (th) {\n'
        "            th.style.cursor = 'pointer';\n"
        "            th.title = (th.title ? th.title + ' · ' : '') + 'Нажмите для сортировки';\n"
        "            th.addEventListener('click', function () {\n"
        '                var colIndex = th.cellIndex;\n'
        "                var type = th.getAttribute('data-type') || 'text';\n"
        "                var asc = th.getAttribute('data-sort-dir') !== 'asc';\n"
        '                Array.prototype.forEach.call(headers, function (h) {\n'
        "                    if (h !== th) { h.removeAttribute('data-sort-dir'); }\n"
        '                });\n'
        "                th.setAttribute('data-sort-dir', asc ? 'asc' : 'desc');\n"
        "                var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr'));\n"
        '                rows.sort(function (a, b) {\n'
        '                    var ca = a.cells[colIndex];\n'
        '                    var cb = b.cells[colIndex];\n'
        "                    var va = ca ? (ca.getAttribute('data-sort') !== null ? ca.getAttribute('data-sort') : ca.textContent) : '';\n"
        "                    var vb = cb ? (cb.getAttribute('data-sort') !== null ? cb.getAttribute('data-sort') : cb.textContent) : '';\n"
        "                    if (type === 'number') {\n"
        '                        var na = parseFloat(va);\n'
        '                        var nb = parseFloat(vb);\n'
        '                        if (isNaN(na)) { na = 0; }\n'
        '                        if (isNaN(nb)) { nb = 0; }\n'
        '                        return asc ? na - nb : nb - na;\n'
        '                    }\n'
        '                    va = String(va).toLowerCase();\n'
        '                    vb = String(vb).toLowerCase();\n'
        '                    if (va < vb) { return asc ? -1 : 1; }\n'
        '                    if (va > vb) { return asc ? 1 : -1; }\n'
        '                    return 0;\n'
        '                });\n'
        '                rows.forEach(function (r) { tbody.appendChild(r); });\n'
        '            });\n'
        '        });\n'
        '    })();\n'
        '    </script>\n'
        '    ')
