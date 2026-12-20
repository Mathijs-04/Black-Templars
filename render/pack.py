"""Turns the raw renders into the page's pictures, painted rather than photographed.

    python pack.py [render dir] [--preview out.png]      writes ../img/*.webp and ../layout.js

The page multiplies two things: one colour picture (paint.webp: pigment, inked creases, edges picked out by brush) and how much
light falls where (one small grey picture per light). Surfaces are roughened here, and lit from where each light stands, the way
the Slate & Gilt panel of the Playground is: crisp carved relief under a raking light, not smooth computer lighting."""
import sys, json, pathlib
import numpy as np, OpenEXR
from PIL import Image
from scipy import ndimage as ndi
from brush import weights, paint

args = [a for a in sys.argv[1:] if a != '--preview']; PREVIEW = args.pop() if '--preview' in sys.argv else None
D = pathlib.Path(args[0] if args else 'cache'); O = pathlib.Path(__file__).parent.parent / 'img'; F = np.float32
LAY = json.loads((D / 'layout.json').read_text()); W, H, MID = LAY['W'], LAY['H'], LAY['MID']
CLUSTERS = ['La', 'Lb', 'Lc', 'Ld', 'Le', 'Ra', 'Rb', 'Rd', 'Re']; LIGHTS = ['moon', 'glass', 'crown', 'wake'] + CLUSTERS
TOP = 6.0                                                          # the strongest light kept; stored as (light / TOP) ** (1 / 2.4)
G = ndi.gaussian_filter
step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lum = lambda c: c @ np.array([.3, .59, .11], F)


def load(p): c = OpenEXR.File(str(D / p)).channels(); return (c['RGBA'] if 'RGBA' in c else c['RGB']).pixels.astype(F)


ch = OpenEXR.File(str(D / 'maps.exr')).channels()
pick = lambda n: next(v.pixels for k, v in ch.items() if k.endswith(n)).astype(F)
N = np.stack([pick('Normal.' + a) for a in 'XYZ'], -1); P = np.stack([pick('Position.' + a) for a in 'XYZ'], -1); KIND = np.rint(pick('IndexMA.X')).astype(int)
ALB = pick('DiffCol')[..., :3]; GLO = pick('GlossCol')[..., :3]
h, w = KIND.shape; PX = w / W; u = PX / 200                        # u: sizes below are in pixels of the full 4080-wide render
yy, xx = np.mgrid[0:h, 0:w].astype(F); X = (xx + .5) / PX - W / 2; Y = H / 2 - (yy + .5) / PX
art = (np.abs(P[..., 1] - .34) < .006) & (P[..., 2] > -1.4) & (np.abs(P[..., 0]) < 3.2); art = G(ndi.binary_opening(art, iterations=2).astype(F), .8)
rng = np.random.default_rng(4)


def noise(size, octaves=4, gain=.55, stretch=(1, 1)):
    """Smooth noise, about -1..1; size in full-render pixels."""
    out = np.zeros((h, w), F); a = 1; tot = 0
    for _ in range(octaves):
        sy, sx = max(size * u * stretch[1], .6), max(size * u * stretch[0], .6); g = rng.standard_normal((int(h / sy) + 4, int(w / sx) + 4)).astype(F)
        out += a * ndi.map_coordinates(g, [yy / sy + 1, xx / sx + 1], order=3, mode='wrap'); tot += a * a; a *= gain; size /= 2
    return out / np.sqrt(tot)


soft = lambda k: np.clip(G(np.isin(KIND, k).astype(F), .7), 0, 1)
stone, gold, iron, bone, wax, cloth = (soft([i]) * (1 - art) for i in range(1, 7)); metal = np.maximum(gold, iron)

# ---------------------------------------------------------------- the surface, cut by hand: chisel marks, pits, hammer blows
chisel = np.abs(noise(15, 3, .6, (1.5, .8))); pits = step(noise(9, 2), 1.15, 1.7); grit = noise(5.5, 2); noise_like = noise(60, 2); hammer = noise(13, 2, .5); streak = noise(10, 3, .6, (.6, 4)); strokes = noise(30, 3, .6, (2.2, .55))

