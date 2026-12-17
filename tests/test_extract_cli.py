import json

import pytest

from overpass_bulk import cli
from overpass_bulk.extract import ExtractionError, extract_area, validate_bounds

from conftest import FakeResponse

BOUNDS = {"north": 52.4, "south": 52.3, "east": 4.95, "west": 4.85}


def _by_kind(query):
    if "node[" in query:
        return [{"type": "node", "id": 2, "lat": 52.35, "lon": 4.9, "tags": {"amenity": "cafe"}}]
    return [{"type": "way", "id": 1, "center": {"lat": 52.35, "lon": 4.9}, "tags": {"highway": "primary"}}]


def _healthy(url, query):
    return FakeResponse(200, {"elements": _by_kind(query)})


def test_extract_area_returns_raw_elements_and_attribution(make_client):
    client, _ = make_client(_healthy)
    result = extract_area(client, "Testville", BOUNDS)
    assert result["name"] == "Testville"
    assert result["bounds"] == BOUNDS
    assert "OpenStreetMap" in result["attribution"] and "ODbL" in result["attribution"]
    assert result["counts"]["roads"] == len(result["roads"]) > 0
    assert result["pois"][0]["tags"] == {"amenity": "cafe"}   # untouched Overpass element


def test_empty_rails_is_allowed(make_client):
    def script(url, query):
        if '"railway"' in query:
            return FakeResponse(200, {"elements": []})
        return _healthy(url, query)

    client, _ = make_client(script)
    assert extract_area(client, "Testville", BOUNDS)["rails"] == []


def test_empty_roads_is_an_error_not_an_empty_extract(make_client):
    client, _ = make_client(lambda u, q: FakeResponse(200, {"elements": []}))
    with pytest.raises(ExtractionError, match="road ways"):
        extract_area(client, "Testville", BOUNDS)


def test_empty_pois_is_an_error(make_client):
    def script(url, query):
        return FakeResponse(200, {"elements": [] if "node[" in query else _by_kind(query)})

    client, _ = make_client(script)
    with pytest.raises(ExtractionError, match="POIs"):
        extract_area(client, "Testville", BOUNDS)


@pytest.mark.parametrize("bad", [
    {"north": 1, "south": 2, "east": 4, "west": 3},
    {"north": 2, "south": 1, "east": 3, "west": 4},
    {"north": 95, "south": 1, "east": 4, "west": 3},
    {"north": 2, "south": 1, "east": 200, "west": 3},
    {"north": 2, "south": 1, "east": 4},
])
def test_validate_bounds_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        validate_bounds(bad)


def test_cli_writes_one_file_per_area(monkeypatch, tmp_path, make_client):
    client, _ = make_client(_healthy)
    monkeypatch.setattr(cli.OverpassClient, "from_env", classmethod(lambda cls, **kw: client))
    areas = tmp_path / "areas.json"
    areas.write_text(json.dumps({"Test Ville": BOUNDS, "Other": BOUNDS}))
    out = tmp_path / "out"

    assert cli.main(["extract", "--areas-file", str(areas), "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["Other.json", "Test-Ville.json"]
    assert json.loads((out / "Other.json").read_text())["counts"]["roads"] > 0


def test_cli_skips_failed_area_and_exits_nonzero(monkeypatch, tmp_path, make_client):
    client, _ = make_client(lambda u, q: FakeResponse(200, {"elements": []}))
    monkeypatch.setattr(cli.OverpassClient, "from_env", classmethod(lambda cls, **kw: client))
    out = tmp_path / "out"

    code = cli.main(["extract", "--name", "Empty", "--bounds", "52.4,52.3,4.95,4.85", "--out", str(out)])
    assert code == 1
    assert list(out.iterdir()) == []      # nothing written for a failed area


def test_cli_requires_name_with_bounds(capsys):
    with pytest.raises(SystemExit):
        cli.main(["extract", "--bounds", "52.4,52.3,4.95,4.85"])
