"""Port of src/components/overview.php (match overview team tables, items, draft).

Rendered through out() exactly like PHP echoes; the emitted HTML is byte-identical
to the PHP templates (modulo PHP template line endings, normalized to \\n).
"""

from __future__ import annotations

from ..core import out
from ..helpers import (
    e,
    format_stat,
    get_hero_img,
    get_item_img,
    get_item_title,
    get_rank_title,
    number_format,
    php_empty,
    php_int,
    php_str,
    player_url,
)


def _number_format_builtin(value, decimals: int = 0) -> str:
    """PHP `number_format($value)` (1-arg form): thousands separators ',' are kept."""
    text = number_format(value, decimals)
    negative = text.startswith("-")
    if negative:
        text = text[1:]
    integer, _, fraction = text.partition(".")
    grouped = ""
    while len(integer) > 3:
        grouped = "," + integer[-3:] + grouped
        integer = integer[:-3]
    result = integer + grouped
    if fraction != "":
        result = result + "." + fraction
    return ("-" + result) if negative else result


def _int_or_zero(mapping: dict, key: str) -> int:
    value = mapping.get(key)
    if value is None:
        value = 0
    return php_int(value)


def _value_or_zero(mapping: dict, key: str):
    # PHP `$mapping[$key] ?? 0` — no cast, echoed raw through e().
    value = mapping.get(key)
    if value is None:
        value = 0
    return value


def render_team_overview(
    team_name: str,
    team_class: str,
    players: list,
    is_winner: bool,
    heroes: dict,
    items_by_id: dict,
) -> None:
    out(
        '    <div class="team-header">\n'
        "        <div>\n"
        '            <span class="team-title ' + e(team_class) + '">' + e(team_name) + "</span>\n"
        '            <span class="team-subtitle"> - Обзор</span>\n'
        "        </div>\n"
        "        "
    )
    if is_winner:
        out('            <span class="winner-label">Победитель</span>\n')
    out(
        "            </div>\n"
        "\n"
        '    <table class="overview-table">\n'
        "        "
    )
    render_overview_table_head()
    out("        <tbody>\n            ")
    render_player_rows(players, heroes, items_by_id)
    out("            ")
    render_totals_row(players)
    out("        </tbody>\n    </table>\n    ")


def render_overview_table_head() -> None:
    out(
        '    <thead>\n'
        "        <tr>\n"
        '            <th class="player-column" title="Имя игрока, его числовой ранг и иконка героя">Игрок</th>\n'
        '            <th class="col-center level-column" title="Уровень героя">Ур.</th>\n'
        '            <th class="col-center small-column" title="Убийства (Kills)">У</th>\n'
        '            <th class="col-center small-column" title="Смерти (Deaths)">С</th>\n'
        '            <th class="col-center small-column" title="Помощь (Assists)">П</th>\n'
        '            <th class="col-center creeps-column" title="Добитые крипы / Набитые союзные крипы (Last Hits / Denies)">ДК / НО</th>\n'
        '            <th class="col-center gold-column" title="Общая ценность игрока (Net Worth)">Общая Ценность</th>\n'
        '            <th class="col-center rate-column" title="Заработанное золото в минуту (GPM) / Опыт в минуту (XPM)">З/М / О/М</th>\n'
        '            <th class="col-center stat-column" title="Урон по вражеским героям (Hero Damage)">Урон</th>\n'
        '            <th class="col-center stat-column" title="Урон по вражеским постройкам (Tower Damage)">Пстр</th>\n'
        '            <th class="col-center stat-column" title="Лечение союзных героев (Hero Healing)">Леч</th>\n'
        '            <th title="Предметы в инвентаре игрока">Предметы</th>\n'
        '            <th class="col-center effects-column" title="Наличие Aghanim Scepter и Aghanim Shard">Эффекты</th>\n'
        "        </tr>\n"
        "    </thead>\n"
        "    "
    )