# ---------------------------------------------------------------- ornament, cut into every flat face of stone that is big enough to hold it
depth0 = np.where(np.isfinite(P[..., 1]), P[..., 1], 1.2).astype(F); n0 = N / (np.linalg.norm(N, axis=2, keepdims=True) + 1e-6)
level = G(depth0, 1 * u); steep = np.hypot(*np.gradient(depth0)) * PX; facing = (np.abs(n0[..., 0]) < .3) & (np.abs(n0[..., 2]) < .3) & (KIND == 1) & (steep < .5) & (art < .5)
facing = ndi.binary_opening(ndi.binary_closing(facing, iterations=max(1, round(2 * u))), iterations=max(1, round(3 * u))); lab, count = ndi.label(facing); inset = ndi.distance_transform_edt(facing).astype(F) / u       # how far from the rim, in full-render pixels
groove = lambda d, wide: np.exp(-(d / wide) ** 2)                  # a V-cut along the line d = 0
tri = lambda t: np.abs((t / (2 * np.pi)) % 1 - .5) * 2
cut = np.zeros((h, w), F); raised = np.zeros((h, w), F); fx, fy = xx / u, yy / u; gl = np.random.default_rng(12)


def glyphs(px, py, seed):                                          # a script nobody can read: a few straight strokes and a dot or ring per sign
    cw, chh = 25., 40.; row = np.floor(py / chh); col_ = np.floor(px / cw); a, b = px - col_ * cw, py - row * chh; key = (col_.astype(int) * 92821 + row.astype(int) * 68917 + seed * 7919) & 0xffff; out = np.zeros_like(px)
    pts = np.array([[5, 6], [12, 6], [19, 6], [5, 18], [12, 18], [19, 18], [5, 31], [12, 31], [19, 31]], F); tab = gl.integers(0, 9, (0x10000, 4, 2))
    for q in range(4):
        A, B = pts[tab[key, q, 0]], pts[tab[key, q, 1]]; d = B - A; t = np.clip(((a - A[..., 0]) * d[..., 0] + (b - A[..., 1]) * d[..., 1]) / ((d ** 2).sum(-1) + 1e-3), 0, 1); out = np.maximum(out, groove(np.hypot(a - A[..., 0] - d[..., 0] * t, b - A[..., 1] - d[..., 1] * t), 1.7) * ((d ** 2).sum(-1) > 1))
    return out * ((key % 9) > 0)


def tracery(px, py, pitch):                                        # a net of lozenges with a four-leafed flower in each
    a, b = (px + py) / pitch, (px - py) / pitch; net = groove((np.abs(a - np.round(a))) * pitch * .7, 2.0) + groove((np.abs(b - np.round(b))) * pitch * .7, 2.0); qa, qb = a - np.floor(a) - .5, b - np.floor(b) - .5
    X_, Y_ = (qa + qb) * pitch / 2, (qa - qb) * pitch / 2; r, th = np.hypot(X_, Y_), np.arctan2(Y_, X_); leaf = pitch * .27 * np.abs(np.cos(2 * th)) ** .6; return np.minimum(net, 1), step(leaf - r, -1.5, 2.5) * step(r, pitch * .035, pitch * .06), groove(r - leaf, 1.7) * (r > 3)


def braid(px, py, mid, amp, pitch):                                # two cords plaited together
    t = px / pitch * 2 * np.pi; y1, y2 = np.sin(t) * amp, -np.sin(t) * amp; w1 = step(amp * .42 - np.abs(py - mid - y1), -1, 2); w2 = step(amp * .42 - np.abs(py - mid - y2), -1, 2); over1 = np.cos(t) > 0
    g = np.where(over1, np.maximum(groove(np.abs(py - mid - y1) - amp * .42, 1.8), groove(np.abs(py - mid - y2) - amp * .42, 1.8) * (1 - w1)), np.maximum(groove(np.abs(py - mid - y2) - amp * .42, 1.8), groove(np.abs(py - mid - y1) - amp * .42, 1.8) * (1 - w2))); return g, np.maximum(w1, w2)


