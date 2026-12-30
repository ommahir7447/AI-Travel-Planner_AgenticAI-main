import React, { useEffect } from "react";
import { ArrowRight, CalendarDays, CircleDollarSign, CloudSun, Compass, X } from "lucide-react";

const steps = [
  {
    icon: CalendarDays,
    title: "Tell us what matters",
    description: "Choose your destination, dates, group size, budget and the experiences you enjoy.",
  },
  {
    icon: Compass,
    title: "Get a practical day plan",
    description: "Choose a guide with tourism and operator links or an extended India itinerary with estimated costs.",
  },
  {
    icon: CloudSun,
    title: "Adjust as you go",
    description: "Save and reschedule listed sights, mark visits and enter quotes. Extended India plans include weather and trip tools.",
  },
];

export default function UniquenessInspector({ isOpen, onClose }) {
  useEffect(() => {
    if (!isOpen) return undefined;
    const closeOnEscape = (event) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="how-it-works-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="how-it-works-modal" role="dialog" aria-modal="true" aria-labelledby="how-it-works-title">
        <button className="how-it-works-close" type="button" onClick={onClose} aria-label="Close how it works">
          <X size={18} />
        </button>
        <span className="how-it-works-kicker">A LITTLE MORE ABOUT WANDERAGENT</span>
        <h2 id="how-it-works-title">A thoughtful plan, from first idea to travel day.</h2>
        <p className="how-it-works-intro">Build a trip around your preferences, keep the details in view, and make room for plans to change.</p>

        <div className="how-it-works-steps">
          {steps.map(({ icon: Icon, title, description }, index) => (
            <article className="how-it-works-step" key={title}>
              <div className="how-it-works-step-top">
                <span className="how-it-works-step-number">0{index + 1}</span>
                <span className="how-it-works-icon"><Icon size={19} /></span>
              </div>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>

        <div className="how-it-works-footer">
          <span><CircleDollarSign size={16} /> Clear cost estimates</span>
          <span><ArrowRight size={16} /> A plan you can adapt</span>
        </div>
      </section>
    </div>
  );
}
