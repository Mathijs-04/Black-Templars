"""The shrine. Builds it, then renders it once per light source, so the page can move each light on its own.

    python scene.py [--draft] [--only moon,paint,...] [--crop x0,x1,z0,z1] [--out DIR] [--scale 200]
"""
import sys, json, argparse, time
from relics import *

ap = argparse.ArgumentParser()
ap.add_argument('--draft', action='store_true'); ap.add_argument('--only', default=''); ap.add_argument('--crop', default='')
ap.add_argument('--out', default=str(CACHE)); ap.add_argument('--scale', type=float, default=200); ap.add_argument('--samples', type=int, default=0)
A = ap.parse_args(); OUT = pathlib.Path(A.out); OUT.mkdir(parents=True, exist_ok=True)
W, H, MID = 20.4, 10.2, -.5                                                  # what the camera sees, in units of 100 CSS px

bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(11)
ST = stone('stone', (.022, .029, .038), (.078, .096, .118), .3, .7, .5); STW = stone('wallstone', (.016, .02, .026), (.052, .062, .075), .2, .75, .3); STL = stone('palestone', (.06, .07, .084), (.17, .195, .225), .35, .7, .5)
G = gold(); GO = gold('oldgold', (.5, .3, .1), .42, 1.0, 1.4); IR = iron(); IRD = iron('darkiron', (.04, .042, .048), .35, .32, .8); SOOT = Nodes('soot'); SOOT.set(color=SOOT.mix(SOOT.noise(3, 4, .6, 8), (.004, .004, .005), (.016, .015, .016)), rough=.55, normal=SOOT.bump(SOOT.noise(8, 4, .6, 9), .006)); SOOT = SOOT.m; BLADE = iron('blade', (.3, .31, .32), .12, .26, 0); STEEL = iron('steel', (.17, .175, .185), .3, .3, .7)
BN = bone(); WX = wax(); SW = sealwax(); LT = leather(); RB = ruby(); CL = cloth()
PAGE = Nodes('page'); PAGE.set(color=(.42, .32, .18), rough=.8, normal=PAGE.bump(PAGE.noise(30, 2, .5, 3, stretch=(1, 8, .2)), .01)); PAGE = PAGE.m
CLUSTERS = ('La', 'Lb', 'Lc', 'Ld', 'Le', 'Ra', 'Rb', 'Rd', 'Re')       # side, then: niche, floor, step, shelf, warden
LIGHTS = {k: [] for k in ('moon', 'paint', 'crown', 'wake') + CLUSTERS}; FLAMES = []; SPOTS = {}
CR, FI, SKB = crocket(ST), finial(ST), skull(BN, seed=41)
for o in (CR, FI, SKB): o.location = (0, 0, -60)


# ---------------------------------------------------------------- lights
def glow(group, loc, watts, col, r=.03):
    l = bpy.data.lights.new(group, 'POINT'); l.energy = watts; l.color = col; l.shadow_soft_size = r
    o = bpy.data.objects.new(group, l); bpy.context.scene.collection.objects.link(o); o.location = loc; LIGHTS[group].append(o); return o


def lit(group, x, y, z, r, h, seed, watts=1.0, lean=.05):
    ob, tip = candle(WX, r, h, seed, lean); ob.location = (x, y, z); p = (x + tip[0], y + tip[1], z + tip[2]); s = min(1.25, max(.6, r / .075))
    FLAMES.append(dict(p=[p[0], p[1], p[2]], s=s, g=group)); glow(group, (p[0], p[1], p[2] + .09 * s), 9.5 * watts * s, (1, .52, .19), .028); return ob


def stub(x, y, z, r, h, seed): candle(WX, r, h, seed, .08)[0].location = (x, y, z)


# ---------------------------------------------------------------- the painting, behind three lancets
CX, CW, CB, CS, CRISE = 0, 1.45, -1.3, .95, 1.75                  # centre arch: middle, half width, sill, spring line, rise
SX, SWD, SS, SRISE = 2.52, .62, .5, 1.02                          # side arches
PX, PZ, PS = 1190, 688, 1 / 262                                   # painting pixel shown at the middle, units per pixel


def painting():
    x0, x1 = -PX * PS, (2048 - PX) * PS; zt = .62 + PZ * PS; zb = zt - 1366 * PS; y = .34
    n = Nodes('painting'); uv = n.t.nodes.new('ShaderNodeUVMap').outputs[0]; col = n.image(HERE.parent / 'Black-Templars.webp', uv)['Color']
    soot = n.ramp(n.ao(.5), .2, .95, .12, 1); age = n.ramp(n.noise(1.2, 6, .6, 77), .3, .7, .72, 1.05)
    dim = n.mul(soot, age); crack = n.ramp(n.voronoi(26), .0, .035)
    c = n.mix(n.mul(n.math('SUBTRACT', 1.0, crack), .35), col, (.02, .01, .005)); c = n.mix(dim, (0, 0, 0), c)
    lp = n.t.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray']; gain = n.t.nodes.new('ShaderNodeValue'); gain.outputs[0].default_value = 1.0
    n.set(color=n.mix(.8, c, (0, 0, 0)), rough=.42, spec=.3, emit=c, power=n.mul(gain.outputs[0], n.ramp(lp, 0, 1, 5.0, .62)), normal=n.bump(n.add(n.mul(crack, .4), n.noise(70, 3, .5, 78)), .004))
    V, F, U = [], [], []
    for out in (arch(0, 1.56, -1.45, .95, 1.84), arch(-2.52, .72, -1.45, .5, 1.12), arch(2.52, .72, -1.45, .5, 1.12)):
        k = len(V); V += [(x, y, z) for x, z in out]; F.append(tuple(range(k, len(V)))); U += [((x - x0) / (x1 - x0), (z - zb) / (zt - zb)) for x, z in out]
    return mesh('painting', V, F, n.m, uvs=U), gain.outputs[0]


PAINT, PAINT_POWER = painting()
SPOTS['painting'] = [-PX * PS, .62 + PZ * PS, (2048 - PX) * PS, .62 + PZ * PS - 1366 * PS]
centre = arch(CX, CW, CB, CS, CRISE, 34); sides = [arch(s * SX, SWD, CB, SS, SRISE, 24) for s in (-1, 1)]

