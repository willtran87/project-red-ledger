"""First-person weapons.  Blender -b --factory-startup -P art/weapons.py -- [--shots DIR] [name ...]

They point along +y with z up, and the origin is in the palm of the trigger hand. The player's eye is at about
(-0.12, -0.42, 0.20), so the backs, tops and left sides are what gets looked at.
Hands are the parts hand_r and hand_l (art/hands.py)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import numpy as np
import kit, hands
from kit import rot, V
from hands import Glove, sd_box, sd_rod, sd_any

W = {}
EYE = (-.12, -.42, .20)
FP = dict(eye=EYE, aim=(-.12, .30, .20), lens=13.2, res=(1600, 900), floor=False, samples=40)      # 75 degrees, top to bottom


DEBUG = [dict(eye=e, aim=(0, .02, 0), lens=60, res=(800, 700), floor=False, samples=12) for e in ((.8, .1, .1), (.25, -.75, .0), (-.6, .5, -.1), (0, .1, -.8))] if os.environ.get('HANDS') else []


def weapon(f):
    W[f.__name__] = f
    return f


# ---- shapes: (verts, faces) for carving
def _place(vs, loc, r):
    M = (r or rot()).to_4x4()
    return [tuple(M @ V(v) + V(loc)) for v in vs]


def s_prism(outline, depth, loc=(0, 0, 0), r=None):
    n = len(outline)
    v = [(x, 0, z) for x, z in outline] + [(x, depth, z) for x, z in outline]
    f = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
    return _place(v, loc, r), f


def s_box(size, loc=(0, 0, 0), r=None):
    x, y, z = (s / 2 for s in size)
    v, f = s_prism([(-x, -z), (x, -z), (x, z), (-x, z)], 2 * y)
    return _place([(a, b - y, c) for a, b, c in v], loc, r), f


def s_cyl(rad, h, loc=(0, 0, 0), r=None, sides=20):
    """Along z, centred."""
    o = [(rad * math.cos(2 * math.pi * i / sides), rad * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    v = [(x, y, -h / 2) for x, y in o] + [(x, y, h / 2) for x, y in o]
    f = [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))] + [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    return _place(v, loc, r), f


ALONG = rot(x=-90)      # turns a kit cylinder or lathe (z) to point along +y
SIDE = rot(y=90)        # to point along +x


def _obj(vs, fs):
    me = bpy.data.meshes.new('c')
    me.from_pydata(vs, [], fs)
    me.update()
    o = bpy.data.objects.new('c', me)
    bpy.context.scene.collection.objects.link(o)
    return o


def carve(m, mat, solid, cuts, bevel=.0015, smooth=False, sharp=32, **k):
    """A solid with other solids cut out of it, then bevelled."""
    o = _obj(*solid)
    cs = [_obj(*c) for c in cuts]
    for c in cs:
        md = o.modifiers.new('b', 'BOOLEAN')
        md.operation, md.solver, md.object = 'DIFFERENCE', 'EXACT', c
    q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(q)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
    bm.verts.index_update()
    vs, fs = [tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    for c in cs + [o]:
        bpy.data.objects.remove(c)
    m.add(mat, vs, fs, bevel=bevel, smooth=smooth, sharp=sharp, **k)


def cham(w, h, c, c2=None):
    """Outline of a w by h rectangle with cut corners; c2 for the bottom ones."""
    c2 = c if c2 is None else c2
    x, z = w / 2, h / 2
    o = [(-x + c2, -z), (x - c2, -z), (x, -z + c2), (x, z - c), (x - c, z), (-x + c, z), (-x, z - c), (-x, -z + c2)]
    return [p for i, p in enumerate(o) if p != o[i - 1]]


def bar(m, mat, outline, y0, y1, x=0, z=0, bevel=.002, **k):
    """An (x, z) outline run along y."""
    m.prism(mat, outline, y1 - y0, (x, y0, z), bevel=bevel, **k)


def slab(m, mat, outline, width, x=0, bevel=.002, **k):
    """A (y, z) outline given thickness across x."""
    m.prism(mat, outline, width, (x + width / 2, 0, 0), rot(z=90), bevel=bevel, **k)


def s_slab(outline, width, x=0):
    return s_prism(outline, width, (x + width / 2, 0, 0), rot(z=90))


def rounded(pts, r, n=3):
    """Rounds the corners of an outline."""
    out = []
    P = [np.array(p, float) for p in pts]
    for i, p in enumerate(P):
        a, b = P[i - 1] - p, P[(i + 1) % len(P)] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        k = min(r, la * .45, lb * .45)
        a, b = p + a / la * k, p + b / lb * k
        for j in range(n + 1):
            t = j / n
            out.append(tuple(a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t))
    return out


def screw(m, mat, at, n, rad=.004, h=.002, slot=True):
    """A pan-head screw facing n."""
    q = V(n).to_track_quat('Z', 'Y').to_matrix()
    m.lathe(mat, [(rad, -.0005), (rad, h * .6), (rad * .75, h)], at, q, sides=8, smooth=False, caps=False)
    with m.at(at, q):
        o = [(rad * .75 * math.cos(math.pi * i / 4), rad * .75 * math.sin(math.pi * i / 4), h) for i in range(8)]
        m.add(mat, o, [tuple(range(8))])
        if slot:
            m.box('void', (rad * 1.3, rad * .28, .0004), (0, 0, h), bevel=0)


def nut(m, mat, at, n, rad=.007, h=.005):
    m.cyl(mat, rad, h, at, V(n).to_track_quat('Z', 'Y').to_matrix(), sides=6, bevel=rad * .15, smooth=False)


def mark(m, mat, size, loc, r=None, depth=.0012, **k):
    """The company mark: three roof chevrons over a square. Faces -y, size is its height."""
    s = size / 100
    with m.at(loc, r):
        for i, (top, w) in enumerate(((50, 44), (22, 36), (-4, 28))):
            d = w * .62
            t = 13 - i * 1.5
            o = [(-w, top - d), (0, top), (w, top - d), (w, top - d - t), (0, top - t), (-w, top - d - t)]
            o = [(x * s, z * s) for x, z in reversed(o)]
            # Two convex halves.
            m.prism(mat, [o[0], o[1], o[4], o[5]], depth, (0, -depth, 0), bevel=0, **k)
            m.prism(mat, [o[1], o[2], o[3], o[4]], depth, (0, -depth, 0), bevel=0, **k)
        m.prism(mat, [(-14 * s, -50 * s), (14 * s, -50 * s), (14 * s, -31 * s), (-14 * s, -31 * s)], depth, (0, -depth, 0), bevel=0, **k)


def words(m, mat, text, size, loc, r=None, depth=.0012, res=2, align='CENTER', spacing=1.0, width=None, bold=.012, **k):
    """Lettering in the xz plane facing -y, lighter than the kit's."""
    c = bpy.data.curves.new('txt', 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y = text, size * 1.38, depth / 2, align, 'CENTER'
    c.space_character = spacing
    c.font = bpy.data.fonts.load(os.path.join(kit.ROOT, 'assets', 'fonts', 'Inter.woff2'), check_existing=True)
    c.resolution_u, c.offset = res, size * bold
    o = bpy.data.objects.new('txt', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    f = width / (max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)) if width else 1
    vs = [(v.co.x * f, -v.co.z, v.co.y) for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons if max(vs[v][1] for v in p.vertices) < depth * .49 or min(vs[v][1] for v in p.vertices) < -depth * .49]
    with m.at(loc, r):
        m.add(mat, vs, fs, **k)
    bpy.data.objects.remove(o)


def gauge(m, at, r=None, rad=.018, needle=None, body='brass', depth=.012):
    """A pressure gauge facing -y in its own frame. needle: name of the part for the hand of it."""
    with m.at(at, r):
        A = rot(x=90)
        m.lathe(body, [(rad * .92, -depth), (rad, -depth + .001), (rad, .0005), (rad * .97, .002), (rad * .84, .002), (rad * .82, .0002)], (0, 0, 0), A, sides=24, caps=False)
        m.cyl('paper', rad * .84, .001, (0, .0002, 0), A, sides=24, bevel=0)
        for i in range(9):
            a = math.radians(225 - i * 270 / 8)
            red = i > 5
            m.box('paint_red' if red else 'void', (rad * .20, .0006, rad * (.10 if red else .05)), (math.cos(a) * rad * .66, -.0005, math.sin(a) * rad * .66), rot(y=-math.degrees(a)), bevel=0)
        p = tuple(m.xf @ V((0, -.0012, 0)))
        ctx = m.part(needle, pivot=p) if needle else None
        if ctx:
            ctx.__enter__()
        with m.at((0, -.0012, 0), rot(y=-35)):
            m.prism('paint_red', [(-rad * .05, -rad * .2), (rad * .05, -rad * .2), (rad * .02, rad * .68), (-rad * .02, rad * .68)], .0005, (0, -.0004, 0), bevel=0)
        m.cyl('void', rad * .1, .0012, (0, -.0014, 0), A, sides=10, bevel=0)
        if ctx:
            ctx.__exit__(None, None, None)


def coil(m, mat, rad, wire, length, turns, loc=(0, 0, 0), r=None, sides=6, per=10):
    """A spring along z from loc."""
    n = int(turns * per)
    pts = [(rad * math.cos(2 * math.pi * i / per), rad * math.sin(2 * math.pi * i / per), length * i / n) for i in range(n + 1)]
    with m.at(loc, r):
        m.tube(mat, pts, wire, sides=sides, smooth_path=False)


def axes(*cols):
    return np.array(cols, float).T


# Hand tools need finer grain than walls do: how many times smaller than life each texture is laid on.
FINE = {'paint': 4, 'steel': 2.5, 'gunmetal': 2.5, 'chrome': 2.5, 'brass': 2.5, 'rubber': 3, 'plastic': 1.6, 'paper': 2, 'hazard': 9, 'perforated': 2.5, 'cloth': 4}


def _lit(name, plain=kit.material):
    """Previews show how strongly each face glows, as the game does."""
    mt = plain(name)
    b = mt.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    if b.default_value > 0 and not b.is_linked and name in kit.DEFS and kit.DEFS[name]['emit']:
        N, L = mt.node_tree.nodes, mt.node_tree.links
        a, k = N.new('ShaderNodeAttribute'), N.new('ShaderNodeMath')
        a.attribute_name = 'Color'
        k.operation = 'MULTIPLY'
        k.inputs[1].default_value = b.default_value
        L.new(a.outputs['Alpha'], k.inputs[0])
        L.new(k.outputs[0], b)
    return mt


kit.material = _lit


def tidy(m, glow=.45):
    """Slivers left by cutting have no normal, and the kit's occlusion pass cannot take that.
    glow: lamps this near the eye keep their colour only if they are turned down; the game turns them up to fire."""
    for n in m.order:
        bm = m.parts[n]['bm']
        cl = bm.loops.layers.float_color['Color'] if bm.faces else None
        for f in bm.faces:
            if m.parts[n]['mats'][f.material_index].startswith('glow_'):
                for l in f.loops:
                    c = l[cl]
                    l[cl] = (c[0], c[1], c[2], c[3] * glow)
        if not n.startswith('hand_'):
            uv = bm.loops.layers.uv['UVMap']
            k = [FINE.get(q.split('_')[0], 1) if q != 'paper_stack' else 3 for q in m.parts[n]['mats']]
            for f in bm.faces:
                for l in f.loops:
                    l[uv].uv *= k[f.material_index]
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-5)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-11], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.normal_update()
        for v in bm.verts:
            if v.normal.length < .5:
                v.normal = v.link_faces[0].normal


