// The shrine, dark but for one candle. Carry it to the others; when the last wick burns, the shrine wakes.
//
// How it's drawn, and why it's cheap: the stone, gold and bone are one painted colour picture, and how much light each group of
// candles throws is one small grey picture per group (render/pack.py). The page only multiplies them, straight to the screen:
// no float targets, no blur chain, six texture reads a pixel. Over that go sprites: censers, smoke, flames, embers, the candle.
// Distances are in shrine units: x right, y up, (0, 0) the middle of the picture, 20.4 wide and 10.2 high.
(() => {
const LIGHTS = ['moon', 'glass', 'crown', 'wake', 'La', 'Lb', 'Lc', 'Ld', 'Le', 'Ra', 'Rb', 'Rd', 'Re'], CLUSTERS = LIGHTS.slice(4);
const CHANNELS = [...LIGHTS.map(n => 'l-' + n), 's-nx', 's-ny', 's-depth', 's-metal', 's-art', 's-hatch'];    // four to a texture, in this order
const src = n => (window.SHRINE_IMAGES || {})[n] || `img/${n}.webp`;
const LAY = window.SHRINE_LAYOUT, query = new URLSearchParams(location.search);
const canvas = document.getElementById('shrine'), button = document.getElementById('candle'), root = document.documentElement;
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t, rnd = (a, b) => a + Math.random() * (b - a), toward = (dt, rate) => 1 - Math.exp(-dt * rate);

// ------------------------------------------------------------------ shaders
const HEAD = `#version 300 es
precision highp float; precision mediump sampler2D;
uniform sampler2D tNoise;   // r: grain, g and b: two smooth clouds
`;
const FULL = `#version 300 es
in vec2 a; out vec2 v; void main() { v = a * .5 + .5; gl_Position = vec4(a, 0., 1.); }`;
const QUAD = `#version 300 es
in vec2 a; out vec2 v; uniform vec2 uRes, uCam, uAt, uSize, uPivot; uniform float uK, uAng;
void main() { v = a * .5 + .5; vec2 q = (v - uPivot) * uSize; float c = cos(uAng), s = sin(uAng); q = vec2(c * q.x - s * q.y, s * q.x + c * q.y) + uAt; gl_Position = vec4((q - uCam) * uK * 2. / uRes, 0., 1.); }`;

const SCENE = steps => HEAD + `
in vec2 v; out vec4 o; uniform sampler2D tPaint, tA, tB, tC, tD, tE;
uniform vec2 uRes, uCam, uPtr; uniform float uK, uT, uG[13], uWave, uTaper, uDepth;
vec4 dec(vec4 c) { c *= c; return c * sqrt(sqrt(c)) * 6.; }                                             // c ^ 2.5: close to how pack.py stored it, without pow
float high(vec2 p) { return textureLod(tD, vec2(p.x / 20.4 + .5, .5 - p.y / 10.2), 1.).a * 3.6 - 1.2; }
void main() {
  vec2 p = uCam + (v - .5) * uRes / uK, uv = vec2(p.x / 20.4 + .5, .5 - p.y / 10.2);
  if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) { o = vec4(0, 0, 0, 1); return; }
  vec3 pig = texture(tPaint, uv).rgb; pig *= pig * (.2 + .8 * pig);                                      // about ^ 2.2
  vec4 A = dec(texture(tA, uv)), B = dec(texture(tB, uv)), C = dec(texture(tC, uv)), Dr = texture(tD, uv), D = dec(Dr), E = texture(tE, uv);
  float art = E.g, metal = E.r, warm = dot(B, vec4(uG[4], uG[5], uG[6], uG[7])) + dot(C, vec4(uG[8], uG[9], uG[10], uG[11])) + D.r * uG[12] + A.b * uG[2];
  vec3 c = A.r * uG[0] * vec3(.72, .98, 1.32) + A.g * uG[1] * (1. - art) * vec3(1.25, .8, .42) + warm * vec3(1.4, .95, .52) + (1. - art) * uG[0] * vec3(.022, .038, .064);
  if (uG[3] > .001) { float d = length(p - vec2(0., 3.86)), r = (d - uWave) / .7; c += A.a * uG[3] * (smoothstep(uWave + .3, uWave - 1.2, d) + 1.6 * exp(-r * r)) * vec3(1.7, .24, .09); }
  // the candle in your hand: it lights the carved surface from where it is, and what stands proud throws a shadow
  float held = 0.; vec2 dp = uPtr - p; float flat2 = dot(dp, dp);
  if (flat2 < 22.) {
    vec2 n2 = Dr.gb * 2. - 1.; vec3 n = vec3(n2, sqrt(max(.02, 1. - dot(n2, n2)))); float z = Dr.a * 3.6 - 1.2;
    vec3 L = vec3(dp, max(uDepth - z, .12)); float d2 = dot(L, L); L /= sqrt(d2); float nl = max(dot(n, L), 0.), nh = max(dot(n, normalize(L + vec3(0, 0, 1))), 0.); nh *= nh; nh *= nh; nh *= nh;
    float lit = nl * (1. - .45 * metal) + metal * (nh * .9 + nh * nh * nh * 2.6);
    ${steps ? `float sh = 0., j = texture(tNoise, gl_FragCoord.xy / 256.).r;
    for (int i = 0; i < ${steps}; i++) { float t = (float(i) + .3 + .7 * j) / ${steps}.; t = t * t * .9 + .02; sh = max(sh, smoothstep(.03, .22, high(p + dp * t) - mix(z + .03, uDepth, t)) * (1. - t * .6)); }
    lit *= 1. - .82 * sh;` : ''}
    held = uTaper / (d2 * .62 + .2) * smoothstep(22., 7., flat2); c += lit * held * vec3(1.55, .9, .4) * (1. - art);
  }
  // light goes on in a few tones, and pen strokes bridge them, as in an old engraving
  float l = dot(c, vec3(.3, .59, .11)) + 1e-4, k = l * (.82 + .18 * min(l, 2.)), t = k / (1. + k * .42), q = sqrt(t) * 5. + (E.b - .5) * 1.9 * (1. - .8 * smoothstep(.3, .95, t)) * smoothstep(0., .05, t), f = floor(q), s = (f + smoothstep(.25, .75, q - f)) / 5.;
  t = mix(t, s * s, .7); vec3 x = pig * c / l * t * 1.5; x *= mix(vec3(1.), vec3(1.1, 1., .8), smoothstep(.5, 3.5, l));
  // Blanche's painting: its sky burns slowly; by candlelight alone you find it bit by bit
  float sky = texture(tNoise, p * vec2(.035, .05) + vec2(uT * .002, -uT * .009)).g; x += art * pig * (uG[1] * (.82 + .36 * sky) + min(held * .5, 1.1) * vec3(1.1, .92, .7));
  vec2 e = smoothstep(vec2(10.15, 5.1), vec2(7.6, 4.98), abs(p)), w = v - .5; x *= e.x * e.y * (1. - .5 * smoothstep(.35, .95, length(w * vec2(1.15, 1.2))));
  o = vec4(sqrt(clamp(x, 0., 1.)) * .94 + x * .06, 1.);
}`;

// loose pieces: each light's share side by side, the outline in the last tile
const CENSER = HEAD + `
in vec2 v; out vec4 o; uniform sampler2D tTiles; uniform float uS[6], uFlip, uShade;
vec3 at(float i, vec2 q) { vec3 c = texture(tTiles, vec2((i + clamp(q.x, .006, .994)) / 7., 1. - q.y)).rgb; return c * c; }
void main() {
  vec2 q = vec2(mix(v.x, 1. - v.x, uFlip), v.y); float a = texture(tTiles, vec2((6. + clamp(q.x, .006, .994)) / 7., 1. - q.y), uShade * 3.).r;
  if (uShade > 0.) { o = vec4(0, 0, 0, a * uShade * .6); return; }
  vec3 c = at(0., q) * uS[0] + at(1., q) * uS[1] + at(2., q) * uS[2] + at(3., q) * uS[3] + at(4., q) * uS[4] + at(5., q) * uS[5]; o = vec4(sqrt(min(c, vec3(a))) * sqrt(a), a);
}`;
const TAPER = HEAD + `
in vec2 v; out vec4 o; uniform sampler2D tTiles; uniform float uOwn, uRoom, uShade;
void main() {
  vec2 q = vec2(clamp(v.x, .006, .994), 1. - v.y); float a = texture(tTiles, vec2((2. + q.x) / 3., q.y), uShade * 3.).r; if (uShade > 0.) { o = vec4(0, 0, 0, a * uShade); return; }
  vec3 m = texture(tTiles, vec2(q.x / 3., q.y)).rgb, n = texture(tTiles, vec2((1. + q.x) / 3., q.y)).rgb; vec3 c = m * m * uOwn + n * n * uRoom; o = vec4(sqrt(min(c, vec3(a))) * sqrt(a), a);
}`;

const FLAME = HEAD + `
in vec2 v; out vec4 o; uniform float uT, uSeed, uLife, uBend;
float vn(vec2 p) { return texture(tNoise, p / 64.).b; }
void main() {
  float t = floor(uT * 15.) / 15. + uSeed * 17.; vec2 p = (v - vec2(.5, .3)) * 2.4;                       // fifteen poses a second, like old sprite fire
  float y = p.y / (.62 + .5 * uLife), sway = (vn(vec2(t * 8., uSeed * 40.)) - .5) * .4 + uBend, x = p.x - sway * y * y - (vn(vec2(y * 7. - t * 11., uSeed * 37.)) - .5) * .16 * y;
  float h = .86 + .22 * vn(vec2(t * 15., uSeed * 11.)), u = y / h, w = .36 * pow(max(u + .06, 0.), .55) * pow(max(1. - u, 0.), .75);
  float d = abs(x) / (w + .0001), body = (u > -.05 && u < 1.) ? smoothstep(1., .78, d) : 0., mid = body * smoothstep(.74, .56, d + u * .25), core = body * smoothstep(.5, .3, d + abs(u - .3) * .7);   // three flat tones, laid in like paint
  vec3 c = vec3(.86, .3, .05) * body; c = mix(c, vec3(1., .68, .2), mid); c = mix(c, vec3(1., .95, .72), core); c = mix(c, vec3(.2, .26, .62) * body, smoothstep(.13, .0, u) * .75);
  o = vec4(c * smoothstep(0., .3, uLife), 0.);
}`;
const GLOW = HEAD + `in vec2 v; out vec4 o; uniform vec4 uTint; void main() { float d = max(1. - length(v * 2. - 1.), 0.); o = vec4(uTint.rgb * uTint.a * d * d * (.6 + .4 * d), 0.); }`;
const SMOKE = HEAD + `
in vec2 v; out vec4 o; uniform float uT, uSeed, uLean; uniform vec4 uTint;
void main() {
  float y = v.y, x = (v.x - .5) * 2.; x -= uLean * y * y + (texture(tNoise, vec2(uSeed, y * .05 - uT * .006)).g - .5) * 1.5 * y; float wide = .1 + .62 * y;
  vec2 q = vec2(x * .07 + uSeed, y * .12 - uT * .016), w = vec2(texture(tNoise, q).g, texture(tNoise, q + .37).b) - .5; float n = texture(tNoise, q * vec2(1.6, 1.) + w * .22).g;
  float curl = 1. - abs(n - .5) * 7., d = smoothstep(1., .1, abs(x) / wide) * (smoothstep(.1, .85, curl) * .75 + .3 * n); d *= smoothstep(0., .05, y) * smoothstep(1., .3, y);
  float a = clamp(d * uTint.a, 0., 1.); o = vec4(uTint.rgb * a * (.75 + .5 * n), a * .55);
}`;
const EMBER_V = `#version 300 es
in vec4 a; out float f; uniform vec2 uRes, uCam; uniform float uK;
void main() { f = a.w; gl_Position = vec4((a.xy - uCam) * uK * 2. / uRes, 0., 1.); gl_PointSize = max(1.5, a.z * uK); }`;
const EMBER_F = `#version 300 es
precision mediump float; in float f; out vec4 o; void main() { float d = length(gl_PointCoord - .5) * 2.; o = vec4(mix(vec3(.9, .22, .04), vec3(1., .8, .4), f) * smoothstep(1., .4, d) * min(f * 1.6, 1.), 0.); }`;
// film grain, laid over everything: multiplies by about one, twelve times a second somewhere else
const GRAIN = HEAD + `in vec2 v; out vec4 o; uniform vec2 uJump; uniform float uCell; void main() { o = vec4(vec3(texture(tNoise, gl_FragCoord.xy / uCell / 256. + uJump).r), 1.); }`;
const COPY = `#version 300 es
precision mediump float; in vec2 v; out vec4 o; uniform sampler2D tIn; void main() { o = texture(tIn, v).rrrr; }`;

// ------------------------------------------------------------------ a little WebGL
const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance' });
if (!gl) { root.classList.add('still'); return; }                                                       // no WebGL2: the finished shrine, as a picture
function program(vs, fs) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
  gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); let unit = 0;
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), name = a.name.replace('[0]', ''); u[name] = { l: gl.getUniformLocation(p, a.name), t: a.type, many: a.size > 1, unit: a.type === gl.SAMPLER_2D ? unit++ : 0 }; }
  return { p, u };
}
function use({ p, u }, vals) {
  gl.useProgram(p);
  for (const k in vals) {
    const q = u[k], x = vals[k]; if (!q) continue;
    if (q.t === gl.SAMPLER_2D) { gl.activeTexture(gl.TEXTURE0 + q.unit); gl.bindTexture(gl.TEXTURE_2D, x); gl.uniform1i(q.l, q.unit); }
    else if (q.t === gl.FLOAT) q.many ? gl.uniform1fv(q.l, x) : gl.uniform1f(q.l, x);
    else if (q.t === gl.FLOAT_VEC2) gl.uniform2fv(q.l, x); else gl.uniform4fv(q.l, x);
  }
}
const draw = () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
function wrap(mode, min = gl.LINEAR_MIPMAP_LINEAR) { for (const [k, x] of [[gl.TEXTURE_WRAP_S, mode], [gl.TEXTURE_WRAP_T, mode], [gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, x); }
async function picture(name, size) {
  const r = await fetch(src(name)); if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...(size ? { resizeWidth: size[0], resizeHeight: size[1], resizeQuality: 'high' } : {}) });
}
function upload(im, mips = true) { const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE, im); if (mips) gl.generateMipmap(gl.TEXTURE_2D); wrap(gl.CLAMP_TO_EDGE, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); im.close(); return t; }
function noiseTexture() {
  const n = 256, d = new Uint8Array(n * n * 4), cloud = seed => {
    const out = new Float32Array(n * n); let amp = 1, tot = 0;
    for (const cells of [8, 16, 32, 64]) { const g = Float32Array.from({ length: cells * cells }, () => Math.random()), s = n / cells; for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const X = x / s, Y = y / s, i = X | 0, j = Y | 0, f = t => t * t * (3 - 2 * t), a = f(X - i), b = f(Y - j), G = (u, w) => g[(w % cells) * cells + u % cells]; out[y * n + x] += amp * mix(mix(G(i, j), G(i + 1, j), a), mix(G(i, j + 1), G(i + 1, j + 1), a), b); } tot += amp; amp *= .55; }
    let lo = 9, hi = 0; for (const v of out) { lo = Math.min(lo, v); hi = Math.max(hi, v); } return out.map(v => (v - lo) / (hi - lo));
  }, a = cloud(), b = cloud();
  for (let i = 0; i < n * n; i++) { const g = (Math.random() + Math.random() + Math.random()) / 3; d[i * 4] = 255 * clamp(.5 + (g - .5) * .5); d[i * 4 + 1] = a[i] * 255; d[i * 4 + 2] = b[i] * 255; d[i * 4 + 3] = 255; }
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, n, n, 0, gl.RGBA, gl.UNSIGNED_BYTE, d); wrap(gl.REPEAT, gl.LINEAR); return t;
}

