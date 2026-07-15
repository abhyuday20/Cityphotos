# Tourist Pressure Atlas

An interactive tool that classifies public geotagged photos as **local**,
**tourist**, or **unclear** and maps them per city — generalizing the
classification method behind Eric Fischer's 2010 "Locals and Tourists"
Flickr photo set into a pipeline that runs on any city, with live stats
instead of static images. Independent reimplementation — no images or
data from the original set are used here.

**Pipeline:** `fetch_flickr_data.py` → `classify.py` → `build_viewer.py` → one
self-contained `dist/atlas.html` you can open directly or host anywhere static.

## Quick start (demo data, no API key)

```
pip install -r requirements.txt
python generate_demo_data.py   # synthetic sample data, 10 cities
python build_viewer.py
open dist/atlas.html           # (or just double-click it)
```

## Real data

1. Get a free Flickr API key: https://www.flickr.com/services/apps/create/apply
   (the "non-commercial" key is instant — no approval wait)
2. `export FLICKR_API_KEY=your_key_here`
3. `python fetch_flickr_data.py` — pulls geotagged photos for every city in
   `cities.json`. Narrow the date range for denser results (Flickr
   geotagging peaked ~2010–2015; Instagram doesn't expose geodata via API):
   ```
   python fetch_flickr_data.py --min-date 2010-01-01 --max-date 2016-12-31
   ```
4. `python classify.py` — simple mode by default (instant, city-only data).
   For a faithful reproduction of Fischer's original rule (checks whether
   each photographer has a "home" elsewhere), use enhanced mode — it costs
   one extra API call per unique photographer, so budget for rate limits:
   ```
   python classify.py --mode enhanced
   ```
5. `python build_viewer.py` — bundles everything into `dist/atlas.html`.

## Adding more cities

Add entries to `cities.json` — just a slug, name, country, and a bounding
box (`[min_lon, min_lat, max_lon, max_lat]`). Use bboxfinder.com to draw one
visually. Re-run the pipeline; nothing else needs to change, the viewer
picks up however many cities are in the manifest.

## Classification rule

- **Local** — photographer's pictures in this city span 30+ days.
- **Tourist** — span under 30 days, *and* there's evidence of a home
  elsewhere (a place where their photos span 30+ days). Only detectable
  in `--mode enhanced`.
- **Unclear** — span under 30 days with no visibility into whether they
  live elsewhere. In simple mode this bucket also catches genuine tourists
  the pipeline can't yet verify — enhanced mode narrows it down.

## Beyond Flickr

Flickr's geotagged volume has declined a lot since 2010. If you want denser
modern data, the same classification logic (group by user, look at date
spans) works on any dataset with lat/lon + timestamp + user ID — e.g. the
YFCC100M public dataset, Wikimedia Commons' geotagged categories, or
Mapillary's API. Swapping the source only touches `fetch_flickr_data.py`;
`classify.py` and the viewer don't care where the points came from.

## Deploying for your resume

`dist/atlas.html` is a single file with the data baked in — no backend,
no build step for viewers. Drag it into a GitHub Pages repo, a Netlify
drop, or a Vercel static deploy and you have a live link in under five
minutes.

## Files

| File | Purpose |
|---|---|
| `cities.json` | City list + bounding boxes — edit to add cities |
| `flickr_client.py` | Thin Flickr REST API wrapper |
| `fetch_flickr_data.py` | Step 1: pull raw geotagged photos per city |
| `classify.py` | Step 2: local/tourist/unclear classification → GeoJSON |
| `generate_demo_data.py` | Synthetic data generator (no API key needed) |
| `viewer_template.html` | Map UI template (data gets injected at build time) |
| `build_viewer.py` | Step 3: bundles data + template → `dist/atlas.html` |
