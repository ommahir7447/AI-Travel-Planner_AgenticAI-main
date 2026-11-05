import React, { useState, useEffect } from "react";
import Navbar from "./components/Navbar";
import TripForm from "./components/TripForm";
import AgentTrace from "./components/AgentTrace";
import ItineraryView from "./components/ItineraryView";
import BudgetSummary from "./components/BudgetSummary";
import ChatAssistant from "./components/ChatAssistant";
import RealtimeProblemSolver from "./components/RealtimeProblemSolver";
import UniquenessInspector from "./components/UniquenessInspector";
import { checkBackendHealth, planTripWithAgent } from "./services/api";
import { Loader2, AlertCircle, ArrowDown, Compass } from "lucide-react";

export default function App() {
  const getPageFromHash = () => {
    const route = window.location.hash.replace(/^#/, "");
    return ["planner", "results"].includes(route) ? route : "home";
  };

  const [currentPage, setCurrentPage] = useState(getPageFromHash);
  const [backendStatus, setBackendStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [tripPlan, setTripPlan] = useState(null);
  const [showUniquenessModal, setShowUniquenessModal] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);

  const navigateTo = (page, replace = false) => {
    setCurrentPage(page);
    const url = page === "home" ? `${window.location.pathname}${window.location.search}#home` : `#${page}`;
    if (replace) window.history.replaceState(null, "", url);
    else window.history.pushState(null, "", url);
    window.scrollTo({ top: 0, behavior: "smooth" });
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
        onRefreshStatus={refreshBackendStatus}
        isScrolled={isScrolled}
      />

      <main className="main-content">
        {currentPage === "home" && <div className="home-landing">
          <section className="hero-section">
            <div className="hero-editorial-grid">
              <div className="hero-lead">
                <div className="hero-edition">WANDERAGENT <span /> PERSONAL JOURNEY PLANNING</div>
                <h1 className="hero-title">
                  Make a trip<br />
                  <em>your own.</em>
                </h1>
              </div>
              <div className="hero-intro">
                <p className="hero-subtitle">
                  Thoughtful itineraries, shaped around the way you like to travel. Set your dates, budget and interests, then make the journey yours.
                </p>
                <a className="btn-primary hero-cta" href="#planner" onClick={(event) => { event.preventDefault(); navigateTo("planner"); }}>
                  Start planning <ArrowDown size={16} />
                </a>
                <p className="hero-footnote">Personal recommendations · Clear trip costs · Practical details</p>
              </div>
            </div>
            <div className="hero-preview-row">
              <aside className="hero-preview-note" aria-label="What your trip plan includes">
                <span className="preview-note-kicker">YOUR TRIP, AT A GLANCE</span>
                <p>A calm, practical view of what each day holds.</p>
                <div className="preview-note-list">
                  <span>Places worth your time</span>
                  <span>Costs shown before you go</span>
                  <span>Simple ways to get around</span>
                </div>
              </aside>
              <div className="itinerary-preview" aria-label="Sample itinerary preview">
                <div className="preview-topline"><span>DAY 1</span><span>UDAIPUR</span></div>
                <div className="preview-time">Morning · 9:00–12:30</div>
                <h2>City Palace</h2>
                <div className="preview-tags"><span>₹300 entry</span><span>Heritage</span></div>
                <div className="preview-transit"><span className="preview-route-dot" />Auto-rickshaw · 10 min from your stay</div>
              </div>
            </div>
          </section>
          <section className="service-intro-strip" aria-label="How WanderAgent helps plan your trip">
            <div className="service-intro-item">
              <span className="service-intro-number">01</span>
              <div><h2>Made around you</h2><p>Shape your days around your dates, interests and travel style.</p></div>
            </div>
            <div className="service-intro-item">
              <span className="service-intro-number">02</span>
              <div><h2>Costs in view</h2><p>See practical estimates for your stay, transport, meals and activities.</p></div>
            </div>
            <div className="service-intro-item">
              <span className="service-intro-number">03</span>
              <div><h2>Ready to adapt</h2><p>Keep useful travel details close and adjust plans as things change.</p></div>
            </div>
          </section>
          <footer className="landing-footer">
            <span className="landing-footer-mark"><Compass size={17} /></span>
            <strong>WanderAgent</strong>
            <span>Travel, thoughtfully planned</span>
          </footer>
        </div>}

        <section className="workflow-page" hidden={currentPage !== "planner"}>
            <div className="workflow-page-heading">
              <button type="button" className="text-back-button" onClick={() => navigateTo("home")}>← Back to introduction</button>
              <span className="hero-edition">YOUR JOURNEY</span>
              <h1>Plan your trip</h1>
              <p>Choose your dates, budget and travel preferences.</p>
            </div>
            <TripForm onSubmit={handlePlanSubmit} isLoading={isLoading} />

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

            {/* Show Agent ReAct Trace */}
            <AgentTrace
              trace={tripPlan.agent_trace}
              wasRevised={tripPlan.was_revised_by_agent}
            />

            {/* Real-Time Problem Solving Engine */}
            <RealtimeProblemSolver
              currentPlan={tripPlan}
              onPlanUpdate={handlePlanUpdate}
            />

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

                <ChatAssistant
                  currentPlan={tripPlan}
                  onPlanUpdate={handlePlanUpdate}
                />
              </div>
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
