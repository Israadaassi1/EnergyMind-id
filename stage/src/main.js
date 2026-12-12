// SHAHID Stage: plays the committed replays (stage/data/scenarios.js, written by stage/export.py from results/demo).
// Every class, number and sentence shown comes from the exported records; this file only chooses what to show when
// and where. Verdict, route and explanation of a group appear only once the console would show them (status decided).
import { SCENARIOS, PROJECT } from "../data/scenarios.js";
import { Stage, HUE } from "./scene.js";
import { Film, FILM_LENGTH, TITLE_AT, CAPTIONS, captionState } from "./film.js";
import { Voice, pacing, held as heldCaptions } from "./voice.js";
import { initPages } from "./pages.js";
import { initInject } from "./inject.js";
import { view, measure, fitAll, sentences } from "./fit.js";

const $ = (s) => document.querySelector(s);
const SHORT = { OUTAGE: "Outage", UNCERTAIN: "Uncertain", COMMS_FAILURE: "Comms failure", UNSUPPORTED: "Unsupported", UPSTREAM: "Upstream item", REPORTING: "Reporting" };
const CSS = (name) => "#" + HUE[name].toString(16).padStart(6, "0");
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const Q = new URLSearchParams(location.search);
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
measure(); addEventListener("resize", measure);  // before every other resize handler
if (Q.has("lite")) document.body.classList.add("lite");
const stage = new Stage($("#gl"), $("#labels"), { lite: Q.has("lite"), reduced: REDUCED });
let pages = null, inject = null;  // src/pages.js and src/inject.js, set up below
const ui = { name: null, sc: null, c: 0, ci: -1, playing: false, speed: 0.7, sel: null, follow: true, grid: null, seenVisible: new Set(), part: "ev" };

// ---------------------------------------------------------------- scenario
const pick = $("#scenario");
for (const n of Object.keys(SCENARIOS)) pick.add(new Option(n.replaceAll("_", " "), n));
pick.onchange = () => load(pick.value, true);

function load(name, fly) {
  const sc = ui.sc = SCENARIOS[name]; ui.name = name;
  if (![...pick.options].some((o) => o.value === name)) pick.add(new Option(`${name} injection`, name), 0);  // the injected day
  pick.value = name; $("#sim-chip").textContent = name === "live" ? "LIVE · SIMULATED" : "SIMULATED REPLAY";
  if (ui.grid !== sc.grid) { stage.build(sc.topo); ui.grid = sc.grid; }
  for (const o of stage.groupLabels.values()) o.visible = false;
  $("#desc").textContent = sc.description;
  $("#shows").innerHTML = sc.shows.map((s) => `<li>${esc(s)}</li>`).join("");
  $("#note").textContent = sc.note;
  $("#date").textContent = sc.date;
  $("#grid-chip").textContent = `grid ${sc.grid}`;
  const lc = $("#log-chip"); lc.textContent = sc.log_ok ? "log verified" : "log does NOT verify"; lc.className = "chip " + (sc.log_ok ? "ok" : "bad");
  ui.events = [...new Set(sc.groups.flatMap((g) => [g.onset_i + 2, g.decided_i]))].filter((x) => x <= 96).sort((a, b) => a - b);
  ui.maxTx = Math.max(...sc.trace.map((t) => Math.max(t.tx ?? 0, t.rep ?? 0)), 1e-6);
  fitAll($("#left"));
  ui.sel = null; ui.seenVisible = new Set(); ui.ci = -1; setCursor(0);
  if (fly) stage.overview(1);
}

// ---------------------------------------------------------------- replay time
const hhmm = (c) => { const m = Math.min(c, 96) * 15; return `${String(Math.floor(m / 60) % 24).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`; };

function setCursor(c) {
  ui.c = Math.max(0, Math.min(96, c));
  const ci = Math.floor(ui.c);
  if (ci !== ui.ci) {
    const forward = ci === ui.ci + 1;
    if (!forward) {  // a jump or a rewind: what is visible now counts as seen, so a replay follows and captions again
      const vis = ui.sc.frames[ci].g.map((x) => x.g);
      ui.seenVisible = new Set(vis); ui.cleared = null;
      if (ui.sel != null && !vis.includes(ui.sel)) ui.sel = null;
    }
    ui.ci = ci; apply(forward);
  }
  drawTimeline();
}

