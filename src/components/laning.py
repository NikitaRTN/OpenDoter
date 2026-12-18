"""Port of src/components/laning.php."""

from __future__ import annotations

from functools import cmp_to_key

from ..core import out
from ..helpers import (
    e,
    get_hero_img,
    get_hero_name,
    number_format,
    php_empty,
    php_float,
    php_float_str,
    php_int,
    php_round,
    php_str,
    player_url,
)
from .detailed_stats_gate import render_detailed_stats_gate
from .match_tabs import render_match_tab_section


def _qv(value, default):
    return default if value is None else value


def _iter_values(value):
    return value.values() if isinstance(value, dict) else value


def _number_format_grouped(value: int) -> str:
    text = number_format(value, 0)
    negative = text.startswith("-")
    if negative:
        text = text[1:]
    chunks = []
    while len(text) > 3:
        chunks.insert(0, text[-3:])
        text = text[:-3]
    chunks.insert(0, text)
    return ("-" if negative else "") + " ".join(chunks)


def render_laning_page(match: dict, radiant_players: list, dire_players: list, heroes: dict) -> None:
    laning = build_laning_analysis(radiant_players, dire_players, heroes)
    match_id = php_str(_qv(match.get("match_id"), ""))
    jungle = laning["jungle"]
    has_data = bool(laning["lanes"] or jungle["radiant"] or jungle["dire"])
    control = laning["control"]
    won = laning["lanes_won"]
    render_detailed_stats_gate(match_id, "статистики лейнинга", has_data)
    out('    <div data-stats-content ' + ("" if has_data else "hidden") + ">\n        ")
    render_match_tab_section(
        "Лейнинг",
        "первые 10 минут — кто и насколько уверенно выиграл свою линию",
        lambda: render_laning_summary(won, control),
    )
    for lane in laning["lanes"]:
        render_laning_lane_section(lane, heroes)
    render_laning_jungle_section(jungle, heroes)
    out("    </div>\n    ")


def render_laning_summary(won: dict, control: dict) -> None:
    out(
        '    <div class="laning-score">\n'
        '        <div class="laning-score-item radiant">\n'
        '            <span class="laning-score-num">' + e(str(won["radiant"])) + '</span>\n'
        '            <span>линий у Света</span>\n'
        '        </div>\n'
        '        <div class="laning-score-item dire">\n'
        '            <span class="laning-score-num">' + e(str(won["dire"])) + '</span>\n'
        '            <span>линий у Тьмы</span>\n'
        '        </div>\n'
        '    </div>\n'
        '\n'
        '    <div class="laning-control">\n'
        '        <div class="laning-control-head">\n'
        '            <span class="laning-control-title">Общий контроль линий</span>\n'
        '            <span class="laning-control-vals"><b class="r">' + e(str(control["radiant"])) + '%</b> Свет · <b class="d">' + e(str(control["dire"])) + '%</b> Тьма</span>\n'
        '        </div>\n'
        '        <div class="laning-bar">\n'
        '            <div class="laning-bar-seg radiant" style="width: ' + e(str(control["radiant"])) + '%"></div>\n'
        '            <div class="laning-bar-seg dire" style="width: ' + e(str(control["dire"])) + '%"></div>\n'
        '        </div>\n'
        '    </div>\n    '
    )


