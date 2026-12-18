"""Port of src/footer.php."""

from __future__ import annotations

from .core import out


def render_footer() -> None:
    out("\n    </div>\n</body>\n</html>\n")