def views(m, *beauty, **finish):
    tidy(m)
    show = m.preview

    def preview(path, hide=(), **k):
        for n, o in m.objects.items():
            o.hide_render = n in hide
        show(path, **k)
    m.preview = preview
    f = dict(ground=False, reach=.10, rays=24)
    f.update(finish)
    return {'finish': f, 'views': [FP, dict(FP, aim=(.0, .0, .02), lens=24)] + DEBUG + [dict(dict(lens=50, res=(1500, 1000), floor=False, samples=40), **b) for b in beauty]}


def apart(m, name):
    """Two parts that share a place and are never seen together must not shade each other."""
    trace = m._occlusion

    def go(*a):
        bm = m.parts[name]['bm']
        bmesh.ops.translate(bm, vec=(0, 0, 3), verts=bm.verts)
        trace(*a)
        bmesh.ops.translate(bm, vec=(0, 0, -3), verts=bm.verts)
    m._occlusion = go


# ---- grips
def pistol_grip(m, top=.036, length=.105, rake=14, w=.034, d=.050, mat='rubber', x=0, y=0, base=True):
    """A raked grip through the origin, chequered at the sides. Returns its signed distance, and its axes."""
    a = math.radians(rake)
    dn = np.array([0, -math.sin(a), -math.cos(a)])
    fw = np.array([0, math.cos(a), -math.sin(a)])
    c = np.array([x, y, top]) + dn * length / 2
    R = axes((1, 0, 0), fw, -dn)
    r = kit.Matrix(R.tolist())
    with m.at(tuple(c), r):
        h = length / 2
        o = rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], .013, 3)
        # A slight belly, so it fills the hand.
        rows = [(-h, .98), (-h * .45, 1.0), (h * .1, 1.03), (h * .7, .97), (h, .95)]
        n = len(o)
        vs = [(x * k, yy * k, z) for z, k in rows for x, yy in o]
        fs = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
        m.add(mat, vs, fs, smooth=True)
        if base:
            m.box('gunmetal', (w + .004, d + .006, .010), (0, 0, -h - .003), bevel=.003, segs=2)
            m.box(mat, (w + .001, d + .002, .006), (0, 0, -h - .010), bevel=.002)
    sdf = sd_box((w / 2 + .0005, d / 2 + .0005, length / 2 + .01), .013, c, R)
    return sdf, dn, fw, c


def hold(m, sdf, dn, fw, c, left=False, wrap=48, slide=.012, up=.020, arm=(.24, -.80, -.55), trigger=(48, 30, 16), spread=(5, 1, -1, -4),
         thumb=(-.031, .024, .030), solid=None, limit=(92, 108, 70), pivot=(0, 0, 0), start=(8, 8, 6), rest=None):
    """A hand on an upright grip whose middle is c. wrap: how far round the back of the grip the palm sits, degrees.
    slide: how far the hand hangs back from it. up: how far above the middle. arm: from the wrist to the elbow.
    thumb: where its tip goes, from c: across (minus is the far side from the palm), forwards, up the grip.
    rest: what the palm lies against, if that is not simply the grip."""
    a, side = math.radians(wrap), -1 if left else 1
    y = fw * math.cos(a) + np.array([side, 0, 0]) * math.sin(a)
    g = Glove(c - dn * up - y * slide, dn, y, left)
    g.arm = np.array(arm, float)
    g.seat(rest or sdf, clear=solid, along=dn)
    g.close(sdf, spread=spread, over={1: trigger} if trigger else {}, limit=limit, start=start)
    everything = [sdf] + ([solid] if solid else [])
    g.thumb(c + np.array([side * thumb[0], 0, 0]) + fw * thumb[1] - dn * thumb[2], *everything)
    with m.part('hand_l' if left else 'hand_r', pivot=pivot):
        g.build(m, arm, solid=sd_any(*everything))
    return g


def hold_under(m, sdf, c, y=(.72, .62, .10), arm=(-.42, -.74, -.52), spread=(4, 1, -1, -4), thumb=(-.055, .05, .02),
               solid=None, limit=(92, 108, 70), start=(8, 8, 6)):
    """The left hand palm up under a fore-end. c: a point on its axis over the palm. y: which way the fingers point.
    thumb: where its tip goes, from c."""
    y = hands.unit(y)
    x = np.cross(y, (0, 0, 1))
    g = Glove(c, x, y, True)
    g.arm = np.array(arm, float)
    g.seat(sdf, clear=solid, along=(0, 0, -1))
    g.close(sdf, spread=spread, limit=limit, start=start)
    everything = [sdf] + ([solid] if solid else [])
    g.thumb(np.array(c) + thumb, *everything)
    with m.part('hand_l', pivot=tuple(c)):
        g.build(m, arm, solid=sd_any(*everything))
    return g


def guard(m, y0, y1, z0, z1, mat='gunmetal', r=.0045, x=0):
    """A trigger guard."""
    m.tube(mat, [(x, y0, z0), (x, y0 + .003, z1 + .012), (x, y0 + .012, z1), (x, y1 - .014, z1), (x, y1 - .003, z1 + .014), (x, y1, z0)], r, sides=8, res=4)


def trigger(m, z=.026, y=.034, x=0):
    with m.part('trigger', pivot=(x, y + .004, z)):
        slab(m, 'paint_red', [(y, z), (y, z - .014), (y + .006, z - .026), (y + .011, z - .030), (y + .014, z - .028), (y + .010, z - .018), (y + .010, z)], .010, x, bevel=.0018)


def marker(m, name, at, parent=None):
    with m.part(name, pivot=at, parent=parent):
        pass


def plank(m, mat, outline, height, z, bevel=.002, **k):
    """An (x, y) outline, anticlockwise from above, height tall, centred on z."""
    m.prism(mat, outline, height, (0, 0, z + height / 2), rot(x=-90), bevel=bevel, **k)


def ribbon(m, mat, pts, width, x=0, thick=.0006):
    """A strip of paper or tape along (y, z) points."""
    vs, fs, us, run = [], [], [], 0
    for i, (y, z) in enumerate(pts):
        if i:
            run += math.hypot(y - pts[i - 1][0], z - pts[i - 1][1])
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        n = V((0, -(b[1] - a[1]), b[0] - a[0])).normalized() * thick / 2
        for s in (-1, 1):
            for w in (-1, 1):
                vs.append(tuple(V((x + w * width / 2, y, z)) + n * s))
        if i:
            o = len(vs) - 8
            L = math.hypot(y - pts[i - 1][0], z - pts[i - 1][1])
            u = [(0, run - L), (width, run - L), (width, run), (0, run)]
            fs += [(o + 2, o + 3, o + 7, o + 6), (o + 1, o, o + 4, o + 5)]
            us += [u, u]
    m.add(mat, vs, fs, us, smooth=True, wear=0)


def ringed(m, mat, prof, at, r=ALONG, sides=20, **k):
    m.lathe(mat, prof, at, r, sides=sides, caps=False, **k)


def fitting(m, at, r, mat='brass', s=1.0):
    """A hose union: hexagon, collar, barb."""
    with m.at(at, r):
        m.cyl(mat, .0075 * s, .006 * s, (0, 0, .003 * s), sides=6, bevel=.0008, smooth=False)
        m.lathe(mat, [(.0058 * s, .006 * s), (.0062 * s, .008 * s), (.0062 * s, .013 * s), (.0045 * s, .015 * s)], sides=10)


