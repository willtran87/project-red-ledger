"""Chapter III, Records Retention.  Blender -b --factory-startup -P art/props_archive.py -- [--shots DIR] [name ...]"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import rot, V, noise
from props_office import (FRONT, BACK, LEFT, RIGHT, solid, loft, sweep, rrect, rect, frame, cushion, quads, lines, studs, keys, mark, ream,
                          pile, form, castor, bar, balled, leaf_on, bundle, mug)

P = {}


def prop(f):
    P[f.__name__] = f
    return f


def carton(m, x, y, z, w, d, h, a=0, mat='cardboard', tag=True, shelved=False):
    """Archive box with a lid, label to -Y. Stands on (x, y, z). shelved leaves out the back and the bottom: 14 triangles."""
    with m.at((x, y, z), rot(z=a)):
        if shelved:
            stood(m, mat, [(0, w, d, 0, h * .78)], top=False)
            stood(m, mat, [(0, w + .016, d + .016, h * .76, h)])
        else:
            m.box(mat, (w, d, h - .012), (0, 0, h / 2), bevel=0)
            m.box(mat, (w + .016, d + .016, h * .24), (0, 0, h * .88), bevel=0)
        if tag:
            quads(m, 'paper', [(0, h * .40, w * .42, h * .30)], (0, -d / 2 - .0015, 0))
            quads(m, 'plastic_dark', [(0, h * .46, w * .32, h * .035), (-w * .04, h * .38, w * .22, h * .03)], (0, -d / 2 - .0025, 0))


def stood(m, mat, items, top=True, loc=(0, 0, 0)):
    """Boxes on a shelf with no backs or bottoms, all in one go: (x, w, d, z0, z1, lean) or without the lean."""
    vs, fs = [], []
    for it in items:
        x, w, d, z0, z1 = it[:5]
        k = it[5] if len(it) > 5 else 0
        a = len(vs)
        for z, o in ((z0, 0), (z1, k)):
            vs += [(x + o - w / 2, -d / 2, z), (x + o + w / 2, -d / 2, z), (x + o + w / 2, d / 2, z), (x + o - w / 2, d / 2, z)]
        fs += [(a, a + 1, a + 5, a + 4), (a + 1, a + 2, a + 6, a + 5), (a + 3, a, a + 4, a + 7)] + ([(a + 4, a + 5, a + 6, a + 7)] if top else [])
    with m.at(loc):
        m.add(mat, vs, fs)


# ---- rolling shelves
SW, SD, SH, ROWS = 3.0, .70, 3.40, 6


def _rolling(m):
    """The shell: 3 m along X, open to both sides, hand wheel on the +X end. It rolls along Y."""
    z0 = .16
    m.box('paint_dark', (SW, SD, .10), (0, 0, .11), bevel=.006)
    m.box('paint_dark', (SW - .1, SD - .1, .05), (0, 0, .045), bevel=0)
    for x in (-1.15, 1.15):
        for y in (-.24, .24):
            m.cyl('paint_dark', .055, .05, (x, y, .056), RIGHT, sides=10, bevel=0, smooth=False)
    pitch = (SH - z0 - .08) / ROWS
    for i in range(1, ROWS):
        m.box('paint_dark', (SW - .06, SD - .02, .022), (0, 0, z0 + i * pitch), bevel=0)
        for y in (-1, 1):
            m.box('steel', (SW - .06, .006, .030), (0, y * (SD / 2 - .008), z0 + i * pitch), bevel=0)
    m.box('paint_dark', (SW - .06, .012, SH - .3), (0, 0, SH / 2 + .05), bevel=0)
    m.box('paint_dark', (SW, SD, .05), (0, 0, SH - .025), bevel=.006)
    for x in (-.5, .5):
        m.box('paint_dark', (.03, SD - .03, SH - .25), (x, 0, SH / 2 + .05), bevel=0)
    for s in (-1, 1):
        X = s * (SW / 2 - .015)
        m.box('paint_grey', (.03, SD, SH - .06), (X, 0, SH / 2 + .03), bevel=.006)
        with m.at((s * SW / 2, 0, 0), rot(z=90 * s)):
            frame(m, 'steel', SD - .02, SH - .12, .035, .012, (0, 0, SH / 2 + .03), bevel=0)
            m.box('steel', (SD - .09, .008, .05), (0, -.004, 1.02 + .72), bevel=0)
            # Card in a holder, and the red index tab.
            m.box('steel', (.30, .010, .22), (0, -.005, 2.02), bevel=.003)
            m.box('paper', (.26, .004, .18), (0, -.0105, 2.02), bevel=0)
            m.text('plastic_red', '14(B)', .055, (0, -.0130, 2.055), depth=0)
            quads(m, 'plastic_dark', [(0, 1.985, .20, .010), (-.02, 1.962, .16, .010)], (0, -.0130, 0))
    # Three-spoke wheel.
    c = V((SW / 2 + .012, 0, 1.12))
    m.cyl('paint_dark', .085, .03, c, RIGHT, sides=16, bevel=.004)
    m.cyl('steel', .028, .11, c + V((.055, 0, 0)), RIGHT, sides=10, bevel=0)
    with m.at(c + V((.10, 0, 0)), RIGHT):
        m.ring('steel', .19, .014, sides=20, seg=6)
        m.cyl('plastic_red', .042, .04, sides=14, bevel=.006)
        for i in range(3):
            with m.at((0, 0, 0), rot(z=i * 120 + 90)):
                m.box('steel', (.16, .024, .014), (.11, 0, 0), bevel=0)
                m.ball('plastic_dark', .026, (.19, 0, .035), seg=8, rings=5)
    return z0, pitch


def _fill(m, z0, pitch, boxes=.56, binders=.38):
    R = m.rng
    for i in range(ROWS):
        z = z0 + i * pitch + (.012 if i else 0)
        for s in (-1, 1):
            with m.at((0, 0, z), rot(z=0 if s < 0 else 180)):
                x = -SW / 2 + .06
                while x < SW / 2 - .30:
                    if abs(x + .5) < .02 or abs(x - .5) < .02:
                        x += .03
                    edge = min([e for e in (-.515, .485, SW / 2 - .04) if e > x + .05])
                    q = R.random()
                    if q < boxes:
                        w = R.choice((.31, .36, .40))
                        if x + w > edge:
                            x = edge + .035
                            continue
                        h = pitch * R.choice((.62, .62, .70, .78))
                        carton(m, x + w / 2, -SD / 2 + .175 - R.uniform(-.012, .03), 0, w - .012, .30, h, R.uniform(-2, 2), tag=R.random() < .85, shelved=True)
                        if h < pitch * .65 and R.random() < .35:
                            ream(m, .22, .27, R.uniform(.03, .08), (x + w / 2, -SD / 2 + .18, h + .004), rot(z=R.uniform(-9, 9)), side='paper')
                        x += w + .008
                    elif q < boxes + binders:
                        n = R.randint(4, 7)
                        w = n * .062
                        if x + w > edge:
                            x = edge + .035
                            continue
                        col = R.choice(('plastic_red', 'plastic_dark', 'plastic_dark'))
                        hh, tip = pitch * .68, R.uniform(.03, .05) if R.random() < .5 else 0
                        stood(m, col, [(x + .031 + k * .062, .056, .27, 0, hh, tip if k == n - 1 else 0) for k in range(n)], loc=(0, -SD / 2 + .155, 0))
                        quads(m, 'paper', [(x + .031 + k * .062, pitch * .44, .036, .09) for k in range(n - 1)], (0, -SD / 2 + .0185, 0))
                        x += w + .02
                    else:
                        x += R.uniform(.12, .5)


@prop
def archive_shelf(m):
    _fill(m, *_rolling(m))
    return {'views': [{'eye': (3.4, -4.6, 2.5), 'aim': (.1, 0, 1.65), 'lens': 45}, {'eye': (1.9, -1.6, 1.75), 'aim': (.8, -.2, 1.4), 'lens': 35}]}


@prop
def archive_shelf_empty(m):
    R = m.rng
    z0, pitch = _rolling(m)
    _fill(m, z0, pitch, .07, .05)
    # Dust and what was left behind.
    for i in range(12):
        l = R.randrange(ROWS)
        m.sheet('paper', .21, .297, (R.uniform(-1.3, 1.3), R.choice((-1, 1)) * .20, z0 + l * pitch + .02), rot(z=R.uniform(0, 360)), curl=.02, crumple=.01, res=(2, 3))
    with m.at((-.9, -.17, z0 + 2 * pitch + .16), rot(x=90, y=12)):
        carton(m, 0, 0, -.15, .34, .30, .28, tag=True)
    return {'views': [{'eye': (3.4, -4.6, 2.5), 'aim': (.1, 0, 1.65), 'lens': 45}]}


@prop
def shelf_rail(m):
    """6 m, running along Y, which is the way the shelves roll."""
    m.box('steel_dark', (.15, 6.0, .010), (0, 0, .005), bevel=0)
    for x in (-.028, .028):
        m.box('steel', (.022, 6.0, .022), (x, 0, .015), bevel=.003)
    m.box('void', (.034, 6.0, .003), (0, 0, .0105), bevel=0)
    studs(m, 'steel', [(s * .058, -2.75 + i * .5, .010) for i in range(12) for s in (-1, 1)], .011, .005, rot())
    for y in (-2.985, 2.985):
        m.box('paint_red', (.15, .03, .035), (0, y, .0175), bevel=.004)


# ---- getting about
@prop
def records_ladder(m):
    """Platform steps on wheels: up towards +Y."""
    W, n, rise, run = .66, 8, .27, .175
    top = n * rise
    y0 = -.78
    for s in (-1, 1):
        x = s * W / 2
        bar(m, 'paint_dark', (x, y0, .06), (x, y0 + run * n, top), .035, .075, bevel=.005)
        m.box('paint_dark', (.035, .52, .07), (x, y0 + run * n + .24, top - .03), bevel=.005)
        for a, b in (((x, .98, .10), (x, .98, top - .05)), ((x, .98, .12), (x, y0 + .10, .12)), ((x, .98, .75), (x, .02, .75)), ((x, .98, 1.45), (x, .42, 1.45))):
            m.tube('steel_dark', [a, b], .017, sides=7)
        m.tube('steel', [(x, y0 + .16, .32), (x, y0 + .10, 1.05), (x, y0 + run * n - .05, top + .82), (x, y0 + run * n + .10, top + .92), (x, .95, top + .92), (x, .98, top + .84), (x, .98, top)], .016, sides=8, res=3)
        m.tube('steel', [(x, y0 + run * n + .02, top), (x, y0 + run * n + .02, top + .90)], .013, sides=7)
        m.tube('steel', [(x, y0 + run * n, top + .46), (x, .98, top + .46)], .012, sides=7)
        for y in (y0 + .08, .98):
            castor(m, (x, y, 0), .048, yaw=20 * s + y * 60)
    m.tube('steel', [(-W / 2, .98, top + .46), (W / 2, .98, top + .46)], .012, sides=7)
    m.tube('steel', [(-W / 2, .98, top + .90), (W / 2, .98, top + .90)], .014, sides=7)
    m.tube('steel_dark', [(-W / 2, .98, .75), (W / 2, .98, 1.45)], .012, sides=6)
    m.tube('steel_dark', [(W / 2, .98, .75), (-W / 2, .98, 1.45)], .012, sides=6)
    for i in range(1, n + 1):
        d = .20 if i < n else .60
        y = y0 + run * i + (0 if i < n else .22)
        m.box('steel_dark', (W - .02, d, .025), (0, y, i * rise - .012), bevel=.004)
        m.box('rubber', (W - .07, d - .05, .008), (0, y + .01, i * rise + .003), bevel=0)
        m.box('paint_yellow', (W - .02, .012, .030), (0, y - d / 2, i * rise - .012), bevel=0)
    m.box('plastic_red', (.20, .012, .09), (0, .99 + .012, top + .68), bevel=.002)
    m.tube('plastic_red', [(-.10, y0 - .01, .30), (.10, y0 - .01, .30)], .016, sides=8)
    carton(m, .05, .62, top + .008, .34, .28, .24, 12)
    return {'views': [{'eye': (2.6, -3.2, 2.2), 'aim': (0, .1, 1.45)}]}


@prop
def step_cart(m):
    """Two shelves, a step, and a looped handle at the back."""
    W, D = .72, .50
    for x in (-1, 1):
        for y in (-1, 1):
            castor(m, (x * (W / 2 - .05), y * (D / 2 - .05), 0), .05, yaw=30 * x * y)
            m.box('paint_dark', (.035, .035, .74), (x * (W / 2 - .018), y * (D / 2 - .018), .50), bevel=.004)
    for z in (.17, .84):
        m.box('paint_dark', (W, D, .035), (0, 0, z), bevel=.007)
    for z in (.20, .87):
        for x in (-1, 1):
            m.box('paint_dark', (.012, D - .06, .05), (x * (W / 2 - .006), 0, z + .02), bevel=0)
    m.tube('steel', [(-W / 2 + .03, D / 2 - .02, .80), (-W / 2 + .03, D / 2 + .05, 1.16), (-W / 2 + .12, D / 2 + .08, 1.24), (W / 2 - .12, D / 2 + .08, 1.24), (W / 2 - .03, D / 2 + .05, 1.16), (W / 2 - .03, D / 2 - .02, .80)], .015, sides=8, res=4)
    m.tube('plastic_red', [(-.14, D / 2 + .08, 1.243), (.14, D / 2 + .08, 1.243)], .021, sides=9)
    # The step, folded out in front.
    m.box('paint_dark', (W - .10, .22, .03), (0, -D / 2 - .10, .235), bevel=.006)
    m.box('rubber', (W - .16, .17, .008), (0, -D / 2 - .10, .253), bevel=0)
    m.box('paint_yellow', (W - .10, .010, .032), (0, -D / 2 - .212, .235), bevel=0)
    for x in (-1, 1):
        bar(m, 'steel_dark', (x * .28, -D / 2 - .18, .012), (x * .28, -D / 2 - .16, .225), .03, .018, bevel=0)
    bundle(m, .30, .22, .20, (-.17, .06, .19), rot(z=4), top='paper')
    bundle(m, .28, .21, .15, (.17, .08, .19), rot(z=-7), top='paper')
    bundle(m, .31, .22, .16, (-.12, .02, .86), rot(z=8), top='paper')
    bundle(m, .26, .20, .09, (-.10, .03, 1.022), rot(z=-6), top='paper')
    for i in range(4):
        m.box('plastic_red' if i % 2 else 'plastic_dark', (.05, .24, .28), (.16 + i * .053, .06, 1.0), bevel=.003)
    m.box('steel', (.10, .003, .04), (0, -D / 2 - .001, .84), bevel=0)
    return {'views': [{}]}


@prop
def crate_files(m):
    R = m.rng
    for i, (x, y, z, a) in enumerate(((-.21, .02, 0, 3), (.21, -.02, 0, -4), (-.19, .03, .272, -3), (.20, .01, .272, 5), (-.10, .0, .544, 9))):
        carton(m, x, y, z, .39, .33, .27, a, mat='cardboard' if i != 3 else 'envelope')
    # An open one on the top right, files standing in it.
    with m.at((.27, -.36, 0), rot(z=-19)):
        for x, w, d in ((-.19, .006, .32), (.19, .006, .32)):
            m.box('cardboard', (w, d, .25), (x, 0, .125), bevel=0)
        for y in (-.16, .16):
            m.box('cardboard', (.386, .006, .25), (0, y, .125), bevel=0)
        m.box('cardboard', (.38, .32, .006), (0, 0, .003), bevel=0)
        for i in range(11):
            m.box(('cardboard', 'envelope', 'paper')[i % 3], (.005, .28, .23 + R.uniform(0, .03)), (-.155 + i * .028, R.uniform(-.01, .01), .13), rot(y=R.uniform(-10, 6)), bevel=0)
        quads(m, 'paper', [(0, .13, .16, .08)], (0, -.1645, 0))
    m.box('cardboard', (.40, .34, .06), (-.30, -.40, .03), rot(z=26), bevel=0)
    ream(m, .22, .30, .05, (-.08, .0, .812), rot(z=-12))


# ---- reading
@prop
def microfiche_reader(m):
    """Stands on its own pedestal, 1.55 m."""
    m.box('paint_dark', (.52, .50, .05), (0, .02, .025), bevel=.008)
    m.box('paint_grey', (.36, .34, .66), (0, .05, .38), bevel=.012)
    m.box('paint_grey', (.31, .02, .30), (0, -.125, .50), bevel=.004)
    m.box('steel', (.10, .018, .012), (0, -.142, .60), bevel=.003)
    m.vents('paint_dark', .24, .10, 4, (0, -.121, .20))
    m.box('plastic_grey', (.70, .58, .045), (0, -.02, .73), bevel=.010, segs=2)
    # Head: a hooded box leaning back, on a lit stage.
    with m.at((0, .06, .75)):
        for s in (-1, 1):
            m.prism('plastic', [(-.20, 0), (.20, 0), (.24, .80), (-.06, .80), (-.13, .30), (-.04, .20)], .03, (s * .245 + .015, 0, 0), rot(z=90), bevel=.006)
        m.box('plastic', (.46, .03, .80), (0, .205, .40), rot(x=-3), bevel=.004)
        m.box('plastic', (.52, .34, .03), (0, .08, .805), bevel=.008)
        m.box('plastic_dark', (.46, .20, .03), (0, .10, .21), bevel=0)
        m.box('void', (.46, .01, .56), (0, .16, .50), bevel=0)
        with m.at((0, -.075, .535), rot(x=-8.5)):
            frame(m, 'plastic_dark', .47, .50, .028, .02, (0, .012, 0), lip=.008, bevel=.002)
            m.box('glow_cyan', (.42, .006, .45), (0, .003, 0), bevel=0, emit=.30)
            m.text('plastic_dark', 'LEDGER 1', .022, (-.185, -.0010, .185), depth=0, align='LEFT', font='DejaVuSansMono.woff2')
            R = m.rng
            q = []
            for i in range(17):
                z = .150 - i * .0205
                q += [(-.16, z, .045, .007), (-.045 + R.uniform(-.02, .02), z, R.uniform(.09, .15), .007), (.115, z, .035, .007), (.172, z, .03, .007)]
            quads(m, 'plastic_dark', q, (0, -.0010, 0))
            quads(m, 'plastic_dark', [(0, .168, .39, .002), (.085, 0, .002, .33), (.145, 0, .002, .33)], (0, -.0010, 0))
            quads(m, 'plastic_red', [(0, .150 - 5 * .0205, .39, .016)], (0, -.0006, 0))
        # Fiche carrier under the lens.
        m.box('steel_dark', (.40, .24, .012), (0, -.13, .035), bevel=.002)
        m.box('glow_white', (.10, .08, .004), (.03, -.13, .043), bevel=0, emit=.6)
        m.box('glass', (.36, .20, .004), (0, -.13, .050), bevel=0)
        m.box('plastic_dark', (.148, .105, .0012), (.02, -.135, .0545), rot(z=4), bevel=0)
        m.cyl('steel_dark', .045, .11, (.03, -.02, .15), sides=14, bevel=.006)
        m.tube('steel', [(-.16, -.25, .045), (-.16, -.32, .05)], .008, sides=6)
        m.ball('plastic_dark', .020, (-.16, -.33, .05), seg=10, rings=6)
        for x, c in ((.10, 'plastic_red'), (.17, 'plastic_dark')):
            m.cyl(c, .022, .024, (x, -.305, .008), sides=12, bevel=.004)
    for i in range(3):
        m.box('envelope', (.16, .12, .004), (-.25, -.20, .757 + i * .005), rot(z=-8 + i * 9), bevel=0)
    m.tube('rubber', [(.12, .30, .9), (.14, .36, .6), (.12, .34, .2), (.22, .40, .012), (.45, .42, .012)], .009, sides=6, res=4)
    return {'views': [{}, {'eye': (.25, -1.2, 1.55), 'aim': (0, 0, 1.15)}]}


@prop
def card_catalogue(m):
    """2 m wide, back at y = 0."""
    R = m.rng
    W, D, nx, nz = 2.0, .46, 10, 9
    z0, cw, ch = .40, (W - .10) / nx, .163
    H = z0 + nz * ch + .05
    m.box('walnut', (W, D - .02, H - z0 + .05), (0, -D / 2 + .01, (H + z0) / 2 - .02), bevel=0)
    m.box('walnut', (W + .06, D + .04, .045), (0, -D / 2 - .02, H + .02), bevel=.008, segs=2)
    m.box('walnut', (W + .04, D + .025, .06), (0, -D / 2 - .0125, z0 - .04), bevel=.008)
    for s in (-1, 1):
        m.box('walnut', (.05, D + .01, H - z0), (s * (W / 2 - .025), -D / 2 - .002, (H + z0) / 2), bevel=.004)
        for y in (-.06, -D + .03):
            m.box('walnut', (.07, .07, .36), (s * (W / 2 - .05), y, .18), bevel=.006, taper=(1.25, 1.25))
        m.box('brass', (.074, .074, .03), (s * (W / 2 - .05), -D + .03, .016), bevel=0)
    m.box('walnut', (W - .1, .03, .06), (0, -.06, .20), bevel=0)
    m.box('void', (W - .10, .006, H - z0 - .03), (0, -D + .012, (H + z0) / 2), bevel=0)
    pulls, tags, ink = [], [], []
    opened = {(2, 4): .26, (3, 4): .10, (7, 6): .30, (6, 2): .16, (8, 1): .08}
    for i in range(nx):
        for j in range(nz):
            x, z = -W / 2 + .05 + (i + .5) * cw, z0 + .012 + (j + .5) * ch
            o = opened.get((i, j), R.choice((0, 0, 0, 0, .012)))
            y = -D - o
            m.box('walnut', (cw - .010, .022, ch - .012), (x, y + .008, z), bevel=.003)
            if o > .05:
                for s in (-1, 1):
                    m.box('walnut', (.010, o, ch * .55), (x + s * (cw / 2 - .012), y + o / 2 + .01, z - .02), bevel=0)
                m.box('walnut', (cw - .03, o, .008), (x, y + o / 2 + .01, z - .062), bevel=0)
                ream(m, cw - .04, o - .03, ch * .62, (x, y + o / 2 + .012, z - .058), side='paper_stack', top='paper_stack')
                for k in range(3):
                    m.box('paper', (cw - .045, .002, ch * .70), (x, y + .05 + k * o * .22, z + R.uniform(-.004, .02)), rot(x=R.uniform(-16, 6)), bevel=0)
            m.box('brass', (.080, .005, .040), (x, y - .005, z + .026), bevel=0)
            tags.append((x, z + .026, .064, .026, y))
            m.tube('brass', [(x - .022, y - .003, z - .028), (x - .016, y - .026, z - .034), (x + .016, y - .026, z - .034), (x + .022, y - .003, z - .028)], .0045, sides=4, smooth_path=False, caps=False)
    for x, z, w, h, y in tags:
        quads(m, 'paper', [(x, z, w, h)], (0, y - .0082, 0))
        ink.append((x, z, y))
    for x, z, y in ink:
        quads(m, 'plastic_dark', [(x - .006, z + .004, .036, .004), (x, z - .005, .048, .003)], (0, y - .0088, 0))
    pile(m, .20, .28, .13, (-.55, -.22, H + .043), rot(z=9), step=.04)
    carton(m, .45, -.22, H + .043, .36, .28, .22, -6)
    return {'views': [{'lens': 55}, {'eye': (.3, -1.5, 1.45), 'aim': (-.2, -.4, 1.1), 'lens': 45}]}


@prop
def evidence_cage(m):
    """2 m x 2.6 m partition, standing on its middle line."""
    W, H = 2.0, 2.6
    for s in (-1, 1):
        m.box('paint_dark', (.06, .06, H), (s * (W / 2 - .03), 0, H / 2), bevel=.005)
        m.box('steel_dark', (.12, .16, .012), (s * (W / 2 - .06), 0, .006), bevel=0)
    for z, t in ((H - .03, .06), (.09, .06), (1.05, .045)):
        m.box('paint_dark', (W - .12, .05, t), (0, 0, z), bevel=.004)
    m.box('paint_dark', (.04, .045, H - .15), (0, 0, H / 2 + .03), bevel=.004)
    a, b, X = .12, H - .06, W / 2 - .06
    k = 2.0
    m.add('grate', [(-X, 0, a), (X, 0, a), (X, 0, b), (-X, 0, b)], [(0, 1, 2, 3)], uvs=[[(-X * k, a * k), (X * k, a * k), (X * k, b * k), (-X * k, b * k)]])
    studs(m, 'steel', [(x, -.031, z) for x in (-.97, .97) for z in (.3, .9, 1.5, 2.1)], .011, .008)
    studs(m, 'steel', [(x, .031, z) for x in (-.97, .97) for z in (.3, .9, 1.5, 2.1)], .011, .008, BACK)
    m.box('paint_red', (.44, .006, .24), (-.48, -.03, 1.72), bevel=.002)
    m.text('paint_white', 'EVIDENCE', .046, (-.48, -.0338, 1.765), depth=0, spacing=1.06)
    m.text('paint_white', 'OF NOTHING IN PARTICULAR', .0145, (-.48, -.0338, 1.695), depth=0)
    m.box('paint_red', (.44, .006, .24), (-.48, .03, 1.72), bevel=.002)
    for x, z, a, c in ((.35, 1.35, 6, 'paper'), (.62, .80, -8, 'envelope')):
        with m.at((x, -.014, z), rot(y=a, x=-2)):
            m.box(c, (.15, .002, .21), bevel=0)
            lines(m, .12, .12, 6, (0, -.0018, .02))
            m.tube('plastic_red', [(0, 0, .095), (0, .006, .14)], .003, sides=4)


def bankers_lamp(m, loc, a=0):
    with m.at(loc, rot(z=a)):
        m.lathe('brass', [(.085, 0), (.088, .008), (.080, .018), (.030, .026), (.014, .040), (.011, .06), (.011, .29), (.018, .30), (0, .31)], sides=20, caps=False)
        m.ball('brass', .020, (0, 0, .15), seg=12, rings=6)
        for s in (-1, 1):
            m.tube('brass', [(0, 0, .29), (s * .07, .0, .335), (s * .125, 0, .34)], .006, sides=6, res=3)
        # Shade: half a barrel of green, white inside.
        for mat, R0, inside in (('car_green', .078, False), ('plastic', .075, True)):
            G = []
            for i in range(9):
                t = math.radians(-18 + 216 * i / 8)
                G.append([(x, -math.cos(t) * R0 * (1 if abs(x) < .15 else .82), .335 + math.sin(t) * R0 * (1 if abs(x) < .15 else .82)) for x in (-.165, -.145, .145, .165)])
            vs = [p for q in G for p in q]
            fs = [(i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4) for i in range(8) for j in range(3)]
            n = (V(vs[fs[13][1]]) - V(vs[fs[13][0]])).cross(V(vs[fs[13][3]]) - V(vs[fs[13][0]]))
            if (n.z < 0) != inside:
                fs = [tuple(reversed(f)) for f in fs]
            m.add(mat, vs, fs, smooth=True)
        for s in (-1, 1):
            m.cyl('brass', .066, .008, (s * .166, 0, .335), RIGHT, sides=16, bevel=.002)
        m.cyl('lamp_white', .017, .24, (0, 0, .345), RIGHT, sides=8, bevel=0, emit=.8)
        m.tube('brass', [(.05, -.02, .30), (.05, -.02, .20)], .0015, sides=3)
        m.ball('brass', .006, (.05, -.02, .195), seg=6, rings=4)


@prop
def reading_table(m):
    """3.0 x 1.1 m."""
    m.box('walnut', (3.0, 1.1, .05), (0, 0, .745), bevel=.010, segs=2)
    m.box('leather', (2.70, .80, .006), (0, 0, .7705), bevel=0)
    for y in (-1, 1):
        m.box('brass', (2.72, .012, .008), (0, y * .405, .7705), bevel=0)
        m.box('walnut', (2.6, .035, .11), (0, y * .44, .665), bevel=.004)
    for x in (-1, 1):
        m.box('brass', (.012, .82, .008), (x * 1.355, 0, .7705), bevel=0)
        m.box('walnut', (.035, .86, .11), (x * 1.32, 0, .665), bevel=.004)
        for y in (-1, 1):
            m.lathe('walnut', [(.028, .05), (.036, .10), (.030, .14), (.045, .42), (.036, .50), (.050, .53), (.050, .56), (.040, .58)], (x * 1.32, y * .43, 0), sides=12, caps=True)
            m.box('walnut', (.105, .105, .17), (x * 1.32, y * .43, .64), bevel=.005)
            m.cyl('brass', .033, .05, (x * 1.32, y * .43, .025), sides=12, bevel=.004, rad2=.038)
        m.box('walnut', (.05, .80, .06), (x * 1.32, 0, .22), bevel=.005)
    m.box('walnut', (2.6, .07, .05), (0, 0, .22), bevel=.005)
    bankers_lamp(m, (-.72, .10, .773), 4)
    bankers_lamp(m, (.74, .08, .773), -7)
    # Somebody was working.
    ream(m, .30, .40, .05, (-.62, -.24, .774), rot(z=-6), side='paper_stack')
    m.box('leather_red', (.31, .41, .008), (-.62, -.24, .829), rot(z=-6), bevel=.002)
    form(m, (.62, -.22, .775), 7, 'APPEAL', stamp='DENIED')
    form(m, (.90, -.20, .776), -14, 'APPEAL', stamp='DENIED')
    pile(m, .22, .30, .24, (1.16, .16, .774), rot(z=12), step=.05)
    pile(m, .22, .30, .15, (.08, .20, .774), rot(z=-9), step=.045)
    mug(m, (.33, -.10, .774), 40)
    m.tube('plastic_red', [(.76, -.30, .782), (.80, -.17, .782)], .004, sides=6)
    return {'views': [{'eye': (2.0, -3.4, 2.0), 'aim': (0, 0, .7), 'lens': 45}, {'eye': (-.1, -1.2, 1.35), 'aim': (-.65, 0, .92), 'lens': 45}]}


# ---- what the paper is turning into
def layer(m, pts, z0, z1, side='paper_stack', top='paper', tilt=(0, 0), under=False):
    """One slab of compressed paper with a ragged outline. pts is anticlockwise from above."""
    n = len(pts)
    c = V((sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, 0))
    f = lambda p, z: (p[0], p[1], z + (p[0] - c.x) * tilt[0] + (p[1] - c.y) * tilt[1])
    a, b = [f(p, z0) for p in pts], [f((c.x + (p[0] - c.x) * .985, c.y + (p[1] - c.y) * .985), z1) for p in pts]
    run = [0]
    for i in range(n):
        run.append(run[-1] + (V(pts[i]) - V(pts[(i + 1) % n])).length)
    m.add(side, a + b, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], [[(run[i], z0), (run[i + 1], z0), (run[i + 1], z1), (run[i], z1)] for i in range(n)])
    m.add(top, b, [tuple(range(n))])
    if under:
        m.add(top, a, [tuple(reversed(range(n)))])


def vein(m, surf, z0, a0, z1, rad=.02, seed=0, wander=.5, steps=11, mid=None):
    """Wax that ran down a surface and set. surf(angle, z) -> radius, mid(z) -> centre. Runs from z0 down to z1 starting at angle a0."""
    R = kit.random.Random(seed)
    mid = mid or (lambda z: (0, 0))
    pts, rs, a = [], [], a0
    for i in range(steps + 1):
        t = i / steps
        z = z0 + (z1 - z0) * t
        q, c = surf(a, z), mid(z)
        pts.append((c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, z))
        rs.append(rad * (.35 + .65 * t) * R.choice((.6, .8, 1, 1.25, 1.6)))
        a += R.uniform(-wander, wander) / steps * 3
        if R.random() < .3 and 1 < i < steps - 1:        # a branch that gave out
            b = a + R.choice((-1, 1)) * R.uniform(.12, .3)
            L = R.uniform(.12, .35)
            w = [(mid(z - L * k)[0] + math.cos(a + (b - a) * k) * surf(a + (b - a) * k, z - L * k), mid(z - L * k)[1] + math.sin(a + (b - a) * k) * surf(a + (b - a) * k, z - L * k), z - L * k) for k in (0, .4, .8, 1) if z - L * k > .02]
            if len(w) > 2:
                m.tube('wax', w, [rad * .5, rad * .4, rad * .4, rad * .75][:len(w)], sides=5, res=2)
    m.tube('wax', pts, rs, sides=6, res=2)
    return pts[-1]


def puddle(m, x, y, r, seed=0, mat='wax', h=.018, n=14):
    pts = []
    for i in range(n):
        a = i * 2 * math.pi / n
        q = r * (1 + .5 * noise.noise(V((math.cos(a) * 1.3, math.sin(a) * 1.3, seed + .5))))
        pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
    rings = [[(p[0] + (x - p[0]) * k, p[1] + (y - p[1]) * k, z) for p in pts] for k, z in ((0, 0), (.05, h * .7), (.18, h), (.6, h * .75))]
    loft(m, mat, rings, smooth=True)


@prop
def paper_stalagmite(m):
    R = m.rng
    H = 2.2
    prof = lambda z: .03 + .46 * (1 - z / H) ** 1.35 + .12 * max(0, 1 - z / .35) ** 2
    lean = lambda z: (.09 * math.sin(z * 1.3), .06 * math.sin(z * 1.9 + .6) - .03)

    def spike(x, y, h, w, seed, mid, thick=(.02, .085), n=8):
        z = 0
        while z < h:
            t = R.uniform(*thick)
            q, c = w(z), mid(z)
            j = q * .16
            c = (x + c[0] + R.uniform(-j, j), y + c[1] + R.uniform(-j, j))
            turn, pts = R.uniform(0, 1), []
            for k in range(n):
                a = 2 * math.pi * (k + turn) / n + R.uniform(-.2, .2)
                e = q * (1 + .55 * noise.noise(V((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, z * 2.6))) + R.uniform(-.22, .16))
                pts.append((c[0] + math.cos(a) * e, c[1] + math.sin(a) * e))
            layer(m, pts, z - .035, z + t, side='paper_stack' if R.random() < .93 else 'cardboard', tilt=(R.uniform(-.24, .24), R.uniform(-.24, .24)))
            z += t * .86
        c = mid(h)
        shard(x + c[0], y + c[1], h - .05, .30 if h > 1 else .16, w(h) * 1.5, 0, 0)

    def shard(x, y, z, h, w, a, tip):
        """A splinter: sheets driven upright until they set."""
        with m.at((x, y, z), rot(z=math.degrees(a)) @ rot(y=tip)):
            solid(m, 'paper_stack', [(-w * .5, -w * .32, 0), (w * .5, -w * .42, 0), (w * .4, w * .35, 0), (-w * .42, w * .40, 0), (-w * .22, -w * .18, h * .62), (w * .26, -w * .14, h * .55), (w * .16, w * .16, h * .66), (.02 * w, 0, h)],
                  [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 6), (3, 0, 4), (3, 4, 6), (4, 5, 7), (5, 6, 7), (6, 4, 7), (3, 2, 1, 0)])
    spike(0, 0, H - .22, prof, 0, lean)
    for i, (a, d, h) in enumerate(((.4, .36, 1.00), (2.2, .38, .72), (3.6, .33, 1.28), (5.0, .42, .62), (5.9, .46, .42), (1.3, .44, .40))):
        spike(math.cos(a) * d, math.sin(a) * d, h, lambda z, h=h: .015 + .17 * (1 - z / h) ** .9, i + 5, lambda z, a=a: (-math.cos(a) * .15 * z, -math.sin(a) * .15 * z), (.03, .09), 7)
    for i in range(24):
        a, z = R.uniform(0, 6.28), H * R.uniform(0, .72)
        q, c = prof(z) * R.uniform(.80, .98), lean(z)
        shard(c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, max(0, z - .1), R.uniform(.20, .42), R.uniform(.05, .12) * (1.2 - z / H), a, R.uniform(2, 20))
    for i in range(20):       # sheets that did not lie down
        a, z = R.uniform(0, 6.28), H * R.uniform(.02, .72) ** 1.3
        q, c = prof(z) * .98, lean(z)
        m.sheet('paper', .19, .26, (c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, z + .03), rot(z=math.degrees(a)) @ rot(y=R.uniform(-50, 25)), curl=.03, crumple=.02, res=(2, 2))
    surf = lambda a, z: prof(z) * (1.02 + .40 * noise.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, z * 2.6)))) + .012
    m.ball('wax', .045, (lean(H)[0], lean(H)[1], H - .06), seg=8, rings=5, scale=(1, 1, 1.6))
    for i, a in enumerate((4.4, 5.3, .5, 2.6, 3.5)):
        x, y, z = vein(m, surf, H * (.98 - .11 * i), a, .015, .024 - .002 * i, i, .75, 13, lean)
        puddle(m, x * 1.02, y * 1.02, .11 - .012 * i, i)
    return {'views': [{'lens': 55}, {'eye': (.5, -1.9, 1.2), 'aim': (0, 0, .9)}]}


@prop
def paper_column(m):
    """Floor to ceiling, 4.5 m."""
    R = m.rng
    H = 4.5
    prof = lambda z: .52 + .13 * max(0, 1 - z / .9) ** 2 + .15 * max(0, 1 - (H - z) / .8) ** 2 + .03 * math.sin(z * 2.3)
    z, i = 0, 0
    while z < H - .01:
        t = min(R.choice((.05, .08, .08, .12, .16, .24)), H - z)
        if H - z - t < .04:
            t = H - z
        n = 11
        q, turn = prof(z + t / 2), R.uniform(0, 1)
        pts = []
        for k in range(n):
            a = 2 * math.pi * (k + turn) / n
            e = q * (1 + .16 * noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, z * 1.4))) + R.uniform(-.055, .055))
            pts.append((math.cos(a) * e, math.sin(a) * e))
        c = R.random()
        layer(m, pts, z, z + t, side='paper_stack' if c < .84 else 'cardboard' if c < .94 else 'paper_stone', top='paper', under=True)
        z += t
    # Boxes, binders and reams pressed into it.
    for i in range(46):
        a, z = R.uniform(0, 6.28), R.uniform(.05, H - .4)
        q = prof(z) - R.uniform(.02, .10)
        with m.at((math.cos(a) * q, math.sin(a) * q, z), rot(z=math.degrees(a) + 90 + R.uniform(-14, 14)) @ rot(x=R.uniform(-9, 9), y=R.uniform(-8, 8))):
            k = i % 5
            if k == 0:
                carton(m, 0, 0, 0, .34, .26, .23, 0, mat='cardboard' if i % 2 else 'envelope')
            elif k == 1:
                col = R.choice(('plastic_red', 'plastic_dark'))
                for j in range(4):
                    m.box(col, (.052, .22, .28), (j * .056 - .084, 0, .14), rot(y=R.uniform(-2, 2)), bevel=0)
                quads(m, 'paper', [(j * .056 - .084, .17, .034, .08) for j in range(4)], (0, -.1112, 0))
            else:
                ream(m, .23, .24, R.uniform(.04, .12), side='paper_stack')
    for i in range(34):
        a, z = R.uniform(0, 6.28), R.uniform(.02, H - .1)
        q = prof(z) + .02
        m.sheet('paper', .20, .27, (math.cos(a) * q, math.sin(a) * q, z), rot(z=math.degrees(a)) @ rot(y=R.uniform(-10, 75)), curl=.03, crumple=.02, res=(2, 2))
    surf = lambda a, z: prof(z) * 1.05 + .01
    for i, (a, z0) in enumerate(((4.2, 3.9), (5.4, 2.7), (1.0, 3.5), (2.7, 2.2))):
        x, y, _ = vein(m, surf, z0, a, .02, .028, i + 9, .4, 13)
        puddle(m, x * 1.06, y * 1.06, .13, i + 3)
    for i in range(12):
        a = R.uniform(0, 6.28)
        m.sheet('paper', .21, .297, (math.cos(a) * R.uniform(.66, .9), math.sin(a) * R.uniform(.66, .9), .006 + i * .001), rot(z=R.uniform(0, 360)), curl=.015, res=(2, 2))
    return {'views': [{'lens': 55}, {'eye': (1.0, -2.6, 1.7), 'aim': (0, 0, 1.4)}]}


@prop
def claimant_file(m):
    """A thick folder, 26 x 35 cm, lying flat with its cover up. Origin under its middle."""
    R = m.rng
    W, L, T = .25, .335, .063

    def cover(z, puff, seed, w, l):
        nx, ny = 8, 10
        vs, fs = [], []
        for side in (0, 1):
            for j in range(ny + 1):
                for i in range(nx + 1):
                    u, v = 2 * i / nx - 1, 2 * j / ny - 1
                    x, y = u * w / 2, v * l / 2
                    h = z + puff * (1 - u * u) * (1 - v * v) + .0035 * noise.noise(V((x * 14, y * 14, seed))) - (.002 * max(0, u - .55) ** 2 * 5 if puff > 0 else 0)
                    if puff > 0:       # the string bites
                        h -= .0035 * math.exp(-(x / .012) ** 2) + .0035 * math.exp(-((y + .01) / .012) ** 2)
                        h += .012 * max(0, u - .4) * max(0, -v - .5) * 3
                    vs.append((x, y, h - side * .0016))
        n = (nx + 1) * (ny + 1)
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                for f in ((a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)):
                    fs += [f, tuple(q + n for q in reversed(f))]
        for a, b in [(j * (nx + 1), (j + 1) * (nx + 1)) for j in range(ny)]:       # edges
            fs += [(b, a, a + n, b + n), (a + nx, b + nx, b + nx + n, a + nx + n)]
        for i in range(nx):
            q = ny * (nx + 1)
            fs += [(i, i + 1, i + 1 + n, i + n), (q + i + 1, q + i, q + i + n, q + i + 1 + n)]
        m.add('envelope', vs, fs, smooth=True)
    cover(.0022, 0, 3, W + .008, L + .006)
    # Spine at the left, a soft fold.
    pts = [(-W / 2 - .002 - .010 * math.sin(math.pi * i / 6), .0015 + (T + .001) * i / 6) for i in range(7)]
    vs = [(x, y, z) for y in (-L / 2 - .002, L / 2 + .002) for x, z in pts] + [(x + .002, y, z) for y in (-L / 2 - .002, L / 2 + .002) for x, z in pts]
    m.add('envelope', vs, [(i, i + 1, i + 8, i + 7)[::-1] for i in range(6)] + [(i + 14, i + 15, i + 22, i + 21) for i in range(6)], smooth=True)
    # Pages, in the order they were lost.
    z = .003
    for i, (t, dx, dy, a, c) in enumerate(((.011, .002, .004, .4, 'paper'), (.007, .007, -.006, -1.2, 'paper'), (.010, .0, .002, .8, 'paper'), (.0015, .010, .004, -.6, 'cardboard'), (.008, .005, -.004, 1.5, 'paper'), (.009, .001, .006, -.9, 'paper'), (.006, .008, .0, 2.2, 'paper'))):
        ream(m, .222, .305, t, (dx, dy, z), rot(z=a), side='paper_stack' if t > .002 else c, top=c, bevel=.0008 if t > .002 else 0)
        z += t + .0003
    for x, y, a, zz in ((.012, -.02, 5, .018), (.016, .014, -4, .034), (.006, -.028, -7, .046), (.020, .0, 3, .010)):
        m.sheet('paper', .21, .297, (x, y, zz), rot(z=a), curl=.0015, crumple=.004, thick=.0006, res=(4, 5))
    for y, c in ((.10, 'plastic_red'), (.055, 'paper'), (.01, 'plastic_red')):
        m.box(c, (.030, .016, .0008), (W / 2 + .008, y, .030 + y * .1), rot(y=R.uniform(-8, 8)), bevel=0)
    cover(T + .002, .0045, 8, W, L)
    # Tab.
    m.box('envelope', (.085, .020, .0018), (-.055, L / 2 + .008, T + .0005), bevel=0)
    m.box('paper', (.070, .012, .0008), (-.055, L / 2 + .010, T + .0017), bevel=0)
    m.text('plastic_dark', '14(B)', .0065, (-.055, L / 2 + .010, T + .0023), rot(x=-90), depth=0)
    # Label, conforming well enough at this size.
    up = rot(x=-90)
    lz = T + .0072
    with m.at((-.004, .088, lz), rot(x=1.6, y=0)):
        m.box('paper', (.150, .072, .0010), bevel=0)
        m.box('plastic_red', (.150, .009, .0012), (0, .0315, .0001), bevel=0)
        m.text('plastic_dark', 'CLAIMANT', .0105, (-.066, .014, .0009), up, depth=0, align='LEFT', spacing=1.08)
        lines(m, .132, .030, 3, (0, -.014, .0009), up)
    with m.at((.040, -.105, T + .0072), rot(x=1.6, y=2.0, z=9)):
        with m.at((0, 0, .0005), up):
            m.text('plastic_red', 'DENIED', .019, depth=0, spacing=1.05)
            quads(m, 'plastic_red', [(0, .017, .118, .0022), (0, -.017, .118, .0022), (-.059, 0, .0022, .036), (.059, 0, .0022, .036)])
    # Red string: once round each way, and a bow.
    zt = T + .0098
    def loop(axis, off):
        w, l = W / 2 + .012, L / 2 + .004
        if axis == 'x':       # runs along x at y = off
            return [(-w, off, .028), (-w + .006, off, T * .98), (-.06, off, zt), (0, off, zt + .0012), (.06, off, zt), (w - .014, off, T + .001), (w - .008, off, .03), (w - .012, off, .0005), (0, off, -.0002 + .0012), (-w + .006, off, .0010), (-w, off, .028)]
        return [(off, -l, .028), (off, -l + .003, T * .99), (off, -.07, zt), (off, 0, zt + .0012), (off, .07, zt), (off, l - .003, T * .99), (off, l, .028), (off, l - .003, .0012), (off, 0, .0012), (off, -l + .003, .0012), (off, -l, .028)]
    m.tube('cloth_red', loop('x', -.010), .0021, sides=6, res=4, caps=False)
    m.tube('cloth_red', loop('x', -.0055), .0021, sides=6, res=4, caps=False)
    m.tube('cloth_red', loop('y', .0), .0021, sides=6, res=4, caps=False)
    c = V((0, -.008, zt + .004))
    m.ball('cloth_red', .0052, c, seg=10, rings=6, scale=(1.3, 1, .8))
    for s, a in ((-1, 28), (1, 14)):
        d = V((s * math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        n = V((-d.y, d.x, 0))
        m.tube('cloth_red', [c, c + d * .020 + n * .010 + V((0, 0, .006)), c + d * .042 + n * .008 + V((0, 0, .003)), c + d * .046 - n * .003 + V((0, 0, .001)), c + d * .022 - n * .008 + V((0, 0, .002)), c], .0020, sides=6, res=5)
        e = V((s * .6, -.8, 0)).normalized()
        m.tube('cloth_red', [c, c + e * .018 + V((0, 0, .002)), c + e * .038 + V((s * .006, 0, -.001)), c + e * .056 + V((s * .002, 0, -.0025))], .0020, sides=6, res=4)
    # A clip, and a seal on the spine side.
    m.tube('steel', [(.092, .176, T - .001), (.092, .150, T + .0055), (.098, .150, T + .0055), (.098, .172, T + .0025), (.0935, .172, T + .0025), (.0935, .155, T + .0060)], .0007, sides=5, res=3)
    m.cyl('wax', .0135, .0035, (-.082, -.098, T + .0060), rot(x=-2, y=-6), sides=18, bevel=.0014)
    m.ring('wax', .0095, .0016, (-.082, -.098, T + .0078), rot(x=-2, y=-6), sides=18, seg=6)
    return {'views': [{'eye': (.32, -.62, .52), 'aim': (0, 0, .03)}, {'eye': (.05, -.28, .36), 'aim': (0, -.01, .05)}, {'eye': (.55, -.20, .16), 'aim': (0, 0, .03)}]}


if __name__ == '__main__':
    kit.main(P, 'props')
