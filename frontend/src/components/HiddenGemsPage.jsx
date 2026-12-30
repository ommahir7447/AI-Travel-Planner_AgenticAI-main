import React, { useEffect, useMemo, useState } from "react";
import { Search, Gem, MapPin, ArrowRight, Clock } from "lucide-react";
import { getHiddenGems } from "../services/api";
import { categoryIcon, gemPhoto } from "./gemCategories";

export default function HiddenGemsPage({ initialState = "", onPickDestination, onBack }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [query, setQuery] = useState("");
  const [state, setState] = useState(initialState);
  const [category, setCategory] = useState("");

  const load = () => {
    getHiddenGems().then(setData).catch(() => setError("Couldn't load hidden gems. The planner service may still be starting."));
  };

  useEffect(load, []);

  const gems = useMemo(() => {
    if (!data) return [];
    const q = query.trim().toLowerCase();
    return data.gems
      .filter((g) => (!state || g.state === state) && (!category || g.category === category))
      .filter((g) => !q || `${g.name} ${g.area} ${g.state} ${g.why} ${g.category}`.toLowerCase().includes(q))
      .sort((a, b) => a.state.localeCompare(b.state) || a.name.localeCompare(b.name));
  }, [data, query, state, category]);

  const stateCount = data ? data.states.length : 0;

  return (
    <section className="workflow-page gems-page">
      <div className="workflow-page-heading">
        <button type="button" className="text-back-button" onClick={onBack}>← Back to introduction</button>
        <span className="hero-edition">HIDDEN INDIA</span>
        <h1>Underrated places worth the journey</h1>
        <p>
          {data
            ? `${data.total} lesser-known places across all ${stateCount} states and union territories. Quieter than the famous spots, and often better for it.`
            : "Lesser-known places across every state and union territory."}
        </p>
      </div>

      <div className="glass-card gems-filters">
        <label className="gems-search">
          <Search size={16} />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by place, district or idea (e.g. stepwell, caves, birds)"
            aria-label="Search hidden gems"
          />
        </label>
        <select className="form-input gems-state" value={state} onChange={(e) => setState(e.target.value)} aria-label="State or union territory">
          <option value="">All states & UTs</option>
          {data?.states.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <div className="gems-categories" role="group" aria-label="Category">
          <button type="button" className={`lp-filter${!category ? " is-active" : ""}`} aria-pressed={!category} onClick={() => setCategory("")}>
            All
          </button>
          {data?.categories.map((c) => {
            const Icon = categoryIcon(c);
            return (
              <button key={c} type="button" className={`lp-filter${category === c ? " is-active" : ""}`} aria-pressed={category === c} onClick={() => setCategory(category === c ? "" : c)}>
                <Icon size={13} /> {c}
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="glass-card error-alert" role="alert">
          <div className="error-message">{error}</div>
          <button type="button" className="weather-button" onClick={() => { setError(null); load(); }}>Try again</button>
        </div>
      )}
      {!data && !error && <p className="gems-count">Loading hidden gems…</p>}

      {data && (
        <>
          <p className="gems-count">
            Showing {gems.length} of {data.total}
            {(state || category || query) && (
              <button type="button" className="gems-clear" onClick={() => { setState(""); setCategory(""); setQuery(""); }}>Clear filters</button>
            )}
          </p>
          {gems.length === 0 ? (
            <div className="glass-card gems-empty">No places match. Try another word or clear the filters.</div>
          ) : (
            <div className="gems-grid">
              {gems.map((g) => {
                const Icon = categoryIcon(g.category);
                const photo = gemPhoto(g);
                return (
                  <article key={g.id} className="gem-card">
                    <div className="gem-visual">
                      {photo ? <img src={photo.src} alt={`${g.name}, ${g.state}`} loading="lazy" /> : <Icon size={30} />}
                      <span className="gem-category"><Icon size={12} /> {g.category}</span>
                      {photo?.credit && (
                        <a className="gem-credit" href={photo.credit.url} target="_blank" rel="noopener noreferrer"
                          title={`Photo: ${photo.credit.author} (${photo.credit.license}), Wikimedia Commons`}>
                          © {photo.credit.author.length > 26 ? `${photo.credit.author.slice(0, 24)}…` : photo.credit.author} · {photo.credit.license}
                        </a>
                      )}
                    </div>
                    <div className="gem-body">
                      <span className="gem-region">{g.state} · {g.area}</span>
                      <h3>{g.name}</h3>
                      <p>{g.why}</p>
                      <span className="gem-season"><Clock size={12} /> Best {g.best_time}</span>
                      <div className="gem-actions">
                        <button type="button" className="gem-plan" onClick={() => onPickDestination(g.plan_value)}>
                          Plan a trip <ArrowRight size={13} />
                        </button>
                        {g.map_url && (
                          <a href={g.map_url} target="_blank" rel="noreferrer" className="gem-map"><MapPin size={13} /> Map</a>
                        )}
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
          <p className="gems-footnote">
            <Gem size={12} /> Photos are from Wikimedia Commons under the licence shown on each image; tap a credit to see the original. Some border and island areas (Ladakh, Sikkim, Arunachal Pradesh, Nagaland, Lakshadweep, Andaman & Nicobar) need permits; check current rules and travel advisories before you go.
          </p>
        </>
      )}
    </section>
  );
}
