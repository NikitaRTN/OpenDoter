"""Small helpers that reproduce the PHP behaviour the original site relied on.

The site was ported from PHP; these keep the rendered HTML identical
(htmlspecialchars, numeric casts, round(), number_format(), json_encode(), date()).
"""
from __future__ import annotations

import datetime as _dt
import json as _json
import math
import re
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Moscow")

_INT_KEY = re.compile(r"^(0|-?[1-9][0-9]*)$")
_NUM_PREFIX = re.compile(r"^[ \t\n\r\v\f]*([+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?)")

JSON_HEX_TAG = 1
JSON_HEX_AMP = 2
JSON_HEX_APOS = 4
JSON_HEX_QUOT = 8
JSON_PRETTY_PRINT = 128
JSON_UNESCAPED_SLASHES = 64
JSON_UNESCAPED_UNICODE = 256
JSON_PRESERVE_ZERO_FRACTION = 1024


def _key(k):
    if isinstance(k, str) and _INT_KEY.match(k):
        n = int(k)
        if -(2 ** 63) <= n < 2 ** 63:
            return n
    return k


def json_decode(text):
    """json_decode($text, true): objects become dicts, integer-like keys become ints."""
    return _json.loads(text, object_pairs_hook=lambda pairs: {_key(k): v for k, v in pairs})


def php_float_str(f: float) -> str:
    if math.isnan(f):
        return "NAN"
    if math.isinf(f):
        return "INF" if f > 0 else "-INF"
    if f == 0:
        return "-0" if math.copysign(1, f) < 0 else "0"
    s = "%.14G" % f
    if "E" in s:
        mant, exp = s.split("E")
        if "." not in mant:
            mant += ".0"
        sign = exp[0]
        exp = exp[1:].lstrip("0") or "0"
        return f"{mant}E{sign}{exp}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def to_str(v) -> str:
    if v is None or v is False:
        return ""
    if v is True:
        return "1"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return php_float_str(v)
    if isinstance(v, (list, dict)):
        return "Array"
    return str(v)


def to_float(v) -> float:
    if v is None or v is False:
        return 0.0
    if v is True:
        return 1.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        m = _NUM_PREFIX.match(v)
        return float(m.group(1)) if m else 0.0
    if isinstance(v, (list, dict)):
        return 1.0 if v else 0.0
    return 0.0


def to_int(v) -> int:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if v is None:
        return 0
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return 0
        return int(v)
    if isinstance(v, str):
        m = _NUM_PREFIX.match(v)
        if not m:
            return 0
        txt = m.group(1)
        if re.fullmatch(r"[+-]?\d+", txt):
            return int(txt)
        f = float(txt)
        return 0 if math.isnan(f) or math.isinf(f) else int(f)
    if isinstance(v, (list, dict)):
        return 1 if v else 0
    return 0


def is_numeric(v) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        return bool(re.fullmatch(r"[ \t\n\r\v\f]*[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?[ \t\n\r\v\f]*", v))
    return False


def empty(v) -> bool:
    if v is None or v is False:
        return True
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v == 0
    if isinstance(v, str):
        return v == "" or v == "0"
    if isinstance(v, (list, dict, tuple)):
        return len(v) == 0
    return False


def truthy(v) -> bool:
    return not empty(v)


def to_bool(v) -> bool:
    return not empty(v)


def e(v) -> str:
    """htmlspecialchars((string) $v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')"""
    s = to_str(v)
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&#039;"))


def php_round(v, precision: int = 0) -> float:
    f = to_float(v)
    if math.isnan(f) or math.isinf(f):
        return f
    d = Decimal(repr(f))
    q = Decimal(1).scaleb(-precision)
    r = float(d.quantize(q, rounding=ROUND_HALF_UP)) if precision >= 0 else float(
        (d / Decimal(10) ** (-precision)).quantize(Decimal(1), rounding=ROUND_HALF_UP) * Decimal(10) ** (-precision))
    return r + 0.0 if r != 0 else 0.0 * (1 if f >= 0 else -1)


