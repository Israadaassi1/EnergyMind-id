// The talk: which slide, which step, and the pace. One thing happens at a time:
// the old text leaves -> the camera moves alone -> it stops -> the headline -> the rest -> details on your click.
import { Scene3D } from "./scene.js";
const $ = (s) => document.querySelector(s), slides = [...document.querySelectorAll(".slide")], calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PACE = { leave: 450, still: 1300, move: 3000, settle: .9 };   // ms; `still` = same place, `move` = another place; the text returns at `settle` of the move
const lite = /[?&]lite/.test(location.search), S = new Scene3D($("#gl"), $("#labels"), { lite, calm });
let at = 0, step = 0, busy = false, timers = [], hurry = null;

// What stands in the scene at each slide and step. Tank and column heights are to scale within a figure.
const KWH = 6.4 / 4.65, eye = () => S.eye.position.clone().setY(9.1);
const rest = () => { S.mark(0, "normal"); S.show({}); S.hush(); };
const show = [
  () => { S.mark(0, "normal"); S.show({ horizon: 1 }); S.hush(["tr"]); S.label("tr", "Transformer meter", eye); },
  () => { S.mark(36, "silent"); S.show({}); S.hush(); },
  (s) => {
    S.mark(s ? 22 : 36, s ? "lost" : "outage"); S.show({ tanks: s ? [2.64 * KWH, 2.58 * KWH] : [4.65 * KWH, .04] }); S.hush(["m", "r"]);
    S.label("m", s ? "<b>2.64 kWh</b>M, their solar export" : "<b>4.65 kWh</b>M, normal use", S.top(S.tM, 1)); S.label("r", s ? "<b>2.58 kWh</b>R, still seen" : "<b>&asymp; 0 kWh</b>R, still seen", S.top(S.tR, 1), s ? "lost" : "out");
  },
  rest, rest, rest,
  (s) => {
    S.mark(s ? 48 : 1, s ? "shed" : "silent"); S.show({ dark: s }); S.hush([s ? "up" : "one"]);
    if (s) S.label("up", "<b>1 upstream item</b>&rarr; a person", eye, "unsure"); else S.label("one", "<b>1 home silent</b>&rarr; watched 1 h", S.houses[0].at.clone().setY(8.4), "unsure");
  },
  (s) => {
    S.mark(0, "normal"); S.show({ chart: s ? 2 : 1 }); S.hush(s ? ["a0", "a1", "a2", "b0", "b1", "b2"] : ["a0", "a1", "a2"]);
    S.pairs.forEach(([a, b], i) => { S.label("a" + i, `<b>${["24.8%", "9.2%", "5.4%"][i]}</b>${["Theft", "Wrong map", "Mid-interval"][i]}`, S.top(a, .4), "num"); if (s) S.label("b" + i, `<b>${["1.1%", "1.0%", "1.1%"][i]}</b>`, S.top(b, .4), "num"); });
  },
  () => { S.mark(0, "normal"); S.show({ nodes: 1 }); S.hush(["n0", "n1", "n2", "n3"]);
    S.label("n0", "Readings stay here", eye); S.label("n1", "Signed bulletins:<br>shape parameters only", S.nodeAt[1].clone().add({ x: -22, y: 4, z: 6 })); S.label("n2", "<b>Coordinator</b>median of accepted bulletins", S.hub.clone().setY(14).setX(4.5)); S.label("n3", "<b>rejected</b>meter ID in bulletin", S.stopAt.clone().add({ x: 13, y: 6.5, z: 0 }), "out"); },
  () => { S.mark(0, "normal"); S.show({ pins: 1 }); S.hush(); },
  () => { S.mark(0, "normal"); S.show({ horizon: 1 }); S.hush(); },
  rest, rest, rest, rest, rest,
];

const parts = [...new Set(slides.map((s) => s.dataset.part).filter(Boolean))];
$("#chapters").innerHTML = parts.map((p) => `<span>${p}</span>`).join("");
const main = slides.findIndex((s) => s.dataset.last) + 1;          // the talk ends here; the backup slides come after it
const steps = (i) => +(slides[i].dataset.steps || 0);