// ------------------------------------------------------------------ the shrine's state
const flames = LAY.flames.map((f, i) => ({ ...f, seed: (i * .6180339) % 1, life: 0, on: false })), gain = Object.fromEntries(LIGHTS.map(n => [n, 0])), censers = LAY.hooks.map(([x, y], i) => ({ x, y, side: i, a: i ? -.07 : .08, v: 0 }));
const sum = Object.fromEntries(CLUSTERS.map(c => [c, flames.filter(f => f.g === c).reduce((s, f) => s + f.s, 0)]));
const embers = Array.from({ length: 120 }, () => ({ life: 0 })), emberData = new Float32Array(120 * 4), cam = { x: 0, y: 0, k: 1 };
let T = 0, wave = 99, burst = 0, done = null, awake = false;
function wake() { awake = true; gain.wake = 5; wave = 0; burst = 110; for (const c of censers) c.v += (c.side ? -1 : 1) * .6; }
function spark(x, y, n, hot = 1) { for (const m of embers) { if (n <= 0) break; if (m.life > 0) continue; n--; Object.assign(m, { x, y, vx: rnd(-.7, .7) * hot, vy: rnd(.2, 1.3) * hot, life: 1, rate: rnd(.9, 1.8), s: rnd(.016, .034), q: rnd(0, 9) }); } }

