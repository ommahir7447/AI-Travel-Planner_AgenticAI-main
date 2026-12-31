import { conditionsFor, checks, bookingSearches } from "./trekChecks.js";
import { treks, normalize, names } from "../data/treks.js";
import { shiftDate } from "./trips.js";

// The same campsite can appear on the way up and again on the way down.
export const stageKey = (trek, i) => ["trek", trek.slug, i, trek.stages[i][0]].join("|");

export function findTreks({ query = "", country, collection, level, maxDays }) {
  const words = normalize(query).split(" ");
  return treks.filter(t => {
    if ((country && t.country !== country) || (collection && t.collection !== collection)
        || (level && t.level !== level) || (maxDays && t.stages.length > Number(maxDays))) return false;
    const index = normalize([...names(t), t.region, t.country, t.gateway, ...t.stages.map(([name]) => name)].join(" "));
    return words.every(word => word === "trek" || word === "trekking" || index.includes(word));
  });
}

export const guidance = {
  India: {
    advice: "Confirm local registration, forest permissions, approved camps and any district access restrictions with your operator.",
    links: [["IMD district warnings", "https://mausam.imd.gov.in/responsive/districtWiseWarningGIS.php"]],
  },
  Nepal: {
    advice: "Indian citizens travel visa-free. Confirm ID requirements with immigration and your carrier. On listed routes, Nepal Tourism Board requires a licensed guide and an agency-issued TIMS card. Check park fees separately.",
    links: [
      ["Indian visitor ID", "https://trade.ntb.gov.np/travel-essentials/visa-information/"],
      ["Guide & TIMS rules", "https://ntb.gov.np/plan-your-trip/before-you-come/tims-card"],
      ["Conservation permits", "https://epermit.ntnc.org.np/"],
      ["Road entry points", "https://trade.ntb.gov.np/travel-essentials/traveling-by-roadentry-points/"],
      ["Delhi flights", "https://www.airindia.com/en-in/delhi-to-kathmandu-flight-schedule"],
      ["DHM weather", "https://dhm.gov.np/"],
    ],
  },
  Bhutan: {
    advice: "Arrange an Indian visitor permit, check the Sustainable Development Fee and confirm ID for each traveller. Bhutan requires an accredited operator or guide for all treks.",
    links: [
      ["Permits, fees & guides", "https://bhutan.travel/faqs"],
      ["Flights & entry points", "https://bhutan.travel/visit"],
      ["NCHM outlook", "https://www.nchm.gov.bt/home/pageMenu/775"],
    ],
  },
};

export const altitude = "Sample route only. Some climbs may be too fast for you. Review sleeping elevations with a qualified guide and travel clinician. Above 3,000 m, limit sleeping altitude gain to 500 m per day and add an acclimatisation day per 1,000 m gained. Never sleep higher with altitude symptoms. Descend if symptoms worsen and seek medical help.";
export const healthLink = ["CDC altitude guidance", "https://www.cdc.gov/yellow-book/hcp/environmental-hazards-risks/high-altitude-travel-and-altitude-illness.html"];

export function connections(trek) {
  if (trek.country === "Nepal") return [
    ["Delhi airport", "Fly to Kathmandu"],
    ["Gorakhpur", "Continue by road via Sunauli and Bhairahawa to Kathmandu"],
  ];
  if (trek.country === "Bhutan") return [
    ["Kolkata airport", "Fly to Paro"],
    ["Delhi airport", "Fly to Paro"],
    ["Jaigaon, West Bengal", "Cross at Phuentsholing and arrange a road transfer to Paro"],
  ];
  return [[trek.gateway, "Arrange the final transfer to your meeting point in " + trek.gateway]];
}

