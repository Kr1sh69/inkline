// Both interfaces render the same snapshot. Only the data source changes.
const el = id => document.getElementById(id);
const number = n => String(n).padStart(3, "0");
const target = () => Number(el("target").value);
const controls = ["start", "stop", "reset", "reject", "jam", "new"];
let last = null, busy = false, disconnected = false;
if (demo) {
  el("source").textContent = "BROWSER DEMO / LINE A";
  el("link").href = "index.html";
  el("link").target = "_self";
  el("link").textContent = "Project";
}

function renderLog(state) {
  const rows = state.history.filter(x => !el("filter").value || x.result === el("filter").value);
  el("log").innerHTML = rows.map(x => {
    const readings = x.values.map((v,i) => v + " " + state.stations[i].unit).join(" · ");
    return '<div class="entry"><b>D' + number(x.id) + '</b><time>' + x.time.slice(11,19) +
      ' UTC</time><span class="' + x.result + '">' + x.result + '</span><span>' +
      (x.reason || readings) + '</span></div>';
  }).join("") || '<div class="empty">' + (state.history.length ?
    "No matches in the last ten inspections." : "The first result appears after five production ticks.") + '</div>';
}

function stationCard(x, i, state) {
  const a = state.activity[i];
  const style = a ? (a.failed ? "failed" : "active") : "";
  const reading = a ? (a.value === null ? "Machining…" : a.value + " " + x.unit) : "—";
  const tag = a ? "D" + number(a.id) : "Idle";
  return '<article class="station ' + style + '"><div class="row"><b>' + x.station +
    '</b><small>' + tag + '</small></div><div class="art"><div class="disc disc' + i +
    '"><div></div></div></div><div class="reading">' + reading + '</div><div class="limit">' +
    x.metric + ' · ' + x.low + '–' + x.high + ' ' + x.unit + '</div><div class="counts">' +
    x.processed + ' measured · ' + x.failures + ' out of range</div></article>';
}

function render(state) {
  last = state;
  const run = state.mode === "Running", done = state.mode === "Complete";
  el("mode").textContent = state.mode;
  el("mode").className = state.mode;
  el("e10").textContent = state.e10;
  el("order").textContent = "WO-" + number(state.order);
  el("target").disabled = state.started && !done;
  if (state.started && !done) el("target").value = state.target;
  el("new").hidden = !done;
  el("start").disabled = state.mode !== "Stopped";
  el("stop").disabled = el("jam").disabled = !run;
  el("reject").disabled = !run || state.force;
  el("reset").disabled = done;
  el("download").disabled = !state.started;
  el("target").setAttribute("aria-label",done ? "Target for the next order" : "Accepted discs per order");
  const notices = [state.error, state.fault, state.force && "The next measurement will exceed the upper limit.",
    done && "Target reached. Export this order before creating another.",
    state.alarm && "Quality alert · At least 3 rejects in the last 10 inspections."];
  el("message").textContent = notices.filter(Boolean).join(" ");
  el("message").className = state.fault || state.alarm ? "alert" : "";
  const goal = state.started ? state.target : target();
  const metrics = [["Accepted", state.good + " / " + goal], ["Rejected", state.bad],
    ["In process", state.wip], ["Spindle", state.temp.toFixed(1) + " °C"]];
  el("metrics").innerHTML = metrics.map(([label,value]) =>
    '<div><span>' + label + '</span><strong>' + value + '</strong></div>').join("");
  el("stations").innerHTML = state.stations.map((x,i) => stationCard(x,i,state)).join("");
  const slots = [0,1].map(i => '<span class="slot ' + (state.queue[i] ? "occupied" : "") +
    '">' + (state.queue[i] ? "D" + number(state.queue[i]) : "Free") + '</span>').join("");
  el("buffer").innerHTML = '<div class="row">CNC queue ' + slots +
    '</div><span>Last tick · ' + state.running + ' s running · ' + state.downtime +
    ' s in fault · ' + state.cancelled.length + ' discarded on reset</span>';
  const kpis = [["Availability",state.availability],["Performance",state.performance],
    ["Quality",state.quality],["OEE",state.oee]];
  el("kpis").innerHTML = kpis.map(([name,value]) =>
    '<div>' + name + '<strong>' + value.toFixed(1) + '%</strong></div>').join("");
  el("db").textContent = demo ? "Browser simulation · No database" :
    "InfluxDB · " + state.db + " · " + state.writes + " batches · " + state.failed_writes + " failed";
  renderLog(state);
}

async function update(action) {
  if (demo) return render(simulate(action, target()));
  if (busy && !action) return;
  if (action && busy) return setTimeout(() => update(action), 60);
  busy = true;
  try {
    const request = action ? {method:"POST", headers:{"X-DiscLine":"control","Content-Type":"application/json"},
      body: JSON.stringify({target:target()})} : {cache:"no-store"};
    const r = await fetch("/api/" + (action || "state"), request);
    const data = await r.json();
    if (!r.ok && !data.error) throw Error();
    disconnected = false;
    render(data);
  } catch {
    disconnected = true;
    el("mode").textContent = "Disconnected";
    el("mode").className = "Fault";
    el("e10").textContent = "";
    el("message").textContent = "Python server unavailable. Displaying the last known readings.";
    el("db").textContent = "Telemetry unavailable";
    for (const id of [...controls,"download"]) el(id).disabled = true;
  } finally { busy = false; }
}
for (const id of controls) el(id).onclick = () => update(id);
el("filter").onchange = () => { if (last) renderLog(last); };
el("target").onchange = () => { if (last && !disconnected) render(last); };
el("download").onclick = async () => {
  try {
    const data = demo ? {...last,history:s.history} : await (await fetch("/api/order")).json();
    const blob = new Blob([JSON.stringify(data,null,2)], {type:"application/json"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "DiscLine-WO-" + number(data.order) + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href),1000);
  } catch { el("message").textContent = "Order export failed. Check the server connection."; }
};
update();
setInterval(() => update(), demo ? 1000 : 500);
