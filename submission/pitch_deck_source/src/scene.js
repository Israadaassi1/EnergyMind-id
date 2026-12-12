// The 3D neighbourhood of the pitch deck, in the look of SHAHID Stage. An illustration: it decides nothing.
// Colour carries meaning as on the site: rose = outage, cyan = only data lost, amber = not decided, periwinkle = reporting.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

export const HUE = { report: 0x8b9cff, outage: 0xfb7185, lost: 0x22d3ee, unsure: 0xfbbf24, flow: 0xeae6ff, old: 0x6f86c9, next: 0xf4f7ff };
const ZENITH = 0x02050d, HORIZON = 0x0a1530;
const V = (x, y, z) => new THREE.Vector3(x, y, z), C = (h) => new THREE.Color(h);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const smooth = (t) => t * t * t * (t * (6 * t - 15) + 10);          // no sudden start, no sudden stop
let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// Three camera places on one line: the camera only comes closer or draws back, it never swings round.
export const PLACES = {
  street:      { cam: [17, 33, 57],  look: [0, 1, 1] },
  transformer: { cam: [10, 14, 38],  look: [0, 3.7, 3] },
  district:    { cam: [34, 74, 112], look: [0, 0, -8] },
};

const RING_FS = `uniform float uTime, uAlpha, uCore; varying vec2 vUv;
float ang(float a, float b) { return atan(sin(a - b), cos(a - b)); } float sq(float x) { return x * x; }
void main() { vec2 p = vUv * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x), R = 0.7;
  float core = exp(-sq((r - R) / uCore)), glow = exp(-sq((r - R) / 0.045)) * 0.55 + exp(-sq((r - R) / 0.15)) * 0.16;
  float h = ang(a, uTime * 0.25), hot = exp(-h * h * 5.0) * 1.3 + exp(-sq(ang(a, uTime * 0.25 + 3.1416)) * 9.0) * 0.5;
  vec3 col = vec3(1.0) * core * (1.0 + hot) + mix(vec3(0.16, 0.3, 0.78), vec3(0.42, 0.42, 0.9), 0.5 + 0.5 * sin(a * 2.0 + uTime * 0.3)) * glow * (1.0 + 1.6 * hot);
  gl_FragColor = vec4(col * uAlpha, 1.0); }`;                        // the site's eclipse ring (stage/src/scene.js)
function ring(radius, core) {
  const s = (2 * radius) / 0.7;
  return new THREE.Mesh(new THREE.PlaneGeometry(s, s), new THREE.ShaderMaterial({ fragmentShader: RING_FS, transparent: true, depthWrite: false,
    vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uTime: { value: 0 }, uAlpha: { value: 1 }, uCore: { value: core } } }));
}

class Glows {                                                        // every light point of the scene in one draw call
  constructor(n) {
    this.n = 0; const g = this.geo = new THREE.BufferGeometry();
    this.p = new Float32Array(n * 3); this.c = new Float32Array(n * 4); this.s = new Float32Array(n);
    g.setAttribute("position", new THREE.BufferAttribute(this.p, 3)); g.setAttribute("aC", new THREE.BufferAttribute(this.c, 4)); g.setAttribute("aS", new THREE.BufferAttribute(this.s, 1));
    this.mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uS: { value: 900 } },
      vertexShader: "attribute vec4 aC; attribute float aS; uniform float uS; varying vec4 vC; void main() { vC = aC; vec4 m = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * m; gl_PointSize = aC.a > 0.004 ? aS * uS / -m.z : 0.0; }",
      fragmentShader: "varying vec4 vC; void main() { float d = length(gl_PointCoord - 0.5) * 2.0; float k = max(0.0, 1.0 - d); gl_FragColor = vec4(vC.rgb * (k * k * 0.75 + pow(k, 7.0) * 1.6) * vC.a, 1.0); }" });
    this.mesh = new THREE.Points(g, this.mat); this.mesh.frustumCulled = false;
  }
  begin() { this.n = 0; }
  add(v, size, col, a) { const i = this.n++; this.p[3 * i] = v.x; this.p[3 * i + 1] = v.y; this.p[3 * i + 2] = v.z; this.c[4 * i] = col.r; this.c[4 * i + 1] = col.g; this.c[4 * i + 2] = col.b; this.c[4 * i + 3] = a; this.s[i] = size; }
  end() { this.geo.setDrawRange(0, this.n); for (const k of ["position", "aC", "aS"]) this.geo.attributes[k].needsUpdate = true; }
}

