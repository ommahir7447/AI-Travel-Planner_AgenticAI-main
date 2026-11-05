import React, { useState } from "react";
import { CheckSquare, Square, Luggage, Sparkles, CheckCircle2 } from "lucide-react";

export default function PackingChecklist({ packingList }) {
  const [checkedItems, setCheckedItems] = useState({});

  if (!packingList || !packingList.items_by_category) return null;

  const {
    destination,
    weather_label,
    luggage_recommendation,
    total_items,
    packing_tips = [],
    items_by_category = {},
  } = packingList;

  const toggleItem = (name) => {
    setCheckedItems((prev) => ({
      ...prev,
      [name]: !prev[name],
    }));
  };

  const checkedCount = Object.values(checkedItems).filter(Boolean).length;
  const progressPercent = Math.min(100, Math.round((checkedCount / Math.max(1, total_items)) * 100));

  return (
    <div className="glass-card" style={{ marginBottom: "1.75rem" }} id="packing-checklist-card">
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
          <Luggage size={22} color="var(--accent-cyan)" />
          <h3 style={{ fontSize: "1.25rem", fontWeight: 700, margin: 0 }}>
            Smart Weather-Adaptive Packing Checklist
          </h3>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <span className="brand-badge" style={{ background: "rgba(56, 189, 248, 0.15)", color: "#38bdf8" }}>
            Climate: {weather_label}
          </span>
          <span className="brand-badge" style={{ background: "rgba(16, 185, 129, 0.15)", color: "#34d399" }}>
            {luggage_recommendation}
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div style={{ marginBottom: "1.25rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: "0.3rem" }}>
          <span style={{ color: "var(--text-secondary)" }}>
            Packing Readiness: <strong>{checkedCount}</strong> of <strong>{total_items}</strong> items packed
          </span>
          <span style={{ color: progressPercent === 100 ? "#34d399" : "#38bdf8", fontWeight: 700 }}>
            {progressPercent}%
          </span>
        </div>
        <div
          style={{
            height: "8px",
            background: "rgba(255, 255, 255, 0.08)",
            borderRadius: "999px",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              height: "100%",
              width: `${progressPercent}%`,
              background: progressPercent === 100 ? "var(--accent-emerald)" : "var(--primary-gradient)",
              borderRadius: "999px",
              transition: "width 0.3s ease",
            }}
          />
        </div>
      </div>

      {/* Categories Grid */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "1rem",
        }}
      >
        {Object.entries(items_by_category).map(([category, items]) => (
          <div
            key={category}
            style={{
              background: "rgba(15, 23, 42, 0.6)",
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--radius-md)",
              padding: "0.85rem 1rem",
            }}
          >
            <div
              style={{
                fontSize: "0.88rem",
                fontWeight: 700,
                color: "#a5b4fc",
                marginBottom: "0.6rem",
                borderBottom: "1px solid rgba(255, 255, 255, 0.06)",
                paddingBottom: "0.3rem",
              }}
            >
              {category} ({items.length})
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
              {items.map((item, idx) => {
                const isChecked = !!checkedItems[item.item];
                return (
                  <div
                    key={idx}
                    onClick={() => toggleItem(item.item)}
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: "0.5rem",
                      cursor: "pointer",
                      fontSize: "0.82rem",
                      color: isChecked ? "var(--text-muted)" : "#cbd5e1",
                      textDecoration: isChecked ? "line-through" : "none",
                      transition: "all 0.15s ease",
                    }}
                  >
                    <span style={{ color: isChecked ? "#34d399" : "var(--text-secondary)", marginTop: "2px" }}>
                      {isChecked ? <CheckSquare size={16} /> : <Square size={16} />}
                    </span>
                    <div style={{ flex: 1 }}>
                      <span>{item.item}</span>
                      {item.qty && (
                        <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", marginLeft: "0.4rem" }}>
                          ({item.qty})
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Packing tips */}
      {packing_tips.length > 0 && (
        <div
          style={{
            marginTop: "1.25rem",
            padding: "0.75rem 1rem",
            borderRadius: "var(--radius-sm)",
            background: "rgba(0, 0, 0, 0.25)",
            border: "1px solid var(--border-subtle)",
            fontSize: "0.8rem",
            color: "var(--text-secondary)",
          }}
        >
          <strong style={{ color: "#fff" }}>Pro Luggage Tips:</strong>
          <ul style={{ margin: "0.4rem 0 0 1rem", padding: 0 }}>
            {packing_tips.slice(0, 3).map((tip, i) => (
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

