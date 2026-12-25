"""Enemies: Liability Mass, Denial Officer, Bad-Faith Counsel, Regional Director, The Uninsurable.
Blender -b --factory-startup -P art/enemies_b.py -- [--shots DIR] [--fast] [name ...]

Every enemy is a tree of rigid parts. Joints are built round their pivot (balls, ribbed bellows, hubs on the pin),
so they still close when they turn. Fronts face -Y, a character's own left is +X."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import kit
from kit import rot, V
from mathutils import Matrix

E = {}
SIDES = ((1, 'l'), (-1, 'r'))
rad, sin, cos, pi = math.radians, math.sin, math.cos, math.pi


def enemy(f):
    E[f.__name__] = f
    return f


class Beast(kit.Model):
    """loose: groups of parts that move or break away. They neither cast nor take baked shade from the rest."""
    loose = ()
    cost = None

    def _merge(self, t, mat):
        if self.cost is not None:                                         # --cost: triangles per line of this file
            f = sys._getframe(1)
            while f.f_back and f.f_code.co_name not in E:
                f = f.f_back
            k = (self.order[[id(p) for p in self.parts.values()].index(id(self.cur))], f.f_lineno)
            self.cost[k] = self.cost.get(k, 0) + sum(len(q.verts) - 2 for q in t.faces)
        super()._merge(t, mat)

    def _occlusion(self, ground, reach, rays):
        every, held = self.order, {n for g in self.loose for n in g}
        self.order = [n for n in every if n not in held]
        super()._occlusion(ground, reach, rays)
        for g in self.loose:
            self.order = list(g)
            super()._occlusion(False, reach, rays)
        self.order = every


# ---- small geometry helpers
def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def table(rows, x):
    """Smooth interpolation through [(x, a, b, ...), ...]."""
    if x <= rows[0][0]:
        return rows[0][1:]
    for p, q in zip(rows, rows[1:]):
        if x <= q[0]:
            t = (x - p[0]) / (q[0] - p[0])
            return tuple(lerp(a, b, t) for a, b in zip(p[1:], q[1:]))
    return rows[-1][1:]


def along(a, b):
    """Rotation that turns z to point from a to b."""
    return (V(b) - V(a)).to_track_quat('Z', 'Y').to_matrix()


def rod(m, mat, a, b, r, r2=None, **k):
    a, b = V(a), V(b)
    m.cyl(mat, r, (b - a).length, (a + b) / 2, along(a, b), rad2=r2, **k)


def piston(m, a, b, r, split=.55, sides=8, barrel='steel_dark', collar='brass', ends=True):
    """Hydraulic ram from a to b, with an eye at each end."""
    a, b = V(a), V(b)
    c = a.lerp(b, split)
    q = along(a, b)
    L = (c - a).length
    with m.at(a, q):
        m.lathe(barrel, [(r * .9, 0), (r, r * .15), (r, L)], sides=sides, caps=False)
        for z, k in ((L * .12, 1.14), (L, 1.2)):
            m.lathe(collar, [(r * .5, z - r * .4), (r * k, z - r * .34), (r * k, z + r * .34), (r * .5, z + r * .4)], sides=sides, caps=False)
    rod(m, 'chrome', c, b, r * .52, sides=max(6, sides - 2), bevel=0, caps=False)
    if ends:
        for p in (a, b):
            m.ball(barrel, r * 1.1, p, seg=7, rings=4)


def skin(m, mat, rings, closed=True, thick=0, lining=None, caps=False, bevel=0, hem=None, sharp=50, **k):
    """Skins a grid of points. rings run bottom to top; each runs anticlockwise seen from above (left to right seen
    from outside). thick gives it an inside and a rim, so it is cloth or plate and not a one-sided surface; hem
    keeps the inside only that many cells in from an open edge, for cloth nobody can look into."""
    if closed and caps and rings[0][0][2] > rings[-1][0][2]:
        rings = rings[::-1]                                                  # listed from the top: still faces out
    n, h = len(rings[0]), len(rings)
    P = np.array([[tuple(p) for p in r] for r in rings], float)
    seg = n if closed else n - 1
    Q = np.concatenate([P, P[:, :1]], 1) if closed else P
    du = np.linalg.norm(np.diff(Q, axis=1), axis=2)
    U = np.concatenate([np.zeros((h, 1)), np.cumsum(du, 1)], 1)
    U = U / np.maximum(U[:, -1:], 1e-6) * U[:, -1].max()
    W = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
    vs = [tuple(p) for p in P.reshape(-1, 3)]
    fs, uv = [], []
    for j in range(h - 1):
        for i in range(seg):
            a, b = j * n + i, j * n + (i + 1) % n
            fs.append((a, b, b + n, a + n))
            uv.append([(U[j, i], W[j]), (U[j, i + 1], W[j]), (U[j + 1, i + 1], W[j + 1]), (U[j + 1, i], W[j + 1])])
    if caps:
        for j, flip in ((0, True), (h - 1, False)):
            r = [j * n + i for i in range(n)]
            fs.append(tuple(reversed(r)) if flip else tuple(r))
            uv.append([(vs[q][0], vs[q][1]) for q in fs[-1]])
    if thick:
        tu = np.roll(P, -1, 1) - np.roll(P, 1, 1)
        if not closed:
            tu[:, 0], tu[:, -1] = P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]
        tv = np.gradient(P, axis=0)
        N = np.cross(tu, tv)
        N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
        o = len(vs)
        inn = [tuple(p) for p in (P - N * thick).reshape(-1, 3)]
        ifs = [(f[0], f[3], f[2], f[1]) for f in fs[:(h - 1) * seg]]         # split along the same diagonal as the outside,
        iuv = [[q[0], q[3], q[2], q[1]] for q in uv[:(h - 1) * seg]]         # or a twisted sheet pokes through itself
        if hem is not None:
            keep = [q for q in range(len(ifs)) if min(q // seg, h - 2 - q // seg) < hem or not closed and min(q % seg, seg - 1 - q % seg) < hem]
            ifs, iuv = [ifs[q] for q in keep], [iuv[q] for q in keep]
        rim = [(j * n + i, j * n + (i + 1) % n, j) for j in (0, h - 1) for i in range(seg)]
        rf = [(b, a, a + o, b + o) if j == 0 else (a, b, b + o, a + o) for a, b, j in rim]
        if not closed:
            for j in range(h - 1):
                a, b = j * n, (j + 1) * n
                rf.append((a, b, b + o, a + o))
                a, b = a + n - 1, b + n - 1
                rf.append((b, a, a + o, b + o))
        vs2 = vs + inn
        ruv = [[(0, 0), (.02, 0), (.02, thick), (0, thick)]] * len(rf)
        if lining and lining != mat:
            m.add(mat, vs2, fs + rf, uv + ruv, bevel=bevel, sharp=sharp, **k)
            m.add(lining, inn, ifs, iuv, **{**k, 'smooth': True})
        else:
            m.add(mat, vs2, fs + rf + [tuple(q + o for q in f) for f in ifs], uv + ruv + iuv, bevel=bevel, sharp=sharp, **k)
        return
    m.add(mat, vs, fs, uv, bevel=bevel, sharp=sharp, **k)


def patch(m, mat, f, nu, nv, thick=.012, bevel=.003, smooth=True, **k):
    """Curved plate from f(u, v), u left to right seen from outside, v upwards."""
    skin(m, mat, [[f(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], closed=False, thick=thick, bevel=bevel, smooth=smooth, **k)


def oval(rx, ry, a, p=2.0, c=(0, 0)):
    """Point on a superellipse at angle a (radians). p 2 is an ellipse, 4 nearly a box."""
    x, y = cos(a), sin(a)
    e = 2 / p
    return c[0] + rx * math.copysign(abs(x) ** e, x), c[1] + ry * math.copysign(abs(y) ** e, y)


def bellows(m, mat, r, h, n, loc=(0, 0, 0), r_=None, deep=.8, sides=18, r2=None):
    """Ribbed rubber gaiter along z, centred on loc."""
    p = []
    for i in range(2 * n + 1):
        t = i / (2 * n)
        q = lerp(r, r2 or r, t)
        p.append((q if i % 2 else q * deep, h * (t - .5)))
    m.lathe(mat, p, loc, r_, sides)


def ribball(m, mat, r, loc, r_=None, ribs=7, sides=18, deep=.93):
    """A ribbed ball: a bellows that still looks right however far the joint turns."""
    p = [(0.001, -r)]
    for i in range(1, 2 * ribs):
        t = pi * i / (2 * ribs)
        q = r if i % 2 else r * deep
        p.append((q * sin(t), -q * cos(t)))
    m.lathe(mat, p + [(0.001, r)], loc, r_, sides, caps=False)


def hub(m, r, w, loc, mat='steel_dark', cap='brass', sides=20, axis='x', bolts=0):
    """Pin across a joint, with a cap at each end. Sits on the pivot so it never opens up."""
    q = rot(y=90) if axis == 'x' else rot(x=90)
    m.cyl(mat, r, w, loc, q, sides=sides, bevel=r * .12)
    for s in (-1, 1):
        with m.at(loc, q):
            m.lathe(cap, [(r * .8, w / 2 * s), (r * .76, (w / 2 + r * .16) * s), (0.001, (w / 2 + r * .24) * s)][::s], sides=sides, caps=False)
            for i in range(bolts if s > 0 or axis != 'x' else bolts):
                a = 2 * pi * i / bolts
                m.cyl(mat, r * .09, r * .12, (r * .68 * cos(a), r * .68 * sin(a), (w / 2 + r * .16) * s), sides=6, bevel=0, smooth=False)


def gear(m, mat, r, w, teeth, loc=(0, 0, 0), r_=None, spokes=5, tooth=.1, hubmat=None):
    """Spoked gear, axis along z."""
    with m.at(loc, r_):
        o = []
        for i in range(teeth):
            for t, q in ((0, r * (1 - tooth)), (.22, r), (.5, r), (.72, r * (1 - tooth))):
                a = 2 * pi * (i + t) / teeth
                o.append((q * cos(a), q * sin(a)))
        n, ri = len(o), r * (.82 - tooth)
        vs = [(x, y, z) for z in (-w / 2, w / 2) for x, y in o]
        vs += [(ri * cos(math.atan2(y, x)), ri * sin(math.atan2(y, x)), z) for z in (-w / 2, w / 2) for x, y in o]
        fs = []
        for i in range(n):
            j = (i + 1) % n
            fs += [(i, j, j + n, i + n), (i + n, j + n, j + 3 * n, i + 3 * n), (j, i, i + 2 * n, j + 2 * n), (j + 2 * n, i + 2 * n, i + 3 * n, j + 3 * n)]
        m.add(mat, vs, fs)
        for i in range(spokes):
            a = 360 * i / spokes
            m.box(mat, (ri - r * .1, r * .11, w * .6), (cos(rad(a)) * (ri + r * .1) / 2, sin(rad(a)) * (ri + r * .1) / 2, 0), rot(z=a), bevel=r * .01)
        m.cyl(hubmat or mat, r * .2, w * 1.5, sides=14, bevel=r * .03)


def chevrons(m, mat, w, loc=(0, 0, 0), r=None, depth=.004):
    """The company mark: three roofs over a square."""
    with m.at(loc, r):
        t = w * .13
        for i in range(3):
            z = w * (.36 - i * .24)
            m.prism(mat, [(-w / 2, z - w * .24), (-w / 2 + t * .2, z - w * .24 - t), (0, z - t), (w / 2 - t * .2, z - w * .24 - t), (w / 2, z - w * .24), (0, z)], depth, (0, -depth, 0), bevel=0)
        m.prism(mat, [(-w * .12, -w * .58), (w * .12, -w * .58), (w * .12, -w * .34), (-w * .12, -w * .34)], depth, (0, -depth, 0), bevel=0)


def words(m, mat, t, size, loc=(0, 0, 0), r=None, depth=.004, spacing=1.0, back=False, res=1, font='Inter.woff2'):
    """Raised lettering facing -y, like kit's text but with fewer curve steps and no hidden back."""
    c = bpy.data.curves.new('txt', 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y, c.space_character = t, size * 1.38, depth / 2, 'CENTER', 'CENTER', spacing
    c.font = bpy.data.fonts.load(os.path.join(kit.ROOT, 'assets', 'fonts', font), check_existing=True)
    c.resolution_u = res
    o = bpy.data.objects.new('txt', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [(v.co.x, -v.co.z, v.co.y) for v in me.vertices]
    fs = [tuple(q.vertices) for q in me.polygons if back or q.normal.z > -.9]
    with m.at(loc, r):
        m.add(mat, vs, fs)
    bpy.data.objects.remove(o)


# ---- melted things: signed distance fields, meshed and thinned out
def _hash(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 144665) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1


def nz(P, freq, s=0):
    """Smooth value noise, -1 to 1. freq may differ per axis."""
    q = P * np.array(freq, float)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.abs(1 - a - f[..., 0]) * np.abs(1 - b - f[..., 1]) * np.abs(1 - c - f[..., 2])
                out = out + w * _hash(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, s)
    return out


def ell(P, c, r):
    q = (P - np.array(c)) / np.array(r if hasattr(r, '__len__') else (r,) * 3, float)
    k0 = np.linalg.norm(q, axis=-1)
    k1 = np.linalg.norm(q / np.array(r if hasattr(r, '__len__') else (r,) * 3, float), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def cap(P, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    h = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(P - a - h[..., None] * d, axis=-1) - (ra + (((rb if rb is not None else ra) - ra) * h))


def slab(P, c, s, r=.01):
    q = np.abs(P - np.array(c)) - np.array(s) / 2 + r
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def fuse(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def smax(a, b, k):
    return -smin(-a, -b, k)


def nets(f, lo, hi, step):
    """Surface nets: a quad mesh of f = 0."""
    ax = [np.arange(l, h + step, step) for l, h in zip(lo, hi)]
    D = f(np.stack(np.meshgrid(*ax, indexing='ij'), -1))
    C = tuple(k - 1 for k in D.shape)
    acc, cnt, quads = np.zeros((*C, 3)), np.zeros(C), []
    for x in range(3):
        b, c = (x + 1) % 3, (x + 2) % 3
        a0 = [slice(None)] * 3
        a1 = [slice(None)] * 3
        a0[x], a1[x] = slice(0, -1), slice(1, None)
        d0, d1 = D[tuple(a0)], D[tuple(a1)]
        idx = np.argwhere((d0 < 0) != (d1 < 0))
        u, w = d0[tuple(idx.T)], d1[tuple(idx.T)]
        p = idx.astype(float)
        p[:, x] += u / (u - w)
        cells = []
        for i, j in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = idx.copy()
            q[:, b] -= i
            q[:, c] -= j
            ok = (q[:, b] >= 0) & (q[:, c] >= 0) & (q[:, b] < C[b]) & (q[:, c] < C[c])
            np.add.at(acc, tuple(q[ok].T), p[ok])
            np.add.at(cnt, tuple(q[ok].T), 1)
            cells.append((q, ok))
        ok = cells[0][1] & cells[1][1] & cells[2][1] & cells[3][1]
        q = np.stack([np.ravel_multi_index(tuple(e[0][ok].T), C) for e in cells], 1)
        flip = u[ok] >= 0
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    quads = np.concatenate(quads)
    used = np.flatnonzero(cnt)
    ids = np.zeros(cnt.size, np.int64)
    ids[used] = np.arange(len(used))
    pos = acc.reshape(-1, 3)[used] / cnt.ravel()[used][:, None]
    return np.array(lo) + pos * step, ids[quads]


def blob(m, mat, f, lo, hi, step, tris, inner=None, uv='z', centre=None, **k):
    """Adds the surface of f, thinned to about tris triangles. inner = (material, test(points)) for a second material.
    uv 'z' wraps the texture round a vertical axis, 'box' maps it from the sides."""
    vs, fs = nets(f, lo, hi, step)
    me = bpy.data.meshes.new('blob')
    me.from_pydata(vs.tolist(), [], fs.tolist())
    o = bpy.data.objects.new('blob', me)
    bpy.context.scene.collection.objects.link(o)
    if len(fs) * 2 > tris:
        d = o.modifiers.new('d', 'DECIMATE')
        d.ratio = tris / (len(fs) * 2)
    bpy.context.view_layer.update()
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = np.array([v.co for v in e.vertices])
    fs = [tuple(p.vertices) for p in e.polygons]
    bpy.data.objects.remove(o)
    cx, cy = centre or ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    r = max(hi[0] - lo[0], hi[1] - lo[1]) * .4
    split = np.zeros(len(fs), bool)
    if inner:
        split = inner[1](np.array([vs[list(q)].mean(0) for q in fs]))
    for on, mt in ((False, mat), (True, inner[0] if inner else None)):
        sel = [q for q, s in zip(fs, split) if s == on]
        if not sel:
            continue
        uvs = None
        if uv == 'z':
            uvs = []
            for q in sel:
                t = [math.atan2(vs[i][1] - cy, vs[i][0] - cx) for i in q]
                t = [a - 2 * pi if a - t[0] > pi else a + 2 * pi if a - t[0] < -pi else a for a in t]
                uvs.append([(a * r, vs[i][2]) for a, i in zip(t, q)])
        used = sorted({i for q in sel for i in q})
        ix = {i: n for n, i in enumerate(used)}
        m.add(mt, [tuple(vs[i]) for i in used], [tuple(ix[i] for i in q) for q in sel], uvs, smooth=True, **k)


def hug(f, o, d, off=.02, far=1.4, n=140):
    """Where rays coming in from outside towards o along -d first meet f, pushed out by off."""
    o, d = np.array(o, float), np.array(d, float)
    o = np.broadcast_to(o, d.shape)
    t = np.linspace(far, 0, n)
    F = f(o[None] + d[None] * t[:, None, None] if d.ndim == 2 else o[None] + d[None] * t[:, None, None, None])
    hit = F < 0
    i = np.maximum(hit.argmax(0), 1)
    g = np.take_along_axis(F, i[None], 0)[0]
    g0 = np.take_along_axis(F, i[None] - 1, 0)[0]
    k = np.where(hit.any(0), t[i - 1] + (t[i] - t[i - 1]) * np.clip(g0 / np.where(g0 - g == 0, 1, g0 - g), 0, 1), 0)
    return o + d * (k + off)[..., None]


# ---- pictures
CULL = '--cull' in sys.argv


def culled():
    """--cull: grey fronts, magenta backs. The game does not draw backs, so magenta is a hole."""
    mt = bpy.data.materials.get('~cull')
    if mt is None:
        mt = bpy.data.materials.new('~cull')
        mt.use_nodes = True
        N, L = mt.node_tree.nodes, mt.node_tree.links
        b, g, x = N['Principled BSDF'], N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeMix')
        x.data_type = 'RGBA'
        x.inputs['A'].default_value, x.inputs['B'].default_value = (.4, .4, .4, 1), (1, 0, .6, 1)
        L.new(g.outputs['Backfacing'], x.inputs['Factor'])
        L.new(x.outputs['Result'], b.inputs['Base Color'])
        L.new(x.outputs['Result'], b.inputs['Emission Color'])
        L.new(g.outputs['Backfacing'], b.inputs['Emission Strength'])
    return mt


def snap(m, path, eye, aim, lens=50, res=(900, 1000), samples=24):
    kit.studio()
    hi = 0
    for o in m.objects.values():
        for i, mt in enumerate(o.data.materials):
            if CULL:
                o.data.materials[i] = culled()
            elif not mt.name.startswith('~'):
                k = o.data.materials[i] = kit.material(mt.name.split('.')[0])
                b = k.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
                if b.default_value > 0 and not b.is_linked:               # the game scales emission by vertex alpha
                    N, L = k.node_tree.nodes, k.node_tree.links
                    at, mu = N.new('ShaderNodeAttribute'), N.new('ShaderNodeMath')
                    at.attribute_name, mu.operation, mu.inputs[1].default_value = 'Color', 'MULTIPLY', b.default_value
                    L.new(at.outputs['Alpha'], mu.inputs[0])
                    L.new(mu.outputs[0], b)
        for c in o.bound_box:
            hi = max(hi, (o.matrix_world @ V(c)).z)
    kit.shot(path, V(eye), V(aim), lens, res, samples, 0, hi * 1.25)


def pose(m, p):
    """{part: (x, y, z) degrees} or {part: ((x, y, z), (dx, dy, dz))}."""
    for n, r in p.items():
        o = m.objects[n]
        if hasattr(r[0], '__len__'):
            o.location += V(r[1])
            r = r[0]
        o.rotation_euler = [rad(a) for a in r]
    bpy.context.view_layer.update()


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shots, fast, cost, only = None, '--fast' in a, '--cost' in a, None
    a = [q for q in a if q not in ('--fast', '--cost', '--cull')]
    if '--shots' in a:
        i = a.index('--shots')
        shots = a[i + 1]
        del a[i:i + 2]
        os.makedirs(shots, exist_ok=True)
    if '--view' in a:
        i = a.index('--view')
        only = a[i + 1].split(',')
        del a[i:i + 2]
    for name, f in E.items():
        if a and name not in a:
            continue
        kit.reset()
        m = Beast(name, 'enemies', seed=sum(map(ord, name)))
        m.cost = {} if cost else None
        o = f(m) or {}
        if cost:
            src = open(os.path.abspath(__file__)).read().split('\n')
            for (n, l), c in sorted(m.cost.items(), key=lambda q: -q[1])[:45]:
                print(f'  {c:6d} {n:10s} {l}: {src[l - 1].strip()[:110]}')
        fin = dict(o.get('finish', {}))
        if fast:
            fin['rays'] = 6
        m.finish(**fin)
        print('  ' + ', '.join(f"{n} {sum(len(p.vertices) - 2 for p in q.data.polygons)}/{len(q.data.materials)}" for n, q in m.objects.items()), flush=True)
        if shots:
            for v, s in o['shots'].items():
                if only and v not in only:
                    continue
                s = dict(s)
                pose(m, s.pop('pose', {}))
                snap(m, os.path.join(shots, f'{name}_{v}.png'), **s)


# ---- 1. Liability Mass
def stamp(m, s=1.0, base=True, sides=10):
    """An old rubber stamp, face down at z = 0, handle up. About .27 tall at scale 1."""
    with m.at(scale=s):
        z = 0
        if base:
            m.box('rubber', (.115, .07, .012), (0, 0, .006), bevel=0)
            m.box('walnut', (.125, .08, .03), (0, 0, .027), bevel=.005)
            z = .04
        m.lathe('brass', [(.031, z), (.031, z + .018), (.022, z + .024)], sides=sides, caps=False)
        m.lathe('walnut', [(.028, z + .02), (.014, z + .055), (.0125, z + .1), (.031, z + .135), (.037, z + .165), (.028, z + .195), (.001, z + .208)], sides=sides, caps=False)


@enemy
def liability_mass(m):
    R = m.rng
    flow = lambda P, s=0, a=.014: a * nz(P, (11, 11, 2.6), s) + a * 1.1 * nz(P, (5, 5, 3.5), s + 9)

    def solid(P):
        d = fuse(.14, ell(P, (0, .08, 1.42), (.48, .41, .52)), ell(P, (0, -.12, 1.20), (.46, .39, .33)), ell(P, (0, .22, 1.80), (.50, .30, .32)),
                 ell(P, (.42, .08, 1.74), (.23, .25, .26)), ell(P, (-.42, .08, 1.74), (.23, .25, .26)))
        for x, y, z, l in ((.27, -.36, 1.0, .16), (.36, -.22, 1.0, .2), (-.30, -.34, 1.0, .19), (-.40, -.16, 1.02, .16), (.43, .0, 1.03, .17)):     # it hangs over the belt
            d = smin(d, cap(P, (x, y, z), (x * 1.02, y - .01, z - l), .045, .034), .05)
        return d + flow(P)

    line = lambda x: 1.40 + 1.0 * x * x                     # the grin
    hole = lambda P: ell(P, (0, -.07, 1.32), (.35, .30, .27))
    oval_ = lambda P: np.hypot(P[..., 0] / .37, (P[..., 2] - 1.30) / .33)
    # Torso: the body less the furnace, less the mouth.
    def torso(P):
        mouth = np.maximum(np.maximum((oval_(P) - 1) * .33, P[..., 1] + .06), P[..., 2] - line(P[..., 0]) - .055)
        return smax(smax(solid(P), -hole(P), .02), -mouth, .02)

    def jaw(P):
        r = np.maximum(np.maximum((oval_(P) - .965) * .33, P[..., 1] + .09), P[..., 2] - line(P[..., 0]) + .075)
        return smax(smax(solid(P) - .006, -hole(P), .02), r, .025)
    fire = lambda P: hole(P) < .018

    with m.part('hips', (0, .03, .84)):
        def seat(a, z):
            r = table(((.62, .24, .20), (.70, .33, .29), (.84, .38, .33), (.98, .36, .31)), z)
            w = 1 + .03 * sin(9 * a + z * 14)
            return V((r[0] * cos(a) * w, .03 + r[1] * sin(a) * w, z))
        skin(m, 'cloth_grey', [[seat(2 * pi * i / 22, z) for i in range(22)] for z in (.64, .70, .78, .88, .98)], caps=True, smooth=True)
        skin(m, 'leather', [[seat(2 * pi * i / 22, z) * 1 + V((.018 * cos(2 * pi * i / 22), .018 * sin(2 * pi * i / 22), 0)) for i in range(22)] for z in (.90, .955)], thick=.02, smooth=True)
        m.box('brass', (.13, .02, .085), (.03, -.325, .925), rot(y=8), bevel=.006)
        m.box('void', (.085, .01, .045), (.03, -.334, .925), rot(y=8), bevel=0)

    with m.part('torso', (0, .04, .98), 'hips'):
        blob(m, 'wax', torso, (-.78, -.62, .74), (.78, .72, 2.24), .022, 1600, inner=('char', fire))
        # Upper teeth: type plates on a brass rail screwed to the lip.
        def gum(x, dz, off, flat=.75):
            p = [V(hug(solid, [(x * .55, .1, line(x) + q)], [V((x * .45, -.45, 0)).normalized()], off)[0]) for q in (dz, 0)]
            return V((lerp(p[0].x, p[1].x, flat), lerp(p[0].y, p[1].y, flat), line(x) + dz))
        m.tube('brass_dark', [gum(x, .085, .0) for x in (-.345, -.27, -.18, -.09, 0, .09, .18, .27, .345)], .024, sides=6, res=2)
        for i in range(6):
            x = (i - 2.5) * .117
            with m.at(gum(x, .085, .008, 1), rot(x=-2, z=-95 * x, y=-46 * x)):
                m.box('brass', (.060, .040, .17), (0, 0, -.055), bevel=.006, taper=(1.05, 1))
                m.box('steel_dark', (.046, .012, .080), (0, -.019, -.085), bevel=0)
                words(m, 'brass', '417174'[i], .048, (0, -.026, -.085), depth=.008)
        # Fire.
        for x, z, r in ((-.17, 1.28, .08), (-.05, 1.33, .11), (.08, 1.29, .10), (.18, 1.32, .07), (.0, 1.46, .06)):
            m.ball('glow_amber', r, (x, .17, z), scale=(1, .5, 1.25), seg=7, rings=4, emit=.5)
        for i in range(6):                                                # the grate it burns behind
            x = (i - 2.5) * .1
            m.tube('brass_dark', [(x, .02 - .3 * x * x, 1.07), (x, .08 - .5 * x * x, 1.32), (x, .02 - .3 * x * x, 1.56)], .013, sides=6, res=2, caps=False)
        for i in range(3):
            m.ball('char', R.uniform(.05, .09), (R.uniform(-.2, .2), R.uniform(-.2, .05), R.uniform(1.09, 1.14)), seg=7, rings=4)
        for s in (-1, 0, 1):
            m.cyl('brass', .021, .075, (s * .12, -.44, .985), rot(y=90), sides=9, bevel=0)
        # The suit: back, sides, and what is left of the front.
        nu, nv = 30, 11
        G = np.zeros((nv + 1, nu + 1, 3))
        org, dr = np.zeros_like(G), np.zeros_like(G)
        for j in range(nv + 1):
            for i in range(nu + 1):
                v = j / nv
                edge = 33 + 9 * sin(j * 1.9) + (6 if j % 2 else -5) + 22 * ease((.45 - v) / .45)
                a = rad(-90 + edge + (360 - 2 * edge) * i / nu)
                if v < .55:
                    z = lerp(.90, 1.52, v / .55)
                    e = 0
                else:
                    z, e = 1.52, 72 * (v - .55) / .45
                org[j, i] = (0, .10, z)
                dr[j, i] = (cos(a) * cos(rad(e)), sin(a) * cos(rad(e)), sin(rad(e)))
        G = hug(solid, org, dr, .022)
        for j in range(nv + 1):
            for i in range(nu + 1):
                a = math.atan2(dr[j, i, 1], dr[j, i, 0])
                drop = max(0, 1 - j / 3)
                G[j, i] += dr[j, i] * (.016 * sin(a * 11 + j * .8) + .035 * drop)
                if j == 0:
                    G[j, i, 2] += (-.17 if i % 2 else .03) * R.uniform(.5, 1.2) - .02
                elif j == 1:
                    G[j, i, 2] -= .02
        skin(m, 'cloth_grey', G, closed=False, thick=.014, hem=1, smooth=True)
        # Lapels, collar, tie.
        for s in (-1, 1):
            pts = hug(solid, [(0, .1, 1.5)] * 3, [V((s * sin(rad(w)) * cos(rad(e)), -cos(rad(w)) * cos(rad(e)), sin(rad(e)))).normalized() for w, e in ((38, 14), (30, 34), (22, 52))], .045)
            a = [V(p) for p in pts]
            o = V((s * .115, -.02, .035))
            g = [[a[0], a[0] + o * .25], [a[1], a[1] + o * 1.25], [a[1].lerp(a[2], .35), a[1].lerp(a[2], .35) + o * 1.0], [a[2], a[2] + o * .9]]
            if s < 0:
                g = [r[::-1] for r in g]
            skin(m, 'cloth_grey', g, closed=False, thick=.008)
            with m.at((s * .125, -.425, 1.735), rot(x=-30, y=s * 38, z=s * 34)):
                m.prism('cloth_white', [(-.05, -.015), (.012 * s, -.085), (.055, -.01), (.045, .04), (-.045, .04)], .006, bevel=0)
        m.ring('cloth_white', .15, .026, (0, -.30, 1.785), rot(x=24), sides=14, seg=5)
        for k, (w, h, z, y, q) in enumerate(((.065, .055, 1.715, -.485, 14), (.082, .11, 1.64, -.50, 8), (.095, .08, 1.555, -.508, 2))):
            m.box('cloth_black', (w, .014, h), (.008 + .012 * k, y, z), rot(x=-q, y=-5 * k), bevel=0)
        # Stamps growing out of its back.
        dirs = [(-34, 60, 1.9), (24, 64, 2.1), (-4, 46, 2.2), (-66, 50, 1.7), (64, 46, 1.8), (-34, 28, 1.8), (36, 26, 1.7), (2, 20, 1.9), (-70, 20, 1.3), (72, 16, 1.35), (-20, -2, 1.3), (28, -4, 1.2)]
        D = np.array([[sin(rad(w)) * cos(rad(e)), cos(rad(w)) * cos(rad(e)), sin(rad(e))] for w, e, _ in dirs])
        for p, d, (w, e, s) in zip(hug(solid, (0, .12, 1.52), D, 0), D, dirs):
            d = V(d) + V((R.uniform(-.15, .15), R.uniform(-.2, .1), R.uniform(.1, .35)))
            with m.at(p, d.to_track_quat('Z', 'Y').to_matrix() @ rot(z=R.uniform(0, 180))):
                m.lathe('wax', [(.075 * s, -.03), (.052 * s, .014), (.028 * s, .034)], sides=7, caps=False)
                stamp(m, s, base=False, sides=6)
        # Wet paper stuck to it.
        for w, e, sz in ((-58, 20, .2), (52, -8, .22), (-46, -22, .18), (20, 38, .13)):
            g = [[None] * 4 for _ in range(5)]
            for j in range(5):
                for i in range(4):
                    q = rad(w - 90) + (i / 3 - .5) * sz / .5 + .05 * j
                    z = 1.5 + .5 * sin(rad(e)) + (j / 4 - .5) * sz * 1.35 + .02 * i
                    g[j][i] = (cos(q), sin(q), z)
            g = np.array(g)
            dd = g.copy()
            dd[..., 2] = 0
            oo = np.zeros_like(g) + (0, .1, 0)
            oo[..., 2] = g[..., 2]
            pp = hug(solid, oo, dd, .045)
            pp[0] += dd[0] * .035
            pp[:, 0] += dd[:, 0] * .012
            skin(m, 'paper', pp, closed=False, thick=.003, hem=1, smooth=True)
    with m.part('mouth', (0, -.52, 1.42), 'torso'):
        pass

    with m.part('belly', (0, -.44, .985), 'torso'):
        blob(m, 'wax', jaw, (-.5, -.64, .84), (.5, 0, 1.52), .018, 850, inner=('char', fire))
        m.tube('brass_dark', [gum(x, -.095, .0) for x in (-.32, -.24, -.16, -.08, 0, .08, .16, .24, .32)], .024, sides=6, res=2)
        for i in range(5):
            x = (i - 2) * .117
            with m.at(gum(x, -.095, .008, 1), rot(x=2, z=-95 * x, y=-46 * x)):
                m.box('brass', (.050, .038, .17), (0, 0, .055), bevel=.006, taper=(.8, .85))
                m.box('steel_dark', (.036, .012, .075), (0, -.018, .06), bevel=0)
                words(m, 'brass', '71417'[i], .042, (0, -.025, .06), depth=.008)
        for s in (-.5, .5):
            m.cyl('brass_dark', .023, .115, (s * .12 * 2, -.44, .985), rot(y=90), sides=10)
        # The seal it was closed with.
        with m.at((0, -.515, 1.155), rot(x=-2)):
            m.lathe('wax', [(.135, -.03), (.14, 0), (.128, .016), (.112, .018), (.106, .006), (.001, .006)], r=rot(x=90), sides=22, caps=False)
            chevrons(m, 'wax', .125, (0, -.004, .008), depth=.014)

    with m.part('head', (0, -.26, 1.80), 'torso'):
        def skull(P):
            Q = P - np.array((0, -.075, -.10))
            d = fuse(.05, ell(Q, (0, -.25, 2.055), (.096, .115, .116)), ell(Q, (0, -.305, 1.955), (.068, .078, .085)), cap(Q, (0, -.20, 1.86), (0, -.24, 2.0), .11, .085))
            for s in (-1, 1):
                d = smin(d, cap(Q, (s * .010, -.366, 2.058), (s * .085, -.325, 2.105), .021, .019), .016)     # brow
                d = smin(d, ell(Q, (s * .060, -.335, 1.992), (.026, .028, .020)), .018)                       # cheek
                d = smin(d, cap(Q, (s * .088, -.29, 2.0), (s * .085, -.30, 1.90), .016, .02), .02)            # what runs down it
            d = smin(d, cap(Q, (0, -.372, 2.045), (0, -.392, 2.0), .011, .019), .012)
            for s in (-1, 1):
                d = smax(d, -ell(Q, (s * .042, -.378, 2.034), (.031, .042, .024)), .01)
                d = smax(d, -ell(Q, (s * .072, -.36, 1.955), (.016, .03, .036)), .012)
            d = smax(d, -ell(Q, (0, -.395, 1.945), (.044, .06, .033)), .01)                                   # it is always open
            for x, z0, l in ((-.030, 1.985, .05), (.006, 1.985, .034), (.034, 1.985, .062), (-.05, 1.90, .07), (.02, 1.895, .09)):
                d = smin(d, cap(Q, (x, -.374, z0), (x, -.374, z0 - l), .0075, .009), .008)
            return d + .007 * nz(P, (30, 30, 9), 3)
        blob(m, 'wax', skull, (-.17, -.53, 1.60), (.17, -.13, 2.12), .009, 1040, uv='z')
        for s in (-1, 1):
            m.ball('void', .023, (s * .042, -.413, 1.934), seg=8, rings=5)
            m.ball('glow_amber', .0095, (s * .041, -.432, 1.932), seg=7, rings=5)
        m.ball('void', .04, (0, -.40, 1.845), seg=8, rings=5)

    for s, n in SIDES:
        sh, el = V((s * .56, .03, 1.75)), V((s * .62, .0, 1.24))
        with m.part(f'arm_{n}', sh, 'torso'):
            def upper(P):
                d = fuse(.05, ell(P, sh, (.275, .285, .285)), cap(P, sh, el, .17, .145))
                for a, l in ((-100, .17), (-62, .24), (-20, .13), (30, .2), (190, .16), (-140, .22)):
                    c = sh + V((cos(rad(a)) * .255, sin(rad(a)) * .265, -.03))
                    d = smin(d, cap(P, c, c + V((-.02 * cos(rad(a)), -.02 * sin(rad(a)), -l)), .03, .026), .03)
                return d + flow(P, 4 + s, .011)
            blob(m, 'wax', upper, tuple(sh + V((-.38, -.38, -.72))), tuple(sh + V((.38, .38, .38))), .022, 470)
            def sleeve(i, j, nn=16):
                a = 2 * pi * i / nn
                t = j / 4
                c = sh.lerp(el, .36 + .70 * t)
                r = lerp(.215, .172, t) + .013 * sin(3 * a + 5 * t) + (.02 if j in (1, 3) else 0)
                z = c.z + ((.075 if i % 2 else -.04) * R.uniform(.5, 1.2) if j == 0 else (-.05 if i % 2 else .02) * R.uniform(.4, 1.2) if j == 4 else 0)
                return V((c.x + r * cos(a), c.y + r * sin(a), z))
            skin(m, 'cloth_grey', [[sleeve(i, j) for i in range(16)] for j in range(4, -1, -1)], thick=.014, hem=1, smooth=True)
        with m.part(f'fore_{n}', el, f'arm_{n}'):
            wr = V((s * .625, -.02, .84))
            fi = V((s * .63, -.03, .69))
            def lower(P):
                d = fuse(.05, ell(P, el, .15), cap(P, el, wr, .13, .155), ell(P, fi, (.165, .15, .125)))
                for i in range(4):                                       # fingers over the front of the block
                    x = fi.x + (i - 1.5) * .078
                    d = smin(d, cap(P, (x, fi.y - .13, fi.z + .05), (x, fi.y - .165, fi.z - .045), .043, .040), .018)
                    d = smin(d, cap(P, (x, fi.y - .165, fi.z - .05), (x, fi.y - .12, fi.z - .11), .038, .033), .012)
                d = smin(d, cap(P, (fi.x - s * .15, fi.y - .02, fi.z + .03), (fi.x - s * .15, fi.y - .14, fi.z - .04), .045, .036), .02)
                return d + flow(P, 7 + s, .009)
            blob(m, 'wax', lower, tuple(fi + V((-.27, -.27, -.2))), tuple(el + V((.24, .24, .2))), .0165, 620)
            m.lathe('brass', [(.155, -.035), (.178, -.03), (.178, -.012), (.168, -.006), (.168, .006), (.178, .012), (.178, .03), (.155, .035)], wr + V((0, 0, .055)), rot(x=3), sides=14, caps=False)
            for i in range(4):
                a = rad(i * 90 - 45)
                m.cyl('brass_dark', .015, .012, wr + V((.17 * cos(a), .17 * sin(a), .055)), along((0, 0, 0), (cos(a), sin(a), 0)), sides=6, bevel=0, smooth=False)
            # What it hits you with.
            m.box('walnut', (.36, .33, .12), fi + V((0, 0, -.155)), bevel=.014)
            m.box('brass', (.372, .342, .026), fi + V((0, 0, -.165)), bevel=.004)
            m.box('rubber', (.33, .30, .035), fi + V((0, 0, -.228)), bevel=.004)
            with m.at(fi + V((0, 0, -.246)), rot(x=90)):
                words(m, 'wax', 'VOID' if s > 0 else 'PAID', .10, (0, 0, 0), rot(z=180), depth=.012, spacing=.92)

    # Legs. His right one still has its trouser and its shoe.
    for s, n in SIDES:
        h, k, a_ = V((s * .215, .03, .78)), V((s * .245, .02, .45)), V((s * .26, .05, .135))
        good = s < 0
        with m.part(f'leg_{n}', h, 'hips'):
            m.ball('cloth_grey', .18, h, seg=12, rings=6)
            def thigh(i, j, nn=16):
                a = 2 * pi * i / nn
                t = j / 5
                c = h.lerp(k, t * (1.08 if good else .62))
                r = lerp(.205, .165, t) * (1 + .035 * sin(4 * a + 7 * t))
                return V((c.x + r * cos(a), c.y + r * sin(a), c.z + ((-.09 if i % 2 else .02) * R.uniform(.5, 1.2) if j == 5 and not good else 0)))
            skin(m, 'cloth_grey', [[thigh(i, j) for i in range(16)] for j in range(5, -1, -1)], thick=.014, hem=1, smooth=True)
            if not good:
                blob(m, 'wax', lambda P: fuse(.04, cap(P, h, k, .165, .15), ell(P, k, .152), cap(P, k + V((.05, -.12, .14)), k + V((.05, -.14, .0)), .035)) + flow(P, 21, .014),
                     tuple(k + V((-.24, -.24, -.2))), tuple(h + V((.24, .24, .1))), .021, 420)
            else:
                m.ball('cloth_grey', .155, k, seg=12, rings=6)
        with m.part(f'shin_{n}', k, f'leg_{n}'):
            if good:
                m.ball('cloth_grey', .158, k, seg=12, rings=6)
                def calf(i, j, nn=16):
                    a = 2 * pi * i / nn
                    t = j / 6
                    c = k.lerp(a_, t * 1.0)
                    r = (.158, .152, .146, .146, .158, .146, .162)[j] * (1 + .03 * sin(3 * a + 9 * t))
                    return V((c.x + r * cos(a), c.y + r * sin(a) * 1.05, c.z - (.03 * sin(a) if j == 6 else 0)))
                skin(m, 'cloth_grey', [[calf(i, j) for i in range(16)] for j in range(6, -1, -1)], thick=.014, smooth=True)
                m.cyl('cloth_white', .085, .16, a_ + V((0, 0, .03)), sides=12)
            else:
                blob(m, 'wax', lambda P: fuse(.05, ell(P, k, .15), cap(P, k, a_ + V((0, 0, .015)), .135, .135), cap(P, k + V((-.08, -.1, -.05)), k + V((-.09, -.14, -.22)), .04), cap(P, k + V((.11, -.05, -.05)), k + V((.14, -.07, -.18)), .035)) + flow(P, 25, .016),
                     tuple(a_ + V((-.27, -.27, -.18))), tuple(k + V((.25, .25, .2))), .02, 520)
        with m.part(f'foot_{n}', a_, f'shin_{n}'):
            if good:                                                      # a very good shoe
                def sole(t, g=0):
                    w = table(((0, .04), (.06, .068), (.2, .078), (.42, .066), (.68, .092), (.86, .083), (.96, .05), (1, .012)), t)[0] + g
                    return w, lerp(.17, -.27, t)
                X = a_.x
                n_ = 18
                for z0, z1, g, mt in ((0, .024, .010, 'rubber'),):
                    o = [(sole(i / 11, g)[0], sole(i / 11)[1]) for i in range(12)]
                    ring = [(X - w, y) for w, y in o] + [(X + w, y) for w, y in o[::-1]]
                    skin(m, mt, [[V((x, y, z)) for x, y in ring] for z in (z0, z1)], caps=True, bevel=0)
                m.box('rubber', (.15, .13, .035), (X, .10, .018), bevel=.004)
                rows = []
                for i in range(13):
                    t = i / 12
                    w, y = sole(t)
                    top = table(((0, .15), (.12, .19), (.34, .19), (.5, .15), (.7, .10), (.9, .082), (1, .05)), t)[0]
                    rows.append([V((X + w * cos(b), y, .022 + (top - .022) * max(0, sin(b)) ** .75)) for b in [pi * q / 10 for q in range(11)]])
                shut = lambda r, y: [V((lerp(X, p.x, .05), y, lerp(.022, p.z, .45))) for p in r]
                rows = [shut(rows[0], .176)] + rows + [shut(rows[-1], -.274)]
                skin(m, 'leather', [r[::-1] for r in rows][::-1], closed=False, smooth=True)
                for i in range(4):
                    y = -.03 - i * .032
                    m.box('cloth_black', (.07, .012, .008), (X, y, table(((-.14, .125), (-.03, .172)), y)[0] + .006), rot(x=24, z=12 * (-1) ** i), bevel=0)
                m.tube('leather', [(X + .03 * cos(q), .06 + .0 + .085 * sin(q), .185) for q in [2 * pi * i / 10 for i in range(11)]], .012, sides=5, res=1)
            else:
                X = a_.x
                def melt(P):
                    d = fuse(.07, ell(P, (X, .03, .12), (.17, .17, .15)), ell(P, (X + .02, -.07, .035), (.26, .27, .075)))
                    for a, l, r in ((-100, .30, .075), (-60, .33, .065), (-140, .30, .06), (-15, .30, .06), (60, .24, .06), (170, .22, .05)):
                        d = smin(d, ell(P, (X + l * .8 * cos(rad(a)), -.05 + l * .8 * sin(rad(a)), .022), (r, r, .05)), .06)
                    return np.maximum(d + flow(P, 31, .012), .002 - P[..., 2])
                blob(m, 'wax', melt, (X - .4, -.45, -.02), (X + .4, .32, .32), .02, 590, uv='box')
                for x, y, q in ((.10, -.19, 20),):
                    with m.at((X + x, y, .062), rot(x=70, z=q)):
                        stamp(m, .62)
    return {'shots': {
        'low': dict(eye=(2.0, -3.6, .75), aim=(0, 0, 1.15), lens=50),
        'front': dict(eye=(0, -4.2, 1.65), aim=(0, 0, 1.17), lens=50),
        'back': dict(eye=(-2.2, 3.4, 2.2), aim=(0, 0, 1.2), lens=50),
        'head': dict(eye=(.5, -1.7, 1.75), aim=(0, -.3, 1.75), lens=70),
        'pose': dict(eye=(1.5, -4.1, .6), aim=(0, -.2, 1.35), lens=42, pose={
            'torso': (14, 0, -8), 'belly': (68, 0, 0), 'head': (-18, 0, 12), 'arm_l': (-150, 0, 18), 'fore_l': (-40, 0, 0), 'arm_r': (-50, -20, 0), 'fore_r': (-62, 0, 0),
            'leg_l': (-32, 0, 0), 'shin_l': (40, 0, 0), 'foot_l': (-8, 0, 0), 'leg_r': (22, 0, 0), 'shin_r': (18, 0, 0), 'foot_r': (-30, 0, 0)}),
    }}


# ---- 2. Denial Officer
def officer_head(m):
    # The bell: a deep bowl on its side, taller than it is wide, mouth to the front and a little down.
    with m.at((0, .0, 1.945), rot(x=90 + 9), (.94, 1.06, 1)):
        m.lathe('paint_white', [(.001, -.225), (.10, -.21), (.175, -.155), (.216, -.07), (.226, .03), (.222, .10), (.205, .135)], sides=20, caps=False)
        m.lathe('brass', [(.196, .118), (.232, .124), (.238, .165), (.226, .185), (.200, .185), (.186, .168)], sides=20, caps=False)
        m.lathe('void', [(.190, .176), (.184, .05), (.165, -.05), (.11, -.13), (.001, -.16)], sides=14, caps=False)
        for i in range(8):
            a = rad(i * 45 + 22.5)
            m.cyl('steel_dark', .011, .012, (.213 * cos(a), .213 * sin(a), .188), sides=6, bevel=0, smooth=False)
    # A hood over it: long, low, pulled down at the front.
    def hood(u, v):
        a = rad(lerp(-6, 186, u))
        mid = 1 - abs(2 * u - 1)
        r = lerp(.262, .250, v)
        y = lerp(-.215 - .075 * mid ** .7, .13, v)
        return V((-r * .94 * cos(a), y, 1.952 + r * 1.06 * sin(a) - .055 * (1 - v) * mid - .02 * v * v))
    patch(m, 'paint_white', hood, 14, 4, .024, .006)
    for s in (-1, 1):
        patch(m, 'paint_red', lambda u, v: hood(.5 + s * .035 + (u - .5) * .042, .06 + .86 * v) + V((0, 0, .008)), 1, 4, .012, .002, hem=0)
        m.cyl('steel_dark', .076, .05, (s * .250, .035, 1.93), rot(y=90), sides=10, bevel=.01)     # ears
        m.cyl('brass', .040, .03, (s * .280, .035, 1.93), rot(y=90), sides=9, bevel=.008)
        m.tube('rubber', [(s * .25, .07, 1.89), (s * .235, .15, 1.81), (s * .15, .16, 1.76)], .018, sides=6, res=3)
        m.box('steel_dark', (.028, .11, .13), (s * .175, -.10, 1.765), rot(x=12, y=s * 32), bevel=.008)      # jaw guards


@enemy
def denial_officer(m):
    m.loose = [('shutter_l',), ('shutter_r',)]

    def trunk(a, z, off=0):
        rx, ry, cy, p = table(((1.10, .150, .125, .01, 2.6), (1.20, .150, .125, .01, 2.6), (1.32, .205, .160, .005, 2.8), (1.48, .268, .195, .0, 3.2), (1.58, .272, .19, .005, 3), (1.66, .20, .16, .01, 2.4), (1.70, .13, .13, .0, 2)), z)
        x, y = oval(rx + off, ry + off, a, p, (0, cy))
        return V((x, y, z))

    def plate(a0, a1, z0, z1, off=.022, mat='paint_white', nu=6, nv=3, thick=.024, cut=0, bevel=.005):
        """Armour that follows the body. cut slopes the lower corners in."""
        def f(u, v):
            a = lerp(a0, a1, u)
            z = lerp(z0 + cut * abs(2 * u - 1) ** 2, z1, v)
            return trunk(rad(a), z, off)
        patch(m, mat, f, nu, nv, thick, bevel, hem=0)

    with m.part('hips', (0, .01, 1.06)):
        m.lathe('rubber', [(.10, -.10), (.135, -.07), (.15, .0), (.14, .08), (.125, .10)], (0, .01, 1.06), sides=14)
        skin(m, 'cloth_black', [[V((*oval(rx, ry, 2 * pi * i / 14, 2.6, (0, .01)), z)) for i in range(14)] for rx, ry, z in ((.075, .09, .90), (.13, .12, .96), (.165, .135, 1.04), (.155, .13, 1.12))], caps=True, smooth=True)
        m.prism('paint_white', [(-.055, -.10), (.055, -.10), (.085, .07), (-.085, .07)], .05, (0, -.155, 1.03), bevel=.008)
        m.prism('paint_white', [(-.055, -.10), (.055, -.10), (.085, .07), (-.085, .07)], .05, (0, .13, 1.03), bevel=.008)
        m.box('paint_red', (.05, .012, .035), (0, -.158, 1.055), bevel=.003)
        for s in (-1, 1):
            m.box('paint_white', (.035, .16, .15), (s * .175, .01, 1.055), rot(y=s * -7), bevel=.01)
            m.box('brass_dark', (.012, .10, .035), (s * .196, .01, 1.03), rot(y=s * -7), bevel=.003)
        skin(m, 'steel_dark', [[V((*oval(.172, .15, 2 * pi * i / 14, 2.6, (0, .01)), z)) for i in range(14)] for z in (1.10, 1.145)], caps=True, bevel=.006)

    with m.part('torso', (0, .01, 1.17), 'hips'):
        with m.at((0, .01, 1.185), scale=(1, .82, 1)):
            bellows(m, 'rubber', .150, .13, 3, deep=.88, sides=14)
        skin(m, 'cloth_black', [[trunk(2 * pi * i / 16, z) for i in range(16)] for z in (1.23, 1.32, 1.42, 1.50, 1.58, 1.65, 1.70)], caps=True, smooth=True)
        # Chest: two breast plates either side of a spine of steel, ribs below, collar above.
        for s in (-1, 1):
            a = (-84, -18) if s > 0 else (-162, -96)
            plate(*a, 1.415, 1.635, .040, thick=.034, nu=6, nv=3, bevel=.007)
            plate(*a, 1.345, 1.41, .022, thick=.02, nu=6, nv=1)
            plate(*((-80, -26) if s > 0 else (-154, -100)), 1.275, 1.335, .014, thick=.02, nu=5, nv=1)
            plate(*((18, 84) if s > 0 else (96, 162)), 1.40, 1.62, .03, thick=.026, nu=4, nv=2)
            for z in (1.45, 1.60):                                        # screws
                for w in ((-32,) if s > 0 else (-148,)):
                    q = trunk(rad(w), z, .042)
                    m.cyl('steel_dark', .0085, .010, q, along((0, 0, 0), (q.x * .55, q.y, 0)), sides=6, bevel=0, smooth=False)
        with m.at((0, -.232, 1.50)):
            m.box('steel_dark', (.05, .05, .24), bevel=.006)
            m.box('paint_red', (.03, .012, .05), (0, -.028, .06), bevel=.003)
            for i in range(4):
                m.box('void', (.03, .006, .008), (0, -.0255, -.01 - i * .022), bevel=0)
        with m.at((.135, -.243, 1.565), rot(z=9)):
            m.box('brass', (.085, .008, .034), bevel=.002)
            m.box('paint_black', (.075, .004, .024), (0, -.004, 0), bevel=0)
            words(m, 'brass', '14B', .014, (0, -.0065, 0), depth=.002)
        # Shoulder yoke that carries the shutter hinges.
        for s in (-1, 1):
            m.box('steel_dark', (.13, .11, .085), (s * .27, .07, 1.625), rot(y=s * 8), bevel=.012)
            rod(m, 'gunmetal', (s * .22, .115, 1.655), (s * .515, .02, 1.70), .030, sides=10)
            rod(m, 'gunmetal', (s * .22, .125, 1.52), (s * .515, .02, 1.48), .026, sides=10)
            rod(m, 'steel_dark', (s * .515, .02, 1.42), (s * .515, .02, 1.76), .026, sides=8)
            for z in (1.435, 1.75):
                m.cyl('brass', .042, .03, (s * .515, .02, z), sides=10, bevel=0)
            rod(m, 'steel_dark', (s * .20, .17, 1.38), (s * .40, .08, 1.425), .022, sides=7, bevel=0)
            rod(m, 'chrome', (s * .40, .08, 1.425), (s * .515, .02, 1.45), .012, sides=6, bevel=0)
        # Neck ring.
        m.lathe('steel_dark', [(.185, -.03), (.215, -.02), (.215, .015), (.19, .03), (.15, .03)], (0, .0, 1.695), rot(x=8), sides=24)
        m.lathe('brass', [(.150, .02), (.178, .022), (.178, .045), (.150, .05)], (0, .0, 1.695), rot(x=8), sides=24, caps=False)
        # What he carries on his back: air, and a tube for incoming claims.
        m.box('paint_dark', (.27, .10, .34), (0, .235, 1.47), bevel=.02, segs=2)
        for s in (-1, 1):
            m.lathe('paint_white', [(.001, -.20), (.045, -.19), (.062, -.16), (.062, .15), (.045, .185), (.02, .195)], (s * .085, .315, 1.46), sides=12, caps=False)
            m.cyl('brass', .024, .045, (s * .085, .315, 1.665), sides=10)
            for z in (1.36, 1.55):
                m.cyl('steel_dark', .066, .022, (s * .085, .315, z), sides=9, bevel=0)
            m.tube('rubber', [(s * .085, .315, 1.68), (s * .10, .30, 1.745), (s * .15, .19, 1.75), (s * .165, .10, 1.70)], .017, sides=6, res=3)

    with m.part('head', (0, 0, 1.72), 'torso'):
        with m.at((0, 0, .174), scale=.9):
            officer_head(m)
        m.lathe('rubber', [(.03, 1.60), (.075, 1.612), (.082, 1.625), (.108, 1.645), (.110, 1.662), (.126, 1.685), (.124, 1.705), (.128, 1.73), (.10, 1.745)], sides=12, caps=False)
    with m.part('visor', (0, -.03, 1.925), 'head'):
        def slit(u, v):
            a = rad(lerp(-140, -40, u))
            return V((.135 * cos(a), .032 + .1125 * sin(a), 1.925 + .9 * ((v - .5) * .015 * (.45 + 1.1 * min(1, 3 * (1 - abs(2 * u - 1)))) - .006 * abs(2 * u - 1) ** 2)))
        patch(m, 'glow_red', slit, 8, 1, .008, 0)

    # Shutters, closed. Each is a curved screen on two arms from the hinge beside the shoulder.
    CX, CY, RX, RY = 0, .02, .535, .57
    for s, n in SIDES:
        H = V((s * .515, .02, 1.59))
        with m.part(f'shutter_{n}', H, 'torso'):
            def wall(u, v, off=0):
                """u 0 at the hinge side, 1 at the middle seam."""
                b = rad(lerp(-6, -89.3, u))
                return V((CX + s * (RX + off) * cos(b), CY + (RY + off) * sin(b) - .0, lerp(.60, 1.76, v)))

            def face(u0, u1, v0, v1, mat, off, thick, nu=8, nv=1, bevel=.004, top=None):
                def f(u, v):
                    q = u if s < 0 else 1 - u
                    uu = lerp(u0, u1, q)
                    p = wall(uu, lerp(v0, v1, v), off)
                    if top:
                        p.z = lerp(wall(uu, v0).z, top(uu), v)
                    return p
                patch(m, mat, f, nu, nv, thick, bevel)
            crest = lambda u: 1.60 + .17 * ease((u - .05) / .75)          # rises to the chin
            foot = lambda u: .56 + .16 * ease((.6 - u) / .6)
            def strip(mat, u0, u1, lo, hi, off, thick, nu, nv, bevel=.006):
                def f(u, v):
                    uu = lerp(u0, u1, u if s < 0 else 1 - u)
                    p = wall(uu, 0, off)
                    p.z = lerp(lo(uu), hi(uu), v)
                    return p
                patch(m, mat, f, nu, nv, thick, bevel)
            strip('perforated', .10, .985, lambda u: foot(u) + .02, lambda u: crest(u) - .03, 0, .012, 8, 3, 0)
            strip('paint_white', .08, .99, lambda u: foot(u) - .015, lambda u: foot(u) + .085, .012, .036, 8, 1)
            strip('paint_white', .08, .99, lambda u: crest(u) - .085, crest, .012, .036, 8, 1)
            strip('paint_white', .08, .985, lambda u: 1.10, lambda u: 1.345, .014, .034, 8, 1)       # the word plate
            strip('steel_dark', .08, .985, lambda u: 1.350, lambda u: 1.372, .020, .030, 6, 1, 0)
            strip('steel_dark', .08, .985, lambda u: 1.073, lambda u: 1.095, .020, .030, 6, 1, 0)
            strip('paint_white', .925, .992, lambda u: foot(u) + .02, lambda u: crest(u) - .02, .018, .046, 1, 3)
            strip('paint_white', .48, .53, lambda u: foot(u) + .02, lambda u: crest(u) - .02, .010, .028, 1, 3, 0)
            strip('steel_dark', .07, .15, lambda u: foot(u) + .02, lambda u: crest(u) - .02, .018, .046, 1, 3)
            # The seam: teeth that lock into the other half.
            for i in range(4):
                z = .72 + i * .30 + (.075 if s > 0 else -.075)
                p = wall(.985, 0, .016)
                m.box('steel_dark', (.055, .05, .11), (p.x - s * .012, p.y + .01, z), bevel=.008)
                m.box('paint_red', (.040, .008, .014), (p.x - s * .008, p.y - .018, z), bevel=0)
            # DENIED, half on each.
            for i, ch in enumerate('IED' if s > 0 else 'NED'):
                uu = (.795, .625, .43)[i] if s < 0 else (.86, .715, .525)[i]
                p, q = wall(uu, 0, .018), wall(uu + .01, 0, .018)
                d = (q - p) * -s
                p.z = 1.222
                words(m, 'paint_red', ch, .165, p, rot(z=math.degrees(math.atan2(d.y, d.x))), depth=.018)
            # Dents: where it has stopped things.
            for uu, z, r in ((.35, .95, .028), (.72, .86, .022), (.28, 1.42, .02)):
                p, q = wall(uu, 0, .004), wall(uu + .01, 0, .004)
                p.z = z
                m.lathe('gunmetal', [(r, 0), (r * .85, .008), (r * .4, .002), (.001, -.002)], p, along(V((CX, CY, z)), p), sides=8, caps=False)
            # Arms and hinge.
            for z in (1.50, 1.68):
                a, b = V((H.x, H.y, z)), wall(.11, 0, -.01)
                c = wall(.45, 0, -.03)
                b.z = c.z = z - .02
                m.cyl('steel_dark', .040, .07, a, sides=10, bevel=.008)
                m.tube('gunmetal', [a, a + V((s * .035, -.09, 0)), wall(.25, 0, -.05) + V((0, 0, z - .02 - .60)), c], .021, sides=6, res=2)
            m.box('steel_dark', (.03, .10, .26), wall(.12, 0, -.02) + V((0, 0, .99)), bevel=.008)
            piston(m, H + V((0, 0, -.06)), wall(.42, 0, -.035) + V((0, 0, .42)), .017, sides=7, ends=False)

    for s, n in SIDES:
        sh, el = V((s * .355, .0, 1.575)), V((s * .375, .0, 1.24))
        with m.part(f'arm_{n}', sh, 'torso'):
            m.ball('rubber', .088, sh, seg=10, rings=5)
            def pauldron(u, v, off=0):
                a, e = rad(lerp(-160, 160, u)), rad(lerp(-30, 78, v))
                r = .150 + off
                return sh + V((s * r * cos(a) * cos(e), r * 1.05 * sin(a) * cos(e) * s, r * sin(e) * .96))
            patch(m, 'paint_white', pauldron, 9, 3, .022, .006, hem=1)
            patch(m, 'steel_dark', lambda u, v: pauldron(u, v * .34 - .17, -.012), 10, 1, .014, 0)
            m.cyl('brass', .026, .016, sh + V((s * .150, 0, .03)), rot(y=90), sides=10)
            skin(m, 'cloth_black', [[V((*oval(r, r * 1.05, 2 * pi * i / 12, 2, (lerp(el.x, sh.x, (z - el.z) / .335), 0)), z)) for i in range(12)] for r, z in ((.066, 1.27), (.076, 1.33), (.082, 1.44), (.075, 1.55))], caps=True, smooth=True)
            patch(m, 'paint_dark', lambda u, v: V((lerp(el.x, sh.x, v) + s * .092 * cos(rad(lerp(-100, 100, u))), s * .096 * sin(rad(lerp(-100, 100, u))), lerp(1.325, 1.45, v))), 6, 1, .014, .004, hem=0)
            hub(m, .062, .125, el, sides=10)
        if s > 0:
            with m.part('fore_l', el, 'arm_l'):
                m.ball('rubber', .066, el, seg=9, rings=4)
                wr = V((.39, -.01, .955))
                skin(m, 'cloth_black', [[V((*oval(r, r, 2 * pi * i / 12, 2, (lerp(wr.x, el.x, (z - wr.z) / .285), -.005)), z)) for i in range(12)] for r, z in ((.052, .955), (.062, 1.05), (.066, 1.14), (.055, 1.22))], caps=True, smooth=True)
                skin(m, 'paint_dark', [[V((*oval(r, r * 1.02, 2 * pi * i / 12, 3, (lerp(wr.x, el.x, (z - wr.z) / .285), -.005)), z)) for i in range(12)] for r, z in ((.070, .985), (.082, 1.06), (.084, 1.14), (.074, 1.175))], thick=.014, bevel=.004, smooth=True)
                m.box('paint_white', (.016, .10, .15), (.39 + .085, -.005, 1.08), bevel=.003)
                m.cyl('steel_dark', .062, .035, wr + V((0, 0, .0)), sides=12, bevel=.006)
                # Hand.
                m.box('rubber', (.055, .105, .10), wr + V((0, 0, -.065)), bevel=.014, taper=(1, .85))
                m.box('paint_white', (.018, .085, .07), wr + V((.034, 0, -.06)), bevel=.006)
                for i in range(4):
                    y = -.052 + i * .034
                    p = wr + V((0, y, -.11))
                    m.tube('rubber', [p, p + V((.006, 0, -.045)), p + V((-.008, 0, -.085)), p + V((-.035, 0, -.10))], [.0165, .0165, .015, .012], sides=5, res=1)
                p = wr + V((-.012, -.058, -.05))
                m.tube('rubber', [p, p + V((-.008, -.03, -.03)), p + V((-.015, -.03, -.07))], [.018, .016, .012], sides=6, res=2)
        else:
            with m.part('fore_r', el, 'arm_r'):
                x = -.385
                m.ball('steel_dark', .068, el, seg=9, rings=5)
                def gun(rows, mat, sides=14, p=3.4, **k):
                    skin(m, mat, [[V((*oval(rx, ry, 2 * pi * i / sides, p, (x, -.012)), z)) for i in range(sides)] for rx, ry, z in rows], **k)
                gun(((.072, .086, 1.19), (.092, .108, 1.165), (.094, .112, .90), (.086, .102, .86)), 'paint_white', caps=True, bevel=.007)
                gun(((.075, .09, .87), (.075, .09, .80)), 'steel_dark', caps=True)
                for i in range(3):
                    gun(((.091, .108, .845 - i * .022), (.091, .108, .833 - i * .022)), 'brass', caps=True)
                gun(((.070, .084, .80), (.080, .096, .785), (.080, .096, .62), (.072, .088, .605)), 'paint_white', caps=True, bevel=.006)
                for a in range(6):                                          # slots over the barrel
                    b = rad(a * 60 + 30)
                    px, py = oval(.081, .097, b, 3.4, (x, -.012))
                    m.box('void', (.02, .006, .11), (px, py, .70), rot(z=math.degrees(b) + 90), bevel=0)
                m.lathe('steel_dark', [(.078, .60), (.092, .59), (.092, .505), (.082, .49), (.066, .49), (.060, .56), (.001, .56)][::-1], (x, -.012, 0), sides=16, caps=False)
                m.lathe('brass', [(.080, .487), (.096, .492), (.096, .512), (.080, .516)], (x, -.012, 0), sides=16, caps=False)
                m.ball('glow_amber', .058, (x, -.012, .565), scale=(1, 1, .55), seg=12, rings=5)
                for i in range(3):
                    a = rad(i * 120 + 90)
                    m.box('steel_dark', (.05, .008, .02), (x + .058 * cos(a), -.012 + .058 * sin(a), .506), rot(z=i * 120 + 90), bevel=0)
                # Sight, cable, serial plate.
                m.box('steel_dark', (.03, .035, .20), (x, -.138, 1.03), bevel=.006)
                m.cyl('brass', .017, .075, (x, -.165, .98), sides=10)
                m.tube('rubber', [(x - .05, .095, 1.14), (x - .06, .145, 1.05), (x - .05, .145, .90), (x - .035, .09, .82)], .016, sides=6, res=3)
                m.box('paint_red', (.006, .05, .16), (x - .096, -.012, 1.02), bevel=.002)
                m.box('steel_dark', (.02, .03, .05), (x + .09, -.012, 1.10), bevel=.004)
            with m.part('muzzle', (x, -.012, .485), 'fore_r'):
                pass

    for s, n in SIDES:
        h, k, a_ = V((s * .115, .01, 1.0)), V((s * .125, .0, .60)), V((s * .13, .025, .15))
        with m.part(f'leg_{n}', h, 'hips'):
            m.ball('rubber', .098, h, seg=10, rings=5)
            skin(m, 'cloth_black', [[V((*oval(r, r * 1.1, 2 * pi * i / 12, 2.3, (lerp(k.x, h.x, (z - .6) / .4), .005)), z)) for i in range(12)] for r, z in ((.070, .62), (.082, .72), (.098, .86), (.098, .97))], caps=True, smooth=True)
            patch(m, 'paint_white', lambda u, v: V((lerp(k.x, h.x, .3 + .5 * v) + lerp(.098, .115, v) * cos(rad(lerp(-172, -8, u))), .0 + lerp(.108, .126, v) * sin(rad(lerp(-172, -8, u))), lerp(.715, .925, v) - .03 * v * abs(2 * u - 1))), 6, 2, .018, .005, hem=0)
            m.box('brass_dark', (.06, .01, .02), (h.x, -.121, .745), bevel=.003)
            hub(m, .070, .15, k, sides=10)
        with m.part(f'shin_{n}', k, f'leg_{n}'):
            m.ball('rubber', .074, k, seg=9, rings=5)
            m.ball('paint_white', .108, k + V((0, -.030, .012)), rot(x=90), scale=(.84, 1.05, .74), seg=12, rings=4, cut=(.5, 1))
            m.box('brass', (.05, .012, .05), k + V((0, -.110, .012)), bevel=.004)
            skin(m, 'cloth_black', [[V((*oval(r, r * 1.08, 2 * pi * i / 12, 2.3, (lerp(a_.x, k.x, (z - .15) / .45), .012)), z)) for i in range(12)] for r, z in ((.070, .16), (.085, .30), (.086, .44), (.066, .55))], caps=True, smooth=True)
            patch(m, 'paint_dark', lambda u, v: V((lerp(a_.x, k.x, v) + lerp(.100, .102, v) * cos(rad(lerp(-170, -10, u))), .010 + lerp(.102, .108, v) * sin(rad(lerp(-170, -10, u))), lerp(.225, .505, v) + .03 * v * (1 - abs(2 * u - 1)))), 6, 2, .018, .005, hem=0)
            m.box('paint_white', (.055, .02, .20), (a_.x, -.098, .345), bevel=.006)
            patch(m, 'steel_dark', lambda u, v: V((lerp(a_.x, k.x, v) + .094 * cos(rad(lerp(30, 150, u))), .012 + .104 * sin(rad(lerp(30, 150, u))), lerp(.25, .46, v))), 4, 1, .014, .004, hem=0)
            m.box('paint_red', (.012, .03, .06), (a_.x + s * .098, .012, .30), bevel=.002)
            bellows(m, 'rubber', .080, .09, 3, (a_.x, a_.y - .01, .19), sides=10)
        with m.part(f'foot_{n}', a_, f'shin_{n}'):
            m.ball('steel_dark', .078, a_, seg=9, rings=5)
            X = a_.x
            m.box('rubber', (.205, .44, .045), (X, -.045, .0225), bevel=.008)
            for i in range(5):
                m.box('rubber', (.218, .038, .024), (X, -.215 + i * .086, .013), bevel=0)
            def boot(b, y):
                w, h_ = table(((-.295, .045, .018), (-.27, .070, .058), (-.235, .088, .078), (-.15, .097, .100), (-.07, .097, .125), (.02, .092, .165), (.10, .090, .16), (.155, .07, .10)), y)
                return V((X + w * cos(b), y, .045 + h_ * max(0, sin(b)) ** .6))
            ys = (-.27, -.235, -.15, -.07, .02, .10, .155)
            skin(m, 'steel_dark', [[boot(pi * q / 8, y) for q in range(9)] for y in ys[::-1]], caps=True, smooth=True)
            with m.at((0, -.012, .006)):
                skin(m, 'paint_white', [[boot(pi * q / 8, y) + V((0, 0, .004)) for q in range(9)] for y in (-.10, -.15, -.235, -.268, -.292)], closed=False, thick=.014, caps=False, smooth=True)
            m.box('brass_dark', (.11, .02, .03), (X, -.288, .052), bevel=.005)
            m.box('paint_dark', (.17, .03, .05), (X, .165, .10), bevel=.008)
            for i in (-1, 1):
                m.cyl('brass_dark', .030, .02, (X + i * .092, a_.y, .15), rot(y=90), sides=10)
    return {'shots': {
        'low': dict(eye=(1.9, -3.8, .7), aim=(0, -.1, 1.08), lens=50),
        'front': dict(eye=(0, -4.1, 1.65), aim=(0, 0, 1.12), lens=52),
        'back': dict(eye=(-2.1, 3.2, 2.1), aim=(0, 0, 1.15), lens=52),
        'head': dict(eye=(.45, -1.5, 1.80), aim=(0, -.1, 1.85), lens=70),
        'open': dict(eye=(1.3, -4.0, 1.0), aim=(0, -.1, 1.12), lens=46, pose={'shutter_l': (0, 0, 105), 'shutter_r': (0, 0, -105)}),
        'pose': dict(eye=(-1.5, -3.9, .6), aim=(0, -.2, 1.15), lens=42, pose={
            'torso': (6, 0, 14), 'head': (4, 0, -12), 'arm_r': (-68, 0, -4), 'fore_r': (-20, 0, 0), 'arm_l': (20, 14, 0), 'fore_l': (-75, 0, 0),
            'leg_l': (-36, 0, 6), 'shin_l': (44, 0, 0), 'foot_l': (-8, 0, 0), 'leg_r': (20, 0, 0), 'shin_r': (14, 0, 0), 'foot_r': (-20, 0, 0)}),
    }}



# ---- 3. Bad-Faith Counsel
@enemy
def bad_faith_counsel(m):
    R = m.rng
    m.loose = [('scale_l',), ('scale_r',)]

    def drape(rows, z, a, amp, seed=0, n=11):
        """A point on heavy hanging cloth: rows of (z, rx, ry, cy), folds that deepen by amp."""
        rx, ry, cy = table(rows, z)
        f = 1 + amp * (sin(n * a + seed + 1.3 * z) * .6 + sin((n + 5) * a + 2.1 * seed) * .4)
        return V((rx * f * cos(a), cy + ry * f * sin(a), z))

    def tatter(i, deep, base=0.0):
        return base - deep * (R.uniform(.45, 1.15) if i % 2 else R.uniform(-.1, .25))

    def cape(mat, rows, zs, a0, a1, n, amp, ragged, seed=0, thick=.012, lining=None, hem=None, wide=None):
        """Open-fronted cloth. a0..a1 in degrees, or wide(v) giving the half opening at the front."""
        g = []
        for j, z in enumerate(zs):
            v = j / (len(zs) - 1)
            b0, b1 = (a0, a1) if wide is None else (-90 + wide(v), 270 - wide(v))
            g.append([])
            for i in range(n + 1):
                p = drape(rows, z, rad(lerp(b0, b1, i / n)), amp(v), seed)
                if j == 0 and ragged:
                    p.z += tatter(i, ragged)
                g[-1].append(p)
        skin(m, mat, g, closed=False, thick=thick, lining=lining, hem=hem, smooth=True)
        return g

    with m.part('hips', (0, .0, 1.22)):
        m.lathe('void', [(.001, 1.10), (.14, 1.12), (.15, 1.24), (.12, 1.34), (.001, 1.35)], sides=14, caps=False)
        rows = ((1.16, .205, .165, .01), (1.24, .19, .152, .01), (1.31, .20, .158, .01))
        skin(m, 'leather', [[drape(rows, z, 2 * pi * i / 18, .0) for i in range(18)] for z in (1.185, 1.265)], thick=.016, bevel=.003, smooth=True)
        m.box('brass', (.10, .02, .085), (0, -.158, 1.225), bevel=.006)
        m.box('void', (.066, .01, .05), (0, -.166, 1.225), bevel=0)
        for i, (a, l, mt) in enumerate(((-58, .17, 'paper'), (-46, .21, 'envelope'), (-128, .19, 'paper'), (-141, .14, 'cardboard'), (-34, .13, 'paper'))):      # dockets on strings
            p = drape(rows, 1.20, rad(a), 0) * 1.0 + V((.018 * cos(rad(a)), .018 * sin(rad(a)), 0))
            m.cyl('brass_dark', .004, .06, p + V((0, 0, -.03)), sides=5, bevel=0)
            m.box(mt, (.055, .003, l * .55), p + V((0, 0, -.06 - l * .27)), rot(z=a + 90, y=R.uniform(-8, 8)), bevel=0)

    skirt = ((.52, .40, .37, .02), (.70, .355, .325, .02), (.95, .275, .245, .015), (1.15, .215, .178, .01), (1.27, .185, .15, .01))
    with m.part('robe', (0, .01, 1.22), 'hips'):
        cape('cloth_black', skirt, (.64, .74, .86, 1.0, 1.13, 1.25), 0, 0, 42, lambda v: .085 * (1 - v) ** .8 + .012, .13, 1.0, lining='void', hem=3, wide=lambda v: 5 + 5 * (1 - v))
        for s in (-1, 1):                                                 # red piping down the front edge
            m.tube('cloth_red', [drape(skirt, z, rad(-90 + s * (5 + 5 * (1.25 - z) / .61)), .085 * ((1.25 - z) / .61) ** .8 + .012, 1.0) * 1.0 + V((0, -.006, 0)) for z in (1.24, 1.1, .95, .8, .68)], .008, sides=5, res=2)
        # Stole ends: long paper bands over the robe.
        for s in (-1, 1):
            g = [[drape(skirt, z, rad(-90 + s * lerp(13, 31, u)), .02, 1.0) * 1.0 + V((0, -.034 - .012 * sin(z * 17), 0)) for u in ((0, .5, 1) if s > 0 else (1, .5, 0))] for z in (.72, .82, .93, 1.04, 1.15, 1.24)]
            for i, p in enumerate(g[0]):
                p.z += (-.05, .02, -.02)[i]
            skin(m, 'bone_paper', g, closed=False, thick=.004, smooth=True)
            for z, w, mt in ((.80, .8, 'paint_black'), (.845, .5, 'paint_black'), (.89, .75, 'paint_red'), (.98, .6, 'paint_black')):
                patch(m, mt, lambda u, v: drape(skirt, z + .016 * v, rad(-90 + s * lerp(15, 15 + 14 * w, u if s > 0 else 1 - u)), .02, 1.0) + V((0, -.038 - .012 * sin(z * 17), 0)), 2, 1, .002, 0, hem=0)
    for i in range(6):
        mid = -90 + 30 + i * 60
        r0 = drape(skirt, .82, rad(mid), 0)
        with m.part(f'robe_{i}', r0, 'robe'):
            lower = ((.28, .425, .40, .02), (.55, .375, .35, .02), (.90, .275, .25, .015))
            inner = ((.28, .39, .365, .02), (.55, .345, .32, .02), (.90, .255, .23, .015))
            cape('cloth_black', lower, (.42, .52, .64, .76, .87), mid - 35, mid + 35, 10, lambda v: .07 * (1 - v) + .02, .17, i * 1.7, lining='void', thick=.010)
            cape('cloth_grey' if i % 2 else 'bone_paper', inner, (.36, .50, .66, .84), mid - 26 + 6 * (i % 3), mid + 22 + 5 * (i % 2), 7, lambda v: .05 * (1 - v) + .01, .10, i * 2.3, thick=.005)

    chest = ((1.24, .18, .145, .01), (1.36, .20, .155, .01), (1.52, .245, .175, .015), (1.68, .285, .18, .025), (1.78, .30, .17, .035), (1.86, .235, .15, .035), (1.93, .15, .125, .02))
    with m.part('torso', (0, .01, 1.32), 'hips'):
        opening = lambda v: 6 + 46 * ease((v - .18) / .7)
        cape('cloth_black', chest, (1.23, 1.33, 1.44, 1.56, 1.68, 1.78, 1.86, 1.94), 0, 0, 34, lambda v: .035 * (1 - v) + .008, .03, 2.0, lining='void', wide=opening)
        # Nothing in there but a brass spine and some hoops to hold the shape.
        m.lathe('void', [(.001, 1.26), (.16, 1.262), (.001, 1.27)], (0, .01, 0), sides=12, caps=False)
        for i in range(8):
            z = 1.30 + i * .078
            m.lathe('brass_dark', [(.017, -.028), (.026, -.018), (.026, .014), (.015, .026)], (0, .055 - .03 * sin(i * .45), z), sides=7, caps=False)
        for z, r in ((1.62, .74), (1.71, .72), (1.80, .72)):
            rx, ry, cy = table(chest, z)
            m.tube('brass_dark', [(rx * r * cos(rad(a)), cy + ry * r * sin(rad(a)) + (.0 if a not in (90,) else -.03), z + .02 * sin(rad(a))) for a in (-62, -25, 15, 55, 90, 125, 165, 205, 242)], .0075, sides=5, res=2)
        # Paper facings on the opening, folded back like bands of office.
        for s in (-1, 1):
            g = []
            for j in range(8):
                v = lerp(.06, .97, j / 7)
                z = lerp(1.23, 1.94, v)
                o = opening(v)
                w = 11 + 16 * sin(pi * min(1, v * 1.05)) ** .8
                row = [drape(chest, z, rad(-90 + s * (o - 3 + w * u)), 0) for u in (0, .5, 1)]
                for k_, p in enumerate(row):
                    q = V((p.x, p.y - .02, 0)).normalized()
                    row[k_] = p + q * (.016 + .024 * (k_ == 1) + .006)
                g.append(row if s > 0 else row[::-1])
            skin(m, 'paper', g, closed=False, thick=.006, smooth=True)
        # Mantle over the shoulders, and a stiff cowl standing up behind the lamp.
        mantle = ((1.56, .385, .245, .03), (1.70, .37, .235, .035), (1.80, .325, .205, .04), (1.88, .245, .175, .04), (1.95, .165, .145, .025))
        cape('cloth_black', mantle, (1.60, 1.70, 1.80, 1.88, 1.95), 0, 0, 34, lambda v: .06 * (1 - v) + .008, .085, 4.0, hem=2, wide=lambda v: 46 + 4 * v)
        cowl = ((1.90, .165, .145, .03), (1.97, .175, .165, .045), (2.06, .215, .20, .065), (2.13, .245, .22, .085))
        g = []
        for j, z in enumerate((1.90, 1.95, 2.01, 2.07, 2.12)):
            g.append([])
            for i in range(17):
                a = lerp(-28, 208, i / 16)
                p = drape(cowl, z, rad(a), .012, 1, 9)
                p.z -= (z - 1.90) * .85 * (1 - sin(rad(lerp(0, 180, i / 16)))) ** 1.2
                g[-1].append(p)
        skin(m, 'cloth_black', g, closed=False, thick=.014, lining='cloth_red', smooth=True)
        # Clasp, seal and ribbon.
        with m.at((0, -.172, 1.475)):
            rod(m, 'brass', (-.15, .012, 0), (.15, .012, 0), .010, sides=8)
            for s in (-1, 1):
                m.ball('brass', .019, (s * .155, .012, 0), seg=8, rings=5)
            for s in (-1, 1):
                g = [[V((s * .018 + x + s * .018 * t + .008 * sin(t * 6), -.012 - .024 * sin(pi * t) + .03 * t, -.03 - .43 * t + (.03 * (1 if x * s > 0 else -.4) if t == 1 else 0))) for x in (-.024, .024)] for t in (1, .8, .6, .4, .2, 0)]
                skin(m, 'cloth_red', g, closed=False, thick=.004, smooth=True)
            m.lathe('wax', [(.001, -.02), (.066, -.018), (.074, -.004), (.066, .012), (.052, .016), (.048, .008), (.001, .008)], (0, -.018, 0), rot(x=90), sides=16, caps=False)
            for a in (20, 95, 170, 215, 290, 335):                       # squeezed-out edge
                m.ball('wax', .021, (.066 * cos(rad(a)), -.014, .066 * sin(rad(a))), scale=(1, .55, 1), seg=7, rings=3)
            chevrons(m, 'wax', .056, (0, -.025, .004), depth=.007)
        # Collar the lamp stands in.
        m.lathe('brass', [(.050, 1.90), (.062, 1.905), (.062, 1.93), (.046, 1.945), (.046, 1.965)], (0, -.005, 0), sides=14)

    with m.part('head', (0, -.005, 1.985), 'torso'):
        O = V((0, -.005, 0))
        m.ball('brass_dark', .050, O + V((0, 0, 1.985)), seg=12, rings=8)
        with m.at(O):
            m.lathe('brass', [(.022, 2.015), (.040, 2.03), (.034, 2.045), (.085, 2.062), (.100, 2.075), (.100, 2.09), (.088, 2.098)], sides=20)
            m.lathe('brass', [(.001, 2.310), (.088, 2.302), (.104, 2.308), (.104, 2.325), (.082, 2.345), (.060, 2.372), (.030, 2.385), (.024, 2.405), (.024, 2.44), (.014, 2.455), (.020, 2.475), (.012, 2.495), (.001, 2.503)], sides=20, caps=False)
            for i in range(7):                                             # cage, open at the front
                a = rad(-90 + 45 + i * 45)
                m.tube('brass', [(.090 * cos(a), .090 * sin(a), 2.085), (.100 * cos(a), .100 * sin(a), 2.20), (.092 * cos(a), .092 * sin(a), 2.312)], .006, sides=5, res=2, caps=False)
            for i in range(8):                                             # vents in the cap
                a = 22.5 + i * 45
                m.box('void', (.018, .004, .016), (.0715 * cos(rad(a)), .0715 * sin(rad(a)), 2.357), rot(x=-48, z=a + 90), bevel=0)
            # Blinders over the glass: brow, cheeks and a nose, so what gets out is two slanted eyes.
            def blind(lo, hi, a0=-162, a1=-18):
                def f(u, v):
                    a = rad(lerp(a0, a1, u))
                    x = abs(2 * u - 1)
                    r = .099 + .006 * (1 - x)
                    return V((r * cos(a), r * sin(a), lerp(lo(x), hi(x), v)))
                patch(m, 'brass', f, 12, 1, .008, .002)
            blind(lambda x: 2.212 + .050 * x - .012 * (x < .1), lambda x: 2.304)
            blind(lambda x: 2.082, lambda x: 2.172 + .040 * x * x + .0 * x)
            m.prism('brass', [(-.012, 2.155), (.012, 2.155), (.007, 2.25), (-.007, 2.25)], .016, (0, -.118, 0), bevel=.003)
            for i in range(7):                                             # grille where a mouth would be
                a = rad(-90 + (i - 3) * 9.5)
                m.box('void', (.007, .005, .050 - .007 * abs(i - 3)), (.1045 * cos(a), .1045 * sin(a), 2.117), rot(z=(i - 3) * 9.5), bevel=0)
            # The balance.
            m.tube('brass', [(-.42, 0, 2.415), (-.36, 0, 2.445), (-.20, 0, 2.432), (0, 0, 2.424), (.20, 0, 2.432), (.36, 0, 2.445), (.42, 0, 2.415)], [.008, .012, .015, .021, .015, .012, .008], sides=8, res=3)
            for s in (-1, 1):
                m.ball('brass', .017, (s * .42, 0, 2.415), seg=8, rings=6)
                m.tube('brass_dark', [(s * .03, 0, 2.36), (s * .13, 0, 2.375), (s * .22, 0, 2.425)], .006, sides=5, res=3)
            m.cyl('steel_dark', .030, .046, (0, 0, 2.424), rot(x=90), sides=12, bevel=.004)
            m.box('brass', (.006, .006, .085), (0, -.030, 2.395), bevel=0)       # the needle
    with m.part('lamp', (0, -.005, 2.195), 'head'):
        m.lathe('glow_amber', [(.060, 2.09), (.076, 2.11), (.079, 2.20), (.076, 2.285), (.060, 2.305)], (0, -.005, 0), sides=16)
    for s, n in SIDES:
        T = V((s * .42, -.005, 2.412))
        with m.part(f'scale_{n}', T, 'head'):
            drop, pr = (.335 if s > 0 else .295), .098
            m.ring('brass_dark', .013, .004, T + V((0, 0, -.012)), rot(x=90), sides=10, seg=5)
            m.ball('brass', .011, T + V((0, 0, -.03)), seg=7, rings=5)
            P0 = T + V((0, 0, -drop))
            for i in range(3):
                a = rad(i * 120 + 30)
                rod(m, 'brass_dark', T + V((0, 0, -.03)), P0 + V((pr * .97 * cos(a), pr * .97 * sin(a), .004)), .0035, sides=4, bevel=0)
            m.lathe('brass', [(.001, -.032), (.05, -.026), (.085, -.008), (pr, .004), (pr + .006, .008), (pr - .004, .009), (.08, -.002), (.045, -.018), (.001, -.022)], P0, sides=18, caps=False)
            if s > 0:                                                      # your side of it: a scrap of paper
                m.sheet('paper', .10, .075, P0 + V((0, 0, .004)), rot(z=25, x=6), curl=.012, res=(3, 3), thick=.003)
            else:                                                          # theirs
                m.cyl('brass_dark', .034, .045, P0 + V((-.012, .012, .006)), sides=10)
                m.cyl('brass_dark', .013, .016, P0 + V((-.012, .012, .036)), sides=8)
                m.cyl('wax', .036, .02, P0 + V((.040, -.030, -.002)), rot(x=10, y=-18), sides=9)

    for s, n in SIDES:
        sh, el, wr = V((s * .275, .035, 1.80)), V((s * .345, .01, 1.36)), V((s * .380, -.015, .80))
        with m.part(f'arm_{n}', sh, 'torso'):
            def up(i, j, nn=18):
                t = j / 5
                a = 2 * pi * i / nn
                if j < 0:                                                  # rounded over the shoulder
                    b = rad((0, 28, 58, 86)[-j])
                    return sh + V((.114 * cos(b) * cos(a), .122 * cos(b) * sin(a), .005 + .118 * sin(b)))
                c = sh.lerp(el, .06 + 1.02 * t)
                r = lerp(.112, .165, t ** 1.4) * (1 + (.03 + .07 * t) * sin(5 * a + s) + .03 * sin(8 * a))
                return V((c.x + r * cos(a), c.y + r * 1.08 * sin(a), c.z + (tatter(i, .075) if j == 5 else 0)))
            skin(m, 'cloth_black', [[up(i, j) for i in range(18)] for j in range(5, -4, -1)], thick=.012, lining='void', smooth=True)
            rod(m, 'brass_dark', sh, el, .024, sides=8)
        def sleeve(k0, k1, r0, r1, rag, seed, nn=16, rows=4):
            def f(i, j):
                t = j / rows
                a = 2 * pi * i / nn
                c = el.lerp(wr, lerp(k0, k1, t))
                r = lerp(r0, r1, t) * (1 + .055 * sin(3 * a + seed + 2 * t) + .03 * sin(7 * a + seed))
                return V((c.x + r * cos(a), c.y + r * 1.05 * sin(a), c.z + (tatter(i, rag) if j == rows else 0)))
            return f
        with m.part(f'fore_{n}', el, f'arm_{n}'):
            m.ball('bone_paper', .098, el, seg=12, rings=6)
            rod(m, 'brass_dark', el, wr, .018, .014, sides=8)
            tiers = ((-.02, .46, .094, .106, .05, 1.0), (.36, .76, .094, .116, .06, 2.4), (.66, 1.0, .100, .136, .085, 4.1))
            for q, (k0, k1, r0, r1, rag, sd) in enumerate(tiers):
                f = sleeve(k0, k1, r0, r1, rag, sd)
                skin(m, ('paper', 'bone_paper', 'paper')[q], [[f(i, j) for i in range(16)] for j in range(4, -1, -1)], thick=.005, lining='void' if q == 2 else None, smooth=True)
                # Testimony, mostly struck out.
                for z in range(4):
                    t = .22 + z * .17
                    a0 = R.uniform(-2.6, -1.9)
                    g = sleeve(k0, k1, r0 + .0035, r1 + .0035, 0, sd)
                    span = R.choice((.8, 1.3, 1.7, 2.1))
                    patch(m, 'paint_red' if (q, z) in ((1, 1),) else 'paint_black', lambda u, v: g(((a0 + span * u) % (2 * pi)) / (2 * pi) * 16, (t - .05 * v) * 4), 4, 1, 0, 0)
            m.lathe('wax', [(.001, -.01), (.032, -.008), (.036, .002), (.028, .010), (.001, .008)], el.lerp(wr, .62) + V((s * .02, -.121, 0)), rot(x=90), sides=10, caps=False)
        with m.part(f'hand_{n}', wr, f'fore_{n}'):
            m.ball('brass', .026, wr, seg=9, rings=6)
            pm = wr + V((0, -.004, -.075))
            m.cyl('brass_dark', .020, .035, wr + V((0, 0, -.026)), sides=8)
            m.box('brass', (.022, .072, .070), pm, bevel=.006, taper=(.9, .62))
            for i in range(4):
                y = -.030 + i * .0205
                l = (1.18, 1.34, 1.25, 1.05)[i]
                a = pm + V((0, y - .003, -.034))
                b = a + V((s * .004, (i - 1.5) * .008, -.072 * l))
                c = b + V((-s * .010, (i - 1.5) * .005, -.062 * l))
                d_ = c + V((-s * .030, (i - 1.5) * .002, -.070 * l))
                rod(m, 'brass', a, b, .0068, .0055, sides=6, bevel=0)
                rod(m, 'brass', b, c, .0062, .005, sides=6, bevel=0)
                rod(m, 'steel', c, d_, .0062, .0008, sides=5, bevel=0)
                for p in (a, b):
                    m.ball('brass_dark', .0088, p, seg=6, rings=3)
            a = pm + V((0, -.036, .012))
            b, c = a + V((-s * .012, -.030, -.045)), a + V((-s * .026, -.034, -.105))
            rod(m, 'brass', a, b, .0070, .0055, sides=6, bevel=0)
            rod(m, 'steel', b, c, .0062, .0008, sides=5, bevel=0)
            m.ball('brass_dark', .0088, b, seg=6, rings=4)
    return {'finish': {'ground': False}, 'shots': {
        'low': dict(eye=(1.9, -4.0, .7), aim=(0, 0, 1.38), lens=50),
        'front': dict(eye=(0, -4.6, 1.65), aim=(0, 0, 1.36), lens=50),
        'back': dict(eye=(-2.3, 3.6, 2.2), aim=(0, 0, 1.35), lens=50),
        'head': dict(eye=(.55, -1.7, 1.95), aim=(0, 0, 2.05), lens=52),
        'pose': dict(eye=(1.4, -4.3, .7), aim=(0, -.1, 1.45), lens=42, pose={
            'torso': (-8, 0, 10), 'head': (14, 0, -8), 'arm_l': (-125, 0, 20), 'fore_l': (-32, 0, 0), 'hand_l': (30, 0, 0), 'arm_r': (-38, -28, 0), 'fore_r': (-72, 0, 0), 'hand_r': (-25, 0, 0),
            'robe': (6, 0, 0), 'robe_0': (-22, 0, 0), 'robe_1': (0, 18, 0), 'robe_2': (24, 0, 0), 'robe_3': (26, 0, 0), 'robe_4': (0, -18, 0), 'robe_5': (-20, 0, 0), 'scale_l': (0, 14, 0), 'scale_r': (0, 14, 0)}),
    }}

# ---- 4. Regional Director
def boardroom(m, w, h, loc, r=None, mat='walnut', deep=.03, trim=.024, screws=True):
    """Panelling: a fielded slab in a mitred brass frame, facing -y."""
    with m.at(loc, r):
        m.box(mat, (w - trim, deep, h - trim), bevel=0)
        k = trim * 3.2
        if min(w, h) > .17:
            m.box(mat, (w - k, .014, h - k), (0, -deep / 2 - .004, 0), bevel=.008)
        y0, y1 = -deep / 2 - .009, deep / 2 + .004
        O = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        I = [(x - math.copysign(trim, x), z - math.copysign(trim, z)) for x, z in O]
        vs = [(x, y, z) for y in (y0, y1) for q in (O, I) for x, z in q]
        fs = []
        for i in range(4):
            j_ = (i + 1) % 4
            fs += [(i, j_, j_ + 4, i + 4), (j_, i, i + 8, j_ + 8), (i + 4, j_ + 4, j_ + 12, i + 12), (j_ + 8, i + 8, i + 12, j_ + 12)]
        m.add('brass', vs, fs, bevel=.0035)


def canister(m, r, h, loc, rr=None, sides=8):
    """Catastrophe, tinned."""
    with m.at(loc, rr):
        m.lathe('paint_red', [(r * .8, 0), (r, r * .2), (r, h * .62)], sides=sides, caps=False)
        m.lathe('paint_white', [(r * .98, h * .52), (r * 1.025, h * .53), (r * 1.025, h * .76), (r * .98, h * .77)], sides=sides, caps=False)
        m.lathe('paint_red', [(r * 1.0, h * .62), (r * 1.0, h * .80), (r * .80, h * .88), (r * .45, h * .91)], sides=sides, caps=False)
        m.lathe('brass', [(r * .46, h * .90), (r * .46, h * .98), (.001, h)], sides=7, caps=False)


@enemy
def regional_director(m):
    m.loose = [('cage',), ('pod_l', 'muzzle_pod_l'), ('pod_r', 'muzzle_pod_r')]

    hullrows = ((1.98, .38, .36, .06), (2.12, .56, .47, .06), (2.50, .80, .58, .05), (2.98, .86, .60, .05), (3.14, .74, .52, .06), (3.24, .58, .42, .08))
    CH = 1.52

    def hull(a, z, off=0):
        """A box with its corners cut off."""
        rx, ry, cy = table(hullrows, z)
        c, s_ = cos(a), sin(a)
        k = min(1 / max(abs(c), 1e-6), 1 / max(abs(s_), 1e-6), CH / (abs(c) + abs(s_)))
        return V(((rx + off) * k * c, cy + (ry + off) * k * s_, z))

    def jamb(w, z):
        return math.atan(w / table(hullrows, z)[0])

    def gap(z):
        """Half width of the hole in the chest."""
        return table(((1.9, .30), (2.12, .37), (2.45, .43), (2.80, .43), (3.02, .37), (3.12, .27), (3.24, .14)), z)[0]

    with m.part('hips', (0, .05, 1.66)):
        m.box('steel_dark', (.62, .46, .36), (0, .06, 1.62), bevel=.05, segs=2)
        m.box('gunmetal', (.30, .60, .24), (0, .06, 1.52), bevel=.04)
        m.lathe('steel_dark', [(.30, 1.76), (.36, 1.78), (.36, 1.84), (.30, 1.86)], (0, .06, 0), sides=24)
        gear(m, 'brass_dark', .335, .045, 13, (0, .06, 1.875), spokes=0, tooth=.09)
        m.cyl('gunmetal', .28, .10, (0, .06, 1.89), sides=20)
        m.box('marble_black', (.50, .07, .25), (0, -.205, 1.645), bevel=.012)
        m.box('brass', (.43, .014, .135), (0, -.244, 1.655), bevel=.004)
        m.box('paint_black', (.41, .006, .115), (0, -.250, 1.655), bevel=0)
        words(m, 'brass', 'REGIONAL', .036, (0, -.254, 1.679), depth=.005, spacing=1.1)
        words(m, 'brass', 'DIRECTOR', .034, (0, -.254, 1.631), depth=.005, spacing=1.1)
        for s in (-1, 1):
            m.cyl('gunmetal', .17, .22, (s * .36, .05, 1.60), rot(y=90), sides=18, bevel=.02)
            m.cyl('brass', .185, .035, (s * .335, .05, 1.60), rot(y=90), sides=18, bevel=.008)
            boardroom(m, .20, .24, (s * .20, .30, 1.63), rot(z=180), screws=False)
        m.tube('rubber', [(-.2, .28, 1.50), (-.12, .36, 1.40), (.12, .36, 1.40), (.2, .28, 1.50)], .032, sides=7, res=3)

    with m.part('torso', (0, .05, 1.92), 'hips'):
        # The tub. Open at the front.
        g = []
        cut = math.atan(CH - 1)
        for z in (1.98, 2.12, 2.30, 2.50, 2.74, 2.98, 3.06, 3.14, 3.24):
            b = jamb(gap(z), z)
            g.append([hull(a, z) for a in (-pi / 2 + b, -pi / 2 + max(cut, b + .02), -cut, 0, cut, pi / 2 - cut, pi / 2, pi / 2 + cut, pi - cut, pi, pi + cut, 1.5 * pi - max(cut, b + .02), 1.5 * pi - b)])
        skin(m, 'steel_dark', g, closed=False, thick=.055, lining='gunmetal', bevel=.011, sharp=9)
        m.lathe('gunmetal', [(.27, 1.90), (.34, 1.93), (.38, 2.0), (.30, 2.02)], (0, .06, 0), sides=22)
        m.box('gunmetal', (.74, .70, .05), (0, .05, 2.10), bevel=.01)
        # Ivory arch round the hole, brass bead inside it.
        for s in (-1, 1):
            g, bead = [], []
            for z in (2.13, 2.28, 2.45, 2.80, 2.93, 3.02, 3.08, 3.14, 3.195):
                w = gap(z)
                rx, ry, cy = table(hullrows, z)
                y = lambda x: hull(-pi / 2 + math.atan(x / rx), z, .012).y
                a, b_, c = w - .015, w + .060, w + .125
                row = [V((s * a, y(a) + .03, z)), V((s * a, y(a) - .045, z)), V((s * b_, y(b_) - .055, z)), V((s * c, y(c) - .005, z))]
                g.append(row if s > 0 else row[::-1])
                bead.append(V((s * (w - .02), y(w) - .035, z)))
            skin(m, 'paint_white', g, closed=False, thick=.02, bevel=.006, hem=0)
            m.tube('brass', bead, .017, sides=6, res=1)
        # Panelling, following the tub.
        def clad(a0, a1, z0, z1, mat='walnut', off=.030, nu=4, nv=3):
            A = lambda u: rad(lerp(a0, a1, u))
            patch(m, mat, lambda u, v: hull(A(u), lerp(z0, z1, v), off), nu, nv, .034, .007, hem=0)
            for u0, u1, v0, v1, q, k_ in ((-.02, 1.02, -.035, .035, nu, 1), (-.02, 1.02, .965, 1.035, nu, 1), (-.03, .03, 0, 1, 1, nv), (.97, 1.03, 0, 1, 1, nv)):
                patch(m, 'brass', lambda u, v: hull(A(lerp(u0, u1, u)), lerp(z0, z1, lerp(v0, v1, v)), off + .012), q, k_, .02, 0, hem=0)
        for a0, a1 in ((-60, -31), (211, 240)):                           # chamfers
            clad(a0, a1, 2.22, 2.66, nu=1, nv=2)
            clad(a0, a1, 2.72, 2.96, nu=1, nv=1)
        for a0, a1 in ((-24, 24), (156, 204)):                            # flanks
            clad(a0, a1, 2.18, 2.48, nu=2, nv=1)
        for a0, a1 in ((31, 60), (120, 149)):
            clad(a0, a1, 2.22, 2.94, nu=1, nv=2)
        # Marble: an apron under the pilot, shoulders over the pods' trunnions.
        m.prism('marble_black', [(-.40, -.02), (-.30, -.17), (.30, -.17), (.40, -.02), (.40, .09), (-.40, .09)], .10, (0, -.555, 2.13), bevel=.014)
        m.box('brass', (.70, .03, .026), (0, -.56, 2.205), bevel=.006)
        with m.at((0, -.556, 2.08)):
            chevrons(m, 'brass', .14, depth=.012)
        for s in (-1, 1):
            m.box('marble_black', (.34, .60, .07), (s * .62, .06, 3.03), rot(y=s * 20), bevel=.014)
            m.box('brass', (.36, .62, .018), (s * .61, .06, 2.99), rot(y=s * 20), bevel=.004)
            # What holds the arms on.
            m.cyl('gunmetal', .23, .22, (s * .86, .05, 2.78), rot(y=90), sides=18, bevel=.02)
            m.lathe('brass', [(.20, .0), (.262, .008), (.262, .035), (.225, .045)], (s * .925, .05, 2.78), rot(y=s * 90), sides=18, caps=False)
            for i in range(5):
                a = rad(i * 72 + 18)
                m.cyl('steel_dark', .016, .02, (s * .968, .05 + .243 * cos(a), 2.78 + .243 * sin(a)), rot(y=90), sides=6, bevel=0, smooth=False)
            piston(m, (s * .30, -.33, 1.99), (s * .56, -.40, 2.34), .034, ends=False)
            # Vents and grab rails.
            m.vents('steel_dark', .17, .13, 4, tuple(hull(rad(65), 2.80, .004) if s > 0 else hull(rad(115), 2.80, .004)), rot(z=180), depth=.02)
        # A chair to sit in: buttoned leather.
        def seat(u, v):
            a = rad(lerp(200, 340, u))
            z = lerp(2.14, 3.12, v)
            puff = abs(sin(u * pi * 5)) ** .5 * abs(sin(v * pi * 6)) ** .5
            return V((-.40 * cos(a) * (1 - .25 * max(0, v - .7) / .3), .12 - .34 * sin(a) - .02 - .045 * puff - .05, z))
        skin(m, 'leather_red', [[seat(1 - i / 15, j / 18) for i in range(16)] for j in range(19)], closed=False, smooth=True)
        for j in range(2, 6):
            for i in range(1, 5):
                p = seat(i / 5, j / 6)
                m.ball('brass', .014, p + V((0, -.004, 0)), seg=6, rings=2)
        for s in (-1, 1):                                                 # lit like a portrait
            m.tube('glow_amber', [(s * (gap(z) - .015), -.42, z) for z in (2.22, 2.45, 2.80, 3.0)], .013, sides=6, res=2)
        # Looms running from the sleeves into the walls.
        for s in (-1, 1):
            m.lathe('brass', [(.060, -.05), (.075, -.045), (.075, .02), (.058, .03)], (s * .40, -.16, 2.44), rot(y=s * 90), sides=14)
        # Power unit mount and stacks.
        m.box('gunmetal', (.60, .10, .86), (0, .61, 2.58), bevel=.025)
        for z in (2.17, 3.0):
            m.box('brass_dark', (.52, .20, .07), (0, .72, z), bevel=.014)
        for i, (x, h, r) in enumerate(((.38, .62, .062), (.52, .46, .052), (-.38, .62, .062), (-.52, .46, .052))):
            m.lathe('brass_dark', [(r * 1.2, 0), (r, .08), (r, h - .10), (r * 1.18, h - .06), (r * .95, h)], (x, .50, 2.98), sides=11, caps=False)
            m.cyl('void', r * .95, .01, (x, .50, 2.98 + h - .012), sides=14, bevel=0)
            m.box('void', (r * 1.1, .03, .055), (x, .50 + r * .82, 3.10), bevel=0)
        for s in (-1, 1):
            m.tube('rubber', [(s * .24, .66, 2.24), (s * .44, .72, 2.20), (s * .56, .60, 2.34), (s * .56, .56, 2.50)], .032, sides=7, res=3)
        # Trunnions the pods tilt on.
        for s in (-1, 1):
            for x in (.58, 1.04):
                m.prism('gunmetal', [(-.13, 0), (.13, 0), (.06, .20), (-.06, .20)], .045, (s * x + .0225, .08, 3.02), rot(z=90), bevel=.01)
            m.box('gunmetal', (.50, .24, .06), (s * .81, .08, 3.02), bevel=.012)

    with m.part('core', (0, .82, 2.585), 'torso'):
        O = (0, .82, 0)
        for i in range(5):
            m.cyl('glow_red', .150, .10, (0, .82, 2.335 + i * .125), sides=16, bevel=0)
        for i in range(6):
            m.lathe('brass', [(.13, -.022), (.180, 0), (.13, .022)], (0, .82, 2.2725 + i * .125), sides=14, caps=False)
        for z, f in ((2.235, 1), (2.935, -1)):
            m.lathe('steel_dark', [(.12, -.05), (.19, -.04), (.19, .02), (.15, .04)][::1], (0, .82, z), None if f > 0 else rot(x=180), sides=18)
        for i in range(5):
            a = rad(-20 + i * 55)
            rod(m, 'gunmetal', (.195 * cos(a), .82 + .195 * sin(a), 2.22), (.195 * cos(a), .82 + .195 * sin(a), 2.95), .014, sides=7, bevel=0)
        m.box('paint_red', (.16, .02, .06), (0, 1.005, 2.235), bevel=.004)

    with m.part('head', (0, .0, 3.24), 'torso'):
        # The company mark, worn as a crown: three roofs, stacked, over two lamps.
        m.cyl('gunmetal', .17, .16, (0, .02, 3.25), sides=12, bevel=0)
        m.box('gunmetal', (.46, .36, .13), (0, -.06, 3.315), bevel=.03)
        for s in (-1, 1):
            m.lathe('brass', [(.075, 0), (.085, -.01), (.085, -.06), (.066, -.075), (.060, -.05)], (s * .125, -.235, 3.315), rot(x=-90 + 180), sides=14, caps=False)
            m.ball('glow_amber', .062, (s * .125, -.262, 3.315), scale=(1, .5, 1), seg=12, rings=4)
            m.box('steel_dark', (.17, .06, .03), (s * .125, -.29, 3.375), rot(y=s * 14, x=-10), bevel=.006)
        m.box('steel_dark', (.05, .05, .11), (0, -.25, 3.30), bevel=.008)
        for i in range(3):
            w, z, d, y = .46 - .035 * i, 3.545 + .135 * i, .46 - .05 * i, -.34 + .03 * i
            dz, t = .20, .092
            m.prism('marble_black', [(-w, -dz), (-w, -dz - t), (0, -t), (w, -dz - t), (w, -dz), (0, 0)], d, (0, y, z), bevel=.010)
            m.prism('brass', [(-w - .012, -dz + .004), (-w - .012, -dz - .026), (0, -.026), (w + .012, -dz - .026), (w + .012, -dz + .004), (0, .008)], .03, (0, y - .014, z), bevel=.003)
            m.prism('brass', [(-w - .012, -dz + .004), (-w - .012, -dz - .026), (0, -.026), (w + .012, -dz - .026), (w + .012, -dz + .004), (0, .008)], .03, (0, y + d - .016, z), bevel=.003)
        m.box('gunmetal', (.10, .22, .42), (0, -.12, 3.56), bevel=.02)

    with m.part('pilot', (0, .02, 2.20), 'torso'):
        def suit(z, a, off=0):
            rx, ry, cy = table(((2.14, .165, .12, .0), (2.25, .165, .125, -.01), (2.45, .195, .135, -.035), (2.60, .225, .13, -.045), (2.68, .20, .115, -.05), (2.735, .09, .08, -.055)), z)
            f = 1 + .02 * sin(6 * a + z * 25)
            return V(((rx + off) * f * cos(a), cy + (ry + off) * f * sin(a), z))
        skin(m, 'cloth_grey', [[suit(z, 2 * pi * i / 20) for i in range(20)] for z in (2.14, 2.25, 2.35, 2.45, 2.53, 2.60, 2.65, 2.69, 2.735)], caps=True, smooth=True)
        g = lambda w0, w1, z0, z1, off, mat, nv=5: patch(m, mat, lambda u, v: suit(lerp(z0, z1, v), rad(-90) + lerp(w0(v), w1(v), u), off), 2, nv, .006, 0, hem=0)
        g(lambda v: -.62 * v ** .8, lambda v: .62 * v ** .8, 2.36, 2.72, .004, 'cloth_white')
        for s in (-1, 1):
            f0, f1 = (lambda v: .62 * v ** .8 - .05), (lambda v: .62 * v ** .8 + .42 * sin(pi * min(1, .12 + v * .8)))
            g(f0 if s > 0 else (lambda v: -f1(v)), f1 if s > 0 else (lambda v: -f0(v)), 2.34, 2.72, .018, 'cloth_grey')
        for i in range(2):
            m.ball('brass', .011, suit(2.31 - i * .07, rad(-90), .004), seg=7, rings=4)
        with m.at((0, -.0, 0)):                                            # the tie
            m.box('cloth_red', (.040, .03, .04), suit(2.70, rad(-90), .020), rot(x=-28), bevel=.007, taper=(1.35, 1))
            tie = [suit(z, rad(-90), o) for z, o in ((2.40, .035), (2.44, .034), (2.52, .032), (2.60, .030), (2.685, .024))]
            skin(m, 'cloth_red', [[p + V((x, 0, 0)) for x in (-w, 0, w)] for p, w in zip(tie, (.004, .038, .034, .027, .017))], closed=False, thick=.010, smooth=True)
        m.box('paper', (.055, .006, .03), suit(2.56, rad(-52), .022), rot(z=36), bevel=0)
        # Arms, wired in.
        for s in (-1, 1):
            a, b, c = V((s * .205, -.045, 2.625)), V((s * .275, -.12, 2.42)), V((s * .345, -.16, 2.44))
            m.tube('cloth_grey', [a + V((-s * .06, 0, .02)), a, a.lerp(b, .55) + V((s * .02, 0, 0)), b, b.lerp(c, .6)], [.062, .070, .060, .056, .052], sides=9, res=2)
            m.cyl('cloth_white', .046, .03, b.lerp(c, .75), along(b, c), sides=10)
            for k_, (dy, dz) in enumerate(((0, .008), (.026, .018), (-.026, .012), (.004, -.026))):
                e = b.lerp(c, .8) + V((0, dy, dz))
                m.tube('paint_red' if k_ == 0 else 'rubber', [e, e + V((s * .04, dy * .8, dz * .8 - .012)), V((s * .42, -.16 + dy, 2.44 + dz))], .010, sides=5, res=2)
            m.cyl('steel_dark', .026, .05, a + V((s * .02, -.03, .035)), rot(x=60), sides=8)
        m.lathe('gunmetal', [(.16, 2.13), (.215, 2.14), (.215, 2.19), (.185, 2.215)], (0, -.0, 0), sides=18)
        for i in range(6):
            a = rad(i * 60)
            m.tube('rubber', [(.19 * cos(a), .15 * sin(a), 2.19), (.24 * cos(a), .19 * sin(a), 2.24), (.27 * cos(a), .2 * sin(a), 2.13)], .014, sides=5, res=1)
        # Head: papered over, strapped to the horn.
        m.cyl('bone_paper', .055, .10, (0, -.065, 2.76), rot(x=8), sides=12, bevel=0)
        m.lathe('cloth_white', [(.066, 2.705), (.072, 2.72), (.062, 2.755)], (0, -.06, 0), sides=12, caps=False)
        m.ball('bone_paper', .108, (0, -.095, 2.875), scale=(.88, 1.05, 1.18), seg=14, rings=8)
        m.ring('leather', .104, .010, (0, -.10, 2.865), rot(x=6), sides=18, seg=5)
        m.ring('leather', .118, .010, (0, -.10, 2.875), rot(x=90 - 0, z=90), sides=18, seg=5)
        for s in (-1, 1):
            m.cyl('brass', .030, .022, (s * .098, -.085, 2.862), rot(y=90), sides=10)
            m.cyl('void', .022, .012, (s * .040, -.196, 2.905), rot(x=90, z=s * 16), sides=9, bevel=0)
            m.ring('brass', .024, .006, (s * .040, -.199, 2.905), rot(x=90, z=s * 16), sides=10, seg=5)
        with m.at((0, -.175, 2.845), rot(x=90 + 5)):
            m.lathe('brass', [(.060, 0), (.050, .03), (.032, .07), (.028, .16), (.036, .28), (.055, .39), (.088, .47), (.134, .525), (.168, .545), (.173, .553), (.165, .555)], sides=20, caps=False)
            m.lathe('brass_dark', [(.165, .555), (.129, .533), (.083, .478), (.049, .395), (.030, .29), (.001, .26)], sides=20, caps=False)
            for z in (.075, .165):
                m.ring('brass_dark', .034, .007, (0, 0, z), sides=12, seg=5)
            for i in range(6):                                             # seams of the bell
                a = rad(i * 60)
                m.tube('brass_dark', [(.038 * cos(a), .038 * sin(a), .28), (.057 * cos(a), .057 * sin(a), .39), (.090 * cos(a), .090 * sin(a), .468), (.169 * cos(a), .169 * sin(a), .543)], .004, sides=4, res=1)

    with m.part('cage', (0, -.55, 2.62), 'torso'):
        HZ = 2.80                                                          # the horn speaks through a ring
        by = lambda x, z: -.60 - .20 * (1 - (x / .46) ** 2) ** .5 * max(0, sin(pi * min(1, max(0, (z - 2.10) / 1.12)))) ** .6 if abs(x) < .46 else -.60
        for x in (-.30, .30):
            m.tube('steel_dark', [(x * (1 - .28 * ease((z - 2.95) / .2)), by(x, z), z) for z in (2.17, 2.4, 2.65, 2.9, 3.05)], .019, sides=7, res=2)
        for z0, z1 in ((2.17, HZ - .20), (HZ + .20, 3.10)):
            m.tube('steel_dark', [(0, by(0, z), z) for z in (z0, (z0 + z1) / 2, z1)], .019, sides=7, res=2)
        m.ring('brass', .200, .020, (0, by(0, HZ), HZ), rot(x=90), sides=24, seg=6)
        for z in (2.32,):
            m.tube('brass_dark', [(x, by(x, z) - .012, z) for x in (-.47, -.36, -.18, 0, .18, .36, .47)], .017, sides=6, res=2)
        for s in (-1, 1):
            for a, z in ((0, HZ), (-38, 2.56), (38, 3.0)):
                p = V((s * .200 * cos(rad(a)), by(0, HZ), HZ + .200 * sin(rad(a))))
                m.tube('brass_dark', [p, V((s * .36, by(.36, z) - .008, z)), V((s * (gap(z) + .05), -.60, z))], .016, sides=6, res=2)
            for z in (2.32, 2.56, HZ, 3.0):                                # clamps on the arch
                m.box('gunmetal', (.075, .06, .075), (s * (gap(z) + .055), -.60, z), bevel=.010)
                m.cyl('brass', .021, .020, (s * (gap(z) + .055), -.635, z), rot(x=90), sides=6, bevel=0, smooth=False)
        m.box('gunmetal', (.84, .075, .06), (0, -.60, 2.165), bevel=.012)
        m.prism('gunmetal', [(-.36, -.03), (.36, -.03), (.20, .07), (-.20, .07)], .07, (0, -.625, 3.085), bevel=.012)
        for i in range(5):
            m.cyl('brass', .018, .018, ((i - 2) * .18, -.642, 2.165), rot(x=90), sides=6, bevel=0, smooth=False)

    for s, n in SIDES:
        T = V((s * .81, .08, 3.16))
        with m.part(f'pod_{n}', T, 'torso'):
            m.cyl('steel_dark', .062, .56, T, rot(y=90), sides=14, bevel=.01)
            for x in (-1, 1):
                m.cyl('brass', .048, .02, T + V((x * .285, 0, 0)), rot(y=90), sides=12)
            C = T + V((0, 0, .17))
            m.box('steel_dark', (.40, .54, .25), C, bevel=.018)
            m.box('perforated', (.33, .012, .18), C + V((0, -.273, 0)), bevel=0)
            for z in (-1, 1):
                m.box('brass', (.385, .03, .024), C + V((0, -.272, z * .098)), bevel=.005)
            for x in (-1, 1):
                m.box('brass', (.024, .03, .22), C + V((x * .180, -.272, 0)), bevel=.005)
            boardroom(m, .46, .20, C + V((s * .205, 0, 0)), rot(z=s * 90), screws=False)
            m.box('marble_black', (.43, .57, .035), C + V((0, 0, .135)), bevel=.010)
            for i in range(2):
                for j in range(3):
                    canister(m, .084, .44, C + V(((i - .5) * .185, (j - 1) * .180, .115)))
            for z in (.215, .305):                                          # the rack that stops them walking off
                for x in (-1, 1):
                    m.box('steel_dark', (.016, .56, .030), C + V((x * .198, 0, z)), bevel=.004)
                    m.box('steel_dark', (.40, .016, .030), C + V((0, x * .282, z)), bevel=.004)
            for x in (-1, 1):
                for y in (-1, 1):
                    m.box('steel_dark', (.03, .03, .22), C + V((x * .196, y * .278, .215)), bevel=.004)
        with m.part(f'muzzle_pod_{n}', T + V((0, 0, .76)), f'pod_{n}'):
            pass

    for s, n in SIDES:
        sh, el = V((s * 1.12, .05, 2.78)), V((s * 1.19, .05, 2.04))
        with m.part(f'arm_{n}', sh, 'torso'):
            m.ball('gunmetal', .215, sh, seg=14, rings=7)
            m.cyl('steel_dark', .12, .20, sh + V((s * .06, 0, 0)), rot(y=90), sides=16)
            m.cyl('brass', .10, .03, sh + V((s * .185, 0, 0)), rot(y=90), sides=16, bevel=.008)
            # Slab over the shoulder.
            with m.at(sh + V((s * .13, 0, .10)), rot(y=s * 24)):
                m.box('marble_black', (.09, .52, .44), (s * .06, 0, -.04), bevel=.016)
                m.box('brass', (.10, .54, .024), (s * .06, 0, .165), bevel=.005)
                m.box('brass', (.10, .54, .024), (s * .06, 0, -.245), bevel=.005)
                m.box('marble_black', (.26, .50, .07), (-s * .07, 0, .21), bevel=.014)
                for y in (-1, 1):
                    for z in (-.20, .12):
                        m.cyl('brass', .018, .016, (s * .108, y * .21, z), rot(y=90), sides=6, bevel=0, smooth=False)
            # Upper arm: a box beam between two rams.
            c = sh.lerp(el, .55)
            m.box('steel_dark', (.20, .24, .52), c, rot(y=-s * 5), bevel=.022)
            boardroom(m, .24, .40, c + V((0, -.135, 0)), rot(y=-s * 5))
            boardroom(m, .25, .38, c + V((s * .115, 0, 0)), rot(z=s * 90))
            piston(m, sh + V((s * .02, .19, -.02)), el + V((0, .15, .02)), .042)
            hub(m, .135, .36, el, sides=14, bolts=4)
        with m.part(f'fore_{n}', el, f'arm_{n}'):
            m.cyl('gunmetal', .155, .22, el, rot(y=90), sides=18, bevel=.02)
            X = el.x
            if s > 0:                                                      # the gavel
                m.lathe('gunmetal', [(.10, 1.98), (.14, 1.96), (.15, 1.86), (.12, 1.82)][::-1], (X, .05, 0), sides=18)
                m.lathe('brass', [(.12, 1.76), (.15, 1.77), (.15, 1.81), (.12, 1.825)], (X, .05, 0), sides=18, caps=False)
                m.lathe('walnut', [(.12, 1.42), (.085, 1.50), (.075, 1.58), (.095, 1.66), (.115, 1.71), (.105, 1.77)], (X, .05, 0), sides=18, caps=False)
                for x in (-1, 1):
                    piston(m, (X + x * .11, .05 - x * .09, 1.88), (X + x * .135, .05 - x * .13, 1.38), .030, ends=False)
                with m.at((X, .05, 1.12), rot(x=90)):
                    m.lathe('walnut', [(.255, -.36), (.305, -.33), (.305, -.27), (.275, -.24), (.262, -.13), (.285, -.10), (.315, -.05), (.315, .05), (.285, .10), (.262, .13), (.275, .24), (.305, .27), (.305, .33), (.255, .36)], sides=22)
                    for z in (-.255, -.115, .115, .255):
                        m.lathe('brass', [(.268, z - .024), (.306, z), (.268, z + .024)], sides=22, caps=False)
                    for f in (-1, 1):
                        with m.at((0, 0, 0), rot(x=0 if f > 0 else 180)):
                            m.lathe('gunmetal', [(.27, .34), (.335, .355), (.345, .37), (.345, .43), (.33, .445), (.28, .445)], sides=22, caps=False)
                            m.lathe('marble_black', [(.285, .43), (.285, .462), (.27, .475), (.001, .475)], sides=22, caps=False)
                            for i in range(6):
                                a = rad(i * 60)
                                m.cyl('brass', .017, .02, (.312 * cos(a), .312 * sin(a), .449), sides=6, bevel=0, smooth=False)
                with m.at((X, .05 - .475, 1.13)):
                    chevrons(m, 'brass', .27, depth=.012)
                with m.at((X, .05 + .475, 1.13), rot(z=180)):
                    chevrons(m, 'brass', .27, depth=.012)
                m.lathe('gunmetal', [(.13, 1.40), (.17, 1.41), (.17, 1.46), (.12, 1.48)], (X, .05, 0), sides=18)
            else:                                                          # the mortar
                m.box('steel_dark', (.26, .30, .30), (X, .05, 1.82), bevel=.03)
                boardroom(m, .20, .22, (X, .05 - .165, 1.82))
                m.box('walnut', (.16, .34, .30), (X - .20, .06, 1.72), bevel=.014)
                for z in (1.60, 1.84):
                    m.box('brass', (.175, .355, .022), (X - .20, .06, z), bevel=.004)
                m.lathe('marble_black', [(.30, 1.52), (.315, 1.535), (.315, 1.60), (.30, 1.615)], (X, .05, 0), sides=24)
                m.lathe('brass', [(.25, 1.615), (.285, 1.62), (.285, 1.645), (.18, 1.68)], (X, .05, 0), sides=24, caps=False)
                m.cyl('gunmetal', .055, .64, (X, .05, 1.22), sides=12, bevel=.01)
                for i in range(3):
                    a = rad(i * 120 - 90)
                    cx, cy = X + .172 * cos(a), .05 + .172 * sin(a)
                    m.lathe('gunmetal', [(.125, 1.53), (.125, 1.02), (.148, 1.00), (.148, .93), (.135, .91), (.112, .91), (.108, 1.10), (.001, 1.10)][::-1], (cx, cy, 0), sides=14, caps=False)
                    for z in (1.42, 1.15):
                        m.lathe('brass', [(.122, z - .02), (.138, z), (.122, z + .02)], (cx, cy, 0), sides=14, caps=False)
                    m.lathe('brass', [(.140, .92), (.160, .945), (.140, .97)], (cx, cy, 0), sides=14, caps=False)
                    canister(m, .095, .30, (cx, cy, 1.24), rot(x=180))
                    b = a + pi / 3
                    rod(m, 'steel_dark', (X + .20 * cos(b), .05 + .20 * sin(b), 1.54), (X + .20 * cos(b), .05 + .20 * sin(b), 1.02), .020, sides=6, bevel=0)
                m.lathe('steel_dark', [(.27, 1.26), (.30, 1.265), (.30, 1.305), (.27, 1.31)], (X, .05, 0), sides=24, caps=False)
                m.tube('rubber', [(X - .10, .22, 1.88), (X - .06, .36, 1.78), (X, .37, 1.62), (X, .33, 1.44)], .03, sides=7, res=3)
        if s < 0:
            with m.part('muzzle_r', (X, .05, .90), 'fore_r'):
                pass

    for s, n in SIDES:
        h, k, a_ = V((s * .50, .05, 1.60)), V((s * .56, .05, .98)), V((s * .58, .07, .38))
        with m.part(f'leg_{n}', h, 'hips'):
            m.ball('gunmetal', .20, h, seg=14, rings=7)
            m.cyl('brass', .12, .05, h + V((s * .19, 0, 0)), rot(y=90), sides=16, bevel=.01)
            c = h.lerp(k, .52)
            m.box('steel_dark', (.25, .28, .42), c, rot(y=-s * 5), bevel=.025)
            boardroom(m, .32, .38, c + V((0, -.16, .02)), rot(y=-s * 5), deep=.045)
            boardroom(m, .24, .30, c + V((s * .14, 0, 0)), rot(z=s * 90), screws=False)
            for x in (-1, 1):
                piston(m, h + V((x * .08, .17, .02)), k + V((x * .09, .14, .02)), .036)
            hub(m, .155, .40, k, sides=14, bolts=4)
        with m.part(f'shin_{n}', k, f'leg_{n}'):
            m.cyl('gunmetal', .172, .25, k, rot(y=90), sides=18, bevel=.02)
            with m.at(k + V((0, -.175, .01)), rot(x=-4)):                 # knee: a slab of the boardroom table
                m.prism('marble_black', [(-.10, -.17), (.10, -.17), (.15, .02), (.11, .15), (-.11, .15), (-.15, .02)], .07, (0, -.035, 0), bevel=.014)
                m.cyl('brass', .035, .02, (0, -.04, 0), rot(x=90), sides=6, bevel=.005, smooth=False)
            c = k.lerp(a_, .5)
            m.box('steel_dark', (.24, .30, .40), c + V((0, .01, -.02)), rot(y=-s * 2), bevel=.03, taper=(1.12, 1.1))
            boardroom(m, .34, .34, c + V((0, -.180, -.045)), rot(x=3), deep=.045)
            for x in (-1, 1):
                boardroom(m, .24, .28, c + V((x * .140, .0, -.02)), rot(z=x * 90), screws=False)
                piston(m, k + V((x * .08, .16, -.02)), a_ + V((x * .10, .19, -.04)), .034)
            bellows(m, 'rubber', .135, .16, 3, a_ + V((0, 0, .08)), sides=14)
        with m.part(f'foot_{n}', a_, f'shin_{n}'):
            X = a_.x
            m.ball('gunmetal', .145, a_, seg=12, rings=6)
            m.box('rubber', (.60, 1.02, .075), (X, -.14, .0375), bevel=.015)
            for i in range(6):
                m.box('rubber', (.625, .075, .045), (X, -.58 + i * .175, .024), bevel=0)
            m.box('steel_dark', (.56, .96, .09), (X, -.14, .115), bevel=.018)
            m.prism('gunmetal', [(-.48, 0), (.30, 0), (.30, .13), (.16, .24), (-.12, .24), (-.34, .10), (-.48, .07)], .42, (X - .21, -.10, .15), rot(z=90), bevel=.02) if False else None
            m.box('gunmetal', (.42, .50, .17), (X, .06, .235), bevel=.03, taper=(.80, .72))
            # Toe cap: marble, brass, three steps. An expensive shoe.
            for i, (y0, y1, z0, w) in enumerate(((-.64, -.36, .155, .57), (-.40, -.20, .205, .53), (-.24, -.08, .260, .46))):
                m.prism('marble_black', [(-w / 2, 0), (w / 2, 0), (w / 2, .055), (w / 2 - .06, .095), (-w / 2 + .06, .095), (-w / 2, .055)], y1 - y0, (X, y0, z0 - .02), bevel=.012)
                m.box('brass', (w - .10, .020, .022), (X, y0 - .004, z0 + .035), bevel=0)
            for i in range(6):
                m.cyl('brass', .012, .01, (X - .20 + i * .08, -.50, .235), sides=6, bevel=0, smooth=False)
            m.box('brass_dark', (.44, .035, .10), (X, .345, .20), bevel=.008)
            m.box('gunmetal', (.36, .14, .15), (X, .30, .22), bevel=.02)
            for x in (-1, 1):
                m.cyl('brass', .075, .05, a_ + V((x * .155, 0, 0)), rot(y=90), sides=14, bevel=.01)
                m.prism('gunmetal', [(-.13, -.22), (.13, -.22), (.07, .05), (-.07, .05)], .05, (X + x * .155 + .025, a_.y, a_.z), rot(z=90), bevel=.01)
                m.box('steel', (.02, .50, .03), (X + x * .285, -.12, .17), bevel=.005)
    return {'finish': {}, 'shots': {
        'low': dict(eye=(3.4, -6.6, .9), aim=(0, 0, 1.95), lens=48),
        'front': dict(eye=(0, -7.6, 1.65), aim=(0, 0, 1.95), lens=48),
        'back': dict(eye=(-3.6, 5.8, 3.2), aim=(0, 0, 2.0), lens=48),
        'head': dict(eye=(.9, -3.4, 2.6), aim=(0, -.2, 2.75), lens=62),
        'pose': dict(eye=(2.4, -6.8, .7), aim=(.1, -.3, 2.2), lens=38, pose={
            'torso': (8, 0, -14), 'head': (-6, 0, 10), 'arm_l': (-155, 0, 12), 'fore_l': (-28, 0, 0), 'arm_r': (-55, -14, 0), 'fore_r': (-30, 0, 0), 'pod_l': (28, 0, 0), 'pod_r': (28, 0, 0),
            'leg_l': (-48, 0, 0), 'shin_l': (62, 0, 0), 'foot_l': (-14, 0, 0), 'leg_r': (20, 0, 0), 'shin_r': (18, 0, 0), 'foot_r': (-38, 0, 0)}),
    }}


# ---- 5. The Uninsurable
def band(m, mat, r0, r1, z0, z1, loc=(0, 0, 0), r=None, sides=48, ch=.012, **k):
    """Flat ring, axis z, chamfered on the side that shows."""
    m.lathe(mat, [(r0, z0), (r1, z0), (r1, z1 - ch), (r1 - ch, z1), (r0 + ch, z1), (r0, z1 - ch), (r0, z0)] if ch else [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)], loc, r, sides, caps=False, smooth=False, **k)


def pipe(m, x, y, z, h, r, mat='steel', sides=12, foot=.55, mouth=True):
    """Organ pipe standing at z, h tall."""
    with m.at((x, y, z)):
        m.lathe(mat, [(r * .30, 0), (r * .97, foot), (r, foot + .02), (r, h - .05), (r * 1.08, h - .02), (r * .92, h)], sides=sides, caps=False)
        m.cyl('void', r * .93, .01, (0, 0, h - .03), sides=sides, bevel=0)
        if mouth:
            m.box('void', (r * 1.15, r * .5, r * .55), (0, -r * .78, foot + r * .5), bevel=0)
            m.prism('brass', [(-r * .62, 0), (r * .62, 0), (0, r * 1.9)], .03, (0, -r * 1.05, foot + r * .75), bevel=0)
            m.box('brass', (r * 1.35, r * .3, r * .22), (0, -r * .94, foot + r * .12), bevel=0)


def spill(m, a, b, drips, tris, r=.07, step=.045, seed=1, long=(.2, .9), lie=(0, -1, 0)):
    """Wax that has run over an edge from a to b, and down it."""
    a, b = V(a), V(b)
    R = np.random.default_rng(seed)
    runs = []
    for i in range(drips):
        t = (i + R.uniform(.15, .85)) / drips
        l = R.uniform(*long) * (1 if R.random() > .25 else .45)
        w = r * R.uniform(.55, .95)
        p = a.lerp(b, t) + V(lie) * r * .5
        runs.append((p, p + V((R.uniform(-.03, .03), 0, -l)), w))

    def f(P):
        d = cap(P, a, b, r)
        for p, q, w in runs:
            d = smin(d, cap(P, p, q, w, w * .72), r * .9)
            d = smin(d, ell(P, q, (w * 1.05, w * 1.0, w * 1.35)), .03)
        return d + r * .28 * nz(P, (5, 5, 2), seed) + r * .12 * nz(P, (13, 13, 5), seed)
    lo = [min(a[i], b[i]) - r * 2.4 for i in range(3)]
    hi = [max(a[i], b[i]) + r * 2.4 for i in range(3)]
    lo[2] -= long[1]
    blob(m, 'wax', f, lo, hi, step, tris, uv='box')


@enemy
def uninsurable(m):
    R = m.rng
    CY, RG = 1.30, 1.62                                                    # the cage: axis and radius of its doors
    HC = V((0, CY - .05, 4.05))                                            # the heart
    CR = V((0, -.06, 8.42))                                                # the crown
    face = rot(x=90)                                                       # lathe axis towards the player
    m.loose = [('gate_0',), ('gate_1',), ('gate_2',), ('ring_0',), ('ring_1',), ('ring_2',), ('roll_l',), ('roll_r',), ('core',)] + \
              [(f'arm_{i}', f'fore_{i}', f'pen_{i}') for i in range(4)]
    on = lambda a, z, r: V((r * cos(a), CY + r * sin(a), z))

    with m.part('base', (0, 0, 0)):
        # ---- steps
        for i, (x, y, z0, z1) in enumerate(((4.45, -.42, 0, .20), (4.20, -.18, .20, .40), (3.95, .06, .40, .62))):
            m.box('marble_black', (x * 2, 3.0 - y, z1 - z0), (0, (3.0 + y) / 2, (z0 + z1) / 2), bevel=.025)
            m.box('brass', (x * 2 + .02, .05, .035), (0, y - .005, z1 - .035), bevel=.008)
        # ---- casework either side: an organ built by people who panel boardrooms
        for s in (-1, 1):
            m.box('walnut', (2.30, 2.2, 1.95), (s * 2.95, 1.55, 1.60), bevel=.03)
            for i in range(2):
                boardroom(m, 1.02, .62, (s * (2.42 + i * 1.08), .43, 1.02), deep=.06, trim=.055, screws=False)
            m.box('void', (1.75, .10, .20), (s * 3.0, .44, 2.12), bevel=0)            # where the paper goes in
            for z in (1.99, 2.25):
                m.box('brass', (1.86, .10, .05), (s * 3.0, .41, z), bevel=.012)
            m.box('marble_black', (2.55, 2.45, .13), (s * 2.98, 1.48, 2.62), bevel=.03)
            m.box('brass', (2.50, 2.38, .05), (s * 2.98, 1.48, 2.525), bevel=.01)
            m.box('walnut', (.22, .30, 1.95), (s * 1.92, .48, 1.60), bevel=.03)
            m.box('walnut', (.18, .30, 1.95), (s * 4.06, .48, 1.60), bevel=.03)
            for x in (1.92, 4.06):
                m.box('brass', (.16, .04, .30), (s * x, .325, 2.32), bevel=.012)
                with m.at((s * x, .305, 2.34)):
                    chevrons(m, 'brass_dark', .11, depth=.012)
            # ---- the pipes
            tops = (6.9, 7.5, 8.2, 9.0, 9.75, 9.2, 8.5)
            for i, h in enumerate(tops):
                x = 2.02 + i * .345
                rr = (.125, .135, .145, .158, .168, .155, .14)[i]
                pipe(m, s * x, .72 - .10 * sin(pi * i / 6), 2.68, h - 2.68, rr, 'steel' if i != 4 else 'brass', 10, .75 + .12 * i % .4)
            for i in range(6):
                pipe(m, s * (2.18 + i * .345), 1.18, 2.68, (7.6, 8.4, 9.3, 10.1, 9.7, 8.9)[i] - 2.68, .15, 'steel_dark', 7, .6, mouth=False)
            for z, y, d in ((4.55, .60, .07), (6.35, .60, .06)):                       # rails that hold them
                m.box('walnut', (2.50, .10, .20), (s * 3.05, y - .16, z), bevel=.02)
                m.box('brass', (2.52, .11, .035), (s * 3.05, y - .165, z + .11), bevel=.008)
                m.box('brass', (2.52, .11, .035), (s * 3.05, y - .165, z - .11), bevel=.008)
            # Side towers.
            for z0, z1, w in ((2.68, 5.0, .34), (5.0, 6.9, .28)):
                m.box('walnut', (w, .55, z1 - z0), (s * 4.32, .85, (z0 + z1) / 2), bevel=.03)
                boardroom(m, w * .8, (z1 - z0) * .82, (s * 4.32, .56, (z0 + z1) / 2), deep=.04, trim=.04, screws=False)
                m.box('marble_black', (w + .14, .68, .10), (s * 4.32, .85, z1), bevel=.02)
                m.box('brass', (w + .10, .64, .04), (s * 4.32, .85, z1 - .07), bevel=.008)
            m.lathe('brass', [(.10, 6.95), (.13, 7.0), (.06, 7.1), (.05, 7.35), (.09, 7.45), (.06, 7.58), (.015, 7.95), (.001, 8.1)], (s * 4.32, .85, 0), sides=10, caps=False)
        for i in range(9):                                                           # behind the crown
            x = (i - 4) * .40
            pipe(m, x, 1.55 + .05 * abs(i - 4), 6.6, (3.3, 3.75, 4.05, 4.25, 4.35, 4.25, 4.05, 3.75, 3.3)[i], .172, 'steel' if i % 2 else 'steel_dark', 9, .3, mouth=False)

        # ---- the cage
        m.box('void', (3.3, .10, 4.4), (0, 2.95, 4.4), bevel=0)
        m.lathe('gunmetal', [(1.30, 2.05), (1.72, 2.08), (1.72, 2.32), (1.62, 2.38), (.30, 2.40), (.001, 2.40)], (0, CY, 0), sides=40, caps=False)
        m.lathe('brass', [(1.70, 2.12), (1.77, 2.14), (1.77, 2.20), (1.70, 2.22)], (0, CY, 0), sides=40, caps=False)
        for i in range(14):                                                          # bars, all the way round the back
            a = rad(-4 + i * 188 / 13)
            m.tube('brass', [on(a, 2.36, 1.56), on(a, 4.4, 1.60), on(a, 5.6, 1.50), on(a, 6.35, 1.12)], .034, sides=6, res=2, caps=False)
        for z, rr in ((3.3, 1.585), (4.4, 1.60), (5.45, 1.52)):
            m.tube('brass_dark', [on(rad(-4 + i * 188 / 16), z, rr) for i in range(17)], .030, sides=6, res=1, caps=False)
        for s in (-1, 1):
            # Door posts, fluted.
            x, y = s * 1.86, .72
            m.lathe('brass_dark', [(.25, .62), (.25, .80), (.20, .84), (.20, .90)], (x, y, 0), sides=16, caps=False)
            n = 24
            skin(m, 'brass', [[V((x + (.165 if i % 2 else .14) * k_ * cos(2 * pi * i / n), y + (.165 if i % 2 else .14) * k_ * sin(2 * pi * i / n), z)) for i in range(n)] for z, k_ in ((.90, 1.05), (3.6, 1.0), (6.25, .92))], smooth=False)
            m.lathe('brass_dark', [(.16, 6.2), (.18, 6.26), (.15, 6.32), (.19, 6.46), (.27, 6.60), (.27, 6.70)], (x, y, 0), sides=16, caps=False)
            for z in (2.22, 5.2):
                m.cyl('steel_dark', .20, .16, (x, y, z), sides=16, bevel=.02)
            for z in (2.85, 4.62):                                                   # what the doors hang on
                m.box('steel_dark', (.30, .46, .24), (s * 1.80, CY - .30, z), bevel=.03)
                m.cyl('steel', .062, .66, (s * 1.74, CY, z), sides=12, bevel=.012)
                for dz in (-.24, .24):
                    m.cyl('steel_dark', .115, .13, (s * 1.74, CY, z + dz), sides=12, bevel=0)
            for i in range(3):                                                       # torn ends of the lock bars, seen once the doors go
                m.box('steel_dark', (.20, .10, .12), (s * 1.62, .62, 2.62 + i * 1.15), bevel=.02)
        # Lintel over it, and the shoulders the arms hang from.
        m.box('marble_black', (4.3, .62, .22), (0, .95, 6.80), bevel=.03)
        m.box('brass', (4.34, .66, .05), (0, .95, 6.67), bevel=.01)
        m.box('brass', (4.34, .66, .05), (0, .95, 6.93), bevel=.01)
        m.box('gunmetal', (1.1, .30, .20), (0, .62, 6.50), bevel=.03)
        m.cyl('steel_dark', .085, 1.3, (0, .46, 6.46), rot(y=90), sides=14, bevel=.02)
        # The sill, with the motto of the house.
        m.box('gunmetal', (3.72, .80, .34), (0, -.12, 2.20), bevel=.03)
        m.box('brass', (3.50, .03, .27), (0, -.53, 2.20), bevel=.01)
        m.box('paint_black', (3.42, .02, .20), (0, -.545, 2.20), bevel=0)
        words(m, 'brass', 'EVERY LOSS MUST BE ADJUSTED', .098, (0, -.56, 2.195), depth=.014, spacing=1.12)

        # ---- the press under it
        m.box('gunmetal', (3.62, 2.3, 1.46), (0, 1.62, 1.33), bevel=.03)
        for z, rr, mt in ((.98, .27, 'steel'), (1.50, .23, 'rubber'), (1.86, .11, 'brass')):
            m.cyl(mt, rr, 3.40, (0, .30, z), rot(y=90), sides=22, bevel=.02)
        for s in (-1, 1):
            m.box('steel_dark', (.12, .62, 1.44), (s * 1.74, .20, 1.33), bevel=.02)
            m.cyl('brass', .30, .07, (s * 1.50, .30, .98), rot(y=90), sides=20, bevel=.015)
            piston(m, (s * 1.62, -.16, .66), (s * 1.62, -.30, 2.02), .06, sides=10)
        m.box('walnut', (2.0, .50, 1.50), (0, -.16, 1.36), bevel=.02)
        # Fire in the cage, low, behind the bars.
        skin(m, 'glow_red', [[on(rad(177 - i * 174 / 14), z, q) for i in range(15)] for z, q in ((2.40, 1.64), (3.4, 1.67), (4.4, 1.68), (5.1, 1.63), (5.6, 1.57), (6.3, 1.18))], closed=False, smooth=True, emit=.10)
        for z, rr in ((2.43, 1.42), (6.22, 1.05)):
            m.ring('glow_red', rr, .035, (0, CY, z), sides=28, seg=5, emit=.7)

        # ---- blood supply: from the case to the heart
        for p, r_, mt in (([(1.5, 2.3, 5.9), (.95, 1.9, 5.75), (.56, 1.38, 5.50), (.50, 1.27, 5.20)], .115, 'brass'), ([(-1.5, 2.4, 5.6), (-.9, 2.0, 5.7), (-.62, 1.42, 5.48), (-.54, 1.28, 5.18)], .095, 'rubber'),
                          ([(0, 2.8, 5.2), (.02, 2.2, 5.6), (.02, 1.5, 5.32), (0, 1.32, 4.90)], .075, 'rubber'), ([(1.4, 2.2, 2.6), (.9, 1.7, 2.75), (.25, 1.35, 2.85), (.10, 1.28, 3.10)], .07, 'rubber'),
                          ([(-1.4, 2.2, 2.5), (-.8, 1.7, 2.62), (-.25, 1.38, 2.75), (-.10, 1.3, 3.10)], .07, 'brass_dark')):
            m.tube(mt, p, r_, sides=8, res=3)
            m.cyl('brass_dark', r_ * 1.35, .07, p[1], along(p[0], p[2]), sides=12, bevel=.01)

        # ---- behind the crown: a rose window of steel, with the rollers the rings run on
        with m.at(CR + V((0, .42, 0)), face):
            for r0, r1 in ((2.30, 2.44), (1.62, 1.74), (.98, 1.08)):
                band(m, 'gunmetal', r0, r1, -.06, .06, sides=32, ch=0)
            m.cyl('gunmetal', .46, .30, (0, 0, .0), sides=24, bevel=.03)
            for i in range(12):
                a = i * 30
                m.box('steel_dark', (2.0, .085, .10), (1.38 * cos(rad(a)), 1.38 * sin(rad(a)), -.03), rot(z=a), bevel=.015)
            for rr, n, o in ((2.60, 6, 15), (1.905, 5, 0), (1.225, 4, 45)):
                for i in range(n):
                    a = rad(i * 360 / n + o)
                    m.cyl('steel', .060, .40, (rr * cos(a), rr * sin(a), .28), sides=7, bevel=0)
                    m.cyl('brass', .085, .05, (rr * cos(a), rr * sin(a), .60), sides=8, bevel=0)
            m.cyl('steel_dark', .20, .80, (0, 0, .36), sides=18, bevel=.03)
            m.lathe('brass', [(.44, .62), (.50, .64), (.50, .70), (.40, .75), (.34, .73), (.30, .76), (.001, .78)], sides=28, caps=False)
        for s in (-1, 1):                                                            # its struts
            rod(m, 'steel_dark', (s * 1.7, .95, 6.9), CR + V((s * 1.55, .45, -.75)), .075, sides=10)
            rod(m, 'steel_dark', (s * 2.1, .95, 6.9), CR + V((s * 2.28, .45, .2)), .06, sides=10)
        with m.at(CR + V((0, -.38, .03))):
            chevrons(m, 'brass_dark', .40, depth=.03)
        # The hands do not move. It is always two minutes to.
        for t, L, w in ((348, 1.62, .085), (359, 1.05, .12)):
            with m.at(CR + V((0, -.33 - (.03 if L > 1.2 else 0), 0)), rot(y=t)):
                m.prism('paint_black', [(-w * .5, .42), (w * .5, .42), (w * .9, L * .62), (0, L), (-w * .9, L * .62)], .022, bevel=.005)
                m.prism('paint_red', [(-w * .16, .50), (w * .16, .50), (w * .3, L * .62), (0, L * .9), (-w * .3, L * .62)], .008, (0, -.008, 0), bevel=0)

        # ---- the console: three manuals and the stops
        for k_ in range(3):
            z, y = 1.50 + k_ * .165, -.62 + k_ * .19
            m.box('walnut', (1.98, .30, .07), (0, y + .08, z - .05), bevel=.012)
            m.box('brass', (1.98, .015, .02), (0, y - .075, z - .035), bevel=.004)
            for i in range(26):
                m.box('paint_white', (.066, .20, .028), ((i - 12.5) * .071, y + .03, z + (-.012 if (i * 7 + k_ * 5) % 11 == 0 else .004)), bevel=0)
                if i % 7 not in (2, 6) and i < 25:
                    m.box('paint_black', (.036, .125, .03), ((i - 12) * .071, y + .072, z + .027), bevel=0)
        for s in (-1, 1):
            with m.at((s * 1.15, -.42, 1.72), rot(z=s * -28)):
                m.box('walnut', (.40, .10, .72), bevel=.02)
                for i in range(3):
                    for j in range(4):
                        p = ((i - 1) * .115, -.05, (j - 1.5) * .15)
                        m.cyl('brass', .016, .07, (p[0], -.08, p[2]), rot(x=90), sides=6, bevel=0)
                        m.cyl('bone_paper', .038, .028, (p[0], -.12 - .02 * ((i * 3 + j) % 3), p[2]), rot(x=90), sides=8, bevel=0)
            m.box('walnut', (.10, .95, .62), (s * 1.04, -.22, 1.70), bevel=.02)

        # ---- the altar
        PC, PA = V((0, -1.30, 1.17)), 27
        m.prism('marble_black', [(-1.86, 0), (-.42, 0), (-.42, .16), (-1.86, .16)], 2.60, (1.30, 0, 0), rot(z=90), bevel=.02)
        m.prism('walnut', [(-1.66, .16), (-.45, .16), (-.45, 1.42), (-.66, 1.42), (-1.74, .84), (-1.74, .74), (-1.66, .70)], 1.84, (.92, 0, 0), rot(z=90), bevel=.02)
        boardroom(m, 1.36, .46, (0, -1.675, .43), deep=.04, trim=.045, screws=False)
        with m.at((0, -1.715, .455)):
            chevrons(m, 'brass', .27, depth=.02)
        for s in (-1, 1):
            m.prism('marble_black', [(-1.80, .16), (-.50, .16), (-.50, 1.50), (-.68, 1.50), (-1.86, .87), (-1.86, .72), (-1.72, .66)], .15, (s * 1.0 + .075, 0, 0), rot(z=90), bevel=.02)
            m.prism('brass', [(-1.875, .86), (-.68, 1.495), (-.50, 1.495), (-.50, 1.525), (-.69, 1.525), (-1.885, .885)], .17, (s * 1.0 + .085, 0, 0), rot(z=90), bevel=.006)
        with m.at(PC, rot(x=PA)):
            m.box('walnut', (1.86, 1.24, .06), (0, 0, -.045), bevel=.01)
            m.box('leather_red', (1.74, 1.12, .012), (0, 0, -.012), bevel=.004)
            m.box('brass', (1.80, .05, .06), (0, -.60, .0), bevel=.012)
            for sx in (-1, 1):
                for sy in (-1, 1):                                                   # corner clips
                    m.prism('brass', [(0, 0), (.16, 0), (0, .16)] if sx * sy > 0 else [(0, 0), (0, -.16), (.16, 0)], .012, (sx * -.82, sy * -.50, .012), rot(x=-90, z=0 if sx > 0 else 180), bevel=0)
        for s in (-1, 1):                                                            # ink, and what is left of the candles
            m.lathe('gunmetal', [(.085, 0), (.10, .015), (.10, .07), (.06, .10), (.06, .12), (.075, .125), (.075, .14), (.055, .14)], (s * 1.0, -.60, 1.52), sides=14, caps=False)
            m.cyl('glow_red', .056, .01, (s * 1.0, -.60, 1.645), sides=12, bevel=0, emit=.4)
            for i, (x, y, h, rr) in enumerate(((1.20, -1.62, .34, .055), (1.20, -1.38, .52, .065), (1.20, -1.10, .72, .06), (1.205, -.82, .46, .07))):
                m.lathe('wax', [(rr * 2.2, 0), (rr * 1.5, .03), (rr * 1.08, .09), (rr, h * .6), (rr * 1.08, h - .02), (rr * .7, h), (.001, h - .02)], (s * x, y, .16), sides=7, caps=False)
                m.ball('glow_amber', .020, (s * x, y, .16 + h + .045), scale=(1, 1, 2.3), seg=6, rings=4)
                m.cyl('void', .004, .03, (s * x, y, .16 + h + .005), sides=4, bevel=0)

        # ---- stands for the paper, and the web going up into the case
        for s in (-1, 1):
            X, Y, Z, W = s * 2.98, -.62, 1.28, 1.56
            for x in (-1, 1):
                m.prism('gunmetal', [(-.44, 0), (.44, 0), (.44, .08), (.10, Z + .10), (-.10, Z + .10), (-.44, .08)], .09, (X + x * (W / 2 + .13) + .045, Y, 0.0), rot(z=90), bevel=.018)
                m.cyl('brass', .13, .13, (X + x * (W / 2 + .13), Y, Z), rot(y=90), sides=16, bevel=.018)
                m.box('steel_dark', (.10, .16, 1.35), (X + x * (W / 2 + .13), -.14, 1.65), rot(x=-24), bevel=.018)
                m.cyl('brass_dark', .09, .13, (X + x * (W / 2 + .13), .10, 2.24), rot(y=90), sides=12, bevel=.012)
            m.box('gunmetal', (W + .3, .10, .10), (X, Y - .36, .08), bevel=.02)
            for (y, z, rr, mt) in ((-.02, 2.42, .095, 'steel'), (-.20, 1.98, .075, 'rubber')):
                m.cyl(mt, rr, W + .16, (X, y, z), rot(y=90), sides=16, bevel=.012)
            path = [(Y - .575, Z + .05), (Y - .50, Z + .40), (-.30, 1.99), (-.13, 2.42), (-.02, 2.525), (.14, 2.40), (.25, 2.20), (.46, 2.12)]
            skin(m, 'bone_paper', [[V((X + u * (W / 2 - .02), y, z)) for u in (-1, -.33, .33, 1)] for y, z in path], closed=False, thick=.006, smooth=True)
            for u, w in ((-.72, .03), (-.30, .012), (.18, .012), (.62, .05)):            # what it has already printed
                skin(m, 'paint_red', [[V((X + (u + e * w) * W / 2, y - .006, z + .007)) for e in (-1, 1)] for y, z in path[1:5]], closed=False, thick=.002, hem=0, smooth=True)
            # More paper: tape run out of the crown.
            for x0, y0, x1, sw, l in ((2.35, -.05, 1.62, .5, 5.2), (2.60, .1, 3.55, .35, 4.4), (1.9, .25, 2.62, -.3, 4.9)):
                pts = []
                for i in range(13):
                    t = i / 12
                    pts.append(V((s * (lerp(x0 * .9, x1, t ** .7) + sw * .25 * sin(t * 9)), y0 + .22 * sin(t * 6 + x0) - .12, 8.1 - l * t ** 1.15)))
                skin(m, 'paper', [[p + V((-.045, .02 * sin(i), 0)), p + V((.045, -.02 * sin(i), 0))] for i, p in enumerate(pts[::-1])], closed=False, thick=.004, smooth=True)

        # ---- turrets for the arms
        for s in (-1, 1):
            for z, x in ((6.35, 3.02), (3.72, 3.22)):
                m.box('gunmetal', (x - 1.75, .34, .34), (s * (1.75 + x) / 2, .36, z), bevel=.035)
                m.box('brass', (x - 1.95, .36, .05), (s * (1.75 + x) / 2, .355, z + .10), bevel=.01)
                m.lathe('steel_dark', [(.30, -.30), (.50, -.24), (.52, .10), (.47, .22), (.40, .27), (.34, .22)], (s * x, .28, z), face, sides=18, caps=False)
                m.lathe('brass', [(.47, .10), (.545, .12), (.545, .20), (.47, .23)], (s * x, .28, z), face, sides=18, caps=False)
                for i in range(6):
                    a = rad(i * 60 + 30)
                    m.cyl('gunmetal', .028, .05, (s * x + .505 * cos(a), .28 - .235, z + .505 * sin(a)), face, sides=6, bevel=0, smooth=False)

        # ---- wax on everything
        for s in (-1, 1):
            spill(m, (s * 1.85, .27, 2.70), (s * 3.05, .25, 2.70), 7, 470, .085, seed=3 + s, long=(.25, 1.15))
            spill(m, (s * 3.25, .25, 2.70), (s * 4.22, .27, 2.70), 6, 430, .075, seed=8 + s, long=(.2, .8))
            spill(m, (s * 4.12, .52, 5.03), (s * 4.5, .52, 5.03), 4, 260, .06, seed=12 + s, long=(.3, 1.2))
            spill(m, (s * 2.1, .36, 4.66), (s * 3.9, .36, 4.66), 8, 340, .05, seed=15 + s, long=(.15, .7))
            spill(m, (s * 2.7, .12, 6.62), (s * 3.3, .10, 6.62), 4, 300, .07, seed=21 + s, long=(.4, 1.3))
            spill(m, (s * .92, -1.62, .98), (s * 1.02, -.75, 1.47), 5, 320, .05, .032, seed=25 + s, long=(.15, .6), lie=(s * .8, 0, 0))
            blob(m, 'wax', lambda P: np.maximum(fuse(.12, ell(P, (s * 1.45, -1.25, .02), (.42, .55, .07)), ell(P, (s * 1.65, -.70, .02), (.45, .42, .09)), ell(P, (s * 2.0, -1.05, .02), (.30, .24, .05))) + .02 * nz(P, 6, 5), .004 - P[..., 2]),
                 (min(s * .9, s * 2.5), -2.0, -.05), (max(s * .9, s * 2.5), -.1, .2), .05, 300, uv='box')
        spill(m, (-1.6, .60, 6.95), (-.3, .60, 6.95), 5, 340, .075, seed=31, long=(.15, .5))
        spill(m, (.5, .60, 6.95), (1.7, .60, 6.95), 5, 340, .075, seed=33, long=(.2, .6))
        spill(m, (-1.78, -.50, 2.37), (-1.25, -.50, 2.37), 5, 300, .05, .036, seed=35, long=(.06, .3))
        spill(m, (1.32, -.50, 2.37), (1.78, -.50, 2.37), 4, 260, .05, .036, seed=37, long=(.06, .3))
    with m.part('eye', (0, -.55, HC.z), 'base'):
        pass
    with m.part('page_spot', (0, -1.303, 1.176), 'base'):
        pass
    with m.part('page', (0, -1.30, 1.17), 'base'):
        m.sheet('paper', 1.60, 1.02, (0, -1.30, 1.17), rot(x=27), curl=.010, res=(10, 6), thick=.004, seed=4)

    # ---- the heart: pages folded out from a spine, round something that glows
    with m.part('core', HC, 'base'):
        def half(t):                                                                 # half a heart, dip to point
            y = 13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t)
            return sin(t) ** 3 * 1.02, y / 17 * 1.14 + .10
        DIP = half(.02)[1]

        def leaf(t, a, k_=1.0):
            """The cleft only runs front to back: leaves facing the player have no lobe."""
            r_, z = half(t)
            if z > DIP:
                z = DIP + (z - DIP) * abs(cos(a)) ** .9
            return V((r_ * k_ * cos(a), r_ * k_ * .66 * sin(a), z * (.5 + .5 * k_)))
        T = [pi * (.12 + .87 * i / 10) for i in range(11)]
        with m.at(HC, rot(y=7)):
            skin(m, 'glow_red', [[leaf(t, 2 * pi * i / 24, .84) for i in range(24)] for t in [pi * (.995 - .985 * j / 13) for j in range(14)]], caps=True, smooth=True)
            n = 38
            for i in range(n):
                a = 2 * pi * i / n
                big = 1.03 + (.07 if i % 5 == 0 else 0) + R.uniform(-.02, .03)
                g = []
                for q, t in enumerate(T[::-1]):
                    w = .06 * sin(q * 1.3 + i) + (.04 if q % 2 else -.04)
                    g.append([leaf(t, a + w * e, k_) for k_, e in ((.78, 0), (big, 1.4))])
                skin(m, 'bone_paper' if i % 3 else 'paper', g, closed=False, thick=.007)
            # Bound in brass, so it cannot open.
            for tilt, z in ((12, .10), (-20, -.28)):
                with m.at((0, 0, z), rot(y=tilt)):
                    pts = []
                    for i in range(25):
                        a = 2 * pi * i / 24
                        zz = z + sin(rad(-tilt)) * .9 * cos(a)
                        t = min([pi * j / 60 for j in range(20, 60)], key=lambda q: abs(half(q)[1] - zz))
                        k_ = half(t)[0] * 1.10 + .03
                        pts.append((k_ * cos(a), k_ * .68 * sin(a), 0))
                    skin(m, 'brass', [[V((p[0] * e, p[1] * e, h)) for p in pts[:-1]] for h, e in ((-.045, 1), (.045, 1))], thick=.025, bevel=0)
            for x, y, z, r_, tl in ((.46, .02, .84, .17, -10), (-.48, .02, .86, .145, 14), (.02, .14, .50, .12, 0)):       # where it is plumbed in
                with m.at((x, y, z), rot(y=-tl)):
                    m.lathe('brass_dark', [(r_ * 1.5, -.12), (r_ * 1.45, -.02), (r_ * 1.1, .02), (r_, .06), (r_, .20), (r_ * 1.3, .21), (r_ * 1.3, .27), (r_ * .8, .28), (.001, .22)], sides=12, caps=False)
            m.lathe('brass_dark', [(.03, -1.32), (.10, -1.28), (.13, -1.18), (.19, -1.02), (.12, -.94)], sides=12, caps=False)

    # ---- the crown
    def around(r, t):
        return V((r * cos(rad(t)), 0, r * sin(rad(t))))
    with m.part('ring_0', CR, 'base'):
        with m.at(CR, face):
            band(m, 'brass', 2.10, 2.20, -.11, .13, sides=48)
            band(m, 'brass', 2.44, 2.54, -.11, .13, sides=48)
            band(m, 'steel_dark', 2.18, 2.46, -.09, .04, sides=48, ch=0)
        for i in range(25):                                                          # type
            t = i * 14.4
            with m.at(CR + around(2.32, t) + V((0, -.05, 0)), rot(y=90 - t)):
                m.box('steel', (.30, .19, .215), (0, 0, 0), bevel=.014)
                words(m, 'paint_red' if i % 5 == 0 else 'paint_black', '3174092865'[i % 10], .15, (0, -.095, 0), depth=.024)
        for i in range(10):
            with m.at(CR + around(2.58, i * 36 + 6), rot(y=90 - i * 36 - 6)):
                m.prism('brass_dark', [(-.13, -.06), (.13, -.06), (.03, .12), (-.03, .12)], .16, (0, -.08, 0), bevel=.012)
    with m.part('ring_1', CR, 'base'):
        with m.at(CR, face):
            band(m, 'paint_white', 1.44, 1.82, .02, .08, sides=40, ch=0)
            band(m, 'brass', 1.40, 1.46, -.04, .13, sides=40)
            band(m, 'brass', 1.80, 1.87, -.04, .13, sides=40)
            band(m, 'steel_dark', 1.45, 1.81, -.03, .019, sides=40, ch=0)
        for i in range(12):
            t = i * 30
            with m.at(CR + around(1.655, t) + V((0, -.08, 0)), rot(y=90 - t)):
                words(m, 'paint_black', ('XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')[(3 - i) % 12], .185, (0, 0, 0), depth=.018, spacing=.95)
            for k_ in range(1, 5):
                with m.at(CR + around(1.755, t + k_ * 6) + V((0, -.084, 0)), rot(y=90 - t - k_ * 6)):
                    m.box('paint_red' if k_ == 2 else 'paint_black', (.018, .008, .06), bevel=0)
    with m.part('ring_2', CR, 'base'):
        with m.at(CR, face):
            band(m, 'brass_dark', .82, 1.17, -.08, .06, sides=40, ch=.02)
            band(m, 'brass', .78, .86, -.10, .12, sides=40)
        for i in range(20):
            with m.at(CR + around(1.19, i * 18), rot(y=90 - i * 18)):
                m.prism('brass_dark', [(-.055, -.04), (.055, -.04), (.032, .065), (-.032, .065)], .12, (0, -.05, 0), bevel=0)
        for i, w in enumerate(('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')):
            t = 90 - i * 30
            with m.at(CR + around(1.02, t) + V((0, -.06, 0)), rot(y=90 - t)):
                m.box('rubber', (.42, .05, .20), bevel=.012)
                words(m, 'wax', w, .125, (0, -.026, 0), depth=.016)

    # ---- the doors
    def plate(a0, a1, z0, z1, rr, mat, thick, nu=2, nv=1, bevel=.012, prof=None, **k):
        """Curved plate on the cage; angles in degrees, left to right from outside."""
        def f(u, v):
            z = lerp(z0, z1, v)
            q = rr if prof is None else prof(z) + rr
            return on(rad(lerp(a0, a1, u)), z, q)
        patch(m, mat, f, nu, nv, thick, bevel, **k)

    def fix(a, z, rr, r_=.026):
        p = on(rad(a), z, rr)
        m.cyl('steel', r_, r_ * 1.1, p, along(V((0, CY, z)), p), sides=6, bevel=0, smooth=False)

    for s, n in ((1, 0), (-1, 1)):
        A = (lambda a: -90 + a) if s > 0 else (lambda a: -90 - a)                      # degrees out from the seam
        def P(a0, a1, z0, z1, rr, mat, thick, **k):
            b = sorted((A(a0), A(a1)))
            plate(b[0], b[1], z0, z1, rr, mat, thick, **k)
        with m.part(f'gate_{n}', (s * 1.74, CY, 3.74), 'base'):
            cols, rows = (3.5, 25, 46.5, 66, 84), (2.46, 3.10, 3.74, 4.38, 5.02)
            for c0, c1 in zip(cols, cols[1:]):
                for q, (z0, z1) in enumerate(zip(rows, rows[1:])):
                    slot = 5.6 if q in (1, 2) else 3.0                               # let it be seen that it is alight in there
                    P(c0 + slot, c1 - .9, z0 + .025, z1 - .025, RG, 'steel_dark', .085, bevel=.014)
            for c in cols:
                w = 2.0 if c not in (cols[0], cols[-1]) else 3.1
                P(c - w, c + w * .5, 2.42, 5.08, RG + .05, 'brass', .13, nu=1, nv=1, bevel=.014)
            for z in rows:
                P(1.6, 86, z - .055, z + .055, RG + .035, 'brass_dark', .115, nu=8, bevel=.012)
            for c in cols:
                for z in rows[c == cols[2]::2]:
                    fix(A(c - .5), z, RG + .065, .034)
            # Half of the company, on each.
            on2 = lambda x, z, rr: V((s * x, CY - math.sqrt(max(0, rr * rr - x * x)), z))
            C = 3.74
            ring = [(.62 * cos(rad(t)), C + .62 * sin(rad(t))) for t in range(-90, 91, 15)]
            m.tube('brass', [on2(max(x, .045), z, RG + .11) for x, z in ring], .048, sides=8, res=1)
            def shield(u, v):
                h = .60 * (2 * v - 1)
                w = math.sqrt(max(0, .36 - h * h))
                x = lerp(.045, max(w, .05), u if s > 0 else 1 - u)
                return on2(x, C + h, RG + .085)
            patch(m, 'paint_red', shield, 4, 8, .03, 0)
            for i in range(3):
                z0 = C + .36 - i * .215
                def bar(u, v):
                    x = lerp(.045, .40, u if s > 0 else 1 - u)
                    return on2(x, z0 - x * .52 - .115 * (1 - v), RG + .125)
                patch(m, 'brass', bar, 3, 1, .05, .008)
            patch(m, 'brass', lambda u, v: on2(lerp(.045, .11, u if s > 0 else 1 - u), lerp(C - .52, C - .34, v), RG + .125), 1, 1, .05, .008)
            # Locks across the seam: a claw each, turn about.
            for i, z in enumerate((2.72, 3.02, 4.46, 4.76)):
                if (i % 2 == 0) == (s > 0):
                    p = on(rad(A(-2.2)), z, RG + .13)
                    m.box('steel', (.40, .11, .15), p + V((s * .10, .0, 0)), rot(z=s * 3), bevel=.022)
                    m.cyl('brass', .05, .05, p + V((s * .20, -.06, 0)), face, sides=10, bevel=.01)
                    m.cyl('gunmetal', .036, .05, p + V((-s * .03, -.06, 0)), face, sides=6, bevel=0, smooth=False)
            # Hinges.
            for z in (2.85, 4.62):
                m.cyl('brass_dark', .125, .30, (s * 1.74, CY, z), sides=14, bevel=.02)
                P(52, 89, z - .085, z + .085, RG + .10, 'steel', .07, nu=4, bevel=.014)
                for c in (57, 74):
                    fix(A(c), z, RG + .11, .04)
            # Inside: braces, and the bolts it was shut with.
            P(6, 84, 3.40, 3.52, RG - .10, 'gunmetal', .05, nu=5, bevel=0)
            P(6, 84, 4.02, 4.14, RG - .10, 'gunmetal', .05, nu=5, bevel=0)

    with m.part('gate_2', (0, .46, 6.46), 'base'):
        prof = lambda z: RG - .02 - .66 * max(0, (z - 5.12) / 1.28) ** 2.1
        gores = 6
        for i in range(gores):
            a0, a1 = -176 + i * 172 / gores, -176 + (i + 1) * 172 / gores
            plate(a0 + 1.8, a1 - 1.8, 5.26, 5.80, 0, 'steel_dark', .085, nu=2, nv=2, bevel=.014, prof=prof)
            plate(a0 + 1.8, a1 - 1.8, 5.86, 6.36, 0, 'steel_dark', .085, nu=2, nv=2, bevel=.014, prof=prof)
        for i in range(gores + 1):
            a = -176 + i * 172 / gores
            w = 1.9 if 0 < i < gores else 2.6
            plate(a - w, a + w, 5.20, 6.40, .05, 'brass', .13, nu=1, nv=4, bevel=.014, prof=prof)
            for z in (5.38, 5.83, 6.2):
                fix(a, z, prof(z) + .062, .030)
        plate(-179, -1, 5.12, 5.27, .10, 'brass', .18, nu=14, bevel=.016, prof=prof)
        plate(-177, -3, 5.79, 5.87, .035, 'brass_dark', .11, nu=12, bevel=.010, prof=prof)
        plate(-172, -8, 6.32, 6.44, .06, 'brass', .16, nu=10, bevel=.014, prof=prof)
        for i in range(17):                                                          # type slugs along the lip, like teeth
            a = -170 + i * 10
            p = on(rad(a), 5.02, RG + .115)
            with m.at(p, rot(z=a + 90)):
                m.box('steel', (.13, .07, .24), bevel=0, taper=(1.15, 1))
                if 2 < i < 14 and i % 2:
                    words(m, 'paint_black', '14B27140B0714'[i - 2], .085, (0, -.037, -.035), depth=.010)
        for x in (-.30, .30):                                                        # top hinge
            m.cyl('brass_dark', .15, .34, (x, .46, 6.46), rot(y=90), sides=14, bevel=.02)
            m.box('steel', (.24, .34, .10), (x, .43, 6.36), rot(x=30), bevel=.02)
        # Its seal.
        with m.at((0, CY - RG - .135, 5.28), rot(x=-4)):
            m.lathe('wax', [(.001, -.05), (.26, -.04), (.285, 0), (.25, .045), (.20, .055), (.185, .035), (.001, .035)], r=face, sides=20, caps=False)
            for i in range(9):
                a = rad(i * 40 + 10 * (i % 2))
                m.ball('wax', .075, (.255 * cos(a), 0, .255 * sin(a)), scale=(1, .5, 1.1), seg=7, rings=3)
            chevrons(m, 'wax', .23, (0, -.035, .02), depth=.022)
            for x, l, q in ((-.07, .62, 6), (.08, .74, -5)):
                with m.at((x, .01, -.18), rot(y=q)):
                    skin(m, 'cloth_red', [[V((w, -.02 * sin(h * 7), -h + (.06 if w == 0 and h == l else 0))) for w in (-.06, 0, .06)] for h in (l, l * .66, l * .33, 0)], closed=False, thick=.01, smooth=True)

    # ---- paper
    for s, n in SIDES:
        X, Y, Z, W = s * 2.98, -.62, 1.28, 1.56
        with m.part(f'roll_{n}', (X, Y, Z), 'base'):
            with m.at((X, Y, Z), rot(y=90)):
                m.lathe('paper_stack', [(.13, -W / 2), (.57, -W / 2), (.585, -W / 2 + .015), (.585, W / 2 - .015), (.57, W / 2), (.13, W / 2)], sides=32, caps=False)
                m.lathe('bone_paper', [(.588, -W / 2 + .02), (.588, W / 2 - .02)], sides=32, caps=False)
                for z in (-1, 1):
                    with m.at((0, 0, z * W / 2), None if z > 0 else rot(x=180)):
                        m.lathe('steel_dark', [(.24, .0), (.24, .02), (.15, .035), (.10, .035), (.10, .08), (.001, .08)], sides=16, caps=False)
                        for i in range(3):
                            m.box('brass', (.28, .06, .03), (.13 * cos(rad(i * 120)), .13 * sin(rad(i * 120)), .025), rot(z=i * 120), bevel=.006)
                for i, t in enumerate((25, 145, 200, 290)):                           # red lines, so that you see it turn
                    m.box('paint_red', (.006, .03 + .03 * (i % 2), W - .10), (.589 * cos(rad(t)), .589 * sin(rad(t)), 0), rot(z=t), bevel=0)

    # ---- the arms
    def frame(a, b, n):
        z = (V(b) - V(a)).normalized()
        x = (V(n) - z * z.dot(V(n))).normalized()
        y = z.cross(x)
        return Matrix((x, y, z)).transposed()

    def truss(a, b, n, w, d0, d1, bays):
        """Pantograph bar: four rails, laced."""
        L = (V(b) - V(a)).length
        with m.at(a, frame(a, b, n)):
            rail = lambda sx, sy, t: V((sx * w / 2, sy * lerp(d0, d1, abs(2 * t - .8) ** 1.5 if t > .4 else (.4 - t) * 1.2), t * L))
            z0, z1 = .13, .87
            for sx in (-1, 1):
                for sy in (-1, 1):
                    m.tube('steel_dark', [rail(sx, sy, lerp(z0, z1, i / 3)) for i in range(4)], .060, sides=6, res=1)
                for i in range(bays):
                    t0, t1 = lerp(z0, z1, i / bays), lerp(z0, z1, (i + 1) / bays)
                    sy = 1 if i % 2 else -1
                    rod(m, 'brass_dark', rail(sx, sy, t0), rail(sx, -sy, t1), .032, sides=5, bevel=0, caps=False)
                    m.cyl('brass', .066, .07, rail(sx, -sy, t1), rot(y=90), sides=7, bevel=0)
            for t in (z0, z1):
                m.box('gunmetal', (w + .16, abs(rail(1, 1, t).y) * 2 + .14, .16), (0, 0, t * L), bevel=.025)
            piston(m, (0, .0, L * .17), (0, 0, L * .85), .062, .5, sides=10, ends=False)
            # Ink, on its way down.
            m.tube('paint_red', [(w * .25, -d0 * 1.0, L * .05), (w * .32, -d0 * 1.35, L * .25), (w * .3, -d0 * 1.25, L * .6), (w * .22, -d0 * .9, L * .95)], .032, sides=7, res=3)
            for t in (.25, .62):
                m.box('brass', (.10, .12, .05), (w * .31, -d0 * 1.25, L * t), bevel=.008)

    ARMS = []
    for s in (1, -1):
        ARMS.append((V((s * 3.02, .10, 6.35)), V((s * 4.02, -1.25, 8.05)), V((s * 3.10, -2.95, 5.20)), V((s * 2.25, -3.05, 3.0))))
        ARMS.append((V((s * 3.22, .10, 3.72)), V((s * 4.18, -1.10, 5.75)), V((s * 4.15, -2.75, 5.05)), V((s * 3.80, -3.05, 3.0))))
    for i, (S, L_, W_, N_) in enumerate(ARMS):
        n = (L_ - S).cross(W_ - L_).normalized()
        n = n if n.x > 0 else -n
        with m.part(f'arm_{i}', S, 'base'):
            m.ball('steel', .37, S, seg=15, rings=8)
            q = frame(S, L_, n)
            with m.at(S, q):
                m.lathe('brass', [(.20, .24), (.30, .28), (.30, .36), (.22, .42)], sides=16, caps=False)
            truss(S, L_, n, .44, .26, .17, 3)
            with m.at(L_, frame(S, L_, n)):                                          # fork
                for sx in (-1, 1):
                    m.prism('gunmetal', [(-.15, -.50), (.15, -.50), (.27, -.05), (.20, .20), (-.20, .20), (-.27, -.05)], .10, (sx * .31 + .05, 0, 0), rot(z=90), bevel=.02)
                    m.cyl('brass', .20, .05, (sx * .385, 0, 0), rot(y=90), sides=18, bevel=.014)
                    m.cyl('steel_dark', .09, .05, (sx * .425, 0, 0), rot(y=90), sides=6, bevel=.012, smooth=False)
        with m.part(f'fore_{i}', L_, f'arm_{i}'):
            q = frame(L_, W_, n)
            with m.at(L_, q):
                m.cyl('steel_dark', .24, .50, (0, 0, 0), rot(y=90), sides=20, bevel=.03)
                m.ring('brass', .242, .028, (0, 0, 0), rot(y=90), sides=18, seg=5)
                m.box('gunmetal', (.30, .30, .34), (0, 0, .26), bevel=.03)
            truss(L_, W_, n, .36, .22, .15, 3)
            with m.at(W_, q):
                m.lathe('brass', [(.31, -.32), (.36, -.27), (.36, -.13), (.31, -.07), (.27, -.13), (.22, -.24), (.001, -.27)], sides=14, caps=False)
                m.lathe('gunmetal', [(.001, -.48), (.15, -.48), (.28, -.40), (.32, -.30)], sides=14, caps=False)
        with m.part(f'pen_{i}', W_, f'fore_{i}'):
            m.ball('steel_dark', .275, W_, seg=14, rings=8)
            L = (N_ - W_).length
            with m.at(W_, frame(W_, N_, n)):
                m.lathe('brass', [(.14, .18), (.22, .24), (.27, .28), (.27, .35), (.22, .38)], sides=16, caps=False)
                m.lathe('marble_black', [(.22, .37), (.27, .42), (.295, .60), (.275, .78), (.23, .90)], sides=15, caps=False)
                m.lathe('glow_red', [(.285, .50), (.303, .505), (.303, .615), (.285, .62)], sides=15, caps=False, emit=.7)
                for z, r_ in ((.485, .312), (.635, .312), (.87, .258)):
                    m.lathe('brass', [(r_ - .04, z - .032), (r_, z - .018), (r_, z + .018), (r_ - .04, z + .032)], sides=15, caps=False)
                m.lathe('rubber', [(.21, .88), (.19, .98), (.14, 1.05), (.001, 1.06)], sides=14, caps=False)
                z0 = .88
                nw = lambda t: table(((0, .17), (.08, .225), (.26, .30), (.42, .285), (.60, .185), (.80, .078), (.94, .026), (1, .006)), t)[0]
                def nib(u, v, off=0):
                    w = nw(v)
                    x = 2 * u - 1
                    return V((w * x * .98, -(w * 1.0 * (1 - x * x) ** .8) - .012 - off, lerp(z0, L, v)))
                patch(m, 'steel', nib, 6, 8, .026, .005)
                patch(m, 'brass', lambda u, v: nib(.5 + (u - .5) * (.66 - .30 * v), .05 + .37 * v, .005), 5, 4, .014, .003, hem=0)
                h = nib(.5, .47, .008)
                m.cyl('void', .062, .02, h, rot(x=90), sides=12, bevel=0)
                m.ring('brass', .070, .012, h + V((0, -.006, 0)), rot(x=90), sides=14, seg=5)
                patch(m, 'void', lambda u, v: nib(.5 + (u - .5) * .035 / max(nw(.5 + .47 * v), .03) * .22, .5 + .47 * v, .004), 1, 5, .006, 0, hem=0)
                patch(m, 'wax', lambda u, v: nib(.5 + (u - .5) * min(1, .16 + .9 * v ** 2.5), .70 + .30 * v, .006), 2, 6, .008, 0, hem=0, smooth=True)
                m.box('plastic_dark', (.15, .08, L - z0 - .42), (0, .02, (z0 + L - .42) / 2 + .03), bevel=.012, taper=(.35, .6))
                for k_ in range(6):
                    m.box('plastic_dark', (.20 - .014 * k_, .07, .024), (0, .035, z0 + .22 + k_ * .07), bevel=0)
                m.ball('wax', .034, (0, -.012, L - .012), scale=(1, 1, 1.7), seg=8, rings=6)
        with m.part(f'nib_{i}', N_, f'pen_{i}'):
            pass
    return {'finish': {'rays': 16, 'reach': .6}, 'shots': {
        'low': dict(eye=(6.8, -15.5, 1.2), aim=(0, -.3, 5.0), lens=36, res=(1000, 1000)),
        'front': dict(eye=(0, -15.0, 1.65), aim=(0, 0, 5.2), lens=33, res=(1000, 1000)),
        'desk': dict(eye=(.9, -4.3, 1.75), aim=(0, -.4, 1.75), lens=30, res=(1000, 800)),
        'crown': dict(eye=(1.6, -7.5, 6.2), aim=(0, 0, 7.6), lens=40, res=(1000, 1000)),
        'core': dict(eye=(.6, -5.2, 3.6), aim=(0, 1, 4.1), lens=45, res=(1000, 1000), pose={'gate_0': (0, 0, 120), 'gate_1': (0, 0, -120), 'gate_2': (-75, 0, 0)}),
        'pose': dict(eye=(-3.8, -13.5, 1.3), aim=(0, -1.0, 4.6), lens=30, res=(1000, 1000), pose={
            'gate_0': ((0, 0, 100), (0, 0, 0)), 'gate_1': (0, 0, -70), 'gate_2': (-62, 0, 0), 'ring_0': (0, 17, 0), 'ring_1': (0, -40, 0), 'ring_2': (0, 75, 0), 'core': (0, 0, 0),
            'arm_0': (35, 0, 0), 'fore_0': (-15, 0, -20), 'pen_0': (-20, 0, 0), 'arm_1': (-25, 0, 0), 'fore_1': (30, 0, 0), 'pen_1': (-30, 0, 0),
            'arm_2': (-28, 0, 14), 'fore_2': (-22, 0, 0), 'pen_2': (45, 0, 0), 'arm_3': (30, -10, 0), 'fore_3': (-30, 0, 0), 'pen_3': (10, 0, 0)}),
    }}


if __name__ == '__main__':
    main()
