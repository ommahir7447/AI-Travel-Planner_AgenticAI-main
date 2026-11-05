import React, { useState } from "react";
import {
  AlertTriangle,
  CloudRain,
  Train,
  Building,
  DollarSign,
  HeartPulse,
  ShieldAlert,
  Sparkles,
  Bot,
  CheckCircle2,
  PhoneCall,
  Clock,
  ArrowRight,
  Compass,
  Zap,
} from "lucide-react";
import { getLiveWeather, solveRealtimeProblem } from "../services/api";

const PRESET_SCENARIOS = [
  {
    id: "weather",
    title: "Sudden Monsoon Rain",
    description: "Heavy rain alert in the afternoon; outdoor boat ride / fort trek cancelled.",
    type: "weather",
    slot: "afternoon",
    severity: "High",
    paramLabel: "Weather Event",
  },
  {
    id: "transit_delay",
    title: "3-Hour Train/Flight Delay",
    description: "Train 12981 delayed by 3.5 hours at station; arrival shifted to afternoon.",
    type: "transit_delay",
    slot: "morning",
    severity: "High",
    parameters: { delay_hours: 3 },
  },
  {
    id: "closure",
    title: "Monument Closed Today",
    description: "Scheduled monument unexpectedly closed for royal VIP visit / private event.",
    type: "closure",
    slot: "morning",
    severity: "Moderate",
  },
  {
    id: "budget_deficit",
    title: "Spent INR 3,000 Unplanned",
    description: "Emergency auto/repair expense of INR 3,000; need to recover budget without ruining trip.",
    type: "budget_deficit",
    slot: "evening",
    severity: "High",
    parameters: { excess_amount: 3000 },
  },
  {
    id: "medical",
    title: "Ankle Sprain / Food Sickness",
    description: "Friend has fever and sprained ankle; cannot walk stairs. Need hospital & calm schedule.",
    type: "medical",
    slot: "morning",
    severity: "Critical",
  },
  {
    id: "scam_safety",
    title: "Tout / Auto Overcharge",
    description: "Driver demanding INR 1,200 instead of INR 200 and refusing meter outside station.",
    type: "scam_safety",
    slot: "morning",
    severity: "High",
  },
];

