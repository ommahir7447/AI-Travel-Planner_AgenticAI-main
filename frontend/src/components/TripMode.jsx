import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Radar, Play, Pause, RefreshCw, CloudRain, ThermometerSun, Wind, Snowflake, CheckCircle2, X,
  Eye, ChevronDown, LocateFixed, Hospital, Pill, Banknote, Siren, Toilet, Fuel, Phone, Navigation,
} from "lucide-react";
import { scanTripMode, solveRealtimeProblem, getNearbyEssentials } from "../services/api";

const SCAN_EVERY_MS = 15 * 60 * 1000;
const KIND_ICON = { rain: CloudRain, heat: ThermometerSun, air: Wind, cold: Snowflake };
const ESSENTIAL_ICON = { hospital: Hospital, pharmacy: Pill, atm: Banknote, police: Siren, toilets: Toilet, fuel: Fuel };
const SLOT_LABEL = { morning: "Morning", afternoon: "Afternoon", evening: "Evening" };
const EMERGENCY_NUMBERS = [
  { label: "Emergency", number: "112" },
  { label: "Ambulance", number: "108" },
  { label: "Tourist helpline", number: "1363" },
];

function formatDistance(km) {
  return km < 1 ? `${Math.round(km * 1000)} m` : `${km.toFixed(1)} km`;
}

