"""Rooms. Every bed is a circle: noise loops by construction, hums have a whole number
of cycles, events are laid on a ring and their echoes run over the seam."""
from dsp import *
from band import office
from tracks import track

D = 24.0
NEAR = 6.0  # how far things that happen stand out from the air they happen in


def st(dur=D):
    return np.zeros((2, ns(dur)))


def bed(dur, slope, lo, hi, g, rate=0.0, depth=0.0, wide=1.0):
    """Two related noises; rate and depth make them breathe, each side on its own."""
    a, b = noise(dur, slope, lo, hi), noise(dur, slope, lo, hi)
    y = np.stack([a, a * (1 - wide) + b * wide])
    if rate:
        y = y * np.stack([lfo_noise(dur, rate, 1 - depth, 1) for _ in range(2)])
    if slope <= -5:  # rumble is felt before it is measured; keep it under the rest
        g *= 0.42
    return g * y


def tone(dur, f, amps, g, rate=0.0, depth=0.0):
    """A hum, slightly different in each ear. f is rounded so that it closes."""
    f = round(f * dur) / dur
    y = np.stack([hum(f, dur, amps), hum(f, dur, amps)])
    if rate:
        y = y * lfo_noise(dur, rate, 1 - depth, 1)
    return g * y


def drop(y, x, at, pan=0.0, g=1.0):
    """Put a mono event on the ring at `at` seconds."""
    a = (pan + 1) * np.pi / 4
    i = ns(at)
    add(y, np.stack([x * np.cos(a), x * np.sin(a)]) * NEAR, i, g, circ=True)


def spread(y, fns, count, g=(0.3, 1.0), gap=0.7):
    """Events at uneven intervals that never bunch up."""
    d = y.shape[1] / C.sr
    for k in range(count):
        t = (k + rnd(0, gap)) * d / count
        drop(y, fns(k), t, rnd(-0.85, 0.85), rnd(*g))


def hall(y, t60, wet, bright=0.3, size=0.03, dry=1.0):
    return dry * y + wet * conv(y, space(t60, bright, 0.01, 14, size, True), circ=True)


def out(y, target):
    y = flt(y, ('hp', 28), circ=True)
    y = y - y.mean(-1, keepdims=True)
    y = y * db(target - lufs(y))
    return limit(y, -4, circ=True)


def rain(dur, dens, lo, hi, tau, g, power=1.5):
    """Drops on something hard: density per second, pitch and hardness of the surface."""
    y = []
    for _ in range(2):
        ks = [unit(modes(0.03, lrnd(lo, hi, 3), tau * rnd(0.6, 1.8), [1, 0.6, 0.4], 0.0001) + 0.3 * burst(0.03, tau * 0.5, lo, hi * 1.6)) for _ in range(12)]
        y.append(scatter(dur, dens * lfo_noise(dur, 0.35, 0.6, 1.3), ks, power, True))
    return g * np.stack(y)


def drip(f=None):
    f = f or lrnd(500, 1500)
    x = bubble(f, 9 / f, rnd(0.6, 1.6), 0.25)
    return add(np.pad(x, (ns(0.012), 0)), burst(0.01, 0.002, 1500, 7000) * 0.25, 0)


def fluoro(dur, f, g, flicker=0.0):
    """A tube: 120 Hz and its odd company, with a ballast that is not quite well."""
    y = tone(dur, f, [0.5, 1, 0.15, 0.55, 0.1, 0.35, 0.06, 0.28, 0, 0.2, 0, 0.16, 0, 0.12, 0, 0.1], g * 0.4)
    y = flt(y, ('hp', 90), ('pk', 1900, 2, 6), circ=True)
    if flicker:
        e = np.ones(y.shape[1])
        for _ in range(int(dur * flicker)):
            i, m = R.integers(0, len(e)), ns(rnd(0.02, 0.12))
            e[np.arange(i, i + m) % len(e)] = rnd(0, 0.5)
        y = y * flt(e, ('lp', 90), circ=True)
    return y


