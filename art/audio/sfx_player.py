"""The adjuster's own body, plus pickups and the interface."""
from dsp import *
from sfx import snd
from sfx_weapons import clack, click, crack, hiss, spring, blast


# ---- footsteps: heel, then toe, then whatever is on the floor

def step(i, heel, toe, dirt, gap=0.045, tilt=9):
    d = 0.24
    g = [1, 0.92, 1.05, 0.95, 1.0][i % 5]
    gap = gap * rnd(0.85, 1.2)
    x = mix(d, (heel, g), (toe, 0.65 * rnd(0.8, 1.2), gap), (dirt, 1.0))
    # leather and floor live in the middle; the thump is only a hint of weight
    return flt(x, ('hp', 85), ('hs', 420, 0.6, tilt))


@snd('step_stone', 5, loud=-24, fade=0.04)
def _(i):
    h = mix(0.16, (thump(0.16, 190 * rnd(0.93, 1.07), 78, 0.009, 0.022), 0.9), (unit(wood(0.16, 330 * rnd(0.9, 1.1), 0.01, 0.0004)), 0.5), (crack(0.03, 0.003, 900, 5500, 2), 0.4))
    t = mix(0.12, (unit(burst(0.12, 0.012, 700, 6000, -2)), 0.5), (thump(0.1, 160, 90, 0.008, 0.012), 0.4))
    s = unit(scatter(0.24, seg(0.24, [(0, 300), (0.05, 1500), (0.24, 100)]), paper_k(6, 1500, 6000, 0.0008), 1.6) * dec(0.24, 0.05)) * 0.16
    return step(i, h, t, s)


@snd('step_metal', 5, loud=-23, fade=0.05)
def _(i):
    f = 330 * [1, 1.09, 0.94, 1.04, 0.9][i]
    h = mix(0.22, (thump(0.16, 170, 80, 0.01, 0.025), 0.8), (unit(metal(0.22, f, 14, 0.055, 0.0005, 'plate', 0.05)), 0.55), (crack(0.02, 0.002, 1500, 7000, 2), 0.3))
    t = mix(0.18, (unit(metal(0.18, f * 1.31, 10, 0.04, 0.0006)), 0.6), (unit(burst(0.1, 0.008, 900, 7000)), 0.25))
    r = np.zeros(ns(0.24))
    for k in range(3):  # the grating rattles in its frame
        add(r, unit(metal(0.06, f * 4, 5, 0.012, 0.0001)), ns(0.03 + 0.028 * k + rnd(0, 0.01)), 0.08 / (k + 1))
    return step(i, h, t, r)


@snd('step_soft', 5, loud=-26, fade=0.05)
def _(i):
    h = mix(0.16, (thump(0.16, 130 * rnd(0.92, 1.08), 62, 0.012, 0.03), 1), (unit(burst(0.12, 0.018, 120, 1100, -3)), 0.5))
    t = unit(burst(0.12, 0.022, 300, 2600, -3, 0.004)) * 0.6
    s = unit(noise(0.24, -2, 700, 5000)) * swell(0.24, 0.06, 0.15) * 0.06
    return step(i, h, t, s, 0.055)


@snd('step_paper', 5, loud=-24, fade=0.05)
def _(i):
    h = mix(0.16, (thump(0.16, 140, 70, 0.012, 0.025), 0.75), (unit(burst(0.1, 0.012, 200, 1800, -2)), 0.4))
    c1 = unit(paper(0.24, seg(0.24, [(0, 3500), (0.03, 1400), (0.07, 2600), (0.24, 80)]), dec(0.24, 0.06), 1100 * rnd(0.85, 1.2), 7500, 0.0014)) * 0.6
    sl = unit(sweepf(noise(0.12, 0, 900, 9000), 'bp', seg(0.12, [(0, 2000), (0.12, rnd(3500, 5000))], log=True), 1.5)) * swell(0.12, 0.03, 0.08) * 0.25
    return step(i, h, sl, c1)


