"""Full-page renderers shared by the WSGI app and the fixture tests."""
from .layout import render_footer, render_header
from .views import render_match_view


def render_match_page(ctx: dict, tab: str, route: dict) -> str:
    v = dict(ctx)
    v.update({"current_tab": tab, "route": route})
    return render_header(v) + render_match_view(v, tab) + render_footer()


def render_player_page(ctx: dict, route: dict) -> str:
    from .components.player import render_player_profile
    v = dict(ctx)
    v.update({"page_title": "Профиль игрока", "route": route})
    return (render_header(v) + render_player_profile(ctx["player_profile"], ctx["player_matches"], ctx["heroes"],
                                                     ctx.get("player_stats") or [])
            + render_footer())


def render_search_page_full(ctx: dict, route: dict) -> str:
    from .components.search import render_search_page
    v = {"page_title": "Поиск", "search_query": route.get("query", ctx.get("query", "")), "route": route}
    return (render_header(v) + render_search_page(ctx["query"], ctx["search_players"], ctx["search_match"])
            + render_footer())


def render_home_full(account_id, me, route: dict) -> str:
    from .components.home import render_home_page
    v = {"page_title": "OpenDoter", "route": route}
    return render_header(v) + render_home_page(account_id, me) + render_footer()