// ------------------------------------------------------------------ the candle: an iron pan with a weight low down, so it mostly lands on its foot
const BIG = 1.22, STEP = -3.63, FLOOR = -4.9, GRAV = 15, COM = .2 * BIG, TIP = LAY.taper.tip * BIG - COM, INERTIA = .085 * BIG * BIG;
const LEDGES = [[STEP, 5.42], [FLOOR, 99]], FEET = [[-.28, 0], [.28, 0], [-.335, .08], [.335, .08], [-.09, .84], [.09, .84]].map(([x, y]) => [x * BIG, y * BIG - COM]);
const can = { x: 2.3, y: STEP + COM, a: 0, vx: 0, vy: 0, w: 0, held: false, gx: 0, gy: 0, tx: 0, ty: 0, ledge: STEP, gutter: 0, flare: 0, quiet: 0, shade: 1 };
const turn = (x, y, a) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)];
const flameAt = () => { const [x, y] = turn(0, TIP, can.a); return [can.x + x, can.y + y]; };
const ledgeBelow = () => { const low = Math.min(...FEET.map(([x, y]) => can.y + turn(x, y, can.a)[1])); for (const [y, half] of LEDGES) if (Math.abs(can.x) < half && low > y - .12) return y; return FLOOR; };
function grab(x, y, finger) {
  can.held = true; [can.gx, can.gy] = turn(x - can.x, y - can.y, -can.a); can.tx = x; can.ty = y; can.gx = clamp(can.gx, -.2, .2); can.gy = clamp(can.gy, -.15, .5); if (finger) { can.gx = 0; can.gy = -.25; }       // under a finger, hold it by the foot so the flame shows
  can.quiet = 0; can.flare = .6; root.classList.add('carrying');
}
function drop() { if (!can.held) return; can.held = false; can.vx = clamp(can.vx, -9, 9); can.w = clamp(can.w, -5, 5); can.vy = clamp(can.vy, -9, 8); can.ledge = ledgeBelow(); root.classList.remove('carrying'); }
function move(dt) {
  const half = canvas.width / 2 / cam.k - .35, L = cam.x - half, R = cam.x + half;
  if (can.held) {                                                  // hangs from the hand: follows at once, swings a little behind
    const [ox, oy] = turn(can.gx, can.gy, can.a), px = can.x, py = can.y, e = toward(dt, 26); let x = mix(px, can.tx - ox, e), y = mix(py, can.ty - oy, e); y = Math.max(y, FLOOR + COM);
    const ax = can.vx; can.x = x; can.y = y; const k = toward(dt, 22); can.vx = mix(can.vx, (x - px) / dt, k); can.vy = mix(can.vy, (y - py) / dt, k);
    can.w += (-can.a * 62 - can.w * 8.5 + (can.vx - ax) * 2.2 / Math.max(dt, .004) * .16) * dt; can.a = clamp(can.a + can.w * dt, -.75, .75); return;
  }
  if (can.quiet > .4) return;
  const n = 5, h = dt / n; let hit = 0;
  for (let s = 0; s < n; s++) {
    const lean = Math.atan2(Math.sin(can.a), Math.cos(can.a)); can.vy -= GRAV * h; can.w -= (Math.abs(lean) < 1.25 ? lean * 16 : 0) * h + can.w * 1.6 * h;       // the heavy foot pulls it upright
    can.x += can.vx * h; can.y += can.vy * h; can.a += can.w * h; const l = ledgeBelow(); if (l < can.ledge) can.ledge = l;
    if (can.x < L) { can.x = L; can.vx = Math.abs(can.vx) * .4; } if (can.x > R) { can.x = R; can.vx = -Math.abs(can.vx) * .4; }
    let deep = 0;
    for (const [fx, fy] of FEET) {
      const [rx, ry] = turn(fx, fy, can.a), pen = can.ledge - (can.y + ry); if (pen <= 0) continue; deep = Math.max(deep, pen);
      const vy = can.vy + can.w * rx, vx = can.vx - can.w * ry; if (vy >= 0) continue;
      const jn = -(1 + (vy < -1.5 ? .16 : 0)) * vy / (1 + rx * rx / INERTIA); can.vy += jn; can.w += rx * jn / INERTIA; hit = Math.max(hit, -vy);
      const jt = clamp(-vx / (1 + ry * ry / INERTIA), -.55 * jn, .55 * jn); can.vx += jt; can.w -= ry * jt / INERTIA;
    }
    can.y += deep * .6; if (deep) { can.w *= 1 - 7 * h; can.vx *= 1 - 5 * h; }
  }
  if (hit > 2) { can.gutter = Math.min(1, hit / 9); const [x, y] = flameAt(); spark(x, y, Math.round(hit * 1.5)); }
  can.quiet = Math.abs(can.vx) + Math.abs(can.vy) + Math.abs(can.w) * .3 < .22 ? can.quiet + dt : 0; if (can.quiet > .4) { can.vx = can.vy = can.w = 0; if (Math.abs(can.a) < .06) can.a = 0; }
}