@snd('step_wood', 5, loud=-24, fade=0.05)
def _(i):
    f = 165 * [1, 1.08, 0.93, 1.03, 0.97][i]
    h = mix(0.2, (unit(wood(0.2, f, 0.035, 0.0009)), 0.9), (thump(0.16, 170, 85, 0.01, 0.025), 0.6), (crack(0.02, 0.002, 900, 4500, 2), 0.25))
    t = unit(wood(0.15, f * 1.6, 0.018, 0.0008)) * 0.6
    return step(i, h, t, np.zeros(8))


@snd('step_water', 4, loud=-22, fade=0.06)
def _(i):
    d = 0.38
    spl = unit(sweepf(noise(d, -1, 250, 11000), 'bp', seg(d, [(0, 900), (0.05, 2600), (d, 1300)], log=True), 0.7)) * seg(d, [(0, 0), (0.006, 1), (0.05, 0.6), (0.2, 0.12), (d, 0)])
    dr = unit(bubbles(d, 34, 350, 2600, seg(d, [(0, 0.3), (0.05, 1), (d, 0.05)])))
    return mix(d, (thump(d, 150, 65, 0.014, 0.035), 0.8), (spl, 0.6), (dr, 0.4, 0.01), (unit(bubbles(0.2, 8, 140, 420)), 0.3, 0.04))


@snd('jump', 1, loud=-23, fade=0.05)
def _(i):
    d = 0.3
    br = throat(d, seg(d, [(0, 118), (d, 92)]), [(seg(d, [(0, 520), (d, 420)]), 140, 1), (1250, 220, 0.5), (2500, 400, 0.25)], 0.2, 1.6, 0.5) * swell(d, 0.03, 0.2)
    cl = unit(paper(d, 600, swell(d, 0.05, 0.18), 500, 3500)) * 0.25
    sc = unit(burst(0.08, 0.018, 500, 5000, -2, 0.002)) * 0.6
    return mix(d, (sc, 1), (unit(br), 0.28, 0.01), (cl, 1, 0.02), (thump(0.12, 150, 90, 0.01, 0.02), 0.5))


@snd('land', 2, loud=-19, fade=0.06)
def _(i):
    d = 0.36
    k = [1, 0.92][i]
    return room(mix(d, (body(d, 170 * k, 60 * k, 0.014, 0.05), 1), (unit(wood(d, 240 * k, 0.018, 0.0008)), 0.4), (unit(burst(d, 0.02, 300, 4500, -2)), 0.5), (unit(paper(0.2, 900, dec(0.2, 0.05), 600, 4500)), 0.18, 0.02),
                    (clack(1300 * k, 0.015, 500), 0.12, 0.03)), 0.15, 0.1)


@snd('dash', 2, loud=-17, fade=0.06)
def _(i):
    d = 0.36
    f = seg(d, [(0, 500), (0.06, [2700, 2350][i]), (d, 480)], log=True)
    w = unit(sweepf(noise(d, -1, 120, 14000), 'bp', f, 0.9)) * seg(d, [(0, 0), (0.025, 1), (0.1, 0.7), (d, 0)])
    lo = unit(sweepf(noise(d, -3, 40, 700), 'bp', f * 0.12, 1.2)) * seg(d, [(0, 0), (0.03, 1), (d, 0)])
    pg = unit(paper(d, 1500, seg(d, [(0, 0), (0.04, 1), (0.2, 0.2), (d, 0)]), 1800, 8000)) * 0.25
    return mix(d, (w, 0.8), (lo, 0.9), (pg, 0.6), (thump(0.15, 220, 80, 0.015, 0.03), 0.6), (crack(0.03, 0.004, 800, 6000, 2), 0.25))