tooled = np.zeros((h, w), F)
for i, sl in enumerate(ndi.find_objects(lab), 1):
    if sl is None: continue
    hh, ww = (sl[0].stop - sl[0].start) / u, (sl[1].stop - sl[1].start) / u; m = lab[sl] == i; area = m.sum() / u / u
    if area < 900 or min(hh, ww) < 16: continue
    d = inset[sl]; px, py = fx[sl] - fx[sl].min(), fy[sl] - fy[sl].min(); wall = np.median(depth0[sl][m]) > .45; deep = d.max(); c = np.zeros_like(d); r_ = np.zeros_like(d)
    if wall:                                                       # the masonry: each block dressed with its own slant of the chisel; now and then one carries writing
        ang = gl.uniform(.5, 1.1) * gl.choice([-1, 1]); tooled[sl] += m * (tri((px * np.cos(ang) + py * np.sin(ang)) / 9.5 * 2 * np.pi + noise_like[sl] * 2.2) - .5) * step(d, 9, 14); c = groove(d - 10, 1.8) * .8
        if gl.random() < .34 and hh > 90 and ww > 150: c = np.maximum(c, glyphs(px - 24, py - 22, i) * (d > 24) * (np.abs(py - hh / 2) < (hh / 2 - 22)) * .85)
    else:
        c = groove(d - 8, 2.0)
        if deep > 34: c = np.maximum(c, groove(d - 14, 1.6) * .8)
        if hh < 78 and ww > 160: g, b_ = braid(px, py, hh / 2, max(hh * .2, 5), max(hh * 1.1, 34)); k = d > 13 if hh > 46 else d > 8; c = np.maximum(c, g * k); r_ = b_ * k * .5
        elif deep > 20:
            net, petal, rim = tracery(px - ww / 2, py - hh / 2, 62. if deep > 60 else 44.); k = step(d, 17, 21); c = np.maximum(c, np.maximum(net * .8, rim) * k); r_ = petal * k * .55
    cut[sl] = np.maximum(cut[sl], c * m); raised[sl] += r_ * m
worn = step(noise(170, 3), -1.5, -.2); cut *= .35 + .65 * worn; raised *= .4 + .6 * worn                             # rubbed away in places
crack = np.abs(noise(230, 5, .62)); crack = step(crack, .022, .006) * step(noise(300, 2), .75, 1.2) * np.isin(KIND, (1, 4)); chips = step(noise(22, 3, .6), .95, 1.25) * np.exp(-inset / 7) * facing
height = stone * (cut * -6.4 + raised * 5.6 + tooled * 2.1 - crack * 4.5 - chips * 5) + stone * (chisel * 1.9 + strokes * 1.1 + grit * .3 - pits * 2.0) + gold * (hammer * 1.0 + grit * .3) + iron * (hammer * .8 + grit * .6 - pits * 1.2) + bone * (grit * .5 + hammer * .4) + wax * (streak * .7) + cloth * grit * .45
height = G(height, .55 * max(u, .5)); gy, gx = np.gradient(height); bump = np.stack([-gx, gy], -1) / max(u, .4) * .5
n = N / (np.linalg.norm(N, axis=2, keepdims=True) + 1e-6); flat = np.stack([n[..., 0], n[..., 2]], -1); rough = flat + bump
rough /= np.maximum(1, np.linalg.norm(rough, axis=2, keepdims=True) / .97)