function apply(forward) {
  const sc = ui.sc, f = sc.frames[ui.ci];
  $("#time").textContent = ui.ci >= 96 ? "24:00" : hhmm(ui.ci);
  const arrived = forward ? [...f.a].map((x) => x === "1") : null;
  stage.setMeters(f.m, sc.codes, arrived);
  const tr = sc.trace[Math.min(ui.ci, 95)];
  stage.setFlow((tr.tx ?? 0) / ui.maxTx);

  // KPIs: the console's own tallies at this replay time (ui/state.py kpis and tally, exported per interval)
  ["#k-rep", "#k-out", "#k-unc", "#k-com"].forEach((id, j) => {
    const el = $(id), v = String(f.k[j]);
    if (el.textContent !== v) { el.textContent = v; const tile = el.parentElement; tile.classList.remove("tick"); void tile.offsetWidth; tile.classList.add("tick"); }
  });

  // labels over the groups that are silent now (and over the selected one)
  const active = f.g.filter((x) => sc.groups[x.g].meters.some((i) => f.m[i] !== 0) || x.g === ui.sel);
  for (const x of active) {
    const g = sc.groups[x.g];
    const text = `#${g.index} · ${g.n} meter${g.n > 1 ? "s" : ""} · ${SHORT[x.shown]}${x.status === "forming" ? " · forming" : ""}`;
    stage.groupLabel(x.g, g.meters, text, CSS(x.shown), () => select(x.g, true));
  }
  stage.sweepLabels();

  // follow: a newly visible group of two or more meters takes the camera (single meters are routine)
  if (forward) for (const x of f.g) {
    const g = sc.groups[x.g];
    if (g.n < 2) continue;
    if (x.status === "decided" && g.decided_i === ui.ci) caption(`${hhmm(ui.ci)} · ${SHORT[x.shown]} · ${g.n} meters`,
      x.shown === "OUTAGE" ? "waits for a person: SHAHID never dispatches a crew" : x.shown === "COMMS_FAILURE" ? "provisional: the data stopped, the power did not" : "no call: a person decides", x.shown);
    else if (!ui.seenVisible.has(x.g)) caption(`${g.n} meters silent since ${g.onset}`, "evidence forming at the transformer", "UNCERTAIN");
  }
  for (const x of f.g) {
    if (ui.seenVisible.has(x.g)) continue;
    ui.seenVisible.add(x.g);
    const g = sc.groups[x.g];
    if (forward && (g.n >= 2 || ui.sel == null)) select(x.g, ui.follow && g.n >= 2);
  }
  // once the followed group's meters all report again, the camera returns to the whole network (once per group)
  const selSilent = ui.sel != null && sc.groups[ui.sel].meters.some((i) => f.m[i] !== 0);
  if (forward && ui.follow && ui.sel != null && !selSilent && ui.cleared !== ui.sel) { ui.cleared = ui.sel; if (onScene()) stage.overview(1.4); }
  renderCase();
  if (pages) pages.refresh();
  if (inject) inject.refresh();
}

// ---------------------------------------------------------------- captions
let capTimer = null;
function caption(title, sub, cls) {
  probe.captions.push({ ci: ui.ci, title });
  const el = $("#caption"); el.innerHTML = `<b>${esc(title)}</b><span>${esc(sub)}</span>`;
  el.style.setProperty("--c", CSS(cls)); el.classList.remove("show"); void el.offsetWidth; el.classList.add("show");
  clearTimeout(capTimer); capTimer = setTimeout(() => el.classList.remove("show"), 4200);
}

// ---------------------------------------------------------------- the case card
function select(gi, fly) {
  ui.sel = gi; const g = ui.sc.groups[gi];
  if (fly && onScene()) {
    const pts = g.meters.map((i) => stage.houses[i].g.position), c = stage.centroid(g.meters);
    const spread = Math.max(60, ...pts.map((p) => p.distanceTo(c)));
    stage.flyTo(c, Math.min(1400, 170 + spread * 2.2));
  }
  renderCase();
}
$("#c-close").onclick = () => { ui.sel = null; renderCase(); };