@snd('hurt', 4, loud=-15, squash=6, fade=0.08)
def _(i):
    d = 0.42
    f0 = [150, 138, 162, 128][i]
    F1 = [640, 560, 700, 600][i]
    v = throat(d, seg(d, [(0, f0 * 1.25), (0.05, f0 * 1.1), (d, f0 * 0.6)]), [(seg(d, [(0, F1), (d, F1 * 0.7)]), 130, 1), (seg(d, [(0, 1250), (d, 1000)]), 180, 0.6), (2500, 320, 0.35), (3500, 400, 0.15)], 0.5, 1.1, 0.7) * seg(d, [(0, 0), (0.012, 1), (0.09, 0.8), (0.24, 0.25), (d, 0)])
    hit = body(d, 230, 72, 0.012, 0.045, 0.8)
    sl = unit(burst(d, 0.014, 500, 6000, -1.5))
    return glue(mix(d, (hit, 1), (sl, 0.8), (unit(v), 0.6, 0.02), (unit(paper(0.1, 3000, dec(0.1, 0.02))), 0.25)), 0.5, 0.8, 1.5, 2.6, 170, 3)


@snd('low_health_loop', 1, loud=-22, loop=True)
def _(i):
    d = 1.8
    y = np.zeros(ns(d))
    for b in range(2):
        for at, g, f in ((0.0, 1, 54), (0.24, 0.72, 62)):
            h = body(0.4, f * 2.1, f, 0.02, 0.07, 0.35, 1.6, 0.006) + 0.3 * unit(flt(burst(0.4, 0.02, 60, 400, -3, 0.006), ('lp', 300)))
            add(y, h, ns(b * 0.9 + at + 0.02), g, circ=True)
    # blood in the ears: almost nothing, only there between the beats
    r = unit(flt(noise(d, -2, 200, 3000), ('bp', 700, 0.8), circ=True)) * (0.6 + 0.4 * sine(2 / d, d))
    return flt(y, ('pk', 140, 1, 6), circ=True) + 0.05 * r


@snd('recover', 1, loud=-21, fade=0.05)
def _(i):
    # Heard hundreds of times: two soft bar tones a fifth apart with a key tick in
    # front, and nothing sharp above 6 kHz.
    d = 0.24
    def bar(f, t):
        return modes(t, [f, f * 2, f * 3.99], [0.06, 0.035, 0.012], [1, 0.25, 0.12], 0.0007, ph=0)
    x = mix(d, (bar(mtof(81), 0.2), 0.7), (bar(mtof(88), 0.18), 0.9, 0.045), (unit(burst(0.02, 0.002, 1500, 6000)), 0.16), (modes(0.05, [660], 0.008, 1, 0.0004), 0.3))
    return flt(x, ('lp', 6500))


@snd('settle', 1, loud=-17, fade=0.08)
def _(i):
    d = 0.42
    x = mix(d, (body(d, 175, 58, 0.014, 0.05, 0.5), 1), (unit(wood(d, 140, 0.04, 0.0015)), 0.6), (unit(flt(burst(d, 0.02, 150, 1500, -2), ('pk', 520, 1.5, 8))), 0.55),
            (unit(paper(0.12, 1800, dec(0.12, 0.025), 700, 4000)), 0.16), (metal(0.3, 360, 7, 0.06, 0.0012), 0.1))
    return room(flt(x, ('hp', 55), ('hs', 260, 0.6, 7), ('lp', 3200)), 0.22, 0.14, 0.1)


@snd('death', 1, loud=-12, squash=6, fade=0.5)
def _(i):
    d = 2.5
    fall = body(0.6, 180, 50, 0.02, 0.09, 0.8)
    v = throat(1.2, seg(1.2, [(0, 150), (0.2, 120), (1.2, 58)]), [(seg(1.2, [(0, 620), (1.2, 380)]), 130, 1), (seg(1.2, [(0, 1200), (1.2, 850)]), 190, 0.5), (2400, 350, 0.2)], 0.6, 1.6, 0.6) * seg(1.2, [(0, 0), (0.02, 1), (0.4, 0.5), (1.2, 0)])
    pw = sweepf(saw(seg(d, [(0, 116), (0.4, 104), (d, 30)], log=True)) + saw(seg(d, [(0, 174), (0.4, 157), (d, 44)], log=True)), 'lp', seg(d, [(0, 1600), (d, 110)], log=True), 1.2) * dec(d, 1.0, 0.03)
    pg = unit(paper(1.8, seg(1.8, [(0, 2500), (0.5, 900), (1.8, 40)]), swell(1.8, 0.2, 1.4), 1200, 7000)) * 0.3
    x = mix(d, (fall, 1), (unit(v), 0.42, 0.02), (body(0.5, 140, 46, 0.02, 0.08, 0.9), 0.9, 0.62), (unit(burst(0.3, 0.04, 200, 3500, -2)), 0.35, 0.62), (unit(pw), 0.42), (pg, 0.7, 0.55), (modes(d, [48, 72.3], 0.8, 1, 0.004), 0.4, 0.62))
    return room(glue(x, 0.55, 0.75, 1.6, 2.5, 150, 3), 0.9, 0.2, 0.2, 0.02, tail=0.1)