# ---- the weapons
@weapon
def staple_driver(m):
    grip, dn, fw, gc = pistol_grip(m)
    # Frame: charcoal, with the grip tang, guard and the rail the slide runs on.
    slab(m, 'steel_dark', [(-.062, .034), (-.050, .024), (.030, .024), (.040, .028), (.168, .028), (.168, .046), (-.066, .046)], .040, bevel=.003)
    slab(m, 'steel_dark', rounded([(-.074, .048), (-.080, .040), (-.066, .026), (-.040, .024), (-.040, .046)], .006), .030, bevel=.003)
    m.tube('gunmetal', [(0, .030, .026), (0, .034, .002), (0, .044, -.012), (0, .062, -.012), (0, .074, .002), (0, .078, .028)], .0045, sides=8, res=4)
    slab(m, 'paint_white', rounded([(-.030, .029), (.060, .029), (.072, .042), (-.036, .042)], .003), .046, bevel=.0015)
    screw(m, 'steel', (-.023, -.018, .036), (-1, 0, 0))
    screw(m, 'steel', (-.023, .050, .036), (-1, 0, 0))
    screw(m, 'steel', (.023, -.018, .036), (1, 0, 0))
    m.box('paint_red', (.050, .010, .006), (0, .006, .036), bevel=.002)
    with m.part('trigger', pivot=(0, .040, .024)):
        slab(m, 'paint_red', [(.034, .026), (.034, .012), (.040, .000), (.045, -.004), (.048, -.002), (.044, .008), (.044, .026)], .010, bevel=.0018)
    # Slide.
    zc, sw = .080, .058
    with m.part('slide', pivot=(0, 0, zc)):
        o = [(x, z + zc) for x, z in cham(sw, .066, .014, .004)]
        carve(m, 'paint_white', s_prism(o, .232, (0, -.062, 0)),
              [s_box((.030, .066, .05), (-.020, .066, .094)), s_box((.020, .16, .012), (0, .06, .116)), s_box((.08, .004, .040), (0, .128, .080)),
               *[s_box((.012, .0045, .042), (sx * sw / 2, -.050 + i * .011, .078)) for sx in (-1, 1) for i in range(4)]], bevel=.0022)
        # Inside the window: the driver, glowing.
        m.cyl('glow_red', .0125, .060, (-.012, .066, .088), ALONG, sides=16, bevel=.001)
        for i in range(4):
            m.ring('steel_dark', .0135, .0018, (-.012, .045 + i * .014, .088), ALONG, sides=14, seg=5)
        for yy in (.031, .101):
            m.box('gunmetal', (.026, .004, .040), (-.0185, yy, .093), bevel=.001)
        m.box('gunmetal', (.012, .15, .004), (0, .06, .1105), bevel=.001)
        # Nose block: black, four bolts, the bore.
        bar(m, 'steel_dark', cham(sw + .004, .070, .013, .006), .162, .196, z=zc, bevel=.003, segs=2)
        m.lathe('gunmetal', [(.012, 0), (.021, 0), (.021, .008), (.018, .012), (.0125, .012), (.0115, .004)], (0, .194, .084), ALONG, sides=24, caps=False)
        m.cyl('glow_red', .0115, .002, (0, .197, .084), ALONG, sides=16, bevel=0)
        for x in (-1, 1):
            for z in (-1, 1):
                screw(m, 'steel', (x * .021, .196, zc + z * .024), (0, 1, 0), .0045, .0025)
        # Back plate: what the player looks at.
        o = [(x, z + zc) for x, z in cham(sw - .004, .060, .012, .003)]
        carve(m, 'steel_dark', s_prism(o, .012, (0, -.072, 0)), [s_box((.030, .008, .0045), (0, -.072, .0985)), s_cyl(.0135, .010, (0, -.072, .076), ALONG, 20)], bevel=.0022)
        m.box('glow_red', (.028, .002, .004), (0, -.0685, .0985), bevel=0)
        # Red cocking knob on a steel stem.
        m.cyl('steel', .006, .014, (0, -.073, .076), ALONG, sides=14)
        m.lathe('paint_red', [(.0075, 0), (.0115, .002), (.0125, .005), (.0125, .010), (.0105, .013), (.004, .0135)], (0, -.077, .076), rot(x=90), sides=18)
        for x in (-1, 1):
            screw(m, 'steel', (x * .019, -.072, .057), (0, -1, 0), .0035, .002)
            # Rear sight.
            m.box('gunmetal', (.011, .016, .013), (x * .0115, -.046, .1185), bevel=.002)
            m.box('glow_red', (.0035, .002, .0035), (x * .0115, -.0545, .1205), bevel=0)
        m.box('gunmetal', (.034, .020, .005), (0, -.046, .1135), bevel=.0015)
        # Front sight.
        slab(m, 'paint_red', [(.166, .112), (.192, .112), (.190, .124), (.182, .127)], .006, bevel=.0012)
        m.box('gunmetal', (.018, .034, .005), (0, .178, .1155), bevel=.0015)
        mark(m, 'paint_red', .024, (-sw / 2, .146, .080), rot(z=-90), .0008)
        words(m, 'paint_dark', '17', .012, (-sw / 2, -.002 + .012, .074), rot(z=-90), .0008)
    # Air: a braided hose on the left.
    m.tube('rubber', [(-.020, .094, .035), (-.034, .100, .030), (-.043, .122, .022), (-.044, .150, .024), (-.036, .172, .036), (-.026, .178, .050)], .0042, sides=8, res=4)
    for a, r in (((-.018, .092, .036), rot(y=-90)), ((-.027, .177, .049), rot(y=-60))):
        fitting(m, a, r, s=.8)
    # Magazine: the staple rail under the barrel.
    with m.part('mag', pivot=(0, .10, .010)):
        carve(m, 'steel_dark', s_box((.034, .092, .034), (0, .128, .010)), [s_box((.05, .060, .010), (0, .130, .012))], bevel=.0025)
        for i in range(12):
            m.box('brass' if i % 4 else 'steel', (.0355, .0042, .008), (0, .104 + i * .0048, .012), bevel=0)
        m.box('paint_red', (.026, .012, .022), (0, .177, .010), bevel=.003)
        m.box('steel', (.038, .005, .038), (0, .172, .010), bevel=.001)
        m.box('rubber', (.030, .08, .006), (0, .128, -.009), bevel=.002)
    frame = sd_any(sd_box((.0245, .062, .012), .003, (0, -.006, .036)), sd_box((.030, .125, .034), .003, (0, .055, .081)))
    right = hold(m, grip, dn, fw, gc, solid=frame)
    # The left hand wraps round the right one's fingers.
    fist = sd_any(right.skin((1, 2, 3, 4), .0), grip)
    front = sd_any(frame, sd_box((.018, .048, .021), .003, (0, .128, .008)))
    hold(m, fist, dn, fw, gc + fw * .012, left=True, wrap=-36, slide=-.002, up=.002, trigger=None, arm=(-.38, -.74, -.55), solid=front, thumb=(.036, .056, .042),
         spread=(3, 1, -1, -3), rest=sd_box((.032, .046, .06), .020, gc + fw * .010, axes((1, 0, 0), fw, -dn)))
    with m.part('muzzle', pivot=(0, .208, .084)):
        pass
    with m.part('eject', pivot=(-.03, .066, .10)):
        pass
    return views(m, dict(eye=(-.34, -.30, .30), aim=(0, .04, .03)), dict(eye=(.36, .42, .20), aim=(0, .03, .03)))


@weapon
def claim_stamp(m):
    A = .096                                    # height of the stamping axis
    grip, dn, fw, gc = pistol_grip(m, top=.046, length=.135, rake=5, w=.034, d=.040, base=False)
    G = kit.Matrix(axes((1, 0, 0), fw, -dn).tolist())
    with m.at(tuple(gc), G):
        # Pommel and ferrule.
        m.lathe('brass', [(.018, -.074), (.0225, -.072), (.0225, -.066), (.020, -.064)], sides=20)
        m.lathe('paint_red', [(.004, -.093), (.016, -.091), (.0235, -.084), (.0235, -.077), (.019, -.073)], sides=20)
        m.lathe('brass', [(.0205, .054), (.0235, .056), (.0235, .064), (.021, .066), (.021, .072)], sides=20)
    m.box('steel_dark', (.052, .046, .022), (0, -.012, .054), bevel=.005, segs=2)
    # Cast frame: a bridge at the back, two cheeks, and a ring at the front.
    o = [(x, z + A) for x, z in cham(.150, .060, .014, .010)]
    carve(m, 'paint_red', s_prism(o, .036, (0, -.044, 0)),
          [s_cyl(.0205, .05, (0, -.05, A), ALONG, 24), *[s_box((.034, .012, .036), (x * .050, -.046, A)) for x in (-1, 1)]], bevel=.0035, segs=2)
    for x in (-1, 1):
        cheek = [(-.040, .078), (.058, .062), (.066, .062), (.066, .132), (.052, .134), (.036, .148), (.028, .164), (.010, .170), (-.004, .162), (-.012, .144), (-.040, .126)]
        carve(m, 'paint_red', s_slab(cheek, .013, x * .0805), [s_box((.03, .034, .018), (x * .08, .034, .084)), s_box((.03, .020, .018), (x * .08, -.008, .092))], bevel=.0028)
        m.cyl('brass', .010, .005, (x * .0885, .012, .143), SIDE, sides=6, bevel=.001, smooth=False)
        for yy, zz in ((-.030, .088), (-.030, .116), (.058, .072), (.058, .124)):
            screw(m, 'steel', (x * .087, yy, zz), (x, 0, 0), .0045, .0022)
        # Cast ribs on the bridge, and what is written in the pockets.
        m.box('paint_red', (.005, .030, .012), (x * .024, -.030, A + .034), bevel=.0015)
        screw(m, 'brass', (x * .069, -.044, A + .020), (0, -1, 0), .004, .002)
        screw(m, 'brass', (x * .069, -.044, A - .020), (0, -1, 0), .004, .002)
    mark(m, 'brass', .026, (-.050, -.040, A), None, .0016)
    words(m, 'brass', 'No.17', .0092, (.050, -.040, A), None, .0016, bold=.02)
    carve(m, 'paint_red', s_prism([(x, z + A) for x, z in cham(.174, .082, .016, .016)], .012, (0, .058, 0)), [s_prism([(x, z + A) for x, z in cham(.140, .050, .012)], .03, (0, .05, 0))], bevel=.003)
    # Guide bush and spring.
    ringed(m, 'brass', [(.012, 0), (.020, 0), (.024, .003), (.024, .008), (.0205, .010), (.0205, .030)], (0, -.052, A), sides=24)
    for i in range(6):
        a = math.pi * (i + .5) / 3
        screw(m, 'steel', (.0202 * math.cos(a), -.0520, A + .0202 * math.sin(a)), (0, -1, 0), .002, .001, False)
    coil(m, 'steel', .0175, .0026, .062, 5.5, (0, -.006, A), ALONG)
    # Ink: a red vial on the left cheek, piped to the front.
    m.cyl('glass_red', .0095, .056, (-.100, .004, .104), ALONG, sides=14, bevel=0)
    for y in (-.026, .034):
        m.lathe('brass', [(.008, -.006), (.0115, -.005), (.0115, .005), (.008, .006)], (-.100, y, .104), ALONG, sides=14)
        m.box('brass', (.016, .006, .008), (-.091, y, .104), bevel=.001)
    m.tube('rubber', [(-.100, .040, .104), (-.101, .052, .106), (-.098, .062, .118), (-.086, .066, .124)], .0032, sides=8, res=4)
    # The plunger, its guide rods, and the plate the die is on.
    with m.part('plunger', pivot=(0, 0, A)):
        m.cyl('chrome', .0105, .166, (0, .000, A), ALONG, sides=20, bevel=.001)
        m.lathe('brass', [(.011, 0), (.013, .001), (.013, .006), (.010, .009), (.010, .013), (.0225, .017), (.0275, .022), (.0275, .027), (.022, .031), (.010, .0335), (.002, .034)], (0, -.066, A), rot(x=90), sides=28)
        for x in (-1, 1):
            m.cyl('chrome', .005, .070, (x * .060, .050, A), ALONG, sides=12, bevel=.001)
            ringed(m, 'brass', [(.005, 0), (.009, 0), (.009, .008), (.005, .008)], (x * .060, .074, A), sides=12)
        carve(m, 'steel_dark', s_box((.206, .012, .096), (0, .089, A)), [s_box((.004, .02, .006), (x * .1025, .09, A + z)) for x in (-1, 1) for z in (-.02, 0, .02)], bevel=.0025)
        m.lathe('brass', [(.030, 0), (.030, .003), (.022, .009), (.0115, .010)], (0, .083, A), rot(x=90), sides=24)
        for x in (-1, 1):
            for z in (-1, 1):
                nut(m, 'steel', (x * .088, .082, A + z * .034), (0, -1, 0), .0065, .005)
    for name, word, ink in (('plate_denied', 'DENIED', 'plastic_red'), ('plate_approved', 'APPROVED', 'paint_green')):
        with m.part(name, pivot=(0, .095, A), parent='plunger'):
            m.box('rubber', (.200, .012, .090), (0, .101, A), bevel=.0025)
            with m.at((0, .107, A), rot(z=180), (-1, 1, 1)):
                words(m, ink, word, .044, (0, -.0028, 0), None, .0056, res=3, width=.160, bold=.05)
                for w, h, t in ((.188, .078, .0032),):
                    for z in (-1, 1):
                        m.box(ink, (w, .0056, t), (0, -.0028, z * (h - t) / 2), bevel=0)
                    for x in (-1, 1):
                        m.box(ink, (t, .0056, h - 2 * t), (x * (w - t) / 2, -.0028, 0), bevel=0)
    # The band: six words on a wheel. DENIED faces the player; half a turn about x brings APPROVED round.
    C, ap, tilt = (0, .012, .143), .0265, 8
    with m.part('band', pivot=C):
        R = ap / math.cos(math.pi / 6)
        o = [(R * math.cos(math.radians(60 * i + tilt * -1 + 30)), R * math.sin(math.radians(60 * i - tilt + 30))) for i in range(6)]
        with m.at(C):
            slab(m, 'paint_white', o, .128, bevel=.0018)
            for i, (w, ink) in enumerate((('DENIED', 'paint_red'), ('LAPSED', 'paint_dark'), ('PENDING', 'paint_dark'), ('APPROVED', 'paint_green'), ('DEFERRED', 'paint_dark'), ('VOID', 'paint_dark'))):
                with m.at((0, 0, 0), rot(x=-tilt - 60 * i)):
                    words(m, ink, w, .0165, (0, -ap - .0004, 0), None, .0014, res=2 if i % 3 == 0 else 1, width=.104 if i != 5 else .070, bold=.05)
                    for z in (-1, 1):
                        m.box('paint_dark' if i % 3 else ink, (.116, .0008, .0012), (0, -ap - .0002, z * .0118), bevel=0)
            for x in (-1, 1):
                n = 40
                g = [((R + (.0012 if j % 2 else -.0008)) * math.cos(2 * math.pi * j / n), (R + (.0012 if j % 2 else -.0008)) * math.sin(2 * math.pi * j / n)) for j in range(n)]
                slab(m, 'brass', g, .0075, x * .0685, bevel=0)
    solid = sd_any(sd_box((.028, .026, .013), .003, (0, -.012, .056)), sd_box((.078, .022, .032), .004, (0, -.026, A)))
    hold(m, grip, dn, fw, gc, trigger=None, wrap=40, slide=.012, up=.018, solid=solid, arm=(.26, -.74, -.62))
    marker(m, 'muzzle', (0, .114, A))
    apart(m, 'plate_approved')
    return views(m, dict(eye=(-.30, -.42, .32), aim=(0, .01, .07), hide=['plate_approved']), dict(eye=(-.28, .48, .22), aim=(0, .02, .07), hide=['plate_approved']),
                 dict(eye=(.22, .48, .16), aim=(0, .02, .07), hide=['plate_denied']))


