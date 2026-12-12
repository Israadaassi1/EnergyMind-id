/* SHAHID web demo, core functions (no DOM). Loaded by the page and by tests/test_web_demo.py through Node.
 * SIMULATED data only. Two computations here are checked against Python by tests/test_web_demo.py:
 *   evidenceStrength  = shahid/detect.py score(), method bayes, frozen parameters (results/detector_params.json)
 *   verifyChain       = shahid/explain.py _verify() on a format-2 log, checking the stored bytes of every line
 * Everything else the page shows (verdicts, evidence, explanations, routes) is copied from stored replays. */
(function (root) {
  "use strict";

  // ---------------------------------------------------------------- SHA-256 (FIPS 180-4), UTF-8 input
  const KS = new Uint32Array([
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);

  function utf8(str) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(str);
    const out = [];
    for (const ch of str) {
      let c = ch.codePointAt(0);
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
      else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
      else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    }
    return Uint8Array.from(out);
  }

  function sha256hex(str) {
    const msg = utf8(str);
    const nBits = msg.length * 8;
    const total = ((msg.length + 9 + 63) >> 6) << 6;
    const buf = new Uint8Array(total);
    buf.set(msg);
    buf[msg.length] = 0x80;
    const view = new DataView(buf.buffer);
    view.setUint32(total - 8, Math.floor(nBits / 0x100000000));
    view.setUint32(total - 4, nBits >>> 0);
    const H = new Uint32Array([0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                               0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]);
    const W = new Uint32Array(64);
    const rotr = (x, n) => (x >>> n) | (x << (32 - n));
    for (let off = 0; off < total; off += 64) {
      for (let t = 0; t < 16; t++) W[t] = view.getUint32(off + 4 * t);
      for (let t = 16; t < 64; t++) {
        const s0 = rotr(W[t - 15], 7) ^ rotr(W[t - 15], 18) ^ (W[t - 15] >>> 3);
        const s1 = rotr(W[t - 2], 17) ^ rotr(W[t - 2], 19) ^ (W[t - 2] >>> 10);
        W[t] = (W[t - 16] + s0 + W[t - 7] + s1) >>> 0;
      }
      let a = H[0], b = H[1], c = H[2], d = H[3], e = H[4], f = H[5], g = H[6], h = H[7];
      for (let t = 0; t < 64; t++) {
        const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        const ch = (e & f) ^ (~e & g);
        const t1 = (h + S1 + ch + KS[t] + W[t]) >>> 0;
        const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        const maj = (a & b) ^ (a & c) ^ (b & c);
        const t2 = (S0 + maj) >>> 0;
        h = g; g = f; f = e; e = (d + t1) >>> 0; d = c; c = b; b = a; a = (t1 + t2) >>> 0;
      }
      H[0] = (H[0] + a) >>> 0; H[1] = (H[1] + b) >>> 0; H[2] = (H[2] + c) >>> 0; H[3] = (H[3] + d) >>> 0;
      H[4] = (H[4] + e) >>> 0; H[5] = (H[5] + f) >>> 0; H[6] = (H[6] + g) >>> 0; H[7] = (H[7] + h) >>> 0;
    }
    return Array.from(H, (x) => x.toString(16).padStart(8, "0")).join("");
  }

  // ---------------------------------------------------------------- decision-log chain (explain.py _verify)
  const GENESIS = "0".repeat(64);

  /** Verify a format-2 hash-chained log given as its stored lines. Each line is canonical JSON (sorted keys,
   * ", " and ": " separators), so the hashed text is the line with its own `"hash": "<h>", ` removed.
   * Returns {ok, reason, line} with the reasons of shahid/explain.py. */
  function verifyChain(lines, anchor) {
    let prev = GENESIS, logId = null;
    const hashes = [];
    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i];
      let e;
      try { e = JSON.parse(raw); } catch (err) { e = null; }
      const malformed = { ok: false, reason: "malformed line (not a JSON entry with prev and hash)", line: i };
      if (!e || typeof e.hash !== "string" || typeof e.prev !== "string") return malformed;
      if (e.prev !== prev) {
        return { ok: false, reason: "prev hash does not match: an entry was deleted, inserted or reordered", line: i };
      }
      const needle = '"hash": "' + e.hash + '", ';
      const at = raw.indexOf(needle);
      if (at < 0 || raw.indexOf(needle, at + 1) >= 0) return malformed;
      const body = raw.slice(0, at) + raw.slice(at + needle.length);
      if (sha256hex(body) !== e.hash) return { ok: false, reason: "hash does not match: the entry was edited", line: i };
      if (e.seq !== i) return { ok: false, reason: "sequence number " + e.seq + " where " + i + " was expected", line: i };
      if (logId !== null && e.log_id !== logId) return { ok: false, reason: "log_id changed inside the log", line: i };
      logId = e.log_id;
      prev = e.hash;
      hashes.push(e.hash);
    }
    if (anchor) {
      const n = anchor.count;
      if (hashes.length < n) {
        return { ok: false, reason: "truncated: the log has " + hashes.length + " entries, its anchor records " + n,
                 line: hashes.length };
      }
      if (n > 0 && hashes[n - 1] !== anchor.head) {
        return { ok: false, reason: "rewritten: the entry the anchor records as head is not in this chain", line: n - 1 };
      }
      if (n > 0 && logId !== anchor.log_id) return { ok: false, reason: "rewritten: log_id differs from the anchor", line: 0 };
      return { ok: true, reason: "anchored: count and head match the anchor", line: null };
    }
    if (!lines.length) return { ok: true, reason: "empty", line: null };
    return { ok: true, reason: "no anchor: proves no entry was edited in place, not that nothing was deleted", line: null };
  }

  // ---------------------------------------------------------------- the frozen detector's evidence strength
  function tLogKernel(x, loc, scale, nu) {   // Student-t log density without its constant (it cancels in the ratio)
    const z = (x - loc) / scale;
    return -Math.log(scale) - (nu + 1) / 2 * Math.log1p(z * z / nu);
  }

  function lgamma(x) {                      // Lanczos, for plotting densities only
    const g = 7, c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
      -176.61503916999185, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1;
    let a = c[0];
    const t = x + g + 0.5;
    for (let i = 1; i < g + 2; i++) a += c[i] / (x + i);
    return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
  }

  function tDensity(x, loc, scale, nu) {
    const k = lgamma((nu + 1) / 2) - lgamma(nu / 2) - 0.5 * Math.log(nu * Math.PI);
    return Math.exp(k + tLogKernel(x, loc, scale, nu));
  }

  /** shahid/detect.py score(ev, "bayes", p): {verdict, post, reason}. post = evidence strength for COMMS_FAILURE. */
  function evidenceStrength(R, M, sO, sC, p) {
    if (Math.abs(M) < p.min_expected_kwh) {
      return { verdict: "UNCERTAIN", post: null, reason: "expected energy of silent group too small for the balance" };
    }
    const nu = p.t_df;
    const llr = tLogKernel(R, M, sC, nu) - tLogKernel(R, 0, sO, nu);
    const prior = Math.log(p.prior_comms / (1 - p.prior_comms));
    const z = Math.max(-50, Math.min(50, llr + prior));
    const post = 1 / (1 + Math.exp(-z));
    const a = p.abstain_band;
    if (post >= 1 - a) return { verdict: "COMMS_FAILURE", post: post, reason: "" };
    if (post <= a) return { verdict: "OUTAGE", post: post, reason: "" };
    return { verdict: "UNCERTAIN", post: post, reason: "posterior " + post.toFixed(2) + " inside abstention band" };
  }

  // ---------------------------------------------------------------- replay time
  function minutes(ts) {                    // "YYYY-MM-DD HH:MM:SS" -> minutes since epoch (no time zone)
    const m = /^(\d{4})-(\d\d)-(\d\d)[ T](\d\d):(\d\d)/.exec(ts);
    return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) / 60000;
  }

  function intervalIndex(day, ts) {         // index in the replayed day (0 = 00:00) of a timestamp
    return Math.round((minutes(ts) - minutes(day.trace[0].interval_start)) / 15);
  }

  function clock(i) {
    const m = ((i % 96) + 96) % 96 * 15;
    return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
  }

  /** ui/state.py meter_view: intervals since meter m's last known reading at replay time c (0 = reporting). */
  function meterLag(arrival, c, m) {
    for (let s = c - 1; s >= 0; s--) {
      const a = arrival[s][m];
      if (a >= 0 && a <= c) return c - 1 - s;
    }
    return c;
  }

  /** Where a silent group stands at replay time c: hidden (not yet a group), forming, or decided. */
  function groupTimes(day, g, K) {
    const onset = intervalIndex(day, g.onset);
    const decided = g.record && g.record.decided_at ? intervalIndex(day, g.record.decided_at)
      : onset + K + (g.decided_lead || 0);
    return { onset: onset, visible: onset + K, decided: decided };
  }

  function groupStatus(day, g, c, K) {
    const t = groupTimes(day, g, K);
    if (c < t.onset + 1) return "hidden";
    if (c < t.decided) return "forming";
    return "decided";
  }

  /** The meters an injected event silences, as indices into day.meter_id (truth of the attack, never shown to
   * the detector). */
  function affectedMeters(day, ev) {
    const idx = [];
    for (let m = 0; m < day.meter_id.length; m++) {
      if (ev.type === "outage" && day.feeder[m] === ev.feeder) idx.push(m);
      else if (ev.type === "comms_failure" && ev.concentrator !== undefined && day.concentrator_id[m] === ev.concentrator) idx.push(m);
      else if (ev.type === "comms_failure" && ev.meters && ev.meters.indexOf(m) >= 0) idx.push(m);
    }
    return idx;
  }

  /** The silent group that answers an injected event: same onset, largest overlap with the silenced meters. */
  function answerGroup(day, ev) {
    const start = Math.round(ev.hour * 4);
    const ids = new Set(affectedMeters(day, ev).map((m) => day.meter_id[m]));
    let best = null, bestN = 0;
    for (const g of day.groups) {
      if (intervalIndex(day, g.onset) !== start) continue;
      const n = g.meters.filter((x) => ids.has(x)).length;
      if (n > bestN) { best = g; bestN = n; }
    }
    return { group: best, overlap: bestN, silenced: ids.size };
  }

  /** Compare SHAHID's answer with the injected truth: match, abstain, withheld, wrong, or none. */
  function outcome(ev, g) {
    if (!g) return "none";
    if (g.escalation && g.escalation.verdict_withheld) return "withheld";
    if (g.verdict === "UNCERTAIN") return "abstain";
    const truth = ev.type === "outage" ? "OUTAGE" : "COMMS_FAILURE";
    return g.verdict === truth ? "match" : "wrong";
  }

  const api = { sha256hex, verifyChain, GENESIS, evidenceStrength, tDensity, tLogKernel, minutes, intervalIndex,
                clock, meterLag, groupTimes, groupStatus, affectedMeters, answerGroup, outcome };
  root.ShahidCore = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
