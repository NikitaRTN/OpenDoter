"""HTTP client and file caches (ported from src/api.php)."""
from __future__ import annotations

import json
import os
import pickle
import re
import tempfile
import time
import urllib.error
import urllib.request
from hashlib import sha1
from pathlib import Path

from .php import json_decode

API_USER_AGENT = "OpenDoter/1.0 (+https://github.com/NikitaRTN/OpenDoter)"
API_MAX_ATTEMPTS = 3
API_RETRY_BASE_DELAY = 0.4
ROOT = Path(__file__).resolve().parent.parent


class ApiError(RuntimeError):
    pass


def app_cache_root() -> Path:
    env = os.environ.get("OPENDOTER_CACHE_DIR")
    if env:
        return Path(env)
    root = ROOT / "cache"
    if os.environ.get("VERCEL"):
        return Path(tempfile.gettempdir()) / "opendoter-cache"
    return root


def app_cache_file(namespace: str, key: str) -> Path:
    safe_ns = re.sub(r"[^a-z0-9_-]+", "_", namespace, flags=re.I) or "default"
    safe_key = re.sub(r"[^a-z0-9_.-]+", "_", key, flags=re.I) or sha1(key.encode()).hexdigest()
    return app_cache_root() / safe_ns / f"{safe_key}.cache"


def app_cache_get_raw(namespace: str, key: str, ttl: int):
    if ttl <= 0:
        return None
    f = app_cache_file(namespace, key)
    try:
        if time.time() - f.stat().st_mtime >= ttl:
            return None
        return f.read_bytes()
    except OSError:
        return None


def _atomic_write(f: Path, data: bytes) -> None:
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, f)
    except OSError:
        pass


def app_cache_set_raw(namespace: str, key: str, data) -> None:
    _atomic_write(app_cache_file(namespace, key), data.encode("utf-8") if isinstance(data, str) else data)


_memo: dict = {}


def app_cache_get(namespace: str, key: str, ttl: int):
    if ttl <= 0:
        return None
    raw = app_cache_get_raw(namespace, key, ttl)
    if not raw:
        return None
    try:
        data = pickle.loads(raw)
    except Exception:
        try:
            app_cache_file(namespace, key).unlink()
        except OSError:
            pass
        return None
    return data if isinstance(data, dict) else None


def app_cache_set(namespace: str, key: str, data: dict) -> None:
    _atomic_write(app_cache_file(namespace, key), pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL))


def api_default_headers(body=None) -> dict:
    h = {"Accept": "application/json", "User-Agent": API_USER_AGENT}
    if body is not None:
        h["Content-Type"] = "application/json"
    return h


def api_is_retryable_status(code: int) -> bool:
    return code in (408, 429) or code >= 500


def _request(url: str, method: str, body, timeout: float):
    """Returns (status, bytes) or raises OSError for network failures."""
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data if method != "GET" else None, method=method,
                                 headers=api_default_headers(body))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def fetch_json(url: str, timeout: float) -> dict:
    last_error = "Не удалось выполнить HTTP-запрос."
    for attempt in range(1, API_MAX_ATTEMPTS + 1):
        try:
            status, raw = _request(url, "GET", None, timeout)
        except Exception as exc:  # network error, timeout
            last_error = str(getattr(exc, "reason", exc)) or last_error
        else:
            if status >= 400:
                last_error = f"HTTP {status}: {url}"
                if not api_is_retryable_status(status):
                    return {"ok": False, "data": None, "error": last_error}
            else:
                try:
                    return {"ok": True, "data": json_decode(raw.decode("utf-8")), "error": None}
                except (ValueError, UnicodeDecodeError) as exc:
                    return {"ok": False, "data": None, "error": f"Некорректный JSON: {exc}"}
        if attempt < API_MAX_ATTEMPTS:
            time.sleep(API_RETRY_BASE_DELAY * (2 ** (attempt - 1)))
    return {"ok": False, "data": None, "error": last_error}


def proxy_json_request(url: str, method: str, body, timeout: float):
    """Returns (status, headers, body_bytes) for the WSGI layer."""
    headers = [("Content-Type", "application/json; charset=utf-8")]
    try:
        status, raw = _request(url, method, body if body is not None else ("" if method != "GET" else None), timeout)
    except Exception as exc:
        msg = str(getattr(exc, "reason", exc)) or "Не удалось выполнить запрос к API."
        payload = json.dumps({"state": "error", "message": msg}, ensure_ascii=False).encode("utf-8")
        return 502, headers, payload
    return status, headers, raw


def fetch_required_json(url: str, timeout: float, label: str):
    r = fetch_json(url, timeout)
    if not r["ok"]:
        raise ApiError(f"{label}: {r['error']}")
    if not isinstance(r["data"], (list, dict)):
        raise ApiError(f"{label}: API вернул пустой или неожиданный ответ.")
    return r["data"]


def fetch_first_required_json(urls, timeout: float, label: str):
    errors = []
    for url in urls:
        r = fetch_json(url, timeout)
        if r["ok"] and isinstance(r["data"], (list, dict)):
            return r["data"]
        errors.append(r["error"] or "Неизвестная ошибка")
    raise ApiError(f"{label}: " + " | ".join(errors))


def fetch_first_optional_json(urls, timeout: float):
    for url in urls:
        r = fetch_json(url, timeout)
        if r["ok"] and isinstance(r["data"], (list, dict)):
            return r["data"]
    return []


_const_memo: dict = {}


def constants_cache_dir() -> Path:
    return Path(tempfile.gettempdir()) / "opendoter_constants_py"


def fetch_constants_cached(cache_key, urls, timeout, ttl, required, label=""):
    if cache_key in _const_memo:
        return _const_memo[cache_key]
    f = constants_cache_dir() / (re.sub(r"[^a-z0-9_]+", "_", cache_key, flags=re.I) + ".json")
    if ttl > 0:
        try:
            if time.time() - f.stat().st_mtime < ttl:
                cached = json_decode(f.read_text(encoding="utf-8"))
                if cached:
                    _const_memo[cache_key] = cached
                    return cached
        except (OSError, ValueError):
            pass
    data = fetch_first_required_json(urls, timeout, label) if required else fetch_first_optional_json(urls, timeout)
    if data and ttl > 0:
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            from .php import json_encode, JSON_UNESCAPED_UNICODE, JSON_UNESCAPED_SLASHES
            f.write_text(json_encode(data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), encoding="utf-8")
        except OSError:
            pass
    _const_memo[cache_key] = data
    return data
