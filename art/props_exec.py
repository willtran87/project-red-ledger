"""Chapters IV and V: the Underwriting Floor and the machine.  Blender -b --factory-startup -P art/props_exec.py -- [--shots DIR] [name ...]"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import rot, V, noise
from props_office import (FRONT, BACK, LEFT, RIGHT, solid, loft, sweep, rrect, rect, frame, cushion, quads, lines, studs, keys, mark, ream,
                          pile, form, bar, bundle)
from props_archive import puddle, vein

P = {}


def prop(f):
    P[f.__name__] = f
    return f


def face(m, mat, pts, z, turn=False):
    """A flat polygon facing up. turn runs the grain along X."""
    m.add(mat, [(x, y, z) for x, y in pts], [tuple(range(len(pts)))], [[(y, x) if turn else (x, y) for x, y in pts]])


def moulding(m, mat, w, h, prof, loc=(0, 0, 0), r=None, **k):
    """A mitred frame facing -Y. prof is a closed run of (inset, y), from the outside back round to the inside back."""
    rings = [[(-w / 2 + i, y, -h / 2 + i), (w / 2 - i, y, -h / 2 + i), (w / 2 - i, y, h / 2 - i), (-w / 2 + i, y, h / 2 - i)] for i, y in prof]
    with m.at(loc, r):
        loft(m, mat, rings + rings[:1], caps=False, **k)


def gear(m, R, n, t, rim, hub, spokes=6, mat='brass', web='brass_dark', tooth=None, sides=36, ribs=True, bolts=8):
    """A gear wheel standing in xz, axis along Y, centred on the frame."""
    p = 2 * math.pi / n
    h = tooth or p * R * .55
    r0, ri, c = R - h, R - h - rim, min(.014, t * .1)
    out = [(rr, (i + f) * p) for i in range(n) for rr, f in ((r0, -.31), (R, -.15), (R, .15), (r0, .31))]
    N = len(out)
    rings = [(None, -t / 2), (c, -t / 2), (0, -t / 2 + c), (0, t / 2 - c), (c, t / 2), (None, t / 2)]
    vs = [((ri if d is None else rr - d) * math.sin(a), y, (ri if d is None else rr - d) * math.cos(a)) for d, y in rings for rr, a in out]
    st = lambda a, b: [(a * N + j, a * N + (j + 1) % N, b * N + (j + 1) % N, b * N + j) for j in range(N)]
    m.add(mat, vs, st(0, 1) + st(2, 3) + st(4, 5))
    m.add(mat, vs, st(1, 2) + st(3, 4), wear=1)
    m.lathe(web, [(ri, t * .5), (ri, -t * .5)], r=FRONT, sides=sides, caps=False)
    for s in (FRONT, BACK):
        m.lathe(web, [(ri + rim * .16, t / 2 + .001), (ri + rim * .22, t / 2 + t * .10), (ri + rim * .60, t / 2 + t * .10), (ri + rim * .66, t / 2 + .001)][::-1], r=s, sides=sides, caps=False)
        m.lathe(mat, [(hub, 0), (hub, t * .55), (hub * .92, t * .68), (hub * .62, t * .72), (hub * .58, t * .95), (hub * .34, t * .98)], r=s, sides=max(16, sides // 2), caps=False)
        m.cyl('steel', hub * .36, t * 2.1 / 2, (0, (-1 if s is FRONT else 1) * t * .53, 0), s, sides=12, bevel=.004)
        studs(m, 'steel', [V((math.cos(i * 2 * math.pi / bolts) * hub * .78, (-1 if s is FRONT else 1) * t * .69, math.sin(i * 2 * math.pi / bolts) * hub * .78)) for i in range(bolts)], hub * .07, t * .06, s)
    for i in range(spokes):
        with m.at((0, 0, 0), rot(y=360 * i / spokes)):
            L = ri - hub * .8
            m.box(mat, (hub * .95, t * .42, L + .02), (0, 0, hub * .8 + L / 2), bevel=.006, taper=(.62, 1))
            if ribs:
                m.box(mat, (hub * .22, t * .86, L + .02), (0, 0, hub * .8 + L / 2), bevel=.004)


def plate(m, words, w, h, loc, r=None, size=None, font='Inter.woff2'):
    """A name plate: black enamel in brass, white letters."""
    b = h * .10
    with m.at(loc, r):
        m.box('brass', (w, .008, h), (0, -.004, 0), bevel=.002)
        quads(m, 'paint_black', [(0, 0, w - 2 * b, h - 2 * b)], (0, -.0084, 0), wear=0)
        m.text('paint_white', words, size or h * .42, (0, -.0092, 0), depth=0, spacing=1.05, font=font)
        studs(m, 'brass', [(s * (w / 2 - h * .26), -.0084, 0) for s in (-1, 1)], h * .07, .002)


def tape(m, pts, w, x, mat='paper', gap=.0015):
    """A strip of paper, w wide along X, following (y, z) points. Two sided."""
    vs, uv, run = [], [], [0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for s in (0, 1):
        for i, (y, z) in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            d = V((0, b[0] - a[0], b[1] - a[1])).normalized()
            q = V((0, -d.z, d.y)) * gap * s
            vs += [V((x - w / 2, y, z)) + q, V((x + w / 2, y, z)) + q]
    n = len(pts) * 2
    fs = []
    for i in range(len(pts) - 1):
        a = i * 2
        fs += [(a, a + 2, a + 3, a + 1), (a + n, a + 1 + n, a + 3 + n, a + 2 + n)]
        u = [(0, run[i]), (0, run[i + 1]), (w, run[i + 1]), (w, run[i])]
        uv += [u, [u[0], u[3], u[2], u[1]]]
    # The first side faces away from q; flip both if that is wrong.
    e1, e2 = vs[fs[0][1]] - vs[fs[0][0]], vs[fs[0][3]] - vs[fs[0][0]]
    if e1.cross(e2).dot(vs[n] - vs[0]) > 0:
        fs, uv = [tuple(reversed(f)) for f in fs], [list(reversed(u)) for u in uv]
    m.add(mat, vs, fs, uv, smooth=True)


def tumbler(m, loc, full=True):
    with m.at(loc):
        m.lathe('glass', [(.030, 0), (.036, .004), (.039, .09), (.036, .09), (.032, .012), (0, .012)], sides=10, caps=True)
        if full:
            m.cyl('glow_amber', .032, .022, (0, 0, .026), sides=10, bevel=0, emit=.05)


def bottle(m, loc, h=.26, rad=.036, mat='glass_dirty', cap='brass', label='paper', yaw=0):
    with m.at(loc, rot(z=yaw)):
        m.lathe(mat, [(rad * .9, 0), (rad, .006), (rad, h * .58), (rad * .8, h * .68), (rad * .36, h * .76), (rad * .34, h * .92)], sides=12)
        m.cyl(cap, rad * .42, h * .10, (0, 0, h * .95), sides=10, bevel=.002)
        m.lathe(label, [(rad * 1.02, h * .14), (rad * 1.02, h * .46)], r=rot(z=-150), sides=6, arc=120, caps=False)


# ---- the table that opens
def _table(m, names):
    """Half of it: people sit at -Y, the split is at +Y."""
    X, Y, R = 4.0, .65, .55

    def edge(o, arc=7):
        a = [(-X + o, Y), (-X + o, -Y + R)]
        a += [(-X + R - (R - o) * math.cos(t), -Y + R - (R - o) * math.sin(t)) for t in [math.pi / 2 * i / arc for i in range(1, arc)]]
        a += [(-X + R, -Y + o), (X - R, -Y + o)]
        a += [(X - R + (R - o) * math.sin(t), -Y + R - (R - o) * math.cos(t)) for t in [math.pi / 2 * i / arc for i in range(1, arc)]]
        return a + [(X - o, -Y + R), (X - o, Y)]
    ring = lambda o, z: [(x, y, z) for x, y in edge(o)]
    loft(m, 'walnut', [ring(.10, .655), ring(.10, .675), ring(.030, .690), ring(.010, .700), ring(.010, .712)], caps=False, smooth=True)
    loft(m, 'brass', [ring(.010, .712), ring(.002, .714), ring(.002, .726), ring(.010, .728)], caps=False, smooth=True, wear=.5)
    loft(m, 'walnut', [ring(.010, .728), ring(.010, .748), ring(.022, .760)], caps=False, smooth=True)
    face(m, 'walnut', edge(.022), .760, True)
    m.add('walnut', ring(.10, .655), [tuple(reversed(range(len(ring(0, 0)))))])
    # Inlay: a brass line round the edge, black marble down the middle.
    a, b = edge(.175), edge(.187)
    n = len(a)
    m.add('brass', [(x, y, .7608) for x, y in a] + [(x, y, .7608) for x, y in b], [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)])
    face(m, 'marble_black', [(-3.35, .32), (3.35, .32), (3.35, Y), (-3.35, Y)], .7610)
    for q in ([(-3.362, .308), (3.362, .308), (3.362, .32), (-3.362, .32)], [(-3.362, .32), (-3.35, .32), (-3.35, Y), (-3.362, Y)], [(3.35, .32), (3.362, .32), (3.362, Y), (3.35, Y)]):
        face(m, 'brass', q, .7612)
    # The split: brass faced, toothed, and lit from inside.
    quads(m, 'brass_dark', [(0, .7075, 7.98, .103)], (0, Y, 0), rot(z=180))
    quads(m, 'glow_red', [(0, .700, 7.5, .012)], (0, Y + .0008, 0), rot(z=180), emit=.7)
    for i in range(9):
        x = -3.4 + i * .85
        if names[0]:
            m.box('brass', (.16, .06, .034), (x, Y + .028, .735), bevel=.004)
        else:
            quads(m, 'void', [(x, .735, .17, .042)], (0, Y + .001, 0), rot(z=180))
    keys(m, 'brass', [(-3.6 + i * .12, -.55) for i in range(61)], (.07, .09), .035, (0, 0, .632), rot(x=180))
    m.box('steel_dark', (7.4, .12, .03), (0, .55, .645), bevel=0)
    # Three pedestals on brass runners.
    for x in (-2.7, 0, 2.7):
        o = [(-.46, .60), (-.46, .02), (-.30, -.20), (.30, -.20), (.46, .02), (.46, .60)]
        sc = lambda k, z: [(x + px * k, .60 + (py - .60) * k, z) for px, py in o]
        loft(m, 'marble_black', [sc(1.10, 0), sc(1.10, .07), sc(1.06, .08)])
        loft(m, 'brass', [sc(1.03, .08), sc(1.03, .115), sc(1.0, .12)])
        loft(m, 'walnut', [sc(.96, .12), sc(.92, .56), sc(1.0, .62), sc(1.04, .655)], bevel=.004)
        m.box('walnut', (.42, .03, .34), (x, -.150, .345), rot(x=-3), bevel=.008)
        for k in range(5):
            m.box('brass', (.014, .012, .30), (x - .14 + k * .07, -.170, .345), rot(x=-3), bevel=0)
    for x in (-1.35, 1.35):
        m.box('walnut', (1.9, .04, .34), (x, .30, .42), bevel=.006)
        m.box('brass', (1.9, .048, .014), (x, .30, .30), bevel=0)
    # Places.
    for x, words in zip((-3.0, -1.5, 0, 1.5, 3.0), names[1:]):
        m.box('leather', (.62, .40, .006), (x, -.25, .7635), bevel=.002)
        with m.at((x, .02, .761)):
            solid(m, 'brass', [(-.16, -.028, 0), (.16, -.028, 0), (.16, .028, 0), (-.16, .028, 0), (-.16, 0, .056), (.16, 0, .056)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], bevel=.002)
            with m.at((0, -.0140, .0280), rot(x=-26.57)):
                quads(m, 'paint_black', [(0, 0, .296, .042)], (0, -.0006, 0), wear=0)
                m.text('paint_white', words, .0165 if len(words) < 14 else .0140, (0, -.0014, 0), depth=0, spacing=1.04)
        if words != 'VACANT':
            form(m, (x + m.rng.uniform(-.08, .08), -.26, .767), m.rng.uniform(-8, 8), n=8)
            tumbler(m, (x + .39, -.10, .761), m.rng.random() < .6)


VIEWT = {'views': [{'eye': (3.4, -5.2, 2.6), 'aim': (0, 0, .5), 'lens': 42}, {'eye': (.55, -1.5, 1.35), 'aim': (0, 0, .74), 'lens': 45}, {'eye': (2.6, 2.6, 1.6), 'aim': (.8, .3, .62), 'lens': 40}]}


@prop
def boardroom_table_l(m):
    """The +Y half. The split faces -Y."""
    with m.at((0, 0, 0), rot(z=180)):
        _table(m, (False, 'UNDERWRITING', 'LOSS CONTROL', 'VACANT', 'SUBROGATION', 'RECORDS'))
    return {'views': [{'eye': (3.4, -5.2, 2.6), 'aim': (0, 0, .5), 'lens': 42}]}


@prop
def boardroom_table_r(m):
    """The -Y half. The split faces +Y."""
    _table(m, (True, 'ACTUARIAL', 'SALVAGE', 'REGIONAL DIRECTOR', 'COUNSEL', 'REINSURANCE'))
    return VIEWT


@prop
def exec_chair(m):
    # Five brass feet and a column.
    for i in range(5):
        with m.at((0, 0, 0), rot(z=i * 72 + 90)):
            loft(m, 'brass', [[(.03, -.030, .10), (.03, .030, .10), (.03, .026, .165), (.03, -.026, .165)], [(.20, -.026, .078), (.20, .026, .078), (.20, .018, .118), (.20, -.018, .118)], [(.335, -.022, .062), (.335, .022, .062), (.335, .014, .090), (.335, -.014, .090)]], bevel=.004)
            m.cyl('rubber', .031, .036, (.315, 0, .031), rot(x=90), sides=12, bevel=.004)
    m.lathe('brass', [(.060, .085), (.066, .10), (.060, .175), (.036, .20), (.032, .31), (.05, .33), (.05, .345)], sides=18)
    m.box('steel_dark', (.40, .40, .03), (0, 0, .355), bevel=.004)
    m.box('leather', (.66, .64, .09), (0, -.01, .405), bevel=.022, segs=2)
    cushion(m, 'leather', (.55, .60, .13), (0, -.045, .492), n=(6, 6, 2), puff=.022)
    # Tall back, buttoned in diamonds down to the small of the back.
    crest = lambda x, z: .045 * (1 - (x / .33) ** 2) * max(0, z / .48) ** 3

    def swell(x, z):
        """How far the padding stands out at x across and z up."""
        e = (1 - abs(x / .30) ** 6) * (1 - abs(z / .45) ** 10)
        u, v = x / .15 + z / .30, x / .15 - z / .30
        d = (abs(math.sin(math.pi * u)) * abs(math.sin(math.pi * v))) ** .5
        k = min(1, max(0, (z + .20) / .12))
        return .050 + max(0, e) * (.030 + .026 * (d * k + .75 * (1 - k)) - .010 * k * math.exp(-60 * (math.sin(math.pi * u) ** 2 + math.sin(math.pi * v) ** 2)))
    with m.at((0, .275, .955), rot(x=82)):
        cushion(m, 'leather', (.64, .98, .12), n=(6, 8, 2), p=9, warp=lambda c: V((c.x, c.y + crest(c.x, c.y), c.z)))
        nx, nz = 16, 24
        vs = [(x, z + crest(x, z), swell(x, z)) for z in [.45 * (2 * j / nz - 1) for j in range(nz + 1)] for x in [.30 * (2 * i / nx - 1) for i in range(nx + 1)]]
        m.add('leather', vs, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)], smooth=True)
        tuft = [(x + (.075 if j % 2 else 0), j * .15) for j in range(-1, 3) for x in (-.225, -.15, -.075, 0, .15) if (x in (-.15, 0, .15) and (j % 2 == 0 or x < .15))]
        studs(m, 'brass', [(x, z + crest(x, z), swell(x, z) - .001) for x, z in tuft], .012, .007, rot(), sides=8)
    # Wings, arms, sides.
    for s in (-1, 1):
        def wing(c):
            t, a = c.x / .37, max(0, -c.y / .18)      # t runs from -1 at the top to 1 at the arm
            return V((c.x, c.y * (1 - a * (.40 * max(0, (-t - .2) / .8) ** 2 + .50 * max(0, t) ** 1.5)), c.z))
        with m.at((s * .325, .135, 1.065), rot(z=s * 8) @ rot(y=90)):
            cushion(m, 'leather', (.74, .37, .085), n=(10, 7, 2), p=6, puff=.010, warp=wing)
        cushion(m, 'leather', (.105, .60, .095), (s * .345, -.03, .672), n=(3, 7, 2), p=5, puff=.008)
        m.box('leather', (.070, .56, .28), (s * .345, -.02, .52), bevel=.012, segs=2)
        m.box('walnut', (.088, .026, .30), (s * .345, -.312, .515), bevel=.008)
        studs(m, 'brass', [(s * .345 + q * .034, -.325, .39 + i * .035) for i in range(8) for q in (-1, 1)], .007, .004)
    m.box('leather', (.66, .06, .94), (0, .350, .94), rot(x=-8), bevel=.020, segs=2)
    studs(m, 'brass', [(x, .380 + (z - .94) * .1405, z) for x in (-.295, .295) for z in [.52 + i * .075 for i in range(12)]], .009, .005, BACK)
    plate(m, 'PROPERTY OF THE POLICY', .26, .036, (0, .3895, 1.0), rot(z=180) @ rot(x=8), size=.0125)
    return {'views': [{}, {'eye': (.2, -1.7, 1.35), 'aim': (0, 0, .95)}, {'eye': (1.2, 1.7, 1.4), 'aim': (0, 0, .75)}]}


@prop
def chandelier(m):
    """Hangs from its origin. 2 m across."""
    m.cyl('brass', .16, .03, (0, 0, -.015), sides=24, bevel=.006)
    m.lathe('brass', [(.02, -.10), (.09, -.045), (.12, -.03)], sides=24, caps=False)
    m.cyl('brass', .018, 1.42, (0, 0, -.76), sides=12, bevel=0)
    for z in (-.42, -.66, -.92, -1.18):
        m.lathe('brass', [(.018, z - .05), (.05, z - .02), (.05, z + .02), (.018, z + .05)], sides=8, smooth=False, caps=False)
    for R, z, h, panes, off in ((.57, -.42, .24, 2, 22.5), (.86, -.66, .30, 3, 0), (1.065, -.92, .36, 4, 22.5), (.55, -1.18, .30, 2, 0)):
        with m.at((0, 0, 0), rot(z=off)):
            c = [(R * math.cos(i * math.pi / 4), R * math.sin(i * math.pi / 4)) for i in range(8)]
            for i in range(8):
                a, b = V((*c[i], z)), V((*c[(i + 1) % 8], z))
                bar(m, 'brass', a, b, .022, .050, bevel=.003)
                bar(m, 'brass_dark', a - V((0, 0, h)), b - V((0, 0, h)), .012, .012, bevel=0)
                bar(m, 'brass', a + V((0, 0, .035)), a - V((0, 0, h + .02)), .030, .030, bevel=.003, up=(1, 0, 0))
                m.add('brass', [a + V((x * .02, y * .02, -h - .02)) for x, y in ((-1, 0), (0, -1), (1, 0), (0, 1))] + [a - V((0, 0, h + .09))], [(1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)])
                bar(m, 'brass', V((0, 0, z)), a, .012, .020, bevel=0)
                mid, d = (a + b) / 2, (b - a).normalized()
                L = (b - a).length - .05
                for k in range(panes):
                    q = mid + d * ((k + .5) / panes - .5) * L
                    m.box('glass_dirty', (L / panes - .012, .007, h - .03), q - V((0, 0, h / 2 + .008)), rot(z=math.degrees(math.atan2(d.y, d.x))), bevel=0)
                n = mid * .86
                m.cyl('lamp_white', .015, h * .72, (n.x, n.y, z - h * .5), sides=8, bevel=0, emit=.9)
                m.cyl('brass', .021, .035, (n.x, n.y, z - h * .10), sides=8, bevel=0)
                bar(m, 'brass', V((n.x, n.y, z - .01)), mid, .010, .012, bevel=0)
    m.lathe('brass', [(0, -1.64), (.035, -1.56), (.07, -1.50), (.05, -1.45), (.018, -1.40)], sides=8, smooth=False, caps=False)
    return {'views': [{'eye': (1.9, -2.9, -1.8), 'aim': (0, 0, -.82), 'lens': 45, 'floor': False}, {'eye': (.9, -1.5, -1.5), 'aim': (0, 0, -.85), 'lens': 45, 'floor': False}]}


@prop
def portrait_frame(m):
    """1.4 x 2.0 m, back at y = 0, origin at its centre."""
    W, H = 1.4, 2.0
    moulding(m, 'brass', W, H, [(0, 0), (0, -.045), (.018, -.062), (.040, -.062), (.050, -.050), (.062, -.075), (.085, -.092), (.110, -.088), (.128, -.066), (.140, -.058), (.150, -.064), (.160, -.058), (.166, -.036), (.166, 0)], smooth=True)
    # Beads down the hollow, and corner pieces.
    pts = [(x, s * (H / 2 - .045)) for s in (-1, 1) for x in [-.60 + i * .06 for i in range(21)]] + [(s * (W / 2 - .045), z) for s in (-1, 1) for z in [-.90 + i * .06 for i in range(31)]]
    studs(m, 'brass', [(x, -.052, z) for x, z in pts], .013, .012)
    for sx in (-1, 1):
        for sz in (-1, 1):
            with m.at((sx * (W / 2 - .083), 0, sz * (H / 2 - .083))):
                m.box('brass', (.186, .100, .186), (0, -.050, 0), bevel=.006)
                m.box('brass_dark', (.140, .014, .140), (0, -.104, 0), bevel=.004)
                solid(m, 'brass', [(-.052, -.110, -.052), (.052, -.110, -.052), (.052, -.110, .052), (-.052, -.110, .052), (0, -.136, 0)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)])
    # The painting. Old varnish, a heavy chair, and someone important.
    m.box('leather', (1.08, .01, 1.68), (0, -.030, 0), bevel=0, uvscale=5)
    y = -.0355
    ell = lambda cx, cz, a, b, n=20, seed=None, k=0: [(cx + a * math.cos(t) * (1 + (k * noise.noise(V((math.cos(t) * 1.6, math.sin(t) * 1.6, seed))) if k else 0)), cz + b * math.sin(t) * (1 + (k * noise.noise(V((math.cos(t) * 1.6, math.sin(t) * 1.6, seed))) if k else 0))) for t in [2 * math.pi * i / n for i in range(n)]]
    dab = lambda mat, pts, d, bevel=.002: m.prism(mat, pts, .012, (0, y - d, 0), bevel=bevel, uvscale=4 if mat == 'leather' else 1)
    dab('walnut', [(-.44, -.832), (.44, -.832), (.44, .22), (.36, .34), (.12, .41), (-.12, .41), (-.36, .34), (-.44, .22)], .000)
    dab('char_cold', [(-.38, -.830), (.38, -.830), (.38, .19), (.31, .29), (.10, .35), (-.10, .35), (-.31, .29), (-.38, .19)], .003)
    studs(m, 'brass', [(s * .41, y - .001, -.55 + i * .10) for i in range(8) for s in (-1, 1)], .010, .005)
    dab('cloth_black', [(-.52, -.830), (.52, -.830), (.505, -.42), (.465, -.10), (.40, .03), (.27, .10), (.10, .165), (-.10, .165), (-.27, .10), (-.40, .03), (-.465, -.10), (-.505, -.42)], .007, .005)
    dab('bone_paper', [(-.105, .165), (0, -.36), (.105, .165), (.06, .23), (-.06, .23)], .010)
    dab('plastic_dark', [(-.022, .135), (-.040, -.20), (0, -.34), (.040, -.20), (.022, .135), (.030, .175), (-.030, .175)], .013)
    for s in (-1, 1):
        q = [(s * .10, .185), (s * .175, .125), (s * .235, .00), (s * .180, -.045), (s * .200, -.085), (s * .012, -.40)]
        dab('leather', q if s < 0 else q[::-1], .014, .003)
        q = [(s * .008, .150), (s * .075, .235), (s * .110, .185), (s * .055, .085)]
        dab('bone_paper', q if s < 0 else q[::-1], .017)
        q = [(s * .335, -.830), (s * .350, -.45), (s * .315, -.20), (s * .322, -.20), (s * .362, -.45), (s * .350, -.830)]
        dab('plastic_dark', q[::-1] if s < 0 else q, .0085, 0)
    dab('bone_paper', [(.235, -.165), (.345, -.150), (.335, -.110), (.300, -.135), (.275, -.100), (.250, -.130)], .012)
    studs(m, 'brass', [(0, y - .012, z) for z in (-.46, -.56, -.66)], .012, .005, sides=10)
    m.tube('brass', [(.02, y - .017, -.56), (.09, y - .017, -.615), (.17, y - .017, -.60), (.215, y - .017, -.53)], .0045, sides=5)
    # Hair and ears, then the seal where the face was.
    dab('char_cold', ell(0, .405, .150, .205), .008, .004)
    with m.at((0, y - .012, .395), FRONT):
        rim = [(math.cos(t) * .150 * (1 + .20 * noise.noise(V((math.cos(t) * 1.8, math.sin(t) * 1.8, 7.3)))), math.sin(t) * .172 * (1 + .20 * noise.noise(V((math.cos(t) * 1.8, math.sin(t) * 1.8, 7.3))))) for t in [2 * math.pi * i / 28 for i in range(28)]]
        loft(m, 'wax', [[(px * k, py * k, z) for px, py in rim] for k, z in ((1, 0), (1.03, .010), (.98, .024), (.88, .028), (.80, .022), (.76, .013))], smooth=True)
    mark(m, .135, (0, y - .0245, .400), mat='wax', sq='wax', depth=.007, bevel=.0015)
    for x, z0, z1, q in ((-.055, .26, .06, .012), (.030, .245, -.22, .015), (.085, .27, .13, .010), (-.100, .30, .19, .009)):
        m.tube('wax', [(x, y - .018, z0), (x + .004, y - .020, (z0 + z1) / 2), (x - .003, y - .022, z1)], [q, q * .7, q * 1.25], sides=7, res=4)
        m.ball('wax', q * 1.25, (x - .003, y - .022, z1), seg=8, rings=6)
    plate(m, 'THE REGIONAL DIRECTOR', .52, .070, (0, -.088, -H / 2 + .085), size=.026)
    return {'views': [{'eye': (1.0, -3.2, .3), 'aim': (0, 0, 0), 'lens': 50, 'floor': False}, {'eye': (.35, -1.3, .45), 'aim': (0, 0, .28), 'lens': 45, 'floor': False}]}


@prop
def marble_column(m):
    """5 m. The shaft is .72, the base and capital .90."""
    m.box('marble_black', (.90, .90, .16), (0, 0, .08), bevel=.012, segs=2)
    m.box('brass', (.87, .87, .035), (0, 0, .177), bevel=.005)
    m.lathe('brass', [(.425, .194), (.440, .215), (.440, .255), (.418, .285), (.388, .300), (.388, .325), (.405, .340), (.405, .370), (.385, .390), (.368, .400)], sides=32, caps=False)
    n = 16                # sixteen flats with a brass fillet up every fourth corner
    ring = lambda r, z: [(r * math.cos(2 * math.pi * (i + .5) / n), r * math.sin(2 * math.pi * (i + .5) / n), z) for i in range(n)]
    loft(m, 'marble_black', [ring(.366, .39), ring(.366, 1.55)], caps=False)
    loft(m, 'marble_black', [ring(.366, 1.59), ring(.356, 4.50)], caps=False)
    m.lathe('brass', [(.366, 1.545), (.376, 1.552), (.376, 1.588), (.366, 1.595)], sides=32, caps=False)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        with m.at((0, 0, 0), rot(z=math.degrees(a))):
            m.box('brass', (.012, .022, 1.14), (.365, 0, .97), bevel=0)
            m.box('brass', (.012, .022, 2.90), (.360, 0, 3.05), rot(y=-.2), bevel=0)
    m.lathe('brass', [(.356, 4.48), (.378, 4.49), (.378, 4.525), (.362, 4.54), (.362, 4.58), (.385, 4.62), (.425, 4.68), (.440, 4.70)], sides=32, caps=False)
    for i in range(4):    # chevron leaves on the capital
        with m.at((0, 0, 0), rot(z=i * 90)):
            for k in range(3):
                m.prism('brass_dark', [(-.13 + k * .03, 0), (0, .06), (.13 - k * .03, 0), (.13 - k * .03, .022), (0, .082), (-.13 + k * .03, .022)], .06, (0, -.425 - k * .008, 4.565 + k * .042), bevel=.003)
    m.box('brass', (.87, .87, .05), (0, 0, 4.725), bevel=.006)
    m.box('marble_black', (.90, .90, .16), (0, 0, 4.83), bevel=.010)
    m.box('brass', (.84, .84, .09), (0, 0, 4.955), bevel=.006)
    return {'views': [{'eye': (3.6, -6.8, 2.2), 'aim': (0, 0, 2.5), 'lens': 45}, {'eye': (.7, -1.7, 1.5), 'aim': (0, 0, .55), 'lens': 40}, {'eye': (1.0, -2.4, 3.4), 'aim': (0, 0, 4.5), 'lens': 45}]}


@prop
def bronze_mark(m):
    """2.4 m wide, back at y = 0, origin at the centre of the mark."""
    s = 2.4 / 88
    for i, (a, y0, y1, t) in enumerate(((44, 58, 30, 10), (36, 74, 51, 9), (28, 90, 72, 8))):
        dz = 8 * s
        out = lambda q: [(x * s, (68 - y) * s + dz) for x, y in ((-a + q, y0 + t - q * .9), (0, y1 + t - q), (a - q, y0 + t - q * .9), (a - q, y0 + q * 1.1), (0, y1 + q * 1.1), (-a + q, y0 + q * 1.1))]
        d = .20 - i * .035
        m.prism('brass_dark', out(0), d - .03, (0, -d + .0, 0), bevel=.012, segs=2)
        m.prism('brass', out(1.7), .03, (0, -d - .022, 0), bevel=.008)
        for sx in (-1, 1):
            m.cyl('steel_dark', .035, .06, (sx * a * .62 * s, -.02, (68 - y0 - t / 2 + (y0 - y1) * .38) * s + dz), FRONT, sides=10, bevel=0)
            studs(m, 'brass_dark', [(sx * a * k * s, -d - .022, (68 - y0 - t / 2 + (y0 - y1) * (1 - k)) * s + dz) for k in (.22, .78)], .020, .012, sides=8)
        with m.at((0, -d - .001, 0)):       # cast seam at the peak
            quads(m, 'void', [(0, (68 - y1 - t / 2) * s + dz, .008, t * s * .7)], (0, -.0225, 0))
    z = -31 * s + dz
    m.box('brass_dark', (28 * s, .15, 14 * s), (0, -.095, z), bevel=.012, segs=2)
    moulding(m, 'brass', 28 * s - .04, 14 * s - .04, [(0, -.16), (0, -.195), (.010, -.205), (.045, -.205), (.055, -.195), (.055, -.16)], (0, 0, z))
    m.box('wax', (28 * s - .15, .02, 14 * s - .15), (0, -.168, z), bevel=.006)
    lines(m, 28 * s - .22, 14 * s - .20, 4, (0, -.1785, z), mat='brass')
    for x, L, q in ((-.22, .42, .020), (-.15, .20, .014), (.11, .62, .024), (.25, .28, .016)):
        z0 = z - 7 * s + .05
        m.tube('wax', [(x, -.180, z0 + .06), (x, -.212, z0), (x + .004, -.200, z0 - .06), (x - .003, -.120, z0 - .13), (x, -.030, z0 - .20), (x + .005, -.014, z0 - .22 - L * .5), (x, -.012, z0 - .20 - L)], [q, q * 1.1, q, q * .7, q * .8, q * .7, q * 1.3], sides=7, res=3)
    return {'views': [{'eye': (2.2, -4.6, .5), 'aim': (0, 0, -.1), 'lens': 45, 'floor': False}, {'eye': (.7, -1.7, .1), 'aim': (0, 0, -.3), 'lens': 40, 'floor': False}]}


@prop
def credenza(m):
    """2.1 x .52 x .82, back at y = 0."""
    W, D = 2.1, .52
    m.box('walnut', (W - .06, D - .04, .56), (0, -D / 2 + .01, .44), bevel=0)
    m.box('marble_black', (W, D, .035), (0, -D / 2, .7675), bevel=.006, segs=2)
    m.box('brass', (W - .03, D - .02, .012), (0, -D / 2, .744), bevel=0)
    m.box('walnut', (W - .02, D - .02, .05), (0, -D / 2 + .005, .145), bevel=.005)
    for s in (-1, 1):
        m.box('walnut', (.05, D - .02, .60), (s * (W / 2 - .035), -D / 2 + .005, .44), bevel=.006)
        for y in (-.07, -D + .07):
            m.lathe('brass', [(.014, 0), (.018, .006), (.030, .11), (.034, .12)], (s * (W / 2 - .10), y, 0), sides=12)
    # Two tambour doors either side of three drawers.
    for s in (-1, 1):
        for i in range(17):
            m.cyl('walnut', .0165, .50, (s * (.36 + .018 + i * .0355), -D + .022, .44), sides=6, bevel=0)
        m.box('brass', (.030, .012, .20), (s * .395, -D - .004, .46), bevel=.004)
    for k in range(3):
        z = .265 + k * .175
        m.box('walnut', (.66, .022, .166), (0, -D + .014, z), bevel=.004)
        m.tube('brass', [(-.10, -D + .004, z), (-.09, -D - .024, z), (.09, -D - .024, z), (.10, -D + .004, z)], .006, sides=6, smooth_path=False)
    m.cyl('brass', .010, .006, (.24, -D, .67), FRONT, sides=12, bevel=0)
    # On top.
    T = .785
    m.box('brass', (.42, .28, .010), (-.62, -.26, T + .005), bevel=.003)
    with m.at((-.72, -.23, T + .010)):
        m.lathe('glass_dirty', [(.05, 0), (.056, .008), (.056, .11), (.040, .135), (.018, .15), (.018, .19), (.024, .196)], sides=8, smooth=False)
        m.ball('brass', .022, (0, 0, .212), seg=10, rings=6)
    for x, y in ((-.56, -.20), (-.48, -.29), (-.60, -.32)):
        tumbler(m, (x, y, T + .010), x < -.55)
    for i, (c, w, h) in enumerate((('leather_red', .045, .25), ('leather', .050, .27), ('leather_red', .038, .24), ('leather', .055, .26), ('leather', .042, .23), ('leather_red', .050, .27))):
        x = .52 + i * .050
        m.box(c, (w, .19, h), (x, -.24, T + h / 2), rot(y=0 if i < 5 else 7), bevel=.004)
        quads(m, 'brass', [(x, T + h * .78, w * .8, .012), (x, T + h * .70, w * .8, .004)], (0, -.3358, 0)) if i < 5 else None
    m.prism('brass', [(-.05, 0), (.05, 0), (.05, .02), (.012, .16), (-.012, .16), (-.05, .02)], .06, (.44, -.27, T), bevel=.004)
    form(m, (.02, -.26, T + .001), 8, 'BONUS', stamp='APPROVED')
    return {'views': [{'eye': (1.7, -3.0, 1.6), 'aim': (0, -.2, .45)}, {'eye': (-.5, -1.3, 1.25), 'aim': (-.5, -.2, .75)}]}


def patch(m, mat, R, az, el, size, seed, lift=.0025, n=14):
    """A country on a globe of radius R."""
    c = V((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    u = V((-math.sin(az), math.cos(az), 0))
    v = c.cross(u)
    vs, fs = [c * (R + lift)], []
    for k in (.5, 1.0, 1.0):
        for i in range(n):
            t = 2 * math.pi * i / n
            q = size * k * (1 + .9 * noise.noise(V((math.cos(t) * 1.7, math.sin(t) * 1.7, seed * 3.7))))
            d = (c * math.cos(q) + (u * math.cos(t) + v * math.sin(t)) * math.sin(q)).normalized()
            vs.append(d * (R + (lift if len(vs) <= 2 * n else -.002)))
    fs += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    fs += [(1 + b * n + i, 1 + b * n + n + i, 1 + b * n + n + (i + 1) % n, 1 + b * n + (i + 1) % n) for b in (0, 1) for i in range(n)]
    m.add(mat, vs, fs, smooth=True)


@prop
def globe_bar(m):
    """The world, insured, with drink in it."""
    R, C = .34, .70
    hemi = lambda r, a0, a1, n=8: [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    with m.at((0, 0, C)):
        m.lathe('bone_paper', hemi(R, -90, 0), sides=32, caps=False)
        m.lathe('walnut', hemi(R - .025, 0, -40, 4) + [(0, -.22)], sides=24, caps=False)
        m.lathe('brass', [(R - .028, -.004), (R + .004, -.004), (R + .006, .004), (R - .028, .004)], sides=32, caps=False)
        for az, el, sz, sd in ((-1.2, -.50, .30, 1), (.5, -.62, .34, 2), (2.0, -.55, .30, 3), (3.6, -.45, .26, 4)):
            patch(m, 'envelope', R, az, el, sz, sd)
        for x, y, h, c in ((-.12, .06, .27, 'brass'), (.0, .13, .30, 'plastic_red'), (.12, .06, .25, 'brass'), (-.05, -.03, .23, 'plastic_dark')):
            bottle(m, (x, y, -.205), h + .05, .038, cap=c, yaw=x * 200)
        for x, y in ((.08, -.08), (-.15, -.09), (.0, -.16)):
            tumbler(m, (x, y, -.215 if y > -.1 else -.20), False)
    # The top half, thrown back on its hinge.
    with m.at((0, R + .012, C + .006), rot(x=-78)):
        with m.at((0, -R - .012, 0)):
            m.lathe('bone_paper', hemi(R, 0, 90), sides=32, caps=False)
            m.lathe('walnut', hemi(R - .012, 90, 0), sides=24, caps=False)
            m.lathe('brass', [(R - .014, .002), (R - .014, -.004), (R + .005, -.004), (R + .005, .004)], sides=32, caps=False)
            for az, el, sz, sd in ((-1.8, .55, .34, 5), (0, .50, .30, 6), (1.7, .60, .36, 7), (3.1, .45, .28, 8)):
                patch(m, 'envelope', R, az, el, sz, sd)
            m.ring('brass', R + .003, .004, r=rot(x=90), sides=20, seg=5, arc=180)
            m.lathe('brass', [(.030, R - .004), (.026, R + .012), (.010, R + .022), (.012, R + .034), (0, R + .042)], sides=12, caps=False)
    m.box('brass', (.09, .03, .03), (0, R + .016, C), bevel=.004)
    # Stand: a walnut hoop on four turned legs.
    m.lathe('walnut', [(R + .012, C - .035), (R + .060, C - .035), (R + .066, C - .028), (R + .066, C - .006), (R + .060, C), (R + .012, C), (R + .012, C - .035)], sides=32, caps=False)
    m.lathe('brass', [(R + .0665, C - .024), (R + .0665, C - .012)], sides=32, caps=False)
    for i in range(4):
        a = math.radians(45 + i * 90)
        x, y = (R + .035) * math.cos(a), (R + .035) * math.sin(a)
        m.lathe('walnut', [(.014, .075), (.022, .11), (.017, .16), (.024, .19), (.017, .23), (.027, .42), (.018, .55), (.026, .58), (.026, .66)], (x, y, 0), sides=10, caps=False)
        m.cyl('brass', .015, .03, (x, y, .066), sides=8, bevel=0)
        m.cyl('rubber', .026, .020, (x, y, .026), rot(z=math.degrees(a)) @ rot(x=90), sides=12, bevel=.002)
        bar(m, 'walnut', (x, y, .19), (0, 0, .19), .034, .022, bevel=.003)
    m.lathe('walnut', [(.05, .165), (.06, .175), (.06, .21), (.045, .222)], sides=16)
    m.lathe('brass', [(.018, .222), (.028, .235), (.012, .255), (0, .27)], sides=12, caps=False)
    return {'views': [{'eye': (.95, -1.9, 1.55), 'aim': (0, .05, .68)}, {'eye': (.25, -1.0, 1.35), 'aim': (0, .05, .75)}]}


@prop
def floor_lamp_brass(m):
    m.cyl('marble_black', .165, .035, (0, 0, .0175), sides=28, bevel=.006)
    m.lathe('brass', [(.135, .035), (.128, .048), (.035, .062), (.018, .085), (.013, .12)], sides=24, caps=False)
    m.cyl('brass', .012, 1.34, (0, 0, .78), sides=12, bevel=0)
    for z in (.52, 1.02):
        m.lathe('brass_dark', [(.012, z - .022), (.022, z - .010), (.022, z + .010), (.012, z + .022)], sides=12, caps=False)
    m.lathe('brass', [(.013, 1.40), (.032, 1.43), (.032, 1.47), (.016, 1.49)], sides=14, caps=False)
    for i in range(3):
        a = math.radians(i * 120)
        m.tube('brass', [(0, 0, 1.44), (.10 * math.cos(a), .10 * math.sin(a), 1.46), (.196 * math.cos(a), .196 * math.sin(a), 1.462)], .004, sides=5)
    # Ten-sided shade.
    n = 10
    ring = lambda r, z: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    A, B = (.225, 1.425), (.150, 1.725)
    vs = ring(*A) + ring(*B)
    fs = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    m.add('lamp_white', vs, fs, emit=.16)
    m.add('lamp_white', ring(A[0] - .004, A[1]) + ring(B[0] - .004, B[1]), [tuple(reversed(f)) for f in fs], emit=.45)
    for r, z in (A, B):
        a = ring(r + .002, z)
        for i in range(n):
            bar(m, 'brass', a[i], a[(i + 1) % n], .009, .014, bevel=0)
    for i in range(n):
        bar(m, 'brass', ring(*A)[i], ring(*B)[i], .006, .006, bevel=0)
    m.ball('glow_white', .034, (0, 0, 1.535), seg=12, rings=8, emit=.9)
    m.tube('brass', [(.028, 0, 1.45), (.06, 0, 1.44), (.062, 0, 1.36)], .0015, sides=3)
    m.ball('plastic_red', .008, (.062, 0, 1.352), seg=8, rings=5)
    m.tube('rubber', [(0, .13, .02), (.03, .22, .006), (.16, .30, .006), (.30, .28, .006)], .0045, sides=5)


def cup(m, loc, h=.26, mat='brass', ears=True, base='marble_black'):
    with m.at(loc, scale=h / .26):
        m.box(base, (.09, .09, .045), (0, 0, .0225), bevel=.004)
        quads(m, 'brass', [(0, .023, .055, .022)], (0, -.0456, 0))
        m.lathe(mat, [(.034, .045), (.030, .055), (.010, .070), (.009, .095), (.018, .102), (.010, .110), (.034, .130), (.054, .170), (.060, .215), (.064, .255), (.058, .255), (.050, .19), (0, .14)], sides=16, caps=False)
        if ears:
            for s in (-1, 1):
                m.tube(mat, [(s * .058, 0, .235), (s * .088, 0, .240), (s * .092, 0, .195), (s * .060, 0, .160), (s * .046, 0, .152)], .005, sides=5, res=3)


@prop
def trophy_case(m):
    """1.2 wide, .45 deep, 1.8 high, back at y = 0. What was won, and for what."""
    W, D, H, B = 1.2, .45, 1.8, .52
    m.box('walnut', (W, D - .01, B - .08), (0, -D / 2, .08 + (B - .08) / 2), bevel=.006)
    m.box('plastic_dark', (W - .08, D - .06, .08), (0, -D / 2 + .01, .04), bevel=0)
    for s in (-1, 1):
        m.box('walnut', (W / 2 - .04, .016, B - .16), (s * W / 4, -D - .001, .305), bevel=.005)
        m.box('brass', (.014, .016, .12), (s * .05, -D - .016, .32), bevel=.003)
    m.box('brass', (W + .012, D + .012, .022), (0, -D / 2, B + .006), bevel=.004)
    m.box('leather_red', (W - .05, D - .05, .006), (0, -D / 2, B + .020), bevel=0)
    m.box('walnut', (W, .018, H - B), (0, -.009, (H + B) / 2), bevel=0)
    m.box('walnut', (W + .02, D + .02, .085), (0, -D / 2, H - .0425), bevel=.008, segs=2)
    m.box('brass', (W + .024, D + .024, .010), (0, -D / 2, H - .078), bevel=0)
    m.box('lamp_white', (W - .20, .05, .008), (0, -D + .10, H - .089), bevel=0, emit=.7)
    for x in (-1, 1):
        for y in (-.012, -D + .010):
            m.box('brass', (.020, .020, H - B - .09), (x * (W / 2 - .010), y, (H + B) / 2 - .035), bevel=.002)
        quads(m, 'glass', [(0, (H + B) / 2 - .035, D - .04, H - B - .10)], (x * (W / 2 - .010), -D / 2, 0), rot(z=90 * x))
    m.box('brass', (.012, .014, H - B - .09), (0, -D + .010, (H + B) / 2 - .035), bevel=0)
    for s in (-1, 1):
        quads(m, 'glass', [(s * (W / 4 - .002), (H + B) / 2 - .035, W / 2 - .026, H - B - .10)], (0, -D + .010, 0))
    m.cyl('brass', .013, .012, (.035, -D + .002, 1.12), FRONT, sides=12, bevel=.002)
    S = [B + .023, .945, 1.345]
    for z in S[1:]:
        m.box('glass', (W - .05, D - .07, .008), (0, -D / 2 + .010, z - .004), bevel=0)
        m.box('brass', (W - .05, .006, .014), (0, -D + .036, z - .005), bevel=0)
        for x in (-1, 1):
            for y in (-.08, -D + .08):
                m.box('brass', (.02, .012, .012), (x * (W / 2 - .025), y, z - .014), bevel=0)
    y = -.23
    # Bottom: the big cup, the golden stamp, and a mark on the leather where something was.
    cup(m, (-.34, y, S[0]), .36)
    with m.at((.02, y - .01, S[0])):
        m.box('marble_black', (.17, .13, .04), (0, 0, .02), bevel=.004)
        m.box('brass', (.13, .075, .030), (0, 0, .055), bevel=.004)
        m.lathe('brass', [(.018, .07), (.014, .10), (.020, .135), (.027, .160), (.024, .185), (0, .195)], sides=14, caps=False)
        plate(m, 'MOST DENIED', .15, .030, (0, -.065, .020), size=.0125)
    m.box('leather', (.17, .15, .002), (.36, y, S[0] + .001), bevel=0)
    plate(m, 'EMPLOYEE OF THE YEAR', .23, .032, (.36, y - .11, S[0] + .017), rot(x=-20), size=.0115)
    # Middle: a plaque, a chevron award, small cups.
    cup(m, (-.44, y, S[1]), .20)
    cup(m, (-.24, y + .03, S[1]), .24, 'chrome')
    with m.at((.08, y, S[1])):
        m.box('walnut', (.17, .09, .035), (0, 0, .0175), bevel=.004)
        mark(m, .15, (0, .012, .125), mat='brass', sq='brass', depth=.022, bevel=.003)
    with m.at((.37, y + .06, S[1] + .14), rot(x=-8)):
        m.box('walnut', (.22, .018, .26), (0, 0, 0), bevel=.004)
        m.box('bone_paper', (.17, .004, .20), (0, -.011, 0), bevel=.001)
        m.text('plastic_dark', 'NOTHING', .020, (0, -.0135, .055), depth=0)
        m.text('plastic_dark', 'PAID', .020, (0, -.0135, .022), depth=0)
        lines(m, .13, .07, 4, (0, -.0135, -.045))
    # Top.
    cup(m, (-.40, y, S[2]), .22, 'chrome', ears=False)
    cup(m, (.0, y, S[2]), .27)
    cup(m, (.22, y + .04, S[2]), .19, 'brass', ears=False)
    with m.at((.42, y, S[2])):
        m.box('marble_black', (.09, .09, .05), (0, 0, .025), bevel=.004)
        m.ball('brass', .055, (0, 0, .11), seg=16, rings=10)
    plate(m, 'LOSSES AVOIDED', .46, .056, (0, -D - .010, H - .036), size=.026)
    return {'views': [{'eye': (1.3, -3.3, 1.5), 'aim': (0, -.2, .92), 'lens': 50}, {'eye': (.15, -1.55, 1.25), 'aim': (0, -.2, .98), 'lens': 40}]}


# ---- the machine
@prop
def calculator_engine(m):
    """4.3 x 2.3 x 2.1. The numeral drums are drum_0 to drum_3, left to right from the front, and spin around X. One digit is 36 degrees."""
    R = m.rng
    HX = 1.86                       # inside face of the cheeks
    AY, AZ, DR = -.08, 1.42, .43    # drum axle and the distance to a facet
    # Bed.
    m.box('steel_dark', (4.0, 2.05, .14), (0, -.10, .13), bevel=.012)
    m.box('brass', (4.02, 2.07, .022), (0, -.10, .205), bevel=.004)
    for x in (-1.7, -.57, .57, 1.7):
        for y in (-.95, .75):
            m.cyl('steel_dark', .10, .06, (x, y, .03), sides=12, bevel=.006)
    # Cheeks: cast plates with a brass edge.
    prof = [(-1.12, .22), (.86, .22), (.86, 1.30), (.70, 1.72), (.42, 1.96), (-.10, 2.02), (-.40, 1.93), (-.58, 1.72), (-.63, 1.10), (-.72, .98), (-1.12, .74)]
    for s in (-1, 1):
        x0 = s * (HX + .06)
        with m.at((x0, 0, 0), rot(z=90)):
            m.prism('gunmetal', prof, .12, (0, -.06, 0), bevel=.014)
        pts = [(x0, y, z) for y, z in prof[2:]] + [(x0, -1.12, .24)]
        for a, b in zip([(x0, .86, .22)] + pts, pts):
            bar(m, 'brass', a, b, .150, .020, bevel=.004, up=(1, 0, 0))
        sx = x0 + s * .06
        studs(m, 'brass', [(sx, y * .93 - .01, .22 + (z - .22) * .945 + .02) for y, z in prof], .026, .016, RIGHT if s > 0 else LEFT, sides=8)
    # Body between them, in runs along X: front apron, key deck, drum well, back.
    W = HX * 2
    m.box('gunmetal', (W, .04, .50), (0, -1.08, .47), bevel=.004)
    m.box('gunmetal', (W, .04, 1.10), (0, .82, .78), bevel=.004)
    m.box('gunmetal', (W, .04, .48), (0, .765, 1.50), rot(x=21), bevel=.004)
    for z in (.42, .60):
        m.box('brass', (W, .012, .012), (0, -1.105, z), bevel=0)
    for i in (0, 3):
        m.vents('gunmetal', .55, .14, 5, (-1.35 + i * .9, -1.102, .33))
    th = math.degrees(math.atan2(.24, .42))
    with m.at((0, -1.10, .73), rot(x=th)):
        L = math.hypot(.24, .42)
        m.box('gunmetal', (W, L + .02, .03), (0, L / 2, -.012), bevel=.004)
        for x, w in ((-.98, 1.60), (.98, 1.60)):
            m.box('paint_black', (w, L - .06, .012), (x, L / 2, .008), bevel=.003)
        P1, P2, P3 = [], [], []
        for i in range(24):
            x = -1.70 + i * .13 if i < 12 else .27 + (i - 12) * .13
            for j in range(6):
                q = (x, .055 + j * .073, .012)
                (P3 if i in (11, 23) else P2 if (i // 3) % 2 else P1).append(q)
        for mat, q in (('plastic', P1), ('plastic_dark', P2), ('plastic_red', P3)):
            studs(m, mat, [(x, y, z + .022) for x, y, z in q], .028, .014, rot(), sides=8, wear=None)
        studs(m, 'brass', P1 + P2 + P3, .012, .024, rot(), sides=4)
        # A lever between the two banks.
        m.box('brass', (.10, L - .10, .016), (0, L / 2, .010), bevel=.003)
        m.box('void', (.024, L - .18, .003), (0, L / 2, .0185), bevel=0)
        m.tube('steel', [(0, .20, .0), (0, .18, .20)], .013, sides=8)
        m.ball('plastic_red', .040, (0, .176, .225), seg=14, rings=8)
    m.box('gunmetal', (W, .16, .03), (0, -.655, .975), bevel=.004)
    m.box('brass', (W, .030, .10), (0, -.590, 1.03), bevel=.005)
    plate(m, 'TOTAL', .40, .085, (0, -.606, 1.036), size=.050)
    m.box('void', (W, .02, .96), (0, .46, 1.42), bevel=0)
    m.box('gunmetal', (W, .30, .03), (0, .555, 1.712), bevel=.004)
    m.box('void', (W, 1.0, .02), (0, -.06, .955), bevel=0)
    m.box('glow_red', (W - .1, .05, .012), (0, -.50, .972), bevel=0, emit=.6)
    # Hood over the back of the drums, and bands across the front.
    m.lathe('gunmetal', [(.60, -HX), (.60, HX)], (0, AY, AZ), RIGHT @ rot(z=62), sides=9, arc=112, caps=False)
    m.lathe('void', [(.585, HX), (.585, -HX)], (0, AY, AZ), RIGHT @ rot(z=62), sides=9, arc=112, caps=False)
    a0 = [V((0, AY, AZ)) + (RIGHT @ rot(z=q)) @ V((.592, 0, 0)) for q in (62, 174)]
    for p in a0:
        m.box('brass', (W, .030, .036), p, bevel=.005)
    for x in (-1.80, -.90, 0, .90, 1.80):
        pts = [V((0, AY, AZ)) + (RIGHT @ rot(z=q)) @ V((.60, 0, 0)) for q in [62 + i * 14 for i in range(9)]]
        pts = [V((x, p.y, p.z)) for p in pts]
        for a, b in zip(pts, pts[1:]):
            bar(m, 'brass', a, b, .055, .020, bevel=0, up=(1, 0, 0))
    m.cyl('steel', .055, W, (0, AY, AZ), RIGHT, sides=14, bevel=0)
    for x in (-.90, 0, .90):       # carriers between the drums
        m.box('brass_dark', (.05, .16, .92), (x, AY + .22, 1.42), bevel=.006)
        m.cyl('brass', .10, .075, (x, AY, AZ), RIGHT, sides=16, bevel=.006)
        m.box('brass', (.034, .05, .40), (x, -.565, 1.24), bevel=.005)
    for s in (-1, 1):
        m.box('brass', (.034, .05, .40), (s * 1.835, -.565, 1.24), bevel=.005)
    n = 10
    f = 2 * DR * math.tan(math.pi / n)
    for i in range(4):
        cx = -1.35 + i * .90
        w = .74
        with m.part(f'drum_{i}', pivot=(cx, AY, AZ)):
            with m.at((cx, AY, AZ)):
                r1 = DR / math.cos(math.pi / n)
                ring = lambda k, x: [(x, k * r1 * math.cos(2 * math.pi * (j + .5) / n), k * r1 * math.sin(2 * math.pi * (j + .5) / n)) for j in range(n)]
                loft(m, 'bone_paper', [ring(1, -w / 2 + .05), ring(1, w / 2 - .05)], caps=False)
                for s in (-1, 1):
                    loft(m, 'brass', [ring(1, s * (w / 2 - .052)), ring(1.05, s * (w / 2 - .046)), ring(1.05, s * (w / 2 - .006)), ring(1.01, s * w / 2), ring(.80, s * w / 2), ring(.78, s * (w / 2 - .04)), ring(.30, s * (w / 2 - .04)), ring(.28, s * w / 2), ring(.13, s * w / 2)], wear=.6)
                    for j in range(5):
                        t = 2 * math.pi * j / 5
                        m.cyl('void', .065, .004, (s * (w / 2 - .038), math.cos(t) * .235, math.sin(t) * .235), RIGHT if s > 0 else LEFT, sides=12, bevel=0)
                for d in range(10):
                    with m.at((0, 0, 0), rot(x=-36 * d)):
                        m.text('plastic_red' if d == 0 else 'cloth_black', str(d), .165, (0, -DR - .0015, 0), depth=0)
                        quads(m, 'brass_dark', [(0, f / 2, w - .11, .006)], (0, -DR - .001, 0))
                        quads(m, 'plastic_dark', [(sx * .22, q * f / 5, .05 if q else .08, .004) for sx in (-1, 1) for q in (-2, -1, 0, 1, 2)], (0, -DR - .0012, 0))
    # +X cheek: the crank. -X cheek: the train that drives it.
    X = HX + .12
    with m.at((X, -.10, 1.02), RIGHT):
        m.lathe('brass', [(.17, 0), (.17, .03), (.13, .05), (.075, .06), (.07, .15), (.05, .16)], sides=20)
        studs(m, 'steel', [(math.cos(q) * .145, math.sin(q) * .145, .034) for q in [i * math.pi / 3 for i in range(6)]], .014, .01, rot())
    with m.at((X + .13, -.10, 1.02), rot(x=-38)):
        m.box('brass', (.035, .10, .60), (0, 0, .25), bevel=.010, taper=(1, .62))
        m.cyl('steel', .022, .30, (.13, 0, .51), RIGHT, sides=10, bevel=0)
        m.lathe('walnut', [(.028, .06), (.040, .08), (.036, .17), (.042, .25), (.030, .275)], (0, 0, .51), RIGHT, sides=14)
    for (y, z, r, k, a) in ((-.08, 1.42, .40, 28, 0), (.375, 1.03, .235, 16, 4), (-.10, .72, .335, 24, 3)):
        with m.at((-X - .055, y, z), rot(z=90) @ rot(y=a)):
            gear(m, r, k, .055, .055, .075, spokes=5, sides=24, ribs=False, bolts=5)
    # Paper: a roll on brackets behind, a strip through the works, out at the front and over the floor.
    m.cyl('paper', .17, 1.1, (-.98, .98, 1.10), RIGHT, sides=22, bevel=0)
    for s in (-1, 1):
        m.cyl('paper_stack', .1705, .002, (-.98 + s * .55, .98, 1.10), RIGHT if s > 0 else LEFT, sides=22, bevel=0)
        m.box('brass', (.03, .26, .10), (-.98 + s * .60, .94, 1.10), bevel=.006)
        m.cyl('steel', .03, .05, (-.98 + s * .605, .98, 1.10), RIGHT, sides=10, bevel=0)
    m.box('brass', (.70, .05, .07), (.98, -1.115, .50), bevel=.006)
    m.box('void', (.60, .004, .018), (.98, -1.1415, .50), bevel=0)
    pts = [(-1.13, .50), (-1.19, .485), (-1.235, .42), (-1.255, .30), (-1.27, .16), (-1.31, .06), (-1.38, .012), (-1.50, .010), (-1.60, .035), (-1.68, .030), (-1.76, .008), (-1.88, .010)]
    tape(m, pts, .56, .98)
    print_ = [(.98 + x, y, .10, .012) for y in (-1.40, -1.44, -1.48) for x in (-.18, 0, .18)]
    for x, y, w, h in print_:
        m.add('plastic_dark', [(x - w / 2, y - h / 2, .0145), (x + w / 2, y - h / 2, .0145), (x + w / 2, y + h / 2, .0145), (x - w / 2, y + h / 2, .0145)], [(0, 1, 2, 3)])
    with m.at((.98, -1.2572, .28), rot(x=5)):
        quads(m, 'plastic_dark', [(x, z, .11, .009) for z in (-.09, -.06, -.03, 0, .03, .06, .09) for x in (-.18, 0, .18)])
        quads(m, 'plastic_red', [(0, -.045, .48, .004)], (0, -.0005, 0))
    # Bell, oil cups, pipes, wax.
    m.lathe('brass', [(.14, 0), (.145, .012), (.120, .06), (.070, .10), (.018, .115), (.014, .14), (0, .145)], (1.30, .28, 1.985), sides=20, caps=False)
    m.cyl('steel_dark', .02, .10, (1.30, .28, 1.95), sides=8, bevel=0)
    for x in (-1.5, -.45, .45):
        m.lathe('brass', [(.022, 0), (.022, .03), (.034, .04), (.034, .09), (.010, .11)], (x, .10, 1.99), sides=10)
    for i, x in enumerate((.35, .50, .65)):
        m.tube('brass' if i != 1 else 'steel', [(x, .87, .22), (x, .90, .50), (x, .90, 1.20 + i * .06), (x + .0, .82, 1.50 + i * .05), (x, .66, 1.72 + i * .02)], .024, sides=8, res=3)
        for z in (.42, 1.02):
            m.cyl('brass_dark', .034, .04, (x, .90, z), sides=8, bevel=0)
    plate(m, 'LOSS CALCULATING ENGINE', .92, .110, (-.98, -1.102, .51), size=.044)
    return {'views': [{'eye': (3.6, -5.2, 2.7), 'aim': (0, -.1, .95), 'lens': 45}, {'eye': (.7, -2.7, 1.9), 'aim': (.1, -.2, 1.2), 'lens': 40}, {'eye': (-4.4, -3.6, 2.0), 'aim': (-.4, 0, 1.0), 'lens': 45}, {'eye': (3.2, 4.2, 2.6), 'aim': (0, 0, 1.0), 'lens': 45}]}


GV = lambda R: {'views': [{'eye': (R * 2.0, -R * 4.0, R * .8), 'aim': (0, 0, 0), 'lens': 50, 'floor': False}, {'eye': (R * .5, -R * 1.5, R * .55), 'aim': (R * .15, 0, R * .3), 'lens': 45, 'floor': False}], 'finish': {'ground': False}}


@prop
def brass_gear_l(m):
    """3 m across, .28 thick. Origin at its centre, spins around Y."""
    gear(m, 1.5, 48, .20, .20, .26, spokes=6, sides=48, bolts=10)
    for i in range(12):
        for s in (-1, 1):
            with m.at((0, 0, 0), rot(z=0 if s < 0 else 180) @ rot(y=i * 30 + 15)):
                studs(m, 'brass_dark', [(0, -.100, 1.345)], .022, .014, sides=8)
    return GV(1.5)


@prop
def brass_gear_s(m):
    """1.2 m across. Its teeth are cut to run with the large one: 19 to 48."""
    gear(m, .60, 19, .20, .085, .13, spokes=5, sides=30, tooth=.108, bolts=6)
    return GV(.6)


@prop
def press_piston(m):
    """6 m. The part ram (rod and stamp) hangs at the top of its stroke; move it down 1.9 m in Z to meet the anvil."""
    # Anvil.
    m.box('steel_dark', (2.4, 1.7, .16), (0, 0, .08), bevel=.012)
    m.box('gunmetal', (2.0, 1.45, .30), (0, 0, .31), bevel=.02, taper=(.94, .94))
    m.box('steel', (1.62, 1.22, .13), (0, 0, .525), bevel=.012)
    m.box('hazard', (2.02, .012, .10), (0, -.728, .22), bevel=0)
    m.text('plastic_red', 'DENIED', .27, (0, 0, .5915), rot(x=-90), depth=0, spacing=1.04)
    studs(m, 'steel', [(x, y, .16) for x in (-1.1, 1.1) for y in (-.72, -.25, .25, .72)], .04, .035, rot())
    # Posts with tie rods.
    for s in (-1, 1):
        m.box('gunmetal', (.24, .56, 3.90), (s * 1.02, 0, 2.05), bevel=.014)
        for y in (-1, 1):
            m.box('gunmetal', (.34, .07, 3.90), (s * 1.02, y * .27, 2.05), bevel=.008)
        m.box('brass', (.05, .30, 3.0), (s * .885, 0, 2.15), bevel=.006)
        studs(m, 'steel', [(s * 1.02 + q * .12, -.305, .45 + i * .52) for i in range(7) for q in (-1, 1)], .020, .014)
        studs(m, 'steel', [(s * 1.02 + q * .12, .305, .45 + i * .52) for i in range(7) for q in (-1, 1)], .020, .014, BACK)
    # Crown and cylinder.
    m.box('gunmetal', (2.44, 1.10, .50), (0, 0, 4.12), bevel=.03, segs=2)
    m.box('brass', (2.46, 1.12, .05), (0, 0, 3.90), bevel=.006)
    m.box('brass', (2.46, 1.12, .05), (0, 0, 4.34), bevel=.006)
    mark(m, .42, (0, -.55, 4.13), mat='paint_red', sq='paint_red', depth=.03, bevel=.004)
    studs(m, 'steel', [(x, -.55, z) for x in (-1.10, -.80, .80, 1.10) for z in (4.00, 4.24)], .030, .022)
    m.lathe('steel_dark', [(.56, 4.36), (.56, 4.44), (.46, 4.47), (.46, 5.68), (.56, 5.71), (.56, 5.80), (.50, 5.84), (.26, 5.86), (.24, 5.98), (.14, 6.0)], sides=26)
    for z in (4.75, 5.08, 5.41):
        m.lathe('brass', [(.462, z - .05), (.485, z - .04), (.485, z + .04), (.462, z + .05)], sides=26, caps=False)
    studs(m, 'steel', [(math.cos(i * math.pi / 5) * .505, math.sin(i * math.pi / 5) * .505, 5.835) for i in range(10)], .028, .03, rot())
    m.lathe('brass', [(.24, 3.72), (.24, 3.80), (.32, 3.84), (.32, 3.88)], sides=22)
    for s in (-1, 1):      # feed pipes
        m.tube('brass' if s > 0 else 'steel', [(s * .46, 0, 5.50), (s * .78, 0, 5.50), (s * .92, 0, 5.36), (s * .92, 0, 4.34)], .055, sides=10, res=4)
        for z in (4.42, 5.10):
            m.cyl('brass_dark', .085, .05, (s * .92, 0, z), sides=10, bevel=.004)
        m.cyl('brass_dark', .085, .06, (s * .50, 0, 5.50), RIGHT, sides=10, bevel=.004)
    with m.at((.30, -.47, 5.24), FRONT):
        m.cyl('brass', .12, .05, (0, 0, .03), sides=18, bevel=.006)
        m.cyl('paper', .10, .003, (0, 0, .056), sides=18, bevel=0)
        m.box('plastic_red', (.008, .08, .003), (.02, .02, .059), rot(z=-40), bevel=0)
    for x, L, r in ((-.72, .55, .030), (-.60, .30, .020), (.70, .42, .026)):
        m.tube('wax', [(x, -.40, 4.36), (x, -.545, 4.375), (x, -.572, 4.33), (x + .01, -.566, 4.10), (x, -.562, 4.34 - L)], [r, r, r, r * .7, r * 1.3], sides=7, res=3)
    # What moves.
    with m.part('ram', pivot=(0, 0, 2.5)):
        m.cyl('chrome', .20, 2.72, (0, 0, 4.46), sides=24, bevel=0)
        m.lathe('brass', [(.36, 3.08), (.36, 3.14), (.25, 3.20), (.21, 3.24)], sides=22)
        m.box('gunmetal', (1.58, 1.18, .38), (0, 0, 2.90), bevel=.025, segs=2)
        m.box('brass', (1.62, 1.22, .06), (0, 0, 2.70), bevel=.008)
        m.box('rubber', (1.50, 1.10, .10), (0, 0, 2.62), bevel=.008)
        with m.at((0, 0, 2.535), scale=(1, 1, -1)):
            m.text('plastic_red', 'DENIED', .27, (0, 0, 0), rot(x=-90), depth=.07, spacing=1.04)
        for s in (-1, 1):
            m.box('brass', (.09, .40, .30), (s * .815, 0, 2.90), bevel=.006)
            studs(m, 'steel', [(s * .60, -.59, z) for z in (2.82, 2.98)], .026, .018)
        m.text('paint_white', 'CLASS 7', .085, (0, -.5915, 2.90), depth=0)
    return {'views': [{'eye': (4.4, -7.4, 2.6), 'aim': (0, 0, 2.95), 'lens': 45}, {'eye': (1.5, -3.0, 1.5), 'aim': (0, 0, 2.2), 'lens': 35}, {'eye': (1.6, -3.0, 1.9), 'aim': (0, 0, .5), 'lens': 40}]}


@prop
def organ_pipes(m):
    """6 m wide, 7 m tall, 1.3 deep, back at y = 0."""
    R = m.rng
    W, D, B = 6.0, 1.30, 1.30
    m.box('steel_dark', (W, D, .14), (0, -D / 2, .07), bevel=.012)
    m.box('gunmetal', (W - .14, D - .14, B - .30), (0, -D / 2, .14 + (B - .30) / 2), bevel=.010)
    m.box('brass', (W - .04, D - .04, .05), (0, -D / 2, B - .135), bevel=.006)
    m.box('walnut', (W - .10, D - .10, .12), (0, -D / 2, B - .06), bevel=.012, segs=2)
    for i in range(6):
        x = -2.45 + i * .98
        frame(m, 'brass', .84, .78, .035, .024, (x, -D + .07, .62), bevel=0)
        if i % 5:
            m.vents('gunmetal', .60, .46, 9, (x, -D + .068, .62), depth=.012)
        else:                                     # stops
            m.box('walnut', (.76, .012, .70), (x, -D + .066, .62), bevel=0)
            for a in range(4):
                for b in range(4):
                    with m.at((x - .255 + a * .17, -D + .060, .36 + b * .17), FRONT):
                        out = .09 if (a * 5 + b * 3 + i) % 7 == 0 else .045
                        m.lathe('brass' if out < .08 else 'plastic_red', [(.012, 0), (.012, out - .02), (.030, out - .012), (.034, out), (.026, out + .010)], sides=8)
    studs(m, 'brass', [(x, -D + .068, z) for x in [-2.94 + i * .98 for i in range(7)] for z in (.22, .62, 1.02)], .020, .014)

    def pipe(x, y, r, h, mat, sides=16, mouth=True):
        with m.at((x, y, B)):
            f = r * 1.9
            m.lathe(mat, [(r * .30, 0), (r * .36, .05), (r, f), (r, h - .10), (r * 1.05, h - .09), (r * 1.05, h - .02), (r * .98, h), (r * .88, h)], sides=sides, caps=False)
            m.lathe('void', [(r * .88, h), (r * .88, h - .22), (0, h - .22)], sides=sides, caps=False)
            if mouth:
                a, hh = r * .62, r * 1.7
                m.prism('brass_dark', [(-a, 0), (a, 0), (a, hh * .55), (0, hh), (-a, hh * .55)], r * .5, (0, -r * 1.02, f + .02), bevel=.004)
                quads(m, 'void', [(0, r * .28, a * 1.7, r * .26)], (0, -r * 1.022, f + .02))
                m.box('brass', (a * 2.1, r * .16, r * .10), (0, -r * 1.05, f + .02 + r * .12), bevel=.003)
    half = [(.245, 5.70), (.205, 5.10), (.180, 4.45), (.155, 3.85), (.135, 3.35), (.115, 2.95), (.115, 3.05), (.135, 3.60), (.165, 4.35), (.205, 5.15)]
    half = [(r * .935, h) for r, h in half]
    x = 0
    for i, (r, h) in enumerate(half):
        if i:
            x += half[i - 1][0] + r + .012
        for s in ((-1, 1) if i else (1,)):
            pipe(s * x, -D + .36 - (.10 if i in (0, 9) else 0), r, h, 'brass' if i not in (4, 5, 6) else 'steel')
    for i in range(10):
        pipe(-2.6 + i * .578, -.34, .17, 3.6 + 1.5 * abs(math.sin(i * 1.9)), 'steel_dark', 12, False)
    # Rails that hold them, stepping with the pipes.
    for z, x0, x1 in ((B + 1.75, -2.9, 2.9), (B + 2.62, -2.9, 2.9)):
        m.box('gunmetal', (x1 - x0, .10, .09), (0, -.66, z), bevel=.008)
        m.box('brass', (x1 - x0, .012, .03), (0, -.715, z), bevel=0)
    for sx in (-1, 1):
        m.box('gunmetal', (.12, .16, 3.0), (sx * 2.92, -.60, B + 1.5), bevel=.010)
        m.box('gunmetal', (.10, .60, .10), (sx * 2.92, -.30, B + 2.62), bevel=.006)
        m.lathe('brass', [(.09, 0), (.10, .03), (.04, .10), (.07, .18), (0, .30)], (sx * 2.92, -.60, B + 3.0), sides=8, smooth=False)
    m.box('gunmetal', (1.5, .10, .09), (0, -.66, B + 4.0), bevel=.008)
    m.box('gunmetal', (.10, .10, 1.5), (0, -.62, B + 3.4), bevel=0)
    # Wax has come up through a few of them.
    for i, s in ((1, -1), (3, 1), (8, 1), (6, -1)):
        x = sum(half[k][0] + half[k + 1][0] + .012 for k in range(i)) * s
        r, h = half[i]
        y0 = -D + .36
        m.ball('wax', r * .86, (x, y0, B + h - .02), seg=12, rings=6, scale=(1, 1, .35))
        for k in range(3):
            a = math.radians(-120 + k * 38 + i * 5)
            q = lambda e, z: (x + math.cos(a) * r * e, y0 + math.sin(a) * r * e, B + z)
            L = R.uniform(.35, 1.3)
            m.tube('wax', [q(.7, h), q(1.06, h + .01), q(1.10, h - .10), q(1.03, h - .10 - L * .5), q(1.03, h - .10 - L)], [.028, .034, .030, .020, .034], sides=6, res=2)
    plate(m, 'VOLUNTARY', .90, .110, (0, -D + .046, 1.24), size=.056)
    return {'views': [{'eye': (4.6, -9.6, 3.4), 'aim': (0, -.4, 3.3), 'lens': 42}, {'eye': (1.3, -4.2, 2.0), 'aim': (.4, -.6, 2.0), 'lens': 35}]}


@prop
def paper_roll_giant(m):
    """3 m across, 2.2 wide, on an axle. Origin at its centre, spins around X."""
    W, R = 2.2, 1.5
    n = 56
    rad = lambda i: (R - .035 * (i / n)) * (1 + .004 * math.sin(i * 1.7))      # one turn of the spiral, very thick paper
    out = [(rad(i) * math.cos(2 * math.pi * i / n), rad(i) * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    vs, fs, uv = [], [], []
    xs = (-W / 2, -W / 2 + .012, W / 2 - .012, W / 2)
    for k, x in enumerate(xs):
        e = .985 if k in (0, 3) else 1
        vs += [(x, y * e, z * e) for y, z in out]
    N = n + 1
    for k in range(3):
        for i in range(n):
            a = k * N + i
            fs.append((a, a + N, a + N + 1, a + 1)[::-1])
            c = 2 * math.pi * R / n
            uv.append([(xs[k], c * i), (xs[k + 1], c * i), (xs[k + 1], c * (i + 1)), (xs[k], c * (i + 1))][::-1])
    a, b = V(vs[fs[0][1]]) - V(vs[fs[0][0]]), V(vs[fs[0][2]]) - V(vs[fs[0][0]])
    if a.cross(b).dot(V((0, vs[fs[0][0]][1], vs[fs[0][0]][2]))) < 0:
        fs, uv = [tuple(reversed(f)) for f in fs], [list(reversed(u)) for u in uv]
    m.add('paper', vs, fs, uv, smooth=True)
    q0, q1 = V((0, *out[n])), V((0, *out[0]))        # the step where the sheet ends
    m.add('paper_stack', [q0 - V((W / 2, 0, 0)), q0 + V((W / 2, 0, 0)), q1 + V((W / 2, 0, 0)), q1 - V((W / 2, 0, 0))], [(0, 1, 2, 3), (3, 2, 1, 0)])
    for s in (-1, 1):
        r = RIGHT if s > 0 else LEFT
        # The end: rings of edge, a little dished, with a few turns standing proud.
        prof = [(1.47, 1.100), (1.20, 1.097), (1.195, 1.112), (1.13, 1.112), (1.125, 1.094), (.82, 1.090), (.815, 1.100), (.78, 1.100), (.775, 1.086), (.30, 1.080)]
        m.lathe('paper_stack', prof, r=r, sides=n, caps=False)
        m.lathe('cardboard', [(.30, 1.120), (.30, 1.080)][::-1] + [(.30, 1.13), (.24, 1.13)], r=r, sides=28, caps=False)
        m.lathe('brass', [(.245, 1.10), (.245, 1.16), (.225, 1.175), (.14, 1.18), (.13, 1.24), (.10, 1.25), (.10, 1.44), (.085, 1.45)], r=r, sides=24)
        studs(m, 'steel', [V((s * 1.176, math.cos(i * math.pi / 4) * .185, math.sin(i * math.pi / 4) * .185)) for i in range(8)], .018, .014, r)
        m.box('steel', (.10, .06, .06), (s * 1.38, .0, .105), bevel=.004)
        for i in range(3):     # dents and tears in the edge
            t = i * 2.1 + s
            m.sheet('paper', .30, .22, (s * 1.115, math.cos(t) * 1.40, math.sin(t) * 1.40), rot(x=math.degrees(t)) @ rot(y=s * 62), curl=.03, crumple=.02, res=(3, 3))
    # Ledger print: columns run right round, lines cross them.
    for x, w, c in ((-.98, .008, 'plastic_red'), (-.95, .004, 'plastic_red'), (-.45, .005, 'plastic_dark'), (.10, .005, 'plastic_dark'), (.55, .005, 'plastic_dark'), (.95, .008, 'plastic_red')):
        vs2 = [(x + e * w / 2, y * 1.0012, z * 1.0012) for y, z in out for e in (-1, 1)]
        m.add(c, vs2, [(i * 2 + 1, i * 2 + 3, i * 2 + 2, i * 2) for i in range(n)])
    G = m.rng
    for i in range(0, n, 2):
        y0, z0 = (V((0, *out[i])) + V((0, *out[i + 1]))).yz / 2
        a = math.atan2(z0, y0)
        with m.at((0, y0 * 1.0014, z0 * 1.0014), rot(x=math.degrees(a) + 180)):
            quads(m, 'plastic_dark', [(-.70 + G.uniform(-.06, .06), 0, G.uniform(.22, .36), .030), (-.18, 0, G.uniform(.25, .42), .030), (.32, 0, .22, .030), (.75, 0, .22, .030)], (0, -.0012, 0))
    return {'views': [{'eye': (4.4, -5.6, 1.6), 'aim': (0, 0, 0), 'lens': 45, 'floor': False}, {'eye': (2.6, -2.2, .6), 'aim': (.6, -.4, .2), 'lens': 40, 'floor': False}], 'finish': {'ground': False}}


@prop
def ledger_pylon(m):
    """4 m. The seam is on the front and the back."""
    q = lambda z: .40 - (z - .5) * .062       # half width of the shaft
    m.box('steel_dark', (1.30, 1.30, .12), (0, 0, .06), bevel=.014)
    m.box('brass', (1.18, 1.18, .10), (0, 0, .17), bevel=.012, segs=2)
    m.box('paper_stone', (1.04, 1.04, .22), (0, 0, .33), bevel=.012, taper=(.94, .94))
    m.box('brass', (.96, .96, .07), (0, 0, .475), bevel=.010)
    zs = [.50, 1.12, 1.62, 2.24, 2.70, 3.16, 3.50]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        off = (.012, -.010, .008, -.014, .010, .0)[i]
        for s in (-1, 1):       # two leaves, split down the middle
            wa, wb = q(a), q(b)
            g = .020
            o = lambda w, z: [(s * g, -w, z), (s * w, -w, z), (s * w, w, z), (s * g, w, z)]
            loft(m, 'paper_stone', [[(x, y + off * s, z) for x, y, z in o(wa, a + .008)], [(x, y + off * s, z) for x, y, z in o(wb, b - .008)]], bevel=.012)
        w = q(b)
        if i < 5:
            for s in (-1, 1):
                m.box('brass', (w - .02, 2 * w + .035, .030), (s * (w / 2 + .024), 0, b), bevel=.004)
    m.box('glow_red', (.05, .70, 2.96), (0, 0, 2.0), bevel=0, taper=(1, .50), emit=.8)
    # Corner straps.
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar(m, 'brass', (sx * (q(.5) - .002), sy * (q(.5) - .002), .50), (sx * (q(3.5) - .002), sy * (q(3.5) - .002), 3.50), .066, .066, bevel=.006, up=(0, 1, 0))
            for s in (-1, 1):
                studs(m, 'brass_dark', [(sx * (q(z) + .031), sy * q(z), z) for z in (.8, 1.4, 1.95, 2.5, 2.95, 3.35)], .014, .008, RIGHT if sx > 0 else LEFT) if s > 0 else studs(m, 'brass_dark', [(sx * q(z), sy * (q(z) + .031), z) for z in (.8, 1.4, 1.95, 2.5, 2.95, 3.35)], .014, .008, FRONT if sy < 0 else BACK)
    # Cap: brass, with the point split too.
    w = q(3.5) + .035
    for s in (-1, 1):
        loft(m, 'brass', [[(s * .016, -w, 3.50), (s * w, -w, 3.50), (s * w, w, 3.50), (s * .016, w, 3.50)], [(s * .016, -w, 3.56), (s * w, -w, 3.56), (s * w, w, 3.56), (s * .016, w, 3.56)], [(s * .016, -.012, 4.0), (s * .03, -.012, 4.0), (s * .03, .012, 4.0), (s * .016, .012, 4.0)]], bevel=.006)
    loft(m, 'glow_red', [[(-.014, -w + .03, 3.51), (.014, -w + .03, 3.51), (.014, w - .03, 3.51), (-.014, w - .03, 3.51)], [(-.014, -.008, 3.96), (.014, -.008, 3.96), (.014, .008, 3.96), (-.014, .008, 3.96)]], emit=.8)
    # Entries cut into the stone.
    G = m.rng
    lean = math.degrees(math.atan(.062))
    for yaw in (0, 90, 180, 270):
        with m.at((0, 0, 0), rot(z=yaw)):
            for i, (a, b) in enumerate(zip(zs[:-1], zs[1:-1])):
                z = (a + b) / 2
                hw = q(z)
                rows = int((b - a - .16) / .052)
                L = []
                for k in range(rows):
                    zz = (rows / 2 - k - .5) * .052
                    if yaw % 180 == 0:
                        for s in (-1, 1):
                            u = hw - .125
                            L.append((s * (.055 + u / 2 * G.uniform(.75, 1)), zz, u * G.uniform(.6, .95), .013))
                    else:
                        L += [(-hw * .42, zz, hw * .5, .013), (hw * .30, zz, hw * G.uniform(.4, .75), .013)]
                quads(m, 'plastic_dark', L, (0, -hw - .0165, z), rot(x=-lean))
    plate(m, 'PAGE 1', .32, .095, (0, -.505, .33), rot(x=-8), size=.046)
    for i, (x, y, z0, L) in enumerate(((.03, -1, 2.45, 1.2), (-.03, -1, 1.75, .9), (.02, 1, 2.9, 1.5))):
        f = lambda z: y * (q(z) + .014)
        m.tube('wax', [(x * .3, f(z0) * .96, z0 + .05), (x, f(z0), z0), (x * 1.5, f(z0 - L * .4), z0 - L * .4), (x * .9, f(z0 - L * .75), z0 - L * .75), (x * 1.6, f(z0 - L), z0 - L)], [.012, .020, .013, .016, .026], sides=6, res=3)
    return {'views': [{'eye': (2.6, -5.6, 2.0), 'aim': (0, 0, 2.0), 'lens': 45}, {'eye': (.8, -1.9, 1.6), 'aim': (0, 0, 1.3), 'lens': 40}]}


@prop
def wax_pool_rim(m):
    """A set edge about 3 m across, open in the middle (about 2.2 m) for the pool itself, whose level should be about .07."""
    R = m.rng
    n = 56
    nz = lambda t, f, s: noise.noise(V((math.cos(t) * f, math.sin(t) * f, s)))
    mid = lambda t: 1.28 * (1 + .13 * nz(t, 1.1, 2) + .05 * nz(t, 3.2, 5))
    wid = lambda t: .20 * (1 + .55 * nz(t, 2.0, 8))
    hgt = lambda t: .125 * (1 + .60 * nz(t, 2.6, 11) + .25 * nz(t, 7, 3))
    prof = [(-1.05, 0), (-.95, .30), (-.62, .72), (-.25, .96), (.05, 1.0), (.36, .86), (.62, .52), (.92, .22), (1.35, .07), (1.75, 0)]
    vs, fs, uv = [], [], []
    k = len(prof)
    for i in range(n):
        t = 2 * math.pi * i / n
        lobe = 1 + .55 * max(0, nz(t, 4.5, 21))
        for a, h in prof:
            q = mid(t) + wid(t) * a * (lobe if a > .5 else 1)
            z = hgt(t) * h + (.010 * noise.noise(V((math.cos(t) * q * 6, math.sin(t) * q * 6, 1))) if 0 < h else 0)
            vs.append((math.cos(t) * q, math.sin(t) * q, max(z, 0)))
    for i in range(n):
        for j in range(k - 1):
            a, b = i * k + j, (i + 1) % n * k + j
            fs.append((a, a + 1, b + 1, b))
            u0, u1 = 1.28 * 2 * math.pi * i / n, 1.28 * 2 * math.pi * (i + 1) / n
            uv.append([(u0, j * .05), (u0, j * .05 + .05), (u1, j * .05 + .05), (u1, j * .05)])
    a, b = V(vs[fs[4][1]]) - V(vs[fs[4][0]]), V(vs[fs[4][3]]) - V(vs[fs[4][0]])
    if a.cross(b).z < 0:
        fs, uv = [tuple(reversed(f)) for f in fs], [list(reversed(u)) for u in uv]
    m.add('wax', vs, fs, uv, smooth=True)
    for i in range(13):        # runs and gobbets beyond the edge
        t = R.uniform(0, 6.28)
        q = mid(t) + wid(t) * R.uniform(1.5, 2.2)
        puddle(m, math.cos(t) * q, math.sin(t) * q, R.uniform(.05, .13), i, h=R.uniform(.012, .03), n=10)
    for i in range(9):         # what fell in
        t = i * .7 + R.uniform(-.2, .2)
        q = mid(t) + R.uniform(-.10, .10)
        with m.at((math.cos(t) * q, math.sin(t) * q, hgt(t) * .72), rot(z=math.degrees(t) + R.uniform(-40, 40)) @ rot(x=R.uniform(-24, 24), y=R.uniform(-30, 10))):
            if i % 3 == 0:
                ream(m, .21, .29, .06)
            elif i % 3 == 1:
                m.sheet('paper', .21, .297, (0, 0, .04), curl=.03, crumple=.02, res=(3, 3))
            else:
                m.box('envelope', (.24, .32, .02), (0, 0, .02), bevel=0)
    return {'views': [{'eye': (2.6, -3.6, 2.2), 'aim': (0, 0, 0), 'lens': 42}, {'eye': (.9, -2.5, .75), 'aim': (.1, -1.1, .05), 'lens': 40}]}


@prop
def binding_gate_lock(m):
    """2 m across, back at y = 0, origin at its centre. The part dial turns around Y; bolt_0 to bolt_3 slide outwards along their own length."""
    # Back plate, twelve sided.
    n = 12
    ring = lambda r, y: [(r * math.sin(2 * math.pi * (i + .5) / n), y, r * math.cos(2 * math.pi * (i + .5) / n)) for i in range(n)]
    loft(m, 'gunmetal', [ring(1.0, 0), ring(1.0, -.07), ring(.965, -.09), ring(.80, -.09)])
    m.lathe('brass', [(.99, .085), (.985, .115), (.955, .130), (.800, .130), (.775, .115), (.770, .05)], r=FRONT, sides=48, caps=False)
    studs(m, 'steel', [(math.sin(t) * .905, -.130, math.cos(t) * .905) for t in [2 * math.pi * (i + .5) / 16 for i in range(16) if i not in (0, 7, 8, 15)]], .026, .020, sides=8)
    # Marks round the ring, and three lamps for three gates.
    for i in range(48):
        t = i * 7.5
        if i % 4:
            with m.at((0, 0, 0), rot(y=t)):
                quads(m, 'plastic_dark', [(0, .815, .005, .022)], (0, -.1308, 0))
    m.lathe('void', [(.775, .060), (.48, .060)], r=FRONT, sides=36, caps=False)
    # Four bolts, crosswise.
    for i in range(4):
        a = 45 + i * 90
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        with m.part(f'bolt_{i}', pivot=(d.x * .60, -.12, d.z * .60)):
            with m.at((0, 0, 0), rot(y=a)):
                m.box('steel', (.17, .10, .52), (0, -.185, .70), bevel=.012, segs=2)
                m.box('brass', (.20, .115, .06), (0, -.185, .54), bevel=.006)
                m.box('brass_dark', (.05, .012, .30), (0, -.240, .74), bevel=.003)
        with m.at((0, 0, 0), rot(y=a)):          # keeps
            for s in (-1, 1):
                m.box('brass', (.055, .16, .15), (s * .125, -.200, .885), bevel=.008)
            m.box('brass', (.305, .035, .15), (0, -.268, .885), bevel=.008)
            studs(m, 'steel', [(s * .125, -.2855, .885 + q * .045) for s in (-1, 1) for q in (-1, 1)], .015, .010)
    with m.part('dial', pivot=(0, -.15, 0)):
        with m.at((0, -.155, 0)):
            gear(m, .70, 36, .09, .10, .20, spokes=0, sides=40, bolts=6, tooth=.045)
        m.lathe('brass_dark', [(.56, .125), (.54, .165), (.20, .175)], r=FRONT, sides=40, caps=False)
        for i in range(3):       # three chevrons chase each other round the hub
            with m.at((0, 0, 0), rot(y=i * 120)):
                for k in range(3):
                    a = .185 - k * .038
                    m.prism('brass', [(-a, 0), (0, a * .62), (a, 0), (a, .034), (0, a * .62 + .034), (-a, .034)], .040, (0, -.208, .255 + k * .060), bevel=.005)
            with m.at((0, 0, 0), rot(y=i * 120 + 60)):
                m.box('brass', (.055, .055, .44), (0, -.200, .37), bevel=.008)
                m.cyl('steel_dark', .034, .16, (0, -.250, .52), FRONT, sides=12, bevel=.004)
                m.ball('plastic_red', .050, (0, -.345, .52), seg=14, rings=8)
        with m.at((0, -.155, 0), FRONT):
            m.lathe('brass', [(.20, .02), (.20, .10), (.185, .118), (.150, .122), (.140, .105)], sides=28, caps=False)
            m.lathe('glow_red', [(.142, .104), (.05, .112), (0, .113)], sides=20, caps=False, emit=.6)
        m.prism('void', [(-.016, -.075), (.016, -.075), (.010, .0), (.026, .018), (.026, .040), (.012, .054), (-.012, .054), (-.026, .040), (-.026, .018), (-.010, .0)], .004, (0, -.272, 0), bevel=0)
    # A strap with the notice on it, and wax where it was sealed.
    plate(m, 'BOUND', .36, .095, (0, -.129, .878), size=.050)
    plate(m, 'NOT TO BE OPENED BY THE INSURED', .60, .062, (0, -.129, -.878), size=.0205)
    for x, z, r, L in ((-.83, .30, .075, .15), (.85, .25, .060, .10)):
        with m.at((x, -.130, z), FRONT):
            puddle(m, 0, 0, r, x * 3, h=.024, n=16)
        m.tube('wax', [(x, -.140, z - r * .5), (x, -.150, z - r - .02), (x + .004, -.142, z - r - L * .5), (x, -.142, z - r - L)], [.022, .020, .014, .022], sides=7, res=3)
    return {'views': [{'eye': (1.7, -3.7, .5), 'aim': (0, 0, 0), 'lens': 50, 'floor': False}, {'eye': (.6, -1.5, .3), 'aim': (0, 0, .05), 'lens': 45, 'floor': False}]}


if __name__ == '__main__':
    kit.main(P, 'props')