# ---- pickups

def bellk(f, t, bright=1.0):
    return modes(t, [f, f * 2.0, f * 3.01, f * 4.2, f * 5.43], np.array([0.3, 0.2, 0.12, 0.06, 0.03]) * t, np.array([1, 0.45, 0.3 * bright, 0.18 * bright, 0.1 * bright]), 0.0003, ph=0)


@snd('pickup_ammo', 1, loud=-19, fade=0.05)
def _(i):
    d = 0.32
    y = np.zeros(ns(d))
    for k in range(7):
        add(y, unit(metal(0.06, rnd(2200, 4800), 6, 0.012, 0.00006, 'bar')), ns(0.006 + k * 0.011 + rnd(0, 0.006)), rnd(0.1, 0.3))
    return room(mix(d, (clack(980, 0.02, 300), 0.8), (y, 1), (clack(1500, 0.014, 430), 0.9, 0.105), (thump(0.1, 210, 110, 0.01, 0.018), 0.6, 0.105), (bellk(mtof(76), 0.18, 0.4), 0.16, 0.105)), 0.14, 0.1)


@snd('pickup_health', 1, loud=-19, fade=0.1)
def _(i):
    d = 0.55
    x = mix(d, (unit(tear(0.06, 700, dec(0.06, 0.03))), 0.18), (bellk(mtof(69), 0.4, 0.5), 0.55, 0.02), (bellk(mtof(73), 0.4, 0.5), 0.55, 0.085), (bellk(mtof(76), 0.42, 0.5), 0.7, 0.15), (thump(0.1, 180, 95, 0.012, 0.02), 0.4))
    return room(flt(x, ('lp', 7000)), 0.4, 0.15, 0.5)


@snd('pickup_armor', 1, loud=-18, fade=0.1)
def _(i):
    d = 0.6
    x = mix(d, (clack(560, 0.04, 200), 1), (clack(720, 0.04, 240), 0.8, 0.09), (body(0.2, 190, 80, 0.012, 0.03), 0.8, 0.09), (bellk(mtof(57), 0.5, 1), 0.5, 0.095), (bellk(mtof(64), 0.5, 1), 0.5, 0.1), (unit(paper(0.15, 900, dec(0.15, 0.05), 600, 3000)), 0.15))
    return room(drive(unit(x), 1.4), 0.4, 0.16, 0.4)


@snd('pickup_weapon', 1, loud=-14, squash=6, fade=0.3)
def _(i):
    # Lifted off its rack, seated, and the company salutes it.
    d = 1.25
    br = np.zeros(ns(d))
    for m, g, at in ((45, 1, 0.16), (52, 0.8, 0.16), (57, 0.8, 0.16), (45, 1, 0.34), (57, 0.9, 0.34), (61, 0.8, 0.34), (64, 0.9, 0.34)):
        L = 0.17 if at < 0.3 else 0.85
        f = mtof(m) * seg(L, [(0, 0.985), (0.03, 1), (L, 1)])
        v = saw(f) + 0.7 * saw(f * 1.004, ph=0.3) + 0.5 * saw(f * 0.997, ph=0.6)
        v = sweepf(v, 'lp', seg(L, [(0, 500), (0.05, 3600), (L, 900 if L > 0.3 else 2000)], log=True), 0.9) * swell(L, 0.012, L * 0.75 if L > 0.3 else 0.05, 1)
        add(br, v, ns(at), g * 0.25)
    x = mix(d, (clack(700, 0.03, 220), 0.7), (clack(980, 0.03, 300), 0.8, 0.075), (body(0.3, 200, 70, 0.015, 0.05), 0.9, 0.16), (body(0.5, 210, 60, 0.018, 0.09), 1, 0.34), (clack(620, 0.05, 210), 0.7, 0.34),
            (unit(br), 0.8), (bellk(mtof(81), 0.7), 0.14, 0.345), (unit(burst(0.3, 0.05, 1500, 12000)), 0.14, 0.34))
    return room(glue(x, 0.5, 0.8, 1.4, 2.2, 150, 2), 0.7, 0.2, 0.45, 0.02)