@weapon
def twin_bore_riveter(m):
    Z = .090                                    # height of the bores
    Y = Z - .010                                # middle of the receiver, low enough to see the barrels over
    grip, dn, fw, gc = pistol_grip(m, top=.040, length=.108, rake=16)
    slab(m, 'steel_dark', [(-.070, .036), (-.056, .026), (.086, .026), (.096, .036), (.096, .050), (-.076, .050)], .046, bevel=.003)
    guard(m, .028, .080, .028, -.012)
    trigger(m)
    # Receiver: white enamel, a slot down the top for the lever, ribs at the front.
    o = [(x, z + Y) for x, z in cham(.112, .066, .019, .012)]
    carve(m, 'paint_white', s_prism(o, .186, (0, -.082, 0)),
          [s_box((.020, .120, .020), (.026, -.004, Y + .033)), *[s_box((.13, .005, .05), (0, .074 + i * .012, Y + .034)) for i in range(2)],
           *[s_box((.020, .080, .022), (.056, .010, Y - .006))]], bevel=.0026)
    m.box('void', (.018, .118, .003), (.026, -.004, Y + .0240), bevel=0)
    m.box('gunmetal', (.004, .076, .018), (.0480, .010, Y - .006), bevel=.001)
    words(m, 'paint_red', 'TWIN-BORE', .008, (.0505, .010, Y - .006), rot(z=90), .001, res=1, bold=.04)
    # Back plate with two breech caps.
    o = [(x, z + Y) for x, z in cham(.108, .062, .018, .010)]
    carve(m, 'steel_dark', s_prism(o, .014, (0, -.094, 0)), [s_cyl(.0215, .012, (x * .0275, -.095, Y - .002), ALONG, 20) for x in (-1, 1)], bevel=.0025)
    for x in (-1, 1):
        m.lathe('brass', [(.0200, 0), (.0200, .004), (.0175, .007), (.0125, .007), (.0115, .0045)], (x * .0275, -.090, Y - .002), rot(x=90), sides=22, caps=False)
        for i in range(3):
            m.box('brass', (.003, .003, .034), (x * .0275, -.0965, Y - .002), rot(y=60 * i + 15), bevel=.0006)
        m.cyl('glow_red', .0040, .003, (x * .0275, -.098, Y - .002), ALONG, sides=10, bevel=0)
        for z in (-.024, .022):
            screw(m, 'steel', (x * (.047 if z < 0 else .038) * (1 if z < 0 else .0), -.094, Y + z), (0, -1, 0), .0036, .002)
    # Barrels.
    with m.part('barrels', pivot=(0, .11, Z)):
        for x in (-1, 1):
            ringed(m, 'steel_dark', [(.0265, 0), (.0265, .076), (.0245, .078), (.0245, .086), (.0265, .088), (.0265, .200), (.0245, .202), (.0245, .212), (.0310, .215), (.0315, .222), (.0315, .262), (.0295, .266), (.0205, .266), (.0185, .262), (.0185, .200)],
                   (x * .0310, .112, Z), sides=26)
            m.cyl('void', .0186, .002, (x * .0310, .320, Z), ALONG, sides=20, bevel=0)
            m.ring('paint_red', .0268, .0016, (x * .0310, .304, Z), ALONG, sides=26, seg=6)
        for y, w in ((.150, .020), (.296, .016)):
            bar(m, 'paint_white', [(a, b + Z) for a, b in cham(.124, .062, .022)], y, y + w, bevel=.003, segs=2)
            for x in (-1, 1):
                screw(m, 'steel', (x * .020, y + w / 2, Z + .031), (0, 0, 1), .0042, .002)
        # Top rib, with slots, and a red blade.
        carve(m, 'gunmetal', s_box((.018, .200, .012), (0, .230, Z + .0265)), [s_box((.03, .012, .006), (0, .185 + i * .026, Z + .0265)) for i in range(4)], bevel=.0015)
        slab(m, 'paint_red', [(.330, Z + .030), (.366, Z + .030), (.362, Z + .044), (.352, Z + .047)], .006, bevel=.0012)
        m.box('gunmetal', (.026, .032, .010), (0, .350, Z + .027), bevel=.002)
    # Fore-end.
    fore = sd_box((.056, .052, .033), .020, (0, .232, Z - .018))
    m.box('rubber', (.106, .100, .050), (0, .232, Z - .026), bevel=.018, segs=3, wear=0)
    for i in range(5):
        m.box('rubber', (.110, .008, .054), (0, .194 + i * .019, Z - .026), bevel=.0035, wear=0)
    slab(m, 'steel_dark', [(.090, .030), (.186, .036), (.186, .066), (.090, .066)], .060, bevel=.003)
    # Tape measure under the muzzles.
    ty, tz = .322, .022
    o = rounded([(ty - .042, tz - .036), (ty + .044, tz - .036), (ty + .044, tz + .010), (ty + .020, tz + .034), (ty - .030, tz + .034), (ty - .042, tz + .018)], .014, 3)
    slab(m, 'paint_yellow', o, .058, -.006, bevel=.003, segs=2)
    slab(m, 'rubber', rounded([(ty - .045, tz - .039), (ty + .046, tz - .039), (ty + .046, tz - .020), (ty - .045, tz - .020)], .008, 2), .050, -.006, bevel=.002)
    for x in (-1, 1):
        m.cyl('hazard', .0225, .003, (-.006 + x * .0295, ty - .002, tz), SIDE, sides=24, bevel=.0008)
        m.lathe('steel', [(.0225, 0), (.025, .0008), (.025, .0025), (.0225, .003)], (-.006 + x * .0285, ty - .002, tz), rot(y=90 * x), sides=24, caps=False)
        nut(m, 'steel', (-.006 + x * .031, ty - .002, tz), (x, 0, 0), .006, .003)
    m.box('gunmetal', (.040, .012, .012), (-.006, ty + .046, tz - .026), bevel=.002)
    m.box('paint_red', (.022, .016, .008), (-.006, ty + .026, tz + .030), rot(x=-44), bevel=.002)
    with m.part('tape', pivot=(-.006, ty + .050, tz - .026)):
        ribbon(m, 'paint_yellow', [(ty + .046, tz - .026), (ty + .060, tz - .0257), (ty + .076, tz - .026)], .026, -.006, .0012)
        for i in range(3):
            m.box('void', (.012 if i % 2 else .018, .0012, .0003), (-.006, ty + .054 + i * .007, tz - .0249), bevel=0)
        slab(m, 'steel', [(ty + .066, tz - .0245), (ty + .066, tz - .0225), (ty + .084, tz - .0225), (ty + .086, tz - .025), (ty + .083, tz - .052), (ty + .078, tz - .058), (ty + .080, tz - .030), (ty + .078, tz - .0245)], .030, -.006, bevel=.0008)
        for x in (-1, 1):
            screw(m, 'brass', (-.006 + x * .008, ty + .073, tz - .0225), (0, 0, 1), .0028, .0014, False)
            slab(m, 'steel', [(ty + .080, tz - .034), (ty + .086, tz - .030), (ty + .098, tz - .050), (ty + .084, tz - .042)], .005, -.006 + x * .0125, bevel=.0008)
    # Air bottle on the left, strapped to the receiver.
    bx, bz = -.086, Y - .004
    ringed(m, 'paint_red', [(.010, 0), (.020, .003), (.0255, .012), (.0255, .150), (.021, .162), (.010, .168), (.0, .169)], (bx, -.066, bz), sides=22)
    ringed(m, 'paint_white', [(.0258, 0), (.0262, .001), (.0262, .026), (.0258, .027)], (bx, .040, bz), sides=22)
    for y in (-.040, .080):
        ringed(m, 'steel_dark', [(.0255, 0), (.0290, .0005), (.0290, .0115), (.0255, .012)], (bx, y, bz), sides=22)
        m.box('steel_dark', (.026, .012, .016), (bx + .026, y + .006, bz + .012), bevel=.002)
        screw(m, 'steel', (bx, y + .006, bz + .029), (0, 0, 1), .0035, .002)
    ringed(m, 'brass', [(.0105, 0), (.0105, -.010), (.008, -.012), (.008, -.020), (.0125, -.022), (.0125, -.031), (.009, -.033), (0, -.033)][::-1], (bx, -.064, bz), sides=14)
    m.tube('rubber', [(bx, -.080, bz + .008), (bx - .002, -.086, bz + .026), (bx + .012, -.094, bz + .046), (bx + .034, -.088, bz + .050), (-.036, -.070, Y + .028)], .0050, sides=9, res=4)
    fitting(m, (bx, -.080, bz + .006), rot(x=8), s=.9)
    m.tube('rubber', [(-.050, .070, Y + .012), (-.066, .092, Y + .022), (-.078, .130, Z + .014), (-.076, .150, Z + .002), (-.060, .160, Z - .006)], .0048, sides=9, res=4)
    fitting(m, (-.052, .066, Y + .010), rot(z=30) @ ALONG, s=.9)
    # Gauge by the player's thumb.
    m.cyl('brass', .007, .018, (-.020, -.066, Y + .036), sides=12)
    gauge(m, (-.020, -.074, Y + .060), rot(x=-24), .0215, 'gauge_needle')
    # Red cocking lever, folded back along the slot.
    p = (.026, .046, Y + .036)
    with m.part('lever', pivot=p):
        slab(m, 'paint_red', [(.054, Y + .027), (.054, Y + .043), (.044, Y + .047), (-.020, Y + .045), (-.048, Y + .055), (-.060, Y + .055), (-.060, Y + .047), (-.046, Y + .043), (-.022, Y + .033), (.036, Y + .029)], .013, .026, bevel=.0025, segs=2)
        m.cyl('brass', .0065, .022, p, SIDE, sides=14, bevel=.001)
        m.cyl('paint_red', .0085, .036, (.030, -.058, Y + .051), SIDE, sides=14, bevel=.002)
        for i in range(3):
            m.ring('rubber', .0086, .0014, (.020 + i * .010, -.058, Y + .051), SIDE, sides=12, seg=5)
    solid = sd_any(sd_box((.024, .080, .012), .003, (0, .010, .038)), sd_box((.056, .100, .033), .010, (0, .012, Y)))
    hold(m, grip, dn, fw, gc, solid=solid)
    hold_under(m, fore, (-.004, .222, Z - .05), solid=sd_any(sd_box((.062, .15, .031), .02, (0, .28, Z)), sd_box((.030, .050, .040), .01, (-.006, .325, .020))), thumb=(-.062, .040, .040))
    marker(m, 'muzzle', (0, .380, Z))
    marker(m, 'tape_origin', (-.006, ty + .052, tz - .026))
    return views(m, dict(eye=(-.46, -.34, .36), aim=(0, .12, .05)), dict(eye=(-.42, .72, .16), aim=(0, .14, .05)))


