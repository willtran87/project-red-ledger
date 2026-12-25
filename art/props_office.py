"""Office furniture and equipment.  Blender -b --factory-startup -P art/props_office.py -- [--shots DIR] [name ...]"""
import bpy, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import rot, V, noise, Matrix

P = {}
MATS = open(os.path.join(kit.ROOT, 'src', 'world', 'mats.gd')).read()


def prop(f):
    P[f.__name__] = f
    return f


# ---- shared helpers. props_plant, props_archive and props_exec import these.
FRONT = rot(x=90)      # turns a thing's z towards the viewer (-Y)
BACK = rot(x=-90)
LEFT = rot(y=-90)      # z towards -X
RIGHT = rot(y=90)


def _preview(name, _old=kit.material):
    """Previews closer to the game: normal maps, dimmed emitters, cut-outs, and holes where a face is back to front."""
    new = '~' + name not in bpy.data.materials
    mt = _old(name)
    if new and name.startswith('glass'):
        b = mt.node_tree.nodes['Principled BSDF']
        b.inputs['Transmission Weight'].default_value = 0
        b.inputs['Alpha'].default_value = {'glass': .10, 'glass_dirty': .55}.get(name, .45)
    if not new or name.startswith('glass'):
        return mt
    N, L = mt.node_tree.nodes, mt.node_tree.links
    b = N['Principled BSDF']
    nm = [n for n in N if n.type == 'TEX_IMAGE'][1]
    sep, com, mp = N.new('ShaderNodeSeparateColor'), N.new('ShaderNodeCombineColor'), N.new('ShaderNodeNormalMap')
    L.new(nm.outputs['Color'], sep.inputs[0])
    L.new(sep.outputs[0], com.inputs[0])
    L.new(sep.outputs[1], com.inputs[1])
    com.inputs[2].default_value = 1
    L.new(com.outputs[0], mp.inputs['Color'])
    L.new(mp.outputs[0], b.inputs['Normal'])
    k = N.new('ShaderNodeMath')
    if name == 'grate':
        k.operation = 'GREATER_THAN'
        k.inputs[1].default_value = .75
        L.new(nm.outputs['Alpha'], k.inputs[0])
    else:
        k.operation = 'SUBTRACT'
        k.inputs[0].default_value = 1
        L.new(N.new('ShaderNodeNewGeometry').outputs['Backfacing'], k.inputs[1])
    L.new(k.outputs[0], b.inputs['Alpha'])
    row = re.search(r'^\t"%s": (.*)$' % name, MATS, re.M).group(1)
    amount = float((re.findall(r'"wear_amount": ([\d.]+)', row) or ['.7'])[0])
    tone = (re.findall(r'"wear_color": Color\("(\w+)"\)', row) or ['8c8a85'])[0]
    mix = b.inputs['Base Color'].links[0].from_node
    red = mix.inputs['Factor'].links[0].from_socket
    w = N.new('ShaderNodeMath')
    w.operation = 'MULTIPLY'
    w.inputs[1].default_value = amount * .6
    L.new(red, w.inputs[0])
    L.new(w.outputs[0], mix.inputs['Factor'])
    mix.inputs['B'].default_value = (*[(int(tone[i:i + 2], 16) / 255) ** 2.2 * .9 for i in (0, 2, 4)], 1)
    if kit.DEFS[name]['emit']:
        e = N.new('ShaderNodeMath')
        e.operation = 'MULTIPLY'
        e.inputs[1].default_value = kit.DEFS[name]['energy'] * .8
        L.new([n for n in N if n.type == 'ATTRIBUTE'][0].outputs['Alpha'], e.inputs[0])
        L.new(e.outputs[0], b.inputs['Emission Strength'])
    return mt


kit.material = _preview


def _sheet(self, mat, w, h, loc=(0, 0, 0), r=None, curl=.0, crumple=.0, thick=.0012, res=(6, 6), seed=None, **k):
    """kit's sheet, cut into triangles so that both faces fold along the same diagonal."""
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
            for f in ((a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)):
                t = [(vs[c][0], vs[c][1]) for c in f]
                fs += [f, tuple(c + n for c in reversed(f))]
                uv += [t, list(reversed(t))]
    with self.at(loc, r):
        self.add(mat, vs, fs, uv, smooth=crumple == 0, **k)


kit.Model.sheet = _sheet


def _add(self, mat, verts, faces, uvs=None, *a, _old=kit.Model.add, **k):
    """kit's tube gives its end caps no UVs, which leaves the normal map without a direction. Map those faces flat."""
    if uvs is not None:
        for i, u in enumerate(uvs):
            if all(q[0] == u[0][0] and q[1] == u[0][1] for q in u):
                q = [V(verts[j]) for j in faces[i]]
                n = (q[1] - q[0]).cross(q[2] - q[0])
                ax = max(range(3), key=lambda c: abs(n[c]))
                uvs[i] = [tuple(c[j] for j in range(3) if j != ax) for c in q]
    _old(self, mat, verts, faces, uvs, *a, **k)


kit.Model.add = _add


def solid(m, mat, vs, fs, uvs=None, **k):
    """Adds a closed shape, turning it the right way out if need be."""
    vs = [V(v) for v in vs]
    c = sum(vs, V((0, 0, 0))) / len(vs)
    vol = 0
    for f in fs:
        a = vs[f[0]] - c
        for i in range(1, len(f) - 1):
            vol += a.dot((vs[f[i]] - c).cross(vs[f[i + 1]] - c))
    if vol < 0:
        fs = [tuple(reversed(f)) for f in fs]
        uvs = uvs and [list(reversed(u)) for u in uvs]
    m.add(mat, vs, fs, uvs, **k)


def loft(m, mat, rings, caps=True, smooth=False, **k):
    """Skin over a list of closed loops with the same number of points."""
    n = len(rings[0])
    vs = [V(p) for q in rings for p in q]
    fs, uv, run = [], [], [0]
    for a, b in zip(rings, rings[1:]):
        run.append(run[-1] + sum((V(p) - V(q)).length for p, q in zip(a, b)) / n)
    lens = [0]
    for j in range(n):
        lens.append(lens[-1] + max((V(q[j]) - V(q[(j + 1) % n])).length for q in rings))
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            fs.append((a, b, b + n, a + n))
            uv.append([(lens[j], run[i]), (lens[j + 1], run[i]), (lens[j + 1], run[i + 1]), (lens[j], run[i + 1])])
    if caps:
        for f in (tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))):
            q = [vs[i] for i in f]
            nrm = (q[1] - q[0]).cross(q[2] - q[1])
            a = max(range(3), key=lambda i: abs(nrm[i]))
            fs.append(f)
            uv.append([tuple(p[i] for i in range(3) if i != a) for p in q])
    solid(m, mat, vs, fs, uv, smooth=smooth, **k)


def sweep(m, mat, profile, path, caps=True, closed=False, **k):
    """Carries a closed (out, z) profile along a path in plan. Travelling +X, out is -Y. Corners are mitred."""
    P2 = [V((p[0], p[1], p[2] if len(p) > 2 else 0)) for p in path]
    rings, n = [], len(P2)
    for i, p in enumerate(P2):
        a = P2[(i - 1) % n] if closed or i else None
        b = P2[(i + 1) % n] if closed or i < n - 1 else None
        d0 = (p - a).to_2d().normalized() if a is not None else (b - p).to_2d().normalized()
        d1 = (b - p).to_2d().normalized() if b is not None else d0
        t = (d0 + d1).normalized()
        o = V((t.y, -t.x, 0)) / max(t.dot(d0), .3)
        rings.append([p + o * q + V((0, 0, z)) for q, z in profile])
    if closed:
        rings.append(rings[0])
    loft(m, mat, rings, caps=caps and not closed, **k)


