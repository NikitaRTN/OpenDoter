"""Teamfight summary and combat-log renderer, ported from PHP."""
from __future__ import annotations

import json
import os
import re
from functools import cmp_to_key

from ...core import out
from ...helpers import app_url, asset_url, ctype_digit, e, get_hero_img, php_empty, php_int, php_str, player_url
from ..match_tabs import format_match_tab_time, render_match_tab_empty


def render_teamfights_match_tab(teamfights, radiant_players: list, dire_players: list, heroes: dict, assets: dict | None = None) -> None:
    assets = assets or {}
    if not isinstance(teamfights, (dict, list)) or len(teamfights) == 0:
        out('<div class="match-insights"><header class="insight-intro"><h2>Командные бои</h2></header><div class="insight-note"><strong>Боевые эпизоды пока недоступны.</strong> Нужен обработанный реплей. Если он уже обработан, в нём могло не быть эпизодов с тремя и более смертями.</div></div>')
        return
    if isinstance(teamfights, dict): teamfights = list(teamfights.values())
    slots = index_players_by_slot_for_teamfights(radiant_players, dire_players)
    positions = build_teamfight_position_index(radiant_players, dire_players)
    summary = summarize_teamfights(teamfights, slots, positions, heroes)
    needs_timeline = any(not isinstance(f, dict) or f.get('actions_version') != 1 or not isinstance(f.get('actions'), list) for f in teamfights)
    refresh_id = php_str(assets.get('match_id', ''))
    out('<div class="match-insights teamfight-insights tf-workspace">\n<header class="tf-heading"><div><span class="insight-eyebrow">РАЗБОР МАТЧА · СРАЖЕНИЯ</span><h2>Командные бои</h2></div><div class="tf-record"><strong>'+str(len(teamfights))+'</strong> эпизодов <span class="insight-radiant">Свет '+str(summary['radiant_wins'])+'</span><span class="insight-dire">Тьма '+str(summary['dire_wins'])+'</span><small>с преимуществом по оценке сайта</small></div></header>\n')
    out('<details class="tf-method"><summary>Как читать бои и танкование</summary><p>Эпизод — серия из 3+ смертей с промежутками до 15 секунд и запасом 15 секунд по краям. Это временное окно, а не гарантия одной драки в одном месте. Участие подтверждается взаимодействиями героев, а не фармом или самолечением.</p><p><b>Получено</b> — фактический урон от вражеских героев за эпизод, после уменьшения. Рядом — доля входящего урона команды. Это объём принятого урона, не оценка полезности танкования; сюда не подставляются итоговые счётчики матча. <b>Лечение</b> — союзникам, участвующим в бою, без самолечения.</p><p>Преимущество: убийства минус смерти, плюс 1 при положительном Δ золота участников. Это эвристика сайта. Δ золота и опыта включает весь интервал, в том числе фарм. Журнал показывает зарегистрированные применения, убийства и выкупы, не все нажатия клавиш. Точность времени — секунда; внутри секунды сохранён порядок событий реплея.</p></details>\n')
    if needs_timeline and ctype_digit(refresh_id):
        out('<div class="tf-refresh" data-tf-refresh data-id="'+e(refresh_id)+'" data-url="'+e(app_url('api/parse'))+'" data-status-url="'+e(app_url('api/status/'+refresh_id))+'"><span>Для старого разбора можно восстановить хронологию из сохранённого журнала реплея.</span> <button type="button">Обновить хронологию</button> <span data-tf-refresh-status role="status" aria-live="polite"></span></div>\n')
    out('<div class="teamfights-list">\n')
    for idx, fight in enumerate(teamfights):
        if not isinstance(fight, dict): continue
        render_teamfight_card(analyze_teamfight(fight, idx, slots, positions, heroes), heroes, assets)
    script_path=os.path.join(os.path.dirname(__file__),'..','..','assets','teamfights.js')
    mtime=int(os.path.getmtime(script_path)) if os.path.exists(script_path) else 0
    out('</div>\n</div>\n<script defer src="'+e(asset_url('src/assets/teamfights.js'))+'?v='+str(mtime)+'"></script>\n    ')


