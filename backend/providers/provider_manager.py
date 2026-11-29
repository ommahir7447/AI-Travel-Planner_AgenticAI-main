import urllib.parse
from typing import Dict, Any, List, Optional
from .geocoding_provider import GeocodingProvider
from .routing_provider import RoutingProvider
from .transit_provider import TransitProvider
from .weather_provider import WeatherProvider
from .wikipedia_provider import WikipediaProvider
from .osm_places_provider import OSMPlacesProvider
from .hotel_provider import HotelProvider
from .essentials_provider import EssentialsProvider
from .india_destinations_kb import get_destination_knowledge, INDIA_RESEARCH_DATABASE
from tools.hidden_gems import gems_near

class ProviderManager:
    """
    Central research orchestrator that coordinates all real travel data providers.
    Performs multi-source retrieval (Geocoding, Routing, Weather, Wikipedia, OSM, IRCTC/Transit)
    and delivers research-grounded context to the Agentic ReAct loop.
    """
    def __init__(self):
        self.geocoding = GeocodingProvider()
        self.routing = RoutingProvider()
        self.transit = TransitProvider(routing_provider=self.routing)
        self.weather = WeatherProvider()
        self.essentials = EssentialsProvider()
        self.wikipedia = WikipediaProvider()
        self.osm_places = OSMPlacesProvider()
        self.hotels = HotelProvider()

    def research_destination_and_route(
        self,
        origin_city: str,
        dest_city: str,
        travel_style: str = "Moderate",
        travelers: int = 2,
        currency: str = "INR",
        transport_mode: str = "",
        focus_place: str = ""
    ) -> Dict[str, Any]:
        """
        Executes end-to-end research for an Indian journey.
        """
        clean_dest = dest_city.strip()
        clean_origin = origin_city.strip() if origin_city else "Local"

        # 1. Geocode destination and origin
        dest_geo = self.geocoding.geocode(clean_dest)
        origin_geo = self.geocoding.geocode(clean_origin) if clean_origin.lower() != "local" else None

        dest_lat = dest_geo["lat"] if dest_geo else 24.5854
        dest_lon = dest_geo["lon"] if dest_geo else 73.7125
        state = dest_geo.get("state", "India") if dest_geo else "India"

        # 2. Intercity Transit calculation if origin is specified and different from destination
        transit_research: Optional[Dict[str, Any]] = None
        if origin_geo and dest_geo:
            try:
                transit_research = self.transit.calculate_intercity_options(
                    origin_city=origin_geo["city"],
                    dest_city=dest_geo["city"],
                    origin_lat=origin_geo["lat"],
                    origin_lon=origin_geo["lon"],
                    dest_lat=dest_lat,
                    dest_lon=dest_lon,
                    travelers=travelers,
                    preferred_mode=transport_mode
                )
            except Exception as e:
                print(f"[ProviderManager] Transit calculation error: {e}")

        # 3. Live Weather & Climate Advisory
        weather_data = self.weather.get_weather(lat=dest_lat, lon=dest_lon, destination_name=clean_dest)

        # 4. Wikipedia Destination Overview & Official Link
        wiki_data = self.wikipedia.get_summary(clean_dest.split(",")[0].strip())

        # 5. Check Verified Indian Research Knowledge Base
        kb_data = get_destination_knowledge(clean_dest)

        # 6. Extract / Retrieve Attractions
        if kb_data and "attractions" in kb_data and len(kb_data["attractions"]) > 0:
            attractions = kb_data["attractions"]
            hotels = kb_data.get("hotels", [])
            restaurants = kb_data.get("restaurants", [])
            must_try_foods = kb_data.get("must_try_foods", [])
            local_transport_advice = kb_data.get("local_transport", "Auto rickshaws and app cabs are available.")
            best_season = kb_data.get("best_season", "October to March")
        else:
            # Dynamically fetch live points of interest from OpenStreetMap.
            # Regions (Rann of Kutch, Spiti, Coorg...) have a large bounding box and their centre
            # is often empty land, so search a radius that matches the area's size.
            radius_km = self._search_radius_km(dest_geo)
            osm_attractions = self.osm_places.search_attractions(city=clean_dest.split(",")[0], lat=dest_lat, lon=dest_lon, radius_km=radius_km)
            osm_restaurants = self.osm_places.search_restaurants(city=clean_dest.split(",")[0], lat=dest_lat, lon=dest_lon)

            # Real places from the curated hidden-gems catalogue within reach, as day trips.
            if len(osm_attractions) < 6:
                seen = {a["name"].lower() for a in osm_attractions}
                for gem in gems_near(dest_lat, dest_lon, radius_km=max(150, radius_km), limit=6, exclude_name=clean_dest):
                    if gem["name"].lower() in seen:
                        continue
                    q = urllib.parse.quote(f"{gem['name']}, {gem.get('area', '')}, {gem.get('state', '')}, India")
                    osm_attractions.append({
                        "name": gem["name"],
                        "address": f"{gem.get('area', '')}, {gem.get('state', '')}",
                        "lat": gem.get("lat"), "lon": gem.get("lon"),
                        "why_visit": gem.get("why", f"{gem.get('category', 'Scenic')} spot near {clean_dest}."),
                        "best_time": gem.get("best_time"),
                        "cost_tier": "Budget",
                        "trip_type": gem.get("trip_type"),
                        "distance_km": gem.get("distance_km"),
                        "drive_hours": gem.get("drive_hours"),
                        "map_url": f"https://www.google.com/maps/search/?api=1&query={q}",
                    })

            attractions = osm_attractions if osm_attractions else [
                {
                    "name": f"{clean_dest.split(',')[0]} Historic Heritage Walk & Old Town",
                    "address": f"Central District, {clean_dest}",
                    "why_visit": f"Historic architecture, vibrant markets, and local street culture in {clean_dest}.",
                    "visit_duration": "2.5 hours",
                    "entrance_fee": "Free",
                    "opening_hours": "Open 24 hours",
                    "best_time": "Morning hours",
                    "cost_tier": "Free",
                    "map_url": f"https://www.google.com/maps/search/?api=1&query={clean_dest}"
                }
            ]
            hotels = self.hotels.get_hotels(city=clean_dest.split(",")[0], travel_style=travel_style, travelers=travelers, currency=currency)
            restaurants = osm_restaurants if osm_restaurants else [
                {
                    "name": f"Traditional Flavor Restaurant ({clean_dest.split(',')[0]})",
                    "address": f"Market Road, {clean_dest}",
                    "cuisine": "Authentic Regional Specialties",
                    "dietary": "Vegetarian & Regional Choices",
                    "approx_price_per_person": "₹300 - ₹500",
                    "signature_dishes": "Regional Thali & Fresh Breads",
                    "map_url": f"https://www.google.com/maps/search/?api=1&query=restaurants+in+{clean_dest}"
                }
            ]
            must_try_foods = [
                {"dish": f"Authentic Regional Thali of {state}", "description": "Traditional assortment of locally spiced lentils, breads, vegetables, and sweets.", "recommended_spot": "Local Heritage Market"}
            ]
            local_transport_advice = f"Autorickshaws, local city buses, and app-based cabs operate across {clean_dest}."
            best_season = "October to March"

        # If the traveller named a landmark ("Statue of Unity, Kevadiya"), make sure the trip is
        # built around it: put it first in the attraction list.
        landmark = self._focus_landmark(focus_place, clean_dest)
        if landmark and not any(landmark["name"].lower() in a.get("name", "").lower() for a in attractions):
            attractions = [landmark] + list(attractions)

        return {
            "destination": clean_dest,
            "origin": clean_origin,
            "state": state,
            "coordinates": {"lat": dest_lat, "lon": dest_lon},
            "weather": weather_data,
            "wikipedia": wiki_data,
            "transit_options": transit_research,
            "attractions": attractions,
            "hotels": hotels,
            "restaurants": restaurants,
            "must_try_foods": must_try_foods,
            "local_transport_advice": local_transport_advice,
            "best_season": best_season
        }

    @staticmethod
    def _search_radius_km(geo: Optional[Dict[str, Any]]) -> float:
        """12 km for a town; up to 60 km for a large region, from its bounding box."""
        try:
            s, n, w, e = (float(v) for v in geo["boundingbox"])
            span_km = max(n - s, e - w) * 111.0
            return max(12.0, min(60.0, span_km / 2))
        except Exception:
            return 12.0

    def _focus_landmark(self, focus_place: str, dest_city: str) -> Optional[Dict[str, Any]]:
        """The landmark the traveller typed, when it differs from the resolved town."""
        first = (focus_place or "").split(",")[0].strip()
        if not first or first.lower() in dest_city.lower() or dest_city.lower() in first.lower():
            return None
        geo = self.geocoding.geocode(focus_place)  # already cached by the orchestrator's lookup
        if not geo:
            return None
        name = (geo.get("display_name") or first).split(",")[0].strip() or first.title()
        query = urllib.parse.quote(f"{name}, {dest_city}, India")
        return {
            "name": name,
            "address": geo.get("display_name", f"{dest_city}, India"),
            "lat": geo["lat"], "lon": geo["lon"],
            "why_visit": f"The landmark you chose for this trip: {name}.",
            "visit_duration": "3 hours",
            "cost_tier": "Budget",
            "map_url": f"https://www.google.com/maps/search/?api=1&query={query}",
        }
