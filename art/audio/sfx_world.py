"""The building."""
from dsp import *
from sfx import snd
from sfx_weapons import clack, crack, hiss, blast, spring
from sfx_player import bellk
from sfx_enemies import servo, buzz, organ, gears, engine


def scrape(d, f0, f1, env, q=1.4, grit=600, circ=False):
    """Heavy thing sliding on a track: stick-slip noise through a resonance."""
    n = ns(d)
    s = noise(d, -2, 60, 9000) * (0.35 + 0.65 * lfo_noise(d, 38, 0, 1) ** 2)
    f = seg(d, [(0, f0), (d, f1)], log=True)
    y = unit(sweepf(s, 'bp', f, q, circ=circ)) if f0 != f1 else unit(flt(s, ('bp', f0, q), circ=circ))
    g = unit(scatter(d, grit, [metal(0.05, lrnd(500, 2600), 6, 0.006, 0.0001) for _ in range(6)], 1.6, circ))
    return (y + 0.35 * g) * env


def boom(d, f=50, tau=0.2, g=3):
    return body(d, f * 3.2, f, 0.03, tau, 1.0, g, 0.001)


# ---- doors

@snd('door_open', 1, loud=-19, fade=0.08)
def _(i):
    d = 0.95
    sl = scrape(0.7, 380, 900, swell(0.7, 0.08, 0.18, 1), 1.0, 300)
    m = servo(0.72, seg(0.72, [(0, 90), (0.12, 210), (0.6, 230), (0.72, 110)], log=True)) * swell(0.72, 0.04, 0.1, 1)
    return room(mix(d, (clack(820, 0.02, 230), 0.8), (hiss(0.3, 3800, 1800, 0.01, 0.07), 0.35, 0.015), (m, 0.3, 0.04), (sl, 0.55, 0.05), (clack(540, 0.04, 160), 0.8, 0.74), (body(0.2, 150, 70, 0.012, 0.03), 0.6, 0.74)), 0.3, 0.14)


@snd('door_close', 1, loud=-17.5, fade=0.1)
def _(i):
    d = 0.95
    sl = scrape(0.5, 950, 420, swell(0.5, 0.06, 0.03, 1), 1.0, 300)
    return room(mix(d, (sl, 0.5), (servo(0.5, seg(0.5, [(0, 120), (0.1, 240), (0.5, 210)], log=True)) * swell(0.5, 0.04, 0.02, 1), 0.28), (body(0.4, 170, 58, 0.015, 0.06, 0.8), 1.1, 0.5), (unit(metal(0.4, 260, 12, 0.08, 0.0006)), 0.45, 0.5), (clack(700, 0.03, 200), 0.8, 0.5), (clack(1050, 0.015, 340), 0.6, 0.6)), 0.4, 0.16)


@snd('door_locked', 1, loud=-18, fade=0.05)
def _(i):
    d = 0.5
    x = np.zeros(ns(d))
    for at, g in ((0, 1), (0.085, 0.75), (0.15, 0.85)):
        add(x, mix(0.2, (clack(900 * rnd(0.96, 1.04), 0.02, 260), 1), (unit(wood(0.2, 150, 0.03, 0.001)), 0.6), (unit(metal(0.2, 1900, 6, 0.02, 0.0001)), 0.25)), ns(at), g)
    return room(mix(d, (x, 1), (buzz(0.17, 88) * swell(0.17, 0.005, 0.02, 1), 0.4, 0.2)), 0.2, 0.14)


@snd('door_unlock', 1, loud=-17, fade=0.1)
def _(i):
    d = 0.75
    return room(mix(d, (clack(1300, 0.012, 420), 0.6), (servo(0.18, seg(0.18, [(0, 300), (0.18, 620)])) * swell(0.18, 0.02, 0.02, 1), 0.3, 0.05), (clack(620, 0.045, 190), 1, 0.25), (body(0.2, 180, 80, 0.012, 0.035), 0.8, 0.25), (bellk(mtof(76), 0.4, 0.6), 0.3, 0.28), (bellk(mtof(81), 0.42, 0.6), 0.35, 0.36), (hiss(0.3, 4500, 2300, 0.01, 0.06), 0.25, 0.27)), 0.3, 0.14)