M_OUT = [(0, -.02), (0, .02), (.018, .05), (.03, .05), (.045, .02), (.06, .015), (.085, .085), (.115, .12), (.145, .12), (.165, .085), (.17, .04), (.2, .03), (.215, .06), (.235, .06), (.25, 0)]

# ---------------------------------------------------------------- the wall behind: great blocks, two pilasters, ribs, pipes
random.seed(5); z = -5.0; row = 0
while z < 5.2:
    h = random.choice((.62, .74, .86)); x = -10.5 + (row % 2) * .7
    while x < 10.5:
        w = random.uniform(1.1, 1.9); d = random.uniform(-.05, .05)
        box(x + .014, x + w - .014, .62 + d, 1.4, z + .014, z + h - .014, STW, .035, 3); x += w
    z += h; row += 1
box(-11, 11, .95, 1.2, -5, 5.5, IRD, 0)
for s in (-1, 1):
    for dx, r in ((0, .34), (-.36, .14), (.36, .14)): lathe([(r, -5), (r, 5)], STW, (s * 6.15 + dx, .62, 0), 32)
    for zz in (-2.9, 1.6): lathe([(.4, 0), (.5, .04), (.5, .12), (.4, .18), (.38, .26), (.44, .3), (.4, .36)], STW, (s * 6.15, .62, zz), 32)
    for zz in (-1.0, 3.1):                                        # steel bands bolted round them
        box(s * 6.15 - .62, s * 6.15 + .62, .12, .5, zz - .13, zz + .13, IRD, .02)
        for dx in (-.5, -.17, .17, .5): bolt(s * 6.15 + dx, .12, zz, .05, STEEL, IR)
    for k, (dx, r) in enumerate(((5.2, .05), (5.34, .034), (7.2, .07), (7.42, .04))):
        pts = [(s * (dx + .02 * math.sin(q * 2.1 + k)), .5, -5 + q * .9) for q in range(13)]; (hose if k in (0, 2) else tube)(pts, r, IR)
    w = warden(STW, .014, SKB, GO); place(w, (s * 8.0, .25, -2.9), 2.0); box(s * 8 - .95, s * 8 + .95, -.45, .9, -5, -2.9, STW, .05)

# a great arch over everything, in two orders, and a plinth at the floor
for hw, sc, y in ((5.72, 2.4, .5), (5.2, 1.6, .58)): sweep(arch(0, hw, -5.6, 1.1, 5.6, 40), [(u * sc, v * sc * 1.6) for u, v in M_OUT], STW, y)
box(-11, 11, -.9, .9, -6, -5.2, STW, .04)

# ---------------------------------------------------------------- the stone front: one slab with the three lancets cut out
gz = 3.18                                                         # the gable's point
outline = [(-3.22, CB - .06), (-3.22, 1.98), (-2.0, 1.98), (-1.82, 2.25), (0, gz + .32), (1.82, 2.25), (2.0, 1.98), (3.22, 1.98), (3.22, CB - .06)]
plate([outline, centre] + sides, -.02, .5, ST, .015)
M_IN = [(-.005, -.4), (-.005, -.16), (-.06, -.13), (-.075, -.1), (-.06, -.07), (-.005, -.06), (0, .01)]
sweep(centre, M_OUT, ST, -.02); sweep(centre, M_IN, ST, -.02)
for p in sides: sweep(p, [(u * .66, v * .8) for u, v in M_OUT], ST, -.02); sweep(p, M_IN, ST, -.02)
sweep(centre, [(-.022, .0), (-.02, .022), (-.002, .03), (.012, .022), (.014, 0)], G, -.02)                # gilt fillets against the painting
for p in sides: sweep(p, [(-.016, .0), (-.014, .018), (-.001, .024), (.01, .018), (.012, 0)], G, -.02)
sweep(centre, [(.124, .0), (.124, .012), (.136, .012), (.136, 0)], GO, -.138)
for s in (-1, 1):                                                 # quatrefoils, gilt, with a garnet
    for (x, z, r) in ((s * 1.82, 1.76, .17), (s * 3.02, 1.73, .13)):
        sweep(foil(x, z, r, 4), [(-.02, 0), (-.012, .03), (.012, .03), (.02, 0)], GO, -.02, closed=True); rivet(x, -.02, z, r * .3, RB)

# gable with crockets, side parapets
gab = [(-2.0, 1.98), (-1.82, 2.25), (0, gz + .32), (1.82, 2.25), (2.0, 1.98)][::-1]
sweep(gab, [(-.07, 0), (-.07, .1), (-.03, .16), (.03, .2), (.07, .2), (.1, .12), (.1, -.1)], ST, -.02, smooth=False); sweep(gab, [(-.052, 0), (-.046, .014), (-.034, .014), (-.028, 0)], G, -.15)
for s in (-1, 1):
    a, b = np.array((1.82, 2.25)), np.array((0.0, gz + .32)); th = math.atan2(b[1] - a[1], a[0] - b[0])
    for t in (.05, .16, .27, .38, .49, .6):
        p = a + (b - a) * t + np.array((math.sin(th), math.cos(th))) * .1
        copy(FI, (s * p[0], -.1, p[1]), (0, s * th, 0), .52)
    sweep([(s * 2.02, 2.0), (s * 3.3, 2.0)][::-s], [(-.06, 0), (-.05, .08), (.0, .12), (.03, .18), (.08, .18), (.09, -.1)], ST, -.02, smooth=False)
    for i in range(6):                                            # pierced battlement of little arches
        x = s * (2.17 + i * .19); plate([[(x - .085, 2.08), (x + .085, 2.08), (x + .085, 2.28), (x, 2.4), (x - .085, 2.28)], arch(x, .045, 2.12, 2.22, .07, 6)], -.12, .06, ST, .006)
    spire(s * 1.98, -.08, 1.96, .3, 1.5, ST, CR, FI)


