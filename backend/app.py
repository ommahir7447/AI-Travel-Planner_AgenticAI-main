import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify
from flask_cors import CORS
from trek_notices import trek_notices
from config import Config
from agent.orchestrator import TravelAgentOrchestrator, LocationNotFoundError
import traceback
import re
from listings import CATALOG, lookup, location, listed_plan
from validation import validate_plan, count, label
from tools.trip_monitor import scan_trip
from tools.hidden_gems import list_gems, gems_near

app = Flask(__name__)
app.register_blueprint(trek_notices)
# Enable CORS for all routes so React can communicate seamlessly
CORS(app, resources={r"/api/*": {"origins": "*"}})

orchestrator = TravelAgentOrchestrator()
app.config["MAX_CONTENT_LENGTH"] = 512 * 1024


def bad_request(message):
    return jsonify(status="error", message=message), 400


@app.before_request
def check_body():
    if request.method != "POST":
        return
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return bad_request("Expected a JSON object.")
    if request.path in ("/api/chat-assistant", "/api/solve-problem", "/api/trip-mode/scan"):
        plan = data.get("current_plan")
        if not isinstance(plan, dict) or not isinstance(plan.get("destination"), str):
            return bad_request("Provide a current plan with its destination.")
        guide = lookup(plan["destination"])
        if plan.get("mode") == "listed" or (guide and guide["country"] != "India"):
            return bad_request("Use the listed guide to update this trip.")
        if request.path == "/api/chat-assistant" and not isinstance(data.get("message"), str):
            return bad_request("Provide a message.")
        days = plan.get("itinerary")
        if not isinstance(days, list) or not 1 <= len(days) <= 30 or not all(isinstance(d, dict) for d in days):
            return bad_request("Provide a valid itinerary.")
        for i, day in enumerate(days, 1):
            if day.get("day") != i or any(not isinstance(day.get(k), dict) for k in ("morning", "afternoon", "evening")):
                return bad_request("Incomplete itinerary.")
        try:
            count(plan.get("travelers"), "Travelers", 1)
            if request.path == "/api/trip-mode/scan" and "simulate" in data:
                sim = data["simulate"]
                if not isinstance(sim, dict) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(sim.get("time", ""))):
                    return bad_request("Enter the preview time as HH:MM.")
                count(sim.get("day"), "Day", 1, len(days))
            if request.path == "/api/solve-problem":
                count(data.get("day_number", 1), "Day", 1, len(days))
                if data.get("slot", "afternoon") not in ("morning", "afternoon", "evening"):
                    return bad_request("Invalid time slot.")
                label(data.get("disruption_type"), "disruption type")
                params = data.get("parameters", {})
                if not isinstance(params, dict):
                    return bad_request("Invalid parameters.")
                if "delay_hours" in params:
                    count(params["delay_hours"], "Delay", 1, 72)
            summary = plan.get("budget_summary")
            if not isinstance(summary, dict) or not isinstance(summary.get("breakdown"), dict):
                return bad_request("Missing trip budget.")
            for key in ("user_budget", "total_estimated"):
                if type(summary.get(key)) not in (int, float) or not 0 <= summary[key] <= 1e12:
                    return bad_request("Invalid trip budget.")
        except ValueError as e:
            return bad_request(str(e))


@app.errorhandler(413)
def too_large(_):
    return jsonify(status="error", message="Trip data too large."), 413