export default function TripMode({ currentPlan, onPlanUpdate }) {
  const [active, setActive] = useState(false);
  const [preview, setPreview] = useState(false);
  const [previewDay, setPreviewDay] = useState(1);
  const [previewTime, setPreviewTime] = useState("08:00");
  const [scan, setScan] = useState(null);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState(null);
  const [applyingId, setApplyingId] = useState(null);
  const [dismissed, setDismissed] = useState(() => new Set());
  const [applied, setApplied] = useState(null);
  const [showReasoning, setShowReasoning] = useState(false);
  const [essentials, setEssentials] = useState(null);
  const [essentialsLoading, setEssentialsLoading] = useState(false);
  const [essentialsError, setEssentialsError] = useState(null);

  // Latest plan for scans fired by the timer, without restarting the timer on every plan edit.
  const planRef = useRef(currentPlan);
  useEffect(() => {
    planRef.current = currentPlan;
  }, [currentPlan]);
  const simulateKey = preview ? `${previewDay}-${previewTime}` : "live";

  const runScan = useCallback(async (planOverride) => {
    setScanning(true);
    setError(null);
    try {
      const result = await scanTripMode(planOverride || planRef.current, preview ? { day: previewDay, time: previewTime } : null);
      setScan(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setScanning(false);
    }
  }, [preview, previewDay, previewTime]);

  // While Trip Mode is on, scan now, whenever the preview moment changes, and every 15 minutes.
  useEffect(() => {
    if (!active) return undefined;
    const initialScan = setTimeout(() => runScan(), 0);
    const id = setInterval(() => runScan(), SCAN_EVERY_MS);
    return () => { clearTimeout(initialScan); clearInterval(id); };
  }, [active, simulateKey, runScan]);

  if (!currentPlan?.itinerary?.length) return null;

  const applyFix = async (alert) => {
    setApplyingId(alert.id);
    setError(null);
    try {
      const response = await solveRealtimeProblem(planRef.current, alert.fix);
      if (response.status !== "success" || !response.patched_plan) {
        throw new Error(response.message || "Could not apply this change.");
      }
      onPlanUpdate?.(response.patched_plan);
      setApplied({ title: alert.title, summary: response.resolution_summary, steps: response.immediate_action?.next_steps || [] });
      await runScan(response.patched_plan);
    } catch (err) {
      setError(err.message);
    } finally {
      setApplyingId(null);
    }
  };

  const findEssentials = () => {
    setEssentialsLoading(true);
    setEssentialsError(null);
    const fallbackToDestination = async (reason) => {
      try {
        const data = await getNearbyEssentials({ destination: currentPlan.destination });
        setEssentials({ ...data, where: `the centre of ${currentPlan.destination}`, note: reason });
      } catch (err) {
        setEssentialsError(err.message);
      } finally {
        setEssentialsLoading(false);
      }
    };
    if (!navigator.geolocation) {
      fallbackToDestination("Location isn't available in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const data = await getNearbyEssentials({ lat: pos.coords.latitude, lon: pos.coords.longitude });
          setEssentials({ ...data, where: "your current location" });
          setEssentialsLoading(false);
        } catch {
          fallbackToDestination("Your location seems to be outside India, so results are for your trip destination.");
        }
      },
      () => fallbackToDestination("Location permission was not given, so results are for your trip destination."),
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 300000 }
    );
  };

  const alerts = (scan?.alerts || []).filter((a) => !dismissed.has(a.id));
  const fixes = alerts.filter((a) => a.fix);
  const tips = alerts.filter((a) => !a.fix);
  const checkedAt = scan?.checked_at ? new Date(scan.checked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : null;

  return (
    <div className="glass-card trip-mode" id="trip-mode-card">
      <div className="realtime-heading">
        <div className={`realtime-icon trip-mode-icon${active ? " is-live" : ""}`}><Radar size={18} /></div>
        <div className="realtime-heading-copy">
          <span className="realtime-kicker">TRIP MODE</span>
          <h3>Your agent watches the road ahead</h3>
          <p>Checks each upcoming stop against the live hourly forecast and air quality, and suggests a fix before plans go wrong.</p>
        </div>
        <button
          type="button"
          className={`trip-mode-toggle${active ? " is-on" : ""}`}
          onClick={() => setActive((v) => !v)}
          aria-pressed={active}
        >
          {active ? <><Pause size={15} /> Stop monitoring</> : <><Play size={15} /> Start Trip Mode</>}
        </button>
      </div>

      <div className="trip-mode-controls">
        <label className="trip-mode-preview">
          <input type="checkbox" checked={preview} onChange={(e) => setPreview(e.target.checked)} />
          <Eye size={14} /> Preview a moment of the trip
        </label>
        {preview && (
          <div className="trip-mode-preview-fields">
            <select className="form-input" value={previewDay} onChange={(e) => setPreviewDay(Number(e.target.value))} aria-label="Trip day to preview">
              {currentPlan.itinerary.map((d) => <option key={d.day} value={d.day}>Day {d.day}</option>)}
            </select>
            <input type="time" className="form-input" value={previewTime} onChange={(e) => setPreviewTime(e.target.value || "08:00")} aria-label="Time of day to preview" />
          </div>
        )}
        {active && (
          <span className="trip-mode-meta">
            {scanning ? "Checking…" : checkedAt ? `Last check ${checkedAt} · next in 15 min` : ""}
            <button type="button" className="trip-mode-refresh" onClick={() => runScan()} disabled={scanning} aria-label="Check again now">
              <RefreshCw size={13} className={scanning ? "spin" : ""} />
            </button>
          </span>
        )}
      </div>

      {!active && !scan && (
        <p className="trip-mode-idle">
          Turn on Trip Mode while you travel. It checks again every 15 minutes while this page is open. Use the preview to see what it would do on any day of your trip.
        </p>
      )}

      {error && <div className="realtime-error" role="alert">{error}</div>}

      {scan && (
        <div className="trip-mode-body" aria-live="polite">
          <div className={`trip-mode-summary ${fixes.length ? "has-alerts" : "is-clear"}`}>
            {fixes.length ? <CloudRain size={18} /> : <CheckCircle2 size={18} />}
            <div>
              <strong>{fixes.length ? `${fixes.length} part${fixes.length > 1 ? "s" : ""} of your plan need${fixes.length > 1 ? "" : "s"} attention` : scan.summary}</strong>
              <span>
                {scan.mode === "preview" ? "Preview" : scan.trip_phase === "upcoming" ? "Before your trip" : `Live · Day ${scan.trip_day}`}
                {scan.sources?.length ? ` · ${scan.sources.join(" + ")}` : ""}
              </span>
            </div>
          </div>
          {scan.notes?.map((n) => <p key={n} className="trip-mode-note">{n}</p>)}

          {scan.checked_slots?.length > 0 && (
            <ol className="trip-mode-timeline">
              {scan.checked_slots.map((c) => (
                <li key={`${c.day}-${c.slot}`} className={`tm-slot tm-${c.status}`}>
                  <span className="tm-slot-when">Day {c.day} · {SLOT_LABEL[c.slot]} <em>{c.hours}</em></span>
                  <span className="tm-slot-place">{c.place}</span>
                  <span className="tm-slot-facts">
                    <span className="tm-setting">{c.setting}</span>
                    {c.has_forecast ? (
                      <>
                        {c.rain_pct != null && <span>{c.rain_pct}% rain</span>}
                        {c.temp_max_c != null && <span>{Math.round(c.temp_max_c)}°C</span>}
                        {c.aqi != null && <span>AQI {Math.round(c.aqi)}</span>}
                      </>
                    ) : <span>No forecast yet</span>}
                  </span>
                </li>
              ))}
            </ol>
          )}

          {fixes.map((a) => {
            const Icon = KIND_ICON[a.kind] || CloudRain;
            return (
              <div key={a.id} className={`tm-alert tm-sev-${a.severity.toLowerCase()}`}>
                <div className="tm-alert-icon"><Icon size={17} /></div>
                <div className="tm-alert-copy">
                  <strong>{a.title}</strong>
                  <span className="tm-alert-when">Day {a.day} · {SLOT_LABEL[a.slot]} · {a.hours}</span>
                  <p>{a.message}</p>
                  <div className="tm-alert-actions">
                    <button type="button" className="btn-primary realtime-submit" onClick={() => applyFix(a)} disabled={!!applyingId}>
                      {applyingId === a.id ? "Swapping…" : "Swap for an indoor option"}
                    </button>
                    <button type="button" className="weather-button" onClick={() => setDismissed((s) => new Set(s).add(a.id))}>
                      Keep my plan
                    </button>
                  </div>
                </div>
              </div>
            );
          })}

          {tips.length > 0 && (
            <ul className="tm-tips">
              {tips.map((a) => {
                const Icon = KIND_ICON[a.kind] || CloudRain;
                return (
                  <li key={a.id}>
                    <Icon size={14} /> <strong>{a.title}.</strong> {a.message}
                    <button type="button" aria-label="Dismiss tip" onClick={() => setDismissed((s) => new Set(s).add(a.id))}><X size={13} /></button>
                  </li>
                );
              })}
            </ul>
          )}

          {applied && (
            <div className="realtime-result tm-applied">
              <div className="result-heading">
                <CheckCircle2 size={20} color="var(--accent-emerald)" />
                <div>
                  <strong className="result-title">Plan updated</strong>
                  <div className="result-description">{applied.summary}</div>
                </div>
              </div>
              {applied.steps.length > 0 && (
                <ul className="immediate-action-list">{applied.steps.slice(0, 4).map((s) => <li key={s}>{s}</li>)}</ul>
              )}
            </div>
          )}

          <button type="button" className="tm-reasoning-toggle" onClick={() => setShowReasoning((v) => !v)} aria-expanded={showReasoning}>
            <ChevronDown size={14} className={showReasoning ? "is-open" : ""} /> How the agent decided
          </button>
          {showReasoning && (
            <div className="realtime-trace-list">
              {scan.agent_trace?.map((step) => (
                <div className="realtime-trace-step" key={step.step}>
                  <div className="trace-phase">Step {step.step}: {step.phase}</div>
                  <div className="trace-action"><strong>Action:</strong> {step.action}</div>
                  <div className="trace-thought">{step.thought}</div>
                  <div className="trace-result"><strong>Result:</strong> {step.result}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <section className="tm-essentials">
        <div className="tm-essentials-head">
          <div>
            <h4>Need help nearby?</h4>
            <p>Nearest hospital, pharmacy, ATM, police, toilet and fuel, from OpenStreetMap.</p>
          </div>
          <button type="button" className="weather-button" onClick={findEssentials} disabled={essentialsLoading}>
            <LocateFixed size={14} /> {essentialsLoading ? "Searching…" : essentials ? "Search again" : "Find help near me"}
          </button>
        </div>
        <div className="tm-emergency">
          {EMERGENCY_NUMBERS.map((e) => (
            <a key={e.number} href={`tel:${e.number}`}><Phone size={13} /> {e.label} <strong>{e.number}</strong></a>
          ))}
        </div>
        {essentialsError && <div className="realtime-error" role="alert">{essentialsError}</div>}
        {essentials && (
          <>
            <p className="trip-mode-note">
              Within {essentials.radius_km} km of {essentials.where}.{essentials.note ? ` ${essentials.note}` : ""}
            </p>
            <div className="tm-essentials-grid">
              {essentials.results.map((group) => {
                const Icon = ESSENTIAL_ICON[group.type] || Hospital;
                return (
                  <div key={group.type} className="tm-essential-card">
                    <div className="tm-essential-title"><Icon size={15} /> {group.label}</div>
                    {group.places.length === 0 ? (
                      <span className="tm-essential-empty">None mapped within {essentials.radius_km} km</span>
                    ) : (
                      <ul>
                        {group.places.map((p) => (
                          <li key={`${p.lat},${p.lon}`}>
                            <span className="tm-essential-name">{p.name}{p.open_24x7 && <em>24/7</em>}</span>
                            <span className="tm-essential-meta">
                              {formatDistance(p.distance_km)} · ~{p.walk_minutes} min walk
                              <a href={p.map_url} target="_blank" rel="noreferrer"><Navigation size={12} /> Directions</a>
                              {p.phone && <a href={`tel:${p.phone}`}><Phone size={12} /> Call</a>}
                            </span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
