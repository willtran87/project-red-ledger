"""Weapons and what they hit."""
from dsp import *
from sfx import snd


# ---- shared pieces

def click(f=3000, tau=0.0015):
    """A tiny hard edge that lets the ear place the start of a sound."""
    return modes(0.02, [f, f * 1.7, f * 2.6], tau, [1, 0.7, 0.5], 0.00003, ph=0.1)


def crack(dur=0.06, tau=0.008, lo=900, hi=9000, g=4):
    """Air breaking: a bright burst driven until it is dense."""
    x = burst(dur, tau, lo, hi, -1.5, 0.00008)
    return np.tanh(g * unit(x)) * dec(dur, tau * 1.8, 0.00005)


def blast(dur, f1, f0, fall, tau, g=3.0, slope=-3):
    """Pressure wave: noise whose top falls away as it spreads."""
    x = noise(dur, slope, 25, 16000)
    x = sweepf(x, 'lp', seg(dur, [(0, f1), (fall, f0), (dur, f0 * 0.6)], log=True), 0.8)
    return np.tanh(g * unit(x)) * dec(dur, tau, 0.0004)


def hiss(dur, f1, f0, att, tau, q=0.8):
    """Valve letting air out."""
    x = noise(dur, 1, 400, 17000)
    x = sweepf(x, 'bp', seg(dur, [(0, f1), (dur, f0)], log=True), q)
    t = tt(dur)
    return unit(x) * (1 - np.exp(-t / att)) * np.exp(-t / tau)


def spring(dur, f1, f0, tau, wob=38, depth=0.03):
    """Coil spring: high part arrives first, then it wobbles."""
    f = seg(dur, [(0, f1), (dur * 0.25, f0 * 1.15), (dur, f0)], log=True) * (1 + depth * sine(wob, dur))
    return (sine(f) + 0.6 * sine(f * 1.51) + 0.35 * sine(f * 2.27)) * dec(dur, tau, 0.0008)


def clack(f, tau=0.02, body=300, g=0.7):
    """Machined parts meeting."""
    d = max(0.08, tau * 6)
    return mix(d, (metal(d, f, 10, tau, 0.00008), 1), (wood(d, body, 0.012, 0.0005), g), (burst(d, 0.003, 1500, 12000), 0.35))


# ---- claim stamp: the signature

@snd('stamp_swing', 2, loud=-19)
def _(i):
    d = 0.26
    f = seg(d, [(0, 260), (0.13, [1250, 1050][i]), (d, 420)], log=True)
    x = unit(sweepf(noise(d, -2, 80, 12000), 'bp', f, 1.3)) * swell(d, 0.12, 0.12, 1.6)
    y = unit(sweepf(noise(d, -3, 40, 900), 'bp', f * 0.25, 1.1)) * swell(d, 0.11, 0.13, 1.6)
    cl = paper(d, 500, swell(d, 0.1, 0.12) * 0.12, 2500, 7000)
    return mix(d, (x, 1), (y, 0.8), (cl, 0.5), (clack([900, 1040][i], 0.012), 0.12, 0.004))


