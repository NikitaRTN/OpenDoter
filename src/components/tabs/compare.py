"""Port of the match comparison tab and its series helpers."""

from __future__ import annotations

import math

from ...core import out
from ...helpers import e, get_hero_img, get_hero_name, json_encode_html_all_safe, php_int, php_round, php_str
from ..match_tabs import render_match_tab_empty


def _array_values(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return list(value.values())
    return []


def _q(value, default):
    return value if value is not None else default


def _php_truthy(value) -> bool:
    return not (
        value is None
        or value is False
        or value == 0
        or value == 0.0
        or value == ""
        or value == "0"
        or value == []
        or value == {}
    )


def compare_series_values(value) -> list:
    return [php_int(item) for item in _array_values(value)]


def compare_max_series_len(player: dict) -> int:
    maximum = 1
    for key in ("gold_t", "xp_t", "lh_t", "dn_t"):
        value = player.get(key)
        if isinstance(value, (list, dict)):
            maximum = max(maximum, len(value))
    return maximum


def compare_count_log_by_minute(log: list, max_len: int) -> list:
    events = []
    for event in _array_values(log):
        if not isinstance(event, dict):
            continue
        time = php_int(_q(event.get("time"), -1))
        if time < 0:
            continue
        events.append(time)
    events.sort()

    result = []
    count = 0
    cursor = 0
    event_count = len(events)
    for minute in range(max_len):
        limit = minute * 60
        while cursor < event_count and events[cursor] <= limit:
            count += 1
            cursor += 1
        result.append(count)
    return result


def compare_build_deaths_by_slot(players: list, heroes: dict) -> dict:
    hero_to_slot = {}
    for player in players:
        if not isinstance(player, dict):
            continue
        hero_id = php_int(_q(player.get("hero_id"), 0))
        hero = heroes.get(hero_id, heroes.get(str(hero_id), {}))
        if hero_id > 0 and isinstance(hero, dict) and "name" in hero and hero["name"] is not None:
            hero_to_slot[php_str(hero["name"])] = php_int(_q(player.get("player_slot"), 0))

    deaths = {}
    for killer in players:
        if not isinstance(killer, dict) or not isinstance(killer.get("kills_log"), (list, dict)):
            continue
        for event in _array_values(killer["kills_log"]):
            if not isinstance(event, dict):
                continue
            victim = php_str(_q(event.get("key"), ""))
            slot = hero_to_slot.get(victim)
            if slot is None:
                continue
            deaths.setdefault(slot, []).append({"time": php_int(_q(event.get("time"), -1))})
    return deaths


def compare_interpolate_total_by_minute(total: int, max_len: int) -> list:
    result = []
    denom = max(1, max_len - 1)
    for minute in range(max_len):
        result.append(php_int(php_round(total * (minute / denom))))
    return result


def compare_estimate_assists_by_minute(players: list, teamfights: list, max_len: int) -> dict:
    events = {}
    for fight in _array_values(teamfights):
        if not isinstance(fight, dict) or not isinstance(fight.get("players"), (list, dict)):
            continue
        fight_players = _array_values(fight["players"])
        death_by_side = {"radiant": 0, "dire": 0}
        for i in range(len(fight_players)):
            side = "radiant" if i < 5 else "dire"
            fight_player = fight_players[i] if isinstance(fight_players[i], dict) else {}
            death_by_side[side] += php_int(_q(fight_player.get("deaths"), 0))

        time = php_int(_q(fight.get("last_death"), _q(fight.get("end"), _q(fight.get("start"), 0))))
        if time < 0:
            time = php_int(_q(fight.get("end"), 0))
        minute = max(0, min(max_len - 1, int(math.ceil(time / 60))))

        for i in range(min(len(fight_players), len(players))):
            side = "radiant" if i < 5 else "dire"
            enemy_side = "dire" if side == "radiant" else "radiant"
            enemy_deaths = death_by_side[enemy_side]
            if enemy_deaths <= 0:
                continue
            fight_player = fight_players[i] if isinstance(fight_players[i], dict) else {}
            kills = 0
            if isinstance(fight_player.get("killed"), (list, dict)):
                for count in _array_values(fight_player["killed"]):
                    kills += php_int(count)
            contributed = (
                kills > 0
                or php_int(_q(fight_player.get("damage"), 0)) > 0
                or php_int(_q(fight_player.get("healing"), 0)) > 0
            )
            if not contributed:
                continue
            assist_count = max(0, enemy_deaths - kills)
            if assist_count > 0:
                events.setdefault(i, {})[minute] = events.setdefault(i, {}).get(minute, 0) + assist_count

    series = {}
    for i, player in enumerate(players):
        player = player if isinstance(player, dict) else {}
        total_assists = php_int(_q(player.get("assists"), 0))
        raw = []
        total = 0
        for minute in range(max_len):
            total += php_int(events.get(i, {}).get(minute, 0))
            raw.append(total)
        estimated_total = raw[-1] if raw and _php_truthy(raw[-1]) else 0
        if total_assists <= 0:
            series[i] = [0] * max_len
        elif estimated_total <= 0:
            series[i] = compare_interpolate_total_by_minute(total_assists, max_len)
        else:
            series[i] = [min(total_assists, php_int(php_round(value * total_assists / estimated_total))) for value in raw]
    return series


def _json_encode_html_safe(value) -> str:
    # PHP JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT.
    return json_encode_html_all_safe(value)


def render_compare_match_tab(radiant_players: list, dire_players: list, heroes: dict, match: dict = {}) -> None:
    players = list(radiant_players) + list(dire_players)
    palette = ["#e74c3c", "#e67e22", "#f1c40f", "#2ecc71", "#1abc9c", "#3498db", "#9b59b6", "#e84393", "#16a085", "#d35400"]
    deaths_by_slot = compare_build_deaths_by_slot(players, heroes)
    global_max_len = 1
    for player in players:
        if isinstance(player, dict):
            global_max_len = max(global_max_len, compare_max_series_len(player))
    teamfights = match.get("teamfights")
    if not isinstance(teamfights, (list, dict)):
        teamfights = []
    assist_series_by_index = compare_estimate_assists_by_minute(players, teamfights, global_max_len)

    items = []
    idx = 0
    for player in players:
        if not isinstance(player, dict):
            continue
        hero_id = php_int(_q(player.get("hero_id"), 0))
        is_radiant = not (player["isRadiant"] is False or player["isRadiant"] == 0 or player["isRadiant"] == 0.0 or player["isRadiant"] == "" or player["isRadiant"] == "0" or player["isRadiant"] == [] or player["isRadiant"] == {}) if "isRadiant" in player and player["isRadiant"] is not None else (php_int(_q(player.get("player_slot"), 0)) < 128)

        damage_taken = 0
        if isinstance(player.get("damage_taken"), (list, dict)):
            damage_taken = sum(php_int(value) for value in _array_values(player["damage_taken"]))

        max_len = compare_max_series_len(player)
        slot = php_int(_q(player.get("player_slot"), 0))
        kills_log = player.get("kills_log") if isinstance(player.get("kills_log"), (list, dict)) else []
        deaths_log = player.get("deaths_log") if isinstance(player.get("deaths_log"), (list, dict)) else deaths_by_slot.get(slot, [])
        if isinstance(player.get("assists_log"), (list, dict)):
            assists_log = player["assists_log"]
        elif isinstance(player.get("assist_log"), (list, dict)):
            assists_log = player["assist_log"]
        else:
            assists_log = []

        persona_value = player.get("personaname")
        if persona_value is None:
            persona_value = player.get("name")
        if persona_value is None:
            persona_value = get_hero_name(hero_id, heroes)
        net_worth = player.get("net_worth")
        if net_worth is None:
            net_worth = _q(player.get("total_gold"), 0)
        items.append({
            "id": idx,
            "hero": get_hero_name(hero_id, heroes),
            "img": get_hero_img(hero_id, heroes),
            "persona": php_str(persona_value),
            "team": "radiant" if is_radiant else "dire",
            "color": palette[idx % len(palette)],
            "series": {
                "networth": compare_series_values(player.get("gold_t")),
                "xp": compare_series_values(player.get("xp_t")),
                "lasthits": compare_series_values(player.get("lh_t")),
                "denies": compare_series_values(player.get("dn_t")),
            },
            "minute_stats": {
                "kills": compare_count_log_by_minute(kills_log, max_len),
                "deaths": compare_count_log_by_minute(deaths_log, max_len),
                "assists": compare_count_log_by_minute(assists_log, max_len) if assists_log != [] else list((assist_series_by_index.get(idx) or compare_interpolate_total_by_minute(php_int(_q(player.get("assists"), 0)), max_len))[:max_len]),
                "has_assists": True,
            },
            "totals": {
                "hero_damage": php_int(_q(player.get("hero_damage"), 0)),
                "hero_healing": php_int(_q(player.get("hero_healing"), 0)),
                "tower_damage": php_int(_q(player.get("tower_damage"), 0)),
                "damage_taken": damage_taken,
                "net_worth": php_int(net_worth),
                "gpm": php_int(_q(player.get("gold_per_min"), 0)),
                "xpm": php_int(_q(player.get("xp_per_min"), 0)),
                "last_hits": php_int(_q(player.get("last_hits"), 0)),
                "denies": php_int(_q(player.get("denies"), 0)),
                "kills": php_int(_q(player.get("kills"), 0)),
                "deaths": php_int(_q(player.get("deaths"), 0)),
                "assists": php_int(_q(player.get("assists"), 0)),
            },
        })
        idx += 1

    if items == []:
        render_match_tab_empty("Нет данных игроков для сравнения.")
        return

    payload = _json_encode_html_safe({"players": items})
    out('    <div id="cmp-root" class="text-main">\n        <div class="empty-state"><span>Загрузка интерфейса сравнения…</span></div>\n    </div>\n')
    out('    <script id="cmp-data" type="application/json">' + payload + "</script>\n")
    out('    <script src="' + e("/src/assets/compare.js") + '" defer></script>\n    ')
