// The opening film: a few seconds over an illustrated smart city, before the landing page. It shows no data: the
// city is procedural (seeded), labelled as an illustration, and it never answers its own question. A street's meters
// go quiet (their pings stop, the buildings stay as they are); the transformer meter lights up and measures; the
// title follows. Every frame is a function of film time only (wall clock since the start, or ?film=<seconds> frozen),
// so a slow machine drops frames but keeps the length and the caption timing.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { eclipseRing } from "./scene.js";

export const FILM_LENGTH = 9.4;  // seconds, then a 0.8 s dissolve into the landing page
export const CAPTIONS = [
  [0.35, 2.25, "A smart city listens to its meters."],
  [2.45, 4.35, "Every home reports every fifteen minutes."],
  [4.55, 6.45, "A street goes silent.<br>Power lost, or only data?"],
  [6.65, 8.25, "Its transformer meter still counts the energy."],
];
const TITLE_AT = 8.2;

const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)) >>> 0) / 4294967296;
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// city layout: N x N blocks on a regular grid, streets between them, the substation at the centre
const N = 16, STREET = 14, PITCH = 74, BLOCK = PITCH - STREET, HALF = (N * PITCH) / 2;
const blockX = (i) => (i - N / 2) * PITCH + PITCH / 2;
const DIST = { i0: 11, i1: 12, j0: 10, j1: 11 };                 // the district that goes silent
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
  constructor(renderer, freezeAt = null) {
    this.r = renderer; this.freeze = freezeAt; this.start = null; this.done = false;
    const s = this.scene = new THREE.Scene();
    s.background = new THREE.Color(0x040a18); s.fog = new THREE.FogExp2(0x081228, 0.00032);
    this.cam = new THREE.PerspectiveCamera(36, innerWidth / innerHeight, 5, 8000);
    s.add(new THREE.HemisphereLight(0x9fb3e0, 0x050a18, 1.25));
    const sun = new THREE.DirectionalLight(0xdfe6f5, 2.1);
    sun.position.set(-700, 1000, 500); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0006;
    Object.assign(sun.shadow.camera, { left: -HALF - 60, right: HALF + 60, top: HALF + 60, bottom: -HALF - 60, near: 100, far: 3000 });
    s.add(sun);
    this.city(); this.grid(); this.pings(); this.witness();
    this.ring = eclipseRing(430, 0.0045); this.ring.position.set(0, 470, -260);
    this.ring.material.uniforms.uComet.value = 1; s.add(this.ring);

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
      [8.2, [D.x - 60, 340, D.z + 560], [T.x, 70, T.z]],
      [9.4, [0, 330, 1450], [0, 430, -260]],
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
        void main() {
          float on = smoothstep(uReveal, uReveal - 90.0, vD);
          float front = exp(-pow((vD - uReveal) / 30.0, 2.0)) * step(vD, uReveal + 60.0);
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
      fragmentShader: `uniform float uA, uTime; varying vec2 vUv; void main() { float a = pow(1.0 - vUv.y, 2.0) * (0.45 + 0.1 * sin(uTime * 3.0 + vUv.y * 18.0)) * uA;
        gl_FragColor = vec4(vec3(0.6, 0.72, 1.0) * a, 1.0); }`,
    });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 6, 360, 32, 1, true), this.beamMat); beam.position.y = 185; k.add(beam);
    this.halo = eclipseRing(16, 0.03); this.halo.rotation.x = -Math.PI / 2; this.halo.position.y = 14; this.halo.material.uniforms.uSpin.value = 1.4;
    this.halo.material.uniforms.uAlpha.value = 0; k.add(this.halo);
    this.scans = [0, 1, 2].map(() => {
      const m = new THREE.Mesh(new THREE.RingGeometry(0.94, 1, 96), new THREE.MeshBasicMaterial({ color: 0xbcd0ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      m.rotation.x = -Math.PI / 2; m.position.y = 2.5; k.add(m); return m;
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
    this.pingMat.uniforms.uTime.value = t; this.pingMat.uniforms.uOn.value = smooth(1.6, 2.6, t) * (1 - 0.5 * smooth(8.4, 9.2, t));
    this.pingMat.uniforms.uSilent.value = smooth(4.5, 5.3, t);
    this.outlineMat.uniforms.uTime.value = t; this.outlineMat.uniforms.uA.value = smooth(5.0, 5.7, t) * (1 - smooth(8.3, 9.0, t));
    const w = smooth(6.5, 7.2, t);
    this.beamMat.uniforms.uTime.value = t; this.beamMat.uniforms.uA.value = w;
    this.halo.material.uniforms.uTime.value = t; this.halo.material.uniforms.uAlpha.value = w;
    this.scans.forEach((m, k) => {
      const c = ((t - 6.6) / 1.5 + k / 3) % 1;
      m.scale.setScalar(10 + 150 * c); m.material.opacity = t < 6.6 ? 0 : 0.55 * (1 - c) * w * (1 - smooth(8.4, 9.0, t));
    });
    const rr = smooth(8.0, 9.3, t);
    this.ring.material.uniforms.uTime.value = t; this.ring.material.uniforms.uAlpha.value = rr; this.ring.scale.setScalar(0.7 + 0.3 * rr);
    this.ring.visible = rr > 0.001;
    this.bloom.strength = 0.85 + 0.25 * rr;
    for (const p of [this.tiltH, this.tiltV]) p.uniforms.uAmount.value = 1 - 0.85 * smooth(8.0, 9.2, t);
    this.comp.render();
  }

  time(now) { if (this.freeze != null) return this.freeze; if (this.start == null) this.start = now; return (now - this.start) / 1000; }

  dispose() {
    removeEventListener("resize", this.resize);
    this.scene.traverse((o) => { o.geometry?.dispose(); if (o.material) o.material.dispose(); });
    this.comp.dispose?.();
  }
}

// caption and title opacity at film time t: fade in and out over 0.35 s, as a function of t only
export function captionState(t) {
  const cap = CAPTIONS.find(([a, b]) => t >= a && t <= b);
  const fade = (a, b) => Math.min(smooth(a, a + 0.35, t), 1 - smooth(b - 0.35, b, t));
  return { cap: cap ? cap[2] : null, capA: cap ? fade(cap[0], cap[1]) : 0, title: smooth(TITLE_AT, TITLE_AT + 0.6, t) };
}
