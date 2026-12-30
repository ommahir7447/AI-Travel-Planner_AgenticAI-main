import React, { useState, useEffect, useRef, Suspense, lazy } from "react";
import Navbar from "./components/Navbar";
import TripForm from "./components/TripForm";
import AgentTrace from "./components/AgentTrace";
import BudgetSummary from "./components/BudgetSummary";
import ChatAssistant from "./components/ChatAssistant";
import RealtimeProblemSolver from "./components/RealtimeProblemSolver";
import UniquenessInspector from "./components/UniquenessInspector";
import TripMode from "./components/TripMode";
import HiddenGemsPage from "./components/HiddenGemsPage";
import NearbyGems from "./components/NearbyGems";
import { Directory, ListedResults } from "./components/ListedTrips";
import { readRecord, writeRecord } from "./services/trips";
import { getGuides, checkBackendHealth, planTripWithAgent } from "./services/api";
import { Loader2, AlertCircle } from "lucide-react";

const Treks = lazy(() => import("./components/Treks"));
const LandingPage = lazy(() => import("./components/LandingPage"));
const ItineraryView = lazy(() => import("./components/ItineraryView"));

export default function App() {
  const getPageFromHash = () => {
    const route = window.location.hash.replace(/^#/, "");
    if (route === "treks" || route.startsWith("treks/")) return route;
    return ["planner", "results", "gems", "places"].includes(route) ? route : "home";
  };

  const [route, setCurrentPage] = useState(getPageFromHash);
  const [trekDraft, setTrekDraft] = useState(() => readRecord("sessionStorage", "wander.treks.v1"));
  const [backendStatus, setBackendStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [tripPlan, setTripPlan] = useState(() => {
    const plan = readRecord("sessionStorage", "wander.trip.v1");
    if (!plan?.itinerary?.length || !Array.isArray(plan.itinerary) || !plan.budget_summary ||
        !plan.itinerary.every(d => Number.isInteger(d?.day))) return null;
    if (plan.mode === "listed" && (!Array.isArray(plan.guide?.places) || !Array.isArray(plan.travel) ||
        !plan.itinerary.every(d => Array.isArray(d.places)))) return null;
    return plan;
  });
  const [items, setItems] = useState(() => readRecord("localStorage", "wander.places.v1"));
  const [storageError, setStorageError] = useState(false);
  const [catalog, setCatalog] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const active = useRef(null);
  const tracker = { items, toggle(key, status) {
    const next = { ...items };
    if (items[key] === status) delete next[key];
    else next[key] = status;
    setItems(next);
    if (!writeRecord("localStorage", "wander.places.v1", next)) setStorageError(true);
  }};
  const currentPage = route === "results" && !tripPlan ? "planner" : route;
  const retry = () => { setCatalog(null); setAttempt(a => a + 1); };
  function editTrek(slug, fields) {
    const next = { ...trekDraft, [slug]: fields };
    setTrekDraft(next);
    if (!writeRecord("sessionStorage", "wander.treks.v1", next)) setStorageError(true);
  }
  function persistPlan(plan) {
    if (!writeRecord("sessionStorage", "wander.trip.v1", plan)) setStorageError(true);
    setTripPlan(plan);
  }
  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort("timeout"), 20000);
    getGuides(controller.signal).then(setCatalog).catch(() => {
      if (!controller.signal.aborted || controller.signal.reason === "timeout") setCatalog({ error: true });
    }).finally(() => clearTimeout(timer));
    return () => { clearTimeout(timer); controller.abort(); };
  }, [attempt]);
  const [showUniquenessModal, setShowUniquenessModal] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  // Destination chosen from a landing-page card; `key` re-creates the form so it starts pre-filled.
  const [pickedDestination, setPickedDestination] = useState({ name: tripPlan?.request?.destination, key: 0 });
  const [gemsState, setGemsState] = useState("");

  const navigateTo = (page, replace = false) => {
    active.current?.abort();
    setCurrentPage(page);
    setError(null);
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
    let timerId, stopped = false;
    let delay = 2500;
    async function loadStatus() {
      const status = await refreshBackendStatus();
      // If offline, retry polling every 2.5 seconds until connected
      if (!stopped && status?.status !== "healthy") {
        timerId = setTimeout(loadStatus, delay);
        delay = Math.min(delay * 2, 60000);
      }
    }
    loadStatus();
    return () => {
      stopped = true;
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
    const handleHistoryChange = () => { active.current?.abort(); setCurrentPage(getPageFromHash()); };
    window.addEventListener("popstate", handleHistoryChange);
    window.addEventListener("hashchange", handleHistoryChange);
    return () => {
      window.removeEventListener("popstate", handleHistoryChange);
      window.removeEventListener("hashchange", handleHistoryChange);
    };
  }, []);

  useEffect(() => {
    if (route !== currentPage) window.history.replaceState(null, "", "#planner");
  }, [currentPage, route]);

  const handlePlanSubmit = async (formData) => {
    if (formData.trek) {
      editTrek(formData.trek.slug, { origin: formData.origin, date: formData.date });
      navigateTo("treks/" + formData.trek.slug);
      return;
    }
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    const timer = setTimeout(() => controller.abort("timeout"), 90000);
    setIsLoading(true);
    setError(null);
    try {
      const plan = await planTripWithAgent(formData, controller.signal);
      if (!controller.signal.aborted) {
        persistPlan({ ...plan, request: formData });
        navigateTo("results");
      }
    } catch (err) {
      if (controller.signal.reason === "timeout") setError("Planning timed out. Try a listed destination or retry.");
      else if (!controller.signal.aborted) setError(err.message || "Could not plan this trip.");
    } finally {
      clearTimeout(timer);
      active.current = null;
      setIsLoading(false);
    }
  };

  const latestPlan = useRef(tripPlan);
  useEffect(() => { latestPlan.current = tripPlan; }, [tripPlan]);
  const handlePlanUpdate = (newPlan) => {
    if (latestPlan.current === tripPlan) persistPlan({ ...newPlan, request: tripPlan.request });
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
        {storageError && <p role="alert">Browser storage unavailable. Changes will be lost on refresh.</p>}
        {(currentPage === "treks" || currentPage.startsWith("treks/")) &&
          <Suspense fallback={<p role="status">Loading treks…</p>}>
          <Treks slug={currentPage.slice(6)} draft={trekDraft} editTrek={editTrek} tracker={tracker} navigate={navigateTo}/>
          </Suspense>}
        {currentPage === "places" && <Directory catalog={catalog} tracker={tracker}
          onPick={pickDestination} onRetry={retry}/>}
        {currentPage === "home" && (
          <Suspense fallback={<p role="status">Loading destinations…</p>}>
          <LandingPage
            onStart={() => navigateTo("planner")}
            onPickDestination={pickDestination}
            onExploreGems={openGems}
          />
          </Suspense>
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
              <p>Explore India, Nepal and Bhutan. <a href="#places">Browse listings & saved places</a> · <a href="#treks">Plan a trek</a>
                {tripPlan && <> · <a href="#results">Resume {tripPlan.destination}</a></>}</p>
            </div>
            <TripForm
              key={pickedDestination.key}
              initialDestination={pickedDestination.name}
              draft={pickedDestination.key === 0 || pickedDestination.edit ? tripPlan?.request : null}
              catalog={catalog} onRetry={retry}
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

        {tripPlan && currentPage === "results" && (
          <section className="workflow-page results-page" id="results-dashboard" hidden={currentPage !== "results"}>
            <div className="workflow-page-heading results-page-heading">
              <button type="button" className="text-back-button" onClick={() => {
                setPickedDestination(prev => ({ name: tripPlan.request?.destination, key: prev.key + 1, edit: true }));
                navigateTo("planner");
              }}>← Edit trip details</button>
              <span className="hero-edition">YOUR ITINERARY</span>
              <h1>Your journey to {tripPlan.destination}</h1>
              <p>{tripPlan.mode === "listed" ? "Listed places · Check prices with each operator." :
                "Extended India plan · Community and editorial suggestions. All prices, times and transit options are estimates."}</p>
            </div>

            {tripPlan.mode === "listed" ? (
              <ListedResults plan={tripPlan} update={handlePlanUpdate} tracker={tracker}/>
            ) : <>
            {/* 1. The itinerary first: what the traveller came for */}
            <div className="results-grid" style={{ marginTop: "2rem" }}>
              {/* Left Column: Itinerary Day-by-Day */}
              <div>
                <Suspense fallback={<p role="status">Loading itinerary…</p>}>
                  <ItineraryView plan={tripPlan} />
                </Suspense>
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
                withinBudget={tripPlan.budget_summary?.is_within_budget}
              />
            </div>
            </>}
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
