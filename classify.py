#!/usr/bin/env python3
"""
Turn raw data/raw/{slug}.json into classified GeoJSON, following the rule
Eric Fischer used for the original "Locals and Tourists" maps:

  LOCAL   - photographer's pictures in this city span >= 30 days
            (they were around for a while)
  TOURIST - span < 30 days here, AND there's evidence they have a home
            elsewhere (a place where their photos span >= 30 days)
  UNCLEAR - span < 30 days here and no evidence of a home elsewhere
            (could be a tourist who barely posts, could be a local who
            barely posts — genuinely can't tell from public data alone)

Two modes:

  simple (default) — classifies using ONLY the photos already fetched for
    this city. Can't truly distinguish tourist from unclear (no visibility
    into the person's photos elsewhere), so it falls back to a heuristic:
    >=2 photos in a short window looks like an active visit -> tourist;
    a single lone photo -> unclear. Free, instant, no extra API calls.

  enhanced (--mode enhanced) — for every photographer not already
    classified local, makes one extra Flickr API call to pull their public
    geotagged photos everywhere, and checks whether they have a >=30-day
    span outside this city's bbox. This is what actually reproduces
    Fischer's method, at the cost of one API call per unique photographer.

Usage:
    python classify.py                              # simple mode, all cities
    python classify.py --mode enhanced --api-key XX  # faithful reproduction
    python classify.py --cities venice,kyoto
"""
import argparse
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from flickr_client import search_user_geotagged, FlickrError

HERE = Path(__file__).parent
LOCAL_SPAN_DAYS = 30


def parse_date(s):
    return datetime.strptime(s[:10], "%Y-%m-%d")


def span_days(dates):
    if len(dates) < 2:
        return 0
    return (max(dates) - min(dates)).days


def classify_simple(photos_by_owner):
    results = {}
    for owner, photos in photos_by_owner.items():
        dates = [parse_date(p["datetaken"]) for p in photos if p.get("datetaken")]
        if not dates:
            continue
        if span_days(dates) >= LOCAL_SPAN_DAYS:
            results[owner] = "local"
        elif len(photos) >= 2:
            results[owner] = "tourist"
        else:
            results[owner] = "unclear"
    return results


def classify_enhanced(photos_by_owner, bbox, api_key, sleep=0.4):
    min_lon, min_lat, max_lon, max_lat = bbox

    def in_bbox(lat, lon):
        return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat

    results = {}
    session_start = time.time()
    for i, (owner, photos) in enumerate(photos_by_owner.items()):
        dates = [parse_date(p["datetaken"]) for p in photos if p.get("datetaken")]
        if not dates:
            continue
        if span_days(dates) >= LOCAL_SPAN_DAYS:
            results[owner] = "local"
            continue

        # Not clearly local here — check if they have a home elsewhere.
        try:
            elsewhere = [
                p for p in search_user_geotagged(api_key, owner, sleep=sleep)
                if p.get("datetaken") and not in_bbox(float(p.get("latitude", 0)),
                                                        float(p.get("longitude", 0)))
            ]
        except FlickrError:
            results[owner] = "unclear"
            continue

        elsewhere_dates = [parse_date(p["datetaken"]) for p in elsewhere]
        results[owner] = "tourist" if span_days(elsewhere_dates) >= LOCAL_SPAN_DAYS else "unclear"

        if (i + 1) % 25 == 0:
            print(f"    ...{i+1}/{len(photos_by_owner)} photographers checked "
                  f"({time.time()-session_start:.0f}s elapsed)")
    return results


def build_geojson(city, photos_by_owner, classification):
    features = []
    counts = defaultdict(int)
    for owner, photos in photos_by_owner.items():
        label = classification.get(owner)
        if not label:
            continue
        counts[label] += len(photos)
        for p in photos:
            try:
                lat, lon = float(p["latitude"]), float(p["longitude"])
            except (KeyError, ValueError):
                continue
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "class": label,
                    "owner": owner,
                    "date": p.get("datetaken"),
                    "photo_url": f"https://www.flickr.com/photos/{owner}/{p['id']}",
                },
            })
    total = sum(counts.values()) or 1
    stats = {
        "local": counts["local"],
        "tourist": counts["tourist"],
        "unclear": counts["unclear"],
        "total": total,
        "tourist_pressure": round(counts["tourist"] / total, 4),
    }
    geojson = {"type": "FeatureCollection", "features": features}
    return geojson, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities-file", default=str(HERE / "cities.json"))
    ap.add_argument("--raw-dir", default=str(HERE / "data" / "raw"))
    ap.add_argument("--out-dir", default=str(HERE / "data" / "geojson"))
    ap.add_argument("--cities", help="comma-separated slugs")
    ap.add_argument("--mode", choices=["simple", "enhanced"], default="simple")
    ap.add_argument("--api-key", default=os.environ.get("FLICKR_API_KEY"))
    ap.add_argument("--sleep", type=float, default=0.4)
    args = ap.parse_args()

    if args.mode == "enhanced" and not args.api_key:
        sys.exit("--mode enhanced needs an API key (extra per-user lookups). "
                  "Set FLICKR_API_KEY or pass --api-key.")

    cities = json.loads(Path(args.cities_file).read_text())["cities"]
    if args.cities:
        wanted = set(args.cities.split(","))
        cities = [c for c in cities if c["slug"] in wanted]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []

    for city in cities:
        raw_path = Path(args.raw_dir) / f"{city['slug']}.json"
        if not raw_path.exists():
            print(f"[{city['slug']}] no raw data, skipping (run fetch_flickr_data.py first)")
            continue

        photos = json.loads(raw_path.read_text())
        photos_by_owner = defaultdict(list)
        for p in photos:
            photos_by_owner[p["owner"]].append(p)

        print(f"[{city['slug']}] classifying {len(photos_by_owner)} photographers ({args.mode} mode)...")
        if args.mode == "simple":
            classification = classify_simple(photos_by_owner)
        else:
            classification = classify_enhanced(photos_by_owner, city["bbox"], args.api_key, args.sleep)

        geojson, stats = build_geojson(city, photos_by_owner, classification)
        out_path = out_dir / f"{city['slug']}.geojson"
        out_path.write_text(json.dumps(geojson))

        manifest.append({**{k: city[k] for k in ("slug", "name", "country", "bbox")}, **stats})
        print(f"[{city['slug']}] local={stats['local']} tourist={stats['tourist']} "
              f"unclear={stats['unclear']} pressure={stats['tourist_pressure']:.0%}")

    manifest.sort(key=lambda c: -c["tourist_pressure"])
    (out_dir / "manifest.json").write_text(json.dumps({"cities": manifest}, indent=2))
    print(f"\nWrote manifest for {len(manifest)} cities -> {out_dir / 'manifest.json'}")


if __name__ == "__main__":
    main()