@track('office_night', 'amb')
def office_night():
    # rain against the glass, air in the ceiling, a tube over the photocopier
    y = bed(D, -5, 35, 900, 0.30, 0.2, 0.25) + bed(D, -1, 900, 5000, 0.022)
    y += tone(D, 59, [1, 0.45, 0.2, 0.1], 0.05, 0.15, 0.3)
    y += fluoro(D, 60, 0.045)
    y += flt(rain(D, 260, 1400, 5200, 0.0016, 0.11), ('lp', 7000), circ=True) + bed(D, -2, 700, 7000, 0.05, 0.3, 0.6)
    e = st()
    for t in (3.1, 13.7, 19.2):  # gusts lean on the window
        g = burst(4.0, 1.4, 60, 700, -4, 0.9)
        drop(e, g, t, rnd(-0.7, 0.7), 0.13)
    spread(e, lambda k: office('tick', k % 3), 5, (0.06, 0.14))
    drop(e, thump(0.5, 70, 44, 0.05, 0.14), 16.4, -0.5, 0.18)
    return out(hall(y + e, 0.6, 0.12), -31)


@track('office_lost', 'amb')
def office_lost():
    # the same room without power. What is left hums anyway, a little flat, and the
    # rain falls backwards for a second and stops
    y = bed(D, -6, 28, 260, 0.34, 0.12, 0.6)
    y += tone(D, 53.0, [1, 0, 0.35, 0, 0.12], 0.07, 0.2, 0.7) + tone(D, 53.0 + 1 / 6, [1, 0, 0.3], 0.07)
    y += tone(D, 742, [1], 0.006, 0.4, 1.0) + tone(D, 787, [1], 0.005, 0.3, 1.0)
    y += bed(D, -3, 1800, 6000, 0.008, 0.5, 1.0)
    e = st()
    for t, p in ((5.0, -0.6), (17.5, 0.5)):
        x = rain(2.4, 300, 1400, 5000, 0.0016, 1.0)[0] * np.linspace(0, 1, ns(2.4)) ** 3
        drop(e, hann_fade(x, 0, 0.006), t, p, 0.035)
    for t, p, f in ((2.2, 0.7, 98), (11.3, -0.8, 82), (20.6, 0.2, 73)):  # someone breathes in the ducts
        x = throat(3.4, seg(3.4, [(0, f * 0.9), (1.4, f), (3.4, f * 0.8)]), [(380, 90, 1), (820, 120, 0.5), (2300, 300, 0.1)], 0.5, 1.6) * swell(3.4, 1.6, 1.7)
        drop(e, unit(x), t, p, 0.10)
    spread(e, lambda k: office('relay', k % 3), 4, (0.05, 0.12))
    drop(e, office('ding')[::-1].copy(), 14.4, -0.3, 0.05)
    return out(hall(y + e, 2.4, 0.55, 0.2, 0.05), -31)


@track('warehouse', 'amb')
def warehouse():
    # tin roof, high racks, a fan with a bent blade
    y = bed(D, -5, 32, 600, 0.3, 0.15, 0.4) + rain(D, 420, 900, 3200, 0.004, 0.06) + bed(D, -2, 500, 3500, 0.035, 0.2, 0.5)
    t = tt(D)
    fan = bed(D, -4, 120, 1100, 0.10) * (0.55 + 0.45 * np.sin(TAU * 2.5 * t) ** 3)
    y += fan + tone(D, 60, [1, 0.6, 0.2, 0.3], 0.05)
    e = st()
    spread(e, lambda k: metal(2.0, lrnd(120, 420), 12, rnd(0.3, 0.9), 0.0012), 6, (0.04, 0.13))
    for q, p in ((6.3, 0.6), (18.0, -0.5)):
        x = metal(3.0, rnd(60, 80), 16, 1.3, 0.004, damp=0.6) + thump(3.0, 60, 40, 0.05, 0.4)
        drop(e, x, q, p, 0.12)
    return out(hall(y + e, 3.2, 0.5, 0.3, 0.06), -30)


def water(dur, g=1.0):
    """Shallow water that has somewhere to be."""
    y = np.stack([bubbles(dur, dur * 26, 260, 1500, circ=True) for _ in range(2)]) * 0.05
    y += bed(dur, -3, 250, 2600, 0.035, 0.8, 0.9)
    lap = np.stack([lfo_noise(dur, 0.45, 0, 1) ** 3 for _ in range(2)])
    return g * (y + bed(dur, -4, 120, 900, 0.16) * lap)