# ---- lift, machinery

@snd('lift_loop', 1, loud=-25, loop=True)
def _(i):
    d = 3.0
    n = ns(d)
    m = flt(saw(np.full(n, 58.0)) + 0.8 * saw(np.full(n, 116 + 1 / 3)) + 0.5 * pulse(np.full(n, 29.0), pw=0.4), ('lp', 700), ('pk', 230, 2, 8), circ=True)
    g = 0.25 * sine(np.full(n, 640.0)) * (0.6 + 0.4 * sine(29, d))
    cab = unit(flt(noise(d, -4, 40, 1500), ('pk', 95, 2, 8), circ=True)) * (0.7 + 0.3 * sine(4 / 3, d))
    y = np.zeros(n)
    for k in range(4):  # rail joints
        add(y, clack(480, 0.03, 150), ns(0.2 + 0.75 * k), 0.4, circ=True)
        add(y, clack(520, 0.03, 160), ns(0.31 + 0.75 * k), 0.25, circ=True)
    return 0.7 * unit(m) + 0.12 * g + 0.5 * cab + 0.5 * y


@snd('lift_stop', 1, loud=-16, fade=0.2)
def _(i):
    d = 1.4
    m = servo(0.55, seg(0.55, [(0, 116), (0.55, 24)], log=True)) * seg(0.55, [(0, 0.8), (0.55, 0.3)])
    sq = sine(seg(0.4, [(0, 1450), (0.4, 1180)]) * (1 + 0.01 * sine(31, 0.4))) * swell(0.4, 0.05, 0.15, 1)
    return room(mix(d, (m, 0.45), (sq, 0.07, 0.12), (boom(0.8, 48, 0.12), 1.1, 0.5), (unit(metal(0.7, 210, 14, 0.14, 0.0008)), 0.5, 0.5), (clack(560, 0.04, 170), 0.7, 0.5), (clack(700, 0.03, 200), 0.5, 0.68), (hiss(0.6, 3200, 1200, 0.02, 0.14), 0.3, 0.62)), 0.6, 0.18, 0.25)


@snd('switch', 1, loud=-18, fade=0.05)
def _(i):
    return room(mix(0.3, (clack(780, 0.02, 260), 1), (body(0.12, 210, 100, 0.01, 0.02), 0.7), (clack(1200, 0.015, 380), 0.7, 0.07), (buzz(0.1, 120) * dec(0.1, 0.04), 0.14, 0.08)), 0.2, 0.14)


@snd('valve', 1, loud=-18, fade=0.15)
def _(i):
    d = 1.6
    x = np.zeros(ns(d))
    for k in range(3):
        f = [640, 720, 610][k]
        L = 0.34
        sq = np.tanh(2 * sine(seg(L, [(0, f), (L * 0.6, f * 1.25), (L, f * 1.1)]) * (1 + 0.02 * lfo_noise(L, 45, -1, 1)))) * swell(L, 0.06, 0.12, 1)
        add(x, flt(sq, ('pk', 1900, 2, 8)) * 0.12, ns(0.05 + 0.42 * k))
        add(x, scrape(L, 420, 620, swell(L, 0.05, 0.1, 1), 2, 700), ns(0.05 + 0.42 * k), 0.5)
        add(x, clack(560, 0.03, 180), ns(0.42 * k), 0.4)
    fl = unit(noise(0.9, -2, 80, 5000)) * swell(0.9, 0.5, 0.3, 1.5)
    return room(mix(d, (x, 1), (fl, 0.25, 0.7), (boom(0.4, 60, 0.07), 0.6, 1.26), (clack(500, 0.04, 150), 0.6, 1.26)), 0.5, 0.18, 0.3)


