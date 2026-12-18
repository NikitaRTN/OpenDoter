"""Port of src/header.php (page shell: head, top bar, match header, tab navigation).

Rendered through out() exactly like PHP echoes; the emitted HTML is byte-identical
to the PHP template (modulo PHP template line endings, normalized to \\n).
"""

from __future__ import annotations

import os

from .core import out
from .helpers import (
    app_url,
    asset_url,
    current_account_id,
    e,
    json_encode_html_safe,
    match_url,
    php_empty,
    player_url,
)

TABS = {
    "overview": "ОБЗОР",
    "benchmarks": "БЕНЧМАРКИ",
    "stats": "ПОКАЗАТЕЛИ",
    "laning": "ЛАЙНИНГ",
    "damage": "УРОН",
    "gold": "ЗАРАБОТОК",
    "items": "ПРЕДМЕТЫ",
    "graphs": "ГРАФИКИ",
    "compare": "СРАВНЕНИЕ",
    "abilities": "СПОСОБНОСТИ",
    "objectives": "ЦЕЛИ",
    "vision": "ВИЖЕН",
    "actions": "ДЕЙСТВИЯ",
    "teamfights": "КОМАНДНЫЕ БОИ",
    "fantasy": "ФЭНТЕЗИ",
    "chat": "ЧАТ",
    "story": "ИСТОРИЯ",
    "log": "ЖУРНАЛ",
}

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _filemtime(relative: str) -> int:
    # PHP filemtime(__DIR__.'/../css/...') — integer seconds, not float mtime.
    return int(os.path.getmtime(os.path.join(_ROOT, relative.replace("/", os.sep))))


