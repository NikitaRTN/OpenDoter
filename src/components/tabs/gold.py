"""Gold/net-worth tab, ported from the PHP template."""
from __future__ import annotations

import html as _html
import re
from functools import cmp_to_key

from ...core import out
from ...helpers import e, format_stat, number_format, php_int, php_round, php_str
from ..detailed_stats_gate import render_detailed_stats_gate
from ..match_tabs import match_tab_title, render_match_tab_section, render_player_match_cells


def render_gold_page(match: dict, players: list, heroes: dict) -> None:
    match_id = php_str(match.get("match_id", ""))
    gold_adv = gold_normalize_series(match.get("radiant_gold_adv"))
    xp_adv = gold_normalize_series(match.get("radiant_xp_adv"))
    has_adv = len(gold_adv) >= 2 or len(xp_adv) >= 2
    has_sources = any(gold_reasons_total(p.get("gold_reasons")) > 0 for p in players)
    has_detailed = has_adv or has_sources
    render_gold_networth_section(players, heroes)
    render_detailed_stats_gate(match_id, "графиков перевеса и источников золота", has_detailed)
    out('    <div data-stats-content ' + ('' if has_detailed else 'hidden') + '>\n')
    if has_adv:
        render_match_tab_section('Перевес во времени', 'нетворс и опыт по минутам', lambda: render_gold_advantage_charts(gold_adv, xp_adv))
    if has_sources:
        render_match_tab_section('Источники золота', 'откуда заработано и сколько потрачено', lambda: render_gold_sources_table(players, heroes))
    out('    </div>\n    ')


def render_gold_match_tab(players: list, heroes: dict) -> None:
    render_gold_networth_section(players, heroes)


def render_gold_networth_section(players: list, heroes: dict) -> None:
    render_match_tab_section(match_tab_title('gold'), 'нетворс и фарм команд', lambda: render_gold_networth_table(players, heroes))


def _sort_total_gold(a, b):
    return php_int(b.get('total_gold')) - php_int(a.get('total_gold'))


def render_gold_networth_table(players: list, heroes: dict) -> None:
    players = sorted(players, key=cmp_to_key(_sort_total_gold))
    out('    <table class="overview-table">\n        <thead>\n            <tr>\n                <th>Игрок</th>\n                <th class="col-center">Команда</th>\n                <th class="col-center">Нетворс</th>\n                <th class="col-center">GPM</th>\n                <th class="col-center">Потрачено</th>\n                <th class="col-center">Добито</th>\n                <th class="col-center">Денаи</th>\n            </tr>\n        </thead>\n        <tbody>\n')
    from ..match_tabs import player_match_team_class, player_match_team_label
    for player in players:
        out('            <tr>\n')
        render_player_match_cells(player, heroes)
        out('                <td class="col-center ' + e(player_match_team_class(player)) + '">' + e(player_match_team_label(player)) + '</td>\n')
        for field in ('total_gold', 'gold_per_min', 'gold_spent', 'last_hits', 'denies'):
            out('                <td class="col-center">' + e(format_stat(player.get(field, 0))) + '</td>\n')
        out('            </tr>\n')
    out('        </tbody>\n    </table>\n    ')


def render_gold_advantage_charts(gold_adv: list, xp_adv: list) -> None:
    if len(gold_adv) >= 2: render_gold_advantage_chart('Перевес по золоту', gold_adv)
    if len(xp_adv) >= 2: render_gold_advantage_chart('Перевес по опыту', xp_adv)


