import React from "react";
import { Compass, Sparkles, CheckCircle2, AlertCircle } from "lucide-react";

export default function Navbar({ backendStatus, onOpenUniqueness }) {
  const isOnline = backendStatus?.status === "healthy";

  return (
    <header className="navbar">
      <div className="navbar-container">
        <div className="brand-wrapper">
          <div className="brand-icon-box">
            <Compass size={24} />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="brand-title">WanderAgent AI</span>
              <span className="brand-badge">Agentic AI</span>
            </div>
            <p style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              College Mini-Project • Intelligent Travel Planner
            </p>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.85rem" }}>
          <button
            type="button"
            onClick={onOpenUniqueness}
            className="pill-btn"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
              background: "linear-gradient(135deg, rgba(99, 102, 241, 0.2) 0%, rgba(236, 72, 153, 0.2) 100%)",
              borderColor: "rgba(99, 102, 241, 0.4)",
              color: "#fff",
              fontSize: "0.82rem",
              fontWeight: 700,
              cursor: "pointer",
            }}
          >
            <Sparkles size={14} color="#818cf8" />
            <span>Uniqueness Inspector</span>
          </button>

          <div className="status-pill" id="backend-status-pill">
            <span
              className="status-dot"
              style={{
                backgroundColor: isOnline ? "var(--accent-emerald)" : "var(--accent-amber)",
                boxShadow: isOnline
                  ? "0 0 8px var(--accent-emerald)"
                  : "0 0 8px var(--accent-amber)",
              }}
            />
            <span>
              {isOnline
                ? backendStatus.llm_key_configured
                  ? "Gemini API Active"
                  : "Agentic Engine Active"
                : "Backend Offline"}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
