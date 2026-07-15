# Tourist Pressure Atlas

A tool that classifies public geotagged photos into pictures taken by locals, by tourists or as unclear depending on the code classification rules. i plan to run this for more indian cities and explore the possibilities of tourist visitations and redirect them to non-touristy places, somewhere like a local gem rather than a tourist trap.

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

1. Free Flickr API key: https://www.flickr.com/services/apps/create/apply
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

## Classification rule

- **Local** — photographer's pictures in this city span 30+ days.
- **Tourist** — span under 30 days, *and* there's evidence of a home
  elsewhere (a place where their photos span 30+ days). Only detectable
  in `--mode enhanced`.
- **Unclear** — span under 30 days with no visibility into whether they
  live elsewhere. In simple mode this bucket also catches genuine tourists
  the pipeline can't yet verify — enhanced mode narrows it down.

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
