"""
Finds a freely licensed photo on Wikimedia Commons for every hidden gem, saves a
compressed thumbnail to frontend/src/assets/gems/<id>.webp and writes the credits
(author, licence, source page) to frontend/src/data/gemPhotoCredits.json.

How a photo is chosen:
  1. Search English Wikipedia for "<name> <state>"; accept an article only if its
     coordinates are near the gem (so a same-named place elsewhere is ignored),
     then use the article's lead image.
  2. Otherwise search Commons files for the place name.
Only photos hosted on Commons under CC BY / CC BY-SA / CC0 / public domain are used;
maps, flags, logos and SVG drawings are skipped.

Run from the backend folder:  venv/Scripts/python.exe scripts/fetch_gem_photos.py
Re-running skips gems that already have a photo. Use --only id1,id2 to redo some,
and --exclude-file to name gems that already have a photo elsewhere.
"""
import argparse
import html
import io
import json
import math
import os
import re
import sys
import time

import requests
from PIL import Image

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(BACKEND)
GEMS = os.path.join(BACKEND, "data", "hidden_gems.json")
OUT_DIR = os.path.join(ROOT, "frontend", "src", "assets", "gems")
CREDITS = os.path.join(ROOT, "frontend", "src", "data", "gemPhotoCredits.json")

WIKI = "https://en.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "WanderAgent-IndiaTravelPlanner/2.0 (educational travel planner; photo credits kept)"}
FREE = re.compile(r"^(cc[- ]by(-sa)?([- ]\d(\.\d)?)?.*|cc0.*|public domain|pd.*)$", re.I)
# Photos only: no maps, plans, signs, logos or drawings (PNG files on Commons are almost always maps/diagrams).
SKIP_FILE = re.compile(r"(map|locator|location|district|logo|flag|seal|emblem|icon|banner|diagram|plan\b|"
                       r"sign|board|poster|express|\.svg|\.gif|\.tif|\.png)", re.I)
BAD_FILES = set()  # files rejected by a human review (--bad-files)
session = requests.Session()
session.headers.update(HEADERS)


class ApiUnavailable(Exception):
    """Raised when Wikimedia keeps refusing requests, so a gem isn't wrongly marked as having no photo."""


def api(url, **params):
    params.update({"format": "json", "formatversion": 2, "maxlag": 5})
    for attempt in range(6):
        try:
            r = session.get(url, params=params, timeout=25)
            if r.status_code == 200:
                data = r.json()
                if "error" not in data:
                    time.sleep(0.8)
                    return data
        except Exception:
            pass
        time.sleep(min(60, 5 * 2 ** attempt))  # back off on rate limits: 5, 10, 20, 40, 60 s
    raise ApiUnavailable(url)


def km(a_lat, a_lon, b_lat, b_lon):
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    h = (math.sin(math.radians(b_lat - a_lat) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b_lon - a_lon) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h))


def core_words(name):
    stop = {"national", "park", "wildlife", "sanctuary", "tiger", "reserve", "lake", "falls", "waterfall",
            "valley", "temple", "temples", "caves", "cave", "fort", "beach", "island", "hills", "the", "of", "ki", "ka"}
    return [w for w in re.findall(r"[a-z]+", name.lower()) if w not in stop and len(w) > 2]


