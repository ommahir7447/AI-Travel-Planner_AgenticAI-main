import { treks, matchTrek } from "../data/treks";
import { quantity, todayInIndia, shiftDate, tripDays, matchingGuide } from "../services/trips";
import React, { useState, useEffect, useRef } from "react";
import {
  MapPin,
  Calendar,
  Users,
  Wallet,
  ArrowRight,
  Compass,
  Train,
  Utensils,
  Accessibility,
  Tag,
  Loader2,
} from "lucide-react";

// Approximate fixed exchange rate; keep in sync with USD_TO_INR in backend/config.py.
const USD_TO_INR = 85;

const POPULAR_DESTINATIONS = [
  { name: "Udaipur, Rajasthan", defaultBudget: 16000 },
  { name: "Goa (North & South)", defaultBudget: 22000 },
  { name: "Jaipur, Rajasthan", defaultBudget: 15000 },
  { name: "Kerala (Kochi & Munnar)", defaultBudget: 25000 },
  { name: "Manali, Himachal Pradesh", defaultBudget: 20000 },
  { name: "Mumbai, Maharashtra", defaultBudget: 18000 },
  { name: "Delhi, India", defaultBudget: 16000 },
  { name: "Varanasi, Uttar Pradesh", defaultBudget: 14000 },
];

const POPULAR_ORIGINS = ["Mumbai", "Delhi", "Bengaluru", "Ahmedabad", "Pune", "Kolkata"];

const AVAILABLE_INTERESTS = [
  "Heritage & Forts",
  "Lakes & Waterfronts",
  "Authentic Local Food",
  "Street Bazaars & Shopping",
  "Temples & Spirituality",
  "Nature & Mountains",
  "Sunset Photography",
  "Adventure & Treks"
];

