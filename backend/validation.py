"""Bound the cost of a plan before any provider or model calls."""
from datetime import date, timedelta, timezone, datetime
from math import isfinite

IST = timezone(timedelta(hours=5, minutes=30))


def label(value, field):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 120:
        raise ValueError(f"Enter a valid {field} (up to 120 characters).")
    return value.strip()


def count(value, field, minimum=0, maximum=50):
    if isinstance(value, str) and value.isascii() and value.isdigit() and len(value) <= 3:
        value = int(value)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{field} must be a whole number from {minimum} to {maximum}.")
    return value


def validate_plan(body):
    data = dict(body)
    data["destination"] = label(data.get("destination"), "destination")
    data["starting_location"] = label(data.get("starting_location", "Mumbai"), "starting city")
    raw = data.get("total_budget", 20000)
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
        raise ValueError("Enter a positive budget.")
    try:
        budget = float(raw)
    except (ValueError, OverflowError):
        raise ValueError("Invalid budget.")
    if not isfinite(budget) or not 0.01 <= budget <= 1_000_000_000:
        raise ValueError("Budget must be between 0.01 and 1 billion.")
    data["total_budget"] = budget
    data["currency"] = label(data.get("currency", "INR"), "currency").upper()
    for field, options in {
        "currency": ("INR", "USD"),
        "travel_style": ("Budget", "Moderate", "Luxury"),
        "transport_mode": ("Train", "Flight", "Self-Drive", "Bus", "Flexible"),
        "accessibility": ("Standard", "Senior-Friendly", "Wheelchair Accessible"),
        "mode": ("listed", "extended")
    }.items():
        if field in data and data[field] not in options:
            raise ValueError(f"Unsupported {field}.")
    if "food_preference" in data:
        data["food_preference"] = label(data["food_preference"], "food preference")
    interests = data.get("interests", [])
    if not isinstance(interests, list) or len(interests) > 20:
        raise ValueError("Include up to 20 interests.")
    for interest in interests:
        label(interest, "interest")
    incl = data.get("budget_inclusions", {})
    if (not isinstance(incl, dict) or not isinstance(data.get("include_intercity_transit", True), bool)
            or any(k not in ("intercity_transit", "accommodation", "meals", "activities",
                             "local_transport", "contingency") or type(v) is not bool for k, v in incl.items())):
        raise ValueError("Invalid budget inclusions.")
    children = count(data.get("children", 0), "Children")
    seniors = count(data.get("seniors", 0), "Seniors")
    total = count(data.get("travelers", 2), "Travelers", 1)
    adults = count(data.get("adults", total - children - seniors), "Adults")
    if not adults + seniors or adults + children + seniors != total:
        raise ValueError("Check the group total and include an adult or senior.")
    data.update(travelers=total, adults=adults, seniors=seniors, children=children)
    duration = 4
    if "departure_date" in data or "return_date" in data:
        try:
            start, end = [date.fromisoformat(data[k]) for k in ("departure_date", "return_date")]
        except (KeyError, TypeError, ValueError):
            raise ValueError("Enter both travel dates in YYYY-MM-DD format.")
        if start < datetime.now(IST).date() or end < start:
            raise ValueError("Choose today or later and return on or after departure.")
        duration = (end - start).days + 1
        if "duration_days" in data and count(data["duration_days"], "Duration", 1, 30) != duration:
            raise ValueError("Duration must include both departure and return days.")
    data["duration_days"] = count(data.get("duration_days", duration), "Duration", 1, 30)
    return data
