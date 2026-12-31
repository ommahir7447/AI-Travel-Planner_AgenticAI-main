import { useState } from "react";
import { ArrowRight, Bookmark, Download, Mountain, Route, Search } from "lucide-react";
import { treks } from "../data/treks";
import { todayInIndia, quantity } from "../services/trips";
import { stageKey, altitude, connections, findTreks, guidance, itinerary, offlinePlan, trekLinks } from "../services/treks";
import { Conditions, RoadCheck, Reservations } from "./TrekChecks";
import { checkKey, checks } from "../services/trekChecks";
import TrailGPS from "./TrailGPS";
import "../treks.css";

const savedKey = t => "trek|" + t.slug;
const dateLabel = date => new Date(date).toLocaleDateString("en-IN", {
  day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
});
const span = (a, b) => a === b ? dateLabel(a) : dateLabel(a) + " – " + dateLabel(b);

function Save({ trek, tracker }) {
  const saved = tracker.items[savedKey(trek)] === "saved";
  return <button type="button" aria-pressed={saved} aria-label={"Save " + trek.name}
    onClick={() => tracker.toggle(savedKey(trek), "saved")}>
    <Bookmark size={15} fill={saved ? "currentColor" : "none"}/> {saved ? "Saved" : "Save"}
  </button>;
}

function Header({ title, intro, label }) {
  return <div className="trek-header">
    <div><small>{label}</small><h1>{title}</h1><p>{intro}</p></div>
    <svg aria-hidden="true" viewBox="0 0 430 192" preserveAspectRatio="xMaxYMax meet">
      <circle cx="306" cy="66" r="45" fill="#efb788"/>
      <path fill="#65928b" d="M0 192L103 88l32 20 71-91 51 62 24-16 65 68 84-71v132Z"/>
      <path fill="#fff1d8" d="M155 82l51-65 51 62-33-14 1 19-19-33-23 26 4-17Z"/>
      <path fill="#396762" d="M14 192l103-67 88 33 76-95 62 74 34-30 53-19v104Z"/>
      <path fill="#204946" d="M92 192l103-19 91-44 34 16 110-51v98Z"/>
      <path fill="none" stroke="#f1c897" strokeWidth="2" strokeDasharray="4 5" d="M154 192q103-12 89-25t70-12q80 0 64-29t32-58"/>
      <circle cx="409" cy="68" r="5" fill="#f1c897"/>
    </svg>
  </div>;
}

const filters = {
  country: ["All countries", "India", "Nepal", "Bhutan"],
  collection: ["All routes", "Classic", "Lesser-known"],
  level: ["All levels", "Moderate", "Demanding", "Expedition"],
  maxDays: ["Any duration", 6, 8, 12, 15],
};

export default function Treks({ slug, tracker, navigate, draft, editTrek }) {
  const [filter, setFilter] = useState({});
  const trek = treks.find(t => t.slug === slug);
  if (trek) return <TrekPlan key={slug} trek={trek} tracker={tracker} draft={draft[slug]}
    update={fields => editTrek(slug, fields)} back={() => navigate("treks")}/>;

  const routes = findTreks(filter).filter(t => !filter.saved || tracker.items[savedKey(t)] === "saved");
  return <section className="workflow-page treks">
    <div className="workflow-page-heading"><button className="text-back-button" onClick={() => navigate("home")}>← Home</button></div>
    {slug && <p role="alert">That trek link is unavailable. Choose a route below.</p>}
    <Header label={"India · Nepal · Bhutan / " + treks.length + " itineraries"} title="Find your trek"
      intro="From Garhwal meadows to the Annapurna Sanctuary. Pick a route, add your journey from India and save a copy for the trail."/>
    <div className="directory-tools">
      <label className="trek-search"><Search size={17}/>
        <input className="input-box" type="search" aria-label="Search treks" placeholder="Try ABC, Manali or Lukla"
          value={filter.query || ""} onChange={e => setFilter({ ...filter, query: e.target.value })}/>
      </label>
      {Object.entries(filters).map(([key, [all, ...options]]) =>
        <select key={key} className="input-box" aria-label={all} value={filter[key] || ""}
          onChange={e => setFilter({ ...filter, [key]: e.target.value })}>
          <option value="">{all}</option>
          {options.map(v => <option value={v} key={v}>{key === "maxDays" ? "Up to " + v + " days" : v}</option>)}
        </select>)}
    </div>
    <div className="listing-actions">
      <button aria-pressed={!!filter.saved} onClick={() => setFilter({ ...filter, saved: !filter.saved })}>Saved only</button>
      <button onClick={() => setFilter({})}>Reset filters</button>
      <span role="status">{quantity(routes.length, "route")} · Days include local transfers from the listed city. Add travel from home separately.</span>
    </div>
    {!routes.length && <p className="trek-notice">No matching routes. Try a different name or reset the filters.</p>}
    <div className="trek-grid">
      {routes.map(t => <article className="glass-card" key={t.slug}>
        <small><Mountain size={16}/> {t.region || t.country} · {t.collection}</small>
        <h2><a href={"#treks/" + t.slug} onClick={e => {
          if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
          e.preventDefault();
          navigate("treks/" + t.slug);
        }}>{t.name}</a></h2>
        <p>{t.brief}</p>
        <strong>{t.stages.length} days from {t.gateway} · {t.level}</strong>
        <span>{t.season}</span>
        <div className="listing-actions">
          <button aria-label={"Plan " + t.name} onClick={() => navigate("treks/" + t.slug)}>Plan trek <ArrowRight size={15}/></button>
          <Save tracker={tracker} trek={t}/>
        </div>
      </article>)}
    </div>
    <p className="trek-note">Collections and effort levels are editorial. Seasons are typical planning windows. Check current access and conditions before booking.</p>
  </section>;
}

