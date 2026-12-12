// The 3D network: cables from the grid's coordinates, one house per smart meter, the transformer meter as the
// witness, energy flowing out of the transformer and a data ping for every reading that arrives. It only draws
// what the exported replay says (stage/export.py); it decides nothing. Colours that carry a meaning (the classes)
// are the console's (ui/theme.py); the blue and violet of sky, ring, cables and flow carry none.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

// class colours (ui/theme.py COLORS); REPORTING is the stage's own, kept apart from the grey of a withheld verdict
export const HUE = { REPORTING: 0x8b9cff, UNCERTAIN: 0xfbbf24, OUTAGE: 0xfb7185, COMMS_FAILURE: 0x22d3ee,
  UNSUPPORTED: 0xa8b3c7, UPSTREAM: 0xa8b3c7, FLOW: 0xeae6ff };
const HORIZON = 0x0a1530, ZENITH = 0x02050d;  // navy, not electric blue

const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)) >>> 0) / 4294967296;
const ease = (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);

function radialTexture(stops) {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  stops.forEach(([o, col]) => r.addColorStop(o, col)); g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// the eclipse ring: a thin white core, a violet-blue glow, a hot flare that travels round it, and an inner comet
const RING_VS = `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const RING_FS = `
uniform float uTime, uAlpha, uComet, uCore, uSpin;
varying vec2 vUv;
float ang(float a, float b) { return atan(sin(a - b), cos(a - b)); }
float sq(float x) { return x * x; }  // not pow(x, 2.0): pow is undefined for x < 0 in GLSL, and NaN on some drivers
void main() {
  vec2 p = vUv * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x), R = 0.7;
  float core = exp(-sq((r - R) / uCore));
  float glow = exp(-sq((r - R) / 0.045)) * 0.55 + exp(-sq((r - R) / 0.15)) * 0.16;
  float h = ang(a, uTime * uSpin); float hot = exp(-h * h * 5.0) * 1.3 + exp(-sq(ang(a, uTime * uSpin + 3.1416)) * 9.0) * 0.5;
  vec3 blue = vec3(0.16, 0.3, 0.78), violet = vec3(0.42, 0.42, 0.9), magenta = vec3(0.78, 0.45, 0.9);
  vec3 col = vec3(1.0) * core * (1.0 + hot) + mix(blue, violet, 0.5 + 0.5 * sin(a * 2.0 + uTime * 0.3)) * glow * (1.0 + 1.6 * hot)
           + magenta * hot * glow * 0.55;
  float d = ang(a, -uTime * 0.55 + 1.2);
  float tail = d > 0.0 ? exp(-d * 2.2) : exp(d * 50.0);
  float Rc = 0.42;
  col += mix(violet, vec3(1.0), tail) * (exp(-sq((r - Rc) / 0.01)) * 1.5 + exp(-sq((r - Rc) / 0.05)) * 0.35) * tail * uComet;
  col += blue * exp(-sq((r - 0.48) / 0.08)) * 0.12 * uComet;
  gl_FragColor = vec4(col * uAlpha, 1.0);
}`;
export function eclipseRing(radius, core = 0.006) {
  const s = (2 * radius) / 0.7;
  const m = new THREE.ShaderMaterial({
    vertexShader: RING_VS, fragmentShader: RING_FS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide, uniforms: { uTime: { value: 0 }, uAlpha: { value: 1 }, uComet: { value: 0 }, uCore: { value: core }, uSpin: { value: 0.25 } },
  });
  return new THREE.Mesh(new THREE.PlaneGeometry(s, s), m);
}

// ---- few draw calls. A house is a dozen parts; drawn one by one they cost the processor more than a frame allows. What
// never moves is merged per material; what changes per house (colour, opacity, size) is one attribute of one mesh per kind.
function tinted(m, chunk, line) {  // iCol: a colour and a strength per house, in place of one material per house
  m.onBeforeCompile = (s) => {
    s.vertexShader = "attribute vec4 iCol; varying vec4 vCol;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvCol = iCol;");
    s.fragmentShader = "varying vec4 vCol;\n" + s.fragmentShader.replace(`#include <${chunk}>`, `#include <${chunk}>\n${line}`);
  };
  m.customProgramCacheKey = () => line; return m;
}
class Layer extends THREE.InstancedMesh {  // one glow of every house: set(house, size, opacity) and paint(house, colour)
  constructor(geo, opts, at) {
    super(geo, tinted(new THREE.MeshBasicMaterial(opts), "color_fragment", "diffuseColor = vCol;"), at.length);
    this.at = at.map((m) => m.elements); this.frustumCulled = false;
    this.col = new THREE.InstancedBufferAttribute(new Float32Array(at.length * 4), 4); geo.setAttribute("iCol", this.col);
    at.forEach((m, i) => this.setMatrixAt(i, m));
  }
  paint(i, c) { c.toArray(this.col.array, 4 * i); this.col.needsUpdate = true; }
  set(i, size, opacity) {  // size 0 when it cannot be seen: nothing is drawn for it
    const e = this.at[i], a = this.instanceMatrix.array, s = opacity > 0 ? size : 0;
    for (let k = 0; k < 12; k++) a[16 * i + k] = e[k] * s;
    this.col.array[4 * i + 3] = opacity; this.instanceMatrix.needsUpdate = this.col.needsUpdate = true;
  }
}
function merged(parts) {  // one mesh per material from meshes that never move
  const by = new Map();
  for (const o of parts) { if (!by.has(o.material)) by.set(o.material, []); by.get(o.material).push(o); }
  return [...by].map(([m, list]) => {
    const o = new list[0].constructor(mergeGeometries(list.map((p) => { p.updateWorldMatrix(true, false); return p.geometry.clone().applyMatrix4(p.matrixWorld); })), m);
    o.castShadow = list[0].castShadow; o.receiveShadow = list[0].receiveShadow; return o;
  });
}

