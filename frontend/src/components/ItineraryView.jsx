import React, { useState } from "react";
import {
  Sun,
  CloudSun,
  Moon,
  Lightbulb,
  Compass,
  Calendar,
  Share2,
  Check,
  Building,
  Utensils,
  MapPin,
  ExternalLink,
  Train,
  Star,
  Info,
  ShieldCheck,
  Luggage,
  Leaf,
} from "lucide-react";
import SafetyHub from "./SafetyHub";
import PackingChecklist from "./PackingChecklist";
import EcoFootprintCard from "./EcoFootprintCard";

const splitHotelPrice = (price) => {
  const match = String(price || "").match(/^(.*?)\s*\((.*)\)\s*$/);
  return match ? { rate: match[1], detail: match[2] } : { rate: String(price || ""), detail: "" };
};

/** Normalises any transport label to flight / train / bus / cab (mirrors the backend's mode_key). */
const modeKey = (mode) => {
  const m = String(mode || "").toLowerCase();
  if (m.includes("flight") || m.includes("air")) return "flight";
  if (m.includes("train") || m.includes("rail")) return "train";
  if (m.includes("bus")) return "bus";
  if (m.includes("cab") || m.includes("drive") || m.includes("car") || m.includes("road")) return "cab";
  return "";
};

const MODE_LABEL = { flight: "Flight", train: "Train", bus: "Bus", cab: "Cab / self-drive" };

const formatSlotTime = (time) => String(time || "")
  .replace(/\b0(\d):/g, "$1:")
  .replace(/\s*(AM|PM)\b/gi, "")
  .replace(/\s*[-–]\s*/g, "–")
  .trim();

