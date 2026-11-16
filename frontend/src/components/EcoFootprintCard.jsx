import React from "react";
import { Leaf, Trees, Wind, CheckCircle2, Info, ArrowRight } from "lucide-react";

export default function EcoFootprintCard({ ecoInfo }) {
  if (!ecoInfo || !ecoInfo.carbon_footprint) return null;

  const {
    carbon_footprint = {},
    eco_score = {},
    transport_alternatives = [],
    green_hotels = [],
    eco_tips = [],
    sustainability_grade_explanation,
  } = ecoInfo;

  return (
    <div className="glass-card" style={{ marginBottom: "1.75rem" }} id="eco-footprint-card">
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "0.5rem",
          marginBottom: "1rem",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <Leaf size={22} color="var(--accent-emerald)" />
          <h3 style={{ fontSize: "1.25rem", fontWeight: 700, margin: 0 }}>
            Eco-Travel Score & Carbon Accounting (IPCC Grounded)
          </h3>
        </div>
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.3rem 0.8rem",
            borderRadius: "999px",
            background: `${eco_score.color}22`,
            border: `1px solid ${eco_score.color}55`,
            color: eco_score.color,
            fontWeight: 800,
            fontSize: "0.88rem",
          }}
        >
          Grade {eco_score.grade}: {eco_score.label}
        </div>
      </div>

      <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1.25rem" }}>
        {sustainability_grade_explanation}
      </p>

      {/* Metrics Banner */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: "0.75rem",
          marginBottom: "1.5rem",
        }}
      >
        <div
          style={{
            background: "var(--surface-raised)",
            border: "1px solid var(--border-subtle)",
            borderRadius: "var(--radius-md)",
            padding: "0.85rem 1rem",
          }}
        >
          <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", textTransform: "uppercase" }}>
            Total Carbon Footprint
          </div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--text-heading)", marginTop: "0.2rem" }}>
            {carbon_footprint.total_co2_kg} <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>kg CO₂</span>
          </div>
          <div style={{ fontSize: "0.74rem", color: "var(--text-secondary)" }}>
            ~{carbon_footprint.per_person_co2_kg} kg per traveler
          </div>
        </div>

        <div
          style={{
            background: "var(--surface-success)",
            border: "1px solid var(--border-success)",
            borderRadius: "var(--radius-md)",
            padding: "0.85rem 1rem",
          }}
        >
          <div style={{ fontSize: "0.75rem", color: "var(--color-money)", textTransform: "uppercase" }}>
            Trees to Neutralize
          </div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--color-money)", marginTop: "0.2rem" }}>
            {carbon_footprint.trees_to_offset} <span style={{ fontSize: "0.85rem", color: "var(--text-body)" }}>Tree(s)</span>
          </div>
          <div style={{ fontSize: "0.74rem", color: "var(--text-body)" }}>
            Absorbs this footprint over 1 year
          </div>
        </div>

        <div
          style={{
            background: "var(--surface-info)",
            border: "1px solid var(--border-info)",
            borderRadius: "var(--radius-md)",
            padding: "0.85rem 1rem",
          }}
        >
          <div style={{ fontSize: "0.75rem", color: "var(--color-info)", textTransform: "uppercase" }}>
            Intercity Transport CO₂
          </div>
          <div style={{ fontSize: "1.45rem", fontWeight: 800, color: "var(--color-info)", marginTop: "0.2rem" }}>
            {carbon_footprint.intercity_co2_kg} <span style={{ fontSize: "0.85rem", color: "var(--text-body)" }}>kg</span>
          </div>
          <div style={{ fontSize: "0.74rem", color: "var(--text-body)" }}>
            Local transit: {carbon_footprint.local_co2_kg} kg
          </div>
        </div>
      </div>

      {/* Transit Alternatives Carbon Comparison */}
      {transport_alternatives.length > 0 && (
        <div style={{ marginBottom: "1.25rem" }}>
          <div style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-heading)", marginBottom: "0.6rem" }}>
            Transport Emissions Comparison (Same Route):
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "0.5rem" }}>
            {transport_alternatives.map((alt, idx) => (
              <div
                key={idx}
                style={{
                  background: alt.is_selected ? "var(--surface-rust-tint)" : "var(--surface-card)",
                  border: alt.is_selected ? "1px solid var(--border-rust)" : "1px solid var(--border-subtle)",
                  borderRadius: "var(--radius-sm)",
                  padding: "0.6rem 0.8rem",
                  fontSize: "0.8rem",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <div>
                  <strong style={{ color: "var(--text-heading)" }}>{alt.mode}</strong>
                  {alt.is_selected && (
                    <span style={{ fontSize: "0.7rem", color: "var(--color-primary)", display: "block" }}>
                      (Selected Mode)
                    </span>
                  )}
                </div>
                <div style={{ textAlign: "right", color: "var(--color-info)", fontWeight: 700 }}>
                  {alt.co2_kg} kg CO₂
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Eco Tips */}
      {eco_tips.length > 0 && (
        <div
          style={{
            padding: "0.75rem 1rem",
            background: "var(--surface-raised)",
            borderRadius: "var(--radius-sm)",
            border: "1px solid var(--border-subtle)",
            fontSize: "0.8rem",
            color: "var(--text-secondary)",
          }}
        >
          <strong style={{ color: "var(--color-money)" }}>Sustainable Travel Best Practices:</strong>
          <ul style={{ margin: "0.3rem 0 0 1rem", padding: 0 }}>
            {eco_tips.slice(0, 3).map((tip, i) => (
              <li key={i} style={{ marginBottom: "0.2rem" }}>
                {tip}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