export default function TripForm({ onSubmit, isLoading, initialDestination, catalog, onRetry, draft }) {
  // A destination picked on the landing page pre-fills the form; the user then only adds where they start from.
  const pickedDestination = POPULAR_DESTINATIONS.find((d) => d.name === initialDestination);
  const [destination, setDestination] = useState(initialDestination || "Udaipur, Rajasthan");
  const [startingLocation, setStartingLocation] = useState(draft?.starting_location ?? (initialDestination ? "" : "Mumbai"));
  const originInputRef = useRef(null);
  useEffect(() => {
    if (initialDestination) originInputRef.current?.focus({ preventScroll: true });
  }, [initialDestination]);
  
  // Date handling
  const today = todayInIndia();
  const [departureDate, setDepartureDate] = useState(draft?.departure_date || today);
  const [returnDate, setReturnDate] = useState(draft?.return_date || shiftDate(today, 3));
  const durationDays = tripDays(departureDate, returnDate);
  const [extended, setExtended] = useState(draft?.mode === "extended");
  const trek = matchTrek(destination);
  const guide = matchingGuide(catalog?.guides || [], destination);
  const listed = guide && (guide.country !== "India" || !extended);

  // Traveler demographics
  const [adults, setAdults] = useState(draft?.adults ?? 2);
  const [children, setChildren] = useState(draft?.children ?? 0);
  const [seniors, setSeniors] = useState(draft?.seniors ?? 0);

  // Financials & Style
  const [budget, setBudget] = useState(draft?.total_budget ?? pickedDestination?.defaultBudget ?? 16000);
  const [currency, setCurrency] = useState(draft?.currency ?? "INR");
  const [travelStyle, setTravelStyle] = useState(draft?.travel_style ?? "Moderate");
  const [transportMode, setTransportMode] = useState(draft?.transport_mode ?? "Train");
  
  // Food & Accessibility
  const [foodPreference, setFoodPreference] = useState(draft?.food_preference ?? "Vegetarian / Jain requested");
  const [accessibility, setAccessibility] = useState(draft?.accessibility ?? "Standard");
  const [selectedInterests, setSelectedInterests] = useState(draft?.interests ?? [
    "Heritage & Forts",
    "Lakes & Waterfronts",
    "Authentic Local Food"
  ]);

  // Budget Inclusions
  const [includeIntercity, setIncludeIntercity] = useState(draft?.budget_inclusions?.intercity_transit ?? true);
  const [includeStay, setIncludeStay] = useState(draft?.budget_inclusions?.accommodation ?? true);
  const [includeMeals, setIncludeMeals] = useState(draft?.budget_inclusions?.meals ?? true);
  const [includeActivities, setIncludeActivities] = useState(draft?.budget_inclusions?.activities ?? true);

  const totalTravelers = adults + children + seniors;

  const toggleInterest = (interest) => {
    if (selectedInterests.includes(interest)) {
      setSelectedInterests(selectedInterests.filter((i) => i !== interest));
    } else {
      setSelectedInterests([...selectedInterests, interest]);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (trek) return onSubmit({ trek, origin: startingLocation.trim(), date: departureDate });
    onSubmit({
      mode: listed ? "listed" : "extended",
      destination: destination.trim(),
      starting_location: startingLocation.trim(),
      departure_date: departureDate,
      return_date: returnDate,
      duration_days: durationDays,
      travelers: totalTravelers,
      adults,
      children,
      seniors,
      total_budget: Number(budget),
      currency,
      travel_style: travelStyle,
      transport_mode: transportMode,
      food_preference: foodPreference,
      interests: selectedInterests,
      accessibility,
      include_intercity_transit: includeIntercity,
      budget_inclusions: {
        intercity_transit: includeIntercity,
        accommodation: includeStay,
        meals: includeMeals,
        activities: includeActivities,
        local_transport: true,
        contingency: true
      }
    });
  };

  return (
    <div className="glass-card" id="trip-planner-form-card">
      <div style={{ marginBottom: "1.5rem" }}>
        <h2 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.3rem" }}>
          Plan a trip that feels like yours
        </h2>
        <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
          Tell us where you’re going and what matters to you. We’ll shape a practical itinerary around your dates, group and budget.
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        <div className="directory-pick">
          <label className="form-label" htmlFor="guide-select">Listed destinations & treks</label>
          <select className="input-box" id="guide-select" value={trek?.name || guide?.city || ""}
            onChange={e => {
              const g = catalog?.guides?.find(item => item.city === e.target.value);
              setDestination(g ? g.city + ", " + g.country : e.target.value);
              setExtended(false);
            }}>
            <option value="">Enter another Indian destination below</option>
            <optgroup label="Trekking itineraries">
              {treks.map(t => <option key={t.slug} value={t.name}>{t.name}, {t.country}</option>)}
            </optgroup>
            {["India", "Nepal", "Bhutan"].map(name => <optgroup label={name} key={name}>
              {catalog?.guides?.filter(g => g.country === name).map(g =>
                <option key={g.city} value={g.city}>{g.city}, {g.country}</option>)}
            </optgroup>)}
          </select>
          {trek ? <p>{trek.name} · {trek.country} · {trek.stages.length} days from {trek.gateway}, plus travel from India.
            Adjust your travel days on the next screen.</p> : !catalog ? <p role="status">Loading listings…</p> : catalog.error ?
            <p role="alert">Directory unavailable. <button className="pill-btn" type="button" onClick={onRetry}>Retry listings</button></p> :
            <p>{listed ? "Only linked listings. Arrange your days and track operator quotes. No live rates or bookings." :
              "Extended India planner with budget estimates and community suggestions. Choose a listed city above for official sources."}</p>}
          {guide?.country === "India" && <label><input type="checkbox" checked={extended}
            onChange={e => setExtended(e.target.checked)}/> Use extended India planner with estimates and trip tools</label>}
        </div>
        <div className="form-grid">
          {/* Starting Location */}
          <div className="form-group">
            <label className="form-label" htmlFor="origin-input">
              <Compass size={15} color="var(--primary)" /> Starting City / Origin
            </label>
            <input
              id="origin-input"
              ref={originInputRef}
              className="input-box"
              type="text"
              maxLength={120}
              value={startingLocation}
              onChange={(e) => setStartingLocation(e.target.value)}
              placeholder="e.g. Mumbai, Delhi, Bengaluru"
              required
            />
            <div className="quick-pills">
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", alignSelf: "center" }}>Popular:</span>
              {POPULAR_ORIGINS.map((city) => (
                <button
                  key={city}
                  type="button"
                  className={`pill-btn ${startingLocation === city ? "active" : ""}`}
                  onClick={() => setStartingLocation(city)}
                >
                  {city}
                </button>
              ))}
            </div>
          </div>

          {/* Destination */}
          <div className="form-group">
            <label className="form-label" htmlFor="destination-input">
              <MapPin size={15} color="var(--accent-cyan)" /> Destination City / Region / Trek
            </label>
            <input
              id="destination-input"
              className="input-box"
              type="text"
              maxLength={120}
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="e.g. Jaipur, Annapurna Base Camp, EBC"
              required
            />
            <div className="quick-pills">
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", alignSelf: "center" }}>Top:</span>
              {POPULAR_DESTINATIONS.map((dest) => (
                <button
                  key={dest.name}
                  type="button"
                  className={`pill-btn ${destination === dest.name ? "active" : ""}`}
                  onClick={() => {
                    setDestination(dest.name);
                    setExtended(false);
                    setBudget(currency === "INR" ? dest.defaultBudget : Math.round(dest.defaultBudget / USD_TO_INR));
                  }}
                >
                  {dest.name.split(",")[0].split(" ")[0]}
                </button>
              ))}
            </div>
          </div>

          {/* Calendar Dates */}
          <div className="form-group">
            <label className="form-label" htmlFor="departure-date">
              <Calendar size={15} color="var(--accent-amber)" /> Departure Date
            </label>
            <input
              id="departure-date"
              className="input-box"
              type="date"
              min={today}
              value={departureDate}
              onChange={(e) => {
                const date = e.target.value;
                setDepartureDate(date);
                if (date && (returnDate < date || tripDays(date, returnDate) > 30)) {
                  setReturnDate(shiftDate(date, durationDays >= 1 && durationDays <= 30 ? durationDays - 1 : 3));
                }
              }}
              required
            />
          </div>

          {!trek && <>
          <div className="form-group">
            <label className="form-label" htmlFor="return-date">
              <Calendar size={15} color="var(--accent-amber)" /> Return Date {durationDays >= 1 && `(${quantity(durationDays, "day")} · ${quantity(durationDays - 1, "night")})`}
            </label>
            <input
              id="return-date"
              className="input-box"
              type="date"
              min={departureDate || today}
              max={shiftDate(departureDate, 29)}
              value={returnDate}
              onChange={(e) => setReturnDate(e.target.value)}
              required
            />
          </div>

          {/* Traveler Demographics */}
          <div className="form-group" style={{ gridColumn: "span 2" }}>
            <label className="form-label">
              <Users size={15} color="var(--accent-cyan)" /> Traveler Breakdown ({totalTravelers} Total)
            </label>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.75rem" }}>
              <div style={{ background: "rgba(15, 22, 36, 0.8)", padding: "0.6rem 0.85rem", borderRadius: "var(--radius-md)", border: "1px solid var(--border-subtle)" }}>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Adults (12–59 yrs)</div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: "0.25rem" }}>
                  <button type="button" className="pill-btn" aria-label="Remove one adult" onClick={() => setAdults(Math.max(seniors ? 0 : 1, adults - 1))}>-</button>
                  <span style={{ fontWeight: 700, fontSize: "1rem" }}>{adults}</span>
                  <button type="button" className="pill-btn" disabled={totalTravelers >= 50} aria-label="Add one adult" onClick={() => setAdults(adults + 1)}>+</button>
                </div>
              </div>

              <div style={{ background: "rgba(15, 22, 36, 0.8)", padding: "0.6rem 0.85rem", borderRadius: "var(--radius-md)", border: "1px solid var(--border-subtle)" }}>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Children (2-11 yrs)</div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: "0.25rem" }}>
                  <button type="button" className="pill-btn" aria-label="Remove one child" onClick={() => setChildren(Math.max(0, children - 1))}>-</button>
                  <span style={{ fontWeight: 700, fontSize: "1rem" }}>{children}</span>
                  <button type="button" className="pill-btn" disabled={totalTravelers >= 50} aria-label="Add one child" onClick={() => setChildren(children + 1)}>+</button>
                </div>
              </div>

              <div style={{ background: "rgba(15, 22, 36, 0.8)", padding: "0.6rem 0.85rem", borderRadius: "var(--radius-md)", border: "1px solid var(--border-subtle)" }}>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Seniors (60+ yrs)</div>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: "0.25rem" }}>
                  <button type="button" className="pill-btn" aria-label="Remove one senior" onClick={() => setSeniors(Math.max(adults ? 0 : 1, seniors - 1))}>-</button>
                  <span style={{ fontWeight: 700, fontSize: "1rem" }}>{seniors}</span>
                  <button type="button" className="pill-btn" disabled={totalTravelers >= 50} aria-label="Add one senior" onClick={() => setSeniors(seniors + 1)}>+</button>
                </div>
              </div>
            </div>
          </div>

          {/* Total Budget & Preferred Transit */}
          <div className="form-group">
            <label className="form-label" htmlFor="budget-input">
              <Wallet size={15} color="var(--accent-emerald)" /> Total Trip Budget Ceiling
            </label>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <select
                className="input-box"
                style={{ width: "95px", flexShrink: 0 }}
                value={currency}
                onChange={(e) => {
                  const next = e.target.value;
                  // Convert the typed budget so switching currency keeps roughly the same amount
                  // (approximate rate; the backend uses the same fixed rate).
                  const amount = Number(budget) || 0;
                  if (next === "USD" && currency === "INR") setBudget(Math.max(0.01, Math.round(amount / USD_TO_INR * 100) / 100));
                  if (next === "INR" && currency === "USD") setBudget(Math.round(amount * USD_TO_INR * 100) / 100);
                  setCurrency(next);
                }}
              >
                <option value="INR">INR (₹)</option>
                <option value="USD">USD ($)</option>
              </select>
              <input
                id="budget-input"
                className="input-box"
                type="number"
                min="0.01"
                step="0.01" max={1000000000}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="Budget limit for all travelers"
                required
              />
            </div>
          </div>

          {!listed && <div className="form-group">
            <label className="form-label" htmlFor="transport-select">
              <Train size={15} color="var(--accent-cyan)" /> Preferred Intercity Mode
            </label>
            <select
              id="transport-select"
              className="input-box"
              value={transportMode}
              onChange={(e) => setTransportMode(e.target.value)}
            >
              <option value="Train">Train (Indian Railways - Sleeper / 3AC / 2AC)</option>
              <option value="Flight">Domestic flight</option>
              <option value="Bus">Intercity AC Sleeper Bus (Volvo / BharatBenz)</option>
              <option value="Self-Drive">Self-Drive / Outstation Cab</option>
            </select>
          </div>}

          {/* Food Preferences & Accessibility */}
          <div className="form-group">
            <label className="form-label">
              <Utensils size={15} color="#ec4899" /> Food & Dietary Preference
            </label>
            <select
              className="input-box"
              value={foodPreference}
              onChange={(e) => setFoodPreference(e.target.value)}
            >
              <option value="Vegetarian / Jain requested">Vegetarian / Jain requested</option>
              <option value="Authentic Regional Cuisine & Thalis">Authentic Regional Specialities & Thalis</option>
              <option value="Non-Vegetarian & Seafood">Non-Vegetarian & Coastal / Meat Specialities</option>
              <option value="Multi-Cuisine / Flexible">Multi-Cuisine / Flexible</option>
            </select>
          </div>

          <div className="form-group">
            <label className="form-label">
              <Accessibility size={15} color="#a855f7" /> Accessibility Requirements
            </label>
            <select
              className="input-box"
              value={accessibility}
              onChange={(e) => setAccessibility(e.target.value)}
            >
              <option value="Standard">Standard Pace (Walking & Ghat Stairs)</option>
              <option value="Senior-Friendly">Senior-Friendly (Minimal Stairs & Easy Drops)</option>
              <option value="Wheelchair Accessible">Wheelchair / Elevator Accessible Priority</option>
            </select>
          </div>
          </>}
        </div>

        {!trek && <>
        {/* Budget Inclusions Checkboxes */}
        <div style={{ background: "rgba(15, 22, 36, 0.6)", padding: "1rem", borderRadius: "var(--radius-md)", border: "1px solid var(--border-subtle)", marginBottom: "1.5rem" }}>
          <div style={{ fontSize: "0.82rem", fontWeight: 700, color: "var(--text-secondary)", marginBottom: "0.6rem", textTransform: "uppercase" }}>
            Budget Inclusions (What should count against your total budget ceiling?)
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "0.6rem", fontSize: "0.85rem" }}>
            <label style={{ display: "flex", alignItems: "center", gap: "0.45rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={includeIntercity}
                onChange={(e) => setIncludeIntercity(e.target.checked)}
                style={{ accentColor: "var(--primary)" }}
              />
              <span>Include intercity travel from {startingLocation || "origin"}</span>
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: "0.45rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={includeStay}
                onChange={(e) => setIncludeStay(e.target.checked)}
                style={{ accentColor: "var(--primary)" }}
              />
              <span>Include accommodation / hotels</span>
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: "0.45rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={includeMeals}
                onChange={(e) => setIncludeMeals(e.target.checked)}
                style={{ accentColor: "var(--primary)" }}
              />
              <span>Include daily dining & meals</span>
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: "0.45rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={includeActivities}
                onChange={(e) => setIncludeActivities(e.target.checked)}
                style={{ accentColor: "var(--primary)" }}
              />
              <span>Include sightseeing & entrance tickets</span>
            </label>
          </div>
        </div>

        {!listed && <>
        {/* Travel Style Selector */}
        <div style={{ marginBottom: "1.5rem" }}>
          <label className="form-label" style={{ marginBottom: "0.75rem" }}>
            Travel Style Tier
          </label>
          <div className="style-selector">
            {[
              {
                id: "Budget",
                name: "Budget Backpacker",
                desc: "Zostel/hostels, Sleeper/3AC train, thali halls, free sights",
              },
              {
                id: "Moderate",
                name: "Comfort & Heritage",
                desc: "Boutique havelis, 3AC train/flight, authentic lakeside dining",
              },
              {
                id: "Luxury",
                name: "Royal Palace Luxury",
                desc: "Palace resorts, private cabs/flights, fine dining, VIP boat tours",
              },
            ].map((style) => (
              <button
                type="button"
                key={style.id}
                className={`style-card ${travelStyle === style.id ? "selected" : ""}`}
                aria-pressed={travelStyle === style.id}
                onClick={() => setTravelStyle(style.id)}
              >
                <div className="style-name">{style.name}</div>
                <div className="style-desc">{style.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Interests */}
        <div style={{ marginBottom: "1.75rem" }}>
          <label className="form-label" style={{ marginBottom: "0.6rem" }}>
            <Tag size={15} /> Travel Interests
          </label>
          <div className="quick-pills">
            {AVAILABLE_INTERESTS.map((interest) => (
              <button
                key={interest}
                type="button"
                className={`pill-btn ${selectedInterests.includes(interest) ? "active" : ""}`}
                aria-pressed={selectedInterests.includes(interest)}
                onClick={() => toggleInterest(interest)}
              >
                {interest}
              </button>
            ))}
          </div>
        </div>

        </>}
        </>}
        {/* Submit */}
        <button
          type="submit"
          className="btn-primary"
          id="generate-plan-btn"
          disabled={isLoading || (!trek && !catalog) || !destination.trim() || !startingLocation.trim()}
        >
          {isLoading ? (
            <>
              <Loader2 size={20} className="spin" style={{ animation: "spin 1s linear infinite" }} />
              Preparing your itinerary…
            </>
          ) : (
            <>
              <ArrowRight size={18} />
              {trek ? "Plan my trek" : "Create my trip plan"}
            </>
          )}
        </button>
      </form>
    </div>
  );
}
