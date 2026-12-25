"""Every surface in Red Ledger HD, generated.

  Blender -b --factory-startup -P art/textures.py -- [name ...]
  art/build_textures.sh          all of them, eight at a time

Writes assets/tex/NAME_a.webp  rgb albedo, alpha metalness (packed .5 to 1)
       assets/tex/NAME_n.webp  rg normal, b roughness, alpha occlusion (packed .5 to 1)
"""
import bpy, sys, os, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from texlib import *

OUT = os.path.join(HERE, '..', 'assets', 'tex')
os.makedirs(OUT, exist_ok=True)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
N = 2048
RECIPES = {}


def surface(metres, depth, n=N, ao=1.0):
    """Registers a recipe that returns albedo, height, roughness, metalness."""
    def wrap(f):
        RECIPES[f.__name__] = (f, metres, depth, n, ao)
        return f
    return wrap


# ------------------------------------------------------------------ building interiors

@surface(3.0, .0005)
def drywall(n):
    peel = spectral(n, .9, 1, lo=90)
    big = spectral(n, 3.2, 2)
    roller = u01(spectral(n, 1.6, 3, 1, .25))
    scuff = scratches(n, 40, 4, .1, 0, .3)
    c = tint(rgb('#d9d6cd'), 1 + .025 * big + .02 * (roller - .5))
    stain = step(u01(spectral(n, 2.8, 5)), .72, .95)
    c = mix(c, tint(rgb('#b9b09c'), 1 + .1 * big), stain * .3)
    c = mix(c, rgb('#7b776f'), scuff * .35)
    h = .5 + peel * .1 + big * .03 + (roller - .5) * .1
    return c, h, .62 + .06 * (roller - .5) + peel * .02 - scuff * .1, 0


@surface(1.2, .0022)
def acoustic(n):
    """Four ceiling tiles, 60 cm each. The grid that holds them is geometry."""
    u, v = grid(n)
    grain = spectral(n, .8, 11, lo=60)
    f1, _, i = worley(u, v, 150, 150, 12)
    pin = (1 - step(f1, .1, .3)) * (i > .45)
    w = spectral(n, 2, 13) * .004
    f2, _, i2 = worley(u + w, v + w.T, 46, 46, 14)
    worm = (1 - step(f2, .12, .26 + .1 * i2)) * (i2 > .55)
    x = (u * 2) % 1
    y = (v * 2) % 1
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    lip = step(edge, .012, .03)
    water = step(u01(spectral(n, 3.1, 15)), .8, .86)
    ring = water * (1 - step(u01(spectral(n, 3.1, 15)), .86, .9))
    c = tint(rgb('#dcdad3'), 1 + grain * .025)
    c = mix(c, rgb('#5a5850'), np.clip(pin * .6 + worm * .45, 0, 1))
    c = mix(c, tint(rgb('#a8916a'), 1 + grain * .05), water * .22 + ring * .4)
    h = .72 + grain * .03 - pin * .3 - worm * .45
    h = h * (.55 + .45 * lip)
    return c, h, .92, 0


@surface(2.0, .006)
def carpet(n):
    """Low-pile carpet tiles, 50 cm, each laid a quarter turn from its neighbour."""
    u, v = grid(n)
    k = 4
    ci = np.floor(u * k).astype(int)
    cj = np.floor(v * k).astype(int)
    turn = (ci + cj) % 2
    a = np.where(turn, u, v)
    b = np.where(turn, v, u)
    loops = .5 + .5 * np.sin(2 * np.pi * a * 220) * np.sin(2 * np.pi * b * 220 + np.floor(a * 440) * np.pi)
    fuzz = u01(spectral(n, .5, 21, lo=200))
    stripe_id = np.floor(a * 88).astype(int)
    R = rng(22).random(512).astype(F)
    stripe = R[(stripe_id * 7 + ci * 31 + cj * 57) % 512]
    wear = u01(spectral(n, 3, 23))
    fx = (u * k) % 1
    fy = (v * k) % 1
    seam = 1 - step(np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)), .002, .008)
    c = ramp(np.clip(.25 + .5 * stripe + .3 * (fuzz - .5) + .15 * (wear - .5), 0, 1),
             [(0, '#17191c'), (.45, '#26292e'), (.8, '#343940'), (1, '#454c54')])
    red = (R[(stripe_id * 13 + ci * 17 + cj * 5) % 512] > .955)
    c = mix(c, tint(rgb('#7a1420'), .7 + .6 * fuzz), red * .8)
    c = tint(c, (.6 + .55 * loops) * (.8 + .4 * fuzz) * (1 - .6 * seam))
    h = .35 + .4 * loops + .3 * (fuzz - .5) - seam * .3
    return c, h, .96, 0


