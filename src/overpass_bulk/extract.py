"""Extract raw OSM features for an area.

The output is the raw Overpass elements, unmodified, so it is an extract of
OpenStreetMap data and therefore stays under the ODbL (see ATTRIBUTION.md).
"""

from __future__ import annotations

import logging
from typing import Dict

from .fetch import Bounds, fetch_pois, fetch_rails, fetch_roads
from .overpass import OverpassClient

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
ATTRIBUTION = (
    "Contains data from OpenStreetMap, © OpenStreetMap contributors, "
    "available under the Open Database Licence (ODbL) 1.0. "
    "https://www.openstreetmap.org/copyright"
)


class ExtractionError(Exception):
    """A fetch came back implausibly empty (usually an Overpass failure).

    Raised instead of writing an empty extract, so a failed run is never
    mistaken for an area that has no roads or no points of interest.
    """


def validate_bounds(bounds: Bounds) -> None:
    for key in ("north", "south", "east", "west"):
        if key not in bounds:
            raise ValueError(f"bounds is missing {key!r}")
    if not bounds["south"] < bounds["north"]:
        raise ValueError("bounds: south must be less than north")
    if not bounds["west"] < bounds["east"]:
        raise ValueError("bounds: west must be less than east")
    if bounds["south"] < -90 or bounds["north"] > 90:
        raise ValueError("bounds: latitude must be within [-90, 90]")
    if bounds["west"] < -180 or bounds["east"] > 180:
        raise ValueError("bounds: longitude must be within [-180, 180]")


def extract_area(client: OverpassClient, name: str, bounds: Bounds) -> Dict:
    """Fetch roads, rail lines and points of interest inside ``bounds``.

    Raises :class:`ExtractionError` if roads or POIs come back empty. Rails may
    legitimately be empty.
    """
    validate_bounds(bounds)

    roads = fetch_roads(client, bounds)
    rails = fetch_rails(client, bounds)
    pois = fetch_pois(client, bounds)
    logger.info("%s: %d road ways, %d rail ways, %d POIs", name, len(roads), len(rails), len(pois))

    if not roads:
        raise ExtractionError(f"{name}: 0 road ways returned; likely an Overpass failure")
    if not pois:
        raise ExtractionError(f"{name}: 0 POIs returned; likely an Overpass failure")

    return {
        "schema_version": SCHEMA_VERSION,
        "attribution": ATTRIBUTION,
        "name": name,
        "bounds": bounds,
        "counts": {"roads": len(roads), "rails": len(rails), "pois": len(pois)},
        "roads": roads,
        "rails": rails,
        "pois": pois,
    }
