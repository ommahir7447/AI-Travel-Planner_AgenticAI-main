import React from "react";
import {
  ShieldCheck,
  PhoneCall,
  HeartPulse,
  AlertTriangle,
  MapPin,
  Info,
  Building,
} from "lucide-react";

export default function SafetyHub({ safetyInfo }) {
  if (!safetyInfo) return null;

  const {
    destination,
    state,
    safety_rating,
    safety_color,
    overall_note,
    national_emergency_numbers = {},
    local_emergency = {},
    hospitals = [],
    police_stations = [],
    health_advisory,
    safety_tips = [],
    scam_alerts = [],
    group_specific_notes = [],
  } = safetyInfo;

  return (
    <div className="glass-card" style={{ marginBottom: "1.75rem" }} id="safety-hub-card">
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "0.5rem",
          marginBottom: "0.75rem",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <ShieldCheck size={22} color="var(--accent-emerald)" />
          <h3 style={{ fontSize: "1.25rem", fontWeight: 700, margin: 0 }}>
            Safety & Emergency Network ({destination}, {state})
          </h3>
        </div>
        <span
          className="brand-badge"
          style={{
            background: safety_color === "green" ? "rgba(16, 185, 129, 0.15)" : "rgba(245, 158, 11, 0.15)",
            color: safety_color === "green" ? "#34d399" : "#fbbf24",
            borderColor: safety_color === "green" ? "rgba(16, 185, 129, 0.3)" : "rgba(245, 158, 11, 0.3)",
          }}
        >
          Safety Rating: {safety_rating}
        </span>
      </div>

      <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", marginBottom: "1.25rem" }}>
        {overall_note}
      </p>

      {/* Emergency Helplines Grid */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "0.65rem",
          marginBottom: "1.5rem",
        }}
      >
        <div
          style={{
            background: "rgba(239, 68, 68, 0.12)",
            border: "1px solid rgba(239, 68, 68, 0.3)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "#fca5a5" }}>National Ambulance</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "#fff" }}>108</div>
          </div>
          <a
            href="tel:108"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "#ef4444",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.3rem",
              fontSize: "0.75rem",
            }}
          >
            <PhoneCall size={13} /> Call
          </a>
        </div>

        <div
          style={{
            background: "rgba(56, 189, 248, 0.12)",
            border: "1px solid rgba(56, 189, 248, 0.3)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "#7dd3fc" }}>Police Emergency</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "#fff" }}>100</div>
          </div>
          <a
            href="tel:100"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "#0284c7",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.3rem",
              fontSize: "0.75rem",
            }}
          >
            <PhoneCall size={13} /> Call
          </a>
        </div>

        <div
          style={{
            background: "rgba(168, 85, 247, 0.12)",
            border: "1px solid rgba(168, 85, 247, 0.3)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "#d8b4fe" }}>Tourist Police Helpline</div>
            <div style={{ fontSize: "0.92rem", fontWeight: 800, color: "#fff" }}>
              {local_emergency.tourist_police || "1800-111-363"}
            </div>
          </div>
          <a
            href={`tel:${local_emergency.tourist_police || "1800-111-363"}`}
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "#9333ea",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.3rem",
              fontSize: "0.75rem",
            }}
          >
            <PhoneCall size={13} /> Call
          </a>
        </div>

        <div
          style={{
            background: "rgba(236, 72, 153, 0.12)",
            border: "1px solid rgba(236, 72, 153, 0.3)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "#f472b6" }}>Women Safety Helpline</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "#fff" }}>1091</div>
          </div>
          <a
            href="tel:1091"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "#db2777",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.3rem",
              fontSize: "0.75rem",
            }}
          >
            <PhoneCall size={13} /> Call
          </a>
        </div>
      </div>

      {/* Hospitals and Scam Alerts in 2 columns */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
        {/* Nearest Hospitals */}
        <div
          style={{
            background: "rgba(15, 23, 42, 0.6)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: "1rem",
          }}
        >
          <div
            style={{
              fontWeight: 700,
              fontSize: "0.95rem",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              marginBottom: "0.75rem",
            }}
          >
            <HeartPulse size={16} color="#ef4444" />
            Verified City Hospitals & Emergency Centers
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
            {hospitals.map((h, i) => (
              <div
                key={i}
                style={{
                  background: "rgba(0, 0, 0, 0.3)",
                  borderRadius: "var(--radius-sm)",
                  padding: "0.65rem 0.75rem",
                  fontSize: "0.82rem",
                  borderLeft: h.emergency ? "3px solid #ef4444" : "3px solid #38bdf8",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                  <strong style={{ color: "#fff" }}>{h.name}</strong>
                  {h.emergency && (
                    <span
                      style={{
                        fontSize: "0.7rem",
                        padding: "0.1rem 0.4rem",
                        borderRadius: "4px",
                        background: "rgba(239, 68, 68, 0.2)",
                        color: "#f87171",
                        fontWeight: 700,
                      }}
                    >
                      24x7 ER
                    </span>
                  )}
                </div>
                <div style={{ color: "var(--text-secondary)", fontSize: "0.76rem", margin: "0.2rem 0" }}>
                  <MapPin size={12} style={{ display: "inline", marginRight: "3px" }} />
                  {h.address}
                </div>
                <div style={{ color: "#38bdf8", fontSize: "0.78rem" }}>
                  Phone: {h.phone} ({h.type})
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Scam Alerts & Health Advisory */}
        <div
          style={{
            background: "rgba(15, 23, 42, 0.6)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: "1rem",
          }}
        >
          <div
            style={{
              fontWeight: 700,
              fontSize: "0.95rem",
              color: "#fff",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              marginBottom: "0.75rem",
            }}
          >
            <AlertTriangle size={16} color="#fbbf24" />
            Local Scam Alerts & Health Advisories
          </div>

          {health_advisory && (
            <div
              style={{
                background: "rgba(245, 158, 11, 0.08)",
                border: "1px solid rgba(245, 158, 11, 0.2)",
                borderRadius: "var(--radius-sm)",
                padding: "0.6rem 0.75rem",
                fontSize: "0.8rem",
                color: "#fde68a",
                marginBottom: "0.75rem",
              }}
            >
              <strong>Health Tip:</strong> {health_advisory}
            </div>
          )}

          <div style={{ fontSize: "0.82rem", color: "#cbd5e1" }}>
            <div style={{ fontWeight: 700, color: "#f87171", marginBottom: "0.3rem" }}>
              Known Tourist Pitfalls to Avoid:
            </div>
            <ul style={{ paddingLeft: "1.1rem", margin: 0 }}>
              {scam_alerts.map((scam, i) => (
                <li key={i} style={{ marginBottom: "0.3rem" }}>
                  {scam}
                </li>
              ))}
            </ul>
          </div>

          {group_specific_notes.length > 0 && (
            <div style={{ marginTop: "0.75rem", fontSize: "0.78rem", color: "#a5b4fc" }}>
              {group_specific_notes.map((note, i) => (
                <div key={i} style={{ marginTop: "0.2rem" }}>
                  ℹ️ {note}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

