import test from "node:test";
import assert from "node:assert/strict";
import { treks, matchTrek } from "../src/data/treks.js";
import { connections, itinerary, offlinePlan } from "../src/services/treks.js";
import { bookingSearches, checkKey, choices, conditionsFor, parseForecast, roadEstimate, roadURL } from "../src/services/trekChecks.js";
import { validPoint, appendFix, gpxText, trackKm, projectTrack, parseTrack } from "../src/services/track.js";

const abc = matchTrek("abc");
const input = { date: "2028-02-27", origin: "Bhuj, Gujarat", via: 0, out: 2, back: 2, reserve: 1 };
const plan = itinerary(abc,input);

test("dated rooms leave the trek nights out and cover reserve days", () => {
  for (const trek of treks) for (const [via] of connections(trek).entries()) {
    const p = itinerary(trek,{...input,via});
    const links = bookingSearches(trek,p,3);
    const rooms = links.filter(([label]) => /night|stay/.test(label)).map(([, , url]) => new URL(url).searchParams);
    assert.deepEqual(rooms.map(s => [s.get("checkin"),s.get("checkout"),s.get("group_adults")]),
      [[p.arrival,p.start,"3"],[p.last,p.returnStart,"3"]]);
    assert.ok(links.every(([, , url]) => !url.includes("undefined")));
    assert.ok(!roadURL({lon:77,lat:30},p.hub).includes("undefined"));
    assert.ok(conditionsFor(trek).source[1].startsWith("https://"));
  }
});

test("connection/date/guest changes invalidate traveller confirmations", () => {
  for (const change of [{via:1},{out:1},{back:3},{reserve:0},{date:"2028-03-01"},{origin:"Bhavnagar"}]) {
    assert.notEqual(checkKey(abc,plan,1),checkKey(abc,itinerary(abc,{...input,...change}),1));
  }
  assert.notEqual(checkKey(abc,plan,1),checkKey(abc,plan,2));
  const text = offlinePlan(abc,plan,1,{"Gateway rooms":"2028-02-01"});
  assert.match(text,/Gateway rooms · 2028-02-01/);
  assert.match(text,/Trail access · Unconfirmed/);
});

test("Indian location lookup retains multiple places and rejects non-localities", () => {
  const base = { name:"Manali", latitude:32, longitude:77, country_code:"IN", feature_code:"PPL" };
  assert.equal(choices({ results:[base,{...base,admin1:"Tamil Nadu"},{...base,country_code:"NP"},
    {...base,feature_code:"MT"},{...base,latitude:null}] }).length,2);
  assert.deepEqual(choices({}),[]);
});

test("drive estimates reject missing and distant matches", () => {
  const data = { code:"Ok",routes:[{ duration:28801,distance:300000 }],waypoints:[{distance:1},{distance:10}] };
  assert.deepEqual(roadEstimate(data,"India"),{ days:2, km:300, minutes:481 });
  assert.equal(roadEstimate(data,"Nepal").days,3);
  assert.throws(() => roadEstimate({code:"NoRoute"},"Nepal"));
  assert.throws(() => roadEstimate({...data,waypoints:[{distance:3200},{distance:1}]},"India"));
});

test("forecast honours local calendar day, zero precipitation and missing measurements", () => {
  const now = Date.parse("2028-02-28T19:00:00Z");
  const data = { timezone:"Asia/Kathmandu",
    daily_units:{ temperature_2m_min:"°C", temperature_2m_max:"°C",precipitation_sum:"mm",wind_gusts_10m_max:"km/h" },
    daily:{ time:["2028-02-29","2028-03-01"], temperature_2m_min:[-1,0], temperature_2m_max:[1,2],
      precipitation_sum:[0,null],wind_gusts_10m_max:[50,30] } };
  assert.deepEqual(parseForecast(data,now),[{date:"2028-02-29",min:-1,max:1,mm:0,gust:50}]);
  assert.throws(() => parseForecast(data,now+86400000));
  assert.throws(() => parseForecast({...data,daily_units:{}},now));
});

test("weak movements and long GPS gaps do not inflate distance", () => {
  const p = { lat:28.5,lon:83.8,accuracy:10,time:1000 };
  let groups = appendFix([],p);
  assert.equal(appendFix(groups,{...p,time:2000,lat:28.50001}),groups);
  groups = appendFix(groups,{...p,time:5000,lat:28.501});
  groups = appendFix(groups,{...p,time:200000,lat:28.8});
  assert.equal(groups.length,2);
  assert.ok(trackKm(groups)>0.11 && trackKm(groups)<0.12);
  assert.equal(gpxText(groups).match(/<trkseg>/g).length,2);
  assert.deepEqual(projectTrack([],[],p).dot,[160,96]);
  assert.equal(projectTrack([],groups,null).recorded.length,2);
  assert.equal(validPoint({...p,lat:91}),false);
  assert.throws(() => parseTrack("<!DOCTYPE bad>"),/Unsupported/);
});
