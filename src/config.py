"""Port of src/config.php (site configuration)."""

from __future__ import annotations

import datetime
import os

# PHP: date_default_timezone_set('Europe/Moscow');
# The tz database is unavailable on Windows without extra packages, and Moscow
# has a fixed UTC+3 offset (no DST since 2014), so it is represented directly.
SITE_TIMEZONE = datetime.timezone(datetime.timedelta(hours=3), name="Europe/Moscow")

_DEFAULT_API_BASE = os.environ.get("OPENDOTER_API_BASE", "http://127.0.0.1:8080").rstrip("/")
_DEFAULT_PUBLIC_API_BASE = os.environ.get("OPENDOTER_PUBLIC_API_BASE", _DEFAULT_API_BASE).rstrip("/")

CONFIG = {
    "api_base": _DEFAULT_API_BASE,
    # Локальный Python-API сам проксирует OpenDota для профилей/матчей/поиска,
    # поэтому фронтенд больше не должен ходить в api.opendota.com напрямую.
    "public_api_base": _DEFAULT_PUBLIC_API_BASE,
    "match_id": "8822427707",
    "request_timeout": 20.0,
    # Сколько секунд хранить локальный кэш констант (heroes/items/...). 0 = выкл.
    "constants_cache_ttl": 21600,
    # Готовый контекст матча: убирает повторные HTTP-запросы к API и декодирование JSON.
    "match_context_cache_ttl": 86400,
    # Короткий кэш профиля игрока: сглаживает наплывы без долгого устаревания данных.
    "player_context_cache_ttl": 300,
    # HTML-кэш публичных страниц матча для анонимных пользователей.
    "match_page_cache_ttl": 86400,
}


def load_config() -> dict:
    """PHP keeps `$config` as a plain array; the site mutates nothing in it."""
    return dict(CONFIG)
