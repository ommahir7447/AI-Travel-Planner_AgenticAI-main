import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { quantity, todayInIndia, shiftDate, tripDays, matchingGuide, placeKey, distanceKm,
  quoteSummary, readRecord, writeRecord } from "../src/services/trips.js";

const { guides } = JSON.parse(readFileSync(new URL("../../backend/data/listings.json", import.meta.url)));
const categories = [["stay"], ["food"]];

test("Indian midnight can fall on the prior UTC day", () => {
  assert.equal(todayInIndia(Date.parse("2026-12-31T18:29Z")), "2026-12-31");
  assert.equal(todayInIndia(Date.parse("2026-12-31T18:30Z")), "2027-01-01");
});
test("calendar includes departure and return, even across leap day", () => {
  assert.equal(tripDays("2028-02-28", "2028-02-28"), 1);
  assert.equal(tripDays("2028-02-28", "2028-03-01"), 3);
  assert.equal(shiftDate("2028-02-28", 1), "2028-02-29");
  assert.equal(shiftDate("", 2), "");
});
test("every guide matches with qualifiers and aliases", () => {
  for (const g of guides) {
    for (const city of [g.city, ...g.aliases]) {
      assert.equal(matchingGuide(guides, city.toUpperCase()), g);
      assert.equal(matchingGuide(guides, city + " , " + g.country), g);
      assert.equal(matchingGuide(guides, city + ", " + g.state), g);
    }
  }
  assert.equal(matchingGuide(guides, "Paro, India"), undefined);
  assert.equal(matchingGuide(guides, "Kath"), undefined);
});
test("tracking keys distinguish same-name venues", () => {
  const keys = guides.flatMap(g => g.places.map(p => placeKey(g, p)));
  assert.equal(keys.length, new Set(keys).size);
});
test("unknown amounts never masquerade as free quotes", () => {
  for (const food of ["", "-1", "NaN", "1e3", "1.234", undefined]) {
    assert.deepEqual(quoteSummary(categories, { stay: "100", food }, 90), { total: 100, remaining: -10, missing: 1 });
  }
  assert.equal(quoteSummary(categories, { stay: "100", food: "0" }, 100).missing, 0);
});
test("quote sums use cents and respect exclusions", () => {
  assert.deepEqual(quoteSummary(categories, { stay: "0.1", food: "0.20", travel: "100" }, 0.30),
    { total: 0.30, remaining: 0, missing: 0 });
});
test("blocked or corrupt storage cannot crash the trip", () => {
  assert.deepEqual(readRecord("localStorage", "key"), {});
  assert.equal(writeRecord("sessionStorage", "key", {}), false);
  globalThis.window = { sessionStorage: { getItem: () => "{bad" } };
  try { assert.deepEqual(readRecord("sessionStorage", "key"), {}); }
  finally { delete globalThis.window; }
});
test("distances are symmetric and stable at the poles and antipodes", () => {
  const a = { lat: 0, lon: 0 }, b = { lat: 90, lon: 0 };
  assert.equal(distanceKm(a, a), 0);
  assert.equal(distanceKm(a, b), distanceKm(b, a));
  assert.equal(Math.round(distanceKm(a, { lat: 0, lon: 180 })), 20015);
});

test("counts handle empty, single and multiple items", () => {
  assert.equal(quantity(0, "night"), "0 nights");
  assert.equal(quantity(1, "listing"), "1 listing");
  assert.equal(quantity(2, "day"), "2 days");
});