@app.get("/api/guides")
def guides():
    response = jsonify(CATALOG)
    response.cache_control.public = True
    response.cache_control.max_age = 3600
    response.add_etag()
    return response.make_conditional(request)


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint to verify backend status and LLM availability."""
    return jsonify({
        "status": "healthy",
        "service": "WanderAgent for India, Nepal and Bhutan",
        "llm_key_configured": orchestrator.has_api_key,
        "llm_model": Config.DEFAULT_MODEL if orchestrator.has_api_key else None,
        "mode": f"Live Gemini ({Config.DEFAULT_MODEL}) + Live Research Data Providers" if orchestrator.has_api_key else "Resilient Agentic Engine (No API key needed)"
    }), 200

@app.route("/api/destinations", methods=["GET"])
def get_destinations():
    """Provides premier Indian destination presets with state and taglines."""
    return jsonify({
        "popular": [
            *[{"name": f"{g['city']}, {g['country']}", "country": g["country"],
               "state": g["state"], "currency": "INR", "tag": g["theme"]}
              for g in CATALOG["guides"] if g["country"] != "India"],
            {"name": "Udaipur, Rajasthan", "state": "Rajasthan", "currency": "INR", "tag": "City of Lakes & Royal Palaces"},
            {"name": "Goa (North & South)", "state": "Goa", "currency": "INR", "tag": "Beaches, Portuguese Heritage & Shacks"},
            {"name": "Jaipur, Rajasthan", "state": "Rajasthan", "currency": "INR", "tag": "Historic Pink City, Forts & Bazaars"},
            {"name": "Mumbai, Maharashtra", "state": "Maharashtra", "currency": "INR", "tag": "Coastal Gateway, Art Deco & Cuisine"},
            {"name": "Kerala (Kochi & Munnar)", "state": "Kerala", "currency": "INR", "tag": "Tea Hills, Backwaters & Heritage"},
            {"name": "Manali, Himachal Pradesh", "state": "Himachal Pradesh", "currency": "INR", "tag": "Snow Peaks, Valleys & Adventure"},
            {"name": "Delhi, India", "state": "Delhi", "currency": "INR", "tag": "World Heritage monuments"},
            {"name": "Varanasi, Uttar Pradesh", "state": "Uttar Pradesh", "currency": "INR", "tag": "Ancient Ghats, Ganga Aarti & Spirituality"}
        ]
    }), 200

@app.route("/api/destinations/search", methods=["GET"])
def search_destinations():
    # Autocomplete is local. Free-form India geocoding happens on submit only.
    q = request.args.get("q", "").strip().casefold()
    matches = [dict(location(g), name=g["city"]) for g in CATALOG["guides"]
               if len(q) >= 2 and any(q in text.casefold() for text in
                                      [g["city"], g["country"], g["state"], *g["aliases"]])]
    return jsonify(results=matches)


@app.route("/api/transit-options", methods=["POST"])
def get_transit_options():
    """Evaluates intercity travel options between origin and destination."""
    try:
        data = request.get_json() or {}
        origin = label(data.get("origin", "Mumbai"), "origin")
        destination = label(data.get("destination", "Udaipur"), "destination")
        travelers = count(data.get("travelers", 2), "Travelers", 1)
        if any((lookup(city) or {}).get("country", "India") != "India" for city in (origin, destination)):
            return bad_request("Domestic estimates are unavailable for international routes. See /api/guides.")

        origin_geo = orchestrator.pm.geocoding.geocode(origin)
        dest_geo = orchestrator.pm.geocoding.geocode(destination)

        if not origin_geo or not dest_geo:
            return jsonify({"status": "error", "message": "Unable to resolve coordinates for origin or destination."}), 400

        result = orchestrator.pm.transit.calculate_intercity_options(
            origin_city=origin_geo["city"],
            dest_city=dest_geo["city"],
            origin_lat=origin_geo["lat"],
            origin_lon=origin_geo["lon"],
            dest_lat=dest_geo["lat"],
            dest_lon=dest_geo["lon"],
            travelers=travelers
        )
        return jsonify({"status": "success", "transit": result}), 200
    except ValueError as e:
        return bad_request(str(e))
    except Exception:
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Service unavailable. Please try again."}), 500

@app.route("/api/live-weather", methods=["GET"])
def get_live_weather():
    """Fetches a fresh current-conditions and near-term rain snapshot for a trip destination."""
    destination = request.args.get("destination", "").strip()
    if not destination:
        return jsonify({"status": "error", "message": "Destination is required."}), 400
    try:
        geo = orchestrator.pm.geocoding.geocode(destination)
        if not geo:
            return jsonify({"status": "error", "message": "Unable to locate the trip destination."}), 404
        weather = orchestrator.pm.weather.get_weather(
            lat=geo["lat"],
            lon=geo["lon"],
            destination_name=destination,
            force_refresh=True,
        )
        if weather.get("status") != "success":
            return jsonify(status="error", message="Live weather unavailable. Try again later."), 503
        return jsonify({"status": "success", "weather": weather}), 200
    except Exception:
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Service unavailable. Please try again."}), 502

@app.route("/api/plan-trip", methods=["POST"])
def plan_trip():
    """
    Main endpoint for the WanderAgent for India, Nepal and Bhutan.
    Triggers the ReAct workflow with real research data, budget validation, and auto-revision.
    """
    try:
        data = validate_plan(request.get_json())
    except ValueError as e:
        return bad_request(str(e))

    try:
        guide = lookup(data["destination"])
        origin_guide = lookup(data["starting_location"])
        if origin_guide and origin_guide["country"] != "India":
            return bad_request("Choose a starting city in India.")
        if data.get("mode") == "listed" and not guide:
            return bad_request("Select a listed city from the directory or use the extended India planner.")
        if guide and (guide["country"] != "India" or data.get("mode") == "listed"):
            origin = orchestrator.pm.geocoding.geocode(data["starting_location"])
            if not origin:
                return bad_request("Could not locate your starting city in India.")
            return jsonify(listed_plan(data, guide, origin))
        return jsonify(orchestrator.plan_trip(data))
    except LocationNotFoundError as e:
        return bad_request(str(e))
    except Exception:
        app.logger.exception("Planning failed")
        return jsonify(status="error", message="Unable to build this plan. Try again shortly."), 500


@app.route("/api/chat-assistant", methods=["POST"])
def chat_assistant():
    """
    Follow-up assistant endpoint to modify or refine an existing plan.
    """
    try:
        data = request.get_json() or {}
        user_message = data.get("message", "").strip()
        current_plan = data.get("current_plan", {})
        
        if not user_message:
            return jsonify({"status": "error", "message": "Message cannot be empty."}), 400

        response = orchestrator.chat_assistant(current_plan=current_plan, user_message=user_message)
        return jsonify(response), 200

    except Exception:
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": "Service unavailable. Please try again."
        }), 500

@app.route("/api/solve-problem", methods=["POST"])
def solve_problem():
    """
    Autonomous Real-Time On-Trip Problem Solving & Contingency Engine.
    Takes the active itinerary, senses disruptions, executes safety/indoor/budget tools,
    and dynamically mutates the itinerary state in-place.
    """
    try:
        data = request.get_json() or {}
        current_plan = data.get("current_plan")
        if not current_plan:
            return jsonify({"status": "error", "message": "Missing 'current_plan' object."}), 400

        result = orchestrator.solve_realtime_problem(
            current_plan=current_plan,
            disruption_input=data
        )
        return jsonify(result), (400 if result.get("status") == "error" else 200)

    except Exception:
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": "Service unavailable. Please try again."
        }), 500

@app.route("/api/trip-mode/scan", methods=["POST"])
def trip_mode_scan():
    """
    Trip Mode: checks the itinerary's upcoming slots against the live hourly forecast
    and air quality, and returns alerts with ready-to-apply fixes for /api/solve-problem.
    Optional body field `simulate: {day, time}` previews a moment of the trip.
    """
    try:
        data = request.get_json() or {}
        plan = data.get("current_plan")
        if not plan or not plan.get("itinerary"):
            return jsonify({"status": "error", "message": "Missing 'current_plan' with an itinerary."}), 400
        geo = orchestrator.pm.geocoding.geocode(plan.get("destination", ""))
        if not geo:
            return jsonify({"status": "error", "message": "Unable to locate the trip destination."}), 404
        outlook = orchestrator.pm.weather.get_hourly_outlook(geo["lat"], geo["lon"])
        result = scan_trip(plan, outlook, simulate=data.get("simulate"))
        result["destination"] = {"name": plan.get("destination"), "lat": geo["lat"], "lon": geo["lon"]}
        return jsonify(result), (400 if result.get("status") == "error" else 200)
    except Exception:
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Service unavailable. Please try again."}), 500

@app.route("/api/nearby-essentials", methods=["GET"])
def nearby_essentials():
    """Nearest hospital, pharmacy, ATM, police, toilet and fuel around lat/lon (or a destination)."""
    try:
        lat, lon = request.args.get("lat", type=float), request.args.get("lon", type=float)
        if lat is None or lon is None:
            destination = request.args.get("destination", "").strip()
            geo = orchestrator.pm.geocoding.geocode(destination) if destination else None
            if not geo:
                return jsonify({"status": "error", "message": "Provide lat/lon or a destination."}), 400
            lat, lon = geo["lat"], geo["lon"]
        if not (6 <= lat <= 38 and 68 <= lon <= 98):
            return jsonify({"status": "error", "message": "Coordinates outside the supported region."}), 400
        types = [t for t in request.args.get("types", "").split(",") if t] or None
        radius = min(max(request.args.get("radius_m", 3000, type=int), 500), 10000)
        result = orchestrator.pm.essentials.find_nearby(lat, lon, types=types, radius_m=radius)
        return jsonify({k: v for k, v in result.items() if not k.startswith("_")}), 200
    except Exception:
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Service unavailable. Please try again."}), 502

@app.route("/api/hidden-gems", methods=["GET"])
def hidden_gems():
    """Curated underrated places across all states/UTs; filter by state, category or text."""
    return jsonify({"status": "success", **list_gems(
        state=request.args.get("state", ""),
        category=request.args.get("category", ""),
        query=request.args.get("q", ""),
    )}), 200

@app.route("/api/hidden-gems/near", methods=["GET"])
def hidden_gems_near():
    """Hidden gems within reach of a destination or point."""
    lat, lon = request.args.get("lat", type=float), request.args.get("lon", type=float)
    destination = request.args.get("destination", "").strip()
    if lat is None or lon is None:
        geo = orchestrator.pm.geocoding.geocode(destination) if destination else None
        if not geo:
            return jsonify({"status": "error", "message": "Provide lat/lon or a destination."}), 400
        lat, lon = geo["lat"], geo["lon"]
    radius = request.args.get("radius_km", 150, type=float)
    if not (6 <= lat <= 38 and 68 <= lon <= 98 and 0 < radius <= 500):
        return bad_request("Invalid coordinates or radius.")
    if (lookup(destination) or {}).get("country", "India") != "India":
        return jsonify(status="success", gems=[])
    radius = max(radius, 10)
    return jsonify({"status": "success", "gems": gems_near(lat, lon, radius_km=radius, limit=12,
                                                           exclude_name=destination)}), 200

@app.route("/api/uniqueness-report", methods=["GET"])
def get_uniqueness_report():
    """
    Returns empirical comparison matrix demonstrating WanderAgent's Agentic AI uniqueness
    over standard LLM chatbots (for evaluators, vivas, and architecture inspection).
    """
    try:
        report = orchestrator.get_uniqueness_report()
        return jsonify({"status": "success", "report": report}), 200
    except Exception:
        traceback.print_exc()
        return jsonify({"status": "error", "message": "Service unavailable. Please try again."}), 500

if __name__ == "__main__":
    print(f"[*] Starting Research-Based AI Travel Agent Backend on port {Config.PORT}...")
    print(f"[*] Gemini API Configured: {orchestrator.has_api_key}")
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
