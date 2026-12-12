// The opening film's voice-over (made once by stage/voice.py, embedded by build.mjs; nothing is fetched). The film
// follows the voice: each caption starts with its line. Without the recording the film plays silent, at its own pace.
import { VOICE } from "../data/voice.js";

export const LEAD = 0.5;  // seconds of picture before the first word
const TAIL = 1.6;         // the title stays this long after the last one

// Film time as a smooth increasing function of seconds since the start: through one anchor per line (a caption starts
// just before its words), by monotone cubic pieces (Fritsch-Carlson), so the camera never jumps or runs backwards.
export function pacing(lines, starts, end) {
  const x = [0, ...lines.map(([a]) => a + LEAD - 0.15), lines[lines.length - 1][1] + LEAD + TAIL], y = [0, ...starts, end];
  const n = x.length, d = [], m = [];
  for (let i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / (x[i + 1] - x[i]));
  m[0] = d[0]; m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) m[i] = 2 / (1 / d[i - 1] + 1 / d[i]);  // harmonic mean: monotone
  const f = (t) => {
    if (t >= x[n - 1]) return y[n - 1] + (t - x[n - 1]) * m[n - 1];
    let i = 0; while (i < n - 2 && t >= x[i + 1]) i++;
    const h = x[i + 1] - x[i], s = Math.max(0, t - x[i]) / h, r = 1 - s;
    return y[i] * (1 + 2 * s) * r * r + h * m[i] * s * r * r + y[i + 1] * s * s * (3 - 2 * s) + h * m[i + 1] * s * s * (s - 1);
  };
  f.seconds = x[n - 1];
  return f;
}

// The captions, each kept until its line has been said.
export const held = (captions, lines, pace, last) => captions.map(([a, b, s], i) =>
  [a, Math.max(b, Math.min(pace(lines[i][1] + LEAD + 0.5), (captions[i + 1] ? captions[i + 1][0] : last) - 0.05)), s]);

// The browser allows sound only after a click on the page, unless the visitor plays sound here often: `allowed` says so.
export class Voice {
  static get recorded() { return VOICE; }
  constructor() {
    this.on = true; this.ctx = new AudioContext(); this.gain = this.ctx.createGain(); this.gain.connect(this.ctx.destination);
    this.ready = this.ctx.decodeAudioData(Uint8Array.from(atob(VOICE.mp3), (c) => c.charCodeAt(0)).buffer).then((b) => { this.buffer = b; });
  }
  get allowed() { return this.ctx.state === "running"; }
  play() {  // call with the film's start: the two clocks run side by side
    this.ctx.resume(); this.src = this.ctx.createBufferSource(); this.src.buffer = this.buffer; this.src.connect(this.gain);
    this.src.start(this.ctx.currentTime + LEAD);
  }
  toggle() { this.on = !this.on; this.gain.gain.setTargetAtTime(this.on ? 1 : 0, this.ctx.currentTime, 0.05); return this.on; }
  stop() { this.gain.gain.setTargetAtTime(0, this.ctx.currentTime, 0.12); setTimeout(() => this.ctx.close(), 700); }  // a short fade, when skipped
}
