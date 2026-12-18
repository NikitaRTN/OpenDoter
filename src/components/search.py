"""Port of src/components/search.php."""

from __future__ import annotations

from ..core import out
from ..helpers import e, match_url, php_empty, php_str, player_url


def render_search_page(query: str, players: list, match: dict | None) -> None:
    out(
        '    <section class="mb-5 rounded-lg border border-line bg-panel p-4">\n'
        '        <div class="mb-3 flex items-center justify-between border-b border-line pb-1.5">\n'
        '            <div>\n'
        '                <span class="text-base font-bold uppercase tracking-wide text-main">Поиск</span>\n'
        '                <span class="text-muted"> - игроки и матчи</span>\n'
        '            </div>\n'
        '        </div>\n'
        '\n'
    )
    if query == "":
        out('            <div class="mb-3.5 rounded-lg border border-line bg-black/15 p-3">Введите ник игрока или Match ID в поиск сверху.</div>\n        ')
    if match is not None:
        match_id = match.get("match_id")
        out(
            '            <div class="mb-3.5 flex items-center justify-between rounded-lg border border-line bg-black/15 p-3">\n'
            '                <span>Найден матч #'
            + e(match_id)
            + '</span>\n'
            '                <a class="inline-block rounded border border-link bg-link/10 px-4 py-2 text-xs font-bold uppercase text-link transition-colors hover:bg-link/20 hover:text-link-hover" href="'
            + e(match_url(php_str(match_id), "overview"))
            + '">Открыть обзор</a>\n'
            '            </div>\n        '
        )
    if len(players) > 0:
        out(
            '\n            <div class="overflow-x-auto">\n'
            '            <table class="w-full border-collapse">\n'
            '                <thead>\n'
            '                    <tr>\n'
            '                        <th class="border-b-2 border-line bg-surface px-2.5 py-2 text-left text-[11px] font-normal uppercase text-muted">Игрок</th>\n'
            '                        <th class="border-b-2 border-line bg-surface px-2.5 py-2 text-center text-[11px] font-normal uppercase text-muted">Account ID</th>\n'
            '                    </tr>\n'
            '                </thead>\n'
            '                <tbody>\n'
            '                    '
        )
        for player in players[:20]:
            avatar = player.get("avatarfull")
            if avatar is None:
                avatar = ""
            account_id = player.get("account_id")
            if account_id is None:
                account_id = 0
            personaname = player.get("personaname")
            if personaname is None:
                personaname = "Игрок"
            cell = (
                '                        <tr class="hover:bg-row-hover">\n'
                '                            <td class="border-b border-line px-2.5 py-1.5">\n'
                '                                <div class="flex items-center gap-2.5">\n'
            )
            if not php_empty(avatar):
                cell += (
                    '                                    <img class="h-8 w-8 rounded object-cover" src="'
                    + e(avatar)
                    + '" alt="">'
                )
            cell += (
                ('\n                                    ' if php_empty(avatar) else '')
                + '<a class="font-bold text-link no-underline hover:underline" href="'
                + e(player_url(account_id))
                + '">'
                + e(personaname)
                + '</a>\n'
                '                                </div>\n'
                '                            </td>\n'
                '                            <td class="border-b border-line px-2.5 py-1.5 text-center">'
                + e(player.get("account_id") if player.get("account_id") is not None else "-")
                + '</td>\n'
                '                        </tr>\n'
                '                    '
            )
            out(cell)
        out(
            '\n                </tbody>\n'
            '            </table>\n'
            '            </div>\n        '
        )
    elif query != "" and match is None:
        out('\n            <div class="rounded-lg border border-line bg-black/15 p-3">Ничего не найдено.</div>\n        ')
    out('\n    </section>\n    ')
