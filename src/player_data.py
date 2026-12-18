"""Port of src/player_data.php (player context, aggregated stats, search, match lookup)."""

from __future__ import annotations

import functools
import re
from typing import Any
from urllib.parse import quote

from .api import (
    app_cache_get,
    app_cache_set,
    fetch_constants_cached,
    fetch_first_optional_json,
    fetch_json,
    fetch_required_json,
)
from .helpers import (
    ctype_digit,
    kda_ratio,
    php_empty,
    php_float,
    php_int,
    php_round,
    php_str,
    resolve_account_input,
)
from .match_data import normalize_match_response


def load_player_context(config: dict, account_id: str, page: int = 1, include_turbo: bool = True) -> dict:
    api_base = php_str(config["api_base"]).rstrip("/")
    timeout = php_float(config["request_timeout"])
    page = max(1, page)
    per_page = 25
    offset = (page - 1) * per_page
    turbo_param = "&turbo=1" if include_turbo else ""
    cache_ttl = php_int(_coalesce(config.get("player_context_cache_ttl"), 0))
    cache_key = "player_" + re.sub(r"\D+", "", account_id) + "_p" + str(page) + "_" + ("turbo" if include_turbo else "regular") + "_v2"

    cached = app_cache_get("player_context", cache_key, cache_ttl)
    if cached is not None:
        return cached

    page_data: Any = {}
    if page == 1:
        page_data = fetch_first_optional_json([f"{api_base}/api/players/{account_id}/page" + ("?turbo=1" if include_turbo else "")], timeout)

    aggregated = False
    if page == 1 and isinstance(page_data, (list, dict)):
        profile_value = page_data.get("profile") if isinstance(page_data, dict) else None
        matches_value = page_data.get("matches") if isinstance(page_data, dict) else None
        aggregated = profile_value is not None and matches_value is not None

    if aggregated:
        # Один агрегированный API-запрос вместо profile + matches + wl + heroes.
        profile_value = page_data["profile"]
        stats_matches_value = page_data["matches"]
        profile = profile_value if isinstance(profile_value, (list, dict)) else {}
        stats_matches = stats_matches_value if isinstance(stats_matches_value, (list, dict)) else []
        matches = _array_slice(stats_matches, 0, per_page)
        has_next_page = _array_count(stats_matches) > per_page
        wl_value = page_data.get("wl")
        wl_raw = wl_value if isinstance(wl_value, (list, dict)) else []
        heroes_value = page_data.get("heroes")
        heroes_raw = heroes_value if isinstance(heroes_value, (list, dict)) else []
    else:
        profile = fetch_required_json(f"{api_base}/api/players/{account_id}", timeout, "Профиль игрока")

        if page == 1:
            # Первый экран и агрегаты используют один и тот же батч на 100 матчей.
            stats_matches = fetch_required_json(f"{api_base}/api/players/{account_id}/matches?limit=100&offset=0{turbo_param}", timeout, "Матчи игрока")
            stats_matches = stats_matches if isinstance(stats_matches, (list, dict)) else []
            matches = _array_slice(stats_matches, 0, per_page)
            has_next_page = _array_count(stats_matches) > per_page
        else:
            # История матчей постраничная. Запрашиваем на 1 матч больше, чтобы понять, есть ли следующая страница.
            matches_page = fetch_required_json(f"{api_base}/api/players/{account_id}/matches?limit=" + str(per_page + 1) + f"&offset={offset}{turbo_param}", timeout, "Матчи игрока")
            matches_page = matches_page if isinstance(matches_page, (list, dict)) else []
            has_next_page = _array_count(matches_page) > per_page
            matches = _array_slice(matches_page, 0, per_page)

            # Отдельная выборка для агрегированной статистики сверху, чтобы пагинация не меняла средние значения.
            stats_matches = fetch_first_optional_json([f"{api_base}/api/players/{account_id}/matches?limit=100&offset=0{turbo_param}"], timeout)
            stats_matches = stats_matches if isinstance(stats_matches, (list, dict)) else matches

        # При include_turbo=1 локальный API прокидывает significant=0, поэтому Turbo попадает в win/loss и heroes.
        wl_raw = fetch_first_optional_json([f"{api_base}/api/players/{account_id}/wl" + ("?turbo=1" if include_turbo else "")], timeout)
        heroes_raw = fetch_first_optional_json([f"{api_base}/api/players/{account_id}/heroes" + ("?turbo=1" if include_turbo else "")], timeout)

    heroes = fetch_constants_cached("heroes", [
        f"{api_base}/constants/heroes.json",
        f"{api_base}/constants/heroes",
    ], timeout, php_int(_coalesce(config.get("constants_cache_ttl"), 21600)), True, "Герои")

    stats = compute_player_stats(stats_matches, heroes, wl_raw, heroes_raw)
    stats["page"] = page
    stats["per_page"] = per_page
    stats["has_next_page"] = has_next_page
    stats["include_turbo"] = include_turbo

    context = {
        "account_id": account_id,
        "player_profile": profile,
        "player_matches": matches,
        "heroes": heroes,
        "player_stats": stats,
    }

    app_cache_set("player_context", cache_key, context)

    return context


