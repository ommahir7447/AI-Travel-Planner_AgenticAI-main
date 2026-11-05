"""
Eco-Travel Score Tool
Calculates carbon footprint per transport mode, assigns eco scores, and
identifies green-certified hotels and sustainable travel practices.
"""
from typing import Dict, Any, List, Optional
import math


# ── CO₂ Emission Factors (kg CO₂ per km per person) ──────────────────────────
# Sources: IPCC, ICAO, Indian Railways Sustainability Report, TERI
EMISSION_FACTORS = {
    "flight":       0.255,   # Economy class domestic flight (ICAO 2023)
    "train":        0.041,   # Indian Railways (national average, Mix of diesel+electric)
    "bus":          0.089,   # Intercity AC bus (Volvo/BharatBenz)
    "self_drive":   0.171,   # Private car (avg Indian petrol sedan, 14km/L)
    "electric_car": 0.047,   # EV (based on Indian grid mix)
    "metro":        0.031,   # Indian urban Metro system
    "auto_rick":    0.068,   # CNG autorickshaw
    "bicycle":      0.000,   # Zero emission
    "walking":      0.000,   # Zero emission
}

# Average offsets (trees per kg CO₂, based on a mature tree absorbing ~21kg CO₂/year)
CO2_PER_TREE_PER_YEAR = 21.0

# ── Eco score thresholds ───────────────────────────────────────────────────────
def _compute_eco_score(total_kg: float, distance_km: float) -> Dict[str, Any]:
    """Compute an eco score (A-E) from total CO2 kg."""
    if total_kg == 0:
        return {"grade": "A+", "color": "#22c55e", "label": "Zero Emission", "score": 100}
    if total_kg < 15:
        return {"grade": "A", "color": "#22c55e", "label": "Excellent - Very Low Impact", "score": 90}
    if total_kg < 50:
        return {"grade": "B", "color": "#84cc16", "label": "Good - Moderate Low Impact", "score": 75}
    if total_kg < 120:
        return {"grade": "C", "color": "#eab308", "label": "Average - Consider Greener Modes", "score": 55}
    if total_kg < 300:
        return {"grade": "D", "color": "#f97316", "label": "Below Average – High Carbon Trip", "score": 35}
    return {"grade": "E", "color": "#ef4444", "label": "High Impact – Offset Recommended", "score": 15}


def _mode_to_key(mode: str) -> str:
    """Normalize transport mode string to emission factor key."""
    m = mode.lower()
    if "flight" in m or "air" in m or "plane" in m:
        return "flight"
    if "train" in m or "rail" in m:
        return "train"
    if "bus" in m:
        return "bus"
    if "electric" in m or "ev" in m:
        return "electric_car"
    if "self" in m or "drive" in m or "cab" in m or "car" in m:
        return "self_drive"
    if "metro" in m or "subway" in m:
        return "metro"
    if "auto" in m or "rick" in m:
        return "auto_rick"
    if "cycle" in m or "bike" in m:
        return "bicycle"
    if "walk" in m or "foot" in m:
        return "walking"
    return "train"  # Default to train (lowest impact motorized)


# ── Green-certified hotel indicators per destination ─────────────────────────
GREEN_HOTEL_INDICATORS = {
    "udaipur": [
        {"name": "Fateh Prakash Palace", "eco_cert": "IGBC Green Hotel", "practices": ["Solar water heating", "Rainwater harvesting", "LED lighting throughout"]},
        {"name": "Raas Devigarh", "eco_cert": "Sustainably Operated Heritage Property", "practices": ["Grey water recycling", "Organic kitchen garden", "Local artisan employment"]},
        {"name": "Zostel Udaipur", "eco_cert": "Eco-Conscious Hostel", "practices": ["Filtered water dispensers (no single-use plastic)", "Composting", "Community tourism support"]},
    ],
    "goa": [
        {"name": "SwaSwara (CGH Earth)", "eco_cert": "EarthCheck Gold Certified", "practices": ["100% solar powered", "Organic farm-to-table", "Zero single-use plastic"]},
        {"name": "Alila Diwa Goa", "eco_cert": "Green Key Certified", "practices": ["Rainwater harvesting", "Energy-efficient HVAC", "Beach clean-up initiatives"]},
    ],
    "kerala": [
        {"name": "Spice Village (CGH Earth)", "eco_cert": "EarthCheck Silver", "practices": ["Kerala's first certified eco-resort", "Composting biogas plant", "Tribal community employment"]},
        {"name": "Marari Beach Resort (CGH Earth)", "eco_cert": "GSTC Recognized", "practices": ["Organic garden", "Beach ecosystem protection", "Plastic-free campus"]},
        {"name": "Cardamom County, Thekkady", "eco_cert": "Eco-Tourism Certified – Kerala Tourism", "practices": ["Solar power", "Nature trails over motor trips", "Wildlife conservation contribution"]},
    ],
    "manali": [
        {"name": "Solang Valley Resort", "eco_cert": "Himachal Eco-Tourism Listed", "practices": ["Local stone construction", "Waste management systems", "Nature guide employment"]},
        {"name": "Manu Allaya", "eco_cert": "Sustainable Property", "practices": ["Biomass heating", "Local sourced food", "Minimal land disturbance architecture"]},
    ],
}

# -- Sustainable travel practices -----------------------------------------------
GENERAL_ECO_TIPS = [
    "Carry a reusable water bottle and refuse single-use plastic bottles.",
    "Bring your own cloth bag for market shopping - refuse polythene.",
    "Choose hotels with solar energy certificates or Green Key / IGBC certification.",
    "Walk or hire a cycle-rickshaw for short distances within tourist zones.",
    "Choose vegetarian meals when possible - meat production has a larger carbon footprint.",
    "Use hotel filtered water stations instead of buying packaged water daily.",
    "Turn off AC, lights, and TV when leaving your hotel room.",
    "Respect wildlife zones - maintain distance and do not feed wild animals.",
    "Do not pick flowers or disturb natural habitats for photography.",
    "If traveling by flight, consider purchasing carbon offset credits through verified programs.",
]

