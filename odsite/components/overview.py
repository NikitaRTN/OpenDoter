"""Match overview tables and draft (ported from src/components/overview.php)."""
from ..helpers import format_stat, get_hero_img, get_item_img, get_item_title, get_rank_title, player_url
from ..php import e, empty, get, number_format, to_int, values

_TOTAL_KEYS = ("kills", "deaths", "assists", "last_hits", "denies", "total_gold", "gold_per_min", "xp_per_min",
               "hero_damage", "tower_damage", "hero_healing")


def render_team_overview(team_name, team_class, players, is_winner, heroes, items_by_id) -> str:
    winner = '<span class="winner-label">Победитель</span>' if is_winner else ""
    return f"""<div class="team-header">
        <div>
            <span class="team-title {e(team_class)}">{e(team_name)}</span>
            <span class="team-subtitle"> - Обзор</span>
        </div>
        {winner}
    </div>

    <table class="overview-table">
        {render_overview_table_head()}
        <tbody>
            {render_player_rows(players, heroes, items_by_id)}
            {render_totals_row(players)}
        </tbody>
    </table>
"""


def render_overview_table_head() -> str:
    return """<thead>
        <tr>
            <th class="player-column" title="Имя игрока, его числовой ранг и иконка героя">Игрок</th>
            <th class="col-center level-column" title="Уровень героя">Ур.</th>
            <th class="col-center small-column" title="Убийства (Kills)">У</th>
            <th class="col-center small-column" title="Смерти (Deaths)">С</th>
            <th class="col-center small-column" title="Помощь (Assists)">П</th>
            <th class="col-center creeps-column" title="Добитые крипы / Набитые союзные крипы (Last Hits / Denies)">ДК / НО</th>
            <th class="col-center gold-column" title="Общая ценность игрока (Net Worth)">Общая Ценность</th>
            <th class="col-center rate-column" title="Заработанное золото в минуту (GPM) / Опыт в минуту (XPM)">З/М / О/М</th>
            <th class="col-center stat-column" title="Урон по вражеским героям (Hero Damage)">Урон</th>
            <th class="col-center stat-column" title="Урон по вражеским постройкам (Tower Damage)">Пстр</th>
            <th class="col-center stat-column" title="Лечение союзных героев (Hero Healing)">Леч</th>
            <th title="Предметы в инвентаре игрока">Предметы</th>
            <th class="col-center effects-column" title="Наличие Aghanim Scepter и Aghanim Shard">Эффекты</th>
        </tr>
    </thead>
"""


def render_player_rows(players, heroes, items_by_id) -> str:
    o = []
    for p in values(players):
        s = get_player_stats(p)
        name = get(p, "personaname", get(p, "name", "Аноним"))
        hero_img = get_hero_img(to_int(get(p, "hero_id", 0)), heroes)
        img = (f'<img class="hero-img" src="{e(hero_img)}" alt="">' if hero_img
               else f'<span class="missing-asset">Нет героя #{e(get(p, "hero_id", 0))}</span>')
        nm = (f'<a class="player-name" href="{e(player_url(p["account_id"]))}">{e(name)}</a>'
              if not empty(get(p, "account_id")) else f'<span class="player-name">{e(name)}</span>')
        o.append(f"""<tr>
            <td>
                <div class="player-cell">
                    {img}
                    <div class="player-info">
                        {nm}
                        <span class="player-rank">{e(get_rank_title(get(p, "rank_tier", 0)))}</span>
                    </div>
                </div>
            </td>
            <td class="col-center">{e(get(p, "level", 0))}</td>
            <td class="col-center col-kills">{e(s["kills"])}</td>
            <td class="col-center col-deaths">{e(s["deaths"])}</td>
            <td class="col-center col-assists">{e(s["assists"])}</td>
            <td class="col-center" title="Добито: {e(s["last_hits"])}, Денаев: {e(s["denies"])}">{e(s["last_hits"])}/{e(s["denies"])}</td>
            <td class="col-center col-gold" title="Точное значение: {e(number_format(s["total_gold"]))}">{e(format_stat(s["total_gold"]))}</td>
            <td class="col-center" title="Золота в минуту: {e(s["gold_per_min"])} / Опыта в минуту: {e(s["xp_per_min"])}">{e(s["gold_per_min"])} / {e(s["xp_per_min"])}</td>
            <td class="col-center" title="Точное значение: {e(number_format(s["hero_damage"]))}">{e(format_stat(s["hero_damage"]))}</td>
            <td class="col-center" title="Точное значение: {e(number_format(s["tower_damage"]))}">{e(format_stat(s["tower_damage"]))}</td>
            <td class="col-center" title="Точное значение: {e(number_format(s["hero_healing"]))}">{e(format_stat(s["hero_healing"]))}</td>
            <td>{render_items_cell(p, items_by_id)}</td>
            <td class="col-center">
                {render_overview_aghanim_effect_icon(108, not empty(get(p, "aghanims_scepter")), "Aghanim Scepter", items_by_id)}
                {render_overview_aghanim_effect_icon(609, not empty(get(p, "aghanims_shard")), "Aghanim Shard", items_by_id)}
            </td>
        </tr>
""")
    return "".join(o)


