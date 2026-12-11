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

  const COLOR = { ok: "#38f5a8", late: "#ffd166", silent: "#6b6890", outage: "#ff4d6d", comms: "#3bc9ff", uncertain: "#c39bff", withheld: "#9aa0bd", forming: "#ffd166" };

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

  // ------------------------------------------------------------------ the city map (canvas, 3D)
  // Data on the map, from the stored replay: each building's reporting state at the replay time (arrival times), SHAHID's
  // verdict for its silent group (the glowing roof), the transformer reading. In "Break the grid" also the event the
  // visitor injected (reality): the cut street loses power and its buildings go dark; a failed concentrator shows a cross.
  // Decoration only: the street layout, building heights, windows, parks, cars, day and night, the moving lights.
  const CW = 1280, CH = 660, SS = 2;   // map units; the static city is drawn once per day at SS x resolution
  const rng = (seed) => { let s = seed >>> 0; return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296); };
  const MAP = { ground: "#0c0b1f", block: "#0f1824", walk: "#221f3d", asphalt: "#161529", lane: "rgba(214,206,255,.30)",
                grid: "rgba(130,115,255,.09)", power: "#ffc861", data: "#5ee7ff", ink: "#ece8ff", chip: "rgba(15,12,40,.84)" };
  // facade palettes: roof, south face, east or west face, north face
  const PAL = [["#4a4584", "#2d2959", "#221f47", "#1b1838"], ["#3d5189", "#253562", "#1c2a4f", "#16203d"],
               ["#57497f", "#342b59", "#282145", "#1f1a36"], ["#3c4b74", "#273151", "#1e2641", "#181e33"]];
  const NIGHTC = [6, 5, 20];
  const hexRGB = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  const mixc = (rgb, k) => "rgb(" + rgb.map((v, i) => Math.round(v + (NIGHTC[i] - v) * k)).join(",") + ")";
  const PALRGB = PAL.map((p) => p.map(hexRGB));
  const CAM = { yaw: -0.1, pitch: 0.8, dist: 2600 };   // a fixed camera south-west of the city, looking down

  function rrect(x, a, b, w, h, r) { x.beginPath(); x.moveTo(a + r, b); x.arcTo(a + w, b, a + w, b + h, r); x.arcTo(a + w, b + h, a, b + h, r); x.arcTo(a, b + h, a, b, r); x.arcTo(a, b, a + w, b, r); x.closePath(); }
  const poly = (pts) => { const p = new Path2D(); p.moveTo(pts[0].x, pts[0].y); for (let i = 1; i < pts.length; i++) p.lineTo(pts[i].x, pts[i].y); p.closePath(); return p; };
  function camera(pts) {   // perspective projection of ground (gx, gy) and height z, scaled to fit the points in the canvas
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    pts.forEach(([u, v]) => { x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); });
    const T = { x: (x0 + x1) / 2, y: (y0 + y1) / 2 }, ca = Math.cos(CAM.yaw), sa = Math.sin(CAM.yaw), cp = Math.cos(CAM.pitch), sp = Math.sin(CAM.pitch), D = CAM.dist;
    const raw = (gx, gy, z) => { const u = gx - T.x, v = gy - T.y, rx = u * ca - v * sa, ry = u * sa + v * ca, d = D - ry * cp - z * sp; return [rx / d, (ry * sp - z * cp) / d, d]; };
    let a = 1e9, b = 1e9, c = -1e9, e = -1e9;
    pts.forEach(([u, v, z]) => { const p = raw(u, v, z); a = Math.min(a, p[0]); c = Math.max(c, p[0]); b = Math.min(b, p[1]); e = Math.max(e, p[1]); });
    const m = 16, s = Math.min((CW - 2 * m) / (c - a), (CH - 2 * m) / (e - b)), ox = (CW - (c - a) * s) / 2 - a * s, oy = (CH - (e - b) * s) / 2 - b * s;
    const P = (gx, gy, z) => { const p = raw(gx, gy, z || 0); return { x: ox + p[0] * s, y: oy + p[1] * s, d: p[2] }; };
    P.cam = { x: T.x + D * cp * sa, y: T.y + D * cp * ca };
    return P;
  }
  function makeBox(P, x0, y0, x1, y1, h, z0) {   // the faces of a box the camera can see, as paths
    z0 = z0 || 0;
    const B = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0)], T = [P(x0, y0, z0 + h), P(x1, y0, z0 + h), P(x1, y1, z0 + h), P(x0, y1, z0 + h)];
    const faces = [];
    if (P.cam.y > y1) faces.push({ k: 1, p: poly([B[3], B[2], T[2], T[3]]), a: [x0, y1], b: [x1, y1] });
    if (P.cam.y < y0) faces.push({ k: 3, p: poly([B[0], B[1], T[1], T[0]]), a: [x1, y0], b: [x0, y0] });
    if (P.cam.x > x1) faces.push({ k: 2, p: poly([B[1], B[2], T[2], T[1]]), a: [x1, y1], b: [x1, y0] });
    if (P.cam.x < x0) faces.push({ k: 2, p: poly([B[0], B[3], T[3], T[0]]), a: [x0, y0], b: [x0, y1] });
    const all = B.concat(T), xs = all.map((p) => p.x), ys = all.map((p) => p.y);
    return { faces: faces, top: poly(T), z0: z0, h: h, bb: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)],
             d: P((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2).d };
  }
  function bands(P, b, fh, wfrac, hfrac, r) {   // windows (or glass bands) on the visible faces: warm, cool, unlit
    const out = { warm: new Path2D(), cool: new Path2D(), off: new Path2D() };
    b.faces.forEach((f) => {
      const [ax, ay] = f.a, [bx, by] = f.b, len = Math.hypot(bx - ax, by - ay), n = wfrac ? Math.max(1, Math.floor(len / 6.5)) : 1;
      const floors = Math.max(1, Math.floor((b.h - 4) / fh));
      for (let fl = 0; fl < floors; fl++) for (let j = 0; j < n; j++) {
        const t0 = wfrac ? (j + (1 - wfrac) / 2) / n : .06, t1 = wfrac ? (j + (1 + wfrac) / 2) / n : .94, z0 = b.z0 + 4 + fl * fh, z1 = z0 + fh * hfrac;
        const at = (t, z) => P(ax + (bx - ax) * t, ay + (by - ay) * t, z), q = [at(t0, z0), at(t1, z0), at(t1, z1), at(t0, z1)];
        const u = r(), path = u < .46 ? out.warm : u < .64 ? out.cool : out.off;
        path.moveTo(q[0].x, q[0].y); for (let i = 1; i < 4; i++) path.lineTo(q[i].x, q[i].y); path.closePath();
      }
    });
    return out;
  }
  const ringPts = (P, cx, cy, rad, z, sy) => Array.from({ length: 28 }, (_, i) => P(cx + rad * Math.cos(i / 28 * 6.283), cy + rad * (sy || 1) * Math.sin(i / 28 * 6.283), z || 0));

  function cityLayout(day) {
    if (day._city) return day._city;
    const feeders = Array.from(new Set(day.feeder)).sort((a, b) => (a < 0) - (b < 0) || a - b);
    const TX = 70, Y0 = 70, ROW = 78, S = 25, BW = 17, BD = 17, SET = 11, r = rng(7);
    const homes = new Array(day.meter_id.length), streets = [];
    feeders.forEach((f, i) => {
      const ms = day.feeder.map((x, m) => (x === f ? m : -1)).filter((m) => m >= 0), y = Y0 + i * ROW, per = Math.ceil(ms.length / 2);
      ms.forEach((m, j) => {
        const north = !(j % 2), x0 = TX + 26 + Math.floor(j / 2) * S + (north ? 0 : S / 2);
        homes[m] = { m: m, f: f, x0: x0, x1: x0 + BW, y0: north ? y - SET - BD : y + SET, y1: north ? y - SET : y + SET + BD,
                     h: 15 + Math.floor(r() * 3) * 9 + r() * 3, pal: (m * 7 + i) % PAL.length };
      });
      streets.push({ f: f, y: y, x0: TX, x1: TX + 26 + per * S + S / 2 + 16, n: ms.length });
    });
    const last = streets[streets.length - 1].y, XE = Math.max(...streets.map((s) => s.x1)) + 30;
    const BND = { x0: -138, x1: XE, y0: Y0 - 58, y1: last + 52 };
    const sub = { x: -78, y: Math.round((Y0 + last) / 2) + 14 }, dc = { x0: -126, y0: Y0 - 46, x1: -76, y1: Y0 + 4, h: 80 };
    const masts = {}, members = {}, used = [];
    day.concentrator_id.forEach((c, m) => { if (homes[m]) (members[c] = members[c] || []).push(homes[m]); });
    Object.keys(members).forEach((c) => {
      const hs = members[c], cx = hs.reduce((a, h) => a + (h.x0 + h.x1) / 2, 0) / hs.length, cy = hs.reduce((a, h) => a + (h.y0 + h.y1) / 2, 0) / hs.length;
      const st = streets.reduce((b, s) => (Math.abs(s.y - cy) < Math.abs(b.y - cy) ? s : b), streets[0]);
      let mx = Math.max(TX + 44, Math.min(st.x1 - 24, cx)); const my = st.y + 39;
      while (used.some((u) => Math.abs(u[1] - my) < 5 && Math.abs(u[0] - mx) < 30)) mx += 30;
      used.push([mx, my]); masts[c] = { x: mx, y: my, c: +c };
    });
    const pts = [[BND.x0, BND.y0, 0], [BND.x1, BND.y0, 0], [BND.x0, BND.y1, -18], [BND.x1, BND.y1, -18], [dc.x0, dc.y0, dc.h + 8], [dc.x1, dc.y0, dc.h + 8]];
    homes.forEach((h) => { if (h) pts.push([h.x0, h.y0, h.h], [h.x1, h.y0, h.h]); });
    Object.values(masts).forEach((ms) => pts.push([ms.x, ms.y, 56]));
    const P = camera(pts);

    // ---- the things that stand up, drawn every frame from the far ones to the near ones
    const items = [];
    homes.forEach((hm) => { if (!hm) return;
      hm.box = makeBox(P, hm.x0, hm.y0, hm.x1, hm.y1, hm.h); hm.win = bands(P, hm.box, 9, .5, .5, r);
      if (day.pv_kw[hm.m] > 0) { const i = 2.6, z = hm.h + .2; hm.pv = poly([P(hm.x0 + i, hm.y0 + i, z), P(hm.x1 - i, hm.y0 + i, z), P(hm.x1 - i, hm.y0 + BD * .5, z), P(hm.x0 + i, hm.y0 + BD * .5, z)]); }
      items.push({ k: "home", d: hm.box.d, o: hm });
    });
    Object.values(masts).forEach((ms) => {
      ms.box = makeBox(P, ms.x - 1.3, ms.y - 1.3, ms.x + 1.3, ms.y + 1.3, 52); ms.top = P(ms.x, ms.y, 55);
      ms.bars = new Path2D(); [22, 36, 48].forEach((z) => { const a = P(ms.x - 5, ms.y, z), b = P(ms.x + 5, ms.y, z); ms.bars.moveTo(a.x, a.y); ms.bars.lineTo(b.x, b.y); });
      items.push({ k: "mast", d: ms.box.d, o: ms });
    });
    dc.box = makeBox(P, dc.x0, dc.y0, dc.x1, dc.y1, dc.h); dc.glass = bands(P, dc.box, 8, 0, .3, rng(3)); dc.top = P((dc.x0 + dc.x1) / 2, (dc.y0 + dc.y1) / 2, dc.h + 6);
    items.push({ k: "dc", d: dc.box.d, o: dc });
    sub.units = [];
    [[-44, -24], [-44, 4], [-20, -24], [-20, 4]].forEach(([dx, dy]) => { const b = makeBox(P, sub.x + dx, sub.y + dy, sub.x + dx + 15, sub.y + dy + 13, 13); sub.units.push(b); items.push({ k: "unit", d: b.d, o: b }); });
    sub.meter = makeBox(P, sub.x + 10, sub.y - 9, sub.x + 28, sub.y + 9, 22); sub.top = P(sub.x + 19, sub.y, 24);
    items.push({ k: "meter", d: sub.meter.d, o: sub.meter });
    items.sort((a, b) => b.d - a.d);

    // ---- the static ground, drawn once
    const bg = document.createElement("canvas"); bg.width = CW * SS; bg.height = CH * SS;
    const g = bg.getContext("2d"); g.scale(SS, SS);
    const Q = (x0, y0, x1, y1, z) => poly([P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)]);
    const fill = (path, c) => { g.fillStyle = c; g.fill(path); };
    const sky = g.createLinearGradient(0, 0, 0, CH); sky.addColorStop(0, "#0b0920"); sky.addColorStop(1, "#060516");
    g.fillStyle = sky; g.fillRect(0, 0, CW, CH);
    g.strokeStyle = MAP.grid; g.lineWidth = 1;   // the floor under the floating city
    for (let u = BND.x0 - 480; u <= BND.x1 + 480; u += 40) { const a = P(u, BND.y0 - 360, -70), b = P(u, BND.y1 + 170, -70); g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke(); }
    for (let v = BND.y0 - 360; v <= BND.y1 + 170; v += 40) { const a = P(BND.x0 - 480, v, -70), b = P(BND.x1 + 480, v, -70); g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke(); }
    const slab = makeBox(P, BND.x0, BND.y0, BND.x1, BND.y1, 18, -18);
    slab.faces.forEach((f) => { const gr = g.createLinearGradient(0, P(0, BND.y1, 0).y, 0, P(0, BND.y1, -18).y); gr.addColorStop(0, f.k === 1 ? "#272063" : "#1d1849"); gr.addColorStop(1, "#0d0b26"); g.fillStyle = gr; g.fill(f.p); });
    fill(slab.top, MAP.ground);
    g.fillStyle = MAP.block;
    for (let i = 0; i <= streets.length; i++) {
      const ya = i ? streets[i - 1].y + 11 : BND.y0 + 10, yb = i < streets.length ? streets[i].y - 11 : BND.y1 - 10;
      if (yb > ya) g.fill(Q(TX + 11, ya, BND.x1 - 10, yb, 0));
    }
    fill(Q(BND.x0 + 10, BND.y0 + 10, TX - 11, BND.y1 - 10, 0), "#0e1020");
    const road = (x0, y0, x1, y1, horiz) => {
      fill(horiz ? Q(x0, y0 - 11, x1, y1 + 11, 0) : Q(x0 - 11, y0, x1 + 11, y1, 0), MAP.walk);
      fill(horiz ? Q(x0, y0 - 7, x1, y1 + 7, 0) : Q(x0 - 7, y0, x1 + 7, y1, 0), MAP.asphalt);
      const a = P(x0, y0, 0), b = P(x1, y1, 0);
      g.strokeStyle = MAP.lane; g.lineWidth = .9; g.setLineDash([7, 8]); g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke(); g.setLineDash([]);
    };
    road(TX, BND.y0, TX, BND.y1, false);
    streets.forEach((s) => {
      road(s.x0 + 11, s.y, s.x1, s.y, true);
      fill(poly(ringPts(P, s.x1, s.y, 15)), MAP.walk); fill(poly(ringPts(P, s.x1, s.y, 11)), MAP.asphalt);
      for (let k = -5.5; k <= 5.6; k += 2.2) fill(Q(TX + 12, s.y + k - .55, TX + 18, s.y + k + .55, 0), "rgba(230,226,255,.42)");
    });
    // beyond each street's last building: a park with a pond, or a sports field
    const trees = [];
    streets.forEach((s, i) => {
      const x0 = s.x1 + 22, x1 = BND.x1 - 14, y0 = s.y - 30, y1 = s.y + 30, w = x1 - x0;
      if (w < 50) return;
      if (i % 2) {
        fill(Q(x0, y0, x1, y1, 0), "#0f2a24");
        if (w > 120) { const pd = poly(ringPts(P, x0 + w * .62, s.y + 4, Math.min(34, w * .18), 0, .5)); fill(pd, "#0f2d4a"); g.strokeStyle = "rgba(94,231,255,.28)"; g.lineWidth = 1; g.stroke(pd); }
        for (let k = 0; k < Math.min(9, w / 26); k++) trees.push([x0 + 10 + r() * (w * .4), y0 + 8 + r() * 44]);
      } else {
        fill(Q(x0, y0, x1, y1, 0), "#10291f");
        const fx0 = x0 + 10, fx1 = Math.min(x1 - 10, x0 + 150), fp = Q(fx0, y0 + 8, fx1, y1 - 8, 0);
        g.strokeStyle = "rgba(220,240,230,.28)"; g.lineWidth = 1; g.stroke(fp);
        const a = P((fx0 + fx1) / 2, y0 + 8, 0), b = P((fx0 + fx1) / 2, y1 - 8, 0); g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
        g.stroke(poly(ringPts(P, (fx0 + fx1) / 2, s.y, 8)));
        for (let k = 0; k < 4 && fx1 + 20 < x1; k++) trees.push([fx1 + 12 + r() * (x1 - fx1 - 20), y0 + 8 + r() * 44]);
      }
    });
    trees.sort((a, b) => a[1] - b[1]).forEach(([u, v]) => {   // cone trees
      const b0 = P(u, v, 0), tp = P(u, v, 13 + r() * 6), rr = Math.abs(P(u + 4.2, v, 0).x - b0.x) + 1;
      g.fillStyle = "rgba(0,0,0,.35)"; g.beginPath(); g.ellipse(b0.x + 2, b0.y, rr, rr * .45, 0, 0, 7); g.fill();
      g.fillStyle = "#18503d"; g.beginPath(); g.moveTo(b0.x - rr, b0.y); g.lineTo(tp.x, tp.y); g.lineTo(b0.x, b0.y + rr * .35); g.closePath(); g.fill();
      g.fillStyle = "#22684f"; g.beginPath(); g.moveTo(b0.x + rr, b0.y); g.lineTo(tp.x, tp.y); g.lineTo(b0.x, b0.y + rr * .35); g.closePath(); g.fill();
    });
    // the substation yard (fenced) and the data center's plaza
    const yard = Q(sub.x - 52, sub.y - 34, sub.x + 34, sub.y + 34, 0); fill(yard, "#15122e");
    g.strokeStyle = "rgba(255,200,97,.55)"; g.lineWidth = 1; g.setLineDash([2, 3]); g.stroke(yard); g.setLineDash([]);
    const plaza = Q(dc.x0 - 10, dc.y0 - 10, dc.x1 + 10, dc.y1 + 12, 0); fill(plaza, "#121331"); g.strokeStyle = "rgba(94,231,255,.25)"; g.stroke(plaza);
    g.save(); g.shadowColor = "rgba(150,125,255,.95)"; g.shadowBlur = 16; g.strokeStyle = "rgba(175,155,255,.8)"; g.lineWidth = 1.5; g.stroke(slab.top); g.restore();

    // power cables, under the north sidewalk of each street, fed from the substation
    const cab = (pts) => { const p = new Path2D(); pts.forEach(([u, v], i) => { const q = P(u, v, 0); if (i) p.lineTo(q.x, q.y); else p.moveTo(q.x, q.y); }); return p; };
    streets.forEach((s) => { s.cable = cab([[TX - 9, s.y - 9], [s.x1 - 16, s.y - 9]]); });
    const trunk = cab([[sub.x + 28, sub.y], [TX - 9, sub.y], [TX - 9, Math.min(streets[0].y - 9, sub.y)], [TX - 9, Math.max(last - 9, sub.y)]]);
    // car routes: a loop on every street and on the avenue
    const routes = [];
    streets.forEach((s) => routes.push([[s.x0 + 16, s.y + 3.5], [s.x1 - 6, s.y + 3.5], [s.x1 - 6, s.y - 3.5], [s.x0 + 16, s.y - 3.5], [s.x0 + 16, s.y + 3.5]]));
    routes.push([[TX + 3.5, BND.y1 - 14], [TX + 3.5, BND.y0 + 14], [TX - 3.5, BND.y0 + 14], [TX - 3.5, BND.y1 - 14], [TX + 3.5, BND.y1 - 14]]);
    const cr = rng(11), cars = [];
    for (let i = 0; i < 20; i++) {
      const route = routes[i % routes.length];
      cars.push({ route: route, len: routeLen(route), speed: 16 + cr() * 14, phase: cr() * 2000, rank: cr(),
        rgb: hexRGB(["#d9d6f2", "#8a93c9", "#c78bd6", "#6fb3c9", "#e0c27a", "#c46a8a", "#9ea6d8"][Math.floor(cr() * 7)]) });
    }
    day._city = { homes: homes, streets: streets, masts: masts, sub: sub, dc: dc, items: items, bg: bg, cars: cars, P: P, trunk: trunk, TX: TX };
    return day._city;
  }
  function routeLen(route) { let l = 0; for (let i = 1; i < route.length; i++) l += Math.hypot(route[i][0] - route[i - 1][0], route[i][1] - route[i - 1][1]); return l; }
  function along(route, len, d) {
    d = ((d % len) + len) % len;
    for (let i = 1; i < route.length; i++) {
      const [x0, y0] = route[i - 1], [x1, y1] = route[i], L = Math.hypot(x1 - x0, y1 - y0);
      if (d <= L) return { x: x0 + (x1 - x0) * d / L, y: y0 + (y1 - y0) * d / L, dx: (x1 - x0) / L, dy: (y1 - y0) / L };
      d -= L;
    }
    return { x: route[0][0], y: route[0][1], dx: 1, dy: 0 };
  }

  const NIGHT = .62, darkness = (h) => (h < 5 ? NIGHT : h < 7.5 ? NIGHT * (7.5 - h) / 2.5 : h < 17.5 ? 0 : h < 20.5 ? NIGHT * (h - 17.5) / 3 : NIGHT);
  const traffic = (h) => Math.max(.25, Math.exp(-((h - 8) ** 2) / 3), Math.exp(-((h - 17.5) ** 2) / 5), h > 7 && h < 21 ? .55 : 0) * (h < 5 ? .5 : 1);
  const cities = [];
  const rgba = (hex, a) => "rgba(" + parseInt(hex.slice(1, 3), 16) + "," + parseInt(hex.slice(3, 5), 16) + "," + parseInt(hex.slice(5, 7), 16) + "," + a + ")";
  const qpt = (a, c, b, u) => ({ x: (1 - u) * (1 - u) * a.x + 2 * (1 - u) * u * c.x + u * u * b.x, y: (1 - u) * (1 - u) * a.y + 2 * (1 - u) * u * c.y + u * u * b.y });

  function City(el) {
    el.innerHTML = '<div class="city"><canvas role="img"></canvas></div><div class="callout" aria-live="polite"></div>';
    const cv = el.querySelector("canvas"), co = el.querySelector(".callout"), dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = CW * dpr; cv.height = CH * dpr;
    const ctx = cv.getContext("2d");
    const self = { el: el, cv: cv, ctx: ctx, co: co, dpr: dpr, st: null, since: {}, lit: {}, last: 0 };
    const toMap = (ev) => { const b = cv.getBoundingClientRect(); return { x: (ev.clientX - b.left) * CW / b.width, y: (ev.clientY - b.top) * CH / b.height }; };
    const hit = (p) => {
      if (!self.st) return null;
      let best = null;
      self.st.L.homes.forEach((h) => { if (!h) return; const b = h.box.bb;
        if (p.x >= b[0] && p.x <= b[2] && p.y >= b[1] && p.y <= b[3] && (!best || h.box.d < best.box.d)) best = h; });
      return best;
    };
    cv.addEventListener("mousemove", (ev) => {
      const h = hit(toMap(ev));
      self.hover = h ? h.m : null;
      cv.classList.toggle("hand", !!(h && self.st.state[h.m].g));
      if (!h) { tip.style.display = "none"; return; }
      const s = self.st, m = h.m, day = s.day, st = s.state[m];
      tip.style.display = "block"; tip.style.left = ev.clientX + 14 + "px"; tip.style.top = ev.clientY + 14 + "px";
      tip.innerHTML = "<b>Home " + esc(day.meter_id[m]) + "</b> &middot; feeder " + day.feeder[m] + " &middot; concentrator " + day.concentrator_id[m] +
        (day.pv_kw[m] > 0 ? " &middot; rooftop solar " + fmt(day.pv_kw[m], 1) + " kW" : "") + "<br>Data: " + esc(st.text) +
        (s.powered && !s.powered[m] ? '<br><span style="color:#ff9fb2">No power: the event you caused</span>' : "") + (st.g ? "<br><i>Click for SHAHID's evidence</i>" : "");
    });
    cv.addEventListener("mouseleave", () => { tip.style.display = "none"; self.hover = null; });
    cv.addEventListener("click", (ev) => { const h = hit(toMap(ev)); if (h && self.st.state[h.m].g && self.st.onGroup) self.st.onGroup(self.st.state[h.m].g); });
    self.set = (day, c, opts) => {
      const L = cityLayout(day), lags = lagsAt(day, c), hi = new Set(opts.highlight || []), now = performance.now();
      if (!self.st || self.st.day !== day) { self.since = {}; self.lit = {}; }
      const state = day.meter_id.map((_, m) => meterState(day, m, c, lags[m]));
      state.forEach((st, m) => { if (!self.st || self.st.day !== day || self.st.state[m].key !== st.key) self.since[m] = now; });
      const sending = {};
      state.forEach((st, m) => { if (st.key === "ok") sending[day.concentrator_id[m]] = (sending[day.concentrator_id[m]] || 0) + 1; });
      let powered = null, blocked = null;
      const ev = opts.truth;
      if (ev) {
        const start = Math.round(ev.hour * 4), on = c > start && c <= start + (ev.duration_steps || 4), aff = new Set(C.affectedMeters(day, ev));
        if (ev.type === "outage") powered = day.meter_id.map((_, m) => !(on && aff.has(m)));
        if (ev.type === "comms_failure" && ev.concentrator !== undefined && on) blocked = ev.concentrator;
      }
      const tr = day.trace[Math.max(0, Math.min(95, c - 1))];
      self.st = { day: day, c: c, L: L, state: state, hi: hi, powered: powered, blocked: blocked, onGroup: opts.onGroup, sending: sending,
                  tkwh: tr.transformer_kwh, reporting: tr.n_reporting, tset: now, playing: !!opts.playing, speed: opts.speed || 170 };
      cv.setAttribute("aria-label", "City map at " + C.clock(c) + ": " + self.st.reporting + " of " + day.meter_id.length + " homes reporting; transformer meter " + fmt(tr.transformer_kwh, 1) + " kWh");
    };
    self.callout = (html, cls, onGo) => {
      if (co._html !== html || co._cls !== cls) { co.className = "callout " + (cls || ""); co.innerHTML = html; co._html = html; co._cls = cls; }
      const b = co.querySelector(".go"); if (b) b.onclick = onGo || null;
    };
    const comet = (x, a, c, b, u, col, w) => {   // a short light travelling along a curve
      for (let k = 0; k < 7; k++) { const u0 = u - .07 * (k + 1) / 7, u1 = u - .07 * k / 7; if (u0 < 0) break;
        const p0 = qpt(a, c, b, u0), p1 = qpt(a, c, b, u1); x.strokeStyle = rgba(col, .95 * (1 - k / 7)); x.lineWidth = w * (1 - k / 9);
        x.beginPath(); x.moveTo(p0.x, p0.y); x.lineTo(p1.x, p1.y); x.stroke(); }
    };
    self.draw = (t) => {
      const s = self.st; if (!s) return;
      const L = s.L, P = L.P, x = ctx, now = performance.now(), dt = Math.min(.1, (now - (self.last || now)) / 1000);
      self.last = now;
      // smooth clock: while playing, the light and the traffic move on between two 15-min steps
      const frac = s.playing ? Math.min(1, (now - s.tset) / s.speed) : .5, h = (s.c + frac) / 4, dark = darkness(h), nk = Math.min(1, dark / NIGHT);
      x.setTransform(self.dpr, 0, 0, self.dpr, 0, 0);
      x.drawImage(L.bg, 0, 0, CW, CH);
      if (dark > 0) { x.fillStyle = "rgba(4,3,20," + (dark * .85) + ")"; x.fillRect(0, 0, CW, CH); }
      const deadF = new Set();
      if (s.powered) L.streets.forEach((st) => { if (s.day.feeder.some((f, m) => f === st.f && !s.powered[m])) deadF.add(st.f); });
      // power flowing in the cables (a cut street's cable turns red and stops)
      x.lineCap = "round";
      const cable = (path, dead) => {
        x.strokeStyle = dead ? "rgba(255,77,109,.25)" : rgba(MAP.power, .16); x.lineWidth = 4; x.setLineDash([]); x.stroke(path);
        x.strokeStyle = dead ? "rgba(255,77,109,.85)" : rgba(MAP.power, .9); x.lineWidth = 1.4; x.setLineDash(dead ? [3, 4] : [6, 12]); x.lineDashOffset = dead ? 0 : -t * 26; x.stroke(path);
      };
      cable(L.trunk, false); L.streets.forEach((st) => cable(st.cable, deadF.has(st.f))); x.setLineDash([]); x.lineDashOffset = 0;
      // cars (more at rush hours), headlights at night
      const active = Math.round(L.cars.length * traffic(h)), carList = [];
      L.cars.forEach((car) => { if (car.rank * L.cars.length >= active) return; const p = along(car.route, car.len, car.phase + t * car.speed); carList.push({ car: car, p: p, d: P(p.x, p.y, 0).d }); });
      carList.sort((a, b) => b.d - a.d);
      if (dark > .08) { x.globalCompositeOperation = "lighter";
        carList.forEach(({ p }) => { const nx = -p.dy, ny = p.dx, f0 = [p.x + p.dx * 4.6, p.y + p.dy * 4.6];
          const q = [P(f0[0] + nx * 2, f0[1] + ny * 2, 0), P(f0[0] + p.dx * 22 + nx * 7, f0[1] + p.dy * 22 + ny * 7, 0), P(f0[0] + p.dx * 22 - nx * 7, f0[1] + p.dy * 22 - ny * 7, 0), P(f0[0] - nx * 2, f0[1] - ny * 2, 0)];
          x.fillStyle = "rgba(255,230,180," + (.22 * nk) + ")"; x.fill(poly(q)); });
        x.globalCompositeOperation = "source-over"; }
      carList.forEach(({ car, p }) => {
        const ax = Math.abs(p.dx) > Math.abs(p.dy), bx = ax ? 4.6 : 2.2, by = ax ? 2.2 : 4.6;
        const body = makeBox(P, p.x - bx, p.y - by, p.x + bx, p.y + by, 2.4, .4), sh = [mixc(car.rgb, .1 + dark * .5), mixc(car.rgb, .35 + dark * .45), mixc(car.rgb, .5 + dark * .4)];
        body.faces.forEach((f) => { x.fillStyle = f.k === 1 ? sh[1] : sh[2]; x.fill(f.p); }); x.fillStyle = sh[0]; x.fill(body.top);
        const cb = makeBox(P, p.x - bx * .55 - p.dx * .8, p.y - by * .55 - p.dy * .8, p.x + bx * .55 - p.dx * .8, p.y + by * .55 - p.dy * .8, 1.7, 2.8);
        cb.faces.forEach((f) => { x.fillStyle = "#1b1b3c"; x.fill(f.p); }); x.fillStyle = mixc(car.rgb, .25 + dark * .5); x.fill(cb.top);
        if (dark > .08) { const tl = P(p.x - p.dx * 4.8, p.y - p.dy * 4.8, 1.6); x.fillStyle = "rgba(255,77,109," + nk + ")"; x.fillRect(tl.x - 1.2, tl.y - .8, 2.4, 1.6); }
      });
      // buildings, masts, the data center and the substation, far to near
      const cols = PALRGB.map((p) => p.map((c) => mixc(c, dark * .55))), winDay = "rgba(150,190,255," + (.05 + .24 * (1 - nk)) + ")";
      L.items.forEach((it) => {
        const o = it.o;
        if (it.k === "home") {
          const b = o.box, st = s.state[o.m], cut = s.powered && !s.powered[o.m];
          const target = cut ? 0 : 1, cur = self.lit[o.m] == null ? target : self.lit[o.m], v = cur + (target - cur) * Math.min(1, dt * 4); self.lit[o.m] = v;
          const pc = cols[o.pal];
          b.faces.forEach((f) => { x.fillStyle = pc[f.k]; x.fill(f.p); });
          if (v < .99) { x.fillStyle = "rgba(3,2,12," + ((1 - v) * .5) + ")"; b.faces.forEach((f) => x.fill(f.p)); }
          x.fillStyle = v > .5 ? winDay : "rgba(4,3,14,.7)"; x.fill(o.win.warm); x.fill(o.win.cool); x.fill(o.win.off);
          if (dark > .04 && v > .02) { x.globalAlpha = v * nk; x.fillStyle = "#ffcf7f"; x.fill(o.win.warm); x.fillStyle = "#d8e6ff"; x.fill(o.win.cool); x.globalAlpha = 1; }
          x.fillStyle = pc[0]; x.fill(b.top);
          if (o.pv) { x.fillStyle = "#24519f"; x.fill(o.pv); }
          // SHAHID's view of this home, on its roof
          const col = COLOR[st.key], age = Math.min(1, (now - (self.since[o.m] || 0)) / 450);
          if (st.key === "ok") { x.strokeStyle = rgba(COLOR.ok, .5); x.lineWidth = 1; x.stroke(b.top); }
          else if (st.key === "late") { x.strokeStyle = rgba(col, .9); x.lineWidth = 1.3; x.stroke(b.top); }
          else if (st.key === "silent") { x.fillStyle = "rgba(8,6,20,.5)"; x.fill(b.top); x.strokeStyle = "rgba(160,150,200,.25)"; x.lineWidth = 1; x.stroke(b.top); }
          else if (st.key === "forming") { x.fillStyle = rgba(col, .18 + .3 * Math.abs(Math.sin(t * 3))); x.fill(b.top); x.strokeStyle = col; x.lineWidth = 1.4; x.stroke(b.top); }
          else { x.fillStyle = rgba(col, .6 * age); x.fill(b.top); x.save(); x.globalAlpha = age; x.shadowColor = col; x.shadowBlur = 12; x.strokeStyle = col; x.lineWidth = 1.8; x.stroke(b.top); x.restore(); }
          if (s.hi.has(o.m) || self.hover === o.m) { x.strokeStyle = "#ffffff"; x.lineWidth = 2; x.stroke(b.top); }
        } else if (it.k === "mast") {
          const bad = s.blocked === o.c;
          o.box.faces.forEach((f) => { x.fillStyle = f.k === 1 ? "#8d89bb" : "#6a6793"; x.fill(f.p); });
          x.strokeStyle = "#9c98cc"; x.lineWidth = 1; x.stroke(o.bars);
          x.fillStyle = bad ? "#ff4d6d" : (Math.floor(t * 1.4 + o.c) % 2) ? "#ff4d6d" : "#6e2440"; x.beginPath(); x.arc(o.top.x, o.top.y, 2.2, 0, 7); x.fill();
          if (bad) { x.strokeStyle = "#ff4d6d"; x.lineWidth = 2.6; x.save(); x.shadowColor = "#ff4d6d"; x.shadowBlur = 10;
            x.beginPath(); x.moveTo(o.top.x - 8, o.top.y - 16); x.lineTo(o.top.x + 8, o.top.y); x.moveTo(o.top.x + 8, o.top.y - 16); x.lineTo(o.top.x - 8, o.top.y); x.stroke(); x.restore(); }
        } else if (it.k === "dc") {
          o.box.faces.forEach((f) => { x.fillStyle = f.k === 1 ? "#1f2155" : "#17183f"; x.fill(f.p); });
          x.fillStyle = rgba(MAP.data, .3 + .12 * Math.sin(t * 1.6)); x.fill(o.glass.warm); x.fill(o.glass.cool); x.fill(o.glass.off);
          x.fillStyle = "#262863"; x.fill(o.box.top);
          x.save(); x.shadowColor = MAP.data; x.shadowBlur = 14; x.strokeStyle = rgba(MAP.data, .85); x.lineWidth = 1.5; x.stroke(o.box.top); x.restore();
        } else {
          const meter = it.k === "meter";
          o.faces.forEach((f) => { x.fillStyle = f.k === 1 ? (meter ? "#4a3a5e" : "#3a3561") : (meter ? "#3a2e4c" : "#2b2750"); x.fill(f.p); });
          x.fillStyle = meter ? "#5a4870" : "#4a4579"; x.fill(o.top);
          x.save(); if (meter) { x.shadowColor = MAP.power; x.shadowBlur = 12; }
          x.strokeStyle = rgba(MAP.power, meter ? .95 : .45); x.lineWidth = meter ? 1.6 : 1; x.stroke(o.top); x.restore();
        }
      });
      // in the air: every mast sends its homes' readings to the data center; the transformer meter sends its own (the witness)
      x.lineCap = "round";
      Object.values(L.masts).forEach((ms) => {
        const bad = s.blocked === ms.c, a = ms.top, b = L.dc.top, c = { x: (a.x + b.x) / 2, y: Math.min(a.y, b.y) - 70 };
        x.strokeStyle = bad ? "rgba(255,77,109,.4)" : rgba(MAP.data, .16); x.lineWidth = 1; x.setLineDash(bad ? [4, 4] : []);
        x.beginPath(); x.moveTo(a.x, a.y); x.quadraticCurveTo(c.x, c.y, b.x, b.y); x.stroke(); x.setLineDash([]);
        if (!bad && s.sending[ms.c]) comet(x, a, c, b, (t / 2.8 + ms.c * .23) % 1, MAP.data, 2.4);
      });
      { const a = L.sub.top, b = L.dc.top, c = { x: (a.x + b.x) / 2 + 40, y: Math.min(a.y, b.y) - 30 };
        x.strokeStyle = rgba(MAP.power, .3); x.lineWidth = 1.2; x.setLineDash([3, 5]); x.beginPath(); x.moveTo(a.x, a.y); x.quadraticCurveTo(c.x, c.y, b.x, b.y); x.stroke(); x.setLineDash([]);
        comet(x, a, c, b, (t / 2.2) % 1, MAP.power, 2.8); }
      x.lineCap = "butt";
      // labels as glass chips
      const chip = (text, cx, cy, fg, border, align) => {
        x.font = "600 11px 'Segoe UI Variable Text','Segoe UI',system-ui,sans-serif";
        const w = x.measureText(text).width + 16, x0 = Math.max(4, Math.min(CW - w - 4, align === "center" ? cx - w / 2 : align === "right" ? cx - w : cx));
        x.fillStyle = MAP.chip; rrect(x, x0, cy - 9, w, 18, 9); x.fill();
        x.strokeStyle = border; x.lineWidth = 1; rrect(x, x0, cy - 9, w, 18, 9); x.stroke();
        x.fillStyle = fg; x.textBaseline = "middle"; x.textAlign = "left"; x.fillText(text, x0 + 8, cy + .5);
      };
      L.streets.forEach((st) => { const dead = deadF.has(st.f), p = P(L.TX - 15, st.y, 0);
        chip((st.f < 0 ? "OTHER" : "FEEDER " + st.f) + " · " + st.n + (st.n === 1 ? " home" : " homes") + (dead ? " · NO POWER" : ""), p.x, p.y,
          dead ? "#ffb3c1" : MAP.ink, dead ? "rgba(255,77,109,.75)" : "rgba(160,140,255,.4)", "right"); });
      const sl = P(L.sub.x - 9, L.sub.y + 46, 0); chip("TRANSFORMER METER", sl.x, sl.y, "#ffe1a6", "rgba(255,200,97,.6)", "center");
      x.font = "700 16px 'Cascadia Code',Consolas,monospace"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillStyle = "#ffd27a";
      x.shadowColor = "rgba(255,200,97,.85)"; x.shadowBlur = 12; x.fillText(fmt(s.tkwh, 1) + " kWh", L.sub.top.x, L.sub.top.y - 26); x.shadowBlur = 0;
      const dl = P((L.dc.x0 + L.dc.x1) / 2, L.dc.y1 + 22, 0); chip("DATA CENTER", dl.x, dl.y, MAP.ink, "rgba(94,231,255,.5)", "center");
      x.font = "700 12.5px 'Segoe UI Variable Text','Segoe UI',system-ui,sans-serif";
      const txt = s.reporting + " / " + s.day.meter_id.length + " homes sending data", w = x.measureText(txt).width + 36;
      x.fillStyle = MAP.chip; rrect(x, CW - w - 18, CH - 44, w, 26, 13); x.fill(); x.strokeStyle = "rgba(94,231,255,.45)"; x.lineWidth = 1; rrect(x, CW - w - 18, CH - 44, w, 26, 13); x.stroke();
      x.fillStyle = "#38f5a8"; x.beginPath(); x.arc(CW - w - 3, CH - 31, 3.4, 0, 7); x.fill();
      x.fillStyle = MAP.ink; x.textBaseline = "middle"; x.textAlign = "left"; x.fillText(txt, CW - w + 7, CH - 30.5);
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
    el.innerHTML = items.map((x) => '<span><i style="background:' + COLOR[x[0]] + '"></i>' + x[1] + "</span>").join("") +
      '<span><i style="background:#5ee7ff"></i>a reading on its way</span><span><i style="background:#ffc861"></i>power, and the transformer meter\'s own reading</span>';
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
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b7bff" stop-opacity=".28"/><stop offset="1" stop-color="#8b7bff" stop-opacity="0"/></linearGradient></defs>';
    const step = ymax - ymin > 40 ? 20 : ymax - ymin > 16 ? 5 : 2;
    for (let v = Math.ceil(ymin / step) * step; v <= ymax; v += step) s +='<line class="axis" x1="' + l + '" x2="' + (W - r) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text x="' + (l - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    for (let h = 0; h <= 24; h += 3) s += '<text x="' + X(Math.min(95, h * 4)) + '" y="' + (H - 8) + '" text-anchor="middle">' + String(h).padStart(2, "0") + ":00</text>";
    s += '<path d="' + under + '" fill="url(#' + gid + ')"/>';
    s += '<path d="' + area + '" fill="rgba(232,121,249,.30)"/>';
    s += '<path d="' + line("transformer_kwh") + '" fill="none" stroke="#e8eefc" stroke-width="2" style="filter:drop-shadow(0 0 3px rgba(232,238,252,.45))"/>';
    s += '<path d="' + line("reporting_meters_kwh") + '" fill="none" stroke="#5ee7ff" stroke-width="2" style="filter:drop-shadow(0 0 4px rgba(94,231,255,.6))"/>';
    (opts && opts.groups || []).forEach((g) => {
      const st = C.groupStatus(day, g, c, K);
      if (st === "hidden") return;
      const col = st === "decided" ? COLOR[kindOf(g)] : COLOR.forming;
      s += '<line x1="' + X(g.times.onset) + '" x2="' + X(g.times.onset) + '" y1="' + t + '" y2="' + (H - b) + '" stroke="' + col + '" stroke-dasharray="3 3"/>';
      if (st === "decided") s += '<circle cx="' + X(Math.min(95, g.times.decided)) + '" cy="' + (t + 6) + '" r="5" fill="' + col + '"/>';
    });
    s += '<rect x="' + X(c) + '" y="' + t + '" width="' + Math.max(0, W - r - X(c)) + '" height="' + (H - t - b) + '" fill="#0a0820" opacity=".6"/>';
    s += '<line x1="' + X(c) + '" x2="' + X(c) + '" y1="' + (t - 4) + '" y2="' + (H - b) + '" stroke="#fff" stroke-width="1.5"/>';
    s += '<text x="' + (l + 4) + '" y="' + (t + 10) + '" style="font-size:10.5px">kWh per 15 min</text></svg>';
    s += '<div class="legend"><span><i style="background:#e8eefc"></i>transformer meter (the witness)</span><span><i style="background:#5ee7ff"></i>meters still reporting</span>' +
      '<span><i style="background:rgba(232,121,249,.7)"></i>unexplained energy: counted at the transformer, missing from the reports</span></div>';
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
    s += '<line x1="' + l + '" x2="' + (W - r) + '" y1="' + (H - b) + '" y2="' + (H - b) + '" stroke="#2e2a5a"/>';
    s += '<path d="' + curve(0, ev.sd_O) + '" fill="rgba(255,77,109,.18)" stroke="#ff4d6d" stroke-width="1.6"/>';
    s += '<path d="' + curve(ev.M, ev.sd_C) + '" fill="rgba(59,201,255,.16)" stroke="#3bc9ff" stroke-width="1.6"/>';
    s += '<text x="' + X(0) + '" y="' + (H - b + 13) + '" text-anchor="middle">0: if power was lost</text>';
    s += '<text x="' + X(ev.M) + '" y="' + (H - b + 13) + '" text-anchor="middle">' + fmt(ev.M) + " kWh: if only data was lost</text>";
    s += '<line x1="' + X(rNow) + '" x2="' + X(rNow) + '" y1="' + (t - 6) + '" y2="' + (H - b) + '" stroke="#fff" stroke-width="2.5"/>';
    s += '<text x="' + X(rNow) + '" y="' + (t - 1) + '" text-anchor="middle" style="fill:#fff;font-weight:700">observed ' + fmt(rNow) + "</text>";
    if (rIf != null) s += '<line x1="' + X(rIf) + '" x2="' + X(rIf) + '" y1="' + t + '" y2="' + (H - b) + '" stroke="#ffd166" stroke-width="2" stroke-dasharray="4 3"/>';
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
      drawNet($(cfg.net), day, c, { highlight: cfg.highlight ? cfg.highlight() : [], truth: cfg.truth ? cfg.truth() : null, groups: self.bigGroups(), playing: !!self.timer, speed: cfg.speed || 170, onGroup: (g) => { self.select(g); if (cfg.detail) setTimeout(() => $(cfg.detail).scrollIntoView({ behavior: "smooth", block: "start" }), 30); } });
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
    slider: "slider-watch", play: "play-watch", clock: "clock-watch", net: "net-watch", chart: "chart-watch", legend: "legend-watch", detail: "detail-watch",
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
    slider: "slider-attack", play: "play-attack", clock: "clock-attack", net: "net-attack", chart: "chart-attack", legend: "legend-attack", detail: "detail-attack",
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
  $("atk-go").addEventListener("click", (e) => {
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
    if (e && e.isTrusted) $("atk-stage").scrollIntoView({ behavior: "smooth", block: "start" });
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
