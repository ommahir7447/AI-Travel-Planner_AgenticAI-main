# WanderAgent AI — Practical Exam Prep

Everything here was checked against the actual code and a live run on this laptop (14 Nov 2026).
Read sections 1–4 tonight, rehearse section 5 twice, and memorise section 7.

---

## 1. The 30-second pitch (say this first)

> "WanderAgent is an agentic travel planner for India. The user gives origin, destination, days, travellers, budget and style. The agent **perceives** the trip by calling real APIs — OpenStreetMap for coordinates, OSRM for road distance, Open-Meteo for live weather. It then **acts** by calling Python tools to compute the cost, **validates** the cost against the budget, and if it is over budget it **reflects and self-corrects** by downgrading the plan and re-validating. Finally it builds a day-by-day itinerary, and adds safety, packing and carbon-footprint reports. Every step is logged in an agent trace shown on screen. It also has an on-trip problem solver that patches the itinerary when something goes wrong, like rain or a train delay."

---

## 2. Architecture

```
React + Vite (port 5173)
   │  fetch /api/*   (Vite proxy → 127.0.0.1:5000)
   ▼
Flask REST API  — backend/app.py
   ▼
TravelAgentOrchestrator — backend/agent/orchestrator.py   ← the "agent brain"
   ├── ProviderManager (perception / data)      backend/providers/
   │     ├ GeocodingProvider  → OSM Nominatim   (place name → lat/lon/state)
   │     ├ RoutingProvider    → OSRM            (road km + driving hours)
   │     ├ WeatherProvider    → Open-Meteo      (live temp, rain probability)
   │     ├ WikipediaProvider  → Wikipedia REST  (summary)
   │     ├ TransitProvider    → fare formulas   (train / flight / bus / cab)
   │     ├ OSMPlacesProvider  → Nominatim search (attractions, restaurants)
   │     ├ HotelProvider      → tiered hotel options + booking links
   │     └ india_destinations_kb → curated data for Udaipur, Goa, Jaipur
   ├── Tools (action)                           backend/tools/
   │     ├ budget_tools   estimate_trip_expenses, validate_budget_constraint
   │     ├ safety_tools   get_safety_info
   │     ├ packing_tools  generate_packing_list
   │     ├ eco_tools      calculate_eco_score
   │     └ realtime_tools solve_trip_disruption
   └── Gemini LLM (google-genai SDK) — writes the itinerary JSON from the researched data
```

**Tech stack:** Python + Flask + flask-cors + requests + python-dotenv + google-genai (backend); React 19 + Vite 8 + lucide-react icons + plain CSS (frontend). No database — state lives in React (`tripPlan`) and in-memory caches on the server.

---

## 3. The workflow — `plan_trip()` step by step

File: `backend/agent/orchestrator.py`. Know this cold; it is the heart of the project.

| # | Phase | What the code does |
|---|---|---|
| 1 | Perception | `geocode()` origin and destination via Nominatim (appends ", India"). |
| 2 | Research | `research_destination_and_route()` — OSRM distance, transit options, weather, Wikipedia, attractions/hotels/restaurants (KB first, else OSM search). |
| 3 | Act (tool) | `estimate_trip_expenses()` — pure Python arithmetic. |
| 4 | Validate | `validate_budget_constraint()` — `variance = budget − total`; returns APPROVED or REJECTED_OVER_BUDGET with severity (Mild ≤15%, Moderate ≤40%, Severe). |
| 5 | Reflect / self-correct | A real `while` loop (max 5 rounds): while over budget, apply **one** cost lever, re-estimate, re-validate, log a trace step. Lever order: Luxury → Moderate → Budget first, and only then Flight → Train, so the traveller's chosen mode is kept whenever the budget allows. Stops as soon as the plan fits, so it downgrades only as far as needed. If no lever is left it logs "budget infeasible" and returns the cheapest plan flagged over budget. The target is **±10% of the budget** (₹1,00,000 → ₹90,000–1,10,000): a plan over 110% is cut, and a plan under 90% is **upgraded** (binary search on stay/food/activity rates from Budget → Moderate → Luxury → premium Luxury) until it lands just under the budget. Sets `was_revised_by_agent = True`. |
| 6 | Synthesis | If Gemini key is set: prompt Gemini with the *researched* names and ask for strict JSON. Otherwise (or if Gemini fails): `_build_deterministic_itinerary()` cycles through the researched attractions/restaurants. |
| 7 | Value-add tools | Safety info, packing list (weather-aware), eco score. |
| — | Respond | One big JSON: itinerary, budget_summary, agent_trace, weather, transit_options, safety_info, packing_list, eco_info. |

### Budget formula (be ready to compute by hand)

Rates per style:

