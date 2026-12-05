"""Player profile and search data (ported from src/player_data.php)."""
import re
from functools import cmp_to_key
from urllib.parse import quote

from .api import (app_cache_get, app_cache_set, fetch_constants_cached, fetch_first_optional_json,
                  fetch_json, fetch_required_json)
from .helpers import kda_ratio, resolve_account_input
from .match_data import normalize_match_response
from .php import empty, get, is_array, items, php_round, spaceship, to_bool, to_float, to_int, to_str, values


def load_player_context(config, account_id: str, page: int = 1, include_turbo: bool = True) -> dict:
    api_base = to_str(config["api_base"]).rstrip("/")
    timeout = to_float(config["request_timeout"])
    page = max(1, page)
    per_page = 25
    offset = (page - 1) * per_page
    turbo_param = "&turbo=1" if include_turbo else ""
    cache_ttl = to_int(config.get("player_context_cache_ttl", 0))
    cache_key = ("player_" + re.sub(r"\D+", "", account_id) + f"_p{page}_" + ("turbo" if include_turbo else "regular")
                 + "_v2")
    cached = app_cache_get("player_context", cache_key, cache_ttl)
    if cached is not None:
        return cached

    page_data = []
    if page == 1:
        page_data = fetch_first_optional_json(
            [f"{api_base}/api/players/{account_id}/page" + ("?turbo=1" if include_turbo else "")], timeout)
    if page == 1 and isinstance(page_data, dict) and get(page_data, "profile") is not None \
            and get(page_data, "matches") is not None:
        profile = page_data["profile"] if is_array(page_data["profile"]) else []
        stats_matches = page_data["matches"] if is_array(page_data["matches"]) else []
        stats_matches = list(values(stats_matches))
        matches = stats_matches[:per_page]
        has_next_page = len(stats_matches) > per_page
        wl_raw = page_data["wl"] if is_array(get(page_data, "wl")) else []
        heroes_raw = page_data["heroes"] if is_array(get(page_data, "heroes")) else []
    else:
        profile = fetch_required_json(f"{api_base}/api/players/{account_id}", timeout, "Профиль игрока")
        if page == 1:
            stats_matches = fetch_required_json(
                f"{api_base}/api/players/{account_id}/matches?limit=100&offset=0{turbo_param}", timeout, "Матчи игрока")
            stats_matches = list(values(stats_matches))
            matches = stats_matches[:per_page]
            has_next_page = len(stats_matches) > per_page
        else:
            matches_page = fetch_required_json(
                f"{api_base}/api/players/{account_id}/matches?limit={per_page + 1}&offset={offset}{turbo_param}",
                timeout, "Матчи игрока")
            matches_page = list(values(matches_page))
            has_next_page = len(matches_page) > per_page
            matches = matches_page[:per_page]
            stats_matches = fetch_first_optional_json(
                [f"{api_base}/api/players/{account_id}/matches?limit=100&offset=0{turbo_param}"], timeout)
            stats_matches = list(values(stats_matches)) if is_array(stats_matches) else matches
        wl_raw = fetch_first_optional_json(
            [f"{api_base}/api/players/{account_id}/wl" + ("?turbo=1" if include_turbo else "")], timeout)
        heroes_raw = fetch_first_optional_json(
            [f"{api_base}/api/players/{account_id}/heroes" + ("?turbo=1" if include_turbo else "")], timeout)

    heroes = fetch_constants_cached("heroes", [f"{api_base}/constants/heroes.json", f"{api_base}/constants/heroes"],
                                    timeout, to_int(config.get("constants_cache_ttl", 21600)), True, "Герои")
    stats = compute_player_stats(stats_matches, heroes, wl_raw, heroes_raw)
    stats.update({"page": page, "per_page": per_page, "has_next_page": has_next_page, "include_turbo": include_turbo})
    context = {"account_id": account_id, "player_profile": profile, "player_matches": matches, "heroes": heroes,
               "player_stats": stats}
    app_cache_set("player_context", cache_key, context)
    return context