def stamp(i, big=False):
    d = 1.15 if big else 0.62
    low = [52, 49, 55][i % 3] * (0.86 if big else 1.0)
    # the arm: weight arriving
    arm = body(d, low * 4.2, low * 1.25, 0.014, 0.085 if big else 0.058, 0.7, 2.6)
    # the desk giving under it
    desk = wood(d, rnd(118, 134), 0.055, 0.0012) + 0.7 * wood(d, rnd(205, 235), 0.03, 0.0008)
    # rubber: short dead slap, no top end, then the wet peel as it lifts
    slap = np.tanh(3.5 * unit(flt(burst(d, 0.011, 160, 2600, -1), ('pk', 620, 1.4, 9)))) * dec(d, 0.02, 0.0002)
    pd = 0.12
    peel = unit(sweepf(noise(pd, 0, 200, 7000), 'bp', seg(pd, [(0, 520), (pd, rnd(2100, 2600))], log=True), 5)) * swell(pd, 0.07, 0.035, 1.5)
    peel += 0.55 * unit(bubbles(pd, 26, 380, 1900, swell(pd, 0.05, 0.05)))
    # the frame: bottoms out, then the spring throws it back up
    fr = metal(d, rnd(410, 450), 16, 0.13, 0.00016, 'plate', 0.05, 0.55, 0.15)
    fr2 = metal(d, rnd(620, 690), 12, 0.07, 0.0001, 'plate', 0.05, 0.6, 0.15)
    spr = spring(0.22, 3300, 1500, 0.05, 31)
    # everything under the plate crumples
    pc = paper(0.22, seg(0.22, [(0, 5200), (0.03, 2600), (0.22, 200)]), dec(0.22, 0.05, 0.0005), 900, 7500, 0.0016)
    top = crack(0.05, 0.0045, 1400, 10000, 5)
    x = mix(d, (arm, 1.0), (unit(desk), 0.7), (slap, 1.0), (unit(fr), 0.42), (unit(fr2), 0.34, 0.088), (spr, 0.05, 0.012),
            (unit(pc), 0.62, 0.002), (top, 0.55), (peel, 0.36, 0.075), (clack(980, 0.018, 240), 0.3, 0.09))
    if big:
        sub = np.tanh(1.8 * thump(d, 88, 31, 0.11, 0.24, 0.004))
        fan = paper(0.95, seg(0.95, [(0, 200), (0.05, 6500), (0.25, 2200), (0.95, 60)]), seg(0.95, [(0, 0.1), (0.04, 1), (0.3, 0.45), (0.95, 0)]), 1500, 9500, 0.0013, 2.0)
        flut = unit(noise(0.8, -1, 500, 7000) * (0.5 + 0.5 * sine(seg(0.8, [(0, 46), (0.8, 17)]))) ** 2) * swell(0.8, 0.05, 0.6, 1.4)
        bl = blast(0.5, 6000, 180, 0.12, 0.09, 4)
        x = mix(d, (unit(x), 1), (sub, 0.42, 0.004), (unit(fan), 0.6, 0.025), (flut, 0.24, 0.05), (bl, 0.6))
    x = glue(x, 0.58 if big else 0.5, 0.84, 1.6, 6.5, 170, 5 if big else 7)
    return room(x, 0.42 if big else 0.26, 0.2 if big else 0.16, 0.3, 0.014)


@snd('stamp_hit', 3, loud=-11, squash=6, fade=0.12)
def _(i):
    return stamp(i)


@snd('stamp_execute', 2, loud=-10, squash=7, fade=0.3)
def _(i):
    return stamp(i, True)


# ---- staple driver

def staple(i, heavy=0.0):
    d = 0.3 + 0.3 * heavy
    k = [1, 1.06, 0.95, 1.02][i % 4]
    lowt = body(d, 360 * k, 105 * k * (1 - 0.3 * heavy), 0.009, 0.024 + 0.03 * heavy, 0.6, 2.2, 0.0003)
    cr = crack(0.07, 0.0065 + 0.006 * heavy, 1100, 11000, 5)
    mid = np.tanh(3 * unit(burst(d, 0.014 + 0.015 * heavy, 350, 2600, -2))) * dec(d, 0.02 + 0.02 * heavy)
    pist = metal(d, 1240 * k, 12, 0.045, 0.00005, 'bar', 0.03, 0.4, 0.1)
    spr = spring(0.16, 5400 * k, 2500 * k, 0.028, 60, 0.02)
    air = hiss(0.17 + 0.2 * heavy, 7800, 3600, 0.004, 0.032 + 0.06 * heavy)
    ret = clack(1750 * k, 0.01, 420)
    x = mix(d, (lowt, 0.8), (cr, 0.95), (mid, 0.8), (burst(d, 0.03 + 0.04 * heavy, 500, 7000, -1.5), 0.16), (unit(pist), 0.3), (spr, 0.1, 0.004), (air, 0.24, 0.008), (ret, 0.2, 0.052 * k), (click(4200 * k), 0.4))
    return x


@snd('staple_fire', 4, loud=-13, squash=6, fade=0.05)
def _(i):
    return room(glue(staple(i), 0.34, 0.9, 1.5, 5.0), 0.16, 0.14, 0.5, 0.006)


@snd('staple_charge', 1, loud=-18, fade=0.01)
def _(i):
    d = 0.8
    f = seg(d, [(0, 90), (0.6, 330), (d, 400)], log=True)
    t = tt(d)
    mot = flt(saw(f) + 0.6 * saw(f * 1.503), ('lp4', 2600), ('pk', 900, 2, 8)) * (0.25 + 0.75 * t / d)
    air = unit(sweepf(noise(d, 0, 300, 14000), 'bp', seg(d, [(0, 700), (d, 6800)], log=True), 3)) * (t / d) ** 1.5
    x = 0.45 * unit(mot) + 0.4 * air
    # the magazine ratcheting up, faster and faster
    at = 0.02
    k = 0
    while at < d - 0.03:
        add(x, clack(1500 + 90 * k, 0.007, 500), ns(at), 0.16 + 0.02 * k)
        at += 0.105 * 0.87 ** k
        k += 1
        if k > 14:
            break
    whine = sine(seg(d, [(0, 1400), (d, 5200)], log=True)) * (t / d) ** 2 * 0.09
    return x + whine


