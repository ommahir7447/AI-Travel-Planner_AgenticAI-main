import { distanceKm } from "./trips.js";

export function validPoint(p) {
  return Number.isFinite(p.lat) && Number.isFinite(p.lon) && Math.abs(p.lat) <= 90 && Math.abs(p.lon) <= 180;
}

export function parseTrack(text) {
  if (text.length > 3000000 || /<!DOCTYPE|<!ENTITY/i.test(text)) throw new Error("Unsupported file");
  const doc = new DOMParser().parseFromString(text, "application/xml");
  if (doc.documentElement.localName !== "gpx" || doc.querySelector("parsererror")) throw new Error("Expected GPX");
  const segments = [...doc.getElementsByTagNameNS("*", "trkseg")];
  const parts = segments.length ? segments : [...doc.getElementsByTagNameNS("*", "rte")];
  let size = 0;
  const groups = parts.map(node => [...node.children]
    .filter(el => el.localName === (segments.length ? "trkpt" : "rtept"))
    .map(el => {
      const coord = key => {
        const raw = el.getAttribute(key)?.trim();
        return raw && /^[-+]?\d+(?:\.\d+)?$/.test(raw) ? Number(raw) : NaN;
      };
      const p = { lat: coord("lat"), lon: coord("lon") };
      if (!validPoint(p) || ++size > 25000) throw new Error("Invalid track");
      return p;
    })).filter(points => points.length > 1);
  if (!groups.length) throw new Error("No segments");
  return groups;
}

export function gpxText(groups) {
  const segments = groups.filter(points => points.length).map(points =>
    "<trkseg>" + points.map(p => '<trkpt lat="' + p.lat.toFixed(7) + '" lon="' + p.lon.toFixed(7) +
      '"><time>' + new Date(p.time).toISOString() + "</time></trkpt>").join("\n") + "</trkseg>");
  return '<?xml version="1.0" encoding="UTF-8"?><gpx version="1.1" creator="WanderAgent" xmlns="http://www.topografix.com/GPX/1/1"><trk>' +
    segments.join("\n") + "</trk></gpx>";
}

export function appendFix(groups, point) {
  const group = groups.at(-1);
  const last = group?.at(-1);
  if (!last || point.time - last.time > 120000) return [...groups, [point]];
  if (point.time <= last.time || distanceKm(last, point) * 1000 < Math.max(5, point.accuracy, last.accuracy)) return groups;
  return [...groups.slice(0, -1), [...group, point]];
}

export function trackKm(groups) {
  return groups.reduce((total, points) => total + points.reduce((sum, p, i) =>
    i ? sum + distanceKm(p, points[i-1]) : sum, 0), 0);
}

// Local approximation for a north-up overview. Never draw across GPX segment breaks.
export function projectTrack(reference, groups, fix) {
  const points = [...reference, ...groups].flat();
  if (fix) points.push(fix);
  if (!points.length) return null;
  const factor = Math.cos(points[0].lat * Math.PI / 180);
  let left = Infinity, right = -Infinity, bottom = Infinity, top = -Infinity;
  for (const p of points) {
    left = Math.min(left, p.lon);
    right = Math.max(right, p.lon);
    bottom = Math.min(bottom, p.lat);
    top = Math.max(top, p.lat);
  }
  const scale = Math.min(284 / ((right - left) * factor), 156 / (top - bottom), 80000);
  const xy = p => [160 + (p.lon - (left + right) / 2) * factor * scale,
    96 - (p.lat - (top + bottom) / 2) * scale];
  const lines = tracks => tracks.map(part => part.map(p => xy(p).map(n => n.toFixed(1)).join(",")).join(" "));
  return { reference: lines(reference), recorded: lines(groups), dot: fix && xy(fix) };
}