# ---------------------------------------------------------------- mullions and outer piers with the wardens
def shaft(x, y, r, z0, z1, mat=ST, rings=True):
    lathe([(r, z0), (r, z1)], mat, (x, y, 0), 24)
    lathe([(r * 1.9, 0), (r * 1.9, .05), (r * 1.5, .08), (r * 1.7, .12), (r * 1.2, .17), (r, .2)], mat, (x, y, z0), 24)
    lathe([(r, 0), (r * 1.25, .02), (r * 1.1, .05), (r * 1.5, .15), (r * 2.1, .2), (r * 2.1, .25)], G if rings else mat, (x, y, z1 - .25), 24)


for s in (-1, 1):
    for x, r, z1 in ((s * (CW + .2), .075, .98), (s * (CW + .2) - .1, .04, .98), (s * (CW + .2) + .1, .04, .98)): shaft(x, -.12, r, CB - .02, z1)
    x = s * 3.62
    box(x - .4, x + .4, -.1, .6, -1.95, 2.5, ST, .025); box(x - .47, x + .47, -.2, .5, -1.95, -1.5, ST, .025)
    for dx in (-.33, .33): shaft(x + dx, -.14, .045, -1.5, 1.75)
    sweep(arch(x, .27, -1.0, 1.1, .42, 14), [(0, -.02), (0, .04), (.025, .06), (.05, .05), (.06, .02), (.06, 0)], ST, -.1)
    w = warden(STL, face=SKB, metal=G); place(w, (x, -.22, -1.14), 1.0); lathe([(.02, -.34), (.12, -.28), (.2, -.16), (.3, -.1), (.36, -.06), (.36, 0), (0, 0)], ST, (x, -.2, -1.14), 10)
    for zz, hw in ((1.58, .44), (1.72, .4)): box(x - hw, x + hw, -.46, 0, zz, zz + .07, ST, .015)        # canopy over the warden
    sweep([(x + .4, 1.5), (x, 2.02), (x - .4, 1.5)], [(0, 0), (0, .08), (.03, .1), (.06, .07), (.06, 0)], ST, -.46, smooth=False); rivet(x, -.47, 1.7, .05, RB)
    for q in (.2, .48): copy(CR, (x + .4 * (1 - q) + .05, -.5, 1.55 + .52 * q), (0, -.45, 0), .55); copy(CR, (x - .4 * (1 - q) - .05, -.5, 1.55 + .52 * q), (0, -.45, math.pi), .55)
    plate([[(x - .4, 1.5), (x + .4, 1.5), (x, 2.02)]], -.44, .12, ST, .006)
    spire(x, -.02, 2.5, .48, 1.75, ST, CR, FI); spire(x - .36, .1, 2.1, .2, 1.15, ST, CR, FI); spire(x + .36, .1, 2.1, .2, 1.15, ST, CR, FI)
    box(x - .5, x + .5, -.2, .3, 2.19, 2.37, IR, .014)            # steel clamps hold the old stone together
    for dx in (-.4, 0, .4): bolt(x + dx, -.2, 2.28, .048, STEEL, IR)

# ---------------------------------------------------------------- the girder with the oath, bolted across
gy = -.34
box(-4.12, 4.12, gy + .06, .4, -1.83, -1.37, IRD, .012)
for zz in (-1.36, -1.84): box(-4.16, 4.16, gy - .05, .4, zz - .035, zz + .035, IR, .014)
TP = Nodes('titleplate'); bg = TP.noise(5, 6, .6, 91); TP.set(color=TP.mix(TP.ramp(bg, .35, .7), (.012, .012, .014), (.035, .034, .036)), metal=.8, rough=TP.ramp(bg, .3, .7, .3, .55), normal=TP.bump(bg, .01)); TP = TP.m
box(-2.62, 2.62, gy, gy + .1, -1.77, -1.43, TP, .012)
sweep([(-2.64, -1.78), (2.64, -1.78), (2.64, -1.42), (-2.64, -1.42)][::-1], [(-.018, 0), (-.014, .022), (.014, .022), (.018, 0)], G, gy, closed=True)
LETTER = gold('letter', (1, .66, .22), .5, .12, .6); LETTER.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .35
for lk in list(LETTER.node_tree.links):
    if lk.to_socket.name == 'Metallic': LETTER.node_tree.links.remove(lk)
text('Ferro et Igne Vigilamus', .335, (0, gy - .008, -1.59), LETTER, depth=.014, bev=.005, spacing=1.1, width=4.55)
for s in (-1, 1):
    for i, x in enumerate((2.86, 3.36, 3.86)): bolt(s * x, gy + .06, -1.6, .125, STEEL, GO if i % 2 == 0 else IR)
    plate([shift(cross_outline(.1, .12, .48, .12), s * 2.46, -1.6)], gy - .004, .012, G, .003)
for x in np.arange(-4.05, 4.1, .18): rivet(x, gy - .05, -1.36, .02, STEEL); rivet(x, gy - .05, -1.84, .02, STEEL)

# ---------------------------------------------------------------- below it: five niches for lights and relics
zb, zt = -3.42, -1.9
nich = [(-3.3, .5), (-1.83, .47), (0, .72), (1.83, .47), (3.3, .5)]
holes = [arch(x, hw, zb + .06, zt - .18 - hw * 1.02, hw * .98, 18) for x, hw in nich]
plate([[(-4.05, zb - .2), (4.05, zb - .2), (4.05, zt + .05), (-4.05, zt + .05)]] + holes, -.3, .5, ST, .014)
box(-4.0, 4.0, .5, .75, zb - .2, zt, STW, 0); box(-4.05, 4.05, -.28, .6, zb - .3, zb + .06, ST, .01)
for i, h in enumerate(holes):
    sweep(h, [(0, -.3), (0, .02), (.02, .05), (.04, .05), (.055, .02), (.08, .02), (.095, .06), (.115, .06), (.13, 0)], ST, -.3); sweep(h, [(-.014, -.02), (-.012, .014), (.008, .018), (.012, 0)], G if i in (1, 2, 3) else GO, -.3)
for x in (-2.56, -1.06, 1.06, 2.56, -4.0, 4.0):
    shaft(x, -.36, .06, zb + .04, zt - .02); box(x - .15, x + .15, -.5, -.2, zb - .1, zb + .05, ST, .014)
    box(x - .12, x + .12, -.25, .6, zb, zt, ST, 0)                # partitions, so each niche keeps its own light