| | Stay / room / night | Food / adult / day | Local transit / person / day | Activities / adult / day |
|---|---|---|---|---|
| Budget | 1300 | 650 | 400 | 350 |
| Moderate | 3200 | 1350 | 850 | 950 |
| Luxury | 8500 | 2800 | 2000 | 2200 |

- `nights = days − 1`, `rooms = ceil(adults / 2)`
- Food: children count 0.6, seniors 0.9. Activities: children 0.5, seniors 0.7.
- Local transit × 0.70 sharing factor when more than one traveller.
- Contingency = 5% of subtotal.
- Train fares per km: Sleeper 0.48, 3AC 1.25, 2AC 1.80 (3AC is the default used). Flight: flat 3200 / 4500 / 6200 by distance band, only offered ≥ 300 km. Bus 1.10/km (≤ 900 km). Cab 14/km + 800 toll (≤ 600 km).

**Worked example (verified run): Mumbai → Udaipur, 4 days, 2 adults, Moderate, Train, 699.1 km**

- Stay 3 × 3200 × 1 = 9,600
- Food 4 × 1350 × 2 = 10,800
- Local 4 × 850 × 2 × 0.7 = 4,760
- Activities 4 × 950 × 2 = 7,600
- Train 3AC: 699.1 × 1.25 = 874 × 2 = 1,748
- Subtotal 34,508 + 5% (1,725) = **₹36,233**

### Eco score formula

`CO₂ = distance × factor × travellers × 2 (round trip) + 30 km/day local × 0.068 × days × travellers`
Factors (kg CO₂/km/person): flight 0.255, train 0.041, bus 0.089, car 0.171.
Grades: <15 A, <50 B, <120 C, <300 D, else E. The example above gives 131 kg → grade D.

### Real-time problem solver (`tools/realtime_tools.py`)

`solve_trip_disruption(current_plan, disruption_input)`: deep-copies the plan, branches on `disruption_type` (weather, transit_delay, closure, budget_deficit, medical, scam_safety), looks up a replacement from a small knowledge base (e.g. indoor alternatives), **overwrites the affected day/slot** and tags it with `is_realtime_revised`, `revision_badge`, `original_place`. Returns `patched_plan`, its own `agent_trace`, `immediate_action`, `resolution_summary`. The frontend replaces `tripPlan` with `patched_plan`.

### Resilience (a strong talking point)

Every external call has a timeout, an in-memory cache and a fallback:
- OSRM down → Haversine great-circle distance × 1.28 road factor, speed 62 km/h.
- Nominatim down → hard-coded coordinates for 10 major cities.
- Open-Meteo down → default 28 °C "Pleasant".
- Gemini missing/failing → tries 3 models (45 s timeout each), then deterministic itinerary builder.
- Gemini answers are cached per exact trip (saved in `backend/data/gemini_cache.json`), so repeating a trip is instant and uses no quota.
- Same origin and destination (under 25 km apart) → intercity transport is left out of the budget.
- USD budgets → converted to INR at a fixed approximate rate (1 USD = ₹85, `USD_TO_INR` in `config.py`), the agent calculates in INR, and the results are converted back to USD.

### REST API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Status + whether the LLM key is configured |
| GET | `/api/destinations` | 8 preset destinations |
| GET | `/api/destinations/search?q=` | Geocoding search |
| POST | `/api/transit-options` | Distance + train/flight/bus/cab options |
| GET | `/api/live-weather?destination=` | Fresh weather (bypasses cache) |
| POST | `/api/plan-trip` | Runs the full agent workflow |
| POST | `/api/chat-assistant` | Follow-up changes to the plan |
| POST | `/api/solve-problem` | Real-time disruption solver |
| GET | `/api/uniqueness-report` | Agent-vs-chatbot comparison shown in the modal |

### Frontend map

`App.jsx` holds state (`tripPlan`, `currentPage` via URL hash: home / planner / results) and polls `/api/health` every 2.5 s until the backend is up. `services/api.js` is the fetch client. Components: `TripForm` (inputs) → `AgentTrace` (shows the trace steps) → `RealtimeProblemSolver` → `ItineraryView` (tabs incl. `SafetyHub`, `PackingChecklist`, `EcoFootprintCard`) → `BudgetSummary` → `ChatAssistant`; `UniquenessInspector` is the "How it works" pop-up in the navbar.

---

## 4. Agentic AI theory you will be asked