def render_laning_lane_section(lane: dict, heroes: dict) -> None:
    radiant = lane["radiant"]
    dire = lane["dire"]
    r_pct = max(0, min(100, php_int(php_round(php_float(_qv(lane.get("radiant_pct"), 50))))))
    d_pct = 100 - r_pct

    def total(players, key):
        return sum(php_int(_qv(player.get(key), 0)) for player in _iter_values(players))

    r_lh, d_lh = total(radiant, "lh10"), total(dire, "lh10")
    r_gold, d_gold = total(radiant, "gold"), total(dire, "gold")
    r_xp, d_xp = total(radiant, "xp"), total(dire, "xp")
    chart = laning_gold_diff_chart(
        laning_side_series(radiant, "gold_series"),
        laning_side_series(dire, "gold_series"),
    )
    out(
        '    <section class="mb-5 rounded-lg border border-line bg-panel p-4">\n'
        '        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">\n'
        '            <div>\n'
        '                <span class="text-base font-bold uppercase tracking-wide text-main">' + e(lane["name"]) + '</span>\n'
        '                <span class="text-muted"> - первые 10 минут</span>\n'
        '            </div>\n'
        '            <span class="laning-verdict ' + e(lane["winner"]) + '">' + e(lane["winner_label"]) + '</span>\n'
        '        </div>\n'
        '\n'
        '        <div class="laning-control">\n'
        '            <div class="laning-control-head">\n'
        '                <span class="laning-control-title">Контроль линии</span>\n'
        '                <span class="laning-control-vals"><b class="r">' + e(str(r_pct)) + '%</b> Свет · <b class="d">' + e(str(d_pct)) + '%</b> Тьма</span>\n'
        '            </div>\n'
        '            <div class="laning-bar">\n'
        '                <div class="laning-bar-seg radiant" style="width: ' + e(str(r_pct)) + '%"></div>\n'
        '                <div class="laning-bar-seg dire" style="width: ' + e(str(d_pct)) + '%"></div>\n'
        '            </div>\n'
        '        </div>\n'
    )
    if php_empty(radiant) and php_empty(dire):
        out('\n            <div class="empty-state">Нет данных по этой линии.</div>\n        ')
    else:
        out(
            '\n            <table class="overview-table">\n'
            '                <thead>\n'
            '                    <tr>\n'
            '                        <th>Игрок</th>\n'
            '                        <th class="col-center">Команда</th>\n'
            '                        <th class="col-center">Ур.</th>\n'
            '                        <th class="col-center">У / С</th>\n'
            '                        <th class="col-center">LH10</th>\n'
            '                        <th class="col-center">Денаи10</th>\n'
            '                        <th class="col-center">GPM10</th>\n'
            '                        <th class="col-center">XPM10</th>\n'
            '                        <th class="col-center" title="Насколько игрок сильнее или слабее среднего по линии">Adv%</th>\n'
            '                    </tr>\n'
            '                </thead>\n'
            '                <tbody>\n'
        )
        for player in _iter_values(radiant):
            render_laning_player_row(player, "radiant", heroes)
        for player in _iter_values(dire):
            render_laning_player_row(player, "dire", heroes)
        out('                </tbody>\n            </table>\n        ')
    out(
        '\n        <div class="team-header laning-vs-heading" style="margin-top: 18px;">\n'
        '            <div>\n'
        '                <span class="team-title">Сравнение к 10-й минуте</span>\n'
        '            </div>\n'
        '        </div>\n'
        '        <div class="laning-vs">\n'
    )
    render_laning_vs_bar("Добито крипов", r_lh, d_lh, "Суммарно добитых крипов командой к 10-й минуте")
    render_laning_vs_bar("Золото", r_gold, d_gold, "Суммарное золото команды к 10-й минуте")
    render_laning_vs_bar("Опыт", r_xp, d_xp, "Суммарный опыт команды к 10-й минуте")
    out('        </div>\n')
    if chart != "":
        out(
            '\n        <div class="laning-chart-wrap">\n'
            '                <div class="laning-chart-cap">Перевес по золоту по ходу линии</div>\n'
            '                <span class="laning-chart-tag top">▲ Свет впереди</span>\n'
            '                ' + chart + '\n'
            '                <span class="laning-chart-tag bottom">▼ Тьма впереди</span>\n'
            '                <div class="laning-chart-axis"><span>0 мин</span><span>5 мин</span><span>10 мин</span></div>\n'
            '            </div>\n'
        )
    out('    </section>\n    ')


