"""Page header/footer (ported from src/header.php and src/footer.php)."""
import os

from .api import ROOT
from .helpers import app_url, asset_url, current_account_id, match_url, player_url
from .php import (JSON_HEX_TAG, JSON_UNESCAPED_SLASHES, JSON_UNESCAPED_UNICODE, e, empty, get, json_encode,
                  to_str)

TABS = {
    "overview": "ОБЗОР", "benchmarks": "БЕНЧМАРКИ", "stats": "ПОКАЗАТЕЛИ", "laning": "ЛАЙНИНГ",
    "damage": "УРОН", "gold": "ЗАРАБОТОК", "items": "ПРЕДМЕТЫ", "graphs": "ГРАФИКИ", "compare": "СРАВНЕНИЕ",
    "abilities": "СПОСОБНОСТИ", "objectives": "ЦЕЛИ", "vision": "ВИЖЕН", "actions": "ДЕЙСТВИЯ",
    "teamfights": "КОМАНДНЫЕ БОИ", "fantasy": "ФЭНТЕЗИ", "chat": "ЧАТ", "story": "ИСТОРИЯ", "log": "ЖУРНАЛ",
}


def _mtime(rel: str) -> str:
    try:
        return str(int(os.path.getmtime(ROOT / rel)))
    except OSError:
        return ""