@snd('pump_loop', 1, loud=-23, loop=True)
def _(i):
    d = 2.4
    n = ns(d)
    y = np.zeros(n)
    for k in range(4):
        t = 0.6 * k
        add(y, body(0.4, 130, 52, 0.02, 0.09, 1.0, 2.5), ns(t + 0.02), 1, circ=True)
        add(y, clack(430, 0.035, 150), ns(t + 0.02), 0.4, circ=True)
        s = unit(sweepf(noise(0.3, -1, 150, 5000), 'bp', seg(0.3, [(0, 500), (0.3, 1500)], log=True), 1.6)) * swell(0.3, 0.12, 0.15, 1)
        add(y, s, ns(t + 0.25), 0.4, circ=True)
        add(y, clack(700, 0.02, 220), ns(t + 0.32), 0.25, circ=True)
        add(y, unit(bubbles(0.3, 14, 150, 700)), ns(t + 0.26), 0.25, circ=True)
    m = flt(saw(np.full(n, 50.0)) + 0.6 * saw(np.full(n, 100.0)), ('lp', 500), circ=True)
    return y + 0.22 * unit(m)


@snd('water_drain', 1, loud=-15, squash=6, fade=0.6)
def _(i):
    d = 6.0
    e = seg(d, [(0, 0), (0.25, 1), (3.6, 0.85), (5.1, 0.4), (d, 0)])
    rush = unit(sweepf(noise(d, -2, 40, 9000), 'lp', seg(d, [(0, 600), (0.5, 3000), (3.5, 1900), (d, 400)], log=True), 0.9)) * lfo_noise(d, 9, 0.6, 1)
    # the vortex: a throat of air that opens as the level falls
    vf = seg(d, [(0, 120), (3.0, 170), (4.6, 330), (5.6, 620), (d, 700)], log=True) * (1 + 0.12 * lfo_noise(d, 7, -1, 1))
    vor = unit(sweepf(noise(d, -2, 60, 5000), 'bp', vf, 6)) * seg(d, [(0, 0.1), (2.5, 0.4), (4.8, 1), (5.7, 0.7), (d, 0)])
    b = unit(bubbles(d, 420, 110, 1300, seg(d, [(0, 0.5), (3.5, 0.7), (4.8, 1.6), (5.7, 1), (d, 0.1)])))
    sl = throat(d, vf * 0.25, [(vf * 2, 120, 1), (vf * 4, 260, 0.5)], 0.9, 1.5, 0.8, 0.7, 0.08) * seg(d, [(0, 0), (3.8, 0.1), (4.9, 1), (5.6, 0.6), (d, 0)])
    return room(glue(mix(d, (rush * e, 1), (vor, 0.6), (b, 0.6), (unit(sl), 0.4), (boom(0.8, 42, 0.18), 0.7), (clack(420, 0.05, 140), 0.4)), 0.5, 0.75, 1.3, 1.8, 150, 2), 0.8, 0.18, 0.2, 0.03, tail=0.0)


@snd('water_splash', 2, loud=-17, fade=0.2)
def _(i):
    d = 1.0
    k = [1, 0.85][i]
    s = unit(sweepf(noise(d, -1, 150, 12000), 'bp', seg(d, [(0, 500 * k), (0.08, 2600 * k), (0.4, 3400), (d, 1500)], log=True), 0.6)) * seg(d, [(0, 0), (0.012, 1), (0.12, 0.6), (0.4, 0.18), (d, 0)])
    return drive(mix(d, (s, 0.8), (body(0.4, 140 * k, 50, 0.025, 0.06, 1), 0.9), (unit(bubbles(d, 90, 180, 2400, seg(d, [(0, 0.2), (0.1, 1), (0.5, 0.4), (d, 0.02)]))), 0.7, 0.03), (bubble(130 * k, 0.06, 1.8), 0.6, 0.09)), 1.6)


# ---- the archive