# ---------------------------------------------------------------- form: what stands proud (edges) and what lies deep (creases)
depth = np.where(np.isfinite(P[..., 1]), P[..., 1], 1.2).astype(F); near = -np.clip(depth, -2.4, 1.2)                   # bigger is closer
def proud(r, cap): d = np.clip(near - G(near, r * u), -cap, cap) / cap; return np.clip(d, 0, 1), np.clip(-d, 0, 1)
e1, c1 = proud(3.2, .05); e2, c2 = proud(9, .16); e3, c3 = proud(30, .5)
bend = np.clip(sum(np.gradient(G(flat[..., i], .9 * u), axis=1 - i)[...] * (1 if i == 0 else -1) for i in (0, 1)) / u * 5, -1, 1)          # convex is positive
brush = step(noise(26, 3, .6, (1.4, 1)), -1.1, .5)                  # the brush runs dry here and there
edge = np.clip(np.maximum(e1 * .9, np.clip(bend, 0, 1) * .95) + e2 * .25, 0, 1) * (.35 + .65 * brush)
ink = np.clip(np.maximum(c1 * 1.15, np.clip(-bend, 0, 1) * .85) + c2 * .55 + c3 * .25, 0, 1) * (.75 + .25 * brush)
ink = np.clip(ink + stone * (cut * .62 + crack * .9 + chips * .35), 0, 1); lip = np.clip(np.roll(cut, (-round(2.6 * u) or -1, -round(2.6 * u) or -1), (0, 1)) - cut, 0, 1); edge = np.clip(edge + stone * (lip * .5 + raised * .35), 0, 1)
hollow = np.clip(1 - 1.25 * proud(16, .25)[1] - 1.1 * proud(60, .7)[1] - .6 * proud(150, 1.0)[1], .12, 1)          # what lies deep stays dark, whatever lights it

# ---------------------------------------------------------------- pigment
L = {'glass': load('paint.exr')[..., :3], **{g: load(f'{g}.exr')[..., :3] for g in LIGHTS if g != 'glass'}}
guide = sum(lum(v) for g, v in L.items() if g != 'wake'); ws = weights(guide, max(2, round(3 * u)))
raw = np.clip(ALB + GLO * np.maximum(metal, .0)[..., None], 0, 1); raw = paint(raw, ws, max(2, round(3 * u)), .9)
tone = np.clip(lum(raw), 1e-3, 1); cloud = noise(150, 3, .6); warm = noise(90, 3)
def pig(rgb, amt, k): return np.array(rgb, F) * (np.clip(tone / k, .35, 1.9) ** amt)[..., None]
def over(base, col, m): return base + (col - base) * np.clip(m, 0, 1)[..., None]
col = raw.copy()
slate = pig((.105, .165, .25), .6, .085); slate = over(slate, slate * np.array((1.5, 1.02, .62), F), step(warm, .5, 1.6) * .7); slate = over(slate, slate * np.array((.72, .86, 1.12), F), step(-cloud, .1, 1.3) * .7)
col = over(col, slate * (1 + .1 * strokes - .25 * pits)[..., None], stone)
gilt = pig((.95, .55, .1), .95, .42); gilt = over(gilt, np.array((.34, .145, .035), F), step(warm + grit * .35, .35, 1.5) * .55); gilt = over(gilt, np.array((.05, .16, .14), F), ink * step(cloud, .3, 1.3) * .4)   # tarnish, and verdigris in the creases
col = over(col, gilt, gold)
steel = pig((.24, .275, .32), .7, .16); steel = over(steel, np.array((.26, .095, .035), F), step(warm + hammer * .4, .7, 1.7) * .7); col = over(col, steel, iron)
col = over(col, pig((.74, .6, .37), .85, .42), bone); col = over(col, pig((.5, .38, .235), 1.2, .5) * (1 + .16 * streak)[..., None], wax); col = over(col, raw ** .92 * np.array((1.12, 1.02, .9), F), cloth)
line = over(np.zeros_like(col), np.stack([col[..., 0] * .06 + .006, col[..., 1] * .06 + .006, col[..., 2] * .09 + .011], -1), np.ones_like(tone))   # ink is a near-black blue, never pure black
k_ink = ink * (1 - art); col = over(col, line, k_ink * .93)
hi = stone[..., None] * np.array((.46, .62, .78), F) + gold[..., None] * np.array((1.0, .86, .42), F) + iron[..., None] * np.array((.66, .72, .78), F) + bone[..., None] * np.array((.97, .88, .66), F) + wax[..., None] * np.array((.92, .8, .56), F) + cloth[..., None] * np.clip(raw * 2.1 + .05, 0, 1)
col = over(col, hi, edge * (1 - k_ink) * (stone * .62 + gold * .85 + iron * .75 + bone * .6 + wax * .35 + cloth * .3))
picture = L['glass'] ; pk = np.percentile(lum(picture)[art > .9], 99.5); picture = np.clip(picture / pk, 0, 1); col = col * (1 - art[..., None]) + picture * art[..., None]     # Blanche's painting stays exactly as he painted it
col = np.clip(col, .0015, 1)