# the middle: the skull of Saint Aldemar, crowned in iron, on a cushion
place(skull(BN, seed=7, step=.005), (0, -.04, -2.665), .9, (-.04, 0, 0))
c = Clay((-.55, -.4, -.14), (.55, .4, .14), .014); d = c.box((0, 0, 0), (.46, .32, .075), .07); d = d - .03 * np.cos(c.x * 3.2) * np.cos(c.y * 4.4) * (np.abs(c.z) < .13) + .008 * np.sin(c.x * 28 + 9 * c.y)
c.mesh(d, CL, 'cushion').location = (0, 0, -3.2)
for sx in (-1, 1): place(finial(G), (sx * .47, -.27, -3.2), .34, (0, sx * 1.7, 0))
cr = lathe([(.385, 0), (.4, .015), (.4, .075), (.385, .09), (.37, .075), (.37, .015)], G, (0, .04, -2.43), 56); cr.scale = (.86, 1.13, 1); cr.rotation_euler = (-.1, 0, 0)
for i in range(13):
    a = -math.pi / 2 + (i - 6) * .33; p = lathe([(.028, 0), (.02, .04), (0, .17)], STEEL, (.385 * .86 * math.cos(a), .04 + .435 * math.sin(a), -2.345 - .04 * math.sin(a) * -1), 6); p.rotation_euler = (-.1 + .25 * math.sin(a), .25 * math.cos(a), 0)
    rivet(.4 * .86 * math.cos(a), .04 + .453 * math.sin(a), -2.385 - .012 * math.sin(a), .018, G)
# left: the book of Saint Ysolde. Right: the broken blade of Saint Corvane in its monstrance
for o in book(LT, G, PAGE, .56, .74, .2): o.matrix_world = Matrix.Translation((-1.83, -.02, zb + .16)) @ Matrix.Rotation(-.1, 4, 'X') @ Matrix.Rotation(.16, 4, 'Z') @ o.matrix_basis
chain([(-2.1, .1, -2.72), (-2.135, -.08, -2.76), (-2.06, -.2, -2.84), (-1.83, -.25, -2.93), (-1.6, -.2, -2.84), (-1.525, -.02, -2.76), (-1.56, .15, -2.72)], .04, IR); box(-2.18, -1.48, -.2, .3, zb + .05, zb + .16, ST, .012)
bx = 1.83
lathe([(.25, 0), (.26, .025), (.2, .05), (.1, .075), (.055, .11), (.05, .14), (.085, .165), (.05, .19), (.0, .2)], G, (bx, -.02, zb + .06), 48)
lathe([(0, 0), (.04, .01), (.062, .045), (.04, .08), (0, .09)], G, (bx, -.06, zb + .25), 24); rivet(bx, -.125, zb + .295, .026, RB)      # pommel
lathe([(.03, 0)] + [(.034 + .007 * (i % 2), .012 + i * .014) for i in range(14)] + [(.03, .21)], LT, (bx, -.06, zb + .33), 20)           # wired grip
guard = [(.0, .035), (.1, .03), (.2, .05), (.27, .085), (.285, .05), (.255, .0), (.2, -.02), (.1, -.025), (0, -.04)]
plate([guard + [(-x, z) for x, z in reversed(guard[1:-1])]], -.1, .075, G, .012).location = (bx, 0, zb + .565); rivet(bx, -.11, zb + .565, .028, RB)
def sword(stations, y=-.06, t=.04):
    """Blade with a flat fuller and two ground bevels; each station is (height, left edge, right edge, height offset left, right)."""
    v, f = [], []
    for z, l, r, dl, dr in stations:
        c = (l + r) / 2; w = (r - l) * .16; m = (dl + dr) / 2
        v += [(l, 0, z + dl), (c - w, -t, z + m + .25 * (dl - m)), (c - w * .55, -t * .62, z + m), (c + w * .55, -t * .62, z + m), (c + w, -t, z + m + .25 * (dr - m)), (r, 0, z + dr), (c + w, t, z + m), (c - w, t, z + m)]
    for j, d in enumerate((.0, -.05, .035, -.03, .03, .0, .03, -.05)): v[-8 + j] = (v[-8 + j][0], v[-8 + j][1], v[-8 + j][2] + d)      # the break is ragged
    n = len(stations)
    for i in range(n - 1): f += [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for j in range(8)]
    f += [tuple(range(8)), tuple(range(n * 8 - 8, n * 8))]
    o = fix_normals(mesh('sword', v, f, SWORD)); o.location = (bx, y, zb + .58); return o
SWORD = Nodes('sword'); q = SWORD.noise(5, 5, .6, 51); hl = SWORD.noise(16, 4, .6, 52, stretch=(6, 1, .3))
SWORD.set(color=SWORD.mix(SWORD.ramp(q, .5, .72), (.5, .5, .5), (.24, .2, .165)), metal=.82, rough=SWORD.ramp(hl, .3, .7, .34, .5), normal=SWORD.bump(hl, .0025)); SWORD = SWORD.m
sword([(0, -.088, .088, 0, 0), (.2, -.085, .085, 0, 0), (.36, -.082, .082, 0, 0), (.37, -.068, .081, 0, 0), (.385, -.08, .08, 0, 0), (.47, -.077, .077, .11, -.07)])
NI = Nodes('niello'); NI.set(color=(.006, .005, .004), rough=.5); NI = NI.m
for x, t, w in ((-1.83, 'Liber S. Ysoldae', .8), (0, 'Caput S. Aldemari', 1.1), (1.83, 'Gladius S. Corvani', .8)):
    plate([[(x - w / 2 - .09, zb - .07), (x - w / 2 - .03, zb - .16), (x + w / 2 + .03, zb - .16), (x + w / 2 + .09, zb - .07), (x + w / 2 + .03, zb + .02), (x - w / 2 - .03, zb + .02)]], -.37, .07, GO, .01)
    text(t, .145, (x, -.372, zb - .07), NI, depth=.004, bev=0, width=w * .97)

