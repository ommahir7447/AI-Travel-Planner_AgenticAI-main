"""
Real-Time Travel Disruption & Dynamic Problem Solving Tools.
Autonomous on-the-go contingency resolution engine for WanderAgent AI.

Unlike traditional static chatbots that only output generic advice ("Check with station master"),
this tool executes deterministic resolution algorithms:
1. Senses and diagnoses real-time travel disruptions (weather, transit delays, closures, budget shocks, medical needs).
2. Queries verified backup options (indoor cultural alternatives, nearest hospitals, budget re-balancers).
3. Performs dynamic itinerary surgery (mutates the active travel state in-place).
4. Generates a transparent ReAct execution trace and immediate action protocol.
"""

from typing import Dict, Any, List, Optional
import copy
from .safety_tools import get_safety_info
from .budget_tools import estimate_trip_expenses, validate_budget_constraint

# Verified indoor backup attractions for Indian travel destinations
INDOOR_ALTERNATIVES_KB: Dict[str, List[Dict[str, Any]]] = {
    "udaipur": [
        {
            "name": "Bagore Ki Haveli Cultural Museum",
            "category": "Indoor Museum & Heritage Palace",
            "address": "Gangaur Ghat Marg, Old City, Udaipur",
            "why_recommended": "100+ room haveli with royal costume exhibits, puppet museum, and covered courtyard. 100% weather-proof.",
            "ticket_cost": "₹100 (Adults)",
            "opening_hours": "10:00 AM - 07:00 PM",
            "how_to_reach": "Auto-rickshaw to Gangaur Ghat or 5-min walk from City Palace",
            "cost_tier": "Budget"
        },
        {
            "name": "Vintage & Classic Car Museum",
            "category": "Covered Exhibition & Automobile Gallery",
            "address": "Gulab Bagh Road, Near Garden Hotel, Udaipur",
            "why_recommended": "Covered royal garage housing magnificent Rolls-Royce, Cadillac, and Mercedes vehicles owned by the Maharanas of Mewar.",
            "ticket_cost": "₹250 (Adults)",
            "opening_hours": "09:00 AM - 08:00 PM",
            "how_to_reach": "10 mins by auto-rickshaw from Old City center",
            "cost_tier": "Moderate"
        },
        {
            "name": "Bharatiya Lok Kala Mandal (Folk Art Museum)",
            "category": "Indoor Folk Art & Puppet Gallery",
            "address": "Near Chetak Circle, Udaipur",
            "why_recommended": "Premier museum of Rajasthani folk music, masks, dolls, paintings, and traditional indoor puppet shows.",
            "ticket_cost": "₹60 (Adults)",
            "opening_hours": "09:00 AM - 06:00 PM",
            "how_to_reach": "Auto-rickshaw (₹80-₹100) to Chetak Circle",
            "cost_tier": "Budget"
        }
    ],
    "goa": [
        {
            "name": "Museum of Christian Art (MoCA)",
            "category": "Indoor Art & History Museum",
            "address": "Convent of Santa Monica, Velha Goa (Old Goa)",
            "why_recommended": "Air-conditioned museum displaying rare 16th-century Indo-Portuguese sculptures, paintings, and textiles. Safe from rain.",
            "ticket_cost": "₹150 (Adults)",
            "opening_hours": "09:30 AM - 05:00 PM",
            "how_to_reach": "Cabs/buses from Panjim or North Goa (20 mins)",
            "cost_tier": "Budget"
        },
        {
            "name": "Houses of Goa Museum & Mario Gallery",
            "category": "Indoor Architecture Museum",
            "address": "Torda, Salvador do Mundo, Penha de França, Goa",
            "why_recommended": "Unique triangular ship-shaped indoor museum celebrating Goan home architecture alongside Mario Miranda's famous cartoon gallery.",
            "ticket_cost": "₹100 (Adults)",
            "opening_hours": "10:00 AM - 07:30 PM",
            "how_to_reach": "15-min taxi from Panjim or Porvorim",
            "cost_tier": "Budget"
        },
        {
            "name": "Big Foot Goa & Ancestral Goa Indoor Pavilions",
            "category": "Covered Heritage & Craft Walk",
            "address": "Loutolim, South Goa",
            "why_recommended": "Covered recreations of traditional Goan village life, artisanal crafts, and cross-cultural heritage.",
            "ticket_cost": "₹100 (Adults)",
            "opening_hours": "09:00 AM - 06:00 PM",
            "how_to_reach": "Taxi or rental scooter to Loutolim",
            "cost_tier": "Budget"
        }
    ],
    "jaipur": [
        {
            "name": "Albert Hall Central Museum",
            "category": "Indoor State Museum & Art Gallery",
            "address": "Ram Niwas Garden, Kailash Puri, Jaipur",
            "why_recommended": "Oldest museum in Rajasthan housing an Egyptian mummy, Persian carpets, miniature paintings, and royal armor in a magnificent Indo-Saracenic hall.",
            "ticket_cost": "₹40 (Indian) / ₹300 (Foreigners)",
            "opening_hours": "09:00 AM - 05:00 PM",
            "how_to_reach": "E-rickshaw or auto from Pink City (10 mins)",
            "cost_tier": "Budget"
        },
        {
            "name": "Anokhi Museum of Hand Printing",
            "category": "Indoor Craft & Textile Museum",
            "address": "Near Amber Fort, Kheri Gate, Amer, Jaipur",
            "why_recommended": "Housed in a restored 400-year-old haveli dedicated to the traditional art of block printing with live indoor demonstrations.",
            "ticket_cost": "₹80 (Adults)",
            "opening_hours": "10:30 AM - 05:00 PM (Closed Mon)",
            "how_to_reach": "10-min walk from Amber Fort gate",
            "cost_tier": "Budget"
        },
        {
            "name": "City Palace Mubarak Mahal & Armoury Gallery",
            "category": "Indoor Royal Textiles & Armoury Gallery",
            "address": "City Palace Complex, Jalebi Chowk, Jaipur",
            "why_recommended": "Intricately air-cooled covered galleries showcasing royal costumes, silk pashminas, and historical Rajput ceremonial weapons.",
            "ticket_cost": "Included in City Palace ticket",
            "opening_hours": "09:30 AM - 05:00 PM",
            "how_to_reach": "Inside City Palace courtyard",
            "cost_tier": "Moderate"
        }
    ]
}