function gauge(L, band) {
  // where R falls between the two hypotheses: R near 0 if power was lost, R near M if only data was lost
  const lo = Math.min(-2.5 * L.sdO, L.R, L.M - 2.5 * L.sdC), hi = Math.max(L.M + 2.5 * L.sdC, L.R, 2.5 * L.sdO);
  const W = 360, x = (v) => 16 + (W - 32) * (v - lo) / Math.max(hi - lo, 1e-9);
  const zone = (mu, sd, col, label, anchor) => `
    <rect x="${x(mu - 2 * sd)}" y="39" width="${Math.max(2, x(mu + 2 * sd) - x(mu - 2 * sd))}" height="26" rx="6" fill="${col}" opacity=".13"/>
    <rect x="${x(mu - sd)}" y="39" width="${Math.max(2, x(mu + sd) - x(mu - sd))}" height="26" rx="6" fill="${col}" opacity=".28"/>
    <line x1="${x(mu)}" x2="${x(mu)}" y1="35" y2="69" stroke="${col}" stroke-width="2"/>`;
  const p = L.p, bx = (v) => 16 + (W - 32) * v;
  const cx = (v) => Math.max(60, Math.min(W - 60, x(v)));
  // a label beside its marker, turned inwards so it never leaves the card
  const lab = (v, y, col, text, cls = "lab") => {  // beside its marker, kept whole inside the card
    const wpx = text.length * 6.3, x0 = Math.max(8, Math.min(x(v) - (x(v) > W / 2 ? wpx : 0), W - 8 - wpx));
    return `<text class="${cls}" x="${x0}" y="${y}" text-anchor="start" fill="${col}">${text}</text>`;
  };
  return `<div class="micro">The witness: unexplained energy R</div>
  <svg class="gauge" viewBox="0 0 ${W} 112" role="img" aria-label="Unexplained energy R against the two hypotheses">
    <line x1="16" x2="${W - 16}" y1="52" y2="52" stroke="rgba(148,163,184,.35)"/>
    ${zone(0, L.sdO, "#fb7185", "", "start")}
    ${zone(L.M, L.sdC, "#22d3ee", "", "end")}
    ${lab(L.M, 12, "#22d3ee", "if only data was lost: near M")}
    ${lab(0, 27, "#fb7185", "if power was lost: near 0")}
    <line x1="${x(L.R)}" x2="${x(L.R)}" y1="33" y2="73" stroke="#e8edf7" stroke-width="3"/>
    <circle cx="${x(L.R)}" cy="52" r="5" fill="#e8edf7"/>
    <text class="g-R" x="${cx(L.R)}" y="88" text-anchor="middle" fill="#e8edf7">R = ${esc(L.Rt)} kWh ± ${esc(L.sdOt)}</text>
    ${lab(L.M, 106, "#8592a8", `M = ${esc(L.Mt)} kWh ± ${esc(L.sdCt)} expected`, "g-M")}
  </svg>
  <div class="micro">Evidence strength for a communication failure</div>
  <svg class="gauge" viewBox="0 0 ${W} 54" role="img" aria-label="Evidence score with the abstention band">
    <rect x="${bx(0)}" y="14" width="${bx(band) - bx(0)}" height="14" fill="#fb7185" opacity=".55"/>
    <rect x="${bx(band)}" y="14" width="${bx(1 - band) - bx(band)}" height="14" fill="#fbbf24" opacity=".22"/>
    <rect x="${bx(1 - band)}" y="14" width="${bx(1) - bx(1 - band)}" height="14" fill="#22d3ee" opacity=".55"/>
    ${p == null ? "" : `<line x1="${bx(p)}" x2="${bx(p)}" y1="8" y2="34" stroke="#e8edf7" stroke-width="3"/>`}
    <text x="${bx(0)}" y="46">outage</text><text x="${bx(0.5)}" y="46" text-anchor="middle">abstain (a person decides)</text>
    <text x="${bx(1)}" y="46" text-anchor="end">comms failure</text>
  </svg>
  <div class="muted" style="font-size:11.5px"><span class="g-p">${esc(L.pt)}</span>: a score from zero to one, not a frequency</div>`;
}

