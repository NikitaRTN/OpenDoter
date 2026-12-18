"""Port of src/api.php (HTTP helpers, file cache, constants cache).

Byte-level fidelity notes:
- JSON responses reproduce PHP `json_encode(..., JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)`
  (see helpers.json_encode_u).
- `app_cache_*` files: PHP stored `serialize($data)`; the Python site stores JSON. Cache
  directories are independent (override with OPENDOTER_CACHE_DIR) so the two formats never
  mix.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
import urllib.error
import urllib.request

from .core import out, request, request_has, response_header, response_status
from .helpers import json_encode_u, json_loads_php

API_USER_AGENT = "OpenDoter/1.0 (+https://github.com/NikitaRTN/OpenDoter)"
API_MAX_ATTEMPTS = 3
API_RETRY_BASE_DELAY = 0.4


# ---------------------------------------------------------------------------
# File cache (raw HTML pages)
# ---------------------------------------------------------------------------

def app_cache_root() -> str:
    override = os.environ.get("OPENDOTER_CACHE_DIR")
    if override:
        return override
    if os.environ.get("VERCEL"):
        return os.path.join(tempfile.gettempdir(), "opendoter_cache")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")


def app_cache_file(namespace: str, key: str) -> str:
    safe_namespace = re.sub(r"[^a-z0-9_-]+", "_", namespace, flags=re.IGNORECASE) or "default"
    safe_key = re.sub(r"[^a-z0-9_.-]+", "_", key, flags=re.IGNORECASE) or _cache_key_fallback(key)
    return os.path.join(app_cache_root(), safe_namespace, safe_key + ".cache")


def _cache_key_fallback(key: str) -> str:
    # PHP: sha1($key) — reproduced to keep the same naming scheme.
    import hashlib

    return hashlib.sha1(key.encode("utf-8")).hexdigest()


def app_cache_get_raw(namespace: str, key: str, ttl: int) -> str | None:
    if ttl <= 0:
        return None

    file = app_cache_file(namespace, key)
    if not os.path.isfile(file) or (time.time() - int(os.path.getmtime(file))) >= ttl:
        return None
    try:
        with open(file, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    return data.decode("utf-8", errors="surrogateescape")


def _atomic_write_text(file: str, data: str) -> None:
    directory = os.path.dirname(file)
    if not os.path.isdir(directory):
        try:
            os.makedirs(directory, exist_ok=True)
        except OSError:
            return
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=directory,
            prefix=".tmp_",
            delete=False,
        ) as handle:
            tmp = handle.name
            handle.write(data)
        os.replace(tmp, file)
    except OSError:
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


def app_cache_set_raw(namespace: str, key: str, data: str) -> None:
    _atomic_write_text(app_cache_file(namespace, key), data)


def _request_cache_memo() -> dict[str, dict | None] | None:
    if not request_has():
        return None
    memo = request().locals.get("app_cache_memo")
    if memo is None:
        memo = {}
        request().locals["app_cache_memo"] = memo
    return memo


def app_cache_get(namespace: str, key: str, ttl: int) -> dict | None:
    """PHP `app_cache_get` — unserialize was used there; the Python version stores JSON."""
    if ttl <= 0:
        return None

    memo_key = f"{namespace}:{key}"
    memo = _request_cache_memo()
    if memo is not None and memo_key in memo:
        return memo[memo_key]

    # PHP stored serialized arrays under the same names. Keep Python's JSON data-cache
    # namespace separate while leaving raw HTML page-cache paths compatible.
    file = app_cache_file("python_" + namespace, key)
    if not os.path.isfile(file) or (time.time() - int(os.path.getmtime(file))) >= ttl:
        if memo is not None:
            memo[memo_key] = None
        return None

    try:
        with open(file, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except OSError:
        if memo is not None:
            memo[memo_key] = None
        return None
    if raw == "":
        if memo is not None:
            memo[memo_key] = None
        return None

    try:
        data = json_loads_php(raw)
    except ValueError:
        if memo is not None:
            memo[memo_key] = None
        return None
    if not isinstance(data, dict):
        try:
            os.unlink(file)
        except OSError:
            pass
        if memo is not None:
            memo[memo_key] = None
        return None

    if memo is not None:
        memo[memo_key] = data
    return data


def app_cache_set(namespace: str, key: str, data: dict) -> None:
    file = app_cache_file("python_" + namespace, key)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    _atomic_write_text(file, payload)
    memo = _request_cache_memo()
    if memo is not None:
        memo[f"{namespace}:{key}"] = data


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

def api_default_headers(body: str | None = None) -> list[str]:
    headers = ["Accept: application/json", f"User-Agent: {API_USER_AGENT}"]
    if body is not None:
        headers.append("Content-Type: application/json")
    return headers


def api_is_retryable_status(status_code: int) -> bool:
    return status_code == 408 or status_code == 429 or status_code >= 500


def _perform_request(url: str, method: str, body: bytes | None, timeout: float) -> tuple[bytes | None, int | None, str | None]:
    """Return (response_bytes, status_code, warning). Mirrors the PHP error-handler trick:
    network failures surface as a warning instead of an exception."""
    has_body = body is not None and len(body) > 0
    request_headers = [header.split(":", 1) for header in api_default_headers("" if has_body else None)]
    headers_dict = {name.strip(): value.strip() for name, value in request_headers}
    req = urllib.request.Request(url, data=body, method=method, headers=headers_dict)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read(), response.status, None
    except urllib.error.HTTPError as error:
        try:
            payload = error.read()
        except OSError:
            payload = b""
        return payload, error.code, None
    except Exception as error:  # network failure / timeout: PHP recorded a warning string
        return None, None, str(error) or "Не удалось выполнить HTTP-запрос."


def fetch_json(url: str, timeout: float) -> dict:
    last_error = "Не удалось выполнить HTTP-запрос."

    for attempt in range(1, API_MAX_ATTEMPTS + 1):
        response, status, warning = _perform_request(url, "GET", None, timeout)

        if response is None:
            last_error = warning if warning else "Не удалось выполнить HTTP-запрос."
        elif status is not None and status >= 400:
            last_error = f"HTTP {status}: {url}"
            if not api_is_retryable_status(status):
                return {"ok": False, "data": None, "error": last_error}
        else:
            try:
                data = json_loads_php(response.decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as decode_error:
                return {
                    "ok": False,
                    "data": None,
                    "error": "Некорректный JSON: " + str(decode_error),
                }

            return {
                "ok": True,
                "data": data,
                "error": None,
            }

        if attempt < API_MAX_ATTEMPTS:
            time.sleep(API_RETRY_BASE_DELAY * (2 ** (attempt - 1)))

    return {
        "ok": False,
        "data": None,
        "error": last_error,
    }


def proxy_json_request(url: str, method: str, body: str | None, timeout: float) -> None:
    warning = None
    status_code = 502
    encoded_body = body.encode("utf-8") if body is not None else None

    response, status, warning = _perform_request(
        url, method, encoded_body if body is not None else None, timeout
    )
    if status is not None:
        status_code = status

    response_header("Content-Type", "application/json; charset=utf-8")

    if response is None:
        response_status(502)
        out(json_encode_u({
            "state": "error",
            "message": warning if warning else "Не удалось выполнить запрос к API.",
        }))
        return

    response_status(status_code)
    out(response.decode("utf-8", errors="surrogateescape"))


def fetch_required_json(url: str, timeout: float, label: str) -> list | dict:
    result = fetch_json(url, timeout)
    if not result["ok"]:
        raise RuntimeError(f"{label}: {result['error']}")

    if not isinstance(result["data"], (list, dict)):
        raise RuntimeError(f"{label}: API вернул пустой или неожиданный ответ.")

    return result["data"]


def fetch_first_required_json(urls: list[str], timeout: float, label: str) -> list | dict:
    errors: list[str] = []
    for url in urls:
        result = fetch_json(url, timeout)
        if result["ok"] and isinstance(result["data"], (list, dict)):
            return result["data"]

        errors.append(result["error"] if result["error"] is not None else "Неизвестная ошибка")

    raise RuntimeError(f"{label}: {' | '.join(errors)}")


def fetch_first_optional_json(urls: list[str], timeout: float) -> list | dict:
    for url in urls:
        result = fetch_json(url, timeout)
        if result["ok"] and isinstance(result["data"], (list, dict)):
            return result["data"]

    return {}


# ---------------------------------------------------------------------------
# Constants cache (heroes/items/abilities/...)
# ---------------------------------------------------------------------------

def constants_cache_dir() -> str:
    return os.path.join(tempfile.gettempdir(), "opendoter_constants")


_constants_lock = threading.Lock()
_constants_memo: dict[str, tuple[float, list | dict]] = {}


def fetch_constants_cached(
    cache_key: str,
    urls: list[str],
    timeout: float,
    ttl: int,
    required: bool,
    label: str = "",
) -> list | dict:
    now = time.time()
    if ttl > 0:
        with _constants_lock:
            entry = _constants_memo.get(cache_key)
            if entry is not None and entry[0] > now:
                return entry[1]

    safe = re.sub(r"[^a-z0-9_]+", "_", cache_key, flags=re.IGNORECASE)
    file = os.path.join(constants_cache_dir(), safe + ".json")

    if ttl > 0 and os.path.isfile(file) and (now - int(os.path.getmtime(file))) < ttl:
        try:
            with open(file, "r", encoding="utf-8") as handle:
                cached = json_loads_php(handle.read())
        except (OSError, ValueError):
            cached = None
        if isinstance(cached, (list, dict)) and len(cached) > 0:
            with _constants_lock:
                _constants_memo[cache_key] = (os.path.getmtime(file) + ttl, cached)
            return cached

    data = (
        fetch_first_required_json(urls, timeout, label)
        if required
        else fetch_first_optional_json(urls, timeout)
    )

    if isinstance(data, (list, dict)) and data and ttl > 0:
        _atomic_write_text(file, json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        with _constants_lock:
            _constants_memo[cache_key] = (time.time() + ttl, data)

    return data
