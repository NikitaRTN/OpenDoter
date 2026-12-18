"""Port of src/components/player.php (player profile banner + stat cards).

Rendered through out() exactly like PHP echoes; the emitted HTML is byte-identical
to the PHP templates (modulo PHP template line endings, normalized to \\n).
"""

from __future__ import annotations

import re
from urllib.parse import quote_plus, urlencode

from ..core import out
from ..helpers import (
    app_url,
    current_account_id,
    e,
    format_mmr_range,
    get_rank_title,
    json_encode_html_safe,
    php_empty,
    php_float,
    php_int,
    php_str,
    rank_medal_img,
    rank_medal_parts,
    rank_star_img,
    rank_tier_mmr_range,
    player_url,
)
from .profile_workspace import render_profile_workspace


def _is_numeric(value) -> bool:
    """PHP is_numeric(): ints/floats and numeric strings (leading ws allowed, trailing not)."""
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        stripped = value.lstrip(" \t\n\r\v\f")
        return (
            re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", stripped) is not None
        )
    return False


def _value_or_default(mapping: dict, key: str, default):
    value = mapping.get(key)
    if value is None:
        return default
    return value


def render_player_profile(profile: dict, matches: list, heroes: dict, stats: dict | None = None) -> None:
    if stats is None:
        stats = {}
    profile_value = profile.get("profile")
    data = profile_value if isinstance(profile_value, (list, dict)) else {}
    account_id = php_str(_value_or_default(data, "account_id", ""))
    name = php_str(_value_or_default(data, "personaname", "Игрок"))
    avatar = php_str(_value_or_default(data, "avatarfull", _value_or_default(data, "avatarmedium", "")))
    tier = php_int(_value_or_default(profile, "rank_tier", 0))
    medal = rank_medal_parts(tier)
    current_mmr = profile.get("competitive_rank")
    if current_mmr is None:
        current_mmr = profile.get("solo_competitive_rank")
    rank_mmr_range = rank_tier_mmr_range(tier)
    is_plus = not php_empty(data.get("plus"))
    aliases_value = profile.get("aliases")
    aliases = aliases_value if isinstance(aliases_value, (list, dict)) else []
    me_id = current_account_id()
    is_me = me_id is not None and me_id == account_id

    st = stats
    total_wins = php_int(_value_or_default(st, "total_wins", 0))
    total_losses = php_int(_value_or_default(st, "total_losses", 0))
    winrate = php_float(_value_or_default(st, "winrate", 0))
    total_games = _value_or_default(st, "total_games", total_wins + total_losses)
    has_wl = php_int(total_games) > 0
    has_recent = php_int(_value_or_default(st, "sample", 0)) > 0
    matches_page = max(1, php_int(_value_or_default(st, "page", 1)))
    has_next_page = not php_empty(st.get("has_next_page"))
    include_turbo = not php_empty(st.get("include_turbo"))
    profile_base_url = player_url(account_id)
    profile_query = "turbo=1" if include_turbo else ""
    turbo_toggle_url = profile_base_url if include_turbo else profile_base_url + "?turbo=1"
    prev_params = {}
    page_value = matches_page - 1
    if page_value > 1:
        prev_params["page"] = page_value
    if include_turbo:
        prev_params["turbo"] = 1
    prev_query = urlencode(prev_params)
    next_params = {"page": matches_page + 1}
    if include_turbo:
        next_params["turbo"] = 1
    next_query = urlencode(next_params)
    prev_page_url = profile_base_url + ("?" + prev_query if prev_query != "" else "")
    next_page_url = profile_base_url + ("?" + next_query if next_query != "" else "")

    out(
        '    <script type="application/json" id="od-track-player">\n'
        "    "
        + json_encode_html_safe(
            {
                "type": "player",
                "account_id": account_id,
                "name": name,
                "avatar": avatar,
                "rank": get_rank_title(tier),
            }
        )
        + "    </script>\n"
        "\n"
        '    <section class="profile-banner relative mb-5 overflow-hidden rounded-xl border border-line">\n'
        '        <div class="profile-banner-glow"></div>\n'
        '        <div class="relative flex flex-col gap-5 p-5 sm:flex-row sm:items-center">\n'
        '            <div class="relative shrink-0">\n'
        "                "
    )
    if avatar != "":
        out(
            '                    <img class="profile-avatar h-[104px] w-[104px] rounded-xl border border-line object-cover shadow-card" src="'
            + e(avatar)
            + '" alt="">\n'
        )
    else:
        out(
            '                    <div class="profile-avatar flex h-[104px] w-[104px] items-center justify-center rounded-xl border border-line bg-black/30 text-3xl font-bold text-muted">'
            + e(name[:1])
            + "</div>\n"
        )
    out("                ")
    if is_plus:
        out(
            '<span class="absolute -bottom-2 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full bg-gold px-2 py-0.5 text-[10px] font-bold uppercase text-black shadow-soft">Plus</span>'
        )
    out(
        "\n"
        "            </div>\n"
        "\n"
        '            <div class="min-w-0 flex-1">\n'
        '                <div class="flex flex-wrap items-center gap-3">\n'
        '                    <h1 class="m-0 truncate text-[26px] font-bold leading-tight text-main">'
        + e(name)
        + "</h1>\n"
        "                    "
    )
    if is_me:
        out(
            '<span class="rounded-full border border-radiant/50 bg-radiant/10 px-2.5 py-0.5 text-[11px] font-bold uppercase text-radiant">Это вы</span>'
        )
    out(
        "\n"
        "                </div>\n"
        '                <div class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[13px] text-muted">\n'
        '                    <span>ID: <span class="text-main">'
        + e(account_id)
        + "</span></span>\n"
        "                    <span>"
        + e(get_rank_title(tier))
        + "</span>\n"
        "                    "
    )
    if not php_empty(profile.get("leaderboard_rank")):
        out(
            '<span class="text-gold">Лидерборд #'
            + e(profile["leaderboard_rank"])
            + "</span>"
        )
    out("                    ")
    if not php_empty(data.get("loccountrycode")):
        out(
            "<span>" + e(data["loccountrycode"]) + "</span>"
        )
    out(
        "\n"
        "                </div>\n"
        "                "
    )
    if len(aliases) > 1:
        names = []
        if isinstance(aliases, dict):
            alias_items = list(aliases.values())[1:5]
        else:
            alias_items = aliases[1:5]
        for al in alias_items:
            if isinstance(al, dict) and not php_empty(al.get("personaname")):
                names.append(e(al["personaname"]))
        out(
            '                    <div class="mt-2 text-[12px] text-muted">Бывшие ники: '
            + ", ".join(names)
            + "</div>\n"
        )
    out('                <div class="mt-3.5 flex flex-wrap gap-2">\n                    ')
    if not php_empty(data.get("profileurl")):
        out(
            '                        <a class="inline-flex items-center gap-1.5 rounded-md border border-link bg-link/10 px-3.5 py-2 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover" href="'
            + e(data["profileurl"])
            + '" target="_blank" rel="noreferrer">Steam</a>\n'
        )
    out(
        '                    <a class="inline-flex items-center gap-1.5 rounded-md border border-link bg-link/10 px-3.5 py-2 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover" href="https://www.opendota.com/players/'
        + e(account_id)
        + '" target="_blank" rel="noreferrer">OpenDota</a>\n'
        "                    "
    )
    if not is_me and account_id != "":
        out(
            '                        <a class="inline-flex items-center gap-1.5 rounded-md border border-radiant/50 bg-radiant/10 px-3.5 py-2 text-xs font-bold uppercase text-radiant transition-colors hover:bg-radiant/20" href="'
            + e(app_url("login?account=" + quote_plus(account_id)))
            + '">Войти как этот игрок</a>\n'
        )
    out(
        "                </div>\n"
        "            </div>\n"
        "\n"
        '            <div class="profile-rank-panel" aria-label="Рейтинги игрока">\n'
        '                <div class="profile-rating profile-rating-rank">\n'
        '                    <span class="profile-rating-label">Ранг Dota 2</span>\n'
        '                    <div class="profile-rank-identity">\n'
        '                        <div class="rank-medal">\n'
        '                            <img class="rank-medal-img" src="'
        + e(rank_medal_img(php_int(medal["major"])))
        + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">\n'
        "                            "
    )
    star = rank_star_img(php_int(medal["stars"]))
    if star:
        out(
            '<img class="rank-medal-stars" src="'
            + e(star)
            + '" alt="" loading="lazy" onerror="this.style.display=\'none\'">'
        )
    out(
        "\n"
        "                        </div>\n"
        "                        <strong>"
        + e(get_rank_title(tier))
        + "</strong>\n"
        "                    </div>\n"
        "                    "
    )
    if _is_numeric(current_mmr) and php_int(current_mmr) > 0:
        out(
            '                        <span class="profile-mmr-value">'
            + e(php_int(current_mmr))
            + " MMR</span>\n"
            "                        <small>Опубликованный MMR</small>\n"
        )
    elif rank_mmr_range is not None:
        out(
            '                        <span class="profile-mmr-value">≈ '
            + e(format_mmr_range(rank_mmr_range))
            + " MMR</span>\n"
            '                        <small title="Точный MMR недоступен; диапазон соответствует медали">Оценка по медали</small>\n'
        )
    else:
        out(
            '                        <span class="profile-mmr-value">MMR неизвестен</span>\n'
            "                        <small>Рейтинг не опубликован</small>\n"
        )
    out(
        "                </div>\n"
        '                <a class="profile-rating profile-rating-skill" href="#impact-method" data-profile-skill aria-live="polite" title="Оценка статистического вклада. Нажми, чтобы открыть формулу и ограничения.">\n'
        '                    <span class="profile-rating-label">Рейтинг OpenDoter</span>\n'
        "                    <strong data-skill-value>Загрузка…</strong>\n"
        '                    <span class="profile-rating-caption">Статистический вклад</span>\n'
        "                    <small data-skill-sample>Последние 100 матчей</small>\n"
        "                </a>\n"
        "            </div>\n"
        "        </div>\n"
        "    </section>\n"
        "\n"
    )
    if not has_wl:
        sample_note = "Нет данных от OpenDota"
    elif not php_empty(st.get("has_full_wl")):
        sample_note = "за всё время"
    else:
        sample_note = "по последним " + str(php_int(_value_or_default(st, "sample", 0))) + " матчам"

    out(
        '    <section class="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">\n'
        '        <div class="stat-card">\n'
        '            <span class="stat-card-label">Победы</span>\n'
        '            <span class="stat-card-value text-radiant">'
        + (e(total_wins) if has_wl else "—")
        + "</span>\n"
        '            <span class="stat-card-sub">'
        + e(sample_note)
        + "</span>\n"
        "        </div>\n"
        '        <div class="stat-card">\n'
        '            <span class="stat-card-label">Поражения</span>\n'
        '            <span class="stat-card-value text-dire">'
        + (e(total_losses) if has_wl else "—")
        + "</span>\n"
        '            <span class="stat-card-sub">'
        + e(sample_note)
        + "</span>\n"
        "        </div>\n"
        '        <div class="stat-card">\n'
        '            <span class="stat-card-label">Винрейт</span>\n'
        '            <span class="stat-card-value '
    )
    if has_wl:
        out("text-radiant" if winrate >= 50 else "text-dire")
    out(
        '">'
        + ((e(winrate) + "%") if has_wl else "—")
        + "</span>\n"
        "            "
    )
    if has_wl:
        out(
            '<div class="winrate-bar mt-2"><span style="width: '
            + e(min(100, max(0, winrate)))
            + '%"></span></div>'
        )
    else:
        out('<span class="stat-card-sub">Нет данных от OpenDota</span>')
    out(
        "\n"
        "        </div>\n"
        '        <div class="stat-card">\n'
        '            <span class="stat-card-label">KDA последних 100 матчей</span>\n'
        '            <span class="stat-card-value text-gold">'
        + (e(_value_or_default(st, "avg_kda", 0)) if has_recent else "—")
        + "</span>\n"
        '            <span class="stat-card-sub">'
    )
    if has_recent:
        out(
            e(_value_or_default(st, "avg_kills", 0))
            + " / "
            + e(_value_or_default(st, "avg_deaths", 0))
            + " / "
            + e(_value_or_default(st, "avg_assists", 0))
        )
    else:
        out("Матчи недоступны")
    out(
        "</span>\n"
        "        </div>\n"
        "    </section>\n"
        "\n"
    )
    render_profile_workspace(account_id, heroes, st)
