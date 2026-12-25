"""Modelling kit for Red Ledger HD. Runs inside Blender.

    import kit
    m = kit.Model('filing_cabinet')
    m.box('paint_grey', (.46, .62, 1.32), (0, 0, .66), bevel=.012)
    m.finish()          # writes assets/models/<folder>/<name>.glb
    m.preview('/tmp/x.png')

Conventions
  Units are metres, z is up. A thing's FRONT faces -Y in Blender, which is +Z in Godot.
  Weapons are the exception: they point along +Y, which is -Z (forward) in Godot.
  Material names are the keys in src/world/mats.gd. The game swaps in the real materials by name.
  Vertex colour: r = worn edge, g = ambient occlusion, b = grime, a = emission strength.
  UVs are in metres. Every primitive sets its own.

Moving parts
    with m.part('drawer', pivot=(0, -.3, 1.1), parent='body'):
        m.box(...)      # still in model space; the pivot becomes the part's origin
  Each part becomes its own named node in the GLB, parented as given.
"""
import bpy, bmesh, math, os, re, sys, random
import numpy as np
from contextlib import contextmanager
from mathutils import Vector, Matrix, Quaternion, Euler, bvhtree, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
TEX = os.path.join(ROOT, 'assets', 'tex')
V = Vector


def _defs():
    """Reads tile sizes and tints from the game's own material table, for previews."""
    s = open(os.path.join(ROOT, 'src', 'world', 'mats.gd')).read()
    tile = {k: float(v) for k, v in re.findall(r'"(\w+)": ([\d.]+)', s[s.index('const TILE'):s.index('const DEFS')])}
    out = {}
    for name, tex, params in re.findall(r'^\t"(\w+)": \["(\w+)", \{(.*)\}\],', s, re.M):
        d = {'tex': tex, 'tile': tile[tex], 'tint': (1, 1, 1), 'emit': None, 'energy': 0, 'rough_mul': 1, 'rough_add': 0, 'tint_metal': 0}
        for key in ('tint', 'emission'):
            t = re.search(r'"%s": Color\("(\w+)"\)' % key, params)
            f = re.search(r'"%s": Color\(([\d., ]+)\)' % key, params)
            c = None
            if t:
                h = t.group(1)
                c = tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
            elif f:
                c = tuple(float(q) ** 2.2 for q in f.group(1).split(','))[:3]
            if c:
                d['tint' if key == 'tint' else 'emit'] = c
        for key, slot in (('emission_energy', 'energy'), ('rough_mul', 'rough_mul'), ('rough_add', 'rough_add'), ('tint_metal', 'tint_metal')):
            t = re.search(r'"%s": ([\d.]+)' % key, params)
            if t:
                d[slot] = float(t.group(1))
        out[name] = d
    return out


DEFS = _defs()


