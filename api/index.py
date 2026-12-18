"""Vercel Python serverless entrypoint delegating directly to app.py."""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import Handler, OpenDoterApp  # noqa: E402

_app = OpenDoterApp()


class handler(Handler):  # noqa: N801 - Vercel expects lowercase `handler`
    app = _app
