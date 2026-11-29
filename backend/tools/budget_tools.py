import math
from typing import Dict, Any, Optional, List
from providers.transit_provider import mode_key

# Daily rates (INR) per travel style. The revision loop blends two neighbouring
# tiers with these, so a plan slightly over budget is trimmed instead of dropped a whole tier.
STYLE_RATES: Dict[str, Dict[str, int]] = {
    "Budget": {"stay_per_night": 1300, "food_per_adult_day": 650, "local_transit_per_day": 400, "activities_per_adult_day": 350},
    "Moderate": {"stay_per_night": 3200, "food_per_adult_day": 1350, "local_transit_per_day": 850, "activities_per_adult_day": 950},
    "Luxury": {"stay_per_night": 8500, "food_per_adult_day": 2800, "local_transit_per_day": 2000, "activities_per_adult_day": 2200},
}


# A plan is on target when its total lands within ±10% of the user's budget.
BUDGET_TOLERANCE = 0.10

STYLE_ORDER = ["Budget", "Moderate", "Luxury"]


# Highest level the upgrade step may reach. Above 2 (Luxury) the rates keep climbing at the
# Moderate -> Luxury step size: level 4 is about INR 19,000/night, i.e. heritage palace hotels.
MAX_STYLE_LEVEL = 4.0


