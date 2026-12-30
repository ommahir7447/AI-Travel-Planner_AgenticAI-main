import { useState } from "react";
import { ArrowUpRight, Bookmark, Check, MapPin, Navigation } from "lucide-react";
import { quantity, distanceKm, placeKey, quoteSummary, shiftDate } from "../services/trips";

function Link({ href, children }) {
  if (typeof href !== "string" || !href.startsWith("https://")) return null;
  return <a href={href} target="_blank" rel="noreferrer">{children}<ArrowUpRight size={13}/></a>;
}

function Place({ guide, place, tracker, children }) {
  const key = placeKey(guide, place);
  const state = tracker.items[key];
  const query = encodeURIComponent([place.name, guide.city, guide.country].join(", "));
  return (
    <div className="listing">
      <div>
        <small>{place.kind}{place.hike ? " · Hike" : ""}</small>
        <h4>{place.name}</h4>
        <div className="listing-actions">
          <Link href={place.url}>{place.kind === "Sight" ? "Tourism source" : "Operator"}</Link>
          <Link href={`https://www.google.com/maps/search/?api=1&query=${query}`}>Map</Link>
          <Link href={`https://www.google.com/maps/dir/?api=1&destination=${query}`}>Directions</Link>
        </div>
      </div>
      <div className="listing-actions">
        {children}
        {["Saved", "Visited"].map(status => (
          <button type="button" key={status} aria-label={`${status} · ${place.name}, ${guide.city}`}
            title={state === status ? "Click again to clear" : status}
            aria-pressed={state === status} onClick={() => tracker.toggle(key, status)}>
            {status === "Saved" ? <Bookmark size={14}/> : <Check size={14}/>}
            {status === "Saved" && state !== status ? "Save" : status}
          </button>
        ))}
      </div>
    </div>
  );
}

export function Directory({ catalog, tracker, onPick, onRetry }) {
  const [country, setCountry] = useState("All");
  const [filter, setFilter] = useState("All places");
  const [query, setQuery] = useState("");
  const [position, setPosition] = useState(null);
  const [locating, setLocating] = useState(false);
  const [locationError, setLocationError] = useState("");
  const locate = () => {
    if (position) { setPosition(null); return; }
    const unavailable = () => {
      setLocating(false);
      setLocationError("Location unavailable. You can still search by town or country.");
    };
    if (!navigator.geolocation) return unavailable();
    setLocationError("");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(({ coords }) => {
      setPosition({ lat: coords.latitude, lon: coords.longitude });
      setLocating(false);
    }, unavailable, { timeout: 10000, maximumAge: 60000 });
  };
  const groups = (catalog?.guides || []).filter(g => country === "All" || g.country === country)
    .map(g => ({ ...g, places: g.places.filter(p => {
      const matches = [g.city, ...g.aliases, g.country, g.state, g.theme, p.name, p.kind]
        .join(" ").toLowerCase().includes(query.trim().toLowerCase());
      return matches && (filter === "All places" || filter === p.kind || filter === tracker.items[placeKey(g, p)]);
    }) })).filter(g => g.places.length);
  const total = groups.reduce((sum, g) => sum + g.places.length, 0);
  if (position) groups.sort((a, b) => distanceKm(position, a) - distanceKm(position, b));
  return (
    <section className="workflow-page directory">
      <header className="workflow-page-heading">
        <span className="hero-edition">INDIA · NEPAL · BHUTAN</span>
        <h1>Explore local places</h1>
        <p>Follow each listing to its tourism authority or operator. Save a place or mark it visited on this device. Select it again to clear.</p>
      </header>
      <div className="directory-tools">
        <input type="search" className="input-box" placeholder="Search places, towns or regions" aria-label="Search listings"
          value={query} onChange={event => setQuery(event.target.value)}/>
        <select className="input-box" aria-label="Filter places" value={filter} onChange={event => setFilter(event.target.value)}>
          {["All places", "Sight", "Stay", "Food", "Saved", "Visited"].map(v => <option key={v}>{v}</option>)}
        </select>
        <div className="listing-actions">
          {["All", "India", "Nepal", "Bhutan"].map(c =>
            <button type="button" key={c} aria-pressed={country === c} onClick={() => setCountry(c)}>{c}</button>)}
          <button type="button" onClick={locate} disabled={locating} aria-pressed={!!position}>
            <MapPin size={14}/>{locating ? "Locating…" : position ? "Clear location" : "Near me"}
          </button>
        </div>
      </div>
      <p>Near me uses your location once on this device to sort by straight-line distance to town centres.</p>
      {locationError && <p role="alert">{locationError}</p>}
      {!catalog ? <p role="status">Loading directory…</p> : catalog.error ?
        <p role="alert">Directory unavailable. <button className="pill-btn" onClick={onRetry}>Try again</button></p> :
        total ? <p role="status">{quantity(total, "listing")} · Reviewed {catalog.reviewed}. Check availability, prices and access before travelling.</p> :
        <div role="status" className="listing-actions">
          <p>No matching places. Try another town or clear your filters.</p>
          <button type="button" onClick={() => { setQuery(""); setFilter("All places"); setCountry("All"); }}>Clear filters</button>
        </div>}
      <div className="directory-grid">
        {groups.map(g => (
          <article className="glass-card" key={g.city}>
            <small>{g.country} · {g.state}{position && ` · ~${Math.round(distanceKm(position, g))} km`}</small>
            <h2>{g.city}</h2>
            <p>{g.theme}</p>
            {g.places.map(p => <Place key={p.name} guide={g} place={p} tracker={tracker}/>)}
            <button className="btn-primary" onClick={() => onPick(g.city + ", " + g.country)}>Plan {g.city} <Navigation size={15}/></button>
          </article>
        ))}
      </div>
    </section>
  );
}