@snd('pickup_key', 1, loud=-18, fade=0.15)
def _(i):
    d = 0.75
    j = np.zeros(ns(d))
    for k in range(9):
        add(j, unit(metal(0.2, lrnd(2600, 6200), 6, 0.05, 0.00004, 'bar')), ns(0.02 * k + rnd(0, 0.014)), rnd(0.05, 0.18))
    return room(mix(d, (j, 1), (bellk(mtof(74), 0.6), 0.5, 0.07), (bellk(mtof(81), 0.6), 0.6, 0.17), (clack(1200, 0.015, 420), 0.4)), 0.5, 0.15, 0.6)


@snd('pickup_big', 1, loud=-14, squash=6, fade=0.4)
def _(i):
    d = 1.5
    x = np.zeros(ns(d))
    for k, m in enumerate((57, 61, 64, 69, 73, 76, 81)):
        add(x, bellk(mtof(m), 1.1), ns(0.055 * k), 0.4 + 0.05 * k)
    ch = sum(saw(np.full(ns(d), mtof(m) * r)) for m in (45, 52, 57, 61, 64) for r in (0.996, 1.004))
    ch = sweepf(ch, 'lp', seg(d, [(0, 250), (0.38, 4200), (d, 400)], log=True), 1) * swell(d, 0.36, 1.0, 1.4)
    r = unit(sweepf(noise(d, 0, 500, 14000), 'bp', seg(d, [(0, 900), (0.4, 7000), (d, 5000)], log=True), 1.2)) * swell(d, 0.38, 0.9, 2)
    return room(glue(mix(d, (unit(x), 0.6), (unit(ch), 0.55), (r, 0.12), (body(0.6, 170, 55, 0.02, 0.1), 0.8, 0.385), (clack(600, 0.05), 0.4, 0.385)), 0.45, 0.8, 1.3, 1.8, 150, 0), 0.9, 0.22, 0.5, 0.02, tail=0.2)


@snd('secret', 1, loud=-19, fade=0.4)
def _(i):
    # The first four notes of the hold music, on a music box that has been in a drawer.
    d = 2.0
    y = np.zeros(ns(d))
    for k, (m, at) in enumerate(((76, 0), (74, 0.2), (71, 0.4), (67, 0.6), (69, 0.95))):
        add(y, bellk(mtof(m) * 2 ** (R.normal(0, 5) / 1200), 1.1, 0.7), ns(at), [0.7, 0.6, 0.65, 0.7, 0.85][k])
        add(y, unit(burst(0.02, 0.0015, 2500, 8000)), ns(at), 0.05)
    return room(y, 1.1, 0.35, 0.5, 0.03, tail=0.0)


# ---- interface

@snd('ui_move', 1, loud=-30, fade=0.01)
def _(i):
    return mix(0.06, (modes(0.06, [1250, 2300], [0.006, 0.004], [1, 0.4], 0.0002), 1), (unit(burst(0.02, 0.002, 1500, 7000)), 0.25))


@snd('ui_ok', 1, loud=-23, fade=0.03)
def _(i):
    d = 0.17
    return room(mix(d, (clack(1350, 0.012, 430), 0.9), (thump(0.08, 230, 115, 0.008, 0.016), 0.7), (modes(d, [mtof(81), mtof(88)], [0.045, 0.03], [0.4, 0.3], 0.0004), 0.6, 0.012), (clack(1900, 0.008, 600), 0.4, 0.055)), 0.1, 0.08)