# ---------------------------------------------------------------- steps at the foot
box(-4.7, 4.7, -.95, .6, -3.95, -3.62, ST, .03, 3); box(-5.5, 5.5, -1.5, .6, -5.2, -3.95, ST, .04, 3)
INC = gold('incised', (.62, .38, .13), .4, .7, 1.0)
for o in eagle(G, RB, IRD): o.matrix_world = Matrix.Translation((0, -1.53, -4.35)) @ Matrix.Scale(.74, 4) @ o.matrix_basis
rib = [(x, -5.0 + .035 * math.cos(x * 2.1)) for x in np.linspace(-1.5, 1.5, 40)]
V = [(x, -1.6 - .05 * math.cos(x * 4.2), z + dz) for x, z in rib for dz in (-.15, .13)]; mesh('scroll', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(39)], TP, smooth=True).modifiers.new('s', 'SOLIDIFY').thickness = .03
for dz in (-.15, .13): tube([(x, -1.625 - .05 * math.cos(x * 4.2), z + dz) for x, z in rib], .012, G, 6)
for i, (w, x) in enumerate((('Ultima', -.8), ('cadit', .0), ('candela', .81))): text(w, .255, (x, -1.69, (-5.03, -4.99, -5.03)[i]), LETTER, depth=.006, bev=.002, spacing=1.06).rotation_euler = (math.pi / 2, (-.05, 0, .05)[i], 0)
for s in (-1, 1):
    for x in (4.4, 4.0): bolt(s * x, -.95, -3.8, .06, STEEL, IR)
    for i in range(8):                                            # blind arcade along the step, gilt, a skull in every third bay
        x = s * (2.18 + i * .44); o = arch(x, .17, -5.0, -4.5, .24, 10); sweep(o, [(0, -.03), (0, .03), (.02, .045), (.035, .02), (.035, 0)], ST, -1.5); sweep(o, [(-.012, 0), (-.01, .02), (0, .025), (.004, 0)], GO, -1.5)
        plate([o], -1.512, .02, SOOT, .002)
        if i % 3 != 1: plate([shift(cross_outline(.11, .12, .48, .12), x, -4.62)], -1.53, .03, INC, .005)
    box(min(s * 1.9, s * 5.5), max(s * 1.9, s * 5.5), -1.56, -1.4, -4.12, -4.02, ST, .015)
    for i in range(15): rivet(s * (2.0 + i * .245), -1.56, -4.07, .026, GO)

# candles. Each side is one group of flames, lit and snuffed together
random.seed(3)
for s, g in ((-1, 'L'), (1, 'R')):
    q = 0 if s < 0 else 40
    for i, (x, y, r, h, w) in enumerate(((3.3, .22, .085, .78, 1), (3.06, .1, .07, .52, .8), (3.52, .12, .075, .6, .9), (3.2, -.1, .06, .3, .7), (3.43, -.12, .055, .22, .6))): lit(g + 'a', s * x, y, zb + .07, r, h * (1.0 + .08 * s * (-1) ** i), 10 + i + q, w)
    stub(s * 3.67, -.08, zb + .07, .06, .14, 18 + q); stub(s * 2.98, -.14, zb + .07, .05, .12, 19 + q)
    for i, (x, y, z, r, h, w) in enumerate(((4.62, -.5, -3.62, .11, 1.12, 1.5), (4.38, -.62, -3.62, .09, .72, 1.1), (4.98, -1.0, -3.95, .1, .86, 1.2), (4.72, -1.12, -3.95, .08, .5, 1), (5.25, -.85, -3.95, .085, .56, 1.1))):
        lit(g + 'b', s * x, y, z, r, h * (1 + .1 * s * (-1) ** i), 24 + i + q, w)
    for i, (x, y, z, r, h) in enumerate(((4.2, -.75, -3.62, .07, .24), (4.5, -1.25, -3.95, .075, .2), (5.1, -1.28, -3.95, .07, .16), (5.36, -1.15, -3.95, .06, .22), (4.28, -1.15, -3.95, .06, .3))): stub(s * x, y, z, r, h, 34 + i + q)
    wax_spill(WX, .5, .55, 9, 3 + q, .62).location = (s * 4.85, -1.585, -3.95); wax_spill(WX, .28, .3, 6, 4 + q, .3).location = (s * 4.42, -.95, -3.62); wax_spill(WX, .4, .35, 7, 5 + q, .28).location = (s * 3.3, -.28, zb + .065)
# the fallen, in heaps on the steps
heaps = [(-3.85, -1.12, -3.95, .46, .5, 1), (-3.42, -1.2, -3.95, .42, -.4, 0), (-3.66, -.98, -3.66, .4, .1, 0), (-3.02, -1.25, -3.95, .38, .7, 1), (3.8, -1.14, -3.95, .46, -.35, 1), (3.38, -1.22, -3.95, .4, .5, 0), (3.6, -1.0, -3.67, .38, -.9, 1), (2.98, -1.2, -3.95, .37, .2, 0), (-2.64, -1.3, -3.95, .33, -.5, 0), (2.62, -1.32, -3.95, .33, -.2, 0)]
SK = [skull(BN, jaw=False, seed=20 + i, tooth_gaps=((0, i), (0, (i * 3) % 5))) for i in range(3)]
for o in SK: o.location = (0, 0, -80)
for i, (x, y, z, sc, rz, roll) in enumerate(heaps): copy(SK[i % 3], (x, y, z + .33 * sc), (-.12 + .1 * roll, .14 * (-1) ** i * roll, rz), sc)
for s, seeds in ((-1, 70),):                                       # on the right stands the candle the visitor carries
    for i, (x, h, r) in enumerate(((2.2, .34, .06), (2.02, .2, .05), (2.36, .16, .05))):
        if i < 2: lit('Lc', s * x, -1.12 - .06 * (i % 2), -3.95, r, h, seeds + i, .7)
        else: stub(s * x, -1.2, -3.95, r, h, seeds + i)
    wax_spill(WX, .24, .42, 5, seeds, .3).location = (s * 2.18, -1.585, -3.95)

