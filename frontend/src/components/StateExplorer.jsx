import React, { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, ChevronLeft, ChevronRight, Gem, Star } from "lucide-react";
import { STATE_PLACES } from "../data/statePlaces";

// Every place photo, keyed by its slug (file name without extension).
const PHOTOS = Object.fromEntries(
  Object.entries(
    import.meta.glob("../assets/places/*.webp", { eager: true, query: "?url", import: "default" })
  ).map(([path, url]) => [path.split("/").pop().replace(".webp", ""), url])
);

const FILTERS = [
  { id: "all", label: "All places" },
  { id: "popular", label: "Popular", icon: Star },
  { id: "hidden", label: "Hidden gems", icon: Gem },
];

export default function StateExplorer({ onPickDestination, onExploreGems, defaultState = "Rajasthan" }) {
  const [stateName, setStateName] = useState(defaultState);
  const [filter, setFilter] = useState("all");
  const chipsRef = useRef(null);

  const current = STATE_PLACES.find((s) => s.state === stateName) ?? STATE_PLACES[0];
  const places = useMemo(
    () => current.places.filter((p) => filter === "all" || p.kind === filter),
    [current, filter]
  );
  const counts = useMemo(
    () => ({
      all: current.places.length,
      popular: current.places.filter((p) => p.kind === "popular").length,
      hidden: current.places.filter((p) => p.kind === "hidden").length,
    }),
    [current]
  );

  // Keep the selected state's chip centred in the row (scrolls the row only, never the page).
  useEffect(() => {
    const row = chipsRef.current;
    const chip = row?.querySelector(".is-active");
    if (!row || !chip) return;
    row.scrollTo({ left: chip.offsetLeft - row.clientWidth / 2 + chip.offsetWidth / 2, behavior: "smooth" });
  }, [stateName]);

  const scrollChips = (dir) => {
    const el = chipsRef.current;
    if (el) el.scrollBy({ left: dir * el.clientWidth * 0.7, behavior: "smooth" });
  };

  const pickState = (name) => {
    setStateName(name);
    if (filter !== "all" && !STATE_PLACES.find((s) => s.state === name)?.places.some((p) => p.kind === filter)) {
      setFilter("all");
    }
  };

  return (
    <section className="lp-section lp-states" aria-labelledby="lp-states-title">
      <div className="lp-section-head reveal">
        <span className="lp-kicker">India, state by state</span>
        <h2 id="lp-states-title">Popular spots and hidden gems</h2>
        <p>
          Choose a state to see the places everyone talks about, and the quieter ones most people miss.
        </p>
      </div>

      <div className="lp-states-bar reveal">
        <button type="button" className="lp-states-arrow" onClick={() => scrollChips(-1)} aria-label="Scroll states left">
          <ChevronLeft size={18} />
        </button>
        <div className="lp-states-chips" ref={chipsRef} role="tablist" aria-label="States and union territories">
          {STATE_PLACES.map((s) => (
            <button
              key={s.state}
              type="button"
              role="tab"
              aria-selected={s.state === current.state}
              className={`lp-state-chip${s.state === current.state ? " is-active" : ""}`}
              onClick={() => pickState(s.state)}
            >
              {s.state}
            </button>
          ))}
        </div>
        <button type="button" className="lp-states-arrow" onClick={() => scrollChips(1)} aria-label="Scroll states right">
          <ChevronRight size={18} />
        </button>
      </div>

      <div className="lp-states-filters" role="group" aria-label="Filter places">
        {FILTERS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            className={`lp-filter${filter === id ? " is-active" : ""}`}
            aria-pressed={filter === id}
            disabled={counts[id] === 0}
            onClick={() => setFilter(id)}
          >
            {Icon && <Icon size={14} />} {label} <span className="lp-filter-count">{counts[id]}</span>
          </button>
        ))}
      </div>

      <div className="lp-state-grid" key={`${current.state}-${filter}`}>
        {places.map((p, i) => (
          <a
            key={p.slug}
            href="#planner"
            onClick={(event) => {
              event.preventDefault();
              onPickDestination(p.formValue);
            }}
            aria-label={`Plan a trip to ${p.name}, ${current.state}`}
            className="lp-dest lp-state-card"
            style={{ "--d": `${i * 60}ms` }}
          >
            {PHOTOS[p.slug] && <img src={PHOTOS[p.slug]} alt={p.alt} loading="lazy" />}
            <span className={`lp-place-badge ${p.kind === "hidden" ? "is-hidden" : "is-popular"}`}>
              {p.kind === "hidden" ? <><Gem size={12} /> Hidden gem</> : <><Star size={12} /> Popular</>}
            </span>
            <div className="lp-dest-info">
              <span className="lp-dest-region">{current.state}</span>
              <strong>{p.name}</strong>
              <span className="lp-dest-tag">{p.tag}</span>
              <span className="lp-dest-cta">Plan this trip <ArrowRight size={14} /></span>
            </div>
          </a>
        ))}
      </div>

      {onExploreGems && (
        <div className="lp-gems-more">
          <button type="button" className="lp-filter" onClick={() => onExploreGems(current.state)}>
            <Gem size={14} /> See every hidden gem in {current.state} <ArrowRight size={14} />
          </button>
          <button type="button" className="lp-filter" onClick={() => onExploreGems("")}>
            Browse all of India
          </button>
        </div>
      )}
    </section>
  );
}