def render_laning_jungle_section(jungle: dict, heroes: dict) -> None:
    radiant = jungle.get("radiant") or []
    dire = jungle.get("dire") or []
    if php_empty(radiant) and php_empty(dire):
        return
    out(
        '    <section class="mb-5 rounded-lg border border-line bg-panel p-4">\n'
        '        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">\n'
        '            <div>\n'
        '                <span class="text-base font-bold uppercase tracking-wide text-main">Лес и роуминг</span>\n'
        '                <span class="text-muted"> - вне стандартных линий</span>\n'
        '            </div>\n'
        '        </div>\n'
        '        <table class="overview-table">\n'
        '            <thead>\n'
        '                <tr>\n'
        '                    <th>Игрок</th>\n'
        '                    <th class="col-center">Команда</th>\n'
        '                    <th class="col-center">Ур.</th>\n'
        '                    <th class="col-center">У / С</th>\n'
        '                    <th class="col-center">LH10</th>\n'
        '                    <th class="col-center">Денаи10</th>\n'
        '                    <th class="col-center">GPM10</th>\n'
        '                    <th class="col-center">XPM10</th>\n'
        '                </tr>\n'
        '            </thead>\n'
        '            <tbody>\n'
    )
    for player in _iter_values(radiant):
        render_laning_player_row(player, "radiant", heroes)
    for player in _iter_values(dire):
        render_laning_player_row(player, "dire", heroes)
    out('            </tbody>\n        </table>\n    </section>\n    ')


def render_laning_player_row(p: dict, team: str, heroes: dict) -> None:
    is_radiant = team == "radiant"
    adv = php_int(_qv(p.get("advantage"), 0))
    adv_class = "positive" if adv > 0 else ("negative" if adv < 0 else "neutral")
    hero_id = php_int(_qv(p.get("hero_id"), 0))
    out(
        '    <tr>\n'
        '        <td>\n'
        '            <div class="player-cell">\n'
    )
    if not php_empty(p.get("hero_img")):
        out('                <img class="hero-img" src="' + e(p["hero_img"]) + '" alt="">\n')
    else:
        out('                <span class="missing-asset">Нет героя</span>\n')
    out('                <div class="player-info">\n')
    if not php_empty(p.get("account_id")):
        out(
            '                    <a class="player-name" href="' + e(player_url(p["account_id"])) + '">'
            + e(p.get("name")) + '</a>\n'
        )
    else:
        out('                    <span class="player-name">' + e(p.get("name")) + '</span>\n')
    out(
        '                    <span class="laning-player-sub">' + e(get_hero_name(hero_id, heroes)) + '</span>\n'
        '                </div>\n'
        '            </div>\n'
        '        </td>\n'
        '        <td class="col-center ' + ("radiant-title" if is_radiant else "dire-title") + '">'
        + ("Свет" if is_radiant else "Тьма") + '</td>\n'
        '        <td class="col-center">' + e(str(_qv(p.get("level"), 0))) + '</td>\n'
        '        <td class="col-center" title="Убийства / смерти за первые 10 минут матча">'
    )
    kills, deaths = p.get("kills"), p.get("deaths")
    if kills is None or deaths is None:
        out("—")
    else:
        out(e(str(kills)) + " / " + e(str(deaths)))
    out(
        '</td>\n'
        '        <td class="col-center">' + e(str(_qv(p.get("lh10"), 0))) + '</td>\n'
        '        <td class="col-center">' + e(str(_qv(p.get("dn10"), 0))) + '</td>\n'
        '        <td class="col-center">' + e(str(_qv(p.get("gpm10"), 0))) + '</td>\n'
        '        <td class="col-center">' + e(str(_qv(p.get("xpm10"), 0))) + '</td>\n'
        '        <td class="col-center laning-adv ' + e(adv_class) + '" title="Насколько игрок сильнее или слабее среднего по линии">\n'
    )
    if adv == 0:
        out('            —\n')
    else:
        out('            ' + (("+" if adv > 0 else "") + e(str(adv)) + "%") + '\n')
    out('        </td>\n    </tr>\n    ')