@surface(2.4, .003)
def terrazzo(n):
    u, v = grid(n)
    grit = u01(spectral(n, .6, 31, lo=160))
    base = tint(rgb('#b9b6ad'), .9 + .2 * grit)
    c = base
    chips = np.zeros((n, n), F)
    cols = ['#d9d5ca', '#97948d', '#6b6966', '#97464a', '#c6bfae']
    for k, thr, seed in ((64, .80, 32), (128, .70, 33), (230, .64, 34)):
        w = spectral(n, 2, seed + 50) * .2 / k
        f1, f2, i = worley(u + w, v + w.T, k, k, seed, .8)
        on = step(f2 - f1, .12, .17) * (i > thr)
        pick = np.minimum((i * 97 % 1 * 5.6).astype(int), 4)
        pick = np.where((pick == 3) & (i * 991 % 1 < .7), 1, pick)
        col = np.array([rgb(q) for q in cols])[pick]
        c = mix(c, tint(col, .85 + .3 * grit), on)
        chips = np.maximum(chips, on)
    x = (u * 2) % 1
    y = (v * 2) % 1
    d = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    brass = 1 - step(d, .0035, .0055)
    c = mix(c, rgb('#a7834a'), brass)
    dull = u01(spectral(n, 2.6, 35))
    sc = scratches(n, 160, 36, .1)
    return c, .5 + chips * .02 + brass * .06 - sc * .03, .2 + .22 * dull + sc * .15 - brass * .05, brass


@surface(1.2, .005)
def tile_white(n):
    u, v = grid(n)
    k, m = 8, 16
    r = np.floor(v * m).astype(int)
    q = u * k + (r % 2) * .5
    ci = np.floor(q).astype(int)
    fx = q - ci
    fy = v * m - r
    R = rng(41)
    i = R.random((m, k)).astype(F)[r % m, ci % k]
    ed = np.minimum(np.minimum(fx, 1 - fx) * 2, np.minimum(fy, 1 - fy))
    body = step(ed, .03, .1)
    crz = cracks(n, 30, 42, .02, .35) * body
    grit = u01(spectral(n, .8, 43, lo=60))
    c = tint(rgb('#d8d9d2'), .92 + .12 * i)
    c = mix(c, rgb('#8b8878'), crz * .5)
    grime = step(u01(spectral(n, 2.4, 44, 1.6, .2)) + (1 - body) * .18, .55, .95)
    c = mix(tint(rgb('#6d6a5f'), .6 + .7 * grit), c, body)
    c = mix(c, rgb('#5c5138'), grime * .35)
    tilt = (fx - .5) * (i - .5) * .12 + (fy - .5) * (i * 7 % 1 - .5) * .12
    return c, .1 + body * (.75 + tilt) + (1 - body) * grit * .1, .16 + (1 - body) * .6 + grime * .3, 0


@surface(2.4, .0012)
def walnut(n):
    """Book-matched veneer, four leaves across."""
    u, v = grid(n)
    k = 4
    leaf = np.floor(u * k).astype(int)
    fx = u * k - leaf
    fx = np.where(leaf % 2, 1 - fx, fx)
    warp = spectral(n, 3.2, 51, 1, .3)
    warp = sample(warp, fx * .5, v) * .05
    q = fx + warp * 1.4
    cath = np.sqrt((q - .5) ** 2 * 3 + ((v - .5) * .35 + warp) ** 2)
    rings = .5 + .5 * np.sin(2 * np.pi * (cath * 17 + sample(spectral(n, 2.2, 52, 1, .08), fx, v) * .22))
    fib = u01(sample(spectral(n, 1.1, 53, .9, .03), fx * .7, v))
    pores = step(u01(sample(spectral(n, .8, 54, 1, .03, 80), fx * .9, v)), .72, .9)
    t = np.clip(.45 * rings + .4 * fib + .1, 0, 1)
    c = ramp(t, [(0, '#1f110a'), (.35, '#3d2214'), (.7, '#5e3820'), (1, '#7d5030')])
    c = tint(c, 1 - .45 * pores)
    seam = 1 - step(np.minimum(fx, 1 - fx), .001, .004)
    c = tint(c, 1 - .5 * seam)
    return c, .6 - pores * .25 - seam * .3 + (fib - .5) * .1, .24 + .1 * pores + .06 * (u01(spectral(n, 2.6, 55)) - .5), 0