function TrekPlan({ trek, tracker, draft, update, back }) {
  const today = todayInIndia();
  const hubs = connections(trek);
  const defaults = { out: trek.country === "India" ? 1 : 2, back: trek.country === "India" ? 1 : 2,
    reserve: trek.level === "Expedition" ? 5 : 1, via: 0 };
  const fields = { origin: typeof draft?.origin === "string" ? draft.origin : "",
    date: typeof draft?.date === "string" ? draft.date : today };
  for (const [key, fallback] of Object.entries(defaults)) {
    const value = draft?.[key];
    const min = key === "via" || key === "reserve" ? 0 : 1;
    fields[key] = Number.isInteger(value) && value >= min && value <= (key === "via" ? hubs.length - 1 : 14)
      ? value : fallback;
  }
  const adults = [1,2,3,4].includes(draft?.adults) ? draft.adults : 1;
  const change = (key, value) => update({ ...fields, adults, [key]: value });
  const plan = itinerary(trek, fields);
  const signature = plan.error ? null : checkKey(trek, plan, adults);
  const records = Object.fromEntries(checks.flatMap(label => {
    const stamp = draft?.signature === signature && draft?.records?.[label];
    return typeof stamp === "string" && Number.isFinite(Date.parse(stamp)) ? [[label, stamp]] : [];
  }));
  const mark = (label, stamp) => update({ ...fields, adults, signature,
    records: { ...records, [label]: stamp } });
  const count = trek.stages.filter((_, i) => tracker.items[stageKey(trek, i)] === "visited").length;
  const [hub, transfer] = hubs[fields.via];

  return <section className="workflow-page treks">
    <div className="workflow-page-heading"><button className="text-back-button" onClick={back}>← All treks</button></div>
    <Header title={trek.name} intro={trek.brief} label={(trek.region || trek.country) + " / " + trek.level + " / " + trek.stages.length + " days from " + trek.gateway}/>
    <nav aria-label="Jump to trek section" className="listing-actions trek-jump">
      {["Travel", "Conditions", "Availability", "GPS", "Day by day"].map(label =>
        <button key={label} onClick={() => document.getElementById("trek-" + label.split(" ")[0])?.scrollIntoView()}>{label}</button>)}
    </nav>
    <div className="trek-columns">
      <aside>
        <div id="trek-Travel" className="glass-card">
          <h2><Route size={21}/> From India</h2>
          <label>Starting town or village in India
            <input className="input-box" type="text" maxLength={120} placeholder="e.g. Bhuj, Gujarat"
              value={fields.origin} onChange={e => change("origin", e.target.value)}/>
          </label>
          {hubs.length > 1 && <label>Travel via
            <select className="input-box" value={fields.via} onChange={e => change("via", Number(e.target.value))}>
              {hubs.map(([place], i) => <option key={place} value={i}>{place}</option>)}
            </select>
          </label>}
          <p>{transfer}. Confirm each leg before setting your travel days.</p>
          <label>Leave home
            <input type="date" className="input-box" min={today} value={fields.date} onChange={e => change("date", e.target.value)}/>
          </label>
          <div className="trek-days">
            {[["out", "Outward"], ["reserve", "Extra buffer"], ["back", "Return"]].map(([key, title]) =>
              <label key={key}>{title}
                <select className="input-box" value={fields[key]} onChange={e => change(key, Number(e.target.value))}>
                  {Array.from({ length: 15 }, (_, i) => i).filter(i => i || key === "reserve")
                    .map(i => <option value={i} key={i}>{quantity(i, "day")}</option>)}
                </select>
              </label>)}
          </div>
          <p className="trek-note">Travel days are adjustable allowances. Use the road estimate below or enter your own timing. Changing dates, guests or connections clears confirmations.</p>
          {plan.error ? <p role="status">{plan.error}</p> : <>
            <p className="trek-notice" role="status">
              <strong>{plan.total} days · {span(plan.date, plan.end)}</strong><br/>{plan.outbound}
            </p>
            {plan.seasonNote && <p role="status"><strong>{trek.season}</strong> · {plan.seasonNote}</p>}
            {fields.date < today && <p role="alert">This departure has passed. Choose a future date for a new trip.</p>}
            <a target="_blank" rel="noopener noreferrer" href={plan.map}>Map the Indian leg to {hub} ↗</a>
            <RoadCheck key={plan.outbound} plan={plan} trek={trek}
              apply={days => update({ ...fields, adults, out: days, back: days })}/>
          </>}
          <div className="listing-actions">
            <Save tracker={tracker} trek={trek}/>
            {!plan.error && <a download={trek.slug + ".txt"}
              href={"data:text/plain;charset=utf-8," + encodeURIComponent(offlinePlan(trek, plan, fields.reserve, records, adults))}>
              <Download size={16}/> Download itinerary</a>}
          </div>
          <p className="trek-note">Saved routes and ticks stay on this device. Dates and origin stay in this tab. Download for offline use.</p>
        </div>
        <Reservations trek={trek} plan={plan} adults={adults} changeAdults={n => change("adults", n)}
          records={records} mark={mark}/>
        <div className="glass-card">
          <small>Before you book</small>
          <h2>Stay & meals</h2>
          <p>{trek.stay}</p>
          <h2>Entry & permits</h2>
          <p>{guidance[trek.country].advice}</p>
          <h2>Check the sources</h2>
          <p>Adapted from {trek.source === "Uttarakhand Tourism" ? "tourism guidance" : "an operator route"}. Our stops and rest days may differ.</p>
          <div className="trek-links">
            {trekLinks(trek).map(([label, url]) =>
              <a key={url} target="_blank" rel="noopener noreferrer" href={url}>{label} ↗</a>)}
          </div>
        </div>
      </aside>
      <div className="trek-right">
        <Conditions trek={trek} plan={plan}/>
        <TrailGPS trek={trek}/>
        <div id="trek-Day" className="glass-card trek-schedule">
        <small>Typical window · {trek.season}</small>
        <h2>Day by day</h2>
        <p>{trek.check}</p>
        <p className="trek-notice">{altitude}</p>
        <p className="trek-note">Check local conditions before each stage. A forecast or GPS track cannot confirm trail access.</p>
        {!plan.error && <div className="trek-transfer"><small>{span(plan.date, plan.arrival)} · Outward</small>
          <strong>{plan.outbound}</strong>{plan.transfer}. Stay in {trek.gateway} before day 1.</div>}
        <p role="status">{count} of {trek.stages.length} route days completed</p>
        <progress max={trek.stages.length} value={count} aria-label="Trek progress"/>
        {trek.stages.map(([name, note], i) => {
          const key = stageKey(trek, i);
          return <label className="trek-stage" key={key}>
            <input type="checkbox" checked={tracker.items[key] === "visited"}
              onChange={() => tracker.toggle(key, "visited")}/>
            <span><small>Day {i+1}{plan.dates && " · " + dateLabel(plan.dates[i])}</small>
              <strong>{name}</strong>{note}</span>
          </label>;
        })}
        {!plan.error && <div className="trek-transfer">
          {fields.reserve > 0 && <p>Keep {quantity(fields.reserve, "extra day")} free for delays before travelling back.</p>}
          <small>{span(plan.returnStart, plan.end)} · Return</small><strong>{plan.inbound}</strong>
        </div>}
      </div>
      </div>
    </div>
  </section>;
}
