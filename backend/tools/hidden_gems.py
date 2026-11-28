"""
Curated underrated places across every Indian state and union territory.
Data: data/hidden_gems.json (built by scripts/geocode_hidden_gems.py, coordinates from OpenStreetMap).
"""
import json
import math
import os
import urllib.parse
from typing import Any, Dict, List, Optional

_DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hidden_gems.json")
_GEMS: Optional[List[Dict[str, Any]]] = None


def _load() -> List[Dict[str, Any]]:
    global _GEMS
    if _GEMS is None:
        try:
            with open(_DATA_PATH, encoding="utf-8") as f:
                _GEMS = json.load(f)
        except Exception as e:
            print(f"[HiddenGems] Could not load {_DATA_PATH}: {e}")
            return []  # don't cache the failure; retry on the next call
    return _GEMS


def _distance_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin(math.radians(lat2 - lat1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def _public(g: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: g[k] for k in ("id", "name", "state", "area", "category", "why", "best_time", "lat", "lon") if k in g}
    out["plan_value"] = f"{g['name']}, {g['state']}"
    out["approx_location"] = bool(g.get("approx"))
    if g.get("lat") is not None and not g.get("approx"):
        out["map_url"] = f"https://www.google.com/maps/search/?api=1&query={g['lat']},{g['lon']}"
    else:
        # Position is only the district centre, so let the map search by name instead.
        q = urllib.parse.quote(f"{g['name']}, {g['area']}, {g['state']}, India")
        out["map_url"] = f"https://www.google.com/maps/search/?api=1&query={q}"
    return out


def list_gems(state: str = "", category: str = "", query: str = "") -> Dict[str, Any]:
    gems = _load()
    state_l, cat_l, q = state.strip().lower(), category.strip().lower(), query.strip().lower()
    items = [g for g in gems
             if (not state_l or g["state"].lower() == state_l)
             and (not cat_l or g["category"].lower() == cat_l)
             and (not q or q in f"{g['name']} {g['area']} {g['state']} {g['why']} {g['category']}".lower())]
    return {
        "total": len(gems),
        "count": len(items),
        "states": sorted({g["state"] for g in gems}),
        "categories": sorted({g["category"] for g in gems}),
        "gems": [_public(g) for g in items],
    }


def gems_near(lat: float, lon: float, radius_km: float = 150, limit: int = 6,
              exclude_name: str = "") -> List[Dict[str, Any]]:
    """Hidden gems within radius_km of a point, nearest first, with road-ish distance and drive time."""
    exclude = exclude_name.strip().lower()
    found = []
    for g in _load():
        if g.get("lat") is None or (exclude and g["name"].lower() in exclude):
            continue
        d = _distance_km(lat, lon, g["lat"], g["lon"])
        if d <= radius_km and d >= 1:
            road_km = round(d * 1.3)  # straight-line to typical Indian road distance
            if g.get("approx"):
                road_km = max(10, round(road_km / 10) * 10)  # district-centre position: round, don't imply precision
            item = _public(g)
            item["distance_km"] = road_km
            item["drive_hours"] = round(road_km / 40, 1)  # ~40 km/h average on Indian roads
            item["trip_type"] = "Half-day trip" if road_km <= 40 else ("Day trip" if road_km <= 110 else "Overnight detour")
            found.append(item)
    found.sort(key=lambda x: x["distance_km"])
    return found[:limit]
