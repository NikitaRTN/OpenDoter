"""Chat tab (ported from src/components/tabs/chat.php)."""
from ...php import get, is_array
from ..match_tabs import match_build_slot_lookup, render_chat_messages_tab


def render_chat_match_tab(match, radiant_players, dire_players, heroes) -> str:
    lookup = match_build_slot_lookup(radiant_players, dire_players)
    chat = get(match, "chat")
    return render_chat_messages_tab(chat if is_array(chat) else [], lookup, heroes)