@snd('staple_bulk', 2, loud=-11, squash=6, fade=0.2)
def _(i):
    x = staple(i, 1.0)
    d = 0.75
    y = np.zeros(ns(d))
    for k in range(6):
        add(y, staple(k), ns(0.0035 * k + rnd(0, 0.002)), 0.42 * 0.86 ** k)
    sub = body(d, 190, 58, 0.025, 0.08, 0.7)
    rip = unit(sweepf(noise(0.4, 0, 500, 15000), 'bp', seg(0.4, [(0, 7000), (0.4, 1200)], log=True), 1.5)) * dec(0.4, 0.09, 0.002)
    ring = metal(d, [560, 610][i], 14, 0.2, 0.00008, 'bar', 0.02, 0.5, 0.1)
    x = mix(d, (unit(x), 1), (unit(y), 0.7), (sub, 0.8), (rip, 0.32, 0.006), (unit(ring), 0.2))
    return room(glue(x, 0.4, 0.88, 1.5, 5.5), 0.35, 0.2, 0.45, 0.012)


# ---- twin-bore riveter

@snd('riveter_fire', 3, loud=-10, squash=7, fade=0.35)
def _(i):
    d = 1.15
    k = [1, 0.95, 1.05][i]
    x = np.zeros(ns(d))
    for b, (at, g, fk) in enumerate([(0, 1, 1), (0.0095 + 0.001 * i, 0.85, 1.12)]):
        lo = body(d, 230 * fk * k, 55 * fk * k, 0.02, 0.1, 0.9, 3.2)
        bl = blast(0.6, 12500, 260, 0.1, 0.075, 5)
        cr = crack(0.08, 0.009, 700, 10000, 6)
        ring = metal(d, 395 * fk * k, 18, 0.24, 0.0001, 'plate', 0.04, 0.55, 0.05)
        kn = wood(d, 175 * fk * k, 0.045, 0.0006)
        add(x, mix(d, (lo, 1.25), (bl, 0.95), (cr, 0.7), (unit(ring), 0.36), (unit(kn), 0.5), (click(2600), 0.4)), ns(at), g)
    sub = np.tanh(1.6 * thump(d, 74, 34, 0.08, 0.17, 0.004))
    air = hiss(0.7, 5200 * k, 1900 * k, 0.02, 0.12, 0.9) * (1 + 0.3 * sine(41, 0.7))
    slam = clack(720 * k, 0.035, 190)
    x = mix(d, (unit(x), 1), (sub, 0.5, 0.003), (air, 0.34, 0.085), (slam, 0.36, 0.14), (metal(0.5, 1320 * k, 8, 0.12, 0.0001, 'bar'), 0.05, 0.14))
    return room(glue(x, 0.6, 0.84, 1.8, 8.0), 0.6, 0.22, 0.4, 0.02)


@snd('riveter_pump', 1, loud=-17, fade=0.04)
def _(i):
    d = 0.52
    sl = unit(sweepf(noise(0.13, 0, 300, 9000), 'bp', seg(0.13, [(0, 900), (0.13, 2300)], log=True), 2)) * swell(0.13, 0.03, 0.05, 1)
    sl2 = unit(sweepf(noise(0.12, 0, 300, 9000), 'bp', seg(0.12, [(0, 2000), (0.12, 800)], log=True), 2)) * swell(0.12, 0.03, 0.03, 1)
    return room(mix(d, (clack(640, 0.03, 210), 0.75), (sl, 0.22, 0.012), (clack(860, 0.03, 260), 0.8, 0.135), (hiss(0.14, 6000, 3500, 0.003, 0.03), 0.3, 0.14),
                    (sl2, 0.2, 0.19), (clack(520, 0.05, 160), 1.0, 0.3), (thump(0.15, 190, 85, 0.01, 0.03), 0.6, 0.3), (metal(0.2, 1900, 8, 0.05, 0.00005, 'bar'), 0.1, 0.305)), 0.2, 0.14)


# ---- tape measure

def zip_(d, r0, r1, f0, f1, env):
    """Steel tape through a slot: ratchet plus the sheet singing along."""
    r = seg(d, [(0, r0), (d, r1)], log=True)
    p = np.floor(phase(r, ns(d)))
    s = np.zeros(ns(d))
    h = np.flatnonzero(np.diff(p, prepend=-1) > 0)
    s[h] = R.uniform(0.6, 1, len(h))
    k = metal(0.05, 2300, 8, 0.006, 0.00004, 'bar') + 0.4 * modes(0.05, [820], 0.006, 1)
    y = unit(conv(s, k))
    f = seg(d, [(0, f0), (d, f1)], log=True)
    sing = sine(f, None) * 0.5 + 0.3 * sine(f * 2.76)
    n = unit(sweepf(noise(d, 0, 800, 16000), 'bp', f * 2.2, 2.5))
    return (y * 0.8 + sing * 0.14 + n * 0.35) * env


