"""Objectives tab, ported from the PHP template."""
from __future__ import annotations

import re
from functools import cmp_to_key

from ...core import out
from ...helpers import e, format_stat, php_int, php_str
from ..match_tabs import format_match_tab_time, match_tab_title, render_match_tab_empty, render_match_tab_section, render_player_match_cells, player_match_team_class, player_match_team_label


def render_objectives_page(match: dict, radiant_players: list, dire_players: list, heroes: dict) -> None:
    players = radiant_players + dire_players
    render_match_tab_section(match_tab_title('objectives'), 'ключевые события матча', lambda: render_objective_events_table(match.get('objectives'), players))
    render_match_tab_section('Урон по целям', 'урон по строениям, Рошану и аванпостам', lambda: render_structure_damage_table(players, heroes))
    render_match_tab_section('Руны', 'собранные руны по типам', lambda: render_rune_table(players, heroes))


def index_players_by_slot(players: list) -> dict:
    index = {}
    for player in players:
        if isinstance(player, (dict, list)) and isinstance(player, dict) and player.get('player_slot') is not None:
            index[php_int(player['player_slot'])] = player
    return index


def render_objective_events_table(objectives, players: list) -> None:
    if not isinstance(objectives, (dict, list)) or len(objectives) == 0:
        render_match_tab_empty('В данных матча нет событий целей. Скорее всего, матч ещё не распарсен.')
        return
    values = list(objectives.values()) if isinstance(objectives, dict) else objectives
    objectives = [event for event in values if isinstance(event, (dict, list)) and isinstance(event, dict)]
    objectives.sort(key=lambda event: php_int(event.get('time')))
    slot_index = index_players_by_slot(players)
    out('    <table class="overview-table">\n        <thead><tr><th class="col-center">Время</th><th>Событие</th><th>Кто</th></tr></thead>\n        <tbody>\n')
    for event in objectives:
        info = describe_objective_event(event, slot_index)
        out('            <tr>\n                <td class="col-center">' + e(format_match_tab_time(php_int(event.get('time')))) + '</td>\n                <td>' + e(info['label']) + '</td>\n                <td>' + e(info['actor']) + '</td>\n            </tr>\n')
    out('        </tbody>\n    </table>\n    ')


def describe_objective_event(event: dict, slot_index: dict) -> dict:
    event_type = php_str(event.get('type', ''))
    slot = event.get('player_slot') if event.get('player_slot') is not None else event.get('slot')
    actor = ''
    if slot is not None and php_int(slot) in slot_index:
        player = slot_index[php_int(slot)]
        actor = php_str(player.get('personaname') if player.get('personaname') is not None else player.get('name') if player.get('name') is not None else 'Аноним')
    if event_type == 'CHAT_MESSAGE_FIRSTBLOOD': return {'label':'Первая кровь','actor':actor}
    if event_type == 'CHAT_MESSAGE_ROSHAN_KILL': return {'label':'Убийство Рошана','actor':'Силы Света' if php_int(event.get('team')) == 2 else 'Силы Тьмы'}
    if event_type == 'CHAT_MESSAGE_AEGIS': return {'label':'Подобран Аегис','actor':actor}
    if event_type == 'CHAT_MESSAGE_AEGIS_STOLEN': return {'label':'Аегис украден','actor':actor}
    if event_type == 'CHAT_MESSAGE_DENIED_AEGIS': return {'label':'Аегис уничтожен','actor':actor}
    if event_type == 'CHAT_MESSAGE_COURIER_LOST': return {'label':'Уничтожен курьер','actor':actor}
    if event_type == 'building_kill':
        unit=php_str(event.get('key') if event.get('key') is not None else event.get('unit', ''))
        return {'label':'Разрушено строение: '+humanize_building_name(unit),'actor':actor}
    key=php_str(event.get('key',''))
    label=event_type if event_type != '' else 'Событие'
    if key != '': label += ' ('+key+')'
    return {'label':label,'actor':actor}


def humanize_building_name(unit: str) -> str:
    if unit == '': return 'строение'
    if 'fort' in unit: name='Трон'
    elif 'tower' in unit:
        match=re.search(r'tower(\d)',unit); name='Башня'+(' T'+match.group(1) if match else '')
    elif 'melee_rax' in unit: name='Казарма (ближний бой)'
    elif 'range_rax' in unit: name='Казарма (дальний бой)'
    elif 'rax' in unit: name='Казарма'
    elif 'healers' in unit: name='Святилище'
    elif 'watch_tower' in unit: name='Аванпост'
    else: name=unit
    lane=' верх.' if '_top' in unit else (' центр' if '_mid' in unit else (' ниж.' if '_bot' in unit else ''))
    side=' (Свет)' if 'goodguys' in unit else (' (Тьма)' if 'badguys' in unit else '')
    return name+lane+side


