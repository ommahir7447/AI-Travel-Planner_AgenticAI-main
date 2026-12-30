"""Only return properties with an actual operator listing. No synthetic reviews or rates."""
from listings import lookup
from .base_provider import BaseTravelProvider


class HotelProvider(BaseTravelProvider):
    def __init__(self):
        super().__init__(name="Listed stays", timeout=6)

    def health_check(self):
        return True

    def get_hotels(self, city, travel_style="Moderate", travelers=2, currency="INR"):
        guide = lookup(city)
        if not guide:
            return []
        return [
            {"name": p["name"], "type": "Operator listing", "address": guide["city"],
             "price_per_night": "Check rate", "source_url": p["url"]}
            for p in guide["places"] if p["kind"] == "Stay"
        ]