function renderCase() {
  const box = $("#case");
  if (ui.sel == null) { box.hidden = true; return frameScene(); }
  const sc = ui.sc, g = sc.groups[ui.sel], x = sc.frames[ui.ci].g.find((y) => y.g === ui.sel);
  if (!x) { box.hidden = true; return frameScene(); }
  box.hidden = false;
  const chip = $("#c-chip"); chip.textContent = SHORT[x.shown]; chip.style.background = CSS(x.shown); chip.style.color = "#04121a";
  $("#c-title").textContent = `Silent group #${g.index}`;
  const silentNow = g.meters.filter((i) => sc.frames[ui.ci].m[i] !== 0).length;
  $("#c-sub").textContent = `${g.n} meter${g.n > 1 ? "s" : ""} stopped reporting at ${g.onset} · ${silentNow} still silent now`;
  let h = "";
  const decided = x.status === "decided";
  if (g.withheld) h += decided  // the console's words (ui/panels/detail.py): no figure of the evidence, whatever the lead
    ? `<div class="authority unc"><b>No cause given</b>The route withholds the verdict for this group.</div>`
    : `<div class="authority unc"><b>No figure of the evidence</b>The transformer meter cannot serve as the witness for this group: no figure of the evidence is shown.</div>`;
  else {
    const li = decided ? g.decided_lead : x.lead, L = g.leads[li];
    if (!decided) h += `<div class="forming">Evidence forming: the detector waits for more intervals before it calls a cause.</div>`;
    if (L) h += gauge(L, sc.band);
  }
  if (decided) {
    const due = g.recheck_due ? ` Re-check at ${esc(g.recheck_due)}.` : "";
    if (x.shown === "OUTAGE") h += `<div class="authority out"><b>Waits for a person</b>SHAHID never dispatches a crew. ${esc(g.action)}</div>`;
    else if (x.shown === "COMMS_FAILURE") h += `<div class="authority com"><b>Provisional${g.handled_by === "AUTOMATED" ? ", handled automatically" : ""}</b>${esc(g.action)}${due}</div>`;
    else h += `<div class="authority unc"><b>${g.handled_by === "WATCH" ? "Watched" : "A person decides"}</b>${esc(g.action)}${due}</div>`;
  }
  const exp = decided ? `<div class="cap">From the verdict record, a template (no generated text).</div><div class="ex-text units">${sentences(esc(g.explanation))}</div>` : `<div class="cap">The explanation is issued when the verdict is final.</div>`;
  const parts = [["ev", "Evidence and route", h], ["ex", "Explanation", exp]];
  $("#c-body").innerHTML = `<div class="parts" role="tablist">${parts.map(([k, t]) => `<button role="tab" aria-selected="${k === ui.part}" class="part${k === ui.part ? " on" : ""}" data-part="${k}">${t}</button>`).join("")}</div>`
    + parts.map(([k, , b]) => `<div class="pane"${k === ui.part ? "" : " hidden"}><div class="fit" data-fit="case:${k}${ui.sel}">${b}</div></div>`).join("");
  fitAll(box); frameScene();
}
$("#c-body").addEventListener("click", (e) => { const b = e.target.closest("[data-part]"); if (b) { ui.part = b.dataset.part; renderCase(); } });
$("#left").addEventListener("click", (e) => {
  const b = e.target.closest("[data-left]"); if (!b) return;
  for (const x of $("#left").querySelectorAll("[data-left]")) { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); $(`#left-${x.dataset.left}`).hidden = x !== b; }
  fitAll($("#left"));
});
// the picture is centred on the part of the window that the panels leave free
function frameScene() {
  const shut = document.body.classList.contains("intro") || view.flow, k = view.k, box = $("#case");
  stage.frameTo(shut ? 0 : (ui.present ? 80 : 396) * k, shut || box.hidden ? 0 : (ui.present ? 480 : 404) * k, shut ? 0 : 66 * k, shut ? 0 : 92 * k);
}
addEventListener("resize", () => { if (ui.sc) { renderCase(); fitAll($("#left")); } });