- **Agent** = perceives environment → reasons → acts with tools → observes result → repeats toward a goal, with some autonomy.
- **Agent vs chatbot/LLM wrapper**: a wrapper is prompt in, text out. An agent uses tools, keeps state, checks its own output against a goal and corrects it.
- **ReAct** = Reason + Act: Thought → Action (tool call) → Observation, looped. Our trace entries have exactly these fields: `thought`, `action`, `result`.
- **Reflection / self-correction** = evaluating your own output against a constraint and revising (our Step 4–5).
- **Tool use / function calling** = delegating to deterministic code what the LLM is bad at (arithmetic, live data).
- **Grounding** = feeding retrieved real data into the prompt so the LLM does not hallucinate (our Gemini prompt lists the researched place names — this is a RAG-style pattern, without a vector DB).
- **Hallucination** = fluent but false output; we reduce it by grounding + deterministic tools + JSON schema.
- **Why not let the LLM do the maths?** LLMs predict tokens; they are not calculators. Python gives the same correct answer every time.
- **PEAS for this agent**: Performance = plan within budget, real places; Environment = Indian travel data/APIs; Actuators = API responses, itinerary edits; Sensors = geocoding, routing, weather APIs, user input.
- **Agent type**: goal-based agent (goal: valid plan under budget) with a utility flavour (cost vs comfort).

---

## 5. Demo script (≈5 minutes)

1. Double-click `start.bat` (opens backend + frontend windows). Open `http://localhost:5173`. Point at the navbar health indicator.
2. **Run 1 — fits budget:** Mumbai → Udaipur, 4 days, 2 travellers, Moderate, Train, budget ₹40,000. Show the Agent Trace (5 steps), itinerary with real places (City Palace…), budget ₹36,233.
3. **Run 2 — self-correction (the highlight):** same trip but **Luxury + Flight, budget ₹22,000**. Trace shows ₹89,985 REJECTED → Revision 1 (Luxury → Moderate) ₹43,848 REJECTED → Revision 2 (Flight → Train) ₹36,233 REJECTED → Revision 3 (Moderate → Budget) ₹16,682 APPROVED. Say: "the agent loops — reflect, change one thing, re-run the tools, re-check — until the constraint is satisfied."
   - Optional contrast: same inputs with budget **₹40,000** stops after 2 revisions at Moderate + Train (₹36,233) — it does not downgrade further than needed.
   - Optional: budget **₹5,000** shows the loop terminating honestly with "budget infeasible".
4. **Real-time solver:** report a weather disruption on Day 1 → the slot is replaced with an indoor venue and badged.
5. **Chat:** type "make it cheaper" → re-plans with 15% lower budget.
6. Show Safety / Packing / Eco tabs, then the "How it works" pop-up in the navbar.

**Demo rules**
- Use **Udaipur, Jaipur or Goa** as destination — these have the rich curated data. Other cities work but give thin results (Mysore returned only 1 generic attraction and template hotel names).
- **Warm up before your turn**: run each demo trip once. With Gemini on, each plan takes ~20–25 s (Gemini writes a fresh itinerary every time; the map/weather data is cached, so only the first run adds ~10 s more). Keep talking through the Agent Trace while it loads.
- You need **internet** (phone hotspot as backup). Without it the fallbacks still produce a plan, but explain that.
- If the frontend says backend offline: check the Flask window is running on port 5000.
- **Port 5000 must be free before you start.** On 14 Nov another project ("SmartAttend API") was already running on port 5000. In that state the navbar still says "Backend connected" (it answers the health check) but "Create my trip plan" fails. Close that other project first, then run `start.bat`. Quick check: open `http://127.0.0.1:5000/api/health` — it must say "Research-Based AI Travel Agent for India".
- Demo "make it cheaper" in the chat on a **Moderate** plan (Run 1). On a plan that is already Budget tier the total cannot drop, although the reply still says "reduced".

---

## 6. Honest weak points — and how to answer

An examiner who reads the code will find these. Do not bluff; use the suggested answer.

1. **Gemini depends on internet and a free-tier key.** Gemini is now ON (key in `backend/.env`, verified 15 Nov). It tries `gemini-3.6-flash`, then `gemini-3.5-flash-lite`, then `gemini-3.1-flash-lite`, each with a 45 s timeout, then falls back to the deterministic builder. (`gemini-3.8-flash` was tried first but did not answer within 90 s on this key, so it is not the default.) A Gemini plan takes about 20–25 s. The last trace step says which engine wrote the itinerary. If Wi-Fi or quota fails during the exam, say: "it is designed to degrade gracefully — the agent loop does not depend on the LLM." Test with `backend\venv\Scripts\python.exe backend\check_gemini.py` (it uses 3 requests, so run it once only). **Free-tier limit: about 20 requests per day per model**, reset around 1:30 PM IST; testing on 15 Nov used most of that day's quota. On exam day, run each demo trip once to warm the cache and avoid extra test runs.
2. **"Is the LLM deciding which tool to call?" — No.** The orchestration is a fixed Python pipeline; the `thought` strings in the trace are templates, not LLM output. Gemini is used only for the final itinerary writing. *Answer:* "It is a deterministic, code-orchestrated agent workflow following the ReAct pattern. We chose that over LLM-driven function calling for reliability and zero cost; the LLM handles language generation, tools handle facts and maths. Making the LLM choose tools via function calling is the natural next step."
3. **The revision loop's levers are fixed rules.** It is a genuine loop now (see step 5), but the order of levers is hard-coded, not chosen by the LLM, and it only changes style and transport mode (not trip length, train class or individual activities). *Answer:* "It is a rule-based reflection policy: least-disruptive lever first. If nothing is left it reports the budget as infeasible instead of faking a valid plan."
4. **Chat assistant is keyword matching**, not LLM (`cheaper/reduce` → re-plan at 85%; `veg`; `hectic`).
5. **Fares and hotel prices are estimates** from per-km formulas and fixed tiers, not live IRCTC/booking APIs (those are paid/closed). Links go to the booking sites' search pages.
6. **Curated KB covers only 3 cities**; hotels for other cities are generic templates. Say "seed knowledge base, extensible".
7. **Emission factors are hard-coded constants** attributed to IPCC/ICAO — say "published averages", not "live data".
8. **Unused code**: `SYSTEM_AGENT_PROMPT` in `prompts.py`, `data/travel_benchmarks.json`, and `travel_tools.py` are not used in the main flow; Wikipedia data is fetched but not shown. README says React 18 / Overpass; actual is React 19 / Nominatim search.

