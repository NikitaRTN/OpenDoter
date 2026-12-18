"""Port of src/components/home.php."""

from __future__ import annotations

from ..core import out
from ..helpers import (
    e,
    get_rank_title,
    php_float,
    php_int,
    php_str,
    player_url,
    rank_medal_img,
    rank_medal_parts,
    rank_star_img,
)


def _qv(value, default):
    return default if value is None else value


def render_home_page(account_id: str | None, me: dict | None) -> None:
    player_profile = _qv(me.get("player_profile") if me is not None else None, {})
    if not isinstance(player_profile, dict):
        player_profile = {}
    profile_value = player_profile.get("profile")
    profile = profile_value if isinstance(profile_value, dict) else {}
    stats_value = me.get("player_stats") if me is not None else None
    stats = stats_value if isinstance(stats_value, dict) else {}
    name = php_str(profile.get("personaname"))
    avatar = php_str(_qv(profile.get("avatarfull"), _qv(profile.get("avatarmedium"), "")))
    tier = php_int(player_profile.get("rank_tier") if isinstance(player_profile, dict) else 0)
    medal = rank_medal_parts(tier)
    if account_id is not None and me is not None:
        out(
            '    <section class="home-hero mb-5 overflow-hidden rounded-xl border border-line">\n'
            '            <div class="home-hero-glow"></div>\n'
            '            <div class="relative flex flex-col gap-5 p-5 sm:flex-row sm:items-center sm:justify-between">\n'
            '                <div class="flex items-center gap-4">\n'
        )
        if avatar != "":
            out(
                '                    <img class="h-16 w-16 rounded-xl border border-line object-cover shadow-card" src="'
                + e(avatar)
                + '" alt="">\n'
            )
        display_name = name if name != "" else ("Игрок " + php_str(account_id))
        out(
            '                    <div>\n'
            '                        <div class="text-[13px] uppercase tracking-wide text-muted">С возвращением</div>\n'
            '                        <div class="text-2xl font-bold text-main">'
            + e(display_name)
            + '</div>\n'
            '                        <div class="mt-1 text-[13px] text-muted">'
            + e(get_rank_title(tier))
            + '</div>\n'
            '                    </div>\n'
            '                </div>\n'
            '                <div class="flex items-center gap-3">\n'
            '                    <div class="rank-medal rank-medal-sm">\n'
            '                        <img class="rank-medal-img" src="'
            + e(rank_medal_img(php_int(medal["major"])))
            + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">\n'
        )
        star = rank_star_img(php_int(medal["stars"]))
        if star:
            out(
                '                        <img class="rank-medal-stars" src="'
                + e(star)
                + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">'
            )
        out(
            '\n                    </div>\n'
            '                    <a class="rounded-md border border-link bg-link/10 px-4 py-2.5 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover" href="'
            + e(player_url(account_id))
            + '">Мой профиль</a>\n'
            '                </div>\n'
            '            </div>\n'
        )
        if len(stats):
            winrate = _qv(stats.get("winrate"), 0)
            out(
                '            <div class="grid grid-cols-2 gap-px border-t border-line bg-line lg:grid-cols-4">\n'
                '                <div class="home-mini-stat"><span class="home-mini-label">Победы</span><span class="home-mini-value text-radiant">'
                + e(php_int(_qv(stats.get("total_wins"), 0)))
                + '</span></div>\n'
                '                <div class="home-mini-stat"><span class="home-mini-label">Поражения</span><span class="home-mini-value text-dire">'
                + e(php_int(_qv(stats.get("total_losses"), 0)))
                + '</span></div>\n'
                '                <div class="home-mini-stat"><span class="home-mini-label">Винрейт</span><span class="home-mini-value '
                + ("text-radiant" if php_float(winrate) >= 50 else "text-dire")
                + '">'
                + e(winrate)
                + '%</span></div>\n'
                '                <div class="home-mini-stat"><span class="home-mini-label">Средн. KDA</span><span class="home-mini-value text-gold">'
                + e(_qv(stats.get("avg_kda"), 0))
                + '</span></div>\n'
                '            </div>\n'
            )
        out('        </section>\n    ')
    else:
        out(
            '    <section class="home-hero mb-5 overflow-hidden rounded-xl border border-line">\n'
            '            <div class="home-hero-glow"></div>\n'
            '            <div class="relative flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">\n'
            '                <div>\n'
            '                    <h1 class="m-0 text-2xl font-bold text-main">OpenDoter</h1>\n'
            '                    <p class="mt-2 max-w-xl text-[14px] leading-relaxed text-muted">Подробная статистика матчей и игроков Dota 2. Войдите под своим аккаунтом, чтобы быстро открывать свой профиль и видеть недавно просмотренные игры.</p>\n'
            '                </div>\n'
            '                <button type="button" data-od-login-open class="shrink-0 rounded-md border border-radiant/60 bg-radiant/10 px-5 py-3 text-sm font-bold uppercase text-radiant transition-colors hover:bg-radiant/20">Войти</button>\n'
            '            </div>\n'
            '        </section>\n    '
        )
    out(
        '\n    <section class="mb-5 rounded-xl border border-line bg-panel p-4">\n'
        '        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">\n'
        '            <div>\n'
        '                <span class="text-base font-bold uppercase tracking-wide text-main">Недавно просмотренные игры</span>\n'
        '                <span class="text-muted"> - история на этом устройстве</span>\n'
        '            </div>\n'
        '            <button type="button" data-od-clear-recent class="hidden text-[11px] uppercase text-muted hover:text-dire">Очистить</button>\n'
        '        </div>\n'
        '        <div id="od-recent-matches" class="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3"></div>\n'
        '        <div id="od-recent-empty" class="rounded-lg border border-dashed border-line bg-black/15 p-6 text-center text-[13px] text-muted">Здесь появятся матчи, которые вы открывали. Найдите матч или игрока через поиск сверху.</div>\n'
        '    </section>\n'
        '\n    <section class="mb-5 rounded-xl border border-line bg-panel p-4">\n'
        '        <div class="mb-3 border-b border-line pb-1.5">\n'
        '            <span class="text-base font-bold uppercase tracking-wide text-main">Недавно просмотренные игроки</span>\n'
        '        </div>\n'
        '        <div id="od-recent-players" class="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3"></div>\n'
        '        <div id="od-recent-players-empty" class="rounded-lg border border-dashed border-line bg-black/15 p-6 text-center text-[13px] text-muted">Здесь появятся профили игроков, которые вы смотрели.</div>\n'
        '    </section>\n    '
    )
