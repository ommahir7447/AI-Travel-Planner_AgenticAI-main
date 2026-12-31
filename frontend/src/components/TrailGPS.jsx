import { useEffect, useRef, useState } from "react";
import { appendFix, gpxText, parseTrack, projectTrack, trackKm, validPoint } from "../services/track";

export default function TrailGPS({ trek }) {
  const [reference, setReference] = useState([]);
  const [groups, setGroups] = useState([]);
  const [fix, setFix] = useState(null);
  const [active, setActive] = useState(false);
  const [message, setMessage] = useState("");
  const [fileError, setFileError] = useState(false);
  const lastFile = useRef(0);

  async function load(file) {
    if (!file) return;
    const id = ++lastFile.current;
    setReference([]);
    setFileError(false);
    try {
      if (file.size > 3000000) throw new Error();
      const track = parseTrack(await file.text());
      if (id === lastFile.current) setReference(track);
    } catch {
      if (id === lastFile.current) setFileError(true);
    }
  }

  useEffect(() => {
    if (!active) return;
    let disposed = false, first = true, watch, timer;
    const fail = text => {
      if (disposed) return;
      setActive(false);
      setFix(null);
      setMessage(text);
    };
    const stale = () => fail("No recent fix. Try again in an open area.");
    const hidden = () => { if (document.hidden) fail("Recording stopped when the tab was hidden."); };
    document.addEventListener("visibilitychange", hidden);
    try {
      timer = setTimeout(stale, 60000);
      watch = navigator.geolocation.watchPosition(({coords, timestamp}) => {
        if (disposed) return;
        const p = { lat: coords.latitude, lon: coords.longitude, accuracy: coords.accuracy, time: timestamp };
        if (!validPoint(p) || !Number.isFinite(p.accuracy) || p.accuracy < 0 || p.accuracy > 60 ||
            !Number.isFinite(timestamp) || Math.abs(Date.now() - timestamp) > 30000) {
          setMessage("Weak or outdated fix. Waiting for a better signal.");
          setFix(null);
          return;
        }
        clearTimeout(timer);
        timer = setTimeout(stale, 60000);
        setFix(p);
        setMessage("");
        const newSegment = first;
        first = false;
        setGroups(old => newSegment ? [...old,[p]] : appendFix(old,p));
      }, error => fail(error.code === 1 ? "Location permission denied. Enable it in site settings to try again."
        : "Location unavailable. Check the device signal and try again."),
      { enableHighAccuracy: true, maximumAge: 0, timeout: 30000 });
    } catch {
      fail("GPS needs a browser with location access over HTTPS.");
    }
    return () => {
      disposed = true;
      clearTimeout(timer);
      if (watch != null) navigator.geolocation.clearWatch(watch);
      document.removeEventListener("visibilitychange", hidden);
    };
  }, [active]);

  function download() {
    const url = URL.createObjectURL(new Blob([gpxText(groups)], { type: "application/gpx+xml" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = trek.slug + "-recorded.gpx";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }

  const plot = projectTrack(reference, groups, fix);
  return <div id="trek-GPS" className="glass-card trek-checks">
    <small>On the trail</small><h2>GPS track</h2>
    <p>Record in this tab or compare with a trusted GPX file. Your location stays on this device. Hiding the tab stops recording. Export before leaving or refreshing this page.</p>
    <label>Reference GPX · up to 3 MB and 25,000 points
      <input type="file" accept=".gpx,application/gpx+xml" onChange={e => load(e.target.files[0])}/>
    </label>
    {fileError && <p role="alert">Cannot read this GPX. Use a valid track or route with at least two points.</p>}
    <div className="listing-actions">
      <button onClick={() => { setMessage(active ? "Recording stopped." : "Waiting for a location fix…"); setFix(null); setActive(!active); }}>
        {active ? "Stop GPS" : "Start GPS"}</button>
      {!!groups.length && <button onClick={download}>Export GPX</button>}
      {!!reference.length && <button onClick={() => setReference([])}>Hide reference</button>}
    </div>
    {message && <p role="status">{message}</p>}
    {fix && <p>{fix.lat.toFixed(5)}, {fix.lon.toFixed(5)} · ±{Math.ceil(fix.accuracy)} m · {new Date(fix.time).toLocaleTimeString()}</p>}
    {plot && <>
      <svg className="trail-plot" viewBox="0 0 320 192" role="img" aria-label="North-up track comparison">
        <text x="8" y="17" fontSize="12">N ↑</text>
        {plot.reference.map((line,i) => <polyline key={i} points={line} fill="none" stroke="#8e402e" strokeDasharray="5 3" strokeWidth="3"/>)}
        {plot.recorded.map((line,i) => <polyline key={i} points={line} fill="none" stroke="#165c5e" strokeWidth="3"/>)}
        {plot.dot && <circle cx={plot.dot[0]} cy={plot.dot[1]} r="6" fill="#154ac0" stroke="white" strokeWidth="2"/>}
      </svg>
      <p className="trek-note">Recorded {trackKm(groups).toFixed(2)} km · Solid line{reference.length > 0 && " · Dashed reference " + trackKm(reference).toFixed(2) + " km"}</p>
    </>}
    <p className="trek-note">Approximate trace only. GPS may drift or miss movement. Carry an offline map and confirm your route with a guide.</p>
  </div>;
}
