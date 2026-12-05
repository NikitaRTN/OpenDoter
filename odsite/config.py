"""Site configuration (ported from src/config.php). Environment variables override defaults."""
import os

CONFIG = {
    "api_base": os.environ.get("OPENDOTER_API_BASE", "http://127.0.0.1:8080"),
    "public_api_base": os.environ.get("OPENDOTER_PUBLIC_API_BASE", os.environ.get("OPENDOTER_API_BASE", "http://127.0.0.1:8080")),
    "match_id": "8822427707",
    "request_timeout": float(os.environ.get("OPENDOTER_REQUEST_TIMEOUT", "20")),
    "constants_cache_ttl": 21600,
    "match_context_cache_ttl": 86400,
    "player_context_cache_ttl": 300,
    "match_page_cache_ttl": int(os.environ.get("OPENDOTER_MATCH_PAGE_CACHE_TTL", "86400")),
}
