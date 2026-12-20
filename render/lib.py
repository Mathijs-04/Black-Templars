"""Modelling kit for the shrine: swept mouldings, flat plates with holes, lathed parts, signed-distance sculpting and
the materials. Everything is built from numbers here; nothing is a stock model or a generated picture.

Units: 1 = 100 CSS px on the page. x right, z up, the viewer looks along +y (so 'towards the viewer' is -y)."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from skimage import measure
from scipy import ndimage as ndi

FONTS = 'C:/Windows/Fonts/'
TAU = math.tau


# ---------------------------------------------------------------- objects
def link(ob, mat=None):
    bpy.context.scene.collection.objects.link(ob)
    if mat is not None:
        ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob


def mesh(name, verts, faces, mat=None, smooth=False, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    if uvs is not None:
        lay = me.uv_layers.new(name='uv')
        for poly in me.polygons:
            for li in poly.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    me.update()
    if smooth:
        me.shade_smooth()
    return link(bpy.data.objects.new(name, me), mat)


def fix_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    return ob


def bevel(ob, w=0.015, seg=2, angle=0.6):
    m = ob.modifiers.new('bevel', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = angle
    m.harden_normals = False
    return ob


def copy(ob, loc=None, rot=None, scale=None):
    o = ob.copy(); bpy.context.scene.collection.objects.link(o)
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = rot
    if scale is not None: o.scale = (scale,) * 3 if np.isscalar(scale) else scale
    return o


def box(x0, x1, y0, y1, z0, z1, mat, bev=0.02, seg=2, name='box'):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = fix_normals(mesh(name, v, f, mat))
    return bevel(ob, bev, seg) if bev else ob


# ---------------------------------------------------------------- outlines (2D, in x/z)
def arch(cx, hw, z0, spring, rise, n=26):
    """Pointed arch outline from bottom right, up, over the point and down to bottom left."""
    r = (hw * hw + rise * rise) / (2 * hw)                    # each side is one arc, struck from the spring line
    a = math.asin(min(1, rise / r)) if r >= rise else math.pi - math.asin(rise / r)
    if rise < hw: a = math.asin(rise / r)
    right = [(cx + hw - r + r * math.cos(t), spring + r * math.sin(t)) for t in np.linspace(0, math.acos((r - hw) / r), n)]
    left = [(2 * cx - x, z) for x, z in reversed(right[:-1])]
    return [(cx + hw, z0)] + right + left + [(cx - hw, z0)]


def circle(cx, cz, r, n=48, a0=0.0):
    return [(cx + r * math.cos(a0 + TAU * i / n), cz + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def foil(cx, cz, r, lobes=4, a0=math.pi / 2, k=0.62, n=14):
    """Trefoil / quatrefoil outline: overlapping circles round a centre."""
    R = r * k; d = r - R; pts = []
    half = math.pi / lobes
    # where neighbouring circles meet
    s = d * math.sin(half); c = math.sqrt(max(R * R - s * s, 0)); reach = math.atan2(s, 1e-9 + c - 0) if c else half
    a_max = math.pi / 1 - math.acos(min(1, 1)) if False else math.pi - half - math.asin(min(1, d * math.sin(math.pi - half) / R)) if d else half
    a_max = half + math.asin(min(1, d * math.sin(half) / R))
    for i in range(lobes):
        a = a0 + TAU * i / lobes
        for t in np.linspace(-a_max, a_max, n):
            pts.append((cx + d * math.cos(a) + R * math.cos(a + t), cz + d * math.sin(a) + R * math.sin(a + t)))
    return pts


def cross_outline(r, waist=0.12, flare=0.46, notch=0.12, n=12, long=1.0):
    """The shrine's cross: four concave arms that flare to a swallow-tail end."""
    pts = []
    for q in range(4):
        a = -q * math.pi / 2
        L = r * (long if q == 2 else 1)
        arm = []
        for t in np.linspace(0, 1, n):                        # left flank, waist to tip
            arm.append((-(waist + (flare - waist) * t ** 2.3) * r, waist * r + (L - waist * r) * t))
        arm.append((0, L - notch * r))
        arm += [(-x, y) for x, y in reversed(arm[:-1])]
        ca, sa = math.cos(a), math.sin(a)
        pts += [(x * ca - y * sa, x * sa + y * ca) for x, y in arm]
    return pts