@snd('tape_launch', 1, loud=-13, fade=0.04)
def _(i):
    d = 0.42
    z = zip_(0.36, 420, 150, 1500, 3100, seg(0.36, [(0, 0.3), (0.03, 1), (0.36, 0)]))
    return room(drive(mix(d, (staple(1), 0.55), (z, 0.6, 0.008), (spring(0.2, 2800, 1100, 0.05), 0.12), (body(d, 230, 95, 0.012, 0.03), 0.5)), 1.8), 0.18, 0.1)


@snd('tape_reel_loop', 1, loud=-23, loop=True)
def _(i):
    d = 0.8
    n = ns(d)
    s = np.zeros(n)
    c = 48  # 60 pawl clicks a second
    for k in range(c):
        s[int(k * n / c)] = 1 - 0.35 * (k % 3 == 1) - 0.2 * (k % 2)
    y = unit(conv(s, metal(0.05, 1900, 9, 0.007, 0.00005, 'bar') + 0.7 * modes(0.05, [640, 1010], 0.008, [1, 0.6]), circ=True))
    h = unit(flt(noise(d, 0, 1500, 14000), ('bp', 4600, 1.6), circ=True)) * (0.7 + 0.3 * sine(c / d / 4, d))
    m = hum(120, d, [0.6, 0.5, 0.3, 0.3, 0.1, 0.2])
    sing = 0.12 * sine(2200 + 60 * sine(5, d))  # whole cycles over the loop
    return y + 0.3 * h + 0.22 * m + flt(sing, ('hp', 500), circ=True) * 0


@snd('tape_hit', 1, loud=-11.5, fade=0.08)
def _(i):
    d = 0.4
    return room(drive(mix(d, (clack(1050, 0.06, 230), 0.9), (body(d, 260, 90, 0.012, 0.035), 0.8), (metal(d, 2350, 10, 0.1, 0.00005, 'bar'), 0.22), (crack(0.05, 0.005), 0.6),
                          (paper(0.15, 2500, dec(0.15, 0.03)), 0.12), (spring(0.25, 3000, 1300, 0.07, 26), 0.1, 0.01)), 2), 0.2, 0.12)


@snd('tape_snap', 1, loud=-13.5, fade=0.03)
def _(i):
    d = 0.34
    z = zip_(0.17, 200, 700, 1800, 4200, swell(0.17, 0.12, 0.01, 1.2))
    return room(drive(mix(d, (z, 0.55), (crack(0.05, 0.004, 1500, 12000), 0.9, 0.165), (clack(1450, 0.02, 380), 0.9, 0.166), (thump(0.15, 280, 120, 0.008, 0.025), 0.7, 0.166)), 1.8), 0.15, 0.1)


# ---- audit repeater

@snd('repeater_fire', 5, loud=-14, squash=6, fade=0.03)
def _(i):
    # Short and dry on purpose: at 18 a second a tail would turn to mud, and each
    # variant moves only a little so that the stream reads as one machine.
    d = 0.135
    k = [1, 1.035, 0.97, 1.015, 0.985][i]
    lo = body(d, 310 * k, 98 * k, 0.007, 0.019, 0.6, 2.2, 0.0003)
    mid = np.tanh(4 * unit(burst(d, 0.008, 320, 2400, -1.5))) * dec(d, 0.013)
    cr = crack(0.05, 0.0042, 1500, 9500, 5)
    die = metal(d, 860 * k, 10, 0.022, 0.00006, 'plate', 0.02, 0.5, 0.1)
    pun = wood(d, 410 * k, 0.012, 0.0003)
    lift = clack(2050 * k, 0.006, 700)
    chad = paper(0.06, 2600, dec(0.06, 0.016), 2500, 9000)
    x = mix(d, (lo, 1.05), (mid, 0.8), (cr, 0.8), (burst(d, 0.016, 700, 8000, -1), 0.14), (unit(die), 0.34), (unit(pun), 0.35), (lift, 0.17, 0.031), (unit(chad), 0.12, 0.006), (click(3600 * k), 0.35))
    return glue(x, 0.36, 0.9, 1.5, 5.5)