def compute_player_stats(matches, heroes, wl_raw, heroes_raw) -> dict:
    wins = losses = k = d = a = total_duration = count = longest = 0
    hero_agg = {}
    best_kda = 0.0
    for match in values(matches):
        if not is_array(match):
            continue
        count += 1
        is_radiant = to_int(get(match, "player_slot", 0)) < 128
        won = to_bool(get(match, "radiant_win", False)) == is_radiant
        if won:
            wins += 1
        else:
            losses += 1
        mk, md, ma = to_int(get(match, "kills", 0)), to_int(get(match, "deaths", 0)), to_int(get(match, "assists", 0))
        k += mk
        d += md
        a += ma
        dur = to_int(get(match, "duration", 0))
        total_duration += dur
        if dur > longest:
            longest = dur
        ratio = kda_ratio(mk, md, ma)
        if ratio > best_kda:
            best_kda = ratio
        hid = to_int(get(match, "hero_id", 0))
        if hid > 0:
            agg = hero_agg.setdefault(hid, {"hero_id": hid, "games": 0, "wins": 0, "k": 0, "d": 0, "a": 0})
            agg["games"] += 1
            if won:
                agg["wins"] += 1
            agg["k"] += mk
            agg["d"] += md
            agg["a"] += ma

    top_heroes = []
    if heroes_raw:
        rows = sorted(values(heroes_raw), key=cmp_to_key(
            lambda x, y: spaceship(to_int(get(y, "games", 0)), to_int(get(x, "games", 0)))))
        for row in rows:
            games = to_int(get(row, "games", 0))
            if games <= 0:
                continue
            top_heroes.append({"hero_id": to_int(get(row, "hero_id", 0)), "games": games,
                               "wins": to_int(get(row, "win", 0)),
                               "winrate": php_round(to_int(get(row, "win", 0)) / games * 100) if games > 0 else 0})
    else:
        rows = sorted(hero_agg.values(), key=cmp_to_key(lambda x, y: spaceship(y["games"], x["games"])))
        for row in rows:
            top_heroes.append({"hero_id": row["hero_id"], "games": row["games"], "wins": row["wins"],
                               "winrate": php_round(row["wins"] / row["games"] * 100) if row["games"] > 0 else 0})

    total_wins = to_int(get(wl_raw, "win", wins))
    total_losses = to_int(get(wl_raw, "lose", losses))
    total_games = total_wins + total_losses
    return {
        "sample": count, "recent_wins": wins, "recent_losses": losses, "total_wins": total_wins,
        "total_losses": total_losses, "total_games": total_games,
        "winrate": php_round(total_wins / total_games * 100, 1) if total_games > 0 else 0.0,
        "has_full_wl": bool(wl_raw),
        "avg_kills": php_round(k / count, 1) if count > 0 else 0,
        "avg_deaths": php_round(d / count, 1) if count > 0 else 0,
        "avg_assists": php_round(a / count, 1) if count > 0 else 0,
        "avg_kda": kda_ratio(k, d, a),
        "avg_duration": int(php_round(total_duration / count)) if count > 0 else 0,
        "longest": longest, "best_kda": best_kda, "top_heroes": top_heroes,
    }


def _ctype_digit(s):
    return s != "" and s.isascii() and s.isdigit()


def load_search_context(config, query: str) -> dict:
    api_base = to_str(config["api_base"]).rstrip("/")
    timeout = to_float(config["request_timeout"])
    players = {}
    plist = []
    match = None
    q = query.strip()
    is_num = _ctype_digit(q)
    is_sid64 = is_num and len(q) >= 17
    is_steam_profile = bool(re.search(r"steamcommunity\.com/profiles/\d{17,}", q, re.I))
    is_player_url = bool(re.search(r"/players?/\d+", q, re.I))
    is_match = is_num and 8 <= len(q) < 17 and int(q) >= 3000000000
    is_direct = is_sid64 or is_steam_profile or is_player_url or (is_num and not is_match)
    resolved = resolve_account_input(q) if is_direct else None

    if query != "":
        if is_match:
            match = lookup_match_by_id(api_base, api_base, q, timeout) or {"match_id": q}
        if resolved is not None:
            r = fetch_json(f"{api_base}/api/players/{resolved}", timeout)
            if r["ok"] and is_array(r["data"]):
                prof = r["data"]
                plist.append({
                    "account_id": resolved,
                    "personaname": get(get(prof, "profile"), "personaname", get(prof, "personaname", "Игрок #" + resolved)),
                    "avatarfull": get(get(prof, "profile"), "avatarfull", get(prof, "avatarfull")),
                })
            else:
                plist.append({"account_id": resolved, "personaname": "Игрок #" + resolved, "avatarfull": None})
        if not is_direct and not is_match:
            r = fetch_json(f"{api_base}/api/search?q=" + quote(q, safe="-_.~"), timeout)
            if r["ok"] and is_array(r["data"]):
                for row in values(r["data"]):
                    if not is_array(row) or empty(get(row, "account_id")):
                        continue
                    aid = to_str(row["account_id"])
                    if aid not in players:
                        players[aid] = row
        carry = {}
        for p in plist + list(players.values()):
            aid = to_str(get(p, "account_id", ""))
            if aid != "" and aid not in carry:
                carry[aid] = p
        plist = list(carry.values())
    return {"query": query, "search_players": plist, "search_match": match}


def lookup_match_by_id(local_api_base, _unused, match_id, timeout):
    for url in (f"{local_api_base}/api/match/{match_id}?full=1", f"{local_api_base}/api/match/{match_id}"):
        r = fetch_json(url, timeout)
        if not r["ok"] or not is_array(r["data"]):
            continue
        normalized, _ = normalize_match_response(r["data"])
        if normalized and not empty(get(normalized, "match_id")):
            return normalized
    return None
