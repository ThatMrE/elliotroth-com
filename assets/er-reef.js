/* The reef that opens the homepage. Progressive enhancement: the block under
   this is a grid of corals with their things as links, and it is complete without it.

   What is drawn is the page's own data (#er-reef-data, printed by
   scripts/build_reef.py): one coral per subject, sized by how much is on it,
   and one fish per thing, its species set by the kind of thing it is. Nothing
   here invents a number. The ray, the jellyfish and the drifting snow are
   scenery and stand for nothing.

   three.js is vendored (assets/vendor/three-0.170.0.module.min.js) and only
   fetched when the water can actually be drawn. */

const root = document.getElementById('reef');
const blob = document.getElementById('er-reef-data');
if (root && blob) {
  start().catch(err => {
    console.warn('reef: staying as a list', err);
    root.classList.remove('is-live', 'is-hover', 'is-under');
  });
}

async function start() {
  const conn = navigator.connection;
  if (conn && conn.saveData) return; // asked for less data: the list is the page
  const probe = document.createElement('canvas');
  if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) return;

  const THREE = await import('./vendor/three-0.170.0.module.min.js');
  const data = JSON.parse(blob.textContent);
  const stage = root.querySelector('.er-reef-stage');
  const canvas = root.querySelector('.er-reef-canvas');
  const pauseBtn = root.querySelector('.er-reef-pause');
  const sections = [...root.querySelectorAll('.er-reef-topic')];
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');
  const V3 = THREE.Vector3;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'default' });
  // The water starts under the site header when that header stays on screen.
  const bar = [...document.querySelectorAll('header')].find(h => !root.contains(h));
  const clear = () => {
    const pinned = bar && /sticky|fixed/.test(getComputedStyle(bar).position);
    root.style.setProperty('--reef-top', (pinned ? Math.round(bar.getBoundingClientRect().height) : 0) + 'px');
  };
  clear();
  window.addEventListener('resize', clear);
  root.classList.add('is-live');

  /* ------------------------------------------------------------- palette */
  // The colours of a shallow tropical reef by day, not the flyer's acid and magenta.
  // Corals: ochre and olive staghorn and brain, violet and rust sea fans, lemon and
  // lavender tube sponges, rose soft coral; cream and sky for growing tips.
  // Fish add silver and an ink stripe.
  const C = { ochre: [0.78, 0.6, 0.33], olive: [0.56, 0.61, 0.31], violet: [0.54, 0.39, 0.7], rust: [0.83, 0.38, 0.25],
    rose: [0.88, 0.54, 0.6], lemon: [0.9, 0.78, 0.29], lavender: [0.66, 0.57, 0.81], cream: [0.95, 0.91, 0.79],
    sky: [0.53, 0.73, 0.86], silver: [0.79, 0.83, 0.85], ink: [0.1, 0.16, 0.2] };
  const WATER = [0.11, 0.5, 0.66]; // open water at a distance: clear blue-turquoise
  const vec = a => new V3(a[0], a[1], a[2]);
  renderer.setClearColor(new THREE.Color().setRGB(WATER[0], WATER[1], WATER[2], THREE.SRGBColorSpace), 1);

  /* ---------------------------------------------------------------- seed */
  function rng(seed) { // mulberry32: the same data always grows the same reef
    let h = 1779033703 ^ seed.length;
    for (let i = 0; i < seed.length; i++) { h = Math.imul(h ^ seed.charCodeAt(i), 3432918353); h = (h << 13) | (h >>> 19); }
    let a = h >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  /* --------------------------------------------------------------- water */
  const U = { uTime: { value: 0 }, uFog: { value: vec(WATER) }, uFogD: { value: 0.019 } };
  const GLSL = `
    uniform float uTime; uniform vec3 uFog; uniform float uFogD;
    float caustic(vec2 p, float t) {
      vec2 q = p; float c = 0.0;
      for (int i = 0; i < 3; i++) {
        float f = float(i);
        q += 0.5 * vec2(sin(q.y * 1.3 + t * 0.55 + f * 1.7), cos(q.x * 1.1 - t * 0.45 + f * 2.3));
        c += 1.0 - abs(sin(q.x * 0.9 + q.y * 0.7 + t * 0.25 + f * 1.1));
      }
      return pow(c / 3.0, 5.0);
    }
    vec3 fogged(vec3 c, vec3 world) {
      float d = length(world - cameraPosition);
      return mix(c, uFog, 1.0 - exp(-uFogD * uFogD * d * d));
    }`;
  const shared = extra => Object.assign({ uTime: U.uTime, uFog: U.uFog, uFogD: U.uFogD }, extra || {});

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(48, 1, 0.1, 160);

  /* The water column: turquoise and sunlit toward the surface, a deeper blue looking down. */
  {
    const dome = new THREE.Mesh(new THREE.SphereGeometry(140, 24, 16), new THREE.ShaderMaterial({
      uniforms: shared(), side: THREE.BackSide, depthWrite: false,
      vertexShader: `varying vec3 vD; void main() { vD = normalize(position);
        gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); }`,
      fragmentShader: `uniform vec3 uFog; varying vec3 vD; void main() {
        float y = normalize(vD).y, up = smoothstep(-0.05, 0.8, y), down = smoothstep(0.0, -0.7, y);
        vec3 col = mix(uFog, vec3(0.5, 0.86, 0.9), up);
        gl_FragColor = vec4(mix(col, vec3(0.05, 0.33, 0.5), down), 1.0); }`,
    }));
    dome.renderOrder = -10; dome.frustumCulled = false;
    scene.add(dome);
  }

  /* The seabed: low dunes, a slight rise where the reef stands. */
  const ground = (x, z) => 0.9 * Math.exp(-(x * x + z * z) / 520) + 0.3 * Math.sin(x * 0.21 + 1.3) * Math.cos(z * 0.17)
    + 0.14 * Math.sin(x * 0.53 + z * 0.41);
  {
    const g = new THREE.PlaneGeometry(190, 190, 120, 120);
    g.rotateX(-Math.PI / 2);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, ground(p.getX(i), p.getZ(i)));
    scene.add(new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: shared(),
      vertexShader: `varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vW;
        float hash2(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        float grain(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x), mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x), f.y); }
        void main() {
          vec3 sand = vec3(0.8, 0.74, 0.59) * (0.8 + 0.2 * grain(vW.xz * 1.9) + 0.1 * grain(vW.xz * 7.3));
          float c = caustic(vW.xz * 0.55, uTime);
          gl_FragColor = vec4(fogged(sand * vec3(0.72, 0.9, 0.95) + c * vec3(0.5, 0.52, 0.42), vW), 1.0);
        }`,
    })));
  }

  /* The surface, seen from below, and the light that falls through it. */
  {
    const g = new THREE.PlaneGeometry(240, 240);
    g.rotateX(Math.PI / 2);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: shared(), side: THREE.DoubleSide,
      vertexShader: `varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vW; void main() {
        float c = caustic(vW.xz * 0.16, uTime * 0.8);
        vec3 col = vec3(0.45, 0.82, 0.88) + c * vec3(0.5, 0.3, 0.25);
        float d = length(vW - cameraPosition);
        gl_FragColor = vec4(mix(col, uFog, 1.0 - exp(-0.0003 * d * d)), 1.0); }`,
    }));
    m.position.y = 17;
    scene.add(m);

    const r = rng('light');
    for (let i = 0; i < 9; i++) {
      const mat = new THREE.ShaderMaterial({
        uniforms: shared({ uPhase: { value: r() * 6.28 } }),
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        vertexShader: `varying vec2 vUv; void main() { vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: `uniform float uTime; uniform float uPhase; varying vec2 vUv; void main() {
          float across = 1.0 - abs(vUv.x - 0.5) * 2.0;
          float a = across * across * smoothstep(0.0, 0.35, vUv.y) * (0.085 + 0.05 * sin(uTime * 0.45 + uPhase));
          gl_FragColor = vec4(vec3(0.85, 0.97, 1.0) * a * 1.5, 1.0); }`,
      });
      const a = r() * 6.28, d = 4 + r() * 20, w = 2.5 + r() * 4;
      for (let k = 0; k < 2; k++) {
        const shaft = new THREE.Mesh(new THREE.PlaneGeometry(w, 24), mat);
        shaft.position.set(Math.cos(a) * d, 9, Math.sin(a) * d);
        shaft.rotation.set(0, k * Math.PI / 2 + a, 0.16);
        scene.add(shaft);
      }
    }
  }

  /* Marine snow. */
  let snowSize = null;
  {
    const N = 520, r = rng('snow'), pos = new Float32Array(N * 3), sz = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (r() - 0.5) * 70; pos[i * 3 + 1] = r() * 15; pos[i * 3 + 2] = (r() - 0.5) * 70; sz[i] = 0.5 + r();
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aS', new THREE.BufferAttribute(sz, 1));
    snowSize = { value: 1 };
    const pts = new THREE.Points(g, new THREE.ShaderMaterial({
      uniforms: shared({ uPx: snowSize }), transparent: true, depthWrite: false,
      vertexShader: `uniform float uTime; uniform float uPx; attribute float aS; varying float vA; void main() {
        vec3 p = position; p.y = mod(p.y - uTime * 0.07 * aS, 15.0); p.x += sin(uTime * 0.2 + p.y * 0.7 + p.z) * 0.35;
        vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv;
        gl_PointSize = clamp(uPx * aS * 34.0 / -mv.z, 1.0, 7.0); vA = clamp(1.0 - (-mv.z) / 38.0, 0.0, 1.0); }`,
      fragmentShader: `varying float vA; void main() { vec2 q = gl_PointCoord - 0.5;
        float a = smoothstep(0.5, 0.1, length(q)) * 0.3 * vA; gl_FragColor = vec4(vec3(1.0), a); }`,
    }));
    pts.frustumCulled = false;
    scene.add(pts);
  }

  /* -------------------------------------------------------------- corals */
  // A small mesh builder: tubes, caps, discs and domes, each vertex carrying
  // `tip` (0 at the base of the colony, 1 at its growing edge, below 0 = a hole).
  class Build {
    constructor() { this.p = []; this.n = []; this.t = []; this.i = []; }
    get count() { return this.p.length / 3; }
    v(pos, nor, tip) { this.p.push(pos.x, pos.y, pos.z); this.n.push(nor.x, nor.y, nor.z); this.t.push(tip); return this.count - 1; }
    frame(a) {
      const u = new V3().crossVectors(a, Math.abs(a.y) < 0.95 ? new V3(0, 1, 0) : new V3(1, 0, 0)).normalize();
      return [u, new V3().crossVectors(a, u).normalize()];
    }
    ring(c, a, r, tip, seg) {
      const [u, w] = this.frame(a), first = this.count;
      for (let k = 0; k <= seg; k++) {
        const an = k / seg * Math.PI * 2, d = u.clone().multiplyScalar(Math.cos(an)).addScaledVector(w, Math.sin(an));
        this.v(c.clone().addScaledVector(d, r), d, tip);
      }
      return first;
    }
    tube(p0, p1, r0, r1, t0, t1, seg = 6) {
      const a = p1.clone().sub(p0).normalize(), A = this.ring(p0, a, r0, t0, seg), B = this.ring(p1, a, r1, t1, seg);
      for (let k = 0; k < seg; k++) this.i.push(A + k, B + k, A + k + 1, A + k + 1, B + k, B + k + 1);
      return a;
    }
    cap(p, a, r, tip, seg = 8) { // a rounded end: two shrinking rings and a point
      let prev = this.ring(p, a, r, tip, seg);
      for (const [out, rad] of [[0.45, 0.86], [0.8, 0.5]]) {
        const next = this.ring(p.clone().addScaledVector(a, r * out), a, r * rad, tip, seg);
        for (let k = 0; k < seg; k++) this.i.push(prev + k, next + k, prev + k + 1, prev + k + 1, next + k, next + k + 1);
        prev = next;
      }
      const top = this.v(p.clone().addScaledVector(a, r * 1.02), a, tip);
      for (let k = 0; k < seg; k++) this.i.push(prev + k, top, prev + k + 1);
    }
    disc(c, a, r, tipC, tipR, seg, lift, wob) { // a plate, rim lifted and ragged
      const [u, w] = this.frame(a), mid = this.v(c, a, tipC), first = this.count;
      for (let k = 0; k <= seg; k++) {
        const an = k / seg * Math.PI * 2, rr = r * (wob ? wob(an) : 1);
        const d = u.clone().multiplyScalar(Math.cos(an)).addScaledVector(w, Math.sin(an));
        this.v(c.clone().addScaledVector(d, rr).addScaledVector(a, lift * rr), a, tipR);
      }
      for (let k = 0; k < seg; k++) this.i.push(mid, first + k, first + k + 1);
    }
    dome(c, r, squash, tip0, tip1, bump) {
      const LA = 9, LO = 18, first = this.count;
      for (let a = 0; a <= LA; a++) {
        const la = a / LA * Math.PI / 2;
        for (let o = 0; o <= LO; o++) {
          const lo = o / LO * Math.PI * 2;
          const d = new V3(Math.cos(la) * Math.cos(lo), Math.sin(la), Math.cos(la) * Math.sin(lo));
          const rr = r * (1 + (bump ? bump(lo, la) : 0));
          this.v(new V3(c.x + d.x * rr, c.y + d.y * rr * squash, c.z + d.z * rr), d, tip0 + (tip1 - tip0) * Math.sin(la));
        }
      }
      for (let a = 0; a < LA; a++) for (let o = 0; o < LO; o++) {
        const A = first + a * (LO + 1) + o, B = A + LO + 1;
        this.i.push(A, B, A + 1, A + 1, B, B + 1);
      }
    }
    geometry() {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
      g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
      g.setAttribute('aTip', new THREE.Float32BufferAttribute(this.t, 1));
      g.setIndex(this.i);
      return g;
    }
  }

  // Staghorn (and, kept to one plane, a sea fan): every branch splits until
  // there are about as many tips as there are things on this coral.
  function branching(b, n, R, r, fan) {
    const tips = clamp(Math.round(n * 1.7), 14, 96), trunks = fan ? (n > 22 ? 2 : 1) : 3 + (n > 16 ? 1 : 0) + (n > 34 ? 1 : 0);
    const depth = clamp(Math.round(Math.log(tips / trunks) / Math.log(2.2)), 2, 5);
    let span = 0; for (let k = 0; k <= depth; k++) span += Math.pow(0.8, k);
    const len0 = R * (fan ? 2.0 : 1.6) / span, face = r() * 6.28, flat = new V3(Math.sin(face), 0, Math.cos(face));
    const seg = fan ? 6 : 8, taper = 0.76;
    const bend = (d, amount) => { // a new heading near the old one
      const rnd = new V3(r() - 0.5, r() - 0.5, r() - 0.5);
      rnd.addScaledVector(d, -rnd.dot(d)).normalize();
      const nd = d.clone().addScaledVector(rnd, amount);
      if (fan) nd.addScaledVector(flat, -nd.dot(flat) * 0.93);
      return nd;
    };
    const grow = (p, d, len, rad, left) => {
      const t0 = (depth - left) / (depth + 1), t1 = (depth - left + 1) / (depth + 1);
      let at = p, dir = d, rr = rad;
      for (let k = 0; k < 3; k++) { // three short pieces, so a limb curves
        const next = at.clone().addScaledVector(dir, len / 3), r1 = rad * (1 - (1 - taper) * (k + 1) / 3);
        b.tube(at, next, rr, r1, t0 + (t1 - t0) * k / 3, t0 + (t1 - t0) * (k + 1) / 3, seg);
        at = next; rr = r1; dir = bend(dir, 0.2); dir.y += 0.07; dir.normalize();
      }
      if (!left) { b.cap(at, dir, rr, 1, seg); return; }
      const kids = r() < (fan ? 0.55 : 0.32) ? 3 : 2;
      for (let k = 0; k < kids; k++) {
        const nd = bend(dir, fan ? 0.95 : 0.8); nd.y += 0.36; nd.normalize();
        grow(at, nd, len * (0.72 + r() * 0.16), rr, left - 1);
      }
    };
    for (let k = 0; k < trunks; k++) {
      const a = k / trunks * 6.28 + r(), off = fan ? k * 0.5 * R : (0.12 + r() * 0.32) * R;
      const d = new V3(Math.cos(a) * 0.34, 1, Math.sin(a) * 0.34).normalize();
      grow(new V3(Math.cos(a) * off, 0.02, Math.sin(a) * off), d, len0, (fan ? 0.07 : 0.125) * Math.sqrt(R), depth);
    }
  }
  function tubes(b, n, R, r) { // a stand of tube sponges, one per two or three things
    const k = clamp(Math.round(n / 2.4), 4, 22);
    for (let i = 0; i < k; i++) {
      const a = i * 2.39996 + r(), d = 0.62 * R * Math.sqrt((i + 0.5) / k);
      const lean = new V3(Math.cos(a) * 0.22 * d / R, 1, Math.sin(a) * 0.22 * d / R).normalize();
      const base = new V3(Math.cos(a) * d, 0, Math.sin(a) * d), h = R * (0.55 + r() * 0.95), rad = R * (0.085 + r() * 0.055);
      const mid = base.clone().addScaledVector(lean, h * 0.6), top = base.clone().addScaledVector(lean, h);
      b.tube(base, mid, rad * 0.62, rad, 0.05, 0.55, 8);
      b.tube(mid, top, rad, rad * 1.18, 0.55, 1, 8);
      b.disc(top.clone().addScaledVector(lean, -rad * 0.25), lean, rad * 1.02, -1, -1, 8, 0);
    }
  }
  function brain(b, n, R, r) { // rounded heads, grooved in the shader
    const k = clamp(Math.round(n / 9) + 1, 1, 6);
    for (let i = 0; i < k; i++) {
      const a = i * 2.39996 + r(), d = i ? 0.55 * R * Math.sqrt(i / k) + 0.2 * R : 0;
      const rad = R * (0.5 + r() * 0.28) * (i ? 0.72 : 1) / Math.pow(k, 0.22), f1 = 2 + Math.floor(r() * 3), ph = r() * 6.28;
      b.dome(new V3(Math.cos(a) * d, 0, Math.sin(a) * d), rad, 0.72 + r() * 0.2, 0.3, 0.85,
        (lo, la) => 0.07 * Math.sin(lo * f1 + ph) * Math.cos(la) + 0.04 * Math.sin(la * 5 + ph));
    }
  }
  function table(b, n, R, r) { // plates on a stalk
    const tiers = clamp(Math.round(n / 9) + 1, 2, 5), H = R * 1.15, up = new V3(0, 1, 0);
    b.tube(new V3(0, 0, 0), new V3(0, H, 0), R * 0.16, R * 0.1, 0, 0.45, 8);
    for (let i = 0; i < tiers; i++) {
      const f = (i + 1) / tiers, y = H * (0.35 + 0.65 * f), a = r() * 6.28, off = (1 - f) * R * 0.55;
      const c = new V3(Math.cos(a) * off, y, Math.sin(a) * off), rad = R * (0.62 + r() * 0.3) * (0.65 + 0.35 * f);
      const f1 = 3 + Math.floor(r() * 4), ph = r() * 6.28;
      if (off > 0.05) b.tube(new V3(0, y - R * 0.12, 0), c, R * 0.07, R * 0.05, 0.3, 0.45, 6);
      b.disc(c, up, rad, 0.4, 1, 30, 0.14, an => 0.86 + 0.14 * Math.sin(an * f1 + ph) + 0.05 * Math.sin(an * 11 + ph));
    }
  }
  const FORMS = { branch: (b, n, R, r) => branching(b, n, R, r, false), fan: (b, n, R, r) => branching(b, n, R, r, true), tube: tubes, brain, table };
  const SWAY = { branch: 0.7, fan: 1.3, tube: 0.35, brain: 0, table: 0.15 };

  const coralVert = `uniform float uTime; uniform float uSway; attribute float aTip;
    varying float vTip; varying vec3 vW; varying vec3 vN; varying vec3 vO;
    void main() {
      vec3 p = position; vTip = aTip; vO = p; float s = max(aTip, 0.0);
      p.x += sin(uTime * 0.7 + p.y * 0.8 + p.z * 0.6) * 0.09 * s * s * uSway;
      p.z += cos(uTime * 0.6 + p.y * 0.7 + p.x * 0.5) * 0.07 * s * s * uSway;
      vec4 w = modelMatrix * vec4(p, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal);
      gl_Position = projectionMatrix * viewMatrix * w;
    }`;
  const coralFrag = GLSL + `uniform vec3 uBase; uniform vec3 uTip; uniform float uGroove; uniform float uLit; uniform float uRock; uniform float uPolyp;
    varying float vTip; varying vec3 vW; varying vec3 vN; varying vec3 vO;
    float hash3(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
    float noise3(vec3 p) {
      vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(mix(hash3(i), hash3(i + vec3(1, 0, 0)), f.x), mix(hash3(i + vec3(0, 1, 0)), hash3(i + vec3(1, 1, 0)), f.x), f.y),
                 mix(mix(hash3(i + vec3(0, 0, 1)), hash3(i + vec3(1, 0, 1)), f.x), mix(hash3(i + vec3(0, 1, 1)), hash3(i + vec3(1, 1, 1)), f.x), f.y), f.z);
    }
    void main() {
      vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
      float t = clamp(vTip, 0.0, 1.0);
      vec3 deep = uBase * vec3(0.5, 0.56, 0.66) + vec3(0.0, 0.03, 0.06);
      vec3 col = mix(deep, uBase, smoothstep(0.0, 0.66, t));
      col = mix(col, uTip, smoothstep(0.78, 1.0, t) * 0.85);
      if (uGroove > 0.0) {
        float g = sin(vO.x * uGroove + sin(vO.z * uGroove * 0.8 + vO.y * uGroove * 0.5) * 1.7);
        col *= 0.38 + 0.62 * smoothstep(-0.3, 0.3, g);
      } else if (uRock < 0.5) {
        float pol = smoothstep(0.62, 0.9, noise3(vO * uPolyp)); // polyps
        col = mix(col, mix(uBase, uTip, 0.6) * 1.15, pol * 0.5 * smoothstep(0.1, 0.5, t));
      }
      if (uRock > 0.5) { // bare rock, and the pink crust that settles on it first
        float crust = smoothstep(0.5, 0.75, noise3(vO * 1.6 + 7.0));
        col = mix(vec3(0.4, 0.37, 0.33) * (0.72 + 0.5 * noise3(vO * 5.0)), vec3(0.72, 0.47, 0.56), crust * 0.6);
        col = mix(col, vec3(0.3, 0.42, 0.24), smoothstep(0.55, 0.8, noise3(vO * 2.3 + 31.0)) * 0.5); // and a little turf algae
      }
      vec3 view = normalize(cameraPosition - vW);
      float light = 0.42 + 0.5 * clamp(n.y * 0.55 + 0.5, 0.0, 1.0) + 0.22 * pow(clamp(dot(n, normalize(view + vec3(0.0, 1.2, 0.0))), 0.0, 1.0), 2.0);
      float c = caustic(vW.xz * 0.55 + vW.y * 0.2, uTime);
      col = col * light + col * c * 0.35 + uTip * pow(t, 7.0) * 0.08 * (1.0 - uRock);
      col += uBase * pow(1.0 - clamp(dot(n, view), 0.0, 1.0), 3.0) * 0.16 * (1.0 - uRock);
      col *= 1.0 + uLit * 0.28;
      if (vTip < 0.0) col = uBase * 0.22;
      gl_FragColor = vec4(fogged(col, vW), 1.0);
    }`;

  // Where each coral stands: a sunflower spiral, so the reef is a patch, not a row.
  const reef = data.topics.map((t, i) => {
    const R = 1.25 + 0.3 * Math.sqrt(t.n), a = i * 2.39996 + 0.6, d = 5.4 * Math.sqrt(i + 0.45);
    const x = Math.cos(a) * d, z = Math.sin(a) * d, y = ground(x, z) - 0.08;
    const r = rng('coral:' + t.key), b = new Build();
    FORMS[t.form](b, t.n, R, r);
    const uni = shared({ uBase: { value: vec(C[t.colour]) }, uTip: { value: vec(C[t.tip]) }, uSway: { value: SWAY[t.form] },
      uGroove: { value: t.form === 'brain' ? 30 / R : 0 }, uLit: { value: 0 }, uRock: { value: 0 },
      uPolyp: { value: t.form === 'table' ? 9 : 15 } });
    const grown = b.geometry();
    grown.computeBoundingBox();
    const box = grown.boundingBox, tall = box.max.y, wide = Math.max(box.max.x, -box.min.x, box.max.z, -box.min.z);
    const mesh = new THREE.Mesh(grown, new THREE.ShaderMaterial({ uniforms: uni, vertexShader: coralVert, fragmentShader: coralFrag, side: THREE.DoubleSide }));
    mesh.position.set(x, y, z);
    mesh.frustumCulled = false;
    scene.add(mesh);
    const rock = new Build();
    rock.dome(new V3(0, -0.12, 0), R * 1.05, 0.24, 0.42, 0.5, (lo, la) => 0.18 * Math.sin(lo * 3 + i) + 0.11 * Math.sin(lo * 7 + la * 4) + 0.06 * Math.sin(lo * 13 + i * 2));
    for (let k = 0; k < 4; k++) { // loose stones around the foot
      const a = r() * 6.28, d = R * (1.0 + r() * 0.7), q = R * (0.14 + r() * 0.2), f = 2 + Math.floor(r() * 4);
      rock.dome(new V3(Math.cos(a) * d, -0.05, Math.sin(a) * d), q, 0.5 + r() * 0.3, 0.42, 0.5, lo => 0.2 * Math.sin(lo * f + k));
    }
    const stone = new THREE.Mesh(rock.geometry(), new THREE.ShaderMaterial({
      uniforms: shared({ uBase: { value: new V3(0.11, 0.13, 0.14) }, uTip: { value: new V3(0.11, 0.13, 0.14) }, uSway: { value: 0 }, uGroove: { value: 0 }, uLit: { value: 0 }, uRock: { value: 1 }, uPolyp: { value: 1 } }),
      vertexShader: coralVert, fragmentShader: coralFrag, side: THREE.DoubleSide }));
    stone.position.set(x, y, z);
    scene.add(stone);
    return { t, R, x, y, z, tall, wide, lit: uni.uLit, fish: [], tag: null, tagW: 0 };
  });

  /* Sea grass: scenery, in tufts at the foot of every coral. */
  {
    const blade = new THREE.PlaneGeometry(0.09, 1, 1, 6); blade.translate(0, 0.5, 0);
    const N = 640, r = rng('grass'), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new V3(), ps = new V3(), eu = new THREE.Euler();
    const grass = new THREE.InstancedMesh(blade, new THREE.ShaderMaterial({
      uniforms: shared(), side: THREE.DoubleSide,
      vertexShader: `uniform float uTime; varying vec3 vW; varying float vH;
        void main() { vec3 p = position; vH = p.y; p.x *= 1.0 - p.y * 0.75;
          vec4 w = modelMatrix * instanceMatrix * vec4(p, 1.0); float s = p.y * p.y;
          w.x += sin(uTime * 0.9 + w.x * 0.7 + w.z * 0.5) * 0.24 * s; w.z += cos(uTime * 0.7 + w.x * 0.4) * 0.17 * s;
          vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vW; varying float vH; void main() {
        vec3 col = mix(vec3(0.07, 0.3, 0.16), vec3(0.42, 0.68, 0.3), vH);
        col += col * caustic(vW.xz * 0.55, uTime) * 0.5;
        gl_FragColor = vec4(fogged(col, vW), 1.0); }`,
    }), N);
    for (let i = 0; i < N; i++) {
      const c = reef[i % reef.length], a = r() * 6.28, d = c.R * (0.95 + r() * r() * 2.6);
      const x = c.x + Math.cos(a) * d, z = c.z + Math.sin(a) * d;
      ps.set(x, ground(x, z) - 0.03, z); q.setFromEuler(eu.set((r() - 0.5) * 0.4, r() * 6.28, (r() - 0.5) * 0.4)); sc.set(1, 0.35 + r() * 0.95, 1);
      grass.setMatrixAt(i, m4.compose(ps, q, sc));
    }
    grass.frustumCulled = false;
    scene.add(grass);
  }

  /* ---------------------------------------------------------------- fish */
  const NF = data.fish.length;
  const fishGeo = (() => {
    const P = { nose: [0.5, 0, 0], top: [0.08, 0.17, 0], bot: [0.08, -0.15, 0], l: [0.08, 0, 0.075], r: [0.08, 0, -0.075],
      tb: [-0.3, 0, 0], tt: [-0.52, 0.16, 0], tu: [-0.52, -0.16, 0], d0: [0.2, 0.15, 0], d1: [-0.12, 0.09, 0], d2: [-0.02, 0.29, 0] };
    const tris = [['nose', 'top', 'l'], ['nose', 'l', 'bot'], ['nose', 'bot', 'r'], ['nose', 'r', 'top'],
      ['tb', 'l', 'top'], ['tb', 'bot', 'l'], ['tb', 'r', 'bot'], ['tb', 'top', 'r'], ['tb', 'tt', 'tu'], ['d0', 'd2', 'd1']];
    const pos = [];
    tris.forEach(t => t.forEach(k => pos.push(...P[k])));
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.computeVertexNormals();
    return g;
  })();
  const fA = new Float32Array(NF * 3), fB = new Float32Array(NF * 3), fPh = new Float32Array(NF), fGlow = new Float32Array(NF);
  const fr = rng('fish');
  const px = new Float32Array(NF), py = new Float32Array(NF), pz = new Float32Array(NF);
  const vx = new Float32Array(NF), vy = new Float32Array(NF), vz = new Float32Array(NF);
  const hx = new Float32Array(NF), hy = new Float32Array(NF), hz = new Float32Array(NF);
  const scare = new Float32Array(NF), turn = new Float32Array(NF);
  const SIZE = 0.42;
  data.fish.forEach(([ti, si], i) => {
    const s = data.species[si], home = reef[ti], a = C[s.body], b = C[s.stripe] || a;
    fA.set(a, i * 3); fB.set(b, i * 3); fPh[i] = fr() * 6.28; turn[i] = fr() < 0.5 ? 1 : -1;
    home.fish.push(i);
    const an = fr() * 6.28, d = home.wide * (0.7 + fr() * 0.6) + 0.3;
    px[i] = home.x + Math.cos(an) * d; py[i] = home.y + 0.5 + home.tall * (0.2 + fr() * 0.9); pz[i] = home.z + Math.sin(an) * d;
    vx[i] = -Math.sin(an) * 0.4 * turn[i]; vz[i] = Math.cos(an) * 0.4 * turn[i];
    hx[i] = vx[i]; hz[i] = vz[i];
  });
  fishGeo.setAttribute('aColA', new THREE.InstancedBufferAttribute(fA, 3));
  fishGeo.setAttribute('aColB', new THREE.InstancedBufferAttribute(fB, 3));
  fishGeo.setAttribute('aPhase', new THREE.InstancedBufferAttribute(fPh, 1));
  const glowAttr = new THREE.InstancedBufferAttribute(fGlow, 1);
  glowAttr.setUsage(THREE.DynamicDrawUsage);
  fishGeo.setAttribute('aGlow', glowAttr);
  const shoal = new THREE.InstancedMesh(fishGeo, new THREE.ShaderMaterial({
    uniforms: shared(), side: THREE.DoubleSide,
    vertexShader: `uniform float uTime; attribute vec3 aColA; attribute vec3 aColB; attribute float aPhase; attribute float aGlow;
      varying vec3 vA; varying vec3 vB; varying float vX; varying float vG; varying vec3 vN; varying vec3 vW;
      void main() {
        vec3 p = position; float w = 0.5 - p.x;
        p.z += sin(uTime * 7.0 + aPhase - p.x * 4.0) * 0.075 * w * w;
        p *= 1.0 + aGlow * 0.9;
        mat4 m = modelMatrix * instanceMatrix; vec4 wp = m * vec4(p, 1.0);
        vW = wp.xyz; vN = normalize(mat3(m) * normal); vA = aColA; vB = aColB; vX = position.x; vG = aGlow;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }`,
    fragmentShader: GLSL + `varying vec3 vA; varying vec3 vB; varying float vX; varying float vG; varying vec3 vN; varying vec3 vW;
      void main() {
        vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n;
        float stripe = step(abs(vX - 0.1), 0.075);
        vec3 col = mix(vA, vB, stripe) * (0.6 + 0.45 * clamp(n.y * 0.5 + 0.55, 0.0, 1.0));
        col = mix(col, vec3(1.0), vG * 0.45) * (1.0 + vG * 0.5);
        gl_FragColor = vec4(fogged(col, vW), 1.0);
      }`,
  }), NF);
  shoal.frustumCulled = false;
  shoal.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  scene.add(shoal);

  /* The ray: scenery, on one slow lap of the reef. The fish make room for it. */
  const ray = (() => {
    const b = [], idx = [], NX = 10, NZ = 12;
    for (let i = 0; i <= NX; i++) for (let k = 0; k <= NZ; k++) {
      const x = 1 - i / NX * 2, w = 2.1 * Math.pow(Math.max(0, 1 - Math.pow(Math.abs(x * 0.9 - 0.12), 1.7)), 0.8);
      b.push(x * 1.1, 0, (k / NZ * 2 - 1) * w);
    }
    for (let i = 0; i < NX; i++) for (let k = 0; k < NZ; k++) {
      const A = i * (NZ + 1) + k, B = A + NZ + 1; idx.push(A, B, A + 1, A + 1, B, B + 1);
    }
    const T = b.length / 3; b.push(-1.1, 0, 0.04, -1.1, 0, -0.04, -3.2, 0, 0); idx.push(T, T + 1, T + 2); // tail
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(b, 3));
    g.setIndex(idx);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
      uniforms: shared(), side: THREE.DoubleSide,
      vertexShader: `uniform float uTime; varying vec3 vW; varying float vY;
        void main() { vec3 p = position; float s = abs(p.z);
          p.y += sin(uTime * 1.5 - s * 0.9 + p.x * 0.5) * s * 0.24 + (1.0 - min(s, 1.0)) * 0.12;
          vY = p.y; vec4 w = modelMatrix * vec4(p, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: GLSL + `varying vec3 vW; varying float vY; void main() {
        vec3 col = gl_FrontFacing ? vec3(0.27, 0.34, 0.4) : vec3(0.93, 0.94, 0.92);
        col += caustic(vW.xz * 0.5, uTime) * 0.12;
        gl_FragColor = vec4(fogged(col, vW), 1.0); }`,
    }));
    m.matrixAutoUpdate = false; m.frustumCulled = false;
    scene.add(m);
    return { m, p: new V3() };
  })();

  /* Jellyfish: scenery too. They rise, pulse, and start again from the sand. */
  const jellies = (() => {
    const b = new Build();
    b.dome(new V3(0, 0, 0), 1, 0.8, 1, 0.3);
    for (let k = 0; k < 7; k++) {
      const a = k / 7 * 6.28, base = new V3(Math.cos(a) * 0.72, 0, Math.sin(a) * 0.72);
      for (let s = 0; s < 6; s++) {
        const p0 = base.clone().setY(-s * 0.42), p1 = base.clone().setY(-(s + 1) * 0.42);
        b.tube(p0, p1, 0.035, 0.03, -(s / 6) - 0.001, -((s + 1) / 6), 4);
      }
    }
    const geo = b.geometry(), r = rng('jelly'), out = [];
    for (let i = 0; i < 7; i++) {
      const tint = i % 3 === 0 ? C.cream : i % 3 === 1 ? C.sky : C.rose;
      const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({
        uniforms: shared({ uCol: { value: vec(tint) }, uPh: { value: r() * 6.28 } }),
        transparent: true, depthWrite: false, side: THREE.DoubleSide,
        vertexShader: `uniform float uTime; uniform float uPh; attribute float aTip; varying float vT; varying vec3 vW; varying vec3 vN;
          void main() { vec3 p = position; float pulse = sin(uTime * 1.3 + uPh); vT = aTip;
            if (aTip >= 0.0) { p.xz *= 1.0 + 0.2 * pulse * aTip; p.y *= 1.0 - 0.14 * pulse; }
            else { float al = -aTip; p.x += sin(uTime * 1.1 + al * 5.0 + uPh) * 0.22 * al; p.z += cos(uTime * 0.9 + al * 4.0 + uPh) * 0.18 * al;
              p.xz *= 1.0 + 0.2 * pulse; }
            vec4 w = modelMatrix * vec4(p, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: `uniform vec3 uCol; uniform vec3 uFog; uniform float uFogD; varying float vT; varying vec3 vW; varying vec3 vN;
          void main() { vec3 view = normalize(cameraPosition - vW); float rim = 1.0 - abs(dot(normalize(vN), view));
            float a = vT >= 0.0 ? 0.22 + 0.6 * rim * rim : 0.42;
            float d = length(vW - cameraPosition); a *= exp(-uFogD * uFogD * d * d) * smoothstep(2.5, 7.0, d);
            gl_FragColor = vec4(mix(uCol, vec3(1.0), 0.25), a); }`,
      }));
      const an = r() * 6.28, d = 6 + r() * 16, s = 0.34 + r() * 0.3;
      m.scale.setScalar(s);
      scene.add(m);
      out.push({ m, x: Math.cos(an) * d, z: Math.sin(an) * d, off: r() * 13, ph: r() * 6.28, speed: 0.1 + r() * 0.07 });
    }
    return out;
  })();

  /* -------------------------------------------------- tags over the water */
  reef.forEach(c => {
    const a = document.createElement('a');
    a.className = 'er-reef-tag'; a.href = '#' + c.t.key; a.textContent = c.t.label;
    a.tabIndex = -1; a.setAttribute('aria-hidden', 'true'); a.style.opacity = '0';
    stage.appendChild(a);
    c.tag = a; c.tagW = a.offsetWidth;
  });

  /* ---------------------------------------------------------------- state */
  let W = 1, H = 1, pr = 1, active = -1, hover = -1, lit = -1, time = 0, last = 0, running = false, visible = true;
  let playing = !still.matches, dirty = true, shown = -1;
  const camPos = new V3(0, 9, 34), camLook = new V3(0, 2, 0), wantPos = camPos.clone(), wantLook = camLook.clone();
  const pointer = { on: false, x: 0, y: 0, o: new V3(), d: new V3(0, 0, -1) };
  const caster = new THREE.Raycaster(), tmp = new V3(), tmp2 = new V3();

  // Is the card beside the water (a desk, a tablet, a phone on its side) or over it (a phone upright)?
  // The same test as the stylesheet's.
  const beside = () => W > 760 || (W >= 560 && window.innerHeight <= 520);
  function resize() {
    W = stage.clientWidth || 1; H = stage.clientHeight || 1;
    renderer.setPixelRatio(pr); renderer.setSize(W, H, false);
    camera.aspect = W / H; camera.fov = W < H ? 62 : 48; camera.updateProjectionMatrix();
    snowSize.value = pr; dirty = true;
    surface();
  }
  pr = Math.min(window.devicePixelRatio || 1, window.innerWidth < 760 ? 1.5 : 1.75);
  resize();
  new ResizeObserver(resize).observe(stage);

  // Which coral the page is on: the card nearest the middle of the window.
  function locate() {
    const sb = stage.getBoundingClientRect(), mid = sb.top + sb.height * 0.52;
    let now = -1;
    if (sections.length && sections[sections.length - 1].getBoundingClientRect().bottom < mid * 0.6) now = -2; // past the last one
    else for (let i = 0; i < sections.length; i++) {
      const b = sections[i].getBoundingClientRect();
      if (b.top <= mid && b.bottom > mid) { now = i; break; }
    }
    if (now !== active) { active = now; aim(); }
  }
  function aim() {
    const wide = beside();
    if (active < 0) {
      if (active === -2) { wantPos.set(-6, 13.5, 27); wantLook.set(0, 4.5, 0); }
      else { wantPos.set(wide ? -13 : 0, wide ? 9 : 13, wide ? 38 : 46); wantLook.set(wide ? -13 : 0, wide ? 2.5 : 6, 0); }
    } else {
      const c = reef[active], far = Math.hypot(c.x, c.z);
      const ox = far > 1 ? c.x / far : 0, oz = far > 1 ? c.z / far : 1, size = Math.max(c.tall, c.wide * 1.15);
      const dist = (wide ? 5.4 : 7.2) + size * 1.75;
      wantPos.set(c.x + ox * dist, c.y + 1.5 + c.tall * 0.62, c.z + oz * dist);
      wantLook.set(c.x, c.y + c.tall * 0.5, c.z);
      // leave room for the card: beside it on a wide window, above it on a narrow one
      if (wide) wantLook.addScaledVector(tmp.set(oz, 0, -ox), -dist * 0.21);
      else wantLook.y -= dist * 0.24;
    }
    reef.forEach((c, i) => { c.want = i === active ? 1 : 0; });
    if (still.matches) { camPos.copy(wantPos); camLook.copy(wantLook); }
    dirty = true;
  }

  /* ----------------------------------------------------------- the shoal */
  function swim(dt, t) {
    const sp = data.species, fl = data.fish;
    for (const c of reef) {
      const cy = c.y + Math.max(c.tall * 0.6, 0.9), rin = c.wide * 0.55, rout = Math.max(c.wide, c.tall * 0.6) * 1.3 + 0.5, roam = (c.want || hover === reef.indexOf(c)) ? 1.25 : 1;
      const list = c.fish;
      for (let a = 0; a < list.length; a++) {
        const i = list[a], s = sp[fl[i][1]];
        let ax = 0, ay = 0, az = 0;
        const dx = c.x - px[i], dy = cy - py[i], dz = c.z - pz[i], d = Math.hypot(dx, dy, dz) || 1e-3;
        if (scare[i] > 0) { // startled: into the coral
          scare[i] -= dt; ax += dx / d * 3.2; ay += (c.y + c.tall * 0.35 - py[i]) * 1.6; az += dz / d * 3.2;
        } else {
          if (d > rout * roam) { const k = (d - rout * roam) * 1.1; ax += dx / d * k; ay += dy / d * k; az += dz / d * k; }
          else if (d < rin) { const k = (rin - d) * 1.4; ax -= dx / d * k; az -= dz / d * k; }
          ax += -dz / d * 0.34 * turn[i]; az += dx / d * 0.34 * turn[i]; // a lazy lap of home
          ax += Math.sin(t * 0.31 + fPh[i] * 3.0) * 0.22; ay += Math.sin(t * 0.43 + fPh[i]) * 0.16; az += Math.cos(t * 0.27 + fPh[i] * 2.0) * 0.22;
        }
        let nx = 0, ny = 0, nz = 0, nn = 0;
        for (let b = 0; b < list.length; b++) { // keep clear of neighbours; fall in with your own kind
          if (b === a) continue;
          const j = list[b], ex = px[i] - px[j], ey = py[i] - py[j], ez = pz[i] - pz[j], e2 = ex * ex + ey * ey + ez * ez;
          if (e2 < 0.3) { const k = (0.3 - e2) * 5 / (Math.sqrt(e2) + 0.05); ax += ex * k; ay += ey * k; az += ez * k; }
          if (e2 < 3.2 && fl[j][1] === fl[i][1]) { nx += vx[j]; ny += vy[j]; nz += vz[j]; nn++; }
        }
        if (nn) { ax += (nx / nn - vx[i]) * 0.9; ay += (ny / nn - vy[i]) * 0.9; az += (nz / nn - vz[i]) * 0.9; }
        if (pointer.on) { // the diver's hand
          const ox = px[i] - pointer.o.x, oy = py[i] - pointer.o.y, oz = pz[i] - pointer.o.z;
          const along = ox * pointer.d.x + oy * pointer.d.y + oz * pointer.d.z;
          if (along > 0) {
            const qx = ox - pointer.d.x * along, qy = oy - pointer.d.y * along, qz = oz - pointer.d.z * along, q = Math.hypot(qx, qy, qz);
            if (q < 1.7) { const k = (1.7 - q) * 4.5 / (q + 0.08); ax += qx * k; ay += qy * k; az += qz * k; if (q < 0.7) scare[i] = 1.4 + fPh[i] * 0.15; }
          }
        }
        const rx = px[i] - ray.p.x, ry = py[i] - ray.p.y, rz = pz[i] - ray.p.z, rd = Math.hypot(rx, ry, rz);
        if (rd < 3.4) { const k = (3.4 - rd) * 1.6 / (rd + 0.1); ax += rx * k; ay += ry * k - 0.6; az += rz * k; }
        const floor = ground(px[i], pz[i]) + 0.35;
        if (py[i] < floor) ay += (floor - py[i]) * 6;
        if (py[i] > c.y + c.tall + 1.6) ay -= (py[i] - c.y - c.tall - 1.6) * 2;
        vx[i] += ax * dt; vy[i] += ay * dt; vz[i] += az * dt;
        vy[i] *= 1 - 1.2 * dt;
        const top = (scare[i] > 0 ? 2.6 : 0.95) / Math.sqrt(s.long), low = 0.28;
        const v = Math.hypot(vx[i], vy[i], vz[i]) || 1e-3, k = v > top ? top / v : v < low ? low / v : 1;
        vx[i] *= k; vy[i] *= k; vz[i] *= k;
        px[i] += vx[i] * dt; py[i] += vy[i] * dt; pz[i] += vz[i] * dt;
      }
    }
  }
  function pose(dt) { // every fish faces where it is going
    const m = shoal.instanceMatrix.array, e = 1 - Math.exp(-dt * 7), sp = data.species, fl = data.fish;
    for (let i = 0; i < NF; i++) {
      const v = Math.hypot(vx[i], vy[i], vz[i]) || 1e-3;
      hx[i] += (vx[i] / v - hx[i]) * e; hy[i] += (vy[i] / v - hy[i]) * e; hz[i] += (vz[i] / v - hz[i]) * e;
      const hl = Math.hypot(hx[i], hy[i], hz[i]) || 1e-3, fx = hx[i] / hl, fy = clamp(hy[i] / hl, -0.6, 0.6), fz = hz[i] / hl;
      let sx = -fz, sz = fx; const sl = Math.hypot(sx, sz) || 1e-3; sx /= sl; sz /= sl; // side = forward x up
      const ux = -sz * fy, uy = sz * fx - sx * fz, uz = sx * fy; // up = side x forward
      const s = sp[fl[i][1]], L = SIZE * s.long, T = SIZE * s.tall, o = i * 16;
      m[o] = fx * L; m[o + 1] = fy * L; m[o + 2] = fz * L; m[o + 3] = 0;
      m[o + 4] = ux * T; m[o + 5] = uy * T; m[o + 6] = uz * T; m[o + 7] = 0;
      m[o + 8] = sx * SIZE; m[o + 9] = 0; m[o + 10] = sz * SIZE; m[o + 11] = 0;
      m[o + 12] = px[i]; m[o + 13] = py[i]; m[o + 14] = pz[i]; m[o + 15] = 1;
      const g = i === lit ? 1 : 0;
      if (fGlow[i] !== g) { fGlow[i] += (g - fGlow[i]) * Math.min(1, dt * 9); if (Math.abs(fGlow[i] - g) < 0.01) fGlow[i] = g; glowAttr.needsUpdate = true; dirty = true; }
    }
    shoal.instanceMatrix.needsUpdate = true;
  }
  function drift(t) { // the ray and the jellyfish
    const a = t * 0.06 + 1.2, rad = 20 + 3.5 * Math.sin(a * 2), y = 6 + 1.3 * Math.sin(a * 3);
    const b = a + 0.02, rb = 20 + 3.5 * Math.sin(b * 2);
    ray.p.set(Math.cos(a) * rad, y, Math.sin(a) * rad);
    tmp.set(Math.cos(b) * rb, 6 + 1.3 * Math.sin(b * 3), Math.sin(b) * rb).sub(ray.p).normalize();
    tmp2.set(-tmp.z, 0, tmp.x).normalize();
    const up = new V3().crossVectors(tmp2, tmp).normalize();
    ray.m.matrix.makeBasis(tmp, up, tmp2).setPosition(ray.p);
    for (const j of jellies) {
      const y2 = (t * j.speed + j.off) % 13;
      j.m.position.set(j.x + Math.sin(t * 0.13 + j.ph) * 1.4, 1.2 + y2, j.z + Math.cos(t * 0.11 + j.ph) * 1.4);
      j.m.rotation.set(Math.sin(t * 0.3 + j.ph) * 0.2, 0, Math.cos(t * 0.26 + j.ph) * 0.2);
    }
  }
  function pickAt(x, y) { // which coral is under this point of the water, if any
    let found = -1, near = Infinity;
    reef.forEach((c, i) => {
      tmp.set(c.x, c.y + c.tall * 0.5, c.z).project(camera);
      if (tmp.z >= 1 || tmp.z <= -1) return;
      const d = camPos.distanceTo(tmp2.set(c.x, c.y + c.tall * 0.5, c.z));
      const cx = (tmp.x * 0.5 + 0.5) * W, cy = (-tmp.y * 0.5 + 0.5) * H;
      const reach = Math.max(c.tall * 0.55, c.wide) * (H / (2 * Math.tan(camera.fov * Math.PI / 360))) / Math.max(d, 1);
      if (Math.hypot(x - cx, y - cy) < reach && d < near) { near = d; found = i; }
    });
    return found;
  }
  const cards = [...root.querySelectorAll('.er-reef-card')];
  function tags() {
    let found = -1;
    const sb = stage.getBoundingClientRect(), covered = [];
    for (const el of cards) {
      const b = el.getBoundingClientRect();
      if (b.bottom > 0 && b.top < window.innerHeight) covered.push([b.left - sb.left - 80, b.right - sb.left + 80, b.top - sb.top - 6, b.bottom - sb.top + 34]);
    }
    reef.forEach((c, i) => {
      tmp.set(c.x, c.y + c.tall + 0.45, c.z).project(camera);
      const d = camPos.distanceTo(tmp2.set(c.x, c.y + c.tall * 0.5, c.z)), front = tmp.z < 1 && tmp.z > -1;
      const raw = (tmp.x * 0.5 + 0.5) * W, sy = (-tmp.y * 0.5 + 0.5) * H, half = c.tagW / 2 + 8;
      const sx = clamp(raw, half, W - half); // a tag stays whole at the edge of the window
      const show = front && i !== active && (beside() || active < 0) && raw > -40 && raw < W + 40 && sy > 40 && sy < H - 20
        && !covered.some(k => sx > k[0] && sx < k[1] && sy > k[2] && sy < k[3]);
      // a name is either readable or absent: a half-faded label is text nobody can read
      const near = show && d < 36;
      c.tag.style.opacity = near ? '1' : '0';
      c.tag.style.pointerEvents = near ? 'auto' : 'none';
      c.tag.style.transform = `translate(${Math.round(sx)}px,${Math.round(sy)}px) translate(-50%,-100%)`;
      const want = Math.max(c.want || 0, i === hover ? 1 : 0);
      if (Math.abs(c.lit.value - want) > 0.005) { c.lit.value += (want - c.lit.value) * 0.12; dirty = true; }
    });
    if (pointer.on) found = pickAt(pointer.x, pointer.y);
    if (found !== hover) { hover = found; root.classList.toggle('is-hover', hover >= 0); dirty = true; }
  }

  /* ---------------------------------------------------------------- frame */
  let slow = 0, frames = 0;
  function frame(now) {
    if (!running) return;
    requestAnimationFrame(frame);
    const real = (now - last) / 1000 || 0.016, dt = Math.min(0.05, real); last = now;
    locate();
    // The camera follows the clock, not the frame count, so a slow machine still arrives on time.
    const moving = camPos.distanceToSquared(wantPos) + camLook.distanceToSquared(wantLook) > 1e-5;
    if (moving) {
      const e = still.matches ? 1 : 1 - Math.exp(-Math.min(real, 0.3) * 1.7);
      camPos.lerp(wantPos, e); camLook.lerp(wantLook, e);
      if (camPos.distanceToSquared(wantPos) + camLook.distanceToSquared(wantLook) < 1e-4) { camPos.copy(wantPos); camLook.copy(wantLook); }
    }
    if (playing) { time += dt; swim(dt, time); drift(time); }
    if (!playing && !moving && !dirty) return; // paused and nothing changed: draw nothing
    dirty = false;
    U.uTime.value = time;
    const bob = playing ? 1 : 0;
    camera.position.set(camPos.x + Math.sin(time * 0.21) * 0.22 * bob, camPos.y + Math.sin(time * 0.33) * 0.14 * bob, camPos.z);
    camera.lookAt(camLook);
    camera.updateMatrixWorld();
    if (pointer.on) {
      caster.setFromCamera(tmp.set(pointer.x / W * 2 - 1, -(pointer.y / H) * 2 + 1, 0.5), camera);
      pointer.o.copy(caster.ray.origin); pointer.d.copy(caster.ray.direction);
    }
    pose(dt);
    tags();
    renderer.render(scene, camera);
    // a phone that cannot keep up gets a smaller picture, not a slower one
    if (playing) {
      slow += dt; frames++;
      if (frames === 90) { if (slow / 90 > 0.03 && pr > 0.7) { pr = Math.max(0.7, pr * 0.8); resize(); } slow = 0; frames = 0; }
    }
  }
  function run() {
    const should = visible && !document.hidden;
    if (should && !running) { running = true; last = performance.now(); dirty = true; requestAnimationFrame(frame); }
    else if (!should) running = false;
  }
  // The water is all there or not there at all. While the reef fills the window it
  // shows whole; over the reef's last stretch it fades out in place, and it is gone
  // before the page below starts to cover it. A canvas is never left half hidden.
  function surface() {
    const sb = stage.getBoundingClientRect(), left = root.getBoundingClientRect().bottom - sb.bottom;
    const o = sb.height ? clamp(left / (sb.height * 0.45), 0, 1) : 0;
    if (o === shown) return;
    shown = o; visible = o > 0;
    stage.style.opacity = String(o);
    stage.style.visibility = visible ? 'visible' : 'hidden';
    pauseBtn.hidden = !visible;
    root.classList.toggle('is-under', o > 0.5); // the site header wears the reef's colours while the water is up
    dirty = true;
    run();
  }
  window.addEventListener('scroll', surface, { passive: true });
  document.addEventListener('visibilitychange', run);
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); running = false; });
  canvas.addEventListener('webglcontextrestored', () => { resize(); run(); });

  /* ------------------------------------------------------------- controls */
  function setPlaying(on) {
    playing = on; dirty = true;
    pauseBtn.textContent = on ? 'Pause the water' : 'Play the water';
    pauseBtn.setAttribute('aria-pressed', String(!on));
  }
  pauseBtn.addEventListener('click', () => setPlaying(!playing));
  still.addEventListener('change', () => setPlaying(!still.matches));

  const go = (i, instant) => {
    const card = sections[i].querySelector('.er-reef-card'), cb = card.getBoundingClientRect(), sb = stage.getBoundingClientRect();
    // centred in the water, or from its top edge when it is taller than the water
    const to = cb.height > sb.height - 24 ? cb.top - sb.top - 12 : cb.top + cb.height / 2 - (sb.top + sb.height / 2);
    window.scrollBy({ top: to, behavior: instant || still.matches ? 'auto' : 'smooth' });
    history.replaceState(null, '', '#' + reef[i].t.key);
  };
  stage.addEventListener('pointermove', e => {
    if (e.pointerType === 'touch') return; // a finger moving is a scroll, not a pointer
    const b = stage.getBoundingClientRect();
    pointer.on = true; pointer.x = e.clientX - b.left; pointer.y = e.clientY - b.top; dirty = true;
  });
  stage.addEventListener('pointerleave', () => { pointer.on = false; dirty = true; });
  // A finger has no hover: a tap is a moment of pointer, long enough for the fish to scatter.
  let lift = 0;
  stage.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'touch') return;
    const b = stage.getBoundingClientRect();
    pointer.on = true; pointer.x = e.clientX - b.left; pointer.y = e.clientY - b.top; dirty = true;
    clearTimeout(lift); lift = setTimeout(() => { pointer.on = false; dirty = true; }, 700);
  });
  stage.addEventListener('click', e => {
    const tag = e.target.closest('.er-reef-tag');
    if (tag) { e.preventDefault(); go(reef.findIndex(c => c.tag === tag)); return; }
    if (e.target !== canvas) return;
    const b = stage.getBoundingClientRect(), at = pickAt(e.clientX - b.left, e.clientY - b.top);
    if (at >= 0 && at !== active) go(at);
  });
  // A coral's name in the list at the top swims to its card, centred.
  root.querySelectorAll('.er-reef-nav a').forEach(a => a.addEventListener('click', e => {
    const at = sections.findIndex(s => '#' + s.id === a.getAttribute('href'));
    if (at >= 0) { e.preventDefault(); go(at); }
  }));
  // A thing in a card lights its own fish.
  const light = e => {
    const li = e.target.closest && e.target.closest('[data-f]');
    const next = li && (e.type === 'pointerover' || e.type === 'focusin') ? +li.dataset.f : -1;
    if (next === lit) return;
    root.querySelectorAll('li.is-lit').forEach(x => x.classList.remove('is-lit'));
    if (next >= 0) li.classList.add('is-lit');
    lit = next; dirty = true;
  };
  ['pointerover', 'pointerout', 'focusin', 'focusout'].forEach(t => root.addEventListener(t, light));

  // The lists are folded in the markup, to keep the homepage short without the water.
  // Beside the water there is room for them; on a phone a card stays a caption.
  if (!window.matchMedia('(max-width: 760px), (max-height: 520px)').matches) root.querySelectorAll('.er-reef-things').forEach(d => { d.open = true; });
  // Let the shoal find its places before anyone looks, so a paused reef is not a clump.
  setPlaying(playing);
  time = 5; drift(time);
  for (let k = 0; k < 150; k++) swim(1 / 30, k / 30);
  pose(1);
  locate(); aim(); camPos.copy(wantPos); camLook.copy(wantLook);
  surface();
  if (location.hash.length > 1) {
    const at = sections.findIndex(s => s.id === decodeURIComponent(location.hash.slice(1)));
    if (at >= 0) go(at, true);
  }
  run();
}
