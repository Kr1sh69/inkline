// Portable, offline teaching model. Python is authoritative in the local stack.
const demo = true;
const limits = [
  ["Casting", "Blank mass", "kg", 6.8, 7.2],
  ["CNC turning", "Outer diameter", "mm", 299.8, 300.2],
  ["Face grinding", "Thickness", "mm", 24.9, 25.1],
  ["Final inspection", "Axial runout", "mm", 0, 0.08]
];
let serial = 0, order = 0, temp = 22;
let s, fifo, cnc, grind, inspect;
function newOrder(target) {
  fifo = []; cnc = grind = inspect = null;
  s = {
    order: ++order, target, temp, mode: "Stopped", started: false, force: false,
    good: 0, bad: 0, running: 0, downtime: 0, elapsed: 0, capacity: 2,
    history: [], activity: Array(4).fill(null), fault: "", cancelled: [],
    stations: limits.map(([station, metric, unit, low, high]) =>
      ({station, metric, unit, low, high, processed: 0, failures: 0}))
  };
}
newOrder(5);
function inProcess() {
  return [...fifo, cnc, grind, inspect].filter(Boolean);
}
function measure(i, disc) {
  const x = s.stations[i], span = x.high - x.low;
  const raw = s.force || Math.random() < 0.04 ? x.high + span/4 : x.low + Math.random()*span;
  const value = Number(raw.toFixed(3)), failed = value < x.low || value > x.high;
  s.force = false;
  x.processed++;
  disc.values.push(value);
  if (failed) {
    x.failures++;
    disc.reasons.push(x.station + " · " + x.metric + " " + value + " " + x.unit +
                      " outside " + x.low + "–" + x.high + " " + x.unit);
  }
  s.activity[i] = {id: disc.id, value, failed};
}
function tick() {
  const active = s.mode === "Running";
  temp = Number((temp + ((active ? 38 : 22) - temp)*0.12).toFixed(1));
  if (!s.started || s.mode === "Complete") return;
  s.elapsed++;
  if (s.mode === "Fault") s.downtime++;
  if (!active) return;
  s.running++;
  s.activity.fill(null);
  if (inspect) {
    measure(3, inspect);
    const reason = inspect.reasons.join(" / ");
    if (reason) s.bad++; else s.good++;
    s.history.push({order, id: inspect.id, values: inspect.values, reason,
      result: reason ? "Rejected" : "Accepted", time: new Date().toISOString()});
    inspect = null;
  }
  if (grind) { measure(2, grind); inspect = grind; grind = null; }
  if (cnc) { measure(1, cnc); grind = cnc; cnc = null; }
  else if (fifo.length) {
    cnc = fifo.shift();
    s.activity[1] = {id: cnc.id, value: null, failed: false};
  }
  if (fifo.length < 2 && s.good + inProcess().length < s.target) {
    const blank = {id: ++serial, values: [], reasons: []};
    measure(0, blank); fifo.push(blank);
  }
  if (s.good === s.target) { s.mode = "Complete"; s.force = false; }
}
function simulate(action, target) {
  if (action === "new" && s.mode === "Complete") newOrder(target);
  if (action === "reset" && s.mode !== "Complete") {
    s.cancelled.push(...inProcess().map(d => d.id));
    fifo = []; cnc = grind = inspect = null;
    s.mode = "Stopped"; s.fault = ""; s.force = false; s.activity.fill(null);
  }
  if (action === "start" && s.mode === "Stopped") {
    if (!s.started) s.target = target;
    s.started = true; s.mode = "Running";
  }
  if (s.mode === "Running") {
    if (action === "stop") s.mode = "Stopped";
    if (action === "reject") s.force = true;
    if (action === "jam") {
      s.mode = "Fault";
      s.fault = "Transfer jam. Reset to clear unfinished discs. Finished totals stay.";
    }
  }
  if (!action) tick();
  const total = s.good + s.bad;
  const percent = (a,b) => b ? Number((100*a/b).toFixed(1)) : 0;
  const history = s.history.slice(-10).reverse();
  return {...s, temp, history, queue: fifo.map(d => d.id), wip: inProcess().length,
    alarm: history.filter(x => x.reason).length >= 3,
    e10: s.mode === "Running" ? "Productive" : s.mode === "Fault" ? "Unscheduled Downtime" : "Standby",
    availability: percent(s.running,s.elapsed), performance: percent(2*total,s.running),
    quality: percent(s.good,total), oee: percent(2*s.good,s.elapsed)};
}