def teamfight_action_icon(name: str, kind: str, assets: dict | None = None, count: int = 0) -> str:
    assets=assets or {}; label=short_skill_name(name); source=''
    if re.fullmatch(r'[a-zA-Z0-9_]+',name):
        entry=(assets.get('items',{}).get(name,{}) if kind=='item' else assets.get('abilities',{}).get(name,{}))
        label=php_str(entry.get('dname') if entry.get('dname') is not None else label)
        img=php_str(entry.get('img',''))
        source=('https://cdn.cloudflare.steamstatic.com'+img.split('?')[0] if img and not img.startswith('https://') else img.split('?')[0]) if img else 'https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/'+('items/' if kind=='item' else 'abilities/')+name+'.png'
    title=('Предмет: ' if kind=='item' else 'Способность: ')+label+(' ×'+str(count) if count>0 else '')
    return '<span class="tf-use tf-use-'+e(kind)+'" title="'+e(title)+'"><span class="tf-icon-fallback" aria-hidden="true">?</span>'+('<img src="'+e(source)+'" alt="'+e(label)+'" loading="lazy">' if source else '<span>'+e(label)+'</span>')+('<b>×'+str(count)+'</b>' if count>1 else '')+'</span>'


def render_teamfight_card(breakdown: dict, heroes: dict, assets: dict | None = None) -> None:
    assets=assets or {}; winner=breakdown['winner_team']; groups={'radiant':[],'dire':[]}; by_slot={}
    for p in breakdown['participants']:
        groups[p['team']].append(p); by_slot[p['slot']]=p
    fid='tf-'+str(breakdown['index'])
    out('<details class="teamfight-card insight-fight '+e(winner)+'" data-fight="'+str(breakdown['index'])+'" '+('open' if breakdown['index']==0 else '')+'>\n<summary class="fight-summary"><div class="fight-time"><span class="insight-eyebrow">БОЙ '+str(breakdown['index']+1)+'</span><strong>'+e(format_match_tab_time(breakdown['start']))+' — '+e(format_match_tab_time(breakdown['end']))+'</strong><small>'+str(breakdown['duration'])+' сек. · '+str(len(by_slot))+' участников</small></div><div class="fight-score"><span class="insight-radiant">Свет</span><strong>'+str(breakdown['radiant_kills'])+' : '+str(breakdown['dire_kills'])+'</strong><span class="insight-dire">Тьма</span></div><div class="fight-outcome"><span class="fight-verdict '+e(winner)+'">'+('Без преимущества' if winner=='draw' else 'Преимущество: '+('Свет' if winner=='radiant' else 'Тьма'))+'</span><span class="insight-expand" aria-hidden="true">+</span></div></summary>\n<div class="fight-detail-body">\n')
    for team, roster in groups.items():
        incoming=[p['damage_taken'] for p in roster]; has_incoming=bool(incoming) and all(x is not None for x in incoming); total_incoming=sum(incoming) if has_incoming else None
        out('<section class="fight-team-participants"><div class="tf-team-heading"><h4 class="'+('insight-radiant' if team=='radiant' else 'insight-dire')+'">'+('СИЛЫ СВЕТА' if team=='radiant' else 'СИЛЫ ТЬМЫ')+' <small>· '+str(len(roster))+'</small></h4><div><span>Урон <b>'+_fmt_number(breakdown[team+'_damage'])+'</b></span><span>Получено <b>'+('—' if total_incoming is None else _fmt_number(total_incoming))+'</b></span><span>Δ золото <b>'+e(format_delta_short(breakdown[team+'_gold']))+'</b></span></div></div>\n')
        if not roster:
            out('<p class="insight-muted">Нет подтверждённых участников.</p>')
        else:
            out('<div class="tf-swipe-hint">Сдвиньте таблицу влево, чтобы увидеть все показатели →</div><div class="tf-table-scroll" role="region" aria-label="Вклад участников '+('Света' if team=='radiant' else 'Тьмы')+'" tabindex="0"><table class="tf-player-table"><thead><tr><th>Игрок</th><th>У / С</th><th>Урон героям</th><th title="После уменьшения, только от вражеских героев">Получено</th><th>Лечение</th><th>Δ золото</th><th>Δ опыт</th><th>Применения · нажми для хронологии</th></tr></thead><tbody>\n')
            for p in roster:
                hero_img=get_hero_img(p['hero_id'],heroes) or ''
                out('<tr data-player-slot="'+str(p['slot'])+'" data-participated="true"><td><div class="insight-player"><img src="'+e(hero_img)+'" alt="" loading="lazy"><div>')
                if p['account_id']>0: out('<a href="'+e(player_url(p['account_id']))+'">'+e(p['persona'])+'</a>')
                else: out('<strong>'+e(p['persona'])+'</strong>')
                out('<small>'+e(p['hero_name'])+'</small></div></div></td><td title="'+e(', '.join(p['killed_names']))+'"><span class="insight-radiant">'+str(p['kills'])+'</span> / <span class="'+('insight-dire' if p['deaths']>0 else '')+'">'+str(p['deaths'])+'</span></td><td><strong>'+_fmt_number(p['damage'])+'</strong></td><td class="tf-incoming"><strong>'+('—' if p['damage_taken'] is None else _fmt_number(p['damage_taken']))+'</strong>')
                if total_incoming and p['damage_taken'] is not None: out('<small>'+str(php_int(100*p['damage_taken']/total_incoming+0.5))+'% команды</small>')
                out('</td><td>'+('—' if p['combat_healing'] is None else _fmt_number(p['combat_healing']))+'</td><td class="'+('insight-dire' if p['gold_delta']<0 else '')+'">'+e(format_delta_short(p['gold_delta']))+'</td><td>'+e(format_delta_short(p['xp_delta']))+'</td><td><button type="button" class="tf-player-uses" data-tf-player="'+str(p['slot'])+'" aria-label="Действия '+e(p['persona'])+' по времени">')
                for key,kind in [('ability_uses','ability'),('item_uses','item')]:
                    for use in p[key]: out(teamfight_action_icon(use['name'],kind,assets,use['count']))
                if not p['ability_uses'] and not p['item_uses']: out('<span class="insight-muted">Журнал →</span>')
                out('</button></td></tr>\n')
            out('</tbody></table></div>')
        out('</section>\n')
    out('<section class="tf-timeline" id="'+fid+'-log"><div class="tf-log-heading"><h4>Хронология боя <small data-tf-count></small></h4><div class="tf-log-filters"><label>Игрок<select data-tf-filter="player"><option value="all">Все участники</option>')
    for p in by_slot.values(): out('<option value="'+str(p['slot'])+'">'+e(p['hero_name']+' · '+p['persona'])+'</option>')
    out('</select></label><label>События<select data-tf-filter="kind"><option value="all">Все события</option><option value="ability">Способности</option><option value="item">Предметы</option><option value="kill">Убийства</option><option value="buyback">Выкупы</option></select></label></div></div>\n')
    if breakdown['actions'] is None:
        out('<p class="tf-empty">В этом разборе сохранены только количества применений. Для времени и последовательности нужен повторный разбор реплея; порядок из счётчиков не восстанавливается.</p>')
    else:
        out('<div class="tf-event-scroll" role="region" aria-label="События по времени" tabindex="0"><ol class="tf-events">\n')
        for action in breakdown['actions']:
            actor=by_slot.get(action.get('slot')); target=by_slot.get(action.get('target_slot'))
            kind=action['kind']; key=action.get('key','')
            out('<li class="tf-event" data-kind="'+e(kind)+'" data-actor="'+str(action.get('slot') if action.get('slot') is not None else -1)+'" data-target="'+str(action.get('target_slot') if action.get('target_slot') is not None else -1)+'" data-time="'+str(action['time'])+'" data-sequence="'+str(action['sequence'])+'"><time>'+e(format_match_tab_time(action['time']))+'</time><span class="tf-event-actor" title="'+e(actor['persona'] if actor else 'Окружение')+'">')
            if actor: out('<img src="'+e(get_hero_img(actor['hero_id'],heroes) or '')+'" alt="">')
            out(e(actor['hero_name'] if actor else 'Окружение')+'</span><span class="tf-event-action">')
            if kind in ('ability','item'): out(teamfight_action_icon(key,kind,assets)+'<span>'+e(short_skill_name(key))+'</span>')
            else: out('<b class="'+('insight-dire' if kind=='kill' else '')+'">'+('Убийство' if kind=='kill' else 'Выкуп')+'</b>')
            if target: out('</span><span class="tf-event-target">→ <img src="'+e(get_hero_img(target['hero_id'],heroes) or '')+'" alt="">'+e(target['hero_name'])+'</span>')
            else: out('</span>')
            out('</li>\n')
        out('</ol></div><p class="tf-empty" data-tf-empty hidden>Нет событий с выбранными фильтрами.</p>')
    out('<p class="tf-log-note">Время матча · порядок внутри секунды — по журналу реплея. В таблице — топ-3 способности и предмета; в журнале — все сохранённые применения.</p></section>\n</div>\n</details>\n    ')


