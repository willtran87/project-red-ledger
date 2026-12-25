"""Things lying about to be picked up.  Blender -b --factory-startup -P art/pickups.py -- [--shots DIR] [name ...]

Front faces -y, standing on z = 0. They are read from across a room, so each has one outline and one colour that
belong to it: ammunition is boxes and cylinders, credentials are three different shapes, power-ups are odd ones out."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kit
from kit import rot, V
from weapons import (ALONG, SIDE, bar, carve, cham, fitting, mark, nut, ringed, rounded, s_box, s_cyl, s_prism, screw, slab, tidy, words)

P = {}
UP = rot(x=-90)     # lettering and marks on a top, read from the front


def pickup(f):
    P[f.__name__] = f
    return f


def views(m, eye=None, aim=None, **finish):
    tidy(m)
    v = dict(res=(800, 800), samples=32)
    if eye:
        v['eye'] = eye
    if aim:
        v['aim'] = aim
    return {'finish': finish, 'views': [v]}


# ---- shapes
def bent(m, mat, rows, t, n=8, cy=0, bevel=.004, **k):
    """A plate wrapped round an upright ellipse. rows, from the bottom: (z, from, to, rx, ry), angles in degrees from
    the front, plus towards +x. t: thickness, outwards."""
    R, w, vs, fs = len(rows), n + 1, [], []
    for s in (1, 0):
        for z, a0, a1, rx, ry in rows:
            for j in range(w):
                a = math.radians(a0 + (a1 - a0) * j / n)
                vs.append(((rx + t * s) * math.sin(a), cy - (ry + t * s) * math.cos(a), z))
    o = R * w
    for i in range(R - 1):
        for j in range(n):
            p = i * w + j
            fs += [(p, p + 1, p + w + 1, p + w), (o + p, o + p + w, o + p + w + 1, o + p + 1)]
        p, q = i * w, i * w + n
        fs += [(o + p, p, p + w, o + p + w), (q, o + q, o + q + w, q + w)]
    for j in range(n):
        p, q = j, (R - 1) * w + j
        fs += [(p, o + p, o + p + 1, p + 1), (q, q + 1, o + q + 1, o + q)]
    m.add(mat, vs, fs, bevel=bevel, sharp=40, **k)


def loft(m, mat, rows, n=24, **k):
    """Rings of (z, rx, ry, y) from the bottom, closed at both ends."""
    vs, fs = [], []
    for z, rx, ry, y in rows:
        for j in range(n):
            a = 2 * math.pi * j / n
            vs.append((rx * math.cos(a), y + ry * math.sin(a), z))
    for i in range(len(rows) - 1):
        for j in range(n):
            p, q = i * n + j, i * n + (j + 1) % n
            fs.append((p, q, q + n, p + n))
    fs += [tuple(reversed(range(n))), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    m.add(mat, vs, fs, smooth=True, **k)


def strap(pts, t):
    """An outline t thick along (y, z) points, for slab()."""
    A = [np.array(p, float) for p in pts]
    l, r = [], []
    for i, p in enumerate(A):
        d = A[min(i + 1, len(A) - 1)] - A[max(i - 1, 0)]
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * t / 2
        l.append(tuple(p + n))
        r.append(tuple(p - n))
    o = r + l[::-1]
    area = sum(o[i - 1][0] * o[i][1] - o[i][0] * o[i - 1][1] for i in range(len(o)))
    return o if area > 0 else o[::-1]


def arc(cy, cz, r, a0, a1, n):
    return [(cy + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def tape(m, mat, pts, w, t=.0014):
    """A flat ribbon through points, facing the front as far as it can."""
    Q = [V(p) for p in pts]
    S = []
    E = [Q[0] * 2 - Q[1]] + Q + [Q[-1] * 2 - Q[-2]]
    for i in range(1, len(E) - 2):
        for j in range(4):
            u = j / 4
            a, b, c, d = E[i - 1:i + 3]
            S.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    S.append(Q[-1])
    vs, fs = [], []
    for i, p in enumerate(S):
        d = (S[min(i + 1, len(S) - 1)] - S[max(i - 1, 0)]).normalized()
        s = d.cross(V((0, 1, 0))).normalized() * w / 2
        n = s.cross(d).normalized() * t / 2
        vs += [tuple(p - s - n), tuple(p + s - n), tuple(p + s + n), tuple(p - s + n)]
        if i:
            o = 4 * i - 4
            fs += [(o + j, o + 4 + j, o + 4 + (j + 1) % 4, o + (j + 1) % 4) for j in range(4)]
    fs += [(0, 1, 2, 3), tuple(len(vs) - 4 + j for j in (3, 2, 1, 0))]
    m.add(mat, vs, fs, bevel=0, wear=0)


def rbox(m, mat, w, d, z0, z1, r=.02, bevel=.004, y=0, n=3, cuts=(), **k):
    """An upright box with round corners."""
    o = rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], r, n)
    carve(m, mat, s_prism([(a, -b) for a, b in reversed(o)], z1 - z0, (0, y, z0), rot(x=90)), list(cuts), bevel=bevel, **k)


def staples(m, x, y, z, w, n, step, mat='steel', h=.012):
    """A stick of staples lying along y, crown up."""
    for i in range(n):
        m.box(mat if (i // 3) % 2 else 'chrome', (w, step * .92, h), (x, y + (i - (n - 1) / 2) * step, z), bevel=0)


# ---- ammunition
@pickup
def staples_small(m):
    # A little white box with its lid thrown back, full of sticks of staples.
    W, D, H = .150, .110, .078
    rbox(m, 'paint_white', W, D, 0, H, .012, .0025, cuts=[s_box((W - .014, D - .014, .10), (0, 0, H + .010))])
    rbox(m, 'paint_dark', W + .004, D + .004, 0, .020, .013, .002)
    m.box('void', (W - .016, D - .016, .001), (0, 0, H - .038), bevel=0)
    for i in range(5):
        x = (i - 2) * .0265
        with m.at((x, 0, H - .006 + (.010 if i in (1, 4) else 0)), rot(x=(0, 5, 0, -3, 6)[i])):
            m.box('steel', (.0225, .088, .004), (0, 0, .0068), bevel=.0008)
            for s in (-1, 1):
                m.box('steel', (.0018, .088, .020), (s * .0103, 0, -.0032), bevel=0)
            for k in range(11):
                m.box('void', (.0230, .0007, .0004), (0, (k - 5) * .0080, .0090), bevel=0)
    with m.at((0, D / 2 - .001, H), rot(x=-22)):
        m.box('paint_white', (W, .004, .086), (0, .004, .043), bevel=.0014)
        m.box('paint_red', (W - .020, .001, .040), (0, .0018, .044), bevel=0)
        words(m, 'paper', '500 CROWNS', .015, (0, .0012, .044), None, .0006, res=1, width=.108)
        m.cyl('steel', .0030, W - .01, (0, .003, .0), SIDE, sides=8, bevel=0)
    mark(m, 'paint_red', .040, (0, -D / 2 - .0002, .050), None, .0014)
    return views(m, (.22, -.42, .30), (0, .01, .065))


@pickup
def staples_large(m):
    # The carton: white, charcoal base, taped, with the sticks standing in the open top.
    W, D, H = .36, .27, .30
    rbox(m, 'paint_white', W, D, .02, H, .022, .004, cuts=[s_box((W - .036, D - .036, .2), (0, 0, H + .06)), *[s_box((.03, .090, .030), (x * W / 2, 0, .215)) for x in (-1, 1)]])
    rbox(m, 'steel_dark', W + .012, D + .012, 0, .078, .026, .005)
    m.box('void', (W - .04, D - .04, .002), (0, 0, H - .038), bevel=0)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box('steel_dark', (.034, .034, .240), (x * (W / 2 - .011), y * (D / 2 - .011), .180), bevel=.008, segs=2)
        m.box('steel', (.004, .108, .046), (x * (W / 2 + .0005), 0, .215), bevel=.002)
        m.box('void', (.006, .088, .028), (x * (W / 2 + .0005), 0, .215), bevel=0)
    for i in range(6):
        x = (i - 2.5) * .0505
        for j in range(2):
            z = H - .002 + ((i * 5 + j * 3) % 4) * .004
            m.box('steel', (.043, .104, .012), (x, (j - .5) * .110, z), bevel=.0014)
            for k in range(6):
                m.box('void', (.0436, .0012, .0006), (x, (j - .5) * .110 + (k - 2.5) * .0160, z + .0060), bevel=0)
    m.box('paint_red', (W - .040, .001, .034), (0, -D / 2 - .0006, .106), bevel=0)
    words(m, 'paper', '5000 CROWNS', .018, (0, -D / 2 - .0014, .106), None, .0008, res=1, width=.24)
    mark(m, 'paint_red', .112, (0, -D / 2 - .0002, .200), None, .003)
    return views(m, (.52, -1.05, .72), (0, 0, .15))


def rivet(m, at, r, L=.13, rad=.0170, tip='steel', body='paint_red'):
    """One charge: red case, brass foot, steel point. Along z from its foot."""
    with m.at(at, r):
        m.lathe('brass', [(rad * .7, 0), (rad * 1.08, .001), (rad * 1.08, .007), (rad, .010), (rad, .016)], sides=12)
        m.lathe(body, [(rad, .016), (rad, L * .72), (rad * .93, L * .75)], sides=12, caps=False)
        m.lathe(tip, [(rad * .80, L * .74), (rad * .80, L * .84), (rad * .42, L * .95), (0, L)], sides=12, caps=False)


@pickup
def fasteners_small(m):
    # Seven charges in a bundle, lying on their side with the points to the front.
    with m.at((0, 0, 0), None, (1.3, 1.3, 1.3)):
        q = rot(x=90)
        R = .0360
        c = .0545
        cells = [(0, 0)] + [(R * math.cos(math.radians(60 * i)), R * math.sin(math.radians(60 * i))) for i in range(6)]
        with m.at((0, 0, 0)):
            for i, (x, z) in enumerate(cells):
                rivet(m, (x, .082 + .003 * (i % 3), c + z), q, .165, .0170)
            o = [((R + .0195) * 1.02 * math.cos(math.radians(60 * i + 30 + d)) / math.cos(math.radians(d if abs(d) < 30 else 0)) * .985, (R + .0195) * 1.02 * math.sin(math.radians(60 * i + 30 + d)) * .985) for i in range(6) for d in (-18, 0, 18)]
            for y, h in ((-.004, .026), (.050, .018)):
                hull = [(1.0 * a, b + c) for a, b in o]
                carve(m, 'cloth_black' if h < .02 else 'paint_white', s_prism(hull, h, (0, y - h / 2, 0)), [s_prism([(a * .955, (b - c) * .955 + c) for a, b in hull], h * 2, (0, y - h, 0))], bevel=.0014)
        m.box('steel', (.030, .030, .008), (0, -.004, c + R + .0205), bevel=.002)
        m.box('paint_red', (.018, .034, .006), (0, -.004, c + R + .0245), bevel=.002)
    return views(m, (.36, -.56, .34), (0, 0, .07))


@pickup
def fasteners_large(m):
    # A charcoal trunk, lid up, rows of red charges inside.
    W, D, H = .46, .29, .215
    rbox(m, 'steel_dark', W, D, .012, H, .020, .005, cuts=[s_box((W - .040, D - .040, .16), (0, 0, H + .02))])
    m.box('rubber', (W - .042, D - .042, .012), (0, 0, H - .052), bevel=0, wear=0)
    for i in range(7):
        for j in range(3):
            x, y = (i - 3) * .0575, (j - 1) * .076
            m.lathe('paint_red', [(.0235, H - .050), (.0235, H - .006), (.0215, H - .002)], (x, y, 0), sides=10, caps=False)
            m.lathe('steel', [(.0185, H - .004), (.0185, H + .014), (.0095, H + .036), (0, H + .042)], (x, y, 0), sides=10, caps=False)
    for x in (-1, 1):
        bar(m, 'steel', [(x * .150 - .013, 0), (x * .150 + .013, 0), (x * .150 + .013, .006), (x * .150 - .013, .006)], -D / 2, D / 2, z=.004, bevel=.002)
        m.box('gunmetal', (.026, .007, H - .012), (x * .150, -D / 2 - .002, H / 2 + .004), bevel=.002)
        for z in (.030, H - .024):
            screw(m, 'steel', (x * .150, -D / 2 - .0055, z), (0, -1, 0), .006, .003)
        for y in (-1, 1):
            m.box('gunmetal', (.040, .040, .034), (x * (W / 2 - .015), y * (D / 2 - .015), .018), bevel=.006)
        m.tube('steel', [(x * (W / 2 + .002), -.055, .150), (x * (W / 2 + .024), -.050, .138), (x * (W / 2 + .024), .050, .138), (x * (W / 2 + .002), .055, .150)], .006, sides=8, res=3)
    # Lid.
    with m.at((0, D / 2 - .006, H + .002), rot(x=-68)):
        carve(m, 'steel_dark', s_box((W, D, .050), (0, -D / 2 + .006, .025)), [s_box((W - .034, D - .034, .060), (0, -D / 2 + .006, .0))], bevel=.005)
        m.box('paint_white', (W - .06, D - .06, .003), (0, -D / 2 + .006, .0288), bevel=0)
        m.box('paint_red', (W - .06, .040, .001), (0, -.048, .0270), bevel=0)
        words(m, 'paper', 'FASTENERS', .026, (0, -.048, .0264), rot(x=90), .001, res=1, width=.30)
        mark(m, 'paint_red', .125, (0, -.160, .0272), rot(x=90), .002)
        m.cyl('steel', .0055, W - .05, (0, .004, -.001), SIDE, sides=10, bevel=.001)
    m.box('paint_white', (.060, .010, .066), (0, -D / 2 - .004, H - .034), bevel=.004, segs=2)
    m.box('steel', (.030, .008, .018), (0, -D / 2 - .010, H - .024), bevel=.002)
    m.box('void', (.012, .002, .016), (0, -D / 2 - .0096, H - .050), bevel=0)
    mark(m, 'paint_red', .070, (0, -D / 2 - .0002, .080), None, .002)
    return views(m, (.55, -1.10, .80), (0, .03, .20))


def can(m, x=0, y=0, z=0, s=1.0, sides=24):
    """A suppression canister, 27 cm: red with a white belly band and charcoal ends."""
    with m.at((x, y, z), None, (s, s, s)):
        m.lathe('steel_dark', [(.054, 0), (.0600, .003), (.0625, .008), (.0625, .036), (.0600, .040)], sides=sides)
        m.lathe('car_red', [(.0590, .038), (.0590, .214)], sides=sides, caps=False)
        m.lathe('paint_white', [(.0594, .084), (.0604, .085), (.0604, .165), (.0594, .166)], sides=sides, caps=False)
        for q in (.072, .176):
            m.lathe('steel', [(.0590, q - .004), (.0615, q - .003), (.0615, q + .003), (.0590, q + .004)], sides=sides, caps=False)
        m.lathe('steel_dark', [(.0600, .212), (.0625, .216), (.0625, .238), (.0560, .246), (.0400, .249), (.0400, .254)], sides=sides, caps=False)
        m.lathe('car_red', [(.0330, .249), (.0330, .262), (.0290, .267), (0, .268)], sides=max(12, sides * 2 // 3), caps=False)
        for i in range(3):
            a = 2 * math.pi * i / 3 + .5
            m.box('steel', (.010, .010, .016), (.0480 * math.cos(a), .0480 * math.sin(a), .252), rot(z=math.degrees(a)), bevel=.0015)


@pickup
def canister(m):
    can(m, sides=28)
    mark(m, 'paint_red', .062, (0, -.0586, .125), None, .0032)
    m.box('glow_red', (.026, .004, .006), (0, -.0615, .226), bevel=.001)
    m.ring('steel', .0150, .0022, (.0, -.030, .272), rot(x=62), sides=16, seg=5)
    return views(m, (.32, -.62, .36), (0, 0, .132))


@pickup
def canister_crate(m):
    # Four abreast in a charcoal tray with a carrying bar.
    W, D = .58, .165
    carve(m, 'steel_dark', s_box((W, D, .092), (0, 0, .054)), [s_cyl(.0655, .2, ((i - 1.5) * .136, 0, .118), sides=16) for i in range(4)], bevel=.005)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box('rubber', (.05, .036, .014), (x * (W / 2 - .04), y * (D / 2 - .024), .007), bevel=.003, wear=0)
        o = rounded([(-D / 2, .02), (D / 2, .02), (D / 2, .175), (D / 2 - .035, .235), (-D / 2 + .035, .235), (-D / 2, .175)], .020, 3)
        carve(m, 'steel_dark', s_prism(o, .020, (x * (W / 2 + .004) + .010, 0, 0), rot(z=90)), [s_prism(rounded([(-.040, .168), (.040, .168), (.034, .205), (-.034, .205)], .010, 2), .06, (x * (W / 2) + .030, 0, 0), rot(z=90))], bevel=.004)
        mark(m, 'paint_red', .080, (x * (W / 2 + .0140), 0, .096), rot(z=90 * x), .002)
        m.cyl('paint_red', .0095, .076, (x * (W / 2 + .004), 0, .215), ALONG, sides=12, bevel=.002)
    m.box('hazard', (W - .050, .002, .036), (0, -D / 2 - .0008, .054), bevel=0)
    for x in (-1, 1):
        for z in (-1, 1):
            screw(m, 'steel', (x * (W / 2 - .013), -D / 2, .054 + z * .026), (0, -1, 0), .006, .003)
    for i in range(4):
        can(m, (i - 1.5) * .136, 0, .018, sides=14)
    m.tube('steel', [(-W / 2, -.0, .205), (-W / 2 + .03, -.074, .205), (W / 2 - .03, -.074, .205), (W / 2, 0, .205)], .0050, sides=8, smooth_path=False)
    return views(m, (.55, -1.20, .62), (0, 0, .14))


def cell(m, x=0, y=0, h=.24, r=.052, sides=24):
    """A toner cell: a glowing tube between charcoal caps, in a cage of four bars."""
    m.lathe('steel_dark', [(r * .92, 0), (r * 1.10, .004), (r * 1.10, .030), (r * .98, .038), (r * .98, .044)], (x, y, 0), sides=sides)
    m.lathe('glow_cyan', [(r * .86, .040), (r * .86, h - .046)], (x, y, 0), sides=sides, caps=False)
    m.lathe('steel_dark', [(r * .98, h - .050), (r * .98, h - .044), (r * 1.10, h - .036), (r * 1.10, h - .014), (r * .86, h - .006), (r * .52, h - .005)], (x, y, 0), sides=sides, caps=False)
    m.lathe('gunmetal', [(r * .56, h - .006), (r * .56, h + .010), (r * .46, h + .015), (0, h + .015)], (x, y, 0), sides=sides * 2 // 3, caps=False)
    for z in (h * .5,):
        m.lathe('steel_dark', [(r * .87, z - .007), (r * .97, z - .006), (r * .97, z + .006), (r * .87, z + .007)], (x, y, 0), sides=sides, caps=False)


@pickup
def toner_cell(m):
    h, r = .240, .052
    cell(m, sides=28)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        m.cyl('steel', .0045, h - .070, (r * .99 * math.cos(a), r * .99 * math.sin(a), h / 2 - .002), sides=8, bevel=0)
    for i in range(12):
        a = 2 * math.pi * i / 12
        m.box('gunmetal', (.005, .010, .018), (r * 1.10 * math.cos(a), r * 1.10 * math.sin(a), h - .025), rot(z=math.degrees(a)), bevel=.001)
    m.box('paint_white', (.040, .006, .050), (0, -r * .98, h / 2), bevel=.003)
    mark(m, 'paint_dark', .034, (0, -r * .98 - .003, h / 2), None, .0012)
    return views(m, (.30, -.56, .32), (0, 0, .12))


@pickup
def toner_pack(m):
    # Two tall cells yoked together, with a handle.
    h, r = .320, .062
    for x in (-1, 1):
        cell(m, x * .080, 0, h, r, 24)
        for a in (-60, 60):
            t = math.radians(-90 + a)
            m.cyl('steel', .0050, h - .076, (x * .080 + r * .99 * math.cos(t), r * .99 * math.sin(t), h / 2), sides=8, bevel=0)
    for z in (.024, h - .026):
        m.box('steel_dark', (.100, .074, .040), (0, 0, z), bevel=.006, segs=2)
        for x in (-1, 1):
            screw(m, 'steel', (x * .022, -.037, z), (0, -1, 0), .006, .003)
    m.box('paint_white', (.040, .058, h - .080), (0, 0, h / 2), bevel=.005)
    mark(m, 'paint_red', .034, (0, -.029, h / 2 + .055), None, .0015)
    for i in range(3):
        m.box('glow_cyan', (.020, .003, .010), (0, -.0292, h / 2 + .004 - i * .020), bevel=.001)
    m.tube('gunmetal', [(-.080, 0, h + .006), (-.078, 0, h + .040), (-.050, 0, h + .056), (.050, 0, h + .056), (.078, 0, h + .040), (.080, 0, h + .006)], .0085, sides=10, res=3)
    m.cyl('rubber', .0130, .086, (0, 0, h + .057), SIDE, sides=14, bevel=.003, wear=0)
    return views(m, (.44, -.90, .50), (0, 0, .19))


# ---- health
@pickup
def bandage(m):
    # A foil packet, crimped at both ends, propped against a roll of gauze.
    W, H = .150, .200
    n, k = 12, 16
    vs, fs = [], []
    for s in (-1, 1):
        for j in range(k + 1):
            v = j / k
            for i in range(n + 1):
                u = i / n
                e = min(max((v - .11) / .16, 0), 1) * min(max((.89 - v) / .16, 0), 1) * min(u / .16, 1) * min((1 - u) / .16, 1)
                puff = .030 * math.sin(math.pi / 2 * min(e, 1)) + .0012
                crimp = .0016 * math.sin(u * 60) * (v < .11 or v > .89)
                pinch = 1 - .035 * (math.sin(math.pi * v) ** 2)
                wr = .0022 * math.sin(u * 23 + v * 5) * math.sin(v * 17) * e
                vs.append(((u - .5) * W * pinch, s * (puff + wr) + crimp, v * H))
    w = n + 1
    o = w * (k + 1)
    for j in range(k):
        for i in range(n):
            p = j * w + i
            fs += [(p, p + 1, p + w + 1, p + w), (o + p, o + p + w, o + p + w + 1, o + p + 1)]
    for j in range(k):
        p, q = j * w, j * w + n
        fs += [(o + p, p, p + w, o + p + w), (q, o + q, o + q + w, q + w)]
    for i in range(n):
        p, q = i, k * w + i
        fs += [(p, o + p, o + p + 1, p + 1), (q, q + 1, o + q + 1, o + q)]
    with m.at((-.012, -.022, .0035), rot(x=-13)):
        m.add('paint_white', vs, fs, smooth=True, wear=0, sharp=60)
        mark(m, 'paint_red', .096, (0, -.0290, H * .51), None, .0060)
        for z in (.0125, H - .0125):
            for i in range(3):
                m.box('paint_red', (W * .96, .0084, .0020), (0, 0, z + (i - 1) * .006), bevel=0)
    # The roll, on its side, tail out.
    c, R = (.045, .064, .046), .046
    m.cyl('cloth_white', R, .085, c, SIDE, sides=28, bevel=.004, wear=0)
    for x in (-1, 1):
        for q in (.36, .58, .80):
            m.ring('cloth_grey', R * q, .0010, (c[0] + x * .0425, c[1], c[2]), SIDE, sides=20, seg=4)
        m.cyl('void', .009, .001, (c[0] + x * .0428, c[1], c[2]), SIDE, sides=12, bevel=0)
    slab(m, 'cloth_white', strap(arc(c[1], c[2], R + .001, 60, -80, 8) + [(c[1] + .050, .0016), (c[1] + .085, .0014)], .0024), .083, c[0], bevel=0, wear=0)
    m.box('paint_red', (.010, .0010, .030), (c[0], c[1] - R - .0002, c[2]), bevel=0)
    return views(m, (.24, -.52, .30), (0, .01, .095))


@pickup
def medical_case(m):
    # White hard case on its long side, charcoal frame, red handle and a big red mark.
    W, D, H = .40, .150, .285
    o = rounded(cham(W, H, .030, .030), .012, 2)
    for y0, y1 in ((-D / 2, -.006), (.006, D / 2)):
        m.prism('paint_white', o, y1 - y0, (0, y0, H / 2 + .012), bevel=.008, segs=2)
    m.prism('steel_dark', [(x * 1.022, z * 1.03) for x, z in o], .016, (0, -.008, H / 2 + .012), bevel=.002)
    for x in (-1, 1):
        for y in (-1, 1):
            m.box('rubber', (.050, .050, .014), (x * .130, y * .044, .007), bevel=.003, wear=0)
        # Latches, and ribs pressed in the shell.
        m.box('steel', (.036, .034, .050), (x * .118, -.004, H + .000), bevel=.004)
        m.box('paint_red', (.026, .040, .014), (x * .118, -.004, H + .016), bevel=.003)
        m.prism('steel_dark', [(x * .178 - .013, -.090), (x * .178 + .013, -.090), (x * .178 + .013, .090), (x * .178 - .013, .090)], .006, (0, -D / 2 - .004, H / 2 + .012), bevel=.002)
        for z in (-.075, .075):
            screw(m, 'steel', (x * .178, -D / 2 - .004, H / 2 + .012 + z), (0, -1, 0), .006, .003)
        m.box('steel_dark', (.024, .030, .034), (x * .062, 0, H + .020), bevel=.004)
    m.tube('steel_dark', [(-.062, 0, H + .020), (-.062, 0, H + .046), (-.048, 0, H + .060), (.048, 0, H + .060), (.062, 0, H + .046), (.062, 0, H + .020)], .0095, sides=10, res=3)
    m.cyl('paint_red', .0155, .080, (0, 0, H + .061), SIDE, sides=14, bevel=.004)
    m.box('paper', (.176, .003, .176), (0, -D / 2 - .0004, H / 2 + .012), bevel=0)
    mark(m, 'paint_red', .156, (0, -D / 2 - .0018, H / 2 + .012), None, .005)
    m.box('glow_red', (.050, .004, .007), (0, -D / 2 - .001, .034), bevel=.001)
    mark(m, 'paint_red', .150, (0, D / 2 - .0002, H / 2 + .012), rot(z=180), .004)
    return views(m, (.50, -1.00, .58), (0, 0, .17))


@pickup
def goodwill_token(m):
    # A red enamel coin, 12 cm, on edge.
    R = .060
    with m.at((0, 0, R)):
        m.cyl('paint_red', R * .86, .0136, (0, 0, 0), ALONG, sides=40, bevel=0)
        m.lathe('paint_red', [(R * .82, -.0068), (R * .84, -.0092), (R * .94, -.0098), (R * .975, -.0062)], (0, 0, 0), ALONG, sides=40, caps=False)
        m.lathe('paint_red', [(R * .975, .0062), (R * .94, .0098), (R * .84, .0092), (R * .82, .0068)], (0, 0, 0), ALONG, sides=40, caps=False)
        n = 80
        o = [(R * (1 if i % 2 else .982) * math.cos(2 * math.pi * i / n), R * (1 if i % 2 else .982) * math.sin(2 * math.pi * i / n)) for i in range(n)]
        m.prism('brass', o, .0126, (0, -.0063, 0), bevel=0)
        for s in (0, 180):
            with m.at((0, 0, 0), rot(z=s)):
                m.lathe('brass', [(R * .78, .0068), (R * .775, .0080), (R * .74, .0080), (R * .735, .0068)], (0, 0, 0), rot(x=90), sides=36, caps=False)
                mark(m, 'paint_white', R * 1.12, (0, -.0067, 0), None, .0026)
    return views(m, (.13, -.27, .13), (0, 0, .060))


# ---- armour
@pickup
def vest(m):
    # Loss-control vest on a short stand: charcoal carrier, white plates up the front and back.
    m.lathe('steel_dark', [(.120, 0), (.124, .004), (.124, .012), (.060, .022), (.018, .026)], sides=24)
    m.cyl('steel', .012, .54, (0, .004, .285), sides=12, bevel=0)
    m.box('steel_dark', (.300, .034, .024), (0, .004, .548), bevel=.008, segs=2)
    rx, ry, z0 = .178, .112, .110
    body = [(z0, 84, rx * .96, ry), (z0 + .12, 82, rx * .97, ry * 1.02), (z0 + .225, 78, rx, ry * 1.06), (z0 + .28, 58, rx, ry * 1.04), (z0 + .36, 46, rx, ry * .98), (z0 + .415, 43, rx, ry * .84)]
    for b in (0, 180):
        bent(m, 'cloth_black', [(z, b - a, b + a, p, q) for z, a, p, q in body], .020, n=10, bevel=.006, wear=0)
    for x in (-1, 1):
        # Shoulder pads, side straps, buckles.
        slab(m, 'cloth_black', strap([(-ry * .92, .505), (-.075, .562), (-.030, .592), (.030, .592), (.075, .562), (ry * .92, .505)], .024), .066, x * .092, bevel=.005, wear=0)
        slab(m, 'paint_white', strap([(-.082, .566), (-.034, .604), (.034, .604), (.082, .566)], .012), .054, x * .094, bevel=.004)
        for z in (.150, .215, .280):
            bent(m, 'rubber', [(z - .013, x * 90 - 24, x * 90 + 24, rx + .010, ry + .012), (z + .013, x * 90 - 24, x * 90 + 24, rx + .010, ry + .012)], .010, n=5, bevel=.002, wear=0)
            m.box('steel', (.010, .030, .032), (x * (rx + .023), 0, z), bevel=.002)
        # Pouches at the hip.
        with m.at((x * .118, -.106, .150), rot(z=x * 34)):
            m.box('cloth_black', (.060, .032, .066), (0, 0, 0), bevel=.008, segs=2, wear=0)
            m.box('paint_red', (.062, .036, .016), (0, 0, .026), bevel=.003)
    for b in (0, 180):
        for i, (z, h, a) in enumerate(((.130, .092, 40), (.232, .092, 43), (.334, .118, 42))):
            top = a - (8 if i == 2 else 0)
            bent(m, 'paint_white', [(z, b - a + 3, b + a - 3, rx + .020, ry + .023), (z + .012, b - a, b + a, rx + .020, ry + .025), (z + h * .7, b - a, b + a, rx + .020, ry + .025), (z + h, b - top + 3, b + top - 3, rx + .020, ry + .021)], .020, n=6, bevel=.006)
    mark(m, 'paint_red', .076, (0, -.1562, .392), None, .006)
    m.box('glow_red', (.060, .010, .008), (0, -.1540, .246), bevel=.002)
    return views(m, (.60, -1.25, .70), (0, 0, .32))


@pickup
def cat_suit(m):
    # Catastrophe suit: a brass diving helmet on a charcoal barrel of a torso, plated and strapped.
    loft(m, 'cloth_black', [(0, .180, .135, 0), (.012, .200, .150, 0), (.10, .212, .160, 0), (.24, .236, .178, 0), (.36, .246, .184, 0), (.44, .226, .170, 0), (.49, .170, .150, 0), (.52, .150, .145, 0)], 20, wear=0)
    for z in (.034, .084):
        loft(m, 'rubber', [(z - .021, .204, .152, 0), (z - .010, .221, .169, 0), (z + .010, .223, .171, 0), (z + .021, .206, .156, 0)], 18, wear=0)
    # Breast, belly and back plates.
    for b in (0, 180):
        bent(m, 'steel_dark', [(.150, b - 46, b + 46, .220, .166), (.166, b - 50, b + 50, .226, .170), (.262, b - 52, b + 52, .240, .182), (.274, b - 48, b + 48, .240, .182)], .018, n=6, bevel=.005)
        bent(m, 'steel_dark', [(.290, b - 48, b + 48, .244, .184), (.304, b - 54, b + 54, .246, .186), (.400, b - 50, b + 50, .240, .182), (.450, b - 36, b + 36, .218, .168)], .022, n=6, bevel=.006)
        bent(m, 'hazard', [(.312, b - 44, b + 44, .2465, .1865), (.342, b - 44, b + 44, .2475, .1875)], .0226, n=6, bevel=0)
    mark(m, 'brass', .074, (0, -.2040, .388), None, .006)
    for x in (-1, 1):
        # Shoulder: a brass-bound ball joint and a cuff where the arm comes off.
        with m.at((x * .236, 0, .408), rot(y=x * 62)):
            m.lathe('steel_dark', [(.106, -.030), (.114, -.022), (.110, .012), (.088, .040), (.050, .056), (0, .060)], sides=16, caps=False)
            m.lathe('brass', [(.112, -.028), (.119, -.026), (.119, -.012), (.112, -.010)], sides=16, caps=False)
            m.lathe('brass', [(.030, .054), (.028, .064), (0, .067)], sides=8, caps=False)
        with m.at((x * .262, 0, .335), rot(y=x * 14)):
            m.lathe('rubber', [(.064, -.062), (.076, -.056), (.076, -.044), (.068, -.040), (.080, -.028), (.080, -.014), (.070, -.010), (.084, .004), (.084, .030)], sides=14, wear=0)
            m.lathe('brass', [(.060, -.078), (.074, -.076), (.074, -.062), (.060, -.060)], sides=14, caps=False)
            m.cyl('void', .060, .002, (0, 0, -.070), sides=16, bevel=0)
        slab(m, 'leather', strap([(-.196, .285), (-.188, .400), (-.140, .474), (-.060, .506)], .010), .036, x * .105, bevel=0, wear=0)
        m.box('brass', (.046, .010, .030), (x * .105, -.206, .300), bevel=.003)
        m.tube('rubber', [(x * .085, -.120, .610), (x * .135, -.175, .570), (x * .160, -.205, .480), (x * .165, -.200, .400), (x * .150, -.196, .350)], .0120, sides=7, res=2, wear=0)
        m.lathe('brass', [(.018, 0), (.018, .014), (.012, .018)], (x * .150, -.190, .342), sides=10)
    # Collar.
    m.lathe('brass', [(.140, .498), (.168, .502), (.174, .510), (.174, .528), (.166, .536), (.140, .538)], sides=24, caps=False)
    for i in range(8):
        a = 2 * math.pi * (i + .5) / 8
        m.lathe('steel', [(.009, 0), (.009, .007), (.006, .010)], (.158 * math.cos(a), .158 * math.sin(a), .535), sides=6, smooth=False)
    # Helmet.
    c = .655
    m.lathe('brass', [(.132, .536), (.140, .560), (.151, .610), (.153, .655), (.146, .705), (.124, .750), (.086, .784), (.040, .802), (0, .806)], sides=22, caps=False)
    slab(m, 'steel_dark', strap(arc(0, .655, .1535, 38, 142, 6), .014), .018, 0, bevel=0)
    with m.at((0, -.128, c)):
        m.lathe('steel_dark', [(.096, 0), (.096, .030), (.088, .042), (.074, .042), (.070, .030), (.070, .010)], (0, 0, 0), rot(x=90), sides=22, caps=False)
        m.lathe('glow_amber', [(.0715, .020), (.050, .027), (0, .030)], (0, 0, 0), rot(x=90), sides=22, caps=False)
        for x in (-.030, 0, .030):
            m.cyl('steel', .0045, 2 * math.sqrt(.078 ** 2 - x * x), (x, -.0420, 0), sides=6, bevel=0)
        for i in range(6):
            a = math.pi * i / 3
            m.lathe('brass', [(.008, 0), (.008, .006), (.005, .009)], (.090 * math.cos(a), -.034, .090 * math.sin(a)), rot(x=90), sides=6, smooth=False)
    for x in (-1, 1):
        with m.at((x * .140, -.010, c), rot(y=x * 90)):
            m.lathe('steel_dark', [(.050, 0), (.050, .018), (.042, .026), (.030, .026)], sides=14, caps=False)
            m.lathe('glow_amber', [(.031, .020), (0, .023)], sides=12, caps=False)
    return views(m, (.80, -1.70, 1.05), (0, 0, .40))


# ---- the odd ones
@pickup
def emergency_reserve(m):
    # Glass between brass crowns, a folded-paper heart alight inside. It comes to a point below, as if it hung there.
    r = .074
    m.lathe('brass', [(0, 0), (.006, .004), (.010, .018), (.022, .030), (.030, .036), (.030, .042), (.052, .052), (r + .010, .062), (r + .014, .068), (r + .014, .082), (r + .006, .088), (.0, .089)], sides=28, caps=False)
    m.lathe('paint_red', [(r + .0142, .070), (r + .0165, .072), (r + .0165, .078), (r + .0142, .080)], sides=28, caps=False)
    m.lathe('glass', [(r, .086), (r, .296)], sides=28, caps=False, wear=0)
    m.lathe('brass', [(0, .293), (r + .006, .294), (r + .014, .300), (r + .014, .314), (r + .006, .322), (.050, .334), (.034, .348), (.020, .352), (.020, .362), (.012, .372), (0, .374)], sides=28, caps=False)
    m.lathe('paint_red', [(r + .0142, .302), (r + .0165, .304), (r + .0165, .310), (r + .0142, .312)], sides=28, caps=False)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        x, y = (r + .006) * math.cos(a), (r + .006) * math.sin(a)
        m.cyl('brass', .0048, .216, (x, y, .191), sides=8, bevel=0)
        for z in (.092, .290):
            m.ball('brass', .0095, (x, y, z), seg=8, rings=6)
    m.lathe('paint_white', [(r + .0065, .321), (.0640, .3295), (.0530, .3335)], sides=28, caps=False)
    m.lathe('paint_white', [(.0540, .0525), (r + .0080, .0600), (r + .0110, .0635)], sides=28, caps=False)
    m.ring('brass', .019, .0035, (0, 0, .386), rot(x=90), sides=18, seg=6)
    # The heart: creased paper, lit from within, with a white leaf folded round it.
    c = V((0, 0, .190))
    front = [(0, -.056), (.030, -.026), (.050, .008), (.044, .036), (.022, .044), (0, .024)]
    ring = front + [(-x, z) for x, z in front[4:0:-1]]
    with m.part('heart', pivot=tuple(c)):
        vs = [(0, -.032, .004), (.022, -.028, .012), (-.022, -.028, .012), (0, .032, .004), (.022, .028, .012), (-.022, .028, .012)] + [(x, 0, z) for x, z in ring]
        n, fs = len(ring), []
        hub = lambda i, o: o + (0 if ring[i][0] == 0 else 1 if ring[i][0] > 0 else 2)
        for i in range(n):
            j = (i + 1) % n
            for o in (0, 3):
                a, b = hub(i, o), hub(j, o)
                quad = [6 + i, 6 + j] + ([b] if b == a else [b, a])
                fs.append(tuple(quad) if o == 0 else tuple(reversed(quad)))
        m.add('glow_red', [tuple(V(v) + c) for v in vs], fs, smooth=False)
        for s in (-1, 1):
            for y in (-1, 1):
                w = [V((s * .004, y * .035, -.046)), V((s * .040, y * .022, -.010)), V((s * .030, y * .031, .004)), V((s * .003, y * .036, -.022))]
                w += [v + V((0, y * .0012, 0)) for v in w]
                f = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
                f = f if s * y > 0 else [tuple(reversed(q)) for q in f]
                m.add('paper', [tuple(v + c) for v in w], f, wear=0)
    # Loose leaves turning round it.
    with m.part('leaves', pivot=tuple(c)):
        for i in range(7):
            a = 2 * math.pi * i / 7
            m.sheet('paper', .026, .034, (.056 * math.cos(a), .056 * math.sin(a), .118 + .024 * ((i * 3) % 7)), rot(x=70 + 11 * (i % 3), y=9 * (i % 4), z=math.degrees(a) + 90), curl=.004, thick=.0006, res=(2, 3))
    return views(m, (.34, -.76, .40), (0, 0, .195))


def card(m, outline, face, glow, size, z0):
    """A credential: dark frame, a face lit from behind, a brighter edge, and the mark; the same on both sides.
    outline: about its middle."""
    c = (0, 0, .110)
    m.prism('steel_dark', outline, .016, (0, -.008, c[2]), bevel=.0028, segs=2)
    for s in (0, 180):
        f = lambda k: [(x * k, z * k) for x, z in outline] if s == 0 else [(-x * k, z * k) for x, z in reversed(outline)]
        with m.at(c, rot(z=s)):
            m.prism(glow, f(.915), .003, (0, -.0095, 0), bevel=0)
            m.prism('steel_dark', f(.850), .003, (0, -.0102, 0), bevel=0)
            m.prism(glow, f(.825), .003, (0, -.0112, 0), bevel=0, emit=.30)
            mark(m, 'paint_dark', size, (0, -.0110, z0), None, .0030)
    # Clip and lanyard.
    m.box('steel', (.036, .008, .010), (0, 0, .2215), bevel=.002)
    m.ring('steel', .0085, .0020, (0, 0, .2320), rot(x=90), sides=14, seg=6)
    m.box('steel', (.013, .009, .024), (0, 0, .2510), bevel=.003)
    m.box(face, (.017, .010, .007), (0, 0, .2650), bevel=.002)
    tape(m, 'cloth_white', [(.001, .001, .264), (.030, .004, .300), (.052, .012, .345), (.040, .022, .388), (0, .026, .404), (-.040, .022, .388), (-.052, .012, .345), (-.030, .004, .300), (-.001, .001, .264)], .013)


@pickup
def card_red(m):
    # A tall pass with a cut corner.
    w, h = .078, .110
    card(m, rounded([(-w, -h), (w - .040, -h), (w, -h + .040), (w, h), (-w, h)], .008, 2), 'paint_red', 'glow_red', .124, .008)
    return views(m, (.26, -.72, .32), (0, 0, .20), ground=False)


@pickup
def card_cyan(m):
    # Eight sides.
    R = .110 / math.cos(math.pi / 8)
    card(m, [(R * math.cos(math.pi / 8 + math.pi / 4 * i), R * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)], 'paint_blue', 'glow_cyan', .132, .002)
    return views(m, (.26, -.72, .32), (0, 0, .20), ground=False)


@pickup
def card_yellow(m):
    # A round seal with a notched rim.
    o = []
    for i in range(8):
        a = 45 * i + 22.5
        o += [(.110 * math.cos(math.radians(a + d)), .110 * math.sin(math.radians(a + d))) for d in (-18.5, -7, 7, 18.5)]
        o += [(.102 * math.cos(math.radians(a + d)), .102 * math.sin(math.radians(a + d))) for d in (20.5, 24.5)]
    card(m, o, 'paint_yellow', 'glow_amber', .126, .002)
    return views(m, (.26, -.72, .32), (0, 0, .20), ground=False)


@pickup
def binder(m):
    # A crown of bulldog clips, red and white by turns, on a brass hoop.
    with m.at((0, 0, 0), None, (1.3, 1.3, 1.3)):
        R = .092
        m.lathe('brass', [(R - .010, .010), (R + .010, .008), (R + .012, .012), (R + .012, .028), (R + .008, .032), (R - .010, .032), (R - .010, .010)], sides=36, caps=False)
        m.lathe('glow_white', [(R - .0105, .014), (R - .0125, .016), (R - .0125, .026), (R - .0105, .028)], sides=36, caps=False)
        for i in range(6):
            with m.at((0, 0, 0), rot(z=60 * i)), m.at((0, -R - .004, 0)):
                mat = 'car_red' if i % 2 else 'paint_white'
                w, h, b = .076, .066, .021
                # Spine and two sprung jaws, seen from the end as a triangle.
                t = math.degrees(math.atan2(b - .003, h))
                m.box(mat, (w, b * 2 + .003, .004), (0, 0, .002), bevel=.0014)
                for s in (-1, 1):
                    m.box(mat, (w, .0032, h * 1.03), (0, s * (b + .003) / 2, h / 2 + .001), rot(x=s * t), bevel=.0012)
                    m.cyl(mat, .0042, w, (0, s * .0038, h + .001), SIDE, sides=10, bevel=.0008)
                    y0, z0 = s * .0060, h + .002
                    pts = [(-.024, y0, z0 - .010), (-.025, y0 + s * .003, z0 + .012), (-.012, y0 + s * .010, z0 + .044), (-.011, y0 + s * .013, z0 + .062), (0, y0 + s * .015, z0 + .070), (.011, y0 + s * .013, z0 + .062), (.012, y0 + s * .010, z0 + .044), (.025, y0 + s * .003, z0 + .012), (.024, y0, z0 - .010)]
                    m.tube('chrome', pts, .0024, sides=5, res=2)
                if i % 2 == 0:
                    with m.at((0, -(b + .003) / 2 - .0018, h / 2 + .001), rot(x=-t)):
                        mark(m, 'paint_red', .036, (0, 0, 0), None, .0014)
    return views(m, (.36, -.70, .44), (0, 0, .08))


@pickup
def rapid_authority(m):
    # A steam governor: three red weights thrown out from a brass spindle, over a charcoal foot.
    m.lathe('steel_dark', [(.090, 0), (.096, .005), (.096, .020), (.086, .026), (.074, .030), (.070, .058), (.060, .066)], sides=8, smooth=False)
    m.lathe('brass', [(.0755, .029), (.0785, .031), (.0785, .036), (.0745, .038)], sides=8, smooth=False, caps=False)
    m.lathe('brass', [(.050, .064), (.050, .070), (.030, .078), (.018, .084), (.016, .096)], sides=20, caps=False)
    with m.at((0, 0, .016), rot(z=22.5)):
        for i in range(8):
            a = math.radians(45 * i)
            screw(m, 'steel', (.0885 * math.cos(a), .0885 * math.sin(a), .0), (math.cos(a), math.sin(a), 0), .005, .003)
    with m.part('governor', pivot=(0, 0, .09)):
        m.cyl('chrome', .0070, .230, (0, 0, .195), sides=12, bevel=0)
        m.lathe('brass', [(.012, .098), (.026, .100), (.030, .106), (.030, .116), (.020, .122), (.016, .138), (.024, .142), (.024, .150), (.012, .152)], sides=20, caps=False)
        m.lathe('paint_red', [(.0302, .108), (.0318, .109), (.0318, .113), (.0302, .114)], sides=20, caps=False)
        m.lathe('brass', [(.010, .286), (.022, .288), (.026, .294), (.026, .304), (.018, .312), (.009, .318), (.011, .326), (.007, .336), (0, .338)], sides=20, caps=False)
        for i in range(3):
            with m.at((0, 0, 0), rot(z=120 * i - 90)):
                b = V((.098, 0, .205))
                for a in (V((.020, 0, .299)), V((.020, 0, .146))):
                    for s in (-1, 1):
                        d = b - a
                        m.box('brass', (.0060, .0030, d.length), tuple((a + b) / 2 + V((0, s * .0065, 0))), rot(y=math.degrees(math.atan2(d.x, d.z))), bevel=.0008)
                    m.cyl('steel', .0040, .020, tuple(a), ALONG, sides=8, bevel=.0005)
                m.ball('car_red', .0325, tuple(b + V((.012, 0, 0))), seg=20, rings=12)
                m.lathe('brass', [(.0326, -.0045), (.0342, -.003), (.0342, .003), (.0326, .0045)], tuple(b + V((.012, 0, 0))), sides=20, caps=False)
                m.cyl('brass', .0075, .024, tuple(b + V((-.004, 0, 0))), ALONG, sides=10, bevel=.001)
    # A coil spring round the spindle, and a dial on the foot.
    m.lathe('brass', [(.0165, 0), (.0190, .001), (.0190, .006), (.0165, .007)], (0, -.0670, .0475), rot(x=90), sides=18, caps=False)
    m.cyl('glow_amber', .0160, .003, (0, -.0690, .0475), ALONG, sides=16, bevel=0)
    m.box('void', (.0022, .002, .014), (.003, -.0712, .0500), rot(y=30), bevel=0)
    return views(m, (.34, -.66, .40), (0, 0, .165))


@pickup
def floor_plan(m):
    # A blueprint half unrolled, standing on its lower roll.
    W, r = .230, .021
    with m.at((0, 0, r + .0046), rot(x=-14)):
        L = .285
        for z, y, q in ((0, .0, 1), (L, .0, -1)):
            m.cyl('paper', r, W, (0, y + r * .55, z), SIDE, sides=20, bevel=.001)
            for x in (-1, 1):
                m.lathe('paint_dark', [(r * .62, 0), (r * 1.10, .001), (r * 1.10, .016), (r * .90, .021), (r * .30, .023), (0, .023)], (x * (W / 2 - .004), y + r * .55, z), rot(y=90 * x), sides=16)
                m.lathe('paint_red', [(r * 1.005, 0), (r * 1.07, .001), (r * 1.07, .007), (r * 1.005, .008)], (x * (W / 2 - .020), y + r * .55, z), rot(y=90 * x), sides=16, caps=False)
        y = -.0082
        m.box('paper', (W - .010, .0016, L), (0, y, L / 2), bevel=0)
        m.box('paint_blue', (W - .034, .0010, L - .064), (0, y - .0008, L / 2), bevel=0)
        # The plan: outer walls, rooms, a stair, and the way out in red.
        ox, oz = -.090, .038
        wall = lambda a, b, c, d, t=.0026: m.box('glow_cyan', (abs(c - a) + t, .0012, abs(d - b) + t), (ox + (a + c) / 2, y - .0016, oz + (b + d) / 2), bevel=0)
        for q in ((0, 0, .180, 0), (0, .208, .180, .208), (0, 0, 0, .208), (.180, 0, .180, .208), (0, .070, .052, .070), (.074, .070, .112, .070), (.112, 0, .112, .052), (.112, .070, .112, .120), (.112, .120, .150, .120),
                  (.060, .070, .060, .110), (.060, .132, .060, .208), (0, .140, .040, .140), (.112, .145, .112, .208), (.112, .165, .180, .165), (.140, .070, .180, .070)):
            wall(*q)
        for i in range(6):
            wall(.124 + i * .009, .014, .124 + i * .009, .034, .0014)
        for i in range(1, 6):
            wall(i * .030, 0, i * .030, .208, .0004)
        for i in range(1, 7):
            wall(0, i * .030, .180, i * .030, .0004)
        m.box('glow_red', (.014, .0014, .014), (ox + .086, y - .0020, oz + .170), rot(y=45), bevel=0)
    # A curl of loose paper at the foot keeps it up.
    m.box('paint_dark', (W * .8, .060, .006), (0, .040, .003), bevel=.002)
    return views(m, (.28, -.66, .40), (0, .03, .16))


if __name__ == '__main__':
    kit.main(P, 'pickups')
