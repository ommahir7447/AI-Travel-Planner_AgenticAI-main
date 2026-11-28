import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify
from flask_cors import CORS
from config import Config
from agent.orchestrator import TravelAgentOrchestrator, LocationNotFoundError
import traceback
from tools.trip_monitor import scan_trip
from tools.hidden_gems import list_gems, gems_near

app = Flask(__name__)
# Enable CORS for all routes so React can communicate seamlessly
CORS(app, resources={r"/api/*": {"origins": "*"}})

orchestrator = TravelAgentOrchestrator()

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint to verify backend status and LLM availability."""
    return jsonify({
        "status": "healthy",
        "service": "Research-Based AI Travel Agent for India",
        "llm_key_configured": orchestrator.has_api_key,
        "llm_model": Config.DEFAULT_MODEL if orchestrator.has_api_key else None,
        "mode": f"Live Gemini ({Config.DEFAULT_MODEL}) + Live Research Data Providers" if orchestrator.has_api_key else "Resilient Agentic Engine (No API key needed)"
    }), 200

@app.route("/api/destinations", methods=["GET"])
def get_destinations():
    """Provides premier Indian destination presets with state and taglines."""
    return jsonify({
        "popular": [
            {"name": "Udaipur, Rajasthan", "state": "Rajasthan", "currency": "INR", "tag": "City of Lakes & Royal Palaces"},
            {"name": "Goa (North & South)", "state": "Goa", "currency": "INR", "tag": "Beaches, Portuguese Heritage & Shacks"},
            {"name": "Jaipur, Rajasthan", "state": "Rajasthan", "currency": "INR", "tag": "Historic Pink City, Forts & Bazaars"},
            {"name": "Mumbai, Maharashtra", "state": "Maharashtra", "currency": "INR", "tag": "Coastal Gateway, Art Deco & Cuisine"},
            {"name": "Kerala (Kochi & Munnar)", "state": "Kerala", "currency": "INR", "tag": "Tea Hills, Backwaters & Heritage"},
            {"name": "Manali, Himachal Pradesh", "state": "Himachal Pradesh", "currency": "INR", "tag": "Snow Peaks, Valleys & Adventure"},
            {"name": "Delhi & Agra", "state": "NCR & UP", "currency": "INR", "tag": "Mughal Architecture, Taj Mahal & Street Food"},
            {"name": "Varanasi, Uttar Pradesh", "state": "Uttar Pradesh", "currency": "INR", "tag": "Ancient Ghats, Ganga Aarti & Spirituality"}
        ]
    }), 200

@app.route("/api/destinations/search", methods=["GET"])
def search_destinations():
    """Live search for any Indian city or region using Nominatim geocoding."""
    q = request.args.get("q", "").strip()
    if not q or len(q) < 2:
        return jsonify({"results": []}), 200
    try:
        geo = orchestrator.pm.geocoding.geocode(q)
        if geo:
            return jsonify({
                "results": [{
                    "name": geo["display_name"].split(",")[0],
                    "display_name": geo["display_name"],
                    "city": geo["city"],
                    "state": geo["state"],
                    "lat": geo["lat"],
                    "lon": geo["lon"]
                }]
            }), 200
        return jsonify({"results": []}), 200
    except Exception as e:
        return jsonify({"results": [], "error": str(e)}), 500

@app.route("/api/transit-options", methods=["POST"])
def get_transit_options():
    """Evaluates intercity travel options between origin and destination."""
    try:
        data = request.get_json() or {}
        origin = data.get("origin", "Mumbai").strip()
        destination = data.get("destination", "Udaipur").strip()
        travelers = int(data.get("travelers", 2))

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
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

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
        return jsonify({"status": "success", "weather": weather}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Live weather lookup failed: {str(e)}"}), 502

@app.route("/api/plan-trip", methods=["POST"])
def plan_trip():
    """
    Main endpoint for the Research-Based AI Travel Agent for India.
    Triggers the ReAct workflow with real research data, budget validation, and auto-revision.
    """
    try:
        data = request.get_json() or {}
        
        destination = data.get("destination", "").strip()
        if not destination:
            return jsonify({"status": "error", "message": "Destination is required."}), 400

        try:
            duration = int(data.get("duration_days", 4))
            if duration < 1 or duration > 30:
                return jsonify({"status": "error", "message": "Duration must be between 1 and 30 days."}), 400
        except ValueError:
            return jsonify({"status": "error", "message": "Invalid duration format."}), 400

        try:
            budget = float(data.get("total_budget", 20000))
            if budget <= 0:
                return jsonify({"status": "error", "message": "Budget must be greater than zero."}), 400
        except ValueError:
            return jsonify({"status": "error", "message": "Invalid budget format."}), 400

        # Execute agent workflow with live research retrieval
        result = orchestrator.plan_trip(data)
        return jsonify(result), 200

    except LocationNotFoundError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": f"Agent encountered an error while planning trip: {str(e)}"
        }), 500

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

    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": f"Assistant error: {str(e)}"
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

    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": f"Real-Time Problem Solver error: {str(e)}"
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
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Trip Mode scan failed: {str(e)}"}), 500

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
            return jsonify({"status": "error", "message": "Location must be within India."}), 400
        types = [t for t in request.args.get("types", "").split(",") if t] or None
        radius = min(max(request.args.get("radius_m", 3000, type=int), 500), 10000)
        result = orchestrator.pm.essentials.find_nearby(lat, lon, types=types, radius_m=radius)
        return jsonify({k: v for k, v in result.items() if not k.startswith("_")}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": f"Nearby essentials lookup failed: {str(e)}"}), 502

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
    radius = min(max(request.args.get("radius_km", 150, type=float), 10), 500)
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
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    print(f"[*] Starting Research-Based AI Travel Agent Backend on port {Config.PORT}...")
    print(f"[*] Gemini API Configured: {orchestrator.has_api_key}")
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
