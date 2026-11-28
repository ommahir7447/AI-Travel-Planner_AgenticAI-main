const configuredApiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
let activeApiBase = configuredApiBase || "/api";

export async function checkBackendHealth() {
  const candidateHosts = configuredApiBase
    ? [configuredApiBase]
    : ["/api", "http://127.0.0.1:5000/api", "http://localhost:5000/api"];

  for (const host of candidateHosts) {
    try {
      const res = await fetch(`${host}/health`);
      if (res.ok) {
        activeApiBase = host;
        return await res.json();
      }
    } catch {
      // try next candidate
    }
  }

  return { status: "offline", error: "Backend server not responding on port 5000" };
}

export async function getPopularDestinations() {
  try {
    const res = await fetch(`${activeApiBase}/destinations`);
    if (!res.ok) throw new Error("Failed to load destinations");
    return await res.json();
  } catch (err) {
    return { popular: [] };
  }
}

export async function searchDestinations(query) {
  try {
    const res = await fetch(`${activeApiBase}/destinations/search?q=${encodeURIComponent(query)}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  } catch (err) {
    return [];
  }
}

export async function getTransitOptions(origin, destination, travelers = 2) {
  try {
    const res = await fetch(`${activeApiBase}/transit-options`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ origin, destination, travelers }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.transit || null;
  } catch (err) {
    return null;
  }
}

function handleApiError(err, fallbackMessage) {
  if (err.name === "TypeError" || (err.message && err.message.includes("fetch"))) {
    const message = import.meta.env.DEV
      ? "Backend server is offline on port 5000. Please start the Flask backend using 'python backend/app.py' or 'start.bat'."
      : "The travel planning service is temporarily unavailable. Please try again shortly.";
    return new Error(message);
  }
  return err instanceof Error ? err : new Error(fallbackMessage);
}

export async function planTripWithAgent(tripData) {
  try {
    const res = await fetch(`${activeApiBase}/plan-trip`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(tripData),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.message || "Failed to generate plan");
    }
    return data;
  } catch (err) {
    throw handleApiError(err, "Failed to generate travel plan");
  }
}

export async function askAssistant(currentPlan, message) {
  try {
    const res = await fetch(`${activeApiBase}/chat-assistant`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ current_plan: currentPlan, message }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.message || "Failed to process chat message");
    }
    return data;
  } catch (err) {
    throw handleApiError(err, "Failed to process chat message");
  }
}

export async function solveRealtimeProblem(currentPlan, disruptionData) {
  try {
    const res = await fetch(`${activeApiBase}/solve-problem`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        current_plan: currentPlan,
        ...disruptionData,
      }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.message || "Failed to resolve real-time disruption");
    }
    return data;
  } catch (err) {
    throw handleApiError(err, "Failed to resolve real-time disruption");
  }
}

export async function getLiveWeather(destination) {
  try {
    const res = await fetch(`${activeApiBase}/live-weather?destination=${encodeURIComponent(destination)}`);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.message || "Failed to check live weather");
    }
    return data.weather;
  } catch (err) {
    throw handleApiError(err, "Failed to check live weather");
  }
}

export async function getUniquenessReport() {
  try {
    const res = await fetch(`${activeApiBase}/uniqueness-report`);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.message || "Failed to fetch uniqueness report");
    }
    return data.report;
  } catch (err) {
    throw handleApiError(err, "Failed to fetch uniqueness report");
  }
}

export async function scanTripMode(currentPlan, simulate = null) {
  try {
    const res = await fetch(`${activeApiBase}/trip-mode/scan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ current_plan: currentPlan, ...(simulate ? { simulate } : {}) }),
    });
    const data = await res.json();
    if (!res.ok || data.status !== "success") throw new Error(data.message || "Trip Mode scan failed");
    return data;
  } catch (err) {
    throw handleApiError(err, "Trip Mode scan failed");
  }
}

export async function getNearbyEssentials({ lat, lon, destination }) {
  const params = new URLSearchParams();
  if (lat != null && lon != null) {
    params.set("lat", lat);
    params.set("lon", lon);
  } else if (destination) {
    params.set("destination", destination);
  }
  try {
    const res = await fetch(`${activeApiBase}/nearby-essentials?${params}`);
    const data = await res.json();
    if (!res.ok || data.status !== "success") throw new Error(data.message || "Could not find nearby essentials");
    return data;
  } catch (err) {
    throw handleApiError(err, "Could not find nearby essentials");
  }
}

export async function getHiddenGems() {
  try {
    const res = await fetch(`${activeApiBase}/hidden-gems`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.message || "Could not load hidden gems");
    return data;
  } catch (err) {
    throw handleApiError(err, "Could not load hidden gems");
  }
}