def render_laning_vs_bar(label: str, r: int, d: int, hint: str) -> None:
    max_value = max(1, r, d)
    r_pct = php_round(r / max_value * 100, 1)
    d_pct = php_round(d / max_value * 100, 1)
    r_pct_str, d_pct_str = php_float_str(r_pct), php_float_str(d_pct)
    lead = "draw" if r == d else ("radiant" if r > d else "dire")
    leader = "Ровно" if lead == "draw" else ("Свет впереди" if lead == "radiant" else "Тьма впереди")
    out(
        '    <div class="laning-vs-card ' + e(lead) + '" title="' + e(hint) + '">\n'
        '        <div class="laning-vs-card-head">\n'
        '            <span class="laning-vs-title">' + e(label) + '</span>\n'
        '            <span class="laning-vs-leader ' + e(lead) + '">\n'
        '                ' + leader + '\n'
        '            </span>\n'
        '        </div>\n'
        '\n'
        '        <div class="laning-vs-side radiant">\n'
        '            <div class="laning-vs-side-head">\n'
        '                <span class="laning-vs-team">Свет</span>\n'
        '                <b class="laning-vs-value">' + e(_number_format_grouped(r)) + '</b>\n'
        '            </div>\n'
        '            <div class="laning-vs-track" aria-label="' + e(label) + ', Свет">\n'
        '                <div class="laning-vs-fill r" style="width: ' + e(r_pct_str) + '%"></div>\n'
        '            </div>\n'
        '        </div>\n'
        '\n'
        '        <div class="laning-vs-side dire">\n'
        '            <div class="laning-vs-side-head">\n'
        '                <span class="laning-vs-team">Тьма</span>\n'
        '                <b class="laning-vs-value">' + e(_number_format_grouped(d)) + '</b>\n'
        '            </div>\n'
        '            <div class="laning-vs-track" aria-label="' + e(label) + ', Тьма">\n'
        '                <div class="laning-vs-fill d" style="width: ' + e(d_pct_str) + '%"></div>\n'
        '            </div>\n'
        '        </div>\n'
        '    </div>\n    '
    )


def _copy_player_for_laning(player):
    if not isinstance(player, dict):
        return player
    copied = dict(player)
    deaths_log = copied.get("deaths_log")
    if isinstance(deaths_log, list):
        copied["deaths_log"] = list(deaths_log)
    elif isinstance(deaths_log, dict):
        copied["deaths_log"] = dict(deaths_log)
    return copied


