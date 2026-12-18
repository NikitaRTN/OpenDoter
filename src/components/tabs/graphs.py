"""Graphs tab, ported from the PHP template."""
from __future__ import annotations

import json
from functools import cmp_to_key

from ...core import out, request, request_has
from ...helpers import (
    e,
    format_stat,
    get_hero_img,
    get_hero_name,
    json_encode_html_safe,
    number_format,
    number_format_grouped,
    php_int,
    php_round,
    php_str,
)
from ..match_tabs import player_match_team_class, player_match_team_label, render_match_tab_empty

_TIME_METRICS = {
    'gold_t': {'title': 'Net worth по минутам', 'label': 'NW', 'color': '#f1c40f'},
    'xp_t': {'title': 'Опыт по минутам', 'label': 'XP', 'color': '#3498db'},
    'lh_t': {'title': 'Ластхиты по минутам', 'label': 'LH', 'color': '#2ecc71'},
    'dn_t': {'title': 'Денаи по минутам', 'label': 'DN', 'color': '#e67e22'},
}


def _graphs_state() -> dict:
    if request_has():
        state = request().locals.get("graphs_state")
        if state is None:
            state = {"chart_counter": 0, "tooltip_rendered": False}
            request().locals["graphs_state"] = state
        return state
    return {"chart_counter": 0, "tooltip_rendered": False}


def render_graphs_match_tab(players: list, heroes: dict) -> None:
    has_time_series = any(graphs_has_series(players, key) for key in _TIME_METRICS)
    if not has_time_series:
        render_match_tab_empty('Поминутные графики недоступны: матч не распарсен или API не отдал серии gold_t/xp_t/lh_t/dn_t. Ниже показаны итоговые диаграммы.')
    if has_time_series:
        out('    <div class="graphs-grid">\n')
        for key, meta in _TIME_METRICS.items():
            if graphs_has_series(players, key):
                out('            <div class="graph-card">\n                <div class="graph-title">' + e(meta['title']) + '</div>\n')
                render_players_line_graph(players, heroes, key)
                out('            </div>\n')
        out('    </div>\n    ')
    out('    <div class="graphs-grid">\n')
    for metric, title in [('hero_damage', 'Урон по героям'), ('tower_damage', 'Урон по строениям'), ('gold_per_min', 'GPM'), ('xp_per_min', 'XPM')]:
        render_players_bar_graph(players, heroes, metric, title)
    out('    </div>\n    ')


def graphs_has_series(players: list, key: str) -> bool:
    return any(key in player and player[key] is not None and isinstance(player[key], (list, dict)) and len(player[key]) > 1 for player in players)


def graph_player_color(idx: int, player: dict) -> str:
    radiant = player_match_team_label(player) == 'Свет'
    radiant_palette = ['#2ecc71', '#58d68d', '#27ae60', '#82e0aa', '#1abc9c']
    dire_palette = ['#e74c3c', '#ec7063', '#c0392b', '#f1948a', '#e84393']
    palette = radiant_palette if radiant else dire_palette
    return palette[idx % len(palette)]