@surface(3.0, .0004)
def marble_black(n):
    u, v = grid(n)
    w1 = spectral(n, 2.7, 61) * .06
    w2 = spectral(n, 2.7, 62) * .06
    c = tint(rgb('#0f1012'), 1 + .25 * spectral(n, 2.6, 63))
    f1, f2, i = worley(u + w1, v + w2, 3, 3, 64)
    vein = np.exp(-((f2 - f1) / .018) ** 2) * u01(spectral(n, 2.4, 65))
    f1, f2, i = worley(u + w1 * 1.4, v + w2 * 1.4, 8, 8, 66)
    fine = np.exp(-((f2 - f1) / .012) ** 2) * step(u01(spectral(n, 2.6, 67)), .5, .9)
    c = mix(c, rgb('#c9c4b8'), np.clip(vein * .95 + fine * .5, 0, 1))
    c = mix(c, rgb('#8c6a35'), step(vein, .5, .9) * .25)
    x = (u * 2) % 1
    y = (v * 2) % 1
    seam = 1 - step(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)), .0012, .003)
    c = tint(c, 1 - .8 * seam)
    smear = u01(spectral(n, 2.4, 68, 1, .4))
    return c, .6 - seam * .5, .07 + .13 * smear * smear + seam * .4, 0


# ------------------------------------------------------------------ structure

def _concrete(n, seed, col, crack, stain, polish=0.0):
    u, v = grid(n)
    big = spectral(n, 3.2, seed)
    mid = spectral(n, 2, seed + 1)
    grit = u01(spectral(n, .6, seed + 2, lo=120))
    f1, _, i = worley(u, v, 90, 90, seed + 3)
    hole = (1 - step(f1, .08, .24)) * (i > .82) * (1 - polish * .7)
    cr = cracks(n, 3, seed + 4, .014, crack)
    c = tint(rgb(col), 1 + .1 * big + .07 * mid + (grit - .5) * .28)
    c = tint(c, 1 - .62 * np.clip(cr + hole, 0, 1))
    run = step(u01(spectral(n, 2.4, seed + 6, 1.8, .1)), .55, .92) * stain
    c = mix(c, c * rgb('#7a6d55') * 2.2, run * .7)
    h = .6 + .05 * big + .04 * mid + (grit - .5) * .08 - hole * .35 - cr * .4
    return c, h, big, mid, grit, cr, hole


@surface(3.0, .006)
def concrete(n):
    """Board-marked wall: formwork seams and tie holes."""
    u, v = grid(n)
    c, h, big, mid, grit, cr, hole = _concrete(n, 71, '#8d8b86', .45, .6)
    k = 5
    b = np.floor(v * k).astype(int)
    fy = v * k - b
    R = rng(77).random(k)
    seam = np.exp(-(np.minimum(fy, 1 - fy) / .012) ** 2)
    c = tint(c, (.94 + .12 * R[b % k]) * (1 - .25 * seam))
    h = h + (R[b % k] - .5) * .12 + seam * .12
    tx = (u * 2) % 1 - .5
    ty = (v * 2 + .25) % 1 - .5
    d = np.hypot(tx, ty)
    tie = 1 - step(d, .012, .02)
    c = tint(c, 1 - .55 * tie)
    return c, h - tie * .5, .86 - .08 * mid * .5, 0


@surface(4.0, .003)
def concrete_floor(n):
    c, h, big, mid, grit, cr, hole = _concrete(n, 81, '#7b7a76', .6, .25, 1)
    u, v = grid(n)
    joint = 1 - step(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)), .0012, .003)
    oil = step(u01(spectral(n, 2.7, 88)), .7, .86)
    tyre = u01(spectral(n, 2, 89, .12, 1)) * step(u01(spectral(n, 2.8, 90)), .55, .8)
    c = mix(c, rgb('#1d1c1b'), oil * .55 + tyre * .22)
    c = tint(c, 1 - .7 * joint)
    return c, h - joint * .4, np.clip(.5 + .12 * mid - oil * .28 + cr * .3, .12, 1), 0


@surface(3.0, .012)
def asphalt(n):
    u, v = grid(n)
    f1, f2, i = worley(u, v, 130, 130, 91)
    dome = np.sqrt(np.clip(1 - (f1 / .52) ** 2, 0, 1))
    grit = u01(spectral(n, .6, 92, lo=140))
    big = spectral(n, 3, 93)
    cr = cracks(n, 4, 94, .03, .5)
    c = ramp(np.clip(i * .8 + grit * .25, 0, 1), [(0, '#1b1c1e'), (.6, '#2b2c2f'), (.92, '#45464a'), (1, '#77746e')])
    c = tint(c, (.55 + .5 * dome) * (1 + .12 * big) * (1 - .7 * cr))
    return c, .3 + dome * .4 + big * .06 - cr * .5 + (grit - .5) * .1, .78 - .1 * dome, 0


