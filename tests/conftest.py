import pytest

from overpass_bulk.overpass import OverpassClient


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {"elements": []}

    def json(self):
        return self._payload


class FakeSession:
    """Plays back scripted responses and records which URL each call used.

    ``script`` is a list of FakeResponse or exceptions, or a callable
    (url, query) -> FakeResponse.
    """

    def __init__(self, script):
        self.script = script
        self.calls = []

    def post(self, url, data=None, headers=None, timeout=None):
        query = (data or {}).get("data", "")
        self.calls.append((url, query, headers))
        if callable(self.script):
            return self.script(url, query)
        item = self.script[min(len(self.calls) - 1, len(self.script) - 1)]
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def make_client():
    def _make(script, mirrors=("http://a/api", "http://b/api"), **kw):
        session = FakeSession(script)
        client = OverpassClient(
            mirrors=list(mirrors), query_delay=0, backoff=0, session=session,
            sleep=lambda _s: None, **kw,
        )
        return client, session

    return _make
