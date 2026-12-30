const dayMs = 86400000;

export function todayInIndia(now = Date.now()) {
  return new Date(now + 330 * 60000).toISOString().slice(0, 10);
}

export function shiftDate(date, delta) {
  const time = Date.parse(date) + delta * dayMs;
  return Number.isFinite(time) ? new Date(time).toISOString().slice(0, 10) : "";
}

export function tripDays(start, end) {
  return 1 + (Date.parse(end) - Date.parse(start)) / dayMs;
}

export function matchingGuide(guides, text) {
  const normalize = s => s.toLowerCase().split(",").map(p => p.trim().replace(/\s+/g, " ")).filter(Boolean).join(",");
  const key = normalize(text);
  return guides.find(g => [g.city, ...g.aliases].some(city =>
    ["", g.state, g.country, [g.state, g.country].join(",")].some(s => normalize(city + "," + s) === key)));
}

export function placeKey(guide, place) {
  return [guide.country, guide.city, place.kind, place.name].join("|");
}

export function readRecord(store, key) {
  try {
    const value = JSON.parse(window[store].getItem(key));
    if (value && typeof value === "object" && !Array.isArray(value)) return value;
  } catch {
    // Storage can be unavailable in private browsing.
  }
  return {};
}

export function writeRecord(store, key, value) {
  try {
    window[store].setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}

export function quoteSummary(categories, entries, ceiling) {
  let cents = 0, missing = 0;
  for (const [key] of categories) {
    const raw = entries[key];
    if (!/^\d{1,10}(\.\d{1,2})?$/.test(raw ?? "")) missing++;
    else cents += Math.round(Number(raw) * 100);
  }
  return { total: cents / 100, remaining: (Math.round(ceiling * 100) - cents) / 100, missing };
}

// Approximate distance to the destination centre. Never use it as a road distance.
export function distanceKm(from, to) {
  const radians = deg => deg * Math.PI / 180;
  const a = Math.sin(radians(to.lat - from.lat) / 2) ** 2
    + Math.cos(radians(from.lat)) * Math.cos(radians(to.lat))
    * Math.sin(radians(to.lon - from.lon) / 2) ** 2;
  return 12742 * Math.asin(Math.min(1, Math.sqrt(a)));
}

export function quantity(count, unit) {
  return count + " " + unit + (count === 1 ? "" : "s");
}