def render_gold_advantage_chart(title: str, series: list) -> None:
    final = php_int(series[-1])
    minutes = len(series) - 1
    leader = 'radiant' if final > 0 else ('dire' if final < 0 else 'draw')
    summary = 'Равенство к концу матча' if final == 0 else 'К концу: ' + ('Свет' if final > 0 else 'Тьма') + ' +' + gold_format_amount(abs(final))
    out('    <div class="gold-adv">\n        <div class="gold-adv-head">\n            <span class="gold-adv-title">' + e(title) + '</span>\n            <span class="gold-adv-final ' + e(leader) + '">' + e(summary) + '</span>\n        </div>\n        <div class="gold-adv-wrap">\n            <span class="gold-adv-tag top">▲ Свет впереди</span>\n')
    out(gold_advantage_svg(series))
    out('            <span class="gold-adv-tag bottom">▼ Тьма впереди</span>\n        </div>\n        <div class="gold-adv-axis">\n            <span>0 мин</span>\n            <span>' + e(str(minutes // 2)) + ' мин</span>\n            <span>' + e(str(minutes)) + ' мин</span>\n        </div>\n    </div>\n    ')


def _php_num(value) -> str:
    # PHP concatenation stringifies rounded floats using its default precision.
    from ...helpers import php_float_str
    return php_float_str(float(value))


def gold_advantage_svg(series: list) -> str:
    count = len(series)
    if count < 2: return ''
    max_abs = max([1] + [abs(php_int(v)) for v in series])
    w, h, pad_x, pad_y = 960, 200, 12, 16
    inner_w, inner_h = w - 2 * pad_x, h - 2 * pad_y
    mid, half_h = pad_y + inner_h / 2, inner_h / 2
    pts = []
    for i, value in enumerate(series):
        x = pad_x + inner_w * i / (count - 1)
        y = mid - half_h * (php_int(value) / max_abs)
        pts.append(_php_num(php_round(x, 1)) + ',' + _php_num(php_round(y, 1)))
    line = ' '.join(pts)
    area = str(pad_x) + ',' + _php_num(mid) + ' ' + line + ' ' + _php_num(php_round(pad_x + inner_w, 1)) + ',' + _php_num(mid)
    final = php_int(series[-1])
    end_x = php_round(pad_x + inner_w, 1)
    end_y = php_round(mid - half_h * (final / max_abs), 1)
    end_color = '#2ecc71' if final >= 0 else '#e74c3c'
    svg = '<svg class="gold-adv-svg" viewBox="0 0 ' + str(w) + ' ' + str(h) + '" preserveAspectRatio="none" role="img" aria-hidden="true">'
    svg += '<rect x="' + str(pad_x) + '" y="' + str(pad_y) + '" width="' + str(inner_w) + '" height="' + _php_num(half_h) + '" fill="rgba(46,204,113,0.08)"/>'
    svg += '<rect x="' + str(pad_x) + '" y="' + _php_num(mid) + '" width="' + str(inner_w) + '" height="' + _php_num(half_h) + '" fill="rgba(231,76,60,0.08)"/>'
    svg += '<polygon points="' + area + '" fill="rgba(241,196,15,0.14)"/>'
    svg += '<line x1="' + str(pad_x) + '" y1="' + _php_num(mid) + '" x2="' + str(w - pad_x) + '" y2="' + _php_num(mid) + '" stroke="rgba(214,217,220,0.30)" stroke-width="1" stroke-dasharray="4 4"/>'
    svg += '<polyline points="' + line + '" fill="none" stroke="#f1c40f" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>'
    svg += '<circle cx="' + _php_num(end_x) + '" cy="' + _php_num(end_y) + '" r="3.6" fill="' + end_color + '"/>'
    return svg + '</svg>'


def render_gold_sources_table(players: list, heroes: dict) -> None:
    from ..match_tabs import player_match_team_class, player_match_team_label
    players = sorted(players, key=cmp_to_key(_sort_total_gold))
    out('    <table class="overview-table gold-sources-table">\n        <thead>\n            <tr>\n                <th>Игрок</th>\n                <th class="col-center">Команда</th>\n                <th>Структура заработка</th>\n                <th class="col-center">Крипы</th>\n                <th class="col-center">Герои</th>\n                <th class="col-center">Строения</th>\n                <th class="col-center">Прочее</th>\n                <th class="col-center">Потрачено</th>\n            </tr>\n        </thead>\n        <tbody>\n')
    for player in players:
        groups = gold_reason_groups(player.get('gold_reasons'))
        total = sum(groups.values())
        out('            <tr>\n')
        render_player_match_cells(player, heroes)
        out('                <td class="col-center ' + e(player_match_team_class(player)) + '">' + e(player_match_team_label(player)) + '</td>\n')
        out('                <td class="gold-bar-cell">' + gold_sources_bar(groups, total) + '</td>\n')
        for key in ('creeps', 'heroes', 'structures', 'other'):
            out('                <td class="col-center">' + e(format_stat(groups[key])) + '</td>\n')
        out('                <td class="col-center">' + e(format_stat(player.get('gold_spent', 0))) + '</td>\n            </tr>\n')
    out('        </tbody>\n    </table>\n    <div class="gold-legend">\n        <span class="gold-legend-item"><i class="gold-dot creeps"></i>Крипы и лес</span>\n        <span class="gold-legend-item"><i class="gold-dot heroes"></i>Герои и Рошан</span>\n        <span class="gold-legend-item"><i class="gold-dot structures"></i>Строения</span>\n        <span class="gold-legend-item"><i class="gold-dot other"></i>Прочее</span>\n    </div>\n    ')


def gold_reason_groups(reasons) -> dict:
    groups = {'creeps': 0, 'heroes': 0, 'structures': 0, 'other': 0}
    if not isinstance(reasons, (dict, list)): return groups
    for key, value in (reasons.items() if isinstance(reasons, dict) else enumerate(reasons)):
        try: amount = int(float(value))
        except (TypeError, ValueError): continue
        if amount <= 0: continue
        ident = int(''.join(re.findall(r'\d', str(key))) or 0)
        category = 'creeps' if ident in (13, 14) else ('heroes' if ident in (12, 15) else ('structures' if ident == 11 else 'other'))
        groups[category] += amount
    return groups


def gold_sources_bar(groups: dict, total: int) -> str:
    if total <= 0: return '<div class="gold-bar empty"></div>'
    labels = {'creeps': 'Крипы и лес', 'heroes': 'Герои и Рошан', 'structures': 'Строения', 'other': 'Прочее'}
    result = '<div class="gold-bar">'
    for key, label in labels.items():
        value = php_int(groups[key])
        if value <= 0: continue
        pct = number_format(value / total * 100, 2)
        title = _html.escape(label + ': ' + gold_format_amount(value), quote=True).replace('&#x27;', '&#039;')
        result += '<span class="gold-bar-seg ' + key + '" style="width:' + pct + '%" title="' + title + '"></span>'
    return result + '</div>'


def gold_normalize_series(raw) -> list:
    if not isinstance(raw, (dict, list)): return []
    values = raw.values() if isinstance(raw, dict) else raw
    result = []
    for value in values:
        try:
            if value is not None and str(value).strip() != '': result.append(int(float(value)))
        except (ValueError, TypeError): pass
    return result


def gold_reasons_total(reasons) -> int:
    if not isinstance(reasons, (dict, list)): return 0
    values = reasons.values() if isinstance(reasons, dict) else reasons
    total = 0
    for value in values:
        try:
            amount = int(float(value))
            if amount > 0: total += amount
        except (ValueError, TypeError): pass
    return total


def gold_format_amount(value: int) -> str:
    return number_format(value / 1000, 1) + 'k' if abs(value) >= 1000 else str(value)
