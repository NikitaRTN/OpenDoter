"""Match page data (ported from src/match_data.php)."""
from .api import (ApiError, app_cache_get, app_cache_set, fetch_constants_cached, fetch_first_optional_json,
                  fetch_json)
from .helpers import get_hero_name
from .php import date, empty, get, gmdate, is_array, is_numeric, items, to_bool, to_float, to_int, to_str, values


def load_match_context(config, requested_match_id=None, bypass_cache=False) -> dict:
    api_base = to_str(config["api_base"]).rstrip("/")
    match_id = requested_match_id or to_str(config["match_id"])
    timeout = to_float(config["request_timeout"])
    cache_ttl = to_int(config.get("match_context_cache_ttl", 0))
    cache_key = f"match_{match_id}_v4"

    cached = None if bypass_cache else app_cache_get("match_context", cache_key, cache_ttl)
    if cached is not None:
        return cached

    match_response = fetch_first_optional_json([f"{api_base}/api/match/{match_id}?full=1",
                                                f"{api_base}/api/match/{match_id}"], timeout)
    parse_status = "not_found"
    if not empty(get(match_response, "match")) and is_array(match_response["match"]):
        parse_status = "parsed"
    else:
        meta = fetch_json(f"{api_base}/api/match/{match_id}/metadata", timeout)
        if meta["ok"] and is_array(meta["data"]) and not empty(get(meta["data"], "match_id")):
            match_response = {"match": meta["data"], "parsed": []}
            parse_status = "metadata"
    if parse_status == "not_found":
        raise ApiError(f"Матч {match_id} не найден ни в локальном кэше, ни в OpenDota.")

    ttl = to_int(config.get("constants_cache_ttl", 21600))
    heroes = fetch_constants_cached("heroes", [f"{api_base}/constants/heroes.json", f"{api_base}/constants/heroes"],
                                    timeout, ttl, True, "Герои")
    items_c = fetch_constants_cached("items", [f"{api_base}/constants/items.json", f"{api_base}/constants/items"],
                                     timeout, ttl, True, "Предметы")
    abilities = fetch_constants_cached("abilities", [f"{api_base}/constants/abilities.json",
                                                     f"{api_base}/constants/abilities"], timeout, ttl, False)
    ability_ids = fetch_constants_cached("ability_ids", [f"{api_base}/constants/ability_ids.json",
                                                         f"{api_base}/constants/ability_ids"], timeout, ttl, False)
    return build_match_context(match_id, parse_status, match_response, heroes, items_c, abilities, ability_ids,
                               cache_key)


def build_match_context(match_id, parse_status, match_response, heroes, items_c, abilities, ability_ids,
                        cache_key=None) -> dict:
    match, parsed = normalize_match_response(match_response)
    if not match:
        raise ApiError("Матч: в ответе API нет обязательного поля match.")
    if empty(get(match, "players")) or not is_array(match["players"]):
        raise ApiError("Матч: в данных нет списка игроков.")
    match = dict(match)
    if not empty(get(parsed, "players")) and is_array(parsed["players"]):
        match["players"] = merge_parsed_player_data(match["players"], parsed["players"])
    for k in ("teamfights", "chat", "objectives", "pauses", "cosmetics", "draft_timings", "radiant_gold_adv",
              "radiant_xp_adv"):
        if not empty(get(parsed, k)) and is_array(parsed[k]) and (empty(get(match, k)) or k == "teamfights"):
            match[k] = parsed[k]

    items_by_id = normalize_items_by_id(items_c)
    radiant_players, dire_players = split_players_by_team(match["players"])
    draft = build_draft(get(match, "picks_bans", []), heroes)
    context = {
        "parse_status": parse_status,
        "match_id": match_id,
        "match": match,
        "heroes": heroes,
        "items": items_c,
        "items_by_id": items_by_id,
        "abilities": abilities,
        "ability_ids": ability_ids,
        "radiant_players": radiant_players,
        "dire_players": dire_players,
        "radiant_picks": draft["radiant_picks"],
        "radiant_bans": draft["radiant_bans"],
        "dire_picks": draft["dire_picks"],
        "dire_bans": draft["dire_bans"],
        "radiant_score": sum_team_kills(radiant_players),
        "dire_score": sum_team_kills(dire_players),
        "match_duration": gmdate("i:s", to_int(match["duration"])) if get(match, "duration") is not None else "-",
        "match_end_time": date("d.m.Y H:i", to_int(match["start_time"])) if get(match, "start_time") is not None else "-",
    }
    if parse_status == "parsed" and cache_key:
        from .config import CONFIG
        app_cache_set("match_context", cache_key, context)
    return context


def normalize_match_response(resp):
    if not empty(get(resp, "match")) and is_array(resp["match"]):
        parsed = get(resp, "parsed")
        return resp["match"], parsed if is_array(parsed) else []
    if not empty(get(resp, "match_id")) and not empty(get(resp, "players")) and is_array(resp["players"]):
        return resp, {"players": resp["players"]}
    return {}, []


def merge_parsed_player_data(players, parsed_players):
    by_slot = {}
    for pp in values(parsed_players):
        if not is_array(pp) or get(pp, "player_slot") is None:
            continue
        by_slot[to_int(pp["player_slot"])] = pp
    out = list(values(players)) if isinstance(players, list) else dict(players)
    for idx, player in items(players):
        if not is_array(player) or get(player, "player_slot") is None:
            continue
        slot = to_int(player["player_slot"])
        if slot not in by_slot:
            continue
        player = dict(player)
        for k, v in items(by_slot[slot]):
            if k not in player:
                player[k] = v
        out[idx] = player
    return out


def normalize_items_by_id(items_c):
    result = {}
    for key, item in items(items_c):
        if not isinstance(item, dict):
            continue
        if get(item, "id") is not None:
            if get(item, "name") is None:
                item = dict(item)
                item["name"] = to_str(key)
            result[to_int(item["id"])] = item
            continue
        if is_numeric(key):
            result[to_int(key)] = item
    return result


def split_players_by_team(players):
    radiant, dire = [], []
    for p in values(players):
        if not is_array(p):
            continue
        is_radiant = to_bool(p["isRadiant"]) if get(p, "isRadiant") is not None else to_int(get(p, "player_slot", 0)) < 128
        (radiant if is_radiant else dire).append(p)
    return radiant, dire


def build_draft(picks_bans, heroes):
    draft = {"radiant_picks": [], "radiant_bans": [], "dire_picks": [], "dire_bans": []}
    for entry in values(picks_bans):
        if not is_array(entry):
            continue
        hero_id = to_int(get(entry, "hero_id", 0))
        is_pick = to_bool(get(entry, "is_pick", False))
        team = to_int(get(entry, "team", 0))
        data = {"hero_id": hero_id, "hero_name": get_hero_name(hero_id, heroes),
                "order_label": ("ПИК" if is_pick else "БАН") + " " + str(to_int(get(entry, "order", 0)) + 1)}
        side = "radiant" if team == 0 else "dire"
        draft[f"{side}_{'picks' if is_pick else 'bans'}"].append(data)
    return draft


def sum_team_kills(players) -> int:
    return sum(to_int(get(p, "kills", 0)) for p in values(players))
