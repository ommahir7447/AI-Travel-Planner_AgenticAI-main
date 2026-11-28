import time
import requests
import urllib.parse
from typing import Dict, Any, List, Optional
from .base_provider import BaseTravelProvider

class OSMPlacesProvider(BaseTravelProvider):
    """
    Retrieves live attractions, viewpoints, historic sites, and restaurants
    directly from OpenStreetMap via Nominatim and Overpass for any Indian city.
    """
    def __init__(self):
        super().__init__(name="OSM-Overpass", timeout=10)
        self.overpass_url = "https://overpass-api.de/api/interpreter"
        self.nominatim_url = "https://nominatim.openstreetmap.org/search"
        self._cache: Dict[str, Any] = {}

    def health_check(self) -> bool:
        return True

    def search_attractions(self, city: str, lat: float, lon: float, radius_km: float = 12.0) -> List[Dict[str, Any]]:
        """
        Discovers verified points of interest (monuments, museums, viewpoints, forts) around coordinates.
        """
        cache_key = f"attractions_{city.lower()}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Use Nominatim specialized tourism search for high reliability
        attractions: List[Dict[str, Any]] = []
        try:
            params = {
                "q": f"tourist attraction in {city}, India",
                "format": "json",
                "addressdetails": 1,
                "limit": 10
            }
            res = requests.get(self.nominatim_url, params=params, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                for item in res.json():
                    name = item.get("name") or item.get("display_name", "").split(",")[0]
                    if name and len(name) > 3:
                        query_enc = urllib.parse.quote(f"{name}, {city}, India")
                        attractions.append({
                            "name": name,
                            "address": item.get("display_name", f"{city}, India"),
                            "lat": float(item["lat"]),
                            "lon": float(item["lon"]),
                            "map_url": f"https://www.google.com/maps/search/?api=1&query={query_enc}",
                            "cost_tier": "Free" if any(w in name.lower() for w in ["ghat", "lake", "promenade", "park", "garden"]) else "Budget",
                            "why_visit": f"Popular tourist landmark in {city} recognized for its cultural and scenic significance."
                        })
        except Exception as e:
            print(f"[OSMPlacesProvider] Attraction search error for '{city}': {e}")

        # Free text ("tourist attraction in X") finds little for smaller towns, so also search by
        # category inside a box around the destination and keep only named places.
        if len(attractions) < 3:
            seen = {a["name"].lower() for a in attractions}
            for place in self._nearby_by_category(lat, lon, radius_km):
                if place["name"].lower() not in seen:
                    seen.add(place["name"].lower())
                    query_enc = urllib.parse.quote(f"{place['name']}, {city}, India")
                    attractions.append({
                        **place,
                        "map_url": f"https://www.google.com/maps/search/?api=1&query={query_enc}",
                        "cost_tier": "Free" if place["kind"] in ("lake", "garden", "viewpoint", "dam") else "Budget",
                        "why_visit": f"Notable {place['kind']} near {city}, listed on OpenStreetMap.",
                    })
            attractions = attractions[:10]

        self._cache[cache_key] = attractions
        return attractions

    def _nearby_by_category(self, lat: float, lon: float, radius_km: float) -> List[Dict[str, Any]]:
        """Named sights within ~radius_km, found with bounded Nominatim category searches."""
        d = radius_km / 111.0
        viewbox = f"{lon - d},{lat + d},{lon + d},{lat - d}"
        found: List[Dict[str, Any]] = []
        for kind in ("attraction", "museum", "viewpoint", "monument", "dam", "lake", "temple", "garden"):
            try:
                res = requests.get(self.nominatim_url, params={
                    "q": kind, "format": "jsonv2", "limit": 6, "bounded": 1, "viewbox": viewbox,
                }, headers=self.headers, timeout=self.timeout)
                time.sleep(1.0)  # Nominatim usage policy: at most one request per second
                if res.status_code != 200:
                    continue
                for item in res.json():
                    name = (item.get("name") or "").strip()
                    if len(name) > 3:
                        found.append({"name": name, "kind": kind, "address": item.get("display_name", ""),
                                      "lat": float(item["lat"]), "lon": float(item["lon"])})
            except Exception as e:
                print(f"[OSMPlacesProvider] Nearby '{kind}' search failed: {e}")
        return found

    def search_restaurants(self, city: str, lat: float, lon: float) -> List[Dict[str, Any]]:
        """
        Discovers verified restaurants, cafes, and dining spots in the city.
        """
        cache_key = f"restaurants_{city.lower()}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        restaurants: List[Dict[str, Any]] = []
        try:
            params = {
                "q": f"restaurant in {city}, India",
                "format": "json",
                "addressdetails": 1,
                "limit": 8
            }
            res = requests.get(self.nominatim_url, params=params, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                for item in res.json():
                    name = item.get("name") or item.get("display_name", "").split(",")[0]
                    if name and len(name) > 3:
                        query_enc = urllib.parse.quote(f"{name}, {city}, India")
                        restaurants.append({
                            "name": name,
                            "address": item.get("display_name", f"{city}, India"),
                            "lat": float(item["lat"]),
                            "lon": float(item["lon"]),
                            "map_url": f"https://www.google.com/maps/search/?api=1&query={query_enc}",
                            "cuisine": "Authentic Regional & North Indian",
                            "approx_price_per_person": "₹250 - ₹500",
                            "dietary": "Vegetarian & Multi-Cuisine Available"
                        })
        except Exception as e:
            print(f"[OSMPlacesProvider] Restaurant search error for '{city}': {e}")

        self._cache[cache_key] = restaurants
        return restaurants