@weapon
def audit_repeater(m):
    Z = .094                                    # height of the drum
    Y = Z - .016                                # middle of the body, low enough to see the drum over
    grip, dn, fw, gc = pistol_grip(m, top=.040, length=.108, rake=15)
    slab(m, 'steel_dark', [(-.064, .036), (-.052, .024), (.200, .024), (.206, .030), (.206, .042), (-.068, .044)], .044, bevel=.003)
    guard(m, .028, .080, .026, -.014)
    trigger(m)
    # Body, with a deep window in the top for the paper.
    o = [(x, z + Y) for x, z in cham(.104, .092, .014, .012)]
    carve(m, 'steel_dark', s_prism(o, .222, (0, -.106, 0)), [s_box((.072, .118, .08), (0, -.012, Y + .036)), s_box((.05, .05, .02), (0, .10, Y + .050))], bevel=.0028)
    m.box('void', (.070, .116, .002), (0, -.012, Y - .0035), bevel=0)
    # White bezel, red latch.
    carve(m, 'paint_white', s_prism(rounded([(-.050, -.082), (.050, -.082), (.050, .058), (-.050, .058)], .010, 2), .008, (0, 0, Y + .052), rot(x=-90)),
          [s_box((.076, .122, .04), (0, -.012, Y + .050))], bevel=.0022)
    for x in (-1, 1):
        for y in (-.074, .050):
            screw(m, 'steel', (x * .043, y, Y + .052), (0, 0, 1), .0034, .0018)
        slab(m, 'paint_white', rounded([(-.096, Y - .034), (.090, Y - .034), (.104, Y - .020), (.104, Y + .024), (-.086, Y + .024), (-.096, Y + .012)], .004, 1), .007, x * .054, bevel=.002)
    for x in (-1, 1):
        m.cyl('brass', .0085, .006, (x * .0365, -.014, Y + .018), SIDE, sides=14)
    # The roll: punched ledger paper.
    rr, rc = .0425, (0, -.014, Y + .018)
    with m.part('roll', pivot=rc):
        m.cyl('paper', rr, .060, rc, SIDE, sides=32, bevel=.001)
        m.cyl('cardboard', .013, .064, rc, SIDE, sides=16, bevel=.001)
        holes(m, [(rr + .0003, 2 * math.pi * i / 22, (j - 2) * .0105) for i in range(22) for j in range(5) if (i * 7 + j * 5 + i * j) % 5 or j == 0], rc)
    pts = [(-.014 + rr * math.sin(a), Y + .018 + rr * math.cos(a)) for a in np.linspace(.25, .9, 5)] + [(.030, Y + .026), (.046, Y + .008)]
    ribbon(m, 'paper', [(y, z + .0012) for y, z in pts], .060)
    # Feed rollers at the front of the window.
    m.cyl('rubber', .0075, .068, (0, .040, Y + .029), SIDE, sides=14)
    m.cyl('steel', .004, .072, (0, .040, Y + .029), SIDE, sides=8, bevel=0)
    # Back plate: grille, big red button, lamp.
    o = [(x, z + Y) for x, z in cham(.098, .084, .012, .010)]
    carve(m, 'steel_dark', s_prism(o, .012, (0, -.116, 0)), [s_cyl(.0175, .012, (.022, -.117, Y + .017), ALONG, 20), s_box((.030, .010, .038), (-.024, -.117, Y - .018))], bevel=.0025)
    m.vents('gunmetal', .029, .037, 6, (-.024, -.1125, Y - .018), depth=.005)
    m.lathe('paint_red', [(.0135, 0), (.0135, .006), (.0115, .009), (.004, .0098), (0, .0098)], (.022, -.110, Y + .017), rot(x=90), sides=20)
    ringed(m, 'brass', [(.0175, 0), (.0200, .0005), (.0200, .003), (.0175, .0035)], (.022, -.1155, Y + .017), rot(x=90), 22)
    m.box('paint_white', (.040, .003, .018), (-.024, -.117, Y + .021), bevel=.001)
    words(m, 'paint_red', 'AUDIT', .0085, (-.024, -.1185, Y + .021), None, .001, res=1, bold=.05)
    for i in range(3):
        m.box('glow_red' if i == 0 else 'glow_amber' if i == 1 else 'lamp_dead', (.007, .003, .007), (.012 + i * .011, -.1172, Y - .015), bevel=.0006)
    m.tube('steel', [(.010, -.112, Y - .030), (.010, -.128, Y - .030), (.036, -.128, Y - .030), (.036, -.112, Y - .030)], .003, sides=8, res=3)
    for x in (-1, 1):
        for z in (-1, 1):
            screw(m, 'steel', (x * .042, -.116, Y + z * .034), (0, -1, 0), .0034, .002)
    # Drum of pins, spinning on six barrels.
    with m.part('drum', pivot=(0, .16, Z)):
        with m.at((0, 0, Z), ALONG):
            m.lathe('gunmetal', [(.018, .118), (.018, .366)], sides=12)
            for i in range(6):
                a = math.pi * i / 3 + math.pi / 6
                x, y = .0335 * math.cos(a), .0335 * math.sin(a)
                m.lathe('steel_dark', [(.0115, .118), (.0115, .372), (.0136, .374), (.0136, .392), (.0120, .394), (.0072, .394), (.0072, .374)], (x, y, 0), sides=10, caps=False)
                m.cyl('void', .0073, .001, (x, y, .376), sides=10, bevel=0)
            for z, h, r in ((.128, .014, .0510), (.186, .010, .0510), (.244, .010, .0510), (.302, .010, .0510)):
                m.cyl('paint_white' if h > .012 else 'gunmetal', r, h, (0, 0, z + h / 2), sides=26, bevel=.0018)
            for k, z in enumerate((.164, .218, .276)):
                m.lathe('steel_dark', [(.0475, z - .020), (.0487, z - .019), (.0487, z + .019), (.0475, z + .020)], sides=24)
                for i in range(12):
                    for q in (-1, 1):
                        a = 2 * math.pi * (i + (q + 1) / 4 + k / 3) / 12
                        with m.at((.0482 * math.cos(a), .0482 * math.sin(a), z + q * .0085), kit.rot(z=math.degrees(a)) @ rot(y=90)):
                            m.lathe('steel', [(.0030, 0), (.0025, .0055), (.0004, .0085)], sides=4, smooth=False, caps=False)
            m.lathe('brass', [(.016, .366), (.016, .378), (.010, .384), (.004, .3845)], sides=16)
    # Cage: front bearing on three rods.
    ringed(m, 'paint_white', [(.0565, 0), (.0650, 0), (.0670, .002), (.0670, .020), (.0650, .022), (.0565, .022), (.0565, 0)], (0, .326, Z), sides=32)
    ringed(m, 'paint_red', [(.0671, 0), (.0682, .001), (.0682, .006), (.0671, .007)], (0, .3335, Z), sides=32)
    for a in (52, 180, 308):
        x, z = .0622 * math.cos(math.radians(a)), Z + .0622 * math.sin(math.radians(a))
        m.cyl('steel', .0048, .215, (x, .224, z), ALONG, sides=10, bevel=0)
        nut(m, 'steel', (x, .3515, z), (0, 1, 0), .0075, .006)
        nut(m, 'steel', (x, .1215, z), (0, 1, 0), .0075, .006)
    # Side motor and its gearbox.
    mx, mz = -.088, Y + .004
    ringed(m, 'gunmetal', [(0, 0), (.012, .0), (.020, .004), (.024, .010), (.024, .096)], (mx, -.020, mz), sides=20)
    for i in range(7):
        ringed(m, 'gunmetal', [(.024, 0), (.0290, .0008), (.0290, .0042), (.024, .005)], (mx, .000 + i * .0095, mz), sides=16)
    ringed(m, 'paint_red', [(.024, 0), (.0275, .001), (.0275, .011), (.024, .012)], (mx, -.014, mz), sides=20)
    o = rounded([(-.120, Y - .026), (-.050, Y - .034), (.050, Y - .034), (.056, Y + .030), (.030, Y + .050), (-.040, Y + .050), (-.120, Y + .032)], .016, 3)
    m.prism('steel_dark', o, .026, (0, .092, 0), bevel=.0035, segs=2)
    for x, z in ((-.108, -.012), (-.108, .018), (-.060, .032), (-.060, -.022)):
        screw(m, 'steel', (x, .092, Y + z), (0, -1, 0), .004, .002)
    m.tube('rubber', [(mx, -.018, mz), (mx - .002, -.040, mz + .004), (mx + .006, -.066, mz + .002), (mx + .022, -.080, mz - .010), (-.050, -.082, mz - .018)], .0048, sides=8, res=4)
    fitting(m, (-.050, -.082, mz - .018), rot(y=-90), s=.9)
    # Red crank on the right.
    with m.part('crank', pivot=(.058, -.034, Y + .006)):
        m.cyl('brass', .011, .016, (.064, -.034, Y + .006), SIDE, sides=16)
        slab(m, 'paint_red', rounded([(-.044, Y - .002), (-.026, Y - .002), (-.030, Y + .066), (-.044, Y + .066)], .006, 2), .009, .073, bevel=.0022)
        m.cyl('steel', .004, .014, (.084, -.037, Y + .058), SIDE, sides=8, bevel=0)
        m.lathe('paint_red', [(.006, 0), (.010, .002), (.0115, .010), (.0115, .020), (.009, .027), (.003, .029)], (.080, -.037, Y + .058), SIDE, sides=16)
    # Fore grip.
    lg, ldn, lfw, lc = pistol_grip(m, top=.026, length=.112, rake=-6, w=.034, d=.042, y=.176)
    solid = sd_any(sd_box((.023, .14, .011), .003, (0, .07, .034)), sd_box((.054, .112, .046), .010, (0, .004, Y)))
    hold(m, grip, dn, fw, gc, solid=solid)
    hold(m, lg, ldn, lfw, lc, left=True, wrap=30, up=.006, trigger=None, arm=(-.40, -.74, -.54), solid=solid, pivot=tuple(lc))
    marker(m, 'muzzle', (0, .396, Z))
    marker(m, 'eject', (.056, .02, Y + .02))
    return views(m, dict(eye=(-.46, -.34, .38), aim=(0, .12, .05)), dict(eye=(-.42, .72, .16), aim=(0, .14, .05)))