def teamfight_player_participated(player: dict) -> bool:
    if 'participated' in player and isinstance(player['participated'],bool): return player['participated']
    killed=player.get('killed'); killed=killed if isinstance(killed,(dict,list)) else []
    return php_int(player.get('deaths'))>0 or php_int(player.get('damage'))>0 or php_int(player.get('damage_taken'))>0 or sum(php_int(v) for v in (killed.values() if isinstance(killed,dict) else killed))>0


def index_players_by_slot_for_teamfights(radiant_players: list, dire_players: list) -> dict:
    index={}
    for team,players in [('radiant',radiant_players),('dire',dire_players)]:
        for player in players:
            if not isinstance(player,dict) or player.get('player_slot') is None: continue
            index[php_int(player['player_slot'])]={'team':team,'player':player}
    return index


def build_teamfight_position_index(radiant_players: list, dire_players: list) -> dict:
    index={}; pos=0
    for player in radiant_players+dire_players:
        if isinstance(player,dict) and player.get('player_slot') is not None: index[pos]=php_int(player['player_slot'])
        pos+=1
    return index


def summarize_teamfights(teamfights: list, slot_index: dict, position_index: dict, heroes: dict) -> dict:
    radiant_wins=dire_wins=0
    for idx,fight in enumerate(teamfights):
        if not isinstance(fight,dict): continue
        winner=analyze_teamfight(fight,idx,slot_index,position_index,heroes)['winner_team']
        if winner=='radiant': radiant_wins+=1
        elif winner=='dire': dire_wins+=1
    return {'radiant_wins':radiant_wins,'dire_wins':dire_wins}


