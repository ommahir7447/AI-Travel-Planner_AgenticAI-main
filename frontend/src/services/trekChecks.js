import { shiftDate } from "./trips.js";

// Approximate reference points from GeoNames via the Open-Meteo geocoder.
// These are for road destinations and area forecasts only.
const hubs = {
  Dehradun: [30.32443, 78.03392], Manali: [32.2574, 77.17481], Srinagar: [34.08565, 74.80555],
  Gorakhpur: [26.76628, 83.36889], "Jaigaon, West Bengal": [26.84766, 89.37558],
  "Delhi airport": [28.5665, 77.10309], "Kolkata airport": [22.65474, 88.44672],
};
const references = {
  "annapurna-base-camp": ["Annapurna Base Camp", 28.53082, 83.88072],
  "annapurna-circuit": ["Manang", 28.66418, 84.02214],
  "mardi-himal": ["Mardi Himal", 28.47518, 83.92799],
  "everest-base-camp": ["Lukla", 27.68664, 86.7314],
  "langtang-valley": ["Langtang", 28.21717, 85.52262],
  "valley-of-flowers": ["Joshimath", 30.55543, 79.56436],
  "hampta-pass": ["Manali", ...hubs.Manali],
  "kashmir-great-lakes": ["Sonamarg", 34.3037, 75.29816],
  "bumthang-cultural-trek": ["Jakar", 27.54918, 90.7525],
  "snowman-trek": ["Laya", 28.0613, 89.6826],
  "dagala-thousand-lakes": ["Thimphu", 27.46609, 89.64191],
};
const india = "https://sachet.ndma.gov.in/cap_public_website/rss/rss_";
const sources = {
  nepal: ["Nepal Tourism Board", "https://ntb.gov.np/en/latest-travel-updates"],
  bhutan: ["Bhutan Tourism", "https://bhutan.travel/announcements"],
  uttarakhand: ["NDMA · Uttarakhand", india + "uttarakhand.xml"],
  himachal: ["NDMA · national feed", india + "india.xml"],
  kashmir: ["NDMA · national feed", india + "india.xml"],
};

export function conditionsFor(trek) {
  const region = trek.country !== "India" ? trek.country.toLowerCase() :
    trek.region === "Himachal Pradesh" ? "himachal" :
    trek.region === "Jammu and Kashmir" ? "kashmir" : "uttarakhand";
  const [place, latitude, longitude] = references[trek.slug] ||
    (region === "bhutan" ? ["Paro", 27.4305, 89.41334] : ["Uttarkashi", 30.72986, 78.44342]);
  const params = new URLSearchParams({ latitude, longitude, timezone: "auto", forecast_days: 7,
    daily: "temperature_2m_min,temperature_2m_max,precipitation_sum,wind_gusts_10m_max" });
  return { place, region, source: sources[region], forecast: "https://api.open-meteo.com/v1/forecast?" + params };
}

export function parseForecast({ daily, daily_units: units, timezone }, now = Date.now()) {
  if (units?.temperature_2m_min !== "°C" || units.temperature_2m_max !== "°C" ||
      units.precipitation_sum !== "mm" || units.wind_gusts_10m_max !== "km/h" ||
      !Array.isArray(daily?.time) || !timezone) throw new Error("Missing weather units");
  const today = new Intl.DateTimeFormat("sv-SE", { timeZone: timezone }).format(now);
  const days = daily.time.slice(0, 7).flatMap((date, i) => {
    const values = [daily.temperature_2m_min?.[i], daily.temperature_2m_max?.[i],
      daily.precipitation_sum?.[i], daily.wind_gusts_10m_max?.[i]];
    if (shiftDate(today, i) !== date || !values.every(Number.isFinite)) return [];
    const [min, max, mm, gust] = values;
    return min <= max && mm >= 0 && gust >= 0 ? [{ date, min, max, mm, gust }] : [];
  });
  if (!days.length) throw new Error("Forecast unavailable");
  return days;
}

export function originSearch(origin) {
  const name = origin.split(",")[0].trim();
  if (name.length < 2) throw new Error("Enter the town before the state.");
  return "https://geocoding-api.open-meteo.com/v1/search?" +
    new URLSearchParams({ name, countryCode: "IN", count: 15, language: "en" });
}

export function choices(data) {
  const places = data?.results || [];
  return places.filter(p => p.country_code === "IN" && p.feature_code?.startsWith("PPL") &&
    Number.isFinite(p.latitude) && Number.isFinite(p.longitude) && p.name)
    .map(p => ({ label: [p.name, p.admin2, p.admin1].filter(Boolean).join(", "),
      lat: p.latitude, lon: p.longitude }));
}

export function roadURL(place, hub) {
  const [lat, lon] = hubs[hub];
  return "https://router.project-osrm.org/route/v1/driving/" +
    [place.lon, place.lat].join(",") + ";" + [lon, lat].join(",") + "?overview=false";
}

export function roadEstimate(data, country) {
  const route = data?.routes?.[0];
  if (data?.code !== "Ok" || !Number.isFinite(route?.duration) || route.duration < 0 ||
      !Number.isFinite(route.distance) || route.distance < 0 || data.waypoints?.length !== 2 ||
      data.waypoints.some(p => !Number.isFinite(p.distance) || p.distance > 3000)) {
    throw new Error("No reliable road match. Check your origin and map.");
  }
  const roadDays = Math.max(1, Math.ceil(route.duration / (8 * 3600)));
  return { km: Math.round(route.distance / 1000), minutes: Math.ceil(route.duration / 60),
    days: roadDays + (country === "India" ? 0 : 1) };
}

export function bookingSearches(trek, plan, adults) {
  const rooms = (city, start, checkout) => "https://www.booking.com/searchresults.html?" +
    new URLSearchParams({ ss: city + ", " + trek.country, checkin: start,
      checkout, group_adults: adults, no_rooms: 1, group_children: 0 });
  const flight = (from, to, date) => "https://www.google.com/travel/flights?" +
    new URLSearchParams({ q: "One way flights from " + from + " to " + to + " on " + date, curr: "INR" });
  const links = [
    ["Arrival night · " + trek.gateway, plan.arrival, rooms(trek.gateway, plan.arrival, plan.start)],
    ["Return stay · " + trek.gateway, plan.last, rooms(trek.gateway, plan.last, plan.returnStart)],
  ];
  if (plan.hub.endsWith(" airport")) {
    const from = plan.hub.startsWith("Delhi") ? "DEL" : "CCU";
    const to = trek.country === "Nepal" ? "KTM" : "PBH";
    links.unshift([from + " → " + to, plan.arrival, flight(from, to, plan.arrival)],
      [to + " → " + from, plan.returnStart, flight(to, from, plan.returnStart)]);
  }
  const airport = { Dehradun: "DED", Srinagar: "SXR", Manali: "KUU", Gorakhpur: "GOP",
    "Jaigaon, West Bengal": "IXB", "Delhi airport": "DEL", "Kolkata airport": "CCU" }[plan.hub];
  if (plan.origin.toLowerCase() !== plan.hub.toLowerCase().replace(" airport", "")) {
    links.unshift(["India flight to " + airport, plan.date, flight(plan.origin, airport, plan.date)],
      ["India flight from " + airport, plan.end, flight(airport, plan.origin, plan.end)]);
  }
  return links;
}

export const checks = ["Outward transport", "Return transport", "Gateway rooms", "Trail stays & meals", "Permits & guide", "Trail access"];
export function checkKey(trek, plan, adults) {
  return JSON.stringify([trek.slug, plan.outbound, plan.date, plan.start, plan.last, plan.returnStart, plan.end, adults]);
}