def holes(m, at, c):
    """Punched holes in a roll about x: (radius, angle, x)."""
    vs, fs = [], []
    for r, a, x in at:
        o = len(vs)
        for k in range(6):
            t = 2 * math.pi * k / 6
            b = a + .0024 * math.sin(t) / r
            vs.append((c[0] + x + .0024 * math.cos(t), c[1] - r * math.cos(b), c[2] + r * math.sin(b)))
        fs.append(tuple(range(o, o + 6)))
    m.add('void', vs, fs)


@weapon
def catastrophe_launcher(m):
    A, R, B = .074, .0465, .1205                  # cylinder axis, chamber circle, bore
    grip, dn, fw, gc = pistol_grip(m, top=.036, length=.108, rake=16)
    # Back frame.
    slab(m, 'steel_dark', rounded([(-.074, .046), (-.060, .026), (.050, .026), (.050, .118), (-.050, .118), (-.074, .100)], .008, 2), .056, bevel=.004, segs=2)
    guard(m, .026, .074, .028, -.014)
    trigger(m)
    for x in (-1, 1):
        slab(m, 'paint_white', rounded([(-.060, .056), (-.052, .044), (.040, .044), (.040, .104), (-.046, .104), (-.060, .090)], .006, 2), .006, x * .030, bevel=.002)
        for y, z in ((-.046, .056), (.030, .056), (.030, .094), (-.040, .094)):
            screw(m, 'steel', (x * .033, y, z), (x, 0, 0), .004, .002)
        mark(m, 'paint_red', .030, (x * .033, -.006, .074), rot(z=90 * x), .001)
    # Recoil pad and a glowing tell-tale.
    m.lathe('rubber', [(.020, 0), (.027, .003), (.027, .012), (.022, .018), (.012, .0185), (.010, .014), (0, .014)], (0, -.070, .074), rot(x=90), sides=24)
    ringed(m, 'steel', [(.027, 0), (.0295, .001), (.0295, .005), (.027, .006)], (0, -.070, .074), rot(x=90), 24)
    for x in (-1, 1):
        m.box('glow_red', (.006, .003, .006), (x * .018, -.0665, .1035), rot(x=-32), bevel=0)
    # Top and bottom straps, front plate.
    slab(m, 'steel_dark', [(.020, .108), (.020, .118), (.044, .162), (.212, .162), (.212, .152), (.052, .152), (.050, .108)], .030, bevel=.0025)
    slab(m, 'steel_dark', [(.040, .030), (.052, -.012), (.212, -.012), (.212, -.003), (.058, -.003), (.050, .036)], .030, bevel=.0025)
    m.cyl('steel', .012, .020, (0, .052, A), ALONG, sides=16)
    carve(m, 'steel_dark', s_prism([(x, z + A + .001) for x, z in cham(.132, .174, .044, .050)], .014, (0, .200, 0)), [s_cyl(.030, .05, (0, .2, B), ALONG, 24)], bevel=.003)
    # Cylinder with five canisters.
    y0, y1 = .066, .194
    with m.part('cylinder', pivot=(0, .13, A)):
        cuts = []
        for i in range(5):
            a = math.radians(90 + 72 * i)
            cuts.append(s_cyl(.0232, .2, (R * math.cos(a), .13, A + R * math.sin(a)), ALONG, 18))
            b = a + math.radians(36)
            cuts.append(s_cyl(.0180, .078, (.0835 * math.cos(b), .102, A + .0835 * math.sin(b)), ALONG, 12))
        carve(m, 'gunmetal', s_cyl(.0745, y1 - y0, (0, (y0 + y1) / 2, A), ALONG, 40), cuts, bevel=.0016, sharp=40)
        ringed(m, 'steel', [(.0746, 0), (.0757, .001), (.0757, .008), (.0746, .009)], (0, .178, A), sides=40)
        ringed(m, 'brass', [(0, 0), (.010, 0), (.012, .002), (.012, .006)], (0, y0 - .005, A), sides=16)
        for i in range(5):
            a = math.radians(90 + 72 * i)
            p = (R * math.cos(a), y0, A + R * math.sin(a))
            ringed(m, 'paint_red', [(.0222, .004), (.0222, .118), (.015, .126), (0, .127)], p, sides=16)
            ringed(m, 'paint_white', [(.0105, -.0065), (.0212, -.0065), (.0238, -.0045), (.0238, .000), (.0224, .001), (.0224, .024), (.0221, .025)], p, sides=16)
            ringed(m, 'paint_red', [(0, -.0045), (.0070, -.0045), (.0100, -.0040), (.0100, -.0066)], p, sides=12)
            m.cyl('brass', .0045, .002, (p[0], y0 - .0045, p[2]), ALONG, sides=8, bevel=0)
    # Barrel: wide, with a collar.
    with m.part('barrel', pivot=(0, .21, B)):
        ringed(m, 'steel_dark', [(.0370, 0), (.0370, .020), (.0350, .022), (.0350, .170), (.0370, .172), (.0370, .184), (.0350, .186), (.0350, .204), (.0430, .210), (.0445, .216), (.0445, .252), (.0420, .256), (.0320, .256), (.0300, .252), (.0300, .150)], (0, .212, B), sides=32)
        m.cyl('void', .0302, .002, (0, .364, B), ALONG, sides=24, bevel=0)
        ringed(m, 'paint_red', [(.0446, 0), (.0458, .001), (.0458, .011), (.0446, .012)], (0, .436, B), sides=32)
        for i in range(8):
            a = math.pi * i / 4
            m.box('void', (.006, .014, .0006), (.0446 * math.sin(a), .4295 - .0, B + .0446 * math.cos(a)), rot(y=math.degrees(a)), bevel=0)
    # White shroud over the barrel.
    o = [(x, z + B - .004) for x, z in cham(.112, .100, .030, .016)]
    carve(m, 'paint_white', s_prism(o, .150, (0, .222, 0)),
          [s_cyl(.0400, .3, (0, .3, B), ALONG, 24), s_box((.060, .3, .06), (0, .3, B - .05)), *[s_box((.2, .026, .014), (0, .250 + i * .042, B + .004)) for i in range(3)],
           *[s_box((.034, .020, .05), (0, .247 + i * .036, B + .05)) for i in range(2)]], bevel=.0028)
    # Red ladder sight.
    for x in (-1, 1):
        m.box('paint_red', (.007, .010, .044), (x * .021, .350, B + .062), bevel=.0018)
    for i, z in enumerate((.050, .064, .082)):
        m.box('paint_red', (.040, .006, .0045 if i < 2 else .008), (0, .350, B + z), bevel=.0014)
    m.box('steel_dark', (.056, .024, .010), (0, .350, B + .044), bevel=.002)
    # Fore-end.
    fore = sd_box((.033, .062, .026), .014, (0, .292, B - .066))
    m.box('rubber', (.062, .118, .050), (0, .292, B - .066), bevel=.013, segs=3, wear=0)
    for i in range(6):
        m.box('rubber', (.066, .008, .053), (0, .245 + i * .019, B - .066), bevel=.0035, wear=0)
    m.box('steel_dark', (.052, .150, .016), (0, .286, B - .040), bevel=.003)
    # Yellow safety latch over a hazard plate.
    m.box('hazard', (.040, .044, .003), (0, -.024, .1185), bevel=.0008)
    for x in (-1, 1):
        m.box('steel_dark', (.007, .018, .018), (x * .0165, .004, .124), bevel=.002)
    with m.part('latch', pivot=(0, .006, .128)):
        slab(m, 'paint_yellow', [(.014, .122), (.014, .136), (.006, .139), (-.030, .137), (-.046, .150), (-.054, .150), (-.056, .144), (-.040, .124)], .024, bevel=.0025, segs=2)
        m.cyl('steel', .0045, .044, (0, .006, .129), SIDE, sides=12, bevel=.001)
        for i in range(3):
            m.box('void', (.018, .0025, .002), (0, -.012 - i * .006, .1378), bevel=0)
    # Loading gate lever on the left, and a pressure line.
    m.tube('rubber', [(-.030, .036, .112), (-.050, .058, .150), (-.056, .130, .162), (-.054, .200, .160), (-.046, .228, .152)], .0045, sides=8, res=4)
    fitting(m, (-.028, .034, .109), rot(y=-50), s=.9)
    solid = sd_any(sd_box((.034, .063, .046), .008, (0, -.012, .072)))
    hold(m, grip, dn, fw, gc, solid=solid)
    hold_under(m, fore, (-.004, .284, B - .09), solid=sd_any(sd_box((.056, .075, .034), .012, (0, .297, B - .006)), sd_box((.066, .010, .086), .01, (0, .207, A))), thumb=(-.066, .045, .050))
    marker(m, 'muzzle', (0, .470, B))
    marker(m, 'eject', (-.07, .13, A))
    return views(m, dict(eye=(-.50, -.38, .36), aim=(0, .13, .06)), dict(eye=(-.46, .78, .20), aim=(0, .16, .06)))


