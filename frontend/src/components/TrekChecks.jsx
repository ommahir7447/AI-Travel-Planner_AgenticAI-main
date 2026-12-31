import { useEffect, useRef, useState } from "react";
import { getTrekNotices } from "../services/api";
import { todayInIndia } from "../services/trips";
import { conditionsFor, parseForecast, originSearch, choices, roadURL, roadEstimate,
  bookingSearches, checks } from "../services/trekChecks";

function External({ href, children }) {
  return <a href={href} target="_blank" rel="noopener noreferrer">{children} ↗</a>;
}

async function json(url, signal) {
  const res = await fetch(url, { signal, referrerPolicy: "no-referrer" });
  if (!res.ok) throw new Error("Unavailable");
  return res.json();
}

function useLookup() {
  const active = useRef(null);
  const [state, setState] = useState({});
  useEffect(() => () => active.current?.abort(), []);
  async function run(fn) {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    const timer = setTimeout(() => controller.abort("timeout"), 15000);
    setState({ busy: true });
    try {
      const result = await fn(controller.signal);
      if (!controller.signal.aborted) setState({ result, timestamp: new Date().toLocaleString() });
    } catch {
      if (!controller.signal.aborted || controller.signal.reason === "timeout") setState({ error: true });
    } finally {
      clearTimeout(timer);
    }
  }
  return { ...state, run };
}

export function Conditions({ trek, plan }) {
  const { place, source, region, forecast } = conditionsFor(trek);
  const reports = useLookup();
  const weather = useLookup();
  const days = weather.result?.filter(day => plan.dates?.includes(day.date)) || [];
  function refresh() {
    reports.run(signal => getTrekNotices(region, signal));
    weather.run(async signal => parseForecast(await json(forecast, signal)));
  }
  return <div id="trek-Conditions" className="glass-card trek-checks">
    <small>Weather & access</small>
    <h2>Check conditions</h2>
    <p>Regional bulletins and a seven-day model forecast near {place}. Mountain conditions vary by altitude. Confirm trail access locally.</p>
    <div className="listing-actions">
      <button type="button" disabled={reports.busy || weather.busy} onClick={refresh}>
        {reports.busy || weather.busy ? "Checking…" : "Check latest updates"}
      </button>
      <External href={source[1]}>{source[0]}</External>
    </div>
    <div aria-live="polite">
      {reports.error && <p className="trek-notice">Bulletins unavailable. Open the source above.</p>}
      {reports.result && <>
        <p className="trek-note">Retrieved {new Date(reports.result.checked).toLocaleString()} · {["himachal","kashmir"].includes(region)
          ? "Partial matches by state or district name." : "Regional notices may concern other routes."} Check publication dates and expiry at the source.</p>
        {reports.result.items.length ? reports.result.items.map(({title, published}, i) =>
          <p className="trek-report" key={i}><b>{published || "Publication date unavailable"}</b><br/>{title}</p>)
          : <p>No matching headlines returned. Access remains unconfirmed.</p>}
      </>}
      {weather.error && <p className="trek-notice">Forecast unavailable. Check the official weather service below.</p>}
      {weather.result && <>
        <strong>{place} · {days.length ? "Overlapping trek dates" : "Near-term outlook"}</strong>
        {!days.length && <p>{plan.dates ? "No forecast for these trek dates yet. Showing current dates only." : "Enter your origin to compare trek dates."}</p>}
        <table>
          <thead><tr><th>Local date</th><th>Low / high</th><th>Precip.</th><th>Gust</th></tr></thead>
          <tbody>{(days.length ? days : weather.result).map(d => <tr key={d.date}>
            <td>{d.date.slice(5)}</td><td>{Math.round(d.min)} / {Math.round(d.max)} °C</td>
            <td>{d.mm} mm</td><td>{Math.round(d.gust)} km/h</td></tr>)}</tbody>
        </table>
        <p className="trek-note">Dates in MM-DD · Retrieved {weather.timestamp} · <External href="https://open-meteo.com/">Open-Meteo</External></p>
      </>}
    </div>
  </div>;
}

