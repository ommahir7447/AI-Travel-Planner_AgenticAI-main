import React, { useState, useEffect } from "react";
import Navbar from "./components/Navbar";
import TripForm from "./components/TripForm";
import AgentTrace from "./components/AgentTrace";
import ItineraryView from "./components/ItineraryView";
import BudgetSummary from "./components/BudgetSummary";
import ChatAssistant from "./components/ChatAssistant";
import RealtimeProblemSolver from "./components/RealtimeProblemSolver";
import UniquenessInspector from "./components/UniquenessInspector";
import LandingPage from "./components/LandingPage";
import TripMode from "./components/TripMode";
import HiddenGemsPage from "./components/HiddenGemsPage";
import NearbyGems from "./components/NearbyGems";
import { checkBackendHealth, planTripWithAgent } from "./services/api";
import { Loader2, AlertCircle } from "lucide-react";

export default function App() {
  const getPageFromHash = () => {
    const route = window.location.hash.replace(/^#/, "");
    return ["planner", "results", "gems"].includes(route) ? route : "home";
  };

  const [currentPage, setCurrentPage] = useState(getPageFromHash);
  const [backendStatus, setBackendStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [tripPlan, setTripPlan] = useState(null);
  const [showUniquenessModal, setShowUniquenessModal] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  // Destination chosen from a landing-page card; `key` re-creates the form so it starts pre-filled.
  const [pickedDestination, setPickedDestination] = useState({ name: null, key: 0 });
  const [gemsState, setGemsState] = useState("");

  const navigateTo = (page, replace = false) => {
    setCurrentPage(page);
    const url = page === "home" ? `${window.location.pathname}${window.location.search}#home` : `#${page}`;
    if (replace) window.history.replaceState(null, "", url);
    else window.history.pushState(null, "", url);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const pickDestination = (name) => {
    setPickedDestination((prev) => ({ name, key: prev.key + 1 }));
    navigateTo("planner");
  };

  const openGems = (state = "") => {
    setGemsState(state);
    navigateTo("gems");
  };

  const refreshBackendStatus = async () => {
    const status = await checkBackendHealth();
    setBackendStatus(status);
    return status;
  };

  useEffect(() => {
    let timerId;
    async function loadStatus() {
      const status = await refreshBackendStatus();
      // If offline, retry polling every 2.5 seconds until connected
      if (!status || status.status !== "healthy") {
        timerId = setTimeout(loadStatus, 2500);
      }
    }
    loadStatus();
    return () => {
      if (timerId) clearTimeout(timerId);
    };
  }, []);

  useEffect(() => {
    const updateScrollState = () => setIsScrolled(window.scrollY > 4);
    updateScrollState();
    window.addEventListener("scroll", updateScrollState, { passive: true });
    return () => window.removeEventListener("scroll", updateScrollState);
  }, []);

  useEffect(() => {
    const handleHistoryChange = () => setCurrentPage(getPageFromHash());
    window.addEventListener("popstate", handleHistoryChange);
    window.addEventListener("hashchange", handleHistoryChange);
    return () => {
      window.removeEventListener("popstate", handleHistoryChange);
      window.removeEventListener("hashchange", handleHistoryChange);
    };
  }, []);

  useEffect(() => {
    if (currentPage === "results" && !tripPlan) navigateTo("planner", true);
  }, [currentPage, tripPlan]);

  const handlePlanSubmit = async (formData) => {
    setIsLoading(true);
    setError(null);
    try {
      const plan = await planTripWithAgent(formData);
      setTripPlan(plan);
      navigateTo("results");
    } catch (err) {
      console.error(err);
      setError(err.message || "Failed to generate travel plan. Please check backend connection.");
    } finally {
      setIsLoading(false);
    }
  };

  const handlePlanUpdate = (newPlan) => {
    setTripPlan(newPlan);
  };

  return (
    <div className="app-layout">
      <Navbar
        backendStatus={backendStatus}
        currentPage={currentPage}
        onNavigate={navigateTo}
        onOpenUniqueness={() => setShowUniquenessModal(true)}
        onOpenGems={() => openGems()}
        onRefreshStatus={refreshBackendStatus}
        isScrolled={isScrolled}
      />

      <main className="main-content">
        {currentPage === "home" && (
          <LandingPage
            onStart={() => navigateTo("planner")}
            onPickDestination={pickDestination}
            onExploreGems={openGems}
            onHowItWorks={() => setShowUniquenessModal(true)}
          />
        )}

        {currentPage === "gems" && (
          <HiddenGemsPage
            key={gemsState}
            initialState={gemsState}
            onPickDestination={pickDestination}
            onBack={() => navigateTo("home")}
          />
        )}

        <section className="workflow-page" hidden={currentPage !== "planner"}>
            <div className="workflow-page-heading">
              <button type="button" className="text-back-button" onClick={() => navigateTo("home")}>← Back to introduction</button>
              <span className="hero-edition">YOUR JOURNEY</span>
              <h1>Plan your trip</h1>
              <p>Choose your dates, budget and travel preferences.</p>
            </div>
            <TripForm
              key={pickedDestination.key}
              initialDestination={pickedDestination.name}
              onSubmit={handlePlanSubmit}
              isLoading={isLoading}
            />

            {isLoading && (
              <div className="glass-card planning-progress" role="status" aria-live="polite">
                <Loader2 size={19} className="spin" />
                <div>
                  <h3>Putting your itinerary together</h3>
                  <p>Checking the details, shaping the days and keeping your budget in view.</p>
                </div>
              </div>
            )}

            {error && (
              <div className="glass-card error-alert" role="alert">
                <AlertCircle size={24} color="var(--accent-rose)" />
                <div>
                  <div className="error-title">We couldn’t build your plan</div>
                  <div className="error-message">{error}</div>
                </div>
              </div>
            )}
        </section>

        {tripPlan && (
          <section className="workflow-page results-page" id="results-dashboard" hidden={currentPage !== "results"}>
            <div className="workflow-page-heading results-page-heading">
              <button type="button" className="text-back-button" onClick={() => navigateTo("planner")}>← Edit trip details</button>
              <span className="hero-edition">YOUR ITINERARY</span>
              <h1>Your journey to {tripPlan.destination}</h1>
              <p>Your itinerary, trip costs and travel details in one place.</p>
            </div>

            {/* 1. The itinerary first: what the traveller came for */}
            <div className="results-grid" style={{ marginTop: "2rem" }}>
              {/* Left Column: Itinerary Day-by-Day */}
              <div>
                <ItineraryView plan={tripPlan} />
              </div>

              {/* Right Column: Budget Breakdown & Interactive Assistant */}
              <div>
                <BudgetSummary
                  budgetSummary={tripPlan.budget_summary}
                  currency={tripPlan.currency}
                  travelers={tripPlan.travelers}
                />

                <NearbyGems
                  gems={tripPlan.nearby_hidden_gems}
                  destination={tripPlan.destination}
                  onPickDestination={pickDestination}
                  onExploreAll={() => openGems()}
                />

                <ChatAssistant
                  currentPlan={tripPlan}
                  onPlanUpdate={handlePlanUpdate}
                />
              </div>
            </div>

            {/* 2. Extra features: Trip Mode monitoring + real-time problem solving */}
            <div style={{ marginTop: "2rem" }}>
              <TripMode
                currentPlan={tripPlan}
                onPlanUpdate={handlePlanUpdate}
              />

              <RealtimeProblemSolver
                currentPlan={tripPlan}
                onPlanUpdate={handlePlanUpdate}
              />
            </div>

            {/* 3. Last: how the agent built this plan (ReAct trace) */}
            <div style={{ marginTop: "2rem" }}>
              <AgentTrace
                trace={tripPlan.agent_trace}
                wasRevised={tripPlan.was_revised_by_agent}
              />
            </div>
          </section>
        )}
      </main>

      {/* Uniqueness & Viva Examiner Inspector Modal */}
      <UniquenessInspector
        isOpen={showUniquenessModal}
        onClose={() => setShowUniquenessModal(false)}
      />

      {currentPage !== "home" && <footer className="footer">
        <p>
          <strong>WanderAgent</strong> · Plan meaningful journeys with more confidence
        </p>
        <p style={{ marginTop: "0.25rem", color: "var(--text-muted)", fontSize: "0.8rem" }}>
          Personalized itineraries · Thoughtful budgets · Practical travel insights
        </p>
      </footer>}
    </div>
  );
}
