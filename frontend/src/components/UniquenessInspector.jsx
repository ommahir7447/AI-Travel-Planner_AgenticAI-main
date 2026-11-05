import React, { useState, useEffect } from "react";
import {
  Sparkles,
  Bot,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Cpu,
  Layers,
  ArrowRight,
  ShieldAlert,
  Zap,
  BookOpen,
  X,
  Copy,
  Check,
} from "lucide-react";
import { getUniquenessReport } from "../services/api";

export default function UniquenessInspector({ isOpen, onClose }) {
  const [report, setReport] = useState(null);
  const [copiedIdx, setCopiedIdx] = useState(null);
  const [activeTab, setActiveTab] = useState("comparison"); // "comparison" | "viva" | "architecture"

  useEffect(() => {
    if (isOpen && !report) {
      getUniquenessReport()
        .then((data) => setReport(data))
        .catch((err) => console.error("Failed to load uniqueness report:", err));
    }
  }, [isOpen, report]);

  if (!isOpen) return null;

  const handleCopy = (text, idx) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 2000);
  };

  return (
    <div
      style={{
        position: "fixed",
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: "rgba(3, 7, 18, 0.85)",
        backdropFilter: "blur(8px)",
        zIndex: 9999,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "1.5rem",
      }}
    >
      <div
        className="glass-card"
        style={{
          width: "100%",
          maxWidth: "960px",
          maxHeight: "90vh",
          overflowY: "auto",
          background: "linear-gradient(135deg, rgba(15, 23, 42, 0.98) 0%, rgba(30, 27, 75, 0.95) 100%)",
          border: "1px solid rgba(99, 102, 241, 0.4)",
          boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.7), 0 0 30px rgba(99, 102, 241, 0.2)",
          position: "relative",
          padding: "2rem",
        }}
      >
        {/* Close Button */}
        <button
          type="button"
          onClick={onClose}
          style={{
            position: "absolute",
            top: "1.25rem",
            right: "1.25rem",
            background: "rgba(255, 255, 255, 0.1)",
            border: "none",
            borderRadius: "50%",
            width: "36px",
            height: "36px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
            cursor: "pointer",
            transition: "all 0.2s ease",
          }}
        >
          <X size={20} />
        </button>

        {/* Modal Header */}
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", marginBottom: "0.5rem" }}>
          <div
            style={{
              width: "42px",
              height: "42px",
              borderRadius: "var(--radius-sm)",
              background: "var(--primary-gradient)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#fff",
              boxShadow: "var(--shadow-glow)",
            }}
          >
            <Sparkles size={24} />
          </div>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <h2 style={{ fontSize: "1.5rem", fontWeight: 800, margin: 0, color: "#fff" }}>
                WanderAgent AI — Uniqueness & Architecture Inspector
              </h2>
              <span className="brand-badge" style={{ background: "rgba(99, 102, 241, 0.2)" }}>
                Viva & Evaluation Guide
              </span>
            </div>
            <p style={{ fontSize: "0.86rem", color: "var(--text-secondary)", margin: 0 }}>
              Rigorous empirical breakdown proving why this system is genuinely Agentic vs a ChatGPT prompt wrapper.
            </p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div
          style={{
            display: "flex",
            gap: "0.5rem",
            margin: "1.5rem 0 1.25rem 0",
            borderBottom: "1px solid var(--border-subtle)",
            paddingBottom: "0.75rem",
          }}
        >
          <button
            type="button"
            className="pill-btn"
            onClick={() => setActiveTab("comparison")}
            style={{
              background: activeTab === "comparison" ? "var(--primary-gradient)" : "rgba(255, 255, 255, 0.05)",
              color: "#fff",
              borderColor: activeTab === "comparison" ? "transparent" : "var(--border-subtle)",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
            }}
          >
            <Cpu size={16} /> Empirical Matrix (Agentic vs GenAI)
          </button>
          <button
            type="button"
            className="pill-btn"
            onClick={() => setActiveTab("viva")}
            style={{
              background: activeTab === "viva" ? "var(--primary-gradient)" : "rgba(255, 255, 255, 0.05)",
              color: "#fff",
              borderColor: activeTab === "viva" ? "transparent" : "var(--border-subtle)",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
            }}
          >
            <BookOpen size={16} /> Viva / Defense Q&A
          </button>
          <button
            type="button"
            className="pill-btn"
            onClick={() => setActiveTab("architecture")}
            style={{
              background: activeTab === "architecture" ? "var(--primary-gradient)" : "rgba(255, 255, 255, 0.05)",
              color: "#fff",
              borderColor: activeTab === "architecture" ? "transparent" : "var(--border-subtle)",
              display: "flex",
              alignItems: "center",
              gap: "0.4rem",
            }}
          >
            <Layers size={16} /> Agent ReAct Architecture
          </button>
        </div>

        {/* Tab 1: Empirical Matrix */}
        {activeTab === "comparison" && (
          <div>
            <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
              Standard LLMs are probabilistic token predictors that cannot perform verifiable arithmetic or mutate state.
              WanderAgent implements deterministic tool offloading and autonomous reflection.
            </p>

            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {report?.comparisons?.map((item, idx) => (
                <div
                  key={idx}
                  style={{
                    background: "rgba(15, 23, 42, 0.7)",
                    borderRadius: "var(--radius-md)",
                    border: "1px solid var(--border-subtle)",
                    padding: "1.1rem",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      marginBottom: "0.75rem",
                    }}
                  >
                    <strong style={{ fontSize: "1rem", color: "#38bdf8" }}>
                      {idx + 1}. {item.dimension}
                    </strong>
                    <span
                      style={{
                        fontSize: "0.75rem",
                        padding: "0.2rem 0.6rem",
                        borderRadius: "999px",
                        background: "rgba(16, 185, 129, 0.15)",
                        color: "#34d399",
                        border: "1px solid rgba(16, 185, 129, 0.3)",
                        fontWeight: 700,
                      }}
                    >
                      {item.advantage}
                    </span>
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                    {/* Standard LLM Column */}
                    <div
                      style={{
                        background: "rgba(239, 68, 68, 0.08)",
                        border: "1px solid rgba(239, 68, 68, 0.2)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.75rem",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "0.35rem",
                          color: "#f87171",
                          fontWeight: 700,
                          fontSize: "0.8rem",
                          marginBottom: "0.4rem",
                        }}
                      >
                        <XCircle size={15} /> Standard LLM / ChatGPT Wrapper:
                      </div>
                      <div style={{ fontSize: "0.82rem", color: "#fca5a5", lineHeight: 1.5 }}>
                        {item.standard_llm}
                      </div>
                    </div>

                    {/* WanderAgent Agentic Column */}
                    <div
                      style={{
                        background: "rgba(16, 185, 129, 0.08)",
                        border: "1px solid rgba(16, 185, 129, 0.2)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.75rem",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "0.35rem",
                          color: "#34d399",
                          fontWeight: 700,
                          fontSize: "0.8rem",
                          marginBottom: "0.4rem",
                        }}
                      >
                        <CheckCircle2 size={15} /> WanderAgent Agentic AI:
                      </div>
                      <div style={{ fontSize: "0.82rem", color: "#a7f3d0", lineHeight: 1.5 }}>
                        {item.wanderagent_agentic}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 2: Viva Q&A Guide */}
        {activeTab === "viva" && (
          <div>
            <p style={{ fontSize: "0.88rem", color: "var(--text-secondary)", marginBottom: "1.2rem" }}>
              Authoritative, technical responses tailored for academic project examiners and viva evaluators.
            </p>

            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {report?.viva_guide?.map((viva, idx) => (
                <div
                  key={idx}
                  style={{
                    background: "rgba(15, 23, 42, 0.7)",
                    borderRadius: "var(--radius-md)",
                    border: "1px solid var(--border-subtle)",
                    padding: "1.1rem",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      marginBottom: "0.5rem",
                    }}
                  >
                    <div style={{ fontWeight: 700, fontSize: "0.98rem", color: "#fbbf24" }}>
                      Q{idx + 1}: {viva.question}
                    </div>
                    <button
                      type="button"
                      onClick={() => handleCopy(`${viva.question}\n\nAnswer: ${viva.answer}`, idx)}
                      style={{
                        background: "rgba(255, 255, 255, 0.05)",
                        border: "1px solid var(--border-subtle)",
                        color: "var(--text-secondary)",
                        borderRadius: "var(--radius-sm)",
                        padding: "0.3rem 0.6rem",
                        fontSize: "0.75rem",
                        cursor: "pointer",
                        display: "flex",
                        alignItems: "center",
                        gap: "0.3rem",
                      }}
                    >
                      {copiedIdx === idx ? <Check size={14} color="#34d399" /> : <Copy size={14} />}
                      {copiedIdx === idx ? "Copied" : "Copy"}
                    </button>
                  </div>
                  <div style={{ fontSize: "0.86rem", color: "#cbd5e1", lineHeight: 1.6 }}>
                    <strong>Answer:</strong> {viva.answer}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Architecture Diagram */}
        {activeTab === "architecture" && (
          <div>
            <div
              style={{
                background: "rgba(0, 0, 0, 0.4)",
                padding: "1.25rem",
                borderRadius: "var(--radius-md)",
                border: "1px solid var(--border-subtle)",
                marginBottom: "1.25rem",
              }}
            >
              <h4 style={{ color: "#fff", marginBottom: "0.75rem" }}>
                The 8-Step Autonomous ReAct Loop in WanderAgent:
              </h4>
              <ol style={{ paddingLeft: "1.25rem", fontSize: "0.85rem", color: "#cbd5e1", lineHeight: 1.8 }}>
                <li>
                  <strong style={{ color: "#38bdf8" }}>Perception & Geocoding:</strong> OpenStreetMap Nominatim resolves coordinates, city bounds, and state jurisdiction.
                </li>
                <li>
                  <strong style={{ color: "#38bdf8" }}>Routing & Road Hours:</strong> OSRM road distance engine computes exact intercity distance and driving hours.
                </li>
                <li>
                  <strong style={{ color: "#38bdf8" }}>Live Sensing:</strong> Open-Meteo fetches destination climate alerts, and Wikipedia REST fetches verified monuments.
                </li>
                <li>
                  <strong style={{ color: "#38bdf8" }}>Deterministic Cost Engine:</strong> Python mathematical tools compute accommodation benchmarks, IRCTC rail fare structures, and food splits.
                </li>
                <li>
                  <strong style={{ color: "#38bdf8" }}>Constraint Validation Tool:</strong> Checks computed trip total against user-defined budget ceiling.
                </li>
                <li>
                  <strong style={{ color: "#f87171" }}>Autonomous Reflection (Self-Correction):</strong> If over budget, the agent self-reflects, downgrades accommodation tiers, swaps expensive tours for free public landmarks, and re-validates.
                </li>
                <li>
                  <strong style={{ color: "#34d399" }}>On-Trip Live Co-Pilot:</strong> Senses real-time disruptions (rain, train delays, medical illness), invokes backup tools, and mutates the active itinerary in real-time.
                </li>
                <li>
                  <strong style={{ color: "#a5b4fc" }}>Safety & Eco Audit:</strong> Attaches 24x7 Indian hospital network, tourist police helpline, and CO2 footprint calculation with tree offset requirements.
                </li>
              </ol>
            </div>
          </div>
        )}

        <div style={{ marginTop: "1.5rem", textAlign: "right" }}>
          <button
            type="button"
            className="pill-btn"
            onClick={onClose}
            style={{ padding: "0.5rem 1.5rem", background: "var(--primary-gradient)", color: "#fff" }}
          >
            Close Inspector
          </button>
        </div>
      </div>
    </div>
  );
}

