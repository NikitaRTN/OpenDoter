"""Per-request state (cookies, query string, HTTP status) — the PHP superglobals."""
import contextvars

_cookies = contextvars.ContextVar("cookies", default={})
_query = contextvars.ContextVar("query", default={})
_status = contextvars.ContextVar("status", default=None)


def set_request(cookies: dict, query: dict) -> None:
    _cookies.set(cookies)
    _query.set(query)
    _status.set([200])


def cookies() -> dict:
    return _cookies.get()


def query() -> dict:
    return _query.get()


def set_status(code: int) -> None:
    st = _status.get()
    if st is not None:
        st[0] = code


def status() -> int:
    st = _status.get()
    return st[0] if st else 200
