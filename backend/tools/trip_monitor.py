"""
Trip Mode monitor: watches an active itinerary against the live hourly forecast and
air quality, and proposes fixes before a disruption hits.

Sense   -> work out which itinerary slots are coming up (by trip date and time of day)
Reason  -> compare each slot's hours with rain chance, heat and AQI, weighted by
           whether the place is outdoors
Decide  -> raise alerts; for real risks, prepare a ready-to-apply fix payload for
           the existing disruption solver (/api/solve-problem)
"""
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

IST = timezone(timedelta(hours=5, minutes=30))
SLOTS = ("morning", "afternoon", "evening")
SLOT_DEFAULT_HOURS = {"morning": (9, 12), "afternoon": (12, 17), "evening": (17, 21)}

INDOOR_WORDS = ("museum", "gallery", "haveli", "mall", "cafe", "café", "restaurant", "cinema", "library",
                "auditorium", "theatre", "theater", "indoor", "workshop", "emporium", "show", "aquarium",
                "planetarium", "science city", "cultural centre", "cultural center")
OUTDOOR_WORDS = ("fort", "lake", "garden", "beach", "boat", "cruise", "trek", "hike", "hill", "peak", "sunset",
                 "sunrise", "viewpoint", "point", "park", "ghat", "waterfall", "falls", "safari", "island",
                 "valley", "market", "bazaar", "ropeway", "cable car", "walk", "ride", "camp", "dune", "desert",
                 "sanctuary", "reserve", "stepwell", "baori", "baoli", "ruins", "cave", "meadow", "river", "jungle")

RAIN_ALERT, RAIN_ADVISORY = 60, 40
HEAT_ALERT, HEAT_ADVISORY = 38, 34
COLD_ADVISORY = 5
AQI_ALERT, AQI_ADVISORY = 201, 151


_INDOOR_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in INDOOR_WORDS) + r")s?\b")
_OUTDOOR_RE = re.compile(r"\b(" + "|".join(re.escape(w) for w in OUTDOOR_WORDS) + r")s?\b")


def classify_setting(slot: Dict[str, Any]) -> str:
    """'indoor', 'outdoor' or 'mixed', judged from the place name first, then the activity text."""
    for text in (slot.get("place_to_visit", ""), slot.get("activity", "")):
        t = str(text).lower()
        if _INDOOR_RE.search(t):
            return "indoor"
        if _OUTDOOR_RE.search(t):
            return "outdoor"
    return "mixed"


def slot_hours(slot_name: str, slot: Dict[str, Any]) -> Tuple[int, int]:
    """Start/end hour of a slot from its '09:00 AM - 11:30 AM' text, else sensible defaults."""
    times = re.findall(r"(\d{1,2})(?::(\d{2}))?\s*([AaPp][Mm])", str(slot.get("time", "")))
    if len(times) >= 2:
        def to24(h, m, ap):
            h = int(h) % 12 + (12 if ap.lower() == "pm" else 0)
            return h + (1 if m and int(m) > 0 else 0)
        start = int(times[0][0]) % 12 + (12 if times[0][2].lower() == "pm" else 0)
        end = to24(*times[1])
        if 0 <= start < end <= 24:
            return start, end
    return SLOT_DEFAULT_HOURS[slot_name]


def _parse_date(value: Any) -> Optional[date]:
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except Exception:
        return None


def _slot_conditions(hours: Dict[str, Dict[str, Any]], day: date, start: int, end: int) -> Dict[str, Any]:
    vals = [hours.get(f"{day.isoformat()}T{h:02d}:00") for h in range(start, end)]
    vals = [v for v in vals if v]

    def peak(key):
        nums = [v[key] for v in vals if v.get(key) is not None]
        return max(nums) if nums else None

    def low(key):
        nums = [v[key] for v in vals if v.get(key) is not None]
        return min(nums) if nums else None

    rain = peak("rain_pct")
    wettest = max(vals, key=lambda v: v.get("rain_pct") or 0) if vals else {}
    return {"has_forecast": bool(vals), "rain_pct": rain, "temp_max_c": peak("temp_c"),
            "temp_min_c": low("temp_c"), "aqi": peak("aqi"), "condition": wettest.get("condition")}


