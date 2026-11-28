import React, { useEffect, useRef } from "react";
import {
  ArrowRight,
  Calculator,
  CalendarDays,
  Check,
  CloudSun,
  Compass,
  MapPin,
  RefreshCw,
  Route,
  ShieldCheck,
  Sparkles,
  Wallet,
} from "lucide-react";
import udaipurPhoto from "../assets/landing/udaipur.webp";
import jaipurPhoto from "../assets/landing/jaipur.webp";
import goaPhoto from "../assets/landing/goa.webp";
import varanasiPhoto from "../assets/landing/varanasi.webp";
import keralaPhoto from "../assets/landing/kerala.webp";
import StateExplorer from "./StateExplorer";
import { STATE_PHOTO_CREDITS } from "../data/statePlaces";

const DESTINATIONS = [
  { name: "Jaipur", formValue: "Jaipur, Rajasthan", region: "Rajasthan", tag: "Pink City forts & bazaars", photo: jaipurPhoto, alt: "Hawa Mahal's pink sandstone facade in Jaipur" },
  { name: "Goa", formValue: "Goa (North & South)", region: "West coast", tag: "Beaches, shacks & sunsets", photo: goaPhoto, alt: "Palm trees along Palolem Beach in South Goa" },
  { name: "Varanasi", formValue: "Varanasi, Uttar Pradesh", region: "Uttar Pradesh", tag: "Ghats & Ganga aarti", photo: varanasiPhoto, alt: "Wooden boats on the Ganges at sunrise in Varanasi" },
  { name: "Kerala", formValue: "Kerala (Kochi & Munnar)", region: "South India", tag: "Backwaters & houseboats", photo: keralaPhoto, alt: "A houseboat on the Kerala backwaters" },
];

const STEPS = [
  { icon: Route, title: "Understand the route", text: "Finds both cities on the map, the road distance and today's weather." },
  { icon: Calculator, title: "Estimate every cost", text: "Stay, food, local travel, tickets and the journey, worked out line by line." },
  { icon: ShieldCheck, title: "Check your budget", text: "If it's over, the plan is adjusted step by step until it fits." },
  { icon: CalendarDays, title: "Build your days", text: "Real places, meals and timings for every morning, afternoon and evening." },
];

const FEATURES = [
  { icon: MapPin, title: "Made around you", text: "Shape your days around your dates, interests and travel style." },
  { icon: Wallet, title: "Costs in view", text: "See practical estimates for your stay, transport, meals and activities." },
  { icon: RefreshCw, title: "Ready to adapt", text: "Rain, a delay or a closed monument? Update the day in one click." },
];

const PHOTO_CREDITS = [
  { place: "Udaipur", author: "Kshitiz Sikka", license: "CC BY-SA 4.0", url: "https://commons.wikimedia.org/wiki/File:Backside_view_of_City_palace_(Lake_Pichola,_Udaipur).jpg" },
  { place: "Jaipur", author: "Jakub Hałun", license: "CC BY-SA 4.0", url: "https://commons.wikimedia.org/wiki/File:20191218,_Hawa_Mahal_(The_Palace_of_Winds)_in_Jaipur,_1128_9119.jpg" },
  { place: "Goa", author: "iMahesh", license: "CC BY-SA 4.0", url: "https://commons.wikimedia.org/wiki/File:Palolem_Beach,_South_Goa.jpg" },
  { place: "Varanasi", author: "Schwiki", license: "CC BY-SA 4.0", url: "https://commons.wikimedia.org/wiki/File:Boats_at_sunrise_Ganges_River_Varanasi_Uttar_Pradesh_Schwiki.jpg" },
  { place: "Kerala", author: "RndmCrs", license: "CC0", url: "https://commons.wikimedia.org/wiki/File:A_Houseboat_in_Backwaters_of_Kerala.jpg" },
];

/** Adds `is-visible` to every `.reveal` element once it scrolls into view. */
function useRevealOnScroll(rootRef) {
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return undefined;
    const items = root.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
      items.forEach((el) => el.classList.add("is-visible"));
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15, rootMargin: "0px 0px -40px 0px" }
    );
    items.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [rootRef]);
}