// the hand: press to take the candle, let go to drop it. With the keyboard: Enter or Space takes and drops, the arrows carry
const toShrine = e => [cam.x + (e.clientX - innerWidth / 2) * pxr / cam.k, cam.y - (e.clientY - innerHeight / 2) * pxr / cam.k], keys = new Set(); let finger = null;
button.addEventListener('pointerdown', e => { if (e.button || can.held) return; e.preventDefault(); button.setPointerCapture(e.pointerId); finger = e.pointerId; grab(...toShrine(e), e.pointerType === 'touch'); screenAt = [e.clientX, e.clientY]; });
button.addEventListener('pointermove', e => { if (e.pointerId === finger) screenAt = [e.clientX, e.clientY]; });
for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) button.addEventListener(n, e => { if (e.pointerId === finger) { finger = null; screenAt = null; drop(); } });
button.addEventListener('contextmenu', e => e.preventDefault());
button.addEventListener('keydown', e => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (e.repeat) return; can.held ? (keys.clear(), drop()) : grab(can.x, can.y + .2); }
  else if (e.key === 'Escape') { keys.clear(); drop(); } else if (e.key.startsWith('Arrow')) { e.preventDefault(); if (!can.held) grab(can.x, can.y + .2); keys.add(e.key); }
});
button.addEventListener('keyup', e => keys.delete(e.key)); button.addEventListener('blur', () => { keys.clear(); if (finger === null) drop(); });
let screenAt = null;