# ------------------------------------------------------------------ metal

@surface(1.0, .0006)
def steel(n):
    """Brushed stainless."""
    g = u01(spectral(n, .8, 101, .05, 1, 30))
    big = spectral(n, 3, 102)
    s = scratches(n, 200, 103, .1)
    fing = u01(spectral(n, 2, 104))
    c = tint(rgb('#a9acae'), .82 + .28 * g + .05 * big)
    c = mix(c, rgb('#6f6a60'), step(fing, .6, .95) * .35)
    return c, .5 + (g - .5) * .5 - s * .3, .26 + .16 * (g - .5) + .22 * step(fing, .45, .85) - s * .05, 1


@surface(2.0, .0022)
def paint(n):
    """White enamel over steel, chipped and scuffed. Tinted in the shader, so the metal mask matters."""
    peel = spectral(n, 3., 111)
    big = spectral(n, 3.4, 112)
    a = u01(spectral(n, 1.8, 113) * .8 + big * .55)
    ch = step(a, .9, .908)
    rim = step(a, .86, .9) * (1 - ch)
    orange = u01(spectral(n, 1.1, 114, lo=70))
    s = scratches(n, 90, 115, .12)
    deep = step(s, .55, .8)
    metal = np.clip(ch + deep * .8, 0, 1)
    c = tint(rgb('#efeeea'), 1 + .03 * big + .03 * (orange - .5))
    run = step(u01(spectral(n, 2.2, 116, 1.4, .08)), .6, .95)
    c = mix(c, tint(rgb('#8d8577'), 1), run * .28)
    c = mix(c, rgb('#77716a'), rim * .5)
    bare = mix(tint(rgb('#7b7772'), .7 + .6 * orange), rgb('#5a3420'), step(u01(spectral(n, 2, 117)), .5, .75) * .7)
    c = mix(c, bare, metal)
    h = .7 + .02 * big + .05 * (orange - .5) + peel * .01 - ch * .4 - s * .12
    return c, h, np.clip(.38 + .1 * (orange - .5) + .2 * run + metal * .1, 0, 1), metal * .9


@surface(2.0, .03)
def corrugated(n):
    u, v = grid(n)
    k = 16
    w = .5 + .5 * np.cos(2 * np.pi * u * k)
    prof = step(w, .2, .8)
    g = u01(spectral(n, 1.6, 121, .3, 1))
    big = spectral(n, 3, 122)
    spang = worley(u, v, 40, 40, 123)[2]
    rust = step(u01(spectral(n, 2.4, 124, 1.8, .15)), .68, .84)
    c = tint(rgb('#8f9391'), .82 + .2 * spang + .06 * big)
    r = ramp(u01(spectral(n, 1.4, 125)), [(0, '#2a150d'), (.5, '#5e2f1a'), (1, '#8d5228')])
    c = mix(c, r, rust * .85)
    sy = np.minimum((v * 1) % 1, 1 - (v * 1) % 1)
    lap = 1 - step(sy, .002, .006)
    c = tint(c, 1 - .6 * lap)
    return c, .1 + prof * .8 + (g - .5) * .02 - lap * .2, np.clip(.42 + .15 * (spang - .5) + rust * .4, 0, 1), 1 - rust


@surface(2.0, .004)
def rust(n):
    a = spectral(n, 2.1, 131)
    b = u01(spectral(n, 1.3, 132))
    u, v = grid(n)
    f1, f2, _ = worley(u + a * .006, v + b * .01, 60, 60, 133)
    fl = step(f2 - f1, .02, .3)
    c = ramp(np.clip(u01(a) * .6 + b * .4, 0, 1), [(0, '#1c110d'), (.35, '#43241a'), (.6, '#74391f'), (.8, '#93512a'), (1, '#b67a42')])
    s = step(u01(spectral(n, 2.6, 134)), .74, .8)
    c = tint(c, .7 + .4 * fl)
    c = mix(c, tint(rgb('#5d6062'), .7 + .5 * b), s)
    return c, .45 + .09 * a * (1 - s) + .14 * (fl - .5) * (1 - s) + s * .08, .82 - s * .35, s