def render_players_line_graph(players: list, heroes: dict, series_key: str) -> None:
    state = _graphs_state()
    series, max_len, max_val = [], 1, 1
    idx = 0
    for player in players:
        raw = player.get(series_key)
        values = [php_int(v) for v in (list(raw.values()) if isinstance(raw, dict) else raw if isinstance(raw, list) else [])]
        if len(values) <= 1:
            idx += 1
            continue
        hero_id = php_int(player.get('hero_id'))
        hero = get_hero_name(hero_id, heroes)
        name = php_str(player.get('personaname') if player.get('personaname') is not None else player.get('name') if player.get('name') is not None else hero)
        img = get_hero_img(hero_id, heroes)
        color = graph_player_color(idx, player)
        max_len, max_val = max(max_len, len(values)), max(max_val, max(values))
        series.append({'player': player, 'values': values, 'color': color, 'hero': hero, 'name': name, 'img': img})
        idx += 1
    if not series:
        render_match_tab_empty('Нет данных для графика.')
        return
    width, height, left, right, top, bottom = 1100, 340, 68, 24, 20, 42
    plot_w, plot_h = width-left-right, height-top-bottom
    def x(i): return left + (0 if max_len <= 1 else i/(max_len-1)*plot_w)
    def y(v): return top + plot_h - (v/max_val)*plot_h
    state["chart_counter"] += 1
    chart_id = 'graph-line-' + str(state["chart_counter"])
    chart_data = {'width':width,'height':height,'left':left,'right':right,'top':top,'bottom':bottom,'plotW':plot_w,'plotH':plot_h,'maxLen':max_len,'maxVal':max_val,'series':[{'hero':ln['hero'],'name':ln['name'],'img':ln['img'],'color':ln['color'],'values':ln['values']} for ln in series]}
    out('    <div class="graph-line-wrap" data-graph-chart="' + e(chart_id) + '">\n        <svg class="graph-svg" viewBox="0 0 ' + str(width) + ' ' + str(height) + '" preserveAspectRatio="none" role="img">\n')
    for g in range(5):
        val = php_int(php_round(max_val*g/4)); yy = y(val)
        out('                <line x1="' + str(left) + '" y1="' + php_str(yy) + '" x2="' + str(width-right) + '" y2="' + php_str(yy) + '" class="graph-grid-line" />\n                <text x="' + str(left-8) + '" y="' + php_str(yy+4) + '" text-anchor="end" class="graph-axis-label">' + e(format_stat(val)) + '</text>\n')
    for minute in range(0, max_len, 5):
        out('                <text x="' + php_str(x(minute)) + '" y="' + str(height-8) + '" text-anchor="middle" class="graph-axis-label">' + str(minute) + '</text>\n')
    for line in series:
        d = ''.join(('M' if i == 0 else 'L') + number_format(x(i),1) + ' ' + number_format(y(php_int(value)),1) + ' ' for i,value in enumerate(line['values']))
        out('                <path d="' + e(d) + '" fill="none" stroke="' + e(line['color']) + '" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"></path>\n')
    out('            <line class="graph-crosshair" x1="0" y1="' + str(top) + '" x2="0" y2="' + str(height-bottom) + '" hidden />\n            <circle class="graph-hover-dot" r="5" hidden />\n            <rect class="graph-hover-layer" x="' + str(left) + '" y="' + str(top) + '" width="' + str(plot_w) + '" height="' + str(plot_h) + '"></rect>\n        </svg>\n')
    out('        <script type="application/json" id="' + e(chart_id) + '-data">' + json_encode_html_safe(chart_data) + '</script>\n        <div class="graph-tooltip" role="tooltip"></div>\n    </div>\n    <div class="graph-legend">\n')
    for line in series:
        out('            <span class="graph-legend-item ' + e(player_match_team_class(line['player'])) + '"><i style="background: ' + e(line['color']) + '"></i>' + e(line['hero']) + '</span>\n')
    out('    </div>\n    ')
    render_graph_tooltip_script()