@snd('shelf_move_loop', 1, loud=-19, loop=True)
def _(i):
    d = 3.0
    n = ns(d)
    rum = unit(flt(noise(d, -5, 28, 700), ('pk', 62, 2, 8), circ=True)) * lfo_noise(d, 9, 0.6, 1)
    wh = scrape(d, 310, 310, 1.0, 1.2, 900, True)
    sq = np.zeros(n)
    for at, f in ((0.3, 880), (1.35, 760), (2.2, 940)):
        L = 0.5
        v = np.tanh(3 * sine(f * (1 + 0.025 * lfo_noise(L, 30, -1, 1)) * seg(L, [(0, 0.95), (L, 1.04)]))) * swell(L, 0.15, 0.25, 1)
        add(sq, flt(v, ('bp', f * 2.6, 2)), ns(at), 1, circ=True)
    y = np.zeros(n)
    for k in range(10):
        t = 0.3 * k
        add(y, mix(0.35, (body(0.3, 120, 56, 0.015, 0.05, 1), 1), (unit(metal(0.3, 190, 14, 0.07, 0.0007)), 0.5), (clack(620, 0.02, 200), 0.3)), ns(t + 0.02), 0.8 if k % 2 else 0.6, circ=True)
        add(y, clack(1500, 0.008, 500), ns(t + 0.17), 0.12, circ=True)
    m = flt(saw(np.full(n, 40.0)) + saw(np.full(n, 40 + 1 / 3)), ('lp', 420), circ=True)
    return flt(0.7 * rum + 0.45 * wh + 0.1 * unit(sq) + 0.8 * y + 0.35 * unit(m), ('hs', 500, 0.6, 4), circ=True)


@snd('shelf_stop', 1, loud=-13, squash=6, fade=0.3)
def _(i):
    d = 1.5
    y = np.zeros(ns(d))
    for k in range(12):
        add(y, unit(metal(0.3, lrnd(260, 1500), 9, 0.06, 0.0003)), ns(0.03 + 0.55 * (k / 12) ** 1.5 + rnd(0, 0.03)), 0.45 * np.exp(-k / 5))
    return room(glue(mix(d, (boom(1.0, 44, 0.15), 1.2), (unit(metal(d, 135, 18, 0.25, 0.0008)), 0.7), (clack(420, 0.05, 130), 0.8), (y, 0.6), (unit(paper(0.6, seg(0.6, [(0, 2500), (0.6, 60)]), dec(0.6, 0.15))), 0.2, 0.03)), 0.58, 0.82, 1.7, 3.5, 150, 5), 0.9, 0.22, 0.3, 0.03, tail=0.1)


@snd('shutter', 1, loud=-15, squash=6, fade=0.2)
def _(i):
    d = 1.35
    y = np.zeros(ns(d))
    n = 26
    for k in range(n):
        t = 0.95 * (k / n) ** 0.72
        add(y, mix(0.12, (unit(metal(0.12, 420 * rnd(0.93, 1.07), 12, 0.02, 0.0002)), 1), (unit(burst(0.05, 0.004, 900, 9000)), 0.35)), ns(t), 0.4 + 0.4 * k / n)
    return room(glue(mix(d, (y, 0.7), (scrape(0.95, 600, 850, swell(0.95, 0.1, 0.05, 1), 0.9, 900), 0.35), (boom(0.5, 60, 0.09), 1.1, 0.96), (unit(metal(0.4, 260, 16, 0.12, 0.0004)), 0.7, 0.96), (clack(700, 0.03, 220), 0.6, 1.06)), 0.5, 0.82, 1.5, 2.6, 170, 3), 0.6, 0.18, 0.4)


@snd('power_down', 1, loud=-11, squash=7, fade=0.5)
def _(i):
    # 11:58. Contactors drop out floor by floor, every motor in the building runs
    # down together, and then the last relay lets go in the dark.
    d = 2.5
    dn = seg(d, [(0, 1), (0.25, 0.97), (1.6, 0.22), (d, 0.09)], log=True)
    x = np.zeros(ns(d))
    for f, a in ((120, 1), (180.4, 0.7), (240.9, 0.55), (59.6, 0.9), (481, 0.25), (737, 0.16), (1210, 0.09)):
        x += a * saw(f * dn, ph=rnd(0, 1))
    x = sweepf(x, 'lp', seg(d, [(0, 5200), (0.3, 3800), (1.5, 500), (d, 90)], log=True), 1.3)
    x = unit(x) * seg(d, [(0, 0.8), (0.3, 1), (1.6, 0.75), (2.3, 0.15), (d, 0)])
    air = unit(sweepf(noise(d, -2, 50, 9000), 'lp', seg(d, [(0, 5000), (1.8, 260), (d, 120)], log=True), 0.9)) * seg(d, [(0, 0.8), (1.8, 0.35), (d, 0)])
    y = np.zeros(ns(d))
    for t, g, f in ((0, 1.2, 420), (0.21, 0.9, 480), (0.4, 0.75, 540), (0.57, 0.6, 610), (0.72, 0.5, 690)):
        add(y, mix(0.9, (boom(0.8, f * 0.115, 0.13), 1), (clack(f, 0.045, f * 0.32), 0.9), (crack(0.05, 0.006, 800, 9000), 0.5)), ns(t), g)
    arc = scatter(0.35, seg(0.35, [(0, 5000), (0.35, 50)]), [burst(0.004, 0.0004, 2500, 14000) for _ in range(5)], 1.4)
    last = clack(1150, 0.015, 380)
    z = glue(mix(d, (x, 0.85), (air, 0.35), (y, 1), (unit(arc), 0.35, 0.005)), 0.55, 0.8, 1.6, 2.8, 150, 3)
    z = mix(d, (z, 1), (last, 0.35, 2.12))
    return room(z, 1.3, 0.24, 0.3, 0.04, tail=0.0)