class Batch {                                                        // what never moves: one mesh per material
  constructor() { this.by = new Map(); }
  add(geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], parent = null) {
    const m = new THREE.Matrix4().compose(V(...pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), V(1, 1, 1));
    if (parent) m.premultiply(parent);
    const g = (geo.index ? geo.toNonIndexed() : geo.clone()).applyMatrix4(m);
    for (const k of Object.keys(g.attributes)) if (k !== "position" && k !== "normal") g.deleteAttribute(k);
    if (!this.by.has(mat)) this.by.set(mat, []); this.by.get(mat).push(g);
  }
  into(scene, cast = true) { for (const [mat, list] of this.by) { const o = new THREE.Mesh(mergeGeometries(list), mat); o.castShadow = cast && !mat.isMeshBasicMaterial; o.receiveShadow = true; scene.add(o); } }
}
const std = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: .78, metalness: .08, flatShading: true, ...o });
const hexShape = (r) => { const s = new THREE.Shape(); for (let i = 0; i < 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3; s[i ? "lineTo" : "moveTo"](Math.cos(a) * r, Math.sin(a) * r); } s.closePath(); return s; };
const hexPrism = (r, h) => { const g = new THREE.ExtrudeGeometry(hexShape(r), { depth: h, bevelEnabled: false }); g.rotateX(-Math.PI / 2); return g; };
const hexLine = (r, y, w) => { const p = []; for (let i = 0; i <= 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3; p.push(V(Math.cos(a) * r, y, -Math.sin(a) * r)); }
  const c = new THREE.CurvePath(); for (let i = 0; i < 6; i++) c.add(new THREE.LineCurve3(p[i], p[i + 1])); return new THREE.TubeGeometry(c, 120, w, 5, false); };
const sag = (a, b, k) => { const m = a.clone().lerp(b, .5); m.y -= k; return new THREE.QuadraticBezierCurve3(a, m, b); };