// Compare calendar months only. Do not infer trail opening dates within a month.
export function seasonNote(season, dates) {
  const months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  const ranges = [...season.matchAll(/([A-Z][a-z]{2})–(?:[a-z]+ )?([A-Z][a-z]{2})/g)]
    .map(([, a, b]) => [months.indexOf(a) + 1, months.indexOf(b) + 1]);
  const outside = dates.some(date => {
    const m = Number(date.slice(5, 7));
    return !ranges.some(([a,b]) => a <= b ? m >= a && m <= b : m >= a || m <= b);
  });
  return outside ? "Some route days fall outside the typical months. Check conditions with your guide before booking." : "";
}

export function itinerary(trek, fields) {
  const { date, via, out, back, reserve } = fields;
  const origin = fields.origin.trim().replace(/,?\s+india$/i, "").trim();
  if (origin.length > 120 || !/\p{L}/u.test(origin) || /^india$/i.test(origin) ||
    !/^[\p{L}\p{M}\p{N} .,'’()&/\p{Join_Control}-]+$/u.test(origin)) {
    return { error: "Enter your Indian village, town or city. Include the state for similar place names." };
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || shiftDate(date, 0) !== date || date > "9999-09-01") {
    return { error: "Choose a valid departure date to see the calendar." };
  }
  if (![out, back, reserve].every(d => Number.isInteger(d) && d >= 0 && d <= 14) ||
      !out || !back || !Number.isInteger(via) || !connections(trek)[via]) {
    return { error: "Check the connection and travel days." };
  }
  const [hub, transfer] = connections(trek)[via];
  const start = shiftDate(date, out);
  const dates = trek.stages.map((_, i) => shiftDate(start, i));
  const last = dates.at(-1);
  const total = out + dates.length + reserve + back;
  const destination = { Srinagar: "Srinagar, Jammu and Kashmir", Manali: "Manali, Himachal Pradesh",
    Gorakhpur: "Gorakhpur, Uttar Pradesh" }[hub] || hub;
  const params = new URLSearchParams({ api: "1", origin: origin + ", India", destination: destination + ", India" });
  const route = [origin, hub, ...(hub === trek.gateway ? [] : [trek.gateway])]
    .filter((s, i, a) => !i || s.toLowerCase() !== a[i-1].toLowerCase());
  return {
    dates, total, start, last, date, origin, transfer, hub, seasonNote: seasonNote(trek.season, dates),
    arrival: shiftDate(start, -1), returnStart: shiftDate(last, reserve + 1), end: shiftDate(date, total - 1),
    outbound: route.join(" → "), inbound: [...route].reverse().join(" → "),
    map: "https://www.google.com/maps/dir/?" + params,
  };
}

export function trekLinks(trek) {
  return [
    [trek.source, trek.url],
    ...guidance[trek.country].links,
    ["IRCTC trains", "https://www.irctc.co.in/nget/train-search"],
    healthLink,
  ];
}

export function offlinePlan(trek, plan, reserve, records = {}, adults = 1) {
  return [
    trek.name + " · " + trek.country + " · " + plan.total + " days",
    "Suggested itinerary only. Confirm transfers, sleeping elevations and local access. No bookings or live trail status.",
    trek.brief, "Typical season: " + trek.season, plan.seasonNote,
    plan.date + " to " + plan.arrival + " · " + plan.outbound, plan.transfer,
    ...trek.stages.map(([name, note], i) => plan.dates[i] + " · " + name + " — " + note),
    "Extra reserve days: " + reserve,
    plan.returnStart + " to " + plan.end + " · " + plan.inbound, "",
    trek.stay, trek.check, guidance[trek.country].advice, altitude, "",
    "My confirmations · self-reported · recheck before departure",
    ...checks.map(label => label + " · " + (records[label] || "Unconfirmed")),
    "", "Check regional notices · " + conditionsFor(trek).source[1],
    "Searches for this plan · gateway room for " + adults + " adult(s)",
    ...bookingSearches(trek, plan, adults).map(([label, date, url]) => label + " · " + date + " · " + url),
    ...trekLinks(trek).map(([name, url]) => name + " · " + url),
  ].join("\n");
}