@snd('alarm_loop', 1, loud=-17, loop=True)
def _(i):
    d = 2.0
    n = ns(d)
    f = np.where((tt(d) % 1.0) < 0.5, 622.25, 466.0)
    x = np.tanh(3 * (sine(f) + 0.5 * sine(f * 2) + 0.35 * sine(f * 3.0)))
    g = np.minimum(1, np.minimum((tt(d) % 0.5) / 0.02, (0.5 - (tt(d) % 0.5)) / 0.03))
    x = flt(x * g, ('hp', 350), ('pk', 1250, 2, 9), ('pk', 2800, 3, 6), ('lp4', 4800), circ=True)
    x = x * (1 + 0.15 * sine(14, d))
    return x + 0.35 * conv(x, space(0.8, 0.4, 0.03, 10, 0.05), circ=True)


@snd('glass_break', 3, loud=-14, squash=6, fade=0.2)
def _(i):
    d = [1.2, 1.05, 1.35][i]
    y = np.zeros(ns(d))
    for k in range(46):
        t = 0.004 + R.exponential(0.11) if k < 28 else 0.2 + R.exponential(0.2)
        f = lrnd(1700, 8500)
        add(y, unit(glass(0.35, f, 9, 0.05 * (3000 / f) ** 0.3)), ns(t), rnd(0.08, 0.6) * np.exp(-t * 1.6))
    sh = scatter(d, seg(d, [(0, 7000), (0.1, 2200), (d, 40)]), [glass(0.02, lrnd(3000, 9000), 5, 0.004) for _ in range(8)], 1.5) * dec(d, 0.2, 0.001)
    return room(drive(mix(d, (crack(0.06, 0.008, 1200, 14000, 5), 0.9), (unit(y), 0.8), (unit(sh), 0.5), (body(0.2, 260, 110, 0.01, 0.025), 0.6), (unit(glass(d, [1500, 1850, 1250][i], 14, 0.12)), 0.4)), 1.8), 0.35, 0.12, 0.8)


@snd('steam_loop', 1, loud=-23, loop=True)
def _(i):
    d = 2.0
    n = unit(flt(noise(d, 1, 500, 16000), ('pk', 4200, 1.2, 7), ('pk', 7600, 2, 5), circ=True)) * lfo_noise(d, 22, 0.75, 1)
    lo = unit(flt(noise(d, -2, 100, 1500), ('bp', 420, 1), circ=True))
    wt = sine(2850 + 25 * sine(3, d)) * lfo_noise(d, 6, 0, 1) * 0.05
    return n + 0.3 * lo + wt


@snd('electric_loop', 1, loud=-22, loop=True)
def _(i):
    d = 2.0
    n = ns(d)
    h = np.tanh(2.5 * unit(hum(60, d, [0.4, 1, 0.3, 0.7, 0.2, 0.5, 0.2, 0.4, 0.1, 0.3])))
    gate = np.clip(lfo_noise(d, 9, -0.8, 1), 0, 1) ** 0.6
    arc = scatter(d, 5200 * gate + 40, [burst(0.004, rnd(0.0002, 0.0007), 1800, 16000) for _ in range(6)], 1.4, True) * (0.4 + 0.6 * np.abs(sine(60, d)))
    bz = flt(np.sign(sine(120, d)) * gate, ('bp', 2300, 1.2), circ=True)
    return 0.4 * h + 0.55 * unit(arc) + 0.2 * unit(bz)