export default function LandingPage({ onStart, onPickDestination, onExploreGems, onHowItWorks }) {
  const rootRef = useRef(null);
  useRevealOnScroll(rootRef);

  const start = (event) => {
    event.preventDefault();
    onStart();
  };

  return (
    <div className="lp" ref={rootRef}>
      {/* ── Hero ─────────────────────────────────────────── */}
      <section className="lp-hero">
        <div className="lp-hero-copy">
          <span className="lp-kicker lp-anim" style={{ "--d": "0ms" }}>
            <Sparkles size={14} /> AI travel planner for India
          </span>
          <h1 className="lp-title lp-anim" style={{ "--d": "80ms" }}>
            Make a trip <em>your own.</em>
          </h1>
          <p className="lp-lead lp-anim" style={{ "--d": "160ms" }}>
            Thoughtful itineraries, shaped around the way you like to travel. Set your dates, budget and
            interests, and get a day-by-day plan with real places and clear costs.
          </p>
          <div className="lp-actions lp-anim" style={{ "--d": "240ms" }}>
            <a className="lp-btn lp-btn-primary" href="#planner" onClick={start}>
              Start planning <ArrowRight size={17} />
            </a>
            <button type="button" className="lp-btn lp-btn-ghost" onClick={onHowItWorks}>
              How it works
            </button>
          </div>
          <ul className="lp-proof lp-anim" style={{ "--d": "320ms" }}>
            <li><Check size={15} /> Live maps, routes &amp; weather</li>
            <li><Check size={15} /> Budget checked before you go</li>
            <li><Check size={15} /> Adapts when plans change</li>
          </ul>
        </div>

        <div className="lp-hero-visual lp-anim" style={{ "--d": "200ms" }}>
          <div className="lp-hero-photo">
            <img src={udaipurPhoto} alt="City Palace rising above Lake Pichola in Udaipur" fetchPriority="high" />
            <span className="lp-photo-tag"><MapPin size={13} /> Lake Pichola, Udaipur</span>
          </div>

          <div className="lp-float lp-float-budget">
            <span className="lp-float-icon lp-float-icon-green"><ShieldCheck size={17} /></span>
            <div>
              <strong>Fits your budget</strong>
              <span>₹16,682 of ₹22,000</span>
            </div>
          </div>

          <div className="lp-float lp-float-weather">
            <span className="lp-float-icon lp-float-icon-blue"><CloudSun size={17} /></span>
            <div>
              <strong>27°C · Clear</strong>
              <span>Great for the lake walk</span>
            </div>
          </div>

          <div className="lp-float lp-float-day">
            <div className="lp-day-top"><span>Day 1</span><span>Udaipur</span></div>
            <span className="lp-day-time">Morning · 9:00–12:30</span>
            <strong className="lp-day-place">City Palace</strong>
            <div className="lp-day-tags"><span>₹300 entry</span><span className="lp-tag-info">Heritage</span></div>
          </div>
        </div>
      </section>

      {/* ── Destinations ─────────────────────────────────── */}
      <section className="lp-section">
        <div className="lp-section-head reveal">
          <span className="lp-kicker">Where to next</span>
          <h2>Start with a place you love</h2>
          <p>Pick a city, or type any destination in India on the next page.</p>
        </div>
        <div className="lp-dest-grid">
          {DESTINATIONS.map((d, i) => (
            <a
              key={d.name}
              href="#planner"
              onClick={(event) => {
                event.preventDefault();
                onPickDestination(d.formValue);
              }}
              aria-label={`Plan a trip to ${d.name}`}
              className="lp-dest reveal" style={{ "--d": `${i * 90}ms` }}>
              <img src={d.photo} alt={d.alt} loading="lazy" />
              <div className="lp-dest-info">
                <span className="lp-dest-region">{d.region}</span>
                <strong>{d.name}</strong>
                <span className="lp-dest-tag">{d.tag}</span>
                <span className="lp-dest-cta">Plan this trip <ArrowRight size={14} /></span>
              </div>
            </a>
          ))}
        </div>
      </section>

      {/* ── State by state ───────────────────────────────── */}
      <StateExplorer onPickDestination={onPickDestination} onExploreGems={onExploreGems} />

      {/* ── How it comes together ────────────────────────── */}
      <section className="lp-section">
        <div className="lp-section-head reveal">
          <span className="lp-kicker">How your plan comes together</span>
          <h2>Four steps, done for you in seconds</h2>
        </div>
        <ol className="lp-steps">
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="lp-step reveal" style={{ "--d": `${i * 90}ms` }}>
              <span className="lp-step-icon"><Icon size={20} /></span>
              <span className="lp-step-num">0{i + 1}</span>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ── Features ─────────────────────────────────────── */}
      <section className="lp-section lp-features">
        {FEATURES.map(({ icon: Icon, title, text }, i) => (
          <div key={title} className="lp-feature reveal" style={{ "--d": `${i * 90}ms` }}>
            <span className="lp-feature-icon"><Icon size={20} /></span>
            <h3>{title}</h3>
            <p>{text}</p>
          </div>
        ))}
      </section>

      {/* ── Call to action ───────────────────────────────── */}
      <section className="lp-cta reveal">
        <img src={varanasiPhoto} alt="" aria-hidden="true" loading="lazy" />
        <div className="lp-cta-inner">
          <h2>Your next journey starts here.</h2>
          <p>It takes about a minute to set up, and your plan is ready shortly after.</p>
          <a className="lp-btn lp-btn-light" href="#planner" onClick={start}>
            Plan my trip <ArrowRight size={17} />
          </a>
        </div>
      </section>

      <footer className="lp-footer">
        <div className="lp-footer-brand">
          <span className="landing-footer-mark"><Compass size={17} /></span>
          <strong>WanderAgent</strong>
          <span>Travel, thoughtfully planned</span>
        </div>
        <div className="lp-credits">
          Photos from Wikimedia Commons:{" "}
          {PHOTO_CREDITS.map((c, i) => (
            <React.Fragment key={c.place}>
              <a href={c.url} target="_blank" rel="noopener noreferrer">{c.place}</a> by {c.author} ({c.license})
              {i < PHOTO_CREDITS.length - 1 ? " · " : "."}
            </React.Fragment>
          ))}
          <details className="lp-credits-more">
            <summary>Photo credits for the state-by-state places ({STATE_PHOTO_CREDITS.length})</summary>
            <p>
              {STATE_PHOTO_CREDITS.map((c, i) => (
                <React.Fragment key={c.url}>
                  <a href={c.url} target="_blank" rel="noopener noreferrer">{c.place}</a> by {c.author} ({c.license})
                  {i < STATE_PHOTO_CREDITS.length - 1 ? " · " : "."}
                </React.Fragment>
              ))}
            </p>
          </details>
        </div>
      </footer>
    </div>
  );
}
