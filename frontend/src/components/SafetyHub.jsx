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
            background: safety_color === "green" ? "var(--surface-success)" : "var(--surface-warm-tint)",
            color: safety_color === "green" ? "var(--color-money)" : "var(--color-warm-label)",
            borderColor: safety_color === "green" ? "var(--border-success)" : "var(--border-rust)",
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
            background: "var(--surface-rust-tint)",
            border: "1px solid var(--border-rust)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "var(--color-rust-strong)" }}>National Ambulance</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--text-heading)" }}>108</div>
          </div>
          <a
            href="tel:108"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "var(--color-primary)",
              color: "var(--text-primary-on-accent)",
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
            background: "var(--surface-info)",
            border: "1px solid var(--border-info)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "var(--text-body)" }}>Police Emergency</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--text-heading)" }}>100</div>
          </div>
          <a
            href="tel:100"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "var(--color-info)",
              color: "var(--text-primary-on-accent)",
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
            background: "var(--surface-warm-tint)",
            border: "1px solid var(--border-warm)",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "var(--color-warm-label)" }}>Tourist Police Helpline</div>
            <div style={{ fontSize: "0.92rem", fontWeight: 800, color: "var(--text-heading)" }}>
              {local_emergency.tourist_police || "1800-111-363"}
            </div>
          </div>
          <a
            href={`tel:${local_emergency.tourist_police || "1800-111-363"}`}
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "var(--color-warm-label)",
              color: "var(--text-primary-on-accent)",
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
            background: "#F6E8EC",
            border: "1px solid #E2C3CC",
            borderRadius: "var(--radius-md)",
            padding: "0.75rem 1rem",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ fontSize: "0.75rem", color: "#8E3B57" }}>Women Safety Helpline</div>
            <div style={{ fontSize: "1.15rem", fontWeight: 800, color: "var(--text-heading)" }}>1091</div>
          </div>
          <a
            href="tel:1091"
            className="pill-btn"
            style={{
              padding: "0.35rem 0.65rem",
              background: "#8E3B57",
              color: "var(--text-primary-on-accent)",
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
            background: "var(--surface-raised)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: "1rem",
          }}
        >
          <div
            style={{
              fontWeight: 700,
              fontSize: "0.95rem",
              color: "var(--text-heading)",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              marginBottom: "0.75rem",
            }}
          >
            <HeartPulse size={16} color="var(--color-primary)" />
            Verified City Hospitals & Emergency Centers
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
            {hospitals.map((h, i) => (
              <div
                key={i}
                style={{
                  background: "var(--surface-card)",
                  borderRadius: "var(--radius-sm)",
                  padding: "0.65rem 0.75rem",
                  fontSize: "0.82rem",
                  borderLeft: h.emergency ? "3px solid var(--color-primary)" : "3px solid var(--color-info)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                  <strong style={{ color: "var(--text-heading)" }}>{h.name}</strong>
                  {h.emergency && (
                    <span
                      style={{
                        fontSize: "0.7rem",
                        padding: "0.1rem 0.4rem",
                        borderRadius: "4px",
                        background: "var(--surface-rust-tint)",
                        color: "var(--color-rust-strong)",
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
                <div style={{ color: "var(--color-info)", fontSize: "0.78rem" }}>
                  Phone: {h.phone} ({h.type})
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Scam Alerts & Health Advisory */}
        <div
          style={{
            background: "var(--surface-raised)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: "1rem",
          }}
        >
          <div
            style={{
              fontWeight: 700,
              fontSize: "0.95rem",
              color: "var(--text-heading)",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              marginBottom: "0.75rem",
            }}
          >
            <AlertTriangle size={16} color="var(--color-warm-label)" />
            Local Scam Alerts & Health Advisories
          </div>

          {health_advisory && (
            <div
              style={{
                background: "var(--surface-warm-tint)",
                border: "1px solid var(--border-rust)",
                borderRadius: "var(--radius-sm)",
                padding: "0.6rem 0.75rem",
                fontSize: "0.8rem",
                color: "var(--text-body)",
                marginBottom: "0.75rem",
              }}
            >
              <strong>Health Tip:</strong> {health_advisory}
            </div>
          )}

          <div style={{ fontSize: "0.82rem", color: "var(--text-body)" }}>
            <div style={{ fontWeight: 700, color: "var(--color-rust-strong)", marginBottom: "0.3rem" }}>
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
            <div style={{ marginTop: "0.75rem", fontSize: "0.78rem", color: "var(--color-primary)" }}>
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