# ---------------------------------------------------------------- dense ornament: skull friezes, corbels, war cloths, small lights
for s in (-1, 1):
    for i in (1, 4, 7): copy(SK[i % 3], (s * (2.18 + i * .44), -1.45, -4.68), (-.05, 0, .1 * s), .3)
    for i in range(6): copy(SK[i % 3], (s * (2.14 + i * .205), -.13, 1.9), (0, 0, random.uniform(-.3, .3)), .13)
    copy(SK[1], (s * 3.62, -.4, 2.14), (0, 0, 0), .24); copy(SK[0], (s * 3.62, -.34, -1.3), (0, 0, 0), .3)
    for x in (1.06, 2.56, 4.0): copy(SK[2], (s * x, -.42, -2.06), (0, 0, .1 * s), .2)
    copy(SK[0], (s * 1.65, -.22, 1.2), (0, 0, -.2 * s), .27)
    for wing in (-1, 1):                                          # gilt wings on the corbel skulls
        V, F = [], []
        for k in range(5): feather(V, F, (.06, .05 - .025 * k), .62 - .26 * k, .27 - .03 * k, .026, .25, -.004 * k, .012)
        for cx, cy, cz, sc in ((s * 1.65, -.24, 1.2, 1.0), (s * 3.62, -.42, 2.14, 1.0)): fix_normals(mesh('winglet', [(cx + wing * x * sc, cy + y, cz + z * sc) for x, y, z in V], F, G, smooth=True))
    bx2 = s * 5.95; banner(banner_image(CACHE / 'banner.png', seed=4), 1.05, 4.1, (bx2, -.05, 2.75), 5 + s); tube([(bx2 - .62, 0, 2.77), (bx2 + .62, 0, 2.77)], .035, GO, 10, smooth_path=False)
    for e in (-1, 1): place(finial(GO), (bx2 + e * .6, 0, 2.77), .5, (0, e * math.pi / 2, 0)); chain([(bx2 + e * .45, 0, 2.8), (bx2 + e * .2, .05, 3.3), (bx2, .1, 3.6)], .06, IR)
    g = 'L' if s < 0 else 'R'
    for i, (x, y, z, r, h) in enumerate(((2.42, -.2, 2.1, .05, .34), (2.62, -.22, 2.1, .042, .22), (2.95, -.2, 2.1, .05, .4), (3.95, -.4, -1.33, .05, .32), (2.1, -.36, -1.33, .0, 0))):
        if r: lit(g + ('e' if z < 0 else 'd'), s * x, y, z, r, h, 100 + i + (20 if s > 0 else 0), .45)
    wax_spill(WX, .3, .25, 6, 95 + s, .2, .011).location = (s * 2.62, -.21, 2.09)
# gold leaf scrolls in the spandrels
for s in (-1, 1):
    for (x0, z0, turn, sc) in ((1.5, 2.05, 1, 1.0), (1.72, 1.45, -1, .7), (.62, 2.93, 1, .62)):
        pts = []
        for q in np.linspace(0, 1, 26): a = q * 5.2 * turn; rr = .2 * sc * (1 - .82 * q); pts.append((s * (x0 + rr * math.cos(a)), -.035, z0 + rr * math.sin(a)))
        tube(pts, .013 * sc + .004, G, 6); V, F = [], []
        for q in (3, 7, 11, 15): p = pts[q]; feather(V, F, (p[0], p[2]), math.atan2(p[2] - z0, p[0] - s * x0) + .7 * turn * s, .1 * sc, .024 * sc, .5 * turn * s, -.03, .012)
        fix_normals(mesh('leaf', V, F, G, smooth=True)); rivet(pts[-1][0], -.035, pts[-1][2], .025 * sc, RB)
# a gilt sunburst behind the saint's skull
for i in range(21):
    a = math.pi * (i / 20); V, F = [], []; feather(V, F, (.2 * math.cos(a), -2.62 + .2 * math.sin(a)), a, .48 if i % 2 else .38, .032, 0, .4, .012); fix_normals(mesh('ray', V, F, G, smooth=True))

# ---------------------------------------------------------------- the great cross at the top, with its halo of blades
hx, hz = 0, 3.36
for i in range(24):
    a = TAU * (i + .5) / 24; L = 1.16 if i % 2 else .98
    if math.sin(a) < -.3: continue                                # none over the painting
    b = lathe([(.0, 0), (.045, .02), (.026, L - .62), (0, L - .5)], G, (hx + .6 * math.cos(a), -.2, hz + .6 * math.sin(a)), 4); b.rotation_euler = (0, math.pi / 2 - a, 0); b.scale = (1, .6, 1)
sweep(circle(hx, hz, .6, 72), [(-.05, 0), (-.045, .04), (-.02, .06), (.02, .06), (.045, .04), (.05, 0)], G, -.17, closed=True)
for i in range(24): a = TAU * i / 24; rivet(hx + .6 * math.cos(a), -.232, hz + .6 * math.sin(a), .016, STEEL)
EN = Nodes('enamel'); EN.set(color=EN.mix(EN.ramp(EN.ao(.06), .9, .5), (.008, .008, .009), (.001, .001, .001)), rough=EN.ramp(EN.noise(7, 5, .6, 3), .3, .7, .16, .4), coat=.6, coat_rough=.15, normal=EN.bump(EN.noise(9, 4, .6, 4), .005))
great_cross(hx, -.28, hz, .72, EN.m, G, RB, RB)

# ---------------------------------------------------------------- oaths sealed to the stone
OATHS = [(-1.65, .34, .5, 1.15, .06, ['By this wax', 'I am bound', 'to tend the', 'lamp, to hold', 'the broken', 'wall, & to ask', 'no relief', 'before dawn.']),
         (1.66, .62, .46, .98, -.05, ['My shield is', 'the threshold.', 'What would', 'come in must', 'first come', 'through me.']),
         (-2.98, -1.5, .34, .78, -.07, ['Ash I was,', 'ash I shall be;', 'between them', 'let me burn.']),
         (3.05, -1.47, .36, .7, .09, ['One lamp lit', 'is a fortress', 'still held.']),
         (4.2, 1.0, .42, 1.1, -.06, ['Count not the', 'dark. Count', 'the candles.', 'Light one', 'more.']),
         (-4.0, 1.25, .38, .9, .08, ['We were few.', 'We were late.', 'We came', 'regardless.'])]
