// The 3D network: cables from the grid's coordinates, one house per smart meter, the transformer meter as the
// witness, energy flowing out of the transformer and a data ping for every reading that arrives. It only draws
// what the exported replay says (stage/export.py); it decides nothing.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { CSS2DRenderer, CSS2DObject } from "three/addons/renderers/CSS2DRenderer.js";

export const HUE = { REPORTING: 0xaab8d0, UNCERTAIN: 0xfbbf24, OUTAGE: 0xfb7185, COMMS_FAILURE: 0x22d3ee,
  UNSUPPORTED: 0xa8b3c7, UPSTREAM: 0xa8b3c7 };
const BG = 0x070d1a, FLOW = 0xfcd34d;

// small deterministic random numbers, so every house keeps its shape between visits
const rng = (s) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)) >>> 0) / 4294967296;

function glowSprite() {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d"), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.25, "rgba(255,255,255,0.75)"); r.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export class Stage {
  constructor(canvas, labelHost) {
    this.canvas = canvas;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
    r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.05;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.labels = new CSS2DRenderer({ element: labelHost });
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(BG);
    this.scene.fog = new THREE.FogExp2(BG, 0.00062);
    this.camera = new THREE.PerspectiveCamera(38, 1, 2, 9000);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.07, maxPolarAngle: 1.36, minDistance: 60, maxDistance: 3200 });
    this.composer = new EffectComposer(r);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.85, 0.55, 0.62);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.sprite = glowSprite();
    this.tween = null; this.time = 0; this.raycaster = new THREE.Raycaster();
    this.lights();
    addEventListener("resize", () => this.resize()); this.resize();
  }

  lights() {
    this.scene.add(new THREE.HemisphereLight(0xa9bdf0, 0x111a30, 1.35));
    const sun = this.sun = new THREE.DirectionalLight(0xdce6ff, 1.6);
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004;
    this.scene.add(sun, sun.target);
  }

  resize() {
    const w = innerWidth, h = innerHeight;
    this.renderer.setSize(w, h, false); this.composer.setSize(w, h); this.labels.setSize(w, h);
    this.bloom.setSize(w, h); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }

  // ---------------------------------------------------------------- the network, built once per grid
  build(topo) {
    if (this.world) { this.scene.remove(this.world); this.world.traverse(o => { if (o.isCSS2DObject) o.element.remove(); }); }
    const W = this.world = new THREE.Group(); this.scene.add(W);
    const P = ([e, n]) => new THREE.Vector3(e, 0, -n);   // metres east, metres north -> three.js (north = -z)
    const edges = topo.edges.map(([a, b, c, d]) => [P([a, b]), P([c, d])]);
    const box = new THREE.Box3(); edges.forEach(([a, b]) => box.expandByPoint(a).expandByPoint(b));
    this.center = box.getCenter(new THREE.Vector3()); this.size = box.getSize(new THREE.Vector3());

    // ground, with a faint survey grid
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000), new THREE.MeshStandardMaterial({ color: 0x0d182d, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; ground.position.copy(this.center).setY(-0.2); ground.receiveShadow = true; W.add(ground);
    const grid = new THREE.GridHelper(4000, 100, 0x22365c, 0x172744);
    grid.position.copy(this.center).setY(0); grid.material.transparent = true; grid.material.opacity = 0.55; W.add(grid);
    const s = this.sun; s.position.copy(this.center).add(new THREE.Vector3(-500, 900, -350)); s.target.position.copy(this.center);
    const half = Math.max(this.size.x, this.size.z) * 0.62;
    Object.assign(s.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 10, far: 3000 }); s.shadow.camera.updateProjectionMatrix();

    // streets under the cables, then the cables themselves (glowing a little)
    const road = new THREE.MeshStandardMaterial({ color: 0x15233d, roughness: 0.95 });
    const cable = new THREE.MeshStandardMaterial({ color: 0x4f7cc0, emissive: 0x3b82f6, emissiveIntensity: 1.1, roughness: 0.4 });
    for (const [a, b] of edges) {
      const len = a.distanceTo(b); if (len < 0.5) continue;
      const mid = a.clone().add(b).multiplyScalar(0.5), ang = Math.atan2(b.x - a.x, b.z - a.z);
      const st = new THREE.Mesh(new THREE.BoxGeometry(14, 0.3, len + 14), road);
      st.position.copy(mid).setY(0.05); st.rotation.y = ang; st.receiveShadow = true; W.add(st);
      const cb = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.6, len), cable);
      cb.position.copy(mid).setY(0.6); cb.rotation.y = ang; W.add(cb);
    }

    // transformer kiosk: the witness
    const kiosk = new THREE.Group(); W.add(kiosk);
    const body = new THREE.Mesh(new THREE.BoxGeometry(22, 15, 15), new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.5, metalness: 0.3 }));
    body.position.y = 7.5; body.castShadow = true; kiosk.add(body);
    const band = new THREE.Mesh(new THREE.BoxGeometry(22.6, 1.6, 15.6), new THREE.MeshBasicMaterial({ color: 0xe8edf7 }));
    band.position.y = 12; kiosk.add(band);
    this.halo = new THREE.Mesh(new THREE.TorusGeometry(26, 1, 12, 96), new THREE.MeshBasicMaterial({ color: 0xe8edf7, transparent: true, opacity: 0.9 }));
    this.halo.rotation.x = Math.PI / 2; this.halo.position.y = 30; kiosk.add(this.halo);
    const tl = document.createElement("div"); tl.className = "txlabel";
    tl.innerHTML = "Transformer meter<span>the witness: it still counts the energy behind it</span>";
    const tlo = new CSS2DObject(tl); tlo.position.set(0, 48, 0); kiosk.add(tlo);
    this.txPos = new THREE.Vector3(0, 0, 0);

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
    const wall = new THREE.MeshStandardMaterial({ color: 0x3a4f78, roughness: 0.8 });
    const edgeM = new THREE.LineBasicMaterial({ color: 0x7dd3fc, transparent: true, opacity: 0.55 });
    const roofM = new THREE.MeshStandardMaterial({ color: 0x51678f, roughness: 0.65 });
    const pvM = new THREE.MeshStandardMaterial({ color: 0x0f1d3a, emissive: 0xa3e635, emissiveIntensity: 0.22, roughness: 0.3, metalness: 0.6 });
    const winM = new THREE.MeshStandardMaterial({ color: 0x0b1220, emissive: 0x9db8ff, emissiveIntensity: 0.45 });
    this.houses = []; this.pickables = [];
    topo.meters.forEach((m, i) => {
      const R = rng(1000 + i), bus = P(m.xy), dir = nearestDir(bus), side = new THREE.Vector3(-dir.z, 0, dir.x).multiplyScalar(i % 2 ? 1 : -1);
      const w = 16 + 7 * R(), d = 13 + 6 * R(), h = 8 + 6 * R(), roofH = 4 + 3 * R();
      const g = new THREE.Group(); g.position.copy(bus).add(side.clone().multiplyScalar(16 + d / 2)); g.rotation.y = Math.atan2(dir.x, dir.z);
      const tint = wall.clone(); tint.emissive = new THREE.Color(0x000000);
      const bg = new THREE.BoxGeometry(w, h, d), b = new THREE.Mesh(bg, tint); b.position.y = h / 2; b.castShadow = b.receiveShadow = true; g.add(b);
      const ed = new THREE.LineSegments(new THREE.EdgesGeometry(bg), edgeM); ed.position.y = h / 2; g.add(ed);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(Math.hypot(w, d) / 2 * 1.02, roofH, 4, 1), roofM);
      roof.rotation.y = Math.PI / 4; roof.scale.set(w / Math.hypot(w, d) * Math.SQRT2, 1, d / Math.hypot(w, d) * Math.SQRT2);
      roof.position.y = h + roofH / 2; roof.castShadow = true; g.add(roof);
      const win = new THREE.Mesh(new THREE.BoxGeometry(w * 0.7, h * 0.22, 0.3), winM); win.position.set(0, h * 0.55, d / 2 + 0.1); g.add(win);
      if (m.pv > 0) { const pv = new THREE.Mesh(new THREE.BoxGeometry(w * 0.55, 0.3, d * 0.4), pvM); pv.position.set(0, h + roofH * 0.42, d * 0.16); pv.rotation.x = -0.45; g.add(pv); }
      // the data beacon on its mast, and the column that rises when the meter goes silent
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 12, 6), new THREE.MeshStandardMaterial({ color: 0x334155 }));
      mast.position.y = h + roofH + 6; g.add(mast);
      const beacon = new THREE.Mesh(new THREE.SphereGeometry(1.9, 16, 12), new THREE.MeshBasicMaterial({ color: HUE.REPORTING }));
      beacon.position.y = h + roofH + 12.5; g.add(beacon);
      const col = new THREE.Mesh(new THREE.CylinderGeometry(3, 9, 55, 24, 1, true),
        new THREE.MeshBasicMaterial({ color: HUE.UNCERTAIN, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      col.position.y = h + roofH + 27; g.add(col);
      const disc = new THREE.Mesh(new THREE.CircleGeometry(22, 40), new THREE.MeshBasicMaterial({ color: HUE.UNCERTAIN, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      disc.rotation.x = -Math.PI / 2; disc.position.y = 0.4; g.add(disc);
      const ping = new THREE.Mesh(new THREE.RingGeometry(2.4, 3.0, 32), new THREE.MeshBasicMaterial({ color: 0x9fdcf0, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
      ping.position.y = h + roofH + 12.5; ping.rotation.x = -Math.PI / 2; g.add(ping);
      W.add(g);
      b.userData.meter = i; roof.userData.meter = i; this.pickables.push(b, roof);
      this.houses.push({ g, body: b, tint, beacon, col, disc, ping, pingT: 9, code: 0, top: h + roofH + 12.5, meta: m });
    });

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
    this.flow = new THREE.Points(geo, new THREE.PointsMaterial({ color: FLOW, size: 16, map: this.sprite, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true, opacity: 0.95 }));
    this.flowSeg = seg; W.add(this.flow);
    this.flowRate = 0.5; this.groupLabels = new Map();
  }

  // ---------------------------------------------------------------- state at one replay time
  setMeters(codes, codeNames, arrivedNow) {
    this.houses.forEach((h, i) => {
      const name = codeNames[codes[i]], c = new THREE.Color(HUE[name]);
      h.code = codes[i]; h.beacon.material.color.copy(c);
      h.beacon.scale.setScalar(codes[i] ? 1.8 : 1);
      h.col.material.color.copy(c); h.disc.material.color.copy(c); h.colTarget = codes[i] ? 0.16 : 0;
      h.tint.emissive.copy(codes[i] ? c : new THREE.Color(0)); h.tint.emissiveIntensity = codes[i] ? 0.55 : 0;
      if (!codes[i] && arrivedNow && arrivedNow[i]) h.pingT = 0;
    });
  }

  setFlow(rate) { this.flowRate = rate; }

  groupLabel(id, meters, text, color, onClick) {
    let o = this.groupLabels.get(id);
    if (!o) {
      const el = document.createElement("div"); el.className = "glabel"; el.onclick = onClick;
      o = new CSS2DObject(el); this.world.add(o); this.groupLabels.set(id, o);
    }
    const c = new THREE.Vector3(); let top = 0;
    meters.forEach(i => { c.add(this.houses[i].g.position); top = Math.max(top, this.houses[i].top); });
    c.multiplyScalar(1 / meters.length); o.position.copy(c).setY(top + 26);
    o.element.textContent = text; o.element.style.background = color; o.element.style.color = "#04121a";
    o.visible = true; o.userData.keep = true;
  }
  sweepLabels() { for (const o of this.groupLabels.values()) { if (!o.userData.keep) o.visible = false; o.userData.keep = false; } }

  centroid(meters) { const c = new THREE.Vector3(); meters.forEach(i => c.add(this.houses[i].g.position)); return c.multiplyScalar(1 / meters.length); }

  // ---------------------------------------------------------------- camera
  overviewPose() {
    const c = this.center, span = Math.max(this.size.x, this.size.z);
    return { pos: c.clone().add(new THREE.Vector3(span * 0.55, span * 0.62, span * 0.5)), target: c.clone() };
  }
  flyTo(target, dist = 320, dur = 1.8, dir = new THREE.Vector3(0.75, 0.85, 0.9)) {
    const pos = target.clone().add(dir.clone().normalize().multiplyScalar(dist));
    this.tween = { t: 0, dur, p0: this.camera.position.clone(), p1: pos, q0: this.controls.target.clone(), q1: target.clone() };
  }
  overview(dur = 2) { const o = this.overviewPose(); this.tween = { t: 0, dur, p0: this.camera.position.clone(), p1: o.pos, q0: this.controls.target.clone(), q1: o.target }; }
  setPose(p) { this.camera.position.copy(p.pos); this.controls.target.copy(p.target); }

  pick(x, y) {
    const v = new THREE.Vector2((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
    this.raycaster.setFromCamera(v, this.camera);
    const hit = this.raycaster.intersectObjects(this.pickables, false)[0];
    return hit ? hit.object.userData.meter : null;
  }

  // ---------------------------------------------------------------- one animation frame
  frame(dt) {
    this.time += dt;
    if (this.tween) {
      const tw = this.tween; tw.t = Math.min(1, tw.t + dt / tw.dur);
      const e = tw.t < 0.5 ? 4 * tw.t ** 3 : 1 - (-2 * tw.t + 2) ** 3 / 2;
      this.camera.position.lerpVectors(tw.p0, tw.p1, e); this.controls.target.lerpVectors(tw.q0, tw.q1, e);
      if (tw.t >= 1) this.tween = null;
    }
    this.controls.update();
    if (this.houses) {
      for (const h of this.houses) {
        h.col.material.opacity += ((h.colTarget || 0) * (0.85 + 0.15 * Math.sin(this.time * 3)) - h.col.material.opacity) * Math.min(1, dt * 4);
        h.disc.material.opacity = h.col.material.opacity * 3.2;
        if (h.pingT < 1.2) { h.pingT += dt; const k = h.pingT / 1.2; h.ping.scale.setScalar(1 + 2.2 * k); h.ping.material.opacity = 0.6 * (1 - k); }
        else h.ping.material.opacity = 0;
        if (h.code) h.beacon.scale.setScalar(1.8 + 0.3 * Math.sin(this.time * 5));
      }
      this.halo.rotation.z += dt * 0.6; this.halo.scale.setScalar(1 + 0.04 * Math.sin(this.time * 2.2));
      const a = this.flow.geometry.attributes.position, speed = 0.06 + 0.5 * this.flowRate;
      this.flowSeg.forEach((s, k) => {
        s[2] = (s[2] + dt * speed * 40 / Math.max(s[3], 20)) % 1;
        a.setXYZ(k, s[0].x + (s[1].x - s[0].x) * s[2], 3, s[0].z + (s[1].z - s[0].z) * s[2]);
      });
      a.needsUpdate = true;
      this.flow.material.opacity = 0.45 + 0.55 * Math.min(1, this.flowRate);
    }
    this.composer.render(); this.labels.render(this.scene, this.camera);
  }
}
