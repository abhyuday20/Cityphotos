#!/usr/bin/env python3
"""
Bundles data/geojson/*.geojson + manifest.json into viewer_template.html,
producing a single self-contained dist/atlas.html — no server, no build
step needed to view it. Drop it straight onto GitHub Pages, Netlify,
Vercel, or a plain S3 bucket for the link you put on your resume.

Usage:
    python build_viewer.py
    python build_viewer.py --geojson-dir data/geojson --out dist/atlas.html
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent
PLACEHOLDER = 'const EMBEDDED_DATA = /*__DATA_PLACEHOLDER__*/{"manifest":[],"cities":{},"demo":false};'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--geojson-dir", default=str(HERE / "data" / "geojson"))
    ap.add_argument("--template", default=str(HERE / "viewer_template.html"))
    ap.add_argument("--out", default=str(HERE / "dist" / "atlas.html"))
    args = ap.parse_args()

    geojson_dir = Path(args.geojson_dir)
    manifest_path = geojson_dir / "manifest.json"
    if not manifest_path.exists():
        raise SystemExit(f"No manifest.json in {geojson_dir}. Run classify.py "
                          f"(or generate_demo_data.py) first.")

    manifest = json.loads(manifest_path.read_text())
    cities = {}
    for c in manifest["cities"]:
        gj_path = geojson_dir / f"{c['slug']}.geojson"
        if gj_path.exists():
            cities[c["slug"]] = json.loads(gj_path.read_text())

    embedded = {
        "manifest": manifest["cities"],
        "cities": cities,
        "demo": manifest.get("demo", False),
    }

    template = Path(args.template).read_text()
    if PLACEHOLDER not in template:
        raise SystemExit("Template placeholder not found — did viewer_template.html change?")

    injected = f"const EMBEDDED_DATA = {json.dumps(embedded)};"
    output = template.replace(PLACEHOLDER, injected)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(output)
    print(f"Built {out_path} ({len(output)/1024:.0f} KB, {len(cities)} cities)")


if __name__ == "__main__":
    main()