def render_player_rows(players: list, heroes: dict, items_by_id: dict) -> None:
    for player in players:
        stats = get_player_stats(player)
        player_name_value = player.get("personaname")
        if player_name_value is None:
            player_name_value = player.get("name")
        if player_name_value is None:
            player_name_value = "Аноним"
        player_name = php_str(player_name_value)
        hero_img = get_hero_img(php_int(player.get("hero_id")), heroes)
        out(
            "        <tr>\n"
            "            <td>\n"
            '                <div class="player-cell">\n'
            "                    "
        )
        if hero_img:
            out(
                '                        <img class="hero-img" src="'
                + e(hero_img)
                + '" alt="">\n'
            )
        else:
            out(
                '                        <span class="missing-asset">Нет героя #'
                + e(_value_or_zero(player, "hero_id"))
                + "</span>\n"
            )
        out('                                        <div class="player-info">\n                        ')
        if not php_empty(player.get("account_id")):
            out(
                "                            <a class=\"player-name\" href=\""
                + e(player_url(player["account_id"]))
                + '">'
                + e(player_name)
                + "</a>\n"
                "                    "
            )
        else:
            out(
                '                            <span class="player-name">'
                + e(player_name)
                + "</span>\n"
                "                    "
            )
        out(
            '                            <span class="player-rank">'
            + e(get_rank_title(_int_or_zero(player, "rank_tier")))
            + "</span>\n"
            "                    </div>\n"
            "                </div>\n"
            "            </td>\n"
            '            <td class="col-center">' + e(_value_or_zero(player, "level")) + "</td>\n"
            '            <td class="col-center col-kills">' + e(stats["kills"]) + "</td>\n"
            '            <td class="col-center col-deaths">' + e(stats["deaths"]) + "</td>\n"
            '            <td class="col-center col-assists">' + e(stats["assists"]) + "</td>\n"
        )
        out(
            '            <td class="col-center" title="Добито: '
            + e(stats["last_hits"])
            + ", Денаев: "
            + e(stats["denies"])
            + '">'
            + e(stats["last_hits"])
            + "/"
            + e(stats["denies"])
            + "</td>\n"
        )
        out(
            '            <td class="col-center col-gold" title="Точное значение: '
            + e(_number_format_builtin(stats["total_gold"]))
            + '">'
            + e(format_stat(stats["total_gold"]))
            + "</td>\n"
        )
        out(
            '            <td class="col-center" title="Золота в минуту: '
            + e(stats["gold_per_min"])
            + " / Опыта в минуту: "
            + e(stats["xp_per_min"])
            + '">'
            + e(stats["gold_per_min"])
            + " / "
            + e(stats["xp_per_min"])
            + "</td>\n"
        )
        out(
            '            <td class="col-center" title="Точное значение: '
            + e(_number_format_builtin(stats["hero_damage"]))
            + '">'
            + e(format_stat(stats["hero_damage"]))
            + "</td>\n"
            '            <td class="col-center" title="Точное значение: '
            + e(_number_format_builtin(stats["tower_damage"]))
            + '">'
            + e(format_stat(stats["tower_damage"]))
            + "</td>\n"
            '            <td class="col-center" title="Точное значение: '
            + e(_number_format_builtin(stats["hero_healing"]))
            + '">'
            + e(format_stat(stats["hero_healing"]))
            + "</td>\n"
        )
        out("            <td>")
        render_items_cell(player, items_by_id)
        out(
            "</td>\n"
            '            <td class="col-center">\n'
            "                "
        )
        render_overview_aghanim_effect_icon(
            108, not php_empty(player.get("aghanims_scepter")), "Aghanim Scepter", items_by_id
        )
        out("                        ")
        render_overview_aghanim_effect_icon(
            609, not php_empty(player.get("aghanims_shard")), "Aghanim Shard", items_by_id
        )
        out(
            "\n"
            "                </td>\n"
            "        </tr>\n"
            "        "
        )


def render_overview_aghanim_effect_icon(
    item_id: int, active: bool, fallback_title: str, items_by_id: dict
) -> None:
    img = get_item_img(item_id, items_by_id)
    title = get_item_title(item_id, items_by_id)
    if title == "Пустой слот" or title.startswith("Неизвестный предмет"):
        title = fallback_title
    state = "Активен" if active else "Отсутствует"
    out(
        '    <span class="aghanim-effect '
        + ("active" if active else "inactive")
        + '" title="'
        + e(title + " — " + state)
        + '">\n'
        "                    "
    )
    if img:
        out('<img src="' + e(img) + '" alt="' + e(title) + '">\n')
    else:
        out('<span class="missing-item">?</span>\n')
    out("            </span>\n")


def render_items_cell(player: dict, items_by_id: dict) -> None:
    out('    <div class="items-cell">\n')
    for i in range(6):
        item_id = _int_or_zero(player, "item_" + str(i))
        img_src = get_item_img(item_id, items_by_id)
        item_title = get_item_title(item_id, items_by_id)
        out('                                <div class="item-slot" title="' + e(item_title) + '">\n')
        if img_src:
            out(
                '                                    <img src="' + e(img_src) + '" alt="' + e(item_title) + '">\n'
            )
        elif item_id > 0:
            out('                                    <span class="missing-item">!</span>\n')
        out("                            </div>\n")
    out(
        "        \n"
        "        "
    )
    neutral_id = _int_or_zero(player, "item_neutral")
    neutral_src = get_item_img(neutral_id, items_by_id)
    neutral_title = get_item_title(neutral_id, items_by_id)
    out(
        '        <div class="item-neutral" title="Нейтральный предмет: '
        + e(neutral_title)
        + '">\n'
        "            "
    )
    if neutral_src:
        out(
            '                <img src="'
            + e(neutral_src)
            + '" alt="'
            + e(neutral_title)
            + '">\n'
        )
    elif neutral_id > 0:
        out('                <span class="missing-item">!</span>\n')
    out(
        "                    </div>\n"
        "    </div>\n"
        "    "
    )