// ---------------------------------------------------------------- timeline
const tl = $("#timeline"), tctx = tl.getContext("2d");
function drawTimeline() {
  const dpr = Math.min(devicePixelRatio, 2) * view.k, w = tl.clientWidth, h = tl.clientHeight;
  const pw = Math.round(w * dpr), ph = Math.round(h * dpr); if (tl.width !== pw || tl.height !== ph) { tl.width = pw; tl.height = ph; }
  const g = tctx; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
  if (!ui.sc) return;
  const top = 6, bot = h - 16, X = (i) => (w * i) / 96, Y = (v) => bot - (bot - top) * (v / ui.maxTx);
  g.font = "10px " + getComputedStyle(document.body).fontFamily; g.fillStyle = "#93a1c2"; g.strokeStyle = "rgba(140,165,215,.12)";
  for (let k = 0; k <= 8; k++) { const xx = X(k * 12); g.beginPath(); g.moveTo(xx, top); g.lineTo(xx, bot); g.stroke(); g.fillText(hhmm(k * 12), Math.min(xx + 3, w - 30), h - 3); }
  const line = (key, col, wdt) => {
    g.beginPath(); g.strokeStyle = col; g.lineWidth = wdt;
    ui.sc.trace.forEach((t, i) => { if (i >= ui.ci) return; const v = t[key] ?? 0; i ? g.lineTo(X(i + 0.5), Y(v)) : g.moveTo(X(i + 0.5), Y(v)); });
    g.stroke();
  };
  g.shadowColor = "rgba(140,170,230,.8)"; g.shadowBlur = 6;
  line("tx", "#eae6ff", 2); g.shadowBlur = 0; line("rep", "rgba(139,156,255,.9)", 1.4);
  const f = ui.sc.frames[ui.ci];
  for (const x of f.g) {
    const gg = ui.sc.groups[x.g], xx = X(gg.onset_i), r = gg.n >= 2 ? 6 : 3.5;
    g.fillStyle = CSS(x.shown); g.beginPath(); g.moveTo(xx, top + 1); g.lineTo(xx - r, top + 1 + r * 1.6); g.lineTo(xx + r, top + 1 + r * 1.6); g.closePath(); g.fill();
  }
  const told = new Map();  // what a visitor injected: a white bar along the foot, from start to end, with one label per start
  for (const [a, n, what] of inject ? inject.events() : []) { g.fillStyle = "rgba(255,255,255,.85)"; g.fillRect(X(a), bot - 3, X(a + n) - X(a), 3); told.set(a, [...(told.get(a) || []), what]); }
  for (const [a, what] of told) {
    const s = what.length > 2 ? `${what.length} events` : what.join(" + "), tw = g.measureText(s).width, x0 = Math.min(X(a), w - tw - 6);
    g.fillStyle = "rgba(8,16,36,.8)"; g.fillRect(x0, bot - 17, tw + 6, 13); g.fillStyle = "#fff"; g.fillText(s, x0 + 3, bot - 7);
  }
  g.shadowColor = "#fff"; g.shadowBlur = 10; g.fillStyle = "#ffffff"; g.fillRect(X(ui.c) - 1, top - 4, 2, bot - top + 8); g.shadowBlur = 0;
  g.fillStyle = "rgba(8,16,36,.8)"; g.fillRect(w - 156, top, 156, 14);
  g.fillStyle = "#eae6ff"; g.fillText("transformer", w - 150, top + 10); g.fillStyle = "#8b9cff"; g.fillText("reporting meters", w - 88, top + 10);
}
let drag = false;
const scrub = (e) => { const r = tl.getBoundingClientRect(); ui.playing = false; syncPlay(); setCursor(Math.round(((e.clientX - r.left) / r.width) * 96)); };
tl.onpointerdown = (e) => { drag = true; tl.setPointerCapture(e.pointerId); scrub(e); };
tl.onpointermove = (e) => drag && scrub(e);
tl.onpointerup = () => (drag = false);

// ---------------------------------------------------------------- transport and toggles
const syncPlay = () => ($("#play").innerHTML = ui.playing ? "&#x275A;&#x275A;" : "&#x25B6;");
$("#play").onclick = () => { if (ui.c >= 96) setCursor(0); ui.playing = !ui.playing; syncPlay(); };
$("#step").onclick = () => { ui.playing = false; syncPlay(); setCursor(ui.ci + 1); };
$("#next").onclick = () => { ui.playing = false; syncPlay(); const n = ui.events.find((e) => e > ui.ci); if (n != null) { for (let k = ui.ci + 1; k <= n; k++) setCursor(k); } };
$("#speed").onchange = (e) => (ui.speed = +e.target.value);
const tog = (id, key, cls) => { const b = $(id); b.onclick = () => { ui[key] = !ui[key]; b.classList.toggle("on", ui[key]); if (cls) document.body.classList.toggle(cls, ui[key]); renderCase(); }; };
tog("#follow", "follow"); tog("#present", "present", "present");
$("#overview").onclick = () => stage.overview(1);
addEventListener("keydown", (e) => {
  if (e.target.tagName === "SELECT" || e.target.tagName === "INPUT") return;
  const k = e.key.toLowerCase();
  if (k === " ") { e.preventDefault(); $("#play").click(); }
  else if (k === "arrowright") $("#step").click();
  else if (k === "arrowleft") { ui.playing = false; syncPlay(); setCursor(ui.ci - 1); }
  else if (k === "n") $("#next").click();
  else if (k === "f") $("#follow").click();
  else if (k === "p") $("#present").click();
  else if (k === "o") $("#overview").click();
  else if (k === "i") $("#inject-open").click();
});