@weapon
def plasma_copier(m):
    T = -.004                                   # the top of the machine
    X = -.092                                   # its middle: it hangs to the left of the back handle
    # A D-shaped back handle, like a chainsaw's.
    grip, dn, fw, gc = pistol_grip(m, top=.028, length=.112, rake=44, w=.032, d=.036, base=False, y=.022)
    top, bot = gc - dn * .060, gc + dn * .060
    m.tube('steel_dark', [tuple(gc - dn * .050), tuple(top + dn * -.004), (-.004, top[1] + .034, top[2] - .010), (-.014, .090, -.030)], [.018, .018, .017, .017], sides=12, res=4)
    m.tube('steel_dark', [tuple(gc + dn * .050), tuple(bot + dn * .006), (-.002, bot[1] + .022, bot[2] - .024), (-.008, .020, -.094), (-.014, .084, -.096)], [.017, .017, .015, .015, .015], sides=12, res=4)
    ringed(m, 'paint_red', [(.0185, 0), (.0200, .001), (.0200, .007), (.0185, .008)], tuple(gc - dn * .046), kit.Matrix(axes((1, 0, 0), fw, -dn).tolist()), 16)
    with m.part('trigger', pivot=(0, .044, -.004)):
        slab(m, 'paint_red', [(.036, -.010), (.052, -.014), (.056, -.030), (.050, -.034), (.044, -.024), (.034, -.022)], .010, bevel=.0018)
    with m.at((X, 0, 0)):
        # Body: big shoulders, bay for the scanner, bay for the toner.
        H = .118
        zc = T - H / 2
        y0, y1 = .072, .400
        o = [(x, z + zc) for x, z in cham(.214, H, .034, .016)]
        carve(m, 'paint_white', s_prism(o, y1 - y0, (0, y0, 0)),
              [s_box((.126, .128, .10), (0, .160, T)), s_box((.128, .070, .10), (0, .320, T)), s_box((.4, .005, .4), (0, .247, zc)), s_box((.4, .005, .4), (0, .372, zc))], bevel=.003)
        bar(m, 'steel_dark', [(x, z + zc) for x, z in cham(.206, H - .008, .032, .014)], .240, .254, bevel=0)
        bar(m, 'steel_dark', [(x, z + zc) for x, z in cham(.206, H - .008, .032, .014)], .365, .379, bevel=0)
        m.box('void', (.124, .126, .002), (0, .160, T - .046), bevel=0)
        m.box('gunmetal', (.127, .069, .002), (0, .320, T - .046), bevel=0)
        # Scanner: rails, and the bar.
        for x in (-1, 1):
            m.cyl('chrome', .003, .127, (x * .052, .160, T - .030), ALONG, sides=8, bevel=0)
            for i in range(8):
                m.box('steel_dark', (.004, .003, .004), (x * .060, .108 + i * .015, T - .032), bevel=0)
        with m.part('bar', pivot=(X, .204, T - .022)):            # rests at the front, travels .086 to the back
            m.box('steel_dark', (.118, .018, .012), (0, .204, T - .024), bevel=.002)
            m.cyl('glow_cyan', .0048, .104, (0, .204, T - .015), SIDE, sides=12, bevel=.001)
            for x in (-1, 1):
                m.box('brass', (.010, .022, .016), (x * .055, .204, T - .023), bevel=.002)
        # Lid: a white frame round the platen glass, hinged at the back.
        with m.part('lid', pivot=(X, .086, T + .004)):
            carve(m, 'paint_white', s_box((.148, .158, .010), (0, .164, T + .006)), [s_box((.112, .116, .03), (0, .160, T + .006))], bevel=.0028, segs=2)
            carve(m, 'rubber', s_box((.118, .122, .005), (0, .160, T + .003)), [s_box((.106, .110, .03), (0, .160, T + .006))], bevel=.0008)
            m.box('glass', (.112, .116, .003), (0, .160, T + .004), bevel=0)
            for i in range(9):
                m.box('paint_dark', (.0008, .003 if i % 2 else .005, .0004), (-.048 + i * .012, .224 - (.0015 if i % 2 else .0025), T + .0112), bevel=0)
            words(m, 'paint_red', 'FACE DOWN', .005, (0, .232, T + .0112), rot(x=-90), .0006, res=1, bold=.04)
            m.box('steel_dark', (.052, .010, .008), (0, .245, T + .006), bevel=.002)
            for x in (-1, 1):
                m.cyl('steel_dark', .0065, .026, (x * .044, .086, T + .005), SIDE, sides=12, bevel=.001)
        for x in (-1, 1):
            m.cyl('steel', .0040, .040, (x * .044, .086, T + .005), SIDE, sides=8, bevel=0)
        # Toner bay: two glowing coils under brass hoops.
        for y in (.304, .336):
            m.cyl('glow_cyan', .0100, .100, (0, y, T - .018), SIDE, sides=14, bevel=.002)
            for i in range(8):
                m.ring('brass', .0118, .0020, (-.0455 + i * .013, y, T - .018), rot(y=90, z=8), sides=13, seg=5)
            for x in (-1, 1):
                m.lathe('steel_dark', [(.0145, 0), (.0145, .010), (.011, .013)], (x * .0635, y, T - .018), rot(y=-90 * x), sides=14)
        for i in range(3):
            m.box('steel_dark', (.0045, .070, .0045), ((i - 1) * .040, .320, T + .000), bevel=.001)
        # Exhaust louvres on both shoulders.
        m.box('glow_cyan', (.004, .110, .004), (-.0865, .160, T - .021), rot(y=-45), bevel=0)
        m.box('glow_cyan', (.004, .110, .004), (.0865, .160, T - .021), rot(y=45), bevel=0)
        with m.part('vents', pivot=(X, .160, T - .017)):
            for x in (-1, 1):
                with m.at((x * .0905, .160, T - .0165), rot(y=45 * x)):
                    carve(m, 'steel_dark', s_box((.038, .132, .006), (0, 0, .001)), [s_box((.028, .009, .03), (0, -.0525 + i * .015, 0)) for i in range(8)], bevel=.0012)
                    for i in range(8):
                        m.box('gunmetal', (.028, .0095, .0014), (0, -.0525 + i * .015, .001), rot(x=35), bevel=0)
        # Back panel: keypad, counter, mains switch.
        m.box('steel_dark', (.176, .008, .072), (0, .070, zc - .004), bevel=.003)
        for x in (-1, 1):
            m.vents('gunmetal', .040, .040, 5, (x * .058, .0655, zc - .006), depth=.005)
            for z in (-1, 1):
                screw(m, 'steel', (x * .083, .066, zc - .004 + z * .031), (0, -1, 0), .0034, .002)
        m.box('steel', (.056, .004, .024), (0, .0655, zc + .012), bevel=.0012)
        m.box('glow_cyan', (.048, .003, .016), (0, .0640, zc + .012), bevel=.0006)
        words(m, 'paint_dark', '0017', .0125, (0, .0625, zc + .012), None, .0006, res=1, bold=.03)
        ringed(m, 'steel', [(.0095, .0035), (.0118, .003), (.0118, 0)], (-.015, .0660, zc - .020), rot(x=90), 14)
        m.lathe('paint_red', [(.0092, 0), (.0092, .005), (.0075, .007), (0, .0074)], (-.015, .0665, zc - .020), rot(x=90), sides=16)
        for i in range(3):
            m.box('glow_amber' if i == 2 else 'paint_white', (.0075, .004, .0075), (.005 + i * .0105, .0650, zc - .020), bevel=.001)
        # Nose: the output slot, with rollers in it, and red bumpers.
        o = [(x, z + zc) for x, z in cham(.196, H - .014, .040, .030)]
        carve(m, 'steel_dark', s_prism(o, .046, (0, .398, 0)), [s_box((.140, .05, .030), (0, .436, zc))], bevel=.0035, segs=2)
        m.box('glow_cyan', (.132, .002, .010), (0, .413, zc), bevel=0)
        for z in (-1, 1):
            m.cyl('rubber', .0075, .136, (0, .428, zc + z * .0115), SIDE, sides=12)
            m.box('steel', (.150, .010, .004), (0, .443, zc + z * .0180), bevel=.001)
        for x in (-1, 1):
            slab(m, 'paint_red', rounded([(.278, zc - .034), (.392, zc - .034), (.404, zc - .018), (.404, zc + .008), (.390, zc + .020), (.278, zc + .020)], .008, 2), .012, x * .110, bevel=.003, segs=2)
            for y in (.296, .384):
                screw(m, 'steel', (x * .116, y, zc - .007), (x, 0, 0), .005, .0025)
            m.tube('rubber', [(x * .106, .110, zc - .034), (x * .120, .130, zc - .036), (x * .122, .200, zc - .034), (x * .118, .256, zc - .024), (x * .108, .282, zc - .012)], .0062, sides=8, res=4)
        mark(m, 'paint_red', .026, (-.107, .165, zc + .0), rot(z=-90), .001)
    zc = T - .059
    # Handle on the left side for the other hand.
    hx, hy = X - .148, .262
    lg, ldn, lfw, lc = pistol_grip(m, top=T + .012, length=.108, rake=8, w=.032, d=.038, x=hx, y=hy, base=False)
    for z, y in ((T + .006, hy + .002), (T - .104, hy - .016)):
        m.tube('steel_dark', [(X - .100, y, z - .016 if z < T - .05 else z - .030), (X - .120, y, z - (.006 if z > T - .05 else -.006)), (hx, y, z), (hx, y, z - .016 if z > T - .05 else z + .016)], [.0125, .0125, .0145, .0165], sides=12, res=4)
        m.cyl('paint_red', .0165, .008, (X - .106, y, z - .022 if z > T - .05 else z - .010), SIDE, sides=16, bevel=.0015)
    body = sd_any(sd_box((.107, .165, .059), .010, (X, .236, zc)), sd_box((.074, .085, .012), .003, (X, .164, T)))
    hold(m, grip, dn, fw, gc, wrap=36, up=.010, slide=.010, trigger=(40, 40, 20), arm=(.24, -.78, -.56), solid=body)
    hold(m, lg, ldn, lfw, lc, left=True, wrap=26, up=.010, slide=.010, trigger=None, arm=(-.42, -.70, -.56), solid=body, pivot=tuple(lc), thumb=(-.030, .026, .034))
    marker(m, 'muzzle', (X, .450, zc))
    return views(m, dict(eye=(-.60, -.34, .46), aim=(X, .14, -.03)), dict(eye=(-.62, .84, .20), aim=(X, .18, -.04)))