# ---------------------------------------------------------------- light: how much of each lamp arrives, over the roughened surface
base = np.maximum(G(lum(raw), .6), .012); r = max(2, round(4 * u)); out = {}
where = {g: np.mean([[f['x'], f['z'] + .1] for f in LAY['flames'] if f['g'] == g], 0) for g in CLUSTERS}; where.update(moon=(-9, 9), crown=(0, 3.4), wake=(0, 3.4), glass=(0, 1.2))
for g, v in L.items():
    l = np.minimum(lum(v) / base, 40); l = paint(l[..., None], ws, r, .95)[..., 0]
    cx, cz = where[g]; dx, dz = cx - X, cz - Y; dist = np.sqrt(dx * dx + dz * dz) + .5; rake = (bump[..., 0] * dx + bump[..., 1] * dz) / dist
    l = l * np.clip(1 + rake * np.array(1.5) * (1 - art), .12, 2.6)
    l = l * (hollow * (1 - art) + art) * (1 + .5 * edge * (1 - art) - .35 * ink * (1 - art)) * (1 - .55 * wax * (g in CLUSTERS))
    out[g] = l * (1 - art) + (1.0 if g == 'glass' else 0) * art
def norm(g, q): s = out[g][art < .05]; s = s[s > np.percentile(s, 60)]; return np.percentile(s, q)
GAIN = {g: {'moon': .62, 'glass': .9, 'crown': 1.5, 'wake': 2.2}.get(g, 2.3) / max(norm(g, 98.5), 1e-4) for g in L}
for g in L: out[g] = np.where(art > .5, out[g], out[g] * GAIN[g])
out['glass'] = out['glass'] * (1 - art) + art
far = {g: np.minimum(v, TOP) for g, v in out.items()}


form = (G(near, 5 * u) * 90 + G(flat[..., 0], 8 * u) * 12) * (1 - .7 * cloth); p1 = (fx * .64 + fy * .77 + form + 7 * noise(90, 2)) / 8.2; p2 = (fx * .8 - fy * .6 - form + 7 * noise(90, 2)) / 8.2
hatch = .5 + .5 * np.where(noise(120, 2) > -.2, tri(p1 * 2 * np.pi), .5 * (tri(p1 * 2 * np.pi) + tri(p2 * 2 * np.pi))) - .25 + .05 * grit
hatch = np.clip((hatch - hatch.mean()) / hatch.std() * .24 + .5, 0, 1); hatch = .5 + (hatch - .5) * (1 - .8 * cloth)


def save(a, name, size, q):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); im = im.resize(size, Image.LANCZOS); im.save(O / name, quality=q, method=6); return (O / name).stat().st_size