def render_overview_aghanim_effect_icon(item_id, active, fallback_title, items_by_id) -> str:
    img = get_item_img(item_id, items_by_id)
    title = get_item_title(item_id, items_by_id)
    if title == "Пустой слот" or title.startswith("Неизвестный предмет"):
        title = fallback_title
    state = "Активен" if active else "Отсутствует"
    inner = f'<img src="{e(img)}" alt="{e(title)}">' if img else '<span class="missing-item">?</span>'
    return (f'<span class="aghanim-effect {"active" if active else "inactive"}" title="{e(title + " — " + state)}">'
            f"{inner}</span>")


def _slot(cls, title_attr, item_id, src, title):
    if src:
        inner = f'<img src="{e(src)}" alt="{e(title)}">'
    elif item_id > 0:
        inner = '<span class="missing-item">!</span>'
    else:
        inner = ""
    return f'<div class="{cls}" title="{e(title_attr)}">{inner}</div>'


def render_items_cell(player, items_by_id) -> str:
    o = ['<div class="items-cell">']
    for i in range(6):
        item_id = to_int(get(player, f"item_{i}", 0))
        title = get_item_title(item_id, items_by_id)
        o.append(_slot("item-slot", title, item_id, get_item_img(item_id, items_by_id), title))
    nid = to_int(get(player, "item_neutral", 0))
    ntitle = get_item_title(nid, items_by_id)
    o.append(_slot("item-neutral", "Нейтральный предмет: " + ntitle, nid, get_item_img(nid, items_by_id), ntitle))
    o.append("</div>")
    return "\n".join(o)


def render_totals_row(players) -> str:
    t = dict.fromkeys(_TOTAL_KEYS, 0)
    for p in values(players):
        s = get_player_stats(p)
        for k in t:
            t[k] += s[k]
    return f"""<tr class="totals-row">
        <td>Всего</td>
        <td class="col-center">-</td>
        <td class="col-center">{e(t["kills"])}</td>
        <td class="col-center">{e(t["deaths"])}</td>
        <td class="col-center">{e(t["assists"])}</td>
        <td class="col-center" title="Суммарно крипов (убито/добыто)">{e(t["last_hits"])}/{e(t["denies"])}</td>
        <td class="col-center col-gold" title="Суммарная ценность команды: {e(number_format(t["total_gold"]))}">{e(format_stat(t["total_gold"]))}</td>
        <td class="col-center" title="Суммарные GPM / XPM команды">{e(format_stat(t["gold_per_min"]))} / {e(format_stat(t["xp_per_min"]))}</td>
        <td class="col-center" title="Суммарный урон по героям: {e(number_format(t["hero_damage"]))}">{e(format_stat(t["hero_damage"]))}</td>
        <td class="col-center" title="Суммарный урон по постройкам: {e(number_format(t["tower_damage"]))}">{e(format_stat(t["tower_damage"]))}</td>
        <td class="col-center" title="Суммарное лечение: {e(number_format(t["hero_healing"]))}">{e(format_stat(t["hero_healing"]))}</td>
        <td colspan="2"></td>
    </tr>
"""


def render_draft(title, team_class, picks, bans, heroes) -> str:
    if not picks and not bans:
        return ""
    return f"""<div class="draft-container-single">
        <div class="draft-team-header {e(team_class)}">{e(title)}</div>
        {render_draft_row("Пики:", "pick", picks, heroes)}
        {render_draft_row("Баны:", "ban", bans, heroes)}
    </div>
"""


def render_draft_row(label, typ, entries, heroes) -> str:
    o = [f'<div class="draft-row"><div class="draft-row-label">{e(label)}</div><div class="pb-list">']
    for en in values(entries):
        src = get_hero_img(to_int(en["hero_id"]), heroes)
        inner = f'<img src="{e(src)}" alt="">' if src else '<span class="missing-item">!</span>'
        o.append(f'<div class="pb-item {e(typ)}" title="{e(en["order_label"] + " - " + en["hero_name"])}">{inner}'
                 f'<div class="pb-badge">{e(en["order_label"])}</div></div>')
    o.append("</div></div>")
    return "\n".join(o)


def get_player_stats(player) -> dict:
    return {k: to_int(get(player, k, 0)) for k in _TOTAL_KEYS}