def number_format(num, decimals: int = 0, dec_point: str = ".", thousands_sep: str = ",") -> str:
    f = php_round(to_float(num), decimals)
    neg = f < 0
    f = abs(f)
    s = f"{f:.{max(decimals, 0)}f}"
    if "." in s:
        whole, frac = s.split(".")
    else:
        whole, frac = s, ""
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    out = thousands_sep.join(groups)
    if decimals > 0:
        out += dec_point + frac
    if neg and any(c not in "0" for c in (s.replace(".", ""))):
        out = "-" + out
    return out


def intdiv(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def fmod_int(a: int, b: int) -> int:
    """PHP % (result has the sign of the dividend)."""
    r = abs(a) % abs(b)
    return r if a >= 0 else -r


def spaceship(a, b) -> int:
    return (a > b) - (a < b)


def ucfirst(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def ucwords(s: str) -> str:
    out, up = [], True
    for ch in s:
        out.append(ch.upper() if up else ch)
        up = ch in " \t\r\n\f\v"
    return "".join(out)


def str_pad_left(s, length, pad="0") -> str:
    s = to_str(s)
    return s.rjust(length, pad)


def _json_str(s: str, flags: int) -> str:
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append("\\u0022" if flags & JSON_HEX_QUOT else '\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "/":
            out.append("/" if flags & JSON_UNESCAPED_SLASHES else "\\/")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif o < 0x20:
            out.append("\\u%04x" % o)
        elif ch == "<" and flags & JSON_HEX_TAG:
            out.append("\\u003C")
        elif ch == ">" and flags & JSON_HEX_TAG:
            out.append("\\u003E")
        elif ch == "&" and flags & JSON_HEX_AMP:
            out.append("\\u0026")
        elif ch == "'" and flags & JSON_HEX_APOS:
            out.append("\\u0027")
        elif o > 0x7F and not (flags & JSON_UNESCAPED_UNICODE):
            if o > 0xFFFF:
                o -= 0x10000
                out.append("\\u%04x\\u%04x" % (0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)))
            else:
                out.append("\\u%04x" % o)
        elif o in (0x2028, 0x2029) and (flags & JSON_UNESCAPED_UNICODE):
            out.append("\\u%04x" % o)
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _is_list_like(d: dict) -> bool:
    return all(k == i and type(k) is int for i, k in enumerate(d.keys()))


def _json_float(f: float, flags: int) -> str:
    if math.isnan(f) or math.isinf(f):
        return "0"
    if f == int(f) and abs(f) < 1e15:
        s = str(int(f))
        if f == 0 and math.copysign(1, f) < 0:
            s = "-0"
        return s + (".0" if flags & JSON_PRESERVE_ZERO_FRACTION else "")
    r = repr(f)
    if "e" in r:
        mant, exp = r.split("e")
        if "." not in mant:
            mant += ".0"
        sign = "-" if exp.startswith("-") else "+"
        r = mant + "e" + sign + (exp.lstrip("+-").lstrip("0") or "0")
    return r


def json_encode(v, flags: int = 0, _lvl: int = 0) -> str:
    pretty = flags & JSON_PRETTY_PRINT
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return _json_float(v, flags)
    if isinstance(v, str):
        return _json_str(v, flags)
    if isinstance(v, tuple):
        v = list(v)
    if isinstance(v, dict) and _is_list_like(v):
        v = list(v.values())
    if isinstance(v, list):
        if not v:
            return "[]"
        items = [json_encode(x, flags, _lvl + 1) for x in v]
        if pretty:
            ind = "    " * (_lvl + 1)
            return "[\n" + ",\n".join(ind + i for i in items) + "\n" + "    " * _lvl + "]"
        return "[" + ",".join(items) + "]"
    if isinstance(v, dict):
        if not v:
            return "{}"
        sep = ": " if pretty else ":"
        items = [_json_str(to_str(k), flags) + sep + json_encode(x, flags, _lvl + 1) for k, x in v.items()]
        if pretty:
            ind = "    " * (_lvl + 1)
            return "{\n" + ",\n".join(ind + i for i in items) + "\n" + "    " * _lvl + "}"
        return "{" + ",".join(items) + "}"
    return _json_str(str(v), flags)


_DATE_MAP = {
    "d": lambda t: f"{t.day:02d}", "j": lambda t: str(t.day), "m": lambda t: f"{t.month:02d}",
    "n": lambda t: str(t.month), "Y": lambda t: str(t.year), "y": lambda t: f"{t.year % 100:02d}",
    "H": lambda t: f"{t.hour:02d}", "G": lambda t: str(t.hour), "i": lambda t: f"{t.minute:02d}",
    "s": lambda t: f"{t.second:02d}",
}


def _fmt(fmt: str, t) -> str:
    out, esc = [], False
    for ch in fmt:
        if esc:
            out.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch in _DATE_MAP:
            out.append(_DATE_MAP[ch](t))
        else:
            out.append(ch)
    return "".join(out)


def date(fmt: str, ts=None) -> str:
    import time as _t
    ts = _t.time() if ts is None else ts
    return _fmt(fmt, _dt.datetime.fromtimestamp(to_int(ts), TZ))


def gmdate(fmt: str, ts) -> str:
    return _fmt(fmt, _dt.datetime.fromtimestamp(to_int(ts), _dt.timezone.utc))


# --- PHP array access helpers -------------------------------------------------
_MISSING = object()


def get(a, k, default=None):
    """$a[$k] ?? $default for dicts (PHP assoc arrays) and lists (PHP lists)."""
    if isinstance(a, dict):
        v = a.get(k, _MISSING)
        if v is _MISSING and isinstance(k, str) and _INT_KEY.match(k):
            v = a.get(int(k), _MISSING)
        elif v is _MISSING and isinstance(k, int) and not isinstance(k, bool):
            v = a.get(str(k), _MISSING)
    elif isinstance(a, list):
        try:
            i = int(k) if not isinstance(k, bool) else int(k)
        except (TypeError, ValueError):
            return default
        v = a[i] if 0 <= i < len(a) else _MISSING
    else:
        return default
    return default if v is _MISSING or v is None else v


def isset(a, k) -> bool:
    return get(a, k, _MISSING) is not _MISSING


def key_exists(a, k) -> bool:
    if isinstance(a, dict):
        return k in a
    if isinstance(a, list):
        return isinstance(k, int) and 0 <= k < len(a)
    return False


def items(a):
    """foreach ($a as $k => $v)"""
    if isinstance(a, dict):
        return list(a.items())
    if isinstance(a, list):
        return list(enumerate(a))
    return []


def values(a):
    """array_values($a) / foreach ($a as $v)"""
    if isinstance(a, dict):
        return list(a.values())
    if isinstance(a, list):
        return list(a)
    return []


def is_array(a) -> bool:
    return isinstance(a, (list, dict))


def arr(a):
    """is_array($a) ? $a : []"""
    return a if isinstance(a, (list, dict)) else []


def count(a) -> int:
    return len(a) if isinstance(a, (list, dict)) else (0 if a is None else 1)


def array_sum(a):
    total = 0
    for v in values(a):
        if isinstance(v, float):
            total += v
        elif isinstance(v, (int, bool)):
            total += int(v)
        else:
            n = to_float(v)
            total += int(n) if n == int(n) and not (isinstance(v, str) and ("." in v or "e" in v.lower())) else n
    return total


def php_max(*args):
    vals = values(args[0]) if len(args) == 1 else list(args)
    return max(vals)


def php_min(*args):
    vals = values(args[0]) if len(args) == 1 else list(args)
    return min(vals)


def php_div(a, b):
    """PHP / : int result when exact, else float."""
    if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool) and b != 0 and a % b == 0:
        return a // b
    return a / b


def floor(x) -> float:
    return float(math.floor(x))


def ceil(x) -> float:
    return float(math.ceil(x))


def sprintf(fmt: str, *args) -> str:
    return fmt % tuple(args)
