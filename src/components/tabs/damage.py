"""Port of the detailed match damage tab."""

from __future__ import annotations

import math
import re

from ...core import out
from ...helpers import e, format_stat, get_hero_img, get_hero_name, php_float, php_int
from ..match_tabs import (
    player_match_team_class,
    player_match_team_label,
    render_player_match_cells,
)


def _q(value, default):
    return value if value is not None else default


def _array(value):
    return isinstance(value, (list, dict))


def _values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def _number_format(value, decimals: int = 0, decimal_point: str = ".", thousands_separator: str = ",") -> str:
    number = php_float(value)
    # PHP number_format rounds half up (away from zero), then inserts grouping.
    scale = 10 ** decimals
    scaled = abs(number) * scale
    rounded_integer = math.floor(scaled + 0.5)
    text = f"{rounded_integer / scale:.{decimals}f}"
    integer, dot, fraction = text.partition(".")
    groups = []
    while integer:
        groups.insert(0, integer[-3:])
        integer = integer[:-3]
    rendered = thousands_separator.join(groups) if groups else "0"
    if decimals:
        rendered += decimal_point + fraction
    if number < 0 and rounded_integer != 0:
        rendered = "-" + rendered
    return rendered


def match_has_damage_breakdown(players: list) -> bool:
    for player in players:
        if isinstance(player, dict) and player.get("damage") and _array(player.get("damage")):
            return True
    return False


def player_hero_npc(player: dict, heroes: dict) -> str:
    hero_id = php_int(_q(player.get("hero_id"), 0))
    hero = heroes.get(hero_id, heroes.get(str(hero_id), {}))
    if not isinstance(hero, dict):
        hero = {}
    return str(_q(hero.get("name"), ""))


def damage_building_columns() -> list:
    return ["T1", "T2", "T3", "T4", "Казармы", "Крепость", "Рошан"]


def damage_building_category(key: str) -> str | None:
    if "fort" in key:
        return "Крепость"
    if "roshan" in key:
        return "Рошан"
    if "rax" in key:
        return "Казармы"
    match = re.search(r"tower(\d)", key)
    if match:
        return "T" + match.group(1)
    return None


def damage_building_title(column: str) -> str:
    return {
        "T1": "Башни 1-го уровня",
        "T2": "Башни 2-го уровня",
        "T3": "Башни 3-го уровня",
        "T4": "Башни 4-го уровня",
        "Казармы": "Казармы (ближние и дальние)",
        "Крепость": "Трон / Крепость",
        "Рошан": "Урон по Рошану",
    }.get(column, column)


def render_hero_damage_matrix(team_label: str, row_players: list, enemy_players: list, heroes: dict, field: str, tone: str) -> None:
    if row_players == [] or enemy_players == []:
        return
    maximum = 0
    for row_player in row_players:
        map_value = row_player.get(field)
        map_value = map_value if isinstance(map_value, dict) else {}
        for enemy_player in enemy_players:
            value = php_int(map_value.get(player_hero_npc(enemy_player, heroes)))
            if value > maximum:
                maximum = value
    maximum = max(1, maximum)
    team_class = player_match_team_class(row_players[0])
    out('    <div class="team-header"><span class="team-title ' + e(team_class) + '">' + e(team_label) + '</span></div>\n')
    out('    <div class="insight-table-scroll" role="region" aria-label="Матрица урона — ' + e(team_label) + '" tabindex="0"><table class="overview-table damage-matrix">\n')
    out('        <thead>\n            <tr>\n                <th class="player-column">Игрок</th>\n')
    for enemy_player in enemy_players:
        enemy_id = php_int(_q(enemy_player.get("hero_id"), 0))
        enemy_img = get_hero_img(enemy_id, heroes)
        enemy_name = get_hero_name(enemy_id, heroes)
        out('                    <th class="col-center dmg-hero-col" title="' + e(enemy_name) + '">\n                        ')
        if enemy_img:
            out('<img class="dmg-hero-icon" src="' + e(enemy_img) + '" alt=""><span class="dmg-hero-name">' + e(enemy_name) + '</span>')
        else:
            out(e(enemy_name))
        out("\n                    </th>\n")
    out('                <th class="col-center">Всего</th>\n            </tr>\n        </thead>\n        <tbody>\n        ')
    for row_player in row_players:
        map_value = row_player.get(field)
        map_value = map_value if isinstance(map_value, dict) else {}
        row_total = 0
        out("            <tr>\n                ")
        render_player_match_cells(row_player, heroes)
        for enemy_player in enemy_players:
            value = php_int(map_value.get(player_hero_npc(enemy_player, heroes)))
            row_total += value
            width = php_int(math.floor(value / maximum * 100 + 0.5))
            out('                <td class="col-center dmg-cell" title="' + e(_number_format(value)) + '">\n')
            out('                    <span class="dmg-val">' + e(_number_format(value, 0, ".", " ")) + '</span>\n')
            out('                    <span class="dmg-bar"><span class="dmg-bar-fill tone-' + e(tone) + '" style="width: ' + e(str(width)) + '%;"></span></span>\n')
            out("                </td>\n")
        row_total_text = _number_format(row_total, 0, ".", " ") if row_total > 0 else "0"
        out('                <td class="col-center" title="' + e(_number_format(row_total)) + '"><strong>' + e(row_total_text) + '</strong></td>\n')
        out("            </tr>\n        ")
    out("        </tbody>\n    </table></div>\n    ")