def build_laning_analysis(radiant_players: list, dire_players: list, heroes: dict) -> dict:
    # Copy player dicts so repeated requests against cached match data never duplicate deaths_log.
    radiant_players = [_copy_player_for_laning(p) for p in _iter_values(radiant_players)]
    dire_players = [_copy_player_for_laning(p) for p in _iter_values(dire_players)]
    all_players = list(radiant_players) + list(dire_players)
    _build_deaths_log(radiant_players, all_players, heroes)
    _build_deaths_log(dire_players, all_players, heroes)

    by_lane = {
        "top": {"radiant": [], "dire": []},
        "mid": {"radiant": [], "dire": []},
        "bot": {"radiant": [], "dire": []},
    }
    jungle = {"radiant": [], "dire": []}
    for team, players in (("radiant", radiant_players), ("dire", dire_players)):
        for player in _iter_values(players):
            role = detect_player_role(player, team)
            summary = summarize_laning_player(player, team, heroes)
            if role == "jungle":
                jungle[team].append(summary)
            else:
                by_lane[role][team].append(summary)

    jungle["radiant"] = sorted(jungle["radiant"], key=cmp_to_key(sort_laning_players_by_slot))
    jungle["dire"] = sorted(jungle["dire"], key=cmp_to_key(sort_laning_players_by_slot))
    for key, data in by_lane.items():
        data["radiant"] = sorted(data["radiant"], key=cmp_to_key(sort_laning_players_by_slot))
        data["dire"] = sorted(data["dire"], key=cmp_to_key(sort_laning_players_by_slot))
        lane_players = data["radiant"] + data["dire"]
        if not lane_players:
            continue
        total_score = sum(calculate_player_score(player) for player in lane_players)
        avg_score = total_score / len(lane_players)
        for team in ("radiant", "dire"):
            for index, player in enumerate(data[team]):
                score = calculate_player_score(player)
                data[team][index]["advantage"] = (
                    php_int(php_round(((score - avg_score) / avg_score) * 100)) if avg_score > 0 else 0
                )

    lanes = []
    lanes_won = {"radiant": 0, "dire": 0}
    total_r = total_d = 0
    for key, data in by_lane.items():
        if not data["radiant"] and not data["dire"]:
            continue
        analysis = analyze_lane(data["radiant"], data["dire"])
        if analysis["winner"] in ("radiant", "dire"):
            lanes_won[analysis["winner"]] += 1
        total_r += score_side(data["radiant"])
        total_d += score_side(data["dire"])
        lanes.append({
            "key": key, "name": lane_label(key), "radiant": data["radiant"], "dire": data["dire"],
            "winner": analysis["winner"], "winner_label": analysis["winner_label"],
            "radiant_pct": analysis["radiant_pct"],
        })
    ctrl_total = total_r + total_d
    ctrl_radiant = php_int(php_round(total_r / ctrl_total * 100)) if ctrl_total > 0 else 50
    return {
        "lanes": lanes,
        "jungle": jungle,
        "lanes_won": lanes_won,
        "control": {"radiant": ctrl_radiant, "dire": 100 - ctrl_radiant},
    }


def _build_deaths_log(players: list, all_players: list, heroes: dict) -> None:
    hero_to_player = {}
    for player in all_players:
        if not isinstance(player, dict):
            continue
        hero_id = php_int(_qv(player.get("hero_id"), 0))
        hero = heroes.get(hero_id, {})
        if hero_id > 0 and isinstance(hero, dict) and hero.get("name") is not None:
            hero_to_player[str(hero["name"])] = php_int(_qv(player.get("player_slot"), 0))
    for killer in all_players:
        if not isinstance(killer, dict) or not isinstance(killer.get("kills_log"), (list, dict)):
            continue
        for event in _iter_values(killer["kills_log"]):
            if not isinstance(event, dict):
                continue
            time = php_int(_qv(event.get("time"), 0))
            victim = php_str(_qv(event.get("key"), ""))
            if victim == "" or time < 0 or time > 600:
                continue
            victim_slot = hero_to_player.get(victim)
            if victim_slot is None:
                continue
            for target in _iter_values(players):
                if not isinstance(target, dict):
                    continue
                if php_int(_qv(target.get("player_slot"), 0)) == victim_slot:
                    if not isinstance(target.get("deaths_log"), (list, dict)):
                        target["deaths_log"] = []
                    if isinstance(target["deaths_log"], dict):
                        target["deaths_log"][len(target["deaths_log"])] = {"time": time}
                    else:
                        target["deaths_log"].append({"time": time})
                    break


def detect_player_role(player: dict, team: str) -> str:
    if (
        player.get("lane") is None
        and player.get("lane_role") is None
        and isinstance(player.get("lane_pos"), (dict, list))
        and len(player["lane_pos"]) > 0
    ):
        derived = lane_from_lane_pos(player["lane_pos"], team == "radiant")
        if derived["lane"] > 0:
            player["lane"] = derived["lane"]
            player["lane_role"] = derived["lane_role"]
            if player.get("is_roaming") is None:
                player["is_roaming"] = derived["is_roaming"]
    if not php_empty(_qv(player.get("is_roaming"), False)):
        return "jungle"
    lane_role = php_int(_qv(player.get("lane_role"), 0))
    if lane_role == 4:
        return "jungle"
    lane = php_int(_qv(player.get("lane"), 0))
    if 1 <= lane <= 3:
        return {1: "bot", 2: "mid", 3: "top"}.get(lane, "mid")
    if 1 <= lane_role <= 3:
        return lane_role_to_physical_lane(lane_role, team)
    return detect_lane_from_player_slot(php_int(_qv(player.get("player_slot"), -1))) or "jungle"