@surface(1.0, .001)
def brass(n):
    g = u01(spectral(n, .9, 141, .1, 1, 20))
    tar = u01(spectral(n, 2.3, 142))
    s = scratches(n, 160, 143, .1)
    f1, _, i = worley(*grid(n), 70, 70, 144)
    pit = (1 - step(f1, .06, .2)) * (i > .86)
    c = tint(rgb('#c99a4b'), .8 + .3 * g)
    c = mix(c, rgb('#4a2f16'), step(tar, .48, .9) * .75)
    c = mix(c, rgb('#2f6a5c'), step(u01(spectral(n, 2, 145)), .82, .95) * .45)
    c = mix(c, rgb('#f0cd86'), s * .5)
    return c, .6 + (g - .5) * .2 - pit * .4 - s * .2, np.clip(.24 + .4 * step(tar, .45, .9) + pit * .3 - s * .06, 0, 1), 1


@surface(.5, .004, 1024)
def perforated(n):
    """Shutter plate with round holes."""
    u, v = grid(n)
    k = 20
    r = np.floor(v * k).astype(int)
    fx = (u * k + (r % 2) * .5) % 1 - .5
    fy = v * k - r - .5
    d = np.hypot(fx, fy)
    hole = 1 - step(d, .24, .3)
    g = u01(spectral(n, .9, 151, 1, .1))
    c = tint(rgb('#6c7073'), .8 + .3 * g)
    c = mix(c, rgb('#050506'), hole)
    return c, .8 - hole * .8 - step(d, .3, .36) * .0, .4 + .15 * (g - .5) + hole * .5, 1 - hole


@surface(1.0, .02)
def grate(n):
    """Bar grating. The gaps are cut out by the shader where height is low."""
    u, v = grid(n)
    fx = np.abs((u * 24) % 1 - .5) * 2
    fy = np.abs((v * 8) % 1 - .5) * 2
    bar = step(fx, .62, .72)
    cross = step(fy, .86, .92)
    m = np.maximum(bar, cross * .92)
    g = u01(spectral(n, 1.6, 161))
    c = mix(rgb('#010101')[None, None, :] * np.ones((n, n, 1), F), tint(rgb('#6d6f70'), .6 + .7 * g), m)
    return c, m, .5 + .2 * (g - .5), m


# ------------------------------------------------------------------ paper, cloth, organics

@surface(1.0, .006)
def paper_stack(n):
    """The side of a tall pile of forms."""
    u, v = grid(n)
    rows = 420
    w = sample(spectral(n, 2.4, 171, 1, 1), u, v) * .0016
    y = (v + w) * rows
    r = np.floor(y).astype(int)
    R = rng(172)
    a = R.random(rows).astype(F)[r % rows]
    b = R.random(rows).astype(F)[(r * 7) % rows]
    bulk = u01(sample(spectral(n, 2, 173, .02, 1), u, v))
    fy = y - r
    edge = 1 - np.exp(-(np.minimum(fy, 1 - fy) / .16) ** 2)
    long = u01(spectral(n, 1.6, 174, .06, 1))
    c = ramp(np.clip(a * .5 + long * .5, 0, 1), [(0, '#a3967c'), (.4, '#cbbfa5'), (.8, '#e2d9c5'), (1, '#efe9da')])
    red = (a > .975)
    c = mix(c, rgb('#8d1a22'), red * .85)
    c = mix(c, rgb('#5d6c66'), ((b > .982) & ~red) * .7)
    c = tint(c, (.45 + .6 * edge) * (.75 + .35 * bulk))
    h = .3 + .25 * a * edge + .4 * bulk + (long - .5) * .15
    return c, h, .93, 0


@surface(3.0, .03)
def paper_stone(n):
    """Compressed records: strata of forms folded and crushed until they became rock."""
    u, v = grid(n)
    w = spectral(n, 2.8, 181) * .035
    w2 = spectral(n, 2.8, 182) * .03
    y = (v + w) * 1.0
    k = 90
    r = np.floor(y * k).astype(int)
    R = rng(183)
    a = R.random(k).astype(F)[r % k]
    fy = y * k - r
    fine = np.floor(y * 700).astype(int)
    fa = R.random(701).astype(F)[fine % 700]
    f1, f2, i = worley(u + w2, v + w * .8, 7, 13, 184)
    brk = 1 - step(f2 - f1, .02, .09)
    layer = np.exp(-(np.minimum(fy, 1 - fy) / .1) ** 2)
    grit = u01(spectral(n, .8, 185, lo=60))
    c = ramp(np.clip(a * .4 + fa * .4 + .2 * i, 0, 1), [(0, '#6f6553'), (.4, '#978c75'), (.75, '#b9af98'), (1, '#d3cbb7')])
    c = mix(c, rgb('#6b161d'), (a > .96) * .7)
    c = tint(c, (1 - .5 * layer) * (1 - .72 * brk) * (.8 + .35 * grit))
    h = .35 + .3 * i + .2 * a + .08 * fa - layer * .15 - brk * .4 + (grit - .5) * .06
    return c, h, .9, 0


