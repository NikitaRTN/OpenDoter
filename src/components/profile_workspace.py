"""Port of src/components/profile-workspace.php."""

from __future__ import annotations

import os
from functools import cmp_to_key

from ..core import out
from ..helpers import (
    asset_url,
    e,
    get_hero_img,
    get_hero_name,
    json_encode_html_all_safe,
    php_int,
)


def _json_encode_profile(value) -> str:
    """PHP json_encode with UNESCAPED_UNICODE and all JSON_HEX_* flags."""
    return json_encode_html_all_safe(value)


def render_profile_workspace(account_id: str, heroes: dict, stats: dict) -> None:
    all_heroes = stats.get("top_heroes")
    if all_heroes is None:
        all_heroes = []
    if isinstance(all_heroes, dict):
        all_heroes = list(all_heroes.values())
    out(
        '    <section class="profile-workspace" data-profile-workspace data-account="'
        + e(account_id)
        + '">\n'
        '      <div class="pw-heading"><div><span class="pw-eyebrow">ПОДРОБНЫЙ ПРОФИЛЬ</span><h2>Как игрок влияет на матч</h2><p>Матчи, герои и статистический вклад.</p></div></div>\n'
        '      <nav class="pw-tabs" aria-label="Разделы профиля"><a href="#profile-history">Матчи и вклад</a><a href="#profile-heroes">Все герои ('
        + str(len(all_heroes))
        + ')</a><a href="#impact-method">Как считается оценка</a></nav>\n'
        '      <section id="profile-history" class="pw-panel">\n'
        '        <div class="pw-title"><h3>История матчей</h3><button type="button" data-refresh>Обновить историю</button></div>\n'
        '        <form data-profile-filters class="pw-filters">\n'
        '          <label>Герой<select name="hero_id"><option value="">Все герои</option>'
    )
    def compare_hero(a, b):
        av = a.get("localized_name")
        bv = b.get("localized_name")
        av = "" if av is None else str(av)
        bv = "" if bv is None else str(bv)
        return (av > bv) - (av < bv)

    sorted_heroes = sorted(
        heroes.items(),
        key=cmp_to_key(lambda a, b: compare_hero(a[1] if isinstance(a[1], dict) else {}, b[1] if isinstance(b[1], dict) else {})),
    )
    for hero_id, hero in sorted_heroes:
        if isinstance(hero, dict):
            localized = hero.get("localized_name")
            if localized is None:
                localized = hero.get("name")
            if localized is None:
                localized = hero_id
        else:
            localized = hero_id
        out('<option value="' + e(php_int(hero_id)) + '">' + e(localized) + '</option>')
    out(
        '</select></label>\n'
        '          <label>Команда<select name="is_radiant"><option value="">Обе команды</option><option value="1">Свет</option><option value="0">Тьма</option></select></label>\n'
        '          <label>Результат<select name="win"><option value="">Любой</option><option value="1">Победа</option><option value="0">Поражение</option></select></label>\n'
        '          <label>Линия<select name="lane_role"><option value="">Любая линия</option><option value="1">Лёгкая</option><option value="2">Центр</option><option value="3">Сложная</option><option value="4">Роуминг</option></select></label>\n'
        '          <label>Режим<select name="game_mode"><option value="">Все режимы</option><option value="23">Только Turbo</option><option value="22">All Pick</option><option value="2">Captain’s Mode</option><option value="3">Random Draft</option><option value="4">Single Draft</option><option value="5">All Random</option><option value="13">Другой: режим 13</option></select></label>\n'
        '          <label>Патч<select name="patch" data-patch><option value="">Все патчи</option></select></label>\n'
        '          <label>Тип игры<select name="lobby_type"><option value="">Любой</option><option value="7">Рейтинговая</option><option value="0">Обычная</option><option value="1">Практика</option><option value="2">Турнирная</option></select></label>\n'
        '          <label>Период<select name="date"><option value="">Вся история</option><option value="7">7 дней</option><option value="30">30 дней</option><option value="90">90 дней</option><option value="365">365 дней</option></select></label>\n'
        '          <label>Регион<select name="region"><option value="">Все регионы</option><option value="1">США, запад</option><option value="2">США, восток</option><option value="3">Европа, запад</option><option value="8">Россия</option><option value="9">Европа, восток</option><option value="5">Юго-Восточная Азия</option></select></label>\n'
        '          <div class="pw-filter-actions"><button type="submit">Применить</button><button type="button" data-reset>Сбросить</button></div>\n'
        '        </form>\n'
        '        <p class="pw-muted">Фильтры применяются ко всей доступной истории, а не только к открытой странице. Линия известна не для всех матчей.</p>\n'
        '        <div data-profile-status role="status" aria-live="polite">Загружаем историю…</div>\n'
        '        <div data-profile-summary class="pw-summary"></div>\n'
        '      <details class="pw-panel" data-match-breakdown hidden><summary>Разбор оценки выбранного матча</summary><div data-breakdown-content></div></details>\n'
        '        <p class="pw-mobile-hint pw-muted">Таблицу можно прокручивать по горизонтали →</p>\n'
        '        <div class="pw-scroll" tabindex="0" aria-label="Таблица матчей, прокрутка по горизонтали"><table class="pw-table"><thead><tr><th>Герой / матч</th><th>Результат</th><th>Режим</th><th>К / С / П</th><th>Урон героям</th><th>Здания</th><th>OD Impact</th><th>Длительность / дата</th></tr></thead><tbody data-profile-rows></tbody></table></div>\n'
        '        <div class="pw-pagination"><button type="button" data-page-prev>← Назад</button><span data-page-label>Страница 1</span><button type="button" data-page-next>Вперёд →</button></div>\n'
        '      </section>\n'
        '      <section id="profile-heroes" class="pw-panel"><div class="pw-title"><div><h3>Все сыгранные герои</h3><p class="pw-muted">Вся доступная история. Нажмите героя для фильтрации матчей.</p></div><label class="pw-hero-search">Поиск героя<input type="search" data-hero-search placeholder="Например, Dragon Knight"></label></div>\n'
        '        <p class="pw-mobile-hint pw-muted">Таблицу можно прокручивать по горизонтали →</p>\n'
        '        <div class="pw-scroll"><table class="pw-table"><thead><tr><th>Герой</th><th><button type="button" data-hero-sort="games">Игры ↕</button></th><th><button type="button" data-hero-sort="wins">Победы ↕</button></th><th><button type="button" data-hero-sort="winrate">Винрейт ↕</button></th></tr></thead><tbody data-hero-list>\n'
    )
    for hero_stat in all_heroes:
        hero_id = php_int(hero_stat.get("hero_id"))
        hero_name = get_hero_name(hero_id, heroes)
        image = get_hero_img(hero_id, heroes)
        out(
            '<tr data-hero-name="' + e(hero_name)
            + '" data-games="' + e(hero_stat.get("games"))
            + '" data-wins="' + e(hero_stat.get("wins"))
            + '" data-winrate="' + e(hero_stat.get("winrate"))
            + '"><td><button class="pw-hero-button" type="button" data-select-hero="'
            + str(hero_id) + '">'
        )
        if image:
            out('<img loading="lazy" src="' + e(image) + '" alt="">')
        out(
            e(hero_name) + '</button></td><td>' + e(hero_stat.get("games"))
            + '</td><td>' + e(hero_stat.get("wins"))
            + '</td><td>' + e(hero_stat.get("winrate"))
            + '%</td></tr>'
        )
    out(
        '\n        </tbody></table><p data-hero-empty hidden>Герой не найден.</p></div>\n'
        '      </section>\n'
        '      <details id="impact-method" class="pw-panel"><summary>OD Impact v1: открытая формула оценки 0–1000</summary>\n'
        '        <p>Это экспериментальная оценка статистического вклада, не MMR, не процентиль игроков и не доказательство намеренного руина. Она не учитывает качество решений, сейвы и позиции на карте. Значение около 500 означает близость к выбранным нами ориентирам, а не «среднего игрока Dota».</p>\n'
        '        <p><strong>Формула:</strong> 1000 × Σ(вес × компонент) / Σ доступных весов. Каждый компонент от 0 до 1; недоступные данные исключаются, а не заменяются нулями. Матчи короче 5 минут и матчи без достаточных данных не оцениваются. Победа сама по себе баллов не добавляет.</p>\n'
        '        <ul><li>Боевой вклад — 20%: KDA / (KDA + 3), где KDA = (убийства + ассисты) / max(1, смерти).</li><li>Выживаемость — 20%: 1 / (1 + смерти на 10 минут / 1,5).</li><li>Урон героям — 20%: урон в минуту / (урон в минуту + 600); в Turbo ориентир 900.</li><li>Пуш — 15%: урон зданиям в минуту / (урон зданиям в минуту + 75); в Turbo ориентир 150.</li><li>Экономика — 15%: среднее GPM/(GPM+450) и XPM/(XPM+600); в Turbo ориентиры удвоены.</li><li>Поддержка — 10%: среднее доступных нормированных лечения, контроля и поставленных обсерверов за минуту; ориентиры 100 HP, 1,5 секунды и 0,2 варда в минуту.</li></ul>\n'
        '        <p>При частично доступной экономике её вес уменьшается пропорционально числу доступных показателей из двух; для поддержки — из трёх. Оставшиеся веса нормируются заново.</p>\n'
        '        <p>Линия не равна роли: саппорт на лёгкой и керри на лёгкой получают одинаковые базовые веса, пока источник не сообщает настоящую позицию. Роуминг также не считается автоматически саппортом. Поэтому оценка приблизительная и может недооценивать поддержку. Танкование не включено: без полных реплеев оно недоступно, а большой полученный урон не обязательно полезен.</p>\n'
        '        <p>Сводка рассчитана по последним максимум 100 матчам текущего фильтра и не меняется при перелистывании страниц. В режиме «все» смешаны разные режимы: для сравнения выберите один. Подробности о доступности данных — в разборе выбранного матча; это не точность оценки. Кэш истории — 5 минут; кэш базового профиля — 1 час. При ошибке источника старые данные помечаются явно.</p>\n'
        '      </details>\n'
        '      <script type="application/json" data-profile-heroes>'
        + _json_encode_profile(heroes)
        + '</script>\n'
        '    </section>\n'
    )
    script_path = os.path.join(os.path.dirname(__file__), "..", "assets", "profile-workspace.js")
    file_mtime = int(os.path.getmtime(script_path))
    out(
        '    <script defer src="' + e(asset_url("src/assets/profile-workspace.js"))
        + '?v=' + str(file_mtime) + '"></script>\n    '
    )
