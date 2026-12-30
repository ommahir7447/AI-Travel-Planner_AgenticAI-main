import React, { useState } from "react";
import {
  CloudRain,
  Bot,
  CheckCircle2,
  ArrowRight,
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
    title: "Unexpected Expense",
    description: "An unplanned expense affected the trip budget; adjust the plan without losing the day.",
    type: "budget_deficit",
    slot: "evening",
    severity: "High",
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
  const [expenseAmount, setExpenseAmount] = useState("");

  if (!currentPlan || !currentPlan.itinerary || currentPlan.itinerary.length === 0) {
    return null;
  }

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
      const amount = Number(expenseAmount);
      const params = activePreset?.type === "budget_deficit" && Number.isFinite(amount) && amount > 0
        ? { excess_amount: amount }
        : activePreset?.parameters || {};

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
      className="glass-card realtime-panel"
      id="realtime-problem-solver-card"
    >
      <div className="realtime-heading">
        <div className="realtime-icon"><Zap size={18} /></div>
        <div className="realtime-heading-copy">
          <span className="realtime-kicker">WHILE YOU’RE AWAY</span>
          <h3>Plans change. Yours can too.</h3>
          <p>Check local weather or adjust your itinerary for a delay, closure or other disruption.</p>
        </div>
        <span className="realtime-status"><span /> Trip support</span>
      </div>

      <div className={`weather-check ${liveWeather?.rain_risk ? "weather-check-alert" : ""}`}>
        <div className="weather-check-copy">
          <CloudRain size={19} />
          <div>
            <strong>{liveWeather ? "Destination weather" : "Check destination weather"}</strong>
            <div className="weather-detail">
              {liveWeather
                ? `${liveWeather.current_temperature_c}°C · ${liveWeather.condition}${liveWeather.precipitation_probability != null ? ` · ${liveWeather.precipitation_probability}% rain chance` : ""}${liveWeather.checked_at ? ` · Updated ${new Date(liveWeather.checked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : " · Live source unavailable"}`
                : "Check current conditions and near-term rain risk before heading out."}
            </div>
          </div>
        </div>
        <div className="weather-actions">
          {liveWeather?.rain_risk && <button type="button" className="pill-btn" onClick={handleAdaptForWeather} disabled={isSolving}>Adjust for rain</button>}
          <button type="button" className="weather-button" onClick={handleWeatherCheck} disabled={isCheckingWeather}>
            {isCheckingWeather ? "Checking…" : liveWeather ? "Refresh weather" : "Check live weather"}
          </button>
        </div>
      </div>

      {/* Preset Scenario Selector */}
      <section className="scenario-section">
        <h4>Choose a situation</h4>
        <div className="scenario-grid">
          {PRESET_SCENARIOS.map((sc) => {
            const isSelected = !isCustom && selectedScenario === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={() => handleSelectPreset(sc)}
                className={`scenario-option ${isSelected ? "selected" : ""}`}
                aria-pressed={isSelected}
              >
                <span className="scenario-title">{sc.title}</span>
                <span className="scenario-meta">{sc.slot} · {sc.severity}</span>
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
            className={`scenario-option custom-option ${isCustom ? "selected" : ""}`}
            aria-pressed={isCustom}
          >
            <span className="scenario-title">Something else</span>
            <span className="scenario-meta">Describe a different change</span>
          </button>
        </div>
      </section>

      {/* Disruption Target Settings (Day, Slot, Description) */}
      <div className="disruption-fields">
        <div>
          <label className="disruption-label">
            Day to adjust
          </label>
          <select
            value={dayNumber}
            onChange={(e) => setDayNumber(parseInt(e.target.value, 10))}
            className="form-input"
            aria-label="Day to adjust"
          >
            {currentPlan.itinerary.map((d) => (
              <option key={d.day} value={d.day}>
                Day {d.day}{d.title && ` — ${d.title.replace(/^Day \d+:\s*/i, "")}`}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="disruption-label">
            Time of day
          </label>
          <select
            value={slot}
            onChange={(e) => setSlot(e.target.value)}
            className="form-input"
            aria-label="Time of day"
          >
            <option value="morning">Morning Excursion</option>
            <option value="afternoon">Afternoon Sight</option>
            <option value="evening">Evening & Dinner</option>
          </select>
        </div>

        {!isCustom && selectedScenario === "budget_deficit" && (
          <div>
            <label className="disruption-label" htmlFor="unexpected-expense">
              Unexpected expense ({currentPlan.currency})
            </label>
            <input
              type="number"
              id="unexpected-expense"
              className="form-input"
              value={expenseAmount}
              onChange={(e) => setExpenseAmount(e.target.value)}
              min="0.01" step="0.01"
              inputMode="decimal"
              placeholder="Enter the amount"
            />
          </div>
        )}

        <div className="disruption-description">
          <label className="disruption-label" htmlFor="disruption-details">
            What changed?
          </label>
          <input
            type="text"
            id="disruption-details"
            className="form-input"
            value={customProblem}
            onChange={(e) => setCustomProblem(e.target.value)}
            placeholder="Add a few details to help adjust your plan"
          />
        </div>
      </div>

      {/* Trigger Button */}
      <div className="realtime-actions">
        <button
          type="button"
          onClick={handleTriggerSolve}
          disabled={isSolving}
          className="btn-primary realtime-submit"
        >
          {isSolving ? (
            <>
              <Bot size={18} className="spin-animation" />
              <span>Updating your itinerary…</span>
            </>
          ) : (
            <>
              <span>Update itinerary</span>
              <ArrowRight size={16} />
            </>
          )}
        </button>
      </div>

      {/* Error display */}
      {errorMessage && (
        <div className="realtime-error" role="alert">{errorMessage}</div>
      )}

      {/* Results View: Immediate Action Card + Live ReAct Trace */}
      {solveResult && (
        <div className="realtime-result">
          {/* Success Banner */}
          <div className="result-heading">
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <CheckCircle2 size={22} color="var(--accent-emerald)" />
              <div>
                <strong className="result-title">Your itinerary has been updated</strong>
                <div className="result-description">
                  Changes applied to Day {dayNumber}, {slot}.
                </div>
              </div>
            </div>
          </div>

          {/* Immediate Action Protocol Box */}
          {solveResult.immediate_action && (
            <div className="immediate-action-card">
              <div className="immediate-action-title">
                <span>{solveResult.immediate_action.headline}</span>
              </div>

              <ul className="immediate-action-list">
                {solveResult.immediate_action.next_steps?.map((step, idx) => (
                  <li key={idx}>
                    {step}
                  </li>
                ))}
              </ul>

              <div className="action-meta">
                <span>
                  <strong>Cost Impact:</strong> {solveResult.immediate_action.cost_delta}
                </span>
                <span className="helpline-detail">
                  Helpline: {solveResult.immediate_action.helpline}
                </span>
              </div>
            </div>
          )}

          {/* Agent Disruption Reasoning Trace */}
          <div>
            <h4 className="trace-heading">What changed</h4>
            <div className="realtime-trace-list">
              {solveResult.agent_trace?.map((step, idx) => (
                <div className="realtime-trace-step" key={idx}>
                  <div className="trace-phase">
                    <span>
                      Step {step.step}: {step.phase}
                    </span>
                  </div>
                  <div className="trace-action">
                    <strong>Action:</strong> {step.action}
                  </div>
                  <div className="trace-thought">
                    {step.thought}
                  </div>
                  <div className="trace-result">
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