// hover a house: its meter; click: its silent group, if it has one now
const tip = $("#tip");
$("#gl").addEventListener("pointermove", (e) => {
  const i = ui.sc ? stage.pick(e.clientX, e.clientY) : null;
  if (i == null) { tip.hidden = true; document.body.style.cursor = ""; return; }
  const m = ui.sc.topo.meters[i], code = ui.sc.codes[ui.sc.frames[ui.ci].m[i]];
  tip.hidden = false; tip.style.left = e.clientX + 14 + "px"; tip.style.top = e.clientY + 14 + "px"; document.body.style.cursor = "pointer";
  tip.innerHTML = `<b>${esc(m.id)}</b> · feeder ${m.feeder} · concentrator ${m.conc}${m.pv > 0 ? ` · PV ${m.pv} kW` : ""}<br>` +
    (code === "REPORTING" ? "reporting" : `<span style="color:${CSS(code)}">silent · ${SHORT[code]}</span>`);
});
$("#gl").addEventListener("click", (e) => {
  const i = stage.pick(e.clientX, e.clientY); if (i == null || inject.house(i)) return;
  const f = ui.sc.frames[ui.ci], hit = [...f.g].reverse().find((x) => ui.sc.groups[x.g].meters.includes(i));
  if (hit) select(hit.g, true);
});