@surface(2.0, .0015)
def bone_paper(n):
    """Pulp board with ruled columns pressed into it."""
    u, v = grid(n)
    fib = u01(spectral(n, 1.2, 191, lo=30))
    big = u01(spectral(n, 3, 192))
    c = tint(rgb('#d8cfba'), .84 + .16 * fib + .12 * (big - .5))
    rule = np.exp(-(np.abs((v * 40) % 1 - .5) / .03) ** 2)
    colm = np.exp(-(np.abs((u * 5) % 1 - .5) / .006) ** 2)
    c = mix(c, rgb('#7d8a86'), rule * .35)
    c = mix(c, rgb('#a11c28'), colm * .6)
    fox = step(u01(spectral(n, 2.2, 193)), .75, .95)
    c = mix(c, rgb('#8a6d45'), fox * .4)
    return c, .6 + (fib - .5) * .3 - rule * .12 - colm * .2, .85, 0


@surface(1.0, .002)
def cardboard(n):
    u, v = grid(n)
    flute = .5 + .5 * np.sin(2 * np.pi * u * 130)
    fib = u01(spectral(n, 1.1, 201, 1, .4, 40))
    big = spectral(n, 2.8, 202)
    cre = cracks(n, 3, 203, .01, .4)
    c = tint(rgb('#9c7850'), .85 + .22 * fib + .05 * big + .03 * flute)
    c = mix(c, rgb('#c3a57c'), cre * .5)
    return c, .5 + flute * .1 + (fib - .5) * .12 + big * .05 + cre * .2, .9, 0


@surface(.6, .0018, 1024)
def leather(n):
    u, v = grid(n)
    w = spectral(n, 2, 211) * .006
    f1, f2, i = worley(u + w, v + w.T, 60, 60, 212)
    pebble = step(f2 - f1, .02, .4)
    crease = cracks(n, 5, 213, .03, .6)
    c = tint(rgb('#241a17'), .6 + .6 * pebble)
    c = mix(c, rgb('#6b4a38'), crease * .4 + step(u01(spectral(n, 2.6, 214)), .7, .95) * .15)
    return c, .3 + .5 * pebble - crease * .3, .36 + .25 * (1 - pebble) + crease * .2, 0


@surface(.4, .001, 1024)
def cloth(n):
    """Suit and shirt weave, tinted in the shader."""
    u, v = grid(n)
    k = 150
    x = np.floor(u * k).astype(int)
    y = np.floor(v * k).astype(int)
    fx = u * k - x
    fy = v * k - y
    over = ((x + y) % 3) == 0
    th = np.where(over, np.sin(np.pi * fx), np.sin(np.pi * fy))
    fuzz = u01(spectral(n, .7, 221, lo=100))
    big = spectral(n, 2.6, 222)
    c = tint(rgb('#e9e7e2'), (.62 + .35 * th) * (.85 + .3 * fuzz) * (1 + .05 * big))
    return c, .3 + .5 * th + (fuzz - .5) * .3, .92, 0


@surface(.5, .0012, 1024)
def rubber(n):
    g = u01(spectral(n, 1., 231, lo=60))
    d = u01(spectral(n, 2.4, 232))
    s = scratches(n, 80, 233, .08)
    c = tint(rgb('#1b1c1e'), .8 + .4 * g)
    c = mix(c, rgb('#6a665d'), step(d, .6, .95) * .25 + s * .3)
    return c, .5 + (g - .5) * .3 - s * .2, .72 + .15 * (d - .5), 0


@surface(.5, .0008, 1024)
def plastic(n):
    """Office-equipment plastic. Tinted in the shader."""
    f1, f2, i = worley(*grid(n), 130, 130, 241)
    tex = step(f2 - f1, .05, .5)
    big = u01(spectral(n, 2.8, 242))
    s = scratches(n, 50, 243, .08)
    c = tint(rgb('#e6e2d6'), .94 + .06 * tex + .06 * (big - .5))
    c = mix(c, rgb('#8f8570'), step(big, .6, .95) * .2 + s * .3)
    return c, .4 + tex * .3 - s * .3, .5 + .12 * (big - .5) - tex * .05, 0


