from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION
from pathlib import Path

OUT = Path(__file__).with_name('WanderAgent_AI_Project_Report_and_Viva_Guide.docx')
doc = Document()
sec = doc.sections[0]
sec.top_margin, sec.bottom_margin = Inches(.72), Inches(.7)
sec.left_margin, sec.right_margin = Inches(.82), Inches(.82)

NAVY = '17324D'; TEAL = '168C8C'; PALE = 'EAF3F5'; LIGHT = 'F3F6F8'; INK = '243746'

def shade(cell, color):
    pr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), color); pr.append(shd)

def set_cell_text(cell, text, bold=False, color=INK, size=9):
    cell.text = ''
    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text)); r.bold = bold; r.font.name = 'Aptos'; r.font.size = Pt(size); r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(headers, rows, widths=None, fontsize=8.7):
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = 'Table Grid'
    t.autofit = False
    for i,h in enumerate(headers):
        set_cell_text(t.rows[0].cells[i], h, True, 'FFFFFF', fontsize); shade(t.rows[0].cells[i], NAVY)
    trPr = t.rows[0]._tr.get_or_add_trPr(); rep = OxmlElement('w:tblHeader'); rep.set(qn('w:val'),'true'); trPr.append(rep)
    for row in rows:
        cells=t.add_row().cells
        for i,val in enumerate(row):
            set_cell_text(cells[i], val, False, INK, fontsize)
            if len(t.rows)%2==0: shade(cells[i], LIGHT)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def p(text='', style=None, boldlead=None):
    para=doc.add_paragraph(style=style)
    para.paragraph_format.space_after=Pt(5)
    if boldlead and text.startswith(boldlead):
        para.add_run(boldlead).bold=True; para.add_run(text[len(boldlead):])
    else: para.add_run(text)
    return para

def bullets(items):
    for item in items:
        para=doc.add_paragraph(style='List Bullet'); para.paragraph_format.space_after=Pt(2); para.add_run(item)

def numbered(items):
    for item in items:
        para=doc.add_paragraph(style='List Number'); para.paragraph_format.space_after=Pt(2); para.add_run(item)

def h(text, level=1):
    para=doc.add_heading(text, level=level); para.paragraph_format.keep_with_next=True; return para

_page_break_used = False
def page():
    global _page_break_used
    # Keep the cover separate; let the long content flow naturally to avoid blank pages.
    if not _page_break_used:
        doc.add_page_break()
        _page_break_used = True

# Theme and page furniture
styles=doc.styles
normal=styles['Normal']; normal.font.name='Aptos'; normal.font.size=Pt(10); normal.font.color.rgb=RGBColor.from_string(INK)
normal.paragraph_format.line_spacing=1.08; normal.paragraph_format.space_after=Pt(5)
for name,size in [('Title',30),('Heading 1',19),('Heading 2',13),('Heading 3',11)]:
    s=styles[name]; s.font.name='Aptos Display' if name!='Heading 3' else 'Aptos'; s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor.from_string('000000')
    s.paragraph_format.space_before=Pt(11 if name!='Title' else 0); s.paragraph_format.space_after=Pt(5)
# Remove Word's built-in title paragraph border so the cover uses whitespace, not a rule.
title_ppr=styles['Title']._element.get_or_add_pPr()
for border in title_ppr.findall(qn('w:pBdr')): title_ppr.remove(border)
header=sec.header.paragraphs[0]; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
rr=header.add_run('WANDERAGENT AI  |  PROJECT REPORT'); rr.font.name='Aptos'; rr.font.size=Pt(8); rr.font.color.rgb=RGBColor.from_string(TEAL); rr.bold=True
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fr=footer.add_run('WanderAgent AI  •  Project Submission and Viva Guide  •  '); fr.font.size=Pt(8); fr.font.color.rgb=RGBColor.from_string('667784')
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)