def rates_at_level(level: float) -> Dict[str, int]:
    """Rates on a continuous scale: 0 = Budget, 1 = Moderate, 2 = Luxury (blended in between),
    above 2 = premium luxury, extrapolated from the Moderate -> Luxury step."""
    level = max(0.0, min(MAX_STYLE_LEVEL, level))
    if level <= 1.0:
        return blend_style_rates("Budget", "Moderate", level)
    if level <= 2.0:
        return blend_style_rates("Moderate", "Luxury", level - 1.0)
    mod, lux = STYLE_RATES["Moderate"], STYLE_RATES["Luxury"]
    return {k: int((lux[k] + (lux[k] - mod[k]) * (level - 2.0)) // 50 * 50) for k in lux}


def style_for_level(level: float) -> str:
    """Nearest named travel style for a level on the rates_at_level scale."""
    return STYLE_ORDER[min(2, int(round(level)))]


def blend_style_rates(lower_style: str, upper_style: str, fraction: float) -> Dict[str, int]:
    """Rates `fraction` of the way from lower_style up to upper_style, rounded DOWN to the nearest 50."""
    fraction = max(0.0, min(1.0, fraction))
    lo, hi = STYLE_RATES[lower_style.title()], STYLE_RATES[upper_style.title()]
    return {k: int((lo[k] + (hi[k] - lo[k]) * fraction) // 50 * 50) for k in lo}

def estimate_trip_expenses(
    destination: str,
    duration_days: int,
    travelers: int = 2,
    travel_style: str = "Moderate",
    intercity_transport_mode: str = "Train",
    include_intercity_transit: bool = True,
    transit_research: Optional[Dict[str, Any]] = None,
    adults: int = 2,
    children: int = 0,
    seniors: int = 0,
    budget_inclusions: Optional[Dict[str, bool]] = None,
    currency: str = "INR",
    rate_override: Optional[Dict[str, int]] = None
) -> Dict[str, Any]:
    """
    Deterministically calculates realistic travel expenses based on real distances,
    traveler age demographics, and customizable budget inclusions.
    rate_override (from blend_style_rates) replaces the travel style's daily rates.
    """
    duration_days = max(1, int(duration_days))
    travelers = max(1, int(travelers))
    nights = max(1, duration_days - 1)
    
    # Calculate room requirements: 2 adults per room
    effective_adults = max(1, adults + (1 if children > 1 else 0))
    rooms_needed = math.ceil(effective_adults / 2)

    inclusions = budget_inclusions or {
        "intercity_transit": include_intercity_transit,
        "accommodation": True,
        "meals": True,
        "local_transport": True,
        "activities": True,
        "contingency": True
    }

    # Base daily rates according to travel style
    style_key = travel_style.title()
    if style_key not in STYLE_RATES:
        style_key = "Moderate"
    rates = rate_override or STYLE_RATES[style_key]
    stay_per_night = rates["stay_per_night"]
    food_per_adult_day = rates["food_per_adult_day"]
    local_transit_per_day = rates["local_transit_per_day"]
    activities_per_adult_day = rates["activities_per_adult_day"]

    # 1. Lodging expense
    total_stay = (nights * stay_per_night * rooms_needed) if inclusions.get("accommodation", True) else 0

    # 2. Food expense (Children consume ~60% of adult meal budget)
    food_effective_count = adults + (children * 0.6) + (seniors * 0.9)
    total_food = round(duration_days * food_per_adult_day * food_effective_count) if inclusions.get("meals", True) else 0

    # 3. Local transit expense (with group cab sharing factor)
    sharing_factor = 0.70 if travelers > 1 else 1.0
    total_local_transit = round(duration_days * local_transit_per_day * travelers * sharing_factor) if inclusions.get("local_transport", True) else 0

    # 4. Activities & Sightseeing tickets
    act_effective_count = adults + (children * 0.5) + (seniors * 0.7)
    total_activities = round(duration_days * activities_per_adult_day * act_effective_count) if inclusions.get("activities", True) else 0

    # 5. Intercity Travel estimation (round trip: outbound + return journey)
    JOURNEYS = 2
    total_intercity = 0
    intercity_unit_fare = 0
    chosen_mode = intercity_transport_mode
    dist_km = 0

    if transit_research and "options" in transit_research:
        dist_km = transit_research.get("road_distance_km", 0)
        wanted = mode_key(intercity_transport_mode)
        matched_opt = None
        for opt in transit_research["options"]:
            if wanted and mode_key(opt["mode"]) == wanted:
                matched_opt = opt
                break
        if not matched_opt and len(transit_research["options"]) > 0:
            matched_opt = transit_research["options"][0]

        if matched_opt:
            intercity_unit_fare = matched_opt.get("recommended_fare_per_person") or matched_opt.get("fare_per_person", 1200)
            chosen_mode = matched_opt["mode"]
            if "cab" in chosen_mode.lower():
                # A cab is priced per vehicle, not per seat.
                total_intercity = matched_opt.get("one_way_total_fare", intercity_unit_fare * travelers) * JOURNEYS
            else:
                total_intercity = intercity_unit_fare * travelers * JOURNEYS
    else:
        # Fallback flat benchmark if origin = destination
        if "flight" in intercity_transport_mode.lower():
            intercity_unit_fare = 4500
        elif "train" in intercity_transport_mode.lower():
            intercity_unit_fare = 950
        elif "bus" in intercity_transport_mode.lower():
            intercity_unit_fare = 650
        else:
            intercity_unit_fare = 0
        total_intercity = intercity_unit_fare * travelers * JOURNEYS

    # Only include intercity transit in the budget ceiling if user opted in
    transit_counted_in_budget = total_intercity if inclusions.get("intercity_transit", True) else 0

    # Subtotal and 5% contingency reserve
    subtotal = total_stay + total_food + total_local_transit + total_activities + transit_counted_in_budget
    contingency = round(subtotal * 0.05) if inclusions.get("contingency", True) else 0
    total_budgeted_cost = subtotal + contingency

    # Assumptions breakdown
    assumptions: List[str] = [
        f"Accommodation: {rooms_needed} room(s) for {nights} night(s) at {currency} {stay_per_night:,}/room/night ({style_key} tier{', trimmed to fit budget' if rate_override else ''}).",
        f"Dining: Estimated for {travelers} traveler(s) ({adults} adult(s), {children} child(ren)) across {duration_days} days.",
        f"Local transit: Auto-rickshaws, shared taxis, or day rentals with group sharing optimization applied."
    ]
    if inclusions.get("intercity_transit", True) and total_intercity > 0:
        assumptions.append(f"Intercity travel ({chosen_mode}): round trip, {currency} {intercity_unit_fare:,} per traveler each way, {currency} {total_intercity:,} in total (Counted in total budget).")
    elif total_intercity > 0:
        assumptions.append(f"Intercity travel ({chosen_mode}): round trip, {currency} {intercity_unit_fare:,} per traveler each way, {currency} {total_intercity:,} in total (Tracked separately; excluded from destination budget ceiling by user preference).")

    return {
        "status": "success",
        "destination": destination,
        "currency": currency,
        "travel_style": style_key,
        "duration_days": duration_days,
        "nights": nights,
        "travelers": travelers,
        "breakdown": {
            "stay": total_stay,
            "food": total_food,
            "local_transport": total_local_transit,
            "activities": total_activities,
            "intercity_transport": transit_counted_in_budget,
            "intercity_transport_total": total_intercity,
            "contingency_fund": contingency
        },
        "total_estimated_cost": total_budgeted_cost,
        "intercity_mode_used": chosen_mode if total_intercity > 0 else "",
        "per_person_cost": round(total_budgeted_cost / travelers),
        "inclusions": inclusions,
        "assumptions": assumptions,
        "rates_basis": {
            "stay_per_night": stay_per_night,
            "rooms_count": rooms_needed,
            "food_per_adult_day": food_per_adult_day,
            "transit_distance_km": dist_km
        }
    }

def validate_budget_constraint(
    estimated_total: float,
    user_budget: float,
    currency: str = "INR"
) -> Dict[str, Any]:
    """
    Evaluates the estimated trip cost against the user's budget.
    A plan is on target when it lands within ±BUDGET_TOLERANCE of the budget
    (e.g. 90,000-110,000 for a 1,00,000 budget). Above that band it must be cut;
    below it the budget is under-used and the agent should upgrade the plan.
    """
    estimated_total = float(estimated_total)
    user_budget = float(user_budget)
    variance = user_budget - estimated_total
    pct_of_budget = round((estimated_total / user_budget) * 100, 1) if user_budget > 0 else 100.0
    lower_bound = user_budget * (1 - BUDGET_TOLERANCE)
    upper_bound = user_budget * (1 + BUDGET_TOLERANCE)
    band = f"{currency} {round(lower_bound):,} - {round(upper_bound):,}"
    tol_pct = round(BUDGET_TOLERANCE * 100)
    common = {
        "variance": round(variance, 2),
        "percent_of_budget": pct_of_budget,
        "target_range": [round(lower_bound), round(upper_bound)],
    }

    if user_budget <= 0 or (lower_bound <= estimated_total <= upper_bound):
        if variance >= 0:
            message = (f"Plan uses {pct_of_budget}% of your budget, inside the ±{tol_pct}% target range ({band}). "
                       f"Remaining: {currency} {round(variance, 2):,}.")
        else:
            message = (f"Plan is {currency} {round(-variance, 2):,} ({round(pct_of_budget - 100, 1)}%) over budget, "
                       f"within the allowed ±{tol_pct}% margin ({band}).")
        return {
            **common,
            "is_valid": True,
            "in_target_band": True,
            "under_utilized": False,
            "status": "APPROVED" if variance >= 0 else "APPROVED_WITHIN_MARGIN",
            "message": message,
            "surplus_amount": round(max(variance, 0), 2),
            "excess_amount": 0.0,
            "action_required": "None. Plan is financially feasible."
        }
    elif estimated_total < lower_bound:
        return {
            **common,
            "is_valid": True,
            "in_target_band": False,
            "under_utilized": True,
            "status": "UNDER_UTILIZED",
            "message": (f"Plan uses only {pct_of_budget}% of your budget, below the ±{tol_pct}% target range ({band}). "
                        f"{currency} {round(variance, 2):,} is unused."),
            "surplus_amount": round(variance, 2),
            "excess_amount": 0.0,
            "action_required": "Agent should upgrade stay, dining and activities to make use of the budget."
        }
    else:
        excess = abs(variance)
        excess_pct = round((excess / user_budget) * 100, 1) if user_budget > 0 else 100
        severity = "Mild" if excess_pct <= 15 else ("Moderate" if excess_pct <= 40 else "Severe")
        
        recommendations = []
        if severity == "Mild":
            recommendations.append("Choose free public walking tours and lake ghats over paid private boat rentals.")
            recommendations.append("Opt for local autorickshaws or scooter rentals instead of private cabs.")
        elif severity == "Moderate":
            recommendations.append("Downgrade accommodation tier (e.g., choose a boutique heritage hostel like Moustache/Zostel with private rooms).")
            recommendations.append("Choose Indian Railways 3AC/Sleeper instead of flights for intercity travel.")
        else:  # Severe
            recommendations.append("Shift accommodation strictly to verified Budget tier hostels/guesthouses.")
            recommendations.append("Opt for Sleeper class train tickets or overnight sleeper buses.")
            recommendations.append("Consider reducing trip duration by 1 day or adjusting the budget ceiling.")
            
        return {
            **common,
            "is_valid": False,
            "in_target_band": False,
            "under_utilized": False,
            "status": "REJECTED_OVER_BUDGET",
            "message": f"Estimated cost exceeds budget by {currency} {round(excess, 2):,} ({excess_pct}% over budget, beyond the ±{tol_pct}% margin of {band}). Revision required.",
            "excess_amount": round(excess, 2),
            "severity": severity,
            "action_required": "Agent must re-plan or adjust parameters to lower costs.",
            "recommended_adjustments": recommendations
        }
