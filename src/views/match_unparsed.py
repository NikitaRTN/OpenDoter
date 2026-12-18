"""Port of src/views/match_unparsed.php.

«Главная» страница необработанного матча.

Показывает то, что знает OpenDota-метаданные (герои, длительность, победитель)
+ кнопку «Запросить обработку». Кнопка шлёт POST на локальный /api/parse,
JS опрашивает /api/status/{id} и перезагружает страницу по готовности —
сервер уже будет отдавать полные распарсенные данные.
"""

from __future__ import annotations

from ..core import out
from ..components.overview import render_team_overview
from ..helpers import app_url, asset_url, e, json_encode_u, php_empty, php_str


def render(ctx: dict) -> None:
    match_id = ctx["match_id"]
    match_id = php_str(match_id)
    match = ctx["match"]
    radiant_won = not php_empty(match.get("radiant_win"))

    out(
        '<section class="team-header">\n'
        "    <div>\n"
        '        <span class="team-title">Матч #' + e(match_id) + "</span>\n"
        '        <span class="team-subtitle"> - '
        + e(ctx["match_duration"])
        + " · "
        + e(ctx["match_end_time"])
        + "</span>\n"
        "    </div>\n"
        "    "
    )
    if radiant_won:
        out('        <span class="winner-label radiant-title">Свет победил</span>\n')
    else:
        out('        <span class="winner-label dire-title">Тьма победила</span>\n')
    out(
        "</section>\n"
        "\n"
        '<section class="stats-gate" data-stats-gate>\n'
        '    <div class="stats-gate-card" role="status" aria-live="polite">\n'
        '        <div class="stats-gate-title">Матч ещё не обработан</div>\n'
        '        <div class="stats-gate-text">\n'
        "            Демка не парсилась. Нажмите кнопку — локальный API скачает\n"
        '            <code>.dem.bz2</code> и распарсит его. После этого откроется полная\n'
        "            статистика (обзор, лейнинг, вижен, таймфайты и т.&nbsp;д.).\n"
        "        </div>\n"
        '        <button class="stats-gate-button" type="button" data-parse-trigger>Запросить обработку</button>\n'
        '        <div class="stats-gate-status" data-parse-status></div>\n'
        "    </div>\n"
        "</section>\n"
        "\n"
    )
    render_team_overview(
        "Силы Света",
        "radiant-title",
        ctx["radiant_players"],
        radiant_won,
        ctx["heroes"],
        ctx["items_by_id"],
    )
    render_team_overview(
        "Силы Тьмы",
        "dire-title",
        ctx["dire_players"],
        not radiant_won,
        ctx["heroes"],
        ctx["items_by_id"],
    )
    out(
        "\n"
        '<div class="stats-toast" data-stats-toast hidden></div>\n'
        "\n"
        "<script>\n"
        "    window.matchParseGate = {\n"
        "        matchId: " + json_encode_u(match_id) + ",\n"
        "        parseUrl: " + json_encode_u(app_url("api/parse")) + ",\n"
        "        statusUrl: " + json_encode_u(app_url("api/status/" + match_id)) + ",\n"
        "    };\n"
        "</script>\n"
        '<script src="'
        + e(asset_url("src/assets/match-parse-gate.js"))
        + '"></script>\n'
    )
