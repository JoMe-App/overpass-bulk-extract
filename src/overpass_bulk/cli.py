"""Command line: overpass-bulk-extract extract ..."""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .extract import ExtractionError, extract_area
from .overpass import DEFAULT_USER_AGENT, OverpassClient

logger = logging.getLogger("overpass_bulk")


def _slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "area"


def _parse_bounds(text: str) -> Dict[str, float]:
    try:
        north, south, east, west = (float(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("--bounds must be NORTH,SOUTH,EAST,WEST as numbers")
    return {"north": north, "south": south, "east": east, "west": west}


def _load_areas(args: argparse.Namespace) -> List[Tuple[str, Dict[str, float]]]:
    if args.areas_file:
        data = json.loads(Path(args.areas_file).read_text(encoding="utf-8"))
        return [(name, bounds) for name, bounds in data.items()]
    return [(args.name, args.bounds)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="overpass-bulk-extract", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    ex = sub.add_parser("extract", help="extract roads, rail and POIs for one or more areas")
    target = ex.add_mutually_exclusive_group(required=True)
    target.add_argument("--bounds", type=_parse_bounds, metavar="N,S,E,W",
                        help="bounding box of a single area (needs --name)")
    target.add_argument("--areas-file", metavar="FILE",
                        help='JSON file: {"Amsterdam": {"north":..,"south":..,"east":..,"west":..}}')
    ex.add_argument("--name", help="area name, used for the output file name")
    ex.add_argument("--out", default="out", help="output directory (default: out)")
    ex.add_argument("--mirror", action="append", metavar="URL",
                    help="Overpass endpoint, repeatable (default: OVERPASS_MIRRORS or public mirrors)")
    ex.add_argument("--no-delay", action="store_true",
                    help="no pause between requests. Only for your own Overpass instance.")
    ex.add_argument("--user-agent", default=DEFAULT_USER_AGENT,
                    help="User-Agent header. Public servers ask you to include a contact.")
    ex.add_argument("-v", "--verbose", action="store_true")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.bounds and not args.name:
        parser.error("--name is required with --bounds")

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    overrides = {"user_agent": args.user_agent}
    if args.mirror:
        overrides["mirrors"] = args.mirror
    if args.no_delay:
        overrides["query_delay"] = 0.0
    client = OverpassClient.from_env(**overrides)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    failed: List[str] = []
    for name, bounds in _load_areas(args):
        try:
            result = extract_area(client, name, bounds)
        except (ExtractionError, ValueError) as exc:
            logger.error("SKIPPED %s: %s", name, exc)
            print(f"SKIPPED {name}: {exc}", file=sys.stderr)
            failed.append(name)
            continue
        path = out_dir / f"{_slug(name)}.json"
        path.write_text(json.dumps(result), encoding="utf-8")
        print(f"{name}: {result['counts']} -> {path}")

    if failed:
        print(f"{len(failed)} area(s) skipped, nothing written for: {', '.join(failed)}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
