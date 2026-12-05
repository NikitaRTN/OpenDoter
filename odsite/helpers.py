"""View helpers (ported from src/helpers.php)."""
from __future__ import annotations

import re

from .php import e, get, intdiv, number_format, php_round, to_float, to_int, to_str, ucwords
from . import request_ctx


def format_stat(value) -> str:
    if value is None or (value == 0 and not isinstance(value, (bool, float))) or value == "0" or value == "-":
        return "-"
    number = to_float(value)
    if number >= 1000:
        return number_format(number / 1000, 1, ".", "") + "k"
    return to_str(value)


def get_rank_title(tier) -> str:
    tier = to_int(tier)
    if tier <= 0:
        return "Не откалиброван"
    ranks = {1: "Рекрут", 2: "Страж", 3: "Рыцарь", 4: "Герой", 5: "Легенда", 6: "Властелин", 7: "Божество", 8: "Титан"}
    major, minor = intdiv(tier, 10), tier % 10
    if major >= 8:
        return "Титан"
    return ranks.get(major, "Ранг") + f" [{minor}]"


def get_hero_img(hero_id: int, heroes):
    hero = get(heroes, hero_id)
    if hero is None or not get(hero, "name"):
        return None
    system_name = to_str(hero["name"]).replace("npc_dota_hero_", "")
    return f"https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes/{system_name}.png"


def get_hero_name(hero_id: int, heroes) -> str:
    hero = get(heroes, hero_id)
    if hero is None:
        return "Неизвестный герой"
    return to_str(get(hero, "localized_name", get(hero, "name", "Неизвестный герой")))


def get_item_img(item_id: int, items_by_id):
    if item_id <= 0 or get(items_by_id, item_id) is None:
        return None
    item = items_by_id[item_id]
    if get(item, "img"):
        img = to_str(item["img"])
        if img.startswith("http"):
            return img
        return "https://cdn.cloudflare.steamstatic.com" + img.split("?")[0]
    system_name = to_str(get(item, "name", "")).replace("item_", "")
    if system_name == "":
        return None
    return f"https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/items/{system_name}.png"


def get_item_title(item_id: int, items_by_id) -> str:
    if item_id <= 0:
        return "Пустой слот"
    item = get(items_by_id, item_id)
    if item is None:
        return f"Неизвестный предмет #{item_id}"
    if get(item, "dname"):
        return to_str(item["dname"])
    system_name = to_str(get(item, "name", "item")).replace("item_", "")
    return ucwords(system_name.replace("_", " "))


def ability_name_from_id(ability_id: int, ability_ids):
    if ability_id <= 0 or not ability_ids:
        return None
    return get(ability_ids, ability_id, get(ability_ids, str(ability_id)))


def get_ability_img(ability_id: int, abilities, ability_ids):
    name = ability_name_from_id(ability_id, ability_ids)
    ab = get(abilities, name) if name is not None else None
    if name is None or not isinstance(ab, (dict, list)):
        return None
    img = to_str(get(ab, "img", ""))
    if img == "":
        return None
    if img.startswith("http"):
        return img.split("?")[0]
    return "https://cdn.cloudflare.steamstatic.com" + img.split("?")[0]


def get_ability_name(ability_id: int, abilities, ability_ids) -> str:
    name = ability_name_from_id(ability_id, ability_ids)
    if name is None:
        return f"Способность #{ability_id}"
    dname = get(get(abilities, name), "dname")
    if dname is not None and dname != "":
        return to_str(dname)
    return ucwords(to_str(name).replace("_", " "))


def is_talent_ability(ability_id: int, abilities, ability_ids) -> bool:
    name = ability_name_from_id(ability_id, ability_ids)
    return name is not None and to_str(name).startswith("special_bonus")


def app_url(path: str = "") -> str:
    path = "/" + path.lstrip("/")
    return path


def match_url(match_id, tab: str = "overview") -> str:
    return app_url(f"matches/{to_str(match_id)}/{tab}")


def player_url(account_id) -> str:
    return app_url("players/" + str(to_int(account_id)))


def asset_url(path: str) -> str:
    return app_url(path)


def current_account_id():
    raw = to_str(request_ctx.cookies().get("opendoter_uid", ""))
    return raw if raw.isdigit() and raw.isascii() else None


def _ctype_digit(s: str) -> bool:
    return s != "" and s.isascii() and s.isdigit()


def steamid64_to_account_id(steamid64: str):
    if not _ctype_digit(steamid64) or len(steamid64) < 17:
        return None
    account = str(int(steamid64) - 76561197960265728)
    return account if _ctype_digit(account) and int(account) > 0 else None


def resolve_account_input(inp: str):
    inp = inp.strip()
    if inp == "":
        return None
    m = re.search(r"steamcommunity\.com/profiles/(\d{17,})", inp)
    if m:
        return steamid64_to_account_id(m.group(1))
    m = re.search(r"/players?/(\d+)", inp)
    if m:
        return m.group(1)
    if _ctype_digit(inp) and len(inp) >= 17:
        return steamid64_to_account_id(inp)
    if _ctype_digit(inp):
        return inp
    return None


def rank_medal_parts(tier) -> dict:
    tier = to_int(tier)
    if tier <= 0:
        return {"major": 0, "stars": 0}
    return {"major": intdiv(tier, 10), "stars": tier % 10}


def rank_medal_img(major: int) -> str:
    major = max(0, min(8, major))
    return f"https://www.opendota.com/assets/images/dota2/rank_icons/rank_icon_{major}.png"


def rank_star_img(stars: int):
    if stars < 1 or stars > 7:
        return None
    return f"https://www.opendota.com/assets/images/dota2/rank_icons/rank_star_{stars}.png"


def rank_tier_mmr_range(tier: int):
    major, stars = intdiv(tier, 10), tier % 10
    if major <= 0:
        return None
    bases = {1: 0, 2: 770, 3: 1540, 4: 2310, 5: 3080, 6: 3850, 7: 4620, 8: 5420}
    if major >= 8:
        return {"min": 5420, "max": None}
    if major not in bases:
        return None
    star = max(1, min(5, stars or 1))
    return {"min": bases[major] + (star - 1) * 154, "max": bases[major] + star * 154 - 1}


def format_mmr_range(rng) -> str:
    if get(rng, "max") is None:
        return to_str(rng["min"]) + "+"
    return f"{to_str(rng['min'])}–{to_str(rng['max'])}"


def game_mode_name(mode: int) -> str:
    modes = {0: "Неизвестно", 1: "All Pick", 2: "Captains Mode", 3: "Random Draft", 4: "Single Draft",
             5: "All Random", 12: "Least Played", 16: "Captains Draft", 18: "Ability Draft",
             22: "Ранговый All Pick", 23: "Турбо"}
    return modes.get(mode, f"Режим #{mode}")


def lobby_type_name(lobby: int) -> str:
    return {0: "Обычная", 1: "Практика", 5: "Командный", 6: "Турнир", 7: "Рейтинговая", 8: "1в1 мид", 9: "Боты"}.get(lobby, "")


def kda_ratio(kills: int, deaths: int, assists: int) -> float:
    return php_round((kills + assists) / max(1, deaths), 2)