// ---------------------------------------------------------------- the opening film (src/film.js), skippable
// A link or a reload that names a page (#queues) opens that page: no film and no landing page over it.
const DEEP = /^#(?!network$)./.test(location.hash);
const FILM_ON = !(DEEP || Q.has("inject") || Q.has("t") || Q.has("auto") || Q.has("nofilm") || Q.has("lite") || REDUCED);
let film = null, filmCap = null, voice = null, held = false, captions = CAPTIONS;
if (FILM_ON) {
  const rec = Q.has("film") ? null : Voice.recorded;
  if (rec) voice = new Voice();
  film = new Film(stage.renderer, Q.has("film") ? +Q.get("film") : null, $("#hud"),
    rec && pacing(rec.lines, [...CAPTIONS.map((c) => c[0]), TITLE_AT], FILM_LENGTH));
  if (rec) captions = heldCaptions(CAPTIONS, rec.lines, film.pace, TITLE_AT);
  film.warm(stage);  // the clock starts at the first frame after this
  document.body.classList.add("film"); $("#film").hidden = false;
  $("#film-skip").onclick = () => { if (film) film.skip = true; };
  const sound = $("#film-sound"), begin = $("#film-begin");
  const release = () => { if (held) { held = false; begin.hidden = true; voice.ctx.resume(); } };
  const toggle = () => { if (!voice) return; const on = voice.toggle(); sound.textContent = on ? "Sound on" : "Sound off"; sound.setAttribute("aria-pressed", on); };
  if (voice) {  // wait for the first click when the browser asks for one; the film and its sound then start together
    held = true; sound.hidden = false; sound.onclick = toggle; $("#film-play").onclick = release;
    voice.ready.catch((e) => { console.warn("the voice-over cannot be decoded; the film plays silent", e); held = false; voice = null; begin.hidden = sound.hidden = true; });
    setTimeout(() => { if (held && voice.allowed) release(); else if (held) { begin.hidden = false; $("#film-play").focus(); } }, 250);
  }
  addEventListener("keydown", (e) => {  // while the film plays, keys only skip it or switch its sound: they never reach the replay underneath
    if (!film || e.key === "Tab") return;
    if (held && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); e.stopImmediatePropagation(); if (document.activeElement === $("#film-skip")) film.skip = true; else release(); return; }
    e.preventDefault(); e.stopImmediatePropagation();
    if (e.key === "m" || e.key === "M" || ((e.key === "Enter" || e.key === " ") && document.activeElement === sound)) return toggle();
    if (["Escape", "Enter", " ", "s", "S", "ArrowRight"].includes(e.key)) film.skip = true;
  }, true);
}
function filmFrame(now) {
  if (!film.ready || held || (voice && !voice.buffer)) { if (film.skip) endFilm(true); return; }
  if (voice && film.start == null) voice.play();
  const t = film.time(now), cs = captionState(t, captions), cap = $("#film-cap");
  if (cs.cap !== filmCap) { filmCap = cs.cap; cap.innerHTML = cs.cap || ""; }
  cap.style.opacity = cs.capA; cap.style.filter = `blur(${(1 - cs.capA) * 8}px)`; cap.style.translate = `0 ${(1 - cs.capA) * 12}px`;
  const ti = $("#film-title"); ti.style.opacity = cs.title; ti.style.setProperty("--sp", `${0.12 + 0.2 * Math.min(1, Math.max(0, (t - TITLE_AT) / 1.2))}em`);
  ti.style.filter = `blur(${(1 - cs.title) * 10}px)`;
  const fr = Math.floor(t * 24), fm = $("#film");  // the grain moves on a 24 fps step; the bars close at the title
  fm.style.setProperty("--bars", cs.bars.toFixed(3));
  $("#film-grain").style.backgroundPosition = `${(fr * 137) % 256}px ${(fr * 251) % 256}px`;
  $("#film-bar i").style.width = `${Math.min(100, (100 * t) / FILM_LENGTH)}%`;
  film.at(t);
  if (film.skip || (film.freeze == null && t >= FILM_LENGTH)) endFilm(film.skip);
}
function endFilm(fast) {  // right after a film frame: keep it on a 2D canvas and dissolve it into the landing page
  const fade = $("#film-fade"), g = fade.getContext("2d");
  fade.width = innerWidth; fade.height = innerHeight; g.drawImage(stage.renderer.domElement, 0, 0, innerWidth, innerHeight); fade.hidden = false;
  film.dispose(); film = null; if (voice) voice.stop(fast);
  stage.setRatio(stage.pixelRatio); stage.renderer.shadowMap.autoUpdate = false; stage.renderer.shadowMap.needsUpdate = true;
  document.body.classList.remove("film"); $("#film").classList.add("out");
  requestAnimationFrame(() => { fade.style.transition = `opacity ${fast ? 0.5 : 0.9}s ease`; fade.style.opacity = 0; });
  setTimeout(() => { fade.remove(); $("#film").remove(); }, 1300);
}

// ---------------------------------------------------------------- loop
let last = performance.now();
let slow = 0; const pace = [];  // the last frame times: a machine that keeps dropping frames draws the 3D picture with fewer pixels; text stays sharp
function keepPace(ms) {
  if (ms > 250 || stage.pixelRatio <= 0.75) return void (pace.length = 0);  // a hidden tab, or nothing left to give
  if (pace.push(ms) < 120) return;
  const s = pace.splice(0).sort((a, b) => a - b), late = s.filter((x) => x > 1.5 * s[12]).length;  // against this screen's own rate
  slow = late > 10 || s[60] > 25 ? slow + 1 : 0;
  if (slow === 2) slow = 0, stage.setRatio(Math.max(0.75, stage.pixelRatio * 0.85));
}
function loop(now) {
  if (!film) keepPace(now - last);
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (film) { filmFrame(now); requestAnimationFrame(loop); return; }
  if (ui.playing) {
    const before = ui.ci; ui.c = Math.min(96, ui.c + dt / ui.speed);
    if (Math.floor(ui.c) !== before) setCursor(ui.c); else drawTimeline();
    if (ui.c >= 96) { ui.playing = false; syncPlay(); }
  }
  stage.frame(dt, ui.playing);
  requestAnimationFrame(loop);
}
addEventListener("resize", drawTimeline);