# Cover
for _ in range(4): doc.add_paragraph()
cover=doc.add_paragraph(); cover.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=cover.add_run('WANDERAGENT AI'); r.bold=True; r.font.name='Aptos Display'; r.font.size=Pt(16); r.font.color.rgb=RGBColor.from_string(TEAL)
title=doc.add_paragraph(style='Title'); title.alignment=WD_ALIGN_PARAGRAPH.CENTER; title.add_run('Project Report and Viva Guide')
sub=doc.add_paragraph(); sub.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=sub.add_run('Research grounded travel planning with agentic AI'); r.font.size=Pt(14); r.font.color.rgb=RGBColor.from_string('526777')
for _ in range(2): doc.add_paragraph()
table(['SUBMISSION DETAILS',''],[
    ['Student name','____________________________________________'],
    ['Roll number / registration number','____________________________________________'],
    ['Programme / semester','____________________________________________'],
    ['Institution / department','____________________________________________'],
    ['Project guide','____________________________________________'],
    ['Academic year','____________________________________________']], [2.65,4.05], 9)
doc.add_paragraph()
tag=doc.add_paragraph(); tag.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=tag.add_run('Full system overview  •  implementation map  •  setup  •  demonstration  •  viva questions'); r.font.size=Pt(9); r.font.color.rgb=RGBColor.from_string('667784')

page(); h('How to Use This Guide')
p('This editable report is designed to support a project submission, a live demonstration, and an oral viva. Fill in the cover details and adapt institution-specific sections before submission. The technical description follows the repository implementation.')
table(['PART','WHAT IT COVERS'],[
 ['1. Executive overview','Abstract, problem, objectives, scope, and expected users'],
 ['2. System design','Architecture, request lifecycle, data sources, and agent workflow'],
 ['3. Implementation','Backend, frontend, tools, API contract, and repository map'],
 ['4. Operation and evaluation','Prerequisites, setup, demonstration checklist, limitations, and roadmap'],
 ['5. Viva preparation','Concise answers to common questions and a technical glossary']], [1.8,4.9])
h('Project at a Glance',2)
table(['ATTRIBUTE','DESCRIPTION'],[
 ['Project name','WanderAgent AI'],
 ['Project type','Full-stack AI-assisted travel planning application focused on Indian destinations'],
 ['Frontend','React with Vite and custom CSS'],
 ['Backend','Python with Flask REST endpoints'],
 ['Language model','Google Gemini through the Google GenAI Python client; optional at runtime'],
 ['Research and routing','OpenStreetMap / Nominatim, OSRM, Open-Meteo, Wikipedia; local destination knowledge and estimate engines'],
 ['Primary user value','A structured itinerary with estimated costs, budget checks, travel context, safety, packing, and eco information']], [1.7,5.0])

page(); h('1 Executive Overview')
h('Abstract',2)
p('WanderAgent AI is a web application that helps a traveler build a multi-day trip plan for destinations in India. A React interface collects trip preferences and sends them to a Flask API. The backend resolves places, gathers destination context, estimates costs with deterministic Python functions, checks a budget ceiling, and produces a day-by-day itinerary. When a Gemini API key is available, Gemini is prompted with retrieved context to synthesize the itinerary; the application also contains a deterministic itinerary builder for fallback. The response includes an execution trace, travel and weather context, accommodation and food suggestions, safety guidance, packing recommendations, and an eco estimate. Follow-up endpoints support chat-based refinement and disruption planning.')
p('The central engineering idea is to combine language-model synthesis with ordinary software tools for arithmetic and constraints. This gives the system a more inspectable workflow than a prompt-only chatbot while keeping external data and cost estimates clearly distinguishable from guaranteed bookings or live inventory.')
h('Problem Statement',2)
p('Travel planning requires combining route information, activities, weather, transport, accommodation, food, budget, and personal preferences. A conversational model can produce readable suggestions, but ungrounded outputs can include vague attractions, inconsistent arithmetic, or plans that exceed a stated budget. Travelers also need plans that can be adjusted when preferences or conditions change.')
h('Goal and Objectives',2)
bullets([
 'Provide a single interface for entering origin, destination, trip duration, travelers, budget, transport mode, travel style, and interests.',
 'Retrieve or select destination, route, weather, and points-of-interest context from the project’s provider and knowledge-base modules.',
 'Calculate cost categories in deterministic Python code and compare the estimate with a user budget.',
 'Generate a structured itinerary using Gemini when configured, and retain a deterministic fallback path.',
 'Expose the planning trace and budget result so a user can understand how the plan was assembled.',
 'Support itinerary follow-up, disruption handling, safety guidance, packing suggestions, and an eco estimate.'
])
h('Scope',2)
table(['IN SCOPE','OUTSIDE THE CURRENT SYSTEM'],[
 ['Planning assistance for Indian destinations; itinerary synthesis; estimated budget categories; suggested transport and booking links; live or cached context where providers respond.','Purchasing tickets, reserving rooms, guaranteeing provider prices or availability, live airline/rail inventory, user accounts, payment processing, and production-grade emergency dispatch.']], [3.35,3.35])
