// Live injection: a visitor chooses what fails, where and when; stage/serve.py computes the simulated day again with it and
// the frozen detector decides. This file only asks, loads the day it gets back like a stored one, and then sets what was
// injected beside what SHAHID says, never before the replay shows it. Nothing is decided here. Opened from disk or
// through the console the page has no engine, and the panel says how to start one.
import { icon } from "./pages.js";

export const LIVE = document.documentElement.dataset.live ? JSON.parse(document.documentElement.dataset.live) : null;  // the engine's limits
const KINDS = { outage: ["Power cut", "a feeder loses power", "power_off"], concentrator: ["Data lost", "a data concentrator fails", "signal_wifi_off"], meter: ["One meter", "stops sending data", "electric_meter"] };
const TRY = [  // on the calm day these four are the stored days feeder_outage_morning, concentrator_comms, both_at_once and feeder_outage
  ["Power cut", [["outage", 3, 24, 8]]], ["Data lost", [["concentrator", 2, 56, 12]]],
  ["Both at once", [["outage", 0, 44, 8], ["concentrator", 2, 44, 8]]], ["A hard case", [["outage", 3, 40, 8]]]];
const SAID = { OUTAGE: "power lost", COMMS_FAILURE: "only data lost" };

export function initInject({ ui, SCENARIOS, esc, hhmm, stage, load, start, pause, clear, network }) {
  const box = document.querySelector("#inject"), $ = (s) => box.querySelector(s), open = document.querySelector("#inject-open");
  const S = { on: false, view: "form", base: "calm", kind: "outage", target: 3, at: 24, dur: 8, list: [], error: "", t0: 0, said: "" };
  const meters = () => SCENARIOS[S.base].topo.meters;
  const hit = (kind, n) => meters().flatMap((m, i) => ((kind === "outage" ? m.feeder : kind === "concentrator" ? m.conc : i) === n ? [i] : []));
  const span = (d) => (d * 15 >= 60 ? `${Math.floor(d / 4)} h${d % 4 ? ` ${(d % 4) * 15} min` : ""}` : `${d * 15} min`);
  const many = (n) => `${n} meter${n === 1 ? "" : "s"}`;
  const place = (kind, n) => (kind === "outage" ? `feeder ${n}` : kind === "concentrator" ? `concentrator ${n}` : meters()[n].id);
  const line = ([kind, n, at, dur]) => `${hhmm(at)} · ${KINDS[kind][0].toLowerCase()}, ${place(kind, n)}, ${span(dur)}`;
  const current = () => [S.kind, S.target, S.at, S.dur];
  const wire = ([kind, n, at, dur]) => ({ type: kind === "outage" ? "outage" : "comms_failure", hour: at / 4, duration_steps: dur,
    ...(kind === "outage" ? { feeder: n } : kind === "concentrator" ? { concentrator: n } : { meters: [n] }) });
  const mark = () => stage.mark(S.on && S.view !== "said" ? [...S.list, current()].flatMap(([k, n]) => hit(k, n)) : []);

  function head() { return `<div class="case-head">${icon("bolt")}<span>Live injection</span><button data-do="close" title="Close">&#x2715;</button></div>`; }
  function form() {
    const all = [...new Set(meters().map((m, i) => (S.kind === "outage" ? m.feeder : S.kind === "concentrator" ? m.conc : i)))].filter((n) => n >= 0).sort((a, b) => a - b);
    const full = S.list.length >= LIVE.max_events - 1;
    return `${head()}<p class="lead">You decide what fails. SHAHID is not told: it sees the readings only.</p>
      <div class="try" role="group" aria-label="Examples"><span>Examples</span>${TRY.map(([t], i) => `<button data-try="${i}">${t}</button>`).join("")}</div>
      <div class="micro">What fails</div>
      <div class="kinds">${Object.entries(KINDS).map(([k, [t, s, ic]]) => `<button data-kind="${k}" aria-pressed="${k === S.kind}" class="${k === S.kind ? "on" : ""}">${icon(ic)}<b>${t}</b><span>${s}</span></button>`).join("")}</div>
      <div class="micro">Where</div>
      <label class="where"><select id="inj-where" aria-label="Where">${all.map((n) => `<option value="${n}"${n === S.target ? " selected" : ""}>${place(S.kind, n)}${S.kind === "meter" ? "" : ` · ${many(hit(S.kind, n).length)}`}</option>`).join("")}</select>
        <span>or click a house</span></label>
      <div class="micro">When</div>
      <label class="slide"><span>from</span><input type="range" id="inj-at" min="0" max="${LIVE.last_start}" value="${S.at}"><b>${hhmm(S.at)}</b></label>
      <label class="slide"><span>for</span><input type="range" id="inj-dur" min="${LIVE.min_steps}" max="${LIVE.max_steps}" value="${S.dur}"><b>${span(S.dur)}</b></label>
      ${S.list.length ? `<ul class="also">${S.list.map((e, i) => `<li>${esc(line(e))}<button data-drop="${i}" aria-label="Remove">&#x2715;</button></li>`).join("")}</ul>` : ""}
      ${S.error ? `<div class="oops" role="alert">${esc(S.error)}</div>` : ""}
      <div class="go"><button data-do="add"${full ? " disabled" : ""} title="Keep this event and choose another for the same day">Add another</button>
        <button data-do="run" class="primary">Inject${S.list.length ? ` ${S.list.length + 1} events` : ""}</button></div>`;
  }
  const waiting = () => `${head()}<div class="busy"><span class="ringmark"></span><b>Computing the day again</b>
    <p>Power flow of the network, then the readings, then the frozen detector.</p><b class="sec">0 s</b></div>`;
  const offline = () => `${head()}<div class="busy">${icon("electric_bolt")}<b>The engine is not running</b>
    <p>This copy of the page replays stored days. To inject an event live, start the stage on this computer:</p><code>python stage/serve.py</code>
    <p>It opens the same page, with this panel ready.</p></div>`;

  // what the replay shows so far about one injected event: the largest silent group among its meters
  function verdict([kind, n, at, dur]) {
    const sc = ui.sc, f = sc.frames[ui.ci], mine = new Set(hit(kind, n)), want = kind === "outage" ? "OUTAGE" : "COMMS_FAILURE";
    const of = f.g.map((x) => ({ x, g: sc.groups[x.g], n: sc.groups[x.g].meters.filter((i) => mine.has(i)).length }))
      .filter((o) => o.n && o.g.onset_i >= at - 1 && o.g.onset_i < at + dur).sort((a, b) => b.n - a.n)[0];
    if (!of) return ui.ci < at ? ["wait", "Not yet", "The replay has not reached it."]
      : ui.ci < at + LIVE.min_steps + 1 ? ["wait", "Silence begins", "No silent group yet."] : ["none", "No silent group", "SHAHID formed no case for these meters."];
    const size = `${of.n} of ${many(mine.size)}${of.g.n > of.n ? `, in a group of ${of.g.n}` : ""}`;
    if (of.x.status !== "decided") return ["wait", "Evidence forming", `${size}. The detector waits for more readings.`, of];
    if (SAID[of.x.shown]) {
      const ok = of.x.shown === want;
      return [ok ? "ok" : "bad", `SHAHID: ${SAID[of.x.shown]}`, `${size}, decided at ${hhmm(of.g.decided_i)}. ${ok ? "That is what you injected." : `Wrong: you injected ${want === "OUTAGE" ? "a power cut" : "a loss of data only"}.`}`, of];
    }
    return ["none", of.x.shown === "UNCERTAIN" ? "SHAHID: no call" : "SHAHID: no verdict", `${size}, at ${hhmm(of.g.decided_i)}. A person decides.`, of];
  }
  const result = () => `${head()}<p class="lead">What you injected, and what SHAHID says at ${hhmm(ui.ci)}.</p>
    <div class="told">${S.done.map((e) => { const [k, t, s, of] = verdict(e); return `<div class="tell ${k}"><div class="you">${icon(KINDS[e[0]][2])}${esc(line(e))}</div>
      <button class="she"${of ? ` data-open="${of.x.g}"` : " disabled"}><b>${icon({ ok: "check", bad: "warning", none: "person", wait: "hourglass_top" }[k])}${t}</b><span>${s}</span></button></div>`; }).join("")}</div>
    <p class="fine">One simulated day, not a measure of accuracy: the Results page has that.</p>
    <div class="go"><button data-do="again">Replay it</button><button data-do="new" class="primary">Inject another</button></div>`;

  function draw() {
    open.classList.toggle("on", S.on); document.body.classList.toggle("injecting", S.on); box.hidden = !S.on;
    if (S.on) box.innerHTML = !LIVE ? offline() : S.view === "form" ? form() : S.view === "busy" ? waiting() : result();
    S.said = ""; mark();
  }
  function refresh() {  // at every replay time: the result follows the clock
    if (!S.on || S.view !== "said") return;
    if (ui.name !== "live") { S.view = "form"; return draw(); }
    const now = result(); if (now !== S.said) { box.innerHTML = now; S.said = now; }
  }
  function show(on) { S.on = on; if (on && S.view === "form" && LIVE) pause(); if (on && S.view === "said" && ui.name !== "live") S.view = "form"; draw(); refresh(); }

  async function run() {
    const events = [...S.list, current()];
    S.view = "busy"; S.error = ""; S.t0 = performance.now(); draw(); pause();
    const tick = setInterval(() => { const b = $(".sec"); if (b) b.textContent = `${Math.round((performance.now() - S.t0) / 1000)} s`; }, 250);
    try {
      const r = await fetch("/api/inject", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ base: S.base, events: events.map(wire) }) });
      const day = await r.json();
      if (!r.ok) throw new Error(day.error);
      SCENARIOS.live = day; S.done = events; S.list = []; S.view = "said";
      load("live"); draw(); begin();
    } catch (e) {
      S.view = "form"; S.error = e instanceof TypeError ? "The engine does not answer: is stage/serve.py still running? The stored days still work." : e.message; draw();
    } finally { clearInterval(tick); }
  }
  const begin = () => start(Math.max(0, Math.min(...S.done.map((e) => e[2])) - 2));  // just before the first event, playing

  box.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return; const d = b.dataset;
    if (d.do === "close") return show(false);
    if (d.do === "run") return run();
    if (d.do === "again") return begin();
    if (d.open != null) return ui.pick(+d.open);
    S.error = "";
    if (d.do === "new") { S.view = "form"; clear(); }
    else if (d.do === "add") S.list.push(current());
    else if (d.drop != null) S.list.splice(+d.drop, 1);
    else if (d.try != null) { const ev = TRY[+d.try][1]; S.list = ev.slice(0, -1); [S.kind, S.target, S.at, S.dur] = ev[ev.length - 1]; }
    else if (d.kind && d.kind !== S.kind) { S.kind = d.kind; S.target = d.kind === "meter" ? 10 : d.kind === "outage" ? 3 : 2; }
    draw();
  });
  box.addEventListener("input", (e) => {
    const v = +e.target.value;
    if (e.target.id === "inj-where") S.target = v;
    else if (e.target.id === "inj-at") { S.at = v; e.target.nextElementSibling.textContent = hhmm(v); }
    else if (e.target.id === "inj-dur") { S.dur = v; e.target.nextElementSibling.textContent = span(v); }
    mark();
  });
  // the rail icon, the top button and the key I: to the panel from any page; pressed again there, they close it. Network is the scene without it
  open.onclick = document.querySelector("#inject-rail").onclick = () => { const on = !S.on || document.body.classList.contains("paged"); if (on) network(); show(on); };
  document.querySelector("#rail [data-tab=network]").addEventListener("click", () => show(false));
  return {
    refresh, show, state: S,
    house(i) {  // a click on a house while the form is open chooses where; true when used
      if (!S.on || S.view !== "form" || !LIVE || !meters()[i]) return false;
      S.target = S.kind === "outage" ? meters()[i].feeder : S.kind === "concentrator" ? meters()[i].conc : i; draw(); return true;
    },
    events: () => (ui.name === "live" ? ui.sc.injected.map((e) => [Math.round(e.hour * 4), e.duration_steps, e.type === "outage" ? "power cut" : "data lost"]) : []),
  };
}
