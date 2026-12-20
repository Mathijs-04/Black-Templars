"""The shrine's relics and fittings, sculpted from distances and profiles in lib.py. All of them are this shrine's own:
its cross, its hooded wardens, its censer, its saints."""
import math, random, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from lib import *
from lib import _bolt

HERE = pathlib.Path(__file__).parent
CACHE = HERE / 'cache'; CACHE.mkdir(exist_ok=True)


def place(ob, loc, scale=1.0, rot=(0, 0, 0)):
    ob.location = loc; ob.scale = (scale,) * 3 if np.isscalar(scale) else scale; ob.rotation_euler = rot; return ob


# ------------------------------------------------------------------ skull (1 unit from crown to chin, faces -y)
def skull(mat, jaw=True, step=.0065, seed=1, tooth_gaps=()):
    """A human skull to human proportions: eyes at half height, a high smooth forehead, a narrow jaw and small even teeth."""
    c = Clay((-.37, -.5, -.53), (.37, .57, .53), step); sx = c.x; c.x = np.abs(c.x); x, y, z = c.x, c.y, c.z
    d = c.ell((0, .12, .17), (.325, .43, .325))                                             # braincase
    d = smin(d, c.ell((0, -.13, .2), (.262, .245, .25)), .12)                               # forehead
    d = smin(d, c.ell((0, .2, -.06), (.22, .26, .16)), .12)                                 # base
    d = smin(d, c.box((0, -.2, -.04), (.17, .15, .15), .09), .07)                           # the face's core
    d = smin(d, c.cap((.035, -.365, .075), (.13, -.355, .09), .03, .028), .06)                # brow: a soft ridge, gently arched
    d = smin(d, c.cap((.13, -.355, .09), (.222, -.3, .05), .028, .022), .06)
    d = smin(d, c.cap((.222, -.3, .05), (.236, -.275, -.035), .022, .026), .045)           # outer rim of the orbit
    d = smin(d, c.cap((.235, -.28, -.06), (.125, -.345, -.1), .036, .034), .04)             # cheekbone
    d = smin(d, c.cap((.24, -.27, -.055), (.292, -.1, -.06), .03, .02), .03); d = smin(d, c.cap((.292, -.1, -.06), (.285, .06, -.045), .02, .02), .025)   # its arch
    d = smin(d, c.ell((0, -.235, -.17), (.125, .14, .13)), .05)                             # upper jaw
    d = smin(d, c.cap((0, -.37, .06), (0, -.415, -.045), .026, .019), .03)                  # bridge of the nose
    d = smax(d, -c.ell((.4, -.1, .08), (.125, .17, .17)), .07)                              # temples
    d = smax(d, -c.ell((.185, -.36, -.2), (.055, .07, .07)), .05)                           # hollow beside the upper jaw
    ez = z + .02 + .16 * (x - .125); q = np.maximum((y + .42) * .0, 0); dep = np.clip((y + .36) / .2, 0, 1)
    ox, oz = np.abs(x - .126 + .03 * dep) / (.077 - .03 * dep), np.abs(ez) / (.07 - .03 * dep)     # orbits: rounded squares, narrowing inwards
    eye = np.maximum(((ox ** 3 + oz ** 3) ** (1 / 3) - 1) * .062, y + .17); d = smax(d, -eye, .016)
    nw = np.interp(z, [-.2, -.18, -.15, -.1, -.05, -.035], [.02, .052, .056, .037, .016, .002]).astype(np.float32)                             # nose: a pear-shaped opening
    nose = np.maximum(np.maximum((x - nw) * .8, np.abs(z + .117) - .083), y + .24); nose = np.maximum(nose, np.where(y > -.36, .0045 - x, -1)); d = smax(d, -nose, .008)
    if jaw:
        j = c.box((0, -.315, -.465), (.052, .035, .032), .03)                               # chin
        j = smin(j, c.cap((.035, -.31, -.46), (.175, -.13, -.405), .036, .036), .04)
        for p, t in (((0, -.335, -.4), (.07, -.315, -.398)), ((.07, -.315, -.398), (.112, -.25, -.39)), ((.112, -.25, -.39), (.135, -.12, -.37))): j = smin(j, c.cap(p, t, .03, .031), .03)   # the ridge that carries the teeth
        j = smin(j, c.cap((.175, -.13, -.405), (.212, -.03, -.35), .036, .036), .035)
        j = smin(j, c.cap((.212, -.03, -.35), (.25, .03, -.1), .034, .024), .035); j = smin(j, c.cap((.2, -.065, -.34), (.236, -.035, -.17), .034, .022), .06); j = smin(j, c.cap((.225, -.015, -.3), (.243, .0, -.18), .03, .022), .05)
        d = np.minimum(d, j)
    for row in range(2 if jaw else 1):
        half = (.0165, .0135, .0155, .0145, .0145, .02, .019) if row == 0 else (.0105, .0115, .0135, .014, .0145, .02, .019)
        A, B, yc = (.122, .152, -.222) if row == 0 else (.116, .14, -.222)
        ts = np.linspace(0, 1.45, 400); px, py = A * np.sin(ts), yc - B * np.cos(ts); arc = np.r_[0, np.cumsum(np.hypot(np.diff(px), np.diff(py)))]; s0 = .0006
        for i, hw in enumerate(half):
            t = np.interp(s0 + hw, arc, ts); s0 += 2 * hw + .0012; X0, Y0 = A * math.sin(t), yc - B * math.cos(t); nx, ny = math.sin(t) / A, -math.cos(t) / B; l = math.hypot(nx, ny); nx, ny = nx / l, ny / l
            for side in (-1, 1):
                if (row, i * side) in tooth_gaps and i: continue
                u = (sx * side - X0) * -ny + (y - Y0) * nx; v = (sx * side - X0) * nx + (y - Y0) * ny; H = (.05, .046, .052, .043, .041, .038, .036)[i] if row == 0 else (.039, .04, .046, .041, .038, .036, .034)[i]
                bite = -.3165 + .0012 * ((i * 7 + row * 3) % 3) - (.003 if i == 2 and row == 0 else 0); lo, hi = (bite, bite + H) if row == 0 else (bite - .004 - H, bite - .004)
                f = np.clip((z - lo) / (hi - lo), 0, 1); f = 1 - f if row == 0 else f                                             # 0 at the gum, 1 at the biting edge
                wd = hw * (.8 + .2 * np.sin(np.clip(f * 1.25, 0, 1) * math.pi / 2)); th = (.02 - .011 * f) if i < 3 else (.024 - .006 * f)
                tooth = smax(smax(np.abs(u) - wd, np.abs(v + .004) - th, .008), np.abs(z - (lo + hi) / 2) - H / 2, .006); d = smin(d, tooth, .0025)
                if i < 6: gz = hi + .03 if row == 0 else lo - .025; d = smin(d, c.cap((X0 * .98, Y0 + .004, (hi if row == 0 else lo)), (X0 * .95, Y0 + .012, gz), hw * .62, hw * .35), .014)   # roots under the bone
    if jaw: d = smax(d, -np.maximum(np.abs(z + .3187) - .0022, y + .1), .002)                # the line of the bite
    sut = np.abs(y - .02 - .012 * np.sin(sx * 70) - .006 * np.sin(sx * 163 + 1)); d = d + .0035 * np.exp(-(sut / .006) ** 2) * (z > .2)        # coronal suture
    d = d + .0016 * c.noise(.06, seed) + .0005 * c.noise(.014, seed + 5)
    return c.mesh(d, mat, 'skull')


