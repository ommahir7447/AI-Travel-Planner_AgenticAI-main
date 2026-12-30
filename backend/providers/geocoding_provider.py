from listings import lookup, location, normalize
import requests
from typing import Dict, Any, Optional
from .base_provider import BaseTravelProvider

class GeocodingProvider(BaseTravelProvider):
    """
    Resolves Indian cities and regions to exact coordinates, administrative boundary,
    and formatted address using OpenStreetMap Nominatim API.
    """
    def __init__(self):
        super().__init__(name="OSM-Nominatim", timeout=6)
        self.base_url = "https://nominatim.openstreetmap.org/search"
        self._cache: Dict[str, Dict[str, Any]] = {}

    def health_check(self) -> bool:
        try:
            r = requests.get(f"{self.base_url}?q=Delhi,India&format=json&limit=1", headers=self.headers, timeout=self.timeout)
            return r.status_code == 200 and len(r.json()) > 0
        except Exception:
            return False

    def geocode(self, place_name: str) -> Optional[Dict[str, Any]]:
        """
        Geocodes an Indian destination or origin city.
        Returns dict with lat, lon, display_name, city, state.
        """
        query_key = normalize(place_name)
        if not query_key:
            return None
        guide = lookup(query_key)
        if guide:
            return location(guide)
        if query_key in self._cache:
            return self._cache[query_key]

        query = query_key.removesuffix(", india")
        parts = query.split(", ")
        if any(part in {"nepal", "bhutan", "india"} for part in parts):
            return None
        presets = {
            "goa (north & south)": ("Goa", "Goa", 15.2993, 74.124),
            "kerala (kochi & munnar)": ("Kochi", "Kerala", 9.9312, 76.2673),
            "delhi & agra": ("Delhi", "Delhi", 28.6139, 77.209),
            "manali": ("Manali", "Himachal Pradesh", 32.2432, 77.1892),
            "varanasi": ("Varanasi", "Uttar Pradesh", 25.3176, 82.9739),
            "agra": ("Agra", "Uttar Pradesh", 27.1767, 78.0081),
            "bengaluru": ("Bengaluru", "Karnataka", 12.9716, 77.5946),
            "ahmedabad": ("Ahmedabad", "Gujarat", 23.0225, 72.5714),
            "pune": ("Pune", "Maharashtra", 18.5204, 73.8567),
            "kolkata": ("Kolkata", "West Bengal", 22.5726, 88.3639),
        }
        for alias, (city, state, lat, lon) in presets.items():
            if query in (alias, city.lower(), normalize(f"{city}, {state}")):
                return dict(city=city, state=state, country="India", lat=lat, lon=lon,
                            display_name=f"{city}, {state}, India")

        # Never drop a failed qualifier or substitute a substring match.
        item = self._search(query)
        if not isinstance(item, dict):
            return None
        addr = item.get("address") or {}
        if addr.get("country_code") != "in":
            return None
        city = (addr.get("city") or addr.get("town") or addr.get("village")
                or item.get("name") or parts[0].title())
        result = dict(city=city, state=addr.get("state", ""), country="India",
                      display_name=item.get("display_name") or place_name,
                      lat=float(item["lat"]), lon=float(item["lon"]),
                      boundingbox=item.get("boundingbox", []), osm_id=item.get("osm_id"))
        if len(self._cache) >= 512:
            self._cache.pop(next(iter(self._cache)), None)
        self._cache[query_key] = result
        return result

    def _search(self, text: str) -> Optional[Dict[str, Any]]:
        """One Nominatim lookup restricted to India; returns the best match or None."""
        params = {"q": text, "format": "json", "addressdetails": 1, "limit": 1, "countrycodes": "in"}
        try:
            res = requests.get(self.base_url, params=params, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                data = res.json()
                return data[0] if data else None
        except Exception as e:
            print(f"[GeocodingProvider] Error geocoding '{text}': {e}")
        return None