def aggregate_structure_damage(damage) -> dict:
    result={'towers':0,'barracks':0,'fort':0,'roshan':0,'other':0,'total':0}
    if not isinstance(damage,(dict,list)): return result
    pairs=damage.items() if isinstance(damage,dict) else enumerate(damage)
    for unit,value in pairs:
        unit=php_str(unit); amount=php_int(value)
        if amount<=0: continue
        if 'tower' in unit: result['towers']+=amount
        elif 'rax' in unit: result['barracks']+=amount
        elif 'fort' in unit: result['fort']+=amount
        elif 'roshan' in unit: result['roshan']+=amount
        elif any(s in unit for s in ('healers','watch_tower','miniboss','filler')): result['other']+=amount
        else: continue
        result['total']+=amount
    return result


def render_structure_damage_table(players: list, heroes: dict) -> None:
    rows=[]; max_total=0
    for player in players:
        if not isinstance(player,dict): continue
        breakdown=aggregate_structure_damage(player.get('damage'))
        rows.append({'player':player,'breakdown':breakdown}); max_total=max(max_total,breakdown['total'])
    if max_total<=0:
        render_match_tab_empty('Детального урона по строениям нет — матч не распарсен.'); return
    rows.sort(key=lambda row:row['breakdown']['total'],reverse=True)
    out('    <table class="overview-table">\n        <thead>\n            <tr>\n                <th>Игрок</th>\n                <th class="col-center">Команда</th>\n                <th class="col-center">Башни</th>\n                <th class="col-center">Казармы</th>\n                <th class="col-center">Трон</th>\n                <th class="col-center">Рошан</th>\n                <th class="col-center">Прочее</th>\n                <th>Всего</th>\n            </tr>\n        </thead>\n        <tbody>\n')
    for row in rows:
        p=row['player']; b=row['breakdown']; percent=php_int((b['total']/max_total)*100+0.5)
        out('            <tr>\n')
        render_player_match_cells(p,heroes)
        out('                <td class="col-center '+e(player_match_team_class(p))+'">'+e(player_match_team_label(p))+'</td>\n')
        for key in ('towers','barracks','fort','roshan','other'): out('                <td class="col-center">'+e(format_stat(b[key]))+'</td>\n')
        out('                <td>\n                    <div class="objective-bar-cell">\n                        <div class="objective-bar"><span style="width: '+e(percent)+'%"></span></div>\n                        <span class="objective-bar-value">'+e(format_stat(b['total']))+'</span>\n                    </div>\n                </td>\n            </tr>\n')
    out('        </tbody>\n    </table>\n    ')


def rune_type_labels() -> dict:
    return {0:'Двойной урон',1:'Ускорение',2:'Иллюзия',3:'Невидимость',4:'Регенерация',5:'Награда',6:'Тайная',7:'Водяная',8:'Мудрость'}


def render_rune_table(players: list, heroes: dict) -> None:
    labels=rune_type_labels(); rows=[]; has_data=False
    for player in players:
        if not isinstance(player,dict): continue
        counts={}; total=0; runes=player.get('runes')
        if isinstance(runes,(dict,list)):
            pairs=runes.items() if isinstance(runes,dict) else enumerate(runes)
            for typ,count in pairs:
                counts[php_int(typ)]=php_int(count); total+=php_int(count)
        if total>0: has_data=True
        rows.append({'player':player,'counts':counts,'total':total})
    if not has_data:
        render_match_tab_empty('Данных о собранных рунах нет — матч не распарсен.'); return
    rows.sort(key=lambda row:row['total'],reverse=True)
    out('    <table class="overview-table">\n        <thead>\n            <tr>\n                <th>Игрок</th>\n                <th class="col-center">Команда</th>\n')
    for label in labels.values(): out('                <th class="col-center">'+e(label)+'</th>')
    out('\n                <th class="col-center">Всего</th>\n            </tr>\n        </thead>\n        <tbody>\n')
    for row in rows:
        p=row['player']; out('            <tr>\n'); render_player_match_cells(p,heroes)
        out('                <td class="col-center '+e(player_match_team_class(p))+'">'+e(player_match_team_label(p))+'</td>\n')
        for typ in labels: out('                <td class="col-center">'+e(row['counts'].get(typ,0))+'</td>\n')
        out('                <td class="col-center">'+e(row['total'])+'</td>\n            </tr>\n')
    out('        </tbody>\n    </table>\n    ')