def render_header(
    route: dict | None = None,
    page_title: str | None = None,
    current_tab: str | None = None,
    match_id=None,
    match: dict | None = None,
    match_end_time=None,
    radiant_score=None,
    dire_score=None,
    match_duration=None,
    search_query=None,
) -> None:
    route = route if route is not None else {}
    tabs = TABS
    current_tab = current_tab if current_tab is not None else "overview"
    page_name = page_title if page_title is not None else tabs.get(current_tab, "Dota 2")
    is_match_page = match_id is not None and match is not None

    out(
        '<!DOCTYPE html>\n'
        '<html lang="ru">\n'
        "<head>\n"
        '    <meta charset="UTF-8">\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "    <title>"
        + (
            "Match " + e(match_id) + " - " + e(page_name)
            if is_match_page
            else e(page_name)
        )
        + "</title>\n"
        '    <script src="https://cdn.tailwindcss.com"></script>\n'
        "    <script>\n"
        "        tailwind.config = {\n"
        "            corePlugins: { preflight: false },\n"
        "            theme: {\n"
        "                extend: {\n"
        "                    colors: {\n"
        "                        base: '#0f1417',\n"
        "                        surface: '#1c242d',\n"
        "                        panel: '#171f25',\n"
        "                        'row-hover': '#202a32',\n"
        "                        line: '#252f3a',\n"
        "                        main: '#d6d9dc',\n"
        "                        muted: '#8a96a3',\n"
        "                        radiant: '#2ecc71',\n"
        "                        dire: '#e74c3c',\n"
        "                        gold: '#f1c40f',\n"
        "                        link: '#3498db',\n"
        "                        'link-hover': '#5dade2',\n"
        "                    },\n"
        "                    boxShadow: {\n"
        "                        card: '0 4px 15px rgba(0, 0, 0, 0.5)',\n"
        "                        soft: '0 1px 3px rgba(0, 0, 0, 0.4)',\n"
        "                    },\n"
        "                },\n"
        "            },\n"
        "        };\n"
        "    </script>\n"
        '    <link rel="stylesheet" href="' + e(asset_url("css/root.css"))
        + "?v=" + php_str_mtime("css/root.css") + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/base.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/overview.css"))
        + "?v=" + php_str_mtime("css/overview.css") + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/benchmarks.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/damage.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/vision.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/laning.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/gold.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/abilities.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/items.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/graphs.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/compare.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/teamfights.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/home.css")) + '">\n'
        '    <link rel="stylesheet" href="' + e(asset_url("css/profile.css"))
        + "?v=" + php_str_mtime("css/profile.css") + '">\n'
    )
    # PHP: <?php if player: ?><link ...><?php endif; ?> — inline, no newlines emitted
    # for the code blocks themselves.
    if route.get("type", "") == "player":
        out(
            '    <link rel="stylesheet" href="' + e(asset_url("css/profile-workspace.css"))
            + "?v=" + php_str_mtime("css/profile-workspace.css") + '">'
        )
    if current_tab in ("damage", "teamfights"):
        out(
            '    <link rel="stylesheet" href="' + e(asset_url("css/match-insights.css"))
            + "?v=" + e(php_str_mtime("css/match-insights.css")) + '">\n'
            "    "
        )
    if route.get("tab", "") == "teamfights":
        out(
            '<link rel="stylesheet" href="' + e(asset_url("css/teamfights-compact.css"))
            + "?v=" + php_str_mtime("css/teamfights-compact.css") + '">'
        )
    out(
        "                <script>window.OD_BASE = "
        + json_encode_slashes(app_url().rstrip("/") + "/")
        + ";</script>\n"
        '    <script defer src="' + e(asset_url("src/assets/app.js")) + '"></script>\n'
        "</head>\n"
        '<body class="bg-base text-main">\n'
        '<div class="mx-auto max-w-[1200px] rounded-lg bg-surface p-5 shadow-card">\n'
        '    <header class="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">\n'
        '        <a class="text-lg font-bold tracking-wide text-main no-underline transition-colors hover:text-link" href="'
        + e(app_url())
        + '">OpenDoter</a>\n'
        '        <div class="flex w-full flex-col gap-2 sm:max-w-[640px] sm:flex-row sm:items-center">\n'
        '            <form class="flex w-full gap-2" action="'
        + e(app_url("search"))
        + '" method="get">\n'
        '                <input type="search" name="q" value="'
        + e(search_query if search_query is not None else "")
        + '" placeholder="Найти игрока или Match ID"\n'
        '                       class="min-w-0 flex-1 rounded border border-line bg-panel px-3 py-2 text-main placeholder:text-muted focus:border-link focus:outline-none focus:ring-2 focus:ring-link/60">\n'
        '                <button type="submit"\n'
        '                        class="rounded border border-link bg-link/10 px-4 py-2 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover">Найти</button>\n'
        "            </form>\n"
        "            "
    )
    me_id = current_account_id()
    out('            <div class="shrink-0">\n')
    if me_id is not None:
        out(
            '                <div class="flex items-center gap-2">\n'
            '                    <a href="' + e(player_url(me_id)) + '" class="account-chip" data-account-id="' + e(me_id) + '">\n'
            '                        <span class="account-chip-avatar" data-od-avatar>Игрок</span>\n'
            '                        <span class="account-chip-name" data-od-name>Мой профиль</span>\n'
            "                    </a>\n"
            '                    <a href="' + e(app_url("logout")) + '" class="account-logout" title="Выйти">Выход</a>\n'
            "                </div>\n"
        )
    else:
        out(
            '                                    <button type="button" data-od-login-open\n'
            '                            class="whitespace-nowrap rounded border border-radiant/60 bg-radiant/10 px-4 py-2 text-xs font-bold uppercase text-radiant transition-colors hover:bg-radiant/20">Войти</button>\n'
        )
    out(
        "                            </div>\n"
        "        </div>\n"
        "    </header>\n"
        "\n"
        '    <div id="od-login-modal" class="od-modal" hidden>\n'
        '        <div class="od-modal-backdrop" data-od-login-close></div>\n'
        '        <div class="od-modal-card">\n'
        '            <div class="od-modal-head">\n'
        '                <span class="text-base font-bold uppercase tracking-wide text-main">Вход в профиль</span>\n'
        '                <button type="button" data-od-login-close class="od-modal-x" aria-label="Закрыть">×</button>\n'
        "            </div>\n"
        '            <p class="mb-3 text-[13px] leading-relaxed text-muted">Введите свой Dota account ID, Steam ID64 или ссылку на Steam-профиль. Мы запомним вас на этом устройстве.</p>\n'
        '            <form action="' + e(app_url("login")) + '" method="get" class="flex flex-col gap-3">\n'
        '                <input type="text" name="account" required autofocus placeholder="напр. 321580662 или https://steamcommunity.com/profiles/..."\n'
        '                       class="w-full rounded border border-line bg-panel px-3 py-2.5 text-main placeholder:text-muted focus:border-link focus:outline-none focus:ring-2 focus:ring-link/60">\n'
        '                <button type="submit" class="rounded border border-radiant/60 bg-radiant/10 px-4 py-2.5 text-xs font-bold uppercase text-radiant transition-colors hover:bg-radiant/20">Войти</button>\n'
        "            </form>\n"
        '            <p class="mt-3 text-[11px] text-muted">Совет: account ID виден в адресе вашего профиля на OpenDota.</p>\n'
        "        </div>\n"
        "    </div>\n"
    )
    if is_match_page:
        radiant_win_truthy = not php_empty((match or {}).get("radiant_win"))
        out(
            '    <div class="mb-4 flex flex-col gap-4 rounded-lg border border-line bg-panel px-5 py-4 md:flex-row md:items-center md:justify-between">\n'
            '        <div class="flex flex-col gap-1">\n'
            '            <span class="text-[15px] font-bold text-main">Матч ID: ' + e(match_id) + "</span>\n"
            '            <span class="text-[11px] text-muted">Завершен: ' + e(match_end_time) + "</span>\n"
            "        </div>\n"
            '        <div class="flex items-center gap-4 rounded-full border border-line bg-black/30 px-5 py-2">\n'
            '            <span class="text-sm font-bold uppercase text-radiant">Свет</span>\n'
            '            <span class="font-mono text-xl font-bold">' + e(radiant_score) + "</span>\n"
            '            <span class="text-lg text-muted">:</span>\n'
            '            <span class="font-mono text-xl font-bold">' + e(dire_score) + "</span>\n"
            '            <span class="text-sm font-bold uppercase text-dire">Тьма</span>\n'
            "        </div>\n"
            '        <div class="flex flex-col gap-1 md:items-end">\n'
            '            <span class="font-mono text-base font-bold text-main">Время: ' + e(match_duration) + "</span>\n"
            '            <span class="text-[11px] font-bold uppercase ' + ("text-radiant" if radiant_win_truthy else "text-dire") + '">\n'
            "                Победа сил " + ("света" if radiant_win_truthy else "Тьмы") + "\n"
            "            </span>\n"
            "        </div>\n"
            "    </div>\n"
            "\n"
            '    <script type="application/json" id="od-track-match">\n'
            "    "
            + json_encode_html_safe({
                "type": "match",
                "match_id": str(match_id),
                "radiant_win": radiant_win_truthy,
                "radiant_score": radiant_score,
                "dire_score": dire_score,
                "duration": match_duration,
            })
            + "    </script>\n"
            "\n"
            '    <nav class="mb-6 flex flex-wrap gap-1 border-b border-line pb-1.5" aria-label="Навигация по матчу">\n'
        )
        for tab, name in tabs.items():
            active_class = (
                "border-link bg-link/5 text-link"
                if current_tab == tab
                else "border-transparent text-muted hover:border-muted hover:text-main"
            )
            out(
                '            <a href="' + e(match_url(str(match_id), tab)) + '"\n'
                '               class="whitespace-nowrap border-b-2 px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wide transition-colors ' + active_class + '">\n'
                "                " + e(name) + "\n"
                "            </a>\n"
            )
        out("    </nav>\n    ")


def json_encode_slashes(value: str) -> str:
    """PHP json_encode(..., JSON_UNESCAPED_SLASHES) for a plain string."""
    import json as _json

    return _json.dumps(value, ensure_ascii=False)


def php_str_mtime(relative: str) -> str:
    return str(_filemtime(relative))