# ------------------------------------------------------------------ candles: slumped, dripping, never two alike
def candle(mat, r=.09, h=.6, seed=1, lean=.04, step=.0095):
    """Returns (object, wick tip). Base at the origin."""
    R = random.Random(seed); pad = r * 2.3 + abs(lean) * h
    c = Clay((-pad, -pad, -.03), (pad, pad, h + .06), step)
    t = np.clip(c.z / h, 0, 1); lx, ly = lean * h * R.choice((-1, 1)), lean * h * R.uniform(-.6, .6)
    ph = R.uniform(0, 6); wob = r * .12
    X = c.x - lx * t ** 1.6 - wob * np.sin(c.z / r * .8 + ph); Y = c.y - ly * t ** 1.6 - wob * np.cos(c.z / r * .7 + ph * 2)
    rad = r * (1.1 - .16 * t + .05 * np.sin(c.z / r * 1.7 + ph)); ang = np.arctan2(Y, X)
    rho = np.sqrt(X * X + Y * Y)
    rim = h + r * (.16 * np.sin(ang + ph) + .1 * np.sin(2 * ang + ph * 1.7))                # the top has slumped to one side
    d = smax(rho - rad, c.z - rim, r * .3)
    d = smax(d, -(np.sqrt(rho ** 2 + ((c.z - h - r * .25) / .8) ** 2) - r * .72), r * .16)    # melted pool
    tip = np.array((lx + wob * math.sin(h / r * .8 + ph), ly + wob * math.cos(h / r * .7 + ph * 2), h))
    for i in range(R.randint(6, 10)):                                                       # runs of wax
        a = R.uniform(0, TAU); L = h * R.uniform(.25, 1.0) if i else h; w = r * R.uniform(.13, .24); z1 = h - L
        pts = []
        for k in range(6):
            q = k / 5; z = h * .99 - L * .98 * q; tt = max(z / h, 0)
            rr = r * (1.1 - .16 * tt) * 1.0; aa = a + .14 * math.sin(q * 5 + i)
            pts.append((lx * tt ** 1.6 + wob * math.sin(z / r * .8 + ph) + rr * math.cos(aa), ly * tt ** 1.6 + wob * math.cos(z / r * .7 + ph * 2) + rr * math.sin(aa), z))
        for k in range(5): d = smin(d, c.cap(pts[k], pts[k + 1], w * (.8 + .06 * k), w * (.86 + .06 * k)), r * .22)
        d = smin(d, c.ell(pts[-1], (w * 1.35, w * 1.35, w * 1.8)), r * .2)
    d = smin(d, c.ell((0, 0, 0), (r * 1.9, r * 1.9, r * .5)) , r * .5)                        # puddle
    d = smax(d, -c.z - .02, .01)
    ob = c.mesh(d + r * .02 * c.noise(r * .4, seed), mat, 'candle')
    w = tube([tuple(tip + (0, 0, -r * .5)), tuple(tip + (r * .03, 0, r * .15)), tuple(tip + (r * .12, 0, r * .42))], r * .07, WICK(), smooth_path=False); w.parent = ob
    return ob, tuple(tip + (r * .1, 0, r * .35))


def WICK():
    m = bpy.data.materials.get('wick')
    if m: return m
    n = Nodes('wick'); n.set(color=(.01, .008, .006), rough=.9); return n.m