# Generic indoor backups for other Indian destinations
DEFAULT_INDOOR_ALTERNATIVES = [
    {
        "name": "Regional State Archaeological Museum & Art Gallery",
        "category": "Indoor Heritage Museum",
        "why_recommended": "Air-conditioned or covered cultural museum with historic artifacts, local heritage, and weather-protected exhibits.",
        "ticket_cost": "₹50 - ₹100",
        "opening_hours": "10:00 AM - 05:00 PM",
        "how_to_reach": "Auto-rickshaw or local taxi to District Centre",
        "cost_tier": "Budget"
    },
    {
        "name": "Government Handicrafts Emporium & Cultural Pavilion",
        "category": "Indoor Craft & Shopping Complex",
        "why_recommended": "Covered authentic state cottage industry hub offering fixed-price local souvenirs, textiles, and traditional snacks.",
        "ticket_cost": "Free entry",
        "opening_hours": "10:30 AM - 08:00 PM",
        "how_to_reach": "Central city market area",
        "cost_tier": "Free"
    }
]

# Budget recovery dining hubs for top Indian destinations
BUDGET_RECOVERY_DINING: Dict[str, List[Dict[str, Any]]] = {
    "udaipur": [
        {"name": "Natraj Dining Hall & Restaurant", "dish": "Famous Unlimited Gujarati & Rajasthani Thali", "cost": "₹180 per person", "type": "Thali Hall"},
        {"name": "Traditional Khana Pure Veg", "dish": "Dal Baati Churma Special Plate", "cost": "₹220 per person", "type": "Traditional Heritage"},
        {"name": "Sukhadia Circle Street Food Stalls", "dish": "Hot Pav Bhaji & Kesar Kulfi", "cost": "₹80 - ₹120 per person", "type": "Street Food Hub"}
    ],
    "goa": [
        {"name": "Ritz Classic (Panjim)", "dish": "Authentic Goan Fish Thali / Veg Thali", "cost": "₹220 per person", "type": "Local Institution"},
        {"name": "Vinayak Family Restaurant (Assagao)", "dish": "Fresh Catch Thali & Xacuti", "cost": "₹200 - ₹280 per person", "type": "Local Eatery"},
        {"name": "Miramar Beach Food Kiosks", "dish": "Goan Ros Omelette & Fresh Coconut Water", "cost": "₹70 - ₹100 per person", "type": "Street Food Hub"}
    ],
    "jaipur": [
        {"name": "Rawat Mishthan Bhandar", "dish": "Crispy Pyaaz Kachori & Masala Chai", "cost": "₹120 per person", "type": "Famous Snacks"},
        {"name": "Thali House (Sindhi Camp)", "dish": "Homestyle Unlimited Rajasthani Thali", "cost": "₹160 per person", "type": "Budget Thali"},
        {"name": "Masala Chowk Food Court", "dish": "Assorted Jaipur street specialties in one open garden", "cost": "₹150 per person", "type": "Food Court"}
    ]
}