def render_totals_row(players: list) -> None:
    totals = {
        "kills": 0,
        "deaths": 0,
        "assists": 0,
        "last_hits": 0,
        "denies": 0,
        "total_gold": 0,
        "gold_per_min": 0,
        "xp_per_min": 0,
        "hero_damage": 0,
        "tower_damage": 0,
        "hero_healing": 0,
    }
    for player in players:
        stats = get_player_stats(player)
        for key in totals:
            totals[key] += stats[key]
    out(
        '    <tr class="totals-row">\n'
        "        <td>Всего</td>\n"
        '        <td class="col-center">-</td>\n'
        '        <td class="col-center">' + e(totals["kills"]) + "</td>\n"
        '        <td class="col-center">' + e(totals["deaths"]) + "</td>\n"
        '        <td class="col-center">' + e(totals["assists"]) + "</td>\n"
        '        <td class="col-center" title="Суммарно крипов (убито/добыто)">'
        + e(totals["last_hits"])
        + "/"
        + e(totals["denies"])
        + "</td>\n"
        '        <td class="col-center col-gold" title="Суммарная ценность команды: '
        + e(_number_format_builtin(totals["total_gold"]))
        + '">'
        + e(format_stat(totals["total_gold"]))
        + "</td>\n"
        '        <td class="col-center" title="Суммарные GPM / XPM команды">'
        + e(format_stat(totals["gold_per_min"]))
        + " / "
        + e(format_stat(totals["xp_per_min"]))
        + "</td>\n"
        '        <td class="col-center" title="Суммарный урон по героям: '
        + e(_number_format_builtin(totals["hero_damage"]))
        + '">'
        + e(format_stat(totals["hero_damage"]))
        + "</td>\n"
        '        <td class="col-center" title="Суммарный урон по постройкам: '
        + e(_number_format_builtin(totals["tower_damage"]))
        + '">'
        + e(format_stat(totals["tower_damage"]))
        + "</td>\n"
        '        <td class="col-center" title="Суммарное лечение: '
        + e(_number_format_builtin(totals["hero_healing"]))
        + '">'
        + e(format_stat(totals["hero_healing"]))
        + "</td>\n"
        '        <td colspan="2"></td>\n'
        "    </tr>\n"
        "    "
    )


def render_draft(title: str, team_class: str, picks: list, bans: list, heroes: dict) -> None:
    if picks == [] and bans == []:
        return
    out(
        '    <div class="draft-container-single">\n'
        '        <div class="draft-team-header ' + e(team_class) + '">' + e(title) + "</div>\n"
        "        "
    )
    render_draft_row("Пики:", "pick", picks, heroes)
    out("        ")
    render_draft_row("Баны:", "ban", bans, heroes)
    out("    </div>\n    ")


def render_draft_row(label: str, type: str, entries: list, heroes: dict) -> None:
    out('    <div class="draft-row">\n')
    out('        <div class="draft-row-label">' + e(label) + "</div>\n")
    out('        <div class="pb-list">\n')
    out("            ")
    for entry in entries:
        img_src = get_hero_img(php_int(entry.get("hero_id")), heroes)
        out(
            "                <div class=\"pb-item "
            + e(type)
            + '" title="'
            + e(php_str(entry.get("order_label")) + " - " + php_str(entry.get("hero_name")))
            + '">\n'
            "                    "
        )
        if img_src:
            out('                        <img src="' + e(img_src) + '" alt="">\n')
        else:
            out('                        <span class="missing-item">!</span>\n')
        out(
            '                    <div class="pb-badge">'
            + e(entry.get("order_label"))
            + "</div>\n"
            "                </div>\n"
            "            "
        )
    out("        </div>\n    </div>\n    ")


def _entry_int(entry: dict, key: str) -> int:
    value = entry.get(key)
    if value is None:
        value = 0
    return php_int(value)


def get_player_stats(player: dict) -> dict:
    return {
        "kills": _int_or_zero(player, "kills"),
        "deaths": _int_or_zero(player, "deaths"),
        "assists": _int_or_zero(player, "assists"),
        "last_hits": _int_or_zero(player, "last_hits"),
        "denies": _int_or_zero(player, "denies"),
        "total_gold": _int_or_zero(player, "total_gold"),
        "gold_per_min": _int_or_zero(player, "gold_per_min"),
        "xp_per_min": _int_or_zero(player, "xp_per_min"),
        "hero_damage": _int_or_zero(player, "hero_damage"),
        "tower_damage": _int_or_zero(player, "tower_damage"),
        "hero_healing": _int_or_zero(player, "hero_healing"),
    }