def render_graph_tooltip_script() -> None:
    state = _graphs_state()
    if state["tooltip_rendered"]:
        return
    state["tooltip_rendered"] = True
    out('''    <script>
    (function () {
        if (window.__opendoterGraphTooltipBound) { return; }
        window.__opendoterGraphTooltipBound = true;

        function esc(value) {
            return String(value || '').replace(/[&<>"']/g, function (ch) {
                return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' })[ch];
            });
        }

        function fullNum(value) {
            var number = Number(value) || 0;
            return number.toLocaleString('ru-RU');
        }

        function readChartData(wrap) {
            if (wrap.__graphData) { return wrap.__graphData; }
            var id = wrap.getAttribute('data-graph-chart');
            var node = id ? document.getElementById(id + '-data') : null;
            if (!node) { return null; }
            try {
                wrap.__graphData = JSON.parse(node.textContent || '{}');
                return wrap.__graphData;
            } catch (error) {
                return null;
            }
        }

        function pointY(data, value) {
            return data.top + data.plotH - ((Number(value) || 0) / Math.max(1, data.maxVal)) * data.plotH;
        }

        function pointX(data, minute) {
            return data.left + (data.maxLen <= 1 ? 0 : (minute / (data.maxLen - 1)) * data.plotW);
        }

        function nearestPoint(data, svg, event) {
            var rect = svg.getBoundingClientRect();
            var sx = (event.clientX - rect.left) / Math.max(1, rect.width) * data.width;
            var sy = (event.clientY - rect.top) / Math.max(1, rect.height) * data.height;
            var minute = Math.round((sx - data.left) / Math.max(1, data.plotW) * (data.maxLen - 1));
            minute = Math.max(0, Math.min(data.maxLen - 1, minute));

            var best = null;
            data.series.forEach(function (line) {
                if (!Array.isArray(line.values) || !line.values.length) { return; }
                var index = Math.max(0, Math.min(line.values.length - 1, minute));
                var value = Number(line.values[index]) || 0;
                var y = pointY(data, value);
                var distance = Math.abs(y - sy);
                if (!best || distance < best.distance) {
                    best = { line: line, minute: index, value: value, x: pointX(data, index), y: y, distance: distance };
                }
            });
            return best;
        }

        function showTooltip(wrap, svg, data, point, event) {
            var tooltip = wrap.querySelector('.graph-tooltip');
            var crosshair = svg.querySelector('.graph-crosshair');
            var dot = svg.querySelector('.graph-hover-dot');
            if (!tooltip || !point) { return; }

            tooltip.innerHTML = '<div class="graph-tooltip-head">' +
                (point.line.img ? '<img src="' + esc(point.line.img) + '" alt="">' : '') +
                '<div><strong>' + esc(point.line.hero) + '</strong><span>' + esc(point.line.name) + '</span></div>' +
                '</div>' +
                '<div class="graph-tooltip-grid"><span>Минута</span><b>' + esc(point.minute) + ':00</b><span>Значение</span><b>' + esc(fullNum(point.value)) + '</b></div>';
            tooltip.style.display = 'block';

            if (crosshair) {
                crosshair.setAttribute('x1', point.x);
                crosshair.setAttribute('x2', point.x);
                crosshair.hidden = false;
            }
            if (dot) {
                dot.setAttribute('cx', point.x);
                dot.setAttribute('cy', point.y);
                dot.setAttribute('fill', point.line.color || '#fff');
                dot.hidden = false;
            }

            var rect = wrap.getBoundingClientRect();
            var left = Math.min(rect.width - tooltip.offsetWidth - 8, Math.max(8, event.clientX - rect.left + 12));
            var top = Math.min(rect.height - tooltip.offsetHeight - 8, Math.max(8, event.clientY - rect.top + 12));
            tooltip.style.left = left + 'px';
            tooltip.style.top = top + 'px';
        }

        function hideTooltip(wrap) {
            var tooltip = wrap.querySelector('.graph-tooltip');
            var crosshair = wrap.querySelector('.graph-crosshair');
            var dot = wrap.querySelector('.graph-hover-dot');
            if (tooltip) { tooltip.style.display = 'none'; }
            if (crosshair) { crosshair.hidden = true; }
            if (dot) { dot.hidden = true; }
        }

        document.addEventListener('mousemove', function (event) {
            var layer = event.target.closest && event.target.closest('.graph-hover-layer');
            if (!layer) { return; }
            var wrap = layer.closest('.graph-line-wrap');
            var svg = layer.closest('svg');
            var data = wrap && readChartData(wrap);
            if (!wrap || !svg || !data) { return; }
            showTooltip(wrap, svg, data, nearestPoint(data, svg, event), event);
        });

        document.addEventListener('mouseleave', function (event) {
            var wrap = event.target.closest && event.target.closest('.graph-line-wrap');
            if (wrap) { hideTooltip(wrap); }
        }, true);
    })();
    </script>
    ''')


def render_players_bar_graph(players: list, heroes: dict, metric: str, title: str) -> None:
    rows = [{'player': p, 'value': php_int(p.get(metric))} for p in players]
    rows.sort(key=lambda r: r['value'], reverse=True)
    maximum = max([1] + [r['value'] for r in rows])
    out('    <div class="graph-card">\n        <div class="graph-title">' + e(title) + '</div>\n        <div class="graph-bars">\n')
    for idx,row in enumerate(rows):
        player,value=row['player'],row['value']
        pct=max(2,php_int(php_round(value/maximum*100)))
        hero=get_hero_name(php_int(player.get('hero_id')),heroes); img=get_hero_img(php_int(player.get('hero_id')),heroes); color=graph_player_color(idx,player)
        out('            <div class="graph-bar-row" title="' + e(hero + ': ' + number_format_grouped(value)) + '">\n                <div class="graph-bar-name ' + e(player_match_team_class(player)) + '">\n')
        if img: out('                    <img src="' + e(img) + '" alt="">')
        out('\n                    <span>' + e(hero) + '</span>\n                </div>\n                <div class="graph-bar-track"><div class="graph-bar-fill" style="width: ' + str(pct) + '%; background: ' + e(color) + '"></div></div>\n                <div class="graph-bar-value">' + e(format_stat(value)) + '</div>\n            </div>\n')
    out('        </div>\n    </div>\n    ')
