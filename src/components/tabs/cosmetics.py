"""Port of the match cosmetics/equipment tab."""

from __future__ import annotations

from ...core import out
from ...helpers import e, php_str
from ..match_tabs import render_match_tab_empty, render_player_match_cells


def render_cosmetics_match_tab(players: list, heroes: dict) -> None:
    rows = []
    for player in players:
        cosmetics = player.get("cosmetics") if isinstance(player, dict) else None
        if not isinstance(cosmetics, (list, dict)):
            cosmetics = []
        if cosmetics != []:
            rows.append([player, cosmetics])

    if rows == []:
        render_match_tab_empty("Данные о косметических предметах не пришли из API.")
        return

    rows = sorted(rows, key=lambda row: -len(row[1]))
    out('    <table class="overview-table">\n')
    out('        <thead><tr><th>Игрок</th><th class="col-center">Предметов</th><th>Снаряжение</th></tr></thead>\n')
    out("        <tbody>\n        ")
    for player, cosmetics in rows:
        out("            <tr>\n                ")
        render_player_match_cells(player, heroes)
        out('<td class="col-center">' + e(php_str(len(cosmetics))) + "</td>\n")
        out("                <td>" + e(cosmetics_names_summary(cosmetics)) + "</td>\n")
        out("            </tr>\n        ")
    out("        </tbody>\n    </table>\n    ")


def cosmetics_names_summary(cosmetics: list | dict) -> str:
    names = []
    values = cosmetics.values() if isinstance(cosmetics, dict) else cosmetics
    for item in values:
        if isinstance(item, dict):
            name_value = item.get("name")
            if name_value is None:
                name_value = item.get("name_english_loc")
            if name_value is None:
                name_value = item.get("item_id")
            if name_value is None:
                name_value = ""
            name = php_str(name_value)
        else:
            name = php_str(item)
        if name != "":
            names.append(name)

    if names == []:
        return "—"
    shown = names[:12]
    return ", ".join(shown) + (" …" if len(names) > 12 else "")
