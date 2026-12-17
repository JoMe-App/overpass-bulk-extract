# How extraction works

## Pipeline

```text
bounds -> split into small queries -> Overpass (retry, rotate mirrors)
       -> truncated? -> split into quadrants and repeat (max 2 levels)
       -> merge and de-duplicate -> refuse empty results -> write JSON
```

## Failure modes it is built for

| Problem on public servers | What the client does |
| --- | --- |
| HTTP 429 rate limit | Waits `backoff * attempt` seconds, retries on the next mirror |
| HTTP 504 gateway timeout, 406 | Same as 429 |
| Request timeout | Same as 429. The request timeout is 220 s, 40 s above the server-side 180 s limit |
| Result silently cut off at the size cap | Detected from the `remark` field. The area is split in four and each quadrant is fetched again |
| Query too heavy for one request | Roads are split into major and minor, POIs into commercial and public |
| Every retry fails | `query()` returns an empty list. The extractor then raises `ExtractionError` instead of writing an empty file |
| Other HTTP status or a network error | Not retried. Logged, and an empty list is returned |

The size cap is set explicitly with `[maxsize:134217728]` (128 MB). Without it,
a query killed by the server's own limit can return partial data with a 200
status.

## Quadrant splitting

When a fetch is truncated, the bounding box is split at its midpoints into four
quadrants and each is fetched. A quadrant that is still truncated splits again,
up to two levels, so at most 16 tiles. Results are merged and de-duplicated by
`(type, id)`, because an element that crosses a tile edge is returned by both
tiles, and a node and a way can share the same numeric id.

If a tile is still truncated at the maximum depth, the partial result is kept and
an error is logged. Densely mapped areas may then be under-counted. If you see
that message, use a smaller area or a local server with higher limits.

## Why empty means failure

A real city has roads and points of interest. If a fetch returns none, the cause
is nearly always an Overpass failure or an import that does not cover the area.
Writing it out would look like valid data and quietly poison anything built on
it, so the extractor skips the area, writes nothing, and exits with code 1.
Rail lines are the exception: many places have none.

## Known limitations

- **Ways become points.** Roads and rails use `out center`, so a long way is
  represented by one point. Anything that measures distance to these features
  inherits that approximation.
- **Nodes only for POIs.** Buildings and venues mapped as areas are missed.
  Counts depend on how a region's mappers tag things.
- **OSM coverage varies.** Completeness differs a lot between regions. An extract
  is a view of the map as mapped, not as it is on the ground.
- **Snapshot in time.** A local server reflects the date of the import.
- **No tag-level configuration yet.** The selector lists are constants in
  `fetch.py`, not options.

## Ideas for further work

These are not implemented:

- Make the feature selectors configurable per run.
- Record the OSM data timestamp from the Overpass response (`osm3s`) in each
  extract, for reproducibility.
- Include areas mapped as ways and relations for POIs.
- Support for incremental updates on a local server.
- Resume after an interrupted multi-area run.
- Integration tests against a small local Overpass fixture in CI.