@snd('repeater_spin_loop', 1, loud=-24, loop=True)
def _(i):
    d = 1.0
    n = ns(d)
    m = flt(saw(np.full(n, 92.0)) + 0.7 * saw(np.full(n, 138.0)) + 0.4 * saw(np.full(n, 276.0)), ('lp4', 1500), ('pk', 560, 3, 7), circ=True)
    w = 0.35 * sine(np.full(n, 1104.0)) * (1 + 0.3 * sine(23, d)) + 0.2 * sine(np.full(n, 1656.0))
    s = np.zeros(n)
    for k in range(36):
        s[int(k * n / 36)] = [1, 0.5, 0.7][k % 3]
    tick = unit(conv(s, clack(1700, 0.005, 600), circ=True))
    air = unit(flt(noise(d, -2, 300, 9000), ('bp', 1900, 0.8), circ=True)) * (0.8 + 0.2 * sine(12, d))
    return 0.55 * unit(m) + 0.12 * w + 0.4 * tick + 0.22 * air


# ---- catastrophe launcher

@snd('launcher_fire', 2, loud=-11, squash=6, fade=0.25)
def _(i):
    d = 0.95
    k = [1, 0.94][i]
    lo = body(d, 180 * k, 58 * k, 0.03, 0.11, 0.7, 2.6, 0.001)
    tube = modes(d, np.array([98, 294, 490, 686, 882]) * k, [0.13, 0.08, 0.05, 0.035, 0.025], [1, 0.8, 0.55, 0.35, 0.2], 0.0012)
    puff = blast(0.5, 5200, 260, 0.12, 0.09, 4.5, -2)
    ring = metal(d, 330 * k, 14, 0.25, 0.0002, 'bell', 0.02)
    lat = clack(780 * k, 0.03, 240)
    air = hiss(0.5, 3000, 1100, 0.01, 0.1, 1.2)
    x = mix(d, (lo, 1.0), (unit(tube), 0.95), (puff, 1.0), (unit(ring), 0.13), (lat, 0.32), (air, 0.2, 0.05), (clack(1150 * k, 0.02, 330), 0.18, 0.2), (crack(0.04, 0.005, 600, 6000), 0.4))
    return room(glue(x, 0.55, 0.85, 1.7, 6.5, 170, 11), 0.5, 0.22, 0.35, 0.02)


@snd('launcher_det', 1, loud=-15, fade=0.03)
def _(i):
    d = 0.24
    pip = pulse(np.full(ns(0.07), 1870.0), pw=0.3) * dec(0.07, 0.03, 0.001)
    return mix(d, (clack(1500, 0.012, 420), 0.9), (flt(pip, ('lp4', 5200)), 0.3, 0.018), (clack(980, 0.02, 300), 0.7, 0.07), (crack(0.03, 0.003, 2500, 11000, 3), 0.3, 0.07))


@snd('explosion', 4, loud=-9.5, squash=8, fade=0.6)
def _(i):
    d = [2.4, 2.7, 2.2, 2.9][i]
    k = [1, 0.9, 1.12, 0.84][i]
    cr = crack(0.12, 0.012, 500, 12000, 7)
    cr2 = crack(0.12, 0.014, 300, 7000, 7)
    lo = body(d, 170 * k, 40 * k, 0.045, 0.2, 1.0, 3.5, 0.001)
    b1 = blast(d, 9000 * k, 170, 0.35, 0.2, 5)
    b2 = blast(d, 2400, 90, 0.8, 0.48, 3, -5)
    tail = flt(noise(d, -7, 22, 260), ('lp', 150)) * swell(d, 0.12, d * 0.9, 1.5)
    # lumps: a big fireball is several bursts, not one
    y = np.zeros(ns(d))
    for q in range(5):
        at = rnd(0.02, 0.32)
        add(y, blast(0.6, rnd(1500, 5000), 150, 0.12, rnd(0.05, 0.13), 4), ns(at), rnd(0.25, 0.55) * (1 - at))
    # what it was made of, coming down
    deb = np.zeros(ns(d))
    for q in range(26):
        at = 0.22 + R.exponential(0.42)
        if at < d - 0.2:
            r = R.random()
            p = metal(0.4, lrnd(500, 2400), 8, rnd(0.03, 0.1), 0.0001) if r < 0.4 else (wood(0.3, lrnd(180, 700), 0.03) if r < 0.8 else glass(0.3, lrnd(2200, 5000), 8, 0.05))
            add(deb, unit(p), ns(at), rnd(0.15, 0.9) * np.exp(-at * 1.1))
    grit = paper(d, seg(d, [(0, 0), (0.12, 2600), (0.8, 900), (d, 60)]), seg(d, [(0, 0), (0.15, 1), (d, 0.05)]), 700, 6000, 0.002)
    x = mix(d, (cr, 0.9), (cr2, 0.6, 0.011), (lo, 1.3), (b1, 1.0), (b2, 0.75, 0.01), (unit(tail), 0.45), (y, 0.8), (deb, 0.2), (unit(grit), 0.2))
    x = glue(x, 0.58, 0.84, 2.0, 9.0, 150)
    return room(x, 1.1, 0.24, 0.3, 0.03, tail=0.3)