@snd('ui_back', 1, loud=-25, fade=0.03)
def _(i):
    d = 0.16
    return mix(d, (clack(900, 0.012, 320), 0.8), (modes(d, [mtof(69), mtof(76)], [0.04, 0.025], [0.5, 0.2], 0.0005), 0.5, 0.004), (thump(0.08, 180, 90, 0.01, 0.018), 0.6), (unit(paper(0.06, 1200, dec(0.06, 0.02), 1200, 5000)), 0.1, 0.02))


@snd('ui_type', 4, loud=-25, fade=0.02)
def _(i):
    d = 0.12
    k = [1, 1.09, 0.93, 1.04][i]
    return mix(d, (unit(burst(0.03, 0.0025, 1500, 9000)), 0.6), (unit(metal(d, 1750 * k, 9, 0.016, 0.00008, 'bar')), 0.45), (unit(wood(d, 390 * k, 0.012, 0.0004)), 0.7), (thump(0.06, 230, 130, 0.006, 0.01), 0.4), (clack(2400 * k, 0.006, 700), 0.18, 0.048 * k))


@snd('ui_stamp', 1, loud=-15, squash=6, fade=0.06)
def _(i):
    from sfx_weapons import stamp
    return flt(stamp(1), ('hp', 70), ('hs', 5000, 0.7, -3))


@snd('checkpoint', 1, loud=-18, fade=0.3)
def _(i):
    # Filed: a drawer closes, a two-note bell.
    d = 1.1
    sl = unit(sweepf(noise(0.24, -1, 200, 6000), 'bp', seg(0.24, [(0, 500), (0.24, 1500)], log=True), 1.5)) * swell(0.24, 0.12, 0.04, 1.3)
    return room(mix(d, (sl, 0.25), (clack(480, 0.04, 170), 0.9, 0.225), (body(0.2, 170, 75, 0.012, 0.04), 0.8, 0.225), (bellk(mtof(69), 0.75, 0.6), 0.5, 0.3), (bellk(mtof(76), 0.75, 0.6), 0.55, 0.42)), 0.6, 0.18, 0.4)


@snd('phone_ring_loop', 1, loud=-15, loop=True, squash=5)
def _(i):
    # Two brass gongs and a clapper swinging between them 20 times a second.
    d = 4.0
    y = np.zeros(ns(d))
    g1 = modes(0.9, [1046, 2510, 2890, 4310, 5650, 7100], [0.3, 0.22, 0.2, 0.1, 0.07, 0.04], [0.8, 1, 0.5, 0.5, 0.3, 0.2], 0.00015)
    g2 = modes(0.9, [1318, 3080, 3510, 5120, 6630, 8200], [0.28, 0.2, 0.18, 0.1, 0.06, 0.04], [0.8, 1, 0.5, 0.5, 0.3, 0.2], 0.00015)
    tk = clack(2100, 0.004, 700)
    n = 80
    for k in range(n):
        at = ns(0.01 + 2.0 * k / n)
        a = min(1, 0.45 + k * 0.1) * rnd(0.85, 1.0)
        add(y, g1 if k % 2 else g2, at, 0.2 * a, circ=True)
        add(y, tk, at, 0.12 * a, circ=True)
    y = y + 0.04 * unit(conv(y, metal(0.2, 310, 9, 0.04, 0.001), circ=True))
    box = flt(y, ('pk', 480, 1.2, 5), ('hp', 250), ('lp', 9000), circ=True)
    return box


@snd('phone_pickup', 1, loud=-21, fade=0.05)
def _(i):
    d = 0.5
    ln = hum(60, d, [0.3, 0.2, 0.3, 0, 0.2]) + 1.0 * unit(noise(d, 0, 400, 3200))
    return mix(d, (clack(850, 0.014, 290), 0.9), (clack(1250, 0.012, 380), 0.7, 0.06), (modes(0.3, [1046, 2510], [0.08, 0.05], [0.4, 0.3], 0.0003), 0.14, 0.06), (unit(ln) * seg(d, [(0, 0), (0.16, 0), (0.17, 1), (0.35, 0.7), (d, 0)]), 0.11),
               (clack(2300, 0.004, 900), 0.4, 0.16))


