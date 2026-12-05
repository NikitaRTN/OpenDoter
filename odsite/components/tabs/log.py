"""Log tab (ported from src/components/tabs/log.php)."""
from ...php import get, is_array, values
from ..match_tabs import render_events_match_tab


def render_log_match_tab(match, radiant_players, dire_players, heroes) -> str:
    events = []
    for k in ("objectives", "teamfights", "chat", "pauses"):
        v = get(match, k)
        if is_array(v):
            events += values(v)
    return render_events_match_tab(events, "Технический журнал событий недоступен.")