# ---- plasma copier

def zap(d, f1, f0, fall, tau, buzz=120, idx=3.0):
    f = seg(d, [(0, f1), (fall, f0), (d, f0 * 0.8)], log=True)
    x = fm(f, 1.414, idx * dec(d, tau * 1.2, 0.0003) + 0.3) + 0.6 * saw(f * 0.5)
    return x * (0.65 + 0.35 * np.sign(sine(buzz, d))) * dec(d, tau, 0.0004)


@snd('copier_fire', 5, loud=-13, squash=5, fade=0.05)
def _(i):
    d = 0.24
    k = [1, 1.07, 0.94, 1.03, 0.97][i]
    z = zap(d, 3400 * k, 330 * k, 0.05, 0.042, 118 * k, 4)
    arc = scatter(d, seg(d, [(0, 5200), (0.08, 1500), (d, 200)]), [burst(0.004, 0.0004, 2000, 16000) for _ in range(5)], 1.5) * dec(d, 0.06)
    puff = blast(d, 5200, 500, 0.07, 0.035, 3, -1)
    lo = body(d, 250 * k, 88 * k, 0.012, 0.03, 0.6, 2, 0.0004)
    x = mix(d, (flt(z, ('lp', 7500), ('hp', 180)), 0.6), (unit(arc), 0.42), (puff, 0.5), (lo, 0.95), (crack(0.03, 0.003, 2500, 13000, 4), 0.45))
    return glue(x, 0.34, 0.9, 1.4, 4.5)


@snd('copier_flash', 1, loud=-10.5, fade=0.2)
def _(i):
    d = 1.05
    ch = sine(seg(0.13, [(0, 1200), (0.13, 7200)], log=True)) * swell(0.13, 0.12, 0.004, 1.5)
    fl = unit(sweepf(noise(d, 0, 200, 17000), 'lp', seg(d, [(0, 16000), (0.25, 5000), (d, 700)], log=True), 0.8)) * dec(d, 0.14, 0.001)
    bar = unit(sweepf(noise(0.62, 0, 200, 14000), 'bp', seg(0.62, [(0, 700), (0.62, 5200)], log=True), 7)) * swell(0.62, 0.2, 0.2, 1)
    mot = flt(saw(seg(0.62, [(0, 210), (0.1, 330), (0.5, 330), (0.62, 180)])), ('bp', 1200, 1.2)) * swell(0.62, 0.05, 0.1, 1)
    ch2 = modes(d, [1318, 1976, 2637, 3951, 5274], [0.3, 0.25, 0.2, 0.15, 0.1], [0.6, 1, 0.6, 0.4, 0.25], 0.0001)
    lo = body(d, 210, 62, 0.03, 0.09, 0.7)
    x = mix(d, (ch, 0.35), (fl, 0.85, 0.125), (lo, 1.0, 0.125), (crack(0.06, 0.007, 900, 14000), 0.8, 0.125), (unit(ch2), 0.22, 0.125), (bar, 0.3, 0.2), (unit(mot), 0.18, 0.2))
    return room(glue(x, 0.44, 0.88, 1.5, 3.4), 0.4, 0.15, 0.7)


@snd('copier_hit', 3, loud=-15.5, fade=0.06)
def _(i):
    d = 0.32
    siz = scatter(d, seg(d, [(0, 6000), (0.06, 2600), (d, 250)]), [burst(0.004, 0.0005, 2500, 15000) for _ in range(5)], 1.6) * dec(d, 0.075)
    x = mix(d, (unit(siz), 0.7), (zap(0.12, [1500, 1750, 1300][i], 260, 0.03, 0.022, 160, 5), 0.4), (blast(0.2, 2400, 350, 0.05, 0.03, 3), 0.6), (thump(d, 210, 80, 0.01, 0.03), 0.7),
            (unit(bubbles(0.15, 12, 300, 1200, dec(0.15, 0.05))), 0.2, 0.01))
    return drive(unit(x), 1.8)


# ---- binding engine