export class Stage {
  constructor(canvas, labelHost, opts = {}) {
    this.lite = !!opts.lite; this.calm = !!opts.reduced;
    this.canvas = canvas;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "high-performance" });
    const gl = r.getContext(), gpu = gl.getExtension("WEBGL_debug_renderer_info");  // a chip that shares the processor's memory: start where it can keep pace
    const small = this.lite || (gpu && /Intel|Microsoft Basic|SwiftShader/.test(gl.getParameter(gpu.UNMASKED_RENDERER_WEBGL)));
    this.pixelRatio = Math.min(window.devicePixelRatio, small ? 1 : 1.5); r.setPixelRatio(this.pixelRatio);
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0;
    r.shadowMap.enabled = !this.lite; r.shadowMap.type = THREE.PCFShadowMap;
    r.shadowMap.autoUpdate = false;  // neither the sun nor anything that casts a shadow moves: drawn once, in build()
    this.labels = new CSS2DRenderer({ element: labelHost });
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(ZENITH);
    this.scene.fog = new THREE.FogExp2(HORIZON, 0.0005);
    this.camera = new THREE.PerspectiveCamera(38, 1, 2, 12000);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.07, maxPolarAngle: 1.4, minDistance: 60, maxDistance: 4200, autoRotateSpeed: 0.18 });
    this.composer = new EffectComposer(r);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.78, 0.7, 0.6);
    if (!this.lite) this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.dot = radialTexture([[0, "rgba(255,255,255,1)"], [0.25, "rgba(255,255,255,.75)"], [1, "rgba(255,255,255,0)"]]);
    this.tween = null; this.ringAnim = null; this.time = 0; this.raycaster = new THREE.Raycaster();
    this.lights(); this.sky();
    addEventListener("resize", () => this.resize()); this.resize();
  }

  lights() {
    this.scene.add(new THREE.HemisphereLight(0x8ea4d6, 0x060b1a, 1.3));
    const sun = this.sun = new THREE.DirectionalLight(0xd6def2, 1.35);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004;
    this.rim = new THREE.DirectionalLight(0x4c66c4, 0.9);
    this.scene.add(sun, sun.target, this.rim);
  }

  sky() {  // a dome from deep indigo at the horizon to near black overhead
    const m = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { h: { value: new THREE.Color(HORIZON) }, z: { value: new THREE.Color(ZENITH) }, glow: { value: new THREE.Color(0x1a2f66) } },
      vertexShader: `varying vec3 vP; void main() { vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform vec3 h, z, glow; varying vec3 vP;
        void main() { float y = clamp(vP.y, 0.0, 1.0); vec3 c = mix(h, z, pow(y, 0.55)) + glow * exp(-y * 7.0) * 0.4; gl_FragColor = vec4(c, 1.0); }`,
    });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(9000, 48, 24), m); this.scene.add(this.dome);
  }

  setRatio(r) { this.pixelRatio = r; this.renderer.setPixelRatio(r); this.composer.setPixelRatio(r); this.resize(); }
  resize() {
    const w = innerWidth, h = innerHeight;
    this.renderer.setSize(w, h, false); this.composer.setSize(w, h); this.labels.setSize(w, h);
    this.bloom.setSize(w, h); this.camera.aspect = w / h; this.offset();
  }
  // panels cover the edges of the picture: its centre moves to the middle of the free part (left, right, top, bottom in px)
  frameTo(l, r, t, b) { this.want = [(r - l) / 2, (b - t) / 2]; if (!this.shift) this.shift = [0, 0]; }
  offset() { const w = innerWidth, h = innerHeight, [x, y] = this.shift || [0, 0]; this.camera.setViewOffset(w, h, x, y, w, h); }

  // ---------------------------------------------------------------- the network, built once per grid
  build(topo) {
    if (this.world) { this.scene.remove(this.world); this.world.traverse(o => { if (o.isCSS2DObject) o.element.remove(); }); }
    const W = this.world = new THREE.Group(); this.scene.add(W);
    const P = ([e, n]) => new THREE.Vector3(e, 0, -n);   // metres east, metres north -> three.js (north = -z)
    const edges = topo.edges.map(([a, b, c, d]) => [P([a, b]), P([c, d])]);
    const box = new THREE.Box3(); edges.forEach(([a, b]) => box.expandByPoint(a).expandByPoint(b));
    this.center = box.getCenter(new THREE.Vector3()); this.size = box.getSize(new THREE.Vector3());
    const span = Math.max(this.size.x, this.size.z, 200);
    this.dome.position.copy(this.center);

    // ground: dark indigo, a faint survey grid and a pool of light under the network
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), new THREE.MeshStandardMaterial({ color: 0x050a18, roughness: 0.92, metalness: 0.1 }));
    ground.rotation.x = -Math.PI / 2; ground.position.copy(this.center).setY(-0.2); ground.receiveShadow = true; W.add(ground);
    const grid = new THREE.GridHelper(5000, 125, 0x1d3160, 0x0f1a36);
    grid.position.copy(this.center).setY(0); grid.material.transparent = true; grid.material.opacity = 0.5; W.add(grid);
    const pool = new THREE.Mesh(new THREE.PlaneGeometry(span * 2.2, span * 2.2), new THREE.MeshBasicMaterial({
      map: radialTexture([[0, "rgba(46,86,180,.26)"], [0.45, "rgba(40,60,140,.09)"], [1, "rgba(0,0,0,0)"]]),
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    pool.rotation.x = -Math.PI / 2; pool.position.copy(this.center).setY(0.25); W.add(pool);
    const s = this.sun; s.position.copy(this.center).add(new THREE.Vector3(-500, 900, -350)); s.target.position.copy(this.center);
    this.rim.position.copy(this.center).add(new THREE.Vector3(600, 300, 700));
    const half = span * 0.62;
    Object.assign(s.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 10, far: 3000 }); s.shadow.camera.updateProjectionMatrix();

    // the witness horizon: the eclipse ring, hung in the sky for the opening, laid round the network for the replay
    this.ringR = span * 0.66;
    this.ring = eclipseRing(this.ringR, 0.0045); W.add(this.ring);
    this.layRing(1);

    // streets under the cables, then the cables themselves, glowing electric blue
    const road = new THREE.MeshStandardMaterial({ color: 0x0b1428, roughness: 0.9 });
    const fixed = [];  // merged at the end of build()
    const cable = new THREE.MeshStandardMaterial({ color: 0x3f68c8, emissive: 0x2f58c0, emissiveIntensity: 0.95, roughness: 0.4 });
    for (const [a, b] of edges) {
      const len = a.distanceTo(b); if (len < 0.5) continue;
      const mid = a.clone().add(b).multiplyScalar(0.5), ang = Math.atan2(b.x - a.x, b.z - a.z);
      const st = new THREE.Mesh(new THREE.BoxGeometry(14, 0.3, len + 14), road);
      st.position.copy(mid).setY(0.05); st.rotation.y = ang; st.receiveShadow = true; fixed.push(st);
      const cb = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.6, len), cable);
      cb.position.copy(mid).setY(0.6); cb.rotation.y = ang; fixed.push(cb);
    }

    // transformer kiosk: the witness, with its own small ring and a beam of light
    const kiosk = new THREE.Group(); W.add(kiosk);
    const body = new THREE.Mesh(new THREE.BoxGeometry(22, 15, 15), new THREE.MeshStandardMaterial({ color: 0x14203e, roughness: 0.45, metalness: 0.4 }));
    body.position.y = 7.5; body.castShadow = true; kiosk.add(body);
    const band = new THREE.Mesh(new THREE.BoxGeometry(22.6, 1.6, 15.6), new THREE.MeshBasicMaterial({ color: 0xf2f0ff }));
    band.position.y = 12; kiosk.add(band);
    this.halo = eclipseRing(30, 0.02); this.halo.rotation.x = -Math.PI / 2; this.halo.position.y = 30;
    this.halo.material.uniforms.uSpin.value = 1.1; kiosk.add(this.halo);
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(3, 7, 420, 32, 1, true), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uTime: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uTime; varying vec2 vUv;
        void main() { float a = pow(max(0.0, 1.0 - vUv.y), 2.2) * (0.3 + 0.06 * sin(uTime * 2.0 + vUv.y * 20.0)); gl_FragColor = vec4(vec3(0.5, 0.6, 0.9) * a * 0.8, 1.0); }`,
    }));
    beam.position.y = 225; kiosk.add(beam); this.beam = beam;
    const glowL = new THREE.PointLight(0x6f8fe0, 1.8, 260, 1.6); glowL.position.y = 40; kiosk.add(glowL);
    const tl = document.createElement("div"); tl.className = "txlabel";
    tl.innerHTML = "Transformer meter<span>the witness: it still counts the energy behind it</span>";
    const tlo = new CSS2DObject(tl); tlo.position.set(0, 52, 0); kiosk.add(tlo); this.txLabel = tlo;

    // houses: one per meter, beside its bus, turned to face the street
    const nearestDir = (p) => {
      let best = null, bd = Infinity;
      for (const [a, b] of edges) {
        const ab = b.clone().sub(a), t = THREE.MathUtils.clamp(p.clone().sub(a).dot(ab) / Math.max(ab.lengthSq(), 1e-6), 0, 1);
        const d = a.clone().add(ab.clone().multiplyScalar(t)).distanceTo(p);
        if (d < bd && ab.lengthSq() > 1) { bd = d; best = ab.normalize(); }
      }
      return best || new THREE.Vector3(1, 0, 0);
    };
    const wall = new THREE.MeshStandardMaterial({ color: 0x1b2a4e, roughness: 0.75 });
    const edgeM = new THREE.LineBasicMaterial({ color: 0x86a2dc, transparent: true, opacity: 0.5 });
    const roofM = new THREE.MeshStandardMaterial({ color: 0x293d6c, roughness: 0.6 });
    const pvM = new THREE.MeshStandardMaterial({ color: 0x0f1a3a, emissive: 0xa3e635, emissiveIntensity: 0.25, roughness: 0.3, metalness: 0.6 });
    const winM = new THREE.MeshStandardMaterial({ color: 0x08101f, emissive: 0xc4d2f2, emissiveIntensity: 0.45 });
    const mastM = new THREE.MeshStandardMaterial({ color: 0x2a3a62 });
    const at = { beacon: [], col: [], disc: [], wave: [], ping: [], mark: [] }, v = new THREE.Vector3(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
    const flat = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0));
    const bodies = [];
    this.houses = []; this.pickables = [];
    topo.meters.forEach((m, i) => {
      const R = rng(1000 + i), bus = P(m.xy), dir = nearestDir(bus), side = new THREE.Vector3(-dir.z, 0, dir.x).multiplyScalar(i % 2 ? 1 : -1);
      const w = 16 + 7 * R(), d = 13 + 6 * R(), h = 8 + 6 * R(), roofH = 4 + 3 * R();
      const g = new THREE.Group(); g.position.copy(bus).add(side.clone().multiplyScalar(16 + d / 2)); g.rotation.y = Math.atan2(dir.x, dir.z);
      const bg = new THREE.BoxGeometry(w, h, d), b = new THREE.Mesh(bg, wall); b.position.y = h / 2; b.castShadow = b.receiveShadow = true; g.add(b);
      const ed = new THREE.LineSegments(new THREE.EdgesGeometry(bg), edgeM); ed.position.y = h / 2; g.add(ed);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(Math.hypot(w, d) / 2 * 1.02, roofH, 4, 1), roofM);
      roof.rotation.y = Math.PI / 4; roof.scale.set(w / Math.hypot(w, d) * Math.SQRT2, 1, d / Math.hypot(w, d) * Math.SQRT2);
      roof.position.y = h + roofH / 2; roof.castShadow = true; g.add(roof);
      const win = new THREE.Mesh(new THREE.BoxGeometry(w * 0.7, h * 0.22, 0.3), winM); win.position.set(0, h * 0.55, d / 2 + 0.1); g.add(win);
      if (m.pv > 0) { const pv = new THREE.Mesh(new THREE.BoxGeometry(w * 0.55, 0.3, d * 0.4), pvM); pv.position.set(0, h + roofH * 0.42, d * 0.16); pv.rotation.x = -0.45; g.add(pv); }
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 12, 6), mastM);
      mast.position.y = h + roofH + 6; g.add(mast);
      g.updateMatrixWorld(true);  // g is not in the scene: its parts are merged below, and body and roof stay for pick()
      const top = h + roofH + 12.5;
      for (const [k, y, lay] of [["beacon", top], ["col", h + roofH + 27], ["disc", 0.4, 1], ["wave", 0.6, 1], ["ping", top, 1], ["mark", 0.9, 1]]) {
        at[k].push(g.matrixWorld.clone().multiply(new THREE.Matrix4().compose(v.set(0, y, 0), lay ? flat : q, one)));
      }
      fixed.push(...g.children.filter((o) => o !== b)); bodies.push(b);
      b.userData.meter = i; roof.userData.meter = i; this.pickables.push(b, roof);
      this.houses.push({ g, glow: 0, glowTarget: 0, waveT: 9, pingT: 9, code: 0, top, meta: m });
    });
    const [walls] = merged(bodies), nv = walls.geometry.attributes.position.count;  // 24 corners per house, so the tint of house i is at 24 i
    tinted(wall, "emissivemap_fragment", "totalEmissiveRadiance += vCol.rgb * vCol.a;");
    this.tint = new THREE.BufferAttribute(new Float32Array(nv * 4), 4); walls.geometry.setAttribute("iCol", this.tint); W.add(walls, ...merged(fixed));
    const light = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }, both = { side: THREE.DoubleSide };
    const L = this.layers = {
      beacon: new Layer(new THREE.SphereGeometry(1.9, 16, 12), {}, at.beacon),
      col: new Layer(new THREE.CylinderGeometry(3, 9, 55, 24, 1, true), { ...light, ...both }, at.col),
      disc: new Layer(new THREE.CircleGeometry(22, 40), light, at.disc),
      wave: new Layer(new THREE.RingGeometry(0.86, 1, 64), { ...light, ...both }, at.wave),
      ping: new Layer(new THREE.RingGeometry(2.4, 3.0, 32), { transparent: true, depthWrite: false, ...both }, at.ping),
      mark: new Layer(new THREE.RingGeometry(17, 20.5, 48), { transparent: true, depthWrite: false, ...both }, at.mark),
    };
    const reporting = new THREE.Color(HUE.REPORTING), ping = new THREE.Color(0xc9c3ff), white = new THREE.Color(0xffffff);
    this.houses.forEach((_, i) => { L.beacon.paint(i, reporting); L.ping.paint(i, ping); L.mark.paint(i, white); for (const k in L) L[k].set(i, 1, k === "beacon" ? 1 : 0); });
    W.add(...Object.values(L)); this.renderer.shadowMap.needsUpdate = true;

    // energy particles: out of the transformer along every cable (direction from a walk of the tree)
    const key = v => `${Math.round(v.x)}:${Math.round(v.z)}`, adj = new Map();
    edges.forEach(([a, b], k) => { for (const [p, q] of [[a, b], [b, a]]) { if (!adj.has(key(p))) adj.set(key(p), []); adj.get(key(p)).push([k, q, p]); } });
    let root = null, rd = Infinity; for (const [a, b] of edges) for (const p of [a, b]) { const d = p.length(); if (d < rd) { rd = d; root = p; } }
    const oriented = [], seen = new Set(), queue = [root], done = new Set([key(root)]);
    while (queue.length) {
      const p = queue.shift();
      for (const [k, q] of adj.get(key(p)) || []) { if (seen.has(k)) continue; seen.add(k); oriented.push([p, q]); if (!done.has(key(q))) { done.add(key(q)); queue.push(q); } }
    }
    edges.forEach(([a, b], k) => { if (!seen.has(k)) oriented.push([a, b]); });
    const seg = [], pos = [];
    for (const [a, b] of oriented) { const n = Math.max(1, Math.round(a.distanceTo(b) / 18)); for (let j = 0; j < n; j++) { seg.push([a, b, j / n, a.distanceTo(b)]); pos.push(0, 0, 0); } }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    this.flow = new THREE.Points(geo, new THREE.PointsMaterial({ color: HUE.FLOW, size: 15, map: this.dot, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true, opacity: 0.95 }));
    this.flowSeg = seg; W.add(this.flow);

    // dust: faint motes drifting up through the light, for depth
    const N = this.lite ? 0 : 700, dp = new Float32Array(N * 3), rnd = rng(7);
    for (let k = 0; k < N; k++) { dp[3 * k] = this.center.x + (rnd() - 0.5) * span * 2.4; dp[3 * k + 1] = rnd() * span * 0.9; dp[3 * k + 2] = this.center.z + (rnd() - 0.5) * span * 2.4; }
    const dg = new THREE.BufferGeometry(); dg.setAttribute("position", new THREE.BufferAttribute(dp, 3));
    this.dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: 0xa9bce6, size: 4, map: this.dot, transparent: true, opacity: 0.4, depthWrite: false, blending: THREE.AdditiveBlending }));
    this.dustTop = span * 0.9; W.add(this.dust);

    this.flowRate = 0.5; this.groupLabels = new Map();
  }

  // the ring's two poses: k = 0 hung upright over the network (the opening), k = 1 laid round it (the replay)
  layRing(k) {
    const e = ease(k), R = this.ringR;
    this.ring.rotation.x = -Math.PI / 2 * e;
    this.ring.position.copy(this.center).setY(R * 1.02 * (1 - e) + 1.5 * e);
    this.ring.position.z = this.center.z - R * 0.15 * (1 - e);
    this.ring.material.uniforms.uComet.value = 1 - e;
    this.ring.material.uniforms.uAlpha.value = 1 - 0.35 * e;
    this.ring.material.uniforms.uCore.value = 0.0045 + 0.004 * e;
  }

  // ---------------------------------------------------------------- state at one replay time
  setMeters(codes, codeNames, arrivedNow) {
    this.houses.forEach((h, i) => {
      const name = codeNames[codes[i]], c = new THREE.Color(HUE[name]);
      if (codes[i] && codes[i] !== h.code && arrivedNow) h.waveT = 0;  // a meter falls silent or its class changes: a shock wave
      h.code = codes[i]; for (const k of ["beacon", "col", "disc", "wave"]) this.layers[k].paint(i, c);
      this.layers.beacon.set(i, codes[i] ? 1.8 : 1, 1); h.glowTarget = codes[i] ? 0.16 : 0;
      for (let k = 24 * i; k < 24 * i + 24; k++) this.tint.setXYZW(k, c.r, c.g, c.b, codes[i] ? 0.55 : 0);
      if (!codes[i] && arrivedNow && arrivedNow[i]) h.pingT = 0;
    });
    this.tint.needsUpdate = true;
  }

  mark(list) {  // a white ring on the ground round each house a visitor has chosen (src/inject.js); no class colour: nothing is decided
    const on = new Set(list); this.houses.forEach((_, i) => this.layers.mark.set(i, 1, on.has(i) ? 0.8 : 0));
  }

  drawnColor(i) { return new THREE.Color().fromArray(this.layers.beacon.col.array, 4 * i).getHexString(); }  // for stage/check_ui.py

  setFlow(rate) { this.flowRate = rate; }

  groupLabel(id, meters, text, color, onClick) {
    let o = this.groupLabels.get(id);
    if (!o) {
      const el = document.createElement("div"), pill = document.createElement("div");
      pill.className = "glabel"; pill.onclick = onClick; el.appendChild(pill); el.dy = 0;
      o = new CSS2DObject(el); this.world.add(o); this.groupLabels.set(id, o);
    }
    const c = new THREE.Vector3(); let top = 0;
    meters.forEach(i => { c.add(this.houses[i].g.position); top = Math.max(top, this.houses[i].top); });
    c.multiplyScalar(1 / meters.length); o.position.copy(c).setY(top + 26);
    const pill = o.element.firstChild; pill.textContent = text; pill.style.setProperty("--c", color);
    o.visible = true; o.userData.keep = true;
  }
  sweepLabels() { for (const o of this.groupLabels.values()) { if (!o.userData.keep) o.visible = false; o.userData.keep = false; } }

  centroid(meters) { const c = new THREE.Vector3(); meters.forEach(i => c.add(this.houses[i].g.position)); return c.multiplyScalar(1 / meters.length); }

  // ---------------------------------------------------------------- camera
  overviewPose() {
    const c = this.center, span = Math.max(this.size.x, this.size.z);
    return { pos: c.clone().add(new THREE.Vector3(span * 0.55, span * 0.62, span * 0.5)), target: c.clone() };
  }
  introPose() {  // face-on through the upright ring, the network on the ground beneath it
    const c = this.center, R = this.ringR;
    return { pos: c.clone().add(new THREE.Vector3(0, R * 0.62, R * 3.35)), target: c.clone().add(new THREE.Vector3(0, R * 0.78, -R * 0.15)) };
  }
  flyTo(target, dist = 320, dur = 1.1, dir = new THREE.Vector3(0.75, 0.85, 0.9)) {
    const pos = target.clone().add(dir.clone().normalize().multiplyScalar(dist));
    this.tween = { t: 0, dur, p0: this.camera.position.clone(), p1: pos, q0: this.controls.target.clone(), q1: target.clone() };
  }
  overview(dur = 2) { const o = this.overviewPose(); this.tween = { t: 0, dur, p0: this.camera.position.clone(), p1: o.pos, q0: this.controls.target.clone(), q1: o.target }; }
  setPose(p) { this.camera.position.copy(p.pos); this.controls.target.copy(p.target); }
  opening() { this.layRing(0); this.setPose(this.introPose()); }
  enter(dur = 3.4) { this.ringAnim = { t: 0, dur }; this.overview(dur); }

  pick(x, y) {
    const v = new THREE.Vector2((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
    this.raycaster.setFromCamera(v, this.camera);
    const hit = this.raycaster.intersectObjects(this.pickables, false)[0];
    return hit ? hit.object.userData.meter : null;
  }

  // ---------------------------------------------------------------- one animation frame
  frame(dt, drift = false) {
    this.time += dt;
    if (this.want && (Math.abs(this.want[0] - this.shift[0]) > 0.3 || Math.abs(this.want[1] - this.shift[1]) > 0.3)) {
      const e = this.calm ? 1 : Math.min(1, dt * 5); this.shift = this.shift.map((v, i) => v + (this.want[i] - v) * e); this.offset();
    }
    if (this.tween) {
      const tw = this.tween; tw.t = Math.min(1, tw.t + dt / tw.dur);
      const e = ease(tw.t);
      this.camera.position.lerpVectors(tw.p0, tw.p1, e); this.controls.target.lerpVectors(tw.q0, tw.q1, e);
      if (tw.t >= 1) this.tween = null;
    }
    if (this.ringAnim) { const a = this.ringAnim; a.t = Math.min(1, a.t + dt / a.dur); this.layRing(a.t); if (a.t >= 1) this.ringAnim = null; }
    this.controls.autoRotate = drift && !this.tween && !this.calm;
    this.controls.update();
    if (this.houses) {
      const L = this.layers, pulse = 0.85 + 0.15 * Math.sin(this.time * 3), near = Math.min(1, dt * 4), beat = 1.8 + 0.3 * Math.sin(this.time * 5);
      this.houses.forEach((h, i) => {
        h.glow += (h.glowTarget * pulse - h.glow) * near;
        L.col.set(i, 1, h.glow); L.disc.set(i, 1, h.glow * 3.2);
        // k is clamped to [0, 1]: past the end, (1 - k) ** 1.5 is NaN, and one NaN pixel through the bloom blanks the
        // whole picture for a frame (the flash at the end of every shock wave); a negative opacity darkens instead
        if (h.pingT < 1.2) { h.pingT += dt; const k = Math.min(1, h.pingT / 1.2); L.ping.set(i, 1 + 2.2 * k, 0.65 * (1 - k)); }
        if (h.waveT < 1.6) { h.waveT += dt; const k = Math.min(1, h.waveT / 1.6); L.wave.set(i, 6 + 70 * ease(k), 0.9 * (1 - k) ** 1.5); }
        if (h.code) L.beacon.set(i, beat, 1);
      });
      for (const r of [this.ring, this.halo]) r.material.uniforms.uTime.value = this.time;
      this.beam.material.uniforms.uTime.value = this.time;
      this.halo.scale.setScalar(1 + 0.04 * Math.sin(this.time * 2.2));
      const a = this.flow.geometry.attributes.position, speed = 0.06 + 0.5 * this.flowRate;
      this.flowSeg.forEach((s, k) => {
        s[2] = (s[2] + dt * speed * 40 / Math.max(s[3], 20)) % 1;
        a.setXYZ(k, s[0].x + (s[1].x - s[0].x) * s[2], 3, s[0].z + (s[1].z - s[0].z) * s[2]);
      });
      a.needsUpdate = true;
      this.flow.material.opacity = 0.45 + 0.55 * Math.min(1, this.flowRate);
      if (this.dust.geometry.attributes.position.count) {
        const d = this.dust.geometry.attributes.position;
        for (let k = 0; k < d.count; k++) { let y = d.getY(k) + dt * (4 + (k % 7)); if (y > this.dustTop) y = 0; d.setY(k, y); }
        d.needsUpdate = true;
      }
    }
    this.composer.render(); this.labels.render(this.scene, this.camera);
    if (this.groupLabels) this.declutter(dt);
  }

  // labels whose pills would overlap on screen are stacked upwards, smoothly (screen space, every frame)
  declutter(dt) {
    // the glass panels and the caption sit over the picture: a label that would show under one fades out (it never
    // moves away from the group it names) and comes back once the camera brings it clear
    const pads = [];
    for (const sel of ["#top", "#rail", "#left", "#case", "#bottom", "#caption.show"]) {
      const e = document.querySelector(sel);
      if (!e || e.hidden) continue;
      const r = e.getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && getComputedStyle(e).display !== "none") pads.push(r);
    }
    const under = (x0, x1, y0, y1) => pads.some((r) => x0 < r.right + 6 && x1 > r.left - 6 && y0 < r.bottom + 6 && y1 > r.top - 6);
    if (this.txLabel && this.txLabel.visible) {
      const r = this.txLabel.element.getBoundingClientRect();
      this.txLabel.element.classList.toggle("occluded", r.width > 0 && under(r.left, r.right, r.top, r.bottom));
    }
    const items = [];
    for (const o of this.groupLabels.values()) {
      if (!o.visible || o.element.style.display === "none") continue;
      const p = o.element.firstChild, r = p.getBoundingClientRect();
      items.push({ p, el: o.element, x0: r.left, x1: r.right, h: r.height, base: r.top - o.element.dy });
    }
    items.sort((a, b) => b.base - a.base);
    const placed = [];
    for (const it of items) {
      let top = it.base;
      for (let moved = true; moved;) {
        moved = false;
        for (const q of placed) if (it.x0 < q.x1 + 4 && it.x1 > q.x0 - 4 && top < q.top + q.h + 3 && top + it.h > q.top - 3) { top = q.top - it.h - 4; moved = true; }
      }
      placed.push({ x0: it.x0, x1: it.x1, h: it.h, top });
      const want = top - it.base;
      it.el.dy += (want - it.el.dy) * Math.min(1, dt * 10);
      it.p.style.translate = `0 ${it.el.dy.toFixed(1)}px`;
      const y = it.base + it.el.dy;  // where it is drawn now, not where it is heading
      it.el.classList.toggle("occluded", under(it.x0, it.x1, y, y + it.h));
    }
  }
}
