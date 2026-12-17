# overpass-bulk-extract

Reliable bulk extraction of roads, rail lines and points of interest from
OpenStreetMap through the Overpass API, plus a documented setup for running
your own Overpass server.

Public Overpass servers are built for small queries. Pull a whole city, or many
cities, and you hit rate limits (HTTP 429), gateway timeouts (504), and
worst of all results that are silently cut off but still return status 200. This
project handles those failure modes so a bulk run finishes with data you can
trust, or fails loudly.

## What it does

- **Splits queries** into small pieces (major and minor roads, commercial and
  public POIs) so they stay under server limits.
- **Detects truncation** from the `remark` field Overpass adds when a result hits
  its size or runtime cap, and re-fetches the area as four quadrants (up to two
  levels, at most 16 tiles), de-duplicating by element type and id.
- **Retries with backoff** on 406, 429, 504 and timeouts, and rotates mirrors so a
  retry never goes back to the server that just failed.
- **Refuses empty results.** An area with no roads or no POIs is reported as a
  failure and nothing is written, so a failed fetch is never mistaken for an
  empty place.
- **Runs against your own server.** `--no-delay` removes the politeness pauses for
  a private instance. See [docs/local-overpass.md](docs/local-overpass.md).

## Install

```bash
pip install -e ".[dev]"
```

Python 3.10 or newer. The only runtime dependency is `requests`.

## Use

One area, by bounding box (`NORTH,SOUTH,EAST,WEST`):

```bash
overpass-bulk-extract extract --name Amsterdam \
  --bounds 52.4311,52.2780,5.0792,4.7287 \
  --user-agent "my-project/1.0 (me@example.org)" -v
```

Many areas from a file:

```json
{
  "Amsterdam": {"north": 52.4311, "south": 52.2780, "east": 5.0792, "west": 4.7287},
  "Utrecht":   {"north": 52.1500, "south": 52.0300, "east": 5.2000, "west": 5.0200}
}
```

```bash
overpass-bulk-extract extract --areas-file areas.json --out out/ \
  --mirror http://localhost:12346/api/interpreter --no-delay
```

Each area becomes `out/<name>.json`. The exit code is 1 if any area was skipped.

### From Python

```python
from overpass_bulk import OverpassClient, extract_area

client = OverpassClient(user_agent="my-project/1.0 (me@example.org)")
result = extract_area(client, "Amsterdam",
                      {"north": 52.4311, "south": 52.2780, "east": 5.0792, "west": 4.7287})
print(result["counts"])   # {'roads': ..., 'rails': ..., 'pois': ...}
```

### Output

```json
{
  "schema_version": 1,
  "attribution": "Contains data from OpenStreetMap, © OpenStreetMap contributors, ... ODbL 1.0 ...",
  "name": "Amsterdam",
  "bounds": {"north": 0, "south": 0, "east": 0, "west": 0},
  "counts": {"roads": 0, "rails": 0, "pois": 0},
  "roads": [],
  "rails": [],
  "pois": []
}
```

`roads` and `rails` are ways with a centre point (`out center`). `pois` are nodes.
Elements are the unmodified Overpass output.

## What gets extracted

| Layer | OSM features |
| --- | --- |
| roads | `highway` = motorway, trunk, primary, secondary, tertiary and their links, residential, living_street, pedestrian, cycleway, footway, service, unclassified |
| rails | `railway` = tram, light_rail, subway, rail |
| pois | `shop`, `office`, restaurants, cafes, bars, pubs, nightclubs, fast food, cinemas, theatres, markets, schools, universities, hospitals, places of worship, tourist attractions, museums, hotels, railway stations, tram stops, bus stops |

The selector lists are in [`src/overpass_bulk/fetch.py`](src/overpass_bulk/fetch.py).

## Limits to know about

- Ways are reduced to a single centre point, so a long way is represented by one
  location. This is a known approximation, not a bug.
- POIs are nodes only. Features mapped as areas (buildings, large venues) are not
  extracted.
- Truncation that persists after two levels of quadrant splitting keeps the
  partial result and logs an error.

More detail in [docs/extraction.md](docs/extraction.md).

## Tests

```bash
pytest
```

All tests run offline against a fake HTTP session. Nothing in the suite contacts
a real Overpass server, and the local-server steps in `docs/local-overpass.md`
are documentation, not covered by tests.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and
the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, follow
[SECURITY.md](SECURITY.md).

## Licence

Copyright 2026 Sa'i. Code: Apache-2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE).

Extracted data is OpenStreetMap data and stays under the ODbL, see
[ATTRIBUTION.md](ATTRIBUTION.md). Please read it before you publish extracts.