def scan_trip(plan: Dict[str, Any], outlook: Dict[str, Any], now: Optional[datetime] = None,
              simulate: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    itinerary = plan.get("itinerary") or []
    if not itinerary:
        return {"status": "error", "message": "This plan has no itinerary to monitor."}

    now = now or datetime.now(IST)
    hours = outlook.get("hours", {})
    forecast_days = sorted({k[:10] for k in hours})
    last_forecast_day = _parse_date(forecast_days[-1]) if forecast_days else None
    start_date = _parse_date(plan.get("departure_date")) or now.date()
    n_days = len(itinerary)
    trace: List[Dict[str, Any]] = []
    notes: List[str] = []

    # ---------------- SENSE: where are we in the trip? ----------------
    mode = "live"
    if simulate and simulate.get("day"):
        mode = "preview"
        trip_day = max(1, min(n_days, int(simulate["day"])))
        hh, mm = (str(simulate.get("time") or "08:00") + ":00").split(":")[:2]
        clock = int(hh) + int(mm) / 60
        phase = "in_progress"
        real_date = start_date + timedelta(days=trip_day - 1)
        if last_forecast_day and now.date() <= real_date <= last_forecast_day:
            forecast_date = real_date
        else:
            forecast_date = now.date()
            notes.append(f"Day {trip_day} ({real_date.strftime('%d %b')}) is beyond the 16-day forecast, "
                         f"so today's live forecast is used as a stand-in for this preview.")
    else:
        offset = (now.date() - start_date).days
        clock = now.hour + now.minute / 60
        if offset < 0:
            phase, trip_day, clock = "upcoming", 1, 0
            forecast_date = start_date
            days_left = -offset
            notes.append(f"Your trip starts in {days_left} day{'s' if days_left != 1 else ''}. Checking Day 1 against the forecast.")
            if not last_forecast_day or start_date > last_forecast_day:
                notes.append("Day 1 is still beyond the 16-day forecast window; detailed checks begin closer to departure.")
        elif offset >= n_days:
            phase, trip_day, forecast_date = "completed", n_days, now.date()
        else:
            phase, trip_day, forecast_date = "in_progress", offset + 1, now.date()

    trace.append({
        "step": 1, "phase": "SENSE: TRIP CLOCK",
        "action": f"Locating the traveller in the itinerary ({'preview' if mode == 'preview' else 'live clock, IST'})",
        "thought": "Monitoring only matters for the slots that are still ahead, so first find today's trip day and the time.",
        "result": ("Trip completed; nothing left to monitor." if phase == "completed" else
                   f"Trip day {trip_day} of {n_days}, {int(clock):02d}:{int((clock % 1) * 60):02d}. "
                   f"Forecast date used: {forecast_date.strftime('%d %b %Y')}."),
    })

    if phase == "completed":
        return {"status": "success", "mode": mode, "trip_phase": phase, "trip_day": trip_day,
                "alerts": [], "checked_slots": [], "notes": ["This trip has finished. Hope it went well!"],
                "summary": "Trip completed.", "agent_trace": trace, "sources": outlook.get("sources", []),
                "checked_at": now.isoformat(timespec="minutes")}

    # Upcoming slots: the rest of today, plus tomorrow morning once the evening starts.
    targets: List[Tuple[int, str, date]] = []
    today_plan = itinerary[trip_day - 1]
    for s in SLOTS:
        slot = today_plan.get(s)
        if isinstance(slot, dict) and slot_hours(s, slot)[1] > clock:
            targets.append((trip_day, s, forecast_date))
    if clock >= 17 and trip_day < n_days:
        targets.append((trip_day + 1, "morning", forecast_date + timedelta(days=1)))

    # ---------------- REASON: compare each slot with the forecast ----------------
    checked, alerts = [], []
    for day_no, s, fdate in targets:
        slot = itinerary[day_no - 1].get(s) or {}
        if not isinstance(slot, dict):
            continue
        start, end = slot_hours(s, slot)
        start = max(start, int(clock)) if day_no == trip_day and fdate == forecast_date else start
        cond = _slot_conditions(hours, fdate, start, end)
        setting = classify_setting(slot)
        place = slot.get("place_to_visit") or slot.get("activity") or f"Day {day_no} {s}"
        exposed = setting != "indoor"
        found: List[Dict[str, Any]] = []

        def add(kind, severity, title, message, fix_type=None, fix_desc=None, params=None):
            alert = {"id": f"d{day_no}-{s}-{kind}", "kind": kind, "severity": severity, "day": day_no,
                     "slot": s, "place": place, "setting": setting, "title": title, "message": message,
                     "hours": f"{start:02d}:00–{end:02d}:00", "fix": None}
            if fix_type:
                alert["fix"] = {"disruption_type": fix_type, "day_number": day_no, "slot": s,
                                "problem_description": fix_desc, "severity": severity,
                                "parameters": params or {}}
            found.append(alert)

        rain, heat, cold, aqi = cond["rain_pct"], cond["temp_max_c"], cond["temp_min_c"], cond["aqi"]
        if rain is not None and rain >= RAIN_ALERT and exposed:
            add("rain", "High" if rain >= 80 else "Moderate", f"Rain likely at {place}",
                f"{rain}% chance of rain between {start:02d}:00 and {end:02d}:00 ({cond['condition']}). "
                f"This stop is {setting}, so it may be washed out.",
                "weather", f"Trip Mode forecast: {rain}% rain chance during Day {day_no} {s} at {place}.",
                {"precipitation_probability": rain})
        elif rain is not None and rain >= RAIN_ADVISORY and setting == "outdoor":
            add("rain", "Low", "Pack an umbrella", f"{rain}% chance of showers during {place}. Keep a rain layer handy.")
        if heat is not None and heat >= HEAT_ALERT and exposed:
            add("heat", "High", f"Extreme heat at {place}",
                f"Up to {heat:.0f}°C between {start:02d}:00 and {end:02d}:00. Outdoor sightseeing risks heat exhaustion.",
                "heatwave", f"Trip Mode forecast: {heat:.0f}°C heat during Day {day_no} {s} at {place}.",
                {"temperature_c": heat})
        elif heat is not None and heat >= HEAT_ADVISORY and setting == "outdoor":
            add("heat", "Low", "Hot afternoon ahead", f"Up to {heat:.0f}°C at {place}. Carry water and take shade breaks.")
        if aqi is not None and aqi >= AQI_ALERT and exposed:
            add("air", "High", f"Very unhealthy air at {place}",
                f"US AQI up to {aqi:.0f}. Long outdoor exposure is not advised, especially for children and seniors.",
                "weather", f"Trip Mode air-quality alert: US AQI {aqi:.0f} during Day {day_no} {s} at {place}.",
                {"us_aqi": aqi})
        elif aqi is not None and aqi >= AQI_ADVISORY:
            add("air", "Low", "Unhealthy air outside", f"US AQI up to {aqi:.0f} around {place}. An N95 mask helps outdoors.")
        if cold is not None and cold <= COLD_ADVISORY and s in ("morning", "evening") and exposed:
            add("cold", "Low", "Very cold out", f"Down to {cold:.0f}°C during {place}. Wear warm layers.")

        status = "alert" if any(a["fix"] for a in found) else ("advisory" if found else "clear")
        checked.append({"day": day_no, "slot": s, "date": fdate.isoformat(), "hours": f"{start:02d}:00–{end:02d}:00",
                        "place": place, "setting": setting, "status": status, **cond})
        alerts.extend(found)

    # One advisory per kind is enough ("Poor air quality" three times adds nothing).
    # A slot gets a single fix even when several risks hit it (applying one swap resolves all).
    risk_words = {"rain": "rain", "heat": "extreme heat", "air": "very unhealthy air"}
    merged, seen_advice, by_slot = [], set(), {}
    for a in alerts:
        if a["fix"]:
            key = (a["day"], a["slot"])
            if key in by_slot:
                first = by_slot[key]
                first["kinds"].append(a["kind"])
                first["message"] += " " + a["message"]
                first["fix"]["problem_description"] += " " + a["fix"]["problem_description"]
                first["fix"]["parameters"].update(a["fix"]["parameters"])
                words = [risk_words[k] for k in first["kinds"]]
                first["title"] = (", ".join(words[:-1]) + " and " + words[-1]).capitalize() + f" at {first['place']}"
            else:
                a["kinds"] = [a["kind"]]
                by_slot[key] = a
                merged.append(a)
        elif a["kind"] not in seen_advice:
            seen_advice.add(a["kind"])
            merged.append(a)
    alerts = merged

    with_forecast = [c for c in checked if c["has_forecast"]]
    trace.append({
        "step": 2, "phase": "REASON: FORECAST vs PLAN",
        "action": f"Comparing {len(checked)} upcoming slot(s) with hourly rain, temperature and air quality",
        "thought": "Outdoor stops are sensitive to rain, heat and smog; indoor stops are not, so the setting of each place changes the risk.",
        "result": (f"{len(with_forecast)} slot(s) had forecast data. " +
                   "; ".join(f"Day {c['day']} {c['slot']} ({c['setting']}): rain {c['rain_pct'] if c['rain_pct'] is not None else '–'}%, "
                             f"max {c['temp_max_c'] if c['temp_max_c'] is not None else '–'}°C, AQI {c['aqi'] if c['aqi'] is not None else '–'}"
                             for c in checked)) if checked else "No remaining slots today.",
    })

    actionable = [a for a in alerts if a["fix"]]
    trace.append({
        "step": 3, "phase": "DECIDE: PROPOSE FIXES",
        "action": "Preparing fixes for real risks and advisories for minor ones",
        "thought": "The traveller stays in control: the agent proposes a swap and applies it only when they accept.",
        "result": (f"{len(actionable)} fix(es) proposed, {len(alerts) - len(actionable)} advisory note(s)."
                   if alerts else "All clear; no changes needed."),
    })

    if actionable:
        summary = f"{len(actionable)} part{'s' if len(actionable) != 1 else ''} of your plan need{'' if len(actionable) != 1 else 's'} attention."
    elif alerts:
        summary = "Your plan is on track, with a few tips for the conditions."
    elif checked and not with_forecast:
        summary = "No forecast available yet for these slots."
    elif checked:
        summary = "All clear for the rest of your day."
    else:
        summary = "Nothing left on today's plan."

    return {"status": "success", "mode": mode, "trip_phase": phase, "trip_day": trip_day,
            "alerts": alerts, "checked_slots": checked, "notes": notes, "summary": summary,
            "agent_trace": trace, "sources": outlook.get("sources", []),
            "checked_at": now.isoformat(timespec="minutes")}
