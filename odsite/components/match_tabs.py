"""Shared match-tab helpers (ported from src/components/match_tabs.php)."""
from functools import cmp_to_key

from ..helpers import format_stat, get_hero_img, get_hero_name, player_url
from ..php import (JSON_UNESCAPED_SLASHES, JSON_UNESCAPED_UNICODE, e, empty, get, is_array, items, json_encode,
                   php_round, spaceship, to_bool, to_int, to_str, ucfirst, values)

MATCH_TAB_KEYS = ["benchmarks", "stats", "damage", "gold", "items", "graphs", "abilities", "objectives", "actions",
                  "teamfights", "fantasy", "chat", "story", "log", "compare"]
_TITLES = {"benchmarks": "Бенчмарки", "stats": "Показатели", "damage": "Урон", "gold": "Заработок",
           "items": "Предметы", "graphs": "Графики", "abilities": "Способности", "objectives": "Цели",
           "actions": "Действия", "teamfights": "Командные бои", "fantasy": "Фэнтези", "chat": "Чат",
           "story": "История", "log": "Журнал", "compare": "Сравнение"}


def match_tab_keys():
    return list(MATCH_TAB_KEYS)


def match_tab_title(tab: str) -> str:
    return _TITLES.get(tab, tab.upper())


def render_match_tab_section(title: str, subtitle: str, body) -> str:
    """body: callable returning HTML (PHP passed a closure that echoed)."""
    sub = f'<span class="text-muted"> - {e(subtitle)}</span>' if subtitle != "" else ""
    return f"""<section class="mb-5 rounded-lg border border-line bg-panel p-4">
        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">
            <div>
                <span class="text-base font-bold uppercase tracking-wide text-main">{e(title)}</span>
                {sub}
            </div>
        </div>
        {body()}
    </section>
"""


def render_player_match_cells(player, heroes) -> str:
    hero_img = get_hero_img(to_int(get(player, "hero_id", 0)), heroes)
    name = to_str(get(player, "personaname", get(player, "name", "Аноним")))
    img = f'<img class="hero-img" src="{e(hero_img)}" alt="">' if hero_img else ""
    if not empty(get(player, "account_id")):
        nm = f'<a class="player-name" href="{e(player_url(player["account_id"]))}">{e(name)}</a>'
    else:
        nm = f'<span class="player-name">{e(name)}</span>'
    return f"""<td>
        <div class="player-cell compact">
            {img}
            <div class="player-info">
                {nm}
                <span class="player-rank">{e(get_hero_name(to_int(get(player, 'hero_id', 0)), heroes))}</span>
            </div>
        </div>
    </td>
"""


def player_match_team_label(player) -> str:
    is_radiant = to_bool(player["isRadiant"]) if get(player, "isRadiant") is not None \
        else to_int(get(player, "player_slot", 0)) < 128
    return "Свет" if is_radiant else "Тьма"


def player_match_team_class(player) -> str:
    return "radiant-title" if player_match_team_label(player) == "Свет" else "dire-title"


def player_match_kda(player) -> float:
    deaths = max(1, to_int(get(player, "deaths", 0)))
    return (to_int(get(player, "kills", 0)) + to_int(get(player, "assists", 0))) / deaths


def render_metric_match_tab(players, heroes, columns: dict) -> str:
    first_key = next(iter(columns)) if columns else None
    players = sorted(values(players), key=cmp_to_key(
        lambda a, b: spaceship(to_int(get(b, first_key, 0)), to_int(get(a, first_key, 0)))))
    o = ['<table class="overview-table">', '<thead><tr><th>Игрок</th><th class="col-center">Команда</th>']
    o += [f'<th class="col-center">{e(label)}</th>' for label in columns.values()]
    o.append("</tr></thead><tbody>")
    for p in players:
        o.append("<tr>" + render_player_match_cells(p, heroes))
        o.append(f'<td class="col-center {e(player_match_team_class(p))}">{e(player_match_team_label(p))}</td>')
        o += [f'<td class="col-center">{e(format_stat(get(p, k, 0)))}</td>' for k in columns]
        o.append("</tr>")
    o.append("</tbody></table>")
    return "\n".join(o)


def _ev_time(ev):
    return to_int(get(ev, "time", get(ev, "start", 0)))


