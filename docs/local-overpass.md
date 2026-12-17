# Running your own Overpass server

For more than a handful of areas, use a local Overpass instance. The public
mirrors rate-limit bulk runs: a full run against them can stall for hours and
never finish. With a local instance and `--no-delay`, a country-sized run takes
about an hour instead of many.

These steps use Docker, the [`wiktorn/overpass-api`](https://github.com/wiktorn/Overpass-API)
image, and an OSM extract from [Geofabrik](https://download.geofabrik.de).
They were tried on the Netherlands extract. They are not covered by this repo's
tests, and the image may change, so check its README if a step fails.

## 1. Download an extract

Pick an extract that covers every area you want to query.

```bash
mkdir -p ~/overpass-nl && cd ~/overpass-nl
curl -L -o netherlands.osm.pbf \
  https://download.geofabrik.de/europe/netherlands-latest.osm.pbf
```

## 2. Convert to `.osm.bz2`

The image imports bzip2 OSM files. Geofabrik ships `.pbf`, so convert once with
`osmium`, which is available inside the image:

```bash
docker run --rm --entrypoint osmium -v ~/overpass-nl:/data wiktorn/overpass-api \
  cat /data/netherlands.osm.pbf -o /data/netherlands.osm.bz2 --overwrite
```

## 3. Import

```bash
docker run --rm -e OVERPASS_MODE=init -e OVERPASS_META=no \
  -e OVERPASS_PLANET_URL=file:///data/netherlands.osm.bz2 \
  -v ~/overpass-nl:/data -v ~/overpass-nl-db:/db wiktorn/overpass-api
```

The container exits when the import finishes. Netherlands took roughly 15 to 30
minutes. Larger regions take longer and need more disk.

## 4. Serve

```bash
docker run -d --name overpass-serve -v ~/overpass-nl-db:/db \
  -p 12346:80 wiktorn/overpass-api
```

Check it is ready:

```bash
curl 'http://localhost:12346/api/interpreter' \
  --data 'data=[out:json];node(51.44,5.46,51.45,5.47);out 1;'
```

## 5. Point the extractor at it

```bash
export OVERPASS_MIRRORS="http://localhost:12346/api/interpreter"

overpass-bulk-extract extract --areas-file areas.json --out out/ --no-delay
```

## Coverage matters

The server only knows what you imported. An area outside the extract returns
zero elements, and the extractor correctly reports it as skipped instead of
writing an empty file. If a whole country comes back skipped, you most likely
imported the wrong region.

To cover more countries, import more than one extract, or build those areas
against a public instance or a second region-specific server.

## Keeping data fresh

The imported database is a snapshot of the day you downloaded the extract.
Re-download and re-import to refresh it. Keep a note of the extract date next to
your outputs so results are reproducible.
