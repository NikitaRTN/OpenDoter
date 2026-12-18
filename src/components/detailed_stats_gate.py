"""Port of src/components/detailed_stats_gate.php (unparsed-match stats gate)."""

from __future__ import annotations

from ..core import out
from ..helpers import app_url, e, json_encode_u


def render_detailed_stats_gate(
    match_id: str,
    module_name: str = "подробной статистики",
    is_available: bool = False,
) -> None:
    if is_available:
        out(
            "        <script>\n"
            "            window.detailedStatsGate = {\n"
            "                matchId: " + json_encode_u(match_id) + ",\n"
            "                isAvailable: true,\n"
            "                parseUrl: " + json_encode_u(app_url("api/parse")) + ",\n"
            "                statusUrl: " + json_encode_u(app_url("api/status/" + match_id)) + ",\n"
            "            };\n"
            "        </script>\n"
        )
        return

    out(
        '    <section class="stats-gate" data-stats-gate hidden>\n'
        '        <div class="stats-gate-card" role="status" aria-live="polite">\n'
        '            <div class="stats-gate-title">запись не обработана</div>\n'
        '            <div class="stats-gate-text">Для просмотра '
        + e(module_name)
        + " нужно запросить обработку матча.</div>\n"
        '            <button class="stats-gate-button" type="button" data-stats-gate-request>Запросить обработку</button>\n'
        '            <div class="stats-gate-status" data-stats-gate-status></div>\n'
        "        </div>\n"
        "    </section>\n"
        '    <div class="stats-toast" data-stats-toast hidden></div>\n'
        "    <script>\n"
        "        window.detailedStatsGate = {\n"
        "            matchId: " + json_encode_u(match_id) + ",\n"
        "            isAvailable: " + ("true" if is_available else "false") + ",\n"
        "            parseUrl: " + json_encode_u(app_url("api/parse")) + ",\n"
        "            statusUrl: " + json_encode_u(app_url("api/status/" + match_id)) + ",\n"
        "        };\n"
        "    </script>\n"
        "    "
    )
