import pytest
import requests

from overpass_bulk.overpass import OverpassClient, OverpassTruncated

from conftest import FakeResponse

OK = {"elements": [{"type": "way", "id": 1}]}


def test_returns_elements_on_200(make_client):
    client, session = make_client([FakeResponse(200, OK)])
    assert client.query("q", "t") == OK["elements"]
    assert len(session.calls) == 1


def test_sends_user_agent(make_client):
    client, session = make_client([FakeResponse(200, OK)], user_agent="me/1 (x@y.z)")
    client.query("q", "t")
    assert session.calls[0][2] == {"User-Agent": "me/1 (x@y.z)"}


def test_rate_limit_retries_on_the_other_mirror(make_client):
    client, session = make_client([FakeResponse(429), FakeResponse(200, OK)])
    assert client.query("q", "t") == OK["elements"]
    urls = [c[0] for c in session.calls]
    assert urls == ["http://a/api", "http://b/api"]


def test_gateway_timeout_and_406_are_retried(make_client):
    client, session = make_client([FakeResponse(504), FakeResponse(406), FakeResponse(200, OK)])
    assert client.query("q", "t") == OK["elements"]
    assert len(session.calls) == 3


def test_request_timeout_is_retried(make_client):
    client, session = make_client([requests.exceptions.Timeout(), FakeResponse(200, OK)])
    assert client.query("q", "t") == OK["elements"]
    assert len(session.calls) == 2


def test_gives_up_after_max_retries_returns_empty(make_client):
    client, session = make_client([FakeResponse(429)], max_retries=3)
    assert client.query("q", "t") == []
    assert len(session.calls) == 3


def test_unexpected_status_does_not_retry(make_client):
    client, session = make_client([FakeResponse(400)])
    assert client.query("q", "t") == []
    assert len(session.calls) == 1


def test_network_error_returns_empty(make_client):
    client, _ = make_client([requests.exceptions.ConnectionError("boom")])
    assert client.query("q", "t") == []


def test_single_mirror_still_retries(make_client):
    client, session = make_client([FakeResponse(429), FakeResponse(200, OK)], mirrors=("http://only/api",))
    assert client.query("q", "t") == OK["elements"]
    assert [c[0] for c in session.calls] == ["http://only/api"] * 2


def test_truncation_remark_raises_when_asked(make_client):
    payload = {"elements": [], "remark": "runtime error: Query run out of memory ... maxsize"}
    client, _ = make_client([FakeResponse(200, payload)])
    with pytest.raises(OverpassTruncated):
        client.query("q", "t", raise_on_truncation=True)


def test_truncation_remark_returns_partial_when_not_asked(make_client):
    payload = {"elements": [{"id": 9}], "remark": "maxsize exceeded"}
    client, _ = make_client([FakeResponse(200, payload)])
    assert client.query("q", "t") == [{"id": 9}]


def test_from_env_reads_mirrors_and_delay(monkeypatch):
    monkeypatch.setenv("OVERPASS_MIRRORS", "http://x/api, http://y/api")
    monkeypatch.setenv("OVERPASS_QUERY_DELAY", "0")
    client = OverpassClient.from_env()
    assert client.mirrors == ["http://x/api", "http://y/api"]
    assert client.query_delay == 0.0


def test_from_env_overrides_win(monkeypatch):
    monkeypatch.setenv("OVERPASS_QUERY_DELAY", "7")
    assert OverpassClient.from_env(query_delay=0.0).query_delay == 0.0