h('Intended Users',2)
p('The primary users are travelers seeking a starting itinerary and students or evaluators reviewing an applied agentic-AI project. The interface is also useful for a demonstration of multi-source retrieval, deterministic tools, constraint validation, and response rendering.')

page(); h('2 System Architecture')
p('The application is a client-server system. The browser owns form state and presentation. Flask validates key request fields, invokes the orchestrator, and returns JSON. The orchestrator calls provider adapters and local tools; it then returns a single plan object for the frontend to render.')
table(['LAYER','RESPONSIBILITY','IMPLEMENTATION'],[
 ['Presentation','Trip form, navigation, plan view, agent trace, budget view, safety, packing, eco card, chat and disruption interactions.','React components under frontend/src/components; state and page flow in App.jsx.'],
 ['API / application','HTTP endpoints, input checks, error responses, CORS, and orchestration entry points.','Flask routes in backend/app.py.'],
 ['Agent orchestration','Geocoding, research coordination, cost estimate, budget validation, plan synthesis/fallback, and add-on tools.','TravelAgentOrchestrator in backend/agent/orchestrator.py.'],
 ['Tools and providers','Deterministic expense logic, route and weather lookup, destination research, safety, disruption, packing, and eco calculations.','backend/tools and backend/providers.'],
 ['External services','Geocoding, routing, weather, encyclopedia data, and Gemini language generation.','Nominatim, OSRM, Open-Meteo, Wikipedia, Google Gemini API.']], [1.15,3.0,2.55], 8.3)
h('Request Lifecycle for Trip Planning',2)
numbered([
 'The user submits trip fields from the React planner. The frontend API service posts JSON to /api/plan-trip.',
 'Flask checks required destination, duration range, and positive budget, then calls orchestrator.plan_trip.',
 'The orchestrator geocodes origin and destination, and the ProviderManager gathers route/transit context, weather, destination knowledge, points of interest, lodging, dining, and related tips.',
 'estimate_trip_expenses computes stay, meals, local transport, activities, intercity transit, contingency, and per-person estimates using the selected assumptions.',
 'validate_budget_constraint compares the estimated total against the user’s ceiling. If over budget, the implemented revision pass switches to Budget travel style and changes Flight to Train, then recalculates and checks again.',
 'The backend asks Gemini to synthesize a JSON itinerary when configured. If generation fails or returns no usable itinerary, it calls the deterministic itinerary builder.',
 'Safety, packing, and eco tools add supplementary data; the orchestrator returns a structured response including budget summary and agent_trace.',
 'The frontend stores the response and renders the itinerary, costs, trace, and supplementary panels.'
])
h('Agentic Design in This Implementation',2)
p('The code follows a tool-oriented, staged workflow often described as ReAct: perceive inputs and context, act through research and calculation tools, reflect on a budget constraint, revise parameters when necessary, and synthesize a response. In this project, the main budget decision and first revision pass are explicit Python control flow. Gemini generates structured itinerary prose from retrieved context; it does not perform the trusted budget arithmetic. This distinction is important when explaining the implementation in a viva.')
table(['STAGE','WHAT THE SYSTEM DOES','VISIBLE EVIDENCE'],[
 ['Perception','Reads traveler preferences and resolves place names to coordinates/city context.','Request fields and trace entries.'],
 ['Research','Queries providers / local knowledge for weather, distance, transport and destination content.','Research result sections in the plan.'],
 ['Action','Runs cost estimation and supplementary deterministic tools.','Budget breakdown, safety, packing, eco output.'],
 ['Reflection','Validates total against budget; if over, revises travel style/mode and recalculates.','was_revised_by_agent and trace result.'],
 ['Synthesis','Produces structured itinerary via Gemini or deterministic fallback.','summary, itinerary array and advice.']], [1.0,3.55,2.15], 8.4)