def lane_from_lane_pos(lane_pos: dict | list, is_radiant: bool) -> dict:
    mapping = laning_lane_mappings()
    counts = {}
    total = 0
    for x, ys in (lane_pos.items() if isinstance(lane_pos, dict) else enumerate(lane_pos)):
        if not isinstance(ys, (dict, list)):
            continue
        adj_x = php_int(x) - 64
        pairs = ys.items() if isinstance(ys, dict) else enumerate(ys)
        for y, value in pairs:
            val = php_int(value)
            if val <= 0:
                continue
            adj_y = 192 - php_int(y)
            if adj_x < 0 or adj_x > 127 or adj_y < 0 or adj_y > 127:
                continue
            lane = mapping[adj_y][adj_x]
            counts[lane] = counts.get(lane, 0) + val
            total += val
    if total == 0 or not counts:
        return {"lane": 0, "lane_role": 0, "is_roaming": False}
    lane = max(counts, key=counts.get)  # stable insertion order reproduces PHP arsort ties
    mode_count = counts[lane]
    lane_roles = {1: 1 if is_radiant else 3, 2: 2, 3: 3 if is_radiant else 1, 4: 4, 5: 4}
    return {"lane": lane, "lane_role": lane_roles.get(lane, 0), "is_roaming": (mode_count / total) < 0.45}


def laning_lane_mappings() -> list[list[int]]:
    global _LANING_MAP
    if _LANING_MAP is not None:
        return _LANING_MAP
    mapping = []
    for i in range(128):
        row = []
        for j in range(128):
            if abs(i - (127 - j)) < 8:
                lane = 2
            elif j < 27 or i < 27:
                lane = 3
            elif j >= 100 or i >= 100:
                lane = 1
            elif i < 50:
                lane = 5
            elif i >= 77:
                lane = 4
            else:
                lane = 2
            row.append(lane)
        mapping.append(row)
    _LANING_MAP = mapping
    return mapping


_LANING_MAP = None


def detect_lane_from_player_slot(slot: int) -> str | None:
    if slot in (0, 1, 128, 129):
        return "bot" if slot < 128 else "top"
    if slot == 2 or slot == 130:
        return "mid"
    if slot in (3, 4):
        return "top"
    if slot in (131, 132):
        return "bot"
    return None


def lane_role_to_physical_lane(lane_role: int, team: str) -> str:
    if team == "radiant":
        return {1: "bot", 2: "mid", 3: "top"}.get(lane_role, "mid")
    return {1: "top", 2: "mid", 3: "bot"}.get(lane_role, "mid")