def material(name):
    """The game's material rebuilt from its textures, for previews."""
    key = '~' + name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    if name not in DEFS and not name.startswith('glass'):
        raise KeyError(f'{name!r} is not in src/world/mats.gd')
    mt = bpy.data.materials.new(key)
    mt.use_nodes = True
    nt = mt.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    if name.startswith('glass'):
        b.inputs['Base Color'].default_value = (.5, .6, .6, 1) if name != 'glass_red' else (.6, .02, .03, 1)
        b.inputs['Transmission Weight'].default_value = .9
        b.inputs['Roughness'].default_value = .05 if name == 'glass' else .35
        return mt
    d = DEFS[name]
    uv = N.new('ShaderNodeUVMap')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / d['tile'],) * 3
    L.new(uv.outputs[0], mp.inputs[0])

    def img(sfx, cs):
        t = N.new('ShaderNodeTexImage')
        p = os.path.join(TEX, f"{d['tex']}_{sfx}.webp")
        if os.path.exists(p):
            t.image = bpy.data.images.load(p, check_existing=True)
            t.image.colorspace_settings.name = cs
            t.image.alpha_mode = 'CHANNEL_PACKED'
        L.new(mp.outputs[0], t.inputs[0])
        return t
    a, n = img('a', 'sRGB'), img('n', 'Non-Color')
    met = N.new('ShaderNodeMapRange')
    met.inputs['From Min'].default_value = .5
    L.new(a.outputs['Alpha'], met.inputs[0])
    col = N.new('ShaderNodeAttribute')
    col.attribute_name = 'Color'
    sep = N.new('ShaderNodeSeparateColor')
    L.new(col.outputs['Color'], sep.inputs[0])
    tint = N.new('ShaderNodeMix')
    tint.data_type = 'RGBA'
    tint.blend_type = 'MULTIPLY'
    tint.inputs['Factor'].default_value = 1
    L.new(a.outputs['Color'], tint.inputs['A'])
    tint.inputs['B'].default_value = (*d['tint'], 1)
    occ = N.new('ShaderNodeMix')
    occ.data_type = 'RGBA'
    occ.blend_type = 'MULTIPLY'
    occ.inputs['Factor'].default_value = .8
    L.new(tint.outputs['Result'], occ.inputs['A'])
    L.new(sep.outputs['Green'], occ.inputs['B'])
    wear = N.new('ShaderNodeMix')
    wear.data_type = 'RGBA'
    L.new(sep.outputs['Red'], wear.inputs['Factor'])
    L.new(occ.outputs['Result'], wear.inputs['A'])
    wear.inputs['B'].default_value = (.3, .3, .29, 1)
    L.new(wear.outputs['Result'], b.inputs['Base Color'])
    L.new(met.outputs[0], b.inputs['Metallic'])
    sn = N.new('ShaderNodeSeparateColor')
    L.new(n.outputs['Color'], sn.inputs[0])
    r = N.new('ShaderNodeMath')
    r.operation = 'MULTIPLY_ADD'
    L.new(sn.outputs['Blue'], r.inputs[0])
    r.inputs[1].default_value = d['rough_mul']
    r.inputs[2].default_value = d['rough_add']
    L.new(r.outputs[0], b.inputs['Roughness'])
    if d['emit']:
        b.inputs['Emission Color'].default_value = (*d['emit'], 1)
        b.inputs['Emission Strength'].default_value = d['energy'] * .8
    return mt


def blank(name):
    """What gets exported: a name and nothing else. The game has the real thing."""
    if name not in DEFS and not name.startswith('glass'):
        raise KeyError(f'{name!r} is not in src/world/mats.gd')
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    return m


def rot(x=0, y=0, z=0):
    """Rotation in degrees, applied x then y then z."""
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def _mat4(loc, r):
    m = r.to_4x4() if r is not None else Matrix.Identity(4)
    return Matrix.Translation(V(loc)) @ m