def render_events_match_tab(events, empty_message: str) -> str:
    if not is_array(events) or not events:
        return render_match_tab_empty(empty_message)
    events = sorted(values(events), key=cmp_to_key(lambda a, b: spaceship(_ev_time(a), _ev_time(b))))
    o = ['<table class="overview-table"><thead><tr><th class="col-center">Время</th><th>Тип</th><th>Данные</th></tr></thead><tbody>']
    for ev in events[:80]:
        o.append(f'<tr><td class="col-center">{e(format_match_tab_time(_ev_time(ev)))}</td>'
                 f'<td>{e(to_str(get(ev, "type", get(ev, "key", "event"))))}</td>'
                 f'<td><code>{e(json_encode(ev, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES))}</code></td></tr>')
    o.append("</tbody></table>")
    return "\n".join(o)


def fantasy_match_score(player) -> int:
    def n(k):
        v = get(player, k, 0)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else to_int(v)
    return int(php_round(n("kills") * 3 + n("assists") * 2 - n("deaths") + n("last_hits") / 10
                         + n("gold_per_min") / 20))


def format_match_tab_time(seconds: int) -> str:
    sign = "-" if seconds < 0 else ""
    seconds = abs(seconds)
    return f"{sign}{seconds // 60}:{seconds % 60:02d}"


def render_match_tab_empty(message: str) -> str:
    return f'<div class="empty-state"><span>{e(message)}</span></div>'


def match_build_slot_lookup(radiant_players, dire_players) -> dict:
    by_slot, by_pos = {}, {}
    for pos, p in enumerate(list(values(radiant_players)) + list(values(dire_players))):
        if is_array(p):
            if get(p, "player_slot") is not None:
                by_slot[to_int(p["player_slot"])] = p
            by_pos[pos] = p
    return {"by_slot": by_slot, "by_pos": by_pos}


def match_resolve_event_player(event, lookup, heroes):
    player = None
    if get(event, "player_slot") is not None:
        player = lookup["by_slot"].get(to_int(event["player_slot"]))
    if player is None and get(event, "slot") is not None:
        player = lookup["by_pos"].get(to_int(event["slot"]))
    if not is_array(player):
        return None
    hero_id = to_int(get(player, "hero_id", 0))
    is_radiant = to_bool(player["isRadiant"]) if get(player, "isRadiant") is not None \
        else to_int(get(player, "player_slot", 0)) < 128
    return {"hero_id": hero_id, "hero_name": get_hero_name(hero_id, heroes), "hero_img": get_hero_img(hero_id, heroes),
            "persona": to_str(get(player, "personaname", get(player, "name", get_hero_name(hero_id, heroes)))),
            "account_id": to_int(get(player, "account_id", 0)), "team": "radiant" if is_radiant else "dire"}


def match_team_label_from_num(team) -> str:
    team = to_int(team)
    return "Свет" if team == 2 else ("Тьма" if team == 3 else "")


def render_chat_messages_tab(chat, lookup, heroes) -> str:
    if not chat:
        return render_match_tab_empty("Чат матча недоступен.")
    chat = sorted(values(chat), key=cmp_to_key(lambda a, b: spaceship(to_int(get(a, "time", 0)), to_int(get(b, "time", 0)))))
    o = ['<div class="flex flex-col gap-1.5">']
    for ev in chat[:250]:
        who = match_resolve_event_player(ev, lookup, heroes)
        typ = to_str(get(ev, "type", ""))
        is_wheel = typ == "chatwheel"
        text = ("Фраза колеса чата #" + to_str(get(ev, "key", "?"))) if is_wheel else to_str(get(ev, "key", ""))
        team_class = "text-muted" if who is None else ("text-radiant" if who["team"] == "radiant" else "text-dire")
        o.append('<div class="flex items-start gap-2 rounded border border-line bg-black/10 px-2 py-1.5">')
        o.append(f'<span class="w-10 shrink-0 text-xs tabular-nums text-muted">{e(format_match_tab_time(to_int(get(ev, "time", 0))))}</span>')
        if who is not None and who["hero_img"]:
            o.append(f'<img class="chat-hero-img" src="{e(who["hero_img"])}" alt="" title="{e(who["hero_name"])}">')
        o.append('<div class="min-w-0">')
        if who is not None:
            o.append(f'<span class="font-semibold {e(team_class)}">{e(who["persona"])}</span>')
            o.append(f'<span class="text-xs text-muted"> · {e(who["hero_name"])}</span>')
        o.append(f'<div class="break-words {"italic text-muted" if is_wheel else "text-main"}">{e(text)}</div>')
        o.append("</div></div>")
    o.append("</div>")
    return "\n".join(o)


