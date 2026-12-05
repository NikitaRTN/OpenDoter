"""Match-page views (ported from src/views/*.php)."""
from .components.match_tabs import match_tab_keys, match_tab_title, render_match_tab_section
from .helpers import match_url
from .php import e, empty, get, to_str


def _players(v):
    return list(v["radiant_players"]) + list(v["dire_players"])


def render_match_view(v: dict, tab: str) -> str:
    from .errors import render_error_box
    if (v.get("parse_status") or "parsed") == "metadata":
        return render_match_unparsed(v)
    if tab == "vision":
        from .components.vision import render_vision_page
        return render_vision_page(v["match"], v["radiant_players"], v["dire_players"], v["heroes"], v["items_by_id"])
    if tab == "overview":
        from .components.overview import render_draft, render_team_overview
        m = v["match"]
        return "".join([
            render_team_overview("Силы Света", "radiant-title", v["radiant_players"], not empty(get(m, "radiant_win")),
                                 v["heroes"], v["items_by_id"]),
            render_draft("Драфт Сил Света (Radiant)", "radiant-title", v["radiant_picks"], v["radiant_bans"], v["heroes"]),
            render_team_overview("Силы Тьмы", "dire-title", v["dire_players"], empty(get(m, "radiant_win")),
                                 v["heroes"], v["items_by_id"]),
            render_draft("Драфт Сил Тьмы (Dire)", "dire-title", v["dire_picks"], v["dire_bans"], v["heroes"]),
        ])
    if tab == "laning":
        from .components.laning import render_laning_page
        return render_laning_page(v["match"], v["radiant_players"], v["dire_players"], v["heroes"])
    if tab in match_tab_keys():
        return _TAB_VIEWS[tab](v)
    return render_error_box("Раздел не найден", "Такой вкладки матча нет.", [
        "Матч доступен: " + match_url(to_str(v["match_id"]), "overview"),
        "Вижен доступен: " + match_url(to_str(v["match_id"]), "vision"),
        "Лейнинг доступен: " + match_url(to_str(v["match_id"]), "laning"),
    ])


def _section(tab, subtitle, body):
    return render_match_tab_section(match_tab_title(tab), subtitle, body)


def _abilities(v):
    from .components.tabs.abilities import render_abilities_match_tab
    return _section("abilities", "порядок прокачки", lambda: render_abilities_match_tab(
        _players(v), v["heroes"], v.get("abilities") or [], v.get("ability_ids") or []))


def _actions(v):
    from .components.tabs.actions import render_actions_match_tab
    from .php import to_int
    return _section("actions", "активность игроков", lambda: render_actions_match_tab(
        _players(v), v["heroes"], to_int(get(v["match"], "duration", 0))))


def _benchmarks(v):
    from .components.tabs.benchmarks import render_benchmarks_match_tab
    return _section("benchmarks", "перцентили против базы героя", lambda: render_benchmarks_match_tab(_players(v), v["heroes"]))


def _chat(v):
    from .components.tabs.chat import render_chat_match_tab
    return _section("chat", "сообщения матча", lambda: render_chat_match_tab(
        v["match"], v["radiant_players"], v["dire_players"], v["heroes"]))


def _compare(v):
    from .components.tabs.compare import render_compare_match_tab
    return _section("compare", "сравнение героев по показателям", lambda: render_compare_match_tab(
        v["radiant_players"], v["dire_players"], v["heroes"], v["match"]))


def _cosmetics(v):
    from .components.tabs.cosmetics import render_cosmetics_match_tab
    return _section("cosmetics", "снаряжение игроков", lambda: render_cosmetics_match_tab(_players(v), v["heroes"]))


def _damage(v):
    from .components.tabs.damage import render_damage_tab
    return render_damage_tab(v["radiant_players"], v["dire_players"], v["heroes"])


def _fantasy(v):
    from .components.tabs.fantasy import render_fantasy_match_tab
    return _section("fantasy", "фэнтези-очки", lambda: render_fantasy_match_tab(_players(v), v["heroes"]))


def _gold(v):
    from .components.tabs.gold import render_gold_page
    return render_gold_page(v["match"], _players(v), v["heroes"])