def analyze_teamfight(fight: dict, idx: int, slot_index: dict, position_index: dict, heroes: dict) -> dict:
    players_data=fight.get('players'); players_data=players_data if isinstance(players_data,(dict,list)) else []
    start=php_int(fight.get('start')); end=php_int(fight.get('end'))
    dead=[]; participants=[]
    sums={f'{team}_{key}':0 for team in ('radiant','dire') for key in ('gold','kills','deaths','damage','xp')}
    entries=players_data.items() if isinstance(players_data,dict) else enumerate(players_data)
    for pos,tf_player in entries:
        if not isinstance(tf_player,dict): continue
        slot=position_index.get(php_int(pos)); info=slot_index.get(slot)
        if slot is None or info is None or not teamfight_player_participated(tf_player): continue
        team=info['team']; player=info['player']; hero_id=php_int(player.get('hero_id'))
        hero=heroes.get(hero_id,{}) if isinstance(heroes,dict) else {}
        hero_name=php_str(hero.get('localized_name') if hero.get('localized_name') is not None else hero.get('name') if hero.get('name') is not None else '?') if hero_id>0 else '?'
        persona=php_str(player.get('personaname') if player.get('personaname') is not None else player.get('name') if player.get('name') is not None else hero_name)
        killed=tf_player.get('killed'); killed=killed if isinstance(killed,(dict,list)) else {}
        kills=sum(php_int(v) for v in (killed.values() if isinstance(killed,dict) else killed))
        deaths=php_int(tf_player.get('deaths')); gd=php_int(tf_player.get('gold_delta')); xd=php_int(tf_player.get('xp_delta')); damage=php_int(tf_player.get('damage'))
        au=top_used_skills(tf_player.get('ability_uses',[]),3); iu=top_used_skills(tf_player.get('item_uses',[]),3)
        part={'slot':php_int(slot),'team':team,'persona':persona,'account_id':php_int(player.get('account_id')),'hero_id':hero_id,'hero_name':hero_name,'hero_short':php_str(hero.get('name','')),'deaths':deaths,'kills':kills,'killed_names':killed_hero_names(killed if isinstance(killed,dict) else {},heroes),'gold_delta':gd,'xp_delta':xd,'damage':damage,'damage_taken':php_int(tf_player['damage_taken']) if tf_player.get('damage_taken') is not None else None,'healing':php_int(tf_player.get('healing')),'combat_healing':php_int(tf_player['combat_healing']) if tf_player.get('combat_healing') is not None else None,'buybacks':php_int(tf_player.get('buybacks')),'ability_uses':au,'item_uses':iu,'participated':True}
        participants.append(part)
        if deaths>0: dead.append(f'{persona} ({hero_name}) ×{deaths}')
        sums[team+'_deaths']+=deaths; sums[team+'_kills']+=kills; sums[team+'_gold']+=gd; sums[team+'_xp']+=xd; sums[team+'_damage']+=damage
    rs=sums['radiant_kills']-sums['radiant_deaths']+(1 if sums['radiant_gold']>0 else 0); ds=sums['dire_kills']-sums['dire_deaths']+(1 if sums['dire_gold']>0 else 0)
    winner='radiant' if rs>ds else ('dire' if ds>rs else 'draw'); winner_label='Свет' if winner=='radiant' else ('Тьма' if winner=='dire' else 'Равная драка')
    participants.sort(key=lambda p:(0 if p['team']=='radiant' else 1,-p['deaths'],-p['gold_delta']))
    result={'actions':normalize_teamfight_actions(fight,position_index),'index':idx,'start':start,'end':end,'duration':max(0,end-start),'dead':'—' if not dead else ', '.join(dead),'winner_team':winner,'winner_label':winner_label,'participants':participants}
    result.update({'radiant_kills':sums['radiant_kills'],'dire_kills':sums['dire_kills'],'radiant_deaths':sums['radiant_deaths'],'dire_deaths':sums['dire_deaths'],'radiant_gold':sums['radiant_gold'],'dire_gold':sums['dire_gold'],'radiant_xp':sums['radiant_xp'],'dire_xp':sums['dire_xp'],'radiant_damage':sums['radiant_damage'],'dire_damage':sums['dire_damage']})
    return result