random.seed(9); SPOTS['oaths'] = []
for i, (x, z, w, L, t, words) in enumerate(OATHS):
    y = gy - .1 if z < -1.3 else -.33
    p = parchment_image(CACHE / f'oath{i}.png', words, seed=50 + i, size=43, h=int(340 * L / w)); parchment(p, w, L, (x, y, z), 60 + i, t)
    if i % 2 == 0: p2 = parchment_image(CACHE / f'oathb{i}.png', ['Witnessed', 'in ash, in wax,', 'in candle', 'smoke.'], seed=70 + i, size=43, h=int(340 * L * .8 / w)); parchment(p2, w * .9, L * .8, (x + .08, y + .07, z), 81 + i, t - .2, .05)
    sl = seal(SW, .155 if w > .4 else .125, 5 + i); sl.location = (x, y - .07, z - .02); sl.rotation_euler = (0, random.uniform(-.4, .4), 0); SPOTS['oaths'].append([x, z - L * .4, L * .55])

# ---------------------------------------------------------------- brackets for the censers, chains, hoses
HOOKS = []
for s in (-1, 1):
    x = s * 5.02; z = 2.62
    tube([(s * 3.95, -.1, z - .75), (s * 4.3, -.35, z - .6), (s * 4.75, -.5, z - .2), (x, -.55, z + .02)], .032, IR); box(min(s * 3.95, x + s * .12), max(s * 3.95, x + s * .12), -.6, -.5, z, z + .1, IR, .014)
    tube([(x + s * .12, -.55, z + .05), (x + s * .3, -.55, z + .07), (x + s * .33, -.55, z + .22), (x + s * .2, -.55, z + .26)], .03, IR); box(s * 3.95 - .06, s * 3.95 + .06, -.62, 0, z - .9, z + .25, IR, .014)
    for zz in (z - .75, z + .05): bolt(s * 3.95, -.62, zz, .045, STEEL)
    tube(circle3(x, -.55, z - .07, .06, 0), .018, IR, 8, cyclic=True); HOOKS.append([x, -.55, z - .13])
    chain([(s * 4.35, -.55, z + .02), (s * 4.36, -.5, z - .5), (s * 4.5, -.3, 1.2), (s * 5.4, .1, .9), (s * 6.0, .3, 2.6)], .085, IR); chain([(s * 4.1, -.3, -1.6), (s * 4.5, -.45, -2.3), (s * 5.3, -.2, -2.35), (s * 6.0, .05, -1.0)], .1, IR)
    hose([(s * 3.2, .2, 2.2), (s * 3.22, .3, 3.0), (s * 3.5, .35, 3.45), (s * 4.1, .35, 3.1), (s * 4.6, .4, 2.0), (s * 4.7, .45, .4), (s * 4.75, .4, -2), (s * 4.7, .3, -4)], .055, IR); hose([(s * 3.05, .2, 2.2), (s * 3.05, .3, 3.2), (s * 3.5, .35, 3.85), (s * 4.5, .4, 3.4), (s * 4.95, .45, 1.6), (s * 4.95, .4, -1), (s * 5.0, .3, -4)], .04, IRD)


# ---------------------------------------------------------------- the lights
def soft(loc, aim, watts, col, size, spread=math.pi):
    l = bpy.data.lights.new('soft', 'AREA'); l.energy = watts; l.color = col; l.size = size; l.spread = spread
    o = bpy.data.objects.new('soft', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); LIGHTS['moon'].append(o)


soft((-7.5, -7.5, 8), (.6, 0, 0), 330, (.56, .7, .78), 1.4, 1.2); soft((3, -12, 5), (0, 0, -1), 34, (.5, .56, .6), 9)
for s in (-1, 1): glow('crown', (s * .62, .25, 3.5), 14, (1, .52, .2), .08); glow('crown', (s * 1.2, -.9, 3.0), 4, (1, .6, .3), .2); glow('crown', (s * 1.83, -.42, -2.3), 3.2, (1, .5, .18), .04)
glow('crown', (0, .3, 3.95), 14, (1, .52, .2), .1); glow('crown', (0, -.62, -2.05), 4.5, (1, .5, .18), .05); glow('crown', (0, .38, -2.45), 3, (1, .5, .16), .04); glow('crown', (0, -2.6, -3.6), 16, (1, .58, .28), .3)
glow('wake', (0, .35, 3.4), 60, (1, .13, .03), .15)
for s in (-1, 1): glow('wake', (s * 6, -.8, -4), 60, (1, .13, .03), .15)
for s in (-1, 1): glow('Lb' if s < 0 else 'Rb', (s * 5.6, -1.6, -1.2), 22, (1, .55, .24), .4)
LETTER_E, RB_E, INC_E = (m.node_tree.nodes['Principled BSDF'] for m in (LETTER, RB, INC))

# ---------------------------------------------------------------- camera and rendering
S = bpy.context.scene; S.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
S.cycles.device = 'GPU'; S.cycles.use_denoising = True; S.cycles.denoiser = 'OPENIMAGEDENOISE'; S.cycles.denoising_use_gpu = True; S.cycles.max_bounces = 6; S.cycles.sample_clamp_indirect = 4; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .015
S.render.use_persistent_data = True
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); S.collection.objects.link(cam); D = 30.0; cam.location = (0, -D, MID); cam.rotation_euler = (math.pi / 2, 0, 0)
cd.sensor_width = 36; cd.lens = 36 * D / W; S.camera = cam; S.world = bpy.data.worlds.new('w'); S.world.use_nodes = True; S.world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
S.render.resolution_x, S.render.resolution_y = int(W * A.scale), int(H * A.scale); S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.image_settings.exr_codec = 'ZIP'
S.cycles.samples = A.samples or (40 if A.draft else 320)


def window(x0, x1, z0, z1):
    S.render.use_border = True; S.render.use_crop_to_border = True
    S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = x0 / W + .5, x1 / W + .5, z0 / H + .5, z1 / H + .5


