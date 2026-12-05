"""Story tab (ported from src/components/tabs/story.php)."""
from ...php import get, is_array, values
from ..match_tabs import match_build_slot_lookup, render_timeline_events_tab


def render_story_match_tab(match, radiant_players, dire_players, heroes) -> str:
    lookup = match_build_slot_lookup(radiant_players, dire_players)
    events = []
    for k in ("objectives", "teamfights"):
        v = get(match, k)
        if is_array(v):
            events += values(v)
    return render_timeline_events_tab(events, lookup, heroes,
                                      "Недостаточно ключевых событий, чтобы собрать историю матча.")
