function fetchApi(url, options = {}) {
  return fetch(url, { signal: AbortSignal.timeout(45000), ...options });
}

const configuredApiBase = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");
const activeApiBase = configuredApiBase || "/api";

export async function checkBackendHealth() {
  try {
    const res = await fetchApi(`${activeApiBase}/health`, { signal: AbortSignal.timeout(10000) });
    if (res.ok) return await res.json();
  } catch {
    // Cold starts are retried by the application.
  }
  return { status: "offline" };
}

export async function getTrekNotices(region, signal) {
  const res = await fetchApi(activeApiBase + "/treks/notices/" + region, { signal });
  if (!res.ok) throw new Error("Source unavailable");
  const data = await res.json();
  if (!Array.isArray(data?.items) || data.region !== region || !Number.isFinite(Date.parse(data.checked))
      || data.items.some(item => typeof item?.title !== "string" || typeof item.published !== "string")) {
    throw new Error("Incomplete bulletin");
  }
  return data;
}

export async function getGuides(signal) {
  const res = await fetchApi(`${activeApiBase}/guides`, { signal });
  if (!res.ok) throw new Error("Directory unavailable");
  const data = await res.json();
  if (!Array.isArray(data.guides) || !data.guides.length) throw new Error("Incomplete directory");
  return data;
}

export async function getPopularDestinations() {
  try {
    const res = await fetchApi(`${activeApiBase}/destinations`);
    if (!res.ok) throw new Error("Failed to load destinations");
    return await res.json();
  } catch {
    return { popular: [] };
  }
}

export async function searchDestinations(query) {
  try {
    const res = await fetchApi(`${activeApiBase}/destinations/search?q=${encodeURIComponent(query)}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  } catch {
    return [];
  }
}

export async function getTransitOptions(origin, destination, travelers = 2) {
  try {
    const res = await fetchApi(`${activeApiBase}/transit-options`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ origin, destination, travelers }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.transit || null;
  } catch {
    return null;
  }
}

function handleApiError(err, fallbackMessage) {
  if (err.name === "TimeoutError") return new Error("Request timed out. Please try again.");
  if (err.name === "SyntaxError") return new Error("The planner returned an incomplete response. Please retry.");
  if (err.name === "TypeError" || (err.message && err.message.includes("fetch"))) {
    const message = import.meta.env.DEV
      ? "Backend server is offline on port 5000. Please start the Flask backend using 'python backend/app.py' or 'start.bat'."
      : "The travel planning service is temporarily unavailable. Please try again shortly.";
    return new Error(message);
  }
  return err instanceof Error ? err : new Error(fallbackMessage);
}

export async function planTripWithAgent(tripData, signal) {
  try {
    const res = await fetchApi(`${activeApiBase}/plan-trip`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(tripData), signal,
    });

    const data = await res.json().catch(() => null);
    if (!res.ok || data?.status !== "success" || !Array.isArray(data.itinerary) || !data.itinerary.length) {
      throw new Error(data?.message || "The planner could not return a complete trip. Please retry.");
    }
    return data;
  } catch (err) {
    throw handleApiError(err, "Failed to generate travel plan");
  }
}

export async function askAssistant(currentPlan, message) {
  try {
    const res = await fetchApi(`${activeApiBase}/chat-assistant`, {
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
    const res = await fetchApi(`${activeApiBase}/solve-problem`, {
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
    const res = await fetchApi(`${activeApiBase}/live-weather?destination=${encodeURIComponent(destination)}`);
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
    const res = await fetchApi(`${activeApiBase}/uniqueness-report`);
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
    const res = await fetchApi(`${activeApiBase}/trip-mode/scan`, {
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
    const res = await fetchApi(`${activeApiBase}/nearby-essentials?${params}`);
    const data = await res.json();
    if (!res.ok || data.status !== "success") throw new Error(data.message || "Could not find nearby essentials");
    return data;
  } catch (err) {
    throw handleApiError(err, "Could not find nearby essentials");
  }
}

export async function getHiddenGems() {
  try {
    const res = await fetchApi(`${activeApiBase}/hidden-gems`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.message || "Could not load hidden gems");
    return data;
  } catch (err) {
    throw handleApiError(err, "Could not load hidden gems");
  }
}
