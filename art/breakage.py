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
    'desk_clutter_a': (8, 9), 'desk_clutter_b': (8, 9), 'desk_clutter_c': (8, 9), 'chandelier': (13, 9),
}
HOLLOW = {'desk_lamp', 'potted_plant', 'trash_bin'}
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


def saw(bm, longest, rng, depth=0):
    """Cuts every long board across, a little crooked, and closes the ends."""
    cut = False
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
        geom = list({v for f in own for v in f.verts}) + list({e for f in own for e in f.edges}) + own
        mi = own[0].material_index
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=at, plane_no=n.normalized(), dist=1e-5)
        edges = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if not edges:
            continue
        sp = bmesh.ops.split_edges(bm, edges=edges)
        for side in {e for e in sp['edges'] if e.is_valid}, :
            close(bm, side, mi, k)
        cut = True
    if cut and depth < 3:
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
    return save(obs, folder, name)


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


def broken(name):
    n, longest = PIECES[name]
    bm, mats = load(name)
    saw(bm, longest, random.Random(sum(map(ord, name))))
    if name in HOLLOW:                  # what was in it has gone, so the inside shows
        open_ = [f for own in islands(bm) if any(e.is_boundary for f in own for e in f.edges) for f in own]
        two = bmesh.ops.duplicate(bm, geom=open_ + list({e for f in open_ for e in f.edges}) + list({v for f in open_ for v in f.verts}))
        bmesh.ops.reverse_faces(bm, faces=[g for g in two['geom'] if isinstance(g, bmesh.types.BMFace)])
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


JOBS = {n: (lambda n=n: broken(n)) for n in PIECES}
JOBS['archive_shelf'] = shelf
JOBS['pigeonholes'] = lambda: stand('pigeonholes', lambda lo, hi, mt: mt not in STUFF, 8)
JOBS['card_catalogue'] = lambda: stand('card_catalogue', lambda lo, hi, mt: (hi - lo).max() > .55 or (mt == 'void') or (mt in ('walnut', 'brass') and (int(lo[0] * 9) + int(lo[2] * 11)) % 3 > 0), 9)
JOBS['pallet_racking'] = lambda: stand('pallet_racking', lambda lo, hi, mt: mt in ('paint_dark', 'steel_dark', 'paint_yellow', 'hazard') and (hi - lo).max() > .06, 11)
JOBS['paper_column'] = lambda: stand('paper_column', lambda lo, hi, mt: hi[2] < 1.15, 14)
JOBS['marble_column'] = lambda: (column(1), column(2), lumps('marble_column', ('marble_black', 'concrete'), 11, .8, 4.6, 5))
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