OFFSET_PLATFORMS = [
    {"name": "GreenKarma India", "url": "https://www.greenkarma.co.in", "description": "Plant trees across Indian forest restoration zones"},
    {"name": "My Tree (Wildlife SOS)", "url": "https://www.wildlifesos.org", "description": "Support wildlife corridor restoration in India"},
    {"name": "Terra Pass (Global)", "url": "https://terrapass.com", "description": "RGGI-verified carbon offset credits"},
    {"name": "India Carbon Portal", "url": "https://www.indiacarbonmarket.com", "description": "Government of India BIS carbon credit marketplace"},
]


def calculate_eco_score(
    destination: str,
    origin: str,
    distance_km: float,
    transport_mode: str,
    travelers: int,
    duration_days: int,
    travel_style: str = "Moderate",
    local_transport_mode: str = "Auto-Rickshaw"
) -> Dict[str, Any]:
    """
    Agent Tool: Calculates the carbon footprint of the trip, assigns an eco score (A-E),
    identifies green-certified hotels, and provides actionable sustainability tips.
    """
    distance_km = max(1.0, float(distance_km))
    travelers = max(1, int(travelers))

    # 1. Intercity transport emissions
    mode_key = _mode_to_key(transport_mode)
    emission_factor = EMISSION_FACTORS.get(mode_key, 0.089)
    intercity_co2_per_person = distance_km * emission_factor
    intercity_co2_total = intercity_co2_per_person * travelers * 2  # Round-trip

    # 2. Local transport emissions (estimated 30km/day per person in destination)
    local_daily_km = 30.0
    local_mode_key = _mode_to_key(local_transport_mode)
    local_emission = EMISSION_FACTORS.get(local_mode_key, 0.068)
    local_co2_total = local_daily_km * local_emission * duration_days * travelers

    # 3. Total footprint
    total_co2_kg = intercity_co2_total + local_co2_total
    trees_to_offset = math.ceil(total_co2_kg / CO2_PER_TREE_PER_YEAR * 12)  # Monthly equivalent

    eco_score = _compute_eco_score(total_co2_kg, distance_km)

    # 4. Comparison against alternatives
    alternatives = []
    for alt_mode, alt_factor in [("train", 0.041), ("bus", 0.089), ("flight", 0.255)]:
        alt_co2 = distance_km * alt_factor * travelers * 2 + local_co2_total
        alt_saving = total_co2_kg - alt_co2
        alternatives.append({
            "mode": alt_mode.title(),
            "co2_kg": round(alt_co2, 1),
            "co2_vs_current": round(alt_saving, 1),
            "is_greener": alt_co2 < total_co2_kg,
            "label": f"{'Saves' if alt_saving > 0 else 'Adds'} {abs(round(alt_saving, 1))} kg CO₂",
        })

    # 5. Find green hotels for destination
    dest_lower = destination.lower()
    green_hotels = []
    for key, hotels in GREEN_HOTEL_INDICATORS.items():
        if key in dest_lower:
            green_hotels = hotels
            break

    # 6. Eco tips tailored to transport mode
    mode_specific_tips = []
    if mode_key == "flight":
        mode_specific_tips.extend([
            "Flight tip: Choose direct flights - takeoff/landing account for ~25% of flight emissions.",
            "Flight tip: Pack lighter - every 10kg less luggage saves ~1-2kg CO2 per flight.",
            "Flight tip: Offset your flight's carbon via GreenKarma or TerraPass.",
        ])
    elif mode_key == "train":
        mode_specific_tips.append("Train choice: Indian Railways emits 6x less CO2 per km than flying.")
    elif mode_key == "bus":
        mode_specific_tips.append("Bus choice: Intercity AC buses are 3x greener than flights.")
    elif mode_key in ("self_drive", "electric_car"):
        if mode_key == "electric_car":
            mode_specific_tips.append("EV choice: You are emitting ~80% less than a petrol car - great eco pick.")
        else:
            mode_specific_tips.append("Self-drive tip: Keep your car well-serviced and tyres inflated for best efficiency.")

    return {
        "status": "success",
        "destination": destination,
        "origin": origin,
        "transport_mode": transport_mode,
        "distance_km": round(distance_km, 1),
        "travelers": travelers,
        "duration_days": duration_days,
        "carbon_footprint": {
            "intercity_co2_kg": round(intercity_co2_total, 1),
            "local_co2_kg": round(local_co2_total, 1),
            "total_co2_kg": round(total_co2_kg, 1),
            "per_person_co2_kg": round(total_co2_kg / travelers, 1),
            "trees_to_offset": trees_to_offset,
            "flight_equivalent_km": round(total_co2_kg / EMISSION_FACTORS["flight"], 0),
        },
        "eco_score": eco_score,
        "transport_alternatives": alternatives,
        "green_hotels": green_hotels,
        "eco_tips": GENERAL_ECO_TIPS + mode_specific_tips,
        "offset_platforms": OFFSET_PLATFORMS,
        "sustainability_grade_explanation": (
            f"Your trip emits {round(total_co2_kg, 1)} kg CO₂ total "
            f"({round(total_co2_kg / travelers, 1)} kg/person). "
            f"Offsetting {trees_to_offset} trees will neutralize this trip's carbon impact for 1 year."
        ),
    }
