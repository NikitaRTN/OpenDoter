"""Port of src/helpers.php, plus small PHP-semantics helpers used across the port.

The PHP-semantics helpers (`php_*`, `number_format`, `json_encode_*`) do not exist in the
PHP original — they exist so that translated code reproduces PHP casting/formatting rules
exactly (rounding, float→string, html escaping, JSON flags).
"""

from __future__ import annotations

import datetime
import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from .core import request
from .config import SITE_TIMEZONE


# ---------------------------------------------------------------------------
# PHP casting / formatting semantics
# ---------------------------------------------------------------------------

def php_int(value: Any) -> int:
    """PHP `(int)` cast: floats truncate toward zero, strings parse the leading integer,
    bool -> 1/0, None -> 0, arrays -> 0/1."""
    if value is None:
        return 0
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return 0
        return int(value)
    if isinstance(value, (list, dict)):
        return len(value)
    if isinstance(value, str):
        stripped = value.strip()
        match = re.match(r"[+-]?(\d+)", stripped)
        if not match:
            return 0
        return int(match.group(0))
    return 0


def php_float(value: Any) -> float:
    """PHP `(float)` cast (float strings, bool, None)."""
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        stripped = value.strip()
        match = re.match(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", stripped)
        if match:
            return float(match.group(0))
        if re.match(r"^[Ii]nf(inity)?", stripped):
            return float("inf") if not stripped.startswith("-") else float("-inf")
        return 0.0
    return 1.0


def php_str(value: Any) -> str:
    """PHP `(string)` cast: True -> '1', False/None -> ''), float -> PHP precision 14."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else ""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return php_float_str(value)
    return str(value)


def php_float_str(value: float) -> str:
    """PHP default float-to-string conversion (precision=14, trailing zeros trimmed).

    Examples: 2.0 -> '2', 1/3 -> '0.33333333333333', 0.25 -> '0.25'.
    """
    if value != value:  # NaN
        return "NAN"
    if value in (float("inf"), float("-inf")):
        return "INF" if value > 0 else "-INF"
    text = f"{value:.14G}"
    # PHP renders exponents like 1.0E+25 / 1.0E-5 (Python: 1E+25 / 1E-05).
    if "E" in text:
        mantissa, exponent = text.split("E", 1)
        if "." not in mantissa:
            mantissa += ".0"
        sign = ""
        if exponent.startswith("-"):
            sign = "-"
            exponent = exponent[1:]
        elif exponent.startswith("+"):
            exponent = exponent[1:]
        exponent = exponent.lstrip("0") or "0"
        return mantissa + "E" + sign + exponent
    return text


def php_round(value: Any, precision: int = 0) -> float:
    """PHP `round()`: half away from zero, with pre-rounding that removes float noise.

    E.g. round(0.285, 2) === 0.29 in PHP (Python's built-in round would give 0.28).
    """
    number = php_float(value)
    if math.isnan(number) or math.isinf(number):
        return 0.0
    precision = min(int(precision), 40)
    quantize_exp = Decimal(1).scaleb(-precision)
    decimal_value = Decimal(repr(number))
    # ROUND_HALF_UP in Python's decimal module is symmetric (ties away from zero).
    rounded = decimal_value.quantize(quantize_exp, rounding=ROUND_HALF_UP)
    return float(rounded)


def number_format(value: Any, decimals: int = 0) -> str:
    """PHP `number_format($x, $decimals, '.', '')` — thousands separators removed."""
    number = php_round(value, decimals)
    text = f"{number:.{decimals}f}"
    # PHP drops negative zero formatting quirks like "-0" — keep as-is (it does print -0).
    return text


def number_format_grouped(value: Any, decimals: int = 0) -> str:
    """PHP `number_format($x, $decimals)` — comma thousands separator."""
    number = php_round(value, decimals)
    return f"{number:,.{decimals}f}"


def php_empty(value: Any) -> bool:
    """PHP `empty()`: '', '0', 0, 0.0, None, False, [] all empty."""
    if value is None:
        return True
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return value == 0
    if isinstance(value, str):
        return value in ("", "0")
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def ctype_digit(value: Any) -> bool:
    return isinstance(value, str) and value != "" and all(c.isdigit() and c.isascii() for c in value)


_INT_KEY_RE = re.compile(r"^(?:0|-?[1-9]\d*)$")


def _php_cast_json_key(key: str) -> int | str:
    if _INT_KEY_RE.match(key):
        val = int(key)
        if -(2 ** 63) <= val < 2 ** 63:
            return val
    return key


def json_loads_php(text: str) -> Any:
    """PHP `json_decode($text, true)`: canonical integer object keys become ints."""
    return json.loads(
        text,
        object_pairs_hook=lambda pairs: {_php_cast_json_key(k): v for k, v in pairs},
    )


def _normalize_json_value(obj: Any) -> Any:
    if isinstance(obj, bool) or obj is None or isinstance(obj, (int, str)):
        return obj
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        if obj.is_integer() and abs(obj) < 1e15:
            return int(obj)
        return obj
    if isinstance(obj, dict):
        return {k: _normalize_json_value(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_json_value(v) for v in obj]
    if isinstance(obj, tuple):
        return [_normalize_json_value(v) for v in obj]
    raise TypeError(f"json_encode_u: unsupported type {type(obj).__name__}")


def json_encode_u(obj: Any) -> str:
    """PHP json_encode(..., JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)."""
    return json.dumps(
        _normalize_json_value(obj),
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    )


def json_encode_html_safe(obj: Any) -> str:
    """PHP json_encode(..., JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG)."""
    text = json_encode_u(obj)
    return (
        text.replace("<", "\\u003C")
        .replace(">", "\\u003E")
    )


_JSON_HEX_MAP = {
    "&": "\\u0026",
    "'": "\\u0027",
    "<": "\\u003C",
    ">": "\\u003E",
}


def json_encode_html_all_safe(obj: Any) -> str:
    """PHP json_encode with UNESCAPED_UNICODE | UNESCAPED_SLASHES | all JSON_HEX_* flags."""
    text = json_encode_u(obj)

    def escape_token(token_match: re.Match[str]) -> str:
        token = token_match.group(0)
        if token == '\\"':
            return "\\u0022"
        return _JSON_HEX_MAP.get(token, token)

    def escape_string(match: re.Match[str]) -> str:
        body = match.group(0)[1:-1]
        return '"' + re.sub(r'\\.|[&\'<>]', escape_token, body) + '"'

    return re.sub(r'"(?:\\.|[^"\\])*"', escape_string, text)


# ---------------------------------------------------------------------------
# Escaping/text helpers (port of helpers.php)
# ---------------------------------------------------------------------------

def e(value: Any) -> str:
    """PHP htmlspecialchars(..., ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')."""
    text = php_str(value)
    return (
        text.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("'", "&#039;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def format_stat(value: Any) -> str:
    if value is None or value == 0 or value == "0" or value == "-":
        return "-"

    number = php_float(value)
    if number >= 1000:
        return number_format(number / 1000, 1) + "k"

    return php_str(value)


def get_rank_title(tier: Any) -> str:
    tier = php_int(tier)
    if tier <= 0:
        return "Не откалиброван"

    ranks = {
        1: "Рекрут",
        2: "Страж",
        3: "Рыцарь",
        4: "Герой",
        5: "Легенда",
        6: "Властелин",
        7: "Божество",
        8: "Титан",
    }

    major = tier // 10
    minor = tier % 10

    if major >= 8:
        return "Титан"

    return f"{ranks.get(major, 'Ранг')} [{minor}]"


def _lookup_int_keyed(mapping: dict, item_id: int) -> Any:
    if item_id in mapping:
        return mapping[item_id]
    return mapping.get(str(item_id))


def get_hero_img(hero_id: int, heroes: dict) -> str | None:
    hero = _lookup_int_keyed(heroes, hero_id)
    if hero is None or not (hero.get("name") or ""):
        return None

    system_name = str(hero["name"]).replace("npc_dota_hero_", "")
    return f"https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/heroes/{system_name}.png"


def get_hero_name(hero_id: int, heroes: dict) -> str:
    hero = _lookup_int_keyed(heroes, hero_id)
    if hero is None:
        return "Неизвестный герой"

    return str(hero.get("localized_name") or hero.get("name") or "Неизвестный герой")


def get_item_img(item_id: int, items_by_id: dict) -> str | None:
    if item_id <= 0:
        return None
    item = _lookup_int_keyed(items_by_id, item_id)
    if item is None:
        return None

    if item.get("img"):
        img = str(item["img"])
        if img.startswith("http"):
            return img

        return "https://cdn.cloudflare.steamstatic.com" + img.split("?", 1)[0]

    system_name = str(item.get("name") or "").replace("item_", "")
    if system_name == "":
        return None

    return f"https://cdn.cloudflare.steamstatic.com/apps/dota2/images/dota_react/items/{system_name}.png"


def get_item_title(item_id: int, items_by_id: dict) -> str:
    if item_id <= 0:
        return "Пустой слот"

    item = _lookup_int_keyed(items_by_id, item_id)
    if item is None:
        return f"Неизвестный предмет #{item_id}"

    if item.get("dname"):
        return str(item["dname"])

    system_name = str(item.get("name") or "item").replace("item_", "")
    return _ucwords(system_name.replace("_", " "))


def _ucwords(text: str) -> str:
    """PHP ucwords(): first letter after default whitespace delimiters."""
    result = []
    capitalize_next = True
    for char in text:
        if capitalize_next and char.isalpha():
            result.append(char.upper())
        else:
            result.append(char)
        capitalize_next = char.isspace()
    return "".join(result)


def ability_name_from_id(ability_id: int, ability_ids: dict) -> str | None:
    if ability_id <= 0 or not ability_ids:
        return None

    # json_decode turns numeric string keys into int keys, so both work.
    if ability_id in ability_ids:
        return ability_ids[ability_id]
    return ability_ids.get(str(ability_id))


def get_ability_img(ability_id: int, abilities: dict, ability_ids: dict) -> str | None:
    name = ability_name_from_id(ability_id, ability_ids)
    if name is None or name not in abilities or not isinstance(abilities[name], dict):
        return None

    img = str(abilities[name].get("img") or "")
    if img == "":
        return None

    if img.startswith("http"):
        return img.split("?", 1)[0]

    return "https://cdn.cloudflare.steamstatic.com" + img.split("?", 1)[0]


def get_ability_name(ability_id: int, abilities: dict, ability_ids: dict) -> str:
    name = ability_name_from_id(ability_id, ability_ids)
    if name is None:
        return f"Способность #{ability_id}"

    ability = abilities.get(name)
    if isinstance(ability, dict) and ability.get("dname"):
        return str(ability["dname"])

    return _ucwords(name.replace("_", " "))


def is_talent_ability(ability_id: int, abilities: dict, ability_ids: dict) -> bool:
    name = ability_name_from_id(ability_id, ability_ids)
    return name is not None and name.startswith("special_bonus")


# ---------------------------------------------------------------------------
# URLs and current account
# ---------------------------------------------------------------------------

def app_url(path: str = "") -> str:
    path = "/" + path.lstrip("/")
    return "/" if path == "/" else path


def match_url(match_id: str, tab: str = "overview") -> str:
    return app_url(f"matches/{match_id}/{tab}")


def player_url(account_id: Any) -> str:
    return app_url("players/" + str(php_int(account_id)))


def asset_url(path: str) -> str:
    return app_url(path)


def current_account_id() -> str | None:
    raw = request().cookies.get("opendoter_uid", "")
    return raw if ctype_digit(raw) else None


def steamid64_to_account_id(steamid64: str) -> str | None:
    if not ctype_digit(steamid64) or len(steamid64) < 17:
        return None
    account = int(steamid64) - 76561197960265728
    return str(account) if account > 0 else None


def resolve_account_input(user_input: str) -> str | None:
    user_input = user_input.strip()
    if user_input == "":
        return None
    match = re.search(r"steamcommunity\.com/profiles/(\d{17,})", user_input)
    if match:
        return steamid64_to_account_id(match.group(1))
    match = re.search(r"/players?/(\d+)", user_input)
    if match:
        return match.group(1)
    if ctype_digit(user_input) and len(user_input) >= 17:
        return steamid64_to_account_id(user_input)
    if ctype_digit(user_input):
        return user_input
    return None


# ---------------------------------------------------------------------------
# Rank medal / MMR helpers
# ---------------------------------------------------------------------------

def rank_medal_parts(tier: Any) -> dict:
    tier = php_int(tier)
    if tier <= 0:
        return {"major": 0, "stars": 0}
    return {"major": tier // 10, "stars": tier % 10}


def rank_medal_img(major: int) -> str:
    major = max(0, min(8, major))
    return "https://www.opendota.com/assets/images/dota2/rank_icons/rank_icon_" + str(major) + ".png"


def rank_star_img(stars: int) -> str | None:
    if stars < 1 or stars > 7:
        return None
    return "https://www.opendota.com/assets/images/dota2/rank_icons/rank_star_" + str(stars) + ".png"


def rank_tier_mmr_range(tier: Any) -> dict | None:
    tier = php_int(tier)
    major = tier // 10
    stars = tier % 10
    if major <= 0:
        return None

    # Приблизительные шаги рангов: 5 звёзд по ~154 MMR.
    rank_bases = {
        1: 0,      # Рекрут / Herald
        2: 770,    # Страж / Guardian
        3: 1540,   # Рыцарь / Crusader
        4: 2310,   # Герой / Archon
        5: 3080,   # Легенда / Legend
        6: 3850,   # Властелин / Ancient
        7: 4620,   # Божество / Divine
        8: 5420,   # Титан / Immortal+
    }

    if major >= 8:
        return {"min": 5420, "max": None}
    if major not in rank_bases:
        return None

    star = max(1, min(5, stars if stars else 1))
    low = rank_bases[major] + ((star - 1) * 154)
    high = rank_bases[major] + (star * 154) - 1
    return {"min": low, "max": high}


def format_mmr_range(mmr_range: dict) -> str:
    if mmr_range.get("max") is None:
        return php_str(mmr_range["min"]) + "+"
    return php_str(mmr_range["min"]) + "–" + php_str(mmr_range["max"])


def game_mode_name(mode: int) -> str:
    modes = {
        0: "Неизвестно", 1: "All Pick", 2: "Captains Mode", 3: "Random Draft",
        4: "Single Draft", 5: "All Random", 12: "Least Played", 16: "Captains Draft",
        18: "Ability Draft", 22: "Ранговый All Pick", 23: "Турбо",
    }
    return modes.get(mode, f"Режим #{mode}")


def lobby_type_name(lobby: int) -> str:
    lobbies = {
        0: "Обычная", 1: "Практика", 5: "Командный", 6: "Турнир",
        7: "Рейтинговая", 8: "1в1 мид", 9: "Боты",
    }
    return lobbies.get(lobby, "")


def kda_ratio(kills: int, deaths: int, assists: int) -> float:
    return php_round((kills + assists) / max(1, deaths), 2)


# ---------------------------------------------------------------------------
# Date/time helpers used by the data layers (PHP date()/gmdate() semantics)
# ---------------------------------------------------------------------------

def gmdate_i_s(seconds: int) -> str:
    """PHP gmdate('i:s', $t): zero-padded minutes:seconds (minutes taken modulo 60)."""
    minutes = (seconds // 60) % 60
    sec = seconds % 60
    return f"{minutes:02d}:{sec:02d}"


def date_d_m_y_h_i(timestamp: int) -> str:
    """PHP date('d.m.Y H:i', $t) in Europe/Moscow."""
    value = datetime.datetime.fromtimestamp(timestamp, tz=datetime.timezone.utc)
    value = value.astimezone(SITE_TIMEZONE)
    return value.strftime("%d.%m.%Y %H:%M")