@snd('binder_charge', 1, loud=-13, fade=0.012)
def _(i):
    d = 1.1
    t = tt(d)
    u = t / d
    f = seg(d, [(0, 55), (0.9, 110), (d, 116)], log=True)
    org = sum(saw(f * r * (1 + 0.003 * k)) * a for k, (r, a) in enumerate([(1, 1), (1.5, 0.7), (2, 0.6), (3, 0.4), (2.997, 0.4), (1.0, 0.8)]))
    org = sweepf(org, 'lp', seg(d, [(0, 250), (d, 5200)], log=True), 1.8)
    x = 0.8 * unit(org) * (0.15 + 0.85 * u ** 1.6)
    x += 0.35 * unit(sweepf(noise(d, 0, 200, 15000), 'bp', seg(d, [(0, 400), (d, 7600)], log=True), 2.5)) * u ** 2.2
    # keys of a thousand adding machines, closing up into a tone
    rate = seg(d, [(0, 9), (d, 95)], log=True)
    h = np.flatnonzero(np.diff(np.floor(phase(rate, len(t))), prepend=-1) > 0)
    for k, a in enumerate(h):
        add(x, clack(1100 + 14 * k + rnd(-60, 60), 0.006, 420), a, 0.3)
    x += 0.5 * np.tanh(2 * sine(f * 0.5)) * u
    return drive(unit(x), 1.8)


@snd('binder_fire', 1, loud=-8.5, squash=8, fade=1.0)
def _(i):
    d = 3.0
    lo = body(d, 190, 37, 0.08, 0.36, 1.0, 4, 0.001)
    lo2 = np.tanh(2 * thump(d, 60, 23, 0.4, 0.8, 0.02))
    bl = blast(d, 15000, 140, 0.5, 0.33, 6)
    bl2 = blast(d, 3200, 80, 1.3, 0.75, 4, -5)
    ch = np.zeros(ns(d))
    for m, a in ((26, 1), (33, 0.9), (38, 0.8), (45, 0.7), (50, 0.5), (51, 0.55), (57, 0.4)):
        f = mtof(m)
        for det in (-0.006, 0.0, 0.007):
            ch += a * saw(np.full(len(ch), f * (1 + det)) * seg(d, [(0, 1.03), (0.12, 1), (1.4, 1), (d, 0.94)]), ph=rnd(0, 1))
    ch = sweepf(np.tanh(ch * 0.4), 'lp', seg(d, [(0, 7000), (0.7, 1800), (d, 220)], log=True), 1.0) * dec(d, 0.8, 0.003)
    bell = metal(d, 196, 12, 1.1, 0.0003, 'bell', 0.01, 0.5)
    book = np.zeros(ns(d))
    for k in range(22):  # every ledger in the building slamming shut, one after another
        at = 0.16 + 1.7 * (k / 22) ** 1.25
        add(book, mix(0.3, (thump(0.3, rnd(170, 240), rnd(60, 80), 0.012, 0.045), 1), (burst(0.3, 0.012, 200, 3500, -2), 0.25), (paper(0.12, 2000, dec(0.12, 0.03)), 0.1)), ns(at), 0.75 * (1 - k / 28))
    pg = paper(d, seg(d, [(0, 200), (0.2, 5000), (1.6, 1500), (d, 50)]), seg(d, [(0, 0), (0.18, 1), (1.4, 0.4), (d, 0)]), 1200, 9000)
    x = mix(d, (lo, 1.35), (lo2, 0.7), (bl, 1.0), (bl2, 0.6), (crack(0.15, 0.016, 400, 13000, 8), 0.9), (unit(ch), 0.6, 0.004), (unit(bell), 0.2), (book, 0.4), (unit(pg), 0.2))
    return room(glue(x, 0.6, 0.84, 2.0, 9.0, 150), 1.4, 0.26, 0.35, 0.03, tail=0.0)


@snd('dry', 1, loud=-21, fade=0.02, numbered=False)
def _(i):
    return mix(0.12, (clack(1650, 0.009, 520), 1), (clack(2300, 0.006, 800), 0.35, 0.034), (thump(0.05, 260, 150, 0.006, 0.008), 0.3))


@snd('weapon_switch', 3, loud=-19, fade=0.03)
def _(i):
    d = 0.3
    k = [1, 1.18, 0.88][i]
    cl = unit(paper(0.12, 700, swell(0.12, 0.04, 0.06), 600, 4000)) * 0.12
    return room(mix(d, (cl, 1), (clack(900 * k, 0.02, 260), 0.8, 0.05), (clack(1400 * k, 0.014, 420), 0.65, 0.05 + 0.055 * k), (metal(0.2, 2700 * k, 6, 0.05, 0.00005, 'bar'), 0.07, 0.11), (thump(0.1, 180, 95, 0.01, 0.02), 0.5, 0.05)), 0.14, 0.1)