def commons_file_info(file_title):
    """Licence, author and a 720px thumbnail URL for a Commons file, or None if unusable."""
    if not file_title or SKIP_FILE.search(file_title):
        return None
    if not file_title.startswith("File:"):
        file_title = "File:" + file_title
    if file_title.replace("_", " ") in BAD_FILES:
        return None
    data = api(COMMONS, action="query", titles=file_title, prop="imageinfo",
               iiprop="url|extmetadata|mime|size", iiurlwidth=640)
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or not pages[0].get("imageinfo"):
        return None  # not on Commons (e.g. a non-free local Wikipedia file)
    info = pages[0]["imageinfo"][0]
    if info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
        return None
    if info.get("width", 0) < 500:
        return None
    meta = info.get("extmetadata", {})
    licence = html.unescape(re.sub(r"<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", ""))).strip()
    if not FREE.match(licence):
        return None
    author = html.unescape(re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", ""))).strip() or "Unknown author"
    author = re.sub(r"\s+", " ", author)[:120]
    return {"file": pages[0]["title"], "thumb": info.get("thumburl") or info.get("url"),
            "page": info.get("descriptionurl"), "license": licence, "author": author}


def from_wikipedia(gem):
    radius = 90 if gem.get("approx") else 40
    res = api(WIKI, action="query", list="search", srsearch=f"{gem['name']} {gem['state']}", srlimit=5)
    titles = [s["title"] for s in res.get("query", {}).get("search", [])]
    if not titles:
        return None
    data = api(WIKI, action="query", titles="|".join(titles), prop="coordinates|pageimages",
               piprop="name", redirects=1)
    pages = {p["title"]: p for p in data.get("query", {}).get("pages", [])}
    words = core_words(gem["name"])
    for t in titles:
        p = pages.get(t)
        if not p:
            # search title may have been normalised/redirected
            p = next((q for q in pages.values() if q["title"].lower() == t.lower()), None)
        if not p or not p.get("pageimage"):
            continue
        coords = p.get("coordinates") or []
        dist = km(gem["lat"], gem["lon"], coords[0]["lat"], coords[0]["lon"]) if coords and gem.get("lat") is not None else None
        if dist is not None and dist > radius:
            continue  # a same-named place somewhere else
        names_place = any(w in p["title"].lower() for w in words)
        # The article must be about this place: its title names it, or (exact position only)
        # it sits right on top of it, which covers renamed places like Neil Island / Shaheed Dweep.
        if not names_place and not (dist is not None and dist <= 3 and not gem.get("approx")):
            continue
        info = commons_file_info(p["pageimage"])
        if info:
            info["via"] = f"Wikipedia: {p['title']}"
            return info
    return None


def from_commons_search(gem):
    words = core_words(gem["name"])
    if not words:
        return None
    res = api(COMMONS, action="query", list="search", srnamespace=6, srlimit=10,
              srsearch=f"{gem['name']} {gem['state']} filetype:bitmap")
    for s in res.get("query", {}).get("search", []):
        title = s["title"].lower()
        if all(w in title for w in words[:2]):
            info = commons_file_info(s["title"])
            if info:
                info["via"] = "Commons search"
                return info
    return None


def save_thumb(url, path):
    r = session.get(url, timeout=40)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content))
    img = img.convert("RGB")
    img.thumbnail((640, 640))
    img.save(path, "WEBP", quality=62, method=6)
    return os.path.getsize(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="comma-separated gem ids to (re)do")
    ap.add_argument("--exclude-file", default="", help="JSON list of gem ids to skip")
    ap.add_argument("--bad-files", default="", help="JSON list of Commons file titles rejected on review")
    args = ap.parse_args()
    if args.bad_files:
        BAD_FILES.update(t.replace("_", " ") for t in json.load(open(args.bad_files, encoding="utf-8")))

    gems = json.load(open(GEMS, encoding="utf-8"))
    os.makedirs(OUT_DIR, exist_ok=True)
    credits = json.load(open(CREDITS, encoding="utf-8")) if os.path.exists(CREDITS) else {}
    only = {s for s in args.only.split(",") if s}
    exclude = set(json.load(open(args.exclude_file, encoding="utf-8"))) if args.exclude_file else set()

    missing = []
    for i, g in enumerate(gems, 1):
        gid = g["id"]
        path = os.path.join(OUT_DIR, f"{gid}.webp")
        if only and gid not in only:
            continue
        if gid in exclude and gid not in only:
            continue
        if not only and gid in credits and os.path.exists(path):
            continue
        try:
            info = from_wikipedia(g) or from_commons_search(g)
        except ApiUnavailable:
            missing.append(f"{g['name']} ({g['state']}) [API busy, re-run later]")
            print(f"[{i}/{len(gems)}] busy  {g['name']}")
            time.sleep(60)
            continue
        if not info:
            missing.append(f"{g['name']} ({g['state']})")
            print(f"[{i}/{len(gems)}] none  {g['name']}")
            continue
        try:
            size = save_thumb(info["thumb"], path)
        except Exception as e:
            missing.append(f"{g['name']} ({g['state']})")
            print(f"[{i}/{len(gems)}] fail  {g['name']}: {e}")
            continue
        credits[gid] = {"name": g["name"], "file": info["file"], "author": info["author"],
                        "license": info["license"], "url": info["page"], "via": info["via"]}
        print(f"[{i}/{len(gems)}] ok    {g['name']}  <- {info['file']} ({info['license']}, {size // 1024} KB, {info['via']})")
        json.dump(credits, open(CREDITS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    json.dump(credits, open(CREDITS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nPhotos: {len(credits)} credited. Missing: {len(missing)}")
    for m in missing:
        print("  " + m)


if __name__ == "__main__":
    sys.exit(main())