# Собрать агрегированную статистику игрока для подробного профиля.
#
# Основной источник — список матчей (работает всегда, даже офлайн).
# Если доступны полные wl/heroes из OpenDota — используем их для «всего времени».
def compute_player_stats(matches: list, heroes: dict, wl_raw: dict, heroes_raw: list) -> dict:
    wins = 0
    losses = 0
    k = 0
    d = 0
    a = 0
    total_duration = 0
    count = 0
    hero_agg: dict = {}
    longest = 0
    best_kda = 0.0

    for match in matches:
        if not isinstance(match, dict):
            continue
        count += 1
        is_radiant = php_int(match.get("player_slot") or 0) < 128
        won = _php_bool(match.get("radiant_win") or False) == is_radiant
        if won:
            wins += 1
        else:
            losses += 1

        mk = php_int(match.get("kills") or 0)
        md = php_int(match.get("deaths") or 0)
        ma = php_int(match.get("assists") or 0)
        k += mk
        d += md
        a += ma
        dur = php_int(match.get("duration") or 0)
        total_duration += dur
        if dur > longest:
            longest = dur
        ratio = kda_ratio(mk, md, ma)
        if ratio > best_kda:
            best_kda = ratio

        hid = php_int(match.get("hero_id") or 0)
        if hid > 0:
            if hid not in hero_agg:
                hero_agg[hid] = {"hero_id": hid, "games": 0, "wins": 0, "k": 0, "d": 0, "a": 0}
            hero_agg[hid]["games"] += 1
            if won:
                hero_agg[hid]["wins"] += 1
            hero_agg[hid]["k"] += mk
            hero_agg[hid]["d"] += md
            hero_agg[hid]["a"] += ma

    # Герои из OpenDota /heroes имеют полную историю — предпочитаем их.
    top_heroes: list = []
    if not _is_empty_array(heroes_raw):
        heroes_iter = heroes_raw.values() if isinstance(heroes_raw, dict) else heroes_raw
        heroes_raw = sorted(heroes_iter, key=functools.cmp_to_key(lambda x, y: _iget(y, "games") - _iget(x, "games")))
        for row in heroes_raw:
            games = _iget(row, "games")
            if games <= 0:
                continue
            top_heroes.append({
                "hero_id": _iget(row, "hero_id"),
                "games": games,
                "wins": _iget(row, "win"),
                "winrate": php_round(_iget(row, "win") / games * 100) if games > 0 else 0,
            })
    else:
        hero_agg = sorted(hero_agg.values(), key=functools.cmp_to_key(lambda x, y: y.get("games", 0) - x.get("games", 0)))
        for row in hero_agg:
            top_heroes.append({
                "hero_id": row["hero_id"],
                "games": row["games"],
                "wins": row["wins"],
                "winrate": php_round(row["wins"] / row["games"] * 100) if row["games"] > 0 else 0,
            })

    # Общие победы/поражения: предпочитаем wl (вся история), иначе — по матчам.
    win_value = wl_raw.get("win") if isinstance(wl_raw, dict) else None
    total_wins = php_int(win_value) if win_value is not None else php_int(wins)
    lose_value = wl_raw.get("lose") if isinstance(wl_raw, dict) else None
    total_losses = php_int(lose_value) if lose_value is not None else php_int(losses)
    total_games = total_wins + total_losses

    return {
        "sample": count,
        "recent_wins": wins,
        "recent_losses": losses,
        "total_wins": total_wins,
        "total_losses": total_losses,
        "total_games": total_games,
        "winrate": php_round(total_wins / total_games * 100, 1) if total_games > 0 else 0.0,
        "has_full_wl": not _is_empty_array(wl_raw),
        "avg_kills": php_round(k / count, 1) if count > 0 else 0,
        "avg_deaths": php_round(d / count, 1) if count > 0 else 0,
        "avg_assists": php_round(a / count, 1) if count > 0 else 0,
        "avg_kda": kda_ratio(k, d, a),
        "avg_duration": php_int(php_round(total_duration / count)) if count > 0 else 0,
        "longest": longest,
        "best_kda": best_kda,
        "top_heroes": top_heroes,
    }