page(); h('3 Data Sources and Core Logic')
h('Research Providers',2)
table(['SOURCE / MODULE','ROLE','VIVA-READY QUALIFICATION'],[
 ['Nominatim / GeocodingProvider','Resolves Indian place names and returns city/state/coordinates.','External service; response can be unavailable or ambiguous.'],
 ['OSRM / RoutingProvider','Provides road route distance and duration used by transit estimates.','Route outputs depend on service coverage and network response.'],
 ['Open-Meteo / WeatherProvider','Requests current conditions and precipitation context; caches responses in process.','Can fall back to a seasonal benchmark response; weather is a snapshot, not a forecast guarantee.'],
 ['WikipediaProvider','Fetches a destination summary and link.','General background source, not an official attraction authority.'],
 ['OSMPlacesProvider','Searches Nominatim for attraction and restaurant listings when local destination knowledge is absent.','Listing completeness and quality depend on OpenStreetMap coverage.'],
 ['India destination knowledge base','Provides curated destination records for supported places.','Coverage is finite; other places use dynamic lookup and fallbacks.'],
 ['TransitProvider','Calculates train, flight, bus, or cab options using distance/rate rules and booking links.','These are estimates/rules, not a live IRCTC, airline, or bus inventory feed.'],
 ['HotelProvider','Builds accommodation comparisons and search links by travel tier.','Current implementation creates templated recommendations and rates; verify the listing and price on the linked booking site.'],
 ['Gemini API','Generates a JSON itinerary from retrieved context.','Optional; requires an API key and reachable/available model. There is a deterministic itinerary fallback.']], [1.55,2.4,2.75], 7.9)
h('Budget Model',2)
p('The expense function in backend/tools/budget_tools.py calculates category estimates using the selected travel style. The current base rate table is: Budget (stay INR 1,300 per room/night, food INR 650 per adult/day, local transit INR 400 per day, activities INR 350 per adult/day); Moderate (3,200, 1,350, 850, 950); Luxury (8,500, 2,800, 2,000, 2,200). The algorithm also accounts for room count, child/senior multipliers, group transit sharing, optional budget inclusions, an intercity fare, and a 5% contingency where enabled.')
p('These values are planning assumptions encoded in the repository, not market quotations. Intercity fare inputs may be selected from distance-based estimate options; estimates should be refreshed and independently confirmed before booking. The validation function returns approved/rejected status, remaining or excess amount, and adjustment guidance.')
h('Budget Revision Behavior',2)
bullets([
 'The orchestrator first estimates the requested style and transport mode.',
 'When the total exceeds the budget, the current revision changes the style to Budget and switches Flight to Train.',
 'It recalculates and validates once after that change. The implementation does not iterate indefinitely; if the revised plan still exceeds the ceiling, the response can remain over budget with the validation status exposed.',
 'Describe this as an automatic revision pass, not as a mathematical guarantee that every trip will fit any budget.'
])
h('Fallback and Resilience',2)
p('Several provider modules catch request errors and return cached, benchmark, or locally constructed fallback content. The orchestrator can build an itinerary without Gemini. This improves demo continuity during provider outages, but also means a successful response can include estimates or fallback data. The response’s provider labels, timestamps, assumptions, and trace should be used to distinguish current external data from fallback content.')