export function RoadCheck({ trek, plan, apply }) {
  const places = useLookup();
  const route = useLookup();
  const [index, select] = useState(0);
  const match = places.result?.[index];
  const result = route.result;
  return <details className="trek-tools">
    <summary>Estimate road travel days</summary>
    <p>Looking up a town sends its name to Open-Meteo. Routing sends the selected town and transfer coordinates to OSRM.</p>
    <div className="listing-actions">
      <button disabled={places.busy || route.busy} onClick={() => {
        select(0);
        places.run(async signal => choices(await json(originSearch(plan.origin), signal)));
      }}>{places.busy ? "Searching…" : "Find my town"}</button>
    </div>
    {places.error && <p role="status">Town lookup unavailable. Retry or use the map.</p>}
    {places.result?.length === 0 && <p role="status">No matching town. Try the nearest larger town.</p>}
    {match && <>
      <label>Confirm the starting point
        <select className="input-box" value={index} disabled={route.busy} onChange={e => select(Number(e.target.value))}>
          {places.result.map((p, i) => <option key={i} value={i}>{p.label} ({p.lat.toFixed(2)}, {p.lon.toFixed(2)})</option>)}
        </select>
      </label>
      <div className="listing-actions"><button disabled={route.busy} onClick={() =>
        route.run(async signal => ({
          ...roadEstimate(await json(roadURL(match, plan.hub), signal), trek.country), match,
        }))}>{route.busy ? "Routing…" : "Calculate drive"}</button></div>
      {route.error && <p role="status">No reliable road estimate. Check the map or try again.</p>}
      {result && result.match === match && <>
        <p role="status"><strong>{result.km} km · {Math.floor(result.minutes / 60)} h {result.minutes % 60} min</strong> to {plan.hub}, before breaks, delays or traffic.</p>
        <p>Allow {result.days} days each way using 8 driving hours per day{trek.country === "India" ? "" : " plus one placeholder day for the international connection"}. Confirm the return route separately.</p>
        {result.days <= 14 && <div className="listing-actions"><button onClick={() => apply(result.days)}>Apply to both directions</button></div>}
      </>}
    </>}
    <p className="trek-note">GeoNames via <External href="https://open-meteo.com/">Open-Meteo</External> · <External href="https://project-osrm.org/">OSRM</External> · © <External href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</External></p>
  </details>;
}

export function Reservations({ trek, plan, adults, changeAdults, records, mark }) {
  const today = todayInIndia();
  return <div id="trek-Availability" className="glass-card trek-checks">
    <small>Transport & accommodation</small>
    <h2>Check availability</h2>
    <p>Check dates, airport transfers, guests and fares on the provider’s site. Searches don’t reserve seats or rooms.</p>
    {!plan.error ? <>
      <label>Adults in one gateway room
        <select className="input-box" value={adults} onChange={e => changeAdults(+e.target.value)}>
          {[1,2,3,4].map(n => <option key={n}>{n}</option>)}
        </select>
      </label>
      {bookingSearches(trek, plan, adults).map(([label, date, link]) =>
        <div key={label} className="trek-book">{date < today ? <span>{label} · past</span> : <External href={link}>{label}</External>}<time>{date}</time></div>)}
      <p className="trek-note">Google Flights and Booking.com may reset search fields. Arrange trail lodges or crew camps directly with the operator.</p>
    </> : <p>Enter a starting town to prepare dated searches.</p>}
    <div className="trek-links">
      <External href="https://www.irctc.co.in/nget/train-search">IRCTC trains</External>
      <External href="https://www.redbus.in/">Bus seats</External>
      <External href={trek.url}>{trek.source}</External>
    </div>
    {!plan.error && <>
      <h2>My confirmations</h2>
      <p>Tick only after checking with the provider or guide. Stored in this tab for these dates and guests. Recheck access before setting out.</p>
      {checks.map(label => <label className="trek-tick" key={label}>
        <input type="checkbox" checked={!!records[label]} onChange={e => mark(label, e.target.checked ? new Date().toISOString() : null)}/>
        {label}{records[label] && <span> · {records[label].slice(0,10)} UTC</span>}
      </label>)}
    </>}
  </div>;
}