# ---- impacts

@snd('impact_metal', 4, loud=-16, fade=0.06)
def _(i):
    d = 0.34
    f = [620, 780, 540, 910][i]
    return drive(mix(d, (unit(metal(d, f, 16, 0.085, 0.00006, 'plate', 0.05, 0.5, 0.1)), 0.8), (crack(0.04, 0.003, 2000, 13000, 3), 0.5), (thump(d, 300, 140, 0.007, 0.018), 0.6), (unit(metal(d, f * 3.1, 8, 0.05, 0.00004, 'bar')), 0.18)), 1.6)


@snd('impact_stone', 4, loud=-16.5, fade=0.05)
def _(i):
    d = 0.3
    g = scatter(d, seg(d, [(0, 4000), (0.03, 900), (d, 60)]), [modes(0.02, [lrnd(900, 4200)], rnd(0.001, 0.003), 1, 0.00005) for _ in range(8)], 1.4) * dec(d, 0.06)
    return drive(mix(d, (crack(0.04, 0.005, 700, 7000, 4), 0.8), (wood(d, [310, 350, 280, 390][i], 0.012, 0.0002), 0.6), (thump(d, 260, 110, 0.008, 0.02), 0.8), (unit(g), 0.4, 0.004)), 1.7)


@snd('impact_paper', 4, loud=-17, fade=0.05)
def _(i):
    d = 0.28
    p = paper(d, seg(d, [(0, 7000), (0.03, 2600), (d, 120)]), dec(d, 0.05, 0.0006), [1000, 1300, 850, 1150][i], 8000, 0.0015)
    return mix(d, (unit(p), 0.9), (unit(burst(d, 0.012, 250, 2200, -2)), 0.55), (thump(d, 220, 95, 0.01, 0.022), 0.6), (unit(tear(0.09, 900, dec(0.09, 0.03))), 0.3, 0.012))


@snd('impact_wood', 3, loud=-16.5, fade=0.05)
def _(i):
    d = 0.28
    sp = scatter(d, seg(d, [(0, 2500), (0.05, 500), (d, 20)]), [wood(0.03, lrnd(900, 2800), 0.003, 0.0001) for _ in range(6)], 1.4) * dec(d, 0.05)
    return drive(mix(d, (unit(wood(d, [240, 285, 210][i], 0.035, 0.0003)), 0.95), (crack(0.03, 0.004, 900, 6000, 3), 0.5), (unit(sp), 0.35, 0.004), (thump(d, 210, 100, 0.01, 0.025), 0.5)), 1.6)


@snd('impact_soft', 3, loud=-17.5, fade=0.05)
def _(i):
    d = 0.24
    return drive(mix(d, (thump(d, [190, 170, 210][i], 68, 0.013, 0.04), 1), (unit(burst(d, 0.016, 120, 1300, -3)), 0.7), (unit(paper(d, 1500, dec(d, 0.03), 700, 3500)), 0.14), (unit(bubbles(0.08, 7, 250, 800)), 0.1)), 1.7)


@snd('impact_glass', 2, loud=-16, fade=0.08)
def _(i):
    d = 0.42
    x = mix(d, (crack(0.03, 0.003, 2500, 14000, 3), 0.7), (unit(glass(d, [1900, 2300][i], 16, 0.07)), 0.7))
    for k in range(9):
        add(x, unit(glass(0.12, lrnd(2800, 7500), 7, 0.03)), ns(0.02 + R.exponential(0.07)), rnd(0.08, 0.3))
    return x


@snd('rivet_ricochet', 4, loud=-17, fade=0.12)
def _(i):
    d = [0.62, 0.55, 0.7, 0.5][i]
    f0 = [3300, 2700, 3900, 2300][i]
    f = seg(d, [(0, f0), (0.05, f0 * 1.05), (d, f0 * [0.42, 0.55, 0.36, 0.6][i])], log=True) * (1 + 0.012 * sine(rnd(24, 38), d))
    w = (sine(f) + 0.4 * sine(f * 1.5) + 0.25 * sine(f * 2.03)) * swell(d, 0.02, d * 0.9, 1.6)
    n = unit(sweepf(noise(d, 0, 800, 15000), 'bp', f * 1.2, 9)) * swell(d, 0.02, d * 0.8, 1.4)
    return mix(d, (unit(metal(d, 1300, 12, 0.05, 0.00004)), 0.8), (crack(0.03, 0.0025, 2500, 14000, 3), 0.6), (w, 0.2, 0.004), (n, 0.32, 0.004), (thump(0.1, 320, 160, 0.006, 0.012), 0.5))
