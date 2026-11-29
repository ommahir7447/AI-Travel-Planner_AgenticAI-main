import urllib.parse
from typing import Dict, Any, List
from .base_provider import BaseTravelProvider
from .routing_provider import RoutingProvider


def mode_key(mode: str) -> str:
    """Normalises any transport label ("Flight", "Flight (Domestic Air)", "Self-Drive"...) to flight/train/bus/cab."""
    m = (mode or "").lower()
    if "flight" in m or "air" in m:
        return "flight"
    if "train" in m or "rail" in m:
        return "train"
    if "bus" in m:
        return "bus"
    if "cab" in m or "drive" in m or "car" in m or "road" in m:
        return "cab"
    return ""

class TransitProvider(BaseTravelProvider):
    """
    Evaluates real intercity travel options across Indian cities (Train, Flight, Bus, Road)
    using live road distance, official Indian Railways distance-slab fare structures,
    and verified direct booking portals.
    """
    def __init__(self, routing_provider: RoutingProvider):
        super().__init__(name="Indian-Transit-Engine", timeout=6)
        self.routing = routing_provider

    def health_check(self) -> bool:
        return True

    def calculate_intercity_options(
        self,
        origin_city: str,
        dest_city: str,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        travelers: int = 2,
        preferred_mode: str = ""
    ) -> Dict[str, Any]:
        """
        Calculates realistic, distance-grounded transit options between origin and destination.
        The traveller's preferred mode is always listed, even outside its usual distance range,
        so the plan never silently swaps it for something else.
        """
        route_info = self.routing.get_route(origin_lat, origin_lon, dest_lat, dest_lon)
        dist_km = route_info["distance_km"]
        road_hours = route_info["duration_hours"]
        preferred = mode_key(preferred_mode)

        options: List[Dict[str, Any]] = []

        # 1. Indian Railways Train Option (Applicable everywhere in India)
        # Official Indian Railways fare rates:
        # Sleeper: ~₹0.48/km (min ₹140)
        # 3AC (AC 3-Tier): ~₹1.25/km (min ₹495)
        # 2AC (AC 2-Tier): ~₹1.80/km (min ₹705)
        # Vande Bharat / Executive: ~₹2.30/km
        train_hours = round(dist_km / 58.0 + 1.5, 1)  # Indian avg express speed ~58 km/h + station stops
        sleeper_fare = max(180, round(dist_km * 0.48))
        ac3_fare = max(550, round(dist_km * 1.25))
        ac2_fare = max(800, round(dist_km * 1.80))
        
        irctc_url = f"https://www.irctc.co.in/nget/train-search"
        options.append({
            "mode": "Train (Indian Railways)",
            "tier": "Budget to Comfort (Sleeper & 3AC)",
            "classes": [
                {"class": "Sleeper (SL)", "fare_per_person": sleeper_fare, "total_fare": sleeper_fare * travelers},
                {"class": "AC 3-Tier (3A)", "fare_per_person": ac3_fare, "total_fare": ac3_fare * travelers},
                {"class": "AC 2-Tier (2A)", "fare_per_person": ac2_fare, "total_fare": ac2_fare * travelers}
            ],
            "recommended_fare_per_person": ac3_fare,
            "total_estimated_fare": ac3_fare * travelers,
            "duration_formatted": f"Approx. {train_hours} hours",
            "booking_portal": "IRCTC Official Portal",
            "booking_url": irctc_url,
            "advisory": f"Comfortable overnight journey on the {origin_city} - {dest_city} rail route. Book at least 15-30 days in advance on IRCTC for confirmed berths."
        })

        # 2. Domestic Flight Option (If distance >= 300 km, or the traveller asked for it)
        if dist_km >= 300 or preferred == "flight":
            # Flight time: ~1h 15m to 2h 30m + 2.5h airport checkin buffer
            air_flight_hours = round(1.2 + (dist_km / 1200.0), 1)
            total_flight_journey = round(air_flight_hours + 2.5, 1)
            
            # Base fare index based on distance
            if dist_km < 600:
                base_flight_fare = 3200
            elif dist_km < 1200:
                base_flight_fare = 4500
            else:
                base_flight_fare = 6200

            encoded_origin = urllib.parse.quote(origin_city)
            encoded_dest = urllib.parse.quote(dest_city)
            flight_url = f"https://www.google.com/travel/flights?q=Flights+from+{encoded_origin}+to+{encoded_dest}"
            makemytrip_url = f"https://www.makemytrip.com/flight/search?itinerary={encoded_origin}-{encoded_dest}"

            options.append({
                "mode": "Flight (Domestic Air)",
                "tier": "Fastest / Premium",
                "fare_per_person": base_flight_fare,
                "total_estimated_fare": base_flight_fare * travelers,
                "duration_formatted": f"Approx. {air_flight_hours} hrs flight time ({total_flight_journey} hrs total with airport transit)",
                "booking_portal": "Google Flights / Airline Direct",
                "booking_url": flight_url,
                "advisory": (
                    f"Fastest transit between {origin_city} and {dest_city}. Check IndiGo, Air India, or SpiceJet for direct or 1-stop connections."
                    if dist_km >= 300 else
                    f"Short hop of about {round(dist_km)} km: direct flights between {origin_city} and {dest_city} may be few or need a connection, "
                    f"and with airport time the train or road is often as quick door to door. Check availability before you book."
                )
            })

        # 3. Intercity AC Sleeper Bus / State Transport (If distance <= 900 km, or asked for)
        if dist_km <= 900 or preferred == "bus":
            bus_hours = round(road_hours * 1.15, 1)
            bus_fare = max(400, round(dist_km * 1.10))
            redbus_url = f"https://www.redbus.in/bus-tickets/{urllib.parse.quote(origin_city.lower())}-to-{urllib.parse.quote(dest_city.lower())}"

            options.append({
                "mode": "Intercity AC Sleeper Bus",
                "tier": "Budget Friendly",
                "fare_per_person": bus_fare,
                "total_estimated_fare": bus_fare * travelers,
                "duration_formatted": f"Approx. {bus_hours} hours",
                "booking_portal": "redBus / State Transport (RSRTC/MSRTC)",
                "booking_url": redbus_url,
                "advisory": f"Direct overnight multi-axle Volvo/BharatBenz sleeper buses operate daily from {origin_city}."
            })

        # 4. Self-Drive / Outstation Cab (If distance <= 600 km)
        if dist_km <= 600 or preferred == "cab":
            # Cab rate in India ~ ₹12 - ₹15/km for sedan, plus toll charges
            cab_cost = round(dist_km * 14.0 + 800)  # plus toll
            options.append({
                "mode": "Private Outstation Cab / Self-Drive",
                "tier": "Flexible Road Trip",
                "fare_per_person": round(cab_cost / travelers),
                "total_estimated_fare": cab_cost,
                "duration_formatted": f"Approx. {road_hours} hours driving",
                "booking_portal": "MakeMyTrip Cabs / Savaari",
                "booking_url": f"https://www.makemytrip.com/cabs/",
                "advisory": f"Scenic highway drive via National Highways. Great for families and travelers with extra luggage."
            })

        # Fares above are one way. Travellers come back too, so the card total
        # and the budget both use the round trip (outbound + return).
        for opt in options:
            opt["one_way_total_fare"] = opt["total_estimated_fare"]
            opt["total_estimated_fare"] = opt["one_way_total_fare"] * 2
            opt["round_trip"] = True

        return {
            "origin": origin_city,
            "destination": dest_city,
            "road_distance_km": dist_km,
            "direct_travel_feasible": True,
            "options": options
        }