@snd('thunder', 3, loud=-14, squash=6, fade=1.2)
def _(i):
    d = [4.2, 5.0, 3.6][i]
    y = np.zeros(ns(d))
    near = [0.9, 0.35, 0.0][i]
    n = [9, 12, 7][i]
    for k in range(n):
        t = 0.02 + (d - 2.2) * (k / n) ** 1.3 + rnd(0, 0.15)
        L = min(d - t, rnd(1.2, 2.2))
        f1 = lrnd(500, 2200) * (0.6 + near) * np.exp(-t * 0.5)
        add(y, blast(L, max(f1, 160), 70, L * 0.5, rnd(0.2, 0.5), 2.5, -4), ns(t), rnd(0.4, 1) * np.exp(-t * 0.45))
    ro = unit(flt(noise(d, -6, 24, 400), ('lp', 180))) * lfo_noise(d, 5, 0.25, 1) * swell(d, 0.3, d * 0.75, 1.3)
    x = mix(d, (unit(y), 1), (ro, 0.8))
    if near:
        z = np.zeros(ns(0.5))
        for k in range(16):
            add(z, crack(0.05, 0.004, 900, 13000, 4), ns(R.exponential(0.07)), rnd(0.2, 1))
        x = mix(d, (x, 1), (unit(z), 0.7 * near))
    return room(drive(unit(flt(x, ('hs', 300, 0.6, 5))), 2.0), 2.2, 0.35, 0.1, 0.12, tail=0.0)


@snd('machine_loop', 1, loud=-22, loop=True)
def _(i):
    # The calculating engine: a wheel the size of a house, carry levers, and
    # somewhere inside it a very large number being added to.
    d = 4.0
    n = ns(d)
    dr = np.tanh(2 * unit(sum(a * sine(f, d) for f, a in ((32.75, 1), (49, 0.7), (65.5, 0.6), (98.25, 0.4), (131, 0.25)))))
    y = np.zeros(n)
    for k in range(8):
        add(y, mix(0.6, (body(0.5, 100, 38, 0.03, 0.1, 1, 3), 1), (unit(metal(0.5, 95, 16, 0.12, 0.0015)), 0.5)), ns(0.5 * k + 0.02), [1, 0.5, 0.7, 0.5][k % 4], circ=True)
        for c in range(6):  # the carry ripples through the digits
            add(y, clack(720 + 60 * c, 0.012, 260), ns(0.5 * k + 0.25 + 0.022 * c), 0.16 + 0.03 * c, circ=True)
    for k in range(32):
        add(y, clack(1650 if k % 4 else 1350, 0.006, 520), ns(k * 0.125), 0.09, circ=True)
    air = unit(flt(noise(d, -3, 60, 4000), ('bp', 380, 0.8), circ=True)) * (0.5 + 0.5 * sine(0.5, d))
    return flt(0.5 * dr + 0.8 * y + 0.3 * air, ('hs', 220, 0.6, 7), circ=True)


@snd('pages_loop', 1, loud=-24, loop=True)
def _(i):
    d = 4.0
    n = ns(d)
    y = np.zeros(n)
    for k in range(120):
        L = rnd(0.09, 0.22)
        f = lrnd(1800, 5200)
        fl = unit(sweepf(noise(L, 0, 700, 13000), 'bp', seg(L, [(0, f * 0.6), (L * 0.6, f * 1.3), (L, f)], log=True), 1.2)) * swell(L, L * 0.55, L * 0.3, 1.5)
        add(y, fl, R.integers(0, n), rnd(0.15, 1) ** 2, circ=True)
        if k % 4 == 0:
            add(y, unit(burst(0.02, 0.0018, 1500, 9000)), R.integers(0, n), rnd(0.1, 0.4), circ=True)
    bed = unit(flt(noise(d, -1, 600, 9000), ('bp', 2600, 0.7), circ=True)) * lfo_noise(d, 14, 0.2, 1)
    return y + 0.35 * bed + 0.3 * unit(paper(d, 260, None, 1500, 7000, circ=True))


