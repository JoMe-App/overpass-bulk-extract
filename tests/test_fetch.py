import re

from overpass_bulk.fetch import bbox, fetch_pois, fetch_rails, fetch_roads

from conftest import FakeResponse

BOUNDS = {"north": 52.4, "south": 52.3, "east": 4.95, "west": 4.85}
TRUNC = {"elements": [], "remark": "runtime error: maxsize"}


def _bbox_of(query):
    m = re.search(r"\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\);", query)
    return tuple(float(v) for v in m.groups())


def test_bbox_order_is_south_west_north_east():
    assert bbox(BOUNDS) == "52.3,4.85,52.4,4.95"


def test_roads_split_into_major_and_minor_queries(make_client):
    client, session = make_client(lambda url, q: FakeResponse(200, {"elements": [{"type": "way", "id": len(q)}]}))
    roads = fetch_roads(client, BOUNDS)
    assert len(session.calls) == 2
    major, minor = session.calls[0][1], session.calls[1][1]
    assert '"highway"="motorway"' in major and '"highway"="residential"' not in major
    assert '"highway"="residential"' in minor and '"highway"="motorway"' not in minor
    assert "out center" in major and "out center" in minor
    assert len(roads) == 2


def test_rails_query_covers_all_types(make_client):
    client, session = make_client([FakeResponse(200, {"elements": [{"id": 1}]})])
    fetch_rails(client, BOUNDS)
    q = session.calls[0][1]
    for t in ("tram", "light_rail", "subway", "rail"):
        assert f'"railway"="{t}"' in q


def test_pois_use_any_value_selectors_for_shop_and_office(make_client):
    client, session = make_client([FakeResponse(200, {"elements": [{"id": 1}]})])
    fetch_pois(client, BOUNDS)
    commercial = session.calls[0][1]
    assert 'node["shop"](' in commercial
    assert 'node["office"](' in commercial
    assert 'node["amenity"="cafe"](' in commercial


def test_every_query_sets_timeout_and_maxsize(make_client):
    client, session = make_client([FakeResponse(200, {"elements": [{"id": 1}]})])
    fetch_roads(client, BOUNDS)
    for _, q, _ in session.calls:
        assert "[timeout:180]" in q and "[maxsize:134217728]" in q


def test_truncated_area_is_split_into_four_quadrants_and_deduplicated(make_client):
    full = _bbox_of_full = (BOUNDS["south"], BOUNDS["west"], BOUNDS["north"], BOUNDS["east"])

    def script(url, query):
        if _bbox_of(query) == full:
            return FakeResponse(200, TRUNC)
        # every quadrant returns the same shared element plus one of its own
        own = hash(_bbox_of(query)) % 10_000 + 100
        return FakeResponse(200, {"elements": [{"type": "way", "id": 1}, {"type": "way", "id": own}]})

    client, _ = make_client(script)
    rails = fetch_rails(client, BOUNDS)
    ids = [e["id"] for e in rails]
    assert ids.count(1) == 1          # shared element de-duplicated
    assert len(ids) == 5              # 1 shared + 4 quadrant-specific


def test_dedup_distinguishes_element_types(make_client):
    full = (BOUNDS["south"], BOUNDS["west"], BOUNDS["north"], BOUNDS["east"])

    def script(url, query):
        if _bbox_of(query) == full:
            return FakeResponse(200, TRUNC)
        return FakeResponse(200, {"elements": [{"type": "node", "id": 7}, {"type": "way", "id": 7}]})

    client, _ = make_client(script)
    rails = fetch_rails(client, BOUNDS)
    assert sorted((e["type"], e["id"]) for e in rails) == [("node", 7), ("way", 7)]


def test_still_truncated_at_max_depth_keeps_partial_data(make_client):
    """The last level must return what Overpass sent, not drop it."""
    partial = {"elements": [{"type": "way", "id": 5}], "remark": "maxsize"}
    client, _ = make_client(lambda url, q: FakeResponse(200, partial))
    rails = fetch_rails(client, BOUNDS)
    assert [e["id"] for e in rails] == [5]
