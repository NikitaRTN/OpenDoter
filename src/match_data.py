"""Port of src/match_data.php (match context assembly and normalization)."""

from __future__ import annotations

import re
from typing import Any

from .api import (
    app_cache_get,
    app_cache_set,
    fetch_constants_cached,
    fetch_first_optional_json,
    fetch_json,
)
from .helpers import (
    date_d_m_y_h_i,
    get_hero_name,
    gmdate_i_s,
    php_empty,
    php_float,
    php_int,
    php_str,
)


def load_match_context(config: dict, requested_match_id: str | None = None, bypass_cache: bool = False) -> dict:
    api_base = php_str(config["api_base"]).rstrip("/")
    match_id = requested_match_id if requested_match_id else php_str(config["match_id"])
    timeout = php_float(config["request_timeout"])
    cache_ttl = php_int(_coalesce(config.get("match_context_cache_ttl"), 0))
    cache_key = "match_" + match_id + "_v4"

    cached = None if bypass_cache else app_cache_get("match_context", cache_key, cache_ttl)
    if cached is not None:
        return cached

    # Сначала пробуем полные распарсенные данные. Если их нет — берём
    # лёгкую мета из OpenDota (через локальный API), чтобы отрендерить
    # «главную» страницу с кнопкой обработки вместо 404.
    match_response = fetch_first_optional_json([
        f"{api_base}/api/match/{match_id}?full=1",
        f"{api_base}/api/match/{match_id}",
    ], timeout)
    parse_status = "not_found"
    match_value = match_response.get("match") if isinstance(match_response, (list, dict)) else None
    if not php_empty(match_value) and isinstance(match_value, (list, dict)):
        parse_status = "parsed"
    else:
        meta = fetch_json(f"{api_base}/api/match/{match_id}/metadata", timeout)
        meta_data = meta["data"]
        if meta["ok"] and isinstance(meta_data, dict) and not php_empty(meta_data.get("match_id")):
            match_response = {"match": meta_data, "parsed": []}
            parse_status = "metadata"

    if parse_status == "not_found":
        raise RuntimeError(f"Матч {match_id} не найден ни в локальном кэше, ни в OpenDota.")

    constants_cache_ttl = php_int(_coalesce(config.get("constants_cache_ttl"), 21600))
    heroes = fetch_constants_cached("heroes", [
        f"{api_base}/constants/heroes.json",
        f"{api_base}/constants/heroes",
    ], timeout, constants_cache_ttl, True, "Герои")
    items = fetch_constants_cached("items", [
        f"{api_base}/constants/items.json",
        f"{api_base}/constants/items",
    ], timeout, constants_cache_ttl, True, "Предметы")
    abilities = fetch_constants_cached("abilities", [
        f"{api_base}/constants/abilities.json",
        f"{api_base}/constants/abilities",
    ], timeout, constants_cache_ttl, False)
    ability_ids = fetch_constants_cached("ability_ids", [
        f"{api_base}/constants/ability_ids.json",
        f"{api_base}/constants/ability_ids",
    ], timeout, constants_cache_ttl, False)

    match, parsed = normalize_match_response(match_response)
    if match == []:
        raise RuntimeError("Матч: в ответе API нет обязательного поля match.")

    players_value = match.get("players") if isinstance(match, dict) else None
    if php_empty(players_value) or not isinstance(players_value, (list, dict)):
        raise RuntimeError("Матч: в данных нет списка игроков.")

    parsed_players_value = parsed.get("players") if isinstance(parsed, dict) else None
    if not php_empty(parsed_players_value) and isinstance(parsed_players_value, (list, dict)):
        match["players"] = merge_parsed_player_data(match["players"], parsed_players_value)

    # Surface parsed-only top-level collections (teamfights, chat, objectives,
    # pauses, cosmetics, draft_timings, gold/xp advantages) so views that
    # depend on them can render real data instead of empty placeholders.
    for parsed_key in ["teamfights", "chat", "objectives", "pauses", "cosmetics", "draft_timings", "radiant_gold_adv", "radiant_xp_adv"]:
        parsed_value = parsed.get(parsed_key) if isinstance(parsed, dict) else None
        if (
            not php_empty(parsed_value)
            and isinstance(parsed_value, (list, dict))
            and (php_empty(match.get(parsed_key)) or parsed_key == "teamfights")
        ):
            match[parsed_key] = parsed_value

    items_by_id = normalize_items_by_id(items)
    radiant_players, dire_players = split_players_by_team(match["players"])
    draft = build_draft(match["picks_bans"] if match.get("picks_bans") is not None else [], heroes)

    context = {
        "parse_status": parse_status,
        "match_id": match_id,
        "match": match,
        "heroes": heroes,
        "items": items,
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
        "match_duration": gmdate_i_s(php_int(match["duration"])) if ("duration" in match and match["duration"] is not None) else "-",
        "match_end_time": date_d_m_y_h_i(php_int(match["start_time"])) if ("start_time" in match and match["start_time"] is not None) else "-",
    }

    if parse_status == "parsed":
        app_cache_set("match_context", cache_key, context)

    return context


