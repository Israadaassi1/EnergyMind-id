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

  const COLOR = { ok: "#34d399", late: "#fbbf24", silent: "#334155", outage: "#f87171", comms: "#60a5fa", uncertain: "#c4b5fd", withheld: "#94a3b8", forming: "#fbbf24" };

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

  // decoration only: animations keep their phase across re-renders (a negative delay from the wall clock)
  const phase = (period) => "animation-delay:-" + ((performance.now() / 1000) % period).toFixed(3) + "s";
  function drawNet(el, day, c, opts) {
    const L = layout(day), lags = lagsAt(day, c), hi = new Set(opts && opts.highlight || []);
    const tr = day.trace[Math.max(0, Math.min(95, c - 1))];
    const gid = el.id + "-txg";
    let s = '<svg class="net" viewBox="0 0 ' + L.W + " " + L.H + '" role="img" aria-label="Network: transformer and smart meters by feeder">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#134e4a"/><stop offset="1" stop-color="#0c2a3d"/></linearGradient></defs>';
    const midY = (L.rows[0].y + L.rows[L.rows.length - 1].y) / 2;
    s += '<line class="bus" x1="80" y1="' + L.rows[0].y + '" x2="80" y2="' + L.rows[L.rows.length - 1].y + '"/>';
    s += '<line class="bus" x1="54" y1="' + midY + '" x2="80" y2="' + midY + '"/>';
    s += '<line class="flow" style="' + phase(1.3) + '" x1="54" y1="' + midY + '" x2="80" y2="' + midY + '"/>';
    s += '<rect class="ring" style="' + phase(2.4) + '" x="6" y="' + (midY - 24) + '" width="48" height="48" rx="9"/>';
    s += '<rect class="tx" fill="url(#' + gid + ')" x="6" y="' + (midY - 24) + '" width="48" height="48" rx="9"/>' +
      '<text x="30" y="' + (midY - 3) + '" text-anchor="middle" style="fill:#5eead4;font-weight:700;font-size:13px">T</text>' +
      '<text x="30" y="' + (midY + 13) + '" text-anchor="middle" style="fill:#e8eefc;font-size:10px">' + fmt(tr.transformer_kwh, 1) + " kWh</text>" +
      '<text x="30" y="' + (midY + 38) + '" text-anchor="middle">witness</text>';
    L.rows.forEach((r) => {
      s += '<line class="bus" x1="80" y1="' + r.y + '" x2="' + (r.x1 + 6) + '" y2="' + r.y + '"/>';
      s += '<line class="flow" style="' + phase(1.3) + '" x1="80" y1="' + r.y + '" x2="' + (r.x1 + 6) + '" y2="' + r.y + '"/>';
      s += '<text x="88" y="' + (r.y - 9) + '">' + (r.f < 0 ? "other" : "feeder " + r.f) + " &middot; " + r.meters.length + "</text>";
    });
    for (let m = 0; m < day.meter_id.length; m++) {
      const p = L.pos[m]; if (!p) continue;
      const st = meterState(day, m, c, lags[m]);
      const sel = hi.has(m) ? " sel" : "";
      const anim = st.key === "forming" || st.key === "late" ? ' style="' + phase(1.1) + '"' : "";
      s += '<g transform="translate(' + p.x.toFixed(1) + "," + p.y + ')"><path class="house st-' + st.key + sel + '"' + anim + ' data-m="' + m + '" data-st="' + esc(st.text) +
        '" d="M-5.5,1.5 L0,-4.5 L5.5,1.5 L5.5,7 L-5.5,7 Z" fill="' + COLOR[st.key] + '"/>' +
        (day.pv_kw[m] > 0 ? '<circle cx="4" cy="-6" r="2" fill="#fde047"/>' : "") + "</g>";
    }
    s += "</svg>";
    el.innerHTML = s;
    el.querySelectorAll(".house").forEach((h) => {
      h.addEventListener("mousemove", (ev) => {
        const m = +h.dataset.m;
        tip.style.display = "block"; tip.style.left = ev.clientX + 12 + "px"; tip.style.top = ev.clientY + 12 + "px";
        tip.innerHTML = "<b>" + esc(day.meter_id[m]) + "</b> &middot; feeder " + day.feeder[m] + " &middot; concentrator " + day.concentrator_id[m] +
          (day.pv_kw[m] > 0 ? " &middot; rooftop PV " + fmt(day.pv_kw[m], 1) + " kW" : "") + "<br>" + esc(h.dataset.st);
      });
      h.addEventListener("mouseleave", () => { tip.style.display = "none"; });
      h.addEventListener("click", () => {
        const st = meterState(day, +h.dataset.m, c, lagsAt(day, c)[+h.dataset.m]);
        if (st.g && opts && opts.onGroup) opts.onGroup(st.g);
      });
    });
  }

  function legend(el) {
    const items = [["ok", "reporting"], ["late", "reading late"], ["silent", "silent"], ["forming", "silent group, evidence forming"],
      ["outage", "verdict: power lost"], ["comms", "verdict: only data lost"], ["uncertain", "not sure: a person decides"], ["withheld", "verdict withheld"]];
    el.innerHTML = items.map((x) => '<span><i style="background:' + COLOR[x[0]] + '"></i>' + x[1] + "</span>").join("") +
      '<span><i style="background:#fde047;border-radius:50%"></i>rooftop PV</span>';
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
      s += "<h3>The evidence</h3>";
      s += '<div class="stat"><div><b>' + fmt(ev.R) + ' kWh</b><span>unexplained energy at the transformer</span></div><div><b>' + fmt(ev.M) +
        ' kWh</b><span>usual use of the silent meters</span></div><div><b>&plusmn;' + fmt(ev.sd_O) + '</b><span>spread if power was lost</span></div><div><b>&plusmn;' +
        fmt(ev.sd_C) + "</b><span>spread if only data was lost</span></div></div>";
      s += '<div id="bal">' + balanceSvg(ev, ev.R, null) + "</div>";
      s += "<h3>Evidence strength for &ldquo;only data lost&rdquo;: " + fmt(post, 3) + "</h3>" + '<div id="bar">' + strengthBar(post, null) + "</div>";
      s += '<p class="note">A score from zero to one, not a frequency.</p>';
      s += '<div class="whatif"><b>What if the transformer had counted a different amount?</b><input type="range" id="wi" aria-label="What-if unexplained energy">' +
        '<div id="wi-out" class="sub">Drag the slider.</div><div class="note">Computed in your browser with the frozen detector\'s formula and parameters ' +
        "(Student-t, " + P.t_df + " degrees of freedom, abstention band " + P.abstain_band + "), tested against the Python code. SHAHID's logged decision is the one above.</div></div>";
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
      drawNet($(cfg.net), day, c, { highlight: cfg.highlight ? cfg.highlight() : [], onGroup: (g) => { self.select(g); } });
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
