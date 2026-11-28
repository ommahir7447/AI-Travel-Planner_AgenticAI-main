import React from "react";
import { Gem, MapPin, Car } from "lucide-react";
import { categoryIcon, gemPhoto } from "./gemCategories";

export default function NearbyGems({ gems, destination, onPickDestination, onExploreAll }) {
  if (!gems?.length) return null;
  return (
    <div className="glass-card nearby-gems">
      <div className="nearby-gems-head">
        <div className="realtime-icon"><Gem size={17} /></div>
        <div>
          <span className="realtime-kicker">HIDDEN GEMS NEARBY</span>
          <h3>Underrated places near {destination}</h3>
        </div>
      </div>
      <ul className="nearby-gems-list">
        {gems.map((g) => {
          const Icon = categoryIcon(g.category);
          const photo = gemPhoto(g);
          return (
            <li key={g.id}>
              {photo ? (
                <img
                  className="nearby-gem-photo"
                  src={photo.src}
                  alt={`${g.name}, ${g.state}`}
                  loading="lazy"
                  title={photo.credit ? `Photo: ${photo.credit.author} (${photo.credit.license}), Wikimedia Commons` : undefined}
                />
              ) : (
                <div className="nearby-gem-icon"><Icon size={15} /></div>
              )}
              <div className="nearby-gem-copy">
                <strong>{g.name}</strong>
                <span className="nearby-gem-why">{g.why}</span>
                <span className="nearby-gem-meta">
                  <Car size={12} /> ~{g.distance_km} km · {g.trip_type} · best {g.best_time}
                </span>
                <span className="nearby-gem-links">
                  {g.map_url && <a href={g.map_url} target="_blank" rel="noreferrer"><MapPin size={12} /> Map</a>}
                  {photo?.credit && (
                    <a href={photo.credit.url} target="_blank" rel="noopener noreferrer" className="nearby-gem-credit">Photo credit</a>
                  )}
                  <button type="button" onClick={() => onPickDestination(g.plan_value)}>Plan a trip here</button>
                </span>
              </div>
            </li>
          );
        })}
      </ul>
      <button type="button" className="weather-button nearby-gems-all" onClick={onExploreAll}>Explore all hidden gems</button>
    </div>
  );
}
