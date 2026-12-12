// The opening film: about fourteen seconds over an illustrated smart city, before the landing page. The city is
// procedural (seeded) and labelled as an illustration; it never answers its own question. A street's meters go quiet
// (their pings stop, the buildings stay as they are); the transformer meter lights up and measures; the title follows.
// Holographic panels: one plots real committed data (meters reporting on the showcase day, a SIMULATED replay, from
// stage/export.py: no cause named); the others are schematics of the method, with no numbers. Every frame is a function
// of film time only (wall clock since the start, paced by the voice-over, or ?film=<seconds> frozen), so a slow machine drops frames but keeps
// the length and the caption timing.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { eclipseRing } from "./scene.js";
import { SCENARIOS } from "../data/scenarios.js";

export const FILM_LENGTH = 13.6;  // seconds, then a dissolve into the landing page
export const TITLE_AT = 12.2;
// the script: act I the city, act II the silence and the two causes, act III the witness, act IV the title
export const CAPTIONS = [
  [0.35, 2.25, "A smart city listens to its meters."],
  [2.45, 4.35, "Every home reports every fifteen minutes."],
  [4.55, 6.45, "A street goes silent.<br>Power lost, or only data?"],
  [6.65, 8.55, "Each cause leaves its own trace<br>at the transformer."],
  [8.85, 10.55, "Its transformer meter still counts the energy."],
  [10.8, 12.05, "SHAHID weighs the evidence.<br>It never sends a crew."],
];

const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)) >>> 0) / 4294967296;
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const win = (t, a, b, f = 0.4) => Math.min(smooth(a, a + f, t), 1 - smooth(b - f, b, t));  // 0 -> 1 -> 0 over [a, b]

// city layout: N x N blocks on a regular grid, streets between them, the substation at the centre
const N = 16, STREET = 14, PITCH = 74, BLOCK = PITCH - STREET, HALF = (N * PITCH) / 2;
const blockX = (i) => (i - N / 2) * PITCH + PITCH / 2;
const DIST = { i0: 11, i1: 12, j0: 10, j1: 11 };                 // the street that goes silent
const D = new THREE.Vector3((blockX(DIST.i0) + blockX(DIST.i1)) / 2, 0, (blockX(DIST.j0) + blockX(DIST.j1)) / 2);
const T = new THREE.Vector3((DIST.i0 - N / 2) * PITCH, 0, (DIST.j0 - N / 2) * PITCH);  // its transformer, at the corner
const inDistrict = (i, j) => i >= DIST.i0 && i <= DIST.i1 && j >= DIST.j0 && j <= DIST.j1;

