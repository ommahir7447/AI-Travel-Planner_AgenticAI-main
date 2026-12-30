import test from "node:test";
import assert from "node:assert/strict";
import { matchTrek, treks } from "../src/data/treks.js";
import { seasonNote, stageKey, connections, findTreks, itinerary, offlinePlan, trekLinks } from "../src/services/treks.js";
import { shiftDate, tripDays } from "../src/services/trips.js";

const abc = matchTrek("ABC");
const example = { date: "2028-02-27", origin: "Bhuj, Gujarat", via: 0, out: 2, back: 2, reserve: 1 };

test("16 unique, sourced gateway itineraries with stable stage keys", () => {
  assert.equal(new Set(treks.map(t => t.slug)).size, 16);
  for (const t of treks) {
    assert.match(t.slug, /^[a-z-]+$/);
    assert.ok(t.stages.length >= 5);
    assert.equal(new Set(t.stages.map((_, i) => stageKey(t, i))).size, t.stages.length);
    for (const [title, note] of t.stages) assert.ok(title && note.length >= 15);
    for (const [label, url] of trekLinks(t)) {
      assert.ok(label);
      assert.equal(new URL(url).protocol, "https:");
    }
    for (const name of [t.name, ...t.aliases]) assert.equal(matchTrek(name + ", " + t.country), t, name);
  }
});

test("city form handles common names without intercepting city trips", () => {
  for (const term of ["abc trek, nepal", "Annapurna Base Camp (ABC)", "Annapurna Basecamp", "  ABC   "]) {
    assert.equal(matchTrek(term)?.slug, "annapurna-base-camp");
  }
  assert.equal(matchTrek("Hampta Pass Trek, Himachal Pradesh, India").gateway, "Manali");
  for (const term of ["Manali", "Nepal", "Paro", "ABC city", "Kedarnath", "ABC, India", "Delhi", ""]) {
    assert.equal(matchTrek(term), undefined);
  }
});

test("country, stage, region, duration, effort and collection filters combine", () => {
  assert.deepEqual(["India", "Nepal", "Bhutan"].map(country => findTreks({ country }).length), [6,5,5]);
  assert.deepEqual(findTreks({ query: "Lukla" }), [matchTrek("ebc")]);
  assert.deepEqual(findTreks({ query: "Uttarakhand", maxDays: "6", collection: "Lesser-known",
    level: "Moderate" }), [matchTrek("dayara")]);
  assert.deepEqual(findTreks({ query: "ABC", country: "India" }), []);
  assert.deepEqual(findTreks({ query: "不存在" }), []);
});

test("month advisories handle winter, partial months and separate seasons", () => {
  assert.equal(seasonNote(matchTrek("Kedarkantha").season, ["2027-12-30","2028-01-01"]), "");
  assert.equal(seasonNote(matchTrek("Hampta").season, ["2027-08-15"]), "");
  assert.equal(seasonNote(abc.season, ["2027-04-15","2027-11-01"]), "");
  assert.ok(seasonNote(abc.season, ["2027-05-31","2027-06-01"]));
});

test("outward, route, reserve and return occupy separate calendar days", () => {
  const p = itinerary(abc, example);
  assert.equal(p.start, "2028-02-29");
  assert.equal(p.end, "2028-03-14");
  assert.equal(p.total, 17);
  for (const t of treks) {
    for (const reserve of [0, 1, 14]) {
      const result = itinerary(t, { ...example, reserve, date: "2027-12-30" });
      assert.equal(tripDays(result.date, result.end), result.total);
      assert.equal(result.total, t.stages.length + 4 + reserve);
      assert.equal(result.start, shiftDate(result.arrival, 1));
      assert.equal(result.returnStart, shiftDate(result.last, reserve + 1));
      assert.equal(result.dates.length, t.stages.length);
    }
  }
  assert.ok(itinerary(matchTrek("Snowman"), example).total > 30);
});

test("Indian legs preserve free-text origins and never route to foreign trailheads", () => {
  for (const t of treks) {
    for (const [via, [hub]] of connections(t).entries()) {
      for (const origin of ["म्हापसा", "અમદાવાદ", "കോഴിക്കോട്", "Leh", "Port Blair, Andaman & Nicobar"]) {
        const p = itinerary(t, { ...example, via, origin: origin + ", India" });
        const url = new URL(p.map);
        assert.equal(url.searchParams.get("origin"), origin + ", India");
        assert.ok(url.searchParams.get("destination").startsWith(hub + ","));
        assert.ok(url.searchParams.get("destination").endsWith(", India"));
        assert.ok(p.outbound.endsWith(t.gateway));
        assert.ok(p.inbound.endsWith(origin));
      }
    }
  }
});

test("invalid inputs leave the route readable without generating broken plans", () => {
  for (const patch of [{ origin: "  " }, { origin: "!" }, { origin: "India" }, { origin: "345" },
    { origin: "a".repeat(121) }, { date: "2027-02-29" }, { date: "" }, { date: "9999-12-31" },
    { via: 4 }, { back: 0 }, { out: 15 }, { reserve: -1 }, { out: 1.5 }]) {
    assert.ok(itinerary(abc, { ...example, ...patch }).error, JSON.stringify(patch));
  }
});

test("offline itinerary retains every stop, sources and safety checks", () => {
  for (const t of treks) {
    const plan = itinerary(t, example);
    const file = offlinePlan(t, plan, example.reserve);
    for (const word of [t.url, t.check, t.stay, "altitude", plan.end, ...plan.dates, ...t.stages.map(s => s[0])]) {
      assert.ok(file.includes(word), word);
    }
  }
});