def wax_spill(mat, w, d, drips, seed, drop=.5, step=.013, front=0.0):
    """A hardened pool of wax on a ledge, running over its front edge (at y=front) in soft uneven tongues."""
    R = random.Random(seed); c = Clay((-w - .1, front - .12, -drop - .1), (w + .1, front + d + .1, .1), step)
    s = c.ell((0, front + d * .4, 0), (w, d * .62, .05))
    for i in range(7): s = smin(s, c.ell((R.uniform(-w, w) * .75, front + R.uniform(.05, d * .7), .0), (R.uniform(.12, .25), R.uniform(.1, .2), R.uniform(.03, .06))), .07)
    for i in range(drips):
        x = (-1 + 2 * (i + .5) / drips) * w * .82 + R.uniform(-.04, .04); L = drop * R.uniform(.2, 1) * (1 - .5 * abs(x / w)); rr = R.uniform(.022, .042)
        s = smin(s, c.cap((x, front + .1, .0), (x, front - .012, -.01), rr * 1.6, rr * 1.4), .06)
        s = smin(s, c.cap((x, front - .012, -.01), (x + R.uniform(-.012, .012), front - .012, -L), rr * 1.25, rr * .6), .05)
        s = smin(s, c.ell((x, front - .014, -L), (rr * .95, rr * .9, rr * 1.3)), .03)
    return c.mesh(s + .003 * c.noise(.04, seed), mat, 'spill')


# ------------------------------------------------------------------ hooded warden leaning on a sword (2.35 high)
def warden(mat, step=.0115, face=None, metal=None):
    c = Clay((-.46, -.46, 0), (.46, .34, 2.42), step); sx = c.x; c.x = np.abs(c.x); z = c.z
    ang = np.arctan2(c.y + .02, sx); rho = np.sqrt(sx ** 2 + ((c.y + .02) * 1.2) ** 2); at = lambda zs, vs: np.interp(z, zs, vs).astype(np.float32)
    vee = lambda f, p: 1 - 2 * np.abs(np.sin(ang * f + p)) ** .85                                   # ridged folds: sharp valleys, rounded tops
    wid = at([0, .1, .5, 1.1, 1.5, 1.72, 1.86, 1.95], [.37, .345, .29, .245, .28, .27, .16, .05]); low = np.clip(1.3 - z, 0, 1)
    d = (rho - wid - low * (.05 * vee(5.5, .7 * np.sin(z * 2.1)) + .012 * vee(12, 1 + z))) * .55; d = smax(d, z - 1.9, .06); d = smax(d, -z + .01, .01)
    hem = np.abs(z - .06) - .022; d = np.minimum(d, smax(rho - wid - .014 - low * .05 * vee(5.5, .7 * np.sin(z * 2.1)), hem, .008) * .62)
    d = smin(d, c.ell((0, .0, 1.62), (.32, .2, .19)), .06)
    edge = 1.3 + .1 * np.abs(np.sin(ang * 6)) - .12 * np.abs(sx) / .3                                 # mantle with a dagged edge
    man = smax(rho - at([1.2, 1.5, 1.72, 1.85], [.36, .34, .25, .12]) - .02 * vee(6, .4), np.maximum(edge - z, z - 1.82), .012); d = smin(d, man * .65, .012)
    h = c.ell((0, -.03, 2.0), (.2, .24, .26)); h = smin(h, c.cap((0, -.04, 2.2), (0, .07, 2.33), .06, .012), .07)
    h = smin(h, c.cap((0, -.2, 2.2), (.165, -.2, 1.96), .035, .035), .025); h = smin(h, c.cap((.165, -.2, 1.96), (.1, -.2, 1.72), .035, .045), .025)
    d = smin(d, h, .03); d = smax(d, -c.ell((0, -.22, 1.96), (.14, .27, .205)), .012)
    if face is None: d = smin(d, c.ell((0, -.08, 1.93), (.075, .09, .11)), .015)
    for p, t, r0, r1 in (((.28, -.02, 1.6), (.31, -.15, 1.33), .1, .085), ((.31, -.15, 1.33), (.075, -.33, 1.27), .082, .06)): d = smin(d, c.cap(p, t, r0, r1), .03)
    sl = c.cap((.21, -.22, 1.25), (.19, -.24, .92), .085, .045) + .006 * np.sin(sx * 60); d = smin(d, sl, .025)
    for k in range(4): d = smin(d, c.cap((.075, -.345, 1.315 - k * .03), (-.0, -.385, 1.31 - k * .03), .02, .017), .006)      # gauntlet fingers
    rope = np.abs(np.sqrt((z - 1.1 + .03 * np.sin(ang)) ** 2 + (rho - .255) ** 2)) - .02 + .004 * np.sin(ang * 40); d = smin(d, rope, .006)
    out = c.mesh(d + .002 * c.noise(.04, 4), mat, 'warden')
    e = Clay((-.26, -.44, .0), (.26, -.28, 1.46), .008); X = np.abs(e.x); Y = np.abs(e.y + .36)
    s = smax(X + Y * 1.9 - np.interp(e.z, [0, .13, 1.04], [.004, .058, .07]).astype(np.float32), np.abs(e.z - .54) - .53, .006) * .7; s = smax(s, -(np.maximum(X - .008, .55 - e.z)), .004) if False else s
    s = smin(s, e.cap((0, -.36, 1.06), (0, -.36, 1.4), .022), .01); s = smin(s, e.ell((0, -.36, 1.42), (.05, .045, .045)), .008); e.x = X
    s = smin(s, e.cap((0, -.36, 1.07), (.18, -.36, 1.05), .026, .02), .01); s = smin(s, e.cap((.18, -.36, 1.05), (.21, -.36, 1.0), .03, .008), .01)
    w = e.mesh(s, metal or mat, 'sword'); parts = [out, w]
    if face is not None: f = copy(face, (0, -.07, 1.95), (.1, 0, 0), .36); parts.append(f)
    for p in parts[1:]: p.parent = out
    return out


