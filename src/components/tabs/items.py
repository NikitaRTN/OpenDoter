"""Port of the match inventory and purchase timeline tabs."""

from __future__ import annotations

from ...core import out
from ...helpers import e, get_hero_img, get_item_img, get_item_title, php_empty, php_int, php_str
from ..match_tabs import (
    format_match_tab_time,
    match_tab_title,
    player_match_team_class,
    player_match_team_label,
    render_match_tab_empty,
    render_match_tab_section,
    render_player_match_cells,
)


def _array_values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def _ucwords(text: str) -> str:
    result = []
    capitalize_next = True
    for char in text:
        result.append(char.upper() if capitalize_next and char.isalpha() else char)
        capitalize_next = char.isspace()
    return "".join(result)


def items_name_to_id(items_by_id: dict) -> dict:
    mapping = {}
    for item_id, item in items_by_id.items():
        if not isinstance(item, dict):
            continue
        name = php_str(item.get("name") if item.get("name") is not None else "")
        if name == "":
            continue
        mapping[name] = php_int(item_id)
        mapping[name.replace("item_", "")] = php_int(item_id)
    return mapping


def match_has_purchase_log(players: list) -> bool:
    for player in players:
        purchase_log = player.get("purchase_log") if isinstance(player, dict) else None
        if purchase_log and isinstance(purchase_log, (list, dict)):
            return True
    return False


def render_items_tab(radiant_players: list, dire_players: list, heroes: dict, items_by_id: dict) -> None:
    players = list(radiant_players) + list(dire_players)

    def inventory_body():
        render_items_inventory_table(players, heroes, items_by_id)

    render_match_tab_section(match_tab_title("items"), "инвентарь, бэкпак и эффекты", inventory_body)

    if match_has_purchase_log(players):
        name_to_id = items_name_to_id(items_by_id)

        def purchase_body():
            for player in players:
                render_purchase_timeline(player, heroes, items_by_id, name_to_id)

        render_match_tab_section("Сборка", "тайминги покупок — порядок и время", purchase_body)
    else:
        def empty_purchase_body():
            render_match_tab_empty("Тайминги покупок недоступны: матч не распарсен.")

        render_match_tab_section("Сборка", "тайминги покупок", empty_purchase_body)


def render_items_inventory_table(players: list, heroes: dict, items_by_id: dict) -> None:
    out('    <table class="overview-table">\n')
    out('        <thead><tr>\n            <th>Игрок</th>\n            <th class="col-center">Команда</th>\n            <th>Инвентарь</th>\n            <th>Бэкпак</th>\n            <th class="col-center">Нейтр.</th>\n            <th class="col-center">Aghanim</th>\n        </tr></thead>\n')
    out("        <tbody>\n        ")
    for player in players:
        out("            <tr>\n                ")
        render_player_match_cells(player, heroes)
        out('                    <td class="col-center ' + e(player_match_team_class(player)) + '">' + e(player_match_team_label(player)) + "</td>\n")
        out("                <td>")
        render_item_icons_row(player, items_by_id, ["item_0", "item_1", "item_2", "item_3", "item_4", "item_5"])
        out("</td>\n                <td>")
        render_item_icons_row(player, items_by_id, ["backpack_0", "backpack_1", "backpack_2"])
        out('</td>\n                <td class="col-center">')
        render_single_item_icon(php_int(player.get("item_neutral")), items_by_id)
        out('</td>\n                <td class="col-center">')
        render_aghanim_badges(player, items_by_id)
        out("</td>\n            </tr>\n        ")
    out("        </tbody>\n    </table>\n    ")


def render_item_icons_row(player: dict, items_by_id: dict, slots: list) -> None:
    out('<div class="items-cell">')
    for slot in slots:
        render_single_item_icon(php_int(player.get(slot)), items_by_id)
    out("</div>")


def render_single_item_icon(item_id: int, items_by_id: dict) -> None:
    img = get_item_img(item_id, items_by_id)
    title = get_item_title(item_id, items_by_id)
    out('    <div class="item-slot" title="' + e(title) + '">\n        ')
    if img:
        out('                    <img src="' + e(img) + '" alt="' + e(title) + '">')
    elif item_id > 0:
        out('                    <span class="missing-item">!</span>')
    out("\n            </div>\n        ")


def render_aghanim_badges(player: dict, items_by_id: dict) -> None:
    render_aghanim_effect_icon(108, not php_empty(player.get("aghanims_scepter")), "Aghanim Scepter", items_by_id)
    render_aghanim_effect_icon(609, not php_empty(player.get("aghanims_shard")), "Aghanim Shard", items_by_id)


def render_aghanim_effect_icon(item_id: int, active: bool, fallback_title: str, items_by_id: dict) -> None:
    img = get_item_img(item_id, items_by_id)
    title = get_item_title(item_id, items_by_id)
    if title == "Пустой слот" or title.startswith("Неизвестный предмет"):
        title = fallback_title
    state = "Активен" if active else "Отсутствует"
    out('    <span class="aghanim-effect ' + ("active" if active else "inactive") + '" title="' + e(title + " — " + state) + '">\n        ')
    if img:
        out('                    <img src="' + e(img) + '" alt="' + e(title) + '">')
    else:
        out('                    <span class="missing-item">?</span>')
    out("\n            </span>\n        ")


def render_purchase_timeline(player: dict, heroes: dict, items_by_id: dict, name_to_id: dict) -> None:
    purchase_log = player.get("purchase_log")
    log = _array_values(purchase_log) if purchase_log and isinstance(purchase_log, (list, dict)) else []
    log = sorted(log, key=lambda entry: php_int(entry.get("time")) if isinstance(entry, dict) else 0)
    hero_img = get_hero_img(php_int(player.get("hero_id")), heroes)
    name_value = player.get("personaname")
    if name_value is None:
        name_value = player.get("name")
    if name_value is None:
        name_value = "Аноним"
    name = php_str(name_value)
    out('    <div class="build-row">\n        <div class="build-player">\n            ')
    if hero_img:
        out('<img class="hero-img" src="' + e(hero_img) + '" alt="">')
    out('            <span class="player-name ' + e(player_match_team_class(player)) + '">' + e(name) + "</span>\n        </div>\n        ")
    if log == []:
        out('<div class="build-empty">Нет данных о покупках</div>')
    else:
        out('            <div class="build-timeline">\n                ')
        for entry in log:
            if not isinstance(entry, dict):
                entry = {}
            key = php_str(entry.get("key") if entry.get("key") is not None else "")
            item_id_value = name_to_id.get(key)
            if item_id_value is None:
                item_id_value = name_to_id.get("item_" + key, 0)
            item_id = php_int(item_id_value)
            img = get_item_img(item_id, items_by_id)
            title = get_item_title(item_id, items_by_id) if item_id > 0 else _ucwords(key.replace("_", " "))
            time_label = format_match_tab_time(php_int(entry.get("time")))
            out('                    <div class="build-item" title="' + e(title + " — " + time_label) + '">\n                        ')
            if img:
                out('<img src="' + e(img) + '" alt="' + e(title) + '">')
            else:
                out('<span class="missing-item">?</span>')
            out('                        <span class="build-time">' + e(time_label) + "</span>\n                    </div>\n                ")
        out("            </div>\n        ")
    out("\n    </div>\n    ")


def render_items_match_tab(players: list, heroes: dict, items_by_id: dict) -> None:
    render_items_inventory_table(players, heroes, items_by_id)