// ---------------------------------------------------------------- probe (stage/check_ui.py reads the page through it)
const probe = window.__probe = {
  captions: [], HUE, ui, stage,
  seek(c) { ui.playing = false; syncPlay(); ui.sel = null; ui.ci = -1; setCursor(c); },
  step(c) { ui.playing = false; setCursor(c); },
  load(name) { load(name, false); },
  select(g) { select(g, false); },
  deselect() { ui.sel = null; apply(false); },
  filmAt(t) { if (!film || !film.ready || film.freeze == null) return false; film.freeze = t; filmFrame(performance.now()); return true; },  // a frozen film only (?film=)
  snapshot() {
    const txt = (s) => { const e = document.querySelector(s); return e ? e.textContent : null; };
    const labels = [...stage.groupLabels.values()].filter((o) => o.visible).map((o) => o.element.textContent).sort();
    const box = $("#case"), card = box.hidden ? null : {
      chip: txt("#c-chip"), title: txt("#c-title"), sub: txt("#c-sub"), forming: !!box.querySelector(".forming"),
      auth: [...box.querySelectorAll(".authority")].map((b) => [b.querySelector("b").textContent, b.textContent.slice(b.querySelector("b").textContent.length)]),
      explanation: txt("#case .ex-text"), R: txt("#case .g-R"), M: txt("#case .g-M"), p: txt("#case .g-p"),
    };
    return { ci: ui.ci, time: txt("#time"), k: ["#k-rep", "#k-out", "#k-unc", "#k-com"].map(txt), labels, card,
      meters: stage.houses.map((_, i) => stage.drawnColor(i)), sel: ui.sel };
  },
};

// ---------------------------------------------------------------- the console's pages (src/pages.js) and the icon rail
const seek = (c) => { ui.playing = false; syncPlay(); ui.sel = null; ui.ci = -1; setCursor(c); };
pages = initPages({ ui, PROJECT, SCENARIOS, esc, hhmm, SHORT, load: (n) => load(n, false), seek, select: (gi, fly) => select(gi, fly) });
ui.pick = (gi) => { if (ui.sc.frames[ui.ci].g.some((x) => x.g === gi)) { pages.show("network"); select(gi, true); } };
inject = initInject({ ui, SCENARIOS, esc, hhmm, stage, load: (n) => load(n, false), pause: () => { ui.playing = false; syncPlay(); pages.show("network"); },
  network: () => pages.show("network"),
  clear: () => { ui.playing = false; syncPlay(); ui.sel = null; renderCase(); if (!view.flow) stage.overview(1.2); },
  start: (c) => { pages.show("network"); ui.sel = null; ui.ci = -1; setCursor(c); if (!view.flow) stage.overview(1.2); ui.playing = true; syncPlay(); } });
probe.inject = inject; probe.SCENARIOS = SCENARIOS;
function onScene() { return !pages || pages.tab === "network"; }
probe.pages = pages; probe.PROJECT = PROJECT;

// ---------------------------------------------------------------- start
document.body.classList.add("intro");
const first = new URLSearchParams(location.search).get("s") || "showcase";
load(SCENARIOS[first] ? first : Object.keys(SCENARIOS)[0], false);
stage.opening();
$("#mega").innerHTML = [..."SHAHID"].map((ch, i) => `<span style="--i:${i}">${ch}</span>`).join("");
$("#go").onclick = () => {
  if (!document.body.classList.contains("intro")) return;  // pressed twice
  const dur = REDUCED ? 0.8 : 3.4;
  $("#intro").classList.add("leave"); setTimeout(() => $("#intro").remove(), 1400);
  document.body.classList.add("entering"); setTimeout(() => document.body.classList.remove("entering"), 2600);
  document.body.classList.remove("intro"); fitAll($("#left")); frameScene(); stage.enter(dur);
  setTimeout(() => { if (!ui.hold) { ui.playing = true; syncPlay(); } }, dur * 1000 + 200);
};
const t0 = Q.get("t");
if (t0) { ui.hold = true; $("#go").click(); for (let k = 1; k <= +t0; k++) setCursor(k); }
else if (DEEP) { ui.hold = true; $("#go").click(); if (!Q.has("s")) setCursor(ui.sc.default_cursor); }
else if (Q.has("auto")) $("#go").click();
else if (Q.has("inject")) { ui.hold = true; $("#go").click(); inject.show(true); }  // straight to the injection panel
pages.show(location.hash.slice(1) || "network");
requestAnimationFrame(loop);
