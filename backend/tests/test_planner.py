"""Offline contract and regression suite. Run from backend with python -m unittest discover -s tests."""
import itertools
import unittest
from datetime import date, timedelta
from unittest.mock import patch, Mock
from urllib.parse import urlparse

from app import app, orchestrator
from listings import CATALOG, lookup
from providers.india_destinations_kb import get_destination_knowledge
from providers.weather_provider import WeatherProvider
from tools.budget_tools import estimate_trip_expenses, validate_budget_constraint


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.network = patch("requests.get", return_value=Mock(status_code=503)).start()
        patch.object(orchestrator, "has_api_key", False).start()
        self.addCleanup(patch.stopall)

    def plan(self, **kw):
        return self.c.post("/api/plan-trip", json={"destination": "Udaipur", **kw})

    def test_directory_contract(self):
        response = self.c.get("/api/guides")
        self.assertEqual(self.c.get("/api/guides", headers={"If-None-Match": response.headers["ETag"]}).status_code, 304)
        self.assertEqual(set(response.json["travel"]), {"India", "Nepal", "Bhutan"})
        for g in response.json["guides"]:
            self.assertEqual({p["kind"] for p in g["places"]}, {"Sight", "Stay", "Food"})
            self.assertEqual(len({p["name"] for p in g["places"]}), len(g["places"]))
            urls = [p["url"] for p in g["places"]] + [u for _, u in response.json["travel"][g["country"]]]
            for url in urls:
                self.assertEqual(urlparse(url).scheme, "https")
                self.assertTrue(urlparse(url).hostname)
            for alias in [g["city"], *g["aliases"]]:
                self.assertEqual(lookup(f" {alias.upper()} , {g['country']} "), g)

    def test_every_listed_duration_and_pace(self):
        for g, days, pace in itertools.product(CATALOG["guides"], range(1, 31), ("Standard", "Senior-Friendly", "Wheelchair Accessible")):
            with self.subTest(city=g["city"], days=days, pace=pace):
                res = self.plan(mode="listed", destination=g["city"], duration_days=days, accessibility=pace)
                self.assertEqual(res.status_code, 200)
                plan = res.json
                self.assertEqual(plan["country"], g["country"])
                self.assertIsNone(plan["budget_summary"]["is_within_budget"])
                self.assertNotIn("safety_info", plan)
                self.assertEqual(len(plan["itinerary"]), days)
                seen = set()
                for day in plan["itinerary"]:
                    self.assertLessEqual(len(day["places"]), 2 if pace == "Standard" else 1)
                    for p in day["places"]:
                        self.assertIn(p, g["places"])
                        self.assertEqual(p["kind"], "Sight")
                        self.assertNotIn(p["name"], seen)
                        seen.add(p["name"])
                        if p.get("hike"):
                            self.assertEqual(pace, "Standard")
                            self.assertEqual(len(day["places"]), 1)
        self.network.assert_not_called()

    def test_cross_border_guardrails(self):
        for city in ("Katmandu", "Paro, Bhutan", "Thimpu", "Gangtey"):
            plan = self.plan(destination=city).json
            self.assertEqual(plan["mode"], "listed")
            self.assertEqual(self.c.post("/api/transit-options", json={"destination": city}).status_code, 400)
            for route in ("chat-assistant", "solve-problem", "trip-mode/scan"):
                self.assertEqual(self.c.post("/api/" + route, json={"current_plan": plan}).status_code, 400)
            self.assertEqual(self.c.get("/api/hidden-gems/near", query_string={"destination": city}).json["gems"], [])
        self.assertEqual(self.plan(starting_location="Pokhara").status_code, 400)
        self.network.assert_not_called()

    def test_bad_body(self):
        for data in ("", "invalid", "null", "[]", "4", "true", '"x"'):
            for path in ("plan-trip", "chat-assistant", "transit-options", "solve-problem", "trip-mode/scan"):
                result = self.c.post("/api/" + path, data=data, content_type="application/json")
                self.assertEqual(result.status_code, 400)
        self.assertEqual(self.plan(destination="a"*530000).status_code, 413)

    def test_input_boundaries(self):
        for field, values in {
            "duration_days": [0, 31, None, [], 1.2, True, "4.0"],
            "travelers": [-1, 0, 51, None, [], 2.5, True],
            "adults": [-1, 0, 3, None], "children": [3, -1], "seniors": [4],
            "destination": [None, " ", [], "a"*121], "starting_location": [False, "", {}],
            "total_budget": ["inf", "NaN", 0, -1, 1e20, None, {}, False],
            "budget_inclusions": [[], {"meals": "false"}, {"bad": True}],
            "transport_mode": [None, [], "Jet"], "currency": ["XXX", 1],
            "interests": [3, [""]], "mode": ["bad"], "accessibility": [[]],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.assertEqual(self.plan(**{field: value}).status_code, 400)
        self.network.assert_not_called()

    def test_dates(self):
        start = date.today() + timedelta(days=100)
        for delta, expected in [(-1, 400), (0, 200), (29, 200), (30, 400)]:
            res = self.plan(mode="listed", departure_date=str(start), return_date=str(start + timedelta(days=delta)))
            self.assertEqual(res.status_code, expected)
            if expected == 200:
                self.assertEqual(res.json["duration_days"], delta + 1)
        for invalid in ("1999-12-31", "bad", None):
            self.assertEqual(self.plan(departure_date=invalid, return_date=str(start)).status_code, 400)
        self.assertEqual(self.plan(departure_date=str(start)).status_code, 400)
        self.assertEqual(self.plan(departure_date=str(start), return_date=str(start), duration_days=2).status_code, 400)

    def test_no_substitution(self):
        for city in ("nonexistent, Delhi", "Jaipur, Bhutan", "NotMumbai", "Nepal", "Bad, Nepal"):
            self.assertEqual(self.plan(destination=city).status_code, 400)
        self.assertIsNone(get_destination_knowledge("pur"))
        self.assertEqual(orchestrator.pm.hotels.get_hotels("Missing"), [])

    def test_no_fake_weather(self):
        self.assertEqual(self.c.get("/api/live-weather?destination=Jaipur").status_code, 503)
        weather = WeatherProvider()
        self.network.return_value = Mock(status_code=200, json=lambda: {"current_weather": {}})
        self.assertEqual(weather.get_weather(1, 2, "Missing")["status"], "unavailable")
        self.network.return_value = Mock(status_code=200, json=lambda: {"current_weather": {
            "temperature": 0, "weathercode": 0, "time": "2030-01-01T00:00"}})
        self.assertEqual(weather.get_weather(1, 2, "Town")["current_temperature_c"], 0)
        self.network.reset_mock()
        weather.get_weather(1, 2, "Town")
        self.network.assert_not_called()
        with patch("time.time", return_value=10**11):
            weather.get_weather(1, 2, "Town")
            self.network.assert_called_once()

    def test_budget(self):
        self.assertFalse(validate_budget_constraint(101, 100)["is_valid"])
        self.assertTrue(validate_budget_constraint(100, 100)["is_valid"])
        self.assertEqual(estimate_trip_expenses("Delhi", 1)["breakdown"]["stay"], 0)
        group = estimate_trip_expenses("Delhi", 2, 5, adults=1, seniors=4)
        self.assertEqual(group["rates_basis"]["rooms_count"], 3)
        self.assertEqual(estimate_trip_expenses("Delhi", 2, include_intercity_transit=False)["breakdown"]["intercity_transport"], 0)

    def test_extended_planner(self):
        for mode, days, ceiling in itertools.product(("Train", "Bus", "Flight", "Self-Drive"), (1, 4, 30), (1, 16000, 1000000)):
            with self.subTest(mode=mode, days=days, ceiling=ceiling):
                response = self.plan(transport_mode=mode, duration_days=days, total_budget=ceiling)
                self.assertEqual(response.status_code, 200)
                p = response.json
                self.assertEqual(len(p["itinerary"]), days)
                summary = p["budget_summary"]
                self.assertEqual(summary["is_within_budget"], summary["total_estimated"] <= ceiling)
                self.assertEqual(summary["total_estimated"], sum(v for k, v in summary["breakdown"].items() if k != "intercity_transport_total"))
                if days == 1:
                    self.assertEqual(summary["breakdown"]["stay"], 0)
                if ceiling == 1000000:
                    self.assertEqual(p["travel_style"], "Moderate")

    def test_local_only(self):
        plan = self.plan(destination="Mumbai", duration_days=1).json
        self.assertIsNone(plan["transit_options"])
        self.assertEqual(plan["budget_summary"]["breakdown"]["intercity_transport"], 0)

    def test_model_guard(self):
        data = {"attractions": [{"name": s} for s in "ABC"], "restaurants": [{"name": "R"}]}
        day = {"day": 1, "morning": {"place_to_visit": "A"}, "afternoon": {"place_to_visit": "B"},
               "evening": {"place_to_visit": "C"}, "meals": {"lunch": {"restaurant": "R"}}}
        valid = {"itinerary": [day]}
        self.assertTrue(orchestrator._grounded(valid, data, 1))
        self.assertFalse(orchestrator._grounded(valid, data, 2))
        for key, value in [("evening", {"place_to_visit": "B"}), ("morning", {"place_to_visit": "X"}),
                           ("meals", {"lunch": {"restaurant": "Fake"}}), ("morning", None)]:
            self.assertFalse(orchestrator._grounded({"itinerary": [{**day, key: value}]}, data, 1))

    def test_followups(self):
        p = self.plan(duration_days=2, adults=1, seniors=1, currency="USD", total_budget=500).json
        self.assertIn("budget_summary", p)
        body = {"current_plan": p}
        res = self.c.post("/api/chat-assistant", json={**body, "message": "reduce budget"})
        self.assertEqual(res.status_code, 200)
        new = res.json["updated_plan"]
        self.assertEqual(new["seniors"], 1)
        self.assertEqual(new["currency"], "USD")
        self.assertEqual(new["budget_summary"]["user_budget"], 425)
        for time in ("25:60", "", None, "12:05"):
            res = self.c.post("/api/trip-mode/scan", json={**body, "simulate": {"day": 2, "time": time}})
            self.assertEqual(res.status_code, 200 if time == "12:05" else 400)
        for day in (0, 3, None):
            res = self.c.post("/api/solve-problem", json={**body, "day_number": day, "disruption_type": "weather"})
            self.assertEqual(res.status_code, 400)
        for kind in ("weather", "closure", "transit_delay", "custom"):
            res = self.c.post("/api/solve-problem", json={**body, "disruption_type": kind})
            self.assertEqual(res.status_code, 200, res.json)
            self.assertIn("patched_plan", res.json)

    def test_expenses_accumulate_without_inventing_savings(self):
        p = self.plan().json
        old = p["budget_summary"]["total_estimated"]
        def expense(value):
            return self.c.post("/api/solve-problem", json={"current_plan": p, "disruption_type": "budget_deficit",
                               "parameters": {"excess_amount": value}})
        for bad in (0, -1, None, "nan", True):
            self.assertEqual(expense(bad).status_code, 400)
        for i in (1, 2):
            res = expense(100000.25)
            self.assertEqual(res.status_code, 200)
            p = res.json["patched_plan"]
            summary = p["budget_summary"]
            self.assertEqual(summary["total_estimated"], old + i * 100000.25)
            self.assertEqual(summary["variance"], summary["user_budget"] - summary["total_estimated"])
            self.assertFalse(summary["is_within_budget"])
            self.assertEqual(summary["breakdown"]["unexpected"], i * 100000.25)

    def test_catalogue_and_coordinates(self):
        for route in ("health", "destinations", "hidden-gems", "uniqueness-report"):
            self.assertEqual(self.c.get("/api/" + route).status_code, 200)
        self.assertEqual(len(self.c.get("/api/destinations/search?q=Nepal").json["results"]), 4)
        for route in ("nearby-essentials", "hidden-gems/near"):
            for query in ("lat=nan&lon=89", "lat=999&lon=-3", "lat=20"):
                self.assertEqual(self.c.get("/api/" + route + "?" + query).status_code, 400)
        self.assertEqual(self.c.get("/api/hidden-gems/near?destination=Udaipur").status_code, 200)
        self.assertEqual(self.c.post("/api/transit-options", json={"origin": "Mumbai", "destination": "Delhi"}).status_code, 200)