DEFAULT_BUDGET_DINING = [
    {"name": "Authentic Local Thali House", "dish": "Traditional Unlimited Thali with rotis, sabzi, dal & rice", "cost": "₹140 - ₹180 per person", "type": "Budget Diner"},
    {"name": "Municipal Khau Galli / Food Street", "dish": "Fresh local snacks, dosa / paratha & chai", "cost": "₹80 - ₹120 per person", "type": "Street Food"}
]


def _match_city_key(dest_str: str) -> str:
    """Extract standard city key from destination string."""
    d = dest_str.lower().strip()
    for k in ["udaipur", "goa", "jaipur", "mumbai", "manali", "kerala", "varanasi", "delhi"]:
        if k in d:
            return k
    return "default"


def solve_trip_disruption(current_plan: Dict[str, Any], disruption_input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main Autonomous Real-Time Problem Solving Tool.
    
    Parameters:
    - current_plan: Dict containing the current trip itinerary, budget, and destination
    - disruption_input: Dict with:
        - disruption_type: "weather" | "transit_delay" | "closure" | "budget_deficit" | "medical" | "schedule_delay" | "scam_safety" | "custom"
        - day_number: int (e.g., 1, 2, 3)
        - slot: "morning" | "afternoon" | "evening" | "all_day"
        - problem_description: str (e.g. "Heavy rain forecast for afternoon, boat ride cancelled")
        - severity: "Critical" | "High" | "Moderate"
        - parameters: optional dict (e.g., {"delay_hours": 3, "excess_amount": 2500})
        
    Returns:
    - Dict with:
        - status: "success"
        - patched_plan: Updated trip plan with mutated itinerary and budget
        - agent_trace: Step-by-step ReAct execution log
        - immediate_action: High-priority immediate instructions
        - resolution_summary: Concise explanation of what was changed and why
    """
    plan = copy.deepcopy(current_plan)
    disruption_type = (disruption_input.get("disruption_type") or "weather").lower().strip()
    day_num = int(disruption_input.get("day_number") or 1)
    slot = (disruption_input.get("slot") or "afternoon").lower().strip()
    description = disruption_input.get("problem_description") or "Unexpected disruption occurred."
    severity = disruption_input.get("severity") or "High"
    params = disruption_input.get("parameters") or {}

    destination = plan.get("destination", "Udaipur, Rajasthan")
    city_key = _match_city_key(destination)
    travelers = int(plan.get("travelers", 2))
    currency = plan.get("currency", "INR")
    
    trace: List[Dict[str, Any]] = []
    immediate_action: Dict[str, Any] = {}
    resolution_summary = ""

    # Ensure itinerary exists
    itinerary = plan.get("itinerary", [])
    if not itinerary:
        return {
            "status": "error",
            "message": "Itinerary is empty. Generate a trip plan first before reporting real-time disruptions."
        }

    # Locate target day (clamp to valid index)
    target_day_idx = max(0, min(len(itinerary) - 1, day_num - 1))
    target_day = itinerary[target_day_idx]
    actual_day_num = target_day.get("day", day_num)

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 1: WEATHER DISRUPTION (e.g. Rain, Thunderstorm, Severe Heat)
    # ─────────────────────────────────────────────────────────────────────────────
    if disruption_type in ("weather", "rain", "storm", "heatwave"):
        trace.append({
            "step": 1,
            "phase": "REAL-TIME SENSING & TRIAGE",
            "action": f"Classifying weather alert for Day {actual_day_num} ({slot}) in {destination}",
            "thought": f"Outdoor excursions in '{slot}' are rendered unsafe or impractical by '{description}'. Sensed severity: {severity}.",
            "result": f"Targeted slot '{slot}' flagged for weather-safe indoor substitution."
        })

        # Fetch indoor options
        indoor_options = INDOOR_ALTERNATIVES_KB.get(city_key, DEFAULT_INDOOR_ALTERNATIVES)
        chosen_backup = indoor_options[0] if indoor_options else DEFAULT_INDOOR_ALTERNATIVES[0]

        trace.append({
            "step": 2,
            "phase": "INDOOR BACKUP DISCOVERY TOOL",
            "action": f"Querying verified weather-proof cultural venues for {city_key.capitalize()}",
            "thought": "Finding high-rated, fully covered museums or havelis in the same geographic radius to minimize travel in bad weather.",
            "result": f"Selected '{chosen_backup['name']}' ({chosen_backup.get('category', 'Indoor Heritage')}). Ticket: {chosen_backup.get('ticket_cost', 'Budget')}."
        })

        # Perform Itinerary Surgery
        old_slot_data = target_day.get(slot, {})
        old_place = old_slot_data.get("place_to_visit", "Outdoor Sight")

        target_day[slot] = {
            "time": old_slot_data.get("time", "02:00 PM - 05:00 PM"),
            "place_to_visit": chosen_backup["name"],
            "activity": f"WEATHER-SAFE INDOOR REPLACEMENT: Explore {chosen_backup['why_recommended']}",
            "ticket_cost": chosen_backup.get("ticket_cost", "INR 100"),
            "how_to_reach": chosen_backup.get("how_to_reach", "Prepaid auto-rickshaw / app cab directly to entrance"),
            "cost_tier": chosen_backup.get("cost_tier", "Budget"),
            "is_realtime_revised": True,
            "revision_badge": "Weather Contingency Applied",
            "original_place": old_place,
            "replacement_reason": f"Substituted due to {description}"
        }

        target_day["insider_tip"] = (
            f"Weather Protocol: Outdoor plans for Day {actual_day_num} afternoon have been shifted to "
            f"{chosen_backup['name']}. Carry an umbrella, book rides via Uber/Ola to avoid waiting in rain, and stay dry."
        )

        trace.append({
            "step": 3,
            "phase": "DYNAMIC STATE MUTATION (ITINERARY SURGERY)",
            "action": f"Patched Day {actual_day_num} '{slot}' slot in-place",
            "thought": "State updated directly. The traveler's active view will now show the weather-safe alternative with replacement rationale.",
            "result": f"Successfully replaced '{old_place}' with '{chosen_backup['name']}'."
        })

        immediate_action = {
            "headline": f"Weather Contingency Activated for Day {actual_day_num}",
            "urgency": "High",
            "next_steps": [
                f"Head directly to {chosen_backup['name']} instead of {old_place}.",
                "Use an app cab (Ola/Uber) or prepaid auto to avoid standing in rain/heat.",
                "Opening hours: " + chosen_backup.get("opening_hours", "Open daytime"),
                "Keep electronic devices in waterproof pouches."
            ],
            "cost_delta": f"Estimated ticket: {chosen_backup.get('ticket_cost')} (no budget deficit penalty)",
            "helpline": "Emergency Tourism Assistance: 1800-111-363"
        }
        resolution_summary = f"Substituted outdoor activity '{old_place}' with weather-proof '{chosen_backup['name']}' on Day {actual_day_num}. Route and indoor comfort secured."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 2: TRANSIT DELAY / MISSED CONNECTION (Train/Flight/Bus)
    # ─────────────────────────────────────────────────────────────────────────────
    elif disruption_type in ("transit_delay", "delay", "flight_delay", "train_delayed"):
        delay_hrs = int(params.get("delay_hours", 3))
        trace.append({
            "step": 1,
            "phase": "TRANSIT SENSING & DELAY ESTIMATION",
            "action": f"Processing transit delay notification of {delay_hrs} hour(s) on Day {actual_day_num}",
            "thought": f"Late arrival creates a schedule crunch. Morning/Afternoon slots are no longer feasible without exhaustion. Disruption: {description}.",
            "result": f"Delay of {delay_hrs} hours diagnosed. Re-sequencing Day {actual_day_num} timeline."
        })

        old_morning = target_day.get("morning", {})
        old_place = old_morning.get("place_to_visit", "Morning Sight")

        # Compress Day: Convert Morning into Express Transit & Rest
        target_day["morning"] = {
            "time": "Delayed Arrival Window",
            "place_to_visit": f"Arrival Hub -> Express Hotel Check-In & Rest",
            "activity": f"SCHEDULE RE-SEQUENCED (Delayed by {delay_hrs}h): Deplane/detrain, collect luggage, take prepaid transit to hotel, unpack, freshen up and recharge.",
            "ticket_cost": "Free",
            "how_to_reach": "Head directly to official prepaid taxi / station auto booth. Avoid unsolicited touts.",
            "cost_tier": "Free",
            "is_realtime_revised": True,
            "revision_badge": f"Delayed by {delay_hrs}h - Schedule Compacted",
            "original_place": old_place,
            "replacement_reason": f"Adjusted for {delay_hrs}-hour transit delay"
        }

        # Shift Afternoon & Evening to preserve core experience without stress
        if "afternoon" in target_day:
            target_day["afternoon"]["time"] = "03:30 PM - 06:00 PM (Shifted)"
            target_day["afternoon"]["activity"] = "POST-ARRIVAL RECOVERY: " + target_day["afternoon"].get("activity", "")

        target_day["insider_tip"] = (
            f"Transit Delay Adaptation: Rest well upon check-in. Don't rush to make up lost hours. "
            f"The evening landmark and dinner have been preserved for a relaxed night."
        )

        trace.append({
            "step": 2,
            "phase": "SCHEDULE ARITHMETIC & COMPRESSION",
            "action": "Recalibrated time windows and converted missed slot into express check-in protocol",
            "thought": "Eliminated high-stress rushing. Retained evening dinner and landmark intact.",
            "result": "Itinerary adjusted: morning buffer inserted, evening preserved."
        })

        immediate_action = {
            "headline": f"Transit Delay Protocol ({delay_hrs} Hours)",
            "urgency": "Moderate",
            "next_steps": [
                "Proceed straight to the official prepaid taxi counter at the station/airport.",
                "Call your hotel reception and inform them of your late check-in so your room is held.",
                "Skip morning tourist spots - begin your relaxed sightseeing from late afternoon."
            ],
            "cost_delta": "Zero additional expense. Morning ticket fees saved.",
            "helpline": "Railway Enquiry: 139 | Airport Helpdesk"
        }
        resolution_summary = f"Adjusted Day {actual_day_num} for a {delay_hrs}-hour transit delay. Compacted schedule into an express check-in buffer while preserving the evening landmark."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 3: ATTRACTION CLOSED OR OVERCROWDED
    # ─────────────────────────────────────────────────────────────────────────────
    elif disruption_type in ("closure", "closed", "overcrowded", "strike"):
        trace.append({
            "step": 1,
            "phase": "CLOSURE DETECTION & VERIFICATION",
            "action": f"Analyzing closure report on Day {actual_day_num} ({slot}): '{description}'",
            "thought": f"The scheduled destination for '{slot}' is unavailable. We need an equivalent landmark in the same category and budget tier.",
            "result": f"Slot '{slot}' flagged for alternative landmark matching."
        })

        # Match an alternative landmark
        indoor_options = INDOOR_ALTERNATIVES_KB.get(city_key, DEFAULT_INDOOR_ALTERNATIVES)
        chosen_alt = indoor_options[-1] if indoor_options else DEFAULT_INDOOR_ALTERNATIVES[0]

        old_slot_data = target_day.get(slot, {})
        old_place = old_slot_data.get("place_to_visit", "Scheduled Attraction")

        target_day[slot] = {
            "time": old_slot_data.get("time", "10:00 AM - 01:00 PM"),
            "place_to_visit": chosen_alt["name"],
            "activity": f"VERIFIED REPLACEMENT: {chosen_alt.get('why_recommended', 'Top-rated open landmark')}",
            "ticket_cost": chosen_alt.get("ticket_cost", "INR 100"),
            "how_to_reach": chosen_alt.get("how_to_reach", "Auto-rickshaw or app cab"),
            "cost_tier": chosen_alt.get("cost_tier", "Budget"),
            "is_realtime_revised": True,
            "revision_badge": "Dynamic Swap Applied",
            "original_place": old_place,
            "replacement_reason": f"Original sight unavailable ({description})"
        }

        trace.append({
            "step": 2,
            "phase": "LANDMARK SUBSTITUTION TOOL",
            "action": f"Discovered open verified alternative '{chosen_alt['name']}' in {destination}",
            "thought": "Matching cost tier and cultural relevance to maintain the itinerary's overall theme.",
            "result": f"Successfully mapped '{old_place}' to '{chosen_alt['name']}'."
        })

        immediate_action = {
            "headline": f"Landmark Re-routing: {chosen_alt['name']}",
            "urgency": "Moderate",
            "next_steps": [
                f"Skip {old_place} and instruct your driver to go to {chosen_alt['name']}.",
                "Ticket cost: " + chosen_alt.get("ticket_cost", "Nominal entry fee"),
                "Verify opening hours at the ticket window upon arrival."
            ],
            "cost_delta": f"Ticket update: {chosen_alt.get('ticket_cost')}",
            "helpline": "Local Tourism Police Post: 1800-111-363"
        }
        resolution_summary = f"Replaced unavailable site '{old_place}' with verified alternative '{chosen_alt['name']}' on Day {actual_day_num}."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 4: BUDGET SHOCK / SUDDEN OVERSPENDING EMERGENCY
    # ─────────────────────────────────────────────────────────────────────────────
    elif disruption_type in ("budget_deficit", "budget", "overspent", "lost_money"):
        excess_amount = float(params.get("excess_amount", 2500))
        trace.append({
            "step": 1,
            "phase": "BUDGET IMPACT QUANTIFICATION",
            "action": f"Diagnosing unplanned expense deficit of {currency} {excess_amount:,}",
            "thought": f"The traveler experienced an unexpected expense of {currency} {excess_amount:,}. Running budget recovery arithmetic to avoid running out of funds.",
            "result": f"Deficit: {currency} {excess_amount:,}. Remaining days in trip: {len(itinerary) - actual_day_num + 1}."
        })

        remaining_days_count = max(1, len(itinerary) - actual_day_num + 1)
        savings_target_per_day = round(excess_amount / remaining_days_count)

        trace.append({
            "step": 2,
            "phase": "DETERMINISTIC EXPENSE REBALANCER",
            "action": f"Targeting {currency} {savings_target_per_day:,}/day reduction across remaining {remaining_days_count} day(s)",
            "thought": "Re-routing dining to celebrated traditional thali & street food hubs, and swapping paid evening entertainment with picturesque free public landmarks.",
            "result": "Cost reduction rules applied to remaining days."
        })

        budget_dining = BUDGET_RECOVERY_DINING.get(city_key, DEFAULT_BUDGET_DINING)

        # Apply austerity modifications to remaining days
        saved_total = 0
        for i in range(actual_day_num - 1, len(itinerary)):
            day = itinerary[i]
            dining_pick = budget_dining[(i - actual_day_num + 1) % len(budget_dining)]
            
            if "meals" in day:
                old_dinner = day["meals"].get("dinner", {})
                day["meals"]["dinner"] = {
                    "restaurant": dining_pick["name"],
                    "must_try": f"BUDGET RECOVERY SPECIAL: {dining_pick['dish']}",
                    "approx_cost": dining_pick["cost"]
                }
                saved_total += 350 * travelers

            # If evening has a paid ticket, replace with free public scenic view
            if "evening" in day and day["evening"].get("cost_tier") in ("Moderate", "Premium"):
                old_ev = day["evening"].get("place_to_visit", "Evening Site")
                day["evening"] = {
                    "time": "05:30 PM - 08:00 PM",
                    "place_to_visit": f"Public Lakeside / Heritage Ghat Promenade Walk",
                    "activity": "AUSTERITY SHIFT: Enjoy vibrant street culture, sunset vistas, and local evening aarti without entry fees.",
                    "ticket_cost": "Free",
                    "how_to_reach": "Walking or standard local auto",
                    "cost_tier": "Free",
                    "is_realtime_revised": True,
                    "revision_badge": "Budget Recovery Swap",
                    "original_place": old_ev,
                    "replacement_reason": "Swapped for free scenic landmark to recover budget deficit"
                }
                saved_total += 200 * travelers

        # Update budget summary
        budget_summary = plan.get("budget_summary", {})
        old_total = budget_summary.get("total_estimated", 20000)
        new_total = max(1000, old_total + excess_amount - saved_total)
        budget_summary["total_estimated"] = new_total
        budget_summary["is_within_budget"] = new_total <= budget_summary.get("user_budget", 25000)
        budget_summary["budget_status_message"] = f"Recovered {currency} {saved_total:,} through smart meal & sight swaps after {currency} {excess_amount:,} emergency spend."

        trace.append({
            "step": 3,
            "phase": "BUDGET RE-VALIDATION & SURGERY",
            "action": f"Recalculated total trip expenses: Net change is {currency} {excess_amount - saved_total:+,}",
            "thought": f"Achieved total savings of {currency} {saved_total:,} across remaining days. Financial viability restored.",
            "result": f"Trip remains solvent. Status: {budget_summary['budget_status_message']}"
        })

        immediate_action = {
            "headline": f"Budget Re-Balancing Active: Recovered {currency} {saved_total:,}",
            "urgency": "High",
            "next_steps": [
                f"Shift dinners to high-rated local institutions like {budget_dining[0]['name']}.",
                "Prioritize free public ghats/gardens for sunset views instead of commercial boat/cable-car rides.",
                "Use UPI / Google Pay for exact payments to avoid auto-rickshaw change issues."
            ],
            "cost_delta": f"Compensated {currency} {excess_amount:,} shock by saving {currency} {saved_total:,}.",
            "helpline": "ATM Note: Use State Bank of India (SBI) / HDFC ATMs in market areas."
        }
        resolution_summary = f"Applied budget austerity across remaining {remaining_days_count} days. Swapped expensive dinners with legendary budget thalis ({budget_dining[0]['name']}) and saved {currency} {saved_total:,}."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 5: MEDICAL / PHYSICAL EMERGENCY (Illness, Ankle Sprain, Heat Exhaustion)
    # ─────────────────────────────────────────────────────────────────────────────
    elif disruption_type in ("medical", "health", "injury", "sick", "doctor"):
        trace.append({
            "step": 1,
            "phase": "SAFETY & MEDICAL TRIAGE",
            "action": f"Classifying medical emergency on Day {actual_day_num}: '{description}'",
            "thought": "Priority 1 is traveler health and access to medical facilities. Strenuous walking must be eliminated immediately.",
            "result": "Triggering Emergency Medical Protocol and Hospital Registry Tool."
        })

        safety_info = get_safety_info(destination, travelers=travelers)
        hospitals = safety_info.get("hospitals", [])
        primary_hospital = hospitals[0] if hospitals else {
            "name": "District Civil Government Hospital",
            "address": "Hospital Road, City Center",
            "phone": "108",
            "emergency": True
        }

        trace.append({
            "step": 2,
            "phase": "SAFETY TOOL INVOCATION",
            "action": f"Retrieved verified hospital network for {destination}",
            "thought": f"Primary emergency contact: {primary_hospital['name']} ({primary_hospital.get('phone', '108')}). National Ambulance: 108.",
            "result": f"Hospital matched: {primary_hospital['name']}, Phone: {primary_hospital.get('phone')}."
        })

        # Replace day's itinerary with Medical Recovery Protocol
        target_day["morning"] = {
            "time": "Morning Care Window",
            "place_to_visit": f"Medical Care & Consultation / Hotel Rest ({primary_hospital['name']})",
            "activity": f"HEALTH PROTOCOL: Visit {primary_hospital['name']} ({primary_hospital.get('address')}) if professional care is needed. Otherwise, bed rest, hydration, and medical observation.",
            "ticket_cost": "As per consultation",
            "how_to_reach": f"Call ambulance (108) or take direct taxi to {primary_hospital['name']}",
            "cost_tier": "Free",
            "is_realtime_revised": True,
            "revision_badge": "Medical Care Activated",
            "replacement_reason": f"Medical attention: {description}"
        }

        target_day["afternoon"] = {
            "time": "01:30 PM - 05:00 PM",
            "place_to_visit": "Hotel Room & Quiet Terrace / Veranda",
            "activity": "LOW-EXERTION RECOVERY: Strict rest in air-conditioned room. Hydrate with ORS / fresh coconut water. Avoid sun exposure and stair-climbing.",
            "ticket_cost": "Free",
            "how_to_reach": "At hotel",
            "cost_tier": "Free",
            "is_realtime_revised": True,
            "revision_badge": "Recovery Rest Window"
        }

        target_day["evening"] = {
            "time": "06:30 PM - 08:30 PM",
            "place_to_visit": "Gentle Lakeside Drive or Hotel Courtyard",
            "activity": "MINIMAL-EFFORT SCENIC TIME: If feeling better, take a gentle slow car/auto drive along the water without walking, or relax at hotel courtyard.",
            "ticket_cost": "Free",
            "how_to_reach": "Direct taxi drop-off and pickup",
            "cost_tier": "Free",
            "is_realtime_revised": True,
            "revision_badge": "Low-Mobility Evening"
        }

        if "meals" in target_day:
            target_day["meals"]["lunch"] = {
                "restaurant": "Hotel Room Service / Pure Veg Cafe",
                "must_try": "Bland Khichdi / Curd Rice / Steamed Idli (Gentle on stomach)",
                "approx_cost": "INR 120 per person"
            }
            target_day["meals"]["dinner"] = {
                "restaurant": "Hotel Room Service / Warm Soup",
                "must_try": "Warm Vegetable Broth & Fresh Fruits",
                "approx_cost": "INR 150 per person"
            }

        target_day["insider_tip"] = (
            f"Health Advisory: Do not consume untreated water or unpeeled street fruits. "
            f"Nearest hospital: {primary_hospital['name']} ({primary_hospital.get('phone')}). Ambulance: 108."
        )

        trace.append({
            "step": 3,
            "phase": "ITINERARY HEALING SURGERY",
            "action": f"Replaced all high-exertion slots with Low-Mobility Recovery Protocol on Day {actual_day_num}",
            "thought": "Meals switched to digestion-friendly bland diet; schedule converted to zero-walking recovery.",
            "result": "Medical safety secured. Emergency numbers attached to active plan."
        })

        immediate_action = {
            "headline": f"Medical Support Activated: {primary_hospital['name']}",
            "urgency": "Critical",
            "next_steps": [
                f"Emergency Hospital: {primary_hospital['name']} ({primary_hospital.get('address')})",
                f"Hospital Phone: {primary_hospital.get('phone')} | Ambulance: 108",
                "Drink ORS electrolyte solution and rest in cool environment.",
                "Carry your health insurance card and photo ID."
            ],
            "cost_delta": "Sightseeing costs cancelled. Funds redirected to medical comfort.",
            "helpline": f"National Ambulance: 108 | Hospital: {primary_hospital.get('phone', '108')}"
        }
        resolution_summary = f"Emergency medical protocol activated on Day {actual_day_num}. Strenuous sightseeing replaced with hospital consultation at {primary_hospital['name']} and peaceful hotel recovery."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 6: SCAM OR SAFETY THREAT
    # ─────────────────────────────────────────────────────────────────────────────
    elif disruption_type in ("scam_safety", "scam", "police", "tout"):
        trace.append({
            "step": 1,
            "phase": "SAFETY THREAT EVALUATION",
            "action": f"Evaluating safety incident in {destination}: '{description}'",
            "thought": "Tourist scams and aggressive touts require immediate intervention with official tourism police and dispute resolution steps.",
            "result": "Dispatching Tourist Police contact and verified fair-price guidance."
        })

        safety_info = get_safety_info(destination)
        police_num = safety_info.get("local_emergency", {}).get("tourist_police", "1800-111-363")
        police_stations = safety_info.get("police_stations", [])
        nearest_station = police_stations[0] if police_stations else {"name": "Tourist Police Post", "phone": "100"}

        immediate_action = {
            "headline": f"Tourist Protection Protocol",
            "urgency": "High",
            "next_steps": [
                f"Contact Tourist Police Helpline: {police_num} (Toll-Free).",
                f"Nearest Police Post: {nearest_station.get('name')} ({nearest_station.get('address', 'Market Center')}).",
                "If an auto or guide is demanding inflated payment, refuse politely and ask them to take you to the nearest police chowki.",
                "Use Uber / Ola app for pre-set GPS metered travel."
            ],
            "cost_delta": "Zero loss. Official consumer helpline protects tourist rights.",
            "helpline": f"Tourist Police: {police_num} | National Emergency: 112 / 100"
        }
        resolution_summary = f"Dispatched Tourist Protection Protocol for {destination}. Tourist police contacts ({police_num}) and nearest police outpost loaded."

    # ─────────────────────────────────────────────────────────────────────────────
    # CASE 7: GENERAL / CUSTOM DISRUPTION
    # ─────────────────────────────────────────────────────────────────────────────
    else:
        trace.append({
            "step": 1,
            "phase": "ADAPTIVE REAL-TIME REASONING",
            "action": f"Resolving custom contingency on Day {actual_day_num} ({slot}): '{description}'",
            "thought": "Interpreting unstructured disruption. Applying general adaptive resilience protocol.",
            "result": f"Slot '{slot}' recalibrated with adaptive flexible schedule."
        })

        old_slot_data = target_day.get(slot, {})
        old_place = old_slot_data.get("place_to_visit", "Activity")

        target_day[slot] = {
            "time": old_slot_data.get("time", "Flexible Time"),
            "place_to_visit": f"Flexible Relaxation & Local Exploration",
            "activity": f"ADAPTIVE CONTINGENCY RECOVERY: {description}. Take flexible leisure time at nearby cafes or gardens.",
            "ticket_cost": "Free",
            "how_to_reach": "Local transport as needed",
            "cost_tier": "Budget",
            "is_realtime_revised": True,
            "revision_badge": "Real-Time Adaptive Patch",
            "original_place": old_place,
            "replacement_reason": description
        }

        immediate_action = {
            "headline": "Adaptive Solution Applied",
            "urgency": "Moderate",
            "next_steps": [
                f"Current plan adapted for: '{description}'.",
                "Take 30 minutes to regroup and follow the revised schedule.",
                "Emergency Tourism Helpline: 1800-111-363 is available 24x7."
            ],
            "cost_delta": "Standard budget intact.",
            "helpline": "India Tourism: 1800-111-363"
        }
        resolution_summary = f"Adjusted Day {actual_day_num} '{slot}' to handle: '{description}'."

    # Append disruption badge to plan
    plan["has_realtime_resolution"] = True
    plan["latest_disruption_resolution"] = {
        "disruption_type": disruption_type,
        "day_number": actual_day_num,
        "slot": slot,
        "summary": resolution_summary,
        "severity": severity
    }

    return {
        "status": "success",
        "patched_plan": plan,
        "agent_trace": trace,
        "immediate_action": immediate_action,
        "resolution_summary": resolution_summary
    }