function chrome() {
  const s = slides[at], here = s.dataset.part ? parts.indexOf(s.dataset.part) : at ? 99 : -1;
  [...$("#chapters").children].forEach((c, i) => { c.className = i === here ? "on" : i < here ? "past" : ""; });
  $("#num").textContent = at < main ? `${at + 1} / ${main}` : `Backup ${at - main + 1} / ${slides.length - main}`; $("#bar i").style.width = `${Math.min(1, (at + step / (steps(at) + 1)) / (main - 1)) * 100}%`;
  $("#notes").innerHTML = s.dataset.notes.replace(/\[Click\]/g, "<b>[Click]</b>"); history.replaceState(null, "", "#s" + (at + 1));
}
function reveal() {                                                  // the details of this step, and the scene that goes with them
  const s = slides[at]; s.dataset.step = step;
  s.querySelectorAll("[data-s]").forEach((e) => e.classList.toggle("show", step >= +e.dataset.s));
  s.querySelectorAll("[data-only]").forEach((e) => e.classList.toggle("show", step === +e.dataset.only));
  const c = s.dataset["clock" + step] || s.dataset.clock; $("#clock").classList.toggle("on", !!c); if (c) $("#clock b").textContent = c;
  show[at](step); chrome();
}
const later = (f, ms) => timers.push(setTimeout(f, ms)), stop = () => { timers.forEach(clearTimeout); timers = []; };
const shade = (s) => ["dim", "full"].forEach((c, k) => document.body.classList.toggle(["dim", "wide"][k], s.classList.contains(c)));
function go(i, toStep = 0) {
  i = Math.max(0, Math.min(slides.length - 1, i)); if (i === at && !hurry) return;
  const old = slides[at], s = slides[i], ms = calm ? 0 : old.dataset.place !== s.dataset.place ? PACE.move : PACE.still;
  stop(); busy = true; at = i; step = toStep;
  slides.forEach((x) => x.classList.remove("in")); S.hush(); S.show({}); if (i !== 1 && i !== 2) S.mark(0, "normal", true);   // the street settles while the old text leaves, not after the new one comes
  $("#clock").classList.remove("on"); chrome();
  const dim = () => shade(s);
  const arrive = () => { stop(); hurry = null; dim(); slides.forEach((x) => x.classList.toggle("on", x === s)); s.querySelectorAll(".show").forEach((e) => e.classList.remove("show")); s.dataset.step = 0;
    void s.offsetWidth; s.classList.add("in"); reveal(); later(() => { busy = false; }, 250); };
  hurry = () => { stop(); S.glide(s.dataset.place, +s.dataset.near, .5); later(arrive, 350); };   // a second press: get there quickly
  later(() => { dim(); S.glide(s.dataset.place, +s.dataset.near, ms / 1000); }, PACE.leave * .7);
  later(arrive, PACE.leave + ms * PACE.settle);
}
function next() { if (busy) return hurry && hurry(); if (step < steps(at)) { step++; reveal(); } else if (at < slides.length - 1) go(at + 1); }
function prev() { if (busy) return hurry && hurry(); if (step > 0) { step--; reveal(); } else if (at > 0) go(at - 1, steps(at - 1)); }

let auto = null;
function play(on) {
  clearTimeout(auto); auto = null; $("#auto").textContent = on ? "Auto-play. P stops it" : ""; if (!on) return;
  const tick = () => { auto = setTimeout(() => { if (at >= main - 1 && step >= steps(at)) return play(false); next(); tick(); }, slides[at].dataset.sec * 1000 / (steps(at) + 1)); }; tick();
}
addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey) return; const k = e.key.length === 1 ? e.key.toLowerCase() : e.key;
  if (["ArrowRight", "PageDown", "ArrowDown", " ", "Enter"].includes(k)) { e.preventDefault(); if (!e.repeat) next(); }
  else if (["ArrowLeft", "PageUp", "ArrowUp", "Backspace"].includes(k)) { e.preventDefault(); if (!e.repeat) prev(); }
  else if (k === "Home") go(0); else if (k === "End") go(main); else if (k === "n") $("#notes").hidden = !$("#notes").hidden; else if (k === "p") play(!auto);
  else if (k === "l") location.href = location.href.replace(/[?#].*/, "") + (lite ? "" : "?lite") + "#s" + (at + 1);
  else if (k === "f") (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {});
  $("#hint").style.opacity = 0;
});
$("#next").onclick = (e) => { e.currentTarget.blur(); next(); }; $("#prev").onclick = (e) => { e.currentTarget.blur(); prev(); };
$("#deck").addEventListener("click", (e) => { if (!e.target.closest("a")) next(); }); $("#gl").addEventListener("click", next); $("#scrim").addEventListener("click", next);

let last = performance.now(), slow = 0, seen = 0;
function loop(t) {
  const dt = Math.max(0, Math.min(.1, (t - last) / 1000)); last = t; S.frame(dt); requestAnimationFrame(loop);
  if (!document.hidden && t > 5000) { seen++; if (dt > .034) slow++; if (seen === 120) { if (slow > 60 && S.ratio > .6) { S.ratio *= .85; S.resize(); } seen = slow = 0; } }   // a slow machine: less sharp 3D, the text stays sharp
}
document.fonts.ready.then(() => {
  const m = /^#s(\d+)$/.exec(location.hash); at = m ? Math.min(slides.length, Math.max(1, +m[1])) - 1 : 0; const s = slides[at];
  S.now = S.from = S.to = S.place(s.dataset.place, at ? +s.dataset.near : 1.75); if (!at) S.glide("street", +s.dataset.near, 4.5);
  requestAnimationFrame(loop); document.body.classList.add("ready"); shade(s); chrome(); s.classList.add("on");
  busy = true; setTimeout(() => { s.classList.add("in"); reveal(); busy = false; }, at || calm ? 100 : 2600); setTimeout(() => { $("#hint").style.opacity = 0; }, 12000);
});
window.__deck = { go, next, prev, S, get state() { return { at, step, busy }; } };
