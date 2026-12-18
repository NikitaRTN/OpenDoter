"""Port of the match ability build tab."""

from __future__ import annotations

import re

from ...core import out
from ...helpers import (
    e,
    get_ability_img,
    get_ability_name,
    get_hero_img,
    get_hero_name,
    is_talent_ability,
    php_empty,
    php_int,
    php_str,
    player_url,
)
from ..match_tabs import player_match_team_label, render_match_tab_empty


def _is_numeric(value) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        return re.fullmatch(r"[+-]?(?:(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", value.strip()) is not None
    return False


def _array_values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    if value is None:
        return []
    return [value]


def render_abilities_match_tab(players: list, heroes: dict, abilities: list | dict = [], ability_ids: list | dict = []) -> None:
    has_any = False
    for player in players:
        upgrades = player.get("ability_upgrades_arr") if isinstance(player, dict) else None
        if not php_empty(upgrades) and isinstance(upgrades, (list, dict)):
            has_any = True
            break

    if not has_any:
        render_match_tab_empty("В ответе API нет подробной прокачки способностей для этого матча.")
        return

    constants_ok = abilities != [] and ability_ids != []
    out('    <div class="ability-build-wrap">\n        ')
    if not constants_ok:
        out('<div class="ability-note">Константы способностей недоступны — показаны числовые ID. Запустите локальный API с /constants/abilities, чтобы увидеть иконки.</div>')
    out("        ")
    for player in players:
        if not isinstance(player, dict):
            player = {}
        ups = [value for value in _array_values(player.get("ability_upgrades_arr")) if _is_numeric(value)]
        if ups == []:
            out("            ")
            continue
        hero_img = get_hero_img(php_int(player.get("hero_id")), heroes)
        player_name_value = player.get("personaname")
        if player_name_value is None:
            player_name_value = player.get("name")
        if player_name_value is None:
            player_name_value = "Аноним"
        player_name = php_str(player_name_value)
        out('            <div class="ability-build-card">\n')
        out('                <div class="ability-build-hero">\n')
        if hero_img:
            out('                    <img class="hero-img" src="' + e(hero_img) + '" alt="">\n')
        out('                    <div class="ability-build-meta">\n')
        if not php_empty(player.get("account_id")):
            out('                        <a class="player-name" href="' + e(player_url(player["account_id"])) + '">' + e(player_name) + "</a>\n")
        else:
            out('                        <span class="player-name">' + e(player_name) + "</span>\n")
        out('                        <span class="ability-build-sub">' + e(get_hero_name(php_int(player.get("hero_id")), heroes)) + " · " + e(player_match_team_label(player)) + "</span>\n")
        out('                    </div>\n                </div>\n')
        out('                <div class="ability-build-track">\n')
        for i, raw_aid in enumerate(ups):
            aid = php_int(raw_aid)
            level = i + 1
            img = get_ability_img(aid, abilities, ability_ids) if constants_ok else None
            is_talent = is_talent_ability(aid, abilities, ability_ids) if constants_ok else False
            aname = get_ability_name(aid, abilities, ability_ids) if constants_ok else "Способность #" + str(aid)
            cell_class = "ability-cell" + (" talent" if is_talent else "")
            out('                    <div class="' + cell_class + '" title="Уровень ' + str(level) + ": " + e(aname) + '">\n')
            out('                        <span class="ability-level">' + str(level) + "</span>\n")
            if img:
                out('                        <img class="ability-icon" src="' + e(img) + '" alt="" loading="lazy">\n')
            elif is_talent:
                out('                        <span class="ability-talent">★</span>\n')
            else:
                out('                        <span class="ability-fallback">' + e(php_str(aid)) + "</span>\n")
            out("                    </div>\n")
        out('                </div>\n            </div>\n            ')
    out('    </div>\n    ')
