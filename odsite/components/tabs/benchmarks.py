"""Benchmarks tab (ported from src/components/tabs/benchmarks.php).

Each player is compared with the OpenDota baseline of their hero: the `benchmarks`
field holds per-metric `raw` values and `pct` percentiles (0..1).
"""
from ...helpers import format_stat, get_hero_img, get_hero_name, player_url
from ...php import e, empty, get, is_array, key_exists, number_format, php_round, to_float, to_int, to_str, values
from ..match_tabs import player_match_team_class, player_match_team_label, render_match_tab_empty


def benchmark_metric_labels() -> dict:
    return {"gold_per_min": "GPM", "xp_per_min": "XPM", "last_hits_per_min": "Добивания/мин",
            "hero_damage_per_min": "Урон по героям/мин", "hero_healing_per_min": "Лечение/мин",
            "tower_damage": "Урон по строениям"}


def benchmark_percentile_class(pct: float) -> str:
    if pct >= 0.8:
        return "is-elite"
    if pct >= 0.6:
        return "is-good"
    if pct >= 0.4:
        return "is-average"
    if pct >= 0.2:
        return "is-poor"
    return "is-low"


def benchmark_format_raw(metric: str, raw) -> str:
    value = to_float(raw)
    if metric == "tower_damage":
        return format_stat(int(php_round(value)))
    if metric in ("gold_per_min", "xp_per_min"):
        return str(int(php_round(value)))
    return number_format(value, 1, ".", "")


def match_has_benchmarks(players) -> bool:
    return any(not empty(get(p, "benchmarks")) and is_array(p["benchmarks"]) for p in values(players))


def render_benchmark_legend() -> str:
    legend = {"is-elite": "80-100% отличный", "is-good": "60-79% хороший", "is-average": "40-59% средний",
              "is-poor": "20-39% ниже среднего", "is-low": "0-19% слабый"}
    inner = "".join(f'<span class="benchmark-legend-item {e(c)}">{e(lbl)}</span>' for c, lbl in legend.items())
    return f'<div class="benchmark-legend" aria-label="Градация перцентилей">{inner}</div>'


def render_benchmark_player_head(player, heroes) -> str:
    hero_img = get_hero_img(to_int(get(player, "hero_id", 0)), heroes)
    name = to_str(get(player, "personaname", get(player, "name", "Аноним")))
    img = f'<img class="hero-img" src="{e(hero_img)}" alt="">' if hero_img else ""
    nm = (f'<a class="player-name" href="{e(player_url(player["account_id"]))}">{e(name)}</a>'
          if not empty(get(player, "account_id")) else f'<span class="player-name">{e(name)}</span>')
    return (f'<div class="benchmark-card-head"><div class="player-cell compact">{img}<div class="player-info">{nm}'
            f'<span class="player-rank">{e(get_hero_name(to_int(get(player, "hero_id", 0)), heroes))}</span>'
            f"</div></div></div>")


def render_benchmarks_team_group(team_label, players, heroes, metrics) -> str:
    players = values(players)
    if not players:
        return ""
    team_class = player_match_team_class(players[0])
    o = [f'<div class="benchmarks-team {e(team_class)}"><div class="benchmarks-team-title {e(team_class)}">'
         f'{e(team_label)}</div><div class="benchmarks-grid">']
    for p in players:
        bm = get(p, "benchmarks")
        bm = bm if is_array(bm) else []
        o.append('<div class="benchmark-card">' + render_benchmark_player_head(p, heroes) + '<div class="benchmark-metrics">')
        for key, label in metrics.items():
            entry = get(bm, key)
            entry = entry if is_array(entry) else []
            has_value = key_exists(entry, "pct")
            pct = max(0.0, min(1.0, to_float(entry["pct"]))) if has_value else 0.0
            width = int(php_round(pct * 100))
            pct_label = f"{width}%" if has_value else "—"
            raw_label = benchmark_format_raw(key, get(entry, "raw", 0)) if has_value else ""
            cls = benchmark_percentile_class(pct) if has_value else "is-empty"
            raw = f'<span class="benchmark-raw">{e(raw_label)}</span>' if raw_label != "" else ""
            o.append(f'<div class="benchmark-row {e(cls)}"><div class="benchmark-label">{e(label)}</div>'
                     f'<div class="benchmark-bar" title="Перцентиль относительно базы героя: чем выше процент, тем лучше показатель">'
                     f'<div class="benchmark-bar-fill {e(cls)}" style="width: {e(str(width))}%;"></div></div>'
                     f'<div class="benchmark-value"><span class="benchmark-pct">{e(pct_label)}</span>{raw}</div></div>')
        o.append("</div></div>")
    o.append("</div></div>")
    return "\n".join(o)


def render_benchmarks_match_tab(players, heroes) -> str:
    if not match_has_benchmarks(players):
        return render_match_tab_empty("Бенчмарки недоступны: для этого матча нет данных перцентилей (матч не распарсен).")
    radiant = [p for p in values(players) if player_match_team_label(p) == "Свет"]
    dire = [p for p in values(players) if player_match_team_label(p) != "Свет"]
    metrics = benchmark_metric_labels()
    return (render_benchmark_legend() + render_benchmarks_team_group("Свет", radiant, heroes, metrics)
            + render_benchmarks_team_group("Тьма", dire, heroes, metrics))
