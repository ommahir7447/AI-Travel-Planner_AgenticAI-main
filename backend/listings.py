"""Source-backed directory. Only reviewed entries can be scheduled in listed mode."""
import json
from pathlib import Path
from urllib.parse import urlencode

CATALOG = json.loads((Path(__file__).parent / "data/listings.json").read_text(encoding="utf8"))


def normalize(text):
    return ", ".join(" ".join(s.casefold().split()) for s in text.split(",") if s.strip())


def names(guide):
    for city in [guide["city"], *guide["aliases"]]:
        for suffix in ("", guide["state"], guide["country"], f"{guide['state']}, {guide['country']}"):
            yield normalize(f"{city}, {suffix}")


INDEX = {key: guide for guide in CATALOG["guides"] for key in names(guide)}


def lookup(text):
    return INDEX.get(normalize(text))


def location(guide):
    return {**{k: guide[k] for k in ("city", "state", "lat", "lon", "country")},
            "display_name": f"{guide['city']}, {guide['country']}"}


def listed_plan(data, guide, origin):
    """No country-specific defaults, external model or price assumptions."""
    days = data["duration_days"]
    sights = [p for p in guide["places"] if p["kind"] == "Sight"]
    gentle = data.get("accessibility", "Standard") != "Standard"
    if gentle:
        sights = [p for p in sights if not p.get("hike")]
    # Preserve the curated order. Leave half-days open around hikes.
    itinerary = [{"day": i + 1, "places": []} for i in range(days)]
    cursor = 0
    for i, place in enumerate(sights):
        if cursor >= days:
            break
        stops = itinerary[cursor]["places"]
        stops.append(place)
        if (gentle or place.get("hike") or len(stops) == 2
                or len(sights) - i - 1 <= days - cursor - 1
                or (i + 1 < len(sights) and sights[i + 1].get("hike"))):
            cursor += 1
    country = guide["country"]
    start = origin["display_name"]
    end = location(guide)["display_name"]
    route = urlencode({"api": 1, "origin": start, "destination": end})
    return {
        "status": "success", "mode": "listed", "destination": guide["city"],
        "country": country, "starting_location": origin["city"], "guide": guide,
        "reviewed": CATALOG["reviewed"], "itinerary": itinerary,
        "travel": [link for link in CATALOG["travel"][country]
                   if link[0] != "Rajasthan roadways" or guide["state"] == "Rajasthan"],
        "route_url": f"https://www.google.com/maps/dir/?{route}",
        "budget_summary": {"user_budget": data["total_budget"], "total_estimated": None,
                           "is_within_budget": None, "inclusions": data.get("budget_inclusions", {})},
        **{key: data[key] for key in (
            "departure_date", "return_date", "duration_days", "travelers", "adults", "children",
            "seniors", "currency", "accessibility", "food_preference", "transport_mode"
        ) if key in data},
    }