// ------------------------------------------------------------------ size
let pxr = 1, scale = 1, steps = 8;
function resize() {
  const most = Math.sqrt(3.4e6 / (innerWidth * innerHeight)); pxr = Math.min(devicePixelRatio || 1, 2, Math.max(most, .75)) * scale;      // never more than 3.4 million pixels
  canvas.width = Math.max(2, Math.round(innerWidth * pxr)); canvas.height = Math.max(2, Math.round(innerHeight * pxr)); cam.k = Math.min(canvas.height / 10.2, canvas.width / (canvas.width < canvas.height ? 7.6 : 11.9));
}
addEventListener('resize', resize);

// ------------------------------------------------------------------ go
async function start() {
  const small = Math.min(innerWidth, innerHeight) * Math.min(devicePixelRatio || 1, 2) < 900 || (navigator.deviceMemory || 8) <= 2;       // phones and small screens: smaller pictures, a quarter of the memory
  const P = { scene: program(FULL, SCENE(steps)), censer: program(QUAD, CENSER), taper: program(QUAD, TAPER), flame: program(QUAD, FLAME), glow: program(QUAD, GLOW), smoke: program(QUAD, SMOKE), ember: program(EMBER_V, EMBER_F), grain: program(FULL, GRAIN), copy: program(FULL, COPY) };
  const quad = gl.createVertexArray(); gl.bindVertexArray(quad); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const sparks = gl.createVertexArray(), sparkBuf = gl.createBuffer(); gl.bindVertexArray(sparks); gl.bindBuffer(gl.ARRAY_BUFFER, sparkBuf); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0); gl.bindVertexArray(quad);
  gl.disable(gl.DEPTH_TEST); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);

  const [W, H] = small ? [1020, 510] : [2040, 1020], noise = noiseTexture(), packs = []; const fb = gl.createFramebuffer();
  for (let i = 0; i < CHANNELS.length; i += 4) { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(W)) + 1, gl.RGBA8, W, H); wrap(gl.CLAMP_TO_EDGE); packs.push(t); }
  const main = picture('paint', small ? [2040, 1020] : null), loose = ['censer', 'taper'].map(n => picture(n));
  await Promise.all(CHANNELS.map(async (n, i) => {                  // each grey picture goes into one colour channel, as it arrives
    const im = await picture(n, small ? [W, H] : null), t = upload(im, false); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, packs[i >> 2], 0); gl.viewport(0, 0, W, H);
    gl.colorMask(...[0, 1, 2, 3].map(c => c === i % 4)); gl.disable(gl.BLEND); use(P.copy, { tIn: t }); draw(); gl.colorMask(true, true, true, true); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteTexture(t);
  }));
  gl.activeTexture(gl.TEXTURE0); for (const t of packs) { gl.bindTexture(gl.TEXTURE_2D, t); gl.generateMipmap(gl.TEXTURE_2D); } gl.deleteFramebuffer(fb);
  const tex = { tPaint: upload(await main), tNoise: noise, tA: packs[0], tB: packs[1], tC: packs[2], tD: packs[3], tE: packs[4] }, censerTex = upload(await loose[0]), taperTex = upload(await loose[1]);
  resize(); if (query.has('lit')) { flames.forEach(f => { f.on = true; f.life = 1; }); awake = true; Object.assign(gain, { moon: 1, glass: 1, crown: 1, wake: .4 }); }
  root.classList.add('ready');

  let last = performance.now(), slow = 0, seen = 0, drawn = 0, spot = flameAt(), glint = 0; const G = new Float32Array(13), S = new Float32Array(6);
  function frame(now) {
    requestAnimationFrame(frame); const idle = !can.held && can.quiet > .4 && burst <= 0 && wave > 12; if (idle && now - drawn < 30) return;                             // at rest, thirty pictures a second are plenty
    const raw = (now - last) / 1000; last = drawn = now; const dt = Math.min(raw, 1 / 20); T += dt;
    if (!idle && raw < .25 && ++seen > 20) { slow = mix(slow || raw, raw, .06); if (seen > 50 && slow > 1 / 40) { seen = slow = 0; if (steps) { steps = 0; P.scene = program(FULL, SCENE(0)); } else if (scale > .45) { scale *= .82; resize(); } } }       // a slow machine first loses the shadows, then some pixels
    const live = still ? 0 : 1;

    // carry, fall, look along
    if (can.held) { if (screenAt) [can.tx, can.ty] = toShrine({ clientX: screenAt[0], clientY: screenAt[1] }); const s = 3.4 * dt; if (keys.has('ArrowLeft')) can.tx -= s; if (keys.has('ArrowRight')) can.tx += s; if (keys.has('ArrowUp')) can.ty += s; if (keys.has('ArrowDown')) can.ty -= s; can.ty = clamp(can.ty, -4.8, 4.9); can.tx = clamp(can.tx, -8, 8); }
    const halfW = canvas.width / 2 / cam.k, room = Math.max(0, 6.1 - halfW), want = room ? clamp(cam.x + Math.sign(can.x - cam.x) * Math.max(0, Math.abs(can.x - cam.x) - halfW * .45), -room, room) : 0; cam.x += (want - cam.x) * toward(dt, 3); if (Math.abs(cam.x) < .001) cam.x = 0;        // a narrow screen follows the candle sideways
    move(dt); const from = spot; spot = flameAt(); can.gutter = Math.max(0, can.gutter - dt * 1.4); can.flare = Math.max(0, can.flare - dt * 1.6);

    // the flame passes to every wick it touches
    const sx = spot[0] - from[0], sy = spot[1] - from[1], ss = sx * sx + sy * sy; let burning = 0;
    for (const f of flames) {
      if (!f.on) { const t = ss ? clamp(((f.x - from[0]) * sx + (f.z - from[1]) * sy) / ss) : 1, dx = f.x - from[0] - sx * t, dy = f.z + .03 - from[1] - sy * t; if (dx * dx + dy * dy < .062) { f.on = true; f.life = .05; can.flare = Math.max(can.flare, .35); spark(f.x, f.z + .08, 5, .7); } }
      if (f.on) burning++; f.life += ((f.on ? 1 : 0) - f.life) * toward(dt, 3.2);
    }
    const lit = burning / flames.length; if (burning === flames.length && !awake) { done = done ?? T + 1.1; if (T > done) wake(); }

    // how strong each light is. It flickers in steps, like the flames
    const ease = (k, to, r) => gain[k] += (to - gain[k]) * toward(dt, r); ease('moon', awake ? 1 : .15 + .42 * lit, awake ? .9 : 1.2); ease('glass', awake ? 1 : lit * lit * .5, awake ? 1.3 : 1); ease('crown', awake ? 1 : lit * .3, awake ? 1.1 : 1);
    if (awake) gain.wake = .4 + (gain.wake - .4) * Math.exp(-dt * .55); wave += dt * 6.5; for (const c of CLUSTERS) { gain[c] = 0; } for (const f of flames) gain[f.g] += f.life * f.s / sum[f.g];
    const st = Math.floor(T * 15) / 15, jig = s => live * .06 * (Math.sin(st * 9.1 + s) + Math.sin(st * 14.3 + s * 2)) * .5 + live * .03 * Math.sin(T * 1.7 + s); LIGHTS.forEach((n, i) => G[i] = gain[n] * (i > 3 || i === 2 ? 1 + jig(i * 2.7) : 1));
    for (const c of censers) { c.v += (-Math.sin(c.a) * 3.6 - c.v * .1 + live * .085 * Math.sin(T * 1.83 + c.side * 2.2) * (1 + .5 * Math.sin(T * .31 + c.side))) * dt; c.a = clamp(c.a + c.v * dt, -.5, .5); }

    // the picture
    const view = { tNoise: noise, uRes: [canvas.width, canvas.height], uCam: [cam.x, cam.y], uK: cam.k, uT: T }, strength = (1 - .6 * can.gutter) * (1 + .35 * can.flare) * (1 + jig(3) * 1.4);
    gl.viewport(0, 0, canvas.width, canvas.height); gl.disable(gl.BLEND); use(P.scene, { ...view, ...tex, uG: G, uWave: wave, uTaper: 2.1 * strength, uPtr: spot, uDepth: can.held ? 1.75 : 1.6 }); draw();
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const all = CLUSTERS.reduce((s, c) => s + gain[c], 0) / CLUSTERS.length, part = side => ['a', 'b', 'c', 'd', 'e'].reduce((s, c) => s + (gain[side + c] || 0), 0) / (side === 'L' ? 5 : 4);
    for (const c of censers) {
      const near = part(c.side ? 'R' : 'L'), dx = spot[0] - c.x, dy = spot[1] - c.y + 1.9, hand = .9 * strength / (1 + dx * dx + dy * dy); S.set([gain.moon * .9, gain.glass * 1.2, near * 1.2 + hand, part(c.side ? 'L' : 'R') * .7 + gain.crown * .4, gain.wake * .8, (.16 + .84 * all) * (1 + jig(c.side * 5 + 20))]);
      const q = { ...view, tTiles: censerTex, uFlip: c.side, uS: S, uSize: [1.2, 3], uPivot: [.5, 2.95 / 3], uAng: c.a }; use(P.censer, { ...q, uShade: .8 * (.3 + .7 * all), uAt: [c.x + (c.side ? .28 : -.28), c.y - .14] }); draw(); use(P.censer, { ...q, uShade: 0, uAt: [c.x, c.y] }); draw();
    }
    const glow = (x, y, r, a, red) => { use(P.glow, { ...view, uAt: [x, y], uSize: [r * 2, r * 2], uPivot: [.5, .5], uAng: 0, uTint: red ? [1, .16, .04, a] : [1, .5, .16, a] }); draw(); };
    const fire = (x, y, s, life, seed, bend) => { use(P.flame, { ...view, uAt: [x, y], uSize: [.78 * s, .78 * s], uPivot: [.5, .3], uAng: 0, uSeed: seed, uLife: life, uBend: bend }); draw(); };
    const screen = () => gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_COLOR), left = flames.length - burning; glint += ((left && left <= 4 ? 1 : 0) - glint) * toward(dt, 1.5); screen();
    for (const f of flames) { const dx = f.x - spot[0], dy = f.z - spot[1], near = Math.exp(-(dx * dx + dy * dy) / .3);
      if (f.on) { glow(f.x, f.z + .12, .95 * f.s, .34 * f.life * (1 + jig(f.seed * 40)), 0); fire(f.x, f.z - .02, f.s, f.life, still ? .4 : f.seed, clamp(-dx * near * .8, -.4, .4)); } else if (glint > .02) glow(f.x, f.z + .02, .13, glint * (.45 + .25 * Math.sin(T * 2.2 + f.seed * 9)), 1); }       // the last few unlit wicks smoulder, so you can find them
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (!still) for (const c of censers) { const x = c.x + Math.sin(c.a) * 1.55, y = c.y - Math.cos(c.a) * 1.55, b = .12 + .5 * all + .2 * gain.crown; use(P.smoke, { ...view, uAt: [x, y], uSize: [2.5, 3.9], uPivot: [.5, 0], uAng: 0, uSeed: c.side * .43 + .11, uLean: -c.v * .9, uTint: [.5 * b + .03, .43 * b + .035, .36 * b + .045, .85] }); draw(); }
    // your candle, in front of it all
    const q = { ...view, tTiles: taperTex, uSize: [1.2 * BIG, 1.5 * BIG], uPivot: [.5, (LAY.taper.foot + COM / BIG) / 1.5], uAng: can.a }; can.shade += ((can.held ? 1 : .25) - can.shade) * toward(dt, 8);
    use(P.taper, { ...q, uShade: .4, uAt: [can.x - .1 * can.shade, can.y - .16 * can.shade] }); draw(); use(P.taper, { ...q, uShade: 0, uOwn: 1.9 * strength, uRoom: .25 + .9 * gain.moon, uAt: [can.x, can.y] }); draw();
    screen(); glow(spot[0], spot[1] + .12, 1.9, .2 * strength, 0); glow(spot[0], spot[1] + .12, .7, .42 * strength, 0); fire(spot[0], spot[1] - .02, 1.3 + .2 * can.flare, Math.max(.25, 1 - can.gutter * .7), still ? .4 : .77, clamp(-can.vx * .07, -.6, .6));

    if (gain.wake > .5) { const g = Math.min(1, (gain.wake - .5) * .35); glow(0, 3.86, 3.4, g * .5, 1); glow(0, 3.86, 1, g, 1); }

    let n = 0; if (!still || burst > 0) for (const m of embers) {
      if (m.life <= 0) { if (burst > 0 || Math.random() < dt * .02 * gain.glass) { const b = burst > 0; if (b) burst--; const a = rnd(0, 6.28); Object.assign(m, b && Math.random() < .6 ? { x: .6 * Math.cos(a), y: 3.86 + .6 * Math.sin(a), vx: Math.cos(a) * rnd(.4, 2), vy: Math.sin(a) * rnd(.3, 1.6) + .3 } : { x: rnd(-3, 3), y: rnd(-.8, 1.2), vx: rnd(-.12, .12), vy: rnd(.15, .5) }, { life: 1, rate: rnd(.14, .34), s: rnd(.018, .04), q: rnd(0, 9) }); } else continue; }
      m.life -= dt * m.rate; m.vx += (Math.sin(T * 1.3 + m.q + m.y * 2) * .35 - m.vx * .9) * dt; m.vy += (.42 - m.vy) * .8 * dt; m.x += m.vx * dt; m.y += m.vy * dt; emberData.set([m.x, m.y, m.s, clamp(Math.min(1, (1 - m.life) * 12) * Math.sqrt(Math.max(m.life, 0)) * (.65 + .35 * Math.sin(T * 11 + m.q * 5)))], n++ * 4);
    }
    if (n) { gl.bindVertexArray(sparks); gl.bindBuffer(gl.ARRAY_BUFFER, sparkBuf); gl.bufferData(gl.ARRAY_BUFFER, emberData, gl.DYNAMIC_DRAW); use(P.ember, view); gl.drawArrays(gl.POINTS, 0, n); gl.bindVertexArray(quad); }
    const j = Math.floor(T * 12) * live; gl.blendFunc(gl.DST_COLOR, gl.SRC_COLOR); use(P.grain, { tNoise: noise, uJump: [(j * .6180339) % 1, (j * .7548777) % 1], uCell: Math.max(1, pxr * .8) }); draw();

    const [bx, by] = turn(.04, .32, can.a), k = cam.k / pxr; button.style.transform = `translate(${(innerWidth / 2 + (can.x + bx - cam.x) * k).toFixed(1)}px, ${(innerHeight / 2 - (can.y + by - cam.y) * k).toFixed(1)}px) translate(-50%, -50%) rotate(${(-can.a).toFixed(3)}rad)`; button.style.width = `${Math.max(44, .95 * BIG * k).toFixed(0)}px`; button.style.height = `${Math.max(64, 1.4 * BIG * k).toFixed(0)}px`;
  }
  requestAnimationFrame(frame);
  window.shrine = { can, flames, gain, cam, censers, wake, grab, drop, get awake() { return awake; }, get scale() { return scale; }, get steps() { return steps; }, get pixels() { return [canvas.width, canvas.height]; } };
}
const giveUp = e => { console.error(e); root.classList.add('still'); };
canvas.addEventListener('webglcontextlost', () => root.classList.add('still'));
start().catch(giveUp);
})();
