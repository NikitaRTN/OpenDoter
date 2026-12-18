"""Port of src/errors.php (error box and standalone error page)."""

from __future__ import annotations

from .core import out, response_status
from .helpers import e, asset_url


def render_error_box(title: str, message: str, details: list | None = None) -> None:
    if details is None:
        details = []
    out(
        '    <div class="rounded border border-l-4 border-dire bg-[#3a1014] px-4 py-3.5 text-[#ffd9d9]" role="alert">\n'
        '        <strong class="mb-1.5 block text-base text-white">'
        + e(title)
        + "</strong>\n"
        '        <p class="m-0 mb-2.5">'
        + e(message)
        + "</p>"
    )
    if details != []:
        out(
            '            <ul class="m-0 list-disc pl-5">'
        )
        for detail in details:
            out(
                "                    <li>"
                + e(detail)
                + "</li>"
            )
        out(
            "            </ul>"
        )
    out(
        "    </div>\n    "
    )


def render_error_page(title: str, message: str, details: list | None = None) -> None:
    if details is None:
        details = []
    response_status(500)
    out(
        "    <!DOCTYPE html>\n"
        '    <html lang="ru">\n'
        "    <head>\n"
        '        <meta charset="UTF-8">\n'
        '        <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "        <title>"
        + e(title)
        + "</title>\n"
        '        <script src="https://cdn.tailwindcss.com"></script>\n'
        "        <script>\n"
        "            tailwind.config = {\n"
        "                corePlugins: { preflight: false },\n"
        "                theme: { extend: { colors: {\n"
        "                    base: '#0f1417', surface: '#1c242d', main: '#d6d9dc', dire: '#e74c3c',\n"
        "                }, boxShadow: { card: '0 4px 15px rgba(0, 0, 0, 0.5)' } } },\n"
        "            };\n"
        "        </script>\n"
        '        <link rel="stylesheet" href="'
        + e(asset_url("css/root.css"))
        + '">\n'
        '        <link rel="stylesheet" href="'
        + e(asset_url("css/base.css"))
        + '">\n'
        "    </head>\n"
        '    <body class="bg-base text-main">\n'
        '        <main class="mx-auto max-w-[1200px] rounded-lg bg-surface p-5 shadow-card">\n'
    )
    render_error_box(title, message, details)
    out(
        "        </main>\n"
        "    </body>\n"
        "    </html>\n"
    )
