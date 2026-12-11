/* SHAHID web demo, the page. SIMULATED data only. Every verdict, evidence figure, explanation and route shown is copied
 * from a stored replay (see shahid/web_demo.py); the only computations are in core.js and are tested against Python. */
(function () {
  "use strict";
  const errBox = document.getElementById("errors");
  window.addEventListener("error", (e) => { errBox.textContent += "ERR " + e.message + " line " + e.lineno + "\n"; errBox.dataset.err = "1"; });

  const C = window.ShahidCore;
  const D = JSON.parse(document.getElementById("shahid-data").textContent);
  const P = D.params, K = P.K;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (x, d) => (x == null || isNaN(x) ? "n/a" : Number(x).toFixed(d == null ? 2 : d));
  const tip = $("tip");

  // ------------------------------------------------------------------ days
  const DAY_TITLES = {
    feeder_outage_morning: "A feeder loses power at 06:00",
    concentrator_comms: "A data concentrator fails at 14:00",
    calm: "An ordinary day: 1% random data loss",
    feeder_outage: "Known failure: a feeder outage at 10:00",
    both_at_once: "Known failure: an outage and a data failure at once",
    midday_pv: "Hard case: doubled rooftop solar at midday",
    small_group: "A two-meter line loses power",
    showcase: "Constructed day: every queue has work",
    all_paths: "Constructed day: every escalation path once",
  };

  function hydrate(raw, topo, pool) {
    const day = Object.assign({}, raw, topo || {});
    const groups = pool ? raw.groups.map((i) => pool[i]) : raw.groups;
    day.trace = raw.trace.map((r) => ({ interval_start: r[0], transformer_kwh: r[1], reporting_meters_kwh: r[2], gap_kwh: r[3], n_reporting: r[4] }));
    day.arrival = raw.arrival.map((row, t) => Array.from(row, (ch) => (ch === "-" ? -1 : t + ch.charCodeAt(0) - 65)));
    day.groups = groups.map((g, i) => Object.assign({ index: i }, g));
    day.groups.forEach((g) => { g.times = C.groupTimes(day, g, K); });
    day.midx = {};
    day.meter_id.forEach((m, i) => { day.midx[m] = i; });
    day.byMeter = day.meter_id.map(() => []);
    day.groups.forEach((g) => g.meters.forEach((m) => { if (day.midx[m] !== undefined) day.byMeter[day.midx[m]].push(g); }));
    day._lags = {};
    return day;
  }

  function lagsAt(day, c) {
    if (!day._lags[c]) day._lags[c] = day.meter_id.map((_, m) => C.meterLag(day.arrival, c, m));
    return day._lags[c];
  }

  function kindOf(g) {
    const e = g.escalation || {};
    if (e.verdict_withheld) return "withheld";
    if (g.verdict === "OUTAGE") return "outage";
    if (g.verdict === "COMMS_FAILURE") return "comms";
    return "uncertain";
  }

  function titleOf(g) {
    const e = g.escalation || {}, k = kindOf(g);
    if (k === "withheld") return e.rule === "U-upstream" ? "Upstream: the transformer went silent too" : "Verdict withheld: witness not trusted";
    if (k === "outage") return "Power lost";
    if (k === "comms") return e.fits_neither ? "Only data lost? The balance fits neither cause" : "Only data lost";
    return e.queue === "integrity" ? "Integrity question: a person decides" : "Can't tell: a person decides";
  }

  const BADGE = { outage: "Power lost", comms: "Only data lost", uncertain: "Not sure", withheld: "Withheld", forming: "Evidence forming" };

  function whoActs(g) {
    const e = g.escalation || {};
    const head = e.handled_by === "AUTOMATED"
      ? "<b>Held, not closed:</b> a provisional verdict, re-checked automatically against the meters' stored readings; it goes to a person if they do not arrive."
      : e.handled_by === "WATCH"
        ? "<b>Watched:</b> a small silence; SHAHID waits for the meters' late readings before anyone is alerted."
        : "<b>A person decides.</b> SHAHID only prepares the case.";
    return '<div class="who">' + head + (e.action ? "<br>" + esc(e.action) : "") +
      (e.reason ? '<br><span class="note">Route ' + esc(e.rule) + ": " + esc(e.reason) + "</span>" : '<br><span class="note">Route ' + esc(e.rule) + "</span>") + "</div>";
  }

  // ------------------------------------------------------------------ network drawing
  function layout(day) {
    if (day._layout) return day._layout;
    const feeders = Array.from(new Set(day.feeder)).sort((a, b) => (a < 0) - (b < 0) || a - b);
    const rows = feeders.map((f) => ({ f: f, meters: day.feeder.map((x, i) => (x === f ? i : -1)).filter((i) => i >= 0) }));
    const W = 680, top = 22, rowH = 42, x0 = 96;
    const pos = {};
    rows.forEach((r, i) => {
      const y = top + i * rowH + 18;
      const gap = Math.min(15.5, (W - x0 - 18) / Math.max(1, r.meters.length));
      r.y = y; r.x1 = x0 + gap * r.meters.length;
      r.meters.forEach((m, j) => { pos[m] = { x: x0 + 10 + j * gap, y: y }; });
    });
    day._layout = { rows: rows, pos: pos, W: W, H: top + rows.length * rowH + 10 };
    return day._layout;
  }

  const COLOR = { ok: "#3cba7a", late: "#f2c641", silent: "#59636f", outage: "#ef5b5b", comms: "#4f9cf0", uncertain: "#b08cf0", withheld: "#8d98a6", forming: "#f2c641" };

  function meterState(day, m, c, lag) {
    if (lag === 0) return { key: "ok", text: "reporting" };
    let g = null;
    for (const x of day.byMeter[m]) if (x.times.onset <= c && C.groupStatus(day, x, c, K) !== "hidden") g = x;
    if (g && lag >= 1) {
      const st = C.groupStatus(day, g, c, K);
      if (st === "decided") return { key: kindOf(g), text: "silent; group #" + g.index + ": " + BADGE[kindOf(g)], g: g };
      return { key: "forming", text: "silent; group #" + g.index + ": evidence forming", g: g };
    }
    return lag === 1 ? { key: "late", text: "reading late" } : { key: "silent", text: "silent " + lag + " intervals" };
  }

  // ------------------------------------------------------------------ the city map (canvas)
  // Data on the map, from the stored replay: each home's reporting state at the replay time (arrival times), SHAHID's
  // verdict for its silent group (the halo), the transformer reading. In "Break the grid" also the event the visitor
  // injected (reality): the cut street loses power and goes dark; a failed concentrator shows a cross. Decoration only:
  // streets, blocks, parks, cars, day and night, the moving dots of power and data.
  const CW = 980, CH = 560;
  const rng = (seed) => { let s = seed >>> 0; return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296); };

  function cityLayout(day) {
    if (day._city) return day._city;
    const feeders = Array.from(new Set(day.feeder)).sort((a, b) => (a < 0) - (b < 0) || a - b);
    const trunkX = 128, sub = { x: 58, y: CH / 2 };
    const rowY = (i) => 66 + i * ((CH - 132) / Math.max(1, feeders.length - 1));
    const homes = new Array(day.meter_id.length), streets = [];
    feeders.forEach((f, i) => {
      const ms = day.feeder.map((x, m) => (x === f ? m : -1)).filter((m) => m >= 0);
      const y = rowY(i), perSide = Math.ceil(ms.length / 2), gap = Math.min(44, (CW - trunkX - 90) / Math.max(1, perSide));
      ms.forEach((m, j) => { homes[m] = { m: m, x: trunkX + 36 + Math.floor(j / 2) * gap, y: y + (j % 2 ? 18 : -18), f: f }; });
      streets.push({ f: f, y: y, x0: trunkX, x1: Math.max(trunkX + 36 + (perSide - 1) * gap + 30, trunkX + 120), n: ms.length });
    });
    const masts = {}, members = {};
    day.concentrator_id.forEach((c, m) => { if (homes[m]) (members[c] = members[c] || []).push(homes[m]); });
    Object.keys(members).forEach((c) => {
      const hs = members[c], x = hs.reduce((a, h) => a + h.x, 0) / hs.length, y = hs.reduce((a, h) => a + h.y, 0) / hs.length;
      const st = streets.reduce((b, s) => (Math.abs(s.y - y) < Math.abs(b.y - y) ? s : b), streets[0]);
      masts[c] = { x: Math.max(trunkX + 150, Math.min(CW - 120, x + 6)), y: st.y + (st.y < CH - 60 ? 43 : -43), c: +c };
    });
    const head = { x: 60, y: 86 };
    // static backdrop: ground, blocks, parks, other buildings, roads (drawn once per day)
    const bg = document.createElement("canvas"); bg.width = CW; bg.height = CH;
    const g = bg.getContext("2d"), r = rng(7);
    g.fillStyle = "#151b22"; g.fillRect(0, 0, CW, CH);
    g.fillStyle = "#1b222b";
    for (let i = 0; i <= streets.length; i++) {
      const y0 = i ? streets[i - 1].y + 8 : 26, y1 = i < streets.length ? streets[i].y - 8 : CH - 26;
      if (y1 - y0 > 6) g.fillRect(trunkX + 8, y0, CW - trunkX - 34, y1 - y0);
    }
    streets.forEach((s, i) => {  // beyond each street's last home: a park on short streets, other buildings on long ones
      const x0 = s.x1 + 26, w = CW - 26 - x0;
      if (w < 60) return;
      const top = s.y - 34, h = 68;
      if (i % 2) {
        g.fillStyle = "#16241b"; g.fillRect(x0, top + 4, w, h - 8);
        for (let k = 0; k < w / 9; k++) { g.fillStyle = r() < .5 ? "#1f3a28" : "#24452f"; g.beginPath(); g.arc(x0 + 6 + r() * (w - 12), top + 10 + r() * (h - 20), 3 + r() * 4, 0, 7); g.fill(); }
      } else {
        for (let x = x0; x < x0 + w - 18; x += 22 + r() * 16) {
          const bw = 16 + r() * 20, bh = 18 + r() * 14;
          g.fillStyle = "#2a3441"; g.fillRect(x, s.y - 8 - bh - r() * 6, bw, bh);
          g.fillStyle = "#25303c"; g.fillRect(x + 2, s.y + 10 + r() * 6, bw - 4, bh - 4);
        }
      }
    });
    const road = (x0, y0, x1, y1, w) => { g.strokeStyle = "#252d38"; g.lineWidth = w; g.lineCap = "round"; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
      g.strokeStyle = "rgba(160,170,185,.18)"; g.lineWidth = 1; g.setLineDash([7, 9]); g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.setLineDash([]); };
    road(14, 18, CW - 14, 18, 12); road(14, CH - 18, CW - 14, CH - 18, 12); road(CW - 14, 18, CW - 14, CH - 18, 12);
    road(trunkX, 18, trunkX, CH - 18, 12);
    streets.forEach((s) => road(s.x0, s.y, s.x1, s.y, 13));
    g.fillStyle = "#1d242c"; g.fillRect(sub.x - 42, sub.y - 44, 84, 88);           // substation yard
    g.strokeStyle = "#3b4552"; g.setLineDash([3, 3]); g.strokeRect(sub.x - 42, sub.y - 44, 84, 88); g.setLineDash([]);
    // car routes: both lanes of every street, and the ring road
    const routes = [];
    streets.forEach((s) => { routes.push([[s.x0 + 6, s.y - 3.5], [s.x1, s.y - 3.5]]); routes.push([[s.x1, s.y + 3.5], [s.x0 + 6, s.y + 3.5]]); });
    routes.push([[14, 15], [CW - 14, 15], [CW - 14, CH - 15], [14, CH - 15], [14, 15]]);
    routes.push([[trunkX + 3.5, 18], [trunkX + 3.5, CH - 18]]);
    const cr = rng(11), cars = [];
    for (let i = 0; i < 26; i++) cars.push({ route: routes[Math.floor(cr() * routes.length)], speed: 26 + cr() * 34, phase: cr() * 1000, rank: cr(),
      color: ["#c8cdd4", "#8fa3b8", "#c98a5a", "#6f9c8a", "#b9b07a", "#a4677a"][Math.floor(cr() * 6)] });
    day._city = { homes: homes, streets: streets, masts: masts, head: head, sub: sub, trunkX: trunkX, bg: bg, cars: cars };
    return day._city;
  }

  function along(route, d) {  // point at distance d along a polyline, and its direction
    let lens = 0;
    for (let i = 1; i < route.length; i++) lens += Math.hypot(route[i][0] - route[i - 1][0], route[i][1] - route[i - 1][1]);
    d = ((d % lens) + lens) % lens;
    for (let i = 1; i < route.length; i++) {
      const [x0, y0] = route[i - 1], [x1, y1] = route[i], L = Math.hypot(x1 - x0, y1 - y0);
      if (d <= L) return { x: x0 + (x1 - x0) * d / L, y: y0 + (y1 - y0) * d / L, dx: (x1 - x0) / L, dy: (y1 - y0) / L };
      d -= L;
    }
    return { x: route[0][0], y: route[0][1], dx: 1, dy: 0 };
  }

  const NIGHT = .55, darkness = (h) => (h < 5 ? NIGHT : h < 7 ? NIGHT * (7 - h) / 2 : h < 18 ? 0 : h < 20.5 ? NIGHT * (h - 18) / 2.5 : NIGHT);
  const traffic = (h) => Math.max(.25, Math.exp(-((h - 8) ** 2) / 3), Math.exp(-((h - 17.5) ** 2) / 5), h > 7 && h < 21 ? .55 : 0) * (h < 5 ? .4 : 1);
  const cities = [];

  function City(el) {
    el.innerHTML = '<div class="city"><canvas role="img"></canvas></div><div class="callout" aria-live="polite"></div>';
    const cv = el.querySelector("canvas"), co = el.querySelector(".callout"), dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = CW * dpr; cv.height = CH * dpr;
    const ctx = cv.getContext("2d");
    const self = { el: el, cv: cv, ctx: ctx, co: co, dpr: dpr, st: null };
    const toMap = (ev) => { const b = cv.getBoundingClientRect(); return { x: (ev.clientX - b.left) * CW / b.width, y: (ev.clientY - b.top) * CH / b.height }; };
    const hit = (p) => {
      if (!self.st) return null;
      let best = null, bd = 13;
      self.st.L.homes.forEach((h) => { if (!h) return; const d = Math.hypot(h.x - p.x, h.y - p.y); if (d < bd) { bd = d; best = h; } });
      return best;
    };
    cv.addEventListener("mousemove", (ev) => {
      const h = hit(toMap(ev));
      cv.classList.toggle("hand", !!(h && self.st.state[h.m].g));
      if (!h) { tip.style.display = "none"; return; }
      const s = self.st, m = h.m, day = s.day, st = s.state[m];
      tip.style.display = "block"; tip.style.left = ev.clientX + 12 + "px"; tip.style.top = ev.clientY + 12 + "px";
      tip.innerHTML = "<b>Home " + esc(day.meter_id[m]) + "</b> &middot; feeder " + day.feeder[m] + " &middot; concentrator " + day.concentrator_id[m] +
        (day.pv_kw[m] > 0 ? " &middot; rooftop solar " + fmt(day.pv_kw[m], 1) + " kW" : "") + "<br>Data: " + esc(st.text) +
        (s.powered && !s.powered[m] ? '<br><span style="color:#f6b3b3">No power: the event you caused</span>' : "") + (st.g ? "<br><i>Click for SHAHID's evidence</i>" : "");
    });
    cv.addEventListener("mouseleave", () => { tip.style.display = "none"; });
    cv.addEventListener("click", (ev) => { const h = hit(toMap(ev)); if (h && self.st.state[h.m].g && self.st.onGroup) self.st.onGroup(self.st.state[h.m].g); });
    self.set = (day, c, opts) => {
      const L = cityLayout(day), lags = lagsAt(day, c), hi = new Set(opts.highlight || []);
      const state = day.meter_id.map((_, m) => meterState(day, m, c, lags[m]));
      let powered = null, blocked = null;
      const ev = opts.truth;
      if (ev) {
        const start = Math.round(ev.hour * 4), on = c > start && c <= start + (ev.duration_steps || 4), aff = new Set(C.affectedMeters(day, ev));
        if (ev.type === "outage") powered = day.meter_id.map((_, m) => !(on && aff.has(m)));
        if (ev.type === "comms_failure" && ev.concentrator !== undefined && on) blocked = ev.concentrator;
      }
      const tr = day.trace[Math.max(0, Math.min(95, c - 1))];
      self.st = { day: day, c: c, L: L, state: state, hi: hi, powered: powered, blocked: blocked, onGroup: opts.onGroup,
                  tkwh: tr.transformer_kwh, h: (c + .5) / 4, reporting: tr.n_reporting };
      cv.setAttribute("aria-label", "City map at " + C.clock(c) + ": " + self.st.reporting + " of " + day.meter_id.length + " homes reporting; transformer meter " + fmt(tr.transformer_kwh, 1) + " kWh");
    };
    self.callout = (html, cls, onGo) => {
      if (co._html !== html || co._cls !== cls) { co.className = "callout " + (cls || ""); co.innerHTML = html; co._html = html; co._cls = cls; }
      const b = co.querySelector(".go"); if (b) b.onclick = onGo || null;
    };
    self.draw = (t) => {
      const s = self.st; if (!s) return;
      const L = s.L, x = ctx, dark = darkness(s.h);
      x.setTransform(self.dpr, 0, 0, self.dpr, 0, 0);
      x.drawImage(L.bg, 0, 0, CW, CH);
      // power: cables and moving dots from the substation (a cut street carries none while the event lasts)
      const deadF = new Set();
      if (s.powered) L.streets.forEach((st) => { if (s.day.feeder.some((f, m) => f === st.f && !s.powered[m])) deadF.add(st.f); });
      x.lineWidth = 1.4; x.strokeStyle = "rgba(242,165,65,.35)";
      x.beginPath(); x.moveTo(L.sub.x + 30, L.sub.y); x.lineTo(L.trunkX - 5, L.sub.y); x.moveTo(L.trunkX - 5, L.streets[0].y - 7); x.lineTo(L.trunkX - 5, L.streets[L.streets.length - 1].y - 7); x.stroke();
      L.streets.forEach((st) => { x.strokeStyle = deadF.has(st.f) ? "rgba(239,91,91,.55)" : "rgba(242,165,65,.35)"; x.setLineDash(deadF.has(st.f) ? [4, 4] : []);
        x.beginPath(); x.moveTo(L.trunkX - 5, st.y - 7); x.lineTo(st.x1 - 8, st.y - 7); x.stroke(); });
      x.setLineDash([]);
      x.fillStyle = "#f2a541";
      L.streets.forEach((st) => { if (deadF.has(st.f)) return;
        const len = st.x1 - 8 - (L.trunkX - 5);
        for (let d = (t * 48) % 30; d < len; d += 30) { x.beginPath(); x.arc(L.trunkX - 5 + d, st.y - 7, 1.6, 0, 7); x.fill(); } });
      // cars (more at rush hours; headlights at night)
      const active = Math.round(L.cars.length * traffic(s.h));
      L.cars.forEach((car, i) => {
        if (car.rank * L.cars.length >= active) return;
        const p = along(car.route, car.phase + t * car.speed), ang = Math.atan2(p.dy, p.dx);
        x.save(); x.translate(p.x, p.y); x.rotate(ang);
        x.fillStyle = car.color; x.fillRect(-4.5, -2.2, 9, 4.4);
        x.fillStyle = "rgba(10,12,16,.6)"; x.fillRect(-1, -1.8, 3, 3.6);
        x.restore();
      });
      // homes
      L.homes.forEach((hm) => { if (!hm) return;
        x.fillStyle = "#2c3540"; x.fillRect(hm.x - 8, hm.y - 6.5, 16, 13);
        x.fillStyle = "#3a4553"; x.fillRect(hm.x - 8, hm.y - 6.5, 16, 4);
        if (s.day.pv_kw[hm.m] > 0) { x.fillStyle = "#35598a"; x.fillRect(hm.x - 6, hm.y - 5.5, 7, 2.6); } });
      // night falls over everything drawn so far; lights are drawn after it
      if (dark > 0) { x.fillStyle = "rgba(3,6,16," + dark + ")"; x.fillRect(0, 0, CW, CH); }
      // substation and its transformer, and the data center: drawn above the night, they keep their own lights
      x.fillStyle = "#2f3945"; x.fillRect(L.sub.x - 20, L.sub.y - 16, 40, 32);
      x.strokeStyle = "#f2a541"; x.lineWidth = 1.6;
      x.beginPath(); x.arc(L.sub.x - 5, L.sub.y, 8, 0, 7); x.stroke(); x.beginPath(); x.arc(L.sub.x + 5, L.sub.y, 8, 0, 7); x.stroke();
      // the head-end (the utility's data center) and the masts
      x.fillStyle = "#2a3340"; x.fillRect(L.head.x - 30, L.head.y - 16, 60, 32);
      x.fillStyle = "#3b4757"; for (let k = 0; k < 4; k++) x.fillRect(L.head.x - 24 + k * 13, L.head.y - 9, 8, 18);
      // windows: lit when the home has power (in this tab's reality layer) and it is dark outside
      L.homes.forEach((hm) => { if (!hm) return;
        const on = !s.powered || s.powered[hm.m];
        x.fillStyle = on ? (dark > .12 ? "rgba(255,206,120," + Math.min(1, .35 + 1.2 * dark) + ")" : "#56606d") : "#0b0d10";
        x.fillRect(hm.x - 4.5, hm.y - 1, 3.5, 3.5); x.fillRect(hm.x + 1.5, hm.y - 1, 3.5, 3.5); });
      if (dark > .15) L.cars.forEach((car) => {  // headlights
        if (car.rank * L.cars.length >= active) return;
        const p = along(car.route, car.phase + t * car.speed);
        x.fillStyle = "rgba(255,236,180," + Math.min(.8, 1.2 * dark) + ")"; x.beginPath(); x.arc(p.x + p.dx * 7, p.y + p.dy * 7, 2.6, 0, 7); x.fill(); });
      // data: every reporting home sends its reading to its concentrator, then on to the data center
      const P = 2.6;
      x.lineWidth = 1; x.strokeStyle = "rgba(120,180,240,.10)";
      Object.values(L.masts).forEach((ms) => { x.beginPath(); x.moveTo(ms.x, ms.y); x.lineTo(L.head.x, L.head.y); x.stroke(); });
      L.homes.forEach((hm) => { if (!hm) return;
        const st = s.state[hm.m], ms = L.masts[s.day.concentrator_id[hm.m]];
        const blockedHere = s.blocked !== null && s.day.concentrator_id[hm.m] === s.blocked;
        if (!ms || (st.key !== "ok" && !blockedHere)) return;
        if (blockedHere && s.powered && !s.powered[hm.m]) return;
        const f = ((t / P + hm.m * .137) % 1);
        let px, py;
        if (f < .45) { const u = f / .45; px = hm.x + (ms.x - hm.x) * u; py = hm.y + (ms.y - hm.y) * u; }
        else { if (blockedHere) return; const u = (f - .45) / .55; px = ms.x + (L.head.x - ms.x) * u; py = ms.y + (L.head.y - ms.y) * u; }
        x.fillStyle = "#8cc4ff"; x.beginPath(); x.arc(px, py, 1.7, 0, 7); x.fill(); });
      // the witness: the transformer meter keeps sending, whatever the homes do
      for (let k = 0; k < 3; k++) { const u = ((t / 2.2) + k / 3) % 1;
        x.fillStyle = "#f2a541"; x.beginPath(); x.arc(L.sub.x + (L.head.x - L.sub.x) * u, L.sub.y + (L.head.y - L.sub.y) * u, 2.3, 0, 7); x.fill(); }
      x.strokeStyle = "rgba(242,165,65,.22)"; x.setLineDash([3, 5]); x.beginPath(); x.moveTo(L.sub.x, L.sub.y); x.lineTo(L.head.x, L.head.y); x.stroke(); x.setLineDash([]);
      Object.values(L.masts).forEach((ms) => {
        x.strokeStyle = "#9aa4b1"; x.lineWidth = 1.4; x.beginPath(); x.moveTo(ms.x - 5, ms.y + 7); x.lineTo(ms.x, ms.y - 7); x.lineTo(ms.x + 5, ms.y + 7); x.stroke();
        x.fillStyle = "#cfd6de"; x.beginPath(); x.arc(ms.x, ms.y - 7, 2, 0, 7); x.fill();
        if (s.blocked === ms.c) { x.strokeStyle = "#ef5b5b"; x.lineWidth = 2.5; x.beginPath(); x.moveTo(ms.x - 7, ms.y - 9); x.lineTo(ms.x + 7, ms.y + 5); x.moveTo(ms.x + 7, ms.y - 9); x.lineTo(ms.x - 7, ms.y + 5); x.stroke(); }
      });
      // each home's data state: a small light, a pulsing ring while evidence forms, a halo once SHAHID has decided
      L.homes.forEach((hm) => { if (!hm) return;
        const st = s.state[hm.m], col = COLOR[st.key];
        if (["outage", "comms", "uncertain", "withheld"].includes(st.key)) {
          x.strokeStyle = col; x.lineWidth = 2.2; x.strokeRect(hm.x - 10, hm.y - 8.5, 20, 17);
          x.fillStyle = col.replace(/^#(..)(..)(..)$/, (_, a, b, c2) => "rgba(" + parseInt(a, 16) + "," + parseInt(b, 16) + "," + parseInt(c2, 16) + ",.16)");
          x.fillRect(hm.x - 10, hm.y - 8.5, 20, 17);
        } else if (st.key === "forming" || st.key === "late") {
          x.globalAlpha = .45 + .55 * Math.abs(Math.sin(t * 3.2));
          x.strokeStyle = col; x.lineWidth = 2; x.strokeRect(hm.x - 10, hm.y - 8.5, 20, 17); x.globalAlpha = 1;
        }
        x.fillStyle = st.key === "ok" ? "#3cba7a" : st.key === "silent" ? "#59636f" : col;
        x.beginPath(); x.arc(hm.x + 6, hm.y - 6, 2.2, 0, 7); x.fill();
        if (s.hi.has(hm.m)) { x.strokeStyle = "#ffffff"; x.lineWidth = 1.5; x.strokeRect(hm.x - 12, hm.y - 10.5, 24, 21); }
      });
      // labels
      x.font = "600 11.5px Segoe UI, system-ui, sans-serif"; x.textBaseline = "middle";
      L.streets.forEach((st) => { x.fillStyle = deadF.has(st.f) ? "#f6b3b3" : "#c3cad3";
        x.fillText((st.f < 0 ? "Other" : "Feeder " + st.f) + " \u00b7 " + st.n + (st.n === 1 ? " home" : " homes") + (deadF.has(st.f) ? " \u00b7 NO POWER" : ""), L.trunkX + 12, st.y - 35); });
      x.fillStyle = "#f2c37a"; x.textAlign = "center";
      x.fillText("Transformer meter", L.sub.x, L.sub.y + 30);
      x.font = "700 13px Segoe UI, system-ui, sans-serif"; x.fillText(fmt(s.tkwh, 1) + " kWh", L.sub.x, L.sub.y - 26);
      x.font = "600 11px Segoe UI, system-ui, sans-serif"; x.fillStyle = "#c3cad3"; x.fillText("Utility data center", L.head.x, L.head.y + 26);
      x.textAlign = "left";
      x.fillStyle = "rgba(13,16,20,.82)"; x.fillRect(CW - 252, CH - 46, 238, 30);
      x.fillStyle = "#e7eaee"; x.font = "600 12px Segoe UI, system-ui, sans-serif";
      x.fillText(s.reporting + " of " + s.day.meter_id.length + " homes sending data", CW - 242, CH - 31);
    };
    cities.push(self);
    return self;
  }
  function cityFor(el) { return el._city || (el._city = City(el)); }
  (function loop() {
    const t = performance.now() / 1000;
    cities.forEach((cy) => { if (cy.cv.offsetParent !== null) cy.draw(t); });
    requestAnimationFrame(loop);
  })();

  function drawNet(el, day, c, opts) {
    opts = opts || {};
    const cy = cityFor(el); cy.set(day, c, opts); cy.draw(performance.now() / 1000);
    const gs = (opts.groups || day.groups).filter((g) => C.groupStatus(day, g, c, K) !== "hidden");
    const dec = gs.filter((g) => C.groupStatus(day, g, c, K) === "decided").sort((a, b) => b.times.decided - a.times.decided)[0];
    const frm = gs.filter((g) => C.groupStatus(day, g, c, K) === "forming").sort((a, b) => b.n_meters - a.n_meters)[0];
    const n = (g) => g.n_meters + (g.n_meters === 1 ? " home" : " homes");
    const now = '<span class="t">' + C.clock(c) + "</span>";
    if (frm && (!dec || dec.times.decided < c - 6))
      cy.callout(now + "<span><b>" + n(frm) + " went silent at " + C.clock(frm.times.onset) + ".</b> Power cut or data cut? SHAHID is reading the transformer meter; it decides by " + C.clock(frm.times.decided) + ".</span>", "k-forming");
    else if (dec && dec.times.decided >= c - 12)
      cy.callout(now + "<span><b>SHAHID: " + esc(titleOf(dec)) + "</b> &middot; " + n(dec) + " silent since " + C.clock(dec.times.onset) + " &middot; " +
        ({ HUMAN: "a person decides", AUTOMATED: "held provisional, re-checked", WATCH: "watched" }[(dec.escalation || {}).handled_by] || "") +
        '</span><button class="btn primary go">See why</button>', "k-" + kindOf(dec), () => opts.onGroup && opts.onGroup(dec));
    else cy.callout(now + "<span>" + (cy.st.reporting === day.meter_id.length ? "Every home is sending its readings. " : cy.st.reporting + " of " + day.meter_id.length + " homes reported the last interval. ") +
      (c < 95 ? "Press Play and watch for homes that go quiet." : "End of the day.") + "</span>", "");
  }

  function legend(el) {
    const items = [["ok", "sending data"], ["silent", "silent"], ["forming", "silent group: SHAHID is gathering evidence"],
      ["outage", "SHAHID: power lost"], ["comms", "SHAHID: only data lost"], ["uncertain", "SHAHID: not sure, a person decides"], ["withheld", "verdict withheld"]];
    el.innerHTML = items.map((x) => '<span><i style="background:' + (x[0] === "silent" ? "#59636f" : COLOR[x[0]]) + '"></i>' + x[1] + "</span>").join("") +
      '<span><i style="background:#8cc4ff"></i>a reading on its way</span><span><i style="background:#f2a541"></i>power, and the transformer meter\'s own reading</span>';
  }

  // ------------------------------------------------------------------ energy chart
  function drawChart(el, day, c, opts) {
    const W = 680, H = 190, l = 42, r = 10, t = 12, b = 26;
    const tr = day.trace, ok = (v) => v !== null && v !== undefined && !isNaN(v);
    const vals = [].concat(...tr.map((x) => [x.transformer_kwh, x.reporting_meters_kwh])).filter(ok);
    const ymax = Math.max(1, ...vals) * 1.08, ymin = Math.min(0, ...vals) * 1.08;   // rooftop PV can make net energy negative
    const X = (i) => l + (i * (W - l - r)) / 95, Y = (v) => t + (H - t - b) * (1 - (v - ymin) / (ymax - ymin));
    const line = (k) => { let d = "", pen = false; tr.forEach((x, i) => { if (!ok(x[k])) { pen = false; return; } d += (pen ? "L" : "M") + X(i).toFixed(1) + "," + Y(x[k]).toFixed(1); pen = true; }); return d; };
    let area = "";
    tr.forEach((x, i) => {   // one closed polygon per interval where both readings exist: transformer above the reports
      if (i === 0 || !ok(x.transformer_kwh) || !ok(x.reporting_meters_kwh) || !ok(tr[i - 1].transformer_kwh) || !ok(tr[i - 1].reporting_meters_kwh)) return;
      const p = tr[i - 1];
      area += "M" + X(i - 1).toFixed(1) + "," + Y(Math.max(p.transformer_kwh, p.reporting_meters_kwh)).toFixed(1) + "L" + X(i).toFixed(1) + "," + Y(Math.max(x.transformer_kwh, x.reporting_meters_kwh)).toFixed(1) +
        "L" + X(i).toFixed(1) + "," + Y(x.reporting_meters_kwh).toFixed(1) + "L" + X(i - 1).toFixed(1) + "," + Y(p.reporting_meters_kwh).toFixed(1) + "Z";
    });
    const gid = el.id + "-cg", base = Y(Math.max(0, ymin));
    let under = "", seg = [];
    const flush = () => { if (seg.length > 1) under += "M" + seg[0][0] + "," + base + seg.map((q) => "L" + q[0] + "," + q[1]).join("") + "L" + seg[seg.length - 1][0] + "," + base + "Z"; seg = []; };
    tr.forEach((x, i) => { if (ok(x.transformer_kwh)) seg.push([X(i).toFixed(1), Y(x.transformer_kwh).toFixed(1)]); else flush(); });
    flush();
    let s = '<svg class="chart" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Energy per 15 minutes: transformer meter against the reporting meters">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#38bdf8" stop-opacity=".28"/><stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></linearGradient></defs>';
    const step = ymax - ymin > 40 ? 20 : ymax - ymin > 16 ? 5 : 2;
    for (let v = Math.ceil(ymin / step) * step; v <= ymax; v += step) s +='<line class="axis" x1="' + l + '" x2="' + (W - r) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text x="' + (l - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    for (let h = 0; h <= 24; h += 3) s += '<text x="' + X(Math.min(95, h * 4)) + '" y="' + (H - 8) + '" text-anchor="middle">' + String(h).padStart(2, "0") + ":00</text>";
    s += '<path d="' + under + '" fill="url(#' + gid + ')"/>';
    s += '<path d="' + area + '" fill="rgba(251,191,36,.30)"/>';
    s += '<path d="' + line("transformer_kwh") + '" fill="none" stroke="#e8eefc" stroke-width="2" style="filter:drop-shadow(0 0 3px rgba(232,238,252,.45))"/>';
    s += '<path d="' + line("reporting_meters_kwh") + '" fill="none" stroke="#5eead4" stroke-width="2" style="filter:drop-shadow(0 0 3px rgba(94,234,212,.5))"/>';
    (opts && opts.groups || []).forEach((g) => {
      const st = C.groupStatus(day, g, c, K);
      if (st === "hidden") return;
      const col = st === "decided" ? COLOR[kindOf(g)] : COLOR.forming;
      s += '<line x1="' + X(g.times.onset) + '" x2="' + X(g.times.onset) + '" y1="' + t + '" y2="' + (H - b) + '" stroke="' + col + '" stroke-dasharray="3 3"/>';
      if (st === "decided") s += '<circle cx="' + X(Math.min(95, g.times.decided)) + '" cy="' + (t + 6) + '" r="5" fill="' + col + '"/>';
    });
    s += '<rect x="' + X(c) + '" y="' + t + '" width="' + Math.max(0, W - r - X(c)) + '" height="' + (H - t - b) + '" fill="#0b1220" opacity=".62"/>';
    s += '<line x1="' + X(c) + '" x2="' + X(c) + '" y1="' + (t - 4) + '" y2="' + (H - b) + '" stroke="#fff" stroke-width="1.5"/>';
    s += '<text x="' + (l + 4) + '" y="' + (t + 10) + '" style="font-size:10.5px">kWh per 15 min</text></svg>';
    s += '<div class="legend"><span><i style="background:#e8eefc"></i>transformer meter (the witness)</span><span><i style="background:#5eead4"></i>meters still reporting</span>' +
      '<span><i style="background:rgba(251,191,36,.6)"></i>unexplained energy: counted at the transformer, missing from the reports</span></div>';
    el.innerHTML = s;
  }

  // ------------------------------------------------------------------ evidence detail
  function logEntryFor(name, g) {
    const L = D.logs[name];
    if (!L) return null;
    for (const line of L.lines) {
      const e = JSON.parse(line);
      if (e.record && e.record.onset === g.onset && !e.kind) return e;
    }
    return null;
  }
  const chainCache = {};
  function chainOk(name) {
    if (!(name in chainCache)) chainCache[name] = C.verifyChain(D.logs[name].lines, D.logs[name].anchor);
    return chainCache[name];
  }

  function balanceSvg(ev, rNow, rIf) {
    const W = 560, H = 140, l = 12, r = 12, t = 14, b = 30, nu = P.t_df;
    const lo = Math.min(-4 * ev.sd_O, rNow, rIf == null ? rNow : rIf, 0) - 0.05 * Math.abs(ev.M);
    const hi = Math.max(ev.M + 3.5 * ev.sd_C, rNow, rIf == null ? rNow : rIf);
    const X = (v) => l + ((v - lo) / (hi - lo)) * (W - l - r);
    const curve = (loc, sc) => {
      const pk = C.tDensity(loc, loc, sc, nu); let d = "";
      for (let i = 0; i <= 160; i++) { const v = lo + ((hi - lo) * i) / 160; d += (i ? "L" : "M") + X(v).toFixed(1) + "," + (H - b - (H - t - b) * C.tDensity(v, loc, sc, nu) / pk).toFixed(1); }
      return d;
    };
    let s = '<svg class="balance" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="The two hypotheses and the observed unexplained energy">';
    s += '<line x1="' + l + '" x2="' + (W - r) + '" y1="' + (H - b) + '" y2="' + (H - b) + '" stroke="#24324f"/>';
    s += '<path d="' + curve(0, ev.sd_O) + '" fill="rgba(248,113,113,.18)" stroke="#f87171" stroke-width="1.6"/>';
    s += '<path d="' + curve(ev.M, ev.sd_C) + '" fill="rgba(96,165,250,.16)" stroke="#60a5fa" stroke-width="1.6"/>';
    s += '<text x="' + X(0) + '" y="' + (H - b + 13) + '" text-anchor="middle">0: if power was lost</text>';
    s += '<text x="' + X(ev.M) + '" y="' + (H - b + 13) + '" text-anchor="middle">' + fmt(ev.M) + " kWh: if only data was lost</text>";
    s += '<line x1="' + X(rNow) + '" x2="' + X(rNow) + '" y1="' + (t - 6) + '" y2="' + (H - b) + '" stroke="#fff" stroke-width="2.5"/>';
    s += '<text x="' + X(rNow) + '" y="' + (t - 1) + '" text-anchor="middle" style="fill:#fff;font-weight:700">observed ' + fmt(rNow) + "</text>";
    if (rIf != null) s += '<line x1="' + X(rIf) + '" x2="' + X(rIf) + '" y1="' + t + '" y2="' + (H - b) + '" stroke="#fbbf24" stroke-width="2" stroke-dasharray="4 3"/>';
    s += '<text x="' + (W - r) + '" y="' + (H - 4) + '" text-anchor="end" style="font-size:10px">unexplained energy at the transformer (kWh) &middot; each curve scaled to its own height</text></svg>';
    return s;
  }

  function strengthBar(post, ghost) {
    const a = P.abstain_band;
    return '<div class="strength"><div class="band" style="left:' + a * 100 + "%;right:" + a * 100 + '%"></div>' +
      (post == null ? "" : '<div class="mark" style="left:' + post * 100 + '%"></div>') +
      (ghost == null ? "" : '<div class="ghost" style="left:' + ghost * 100 + '%"></div>') + "</div>" +
      '<div class="scale"><span>0: power lost</span><span>between ' + a + " and " + (1 - a) + ": not sure, a person decides</span><span>1: only data lost</span></div>";
  }

  function renderDetail(el, name, day, g, c) {
    if (!g) { el.innerHTML = '<div class="empty">Click a silent group to see the evidence.</div>'; return; }
    const st = C.groupStatus(day, g, c, K), k = kindOf(g), rec = g.record || {}, ev = rec.evidence_raw;
    let s = '<div class="row"><span class="note">Silent group #' + g.index + "</span></div>";
    if (st !== "decided") {
      el.innerHTML = s + '<div class="verdict"><span class="badge b-forming">Evidence forming</span><span class="big">' + g.n_meters +
        " meter" + (g.n_meters > 1 ? "s" : "") + " silent since " + C.clock(g.times.onset) + "</span></div><p class=\"sub\">SHAHID waits until the transformer meter has counted at least " +
        K + " intervals of the silence, then decides or hands the case to a person (due by " + C.clock(g.times.decided) + ").</p>";
      return;
    }
    s += '<div class="verdict"><span class="badge b-' + k + '">' + BADGE[k] + '</span><span class="big">' + esc(titleOf(g)) + "</span></div>";
    s += '<p class="sub">' + g.n_meters + " meter" + (g.n_meters > 1 ? "s" : "") + " silent since " + C.clock(g.times.onset) + " &middot; decided at " +
      C.clock(g.times.decided) + ", " + 15 * (g.times.decided - g.times.onset) + " minutes after the silence began</p>";
    s += whoActs(g);
    s += "<h3>SHAHID's explanation (template, filled from the record)</h3><blockquote>" + esc(g.explanation) + "</blockquote>";
    if (k === "withheld" || !ev) {
      s += '<p class="sub">' + (k === "withheld" ? "The transformer meter cannot be trusted for this silence, so SHAHID shows no cause and no evidence strength: the case goes to a person."
        : "No energy balance for this group.") + "</p>";
    } else {
      const post = g.posterior_comms;
      s += "<h3>The evidence, in plain words</h3>";
      s += '<p class="plain">The silent homes usually use about <b>' + fmt(ev.M, 1) + " kWh</b> in this window. If their power was cut, the transformer would count about 0 kWh that nobody reports. " +
        "If only their data was lost, it would count about " + fmt(ev.M, 1) + " kWh. It counted <b>" + fmt(ev.R, 1) + " kWh</b>.</p>";
      s += '<div id="bal">' + balanceSvg(ev, ev.R, null) + "</div>";
      s += "<h3>Evidence strength for &ldquo;only data lost&rdquo;: " + fmt(post, 3) + "</h3>" + '<div id="bar">' + strengthBar(post, null) + "</div>";
      s += '<details class="more"><summary>The numbers, and try other values</summary>';
      s += '<div class="stat"><div><b>' + fmt(ev.R) + ' kWh</b><span>unexplained energy at the transformer</span></div><div><b>' + fmt(ev.M) +
        ' kWh</b><span>usual use of the silent meters</span></div><div><b>&plusmn;' + fmt(ev.sd_O) + '</b><span>spread if power was lost</span></div><div><b>&plusmn;' +
        fmt(ev.sd_C) + "</b><span>spread if only data was lost</span></div></div>";
      s += '<p class="note">The evidence strength is a score from zero to one, not a frequency.</p>';
      s += '<div class="whatif"><b>What if the transformer had counted a different amount?</b><input type="range" id="wi" aria-label="What-if unexplained energy">' +
        '<div id="wi-out" class="sub">Drag the slider.</div><div class="note">Computed in your browser with the frozen detector\'s formula and parameters ' +
        "(Student-t, " + P.t_df + " degrees of freedom, abstention band " + P.abstain_band + "), tested against the Python code. SHAHID's logged decision is the one above.</div></div></details>";
    }
    const le = logEntryFor(name, g);
    if (le) {
      const ok = chainOk(name);
      s += '<p class="note" style="margin-top:10px">Sealed as log entry #' + le.seq + " &middot; hash <code>" + le.hash.slice(0, 16) + "&hellip;</code> &middot; " +
        (ok.ok ? '<span class="badge b-ok">chain verified in your browser</span>' : '<span class="badge b-bad">chain broken: ' + esc(ok.reason) + "</span>") + "</p>";
    }
    el.innerHTML = s;
    const wi = el.querySelector("#wi");
    if (wi && ev) {
      const lo = Math.min(-4 * ev.sd_O, ev.R), hi = Math.max(ev.M + 3.5 * ev.sd_C, ev.R);
      wi.min = lo; wi.max = hi; wi.step = (hi - lo) / 400; wi.value = ev.R;
      wi.addEventListener("input", () => {
        const r = +wi.value, res = C.evidenceStrength(r, ev.M, ev.sd_O, ev.sd_C, P);
        el.querySelector("#bal").innerHTML = balanceSvg(ev, ev.R, r);
        el.querySelector("#bar").innerHTML = strengthBar(g.posterior_comms, res.post);
        const v = res.verdict === "OUTAGE" ? '<span class="badge b-outage">power lost</span>' : res.verdict === "COMMS_FAILURE" ? '<span class="badge b-comms">only data lost</span>' : '<span class="badge b-uncertain">not sure: a person decides</span>';
        el.querySelector("#wi-out").innerHTML = "With " + fmt(r) + " kWh unexplained, the evidence strength would be " + fmt(res.post, 3) + ": " + v;
      });
    }
  }

  // ------------------------------------------------------------------ a replay player (used by both views)
  function Player(cfg) {
    const self = { day: null, name: null, c: 0, timer: null, selected: null };
    const slider = $(cfg.slider), play = $(cfg.play);
    legend($(cfg.legend));
    self.bigGroups = () => self.day.groups.filter((g) => cfg.showTiny() || g.n_meters >= 2 || (g.escalation || {}).handled_by !== "WATCH");
    self.render = () => {
      const day = self.day, c = self.c;
      $(cfg.clock).innerHTML = C.clock(c) + "<small>replay time</small>";
      slider.value = c;
      drawNet($(cfg.net), day, c, { highlight: cfg.highlight ? cfg.highlight() : [], truth: cfg.truth ? cfg.truth() : null, groups: self.bigGroups(), onGroup: (g) => { self.select(g); } });
      drawChart($(cfg.chart), day, c, { groups: self.bigGroups() });
      if (cfg.after) cfg.after(self);
    };
    self.load = (name, day, c0) => { self.stop(); self.name = name; self.day = day; self.c = c0 || 0; self.selected = null; self.render(); };
    self.seek = (c) => { self.c = Math.max(0, Math.min(95, c)); self.render(); };
    self.select = (g) => { self.selected = g; self.render(); };
    self.stop = () => { if (self.timer) clearInterval(self.timer); self.timer = null; play.innerHTML = "&#9654; Play"; };
    self.start = () => {
      if (self.c >= 95) self.c = 0;
      play.innerHTML = "&#10074;&#10074; Pause";
      self.timer = setInterval(() => {
        const prev = self.c;
        self.c = Math.min(95, self.c + 1);
        const hit = cfg.stopAt ? cfg.stopAt(self, prev, self.c) : null;
        if (hit) { self.selected = hit; self.stop(); }
        if (self.c >= 95) self.stop();
        self.render();
      }, cfg.speed || 170);
    };
    play.addEventListener("click", () => (self.timer ? self.stop() : self.start()));
    slider.addEventListener("input", () => { self.stop(); self.seek(+slider.value); });
    return self;
  }

  // ------------------------------------------------------------------ view 1: watch a day
  const dayCache = {};
  function getDay(name) { if (!dayCache[name]) dayCache[name] = hydrate(D.days[name]); return dayCache[name]; }

  const watch = Player({
    slider: "slider-watch", play: "play-watch", clock: "clock-watch", net: "net-watch", chart: "chart-watch", legend: "legend-watch",
    showTiny: () => $("tiny-watch").checked,
    highlight: () => (watch.selected ? watch.selected.meters.map((m) => watch.day.midx[m]) : []),
    stopAt: (p, prev, c) => {
      if (!$("pause-watch").checked) return null;
      return p.day.groups.find((g) => g.n_meters >= 2 && g.times.decided > prev && g.times.decided <= c) || null;
    },
    after: (p) => {
      const day = p.day, c = p.c, gs = p.bigGroups().filter((g) => C.groupStatus(day, g, c, K) !== "hidden").sort((a, b) => b.times.onset - a.times.onset);
      $("feed-watch").innerHTML = gs.length ? gs.map((g) => {
        const st = C.groupStatus(day, g, c, K), k = st === "decided" ? kindOf(g) : "forming";
        return '<button class="inc k-' + k + (p.selected === g ? " sel" : "") + '" data-i="' + g.index + '"><div class="t"><span>#' + g.index + " &middot; " + g.n_meters + " meter" + (g.n_meters > 1 ? "s" : "") +
          " &middot; " + C.clock(g.times.onset) + '</span><span class="badge b-' + k + '">' + BADGE[k] + '</span></div><div class="m">' +
          (st === "decided" ? esc(titleOf(g)) + " &middot; " + ({ HUMAN: "a person decides", AUTOMATED: "held provisional, re-checked", WATCH: "watched" }[(g.escalation || {}).handled_by] || "") : "decision due " + C.clock(g.times.decided)) + "</div></button>";
      }).join("") : '<div class="empty">No silent group yet at ' + C.clock(c) + ". Press Play.</div>";
      $("feed-watch").querySelectorAll(".inc").forEach((b) => b.addEventListener("click", () => p.select(day.groups[+b.dataset.i])));
      if (p.selected) renderDetail($("detail-watch"), p.name, day, p.selected, c);
      else if (day.meter_health && day.meter_health.length) {
        $("detail-watch").innerHTML = "<h2>Weekly meter-health review</h2><p class=\"sub\">Findings of the review of the previous week, known from 00:00. Each goes to a person; nothing is done automatically.</p>" +
          day.meter_health.map((f) => "<blockquote>" + esc(f.explanation) + '<br><span class="note">Who acts: ' + esc(f.human) + "</span></blockquote>").join("");
      } else $("detail-watch").innerHTML = '<div class="empty">Press Play. The replay stops at each decision; click a silent group to see its evidence.</div>';
      const tr = day.trace[Math.max(0, c - 1)];
      $("stat-watch").innerHTML = "<div><b>" + tr.n_reporting + " / " + day.meter_id.length + "</b><span>meters reporting</span></div><div><b>" + fmt(tr.transformer_kwh) +
        " kWh</b><span>transformer meter, last interval</span></div><div><b>" + fmt(tr.reporting_meters_kwh) + " kWh</b><span>sum of reporting meters</span></div><div><b>" +
        gs.filter((g) => C.groupStatus(day, g, c, K) === "decided" && (g.escalation || {}).handled_by === "HUMAN").length + "</b><span>cases for a person so far</span></div>";
    },
  });

  function openDay(name) {
    const day = getDay(name);
    $("day-desc").innerHTML = esc(day.description) + ' <span class="note">(' + esc(day.command) + ")</span>";
    const first = day.groups.filter((g) => g.n_meters >= 3).sort((a, b) => a.times.onset - b.times.onset)[0];
    watch.load(name, day, first ? Math.max(0, first.times.onset - 4) : 0);
  }
  $("day-pick").innerHTML = D.order.map((n) => '<option value="' + n + '">' + esc(DAY_TITLES[n] || n) + "</option>").join("");
  $("day-pick").addEventListener("change", () => openDay($("day-pick").value));
  $("tiny-watch").addEventListener("change", () => watch.render());

  // ------------------------------------------------------------------ view 2: break the grid
  const A = D.attacks;
  const atkDays = {};
  const atkDay = (id) => { if (!atkDays[id]) atkDays[id] = hydrate(A.days[id], A.topology, A.pool); return atkDays[id]; };
  const KINDS = [
    { k: "cut", label: "Power cut on a feeder", hint: "Every home on one feeder loses power. The right call is: send a crew (a person decides)." },
    { k: "data", label: "Data link down", hint: "A data concentrator stops forwarding readings. The homes still have power. The right call is: no crew." },
    { k: "one", label: "One meter goes quiet", hint: "A single meter's data stops. Too small to decide on: SHAHID should watch, not guess." },
  ];
  const WHEN = [[3, "03:00", "night, low load"], [6, "06:00", "dawn"], [10, "10:00", "morning"], [13, "13:00", "midday, rooftop solar"], [17, "17:00", "afternoon"], [20, "20:00", "evening peak"]];
  const topo = A.topology;
  const count = (arr, v) => arr.filter((x) => x === v).length;
  $("atk-kind").innerHTML = KINDS.map((x, i) => '<label><input type="radio" name="atk-k" value="' + x.k + '"' + (i ? "" : " checked") + "><span><b>" + x.label + "</b><small>" + x.hint + "</small></span></label>").join("");
  $("atk-when").innerHTML = WHEN.map((w, i) => '<label><input type="radio" name="atk-w" value="' + w[0] + '"' + (i === 2 ? " checked" : "") + "><span><b>" + w[1] + "</b> <small style=\"display:inline\">" + w[2] + "</small></span></label>").join("");
  const kindNow = () => document.querySelector('input[name="atk-k"]:checked').value;
  function fillWhere() {
    const k = kindNow();
    let opts;
    if (k === "cut") opts = [0, 1, 2, 3, 4, 5].map((f) => ["f" + f, "Feeder " + f + " (" + count(topo.feeder, f) + " homes)"]);
    else if (k === "data") opts = [0, 1, 2, 3, 4, 5].map((c) => ["c" + c, "Concentrator " + c + " (" + count(topo.concentrator_id, c) + " meters)"]);
    else opts = Object.keys(A.events).filter((id) => id.startsWith("data-m")).map((id) => ["m" + A.events[id].meters[0] + "@" + A.events[id].hour, "Meter " + topo.meter_id[A.events[id].meters[0]] + " (at " + C.clock(A.events[id].hour * 4) + ")"]);
    $("atk-where").innerHTML = opts.map((o) => '<option value="' + o[0] + '">' + esc(o[1]) + "</option>").join("");
    document.querySelectorAll('input[name="atk-w"]').forEach((r) => { r.disabled = k === "one"; });
    $("atk-note").textContent = k === "one" ? "Single-meter events run at one fixed time each." : "";
  }
  document.querySelectorAll('input[name="atk-k"]').forEach((r) => r.addEventListener("change", fillWhere));
  fillWhere();

  let current = null;
  const attempts = [];
  const OUT = {
    match: ["b-ok", "Right", "SHAHID's verdict matches what you did."],
    abstain: ["b-uncertain", "Not sure: a person decides", "The evidence was not clear enough, so SHAHID did not guess. That is the design: a wrong confident verdict costs more than a question to a person."],
    wrong: ["b-bad", "Wrong", "SHAHID's verdict does not match what you did. Wrong verdicts are part of the honest record: see docs/LIMITATIONS.md for when the balance fails."],
    caught: ["b-uncertain", "Wrong verdict, caught by the guard", "The detector leaned the wrong way, but the energy balance fit neither cause, so the policy did not trust the verdict: it sent the case to a person at once as a possible outage. Nothing was closed automatically. When and why the balance fails is in docs/LIMITATIONS.md."],
    withheld: ["b-withheld", "Withheld", "SHAHID showed no cause: the case went to a person."],
    none: ["b-withheld", "No decision", "No silent group answered this event within the day."],
  };
  const atk = Player({
    slider: "slider-attack", play: "play-attack", clock: "clock-attack", net: "net-attack", chart: "chart-attack", legend: "legend-attack",
    showTiny: () => false, speed: 140,
    highlight: () => (current ? C.affectedMeters(atk.day, current.ev) : []),
    truth: () => (current ? current.ev : null),
    stopAt: (p, prev, c) => (current && current.ans.group && current.ans.group.times.decided > prev && current.ans.group.times.decided <= c ? current.ans.group : null),
    after: (p) => {
      if (!current) return;
      const g = current.ans.group, done = g ? p.c >= g.times.decided : p.c >= current.start + 10;
      $("reveal-attack").hidden = !done; $("detail-attack").hidden = !(done && g);
      if (!done) return;
      const fresh = !current.scored;
      if (!current.scored) { current.scored = true; attempts.push(current); drawScore(); }
      let o = OUT[current.outcome];
      const esc8 = g ? g.escalation || {} : {};
      if (current.outcome === "abstain" && esc8.handled_by === "WATCH")
        o = ["b-uncertain", "Not sure: watched first", "Too small or too unclear to decide at once, so SHAHID did not guess: it waits for the meters' late readings before anyone is alerted (who acts, below)."];
      if (current.outcome === "wrong" && esc8.handled_by === "AUTOMATED")
        o = [o[0], o[1], o[2] + " The verdict is provisional, not closed: it is re-checked against the meters' stored readings (who acts, below)."];
      const ICON = { match: "&#10003;", abstain: "?", caught: "!", wrong: "&#10007;", withheld: "&#8211;", none: "&#8211;" };
      $("reveal-attack").classList.toggle("pop", fresh);
      $("reveal-attack").innerHTML = "<h3>The reveal</h3><div class=\"vs\"><div><span class=\"note\">What you did (SHAHID never saw this)</span><br><b>" + esc(current.what) + "</b></div><div><span class=\"note\">What SHAHID concluded from the meters</span><br><b>" +
        (g ? esc(titleOf(g)) + "</b><br>decided at " + C.clock(g.times.decided) + ", " + 15 * (g.times.decided - g.times.onset) + " min after the silence began" : "no decision</b>") +
        '</div></div><div class="outcome o-' + current.outcome + '"><div class="ico">' + ICON[current.outcome] + '</div><div><div class="lbl">' + o[1] + "</div><p>" + o[2] + "</p></div></div>" + (g ? whoActs(g) : "");
      if (g) renderDetail($("detail-attack"), null, p.day, g, p.c);
    },
  });
  function drawScore() {
    $("atk-score").innerHTML = attempts.map((a) => {
      const w = a.outcome === "abstain" && ((a.ans.group || {}).escalation || {}).handled_by === "WATCH";
      return '<span class="badge ' + OUT[a.outcome][0] + '" title="' + esc(a.what) + '">' + esc(a.short) + ": " + (w ? "Not sure: watched first" : OUT[a.outcome][1]) + "</span>";
    }).join(" ");
  }
  $("atk-go").addEventListener("click", () => {
    const k = kindNow(), w = $("atk-where").value;
    let id;
    if (k === "one") { const [m, h] = w.slice(1).split("@"); id = "data-m" + m + "-" + String(Math.round(+h)).padStart(2, "0"); }
    else { const h = document.querySelector('input[name="atk-w"]:checked').value; id = (k === "cut" ? "cut-" : "data-") + w + "-" + String(h).padStart(2, "0"); }
    const ev = A.events[id];
    if (!ev) { $("atk-note").textContent = "This combination is not in the library."; return; }
    const day = atkDay(id), ans = C.answerGroup(day, ev), start = Math.round(ev.hour * 4);
    const n = C.affectedMeters(day, ev).length;
    const what = (ev.type === "outage" ? "Power cut on feeder " + ev.feeder + " (" + n + " homes)" : ev.concentrator !== undefined ? "Data link down on concentrator " + ev.concentrator + " (" + n + " meters, power on)" : "Meter " + day.meter_id[ev.meters[0]] + " data lost (power on)") +
      " at " + C.clock(start) + " for one hour";
    current = { id: id, ev: ev, ans: ans, start: start, what: what, short: C.clock(start) + " " + (ev.type === "outage" ? "cut f" + ev.feeder : ev.concentrator !== undefined ? "link c" + ev.concentrator : "meter"), outcome: C.outcome(ev, ans.group), scored: false };
    if (current.outcome === "wrong" && (ans.group.escalation || {}).fits_neither && (ans.group.escalation || {}).handled_by === "HUMAN") current.outcome = "caught";
    $("atk-title").textContent = "Running: " + what;
    $("atk-desc").innerHTML = "The ordinary calm day, recomputed with your event by <code>" + esc(day.command) + "</code>. Watch the homes go quiet; the transformer meter keeps counting.";
    atk.load(id, day, Math.max(0, start - 3));
    atk.start();
  });

  // ------------------------------------------------------------------ view 3: the log
  let auditLines = null, auditName = null, tampered = null;
  function auditLoad(name) { auditName = name; auditLines = D.logs[name].lines.slice(); tampered = null; drawAudit(null); }
  function drawAudit(res) {
    const rows = auditLines.map((line, i) => {
      let e = null; try { e = JSON.parse(line); } catch (x) { e = {}; }
      const kind = e.kind || (e.record ? "verdict" : "entry");
      const nm = (e.record && (e.record.n_meters || (e.record.evidence || {}).n_meters)) || 0;
      const what = e.record ? esc(e.record.cause || "") + " &middot; " + nm + (nm === 1 ? " meter" : " meters") + " &middot; " + esc((e.escalation || {}).rule || "")
        : e.kind === "recheck" ? "re-check: " + esc(e.state) + " &middot; " + esc(e.rule) : e.kind === "meter_health" ? "meter health: " + esc(e.meter || "") : esc(kind);
      const when = e.record ? (e.record.decided_at || "").slice(11, 16) : (e.at || "").slice(11, 16);
      const cls = res && !res.ok && res.line === i ? "broken" : tampered === i ? "tampered" : "";
      return '<tr class="' + cls + '"><td>' + (e.seq != null ? e.seq : i) + "</td><td>" + when + "</td><td>" + esc(kind) + "</td><td>" + what + '</td><td class="mono">' + esc((e.prev || "").slice(0, 10)) + '&hellip;</td><td class="mono">' + esc((e.hash || "").slice(0, 10)) + "&hellip;</td></tr>";
    });
    $("audit-table").innerHTML = "<tr><th>#</th><th>time</th><th>kind</th><th>what was decided</th><th>previous hash</th><th>hash</th></tr>" + rows.join("");
    $("audit-result").innerHTML = res ? '<div class="result ' + (res.ok ? "good" : "bad") + '">' + (res.ok ? "&#10003; All " + auditLines.length + " entries verified: " : "&#10007; Broken at entry " + res.line + ": ") + esc(res.reason) + "</div>" : "";
  }
  $("audit-day").innerHTML = D.order.map((n) => '<option value="' + n + '">' + esc(DAY_TITLES[n] || n) + "</option>").join("");
  $("audit-day").addEventListener("change", () => auditLoad($("audit-day").value));
  $("audit-verify").addEventListener("click", () => drawAudit(C.verifyChain(auditLines, D.logs[auditName].anchor)));
  $("audit-edit").addEventListener("click", () => {
    const i = auditLines.findIndex((l) => /"cause": "(OUTAGE|COMMS_FAILURE)"/.test(l));
    if (i < 0) return;
    auditLines[i] = auditLines[i].replace(/"cause": "(OUTAGE|COMMS_FAILURE)"/, (m, c) => '"cause": "' + (c === "OUTAGE" ? "COMMS_FAILURE" : "OUTAGE") + '"');
    tampered = i; drawAudit(C.verifyChain(auditLines, D.logs[auditName].anchor));
  });
  $("audit-delete").addEventListener("click", () => { if (auditLines.length > 3) { auditLines.splice(2, 1); tampered = 2; drawAudit(C.verifyChain(auditLines, D.logs[auditName].anchor)); } });
  $("audit-cut").addEventListener("click", () => { if (auditLines.length > 1) { auditLines.pop(); tampered = null; drawAudit(C.verifyChain(auditLines, D.logs[auditName].anchor)); } });
  $("audit-reset").addEventListener("click", () => auditLoad(auditName));

  // ------------------------------------------------------------------ hero: the README results rows as tiles (copied text)
  const R = D.results;
  (function hero() {
    const col = (name) => R.header.findIndex((h) => h.toLowerCase().indexOf(name) >= 0);
    const iN = col("network"), iC = col("coverage"), iA = col("accuracy"), iF = col("false-outage"), iM = col("missed");
    if ([iN, iC, iA, iF, iM].some((i) => i < 0)) return;
    const clean = (x) => esc(String(x).replace(/`/g, ""));
    $("hero").innerHTML = '<div class="lead"><h2>Lost power, or only lost data? <em>The transformer is the witness.</em></h2>' +
      "<p>Frozen method, each evaluation run once, all SIMULATED. Accuracy is measured on the events SHAHID decided; the rest went to a person.</p></div>" +
      R.rows.map((r) => '<div class="kpi"><div class="net-name">' + clean(r[iN]) + '</div><div class="acc">' + clean(r[iA]) + "<small>accuracy when deciding</small></div>" +
        '<div class="row2"><span>false outages <b>' + clean(r[iF]) + "</b></span><span>missed <b>" + clean(r[iM]) + "</b></span><span>decided <b>" + clean(r[iC]) + "</b></span></div></div>").join("");
  })();

  // ------------------------------------------------------------------ view 4: how it works
  $("results-table").innerHTML = "<tr>" + R.header.map((h) => "<th>" + esc(h) + "</th>").join("") + "</tr>" +
    R.rows.map((r) => "<tr>" + r.map((x) => "<td>" + esc(x.replace(/`/g, "")) + "</td>").join("") + "</tr>").join("");
  $("build-note").innerHTML = "Committed days: " + D.order.map((n) => "<code>" + esc(D.days[n].command) + "</code> at " + esc(D.days[n].commit)).join(", ") +
    ". Attack library: <code>" + esc(A.command) + "</code> (" + Object.keys(A.days).length + " injected days, commit " + esc(A.commits.join(", ")) + ").";

  // ------------------------------------------------------------------ tabs, keys, start
  document.querySelectorAll("nav.tabs button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("nav.tabs button").forEach((x) => x.setAttribute("aria-selected", x === b ? "true" : "false"));
    document.querySelectorAll("section.view").forEach((s) => s.classList.toggle("on", s.id === "view-" + b.dataset.view));
    document.body.dataset.view = b.dataset.view;
    watch.stop(); atk.stop();
  }));
  document.addEventListener("keydown", (e) => {
    if (!$("view-watch").classList.contains("on") || /INPUT|SELECT/.test(e.target.tagName)) return;
    if (e.key === "ArrowRight") { watch.stop(); watch.seek(watch.c + 1); }
    if (e.key === "ArrowLeft") { watch.stop(); watch.seek(watch.c - 1); }
    if (e.key === " ") { e.preventDefault(); watch.timer ? watch.stop() : watch.start(); }
  });
  // deep links: #view=watch&day=<name>&t=<interval>&g=<group index> | #view=attack&attack=<id> | #view=audit&day=<name>&tamper=edit
  function showView(v) {
    const b = document.querySelector('nav.tabs button[data-view="' + v + '"]');
    if (b) b.click();
  }
  function fromHash() {
    const q = {};
    location.hash.replace(/^#/, "").split("&").forEach((kv) => { const i = kv.indexOf("="); if (i > 0) q[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1)); });
    const day = D.days[q.day] ? q.day : D.order[0];
    $("day-pick").value = day; openDay(day);
    $("audit-day").value = day; auditLoad(day);
    if (q.view) showView(q.view);
    if (q.t !== undefined) watch.seek(+q.t);
    if (q.g !== undefined && watch.day.groups[+q.g]) watch.select(watch.day.groups[+q.g]);
    if (q.view === "attack" && A.events[q.attack]) {
      const ev = A.events[q.attack];
      const set = (name, val) => { const r = document.querySelector('input[name="' + name + '"][value="' + val + '"]'); if (r) { r.checked = true; r.dispatchEvent(new Event("change")); } };
      set("atk-k", ev.type === "outage" ? "cut" : ev.meters ? "one" : "data");
      if (!ev.meters) set("atk-w", ev.hour);
      $("atk-where").value = ev.type === "outage" ? "f" + ev.feeder : ev.meters ? "m" + ev.meters[0] + "@" + ev.hour : "c" + ev.concentrator;
      $("atk-go").click();
      if (q.fast) { atk.stop(); const g = current.ans.group; atk.seek(g ? g.times.decided : current.start + 10); }
    }
    if (q.view === "audit" && q.tamper) $("audit-" + q.tamper).click();
  }
  fromHash();
  document.body.dataset.ready = "1";
})();