def render_building_damage_matrix(team_label: str, players: list, heroes: dict) -> None:
    if players == []:
        return
    columns = damage_building_columns()
    rows = []
    col_max = {column: 0 for column in columns}
    for player in players:
        damage_map = player.get("damage")
        damage_map = damage_map if isinstance(damage_map, dict) else {}
        agg = {column: 0 for column in columns}
        for key, amount in damage_map.items():
            category = damage_building_category(str(key))
            if category is not None and category in agg:
                agg[category] += php_int(amount)
        for column in columns:
            if agg[column] > col_max[column]:
                col_max[column] = agg[column]
        rows.append({"player": player, "agg": agg, "total": sum(agg.values())})
    rows.sort(key=lambda row: -row["total"])
    team_class = player_match_team_class(players[0])
    out('    <div class="damage-team-block ' + e(team_class) + '">\n')
    out('        <div class="team-header damage-team-header">\n            <span class="team-title ' + e(team_class) + '">' + e(team_label) + '</span>\n            <span class="team-subtitle">урон этой команды по строениям и целям</span>\n        </div>\n')
    out('        <div class="insight-table-scroll" role="region" aria-label="Урон по строениям" tabindex="0"><table class="overview-table damage-matrix damage-building-table">\n')
    out('            <thead>\n                <tr>\n                    <th class="player-column">Игрок</th>\n')
    for column in columns:
        out('                    <th class="col-center" title="' + e(damage_building_title(column)) + '">' + e(column) + '</th>')
    out('\n                    <th class="col-center">Всего</th>\n                </tr>\n            </thead>\n            <tbody>\n            ')
    for row in rows:
        out("                <tr>\n                    ")
        render_player_match_cells(row["player"], heroes)
        for column in columns:
            value = php_int(row["agg"][column])
            column_max = max(1, php_int(col_max[column]))
            width = php_int(math.floor(value / column_max * 100 + 0.5))
            out('                    <td class="col-center dmg-cell" title="' + e(_number_format(value)) + '">\n')
            out('                        <span class="dmg-val">' + e(_number_format(value, 0, ".", " ")) + '</span>\n')
            out('                        <span class="dmg-bar"><span class="dmg-bar-fill tone-building" style="width: ' + e(str(width)) + '%;"></span></span>\n')
            out("                    </td>\n")
        total = row["total"]
        total_text = format_stat(total) if total > 0 else "-"
        out('                    <td class="col-center" title="' + e(_number_format(total)) + '"><strong>' + e(total_text) + '</strong></td>\n')
        out("                </tr>\n            ")
    out("            </tbody>\n        </table></div>\n    </div>\n    ")


def damage_map_total(player: dict, field: str, opponents: list | None = None, heroes: dict = {}) -> int | None:
    if field not in player or not isinstance(player[field], (list, dict)):
        return None
    if opponents is None:
        values = player[field].values() if isinstance(player[field], dict) else player[field]
        return sum(php_int(value) for value in values)
    total = 0
    for enemy in opponents:
        if isinstance(player[field], dict):
            total += php_int(player[field].get(player_hero_npc(enemy, heroes)))
    return total