function QuoteTracker({ plan, update }) {
  const { user_budget: ceiling, inclusions } = plan.budget_summary;
  const entries = plan.quotes || {};
  const categories = [
    ["intercity_transit", "Return travel"], ["accommodation", "Stay"], ["meals", "Food"],
    ["local_transport", "Local travel"], ["activities", "Sightseeing"], ["fees", "Permits, fees & extras"]
  ].filter(([key]) => inclusions[key] !== false && (key !== "accommodation" || plan.duration_days > 1));
  const { total, remaining, missing } = quoteSummary(categories, entries, ceiling);
  const amount = n => n.toLocaleString("en-IN", { style: "currency", currency: plan.currency });
  return (
    <section className="glass-card quotes">
      <small>Group budget · {amount(ceiling)}</small>
      <h2>Track your quotes</h2>
      <p>Enter whole-trip amounts in {plan.currency} for the categories you included. Use 0 for a confirmed free item. Blank or invalid amounts stay unknown.</p>
      {categories.map(([key, name]) => (
        <label key={key}>{name}
          <input className="input-box" type="text" inputMode="decimal" placeholder="Unknown" maxLength={13}
            value={entries[key] ?? ""} aria-invalid={!!entries[key] && !/^\d{1,10}(\.\d{1,2})?$/.test(entries[key])}
            onChange={e => update({ ...plan, quotes: { ...entries, [key]: e.target.value } })}/>
        </label>
      ))}
      <div role="status">
        <strong>{missing ? "Subtotal" : "Total"} · {amount(total)}</strong>
        <p>{remaining < 0 ? `Over budget by ${amount(-remaining)}` : missing ? "Budget check pending" : `${amount(remaining)} left`}
          {missing > 0 && ` · ${missing} unknown`}</p>
      </div>
    </section>
  );
}

export function ListedResults({ plan, tracker, update }) {
  const { guide, itinerary } = plan;
  const move = (place, day) => {
    const days = itinerary.map(d => ({ ...d, places: d.places.filter(p => p.name !== place.name) }));
    if (day) days[day - 1].places.push(place);
    update({ ...plan, itinerary: days });
  };
  const row = (place, day = 0) => (
    <Place key={place.name} guide={guide} place={place} tracker={tracker}>
      {place.kind === "Sight" && <select aria-label={`Schedule ${place.name}`} value={day} onChange={e => move(place, Number(e.target.value))}>
        <option value={0}>Unscheduled</option>
        {itinerary.map(d => <option value={d.day} key={d.day}>Day {d.day}</option>)}
      </select>}
    </Place>
  );
  const unscheduled = guide.places.filter(p => p.kind === "Sight" && !itinerary.some(d => d.places.some(s => s.name === p.name)));
  return (
    <div className="listed-results">
      <div>
        <article className="glass-card">
          <small>{guide.country} · {quantity(plan.travelers, "traveller")} · {quantity(plan.duration_days, "day")} · {quantity(plan.duration_days - 1, "night")}</small>
          <h2>{plan.starting_location} to {guide.city}</h2>
          <p>Check transport connections, dates and entry requirements for Indian citizens. Map routes are suggestions. No service or fare is confirmed.</p>
          <div className="listing-actions">
            {plan.travel.map(([name, href]) => <Link key={name} href={href}>{name}</Link>)}
            <Link href={plan.route_url}><MapPin size={14}/> Route map</Link>
          </div>
        </article>
        <section className="glass-card">
          <h2>Your days</h2>
          <p>Move sights between days to allow for transfers and opening times. Confirm access with each venue{plan.accessibility !== "Standard" ? " before relying on step-free or low-walking routes" : ""}.</p>
          {itinerary.map(d => (
            <section key={d.day} className="listed-day">
              <h3>Day {d.day} · {shiftDate(plan.departure_date, d.day - 1)}</h3>
              {d.places.length ? d.places.map(p => row(p, d.day)) : <p>Open for travel, rest or a sight moved from another day.</p>}
            </section>
          ))}
          {!!unscheduled.length && <><h3>Other sights</h3>{unscheduled.map(p => row(p))}</>}
        </section>
      </div>
      <aside>
        <section className="glass-card">
          <small>Operator listings · Reviewed {plan.reviewed}</small>
          <h2>Stay & dining</h2>
          <p>Confirm rates, non-guest access and dietary needs directly. Your preference is {plan.food_preference}.</p>
          {guide.places.filter(p => p.kind !== "Sight").map(p => row(p))}
        </section>
        <QuoteTracker plan={plan} update={update}/>
      </aside>
    </div>
  );
}
