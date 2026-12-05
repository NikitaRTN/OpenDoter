"""Detailed statistics gate (ported from src/components/detailed_stats_gate.php)."""
from ..helpers import app_url
from ..php import JSON_UNESCAPED_SLASHES, JSON_UNESCAPED_UNICODE, e, json_encode

_FL = JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES


def render_detailed_stats_gate(match_id: str, module_name: str = "подробной статистики", is_available: bool = False) -> str:
    mid = json_encode(match_id, _FL)
    parse_url = json_encode(app_url("api/parse"), _FL)
    status_url = json_encode(app_url("api/status/" + match_id), _FL)
    if is_available:
        return f"""<script>
            window.detailedStatsGate = {{
                matchId: {mid},
                isAvailable: true,
                parseUrl: {parse_url},
                statusUrl: {status_url},
            }};
        </script>
"""
    return f"""<section class="stats-gate" data-stats-gate hidden>
        <div class="stats-gate-card" role="status" aria-live="polite">
            <div class="stats-gate-title">запись не обработана</div>
            <div class="stats-gate-text">Для просмотра {e(module_name)} нужно запросить обработку матча.</div>
            <button class="stats-gate-button" type="button" data-stats-gate-request>Запросить обработку</button>
            <div class="stats-gate-status" data-stats-gate-status></div>
        </div>
    </section>
    <div class="stats-toast" data-stats-toast hidden></div>
    <script>
        window.detailedStatsGate = {{
            matchId: {mid},
            isAvailable: {json_encode(is_available)},
            parseUrl: {parse_url},
            statusUrl: {status_url},
        }};
    </script>
"""