page(); h('4 Application Features')
table(['FEATURE','USER VALUE','IMPLEMENTATION LOCATION'],[
 ['Trip planner','Captures destination, origin, duration, travelers, preferences and budget.','TripForm.jsx; App.jsx'],
 ['Agent trace','Shows steps and outcomes from research, calculation, validation and revision.','AgentTrace.jsx; orchestrator.py'],
 ['Itinerary and budget','Displays daily schedule, transport, accommodation, costs, and budget status.','ItineraryView.jsx; BudgetSummary.jsx'],
 ['Follow-up assistant','Accepts a message and current plan for a refinement response.','ChatAssistant.jsx; /api/chat-assistant'],
 ['Disruption solver','Takes the current plan plus disruption details and returns a revised plan/action guidance.','RealtimeProblemSolver.jsx; realtime_tools.py; /api/solve-problem'],
 ['Safety hub','Displays destination safety information and emergency-related guidance.','SafetyHub.jsx; safety_tools.py'],
 ['Packing checklist','Creates packing suggestions using trip duration, interests and weather context.','PackingChecklist.jsx; packing_tools.py'],
 ['Eco footprint','Displays estimated emissions/eco indicators based on distance and mode.','EcoFootprintCard.jsx; eco_tools.py'],
 ['Uniqueness inspector','Shows a project-defined comparison intended for project explanation.','UniquenessInspector.jsx; /api/uniqueness-report'],
 ], [1.25,3.2,2.25], 8.1)
h('Disruption Handling',2)
p('The disruption workflow receives the current itinerary and an issue description. The realtime tool layer classifies/handles categories such as rain, transit delay, attraction closure, budget shock, medical concern, or tourist scam, then returns recommended actions and plan changes for frontend display. Explain this as a planning aid: it does not contact emergency services, detect disruptions autonomously from sensors, or guarantee that a suggested venue is open.')
h('Safety and Eco Information',2)
p('Safety and sustainability are supplementary planning estimates. The application can show local safety guidance and emergency contacts, and calculate an eco indicator from route distance, transport mode, party size, and duration. Treat emergency contact details as requiring verification for the current location and date. Treat emissions as modelled estimates with assumptions, not audited carbon accounting.')

page(); h('5 API and Repository Reference')
h('REST API',2)
table(['METHOD AND PATH','PURPOSE','TYPICAL INPUT / OUTPUT'],[
 ['GET /api/health','Backend health and whether Gemini configuration is detected.','Returns status, service and mode.'],
 ['GET /api/destinations','Popular Indian destination presets.','Returns popular destination array.'],
 ['GET /api/destinations/search?q=...','Searches a place name through geocoding.','Returns result list and coordinates when found.'],
 ['POST /api/transit-options','Calculates intercity options for two places.','Input origin, destination, travelers; returns transit options.'],
 ['GET /api/live-weather?destination=...','Gets current weather context.','Returns weather data or an error status.'],
 ['POST /api/plan-trip','Runs the main planning workflow.','Input destination, origin, dates/duration, travelers, style, mode, budget, interests; output plan JSON.'],
 ['POST /api/chat-assistant','Processes a follow-up against the current plan.','Input current_plan and message.'],
 ['POST /api/solve-problem','Runs a disruption response against an active plan.','Input current_plan plus disruption fields.'],
 ['GET /api/uniqueness-report','Returns project-defined comparison content for inspection.','Returns report object.']], [2.15,2.35,2.2], 8)
h('Main Plan Response',2)
p('The main response includes status, route and party details, revised travel style/mode, summary, season and tips, weather, transit options, accommodation suggestions, foods, itinerary days, budget_summary, agent_trace, safety_info, packing_list, and eco_info. Use browser developer tools or the Flask response to demonstrate that the UI is rendering structured JSON rather than a single free-form answer.')
h('Repository Map',2)
table(['PATH','PURPOSE'],[
 ['backend/app.py','Flask API routes and request validation.'],
 ['backend/config.py and backend/.env.example','Environment configuration, model identifiers, and key template.'],
 ['backend/agent/orchestrator.py','Main flow, Gemini request, fallback itinerary, chat and disruption orchestration.'],
 ['backend/agent/prompts.py','Language-model instructions and itinerary JSON structure.'],
 ['backend/providers/','Geocoding, routing, transit, weather, Wikipedia, places, hotels, and provider coordination.'],
 ['backend/tools/','Budget, travel, realtime, safety, packing, and eco calculations.'],
 ['backend/data/travel_benchmarks.json','Travel benchmark data.'],
 ['frontend/src/App.jsx','Application navigation/state and top-level flow.'],
 ['frontend/src/components/','Trip form and rendered feature panels.'],
 ['frontend/src/services/api.js','Browser API calls and backend health fallback.'],
 ['frontend/vite.config.js','Vite development server and /api proxy to Flask port 5000.'],
 ['start.bat','Windows helper that starts backend and Vite in separate terminals.']], [2.5,4.2], 8.3)

