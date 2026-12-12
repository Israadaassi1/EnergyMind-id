// The console's views in the stage (Situation, Queues, Trace, Audit, Trust, Collective, Evaluation) and two story
// pages (How it works, Results). The text comes from stage/pages_export.py, which runs the console's own code
// (ui/state.py, ui/panels/*, ui/theme.py formats) or reads a stamped results file; this file places it. Actions that
// write the operator log (approve, override, defer, escalate) belong to the running console: the pages link to it.
import { ICONS, ICON_EM } from "./icons.js";
import { fitAll, sentences } from "./fit.js";

export const TABS = [  // the console's icon rail (ui/theme.py VIEWS, then Evaluation), then the story pages
  ["situation", "Situation", "dashboard"], ["queues", "Queues", "inbox"], ["network", "Network", "hub"],
  ["trace", "Trace", "show_chart"], ["audit", "Audit", "receipt_long"], ["trust", "Trust", "shield_person"],
  ["collective", "Collective", "share"], ["evaluation", "Evaluation", "science"],
  null, ["how", "How it works", "account_tree"], ["results", "Results", "bar_chart"],
];
const VIEW = { situation: "Situation", queues: "Queues", network: "Network", trace: "Trace", audit: "Audit", trust: "Trust", collective: "Collective", evaluation: "Situation" };
const LANE_ICON = { OUTAGE: "power_off", UNCERTAIN: "help", COMMS_FAILURE: "signal_wifi_off", PROVISIONAL: "hourglass_top", AUDIT: "fact_check",
  SUPERVISOR: "supervisor_account", METER_HEALTH: "electric_meter", PLANNED: "event_note", FLAGS: "flag" };
const GLYPH = { OUTAGE: "power_off", UNCERTAIN: "help", COMMS_FAILURE: "signal_wifi_off", UNSUPPORTED: "block", UPSTREAM: "electric_bolt" };
const QUEUES = ["OUTAGE", "UNCERTAIN", "COMMS_FAILURE"], LANES = ["PROVISIONAL", "AUDIT", "SUPERVISOR", "METER_HEALTH"], OPTIONAL = ["PLANNED", "FLAGS"];
const COL = { OUTAGE: "#fb7185", UNCERTAIN: "#fbbf24", COMMS_FAILURE: "#22d3ee", UNSUPPORTED: "#a8b3c7", UPSTREAM: "#a8b3c7",
  TEXT: "#e8edf7", FAINT: "#8592a8", ABSTAIN: "#475569", OK: "#34d399" };
const TITLE = { OUTAGE: "Outage verdict", UNCERTAIN: "Uncertain — abstained", COMMS_FAILURE: "Communication-failure verdict",
  UNSUPPORTED: "Unsupported — no verdict given", UPSTREAM: "Upstream item — no verdict given" };