# ------------------------------------------------------------------ small carved ornaments
def crocket(mat):
    """A curling stone leaf, for gable edges and spires. Grows to +x, about .2 long: three lobes rolled into a knot."""
    c = Clay((-.07, -.14, -.1), (.25, .14, .21), .0065); c.y = np.abs(c.y)
    d = c.cap((-.02, 0, 0), (.08, 0, .035), .05, .036); d = smin(d, c.ell((.135, 0, .085), (.07, .05, .062), -.6), .025); d = smin(d, c.cap((.15, 0, .13), (.095, 0, .15), .034, .018), .015)
    d = smin(d, c.cap((.05, .02, .02), (.105, .085, .05), .03, .038), .02); d = smin(d, c.cap((.105, .085, .05), (.075, .1, .1), .036, .014), .012)
    d = smax(d, -c.cap((.02, 0, .055), (.13, 0, .155), .01, .012), .012); d = smax(d, -c.cap((.06, .045, .06), (.12, .05, .1), .008, .012), .01)
    return c.mesh(d, mat, 'crocket')


def finial(mat):
    """The flower that ends a spire. Base at 0, .42 high."""
    c = Clay((-.2, -.2, -.02), (.2, .2, .46), .0075); c.x, c.y = np.abs(c.x), np.abs(c.y)
    d = c.cap((0, 0, 0), (0, 0, .34), .03, .022); d = smin(d, c.ell((0, 0, .35), (.045, .045, .09)), .03)
    d = smin(d, c.ell((0, 0, .1), (.06, .06, .025)), .02)
    for a, b in ((1, 0), (0, 1)):
        d = smin(d, c.cap((0, 0, .17), (.1 * a, .1 * b, .21), .032, .036), .03); d = smin(d, c.cap((.1 * a, .1 * b, .21), (.135 * a, .135 * b, .17), .036, .02), .02)
    return c.mesh(d, mat, 'finial')


def spire(x, y, z, w, h, mat, crock, fin, gable=True):
    """Pinnacle: a square shaft head with four little gables, a crocketed spire and a finial."""
    body = [(w * .5, 0), (w * .5, h * .22)]
    box(x - w * .5, x + w * .5, y - w * .5, y + w * .5, z, z + h * .24, mat, .012)
    box(x - w * .62, x + w * .62, y - w * .62, y + w * .62, z - .035, z + .03, mat, .014)
    if gable:
        yy = y - w * .5
        sweep([(x + w * .58, z + h * .16), (x, z + h * .42), (x - w * .58, z + h * .16)], [(-.0, 0), (.0, .05), (.028, .055), (.045, .03), (.045, 0)], mat, yy + .01)
        plate([arch(x, w * .25, z + .06, z + h * .13, w * .4, 8)], yy - .004, .02, bpy.data.materials['soot'], .003); sweep(arch(x, w * .25, z + .06, z + h * .13, w * .4, 8), [(-.008, 0), (-.006, .016), (.006, .016), (.008, 0)], bpy.data.materials['oldgold'], yy)
    b = z + h * .22; top = z + h
    V = [(x - w * .42, y - w * .42, b), (x + w * .42, y - w * .42, b), (x + w * .42, y + w * .42, b), (x - w * .42, y + w * .42, b), (x, y, top)]
    bevel(fix_normals(mesh('spire', V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], mat)), .008)
    n = max(3, int(h / .17))
    for i in range(n):
        t = (i + .6) / (n + .3); ww = w * .42 * (1 - t); zz = b + (top - b) * t; s = (w / .5) * (1 - .55 * t) * .55
        copy(crock, (x + ww, y - ww, zz), (0, -.5, -.5), s); copy(crock, (x - ww, y - ww, zz), (0, -.5, math.pi + .5), s)
    copy(fin, (x, y, top - .05), None, w * 1.25)