if PREVIEW:                                                        # the same sum as the page's shader
    k = dict(moon=1, glass=1, crown=1, wake=0, **{c: 1 for c in CLUSTERS}); warmth = np.array((1.4, .95, .52), F); tint = dict(moon=np.array((.78, .98, 1.25), F), glass=np.array((1.25, .8, .42), F), wake=np.array((1.6, .25, .1), F))
    def show(k, path):
        c = np.zeros_like(col)
        c += (1 - art[..., None]) * hollow[..., None] * np.array((.03, .05, .085), F) * .75
        for g, v in far.items(): c += v[..., None] * k.get(g, 0) * tint.get(g, warmth) * (1 - art[..., None])
        l = lum(c); t = l ** 1.18 / (1 + l ** 1.18 * .42); q = 5.; t2 = np.sqrt(t) * q + (hatch - .5) * 1.9 * (1 - .8 * step(t, .3, .95)) * step(t, .0, .05); t2 = ((np.floor(t2) + step(t2 - np.floor(t2), .25, .75)) / q) ** 2; t = t + (t2 - t) * .7
        hot = step(l, .5, 3.5)[..., None]; c = c / np.maximum(l, 1e-4)[..., None] * t[..., None]; x = col * c * 1.5
        x = x * (1 - hot) + x * np.array((1.1, 1.0, .8), F) * hot; x = x + art[..., None] * col * k.get('glass', 0) * 1.0
        g = np.clip(x, 0, 1) ** (1 / 2.2); Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(path)
    show(k, PREVIEW); show(dict(moon=.16, Lb=1, La=1, glass=.12), PREVIEW.replace('.png', '-some.png')); Image.fromarray((col ** (1 / 2.2) * 255).astype(np.uint8)).save(PREVIEW.replace('.png', '-col.png'))
    sys.exit()

# ---------------------------------------------------------------- what the page loads. Grey pictures: the page packs them four to a texture
half, big = (2040, 1020), (3060, 1530); total = save(col ** (1 / 2.2), 'paint.webp', big, 90)
for g in LIGHTS: total += save((far[g] / TOP) ** (1 / 2.4), f'l-{g}.webp', half, 82)
for name, a, q in (('nx', rough[..., 0] * .5 + .5, 80), ('ny', rough[..., 1] * .5 + .5, 80), ('depth', (near + 1.2) / 3.6, 88), ('metal', G(metal, 1), 75), ('art', art, 85), ('hatch', hatch, 84)): total += save(a, f's-{name}.webp', half, q)


def sprite(tiles, alpha, name, inkw=2.2):
    """Loose pieces: the renders side by side, pushed the same way (local contrast, an inked rim), and their outline last."""
    a = np.clip(alpha, 0, 1); inner = step(ndi.distance_transform_edt(a > .5).astype(F), 0, inkw); g = sum(lum(t) for t in tiles); sw = weights(g, 2); out = []
    for t in tiles:
        t = paint(t, sw, 2, .9); l = lum(t); lo = G(l, 2.2); t = t * np.clip(1 + .9 * (l - lo) / (lo + .01), .3, 2.4)[..., None]; t = t / (1 + lum(t) * .45)[..., None] * 1.5
        out.append(np.clip(t * (.12 + .88 * inner)[..., None] * a[..., None], 0, 1) ** (1 / 2.2))
    im = np.concatenate(out + [np.repeat(a[..., None], 3, 2)], 1); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(O / name, quality=92, method=6); return (O / name).stat().st_size


C = [load(f'censer-{n}.exr') for n in ('moon', 'paint', 'near', 'far', 'wake', 'coal')]; total += sprite([c[..., :3] for c in C], C[0][..., 3], 'censer.webp')
T = [load(f'taper-{n}.exr') for n in ('own', 'moon')]; total += sprite([t[..., :3] for t in T], T[0][..., 3], 'taper.webp')
keep = {k: LAY[k] for k in ('flames', 'hooks', 'taper')}; keep['flames'] = [{k: round(v, 4) if isinstance(v, float) else v for k, v in f.items()} for f in keep['flames']]
(O.parent / 'layout.js').write_text('// Written by render/pack.py: where the wicks and hooks are, and the size of the loose candle.\nwindow.SHRINE_LAYOUT = ' + json.dumps(keep) + ';\n', encoding='utf8')
cx, cy, q = w // 2, int((5.1 - 3.94) * PX), int(.85 * PX); Image.fromarray((np.clip(col * 1.15, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).crop((cx - q, cy - q, cx + q, cy + q)).resize((64, 64), Image.LANCZOS).save(O / 'icon.png')
print('the page loads', round(total / 1e6, 2), 'MB')
