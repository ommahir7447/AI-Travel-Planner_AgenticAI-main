import math
import time
from typing import Any, Dict, List, Optional

import requests

from .base_provider import BaseTravelProvider

# What a traveller in trouble usually needs, mapped to OpenStreetMap amenity tags.
ESSENTIAL_TYPES: Dict[str, Dict[str, Any]] = {
    "hospital": {"label": "Hospital", "tags": ["hospital", "clinic"]},
    "pharmacy": {"label": "Pharmacy", "tags": ["pharmacy"]},
    "atm": {"label": "ATM", "tags": ["atm", "bank"]},
    "police": {"label": "Police", "tags": ["police"]},
    "toilets": {"label": "Public toilet", "tags": ["toilets"]},
    "fuel": {"label": "Fuel station", "tags": ["fuel"]},
}

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


class EssentialsProvider(BaseTravelProvider):
    """
    Finds the nearest hospitals, pharmacies, ATMs, police stations, toilets and fuel
    around a point using OpenStreetMap. Tries Overpass first (one query for all types),
    then falls back to Nominatim amenity search when Overpass is busy.
    """

    def __init__(self):
        super().__init__(name="OpenStreetMap Essentials", timeout=10)
        self._cache: Dict[str, Dict[str, Any]] = {}

    def health_check(self) -> bool:
        return True

    def find_nearby(self, lat: float, lon: float, types: Optional[List[str]] = None,
                    radius_m: int = 3000, per_type: int = 3) -> Dict[str, Any]:
        types = [t for t in (types or list(ESSENTIAL_TYPES)) if t in ESSENTIAL_TYPES]
        key = f"{round(lat, 3)}_{round(lon, 3)}_{radius_m}_{','.join(types)}"
        cached = self._cache.get(key)
        if cached and time.time() - cached["_fetched"] < 3600:
            return cached

        elements, source = self._overpass(lat, lon, types, radius_m)
        if elements is None:
            elements, source = self._nominatim(lat, lon, types, radius_m), "OpenStreetMap (Nominatim)"

        grouped: Dict[str, List[Dict[str, Any]]] = {t: [] for t in types}
        seen = set()
        for el in elements:
            amenity = el.get("amenity")
            etype = next((t for t in types if amenity in ESSENTIAL_TYPES[t]["tags"]), None)
            if not etype or el.get("lat") is None:
                continue
            ident = (etype, round(el["lat"], 4), round(el["lon"], 4))
            if ident in seen:
                continue
            seen.add(ident)
            dist = haversine_km(lat, lon, el["lat"], el["lon"])
            name = el.get("name") or ESSENTIAL_TYPES[etype]["label"]
            grouped[etype].append({
                "name": name,
                "distance_km": round(dist, 2),
                "walk_minutes": max(1, round(dist / 4.5 * 60)),
                "phone": el.get("phone"),
                "open_24x7": el.get("opening_hours") == "24/7",
                "lat": el["lat"], "lon": el["lon"],
                "map_url": f"https://www.google.com/maps/dir/?api=1&destination={el['lat']},{el['lon']}",
            })

        results = []
        for t in types:
            items = sorted(grouped[t], key=lambda x: x["distance_km"])[:per_type]
            results.append({"type": t, "label": ESSENTIAL_TYPES[t]["label"], "places": items})

        out = {"status": "success", "source": source, "radius_km": radius_m / 1000,
               "center": {"lat": lat, "lon": lon}, "results": results, "_fetched": time.time()}
        if any(r["places"] for r in results):
            self._cache[key] = out
        return out

    def _overpass(self, lat, lon, types, radius_m):
        tags = sorted({tag for t in types for tag in ESSENTIAL_TYPES[t]["tags"]})
        query = (f'[out:json][timeout:6];nwr["amenity"~"^({"|".join(tags)})$"]'
                 f'(around:{radius_m},{lat},{lon});out center 120;')
        for url in OVERPASS_URLS:
            try:
                # Short timeout: public Overpass servers are often busy, and Nominatim is a fine fallback.
                res = requests.post(url, data={"data": query}, headers=self.headers, timeout=6)
                if res.status_code != 200 or not res.text.lstrip().startswith("{"):
                    continue
                elements = []
                for e in res.json().get("elements", []):
                    tags_ = e.get("tags", {})
                    elat = e.get("lat", (e.get("center") or {}).get("lat"))
                    elon = e.get("lon", (e.get("center") or {}).get("lon"))
                    elements.append({"amenity": tags_.get("amenity"), "name": tags_.get("name:en") or tags_.get("name"),
                                     "phone": tags_.get("phone") or tags_.get("contact:phone"),
                                     "opening_hours": tags_.get("opening_hours"), "lat": elat, "lon": elon})
                return elements, "OpenStreetMap (Overpass)"
            except Exception as e:
                print(f"[EssentialsProvider] Overpass {url} failed: {e}")
        return None, None

    def _nominatim(self, lat, lon, types, radius_m):
        # Bounding box roughly radius_m around the point.
        dlat = radius_m / 111_000
        dlon = radius_m / (111_000 * max(0.2, math.cos(math.radians(lat))))
        viewbox = f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}"
        elements = []
        for t in types:
            amenity = ESSENTIAL_TYPES[t]["tags"][0]
            try:
                res = requests.get("https://nominatim.openstreetmap.org/search", params={
                    "amenity": amenity, "format": "jsonv2", "limit": 10,
                    "viewbox": viewbox, "bounded": 1, "extratags": 1,
                }, headers=self.headers, timeout=self.timeout)
                time.sleep(1.0)  # Nominatim usage policy: max 1 request per second
                if res.status_code == 200:
                    for r in res.json():
                        extra = r.get("extratags") or {}
                        # Unnamed places: say what it is and which street it is on, not the street as a "name".
                        street = r.get("display_name", "").split(",")[0].strip()
                        label = ESSENTIAL_TYPES[t]["label"]
                        name = r.get("name") or (f"{label} on {street}" if street else label)
                        elements.append({"amenity": amenity, "name": name,
                                         "phone": extra.get("phone"), "opening_hours": extra.get("opening_hours"),
                                         "lat": float(r["lat"]), "lon": float(r["lon"])})
            except Exception as e:
                print(f"[EssentialsProvider] Nominatim {amenity} failed: {e}")
        return elements