@snd('collapse', 1, loud=-10, squash=8, fade=1.5)
def _(i):
    d = 8.0
    y = np.zeros(ns(d))
    e = seg(d, [(0, 0.3), (0.8, 0.6), (2.0, 1), (4.6, 0.9), (6.2, 0.3), (d, 0.02)])
    # it groans first
    for t, f in ((0.0, 72), (0.7, 58), (1.7, 90)):
        L = 1.8
        s = saw(f * seg(L, [(0, 1), (L, 0.7)]) * (1 + 0.05 * lfo_noise(L, 16, -1, 1)))
        s = sweepf(np.tanh(2 * s), 'bp', seg(L, [(0, 420), (L, 900)], log=True), 3) * swell(L, 0.4, 0.8, 1)
        add(y, unit(s), ns(t), 0.35)
    for k in range(34):
        t = 1.0 + 5.2 * R.beta(1.6, 2.2)
        big = R.random() < 0.35
        L = 1.4 if big else 0.7
        add(y, mix(L, (boom(L, rnd(36, 60) if big else rnd(60, 95), 0.2 if big else 0.08), 1), (blast(L, lrnd(2500, 9000), 140, 0.2, 0.15 if big else 0.07, 4), 0.8)), ns(t), rnd(0.3, 1) * (1 if big else 0.6))
    for k in range(110):
        t = 0.6 + 6.0 * R.beta(1.7, 2.0)
        r = R.random()
        p = metal(0.6, lrnd(180, 1800), 9, 0.1, 0.0002) if r < 0.35 else wood(0.3, lrnd(130, 600), 0.04) if r < 0.75 else glass(0.4, lrnd(1800, 5000), 9, 0.06)
        add(y, unit(p), ns(t), rnd(0.05, 0.45))
    rub = unit(noise(d, -4, 26, 2500)) * lfo_noise(d, 11, 0.5, 1) * e
    gr = unit(scatter(d, 2600 * e, [modes(0.02, [lrnd(400, 3500)], rnd(0.001, 0.004), 1, 0.00005) for _ in range(10)], 1.4)) * e
    pg = unit(paper(d, seg(d, [(0, 50), (2, 1800), (6, 2600), (d, 100)]), seg(d, [(0, 0), (2, 0.6), (6, 1), (d, 0.05)])))
    return room(glue(mix(d, (y, 0.8), (rub, 0.6), (gr, 0.35), (pg, 0.16)), 0.6, 0.8, 1.8, 4, 150, 4), 1.8, 0.22, 0.25, 0.05, tail=0.0)


@snd('table_split', 1, loud=-10.5, squash=8, fade=0.8)
def _(i):
    # Ticks, a run of fibres, then the board lets go end to end with the stone under it.
    d = 5.0
    dens = seg(d, [(0, 12), (0.9, 90), (1.5, 700), (1.65, 5000), (2.6, 1300), (3.6, 200), (d, 8)], log=True)
    ks = [wood(0.05, lrnd(350, 2200), rnd(0.004, 0.012), 0.0001) for _ in range(12)]
    cr = unit(scatter(d, dens, ks, 1.2)) * seg(d, [(0, 0.35), (1.5, 0.7), (1.65, 1), (3, 0.6), (d, 0.1)])
    gr = np.zeros(ns(d))
    for t, f, L in ((0.1, 105, 1.4), (0.9, 140, 0.9), (2.1, 80, 2.0)):
        s = np.tanh(3 * saw(f * seg(L, [(0, 0.8), (L, 1.5)]) * (1 + 0.08 * lfo_noise(L, 28, -1, 1))))
        s = sweepf(s, 'bp', seg(L, [(0, 500), (L, 1500)], log=True), 3.5) * swell(L, L * 0.4, L * 0.4, 1)
        add(gr, unit(s), ns(t), 0.4)
    big = mix(3.3, (boom(3.0, 38, 0.32), 1.2), (blast(3.0, 9000, 130, 0.5, 0.3, 5), 0.9), (crack(0.15, 0.02, 400, 9000, 7), 0.9), (unit(wood(1.0, 88, 0.12, 0.001)), 0.8))
    st = unit(scatter(d, seg(d, [(0, 0), (1.6, 0), (1.7, 3200), (3.5, 600), (d, 20)]), [modes(0.03, [lrnd(300, 2600)], rnd(0.002, 0.006), 1, 0.0001) for _ in range(10)], 1.3))
    ru = unit(noise(d, -5, 28, 900)) * seg(d, [(0, 0), (1.5, 0.15), (1.7, 1), (3.4, 0.5), (d, 0)])
    y = np.zeros(ns(d))
    for k in range(9):
        t = 2.2 + R.exponential(0.6)
        add(y, mix(0.6, (boom(0.5, rnd(60, 95), 0.07), 1), (unit(wood(0.4, rnd(130, 240), 0.05)), 0.7)), ns(t), rnd(0.2, 0.7))
    lead = glue(mix(d, (cr, 0.8), (gr, 0.6)), 0.3, 0.42, 1.2, 1.6, 150, 2)
    return room(mix(d, (lead * seg(d, [(0, 1), (1.55, 1), (1.65, 0.7), (d, 0.7)]), 1), (glue(mix(d, (big, 1, 1.62), (st, 0.5), (ru, 0.6), (y, 0.7), (cr, 0.4)), 0.58, 0.8, 1.8, 4, 150, 4), 1)), 1.4, 0.2, 0.25, 0.04, tail=0.0)