# ------------------------------------------------------------------ the censer (hangs from the origin; its own design: a spired lantern on a brazier)
def censer(g, dark, coal, chainmat, drop=2.15):
    """Origin is the hook it swings from. Returns the objects and the height of the vents."""
    before = set(bpy.data.objects); z = -drop
    lathe([(0, -.62), (.03, -.6), (.055, -.55), (.03, -.5), (.05, -.46), (.12, -.43), (.1, -.4), (.2, -.36), (.31, -.25), (.365, -.1), (.385, -.03), (.42, -.02), (.42, .03), (.38, .04)], g, (0, 0, z), 56)   # bowl
    lathe([(0, -.09), (.36, -.09), (.36, .02), (.0, .02)], coal, (0, 0, z + .06), 40)
    N = 8
    for i in range(N):                                                                          # pierced lantern wall: buttresses and lancets
        a = TAU * (i + .5) / N; ca, sa = math.cos(a), math.sin(a)
        b = box(-.026, .026, -.045, .03, 0, .42, g, .008); place(b, (.34 * ca, .34 * sa, z + .03), 1, (0, 0, a + math.pi / 2))
        s = lathe([(.034, 0), (.034, .03), (.0, .16)], g, (.355 * ca, .355 * sa, z + .44), 8)
        a = TAU * i / N; ca, sa = math.cos(a), math.sin(a)
        p = plate([[(-.12, 0), (.12, 0), (.12, .4), (-.12, .4)], arch(0, .07, .07, .2, .14, 10)], 0, .02, g, .004); place(p, (.318 * ca, .318 * sa, z + .04), 1, (0, 0, a + math.pi / 2))
    lathe([(.39, 0), (.4, .02), (.37, .05), (.33, .06), (.3, .12), (.21, .25), (.15, .32), (.17, .335), (.17, .36), (.13, .37), (.1, .45), (.05, .62), (.03, .68), (.05, .7), (.05, .72), (0, .74)], g, (0, 0, z + .44), 8 * 6)   # roof
    for i in range(N):                                                                          # vents and ribs in the roof
        a = TAU * i / N; ca, sa = math.cos(a), math.sin(a)
        tube([(.39 * ca, .39 * sa, z + .47), (.305 * ca, .305 * sa, z + .57), (.21 * ca, .21 * sa, z + .7), (.15 * ca, .15 * sa, z + .78)], .014, g, 6)
        a += TAU / N / 2; ca, sa = math.cos(a), math.sin(a)
        v = lathe([(0, .02), (.034, .02), (.034, 0)], dark, (.262 * ca, .262 * sa, z + .62), 14); v.rotation_euler = (0, .95, a)
    for i in range(3):                                                                          # three chains to a crown ring
        a = TAU * i / 3 + math.pi / 6 + math.pi; ca, sa = math.cos(a), math.sin(a)
        e = tube(circle3(.41 * ca, .41 * sa, z + .06, .035, a), .011, g, 6, cyclic=True)
        chain([(.43 * ca, .43 * sa, z + .09), (.36 * ca, .36 * sa, z + .65), (.12 * ca, .12 * sa, z + 1.4), (.05 * ca, .05 * sa, z + 1.62)], .05, chainmat)
    lathe([(0, 0), (.05, 0), (.1, .03), (.1, .05), (.05, .08), (.02, .14), (0, .15)], g, (0, 0, z + 1.6), 24)
    chain([(0, 0, z + 1.74), (0, 0, z + 1.9), (0, 0, -.1), (0, 0, 0)], .062, chainmat)
    return [o for o in bpy.data.objects if o not in before]


def circle3(x, y, z, r, a): return [(x + r * math.cos(t) * math.cos(a), y + r * math.cos(t) * math.sin(a), z + r * math.sin(t)) for t in np.linspace(0, TAU, 13)[:-1]]


# ------------------------------------------------------------------ wax seals with oath papers
def parchment_image(path, lines, w=340, h=900, seed=1, size=44, lead=1.12):
    """Handwritten-looking oath: blackletter in iron-gall ink, a red initial, foxing and a burnt foot."""
    R = random.Random(seed); rng = np.random.default_rng(seed)
    n = lambda s: (lambda a: a / a.std())(ndi.gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap'))
    t = np.clip(.5 + .22 * n(60) + .12 * n(12) + .05 * n(2), 0, 1)[..., None]
    im = np.array((.8, .67, .45)) * t + np.array((.56, .4, .22)) * (1 - t)
    edge = np.minimum(np.linspace(0, 1, w), np.linspace(1, 0, w))[None, :, None]; im *= .62 + .38 * np.clip(edge * 9, 0, 1)
    ink = Image.new('L', (w, h), 0); red = Image.new('L', (w, h), 0); f = ImageFont.truetype(FONTS + 'OLDENGL.TTF', size); big = ImageFont.truetype(FONTS + 'OLDENGL.TTF', int(size * 2.1))
    y = 178
    for i, ln in enumerate(lines):
        x = w * .1 + R.uniform(-3, 3)
        if i == 0:
            ImageDraw.Draw(red).text((x - 4, y - size * .62), ln[0], font=big, fill=255); x += ImageDraw.Draw(red).textlength(ln[0], font=big) - 2; ln = ln[1:]
        d = ImageDraw.Draw(ink); d.text((x, y), ln, font=f, fill=int(R.uniform(205, 255)))
        y += size * lead
    d = ImageDraw.Draw(red)
    y += 22; cx = w / 2; d.polygon([(cx + a * 1.0, y + 34 - b) for a, b in cross_outline(34)], fill=235)
    fade = np.clip(.86 + .16 * n(7), .4, 1)
    a = (np.asarray(ink.filter(ImageFilter.GaussianBlur(.7)), float) / 255 * fade)[..., None]; im = im * (1 - a) + np.array((.07, .035, .02)) * a
    a = (np.asarray(red.filter(ImageFilter.GaussianBlur(.7)), float) / 255 * fade)[..., None]; im = im * (1 - a) + np.array((.42, .03, .02)) * a
    yy = np.linspace(0, 1, h)[:, None] + .016 * n(9) + .02 * n(30); burn = np.clip((yy - .9) / .08, 0, 1)[..., None]; im = im * (1 - burn * .93)
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(path); return path


def parchment(path, w, L, loc, seed=1, tilt=0.0, curl=.13, sway=.05):
    """A strip hanging from loc, curling off the wall at its foot."""
    R = random.Random(seed); nx, nz = 14, 60; V, F, U = [], [], []; p = R.uniform(0, 6)
    for j in range(nz + 1):
        t = j / nz; z = -L * t
        wave = .02 * math.sin(t * 7 + p) * t + curl * max(0, t - .72) ** 1.6 * 3.2; xo = sway * math.sin(t * 2.6 + p) * t
        for i in range(nx + 1):
            s = i / nx - .5; edge = .006 * math.sin(t * 40 + s * 3 + p) + .004 * math.sin(t * 91 + p); ww = w * (1 - .06 * t)
            foot = .05 * math.sin(s * 9 + p) * max(0, t - .93) / .07 * .4
            V.append((s * ww + xo + (edge if abs(s) > .49 else 0) * (1 if s > 0 else -1), -(.03 + wave + .035 * (4 * s * s) * (.3 + t) * (1 if seed % 2 else -1) * .5 + .0), z + foot)); U.append((i / nx, 1 - t))
    for j in range(nz):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + nx + 1, a + nx + 2, a + 1))
    n = Nodes('parch%d' % seed); uv = n.t.nodes.new('ShaderNodeUVMap').outputs[0]; col = n.image(path, uv)['Color']
    n.set(color=col, rough=.8, sss=.15, radius=(.03, .02, .01), scale=.3, normal=n.bump(n.noise(14, 5, .6, seed), .012))
    ob = mesh('parchment', V, F, n.m, smooth=True, uvs=U); m = ob.modifiers.new('s', 'SOLIDIFY'); m.thickness = .006
    ob.location = loc; ob.rotation_euler = (0, tilt, 0); return ob