page(); h('6 Setup and Runbook')
h('Prerequisites',2)
bullets(['Python 3.10 or later (the repository README names Python 3.10+).','Node.js and npm compatible with the Vite version declared in frontend/package.json (Node.js 18+ is listed in the README; use a current supported Node release if the installed Vite version requires it).','Network access for provider calls.','Optional: a Google Gemini API key for model-based itinerary synthesis. Without it, the backend attempts its deterministic itinerary path.'])
h('Backend Setup',2)
for line in ['cd backend','python -m venv venv',r'.\venv\Scripts\Activate.ps1','pip install -r requirements.txt','Copy-Item .env.example .env  # then edit .env and set GEMINI_API_KEY','python app.py']:
    para=doc.add_paragraph(); para.paragraph_format.left_indent=Inches(.22); para.paragraph_format.space_after=Pt(2)
    run=para.add_run(line); run.font.name='Consolas'; run.font.size=Pt(9); run.font.color.rgb=RGBColor.from_string(NAVY)
p('The Flask API uses port 5000 by default. Confirm backend availability at http://127.0.0.1:5000/api/health.')
h('Frontend Setup',2)
for line in ['cd frontend','npm install','npm run dev']:
    para=doc.add_paragraph(); para.paragraph_format.left_indent=Inches(.22); para.paragraph_format.space_after=Pt(2)
    run=para.add_run(line); run.font.name='Consolas'; run.font.size=Pt(9); run.font.color.rgb=RGBColor.from_string(NAVY)
p('Vite serves the UI at http://localhost:5173 and proxies /api calls to Flask on 127.0.0.1:5000. From the repository root on Windows, start.bat can open both services in separate command windows.')
h('Configuration and Security',2)
bullets([
 'Store GEMINI_API_KEY in backend/.env; do not put the key in frontend code or commit the .env file.',
 'The repository .gitignore excludes .env files and common Python/Node build artifacts. Keep backend/.env.example as a placeholder only.',
 'Flask CORS is currently configured with wildcard origins for /api/*; this is convenient in development and should be restricted before public deployment.',
 'The Flask development server and debug configuration are for local development, not production hosting.',
 'External providers may have usage policies, rate limits, caching behavior, or availability changes; review provider terms before deployment.'
])
h('Quick Demonstration Checklist',2)
bullets([
 'Start the backend and frontend; verify the backend status indicator.',
 'Choose an origin and Indian destination, set a short trip duration, party size, travel style, transport mode, and budget.',
 'Generate a plan and point out the trace, researched context, itinerary, and itemized budget.',
 'Repeat with a deliberately constrained budget to demonstrate the revision status and updated estimates.',
 'Use the follow-up assistant or disruption solver with the generated plan, then show the updated response.',
 'Open safety, packing, eco, and uniqueness panels and explain how their inputs differ.',
 'For a credible demonstration, disclose when a displayed price or listing is an estimate, generated template, or fallback.'
])

