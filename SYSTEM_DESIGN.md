# WanderAgent system design

## Trek planning

The browser resolves named treks before submitting the city form. The catalogue in `frontend/src/data/treks.js` stores example stages, route variants, editorial effort bands and operator or tourism references. The lazy-loaded planner adds country guidance and external links. It works independently of the city API and model. Changes to access, timing or permit rules require source review and a web release.

The origin field accepts Indian localities as free text. On explicit lookup, the browser sends the town name to Open-Meteo geocoding, limits results to populated places in India and presents the matches for selection. OSRM receives town and Indian transfer point coordinates when the traveller asks for a drive estimate. A suggested day count rounds up eight-hour driving blocks and adds one adjustable international transfer day. It excludes delays, traffic, rest stops and route closures. Applying it changes travel days only. All transfer coordinates are approximate.

The conditions panel fetches two independent sources on request. Open-Meteo provides model data at a fixed reference location for each trek. It never uses a device location. Only matching calendar days are labelled as overlapping the trip. Flask serves /api/treks/notices/<region> from an allowlist of official sources. The endpoint reads bounded HTML without following redirects, extracts headline text, and permits five minutes of shared caching. National SACHET matches for Himachal and Kashmir are partial keyword matches. Bhutan and Nepal publish national notices with varying coverage and publication dates. An empty list or provider failure gives no evidence of trail access. Recheck source parsing against live pages before releases.

The planner prepares external flight and gateway hotel searches using the itinerary dates. Confirm fares, rooms, transport connections and trail services at the provider. Traveller confirmations are self-reported. Changes to the plan clear them. No inventory or booking credentials are required. Public providers have rate limits and no availability guarantee.

Share links contain only the route slug. Tab storage holds travel dates, connections, confirmations and origin per route. Device storage holds saved routes and completion by route, stage index and stop name. Repeated stops stay independent. Preserve route slugs across revisions and review progress keys if reordering stages. Exported text includes the origin, dates, links and traveller confirmations.

GPS collection starts on request and stops on tab hide, error, stale signal or unmount. Device fixes and imported GPX stay in component memory. Rejected fixes, short movements and two-minute gaps limit spurious distance. The overview preserves GPX segment breaks and does not provide directions or confirm a safe route. Export before leaving the page. GPX exports contain precise location and time. No rescue service or background monitoring is provided.

## Request flow

```mermaid
flowchart TD
    Browser[React client] -->|GET /api/guides| Directory[Flask directory with ETag]
    Directory --> Snapshot[(Versioned listings.json)]
    Browser -->|Trek slug or alias| Trek[Local route catalogue]
    Trek --> Calendar[Travel days plus fixed stages plus reserve and return]
    Calendar --> File[Offline text export]
    Calendar --> Browser
    Browser -->|POST /api/plan-trip| Validator[Validate dates, group and budget]
    Validator --> Resolver[Resolve destination and Indian origin]
    Resolver -->|Listed| Schedule[Schedule curated sights]
    Schedule --> Snapshot
    Resolver -->|Extended India| Agent[Research and budget planner]
    Agent --> Providers[OSM, OSRM and Open-Meteo]
    Agent --> Estimator[Expense calculation and budget checks]
    Agent --> Guard[Check generated names and structure]
    Guard -->|Missing or invalid| Fallback[Deterministic itinerary]
    Schedule --> Browser
    Agent --> Browser
    Browser -->|Explicit click| Operator[Tourism, transport, venue or map website]
```

The web and API projects deploy independently from main. Set VITE_API_BASE_URL on the web project to the API origin including /api. Local Vite proxies /api to Flask. The listed path works without a model key or remote research calls for locally known origins. Other Indian origins depend on geocoding. No service here sells tickets or confirms bookings.

## Data contract

- GET /api/guides returns reviewed, travel and guides. City centres are approximate and intended only for sorting or weather queries. The names and links are an editorial snapshot. A source establishes that a place is listed, without certifying availability, accessibility, dietary suitability or price.
- POST /api/plan-trip accepts mode listed or extended, destination, starting_location, duration_days, travelers, total_budget and optional preferences. Both dates are inclusive ISO calendar dates. A same-day trip has zero nights. The supported range is 1–30 days and 1–50 travellers with an adult or senior. Pass currency INR or USD. With no mode specified the API retains extended India behaviour for existing clients. Known Nepal and Bhutan destinations always use listed guides.
- Listed plans return itinerary days containing places, the full guide, travel sources and a budget ceiling. Missing prices and budget feasibility are null. The browser totals quotes in minor units. Excluded categories and single-day accommodation do not count. It never adds a price for an unknown item.
- Extended plans use the older morning, afternoon and evening schema. Domestic transport is estimated by distance. Confirm actual services, connections and prices. USD conversion uses a configured fixed rate. The automated planner may reduce tiers to meet the ceiling. The budget tool records posted expenses without assuming unconfirmed savings.
- Invalid planning inputs return 400. Large POST bodies return 413. Unavailable current weather returns 503. The UI limits wait times and cancels a pending plan on navigation. Model name checks cannot verify every generated sentence.
- International plans omit domestic emergency, transport and disruption tools. Extended India content includes static safety and accessibility information that has not been independently audited.

## State and privacy

The current plan, form snapshot and quotes live in sessionStorage for the tab. Making a new plan replaces them. Saved and visited markers live in localStorage keyed by country, town, category and name. Clearing site data removes them. There is no account sync, background tracking or public trip URL. A fresh #results visit without a plan opens the form.

Near me only runs after a click and browser permission. The directory sorts locally by great-circle distance to approximate town centres. Clearing the location or leaving that page discards the fix. Map links open external searches. The separate extended India nearby-essentials feature sends coordinates to Flask for an OpenStreetMap lookup.

## Operations and tests

Run from the repository root with dependencies installed.

```powershell
Push-Location backend
venv/Scripts/python.exe -m unittest discover -s tests -v
Pop-Location
Push-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
Pop-Location
```

The Python suite mocks external requests and disables Gemini. The scheduling matrix covers each guide, 1–30 days and three accessibility settings. Node checks dates, place identity, storage failures, distances and financial arithmetic. Neither suite verifies third-party uptime.

Before a release, check the source pages for any changed listings, update the review date, run both suites and inspect the mobile layout. After release, check both Vercel production aliases against the expected Git SHA. Smoke-test /api/health, /api/guides and one plan per country. Test the extended India flow separately. For rollback, restore the previous compatible pair of deployments and verify both aliases.

## Scaling beyond the directory

For live inventory, onboard authorized operator feeds with stable property, route and rate identifiers. Store provider timestamps, occupancy, taxes, cancellation terms, currency and expiry separately from descriptive listings. Refuse stale quotes at checkout. Keep source history and review queues for renamed or closed venues. Introduce a shared cache and request limits before scaling public geocoding traffic beyond a single worker. Track provider timeouts and plan failures by country and mode without logging raw trip bodies or GPS coordinates. These integrations and operational controls remain future work.
