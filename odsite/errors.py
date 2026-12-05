"""Error box / page (ported from src/errors.php)."""
from .php import e, to_str
from .helpers import asset_url
from . import request_ctx


def render_error_box(title: str, message: str, details=()) -> str:
    o = ['<div class="rounded border border-l-4 border-dire bg-[#3a1014] px-4 py-3.5 text-[#ffd9d9]" role="alert">',
         f'<strong class="mb-1.5 block text-base text-white">{e(title)}</strong>',
         f'<p class="m-0 mb-2.5">{e(message)}</p>']
    if details:
        o.append('<ul class="m-0 list-disc pl-5">')
        o += [f"<li>{e(to_str(d))}</li>" for d in details]
        o.append("</ul>")
    o.append("</div>")
    return "\n".join(o)


def render_error_page(title: str, message: str, details=()) -> str:
    request_ctx.set_status(500)
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{e(title)}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {{
            corePlugins: {{ preflight: false }},
            theme: {{ extend: {{ colors: {{
                base: '#0f1417', surface: '#1c242d', main: '#d6d9dc', dire: '#e74c3c',
            }}, boxShadow: {{ card: '0 4px 15px rgba(0, 0, 0, 0.5)' }} }} }},
        }};
    </script>
    <link rel="stylesheet" href="{e(asset_url('css/root.css'))}">
    <link rel="stylesheet" href="{e(asset_url('css/base.css'))}">
</head>
<body class="bg-base text-main">
    <main class="mx-auto max-w-[1200px] rounded-lg bg-surface p-5 shadow-card">
        {render_error_box(title, message, details)}
    </main>
</body>
</html>
"""