export const icon = (name, cls = "ic") => `<svg class="${cls}" viewBox="0 0 ${ICON_EM} ${ICON_EM}" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;

export function initPages(ctx) {
  const { ui, PROJECT, SCENARIOS, esc, hhmm, SHORT } = ctx;
  const $ = (s) => document.querySelector(s);
  const P = PROJECT;
  const pg = { tab: "network", lane: "OUTAGE", evaluation: false, run: null, trusteval: false, part: "ev" };
  const day = () => ui.sc.pages, at = () => day().cursor[ui.ci], str = (i) => day().strings[i];
  const frameG = (gi) => ui.sc.frames[ui.ci].g.find((x) => x.g === gi);

  // ------------------------------------------------------------ the rail
  const rail = $("#rail");
  rail.innerHTML = `<button id="inject-rail" title="Live injection: choose what fails (I)" aria-label="Live injection">${icon("bolt")}<span>Inject</span></button><i class="sep"></i>` + TABS.map((t) => t ? `<button data-tab="${t[0]}" title="${t[1]}" aria-label="${t[1]}">${icon(t[2])}<span>${t[1]}</span></button>`
    : `<i class="sep"></i>`).join("");
  rail.onclick = (e) => { const b = e.target.closest("button[data-tab]"); if (b) show(b.dataset.tab); };

  function show(tab) {
    if (!TABS.some((t) => t && t[0] === tab)) tab = "network";
    pg.tab = tab;
    for (const b of rail.querySelectorAll("button")) b.classList.toggle("on", b.dataset.tab === tab);
    document.body.classList.toggle("paged", tab !== "network");
    $("#page").hidden = tab === "network";
    if (location.hash.slice(1) !== tab) history.replaceState(null, "", "#" + tab);
    refresh();
    $("#page").scrollTop = 0;
  }
  addEventListener("resize", () => refresh());
  addEventListener("hashchange", () => show(location.hash.slice(1)));

  // ------------------------------------------------------------ the console link
  function consoleLink(view, label = "Open in the operator console") {
    const served = location.pathname.includes("/app/static/");
    const c = Math.min(ui.ci, 95);
    if (!served) return `<div class="console-note">${icon("open_in_new")}<span>${esc(label)}: run <code>python -m streamlit run ui/app.py</code>
      and open the day <b>${esc(ui.name)}</b> at <b>${hhmm(c)}</b>, view ${esc(view)}. Opened from the console, this page links there directly.</span></div>`;
    const url = new URL("../../", location.href);
    url.search = new URLSearchParams({ scenario: ui.name, cursor: hhmm(c), view }).toString();
    return `<a class="console-link" href="${url}" target="_blank" rel="noopener">${icon("open_in_new")}${esc(label)} · ${esc(view)} · ${hhmm(c)}</a>`;
  }
  const session = (what, view) => `<div class="session">${icon("lock")}<div><b>${esc(what)}</b>
    <span>Recorded by a person in the running console, in its hash-chained operator log. This page replays the day before anyone acts.</span>
    ${consoleLink(view)}</div></div>`;

  // ------------------------------------------------------------ small pieces
  const section = (title, ic, note = "") => `<div class="sec">${icon(ic)}<b>${esc(title)}</b>${note ? `<span>${note}</span>` : ""}</div>`;
  const chip = (t, cls = "") => `<span class="pchip ${cls}">${t}</span>`;
  const tile = (name, col, s = 16) => `<span class="gtile" style="--c:${col};--s:${s}px">${icon(name)}</span>`;
  const card = (body, cls = "") => `<div class="pcard ${cls}">${body}</div>`;
  const fit = (key, body) => `<div class="fit" data-fit="${pg.tab}:${key}">${body}</div>`;  // paged when longer than its card (src/fit.js)
  const empty = (ic, title, sub = "") => `<div class="empty">${icon(ic)}<b>${esc(title)}</b>${sub ? `<span>${esc(sub)}</span>` : ""}</div>`;
  const table = (head, rows, cls = "") => `<table class="ptable ${cls}"><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.join("")}</tbody></table>`;

  function spark(vals, kind, col) {
    if (!vals || !vals.length) return "";
    const W = 150, H = 34, n = vals.length, mx = Math.max(...vals.map((v) => v ?? 0), 1e-9), mn = kind === "line" ? Math.min(...vals) : 0;
    const X = (i) => (n === 1 ? W / 2 : (W * i) / (n - 1)), Y = (v) => H - 2 - (H - 6) * ((v - mn) / Math.max(mx - mn, 1e-9));
    if (kind === "bar") return `<svg class="spark" viewBox="0 0 ${W} ${H}">${vals.map((v, i) => `<rect x="${(W * i) / n + 1}" y="${Y(v)}" width="${Math.max(1, W / n - 2)}" height="${H - 2 - Y(v)}" rx="1.5" fill="${col}" opacity=".7"/>`).join("")}</svg>`;
    const pts = vals.map((v, i) => `${X(i).toFixed(1)},${Y(v ?? 0).toFixed(1)}`).join(" ");
    return `<svg class="spark" viewBox="0 0 ${W} ${H}">${kind === "area" ? `<polygon points="0,${H} ${pts} ${W},${H}" fill="${col}" opacity=".22"/>` : ""}<polyline points="${pts}" fill="none" stroke="${col}" stroke-width="1.6"/></svg>`;
  }

  // ------------------------------------------------------------ grid balance (ui/panels/trace.py chart)
  let drawChart = null;  // the page's one chart, drawn by refresh() once its box has a size
  function chart(gi) {
    const sc = ui.sc, c = ui.ci, f = sc.frames[c];
    const tr = sc.trace.slice(0, Math.max(c, 1));
    const g = gi ?? at().default_group, G = g == null ? null : sc.groups[g], E = g == null ? null : day().groups[g];
    const hyp = G && !G.withheld ? E.hyp.filter(([t]) => t < Math.min(c, 96)) : [];
    const ys = [...tr.flatMap((t) => [t.tx ?? 0, t.rep ?? 0]), ...hyp.map((h) => h[1])];
    const hiV = Math.max(...ys, 0.1), loV = Math.min(...ys, 0), step = niceMax((hiV - loV) / 4);
    const top = Math.ceil(hiV / step) * step, low = Math.floor(loV / step) * step;
    const draw = (W, H) => {
    const L = 46, R = 12, T = 10, B = 24;
    const X = (i) => L + ((W - L - R) * i) / 96, Y = (v) => T + (H - T - B) * (1 - (v - low) / (top - low));
    let s = `<svg class="bal" viewBox="0 0 ${W} ${H}" role="img" aria-label="Grid balance over the replayed day">`;
    const each = step * Math.ceil((22 * (top - low)) / step / (H - T - B));  // gridlines at least 22 px apart
    for (let v = low; v <= top + 1e-9; v += each) { s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" class="grid"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${fmt(v)}</text>`; }
    for (let k = 0; k <= 8; k += W < 360 ? 2 : 1) s += `<text x="${X(k * 12)}" y="${H - 6}" text-anchor="${k === 8 ? "end" : "middle"}">${hhmm(k * 12)}</text>`;
    s += `<text x="12" y="${T + (H - T - B) / 2}" transform="rotate(-90 12 ${T + (H - T - B) / 2})" text-anchor="middle">${H > 190 ? "kWh per 15-min interval" : "kWh per 15 min"}</text>`;
    for (const x of f.g) {  // tinted band from onset to verdict (or now), multi-meter groups
      const gg = sc.groups[x.g]; if (gg.n <= 1) continue;
      const b = Math.min(gg.decided_i, c);
      s += `<rect x="${X(gg.onset_i)}" y="${T}" width="${Math.max(1, X(b) - X(gg.onset_i))}" height="${H - T - B}" fill="${COL[x.shown]}" opacity=".08"/>`;
    }
    if (tr.length > 1) {
      const up = tr.map((t, i) => `${X(i)},${Y(t.tx ?? 0)}`), dn = tr.map((t, i) => `${X(i)},${Y(t.rep ?? 0)}`).reverse();
      s += `<polygon points="${up.join(" ")} ${dn.join(" ")}" fill="${COL.UNCERTAIN}" opacity=".14"/>`;
      s += `<polyline points="${tr.map((t, i) => `${X(i)},${Y(t.rep ?? 0)}`).join(" ")}" fill="none" stroke="${COL.FAINT}" stroke-width="1.6"/>`;
      s += `<polyline points="${up.join(" ")}" fill="none" stroke="${COL.TEXT}" stroke-width="6" opacity=".14"/><polyline class="tx" points="${up.join(" ")}" fill="none" stroke="${COL.TEXT}" stroke-width="2"/>`;
    }
    if (hyp.length) {
      s += `<polyline class="hyp" points="${hyp.map(([t, v]) => `${X(t)},${Y(v)}`).join(" ")}" fill="none" stroke="${COL.COMMS_FAILURE}" stroke-width="2.2" stroke-dasharray="4 4"/>`;
      s += hyp.map(([t, v]) => `<circle cx="${X(t)}" cy="${Y(v)}" r="2.4" fill="${COL.COMMS_FAILURE}"><title>${hhmm(t)} if only data lost: ${v.toFixed(2)} kWh</title></circle>`).join("");
    }
    for (const x of f.g) {  // verdict triangles at the decision, multi-meter groups
      const gg = sc.groups[x.g]; if (gg.n <= 1 || x.status !== "decided") continue;
      const xx = X(gg.decided_i), yy = Y(0);
      s += `<path class="tri" d="M${xx} ${yy - 11} L${xx - 6} ${yy} L${xx + 6} ${yy} Z" fill="${COL[gg.final]}"><title>${hhmm(gg.decided_i)} ${SHORT[gg.final]}</title></path>`;
    }
    s += `<line x1="${X(c)}" x2="${X(c)}" y1="${T}" y2="${H - B}" stroke="rgba(232,237,247,.55)" stroke-dasharray="2 2"/></svg>`;
    return s;
    };
    drawChart = draw;
    const who = G == null ? "" : ` · group ${G.n} m from ${G.onset}`;
    const legend = `<div class="legend-row">${chip(`<i class="sw" style="background:${COL.TEXT}"></i>Transformer`)}${chip(`<i class="sw" style="background:${COL.FAINT}"></i>Reporting meters`)}${G && G.withheld ? "" : chip(`<i class="sw dash"></i>If only data were lost${esc(who)}`)}${chip(`<i class="sw box"></i>Gap`)}</div>`;
    return { svg: `${legend}<div class="chartbox"></div>`, g };
  }
  const niceMax = (v) => { const p = 10 ** Math.floor(Math.log10(v)), m = v / p; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p; };
  const fmt = (v) => (Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(1));

  // ------------------------------------------------------------ item detail (ui/panels/detail.py)
  function detail(gi) {
    const sc = ui.sc, g = sc.groups[gi], E = day().groups[gi], x = frameG(gi), A = at();
    if (!x) return "";
    const final = x.status === "decided", v = x.shown, held = g.withheld;
    const L = final ? g.decided_lead : x.lead, ev = g.leads[L];
    let h = `<div class="dhead">${tile(GLYPH[v], COL[v], 20)}<div><div class="dtitle">${final ? TITLE[v] : "Evidence accumulating"} ${final ? chip("decided", "c-" + v) : chip("forming", "amber")}</div>
      <div class="dsub">#${g.index} · ${g.n} m · ${esc(E.where)} · ${g.onset}</div></div></div>`;
    const head = h; let evi = "", act = ""; h = "";
    if (!held && ev) {
      h += `<div class="hero2"><div><div class="micro">Expected if only data lost</div><div class="hnum" style="color:${COL.COMMS_FAILURE}">${esc(ev.Mt)}<span>kWh ± ${esc(ev.sdCt)}</span></div></div>
        <div><div class="micro">Visible at transformer</div><div class="hnum">${esc(ev.Rt)}<span>kWh ± ${esc(ev.sdOt)}</span></div></div></div>` + whiskers(ev);
      h += `<div class="micro">Evidence strength for a communication failure · <span class="mono d-p">${esc(ev.pt)}</span></div>` + pscale(ev.p);
      h += `<div class="cap">a score from zero to one, not a frequency: likelihood ratio combined with the prior · prior ${esc(P.prior)} · log-LR ${esc(str(E.llr[L]))} · ${final ? `decided at lead ${L}` : `lead ${L} of ${P.L_MAX}, not final`}</div>`;
    }
    if (held) h += `<div class="cap">No figure of the evidence: the transformer meter cannot serve as the witness for this group.</div>`;
    if (final && E.resolution != null) h += `<div class="note warn">${icon("visibility_off")}<span>${esc(str(E.resolution))}</span></div>`;
    evi = h; h = "";
    h += `<div class="dexp units">${final ? sentences(esc(g.explanation)) : "The explanation is issued when the verdict is final."}</div>`;
    if (final && E.runner_up && !held) h += `<div class="cap">Alternative cause considered: ${esc(E.runner_up)}</div>`;
    const handled = final ? str(A.handled[gi]) : ({ HUMAN: "human", AUTOMATED: "automatic", WATCH: "watch" })[g.handled_by];
    const exp = h; h = "";
    const meta = `<div class="meta"><div><span>Onset</span><b class="mono">${g.onset}</b></div><div><span>Decided</span><b class="mono">${final ? hhmm(g.decided_i) : "pending"}</b></div>
      <div><span>Handled</span><b>${esc(handled)}</b></div><div><span>Rule</span><b title="${esc(str(E.rule_action))}">${esc(E.rule)}</b></div></div>`;
    if (final && A.action[gi]) {  // who acts and what the rule does (ui/state.py action_line); `x` is a code name
      const [who, i] = A.action[gi];
      h += `<div class="note info who">${icon({ HUMAN: "person", AUTOMATED: "bolt", WATCH: "hourglass_top" }[who])}<span class="units">${sentences(esc(str(i)).replace(/`([^`]+)`/g, "<code>$1</code>"))}</span></div>`;
    }
    if (final) for (const n of A.notes[gi] || []) h += `<div class="note info">${icon("schedule")}<span>${esc(str(n))}</span></div>`;
    if (!final) h += `<div class="cap">The rule and the action are issued when the verdict is final.</div>`;
    if (final) h += `<div class="actions units"><div class="acts">${["Approve", "Override", "Defer", "Escalate to supervisor"].map((a) => `<span class="act">${a}</span>`).join("")}</div>
      <div class="cap">A person decides here. Override, Defer and Escalate each need a reason; an override also names the replacement cause. Each action is appended to the hash-chained operator log with the seconds it took (an approval under ${esc(P.fast_s)} s is flagged). SHAHID never dispatches a crew.</div>
      ${consoleLink(VIEW[pg.tab] === "Situation" ? "Situation" : VIEW[pg.tab] || "Queues", "Act on this item in the operator console")}</div>`;
    act = h;
    const parts = [["ev", "Evidence", evi], ["ex", "Explanation", exp], ["ac", "Action", act]];
    return card(head + meta + `<div class="parts" role="tablist">${parts.map(([k, t]) => `<button role="tab" aria-selected="${k === pg.part}" class="part${k === pg.part ? " on" : ""}" data-part="${k}">${t}</button>`).join("")}</div>`
      + parts.map(([k, , body]) => `<div class="pane"${k === pg.part ? "" : " hidden"}>${fit("d" + k + gi, body)}</div>`).join(""), "detail");
  }
  function whiskers(ev) {
    const lo = Math.min(0, ev.R - ev.sdO, ev.M - ev.sdC), hi = Math.max(ev.R + ev.sdO, ev.M + ev.sdC, 0.1), W = 360;
    const X = (v) => 10 + (W - 30) * (v - lo) / Math.max(hi - lo, 1e-9);
    const row = (y, m, sd, col) => `<line x1="${X(m - sd)}" x2="${X(m + sd)}" y1="${y}" y2="${y}" stroke="${col}" stroke-width="6" stroke-linecap="round" opacity=".45"/>
      <line x1="${X(m)}" x2="${X(m)}" y1="${y - 8}" y2="${y + 8}" stroke="${COL.TEXT}" stroke-width="3"/>`;
    return `<svg class="whisk" viewBox="0 0 ${W} 64"><line x1="${X(0)}" x2="${X(0)}" y1="4" y2="50" stroke="${COL.OUTAGE}" stroke-dasharray="3 3"/>
      ${row(16, ev.M, ev.sdC, COL.COMMS_FAILURE)}${row(38, ev.R, ev.sdO, COL.FAINT)}
      ${X(hi) - X(0) < 70 ? `<text x="${X(0)}" y="61" text-anchor="middle">0 kWh</text><text x="${X(lo)}" y="61">${lo.toFixed(1)}</text>`
        : `<text x="${X(0)}" y="61" text-anchor="middle">0</text><text x="${X(hi)}" y="61" text-anchor="end">${hi.toFixed(1)} kWh</text>`}</svg>`;
  }
  function pscale(p) {
    if (p == null) return `<div class="cap">posterior not computed: expected energy too small for the balance</div>`;
    const b = ui.sc.band * 100;
    return `<div class="scale"><div class="band" style="left:${b}%;width:${100 - 2 * b}%"></div><div class="mk" style="left:calc(${p} * (100% - 4px))"></div></div>
      <div class="scale-ends"><span>0 · outage</span><span>abstention band</span><span>comms failure · 1</span></div>`;
  }

  // ------------------------------------------------------------ Situation (ui/panels/situation.py)
  function situation() {
    const A = at(), sc = ui.sc, sel = ui.sel != null && frameG(ui.sel) ? ui.sel : null;
    const tiles = P.tiles.map(([key, label, dc, kind], j) => {
      const [value, delta, sub] = A.tiles[j], col = COL[key] || "#cbd5e1";
      const sp = kind === "area" ? A.spark.a : kind === "bar" ? A.spark.l : kind === "line" ? sc.trace.slice(0, ui.ci + 1).slice(-24).map((t) => t.n) : null;
      const bad = delta && ((dc === "inverse") === delta.startsWith("+"));
      return `<div class="ktile" data-key="${key}" style="--kc:${col}"><div class="klabel">${esc(label)}</div><div class="kval">${esc(value)}${delta ? `<span class="kd ${bad ? "bad" : "good"}">${esc(delta)}</span>` : ""}</div>
        ${spark(sp, kind, col)}<div class="ksub">${esc(str(sub))}</div></div>`;
    }).join("");
    const ch = chart(sel);
    const feed = A.feed.length ? `<div class="units">` + A.feed.map(([gi, t, s, v]) => `<button class="feed${gi === sel ? " on" : ""}" data-g="${gi}">${tile(GLYPH[v], COL[v])}<span><b>${esc(str(t))}</b><small>${esc(str(s))}</small></span></button>`).join("") + "</div>"
      : empty("info", "No silent group yet at this replay time.");
    const ring = A.ring.share == null ? `<div class="ring">—</div>` : `<div class="ring" style="--p:${A.ring.share * 100}">${esc(A.ring.text)}</div>`;
    const matrix = `<div class="vm"><span></span><span class="micro">awaiting</span><span class="micro">resolved</span>${A.matrix.map(([k, a, r]) => `<span>${chip(SHORT[k], "c-" + k)}</span><b>${a}</b><b>${r}</b>`).join("")}</div>`;
    const strength = A.strength.map(([w, t], j) => `<div class="prow"><span>${esc(P.strength[j])}</span><div class="bar"><i style="width:${w ?? 0}%;--c:${COL[QUEUES[j]]}"></i></div><b>${esc(t)}</b></div>`).join("");
    const ticks = A.ticks.length ? A.ticks.map((gi) => { const g = sc.groups[gi]; return `<i title="${hhmm(g.decided_i)} ${SHORT[g.final]}" style="background:${g.final === "UNCERTAIN" ? COL.ABSTAIN : COL[g.final]}"></i>`; }).join("") : `<span class="cap">no decisions yet</span>`;
    const H = A.health;
    const health = card(section("Grid health", "info", "nothing selected") + `<div class="meta m2"><div><span>Gap now</span><b>${esc(H[0])}</b></div><div><span>Gap baseline</span><b>${esc(H[1])}</b></div></div>
      <div class="meta m3"><div><span>Outstanding</span><b>${esc(H[2])}</b></div><div><span>Late today</span><b>${esc(H[3])}</b></div><div><span>Link</span><b style="color:${COL.UNCERTAIN}">simulated replay</b></div></div>
      <div class="meta m3"><div><span>Decided</span><b>${esc(H[4])}</b></div><div><span>Audit pending</span><b>${esc(H[5])}</b></div><div><span>Fast approvals</span><b>session</b></div></div>
      <div class="cap">Gap: transformer minus reporting meters, with its fitted per-interval spread; baseline: median gap of the previous day. Select an item in the event feed, a queue or the network to see its evidence.</div>`);
    return `<div class="kstrip">${tiles}</div><div class="g-sit">
      ${card(section("Grid balance — replayed day", "show_chart") + ch.svg, "a-chart")}
      ${card(section("Event feed", "event_note", `${A.feed.length} active`) + fit("feed", feed), "a-feed")}
      <div class="a-side">${sel != null ? detail(sel) : health}</div>
      ${card(section("Abstention today", "help") + `<div class="ringrow">${ring}<div><b>${esc(A.ring.of)}</b><div class="cap">abstain when ${esc(P.band)} &lt; comms strength &lt; ${esc(P.band_hi)}</div></div></div>`)}
      ${card(`` + section("Verdict matrix", "grid_view") + matrix)}
      ${card(section("Open-item evidence strength", "bar_chart") + strength + `<div class="cap">a score, not a frequency and not accuracy</div>`)}
      ${card(section("Decisions today", "schedule") + `<div class="tickbar">${ticks}</div><div class="cap">one tick per decision; grey = abstained, pale = no verdict</div>`)}</div>`;
  }

  // ------------------------------------------------------------ Queues (ui/panels/queues.py)
  function queues() {
    const A = at(), sc = ui.sc;
    const keys = [...QUEUES, ...LANES, ...OPTIONAL.filter((k) => A.lanes[k].length)];
    if (!keys.includes(pg.lane)) pg.lane = "OUTAGE";
    const tabs = keys.map((k) => `<button class="lane${k === pg.lane ? " on" : ""}" data-lane="${k}">${icon(LANE_ICON[k])}${esc(P.tabs[k])} · ${A.lanes[k].length}</button>`).join("");
    const k = pg.lane, rows = A.lanes[k];
    let body = P.queue_captions[k] ? `<div class="cap">${esc(P.queue_captions[k])}</div>` : "";
    if (!rows.length) body += empty("inbox", P.empty[k], `${A.ticks.length} groups decided by this replay time; 0 of them open here. Items leave a queue when approved, overridden or escalated.`)
      + (k === "SUPERVISOR" ? session("Escalations are made by an operator", "Queues") : "");
    else if (k === "METER_HEALTH") body += table(["meter", "week", "rule", "class", "who decides", "status", "explanation"], rows.map((r) => `<tr>${r.map((i) => `<td>${esc(str(i))}</td>`).join("")}</tr>`));
    else if (k === "FLAGS") body += table(["kind", "meters", "text"], rows.map(([kd, ms, tx]) => {
      const all = str(ms), n = all.split(", ").length;  // a balance flag names every meter that reported: folded, never cut
      return `<tr><td>${esc(str(kd))}</td><td>${n > 8 ? `<details><summary>${n} meters</summary><span class="full">${esc(all)}</span></details>` : esc(all)}</td><td>${esc(str(tx))}</td></tr>`; }));
    else body += table(["Onset", "Meters", "Item", "Comms strength", "Visible energy by lead", "Waiting", "Handled by", "Status"],
      rows.map(([gi, item, p, wait, hb, st]) => { const g = sc.groups[gi]; return `<tr class="pick${gi === ui.sel ? " on" : ""}" data-g="${gi}"><td class="mono">${g.onset}</td><td>${g.n}</td><td>${esc(str(item))}</td>
        <td class="mono">${esc(str(p))}</td><td>${spark(day().groups[gi].evidence, "line", "#cbd5e1")}</td><td>${wait} int</td><td>${esc(str(hb))}</td><td>${esc(str(st))}</td></tr>`; }), "queue");
    const sel = ui.sel != null && frameG(ui.sel) ? ui.sel : null, ch = chart(sel);
    return `<div class="cols"><div class="main rows2">${card(`<div class="lanes">${tabs}</div>` + fit("lane" + k, body) + `<div class="cap src1">${esc(P.policy)}</div>`)}
      ${card(section("Grid balance — selected item", "show_chart", esc(P.trace_caption)) + ch.svg, "a-chart")}</div>
      <div class="side">${sel != null ? detail(sel) : card(empty("inbox", "Select an item in a queue to see its evidence."))}</div></div>`;
  }

  // ------------------------------------------------------------ Trace (ui/panels/trace.py)
  function trace() {
    const sc = ui.sc, f = sc.frames[ui.ci], vis = f.g.filter((x) => sc.groups[x.g].n > 1);
    const sel = ui.sel != null && frameG(ui.sel) ? ui.sel : null;
    const pills = vis.map((x) => { const g = sc.groups[x.g]; return `<button class="pill${x.g === sel ? " on" : ""}" data-g="${x.g}">${g.n} m · ${g.onset}</button>`; }).join("");
    const ch = chart(sel), G = ch.g == null ? null : sc.groups[ch.g], st = G ? frameG(ch.g) : null;
    const line = G ? `<div class="cap">Dotted line for: ${st && st.status === "decided" ? esc(SHORT[G.final]) : "evidence accumulating"}, ${G.n} meters silent from ${G.onset}.${G.withheld ? " No expected-energy line is drawn: the transformer meter cannot serve as the witness." : ""}</div>` : "";
    return `<div class="cols"><div class="main">${card(section("Grid balance — replayed day", "show_chart") + (pills ? `<div class="pills">${pills}</div>` : "") + ch.svg
      + `<div class="cap">${esc(P.trace_caption)} Triangles: verdicts of multi-meter groups; tinted bands: from onset to verdict.</div>` + line, "a-chart")}</div>
      <div class="side">${sel != null ? detail(sel) : card(empty("show_chart", "Pick a silent group above, in a queue or in the network to see its evidence."))}</div></div>`;
  }

  // ------------------------------------------------------------ Audit (ui/panels/audit.py)
  function audit() {
    const L = day().log, now = hhmm(ui.ci), tm = L.tamper;
    const rows = L.rows.map(([seq, kind, onset, at, what, rule, h, prev]) => `<tr class="${at > now ? "later" : ""}"><td>${seq}</td><td>${esc(kind)}</td><td class="mono">${esc(onset)}</td><td class="mono">${esc(at)}</td><td>${esc(what)}</td><td>${esc(rule)}</td><td class="mono">${esc(h)}…</td><td class="mono">${esc(prev)}…</td></tr>`);
    const chips = (L.ok ? chip(`chain intact · ${L.rows.length}`, "ok") : chip(`chain broken${L.line == null ? "" : ` at line ${L.line}`}`, "bad"))
      + chip(`head <span class="mono">${esc(L.rows.length ? L.rows[L.rows.length - 1][6] : "genesis")}…</span>`)
      + (L.anchor ? chip(`anchor: ${L.anchor.count} entries, head <span class="mono">${esc(L.anchor.head)}…</span>`, "ok") : chip("no anchor", "amber"))
      + chip("append-only · SHA-256");
    return `<div class="cols"><div class="main">${card(section("Decision log of this day", "receipt_long", esc(L.file)) + `<div class="legend-row">${chips}</div>`
      + fit("log", table(["seq", "entry", "onset", "decided / at", "verdict / state", "rule", "hash", "previous"], rows, "log"))
      + `<div class="cap">Entries after ${now} are dimmed (later today).</div>`)}</div>
      <div class="side">${card(section("Tamper test, and how the log is protected", "gpp_maybe") + fit("tamper", (tm ? `<div class="note ${tm.ok ? "info" : "bad"}">${icon(tm.ok ? "verified" : "gpp_maybe")}<span>${tm.ok ? "Copy verifies: no change detected" : `Verification fails: the edit is detected. ${esc(tm.reason)}${tm.line == null ? "" : ` (line ${tm.line})`}`}</span></div>
        <div class="cap">Run when this page was built: ${esc(tm.change)} in a copy, then the same verifier as the console (shahid.explain.verify_log_ex).</div>` : "") + `<div class="cap units">${sentences(`${esc(L.reason)}. Every verdict, re-check, meter-health finding and runtime flag is one entry; each entry carries the hash of the one before, so an entry edited in place breaks the chain, and the head anchor also reveals a deleted tail.`)}</div>`))}
      ${card(section("Operator log", "receipt_long", "session") + fit("oplog", session("Approve, Override, Defer and Escalate, with their reasons and the operator name; Verify chain; the tamper test on your own edits; the shift report; Reset session", "Audit")))}</div></div>`;
  }

  // ------------------------------------------------------------ Trust (ui/panels/trust.py)
  function trust() {
    const T = P.trust, A = at();
    const track = pg.trusteval ? T.rows.map((r) => `<div class="prow wide"><span>${tile(GLYPH[r.verdict], COL[r.verdict])} ${esc(r.short)}</span><div class="bar"><i style="width:${r.w ?? 0}%;--c:${COL[r.verdict]}"></i></div><b>${r.confirmed} confirmed of ${r.decided}</b></div>`).join("") + `<div class="cap">${esc(T.label)}; ${esc(T.caption)}</div>`
      : empty("lock", "Track record is hidden.", `It compares verdicts with simulated truth, which an operator never has. Switch on the evaluation view above to see it; ${T.label}.`);
    return `<label class="switch"><input type="checkbox" id="trusteval" ${pg.trusteval ? "checked" : ""}> Evaluation view: ${esc(T.label)}</label>
      <div class="cols even"><div class="main rows2">${card(section("Track record per verdict class", "verified", pg.trusteval ? "all replayed scenarios · EVALUATION ONLY" : "") + fit("track", track))}
      <div class="pair2">${card(section("Overrides this session", "swap_horiz", "session") + fit("over", session("The override share, each override with its replacement cause and reason", "Trust")))}
      ${card(section("Trust flags this session", "flag", "from the operator log") + fit("flags", `<div class="cap">An override of strong evidence (strength &gt;0.999 or &lt;0.001, or a balance beyond the measured resolution) and an approval of an item that fits neither cause are flagged in the operator log.</div>`))}</div></div>
      <div class="side rows2">${card(section("Approval time", "timer", `under ${esc(P.fast_s)} s flagged`) + fit("time", session("The seconds from opening an item to approving it, as a histogram", "Trust")))}
      ${card(section("Random audit sample", "fact_check") + `<div class="cap">${esc(T.audit_share)} of automatic closures (comms verdicts handled automatically, re-check and watch closures)</div>
        <div class="big">${A.lanes.AUDIT.length} pending at this replay time</div><button class="go" data-goto="queues" data-lane="AUDIT">${icon("fact_check")}Open audit sample</button>`)}</div></div>`;
  }

  // ------------------------------------------------------------ Collective (ui/panels/collective.py)
  function collective() {
    const runs = P.collective, keys = Object.keys(runs);
    const pick = `<div class="lanes">${keys.map((k) => `<button class="lane${k === pg.run ? " on" : ""}" data-run="${k}">${icon("share")}${esc(runs[k].label)}</button>`).join("")}</div>`;
    const intro = (extra) => `<div class="side">${card(section("Collective defence", "share", "three simulated nodes · SIMULATED") + `<div class="micro">Exchange</div>${pick}` + fit("intro", `<div class="cap units">${sentences(`Each node signs a bulletin of its noise-shape parameters and writes it to a shared folder; nothing else leaves a node (no readings, no meter ids, no verdicts). A coordinator checks every bulletin against the closed schema and the sender's key, logs each exclusion with its reason, and publishes the median only when at least three bulletins pass. Each node then takes it tighten-only: its intervals can widen, never narrow. A demonstration of docs/SHARING_PROTOCOL.md, not a measurement. Each exchange was run with shahid.collective when this page was built, as a console runs it before its operator confirms any event; the console runs it live.`)}</div>`))}${extra}</div>`;
    const s = runs[pg.run];
    if (!s) return `<div class="cols flip">${intro("")}<div class="main">${card(empty("info", "Choose an exchange on the left."))}</div></div>`;
    const nOk = s.received.filter((r) => r.accepted).length;
    const c1 = card(section("1 · Bulletins received by the coordinator", "inbox") + `<div class="nodes">${s.received.map((r) => `<div class="node"><b>${esc(r.node)}</b> ${chip(r.accepted ? "accepted" : "excluded", r.accepted ? "ok" : "bad")}<div class="cap">${esc(r.reason)}</div></div>`).join("")}</div>`);
    const c2 = card(section("2 · Aggregate", "merge") + fit("agg", s.published ? `<div class="note ok">${icon("merge")}<span>Median of ${nOk} accepted bulletins published.</span></div>`
      : `<div class="note warn">${icon("block")}<span>Only ${nOk} bulletins passed, fewer than ${s.min_peers}: no aggregate is published and every node keeps its local fit (the exclusion is in the log).</span></div>`));
    const c3 = card(section("3 · What each node takes (tighten-only)", "compress") + fit("takes", table(["node", "kept its local fit", "coordinates widened", "coordinates narrowed"],
      s.receipts.map((r) => `<tr><td>${esc(r.node)}</td><td>${r.kept_local ? "yes" : "no"}</td><td>${esc(r.widened)}</td><td>${esc(r.narrowed)}</td></tr>`))
      + (pg.run === "poisoned" ? `<div class="cap">The narrowed bulletin carries a valid signature, so the coordinator accepts it and the median is pulled down. Tighten-only is what holds: the table shows how many coordinates each node narrowed.</div>` : "")
      + `<div class="cap"><b>Noise multipliers by lead, local fit and adopted</b></div>${table(["node", "lead", "local", "adopted"], s.receipts.flatMap((r) => r.mult.map(([a, b], i) => `<tr><td>${esc(r.node)}</td><td>${i}</td><td class="mono">${esc(a)}</td><td class="mono">${esc(b)}</td></tr>`)))}`));
    const peers = s.peers.length ? table(["cause", "group size", "decision lead", "confirmed by peers"], s.peers.map((r) => `<tr><td>${esc(r.cause)}</td><td>${esc(r.size)}</td><td>${esc(r.lead)}</td><td>${esc(r.count)}</td></tr>`))
        : empty("info", "No accepted peer bulletin carries a confirmed event.");
    const c4 = card(section("4 · Failure signatures from peers (context only)", "group") + fit("peers", peers + `<div class="cap units">${sentences(`This console is node ${esc(s.console_node)}. It shared ${esc(s.shared)} confirmed events: its operator's approvals and overrides of outages and communication failures, as cause, decision lead and size class only (no time, no meter, no user). The two other nodes share fixed SIMULATED placeholders. Signatures of an excluded bulletin are not counted. They are shown to a person in the item detail and never change a verdict, a route or a re-check.`)}</div>`));
    const c5 = card(section("5 · Exchange log", "link") + fit("xlog", chip(s.log_ok ? "exchange log verifies" : "exchange log broken", s.log_ok ? "ok" : "bad")
      + `<div class="cap">Hash-chained, one entry per bulletin, the aggregate decision and each receipt.</div>`));
    return `<div class="cols flip">${intro(c2 + c5)}<div class="main rows2">${c1}<div class="pair2">${c3}${c4}</div></div></div>`;
  }

  // ------------------------------------------------------------ Evaluation (ui/panels/evaluation.py)
  function evaluation() {
    const banner = `<div class="note bad">${icon("science")}<span>SIMULATION EVALUATION — labels are not available to the detector. This view is an evaluation tool, not part of the operator path.</span></div>`;
    const sw = `<label class="switch"><input type="checkbox" id="evalon" ${pg.evaluation ? "checked" : ""}> Show the simulation evaluation (decision 0007: an evaluation tool, not part of the operator path)</label>`;
    if (!pg.evaluation) return card(sw + empty("lock", "The evaluation is off.", "In the console it opens only through an explicit switch in the sidebar."));
    const E = day().evaluation;
    if (!E) return card(sw + banner + `<div class="note info">${icon("science")}<span>No simulation outcomes are kept for this day. A constructed demonstration day shows paths; it measures nothing and is never presented as evidence.</span></div>`);
    const m = (l, v) => `<div class="metric"><span>${l}</span><b>${esc(String(v))}</b></div>`;
    const cm = E.confusion;
    return card(sw + banner) + `<div class="cols half">` + card(section("Labelled episodes", "fact_check") + `<div class="metrics">${m("Labelled episodes today", E.episodes)}${m("Decided", E.decided)}${m("Coverage", E.coverage)}${m("False outages", E.false_outage)}${m("Missed outages", E.missed_outage)}</div>`
      + fit("eps", table(["cause", "start", "n_meters", "verdict"], E.table.map((r) => `<tr>${r.map((v) => `<td>${esc(String(v))}</td>`).join("")}</tr>`))))
      + card(section("Every silent group of the day", "grid_view", "simulated cause (rows) against verdict (columns)")
      + fit("cm", table(["truth", ...cm.cols.map(esc)], cm.rows.map((r, i) => `<tr><td>${esc(r)}</td>${cm.cells[i].map((v) => `<td>${v}</td>`).join("")}</tr>`)))
      + `<div class="cap">One day, one scenario: these counts illustrate behaviour and are not results. The measured rates are in the proposal (Section VI) and docs/RESULTS.md; the held-out comparison is on the Results page.</div>`) + "</div>";
  }

  // ------------------------------------------------------------ How it works (the video's opening slides, as a page)
  function how() {
    const step = (t, s, tab, ic) => `<button class="flow" data-goto="${tab}"><b>${icon(ic)}${t}</b><span>${s}</span></button>`;
    const tour = TOUR.map((t, i) => `<button class="tour" data-tour="${i}"><em>${i + 1}</em><span><b>${esc(val(t.title))}</b><small>${esc(val(t.sub))}</small></span></button>`).join("");
    return `<div class="cols half"><div class="main">` + card(`<div class="twoq"><div><div class="hero-q">Did they lose power, or only their data?</div>
        <p>When smart meters go silent, the same alarm can need opposite answers. SHAHID decides which, using the meter at their transformer as the witness: it still counts the energy of customers whose data stopped, and not the energy of customers who lost power.</p></div>
        <div class="ans"><div class="a out"><b>Outage?</b><span>Send a crew.</span></div><div class="or">or</div><div class="a com"><b>Data lost?</b><span>Send no crew.</span></div></div></div>`)
      + card(section("The trust layer between meter data and any action", "account_tree") + `<div class="flowgrid">
        ${step("Smart meters", "readings every 15 minutes", "network", "electric_meter")}
        ${step("Concentrators", "relay them, and can fail", "network", "hub")}
        ${step("Transformer meter", "the witness: it keeps counting", "trace", "electric_bolt")}
        ${step("Evidence", "M expected against R seen, in kWh", "trace", "show_chart")}
        ${step("Two causes compared", "outage or lost data, with their spreads", "situation", "swap_horiz")}
        ${step("Verdict", "outage · uncertain · comms", "situation", "help")}
        ${step("Escalation table", `policy ${esc(P.policy_version)}: who may act`, "queues", "rule")}
        ${step("Hash-chained log", "every step is logged", "audit", "receipt_long")}
        ${step("Collective", "three nodes share noise shapes only", "collective", "share")}</div>
        <div class="cap">Each box opens the page that shows it. SIMULATED: every day here is a replay of the SimBench network, not utility data.</div>`, "grow") + `</div><div class="side">`
      + card(section("What SHAHID never does", "block") + `<ul class="plain"><li>It never dispatches a crew or disconnects a customer: an outage verdict waits for a person.</li>
        <li>A communication-failure verdict is provisional: a re-check runs on the delivered readings; if fewer than half of its meters have delivered their readings ${esc(P.recheck_h)} h after the silence began, it goes to a person as a possible outage.</li>
        <li>Inside the abstention band it makes no call: a person decides.</li><li>Every explanation is a template filled from the verdict record: no generated text.</li></ul>`)
      + card(section("A guided tour (the demo video, step by step)", "event_note") + fit("tour", `<div class="tours units">${tour}</div>`) + `<div class="cap">Each step sets the day, the replay time and the page; the replay stays paused.</div>`, "grow") + "</div></div>";
  }

  // ------------------------------------------------------------ Results (held-out comparison and the documented failures)
  function results() {
    const R = P.results;
    const bars = R.rows.map((r) => `<div class="cmp"><div class="ct"><b>${esc(r.title)}</b> <span>${esc(r.sub)}</span></div>
      <div class="cb"><div class="track"><i class="naive" style="width:${(100 * r.naive) / r.scale}%"></i></div><b class="mono">${esc(r.naive_t)}</b></div>
      <div class="cb"><div class="track"><i class="shahid" style="width:${(100 * r.shahid) / r.scale}%"></i></div><b class="mono">${esc(r.shahid_t)}</b></div>
      <div class="axis"><span>0</span><span>${esc(r.scale_t)}</span></div></div>`).join("");
    const big = (v, l) => `<div class="counter"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    const fail = ["feeder_outage", "both_at_once", "midday_pv"].filter((n) => SCENARIOS[n]).map((n) => {
      const s = SCENARIOS[n], g = [...s.groups].sort((a, b) => b.n - a.n)[0];
      const L = g && !g.withheld ? g.leads[g.decided_lead] : null;
      return `<div class="fail"><div class="fh"><b>${esc(n.replaceAll("_", " "))}</b><ul>${s.shows.map((x) => `<li class="${/WRONG|missed|called an outage/.test(x) ? "bad" : ""}">${esc(x)}</li>`).join("")}</ul></div>
        <div class="cap">${esc(s.description)}</div>
        ${g ? `<div class="cap">Largest silent group: ${g.n} meters from ${g.onset}, ${esc(SHORT[g.final])}${L ? `, evidence strength for a communication failure ${esc(L.pt)}` : ""}.</div>` : ""}
        <button class="go" data-day="${n}">${icon("open_in_new")}Open this day</button></div>`;
    }).join("");
    return `<div class="cols half">` + card(section("A naive rule against SHAHID", "bar_chart", `the same held-out episodes · urban network, test weeks · SIMULATED`)
      + `<div class="counters">${big(R.rows[0].shahid_t, "of events given a cause (the rest abstain)")}${big(R.rows[1].shahid_t, "false outages: a crew sent for lost data")}${big(R.rows[2].shahid_t, "missed outages")}</div>
      <div class="legend-row">${chip(`<i class="sw" style="background:#64748b"></i>naive share rule`)}${chip(`<i class="sw" style="background:#e2e8f0"></i>SHAHID`)}</div>${bars}
      <div class="cap">Same held-out episodes (${esc(R.episodes)}): a naive rule decides more, and errs more. SHAHID 95% intervals: decides ${esc(R.ci.coverage[0])}–${esc(R.ci.coverage[1])}, false outages ${esc(R.ci.false[0])}–${esc(R.ci.false[1])}, missed ${esc(R.ci.missed[0])}–${esc(R.ci.missed[1])}; accuracy when it decides ${esc(R.accuracy)}; median latency ${esc(R.latency)} intervals; ${esc(R.fault_free)}.</div>
      <div class="src">${icon("verified")}<span>${esc(R.file)} (stamp ${esc(R.commit)}; ${esc(R.label)}) · ledger ${esc(R.ledger)}</span></div>`)
      + card(section("Where it fails, kept in on purpose", "warning") + `<div class="cap">Negative results stay in. Each of these days is a committed replay you can open and step through.</div>` + fit("fails", `<div class="fails units">${fail}</div>`)) + "</div>";
  }

  // ------------------------------------------------------------ tour: the demo video's steps, found in the data
  const val = (x) => (typeof x === "function" ? x() : x);
  const big = (n) => [...SCENARIOS[n].groups].sort((a, b) => b.n - a.n || a.onset_i - b.onset_i);
  const TOUR = [
    { title: () => `${big("showcase")[0].n} meters go silent`, sub: "showcase · the event feed and the network", day: "showcase", g: () => big("showcase")[0], at: "onset", tab: "situation" },
    { title: "They become one item for a person", sub: "showcase · Queues: outages awaiting approval", day: "showcase", g: () => big("showcase")[0], at: "decided", tab: "queues", lane: "OUTAGE" },
    { title: "The evidence card", sub: "expected against visible energy, evidence strength, what would change the call", day: "showcase", g: () => big("showcase")[0], at: "decided", tab: "trace" },
    { title: "Data lost, not power", sub: "showcase · a provisional communication-failure verdict with its re-check", day: "showcase", g: () => SCENARIOS.showcase.groups.find((x) => x.final === "COMMS_FAILURE" && x.n > 1), at: "decided", tab: "queues", lane: "PROVISIONAL" },
    { title: "No call: a person decides", sub: "showcase · an abstention on a midday outage", day: "showcase", g: () => SCENARIOS.showcase.groups.find((x) => x.final === "UNCERTAIN" && x.n > 1 && x.onset >= "12:00"), at: "decided", tab: "situation" },
    { title: "Every step is logged", sub: "the hash-chained decision log and a tamper test", day: "showcase", g: null, at: "end", tab: "audit" },
    { title: "Three nodes, one excluded bulletin", sub: "Collective: one bulletin carries a meter id", day: "showcase", g: null, at: "end", tab: "collective", run: "privacy" },
    { title: "A confident wrong verdict", sub: () => SCENARIOS.feeder_outage.shows[0], day: "feeder_outage", g: () => big("feeder_outage")[0], at: "decided", tab: "situation" },
    { title: "A naive rule against SHAHID", sub: "the held-out comparison", day: null, tab: "results" },
  ];
  function tour(i) {
    const t = TOUR[i];
    if (t.day) {
      ctx.load(t.day);
      const g = t.g ? t.g() : null;
      const c = g ? (t.at === "onset" ? g.onset_i + P.K : g.decided_i) : 96;
      ctx.seek(c);
      if (g) ctx.select(g.index);
    }
    if (t.lane) pg.lane = t.lane;
    if (t.run) pg.run = t.run;
    show(t.tab);
  }

  // ------------------------------------------------------------ jump search (ui/state.py jump)
  function jump(text) {
    const sc = ui.sc, t = (text || "").trim().toLowerCase().replace(/^#/, "");
    if (!t) return { hint: "" };
    const K = P.K, LM = P.L_MAX;
    if (t.startsWith("m") && /^\d+$/.test(t.slice(1))) {
      const mid = "m" + String(+t.slice(1)).padStart(3, "0"), i = sc.topo.meters.findIndex((m) => m.id === mid);
      if (i < 0) return { hint: `no meter ${mid} on this grid` };
      const hits = sc.groups.filter((g) => g.meters.includes(i));
      if (!hits.length) return { hint: `${mid} was never silent on this day` };
      const g = hits[hits.length - 1]; return { g: g.index, c: g.onset_i + K };
    }
    if (/^\d+$/.test(t)) {
      const g = sc.groups.find((x) => x.index === +t);
      return g ? { g: g.index, c: g.onset_i + K } : { hint: `no silent group ${+t} (0 to ${sc.groups.length - 1})` };
    }
    if (t.includes(":")) {
      const m = /^(\d+):(\d+)$/.exec(t);
      if (!m || +m[1] > 23 || +m[2] > 59) return { hint: "time as hh:mm" };
      const c = Math.floor((+m[1] * 60 + +m[2]) / 15), g = sc.groups.find((x) => x.onset_i <= c && c < x.onset_i + K + LM + 1);
      return { g: g ? g.index : null, c: g ? Math.max(c, g.onset_i + K) : c };
    }
    return { hint: "type a meter id (m042), a group number (7) or a time (10:15)" };
  }

  // ------------------------------------------------------------ render and events
  const RENDER = { situation, queues, trace, audit, trust, collective, evaluation, how, results };
  function refresh() {
    if (pg.tab === "network" || !ui.sc) return;
    const el = $("#page"), y = el.scrollTop, tab = TABS.find((t) => t && t[0] === pg.tab);
    drawChart = null;
    el.innerHTML = `<div class="ptitle">${icon(tab[2])}<h2>${esc(tab[1])}</h2>
      <span class="pchip amber">SIMULATED REPLAY</span><span class="muted">${esc(ui.name.replaceAll("_", " "))} · ${hhmm(ui.ci)}</span></div><div class="pbody p-${pg.tab}">${RENDER[pg.tab]()}</div>`;
    const box = el.querySelector(".chartbox");
    if (box && drawChart) box.innerHTML = drawChart(Math.max(320, box.clientWidth), Math.max(90, box.clientHeight || 260));
    fitAll(el);
    el.scrollTop = y;
  }
  $("#page").addEventListener("click", (e) => {
    const b = e.target.closest("[data-g],[data-lane],[data-run],[data-goto],[data-tour],[data-day],[data-part]");
    if (!b) return;
    if (b.dataset.part) { pg.part = b.dataset.part; return refresh(); }
    if (b.dataset.tour != null) return tour(+b.dataset.tour);
    if (b.dataset.day) { ctx.load(b.dataset.day); ctx.seek(SCENARIOS[b.dataset.day].default_cursor); const g = big(b.dataset.day)[0]; if (g && frameG(g.index)) ctx.select(g.index); return show("situation"); }
    if (b.dataset.goto) { if (b.dataset.lane) pg.lane = b.dataset.lane; return show(b.dataset.goto); }
    if (b.dataset.g != null) { ctx.select(+b.dataset.g); return refresh(); }
    if (b.dataset.lane) { pg.lane = b.dataset.lane; return refresh(); }
    if (b.dataset.run) { pg.run = b.dataset.run; return refresh(); }
  });
  $("#page").addEventListener("change", (e) => {
    if (e.target.id === "evalon") { pg.evaluation = e.target.checked; refresh(); }
    if (e.target.id === "trusteval") { pg.trusteval = e.target.checked; refresh(); }
  });
  const jb = $("#jump");
  jb.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const r = jump(jb.value);
    $("#jump-hint").textContent = r.hint || "";
    if (r.c == null) return;
    ctx.seek(r.c);
    if (r.g != null) ctx.select(r.g, pg.tab === "network");
    refresh();
  });

  // ------------------------------------------------------------ what the page shows, as text (stage/check_ui.py)
  function read() {
    const el = $("#page"), T = (sel, root = el) => [...root.querySelectorAll(sel)].map((e) => e.textContent.replace(/\s+/g, " ").trim());
    const out = { tab: pg.tab, hidden: el.hidden, title: el.querySelector(".ptitle h2")?.textContent ?? null };
    if (pg.tab === "situation") {
      out.tiles = [...el.querySelectorAll(".ktile")].map((t) => [t.querySelector(".kval").firstChild.textContent, t.querySelector(".kd")?.textContent ?? null, t.querySelector(".ksub").textContent]);
      out.feed = T(".feed b"); out.matrix = T(".vm > b").filter((_, i) => i % 2 === 0); out.ring = el.querySelector(".ring")?.textContent ?? null;
    }
    if (pg.tab === "queues") {
      out.lanes = [...el.querySelectorAll("button.lane")].map((b) => [b.dataset.lane, b.textContent.trim()]);
      out.rows = [...el.querySelectorAll("table.queue tbody tr")].map((tr) => [...tr.children].map((td) => td.textContent.trim()).filter((_, i) => i !== 4));
      out.skew = Math.max(0, ...[...el.querySelectorAll("table.ptable")].flatMap((t) => {  // px between a header and its column
        const h = [...t.querySelectorAll("thead th")].map((x) => x.getBoundingClientRect().left);
        return [...t.querySelectorAll("tbody tr:not(.off)")].flatMap((tr) => [...tr.children].map((td, i) => Math.abs(td.getBoundingClientRect().left - h[i])));
      }));
      out.other = [...el.querySelectorAll("table.ptable:not(.queue) tbody tr")].map((tr) => [...tr.children].map((td) => (td.querySelector(".full") || td).textContent.trim()));
    }
    out.hyp = T(".bal circle title"); out.legend = T(".legend-row .pchip");
    const d = el.querySelector(".detail");
    if (d) out.detail = { title: T(".dtitle", d)[0], meta: T(".meta b", d), action: T(".note.who span", d)[0] ?? null, notes: T(".note:not(.who) span", d), caps: T(".cap", d), explanation: d.querySelector(".dexp").textContent };
    if (pg.tab === "audit") out.audit = { rows: el.querySelectorAll("table.log tbody tr").length, kinds: [...el.querySelectorAll("table.log tbody tr")].map((tr) => tr.children[1].textContent.trim()), chips: T(".legend-row .pchip"), notes: T(".note span") };
    if (pg.tab === "evaluation") out.evaluation = { metrics: T(".metric b"), notes: T(".note span") };
    if (pg.tab === "results") out.results = T(".cb b.mono");
    if (pg.tab === "collective") out.collective = { nodes: [...el.querySelectorAll(".node")].map((n) => [n.querySelector("b").textContent, n.querySelector(".pchip").textContent]),
      published: !!el.querySelector(".note.ok"), narrowed: [...(el.querySelectorAll("table.ptable")[0]?.querySelectorAll("tbody tr") || [])].map((tr) => tr.children[3].textContent) };
    return out;
  }

  return { show, refresh, jump, read, pg, TOUR, tour, get tab() { return pg.tab; } };
}