@weapon
def binding_engine(m):
    X, Z = -.158, .010                          # the reactor hangs between the hands
    K = {}
    for left in (False, True):
        x = 2 * X if left else 0
        K[left] = pistol_grip(m, top=.056, length=.118, rake=10, w=.034, d=.042, x=x)
        s = -1 if left else 1
        # Bracket above the hand, and the tube frame it belongs to.
        m.box('steel_dark', (.040, .064, .020), (x, .002, .062), bevel=.004, segs=2)
        slab(m, 'paint_red', [(-.026, .072), (.030, .072), (.024, .080), (-.020, .080)], .030, x, bevel=.002)
        m.tube('brass', [(x, .026, .062), (x - s * .012, .060, .064), (x - s * .050, .078, .060), (X + s * .080, .078, .050)], .0085, sides=10, res=3)
        m.tube('brass', [(x - s * .014, -.012, .064), (x - s * .034, -.014, .069), (x - s * .058, -.030, .060), (X + s * .078, -.046, .040)], .0085, sides=10, res=3)
        for y in (-.047, .078):
            m.cyl('steel_dark', .0135, .010, (X + s * (.082 if y < 0 else .088), y, .043 if y < 0 else .051), SIDE, sides=14)
        with m.part('trigger' if not left else m.name):
            if not left:
                slab(m, 'paint_red', [(.030, .052), (.030, .036), (.036, .024), (.041, .020), (.044, .022), (.040, .034), (.040, .052)], .010, bevel=.0018)
    # Boiler end: a brass block, riveted.
    c8 = lambda w, h, c: [(a + X, b + Z) for a, b in cham(w, h, c)]
    carve(m, 'brass', s_prism(c8(.160, .136, .038), .066, (0, -.072, 0)), [s_prism(c8(.124, .100, .028), .02, (0, -.082, 0))], bevel=.004, segs=2)
    bar(m, 'paint_dark', c8(.126, .102, .028), -.066, -.058, bevel=0)
    bar(m, 'paint_red', c8(.168, .144, .041), -.018, -.006, bevel=.003, segs=2)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        q = 1 / max(abs(math.cos(a)) / .071, abs(math.sin(a)) / .059, (abs(math.cos(a)) + abs(math.sin(a))) / .0965)
        screw(m, 'steel_dark', (X + math.cos(a) * q, -.072, Z + math.sin(a) * q), (0, -1, 0), .0046, .003, False)
    # Two gauges and a tell-tale over the valve wheel.
    for x in (-1, 1):
        gauge(m, (X + x * .036, -.068, Z + .016), rot(x=-6), .0200, None, 'brass', .006)
        m.cyl('steel_dark', .0055, .006, (X + x * .050, -.068, Z - .026), ALONG, sides=6, bevel=.001)
    m.box('steel', (.058, .003, .011), (X, -.0675, Z + .043), bevel=.0006)
    m.box('glow_cyan', (.050, .003, .005), (X, -.0685, Z + .043), bevel=.0006)
    W0 = (X, -.100, Z - .014)
    m.cyl('brass', .0075, .036, (X, -.080, W0[2]), ALONG, sides=14)
    with m.part('wheel', pivot=W0):
        m.ring('paint_red', .0290, .0050, W0, ALONG, sides=26, seg=8)
        for i in range(5):
            a = 2 * math.pi * i / 5
            m.box('paint_red', (.024, .006, .007), (X + math.cos(a) * .018, W0[1], W0[2] + math.sin(a) * .018), rot(y=-math.degrees(a)), bevel=.0018)
        m.lathe('brass', [(.010, -.006), (.012, -.004), (.012, .005), (.008, .009), (.003, .010)], W0, rot(x=90), sides=16)
    # The core.
    with m.part('core', pivot=(X, .09, Z)):
        with m.at((X, 0, Z), ALONG):
            m.lathe('glow_cyan', [(.022, .002), (.034, .010), (.034, .176), (.022, .184)], sides=20)
            for i in range(6):
                m.lathe('steel_dark', [(.0345, 0), (.0395, .001), (.0395, .006), (.0345, .007)], (0, 0, .012 + i * .0315), sides=16, caps=False)
            for i in range(4):
                with m.at((0, 0, 0), rot(z=90 * i)):
                    m.box('brass', (.010, .005, .176), (.0385, 0, .093), bevel=.0012)
    # Its cage: hoops and bars, open at the top so the light gets out.
    for y in (.002, .094, .186):
        ringed(m, 'brass', [(.0500, 0), (.0585, 0), (.0585, .010), (.0500, .010)], (X, y - .005, Z), sides=24)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        m.cyl('brass_dark', .0048, .200, (X + .0545 * math.cos(a), .094, Z + .0545 * math.sin(a)), ALONG, sides=6, bevel=0)
    bar(m, 'steel_dark', [(X - .070, Z - .072), (X + .070, Z - .072), (X + .062, Z - .054), (X - .062, Z - .054)], -.010, .204, bevel=.003)
    # Front end: claw hinges and the muzzle.
    carve(m, 'brass', s_prism(c8(.176, .132, .038), .046, (0, .196, 0)), [s_cyl(.034, .2, (X, .2, Z), ALONG, 24)], bevel=.004, segs=2)
    bar(m, 'paint_red', c8(.182, .138, .040), .206, .216, bevel=.002)
    ringed(m, 'brass', [(.050, 0), (.050, .010), (.044, .014), (.044, .040), (.050, .044), (.052, .050), (.052, .066), (.048, .070), (.036, .070), (.033, .064), (.031, .008)], (X, .240, Z), sides=24)
    ringed(m, 'steel_dark', [(.0445, 0), (.0465, .001), (.0465, .006), (.0445, .007)], (X, .262, Z), sides=20)
    m.cyl('glow_cyan', .030, .002, (X, .246, Z), ALONG, sides=20, bevel=0)
    for i in range(3):
        m.box('steel_dark', (.066, .006, .005), (X, .286, Z), rot(y=60 * i), bevel=.001)
    for s, name in ((-1, 'claw_l'), (1, 'claw_r')):
        px, py = X + s * .112, .222
        m.box('steel_dark', (.034, .036, .086), (X + s * .094, py, Z + .008), bevel=.004, segs=2)
        with m.part(name, pivot=(px, py, Z)):
            flip = lambda o: [(X + s * a, b) for a, b in (o if s > 0 else o[::-1])]
            # An arm like a parrot's beak: heavy at the elbow, thin at the tip.
            plank(m, 'paint_red', flip([(.104, .204), (.128, .204), (.166, .236), (.186, .292), (.180, .352), (.146, .408), (.094, .448), (.050, .468), (.048, .456), (.084, .424), (.116, .384), (.136, .340), (.138, .296), (.124, .256)]), .072, Z + .012, bevel=.004)
            plank(m, 'brass', flip([(.130, .222), (.154, .240), (.173, .292), (.167, .348), (.136, .398), (.090, .434), (.084, .428), (.124, .386), (.146, .342), (.149, .294), (.136, .250)]), .079, Z + .012, bevel=.0015)
            for a, b in ((.160, .262), (.170, .322), (.140, .388)):
                m.cyl('steel', .0062, .084, (X + s * (a - .007), b, Z + .012), sides=6, bevel=.001, smooth=False)
            m.cyl('steel', .0120, .098, (px, py, Z + .012), sides=16, bevel=.002)
            for z in (-1, 1):
                m.cyl('brass', .0165, .007, (px, py, Z + .012 + z * .046), sides=6, bevel=.0012, smooth=False)
            # Teeth, like the comb of a binder.
            for a, b, t in ((.137, .306, 4), (.133, .346, 18), (.116, .384, 34), (.090, .420, 46), (.064, .443, 56)):
                for z in (-.018, .012, .042):
                    with m.at((X + s * a, b, Z + z), rot(z=s * (90 + t)) @ rot(x=-90)):
                        m.lathe('steel', [(.0060, -.003), (.0014, .024)], sides=5, smooth=False, caps=False)
    # Pressure pipes over the shoulders.
    for s in (-1, 1):
        m.tube('steel_dark', [(X + s * .050, -.036, Z + .064), (X + s * .058, -.032, Z + .080), (X + s * .068, -.008, Z + .086), (X + s * .072, .090, Z + .082), (X + s * .068, .180, Z + .080), (X + s * .058, .212, Z + .078), (X + s * .050, .218, Z + .062)], .0078, sides=9, res=3)
        for y, z in ((.045, .0845), (.140, .0825)):
            ringed(m, 'brass', [(.008, 0), (.0115, .001), (.0115, .009), (.008, .010)], (X + s * .0715, y, Z + z), sides=12)
        m.lathe('brass', [(.014, 0), (.014, .005), (.010, .008), (.010, .014)], (X + s * .050, -.036, Z + .067), sides=12)
        m.tube('rubber', [(X + s * .074, -.034, Z - .036), (X + s * .100, -.030, Z - .050), (X + s * .104, .040, Z - .056), (X + s * .098, .150, Z - .050), (X + s * .084, .204, Z - .034)], .0070, sides=7, res=3)
    mark(m, 'paint_red', .034, (X, -.040, Z + .0685), rot(x=-90), .0016)
    for left, (sdf, dn, fw, gc) in K.items():
        s = -1 if left else 1
        hold(m, sdf, dn, fw, gc, left=left, up=.006, wrap=44, trigger=None if left else (44, 34, 18), arm=(s * .34, -.76, -.55), solid=sd_box((.022, .034, .013), .003, (gc[0], .002, .064)), pivot=(2 * X if left else 0, 0, 0))
    marker(m, 'muzzle', (X, .316, Z))
    return views(m, dict(eye=(-.52, -.44, .46), aim=(X, .12, .0)), dict(eye=(-.62, .92, .30), aim=(X, .14, -.01)))


if __name__ == '__main__':
    kit.main(W, 'weapons')