class Model:
    def __init__(self, name, folder='props', seed=1):
        self.name, self.folder = name, folder
        self.rng = random.Random(seed)
        self.parts = {}
        self.order = []
        self.cur = None
        self.xf = Matrix.Identity(4)
        self._open(name, (0, 0, 0), None)

    def _open(self, name, pivot, parent):
        if name not in self.parts:
            bm = bmesh.new()
            bm.loops.layers.uv.new('UVMap')
            bm.loops.layers.float_color.new('Color')
            self.parts[name] = {'bm': bm, 'mats': [], 'pivot': V(pivot), 'parent': parent}
            self.order.append(name)
        self.cur = self.parts[name]

    @contextmanager
    def part(self, name, pivot=(0, 0, 0), parent=None):
        old = self.cur
        self._open(name, pivot, parent or self.name)
        yield self
        self.cur = old

    @contextmanager
    def at(self, loc=(0, 0, 0), r=None, scale=None):
        """Everything inside is placed relative to this frame."""
        old = self.xf
        s = Matrix.Diagonal((*((scale,) * 3 if isinstance(scale, (int, float)) else scale), 1)) if scale else Matrix.Identity(4)
        self.xf = old @ _mat4(loc, r) @ s
        yield self
        self.xf = old

    # ---- adding geometry
    def add(self, mat, verts, faces, uvs=None, smooth=False, wear=None, bevel=0, segs=1, emit=1.0, sharp=30, uvscale=1.0):
        """verts: list of 3-vectors in the current frame. faces: index lists, anticlockwise from outside.
        uvs: per face corner in metres, or None for box mapping. bevel: edge bevel width; bevels get edge wear."""
        t = bmesh.new()
        uvl = t.loops.layers.uv.new('UVMap')
        cl = t.loops.layers.float_color.new('Color')
        vs = [t.verts.new(V(v)) for v in verts]
        fs = []
        for i, f in enumerate(faces):
            try:
                q = t.faces.new([vs[j] for j in f])
            except ValueError:
                continue
            fs.append((q, i))
        t.normal_update()
        if uvs is not None:
            for q, i in fs:
                for l, uv in zip(q.loops, uvs[i]):
                    l[uvl].uv = uv
        for f in t.faces:
            for l in f.loops:
                l[cl] = (0, 1, 0, emit)
        if bevel > 0:
            es = [e for e in t.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp)]
            if es:
                r = bmesh.ops.bevel(t, geom=es, offset=bevel, offset_type='OFFSET', segments=segs, profile=.5, affect='EDGES', clamp_overlap=True, harden_normals=False)
                for f in r['faces']:
                    f.smooth = True
                    for l in f.loops:
                        l[cl] = (1, 1, 0, emit)
        t.normal_update()
        shift = V((self.rng.random() * 3, self.rng.random() * 3))   # so neighbours never share a scratch
        if uvs is None:
            for f in t.faces:
                n = f.normal
                a = max(range(3), key=lambda k: abs(n[k]))
                for l in f.loops:
                    c = l.vert.co
                    l[uvl].uv = (V((c.y, c.z)) if a == 0 else V((c.x, c.z)) if a == 1 else V((c.x, c.y))) * uvscale + shift
        else:
            for f in t.faces:
                for l in f.loops:
                    l[uvl].uv += shift
        if smooth:
            for f in t.faces:
                f.smooth = True
        if wear is not None:
            for f in t.faces:
                for l in f.loops:
                    q = l[cl]
                    l[cl] = (wear, q[1], q[2], q[3])
        self._merge(t, mat)

    def _merge(self, t, mat):
        p = self.cur
        if mat not in p['mats']:
            p['mats'].append(mat)
        mi = p['mats'].index(mat)
        t.transform(self.xf)
        if self.xf.determinant() < 0:
            bmesh.ops.reverse_faces(t, faces=t.faces[:])
        for f in t.faces:
            f.material_index = mi
        me = bpy.data.meshes.new('t')
        t.to_mesh(me)
        t.free()
        p['bm'].from_mesh(me)
        bpy.data.meshes.remove(me)

    # ---- primitives
    def box(self, mat, size, loc=(0, 0, 0), r=None, bevel=.006, segs=1, taper=(1, 1), **k):
        """taper scales the top in x and y."""
        x, y, z = (s / 2 for s in size)
        tx, ty = taper
        v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * tx, -y * ty, z), (x * tx, -y * ty, z), (x * tx, y * ty, z), (-x * tx, y * ty, z)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        with self.at(loc, r):
            self.add(mat, v, f, bevel=min(bevel, min(x, y, z) * .8), segs=segs, **k)

    def lathe(self, mat, profile, loc=(0, 0, 0), r=None, sides=24, smooth=True, arc=360, caps=True, **k):
        """profile: [(radius, z), ...] from bottom to top, spun around z."""
        n = sides if arc == 360 else sides + 1
        vs, fs, uv = [], [], []
        run = [0]
        for a, b in zip(profile, profile[1:]):
            run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        rm = max(p[0] for p in profile)
        for (rad, z) in profile:
            for j in range(n):
                t = math.radians(arc) * j / sides
                vs.append((rad * math.cos(t), rad * math.sin(t), z))
        for i in range(len(profile) - 1):
            for j in range(sides):
                a, b = i * n + j, i * n + (j + 1) % n
                fs.append((a, b, b + n, a + n))
                u0, u1 = math.radians(arc) * rm * j / sides, math.radians(arc) * rm * (j + 1) / sides
                uv.append([(u0, run[i]), (u1, run[i]), (u1, run[i + 1]), (u0, run[i + 1])])
        if caps and arc == 360:
            for i, flip in ((0, True), (len(profile) - 1, False)):
                if profile[i][0] > 1e-4:
                    ring = [i * n + j for j in range(n)]
                    fs.append(tuple(reversed(ring)) if flip else tuple(ring))
                    uv.append([(vs[q][0], vs[q][1]) for q in fs[-1]])
        with self.at(loc, r):
            self._smooth_add(mat, vs, fs, uv, smooth, **k)

    def _smooth_add(self, mat, vs, fs, uv, smooth, sharp=38, wear_edges=True, **k):
        """Smooth shaded, except where the surface really turns; those edges get worn."""
        self.add(mat, vs, fs, uv, smooth=smooth, **k)

    def cyl(self, mat, rad, h, loc=(0, 0, 0), r=None, sides=24, bevel=.004, rad2=None, **k):
        """Cylinder along z, centred on loc."""
        r2 = rad if rad2 is None else rad2
        b = min(bevel, rad * .45, h * .3)
        p = [(rad - b, -h / 2), (rad, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2)] if b > 0 else [(rad, -h / 2), (r2, h / 2)]
        self.lathe(mat, p, loc, r, sides, **k)

    def ring(self, mat, rad, tube, loc=(0, 0, 0), r=None, sides=28, seg=10, arc=360, **k):
        """Torus around z."""
        vs, fs, uv = [], [], []
        n = sides if arc == 360 else sides + 1
        for j in range(n):
            t = math.radians(arc) * j / sides
            for i in range(seg):
                a = 2 * math.pi * i / seg
                q = rad + tube * math.cos(a)
                vs.append((q * math.cos(t), q * math.sin(t), tube * math.sin(a)))
        for j in range(sides):
            for i in range(seg):
                a, b = j * seg + i, ((j + 1) % n) * seg + i
                a2, b2 = j * seg + (i + 1) % seg, ((j + 1) % n) * seg + (i + 1) % seg
                fs.append((a, b, b2, a2))
                U, W = math.radians(arc) * rad / sides, 2 * math.pi * tube / seg
                uv.append([(U * j, W * i), (U * (j + 1), W * i), (U * (j + 1), W * (i + 1)), (U * j, W * (i + 1))])
        with self.at(loc, r):
            self.add(mat, vs, fs, uv, smooth=True, **k)

    def ball(self, mat, rad, loc=(0, 0, 0), r=None, scale=(1, 1, 1), seg=20, rings=12, cut=(0, 1), **k):
        """Ellipsoid. cut keeps part of it from bottom (0) to top (1)."""
        p = []
        for i in range(rings + 1):
            t = math.pi * (cut[0] + (cut[1] - cut[0]) * i / rings)
            p.append((max(rad * math.sin(t), 0), -rad * math.cos(t)))
        with self.at(loc, r, scale):
            self.lathe(mat, p, sides=seg, caps=cut != (0, 1), **k)

    def tube(self, mat, pts, rad, sides=10, caps=True, smooth_path=True, res=6, **k):
        """Hose, cable or bent pipe through points. rad may be a list, one per point."""
        P = [V(p) for p in pts]
        R = list(rad) if isinstance(rad, (list, tuple)) else [rad] * len(P)
        if smooth_path and len(P) > 2:
            Q, S = [], []
            E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
            for i in range(1, len(E) - 2):
                for j in range(res):
                    t = j / res
                    a, b, c, d = E[i - 1], E[i], E[i + 1], E[i + 2]
                    Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
                    S.append(R[i - 1] * (1 - t) + R[i] * t)
            P, R = Q + [P[-1]], S + [R[-1]]
        vs, fs, uv = [], [], []
        up = V((0, 0, 1))
        d0 = (P[1] - P[0]).normalized()
        nrm = d0.cross(up if abs(d0.z) < .9 else V((1, 0, 0))).normalized()
        run = 0
        runs = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            nrm = (nrm - d * nrm.dot(d)).normalized()
            bi = d.cross(nrm)
            if i:
                run += (p - P[i - 1]).length
            runs.append(run)
            for j in range(sides):
                a = 2 * math.pi * j / sides
                vs.append(p + (nrm * math.cos(a) + bi * math.sin(a)) * R[i])
        for i in range(len(P) - 1):
            for j in range(sides):
                a, b = i * sides + j, i * sides + (j + 1) % sides
                fs.append((a, b, b + sides, a + sides))
                U = 2 * math.pi * R[i] / sides
                uv.append([(U * j, runs[i]), (U * (j + 1), runs[i]), (U * (j + 1), runs[i + 1]), (U * j, runs[i + 1])])
        if caps:
            fs.append(tuple(reversed(range(sides))))
            uv.append([(0, 0)] * sides)
            fs.append(tuple(range((len(P) - 1) * sides, len(P) * sides)))
            uv.append([(0, 0)] * sides)
        self.add(mat, vs, fs, uv, smooth=True, **k)

    def prism(self, mat, outline, depth, loc=(0, 0, 0), r=None, bevel=.004, segs=1, **k):
        """Extrudes a 2D outline (x, z), anticlockwise seen from the front, back along +y by depth."""
        n = len(outline)
        v = [(x, 0, z) for x, z in outline] + [(x, depth, z) for x, z in outline]
        f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
        f += [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
        with self.at(loc, r):
            self.add(mat, v, f, bevel=bevel, segs=segs, **k)

    def sheet(self, mat, w, h, loc=(0, 0, 0), r=None, curl=.0, crumple=.0, thick=.0012, res=(6, 6), seed=None, **k):
        """A piece of paper lying in xy, w by h, two sided. curl bends it, crumple roughs it up."""
        nx, ny = res
        s = self.rng.random() * 100 if seed is None else seed
        vs, fs, uv = [], [], []
        for side in (0, 1):
            for j in range(ny + 1):
                for i in range(nx + 1):
                    x, y = w * (i / nx - .5), h * (j / ny - .5)
                    z = curl * ((2 * j / ny - 1) ** 2 + .4 * (2 * i / nx - 1) ** 2)
                    z += crumple * noise.noise(V((x * 9 / max(w, .1), y * 9 / max(h, .1), s)))
                    vs.append((x, y, z - side * thick))
        n = (nx + 1) * (ny + 1)
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                q = (a, a + 1, a + nx + 2, a + nx + 1)
                t = [(vs[c][0], vs[c][1]) for c in q]
                fs.append(q)
                uv.append(t)
                fs.append(tuple(c + n for c in reversed(q)))
                uv.append(list(reversed(t)))
        with self.at(loc, r):
            self.add(mat, vs, fs, uv, smooth=crumple == 0, **k)

    def stack(self, w, d, h, loc=(0, 0, 0), r=None, n=None, mess=.012):
        """A pile of paper as slabs that do not quite line up."""
        n = n or max(2, int(h / .03))
        z = 0
        R = self.rng
        with self.at(loc, r):
            for i in range(n):
                t = h / n * R.uniform(.7, 1.3)
                self.box('paper_stack', (w * R.uniform(.94, 1), d * R.uniform(.94, 1), t), (R.uniform(-mess, mess), R.uniform(-mess, mess), z + t / 2), rot(z=R.uniform(-4, 4) * mess / .012), bevel=.002)
                z += t
            self.sheet('paper', w, d, (0, 0, z + .002), rot(z=R.uniform(-9, 9)), curl=.004)

    def bolts(self, mat, pts, rad=.008, h=.005, r=None, sides=6):
        for p in pts:
            self.cyl(mat, rad, h, p, r, sides=sides, bevel=rad * .25, smooth=False)

    def vents(self, mat, w, h, n, loc, r=None, depth=.006, dark='void'):
        """A louvred grille in the xz plane facing -y."""
        with self.at(loc, r):
            self.box(dark, (w, .002, h), (0, .001, 0), bevel=0)
            for i in range(n):
                self.box(mat, (w, depth, h / n * .45), (0, -depth / 2, h * ((i + .5) / n - .5)), rot(x=25), bevel=.0012)

    def text(self, mat, words, size, loc=(0, 0, 0), r=None, depth=.002, align='CENTER', font='Inter.woff2', spacing=1.0, **k):
        """Raised lettering in the xz plane facing -y. size is the cap height, near enough."""
        c = bpy.data.curves.new('txt', 'FONT')
        c.body, c.size, c.extrude, c.align_x, c.align_y = words, size * 1.38, depth / 2, align, 'CENTER'
        c.space_character = spacing
        c.font = bpy.data.fonts.load(os.path.join(ROOT, 'assets', 'fonts', font), check_existing=True)
        c.resolution_u = 3
        o = bpy.data.objects.new('txt', c)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        vs = [(v.co.x, -v.co.z, v.co.y) for v in me.vertices]
        fs = [tuple(p.vertices) for p in me.polygons]
        with self.at(loc, r):
            self.add(mat, vs, fs, **k)
        bpy.data.objects.remove(o)

    def mesh_from_object(self, obj, mat, smooth=True):
        """Brings in a mesh made some other way (skin modifier, metaballs, text). Box mapped if it has no UVs."""
        dg = bpy.context.evaluated_depsgraph_get()
        me = obj.evaluated_get(dg).to_mesh()
        vs = [obj.matrix_world @ v.co for v in me.vertices]
        fs = [tuple(p.vertices) for p in me.polygons]
        uv = None
        if me.uv_layers.active:
            d = me.uv_layers.active.data
            uv = [[tuple(d[l].uv) for l in p.loop_indices] for p in me.polygons]
        self.add(mat, vs, fs, uv, smooth=smooth)

    # ---- finishing
    def _occlusion(self, ground, reach, rays):
        """Ambient occlusion per corner, traced against the whole model."""
        vs, fs = [], []
        for n in self.order:
            bm = self.parts[n]['bm']
            bm.verts.index_update()
            o = len(vs)
            vs += [v.co.copy() for v in bm.verts]
            fs += [tuple(v.index + o for v in f.verts) for f in bm.faces]
        if not fs:
            return
        tree = bvhtree.BVHTree.FromPolygons(vs, fs)
        R = np.random.default_rng(3)
        D = R.normal(size=(rays, 3))
        D /= np.linalg.norm(D, axis=1)[:, None]
        D = [V(d) for d in D]
        zs = [v.z for v in vs]
        lo, hi = min(zs), max(zs)
        for n in self.order:
            bm = self.parts[n]['bm']
            cl = bm.loops.layers.float_color['Color']
            cache = {}
            for f in bm.faces:
                fn = f.normal
                for l in f.loops:
                    nn = l.vert.normal if f.smooth else fn
                    key = (l.vert.index, round(nn.x, 1), round(nn.y, 1), round(nn.z, 1))
                    if key not in cache:
                        o = l.vert.co + nn * .004
                        occ = tot = 0
                        for d in D:
                            c = d.dot(nn)
                            dd = d if c > 0 else -d
                            c = abs(c)
                            tot += c
                            h = tree.ray_cast(o, dd, reach)
                            if h[0] is not None:
                                occ += c * (1 - .6 * h[3] / reach)
                            elif ground and dd.z < 0 and (o.z - lo) / -dd.z < reach:
                                occ += c * .7
                        cache[key] = max(0, 1 - occ / tot)
                    a = cache[key]
                    q = l[cl]
                    low = max(0, 1 - (l.vert.co.z - lo) / .35) if ground else 0
                    l[cl] = (q[0] * min(1, a * 1.4), a, min(1, (1 - a) * .55 + low * .3), q[3])

    def _face_out(self, low, views=30, rays=44):
        """The game does not draw the backs of surfaces. Looks at the model from all round, turns over any piece that
        shows only its back, and gives a second side to any that shows both."""
        vs, fs, who, glass, pieces = [], [], [], [], []
        for n in self.order:
            if n.startswith('hand_'):
                continue            # the open ends of the sleeves are behind the player
            p = self.parts[n]
            bm = p['bm']
            bm.verts.index_update()
            seen = set()
            o = len(vs)
            vs += [v.co.copy() for v in bm.verts]
            for f0 in bm.faces:
                if f0 in seen:
                    continue
                k, todo, own = len(pieces), [f0], []
                seen.add(f0)
                while todo:
                    f = todo.pop()
                    own.append(f)
                    for v in f.verts:
                        for g in v.link_faces:
                            if g not in seen:
                                seen.add(g)
                                todo.append(g)
                pieces.append((bm, own))
                for f in own:
                    fs.append(tuple(v.index + o for v in f.verts))
                    who.append(k)
                    glass.append(p['mats'][f.material_index].startswith('glass'))
                if p['mats'][f0.material_index] == 'grate':
                    pieces[k] = None    # drawn from both sides already
        if not fs:
            return
        tree = bvhtree.BVHTree.FromPolygons(vs, fs)
        P = np.array(vs)
        mid, R = (P.min(0) + P.max(0)) / 2, np.linalg.norm(P.max(0) - P.min(0)) / 2
        front, back = np.zeros(len(pieces), int), np.zeros(len(pieces), int)
        for i in range(views):
            el, az = math.radians(low + (80 - low) * ((i * .618034 + .31) % 1)), i * 2.399963 + .7
            d = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
            u = np.cross(d, [0, 0, 1])
            u /= np.linalg.norm(u)
            v = np.cross(u, d)
            a, b = (P - mid) @ u, (P - mid) @ v
            for x in np.linspace(a.min(), a.max(), rays + 2)[1:-1]:
                for y in np.linspace(b.min(), b.max(), rays + 2)[1:-1]:
                    at = V(mid + d * R * 2.2 + u * x + v * y)
                    inside = set()
                    for _ in range(6):
                        loc, nr, ix, _d = tree.ray_cast(at, V(-d))
                        if ix is None:
                            break
                        c, k = nr.dot(V(d)), who[ix]
                        if abs(c) > .04 and k not in inside:    # the far side of a glass box is not a fault
                            (front if c > 0 else back)[k] += 1
                        inside.add(k)
                        if not glass[ix]:
                            break
                        at = loc - V(d) * 1e-4
        turned = lined = 0
        for k, q in enumerate(pieces):
            if q is None or back[k] < 2:
                continue
            bm, own = q
            if back[k] > 6 * front[k]:
                bmesh.ops.reverse_faces(bm, faces=own)
                turned += 1
            elif back[k] > .004 * front[k]:
                g = bmesh.ops.duplicate(bm, geom=own + list({e for f in own for e in f.edges}) + list({v for f in own for v in f.verts}))
                bmesh.ops.reverse_faces(bm, faces=[f for f in g['geom'] if isinstance(f, bmesh.types.BMFace)])
                lined += 1
        for n in self.order:
            self.parts[n]['bm'].normal_update()
        if turned or lined:
            print(f'  {self.name}: {turned} pieces turned the right way out, {lined} given a second side')

    def finish(self, ground=True, reach=None, rays=20, export=True):
        self._face_out(-10 if self.folder == 'props' else -35)
        size = 0
        for n in self.order:
            for v in self.parts[n]['bm'].verts:
                size = max(size, v.co.length)
        self._occlusion(ground, reach or min(max(size * .35, .05), .6), rays)
        self.objects = {}
        for n in self.order:
            p = self.parts[n]
            me = bpy.data.meshes.new(n)
            bm = p['bm']
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bm.transform(Matrix.Translation(-p['pivot']))
            bm.to_mesh(me)
            for m in p['mats']:
                me.materials.append(blank(m))
            if len(me.color_attributes):
                me.color_attributes.active_color_index = 0
                me.color_attributes.render_color_index = 0
            o = bpy.data.objects.new(n, me)
            bpy.context.scene.collection.objects.link(o)
            self.objects[n] = o
            if me.polygons:
                md = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
                md.keep_sharp = True
                md.weight = 80
        for n in self.order:
            p = self.parts[n]
            o = self.objects[n]
            if p['parent']:
                o.parent = self.objects[p['parent']]
                o.location = p['pivot'] - self.parts[p['parent']]['pivot']
            else:
                o.location = p['pivot']
        bpy.context.view_layer.update()
        tris = sum(len(q.vertices) - 2 for o in self.objects.values() for q in o.data.polygons)
        if export:
            out = os.path.join(ROOT, 'assets', 'models', self.folder)
            os.makedirs(out, exist_ok=True)
            for o in bpy.context.scene.objects:
                o.select_set(o.name in self.objects)
            bpy.ops.export_scene.gltf(filepath=os.path.join(out, self.name + '.glb'), use_selection=True, export_apply=True, export_yup=True,
                                      export_tangents=False, export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
        print(f'model {self.name}: {len(self.order)} parts, {tris} triangles', flush=True)
        return tris

    def preview(self, path, eye=None, aim=None, lens=50, res=(900, 700), samples=24, floor=True):
        """Renders the model with the game's textures under neutral light."""
        studio()
        lo, hi = V((9, 9, 9)), V((-9, -9, -9))
        for o in self.objects.values():
            for i, mt in enumerate(o.data.materials):
                if not mt.name.startswith('~'):
                    o.data.materials[i] = material(mt.name.split('.')[0])
            for c in o.bound_box:
                w = o.matrix_world @ V(c)
                lo = V(map(min, lo, w))
                hi = V(map(max, hi, w))
        mid, size = (lo + hi) / 2, (hi - lo).length
        aim = V(aim) if aim is not None else mid
        eye = V(eye) if eye is not None else mid + V((.55, -1.1, .45)).normalized() * size * 1.55
        shot(path, eye, aim, lens, res, samples, lo.z if floor else None, size)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for a in ('cycles', 'io_scene_gltf2'):
        bpy.ops.preferences.addon_enable(module=a)


def studio():
    s = bpy.context.scene
    if s.camera:
        return
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'
    s.cycles.use_denoising = True
    s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .18, .21, 1)
    s.camera = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    s.collection.objects.link(s.camera)


def shot(path, eye, aim, lens, res, samples, floor_z, size):
    s = bpy.context.scene
    for o in [o for o in s.objects if o.name.startswith('_')]:
        bpy.data.objects.remove(o)
    for i, (d, e, c, a) in enumerate((((-.7, -.8, 1.1), 22, (1, .93, .82), .5), ((1.2, -.2, .5), 9, (.6, .75, 1), .8), ((.2, 1.2, .9), 18, (.8, .88, 1), .5))):
        l = bpy.data.objects.new(f'_l{i}', bpy.data.lights.new(f'_l{i}', 'AREA'))
        l.data.energy = e * size * size * 1.6
        l.data.size = a * size
        l.data.color = c
        l.location = aim + V(d).normalized() * size * 1.7
        l.rotation_euler = (aim - l.location).to_track_quat('-Z', 'Y').to_euler()
        s.collection.objects.link(l)
    if floor_z is not None:
        me = bpy.data.meshes.new('_floor')
        q = size * 12
        me.from_pydata([(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)], [], [(0, 1, 2, 3)])
        f = bpy.data.objects.new('_floor', me)
        f.location.z = floor_z
        mt = bpy.data.materials.get('_floor') or bpy.data.materials.new('_floor')
        mt.use_nodes = True
        mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.10, .10, .11, 1)
        mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5
        me.materials.append(mt)
        s.collection.objects.link(f)
    c = s.camera
    c.data.lens = lens
    c.data.clip_start = .01
    c.location = eye
    c.rotation_euler = (aim - eye).to_track_quat('-Z', 'Y').to_euler()
    s.cycles.samples = samples
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = path
    s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)


def main(builders, folder):
    """Command line for a file of builders:  -- [--shots DIR] [name ...]
    builders: {name: function(Model)}. Each function fills in the model it is given."""
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    shots = None
    if '--shots' in a:
        i = a.index('--shots')
        shots = a[i + 1]
        del a[i:i + 2]
        os.makedirs(shots, exist_ok=True)
    for name, f in builders.items():
        if a and name not in a:
            continue
        reset()
        m = Model(name, folder, seed=sum(map(ord, name)))
        opts = f(m) or {}
        m.finish(**opts.get('finish', {}))
        if shots:
            views = opts.get('views', [{}])
            for i, v in enumerate(views):
                m.preview(os.path.join(shots, name + (f'_{i}' if len(views) > 1 else '') + '.png'), **v)
