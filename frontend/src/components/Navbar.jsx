import React from "react";
import { Compass, CircleHelp, Gem } from "lucide-react";

export default function Navbar({ backendStatus, currentPage, onNavigate, onOpenUniqueness, onOpenGems, onRefreshStatus, isScrolled }) {
  const isOnline = backendStatus?.status === "healthy";

  return (
    <header className={`navbar${isScrolled ? " is-scrolled" : ""}`}>
      <div className="navbar-container">
        <div className="brand-wrapper">
          <div className="brand-icon-box">
            <Compass size={24} />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <span className="brand-title">WanderAgent</span>
            </div>
            <p className="brand-caption">Travel, thoughtfully planned</p>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.85rem" }}>
          {currentPage !== "planner" && (
            <button type="button" className="nav-plan-button" onClick={() => onNavigate("planner")}>
              {currentPage === "results" ? "Plan another trip" : "Plan a trip"}
            </button>
          )}
          {currentPage !== "gems" && (
            <button type="button" onClick={onOpenGems} className="nav-feature-button">
              <Gem size={15} />
              <span>Hidden gems</span>
            </button>
          )}
          <button
            type="button"
            onClick={onOpenUniqueness}
            className="nav-feature-button"
          >
            <CircleHelp size={15} />
            <span>How it works</span>
          </button>

          <button
            type="button"
            className="status-pill"
            id="backend-status-pill"
            onClick={onRefreshStatus}
            aria-label={isOnline ? "Backend connected. Click to refresh status." : "Backend offline. Click to retry connection."}
            title={isOnline ? "Backend is connected" : "Click to retry backend connection"}
          >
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
                  : "Planner ready"
                : "Backend Offline (Click to Retry)"}
            </span>
          </button>
        </div>
      </div>
    </header>
  );
}