def top_used_skills(uses, limit: int) -> list:
    if not isinstance(uses,(dict,list)) or len(uses)==0: return []
    pairs=uses.items() if isinstance(uses,dict) else enumerate(uses)
    items=[{'name':php_str(name),'count':php_int(count)} for name,count in pairs]
    items.sort(key=lambda item:item['count'],reverse=True)
    return items[:limit]


def killed_hero_names(killed_map: dict, heroes: dict) -> list:
    names={}
    for hero in (heroes.values() if isinstance(heroes,dict) else []):
        if not isinstance(hero,dict) or php_empty(hero.get('name')): continue
        names[php_str(hero['name'])]=php_str(hero.get('localized_name') if hero.get('localized_name') is not None else hero['name'])
    result=[]
    for key,count in killed_map.items(): result.append((names.get(php_str(key),php_str(key)))+' ×'+str(php_int(count)))
    return result


def format_delta_short(value: int) -> str:
    value=php_int(value)
    if value==0: return '0'
    return ('+' if value>0 else '−')+_fmt_number(abs(value))


def short_skill_name(name: str) -> str:
    text=re.sub(r'^item_','',name)
    return ' '.join(word[:1].upper()+word[1:] for word in text.replace('_',' ').split(' '))


def normalize_teamfight_actions(fight: dict, positions: dict):
    if not isinstance(fight, dict) or fight.get('actions_version',0)!=1 or not isinstance(fight.get('actions'),list): return None
    result=[]
    for a in fight['actions']:
        if not isinstance(a,dict) or a.get('kind') not in ('ability','item','kill','buyback'): continue
        raw_time=a.get('time')
        try:
            if isinstance(raw_time,bool) or raw_time is None or not str(raw_time).strip(): continue
            float(raw_time)
        except (ValueError,TypeError): continue
        time=php_int(raw_time)
        if time<php_int(fight.get('start')) or time>php_int(fight.get('end')): continue
        if a['kind'] in ('ability','item') and (not isinstance(a.get('key'),str) or not re.fullmatch(r'[a-zA-Z0-9_]+',a['key'])): continue
        result.append({'time':time,'sequence':php_int(a.get('sequence',len(result))),'kind':a['kind'],'key':php_str(a.get('key','')),'slot':positions.get(php_int(a['slot'])) if a.get('slot') is not None else None,'target_slot':positions.get(php_int(a['target_slot'])) if a.get('target_slot') is not None else None})
    result.sort(key=lambda a:(a['time'],a['sequence']))
    return result


def _fmt_number(value) -> str:
    try: return format(int(value),',').replace(',',' ')
    except (ValueError,TypeError): return '0'