@track('flooded', 'amb')
def flooded():
    y = water(D) + bed(D, -6, 30, 220, 0.3, 0.12, 0.5) + tone(D, 47, [1, 0.5, 0.2], 0.05, 0.1, 0.5)
    e = st()
    spread(e, lambda k: drip(), 22, (0.05, 0.28), 0.9)
    for q, p in ((4.6, -0.6), (15.8, 0.7)):  # a hull that is settling
        f = seg(2.6, [(0, 92), (1.1, 118), (2.6, 84)], True)
        x = flt(saw(f) * (1 + 0.6 * lfo_noise(2.6, 40, -1, 1)), ('bp', 340, 2), ('lp', 1500)) * swell(2.6, 0.5, 1.6)
        drop(e, unit(x), q, p, 0.07)
    return out(hall(y + e, 3.6, 0.6, 0.35, 0.05), -30)


@track('salvage', 'amb')
def salvage():
    # chapter II whole: rain on the roof above, water below, a pump that is losing
    t = tt(D)
    y = water(D, 0.8) + 0.7 * rain(D, 300, 900, 3000, 0.004, 0.05) + bed(D, -5, 32, 400, 0.28, 0.15, 0.4)
    p = 0.5 + 0.5 * np.sin(TAU * 1.25 * t)
    y += bed(D, -4, 60, 500, 0.15) * p ** 4 + tone(D, 50, [1, 0.6, 0.3, 0.2, 0.1], 0.05) * (0.6 + 0.4 * p)
    e = st()
    spread(e, lambda k: drip(), 16, (0.05, 0.22), 0.9)
    spread(e, lambda k: metal(2.4, lrnd(90, 300), 14, rnd(0.4, 1.1), 0.002), 5, (0.02, 0.06))
    x = metal(3.0, 66, 16, 1.3, 0.004, damp=0.6) + thump(3.0, 60, 38, 0.05, 0.4)
    drop(e, x, 9.4, 0.6, 0.11)
    # chain hoist, swinging
    for q in range(6):
        drop(e, metal(0.7, 520 + 40 * (q % 2), 8, 0.12, 0.0008), 18.6 + q * 0.62, -0.7, 0.028 * (1 - q * 0.12))
    return out(hall(y + e, 3.4, 0.55, 0.3, 0.06), -30)


@track('archive', 'amb')
def archive():
    # dry, close, very quiet; paper resting its weight; rails creak a few aisles away
    y = bed(D, -5, 40, 420, 0.24, 0.1, 0.3) + bed(D, -1, 2500, 8000, 0.008) + fluoro(D, 50, 0.028, 0.5)
    e = st()
    spread(e, lambda k: paper(rnd(0.3, 0.9), 260, None, 1000, 6000) * 1.0, 11, (0.012, 0.035))
    for q, p, f in ((3.6, 0.7, 210), (12.1, -0.7, 170), (20.0, 0.3, 250)):
        d = 1.5
        r = seg(d, [(0, 9), (0.6, 24), (d, 7)])
        c = np.diff(np.floor(np.cumsum(r) / C.sr), prepend=0) > 0
        k = wood(0.12, f, 0.02) + 0.4 * metal(0.12, f * 3.3, 6, 0.02)
        drop(e, unit(conv(c.astype(float), k)) * swell(d, 0.2, 0.7), q, p, 0.05)
    # somebody turns a page
    for q, p in ((7.7, -0.4), (16.6, 0.5)):
        x = noise(0.4, -1, 900, 7000) * swell(0.4, 0.22, 0.16) + 0.5 * paper(0.4, 900, swell(0.4, 0.25, 0.1))
        drop(e, unit(x), q, p, 0.035)
    t = tt(D)
    y += np.stack([tone(D, 33, [1, 0.6], 0.06)[0]] * 2) * (0.6 + 0.4 * np.sin(TAU * t / 8))
    return out(hall(y + e, 0.7, 0.25, 0.15, 0.015), -33)