---

## 7. Viva questions — quick answers

1. **What is agentic about it?** Multi-tool orchestration, goal constraint (budget), self-validation and revision, state mutation on disruptions, transparent trace.
2. **Explain ReAct.** Thought → Action → Observation loop; see section 4.
3. **Which APIs, and why these?** Nominatim, OSRM, Open-Meteo, Wikipedia — all free, no key, open data.
4. **What if an API fails?** Timeouts + caches + fallbacks (Haversine × 1.28, hub coordinates, default weather).
4b. **Why cache Gemini answers?** The free tier allows only ~20 requests per day per model; the same trip gives the same researched data, so reusing the answer saves quota and time.
4c. **What if the user types a city that doesn't exist?** Geocoding returns nothing, so the agent stops at the perception step and raises `LocationNotFoundError`; Flask returns HTTP 400 and the form shows "Could not find the destination '…' in India. Please check the spelling…".
5. **What is Haversine?** Great-circle distance between two lat/lon points on a sphere (R = 6371 km).
6. **Why Flask?** Lightweight, Python (same language as the tools/LLM SDK), easy REST.
7. **What is CORS and why enabled?** Browser blocks cross-origin requests; frontend (5173) and backend (5000) are different origins, so `flask-cors` allows `/api/*`. In dev, Vite also proxies `/api`.
8. **Why Vite?** Fast dev server with hot reload and a simple proxy/build.
9. **How does frontend talk to backend?** `fetch` JSON calls in `services/api.js`; it auto-detects the API base via the health check.
10. **Where is the API key stored?** `backend/.env`, loaded by `python-dotenv` in `config.py`, ignored by git.
11. **How do you stop hallucination?** Give Gemini only researched names, demand JSON, do maths in Python, fall back if JSON is invalid.
12. **How is Gemini's output parsed?** The request sets `response_mime_type: "application/json"` so Gemini replies in raw JSON; the code still strips any ```` ```json ```` fences with regex, runs `json.loads`, checks `itinerary` is non-empty, else tries the next model. Map links are added afterwards for each place.
13. **How is the budget validated?** `variance = budget − total`; negative → rejected with severity and recommendations.
14. **What changes on revision?** One lever per round — Luxury → Moderate, Flight → Train, Moderate → Budget — recompute, re-validate, repeat until it fits or no lever remains (max 5 rounds).
15. **How are rooms calculated?** `ceil(adults / 2)`; nights = days − 1.
16. **How does the disruption solver work?** Deep copy → branch by type → pick replacement → overwrite slot → badge → return patched plan.
17. **Is there a database?** No; React state + in-memory caches. Future: persist trips, user accounts.
18. **Limitations?** Section 6.
19. **Future scope?** LLM function calling for tool selection, finer revision levers (train class, trip length, swapping paid sights for free ones), live fare/hotel APIs, memory of user preferences, multi-agent split (research / budget / itinerary agents), more cities, maps view.
20. **Real-world applications?** Travel agencies, budget trip planning for students/families, on-trip assistance, corporate travel policy checks, eco-conscious travel.
21. **Your contribution?** Be ready to open any file and explain it — start from `orchestrator.py` and follow the calls outward.

---

## 8. Checklist for tonight

- [ ] Run `check_gemini.py` on exam morning; it must end with "Gemini is working" (key is already in `backend/.env`).
- [ ] Run `start.bat`, do all three demo runs once.
- [ ] Hand-calculate the ₹36,233 example once.
- [ ] Read `orchestrator.py` (lines 42–318) and `budget_tools.py` fully — examiners ask "show me where this happens".
- [ ] Laptop charged, charger packed, hotspot ready.