export default function ItineraryView({ plan }) {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState("itinerary"); // "itinerary" | "safety" | "packing" | "eco"

  if (!plan || !plan.itinerary) return null;

  const {
    destination,
    starting_location,
    duration_days,
    departure_date,
    return_date,
    travelers,
    travel_style,
    summary,
    best_season,
    transit_advice,
    weather,
    transit_options,
    requested_transport_mode,
    intercity_mode_used,
    accommodations = [],
    must_try_foods = [],
    itinerary = [],
  } = plan;

  const requestedKey = modeKey(requested_transport_mode);
  const usedKey = plan.budget_summary?.inclusions?.intercity_transit === false ? "" : modeKey(intercity_mode_used) || requestedKey;
  const modeSwitched = requestedKey && usedKey && requestedKey !== usedKey;

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(
        `AI Travel Plan: ${starting_location} to ${destination} (${duration_days} Days, ${travel_style} tier):\n${summary}`
      );
      setCopied(true);
    } catch {
      setCopied("failed");
    }
    setTimeout(() => setCopied(false), 2000);
  };

  const getTierClass = (tier) => {
    const t = (tier || "").toLowerCase();
    if (t.includes("free")) return "tier-free";
    if (t.includes("premium")) return "tier-premium";
    return "tier-budget";
  };

  return (
    <div id="itinerary-display-container">
      {/* Destination Header Banner */}
      <div
        className="glass-card itinerary-summary-card"
        style={{
          marginBottom: "1.75rem",
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.4rem", flexWrap: "wrap" }}>
              <span className="brand-badge itinerary-tier-pill">{travel_style} Tier</span>
              {departure_date && return_date && (
                <span className="brand-badge itinerary-date-pill">
                  Dates: {departure_date} to {return_date}
                </span>
              )}
              <span className="brand-badge itinerary-season-pill">
                {best_season ? `Best Season: ${best_season}` : "All Year"}
              </span>
            </div>
            <h2 style={{ fontSize: "1.85rem", fontWeight: 800, marginBottom: "0.5rem" }}>
              {starting_location} → {destination} ({duration_days} Days)
            </h2>
            <p style={{ color: "var(--text-secondary)", fontSize: "0.95rem", maxWidth: "750px" }}>
              {summary}
            </p>
          </div>

          <button
            type="button"
            className="pill-btn"
            onClick={handleShare}
            style={{ display: "flex", alignItems: "center", gap: "0.4rem", padding: "0.5rem 1rem" }}
          >
            {copied === true ? <Check size={16} color="var(--accent-emerald)" /> : <Share2 size={16} />}
            {copied === "failed" ? "Clipboard unavailable" : copied ? "Copied!" : "Copy summary"}
          </button>
        </div>

        {/* Live Weather & Local Advisory Bar */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "0.75rem", marginTop: "1.25rem" }}>
          {weather?.status === "success" && (
            <div
              className="itinerary-info-card climate-card"
              style={{
                padding: "0.75rem 1rem",
                borderRadius: "var(--radius-md)",
                display: "flex",
                alignItems: "flex-start",
                gap: "0.6rem",
                fontSize: "0.85rem",
              }}
            >
              <CloudSun size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
              <div>
                <strong>Open-Meteo · {weather.checked_at?.replace("T", " ")} local</strong> <span className="climate-value">{weather.current_temperature_c}°C ({weather.condition})</span>
                <div className="itinerary-info-detail" style={{ fontSize: "0.78rem", marginTop: "2px" }}>
                  {weather.advisory}
                </div>
              </div>
            </div>
          )}

          {transit_advice && (
            <div
              className="itinerary-info-card transit-advice-card"
              style={{
                padding: "0.75rem 1rem",
                borderRadius: "var(--radius-md)",
                display: "flex",
                alignItems: "flex-start",
                gap: "0.6rem",
                fontSize: "0.85rem",
              }}
            >
              <Compass size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
              <div>
                <strong>Local Transit & Drops:</strong>
                <div className="itinerary-info-detail" style={{ fontSize: "0.78rem", marginTop: "2px" }}>
                  {transit_advice}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Module Navigation Tabs */}
      <div
        style={{
          display: "flex",
          gap: "0.5rem",
          marginBottom: "1.5rem",
          overflowX: "auto",
          paddingBottom: "0.3rem",
        }}
      >
        <button
          type="button"
          onClick={() => setActiveTab("itinerary")}
          className={`pill-btn itinerary-tab ${activeTab === "itinerary" ? "is-active" : ""}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.5rem 1rem",
            fontWeight: 700,
          }}
        >
          <Calendar size={16} /> Day-by-Day Itinerary ({duration_days} Days)
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("safety")}
          className={`pill-btn itinerary-tab ${activeTab === "safety" ? "is-active" : ""}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.5rem 1rem",
            fontWeight: 700,
          }}
        >
          <ShieldCheck size={16} /> Emergency & Safety Net
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("packing")}
          className={`pill-btn itinerary-tab ${activeTab === "packing" ? "is-active" : ""}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.5rem 1rem",
            fontWeight: 700,
          }}
        >
          <Luggage size={16} /> Packing Checklist ({plan.packing_list?.total_items || 0})
        </button>

        <button
          type="button"
          onClick={() => setActiveTab("eco")}
          className={`pill-btn itinerary-tab ${activeTab === "eco" ? "is-active" : ""}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.5rem 1rem",
            fontWeight: 700,
          }}
        >
          <Leaf size={16} /> Eco Score ({plan.eco_info?.eco_score?.grade || "B"})
        </button>
      </div>

      {/* Conditional Sub-Views */}
      {activeTab === "safety" && <SafetyHub safetyInfo={plan.safety_info} />}
      {activeTab === "packing" && <PackingChecklist packingList={plan.packing_list} />}
      {activeTab === "eco" && <EcoFootprintCard ecoInfo={plan.eco_info} />}

      {/* Main Itinerary View */}
      {activeTab === "itinerary" && (
        <>

      {/* Intercity Transportation & Booking Options Card */}
      {transit_options && transit_options.options && transit_options.options.length > 0 && (
        <div className="glass-card" style={{ marginBottom: "1.75rem" }} id="intercity-transit-card">
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.5rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Train size={20} color="var(--accent-cyan)" />
              <h3 style={{ fontSize: "1.25rem", fontWeight: 700 }}>
                Getting there: {starting_location} to {destination}
              </h3>
            </div>
            {transit_options.road_distance_km > 0 && (
              <span className="brand-badge route-distance-pill">
                Route Distance: {transit_options.road_distance_km} km
              </span>
            )}
          </div>
          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
            Distance-based estimates in INR. Confirm service, schedules and fares with the operator.
          </p>
          {modeSwitched && (
            <p className="transit-switch-note">
              <Info size={15} /> You picked {MODE_LABEL[requestedKey]}, but it took the trip over budget, so the agent priced it with {MODE_LABEL[usedKey]}. Your {MODE_LABEL[requestedKey].toLowerCase()} option is still listed below.
            </p>
          )}

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
            {[...transit_options.options]
              .sort((a, b) => (modeKey(b.mode) === usedKey) - (modeKey(a.mode) === usedKey))
              .map((opt, idx) => (
              <div
                key={idx}
                className={`transit-option-card${modeKey(opt.mode) === usedKey ? " is-selected" : ""}`}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                }}
              >
                <div>
                  {modeKey(opt.mode) === usedKey && (
                    <span className="transit-picked-badge">
                      <Check size={13} /> {modeKey(opt.mode) === requestedKey ? "Your choice · counted in budget" : "Counted in budget"}
                    </span>
                  )}
                  <div className="transit-option-heading" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.4rem" }}>
                    <div className="transit-mode" style={{ fontWeight: 700, fontSize: "0.98rem" }}>{opt.mode}</div>
                    <span className="tier-badge tier-budget">{opt.tier}</span>
                  </div>
                  <div className="transit-duration" style={{ fontSize: "0.82rem", marginBottom: "0.4rem" }}>
                    Duration: {opt.duration_formatted}
                  </div>
                  <div className="transit-option-advisory" style={{ fontSize: "0.8rem", marginBottom: "0.6rem" }}>
                    {opt.advisory}
                  </div>

                  {opt.classes && (
                    <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap", marginBottom: "0.6rem" }}>
                      {opt.classes.map((cls, cIdx) => (
                        <span key={cIdx} className="amenity-tag transit-fare" style={{ fontSize: "0.72rem" }}>
                          {cls.class}: ₹{cls.fare_per_person.toLocaleString()} one way
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="transit-option-footer" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.75rem", paddingTop: "0.6rem" }}>
                  <div>
                    <span className="transit-total-label" style={{ fontSize: "0.7rem" }}>
                      {opt.round_trip ? "Round trip" : "Total"} for {travelers} traveler(s):
                    </span>
                    <div className="transit-total" style={{ fontWeight: 800, fontSize: "1.05rem" }}>
                      ₹{opt.total_estimated_fare?.toLocaleString()}
                    </div>
                    {opt.round_trip && opt.one_way_total_fare != null && (
                      <span className="transit-total-label" style={{ fontSize: "0.7rem" }}>
                        ₹{opt.one_way_total_fare.toLocaleString()} each way
                      </span>
                    )}
                  </div>
                  <a
                    href={opt.booking_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="pill-btn active"
                    style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.3rem", fontSize: "0.78rem" }}
                  >
                    <span>{opt.booking_portal.split("/")[0]}</span>
                    <ExternalLink size={13} />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Accommodations & Hotel Recommendations Card */}
      {accommodations && accommodations.length > 0 && (
        <div className="glass-card" style={{ marginBottom: "1.75rem" }} id="hotel-recommendations-card">
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
            <Building size={20} color="var(--accent-cyan)" />
            <h3 style={{ fontSize: "1.25rem", fontWeight: 700 }}>
              Places to stay ({accommodations.length} options)
            </h3>
          </div>
          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
            Stay ideas for your {travel_style} trip. Confirm current rates and availability directly.
          </p>

          <div className="hotels-grid">
            {accommodations.map((hotel, idx) => {
              const priceParts = splitHotelPrice(hotel.price_per_night);
              return (
              <div key={idx} className="hotel-card">
                <div>
                  <div className="hotel-header">
                    <div>
                      <div className="hotel-name">{hotel.name}</div>
                      <div style={{ fontSize: "0.75rem", color: "var(--accent-cyan)", fontWeight: 600 }}>
                        {hotel.type}
                      </div>
                    </div>
                    <div className="hotel-price">
                      <span className="hotel-nightly-rate">{priceParts.rate}</span>
                      {priceParts.detail && <span className="hotel-room-breakdown">{priceParts.detail}</span>}
                    </div>
                  </div>

                  <div className="hotel-meta">
                    <MapPin size={13} color="var(--accent-amber)" />
                    <span>{hotel.neighborhood || hotel.address}</span>
                  </div>

                  {hotel.distance_to_center && (
                    <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "0.4rem" }}>
                      Distance: {hotel.distance_to_center}
                    </div>
                  )}

                  {hotel.rating && (
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.78rem", color: "#fcd34d", marginBottom: "0.5rem" }}>
                      <span style={{ display: "inline-flex", alignItems: "center", gap: "2px", fontWeight: 700 }}>
                        <Star size={13} fill="#fcd34d" /> {hotel.rating}
                      </span>
                      {hotel.review_count && (
                        <span style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>({hotel.review_count})</span>
                      )}
                    </div>
                  )}

                  {hotel.amenities && (
                    <div className="hotel-amenities">
                      {hotel.amenities.map((a, aIdx) => (
                        <span key={aIdx} className="amenity-tag">
                          {a}
                        </span>
                      ))}
                    </div>
                  )}

                  {hotel.why_recommended && (
                    <div className="hotel-reason" style={{ marginBottom: "0.75rem" }}>
                      <strong>Why this stay:</strong> {hotel.why_recommended}
                    </div>
                  )}
                </div>

                <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem" }}>
                  {hotel.source_url && <a href={hotel.source_url} target="_blank" rel="noreferrer">Operator listing</a>}
                  {hotel.booking_url && (
                    <a
                      href={hotel.booking_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="pill-btn active"
                      style={{ flex: 1, textDecoration: "none", textAlign: "center", display: "inline-flex", alignItems: "center", justifyContent: "center", gap: "0.3rem" }}
                    >
                      <span>Check Rates</span>
                      <ExternalLink size={13} />
                    </a>
                  )}
                  {hotel.makemytrip_url && (
                    <a
                      href={hotel.makemytrip_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="pill-btn"
                      style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.3rem" }}
                    >
                      <span>MakeMyTrip</span>
                      <ExternalLink size={13} />
                    </a>
                  )}
                </div>
              </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Regional Must-Try Foods Section */}
      {must_try_foods && must_try_foods.length > 0 && (
        <div className="glass-card" style={{ marginBottom: "1.75rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
            <Utensils size={20} color="var(--accent-amber)" />
            <h3 style={{ fontSize: "1.25rem", fontWeight: 700 }}>
              Local dishes to try
            </h3>
          </div>
          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
            Iconic regional food dishes, flavors, and famous spots in {destination}.
          </p>

          <div className="must-try-grid">
            {must_try_foods.map((food, fIdx) => (
              <div key={fIdx} className="food-item-card">
                <div className="food-name">{food.dish}</div>
                <div className="food-desc">{food.description}</div>
                {food.recommended_spot && (
                  <div className="food-spot">
                    <strong>Recommended Spot:</strong> {food.recommended_spot}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Day by Day Schedule with Verified Sights & Dining Guide */}
      <div>
        <h3 style={{ fontSize: "1.35rem", fontWeight: 800, marginBottom: "1rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <Calendar size={22} color="var(--primary)" /> Your day-by-day plan
        </h3>

        {itinerary.map((day) => (
          <div key={day.day} className="day-card" id={`itinerary-day-${day.day}`}>
            <div className="day-header">
              <div style={{ display: "flex", alignItems: "center", gap: "0.85rem" }}>
                <span className="day-badge">Day {day.day}</span>
                <h3 style={{ fontSize: "1.15rem", fontWeight: 700 }}>{day.title}</h3>
              </div>
            </div>

            {/* Where to Go (Morning, Afternoon, Evening) */}
            <div style={{ marginBottom: "1rem" }}>
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "0.6rem" }}>
                Places to explore
              </div>
              <div className="time-slots">
                {/* Morning */}
                <div className="slot-box">
                  <div className="slot-title">
                    <span style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                      <Sun size={14} color="#A9523A" /> Morning{day.morning?.time ? <> · <span className="slot-time-range">{formatSlotTime(day.morning.time)}</span></> : ""}
                    </span>
                    <span className={`tier-badge ${getTierClass(day.morning?.cost_tier)}`}>
                      {day.morning?.ticket_cost || "Free"}
                    </span>
                  </div>

                  {day.morning?.is_realtime_revised && (
                    <div
                      style={{
                        background: "rgba(239, 68, 68, 0.15)",
                        border: "1px solid rgba(239, 68, 68, 0.4)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.3rem 0.5rem",
                        marginBottom: "0.5rem",
                        fontSize: "0.75rem",
                        color: "#fca5a5",
                      }}
                    >
                      <span style={{ fontWeight: 800, color: "#f87171" }}>
                        {day.morning.revision_badge || "Real-Time Co-Pilot Revision"}:
                      </span>{" "}
                      {day.morning.replacement_reason}
                      {day.morning.original_place && (
                        <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginTop: "2px" }}>
                          Replaced: <del>{day.morning.original_place}</del>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="slot-place-title" style={{ fontWeight: 700, fontSize: "0.95rem", display: "flex", justifyContent: "space-between" }}>
                    <span>{day.morning?.place_to_visit || day.morning?.activity}</span>
                    {day.morning?.map_url && (
                      <a href={day.morning.map_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--accent-cyan)" }}>
                        <MapPin size={15} />
                      </a>
                    )}
                  </div>
                  {day.morning?.place_to_visit && (
                    <div className="slot-activity" style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                      {day.morning?.activity}
                    </div>
                  )}
                  {day.morning?.how_to_reach && (
                    <div className="slot-transit-note" style={{ fontSize: "0.75rem", marginTop: "auto", paddingTop: "0.3rem" }}>
                      <strong>Transit:</strong> {day.morning.how_to_reach}
                    </div>
                  )}
                </div>

                {/* Afternoon */}
                <div className="slot-box">
                  <div className="slot-title">
                    <span style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                      <CloudSun size={14} color="var(--color-info)" /> Afternoon{day.afternoon?.time ? <> · <span className="slot-time-range">{formatSlotTime(day.afternoon.time)}</span></> : ""}
                    </span>
                    <span className={`tier-badge ${getTierClass(day.afternoon?.cost_tier)}`}>
                      {day.afternoon?.ticket_cost || "Free"}
                    </span>
                  </div>

                  {day.afternoon?.is_realtime_revised && (
                    <div
                      style={{
                        background: "rgba(239, 68, 68, 0.15)",
                        border: "1px solid rgba(239, 68, 68, 0.4)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.3rem 0.5rem",
                        marginBottom: "0.5rem",
                        fontSize: "0.75rem",
                        color: "#fca5a5",
                      }}
                    >
                      <span style={{ fontWeight: 800, color: "#f87171" }}>
                        {day.afternoon.revision_badge || "Real-Time Co-Pilot Revision"}:
                      </span>{" "}
                      {day.afternoon.replacement_reason}
                      {day.afternoon.original_place && (
                        <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginTop: "2px" }}>
                          Replaced: <del>{day.afternoon.original_place}</del>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="slot-place-title" style={{ fontWeight: 700, fontSize: "0.95rem", display: "flex", justifyContent: "space-between" }}>
                    <span>{day.afternoon?.place_to_visit || day.afternoon?.activity}</span>
                    {day.afternoon?.map_url && (
                      <a href={day.afternoon.map_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--accent-cyan)" }}>
                        <MapPin size={15} />
                      </a>
                    )}
                  </div>
                  {day.afternoon?.place_to_visit && (
                    <div className="slot-activity" style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                      {day.afternoon?.activity}
                    </div>
                  )}
                  {day.afternoon?.how_to_reach && (
                    <div className="slot-transit-note" style={{ fontSize: "0.75rem", marginTop: "auto", paddingTop: "0.3rem" }}>
                      <strong>Transit:</strong> {day.afternoon.how_to_reach}
                    </div>
                  )}
                </div>

                {/* Evening */}
                <div className="slot-box">
                  <div className="slot-title">
                    <span style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                      <Moon size={14} color="var(--color-info)" /> Evening{day.evening?.time ? <> · <span className="slot-time-range">{formatSlotTime(day.evening.time)}</span></> : ""}
                    </span>
                    <span className={`tier-badge ${getTierClass(day.evening?.cost_tier)}`}>
                      {day.evening?.ticket_cost || "Free"}
                    </span>
                  </div>

                  {day.evening?.is_realtime_revised && (
                    <div
                      style={{
                        background: "rgba(239, 68, 68, 0.15)",
                        border: "1px solid rgba(239, 68, 68, 0.4)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.3rem 0.5rem",
                        marginBottom: "0.5rem",
                        fontSize: "0.75rem",
                        color: "#fca5a5",
                      }}
                    >
                      <span style={{ fontWeight: 800, color: "#f87171" }}>
                        {day.evening.revision_badge || "Real-Time Co-Pilot Revision"}:
                      </span>{" "}
                      {day.evening.replacement_reason}
                      {day.evening.original_place && (
                        <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", marginTop: "2px" }}>
                          Replaced: <del>{day.evening.original_place}</del>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="slot-place-title" style={{ fontWeight: 700, fontSize: "0.95rem", display: "flex", justifyContent: "space-between" }}>
                    <span>{day.evening?.place_to_visit || day.evening?.activity}</span>
                    {day.evening?.map_url && (
                      <a href={day.evening.map_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--accent-cyan)" }}>
                        <MapPin size={15} />
                      </a>
                    )}
                  </div>
                  {day.evening?.place_to_visit && (
                    <div className="slot-activity" style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                      {day.evening?.activity}
                    </div>
                  )}
                  {day.evening?.how_to_reach && (
                    <div className="slot-transit-note" style={{ fontSize: "0.75rem", marginTop: "auto", paddingTop: "0.3rem" }}>
                      <strong>Transit:</strong> {day.evening.how_to_reach}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Dining Guide (Breakfast, Lunch, Dinner) */}
            {day.meals && (
              <div className="dining-section">
                <div className="dining-header">
                  <Utensils size={15} /> Dining Guide (Where to Eat on Day {day.day})
                </div>
                <div className="meals-grid">
                  {day.meals.breakfast && (
                    <div className="meal-box">
                      <div className="meal-type">Breakfast Spot</div>
                      <div className="meal-restaurant">{day.meals.breakfast.restaurant}</div>
                      <div className="meal-dish"><strong>Must-Try:</strong> {day.meals.breakfast.must_try}</div>
                      <div className="meal-cost">Est. Cost: {day.meals.breakfast.approx_cost}</div>
                    </div>
                  )}

                  {day.meals.lunch && (
                    <div className="meal-box">
                      <div className="meal-type">Lunch Spot</div>
                      <div className="meal-restaurant">{day.meals.lunch.restaurant}</div>
                      <div className="meal-dish"><strong>Must-Try:</strong> {day.meals.lunch.must_try}</div>
                      <div className="meal-cost">Est. Cost: {day.meals.lunch.approx_cost}</div>
                    </div>
                  )}

                  {day.meals.dinner && (
                    <div className="meal-box">
                      <div className="meal-type">Dinner Spot</div>
                      <div className="meal-restaurant">{day.meals.dinner.restaurant}</div>
                      <div className="meal-dish"><strong>Must-Try:</strong> {day.meals.dinner.must_try}</div>
                      <div className="meal-cost">Est. Cost: {day.meals.dinner.approx_cost}</div>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Insider Tip */}
            {day.insider_tip && (
              <div className="insider-tip">
                <Lightbulb size={18} style={{ flexShrink: 0, marginTop: "1px" }} />
                <span>
                  <strong>Insider Recommendation:</strong> {day.insider_tip}
                </span>
              </div>
            )}
          </div>
        ))}
      </div>
      </>
      )}
    </div>
  );
}
