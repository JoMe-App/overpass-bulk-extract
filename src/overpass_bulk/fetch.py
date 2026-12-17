"""What gets extracted from OSM, and how big results are handled.

Each fetcher splits its work into small Overpass queries (major and minor
roads, commercial and public POIs) to avoid 504s. If a result is truncated,
the bounding box is split into four quadrants and fetched again, up to
``max_depth`` levels (2 levels = at most 16 tiles), with de-duplication by
OSM element id.
"""

from __future__ import annotations

import logging
from typing import Callable, Dict, List

from .overpass import MAX_SIZE, SERVER_TIMEOUT_S, OverpassClient, OverpassTruncated

logger = logging.getLogger(__name__)

Bounds = Dict[str, float]  # keys: north, south, east, west

_HEADER = f"[out:json][timeout:{SERVER_TIMEOUT_S}][maxsize:{MAX_SIZE}];"

MAJOR_ROADS = (
    "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link",
    "secondary", "secondary_link", "tertiary", "tertiary_link",
)
MINOR_ROADS = (
    "residential", "living_street", "pedestrian", "cycleway", "footway", "service",
    "unclassified",
)
RAIL_TYPES = ("tram", "light_rail", "subway", "rail")

# Selectors are (key, value). value None means "any value for this key".
COMMERCIAL_POIS = (
    ("shop", None), ("amenity", "restaurant"), ("amenity", "cafe"), ("amenity", "bar"),
    ("amenity", "fast_food"), ("amenity", "pub"), ("amenity", "nightclub"), ("office", None),
)
PUBLIC_POIS = (
    ("amenity", "cinema"), ("amenity", "theatre"), ("amenity", "marketplace"),
    ("amenity", "school"), ("amenity", "university"), ("amenity", "hospital"),
    ("amenity", "place_of_worship"), ("tourism", "attraction"), ("tourism", "museum"),
    ("tourism", "hotel"), ("railway", "station"), ("railway", "tram_stop"),
    ("highway", "bus_stop"),
)

# fetch_fn(bounds, allow_partial) -> elements. With allow_partial False it
# raises OverpassTruncated on a cut-off result.
FetchFn = Callable[[Bounds, bool], List[Dict]]


def bbox(bounds: Bounds) -> str:
    """Overpass bbox order: south, west, north, east."""
    return f"{bounds['south']},{bounds['west']},{bounds['north']},{bounds['east']}"


def _selector(kind: str, key: str, value, box: str) -> str:
    tag = f'["{key}"]' if value is None else f'["{key}"="{value}"]'
    return f"{kind}{tag}({box});"


def _build_query(kind: str, selectors, box: str, out: str) -> str:
    body = "\n      ".join(_selector(kind, k, v, box) for k, v in selectors)
    return f"{_HEADER}\n    (\n      {body}\n    );\n    {out};"


def fetch_with_quadrant_fallback(
    bounds: Bounds, fetch_fn: FetchFn, label: str, depth: int = 0, max_depth: int = 2
) -> List[Dict]:
    try:
        return fetch_fn(bounds, False)
    except OverpassTruncated:
        if depth >= max_depth:
            logger.error(
                "[%s] still truncated at max quadrant depth %d; keeping partial data, "
                "accuracy for the densest tiles may be reduced.", label, max_depth,
            )
            return fetch_fn(bounds, True)

        logger.warning("[%s] truncated at depth %d, splitting into quadrants", label, depth)
        mid_lat = (bounds["north"] + bounds["south"]) / 2
        mid_lng = (bounds["east"] + bounds["west"]) / 2
        quadrants = [
            {"north": bounds["north"], "south": mid_lat, "west": bounds["west"], "east": mid_lng},
            {"north": bounds["north"], "south": mid_lat, "west": mid_lng, "east": bounds["east"]},
            {"north": mid_lat, "south": bounds["south"], "west": bounds["west"], "east": mid_lng},
            {"north": mid_lat, "south": bounds["south"], "west": mid_lng, "east": bounds["east"]},
        ]

        seen = set()
        merged: List[Dict] = []
        for quadrant in quadrants:
            for element in fetch_with_quadrant_fallback(
                quadrant, fetch_fn, label, depth + 1, max_depth
            ):
                eid = (element.get("type"), element.get("id"))
                if eid not in seen:
                    seen.add(eid)
                    merged.append(element)
        logger.info("[%s] quadrant merge at depth %d: %d unique elements",
                    label, depth, len(merged))
        return merged


def fetch_roads(client: OverpassClient, bounds: Bounds) -> List[Dict]:
    def one(b: Bounds, partial: bool) -> List[Dict]:
        box = bbox(b)
        major = client.query(_build_query("way", [("highway", v) for v in MAJOR_ROADS], box,
                                          "out center"), "roads-major", not partial)
        minor = client.query(_build_query("way", [("highway", v) for v in MINOR_ROADS], box,
                                          "out center"), "roads-minor", not partial)
        return major + minor

    return fetch_with_quadrant_fallback(bounds, one, "roads")


def fetch_rails(client: OverpassClient, bounds: Bounds) -> List[Dict]:
    def one(b: Bounds, partial: bool) -> List[Dict]:
        q = _build_query("way", [("railway", v) for v in RAIL_TYPES], bbox(b), "out center")
        return client.query(q, "rails", not partial)

    return fetch_with_quadrant_fallback(bounds, one, "rails")


def fetch_pois(client: OverpassClient, bounds: Bounds) -> List[Dict]:
    def one(b: Bounds, partial: bool) -> List[Dict]:
        box = bbox(b)
        commercial = client.query(_build_query("node", COMMERCIAL_POIS, box, "out"),
                                  "pois-commercial", not partial)
        public = client.query(_build_query("node", PUBLIC_POIS, box, "out"),
                              "pois-public", not partial)
        return commercial + public

    return fetch_with_quadrant_fallback(bounds, one, "pois")