@track('exec', 'amb')
def exec_():
    # money is quiet: thick carpet, good air, a long-case clock in the next room
    y = bed(D, -6, 40, 500, 0.24, 0.1, 0.2) + bed(D, -2, 600, 3000, 0.010) + bed(D, -4, 150, 900, 0.02, 0.4, 0.8)
    e = st()
    for q in range(int(D)):
        x = wood(0.2, 620 if q % 2 else 540, 0.016) + 0.35 * metal(0.2, 1900 if q % 2 else 1700, 6, 0.025) + 0.5 * wood(0.2, 170, 0.03)
        drop(e, unit(x), q + 0.004 * (q % 2), 0.45, 0.13)
    for q, f in ((8.0, 98), (16.0, 98)):  # it strikes, a floor below
        x = flt(modes(6.0, [f, f * 2, f * 2.4, f * 3, f * 4.02], [2.4, 1.5, 1.2, 0.9, 0.5], [0.6, 1, 0.5, 0.35, 0.2], 0.002), ('lp', 700))
        drop(e, unit(x), q, -0.3, 0.05)
    x = flt(rain(D, 120, 900, 2600, 0.002, 0.03), ('lp4', 1100), circ=True)
    drop(e, unit(wood(0.6, 95, 0.05) * np.sin(TAU * 15 * tt(0.6)) ** 2), 12.6, -0.8, 0.03)
    return out(hall(y + e + x, 0.9, 0.25, 0.25, 0.02), -33)


@track('machine', 'amb')
def machine():
    # 100 bpm, like the music in there: turbines, ledgers, relays, breath
    d = 24.0  # 40 beats at 0.6 s
    t = tt(d)
    y = tone(d, 41, [1, 0.8, 0.5, 0.3, 0.2, 0.15], 0.10) + tone(d, 41.25, [1, 0.6, 0.5, 0.2], 0.08) + bed(d, -5, 30, 700, 0.26, 0.2, 0.3)
    b = np.maximum(0, flt(np.exp(-((t / 1.2) % 1) * 5), ('lp', 22), circ=True))
    y += bed(d, -4, 50, 400, 0.24) * b + bed(d, -1, 1200, 6000, 0.02) * (0.3 + 0.7 * np.sin(TAU * t / 2.4) ** 2)
    e = st(d)
    for q in range(80):
        drop(e, office('key', q % 3), q * 0.3 + (0.004 if q % 2 else 0), -0.6 if q % 3 else 0.6, 0.045 + 0.03 * (q % 5 == 0))
    for q in range(20):
        drop(e, office('lever', q % 2), q * 1.2 + 0.6, 0.35, 0.05)
    for q in range(5):
        x = metal(2.4, 74, 14, 0.9, 0.004, damp=0.6) + 1.2 * thump(2.4, 70, 36, 0.05, 0.35)
        drop(e, x, q * 4.8, 0, 0.12)
        s = burst(1.6, 0.5, 700, 6000, -2, 0.06)
        drop(e, s, q * 4.8 + 2.4, -0.8 if q % 2 else 0.8, 0.02)
    f = seg(d, [(0, 96), (6, 108), (12, 96), (18, 88), (d, 96)])
    y += 0.03 * np.stack([throat(d, f, [(420, 90, 1), (760, 110, 0.7), (2500, 300, 0.15)], 0.2, 0.5, circ=True) * lfo_noise(d, 0.3, 0, 1) for _ in range(2)])
    return out(hall(y + e, 2.6, 0.45, 0.3, 0.05), -29)


@track('storm', 'amb')
def storm():
    # outside: rain in sheets, gutters, wind around a corner, thunder two streets off
    d = 28.0
    y = rain(d, 1300, 1200, 6500, 0.0012, 0.045) + bed(d, -2, 400, 9000, 0.09, 0.4, 0.5) + bed(d, -5, 35, 500, 0.24, 0.25, 0.7)
    for ch in range(2):  # wind: a whistle that wanders with the gusts
        g = lfo_noise(d, 0.35, 0, 1)
        y[ch] += 0.10 * tvf(noise(d, -2, 150, 3000), lambda tm, z, g=g: resp('bp', 280 + 520 * _env(g, tm), 5.0, 0, z), circ=True) * g ** 2 * 3
    e = st(d)
    spread(e, lambda k: drip(lrnd(350, 900)), 26, (0.03, 0.10), 0.9)
    for q, p in ((8.0, -0.6), (21.0, 0.5)):
        m = 7.0
        x = noise(m, -6, 28, 260) * seg(m, [(0, 0), (0.25, 0.5), (0.9, 1), (1.6, 0.45), (2.4, 0.8), (4, 0.25), (m, 0)]) * lfo_noise(m, 5, 0.3, 1)
        drop(e, x, q, p, 0.085)
    return out(hall(y + e, 1.4, 0.2, 0.3, 0.06), -27)


def _env(g, tm):
    return g[np.clip((tm * C.sr).astype(int), 0, len(g) - 1)]