def solo(*gs):
    g = gs[0]
    for k, obs in LIGHTS.items():
        for o in obs: o.hide_render = k not in gs
    PAINT_POWER.default_value = 1.0 if g == 'paint' else 0
    for b, c, p in ((LETTER_E, (1, .2, .03, 1), 5), (INC_E, (1, .16, .03, 1), 3.2), (RB_E, (1, .04, .015, 1), 9)): b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = p if g == 'wake' else 0


def proj(p): k = D / (D + p[1]); return [p[0] * k, (p[2] - MID) * k]


def shot(path): S.render.filepath = str(path); t = time.time(); bpy.ops.render.render(write_still=True); print('done', path, round(time.time() - t, 1), 's', flush=True)


if A.crop: window(*map(float, A.crop.split(',')))
json.dump(dict(W=W, H=H, MID=MID, flames=[dict(x=proj(f['p'])[0], z=proj(f['p'])[1], s=f['s'], g=f['g']) for f in FLAMES], hooks=[proj(h) for h in HOOKS], painting=SPOTS['painting'], paintk=D / (D + .34), oaths=SPOTS['oaths']), open(OUT / 'layout.json', 'w'))
shrine = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT', 'CURVE')]
want = A.only.split(',') if A.only else list(LIGHTS) + ['maps', 'censer', 'taper']
for g in want:
    if g in LIGHTS: solo(g); shot(OUT / f'{g}.exr')
if 'maps' in want:                                                # surface direction, depth and colour, for the light the visitor carries
    KIND = dict(stone=1, wallstone=1, palestone=1, gold=2, oldgold=2, incised=2, iron=3, darkiron=3, steel=3, sword=3, bone=4, wax=5)
    for m in bpy.data.materials: m.pass_index = KIND.get(m.name.split('.')[0], 6)
    solo('moon'); vl = S.view_layers[0]; vl.use_pass_material_index = True; vl.use_pass_normal = vl.use_pass_position = vl.use_pass_diffuse_color = vl.use_pass_glossy_color = True
    n0 = S.cycles.samples; S.cycles.samples = 48; S.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; shot(OUT / 'maps.exr')
    S.render.image_settings.file_format = 'OPEN_EXR'; S.cycles.samples = n0; vl.use_pass_normal = vl.use_pass_position = vl.use_pass_diffuse_color = vl.use_pass_glossy_color = False
if 'censer' in want or 'taper' in want:
    for o in shrine: o.hide_render = True
    S.render.film_transparent = True; S.render.image_settings.color_mode = 'RGBA'; PAINT.hide_render = False; PAINT.visible_camera = False
if 'censer' in want:                                              # the censer alone, lit as it hangs from the left hook
    hk = HOOKS[0]; COAL = Nodes('coal'); cv = COAL.ramp(COAL.noise(16, 4, .6, 5), .42, .62); COAL.set(color=(.02, .01, .01), emit=COAL.mix(cv, (.15, .01, .0), (1, .3, .05)), power=14)
    parts = censer(G, IR, COAL.m, GO); hub = bpy.data.objects.new('hub', None); S.collection.objects.link(hub)
    for o in parts: o.parent = hub
    hub.location = hk; b = proj(hk); window(b[0] - .6, b[0] + .6, b[1] - 2.95, b[1] + .05); LIGHTS['coal'] = []
    glow('coal', (hk[0], hk[1], hk[2] - 1.9), 1.2, (1, .35, .08), .1); cb = COAL.b.inputs['Emission Strength']
    for n, gs in dict(moon=['moon'], paint=['paint'], near=['La', 'Lb', 'Lc', 'Ld', 'Le'], far=['crown', 'Ra', 'Rb', 'Rd', 'Re'], wake=['wake'], coal=['coal']).items(): solo(*gs); cb.default_value = 14 if n == 'coal' else 0; shot(OUT / f'censer-{n}.exr')
    for o in parts: o.hide_render = True
if 'taper' in want:                                               # the visitor's candle in its iron pan: by its own flame, then by the room
    tx, ty = 0, -1.2; random.seed(6); ob, tip = candle(WX, .088, .74, 207, .03); ob.location = (tx, ty, .13); parts = [ob]
    def keep(o): parts.append(o); return o
    keep(lathe([(0, .0), (.27, 0), (.31, .03), (.335, .075), (.32, .085), (.29, .045), (.2, .03), (.12, .035), (.1, .05), (.1, .2), (.118, .205), (.12, .225), (.088, .23), (.085, .06), (0, .06)], IR, (tx, ty, 0), 40))
    keep(tube([(tx + .31, ty, .05), (tx + .42, ty, .04), (tx + .5, ty, .1), (tx + .47, ty, .19), (tx + .38, ty, .2), (tx + .32, ty, .12), (tx + .33, ty, .07)], .02, GO, 8)); keep(tube([(tx + .33 * math.cos(a), ty + .33 * math.sin(a), .078) for a in np.linspace(0, TAU, 41)[:-1]], .015, G, 6, cyclic=True)); keep(tube([(tx + .121 * math.cos(a), ty + .121 * math.sin(a), .222) for a in np.linspace(0, TAU, 25)[:-1]], .013, G, 6, cyclic=True))
    sp = keep(wax_spill(WX, .2, .3, 5, 12, .12)); sp.location = (tx, ty - .16, .075); [keep(rivet(tx + .3 * math.sin(a), ty - .305 * math.cos(a), .05, .016, G)) for a in np.linspace(-1.2, 1.2, 7)]
    k = proj((tx, ty, 0)); f = proj((tx + tip[0], ty + tip[1], .13 + tip[2])); window(-.6, .6, k[1] - .12, k[1] + 1.38); LIGHTS['own'] = []
    glow('own', (tx + tip[0], ty + tip[1] - .02, .13 + tip[2] + .1), 8, (1, .52, .19), .03); glow('own', (tx - .42, ty - .6, 1.15), 9, (1, .55, .24), .12); glow('own', (tx + .5, ty - .35, 1.0), 4, (1, .42, .14), .1)
    solo('own'); shot(OUT / 'taper-own.exr'); solo('moon'); shot(OUT / 'taper-moon.exr')
    lay = json.load(open(OUT / 'layout.json')); lay['taper'] = dict(foot=.12, tip=f[1] - k[1], tipx=f[0]); json.dump(lay, open(OUT / 'layout.json', 'w'))