def normalize_match_response(match_response: dict) -> tuple[dict, dict]:
    match_value = match_response.get("match") if isinstance(match_response, (list, dict)) else None
    if not php_empty(match_value) and isinstance(match_value, (list, dict)):
        parsed_value = match_response.get("parsed") if isinstance(match_response, dict) else None
        return match_value, (parsed_value if isinstance(parsed_value, (list, dict)) else [])

    match_id_value = match_response.get("match_id") if isinstance(match_response, dict) else None
    players_value = match_response.get("players") if isinstance(match_response, dict) else None
    if not php_empty(match_id_value) and not php_empty(players_value) and isinstance(players_value, (list, dict)):
        return match_response, {"players": players_value}

    return [], []


def merge_parsed_player_data(players: list, parsed_players: list) -> list:
    parsed_by_slot: dict = {}
    parsed_iter = parsed_players.values() if isinstance(parsed_players, dict) else parsed_players
    for parsed_player in parsed_iter:
        if not isinstance(parsed_player, dict) or not ("player_slot" in parsed_player and parsed_player["player_slot"] is not None):
            continue

        parsed_by_slot[php_int(parsed_player["player_slot"])] = parsed_player

    if isinstance(players, dict):
        player_items = list(players.items())
    else:
        player_items = list(enumerate(players))

    for index, player in player_items:
        if not isinstance(player, dict) or not ("player_slot" in player and player["player_slot"] is not None):
            continue

        slot = php_int(player["player_slot"])
        if slot not in parsed_by_slot:
            continue

        for key, value in parsed_by_slot[slot].items():
            if key not in player:
                player[key] = value

        players[index] = player

    return players


def normalize_items_by_id(items: dict) -> dict:
    items_by_id: dict = {}

    if isinstance(items, list):
        item_pairs = list(enumerate(items))
    elif isinstance(items, dict):
        item_pairs = list(items.items())
    else:
        item_pairs = []

    for key, item in item_pairs:
        if not isinstance(item, dict):
            continue

        if "id" in item and item["id"] is not None:
            if not ("name" in item and item["name"] is not None):
                item["name"] = php_str(key)
            items_by_id[php_int(item["id"])] = item
            continue

        if _is_numeric(key):
            items_by_id[php_int(key)] = item

    return items_by_id


def split_players_by_team(players: list) -> tuple[list, list]:
    radiant_players: list = []
    dire_players: list = []

    for player in (players.values() if isinstance(players, dict) else players):
        if not isinstance(player, dict):
            continue

        if "isRadiant" in player and player["isRadiant"] is not None:
            is_radiant = _php_bool(player["isRadiant"])
        else:
            # PHP: (int) ($player['player_slot'] ?? 0) < 128 — php_int maps every
            # falsy value to 0, so `or 0` matches the `?? 0` coalescing here.
            is_radiant = php_int(player.get("player_slot") or 0) < 128

        if is_radiant:
            radiant_players.append(player)
        else:
            dire_players.append(player)

    return radiant_players, dire_players


def build_draft(picks_bans: list, heroes: dict) -> dict:
    draft = {
        "radiant_picks": [],
        "radiant_bans": [],
        "dire_picks": [],
        "dire_bans": [],
    }

    if isinstance(picks_bans, dict):
        entries = list(picks_bans.values())
    elif isinstance(picks_bans, list):
        entries = picks_bans
    else:
        # PHP foreach over a scalar warns and iterates nothing.
        entries = []

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        hero_id = php_int(entry.get("hero_id") or 0)
        is_pick = _php_bool(entry.get("is_pick") or False)
        team = php_int(entry.get("team") or 0)
        data = {
            "hero_id": hero_id,
            "hero_name": get_hero_name(hero_id, heroes),
            "order_label": ("ПИК" if is_pick else "БАН") + " " + str(php_int(entry.get("order") or 0) + 1),
        }

        if team == 0:
            draft["radiant_picks" if is_pick else "radiant_bans"].append(data)
        else:
            draft["dire_picks" if is_pick else "dire_bans"].append(data)

    return draft


def sum_team_kills(players: list) -> int:
    score = 0
    for player in (players.values() if isinstance(players, dict) else players):
        kills = player.get("kills") if isinstance(player, dict) else None
        score += php_int(kills)

    return score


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


def _is_numeric(key: Any) -> bool:
    """PHP is_numeric() item-array keys (JSON object keys are strings here)."""
    if isinstance(key, bool):
        return False
    if isinstance(key, (int, float)):
        return True
    if isinstance(key, str):
        return re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", key) is not None
    return False