@surface(1.0, .012)
def char(n):
    """Burnt paper and what is under it. The cracks glow in the shader where height is low."""
    u, v = grid(n)
    w = spectral(n, 2.4, 251) * .02
    f1, f2, i = worley(u + w, v + w.T, 14, 14, 252)
    e = f2 - f1
    plate = step(e, .02, .16)
    f3, f4, j = worley(u - w, v + w, 60, 60, 253)
    ash = u01(spectral(n, 1.2, 254))
    c = ramp(np.clip(ash * .7 + i * .3, 0, 1), [(0, '#070707'), (.5, '#151413'), (.85, '#2a2725'), (1, '#57524c')])
    c = tint(c, .4 + .7 * plate)
    return c, .08 + plate * (.5 + .3 * i) + step(f4 - f3, 0, .3) * .1, .9 - .15 * (1 - ash), 0


@surface(1.0, .02)
def wax(n):
    """Sealing wax, poured and set."""
    u, v = grid(n)
    a = u01(spectral(n, 3.4, 261))
    d = u01(spectral(n, 2.6, 262, 1.6, .25))
    f1, f2, i = worley(u + d * .03, v, 9, 5, 263)
    drip = step(1 - f1, .4, .95)
    fine = u01(spectral(n, 1.4, 264))
    h = .2 + .45 * drip + .25 * a + .04 * fine
    c = ramp(np.clip(h + (d - .5) * .3, 0, 1), [(0, '#3a060a'), (.45, '#7c0f18'), (.8, '#a51822'), (1, '#c42a32')])
    return c, h, .2 + .18 * fine, 0


@surface(2.0, .001, 1024)
def hazard(n):
    c, h, r, m = paint.__wrapped__(n) if hasattr(paint, '__wrapped__') else paint(n)
    u, v = grid(n)
    s = step(np.abs(((u + v) * 4) % 1 - .5), .245, .255)
    c = c * np.where(s[..., None] > .5, rgb('#d9a92c'), rgb('#17181a'))
    return c, h, r, m



# ------------------------------------------------------------------ the red writing

DIGITS = {
    '0': [[(.5, .05), (.15, .3), (.15, .7), (.5, .95), (.85, .7), (.85, .3), (.5, .05)]],
    '1': [[(.3, .25), (.55, .05), (.5, .95)]],
    '2': [[(.15, .25), (.45, .05), (.8, .25), (.7, .5), (.15, .93), (.9, .9)]],
    '3': [[(.2, .1), (.75, .1), (.45, .42), (.82, .65), (.6, .95), (.15, .85)]],
    '4': [[(.65, .95), (.65, .05), (.12, .65), (.92, .62)]],
    '5': [[(.8, .06), (.25, .06), (.2, .45), (.7, .45), (.8, .75), (.5, .95), (.15, .87)]],
    '6': [[(.75, .08), (.3, .4), (.18, .75), (.5, .95), (.8, .75), (.55, .52), (.22, .68)]],
    '7': [[(.12, .08), (.88, .08), (.4, .95)], [(.3, .5), (.75, .48)]],
    '8': [[(.5, .5), (.2, .25), (.5, .05), (.8, .25), (.5, .5), (.15, .75), (.5, .95), (.85, .75), (.5, .5)]],
    '9': [[(.8, .3), (.45, .05), (.18, .3), (.45, .5), (.8, .3), (.72, .95)]],
    '.': [[(.45, .92), (.5, .95)]], ',': [[(.5, .85), (.35, 1.1)]], '-': [[(.15, .5), (.85, .47)]], '/': [[(.85, 0), (.15, 1)]], ' ': [],
}


def _curve(pts, m):
    p = np.array(pts, float)
    if len(p) < 3:
        t = np.linspace(0, 1, m)[:, None]
        return p[0] * (1 - t) + p[-1] * t
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, m // (len(p) - 1) + 2)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out)


def _pen(img, xy, width, press):
    n = img.shape[0]
    rad = int(np.ceil(width)) + 1
    oy, ox = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    for (x, y), p in zip(xy, press):
        ix, iy = int(np.floor(x)), int(np.floor(y))
        d = np.hypot(ox - (x - ix), oy - (y - iy))
        k = np.clip(width * (.55 + .45 * p) - d + .5, 0, 1)
        yy, xx = (oy + iy) % n, (ox + ix) % n
        img[yy, xx] = np.maximum(img[yy, xx], k)