def _graphs(v):
    from .components.tabs.graphs import render_graphs_match_tab
    return _section("graphs", "ключевые метрики", lambda: render_graphs_match_tab(_players(v), v["heroes"]))


def _items(v):
    from .components.tabs.items import render_items_tab
    return render_items_tab(v["radiant_players"], v["dire_players"], v["heroes"], v["items_by_id"])


def _log(v):
    from .components.tabs.log import render_log_match_tab
    return _section("log", "журнал событий", lambda: render_log_match_tab(
        v["match"], v["radiant_players"], v["dire_players"], v["heroes"]))


def _objectives(v):
    from .components.tabs.objectives import render_objectives_page
    return render_objectives_page(v["match"], v["radiant_players"], v["dire_players"], v["heroes"])


def _stats(v):
    from .components.tabs.stats import render_stats_match_tab
    return _section("stats", "сводка по всем игрокам", lambda: render_stats_match_tab(_players(v), v["heroes"]))


def _story(v):
    from .components.tabs.story import render_story_match_tab
    return _section("story", "хронология матча", lambda: render_story_match_tab(
        v["match"], v["radiant_players"], v["dire_players"], v["heroes"]))


def _teamfights(v):
    from .components.tabs.teamfights import render_teamfights_match_tab
    return _section("teamfights", "командные сражения", lambda: render_teamfights_match_tab(
        get(v["match"], "teamfights", []), v["radiant_players"], v["dire_players"], v["heroes"],
        {"abilities": v.get("abilities") or [], "items": v.get("items") or [], "match_id": to_str(v["match_id"])}))


_TAB_VIEWS = {"abilities": _abilities, "actions": _actions, "benchmarks": _benchmarks, "chat": _chat,
              "compare": _compare, "cosmetics": _cosmetics, "damage": _damage, "fantasy": _fantasy, "gold": _gold,
              "graphs": _graphs, "items": _items, "log": _log, "objectives": _objectives, "stats": _stats,
              "story": _story, "teamfights": _teamfights}


def render_match_unparsed(v: dict) -> str:
    from .components.overview import render_team_overview
    from .helpers import app_url, asset_url
    from .php import JSON_UNESCAPED_SLASHES, JSON_UNESCAPED_UNICODE, json_encode
    m = v["match"]
    rw = not empty(get(m, "radiant_win"))
    winner = ('<span class="winner-label radiant-title">Свет победил</span>' if rw
              else '<span class="winner-label dire-title">Тьма победила</span>')
    fl = JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES
    mid = to_str(v["match_id"])
    return f"""<section class="team-header">
    <div>
        <span class="team-title">Матч #{e(v["match_id"])}</span>
        <span class="team-subtitle"> - {e(v.get("match_duration"))} · {e(v.get("match_end_time"))}</span>
    </div>
    {winner}
</section>

<section class="stats-gate" data-stats-gate>
    <div class="stats-gate-card" role="status" aria-live="polite">
        <div class="stats-gate-title">Матч ещё не обработан</div>
        <div class="stats-gate-text">
            Демка не парсилась. Нажмите кнопку — локальный API скачает
            <code>.dem.bz2</code> и распарсит его. После этого откроется полная
            статистика (обзор, лейнинг, вижен, таймфайты и т.&nbsp;д.).
        </div>
        <button class="stats-gate-button" type="button" data-parse-trigger>Запросить обработку</button>
        <div class="stats-gate-status" data-parse-status></div>
    </div>
</section>

{render_team_overview("Силы Света", "radiant-title", v["radiant_players"], rw, v["heroes"], v["items_by_id"])}
{render_team_overview("Силы Тьмы", "dire-title", v["dire_players"], not rw, v["heroes"], v["items_by_id"])}

<div class="stats-toast" data-stats-toast hidden></div>

<script>
    window.matchParseGate = {{
        matchId: {json_encode(mid, fl)},
        parseUrl: {json_encode(app_url("api/parse"), fl)},
        statusUrl: {json_encode(app_url("api/status/" + mid), fl)},
    }};
</script>
<script src="{e(asset_url("src/assets/match-parse-gate.js"))}"></script>
"""