def load_search_context(config: dict, query: str) -> dict:
    api_base = php_str(config["api_base"]).rstrip("/")
    timeout = php_float(config["request_timeout"])
    players: list | dict = []  # PHP array: int auto-keys for appended rows, cast string keys for search rows.
    match = None
    trimmed_query = query.strip(" \t\n\r\x00\x0b")
    is_numeric_query = ctype_digit(trimmed_query)
    is_steamid64_query = is_numeric_query and len(trimmed_query) >= 17
    is_steam_profile_query = re.search(r"steamcommunity\.com/profiles/\d{17,}", trimmed_query, re.IGNORECASE) is not None
    is_player_url_query = re.search(r"/players?/\d+", trimmed_query, re.IGNORECASE) is not None
    is_likely_match_id = (
        is_numeric_query
        and 8 <= len(trimmed_query) < 17
        and php_int(trimmed_query) >= 3000000000
    )
    is_direct_player_query = (
        is_steamid64_query
        or is_steam_profile_query
        or is_player_url_query
        or (is_numeric_query and not is_likely_match_id)
    )
    resolved_account_id = resolve_account_input(trimmed_query) if is_direct_player_query else None

    if query != "":
        player_map: dict = {}  # live PHP array; $players is listified only by array_values at the end

        # Modern Dota match IDs are large 10+ digit numbers. Do not depend on
        # OpenDota search here: if OpenDota is slow, still show an "open match" link.
        if is_likely_match_id:
            looked_up = lookup_match_by_id(api_base, api_base, trimmed_query, timeout)
            match = looked_up if looked_up is not None else {"match_id": trimmed_query}

        # Steam profile links and 17-digit SteamID64 values are player IDs, not match IDs.
        # Convert them to Dota account_id first so queries like
        # https://steamcommunity.com/profiles/76561198288639678 and 76561198288639678 work.
        if resolved_account_id is not None:
            profile_result = fetch_json(f"{api_base}/api/players/{resolved_account_id}", timeout)
            if profile_result["ok"] and isinstance(profile_result["data"], (list, dict)):
                profile = profile_result["data"]
                sub_profile = profile.get("profile") if isinstance(profile, dict) else None
                if not isinstance(sub_profile, dict):
                    # PHP: null coalescing falls through when $profile['profile'] is not an
                    # accessible array offset; the nested lookup then yields null.
                    sub_profile = {}
                personaname = sub_profile.get("personaname")
                if personaname is None:
                    top_name = profile.get("personaname") if isinstance(profile, dict) else None
                    personaname = top_name
                avatarfull = sub_profile.get("avatarfull")
                if avatarfull is None and isinstance(profile, dict):
                    avatarfull = profile.get("avatarfull")
                _php_array_append(player_map, {
                    "account_id": resolved_account_id,
                    "personaname": personaname if personaname is not None else "Игрок #" + resolved_account_id,
                    "avatarfull": avatarfull,
                })
            else:
                # Even if the profile endpoint is temporarily unavailable/private, show a direct link.
                _php_array_append(player_map, {
                    "account_id": resolved_account_id,
                    "personaname": "Игрок #" + resolved_account_id,
                    "avatarfull": None,
                })

        # OpenDota /search часто таймаутится. Для прямых ID и Match ID он не нужен:
        # прямой игрок уже добавлен выше, а матч показывается отдельной карточкой.
        if not is_direct_player_query and not is_likely_match_id:
            search_result = fetch_json(f"{api_base}/api/search?q=" + quote(trimmed_query, safe=""), timeout)
            if search_result["ok"] and isinstance(search_result["data"], (list, dict)):
                search_rows = search_result["data"]
                for row in (search_rows.values() if isinstance(search_rows, dict) else search_rows):
                    if not isinstance(row, dict) or php_empty(row.get("account_id")):
                        continue
                    # PHP casts integral string keys ("123") to int array keys;
                    # _cast_key reproduces that for the dedup below.
                    account_id = php_str(row["account_id"])
                    key = _cast_key(account_id)
                    if key not in player_map:
                        player_map[key] = row

        def _dedupe(carry: dict, player: dict) -> dict:
            account_id = php_str(player.get("account_id"))
            cast_key = _cast_key(account_id)
            if account_id != "" and cast_key not in carry:
                carry[cast_key] = player
            return carry

        players = list(functools.reduce(_dedupe, player_map.values(), {}).values())

    return {
        "query": query,
        "search_players": players,
        "search_match": match,
    }