def seal(mat, r=.17, seed=1):
    """A pressed disc of wax with a squeezed-out rim and the shrine's cross stamped in it. Faces -y."""
    R = random.Random(seed); c = Clay((-r * 1.5, -.09, -r * 1.5), (r * 1.5, .03, r * 1.5), r / 34)
    a = np.arctan2(c.z, c.x); rho = np.sqrt(c.x ** 2 + c.z ** 2); ph = [R.uniform(0, 6) for _ in range(4)]
    out = r * (1.08 + .07 * np.sin(3 * a + ph[0]) + .05 * np.sin(5 * a + ph[1]) + .03 * np.sin(9 * a + ph[2]))
    d = smax(rho - out, np.abs(c.y) - .045, .035)
    for i in range(3): t = ph[i] + i * 2; d = smin(d, c.ell((r * 1.15 * math.cos(t), -.0, r * 1.15 * math.sin(t)), (r * .2, .04, r * .2)), .03)
    d = smax(d, -smax(rho - r * .83, c.y + .032, .004), .01)                                        # pressed field
    im = Image.new('L', (256, 256), 0); dr = ImageDraw.Draw(im); dr.polygon([(128 + x * 1.0, 128 - z) for x, z in cross_outline(74)], fill=255)
    for i in range(20): t = TAU * i / 20; dr.ellipse([128 + 98 * math.cos(t) - 5, 128 + 98 * math.sin(t) - 5, 128 + 98 * math.cos(t) + 5, 128 + 98 * math.sin(t) + 5], fill=255)
    sd = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255; k = r * .83 / 108
    s = ndi.map_coordinates(sd, [128 - c.z[0, 0, :] / k if False else (128 - c.z / k), (128 + c.x / k)], order=1, mode='constant')
    d = np.minimum(d, np.where(rho < r * .83, smax(-(c.y + .032 + .022 * s), np.abs(c.y) - .06, .003), 1.0))
    d = d + .0015 * c.noise(.02, seed)
    return c.mesh(d, mat, 'seal')


# ------------------------------------------------------------------ the great cross
def great_cross(x, y, z, r, black, g, red, rb):
    o = cross_outline(r, .1, .47, .13)
    sweep(shift(o, x, z), [(-.028, 0), (-.028, .13), (-.012, .155), (.012, .155), (.032, .13), (.032, 0)], g, y, closed=True, name='crossrim')
    plate([shift(o, x, z)], y - .105, .1, black, .004)
    sweep(shift(cross_outline(r * .8, .085, .42, .12), x, z), [(-.009, 0), (-.006, .013), (.006, .013), (.009, 0)], g, y - .104, closed=True)
    for q in range(4):
        a = q * math.pi / 2
        for k, s in ((.84, .28), (.84, -.28)):
            px, pz = r * k * .94, r * s * .95; rivet(x + px * math.cos(a) - pz * math.sin(a), y - .104, z + px * math.sin(a) + pz * math.cos(a), .024, g)
        rivet(x + r * .5 * math.cos(a), y - .104, z + r * .5 * math.sin(a), .03, g)
    b = lathe([(.0, .0), (.2, 0), (.205, .05), (.18, .09), (.155, .09), (.14, .06), (.12, .06)], g, (x, y - .1, z), 40); b.rotation_euler = (math.pi / 2, 0, 0); b.scale = (r * 1.15,) * 3
    c = lathe([(0, .1), (.05, .095), (.095, .07), (.125, .03), (.125, 0)], rb, (x, y - .13, z), 32, sharp=3); c.rotation_euler = (math.pi / 2, 0, 0); c.scale = (r * 1.15,) * 3


# ------------------------------------------------------------------ a bound book with clasps, standing, facing the viewer
def book(cov, g, page, w=.6, h=.78, t=.2):
    before = set(bpy.data.objects)
    box(-w / 2, w / 2, -t / 2, -t / 2 + .035, 0, h, cov, .012); box(-w / 2, w / 2, t / 2 - .035, t / 2, 0, h, cov, .012)
    box(-w / 2 + .0, w / 2 - .03, -t / 2 + .03, t / 2 - .03, .025, h - .025, page, .004)
    y = -t / 2
    for sx in (-1, 1):
        for zz, sz in ((0, 1), (h, -1)):
            p = plate([[(0, 0), (.2, 0), (.16, .05), (.1, .065), (.065, .1), (.05, .16), (0, .2)]], y - .016, .02, g, .004); p.location = (sx * w / 2 + sx * .004, 0, zz - sz * .004); p.scale = (-sx, 1, sz);
            rivet(sx * (w / 2 - .06), y - .016, zz + sz * .06, .022, g)
    sweep(shift(cross_outline(.17, .12, .48, .12), 0, h / 2), [(-.012, 0), (-.01, .024), (.01, .024), (.012, 0)], g, y, closed=True)
    for zz in (h * .24, h * .76): box(w / 2 - .12, w / 2 + .02, y - .022, t / 2 + .01, zz - .03, zz + .03, g, .008)
    return [o for o in bpy.data.objects if o not in before]




