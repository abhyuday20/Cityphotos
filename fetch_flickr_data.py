#!/usr/bin/env python3
"""
Pull geotagged photo metadata for every city in cities.json and save the
raw results to data/raw/{slug}.json. Run classify.py afterwards to turn
this into the local/tourist/unclear GeoJSON the viewer uses.

Usage:
    export FLICKR_API_KEY=xxxxxxxx
    python fetch_flickr_data.py
    python fetch_flickr_data.py --cities venice,kyoto --max-pages 40
    python fetch_flickr_data.py --min-date 2015-01-01 --max-date 2019-12-31

Notes:
  - Flickr geotagging peaked in the early 2010s and has declined since
    (Instagram doesn't expose geodata via API). Expect denser results for
    older date ranges. Narrowing --min-date/--max-date to, say, 2010-2016
    usually gives a richer, more Fischer-comparable dataset than "all time".
  - Flickr's public search API rate-limits around 3600 req/hour per key —
    the default --sleep is conservative; raise --max-pages carefully.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from flickr_client import search_bbox_paginated, FlickrError

HERE = Path(__file__).parent


def load_cities(path, only_slugs=None):
    cities = json.loads(Path(path).read_text())["cities"]
    if only_slugs:
        wanted = set(only_slugs)
        cities = [c for c in cities if c["slug"] in wanted]
    return cities


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities-file", default=str(HERE / "cities.json"))
    ap.add_argument("--out-dir", default=str(HERE / "data" / "raw"))
    ap.add_argument("--cities", help="comma-separated slugs to limit to, e.g. venice,kyoto")
    ap.add_argument("--api-key", default=os.environ.get("FLICKR_API_KEY"))
    ap.add_argument("--per-page", type=int, default=250)
    ap.add_argument("--max-pages", type=int, default=20, help="20 pages * 250 = up to 5000 photos/city")
    ap.add_argument("--min-date", help="YYYY-MM-DD, filters by date taken")
    ap.add_argument("--max-date", help="YYYY-MM-DD, filters by date taken")
    ap.add_argument("--sleep", type=float, default=0.4)
    args = ap.parse_args()

    if not args.api_key:
        sys.exit("No API key. Set FLICKR_API_KEY or pass --api-key. "
                  "Get one free at https://www.flickr.com/services/apps/create/apply")

    only = args.cities.split(",") if args.cities else None
    cities = load_cities(args.cities_file, only)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for city in cities:
        print(f"[{city['slug']}] fetching...", flush=True)
        try:
            photos = list(search_bbox_paginated(
                args.api_key, city["bbox"],
                per_page=args.per_page, max_pages=args.max_pages,
                min_taken_date=args.min_date, max_taken_date=args.max_date,
                sleep=args.sleep,
            ))
        except FlickrError as e:
            print(f"[{city['slug']}] ERROR: {e}", file=sys.stderr)
            continue

        out_path = out_dir / f"{city['slug']}.json"
        out_path.write_text(json.dumps(photos))
        print(f"[{city['slug']}] {len(photos)} photos -> {out_path}")


if __name__ == "__main__":
    main()