def summarize_laning_player(player: dict, team: str, heroes: dict) -> dict:
    lh_t = player.get("lh_t") if isinstance(player.get("lh_t"), (dict, list)) else []
    dn_t = player.get("dn_t") if isinstance(player.get("dn_t"), (dict, list)) else []
    gold_t = player.get("gold_t") if isinstance(player.get("gold_t"), (dict, list)) else []
    xp_t = player.get("xp_t") if isinstance(player.get("xp_t"), (dict, list)) else []
    last_hits_10 = timeseries_value_at_minute(lh_t, 10, php_int(_qv(player.get("last_hits"), 0)))
    denies_10 = timeseries_value_at_minute(dn_t, 10, php_int(_qv(player.get("denies"), 0)))
    gold_10 = timeseries_value_at_minute(gold_t, 10, php_int(_qv(player.get("total_gold"), 0)))
    xp_10 = timeseries_value_at_minute(xp_t, 10, 0)
    is_parsed = "lh_t" in player or "kills_log" in player
    kills = deaths = None
    if is_parsed:
        kills_log = player.get("kills_log") if isinstance(player.get("kills_log"), (dict, list)) else []
        deaths_log = player.get("deaths_log") if isinstance(player.get("deaths_log"), (dict, list)) else []
        kills = count_events_before(kills_log, 600)
        deaths = count_events_before(deaths_log, 600)
    has_laning_kda = kills is not None and deaths is not None
    hero_id = php_int(_qv(player.get("hero_id"), 0))
    return {
        "name": php_str(_qv(player.get("personaname"), _qv(player.get("name"), "Аноним"))),
        "account_id": php_int(_qv(player.get("account_id"), 0)),
        "player_slot": php_int(_qv(player.get("player_slot"), 999)),
        "hero_id": hero_id,
        "hero_img": get_hero_img(hero_id, heroes),
        "team": team,
        "cs": last_hits_10 + denies_10,
        "lh10": last_hits_10,
        "dn10": denies_10,
        "gold": gold_10,
        "xp": xp_10,
        "gpm10": php_int(php_round(gold_10 / 10)),
        "xpm10": php_int(php_round(xp_10 / 10)),
        "level": xp_to_level(xp_10),
        "kills": kills,
        "deaths": deaths,
        "kda_partial": has_laning_kda,
        "gold_series": laning_series_slice(gold_t, 11),
        "advantage": 0,
    }


def sort_laning_players_by_slot(a: dict, b: dict) -> int:
    return php_int(_qv(a.get("player_slot"), 999)) - php_int(_qv(b.get("player_slot"), 999))


def timeseries_value_at_minute(values: list | dict, minute: int, fallback: int = 0) -> int:
    if len(values) == 0:
        return fallback
    index = min(minute, len(values) - 1)
    value = values[index] if isinstance(values, (list, tuple)) else values.get(index, values.get(str(index)))
    if value is None:
        value = list(_iter_values(values))[-1]
    if php_empty(value):
        value = fallback
    return php_int(value)


def laning_series_slice(values: list | dict, count: int) -> list:
    if len(values) == 0:
        return []
    result = []
    last = 0
    for i in range(count):
        value = values[i] if isinstance(values, (list, tuple)) and i < len(values) else values.get(i, values.get(str(i))) if isinstance(values, dict) else None
        if value is not None and _is_numeric(value):
            last = php_int(value)
        result.append(last)
    return result


def _is_numeric(value) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def laning_side_series(players: list | dict, field: str) -> list:
    result = {}
    for player in _iter_values(players):
        series = player.get(field) or []
        pairs = series.items() if isinstance(series, dict) else enumerate(series)
        for index, value in pairs:
            key = php_int(index)
            result[key] = result.get(key, 0) + php_int(value)
    return [result[key] for key in sorted(result)]


def count_events_before(log: list | dict, seconds: int) -> int:
    count = 0
    for entry in _iter_values(log):
        if not isinstance(entry, dict):
            continue
        time = php_int(_qv(entry.get("time"), 0))
        if 0 <= time <= seconds:
            count += 1
    return count


def xp_to_level(xp: int) -> int:
    thresholds = [0, 230, 600, 1080, 1680, 2300, 2940, 3600, 4280, 5080, 5900, 6740, 7640, 8865, 10115, 11390, 12690, 14015, 15415, 16905, 18505, 20405, 22605, 25105, 27905, 31005, 34405, 38105, 42105, 46405]
    level = 1
    for i, threshold in enumerate(thresholds):
        if xp >= threshold:
            level = i + 1
    return min(30, max(1, level))


def calculate_player_score(player: dict) -> int:
    return (
        php_int(_qv(player.get("cs"), 0)) * 2
        + php_int(_qv(player.get("level"), 1)) * 50
        + php_int(_qv(player.get("kills"), 0)) * 100
        - php_int(_qv(player.get("deaths"), 0)) * 80
        + php_int(php_round(php_float(_qv(player.get("gold"), 0)) / 100))
    )


