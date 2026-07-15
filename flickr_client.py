"""
Minimal Flickr REST API client.

Get a free API key at https://www.flickr.com/services/apps/create/apply
(the "non-commercial" key is instant, no approval wait). Public photo
search only needs the key — no OAuth.

Docs for the two methods used here:
  https://www.flickr.com/services/api/flickr.photos.search.html
"""
import time
import requests

API_ROOT = "https://api.flickr.com/services/rest/"


class FlickrError(Exception):
    pass


def _call(api_key, method, params, session=None, retries=3, backoff=2.0):
    session = session or requests.Session()
    payload = {
        "method": method,
        "api_key": api_key,
        "format": "json",
        "nojsoncallback": 1,
        **params,
    }
    for attempt in range(retries):
        resp = session.get(API_ROOT, params=payload, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("stat") == "ok":
                return data
            # Flickr's own error envelope (bad key, rate limit, etc.)
            if attempt == retries - 1:
                raise FlickrError(f"{method} failed: {data.get('message')}")
        time.sleep(backoff * (attempt + 1))
    raise FlickrError(f"{method} failed after {retries} retries (HTTP {resp.status_code})")


def search_bbox_paginated(api_key, bbox, per_page=250, max_pages=20,
                           min_taken_date=None, max_taken_date=None,
                           sleep=0.4, session=None):
    """Yield photo dicts (id, owner, datetaken, latitude, longitude) for a
    bounding box, newest pagination handled for you. bbox = (min_lon, min_lat,
    max_lon, max_lat)."""
    session = session or requests.Session()
    for page in range(1, max_pages + 1):
        params = {
            "bbox": ",".join(str(x) for x in bbox),
            "has_geo": 1,
            "extras": "date_taken,geo,owner_name",
            "per_page": per_page,
            "page": page,
            "sort": "date-taken-asc",
        }
        if min_taken_date:
            params["min_taken_date"] = min_taken_date
        if max_taken_date:
            params["max_taken_date"] = max_taken_date

        data = _call(api_key, "flickr.photos.search", params, session=session)
        photos = data.get("photos", {})
        batch = photos.get("photo", [])
        if not batch:
            return
        for p in batch:
            yield p
        if page >= int(photos.get("pages", 1)):
            return
        time.sleep(sleep)


def search_user_geotagged(api_key, user_id, per_page=500, max_pages=4,
                           sleep=0.4, session=None):
    """Yield a user's own public geotagged photos (used by classify.py's
    --enhanced mode to work out whether someone has a 'home' elsewhere)."""
    session = session or requests.Session()
    for page in range(1, max_pages + 1):
        params = {
            "user_id": user_id,
            "has_geo": 1,
            "extras": "date_taken,geo",
            "per_page": per_page,
            "page": page,
            "sort": "date-taken-asc",
        }
        data = _call(api_key, "flickr.photos.search", params, session=session)
        photos = data.get("photos", {})
        batch = photos.get("photo", [])
        if not batch:
            return
        for p in batch:
            yield p
        if page >= int(photos.get("pages", 1)):
            return
        time.sleep(sleep)
