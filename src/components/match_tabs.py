"""Port of src/components/match_tabs.php (match-tab chrome and shared helpers).

Rendered through out() exactly like PHP echoes; the emitted HTML is byte-identical
to the PHP templates (modulo PHP template line endings, normalized to \\n).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from functools import cmp_to_key

from ..core import out
from ..helpers import (
    e,
    format_stat,
    get_hero_img,
    get_hero_name,
    php_empty,
    php_float,
    php_float_str,
    php_int,
    php_round,
    php_str,
    player_url,
)

_TAB_TITLES = {
    "benchmarks": "Бенчмарки",
    "stats": "Показатели",
    "damage": "Урон",
    "gold": "Заработок",
    "items": "Предметы",
    "graphs": "Графики",
    "abilities": "Способности",
    "objectives": "Цели",
    "actions": "Действия",
    "teamfights": "Командные бои",
    "fantasy": "Фэнтези",
    "chat": "Чат",
    "story": "История",
    "log": "Журнал",
    "compare": "Сравнение",
}


def match_tab_keys() -> list[str]:
    return [
        "benchmarks",
        "stats",
        "damage",
        "gold",
        "items",
        "graphs",
        "abilities",
        "objectives",
        "actions",
        "teamfights",
        "fantasy",
        "chat",
        "story",
        "log",
        "compare",
    ]


def match_tab_title(tab: str) -> str:
    return _TAB_TITLES.get(tab, tab.upper())


def _cmp_int_desc(key: str):
    # static fn (array $a, array $b): int => ((int) ($b[$key] ?? 0)) <=> ((int) ($a[$key] ?? 0))
    def compare(a, b) -> int:
        return php_int(b.get(key)) - php_int(a.get(key))

    return compare


def _cmp_time(a, b) -> int:
    return php_int(a.get("time")) - php_int(b.get("time"))


def render_match_tab_section(title: str, subtitle: str, body: Callable[[], object]) -> None:
    # PHP: $body() echoes inline; the Python body may either emit through out()
    # itself (returning None) or return a string that we render via out(body()).
    out(
        '    <section class="mb-5 rounded-lg border border-line bg-panel p-4">\n'
        '        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">\n'
        "            <div>\n"
        '                <span class="text-base font-bold uppercase tracking-wide text-main">'
        + e(title)
        + "</span>\n"
        "                "
    )
    if subtitle != "":
        out('<span class="text-muted"> - ' + e(subtitle) + "</span>")
    out(
        "            </div>\n"
        "        </div>\n"
        "        "
    )
    body_result = body()
    if body_result is not None:
        out(body_result)
    out("    </section>\n    ")


def render_player_match_cells(player: dict, heroes: dict) -> None:
    hero_img = get_hero_img(php_int(player.get("hero_id")), heroes)
    name_value = player.get("personaname")
    if name_value is None:
        name_value = player.get("name")
    if name_value is None:
        name_value = "Аноним"
    name = php_str(name_value)
    out("    <td>\n")
    out('        <div class="player-cell compact">\n')
    out("            ")
    if hero_img:
        out('<img class="hero-img" src="' + e(hero_img) + '" alt="">')
    out('            <div class="player-info">\n                ')
    if not php_empty(player.get("account_id")):
        out(
            '                    <a class="player-name" href="'
            + e(player_url(player["account_id"]))
            + '">'
            + e(name)
            + "</a>\n"
            "                "
        )
    else:
        out('                    <span class="player-name">' + e(name) + "</span>\n" "                ")
    out(
        "                <span class=\"player-rank\">"
        + e(get_hero_name(php_int(player.get("hero_id")), heroes))
        + "</span>\n"
        "            </div>\n"
        "        </div>\n"
        "    </td>\n"
        "    "
    )


def player_match_team_label(player: dict) -> str:
    is_radiant_raw = player.get("isRadiant")
    if "isRadiant" in player and player["isRadiant"] is not None:
        is_radiant = not php_empty(player["isRadiant"])
    else:
        is_radiant = php_int(player.get("player_slot")) < 128
    return "Свет" if is_radiant else "Тьма"


def player_match_team_class(player: dict) -> str:
    return "radiant-title" if player_match_team_label(player) == "Свет" else "dire-title"


def player_match_kda(player: dict) -> float:
    deaths = max(1, php_int(player.get("deaths")))
    return (php_int(player.get("kills")) + php_int(player.get("assists"))) / deaths


def render_metric_match_tab(players: list, heroes: dict, columns: dict) -> None:
    first_key = next(iter(columns), None)
    # PHP usort() works on a local copy of the array — sort our own copy too.
    players = sorted(players, key=cmp_to_key(_cmp_int_desc(first_key)))
    out('    <table class="overview-table">\n')
    out("        <thead><tr><th>Игрок</th><th class=\"col-center\">Команда</th>")
    for label in columns.values():
        out('<th class="col-center">' + e(label) + "</th>")
    out("</tr></thead>\n")
    out("        <tbody>\n")
    out("        ")
    for player in players:
        out("            <tr>\n                ")
        render_player_match_cells(player, heroes)
        out(
            '                <td class="col-center '
            + e(player_match_team_class(player))
            + '">'
            + e(player_match_team_label(player))
            + "</td>\n"
            "                "
        )
        for key, label in columns.items():
            value = player.get(key)
            if value is None:
                value = 0
            out('<td class="col-center">' + e(format_stat(value)) + "</td>")
        out("            </tr>\n        ")
    out("        </tbody>\n    </table>\n    ")


def render_events_match_tab(events, empty_message: str) -> None:
    if not isinstance(events, (list, dict)) or len(events) == 0:
        render_match_tab_empty(empty_message)
        return
    if isinstance(events, dict):
        events = list(events.values())

    # PHP: (int)($a['time'] ?? $a['start'] ?? 0)
    def event_time(event: dict) -> int:
        value = event.get("time")
        if value is None:
            value = event.get("start")
        if value is None:
            value = 0
        return php_int(value)

    events = sorted(events, key=cmp_to_key(lambda a, b: event_time(a) - event_time(b)))

    out(
        '    <table class="overview-table"><thead><tr><th class="col-center">Время</th><th>Тип</th><th>Данные</th></tr></thead><tbody>\n'
        "    "
    )
    for event in events[:80]:
        event_type = event.get("type")
        if event_type is None:
            event_type = event.get("key")
        if event_type is None:
            event_type = "event"
        out(
            "        <tr><td class=\"col-center\">"
            + e(format_match_tab_time(event_time(event)))
            + "</td><td>"
            + e(php_str(event_type))
            + '</td><td><code>'
            + e(_json_encode_php(event))
            + "</code></td></tr>\n"
            "    "
        )
    out("    </tbody></table>\n    ")


def fantasy_match_score(player: dict) -> int:
    def nonzero(key: str):
        value = player.get(key)
        if value is None:
            value = 0
        return php_float(value)

    total = (
        nonzero("kills") * 3
        + nonzero("assists") * 2
        - nonzero("deaths")
        + nonzero("last_hits") / 10
        + nonzero("gold_per_min") / 20
    )
    return php_int(php_round(total))


def format_match_tab_time(seconds: int) -> str:
    seconds = php_int(seconds)
    sign = "-" if seconds < 0 else ""
    seconds = abs(seconds)
    minutes, rest = divmod(seconds, 60)
    # PHP: $sign . floor($seconds / 60) . ':' . str_pad((string)($seconds % 60), 2, '0', STR_PAD_LEFT)
    return sign + php_float_str(float(minutes)) + ":" + f"{rest:02d}"


def render_match_tab_empty(message: str) -> None:
    out('<div class="empty-state"><span>' + e(message) + "</span></div>")


def match_build_slot_lookup(radiant_players: list, dire_players: list) -> dict:
    by_slot: dict = {}
    by_pos: dict = {}
    pos = 0
    for player in list(radiant_players) + list(dire_players):
        if isinstance(player, dict):
            if "player_slot" in player and player["player_slot"] is not None:
                by_slot[php_int(player["player_slot"])] = player
            by_pos[pos] = player
        pos += 1
    return {"by_slot": by_slot, "by_pos": by_pos}


def match_resolve_event_player(event: dict, lookup: dict, heroes: dict) -> dict | None:
    player = None
    if "player_slot" in event and event["player_slot"] is not None:
        player = lookup["by_slot"].get(php_int(event["player_slot"]))
    if player is None and "slot" in event and event["slot"] is not None:
        player = lookup["by_pos"].get(php_int(event["slot"]))
    if not isinstance(player, dict):
        return None
    hero_id = php_int(player.get("hero_id"))
    if "isRadiant" in player and player["isRadiant"] is not None:
        is_radiant = not php_empty(player["isRadiant"])
    else:
        is_radiant = php_int(player.get("player_slot")) < 128
    persona = player.get("personaname")
    if persona is None:
        persona = player.get("name")
    if persona is None:
        persona = get_hero_name(hero_id, heroes)
    account_id_value = player.get("account_id")
    if account_id_value is None:
        account_id_value = 0
    return {
        "hero_id": hero_id,
        "hero_name": get_hero_name(hero_id, heroes),
        "hero_img": get_hero_img(hero_id, heroes),
        "persona": php_str(persona),
        "account_id": php_int(account_id_value),
        "team": "radiant" if is_radiant else "dire",
    }


def match_team_label_from_num(team) -> str:
    team = php_int(team)
    if team == 2:
        return "Свет"
    if team == 3:
        return "Тьма"
    return ""


def render_chat_messages_tab(chat: list, lookup: dict, heroes: dict) -> None:
    if chat == []:
        render_match_tab_empty("Чат матча недоступен.")
        return
    chat = sorted(chat, key=cmp_to_key(_cmp_time))
    out('    <div class="flex flex-col gap-1.5">\n')
    for event in chat[:250]:
        who = match_resolve_event_player(event, lookup, heroes)
        type_value = event.get("type")
        if type_value is None:
            type_value = ""
        type_ = php_str(type_value)
        is_wheel = type_ == "chatwheel"
        if is_wheel:
            key_value = event.get("key")
            if key_value is None:
                key_value = "?"
            text = "Фраза колеса чата #" + php_str(key_value)
        else:
            key_value = event.get("key")
            if key_value is None:
                key_value = ""
            text = php_str(key_value)
        if who is None:
            team_class = "text-muted"
        else:
            team_class = "text-radiant" if who["team"] == "radiant" else "text-dire"
        out(
            '                                <div class="flex items-start gap-2 rounded border border-line bg-black/10 px-2 py-1.5">\n'
            '                <span class="w-10 shrink-0 text-xs tabular-nums text-muted">'
            + e(format_match_tab_time(php_int(event.get("time"))))
            + "</span>\n"
        )
        if who is not None and not php_empty(who["hero_img"]):
            out(
                '                                    <img class="chat-hero-img" src="'
                + e(who["hero_img"])
                + '" alt="" title="'
                + e(who["hero_name"])
                + '">\n'
            )
        out('                                <div class="min-w-0">\n')
        if who is not None:
            out(
                '                                            <span class="font-semibold '
                + e(team_class)
                + '">'
                + e(who["persona"])
                + "</span>\n"
                '                        <span class="text-xs text-muted"> · '
                + e(who["hero_name"])
                + "</span>\n"
            )
        out(
            '                                        <div class="break-words '
            + ("italic text-muted" if is_wheel else "text-main")
            + '">'
            + e(text)
            + "</div>\n"
            "                </div>\n"
            "            </div>\n"
        )
    out("            </div>\n    ")


def humanize_match_event(event: dict, lookup: dict, heroes: dict) -> dict:
    # Тимфайты приходят без поля type, но с массивом players и start.
    has_type = "type" in event and event["type"] is not None
    has_players_array = (
        "players" in event
        and event["players"] is not None
        and isinstance(event["players"], (list, dict))
    )
    if not has_type and has_players_array:
        deaths = php_int(event.get("deaths"))
        return {
            "time": php_int(event.get("start")),
            "icon": "⚔️",
            "text": "Командный бой" + ((" · погибло героев: " + str(deaths)) if deaths > 0 else ""),
            "team": "",
        }
    return _humanize_regular(event, lookup, heroes)


def _humanize_regular(event: dict, lookup: dict, heroes: dict) -> dict:
    type_value = event.get("type")
    if type_value is None:
        type_value = event.get("key")
    if type_value is None:
        type_value = "event"
    type_ = php_str(type_value)
    who = match_resolve_event_player(event, lookup, heroes)
    actor = who["hero_name"] if who is not None else ""
    team_side = who["team"] if who is not None else ""
    team_num_label = match_team_label_from_num(event.get("team"))

    def event_time() -> int:
        value = event.get("time")
        if value is None:
            value = event.get("start")
        if value is None:
            value = 0
        return php_int(value)

    def with_actor(base: str) -> str:
        return base + " — " + actor if actor != "" else base

    def with_team(base: str) -> str:
        return base + " (" + team_num_label + ")" if team_num_label != "" else base

    time = event_time()

    if type_ == "CHAT_MESSAGE_FIRSTBLOOD":
        return {"time": time, "icon": "🩸", "text": with_actor("Первая кровь"), "team": team_side}
    if type_ == "CHAT_MESSAGE_COURIER_LOST":
        return {"time": time, "icon": "📦", "text": with_team("Уничтожен курьер"), "team": ""}
    if type_ == "CHAT_MESSAGE_COURIER_RESPAWNED":
        return {"time": time, "icon": "📦", "text": with_team("Курьер возродился"), "team": ""}
    if type_ == "CHAT_MESSAGE_ROSHAN_KILL":
        return {"time": time, "icon": "🐉", "text": with_team("Повержен Рошан"), "team": ""}
    if type_ == "CHAT_MESSAGE_AEGIS":
        return {"time": time, "icon": "🟡", "text": with_actor("Подобран Аегис"), "team": team_side}
    if type_ == "CHAT_MESSAGE_AEGIS_STOLEN":
        return {"time": time, "icon": "🟡", "text": with_actor("Аегис украден"), "team": team_side}
    if type_ == "CHAT_MESSAGE_DENIED_AEGIS":
        return {"time": time, "icon": "🟡", "text": with_actor("Аегис уничтожен"), "team": team_side}
    if type_ in ("CHAT_MESSAGE_RUNE_PICKUP", "CHAT_MESSAGE_RUNE_BOTTLE"):
        return {"time": time, "icon": "🔮", "text": with_actor("Подобрана руна"), "team": team_side}
    if type_ == "CHAT_MESSAGE_TOWER_KILL":
        return {"time": time, "icon": "🏰", "text": with_team("Разрушена башня"), "team": ""}
    if type_ == "CHAT_MESSAGE_TOWER_DENY":
        return {"time": time, "icon": "🏰", "text": with_team("Башня уничтожена своими"), "team": ""}
    if type_ == "CHAT_MESSAGE_BARRACKS_KILL":
        return {"time": time, "icon": "🏯", "text": "Разрушены казармы", "team": ""}
    if type_ == "building_kill":
        key_value = event.get("key")
        if key_value is None:
            key_value = ""
        return {
            "time": time,
            "icon": "🏛️",
            "text": match_humanize_building_name(php_str(key_value)),
            "team": "",
        }
    if type_ == "CHAT_MESSAGE_SUPER_CREEPS":
        return {"time": time, "icon": "👾", "text": with_team("Мега-крипы"), "team": ""}
    if type_ == "chat":
        key_value = event.get("key")
        if key_value is None:
            key_value = ""
        return {
            "time": time,
            "icon": "💬",
            "text": (actor + ": " if actor != "" else "") + php_str(key_value),
            "team": team_side,
        }
    if type_ == "chatwheel":
        return {
            "time": time,
            "icon": "🗣️",
            "text": (actor + ": " if actor != "" else "") + "фраза колеса чата",
            "team": team_side,
        }
    clean = _ucfirst(type_.replace("CHAT_MESSAGE_", "").replace("_", " ").lower())
    return {"time": time, "icon": "•", "text": with_actor(clean), "team": team_side}


def _ucfirst(text: str) -> str:
    """PHP ucfirst(): uppercases only the first character."""
    return text[:1].upper() + text[1:]


def _json_float(value: float) -> str:
    """PHP json_encode() float rendering (serialize_precision=-1): shortest
    round-trip digits, no trailing '.0', scientific notation only outside
    decimal exponents [-4..16], lowercase 'e' with explicit sign, and '' for
    non-finite (PHP json_encode returns false there, echo prints nothing)."""
    if value != value or value in (float("inf"), float("-inf")):
        return ""
    from decimal import Decimal

    text = repr(value)
    if "e" in text:
        mantissa, _, exponent = text.partition("e")
        decimal_exponent = int(exponent)
        if -5 < decimal_exponent < 17:
            plain = format(Decimal(text), "f")
            if plain.endswith(".0"):
                plain = plain[:-2]
            return plain
        sign = "+" if exponent.startswith("+") else ("-" if exponent.startswith("-") else "")
        digits = exponent.lstrip("+-").lstrip("0") or "0"
        if "." not in mantissa:
            mantissa += ".0"
        return mantissa + "e" + sign + digits
    if text.endswith(".0"):
        text = text[:-2]
    return text


def _json_encode_php(obj) -> str:
    """PHP json_encode(..., JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) with
    PHP float formatting. Strings/bools/null/int lists/dicts are identical to
    json.dumps with ensure_ascii=False; floats go through _json_float."""
    markers = []

    def transform(value):
        if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
            return value
        if isinstance(value, float):
            markers.append(_json_float(value))
            return "\ue000" + str(len(markers) - 1) + "\ue001"
        if isinstance(value, dict):
            return {key: transform(item) for key, item in value.items()}
        if isinstance(value, list):
            return [transform(item) for item in value]
        raise TypeError("unsupported JSON value")

    text = json.dumps(transform(obj), ensure_ascii=False, separators=(",", ":"))
    for index, replacement in enumerate(markers):
        text = text.replace('"\ue000' + str(index) + '\ue001"', replacement)
    return text


def match_humanize_building_name(key: str) -> str:
    if key == "":
        return "Уничтожено строение"
    if "goodguys" in key:
        side = "Света"
    elif "badguys" in key:
        side = "Тьмы"
    else:
        side = ""
    if "fort" in key:
        what = "Трон"
    elif "rax" in key or "melee" in key or "range" in key:
        what = "Казармы"
    elif "tower" in key:
        what = "Башня"
    else:
        what = "Строение"
    return "Разрушено: " + what + ((" " + side) if side != "" else "")


def render_timeline_events_tab(events: list, lookup: dict, heroes: dict, empty_message: str) -> None:
    if events == []:
        render_match_tab_empty(empty_message)
        return
    rows = [humanize_match_event(event, lookup, heroes) for event in events if isinstance(event, dict)]
    rows = sorted(rows, key=cmp_to_key(lambda a, b: php_int(a["time"]) - php_int(b["time"])))
    out('    <div class="flex flex-col">\n')
    for row in rows:
        accent = (
            "border-l-radiant"
            if row["team"] == "radiant"
            else ("border-l-dire" if row["team"] == "dire" else "border-l-line")
        )
        out(
            "                                <div class=\"flex items-center gap-2 border-l-2 "
            + e(accent)
            + " py-1 pl-3\">\n"
            '                <span class="w-10 shrink-0 text-xs tabular-nums text-muted">'
            + e(format_match_tab_time(php_int(row["time"])))
            + "</span>\n"
            '                <span class="w-5 shrink-0 text-center">'
            + php_str(row["icon"])
            + "</span>\n"
            '                <span class="text-main">'
            + e(row["text"])
            + "</span>\n"
            "            </div>\n"
        )
    out("            </div>\n    ")