def damage_number(value: int | float | None) -> str:
    return "Нет данных" if value is None else _number_format(value, 0, ".", " ")


def damage_reduction_metrics(player: dict) -> dict | None:
    if _q(player.get("damage_reduction_source"), None) != "replay_team_damage_counters":
        return None
    pre = player.get("damage_received_pre_reduction")
    post = player.get("damage_received_post_reduction")
    if not _is_numeric(pre) or not _is_numeric(post):
        return None
    pre_float = php_float(pre)
    post_float = php_float(post)
    if not math.isfinite(pre_float) or not math.isfinite(post_float) or pre_float < 0 or post_float < 0:
        return None
    return {
        "pre": pre_float,
        "post": post_float,
        "prevented": pre_float - post_float,
        "pct": 100 * (1 - post_float / pre_float) if pre_float > 0 else None,
    }


def _is_numeric(value) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str) and value.strip() != "":
        try:
            float(value)
            return True
        except ValueError:
            return False
    return False


def damage_percent(value: float | None) -> str:
    return "Нет данных" if value is None else _number_format(value, 1, ",", " ") + " %"


def render_damage_summary_team(team: str, players: list, enemies: list, heroes: dict) -> None:
    rows = [{"player": player, "dealt": damage_map_total(player, "damage", enemies, heroes)} for player in players]
    rows.sort(key=lambda row: -(row["dealt"] if row["dealt"] is not None else -1))
    insight_class = "insight-radiant" if team == "Свет" else "insight-dire"
    out('    <section class="insight-team-panel">\n')
    out('        <div class="insight-section-heading"><h3 class="' + insight_class + '">' + e(team) + '</h3><span class="insight-muted">По нанесённому урону героям</span></div>\n')
    out('        <table class="damage-overview-table">\n')
    out('            <thead><tr><th rowspan="2" scope="col">Игрок</th><th colspan="2" scope="colgroup">Нанесённый урон</th><th colspan="2" scope="colgroup">Полученный урон</th><th rowspan="2" scope="col">Лечение</th></tr><tr><th scope="col">Герои</th><th scope="col">Строения</th><th scope="col">До уменьшения</th><th scope="col">Уменьшено, %</th></tr></thead>\n')
    out("            <tbody>\n            ")
    for row in rows:
        player = row["player"]
        native = damage_reduction_metrics(player)
        taken = native["pre"] if native is not None else None
        taken_heroes = damage_map_total(player, "damage_taken", enemies, heroes)
        buildings = php_int(player["tower_damage"]) if "tower_damage" in player and player["tower_damage"] is not None else None
        healing = php_int(player["hero_healing"]) if "hero_healing" in player and player["hero_healing"] is not None else None
        out("                <tr>\n                    ")
        render_player_match_cells(player, heroes)
        out('<td data-label="Нанесено героям" class="insight-number damage-dealt"><strong>' + e(damage_number(row["dealt"])) + '</strong></td>\n')
        out('<td data-label="Нанесено строениям" class="insight-number">' + e(damage_number(buildings)) + '</td>\n')
        after_or_events = ('После: ' + e(damage_number(native["post"]))) if native is not None else ('По событиям от героев: ' + e(damage_number(taken_heroes)))
        out('<td data-label="До уменьшения" class="insight-number damage-taken"><strong>' + e(damage_number(taken)) + '</strong><small>' + after_or_events + '</small></td>\n')
        pct = native["pct"] if native is not None else None
        prevented = ('Предотвращено: <span class="insight-number">' + e(damage_number(native["prevented"])) + '</span>') if native is not None else 'Нужен повторный разбор'
        out('<td data-label="Уменьшено, %" class="insight-number"><strong>' + e(damage_percent(pct)) + '</strong><small>' + prevented + '</small></td>\n')
        out('<td data-label="Лечение" class="insight-number">' + e(damage_number(healing)) + '</td>\n')
        out("                </tr>\n            ")
    out("            </tbody>\n        </table>\n    </section>\n    ")