page(); h('7 Evaluation, Limits, and Future Work')
h('Evaluation Plan',2)
p('Use reproducible scenarios and inspect both API JSON and the UI. Record the date, inputs, whether Gemini was configured, provider status, budget assumptions, and observed outcome. The checklist below is a proposed evaluation plan; it does not claim that these scenarios have already been executed.')
table(['SCENARIO','WHAT TO CHECK'],[
 ['Valid normal trip','Plan response is structured; expected itinerary days, budget categories and trace are present.'],
 ['Missing destination / invalid duration / nonpositive budget','API returns an informative 4xx response for the validated cases.'],
 ['Over-budget request','Revision flag/trace appears; recalculated budget and final validation are visible; note if still over ceiling.'],
 ['Gemini key missing or model request fails','Fallback itinerary is returned where destination research permits; UI remains usable.'],
 ['External provider unavailable','Fallback/cache behavior is visible and response errors are handled; do not present fallback as fresh live data.'],
 ['Follow-up and disruption requests','Current plan is accepted and returned with relevant response fields or a clear error.'],
 ['Small and larger traveler groups','Room count, per-person estimate and group-related budget calculations are plausible.']], [2.0,4.7], 8.3)
h('Known Limitations',2)
bullets([
 'Fare, hotel, meal, activity and local transport values are estimates and may differ from actual prices, availability, taxes, schedules or booking conditions.',
 'The HotelProvider constructs templated listing names and rate tiers with search links; the application does not verify live hotel inventory or those generated review statistics.',
 'TransitProvider uses distance and rate rules; it does not query a live railway timetable, airline fare feed, or booking inventory.',
 'OSM listings can be sparse or incomplete; local knowledge-base coverage is limited and fallback content may be used.',
 'Weather is current/near-term context, not a guarantee for the full trip period; provider failures may invoke benchmark content.',
 'The budget revision makes one automatic revision pass and may still leave a plan above budget.',
 'Gemini output can fail parsing or ignore parts of the requested structure; fallback generation exists, but output quality still needs scenario review.',
 'The app has no authentication, persistent trip storage, deployment configuration, booking/payment workflow, or automated test suite in the repository inventory.'
])
h('Recommended Future Enhancements',2)
bullets([
 'Replace synthetic price rules and templated lodging with licensed, attributable, live inventory sources and display freshness timestamps.',
 'Add provider provenance per field, request IDs, structured logs, retries with backoff, and explicit user-visible fallback labels.',
 'Improve budget revision using a bounded strategy that considers duration, inclusions, alternatives and final infeasibility explanations.',
 'Add automated unit and API tests for calculations, schema validation, provider failure paths, and endpoint behavior.',
 'Validate Gemini responses with Pydantic or JSON schema and sanitize user input; add rate limiting and production CORS configuration.',
 'Add persistence/export, accessibility review, localization, and deployment documentation after core data quality is improved.'
])