def ink_writing(n):
    """r: rows of figures in a fast hand. g: runs and drips under them. b: slow noise for thresholds."""
    R = rng(301)
    w = np.zeros((n, n), F)
    y = .01
    while y < .985:
        size = R.choice([.018, .022, .026, .05], p=[.4, .3, .22, .08])
        x = R.random() * .05
        while x < .97:
            word = R.choice(['fig', 'fig', 'fig', 'scr', 'gap', 'strike'])
            if word == 'fig':
                s = ''.join(R.choice(list('0123456789'), R.integers(2, 7)))
                s = s[:-3] + ',' + s[-3:] if len(s) > 3 else s
                for ch in s:
                    sl = R.normal() * .05 - .12
                    for st in DIGITS[ch]:
                        c = _curve(st, 34)
                        c = c + R.normal(size=2) * .04
                        px = (x + (c[:, 0] * .55 - (c[:, 1] - .5) * sl) * size) * n
                        py = (y + c[:, 1] * size) * n
                        _pen(w, np.stack([px, py], 1), max(size * n * .05, 1.1), np.sin(np.linspace(.4, 2.9, len(px))))
                    x += size * (.62 if ch != ',' else .3)
                x += size * .5
            elif word == 'scr':
                L = size * R.uniform(2.5, 6)
                m = int(L * n / 1.4)
                t = np.linspace(0, 1, max(m, 8))
                f = R.uniform(1.6, 2.4) * L / size
                px = (x + t * L + np.cos(t * f * 6.28) * size * .16) * n
                py = (y + size * (.62 + .24 * np.sin(t * f * 6.28) * (.5 + .5 * np.sin(t * 9 + R.random() * 6)))) * n
                _pen(w, np.stack([px, py], 1), max(size * n * .04, 1.0), .5 + .5 * np.sin(t * f * 6.28))
                x += L + size * .4
            elif word == 'strike':
                L = size * R.uniform(3, 7)
                t = np.linspace(0, 1, int(L * n))
                px = (x - L * .8 + t * L) * n
                _pen(w, np.stack([px, (y + size * (.5 + .04 * np.sin(t * 7))) * n], 1), size * n * .06, np.sin(t * 3.1))
            else:
                x += size * R.uniform(1, 3)
        y += size * 1.35
    drip = np.zeros((n, n), F)
    for _ in range(260):
        x, y0 = R.random(2)
        L = R.uniform(.03, .22)
        t = np.linspace(0, 1, int(L * n))
        px = (x + np.cumsum(R.normal(size=len(t))) * .00012) * n
        _pen(drip, np.stack([px, (y0 + t * L) * n], 1), R.uniform(1.2, 3.4), 1 - t * .6)
    return w, blur(drip, .8), u01(spectral(n, 2.9, 302))


# ------------------------------------------------------------------ write

def save(name, rgba, colourspace):
    n = rgba.shape[0]
    im = bpy.data.images.new(name, n, n, alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(rgba, 0, 1)[::-1].astype(F).ravel())
    im.update()
    im.filepath_raw = os.path.join(OUT, name + '.webp')
    im.file_format = 'WEBP'
    im.save(quality=93)
    bpy.data.images.remove(im)


if __name__ == '__main__':
    if not ARGS or 'ink' in ARGS:
        r, g, b = ink_writing(N)
        save('ink', np.dstack([r, g, b, np.ones_like(r)]), 'Non-Color')
        q = [u01(spectral(512, be, 400 + i)) for i, be in enumerate((1.8, 2.4, 3.0))]
        save('noise', np.dstack(q + [np.ones((512, 512), F)]), 'Non-Color')
        print('tex ink, noise', flush=True)
    for name, (f, metres, depth, n, ao_k) in RECIPES.items():
        if ARGS and name not in ARGS:
            continue
        t = time.time()
        c, h, r, m = f(n)
        h = np.clip(h, 0, 1).astype(F)
        ones = np.ones((n, n), F)
        nx, ny, _ = normal(h, metres, depth)
        ao = cavity(h, n, ao_k)
        c = np.clip(c, 0, 1) * (.55 + .45 * ao)[..., None]
        a = np.dstack([srgb(c), .5 + .5 * np.clip(m * ones, 0, 1)])
        b = np.dstack([nx * .5 + .5, ny * .5 + .5, np.clip(r * ones, .04, 1), .5 + .5 * ao])
        if name in ('grate', 'char'):
            b[..., 3] = .5 + .5 * h
        save(name + '_a', a, 'sRGB')
        save(name + '_n', b, 'Non-Color')
        print('tex', name, n, round(time.time() - t, 1), 's', flush=True)