@snd('phone_hangup', 1, loud=-19, fade=0.08)
def _(i):
    d = 0.5
    return mix(d, (clack(680, 0.02, 230), 1), (thump(0.12, 200, 95, 0.01, 0.022), 0.7), (clack(960, 0.016, 300), 0.7, 0.075), (modes(0.4, [1046, 1318, 2510, 3080], [0.16, 0.14, 0.09, 0.08], [0.5, 0.4, 0.4, 0.3], 0.0003), 0.2, 0.004), (clack(2300, 0.004, 900), 0.25, 0.12))


@snd('tube_arrive', 1, loud=-14, squash=6, fade=0.2)
def _(i):
    d = 1.75
    u = 1.1
    f = seg(u, [(0, 260), (u * 0.8, 900), (u, 1250)], log=True)
    w = unit(sweepf(noise(u, -1, 80, 9000), 'bp', f, 2.2)) * swell(u, 0.95, 0.03, 2.2)
    w2 = unit(sweepf(noise(u, -2, 60, 3000), 'bp', f * 0.33, 4)) * swell(u, 0.95, 0.03, 1.8)
    rt = np.zeros(ns(u))
    for k in range(15):  # rattling through the joints, closer and closer
        at = u * (1 - (1 - k / 15) ** 1.6) * 0.96
        add(rt, clack(rnd(1100, 1700), 0.008, 420), ns(at), 0.05 + 0.4 * (at / u) ** 2)
    x = mix(d, (w, 0.55), (w2, 0.5), (rt, 0.5), (body(0.4, 210, 68, 0.016, 0.06, 0.8), 1.2, u), (clack(640, 0.05, 190), 0.9, u), (unit(modes(0.5, [155, 465, 775, 1085], [0.1, 0.06, 0.04, 0.03], [1, 0.6, 0.4, 0.3], 0.0008)), 0.6, u),
            (hiss(0.45, 5200, 2400, 0.006, 0.09), 0.3, u + 0.01), (clack(900, 0.03, 260), 0.4, u + 0.13), (clack(900, 0.02, 260), 0.2, u + 0.21))
    return room(glue(x, 0.5, 0.8, 1.4, 2.2, 150, 1), 0.4, 0.14, 0.3)


@snd('clock_tick', 1, loud=-29, fade=0.02)
def _(i):
    return mix(0.14, (unit(modes(0.1, [2100, 3400, 5200], [0.006, 0.004, 0.003], [1, 0.7, 0.4], 0.0001)), 0.8), (unit(wood(0.12, 420, 0.014, 0.0005)), 0.5), (clack(2700, 0.004, 800), 0.2, 0.02))


@snd('pa_chime', 1, loud=-18, fade=0.6)
def _(i):
    # Three notes, a major triad that has been told to smile. The last is a quarter-tone low.
    d = 2.5
    y = np.zeros(ns(d))
    for m, at in ((72, 0), (76, 0.42), (66.55, 0.84)):
        f = mtof(m)
        t = 1.5
        v = modes(t, [f, f * 2.001, f * 3.0, f * 4.02], [0.55, 0.32, 0.18, 0.08], [1, 0.35, 0.16, 0.08], 0.0012, ph=0) * (1 + 0.12 * sine(5.1, t))
        add(y, v, ns(at), 0.8)
    y = flt(y, ('hp4', 330), ('lp4', 4600), ('pk', 1100, 1.0, 5), ('pk', 2600, 2, 4))
    y = drive(unit(y), 1.3)
    y = y + 0.006 * unit(noise(d, 0, 400, 4000)) * dec(d, 0.9, 0.01)
    s = np.zeros(ns(0.2))
    for t, g in ((0, 1), (0.047, 0.25), (0.093, 0.16), (0.151, 0.1)):
        s[min(len(s) - 1, ns(t))] = g
    return room(conv(y, s), 1.3, 0.2, 0.35, 0.04, tail=0.0)