# ------------------------------------------------------------------ the shrine's eagle: one head, wings swept up, a lamp in its breast
def feather(V, F, base, ang, L, w, bend=0.0, y=0.0, lift=.02):
    """Adds one quill: a ridged, barbed leaf that bends along its length."""
    nu, nv, o = 16, 8, len(V); p = np.array(base, float); a = ang; du = L / nu
    for i in range(nu + 1):
        t = i / nu; ww = w * (.45 + .55 * min(1, t * 3.2)) * math.sqrt(max(0, 1 - max(0, (t - .62) / .385) ** 2)); d = np.array((math.cos(a), math.sin(a))); n = np.array((-d[1], d[0]))
        for j in range(nv + 1):
            v = j / nv * 2 - 1; q = p + n * v * ww - d * abs(v) * ww * .55
            h = lift * (1 - abs(v) ** 1.5) + .012 * (abs(v) < .13) + .0035 * ((i + abs(j - nv // 2)) % 2) * (abs(v) > .2)
            V.append((q[0], y - h - .015 * math.sin(t * math.pi), q[1]))
        p = p + d * du; a += bend / nu
    for i in range(nu):
        for j in range(nv): b = o + i * (nv + 1) + j; F.append((b, b + nv + 1, b + nv + 2, b + 1))


def eagle(mat, gem, dark):
    """About 4 wide and 1.5 high, centred on the breast; y=0 is the surface behind it."""
    before = set(bpy.data.objects)
    for s in (-1, 1):
        V, F = [], []
        S0, E, Wr = np.array((.16, .16)), np.array((.62, .06)), np.array((1.16, .5))           # shoulder, elbow, wrist
        arm = lambda t: (S0 + (E - S0) * t * 2) if t < .5 else (E + (Wr - E) * (t - .5) * 2)
        for i in range(8):                                                                    # primaries, fanned from the wrist
            t = i / 7; feather(V, F, Wr - (.02, .05 * t), 1.12 - 1.72 * t, .86 - .17 * t, .075, .34 - .25 * t, -.02 - .008 * i, .022)
        for i in range(9): t = i / 8; feather(V, F, arm(1 - t * .96) - (0, .03), -.72 - .72 * t, .6 - .16 * t, .072, -.12, -.09 - .004 * i, .02)
        for i in range(11): t = i / 10; feather(V, F, arm(1 - t) + (0, .015), -.35 - .95 * t, .34 - .06 * t, .058, -.1, -.135 - .003 * i, .02)
        for i in range(13): t = i / 12; feather(V, F, arm(1 - t) + (.0, .03), -.15 - 1.0 * t, .2, .048, 0, -.2 - .002 * i, .018)
        for i in range(16): t = i / 15; feather(V, F, arm(1 - t) + (-.02, .085), .15 - .75 * t, .15, .038, -.3, -.232 - .003 * (i % 2), .016)
        for i in range(14): t = i / 13; feather(V, F, arm(1 - t) + (-.03, .115), .35 - .6 * t, .1, .028, -.3, -.205 - .003 * (i % 2), .014)
        V = [(s * x, y, z) for x, y, z in V]; ob = fix_normals(mesh('wing', V, F, mat, smooth=True)); m = ob.modifiers.new('s', 'SOLIDIFY'); m.thickness = .012
        c = Clay((-.05, -.34, -.2), (1.4, .02, .8), .011); d = c.cap((.1, -.13, .18), (.62, -.13, .12), .08, .07); d = smin(d, c.cap((.62, -.13, .12), (1.14, -.12, .56), .065, .055), .04); d = smin(d, c.ell((1.17, -.16, .58), (.075, .07, .085)), .03)
        o = c.mesh(d, mat, 'arm'); o.scale = (s, 1, 1); fix_normals(o)
        c = Clay((-.02, -.34, -.86), (.46, .02, -.2), .009)                                    # leg and talons
        d = c.cap((.12, -.16, -.26), (.24, -.17, -.5), .085, .04); d = smin(d, c.cap((.24, -.17, -.5), (.27, -.18, -.62), .032, .03), .02)
        for k in (-1, 0, 1): e = (.27 + k * .085, -.24, -.67); d = smin(d, c.cap((.27, -.19, -.62), e, .028, .03), .015); d = smin(d, c.cap(e, (e[0] + k * .02, -.2, -.79), .026, .006), .01)
        o = c.mesh(d, mat, 'leg'); o.scale = (s, 1, 1); fix_normals(o)
    V, F = [], []
    for i in (0, 6, 1, 5, 2, 4, 3): feather(V, F, (0, -.3), -math.pi / 2 + (i - 3) * .24, .62 - .035 * abs(i - 3), .07, (i - 3) * -.05, -.03 - .012 * (3 - abs(i - 3)), .022)
    for r, n in enumerate((4, 5, 6, 6, 5)):                                                   # breast feathers, in rows like scales
        for i in range(n): x = (i - (n - 1) / 2) * .075; feather(V, F, (x, -.22 + r * .105), -math.pi / 2 + x * 1.4, .15, .045, 0, -.215 + .9 * x * x - .006 * (5 - r) + .03 * abs(r - 2) ** 1.3 * .4, .02)
    fix_normals(mesh('breast', V, F, mat, smooth=True)).modifiers.new('s', 'SOLIDIFY').thickness = .012
    c = Clay((-.46, -.42, -.5), (.4, .03, .84), .0095)
    d = c.ell((0, -.1, .0), (.2, .13, .34)); d = smin(d, c.cap((0, -.13, .24), (.015, -.17, .48), .14, .095), .08)
    d = d + .005 * np.sin(c.z * 80 + 14 * np.abs(c.x)) * (c.z > .15)
    h = c.ell((-.035, -.18, .57), (.125, .095, .098)); h = smin(h, c.cap((-.13, -.18, .565), (-.225, -.18, .555), .06, .046), .03)      # head in profile, looking left
    h = smin(h, c.cap((-.225, -.18, .56), (-.275, -.18, .5), .044, .026), .02); h = smin(h, c.cap((-.275, -.18, .5), (-.265, -.18, .455), .024, .006), .012)         # hooked beak
    h = smin(h, c.cap((-.12, -.18, .495), (-.2, -.18, .49), .026, .012), .01); h = smax(h, -c.cap((-.1, -.27, .522), (-.23, -.25, .515), .012, .01), .006)
    h = smin(h, c.cap((-.15, -.25, .607), (-.04, -.268, .64), .016, .022), .012)                  # brow
    d = smin(d, h, .04); c.mesh(d, mat, 'body'); rivet(-.088, -.262, .588, .02, gem)
    b = lathe([(.0, 0), (.115, 0), (.12, .03), (.1, .055), (.085, .03)], mat, (0, -.23, .06), 32); b.rotation_euler = (math.pi / 2, 0, 0); g = lathe([(0, .06), (.05, .052), (.085, .02), (.085, 0)], gem, (0, -.235, .06), 24, sharp=3); g.rotation_euler = (math.pi / 2, 0, 0)
    V, F = [], []                                                                             # neck feathers
    for r in range(5):
        for i in range(5 - r // 3): x = (i - (4 - r // 3) / 2) * (.058 - .005 * r); feather(V, F, (x + .004 * r, .24 + r * .062), -math.pi / 2 + x * 2.2, .105, .03, 0, -.262 + 2.4 * x * x - .0 * r + .012 * r, .014)
    fix_normals(mesh('neck', V, F, mat, smooth=True)).modifiers.new('s', 'SOLIDIFY').thickness = .01
    return [o for o in bpy.data.objects if o not in before]


def banner(path, w, L, loc, seed=1):
    """A long war cloth with a swallow-tailed, shot-torn foot."""
    R = random.Random(seed); ph = [R.uniform(0, 6) for _ in range(5)]; nx, nz = 110, 420; V, F, U = [], [], []; rng = np.random.default_rng(seed); tear = ndi.gaussian_filter(rng.standard_normal((nz, nx)), 5); tear /= tear.std()
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            s = i / nx * 2 - 1; cut = .87 + .125 * abs(s) + .014 * math.sin(i * .55 + ph[3]) + .009 * math.sin(i * 1.3) + .01 * tear[-1, min(i, nx - 1)]; V.append((s * w / 2 * (1 - .07 * math.sin(t * 2.6)) + .03 * math.sin(t * 4 + ph[0]) * t, -.05 - .05 * (1 + math.sin(s * 5.5 + ph[1] + t * 1.2)) * (.35 + t) - .03 * math.sin(s * 11 + ph[2] - t * 2) * t, -L * t * cut)); U.append((i / nx, 1 - t * cut))
    for j in range(nz):
        t = (j + .5) / nz
        for i in range(nx):
            a = j * (nx + 1) + i; F.append((a, a + nx + 1, a + nx + 2, a + 1))
    n = Nodes('banner%d' % seed); uv = n.t.nodes.new('ShaderNodeUVMap').outputs[0]; n.set(color=n.image(path, uv)['Color'], rough=.9, sheen=.2, normal=n.bump(n.noise(80, 2, .5, seed), .004))
    ob = mesh('banner', V, F, n.m, smooth=True, uvs=U); ob.modifiers.new('s', 'SOLIDIFY').thickness = .012; ob.location = loc; return ob


def banner_image(path, w=420, h=1500, seed=1):
    rng = np.random.default_rng(seed); n = lambda s: (lambda a: a / a.std())(ndi.gaussian_filter(rng.standard_normal((h, w)), s))
    im = np.ones((h, w, 3)) * np.array((.66, .57, .42)); M = Image.new('L', (w, h), 0); d = ImageDraw.Draw(M); wide = [(w / 2 + x, 420 - z) for x, z in cross_outline(165, .12, .48, .13, long=1.9)]; d.polygon(wide, fill=255)
    for z in range(6): y = 850 + z * 72; d.text((w / 2, y), ('Lumen', 'in', 'tenebris', 'custodi', 'frater', '')[z], font=ImageFont.truetype(FONTS + 'OLDENGL.TTF', 74), fill=255, anchor='mm')
    B = Image.new('L', (w, h), 0); d = ImageDraw.Draw(B)
    for o in (16, 34): d.rectangle([o, o, w - o, h], outline=255, width=6 if o == 16 else 3)
    f = np.clip(.93 + .1 * n(4), .5, 1)[..., None]; a = np.asarray(M, float)[..., None] / 255 * f; im = im * (1 - a) + np.array((.035, .03, .03)) * a; a = np.asarray(B, float)[..., None] / 255 * f; im = im * (1 - a) + np.array((.42, .035, .025)) * a
    im *= np.clip(.92 + .09 * n(70) + .04 * n(8) + .03 * n(1), .4, 1.2)[..., None]; im *= (1 - .55 * np.clip(np.linspace(-.6, 1, h), 0, 1))[:, None, None]
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(path); return path
