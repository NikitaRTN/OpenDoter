"""Port of the match actions/APM tab."""

from __future__ import annotations

from ...core import out
from ...helpers import e, format_stat, php_float, php_int, php_round, php_str
from ..match_tabs import render_match_tab_empty, render_player_match_cells


def action_category_groups() -> dict:
    return {
        "move": {"label": "Передвижение", "ids": [1, 2, 3, 10, 21, 28, 29, 33]},
        "ability": {"label": "Способности", "ids": [5, 6, 7, 8, 9, 11, 20, 26, 27]},
        "item": {"label": "Предметы", "ids": [12, 13, 14, 15, 16, 17, 18, 19, 25, 32]},
        "attack": {"label": "Атака", "ids": [4]},
        "other": {"label": "Прочее", "ids": [22, 23, 24, 30, 31]},
    }


def render_actions_match_tab(players: list, heroes: dict, duration_seconds: int) -> None:
    groups = action_category_groups()
    id_to_group = {}
    for gkey, group in groups.items():
        for action_id in group["ids"]:
            id_to_group[action_id] = gkey
    minutes = max(1.0, php_int(duration_seconds) / 60)

    rows = []
    has_actions = False
    for player in players:
        if not isinstance(player, dict):
            continue
        actions = player.get("actions")
        if not isinstance(actions, (list, dict)):
            actions = {}
        if isinstance(actions, list):
            actions = dict(enumerate(actions))
        cat = {"move": 0, "ability": 0, "item": 0, "attack": 0, "other": 0}
        total = 0
        for action_id, count in actions.items():
            count = php_int(count)
            total += count
            gkey = id_to_group.get(php_int(action_id), "other")
            cat[gkey] += count
        if total > 0:
            has_actions = True
        if total > 0:
            apm = php_int(php_round(total / minutes))
        else:
            apm = php_int(php_round(php_float(player.get("actions_per_min"))))
        rows.append({"player": player, "apm": apm, "total": total, "cat": cat})

    if rows == []:
        render_match_tab_empty("Данные о действиях недоступны.")
        return

    if not has_actions:
        any_apm = False
        for row in rows:
            if row["apm"] > 0:
                any_apm = True
                break
        if not any_apm:
            render_match_tab_empty("Детальные данные о действиях доступны только для разобранных матчей.")
            return

    rows = sorted(rows, key=lambda row: -row["apm"])
    detailed = has_actions
    out('    <p class="mb-3 text-sm text-muted">APM — среднее число действий в минуту.')
    if detailed:
        out(" Ниже — из чего складывается активность игрока.")
    out("</p>\n    <table class=\"overview-table\">\n")
    out("        <thead>\n            <tr>\n")
    out("                <th>Игрок</th>\n                <th class=\"col-center\">APM</th>\n")
    if detailed:
        out(
            '                                    <th class="col-center">Передвижение</th>\n'
            '                    <th class="col-center">Способности</th>\n'
            '                    <th class="col-center">Предметы</th>\n'
            '                    <th class="col-center">Атака</th>\n'
            '                    <th class="col-center">Прочее</th>\n'
            '                    <th class="col-center">Всего</th>\n'
        )
    out("                            </tr>\n        </thead>\n        <tbody>\n        ")
    for row in rows:
        out("            <tr>\n                ")
        render_player_match_cells(row["player"], heroes)
        out('                <td class="col-center"><strong>' + e(php_str(row["apm"])) + "</strong></td>\n")
        if detailed:
            for index, key in enumerate(("move", "ability", "item", "attack", "other")):
                indent = '                                    ' if index == 0 else '                    '
                out(indent + '<td class="col-center">' + e(format_stat(row["cat"][key])) + "</td>\n")
            out('                    <td class="col-center">' + e(format_stat(row["total"])) + "</td>\n")
        out("                            </tr>\n        ")
    out("        </tbody>\n    </table>\n    ")
