"""Benchmark percentile tab, ported from the PHP template."""
from __future__ import annotations

from ...core import out
from ...helpers import e, format_stat, get_hero_img, get_hero_name, php_empty, php_float, php_int, php_round, php_str, player_url, number_format
from ..match_tabs import player_match_team_class, player_match_team_label, render_match_tab_empty


def benchmark_metric_labels() -> dict:
    return {
        "gold_per_min": "GPM", "xp_per_min": "XPM", "last_hits_per_min": "Добивания/мин",
        "hero_damage_per_min": "Урон по героям/мин", "hero_healing_per_min": "Лечение/мин",
        "tower_damage": "Урон по строениям",
    }


def benchmark_percentile_class(pct: float) -> str:
    if pct >= 0.8: return "is-elite"
    if pct >= 0.6: return "is-good"
    if pct >= 0.4: return "is-average"
    if pct >= 0.2: return "is-poor"
    return "is-low"


def benchmark_format_raw(metric: str, raw) -> str:
    value = php_float(raw)
    if metric == "tower_damage": return format_stat(php_int(php_round(value)))
    if metric in ("gold_per_min", "xp_per_min"): return php_str(php_int(php_round(value)))
    return number_format(value, 1)


def match_has_benchmarks(players: list) -> bool:
    return any(not php_empty(p.get("benchmarks")) and isinstance(p.get("benchmarks"), (dict, list)) for p in players)


def render_benchmark_legend() -> None:
    items = {"is-elite": "80-100% отличный", "is-good": "60-79% хороший", "is-average": "40-59% средний", "is-poor": "20-39% ниже среднего", "is-low": "0-19% слабый"}
    out('    <div class="benchmark-legend" aria-label="Градация перцентилей">\n')
    for css, label in items.items():
        out('            <span class="benchmark-legend-item ' + e(css) + '">' + e(label) + '</span>\n')
    out('    </div>\n    ')


def render_benchmark_player_head(player: dict, heroes: dict) -> None:
    hero_img = get_hero_img(php_int(player.get("hero_id", 0)), heroes)
    name = php_str(player.get("personaname") if player.get("personaname") is not None else player.get("name") if player.get("name") is not None else "Аноним")
    out('    <div class="benchmark-card-head">\n        <div class="player-cell compact">\n')
    if hero_img:
        out('            <img class="hero-img" src="' + e(hero_img) + '" alt="">\n')
    out('            <div class="player-info">\n')
    if not php_empty(player.get("account_id")):
        out('                    <a class="player-name" href="' + e(player_url(player["account_id"])) + '">' + e(name) + '</a>\n')
    else:
        out('                    <span class="player-name">' + e(name) + '</span>\n')
    out('                <span class="player-rank">' + e(get_hero_name(php_int(player.get("hero_id", 0)), heroes)) + '</span>\n            </div>\n        </div>\n    </div>\n    ')


def render_benchmarks_team_group(team_label: str, players: list, heroes: dict, metrics: dict) -> None:
    if players == []: return
    team_class = player_match_team_class(players[0])
    out('    <div class="benchmarks-team ' + e(team_class) + '">\n        <div class="benchmarks-team-title ' + e(team_class) + '">' + e(team_label) + '</div>\n        <div class="benchmarks-grid">\n')
    for player in players:
        benchmarks = player.get("benchmarks")
        if not isinstance(benchmarks, (dict, list)): benchmarks = {}
        out('            <div class="benchmark-card">\n')
        render_benchmark_player_head(player, heroes)
        out('                <div class="benchmark-metrics">\n')
        for key, label in metrics.items():
            entry = benchmarks.get(key) if isinstance(benchmarks, dict) else (benchmarks[key] if isinstance(key, int) and key < len(benchmarks) else None)
            if not isinstance(entry, (dict, list)): entry = {}
            has_value = ("pct" in entry) if isinstance(entry, dict) else False
            pct = max(0.0, min(1.0, php_float(entry.get("pct")))) if has_value else 0.0
            pct_width = php_int(php_round(pct * 100))
            pct_label = str(pct_width) + "%" if has_value else "—"
            raw_label = benchmark_format_raw(key, entry.get("raw", 0)) if has_value else ""
            pct_class = benchmark_percentile_class(pct) if has_value else "is-empty"
            out('                    <div class="benchmark-row ' + e(pct_class) + '">\n                        <div class="benchmark-label">' + e(label) + '</div>\n                        <div class="benchmark-bar" title="Перцентиль относительно базы героя: чем выше процент, тем лучше показатель">\n                            <div class="benchmark-bar-fill ' + e(pct_class) + '" style="width: ' + e(str(pct_width)) + '%;"></div>\n                        </div>\n                        <div class="benchmark-value">\n                            <span class="benchmark-pct">' + e(pct_label) + '</span>\n')
            if raw_label != "": out('                            <span class="benchmark-raw">' + e(raw_label) + '</span>\n')
            out('                        </div>\n                    </div>\n')
        out('                </div>\n            </div>\n')
    out('        </div>\n    </div>\n    ')


def render_benchmarks_match_tab(players: list, heroes: dict) -> None:
    if not match_has_benchmarks(players):
        render_match_tab_empty('Бенчмарки недоступны: для этого матча нет данных перцентилей (матч не распарсен).')
        return
    radiant, dire = [], []
    for player in players:
        (radiant if player_match_team_label(player) == "Свет" else dire).append(player)
    metrics = benchmark_metric_labels()
    render_benchmark_legend()
    render_benchmarks_team_group('Свет', radiant, heroes, metrics)
    render_benchmarks_team_group('Тьма', dire, heroes, metrics)