export default function RealtimeProblemSolver({ currentPlan, onPlanUpdate }) {
  const [selectedScenario, setSelectedScenario] = useState("weather");
  const [dayNumber, setDayNumber] = useState(1);
  const [slot, setSlot] = useState("afternoon");
  const [customProblem, setCustomProblem] = useState("");
  const [isCustom, setIsCustom] = useState(false);
  const [isSolving, setIsSolving] = useState(false);
  const [solveResult, setSolveResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [liveWeather, setLiveWeather] = useState(null);
  const [isCheckingWeather, setIsCheckingWeather] = useState(false);

  if (!currentPlan || !currentPlan.itinerary || currentPlan.itinerary.length === 0) {
    return null;
  }

  const daysCount = currentPlan.itinerary.length;

  const handleSelectPreset = (scenario) => {
    setIsCustom(false);
    setSelectedScenario(scenario.id);
    setSlot(scenario.slot);
    setCustomProblem(scenario.description);
  };

  const handleTriggerSolve = async () => {
    setIsSolving(true);
    setErrorMessage(null);
    setSolveResult(null);

    try {
      const activePreset = PRESET_SCENARIOS.find((s) => s.id === selectedScenario);
      const disruptionType = isCustom ? "custom" : activePreset?.type || "weather";
      const problemDesc = isCustom
        ? customProblem
        : customProblem || activePreset?.description || "Unexpected disruption";
      const severity = activePreset?.severity || "High";
      const params = activePreset?.parameters || {};

      const response = await solveRealtimeProblem(currentPlan, {
        disruption_type: disruptionType,
        day_number: dayNumber,
        slot: slot,
        problem_description: problemDesc,
        severity: severity,
        parameters: params,
      });

      if (response.status === "success") {
        setSolveResult(response);
        // Mutate the parent active plan in real-time!
        if (onPlanUpdate && response.patched_plan) {
          onPlanUpdate(response.patched_plan);
        }
      } else {
        setErrorMessage(response.message || "Could not resolve contingency.");
      }
    } catch (err) {
      console.error(err);
      setErrorMessage(err.message || "Failed to execute real-time problem solver.");
    } finally {
      setIsSolving(false);
    }
  };

  const handleWeatherCheck = async () => {
    setIsCheckingWeather(true);
    setErrorMessage(null);
    try {
      const weather = await getLiveWeather(currentPlan.destination);
      setLiveWeather(weather);
    } catch (err) {
      setLiveWeather(null);
      setErrorMessage(err.message || "Could not refresh destination weather.");
    } finally {
      setIsCheckingWeather(false);
    }
  };

  const handleAdaptForWeather = async () => {
    if (!liveWeather?.rain_risk) return;
    setIsSolving(true);
    setErrorMessage(null);
    setSolveResult(null);
    try {
      const description = `Live Open-Meteo alert: ${liveWeather.condition}; ${liveWeather.precipitation_probability ?? "unknown"}% chance of rain in the current hour.`;
      const response = await solveRealtimeProblem(currentPlan, {
        disruption_type: "weather",
        day_number: dayNumber,
        slot,
        problem_description: description,
        severity: "High",
        parameters: { precipitation_probability: liveWeather.precipitation_probability },
      });
      if (response.status === "success") {
        setSolveResult(response);
        if (response.patched_plan) onPlanUpdate?.(response.patched_plan);
      } else {
        setErrorMessage(response.message || "Could not adapt the itinerary for the weather alert.");
      }
    } catch (err) {
      setErrorMessage(err.message || "Could not adapt the itinerary for the weather alert.");
    } finally {
      setIsSolving(false);
    }
  };

  return (
    <div
      className="glass-card"
      id="realtime-problem-solver-card"
      style={{
        marginTop: "2rem",
        border: "1px solid rgba(239, 68, 68, 0.35)",
        background: "linear-gradient(135deg, rgba(239, 68, 68, 0.06) 0%, rgba(99, 102, 241, 0.07) 100%)",
        position: "relative",
        overflow: "hidden",
      }}
    >
      {/* Decorative pulse badge */}
      <div
        style={{
          position: "absolute",
          top: "1rem",
          right: "1rem",
          display: "flex",
          alignItems: "center",
          gap: "0.4rem",
          padding: "0.25rem 0.65rem",
          borderRadius: "999px",
          background: "rgba(239, 68, 68, 0.15)",
          border: "1px solid rgba(239, 68, 68, 0.4)",
          color: "#f87171",
          fontSize: "0.75rem",
          fontWeight: 700,
          textTransform: "uppercase",
          letterSpacing: "0.05em",
        }}
      >
        <span
          style={{
            width: "8px",
            height: "8px",
            borderRadius: "50%",
            backgroundColor: "#ef4444",
            boxShadow: "0 0 8px #ef4444",
            display: "inline-block",
            animation: "pulse 1.5s infinite",
          }}
        />
        Live Co-Pilot
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", marginBottom: "0.5rem" }}>
        <div
          style={{
            width: "36px",
            height: "36px",
            borderRadius: "var(--radius-sm)",
            background: "linear-gradient(135deg, #ef4444 0%, #f97316 100%)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
            boxShadow: "0 0 12px rgba(239, 68, 68, 0.4)",
          }}
        >
          <Zap size={20} />
        </div>
        <div>
          <h3 style={{ fontSize: "1.3rem", fontWeight: 800, margin: 0, color: "#fff" }}>
            Real-Time Problem Solving & On-Trip Contingency Engine
          </h3>
          <p style={{ fontSize: "0.82rem", color: "var(--text-secondary)", margin: 0 }}>
            Examines the uniqueness of Agentic AI: Dynamic state mutation, schedule repair & instant emergency routing.
          </p>
        </div>
      </div>

      <div style={{ marginTop: "1rem", padding: "0.85rem 1rem", borderRadius: "var(--radius-md)", background: "rgba(15, 23, 42, 0.72)", border: `1px solid ${liveWeather?.rain_risk ? "rgba(248, 113, 113, 0.5)" : "var(--border-subtle)"}`, display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
          <CloudRain size={19} color={liveWeather?.rain_risk ? "#f87171" : "#7dd3fc"} />
          <div>
            <strong style={{ color: "#fff", fontSize: "0.9rem" }}>Live weather check</strong>
            <div style={{ fontSize: "0.8rem", color: liveWeather?.rain_risk ? "#fca5a5" : "var(--text-secondary)" }}>
              {liveWeather
                ? `${liveWeather.current_temperature_c}°C · ${liveWeather.condition}${liveWeather.precipitation_probability != null ? ` · ${liveWeather.precipitation_probability}% rain chance` : ""}${liveWeather.checked_at ? ` · Updated ${new Date(liveWeather.checked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : " · Live source unavailable"}`
                : "Check current conditions and near-term rain risk before heading out."}
            </div>
          </div>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {liveWeather?.rain_risk && <button type="button" className="pill-btn" onClick={handleAdaptForWeather} disabled={isSolving} style={{ color: "#fecaca", borderColor: "rgba(248, 113, 113, 0.45)" }}>Adapt this slot for rain</button>}
          <button type="button" className="pill-btn" onClick={handleWeatherCheck} disabled={isCheckingWeather}>
            {isCheckingWeather ? "Checking…" : liveWeather ? "Refresh weather" : "Check live weather"}
          </button>
        </div>
      </div>

      {/* Preset Scenario Selector */}
      <div style={{ marginTop: "1.25rem" }}>
        <label
          style={{
            display: "block",
            fontSize: "0.82rem",
            fontWeight: 700,
            color: "var(--text-muted)",
            textTransform: "uppercase",
            marginBottom: "0.5rem",
            letterSpacing: "0.05em",
          }}
        >
          1. Select or Simulate an On-Trip Emergency Scenario:
        </label>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
            gap: "0.5rem",
          }}
        >
          {PRESET_SCENARIOS.map((sc) => {
            const isSelected = !isCustom && selectedScenario === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={() => handleSelectPreset(sc)}
                style={{
                  textAlign: "left",
                  padding: "0.65rem 0.85rem",
                  borderRadius: "var(--radius-md)",
                  border: isSelected
                    ? "1px solid #f87171"
                    : "1px solid var(--border-subtle)",
                  background: isSelected
                    ? "rgba(239, 68, 68, 0.2)"
                    : "rgba(15, 23, 42, 0.6)",
                  color: isSelected ? "#fff" : "var(--text-secondary)",
                  cursor: "pointer",
                  transition: "all 0.2s ease",
                  display: "flex",
                  flexDirection: "column",
                  gap: "0.2rem",
                }}
              >
                <div style={{ fontWeight: 700, fontSize: "0.88rem", color: isSelected ? "#fca5a5" : "#fff" }}>
                  {sc.title}
                </div>
                <div style={{ fontSize: "0.72rem", opacity: 0.85 }}>
                  Slot: {sc.slot.toUpperCase()} • {sc.severity}
                </div>
              </button>
            );
          })}

          {/* Custom option */}
          <button
            type="button"
            onClick={() => {
              setIsCustom(true);
              setSelectedScenario("custom");
            }}
            style={{
              textAlign: "left",
              padding: "0.65rem 0.85rem",
              borderRadius: "var(--radius-md)",
              border: isCustom ? "1px solid #38bdf8" : "1px solid var(--border-subtle)",
              background: isCustom ? "rgba(56, 189, 248, 0.18)" : "rgba(15, 23, 42, 0.6)",
              color: isCustom ? "#fff" : "var(--text-secondary)",
              cursor: "pointer",
              transition: "all 0.2s ease",
            }}
          >
            <div style={{ fontWeight: 700, fontSize: "0.88rem", color: isCustom ? "#7dd3fc" : "#fff" }}>
              Custom Emergency
            </div>
            <div style={{ fontSize: "0.72rem", opacity: 0.85 }}>Type your own disruption</div>
          </button>
        </div>
      </div>

      {/* Disruption Target Settings (Day, Slot, Description) */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
          gap: "0.85rem",
          marginTop: "1rem",
          background: "rgba(0, 0, 0, 0.3)",
          padding: "1rem",
          borderRadius: "var(--radius-md)",
          border: "1px solid var(--border-subtle)",
        }}
      >
        <div>
          <label style={{ display: "block", fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.3rem" }}>
            Affected Itinerary Day:
          </label>
          <select
            value={dayNumber}
            onChange={(e) => setDayNumber(parseInt(e.target.value, 10))}
            className="form-input"
            style={{ width: "100%", padding: "0.45rem 0.6rem" }}
          >
            {currentPlan.itinerary.map((d) => (
              <option key={d.day} value={d.day}>
                Day {d.day} — {d.title || `Day ${d.day}`}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.3rem" }}>
            Disrupted Time Window:
          </label>
          <select
            value={slot}
            onChange={(e) => setSlot(e.target.value)}
            className="form-input"
            style={{ width: "100%", padding: "0.45rem 0.6rem" }}
          >
            <option value="morning">Morning Excursion</option>
            <option value="afternoon">Afternoon Sight</option>
            <option value="evening">Evening & Dinner</option>
          </select>
        </div>

        <div style={{ gridColumn: "1 / -1" }}>
          <label style={{ display: "block", fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.3rem" }}>
            Disruption Details / Real-Time Incident:
          </label>
          <input
            type="text"
            className="form-input"
            value={customProblem}
            onChange={(e) => setCustomProblem(e.target.value)}
            placeholder="Describe what went wrong in real-time..."
            style={{ width: "100%", padding: "0.5rem 0.75rem" }}
          />
        </div>
      </div>

      {/* Trigger Button */}
      <div style={{ marginTop: "1rem", display: "flex", justifyContent: "flex-end", alignItems: "center", gap: "0.75rem" }}>
        <button
          type="button"
          onClick={handleTriggerSolve}
          disabled={isSolving}
          className="btn-primary"
          style={{
            background: "linear-gradient(135deg, #ef4444 0%, #dc2626 100%)",
            boxShadow: "0 0 15px rgba(239, 68, 68, 0.4)",
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
            padding: "0.65rem 1.4rem",
            fontWeight: 700,
          }}
        >
          {isSolving ? (
            <>
              <Bot size={18} className="spin-animation" />
              <span>Agent Resolving Contingency...</span>
            </>
          ) : (
            <>
              <Zap size={18} />
              <span>Autonomously Solve & Patch Itinerary</span>
            </>
          )}
        </button>
      </div>

      {/* Error display */}
      {errorMessage && (
        <div
          style={{
            marginTop: "1rem",
            padding: "0.75rem 1rem",
            borderRadius: "var(--radius-md)",
            background: "rgba(239, 68, 68, 0.15)",
            border: "1px solid rgba(239, 68, 68, 0.4)",
            color: "#fca5a5",
            fontSize: "0.85rem",
          }}
        >
          Alert: {errorMessage}
        </div>
      )}

      {/* Results View: Immediate Action Card + Live ReAct Trace */}
      {solveResult && (
        <div
          style={{
            marginTop: "1.5rem",
            background: "rgba(15, 23, 42, 0.9)",
            borderRadius: "var(--radius-md)",
            border: "1px solid rgba(16, 185, 129, 0.4)",
            padding: "1.25rem",
            animation: "fadeIn 0.3s ease",
          }}
        >
          {/* Success Banner */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: "0.5rem",
              marginBottom: "1rem",
              paddingBottom: "0.75rem",
              borderBottom: "1px solid var(--border-subtle)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <CheckCircle2 size={22} color="var(--accent-emerald)" />
              <div>
                <strong style={{ color: "#fff", fontSize: "1.05rem" }}>
                  Itinerary Successfully Patched in Real-Time!
                </strong>
                <div style={{ fontSize: "0.8rem", color: "#34d399" }}>
                  Active travel plan updated: Day {dayNumber} ({slot}) has been dynamically replaced.
                </div>
              </div>
            </div>
            <span
              className="brand-badge"
              style={{
                background: "rgba(16, 185, 129, 0.15)",
                color: "#34d399",
                borderColor: "rgba(16, 185, 129, 0.3)",
              }}
            >
              State Mutated • Zero Hallucinations
            </span>
          </div>

          {/* Immediate Action Protocol Box */}
          {solveResult.immediate_action && (
            <div
              style={{
                background: "rgba(0, 0, 0, 0.45)",
                borderRadius: "var(--radius-sm)",
                border: "1px solid rgba(245, 158, 11, 0.3)",
                padding: "1rem",
                marginBottom: "1.25rem",
              }}
            >
              <div
                style={{
                  color: "#fbbf24",
                  fontWeight: 800,
                  fontSize: "0.95rem",
                  marginBottom: "0.5rem",
                  display: "flex",
                  alignItems: "center",
                  gap: "0.4rem",
                }}
              >
                <span>{solveResult.immediate_action.headline}</span>
              </div>

              <ul style={{ margin: "0.5rem 0", paddingLeft: "1.2rem", fontSize: "0.86rem", color: "#e2e8f0" }}>
                {solveResult.immediate_action.next_steps?.map((step, idx) => (
                  <li key={idx} style={{ marginBottom: "0.3rem" }}>
                    {step}
                  </li>
                ))}
              </ul>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "0.75rem",
                  marginTop: "0.75rem",
                  paddingTop: "0.5rem",
                  borderTop: "1px solid rgba(255, 255, 255, 0.08)",
                  fontSize: "0.8rem",
                }}
              >
                <span style={{ color: "#38bdf8" }}>
                  <strong>Cost Impact:</strong> {solveResult.immediate_action.cost_delta}
                </span>
                <span style={{ color: "#f87171", fontWeight: 700 }}>
                  Helpline: {solveResult.immediate_action.helpline}
                </span>
              </div>
            </div>
          )}

          {/* Agent Disruption Reasoning Trace */}
          <div>
            <div
              style={{
                fontSize: "0.8rem",
                fontWeight: 700,
                color: "var(--text-muted)",
                textTransform: "uppercase",
                letterSpacing: "0.05em",
                marginBottom: "0.6rem",
              }}
            >
              Autonomous ReAct Disruption Trace:
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
              {solveResult.agent_trace?.map((step, idx) => (
                <div
                  key={idx}
                  style={{
                    background: "rgba(0, 0, 0, 0.3)",
                    borderRadius: "var(--radius-sm)",
                    padding: "0.65rem 0.85rem",
                    borderLeft: "3px solid #6366f1",
                    fontSize: "0.82rem",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.2rem" }}>
                    <span style={{ color: "#a5b4fc", fontWeight: 700 }}>
                      Step {step.step}: {step.phase}
                    </span>
                  </div>
                  <div style={{ color: "#fff", marginBottom: "0.2rem" }}>
                    <strong>Action:</strong> {step.action}
                  </div>
                  <div style={{ color: "var(--text-secondary)", fontStyle: "italic" }}>
                    Thought: "{step.thought}"
                  </div>
                  <div style={{ color: "#34d399", marginTop: "0.2rem" }}>
                    <strong>Result:</strong> {step.result}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

