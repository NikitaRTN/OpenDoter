"""Port of src/components/vision.php."""

from __future__ import annotations

from functools import cmp_to_key

from ..core import out
from ..helpers import (
    asset_url,
    e,
    get_hero_img,
    get_item_img,
    json_encode_html_safe,
    php_empty,
    php_float,
    php_float_str,
    php_int,
    php_round,
    php_str,
    player_url,
)
from .detailed_stats_gate import render_detailed_stats_gate


def _qv(value, default):
    return default if value is None else value


def _iter_values(value):
    return value.values() if isinstance(value, dict) else value


def render_vision_page(
    match: dict,
    radiant_players: list,
    dire_players: list,
    heroes: dict,
    items_by_id: dict,
) -> None:
    wards = build_vision_wards(radiant_players, dire_players, heroes)
    vision_players = build_vision_players(wards)
    duration = max(0, php_int(_qv(match.get("duration"), 0)))
    match_id = php_str(_qv(match.get("match_id"), ""))
    observer_img = get_item_img(42, items_by_id)
    sentry_img = get_item_img(43, items_by_id)
    render_detailed_stats_gate(match_id, "статистики вижена", len(wards) > 0)
    out('    <div data-stats-content ' + ("" if len(wards) > 0 else "hidden") + ">\n")
    out(
        '    <section class="vision-layout" data-vision-root>\n'
        '        <div class="vision-map-panel">\n'
        '            <div class="vision-map-toolbar">\n'
        '                <div>\n'
        '                    <div class="vision-title">Вижен</div>\n'
        '                    <div class="vision-subtitle" data-vision-summary>' + e(len(wards)) + ' установок за матч</div>\n'
        '                </div>\n'
        '                <div class="vision-legend" aria-label="Легенда">\n'
        '                    <span class="legend-item"><span class="legend-dot observer"></span> Observer</span>\n'
        '                    <span class="legend-item"><span class="legend-dot sentry"></span> Sentry</span>\n'
        '                    <span class="legend-item"><span class="legend-dot inactive"></span> Пропал</span>\n'
        '                </div>\n'
        '            </div>\n'
        '\n'
        '            <div class="vision-map-wrap">\n'
        '                <div class="vision-map" data-vision-map>\n'
    )
    for ward in wards:
        out(
            '                        <button\n'
            '                            class="ward-marker ' + e(ward["team"]) + " " + e(ward["kind"]) + '"\n'
            '                            type="button"\n'
            '                            style="left: ' + e(ward["left"]) + '%; top: ' + e(ward["top"]) + '%;"\n'
            '                            data-ward-id="' + e(ward["id"]) + '"\n'
            '                            aria-label="' + e(ward["label"]) + '"\n'
            '                            title="' + e(ward["label"]) + '"\n'
            '                        >\n'
            '                            <span class="ward-ring"></span>\n'
            '                            <img class="ward-eye" src="' + e(ward["icon"]) + '" alt="">\n'
            '                        </button>\n'
        )
    out(
        '                </div>\n'
        '            </div>\n'
        '        </div>\n'
        '\n'
        '        <aside class="vision-controls">\n'
        '            <div class="vision-time-card">\n'
        '                <div class="vision-time-header">\n'
        '                    <span data-time-title>За все время</span>\n'
        '                    <strong data-active-count>' + e(len(wards)) + '</strong>\n'
        '                </div>\n'
        '                <input class="vision-slider" type="range" min="0" max="' + e(duration) + '" value="0" step="1" data-time-slider>\n'
        '                <div class="vision-ticks" aria-hidden="true">\n'
        '                    <span>Все</span>\n'
        '                    <span>' + e(format_vision_time(int(duration // 3))) + '</span>\n'
        '                    <span>' + e(format_vision_time(int(duration * 2 // 3))) + '</span>\n'
        '                    <span>' + e(format_vision_time(duration)) + '</span>\n'
        '                </div>\n'
        '            </div>\n'
        '\n'
        '            <div class="vision-filter-grid">\n'
        '                <label class="vision-toggle radiant">\n'
        '                    <input type="checkbox" data-filter-team="radiant" checked>\n'
        '                    <span>Свет</span>\n'
        '                </label>\n'
        '                <label class="vision-toggle dire">\n'
        '                    <input type="checkbox" data-filter-team="dire" checked>\n'
        '                    <span>Тьма</span>\n'
        '                </label>\n'
        '                <label class="vision-toggle">\n'
        '                    <input type="checkbox" data-filter-kind="observer" checked>\n'
    )
    if observer_img:
        out('                    <img src="' + e(observer_img) + '" alt="">\n')
    out('                    <span>Observer</span>\n                </label>\n                <label class="vision-toggle">\n                    <input type="checkbox" data-filter-kind="sentry" checked>\n')
    if sentry_img:
        out('                    <img src="' + e(sentry_img) + '" alt="">\n')
    out(
        '                    <span>Sentry</span>\n'
        '                </label>\n'
        '            </div>\n'
        '\n'
        '            <div class="vision-stats">\n'
        '                <div><span>Поставлено</span><strong data-stat-total>' + e(len(wards)) + '</strong></div>\n'
        '                <div><span>Сломано</span><strong data-stat-killed>0</strong></div>\n'
        '                <div><span>Истекло</span><strong data-stat-expired>0</strong></div>\n'
        '            </div>\n'
        '\n'
        '            <div class="vision-player-filter">\n'
        '                <div class="vision-control-title">Игроки</div>\n'
        '                <div class="vision-player-list">\n'
    )
    for player in vision_players:
        out(
            '                        <label class="vision-player-toggle ' + e(player["team"]) + '">\n'
            '                            <input type="checkbox" data-filter-player="' + e(player["key"]) + '" checked>\n'
        )
        if player["hero_img"]:
            out('                            <img src="' + e(player["hero_img"]) + '" alt="">\n')
        out(
            '                            <span>' + e(player["owner"]) + '</span>\n'
            '                            <strong>' + e(player["total"]) + '</strong>\n'
            '                        </label>\n'
        )
    out(
        '                </div>\n'
        '            </div>\n'
        '        </aside>\n'
        '    </section>\n'
        '\n'
        '    <section class="vision-log-section">\n'
        '        <div class="team-header">\n'
        '            <div>\n'
        '                <span class="team-title">Журнал вардов</span>\n'
        '                <span class="team-subtitle"> - постановка, исчезновение и владелец</span>\n'
        '            </div>\n'
        '        </div>\n'
        '\n'
        '        <table class="overview-table vision-log-table">\n'
        '            <thead>\n'
        '                <tr>\n'
        '                    <th>Тип</th>\n'
        '                    <th>Владелец</th>\n'
        '                    <th class="col-center">Поставлен</th>\n'
        '                    <th class="col-center">Исчез</th>\n'
        '                    <th class="col-center">Длительность</th>\n'
        '                    <th>Статус</th>\n'
        '                    <th class="col-center">Координаты</th>\n'
        '                </tr>\n'
        '            </thead>\n'
        '            <tbody data-vision-log>\n'
    )
    for ward in wards:
        out(
            '                        <tr data-ward-row="' + e(ward["id"]) + '">\n'
            '                            <td>\n'
            '                                <span class="ward-type-cell ' + e(ward["kind"]) + '">\n'
            '                                    ' + e("Observer" if ward["kind"] == "observer" else "Sentry") + '\n'
            '                                </span>\n'
            '                            </td>\n'
            '                            <td>\n'
            '                                <div class="player-cell compact">\n'
        )
        if ward["hero_img"]:
            out('                                    <img class="hero-img" src="' + e(ward["hero_img"]) + '" alt="">\n')
        out('                                    <div class="player-info">\n')
        if not php_empty(ward.get("account_id")):
            out(
                '                                        <a class="player-name" href="' + e(player_url(ward["account_id"])) + '">'
                + e(ward["owner"]) + '</a>\n'
            )
        else:
            out('                                        <span class="player-name">' + e(ward["owner"]) + '</span>\n')
        out(
            '                                    <span class="' + e("radiant-title" if ward["team"] == "radiant" else "dire-title") + '">\n'
            '                                        ' + e("Свет" if ward["team"] == "radiant" else "Тьма") + '\n'
            '                                    </span>\n'
            '                                </div>\n'
            '                            </div>\n'
            '                        </td>\n'
            '                        <td class="col-center">' + e(format_vision_time(ward["placed"])) + '</td>\n'
        )
        if ward["removed"] is not None:
            out('                        <td class="col-center">' + e(format_vision_time(ward["removed"])) + '</td>\n')
        else:
            out('                        <td class="col-center">-</td>\n')
        out(
            '                        <td class="col-center">' + e(format_vision_time(ward["duration"])) + '</td>\n'
            '                        <td>' + e(ward["status_label"]) + '</td>\n'
            '                        <td class="col-center">' + e(ward["coords"]) + '</td>\n'
            '                    </tr>\n'
        )
    out(
        '            </tbody>\n'
        '        </table>\n'
        '    </section>\n'
        '    </div>\n'
        '\n'
        '    <script>\n'
        '        window.visionWards = ' + json_encode_html_safe(wards) + ';\n'
        '        window.visionDuration = ' + json_encode_html_safe(duration) + ';\n'
        '    </script>\n'
        '    <script src="' + e(asset_url("src/assets/vision.js")) + '"></script>\n    '
    )


def build_vision_wards(radiant_players: list, dire_players: list, heroes: dict) -> list:
    wards = []
    for team, players in (("radiant", radiant_players), ("dire", dire_players)):
        for player in _iter_values(players):
            wards.extend(collect_player_wards(player, team, "observer", "obs_log", "obs_left_log", heroes))
            wards.extend(collect_player_wards(player, team, "sentry", "sen_log", "sen_left_log", heroes))
    wards = sorted(wards, key=cmp_to_key(lambda a, b: php_int(a["placed"]) - php_int(b["placed"])))
    for index, ward in enumerate(wards):
        ward["id"] = "ward-" + str(index + 1)
    return wards


def build_vision_players(wards: list) -> list:
    players = {}
    for ward in wards:
        key = php_str(ward["owner_key"])
        if key not in players:
            players[key] = {
                "key": key,
                "owner": ward["owner"],
                "team": ward["team"],
                "hero_img": ward["hero_img"],
                "total": 0,
            }
        players[key]["total"] += 1

    values = list(players.values())
    def compare(a, b):
        if a["team"] != b["team"]:
            return -1 if a["team"] == "radiant" else 1
        return php_int(b["total"]) - php_int(a["total"])
    return sorted(values, key=cmp_to_key(compare))


def collect_player_wards(
    player: dict,
    team: str,
    kind: str,
    place_key: str,
    left_key: str,
    heroes: dict,
) -> list:
    placements_value = player.get(place_key)
    placements = placements_value if isinstance(placements_value, (list, dict)) else []
    left_value = player.get(left_key)
    left_logs = left_value if isinstance(left_value, (list, dict)) else []
    left_by_handle, left_by_key = {}, {}
    for left in _iter_values(left_logs):
        if not isinstance(left, dict):
            continue
        if left.get("ehandle") is not None:
            left_by_handle[php_str(left["ehandle"])] = left
        if left.get("key") is not None:
            left_by_key[php_str(left["key"])] = left
    owner = php_str(_qv(player.get("personaname"), _qv(player.get("name"), "Аноним")))
    owner_key = "slot-" + str(php_int(_qv(player.get("player_slot"), -1)))
    account_id = php_int(_qv(player.get("account_id"), 0))
    hero_id = php_int(_qv(player.get("hero_id"), 0))
    result = []
    for placement in _iter_values(placements):
        if not isinstance(placement, dict) or any(placement.get(key) is None for key in ("x", "y", "time")):
            continue
        left = None
        if placement.get("ehandle") is not None and php_str(placement["ehandle"]) in left_by_handle:
            left = left_by_handle[php_str(placement["ehandle"])]
        elif placement.get("key") is not None and php_str(placement["key"]) in left_by_key:
            left = left_by_key[php_str(placement["key"])]
        placed = php_int(placement["time"])
        removed = php_int(left["time"]) if left is not None and left.get("time") is not None else None
        duration = max(0, (_qv(removed, placed)) - placed)
        status = get_ward_status(kind, left, duration)
        x, y = php_float(placement["x"]), php_float(placement["y"])
        result.append({
            "id": "", "team": team, "kind": kind, "owner": owner, "owner_key": owner_key,
            "account_id": account_id, "hero_img": get_hero_img(hero_id, heroes),
            "icon": get_ward_icon(team, kind), "placed": placed, "removed": removed,
            "duration": duration, "status": status, "status_label": ward_status_label(status),
            "x": x, "y": y, "left": clamp_percent((x - 64) / 128 * 100),
            "top": clamp_percent((192 - y) / 128 * 100),
            "coords": "[" + php_float_str(php_round(x, 1)) + ", " + php_float_str(php_round(y, 1)) + "]",
            "label": ("Observer" if kind == "observer" else "Sentry") + ": " + owner + ", " + format_vision_time(placed),
        })
    return result


def get_ward_icon(team: str, kind: str) -> str:
    prefix = "goodguys" if team == "radiant" else "badguys"
    suffix = "observer" if kind == "observer" else "sentry"
    return asset_url(f"assets/vision/{prefix}_{suffix}.png")


def get_ward_status(kind: str, left: dict | None, duration: int) -> str:
    if left is None:
        return "active"
    natural_lifetime = 360 if kind == "observer" else 420
    if duration >= natural_lifetime - 5:
        return "expired"
    return "expired" if php_empty(left.get("attackername")) else "killed"


def ward_status_label(status: str) -> str:
    if status == "active":
        return "Стоял до конца данных"
    if status == "killed":
        return "Сломан"
    return "Истек"


def clamp_percent(value: float) -> float:
    return php_round(max(0, min(100, value)), 3)


def format_vision_time(seconds: int) -> str:
    sign = "-" if seconds < 0 else ""
    seconds = abs(seconds)
    minutes, rest = divmod(seconds, 60)
    # PHP floor() returns a float in concatenation; its string form is an integer here.
    return sign + php_float_str(float(minutes)) + ":" + f"{rest:02d}"
