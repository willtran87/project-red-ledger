"""Chapter II, the flooded salvage hall.  Blender -b --factory-startup -P art/props_plant.py -- [--shots DIR] [name ...]"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contextlib import contextmanager
import kit
from kit import rot, V, noise
from props_office import (FRONT, BACK, LEFT, RIGHT, solid, loft, sweep, rrect, rect, frame, cushion, quads, lines, studs, keys, mark, ream,
                          pile, form, castor, bar, balled, leaf_on, bundle)

P = {}


def prop(f):
    P[f.__name__] = f
    return f


# ---- damage
@contextmanager
def bent(m, warp):
    """Everything made inside goes through warp(point) -> point, in model space."""
    old = m.add

    def add(mat, verts, faces, *a, **k):
        inv = m.xf.inverted()
        old(mat, [inv @ V(warp(m.xf @ V(v))) for v in verts], faces, *a, **k)
    m.add = add
    yield m
    m.add = old


def skin(m, mat, G, out, smooth=True, both=False, crease=None, **k):
    """A sheet of metal through a grid of points, facing roughly along out. crease(p) says where it is crumpled and so flat shaded."""
    ni, nj = len(G), len(G[0])
    vs = [V(p) for row in G for p in row]
    fs = [(i * nj + j, (i + 1) * nj + j, (i + 1) * nj + j + 1, i * nj + j + 1) for i in range(ni - 1) for j in range(nj - 1)]
    s = V((0, 0, 0))
    for f in fs:
        s += (vs[f[1]] - vs[f[0]]).cross(vs[f[3]] - vs[f[0]])
    if s.dot(V(out)) < 0:
        fs = [tuple(reversed(f)) for f in fs]
    if crease:
        a = [f for f in fs if not crease(sum((vs[i] for i in f), V((0, 0, 0))) / 4)]
        b = [f for f in fs if f not in set(a)]
        if a:
            m.add(mat, vs, a, smooth=smooth, **k)
        # Crumpled faces are folded along alternate diagonals.
        t = []
        for n, f in enumerate(b):
            t += [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if (n + n // max(nj - 1, 1)) % 2 else [(f[0], f[1], f[3]), (f[1], f[2], f[3])]
        if t:
            m.add(mat, vs, t, smooth=False, **k)
    else:
        m.add(mat, vs, fs, smooth=smooth, **k)
    if both:
        m.add(mat, vs, [tuple(reversed(f)) for f in fs], smooth=smooth, **k)


def ribbon(m, mat, pts, w, out, lift=.002, **k):
    """A flat strip along points, facing out (a vector, or a function of the point)."""
    P2 = [V(p) for p in pts]
    vs = []
    for i, p in enumerate(P2):
        d = (P2[min(i + 1, len(P2) - 1)] - P2[max(i - 1, 0)]).normalized()
        n = V(out(p) if callable(out) else out).normalized()
        s = d.cross(n).normalized() * w / 2
        vs += [p + n * lift - s, p + n * lift + s]
    m.add(mat, vs, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(len(P2) - 1)], **k)


def cracks(m, at, cu, cv, n=10, seed=0, rings=2, w=.0022, mat='plastic', reach=1.0):
    """A web of cracks on a glass surface at(u, v) -> (point, normal)."""
    R = kit.random.Random(seed)
    spokes = []
    for i in range(n):
        a = 2 * math.pi * (i + R.uniform(-.3, .3)) / n
        L = R.uniform(.35, .95) * reach
        pts, u, v = [], cu, cv
        for j in range(6):
            if not (0.01 < u < .99 and .01 < v < .99):
                break
            pts.append((u, v))
            a += R.uniform(-.28, .28)
            u, v = u + math.cos(a) * L / 6, v + math.sin(a) * L / 6 * 1.6
        spokes.append(pts)
        if len(pts) > 1:
            q = [at(*p) for p in pts]
            ribbon(m, mat, [p for p, _ in q], w, q[0][1], lift=.003)
    for r in range(1, rings + 1):
        for i in range(n):
            a, b = spokes[i], spokes[(i + 1) % n]
            if len(a) > r and len(b) > r and R.random() < .8:
                p, q = at(*a[r]), at(*b[r])
                ribbon(m, mat, [p[0], q[0]], w * .8, p[1], lift=.003)


# ---- cars
def lerp_table(T):
    def f(y):
        if y <= T[0][0]:
            return T[0][1]
        for (a, p), (b, q) in zip(T, T[1:]):
            if y <= b:
                return p + (q - p) * (y - a) / (b - a)
        return T[-1][1]
    return f


SEDAN = dict(L=4.55, fa=-1.36, ra=1.33, cowl=-.86, rf=-.24, rr=.86, cb=1.34, roof=1.40, posts=(.13,), q=(.92, .80), style='sedan',
             top=[(-2.275, .70), (-2.1, .75), (-.86, .91), (0, .935), (1.34, .955), (2.15, .945), (2.275, .91)])
HATCH = dict(L=3.80, fa=-1.13, ra=1.13, cowl=-.70, rf=-.12, rr=1.18, cb=1.66, roof=1.39, posts=(.36,), q=(1.16, 1.02), style='hatch',
             top=[(-1.90, .72), (-1.75, .77), (-.70, .92), (.3, .945), (1.66, .97), (1.90, .94)])
WAGON = dict(L=4.65, fa=-1.36, ra=1.33, cowl=-.86, rf=-.24, rr=1.98, cb=2.18, roof=1.42, posts=(.13, 1.02), q=(1.98, 1.86), style='wagon',
             top=[(-2.325, .70), (-2.1, .75), (-.86, .91), (0, .935), (1.4, .95), (2.18, .955), (2.325, .92)])


def car(m, S, paint, warp, crease=None, glass=(1, 1, 1, 1), hits=((.45, .5),), lamps=(1, 1), cut=None, flat=(1, 1, 1, 1), wheels=(1, 1, 1, 1),
        wells=None, tag=True, hood=(14, 8), lot='0412', when='NEXT MARCH', hubs=(1, 1, 1, 0), mirrors=(1, 1), bumpers=(1, 1), detail=1.0, steer=0):
    """A boxy car of no particular make, nose towards -Y. warp is the accident.
    glass: windscreen, back window, left side, right side; 1 whole, .5 cracked badly, 0 gone. cut: keep only what is behind this y."""
    W, L, card = .86, S['L'], None
    nose, tail = -L / 2, L / 2
    T = lerp_table(S['top'])
    sill, r0, hub = .22, .355, .30

    def X(y, z):
        t = (z - sill) / (T(y) - sill)
        x = W - .055 * max(0, .28 - t) / .28 - .035 * max(0, t - .62) / .38 + (.007 if .60 < t < .72 else 0)
        e = max(0, (abs(y) - (L / 2 - .7)) / .7)
        return x - .085 * e * e

    y0 = nose + .07 if cut is None else cut
    y1 = tail - .06
    # Columns of the flank: denser over the wheels.
    cols = []
    n = int(30 * min(detail, 1.2))
    arches = [a for a in (S['fa'], S['ra']) if cut is None or a > cut + r0]
    lim = math.radians(-14)
    span = r0 * math.cos(lim)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        if all(abs(y - a) > span + .03 for a in arches):
            cols.append((y, sill))
    for a in arches:
        for i in range(13):
            t = lim + (math.pi - 2 * lim) * i / 12
            cols.append((a - r0 * math.cos(t), max(hub + r0 * math.sin(t), sill)))
    cols.sort()
    with bent(m, warp):
        rows = (0, .16, .34, .52, .60, .66, .72, .86, 1)
        for s in (-1, 1):
            G = []
            for y, b in cols:
                G.append([(s * X(y, b + (T(y) - b) * v), y, b + (T(y) - b) * v) for v in rows] + [(s * (X(y, T(y)) - .045), y, T(y) + .014)])
            skin(m, paint, G, (s, 0, 0), crease=crease)
            # Inside of the door, for looking in through the far window.
            ya = max(S['cowl'] - .05, y0)
            skin(m, 'plastic_dark', [[(s * (X(y, z) - .12), y, z) for z in (.30, .60, T(y) + .01)] for y in [ya + (S['cb'] - .05 - ya) * i / 6 for i in range(7)]], (-s, 0, 0))
            for a in arches:
                m.tube(paint, [(s * (X(a - r0 * math.cos(t), max(hub + r0 * math.sin(t), sill)) + .004), a - r0 * math.cos(t), max(hub + r0 * math.sin(t), sill)) for t in [lim + (math.pi - 2 * lim) * i / 10 for i in range(11)]], .014, sides=5, smooth_path=False)
                # The well behind the wheel.
                m.lathe('void', [(r0 + .01, .0), (r0 + .01, -.36), (0, -.36)][::1], (s * (W - .035), a, hub), RIGHT if s > 0 else LEFT, sides=14, caps=False)
            # Seams round the doors, sill, filler flap.
            o = V((s, 0, 0))
            on = lambda y, z: (s * X(y, z), y, z)
            ys = [y for y in (S['cowl'] + .10,) + S['posts'][:1] if cut is None or y > cut]
            for y in ys:
                ribbon(m, 'void', [on(y, .25 + (T(y) - .25) * v) for v in (0, .2, .4, .62, .72, 1)], .011, o)
            if S['style'] != 'hatch':
                a, q = S['ra'], S['posts'][1] if len(S['posts']) > 1 else S['q'][0]
                ribbon(m, 'void', [on(a - span - .06, .25), on(a - span - .05, .38), on(a - .30, .58), on(a - .22, .68), on(q, T(q))], .011, o)
            d0, d1 = (max(S['cowl'] + .1, y0 + .02), S['ra'] - span - .06)
            ribbon(m, 'void', [on(d0 + (d1 - d0) * i / 5, .25) for i in range(6)], .011, o)
            ye, yb = (S['fa'] + span + .05 if cut is None else cut + .03), S['ra'] - span - .05
            m.tube('rubber', [V(on(ye + (yb - ye) * i / 8, .53)) + o * .004 for i in range(9)], .022, sides=6, smooth_path=False)
            m.box('plastic_dark', (.05, yb - ye, .09), (s * (W - .075), (ye + yb) / 2, .215), bevel=0)
            for y in ([S['posts'][0] - .13] if cut is None else []) + ([S['q'][0] - .10] if S['style'] != 'hatch' else []):
                if len(S['posts']) > 1 and y > S['posts'][1]:
                    y = S['posts'][1] - .12
                m.box('plastic_dark', (.022, .17, .035), (s * (X(y, .79) + .003), y, .80), bevel=.004)
                m.box('chrome', (.02, .13, .014), (s * (X(y, .79) + .016), y, .805), bevel=0)
            y = S['ra'] + .42
            if s > 0:
                ribbon(m, 'void', [on(y + a, z) for a, z in ((-.07, .70), (.07, .70), (.07, .84), (-.07, .84), (-.07, .70))], .007, o)
        # Bonnet and boot.
        def lid(ya, yb, nx, ny, crown=.028):
            return [[(x * (X(y, T(y)) - .045), y, T(y) + .014 + crown * (1 - x * x) * min(1, (yb - y) * 6 + .4)) for x in [2 * i / nx - 1 for i in range(nx + 1)]] for y in [ya + (yb - ya) * j / ny for j in range(ny + 1)]]
        if cut is None:
            skin(m, paint, lid(y0, S['cowl'] + .02, *hood), (0, 0, 1), crease=crease)
            for x in (-.70, .70):
                ribbon(m, 'void', [(x * (X(y, T(y)) / W), y, T(y) + .014 + .028 * (1 - (x / W) ** 2) + .002) for y in [y0 + .08 + (S['cowl'] - .02 - y0 - .08) * i / 9 for i in range(10)]], .011, (0, 0, 1))
            m.box('plastic_dark', (1.36, .13, .02), (0, S['cowl'] - .005, T(S['cowl']) + .035), bevel=0)
            m.box('paint_black', (1.36, S['cowl'] - nose - .5, .34), (0, (S['cowl'] + nose + .5) / 2, .52), bevel=0)
        skin(m, paint, lid(S['cb'] - .02, y1, 10, 5 if S['style'] == 'sedan' else 2, .018), (0, 0, 1), crease=crease)
        if S['style'] == 'sedan':
            for x in (-.68, .68):
                ribbon(m, 'void', [(x, y, T(y) + .024) for y in (S['cb'] + .03, (S['cb'] + y1) / 2, y1)], .011, (0, 0, 1))

        # Nose and tail.
        def fascia(ye, s, nx, crown):
            G = []
            for i in range(nx + 1):
                u = 2 * i / nx - 1
                q = []
                for v in (0, .2, .45, .75, 1):
                    y = ye - s * .065
                    z = sill + (T(y) - sill) * v
                    q.append((u * X(y, z), y + s * .065 * (1 - u ** 4), z))
                y = nose + .07 if s < 0 else tail - .06
                q.append((u * (X(y, T(y)) - .045), y, T(y) + .014 + crown * (1 - u * u)))
                G.append(q)
            return G
        if cut is None:
            skin(m, paint, fascia(nose, -1, hood[0], .028), (0, -1, 0), crease=crease)
            m.box('void', (.86, .02, .13), (0, nose - .004, .615), bevel=0)
            for i in range(4):
                m.box('chrome', (.86, .014, .012), (0, nose - .018, .565 + i * .034), bevel=0)
            m.box('chrome', (.07, .02, .07), (0, nose - .022, .615), rot(y=45), bevel=.004)
            for s, lit in zip((-1, 1), lamps):
                with m.at((s * .575, nose + .004, .615), rot(z=s * 5)):
                    m.box('chrome', (.27, .03, .145), (0, 0, 0), bevel=.004)
                    if lit:
                        m.box('lamp_dead', (.235, .02, .115), (0, -.012, 0), bevel=.006)
                        m.box('glass', (.25, .012, .125), (0, -.026, 0), bevel=.004)
                    else:
                        m.box('void', (.235, .02, .115), (0, -.007, 0), bevel=0)
                        for q in ((-.08, .02, 30), (.06, -.03, -50), (.02, .035, 10)):
                            m.prism('glass_dirty', [(-.03, 0), (.03, -.01), (.0, .05)], .004, (q[0], -.024, q[1]), rot(y=q[2]), bevel=0)
                m.box('glow_amber', (.07, .06, .11), (s * .755, nose + .045, .615), rot(z=s * 28), bevel=.005, emit=.02)
        skin(m, paint, fascia(tail, 1, 10, .018 * .4), (0, 1, 0), crease=crease)
        zt = .73
        for s in (-1, 1):
            with m.at((s * .59, tail - .004, zt), rot(z=-s * 5)):
                m.box('plastic_red', (.34, .03, .15), (0, 0, 0), bevel=.006)
                m.box('glow_amber', (.10, .02, .06), (s * .10, .012, -.035), bevel=0, emit=.02)
                m.box('lamp_dead', (.10, .02, .06), (-s * .11, .012, -.035), bevel=0)
                quads(m, 'plastic_dark', [(-.055, 0, .006, .15), (.055, 0, .006, .15), (0, 0, .34, .006)], (0, .0235, 0), rot(z=180))
        m.box('plastic_dark', (.46, .012, .13), (0, tail + .002, zt - .02), bevel=0)
        m.box('plastic', (.36, .008, .10), (0, tail + .010, zt - .02), bevel=.002)
        m.text('plastic_dark', 'RLM ' + lot, .052, (0, tail + .0145, zt - .02), rot(z=180), depth=0)
        m.text('chrome', 'CLEMENCY', .030, (.52, tail - .006, .868), rot(z=177), depth=.006)
        for e, s, on in ((nose, -1, bumpers[0] and cut is None), (tail, 1, bumpers[1])):
            if not on:
                continue
            path = [(-W - .012, .62), (-W - .012, .30), (-W + .015, .17), (-W + .11, .07), (-.45, .012), (0, 0), (.45, .012), (W - .11, .07), (W - .015, .17), (W + .012, .30), (W + .012, .62)]
            path = [(s * -x, e - s * y) for x, y in path] if s < 0 else [(-x, e - y) for x, y in path]
            sweep(m, 'plastic_dark', rrect(.10, .17, .03, 1, (.035, .435)), path, bevel=0, smooth=False)
            sweep(m, 'chrome', rect(.084, .455, .092, .475), path[2:-2], bevel=0)
        # Glasshouse.
        zb = lambda y: T(y) + .012
        xb, xr = .775, .60
        cw, cb, rf, rr, rz = S['cowl'], S['cb'], S['rf'], S['rr'], S['roof']
        ry = lambda y: rz - .045 - .05 * max(0, (rf + .25 - y) / .25) ** 2 * .5 - .04 * max(0, (y - rr + .3) / .3) ** 2 * .5
        ra = max(rf, cut) if cut is not None else rf
        ny = int((10 if S['style'] == 'wagon' else 8) * detail)
        US = (-1, -.8, -.5, -.2, .2, .5, .8, 1) if detail <= 1.3 else [i / 7 - 1 for i in range(15)]
        G = [[(xr * u * 1.02, ra + (rr - ra) * j / ny + (1 - u * u) * ((-.05 * (1 - j / ny) if cut is None else 0) + .025 * j / ny), ry(ra + (rr - ra) * j / ny) + .052 * (1 - abs(u) ** 2.6)) for u in US] for j in range(ny + 1)]
        skin(m, paint, G, (0, 0, 1), crease=crease)
        skin(m, 'cloth_grey', [[(p[0] * .97, p[1], p[2] - .075) for p in q] for q in G], (0, 0, -1))
        sd = lambda s, y: (s * (xr + .012), y, ry(y) - .004)
        for s in (-1, 1):
            m.tube('chrome' if S['style'] == 'wagon' else 'plastic_dark', [sd(s, ra + (rr - ra) * i / 6) for i in range(7)], .012, sides=5, smooth_path=False)
            if cut is None:
                bar(m, paint, (s * xb, cw + .01, zb(cw) - .02), (s * xr, rf, ry(rf)), .055, .05, bevel=.006)
            for y in S['posts']:
                if cut is None or y > cut:
                    bar(m, 'plastic_dark', (s * (xb + .004), y, zb(y) - .02), (s * (xr + .004), y + .01, ry(y)), .05, .075, up=(0, 1, 0), bevel=0)
            # Quarter panel between the last window and the back glass.
            q0, q1 = S['q']
            skin(m, paint, [[(s * (xb - .006 + (xr - xb) * v), q0 + (q1 - q0) * v + ((cb - .01 - q0) * (1 - v) + (rr - q1) * v) * u, zb(q0 + (cb - q0) * u) * (1 - v) + ry(q1 + (rr - q1) * u) * v) for v in (0, .33, .66, 1)] for u in (0, .33, .66, 1)], (s, 0, 0), crease=crease)
            skin(m, 'plastic_dark', [[(s * (xb - .036 + (xr - xb) * v), q0 + (q1 - q0) * v + ((cb - .01 - q0) * (1 - v) + (rr - q1) * v) * u, zb(q0 + (cb - q0) * u) * (1 - v) + ry(q1 + (rr - q1) * u) * v) for v in (0, 1)] for u in (0, 1)], (-s, 0, 0))
            # Side glass and its rubber.
            edges = [(cw + .15, rf + .05)] + [(y, y + .01) for y in S['posts']] + [S['q']]
            if cut is not None:
                edges = [(cut, cut)] + [e for e in edges if e[0] > cut + .05]
            ribbon(m, 'plastic_dark', [(s * (xb + .008), edges[0][0] + (S['q'][0] - edges[0][0]) * i / 6, zb(edges[0][0] + (S['q'][0] - edges[0][0]) * i / 6) + .004) for i in range(7)], .03, (s, 0, .25), lift=.004)
            g = glass[2] if s < 0 else glass[3]
            for a, b in zip(edges, edges[1:]):
                c = [(s * (xb - .012), a[0] + .03, zb(a[0])), (s * (xb - .012), b[0] - .03, zb(b[0])), (s * (xr - .004), b[1] - .03, ry(b[1]) - .01), (s * (xr - .004), a[1] + .03, ry(a[1]) - .01)]
                c = [V(p) for p in c]
                at = lambda u, v, c=c: ((c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[3] * (1 - u) + c[2] * u) * v, V((s, 0, .3)).normalized())
                if g >= .5:
                    skin(m, 'glass', [[at(u, v)[0] for v in (0, 1)] for u in (0, .5, 1)], (s, 0, 0))
                    if g < 1:
                        cracks(m, at, m.rng.uniform(.3, .7), m.rng.uniform(.3, .7), n=8, seed=int(a[0] * 99) + 7)
                elif g > 0:          # teeth left in the frame
                    u = 0
                    while u < .93:
                        e = min(u + m.rng.uniform(.06, .24), 1)
                        t = at(u + (e - u) * m.rng.uniform(-.1, 1.1), m.rng.uniform(.04, .16) if m.rng.random() < .6 else m.rng.uniform(.25, .55))[0]
                        m.add('glass_dirty', [at(u, 0)[0], at(e, 0)[0], t], [(0, 1, 2)])
                        u = e if m.rng.random() < .7 else e + .1

        def screen(yb, yt, bow, s):
            def at(u, v):
                x = 2 * u - 1
                lo = V((x * (xb - .03), yb + s * bow * (1 - x * x), zb(yb) + .01))
                hi = V((x * (xr - .02), yt + s * bow * .5 * (1 - x * x), ry(yt) + .052 * (1 - abs(x) ** 2.6) - .003))
                n = V((x * .25, s * (hi.z - lo.z), abs(yb - yt))).normalized()
                return lo.lerp(hi, v), n
            return at
        for k, (yb, yt, s) in enumerate(((cw + .02, rf, -1), (cb - .02, rr, 1))):
            if (k == 0 and cut is not None) or not glass[k]:
                continue
            at = screen(yb, yt, .10 if k == 0 else .05, s)
            skin(m, 'glass_dirty' if glass[k] < 1 else 'glass', [[at(u / 8, v / 3)[0] for v in range(4)] for u in range(9)], (0, s, .3))
            for a, b in (((0, 0), (1, 0)), ((0, 1), (1, 1))):
                ribbon(m, 'plastic_dark', [at(i / 8, a[1])[0] for i in range(9)], .035, at(.5, .5)[1], lift=.004)
            for u in (.012, .988):
                ribbon(m, 'plastic_dark', [at(u, v / 3)[0] for v in range(4)], .03, at(.5, .5)[1], lift=.004)
            if glass[k] < 1:
                for i, (cu, cv) in enumerate(hits if k == 0 else ((.4, .5),)):
                    cracks(m, at, cu, cv, n=12, seed=i * 5 + 3, rings=3, w=.0032)
            if k == 0:
                for x in (.22, .60):          # wipers
                    p, n = at(x, .02)
                    q, _ = at(x + .27, .10)
                    m.tube('plastic_dark', [p + n * .012, q + n * .014], .007, sides=4)
                if tag:
                    f = lambda u, v: V(warp(at(u, v)[0]))
                    x = (f(.40, .47) - f(.14, .47)).normalized()
                    z = f(.27, .68) - f(.27, .28)
                    z = (z - x * z.dot(x)).normalized()
                    y = z.cross(x)
                    card = (f(.27, .47) - y * .035, kit.Matrix((x, y, z)).transposed() @ rot(y=-4))
        for s, on in zip((-1, 1), mirrors):
            if on and cut is None:
                m.box('plastic_dark', (.15, .07, .10), (s * .93, cw + .22, 1.0), rot(z=-s * 12), bevel=.012)
                m.box('chrome', (.12, .004, .075), (s * .93, cw + .258, 1.0), rot(z=-s * 12), bevel=0)
                m.box('plastic_dark', (.10, .04, .04), (s * .82, cw + .21, .965), bevel=0)
        # Cabin.
        f0 = max(cw - .1, y0 + .01)
        m.box('plastic_dark', (1.50, cb - f0 + .1, .05), (0, (cb + f0 + .1) / 2, .30), bevel=0)
        seats = [(s * .37, S['posts'][0] - .32) for s in (-1, 1)] if cut is None else []
        for x, y in seats:
            cushion(m, 'cloth_grey', (.50, .52, .16), (x, y, .47), n=(4, 4, 2), p=5)
            cushion(m, 'cloth_grey', (.48, .15, .62), (x, y + .27, .78), rot(x=-12), n=(4, 2, 4), p=5)
            cushion(m, 'cloth_grey', (.26, .09, .16), (x, y + .36, 1.15), rot(x=-8), n=(2, 2, 2), p=4)
        y = S['ra'] - .52
        cushion(m, 'cloth_grey', (1.34, .50, .16), (0, y, .47), n=(6, 3, 2), p=6)
        cushion(m, 'cloth_grey', (1.32, .15, .56), (0, y + .32, .74), rot(x=-16), n=(6, 2, 3), p=6)
        if S['style'] == 'sedan':
            m.box('plastic_dark', (1.36, cb - y - .3, .02), (0, (cb + y + .3) / 2 + .02, .945), bevel=0)
        if cut is None:
            m.box('plastic_dark', (1.44, .34, .26), (0, cw + .16, .80), bevel=.02)
            with m.at((-.37, cw + .42, .86), rot(x=-62)):
                m.ring('plastic_dark', .185, .014, sides=18, seg=5)
                m.box('plastic_dark', (.36, .05, .02), bevel=0)
                m.cyl('plastic_dark', .05, .03, sides=10, bevel=0)
        # Underneath.
        m.box('paint_black', (1.30, (y1 - y0) - .5, .14), (0, (y0 + y1) / 2 + (.1 if cut is None else -.18), .245), bevel=0)
        if cut is not None:
            # The cut: bare edges, sills, floor pan, roof skin.
            sec = [(X(cut, sill + (T(cut) - sill) * v), sill + (T(cut) - sill) * v) for v in rows] + [(xb, zb(cut) + .01)]
            for s in (-1, 1):
                q = [V((s * x, cut, z)) for x, z in sec]
                skin(m, 'steel', [[p, p + V((-s * .055, 0, .0))] for p in q], (0, -1, 0))
                m.box('steel', (.13, .012, .12), (s * .74, cut, .27), bevel=0)
                m.box('void', (.10, .014, .09), (s * .74, cut - .002, .27), bevel=0)
            q = [(xr * u * 1.02, cut, ry(cut) + .052 * (1 - abs(u) ** 2.6)) for u in (-1, -.8, -.5, -.2, .2, .5, .8, 1)]
            skin(m, 'steel', [[V(p), V(p) - V((0, 0, .035))] for p in q], (0, -1, 0))
            m.box('steel', (1.5, .012, .05), (0, cut, .30), bevel=0)
            m.box('steel', (.24, .4, .13), (0, cut + .2, .37), bevel=.01)
            for s in (-1, 1):      # window pillar stubs
                bar(m, paint, (s * (xb - .006), cut + .02, zb(cut) - .02), (s * xr, cut + .02, ry(cut)), .05, .04, up=(0, 1, 0), bevel=0)
    if card:
        with m.at(*card):
            m.box('paper', (.36, .003, .25), bevel=0)
            m.box('plastic_red', (.36, .004, .065), (0, -.0005, .0925), bevel=0)
            m.text('paper', 'TOTAL LOSS', .034, (0, -.0032, .0925), depth=0, spacing=1.1)
            m.text('plastic_dark', 'LOT ' + lot, .020, (-.155, -.0022, .035), depth=0, align='LEFT')
            m.text('plastic_dark', 'DATE OF LOSS', .012, (-.155, -.0022, .004), depth=0, align='LEFT')
            m.text('plastic_red', when, .026, (-.155, -.0022, -.030), depth=0, align='LEFT')
            lines(m, .31, .05, 3, (0, -.0022, -.085))
    # Wheels keep their shape but not their air.
    k = 0
    for a in (S['fa'], S['ra']):
        for s in (-1, 1):
            if (cut is None or a > cut) and wheels[k]:
                c = V(warp(V((s * (W - .13), a, hub))))
                wheel(m, (c.x, c.y, 0), s, flat=flat[k], hub=hubs[k], yaw=steer if a < 0 else 0)
            k += 1


def wheel(m, loc, s=1, rad=.305, w=.20, flat=1, hub=1, yaw=0, lying=False, sides=22):
    """Road wheel standing at loc on the floor; s is which way its face looks along X. flat drops it on its rim."""
    drop = .058 if flat else .012

    def squash(p):
        d = p.z
        if d < .10 and flat:
            o = p - V(loc)
            k = (.10 - d) / .16
            return V((p.x + (o.x * .35) * k, p.y + o.y * .10 * k, max(d, .002)))
        return V((p.x, p.y, max(d, .002)))
    with bent(m, squash if not lying else (lambda p: p)):
        with m.at(V(loc) + V((0, 0, rad - drop if not lying else 0)), (rot(z=yaw) @ (RIGHT if s > 0 else LEFT)) if not lying else rot(z=yaw)):
            tyre(m, rad, w, sides)
            m.lathe('steel', [(rad * .66, w * .42), (rad * .62, w * .40), (rad * .57, w * .18), (rad * .30, w * .26), (rad * .20, w * .30), (0, w * .30)], sides=sides, caps=False)
            m.lathe('steel_dark', [(0, -w * .2), (rad * .60, -w * .2), (rad * .66, -w * .42)], sides=14, caps=False)
            quads_r = [(math.cos(i * math.pi / 4) * rad * .45, math.sin(i * math.pi / 4) * rad * .45) for i in range(8)]
            for x, y in quads_r:
                m.box('void', (rad * .13, rad * .13, .004), (x, y, w * .222), rot(z=math.degrees(math.atan2(y, x))), bevel=0)
            if hub:
                m.lathe('chrome', [(rad * .30, w * .27), (rad * .29, w * .36), (rad * .2, w * .40), (0, w * .41)], sides=14, caps=False)
            else:
                studs(m, 'rust', [(math.cos(i * 1.2566) * rad * .18, math.sin(i * 1.2566) * rad * .18, w * .30) for i in range(5)], .013, .014, rot())


def tyre(m, rad=.305, w=.20, sides=22, inner=False):
    h = w / 2
    if inner:
        m.lathe('void', [(rad * .64, h * .80), (rad * .88, h * .5), (rad * .88, -h * .5), (rad * .64, -h * .80)], sides=sides, caps=False)
    m.lathe('rubber', [(rad * .64, -h * .80), (rad * .80, -h), (rad * .93, -h * .94), (rad, -h * .72), (rad, -h * .20), (rad * .975, -h * .16), (rad * .975, h * .16), (rad, h * .20), (rad, h * .72), (rad * .93, h * .94), (rad * .80, h), (rad * .64, h * .80)], sides=sides, caps=False)


def crumple(p, amp, seed=0, f=5.0):
    """Sheet metal folds along lines: ridged noise, sharp at the creases and flat between."""
    q = V(p) * f + V((seed, 0, seed * 2))
    a, b = noise.noise(q), noise.noise(q * 1.9 + V((7, 3, 1)))
    d = noise.noise_vector(V(p) * f * .45 + V((0, seed, 3)))
    return p + V((d.x, d.y, d.z + .35)) * amp * ((.5 - 2.4 * abs(a)) + .5 * (.5 - 2.4 * abs(b))) * 1.7


@prop
def car_sedan_wreck(m):
    """Head on, more on its own left."""
    c0 = -.90

    def warp(p):
        p = V(p)
        if p.y > c0:
            k = max(0, 1 - (p.y - c0) / .7)
            return V((p.x, p.y, p.z + .012 * k * math.sin(p.x * 9))) if p.z > .95 else p
        t = min((c0 - p.y) / 1.37, 1.05)
        side = .72 + .34 * p.x / .86
        up = max(0, min(1, (p.z - .62) / .25))
        tent = 1 - abs(2 * min(t * 1.05, 1) - 1)
        q = V(p)
        q.y += .62 * side * t ** 1.5
        q.z += up * (.27 * tent * (1 - .45 * (abs(p.x) / .86) ** 2) * side) - .05 * t * (1 - up)
        q.x += (.07 * math.sin(t * 9 + 1) * t + .05 * t) * (1 if p.x > 0 else -1) * min(1, abs(p.x) * 1.6) * side
        return crumple(q, .11 * t * side * (.45 + .55 * up), 4, 3.6)
    car(m, SEDAN, 'car_green', warp, hood=(20, 18), glass=(.5, 1, 1, .5), hits=((.72, .35), (.30, .8)), lamps=(1, 0), hubs=(1, 0, 1, 1), mirrors=(1, 0), steer=9, detail=1.2)
    R = m.rng
    # What fell off.
    for i in range(14):
        a = R.uniform(-1.1, 1.1)
        m.prism('glass_dirty' if i % 3 else 'plastic_dark', [(-.03, 0), (.03, -.01), (.0, .045)], .006, (a, -1.95 + R.uniform(-.35, .1), .006), rot(z=R.uniform(0, 360)) @ rot(x=90), bevel=0)
    m.box('chrome', (.55, .03, .03), (.55, -2.16, .02), rot(z=24, x=30), bevel=.004)
    m.sheet('paper', .21, .297, (-.55, -2.05, .012), rot(z=40), curl=.02, res=(2, 3))
    return {'views': [{'eye': (3.4, -4.6, 2.3), 'aim': (0, -.1, .6), 'lens': 45}, {'eye': (-3.6, -4.0, 1.7), 'aim': (0, -.2, .6), 'lens': 45}, {'eye': (-3.2, 4.3, 2.0), 'aim': (0, 0, .6), 'lens': 45}, {'eye': (-.9, -2.6, 1.9), 'aim': (-.1, -.7, 1.1)}, {'eye': (1.5, -3.6, 1.6), 'aim': (.2, -1.4, .7)}]}


@prop
def car_hatch_wreck(m):
    """Something came down on it."""
    def warp(p):
        p = V(p)
        k = max(0, min(1, (p.z - .93) / .42))
        if k > 0:
            f = math.exp(-((p.x - .22) / .62) ** 2 - ((p.y - .45) / .85) ** 2)
            q = V((p.x * (1 + .10 * k * f), p.y + .05 * k * f, p.z - k * (.42 * f + .07)))
            return crumple(q, .10 * k * f, 8, 3.6)
        if p.y < -.8 and p.z > .7:
            return p + V((0, 0, .02 * math.sin(p.x * 7) * min(1, (-.8 - p.y))))
        return p
    car(m, HATCH, 'car_red', warp, lot='0533', when='TOMORROW', detail=1.6, glass=(.5, 0, .2, .2), hits=((.6, .7), (.3, .4)), lamps=(1, 1), hubs=(0, 1, 1, 0), mirrors=(0, 1), tag=True)
    R = m.rng
    for i in range(18):
        s = R.choice((-1, 1))
        m.prism('glass_dirty', [(-.022, 0), (.02, -.01), (.0, .03)], .005, (s * R.uniform(.92, 1.35), R.uniform(-.6, 1.3), .005), rot(z=R.uniform(0, 360)) @ rot(x=90), bevel=0)
    return {'views': [{'eye': (3.0, -4.1, 2.4), 'aim': (0, 0, .55), 'lens': 45}, {'eye': (-3.2, 3.6, 2.2), 'aim': (0, 0, .55), 'lens': 45}]}


@prop
def car_wagon_wreck(m):
    """Hit amidships on its own left."""
    def warp(p):
        p = V(p)
        f = math.exp(-((p.y - .10) / .62) ** 2)
        if p.x > -.2:
            k = min(1, (p.x + .2) / .8)
            low = max(.35, 1 - abs(p.z - .62) / 1.3)
            q = V((p.x - .50 * f * k * low, p.y, p.z + .05 * f * k * (p.z > 1.2)))
            return crumple(q, .13 * f * k, 2, 3.6)
        return p + V((-.05 * f, 0, 0))
    car(m, WAGON, 'car_blue', warp, lot='0619', when='NEXT JUNE', glass=(.5, 1, 1, .2), hits=((.82, .4),), lamps=(1, 1), hubs=(1, 1, 0, 1), mirrors=(1, 0), detail=1.2)
    # Roof bars.
    for x in (-.45, .45):
        m.tube('chrome', [(x, .1, 1.40), (x, .16, 1.455), (x, 1.65, 1.455), (x, 1.72, 1.40)], .012, sides=6, smooth_path=False)
    for y in (.45, 1.30):
        m.box('chrome', (.92, .035, .018), (0, y, 1.462), bevel=0)
    R = m.rng
    for i in range(14):
        m.prism('glass_dirty', [(-.022, 0), (.02, -.01), (.0, .03)], .005, (R.uniform(.75, 1.4), R.uniform(-.6, .9), .005), rot(z=R.uniform(0, 360)) @ rot(x=90), bevel=0)
    return {'views': [{'eye': (3.7, -4.2, 2.4), 'aim': (0, 0, .6), 'lens': 45}, {'eye': (-3.6, 4.2, 2.0), 'aim': (0, 0, .6), 'lens': 45}]}


@prop
def car_half(m):
    """The back half of a sedan. Origin under the middle of what is left; the cut faces -Y."""
    with m.at((0, -1.24, 0)):
        car(m, SEDAN, 'car_white', lambda p: p, cut=.21, glass=(0, .5, .2, 1), hubs=(1, 1, 1, 0), tag=False)
        m.tube('steel_dark', [(.30, .10, .24), (.30, .8, .22), (.34, 1.5, .22), (.40, 2.3, .24)], .03, sides=8, res=3)
        for i, (x, z) in enumerate(((-.1, .36), (.02, .34), (.10, .38))):
            m.tube(('plastic_red', 'rubber', 'rubber')[i], [(x, .4, z), (x, .18, z), (x + .05 * (i - 1), .02, z - .06), (x + .1 * (i - 1), -.06, z - .20)], .008, sides=5, res=3)
    return {'views': [{'eye': (2.3, -3.3, 1.9), 'aim': (0, 0, .65), 'lens': 45}, {'eye': (-2.4, 3.4, 1.8), 'aim': (0, 0, .6), 'lens': 45}]}


# ---- stores
def crate(m, w, d, h, loc=(0, 0, 0), r=None, mat='paint_dark', latch='plastic_red', label=True):
    """A lidded transit case with corner posts and two latches on the front."""
    with m.at(loc, r):
        m.box(mat, (w - .03, d - .03, h * .74), (0, 0, h * .39), bevel=0)
        m.box(mat, (w, d, h * .24), (0, 0, h * .88), bevel=.012)
        m.box(mat, (w, d, h * .07), (0, 0, h * .035), bevel=.006)
        for x in (-1, 1):
            for y in (-1, 1):
                m.box('steel_dark', (.05, .05, h * .72), (x * (w / 2 - .024), y * (d / 2 - .024), h * .40), bevel=0)
            m.box(latch, (.05, .022, h * .17), (x * w * .24, -d / 2 - .004, h * .73), bevel=.004)
        for y in (-.18, .18):
            m.box(mat, (w * .8, .012, .03), (0, -d / 2 + .012, h * (.40 + y)), bevel=0)
        if label:
            m.box('paper', (w * .22, .004, h * .16), (0, -d / 2 + .0125, h * .40), bevel=0)


@prop
def pallet(m):
    """1.2 x 1.0 m."""
    _pallet(m)


def _pallet(m, loc=(0, 0, 0), r=None):
    R = m.rng
    with m.at(loc, r):
        for y in (-.45, 0, .45):
            m.box('walnut', (1.2, .10, .018), (0, y, .009), bevel=0)
            for x in (-.53, 0, .53):
                m.box('walnut', (.14, .10, .08), (x, y, .058), bevel=0)
            if y:
                m.box('paint_red', (.10, .004, .05), (.53, y * 1.115, .058), bevel=0)
        for y in (-.45, 0, .45):
            m.box('walnut', (1.2, .10, .018), (0, y, .107), bevel=0)
        for i in range(7):
            m.box('walnut', (.135 + R.uniform(-.01, .01), 1.0 + R.uniform(-.015, .015), .020), (-.53 + i * .1767, 0, .126), rot(z=R.uniform(-.7, .7)), bevel=.004)


@prop
def crate_stack(m):
    _pallet(m)
    R = m.rng
    for i, (x, y, z) in enumerate(((-.29, -.24, 0), (.29, -.24, 0), (-.29, .24, 0), (.29, .24, 0), (-.28, -.23, 1), (.29, .23, 1), (-.29, .25, 1))):
        crate(m, .56, .46, .38, (x, y, .137 + z * .382), rot(z=R.uniform(-2.5, 2.5)), label=i != 3)
    crate(m, .50, .36, .22, (.30, -.24, .52), rot(z=14), mat='paint_green')
    for x in (-.02,):          # strap
        m.box('plastic_red', (.05, 1.0, .004), (-.45, 0, .905), bevel=0)
        for s in (-1, 1):
            m.box('plastic_red', (.05, .004, .78), (-.45, s * .488, .52), rot(x=s * .5), bevel=0)
    return {'views': [{}]}


@prop
def pallet_racking(m):
    """One bay. The uprights are included at both ends."""
    R = m.rng
    W, D, H = 2.7, 1.1, 5.0
    for s in (-1, 1):
        for y in (-D / 2 + .05, D / 2 - .05):
            m.box('paint_dark', (.09, .075, H), (s * (W / 2 - .045), y, H / 2), bevel=.006)
            m.box('steel_dark', (.16, .15, .012), (s * (W / 2 - .045), y, .006), bevel=0)
            quads(m, 'void', [(s * (W / 2 - .045), .2 + i * .2, .014, .05) for i in range(24)], (0, -D / 2 + .0118, 0)) if y < 0 else None
        z = .25
        k = 1
        while z < H - .5:
            bar(m, 'paint_dark', (s * (W / 2 - .045), -k * (D / 2 - .08), z), (s * (W / 2 - .045), k * (D / 2 - .08), z + .62), .03, .03, bevel=0)
            z += .62
            k = -k
        m.box('paint_yellow', (.14, .02, .42), (s * (W / 2 - .045), -D / 2 - .012, .21), bevel=.004)
        m.box('hazard', (.12, .004, .36), (s * (W / 2 - .045), -D / 2 - .0235, .21), bevel=0)
    tops = (.16, 1.78, 3.40)
    for z in tops[1:] + (4.86,):
        for y in (-D / 2 + .035, D / 2 - .035):
            m.box('paint_yellow', (W - .18, .05, .13), (0, y, z - .065), bevel=.008)
            for s in (-1, 1):
                m.box('paint_yellow', (.012, .085, .20), (s * (W / 2 - .096), y, z - .065), bevel=0)
        for x in (-.85, -.3, .3, .85):
            m.box('steel_dark', (.05, D - .1, .03), (x, 0, z - .017), bevel=0)
    m.box('paint_yellow', (W - .18, .05, .10), (0, -D / 2 + .035, .05), bevel=.006)
    m.box('paper', (.34, .004, .10), (-.6, -D / 2 + .008, 1.715), bevel=0)
    m.text('plastic_dark', 'LOSSES  A-F', .040, (-.6, -D / 2 + .0055, 1.715), depth=0)
    m.box('paper', (.34, .004, .10), (-.6, -D / 2 + .008, 3.335), bevel=0)
    m.text('plastic_red', 'NOT YET', .040, (-.6, -D / 2 + .0055, 3.335), depth=0)
    # Floor bay: a pallet of cases and an engine.
    _pallet(m, (-.62, 0, .0), rot(z=1))
    for i, (x, y, z) in enumerate(((-.90, -.22, 0), (-.34, -.22, 0), (-.90, .25, 0), (-.34, .25, 0), (-.62, .02, 1))):
        crate(m, .54, .46, .40, (x, y, .137 + z * .402), rot(z=R.uniform(-3, 3)), label=i < 2)
    _engine(m, (.66, .02, .05), rot(z=84), small=True)
    # First beam: doors stood on edge, a stack of tyres.
    for i, c in enumerate(('car_red', 'car_white', 'car_green', 'car_blue')):
        with m.at((-.95 + i * .19, 0, tops[1]), rot(z=90) @ rot(x=-7 - i)):
            out = [(-.46, .02), (.40, .0), (.46, .30), (.47, .58), (.30, .60), (.12, 1.02), (-.38, 1.02), (-.46, .60)]
            m.prism(c, [(x, z) for x, z in out], .07, (0, -.035, .0), bevel=.010)
            m.prism('void', [(-.36, .64), (.20, .64), (.05, .96), (-.33, .96)], .074, (0, -.037, 0), bevel=0)
            m.box('plastic_dark', (.13, .02, .03), (-.34, -.042, .50), bevel=0)
    for i in range(3):
        with m.at((.55 + R.uniform(-.03, .03), R.uniform(-.03, .03), tops[1] + .10 + i * .195)):
            tyre(m, .31, .19, 14, True)
    m.box('chrome', (1.4, .07, .11), (.42, -.32, tops[1] + .055), rot(z=2, x=8), bevel=.02, segs=2)
    # Second beam: archive cartons and a sheeted something.
    for x, y, z, a in ((-.95, -.15, 0, 4), (-.50, -.18, 0, -3), (-.93, .28, 0, 0), (-.48, .26, 0, 5), (-.72, -.12, 1, 9)):
        m.box('cardboard', (.42, .36, .30), (x, y, tops[2] + .15 + z * .30), rot(z=a), bevel=.004)
        m.box('cardboard', (.435, .375, .06), (x, y, tops[2] + .27 + z * .30), rot(z=a), bevel=.004)
        with m.at((x, y, tops[2] + .13 + z * .30), rot(z=a)):
            m.box('paper', (.16, .003, .08), (0, -.1815, 0), bevel=0)
    cushion(m, 'cloth_grey', (1.15, .86, .80), (.55, .02, tops[2] + .38), n=(8, 6, 6), p=5, crumple=0,
            warp=lambda c: V((c.x * (1 + .12 * (c.z < -.1)), c.y, max(c.z, -.38) + .16 * noise.noise(V((c.x * 3, c.y * 3, 2))) * (c.z > 0))) + noise.noise_vector(c * 6) * .035)
    m.tube('cardboard', [(.55, -.47, tops[2] + .02), (.55, -.43, tops[2] + .5), (.55, 0, tops[2] + .80), (.55, .43, tops[2] + .5), (.55, .47, tops[2] + .02)], .010, sides=5, res=3)
    return {'views': [{'lens': 55}, {'eye': (1.6, -3.4, 2.0), 'aim': (0, 0, 1.6), 'lens': 40}]}


@prop
def oil_drum(m):
    drum(m)


def drum(m, loc=(0, 0, 0), r=None, mat='paint_blue', sides=20, label=True, bottom=False):
    R0, H = .29, .88
    with m.at(loc, r):
        m.lathe(mat, [(.275, .012), (R0 + .004, 0), (R0 + .006, .018), (R0, .03), (R0, .285), (R0 + .010, .30), (R0, .315), (R0, .565), (R0 + .010, .58), (R0, .595), (R0, H - .03), (R0 + .006, H - .018), (R0 + .004, H), (.275, H - .004), (.270, H - .022), (0, H - .022)], sides=sides, caps=False)
        if bottom:
            m.lathe(mat, [(0, .02), (.275, .012)], sides=sides, caps=False)
        m.cyl('steel', .034, .020, (.16, .06, H - .014), sides=10, bevel=.004)
        m.cyl('steel', .018, .016, (-.18, -.04, H - .016), sides=8, bevel=0)
        if label:
            m.lathe('paper', [(R0 + .002, .345), (R0 + .002, .535)], (0, 0, 0), rot(z=-122), sides=7, arc=64, caps=False)
            m.prism('plastic_red', [(-.055, 0), (0, -.055), (.055, 0), (0, .055)], .002, (0, -R0 - .0045, .45), bevel=0)
            m.text('paper', '14', .036, (0, -R0 - .0050, .45), depth=0)


@prop
def drum_cluster(m):
    drum(m, (-.31, -.05, 0), rot(z=12), sides=18)
    drum(m, (.30, -.10, 0), rot(z=-20), mat='paint_dark', sides=18)
    drum(m, (.02, .45, 0), rot(z=50), mat='rust', sides=18, label=False)
    drum(m, (.02, -.30, .296), rot(z=-72) @ rot(y=90), mat='paint_yellow', sides=18, label=False, bottom=True)
    ring = [(math.cos(i * math.pi / 14), math.sin(i * math.pi / 14)) for i in range(28)]
    ring = [(x * q, y * q) for (x, y), q in zip(ring, [.36 + .26 * noise.noise(V((x * 1.3, y * 1.3, 4))) for i, (x, y) in enumerate(ring)])]
    m.add('char_cold', [(x * 1.25 + .34, y - 1.10, .003) for x, y in ring], [tuple(range(28))])


@prop
def sandbags(m):
    """2.4 m wide, 0.9 m high, 0.55 deep."""
    R = m.rng
    H = 5

    def bag(x, y, z, a):
        k = R.random() * 50
        cushion(m, 'cloth_grey' if R.random() < .3 else 'cloth_white', (.52, .29, .21), (x, y, z), rot(z=a + R.uniform(-5, 5), x=R.uniform(-4, 4), y=R.uniform(-3, 3)), n=(4, 3, 2), p=3.4,
                warp=lambda c: V((c.x, c.y * (1 - .16 * (abs(c.x) / .26) ** 4), c.z * (1 - .35 * (abs(c.x) / .26) ** 3))) + noise.noise_vector(c * 9 + V((k, 0, 0))) * .022)
        for s in (-1, 1):      # tied ears
            m.box('cloth_white', (.05, .09, .012), V((x, y, z)) + rot(z=a) @ V((s * .262, 0, -.01)), rot(z=a, y=R.uniform(-20, 20)), bevel=0)
    for i in range(H):
        z = .095 + i * .178
        n = 5
        off = .235 if i % 2 else 0
        for j in range(n if not i % 2 else n - 1):
            bag(-.94 + j * .47 + off, -.12 + i * .012 + R.uniform(-.02, .02), z, 0)
        if i % 2:
            for s in (-1, 1):
                bag(s * 1.04, -.03, z, 90)
        if i < 3:
            for j in range(4):
                bag(-.80 + j * .53, .18 - i * .02, z, 0)
    m.sheet('paper', .21, .297, (.35, -.29, .60), rot(x=72, z=12), curl=.03, crumple=.02, res=(2, 3))
    m.sheet('paper', .21, .297, (-.55, -.36, .03), rot(x=12, z=-20), curl=.03, crumple=.02, res=(2, 3))


# ---- machines
@prop
def generator(m):
    L, W, H = 1.10, .68, .86
    for y in (-1, 1):
        Y = y * (W / 2 - .02)
        pts = [(-L / 2 + .02, Y, .10), (-L / 2 + .02, Y, H - .10), (-L / 2 + .12, Y, H), (L / 2 - .12, Y, H), (L / 2 - .02, Y, H - .10), (L / 2 - .02, Y, .10), (L / 2 - .12, Y, .02), (-L / 2 + .12, Y, .02)]
        m.tube('steel_dark', pts + pts[:1], .020, sides=8, smooth_path=False)
    for x, z in ((-L / 2 + .02, .16), (L / 2 - .02, .16), (-L / 2 + .12, H), (L / 2 - .12, H), (-L / 2 + .02, H - .16), (L / 2 - .02, H - .16)):
        m.tube('steel_dark', [(x, -W / 2 + .02, z), (x, W / 2 - .02, z)], .017, sides=8)
    for x in (-.4, .4):
        for y in (-1, 1):
            m.cyl('rubber', .035, .03, (x, y * (W / 2 - .02), .012), sides=10, bevel=0)
    # Tank and cap.
    cushion(m, 'paint_yellow', (.86, .52, .20), (0, 0, .735), n=(6, 5, 3), p=9)
    m.cyl('paint_black', .055, .035, (.1, .02, .85), sides=16, bevel=.006)
    m.box('paint_black', (.18, .003, .05), (-.24, -.261, .735), bevel=0)
    m.text('paint_yellow', '9 kVA', .028, (-.24, -.2632, .735), depth=0)
    # Control face.
    m.box('paint_black', (.50, .10, .42), (-.20, -.235, .40), bevel=.010)
    for i in range(2):
        for j in range(2):
            x, z = -.36 + i * .13, .50 - j * .15
            m.box('plastic_grey', (.10, .02, .11), (x, -.290, z), bevel=.004)
            m.cyl('void', .030, .006, (x, -.302, z), FRONT, sides=12, bevel=0)
    m.cyl('plastic', .045, .012, (-.05, -.29, .52), FRONT, sides=18, bevel=.003)
    with m.at((-.05, -.2972, .505), rot(y=-38)):
        quads(m, 'plastic_red', [(0, .018, .004, .036)])
    m.cyl('plastic_red', .050, .035, (-.05, -.30, .36), FRONT, sides=14, bevel=.008)
    m.box('plastic_red', (.018, .03, .085), (-.05, -.325, .36), rot(y=25), bevel=.004)
    m.box('glow_green', (.022, .008, .022), (.02, -.288, .44), bevel=0, emit=.8)
    m.box('glow_amber', (.022, .008, .022), (.02, -.288, .48), bevel=0, emit=.15)
    # Alternator and engine.
    m.cyl('paint_black', .19, .34, (-.20, .06, .34), RIGHT, sides=20, bevel=.02)
    m.box('steel_dark', (.36, .40, .34), (.24, .02, .36), bevel=.012)
    for i in range(7):
        m.box('steel', (.24, .30, .008), (.24, .04, .50 + i * .017), bevel=0)
    m.cyl('paint_yellow', .175, .07, (.45, .0, .36), RIGHT, sides=20, bevel=.015)
    for i in range(10):
        a = i * math.pi / 5
        m.box('void', (.006, .10, .014), (.487, math.cos(a) * .09, .36 + math.sin(a) * .09), rot(x=math.degrees(a)), bevel=0)
    m.box('plastic_red', (.02, .09, .025), (.50, .10, .47), bevel=.005)
    m.box('steel', (.30, .14, .20), (.24, .25, .50), bevel=.02)
    m.tube('rust', [(.35, .32, .52), (.42, .36, .52), (.44, .37, .60), (.44, .37, .92)], .022, sides=8, res=3)
    m.vents('paint_black', .30, .24, 6, (.24, -.19, .36))
    m.box('paint_black', (.96, .42, .03), (0, .02, .14), bevel=.004)
    m.tube('rubber', [(-.36, -.31, .35), (-.36, -.42, .30), (-.30, -.50, .02), (-.05, -.60, .014), (.30, -.52, .014), (.5, -.66, .014)], .013, sides=6, res=4)
    return {'views': [{}, {'eye': (1.6, 1.2, 1.1)}]}


def hose(m, pts, rad, ribs=1.0, mat='rubber', res=10, sides=10):
    """Ribbed suction hose."""
    P0 = [V(p) for p in pts]
    E = [P0[0] * 2 - P0[1]] + P0 + [P0[-1] * 2 - P0[-2]]
    Q = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for j in range(res):
            t = j / res
            Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    Q.append(P0[-1])
    m.tube(mat, Q, [rad * (1 if i % 2 else 1 - .13 * ribs) for i in range(len(Q))], sides=sides, smooth_path=False)


def flange(m, loc, r, rad, mat='steel_dark', bolts=8, t=.022, sides=18):
    with m.at(loc, r):
        m.cyl(mat, rad, t, sides=sides, bevel=.003)
        studs(m, 'steel', [(math.cos(i * 2 * math.pi / bolts) * rad * .82, math.sin(i * 2 * math.pi / bolts) * rad * .82, t / 2) for i in range(bolts)], rad * .09, .012, rot())


def handwheel(m, loc, r, rad, mat='paint_red', spokes=5, sides=24):
    """Rim in the xy plane of its frame, nut on +z."""
    with m.at(loc, r):
        m.ring(mat, rad, rad * .085, sides=sides, seg=8)
        m.cyl(mat, rad * .19, rad * .30, (0, 0, -.0), sides=12, bevel=.004)
        for i in range(spokes):
            with m.at((0, 0, 0), rot(z=i * 360 / spokes)):
                m.box(mat, (rad * .86, rad * .12, rad * .07), (rad * .55, 0, 0), bevel=.003)
        m.cyl('steel', rad * .09, rad * .16, (0, 0, rad * .2), sides=6, bevel=0, smooth=False)


@prop
def flood_pump(m):
    """The big one. Its face, with the wheel, is at -Y. Intake left, outlet up and right."""
    for y in (-.36, .36):
        m.box('paint_dark', (1.9, .10, .11), (0, y, .075), bevel=.010)
        for x in (-.95, .95):
            m.box('paint_dark', (.09, .10, .16), (x * .97, y, .12), rot(y=20 if x > 0 else -20), bevel=.008)
    for x in (-.55, .05, .62):
        m.box('paint_dark', (.10, .64, .08), (x, 0, .10), bevel=0)
    # Volute: a snail in yellow.
    c = V((-.42, 0, .62))
    rings, n = [], 26
    for i in range(n + 1):
        t = i / n
        a = math.radians(-60 + 360 * t)
        rr = .30 + .10 * t
        tr = .11 + .075 * t
        d = V((math.cos(a), 0, math.sin(a)))
        rings.append([c + d * (rr + tr * .85 * math.cos(q)) + V((0, tr * math.sin(q), 0)) for q in [2 * math.pi * k / 10 for k in range(10)]])
    loft(m, 'paint_yellow', rings, smooth=True)
    m.cyl('paint_yellow', .33, .20, c, FRONT, sides=26, bevel=.02)
    a = math.radians(300)
    e = c + V((math.cos(a), 0, math.sin(a))) * .40
    # Outlet, rising to a flange and an elbow.
    out = c + V((.40, 0, .02))
    m.tube('paint_yellow', [c + V((.16, 0, -.37)), c + V((.36, 0, -.21)), c + V((.45, 0, .06)), c + V((.45, 0, .36)), c + V((.45, 0, .56))], [.175, .170, .150, .130, .130], sides=14, res=4)
    flange(m, c + V((.45, 0, .58)), rot(), .19, 'steel_dark')
    m.tube('steel_dark', [c + V((.45, 0, .60)), c + V((.45, 0, .72)), c + V((.52, 0, .84)), c + V((.66, 0, .88)), c + V((.78, 0, .88))], .115, sides=14, res=4)
    flange(m, c + V((.80, 0, .88)), RIGHT, .175, 'steel_dark')
    # Cover plate and bearing cap on the face.
    m.cyl('paint_yellow', .27, .04, c + V((0, -.12, 0)), FRONT, sides=26, bevel=.006)
    studs(m, 'steel', [c + V((math.cos(i * math.pi / 6) * .235, -.14, math.sin(i * math.pi / 6) * .235)) for i in range(12)], .017, .016)
    m.cyl('steel_dark', .13, .10, c + V((0, -.18, 0)), FRONT, sides=18, bevel=.010)
    m.cyl('steel', .035, .20, c + V((0, -.26, 0)), FRONT, sides=10, bevel=0)
    with m.part('wheel', pivot=c + V((0, -.36, 0))):
        handwheel(m, c + V((0, -.36, 0)), FRONT, .22)
    # Intake.
    m.tube('steel_dark', [c + V((-.30, .06, -.10)), c + V((-.52, .06, -.10))], .13, sides=14)
    flange(m, c + V((-.52, .06, -.10)), RIGHT, .18, 'steel_dark')
    hose(m, [c + V((-.53, .06, -.10)), (-1.16, .06, .42), (-1.36, -.10, .16), (-1.22, -.52, .125), (-.72, -.80, .125), (-.1, -.78, .125), (.42, -.86, .125)], .115, res=11, sides=11)
    m.cyl('steel', .125, .10, (.47, -.868, .125), rot(z=-8) @ RIGHT, sides=14, bevel=.006)
    m.cyl('perforated', .118, .20, (.60, -.886, .125), rot(z=-8) @ RIGHT, sides=14, bevel=0)
    # Motor, with fins and a fan cowl.
    q = V((.50, .02, .50))
    m.cyl('steel_dark', .15, .14, (.13, .02, .50), RIGHT, sides=18, bevel=.010)
    m.cyl('paint_dark', .245, .66, q, RIGHT, sides=22, bevel=.012)
    for i in range(20):
        a = i * 2 * math.pi / 20
        if math.sin(a) > -.8:
            m.box('paint_dark', (.58, .012, .035), q + V((0, math.cos(a) * .258, math.sin(a) * .258)), rot(x=math.degrees(a) - 90), bevel=0)
    m.cyl('paint_yellow', .275, .13, q + V((.38, 0, 0)), RIGHT, sides=22, bevel=.018)
    for i in range(3):
        m.ring('void', .07 + i * .06, .008, q + V((.446, 0, 0)), RIGHT, sides=16, seg=4)
    m.box('paint_dark', (.30, .20, .16), q + V((0, -.03, .30)), bevel=.012)
    m.box('plastic', (.16, .004, .07), q + V((0, -.132, .31)), bevel=0)
    m.text('plastic_red', 'PUMP 2', .026, q + V((0, -.1348, .31)), depth=0)
    m.box('paint_dark', (.5, .34, .10), (.5, .02, .20), bevel=.006)
    m.box('hazard', (.62, .006, .09), (.5, -.412, .078), bevel=0)
    m.tube('rubber', [q + V((.10, .06, .36)), q + V((.2, .2, .42)), q + V((.3, .42, .1)), (.7, .5, .02), (1.0, .55, .018)], .018, sides=6, res=4)
    # Lifting eye and pressure gauge.
    m.ring('steel_dark', .05, .014, c + V((-.04, 0, .485)), FRONT, sides=14, seg=6)
    m.tube('brass_dark', [c + V((.45, -.11, .40)), c + V((.45, -.22, .42))], .012, sides=6)
    m.cyl('brass', .055, .03, c + V((.45, -.235, .43)), FRONT, sides=16, bevel=.005)
    m.cyl('plastic', .045, .003, c + V((.45, -.2515, .43)), FRONT, sides=16, bevel=0)
    with m.at(c + V((.45, -.2535, .43)), rot(y=-70)):
        quads(m, 'plastic_red', [(0, .015, .005, .04)])
    return {'views': [{'eye': (1.5, -3.2, 1.8), 'aim': (-.1, 0, .6)}, {'eye': (-2.2, -2.6, 1.2), 'aim': (-.2, 0, .6)}]}


@prop
def vehicle_lift(m):
    """Two posts, 3.3 m apart overall. The arms part is the whole moving set, at its lowest."""
    X, H = 1.52, 3.0
    for s in (-1, 1):
        x = s * X
        # Post: a C section open towards the middle.
        m.box('paint_red', (.03, .30, H - .05), (x + s * .11, 0, H / 2), bevel=.004)
        for y in (-.14, .14):
            m.box('paint_red', (.24, .025, H - .05), (x, y, H / 2), bevel=.004)
            m.box('paint_red', (.03, .07, H - .05), (x - s * .11, y * .80, H / 2), bevel=.004)
        m.box('steel_dark', (.46, .58, .025), (x + s * .03, 0, .0125), bevel=.004)
        studs(m, 'steel', [(x + s * .03 + a * .18, b * .24, .025) for a in (-1, 1) for b in (-1, 1)], .022, .03, rot())
        for y in (-1, 1):
            m.prism('paint_red', [(0, 0), (.13, 0), (0, .22)], .02, (x + s * .02 - .01, y * .155, .025), rot(z=90 * y), bevel=0)
        m.box('hazard', (.245, .004, .40), (x, -.1545, .55), bevel=0)
        m.cyl('chrome', .028, H - .5, (x + s * .02, .05, H / 2 + .05), sides=10, bevel=0)
        for y in (-.06,):
            m.tube('steel', [(x + s * .05, y, .1), (x + s * .05, y, H - .1)], .008, sides=5)
    m.box('paint_red', (2 * X + .28, .22, .14), (0, 0, H - .02), bevel=.010)
    m.box('hazard', (.9, .004, .12), (0, -.1125, H - .02), bevel=0)
    # Power pack on the left post.
    m.box('paint_dark', (.22, .20, .34), (-X - .02, -.26, 1.35), bevel=.012)
    m.cyl('steel_dark', .085, .26, (-X - .02, -.27, 1.66), sides=16, bevel=.012)
    m.cyl('glow_red', .022, .02, (-X + .04, -.368, 1.44), FRONT, sides=12, bevel=.004, emit=.5)
    m.cyl('plastic', .022, .02, (-X - .06, -.368, 1.44), FRONT, sides=12, bevel=.004)
    m.tube('steel', [(-X - .12, -.33, 1.28), (-X - .12, -.48, 1.24)], .009, sides=6)
    m.ball('plastic_red', .022, (-X - .12, -.49, 1.236), seg=10, rings=6)
    m.tube('rubber', [(-X, -.20, 1.60), (-X - .02, -.175, 2.2), (-X, -.172, 2.80), (-X + .10, -.170, 2.94), (-X + .24, -.150, 2.985), (-X + .34, -.105, 2.985)], .012, sides=6, res=3)
    with m.part('arms', pivot=(0, 0, 0)):
        for s in (-1, 1):
            x = s * X
            m.box('paint_dark', (.17, .22, .62), (x - s * .02, 0, .42), bevel=.008)
            m.box('paint_dark', (.20, .52, .14), (x - s * .16, 0, .20), bevel=.012)
            for y in (-1, 1):
                p = V((x - s * .18, y * .19, .20))
                e = V((x - s * .92, y * .82, .20))
                m.cyl('steel_dark', .06, .18, p, sides=14, bevel=.006)
                mid = p.lerp(e, .55)
                bar(m, 'paint_yellow', p, mid, .13, .10, bevel=.008)
                bar(m, 'steel', p.lerp(e, .4), e, .095, .070, bevel=.005)
                m.cyl('steel_dark', .055, .10, e + V((0, 0, .02)), sides=14, bevel=.004)
                m.cyl('rubber', .075, .03, e + V((0, 0, .085)), sides=16, bevel=.006)
    return {'views': [{'lens': 55}, {'eye': (-3.0, -2.6, 1.7), 'aim': (-1.2, 0, .9), 'lens': 45}]}


def _engine(m, loc=(0, 0, 0), r=None, small=False):
    """Straight four on a cradle, length along x."""
    sd = 10 if small else 18
    with m.at(loc, r):
        for x in (-.28, .28):
            m.box('walnut', (.10, .62, .09), (x, 0, .045), bevel=.004)
        m.prism('rust', [(-.13, 0), (.13, 0), (.17, .12), (.17, .15), (-.17, .15), (-.17, .12)], .60, (.30, 0, .09), rot(z=90), bevel=.006)
        m.box('steel_dark', (.66, .30, .26), (0, 0, .37), bevel=.010)
        m.box('steel', (.64, .28, .12), (0, 0, .56), bevel=.008)
        m.box('steel_dark', (.665, .31, .012), (0, 0, .50), bevel=0)
        m.box('paint_red', (.58, .20, .075), (0, 0, .655), bevel=.016, segs=2)
        m.cyl('paint_black', .035, .03, (.17, 0, .70), sides=sd, bevel=.004)
        for i in range(4):
            x = -.225 + i * .15
            m.tube('rust', [(x, -.14, .56), (x, -.23, .55), (x + (.0 - x) * .25, -.27, .46), (x * .35, -.27, .33)], .026, sides=6 if small else 8, res=2 if small else 4)
            m.tube('steel', [(x, .14, .57), (x, .24, .60), (x, .27, .66)], .024, sides=6 if small else 8, res=2 if small else 3)
            if not small:
                m.tube('rubber', [(x, .02, .69), (x, .02, .73), (x - .02, .10, .74), (.25, .16, .70), (.30, .17, .60)], .007, sides=5, res=3)
                m.cyl('steel_dark', .02, .03, (x, -.155, .40), FRONT, sides=8, bevel=0)
        m.box('rust', (.18, .09, .07), (0, -.27, .30), bevel=.008)
        m.box('steel', (.56, .08, .06), (0, .28, .69), bevel=.01)
        for z, q in ((.26, .095), (.60, .075), (.45, .05)):
            m.cyl('steel_dark', q, .035, (-.355, .0 if z != .45 else .13, z), RIGHT, sides=sd, bevel=.006)
        m.cyl('steel_dark', .20, .04, (.36, 0, .31), RIGHT, sides=sd + 4, bevel=.004)
        m.cyl('paint_dark', .055, .12, (.12, -.20, .22), rot(x=70), sides=sd, bevel=.008)
        if not small:
            studs(m, 'steel', [(x, y, .6205) for x in (-.29, -.1, .1, .29) for y in (-.12, .12)], .012, .012, rot())
            # Belt.
            m.tube('rubber', [(-.375, .09, .27), (-.375, .075, .60), (-.375, 0, .68), (-.375, -.075, .60), (-.375, -.09, .27), (-.375, 0, .165), (-.375, .09, .26)], .009, sides=4, res=4)
            m.box('paper', (.10, .003, .07), (.18, -.153, .45), rot(y=8), bevel=0)


@prop
def engine_block(m):
    _engine(m)
    return {'views': [{}, {'eye': (-1.1, -1.0, .95)}]}


@prop
def tyre_stack(m):
    R = m.rng
    for i in range(5):
        with m.at((R.uniform(-.05, .05), R.uniform(-.05, .05), .098 + i * .188), rot(z=R.uniform(0, 90), x=R.uniform(-2, 2), y=R.uniform(-2, 2))):
            tyre(m, .32, .19, 20, True)
    with m.at((.52, -.10, .27), rot(z=14) @ rot(y=70)):
        tyre(m, .32, .19, 20, True)
    m.sheet('paper', .21, .297, (.02, -.02, .96), rot(z=25), curl=.03, crumple=.02, res=(2, 3))


@prop
def tool_chest(m):
    W, D, H = .76, .46, .98
    for x in (-1, 1):
        for y in (-1, 1):
            castor(m, (x * (W / 2 - .06), y * (D / 2 - .06), 0), .045, yaw=20 * x)
    m.box('paint_red', (W, D, H - .14), (0, 0, .12 + (H - .14) / 2), bevel=.010, segs=2)
    z = .14
    for h in (.22, .17, .12, .12, .09, .09):
        m.box('paint_red', (W - .05, .02, h - .010), (0, -D / 2 - .006, z + h / 2), bevel=.004)
        m.box('steel', (W - .06, .022, .018), (0, -D / 2 - .020, z + h - .018), bevel=.004)
        if h > .1:
            m.box('plastic', (.09, .002, .03), (-.24, -D / 2 - .0168, z + h / 2 - .01), bevel=0)
        z += h
    m.box('paint_dark', (W + .02, D + .02, .03), (0, 0, H - .005), bevel=.005)
    m.box('rubber', (W - .04, D - .04, .006), (0, 0, H + .012), bevel=0)
    m.tube('steel', [(W / 2, -.15, .80), (W / 2 + .06, -.15, .82), (W / 2 + .06, .15, .82), (W / 2, .15, .80)], .012, sides=8, smooth_path=False)
    # Tools left out.
    for i, (x, y, a, L) in enumerate(((-.22, -.05, 20, .26), (-.12, .02, -12, .22), (.18, .06, 70, .30))):
        with m.at((x, y, H + .022), rot(z=a)):
            m.box('chrome', (.020, L, .010), bevel=.002)
            m.cyl('chrome', .024, .013, (0, L / 2, 0), sides=6, bevel=0, smooth=False)
            m.cyl('chrome', .020, .013, (0, -L / 2, 0), sides=10, bevel=0)
    with m.at((.10, -.12, H + .03), rot(z=-24)):
        m.tube('plastic_red', [(-.17, 0, 0), (-.05, 0, 0)], .016, sides=8)
        m.tube('chrome', [(-.05, 0, 0), (.10, 0, 0)], .005, sides=6)
    m.cyl('rust', .05, .10, (.29, .12, H + .065), sides=12, bevel=.004)
    mark(m, .10, (.26, -D / 2 - .016, .25), mat='paint_white', sq=None, depth=.002)


@prop
def work_lamp(m):
    c = V((0, 0, 1.52))
    for a in (90, 210, 330):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        m.tube('steel_dark', [d * .05 + V((0, 0, .98)), d * .52 + V((0, 0, .02))], .014, sides=7)
        m.tube('steel', [d * .30 + V((0, 0, .49)), V((0, 0, .40))], .007, sides=5)
        m.cyl('rubber', .022, .04, d * .525 + V((0, 0, .02)), sides=8, bevel=0)
    m.tube('steel', [(0, 0, .35), (0, 0, 1.50)], .017, sides=8)
    m.cyl('paint_yellow', .034, .09, (0, 0, .99), sides=12, bevel=.005)
    m.box('plastic_red', (.05, .02, .02), (.045, 0, 1.0), bevel=.004)
    m.tube('steel_dark', [(-.42, 0, 1.52), (.42, 0, 1.52)], .015, sides=8)
    for s in (-1, 1):
        with m.at((s * .23, -.02, 1.60), rot(x=9, z=s * 7)):
            m.box('paint_yellow', (.34, .12, .25), (0, .02, 0), bevel=.012, taper=(1, 1))
            for i in range(5):
                m.box('paint_dark', (.29, .035, .012), (0, .095, -.09 + i * .045), bevel=0)
            frame(m, 'paint_dark', .36, .27, .025, .025, (0, -.040, 0), lip=.010, bevel=.003)
            m.box('lamp_white', (.31, .006, .22), (0, -.045, 0), bevel=0)
            for x in (-.09, 0, .09):          # guard
                m.box('steel_dark', (.006, .006, .24), (x, -.072, 0), bevel=0)
            for z in (-.045, .045):
                m.box('steel_dark', (.33, .006, .006), (0, -.072, z), bevel=0)
            m.tube('steel_dark', [(-.185, .02, .0), (-.185, .0, -.13), (.185, .0, -.13), (.185, .02, 0)], .009, sides=5, smooth_path=False)
    m.tube('rubber', [(.10, .06, 1.52), (.05, .05, 1.2), (.03, .03, .8), (.06, .05, .3), (.18, .14, .02), (.42, .10, .012), (.60, .30, .012)], .009, sides=5, res=4)
    return {'views': [{'eye': (1.1, -2.6, 1.6)}]}


@prop
def gantry_hook(m):
    """Origin at the underside of the beam. The hook hangs to -2.5 m."""
    m.box('steel_dark', (.36, .20, .035), (0, 0, -.10), bevel=.006)
    for x in (-.12, .12):
        for y in (-1, 1):
            m.cyl('steel_dark', .055, .03, (x, y * .10, -.045), FRONT, sides=14, bevel=.004)
        m.box('steel_dark', (.03, .24, .10), (x, 0, -.075), bevel=0)
    m.box('paint_yellow', (.56, .28, .30), (0, 0, -.30), bevel=.03, segs=2)
    m.cyl('paint_dark', .13, .16, (.35, 0, -.30), RIGHT, sides=18, bevel=.012)
    m.cyl('paint_dark', .11, .10, (-.32, 0, -.30), RIGHT, sides=18, bevel=.012)
    m.box('hazard', (.44, .004, .08), (0, -.1415, -.38), bevel=0)
    m.box('plastic', (.18, .004, .08), (0, -.1415, -.26), bevel=0)
    m.text('plastic_dark', '2 T', .05, (0, -.1438, -.26), depth=0)
    m.cyl('steel_dark', .05, .05, (0, 0, -.46), sides=14, bevel=.006)

    def chain(x, z0, z1, rad=.017, t=.0055):
        n = int((z0 - z1) / (rad * 2.5))
        for i in range(n):
            z = z0 - (i + .5) * (z0 - z1) / n
            with m.at((x, 0, z), rot(z=90 * (i % 2) + 20) @ FRONT, scale=(1, 1.65, 1)):
                m.ring('steel', rad, t, sides=6, seg=3)
    chain(-.03, -.48, -2.06)
    chain(.03, -.48, -2.06)
    m.box('paint_yellow', (.13, .09, .20), (0, 0, -2.13), bevel=.02, segs=2)
    m.box('hazard', (.10, .004, .10), (0, -.0465, -2.13), bevel=0)
    m.cyl('steel_dark', .028, .06, (0, 0, -2.25), sides=12, bevel=.004)
    pts = [(0, 0, -2.26), (0, 0, -2.31), (.035, 0, -2.35), (.075, 0, -2.41), (.055, 0, -2.475), (0, 0, -2.505), (-.06, 0, -2.475), (-.080, 0, -2.42), (-.078, 0, -2.385)]
    m.tube('steel_dark', pts, [.020, .022, .026, .030, .032, .032, .026, .019, .012], sides=10, res=4)
    bar(m, 'steel', (-.078, 0, -2.388), (.018, 0, -2.322), .022, .008, bevel=0)
    # Pendant control.
    m.tube('rubber', [(.24, -.08, -.42), (.27, -.10, -.9), (.29, -.10, -1.45), (.29, -.10, -1.62)], .009, sides=5, res=3)
    m.box('paint_yellow', (.055, .05, .20), (.29, -.10, -1.71), bevel=.010)
    for z, c in ((-1.655, 'plastic_red'), (-1.70, 'plastic_dark'), (-1.74, 'plastic_dark')):
        m.cyl(c, .012, .012, (.29, -.129, z), FRONT, sides=8, bevel=0)
    return {'views': [{'floor': False}, {'eye': (.7, -1.1, -1.9), 'aim': (0, 0, -2.2), 'floor': False}]}


@prop
def jersey_barrier(m):
    """2 m."""
    out = [(-.30, 0), (.30, 0), (.30, .08), (.17, .30), (.10, .82), (-.10, .82), (-.17, .30), (-.30, .08)]
    n, rings = 6, []
    for i in range(n + 1):
        x = -1.0 + 2 * i / n
        ring = []
        for j, (y, z) in enumerate(out):
            q = V((x, y, z))
            if j not in (0, 1) and m.rng.random() < .45:
                q -= V((0, math.copysign(m.rng.uniform(0, .010 if z > .2 else .022), y), m.rng.uniform(0, .02) if z > .7 else 0))
            ring.append(q)
        rings.append(ring)
    loft(m, 'concrete', rings, bevel=.014, sharp=24)
    for x in (-.55, .55):
        m.box('void', (.32, .605, .07), (x, 0, .034), bevel=0)
        m.tube('rust', [(x - .05, 0, .80), (x - .05, 0, .87), (x + .05, 0, .87), (x + .05, 0, .80)], .010, sides=6, smooth_path=False)
    for s in (-1, 1):
        for y in (-1, 1):
            m.tube('steel_dark', [(s * .98, y * .05, .55 + .04 * s), (s * 1.045, y * .02, .55 + .04 * s)], .012, sides=6)
        # One stencilled stripe to a bay, laid on the chipped face itself.
        lo, hi = (7 - 1, 5) if s > 0 else (3, 4)
        for i in range(n):
            q = []
            for u, t in ((.18, .20), (.68, .20), (.82, .47), (.32, .47)):
                u = u if s > 0 else 1 - u
                q.append(rings[i][lo].lerp(rings[i + 1][lo], u).lerp(rings[i][hi].lerp(rings[i + 1][hi], u), t) + V((0, -s * .004, 0)))
            m.add('paint_yellow' if i % 2 else 'paint_red', q, [(0, 1, 2, 3)])


@prop
def forklift(m):
    """Forks towards -Y. 1.15 x 2.75 x 2.15."""
    # Chassis and counterweight.
    m.box('paint_yellow', (1.02, 1.15, .42), (0, .20, .50), bevel=.03, segs=2)
    loft(m, 'paint_dark', [[(x, y, z) for x, y in rrect(1.04, .50, .12, 3, (0, yy))] for z, yy in ((.24, .92), (.40, .95), (.80, .95), (.98, .88))], bevel=.02, sharp=50)
    m.box('hazard', (.80, .01, .12), (0, 1.203, .60), bevel=0)
    m.box('paint_yellow', (.86, .62, .30), (0, .56, .84), bevel=.03, segs=2)      # engine cover
    m.box('paint_dark', (.98, .46, .05), (0, -.16, .47), bevel=.004)               # step
    m.vents('paint_dark', .34, .16, 5, (.512, .5, .60), rot(z=90))
    m.vents('paint_dark', .34, .16, 5, (-.512, .5, .60), rot(z=-90))
    m.text('paint_dark', 'RL 3', .13, (.512, .05, .60), rot(z=90), depth=0)
    m.text('paint_dark', 'RL 3', .13, (-.512, .05, .60), rot(z=-90), depth=0)
    # Seat and controls.
    cushion(m, 'leather', (.46, .46, .13), (0, .42, 1.05), n=(4, 4, 2), p=6)
    cushion(m, 'leather', (.44, .12, .42), (0, .66, 1.28), rot(x=-10), n=(4, 2, 4), p=6)
    m.box('paint_yellow', (.78, .14, .56), (0, -.34, .92), rot(x=-8), bevel=.02)
    m.tube('steel_dark', [(0, -.28, 1.15), (0, -.10, 1.24)], .022, sides=8)
    m.ring('plastic_dark', .155, .014, (0, -.09, 1.245), rot(x=-28), sides=18, seg=5)
    m.box('plastic_dark', (.30, .025, .025), (0, -.09, 1.245), rot(x=-28), bevel=0)
    for i in range(3):
        m.tube('steel', [(.22 + i * .05, -.26, 1.18), (.22 + i * .05, -.22, 1.33)], .007, sides=5)
        m.ball('plastic_red' if i == 1 else 'plastic_dark', .017, (.22 + i * .05, -.22, 1.34), seg=8, rings=5)
    # Overhead guard.
    for s in (-1, 1):
        bar(m, 'paint_dark', (s * .44, -.42, .60), (s * .40, -.22, 2.08), .055, .055, up=(1, 0, 0), bevel=.006)
        bar(m, 'paint_dark', (s * .44, .92, .92), (s * .40, .74, 2.08), .055, .055, up=(1, 0, 0), bevel=.006)
        m.box('paint_dark', (.06, 1.06, .055), (s * .40, .26, 2.10), bevel=.006)
    for i in range(7):
        m.box('paint_dark', (.80, .03, .035), (0, -.24 + i * .165, 2.10), bevel=0)
    m.cyl('glow_amber', .045, .08, (.28, .72, 2.17), sides=12, bevel=.012, emit=.25)
    for s in (-1, 1):
        m.cyl('paint_dark', .07, .07, (s * .36, -.34, 1.93), FRONT, sides=14, bevel=.008)
        m.cyl('lamp_dead', .058, .01, (s * .36, -.378, 1.93), FRONT, sides=14, bevel=0)
    # Mast, carriage, forks.
    for s in (-1, 1):
        m.box('steel_dark', (.07, .12, 2.05), (s * .33, -.60, 1.12), bevel=.006)
        m.box('steel', (.05, .09, 1.95), (s * .25, -.62, 1.16), bevel=.004)
        m.cyl('chrome', .03, 1.5, (s * .16, -.58, 1.0), sides=10, bevel=0)
        m.cyl('paint_dark', .045, .8, (s * .16, -.58, .60), sides=10, bevel=.004)
        m.box('steel', (.020, .012, 1.4), (s * .08, -.60, 1.30), bevel=0)
        # Fork.
        bv = [(-.02, 0), (.025, 0), (.025, .66), (-.02, .66)]
        m.box('steel_dark', (.11, .045, .62), (s * .27, -.765, .42), bevel=.004)
        loft(m, 'steel_dark', [[(s * .27 + x * w, y, z) for x, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))] for y, w, z0, z1 in ((-.75, .055, .10, .15), (-1.35, .055, .10, .145), (-1.62, .042, .10, .118))], bevel=.003)
        tubes = m.tube('rubber', [(s * .20, -.55, .5), (s * .21, -.52, 1.2), (s * .20, -.54, 2.0)], .012, sides=5, res=3)
    for z in (.26, .62):
        m.box('paint_dark', (.92, .05, .09), (0, -.72, z), bevel=.006)
    for z in (.20, 1.15, 2.10):
        m.box('steel_dark', (.64, .06, .08), (0, -.57, z), bevel=.004)
    for i in range(6):
        m.box('paint_dark', (.03, .03, .55), (-.40 + i * .16, -.71, .92), bevel=0)
    m.box('paint_dark', (.86, .03, .035), (0, -.71, 1.19), bevel=0)
    # Wheels: solid tyres.
    for y, q, w, x in ((-.32, .30, .24, .47), (.86, .23, .18, .45)):
        for s in (-1, 1):
            with m.at((s * x, y, q), RIGHT if s > 0 else LEFT):
                tyre(m, q, w, 18)
                m.lathe('paint_yellow', [(q * .66, w * .40), (q * .50, w * .20), (q * .3, w * .26), (0, w * .27)], sides=16, caps=False)
                studs(m, 'steel', [(math.cos(i * 1.047) * q * .38, math.sin(i * 1.047) * q * .38, w * .235) for i in range(6)], .014, .014, rot())
    return {'views': [{'eye': (2.6, -3.4, 2.2), 'aim': (0, -.2, 1.0)}, {'eye': (-2.6, 3.2, 2.0), 'aim': (0, 0, 1.0)}]}


@prop
def pipe_manifold(m):
    """2.4 m wide, 2.3 high, back at y = 0, standing on the floor. The valves turn about Y."""
    m.box('paint_dark', (2.4, .03, 1.9), (0, -.015, 1.15), bevel=.004)
    for x in (-1.12, 1.12):
        m.box('steel_dark', (.09, .10, 2.3), (x, -.06, 1.15), bevel=.006)
    studs(m, 'steel', [(x, -.03, z) for x in (-.98, -.33, .33, .98) for z in (.26, 2.04)], .018, .012)
    y = -.24
    # Headers.
    for z, c, rr in ((1.92, 'paint_red', .11), (.42, 'paint_grey', .13)):
        m.cyl(c, rr, 2.34, (0, y, z), RIGHT, sides=18, bevel=.01)
        for s in (-1, 1):
            flange(m, (s * 1.16, y, z), RIGHT if s > 0 else LEFT, rr * 1.45)
            m.box('steel_dark', (.05, .22, .05), (s * .86, -.13, z - rr - .02), bevel=0)
            m.ring('steel_dark', rr + .006, .012, (s * .86, y, z), RIGHT, sides=18, seg=5)
    # Two valved risers and a bypass.
    for i, x in enumerate((-.58, .58)):
        m.cyl('paint_grey', .085, 1.30, (x, y, 1.17), sides=16, bevel=0)
        for z in (.62, 1.74):
            flange(m, (x, y, z), rot(), .135, bolts=6, sides=16)
        for z in (.96, 1.38):
            flange(m, (x, y, z), rot(), .15, bolts=6, sides=16)
        m.ball('steel_dark', .165, (x, y, 1.17), seg=16, rings=9, scale=(1, 1, 1.05))
        m.cyl('steel_dark', .085, .16, (x, y - .17, 1.17), FRONT, sides=14, bevel=.006)
        flange(m, (x, y - .25, 1.17), FRONT, .115, bolts=6, sides=16)
        m.cyl('steel', .022, .20, (x, y - .34, 1.17), FRONT, sides=10, bevel=0)
        for s in (-1, 1):
            m.box('steel_dark', (.022, .13, .03), (x + s * .055, y - .32, 1.17), bevel=0)
        m.box('steel_dark', (.15, .03, .045), (x, y - .385, 1.17), bevel=.005)
        with m.part(f'valve_{i}', pivot=(x, y - .44, 1.17)):
            handwheel(m, (x, y - .44, 1.17), FRONT, .27, spokes=5, sides=26)
        m.box('plastic', (.20, .012, .075), (x, y - .095, 1.565), bevel=.002)
        m.text('plastic_red' if i else 'plastic_dark', ('INTAKE', 'OVERFLOW')[i], .024 if i else .028, (x, y - .1022, 1.565), depth=0)
    m.tube('brass_dark', [(-.14, y, .52), (-.14, y, .86), (0, y - .02, 1.0), (0, y - .02, 1.34), (.14, y, 1.48), (.14, y, 1.84)], .038, sides=10, res=4)
    for z in (1.06, 1.28):
        m.cyl('brass', .058, .035, (0, y - .02, z), sides=6, bevel=.004, smooth=False)
    # Gauges on a brass rail.
    for i, x in enumerate((-.22, 0, .22)):
        m.tube('brass_dark', [(x, y - .05, 1.96), (x, y - .16, 1.99), (x, y - .16, 2.10)], .011, sides=6, res=2)
        m.cyl('brass', .072, .045, (x, y - .165, 2.16), FRONT, sides=20, bevel=.007)
        m.cyl('plastic', .060, .003, (x, y - .189, 2.16), FRONT, sides=18, bevel=0)
        for k in range(7):
            with m.at((x, y - .191, 2.16), rot(y=-120 + k * 40)):
                quads(m, 'plastic_red' if k == 6 else 'plastic_dark', [(0, .049, .004, .012)])
        with m.at((x, y - .192, 2.16), rot(y=(-80, 30, 118)[i])):
            quads(m, 'plastic_red', [(0, .018, .005, .052)])
    # Drain and drips.
    m.tube('paint_grey', [(.0, y, .30), (.0, y, .18), (.0, y - .04, .06)], .045, sides=10, res=3)
    m.cyl('steel_dark', .062, .05, (0, y - .035, .06), rot(x=-14), sides=12, bevel=0)
    m.box('hazard', (2.05, .004, .12), (0, -.0325, .27), bevel=0)
    return {'views': [{'lens': 55}, {'eye': (1.5, -1.9, 1.6), 'aim': (.4, -.2, 1.25)}]}


@prop
def suppression_cylinder(m):
    """The one that goes off. White, one red band, brass valve."""
    r = .195
    m.lathe('steel_dark', [(.165, 0), (.185, .0), (.190, .06), (.175, .075), (.168, .07)], sides=24, caps=False)
    m.lathe('paint_white', [(.17, .05), (r, .085), (r, .92), (.186, .975), (.155, 1.020), (.105, 1.050), (.06, 1.060)], sides=26, caps=True)
    m.lathe('paint_red', [(r + .002, .60), (r + .005, .604), (r + .005, .776), (r + .002, .78)], sides=26, caps=False)
    m.lathe('hazard', [(r + .0015, .10), (r + .0015, .19)], sides=26, caps=False)
    # Shoulder guard with hand holes.
    m.lathe('steel_dark', [(.120, 1.03), (.135, 1.03), (.135, 1.225), (.128, 1.235), (.120, 1.225), (.120, 1.03)], r=rot(z=-60), sides=18, arc=300, caps=False)
    for a in (-150, -30, 90):
        m.lathe('void', [(.1358, 1.135), (.1358, 1.195)], r=rot(z=a - 17), sides=3, arc=34, caps=False)
    # Valve.
    m.cyl('brass', .040, .05, (0, 0, 1.075), sides=14, bevel=.005)
    m.cyl('brass', .028, .10, (0, 0, 1.14), sides=12, bevel=.004)
    m.cyl('brass', .018, .10, (0, -.055, 1.135), FRONT, sides=10, bevel=.003)
    m.cyl('brass_dark', .028, .025, (0, -.105, 1.135), FRONT, sides=6, bevel=0, smooth=False)
    handwheel(m, (0, 0, 1.215), rot(), .058, spokes=4, sides=16)
    m.cyl('brass', .030, .022, (.055, 0, 1.125), RIGHT, sides=14, bevel=.004)
    m.tube('brass_dark', [(0, 0, 1.125), (.05, 0, 1.125)], .008, sides=6)
    # Print.
    mark(m, .15, (0, -r - .0045, .688), mat='paint_white', sq=None, depth=.002)
    m.text('plastic_red', 'SUPPRESSANT', .026, (0, -r - .003, .53), depth=0, spacing=1.04)
    m.text('plastic_dark', 'UNDER PRESSURE', .013, (0, -r - .002, .485), depth=0)
    m.prism('paint_yellow', [(-.062, 0), (0, -.062), (.062, 0), (0, .062)], .002, (0, -r - .0035, .375), bevel=0)
    m.prism('plastic_dark', [(-.012, -.006), (.012, -.006), (.018, .036), (-.018, .036)], .001, (0, -r - .0045, .372), bevel=0)
    quads(m, 'plastic_dark', [(0, .350, .018, .014)], (0, -r - .0045, 0))
    return {'views': [{}, {'eye': (.25, -.8, 1.35), 'aim': (0, 0, 1.0)}]}


@prop
def control_panel(m):
    """0.8 x 1.1, origin at its centre on the wall. The lever is up; it turns about X."""
    m.box('hazard', (.84, .02, 1.14), (0, -.010, 0), bevel=0)
    m.box('paint_grey', (.76, .14, 1.06), (0, -.075, 0), bevel=.014, segs=2)
    y = -.145
    frame(m, 'steel_dark', .70, 1.0, .018, .010, (0, y, 0), bevel=.002)
    studs(m, 'steel', [(s * .32, y - .008, t * .47) for s in (-1, 1) for t in (-1, 1)], .014, .008)
    # Lever slot.
    m.box('paint_black', (.26, .05, .52), (-.14, y - .015, -.10), bevel=.010)
    m.box('void', (.06, .004, .42), (-.14, y - .0415, -.10), bevel=0)
    for s in (-1, 1):
        m.box('steel', (.035, .07, .12), (-.14 + s * .052, y - .055, -.10), bevel=.008)
    m.text('plastic', 'RUN', .026, (-.215, y - .0405, .11), depth=0)
    m.text('plastic', 'OFF', .026, (-.215, y - .0405, -.31), depth=0)
    with m.part('lever', pivot=(-.14, y - .065, -.10)):
        c = V((-.14, y - .065, -.10))
        m.cyl('steel_dark', .036, .070, c, RIGHT, sides=14, bevel=.004)
        d = V((0, -math.sin(math.radians(38)), math.cos(math.radians(38))))
        m.tube('steel', [c, c + d * .24], .016, sides=10)
        m.tube('paint_red', [c + d * .19, c + d * .215, c + d * .35, c + d * .375], [.022, .030, .030, .020], sides=14, smooth_path=False)
        m.cyl('paint_red', .034, .15, c + d * .375, RIGHT, sides=14, bevel=.012) 
    with m.part('lamp', pivot=(.20, y - .02, .33)):
        m.ball('glow_red', .052, (.20, y - .02, .33), FRONT, seg=16, rings=6, cut=(.5, 1))
    m.cyl('steel', .070, .025, (.20, y - .010, .33), FRONT, sides=20, bevel=.005)
    for a in range(3):          # lamp cage
        with m.at((.20, y - .02, .33), rot(y=a * 60)):
            m.tube('steel_dark', [(-.062, 0, 0), (-.045, -.050, 0), (0, -.068, 0), (.045, -.050, 0), (.062, 0, 0)], .004, sides=4, res=2)
    # Gauge, buttons, plate.
    m.cyl('steel', .075, .03, (.20, y - .015, .10), FRONT, sides=22, bevel=.006)
    m.cyl('plastic', .062, .003, (.20, y - .0315, .10), FRONT, sides=20, bevel=0)
    for k in range(7):
        with m.at((.20, y - .0335, .10), rot(y=-120 + k * 40)):
            quads(m, 'plastic_dark', [(0, .050, .004, .013)])
    with m.at((.20, y - .034, .10), rot(y=-120)):
        quads(m, 'plastic_red', [(0, .018, .005, .055)])
    for i, c in enumerate(('plastic_dark', 'plastic_dark', 'plastic_red')):
        m.cyl('steel', .030, .012, (.20, y - .006, -.06 - i * .085), FRONT, sides=14, bevel=.002)
        m.cyl(c, .022, .024, (.20, y - .018, -.06 - i * .085), FRONT, sides=14, bevel=.004)
    m.box('plastic', (.36, .004, .11), (-.12, y - .002, .33), bevel=0)
    m.text('plastic_red', 'DRAIN', .040, (-.12, y - .0045, .350), depth=0, spacing=1.1)
    m.text('plastic_dark', 'LOWER HALL', .018, (-.12, y - .0045, .302), depth=0)
    m.box('plastic', (.62, .004, .05), (0, y - .002, -.43), bevel=0)
    m.text('plastic_dark', 'AUTHORISED ADJUSTERS ONLY', .018, (0, y - .0045, -.43), depth=0)
    for x in (-.2, .0, .2):
        m.tube('steel', [(x, -.075, .52), (x, -.075, .72), (x, -.03, .80), (x, -.03, 1.1)], .022, sides=8, res=3)
        m.cyl('steel_dark', .034, .03, (x, -.075, .54), sides=8, bevel=0)
    m.box('steel_dark', (.52, .02, .03), (0, -.012, .95), bevel=0)
    return {'views': [{'floor': False, 'eye': (.9, -2.2, .4)}]}


@prop
def lift_cage(m):
    """3 x 3 x 2.8. Open towards -Y. Origin at the centre of the floor's top surface."""
    S, H = 1.5, 2.8
    m.box('steel_dark', (3.0, 3.0, .10), (0, 0, -.06), bevel=.006)
    m.box('perforated', (2.9, 2.9, .012), (0, 0, -.006), bevel=0)
    m.box('hazard', (2.9, .16, .014), (0, -S + .11, -.004), bevel=0)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box('paint_yellow', (.11, .11, H), (x * (S - .055), y * (S - .055), H / 2), bevel=.010)
            m.box('steel_dark', (.24, .24, .02), (x * (S - .12), y * (S - .12), .01), bevel=.003)
    for z, t in ((H - .06, .12), (1.05, .07), (.14, .10)):
        for x in (-1, 1):
            m.box('paint_yellow', (.06, 2.8, t), (x * (S - .05), 0, z), bevel=.006)
        m.box('paint_yellow', (2.8, .06, t), (0, S - .05, z), bevel=.006)
    m.box('paint_yellow', (2.8, .10, .20), (0, -S + .055, H - .10), bevel=.008)
    m.box('paper', (.9, .004, .13), (0, -S + .002, H - .10), bevel=0)
    m.text('plastic_red', 'MAX LOSS 3000 KG', .058, (0, -S - .001, H - .10), depth=0)
    # Mesh: single sheets, drawn from both sides by the cut-out shader.
    a, b = .19, H - .12
    for x in (-1, 1):
        X = x * (S - .05)
        m.add('grate', [(X, -1.4, a), (X, 1.4, a), (X, 1.4, b), (X, -1.4, b)], [(0, 1, 2, 3)], uvs=[[(-1.4, a), (1.4, a), (1.4, b), (-1.4, b)]], uvscale=1)
        for y in (-.47, .47):
            m.box('paint_yellow', (.05, .05, H - .2), (X, y, H / 2), bevel=.004)
    m.add('grate', [(-1.4, S - .05, a), (1.4, S - .05, a), (1.4, S - .05, b), (-1.4, S - .05, b)], [(0, 1, 2, 3)], uvs=[[(-1.4, a), (1.4, a), (1.4, b), (-1.4, b)]])
    for x in (-.47, .47):
        m.box('paint_yellow', (.05, .05, H - .2), (x, S - .05, H / 2), bevel=.004)
    # Roof with a lamp and the sheave.
    m.box('steel_dark', (2.86, 2.86, .03), (0, 0, H - .015), bevel=0)
    for x in (-.7, .7):
        m.box('steel_dark', (.10, 2.8, .10), (x, 0, H - .07), bevel=0)
    m.box('paint_dark', (.9, .22, .06), (0, 0, H - .07), bevel=.008)
    m.box('lamp_cool', (.80, .15, .02), (0, 0, H - .105), bevel=0, emit=.7)
    for y in (-.18, .18):
        m.box('steel_dark', (.5, .06, .28), (0, y, H + .13), bevel=.008)
    m.cyl('steel_dark', .20, .09, (0, 0, H + .22), FRONT, sides=20, bevel=.010)
    for x in (-.2, .2):
        m.tube('steel', [(x, 0, H + .22), (x, 0, H + .60)], .016, sides=6)
    # Call box on the left as you stand in it facing out.
    m.box('paint_grey', (.10, .26, .42), (S - .15, -.95, 1.32), bevel=.010)
    with m.at((S - .201, -.95, 1.32), rot(z=-90)):
        for z, c in ((.11, 'glow_green'), (.0, 'plastic'), (-.11, 'plastic_red')):
            m.cyl('steel', .040, .012, (0, -.006, z), FRONT, sides=14, bevel=.002)
            m.cyl(c, .030, .030, (0, -.018, z), FRONT, sides=14, bevel=.005, emit=.4)
    m.tube('steel', [(S - .13, -.95, 1.52), (S - .13, -.95, H - .1)], .014, sides=6)
    # Kick boards.
    for x in (-1, 1):
        m.box('steel_dark', (.02, 2.75, .10), (x * (S - .10), 0, .24), bevel=0)
    return {'views': [{'lens': 45}, {'eye': (.9, -3.4, 1.6), 'aim': (0, 0, 1.3), 'lens': 28}]}


if __name__ == '__main__':
    kit.main(P, 'props')
