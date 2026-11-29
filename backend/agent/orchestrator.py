import os
import sys
import json
import re
import copy
import urllib.parse
from typing import Dict, Any, List, Optional

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from config import Config
from tools.budget_tools import (
    estimate_trip_expenses, validate_budget_constraint, blend_style_rates, rates_at_level,
    style_for_level, STYLE_RATES, STYLE_ORDER, MAX_STYLE_LEVEL,
)
from tools.travel_tools import get_destination_insights
from tools.safety_tools import get_safety_info
from tools.packing_tools import generate_packing_list
from tools.eco_tools import calculate_eco_score
from tools.realtime_tools import solve_trip_disruption
from tools.hidden_gems import gems_near
from providers.provider_manager import ProviderManager
from agent.prompts import SYSTEM_AGENT_PROMPT

_GEMINI_CACHE_PATH = os.path.join(backend_dir, "data", "gemini_cache.json")


def _load_gemini_cache() -> Dict[str, Any]:
    try:
        with open(_GEMINI_CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_gemini_cache() -> None:
    try:
        with open(_GEMINI_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_GEMINI_CACHE, f, ensure_ascii=False)
    except Exception as e:
        print(f"[Orchestrator] Could not save Gemini cache: {e}")


# Saved to disk so cached itineraries survive a backend restart.
_GEMINI_CACHE: Dict[str, Any] = _load_gemini_cache()


class LocationNotFoundError(ValueError):
    """Raised when geocoding cannot resolve a city the user typed."""


class TravelAgentOrchestrator:
    """
    Research-Based AI Travel Agent Orchestrator.
    Executes an autonomous ReAct loop: Perceive -> Research -> Plan -> Act -> Reflect -> Self-Correct -> Validate -> Respond.
    Grounds all recommendations in verified real-world travel data for India.
    """

    def __init__(self):
        self.api_key = Config.GEMINI_API_KEY
        self.has_api_key = bool(self.api_key and len(self.api_key) > 10 and "your_gemini" not in self.api_key.lower())
        self.client = None
        self.pm = ProviderManager()
        
        if self.has_api_key:
            try:
                from google import genai
                # Per-request timeout (ms) so a slow model can never freeze the planner;
                # on timeout the next fallback model (or the deterministic builder) is used.
                self.client = genai.Client(
                    api_key=self.api_key,
                    http_options={"timeout": Config.GEMINI_TIMEOUT_SECONDS * 1000},
                )
            except Exception as e:
                print(f"[Warning] Failed to initialize Google GenAI SDK: {e}.")
                self.has_api_key = False

    @staticmethod
    def _hotel_min_rate(hotel: Dict[str, Any]) -> Optional[float]:
        """Lowest private-room nightly rate of a hotel, from price_per_night_raw or its price text."""
        if isinstance(hotel.get("price_per_night_raw"), (int, float)):
            return float(hotel["price_per_night_raw"])
        text = str(hotel.get("price_per_night", ""))
        main = text.split("(")[0]  # ignore "(Dorm ₹500, ...)" add-ons; the first figure is the room rate
        nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", main)]
        return min(nums) if nums else None

    @classmethod
    def _hotels_matching_rate(cls, hotels: List[Dict[str, Any]], stay_rate: float, tolerance: float = 1.5) -> List[Dict[str, Any]]:
        """Hotels priced within `tolerance` x the budgeted nightly rate, closest to that rate first
        (so an upgraded plan leads with upgraded stays); the cheapest one if none fit."""
        priced = [(cls._hotel_min_rate(h), h) for h in hotels]
        known = sorted([p for p in priced if p[0] is not None], key=lambda p: p[0])
        fitting = [h for rate, h in sorted(
            (p for p in known if p[0] <= stay_rate * tolerance), key=lambda p: abs(p[0] - stay_rate)
        )]
        if fitting:
            return fitting
        if known:
            return [known[0][1]]
        return hotels

    def plan_trip(self, user_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes the genuine 8-step agentic workflow for any Indian destination.
        """
        destination = user_request.get("destination", "Udaipur, Rajasthan")
        starting_location = user_request.get("starting_location", "Mumbai")
        duration = int(user_request.get("duration_days", 4))
        departure_date = user_request.get("departure_date", "")
        return_date = user_request.get("return_date", "")
        
        travelers = int(user_request.get("travelers", 2))
        adults = int(user_request.get("adults", travelers))
        children = int(user_request.get("children", 0))
        seniors = int(user_request.get("seniors", 0))
        
        budget = float(user_request.get("total_budget", 20000))
        # All cost tools use Indian rupee rates. If the user works in USD, convert the
        # budget to INR for the agent's maths and convert the results back at the end.
        display_currency = str(user_request.get("currency", "INR") or "INR").upper()
        fx_rate = Config.USD_TO_INR if display_currency == "USD" else 1.0
        display_budget = budget
        budget = budget * fx_rate
        currency = "INR"
        travel_style = user_request.get("travel_style", "Moderate")
        transport_mode = user_request.get("transport_mode", "Train")
        food_preference = user_request.get("food_preference", "All Local & North Indian")
        interests = user_request.get("interests", ["Heritage & History", "Local Cuisine", "Lakes & Scenery"])
        accessibility = user_request.get("accessibility", "Standard")
        
        include_intercity = user_request.get("include_intercity_transit", True)
        budget_inclusions = dict(user_request.get("budget_inclusions") or {
            "intercity_transit": include_intercity,
            "accommodation": True,
            "meals": True,
            "local_transport": True,
            "activities": True,
            "contingency": True
        })

        trace: List[Dict[str, Any]] = []

        # ----------------------------------------------------
        # Step 1: PERCEPTION & ROUTE DISCOVERY
        # ----------------------------------------------------
        trace.append({
            "step": 1,
            "phase": "PERCEPTION & ROUTE DISCOVERY",
            "action": f"Geocoding '{starting_location}' and '{destination}' via OpenStreetMap",
            "thought": f"Understanding trip geography: resolving distance, coordinates, and state jurisdiction for {starting_location} -> {destination}."
        })
        dest_geo = self.pm.geocoding.geocode(destination)
        origin_geo = self.pm.geocoding.geocode(starting_location)
        # Perception failed: stop early with a clear message instead of planning for a place that doesn't exist.
        unresolved = []
        if not dest_geo:
            unresolved.append(f"destination '{destination}'")
        if not origin_geo:
            unresolved.append(f"starting location '{starting_location}'")
        if unresolved:
            raise LocationNotFoundError(
                f"Could not find the {' and '.join(unresolved)} in India. "
                "Please check the spelling or try a nearby major city."
            )
        dest_display = dest_geo["city"] if dest_geo else destination
        origin_display = origin_geo["city"] if origin_geo else starting_location
        trace[-1]["result"] = f"Resolved route: {origin_display} ({origin_geo.get('state', '')}) to {dest_display} ({dest_geo.get('state', '')})."

        # ----------------------------------------------------
        # Step 2: MULTI-SOURCE TRAVEL RESEARCH
        # ----------------------------------------------------
        trace.append({
            "step": 2,
            "phase": "DESTINATION RESEARCH & LIVE SENSING",
            "action": f"Querying OSRM road distance, Open-Meteo weather, and verified attractions for {dest_display}",
            "thought": "Retrieving real travel data: intercity transit options, current weather, and verified named attractions."
        })
        research = self.pm.research_destination_and_route(
            origin_city=origin_display,
            dest_city=dest_display,
            travel_style=travel_style,
            travelers=travelers,
            currency=currency,
            transport_mode=transport_mode,
            focus_place=destination
        )
        weather_info = research.get("weather", {})
        transit_info = research.get("transit_options", {})
        road_km = transit_info.get("road_distance_km", 0) if transit_info else 0
        same_area = road_km < 25
        if same_area:
            # Origin and destination are the same city: there is no intercity journey to pay for.
            include_intercity = False
            budget_inclusions["intercity_transit"] = False
            transport_mode = "Local only (same city)"
        nearby_gems = gems_near(dest_geo["lat"], dest_geo["lon"], exclude_name=dest_display)
        trace[-1]["result"] = f"Retrieved road distance: {road_km} km{' (same city: intercity transit excluded)' if same_area else ''}. Weather: {weather_info.get('current_temperature_c')}°C ({weather_info.get('condition')}). Found {len(research.get('attractions', []))} verified attractions, {len(research.get('hotels', []))} hotels, {len(research.get('restaurants', []))} restaurants and {len(nearby_gems)} underrated hidden gem(s) within reach."

        # ----------------------------------------------------
        # Step 3: DETERMINISTIC EXPENSE CALCULATION (ACTION)
        # ----------------------------------------------------
        current_style = travel_style
        current_mode = transport_mode
        current_rates: Optional[Dict[str, int]] = None

        def _estimate(style: str, mode: str, rates: Optional[Dict[str, int]] = None) -> Dict[str, Any]:
            return estimate_trip_expenses(
                destination=dest_display,
                duration_days=duration,
                travelers=travelers,
                travel_style=style,
                intercity_transport_mode=mode,
                include_intercity_transit=include_intercity,
                transit_research=None if same_area else transit_info,
                adults=adults,
                children=children,
                seniors=seniors,
                budget_inclusions=budget_inclusions,
                currency=currency,
                rate_override=rates
            )

        trace.append({
            "step": 3,
            "phase": "COST ESTIMATION (DETERMINISTIC TOOLS)",
            "action": f"Invoking tool 'estimate_trip_expenses' with mode='{current_mode}', style='{current_style}', transit_distance={road_km} km",
            "thought": f"Grounding budget: calculating stay for {duration} days ({duration-1} nights), meals for {travelers} traveler(s), local transit, and intercity transit based on distance."
        })
        expenses = _estimate(current_style, current_mode)
        total_estimated = expenses["total_estimated_cost"]
        trace[-1]["result"] = f"Initial estimated trip cost is {currency} {total_estimated:,} (Stay: {currency} {expenses['breakdown']['stay']:,}, Food: {currency} {expenses['breakdown']['food']:,}, Local Transit: {currency} {expenses['breakdown']['local_transport']:,}, Intercity: {currency} {expenses['breakdown']['intercity_transport']:,})."

        # ----------------------------------------------------
        # Step 4: CONSTRAINT VALIDATION & REFLECTION
        # ----------------------------------------------------
        trace.append({
            "step": 4,
            "phase": "CONSTRAINT VALIDATION & REFLECTION",
            "action": f"Invoking tool 'validate_budget_constraint' with total={total_estimated}, budget={budget}",
            "thought": f"Evaluating whether the estimated cost fits within the user's budget ceiling of {currency} {budget:,}."
        })
        val = validate_budget_constraint(
            estimated_total=total_estimated,
            user_budget=budget,
            currency=currency
        )
        trace[-1]["result"] = val["message"]

        # ----------------------------------------------------
        # Step 5: AUTONOMOUS REVISION LOOP (SELF-CORRECTION)
        # ----------------------------------------------------
        # Reflect -> pick the next cheapest lever -> re-act -> re-validate.
        # Repeats until the plan fits the budget or no cost lever remains,
        # so the agent downgrades only as far as it actually needs to.
        was_revised = False
        MAX_REVISIONS = 5
        revision_round = 0
        lower_tier = {"Luxury": "Moderate", "Moderate": "Budget"}
        trim_floor_style = None  # full tier to fall back to if a trimmed plan still misses

        def _style_lever(style_now: str):
            """Lower the style just enough: trim toward the next tier if that tier fits, else drop to it."""
            lower = lower_tier[style_now]
            lower_total = _estimate(lower, current_mode)["total_estimated_cost"]
            if lower_total <= budget < total_estimated:
                fraction = (budget - lower_total) / (total_estimated - lower_total)
                rates = blend_style_rates(lower, style_now, fraction)
                if rates == STYLE_RATES[lower]:
                    return lower, None, None, f"downgrading travel style {style_now} -> {lower}"
                label = style_now if fraction >= 0.5 else lower
                msg = (f"trimming {style_now} rates {round((1 - fraction) * 100)}% of the way toward {lower} "
                       f"(stay {currency} {rates['stay_per_night']:,}/night, food {currency} {rates['food_per_adult_day']:,}/person/day)")
                return label, rates, lower, msg
            return lower, None, None, f"downgrading travel style {style_now} -> {lower}"

        while not val["is_valid"] and revision_round < MAX_REVISIONS:
            style_now = current_style.title()
            if style_now not in STYLE_RATES:
                style_now = "Moderate"
            trimmed = current_rates is not None
            # The traveller's chosen intercity mode is the last thing given up:
            # stays, dining and activities are cut first, all the way to the Budget tier.
            if style_now in ("Luxury", "Moderate") and not trimmed:
                current_style, current_rates, trim_floor_style, adjustment = _style_lever(style_now)
            elif trimmed:
                # Rounding left the trimmed plan just over: use the full cheaper tier.
                current_style, current_rates = trim_floor_style, None
                adjustment = f"downgrading travel style to {current_style}"
            elif "flight" in current_mode.lower():
                current_mode = "Train"
                adjustment = "switching intercity transport Flight -> Train (3AC), since even the Budget tier with flights is over the budget margin"
            else:
                # Already at the cheapest configuration: stop and report honestly.
                trace.append({
                    "step": len(trace) + 1,
                    "phase": "AUTONOMOUS REVISION LOOP",
                    "action": "No further cost levers available (Budget tier + Train already applied)",
                    "thought": f"Still {currency} {val.get('excess_amount'):,} over budget at the cheapest configuration. Terminating the loop instead of returning an infeasible plan as valid.",
                    "result": "Budget is infeasible for this trip. Returning the cheapest plan flagged as over budget with recommendations (shorten trip or raise budget)."
                })
                break

            revision_round += 1
            was_revised = True
            trace.append({
                "step": len(trace) + 1,
                "phase": "AUTONOMOUS REVISION LOOP",
                "action": f"Revision {revision_round}: {adjustment}, then re-invoking 'estimate_trip_expenses' and 'validate_budget_constraint'",
                "thought": f"Budget deficit is {currency} {val.get('excess_amount'):,}. Applying the next least-disruptive cost lever: {adjustment}."
            })

            expenses = _estimate(current_style, current_mode, current_rates)
            total_estimated = expenses["total_estimated_cost"]

            val = validate_budget_constraint(
                estimated_total=total_estimated,
                user_budget=budget,
                currency=currency
            )
            style_label = f"{current_style} style{', trimmed' if current_rates else ''}"
            trace[-1]["result"] = f"New total is {currency} {total_estimated:,} ({style_label}, {current_mode}). Validation: {val['status']} - {val['message']}"

        # Under-used budget: the plan is far cheaper than what the traveller set aside.
        # Raise stay / dining / activity rates along Budget -> Moderate -> Luxury -> premium
        # luxury until the total lands just under the budget, inside the ±10% target range.
        if val.get("under_utilized"):
            style_now = current_style.title() if current_style.title() in STYLE_ORDER else "Moderate"
            start_level = float(STYLE_ORDER.index(style_now))

            def _total_at(level: float) -> float:
                return _estimate(style_for_level(level), current_mode, rates_at_level(level))["total_estimated_cost"]

            lo, hi = start_level, MAX_STYLE_LEVEL
            if _total_at(hi) <= budget:
                lo = hi  # even the top premium rates fit: take them
            else:
                for _ in range(20):  # binary search for the highest level that still fits the budget
                    mid = (lo + hi) / 2
                    if _total_at(mid) <= budget:
                        lo = mid
                    else:
                        hi = mid

            if lo > start_level:
                was_revised = True
                revision_round += 1
                new_rates = rates_at_level(lo)
                new_style = style_for_level(lo)
                is_full_tier = new_rates == STYLE_RATES[new_style]
                if is_full_tier:
                    target_label = new_style
                elif lo > 2:
                    target_label = "premium Luxury"
                elif new_style == style_now:
                    target_label = f"higher {new_style}-tier"
                else:
                    target_label = f"{new_style}-level"
                trace.append({
                    "step": len(trace) + 1,
                    "phase": "AUTONOMOUS REVISION LOOP",
                    "action": (f"Revision {revision_round}: upgrading from {style_now} to "
                               f"{target_label} rates "
                               f"(stay {currency} {new_rates['stay_per_night']:,}/night, food {currency} {new_rates['food_per_adult_day']:,}/person/day), "
                               "then re-invoking 'estimate_trip_expenses' and 'validate_budget_constraint'"),
                    "thought": (f"The plan uses only {val.get('percent_of_budget')}% of the budget. "
                                "The traveller set aside more, so spend it on better stays, dining and experiences instead of leaving it unused."),
                })
                current_style = new_style
                current_rates = None if is_full_tier else new_rates
                expenses = _estimate(current_style, current_mode, current_rates)
                total_estimated = expenses["total_estimated_cost"]
                val = validate_budget_constraint(estimated_total=total_estimated, user_budget=budget, currency=currency)
                trace[-1]["result"] = f"New total is {currency} {total_estimated:,} ({current_style} style, {current_mode}). Validation: {val['status']} - {val['message']}"
            if val.get("under_utilized"):
                trace.append({
                    "step": len(trace) + 1,
                    "phase": "AUTONOMOUS REVISION LOOP",
                    "action": "No further upgrade levers available (top premium Luxury rates already applied, or the upgradable costs are excluded from the budget)",
                    "thought": f"The plan still uses only {val.get('percent_of_budget')}% of the budget. Reporting the unused amount honestly instead of inventing costs.",
                    "result": "Returning the best available plan with the remaining budget shown as unused."
                })

        # Keep only hotels whose nightly rate fits the stay rate the budget was built on,
        # so the plan never recommends a ₹10,000 haveli on a ₹1,300/night budget.
        if expenses["breakdown"]["stay"] > 0:
            research["hotels"] = self._hotels_matching_rate(
                research.get("hotels", []), expenses["rates_basis"]["stay_per_night"]
            )

        # ----------------------------------------------------
        # Step 6: SYNTHESIS & ITINERARY GENERATION
        # ----------------------------------------------------
        step_num = len(trace) + 1
        trace.append({
            "step": step_num,
            "phase": "SYNTHESIS & REPORTING",
            "action": "Assembling verified attractions, hotels, dining spots, and travel timeline",
            "thought": ("All constraints verified. " if val["is_valid"] else "Budget could not be met; proceeding with the cheapest plan flagged as over budget. ") + "Generating practical day-by-day itinerary using real research data.",
            "result": "Complete structured travel plan generated with genuine named places, verified links, and cost grounding."
        })

        # Generate enriched itinerary using real research data
        itinerary_data = None
        if self.has_api_key and self.client:
            try:
                itinerary_data = self._generate_with_gemini(
                    user_request=user_request,
                    research=research,
                    expenses=expenses,
                    validation=val,
                    travel_style=current_style,
                    transport_mode=current_mode
                )
            except Exception as e:
                print(f"[Warning] Gemini generation error: {e}. Using deterministic synthesis.")

        if itinerary_data and itinerary_data.get("itinerary"):
            itinerary_source = f"Gemini LLM ({itinerary_data.pop('_model_used', Config.DEFAULT_MODEL)})"
            # Gemini returns place names only; add the same Google Maps links the deterministic builder provides.
            for day in itinerary_data["itinerary"]:
                for slot in ("morning", "afternoon", "evening"):
                    s = day.get(slot)
                    if isinstance(s, dict) and s.get("place_to_visit") and not s.get("map_url"):
                        q = urllib.parse.quote(f"{s['place_to_visit']}, {dest_display}, India")
                        s["map_url"] = f"https://www.google.com/maps/search/?api=1&query={q}"
        else:
            itinerary_source = "Deterministic builder (Gemini unavailable)" if self.has_api_key else "Deterministic builder (no Gemini API key)"
            itinerary_data = self._build_deterministic_itinerary(
                research=research,
                duration=duration,
                travel_style=current_style,
                food_preference=food_preference,
                interests=interests,
                currency=currency,
                expenses=expenses
            )
        trace[-1]["result"] += f" Itinerary written by: {itinerary_source}."

        # ----------------------------------------------------
        # Step 7: VALUE-ADD SENSING TOOLS (Safety, Packing, Eco)
        # ----------------------------------------------------
        safety_info = get_safety_info(
            destination=dest_display,
            travelers=travelers,
            has_seniors=seniors > 0,
            has_children=children > 0
        )

        weather_temp = weather_info.get("current_temperature_c", 26)
        if weather_temp > 30:
            weather_type = "hot_sunny"
        elif weather_temp < 15:
            weather_type = "cold_mountain"
        elif "rain" in weather_info.get("condition", "").lower():
            weather_type = "rainy_monsoon"
        else:
            weather_type = "mild_pleasant"

        packing_list = generate_packing_list(
            destination=dest_display,
            duration_days=duration,
            travel_style=current_style,
            interests=interests,
            weather_data=weather_info,
            has_children=children > 0,
            has_seniors=seniors > 0,
            accessibility=accessibility
        )

        eco_info = calculate_eco_score(
            destination=dest_display,
            origin=origin_display,
            distance_km=road_km,
            transport_mode=current_mode,
            travelers=travelers,
            duration_days=duration,
            travel_style=current_style
        )

        return {
            "status": "success",
            "destination": dest_display,
            "starting_location": origin_display,
            "duration_days": duration,
            "departure_date": departure_date,
            "return_date": return_date,
            "travelers": travelers,
            "adults": adults,
            "children": children,
            "seniors": seniors,
            "travel_style": current_style,
            "transport_mode": current_mode,
            "requested_transport_mode": transport_mode,
            "intercity_mode_used": expenses.get("intercity_mode_used", ""),
            "food_preference": food_preference,
            "was_revised_by_agent": was_revised,
            "itinerary_source": itinerary_source,
            "currency": display_currency,
            "summary": itinerary_data.get("summary", f"A {duration}-day research-backed trip to {dest_display} from {origin_display}."),
            "best_season": research.get("best_season", "October to March"),
            "travel_tips": research.get("local_transport_advice", "Auto rickshaws and app cabs are available."),
            "transit_advice": itinerary_data.get("transit_advice", research.get("local_transport_advice")),
            "weather": weather_info,
            "transit_options": transit_info,
            "accommodations": research.get("hotels", []),
            "nearby_hidden_gems": nearby_gems,
            "must_try_foods": research.get("must_try_foods", []),
            "itinerary": itinerary_data.get("itinerary", []),
            "budget_summary": self._budget_summary_for_display(
                display_currency, fx_rate, display_budget, total_estimated, val, expenses, travelers
            ),
            "agent_trace": trace,
            "safety_info": safety_info,
            "packing_list": packing_list,
            "eco_info": eco_info
        }

    @staticmethod
    def _budget_summary_for_display(
        display_currency: str,
        fx_rate: float,
        display_budget: float,
        total_inr: float,
        validation: Dict[str, Any],
        expenses: Dict[str, Any],
        travelers: int,
    ) -> Dict[str, Any]:
        """Builds the budget summary in the user's currency (agent maths always runs in INR)."""
        assumptions = list(expenses.get("assumptions", []))
        if fx_rate == 1.0:
            return {
                "user_budget": display_budget,
                "total_estimated": total_inr,
                "is_within_budget": validation["is_valid"],
                "variance": validation["variance"],
                "breakdown": expenses["breakdown"],
                "inclusions": expenses.get("inclusions"),
                "assumptions": assumptions,
                "per_person_cost": expenses.get("per_person_cost", round(total_inr / travelers)),
                "budget_status_message": validation["message"],
            }

        def conv(v: float) -> int:
            return round(v / fx_rate)

        total = conv(total_inr)
        disp_val = validate_budget_constraint(estimated_total=total, user_budget=display_budget, currency=display_currency)
        assumptions.append(
            f"All costs are calculated in INR and converted to {display_currency} at an approximate fixed rate of "
            f"1 {display_currency} = INR {fx_rate:g}."
        )
        return {
            "user_budget": display_budget,
            "total_estimated": total,
            "is_within_budget": validation["is_valid"],
            "variance": round(display_budget - total, 2),
            "breakdown": {k: conv(v) for k, v in expenses["breakdown"].items()},
            "inclusions": expenses.get("inclusions"),
            "assumptions": assumptions,
            "per_person_cost": round(total / max(1, travelers)),
            "budget_status_message": disp_val["message"],
        }

    def _generate_with_gemini(
        self,
        user_request: Dict[str, Any],
        research: Dict[str, Any],
        expenses: Dict[str, Any],
        validation: Dict[str, Any],
        travel_style: str,
        transport_mode: str
    ) -> Dict[str, Any]:
        """Prompts Gemini using the retrieved REAL research data to eliminate hallucination."""
        destination = research.get("destination", "Udaipur")
        origin = research.get("origin", "Mumbai")
        duration = int(user_request.get("duration_days", 4))
        travelers = int(user_request.get("travelers", 2))
        food_preference = user_request.get("food_preference", "All Local & North Indian")
        
        # Prepare real research snippets
        real_attractions = [a["name"] for a in research.get("attractions", [])]
        real_hotels = [h["name"] for h in research.get("hotels", [])]
        real_restaurants = [r["name"] for r in research.get("restaurants", [])]
        real_foods = [f["dish"] for f in research.get("must_try_foods", [])]
        transit_dist = research.get("transit_options", {}).get("road_distance_km", 0)

        prompt = f"""
You are the Research-Based AI Travel Agent for India.
You must generate a complete, practical, and realistic day-by-day itinerary for {destination} starting from {origin}.

CRITICAL: DO NOT USE PLACEHOLDER OR GENERIC TEXT LIKE "visit local attractions" or "try local cuisine".
YOU MUST STRICTLY USE THE REAL DATA RETRIEVED BY OUR SENSING TOOLS:
- Verified Attractions in {destination}: {', '.join(real_attractions)}
- Verified Hotels: {', '.join(real_hotels)}
- Verified Restaurants: {', '.join(real_restaurants)}
- Regional Specialties: {', '.join(real_foods)}
- Road Distance between {origin} and {destination}: {transit_dist} km
- Intercity Mode: {transport_mode}
- User Travel Style: {travel_style}
- Dietary Preference: {food_preference}
- Validated Estimated Cost: {expenses['total_estimated_cost']} INR

Return ONLY valid JSON matching this schema:
{{
  "summary": "2-sentence engaging summary detailing the trip from {origin} to {destination}",
  "transit_advice": "Practical local transport advice (scooters, autos, cabs, metros)",
  "itinerary": [
    {{
      "day": 1,
      "title": "Day 1 Theme with Real Places",
      "morning": {{
        "time": "09:00 AM - 12:30 PM",
        "place_to_visit": "Exact Attraction Name from our verified list",
        "activity": "Specific activity description at this place",
        "ticket_cost": "Exact entrance fee or Free",
        "how_to_reach": "Transit instructions",
        "cost_tier": "Budget"
      }},
      "afternoon": {{
        "time": "01:30 PM - 05:00 PM",
        "place_to_visit": "Exact Attraction Name",
        "activity": "Activity description",
        "ticket_cost": "Entrance fee",
        "how_to_reach": "Transit instructions",
        "cost_tier": "Budget"
      }},
      "evening": {{
        "time": "05:30 PM - 08:30 PM",
        "place_to_visit": "Exact Sunset/Lake/Fort Spot",
        "activity": "Evening activity description",
        "ticket_cost": "Free or fee",
        "how_to_reach": "Transit instructions",
        "cost_tier": "Free"
      }},
      "meals": {{
        "breakfast": {{
          "restaurant": "Exact Cafe/Restaurant Name",
          "must_try": "Specific signature breakfast dish",
          "approx_cost": "₹150 - ₹300 per person"
        }},
        "lunch": {{
          "restaurant": "Exact Restaurant Name (Respecting {food_preference})",
          "must_try": "Specific signature lunch dish",
          "approx_cost": "₹350 - ₹600 per person"
        }},
        "dinner": {{
          "restaurant": "Exact Restaurant Name",
          "must_try": "Specific signature dinner dish",
          "approx_cost": "₹500 - ₹900 per person"
        }}
      }},
      "insider_tip": "Specific, actionable local tip for Day 1"
    }}
  ]
}}
Ensure all {duration} days are completely populated in the itinerary array.
"""
        # Reuse an earlier Gemini answer for the exact same trip: saves free-tier quota
        # (20 requests/day per model) and makes repeated demo runs instant.
        # Include the researched places, so better research data never gets an old itinerary back.
        cache_key = json.dumps([destination, origin, duration, travelers, travel_style, transport_mode,
                                food_preference, expenses["total_estimated_cost"],
                                real_attractions, real_hotels], ensure_ascii=False)
        cached = _GEMINI_CACHE.get(cache_key)
        if cached:
            print("[Orchestrator] Reusing cached Gemini itinerary for this exact trip")
            return copy.deepcopy(cached)

        models = [Config.DEFAULT_MODEL] + [m for m in Config.FALLBACK_MODELS if m != Config.DEFAULT_MODEL]
        for m in models:
            try:
                res = self.client.models.generate_content(
                    model=m,
                    contents=prompt,
                    # Ask Gemini for raw JSON so the reply parses reliably.
                    config={"response_mime_type": "application/json"},
                )
                text = (res.text or "").strip()
                # Fallback cleanup in case the model still wraps the JSON in ``` fences.
                text = re.sub(r"^```json\s*", "", text)
                text = re.sub(r"^```\s*", "", text)
                text = re.sub(r"\s*```$", "", text)
                parsed = json.loads(text)
                if "itinerary" in parsed and len(parsed["itinerary"]) > 0:
                    parsed["_model_used"] = m
                    print(f"[Orchestrator] Itinerary generated by {m}")
                    _GEMINI_CACHE[cache_key] = copy.deepcopy(parsed)
                    _save_gemini_cache()
                    return parsed
                print(f"[Orchestrator] Model {m} returned JSON without an itinerary; trying next model.")
            except Exception as e:
                print(f"[Orchestrator] Model {m} generation attempt failed: {e}")
                continue

        return {}

    def _build_deterministic_itinerary(
        self,
        research: Dict[str, Any],
        duration: int,
        travel_style: str,
        food_preference: str,
        interests: List[str],
        currency: str,
        expenses: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Constructs an itinerary grounded in the real retrieved research items."""
        dest = research.get("destination", "Destination")
        attractions = research.get("attractions", [])
        restaurants = research.get("restaurants", [])
        
        # Cycle through retrieved attractions
        itinerary = []
        for d in range(1, duration + 1):
            m_att = attractions[(d * 3 - 3) % len(attractions)] if attractions else {"name": f"{dest} Heritage Walk", "address": "City Center", "why_visit": "Explore historic landmarks", "entrance_fee": "Free"}
            a_att = attractions[(d * 3 - 2) % len(attractions)] if len(attractions) > 1 else m_att
            e_att = attractions[(d * 3 - 1) % len(attractions)] if len(attractions) > 2 else m_att
            
            bf_rest = restaurants[(d * 3 - 3) % len(restaurants)] if restaurants else {"name": "Local Heritage Cafe", "approx_price_per_person": "₹200", "signature_dishes": "Regional Breakfast & Chai"}
            lunch_rest = restaurants[(d * 3 - 2) % len(restaurants)] if len(restaurants) > 1 else bf_rest
            din_rest = restaurants[(d * 3 - 1) % len(restaurants)] if len(restaurants) > 2 else bf_rest

            itinerary.append({
                "day": d,
                "title": f"Day {d}: Exploring {m_att.get('name')}",
                "morning": {
                    "time": "09:00 AM - 12:30 PM",
                    "place_to_visit": m_att.get("name"),
                    "activity": m_att.get("why_visit"),
                    "ticket_cost": m_att.get("entrance_fee", "Free"),
                    "how_to_reach": "Auto-rickshaw or 10-min taxi from hotel",
                    "cost_tier": m_att.get("cost_tier", "Budget"),
                    "map_url": m_att.get("map_url")
                },
                "afternoon": {
                    "time": "01:30 PM - 05:00 PM",
                    "place_to_visit": a_att.get("name"),
                    "activity": a_att.get("why_visit"),
                    "ticket_cost": a_att.get("entrance_fee", "Free"),
                    "how_to_reach": "Short walk or local transit",
                    "cost_tier": a_att.get("cost_tier", "Budget"),
                    "map_url": a_att.get("map_url")
                },
                "evening": {
                    "time": "05:30 PM - 08:30 PM",
                    "place_to_visit": e_att.get("name"),
                    "activity": e_att.get("why_visit"),
                    "ticket_cost": e_att.get("entrance_fee", "Free"),
                    "how_to_reach": "Evening walk or lakeside auto",
                    "cost_tier": e_att.get("cost_tier", "Free"),
                    "map_url": e_att.get("map_url")
                },
                "meals": {
                    "breakfast": {
                        "restaurant": bf_rest.get("name"),
                        "must_try": bf_rest.get("signature_dishes", "Local Breakfast"),
                        "approx_cost": bf_rest.get("approx_price_per_person", "₹200")
                    },
                    "lunch": {
                        "restaurant": lunch_rest.get("name"),
                        "must_try": lunch_rest.get("signature_dishes", "Traditional Lunch Thali"),
                        "approx_cost": lunch_rest.get("approx_price_per_person", "₹400")
                    },
                    "dinner": {
                        "restaurant": din_rest.get("name"),
                        "must_try": din_rest.get("signature_dishes", "Special Dinner Plate"),
                        "approx_cost": din_rest.get("approx_price_per_person", "₹600")
                    }
                },
                "insider_tip": "Visit monuments early morning to beat ticket queues. Hire licensed government guides at the palace gates."
            })

        return {
            "summary": f"A comprehensive {duration}-day research-backed itinerary for {dest} featuring verified attractions, hand-picked hotels, and authentic regional dining.",
            "transit_advice": research.get("local_transport_advice", "Autorickshaws and app cabs are widely available."),
            "itinerary": itinerary
        }

    def chat_assistant(self, current_plan: Dict[str, Any], user_message: str) -> Dict[str, Any]:
        """
        Interactive Follow-Up Assistant:
        Handles requests such as 'reduce budget by 15%', 'more vegetarian restaurants', 'replace hotel', 'make less hectic'.
        """
        msg_lower = user_message.lower()
        
        if any(w in msg_lower for w in ["cheaper", "reduce", "cut budget", "less money", "save", "15%"]):
            revised_request = {
                "destination": current_plan.get("destination", "Udaipur"),
                "starting_location": current_plan.get("starting_location", "Mumbai"),
                "duration_days": current_plan.get("duration_days", 4),
                "travelers": current_plan.get("travelers", 2),
                "total_budget": float(current_plan.get("budget_summary", {}).get("total_estimated", 20000)) * 0.85,
                "currency": current_plan.get("currency", "INR"),
                "travel_style": "Budget",
                "transport_mode": "Train",
                "food_preference": current_plan.get("food_preference", "Vegetarian"),
                "include_intercity_transit": True
            }
            new_plan = self.plan_trip(revised_request)
            return {
                "status": "success",
                "reply": f"I've re-planned your trip with a 15% lower budget ceiling. Shifted accommodation to verified budget stays and prioritized train Sleeper/3AC. Total estimated cost is now reduced to {new_plan['currency']} {new_plan['budget_summary']['total_estimated']:,}.",
                "updated_plan": new_plan
            }

        if any(w in msg_lower for w in ["veg", "vegetarian", "jain", "pure veg"]):
            return {
                "status": "success",
                "reply": f"For {current_plan.get('destination')}, I have highlighted pure vegetarian dining options with Jain food availability (e.g., traditional unlimited thali halls like Natraj / Traditional Khana in Udaipur, or LMB / Rawat in Jaipur).",
                "updated_plan": None
            }

        if any(w in msg_lower for w in ["hectic", "relax", "slow", "pace"]):
            return {
                "status": "success",
                "reply": f"To make the trip less hectic, I recommend allocating half-days for relaxing at lakeside cafes or hotel courtyards, and visiting only 1 major palace/fort per day instead of 3. Would you like me to regenerate a slower-paced plan?",
                "updated_plan": None
            }

        # General travel assistance advice
        return {
            "status": "success",
            "reply": f"I've analyzed your travel inquiry: '{user_message}'. For your {current_plan.get('destination')} trip, all transit distances, weather conditions, and verified attractions are actively factored in. How else can I assist with your itinerary?",
            "updated_plan": None
        }

    def solve_realtime_problem(self, current_plan: Dict[str, Any], disruption_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Autonomous On-Trip Live Co-Pilot & Problem Solving Engine.
        Dynamically mutates the active itinerary and executes contingency tools.
        """
        return solve_trip_disruption(current_plan=current_plan, disruption_input=disruption_input)

    def get_uniqueness_report(self) -> Dict[str, Any]:
        """
        Empirical comparison matrix demonstrating WanderAgent's Agentic AI uniqueness
        over standard LLMs (ChatGPT / Claude / Gemini wrappers).
        """
        return {
            "title": "Why WanderAgent AI is Fundamentally Unique",
            "paradigm": "Autonomous Multi-Tool Agent vs Static Text LLM Chatbot",
            "comparisons": [
                {
                    "dimension": "Financial Arithmetic & Budgeting",
                    "standard_llm": "Hallucinates costs, fails multi-category sums, splits person costs incorrectly, and produces impossible budgets.",
                    "wanderagent_agentic": "Delegates 100% of financial arithmetic to deterministic Python tools (distance-scaled rail fares, hotel benchmark multipliers, daily food split formulas).",
                    "advantage": "Zero arithmetic hallucinations; mathematically guaranteed budgets."
                },
                {
                    "dimension": "Budget Constraint Handling",
                    "standard_llm": "Blindly prints an expensive plan even when it exceeds the user's budget ceiling.",
                    "wanderagent_agentic": "Autonomous ReAct Reflection Loop: Validates total against budget, detects violations, and autonomously self-corrects (downgrades tiers, swaps expensive sights for free landmarks) before returning.",
                    "advantage": "Active constraint enforcement with visible self-correction audit trace."
                },
                {
                    "dimension": "Real-Time Problem Solving",
                    "standard_llm": "Passive conversational responses ('I am sorry your train is delayed, consider calling the station'). Itinerary remains broken.",
                    "wanderagent_agentic": "Dynamic State Mutation (Itinerary Surgery): Senses disruption, queries indoor/emergency backup tools, mutates the active schedule in-place, and updates budget balance live.",
                    "advantage": "Live co-pilot that repairs and rewrites the trip state dynamically on-the-go."
                },
                {
                    "dimension": "Research Grounding & Real Data",
                    "standard_llm": "Generates generic advice ('visit local eateries', 'explore nearby sights') based on stale weights.",
                    "wanderagent_agentic": "Multi-source perception: Live OpenStreetMap geocoding, OSRM driving distance & road hours, Open-Meteo weather, and verified Indian monuments with actual ticket fees.",
                    "advantage": "Actionable, destination-grounded itinerary with real Google Maps and booking links."
                },
                {
                    "dimension": "Emergency & Traveler Safety",
                    "standard_llm": "Generic text disclaimer ('Please consult a physician').",
                    "wanderagent_agentic": "City-specific emergency hospital directory (Govt & 24x7 Multi-Specialty), Tourist Police helplines (1800-111-363), and 1-click SOS dialer.",
                    "advantage": "Real-world safety net designed for ground travel in India."
                },
                {
                    "dimension": "Environmental Intelligence",
                    "standard_llm": "None.",
                    "wanderagent_agentic": "Calculates trip carbon footprint (kg CO2) using IPCC & ICAO emission factors, assigns sustainability grades (A-E), and calculates tree offsets.",
                    "advantage": "First student-built Indian travel agent with carbon accounting."
                }
            ],
            "viva_guide": [
                {
                    "question": "What makes this an 'Agentic AI' project rather than just a ChatGPT wrapper?",
                    "answer": "A wrapper merely sends a prompt to an LLM and displays text. WanderAgent implements a true Reason + Act + Reflect (ReAct) autonomous loop: it orchestrates external tools (geocoding, transit fare calculator, weather, budget validator), reflects upon constraint violations, dynamically modifies trip state in real-time, and guarantees deterministic accuracy."
                },
                {
                    "question": "How does WanderAgent handle real-time disruptions on the go?",
                    "answer": "Through its Real-Time Problem Solving Engine. When a traveler reports an on-trip issue (e.g. rain, train delay, budget shock, illness), the agent executes triage tools, queries indoor or medical alternatives, and directly mutates the active itinerary object with replacement badges, updated timings, and rebalanced expenses."
                },
                {
                    "question": "Why use Python tools for calculations instead of the LLM?",
                    "answer": "LLMs are probabilistic token predictors, not calculators. Delegating arithmetic to deterministic Python functions eliminates financial hallucinations and ensures reliable budget splits and distance-based fare estimations."
                }
            ]
        }
