"""What things look like in pieces. Reads the finished models and takes them apart, so run it after changing one.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P art/breakage.py -- [--shots DIR] [name ...]

assets/models/broken/<name>.glb   the pieces, biggest first, each a node with its origin in its middle
assets/models/wreck/<name>.glb    what is left standing, for the things that do not go altogether

Long planks and panels are sawn at a slant first, so a desk comes apart as splintered boards and not as a kit.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector as V, noise
import kit
from kit import rot

SRC = os.path.join(kit.ROOT, 'assets', 'models', 'props')

# name: (how many pieces, longest a board may be before it is sawn)
PIECES = {
    'desk': (10, .85), 'cubicle_desk': (11, .85), 'reading_table': (11, 1.1), 'coffee_table': (6, .65), 'office_chair': (6, 9), 'armchair': (6, .7), 'sofa': (8, .8),
    'cubicle_wall': (6, .8), 'filing_cabinet': (8, .75), 'credenza': (10, .8), 'crate_stack': (10, .7), 'crate_files': (8, .7), 'copier': (9, .7), 'vending_machine': (10, .9),
    'microfiche_reader': (7, .7), 'trophy_case': (10, .8), 'coffee_station': (9, .8), 'water_cooler': (5, .6), 'potted_plant': (6, .8), 'mail_sack': (5, .5), 'mail_cart': (8, .7),
    'step_cart': (7, .6), 'queue_barrier': (4, .8), 'trash_bin': (3, .4), 'pallet': (6, .7), 'globe_bar': (7, .7), 'floor_lamp_brass': (4, .7), 'work_lamp': (5, .8), 'desk_lamp': (3, 9),
    'desk_clutter_a': (8, 9), 'desk_clutter_b': (8, 9), 'desk_clutter_c': (8, 9), 'chandelier': (13, 9), 'fire_extinguisher': (4, 9), 'exit_sign': (5, .4),
}
HOLLOW = {'desk_lamp', 'potted_plant', 'trash_bin', 'fire_extinguisher'}
STUFF = {'paper', 'paper_stack', 'cardboard', 'envelope', 'plastic_red', 'plastic_dark', 'plastic', 'wax'}


def load(name):
    """The model as one bmesh with its seams closed, and the material names."""
    kit.reset()
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, name + '.glb'))
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    bm, mats = bmesh.new(), []
    bm.loops.layers.uv.new('UVMap')
    for o in obs:
        me = o.data
        names = [m.name.split('.')[0] for m in me.materials]
        for n in names:
            if n not in mats:
                mats.append(n)
        me.transform(o.matrix_world)
        for a in list(me.color_attributes):
            a.name = 'Color'
        for u in list(me.uv_layers):
            u.name = 'UVMap'
        n0 = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = mats.index(names[f.material_index])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
    return bm, mats


def islands(bm):
    seen, out = set(), []
    for f0 in bm.faces:
        if f0 in seen:
            continue
        seen.add(f0)
        todo, own = [f0], []
        while todo:
            f = todo.pop()
            own.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        out.append(own)
    return out


def span(fs):
    p = np.array([v.co[:] for f in fs for v in f.verts])
    return p.min(0), p.max(0)


def close(bm, edges, mi, k):
    """Puts a face over an open end. k: the direction it looks in, more or less."""
    col = bm.loops.layers.float_color.get('Color') or bm.loops.layers.color.get('Color')
    uv = bm.loops.layers.uv['UVMap']
    for f in bmesh.ops.holes_fill(bm, edges=[e for e in edges if e.is_boundary], sides=0)['faces']:
        f.material_index = mi
        a, b = [i for i in range(3) if i != k]
        for l in f.loops:
            l[uv].uv = (l.vert.co[a], l.vert.co[b])
            if col:
                l[col] = (.6, .8, 0, 0)


def wrap(bm, own):
    """Boxes and folders with sides left out, because they stood against something. All of them bulge outwards, so a skin round each will do."""
    col = bm.loops.layers.float_color.get('Color') or bm.loops.layers.color.get('Color')
    uv = bm.loops.layers.uv['UVMap']
    mi, had, mid = own[0].material_index, set(own), V(sum(span(own)) / 2)
    got = bmesh.ops.convex_hull(bm, input=list({v for f in own for v in f.verts}), use_existing_faces=True)['geom']
    for f in {f for f in got if isinstance(f, bmesh.types.BMFace)} - had:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - mid) < 0:
            f.normal_flip()
        f.material_index = mi
        k = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = [i for i in range(3) if i != k]
        for l in f.loops:
            l[uv].uv = (l.vert.co[a], l.vert.co[b])
            if col:
                l[col] = (.6, .8, 0, 0)


def cut(bm, own, at, n, inner=None):
    """Saws one loose part along a plane and closes both ends. inner: the material of the ends, if not its own."""
    n = V(n).normalized()
    geom = list({v for f in own for v in f.verts}) + list({e for f in own for e in f.edges}) + own
    mi = own[0].material_index
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at, plane_no=n, dist=1e-5)
    edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if not edges:
        return False
    sp = bmesh.ops.split_edges(bm, edges=edges)
    close(bm, {e for e in sp['edges'] if e.is_valid}, mi if inner is None else inner, max(range(3), key=lambda i: abs(n[i])))
    return True


def saw(bm, longest, rng, depth=0):
    """Cuts every long board across, a little crooked, and closes the ends."""
    any_ = False
    for own in islands(bm):
        lo, hi = span(own)
        d = hi - lo
        k = int(d.argmax())
        if d[k] < longest or sorted(d)[1] < .03:
            continue
        n = V([rng.uniform(-.45, .45) for _ in range(3)])
        n[k] = 1
        at = V((lo + hi) / 2)
        at[k] = lo[k] + d[k] * rng.uniform(.4, .6)
        any_ = cut(bm, own, at, n) or any_
    if any_ and depth < 3:
        saw(bm, longest, rng, depth + 1)


def group(isl, n):
    """Big pieces keep to themselves. Everything small goes with whatever it was nearest to."""
    info = []
    for own in isl:
        lo, hi = span(own)
        info.append((np.linalg.norm(hi - lo), lo, hi, own))
    info.sort(key=lambda q: -q[0])
    size = info[0][0]
    info = [q for q in info if q[0] > max(.035, size * .02)]
    seeds = []
    for q in info:                     # spread out, so four legs are not four seeds in one corner
        c = (q[1] + q[2]) / 2
        if len(seeds) < n and (not seeds or min(np.linalg.norm(c - (s[1] + s[2]) / 2) for s in seeds) > size * .16):
            seeds.append(q)
    for q in info:
        if len(seeds) >= n:
            break
        if not any(q is s for s in seeds):
            seeds.append(q)
    sets = [list(s[3]) for s in seeds]
    for q in info:
        if any(q is s for s in seeds):
            continue
        c = (q[1] + q[2]) / 2
        gap = [np.linalg.norm(np.maximum(np.maximum(s[1] - c, c - s[2]), 0)) + .15 * np.linalg.norm((s[1] + s[2]) / 2 - c) for s in seeds]
        sets[int(np.argmin(gap))] += q[3]
    return sorted(sets, key=lambda fs: -np.prod(np.maximum(span(fs)[1] - span(fs)[0], .02)))


def seal(bm, mats, low, views=48, rays=70):
    """Whatever shows its back from somewhere gets an inside: the engine does not draw backs. low: how far down anyone can look from."""
    from mathutils.bvhtree import BVHTree
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    clear = [mats[f.material_index].startswith('glass') or mats[f.material_index] == 'grate' for f in bm.faces]
    tree = BVHTree.FromBMesh(bm)
    P = np.array([v.co[:] for v in bm.verts])
    mid, R = (P.min(0) + P.max(0)) / 2, np.linalg.norm(P.max(0) - P.min(0)) / 2
    backs = {}
    for i in range(views):
        el, az = math.radians(low + (80 - low) * ((i * .618034) % 1)), i * 2.399963
        n = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
        u = np.cross(n, [0, 0, 1])
        u /= np.linalg.norm(u)
        v = np.cross(u, n)
        a, b = (P - mid) @ u, (P - mid) @ v
        for x in np.linspace(a.min(), a.max(), rays):
            for y in np.linspace(b.min(), b.max(), rays):
                at = V(mid + n * R * 2.2 + u * x + v * y)
                for _ in range(6):
                    loc, nr, ix, _d = tree.ray_cast(at, V(-n))
                    if ix is None:
                        break
                    if not clear[ix]:
                        if nr.dot(V(n)) < -.05 and not any(q[1].dot(V(n)) > .02 for q in tree.find_nearest_range(loc, 4e-4)):
                            backs[ix] = backs.get(ix, 0) + 1
                        break
                    at = loc - V(n) * 1e-3
    if not backs:
        return
    own_of = {f.index: own for own in islands(bm) for f in own}
    todo = {}
    for ix, k in backs.items():
        own = own_of[ix]
        todo.setdefault(id(own), [own, 0])[1] += k
    for own, k in todo.values():
        if k > 1:
            line(bm, own, mat(mats, 'steel_dark') if mats[own[0].material_index].startswith('car_') else None)


def put(bm, mats, sets, folder, name, centred=True):
    """Each set of faces becomes a node."""
    obs = []
    for i, fs in enumerate(sets):
        b = bm.copy()
        b.faces.ensure_lookup_table()
        want = {f.index for f in fs}
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.index not in want], context='FACES')
        lo, hi = span(b.faces)
        mid = V((lo + hi) / 2) if centred else V((0, 0, 0))
        b.transform(kit.Matrix.Translation(-mid))
        seal(b, mats, -10 if folder != 'broken' else -80)
        used = sorted({f.material_index for f in b.faces})
        for f in b.faces:
            f.smooth = True
            f.material_index = used.index(f.material_index)
        for e in b.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0) < math.radians(32)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4])
        me = bpy.data.meshes.new(f'p{i:02d}')
        b.to_mesh(me)
        b.free()
        for u in used:
            me.materials.append(kit.blank(mats[u]))
        if len(me.color_attributes):
            me.color_attributes.active_color_index = me.color_attributes.render_color_index = 0
        o = bpy.data.objects.new(f'p{i:02d}', me)
        o.location = mid
        bpy.context.scene.collection.objects.link(o)
        w = o.modifiers.new('wn', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        obs.append(o)
    return save(obs, folder, name) if folder else obs


def save(obs, folder, name):
    bpy.context.view_layer.update()
    out = os.path.join(kit.ROOT, 'assets', 'models', folder)
    os.makedirs(out, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + '.glb'), use_selection=True, export_apply=True, export_yup=True, export_tangents=False,
                              export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
    print(f'{folder}/{name}: {len(obs)} pieces, {sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)} triangles', flush=True)
    return obs


def look(obs, path, apart=0.0):
    """A picture of the pieces, pulled apart if asked."""
    if not SHOTS:
        return
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and o not in obs and not o.name.startswith('_'):
            bpy.data.objects.remove(o)
    mid = sum((o.location for o in obs), V((0, 0, 0))) / len(obs)
    for o in obs:
        o.location += (o.location - mid) * apart
    m = kit.Model('x')
    m.objects = {o.name: o for o in obs}
    m.preview(os.path.join(SHOTS, path + '.png'), res=(560, 440), samples=12)


def ragged(own):
    return any(e.is_boundary for f in own for e in f.edges)


def line(bm, faces, mi=None):
    """A thin skin gets an inside."""
    two = bmesh.ops.duplicate(bm, geom=faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts}))
    new = [g for g in two['geom'] if isinstance(g, bmesh.types.BMFace)]
    bmesh.ops.reverse_faces(bm, faces=new)
    if mi is not None:
        for f in new:
            f.material_index = mi
    return new


def broken(name):
    n, longest = PIECES[name]
    bm, mats = load(name)
    saw(bm, longest, random.Random(sum(map(ord, name))))
    if name in HOLLOW:                  # what was in it has gone, so the inside shows
        line(bm, [f for own in islands(bm) if ragged(own) for f in own])
    look(put(bm, mats, group(islands(bm), n), 'broken', name), 'broken_' + name, .5)


def stand(name, keep, n, longest=9):
    """Splits a model in two: what stays up, and what comes off in n pieces. keep(lo, hi, material) says which."""
    bm, mats = load(name)
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        (stay if keep(lo, hi, mats[own[0].material_index]) else fall).append(own)
    if fall:
        put(bm, mats, group(fall, n), 'broken', name)
    look(put(bm, mats, [[f for own in stay for f in own]], 'wreck', name, False), 'wreck_' + name)


def shelf():
    """The empty one already exists. This is only what was on it, with the backs nobody could see until now."""
    bm, mats = load('archive_shelf')
    for own in islands(bm):
        if mats[own[0].material_index] in STUFF:
            d = np.subtract(*span(own)[::-1])
            if d.min() > .008 and d.max() < .8 and any(e.is_boundary for f in own for e in f.edges):
                wrap(bm, own)
    fall = []
    for own in islands(bm):
        lo, hi = span(own)
        if mats[own[0].material_index] in STUFF and (hi - lo).max() < .8:
            fall.append(own)
    look(put(bm, mats, group(fall, 12), 'broken', 'archive_shelf'), 'broken_archive_shelf', .4)


# ---- stone

def chewed(m, mat, z0, z1, R, waist, seed, sides=22, rows=26, rough=.05):
    """A shaft that has been shot at: narrowest in the middle, ragged all over."""
    vs, fs = [], []
    for j in range(rows + 1):
        t = j / rows
        z = z0 + (z1 - z0) * t
        k = min(1, min(t, 1 - t) * 5)
        for i in range(sides):
            a = 2 * math.pi * i / sides
            c, s = math.cos(a), math.sin(a)
            q = noise.noise(V((c * 1.7, s * 1.7, z * 1.6 + seed))) + .5 * noise.noise(V((c * 4, s * 4, z * 4 + seed)))
            r = R + (waist - R) * k * (.75 + .5 * noise.noise(V((c * 1.1, s * 1.1, z * .9 + seed + 9)))) + rough * q * (.3 + k)
            vs.append((c * max(r, .06), s * max(r, .06), z + rough * .5 * noise.noise(V((c * 5, s * 5, z * 3 - seed)))))
    for j in range(rows):
        for i in range(sides):
            a, b = j * sides + i, j * sides + (i + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    m.add(mat, vs, fs, smooth=False)


def steel(m, r, z0, z1, n, rng):
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        x, y = r * math.cos(a), r * math.sin(a)
        b = lambda: rng.uniform(-.02, .02)
        m.tube('rust', [(x, y, z0), (x + b(), y + b(), z0 + (z1 - z0) * .33), (x + b(), y + b(), z0 + (z1 - z0) * .66), (x, y, z1)], .014, sides=6, res=3)
    for i in range(int((z1 - z0) / .42)):
        m.ring('rust', r + .012, .006, (0, 0, z0 + .2 + i * .42), sides=14, seg=4)


def column_ends(m):
    """Base and capital as in props_exec.py, near enough, still in one piece."""
    m.box('marble_black', (.90, .90, .16), (0, 0, .08), bevel=.012, segs=2)
    m.box('brass', (.87, .87, .035), (0, 0, .177), bevel=.005)
    m.lathe('brass', [(.425, .194), (.440, .215), (.440, .255), (.418, .285), (.388, .300), (.388, .325), (.405, .340), (.405, .370), (.385, .390), (.368, .400)], sides=32, caps=False)
    m.lathe('brass', [(.356, 4.48), (.378, 4.49), (.378, 4.525), (.362, 4.54), (.362, 4.58), (.385, 4.62), (.425, 4.68), (.440, 4.70)], sides=32, caps=False)
    m.box('brass', (.87, .87, .05), (0, 0, 4.725), bevel=.006)
    m.box('marble_black', (.90, .90, .16), (0, 0, 4.83), bevel=.010)
    m.box('brass', (.84, .84, .09), (0, 0, 4.955), bevel=.006)


def column(stage):
    kit.reset()
    m = kit.Model(f'marble_column_{stage}', 'wreck', seed=stage)
    column_ends(m)
    chewed(m, 'marble_black', .38, .95 if stage == 1 else .62, .366, .33, 3, rows=5)
    chewed(m, 'marble_black', 4.0 if stage == 1 else 4.24, 4.52, .356, .33, 5, rows=5)
    if stage == 1:
        chewed(m, 'concrete', .80, 4.15, .30, .235, 1.7, rows=40, rough=.07)
        chewed(m, 'marble_black', .93, 1.5, .30, .27, 8, rows=6, rough=.08)
        chewed(m, 'marble_black', 3.3, 4.05, .29, .27, 12, rows=8, rough=.08)
        steel(m, .245, .8, 4.2, 6, m.rng)
    else:
        chewed(m, 'concrete', .55, 1.35, .30, .15, 2.2, rows=12, rough=.08)
        chewed(m, 'concrete', 3.65, 4.35, .13, .29, 6.1, rows=12, rough=.08)
        chewed(m, 'concrete', 1.2, 3.8, .12, .085, 4.4, rows=26, rough=.045)
        steel(m, .165, .6, 4.3, 6, m.rng)
    m.finish()
    if SHOTS:
        m.preview(os.path.join(SHOTS, f'wreck_marble_column_{stage}.png'), eye=(3.6, -6.8, 2.2), aim=(0, 0, 2.5), lens=45, res=(560, 640), samples=12)


def lumps(name, mats, n, w, h, seed):
    """Broken stone, not taken from any one model: slabs of the outside with the inside behind them."""
    kit.reset()
    rng = random.Random(seed)
    m = kit.Model(name, 'broken', seed=seed)
    made = []
    for i in range(n):
        s = w * rng.uniform(.3, .62) * (1.15 - .5 * i / n)
        z, a = .3 + (h - .6) * ((i * .618 + .2) % 1), i * 2.4
        at = (math.cos(a) * w * .36, math.sin(a) * w * .36, z)
        with m.part(f'p{i:02d}', pivot=at):
            with m.at(at, rot(z=math.degrees(a) + 90)):
                k = 9
                ring = [(math.cos(2 * math.pi * j / k) * s * rng.uniform(.38, .62), math.sin(2 * math.pi * j / k) * s * rng.uniform(.38, .75)) for j in range(k)]
                d = s * rng.uniform(.28, .5)
                m.prism(mats[0], ring, d * .22, (0, -d * .5, 0), bevel=.004)
                m.prism(mats[1], [(x * .9, y * .9) for x, y in ring], d, (0, -d * .5 + d * .2, 0), bevel=.02)
    m.finish(ground=False, export=False)
    obs = [o for n, o in m.objects.items() if n != name]     # each on its own, with nothing above it
    for o in obs:
        at = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = at
    save(sorted(obs, key=lambda o: -o.dimensions.length), 'broken', name)
    del m.objects[name]
    if SHOTS:
        m.preview(os.path.join(SHOTS, 'broken_' + name + '.png'), res=(560, 640), samples=12)


# ---- bigger things

def mat(mats, name):
    if name not in mats:
        mats.append(name)
    return mats.index(name)


def bring(bm, mats, name, xf, fine=1.0):
    """Another finished model, put into this one. Gives its faces. fine: how much of its detail to keep."""
    had, old = set(bpy.context.scene.objects), set(bm.faces)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, name + '.glb'))
    for o in [o for o in bpy.context.scene.objects if o not in had]:
        if o.type != 'MESH':
            continue
        if fine < 1:
            o.modifiers.new('d', 'DECIMATE').ratio = fine
            bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        else:
            me = o.data
        names = [m.name.split('.')[0] for m in me.materials]
        me.transform(xf @ o.matrix_world)
        for c in list(me.color_attributes):
            c.name = 'Color'
        for u in list(me.uv_layers):
            u.name = 'UVMap'
        now = set(bm.faces)
        bm.from_mesh(me)
        for f in [f for f in bm.faces if f not in now]:      # not always at the end: they fill the gaps that cutting left
            f.material_index = mat(mats, names[f.material_index])
    for o in [o for o in bpy.context.scene.objects if o not in had]:
        bpy.data.objects.remove(o)
    # Only its own seams. A skin and its lining lie in the same place, and welding those would lose one.
    bmesh.ops.remove_doubles(bm, verts=list({v for f in bm.faces if f not in old for v in f.verts}), dist=2e-5)
    return [f for f in bm.faces if f not in old]


def place(at, size=1, **turn):
    return kit.Matrix.Translation(at) @ rot(**turn).to_4x4() @ kit.Matrix.Scale(size, 4)


def snap(bm, across, planes, inner=None):
    """Breaks a whole model off: sawn through at every x in across, and then each stretch along a slant of its own.
    planes: (height, lean along x, lean along y) for each stretch. Gives what is under and what is over."""
    rng = random.Random(len(bm.faces))
    for x in across:
        n = (1, rng.uniform(-.25, .25), rng.uniform(-.25, .25))
        for own in islands(bm):
            lo, hi = span(own)
            if lo[0] < x - .02 and hi[0] > x + .02:
                cut(bm, own, (x, 0, .6), n, inner)
    mids = [(a + b) / 2 for a, b in zip((-1e3,) + tuple(across), tuple(across) + (1e3,))]
    mids[0], mids[-1] = across[0] - .7 if across else 0, across[-1] + .7 if across else 0

    def plane(own):
        c = sum(span(own)) / 2
        i = sum(c[0] > x for x in across)
        h, a, b = planes[i]
        return V((mids[i], 0, h)), V((-a, -b, 1)).normalized()
    for own in islands(bm):
        co, no = plane(own)
        d = [(v.co - co).dot(no) for f in own for v in f.verts]
        if min(d) < -.01 and max(d) > .01:
            cut(bm, own, co, no, inner)
    under, over = [], []
    for own in islands(bm):
        co, no = plane(own)
        d = [(v.co - co).dot(no) for f in own for v in f.verts]
        (over if sum(d) > 0 else under).append(own)
    return under, over


def flat(sets):
    return [f for own in sets for f in own]


def with_kit(obs, m):
    """What was cut and what was made, as one."""
    m.finish(ground=False, export=False)
    return obs + [o for o in m.objects.values() if o.data.polygons]


COWL = {'car_sedan_wreck': -.80, 'car_hatch_wreck': -.68, 'car_wagon_wreck': -.84}


def car(name):
    """The glass goes, and the lamps, bumpers and bonnet. The shell is still something to stand behind."""
    bm, mats = load(name)
    cowl = COWL.get(name)
    body = max((own for own in islands(bm) if mats[own[0].material_index].startswith('car_')), key=len)
    if cowl is not None:
        lid = [f for f in body if f.calc_center_median().y < cowl and f.calc_center_median().z > .70 and abs(f.calc_center_median().x) < .775 and f.normal.z > .25]
        bmesh.ops.split(bm, geom=lid)
        dark = mat(mats, 'steel_dark')
        fender = [f for own in islands(bm) if mats[own[0].material_index].startswith('car_') and len(own) > 900 for f in own
                  if f.calc_center_median().y < cowl + .05 and f.calc_center_median().z > .40]
        line(bm, fender, dark)
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        d, c, mt = hi - lo, (lo + hi) / 2, mats[own[0].material_index]
        front = cowl is not None and c[1] < cowl
        off = False
        if hi[2] < .10:                                  # already on the floor
            off = False
        elif mt.startswith('car_'):
            off = front and len(own) < 900 and c[2] > .66
        elif mt in ('glass', 'glass_dirty', 'paper', 'plastic_red', 'plastic', 'lamp_dead', 'glow_amber'):
            off = True
        elif mt == 'chrome':
            off = not (lo[2] > 1.30 or (abs(c[0]) > .6 and hi[2] < .68 and d.max() < .3))
        elif mt == 'plastic_dark':
            bumper = d[0] > 1.5 and hi[2] < .75 and d[2] < .45 and abs(c[1]) > (.6 if name == 'car_half' else 1.2)
            mirror = abs(c[0]) > .80 and .85 < c[2] < 1.15 and d.max() < .3
            loose = cowl is not None and d.max() < .34 and c[1] < cowl + .55 and lo[2] > .80 and own[0].calc_area() < .02
            off = bumper or mirror or loose
        elif mt == 'void':
            off = front and hi[2] > .72 and d[1] > .4 and abs(c[0]) < .8
        (fall if off else stay).append(own)
    line(bm, [f for own in fall if ragged(own) and mats[own[0].material_index] not in ('glass', 'glass_dirty') for f in own], mat(mats, 'steel_dark'))
    if cowl is not None:
        y = {'car_sedan_wreck': -1.12}.get(name, -1.22)
        stay.append(bring(bm, mats, 'engine_block', place((0, y, .31), .9, z=90)))
    # The new insides belong to whatever they line.
    known = {f for own in stay + fall for f in own}
    rest = [own for own in islands(bm) if own[0] not in known]
    boxes = [span(own) for own in fall]
    for own in rest:
        lo, hi = span(own)
        hit = any(np.abs(lo - a).max() < 1e-3 and np.abs(hi - b).max() < 1e-3 for a, b in boxes)
        (fall if hit else stay).append(own)
    look(put(bm, mats, group(fall, 12), 'broken', name), 'broken_' + name, .5)
    look(put(bm, mats, [flat(stay)], 'wreck', name, False), 'wreck_' + name)


def pylon():
    """Its stone comes away from round the light, and then the top of it comes down."""
    for stage in (1, 2):
        bm, mats = load('ledger_pylon')
        stay, cap = [], []
        for own in islands(bm):
            lo, hi = span(own)
            mt = mats[own[0].material_index]
            if hi[2] < .53:
                stay.append(own)
            elif lo[2] > 3.44:
                (stay if stage == 1 else cap).append(own)
            elif stage == 1 and mt == 'glow_red' and hi[2] - lo[2] > 2:
                stay.append(own)
        strap = [own for own in islands(bm) if mats[own[0].material_index] == 'brass' and span(own)[1][2] - span(own)[0][2] > 2.5]
        for i, own in enumerate(sorted(strap, key=lambda o: tuple((span(o)[0] + span(o)[1]) > 0))):
            z = ((1.15, 9, .9, 2.0) if stage == 1 else (.8, .62, 1.0, .7))[i % 4]
            if z > 4:
                stay.append(own)
                continue
            at = (span(own)[0] + span(own)[1]) / 2
            at[2] = z
            cut(bm, own, at, (.3, .2, 1))
        done = {f for own in stay + cap for f in own}
        for own in islands(bm):
            lo, hi = span(own)
            if own[0] not in done and mats[own[0].material_index] == 'brass' and lo[2] < .55 and .55 < hi[2] < 2.2 and max(hi - lo) < 2.2 and hi[0] - lo[0] < .25:
                stay.append(own)
        obs = put(bm, mats, [flat(stay)], None, None, False)
        m = kit.Model(f'ledger_pylon_{stage}', 'wreck', seed=stage + 4)
        q = lambda z: .40 - (z - .5) * .062
        if stage == 1:
            shaft(m, 'paper_stone', [(.44, q(.5) * 1.12), (.62, .39), (.95, .29), (1.6, .235), (2.3, .20), (3.0, .185), (3.35, .235), (3.52, .24)], 3.3, sides=20, rows=34, rough=.05)
            shaft(m, 'paper_stack', [(.7, .30), (1.2, .27), (2.4, .215), (3.2, .20)], 7.7, sides=16, rows=18, rough=.03)
        else:
            shaft(m, 'paper_stone', [(.44, q(.5) * 1.12), (.66, .40), (1.05, .36), (1.34, .33), (1.46, .20), (1.40, .02)], 5.1, sides=20, rows=18, rough=.07)
            m.box('void', (.05, .62, .80), (0, 0, .92), bevel=0)
            for i in range(9):
                a, r = i * 2.4, m.rng.uniform(.5, .85)
                m.box('paper_stone', (m.rng.uniform(.08, .2), m.rng.uniform(.08, .16), m.rng.uniform(.05, .1)), (math.cos(a) * r, math.sin(a) * r, .05 if r > .66 else .27), rot(x=i * 50, y=i * 31, z=i * 77), bevel=.01)
        obs = with_kit(obs, m)
        save(obs, 'wreck', f'ledger_pylon_{stage}')
        look(obs, f'wreck_ledger_pylon_{stage}')
    lumps('ledger_pylon', ('paper_stone', 'paper_stack'), 11, .80, 3.4, 21)
    # The top, for the second time round.
    bm, mats = load('ledger_pylon')
    under, over = snap(bm, (), [(1.5, .2, .1)])
    saw(bm, .9, random.Random(4))
    over = [own for own in islands(bm) if span(own)[0][2] > 1.2 and mats[own[0].material_index] != 'glow_red']
    look(put(bm, mats, group(over, 12), 'broken', 'ledger_pylon_2'), 'broken_ledger_pylon_2', .4)


def shaft(m, mt, prof, seed, sides=20, rows=30, rough=.05, r=None):
    """Something round that has been shot at. prof: (height, radius) from one end to the other. A radius of next to nothing closes it."""
    L = [0]
    for a, b in zip(prof, prof[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    vs, fs = [], []
    for j in range(rows + 1):
        d = L[-1] * j / rows
        i = max(k for k in range(len(L) - 1) if L[k] <= d + 1e-9)
        t = (d - L[i]) / max(L[i + 1] - L[i], 1e-9)
        z, R = (prof[i][k] + (prof[i + 1][k] - prof[i][k]) * t for k in (0, 1))
        for k in range(sides):
            c, s = math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)
            q = noise.noise(V((c * 1.7, s * 1.7, z * 1.6 + seed))) + .6 * noise.noise(V((c * 4, s * 4, z * 4 + seed)))
            w = R + rough * q * min(1, R / .15)
            vs.append((c * max(w, .012), s * max(w, .012), z + rough * .9 * noise.noise(V((c * 3, s * 3, z * 2 - seed)))))
    for j in range(rows):
        for k in range(sides):
            a, b = j * sides + k, j * sides + (k + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    with m.at((0, 0, 0), r):
        m.add(mt, vs, fs, smooth=False)


def litter(m, n, w, d, z=0.0, big=1.0):
    """Sheets all over the floor."""
    for i in range(n):
        a, r = i * 2.4, math.sqrt((i + .5) / n)
        k = big * m.rng.uniform(.8, 1.25)
        up = i % 7 == 3
        m.sheet('paper' if i % 9 else 'cardboard', .24 * k, .33 * k, (math.cos(a) * r * w / 2, math.sin(a) * r * d / 2, z + .012 + .003 * (i % 6) + (.03 * k if up else 0)),
                rot(z=m.rng.uniform(0, 360), x=m.rng.uniform(-14, 14) if up else 0), curl=.05 * k if up else .006, crumple=.05 * k if up else .008, res=(3, 3))


def torn(m, w, h, at, r, curl, folds=.05, thick=.004, n=8):
    """A big piece of paper off a roll, bent and softly creased, with a ragged edge. Two sided."""
    s = m.rng.random() * 100
    vs, fs, uv = [], [], []
    for side in (0, 1):
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = 2 * i / n - 1, 2 * j / n - 1
                e = 1 - .16 * max(abs(u), abs(v)) ** 8 * (1 + noise.noise(V((u * 3, v * 3, s))))
                x, y = u * w / 2 * e, v * h / 2 * e
                z = curl * (v * v + .3 * u * u) + folds * noise.noise(V((x * 2.6, y * 2.6, s)))
                vs.append((x, y, z - side * thick))
    k = (n + 1) ** 2
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            q = (a, a + 1, a + n + 2, a + n + 1)
            for t, off in ((q, 0), (q[::-1], k)):
                fs.append(tuple(c + off for c in t))
                uv.append([(vs[c][0], vs[c][1]) for c in t])
    with m.at(at, r):
        m.add('paper', vs, fs, uv, smooth=True)


def roll():
    """A ragged one half the size, and then the spindle."""
    down = -1.46
    for stage in (1, 2):
        kit.reset()
        m = kit.Model(f'paper_roll_giant_{stage}', 'wreck', seed=stage)
        R, W = ((.93, 2.06), (.40, 1.25))[stage - 1]
        z = down + (R if stage == 1 else .33)
        n = 48
        with m.at((0, 0, z), rot(z=0 if stage == 1 else 7)):
            turn = [R * (1 + .10 * noise.noise(V((math.cos(i / n * 6.283) * 1.4, math.sin(i / n * 6.283) * 1.4, stage * 5.0)))) - R * .10 * ((i * 5 // n) % 3) * .5 for i in range(n)]
            xs = [-W / 2 + W * j / 8 for j in range(9)]
            vs, fs = [], []
            for j, x in enumerate(xs):
                for i in range(n):
                    a = 2 * math.pi * i / n
                    e = .05 * noise.noise(V((x * 3, math.cos(a) * 3, math.sin(a) * 3 + stage)))
                    r = turn[i] + e * (1 if stage == 1 else .5)
                    side = .10 * noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, x))) if j in (0, 8) else 0
                    vs.append((x + side, math.cos(a) * r, math.sin(a) * r))
            for j in range(8):
                for i in range(n):
                    p, q = j * n + i, j * n + (i + 1) % n
                    fs.append((p, p + n, q + n, q))
            m.add('paper', vs, fs, smooth=False)
            for s, j in ((-1, 0), (1, 8)):          # the ends, in rings
                rim = vs[j * n:(j + 1) * n]
                vv, ff = list(rim), []
                for k, t in enumerate((.86, .85, .62, .61, .34)):
                    for i, p in enumerate(rim):
                        vv.append((s * (W / 2 - (.03, .0, .02, -.02, .0)[k]), p[1] * t, p[2] * t))
                for k in range(5):
                    for i in range(n):
                        p, q = k * n + i, k * n + (i + 1) % n
                        ff.append((p, q, q + n, p + n) if s > 0 else (p, p + n, q + n, q))
                m.add('paper_stack', vv, ff, smooth=False)
                rr = kit.rot(y=90 * s)
                m.lathe('cardboard', [(.30, 0), (.30, 1.13), (.24, 1.13), (.24, .9)], r=rr, sides=26, caps=False)
                m.lathe('brass', [(.245, 1.10), (.245, 1.16), (.225, 1.175), (.14, 1.18), (.13, 1.24), (.10, 1.25), (.10, 1.44), (.085, 1.45), (0, 1.45)], r=rr, sides=22)
            for i in range(9 if stage == 1 else 5):   # torn and hanging off it
                a = i * 2.4 + stage
                torn(m, .8 * (R + .15), .62 * (R + .15), ((i % 3 - 1) * W * .30, math.cos(a) * R * 1.03, math.sin(a) * R * 1.03),
                     rot(x=math.degrees(a) + 90 + m.rng.uniform(-26, 26), y=m.rng.uniform(-9, 9)), -.12 * R)
        litter(m, 22 if stage == 1 else 46, 3.0, 2.8 if stage == 1 else 3.0, down, 1.7)
        obs = with_kit([], m)
        save(obs, 'wreck', f'paper_roll_giant_{stage}')
        look(obs, f'wreck_paper_roll_giant_{stage}')
    kit.reset()
    m = kit.Model('paper_roll_giant', 'broken', seed=8)
    for i in range(14):
        a, x = i * 2.4, ((i * .618) % 1 - .5) * 1.7
        r = (1.48, 1.15)[i % 2]
        at = (x, math.cos(a) * r, math.sin(a) * r)
        k = 1.25 - .045 * i
        with m.part(f'p{i:02d}', pivot=at):
            torn(m, 1.15 * k, .95 * k, at, rot(x=math.degrees(a) + 90) @ rot(z=m.rng.uniform(-25, 25)), -.20 * k, .08, .02 if i < 4 else .004)
    pieces(m, 'paper_roll_giant')


def pieces(m, name):
    """Parts of a kit model as loose pieces, biggest first."""
    m.finish(ground=False, export=False)
    obs = [o for n, o in m.objects.items() if n != m.name]     # each on its own, with nothing above it
    for o in obs:
        at = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = at
    save(sorted(obs, key=lambda o: -o.dimensions.length), 'broken', name)
    if m.name in m.objects:
        del m.objects[m.name]
    look(obs, 'broken_' + name)


def heap(name, n, w, d, sheets, y=0.0, keep=0.0):
    """Paper goes everywhere. keep: how much of a tall one is still a heap."""
    bm, mats = load(name)
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        c, size = (lo + hi) / 2, (hi - lo).max()
        if size > 1.25:                                    # the mound under it all
            continue
        (stay if hi[2] < keep or (size < .5 and hi[2] < .07 and own[0].material_index >= 0) else fall).append(own)
    put(bm, mats, group(fall, n), 'broken', name)
    look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_' + name, .3)
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o)
    obs = put(bm, mats, [flat(stay)], None, None, False) if stay else []
    m = kit.Model(name, 'wreck', seed=n)
    with m.at((0, y, 0)):
        litter(m, sheets, w, d)
    obs = with_kit(obs, m)
    save(obs, 'wreck', name)
    look(obs, 'wreck_' + name)


def adder():
    """A calculating machine with its lid off, and what was turning inside."""
    bm, mats = load('calculator_engine')
    under, over = snap(bm, (-1.05, .55), [(1.42, -.35, .1), (.80, .10, .28), (1.25, .40, -.1)], mat(mats, 'steel_dark'))
    under = [own for own in under if mats[own[0].material_index] != 'glow_red' and not (mats[own[0].material_index] in ('paper', 'plastic', 'plastic_red') and span(own)[0][2] > .5)]
    line(bm, [f for own in under if ragged(own) for f in own], mat(mats, 'steel_dark'))
    known = {f for own in under + over for f in own}
    under += [own for own in islands(bm) if own[0] not in known]
    for x, y, z, k, a, t in ((-.62, -.05, .92, .80, 10, 0), (.10, .18, .78, .95, -14, 24), (.42, -.28, .84, .55, 80, 12), (-1.30, -.1, 1.02, .62, 4, -8), (1.05, .12, .98, .72, 22, 10)):
        under.append(bring(bm, mats, 'brass_gear_s', place((x, y, z), k, z=a, x=t), .3))
    obs = put(bm, mats, [flat(under)], None, None, False)
    m = kit.Model('calculator_engine', 'wreck', seed=3)
    litter(m, 18, 3.9, 3.4, 0, 1.0)
    for i in range(7):
        m.tube(('plastic_red', 'rubber')[i % 2], [(-1.2 + i * .42, .3, .7), (-1.1 + i * .42, .0, 1.15 + .1 * (i % 3)), (-1.0 + i * .45, -.45, .95), (-1.0 + i * .47, -.75, .62)], .013, sides=5, res=4)
    obs = with_kit(obs, m)
    save(obs, 'wreck', 'calculator_engine')
    look(obs, 'wreck_calculator_engine')
    # What flies: its upper works, and three gears more.
    bm, mats = load('calculator_engine')
    under, over = snap(bm, (-1.05, .55), [(1.42, -.35, .1), (.80, .10, .28), (1.25, .40, -.1)], mat(mats, 'steel_dark'))
    line(bm, [f for own in over if ragged(own) for f in own], mat(mats, 'steel_dark'))
    top = [own for own in islands(bm) if (span(own)[0][2] + span(own)[1][2]) / 2 > .85 and mats[own[0].material_index] != 'void']
    sets = group(top, 13)
    for x, z, k in ((-1.2, 1.6, .7), (.2, 1.7, .9), (1.2, 1.5, .55)):
        sets.append(bring(bm, mats, 'brass_gear_s', place((x, -.2, z), k, x=20), .3))
    look(put(bm, mats, sorted(sets, key=lambda fs: -np.prod(np.maximum(span(fs)[1] - span(fs)[0], .02))), 'broken', 'calculator_engine'), 'broken_calculator_engine', .4)


def organ():
    """Every pipe breaks off at a height of its own."""
    bm, mats = load('organ_pipes')
    rng = random.Random(6)
    dark = mat(mats, 'void')
    for own in islands(bm):
        lo, hi = span(own)
        if hi[2] - lo[2] > 1.6 and lo[2] > 1.1:
            c = (lo + hi) / 2
            h = 1.30 + rng.choice((.35, .55, .8, 1.15, 1.7, 2.3)) * rng.uniform(.8, 1.15)
            cut(bm, own, (c[0], c[1], h), (rng.uniform(-.7, .7), rng.uniform(-.5, .5), 1), dark)
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        thin = max(hi[0] - lo[0], hi[1] - lo[1]) < .7
        (stay if hi[2] < 1.36 or (lo[2] < 1.36 and thin) or (lo[2] < 1.75 and hi[2] < 2.2 and (hi - lo).max() < .5) else fall).append(own)
    put(bm, mats, group(fall, 31), 'broken', 'organ_pipes')     # every pipe by itself
    look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_organ_pipes', .2)
    look(put(bm, mats, [flat(stay)], 'wreck', 'organ_pipes', False), 'wreck_organ_pipes')


def counter():
    """The front and the middle of it, and then nearly all of it."""
    for stage in (1, 2):
        bm, mats = load('reception_counter')
        raw = mat(mats, 'cardboard')
        across, one, two = (-.95, .62), [(9, 0, 0), (.70, .12, .1), (9, 0, 0)], [(.42, -.22, .1), (.22, .1, .1), (.38, .25, -.1)]
        under, over = snap(bm, across, one, raw)
        off = lambda own: mats[own[0].material_index] in ('paint_white', 'paint_red', 'plastic_red', 'lamp_white', 'glow_cyan', 'glow_green', 'glow_red', 'paper', 'paper_stack', 'plastic', 'brass', 'steel', 'plastic_dark', 'rubber') and (span(own)[0][1] + span(own)[1][1]) / 2 < .2
        ones = [own for own in under if not off(own)]
        gone = over + [own for own in under if off(own)]
        if stage == 1:
            line(bm, [f for own in ones if ragged(own) for f in own], raw)
            known = {f for own in ones + gone for f in own}
            ones += [own for own in islands(bm) if own[0] not in known]
            put(bm, mats, group(gone, 12), 'broken', 'reception_counter')
            look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_reception_counter', .3)
            look(put(bm, mats, [flat(ones)], 'wreck', 'reception_counter_1', False), 'wreck_reception_counter_1')
            continue
        bmesh.ops.delete(bm, geom=flat(gone), context='FACES')
        under, over = snap(bm, across, two, raw)
        line(bm, [f for own in under if ragged(own) for f in own], raw)
        known = {f for own in under + over for f in own}
        under += [own for own in islands(bm) if own[0] not in known]
        saw(bm, 1.0, random.Random(3))
        over = [own for own in islands(bm) if (span(own)[0][2] + span(own)[1][2]) / 2 > .5]
        put(bm, mats, group(over, 12), 'broken', 'reception_counter_2')
        look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_reception_counter_2', .3)
        bm, mats = load('reception_counter')
        raw = mat(mats, 'cardboard')
        under, over = snap(bm, across, one, raw)
        bmesh.ops.delete(bm, geom=flat(over + [own for own in under if off(own)]), context='FACES')
        under, over = snap(bm, across, two, raw)
        bmesh.ops.delete(bm, geom=flat(over), context='FACES')
        line(bm, [f for own in islands(bm) if ragged(own) for f in own], raw)
        obs = put(bm, mats, [bm.faces[:]], None, None, False)
        m = kit.Model('reception_counter_2', 'wreck', seed=2)
        for i in range(12):
            a = i * 2.4
            m.box(('walnut', 'paint_white', 'cardboard')[i % 3], (m.rng.uniform(.2, .6), m.rng.uniform(.06, .2), .03), (math.cos(a) * 1.9 * m.rng.random(), -.1 + math.sin(a) * .75, .03 + .02 * (i % 3)), rot(z=i * 47, x=m.rng.uniform(-8, 8)), bevel=.003)
        obs = with_kit(obs, m)
        save(obs, 'wreck', 'reception_counter_2')
        look(obs, 'wreck_reception_counter_2')


def tubes():
    """The glass, and whatever was in it."""
    bm, mats = load('tube_station')
    rng = random.Random(2)
    for z in (1.86, 2.4, 3.0, 3.6, 4.12):
        n = (rng.uniform(-.6, .6), rng.uniform(-.6, .6), 1)
        for own in islands(bm):
            if mats[own[0].material_index] == 'glass' and span(own)[0][2] < z - .1 and span(own)[1][2] > z + .1:
                geom = list({v for f in own for v in f.verts}) + list({e for f in own for e in f.edges}) + own
                r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, -.19, z), plane_no=V(n).normalized(), dist=1e-5)
                bmesh.ops.split_edges(bm, edges=[e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        mt, c = mats[own[0].material_index], (lo + hi) / 2
        pod = abs(c[0]) < .09 and c[1] < -.12 and .95 < c[2] < 1.42 and mt not in ('brass_dark',)
        door = c[1] < -.22 and c[0] < -.06
        off = (mt == 'glass' and 1.8 < c[2] < 4.15) or pod or door
        (fall if off else stay).append(own)
    put(bm, mats, group(fall, 7), 'broken', 'tube_station')
    look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_tube_station', .2)
    look(put(bm, mats, [flat(stay)], 'wreck', 'tube_station', False), 'wreck_tube_station')


def generator():
    """Its tank and its panel come off the frame, and it has been on fire."""
    bm, mats = load('generator')
    stay, fall = [], []
    for own in islands(bm):
        lo, hi = span(own)
        mt, c = mats[own[0].material_index], (lo + hi) / 2
        on = mt in ('steel_dark', 'rust', 'rubber', 'void') and not (c[1] < -.2 and (hi - lo).max() < .3) or (mt == 'paint_black' and (hi - lo)[0] > .7)
        (stay if on else fall).append(own)
    put(bm, mats, group(fall, 7), 'broken', 'generator')
    look([o for o in bpy.context.scene.objects if o.type == 'MESH'], 'broken_generator', .5)
    stay.append(bring(bm, mats, 'engine_block', place((.02, .02, .16), .42), .5))
    for own in stay:
        if mats[own[0].material_index] in ('steel_dark', 'steel') and own[0].index % 3 == 0:
            for f in own:
                f.material_index = mat(mats, 'rust')
    look(put(bm, mats, [flat(stay)], 'wreck', 'generator', False), 'wreck_generator')


def drums():
    """Blown open. Each one tears across."""
    bm, mats = load('drum_cluster')
    bmesh.ops.delete(bm, geom=[f for own in islands(bm) if mats[own[0].material_index] == 'char_cold' for f in own], context='FACES')
    saw(bm, .80, random.Random(12))
    for v in bm.verts:
        d = noise.noise_vector(v.co * 3.1)
        v.co += V((d.x, d.y, d.z * .5)) * .10
    look(put(bm, mats, group(islands(bm), 8), 'broken', 'drum_cluster'), 'broken_drum_cluster', .4)


JOBS = {n: (lambda n=n: broken(n)) for n in PIECES}
JOBS['archive_shelf'] = shelf
JOBS['pigeonholes'] = lambda: stand('pigeonholes', lambda lo, hi, mt: mt not in STUFF, 8)
JOBS['card_catalogue'] = lambda: stand('card_catalogue', lambda lo, hi, mt: (hi - lo).max() > .55 or (mt == 'void') or (mt in ('walnut', 'brass') and (int(lo[0] * 9) + int(lo[2] * 11)) % 3 > 0), 9)
JOBS['pallet_racking'] = lambda: stand('pallet_racking', lambda lo, hi, mt: mt in ('paint_dark', 'steel_dark', 'paint_yellow', 'hazard') and (hi - lo).max() > .06, 11)
JOBS['paper_column'] = lambda: stand('paper_column', lambda lo, hi, mt: hi[2] < 1.15, 14)
JOBS['marble_column'] = lambda: (column(1), column(2), lumps('marble_column', ('marble_black', 'concrete'), 11, .8, 4.6, 5))
JOBS.update({n: (lambda n=n: car(n)) for n in ('car_sedan_wreck', 'car_hatch_wreck', 'car_wagon_wreck', 'car_half')})
JOBS.update({'ledger_pylon': pylon, 'paper_roll_giant': roll, 'calculator_engine': adder, 'organ_pipes': organ, 'reception_counter': counter, 'tube_station': tubes, 'generator': generator, 'drum_cluster': drums})
JOBS['paper_stalagmite'] = lambda: heap('paper_stalagmite', 12, 2.4, 2.4, 30, keep=.62)
JOBS['paper_pile_a'] = lambda: heap('paper_pile_a', 6, .9, .9, 9)
JOBS['paper_pile_b'] = lambda: heap('paper_pile_b', 8, 1.7, 1.6, 18)
JOBS['paper_pile_c'] = lambda: heap('paper_pile_c', 10, 2.9, 2.6, 34)
JOBS['paper_drift'] = lambda: heap('paper_drift', 12, 3.3, 1.7, 40, y=-.75)
JOBS['pillar'] = lambda: lumps('pillar', ('drywall', 'concrete'), 10, .6, 3.0, 9)

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SHOTS = None
if '--shots' in a:
    i = a.index('--shots')
    SHOTS = a[i + 1]
    del a[i:i + 2]
    os.makedirs(SHOTS, exist_ok=True)
for name in a or JOBS:
    JOBS[name]()