def rrect(w, h, rad=0, seg=2, c=(0, 0)):
    """Rounded rectangle outline, anticlockwise, as 2D points."""
    if rad <= 0:
        return [(c[0] + x * w / 2, c[1] + y * h / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    out = []
    for (x, y, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((c[0] + x * (w / 2 - rad) + rad * math.cos(a), c[1] + y * (h / 2 - rad) + rad * math.sin(a)))
    return out


def frame(m, mat, w, h, b, d, loc=(0, 0, 0), r=None, lip=0, bb=None, bevel=.003, **k):
    """A rectangular frame facing -Y, back at y = 0. w and h are outside sizes, b the border, bb the bottom border, lip how far the inner edge falls back."""
    bb = b if bb is None else bb
    rings = []
    for k0, y in ((0, 0), (0, -d), (1, -d + lip), (1, 0)):
        x0, z0, z1 = w / 2 - b * k0, -h / 2 + bb * k0, h / 2 - b * k0
        rings.append([(-x0, y, z0), (x0, y, z0), (x0, y, z1), (-x0, y, z1)])
    vs = [p for q in rings for p in q]
    fs = [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) % 4 * 4 + (j + 1) % 4, (i + 1) % 4 * 4 + j) for i in range(4) for j in range(4)]
    with m.at(loc, r):
        m.add(mat, vs, [tuple(reversed(f)) for f in fs] if _turned(vs, fs) else fs, bevel=bevel, **k)


def _turned(vs, fs):
    v = 0
    for f in fs:
        a = V(vs[f[0]])
        for i in range(1, len(f) - 1):
            v += a.dot(V(vs[f[i]]).cross(V(vs[f[i + 1]])))
    return v < 0


def cushion(m, mat, size, loc=(0, 0, 0), r=None, n=(6, 6, 2), p=6, puff=0, warp=None, crumple=0, smooth=True, **k):
    """A stuffed box: rounded all over, puffed on its broad faces."""
    nx, ny, nz = n
    ids, vs, fs = {}, [], []

    def at(i, j, l):
        if (i, j, l) not in ids:
            q = []
            for a, c in ((i, nx), (j, ny), (l, nz)):
                t = 2 * a / c - 1
                q.append(math.copysign(1 - (1 - abs(t)) ** 1.6, t))
            f = sum(abs(t) ** p for t in q) ** (1 / p)
            u, v, w = (t / f for t in q)
            co = V((u * size[0] / 2, v * size[1] / 2, w * size[2] / 2 + puff * w * (1 - u * u) * (1 - v * v)))
            if crumple:
                co += noise.noise_vector(co * 7 / max(size) * 1.3 + V((len(m.order), size[0] * 50, m.rng.random() * .01 + loc[0] * 9))) * crumple
            ids[(i, j, l)] = len(vs)
            vs.append(V(warp(co)) if warp else co)
        return ids[(i, j, l)]
    for l, s in ((0, 1), (nz, 0)):
        for i in range(nx):
            for j in range(ny):
                f = (at(i, j, l), at(i + 1, j, l), at(i + 1, j + 1, l), at(i, j + 1, l))
                fs.append(tuple(reversed(f)) if s else f)
    for j, s in ((0, 0), (ny, 1)):
        for i in range(nx):
            for l in range(nz):
                f = (at(i, j, l), at(i + 1, j, l), at(i + 1, j, l + 1), at(i, j, l + 1))
                fs.append(tuple(reversed(f)) if s else f)
    for i, s in ((0, 1), (nx, 0)):
        for j in range(ny):
            for l in range(nz):
                f = (at(i, j, l), at(i, j + 1, l), at(i, j + 1, l + 1), at(i, j, l + 1))
                fs.append(tuple(reversed(f)) if s else f)
    with m.at(loc, r):
        m.add(mat, vs, fs, smooth=smooth, **k)


def quads(m, mat, rects, loc=(0, 0, 0), r=None, **k):
    """Flat rectangles facing -Y, each (x, z, w, h) by its centre. Print, slots, labels."""
    vs, fs = [], []
    for x, z, w, h in rects:
        a = len(vs)
        vs += [(x - w / 2, 0, z - h / 2), (x + w / 2, 0, z - h / 2), (x + w / 2, 0, z + h / 2), (x - w / 2, 0, z + h / 2)]
        fs.append((a, a + 1, a + 2, a + 3))
    with m.at(loc, r):
        m.add(mat, vs, fs, **k)


def lines(m, w, h, n, loc=(0, 0, 0), r=None, mat='plastic_dark', fill=.26):
    """Printed lines of unreadable type filling w by h."""
    R, out = m.rng, []
    for i in range(n):
        z = h * (.5 - (i + .5) / n)
        x, e = -w / 2, w / 2 * (1 if R.random() < .7 else R.uniform(-.2, .7))
        while x < e - .01 * w:
            q = min(w * R.uniform(.12, .45), e - x)
            out.append((x + q / 2, z, q * .94, h / n * fill))
            x += q
    quads(m, mat, out, loc, r)


def studs(m, mat, pts, rad=.008, h=.005, r=FRONT, sides=6, **k):
    """Bolt heads for next to nothing: 16 triangles each."""
    vs, fs = [], []
    r = r if r is not None else rot()
    for p in pts:
        a = len(vs)
        for q, z in ((rad, 0), (rad * .75, h)):
            vs += [V(p) + r @ V((q * math.cos(2 * math.pi * i / sides), q * math.sin(2 * math.pi * i / sides), z)) for i in range(sides)]
        fs += [(a + i, a + (i + 1) % sides, a + (i + 1) % sides + sides, a + i + sides) for i in range(sides)]
        fs.append(tuple(range(a + sides, a + 2 * sides)))
    m.add(mat, vs, fs, **({'wear': .7} | k))


def keys(m, mat, pts, size, h, loc=(0, 0, 0), r=None, **k):
    """Key caps standing on xy at each (x, y) or (x, y, width). Ten triangles each."""
    vs, fs = [], []
    for p in pts:
        a, w, d = len(vs), (p[2] if len(p) > 2 else size[0]) / 2, size[1] / 2
        for s, z in ((1, 0), (.78, h)):
            vs += [(p[0] - w * s, p[1] - d * s, z), (p[0] + w * s, p[1] - d * s, z), (p[0] + w * s, p[1] + d * s, z), (p[0] - w * s, p[1] + d * s, z)]
        fs += [(a, a + 1, a + 5, a + 4), (a + 1, a + 2, a + 6, a + 5), (a + 2, a + 3, a + 7, a + 6), (a + 3, a, a + 4, a + 7), (a + 4, a + 5, a + 6, a + 7)]
    with m.at(loc, r):
        m.add(mat, vs, fs, **k)


def mark(m, size, loc=(0, 0, 0), r=None, mat='paint_red', sq='paint_white', depth=.012, bevel=0, chev=None):
    """The company mark, size wide, facing -Y with its back at y = 0. chev lists which roofs to draw."""
    s = size / 88
    with m.at(loc, r):
        for i, (a, y0, y1, t) in enumerate(((44, 58, 30, 10), (36, 74, 51, 9), (28, 90, 72, 8))):
            if chev is None or i in chev:
                o = [(-a, y0 + t), (0, y1 + t), (a, y0 + t), (a, y0), (0, y1), (-a, y0)]
                m.prism(mat, [(x * s, (68 - y) * s) for x, y in o], depth, (0, -depth, 0), bevel=bevel)
        if sq:
            m.box(sq, (28 * s, depth, 14 * s), (0, -depth / 2, -31 * s), bevel=bevel)


def ream(m, w, d, h, loc=(0, 0, 0), r=None, top='paper', bevel=0, side='paper_stack'):
    """A block of paper: ruled edges and a plain top. Fourteen triangles, or 46 with a bevel."""
    with m.at(loc, r):
        m.box(side, (w, d, h), (0, 0, h / 2), bevel=bevel)
        x, y = w / 2 - bevel * 1.5, d / 2 - bevel * 1.5
        m.add(top, [(-x, -y, h + .001), (x, -y, h + .001), (x, y, h + .001), (-x, y, h + .001)], [(0, 1, 2, 3)])


def pile(m, w, d, h, loc=(0, 0, 0), r=None, step=.05, lean=0, mess=.015, bevel=0, folders=.25, top=True):
    """A stack of reams and folders that has been added to by many hands. lean moves the top sideways in x."""
    R, z = m.rng, 0
    with m.at(loc, r):
        while z < h - .004:
            t = min(step * R.uniform(.5, 1.5), h - z)
            if h - z - t < step * .3:
                t = h - z
            x = lean * (z / h) ** 1.5
            a = R.uniform(-5, 5) * mess / .015
            if R.random() < folders:
                m.box('cardboard', (w * 1.04, d * 1.02, .006), (x + R.uniform(-mess, mess), R.uniform(-mess, mess), z + .003), rot(z=a), bevel=0)
                z += .006
                t = max(t - .006, .006)
            last = z + t > h - .006
            ream(m, w * R.uniform(.92, 1), d * R.uniform(.92, 1), t, (x + R.uniform(-mess, mess), R.uniform(-mess, mess), z), rot(z=a), bevel=bevel)
            z += t
            if last:
                break
        if top:
            m.sheet('paper', .21, .297, (lean + R.uniform(-.02, .02), 0, z + .006), rot(z=R.uniform(-25, 25)), curl=.006, res=(2, 3))


def leaf_on(m, x, y, z, nrm, mat='paper', size=(.21, .297), curl=.03, crumple=.02, res=(2, 3), yaw=None):
    """One loose sheet lying on a slope."""
    R = m.rng
    q = V(nrm).to_track_quat('Z', 'Y').to_matrix() @ rot(z=R.uniform(0, 360) if yaw is None else yaw)
    m.sheet(mat, *size, (x, y, z), q, curl=curl * R.uniform(-.3, 1), crumple=crumple * R.random(), res=res)


def mound(m, hf, xr, yr, grid=(14, 8), slabs=60, sheets=50, base='paper', slab=(.21, .30, .06), folders=.2, seed=0, tilt=1.0, form=.06):
    """A bank of paper. hf(x, y) is its height. A crumpled skin fills the middle, reams break the surface, loose sheets lie on top."""
    R = m.rng
    nx, ny = grid
    (x0, x1), (y0, y1) = xr, yr

    def normal(x, y):
        e = .04
        return V((hf(x - e, y) - hf(x + e, y), hf(x, y - e) - hf(x, y + e), 2 * e)).normalized()
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            h = hf(x, y)
            vs.append((x, y, max(h - .03 + .05 * noise.noise(V((x * 5, y * 5, seed + 3))) * min(1, h * 5), -.01 if h < .02 else .002)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            if max(vs[q][2] for q in (a, a + 1, a + nx + 1, a + nx + 2)) > .003:
                fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    m.add(base, vs, fs)
    for k, n in (('slab', slabs), ('sheet', sheets)):
        done = tries = 0
        while done < n and tries < n * 30:
            tries += 1
            x, y = R.uniform(x0, x1), R.uniform(y0, y1)
            h = hf(x, y)
            if h < (.05 if k == 'slab' else .004):
                continue
            done += 1
            nr = normal(x, y)
            if k == 'slab':
                t = slab[2] * R.uniform(.5, 1.6)
                nr = (nr * tilt * .7 + V((R.uniform(-.2, .2), R.uniform(-.2, .2), 1))).normalized()
                q = nr.to_track_quat('Z', 'Y').to_matrix() @ rot(z=R.uniform(0, 360))
                z = max(h - t * R.uniform(.35, .8), 0)
                if R.random() < folders:
                    m.box('cardboard', (slab[0] * 1.15, slab[1] * 1.05, .008), V((x, y, z)) + nr * (t + .005), q, bevel=0)
                ream(m, slab[0] * R.uniform(.9, 1.1), slab[1] * R.uniform(.9, 1.1), t, (x, y, z), q)
            else:
                leaf_on(m, x, y, h + R.uniform(.008, .035), nr + V((R.uniform(-.2, .2), R.uniform(-.2, .2), 0)))


def castor(m, loc, rad=.03, yaw=0, mat='rubber', fork='steel_dark', sides=10):
    """A swivel castor standing on the floor; its plate is at 2.6 radii."""
    with m.at(loc, rot(z=yaw)):
        m.cyl(mat, rad, rad * .8, (0, rad * .5, rad), RIGHT, sides=sides, bevel=0, smooth=False)
        for s in (-1, 1):
            m.prism(fork, [(-rad * .6, rad * 2.3), (rad * .3, rad * .7), (rad * .8, rad * .7), (rad * .6, rad * 2.3)], rad * .12, (s * rad * .55 + rad * .06, 0, 0), rot(z=90), bevel=0)
        m.box(fork, (rad * 1.5, rad * 1.5, rad * .3), (0, 0, rad * 2.45), bevel=0)


def bar(m, mat, a, b, w, d=None, bevel=.003, up=(0, 0, 1), **k):
    """A straight box section from a to b, w wide and d deep."""
    a, b = V(a), V(b)
    q = (b - a).normalized()
    s = q.cross(V(up))
    s = (s if s.length > 1e-3 else q.cross(V((0, 1, 0)))).normalized()
    r = Matrix((s, q.cross(s), q)).transposed()
    m.box(mat, (w, d or w, (b - a).length), (a + b) / 2, r, bevel=bevel, **k)


@prop
def filing_cabinet(m):
    w, d, h = .47, .62, 1.33
    m.box('paint_grey', (w, d - .03, h - .05), (0, .015, h / 2 + .025), bevel=.008)
    m.box('paint_dark', (w - .03, d - .06, .05), (0, .02, .025), bevel=.003)
    for i in range(4):
        z = .05 + (h - .07) * (i + .5) / 4
        out = .16 if i == 2 else 0
        m.box('paint_grey', (w - .026, .024, (h - .07) / 4 - .014), (0, -d / 2 + .012 - out, z), rot(x=0), bevel=.007, segs=2)
        if out:
            for s in (-1, 1):
                m.box('steel_dark', (.01, out + .05, .2), (s * (w / 2 - .03), -d / 2 - out / 2 + .03, z - .02), bevel=.002)
            for k in range(9):
                m.box('cardboard' if k % 3 else 'paper', (w - .09, .004, .21 + .02 * (k % 2)), (0, -d / 2 - out + .035 + k * .014, z - .01), rot(x=-6 + k), bevel=.001)
        # Handle: a cupped pull, and a label in a frame.
        m.box('steel', (.13, .022, .014), (0, -d / 2 - out - .018, z + .03), bevel=.004, segs=2)
        for s in (-1, 1):
            m.box('steel', (.012, .024, .02), (s * .06, -d / 2 - out - .008, z + .028), bevel=.003)
        m.box('steel', (.085, .006, .044), (0, -d / 2 - out - .002, z + .085), bevel=.002)
        m.box('paper', (.07, .006, .03), (0, -d / 2 - out - .004, z + .085), bevel=0)
    m.cyl('steel', .011, .01, (w / 2 - .05, -d / 2 - .002, h - .045), rot(x=90), sides=16)


@prop
def desk(m):
    """Steel pedestal desk with a laminate top. 160 x 76."""
    m.box('walnut', (1.6, .76, .032), (0, 0, .735), bevel=.005)
    m.box('rubber', (1.604, .764, .012), (0, 0, .735), bevel=.004)
    m.box('paint_grey', (1.48, .02, .42), (0, .3, .5), bevel=.004)
    for s in (-1, 1):
        x = s * .58
        m.box('paint_grey', (.4, .66, .62), (x, .01, .4), bevel=.01, segs=2)
        m.box('paint_dark', (.36, .6, .09), (x, .02, .05), bevel=.004)
        for i, (z, h) in enumerate(((.61, .15), (.45, .15), (.23, .27))):
            m.box('paint_grey', (.37, .02, h - .012), (x, -.33, z), bevel=.006, segs=2)
            m.box('steel', (.12, .018, .012), (x, -.352, z + .02), bevel=.004)


# ---- things that sit on desks
def crt(m, loc=(0, 0, 0), r=None, rows=None, case='plastic', text=True):
    """A fat old terminal, 40 cm wide, facing -Y, standing on the origin."""
    with m.at(loc, r):
        m.cyl(case, .13, .022, (0, .02, .011), sides=20, bevel=.004)
        m.cyl('plastic_dark', .07, .035, (0, .02, .035), sides=14, bevel=0)
        with m.at((0, 0, .05), rot(x=-4)):
            frame(m, case, .41, .36, .036, .05, (0, -.12, .18), lip=.018, bb=.066, bevel=.005)
            loft(m, case, [[(x, y, z + .18) for x, z in rrect(w, h, 0)] for w, h, y in ((.395, .345, -.13), (.385, .335, .02), (.27, .25, .15), (.24, .22, .235))], bevel=.008)
            quads(m, 'plastic_dark', [(0, i * .013 - .05, .17, .005) for i in range(9)], (0, -.045, .3495), rot(x=-90))
            # The tube, bulging a little.
            nx, nz, w, h = 6, 4, .345, .265
            vs = [(w * (i / nx - .5), -.143 - .016 * (1 - (2 * i / nx - 1) ** 2) * (1 - (2 * j / nz - 1) ** 2), .195 + h * (j / nz - .5)) for j in range(nz + 1) for i in range(nx + 1)]
            m.add('glow_cyan', vs, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], smooth=True, emit=.25)
            if text:
                for i, s in enumerate(rows or ('CLAIM 0000001', 'LOSS  11:58 PM', 'EXTENT  TOTAL', 'STATUS   PAID')):
                    m.text('glow_cyan', s, .0125, (-.135, -.1615, .272 - i * .031), depth=0, align='LEFT', font='DejaVuSansMono.woff2', emit=1.2)
                quads(m, 'glow_cyan', [(-.127, .135, .012, .018)], (0, -.1615, 0), emit=1.2)
            else:
                quads(m, 'glow_cyan', [(-.13 + q / 2, .275 - i * .024, q, .009) for i, q in enumerate((.12, .2, .16, .07, .21, .1))], (0, -.1615, 0), emit=1.1)
            m.box('glow_green', (.014, .006, .007), (.165, -.171, .031), bevel=0)
            for i in range(3):
                m.cyl('plastic_dark', .008, .012, (.06 + i * .028, -.174, .031), FRONT, sides=8, bevel=0)
            m.box('plastic_dark', (.075, .004, .018), (-.14, -.171, .031), bevel=0)


def keyboard(m, loc=(0, 0, 0), r=None, case='plastic'):
    with m.at(loc, r):
        m.prism(case, [(-.085, 0), (.085, 0), (.085, .034), (.078, .038), (-.085, .016)], .45, (.225, 0, 0), rot(z=90), bevel=.003)
        a, b = [], []
        for i in range(5):
            y = -.058 + i * .0245
            for k in range(14):
                x = -.2 + k * .0215 + (i % 2) * .004
                if i == 0 and 3 < k < 10:
                    continue
                (b if k in (0, 13) or i == 4 and k % 5 == 0 else a).append((x, y))
            for k in range(4):
                (b if k == 3 else a).append((.127 + k * .0215, y))
        with m.at((0, 0, .0275), rot(x=7.6)):
            keys(m, 'plastic', a + [(-.06, -.058, .125)], (.019, .021), .011)
            keys(m, 'plastic_grey', b, (.019, .021), .011)


def phone(m, loc=(0, 0, 0), r=None, hero=False):
    """The company phone. Handset on the left, twelve keys and a column of lines."""
    with m.at(loc, r):
        bv = .008 if hero else .005
        m.prism('plastic_dark', [(-.125, .004), (.125, .004), (.125, .075), (.105, .088), (.04, .088), (-.125, .034)], .25, (.125, 0, 0), rot(z=90), bevel=bv, segs=2 if hero else 1)
        m.box('rubber', (.23, .23, .008), (0, 0, .004), bevel=0)
        with m.at((0, -.125, .034), rot(x=18.1)):
            m.box('steel_dark', (.092, .122, .004), (.018, .087, .001), bevel=.0015)
            keys(m, 'plastic', [(-.012 + i * .03, .044 + j * .029) for i in range(3) for j in range(4)], (.023, .021), .010, (0, 0, .003))
            m.box('paper', (.075, .02, .003), (.018, .160, .001), bevel=0)
            for i in range(5):
                m.box('glow_red' if i == 3 else 'plastic', (.022, .013, .008), (.096, .035 + i * .024, .003), bevel=.0015 if hero else 0, emit=1)
            if hero:
                for i in range(3):
                    for j in range(4):
                        m.text('plastic_dark', '#0*987654321'[j * 3 + 2 - i], .009, (-.012 + i * .03, .044 + j * .029, .0134), rot(x=-90), depth=0)
                m.text('plastic_dark', 'BRANCH 17', .0075, (.018, .160, .0032), rot(x=-90), depth=0)
        for y in (-.075, .07):        # the cradle
            for s in (-1, 1):
                m.box('plastic_dark', (.012, .035, .03), (-.077 + s * .034, y, .074 if y > 0 else .058), bevel=.003)
        ctx = m.part('handset', pivot=m.xf @ V((-.077, 0, .1))) if hero else m.at()
        with ctx:
            with m.at((-.077, 0, .082), rot(x=5)):
                n = 9 if hero else 5
                rings = []
                for i in range(n):
                    t = i / (n - 1) * 2 - 1
                    rings.append([(x, t * .108, z + .040 - .020 * abs(t) ** 3) for x, z in rrect(.044 + .008 * abs(t), .030 - .004 * (1 - abs(t)), .010, 2 if hero else 1)])
                loft(m, 'plastic_dark', rings, smooth=hero, bevel=.002 if not hero else 0)
                for s in (-1, 1):
                    m.cyl('plastic_dark', .031, .038, (0, s * .089, .008), rot(x=s * 8), sides=18 if hero else 10, bevel=.005 if hero else 0, rad2=.027)
                    if hero:
                        m.cyl('steel_dark', .021, .004, (0, s * .087, -.012), rot(x=s * 8), sides=14, bevel=0)
        # The cord: a real coil on the hero, a wavy line on the rest.
        P0 = [V((-.077, -.12, .03)), V((-.11, -.165, .012)), V((-.02, -.175, .010)), V((.09, -.16, .010)), V((.135, -.09, .012)), V((.124, -.03, .025))]
        if hero:
            m.tube('rubber', [P0[0] + V((0, .03, .045)), P0[0], P0[0].lerp(P0[1], .6)], .0035, sides=6)
            pts, turns = [], 26
            for i in range(turns * 7 + 1):
                t = i / (turns * 7) * 3.98 + 1 * .5
                k = min(int(t), 4)
                p = P0[k].lerp(P0[k + 1], t - k)
                d = (P0[k + 1] - P0[k]).normalized()
                s = d.cross(V((0, 0, 1))).normalized()
                a = i / 7 * 2 * math.pi
                pts.append(p + s * math.cos(a) * .006 + V((0, 0, .008 + math.sin(a) * .006)))
            m.tube('rubber', pts, .0022, sides=5, smooth_path=False)
        else:
            m.tube('plastic_dark', P0, .005, sides=5, res=3)


def lamp(m, loc=(0, 0, 0), r=None, hero=False, lit=.6, shade='paint_dark'):
    """Sprung desk lamp reaching towards -Y."""
    with m.at(loc, r):
        sd = 24 if hero else 12
        m.lathe('steel_dark', [(.088, 0), (.088, .014), (.080, .024), (.03, .030), (.022, .040), (.0, .040)], sides=sd, caps=False)
        a, b, c = V((0, .01, .04)), V((0, .15, .27)), V((0, -.07, .42))
        for p, q in ((a, b), (b, c)):
            for s in (-1, 1):
                m.tube('steel', [p + V((s * .014, 0, 0)), q + V((s * .014, 0, 0))], .0042, sides=6)
            if hero:
                d = (q - p)
                pts = []
                for i in range(10 * 6 + 1):
                    f = .10 + .36 * i / 60
                    w = i / 6 * 2 * math.pi
                    pts.append(p + d * f + V((math.cos(w) * .008, math.sin(w) * .006, 0)))
                m.tube('steel', pts, .0014, sides=3, smooth_path=False)
        for p in (a, b, c):
            m.cyl('brass_dark', .013, .042, p, RIGHT, sides=12 if hero else 8, bevel=.002 if hero else 0)
        if hero:
            m.tube('rubber', [(0, .07, .02), (0, .13, .008), (.08, .2, .005), (.19, .19, .005)], .0035, sides=6, res=5)
            m.tube('rubber', [a, a.lerp(b, .5) + V((.0, .025, 0)), b, b.lerp(c, .5) + V((0, 0, -.03)), c], .0028, sides=5, res=4)
            m.cyl('plastic_red', .010, .008, (.045, -.03, .030), sides=10, bevel=.002)
        with m.at(c, rot(x=-28)):
            m.lathe(shade, [(.012, -.018), (.030, -.045), (.066, -.115), (.070, -.118), (.071, -.116), (.036, -.030), (.030, .012), (.018, .022), (0, .022)], sides=sd, caps=False)
            m.ball('lamp_white', .024, (0, 0, -.078), seg=10 if hero else 8, rings=5, emit=lit)
            m.cyl('steel_dark', .014, .05, (0, 0, -.04), sides=8, bevel=0)


def mug(m, loc=(0, 0, 0), yaw=0, mat='plastic', full=True, r=None):
    with m.at(loc, r if r is not None else rot(z=yaw)):
        m.lathe(mat, [(.034, 0), (.040, .006), (.040, .092), (.038, .095), (.036, .092), (.035, .012), (0, .010)], sides=14, caps=False)
        m.ring(mat, .026, .0055, (.044, 0, .048), rot(x=90), sides=8, seg=5, arc=360)
        if full:
            m.cyl('char_cold', .0355, .002, (0, 0, .074), sides=14, bevel=0)


def tray(m, loc=(0, 0, 0), r=None, tiers=2, mat='plastic_dark'):
    with m.at(loc, r):
        for i in range(tiers):
            z = i * .078
            m.box(mat, (.27, .35, .006), (0, 0, z + .009), bevel=0)
            for s in (-1, 1):
                m.prism(mat, [(-.175, 0), (.175, 0), (.175, .055), (-.10, .055), (-.175, .02)], .006, (s * .135 + .003, 0, z + .006), rot(z=90), bevel=0)
            m.box(mat, (.27, .006, .05), (0, .172, z + .033), bevel=0)
            ream(m, .215, .30, (.034, .052, .03)[i % 3], (m.rng.uniform(-.01, .01), -.012, z + .012), rot(z=m.rng.uniform(-3, 3)))
            for s in (-1, 1):
                if i < tiers - 1:
                    for y in (-.1, .16):
                        m.box('steel', (.006, .006, .08), (s * .132, y, z + .05), bevel=0)


def stapler(m, loc=(0, 0, 0), yaw=0, mat='plastic_red'):
    with m.at(loc, rot(z=yaw)):
        m.box('plastic_dark', (.034, .16, .010), (0, 0, .005), bevel=.003)
        m.box('steel', (.020, .14, .010), (0, .005, .030), rot(x=-5), bevel=0)
        cushion(m, mat, (.036, .15, .030), (0, .004, .047), rot(x=-6), n=(2, 4, 2), p=5)
        m.box('steel_dark', (.028, .03, .03), (0, .062, .024), bevel=0)


def form(m, loc=(0, 0, 0), yaw=0, words='', size=(.21, .297), stamp='', ink='plastic_dark', r=None, n=11):
    """A printed form lying flat: heading, ruled lines, perhaps a red stamp."""
    w, h = size
    with m.at(loc, r if r is not None else rot(z=yaw)):
        m.sheet('paper', w, h, res=(1, 1), thick=.001)
        up = rot(x=-90)
        if words:
            m.text(ink, words, h * .036, (-w * .42, h * .42, .0008), up, depth=0, align='LEFT')
        top = .36 if not stamp else .37
        low = -.40 if not stamp else -.05
        lines(m, w * .84, h * (top - low), n if not stamp else n * 2 // 3, (0, h * (top + low) / 2, .0008), up, mat=ink)
        if stamp:
            with m.at((w * .04, -h * .25, .0010), rot(z=11) @ up):
                m.text('plastic_red', stamp, h * .085, depth=0, spacing=1.05)
                quads(m, 'plastic_red', [(0, h * .075, w * .74, h * .012), (0, -h * .075, w * .74, h * .012), (-w * .37, 0, h * .012, h * .16), (w * .37, 0, h * .012, h * .16)])


@prop
def desk_clutter_a(m):
    crt(m, (-.18, .10, 0), rot(z=6))
    keyboard(m, (-.16, -.205, 0), rot(z=2))
    phone(m, (.52, .08, 0), rot(z=-14))
    mug(m, (.16, -.14, 0), 30)
    pile(m, .22, .30, .12, (-.56, .10, 0), rot(z=8), step=.035)
    form(m, (.32, -.16, .001), -12, 'NOTICE OF LOSS')
    m.tube('steel', [(.27, -.2, .006), (.38, -.11, .006)], .004, sides=6)
    return {'views': [{'eye': (.5, -1.5, 1.0), 'aim': (0, 0, .15), 'lens': 45}]}


@prop
def desk_clutter_b(m):
    lamp(m, (-.55, .12, 0), rot(z=-35))
    tray(m, (.48, .08, 0), rot(z=-5), tiers=3)
    pile(m, .22, .30, .20, (.14, .12, 0), rot(z=-6), step=.04)
    pile(m, .23, .31, .07, (-.16, .10, 0), rot(z=5), step=.03)
    form(m, (-.12, -.15, .001), 6, 'STATEMENT', stamp='DENIED')
    form(m, (-.27, -.12, .003), -16)
    stapler(m, (.12, -.17, 0), 70)
    mug(m, (.34, -.21, 0), -50)
    m.tube('plastic_red', [(-.05, -.24, .008), (.04, -.12, .008)], .004, sides=6)
    return {'views': [{'eye': (.5, -1.5, 1.0), 'aim': (0, 0, .15), 'lens': 45}]}


@prop
def desk_clutter_c(m):
    crt(m, (.40, .10, 0), rot(z=-24), text=False)
    keyboard(m, (.22, -.17, 0), rot(z=-14))
    phone(m, (-.18, .12, 0), rot(z=10))
    pile(m, .23, .31, .34, (-.54, .10, 0), rot(z=4), step=.05, lean=.05, mess=.022)
    mug(m, (-.40, -.17, .040), r=rot(z=30) @ rot(x=90), full=False)
    m.cyl('char_cold', .065, .001, (-.35, -.245, .001), sides=12, bevel=0)
    form(m, (-.18, -.18, .001), 9, 'FORM 14(B)')
    # Name plate.
    m.prism('walnut', [(-.03, 0), (.03, 0), (.008, .055), (-.008, .055)], .22, (-.02 + .11, -.02, 0), rot(z=90), bevel=0)
    return {'views': [{'eye': (.5, -1.5, 1.0), 'aim': (0, 0, .15), 'lens': 45}]}


@prop
def desk_phone(m):
    phone(m, hero=True)
    return {'views': [{}, {'eye': (0, -.42, .42), 'aim': (0, -.01, .04)}]}


@prop
def desk_lamp(m):
    lamp(m, hero=True, lit=.8)


@prop
def crt_monitor(m):
    crt(m)
    quads(m, 'plastic_dark', [(0, i * .02, .15, .008) for i in range(5)], (0, .2365, .20), rot(z=180))
    m.tube('rubber', [(.05, .22, .14), (.06, .30, .10), (.12, .31, .006), (.22, .25, .006)], .005, sides=6, res=4)
    return {'views': [{}, {'eye': (.8, 1.0, .7)}]}


# ---- seats
@prop
def office_chair(m):
    for i in range(5):
        with m.at((0, 0, 0), rot(z=i * 72 + 18)):
            m.box('plastic_dark', (.29, .044, .034), (.16, 0, .098), rot(y=7), bevel=.009, taper=(1, .7))
            castor(m, (.295, 0, 0), .028, yaw=m.rng.uniform(0, 360), mat='plastic_dark', fork='plastic_dark')
    m.cyl('plastic_dark', .052, .075, (0, 0, .11), sides=14, bevel=.006, rad2=.04)
    m.cyl('plastic_dark', .034, .13, (0, 0, .2), sides=12, bevel=0, rad2=.03)
    m.cyl('steel', .021, .14, (0, 0, .31), sides=12, bevel=0)
    m.box('steel_dark', (.17, .30, .045), (0, .03, .385), bevel=.008)
    m.tube('steel_dark', [(.07, -.04, .385), (.19, -.05, .385), (.255, -.05, .372)], .006, sides=6, res=3)
    m.box('plastic_dark', (.03, .05, .012), (.265, -.05, .371), bevel=.004)

    def seat(c):
        f = max(0, (-c.y - .10) / .15)
        return (c.x, c.y, c.z - .035 * f * f - .012 * (1 - (c.x / .25) ** 2) * (1 - f))
    cushion(m, 'plastic_dark', (.47, .47, .05), (0, 0, .425), n=(5, 5, 2), p=6, warp=seat)
    cushion(m, 'leather', (.51, .50, .085), (0, 0, .475), n=(8, 8, 3), p=7, puff=.012, warp=seat)
    m.tube('steel_dark', [(0, .14, .385), (0, .27, .385), (0, .318, .46), (0, .312, .66)], .024, sides=8, res=4)

    def back(c):
        return (c.x, c.y - .10 * (abs(c.x) / .25) ** 2.2, c.z)
    with m.at((0, .255, .56), rot(x=-9)):
        cushion(m, 'plastic_dark', (.45, .035, .58), (0, .035, .27), n=(6, 2, 6), p=7, warp=back)
        for z, h, w in ((.12, .235, .47), (.355, .225, .45)):
            cushion(m, 'leather', (w, .075, h), (0, 0, z), n=(8, 2, 5), p=6, puff=0, warp=lambda c: back(V((c.x, c.y - .014 * (1 - (c.x / .24) ** 2) * (1 - (c.z / .12) ** 2) * (c.y < 0), c.z))))
        cushion(m, 'leather', (.34, .07, .12), (0, -.006, .535), n=(6, 2, 3), p=5, warp=back)
    for s in (-1, 1):
        m.tube('steel_dark', [(s * .12, .06, .40), (s * .27, .06, .402), (s * .30, .06, .45), (s * .30, .05, .655)], .014, sides=8, res=3)
        cushion(m, 'plastic_dark', (.065, .27, .038), (s * .30, .0, .672), n=(2, 5, 2), p=5)
    return {'views': [{}, {'eye': (1.3, 1.6, 1.3)}]}


def lounge(m, seats, width):
    """Sofa or armchair: leather boxes on a steel sled."""
    R = m.rng
    arm, d = .19, .90
    inner = width - arm * 2
    w = inner / seats
    for s in (-1, 1):
        x = s * (width / 2 - .10)
        m.tube('chrome', [(x, -d / 2 + .07, .17), (x, -d / 2 + .07, .02), (x, d / 2 - .07, .02), (x, d / 2 - .07, .17)], .016, sides=8, smooth_path=False)
    m.box('leather', (width - .04, d - .06, .16), (0, 0, .24), bevel=.02, segs=2)
    m.box('steel_dark', (width - .1, d - .1, .02), (0, 0, .155), bevel=0)
    for s in (-1, 1):
        cushion(m, 'leather', (arm, d, .42), (s * (width / 2 - arm / 2), 0, .41), n=(4, 8, 5), p=11, puff=.012)
        m.tube('leather', [(s * (width / 2 - arm / 2) + a, -d / 2 - .004, z) for a, z in rrect(arm - .05, .345, .02, 1, (0, .41))] + [(s * (width / 2 - arm / 2) - arm / 2 + .045, -d / 2 - .004, .41 - .1725)], .005, sides=4, smooth_path=False)
    cushion(m, 'leather', (inner + .02, .20, .56), (0, d / 2 - .11, .52), rot(x=-6), n=(4 * seats, 2, 4), p=12)
    for i in range(seats):
        x = (i - (seats - 1) / 2) * w
        sag = .02 + .025 * R.random()
        cushion(m, 'leather', (w - .012, .67, .17), (x, -.12, .405), rot(z=R.uniform(-.8, .8)), n=(6, 6, 3), p=8, puff=.028,
                warp=lambda c, sag=sag: (c.x, c.y, c.z - (sag * math.exp(-((c.x * 5) ** 2 + (c.y * 5) ** 2)) if c.z > 0 else 0) + .004 * noise.noise(V((c.x * 11, c.y * 11, x)))))
        cushion(m, 'leather', (w - .02, .17, .42), (x, .20, .68), rot(x=-13 - R.uniform(0, 3), z=R.uniform(-1, 1)), n=(6, 3, 6), p=6,
                warp=lambda c: (c.x, c.y - (.03 * (1 - (c.x * 2 / w) ** 2) * (1 - (c.z / .21) ** 2) if c.y < 0 else 0) + .004 * noise.noise(V((c.x * 11, x, c.z * 11))), c.z))
        for k in range(2):
            m.ball('leather', .012, (x + (k - .5) * w * .42, .083, .70), seg=8, rings=4, scale=(1, .6, 1))


def split(m, loc, r, size=.12, n=5):
    """A burst seam with paper coming out of it."""
    with m.at(loc, r):
        m.prism('void', [(-size * .6, 0), (-.1 * size, -.10 * size), (size * .6, .02 * size), (.05 * size, .13 * size)], .004, (0, -.001, 0), bevel=0)
        for i in range(n):
            m.sheet('paper', size * .55, size * .5, ((i / (n - 1) - .5) * size * .7, -size * .13, m.rng.uniform(-.01, .03)), rot(x=90 + m.rng.uniform(-60, 30), y=m.rng.uniform(-40, 40), z=m.rng.uniform(-40, 40)), curl=.02, crumple=.05, res=(3, 3))


@prop
def sofa(m):
    lounge(m, 3, 2.10)
    split(m, (.42, -.462, .40), rot(y=5), .14)
    m.sheet('paper', .21, .297, (-.45, -.18, .515), rot(z=33), curl=.012, res=(3, 4))
    return {'views': [{'lens': 60}, {'eye': (-1.6, -1.6, 1.5), 'aim': (-.3, 0, .4)}]}


@prop
def armchair(m):
    lounge(m, 1, .94)
    split(m, (.10, -.462, .41), rot(y=-6), .13)


@prop
def coffee_table(m):
    m.box('walnut', (1.15, .6, .035), (0, 0, .4125), bevel=.005, segs=2)
    m.box('walnut', (1.0, .46, .02), (0, 0, .17), bevel=.004)
    for s in (-1, 1):
        for t in (-1, 1):
            m.box('chrome', (.028, .028, .40), (s * .52, t * .25, .20), bevel=.003)
        m.box('chrome', (.026, .48, .026), (s * .52, 0, .17), bevel=.003)
        m.box('chrome', (.026, .48, .026), (s * .52, 0, .382), bevel=.003)
        m.box('chrome', (1.02, .026, .026), (0, s * .25, .382), bevel=.003)
    # Company magazines, an ashtray nobody admits to.
    for i, (x, y, a) in enumerate(((-.24, .03, 12), (-.22, .02, -9), (-.25, .04, 3))):
        ream(m, .21, .28, .008, (x, y, .431 + i * .0095), rot(z=a), top=('paper', 'plastic_red')[i == 2])
    with m.at((-.25, .04, .4605), rot(z=3) @ rot(x=-90)):
        m.text('paper', 'MUTUAL', .032, (0, -.0012, .10), depth=0)
        mark(m, .10, (0, .0002, -.01), mat='paper', sq=None, depth=.001)
    m.lathe('glass_dirty', [(.05, 0), (.075, .035), (.070, .038), (.045, .010), (0, .008)], (.18, -.06, .431), sides=12, caps=False)
    for i in range(3):
        m.tube('paper', [(.17 + i * .02, -.06, .442), (.20 + i * .012, -.03 - i * .02, .447)], .004, sides=5)
    form(m, (.36, .08, .4315), 24, 'WHILE YOU WAIT')
    ream(m, .22, .30, .05, (.2, 0, .18), rot(z=9))


# ---- machines that stand about
@prop
def water_cooler(m):
    W, D = .33, .34
    m.box('plastic', (W, D, .58), (0, 0, .33), bevel=.014, segs=2)
    m.box('plastic_dark', (W - .03, D - .03, .05), (0, 0, .025), bevel=0)
    m.box('plastic', (W, .13, .28), (0, .105, .75), bevel=0)
    for s in (-1, 1):
        m.box('plastic', (.022, D - .03, .28), (s * (W / 2 - .011), .01, .75), bevel=.003)
    m.box('plastic_dark', (W - .05, .004, .27), (0, .038, .75), bevel=0)
    m.box('plastic', (W, D, .13), (0, 0, .945), bevel=.014, segs=2)
    m.box('plastic_dark', (.27, .19, .022), (0, -.075, .628), bevel=.004)
    quads(m, 'steel', [(0, i * .02 - .07, .23, .009) for i in range(8)], (0, -.075, .6395), rot(x=-90))
    for s, c in ((-1, 'plastic_red'), (1, 'paint_blue')):
        m.cyl('steel', .013, .06, (s * .06, -.10, .862), sides=10, bevel=.002)
        m.box(c, (.03, .05, .014), (s * .06, -.128, .875), rot(x=-14), bevel=.004)
        m.box(c, (.02, .004, .02), (s * .06, -.171, .945), bevel=0)
    quads(m, 'plastic_dark', [(0, i * .022, .2, .009) for i in range(6)], (0, -.1712, .13))
    m.box('paper', (.10, .003, .07), (0, -.171, .48), bevel=0)
    m.text('plastic_red', 'NOT TODAY', .010, (0, -.1732, .495), depth=0)
    lines(m, .08, .03, 3, (0, -.1732, .47))
    # Bottle, two thirds full.
    m.cyl('plastic_dark', .075, .03, (0, 0, 1.018), sides=20, bevel=.006)
    prof = [(.045, 1.03), (.05, 1.06), (.12, 1.105), (.134, 1.13), (.134, 1.20), (.128, 1.207), (.128, 1.218), (.134, 1.225), (.134, 1.30), (.128, 1.307), (.128, 1.318), (.134, 1.325), (.134, 1.385), (.12, 1.41), (.0, 1.416)]
    m.lathe('glass', prof, sides=20, caps=False)
    m.lathe('glass_dirty', [(r * .95, z) for r, z in prof[:9]] + [(0, 1.30)], sides=20, caps=False)
    # Paper cups in a tube on the side, one on the floor.
    m.cyl('plastic_dark', .042, .30, (W / 2 + .046, -.02, .80), sides=14, bevel=0)
    m.box('steel', (.012, .05, .05), (W / 2 + .004, -.02, .86), bevel=0)
    for i in range(3):
        m.lathe('paper', [(.030, -.03), (.038, -.026), (.036, .03)], (W / 2 + .046, -.02, .640 - i * .016), sides=12, caps=False)
    m.lathe('paper', [(0, .004), (.023, .004), (.037, .085), (.039, .085), (.025, 0), (0, 0)], (.30, -.24, .036), rot(x=94, z=35), sides=12, caps=False)
    return {'views': [{}]}


@prop
def copier(m):
    m.box('plastic_dark', (.98, .62, .08), (0, .01, .06), bevel=.006)
    for x in (-.42, .42):
        for y in (-.24, .26):
            m.cyl('rubber', .03, .03, (x, y, .03), RIGHT, sides=10, bevel=0)
    m.box('plastic', (1.0, .66, .58), (0, 0, .39), bevel=.014, segs=2)
    m.box('plastic', (1.0, .30, .16), (0, .18, .76), bevel=.004)          # behind the exit slot
    m.box('plastic', (.30, .66, .16), (.35, 0, .76), bevel=.008)
    m.box('plastic_dark', (.70, .36, .004), (-.15, -.15, .682), bevel=0)
    m.box('plastic', (1.06, .68, .10), (0, 0, .89), bevel=.014, segs=2)
    # Paper drawers.
    for i, h in enumerate((.17, .17, .19)):
        z = .20 + i * .18
        w = .70
        m.box('plastic', (w, .03, h - .012), (-.13, -.338, z), bevel=.007, segs=2)
        m.box('plastic_dark', (.22, .006, .034), (-.13, -.354, z + .035), bevel=0)
        m.box('plastic', (.22, .014, .010), (-.13, -.358, z + .054), bevel=.003)
        m.box('paper', (.05, .003, .03), (-.44, -.354, z + .03), bevel=0)
        m.text('plastic_dark', 'A4 A3 A4'.split()[i], .014, (-.44, -.3562, z + .03), depth=0)
        quads(m, 'plastic_dark', [(.16, z, .012, .06)], (0, -.3536, 0))
    m.box('plastic', (.24, .03, .53), (.355, -.338, .39), bevel=.007, segs=2)   # toner door
    m.box('plastic_dark', (.02, .02, .12), (.26, -.352, .42), bevel=.004)
    m.box('hazard', (.09, .003, .045), (.40, -.354, .56), bevel=0)
    for s in (-1, 1):
        quads(m, 'plastic_dark', [(i * .022 - .12, 0, .010, .20) for i in range(12)], (s * .5005, .08, .30), rot(z=90 * s))
    # Exit tray with what it was asked for.
    m.box('plastic_dark', (.42, .34, .012), (-.68, -.12, .72), rot(y=16), bevel=.004)
    for s in (-1, 1):
        m.box('plastic_dark', (.40, .008, .035), (-.68, -.12 + s * .165, .73), rot(y=16), bevel=0)
    with m.at((-.66, -.12, .734), rot(y=16)):
        ream(m, .297, .21, .03)
        form(m, (0, 0, .032), 90 + 3, 'DETERMINATION', stamp='DENIED')
    m.sheet('paper', .297, .21, (-.40, -.12, .765), rot(y=-5), curl=.012, res=(3, 2))
    # Control desk.
    with m.at((.0, -.30, .945), rot(x=22)):
        m.box('plastic_dark', (.98, .17, .05), (0, -.02, -.012), bevel=.008)
        m.box('glow_green', (.15, .055, .003), (-.02, .0, .0145), bevel=0, emit=.10)
        m.text('glow_green', 'READY', .012, (-.082, .009, .0168), rot(x=-90), depth=0, align='LEFT', font='DejaVuSansMono.woff2', emit=1.4)
        m.text('glow_green', 'COPIES 9999', .012, (-.082, -.012, .0168), rot(x=-90), depth=0, align='LEFT', font='DejaVuSansMono.woff2', emit=1.4)
        keys(m, 'plastic', [(.12 + i * .028, -.045 + j * .025) for i in range(3) for j in range(4)], (.021, .017), .007, (0, 0, .013))
        keys(m, 'plastic', [(-.16 - i * .034, -.02) for i in range(7)], (.026, .016), .006, (0, 0, .013))
        quads(m, 'plastic', [(-.16 - i * .034, .008, .022, .004) for i in range(7)], (0, 0, .0135), rot(x=-90))
        m.cyl('glow_green', .023, .012, (.26, -.012, .018), sides=16, bevel=.003, emit=.7)
        m.cyl('plastic_red', .018, .012, (.32, -.012, .018), sides=14, bevel=.003)
    # Platen, seen when the lid is up.
    m.box('plastic_dark', (.60, .46, .006), (0, .06, .942), bevel=0)
    m.box('glass', (.52, .38, .003), (0, .06, .9475), bevel=0)
    m.box('lamp_cool', (.022, .37, .002), (-.17, .06, .9455), bevel=0, emit=.6)
    with m.part('lid', pivot=(0, .325, .95)):
        m.box('plastic', (.66, .54, .036), (0, .065, .970), bevel=.010, segs=2)
        m.box('paper', (.54, .42, .003), (0, .065, .9505), bevel=0)
        loft(m, 'plastic', [[(x, y, z) for x, z in ((-.42, .952), (-.06, .985), (-.06, 1.03), (-.12, 1.095), (-.36, 1.095), (-.42, 1.05))] for y in (-.19, .31)], bevel=.008)
        m.box('plastic_dark', (.012, .36, .012), (-.063, .06, 1.02), bevel=0)
        m.box('plastic', (.32, .34, .012), (.10, .06, 1.055), rot(y=-14), bevel=.004)
        for s in (-1, 1):
            m.box('plastic_dark', (.20, .008, .03), (.10, .06 + s * .12, 1.074), rot(y=-14), bevel=0)
        with m.at((.09, .06, 1.062), rot(y=-14)):
            ream(m, .29, .205, .018)
        m.box('plastic_dark', (.10, .02, .02), (.20, -.212, .975), bevel=.004)
        for x in (-.2, .22):
            m.box('plastic_dark', (.07, .05, .05), (x, .325, .955), bevel=.005)
    m.tube('rubber', [(.45, .33, .2), (.47, .39, .1), (.54, .42, .008), (.68, .38, .008)], .006, sides=6, res=4)
    return {'views': [{}, {'eye': (.25, -1.5, 1.75), 'aim': (0, -.05, .85)}]}


@prop
def vending_machine(m):
    W, D, H = .98, .82, 1.88
    m.box('paint_dark', (W, D - .20, H - .08), (0, .10, H / 2 + .04), bevel=.016, segs=2)
    for x, z, w, h in ((-W / 2 + .015, H / 2 + .04, .03, H - .09), (.315, H / 2 + .04, W - .63 + .0, H - .09), (-.155, .35, .62, .52), (-.155, 1.72, .62, .24)):
        m.box('paint_dark', (w, .17, h), (x, -D / 2 + .145, z), bevel=0)
    m.box('paint_black', (W - .08, D - .12, .08), (0, .02, .04), bevel=0)
    m.box('paint_dark', (W, .02, .10), (0, -D / 2 + .05, .06), bevel=0)
    frame(m, 'steel', W, H - .10, .035, .05, (0, -D / 2 + .06, H / 2 + .045), lip=.012, bevel=.005)
    y = -D / 2 + .035
    # Lit head panel.
    m.box('glow_white', (W - .09, .01, .20), (0, y, 1.70), bevel=0, emit=.3)
    m.text('plastic_dark', 'REFRESHMENT', .058, (0, y - .0062, 1.725), depth=0, spacing=1.1)
    m.text('plastic_red', 'THIRST IS A PRE-EXISTING CONDITION', .017, (0, y - .0062, 1.655), depth=0, spacing=1.05)
    # Window with shelves of tins.
    wx, ww, wz, wh = -.155, .60, 1.09, .98
    m.box('glow_white', (ww, .01, wh), (wx, y + .15, wz), bevel=0, emit=.22)
    for s in (-1, 1):
        m.box('paint_black', (.012, .16, wh), (wx + s * ww / 2, y + .075, wz), bevel=0)
    m.box('paint_black', (ww, .16, .012), (wx, y + .075, wz - wh / 2), bevel=0)
    m.box('paint_black', (ww, .16, .012), (wx, y + .075, wz + wh / 2), bevel=0)
    cols = ['plastic_red', 'steel', 'plastic', 'steel', 'plastic_red', 'plastic']
    for i in range(5):
        z = wz - wh / 2 + .015 + i * .193
        m.box('steel_dark', (ww - .02, .15, .010), (wx, y + .075, z), bevel=0)
        m.box('steel', (ww - .02, .006, .028), (wx, y + .002, z + .004), bevel=0)
        quads(m, 'paper', [(wx + (k - 2.5) * .095, z + .004, .035, .018) for k in range(6)], (0, y - .0014, 0))
        for k in range(6):
            if m.rng.random() < .28:
                continue
            c = (wx + (k - 2.5) * .095, y + .055, z + .070)
            m.lathe(cols[(k + i * 2) % 6], [(.028, -.062), (.033, -.056), (.033, .050), (.026, .060), (0, .058)], c, sides=10, caps=False)
    m.box('glass', (ww, .006, wh), (wx, y - .008, wz), bevel=0)
    frame(m, 'paint_black', ww + .05, wh + .05, .028, .022, (wx, y + .008, wz), bevel=.003)
    # Money side.
    x = .315
    m.box('paint_black', (.24, .025, 1.03), (x, y, wz), bevel=.006)
    m.box('glow_red', (.17, .004, .05), (x, y - .0145, 1.50), bevel=0, emit=.12)
    m.text('glow_red', 'EXACT LOSS ONLY', .0125, (x, y - .0172, 1.50), depth=0, font='DejaVuSansMono.woff2', emit=1.3)
    with m.at((x, y - .0125, 1.33), FRONT):
        keys(m, 'plastic', [((i - 1) * .045, (j - 1.5) * .045) for i in range(3) for j in range(4)], (.036, .036), .010)
    for j in range(4):
        for i in range(3):
            m.text('plastic_dark', '#0*987654321'[j * 3 + 2 - i], .016, (x + (i - 1) * .045, y - .0232, 1.33 + (j - 1.5) * .045), depth=0)
    m.box('steel', (.15, .02, .10), (x, y - .016, 1.14), bevel=.004)
    quads(m, 'void', [(x, 1.155, .085, .007), (x - .03, 1.115, .005, .032)], (0, y - .0265, 0))
    m.cyl('steel', .016, .022, (x + .035, y - .034, 1.115), FRONT, sides=12, bevel=.004)
    m.box('steel', (.11, .016, .10), (x, y - .014, .70), bevel=.004)
    m.box('void', (.075, .004, .06), (x, y - .022, .69), bevel=0)
    for z in (.90, .97, 1.03):
        quads(m, 'plastic', [(x, z, .14, .010)], (0, y - .0128, 0))
    # Delivery flap.
    frame(m, 'steel', .70, .24, .03, .03, (wx + .01, y + .012, .40), lip=.01, bevel=.004)
    m.box('paint_black', (.62, .012, .18), (wx + .01, y + .02, .40), rot(x=-9), bevel=.003)
    m.text('plastic', 'PUSH', .032, (wx + .01, y + .0095, .40), rot(x=-9), depth=0, spacing=1.3)
    m.vents('paint_black', .22, .16, 6, (x, y + .014, .40), dark='void')
    mark(m, .15, (x, y + .014, .24), depth=.006, sq='plastic')
    return {'views': [{}, {'eye': (.3, -1.7, 1.5), 'aim': (0, 0, 1.15)}]}


@prop
def coffee_station(m):
    W, D = 1.8, .60
    m.box('paint_dark', (W - .04, D - .08, .09), (0, .02, .045), bevel=0)
    m.box('walnut', (W, D - .02, .76), (0, .01, .47), bevel=.004)
    m.box('marble_black', (W + .03, D + .03, .04), (0, 0, .87), bevel=.006, segs=2, uvscale=2)
    m.box('marble_black', (W + .03, .02, .10), (0, D / 2 + .005, .94), bevel=.004, uvscale=2)
    for i in range(4):
        x = (i - 1.5) * W / 4
        if i != 1:
            m.box('paint_white', (W / 4 - .012, .02, .73), (x, -.289, .475), bevel=.005)
            m.box('steel', (.012, .02, .14), (x + (.17 if i % 2 == 0 else -.17), -.308, .72), bevel=.003)
        else:
            for z, h in ((.75, .17), (.47, .37), (.20, .16)):
                m.box('paint_white', (W / 4 - .012, .02, h - .012), (x, -.289, z), bevel=.005)
                m.box('steel', (.14, .02, .012), (x, -.308, z + h * .28), bevel=.003)
    # Percolator.
    with m.at((-.52, .06, .89)):
        m.box('plastic_dark', (.24, .30, .045), (0, 0, .0225), bevel=.006)
        m.box('steel', (.24, .11, .30), (0, .095, .19), bevel=.006)
        m.box('plastic_dark', (.25, .30, .10), (0, 0, .37), bevel=.010, segs=2)
        m.cyl('steel_dark', .07, .008, (0, -.055, .048), sides=16, bevel=0)
        prof = [(.055, 0), (.068, .02), (.070, .07), (.048, .125), (.050, .14)]
        m.lathe('char_cold', [(r * .93, z * .97) for r, z in prof[:3]] + [(0, .067)], (0, -.055, .053), sides=16)
        m.lathe('glass', prof, (0, -.055, .053), sides=16, caps=False)
        m.cyl('plastic_dark', .054, .022, (0, -.055, .198), sides=16, bevel=.004)
        m.tube('plastic_dark', [(0, -.105, .185), (0, -.155, .18), (0, -.165, .12), (0, -.125, .085)], .009, sides=6, res=3)
        m.box('glow_amber', (.012, .004, .012), (-.08, -.152, .385), bevel=0)
        m.box('plastic_red', (.022, .006, .014), (-.045, -.152, .385), bevel=0)
        m.box('plastic', (.10, .003, .025), (.05, -.1515, .385), bevel=0)
    # Microwave.
    with m.at((.42, .06, .89)):
        m.box('plastic', (.52, .36, .29), (0, .01, .155), bevel=.010, segs=2)
        frame(m, 'plastic', .37, .27, .035, .022, (-.065, -.168, .155), lip=.006, bevel=.003)
        m.box('void', (.31, .006, .21), (-.065, -.172, .155), bevel=0)
        m.box('plastic_dark', (.014, .024, .22), (.108, -.196, .155), bevel=.005)
        m.box('plastic_dark', (.105, .008, .25), (.198, -.171, .155), bevel=.002)
        m.box('glow_green', (.075, .003, .026), (.198, -.176, .25), bevel=0, emit=.1)
        m.text('glow_green', '11:58', .015, (.198, -.1782, .25), depth=0, font='DejaVuSansMono.woff2', emit=1.4)
        with m.at((.198, -.175, .15), FRONT):
            keys(m, 'plastic', [((i - 1) * .026, (j - 1.5) * .026) for i in range(3) for j in range(4)], (.021, .019), .005)
        m.box('plastic_red', (.075, .006, .026), (.198, -.178, .06), bevel=.002)
        for x in (-.2, .2):
            m.box('plastic_dark', (.04, .28, .012), (x, .01, .006), bevel=0)
    for i, (x, y, a) in enumerate(((-.20, .12, 40), (-.12, .04, 160), (-.26, .02, -80))):
        mug(m, (x, y, .89), a, full=i == 1)
    for i in range(6):
        m.lathe('paper', [(.027, 0), (.038, .085), (.040, .085), (.036, .070)][:2], (-.02, .15, .89 + i * .014), sides=12, caps=False)
    m.box('plastic_red', (.12, .08, .06), (-.80, .14, .92), bevel=.004)
    m.box('paper', (.10, .07, .012), (-.80, .14, .955), bevel=0)
    m.cyl('char_cold', .07, .0015, (-.33, -.16, .8915), sides=12, bevel=0)
    with m.at((-.18, D / 2 - .012, 1.02), rot(x=-9)):
        m.box('paper', (.297, .003, .21), (0, 0, 0), bevel=0)
        m.text('plastic_dark', 'MUGS ARE', .032, (0, -.0025, .035), depth=0)
        m.text('plastic_red', 'NOT INSURED', .032, (0, -.0025, -.03), depth=0)
    return {'views': [{}, {'eye': (-.2, -1.4, 1.7), 'aim': (-.05, 0, .95), 'lens': 40}]}


# ---- greenery, late
def leaf(m, mat, base, az, el, length, width, droop=1.6, fold=.35, n=5, roll=0, shape=.75):
    """One strap leaf. Starts at base at compass angle az and elevation el (degrees) and gives up as it goes."""
    p, a = V(base), math.radians(az)
    h = V((math.cos(a), math.sin(a), 0))
    s = V((-math.sin(a), math.cos(a), 0))
    e = math.radians(el)
    top, bot = [], []
    for i in range(n + 1):
        t = i / n
        d = h * math.cos(e) + V((0, 0, math.sin(e)))
        nr = d.cross(s) * -1
        sd = (s * math.cos(roll * t) + nr * math.sin(roll * t))
        w = width / 2 * max(math.sin(math.pi * min(t ** shape + .06, 1)) ** .8, .04)
        f = fold * (1 + 1.2 * t) * w
        nn = sd.cross(d) * -1
        top += [p + sd * w + nn * f, p, p - sd * w + nn * f]
        bot += [q - nn * .0014 for q in top[-3:]]
        p = p + d * length / n
        e -= droop / n * (.5 + t)
    vs = top + bot
    k, fs = len(top), []
    for i in range(n):
        for j in (0, 1):
            a = i * 3 + j
            for f in ((a, a + 1, a + 4), (a, a + 4, a + 3)):
                fs += [f, tuple(q + k for q in reversed(f))]
    m.add(mat, vs, fs, smooth=True)


@prop
def potted_plant(m):
    R = m.rng
    m.lathe('plastic', [(.150, .0), (.160, .01), (.185, .37), (.188, .39), (.180, .395), (.172, .385), (.168, .33)], sides=26, caps=False)
    m.cyl('char_cold', .170, .01, (0, 0, .335), sides=16, bevel=0)
    m.ring('plastic_red', .1755, .003, (0, 0, .25), sides=26, seg=4)
    for i, (x, y, hh, lx, ly) in enumerate(((-.03, .03, 1.12, -.10, .02), (.07, -.02, .78, .12, -.06), (-.05, -.07, .52, -.10, -.13))):
        top = V((x + lx, y + ly, .33 + hh * .85))
        pts = [V((x, y, .32)), V((x + lx * .2, y + ly * .2, .33 + hh * .3)), V((x + lx * .7, y + ly * .7, .33 + hh * .62)), top]
        m.tube('cardboard', pts, [.017, .014, .013, .011], sides=7, res=3)
        for k in range(4):
            q = pts[1].lerp(pts[2], k / 4)
            m.ring('cardboard', .0145, .003, q, sides=7, seg=4)
        n = (17, 14, 10)[i]
        for k in range(n):
            t = k / n
            dead = t < .55
            leaf(m, 'cardboard' if dead and R.random() < .85 else 'paint_green', top - V((0, 0, .13 * (1 - t))), k * 137.5 + R.uniform(-15, 15), (-25 if t < .3 else 25 + 55 * t) + R.uniform(-10, 10),
                 R.uniform(.30, .46) * (1 - .25 * t), .050 * R.uniform(.7, 1.1), droop=R.uniform(1.5, 2.6) * (1.25 - .6 * t), fold=.7 if dead else .3, roll=R.uniform(-1.2, 1.2) if dead else 0)
    for i in range(5):
        a = R.uniform(0, 360)
        q = R.uniform(.24, .42)
        leaf(m, 'cardboard', (math.cos(a) * q, math.sin(a) * q, .012), R.uniform(0, 360), 14, .30, .045, droop=.9, fold=.5, n=4, roll=.4)
    m.box('paper', (.06, .002, .10), (.09, -.10, .42), rot(z=20, x=-8), bevel=0)       # the care card
    return {'views': [{}, {'eye': (.5, -.9, 1.35), 'aim': (0, 0, .95)}]}


# ---- the front desk
def arc(R, a0, a1, n, cy=0):
    """Points along a curve that bulges towards -Y, travelling +X. Angles in degrees from the middle."""
    return [(R * math.sin(math.radians(a0 + (a1 - a0) * i / n)), cy - R * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


@prop
def reception_counter(m):
    R, A, cy = 3.2, 38.2, 2.52
    full = arc(R, -A, A, 20, cy)
    sweep(m, 'steel_dark', rect(-.14, 0, -.06, .11), full, bevel=0)
    sweep(m, 'paint_dark', rect(-.06, .08, 0, 1.06), full, bevel=0)
    N = 7
    for i in range(N):
        a0, a1 = -A + 2 * A * i / N + .13, -A + 2 * A * (i + 1) / N - .13
        sweep(m, 'paint_white', rect(0, .12, .028, .80), arc(R, a0, a1, 3, cy), bevel=.007, segs=2, sharp=40)
    sweep(m, 'paint_red', rect(0, .815, .034, .895), full, bevel=.004, sharp=40)
    sweep(m, 'steel', rect(0, .897, .026, .905), full, bevel=0)
    sweep(m, 'walnut', rect(0, .91, .028, 1.06), full, bevel=.004, sharp=40)
    sweep(m, 'lamp_white', rect(.05, 1.052, .085, 1.062), full, bevel=0, emit=.35)
    sweep(m, 'walnut', [(-.30, 1.062), (.125, 1.062), (.14, 1.075), (.14, 1.10), (.13, 1.112), (-.30, 1.112)], arc(R, -A - .5, A + .5, 20, cy), bevel=.003, sharp=40)
    sweep(m, 'steel', rect(.138, 1.078, .144, 1.096), arc(R, -A - .5, A + .5, 20, cy), bevel=0)
    # The working side.
    sweep(m, 'plastic_grey', rect(-.80, .715, -.05, .745), arc(R, -A + .4, A - .4, 14, cy), bevel=.005, sharp=40)
    sweep(m, 'walnut', rect(-.075, .745, -.06, 1.062), arc(R, -A + .4, A - .4, 14, cy), bevel=0)
    for a in (-A, A):
        with m.at((R * math.sin(math.radians(a)), cy - R * math.cos(math.radians(a)), 0), rot(z=a)):
            m.prism('walnut', [(-.028, 0), (.80, 0), (.80, .76), (.32, .76), (.30, 1.062), (-.028, 1.062)], .045, (.0225, 0, 0), rot(z=90), bevel=.005)
            m.box('steel_dark', (.052, .82, .05), (0, .385, .025), bevel=0)
    for a in (-22, 22):
        with m.at((R * math.sin(math.radians(a)), cy - R * math.cos(math.radians(a)), 0), rot(z=a + 180)):
            m.box('paint_grey', (.42, .56, .68), (0, -.44, .37), bevel=.008)
            for z, h in ((.61, .16), (.44, .16), (.21, .28)):
                m.box('paint_grey', (.39, .02, h - .012), (0, -.728, z), bevel=.005)
                m.box('steel', (.12, .018, .012), (0, -.747, z + .02), bevel=.003)
            m.box('paint_dark', (.38, .5, .05), (0, -.43, .025), bevel=0)
    # The mark on stand-offs, and the name.
    y = cy - R - .028
    mark(m, .50, (0, y - .014, .47), depth=.026, bevel=.004, sq='steel')
    for x, z in ((-.17, .55), (.17, .55), (-.136, .454), (.136, .454)):
        m.cyl('steel', .012, .02, (x, y - .006, z), FRONT, sides=8, bevel=0)
    for w, a in (('RED', -7.9), ('LEDGER', -.7), ('MUTUAL', 8.1)):
        with m.at((R * math.sin(math.radians(a)), cy - R * math.cos(math.radians(a)), .985), rot(z=a)):
            m.text('paint_white', w, .070, (0, -.036, 0), depth=.014, spacing=1.12)
    # On top: a bell, and what it is for.
    def on(a, out, z, turn=0):
        q = R + out
        return m.at((q * math.sin(math.radians(a)), cy - q * math.cos(math.radians(a)), z), rot(z=a + turn))
    with on(11, -.02, 1.112):
        m.cyl('steel_dark', .048, .012, (0, 0, .006), sides=16, bevel=.002)
        m.ball('brass', .042, (0, 0, .013), seg=16, rings=5, cut=(.5, 1))
        m.cyl('brass', .006, .02, (0, 0, .06), sides=8, bevel=.002)
    with on(16, -.03, 1.112, -8):
        m.prism('steel', [(-.03, 0), (.03, 0), (.004, .11), (-.004, .11)], .24, (.12, 0, 0), rot(z=90), bevel=0)
        with m.at((0, -.0185, .055), rot(x=-13.5)):
            m.box('paper', (.22, .002, .095), bevel=0)
            m.text('plastic_dark', 'PLEASE WAIT', .017, (0, -.0018, .018), depth=0)
            m.text('plastic_red', 'TO BE ADJUSTED', .017, (0, -.0018, -.018), depth=0)
    with on(-14, -.08, 1.112):
        ream(m, .22, .30, .035)
        form(m, (.02, 0, .037), 12, 'VISITOR')
    with on(-4, -.40, .745, 180):
        crt(m, text=False)
        keyboard(m, (0, -.30, 0))
    with on(8, -.42, .745, 195):
        phone(m)
    with on(-26, -.40, .745, 175):
        tray(m, tiers=2)
    with on(26, -.38, .745, 180):
        pile(m, .22, .30, .15, step=.04)
    return {'views': [{'lens': 60}, {'eye': (0.9, -2.7, 1.45), 'aim': (0, -.6, .7), 'lens': 45}, {'eye': (-1.2, 3.2, 2.1), 'aim': (0, 0, .7), 'lens': 45}]}


@prop
def queue_barrier(m):
    m.lathe('steel_dark', [(.165, 0), (.168, .008), (.165, .018), (.09, .034), (.04, .040), (.036, .055)], sides=28, caps=True)
    m.cyl('paint_black', .030, .86, (0, 0, .47), sides=16, bevel=0)
    m.box('paint_red', (.012, .004, .11), (0, -.0305, .62), bevel=0)
    m.cyl('plastic_dark', .038, .10, (0, 0, .945), sides=16, bevel=.006)
    m.cyl('steel', .0385, .008, (0, 0, .888), sides=16, bevel=0)
    for a in range(4):
        with m.at((0, 0, .945), rot(z=a * 90)):
            m.box('plastic_dark', (.012, .026, .066), (.040, 0, 0), bevel=.003)
    # Belt with a little weight in it, both sides drawn.
    n, vs = 8, []
    for sgn in (-1, 1):
        for i in range(n + 1):
            t = i / n
            x, z = .042 + t * 1.448, .945 - .045 * 4 * t * (1 - t) * .8
            for h in (-.024, .024):
                vs.append((x, sgn * .0012 + .012 * math.sin(t * math.pi) * (h > 0), z + h))
    fs = []
    for i in range(n):
        a = i * 2
        fs.append((a, a + 2, a + 3, a + 1))
        b = a + (n + 1) * 2
        fs.append((b + 1, b + 3, b + 2, b))
    m.add('cloth_red', vs, fs, smooth=True)
    m.box('plastic_dark', (.022, .016, .066), (1.482, 0, .945), bevel=.003)


# ---- cubicles
@prop
def cubicle_wall(m):
    W, H = 1.6, 1.45
    for s in (-1, 1):
        m.box('steel', (.045, .062, H - .02), (s * (W / 2 - .0225), 0, H / 2), bevel=.005)
        m.box('plastic_dark', (.05, .16, .016), (s * (W / 2 - .0225), 0, .008), bevel=.003)
    m.box('steel', (W, .066, .032), (0, 0, H - .016), bevel=.006)
    m.box('steel', (W - .09, .05, .018), (0, 0, .735), bevel=0)
    m.box('plastic_dark', (W - .09, .056, .11), (0, 0, .075), bevel=.004)
    for z, h in ((.4295, .585), (1.082, .672)):
        m.box('cloth_grey', (W - .096, .048, h), (0, 0, z), bevel=.007)


@prop
def cubicle_desk(m):
    top = [(-.8, -.8), (-.16, -.8), (-.16, -.10), (.10, .16), (.8, .16), (.8, .8), (-.8, .8)]
    loft(m, 'plastic_grey', [[(x, y, z) for x, y in top] for z in (.715, .745)], bevel=.004)
    m.box('paint_grey', (.03, .60, .70), (.775, .48, .357), bevel=.004)
    m.box('paint_grey', (.60, .03, .70), (-.48, -.775, .357), bevel=.004)
    m.box('paint_grey', (1.52, .02, .40), (0, .78, .51), bevel=0)
    m.box('paint_grey', (.02, 1.52, .40), (-.78, 0, .51), bevel=0)
    m.cyl('steel', .025, .71, (-.70, .70, .357), sides=10, bevel=0)
    with m.at((.50, .44, 0)):
        m.box('paint_grey', (.42, .52, .64), (0, .02, .37), bevel=.006)
        m.box('paint_dark', (.38, .48, .05), (0, .02, .025), bevel=0)
        for z, h in ((.60, .16), (.44, .16), (.21, .29)):
            m.box('paint_grey', (.39, .02, h - .012), (0, -.248, z), bevel=.005)
            m.box('steel', (.12, .018, .012), (0, -.266, z + .02), bevel=.003)
    crt(m, (-.40, .40, .745), rot(z=45), text=False)
    keyboard(m, (-.185, .185, .745), rot(z=43))
    phone(m, (.22, .55, .745), rot(z=8))
    tray(m, (.60, .55, .745), rot(z=-4), tiers=2)
    pile(m, .22, .30, .17, (-.62, -.12, .745), rot(z=-5), step=.045, lean=.02)
    form(m, (-.40, -.40, .746), 78, 'APPEAL', stamp='DENIED')
    mug(m, (-.27, -.18, .745), 30)
    m.tube('rubber', [(-.52, .52, .76), (-.62, .66, .75), (-.70, .74, .60), (-.60, .72, .05), (-.45, .70, .01)], .006, sides=5, res=3)
    return {'views': [{'eye': (2.1, -2.4, 2.1)}]}


# ---- the post room
@prop
def pigeonholes(m):
    R = m.rng
    W, D0, D1, z0, z1 = 2.0, .46, .32, .92, 2.10
    m.box('paint_dark', (W - .06, D0 - .06, .08), (0, -D0 / 2 + .03, .04), bevel=0)
    m.box('paint_grey', (W, D0, .76), (0, -D0 / 2, .46), bevel=.006)
    m.box('walnut', (W + .02, D0 + .06, .035), (0, -D0 / 2 - .03, .857), bevel=.005)
    for i in range(4):
        x = (i - 1.5) * W / 4
        m.box('paint_grey', (W / 4 - .014, .02, .72), (x, -D0 - .008, .46), bevel=.005)
        m.box('steel', (.012, .02, .12), (x + (.18 if i % 2 == 0 else -.18), -D0 - .026, .66), bevel=.003)
        quads(m, 'paint_dark', [(x, .24 + k * .022, .20, .008) for k in range(5)], (0, -D0 - .0185, 0))
    # Rack: ten across, six up.
    nx, nz = 10, 6
    m.box('walnut', (W, .015, z1 - .875), (0, -.0075, (z1 + .875) / 2), bevel=0)
    for s in (-1, 1):
        m.box('walnut', (.03, D1 + .02, z1 - .875), (s * (W / 2 - .015), -D1 / 2 - .01, (z1 + .875) / 2), bevel=.004)
    m.box('walnut', (W + .02, D1 + .05, .035), (0, -D1 / 2 - .02, z1), bevel=.005)
    cw, ch = (W - .06) / nx, (z1 - z0 - .02) / nz
    for i in range(1, nx):
        m.box('walnut', (.010, D1 - .02, z1 - z0), (-W / 2 + .03 + i * cw, -D1 / 2 - .01, (z0 + z1) / 2), bevel=0)
    for j in range(nz):
        z = z0 + j * ch
        m.box('walnut', (W - .06, D1 - .012, .012), (0, -D1 / 2 - .008, z), bevel=0)
        m.box('steel', (W - .06, .005, .026), (0, -D1 - .008, z), bevel=0)
        quads(m, 'paper', [(-W / 2 + .03 + (i + .5) * cw, z, .06, .015) for i in range(nx)], (0, -D1 - .0112, 0))
        for i in range(nx):
            x = -W / 2 + .03 + (i + .5) * cw
            kind = R.random()
            if kind < .42:
                h = (ch - .03) * R.choice((.2, .4, .6, .85, .92))
                ream(m, cw * .78, .22, h, (x + R.uniform(-.01, .01), -D1 + .11 - R.uniform(0, .05), z + .007), rot(z=R.uniform(-4, 4)), top='envelope')
                if R.random() < .6:
                    m.box('envelope', (cw * .80, .16, .005), (x, -D1 + .05, z + .012 + h), rot(z=R.uniform(-16, 16), x=R.uniform(-3, 8)), bevel=0)
            elif kind < .92:
                q, a = x - cw * .40, R.uniform(4, 14)
                end = x + cw * R.uniform(-.1, .36)
                while q < end:
                    t, hh = R.choice((.005, .005, .009, .018)), ch * R.uniform(.62, .80)
                    m.box('paper' if t < .006 and R.random() < .5 else 'envelope', (t, .20, hh), (q + t / 2, -D1 + .09 - R.uniform(0, .05), z + .008 + hh / 2), rot(y=-a + R.uniform(-3, 3)), bevel=0)
                    q += t + R.uniform(.002, .012)
    # Sorted, not yet put away.
    for x, h in ((-.62, .09), (.25, .05), (.48, .13)):
        ream(m, .24, .13, h, (x, -.40, .875), rot(z=R.uniform(-9, 9)), top='envelope')
    m.box('plastic_red', (.24, .006, .02), (.48, -.468, .94), rot(z=0), bevel=0)
    return {'views': [{}, {'eye': (.6, -1.4, 1.7), 'aim': (.3, 0, 1.4)}]}


def bundle(m, w, d, h, loc=(0, 0, 0), r=None, tie='plastic_red', bevel=.003, side='paper_stack', top='envelope'):
    """A tied block of post."""
    with m.at(loc, r):
        ream(m, w, d, h, bevel=bevel, side=side, top=top)
        t = .002
        for a, b, x in ((w, d, 0), (w, d, 1)):
            if x:
                m.box(tie, (.014, d + t * 2, h + t * 2), (0, 0, h / 2 + t / 2), bevel=0)
            else:
                m.box(tie, (w + t * 2, .014, h + t * 2), (0, 0, h / 2 + t / 2), bevel=0)


@prop
def mail_cart(m):
    R = m.rng
    W, D = .92, .56
    for x in (-1, 1):
        for y in (-1, 1):
            castor(m, (x * (W / 2 - .04), y * (D / 2 - .04), 0), .055, yaw=R.uniform(0, 360))
    for x in (-1, 1):
        t = 1.02 if x > 0 else .80
        m.tube('steel_dark', [(x * (W / 2 - .02), -D / 2 + .02, .14), (x * (W / 2 - .02), -D / 2 + .02, t - .06), (x * (W / 2 + (.05 if x > 0 else -.02)), -D / 2 + .02, t),
                              (x * (W / 2 + (.05 if x > 0 else -.02)), D / 2 - .02, t), (x * (W / 2 - .02), D / 2 - .02, t - .06), (x * (W / 2 - .02), D / 2 - .02, .14)], .014, sides=8, smooth_path=False)
        if x > 0:
            m.tube('plastic_red', [(W / 2 + .05, -.17, t), (W / 2 + .05, .17, t)], .019, sides=8)
    for z in (.17, .62):
        m.box('paint_dark', (W - .04, D - .02, .025), (0, 0, z), bevel=.006)
        for y in (-1, 1):
            m.box('paint_dark', (W - .04, .012, .06 if z < .5 else .10), (0, y * (D / 2 - .012), z + (.03 if z < .5 else .05)), bevel=.003)
    m.box('paint_dark', (.012, D - .03, .10), (-W / 2 + .025, 0, .67), bevel=0)
    m.box('steel', (.14, .004, .05), (0, -D / 2 + .004, .67), bevel=0)
    m.text('plastic_dark', 'BRANCH 17', .016, (0, -D / 2 + .0015, .67), depth=0)
    bundle(m, .30, .22, .20, (-.26, -.13, .183), rot(z=3))
    bundle(m, .30, .22, .15, (-.24, .13, .183), rot(z=-4))
    bundle(m, .32, .40, .24, (.18, 0, .183), rot(z=2))
    bundle(m, .26, .19, .13, (-.28, -.12, .633), rot(z=5))
    bundle(m, .26, .19, .10, (-.28, -.12, .766), rot(z=-6))
    m.box('cardboard', (.40, .42, .20), (.16, .02, .735), bevel=.004)
    m.box('void', (.37, .39, .003), (.16, .02, .8355), bevel=0)
    for i in range(16):
        m.box('envelope' if i % 3 else 'paper', (.006, .22 + R.uniform(-.03, .06), .19), (-.005 + i * .022, .02 + R.uniform(-.05, .05), .80 + R.uniform(-.02, .05)), rot(y=R.uniform(-9, 9), x=R.uniform(-5, 5)), bevel=0)
    for i in range(3):
        m.box('envelope', (.22, .11, .005), (-.28, .14, .64 + i * .007), rot(z=R.uniform(-30, 30)), bevel=0)


@prop
def mail_sack(m):
    R = m.rng
    prof = [(.0, 0), (.20, .0), (.27, .04), (.31, .14), (.315, .26), (.29, .38), (.235, .50), (.155, .60), (.118, .655), (.135, .70), (.175, .745), (.19, .77), (.17, .768), (.12, .70), (0, .67)]
    n, rings = 26, []
    for i, (r, z) in enumerate(prof):
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            fold = max(0, 1 - abs(z - .66) / .28)
            q = r * (1 + .13 * fold * math.cos(a * 9 + 1.3 * math.sin(a * 2)) + .07 * math.sin(a * 3 + z * 7) * (z > .05))
            sl = .10 * (z / .7) ** 2
            ring.append((q * math.cos(a) + sl, q * math.sin(a) * .92 + .03 * math.sin(z * 9), z * (1 + .03 * math.sin(a * 2))))
        rings.append(ring)
    loft(m, 'cloth_white', rings, caps=False, smooth=True)
    m.ring('cardboard', .134, .010, (.088, 0, .652), rot(y=-6), sides=18, seg=6)
    m.tube('cardboard', [(.09, -.14, .65), (.11, -.20, .61), (.10, -.285, .48), (.14, -.315, .40)], .008, sides=5, res=3)
    for i in range(9):
        a = R.uniform(0, 6.28)
        m.box('envelope' if i % 3 else 'paper', (.20, .006, .12), (.10 + math.cos(a) * .06, math.sin(a) * .06, .765 + R.uniform(-.02, .04)), rot(x=R.uniform(-25, 25), y=R.uniform(-70, 70), z=math.degrees(a)), bevel=0)
    with m.at((-.02, -.3015, .27), rot(z=-3, x=3)):
        mark(m, .19, (0, 0, -.02), mat='plastic_red', sq=None, depth=.004)
        m.text('plastic_dark', 'PROPERTY OF', .016, (0, .006, .085), depth=.003)
    for x, y, a in ((.38, -.20, 25), (.30, -.36, -40), (-.34, -.24, 70), (.43, -.02, 100)):
        m.box('envelope', (.22, .11, .004), (x, y, .004), rot(z=a), bevel=0)
        m.prism('envelope', [(-.108, .054), (0, -.010), (.108, .054)], .0014, (x, y, .0074), rot(z=a) @ rot(x=-90), bevel=0)
        m.cyl('plastic_red', .011, .003, (x, y, .0085), sides=8, bevel=0)


# ---- on the walls and ceiling
@prop
def tube_station(m):
    """Origin on the wall at floor level. The mouth is at 1.42 m and the pipe goes up through the ceiling to 4.4 m."""
    y = -.185
    m.box('walnut', (.54, .035, 1.02), (0, -.0175, 1.24), bevel=.008, segs=2)
    frame(m, 'brass', .54, 1.02, .022, .012, (0, -.034, 1.24), bevel=.003)
    # Pipe: glass between brass collars.
    m.lathe('brass', [(.112, 1.420), (.118, 1.424), (.112, 1.436), (.086, 1.475), (.080, 1.50), (.080, 1.60), (.076, 1.60), (.076, 1.48), (.104, 1.422)], (0, y, 0), sides=24, caps=False)
    for i in range(4):
        z0, z1 = 1.60 + i * .7, 2.30 + i * .7
        m.lathe('glass', [(.072, z0), (.072, z1)], (0, y, 0), sides=20, caps=False)
        m.lathe('brass', [(.074, z1 - .07), (.086, z1 - .065), (.086, z1 - .045), (.080, z1 - .04), (.080, z1 + .04), (.086, z1 + .045), (.086, z1 + .065), (.074, z1 + .07)], (0, y, 0), sides=24, caps=False)
        m.box('brass_dark', (.05, .11, .03), (0, -.05, z1), bevel=.004)
        m.box('brass_dark', (.10, .014, .11), (0, -.007, z1), bevel=.003)
        studs(m, 'brass', [(s * .034, -.014, z1 + t * .038) for s in (-1, 1) for t in (-1, 1)], .008, .006)
    # Catch: a half pipe with rails, a leather buffer at the bottom.
    m.lathe('brass_dark', [(.092, 1.0), (.092, 1.42)], (0, y, 0), rot(z=0), sides=14, arc=180, caps=False)
    m.lathe('brass_dark', [(.088, 1.42), (.088, 1.0)], (0, y, 0), rot(z=0), sides=14, arc=180, caps=False)
    for s in (-1, 1):
        m.box('brass', (.014, .016, .43), (s * .092, y - .002, 1.21), bevel=.004)
        m.box('brass_dark', (.03, .12, .03), (s * .075, -.085, 1.36), bevel=.003)
        m.box('brass_dark', (.03, .12, .03), (s * .075, -.085, 1.06), bevel=.003)
    m.cyl('brass', .108, .035, (0, y, .985), sides=24, bevel=.006)
    m.cyl('leather_red', .080, .030, (0, y, 1.016), sides=20, bevel=.010)
    m.cyl('brass_dark', .045, .06, (0, y, .94), sides=14, bevel=.004)
    # The open hatch door, hinged on the left.
    with m.at((-.106, y - .005, 1.21), rot(z=-128)):
        m.lathe('glass_dirty', [(.092, -.17), (.092, .17)], (.092, 0, 0), rot(z=180), sides=12, arc=180, caps=False)
        for z in (-.18, .18):
            m.ring('brass', .092, .007, (.092, 0, z), rot(z=180), sides=12, seg=6, arc=180)
        m.box('brass', (.014, .014, .37), (.184, 0, 0), bevel=.003)
        m.cyl('brass', .010, .40, sides=8, bevel=0)
    # Gauge, lamp and lever.
    with m.at((.19, -.035, 1.56)):
        m.cyl('brass', .058, .035, (0, -.0175, 0), FRONT, sides=24, bevel=.006)
        m.cyl('plastic', .047, .004, (0, -.0365, 0), FRONT, sides=20, bevel=0)
        for i in range(9):
            with m.at((0, -.0390, 0), rot(y=-120 + i * 30)):
                quads(m, 'plastic_dark' if i < 7 else 'plastic_red', [(0, .038, .003 if i < 7 else .006, .010)])
        with m.at((0, -.0405, 0), rot(y=95)):
            m.prism('plastic_red', [(-.003, -.010), (.003, -.010), (.0008, .036), (-.0008, .036)], .002, bevel=0)
    m.cyl('brass', .026, .02, (-.19, -.045, 1.56), FRONT, sides=16, bevel=.004)
    m.ball('glow_red', .019, (-.19, -.055, 1.56), FRONT, seg=12, rings=4, cut=(.5, 1))
    m.box('plastic', (.12, .004, .028), (-.19, -.036, 1.50), bevel=0)
    m.text('plastic_dark', 'ARRIVED', .013, (-.19, -.0385, 1.50), depth=0)
    m.box('brass_dark', (.05, .03, .13), (.20, -.045, 1.24), bevel=.005)
    m.tube('brass', [(.20, -.055, 1.21), (.20, -.13, 1.28)], .008, sides=8)
    m.ball('plastic_red', .019, (.20, -.138, 1.288), seg=12, rings=7)
    m.box('brass', (.17, .006, .045), (-.15, -.0385, .80), bevel=.002)
    m.text('plastic_dark', 'BRANCH 17', .017, (-.15, -.0425, .80), depth=.0012)
    # Air line down to the floor.
    m.tube('brass_dark', [(.0, y, .93), (.0, y, .86), (.0, -.10, .80), (.15, -.06, .70), (.18, -.05, .55), (.18, -.05, .06)], .020, sides=10, res=5)
    m.box('brass_dark', (.09, .10, .06), (.18, -.05, .03), bevel=.008)
    m.box('brass_dark', (.07, .05, .02), (.18, -.025, .40), bevel=.003)
    with m.part('canister', pivot=(0, y, 1.03)):
        m.cyl('paper', .040, .20, (0, y, 1.185), sides=14, bevel=0)
        m.lathe('paper', [(.040, 0), (.044, .19)], (.002, y, 1.09), sides=14, arc=300, caps=False)
        m.lathe('glass', [(.053, 1.075), (.053, 1.295)], (0, y, 0), sides=18, caps=False)
        for z0, d in ((1.031, 1), (1.340, -1)):
            m.lathe('brass', [(.030, 0), (.050, .006), (.057, .014), (.057, .044), (.050, .050), (.044, .052)] if d > 0 else [(.044, -.052), (.050, -.050), (.057, -.044), (.057, -.014), (.050, -.006), (.030, 0)], (0, y, z0), sides=20)
            m.cyl('leather_red', .066, .016, (0, y, z0 + d * .029), sides=20, bevel=.005)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            m.box('brass', (.006, .006, .23), (math.cos(a) * .054, y + math.sin(a) * .054, 1.185), bevel=0)
        m.box('plastic_red', (.05, .002, .04), (0, y - .0555, 1.20), bevel=0)
    return {'views': [{'eye': (1.2, -2.2, 1.9), 'aim': (0, 0, 1.5), 'lens': 45, 'floor': False}, {'eye': (.45, -1.0, 1.5), 'aim': (0, -.1, 1.25), 'floor': False}]}


@prop
def fire_extinguisher(m):
    """Back plate on the wall, foot at z = 0."""
    y = -.115
    m.lathe('paint_red', [(.070, .012), (.078, .02), (.080, .04), (.080, .40), (.074, .435), (.052, .468), (.028, .482)], (0, y, 0), sides=24)
    m.cyl('rubber', .081, .02, (0, y, .010), sides=20, bevel=.003)
    m.cyl('brass', .024, .045, (0, y, .50), sides=12, bevel=.003)
    m.box('steel_dark', (.032, .05, .034), (0, y, .535), bevel=.004)
    m.prism('paint_black', [(-.11, .0), (.05, .0), (.05, .014), (-.10, .012)], .024, (.012, y, .548), rot(z=90) @ rot(y=-6), bevel=.002)
    m.prism('paint_black', [(-.12, .035), (.03, .012), (.03, .026), (-.115, .050)], .026, (.013, y, .548), rot(z=90), bevel=.002)
    m.cyl('brass', .016, .016, (.028, y, .528), RIGHT, sides=12, bevel=.002)
    m.ring('plastic_red', .014, .0022, (-.026, y - .02, .553), RIGHT, sides=12, seg=5)
    m.tube('rubber', [(0, y + .02, .53), (.05, y + .035, .525), (.105, y + .015, .46), (.108, y, .34), (.098, y - .01, .22)], .010, sides=8, res=5)
    m.cyl('rubber', .017, .10, (.095, y - .012, .17), rot(x=2), sides=10, bevel=0, rad2=.012)
    m.box('steel', (.05, .012, .36), (0, -.006, .26), bevel=.002)
    for z in (.13, .36):
        m.ring('steel', .0815, .0035, (0, y, z), sides=24, seg=4)
        m.box('steel', (.04, .035, .014), (0, -.022, z), bevel=0)
    # Label, wrapped round the front.
    m.lathe('plastic', [(.0806, .17), (.0806, .325)], (0, y, 0), rot(z=-140), sides=10, arc=100, caps=False)
    for t, z, h, c in (('FIRE', .300, .017, 'plastic_red'), ('PULL PIN', .272, .0075, 'plastic_dark'), ('FILE CLAIM', .258, .0075, 'plastic_dark')):
        m.text(c, t, h, (0, y - .0814, z), depth=0)
    lines(m, .06, .05, 5, (0, y - .0814, .215))
    return {'views': [{'floor': False}]}


@prop
def exit_sign(m):
    """Origin at the ceiling."""
    for s in (-1, 1):
        m.cyl('steel', .007, .13, (s * .15, 0, -.065), sides=8, bevel=0)
        m.cyl('steel', .026, .012, (s * .15, 0, -.006), sides=14, bevel=.003)
        m.cyl('paint_dark', .014, .014, (s * .15, 0, -.126), sides=10, bevel=0)
    m.box('paint_dark', (.50, .085, .235), (0, 0, -.25), bevel=.010, segs=2)
    for a in (0, 180):
        with m.at((0, 0, -.25), rot(z=a)):
            frame(m, 'steel', .485, .22, .014, .008, (0, -.042, 0), lip=.004, bevel=.0015)
            m.box('glow_red', (.455, .004, .19), (0, -.0425, 0), bevel=0, emit=.07)
            m.text('glow_red', 'EXIT', .125, (0, -.0465, -.002), depth=.004, spacing=1.12, emit=1)
    return {'views': [{'floor': False}]}


@prop
def wall_clock(m):
    r = .17
    m.lathe('paint_dark', [(r - .012, 0), (r, .004), (r + .006, .018), (r + .004, .038), (r - .004, .044), (r - .014, .040), (r - .016, .014)], r=FRONT, sides=40, caps=False)
    m.cyl('plastic', r - .012, .006, (0, -.011, 0), FRONT, sides=36, bevel=0)
    y = -.0146
    for i in range(60):
        big = i % 5 == 0
        if big or i % 5:
            with m.at((0, y, 0), rot(y=i * 6)):
                quads(m, 'plastic_dark', [(0, .142, .006 if big else .0022, .018 if big else .009)])
    for i in range(1, 13):
        a = math.radians(i * 30)
        m.text('plastic_dark', str(i), .021, (math.sin(a) * .112, y, math.cos(a) * .112), depth=0)
    mark(m, .046, (0, y + .0005, .052), mat='plastic_red', sq=None, depth=.0009)
    m.text('plastic_dark', 'BRANCH 17', .0062, (0, y, -.052), depth=0)
    with m.part('hand_h', pivot=(0, 0, 0)):
        m.prism('plastic_dark', [(-.006, -.02), (.006, -.02), (.0045, .078), (0, .086), (-.0045, .078)], .003, (0, -.021, 0), bevel=0)
    with m.part('hand_m', pivot=(0, 0, 0)):
        m.prism('plastic_dark', [(-.0045, -.026), (.0045, -.026), (.003, .118), (0, .126), (-.003, .118)], .003, (0, -.026, 0), bevel=0)
        m.cyl('plastic_red', .008, .008, (0, -.027, 0), FRONT, sides=12, bevel=.0015)
    m.lathe('glass', [(r - .010, .036), (r * .7, .043), (0, .046)], r=FRONT, sides=20, caps=False)
    return {'views': [{'eye': (.12, -.75, .08), 'floor': False}]}


def pinned(m, x, z, w, h, a, title='', stamp='', pin='plastic_red', n=8, mat='paper'):
    """A sheet pinned to a wall board, its bottom edge lifting."""
    with m.at((x, 0, z), rot(y=a)):
        tip = rot(x=-m.rng.uniform(0, 3))
        with m.at((0, -.012, 0), tip @ FRONT):
            m.sheet(mat, w, h, res=(1, 1), thick=.0008)
        with m.at((0, -.0132, 0), tip):
            top = h * .5
            if title:
                m.text('plastic_dark', title, min(h * .06, w * 1.15 / max(len(title), 1)), (0, 0, h * .38), depth=0)
                top = h * .28
            if n:
                lines(m, w * .8, top + h * .40 - (h * .3 if stamp else 0), n, (0, 0, (top - h * .40 + (h * .3 if stamp else 0)) / 2))
            if stamp:
                m.text('plastic_red', stamp, h * .09, (0, -.0006, -h * .27), rot(y=-8), depth=0)
        m.cyl(pin, .0065, .014, (0, -.014, h * .46), FRONT, sides=7, bevel=0)


@prop
def notice_board(m):
    """1.2 x 0.8, origin at its centre on the wall."""
    m.box('cardboard', (1.16, .012, .76), (0, -.010, 0), bevel=0)
    frame(m, 'steel', 1.2, .8, .026, .026, lip=.006, bevel=.004)
    with m.at((0, -.016, 0)):
        m.box('plastic_red', (1.10, .003, .075), (0, 0, .315), bevel=0)
        m.text('plastic', 'STAFF NOTICES', .034, (0, -.0022, .315), depth=0, spacing=1.15)
        pinned(m, -.42, .08, .21, .297, -3, 'FIRE DRILL', 'CANCELLED')
        pinned(m, -.17, .10, .20, .28, 2, 'DAYS WITHOUT', n=0)
        m.text('plastic_red', '0', .11, (-.166, -.0165, .08), rot(y=2), depth=0)
        pinned(m, .42, .09, .21, .297, 3, 'RETIREMENT PARTY', 'RETAINED', n=6)
        pinned(m, .12, .11, .297, .21, -2, 'DENIALS', n=0)
        with m.at((.12, -.0165, .11), rot(y=-2)):
            quads(m, 'plastic_red', [(-.10 + i * .04, -.082 + h / 2, .026, h) for i, h in enumerate((.03, .045, .06, .085, .105, .13))])
            quads(m, 'plastic_dark', [(0, -.084, .25, .002), (-.122, -.02, .002, .13)])
        pinned(m, -.36, -.21, .15, .21, 6, 'LOST CAT', n=4)
        pinned(m, -.12, -.20, .21, .15, -5, 'PARKING', n=5, mat='envelope')
        pinned(m, .12, -.17, .21, .297, 4, 'FORM 14(B)', n=11)
        pinned(m, .40, -.23, .13, .13, -7, 'SMILE', n=2, mat='envelope')
    return {'views': [{'eye': (.35, -1.9, .15), 'floor': False}]}


@prop
def framed_award(m):
    """0.44 x 0.54, origin at its centre on the wall."""
    frame(m, 'walnut', .44, .54, .035, .028, lip=.010, bevel=.004, segs=2)
    frame(m, 'brass', .376, .476, .006, .021, bevel=0)
    m.box('cloth_red', (.375, .004, .475), (0, -.012, 0), bevel=0)
    m.box('paper', (.28, .003, .36), (0, -.0155, .015), bevel=0)
    y = -.0178
    mark(m, .055, (0, y + .0005, .150), mat='plastic_red', sq=None, depth=.0008)
    m.text('plastic_dark', 'ADJUSTER', .024, (0, y, .098), depth=0, spacing=1.08)
    m.text('plastic_dark', 'OF THE YEAR', .012, (0, y, .068), depth=0, spacing=1.1)
    lines(m, .20, .035, 3, (0, y, .035))
    m.text('plastic_red', '1,000 CLAIMS', .013, (0, y, -.002), depth=0)
    m.text('plastic_red', 'NONE PAID', .013, (0, y, -.024), depth=0)
    quads(m, 'plastic_dark', [(-.07, -.118, .09, .0012), (.075, -.118, .07, .0012)], (0, y, 0))
    m.cyl('wax', .026, .007, (0, y - .002, -.095), FRONT, sides=14, bevel=.003)
    for s in (-1, 1):
        m.prism('cloth_red', [(-.008, -.055), (0, -.047), (.008, -.055), (.008, 0), (-.008, 0)], .0015, (0, y - .001, -.095), rot(y=s * 18), bevel=0)
    m.box('brass', (.15, .004, .028), (0, -.0155, -.198), bevel=.0015)
    m.text('plastic_dark', 'BRANCH 17', .010, (0, -.0178, -.198), depth=0)
    return {'views': [{'eye': (.2, -1.0, .1), 'floor': False}]}


def balled(m, loc, s=.075, mat='paper'):
    """A sheet somebody gave up on."""
    R = m.rng
    k = V((R.random() * 90, R.random() * 90, 3))
    cushion(m, mat, (s, s * R.uniform(.8, 1), s * R.uniform(.7, .95)), loc, rot(R.uniform(0, 360), R.uniform(0, 360), R.uniform(0, 360)), n=(4, 4, 3), p=3, smooth=False,
            warp=lambda c: c * (1 + .7 * noise.noise(c * (4.2 / s) + k)))


@prop
def trash_bin(m):
    R = m.rng
    m.lathe('paint_dark', [(.125, 0), (.130, .012), (.158, .33), (.165, .338), (.165, .350), (.158, .352), (.152, .335), (.126, .03), (0, .03)], sides=24, caps=False)
    m.ring('steel', .1625, .005, (0, 0, .345), sides=24, seg=6)
    with m.at((0, -.1515, .20), rot(x=-5)):
        m.box('plastic', (.09, .002, .05), bevel=0)
        m.text('plastic_dark', 'APPEALS', .012, (0, -.0016, 0), depth=0)
    m.cyl('paper', .145, .01, (0, 0, .25), sides=12, bevel=0)
    for i in range(9):
        a, q = i * 2.4, .03 + .075 * (i / 9)
        balled(m, (math.cos(a) * q, math.sin(a) * q, .36 - .06 * i / 9 + R.uniform(-.01, .02)), R.uniform(.07, .10))
    for x, y in ((.24, -.10), (.19, -.22), (-.23, -.14)):
        balled(m, (x, y, .032), .075)
    m.sheet('paper', .21, .297, (.05, .05, .37), rot(x=48, y=22, z=30), curl=.04, res=(3, 4))


@prop
def server_rack(m):
    R = m.rng
    W, D, H = .64, .92, 2.02
    for s in (-1, 1):
        m.box('paint_black', (.03, D, H - .06), (s * (W / 2 - .015), 0, H / 2 + .02), bevel=.004)
        for k in range(2):
            m.box('paint_dark', (.012, D * .42, H * .82), (s * (W / 2 + .003), (k - .5) * D * .47, H / 2), bevel=.004)
        m.box('steel', (.022, .014, H - .20), (s * (W / 2 - .044), -D / 2 + .07, H / 2 + .02), bevel=0)
        quads(m, 'void', [(s * (W / 2 - .044), .16 + i * .045, .008, .010) for i in range(38)], (0, -D / 2 + .0625, 0))
    m.box('paint_black', (W, D, .06), (0, 0, H - .03), bevel=.006)
    m.box('paint_black', (W, D, .10), (0, 0, .07), bevel=.006)
    m.box('paint_black', (W - .06, .02, H - .16), (0, D / 2 - .012, H / 2), bevel=0)
    m.box('void', (W - .10, .01, H - .16), (0, -D / 2 + .32, H / 2), bevel=0)
    m.vents('paint_dark', W - .12, .055, 3, (0, -D / 2 - .001, .07))
    m.text('plastic', 'UNIT 4', .018, (-.22, -D / 2 - .0008, H - .03), depth=0)
    y = -D / 2 + .055
    w = W - .085
    z = .135
    plan = (('vent', .13), ('disk', .27), ('tape', .36), ('patch', .13), ('disk', .27), ('dark', .09), ('unit', .18), ('patch', .13), ('unit', .18))
    for kind, h in plan:
        c = z + h / 2
        m.box('paint_dark' if kind != 'tape' else 'plastic', (w, .05, h - .008), (0, y + .025, c), bevel=.003)
        studs(m, 'steel', [(s * (w / 2 - .012), y, c + t * (h / 2 - .02)) for s in (-1, 1) for t in (-1, 1)], .006, .004)
        if kind == 'vent':
            m.vents('paint_dark', w - .06, h - .04, 5, (0, y - .001, c))
        elif kind == 'disk':
            for i in range(6):
                x = (i - 2.5) * .082
                m.box('plastic_dark', (.074, .016, h - .035), (x, y - .008, c), bevel=.003)
                m.box('steel', (.010, .010, h * .42), (x - .022, y - .020, c + .01), bevel=0)
                quads(m, 'glow_red' if (i, z > 1) == (4, True) else 'glow_green', [(x + .02, c + h * .32, .008, .008)], (0, y - .0165, 0), emit=1)
        elif kind == 'tape':
            for s in (-1, 1):
                m.cyl('plastic_dark', .115, .012, (s * .125, y - .006, c + .01), FRONT, sides=22, bevel=.002)
                m.cyl('steel', .032, .012, (s * .125, y - .018, c + .01), FRONT, sides=12, bevel=.002)
                for q in range(3):
                    with m.at((s * .125, y - .0128, c + .01), rot(y=q * 120 + 20 * s)):
                        m.prism('plastic', [(-.012, .038), (.012, .038), (.026, .096), (-.026, .096)], .002, bevel=0)
            m.box('steel_dark', (.12, .02, .03), (0, y - .01, c - .14), bevel=.003)
            quads(m, 'glow_amber', [(.20, c - .145, .012, .008), (.22, c - .145, .012, .008)], (0, y - .001, 0), emit=1)
        elif kind == 'patch':
            pts = [((i - 5.5) * .040, c + (j - .5) * .038) for i in range(12) for j in range(2)]
            quads(m, 'void', [(a, b, .022, .020) for a, b in pts], (0, y - .001, 0))
            R.shuffle(pts)
            for (a, b), (e, f) in zip(pts[:7], pts[7:14]):
                dp = R.uniform(.05, .16)
                m.tube(R.choice(('rubber', 'plastic_red', 'plastic_red', 'plastic_grey')), [(a, y, b), (a, y - .035, b - .01), ((a + e) / 2, y - .05, min(b, f) - dp), (e, y - .035, f - .01), (e, y, f)], .0052, sides=5, res=4)
        elif kind == 'unit':
            m.box('void', (.20, .004, h - .06), (-.13, y - .001, c), bevel=0)
            quads(m, 'glow_cyan', [(-.13 + (i - 4) * .020, c + (j - 1.5) * .026, .010, .010) for i in range(9) for j in range(4) if R.random() < .62], (0, y - .0035, 0), emit=1)
            keys(m, 'plastic', [(.05 + i * .032, (j - .5) * .036) for i in range(4) for j in range(2)], (.024, .024), .010, (0, y, c), FRONT)
            m.cyl('plastic_red', .017, .022, (.215, y - .011, c), FRONT, sides=12, bevel=.003)
        z += h
    for i in range(3):
        m.tube('rubber', [(-.18 + i * .05, D / 2 - .05, H - .01), (-.18 + i * .05, D / 2 - .06, H + .06), (-.14 + i * .06, D / 2 + .01, H + .10), (-.1 + i * .06, D / 2 + .03, H - .2)], .012, sides=6, res=3)
    return {'views': [{'lens': 60}, {'eye': (.5, -1.5, 1.55), 'aim': (0, -.3, 1.2)}]}


# ---- paper, on its way in
def hill(bumps, seed=0, rough=.12):
    """Height field made of rounded bumps: (x, y, radius, height)."""
    def f(x, y):
        h = 0
        for a, b, r, t in bumps:
            q = ((x - a) ** 2 + (y - b) ** 2) / (r * r)
            if q < 1:
                h = max(h, t * (1 - q) ** 1.3) + .25 * min(h, t * (1 - q) ** 1.3)
        return max(0, h * (1 + rough * 2 * noise.noise(V((x * 3.1, y * 3.1, seed)))))
    return f


def scatter(m, n, x0, x1, y0, y1, hf=None, mat='paper', curl=.03):
    """Loose sheets on the floor."""
    R = m.rng
    for i in range(n):
        x, y = R.uniform(x0, x1), R.uniform(y0, y1)
        m.sheet(mat, .21, .297, (x, y, .004 + i * .0016), rot(z=R.uniform(0, 360)), curl=curl * R.uniform(0, 1), crumple=.012 * R.random(), res=(2, 3))


@prop
def paper_pile_a(m):
    R = m.rng
    scatter(m, 9, -.20, .20, -.17, .17)
    pile(m, .215, .30, .15, (-.05, .04, .012), rot(z=20), step=.04, mess=.022, folders=.3)
    ream(m, .21, .295, .035, (.13, -.05, .012), rot(x=0, z=-38))
    leaf_on(m, .10, -.06, .062, (.2, -.1, 1), curl=.05)
    balled(m, (-.20, -.17, .03), .07)


@prop
def paper_pile_b(m):
    R = m.rng
    f = hill([(0, .05, .55, .17), (-.18, .1, .30, .26)], 2)
    mound(m, f, (-.55, .55), (-.45, .5), grid=(8, 7), slabs=10, sheets=22, folders=.3)
    pile(m, .22, .30, .38, (-.20, .14, 0), rot(z=12), step=.055, lean=-.05, mess=.022, folders=.3)
    pile(m, .22, .30, .22, (.20, .16, 0), rot(z=-31), step=.05, mess=.02, folders=.3)
    scatter(m, 7, -.42, .42, -.40, -.1)
    for p in ((.40, -.22, .035), (-.38, -.30, .035)):
        balled(m, p, .08)


@prop
def paper_pile_c(m):
    R = m.rng
    f = hill([(-.1, .1, 1.15, .42), (-.55, .25, .6, .55), (.6, -.1, .6, .28)], 5)
    mound(m, f, (-1.2, 1.2), (-.95, 1.05), grid=(13, 10), slabs=52, sheets=60, folders=.25)
    for x, y, h, a, l in ((-.45, .30, .82, 8, .06), (.10, .42, .60, -14, -.05), (.62, .16, .42, 33, .04), (-.80, -.10, .34, -20, 0)):
        pile(m, .23, .31, h, (x, y, 0), rot(z=a), step=.065, lean=l, mess=.024, folders=.3)
    scatter(m, 12, -1.0, 1.0, -.95, -.5)
    for i in range(5):
        a = R.uniform(math.pi, 2 * math.pi)
        balled(m, (math.cos(a) * 1.0, math.sin(a) * .85, .035), R.uniform(.07, .1))


@prop
def paper_drift(m):
    """Back on the wall at y = 0, spilling 1.35 m into the room."""
    R = m.rng

    def f(x, y):
        t = -y / (1.15 + .22 * math.sin(x * 2.1 + .8))           # 0 at the wall, 1 at the foot
        if t > 1:
            return 0
        e = max(0, 1 - (abs(x) / 1.52) ** 3.2)
        top = 1.10 * (.80 + .20 * math.sin(x * 1.7 + 1.1) + .10 * math.sin(x * 4.9))
        return max(0, top * e * ((1 - t) ** 1.35) * (1 + .16 * noise.noise(V((x * 2.6, y * 2.6, 7)))))
    mound(m, f, (-1.5, 1.5), (-1.32, -.02), grid=(20, 11), slabs=135, sheets=105, folders=.22)
    for x, y, h, a, l in ((-.55, -.20, 1.20, 5, .04), (.35, -.19, 1.12, -7, -.05), (.72, -.24, .92, 16, .05), (-1.08, -.22, .74, -10, -.04)):
        pile(m, .23, .31, h, (x, y, 0), rot(z=a), step=.075, lean=l, mess=.024, folders=.3)
    scatter(m, 10, -1.3, 1.3, -1.36, -1.05)
    for i in range(5):
        balled(m, (R.uniform(-1.2, 1.2), R.uniform(-1.4, -1.15), .035), R.uniform(.07, .1))
    # A phone cord and a red tie, going under.
    m.tube('plastic_red', [(.02, -.95, .30), (.05, -1.12, .14), (-.03, -1.25, .03), (.10, -1.36, .012)], .006, sides=5, res=4)
    return {'views': [{'lens': 60}, {'eye': (.6, -2.6, 1.6), 'aim': (0, -.4, .5), 'lens': 45}]}


@prop
def ceiling_vent(m):
    """Origin on the ceiling plane, louvres below."""
    with m.at((0, 0, 0), FRONT):
        # In this frame -Y points down at the floor.
        frame(m, 'plastic', .60, .60, .045, .016, lip=.004, bevel=.003)
        m.box('void', (.52, .002, .52), (0, .004, 0), bevel=0)
        for i in range(4):
            s = .47 - i * .115
            rings = []
            for k, y in ((s, -.004), (s + .055, -.024), (s + .058, -.022), (s + .003, -.002)):
                rings.append([(-k / 2, y, -k / 2), (k / 2, y, -k / 2), (k / 2, y, k / 2), (-k / 2, y, k / 2)])
            rings.append(rings[0])
            loft(m, 'plastic', rings, caps=False)
        m.box('plastic', (.075, .012, .075), (0, -.014, 0), bevel=.003)
        studs(m, 'steel', [(s * .278, -.015, t * .278) for s in (-1, 1) for t in (-1, 1)], .006, .003)
    return {'views': [{'eye': (.45, -.8, -.7), 'floor': False}]}


if __name__ == '__main__':
    kit.main(P, 'props')
