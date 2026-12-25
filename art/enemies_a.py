"""Enemies, first half: returned_mail, desk_warden, ember_clerk, exposure_hound, coverage_drone.
Blender -b --factory-startup -P art/enemies_a.py -- [--shots DIR] [--only a,b,p] [--pose JSON] [--quick] [--clay] [name ...]
--pose '{"arm_l": [-90, 0, 0]}' replaces the attacking pose of views p and q. --quick bakes poor occlusion: never ship it.

No skinning: every enemy is a tree of rigid parts that the game turns at their pivots.
Each builder returns {'views': {name: camera}, 'finish': {...}}; a view with a 'pose' {part: (x, y, z) degrees} is posed."""
import os, re, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, bvhtree, noise, geometry
import kit
from kit import rot, V

P = {}
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def enemy(f):
    P[f.__name__] = f
    return f


def rad(a):
    return math.radians(a)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = max(0, min(1, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def to(d, roll=0, front=None):
    """Rotation that sends local z along d. With front, local -y is turned to face it as nearly as it can."""
    d = V(d).normalized()
    if front is not None:
        y = -(V(front) - d * V(front).dot(d)).normalized()
        x = y.cross(d)
        return Matrix((x, y, d)).transposed() @ rot(z=roll)
    return d.to_track_quat('Z', 'Y').to_matrix() @ rot(z=roll)


class Rig(kit.Model):
    """kit.Model plus scorching: set self.scorch to a function of model space position, 0 clean to 1 burnt."""
    scorch = None
    uvk = 1                 # multiplies UVs: 3 makes the weave three times finer
    burn = None             # (material, threshold): faces scorched past the threshold turn into that material

    def add(self, mat, verts, faces, uvs=None, **k):
        if self.burn and self.scorch and mat != self.burn[0]:
            gone = [self.scorch(self.xf @ (sum((V(verts[i]) for i in f), V((0, 0, 0))) / len(f))) > self.burn[1] for f in faces]
            for w in (True, False):
                pick = [i for i, g in enumerate(gone) if g == w]
                if pick:
                    super().add(self.burn[0] if w else mat, verts, [faces[i] for i in pick], [uvs[i] for i in pick] if uvs else None, **k)
            return
        super().add(mat, verts, faces, uvs, **k)

    def _merge(self, t, mat):
        flat = [f for f in t.faces if f.calc_area() < 1e-10]
        if flat:
            bmesh.ops.delete(t, geom=flat, context='FACES')
        loose = [v for v in t.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(t, geom=loose, context='VERTS')
        if self.uvk != 1:
            ul = t.loops.layers.uv['UVMap']
            for f in t.faces:
                for l in f.loops:
                    l[ul].uv *= self.uvk
        if self.scorch:
            cl = t.loops.layers.float_color['Color']
            for f in t.faces:
                for l in f.loops:
                    c = l[cl]
                    l[cl] = (c[0], c[1], self.scorch(self.xf @ l.vert.co), c[3])
        super()._merge(t, mat)

    def _occlusion(self, ground, reach, rays):
        keep = {}
        for n in self.order:
            bm = self.parts[n]['bm']
            cl = bm.loops.layers.float_color['Color']
            keep[n] = [l[cl][2] for f in bm.faces for l in f.loops]
        super()._occlusion(ground, reach, rays)
        for n in self.order:
            bm = self.parts[n]['bm']
            cl = bm.loops.layers.float_color['Color']
            i = 0
            for f in bm.faces:
                for l in f.loops:
                    s = keep[n][i]
                    i += 1
                    if s > 0:
                        c = l[cl]
                        l[cl] = (c[0] * (1 - s), c[1] * (1 - .75 * s), max(c[2], s), c[3])


# ---- shapes -----------------------------------------------------------------------------------------------------------
class Form:
    """A lofted body with elliptical sections. Remembers its surface so that things can be stuck to it.
    secs: [(z, rx, ry, cx, cy), ...]; pw 2 is an ellipse, 4 nearly a box."""

    def __init__(self, secs, pw=2.0, crumple=0, freq=9, seed=0, twist=0):
        self.s = [tuple(s) + (0,) * (5 - len(s)) for s in secs]
        self.pw, self.crumple, self.freq, self.seed, self.twist = pw, crumple, freq, seed, twist

    def sec(self, z):
        s = self.s
        if z <= s[0][0]:
            return s[0]
        for a, b in zip(s, s[1:]):
            if z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0])
                return tuple(lerp(p, q, t) for p, q in zip(a, b))
        return s[-1]

    def at(self, z, ang, off=0.0):
        """Point at height z and angle in degrees: 0 is +x, -90 the front."""
        _, rx, ry, cx, cy = self.sec(z)
        a = rad(ang)
        c, s = math.cos(a), math.sin(a)
        e = 2 / self.pw
        x, y = math.copysign(abs(c) ** e, c) * rx, math.copysign(abs(s) ** e, s) * ry
        p = V((cx + x, cy + y, z))
        n = V((c * ry, s * rx, 0)).normalized() if self.pw == 2 else V((math.copysign(abs(c) ** (2 - e), c) / max(rx, 1e-4), math.copysign(abs(s) ** (2 - e), s) / max(ry, 1e-4), 0)).normalized()
        d = off
        if self.crumple:
            d += self.crumple * noise.noise(V((p.x, p.y, p.z)) * self.freq + V((self.seed, 0, 0)))
        return p + n * d

    def normal(self, z, ang):
        e = .004
        u = self.at(z, ang + 2) - self.at(z, ang - 2)
        w = self.at(z + e, ang) - self.at(z - e, ang)
        return u.cross(w).normalized()


def loft(m, mat, form, sides=14, sm=True, caps=True, zs=None, **k):
    """Skins a Form."""
    zs = zs or [s[0] for s in form.s]
    vs, fs, uv = [], [], []
    run, prev = 0, None
    rm = sum(form.sec(z)[1] + form.sec(z)[2] for z in zs) / len(zs) / 2
    for i, z in enumerate(zs):
        c = V((form.sec(z)[3], form.sec(z)[4], z))
        r = form.sec(z)[1]
        if prev is not None:
            run += math.hypot((c - prev[0]).length, r - prev[1])
        prev = (c, r)
        for j in range(sides):
            vs.append(form.at(z, 360 * j / sides + form.twist * i))
        if i:
            for j in range(sides):
                a, b = (i - 1) * sides + j, (i - 1) * sides + (j + 1) % sides
                fs.append((a, b, b + sides, a + sides))
                U = 2 * math.pi * rm / sides
                uv.append([(U * j, last), (U * (j + 1), last), (U * (j + 1), run), (U * j, run)])
        last = run
    if caps:
        n = len(zs)
        for ring in (tuple(reversed(range(sides))), tuple(range((n - 1) * sides, n * sides))):
            fs.append(ring)
            uv.append([(vs[q].x, vs[q].y) for q in ring])
    m.add(mat, vs, fs, uv, smooth=sm, **k)
    return form


def sweep(m, mat, pts, outline, side=X, scale=None, caps=True, sm=False, curve=0, closed=True, **k):
    """Runs a 2D outline along points. outline: [(s, n), ...] anticlockwise seen from the end, s along `side`, n away from it.
    scale: one number or pair per point. curve: subdivisions of a smooth path between points."""
    Pt = [V(p) for p in pts]
    S = [(s, s) if isinstance(s, (int, float)) else s for s in (scale or [1] * len(Pt))]
    if curve and len(Pt) > 2:
        Q, T = [], []
        E = [Pt[0] * 2 - Pt[1]] + Pt + [Pt[-1] * 2 - Pt[-2]]
        for i in range(1, len(E) - 2):
            for j in range(curve):
                t = j / curve
                a, b, c, d = E[i - 1:i + 3]
                Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
                T.append((lerp(S[i - 1][0], S[i][0], t), lerp(S[i - 1][1], S[i][1], t)))
        Pt, S = Q + [Pt[-1]], T + [S[-1]]
    n = len(outline)
    vs, fs, uv = [], [], []
    run, sd = 0, V(side).normalized()
    per = [0]
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i, p in enumerate(Pt):
        d = (Pt[min(i + 1, len(Pt) - 1)] - Pt[max(i - 1, 0)]).normalized()
        sd = (sd - d * sd.dot(d)).normalized()
        nr = d.cross(sd)
        for a, b in outline:
            vs.append(p + sd * a * S[i][0] + nr * b * S[i][1])
        if i:
            old, run = run, run + (p - Pt[i - 1]).length
            for j in range(n if closed else n - 1):
                a, b = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                fs.append((a, b, b + n, a + n))
                uv.append([(per[j], old), (per[j + 1], old), (per[j + 1], run), (per[j], run)])
    if caps:
        for ring in (tuple(reversed(range(n))), tuple(range((len(Pt) - 1) * n, len(Pt) * n))):
            fs.append(ring)
            uv.append([(outline[q % n][0], outline[q % n][1]) for q in ring])
    m.add(mat, vs, fs, uv, smooth=sm, **k)


def strip(m, mat, pts, w, side=X, t=.0016, scale=None, curve=3, sm=False, **k):
    """A ribbon with a little thickness."""
    h, q = w / 2, t / 2
    sweep(m, mat, pts, [(-h, -q), (h, -q), (h, q), (-h, q)], side, scale, sm=sm, curve=curve, **k)


def claw(m, mat, pts, w, side=X, fold=.55, t=.12, taper=None, curve=3, **k):
    """Folded card: a ridge along the back, hollow underneath, running to a point. The ridge is on the side d x side."""
    o = [(-w / 2, 0), (0, w * (fold - t * 2.2)), (w / 2, 0), (0, w * fold)]
    n = len(pts)
    taper = taper or [1 - .95 * (i / (n - 1)) ** 1.6 for i in range(n)]
    sweep(m, mat, pts, o, side, taper, curve=curve, **k)


def wrap(m, mat, f, z0, z1, a0, a1, lift=.004, loose=(0, 0, 0, 0), nu=4, nv=3, t=.0015, both=True, shear=0, **k):
    """A sheet laid on a Form between two heights and two angles. loose lifts its corners: (z0a0, z0a1, z1a0, z1a1)."""
    vs, fs, uv, n = [], [], [], (nu + 1) * (nv + 1)
    mid = f.sec((z0 + z1) / 2)
    R = (mid[1] + mid[2]) / 2
    for s in ((0, 1) if both else (0,)):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu, j / nv
                l = sum(q * max(0, 1 - (abs(u - cu) + abs(v - cv)) * 1.7) ** 1.3 for q, cu, cv in zip(loose, (0, 1, 0, 1), (0, 0, 1, 1)))
                vs.append(f.at(lerp(z0, z1, v) + shear * u, lerp(a0, a1, u), lift + l - s * t))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                q = (a, a + 1, a + nu + 2, a + nu + 1)
                c = [(R * rad(a1 - a0) * (p % (nu + 1)) / nu, (z1 - z0) * (p // (nu + 1)) / nv) for p in q]
                for k3 in ((0, 1, 2), (0, 2, 3)):       # cut both sides along the same diagonal, or the back pokes through
                    k3 = k3[::-1] if s else k3
                    fs.append(tuple(q[e] + n * s for e in k3))
                    uv.append([c[e] for e in k3])
    m.add(mat, vs, fs, uv, smooth=False, **k)


def decal(m, mat, w, h, loc=(0, 0, 0), r=None, **k):
    """One flat rectangle in xz facing -y."""
    with m.at(loc, r):
        m.add(mat, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], **k)


def label(m, mat, words, size, loc=(0, 0, 0), r=None, res=1, align='CENTER', font='Inter.woff2', spacing=1.0, width=1.0, **k):
    """Flat printed lettering facing -y: no sides, few triangles."""
    c = bpy.data.curves.new('txt', 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y, c.resolution_u, c.space_character = words, size * 1.38, 0, align, 'CENTER', res, spacing
    c.fill_mode = 'FRONT'
    c.font = bpy.data.fonts.load(os.path.join(kit.ROOT, 'assets', 'fonts', font), check_existing=True)
    o = bpy.data.objects.new('txt', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs, fs = [(v.co.x * width, 0, v.co.y) for v in me.vertices], []
    for p in me.polygons:
        q = tuple(p.vertices)
        a, b, d = (V(vs[i]) for i in q[:3])
        fs.append(q if (b - a).cross(d - a).y < 0 else q[::-1])
    with m.at(loc, r):
        m.add(mat, vs, fs, **k)
    bpy.data.objects.remove(o)


def lines(m, mat, w, h, n, loc=(0, 0, 0), r=None, t=.0025, rag=.35):
    """Printed lines, as thin rectangles facing -y."""
    with m.at(loc, r):
        for i in range(n):
            q = w * (1 - rag * m.rng.random())
            decal(m, mat, q, t, ((q - w) / 2, 0, h * (.5 - (i + .5) / n)))


def grid_box(m, mat, size, cuts=(3, 3, 3), dent=.01, freq=6, loc=(0, 0, 0), r=None, bevel=.004, taper=(1, 1), warp=None, skip=(), sm=False, **k):
    """A box with enough faces to be dented. skip leaves out sides: '-x', '+z' and so on. warp moves points."""
    seed = V((m.rng.random() * 50, m.rng.random() * 50, 0))
    at, vs, fs = {}, [], []

    def vert(i, j, l):
        key = (i, j, l)
        if key not in at:
            p = V((i / cuts[0] - .5, j / cuts[1] - .5, l / cuts[2] - .5))
            tx, ty = lerp(1, taper[0], p.z + .5), lerp(1, taper[1], p.z + .5)
            p = V((p.x * size[0] * tx, p.y * size[1] * ty, p.z * size[2]))
            p += noise.noise_vector(p * freq + seed) * dent
            at[key] = len(vs)
            vs.append(warp(p) if warp else p)
        return at[key]
    for ax in range(3):
        u, w = [(1, 2), (2, 0), (0, 1)][ax]
        for end in (0, 1):
            if '-+'[end] + 'xyz'[ax] in skip:
                continue
            for a in range(cuts[u]):
                for b in range(cuts[w]):
                    q = []
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        c = [0, 0, 0]
                        c[ax], c[u], c[w] = end * cuts[ax], a + da, b + db
                        q.append(vert(*c))
                    fs.append(tuple(q if end else q[::-1]))
    with m.at(loc, r):
        m.add(mat, vs, fs, bevel=bevel, smooth=sm, sharp=50, **k)


def wad(m, mat, r, loc=(0, 0, 0), sub=2, dent=.16, freq=2.4, scale=(1, 1, 1), sm=False, **k):
    """A crumpled ball. sub 1 is 80 triangles, 2 is 320."""
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=sub + 1, radius=1)
    s = V((m.rng.random() * 50, 0, 0))
    vs = [v.co * r * (1 + dent * 2 * noise.noise(v.co * freq + s)) for v in t.verts]
    vs = [V((v.x * scale[0], v.y * scale[1], v.z * scale[2])) for v in vs]
    fs = [tuple(v.index for v in f.verts) for f in t.faces]
    t.free()
    with m.at(loc):
        m.add(mat, vs, fs, smooth=sm, **k)


def cinch(m, mat, c, n, w, t=.003, sides=0, reach=1.0, hug=None, gap=.014, slack=0, tail=0, **k):
    """A strap pulled tight around whatever the current part already holds, in the plane through c facing n.
    It spans hollows the way a real strap does. hug: never further than gap from this Form, so that loose corners do not
    hold the strap away. tail leaves a loose end that long."""
    sides = sides or (18 if hug else 26)
    old, m.xf = m.xf, Matrix.Identity(4)
    c, n = old @ V(c), (old.to_3x3() @ V(n)).normalized()
    tree = bvhtree.BVHTree.FromBMesh(m.cur['bm'])
    if hug:
        zs = [q[0] for q in hug.s]
        g = [[old @ hug.at(z, 15 * j, gap) for j in range(24)] for z in zs]
        core = bvhtree.BVHTree.FromPolygons([p for r in g for p in r], [(i * 24 + j, i * 24 + (j + 1) % 24, i * 24 + 24 + (j + 1) % 24, i * 24 + 24 + j) for i in range(len(zs) - 1) for j in range(24)])
    u = n.cross(Y if abs(n.y) < .8 else X).normalized()
    v = n.cross(u)
    pts = []
    for i in range(sides):
        a = 2 * math.pi * i / sides
        d = u * math.cos(a) + v * math.sin(a)
        best = 0
        for o in (-.5, 0, .5):
            h = tree.ray_cast(c + n * w * o + d * reach, -d, reach)
            if h[0] is not None:
                q = (h[0] - c - n * w * o).dot(d)
                if hug:
                    g = core.ray_cast(c + n * w * o + d * reach, -d, reach)
                    q = min(q, (g[0] - c - n * w * o).dot(d)) if g[0] is not None else q
                best = max(best, q)
        if best > 0:
            pts.append(V((math.cos(a), math.sin(a))) * best)
    hull = [pts[i] for i in geometry.convex_hull_2d(pts)]
    if sum(a.x * b.y - a.y * b.x for a, b in zip(hull, hull[1:] + hull[:1])) < 0:
        hull.reverse()
    vs, fs, uv, run = [], [], [], 0
    q = len(hull)
    for i, p in enumerate(hull):
        o = p.normalized()
        for off, h in ((t * .2 + slack - .003, -.5), (t + slack, -.5), (t + slack, .5), (t * .2 + slack - .003, .5)):
            g = p + o * off
            vs.append(c + u * g.x + v * g.y + n * w * h)
    for i in range(q):
        l = (hull[(i + 1) % q] - hull[i]).length
        for j in range(3):
            a, b = i * 4 + j, ((i + 1) % q) * 4 + j
            fs.append((a, b, b + 1, a + 1))
            e = [0, t, t + w, t + w + t]
            uv.append([(run, e[j]), (run + l, e[j]), (run + l, e[j + 1]), (run, e[j + 1])])
        run += l
    m.add(mat, vs, fs, uv, **k)
    if tail:
        i = max(range(q), key=lambda i: (-(u * hull[i].x + v * hull[i].y).y))
        p, o = hull[i], (u * hull[i].x + v * hull[i].y).normalized()
        b = c + u * p.x + v * p.y + o * (t + .002)
        s = o.cross(n)
        strip(m, mat, [b - s * w * .5, b + s * tail * .4 + o * .012, b + s * tail * .75 + o * tail * .3 - Z * tail * .15, b + s * tail * .9 + o * tail * .4 - Z * tail * .45], w, n, t=.002, curve=2)
    m.xf = old


def bandage(m, r, loc, mats, n=7, sub=1, core='cardboard', size=.62, dent=.08, scale=(1, 1, 1)):
    """A ball joint made of scraps: a crumpled core with patches stuck over it in every direction."""
    wad(m, core, r * .97, loc, sub, dent, scale=scale)
    f = Form([(r * math.sin(rad(a)), r * math.cos(rad(a)), r * math.cos(rad(a))) for a in (-75, -50, -25, 0, 25, 50, 75)])
    for i in range(n):
        a, z = i * 137.5, 1 - 2 * (i + .5) / n
        d = V((math.cos(rad(a)) * math.sqrt(1 - z * z), math.sin(rad(a)) * math.sqrt(1 - z * z), z))
        with m.at(loc, (Matrix.Diagonal(scale) if scale != (1, 1, 1) else Matrix.Identity(3)) @ to(d) @ rot(y=90) @ rot(x=m.rng.uniform(0, 180))):
            h, q = r * size * m.rng.uniform(.8, 1.1), math.degrees(size) * m.rng.uniform(.8, 1.15)
            wrap(m, mats[i % len(mats)], f, -h, h, 180 - q, 180 + q, r * .05 + .0025 * (i % 3), (0, 0, 0, 0), 3, 3, both=False)


def fissure(m, tree, p, d, l, w, n=6, mat='glow_amber', emit=.6, wander=40, off=.0014, forks=.35):
    """A glowing crack: walks over a surface from p, roughly along d."""
    p, nr, _, _ = tree.find_nearest(V(p))
    d = V(d)
    L = []
    for i in range(n + 1):
        d = (d - nr * d.dot(nr)).normalized()
        d = Matrix.Rotation(rad(m.rng.uniform(-wander, wander)), 3, nr) @ d
        k = w * math.sin(math.pi * min(1, (i + .35) / (n + .35)) ** .7) * m.rng.uniform(.6, 1.25)
        sd = d.cross(nr) * (k / 2 if 0 < i < n else .0004)
        L += [p - sd + nr * off, p + sd + nr * off]
        if 1 < i < n - 1 and m.rng.random() < forks:
            fissure(m, tree, p, Matrix.Rotation(rad(m.rng.choice((-1, 1)) * m.rng.uniform(40, 75)), 3, nr) @ d, l * .4, w * .6, max(2, n // 2), mat, emit * .8, wander, off, 0)
        q, nq, _, _ = tree.find_nearest(p + d * l / n)
        p, nr = q, nq
    m.add(mat, L, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)], emit=emit, smooth=False)


def envelope(m, mat, w, h, loc=(0, 0, 0), r=None, flap=.5, window=True, stamp=True, open_=8, t=.006, back=False, ink='rubber', slip='paper', red='paint_red', bevel=.0015):
    """Lies in xz and faces -y. back shows the side with the flap."""
    with m.at(loc, r):
        m.box(mat, (w, t, h), (0, t / 2, 0), bevel=bevel)
        if back:
            with m.at((0, -.0006, h / 2), rot(x=-open_)):
                o = [(-w / 2, 0), (0, -h * flap), (w / 2, 0)]
                m.prism(mat, o, .0016, (0, -.0016, 0), bevel=0)
        else:
            if window:
                decal(m, ink, w * .5, h * .3, (-w * .08, -.0006, -h * .12))
                decal(m, slip, w * .46, h * .25, (-w * .08, -.0011, -h * .12))
                lines(m, ink, w * .36, h * .2, 3, (-w * .08, -.0016, -h * .12), t=h * .025)
            if stamp:
                decal(m, slip, w * .17, h * .3, (w * .37, -.0006, h * .28))
                decal(m, red, w * .13, h * .23, (w * .37, -.0011, h * .28))


def rivets(m, mat, pts, r=.006, d=-Y, h=None, sides=6):
    """Low domed heads, sixteen triangles each, standing on their points and facing d."""
    q = to(d)
    for p in pts:
        m.lathe(mat, [(r, 0), (r * .62, h or r * .6)], p, q, sides=sides, smooth=False, caps=False)
        with m.at(p, q):
            z = h or r * .6
            m.add(mat, [(r * .62 * math.cos(rad(360 / sides * i)), r * .62 * math.sin(rad(360 / sides * i)), z) for i in range(sides)], [tuple(range(sides))], wear=.8)


def slab(m, mat, w, d, zs, scale, ch=.03, loc=(0, 0, 0), r=None, bevel=.006, **k):
    """Pressed steel: a rectangle with cut corners, w by d, taken up through zs with a (x, y) scale at each."""
    x, y = w / 2, d / 2
    o = [(x - ch, -y), (x, -y + ch), (x, y - ch), (x - ch, y), (-x + ch, y), (-x, y - ch), (-x, -y + ch), (-x + ch, -y)]
    vs, fs = [], []
    for i, (z, s) in enumerate(zip(zs, scale)):
        sx, sy, cy = (*s, 0) if len(s) == 2 else s
        vs += [(a * sx, b * sy + cy, z) for a, b in o]
        if i:
            fs += [((i - 1) * 8 + j, (i - 1) * 8 + (j + 1) % 8, i * 8 + (j + 1) % 8, i * 8 + j) for j in range(8)]
    fs += [tuple(reversed(range(8))), tuple(range(len(vs) - 8, len(vs)))]
    with m.at(loc, r):
        m.add(mat, vs, fs, bevel=bevel, sharp=24, **k)


def rod(m, mat, a, b, r, sides=10, bevel=0, r2=None, **k):
    """A straight cylinder between two points."""
    a, b = V(a), V(b)
    m.cyl(mat, r, (b - a).length, (a + b) / 2, to(b - a), sides=sides, bevel=bevel, rad2=r2, **k)


def bellows(m, mat, a, b, r, n=5, deep=.22, sides=12, r2=None):
    """A rubber gaiter between two points."""
    a, b = V(a), V(b)
    l, r2 = (b - a).length, r2 or r
    p = [(lerp(r, r2, i / (2 * n)) * (1 if i % 2 else 1 - deep), l * i / (2 * n)) for i in range(2 * n + 1)]
    m.lathe(mat, p, a, to(b - a), sides=sides, smooth=False)


def spring(m, mat, a, b, r, wire, turns=7, per=7, sides=4):
    a, b = V(a), V(b)
    q = to(b - a)
    l = (b - a).length
    n = turns * per
    m.tube(mat, [a + q @ V((r * math.cos(2 * math.pi * i / per), r * math.sin(2 * math.pi * i / per), l * i / n)) for i in range(n + 1)], wire, sides=sides, smooth_path=False)


# ---- previews --------------------------------------------------------------------------------------------------------
def _patch_materials():
    """Adds what the game's shader does and the kit's preview leaves out: grime from blue, emission from alpha, embers in char."""
    base = kit.material

    def material(name):
        if '~' + name in bpy.data.materials:
            return bpy.data.materials['~' + name]
        if CLAY:
            mt = bpy.data.materials.new('~' + name)
            mt.use_nodes = True
            mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.45, .44, .42, 1) if not name.startswith('glow') else (.9, .5, .1, 1)
            return mt
        mt = base(name)
        if name.startswith('glass'):                                     # clear, as in the game
            b = mt.node_tree.nodes['Principled BSDF']
            b.inputs['Transmission Weight'].default_value = 0
            b.inputs['Alpha'].default_value = .12
            mt.surface_render_method = 'BLENDED'
            return mt
        N, L = mt.node_tree.nodes, mt.node_tree.links
        b = N['Principled BSDF']
        at = next(n for n in N if n.type == 'ATTRIBUTE')
        sep = next(n for n in N if n.type == 'SEPARATE_COLOR' and n.inputs[0].links and n.inputs[0].links[0].from_node == at)
        g = N.new('ShaderNodeMix')
        g.data_type, g.blend_type = 'RGBA', 'MULTIPLY'
        L.new(sep.outputs['Blue'], g.inputs['Factor'])
        L.new(b.inputs['Base Color'].links[0].from_socket, g.inputs['A'])
        g.inputs['B'].default_value = (.44, .40, .36, 1)
        L.new(g.outputs['Result'], b.inputs['Base Color'])
        # Worn edges, broken up by noise and as strong as the game has them.
        row = re.search(r'^\t"%s": .*$' % name, open(os.path.join(kit.ROOT, 'src', 'world', 'mats.gd')).read(), re.M).group(0)
        k = re.search(r'"wear_amount": ([\d.]+)', row)
        c = re.search(r'"wear_color": Color\("(\w+)"\)', row)
        wear = next(n for n in N if n.type == 'MIX' and n.inputs['Factor'].links and n.inputs['Factor'].links[0].from_socket == sep.outputs['Red'])
        ns = N.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = 9
        q = N.new('ShaderNodeMath')
        q.operation = 'MULTIPLY_ADD'
        L.new(ns.outputs[0], q.inputs[0])
        q.inputs[1].default_value, q.inputs[2].default_value = 1.5, .15
        e = N.new('ShaderNodeMath')
        e.operation = 'MULTIPLY'
        L.new(sep.outputs['Red'], e.inputs[0])
        L.new(q.outputs[0], e.inputs[1])
        h = N.new('ShaderNodeMapRange')
        h.interpolation_type = 'SMOOTHSTEP'
        h.inputs['From Min'].default_value, h.inputs['From Max'].default_value = .35, .65
        h.inputs['To Max'].default_value = float(k.group(1)) if k else .7
        L.new(e.outputs[0], h.inputs[0])
        L.new(h.outputs[0], wear.inputs['Factor'])
        if c:
            wear.inputs['B'].default_value = (*((int(c.group(1)[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)), 1)
        if name == 'char':
            t = next(n for n in N if n.type == 'TEX_IMAGE' and n.image and '_n.' in n.image.name)
            h = N.new('ShaderNodeMapRange')
            h.interpolation_type = 'SMOOTHSTEP'
            h.inputs['From Min'].default_value, h.inputs['From Max'].default_value = .5, .71
            h.inputs['To Min'].default_value, h.inputs['To Max'].default_value = 1, 0
            L.new(t.outputs['Alpha'], h.inputs[0])
            q = N.new('ShaderNodeMath')
            q.operation = 'POWER'
            q.inputs[1].default_value = 2
            L.new(h.outputs[0], q.inputs[0])
            c = N.new('ShaderNodeMix')
            c.data_type = 'RGBA'
            c.inputs['A'].default_value, c.inputs['B'].default_value = (1, .13, .01, 1), (1, .62, .18, 1)
            L.new(q.outputs[0], c.inputs['Factor'])
            L.new(c.outputs['Result'], b.inputs['Emission Color'])
            s = N.new('ShaderNodeMath')
            s.operation = 'MULTIPLY'
            s.inputs[1].default_value = 1.2       # the game's mipmaps blur most of it away
            L.new(q.outputs[0], s.inputs[0])
            L.new(s.outputs[0], b.inputs['Emission Strength'])
        elif kit.DEFS[name]['emit']:
            s = N.new('ShaderNodeMath')
            s.operation = 'MULTIPLY'
            s.inputs[1].default_value = b.inputs['Emission Strength'].default_value
            L.new(at.outputs['Alpha'], s.inputs[0])
            L.new(s.outputs[0], b.inputs['Emission Strength'])
        return mt
    kit.material = material


GLOOM = [False]
CLAY = '--clay' in sys.argv


def _patch_shot():
    """The dark view: a dim lamp overhead and a cold spill from behind, about what a corridor gives."""
    base = kit.shot

    def shot(path, eye, aim, lens, res, samples, floor_z, size):
        s = bpy.context.scene
        w = s.world.node_tree.nodes['Background'].inputs[0]
        w.default_value = (.004, .005, .007, 1) if GLOOM[0] else (.16, .18, .21, 1)
        if not GLOOM[0]:
            return base(path, eye, aim, lens, res, samples, floor_z, size)
        render = bpy.ops.render.render
        base(path + '.tmp', eye, aim, lens, (8, 8), 1, floor_z, size)      # lays the floor and the camera
        os.remove(path + '.tmp.png') if os.path.exists(path + '.tmp.png') else None
        for i, (loc, e, c, a) in enumerate((((-.5, -1.6, 2.7), 16, (1, .9, .75), .5), ((1.2, 2.2, 2.3), 20, (.55, .72, 1), .8))):
            l = s.objects[f'_l{i}']
            l.data.energy, l.data.size, l.data.color = e, a, c
            l.location = V(loc) + V((0, 0, aim.z if floor_z is None else 0))
            l.rotation_euler = (V((0, 0, aim.z * .8)) - l.location).to_track_quat('-Z', 'Y').to_euler()
        s.objects['_l2'].data.energy = 0
        s.cycles.samples = samples
        s.render.resolution_x, s.render.resolution_y = res
        s.render.filepath = path
        render(write_still=True)
    kit.shot = shot


def main():
    _patch_materials()
    _patch_shot()
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shots, only = None, None
    if '--shots' in a:
        i = a.index('--shots')
        shots = a[i + 1]
        del a[i:i + 2]
        os.makedirs(shots, exist_ok=True)
    if '--only' in a:
        i = a.index('--only')
        only = a[i + 1].split(',')
        del a[i:i + 2]
    force = None
    if '--pose' in a:
        i = a.index('--pose')
        force = json.loads(a[i + 1])
        del a[i:i + 2]
    quick = '--quick' in a
    a = [q for q in a if q not in ('--quick', '--clay')]
    for name, f in P.items():
        if a and name not in a:
            continue
        kit.reset()
        m = Rig(name, 'enemies', seed=sum(map(ord, name)))
        opts = f(m) or {}
        m.finish(**{**opts.get('finish', {}), **({'rays': 6} if quick else {})})
        mats = sorted({q for p in m.parts.values() for q in p['mats']})
        print(f'  {len(mats)} materials: {" ".join(mats)}')
        for n in m.order:
            me, p = m.objects[n].data, m.parts[n]
            print(f'  {n:14s} parent {str(p["parent"]):12s} pivot ({p["pivot"].x:.3f}, {p["pivot"].y:.3f}, {p["pivot"].z:.3f}) tris {sum(len(q.vertices) - 2 for q in me.polygons):5d}  {" ".join(p["mats"])}')
        bb = [o.matrix_world @ v.co for o in m.objects.values() for v in o.data.vertices]
        print('  size', ' '.join(f'{k}[{min(v[i] for v in bb):.3f} {max(v[i] for v in bb):.3f}]' for i, k in enumerate('xyz')))
        if not shots:
            continue
        for k, v in opts.get('views', {}).items():
            if only and k not in only:
                continue
            v = dict(v)
            pose = v.pop('pose', None) or {}
            pose = force if pose and force else pose
            spread, dark = v.pop('spread', 0), v.pop('dark', False)
            save = {}
            for n, (x, y, z) in pose.items():
                o = m.objects[n]
                save[n] = o.rotation_euler.copy()
                o.rotation_euler = (rad(x), rad(y), rad(z))
            where = {}
            if spread:
                for n in m.order[1:]:
                    o = m.objects[n]
                    where[n] = o.location.copy()
                    o.location = o.location * (1 + spread)
            bpy.context.view_layer.update()
            GLOOM[0] = dark
            m.preview(os.path.join(shots, f'{name}_{k}.png'), **v)
            for n, e in save.items():
                m.objects[n].rotation_euler = e
            for n, e in where.items():
                m.objects[n].location = e
            bpy.context.view_layer.update()


def VIEWS(h, aim, pose, floor=True, z0=.55, more=None):
    """The standard set: low three-quarter, straight front, the pose from both sides, the back, blown apart, and ten metres off in the dark."""
    d = h * 1.75
    f = {'floor': floor}
    v = {
        'a': dict(eye=(.62 * d, -1.05 * d, z0 * h), aim=(0, 0, aim), lens=52, res=(900, 1000), **f),
        'b': dict(eye=(0, -1.45 * d, .62 * h), aim=(0, 0, aim), lens=62, res=(900, 1000), **f),
        'p': dict(eye=(-.55 * d, -1.25 * d, .42 * h), aim=(0, -.1 * h, aim), lens=46, res=(1000, 1000), pose=pose, **f),
        'q': dict(eye=(1.3 * d, -.35 * d, .6 * h), aim=(0, -.1 * h, aim), lens=46, res=(1000, 1000), pose=pose, **f),
        'c': dict(eye=(-.75 * d, 1.1 * d, .8 * h), aim=(0, 0, aim), lens=52, res=(900, 1000), **f),
        'x': dict(eye=(.45 * d, -1.7 * d, .6 * h), aim=(0, 0, aim), lens=46, res=(1100, 1000), spread=.55, floor=False),
        'far': dict(eye=(0, -10, 1.65), aim=(0, 0, aim), lens=150, res=(560, 700), dark=True, **f),
    }
    v.update(more or {})
    return v


# ---- returned mail ---------------------------------------------------------------------------------------------------
def parcel(m, size, loc, r=None, mat='cardboard', dent=.012, tape=True, twine=False, tag=True, face='-y', cuts=(1, 1, 1)):
    """A battered parcel: tape over the seam, string both ways, a label on one side."""
    x, y, z = size
    with m.at(loc, r):
        grid_box(m, mat, size, cuts, dent, bevel=.006)
        if tape:
            m.box('rubber', (x * .17, y + .006, z + .006), (x * .04, 0, 0), bevel=0)
        if twine:
            m.box('bone_paper', (x + .012, .006, z + .012), (0, y * .22, 0), bevel=0)
            m.box('bone_paper', (.006, y + .012, z + .012), (-x * .27, 0, 0), bevel=0)
        if tag:
            f = {'-y': (rot(), y, x, z), 'y': (rot(z=180), y, x, z), 'x': (rot(z=90), x, y, z), '-x': (rot(z=-90), x, y, z), 'z': (rot(x=-90), z, x, y)}[face]
            with m.at((0, 0, 0), f[0]):
                w, h = min(f[2] * .52, .13), min(f[3] * .5, .085)
                with m.at((-f[2] * .14, -f[1] / 2 - dent * .7, 0), rot(y=m.rng.uniform(-9, 9))):
                    m.box('paper', (w, .0025, h), bevel=0)
                    decal(m, 'paint_red', w * .9, h * .16, (0, -.0018, h * .34))
                    lines(m, 'rubber', w * .8, h * .55, 3, (0, -.0018, -h * .12), t=h * .07)


def tatters(m, mat, f, z, n, size, a0=0, a1=360, down=1, lift=.004, flare=.03):
    """Torn corners of paper around a Form, like feathers."""
    for i in range(n):
        a = lerp(a0, a1, (i + m.rng.uniform(.2, .8)) / n)
        w = m.rng.uniform(.7, 1.2) * size
        r = (f.sec(z)[1] + f.sec(z)[2]) / 2
        da = math.degrees(w / r) / 2
        h = w * m.rng.uniform(.9, 1.4) * down
        p = [f.at(z, a - da, lift), f.at(z, a + da, lift), f.at(z + h, a + m.rng.uniform(-.7, .7) * da, lift + flare * m.rng.uniform(.4, 1.3))]
        q = f.at(z + h * .4, a, lift + flare * .35 + .006)
        n_ = f.normal(z, a) * .002
        v = [p[0], p[1], p[2], q, p[0] - n_, p[1] - n_, p[2] - n_ * .5, q - n_ * 2]
        fs = [(0, 1, 3), (1, 2, 3), (2, 0, 3), (5, 4, 7), (6, 5, 7), (4, 6, 7)]
        k = (V(v[fs[0][1]]) - V(v[fs[0][0]])).cross(V(v[fs[0][2]]) - V(v[fs[0][0]])).dot(n_)
        m.add(mat, v, fs if k > 0 else [x[::-1] for x in fs])


@enemy
def returned_mail(m):
    R = m.rng
    tz = rot(x=22)
    base = V((0, .12, .54))

    # Hips: a sack of kraft, taped shut.
    with m.part('hips', (0, .12, .52)):
        f = Form([(.385, .06, .06, 0, .1), (.42, .13, .11, 0, .105), (.49, .175, .14, 0, .115), (.57, .165, .135, 0, .12), (.62, .12, .10, 0, .12)], crumple=.03, seed=3)
        loft(m, 'cardboard', f, 12, sm=False)
        for a, mat in ((-92, 'envelope'), (-20, 'cardboard'), (205, 'paper'), (80, 'envelope')):
            wrap(m, mat, f, .40, .60, a - 38, a + 38, .012, (.03, .05, .0, .0), 3, 3)
        with m.at((.012, -.045, .47), rot(x=-14, y=6)):
            envelope(m, 'envelope', .17, .13, back=True, open_=16, flap=.62)
        cinch(m, 'rubber', (0, .12, .555), (.05, .06, 1), .034, tail=.09)
        cinch(m, 'bone_paper', (0, .12, .49), (-.12, 0, 1), .006, .005)

    # Torso: a burst sack bent double under everything it was sent back with.
    with m.part('torso', base, 'hips'):
        with m.at(base, tz):
            f = Form([(-.05, .10, .09), (.05, .165, .14, 0, .0), (.24, .25, .20, 0, .005), (.42, .30, .225, 0, .015), (.56, .285, .215, 0, .02), (.67, .19, .15, 0, .02), (.71, .07, .06, 0, .02)], crumple=.045, freq=7, seed=11)
            loft(m, 'cardboard', f, 16, sm=False, zs=[-.05, .05, .15, .25, .35, .45, .55, .63, .69, .71])
            # Overlapping envelopes on the chest and belly.
            for z, a, w, h, mat, rr in ((.13, -112, .19, .13, 'envelope', 9), (.16, -62, .17, .12, 'paper', -12), (.29, -128, .20, .14, 'cardboard', -8), (.31, -72, .23, .155, 'envelope', 7), (.44, -108, .22, .15, 'envelope', -5), (.47, -55, .19, .13, 'cardboard', 14), (.45, -150, .18, .13, 'paper', 16)):
                p, n = f.at(z, a, .016), f.normal(z, a)
                with m.at(p, to(Z, front=n) @ rot(y=rr)):
                    envelope(m, mat, w, h, back=R.random() < .5, open_=R.uniform(6, 22), stamp=True)
            for i, (z, a, d) in enumerate(((.02, 40, .19), (.0, 95, .2), (.03, 150, .18), (.05, -10, .2), (.06, 190, .2))):
                wrap(m, ('envelope', 'cardboard', 'paper')[i % 3], f, z, z + d, a - 34, a + 34, .008 + .008 * (i % 2), (.03, .02, 0, .02), 3, 2, shear=.02)
            # The load on its back.
            parcel(m, (.40, .20, .27), (.0, .20, .47), rot(x=4, y=4), face='y', twine=True, cuts=(2, 1, 2))
            parcel(m, (.29, .19, .17), (-.05, .15, .69), rot(x=-14, y=-9, z=5), 'envelope', face='z', dent=.018, cuts=(2, 1, 1))
            parcel(m, (.17, .17, .15), (.17, .12, .655), rot(x=-8, y=22, z=-12), face='y', dent=.016)
            parcel(m, (.27, .15, .17), (.03, .185, .25), rot(x=12, y=-6), 'paper', face='y')
            parcel(m, (.15, .15, .20), (.225, .14, .42), rot(y=7, z=-24), 'envelope', twine=True, face='x')
            parcel(m, (.14, .16, .17), (-.225, .13, .43), rot(y=-10, z=20), face='-x')
            cinch(m, 'rubber', (0, .04, .42), (.62, .05, .78), .042, .004)
            cinch(m, 'rubber', (0, .04, .42), (-.62, .05, .78), .042, .004, tail=.1)
            cinch(m, 'rubber', (0, .04, .2), (0, -.1, 1), .036, .004)
            cinch(m, 'bone_paper', (0, .05, .33), (.10, .1, 1), .006, .006)
            cinch(m, 'bone_paper', (0, .05, .53), (-.08, .16, 1), .006, .006)
            # Post it never delivered, poking out of the straps.
            for (x, y, z), (rx, ry, rz), mat, w, h in (((-.13, .10, .80), (-18, 14, 8), 'paper', .15, .11), ((.07, .10, .77), (-30, -22, -10), 'paper', .14, .10), ((.29, .06, .62), (8, 34, -60), 'envelope', .14, .10), ((-.30, .04, .60), (-6, -30, 58), 'paper', .15, .10), ((.15, .29, .30), (25, 12, 170), 'paper', .15, .1), ((-.14, .30, .34), (20, -14, 184), 'envelope', .14, .1)):
                with m.at((x, y, z), rot(x=rx, y=ry, z=rz)):
                    envelope(m, mat, w, h, window=False, bevel=0)
            # Collars that hide the shoulder and neck joints.
            for s in (-1, 1):
                with m.at((s * .235, -.02, .53), to((s, -.08, .12))):
                    g = Form([(0, .15, .15), (.05, .152, .15), (.10, .135, .135)], crumple=.02, seed=s * 7)
                    loft(m, 'cardboard', g, 11, sm=False)
                    for i in range(7):
                        wrap(m, ('paper', 'envelope', 'cardboard')[i % 3], g, .0, .115, i * 51 - 32, i * 51 + 32, .005 + .008 * (i % 3), (0, 0, R.uniform(0, .04), R.uniform(0, .04)), 3, 2)
            with m.at((0, -.10, .60), to((0, -.8, .55))):
                g = Form([(0, .15, .13), (.06, .13, .115), (.09, .105, .095)], crumple=.02, seed=5)
                loft(m, 'cardboard', g, 11, sm=False)
                tatters(m, 'envelope', g, .07, 7, .06, flare=.03)

    # Head: a parcel somebody dropped, with the verdict stamped across it.
    nk = V((0, -.26, 1.05))
    with m.part('head', nk, 'torso'):
        wad(m, 'cardboard', .088, nk, 1)
        with m.at((0, -.30, 1.07), to((0, -1, .15))):
            loft(m, 'envelope', Form([(-.02, .08, .07), (.02, .095, .085), (.04, .08, .07), (.07, .10, .09), (.10, .09, .08)], crumple=.012), 10, sm=False)
        with m.at((0, -.455, 1.125), rot(x=3, y=-2.5)):
            grid_box(m, 'cardboard', (.36, .27, .19), (4, 3, 3), .028, 5, bevel=.007)
            m.box('rubber', (.335, .245, .012), (0, 0, -.094), bevel=0)
            m.box('rubber', (.062, .272, .19), (.03, .004, .008), bevel=.002)          # tape over the top
            with m.at((-.03, .02, .102), rot(x=-4, z=7)):
                m.box('paper', (.25, .19, .016), bevel=.003)                              # white slip, as in the old sprite
                decal(m, 'paint_red', .06, .04, (.075, -.05, .0085), rot(x=-90))
                lines(m, 'rubber', .1, .06, 4, (-.04, -.04, .0085), rot(x=-90), t=.004)
            with m.at((.182, .0, -.005), rot(z=90)):
                envelope(m, 'paper', .16, .1, (0, 0, 0), rot(y=-8), bevel=0)
            # The slab.
            with m.at((0, -.150, .008), rot(x=-3, y=-2)):
                w, h = .41, .225
                m.box('paint_red', (w - .03, .03, h - .03), (0, .004, 0), bevel=.003)
                for s in (-1, 1):
                    m.box('paint_red', (w, .042, .022), (0, 0, s * (h / 2 - .011)), bevel=.004, wear=0)
                    m.box('paint_red', (.022, .042, h - .042), (s * (w / 2 - .011), 0, 0), bevel=.004, wear=0)
                label(m, 'paper', 'RETURN', .052, (0, -.0118, -.022), rot(y=1), spacing=1.05, font='Inter.woff2')
                label(m, 'paper', 'TO SENDER', .026, (0, -.0118, -.071), spacing=1.05)
                # Eyes: two holes punched through, and something behind them.
                for s in (-1, 1):
                    with m.at((s * .09, -.0125, .054), rot(y=s * 17)):
                        o = [(-.05, -.006), (-.028, -.019), (.008, -.016), (.034, -.020), (.052, .002), (.03, .013), (.0, .021), (-.03, .012)]
                        m.add('rubber', [(x, 0, z) for x, z in o], [tuple(range(8))])
                        for i in range(8):
                            (x0, z0), (x1, z1) = o[i], o[(i + 1) % 8]
                            q = 1.0 + R.uniform(.25, .75)
                            mx, mz = (x0 + x1) / 2 * q, (z0 + z1) / 2 * q
                            v = [(x0, .001, z0), (x1, .001, z1), (mx, -R.uniform(.012, .026), mz), ((x0 + x1) / 2 * 1.25, .001, (z0 + z1) / 2 * 1.35)]
                            m.add('paint_red', v, [(0, 1, 2), (1, 3, 2), (3, 0, 2)], wear=.9)
                        m.ball('glow_red', .011, (s * -.004, .002, -.001), scale=(1.5, .5, .8), seg=8, rings=4)
            # Upper teeth: the torn edge of the box.
            for i in range(9):
                x = -.155 + .31 * i / 8
                l = R.uniform(.025, .055)
                m.prism('cardboard' if i % 3 else 'paper', [(-.021, 0), (R.uniform(-.008, .008), -l), (.021, 0)], .004, (x, -.128, -.088), rot(x=R.uniform(-6, 10)), bevel=0)
            for s in (-1, 1):
                for i in range(4):
                    m.prism('cardboard', [(-.027, 0), (R.uniform(-.01, .01), -R.uniform(.02, .04)), (.027, 0)], .004, (s * .172, -.10 + .055 * i, -.088), rot(z=90), bevel=0)

    with m.part('jaw', (0, -.335, 1.005), 'head'):
        wad(m, 'cardboard', .04, (0, -.335, 1.005), 1, scale=(3.0, 1, 1))
        with m.at((0, -.455, .985), rot(x=5, y=-2)):
            grid_box(m, 'cardboard', (.335, .25, .014), (3, 3, 1), .012, bevel=.003)
            m.box('rubber', (.31, .23, .006), (0, .003, .012), bevel=0)
            o = [(-.168, 0), (.168, 0), (.168, .035)]
            n = 8
            for i in range(n):
                x = .168 - .336 * (i + .5) / n
                o += [(x + .008, R.uniform(.042, .072)), (x - .014, R.uniform(.018, .034))]
            o[-1] = (-.168, .03)
            m.prism('cardboard', o, .006, (0, -.128, 0), rot(x=12), bevel=0)
            for s in (-1, 1):
                o = [(-.12, 0), (.12, 0), (.12, .02), (.09, .036), (.06, .02), (.02, .044), (-.02, .022), (-.06, .05), (-.09, .026), (-.12, .045)]
                m.prism('cardboard', o, .006, (s * .168, 0, 0), rot(z=90, x=0) if s < 0 else rot(z=90), bevel=0)
            # A tongue of demands.
            strip(m, 'paper', [(.0, .08, .02), (.015, -.03, .035), (.03, -.12, .042), (.045, -.175, .008), (.04, -.185, -.055), (.02, -.165, -.09)], .095, X, .002, curve=3)
            strip(m, 'paint_red', [(.0, .08, .0225), (.015, -.03, .0375), (.03, -.1215, .0445), (.0465, -.1775, .009), (.0418, -.1875, -.052)], .02, X, .002, curve=3)
            m.box('paper', (.12, .08, .003), (-.09, -.05, .03), rot(x=9, y=-12, z=24), bevel=0)
            m.box('envelope', (.11, .08, .004), (.10, .0, .03), rot(x=-9, y=14, z=-31), bevel=0)

    for side, s in (('l', 1), ('r', -1)):
        S, E, W, H = V((s * .335, -.10, 1.03)), V((s * .475, -.03, .625)), V((s * .47, -.20, .285)), V((s * .445, -.265, .03))
        with m.part('arm_' + side, S, 'torso'):
            bandage(m, .124, S, ('envelope', 'cardboard', 'paper'), 8, 1, dent=.05)
            L = (E - S).length
            with m.at(S, to(E - S, front=-Y)):
                f = Form([(.02, .098, .10), (.12, .112, .108), (.24, .094, .092), (.34, .08, .08), (L - .035, .088, .085)], crumple=.022, seed=20 + s)
                loft(m, 'cardboard', f, 12, sm=False)
                for k, (z0, a, d, mat) in enumerate(((.05, 200 if s > 0 else -20, .15, 'paper'), (.14, -80, .14, 'envelope'), (.17, 100, .15, 'paper'), (.27, 20, .11, 'envelope'), (.26, 190, .12, 'paper'))):
                    q = R.uniform(30, 55)
                    wrap(m, mat, f, z0, z0 + d, a - q, a + q, .006 + .008 * (k % 3), [R.uniform(0, .05) if R.random() < .55 else 0 for _ in range(4)], 3, 2, shear=R.uniform(-.03, .03))
                # A cuff that the elbow turns inside.
                g = Form([(L - .10, .084, .082), (L - .03, .098, .094), (L + .012, .104, .10)], crumple=.012, seed=s)
                loft(m, 'envelope', g, 11, sm=False, caps=False)
                loft(m, 'rubber', Form([(L - .02, .06, .06), (L + .0, .092, .088)]), 11, sm=False, caps=False)
                tatters(m, 'paper', g, L - .02, 6, .06, flare=.03)
                cinch(m, 'rubber', (0, 0, L - .115), (.1, .06, 1), .026, hug=f, gap=.024)
                cinch(m, 'rubber', (0, 0, .15), (-.18, .1, 1), .03, tail=.07, hug=f, gap=.024)
                cinch(m, 'bone_paper', (0, 0, .225), (.2, .1, 1), .006, .005, hug=f, gap=.024)
            # A parcel strapped on for a pauldron.
            parcel(m, (.17, .19, .11), S + V((s * .055, .0, .10)), rot(y=s * 30, x=8), 'cardboard' if s > 0 else 'envelope', face='z', twine=True)

        with m.part('fore_' + side, E, 'arm_' + side):
            bandage(m, .088, E, ('cardboard', 'envelope', 'paper'), 7)
            L = (W - E).length
            with m.at(E, to(W - E, front=-Y)):
                f = Form([(.02, .068, .068), (.10, .094, .09), (.20, .122, .112), (.30, .112, .10), (L, .078, .07)], crumple=.02, seed=30 + s)
                loft(m, 'cardboard', f, 12, sm=False)
                k = 0
                for z0, d in ((.07, .15), (.16, .16), (.25, .125)):
                    for j in range(4):
                        a = j * 90 + k * 41 + s * 15
                        k += 1
                        wrap(m, 'paper' if (j + k) % 4 else 'envelope', f, z0 + R.uniform(-.01, .01), z0 + d, a - 50, a + 50, .005 + .008 * (j % 2) + (.012 if .1 < z0 < .2 else 0), [R.uniform(.015, .055) if R.random() < .5 else 0 for _ in range(4)], 4, 2, shear=R.uniform(-.035, .035))
                cinch(m, 'rubber', (0, 0, .115), (.12, .1, 1), .026, hug=f, gap=.03)
                cinch(m, 'rubber', (0, 0, .235), (-.1, .06, 1), .032, tail=.08, hug=f, gap=.036)
                cinch(m, 'rubber', (0, 0, L - .03), (.0, .1, 1), .028, hug=f, gap=.024)
                p = f.at(.19, -90, .024)
                with m.at(p, to(-Z, front=-Y) @ rot(y=8)):
                    envelope(m, 'paper', .13, .085, bevel=0)
            with m.at(W, to(H - W, front=(-s * .35, -1, 0))):
                f = Form([(-.03, .07, .062), (.03, .088, .058), (.10, .095, .05), (.125, .075, .036)], pw=2.6, crumple=.012, seed=40 + s)
                loft(m, 'envelope', f, 12, sm=False)
                wrap(m, 'paper', f, -.01, .10, -150, -30, .006, (0, .02, .02, .03), 4, 3)
                wrap(m, 'paper', f, -.01, .09, 35, 150, .006, (.02, 0, .03, .0), 4, 3)
                cinch(m, 'rubber', (0, 0, .045), (.12, 0, 1), .022, hug=f, gap=.024)
                m.box('envelope', (.15, .05, .05), (0, .012, .118), rot(x=12), bevel=.008)
                decal(m, 'paper', .11, .07, (0, .055, .07), rot(z=180, x=6))
                decal(m, 'paint_red', .05, .05, (0, .0562, .072), rot(z=180, x=6, y=20))
                for x, l, w in ((-.066, .95, .044), (-.004, 1.1, .05), (.060, 1.0, .046)):
                    p = [(x, -.012, .085), (x * 1.35, -.062, .13), (x * 1.6, -.094, .188 * l), (x * 1.55, -.078, .245 * l), (x * 1.3, -.030, .272 * l)]
                    claw(m, 'cardboard', p[2:], w * .92, -X, taper=[.86, .5, .04])
                    claw(m, 'paper', [V(q) + V((0, -.005, -.004)) for q in p[:4]], w * 1.12, -X, taper=[1, 1.06, .9, .42], t=.05, curve=2)
                for x in (-.066, -.004, .060):
                    m.box('paper', (.05, .03, .05), (x * 1.08, -.052, .088), rot(x=-30), bevel=0)
                    m.box('rubber', (.053, .034, .012), (x * 1.08, -.052, .088), rot(x=-30), bevel=0)
                x = .085 * s                                         # the thumb, on the inside
                p = [(x, .012, .02), (x * 1.75, -.02, .06), (x * 2.0, -.075, .13), (x * 1.55, -.12, .19), (x * .9, -.125, .225)]
                claw(m, 'cardboard', p[2:], .042, Y * s, taper=[.86, .5, .04])
                claw(m, 'paper', [V(q) + V((x * .06, 0, -.003)) for q in p[:4]], .05, Y * s, taper=[1, 1.05, .9, .42], t=.05, curve=2)

        S, K, A = V((s * .15, .10, .47)), V((s * .195, -.045, .285)), V((s * .19, .065, .10))
        with m.part('leg_' + side, S, 'hips'):
            bandage(m, .102, S, ('cardboard', 'envelope'), 6)
            L = (K - S).length
            with m.at(S, to(K - S, front=-Y)):
                f = Form([(.0, .098, .10), (.08, .11, .115), (.17, .094, .095), (L, .078, .08)], crumple=.018, seed=50 + s)
                loft(m, 'cardboard', f, 11, sm=False)
                wrap(m, 'envelope', f, .04, .18, -140, -40, .008, (.03, 0, .0, .04), 3, 2)
                wrap(m, 'paper', f, .06, .2, 100, 200, .008, (.03, 0, .03, .0), 3, 2)
                wrap(m, 'envelope', f, .05, .19, -30, 60, .007, (.0, .03, .03, .0), 3, 2)
                cinch(m, 'rubber', (0, 0, .125), (.1, .1, 1), .028, hug=f, gap=.024)
                cinch(m, 'rubber', (0, 0, .2), (-.1, 0, 1), .022, hug=f, gap=.024)
        with m.part('shin_' + side, K, 'leg_' + side):
            bandage(m, .083, K, ('envelope', 'paper', 'cardboard'), 7)
            L = (A - K).length
            with m.at(K, to(A - K, front=-Y)):
                f = Form([(.0, .076, .078), (.07, .084, .088), (.15, .066, .068), (L + .01, .058, .06)], crumple=.014, seed=60 + s)
                loft(m, 'cardboard', f, 11, sm=False)
                wrap(m, 'envelope', f, .05, .17, -150, -30, .006, (.0, .03, .02, .0), 3, 2)
                wrap(m, 'paper', f, .03, .17, 60, 170, .006, (.0, .03, .0, .03), 3, 2)
                cinch(m, 'rubber', (0, 0, .075), (.1, -.1, 1), .024, hug=f, gap=.024)
                cinch(m, 'rubber', (0, 0, .165), (-.1, 0, 1), .024, hug=f, gap=.024)
        with m.part('foot_' + side, A, 'shin_' + side):
            wad(m, 'cardboard', .066, A, 1, dent=.08)
            with m.at((s * .20, -.02, .043), rot(z=s * 9)):
                grid_box(m, 'envelope', (.155, .24, .082), (2, 3, 1), .012, bevel=.008, taper=(.72, .74))
                m.box('paper', (.165, .10, .078), (0, -.045, .003), bevel=.004, taper=(.78, .9))
                m.box('rubber', (.168, .028, .086), (0, .028, .001), bevel=.002, taper=(.76, 1))
                for x in (-.052, 0, .052):
                    claw(m, 'cardboard', [(x, -.09, .005), (x * 1.15, -.135, .022), (x * 1.25, -.175, .005), (x * 1.25, -.195, -.036)], .046, X, taper=[1, 1, .7, .05], curve=2)
    pose = {'torso': (-28, 0, 10), 'head': (12, 0, -14), 'jaw': (38, 0, 0), 'arm_l': (-105, 0, 25), 'fore_l': (-35, 0, 0), 'arm_r': (-20, -35, 0), 'fore_r': (-60, 0, 0),
            'leg_l': (-35, 0, 0), 'shin_l': (30, 0, 0), 'leg_r': (25, 0, 0), 'shin_r': (20, 0, 0), 'foot_r': (-20, 0, 0)}
    return {'views': VIEWS(1.35, .72, pose, more={'k': dict(eye=(.9, -1.3, .55), aim=(.45, -.2, .4), lens=60, res=(900, 900)), 'h': dict(eye=(.35, -1.6, .95), aim=(0, -.4, 1.05), lens=60, res=(900, 800))})}


# ---- desk warden -----------------------------------------------------------------------------------------------------
def CLEAN(w, h):
    """UVs for a patch of white paint without a chip in it."""
    return [(0, 0), (w * .1, 0), (w * .1, h * .1), (0, h * .1)]


def mark(m, mat, s, loc, r=None, t=.004):
    """The company mark: three roof chevrons over a square. s is its width."""
    with m.at(loc, r):
        for i in range(3):
            z, h, w = s * (.12 + .27 * i), s * .16, s / 2
            m.prism(mat, [(-w, z), (0, z + w * .62), (w, z), (w, z + h), (0, z + w * .62 + h), (-w, z + h)], t, (0, -t, 0), bevel=0)
        m.box(mat, (s * .34, t, s * .30), (0, -t / 2, -s * .10), bevel=0)


@enemy
def desk_warden(m):
    B, G, C, W, K, R_ = 'paint_black', 'gunmetal', 'chrome', 'paint_white', 'rubber', 'paint_red'
    side_on = rot(y=90)

    # Hips: the tilt mechanism off an office chair, with its tension knob.
    with m.part('hips', (0, 0, .96)):
        slab(m, B, .27, .23, [.895, .925, .985, 1.0], [(.84, .76), (1, 1), (1, 1), (.9, .86)], .035)
        m.box(G, (.17, .255, .045), (0, 0, .950), bevel=.005)
        m.cyl(G, .030, .40, (0, 0, .925), side_on, sides=12, bevel=0)
        for s in (-1, 1):
            m.cyl(B, .070, .036, (s * .070, 0, .925), side_on, sides=12, bevel=.006)
        m.lathe(K, [(.014, .09), (.014, .038), (.030, .038), (.040, .030), (.038, .006), (.026, 0)][::-1], (0, -.07, .815), sides=10, smooth=False)      # tension knob
        rod(m, C, (.06, -.11, .945), (.19, -.155, .93), .0065, 6)                                                                                         # height lever
        m.box(K, (.075, .026, .013), (.215, -.163, .927), rot(z=-18), bevel=.004)
        rivets(m, C, [(x, -.1275, .950) for x in (-.065, .065)], .008)
        m.cyl(G, .062, .024, (0, 0, 1.006), sides=16, bevel=0)

    # Torso: a hollow shell with a loudspeaker for a chest.
    with m.part('torso', (0, 0, 1.03), 'hips'):
        bellows(m, K, (0, .0, .985), (0, .0, 1.12), .080, 3, sides=13)
        for x, y in ((-.11, .03), (.105, .045), (.09, -.055)):                                                                                            # what hangs out of it
            m.tube(K, [(x, y, 1.13), (x * 1.2, y * 1.3, 1.07), (x * .9, y, 1.02), (x * .55, y * .6, 1.0)], .010, sides=5, res=2, caps=False)
        slab(m, B, .54, .31, [1.105, 1.125, 1.30, 1.475, 1.525, 1.545], [(.72, .80), (.78, .87), (.93, 1), (1, 1), (.88, .82), (.70, .64)], .055, bevel=.006)
        m.box(K, (.34, .21, .012), (0, 0, 1.103), bevel=0)
        with m.at((0, -.153, 1.305), rot(x=2)):                                                                                                           # front plate
            slab(m, B, .40, .034, [-.18, -.165, .165, .185], [(.84, .8), (.89, 1), (1, 1), (.94, .8)], .014, bevel=.005)
            m.box(K, (.300, .008, .215), (0, -.0165, -.050), bevel=0)
            m.box('perforated', (.282, .006, .198), (0, -.0195, -.050), bevel=0, uvscale=1.45)
            for s in (-1, 1):
                m.box(G, (.020, .018, .235), (s * .150, -.021, -.050), bevel=0)
                m.box(G, (.320, .018, .020), (0, -.021, -.050 + s * .110), bevel=.004)
            for i in (-1, 0, 1):
                m.box(G, (.284, .007, .007), (0, -.0265, -.050 + i * .050), bevel=0, wear=.5)
            rivets(m, C, [(s * .150, -.030, -.050 + t * .110) for s in (-1, 1) for t in (-1, 1)], .0065)
            mark(m, R_, .070, (-.115, -.0175, .100))
            # The badge. He kept it on.
            with m.at((.085, -.0185, .127), rot(y=-3)):
                m.box(G, (.150, .006, .053), (0, 0, 0), bevel=0)
                m.add(W, [(-.07, -.006, -.0215), (.07, -.006, -.0215), (.07, -.006, .0215), (-.07, -.006, .0215)], [(0, 1, 2, 3)], [CLEAN(.14, .043)])
                decal(m, R_, .140, .007, (0, -.0067, .0175))
                label(m, K, 'R. OKAFOR', .0175, (0, -.0068, -.004), res=2)
            for i in range(3):
                decal(m, K, .07, .005, (.055, -.0177, .090 - i * .009))
            m.cyl(G, .014, .014, (.135, -.022, .080), rot(x=90), sides=10, bevel=0)
        for s in (-1, 1):
            for i in range(3):
                m.box(B, (.016, .17, .022), (s * (.232 + .010 * i), .0, 1.205 + i * .062), rot(y=s * 5), bevel=0, wear=.45)
            m.cyl(B, .088, .06, (s * .278, 0, 1.42), side_on, sides=12, bevel=.008)
            m.cyl(G, .064, .025, (s * .312, 0, 1.42), side_on, sides=14, bevel=0)
        m.lathe(B, [(.110, 0), (.122, .008), (.114, .034), (.096, .040), (.084, .006)], (0, .010, 1.535), sides=18, caps=False)
        m.cyl(K, .088, .004, (0, .010, 1.545), sides=14, bevel=0)
        with m.at((0, .150, 1.30), rot(z=180)):                                                                                                           # the back door
            slab(m, B, .36, .04, [-.165, -.15, .15, .165], [(.94, .8), (1, 1), (1, 1), (.94, .8)], .014, bevel=0)
            m.box(K, (.22, .004, .13), (0, -.020, -.05), bevel=0)
            for i in range(5):
                m.box(G, (.22, .012, .012), (0, -.024, -.05 + .026 * (i - 2)), rot(x=28), bevel=0, wear=.4)
            m.box(R_, (.12, .008, .022), (0, -.022, .095), bevel=.003)
            for s in (-1, 1):
                m.cyl(G, .009, .05, (.188, -.006, s * .10), sides=8, bevel=0)
            m.box(G, (.014, .014, .09), (-.14, -.046, .07), bevel=.004)
            for q in (.035, .105):
                m.box(G, (.012, .035, .012), (-.14, -.030, q), bevel=0)
            m.tube(K, [(.10, -.01, -.13), (.13, -.08, -.17), (.05, -.115, -.22), (-.07, -.10, -.20), (-.11, -.02, -.14)], .013, sides=5, res=3, caps=False)

    # Head: a desk lamp. The bulb is the part that looks at you.
    nk = V((0, .010, 1.555))
    tilt = rot(x=90 + 8)
    hp = V((0, .060, 1.712))                                         # back of the shade
    with m.part('head', nk, 'torso'):
        m.ball(G, .052, nk, seg=12, rings=6)
        el = V((0, .125, 1.650))
        for s in (-1, 1):
            rod(m, G, nk + V((s * .023, .005, .01)), el + V((s * .023, 0, 0)), .010, 6)
            rod(m, G, el + V((s * .034, 0, 0)), hp + V((s * .034, -.02, .02)), .010, 6)
            m.cyl(B, .030, .014, el + V((s * .034, 0, 0)), side_on, sides=12, bevel=.003)
        m.cyl(G, .016, .10, el, side_on, sides=8, bevel=0)
        spring(m, C, nk + V((0, .015, .025)), el + V((0, -.012, -.012)), .011, .003, 5, 6, 3)
        m.tube(K, [nk + V((.04, .03, -.02)), (.062, .13, 1.58), (.055, .175, 1.66), (.03, .14, 1.735), (.012, .09, 1.73)], .0075, sides=5, res=3, caps=False)
        with m.at(hp, tilt):                                         # local z now runs forward along the shade
            m.lathe(B, [(0, -.050), (.034, -.050), (.056, -.042), (.064, -.01), (.066, .035), (.080, .056), (.106, .098), (.136, .150), (.155, .205), (.161, .236)], sides=20, caps=False)
            m.lathe(G, [(.161, .234), (.169, .240), (.170, .249), (.160, .254), (.151, .247)], sides=20, caps=False, wear=.75)
            m.lathe(W, [(.152, .248), (.146, .200), (.126, .148), (.094, .096), (.066, .062)], sides=20, caps=False)
            m.lathe(R_, [(.0668, .004), (.0685, .007), (.0685, .028), (.0668, .031)], sides=16, caps=False)
            for i in range(8):                                      # cooling slots
                with m.at((0, 0, 0), rot(z=45 * i + 22)):
                    m.box(K, (.006, .012, .024), (.0635, 0, -.016), bevel=0)
            m.cyl(G, .017, .022, (0, 0, -.058), sides=8, bevel=0)
            m.cyl(G, .032, .05, (0, 0, .085), sides=12, bevel=0)
            for a in (0, 90):                                        # wire guard over the bulb
                q = rot(z=a + 45)
                m.tube(G, [q @ V(p) for p in ((-.154, 0, .246), (-.085, 0, .272), (.085, 0, .272), (.154, 0, .246))], .004, sides=4, res=3, caps=False)
            m.ring(G, .078, .0036, (0, 0, .274), sides=16, seg=4)
        m.box(G, (.055, .038, .045), hp + V((0, -.03, .058)), bevel=.006)
    lens = hp + tilt @ V((0, 0, .155))
    with m.part('eye', lens, 'head'):
        with m.at(lens, tilt):
            m.ball('glow_amber', .062, (0, 0, .012), seg=12, rings=7)
            m.lathe('glow_amber', [(.126, .010), (.098, -.034), (.05, -.056)], sides=16, caps=False, emit=.22)

    for side, s in (('l', 1), ('r', -1)):
        S, E = V((s * .365, 0, 1.42)), V((s * .385, 0, 1.105))
        with m.part('arm_' + side, S, 'torso'):
            m.cyl(G, .058, .085, S, side_on, sides=14, bevel=0)
            # Shoulder pad: white enamel over a black lame, open below and on the inside so the arm can swing.
            f = Form([(-.105, .100, .128, s * .030), (-.085, .106, .134, s * .030), (-.02, .104, .132, s * .026), (.045, .092, .114, s * .018), (.090, .066, .080, s * .010), (.112, .030, .036, s * .004)], pw=2.7)
            with m.at(S, rot(y=s * 7)):
                loft(m, W, f, 16, caps=False)
                m.add(W, [f.at(.112, 20 * i) for i in range(18)], [tuple(range(18))], smooth=True)
                g = Form([(-.150, .088, .112, s * .030), (-.136, .094, .120, s * .030), (-.080, .092, .120, s * .028)], pw=2.7)
                loft(m, B, g, 16, caps=False)
                for h, l, mat in ((f, -.104, K), (g, -.149, K)):                                                                                          # rolled edges, and the dark inside
                    z0 = h.s[0][0]
                    lip = Form([(z0 + .055, h.s[0][1] - .010, h.s[0][2] - .010, h.s[0][3]), (z0 + .002, h.s[0][1] - .008, h.s[0][2] - .008, h.s[0][3]), (z0 - .004, h.s[0][1] + .001, h.s[0][2] + .001, h.s[0][3]), (z0 + .004, h.s[0][1] + .004, h.s[0][2] + .004, h.s[0][3])], pw=2.7)
                    vs = [Form([q], pw=2.7).at(q[0], 22.5 * i) for q in lip.s for i in range(16)]
                    m.add(mat, vs, [(j * 16 + i, j * 16 + 16 + i, j * 16 + 16 + (i + 1) % 16, j * 16 + (i + 1) % 16) for j in range(3) for i in range(16)], smooth=True)
                a0 = 0 if s > 0 else 180
                wrap(m, R_, f, -.072, -.052, a0 - 100, a0 + 100, .0012, nu=12, nv=1, both=False)
                p, n = f.at(.0, a0, .0), f.normal(.0, a0)
                rivets(m, G, [f.at(-.035, a0 + q, 0) for q in (-75, 75)], .009, n)
            rod(m, B, S, E + Z * .05, .054, 14)
            for q, r in ((.165, .064), (.215, .062)):
                m.cyl(G, r, .018, S + (E - S).normalized() * q, to(E - S), sides=12, bevel=0)
            rod(m, C, S + V((0, .070, -.12)), E + V((0, .062, .07)), .011, 6)
            for q in (-1, 1):                                        # clevis for the elbow
                m.box(G, (.015, .080, .095), E + V((q * .048, 0, .024)), bevel=0, wear=.4)
                m.cyl(G, .042, .015, E + V((q * .048, 0, 0)), side_on, sides=8, bevel=0)
                m.cyl(C, .016, .012, E + V((q * .057, 0, 0)), side_on, sides=6, bevel=0, smooth=False)
        with m.part('fore_' + side, E, 'arm_' + side):
            m.cyl(B, .056, .076, E, side_on, sides=12, bevel=.005)
            if s > 0:
                slab(m, B, .150, .160, [-.275, -.26, -.115, -.05, -.03], [(.58, .56), (.64, .62), (1, 1), (.88, .86), (.6, .6)], .038, E, bevel=.006)
                m.box(B, (.095, .022, .16), E + V((0, -.074, -.145)), rot(x=-7), bevel=.006)
                m.box(W, (.058, .012, .095), E + V((0, -.088, -.140)), rot(x=-7), bevel=.004)
                m.box(G, (.014, .08, .16), E + V((.072, 0, -.155)), rot(y=8), bevel=.004)
                rivets(m, C, [E + V((q * .037, -.092 + (.018 if z < -.15 else 0), z)) for q in (-1, 1) for z in (-.080, -.208)], .0065, (0, -1, .1))
                bellows(m, K, E + V((0, 0, -.265)), E + V((0, 0, -.335)), .044, 3, sides=10)
                # A hand like a filing clamp.
                h = E + V((-.002, 0, -.385))
                slab(m, B, .060, .118, [-.055, -.04, .035, .05], [(.8, .85), (1, 1), (1, .95), (.7, .7)], .014, h, bevel=.005)
                m.box(W, (.012, .085, .050), h + V((.031, 0, .0)), bevel=.003)
                for i in range(4):
                    y = -.044 + .0295 * i
                    l = (.056, .064, .062, .050)[i]
                    a = h + V((.006, y, -.050))
                    b = a + rot(y=10) @ V((0, 0, -l))
                    c = b + rot(y=40) @ V((0, 0, -l * .85))
                    e = c + rot(y=62) @ V((0, 0, -.040))
                    m.box(B, (.024, .024, l), (a + b) / 2, rot(y=10), bevel=0, wear=.45)
                    m.cyl(G, .0125, .026, b, rot(x=90), sides=6, bevel=0)
                    m.box(B, (.020, .021, l * .85), (b + c) / 2, rot(y=40), bevel=0)
                    m.box(G, (.013, .017, .042), (c + e) / 2, rot(y=62), bevel=0, taper=(1.4, 1.2), wear=.7)
                a = h + V((-.012, -.060, -.005))
                b = a + V((-.014, -.028, -.052))
                c = b + V((-.016, .004, -.050))
                m.cyl(G, .017, .028, a, rot(x=60), sides=8, bevel=0)
                m.box(B, (.023, .025, .064), (a + b) / 2, to(b - a), bevel=.004)
                m.box(G, (.018, .020, .055), (b + c) / 2, to(c - b), bevel=0, wear=.6, taper=(.6, .8))
            else:
                # The stapler. Its top faces forward at rest, so it faces up when he aims.
                with m.at(E, scale=1.12):
                    slab(m, G, .100, .110, [-.17, -.155, -.05, -.03], [(.9, .9), (1, 1), (1, 1), (.7, .7)], .020, bevel=.005)                             # breech
                    # Magazine: a steel channel with its strip of staples showing.
                    m.box(G, (.052, .060, .40), (0, .030, -.285), bevel=.004)
                    for q in (-1, 1):
                        m.box(K, (.004, .032, .26), (q * .0255, .030, -.30), bevel=0)
                        for i in range(8):
                            decal(m, C, .019, .026, (q * .0258, .030, -.198 - i * .0285), rot(y=90, z=q * 90))
                    # Cover: the long red back of a desk stapler.
                    o = [(-.036, -.10), (-.074, -.13), (-.088, -.20), (-.084, -.32), (-.064, -.43), (-.030, -.468), (.0, -.468), (.0, -.10)]
                    m.prism(R_, [(-y, z) for y, z in o][::-1], .066, (-.033, 0, 0), rot(z=-90), bevel=.010)
                    m.box(B, (.038, .012, .22), (0, -.087, -.27), rot(x=1), bevel=.004)
                    m.box(W, (.022, .006, .10), (0, -.0935, -.27), rot(x=1), bevel=0)
                    m.box(K, (.071, .03, .10), (0, -.066, -.40), rot(x=18), bevel=.006)
                    # Nose and the slot it speaks through.
                    m.box(G, (.080, .090, .060), (0, .0, -.492), bevel=.007)
                    m.box(C, (.064, .062, .026), (0, .0, -.530), bevel=.004)
                    m.box(K, (.048, .016, .004), (0, -.004, -.5432), bevel=0)
                    for q in (-1, 1):
                        m.prism(C, [(-.006, 0), (0, -.032), (.006, 0)], .009, (q * .020, -.0085, -.543), bevel=0)
                    # Anvil and hinge: the lower jaw.
                    m.box(B, (.062, .020, .43), (0, .080, -.30), rot(x=-2), bevel=.005)
                    m.box(C, (.054, .012, .05), (0, .076, -.495), rot(x=-2), bevel=0)
                    m.cyl(G, .018, .11, (0, .066, -.115), side_on, sides=10, bevel=0)
                    # Air: cylinder, gauge, hose.
                    rod(m, B, (-.066, .02, -.13), (-.066, .02, -.34), .027, 12, .005)
                    rod(m, C, (-.066, .02, -.33), (-.066, .02, -.41), .011, 6)
                    m.box(G, (.055, .03, .02), (-.05, .02, -.42), bevel=0)
                    for z in (-.17, -.30):
                        m.cyl(G, .030, .012, (-.066, .02, z), sides=12, bevel=0)
                    m.cyl(G, .028, .022, (.060, -.030, -.125), side_on, sides=14, bevel=.003)
                    m.cyl(W, .022, .003, (.0715, -.030, -.125), side_on, sides=12, bevel=0)
                    m.box(R_, (.002, .004, .018), (.0735, -.030, -.119), rot(x=35), bevel=0)
                    m.tube(K, [(-.066, .02, -.12), (-.080, .06, -.05), (-.05, .090, -.03), (-.015, .072, -.055)], .011, sides=5, res=3, caps=False)
                with m.part('muzzle', E + V((0, -.004, -.625)), 'fore_r'):
                    pass

        # Thigh: a gas lift.
        S, N, A = V((s * .155, 0, .925)), V((s * .165, 0, .520)), V((s * .165, .02, .145))
        with m.part('leg_' + side, S, 'hips'):
            m.cyl(G, .066, .066, S, side_on, sides=12, bevel=.006)
            m.cyl(C, .020, .078, S, side_on, sides=6, bevel=0, smooth=False)
            slab(m, B, .150, .160, [-.145, -.128, -.055, -.035], [(.8, .8), (1, 1), (1, 1), (.72, .72)], .035, S, bevel=.006)
            ax = to(N - S)
            m.cyl(B, .064, .07, S + V((0, 0, -.165)), ax, sides=12, bevel=.006)
            m.cyl(B, .053, .05, S + V((0, 0, -.215)), ax, sides=12, bevel=0)
            m.cyl(G, .056, .012, S + V((0, 0, -.236)), ax, sides=12, bevel=0)
            rod(m, C, S + V((0, 0, -.22)), N + V((0, 0, .03)), .036, 12)                                                                                  # the piston
            m.cyl(K, .046, .016, N + V((0, 0, .084)), sides=12, bevel=0)
            with m.at(S + V((s * .004, -.084, -.135)), rot(x=-3)):
                m.box(B, (.125, .026, .185), bevel=.008)
                m.box(G, (.074, .012, .11), (0, -.016, -.004), bevel=.004)
                rivets(m, C, [(q * .050, -.013, z) for q in (-1, 1) for z in (-.074, .074)], .007)
            rod(m, C, S + V((s * .07, .03, -.20)), S + V((s * .135, .02, -.215)), .006, 6)                                                                 # its lever
            m.box(K, (.05, .024, .012), S + V((s * .150, .02, -.218)), rot(y=s * 12), bevel=.004)
            for q in (-1, 1):
                m.box(G, (.016, .080, .085), N + V((q * .060, 0, .024)), bevel=.005)
                m.cyl(G, .042, .016, N + V((q * .060, 0, 0)), side_on, sides=8, bevel=0)
            m.box(G, (.12, .07, .022), N + V((0, 0, .064)), bevel=.004)
        with m.part('shin_' + side, N, 'leg_' + side):
            m.cyl(B, .054, .100, N, side_on, sides=12, bevel=.005)
            m.cyl(C, .018, .148, N, side_on, sides=6, bevel=0, smooth=False)
            slab(m, B, .185, .195, [-.345, -.325, -.18, -.06, -.036], [(.74, .74, .008), (.80, .80, .008), (1, 1, .006), (.82, .78), (.58, .54)], .045, N, bevel=.005)
            f = Form([(-.072, .046, .030, 0, -.050), (-.04, .058, .046, 0, -.045), (.02, .058, .050, 0, -.040), (.055, .046, .038, 0, -.034), (.070, .024, .018, 0, -.030)], pw=2.8)
            with m.at(N):
                loft(m, B, f, 10)                                                                                                                         # knee cap
                m.box(R_, (.05, .008, .012), (0, -.0905, .005), rot(x=-4), bevel=0)
            m.box(G, (.026, .016, .22), N + V((0, -.092, -.195)), rot(x=-4), bevel=.004)
            for q in (-1, 1):
                m.box(B, (.014, .12, .13), N + V((q * .094, .006, -.18)), bevel=.005)
            rod(m, C, N + V((0, .085, -.10)), N + V((0, .092, -.32)), .013, 6)
            rod(m, G, N + V((0, .085, -.08)), N + V((0, .090, -.21)), .022, 8)
        with m.part('foot_' + side, A, 'shin_' + side):
            m.cyl(G, .046, .12, A, side_on, sides=12, bevel=0)
            bellows(m, K, A + V((0, .005, -.03)), A + V((0, 0, .055)), .076, 2, sides=11)
            c = V((s * .172, -.055, 0))
            m.box(K, (.180, .390, .038), c + V((0, 0, .022)), bevel=.007)                                                                                 # sole
            for i in range(6):
                m.box(K, (.190, .032, .022), c + V((0, -.163 + i * .065, .011)), bevel=0)
            slab(m, B, .165, .235, [.036, .055, .11, .15], [(1, 1), (1, 1), (.92, .84, .016), (.72, .60, .04)], .035, c + V((0, .060, 0)), bevel=.006)          # heel and instep
            with m.at(c + V((0, -.088, .036))):                                                                                                           # steel toe
                f = Form([(0, .086, .110), (.035, .086, .108), (.064, .074, .090, 0, .010), (.082, .044, .054, 0, .024)], pw=3)
                loft(m, G, f, 10)
            for i in range(3):
                m.box(K, (.172, .026, .012), c + V((0, -.002 + i * .050, .108 + i * .020)), rot(x=24), bevel=0)
                m.box(C, (.028, .030, .014), c + V((s * .060, -.002 + i * .050, .110 + i * .020)), rot(x=24), bevel=0, wear=.5)
    pose = {'torso': (4, 0, 18), 'head': (-6, 0, -14), 'arm_r': (-78, 0, -12), 'fore_r': (-10, 0, 0), 'arm_l': (28, 24, 0), 'fore_l': (-75, 0, 0),
            'leg_l': (-38, 0, 0), 'shin_l': (46, 0, 0), 'foot_l': (-8, 0, 0), 'leg_r': (24, 0, 0), 'shin_r': (22, 0, 0), 'foot_r': (-30, 0, 0)}
    return {'views': VIEWS(1.85, .95, pose, more={'h': dict(eye=(.45, -1.35, 1.58), aim=(0, -.05, 1.52), lens=50, res=(900, 900)),
                                                    'k': dict(eye=(-.95, -.95, .95), aim=(-.33, 0, .86), lens=60, res=(900, 900))})}


# ---- ember clerk -----------------------------------------------------------------------------------------------------
class Body:
    """The CC0 MakeHuman base mesh as an A-posed man in metres, facing -y, feet on the floor. Only `body` faces are kept."""

    def __init__(self, height):
        v, faces, g = [], {}, None
        for l in open(os.path.join(kit.HERE, 'anatomy', 'base.obj')):
            p = l.split()
            if not p:
                continue
            if p[0] == 'v':
                v.append([float(q) for q in p[1:4]])
            elif p[0] == 'g':
                g = p[1]
            elif p[0] == 'f':
                faces.setdefault(g, []).append([int(q.split('/')[0]) - 1 for q in p[1:]])
        v = np.array(v)
        self.f = faces['body']
        used = np.array(sorted({a for f in self.f for a in f}))
        lo, hi = v[used, 1].min(), v[used, 1].max()
        s = height / (hi - lo)
        w = np.stack([v[:, 0] * s, -v[:, 2] * s, (v[:, 1] - lo) * s], 1)
        self.j = {k[6:]: w[sorted({a for f in fs for a in f})].mean(0) for k, fs in faces.items() if k.startswith('joint')}
        self.v = w
        self.used = used

    def piece(self, keep, tris, move=None):
        """Faces whose corners all pass keep(points) -> bool array, brought down to about `tris`, then moved."""
        ok = keep(self.v)
        fs = [f for f in self.f if all(ok[a] for a in f)]
        ids = sorted({a for f in fs for a in f})
        at = {a: i for i, a in enumerate(ids)}
        co = self.v[ids]
        co = move(co) if move else co
        me = bpy.data.meshes.new('piece')
        me.from_pydata([tuple(c) for c in co], [], [[at[a] for a in f] for f in fs])
        o = bpy.data.objects.new('piece', me)
        bpy.context.scene.collection.objects.link(o)
        n = sum(len(f) - 2 for f in fs)
        if n > tris:
            d = o.modifiers.new('d', 'DECIMATE')
            d.ratio = tris / n
        bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        out = [q.co.copy() for q in e.vertices], [tuple(p.vertices) for p in e.polygons]
        bpy.data.objects.remove(o)
        return out


def skin(m, mat, vs, fs, a, b, scale=1.0, sm=True, **k):
    """Adds a mesh with UVs wrapped around the line from a to b."""
    a, b = V(a), V(b)
    q = to(b - a).transposed()
    loc = [q @ (V(p) - a) for p in vs]
    R = max(.02, sum(math.hypot(p.x, p.y) for p in loc) / len(loc))
    ang = [math.atan2(p.y, p.x) for p in loc]
    uv = []
    for f in fs:
        c = ang[f[0]]
        uv.append([((((ang[i] - c + math.pi) % (2 * math.pi)) - math.pi + c) * R * scale, loc[i].z * scale) for i in f])
    m.add(mat, vs, fs, uv, smooth=sm, **k)


def drape(m, mat, tree, a, b, cols, rows, top, bottom, off, fold=.004, ribs=0, a0=0, a1=360, both=True, reach=.5, front=-Y, sm=True, hem=0, seed=0, relax=1, least=0, hang=None, cone=None, **k):
    """Cloth pulled over a body: a grid around the line a to b, resting on tree. top and bottom give the edge (0 at a, 1 at b)
    for an angle, so edges can be as ragged as you like. ribs adds long folds; hem flares the lower edge.
    hang: below this height the cloth no longer follows the body in. cone: (r, slope) limits how fast it may widen from the top."""
    a, b = V(a), V(b)
    q = to(b - a, front=front)
    n = cols if a1 - a0 >= 360 else cols + 1
    R = np.zeros((rows + 1, n))
    T = np.zeros((rows + 1, n))
    dirs = [q @ V((math.cos(rad(lerp(a0, a1, i / cols))), math.sin(rad(lerp(a0, a1, i / cols))), 0)) for i in range(n)]
    for i in range(n):
        ang = lerp(a0, a1, i / cols)
        t0, t1 = top(ang), bottom(ang)
        for j in range(rows + 1):
            t = lerp(t0, t1, j / rows)
            c = a.lerp(b, t)
            h = tree.ray_cast(c + dirs[i] * reach, -dirs[i], reach)
            R[j, i] = (h[0] - c).dot(dirs[i]) if h[0] is not None else least
            T[j, i] = t
    R = np.maximum(R, least)
    for _ in range(relax):
        S = np.roll(R, 1, 1) + np.roll(R, -1, 1) if n == cols else np.concatenate([R[:, :1], R[:, :-1]], 1) + np.concatenate([R[:, 1:], R[:, -1:]], 1)
        R = np.maximum(R, S / 2 * .5 + R * .5)
    if cone:
        R = np.minimum(R, cone[0] + cone[1] * (T - T[:1]) * (b - a).length)
    if hang is not None:                                                                       # loose cloth falls straight from the widest place
        for j in range(1, rows + 1):
            R[j] = np.where(T[j] > hang, np.maximum(R[j], R[j - 1] * .985), R[j])
    vs, fs, uv = [], [], []
    L = (b - a).length
    mean = float(R.mean())
    for s in ((0, 1) if both else (0,)):
        for j in range(rows + 1):
            for i in range(n):
                t, ang = T[j, i], lerp(a0, a1, i / cols)
                p = a.lerp(b, t)
                f = fold * noise.noise(V((dirs[i].x * 3, dirs[i].y * 3, t * L * 14 + seed))) * 2
                f += ribs * math.sin(rad(ang) * 7 + 2.5 * math.sin(t * 5 + seed) + seed)
                f += hem * (j / rows) ** 3
                vs.append(p + dirs[i] * (R[j, i] + off + f - s * .0035))
    nn = (rows + 1) * n
    for j in range(rows):
        for i in range(cols):
            c = [(j, i), (j, (i + 1) % n), (j + 1, (i + 1) % n), (j + 1, i)]
            w = [(rad(lerp(a0, a1, (i + (e in (1, 2))) / cols)) * mean, T[r_, c_] * L) for e, (r_, c_) in enumerate(c)]
            for k3 in ((0, 1, 2), (0, 2, 3)):
                fs.append(tuple(c[e][0] * n + c[e][1] for e in k3))
                uv.append([w[e] for e in k3])
                if both:
                    fs.append(tuple(c[e][0] * n + c[e][1] + nn for e in k3[::-1]))
                    uv.append([w[e] for e in k3[::-1]])
    m.add(mat, vs, fs, uv, smooth=sm, **k)
    return vs[:nn], n


def bump(co, at, r, push):
    """Moves points near `at` by push, fading over r (one number or three)."""
    d = (co - np.array(at)) / np.array(r)
    return co + np.exp(-(d ** 2).sum(1))[:, None] * np.array(push)


def spin(co, at, axis, ang):
    """Rotates points about a line; ang in degrees, one or one each."""
    k = np.array(V(axis).normalized())
    p = co - np.array(at)
    a = np.radians(np.broadcast_to(np.asarray(ang, float), len(co)))[:, None]
    return np.array(at) + p * np.cos(a) + np.cross(k, p) * np.sin(a) + k * (p @ k)[:, None] * (1 - np.cos(a))


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@enemy
def ember_clerk(m):
    R = m.rng
    b = Body(1.735)
    J = {k: np.array(v) for k, v in b.j.items()}
    H = 'char'
    N3 = lambda co, f, s: np.array([noise.noise(V(c) * f + V((s, 0, 0))) for c in co])

    # Where things bend in the finished pose.
    neck = V((0, .012, 1.475))
    waist = V((0, .005, 1.02))
    S = {s: V((s * .172, .012, 1.376)) for s in (1, -1)}
    E = {s: S[s] + V((s * .038, .012, -.315)) for s in (1, -1)}
    Wr = {s: E[s] + V((s * .020, -.045, -.300)) for s in (1, -1)}
    hipz = J['l-upper-leg'][2]

    # ---- starve him
    v = b.v
    x, y, z = v[:, 0].copy(), v[:, 1].copy(), v[:, 2].copy()
    belly = ss(.90, 1.0, z) * (1 - ss(1.14, 1.26, z)) * (np.abs(x) < .24)
    pelvis = ss(.74, .84, z) * (1 - ss(.99, 1.08, z)) * (np.abs(x) < .24)
    v[:, 0] *= (1 - .15 * belly) * (1 - .20 * pelvis)
    v[:, 1] = v[:, 1] * (1 - .26 * belly) * (1 - .14 * pelvis) + .012 * belly
    for s in (-1, 1):
        v[:] = bump(v, (s * .075, -.13, 1.27), (.06, .07, .06), (0, .030, 0))
    v[:] = bump(v, (0, -.13, 1.20), (.09, .07, .05), (0, .012, 0))
    lap = ss(.78, .86, z) * (1 - ss(.985, 1.03, z)) * (np.abs(x) < .24)                        # and flat in front
    v[:, 1] = np.where(v[:, 1] < -.055, -.055 + (v[:, 1] + .055) * (1 - .75 * lap), v[:, 1])
    chest = ss(1.14, 1.24, z) * (1 - ss(1.40, 1.46, z)) * (np.abs(x) < .20)
    ribs = np.sin((z + np.abs(x) * .55) * 2 * np.pi / .040)
    away = ss(.02, .06, np.abs(x)) * (1 - ss(1.30, 1.36, z)) * ss(1.09, 1.15, z)
    nrm = np.stack([x, y * 1.4, np.zeros_like(x)], 1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-9
    v += nrm * (ribs * .0065 * away * (np.abs(x) < .24))[:, None]
    v[:, 0] *= 1 - .09 * chest

    def limb(a, c, k, spread=.0):
        """Pulls everything around the line a to c in towards it."""
        a, c = np.array(a), np.array(c)
        d = (c - a) / np.linalg.norm(c - a)
        t = (v - a) @ d / np.linalg.norm(c - a)
        near = a + ((v - a) @ d)[:, None] * d
        r = np.linalg.norm(v - near, axis=1)
        w = ss(-.05, .12, t) * (1 - ss(.9, 1.06, t)) * (r < .14) * k
        return near + (v - near) * (1 - w)[:, None]
    for q in 'lr':
        v = limb(J[q + '-shoulder'], J[q + '-elbow'], .34)
        v = limb(J[q + '-elbow'], J[q + '-hand'], .26)
        v = limb(J[q + '-upper-leg'], J[q + '-knee'], .30)
        v = limb(J[q + '-knee'], J[q + '-ankle'], .30)
    b.v = v
    arm = {s: np.abs(v[:, 0]) * 0 + (v[:, 0] * s) for s in (1, -1)}

    # ---- hips
    leg = {1: 'l', -1: 'r'}
    HP = {s: V((s * .080, .006, hipz - .02)) for s in (1, -1)}
    KN = {s: V((s * .094, -.004, .50)) for s in (1, -1)}
    AN = {s: V((s * .100, .022, .092)) for s in (1, -1)}
    with m.part('hips', (0, .005, hipz + .06)):
        vs, fs = b.piece(lambda p: (p[:, 2] > hipz - .11) & (p[:, 2] < 1.06) & (np.abs(p[:, 0]) < .24), 420)
        tree = bvhtree.BVHTree.FromPolygons(vs, fs)
        skin(m, H, vs, [f for f in fs if min(vs[i].z for i in f) > 1.0], (0, 0, .8), (0, 0, 1.1), 1.0)
        burn = lambda p: smooth(-.12, .22, noise.noise(p * 8 + V((3, 0, 0))))
        m.scorch, m.uvk, m.burn = burn, 2, (H, .8)
        drape(m, 'cloth_grey', tree, (0, .005, 1.035), (0, .005, hipz - .10), 22, 5, lambda a: .0 + .05 * math.sin(a * .08), lambda a: .48 + .46 * abs(math.sin(rad(a))) ** 1.5, .004, .004, .002, least=.06, seed=3)
        m.scorch, m.uvk, m.burn = None, 1, None
        cinch(m, 'leather', (0, .005, 1.012), (0, .05, 1), .036, .005, 28)
        fy = min(p.y for p in (q.co for q in m.cur['bm'].verts) if abs(p.x) < .03 and p.z > .99)
        with m.at((0, fy - .002, 1.012), rot(x=3)):                                         # buckle
            for s in (-1, 1):
                m.box('gunmetal', (.007, .008, .046), (s * .026, 0, 0), bevel=0, wear=.7)
                m.box('gunmetal', (.058, .008, .007), (0, 0, s * .0205), bevel=0, wear=.7)
            m.box('gunmetal', (.030, .005, .005), (.010, -.004, 0), bevel=0, wear=.7)
        with m.at((.098, fy + .006, .950), rot(x=8, y=-7, z=30)):                           # staff badge on a clip
            m.box('gunmetal', (.014, .010, .034), (0, 0, .050), bevel=0)
            m.scorch = lambda p: .9 * smooth(.955, .905, p.z + .03 * noise.noise(p * 40))
            m.box('bone_paper', (.062, .004, .084), (0, 0, -.004), bevel=0)
            decal(m, 'cloth_red', .062, .018, (0, -.0024, .027))
            decal(m, 'leather', .024, .030, (-.014, -.0024, -.006))
            lines(m, 'leather', .024, .026, 3, (.016, -.0024, -.006), t=.003)
            m.scorch = None

    # ---- torso
    with m.part('torso', waist, 'hips'):
        def cage(p):
            return (p[:, 2] > .985) & (p[:, 2] < 1.50) & (np.abs(p[:, 0]) < .20 - .10 * ss(1.42, 1.50, p[:, 2]))
        vs, fs = b.piece(cage, 1120)
        tree = bvhtree.BVHTree.FromPolygons(vs, fs)
        lo = [f for f in fs if min(vs[i].z for i in f) < 1.30]                              # the shirt hides the rest
        skin(m, H, vs, lo, (0, 0, 1.0), (0, 0, 1.4), .8)
        # The shirt, burnt back to the ribs.
        jag = [R.uniform(-1, 1) for _ in range(40)]

        def hem(a):
            i = int(round((a % 360) / 360 * 40)) % 40
            f = abs(((a + 90 + 180) % 360) - 180)                                          # 0 at the front
            return .66 + .12 * jag[i] + .10 * smooth(120, 180, f) - .07 * smooth(30, 0, f)
        base = V((0, .010, 1.474))
        low = V((0, .012, 1.01))
        edge = lambda p: max(smooth(1.36, 1.20, p.z + .12 * noise.noise(p * 11) + .04 * noise.noise(p * 40)), .95 * smooth(-.05, .30, noise.noise(p * 8)))
        m.uvk, m.burn = 2.6, (H, .66)
        m.scorch = edge
        rim, n = drape(m, 'cloth_white', tree, base, low, 30, 7, lambda a: .0, hem, .010, .006, .0045, least=.058, hem=.006, seed=1.7, hang=.45, relax=3, cone=(.064, 2.1))
        m.scorch, m.uvk, m.burn = None, 1, None
        e = rim[-n:]
        up = rim[-2 * n:-n]
        # The burning line along the hem.
        vs2, fs2 = [], []
        for i in range(n):
            c = e[i] + (e[i] - up[i]).normalized() * R.uniform(.004, .014)
            o = V((e[i].x, e[i].y - .012, 0)).normalized()
            u = e[i].lerp(up[i], R.uniform(.15, .75))
            vs2 += [u + o * .003, c + o * .001, u - o * .007]
        for i in range(n):
            j = (i + 1) % n
            for p, q in ((0, 1), (1, 2)):
                fs2.append((i * 3 + p, i * 3 + q, j * 3 + q, j * 3 + p)[::-1])
        m.add(H, vs2, fs2, smooth=True, uvscale=2.4)
        # Collar.
        ck = Form([(1.438, .072, .078, 0, .010), (1.456, .067, .072, 0, .004), (1.486, .060, .064, 0, -.004)])
        m.scorch = lambda p: .55 * smooth(-.15, .35, noise.noise(p * 22))
        for a0, a1 in ((-66, 90), (90, 246)):
            wrap(m, 'cloth_white', ck, 1.438, 1.486, a0, a1, .002, nu=7, nv=1, t=.004)
        for s in (-1, 1):
            p = []
            for lay in (0, -.0045):                                                         # folded over the band, so it must bend with it
                for z_, t in ((1.487, 0), (1.460, .45), (None, 1)):
                    for i in range(4):
                        a = -90 + s * lerp(13, 68, i / 3)
                        hem_ = V((s * .046, -.114, 1.400)).lerp(V((s * .088, -.074, 1.434)), i / 3) + V((0, -.004 * math.sin(math.pi * i / 3), 0))
                        p.append((ck.at(z_, a, .0065 + .012 * t + lay) if z_ else hem_ + V((-s * .3, 1, -.3)) * -lay))
            c = [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(2) for i in range(3)]
            o = c + [tuple(q + 12 for q in f[::-1]) for f in c]
            rim_ = [0, 4, 8, 9, 10, 11, 7, 3]
            o += [(u_, w_, w_ + 12, u_ + 12) for u_, w_ in zip(rim_, rim_[1:])]
            m.add('cloth_white', p, o if s < 0 else [f[::-1] for f in o])
        m.scorch = None
        # Tie: knot, then a blade that hangs clear and ends in embers.
        def front(z_):
            h = tree.ray_cast(V((0, -1, z_)), V((0, 1, 0)))
            return h[0].y if h[0] is not None else -.09
        m.add('cloth_red', *_knot((0, -.080, 1.442)))
        m.scorch, m.burn = (lambda p: smooth(1.16, 1.07, p.z + .03 * noise.noise(p * 30))), (H, .7)
        pts = [(0, -.096, 1.424), (.002, front(1.40) - .030, 1.40), (.006, front(1.33) - .040, 1.32), (.010, front(1.30) - .042, 1.23), (.016, front(1.30) - .044, 1.14), (.026, front(1.30) - .030, 1.075)]
        strip(m, 'cloth_red', pts, .062, X, .005, scale=[(.45, 1), (.66, 1), (.86, 1), (1.0, 1), (1.08, 1), (.75, 1)], curve=3)
        m.scorch, m.burn = None, None
        t = V(pts[-1])
        for i in range(4):
            q = t + V((-.021 + .014 * i, 0, .004))
            m.add(H, [q + V((-.008, -.0035, 0)), q + V((.008, -.0035, 0)), q + V((R.uniform(-.006, .006), -.002, -R.uniform(.012, .034))), q + V((0, .004, 0))], [(0, 2, 1), (0, 3, 2), (2, 3, 1)], uvscale=3)
        # He burns between the ribs.
        for a_, z_, l in ((-125, 1.16, .10), (-60, 1.17, .11), (-100, 1.10, .08), (-35, 1.09, .09), (-150, 1.07, .09), (60, 1.12, .10), (120, 1.13, .1), (-75, 1.06, .07), (15, 1.15, .1), (170, 1.15, .1)):
            d = V((math.cos(rad(a_)), math.sin(rad(a_)), 0))
            fissure(m, tree, V((0, .01, z_)) + d * .16, d.cross(Z) + Z * R.uniform(-.4, .4), l, .008, 6, emit=R.uniform(.35, .8))

    # ---- head
    with m.part('head', neck, 'torso'):
        lip, tmj, up = 1.5388, (0, -.070, 1.578), .026

        def drop(co):
            """How much each point belongs to the lower jaw."""
            return (1 - ss(lip - .0018, lip + .0012, co[:, 2])) * ss(.062, .110, -co[:, 1]) * ss(1.462, 1.488, co[:, 2])

        def gape(co, w):
            co = spin(co, tmj, (1, 0, 0), 42 * w)
            co[:, 2] -= .008 * w
            return co

        def stretch(co):
            co = np.array(co, float)
            co[:, 2] += up * ss(1.44, 1.485, co[:, 2])                                                 # a longer neck
            return co

        def face(co):
            co = co.copy()
            w = drop(co)
            ear = (np.abs(co[:, 0]) > .070) & (co[:, 2] > 1.53) & (co[:, 2] < 1.66)
            co[ear, 0] = np.sign(co[ear, 0]) * (.070 + (np.abs(co[ear, 0]) - .070) * .12)             # no ears
            co[:, 0] *= (1 - .15 * ss(1.605, 1.545, co[:, 2]) * ss(.05, .10, -co[:, 1])) * .95        # a narrow jaw
            for s in (-1, 1):
                e_ = np.array((s * .0325, -.150, 1.6105))
                co = bump(co, e_, (.021, .04, .017), (0, .017, 0))                                      # sockets
                g = np.exp(-(((co - e_) / np.array((.020, .03, .012))) ** 2).sum(1))
                co[:, 2] += g * ((co[:, 2] - e_[2]) * .50 + s * (co[:, 0] - e_[0]) * .55)               # opened wide, and slanted
                co = bump(co, (s * .026, -.160, 1.634), (.022, .03, .008), (0, -.007, -.006))           # brow
                co = bump(co, (s * .046, -.120, 1.560), (.017, .04, .022), (-s * .016, .014, 0))        # cheeks
                co = bump(co, (s * .070, -.095, 1.645), (.02, .035, .026), (-s * .010, .004, 0))        # temples
                co = bump(co, (s * .052, -.130, 1.590), (.014, .03, .008), (s * .005, -.007, 0))        # cheekbones
            co = bump(co, (0, -.176, 1.569), (.014, .03, .013), (0, .026, .004))                        # the nose has gone
            co = bump(co, (0, -.165, 1.590), (.008, .03, .014), (0, .006, 0))
            co[:, 2] += (1 - w) * np.exp(-((co[:, 0] / .022) ** 2 + ((co[:, 2] - 1.542) / .009) ** 2)) * (co[:, 1] < -.13) * .007   # lips shrunk off the teeth
            co = gape(co, w)
            n3 = N3(co, 24, 5) + .6 * N3(co, 60, 9)
            co = co + (n3 * .0028)[:, None] * (co - np.array((0, -.06, 1.60))) / .09
            return stretch(co)
        vs, fs = b.piece(lambda p: (p[:, 2] > neck.z - .035) & (np.abs(p[:, 0]) < .115), 1240, face)
        tree = bvhtree.BVHTree.FromPolygons(vs, fs)
        skin(m, H, vs, fs, (0, -.05, 1.45), (0, -.05, 1.8), .8)
        for s in (-1, 1):
            c = V((s * .0320, -.118, 1.6095 + up))
            m.ball(H, .0145, c, seg=8, rings=6)
            m.ball('glow_amber', .0060, c + V((s * -.001, -.0118, -.0008)), rot(y=-s * 20), scale=(1.45, .6, .8), seg=8, rings=5)
        # The fire in his throat, and what is left of his teeth in front of it.
        m.ball('glow_amber', .021, (0, -.092, 1.514 + up), rot(x=-20), scale=(1.1, .7, 1.35), seg=10, rings=6, emit=.30)
        for up_, n_ in ((1, 8), (0, 7)):
            for i in range(n_):
                a_ = lerp(-66, 66, i / (n_ - 1)) + R.uniform(-4, 4)
                l, w_ = (R.uniform(.019, .029) if up_ else R.uniform(.013, .021)) * (1.25 if i in (2, n_ - 3) else 1), .0044
                c = np.array((.0245 * math.sin(rad(a_)), -.1200 - .035 * math.cos(rad(a_)), lip + (.004 if up_ else -.006)))
                tx = np.array((math.cos(rad(a_)), math.sin(rad(a_)), 0))
                ty = np.array((math.sin(rad(a_)), -math.cos(rad(a_)), 0))
                q = np.array([c + tx * w_, c - tx * w_, c + ty * .003, c - ty * .003, c + np.array((0, 0, -l if up_ else l)) + tx * R.uniform(-.002, .002)])
                q = stretch(q if up_ else gape(q, np.ones(5)))
                f_ = [(2, 0, 4), (0, 3, 4), (3, 1, 4), (1, 2, 4)]
                m.scorch = lambda p: .5
                m.add('bone_paper', [V(p) for p in q], f_ if not up_ else [t[::-1] for t in f_])
                m.scorch = None
        # Cracks run back from the eyes and the mouth.
        for p, d, l, w_ in (((.05, -.14, 1.605), (1, .4, -.5), .07, .006), ((-.05, -.14, 1.60), (-1, .3, -.9), .08, .007), ((.02, -.16, 1.64), (.3, .2, 1), .08, .006), ((-.03, -.16, 1.65), (-.5, .2, 1), .07, .005),
                             ((.035, -.14, 1.55), (.6, .6, .2), .06, .006), ((-.03, -.14, 1.51), (-.7, .6, -.3), .06, .006), ((0, -.09, 1.475), (.3, 0, -1), .05, .008), ((-.04, -.05, 1.49), (0, .3, -1), .05, .007), ((-.07, -.05, 1.62), (0, 1, .4), .09, .007), ((-.02, .03, 1.62), (.4, 0, -1), .09, .008)):
            fissure(m, tree, V(p) + Z * up, d, l, w_, 6, emit=R.uniform(.4, .85))
        # Half a head of hair, all of it paper and most of it burnt.
        m.uvk = 1.5
        for i in range(18):
            row = i % 4
            a_ = lerp(-72, 62, (i // 4) / 4) + R.uniform(-8, 8)                                      # round the left of the parting, front to back
            st = V((-.024 + .024 * row, -.060 + .078 * math.sin(rad(a_)) * (1 - .06 * row), 1.79))
            p, nr, _, _ = tree.find_nearest(st)
            d = V((1.0, .45 + .5 * math.sin(rad(a_)), -.2 * row))
            step = R.uniform(.020, .028)
            q = [p - nr * .004 - d.normalized() * .012]
            lift = .003 + .003 * (3 - row)
            for j in range(4):
                q.append(p + nr * lift)
                d = (d - nr * d.dot(nr)).normalized()
                p2, n2, _, _ = tree.find_nearest(p + d * step)
                p, nr = p2, n2
                lift += R.uniform(.0, .004) * (1 + j) * (2.4 if R.random() < .25 else .5)
            pz, l = q[0].copy(), step * 4
            m.scorch = lambda p_, pz=pz, l=l: max(.25, smooth(.45, 1.1, (p_ - pz).length / l + .5 * noise.noise(p_ * 40)))
            side_ = nr.cross(d)
            strip(m, 'bone_paper', q, R.uniform(.036, .052), side_, .0014, scale=[(.8, 1), (1, 1), (1, 1), (.85, 1), (R.uniform(.15, .6), 1)], curve=1)
            m.scorch = None
        m.uvk = 1

    # ---- limbs
    def carry(s, whole=True):
        """From the A pose to arms at his sides, palms half forward."""
        q = leg[s]
        S0, E0, W0 = J[q + '-shoulder'], J[q + '-elbow'], J[q + '-hand']
        up = V(E0 - S0).normalized().rotation_difference((E[s] - S[s]).normalized()).to_matrix()
        lo_ = V(W0 - E0).normalized().rotation_difference((Wr[s] - E[s]).normalized()).to_matrix()

        def upper(co):
            k = (E[s] - S[s]).length / np.linalg.norm(E0 - S0)
            return np.array(S[s]) + (co - S0) @ np.array(up).T * k

        def lower(co):
            L0 = np.linalg.norm(W0 - E0)
            k = (Wr[s] - E[s]).length / L0
            d = (Wr[s] - E[s]).normalized()
            p = np.array(E[s]) + (co - E0) @ np.array(lo_).T * k
            t = (p - np.array(E[s])) @ np.array(d) / (Wr[s] - E[s]).length
            p = p + np.array(d) * (np.clip(t - 1.05, 0, None) * (Wr[s] - E[s]).length * .42)[:, None]                 # longer fingers
            p = spin(p, E[s], d, s * -78 * ss(.1, 1.0, t))
            return p
        return S0, E0, W0, upper, lower

    for s in (1, -1):
        q = leg[s]
        S0, E0, W0, upper, lower = carry(s)
        du = (E0 - S0) / np.linalg.norm(E0 - S0)
        dl = (W0 - E0) / np.linalg.norm(W0 - E0)
        with m.part('arm_' + q, S[s], 'torso'):
            Lu = np.linalg.norm(E0 - S0)
            vs, fs = b.piece(lambda p: ((p - S0) @ du > -.03) & ((p - S0) @ du < Lu + .012) & (np.linalg.norm((p - S0) - ((p - S0) @ du)[:, None] * du, axis=1) < .085) & (p[:, 0] * s > .12), 340, upper)
            tree = bvhtree.BVHTree.FromPolygons(vs, fs)
            wad(m, H, .046, S[s], 1, dent=.03, sm=True)
            skin(m, H, vs, [f for f in fs if max(vs[i].z for i in f) < S[s].z - .10], S[s], E[s], .8)
            m.ball(H, .033, E[s], seg=10, rings=6)
            # Sleeve: a cap over the shoulder, folds, and a rolled cuff at the elbow.
            d = (E[s] - S[s]).normalized()
            L = (E[s] - S[s]).length
            m.scorch = lambda p: max(.95 * smooth(-.05, .30, noise.noise(p * 9 + V((s, 0, 4)))), .8 * smooth(S[s].z - .17, S[s].z - .27, p.z + .03 * noise.noise(p * 30)))
            f = Form([(-.038, .014, .018), (-.034, .032, .040), (-.020, .046, .055), (.0, .052, .061), (.04, .054, .061), (.07, .049, .056), (.10, .053, .057), (.13, .046, .051), (.16, .050, .053), (.19, .043, .048), (.22, .049, .051), (.25, .049, .051)], crumple=.014, freq=24, seed=s * 3, twist=7)
            m.uvk, m.burn = 2.6, (H, .66)
            with m.at(S[s], to(d, front=-Y)):
                loft(m, 'cloth_white', f, 13)
                for z0, r0, k in ((.236, .058, 0), (.254, .061, 1), (.270, .059, 2)):
                    m.lathe('cloth_white', [(r0 - .008, -.012), (r0, -.008), (r0 + .002, .002), (r0 - .003, .010), (r0 - .012, .012)][1:], (0, 0, z0), rot(x=R.uniform(-5, 5), y=R.uniform(-5, 5)), sides=13, caps=False)
                m.cyl(H, .046, .004, (0, 0, .278), sides=12, bevel=0)
            m.scorch, m.uvk, m.burn = None, 1, None
        with m.part('fore_' + q, E[s], 'arm_' + q):
            r_ = lambda p: np.linalg.norm((p - E0) - np.outer((p - E0) @ dl, dl), axis=1)
            Ll = np.linalg.norm(W0 - E0)
            vs, fs = b.piece(lambda p: ((p - E0) @ dl > -.004) & (r_(p) < .16) & (p[:, 0] * s > .25), 900, lower)
            m.ball(H, .036, E[s], seg=10, rings=6)
            skin(m, H, vs, fs, E[s], Wr[s], .8)
            tree = bvhtree.BVHTree.FromPolygons(vs, fs)
            dd = (Wr[s] - E[s]).normalized()
            for i in range(8):                                                                      # the forearms burn brightest
                a_, t_ = i * 137.5, .10 + .82 * i / 9
                o = to(dd) @ V((math.cos(rad(a_)), math.sin(rad(a_)), 0))
                fissure(m, tree, E[s].lerp(Wr[s], t_) + o * .05, dd + o.cross(dd) * R.uniform(-.5, .5), R.uniform(.07, .13), R.uniform(.007, .014), 6, emit=R.uniform(.45, 1))
            hand = lower(np.array([J[f'{q}-hand'], J[f'{q}-finger-3-1'], J[f'{q}-finger-1-2'], J[f'{q}-finger-5-1'], J[f'{q}-finger-3-3']]))
            hw, k3, th, k5, tip = (V(p) for p in hand)
            along = (k3 - hw).normalized()
            across = (V(hand[2]) - k5)
            pn = along.cross(across).normalized()                                             # out of the palm
            if pn.dot(tip - k3) < 0:
                pn = -pn
            c = hw.lerp(k3, .72) + pn * .022
            for i in range(7):
                a = i * 60 + R.uniform(-15, 15)
                o = along * math.cos(rad(a)) * .019 + pn.cross(along) * math.sin(rad(a)) * .016 if i else V((0, 0, 0))
                wad(m, 'glow_amber' if i in (0, 1, 3, 4) else H, R.uniform(.008, .013) if i else .015, c + o + pn * R.uniform(-.002, .005), 0, dent=.2, emit=R.uniform(.5, 1), uvscale=3)
            with m.part('hand_' + q, c + pn * .035, 'fore_' + q):
                pass

        HP0, KN0, AN0 = J[q + '-upper-leg'], J[q + '-knee'], J[q + '-ankle']
        rl = lambda p, a, c: (p - a) @ ((c - a) / np.linalg.norm(c - a)) / np.linalg.norm(c - a)

        def shift(A0, B0, A1, B1):
            r3 = np.array(V(B0 - A0).normalized().rotation_difference((B1 - A1).normalized()).to_matrix())
            k = (B1 - A1).length / np.linalg.norm(B0 - A0)
            return lambda co: np.array(A1) + (co - A0) @ r3.T * k
        with m.part('leg_' + q, HP[s], 'hips'):
            vs, fs = b.piece(lambda p: (p[:, 0] * s > -.002) & (p[:, 2] < hipz + .02) & (rl(p, HP0, KN0) < 1.03), 430, shift(HP0, KN0, HP[s], KN[s]))
            tree = bvhtree.BVHTree.FromPolygons(vs, fs)
            wad(m, 'cloth_grey', .070, HP[s] + V((0, 0, .004)), 1, dent=.03, sm=True)
            skin(m, H, vs, [f for f in fs if max(vs[i].z for i in f) < KN[s].z + .17], HP[s], KN[s], .8)
            jg = [R.uniform(-1, 1) for _ in range(20)]
            low = lambda a: 1.05 + .06 * jg[int(round((a % 360) / 18)) % 20] - (.40 if s > 0 else .16) * math.exp(-(((a - (-60 if s > 0 else -130) + 180) % 360 - 180) / 24) ** 2)
            m.scorch, m.uvk = (lambda p: max(burn(p), smooth(.60, .50, p.z + .06 * noise.noise(p * 20)))), 2
            m.burn = (H, .8)
            drape(m, 'cloth_grey', tree, HP[s] + V((0, 0, .055)), KN[s], 18, 6, lambda a: .0, low, .008, .006, .0045, least=.060, hem=.006, seed=s * 2.1, hang=.55, relax=2, cone=(.030, 1.5))
            m.scorch, m.uvk, m.burn = None, 1, None
            m.ball(H, .044, KN[s], seg=10, rings=6, scale=(1, 1.05, 1.1))
        with m.part('shin_' + q, KN[s], 'leg_' + q):
            vs, fs = b.piece(lambda p: (p[:, 0] * s > 0) & (rl(p, KN0, AN0) > -.02) & (rl(p, KN0, AN0) < 1.0), 340, shift(KN0, AN0, KN[s], AN[s]))
            tree = bvhtree.BVHTree.FromPolygons(vs, fs)
            m.ball(H, .046, KN[s], seg=10, rings=6, scale=(1, 1.08, 1.1))
            skin(m, H, vs, fs, KN[s], AN[s], .8)
            for i in range(4):
                a_ = -90 + i * 80
                fissure(m, tree, KN[s].lerp(AN[s], .62 + .1 * i) + V((math.cos(rad(a_)), math.sin(rad(a_)), 0)) * .05, (0, 0, -1), .08, .008, 5, emit=R.uniform(.4, .8))
            jh = [R.uniform(-1, 1) for _ in range(18)]
            low2 = lambda a: (.60 if s > 0 else .80) + .13 * jh[int(round((a % 360) / 20)) % 18]
            m.scorch, m.uvk = (lambda p: max(burn(p), smooth(.33, .22, p.z + .08 * noise.noise(p * 20)))), 2
            m.burn = (H, .8)
            drape(m, 'cloth_grey', tree, KN[s], AN[s], 16, 5, lambda a: .0, low2, .008, .006, .0045, least=.040, hem=.014, seed=s * 4.3, hang=.35, relax=2)
            m.scorch, m.uvk, m.burn = None, 1, None
        with m.part('foot_' + q, AN[s], 'shin_' + q):
            m.ball(H, .040, AN[s], seg=10, rings=6)
            m.scorch = lambda p: .85 * smooth(-.1, .35, noise.noise(p * 16))
            with m.at((AN[s].x + s * .006, 0, 0), rot(z=s * 7)):
                loft(m, 'leather', Form([(.0, .046, .138, 0, -.058), (.014, .047, .139, 0, -.058), (.019, .044, .134, 0, -.058)], pw=2.4), 16, sm=False)
                loft(m, 'leather', Form([(.0, .042, .040, 0, .038), (.022, .043, .041, 0, .038)], pw=3), 10, sm=False)
                f = Form([(.018, .043, .132, 0, -.058), (.040, .043, .130, 0, -.055), (.058, .040, .104, 0, -.030), (.074, .037, .070, 0, .002), (.098, .036, .050, 0, .018), (.112, .040, .054, 0, .020)], pw=2.4, crumple=.006, freq=20, seed=s)
                loft(m, 'leather', f, 16)
                m.cyl(H, .034, .004, (0, .020, .1125), sides=10, bevel=0)
            m.scorch = None
    pose = {'torso': (10, 0, -16), 'head': (-14, 8, 10), 'arm_r': (-95, -18, 0), 'fore_r': (-30, 0, 0), 'arm_l': (-30, 30, 0), 'fore_l': (-80, 0, 0),
            'leg_l': (-34, 0, 0), 'shin_l': (40, 0, 0), 'leg_r': (26, 0, 0), 'shin_r': (24, 0, 0), 'foot_r': (-20, 0, 0)}
    return {'views': VIEWS(1.8, .92, pose, more={'h': dict(eye=(.28, -.85, 1.60), aim=(0, -.02, 1.56), lens=60, res=(900, 900)),
                                                   'k': dict(eye=(.75, -.95, .95), aim=(.24, 0, .80), lens=70, res=(900, 900)),
                                                   't': dict(eye=(.3, -1.5, 1.2), aim=(0, 0, 1.2), lens=60, res=(900, 900)), 'hf': dict(eye=(0, -.9, 1.52), aim=(0, -.02, 1.57), lens=70, res=(800, 800))})}


def _knot(at):
    """A tie knot: a wedge with a dimple."""
    x, y, z = at
    v = [(-.026, 0, .018), (.026, 0, .018), (.030, -.016, .008), (-.030, -.016, .008), (.016, -.014, -.024), (-.016, -.014, -.024), (.014, .004, -.024), (-.014, .004, -.024), (0, -.012, .010)]
    f = [(0, 3, 8), (3, 2, 8), (2, 1, 8), (1, 0, 8), (3, 5, 4, 2), (5, 7, 6, 4), (2, 4, 6, 1), (0, 7, 5, 3)]
    return [(x + a, y + b, z + c) for a, b, c in v], f


# ---- exposure hound --------------------------------------------------------------------------------------------------
def hull(m, mat, rings, caps=True, sm=False, **k):
    """Joins rings of points, each anticlockwise seen from the far end."""
    n = len(rings[0])
    vs = [p for r in rings for p in r]
    fs = [((i - 1) * n + j, (i - 1) * n + (j + 1) % n, i * n + (j + 1) % n, i * n + j) for i in range(1, len(rings)) for j in range(n)]
    if caps:
        fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    a = V(vs[0])
    m.add(mat, vs, fs, smooth=sm, **k)


def ruler(m, a, b, w=.034, t=.007, out=X, over=.018, ticks=7, mat='paint_yellow', ends=True, faces=(-1,)):
    """One stave of a folding rule between two pins, flat side facing `out`. faces: which sides carry the marks."""
    a, b, out = V(a), V(b), V(out).normalized()
    d = (b - a).normalized()
    q = to(d, front=out)
    L = (b - a).length + over * 2
    with m.at((a + b) / 2, q):
        o = [(-w / 2, -L / 2 + w * .3), (-w * .25, -L / 2), (w * .25, -L / 2), (w / 2, -L / 2 + w * .3), (w / 2, L / 2 - w * .3), (w * .25, L / 2), (-w * .25, L / 2), (-w / 2, L / 2 - w * .3)]
        m.prism(mat, o, t, (0, -t / 2, 0), bevel=0)
        for s in faces:
            for i in range(ticks):
                z = (-L / 2 + over * 2) + (L - over * 4) * (i + .5) / ticks
                h = w * (.55 if i % 3 == 0 else .3)
                decal(m, 'plastic_dark', h, .0022, (-w / 2 + h / 2, s * (t / 2 + .0006), z), rot(z=0 if s < 0 else 180) if s < 0 else rot(z=180))
        if ends:
            for z in (-L / 2 + over, L / 2 - over):
                m.cyl('brass', w * .27, t + .006, (0, 0, z), rot(x=90), sides=7, bevel=0, wear=.5)


def wheel(m, c, r, s, n=6):
    """A surveyor's measuring wheel standing in the yz plane, dished towards s."""
    ax = rot(y=90)
    m.ring('plastic_dark', r - .012, .014, c, ax, sides=20, seg=5)
    with m.at(c, ax):
        m.lathe('gunmetal', [(r - .034, -.009), (r - .020, -.011), (r - .018, .011), (r - .034, .009)], sides=20, caps=False)
        m.lathe('gunmetal', [(r - .034, .009), (r - .034, -.009)], sides=20, caps=False)
        m.lathe('gunmetal', [(.0, -.020), (.030, -.020), (.034, -.010), (.034, .010), (.030, .020), (.0, .020)], sides=12, caps=False, smooth=False)
        for i in range(n):
            a = 360 * i / n
            m.box('chrome', (r - .058, .011, .007), rot(z=a) @ V(((r - .030) / 2 + .015, 0, s * .004)), rot(z=a), bevel=0)
        for i in range(8):                                                                         # the count, painted round the rim
            with m.at((0, 0, 0), rot(z=45 * i)):
                m.box('paint_red' if i == 0 else 'paint_yellow', (.012 if i else .02, .005 if i else .02, .024), (r - .024, 0, 0), bevel=0)


def binder(m, loc, r, w, h, spread, thick=.055, lean=0):
    """A ring binder thrown over the backbone like a saddle: covers for ribs, its burnt pages between them."""
    R, K = m.rng, 'plastic_dark'
    with m.at(loc, r):
        m.box(K, (thick, w, .010), (0, 0, 0), bevel=.003)
        c = .016
        for s in (-1, 1):
            o = [(-w / 2 + c, -h), (w / 2 - c, -h), (w / 2, -h + c), (w / 2, 0), (-w / 2, 0), (-w / 2, -h + c)]
            eaten = R.random() < .5
            if eaten:                                                                              # the fire had a bite of this one
                o = [(-w / 2, -h * R.uniform(.80, .95)), (-w * .34, -h * R.uniform(.72, .82)), (-w * .20, -h * R.uniform(.86, .98)), (-w * .02, -h * R.uniform(.74, .84)), (w * .16, -h * R.uniform(.88, 1.0)), (w * .30, -h * R.uniform(.76, .86)), (w / 2, -h * R.uniform(.86, .98)), (w / 2, 0), (-w / 2, 0)]
            with m.at((s * thick / 2, 0, 0), rot(y=-s * spread) @ rot(z=s * 90)):
                m.prism(K, o, .008, (0, -.004, 0), bevel=.0025 if h > .28 and not eaten else 0)
                if not eaten:
                    m.box('gunmetal', (w * .9, .012, .012), (0, 0, -h + .008), bevel=0, wear=.8)         # steel edge along the bottom
                m.cyl('chrome', .013, .010, (0, 0, -h * .34), rot(x=90), sides=8, bevel=0)         # finger hole
                decal(m, K, .013, .013, (0, -.0054, -h * .34), rot(y=45))
                decal(m, 'paper_stack', w * .46, h * .20, (0, -.0046, -h * .62))
                decal(m, 'paint_red', w * .46, h * .045, (0, -.0050, -h * .55))
        # Pages, slumped to the bottom.
        x = thick / 2 + h * math.sin(rad(spread)) * .72
        for i in range(3):
            q = (i - 1) * x * .62
            hh = h * R.uniform(.86, 1.10)
            m.box('paper_stack', (x * .50, w * R.uniform(.72, .86), hh * .7), (q, R.uniform(-.006, .006), -hh * .62), rot(y=-(i - 1) * spread * .7, x=R.uniform(-5, 5)), bevel=0)
        for s in (R.choice((-1, 1)),):                                                             # a loose sheet
            y0 = R.uniform(-.2, .2) * w
            strip(m, 'paper_stack', [(s * x * .5, y0, -h * .85), (s * x * .62, y0 + .01, -h * 1.08), (s * x * .5, y0 + .03, -h * 1.27)], w * .55, Y, .0016, scale=[(1, 1), (.9, 1), (.4, 1)], curve=2)
        # The spine label. Together they make the red line down its back.
        decal(m, 'paint_red', thick * .52, w * .86, (0, 0, .0058), rot(x=-90))
        m.cyl('chrome', .008, .008, (0, w * .30, .007), sides=8, bevel=0)


def path(pts, res):
    """The same smooth curve kit.tube uses."""
    P_ = [V(p) for p in pts]
    E = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
    out = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for j in range(res):
            t = j / res
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P_[-1]]


def tape(m, pts, w, side, res=5, twist=0, every=2, dish=.22):
    """Steel tape: a dished ribbon, yellow, marked on both faces."""
    Q = path(pts, res)
    n = len(Q)
    prof = [(-w / 2, 0), (0, -w * dish), (w / 2, 0), (w / 2, .0016), (0, -w * dish + .0016), (-w / 2, .0016)]
    sd = V(side).normalized()
    rings, frames = [], []
    for i, p in enumerate(Q):
        d = (Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized()
        sd = (sd - d * sd.dot(d)).normalized()
        q = Matrix.Rotation(rad(twist * i / n), 3, d) @ sd
        nr = d.cross(q)
        frames.append((p, d, q, nr))
        rings.append([p + q * a + nr * b for a, b in prof])
    hull(m, 'paint_yellow', rings, sm=False)
    for i in range(1, n - 1, every):
        p, d, q, nr = frames[i]
        big = (i // every) % 4 == 0
        for f in (1, -1):
            for h in (-1, 1):
                a0, a1 = (0, w * .46) if big else (w * .20, w * .46)
                pt = lambda a, l: p + q * a * h + nr * (-(w * dish) * (1 - abs(a) / (w / 2)) + (.0022 if f > 0 else -.0008)) + d * l
                v = [pt(a0, -.0016), pt(a1, -.0016), pt(a1, .0016), pt(a0, .0016)]
                k = (v[1] - v[0]).cross(v[2] - v[0]).dot(nr) * f
                m.add('paint_red' if big else 'plastic_dark', v, [(0, 1, 2, 3) if k > 0 else (3, 2, 1, 0)])
    return frames


def fang(m, p, d, inward, l, r, mat='chrome'):
    """Half a binder ring, sharpened: curves from p along d and in towards `inward`."""
    p, d, i = V(p), V(d).normalized(), V(inward).normalized()
    pts = [p - d * r, p + d * l * .35 - i * l * .10, p + d * l * .72 - i * l * .02, p + d * l + i * l * .24]
    m.tube(mat, pts, [r * 1.1, r, r * .75, r * .08], sides=4, res=2 if l > .055 else 1, caps=False)


@enemy
def exposure_hound(m):
    R = m.rng
    K, G, C, YL, B, R_ = 'plastic_dark', 'gunmetal', 'chrome', 'paint_yellow', 'brass', 'paint_red'
    side_on = rot(y=90)
    cw, hw = V((0, -.33, .775)), V((0, .39, .770))
    soot = lambda p: smooth(-.15, .30, noise.noise(p * 9)) * .8

    with m.part('body', (0, .03, .80)):
        m.scorch = soot
        # Backbone and frame.
        back = [(0, -.50, .845), (0, -.33, .905), (0, -.08, .935), (0, .18, .925), (0, .40, .875), (0, .54, .820)]
        m.tube(G, back, .024, sides=6, res=2)
        for s in (-1, 1):
            m.tube(G, [(s * .055, -.46, .74), (s * .075, -.28, .60), (s * .065, .0, .63), (s * .055, .22, .70), (s * .05, .42, .74)], .013, sides=6, res=2)
            m.tube(K, [(s * .035, -.40, .80), (s * .10, -.15, .66), (s * .04, .10, .72), (s * .09, .33, .72)], .009, sides=5, res=3, caps=False)
        # Ribs.
        for i, (y, z, w, h, sp, ln) in enumerate(((-.335, .925, .150, .330, 15, 17), (-.205, .950, .150, .335, 17, 11), (-.075, .962, .145, .310, 17, 4), (.050, .960, .140, .270, 15, -3), (.170, .946, .130, .225, 13, -9), (.285, .925, .125, .185, 12, -14), (.395, .892, .125, .150, 13, -20))):
            binder(m, (0, y, z), rot(x=ln), w, h, sp, .078 - .003 * i)
        # Axle housings for the wheels.
        for c, x in ((cw, .105), (hw, .090)):
            m.cyl(G, .055, x * 2, c, side_on, sides=14, bevel=.006)
            m.box(G, (.07, .09, .13), c + V((0, 0, .065)), bevel=.008)
        # The counter off a measuring wheel, at its throat.
        with m.at((0, -.475, .765), rot(x=-14)):
            m.box(G, (.150, .070, .100), bevel=.010)
            m.box(K, (.118, .010, .040), (0, -.036, .012), bevel=0)
            label(m, 'paper_stack', '115801', .024, (0, -.0416, .012), spacing=1.25)
            m.cyl(R_, .010, .012, (.045, -.038, -.030), rot(x=90), sides=8, bevel=0)
            rivets(m, C, [(s * .062, -.035, z) for s in (-1, 1) for z in (-.036, .040)], .006)
        m.cyl(G, .058, .06, (0, -.485, .855), rot(x=80), sides=14, bevel=.006)
        # Tape case for a rump.
        with m.at((0, .515, .805), rot(x=-14)):
            o = [(-.075, -.085), (.045, -.085), (.075, -.055), (.075, .040), (.035, .080), (-.045, .080), (-.075, .050)]
            m.prism(R_, [(y, z) for y, z in o], .088, (-.044, 0, 0), rot(z=90), bevel=.012)
            for s in (-1, 1):
                m.cyl(C, .052, .006, (s * .046, 0, .0), side_on, sides=18, bevel=0)
                m.cyl(K, .040, .008, (s * .046, 0, .0), side_on, sides=14, bevel=0)
            m.box(C, (.050, .018, .026), (0, .076, -.030), bevel=.003)
        m.scorch = None

    for nm, c, r, x in (('chest_wheel', cw, .178, .150), ('hip_wheel', hw, .150, .130)):
        with m.part(nm, c, 'body'):
            m.cyl(C, .016, x * 2 + .06, c, side_on, sides=8, bevel=0)
            for s in (-1, 1):
                wheel(m, c + X * s * x, r, s)

    # Neck: folding rules round a gaiter.
    np_, hp = V((0, -.505, .860)), V((0, -.690, .845))
    with m.part('neck', np_, 'body'):
        m.ball(G, .056, np_, seg=10, rings=6)
        bellows(m, K, np_ + V((0, -.02, 0)), hp + V((0, .01, 0)), .062, 6, .24, 12, .052)
        for s in (-1, 1):
            ruler(m, np_ + V((s * .070, .01, .025)), hp + V((s * .062, .01, .030)), .036, out=(s, 0, .25), ticks=8)
            ruler(m, np_ + V((s * .076, .01, -.030)), hp + V((s * .066, .015, -.028)), .032, out=(s, 0, -.25), ticks=8)
        for i in range(3):                                                                         # hackles: snapped staves
            y = lerp(-.02, -.15, i / 2)
            m.scorch = lambda p: smooth(.92, 1.0, p.z)
            ruler(m, np_ + V((0, y, .035)), np_ + V((0, y + .060, .125 - .012 * i)), .028, .006, X, .006, 4, ends=False, faces=(-1, 1))
            m.scorch = None

    # Head: a wedge folded out of two binder covers and a lot of steel.
    with m.part('head', hp, 'neck'):
        m.ball(G, .058, hp, seg=10, rings=6)
        dn = 6
        with m.at(hp, rot(x=dn)):
            def ring_(y, w, top, bot, r=.55):
                """Six points round the skull at distance y in front of the pivot; ridge on top."""
                return [V((w * .72, -y, bot)), V((w, -y, bot + (top - bot) * .38)), V((w * .40, -y, top - (top - bot) * .06)), V((0, -y, top)), V((-w * .40, -y, top - (top - bot) * .06)), V((-w, -y, bot + (top - bot) * .38)), V((-w * .72, -y, bot))]
            hull(m, G, [ring_(-.035, .062, .070, -.020), ring_(.03, .098, .100, -.012), ring_(.13, .098, .096, -.006), ring_(.27, .062, .056, -.004), ring_(.385, .030, .022, -.004), ring_(.420, .016, .006, -.004)], bevel=.004)
            # Binder covers laid along the snout as a gable.
            for s in (-1, 1):
                m.scorch = soot
                v = [V((s * .004, -.005, .112)), V((s * .120, .0, .066)), V((s * .122, -.150, .070)), V((s * .066, -.300, .030)), V((s * .004, -.330, .046)), V((s * .004, -.15, .108))]
                n_ = V((s * .4, 0, 1)).normalized() * .007
                f = [(0, 1, 2, 5), (5, 2, 3, 4), (11, 8, 7, 6), (10, 9, 8, 11), (0, 6, 7, 1), (1, 7, 8, 2), (2, 8, 9, 3), (3, 9, 10, 4), (4, 10, 11, 5), (5, 11, 6, 0)]
                m.add(K, [p + n_ for p in v] + v, f if s < 0 else [q[::-1] for q in f], bevel=.0025, sharp=40)
                m.scorch = None
                q = [V((s * .012, -.01, .1165)), V((s * .030, -.01, .108)), V((s * .024, -.30, .050)), V((s * .012, -.31, .053)), V((s * .012, -.15, .1125)), V((s * .030, -.15, .104))]
                g = [(0, 1, 5, 4), (4, 5, 2, 3)]
                m.add(R_, [p + n_ * .55 for p in q], g if s < 0 else [t[::-1] for t in g])
                # Lamps, hooded.
                c = V((s * .094, -.166, .030))
                d = V((s * .42, -1, .04)).normalized()
                qd = to(d)
                m.cyl(G, .036, .050, c - d * .010, qd, sides=14, bevel=.004)
                m.lathe(C, [(.036, 0), (.038, .008), (.034, .014), (.028, .010)], c + d * .014, qd, sides=14, caps=False)
                m.lathe('glow_red', [(.0285, 0), (.024, .008), (.012, .013), (0, .0145)], c + d * .018, qd, sides=12, caps=False)
                with m.at(c + d * .031, qd):
                    for a in (0, 90):
                        m.box(K, (.062, .0045, .004), (0, 0, 0), rot(z=a + 45), bevel=0)
                    m.lathe(K, [(.0125, -.002), (.0125, .003), (.0085, .003), (.0085, -.002)], sides=10, caps=False)
                hd = [c + d * y + V((s * x, 0, z)) for y, x, z in ((-.02, -.040, .030), (-.02, .012, .044), (-.02, .046, .010), (.052, -.046, .020), (.060, .008, .036), (.050, .044, .006))]
                th = [p + V((s * .003, 0, .005)) for p in hd]
                f = [(0, 1, 4, 3), (1, 2, 5, 4)]
                f = [t for t in f] + [tuple(i + 6 for i in t[::-1]) for t in f] + [(3, 4, 10, 9), (4, 5, 11, 10), (6, 7, 1, 0), (7, 8, 2, 1), (0, 3, 9, 6), (5, 2, 8, 11)]
                m.add(G, hd + th, [t[::-1] for t in f] if s > 0 else f, wear=.35)
                # Ring mechanism along the lip, and its teeth.
                rail = [V((s * .072, -.055, -.010)), V((s * .072, -.150, -.007)), V((s * .046, -.285, -.006)), V((s * .024, -.385, -.006))]
                m.tube(C, rail, .0075, sides=5, res=2)
                for i in range(7):
                    t = i / 6
                    k = min(int(t * 3), 2)
                    p = rail[k].lerp(rail[k + 1], t * 3 - k)
                    fang(m, p, (s * .22, -.10, -1), (-s, 0, 0), (.040, .046, .052, .050, .058, .074, .050)[i], .0068)
            # Nose: the point of a plumb bob.
            m.lathe(B, [(.020, 0), (.024, .010), (.018, .030), (.008, .056), (0, .078)], (0, -.405, .004), to((0, -1, -.10)), sides=10)
            m.box(K, (.10, .30, .004), (0, -.16, -.0085), bevel=0)

    jp = V((0, -.715, .815))
    with m.part('jaw', jp, 'head'):
        with m.at(jp, rot(x=dn + 3)):
            m.cyl(G, .024, .150, (0, 0, 0), side_on, sides=10, bevel=.003)
            def low(y, w, top, bot):
                return [V((w * .5, -y, bot)), V((w, -y, top)), V((w * .82, -y, top)), V((w * .40, -y, top - (top - bot) * .55)), V((-w * .40, -y, top - (top - bot) * .55)), V((-w * .82, -y, top)), V((-w, -y, top)), V((-w * .5, -y, bot))]
            hull(m, G, [low(-.02, .062, .0, -.040), low(.06, .070, .002, -.052), low(.16, .062, -.002, -.048), low(.29, .036, -.006, -.034), low(.370, .014, -.006, -.020)], bevel=.003)
            for s in (-1, 1):
                rail = [V((s * .060, -.045, .002)), V((s * .055, -.150, .0)), V((s * .034, -.275, -.004)), V((s * .013, -.355, -.005))]
                m.tube(C, rail, .0065, sides=5, res=2)
                for i in range(6):
                    t = (i + .5) / 6
                    k = min(int(t * 3), 2)
                    p = rail[k].lerp(rail[k + 1], t * 3 - k)
                    fang(m, p, (-s * .05, -.12, 1), (s * .2, 0, 0), (.030, .036, .040, .040, .046, .056)[i], .0062)
                m.box(YL, (.006, .22, .022), (s * .056, -.150, -.028), rot(z=-s * 7.5, y=s * 24), bevel=0)
            # Its tongue is the first foot of a tape.
            fr = tape(m, [(0, -.04, -.022), (0, -.15, -.020), (.004, -.28, -.012), (.016, -.385, -.030), (.030, -.420, -.085), (.028, -.405, -.135)], .034, X, 4, 0, 1)
            p, d, q, nr = fr[-1]
            m.box(C, (.036, .004, .018), p, to(d, front=nr), bevel=0)

    # Legs: folded rules over a steel bone.
    for f_, b_ in (('f', True), ('b', False)):
        for q, s in (('l', 1), ('r', -1)):
            n = f_ + q
            H = V((s * (.212 if b_ else .190), cw.y if b_ else hw.y, cw.z if b_ else hw.z))
            N = V((s * .222, -.215, .455)) if b_ else V((s * .204, .235, .500))
            with m.part('leg_' + n, H, 'body'):
                m.scorch = soot
                m.cyl(G, .052, .046, H, side_on, sides=12, bevel=.005)
                m.cyl(C, .022, .054, H, side_on, sides=6, bevel=0, smooth=False)
                d = (N - H).normalized()
                out = V((s, 0, 0))
                rod(m, G, H + d * .03, N - d * .02, .017, 8)
                rod(m, C, H + d * .10 + V((0, .035, 0)), N - d * .04 + V((0, .016, 0)), .008, 6)
                pin = N
                for i, (a_, x, l) in enumerate(((0, .030, 1), (0, -.028, 1), (-15, .022, .80), (13, .022, .86), (-27, .014, .62), (24, .014, .66))):
                    e = Matrix.Rotation(rad(a_), 3, 'X') @ (N - H) * l
                    ruler(m, H + out * x, H + e + out * x, .040 if i < 2 else .036, .007, out if i != 1 else -out, .020, 9 if i < 2 else 6)
                if b_:
                    ruler(m, H + d * .075 + V((s * .002, -.020, 0)), N - d * .045 + V((0, -.020, 0)), .036, .005, -Y, .012, 7)
                m.cyl(G, .030, .072, N, side_on, sides=10, bevel=.004)
                m.cyl(B, .014, .082, N, side_on, sides=6, bevel=0, smooth=False)
                m.scorch = None
            with m.part('shin_' + n, N, 'leg_' + n):
                m.scorch = soot
                m.cyl(G, .025, .050, N, side_on, sides=12, bevel=0)
                if b_:
                    F = V((s * .226, -.330, .070))
                    M_ = N.lerp(F, .5) + V((0, .010, 0))
                    chain = [(N, F)]
                else:
                    M_ = V((s * .208, .470, .270))
                    F = V((s * .212, .395, .070))
                    chain = [(N, M_), (M_, F)]
                    m.cyl(G, .024, .060, M_, side_on, sides=10, bevel=.004)
                    m.cyl(B, .012, .068, M_, side_on, sides=6, bevel=0, smooth=False)
                for a, c in chain:
                    rod(m, G, a, c, .015, 8, r2=.012)
                    for x in (-1, 1):
                        ruler(m, a + X * x * .021, c + X * x * .017, .034, .006, (x, 0, 0), .014, 8, ends=x == s)
                    dd = (c - a).normalized()
                    if b_:
                        ruler(m, a + dd * .035 + V((0, -.018, 0)), c - dd * .035 + V((0, -.015, 0)), .032, .005, -Y, .010, 9)
                    if a == N:
                        spring(m, C, a + dd * .05 + V((0, .026, 0)), a + dd * ((c - a).length * .62) + V((0, .022, 0)), .009, .0028, 5, 5, 3)
                # Foot: a tripod's, with survey pins for claws.
                m.cyl(B, .028, .034, F, to(F - chain[-1][0]), sides=10, bevel=.004)
                m.ball(K, .030, F + V((0, -.006, -.026)), scale=(1.05, 1.25, .8), seg=10, rings=6)
                for x, w_, l in ((-.026, -.25, .9), (0, 0, 1.1), (.026, .25, .9)):
                    p = F + V((x, -.020, -.022))
                    m.tube(C, [p, p + V((w_ * .03, -.036 * l, .010)), p + V((w_ * .08, -.074 * l, -.010)), p + V((w_ * .10, -.090 * l, -.046))], [.012, .011, .008, .001], sides=4, res=2, caps=False)
                p = F + V((0, .022, -.022))
                m.tube(C, [p, p + V((0, .026, .0)), p + V((0, .040, -.044))], [.010, .008, .001], sides=5, res=2, caps=False)
                m.scorch = None

    # Tail.
    tp = V((0, .592, .800))
    with m.part('tail', tp, 'body'):
        m.box(C, (.036, .022, .020), tp, bevel=.003)
        fr = tape(m, [tp, tp + V((0, .09, .015)), tp + V((.01, .20, .10)), tp + V((-.03, .255, .235)), tp + V((-.01, .225, .350)), tp + V((.05, .245, .450)), tp + V((.09, .335, .500))], .036, X, 5, 50, 1)
        p, d, q, nr = fr[-1]
        with m.at(p, to(d, front=nr)):
            m.box(C, (.040, .004, .026), (0, 0, 0), bevel=0)
            m.box(C, (.040, .020, .004), (0, .010, .013), bevel=0)
    crouch = {'body': (-9, 0, 0), 'neck': (14, 0, 12), 'head': (-10, 0, 10), 'jaw': (34, 0, 0), 'leg_fl': (-58, 0, 0), 'shin_fl': (22, 0, 0), 'leg_fr': (-22, 0, 0), 'shin_fr': (36, 0, 0),
              'leg_bl': (42, 0, 0), 'shin_bl': (-34, 0, 0), 'leg_br': (18, 0, 0), 'shin_br': (12, 0, 0), 'tail': (30, 0, 18)}
    return {'views': VIEWS(1.05, .62, crouch, more={
        'a': dict(eye=(1.15, -2.1, .75), aim=(0, -.10, .55), lens=46, res=(1000, 850)), 'b': dict(eye=(0, -2.9, .8), aim=(0, 0, .56), lens=60, res=(800, 850)),
        's': dict(eye=(2.7, -.1, .7), aim=(0, -.08, .58), lens=48, res=(1200, 800)), 'c': dict(eye=(-1.3, 1.9, 1.3), aim=(0, 0, .55), lens=46, res=(1000, 850)),
        'p': dict(eye=(1.2, -2.2, .55), aim=(0, -.15, .6), lens=42, res=(1100, 900), pose=crouch), 'q': dict(eye=(2.8, -.5, .7), aim=(0, -.1, .6), lens=42, res=(1200, 850), pose=crouch),
        'h': dict(eye=(.55, -1.75, .85), aim=(0, -.80, .82), lens=60, res=(900, 800), pose={'jaw': (24, 0, 0)}),
        'x': dict(eye=(1.6, -2.9, 1.2), aim=(0, 0, .8), lens=36, res=(1200, 1000), spread=.5, floor=False)})}


# ---- coverage drone --------------------------------------------------------------------------------------------------
@enemy
def coverage_drone(m):
    R = m.rng
    W, G, C, K, R_, L = 'paint_white', 'gunmetal', 'chrome', 'rubber', 'paint_red', 'glow_cyan'
    front = rot(x=90)                                                # local z runs forward
    side_on = rot(y=90)
    ec = V((0, -.150, -.005))
    fc = {s: V((s * .392, .015, .030)) for s in (1, -1)}

    with m.part('body', (0, 0, 0)):
        # The projector: a white enamel hood over a steel pan.
        slab(m, W, .390, .350, [-.030, -.020, .085, .125, .135], [(.985, .98), (1, 1), (.96, .95), (.80, .78), (.74, .72)], .045, bevel=.007)
        slab(m, G, .400, .360, [-.135, -.125, -.050, -.026], [(.72, .70), (.80, .78), (1, 1), (1, 1)], .045, bevel=.006)
        m.box(K, (.394, .354, .010), (0, 0, -.028), bevel=0)
        for s in (-1, 1):
            rivets(m, C, [(s * .1975, y, .030 + .018 * (i % 2) - .012) for i, y in enumerate((-.12, .0, .12))], .007, X * s)
            rivets(m, C, [(s * x, -.1725, z) for x, z in ((.168, .062), (.168, -.004))], .008, -Y)
            rivets(m, C, [(s * x, .1725, z) for x, z in ((.10, .070), (.10, -.006))], .007, Y)
            with m.at((s * .1905, .0, .066), rot(z=s * 90)):         # cooling slots
                for i in range(4):
                    m.box(K, (.15, .004, .005), (0, -.0015, .012 - i * .012), rot(x=0), bevel=0)
        # The stage: glass, lit from underneath, with a sheet still on it.
        m.box(G, (.270, .230, .014), (0, .010, .138), bevel=.004)
        m.box(L, (.236, .196, .004), (0, .010, .1445), bevel=0, emit=.16)
        m.box('glass', (.244, .204, .004), (0, .010, .1490), bevel=0)
        with m.at((.018, .006, .1522), rot(x=-90, z=7)):
            m.box('bone_paper', (.150, .0012, .190), bevel=0)
            decal(m, R_, .12, .016, (0, -.0010, .070))
            lines(m, K, .12, .11, 6, (0, -.0010, -.005), t=.005)
        # Mast and projection head, folded forward over the stage.
        ms = V((-.150, .130, .110))
        rod(m, C, ms, ms + V((0, 0, .235)), .011, 10)
        m.box(G, (.050, .050, .040), ms + V((0, 0, .020)), bevel=.006)
        m.box(G, (.044, .046, .044), ms + V((0, 0, .185)), bevel=.006)
        m.lathe(K, [(.020, 0), (.022, .006), (.020, .024), (.012, .028)], ms + V((-.022, 0, .185)), rot(y=-90), sides=9, smooth=False)
        hd = V((0, .000, .305))
        rod(m, C, ms + V((0, 0, .185)), hd + V((-.020, .03, -.010)), .009, 8)
        with m.at(hd, rot(x=6)):
            slab(m, W, .105, .125, [-.040, -.032, .008, .016], [(.86, .86), (1, 1), (1, 1), (.88, .88)], .018, bevel=.004)
            mark(m, R_, .040, (0, -.0625, -.018), t=.0015)
            m.cyl(G, .038, .030, (0, 0, -.050), sides=16, bevel=.004)
            m.cyl(L, .030, .004, (0, 0, -.0665), sides=14, bevel=0, emit=.35)
            for s in (-1, 1):
                m.box(G, (.006, .030, .060), (s * .056, .030, .030), bevel=0)
            with m.at((0, .010, .052), rot(x=-42)):                  # the mirror
                m.box(G, (.106, .100, .008), bevel=.003)
                m.box(C, (.096, .090, .003), (0, 0, -.005), bevel=0)
        # Face: a bezel with the gimbal ring in it.
        with m.at(ec, front):
            m.lathe(G, [(.160, -.030), (.160, .012), (.150, .026), (.134, .030), (.124, .022), (.122, -.02)], sides=28, caps=False)
            m.lathe(K, [(.124, -.004), (.06, -.05), (0, -.052)], sides=20, caps=False)
            m.lathe(R_, [(.1602, -.004), (.162, -.002), (.162, .005), (.1602, .007)], sides=28, caps=False)
            for i in range(8):
                a = 45 * i + 22.5
                rivets(m, C, [(math.cos(rad(a)) * .143, math.sin(rad(a)) * .143, .027)], .0075, Z)
        # Arms out to the fans.
        for s in (-1, 1):
            c = fc[s]
            for y in (-.055, .075):
                rod(m, G, (s * .180, y * .9 + .01, -.010), (c.x - s * .100, y * .8 + c.y, c.z - .004), .013, 8)
            m.box(G, (.050, .170, .050), (s * .205, .02, -.010), bevel=.008)
            with m.at(c):
                m.lathe(W, [(.128, -.045), (.146, -.050), (.156, -.040), (.158, .010), (.152, .036), (.142, .046), (.131, .042)], sides=28, caps=False)
                m.lathe(K, [(.131, .042), (.127, .020), (.127, -.030), (.129, -.046)], sides=28, caps=False)
                m.lathe(R_, [(.1572, -.022), (.1592, -.020), (.1594, -.008), (.1580, -.006)], sides=28, caps=False)
                for i in range(3):                                   # stator
                    a = 120 * i + (90 if s > 0 else 90)
                    m.box(G, (.104, .012, .016), rot(z=a) @ V((.076, 0, -.034)), rot(z=a) @ rot(x=20), bevel=0, wear=.3)
                m.lathe(G, [(0, -.062), (.018, -.056), (.027, -.040), (.027, -.018), (.0, -.016)], sides=12, caps=False)
                for q in (.052, .092):
                    m.ring(G, q, .0028, (0, 0, .043), sides=20, seg=4)
                for i in range(4):
                    a = 90 * i + 45
                    m.box(G, (.122, .004, .005), rot(z=a) @ V((.068, 0, .0435)), rot(z=a), bevel=0)
        # Underneath: the roll the ribbons come off, and a flex that was pulled out of a wall.
        m.box(G, (.330, .060, .034), (0, .0, -.146), bevel=.006)
        m.cyl('bone_paper', .030, .300, (0, .045, -.158), side_on, sides=14, bevel=0)
        for s in (-1, 1):
            m.box(G, (.010, .100, .060), (s * .158, .025, -.150), bevel=.003)
            m.cyl(C, .012, .014, (s * .160, .045, -.158), side_on, sides=8, bevel=0)
        m.tube(K, [(.09, .165, -.06), (.10, .225, -.09), (.085, .235, -.19), (.12, .21, -.28), (.10, .235, -.36)], .0085, sides=6, res=3, caps=False)
        with m.at((.10, .236, -.375), rot(x=-14)):
            m.box(K, (.036, .024, .040), (0, 0, -.004), bevel=.005)
            for x in (-.009, .009):
                m.box(C, (.003, .008, .022), (x, 0, -.034), bevel=0)
        # Back: a nameplate and one red slot.
        with m.at((0, .1745, -.080), rot(z=180)):
            m.box(R_, (.075, .006, .012), (0, 0, .0), bevel=.002)

    # The eye. Security camera, projector lens, one long hood.
    with m.part('eye', ec, 'body'):
        with m.at(ec, front):
            m.lathe(G, [(.110 * math.cos(rad(a)), .110 * math.sin(rad(a))) for a in (-90, -72, -54, -36, -18, 0, 18, 37)], sides=22, caps=False)
            m.lathe(K, [(.090, .062), (.060, .080), (0, .082)], sides=16, caps=False)
            m.lathe(G, [(.088, .058), (.090, .100), (.086, .116), (.078, .120), (.074, .112)], sides=24, caps=False)
            m.lathe(C, [(.0905, .078), (.0935, .081), (.0935, .092), (.0905, .095)], sides=24, caps=False)
            m.lathe(K, [(.076, .114), (.070, .096), (.052, .088)], sides=22, caps=False)
            for i in range(7):                                       # iris leaves
                with m.at((0, 0, .0895), rot(z=360 / 7 * i)):
                    m.add(G, [V((.062, -.022, 0)), V((.060, .034, .0)), V((.026, .024, .005)), V((.030, -.012, .005))], [(0, 1, 2, 3)], wear=.4)
            m.lathe(L, [(.040, .086), (.028, .093), (.011, .096)], sides=18, caps=False, emit=.8)
            m.lathe(K, [(.012, .095), (.010, .099), (0, .100)], sides=10, caps=False)          # the pupil
            m.lathe(L, [(.0745, .1125), (.0755, .1165), (.0790, .1205), (.0815, .1195)][::-1], sides=24, caps=False, emit=.55)
            m.lathe('glass', [(.0745, .112), (.062, .124), (.036, .134), (0, .138)], sides=22, caps=False)
        # Hood: a white visor. It gives the thing a brow.
        v, f = [], []
        n = 9
        for j, (y, r_, dz) in enumerate(((-.040, .1125, .0), (-.115, .106, .004), (-.182, .104, .008))):
            for i in range(n + 1):
                a = rad(lerp(14, 166, i / n))
                drop = .030 * abs(math.cos(a)) ** 2 if j == 2 else 0
                for t in (0, .006):
                    v.append(ec + V((math.cos(a) * (r_ + t), y + drop, math.sin(a) * (r_ + t) + dz)))
        q = lambda j, i, t: (j * (n + 1) + i) * 2 + t
        for j in range(2):
            for i in range(n):
                f += [(q(j, i, 1), q(j + 1, i, 1), q(j + 1, i + 1, 1), q(j, i + 1, 1)), (q(j, i, 0), q(j, i + 1, 0), q(j + 1, i + 1, 0), q(j + 1, i, 0))]
        for i in range(n):
            f += [(q(2, i, 0), q(2, i + 1, 0), q(2, i + 1, 1), q(2, i, 1)), (q(0, i, 1), q(0, i + 1, 1), q(0, i + 1, 0), q(0, i, 0))]
        for j in range(2):
            f += [(q(j, 0, 0), q(j + 1, 0, 0), q(j + 1, 0, 1), q(j, 0, 1)), (q(j, n, 1), q(j + 1, n, 1), q(j + 1, n, 0), q(j, n, 0))]
        side = lambda g: all(i % 2 == g[0] % 2 for i in g)
        m.add(W, v, [g for g in f if side(g) and g[0] % 2], smooth=True, wear=.2)
        m.add(K, v, [g for g in f if side(g) and not g[0] % 2], smooth=True, wear=0)
        m.add(G, v, [g for g in f if not side(g)])
        m.tube(R_, [v[q(2, i, 1)] for i in range(0, n + 1, 3)], .004, sides=4, res=3)
        for s in (-1, 1):
            m.cyl(G, .016, .014, ec + V((s * .112, -.060, .020)), side_on, sides=10, bevel=.002)
        m.box(R_, (.018, .085, .006), ec + V((0, -.105, .1165)), rot(x=-1.5), bevel=0)
        with m.part('muzzle', ec + V((0, -.145, 0)), 'eye'):
            pass

    for q, s in (('l', 1), ('r', -1)):
        with m.part('fan_' + q, fc[s], 'body'):
            with m.at(fc[s]):
                m.lathe(G, [(.026, -.014), (.029, -.008), (.029, .010), (.020, .024), (0, .030)], sides=12, caps=False)
                for i in range(5):
                    with m.at((0, 0, 0), rot(z=72 * i)):
                        g = []
                        for x, tw, ch in ((.024, 42, .044), (.070, 30, .056), (.118, 20, .046)):
                            c_, s_ = math.cos(rad(tw * s)), math.sin(rad(tw * s))
                            for a, t in ((-.5, 0), (.5, 0), (.5, .003), (-.5, .003)):
                                g.append(V((x, a * ch * c_, a * ch * s_ + t)))
                        f = [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(2) for i in range(4)] + [(3, 2, 1, 0), (8, 9, 10, 11)]
                        m.add(W, g[4:], [tuple(c - 4 for c in t) for t in f[4:8]] + [(4, 5, 6, 7)], wear=.25)
                        m.add(G, g[:8], f[:4] + [f[8]], wear=.3)

    # Cooling fins: a fan of plates standing behind it like a crest.
    fp = V((0, .172, .030))
    with m.part('fins', fp, 'body'):
        m.cyl(G, .050, .060, fp + V((0, .012, 0)), front, sides=16, bevel=.006)
        m.cyl(C, .018, .072, fp + V((0, .014, 0)), front, sides=6, bevel=0, smooth=False)
        for i in range(9):
            a = lerp(-72, 72, i / 8)
            l = .235 - .040 * abs(i - 4) / 4 - (.018 if i % 2 else 0)
            with m.at(fp + V((0, .022 + .006 * (i % 2), 0)), rot(y=a)):
                o = [(-.012, .030), (.012, .030), (.026, l * .55), (.026, l - .014), (.012, l), (-.012, l), (-.026, l - .014), (-.026, l * .55)]
                m.prism(G, o, .005, (0, -.0025, 0), bevel=0, wear=.0)
                w = [(-.0265, l * .72), (.0265, l * .72), (.0265, l - .014), (.012, l + .0008), (-.012, l + .0008), (-.0265, l - .014)]
                m.prism(W, w, .009, (0, -.0045, 0), bevel=.0015)
                for z in (.45, .58):
                    m.box(C, (.030, .008, .004), (0, 0, l * z), bevel=0)

    # Ribbons: the policy, all of it, trailing.
    for i, (x, y, l) in enumerate(((-.115, -.012, .52), (-.040, .012, .46), (.042, -.014, .56), (.118, .010, .43))):
        top = V((x, y, -.158))
        with m.part(f'ribbon_{i}', top, 'body'):
            s = -1 if i % 2 else 1
            Q = path([top, top + V((.004 * s, .010 * s, -l * .22)), top + V((-.012 * s, -.034 * s, -l * .48)), top + V((.010 * s, .030 * s, -l * .74)), top + V((.030 * s, -.022 * s, -l))], 4)
            w = .066
            sd = X.copy()
            rings, fr = [], []
            for j, p in enumerate(Q):
                d = (Q[min(j + 1, len(Q) - 1)] - Q[max(j - 1, 0)]).normalized()
                t = Matrix.Rotation(rad(26 * s * (j / len(Q)) ** 1.5), 3, d) @ X
                t = (t - d * t.dot(d)).normalized()
                n = t.cross(d).normalized()
                if n.y > 0:
                    n = -n
                fr.append((p, t, n))
                k = 1 if j < len(Q) - 1 else .55
                h = w / 2 * k
                rings.append([p - t * h + n * .0008, p + t * h + n * .0008, p + t * h - n * .0008, p - t * h - n * .0008])
            hull(m, 'bone_paper', rings)
            m.box(C, (w + .010, .010, .012), top + V((0, 0, .002)), bevel=0)                         # the clip it hangs by
            for j in range(len(Q) - 1):                                                               # print, on both faces
                (p0, t0, n0), (p1, t1, n1) = fr[j], fr[j + 1]
                head = j % 6 == 1
                for f_ in (1, -1):
                    for u in ((.30, .74) if not head else (.5,)):
                        e = .055 if not head else .30
                        x1 = w * (.38 if head else R.uniform(.12, .40))
                        P0, P1 = p0.lerp(p1, u - e), p0.lerp(p1, u + e)
                        N0 = (n0 + n1).normalized() * .0016 * f_
                        v = [P1 - t1 * w * .40 + N0, P1 + t1 * x1 + N0, P0 + t0 * x1 + N0, P0 - t0 * w * .40 + N0]
                        o = (0, 1, 2, 3) if (v[1] - v[0]).cross(v[2] - v[0]).dot(N0) > 0 else (3, 2, 1, 0)
                        m.add(R_ if head else K, v, [o])
    pose = {'body': (14, 10, 0), 'eye': (-26, 0, 22), 'fan_l': (0, 0, 30), 'fan_r': (0, 0, 10), 'fins': (-16, 0, 0), 'ribbon_0': (-40, 10, 0), 'ribbon_1': (-52, 0, 0), 'ribbon_2': (-34, -8, 0), 'ribbon_3': (-60, 0, 12)}
    return {'finish': {'ground': False}, 'views': VIEWS(1.0, -.1, pose, floor=False, more={
        'a': dict(eye=(1.15, -2.0, -.45), aim=(0, 0, -.13), lens=52, res=(1000, 950), floor=False), 'b': dict(eye=(0, -2.4, .0), aim=(0, 0, -.13), lens=54, res=(950, 950), floor=False),
        'c': dict(eye=(-1.1, 1.9, .9), aim=(0, 0, -.1), lens=52, res=(1000, 950), floor=False), 'q': dict(eye=(1.6, -1.7, .5), aim=(0, 0, -.1), lens=50, res=(1000, 950), pose=pose, floor=False),
        'p': dict(eye=(-.9, -2.2, -.6), aim=(0, 0, -.1), lens=50, res=(1000, 950), pose=pose, floor=False),
        'h': dict(eye=(.35, -1.0, .10), aim=(0, -.1, .02), lens=48, res=(900, 850), floor=False), 'far': dict(eye=(0, -10, -.6), aim=(0, 0, -.1), lens=200, res=(600, 600), floor=False, dark=True),
        'x': dict(eye=(1.2, -2.6, .3), aim=(0, 0, -.1), lens=36, res=(1100, 1000), spread=.8, floor=False)})}


if __name__ == '__main__':
    main()
