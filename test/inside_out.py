"""Looks at every model from all round and finds surfaces that would be seen from behind. The engine does not draw
those, so they show up in the game as holes, or as the inside of the far wall.

  Blender -b --factory-startup -P test/inside_out.py -- folder [folder ...] [views=60] [rays=60]
"""
import bpy, sys, os, glob, math
import numpy as np
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'models')
BOTH = {'grate'}            # drawn from both sides on purpose
args = sys.argv[sys.argv.index('--') + 1:]
opt = dict(a.split('=') for a in args if '=' in a)
views, rays = int(opt.get('views', 60)), int(opt.get('rays', 60))
bad = seen = 0
for d in [a for a in args if '=' not in a]:
    low = -10 if d == 'props' else -35          # nobody gets under the furniture
    for f in sorted(glob.glob(os.path.join(ROOT, d, '*.glb'))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f)
        vs, fs, who = [], [], []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith('hand_'):     # the open ends of the sleeves are behind the player
                continue
            me = o.data
            me.calc_loop_triangles()
            k = len(vs)
            vs += [o.matrix_world @ v.co for v in me.vertices]
            for t in me.loop_triangles:
                fs.append([k + i for i in t.vertices])
                who.append((o.name, me.materials[t.material_index].name.split('.')[0] if me.materials else ''))
        tree = BVHTree.FromPolygons(vs, fs)
        P = np.array(vs)
        lo, hi = P.min(0), P.max(0)
        mid, R = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2
        seen += 1
        hits, wrong = 0, Counter()
        for i in range(views):
            el = math.radians(low + (80 - low) * ((i * .618034) % 1))
            az = i * 2.399963
            n = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
            u = np.cross(n, [0, 0, 1]); u /= np.linalg.norm(u)
            v = np.cross(u, n)
            q = (P - mid)
            a0, a1, b0, b1 = (q @ u).min(), (q @ u).max(), (q @ v).min(), (q @ v).max()
            for ia in range(rays):
                for ib in range(rays):
                    at = mid + n * R * 2.2 + u * (a0 + (a1 - a0) * (ia + .5) / rays) + v * (b0 + (b1 - b0) * (ib + .5) / rays)
                    for _ in range(6):
                        loc, nr, ix, _d = tree.ray_cast(Vector(at), Vector(-n))
                        if ix is None:
                            break
                        hits += 1
                        if nr @ Vector(n) < -.05 and who[ix][1] not in BOTH and not who[ix][1].startswith('glass'):
                            # Thin things have a second side lying in the same place.
                            if not any(q[1] @ Vector(n) > .02 for q in tree.find_nearest_range(loc, 4e-4)):
                                wrong[who[ix]] += 1
                        if not who[ix][1].startswith('glass'):
                            break
                        at = np.array(loc) - n * 1e-4
        tot = sum(wrong.values())
        if tot > hits * .015:       # a sliver at a rim does not show
            bad += 1
            print('  SEEN FROM BEHIND  %-32s %5.1f%%   %s' % (d + '/' + os.path.basename(f)[:-4], 100 * tot / hits, ', '.join('%s %s %.1f%%' % (a, b, 100 * c / hits) for (a, b), c in wrong.most_common(5) if c > hits * .0005)))
print('MODELS %d looked at, %d with surfaces seen from behind  (%s)' % (seen, bad, ' '.join(args)))