const TILT = {
  uniforms: { tDiffuse: { value: null }, uDir: { value: new THREE.Vector2(1, 0) }, uRes: { value: new THREE.Vector2(1, 1) }, uAmount: { value: 1 }, uFocus: { value: 0.52 } },
  vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 uDir, uRes; uniform float uAmount, uFocus; varying vec2 vUv;
    void main() {
      float r = smoothstep(0.1, 0.48, abs(vUv.y - uFocus)) * uAmount * 1.6;
      vec4 c = vec4(0.0); float tot = 0.0;
      for (int k = -7; k <= 7; k++) { float w = exp(-float(k * k) / 24.0); c += texture2D(tDiffuse, vUv + uDir * float(k) * r / uRes) * w; tot += w; }
      gl_FragColor = c / tot;
    }`,
};

export class Film {
  constructor(renderer, freezeAt = null, hudRoot = null, pace = null) {  // pace: seconds -> film time (src/voice.js)
    renderer.shadowMap.autoUpdate = true;  // the film's camera and sun need it; endFilm turns it off again
    this.r = renderer; this.freeze = freezeAt; this.pace = pace || ((s) => s); this.start = null; this.done = false;
    const s = this.scene = new THREE.Scene();
    s.background = new THREE.Color(0x040a18); s.fog = new THREE.FogExp2(0x081228, 0.00032);
    this.cam = new THREE.PerspectiveCamera(36, innerWidth / innerHeight, 5, 8000);
    s.add(new THREE.HemisphereLight(0x9fb3e0, 0x050a18, 1.25));
    const sun = new THREE.DirectionalLight(0xdfe6f5, 2.1);
    sun.position.set(-700, 1000, 500); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0006;
    Object.assign(sun.shadow.camera, { left: -HALF - 60, right: HALF + 60, top: HALF + 60, bottom: -HALF - 60, near: 100, far: 3000 });
    s.add(sun);
    this.city(); this.grid(); this.pings(); this.witness(); this.arcs();
    this.ring = eclipseRing(430, 0.0045); this.ring.position.set(0, 470, -260);
    this.ring.material.uniforms.uComet.value = 1; s.add(this.ring);
    this.hud = hudRoot ? new Hud(hudRoot) : null;

    this.r.setPixelRatio(1);
    const c = this.comp = new EffectComposer(this.r);
    c.addPass(new RenderPass(s, this.cam));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.85, 0.6, 0.5); c.addPass(this.bloom);
    this.tiltH = new ShaderPass(TILT); this.tiltV = new ShaderPass(TILT); this.tiltV.uniforms.uDir.value.set(0, 1);
    c.addPass(this.tiltH); c.addPass(this.tiltV); c.addPass(new OutputPass());
    this.resize = () => {
      this.cam.aspect = innerWidth / innerHeight; this.cam.updateProjectionMatrix();
      this.r.setSize(innerWidth, innerHeight, false); c.setSize(innerWidth, innerHeight);
      for (const p of [this.tiltH, this.tiltV]) p.uniforms.uRes.value.set(innerWidth, innerHeight);
    };
    addEventListener("resize", this.resize); this.resize();
    this.keys = [  // camera: [time, position, target]; a Catmull-Rom path through them
      [0.0, [-260, 1250, 1300], [0, 0, 0]],
      [2.3, [260, 820, 1020], [60, 0, 60]],
      [4.4, [D.x + 250, 330, D.z + 420], [D.x, 0, D.z]],
      [6.5, [D.x + 170, 215, D.z + 300], [D.x - 25, 0, D.z - 15]],
      [8.7, [D.x + 430, 470, D.z + 470], [D.x - 40, 0, D.z - 40]],
      [10.7, [T.x + 4, 58, T.z + 235], [T.x, 30, T.z]],  // down the transformer's own street
      [12.2, [D.x - 60, 340, D.z + 560], [T.x, 70, T.z]],
      [13.6, [0, 330, 1450], [0, 430, -260]],
    ];
    const v = (a) => new THREE.Vector3(...a);
    this.posPath = new THREE.CatmullRomCurve3(this.keys.map((k) => v(k[1])), false, "centripetal");
    this.tgtPath = new THREE.CatmullRomCurve3(this.keys.map((k) => v(k[2])), false, "centripetal");
  }

  city() {
    const R = rng(42), lots = [], plinths = [];
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
      const cx = blockX(i), cz = blockX(j), r = Math.hypot(cx, cz) / HALF;
      if (i === N / 2 - 1 && j === N / 2 - 1) continue;  // the substation's square
      plinths.push([cx, cz]);
      const k = R() < 0.5 ? 2 : 3, lot = BLOCK / k;
      for (let a = 0; a < k; a++) for (let b = 0; b < 2; b++) {
        if (R() < 0.12) continue;
        const w = lot * (0.62 + 0.25 * R()), d = (BLOCK / 2) * (0.6 + 0.3 * R());
        const tall = Math.max(0, 1 - r) ** 2;
        const h = 8 + 14 * R() + tall * (40 + 120 * R() * R());
        lots.push([cx - BLOCK / 2 + lot * (a + 0.5), cz - BLOCK / 4 + (BLOCK / 2) * b, w, h, d, i, j]);
      }
    }
    const geo = new THREE.BoxGeometry(1, 1, 1); geo.translate(0, 0.5, 0);
    const bm = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: 0x2d4475, roughness: 0.82 }), lots.length);
    const pm = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({ color: 0x142242, roughness: 0.95 }), plinths.length);
    const m = new THREE.Matrix4();
    lots.forEach(([x, z, w, h, d], k) => bm.setMatrixAt(k, m.compose(new THREE.Vector3(x, 1.6, z), new THREE.Quaternion(), new THREE.Vector3(w, h, d))));
    plinths.forEach(([x, z], k) => pm.setMatrixAt(k, m.compose(new THREE.Vector3(x, 0, z), new THREE.Quaternion(), new THREE.Vector3(BLOCK, 1.6, BLOCK))));
    bm.castShadow = bm.receiveShadow = true; pm.receiveShadow = true;
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), new THREE.MeshStandardMaterial({ color: 0x0a1328, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
    this.scene.add(ground, pm, bm); this.lots = lots;
  }

  grid() {  // a glowing ribbon down every street; it lights from the substation outwards, then settles to a steady glow
    const pos = [], dist = [], seg = 37;
    const quad = (x0, z0, x1, z1, wdt) => {
      const dx = x1 - x0, dz = z1 - z0, L = Math.hypot(dx, dz), nx = (-dz / L) * wdt / 2, nz = (dx / L) * wdt / 2;
      const p = [[x0 - nx, z0 - nz], [x1 - nx, z1 - nz], [x1 + nx, z1 + nz], [x0 - nx, z0 - nz], [x1 + nx, z1 + nz], [x0 + nx, z0 + nz]];
      for (const [x, z] of p) { pos.push(x, 0.9, z); dist.push(Math.abs(x) + Math.abs(z)); }
    };
    for (let k = 0; k <= N; k++) {
      const c = (k - N / 2) * PITCH;
      for (let s = -HALF; s < HALF; s += seg) { quad(c, s, c, s + seg, 2.6); quad(s, c, s + seg, c, 2.6); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("aDist", new THREE.Float32BufferAttribute(dist, 1));
    this.gridMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      uniforms: { uReveal: { value: 0 }, uFlow: { value: 1 }, uTime: { value: 0 } },
      vertexShader: `attribute float aDist; varying float vD; void main() { vD = aDist; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uReveal, uFlow, uTime; varying float vD;
        float sq(float x) { return x * x; }  // not pow(x, 2.0): undefined for x < 0
        void main() {
          float on = smoothstep(uReveal, uReveal - 90.0, vD);
          float front = exp(-sq((vD - uReveal) / 30.0)) * step(vD, uReveal + 60.0);
          float pulse = 0.5 + 0.5 * sin(vD * 0.07 - uTime * 7.0);
          vec3 c = vec3(0.26, 0.45, 0.85) * on * (0.48 + 0.4 * mix(1.0, pulse, uFlow)) + vec3(0.85, 0.92, 1.0) * front * 1.6;
          gl_FragColor = vec4(c, 1.0);
        }`,
    });
    this.scene.add(new THREE.Mesh(g, this.gridMat));
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(9, 12, 10, 32), new THREE.MeshStandardMaterial({ color: 0x1a2a4c, emissive: 0x3a64c8, emissiveIntensity: 0.6 }));
    hub.position.set(-PITCH / 2, 5, -PITCH / 2); this.scene.add(hub);
  }

  pings() {  // each meter reports: a small light rises from its roof, on a slow common rhythm with its own phase
    const R = rng(7), p = [], ph = [], zone = [];
    for (const [x, z, , h, , i, j] of this.lots) { p.push(x, h + 3, z); ph.push(R()); zone.push(inDistrict(i, j) ? 1 : 0); }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute("aPhase", new THREE.Float32BufferAttribute(ph, 1)); g.setAttribute("aZone", new THREE.Float32BufferAttribute(zone, 1));
    this.pingMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uTime: { value: 0 }, uOn: { value: 0 }, uSilent: { value: 0 } },
      vertexShader: `uniform float uTime, uOn, uSilent; attribute float aPhase, aZone; varying float vA;
        void main() {
          float cyc = fract(uTime * 0.6 + aPhase); vec3 p = position; p.y += cyc * 30.0;
          vA = pow(1.0 - cyc, 2.0) * uOn * (1.0 - aZone * uSilent);
          vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_PointSize = clamp(5200.0 / -mv.z, 2.0, 16.0); gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `varying float vA; void main() { float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d) * vA;
        gl_FragColor = vec4(vec3(0.8, 0.9, 1.0) * a * 1.6, 1.0); }`,
    });
    this.scene.add(new THREE.Points(g, this.pingMat));
    // the quiet street: a dashed amber outline (silent, evidence forming), the buildings themselves unchanged
    const x0 = blockX(DIST.i0) - BLOCK / 2 - 4, x1 = blockX(DIST.i1) + BLOCK / 2 + 4, z0 = blockX(DIST.j0) - BLOCK / 2 - 4, z1 = blockX(DIST.j1) + BLOCK / 2 + 4;
    const pts = [[x0, z0], [x1, z0], [x1, z1], [x0, z1], [x0, z0]], pos = [], al = [];
    let acc = 0;
    for (let k = 0; k < 4; k++) {
      const [ax, az] = pts[k], [bx, bz] = pts[k + 1], L = Math.hypot(bx - ax, bz - az), nx = -(bz - az) / L * 1.6, nz = (bx - ax) / L * 1.6;
      const q = [[ax - nx, az - nz, 0], [bx - nx, bz - nz, L], [bx + nx, bz + nz, L], [ax - nx, az - nz, 0], [bx + nx, bz + nz, L], [ax + nx, az + nz, 0]];
      for (const [x, z, l] of q) { pos.push(x, 2.2, z); al.push(acc + l); }
      acc += L;
    }
    const og = new THREE.BufferGeometry();
    og.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); og.setAttribute("aAlong", new THREE.Float32BufferAttribute(al, 1));
    this.outlineMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uA: { value: 0 }, uTime: { value: 0 } },
      vertexShader: `attribute float aAlong; varying float vL; void main() { vL = aAlong; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uA, uTime; varying float vL; void main() { float dash = step(0.45, fract(vL / 16.0 - uTime * 0.6));
        gl_FragColor = vec4(vec3(0.98, 0.75, 0.14) * dash * uA * (0.75 + 0.25 * sin(uTime * 4.0)), 1.0); }`,
    });
    this.scene.add(new THREE.Mesh(og, this.outlineMat));
  }

  witness() {  // the transformer at the street's corner: a kiosk, a beam, and rings of measurement sweeping its street
    const k = new THREE.Group(); k.position.copy(T); this.scene.add(k);
    const body = new THREE.Mesh(new THREE.BoxGeometry(11, 8, 8), new THREE.MeshStandardMaterial({ color: 0x1a2a4c, roughness: 0.5, metalness: 0.3 }));
    body.position.y = 4; body.castShadow = true; k.add(body);
    const band = new THREE.Mesh(new THREE.BoxGeometry(11.4, 1, 8.4), new THREE.MeshBasicMaterial({ color: 0xf2f4ff })); band.position.y = 6.4; k.add(band);
    this.beamMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { uA: { value: 0 }, uTime: { value: 0 } },
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uA, uTime; varying vec2 vUv; void main() { float a = pow(max(0.0, 1.0 - vUv.y), 2.0) * (0.36 + 0.08 * sin(uTime * 3.0 + vUv.y * 18.0)) * uA;
        gl_FragColor = vec4(vec3(0.6, 0.72, 1.0) * a, 1.0); }`,
    });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 6, 360, 32, 1, true), this.beamMat); beam.position.y = 185; k.add(beam);
    this.halo = eclipseRing(16, 0.03); this.halo.rotation.x = -Math.PI / 2; this.halo.position.y = 14; this.halo.material.uniforms.uSpin.value = 1.4;
    this.halo.material.uniforms.uAlpha.value = 0; k.add(this.halo);
    this.scans = [0, 1, 2].map(() => {
      const m = new THREE.Mesh(new THREE.RingGeometry(0.94, 1, 96), new THREE.MeshBasicMaterial({ color: 0xbcd0ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      m.rotation.x = -Math.PI / 2; m.position.y = 2.5; k.add(m); return m;
    });
    this.flash = new THREE.PointLight(0xa9c4ff, 0, 240, 1.4); this.flash.position.set(0, 22, 0); k.add(this.flash);
    // a glowing frame on the ground round the kiosk, drawn in when the witness wakes
    const fr = [[-16, -14], [16, -14], [16, 14], [-16, 14], [-16, -14]], fp = [];
    for (const [x, z] of fr) fp.push(x, 0.8, z);
    const fg = new THREE.BufferGeometry(); fg.setAttribute("position", new THREE.Float32BufferAttribute(fp, 3));
    this.frame = new THREE.Line(fg, new THREE.LineBasicMaterial({ color: 0xdfe8ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    k.add(this.frame);
  }

  arcs() {  // energy reaching the transformer: a crackling arch over the roofs, from the substation to the kiosk
    const A = new THREE.Vector3(-PITCH / 2, 12, -PITCH / 2), B = new THREE.Vector3(T.x, 12, T.z);
    const C = A.clone().add(B).multiplyScalar(0.5).setY(280), bez = new THREE.QuadraticBezierCurve3(A, C, B);
    this.arcPts = bez.getSpacedPoints(90).map((p) => [p.x, p.y, p.z]);
    const pts = this.arcPts;
    this.arcLines = [0, 1, 2].map((k) => {
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(pts.length * 3), 3));
      const l = new THREE.Line(g, new THREE.LineBasicMaterial({ color: k ? 0x8fb4ff : 0xffffff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
      this.scene.add(l); return l;
    });
  }

  // ---------------------------------------------------------------- one frame at film time t
  at(t) {
    const n = this.keys.length - 1;
    let s = 0; while (s < n - 1 && t > this.keys[s + 1][0]) s++;
    const [ta] = this.keys[s], [tb] = this.keys[s + 1], f = clamp01((t - ta) / (tb - ta));
    const u = clamp01((s + f) / n);
    this.cam.position.copy(this.posPath.getPoint(u)); this.cam.lookAt(this.tgtPath.getPoint(u));
    this.gridMat.uniforms.uReveal.value = 30 + smooth(0.2, 2.3, t) * 2 * HALF; this.gridMat.uniforms.uFlow.value = 1 - smooth(2.4, 3.8, t);
    this.gridMat.uniforms.uTime.value = t;
    this.pingMat.uniforms.uTime.value = t; this.pingMat.uniforms.uOn.value = smooth(1.6, 2.6, t) * (1 - 0.5 * smooth(12.4, 13.2, t));
    this.pingMat.uniforms.uSilent.value = smooth(4.5, 5.3, t);
    this.outlineMat.uniforms.uTime.value = t; this.outlineMat.uniforms.uA.value = smooth(5.0, 5.7, t) * (1 - 0.45 * smooth(8.6, 9.4, t)) * (1 - smooth(12.3, 13.0, t));
    // act III: the witness wakes (beam, ring, frame, measuring sweeps), and the energy reaching it crackles in
    const w = smooth(8.7, 9.3, t), wOff = 1 - smooth(12.4, 13.0, t);
    this.beamMat.uniforms.uTime.value = t; const near = 1 - 0.55 * win(t, 9.8, 11.9, 0.7);  // the camera comes close: the beam and flash soften
    this.beamMat.uniforms.uA.value = w * wOff * near;
    this.halo.material.uniforms.uTime.value = t; this.halo.material.uniforms.uAlpha.value = w * wOff;
    this.frame.material.opacity = 0.9 * w * wOff;
    this.scans.forEach((m, k) => {
      const c = ((t - 8.8) / 1.5 + k / 3) % 1;
      m.scale.setScalar(10 + 150 * c); m.material.opacity = t < 8.8 ? 0 : 0.55 * (1 - c) * w * wOff;
    });
    const A = smooth(8.7, 9.0, t) * (1 - smooth(10.9, 11.5, t)), reveal = smooth(8.7, 9.6, t), R = rng(1 + Math.floor(t * 24));
    this.arcLines.forEach((l, k) => {
      const a = l.geometry.attributes.position, cnt = Math.max(2, Math.floor(reveal * this.arcPts.length)), len = this.arcPts.length;
      this.arcPts.forEach(([x, y, z], i) => {  // jitter across the arch, pinned at both ends
        const env = Math.sin(Math.PI * i / (len - 1)), j = (k ? 16 : 7) * env;
        a.setXYZ(i, x + (R() - 0.5) * j, y + (R() - 0.5) * j, z + (R() - 0.5) * j);
      });
      a.needsUpdate = true; l.geometry.setDrawRange(0, Math.min(cnt, len));
      l.material.opacity = A * (k ? 0.45 : 0.95);  // the crackle is in the thin lines' shape only, never in brightness
    });
    // the light at the kiosk swells in and breathes slowly (under one cycle a second): no flashing (WCAG 2.3.1)
    this.flash.intensity = smooth(9.4, 10.0, t) * A * near * (2.6 + 0.5 * Math.sin((t - 9.4) * 2 * Math.PI * 0.7));
    const rr = smooth(12.0, 13.5, t);
    this.ring.material.uniforms.uTime.value = t; this.ring.material.uniforms.uAlpha.value = rr; this.ring.scale.setScalar(0.7 + 0.3 * rr);
    this.ring.visible = rr > 0.001;
    this.bloom.strength = 0.85 + 0.25 * rr;
    for (const p of [this.tiltH, this.tiltV]) p.uniforms.uAmount.value = 1 - 0.85 * smooth(12.0, 13.2, t);
    if (this.hud) this.hud.at(t);
    this.comp.render();
  }

  // compile every shader program and draw one frame of the landing page and one of the film before the clock starts,
  // so the first second and the dissolve play at full rate (measured: about a second of start-up moves here)
  async warm(stage) {
    const par = this.r.extensions.has("KHR_parallel_shader_compile");  // without it, compile in place (no warning)
    const pre = (sc, cam) => (par ? this.r.compileAsync(sc, cam) : Promise.resolve(this.r.compile(sc, cam)));
    await Promise.all([pre(this.scene, this.cam), pre(stage.scene, stage.camera)])
      .catch((e) => console.warn("shader precompile failed; the film starts anyway", e));
    if (this.disposed) return;  // skipped during the warm-up
    stage.frame(0); this.at(0); this.ready = true;
  }

  // the clock starts now, not at the frame's timestamp: that can date from before a long task (the warm-up)
  time(now) { if (this.freeze != null) return this.freeze; if (this.start == null) this.start = performance.now(); return this.pace(Math.max(0, (now - this.start) / 1000)); }

  dispose() {
    this.disposed = true; removeEventListener("resize", this.resize);
    this.scene.traverse((o) => { o.geometry?.dispose(); if (o.material) o.material.dispose(); });
    this.comp.dispose?.();
  }
}

// ---------------------------------------------------------------- the holographic panels (DOM and SVG over the film)
const SVGNS = "http://www.w3.org/2000/svg";
const hhmm = (i) => `${String(Math.floor((i * 15) / 60)).padStart(2, "0")}:${String((i * 15) % 60).padStart(2, "0")}`;

class Hud {
  constructor(root) {
    this.root = root;
    // panel A: real committed data, the number of meters reporting through the showcase day (SIMULATED replay)
    const sc = SCENARIOS.showcase;
    this.series = sc ? sc.trace.map((x) => x.n) : null; this.times = sc ? sc.trace.map((x) => x.t) : null;
    this.a = root.querySelector("#hud-a"); this.b = root.querySelector("#hud-b"); this.c = root.querySelector("#hud-c");
    if (this.series) {
      const W = 330, H = 112, top = Math.max(...this.series) * 1.08, X = (i) => 8 + (W - 16) * i / 95, Y = (v) => H - 14 - (H - 26) * v / top;
      const d = this.series.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join("");
      const area = `${d}L${X(95)},${H - 14}L${X(0)},${H - 14}Z`;
      const ticks = [0, 24, 48, 72, 95].map((i) => `<text x="${X(i)}" y="${H - 2}" text-anchor="${i ? (i === 95 ? "end" : "middle") : "start"}">${hhmm(i)}</text>`).join("");
      this.a.querySelector("svg").innerHTML = `<defs><linearGradient id="ha-g" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#8fb4ff" stop-opacity=".45"/><stop offset="1" stop-color="#8fb4ff" stop-opacity="0"/></linearGradient>
        <clipPath id="ha-clip"><rect id="ha-rect" x="0" y="0" width="0" height="${H}"/></clipPath></defs>
        ${[0.25, 0.5, 0.75].map((f) => `<line x1="8" x2="${W - 8}" y1="${(H - 14) * f + 6}" y2="${(H - 14) * f + 6}" class="gl"/>`).join("")}
        <g clip-path="url(#ha-clip)"><path d="${area}" fill="url(#ha-g)"/><path d="${d}" class="ln"/></g>
        <circle id="ha-dot" r="4" class="dot"/>${ticks}`;
      this.X = X; this.Y = Y; this.W = W;
    } else this.a.remove();
    // panel B: a schematic of the two causes (no numbers): what the transformer and the reporting meters show
    const mini = (lost) => {
      const W = 190, H = 96, s = 70, rep = `M8,30 L${s},30 L${s},62 L${W - 8},62`;  // the transformer sits a little above: losses
      const tx = lost ? `M8,22 L${s},22 L${s},54 L${W - 8},54` : `M8,22 L${W - 8},22`;
      return `<svg viewBox="0 0 ${W} ${H}"><line x1="${s}" x2="${s}" y1="10" y2="${H - 18}" class="cut"/>
        <text x="${s + 4}" y="14" class="mk">meters go silent</text>
        ${lost ? "" : `<rect x="${s}" y="22" width="${W - 8 - s}" height="40" class="gap"/><text x="${(s + W) / 2}" y="48" text-anchor="middle" class="gt">the gap</text>`}
        <path d="${tx}" class="ln tx" pathLength="1"/><path d="${rep}" class="ln rp" pathLength="1"/>
        <text x="8" y="${H - 4}" class="lg"><tspan class="tx">transformer meter</tspan>  <tspan class="rp">reporting meters</tspan></text></svg>`;
    };
    this.b.querySelector(".pair").innerHTML = `<div><h4 class="rose">If power was lost</h4>${mini(true)}<p>the transformer sees less, too</p></div>
      <div><h4 class="cyan">If only data was lost</h4>${mini(false)}<p>the transformer still counts their energy</p></div>`;
    // panel C: the witness gauge, schematic: where the unexplained energy R falls between the two causes
    this.c.querySelector("svg").innerHTML = `<rect x="14" y="30" width="96" height="26" rx="6" class="zr"/><rect x="216" y="30" width="96" height="26" rx="6" class="zc"/>
      <line x1="14" x2="312" y1="43" y2="43" class="gl"/><text x="62" y="22" text-anchor="middle" class="rose">power lost: R near 0</text>
      <text x="264" y="22" text-anchor="middle" class="cyan">only data lost: R near M</text>
      <g id="hc-m"><line x1="0" x2="0" y1="24" y2="62" class="mkr"/><circle cx="0" cy="43" r="5" class="dot"/></g>
      <text x="163" y="82" text-anchor="middle" class="lg">unexplained energy R at the transformer</text>`;
    this.mk = this.c.querySelector("#hc-m");
  }

  show(el, t, a, b) {  // a scan-line wipe in with a single soft blink, then out
    const k = win(t, a, b, 0.45), flick = 1 - 0.4 * win(t, a + 0.16, a + 0.34, 0.08);
    el.style.opacity = (k * flick).toFixed(3);
    el.style.clipPath = `inset(0 0 ${((1 - smooth(a, a + 0.55, t)) * 100).toFixed(1)}% 0)`;
    el.style.visibility = k > 0.001 ? "visible" : "hidden";
    return k;
  }

  at(t) {
    if (this.series) {
      this.show(this.a, t, 2.6, 6.6);
      const c = 44 * smooth(2.7, 6.3, t), i = Math.min(95, Math.floor(c)), x = this.X(c);
      this.a.querySelector("#ha-rect").setAttribute("width", x.toFixed(1));
      const dot = this.a.querySelector("#ha-dot"); dot.setAttribute("cx", this.X(i).toFixed(1)); dot.setAttribute("cy", this.Y(this.series[i]).toFixed(1));
      this.a.querySelector(".v b").textContent = this.series[i]; this.a.querySelector(".v span").textContent = this.times[i];
    }
    this.show(this.b, t, 6.75, 10.9);
    const draw = smooth(6.95, 8.0, t);
    for (const p of this.b.querySelectorAll(".ln")) p.style.strokeDashoffset = (1 - draw).toFixed(3);
    for (const g of this.b.querySelectorAll(".gap, .gt")) g.style.opacity = smooth(7.7, 8.3, t).toFixed(3);
    this.show(this.c, t, 8.9, 12.1);
    const sweep = 163 + 118 * Math.sin((t - 8.9) * 2.1) * Math.exp(-0.05 * (t - 8.9));  // weighing: it moves between them, it settles on neither
    this.mk.setAttribute("transform", `translate(${sweep.toFixed(1)},0)`);
  }
}

// caption and title opacity at film time t: fade in and out over 0.35 s, as a function of t only
export function captionState(t, caps = CAPTIONS) {
  const cap = caps.find(([a, b]) => t >= a && t <= b);
  const fade = (a, b) => Math.min(smooth(a, a + 0.35, t), 1 - smooth(b - 0.35, b, t));
  return { cap: cap ? cap[2] : null, capA: cap ? fade(cap[0], cap[1]) : 0, title: smooth(TITLE_AT, TITLE_AT + 0.6, t),
    bars: smooth(0, 0.9, t) * (1 - smooth(TITLE_AT, TITLE_AT + 0.8, t)) };
}