def render_damage_tab(radiant_players: list, dire_players: list, heroes: dict) -> None:
    players = list(radiant_players) + list(dire_players)
    has_breakdown = match_has_damage_breakdown(players)
    out('    <div class="match-insights damage-insights">\n')
    out('        <header class="insight-intro"><span class="insight-eyebrow">РАЗБОР МАТЧА · УРОН</span><h2>Урон и выживаемость</h2><p>Кто наносил урон, кто принимал его на себя и за счёт чего команда продвигалась к победе.</p></header>\n')
    if has_breakdown:
        out('        <nav class="insight-jump-links" aria-label="Разделы урона"><a href="#damage-summary">Сводка игроков</a><a href="#damage-breakdowns">Подробная разбивка</a><a href="#damage-explained">Как читать показатели</a></nav>\n')
    if not has_breakdown:
        out('            <div class="insight-note"><strong>Детальный разбор пока недоступен.</strong> Нужен обработанный реплей. Ниже — только доступные показатели матча; отсутствие данных не означает нулевой урон.</div>')
        out('<div class="insight-table-scroll" role="region" aria-label="Базовые показатели урона" tabindex="0">')
        out('<table class="damage-overview-table"><thead><tr><th>Игрок</th><th>Урон героям</th><th>Строения</th><th>Лечение</th></tr></thead><tbody>')
        for player in players:
            out("<tr>")
            render_player_match_cells(player, heroes)
            for key, label in (("hero_damage", "Урон героям"), ("tower_damage", "Строения"), ("hero_healing", "Лечение")):
                value = php_int(player[key]) if key in player and player[key] is not None else None
                out('<td class="insight-number" data-label="' + e(label) + '">' + e(damage_number(value)) + "</td>")
            out("</tr>")
        out("</tbody></table>")
        out("</div></div>")
        return

    leaders = []
    for team, roster, enemies in (("Свет", radiant_players, dire_players), ("Тьма", dire_players, radiant_players)):
        for player in roster:
            metrics = damage_reduction_metrics(player)
            leaders.append({"player": player, "team": team, "dealt": damage_map_total(player, "damage", enemies, heroes), "taken": metrics["pre"] if metrics is not None else None})
    out("        <div class=\"insight-kpis\">\n        ")
    for key, label, caption in (("dealt", "Больше всего урона героям", "Только вражеские герои, без иллюзий"), ("taken", "Принято до уменьшения: максимум", "Входящий урон по счётчикам Dota")):
        sorted_rows = [row for row in leaders if row[key] is not None]
        sorted_rows.sort(key=lambda row: -row[key])
        leader = sorted_rows[0] if sorted_rows else None
        leader_value = leader[key] if leader is not None else None
        if leader is not None:
            hero_id = php_int(_q(leader["player"].get("hero_id"), 0))
            leader_name = e(get_hero_name(hero_id, heroes) + " · " + leader["team"])
        else:
            leader_name = "Нет данных"
        out('<div class="insight-kpi"><span class="insight-muted">' + e(label) + '</span><strong>' + e(damage_number(leader_value)) + '</strong><span>' + leader_name + '</span><small>' + e(caption) + '</small></div>\n')
    mitigation = []
    for row in leaders:
        metrics = damage_reduction_metrics(row["player"])
        if metrics is not None and metrics.get("pct") is not None:
            mitigation.append({"row": row, "metrics": metrics})
    mitigation.sort(key=lambda item: -item["metrics"]["pct"])
    best = mitigation[0] if mitigation else None
    best_pct = best["metrics"]["pct"] if best is not None else None
    if best is not None:
        best_hero_id = php_int(_q(best["row"]["player"].get("hero_id"), 0))
        best_name = e(get_hero_name(best_hero_id, heroes) + " · " + best["row"]["team"])
    else:
        best_name = "Нужен повторный разбор"
    out('<div class="insight-kpi insight-kpi-note"><span class="insight-muted">Уменьшение урона: максимум</span><strong>' + e(damage_percent(best_pct)) + '</strong><span>' + best_name + '</span><small>По урону до и после уменьшения, без оценки по броне.</small></div>\n')
    out('        </div>\n')
    out('        <div id="damage-summary" class="insight-section-heading"><div><h3>Все игроки — в одной сводке</h3><p>Точные значения, без округления до «k». Отдельно — нанесённый и полученный урон.</p></div></div>\n')
    render_damage_summary_team("Свет", radiant_players, dire_players, heroes)
    render_damage_summary_team("Тьма", dire_players, radiant_players, heroes)
    out('        <div id="damage-breakdowns" class="insight-section-heading"><div><h3>Подробная разбивка</h3><p>Открой нужный раздел, чтобы увидеть конкретные источники и цели.</p></div></div>\n')
    out('        <details class="insight-details"><summary><span><strong>Кому наносили урон</strong><small>Игрок → вражеские герои</small></span><span class="insight-expand" aria-hidden="true">+</span></summary><div class="insight-details-body"><p class="insight-scroll-hint">На узком экране таблицу можно прокручивать по горизонтали.</p><p class="insight-muted">Строка — атакующий игрок. Колонка — герой, которому он нанёс урон. «Всего» — сумма по этим пяти героям. Полосы сравнивают ячейки внутри одной команды.</p>')
    render_hero_damage_matrix("Свет", radiant_players, dire_players, heroes, "damage", "dealt")
    render_hero_damage_matrix("Тьма", dire_players, radiant_players, heroes, "damage", "dealt")
    out("</div></details>\n")
    out('        <details class="insight-details"><summary><span><strong>От кого получали урон</strong><small>Игрок ← вражеские герои</small></span><span class="insight-expand" aria-hidden="true">+</span></summary><div class="insight-details-body"><p class="insight-scroll-hint">На узком экране таблицу можно прокручивать по горизонтали.</p><p class="insight-muted">Строка — получатель урона. Колонка — атакующий герой. Здесь показан прошедший урон от пяти вражеских героев. В сводке «До уменьшения» — другой показатель: входящий урон до защиты.</p>')
    render_hero_damage_matrix("Свет", radiant_players, dire_players, heroes, "damage_taken", "received")
    render_hero_damage_matrix("Тьма", dire_players, radiant_players, heroes, "damage_taken", "received")
    out("</div></details>\n")
    out('        <details class="insight-details"><summary><span><strong>Урон по строениям и Рошану</strong><small>Башни по уровням, казармы, крепость и Рошан</small></span><span class="insight-expand" aria-hidden="true">+</span></summary><div class="insight-details-body"><p class="insight-scroll-hint">На узком экране таблицу можно прокручивать по горизонтали.</p><p class="insight-muted">Рошан показан отдельно и входит в итог этой разбивки. Это не тот же показатель, что «Строения» в сводке матча.</p>')
    render_building_damage_matrix("Свет", radiant_players, heroes)
    render_building_damage_matrix("Тьма", dire_players, heroes)
    out("</div></details>\n")
    out('        <details id="damage-explained" class="insight-details"><summary><span><strong>Как читать показатели</strong><small>Источники данных и формула уменьшения</small></span><span class="insight-expand" aria-hidden="true">+</span></summary><div class="insight-details-body insight-glossary">\n')
    out('            <div><h4>До уменьшения и после</h4><p>Нативные накопительные счётчики Dota из реплея: входящий урон по физическому, магическому и чистому типам до и после уменьшения. Это не сумма всего урона от крипов и строений. Берём последний полный снимок, а не складываем накопительные значения. Целые числа могут немного отличаться от клиента из-за точности и округления.</p></div>\n')
    out('            <div><h4>Уменьшено, %</h4><p>100 × (1 − урон после уменьшения / урон до уменьшения). «Предотвращено» — разница этих счётчиков. Расчёт использует данные реплея, а не броню в конце матча. При нулевом входящем уроне процент не определён. Для старых разборов без счётчиков нужен повторный разбор; значение не подставляется по образцу.</p></div>\n')
    out('            <div><h4>Нанесено героям</h4><p>Сумма урона по конкретным вражеским героям из карты damage. Иллюзии и призванные существа не включены в эти пять целей; значение может отличаться от общей метрики Dota.</p></div>\n')
    out('            <div><h4>Лечение и строения</h4><p>Показатели hero_healing и tower_damage из метаданных матча. Нулевое значение — 0; если поля нет, показываем «Нет данных».</p></div>\n')
    out("        </div></details>\n    </div>\n    ")


def render_damage_match_tab(players: list, heroes: dict) -> None:
    radiant = []
    dire = []
    for player in players:
        if player_match_team_label(player) == "Свет":
            radiant.append(player)
        else:
            dire.append(player)
    render_damage_tab(radiant, dire, heroes)