def score_side(players: list | dict) -> int:
    score = sum(calculate_player_score(player) for player in _iter_values(players))
    return max(0, score)


def analyze_lane(radiant: list, dire: list) -> dict:
    r_score = score_side(radiant)
    d_score = score_side(dire)
    total = r_score + d_score
    if total <= 0:
        return {"winner": "draw", "winner_label": "Равная линия", "radiant_pct": 50.0}
    r_pct = (r_score / total) * 100
    d_pct = 100 - r_pct
    if abs(r_pct - d_pct) < 5:
        return {"winner": "draw", "winner_label": "Равная линия", "radiant_pct": r_pct}
    if r_pct > d_pct:
        diff = php_int(php_round(r_pct - 50))
        return {"winner": "radiant", "winner_label": "Свет выиграл линию (+" + str(diff) + "%)", "radiant_pct": r_pct}
    diff = php_int(php_round(d_pct - 50))
    return {"winner": "dire", "winner_label": "Тьма выиграла линию (+" + str(diff) + "%)", "radiant_pct": r_pct}


def lane_label(key: str) -> str:
    return {"top": "Верхняя линия", "mid": "Центральная линия", "bot": "Нижняя линия"}.get(key, key)


def laning_gold_diff_chart(r: list, d: list) -> str:
    rl, dl = len(r), len(d)
    n = max(rl, dl)
    if n < 2:
        return ""
    r_last = php_int(r[-1]) if rl else 0
    d_last = php_int(d[-1]) if dl else 0
    diff = []
    for i in range(n):
        rv = php_int(r[i]) if i < rl else r_last
        dv = php_int(d[i]) if i < dl else d_last
        diff.append(rv - dv)
    max_abs = max((abs(value) for value in diff), default=0) or 1
    w, h, pad_x, pad_y = 640, 180, 12, 16
    inner_w, inner_h = w - 2 * pad_x, h - 2 * pad_y
    mid, half_h = pad_y + inner_h / 2, inner_h / 2
    points = []
    for i, value in enumerate(diff):
        x = pad_x + (inner_w * i / (n - 1))
        y = mid - half_h * (value / max_abs)
        points.append(php_float_str(php_round(x, 1)) + "," + php_float_str(php_round(y, 1)))
    line = " ".join(points)
    final = diff[-1]
    end_color = "#2ecc71" if final >= 0 else "#e74c3c"
    last_x = pad_x + inner_w
    last_y = mid - half_h * (final / max_abs)
    svg = '<svg class="laning-chart" viewBox="0 ' + str(0) + ' ' + str(w) + ' ' + str(h) + '" preserveAspectRatio="none" role="img" aria-hidden="true">'
    svg += '<rect x="' + str(pad_x) + '" y="' + str(pad_y) + '" width="' + str(inner_w) + '" height="' + php_float_str(php_round(half_h, 1)) + '" fill="rgba(46,204,113,0.10)"/>'
    svg += '<rect x="' + str(pad_x) + '" y="' + php_float_str(php_round(mid, 1)) + '" width="' + str(inner_w) + '" height="' + php_float_str(php_round(half_h, 1)) + '" fill="rgba(231,76,60,0.10)"/>'
    svg += '<line x1="' + str(pad_x) + '" y1="' + php_float_str(php_round(mid, 1)) + '" x2="' + str(w - pad_x) + '" y2="' + php_float_str(php_round(mid, 1)) + '" stroke="rgba(255,255,255,0.28)" stroke-width="1" stroke-dasharray="4 4"/>'
    svg += '<polyline points="' + line + '" fill="none" stroke="#f1c40f" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>'
    svg += '<circle cx="' + php_float_str(php_round(last_x, 1)) + '" cy="' + php_float_str(php_round(last_y, 1)) + '" r="3.4" fill="' + end_color + '"/>'
    svg += '</svg>'
    return svg