export class Scene3D {
  constructor(canvas, labelHost, { lite, calm }) {
    this.lite = lite; this.calm = calm; this.host = labelHost; this.labels = new Map(); this.t = 0;
    const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
    const gl = r.getContext(), x = gl.getExtension("WEBGL_debug_renderer_info");
    const small = /Intel|Basic|SwiftShader/.test(x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : "");
    this.ratio = Math.min(devicePixelRatio, lite || small ? 1 : 1.5);
    r.toneMapping = THREE.ACESFilmicToneMapping; r.shadowMap.enabled = !lite; r.shadowMap.autoUpdate = false;
    const s = this.scene = new THREE.Scene(); s.background = C(ZENITH); s.fog = new THREE.FogExp2(HORIZON, .0034);
    this.cam = new THREE.PerspectiveCamera(36, 1, .5, 1200);
    const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: lite || small ? 0 : 4 });
    this.comp = new EffectComposer(r, rt); this.comp.addPass(new RenderPass(s, this.cam));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .5, .6, .72); if (!lite) this.comp.addPass(this.bloom);
    this.comp.addPass(new OutputPass());
    this.from = this.to = this.now = this.place("street", 1.25); this.move0 = 0; this.moveD = 0;
    this.lights(); this.world(); this.town(); this.props();
    this.glow = new Glows(1400); s.add(this.glow.mesh);
    r.shadowMap.needsUpdate = true;
    addEventListener("resize", () => this.resize()); this.resize();
  }
  resize() {
    const w = innerWidth, h = innerHeight; this.r.setPixelRatio(this.ratio); this.r.setSize(w, h, false); this.comp.setPixelRatio(this.ratio); this.comp.setSize(w, h); this.bloom.setSize(w * this.ratio / 2, h * this.ratio / 2);   // the glow at half size: it is blurred anyway
    this.cam.aspect = w / h; if (this.chart) { const n = Math.max(0, 1.6 - w / h); this.chart.position.x = .7 + n * 5; this.tanks.position.x = .9 + n * 3; this.chart.scale.setScalar(1); } for (const l of this.labels.values()) l.w = 0; this.cam.setViewOffset(w, h, -.195 * w, 0, w, h);   // the picture's centre sits right of the text, on every slide
  }

  // ------------------------------------------------------------------ camera
  place(name, k = 1) { const p = PLACES[name], l = V(...p.look); return { cam: V(...p.cam).sub(l).multiplyScalar(k).add(l), look: l }; }
  glide(name, k, seconds) { this.from = { cam: this.now.cam.clone(), look: this.now.look.clone() }; this.to = this.place(name, k); this.move0 = performance.now(); this.moveD = this.calm ? 0 : seconds * 1000; }
  far(name, k) { return this.place(name, k).cam.distanceTo(this.now.cam); }

  lights() {
    this.scene.add(new THREE.HemisphereLight(0x8ea4d6, 0x060b1a, 1.5));
    const sun = new THREE.DirectionalLight(0xd6def2, 1.9); sun.position.set(-34, 52, 30); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 40, bottom: -40, near: 1, far: 160 }); sun.shadow.bias = -.0005;
    const rim = new THREE.DirectionalLight(0x4c66c4, 1.3); rim.position.set(40, 20, -40); this.scene.add(sun, rim);
    const p = this.core = new THREE.PointLight(0xc5d4f2, 16, 40, 1.6); p.position.set(0, 7, 0); this.scene.add(p);
  }

  world() {
    const s = this.scene;
    const dome = new THREE.Mesh(new THREE.SphereGeometry(900, 40, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
      vertexShader: "varying vec3 vP; void main() { vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "varying vec3 vP; void main() { float y = clamp(vP.y, 0.0, 1.0); vec3 c = mix(vec3(0.0031,0.0075,0.0296), vec3(0.0006,0.0015,0.004), pow(y, 0.55)) + vec3(0.0103,0.0284,0.1329) * exp(-abs(vP.y) * 8.0) * 0.5; gl_FragColor = vec4(c, 1.0); }" }));
    s.add(dome);
    this.waves = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 } },
      vertexShader: "attribute vec2 aL; uniform float uT; varying float vU; void main() { vec3 p = position; float l = aL.x; p.y += sin(p.x*.03+uT*.16+l*.11)*7. + sin(p.x*.07-uT*.2+l*.05)*2.6 + l*.5; vU = aL.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }",
      fragmentShader: "varying float vU; void main() { float f = smoothstep(0.,.3,vU)*smoothstep(1.,.6,vU); gl_FragColor = vec4(mix(vec3(.10,.17,.48), vec3(.26,.30,.66), vU) * .22 * f, 1.); }" });
    const pos = [], aL = []; for (let l = 0; l < 46; l++) for (let i = 0; i < 150; i++) for (const k of [i, i + 1]) { pos.push((k / 150 - .5) * 520, 0, 0); aL.push(l, k / 150); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("aL", new THREE.Float32BufferAttribute(aL, 2));
    const w = new THREE.LineSegments(g, this.waves); w.position.set(30, -6, -190); w.rotation.z = -.05; w.frustumCulled = false; s.add(w);
    // the district floor: dark hexagons; 149 of them rise on the Tunisia slide
    const cells = []; for (let i = -34; i <= 34; i++) for (let j = -34; j <= 34; j++) { const x = (i + j / 2) * 2.75, z = j * 2.38, d = Math.hypot(x, z); if (d > 36 && d < 118) cells.push([x, z, d]); }
    const floor = new THREE.InstancedMesh(hexPrism(1.52, .6), std(0x0b1734, { roughness: .9 }), cells.length), m = new THREE.Matrix4();
    cells.forEach(([x, z], i) => floor.setMatrixAt(i, m.makeTranslation(x, -2.4 - rnd() * .5, z))); s.add(floor); this.cells = cells;
    this.horizon = ring(35.5, .0035); this.horizon.rotation.x = -Math.PI / 2; this.horizon.position.y = -1.2; s.add(this.horizon);
  }

  platform(b, r, M) {
    b.add(hexPrism(r, 2.2), M.base, [0, -2.2, 0]); b.add(hexPrism(r * .974, .05), M.ground, [0, 0, 0]); b.add(hexLine(r + .25, .06, r * .0045), M.edge);
  }

  town() {
    const b = new Batch(), M = this.M = { base: std(0x0a1530), ground: std(0x101e40, { roughness: .95 }), road: std(0x0a1430, { roughness: .95 }), edge: new THREE.MeshBasicMaterial({ color: 0x93a9e6 }),
      wall: std(0x3b5288), roof: std(0x24386e), roof2: std(0x2c3f86), door: std(0x14224a), pale: std(0xb9c6e6), steel: std(0x5a6ea2, { metalness: .35, roughness: .5 }), dark: std(0x1c2c58, { metalness: .4 }), wire: std(0x31457c), pole: std(0x46598c) };
    this.platform(b, 30, M);
    // the transformer: the witness
    b.add(new THREE.BoxGeometry(5.6, .5, 4.6), M.pale, [0, .3, 0]); b.add(new THREE.BoxGeometry(3.4, 2.6, 2.6), M.steel, [0, 1.85, 0]);
    for (let x = -1.4; x < 1.45; x += .35) for (const z of [1.5, -1.5]) b.add(new THREE.BoxGeometry(.12, 2.1, .5), M.dark, [x, 1.75, z]);
    for (const x of [-.9, 0, .9]) { b.add(new THREE.CylinderGeometry(.16, .22, 1.2, 10), M.pale, [x, 3.7, 0]); b.add(new THREE.SphereGeometry(.2, 10, 8), M.pale, [x, 4.35, 0]); }
    this.eye = ring(1.5, .028); this.eye.position.set(0, 7, 0); this.scene.add(this.eye);
    this.beam = new THREE.Mesh(new THREE.CylinderGeometry(.05, .13, 46, 12, 1, true), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { a: { value: .13 } },
      vertexShader: "varying float y; void main() { y = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }", fragmentShader: "uniform float a; varying float y; void main() { gl_FragColor = vec4(vec3(.62,.72,1.) * a * pow(max(0., 1. - y), 1.8), 1.); }" }));
    this.beam.position.y = 27; this.scene.add(this.beam);
    // the data concentrator and the control room
    const T = V(-17, 0, -3); this.mast = V(-17, 13.4, -3);
    b.add(new THREE.CylinderGeometry(.3, .7, 11, 6), M.pale, [T.x, 5.5, T.z]); for (let y = 1.5; y < 10.5; y += 1.6) b.add(new THREE.TorusGeometry(.66 - y * .03, .06, 6, 12), M.steel, [T.x, y, T.z], [Math.PI / 2, 0, 0]);
    b.add(new THREE.CylinderGeometry(.07, .07, 2.4, 6), M.pale, [T.x, 12.2, T.z]);
    const K = [2, 0, -21]; b.add(new THREE.BoxGeometry(9, 4.4, 5.4), M.wall, [K[0], 2.2, K[2]]); b.add(new THREE.BoxGeometry(9.5, .35, 5.9), M.roof2, [K[0], 4.55, K[2]]); b.add(new THREE.CylinderGeometry(1, .5, .25, 18), M.pale, [K[0] + 2.6, 5.5, K[2]], [.7, 0, 0]);
    const scr = new THREE.MeshBasicMaterial({ color: 0x5d7fe0 }); for (let i = 0; i < 4; i++) b.add(new THREE.PlaneGeometry(1.5, 1), scr, [K[0] - 2.9 + i * 1.95, 2.5, K[2] + 2.72]);
    // four streets of twelve houses. Street 0 and 1 face the camera's free side, 2 and 3 the others
    this.houses = []; this.streets = []; const walls = [], winAt = [];
    [45, 315, 135, 225].forEach((deg, si) => {
      const a = deg * Math.PI / 180, d = V(Math.cos(a), 0, Math.sin(a)), n = V(-d.z, 0, d.x), ry = Math.atan2(d.x, d.z), spans = []; let prev = V(0, 4.4, 0);
      b.add(new THREE.BoxGeometry(2.6, .08, 19), M.road, [d.x * 14.2, .1, d.z * 14.2], [0, ry, 0]);
      for (let k = 0; k < 6; k++) {
        const L = 5.5 + 3.3 * k, p = d.clone().multiplyScalar(L).addScaledVector(n, 1.7), top = V(p.x, 4.4, p.z);
        b.add(new THREE.CylinderGeometry(.08, .12, 4.6, 6), M.pole, [p.x, 2.3, p.z]); b.add(new THREE.BoxGeometry(1.1, .09, .09), M.pole, [p.x, 4.35, p.z], [0, ry + Math.PI / 2, 0]);
        const c = sag(prev, top, .4); spans.push(c); b.add(new THREE.TubeGeometry(c, 10, .04, 4), M.wire); prev = top;
        for (const sgn of [-1, 1]) {
          const h = d.clone().multiplyScalar(L + .4).addScaledVector(n, sgn * 4.7), face = Math.atan2(p.x - h.x, p.z - h.z), sc = .88 + .05 * ((si * 7 + k * 3 + sgn + 9) % 5);
          const Q = new THREE.Matrix4().compose(h, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, face, 0)), V(sc, sc, sc));
          b.add(new THREE.BoxGeometry(2.4, 1.8, 2.2), M.wall, [0, 1.05, 0], [0, 0, 0], Q); b.add(new THREE.ConeGeometry(1.95, 1.1, 4), (k + si + (sgn > 0)) % 2 ? M.roof : M.roof2, [0, 2.5, 0], [0, Math.PI / 4, 0], Q);
          b.add(new THREE.PlaneGeometry(.45, .8), M.door, [0, .55, 1.112], [0, 0, 0], Q); b.add(new THREE.BoxGeometry(.32, .42, .16), M.pale, [1.33, 1, .45], [0, 0, 0], Q);
          b.add(new THREE.TubeGeometry(sag(top, V(h.x, 2, h.z), .25), 6, .025, 3), M.wire);
          for (const x of [-.6, .6]) winAt.push(new THREE.Matrix4().makeTranslation(x, 1.25, 1.115).premultiply(Q));
          this.houses.push({ at: h, meter: V(1.5, 1.1, .5).applyMatrix4(Q), street: si, k, lit: 1, rep: 1, mark: 0, want: { lit: 1, rep: 1, mark: 0 }, hue: C(HUE.unsure), due: 0, ph: rnd(),
            link: new THREE.QuadraticBezierCurve3(V(1.5, 1.1, .5).applyMatrix4(Q), h.clone().lerp(this.mast, .5).setY(13 + 3 * rnd()), this.mast) });
        }
      }
      this.streets.push({ spans, power: 1 });
    });
    b.into(this.scene);
    this.win = new THREE.InstancedMesh(new THREE.PlaneGeometry(.58, .52), new THREE.MeshBasicMaterial({ color: 0xffffff }), winAt.length); winAt.forEach((m, i) => { this.win.setMatrixAt(i, m); this.win.setColorAt(i, C(0xffffff)); }); this.scene.add(this.win);
    // the marker over a silent meter, as on the site: a column of light and a ring on the ground, in the colour of its class
    const cone = new THREE.CylinderGeometry(.5, .62, 7.5, 20, 1, true); cone.translate(0, 3.75, 0);
    this.markCol = new THREE.InstancedBufferAttribute(new Float32Array(48 * 4), 4); cone.setAttribute("iCol", this.markCol);
    this.marks = new THREE.InstancedMesh(cone, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: "attribute vec4 iCol; varying vec4 vC; varying float y; void main() { vC = iCol; y = uv.y; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }",
      fragmentShader: "varying vec4 vC; varying float y; void main() { gl_FragColor = vec4(vC.rgb * vC.a * (.02 + .42 * pow(max(0., 1. - y), 1.7)), 1.); }" }), 48);
    this.houses.forEach((h, i) => this.marks.setMatrixAt(i, new THREE.Matrix4().makeTranslation(h.at.x, .1, h.at.z))); this.marks.frustumCulled = false; this.scene.add(this.marks);
  }

  // which: number of houses in street order. state: normal | silent | outage | lost | shed (load shedding: one item for a person)
  mark(count, state, quick) {
    const t = performance.now(), S = { normal: [1, 1, 0], silent: [.62, 0, 1], outage: [0, 0, 1], lost: [1, 0, 1], shed: [0, 0, .8] };
    this.houses.forEach((h, i) => {
      const [lit, rep, mark] = S[i < count ? state : "normal"]; h.want = { lit, rep, mark };
      if (i < count && state !== "normal") h.next = C({ silent: HUE.unsure, outage: HUE.outage, lost: HUE.lost, shed: HUE.unsure }[state]);
      h.due = t + (quick ? 0 : h.street * 260 + h.k * 110);
    });
  }

  // ------------------------------------------------------------------ the figures that stand in the scene
  column(g, x, z, r, color, glass) {
    const o = new THREE.Group(); o.position.set(x, .12, z); g.add(o);
    const body = new THREE.Mesh(hexPrism(r, 1), new THREE.MeshStandardMaterial({ color: C(color).multiplyScalar(.35), emissive: color, emissiveIntensity: color === HUE.old ? .22 : .5, roughness: .45 })); o.add(body);
    const cap = new THREE.Mesh(hexLine(r * 1.02, 0, .045), new THREE.MeshBasicMaterial({ color: 0xffffff })); o.add(cap);
    if (glass) { const G = hexPrism(r * 1.22, glass); o.add(new THREE.Mesh(G, new THREE.MeshBasicMaterial({ color: 0x8fb0f0, transparent: true, opacity: .05, depthWrite: false })), new THREE.LineSegments(new THREE.EdgesGeometry(G), new THREE.LineBasicMaterial({ color: 0x8fb0f0, transparent: true, opacity: .5 }))); }
    return { o, body, cap, h: 0, want: 0 };
  }
  props() {
    const g = this.tanks = new THREE.Group(); g.position.set(.9, 0, 14.3); g.rotation.y = .2; this.scene.add(g);
    this.tM = this.column(g, -3.1, 0, 1.05, HUE.report, 7.2); this.tR = this.column(g, 3.1, 0, 1.05, HUE.next, 7.2); this.tanksOn = 0;
    const c = this.chart = new THREE.Group(); c.position.set(.7, .1, 16.6); c.rotation.y = .2; this.scene.add(c);
    const plate = new THREE.Mesh(new THREE.BoxGeometry(11.8, .12, 2.8), new THREE.MeshStandardMaterial({ color: 0x14244e, roughness: .4, transparent: true, opacity: .85 })); plate.position.x = 1.15; c.add(plate);
    this.pairs = [[24.8, 1.1], [9.2, 1.0], [5.4, 1.1]].map(([a, b], i) => [this.column(c, -3.7 + i * 3.95, 0, .62, HUE.old), this.column(c, -2 + i * 3.95, 0, .62, HUE.next)].map((o, k) => Object.assign(o, { val: [a, b][k] * .29 })));
    // two more simulated neighbourhoods for the sharing slide
    const n = this.nodes = new THREE.Group(); this.scene.add(n); this.nodeAt = [V(33, 0, -46), V(-17, 0, -62)];
    for (const p of this.nodeAt) {
      const b = new Batch(), M = this.M, O = new THREE.Matrix4().makeTranslation(p.x, 0, p.z), win = new THREE.MeshBasicMaterial({ color: 0xdfe6ff });
      for (const [geo, mat, y] of [[hexPrism(14, 1.8), M.base, -1.8], [hexPrism(13.5, .05), M.ground, 0], [hexLine(14.2, .06, .1), M.edge, 0]]) b.add(geo, mat, [0, y, 0], [0, 0, 0], O);
      b.add(new THREE.BoxGeometry(2.8, 2.6, 2.4), M.steel, [0, 1.3, 0], [0, 0, 0], O);
      for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283 + .2, r = 5.2 + (i % 3) * 2.6, Q = new THREE.Matrix4().compose(V(p.x + Math.cos(a) * r, 0, p.z + Math.sin(a) * r), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -a - Math.PI / 2, 0)), V(1, 1, 1));
        b.add(new THREE.BoxGeometry(2, 1.5, 1.8), M.wall, [0, .8, 0], [0, 0, 0], Q); b.add(new THREE.ConeGeometry(1.6, .9, 4), M.roof2, [0, 2, 0], [0, .785, 0], Q); b.add(new THREE.PlaneGeometry(.9, .5), win, [0, .95, .92], [0, 0, 0], Q); }
      b.into(n, false);
    }
    const arc = (a, b, h) => new THREE.QuadraticBezierCurve3(a, a.clone().lerp(b, .5).setY(h), b), [A, B] = this.nodeAt;
    this.hub = V(6, 9, -36); this.arcs = [arc(V(A.x, 4, A.z), this.hub, 22), arc(V(0, 8, 0), this.hub, 26), arc(V(B.x, 4, B.z), this.hub, 24)]; this.stopAt = this.arcs[0].getPoint(.5);
    const hb = new Batch(), H = new THREE.Matrix4().makeTranslation(this.hub.x, 0, this.hub.z); hb.add(hexPrism(4.6, 1.2), this.M.base, [0, -1.2, 0], [0, 0, 0], H); hb.add(hexLine(4.7, .05, .09), this.M.edge, [0, 0, 0], [0, 0, 0], H); hb.add(hexPrism(1.5, 6), this.M.steel, [0, 0, 0], [0, 0, 0], H); hb.into(n, false);
    this.hubRing = ring(1.9, .03); this.hubRing.position.copy(this.hub).setY(10.4); n.add(this.hubRing);
    this.arcMat = new THREE.MeshBasicMaterial({ color: 0x9fb4f2, transparent: true, opacity: 0 }); for (const c of this.arcs) n.add(new THREE.Mesh(new THREE.TubeGeometry(c, 50, .11, 5), this.arcMat)); this.nodesOn = 0;
    // 149 substations
    this.pinCells = this.cells.filter(([x, z, d]) => d < 88 && z * .35 - x < 55 && !(x < -20 && z > 30)).map((c, i) => [c[2] + (i * 7919 % 97) * .35, c]).sort((a, b) => a[0] - b[0]).slice(0, 149).map((x) => x[1]);
    this.pins = new THREE.InstancedMesh(hexPrism(.8, 1), std(0x3f5ba8, { emissive: 0x2a46a0, emissiveIntensity: .5 }), 149); this.pins.frustumCulled = false; this.scene.add(this.pins); this.pinsOn = 0;
    this.want = {};
  }
  show(want) { this.want = want || {}; }                              // tanks:[m, r] | chart: 1|2 | nodes | pins

  label(id, html, at, cls = "") {
    let l = this.labels.get(id); if (!l) { const el = document.createElement("div"); el.className = "lab"; this.host.append(el); this.labels.set(id, l = { el }); }
    if (l.html !== html + cls) { l.el.innerHTML = html; l.el.className = "lab " + cls; l.html = html + cls; l.w = 0; } l.at = at; l.on = true; requestAnimationFrame(() => l.el.classList.toggle("on", l.on));
  }
  hush(keep = []) { for (const [id, l] of this.labels) if (!keep.includes(id)) { l.on = false; l.el.classList.remove("on"); } }

  // ------------------------------------------------------------------ one frame
  frame(dt) {
    const t = this.t += dt, now = performance.now(), W = this.want, k = 1 - Math.exp(-dt * 2.6), G = this.glow, tmp = this.tmp || (this.tmp = V(0, 0, 0)); G.begin();
    const u = this.moveD ? clamp((now - this.move0) / this.moveD) : 1, e = smooth(u);
    this.now = { cam: this.from.cam.clone().lerp(this.to.cam, e), look: this.from.look.clone().lerp(this.to.look, e) };
    this.cam.position.copy(this.now.cam); if (!this.calm) { const d = this.now.cam.distanceTo(this.now.look); this.cam.position.x += Math.sin(t * .13) * d * .012; this.cam.position.y += Math.sin(t * .19) * d * .005; }
    this.cam.lookAt(this.now.look); this.cam.updateMatrixWorld();
    this.waves.uniforms.uT.value = t; for (const r of [this.horizon, this.eye]) r.material.uniforms.uTime.value = t;
    this.horizon.material.uniforms.uAlpha.value += ((W.horizon ?? .42) - this.horizon.material.uniforms.uAlpha.value) * k;
    this.eye.quaternion.copy(this.cam.quaternion); this.hubRing.quaternion.copy(this.cam.quaternion); this.hubRing.material.uniforms.uTime.value = t;
    this.lit = (this.lit ?? 1) + ((W.dark ? .12 : 1) - (this.lit ?? 1)) * k; this.eye.material.uniforms.uAlpha.value = this.lit; this.beam.material.uniforms.a.value = .13 * this.lit; this.eye.position.y = 7 + Math.sin(t * .8) * .12;
    // houses
    const warm = this.warm || (this.warm = C(0xffe2b8)), night = this.night || (this.night = C(0x0b1430)), rep = C(HUE.report), flow = C(HUE.flow), col = new THREE.Color(), pw = [0, 0, 0, 0];
    this.houses.forEach((h, i) => {
      if (now >= h.due) { const q = 1 - Math.exp(-dt * 4); for (const f of ["lit", "rep", "mark"]) h[f] += (h.want[f] - h[f]) * q; if (h.next) h.hue.lerp(h.next, q); }
      col.copy(night).lerp(warm, h.lit).multiplyScalar(.35 + 1.15 * h.lit); this.win.setColorAt(2 * i, col); this.win.setColorAt(2 * i + 1, col); pw[h.street] += h.lit / 12;
      const a = h.mark * (.85 + .15 * Math.sin(t * 1.8 + i)), A = this.markCol.array; A[4 * i] = h.hue.r; A[4 * i + 1] = h.hue.g; A[4 * i + 2] = h.hue.b; A[4 * i + 3] = a;
      if (h.rep > .02) { G.add(h.meter, 1.1, rep, .75 * h.rep); h.link.getPoint((t * .11 + h.ph) % 1, tmp); G.add(tmp, .8, rep, .8 * h.rep); }
      if (h.mark > .02) G.add(h.meter, 1.5, h.hue, .8 * a);
    });
    this.win.instanceColor.needsUpdate = this.markCol.needsUpdate = true;
    this.streets.forEach((s, j) => { s.power += ((pw[j] < .35 ? 0 : 1) - s.power) * k; for (let i = 0; i < 7; i++) { const p = ((t * .07 + i / 7) % 1) * 6, n = Math.min(5, Math.floor(p)); s.spans[n].getPoint(p - n, tmp); G.add(tmp, 1.25, flow, .85 * s.power); } });
    G.add(this.mast, 3, rep, .35 + .3 * Math.max(0, Math.sin(t * 2.4)));
    // figures
    const grow = (c, on, speed = 1.7) => { c.h += (c.want * on - c.h) * (1 - Math.exp(-dt * speed)); c.body.scale.y = Math.max(.02, c.h); c.cap.position.y = Math.max(.02, c.h) + .01; };
    this.tanksOn += ((W.tanks ? 1 : 0) - this.tanksOn) * k * 1.4; this.tanks.visible = this.tanksOn > .02; this.tanks.scale.setScalar(Math.max(.001, smooth(clamp(this.tanksOn * 1.05))));
    if (W.tanks) [this.tM.want, this.tR.want] = W.tanks; grow(this.tM, 1); grow(this.tR, 1);
    this.chartOn = (this.chartOn || 0) + ((W.chart ? 1 : 0) - (this.chartOn || 0)) * k * 1.4; this.chart.visible = this.chartOn > .02; this.chart.scale.setScalar(Math.max(.001, smooth(clamp(this.chartOn * 1.05))));
    for (const [a, b] of this.pairs) { a.want = a.val; b.want = b.val; grow(a, W.chart ? 1 : 0); grow(b, W.chart > 1 ? 1 : 0); b.o.visible = b.h > .02; }
    this.nodesOn += ((W.nodes ? 1 : 0) - this.nodesOn) * k; this.nodes.visible = this.nodesOn > .01; this.nodes.position.y = -14 * (1 - smooth(clamp(this.nodesOn))); this.nodes.scale.setScalar(.6 + .4 * smooth(clamp(this.nodesOn)));
    this.arcMat.opacity = .55 * clamp(this.nodesOn * 2 - 1); if (this.arcMat.opacity > .02) { const a = this.arcMat.opacity * 1.5, red = this.red || (this.red = C(HUE.outage)); this.arcs.forEach((c, j) => { for (let i = 0; i < 3; i++) { const u = (t * .09 + i / 3 + j * .2) % 1; if (!j && i === 0) { c.getPoint(Math.min(.5, u), tmp); G.add(tmp, 5, red, a * 1.3 * (u > .9 ? (1 - u) * 10 : 1)); continue; } c.getPoint(u, tmp); G.add(tmp, 3, flow, a); } }); }
    this.pinsOn += ((W.pins ? 1 : 0) - this.pinsOn) * (1 - Math.exp(-dt * 1.1)); this.pins.visible = this.pinsOn > .005;
    if (this.pins.visible) { const m = new THREE.Matrix4(), v = V(0, 0, 0), q = new THREE.Quaternion(); this.pinCells.forEach(([x, z], i) => { const a = clamp(this.pinsOn * 1.6 - i / 149 * .55), h = a * (2.2 + (i * 37 % 11) * .34); m.compose(v.set(x, -1.9, z), q, V(1, Math.max(.001, h), 1)); this.pins.setMatrixAt(i, m); tmp.set(x, -1.7 + h, z); G.add(tmp, 2.6, rep, .7 * a); }); this.pins.instanceMatrix.needsUpdate = true; }
    G.end(); G.mat.uniforms.uS.value = innerHeight * this.ratio / (2 * Math.tan(this.cam.fov * Math.PI / 360));
    for (const l of this.labels.values()) { if (!l.at) continue; const p = tmp.copy(typeof l.at === "function" ? l.at() : l.at).project(this.cam); l.w = l.w || l.el.offsetWidth / 2 + 10; const X = clamp((p.x + 1) / 2 * innerWidth, l.w, innerWidth - l.w); l.el.style.transform = `translate(-50%,-100%) translate(${X.toFixed(1)}px,${((1 - p.y) / 2 * innerHeight).toFixed(1)}px)`; }
    if (this.lite) this.r.render(this.scene, this.cam); else this.comp.render();
  }
  top(c, dy = .5) { return () => c.o.localToWorld(V(0, c.h + dy, 0)); }
}
