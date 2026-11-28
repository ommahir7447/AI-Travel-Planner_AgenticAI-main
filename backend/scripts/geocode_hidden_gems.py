"""
Builds data/hidden_gems.json from data/hidden_gems_source.json by adding coordinates
from OpenStreetMap Nominatim, and checks that each result lies in the expected state.

Run from the backend folder:  venv/Scripts/python.exe scripts/geocode_hidden_gems.py
Respects Nominatim's usage policy (1 request per second). Re-running keeps coordinates
already found, so only new or failed places are looked up again.
"""
import json
import os
import re
import sys
import time

import requests

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(BACKEND, "data", "hidden_gems_source.json")
OUTPUT = os.path.join(BACKEND, "data", "hidden_gems.json")
URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "WanderAgent-IndiaTravelPlanner/2.0 (hidden gems dataset build)"}


def norm(s: str) -> str:
    s = (s or "").lower().replace("&", "and")
    s = re.sub(r"\bislands?\b", "", s)
    return re.sub(r"[^a-z]", "", s)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def lookup(query: str):
    r = requests.get(URL, params={"q": query, "format": "jsonv2", "addressdetails": 1,
                                  "countrycodes": "in", "limit": 3},
                     headers=HEADERS, timeout=20)
    time.sleep(1.1)
    r.raise_for_status()
    return r.json()


def main():
    gems = json.load(open(SOURCE, encoding="utf-8"))
    previous = {}
    if os.path.exists(OUTPUT):
        for g in json.load(open(OUTPUT, encoding="utf-8")):
            if g.get("lat") is not None and not g.get("approx"):
                previous[g["id"]] = g

    out, problems = [], []
    for i, g in enumerate(gems, 1):
        gid = slugify(f"{g['state']}-{g['name']}")
        if gid in previous:
            out.append({**g, "id": gid, "lat": previous[gid]["lat"], "lon": previous[gid]["lon"]})
            continue
        found, approx = None, False
        # OSM often names the town or river rather than "X Valley"/"X Falls", so retry with the core name.
        core = re.sub(r"\s+(National Park|Wildlife Sanctuary|Bird Sanctuary|Tiger Reserve|Crater Lake|Lake|Falls|"
                      r"Waterfall|Caves?|Valley|Temples?|Plateau|Island|Hills|Peak|Fort|Beach|Stupa)$", "", g["name"])
        queries = [f"{g['name']}, {g['area']}, {g['state']}, India", f"{g['name']}, {g['state']}, India"]
        if core != g["name"]:
            queries.append(f"{core}, {g['area']}, {g['state']}, India")
        for q in queries:
            try:
                results = lookup(q)
            except Exception as e:
                print(f"  ! {q}: {e}")
                results = []
            # Prefer a result inside the expected state.
            match = next((r for r in results if norm(g["state"]) in norm(r.get("address", {}).get("state", ""))
                          or norm(r.get("address", {}).get("state", "")) in norm(g["state"]) and r.get("address", {}).get("state")), None)
            if match:
                found = match
                break
        if not found:
            # Last resort: the district's centre, flagged so the app treats the position as approximate.
            try:
                results = lookup(f"{g['area']} district, {g['state']}, India") or lookup(f"{g['area']}, {g['state']}, India")
            except Exception:
                results = []
            found = next((r for r in results if norm(g["state"]) in norm(r.get("address", {}).get("state", ""))), None)
            approx = bool(found)
        if found:
            out.append({**g, "id": gid, "lat": round(float(found["lat"]), 5), "lon": round(float(found["lon"]), 5),
                        **({"approx": True} if approx else {})})
            print(f"[{i}/{len(gems)}] {'APPX' if approx else 'ok  '} {g['name']} ({g['state']})")
        else:
            out.append({**g, "id": gid, "lat": None, "lon": None})
            problems.append(f"{g['name']} ({g['state']})")
            print(f"[{i}/{len(gems)}] MISS {g['name']} ({g['state']})")

    json.dump(out, open(OUTPUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nWrote {len(out)} gems, {len(out) - len(problems)} with verified coordinates.")
    if problems:
        print("Not found in the expected state:\n  " + "\n  ".join(problems))
    return 0


if __name__ == "__main__":
    sys.exit(main())