# Resolve a match id to its data using the local parser API.
# Returns the normalized match array, or null when the id is unknown.
def lookup_match_by_id(local_api_base: str, public_api_base_unused: str, match_id: str, timeout: float) -> dict | None:
    candidates = [
        f"{local_api_base}/api/match/{match_id}?full=1",
        f"{local_api_base}/api/match/{match_id}",
    ]

    for url in candidates:
        result = fetch_json(url, timeout)
        if not result["ok"] or not isinstance(result["data"], (list, dict)):
            continue

        normalized, _parsed = normalize_match_response(result["data"])
        if isinstance(normalized, dict) and not php_empty(normalized.get("match_id")):
            return normalized

    return None


# ---------------------------------------------------------------------------
# Local helpers (PHP inline semantics that the foundation does not provide)
# ---------------------------------------------------------------------------

def _coalesce(value: Any, default: Any) -> Any:
    """PHP `??`: fall through on absent/null only."""
    return value if value is not None else default


def _php_bool(value: Any) -> bool:
    """PHP `(bool)` cast: '', '0', 0, 0.0, [], null -> False."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value not in ("", "0")
    if isinstance(value, (list, dict)):
        return len(value) > 0
    return True


def _is_empty_array(value: Any) -> bool:
    """PHP `$x !== []`: True when $x is an array (list or assoc) with zero elements."""
    return isinstance(value, (list, dict)) and len(value) == 0


def _array_slice(array: Any, offset: int, length: int | None = None) -> list:
    """PHP array_slice() with preserve_keys=false (reindexed values)."""
    if isinstance(array, list):
        return array[offset:offset + length] if length is not None else array[offset:]
    if isinstance(array, dict):
        values = list(array.values())
        return values[offset:offset + length] if length is not None else values[offset:]
    return []


def _array_count(array: Any) -> int:
    """PHP count()."""
    if isinstance(array, (list, dict)):
        return len(array)
    return 1


def _iget(row: Any, key: str) -> int:
    """PHP (int)($row[$key] ?? 0) — null/missing/non-array rows count as 0."""
    if not isinstance(row, dict):
        return 0
    return php_int(row.get(key))


def _php_array_append(array: dict, value: Any) -> None:
    """PHP `$array[] = value`: next int key (PHP auto-keys, like $players[] above)."""
    next_index = 0
    for key in array:
        if isinstance(key, int) and key >= next_index:
            next_index = key + 1
    array[next_index] = value


def _cast_key(key: str) -> int | str:
    """PHP array key casting: canonical integer strings become int keys
    ("8" -> 8, "-8" -> -8, "08" stays "08")."""
    if isinstance(key, str) and re.fullmatch(r"-?\d+", key) is not None:
        try:
            if str(int(key)) == key:
                return int(key)
        except ValueError:
            return key
    return key