def render_header(v: dict) -> str:
    """v: page variables (page_title, current_tab, route, search_query, match_id, match, ...)."""
    current_tab = v.get("current_tab") or "overview"
    page_name = v.get("page_title") if v.get("page_title") is not None else TABS.get(current_tab, "Dota 2")
    is_match_page = v.get("match_id") is not None and v.get("match") is not None
    route = v.get("route") or {}
    title = ("Match " + e(v["match_id"]) + " - " + e(page_name)) if is_match_page else e(page_name)
    o = [f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {{
            corePlugins: {{ preflight: false }},
            theme: {{
                extend: {{
                    colors: {{
                        base: '#0f1417',
                        surface: '#1c242d',
                        panel: '#171f25',
                        'row-hover': '#202a32',
                        line: '#252f3a',
                        main: '#d6d9dc',
                        muted: '#8a96a3',
                        radiant: '#2ecc71',
                        dire: '#e74c3c',
                        gold: '#f1c40f',
                        link: '#3498db',
                        'link-hover': '#5dade2',
                    }},
                    boxShadow: {{
                        card: '0 4px 15px rgba(0, 0, 0, 0.5)',
                        soft: '0 1px 3px rgba(0, 0, 0, 0.4)',
                    }},
                }},
            }},
        }};
    </script>
    <link rel="stylesheet" href="{e(asset_url('css/root.css'))}?v={_mtime('css/root.css')}">
    <link rel="stylesheet" href="{e(asset_url('css/base.css'))}">
    <link rel="stylesheet" href="{e(asset_url('css/overview.css'))}?v={_mtime('css/overview.css')}">
"""]
    for name in ("benchmarks", "damage", "vision", "laning", "gold", "abilities", "items", "graphs", "compare",
                 "teamfights", "home"):
        o.append(f'    <link rel="stylesheet" href="{e(asset_url("css/" + name + ".css"))}">\n')
    o.append(f'    <link rel="stylesheet" href="{e(asset_url("css/profile.css"))}?v={_mtime("css/profile.css")}">\n')
    if get(route, "type", "") == "player":
        o.append(f'<link rel="stylesheet" href="{e(asset_url("css/profile-workspace.css"))}?v={_mtime("css/profile-workspace.css")}">')
    if current_tab in ("damage", "teamfights"):
        o.append(f'<link rel="stylesheet" href="{e(asset_url("css/match-insights.css"))}?v={e(_mtime("css/match-insights.css"))}">')
    if get(route, "tab", "") == "teamfights":
        o.append(f'<link rel="stylesheet" href="{e(asset_url("css/teamfights-compact.css"))}?v={_mtime("css/teamfights-compact.css")}">')
    o.append(f"""
    <script>window.OD_BASE = {json_encode(app_url().rstrip('/') + '/', JSON_UNESCAPED_SLASHES)};</script>
    <script defer src="{e(asset_url('src/assets/app.js'))}"></script>
</head>
<body class="bg-base text-main">
<div class="mx-auto max-w-[1200px] rounded-lg bg-surface p-5 shadow-card">
    <header class="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <a class="text-lg font-bold tracking-wide text-main no-underline transition-colors hover:text-link" href="{e(app_url())}">OpenDoter</a>
        <div class="flex w-full flex-col gap-2 sm:max-w-[640px] sm:flex-row sm:items-center">
            <form class="flex w-full gap-2" action="{e(app_url('search'))}" method="get">
                <input type="search" name="q" value="{e(v.get('search_query') or '')}" placeholder="Найти игрока или Match ID"
                       class="min-w-0 flex-1 rounded border border-line bg-panel px-3 py-2 text-main placeholder:text-muted focus:border-link focus:outline-none focus:ring-2 focus:ring-link/60">
                <button type="submit"
                        class="rounded border border-link bg-link/10 px-4 py-2 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover">Найти</button>
            </form>
            <div class="shrink-0">
""")
    me_id = current_account_id()
    if me_id is not None:
        o.append(f"""                    <div class="flex items-center gap-2">
                        <a href="{e(player_url(me_id))}" class="account-chip" data-account-id="{e(me_id)}">
                            <span class="account-chip-avatar" data-od-avatar>Игрок</span>
                            <span class="account-chip-name" data-od-name>Мой профиль</span>
                        </a>
                        <a href="{e(app_url('logout'))}" class="account-logout" title="Выйти">Выход</a>
                    </div>
""")
    else:
        o.append("""                    <button type="button" data-od-login-open
                            class="whitespace-nowrap rounded border border-radiant/60 bg-radiant/10 px-4 py-2 text-xs font-bold uppercase text-radiant transition-colors hover:bg-radiant/20">Войти</button>
""")
    o.append(f"""            </div>
        </div>
    </header>

    <div id="od-login-modal" class="od-modal" hidden>
        <div class="od-modal-backdrop" data-od-login-close></div>
        <div class="od-modal-card">
            <div class="od-modal-head">
                <span class="text-base font-bold uppercase tracking-wide text-main">Вход в профиль</span>
                <button type="button" data-od-login-close class="od-modal-x" aria-label="Закрыть">×</button>
            </div>
            <p class="mb-3 text-[13px] leading-relaxed text-muted">Введите свой Dota account ID, Steam ID64 или ссылку на Steam-профиль. Мы запомним вас на этом устройстве.</p>
            <form action="{e(app_url('login'))}" method="get" class="flex flex-col gap-3">
                <input type="text" name="account" required autofocus placeholder="напр. 321580662 или https://steamcommunity.com/profiles/..."
                       class="w-full rounded border border-line bg-panel px-3 py-2.5 text-main placeholder:text-muted focus:border-link focus:outline-none focus:ring-2 focus:ring-link/60">
                <button type="submit" class="rounded border border-radiant/60 bg-radiant/10 px-4 py-2.5 text-xs font-bold uppercase text-radiant transition-colors hover:bg-radiant/20">Войти</button>
            </form>
            <p class="mt-3 text-[11px] text-muted">Совет: account ID виден в адресе вашего профиля на OpenDota.</p>
        </div>
    </div>
""")
    if is_match_page:
        match = v["match"]
        rw = not empty(get(match, "radiant_win"))
        o.append(f"""    <div class="mb-4 flex flex-col gap-4 rounded-lg border border-line bg-panel px-5 py-4 md:flex-row md:items-center md:justify-between">
        <div class="flex flex-col gap-1">
            <span class="text-[15px] font-bold text-main">Матч ID: {e(v['match_id'])}</span>
            <span class="text-[11px] text-muted">Завершен: {e(v.get('match_end_time'))}</span>
        </div>
        <div class="flex items-center gap-4 rounded-full border border-line bg-black/30 px-5 py-2">
            <span class="text-sm font-bold uppercase text-radiant">Свет</span>
            <span class="font-mono text-xl font-bold">{e(v.get('radiant_score'))}</span>
            <span class="text-lg text-muted">:</span>
            <span class="font-mono text-xl font-bold">{e(v.get('dire_score'))}</span>
            <span class="text-sm font-bold uppercase text-dire">Тьма</span>
        </div>
        <div class="flex flex-col gap-1 md:items-end">
            <span class="font-mono text-base font-bold text-main">Время: {e(v.get('match_duration'))}</span>
            <span class="text-[11px] font-bold uppercase {'text-radiant' if rw else 'text-dire'}">
                Победа сил {'света' if rw else 'Тьмы'}
            </span>
        </div>
    </div>

    <script type="application/json" id="od-track-match">
    {json_encode({'type': 'match', 'match_id': to_str(v['match_id']), 'radiant_win': rw,
                  'radiant_score': v.get('radiant_score'), 'dire_score': v.get('dire_score'),
                  'duration': v.get('match_duration')}, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG)}
    </script>

    <nav class="mb-6 flex flex-wrap gap-1 border-b border-line pb-1.5" aria-label="Навигация по матчу">
""")
        for tab, name in TABS.items():
            cls = "border-link bg-link/5 text-link" if current_tab == tab else "border-transparent text-muted hover:border-muted hover:text-main"
            o.append(f"""            <a href="{e(match_url(to_str(v['match_id']), tab))}"
               class="whitespace-nowrap border-b-2 px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wide transition-colors {cls}">
                {e(name)}
            </a>
""")
        o.append("    </nav>\n")
    return "".join(o)


def render_footer() -> str:
    return "</div>\n</body>\n</html>\n"