page(); h('8 Viva Questions and Suggested Answers')
qas=[
 ('What problem does the project solve?','It reduces the effort of assembling a trip plan across route, activities, travel context and budget. It returns a structured itinerary and exposes how the system produced it.'),
 ('Why call it agentic AI?','The backend coordinates tools, observes retrieved context, applies a budget constraint, revises selected parameters when over budget, and then synthesizes a result. The agentic aspect is the tool-and-control workflow, not merely the presence of an LLM.'),
 ('What is ReAct?','Reason and Act is a pattern where a model or controller alternates reasoning with actions such as tool calls and uses observations to guide later steps. Here the major stages are implemented as orchestrator control flow and tool calls.'),
 ('Which part is deterministic?','Cost estimation, budget comparison, provider coordination, and the budget revision pass are ordinary Python logic. Gemini is used for itinerary synthesis when configured.'),
 ('Does the LLM calculate the budget?','No. The budget tool calculates categories and total; the result is supplied as context for itinerary synthesis.'),
 ('What happens without a Gemini API key?','The backend detects whether a usable key is configured. It can use the deterministic itinerary builder when model synthesis is unavailable.'),
 ('How does the budget correction work?','It first estimates the requested plan. If the budget fails, it changes the style to Budget and changes Flight to Train, recalculates, and validates again. It is a single revision pass and not a guarantee that every plan fits.'),
 ('Are transit prices live?','No. The current transit provider estimates costs from route distance and encoded rate rules and returns booking links. It does not retrieve live seat availability or quoted fares.'),
 ('Are hotel listings verified and live?','The hotel module currently creates templated comparison entries and search links. Names, ratings and prices must be checked against a live booking source; they should be presented as generated estimates, not verified inventory.'),
 ('How are third-party services used?','Nominatim resolves place names; OSRM supplies road routing; Open-Meteo provides weather context; Wikipedia supplies background; OpenStreetMap search can supply place candidates; Gemini optionally synthesizes the itinerary.'),
 ('How does fallback behavior help?','It lets the application return a plan when an external source or model fails. The tradeoff is that a fallback may be less current or less specific, so provenance should be visible.'),
 ('How does the frontend talk to Flask?','The frontend uses fetch calls in services/api.js. During development Vite proxies /api to Flask on port 5000.'),
 ('What is the main API endpoint?','POST /api/plan-trip. It accepts trip preferences and returns the structured plan, budget, trace and supplementary recommendations.'),
 ('What does the agent trace show?','The trace records stages such as route discovery, research, deterministic cost estimation, validation, revision and synthesis, with action/thought/result text.'),
 ('What are the most important limitations?','Several prices are rule-based estimates, hotel recommendations are templated, provider responses can fail or be incomplete, and the one-pass budget revision can remain above budget.'),
 ('How would you test it?','Use unit tests for budget arithmetic and edge cases, API tests for validation and response shapes, and integration scenarios with mocked providers for success and failure paths. Then run a small live demo and separately verify any external price or listing.'),
 ('How are API keys protected?','The key is read server-side from backend/.env via python-dotenv and the repository ignores .env. It should never be included in client code or committed.'),
 ('Is this production ready?','It is a demonstrator. Production use would require live and licensed travel data, restricted CORS, authentication/rate limiting as appropriate, robust observability, tests, deployment hardening, and clearer source freshness.'),
 ('What does the disruption solver do?','It accepts the active plan and a user-described disruption, applies contingency tools and returns suggested plan changes and actions. It is not an autonomous emergency-response service.'),
 ('What would you improve first?','I would prioritize data provenance and replacing templated travel prices/listings with licensed live sources, then add automated tests and robust schema validation.')]
for question,answer in qas:
    h(question,3); p(answer)

page(); h('9 Glossary and Submission Checklist')
table(['TERM','MEANING IN THIS PROJECT'],[
 ['Agent orchestrator','Backend controller that coordinates research providers, tools, constraints, fallback and response assembly.'],
 ['Deterministic tool','A normal function with defined inputs and calculations, such as the budget estimator.'],
 ['Grounding','Supplying retrieved context to generation so the answer can use project/provider evidence.'],
 ['Fallback','Alternative output path used when a provider or Gemini generation is unavailable or unusable.'],
 ['Provider','Adapter module responsible for requesting or constructing one type of travel context.'],
 ['Constraint validation','Checking whether a computed plan estimate satisfies a rule, here the user budget ceiling.'],
 ['Structured output','A response represented as fields and arrays in JSON rather than unstructured prose.'],
 ['CORS','Browser security mechanism controlling which web origins may call a server.']], [1.7,5.0], 8.5)
h('Before Submission',2)
bullets([
 'Complete the cover page and add institution-mandated declaration, acknowledgement, certificate, or references if required.',
 'Capture screenshots from the actual running application and insert them in the institution’s required format.',
 'Run the evaluation scenarios yourself and record actual results; do not report the proposed checklist as completed testing.',
 'Check current provider terms, model availability, and real prices before presenting a live demo.',
 'Review every generated recommendation and redact API keys, personal data, and terminal secrets from screenshots.',
 'Keep the source repository and this report aligned if code changes before final submission.'
])
h('Implementation Reference',2)
p('Primary evidence for this guide is the project source under backend/ and frontend/src/, the root README.md, backend/requirements.txt, frontend/package.json, backend/.env.example, frontend/vite.config.js, and start.bat. For questions about actual behavior, inspect the referenced implementation and run the application in the intended environment.')

doc.core_properties.title='WanderAgent AI Project Report and Viva Guide'
doc.core_properties.subject='Full project overview, implementation guide, setup instructions, evaluation plan and viva preparation'
doc.core_properties.author=''
doc.save(OUT)
print(OUT)