def humanize_match_event(event, lookup, heroes) -> dict:
    if get(event, "type") is None and is_array(get(event, "players")):
        deaths = to_int(get(event, "deaths", 0))
        return {"time": to_int(get(event, "start", 0)), "icon": "⚔️",
                "text": "Командный бой" + (f" · погибло героев: {deaths}" if deaths > 0 else ""), "team": ""}
    typ = to_str(get(event, "type", get(event, "key", "event")))
    who = match_resolve_event_player(event, lookup, heroes)
    actor = who["hero_name"] if who is not None else ""
    side = who["team"] if who is not None else ""
    team_num = match_team_label_from_num(get(event, "team"))
    t = to_int(get(event, "time", get(event, "start", 0)))

    def wa(base):
        return f"{base} — {actor}" if actor != "" else base

    def wt(base):
        return f"{base} ({team_num})" if team_num != "" else base

    table = {
        "CHAT_MESSAGE_FIRSTBLOOD": ("🩸", wa("Первая кровь"), side),
        "CHAT_MESSAGE_COURIER_LOST": ("📦", wt("Уничтожен курьер"), ""),
        "CHAT_MESSAGE_COURIER_RESPAWNED": ("📦", wt("Курьер возродился"), ""),
        "CHAT_MESSAGE_ROSHAN_KILL": ("🐉", wt("Повержен Рошан"), ""),
        "CHAT_MESSAGE_AEGIS": ("🟡", wa("Подобран Аегис"), side),
        "CHAT_MESSAGE_AEGIS_STOLEN": ("🟡", wa("Аегис украден"), side),
        "CHAT_MESSAGE_DENIED_AEGIS": ("🟡", wa("Аегис уничтожен"), side),
        "CHAT_MESSAGE_RUNE_PICKUP": ("🔮", wa("Подобрана руна"), side),
        "CHAT_MESSAGE_RUNE_BOTTLE": ("🔮", wa("Подобрана руна"), side),
        "CHAT_MESSAGE_TOWER_KILL": ("🏰", wt("Разрушена башня"), ""),
        "CHAT_MESSAGE_TOWER_DENY": ("🏰", wt("Башня уничтожена своими"), ""),
        "CHAT_MESSAGE_BARRACKS_KILL": ("🏯", "Разрушены казармы", ""),
        "building_kill": ("🏛️", match_humanize_building_name(to_str(get(event, "key", ""))), ""),
        "CHAT_MESSAGE_SUPER_CREEPS": ("👾", wt("Мега-крипы"), ""),
        "chat": ("💬", (actor + ": " if actor != "" else "") + to_str(get(event, "key", "")), side),
        "chatwheel": ("🗣️", (actor + ": " if actor != "" else "") + "фраза колеса чата", side),
    }
    if typ in table:
        icon, text, team = table[typ]
    else:
        clean = ucfirst(typ.replace("CHAT_MESSAGE_", "").replace("_", " ").lower())
        icon, text, team = "•", wa(clean), side
    return {"time": t, "icon": icon, "text": text, "team": team}


def match_humanize_building_name(key: str) -> str:
    if key == "":
        return "Уничтожено строение"
    side = "Света" if "goodguys" in key else ("Тьмы" if "badguys" in key else "")
    if "fort" in key:
        what = "Трон"
    elif "rax" in key or "melee" in key or "range" in key:
        what = "Казармы"
    elif "tower" in key:
        what = "Башня"
    else:
        what = "Строение"
    return "Разрушено: " + what + (" " + side if side != "" else "")


def render_timeline_events_tab(events, lookup, heroes, empty_message: str) -> str:
    if not events:
        return render_match_tab_empty(empty_message)
    rows = [humanize_match_event(ev, lookup, heroes) for ev in values(events) if is_array(ev)]
    rows.sort(key=cmp_to_key(lambda a, b: spaceship(a["time"], b["time"])))
    o = ['<div class="flex flex-col">']
    for r in rows:
        accent = "border-l-radiant" if r["team"] == "radiant" else ("border-l-dire" if r["team"] == "dire" else "border-l-line")
        o.append(f'<div class="flex items-center gap-2 border-l-2 {e(accent)} py-1 pl-3">'
                 f'<span class="w-10 shrink-0 text-xs tabular-nums text-muted">{e(format_match_tab_time(to_int(r["time"])))}</span>'
                 f'<span class="w-5 shrink-0 text-center">{r["icon"]}</span>'
                 f'<span class="text-main">{e(r["text"])}</span></div>')
    o.append("</div>")
    return "\n".join(o)