def shift(pts, dx, dz): return [(x + dx, z + dz) for x, z in pts]


# ---------------------------------------------------------------- solids
def plate(outlines, y, thick, mat, bev=0.012, seg=2, name='plate'):
    """A flat sheet cut from 2D outlines (inner outlines become holes), standing in x/z. Front face at y."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    cu.extrude = max(thick / 2 - bev, 0.0005); cu.bevel_depth = bev; cu.bevel_resolution = seg; cu.offset = -bev
    for pts in outlines:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
        for p, (a, b) in zip(sp.points, pts): p.co = (a, b, 0, 1)
    ob = bpy.data.objects.new(name, cu); link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0); ob.location = (0, y + thick / 2, 0)
    cu.materials.append(mat)
    return to_mesh(ob)


def to_mesh(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world)
    n = bpy.data.objects.new(ob.name, me); link(n)
    data = ob.data; bpy.data.objects.remove(ob)
    return n


def sweep(path, prof, mat, y=0.0, closed=False, name='sweep', smooth=True, sharp=0.7):
    """Run a moulding profile [(outward, forward), ...] along an x/z path with mitred corners."""
    P = np.array(path, float); n = len(P)
    nrm = np.zeros((n, 2))
    for i in range(n):
        a = P[i] - P[i - 1] if (i > 0 or closed) else P[1] - P[0]
        b = P[(i + 1) % n] - P[i] if (i < n - 1 or closed) else P[-1] - P[-2]
        a /= np.linalg.norm(a) + 1e-9; b /= np.linalg.norm(b) + 1e-9
        na, nb = np.array([a[1], -a[0]]), np.array([b[1], -b[0]])
        m = na + nb; m /= np.linalg.norm(m) + 1e-9
        nrm[i] = m / max(0.35, float(m @ na))
    V, F = [], []; k = len(prof)
    for i in range(n):
        for u, v in prof: V.append((P[i, 0] + nrm[i, 0] * u, y - v, P[i, 1] + nrm[i, 1] * u))
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for a in range(k - 1): F.append((i * k + a, j * k + a, j * k + a + 1, i * k + a + 1))
    if not closed:
        F.append(tuple(range(k))); F.append(tuple((n - 1) * k + a for a in reversed(range(k))))
    ob = fix_normals(mesh(name, V, F, mat))
    if smooth: ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=sharp)
    return ob


def lathe(prof, mat, loc=(0, 0, 0), n=48, name='lathe', smooth=True, sharp=0.6, facets=None):
    """Turn [(radius, z), ...] round the z axis. facets: make it polygonal."""
    n = facets or n; V, F = [], []; k = len(prof)
    for i in range(n):
        a = TAU * (i + 0.5) / n
        for r, z in prof: V.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(n):
        j = (i + 1) % n
        for a in range(k - 1): F.append((i * k + a, j * k + a, j * k + a + 1, i * k + a + 1))
    ob = mesh(name, V, F, mat)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.holes_fill(bm, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    if smooth and not facets: ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=sharp)
    ob.location = loc
    return ob


def tube(pts, r, mat, n=8, name='tube', cyclic=False, smooth_path=True, ridges=0):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = n // 2; cu.use_fill_caps = True
    if smooth_path:
        sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4; sp.use_cyclic_u = cyclic
        cu.resolution_u = 10
    else:
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu); link(ob); cu.materials.append(mat)
    ob = to_mesh(ob); ob.data.shade_smooth()
    return ob


def hose(pts, r, mat, pitch=0.045):
    """A ribbed steel hose: rings threaded on a smooth path."""
    P = resample(pts, pitch); core = tube(pts, r * 0.8, mat)
    V, F = [], []; prof = [(r * 0.8, -0.5), (r, -0.3), (r, 0.3), (r * 0.8, 0.5)]; n = 12
    for i in range(len(P) - 1):
        a, b = Vector(P[i]), Vector(P[i + 1]); q = (b - a).to_track_quat('Z', 'Y'); L = (b - a).length; mid = (a + b) / 2; base = len(V)
        for j in range(n):
            t = TAU * j / n
            for rr, zz in prof: V.append(mid + q @ Vector((rr * math.cos(t), rr * math.sin(t), zz * L * 0.95)))
        for j in range(n):
            j2 = (j + 1) % n
            for k in range(3): F.append((base + j * 4 + k, base + j2 * 4 + k, base + j2 * 4 + k + 1, base + j * 4 + k + 1))
    fix_normals(mesh('hose', V, F, mat, smooth=False))
    return core


def resample(pts, step):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.resolution_u = 24
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 4
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    ob = bpy.data.objects.new('t', cu); link(ob); m = to_mesh(ob)
    V = np.array([v.co for v in m.data.vertices]); bpy.data.objects.remove(m)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))]; n = max(2, int(d[-1] / step) + 1)
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, V[:, i]) for i in range(3)], 1)


_link = {}
def chain(pts, size, mat, wire=0.22, sag=None):
    """Oval links threaded along a path, every other one turned a quarter."""
    key = (mat.name, wire)
    if key not in _link:
        V, F = [], []; N, M = 20, 8
        for i in range(N):
            t = TAU * i / N; cx, cz = 0.5 * math.cos(t), 0.5 * math.sin(t) + 0.35 * (1 if math.sin(t) > 0 else -1) * min(1, abs(math.sin(t)) * 3)
            for j in range(M):
                a = TAU * j / M
                V.append((cx + wire / 2 * math.cos(a) * math.cos(t), wire / 2 * math.sin(a), cz + wire / 2 * math.cos(a) * math.sin(t)))
        for i in range(N):
            for j in range(M): F.append((i * M + j, ((i + 1) % N) * M + j, ((i + 1) % N) * M + (j + 1) % M, i * M + (j + 1) % M))
        o = fix_normals(mesh('link', V, F, mat, smooth=True)); _link[key] = o.data; bpy.data.objects.remove(o)
    P = resample(pts, size * 1.25); out = []
    for i in range(len(P) - 1):
        a, b = Vector(P[i]), Vector(P[i + 1]); o = bpy.data.objects.new('link', _link[key]); link(o)
        o.matrix_world = Matrix.Translation((a + b) / 2) @ ((b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()) @ Matrix.Rotation(i % 2 * math.pi / 2 + random.uniform(-.2, .2) + .5, 4, 'Z') @ Matrix.Scale(size, 4)
        out.append(o)
    return out


def text(s, size, loc, mat, font='OLDENGL.TTF', depth=0.012, bev=0.004, align='CENTER', spacing=1.0, width=None, name='text'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.font = bpy.data.fonts.load(FONTS + font, check_existing=True)
    cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = depth; cu.bevel_depth = bev; cu.bevel_resolution = 1; cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu); link(ob); cu.materials.append(mat)
    ob.rotation_euler = (math.pi / 2, 0, 0); ob.location = loc
    if width:
        bpy.context.view_layer.update(); ob.scale.x = width / ob.dimensions.x
    return ob


_bolt = {}
def bolt(x, y, z, r, mat, washer=None, spin=None):
    """Hex bolt with a chamfered head on a washer, facing the viewer. y: the surface it sits on."""
    key = (mat.name, washer.name if washer else '')
    if key not in _bolt:
        parts = [lathe([(0, .62), (.62, .62), (.86, .5), (.9, .42), (.9, .1), (.9, 0)], mat, facets=6, name='hex')]
        bevel(parts[0], .05, 2)
        parts.append(lathe([(0, .68), (.42, .68), (.46, .62), (.46, .5)], mat, n=20, name='shank'))
        if washer: parts.append(lathe([(0, .12), (1.22, .12), (1.3, .06), (1.3, 0)], washer, n=28, name='washer'))
        for p in parts: p.hide_render = True; p.location = (0, 0, -100)
        _bolt[key] = parts
    e = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(random.random() * TAU if spin is None else spin, 4, 'Z') @ Matrix.Scale(r, 4)
    for p in _bolt[key]:
        o = p.copy(); link(o); o.hide_render = False; o.matrix_world = e


def rivet(x, y, z, r, mat):
    o = _rivet(mat).copy(); link(o); o.hide_render = False; o.location = (x, y, z); o.scale = (r, r, r)


_riv = {}
def _rivet(mat):
    if mat.name not in _riv:
        p = lathe([(0, .6), (.35, .56), (.7, .38), (.93, .14), (1, 0)], mat, n=16, name='rivet', sharp=3)
        p.rotation_euler = (math.pi / 2, 0, 0); p.hide_render = True; _riv[mat.name] = p
    return _riv[mat.name]


# ---------------------------------------------------------------- signed-distance sculpting
def smin(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)


class Clay:
    """A grid to sculpt in. Shapes return distances; mesh() cuts the surface out."""
    def __init__(s, lo, hi, step):
        s.lo, s.step = np.array(lo, float), step
        ax = [np.arange(l, h + step, step, dtype=np.float32) for l, h in zip(lo, hi)]
        s.x, s.y, s.z = np.meshgrid(*ax, indexing='ij')

    def ell(s, c, r, rot=0.0, axis='y'):
        x, y, z = s.x - c[0], s.y - c[1], s.z - c[2]
        if rot:
            ca, sa = math.cos(rot), math.sin(rot)
            if axis == 'y': x, z = ca * x + sa * z, -sa * x + ca * z
            elif axis == 'x': y, z = ca * y + sa * z, -sa * y + ca * z
            else: x, y = ca * x + sa * y, -sa * x + ca * y
        k0 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); k1 = np.sqrt((x / r[0] ** 2) ** 2 + (y / r[1] ** 2) ** 2 + (z / r[2] ** 2) ** 2)
        return k0 * (k0 - 1) / (k1 + 1e-6)

    def cap(s, a, b, ra, rb=None):
        rb = ra if rb is None else rb; a, b = np.array(a, float), np.array(b, float); d = b - a
        t = np.clip(((s.x - a[0]) * d[0] + (s.y - a[1]) * d[1] + (s.z - a[2]) * d[2]) / (d @ d + 1e-9), 0, 1)
        return np.sqrt((s.x - a[0] - t * d[0]) ** 2 + (s.y - a[1] - t * d[1]) ** 2 + (s.z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)

    def box(s, c, h, r=0.02):
        q = [np.abs(v - c[i]) - h[i] + r for i, v in enumerate((s.x, s.y, s.z))]
        return np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r

    def noise(s, sigma, seed):
        n = ndi.gaussian_filter(np.random.default_rng(seed).standard_normal(s.x.shape).astype(np.float32), sigma / s.step)
        return n / n.std()

    def mesh(s, d, mat, name='clay'):
        d = np.pad(d, 1, constant_values=1.0)
        v, f, _, _ = measure.marching_cubes(d, 0.0); v = (v - 1) * s.step + s.lo
        return mesh(name, v, f[:, ::-1], mat, smooth=True)


# ---------------------------------------------------------------- materials
class Nodes:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s.b = s.t.nodes.new('ShaderNodeBsdfPrincipled')
        s.t.links.new(s.b.outputs[0], s.out.inputs[0])
        s.co = s.t.nodes.new('ShaderNodeNewGeometry')

    def put(s, sock, v):
        if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
            sock.default_value = v

    def set(s, **kw):
        names = dict(color='Base Color', rough='Roughness', metal='Metallic', sss='Subsurface Weight', radius='Subsurface Radius', scale='Subsurface Scale',
                     emit='Emission Color', power='Emission Strength', coat='Coat Weight', coat_rough='Coat Roughness', normal='Normal', trans='Transmission Weight', ior='IOR', sheen='Sheen Weight', spec='Specular IOR Level', alpha='Alpha')
        for k, v in kw.items(): s.put(s.b.inputs[names[k]], v)
        return s

    def noise(s, scale, detail=6, rough=0.6, seed=0.0, stretch=None, vec=None, distort=0.0):
        n = s.t.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['W'].default_value = seed
        n.inputs['Distortion'].default_value = distort
        v = vec or s.co.outputs['Position']
        if stretch:
            mp = s.t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; s.t.links.new(v, mp.inputs[0]); v = mp.outputs[0]
        s.t.links.new(v, n.inputs['Vector']); return n.outputs['Fac']

    def voronoi(s, scale, feature='DISTANCE_TO_EDGE'):
        n = s.t.nodes.new('ShaderNodeTexVoronoi'); n.feature = feature; n.inputs['Scale'].default_value = scale
        s.t.links.new(s.co.outputs['Position'], n.inputs['Vector']); return n.outputs[0]

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        n = s.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        for i, x in enumerate((v, lo, hi, a, b)): s.put(n.inputs[i], x)
        return n.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def math(s, op, a, b=0.0):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]

    def ao(s, dist, inside=False):
        n = s.t.nodes.new('ShaderNodeAmbientOcclusion'); n.samples = 8; n.inside = inside; n.inputs['Distance'].default_value = dist; return n.outputs['AO']

    def up(s):
        n = s.t.nodes.new('ShaderNodeSeparateXYZ'); s.t.links.new(s.co.outputs['Normal'], n.inputs[0]); return n.outputs[2]

    def edge(s, r=0.02):
        """Bright on worn outer edges: where looking inwards from the surface soon leaves it."""
        return s.ramp(s.ao(r, inside=True), 0.75, 0.35)

    def bump(s, h, dist=0.01, strength=1.0, normal=None):
        n = s.t.nodes.new('ShaderNodeBump'); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = strength
        s.t.links.new(h, n.inputs['Height'])
        if normal: s.t.links.new(normal, n.inputs['Normal'])
        return n.outputs[0]

    def image(s, path, vec=None, space='sRGB'):
        n = s.t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(path), check_existing=True); n.image.colorspace_settings.name = space; n.extension = 'EXTEND'
        if vec: s.t.links.new(vec, n.inputs[0])
        return n.outputs

    def add(s, a, b): return s.math('ADD', a, b)
    def mul(s, a, b): return s.math('MULTIPLY', a, b)


def stone(name='stone', dark=(.018, .019, .022), light=(.075, .076, .08), dust=.5, rough=.62, edge=.8):
    n = Nodes(name); big = n.noise(1.3, 8, .62, 1); fine = n.noise(22, 6, .7, 2); pits = n.noise(55, 3, .6, 3)
    c = n.mix(n.ramp(big, .3, .72), dark, light); c = n.mix(n.mul(n.ramp(fine, .4, .8), .22), c, tuple(v * 1.7 for v in light))
    vein = n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(1.1, 5, .55, 9, distort=1.2), .5)), .012, .0); c = n.mix(n.mul(vein, .12), c, (.2, .19, .17))
    c = n.mix(n.mul(n.edge(.045), edge), c, (.3, .29, .265))
    c = n.mix(n.mul(n.ramp(n.up(), .5, .95), dust), c, (.16, .145, .12))                 # dust settles on what faces up
    c = n.mix(n.ramp(n.ao(.16), .86, .4), c, (.002, .002, .002))                         # soot in the corners
    h = n.add(n.mul(fine, .25), n.mul(pits, .12)); h = n.add(h, n.mul(n.noise(6, 5, .6, 5), 1.5))
    n.set(color=c, rough=n.ramp(fine, .2, .8, rough - .18, rough + .2), normal=n.bump(h, .016)); return n.m


def gold(name='gold', base=(.86, .52, .17), rough=.3, grime=1.0, dent=1.0):
    n = Nodes(name); a = n.noise(7, 6, .65, 11); f = n.noise(60, 4, .6, 12)
    worn = n.ramp(a, .56, .74); c = n.mix(n.mul(worn, .55), base, (.42, .2, .06))
    dirt = n.ramp(n.add(n.ao(.11), n.mul(a, .3)), 1.04, .66); dirt = n.mul(dirt, grime); c = n.mix(dirt, c, (.016, .006, .002))
    c = n.mix(n.mul(n.edge(.025), .85), c, (1, .83, .47))
    r = n.add(n.ramp(a, .3, .75, rough - .08, rough + .22), n.mul(dirt, .3))
    n.set(color=c, metal=n.ramp(dirt, .2, 1, 1, .25), rough=r, normal=n.bump(n.add(n.mul(a, dent), n.mul(f, .12)), .012)); return n.m


def iron(name='iron', base=(.085, .088, .095), rust=.5, rough=.38, edge=.7):
    n = Nodes(name); a = n.noise(4, 8, .68, 21); f = n.noise(48, 5, .65, 22); st = n.noise(9, 5, .6, 23, stretch=(3, 3, .35))
    c = n.mix(n.ramp(f, .35, .7), tuple(v * .8 for v in base), tuple(v * 1.2 for v in base))
    ru = n.mul(n.ramp(n.add(n.mul(a, .6), n.mul(st, .4)), .5, .64), rust); cr = n.ramp(n.ao(.08), .9, .4); ru = n.math('MAXIMUM', ru, n.mul(cr, rust * 1.3)); ru = n.math('MINIMUM', ru, 1.0)
    c = n.mix(ru, c, n.mix(f, (.035, .012, .005), (.16, .055, .018)))
    c = n.mix(n.mul(n.edge(.024), edge), c, (.62, .63, .65))
    r = n.add(n.ramp(f, .3, .7, rough - .1, rough + .12), n.mul(ru, .35))
    n.set(color=c, metal=n.ramp(ru, .1, .9, 1, .1), rough=r, normal=n.bump(n.add(n.mul(a, .8), n.mul(f, n.ramp(ru, 0, 1, .15, .6))), .012)); return n.m


def bone(name='bone', base=(.52, .41, .25), dark=1.0):
    n = Nodes(name); a = n.noise(6, 6, .65, 31); f = n.noise(40, 5, .6, 32)
    c = n.mix(n.ramp(a, .35, .7), base, (.3, .18, .075)); c = n.mix(n.mul(n.ramp(n.ao(.2), .96, .62), .8), c, (.16, .07, .022))
    c = n.mix(n.mul(n.ramp(n.ao(.11), .78, .3), dark), c, (.012, .005, .003)); c = n.mix(n.mul(n.edge(.03), .5), c, (.86, .75, .54))
    crack = n.mul(n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.noise(2.6, 2, .5, 33), .5)), .006, .0015), n.ramp(n.noise(3, 2, .5, 35), .58, .64)); c = n.mix(n.mul(crack, .7), c, (.03, .012, .006))
    n.set(color=c, rough=n.ramp(f, .3, .7, .4, .62), sss=.06, radius=(.06, .03, .012), scale=.3, normal=n.bump(n.add(a, n.mul(f, .3)), .008)); return n.m


def wax(name='wax', base=(.78, .6, .36), tall=1.0):
    n = Nodes(name); a = n.noise(8, 5, .6, 41); c = n.mix(n.ramp(a, .4, .75), base, tuple(v * .7 for v in base)); c = n.mix(n.mul(n.ramp(n.ao(.1), .8, .3), .75), c, (.2, .09, .03))
    n.set(color=c, rough=.36, sss=.75, radius=(.34, .2, .08), scale=.16, normal=n.bump(a, .008)); return n.m


def sealwax(name='sealwax', base=(.36, .012, .01)):
    n = Nodes(name); a = n.noise(9, 5, .6, 45); c = n.mix(n.ramp(a, .35, .75), base, tuple(v * .45 for v in base)); c = n.mix(n.ramp(n.ao(.05), .8, .3), c, (.035, .002, .002))
    n.set(color=c, rough=n.ramp(a, .3, .7, .24, .5), sss=.25, radius=(.1, .012, .008), scale=.25, normal=n.bump(n.add(a, n.mul(n.noise(60, 3, .5, 46), .2)), .006)); return n.m


def cloth(name='cloth', base=(.2, .008, .008)):
    n = Nodes(name); a = n.noise(5, 6, .6, 51); w = n.noise(90, 2, .5, 52); c = n.mix(n.ramp(a, .3, .75), base, tuple(v * .3 for v in base))
    n.set(color=c, rough=.85, sheen=.3, normal=n.bump(w, .004)); return n.m


def leather(name='leather', base=(.085, .016, .01)):
    n = Nodes(name); a = n.noise(5, 7, .65, 55); w = n.voronoi(38); c = n.mix(n.ramp(a, .3, .75), base, tuple(v * .35 for v in base)); c = n.mix(n.mul(n.edge(.03), .7), c, (.22, .09, .045))
    n.set(color=c, rough=n.ramp(a, .3, .7, .35, .6), normal=n.bump(n.add(n.ramp(w, 0, .25), a), .007)); return n.m


def ruby(name='ruby', power=0.0):
    n = Nodes(name); n.set(color=(.32, .004, .006), rough=.06, coat=1.0, coat_rough=.03, spec=.9, emit=(1, .05, .02), power=power); return n.m
