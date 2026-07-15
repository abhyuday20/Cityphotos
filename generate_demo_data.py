#!/usr/bin/env python3
"""
Generates SYNTHETIC sample data with the same shape classify.py produces,
so the viewer has something to show before you've run the real pipeline
against your own Flickr API key. Not real photos or real photographers —
clearly labeled as demo data in the manifest.

Tourist-pressure targets below are directional (Venice/Las Vegas skew
touristy, Cape Town/Cusco skew local) just to make the demo legible —
run the real pipeline for real numbers.
"""
import json
import random
from pathlib import Path

HERE = Path(__file__).parent
random.seed(42)

DEMO_CITIES = [
    # slug, name, country, bbox, tourist_pressure, unclear_frac, n_points, landmarks
    ("venice", "Venice", "Italy", (12.28, 45.41, 12.36, 45.47), 0.82, 0.05, 420, 3),
    ("las-vegas", "Las Vegas", "USA", (-115.20, 36.08, -115.10, 36.22), 0.88, 0.04, 380, 2),
    ("reykjavik", "Reykjavik", "Iceland", (-22.05, 64.10, -21.85, 64.19), 0.68, 0.08, 260, 3),
    ("santorini", "Santorini", "Greece", (25.34, 36.33, 25.50, 36.47), 0.80, 0.05, 340, 3),
    ("dubrovnik", "Dubrovnik", "Croatia", (18.05, 42.62, 18.14, 42.68), 0.75, 0.06, 300, 2),
    ("petra", "Petra", "Jordan", (35.40, 30.28, 35.50, 30.38), 0.85, 0.05, 260, 1),
    ("kyoto", "Kyoto", "Japan", (135.65, 34.95, 135.85, 35.08), 0.55, 0.10, 400, 4),
    ("marrakech", "Marrakech", "Morocco", (-8.05, 31.58, -7.90, 31.68), 0.50, 0.09, 340, 3),
    ("cape-town", "Cape Town", "South Africa", (18.35, -34.00, 18.50, -33.85), 0.35, 0.10, 320, 2),
    ("cusco", "Cusco", "Peru", (-72.05, -13.60, -71.90, -13.47), 0.60, 0.08, 300, 2),
]


def jitter(center, spread):
    return center + random.uniform(-spread, spread)


def make_city(slug, name, country, bbox, pressure, unclear_frac, n_points, n_landmarks):
    min_lon, min_lat, max_lon, max_lat = bbox
    lon_span, lat_span = max_lon - min_lon, max_lat - min_lat
    landmarks = [
        (random.uniform(min_lon + lon_span * 0.3, max_lon - lon_span * 0.3),
         random.uniform(min_lat + lat_span * 0.3, max_lat - lat_span * 0.3))
        for _ in range(n_landmarks)
    ]

    n_tourist = int(n_points * pressure)
    n_unclear = int(n_points * unclear_frac)
    n_local = n_points - n_tourist - n_unclear

    features = []

    def add_point(lon, lat, cls, uid):
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(lon, 6), round(lat, 6)]},
            "properties": {"class": cls, "owner": f"demo_user_{uid}", "date": None, "photo_url": None},
        })

    # Tourists cluster tightly around landmarks
    for i in range(n_tourist):
        lon0, lat0 = random.choice(landmarks)
        add_point(jitter(lon0, lon_span * 0.03), jitter(lat0, lat_span * 0.03), "tourist", f"t{i}")

    # Locals spread broadly across the whole bbox
    for i in range(n_local):
        add_point(random.uniform(min_lon, max_lon), random.uniform(min_lat, max_lat), "local", f"l{i}")

    # Unclear: sparse, scattered
    for i in range(n_unclear):
        add_point(random.uniform(min_lon, max_lon), random.uniform(min_lat, max_lat), "unclear", f"u{i}")

    random.shuffle(features)
    geojson = {"type": "FeatureCollection", "features": features}
    stats = {
        "local": n_local, "tourist": n_tourist, "unclear": n_unclear,
        "total": n_points, "tourist_pressure": round(n_tourist / n_points, 4),
    }
    return geojson, stats, [lon_span / 2 + min_lon, lat_span / 2 + min_lat]


def main():
    out_dir = HERE / "data" / "geojson"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []

    for slug, name, country, bbox, pressure, unclear_frac, n_points, n_landmarks in DEMO_CITIES:
        geojson, stats, center = make_city(slug, name, country, bbox, pressure, unclear_frac, n_points, n_landmarks)
        (out_dir / f"{slug}.geojson").write_text(json.dumps(geojson))
        manifest.append({
            "slug": slug, "name": name, "country": country, "bbox": list(bbox), "center": center, **stats,
        })
        print(f"[{slug}] local={stats['local']} tourist={stats['tourist']} "
              f"unclear={stats['unclear']} pressure={stats['tourist_pressure']:.0%}")

    manifest.sort(key=lambda c: -c["tourist_pressure"])
    (out_dir / "manifest.json").write_text(json.dumps({"cities": manifest, "demo": True}, indent=2))
    print(f"\nDemo data ready -> {out_dir}")


if __name__ == "__main__":
    main()