@snd('gate_break', 2, loud=-10, squash=8, fade=0.8)
def _(i):
    d = 2.8
    k = [1, 0.9][i]
    y = np.zeros(ns(d))
    for q in range(26):
        t = 0.05 + R.exponential(0.5)
        add(y, unit(metal(0.8, lrnd(160, 1700), 12, 0.16, 0.0002)), ns(t), rnd(0.08, 0.6) * np.exp(-t))
    tw = np.tanh(3 * saw(seg(0.9, [(0, 190 * k), (0.9, 70 * k)], log=True) * (1 + 0.06 * lfo_noise(0.9, 30, -1, 1))))
    tw = sweepf(tw, 'bp', seg(0.9, [(0, 700), (0.9, 1900)], log=True), 3) * swell(0.9, 0.1, 0.4, 1)
    x = mix(d, (boom(d, 42 * k, 0.28), 1.2), (blast(d, 10000, 150, 0.35, 0.2, 5), 0.9), (crack(0.12, 0.014, 500, 12000, 7), 0.8), (unit(metal(d, 110 * k, 20, 0.6, 0.0004, 'plate', 0.05, 0.35, 0.05)), 0.7), (unit(tw), 0.4, 0.08), (y, 0.6), (boom(1.0, 55 * k, 0.12), 0.8, 0.75), (unit(metal(1.0, 150 * k, 14, 0.25, 0.0004)), 0.4, 0.75))
    return room(glue(x, 0.56, 0.82, 1.8, 5, 150, 6), 1.2, 0.24, 0.35, 0.03, tail=0.2)


@snd('debris', 3, loud=-18, fade=0.15)
def _(i):
    d = [0.95, 1.15, 0.85][i]
    y = np.zeros(ns(d))
    for k in range([12, 16, 10][i]):
        t = R.exponential(0.2)
        r = R.random()
        p = metal(0.25, lrnd(600, 2600), 8, 0.04, 0.0001) if r < 0.35 else (wood(0.2, lrnd(200, 900), 0.02, 0.0004) if r < 0.8 else glass(0.2, lrnd(2500, 6000), 7, 0.03))
        for b in range(3):  # each piece bounces, quicker and smaller
            add(y, unit(p), ns(t), rnd(0.3, 1) * 0.45 ** b * np.exp(-t))
            t += rnd(0.07, 0.13) * 0.6 ** b
    g = unit(scatter(d, seg(d, [(0, 1500), (0.3, 400), (d, 20)]), [modes(0.02, [lrnd(900, 4500)], rnd(0.001, 0.003), 1, 0.00005) for _ in range(8)], 1.5)) * dec(d, 0.3)
    return drive(mix(d, (unit(y), 1), (g, 0.35), (unit(paper(d, 500, dec(d, 0.3))), 0.15)), 1.5)
