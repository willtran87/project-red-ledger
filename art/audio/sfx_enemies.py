"""The staff. Each enemy has one material and one gesture for its warning, so the
player can tell with eyes shut what is about to happen and from where."""
from dsp import *
from sfx import snd
from sfx_weapons import clack, click, crack, hiss, blast, spring, zap
from sfx_player import bellk

ALERT, ATTACK, FIRE, PAIN, DEATH, IDLE = -15.5, -14.0, -14.5, -17.0, -15.0, -27.0


def family(name, alert, attack, fire, pain, death, idle):
    snd(name + '_alert', 2, loud=ALERT, squash=6, fade=0.12)(alert)
    snd(name + '_attack', 2, loud=ATTACK, squash=7, fade=0.04)(attack)
    snd(name + '_fire', 2, loud=FIRE, squash=6, fade=0.1)(fire)
    snd(name + '_pain', 2, loud=PAIN, squash=6, fade=0.06)(pain)
    snd(name + '_death', 2, loud=DEATH, squash=6, fade=0.3)(death)
    snd(name + '_idle_loop', 1, loud=IDLE, loop=True)(idle)


def forms(d, *tracks):
    """tracks: (points or number, bandwidth, gain)"""
    return [(seg(d, f, log=True) if isinstance(f, list) else f, bw, g) for f, bw, g in tracks]


def bank(x, fm_, circ=False, dry=0.0):
    def H(tm, z):
        h = dry
        for i, (ff, bw, g) in enumerate(fm_):
            fr = _f(ff, tm)
            h = h + g * (-1) ** i * resp('bp', fr, np.maximum(fr / bw, 0.6), 0, z)
        return h
    return tvf(x, H, circ=circ)


def _f(v, tm):
    if np.ndim(v) == 0:
        return np.full(len(tm), float(v))
    return v[np.clip((tm * C.sr).astype(int), 0, len(v) - 1)]


def whisper(d, voices=8, rate=5, circ=False, lo=0.0):
    """A crowd reading small print under its breath."""
    y = np.zeros(ns(d))
    for v in range(voices):
        k = rnd(0.85, 1.25)
        r = rate * rnd(0.8, 1.25)
        F1 = lfo_noise(d, r, 320, 850) * k
        F2 = lfo_noise(d, r, 950, 2400) * k
        F3 = lfo_noise(d, r, 2400, 3300) * k
        a = np.clip(lfo_noise(d, r * 1.6, -0.35, 1.0), 0, 1) ** 1.3
        s = np.clip(lfo_noise(d, r, -1.6, 1.0), 0, 1)
        n = noise(d, -1, 250, 9000)
        y += bank(n * a, [(F1, 130, 0.8), (F2, 170, 1.0), (F3, 260, 0.7)], circ) * rnd(0.5, 1)
        y += 0.22 * flt(noise(d, 0, 3500, 9500) * s, ('pk', rnd(4500, 6500), 2, 8), circ=circ)
    return unit(y)


# ---------------------------------------------------------------- returned mail

def rip(d, rate, F, env, raw=0.45):
    """The snarl: paper tearing at the speed of a growl, through a mouth."""
    s = tear(d, rate, None, 350, 8000)
    g = throat(d, np.asarray(rate) * 0.5, F, 0.6, 0.9, 0.8, 0.5, 0.06)
    return (unit(bank(s, F, dry=0.12)) * 0.9 + 0.5 * unit(g) + raw * unit(s)) * env


def mail_alert(i):
    d = [0.85, 0.75][i]
    r = seg(d, [(0, 60), (0.12, 190), (0.4, [150, 230][i]), (d, 70)], log=True)
    F = forms(d, ([(0, 420), (0.2, 900), (d, 500)], 160, 1), ([(0, 1100), (0.2, 1800), (d, 1200)], 240, 0.9), (2900, 400, 0.5))
    x = rip(d, r, F, swell(d, 0.05, 0.4, 1))
    fl = unit(paper(d, 1200, swell(d, 0.03, 0.5), 1500, 8000)) * (0.6 + 0.4 * sine(23, d))
    return room(drive(mix(d, (x, 1), (fl, 0.4), (unit(tear(0.2, 1500, dec(0.2, 0.08))), 0.5)), 2.2), 0.25, 0.12)


def mail_attack(i):
    d = 0.5
    r = seg(d, [(0, 90), (d, [520, 610][i])], log=True)
    F = forms(d, ([(0, 500), (d, 1500)], 220, 1), ([(0, 1300), (d, 3400)], 320, 1))
    return drive(rip(d, r, F, seg(d, [(0, 0.15), (d * 0.92, 1), (d, 0)])), 2.6)


def mail_fire(i):
    d = 0.32
    f = seg(d, [(0, 900), (0.05, 3800), (d, 900)], log=True)
    sw = unit(sweepf(noise(d, 0, 300, 13000), 'bp', f, 1.2)) * seg(d, [(0, 0), (0.03, 1), (0.12, 0.35), (d, 0)])
    return drive(mix(d, (sw, 0.9), (unit(tear(0.14, 1900, dec(0.14, 0.05))), 0.9, 0.02), (body(d, [230, 260][i], 90, 0.012, 0.03), 0.7, 0.03), (unit(paper(0.2, 4000, dec(0.2, 0.05))), 0.6, 0.03), (crack(0.03, 0.003, 1500, 9000), 0.5, 0.03)), 2)


def mail_pain(i):
    d = 0.32
    r = seg(d, [(0, [330, 400][i]), (d, 110)], log=True)
    F = forms(d, ([(0, 1100), (d, 600)], 200, 1), ([(0, 2400), (d, 1400)], 300, 0.9))
    return drive(rip(d, r, F, dec(d, 0.11, 0.003)), 2)


def mail_death(i):
    d = [1.25, 1.1][i]
    r = seg(d, [(0, 420), (0.25, 160), (d, 45)], log=True)
    F = forms(d, ([(0, 1200), (0.3, 700), (d, 350)], 190, 1), ([(0, 2500), (d, 1000)], 280, 0.8))
    x = rip(d, r, F, seg(d, [(0, 0), (0.01, 1), (0.35, 0.6), (d, 0)]))
    fan = unit(paper(d, seg(d, [(0, 7000), (0.2, 3500), (d, 80)]), seg(d, [(0, 1), (0.3, 0.6), (d, 0.05)]), 1300, 9000))
    fl = unit(noise(d, -1, 700, 7000) * np.maximum(0, sine(seg(d, [(0, 34), (d, 9)]))) ** 3) * swell(d, 0.2, 0.8, 1)
    return room(drive(mix(d, (x, 0.9), (fan, 0.8), (fl, 0.25), (body(0.4, 200, 70, 0.015, 0.05), 0.6)), 2), 0.3, 0.12)


def mail_idle(i):
    d = 3.0
    e = np.clip(lfo_noise(d, 3, -0.3, 1), 0, 1) ** 1.5
    p = unit(paper(d, 500, None, 1200, 6500, circ=True) * e)
    g = np.zeros(ns(d))
    for at in (0.35, 1.6, 2.3):
        L = rnd(0.35, 0.6)
        r = seg(L, [(0, 50), (L / 2, 75), (L, 48)])
        add(g, rip(L, r, forms(L, (520, 150, 1), (1300, 220, 0.6)), swell(L, L / 2, L / 2, 1), 0.2), ns(at), rnd(0.6, 1), circ=True)
    return p + 0.8 * unit(g)


family('mail', mail_alert, mail_attack, mail_fire, mail_pain, mail_death, mail_idle)


# ----------------------------------------------------------------- desk warden

def servo(d, f, load=0.3, circ=False):
    """Small geared motor. f is the gear-mesh pitch."""
    n = len(f)
    p = pulse(f, pw=0.3) * 0.5 + 0.5 * saw(f * 2.02) + 0.35 * saw(f * 0.251)
    x = flt(p, ('bp', 1500, 0.7), ('pk', 2700, 3, 8), circ=circ)
    return unit(x + load * unit(noise(n, 0, 800, 7000)) * 0.12)


def buzz(d, f=112, hard=6):
    """Bakelite buzzer: an armature slapping its stop, in a small hollow box."""
    x = np.tanh(hard * sine(np.full(ns(d), float(f)))) + 0.4 * pulse(np.full(ns(d), float(f)), pw=0.2)
    x = np.diff(x, prepend=0)
    return unit(flt(x, ('pk', 740, 2, 10), ('pk', 1900, 3, 8), ('hp', 200), ('lp', 6500)))


def relay(y, times, g=0.7, f=1900):
    for t in times:
        add(y, clack(f * rnd(0.92, 1.08), 0.006, 620), ns(t), g * rnd(0.8, 1.1))
    return y


def warden_alert(i):
    d = 0.95
    y = relay(np.zeros(ns(d)), [0, 0.05, 0.09, [0.3, 0.34][i]], 0.8)
    sv = servo(0.42, seg(0.42, [(0, 240), (0.1, 520), (0.35, [610, 560][i]), (0.42, 300)], log=True)) * swell(0.42, 0.03, 0.05, 1)
    b = buzz(0.17, [118, 104][i]) * swell(0.17, 0.006, 0.02, 1)
    return room(mix(d, (y, 1), (sv, 0.55, 0.06), (b, 0.75, 0.5), (b, 0.75, 0.72)), 0.2, 0.12, 0.5)


def warden_attack(i):
    # three relays and a lamp coming up to red
    d = 0.62
    y = relay(np.zeros(ns(d)), [0, 0.12, 0.24], 1.0, 1500)
    f = seg(d, [(0, 300), (d, [960, 1040][i])], log=True)
    ch = (pulse(f, pw=0.35) + 0.5 * saw(f * 1.5)) * (0.5 + 0.5 * np.sign(sine(seg(d, [(0, 14), (d, 34)]))))
    ch = flt(ch, ('bp', 1700, 0.6)) * seg(d, [(0, 0.15), (d * 0.95, 1), (d, 0)])
    hm = hum(120, d, [0.5, 0.6, 0.5, 0.3, 0.3, 0.2, 0.2]) * seg(d, [(0, 0.2), (d, 1)])
    return drive(mix(d, (y, 0.9), (unit(ch), 0.65), (unit(hm), 0.3)), 1.8)


def warden_fire(i):
    d = 0.42
    k = [1, 1.08][i]
    z = zap(d, 2900 * k, 620 * k, 0.03, 0.05, 240, 2.5)
    x = mix(d, (z, 0.55), (crack(0.05, 0.006, 1200, 12000), 0.8), (body(d, 280 * k, 95, 0.012, 0.035), 0.8), (unit(modes(d, [1480 * k, 2230 * k, 3700 * k], 0.07, [1, 0.6, 0.4], 0.0001)), 0.25), (clack(1200, 0.02, 380), 0.35, 0.09))
    return room(glue(x, 0.4, 0.85, 1.4, 2.8), 0.25, 0.14, 0.5)


def warden_pain(i):
    d = 0.34
    sv = servo(d, seg(d, [(0, [900, 1050][i]), (d, 280)], log=True) * (1 + 0.05 * sine(37, d))) * dec(d, 0.12, 0.003)
    return drive(mix(d, (clack(780, 0.025, 330), 0.9), (sv, 0.7), (buzz(0.09, 140) * dec(0.09, 0.05), 0.5, 0.03)), 2)


def warden_death(i):
    d = 1.45
    f = seg(d, [(0, 820), (0.1, 900), (d, 55)], log=True)
    sv = servo(d, f * (1 + 0.08 * lfo_noise(d, 14, -1, 1))) * seg(d, [(0, 0), (0.02, 1), (0.8, 0.6), (d, 0)])
    y = np.zeros(ns(d))
    relay(y, np.cumsum(R.exponential(0.045, 14)), 0.7)
    for k in range(9):
        add(y, unit(metal(0.25, lrnd(500, 1900), 8, 0.05, 0.0001)), ns(0.35 + R.exponential(0.25)), rnd(0.15, 0.6))
    arc = scatter(d, seg(d, [(0, 2500), (0.3, 500), (d, 10)]), [burst(0.004, 0.0004, 2500, 14000) for _ in range(5)], 1.4)
    fall = mix(0.5, (body(0.4, 190, 65, 0.015, 0.06, 0.8), 1), (wood(0.4, 160, 0.05), 0.8), (clack(620, 0.04, 210), 0.6))
    return room(drive(mix(d, (crack(0.06, 0.008, 700, 9000), 0.7), (sv, 0.5), (y, 0.6), (unit(arc), 0.35), (fall, 0.9, [0.52, 0.6][i])), 2), 0.35, 0.14)


def warden_idle(i):
    d = 3.0
    n = ns(d)
    h = hum(120, d, [0.5, 0.4, 0.4, 0.2, 0.25, 0.1, 0.1])
    y = np.zeros(n)
    for at, a, b in ((0.3, 300, 420), (1.15, 420, 260), (2.2, 260, 300)):
        L = 0.28
        add(y, servo(L, seg(L, [(0, a * 0.6), (0.06, a), (0.2, b), (L, b * 0.6)], log=True)) * swell(L, 0.03, 0.04, 1), ns(at), 0.7, circ=True)
        add(y, clack(1800, 0.006, 600), ns(at - 0.01), 0.5, circ=True)
        add(y, clack(1500, 0.006, 600), ns(at + L), 0.45, circ=True)
    return 0.3 * unit(h) + 0.8 * unit(y)


family('warden', warden_alert, warden_attack, warden_fire, warden_pain, warden_death, warden_idle)


# ----------------------------------------------------------------- ember clerk

def embers(d, dens, env=None, circ=False):
    ks = [burst(0.006, rnd(0.0003, 0.0015), lrnd(900, 4000), 14000) for _ in range(8)]
    y = scatter(d, dens, ks, 1.3, circ)
    fl = unit(noise(d, -4, 60, 1800)) * lfo_noise(d, 11, 0.4, 1)
    y = unit(y) + 0.35 * fl
    return y if env is None else y * env


def moan(d, f, F1, F2, breath=1.2, circ=False):
    """Hollow: narrow low formants, a lot of air, a chest like a chimney."""
    v = throat(d, f, [(F1, 70, 1), (F2, 110, 0.55), (2600, 300, 0.12)], 0.2, breath, 0.3, 0.0, 0.012, circ)
    v2 = throat(d, np.asarray(f) * 1.498, [(F1, 60, 1), (F2, 100, 0.4)], 0.2, breath, 0.3, 0.0, 0.012, circ)
    return unit(unit(v) + 0.35 * unit(v2))


def clerk_alert(i):
    d = 1.2
    f = seg(d, [(0, 105), (0.4, [165, 150][i]), (d, 92)], log=True)
    m = moan(d, f, seg(d, [(0, 330), (0.4, 620), (d, 360)], log=True), seg(d, [(0, 750), (0.4, 1050), (d, 700)], log=True)) * swell(d, 0.18, 0.6, 1.2)
    return room(drive(mix(d, (m, 1), (embers(d, 900, swell(d, 0.05, 0.7, 1)), 0.45)), 1.8), 0.5, 0.2, 0.25)


def clerk_attack(i):
    # breath drawn in through hot coals
    d = 0.68
    t = seg(d, [(0, 0.08), (d * 0.94, 1), (d, 0)]) ** 1.4
    air = unit(sweepf(noise(d, 0, 200, 9000), 'bp', seg(d, [(0, 420), (d, [2100, 2400][i])], log=True), 3.5)) * t
    m = moan(d, seg(d, [(0, 120), (d, [250, 275][i])], log=True), seg(d, [(0, 350), (d, 780)], log=True), seg(d, [(0, 800), (d, 1500)], log=True), 0.6) * t
    return drive(mix(d, (air, 0.6), (m, 0.9), (embers(d, seg(d, [(0, 300), (d, 4500)]), t), 0.7)), 2)


def clerk_fire(i):
    d = 0.6
    f = seg(d, [(0, 5200), (0.12, 1700), (d, 420)], log=True)
    wh = unit(sweepf(noise(d, -2, 60, 14000), 'lp', f, 1.1)) * seg(d, [(0, 0), (0.012, 1), (0.14, 0.6), (d, 0)])
    return room(glue(mix(d, (wh, 1), (body(d, [170, 185][i], 60, 0.025, 0.07, 0.9), 0.8), (embers(d, seg(d, [(0, 5000), (d, 300)]), dec(d, 0.18)), 0.45)), 0.45, 0.8, 1.4, 2.4, 170, 4), 0.3, 0.12)


def clerk_pain(i):
    d = 0.4
    m = moan(d, seg(d, [(0, [260, 235][i]), (d, 120)], log=True), seg(d, [(0, 900), (d, 480)], log=True), seg(d, [(0, 1500), (d, 900)], log=True), 0.8) * dec(d, 0.14, 0.004)
    return drive(mix(d, (m, 1), (embers(d, 2600, dec(d, 0.1)), 0.7), (body(0.2, 170, 80, 0.012, 0.03), 0.4)), 2.2)


def clerk_death(i):
    d = 1.7
    m = moan(d, seg(d, [(0, [230, 210][i]), (0.3, 180), (d, 62)], log=True), seg(d, [(0, 850), (d, 280)], log=True), seg(d, [(0, 1300), (d, 620)], log=True), 1.0) * seg(d, [(0, 0), (0.02, 1), (0.6, 0.7), (d, 0)])
    out = unit(sweepf(noise(d, 0, 300, 14000), 'lp', seg(d, [(0, 9000), (d, 500)], log=True), 0.8)) * seg(d, [(0, 0.8), (0.08, 0.35), (0.9, 0.3), (d, 0)])
    return room(drive(mix(d, (m, 1), (embers(d, seg(d, [(0, 5000), (0.4, 1500), (d, 60)]), seg(d, [(0, 1), (d, 0.2)])), 0.6), (out, 0.35), (body(0.4, 150, 55, 0.02, 0.07, 0.8), 0.6, 0.75)), 1.9), 0.6, 0.18, 0.25)


def clerk_idle(i):
    d = 4.0
    m = np.zeros(ns(d))
    for at, f in ((0.2, 98), (2.2, 88)):
        L = 1.5
        add(m, moan(L, seg(L, [(0, f), (0.6, f * 1.12), (L, f * 0.9)]), seg(L, [(0, 300), (0.7, 420), (L, 300)]), 720.0, 1.5) * swell(L, 0.6, 0.8, 1), ns(at), 1, circ=True)
    return embers(d, 260, circ=True) * 0.8 + 0.7 * m


family('clerk', clerk_alert, clerk_attack, clerk_fire, clerk_pain, clerk_death, clerk_idle)


# -------------------------------------------------------------- exposure hound

def ratchet(d, rate, f=1500, g=None):
    y = np.zeros(ns(d))
    h = np.flatnonzero(np.diff(np.floor(phase(rate, ns(d))), prepend=-1) > 0)
    ks = [clack(f * k, 0.005, f * 0.33) for k in (1, 1.05, 0.96)]
    for j, a in enumerate(h):
        add(y, ks[j % 3], a, 1.0 if g is None else g[a])
    return y


def binder(k=1.0):
    """A lever-arch file slammed: boards, then rings."""
    return mix(0.35, (body(0.3, 260 * k, 92 * k, 0.011, 0.035, 0.8), 1), (unit(wood(0.3, 260 * k, 0.03, 0.0006)), 0.8), (unit(burst(0.2, 0.012, 400, 6000, -1.5)), 0.7),
               (unit(metal(0.3, 1150 * k, 9, 0.05, 0.00006, 'bar')), 0.35, 0.012), (unit(paper(0.15, 2500, dec(0.15, 0.035))), 0.25))


def bark(k=1.0):
    d = 0.3
    v = throat(d, seg(d, [(0, 150 * k), (0.05, 210 * k), (d, 90 * k)], log=True), forms(d, ([(0, 500), (0.05, 950 * k), (d, 450)], 170, 1), ([(0, 1200), (0.05, 1900 * k), (d, 1100)], 260, 0.7), (3000, 450, 0.3)), 0.7, 0.7, 0.9, 0.6, 0.05) * seg(d, [(0, 0), (0.012, 1), (0.1, 0.5), (d, 0)])
    return mix(0.36, (binder(k), 1), (np.tanh(2.5 * unit(v)), 0.7))


def hound_alert(i):
    d = 0.95
    k = [1, 0.9][i]
    return room(drive(mix(d, (bark(k), 1), (bark(k * 1.07), 0.9, 0.24), (bark(k * 0.96), 1, [0.5, 0.42][i]), (ratchet(0.3, seg(0.3, [(0, 70), (0.3, 25)])), 0.3, 0.62)), 2), 0.3, 0.15, 0.4)


def hound_attack(i):
    # it winds itself up, and stops: that silence is the leap
    d = 0.6
    r = seg(d, [(0, 16), (d * 0.86, [95, 110][i]), (d, 110)], log=True)
    e = seg(d, [(0, 0.35), (d * 0.86, 1), (d * 0.87, 0), (d, 0)])
    g = throat(d, seg(d, [(0, 62), (d, 105)]), forms(d, (420, 150, 1), (1100, 220, 0.6)), 0.8, 0.8, 0.9, 0.7, 0.05) * e
    sp = sine(seg(d, [(0, 500), (d, 1900)], log=True)) * e ** 2 * 0.2
    return drive(mix(d, (ratchet(d, r, 1700, e), 1), (unit(g), 0.6), (sp, 0.7), (clack(900, 0.03, 260), 0.9, d * 0.87)), 2)


def hound_fire(i):
    d = 0.5
    sw = unit(sweepf(noise(d, -1, 150, 9000), 'bp', seg(d, [(0, 700), (0.1, 2300), (d, 600)], log=True), 1.1)) * seg(d, [(0, 0), (0.06, 1), (d, 0)])
    return room(glue(mix(d, (bark([1.12, 1.2][i]), 1), (sw, 0.45), (binder(1.25), 0.8, 0.13), (spring(0.2, 2600, 900, 0.05), 0.12)), 0.42, 0.85, 1.4, 2.4, 170, 3), 0.2, 0.12)


def hound_pain(i):
    d = 0.38
    v = throat(d, seg(d, [(0, [420, 480][i]), (0.06, [560, 620][i]), (d, 260)], log=True), forms(d, ([(0, 900), (d, 700)], 170, 1), (2100, 260, 0.8)), 0.4, 0.5, 0.8, 0.2, 0.04) * seg(d, [(0, 0), (0.008, 1), (0.12, 0.6), (d, 0)])
    return drive(mix(d, (unit(v), 0.8), (binder(1.35), 0.6), (ratchet(0.15, np.full(ns(0.15), 60.0)), 0.3, 0.08)), 2)


def hound_death(i):
    d = 1.4
    v = throat(0.8, seg(0.8, [(0, 520), (0.15, 430), (0.8, 90)], log=True), forms(0.8, ([(0, 950), (0.8, 420)], 170, 1), ([(0, 2100), (0.8, 1100)], 260, 0.6)), 0.6, 0.7, 0.8, 0.4, 0.05) * seg(0.8, [(0, 0), (0.01, 1), (0.4, 0.5), (0.8, 0)])
    y = ratchet(1.1, seg(1.1, [(0, 90), (1.1, 5)], log=True), 1500)
    for k in range(3):
        pass
    x = mix(d, (unit(v), 0.8), (binder(0.85), 1), (y, 0.4, 0.15), (binder(0.7), 0.9, [0.55, 0.63][i]), (binder(0.95), 0.35, [0.74, 0.8][i]), (unit(paper(0.8, seg(0.8, [(0, 3000), (0.8, 60)]), swell(0.8, 0.1, 0.6, 1))), 0.3, 0.5), (unit(metal(0.5, 700, 10, 0.12, 0.0001)), 0.25, 0.55))
    return room(drive(x, 2), 0.35, 0.15)


def hound_idle(i):
    d = 2.4
    y = np.zeros(ns(d))
    # two wheels, slightly different, rolling: click, click-click
    for r, f, g in ((5, 1500, 0.8), (5, 1900, 0.5)):
        n = int(r * d)
        for k in range(n):
            add(y, clack(f * rnd(0.97, 1.03), 0.005, 500), ns(k / r + (0.06 if f > 1600 else 0)), g * rnd(0.6, 1), circ=True)
    pant = np.zeros(ns(d))
    for k in range(6):
        L = 0.22
        n = bank(noise(L, -1, 200, 7000), forms(L, (620 if k % 2 else 460, 180, 1), (1500 if k % 2 else 1200, 260, 0.7)))
        add(pant, unit(n) * swell(L, 0.08, 0.13, 1), ns(k * 0.4), 0.7 if k % 2 else 1, circ=True)
    sq = unit(flt(noise(d, -2, 200, 4000), ('bp', 900, 1), circ=True)) * (0.5 + 0.5 * sine(5 / 2.4 * 2, d))
    return y + 0.5 * pant + 0.12 * sq


family('hound', hound_alert, hound_attack, hound_fire, hound_pain, hound_death, hound_idle)


# -------------------------------------------------------------- coverage drone

def ping(f, t=0.5, g=1.0):
    x = modes(t, [f, f * 1.003, f * 2.0], [0.11, 0.13, 0.04], [1, 0.7, 0.12], 0.0008, ph=0)
    s = np.zeros(ns(t))
    for at, a in ((0, 1), (0.085, 0.35), (0.17, 0.2), (0.27, 0.1)):
        add(s, x, ns(at), a)
    return s * g


def fan(d, blades, rate, circ=False):
    """Blade-pass chop on wind."""
    c = 0.5 + 0.5 * sine(np.broadcast_to(np.asarray(rate, float) * blades, (ns(d),)))
    n = flt(noise(d, -3, 90, 6000), ('pk', 700, 1, 5), circ=circ)
    return unit(n * (0.35 + 0.65 * c ** 2))


def drone_alert(i):
    d = 1.0
    f = [1480, 1330][i]
    m = servo(d, seg(d, [(0, 180), (0.3, 420), (d, 380)], log=True)) * swell(d, 0.1, 0.4, 1)
    return room(mix(d, (ping(f), 0.8), (ping(f * 1.26), 0.9, 0.2), (m, 0.22), (fan(d, 4, seg(d, [(0, 12), (0.4, 26), (d, 24)])) * swell(d, 0.1, 0.4, 1), 0.35)), 0.4, 0.15, 0.6)


def drone_attack(i):
    # sonar closing in
    d = 0.7
    x = np.zeros(ns(d))
    at, g = 0.0, 0.18
    while at < d - 0.05:
        k = at / d
        f = [1760, 1980][i] * (1 + 0.42 * k)
        add(x, modes(0.1, [f, f * 2.01], [0.028, 0.012], [1, 0.25], 0.0008, ph=0), ns(at), 0.6 + 0.4 * k)
        at += g
        g *= 0.78
        g = max(g, 0.035)
    ln = servo(d, seg(d, [(0, 300), (d, 1300)], log=True)) * seg(d, [(0, 0.1), (d * 0.95, 1), (d, 0)])
    return drive(mix(d, (x, 1), (flt(ln, ('hp', 500)), 0.09)), 1.3)


def drone_fire(i):
    d = 0.36
    k = [1, 0.92][i]
    f = seg(d, [(0, 2600 * k), (0.07, 900 * k), (d, 420 * k)], log=True)
    p = (pulse(f, pw=0.25) + sine(f * 2)) * dec(d, 0.06, 0.0006)
    return glue(mix(d, (flt(p, ('lp', 6500)), 0.6), (crack(0.03, 0.004, 1800, 12000), 0.7), (body(d, 240, 110, 0.012, 0.025), 0.6), (ping(2100 * k, 0.3), 0.18, 0.02)), 0.35, 0.88, 1.3, 2.2, 170, 2)


def drone_pain(i):
    d = 0.32
    f = seg(d, [(0, [1500, 1700][i]), (0.05, 700), (0.1, 1300), (d, 420)], log=True)
    return drive(mix(d, (clack(1250, 0.03, 420), 0.9), (servo(d, f) * dec(d, 0.11), 0.7), (modes(d, [2350, 3120], 0.05, [0.5, 0.4], 0.0001), 0.4)), 2)


def drone_death(i):
    d = 1.6
    sp = seg(d, [(0, 26), (0.2, 34), (0.85, 7), (d, 3)], log=True)
    f = seg(d, [(0, 700), (0.15, 1100), (0.9, 170), (d, 80)], log=True) * (1 + 0.1 * sine(seg(d, [(0, 19), (d, 6)])))
    cr = mix(0.6, (clack(560, 0.05, 200), 1), (body(0.4, 200, 75, 0.014, 0.05), 1), (unit(glass(0.5, 2600, 12, 0.05)), 0.45, 0.01), (unit(metal(0.5, 830, 10, 0.1, 0.0001)), 0.5))
    y = np.zeros(ns(d))
    for k in range(10):
        add(y, unit(metal(0.2, lrnd(900, 3500), 6, 0.03, 0.00006)), ns(1.0 + R.exponential(0.14)), rnd(0.1, 0.4))
    return room(drive(mix(d, (servo(d, f) * seg(d, [(0, 1), (0.9, 0.6), (0.95, 0), (d, 0)]), 0.55), (fan(d, 4, sp) * seg(d, [(0, 1), (0.92, 0.7), (0.95, 0), (d, 0)]), 0.5), (crack(0.05, 0.007, 900, 9000), 0.6), (cr, 1.1, 0.93), (y, 0.5)), 2), 0.35, 0.14)


def drone_idle(i):
    d = 2.0
    f = 340.0 + 0 * tt(d)
    y = np.zeros(ns(d))
    add(y, ping(1480, 0.7), ns(0.1), 0.5, circ=True)
    tick = np.zeros(ns(d))
    for k in range(48):  # film gate, 24 frames a second
        add(tick, clack(2300, 0.003, 900), ns(k / 24), 0.3 if k % 2 else 0.4, circ=True)
    return 0.55 * fan(d, 4, 24, True) + 0.18 * servo(d, f, circ=True) + 0.5 * tick + y


family('drone', drone_alert, drone_attack, drone_fire, drone_pain, drone_death, drone_idle)


# -------------------------------------------------------------- liability mass

def gurgle(d, f0, count, lo=90, hi=700, rough=0.9, circ=False, env=None):
    """Wax and water: bubbles inside a throat too big to be one."""
    b = unit(bubbles(d, count, lo, hi, env, circ))
    F = [(lfo_noise(d, 4, 180, 420), 90, 1), (lfo_noise(d, 5, 500, 950), 160, 0.55), (1900, 400, 0.12)]
    v = unit(throat(d, f0, F, rough, 0.8, 0.9, 0.8, 0.08, circ)) * (0.35 + 0.65 * lfo_noise(d, 13, 0, 1))
    return 0.75 * b + 0.8 * v


def slop(d, tau=0.05):
    n = unit(sweepf(noise(d, -2, 100, 5000), 'bp', seg(d, [(0, 420), (0.04, 1100), (d, 300)], log=True), 1.6)) * dec(d, tau, 0.002)
    return n + 0.6 * unit(bubbles(d, int(d * 70), 200, 1300, dec(d, tau * 1.5)))


def mass_alert(i):
    d = 1.35
    f = seg(d, [(0, 34), (0.5, [58, 50][i]), (d, 30)], log=True)
    return room(drive(mix(d, (gurgle(d, f, 60, env=swell(d, 0.3, 0.8, 1)) * swell(d, 0.15, 0.6, 1), 1), (body(0.6, 95, 38, 0.04, 0.14, 0.8), 0.7), (slop(0.4, 0.08), 0.35, 0.1)), 2.4), 0.5, 0.15, 0.15)


def mass_attack(i):
    # a swallow: pitch dives, then something the size of a door comes up
    d = 0.75
    dn = throat(d, seg(d, [(0, 120), (0.3, 40), (d, [96, 108][i])], log=True), forms(d, ([(0, 700), (0.3, 190), (d, 620)], 100, 1), ([(0, 1300), (0.3, 520), (d, 1250)], 160, 0.6)), 0.7, 0.8, 0.9, 0.7, 0.05) * seg(d, [(0, 0.5), (0.3, 0.6), (d * 0.94, 1), (d, 0)])
    bl = bubble(110, 0.3, 2.6, 0.45) * swell(0.45, 0.2, 0.06, 1)
    return drive(mix(d, (unit(dn), 1), (bl, 0.6, 0.28), (unit(bubbles(d, 40, 160, 1100, seg(d, [(0, 0.2), (d, 1)]))), 0.6)), 2.6)


def mass_fire(i):
    d = 0.7
    k = [1, 0.9][i]
    return room(glue(mix(d, (body(d, 160 * k, 48 * k, 0.03, 0.1, 1.0, 3), 1), (slop(0.5, 0.09), 1), (unit(sweepf(noise(d, -3, 60, 6000), 'lp', seg(d, [(0, 3500), (d, 250)], log=True), 1.4)) * dec(d, 0.13, 0.004), 0.7), (bubble(170 * k, 0.07, 1.8), 0.7, 0.05)), 0.55, 0.8, 1.6, 2.6, 170, 3), 0.35, 0.12, 0.15)


def mass_pain(i):
    d = 0.48
    return drive(mix(d, (gurgle(d, seg(d, [(0, [110, 95][i]), (d, 44)], log=True), 26, 140, 900) * dec(d, 0.16, 0.004), 1), (slop(0.3, 0.05), 0.8), (body(0.3, 140, 60, 0.02, 0.05), 0.5)), 2.3)


def mass_death(i):
    d = 2.1
    f = seg(d, [(0, 90), (0.5, 52), (d, 22)], log=True)
    x = mix(d, (gurgle(d, f, 130, 80, 1100, env=seg(d, [(0, 0.4), (0.5, 1), (d, 0.15)])) * seg(d, [(0, 0), (0.03, 1), (1.0, 0.7), (d, 0)]), 1))
    for at, g in ((0.0, 0.8), (0.5, 0.7), (0.82, 1.0), (1.2, 0.45), (1.45, 0.3)):
        add(x, mix(0.6, (body(0.5, rnd(110, 150), 42, 0.03, 0.09, 1), 0.8), (slop(0.5, 0.09), 0.9)), ns(at + 0.05 * i), g)
    return room(drive(x, 2.3), 0.6, 0.15, 0.15)


def mass_idle(i):
    d = 4.0
    return gurgle(d, 30 + 6 * sine(0.5, d), 55, 80, 480, circ=True)


family('mass', mass_alert, mass_attack, mass_fire, mass_pain, mass_death, mass_idle)


# -------------------------------------------------------------- denial officer

def shutters(d, n=9, f=950):
    """Slats closing one after another."""
    y = np.zeros(ns(d))
    for k in range(n):
        add(y, clack(f * (1 + 0.03 * k) * rnd(0.97, 1.03), 0.014, 340), ns(d * 0.75 * k / n), 0.6 + 0.4 * k / n)
    return y


def stomp(k=1.0):
    d = 0.75
    return mix(d, (body(d, 170 * k, 46 * k, 0.02, 0.1, 1.0, 3), 1.1), (unit(metal(d, 240 * k, 14, 0.12, 0.0006)), 0.45), (clack(560 * k, 0.03, 170), 0.6), (hiss(0.5, 4200, 1700, 0.02, 0.09), 0.3, 0.1), (unit(burst(d, 0.02, 200, 4000, -2)), 0.6))


def vox(d, f, F1, F2, g=1.0):
    """The officer has a voice, but it comes from behind steel."""
    v = throat(d, f, [(F1, 110, 1), (F2, 160, 0.7), (2500, 260, 0.4)], 0.6, 0.3, 0.8, 0.5, 0.02)
    return unit(flt(np.tanh(3 * unit(v)), ('hp', 180), ('pk', 620, 3, 8), ('lp', 4200))) * g


def officer_alert(i):
    d = 1.25
    v = vox(0.5, seg(0.5, [(0, 92), (0.1, [112, 104][i]), (0.5, 74)]), seg(0.5, [(0, 400), (0.15, 700), (0.5, 420)]), seg(0.5, [(0, 1000), (0.15, 1250), (0.5, 900)])) * swell(0.5, 0.03, 0.2, 1)
    return room(glue(mix(d, (shutters(0.42), 0.8), (stomp(), 1, 0.36), (v, 0.7, 0.6)), 0.5, 0.8, 1.5, 2.2, 170, 2), 0.45, 0.16, 0.3)


def officer_attack(i):
    # the two-tone: high low high low, then held
    d = 0.8
    a, b = [(988, 740), (1047, 784)][i]
    f = np.where((tt(d) % 0.16) < 0.08, a, b).astype(float)
    f[ns(0.64):] = a
    x = pulse(f, pw=0.5) + 0.5 * pulse(f * 1.005, pw=0.3)
    x = flt(x, ('lp4', 4200), ('hp', 350), ('pk', 1500, 1.5, 5)) * seg(d, [(0, 0.55), (0.6, 0.9), (0.64, 1), (d - 0.01, 1), (d, 0)])
    hy = hiss(d, 1100, 2600, 0.3, 2.0, 1.5) * seg(d, [(0, 0), (d, 1)])
    return drive(mix(d, (unit(x), 0.75), (hy, 0.25), (shutters(0.22, 6, 1150), 0.7)), 1.5)


def officer_fire(i):
    d = 0.75
    k = [1, 0.94][i]
    x = mix(d, (body(d, 210 * k, 58 * k, 0.018, 0.08, 1, 3), 1.1), (blast(d, 9000, 300, 0.09, 0.07, 5), 0.9), (crack(0.06, 0.008, 900, 11000, 6), 0.8), (unit(metal(d, 520 * k, 14, 0.12, 0.0001)), 0.35), (clack(820, 0.03, 260), 0.4, 0.13))
    return room(glue(x, 0.5, 0.85, 1.6, 4), 0.45, 0.18, 0.35)


def officer_pain(i):
    d = 0.42
    v = vox(d, seg(d, [(0, [150, 135][i]), (d, 80)]), seg(d, [(0, 750), (d, 450)]), seg(d, [(0, 1350), (d, 950)])) * dec(d, 0.13, 0.005)
    return drive(mix(d, (unit(metal(d, 430, 14, 0.09, 0.00015)), 0.7), (clack(780, 0.03, 240), 0.6), (v, 0.8, 0.015), (body(0.2, 180, 80, 0.012, 0.035), 0.6)), 2)


def officer_death(i):
    d = 2.0
    v = vox(1.0, seg(1.0, [(0, 140), (0.2, 118), (1, 46)], log=True), seg(1.0, [(0, 760), (1, 300)]), seg(1.0, [(0, 1300), (1, 700)])) * seg(1.0, [(0, 0), (0.02, 1), (0.6, 0.6), (1, 0)])
    y = np.zeros(ns(d))
    for k in range(14):
        add(y, clack(lrnd(500, 1500), 0.02, 280), ns(0.1 + 1.5 * (k / 14) ** 1.4 + rnd(0, 0.04)), rnd(0.2, 0.7))
    x = mix(d, (v, 0.8), (y, 0.7), (hiss(1.2, 5200, 900, 0.01, 0.35), 0.35), (stomp(0.9), 1.0, [0.95, 1.05][i]), (stomp(1.2), 0.5, [1.25, 1.32][i]), (crack(0.06, 0.01, 700, 9000), 0.6))
    return room(glue(x, 0.5, 0.8, 1.6, 2.6, 170, 2), 0.6, 0.18, 0.3)


def officer_idle(i):
    d = 3.2
    y = np.zeros(ns(d))
    add(y, stomp(1.3), ns(0.1), 0.45, circ=True)
    add(y, stomp(1.22), ns(1.7), 0.4, circ=True)
    add(y, shutters(0.2, 5, 1200), ns(0.9), 0.25, circ=True)
    h = hum(60, d, [0.4, 0.5, 0.4, 0.3, 0.2, 0.2])
    b = unit(flt(noise(d, -2, 150, 3000), ('bp', 600, 1.2), circ=True)) * (0.5 + 0.5 * sine(2 / d, d)) ** 2
    return y + 0.12 * unit(h) + 0.14 * b


family('officer', officer_alert, officer_attack, officer_fire, officer_pain, officer_death, officer_idle)


# ----------------------------------------------------------- bad-faith counsel

def robes(d, env, circ=False):
    n = noise(d, -2, 250, 7000) * (0.3 + 0.7 * lfo_noise(d, 12, 0, 1))
    return unit(flt(n, ('pk', 1300, 0.8, 6), circ=circ)) * env


def lamp(d, f=100.0, amp=1.0):
    return unit(hum(f, d, [0.3, 1, 0.2, 0.7, 0.15, 0.5, 0.1, 0.35, 0.05, 0.25, 0, 0.2, 0, 0.15])) * amp


def counsel_alert(i):
    d = 1.5
    w = whisper(d, 9, 6) * swell(d, 0.35, 0.8, 1)
    c = choir(d, [[38, 45, 51], [37, 44, 50]][i], 1.0) * swell(d, 0.5, 0.8, 1.2)
    return room(mix(d, (w, 0.8), (c, 0.75), (lamp(d) * swell(d, 0.1, 0.6, 1), 0.25), (robes(0.5, swell(0.5, 0.12, 0.35, 1)), 0.5), (bellk(mtof(86), 0.8, 0.4), 0.18, 0.05)), 0.9, 0.3, 0.4, 0.03, tail=0.3)


def choir(d, notes, vowel=1.0, circ=False):
    y = np.zeros(ns(d))
    for m in notes:
        for det in (-0.07, 0.05):
            f = mtof(m + det) * (1 + 0.005 * sine((4.6 if not circ else round(4.6 * d) / d), d))
            y += unit(throat(d, f, [(430 * vowel, 90, 1), (820 * vowel, 130, 0.5), (2600, 300, 0.1)], 0.12, 1.2, 0.3, 0, 0.006 if not circ else 0.0, circ))
    return unit(y)


def counsel_attack(i):
    # every whisper turns towards you and says the same thing at once
    d = 0.85
    e = seg(d, [(0, 0.05), (d * 0.95, 1), (d, 0)]) ** 1.5
    w = whisper(d, 10, 9) * e
    f = seg(d, [(0, 60), (d, [100, 112][i])], log=True)
    h = sweepf(saw(f) + saw(f * 2.01), 'bp', seg(d, [(0, 500), (d, 3000)], log=True), 1.8) * e
    c = choir(d, [[50, 51], [51, 52]][i], 1.2) * e
    return drive(mix(d, (w, 0.8), (unit(h), 0.5), (c, 0.7)), 1.8)


def counsel_fire(i):
    d = 0.7
    f = [980, 880][i]
    x = mix(d, (modes(d, [f, f * 1.06, f * 1.98, f * 2.9], [0.12, 0.12, 0.07, 0.04], [1, 0.9, 0.4, 0.3], 0.0005), 0.4), (unit(sweepf(noise(d, 0, 300, 12000), 'bp', seg(d, [(0, 5000), (d, 600)], log=True), 1.6)) * dec(d, 0.12, 0.003), 0.7),
            (whisper(d, 6, 12) * dec(d, 0.2), 0.5), (body(d, 200, 70, 0.018, 0.06), 0.7), (crack(0.04, 0.005, 1200, 10000), 0.5))
    return room(glue(x, 0.4, 0.8, 1.4, 2, 170, 1), 0.5, 0.2, 0.5)


def counsel_pain(i):
    d = 0.5
    c = choir(d, [[57, 58], [59, 60]][i], 1.4) * dec(d, 0.15, 0.006)
    return drive(mix(d, (c, 0.9), (whisper(d, 5, 12) * dec(d, 0.12), 0.7), (robes(0.3, dec(0.3, 0.08, 0.004)), 0.6), (lamp(0.12, 120) * dec(0.12, 0.05), 0.4)), 1.8)


def counsel_death(i):
    d = 2.2
    e = seg(d, [(0, 0), (0.02, 1), (0.9, 0.7), (d, 0)])
    n = tt(d)
    c = np.zeros(ns(d))
    for m in (50, 51, 57):
        f = mtof(m + [0, 1][i]) * seg(d, [(0, 1.1), (0.3, 1.0), (d, 0.45)], log=True)
        c += unit(throat(d, f, [(seg(d, [(0, 700), (d, 280)]), 90, 1), (seg(d, [(0, 1200), (d, 600)]), 130, 0.6)], 0.2, 1.0, 0.3, 0, 0.01))
    lampdie = lamp(d) * (R.random(ns(d) // 1200 + 1).repeat(1200)[:ns(d)] > 0.35) * seg(d, [(0, 1), (0.7, 0.5), (0.75, 0), (d, 0)])
    return room(drive(mix(d, (unit(c) * e, 0.9), (whisper(d, 8, 8) * seg(d, [(0, 1), (1.2, 0.5), (d, 0)]), 0.6), (lampdie, 0.3), (unit(glass(0.5, 2400, 14, 0.07)), 0.5, 0.72), (robes(0.7, swell(0.7, 0.25, 0.4, 1)), 0.6, 1.0), (body(0.3, 130, 55, 0.02, 0.06), 0.5, 1.35)), 1.7), 1.0, 0.25, 0.35, 0.03, tail=0.3)


def counsel_idle(i):
    d = 4.0
    return 0.75 * whisper(d, 7, 4, True) + 0.3 * lamp(d) + 0.35 * robes(d, lfo_noise(d, 1.5, 0, 1) ** 3, True)


family('counsel', counsel_alert, counsel_attack, counsel_fire, counsel_pain, counsel_death, counsel_idle)


# ----------------------------------------------------------- regional director

def roar(d, f, F1, F2, env, g=5.0):
    """A man shouting through a loudspeaker he has been built into."""
    v = throat(d, f, [(F1, 130, 1), (F2, 190, 0.8), (2700, 300, 0.5), (3600, 400, 0.25)], 0.7, 0.35, 0.9, 0.6, 0.03)
    v = np.tanh(g * unit(v))
    v = v * (1 + 0.35 * sine(47, d))
    return unit(flt(v, ('hp4', 230), ('pk', 900, 1.6, 7), ('pk', 2200, 2.5, 6), ('lp4', 4600))) * env


def engine(d, f, circ=False):
    x = saw(f) + 0.8 * saw(f * 1.01, ph=0.4) + 0.6 * pulse(f * 0.5, pw=0.3)
    x = np.tanh(2 * flt(x, ('lp', 900), ('pk', 180, 1.5, 6), circ=circ))
    return unit(x)


def director_alert(i):
    d = 1.7
    f = seg(d, [(0, 80), (0.25, [172, 160][i]), (1.0, 140), (d, 62)], log=True)
    e = seg(d, [(0, 0), (0.05, 0.8), (0.3, 1), (1.1, 0.8), (d, 0)])
    r = roar(d, f, seg(d, [(0, 380), (0.3, 820), (1.1, 700), (d, 380)]), seg(d, [(0, 900), (0.3, 1350), (d, 950)]), e)
    en = engine(d, seg(d, [(0, 32), (0.4, 62), (d, 34)], log=True)) * swell(d, 0.1, 0.6, 1)
    fb = sine(seg(d, [(0, 2350), (d, 2420)])) * swell(d, 0.9, 0.5, 2) * 0.12
    return room(glue(mix(d, (r, 1), (en, 0.32), (fb, 0.5), (stomp(0.8), 0.7)), 0.5, 0.82, 1.6, 2, 170, 1), 0.9, 0.2, 0.35, 0.03, tail=0.3)


def director_attack(i):
    # feedback rising in the horn, and the intake before the shout
    d = 0.9
    e = seg(d, [(0, 0.08), (d * 0.95, 1), (d, 0)]) ** 1.3
    fb = sine(seg(d, [(0, 620), (d * 0.6, 1250), (d, [2500, 2250][i])], log=True)) + 0.4 * sine(seg(d, [(0, 930), (d, 3600)], log=True))
    r = roar(d, seg(d, [(0, 66), (d, 130)], log=True), seg(d, [(0, 350), (d, 800)]), seg(d, [(0, 850), (d, 1500)]), e)
    en = engine(d, seg(d, [(0, 30), (d, 88)], log=True)) * e
    return glue(mix(d, (np.tanh(2 * fb) * e, 0.35), (r, 0.9), (en, 0.45), (clack(600, 0.04, 200), 0.7)), 0.45, 0.85, 1.5, 2, 170, 1)


def director_fire(i):
    d = 0.9
    k = [1, 0.93][i]
    r = roar(0.4, seg(0.4, [(0, 190 * k), (0.4, 90)], log=True), seg(0.4, [(0, 850), (0.4, 500)]), seg(0.4, [(0, 1400), (0.4, 1000)]), dec(0.4, 0.12, 0.004))
    x = mix(d, (body(d, 190 * k, 48 * k, 0.025, 0.12, 1, 3.5), 1.2), (blast(d, 10000, 220, 0.14, 0.1, 6), 1), (crack(0.08, 0.01, 700, 10000, 6), 0.7), (r, 0.6), (unit(metal(d, 380 * k, 14, 0.16, 0.0002, 'bell')), 0.25))
    return room(glue(x, 0.55, 0.84, 1.7, 5), 0.6, 0.2, 0.35, 0.02)


def director_pain(i):
    d = 0.6
    r = roar(d, seg(d, [(0, [240, 215][i]), (d, 105)], log=True), seg(d, [(0, 950), (d, 520)]), seg(d, [(0, 1600), (d, 1000)]), dec(d, 0.18, 0.006))
    return glue(mix(d, (r, 1), (unit(metal(d, 330, 14, 0.12, 0.0002)), 0.5), (body(0.3, 160, 70, 0.015, 0.05), 0.7)), 0.42, 0.85, 1.4, 2, 170, 0)


def director_death(i):
    d = 3.4
    f = seg(d, [(0, 210), (0.5, 175), (1.6, 95), (d, 24)], log=True) * (1 + 0.04 * lfo_noise(d, 9, -1, 1))
    e = seg(d, [(0, 0), (0.03, 1), (1.6, 0.85), (2.9, 0.3), (d, 0)])
    r = roar(d, f, seg(d, [(0, 900), (1.6, 560), (d, 260)]), seg(d, [(0, 1500), (1.6, 1050), (d, 600)]), e)
    en = engine(d, seg(d, [(0, 95), (0.4, 120), (d, 14)], log=True)) * e
    y = np.zeros(ns(d))
    for k in range(4):
        add(y, mix(1.0, (body(0.9, 150, 44, 0.03, 0.12, 1, 3), 1), (blast(0.9, 6000, 160, 0.15, 0.12, 4), 0.8)), ns([0.0, 0.7, 1.35, 2.3][k] + 0.06 * i), [0.8, 0.6, 0.8, 1.1][k])
    for k in range(20):
        add(y, unit(metal(0.4, lrnd(300, 1800), 9, 0.08, 0.0002)), ns(0.2 + rnd(0, 2.7)), rnd(0.05, 0.3))
    return room(glue(mix(d, (r, 0.9), (en, 0.6), (y, 0.9)), 0.52, 0.82, 1.7, 3, 170, 2), 1.1, 0.22, 0.3, 0.03, tail=0.2)


def director_idle(i):
    d = 3.0
    en = engine(d, 40.0 + 4 * sine(1 / 1.5, d), True) * (0.7 + 0.3 * sine(4, d))
    br = np.zeros(ns(d))
    for at, k in ((0.1, 1), (1.6, 0.85)):
        L = 1.1
        n = roar(L, seg(L, [(0, 60), (0.4, 72), (L, 52)]), 480.0, 1050.0, swell(L, 0.4, 0.6, 1), 2.5)
        add(br, n, ns(at), k, circ=True)
    return 0.6 * en + 0.5 * br


family('director', director_alert, director_attack, director_fire, director_pain, director_death, director_idle)


# -------------------------------------------------------------- the uninsurable

def organ(d, notes, cut, trem=0.0, circ=False, det=0.004):
    """Reed pipes the size of lift shafts, driven by an engine."""
    y = np.zeros(ns(d))
    for m in notes:
        f = float(mtof(m))
        if circ:
            f = round(f * d) / d
        for j, (r, a) in enumerate(((1, 1), (2, 0.6), (3, 0.35), (4, 0.3))):
            dd = 1 + det * R.uniform(-1, 1)
            ff = f * r * dd
            if circ:
                ff = round(ff * d) / d
            y += a * saw(np.full(ns(d), ff), ph=rnd(0, 1))
    y = np.tanh(0.35 * y)
    y = sweepf(y, 'lp', cut, 0.9, circ=circ) if np.ndim(cut) else flt(y, ('lp', cut, 0.9), circ=circ)
    if np.any(trem):
        y = y * (1 - 0.45 * (0.5 + 0.5 * np.sign(sine(np.broadcast_to(np.asarray(trem, float), (ns(d),))))) )
    return unit(y)


def gears(d, rate, f=700, circ=False):
    y = np.zeros(ns(d))
    r = np.broadcast_to(np.asarray(rate, float), (ns(d),))
    h = np.flatnonzero(np.diff(np.floor(phase(r, ns(d))), prepend=-1) > 0)
    ks = [mix(0.2, (clack(f * k, 0.02, f * 0.3), 1), (thump(0.15, 150, 70, 0.015, 0.03), 0.6)) for k in (1, 0.9, 1.12)]
    for j, a in enumerate(h):
        add(y, ks[j % 3], a, [1, 0.6, 0.75][j % 3], circ=circ)
    return unit(y)


def uninsurable_alert(i):
    d = 2.6
    cut = seg(d, [(0, 160), (0.7, 3200), (1.6, 1800), (d, 200)], log=True)
    o = organ(d, [[26, 33, 38, 39, 45], [25, 32, 37, 38, 44]][i], cut, seg(d, [(0, 7), (d, 16)])) * swell(d, 0.35, 1.2, 1)
    return room(glue(mix(d, (o, 1), (gears(d, seg(d, [(0, 4), (d, 12)])) * swell(d, 0.2, 1.0, 1), 0.5), (body(1.2, 110, 32, 0.05, 0.25, 1, 3), 0.9), (choir(d, [50, 51], 1.1) * swell(d, 0.8, 1.2, 1), 0.3)), 0.55, 0.8, 1.6, 2.4, 150, 2), 1.4, 0.25, 0.3, 0.04, tail=0.2)


def uninsurable_attack(i):
    d = 1.1
    e = seg(d, [(0, 0.1), (d * 0.95, 1), (d, 0)])
    o = organ(d, [[38, 39, 45, 50], [37, 38, 44, 49]][i], seg(d, [(0, 250), (d, 5200)], log=True), seg(d, [(0, 6), (d, 26)], log=True)) * e
    b = bellk(mtof([74, 73][i]), 0.5, 1)
    return glue(mix(d, (o, 1), (gears(d, seg(d, [(0, 6), (d, 30)], log=True), 1100) * e, 0.7), (b, 0.4), (b, 0.45, 0.36), (b, 0.5, 0.72)), 0.45, 0.85, 1.5, 2.2, 150, 2)


def uninsurable_fire(i):
    d = 1.4
    k = [1, 0.92][i]
    o = organ(d, [[38, 45, 50, 51], [37, 44, 49, 50]][i], seg(d, [(0, 7000), (0.4, 1500), (d, 250)], log=True)) * dec(d, 0.3, 0.003)
    x = mix(d, (body(d, 200 * k, 40 * k, 0.035, 0.2, 1, 4), 1.2), (blast(d, 12000, 180, 0.25, 0.18, 6), 1), (o, 0.8), (crack(0.1, 0.012, 600, 11000, 7), 0.7), (unit(metal(d, 210 * k, 14, 0.3, 0.0003, 'bell')), 0.25))
    return room(glue(x, 0.58, 0.84, 1.8, 5), 0.9, 0.22, 0.35, 0.03, tail=0.2)


def uninsurable_pain(i):
    d = 0.9
    f = seg(d, [(0, 1.12), (0.1, 0.94), (d, 0.8)])
    o = organ(d, [[45, 46, 52], [44, 45, 51]][i], seg(d, [(0, 4500), (d, 400)], log=True), 31) * dec(d, 0.25, 0.005)
    return room(glue(mix(d, (o, 1), (unit(metal(d, 170, 16, 0.25, 0.0004, 'bell')), 0.6), (gears(0.4, 40, 900) * dec(0.4, 0.12), 0.5), (body(0.5, 130, 50, 0.02, 0.09, 1), 0.8)), 0.5, 0.82, 1.5, 2.4, 170, 2), 0.7, 0.18, 0.3, 0.02, tail=0.1)


def uninsurable_death(i):
    # the whole register sinks, one pipe after another giving out
    d = 5.0
    y = np.zeros(ns(d))
    for k, m in enumerate((26, 33, 38, 45, 50, 57, 62)):
        L = d - 0.5 * k * 0.9 - 0.1
        g = seg(L, [(0, 1), (0.3, 1), (L, 0.4 - 0.03 * k)], log=True)
        f = float(mtof(m + i * -1)) * g * (1 + 0.012 * lfo_noise(L, 7, -1, 1))
        v = sweepf(saw(f) + 0.6 * saw(f * 2.01) + 0.4 * saw(f * 3.0), 'lp', seg(L, [(0, 4000), (L, 150)], log=True), 0.9)
        add(y, unit(v) * seg(L, [(0, 0), (0.02, 1), (L * 0.7, 0.8), (L, 0)]), 0, 0.5)
    z = np.zeros(ns(d))
    for k in range(6):
        add(z, mix(1.4, (body(1.2, 140, 38, 0.04, 0.2, 1, 3.5), 1), (blast(1.2, 7000, 130, 0.25, 0.2, 4), 0.9)), ns([0, 0.9, 1.7, 2.3, 3.1, 3.5][k]), [1, 0.6, 0.7, 0.8, 1.0, 0.5][k])
    for k in range(34):
        add(z, unit(metal(0.6, lrnd(150, 1500), 10, 0.14, 0.0003)), ns(0.3 + rnd(0, 3.9)), rnd(0.04, 0.25))
    return room(glue(mix(d, (unit(y), 0.9), (z, 1), (gears(d, seg(d, [(0, 30), (d, 1.5)], log=True), 600) * seg(d, [(0, 1), (d, 0.1)]), 0.4), (unit(paper(d, seg(d, [(0, 500), (1.5, 3500), (d, 100)]), swell(d, 1.0, 2.5, 1))), 0.25)), 0.55, 0.82, 1.7, 3, 150, 2), 1.6, 0.24, 0.3, 0.04, tail=0.0)


def uninsurable_idle(i):
    d = 4.0
    o = organ(d, [26, 33, 38], 700.0, 4.0, True, 0.003)
    return o + 0.6 * gears(d, np.full(ns(d), 4.0), 520, True) + 0.25 * unit(flt(noise(d, -3, 60, 3000), ('bp', 500, 0.8), circ=True)) * (0.5 + 0.5 * sine(1, d))


family('uninsurable', uninsurable_alert, uninsurable_attack, uninsurable_fire, uninsurable_pain, uninsurable_death, uninsurable_idle)


# ----------------------------------------------------------------- shared cues

@snd('falter', 1, loud=-13, squash=6, fade=0.3)
def _(i):
    # A desk bell struck once, hard, over a knee hitting the floor. Nothing else in
    # the game rings at this pitch.
    d = 1.0
    b = modes(d, [2093, 2099, 4186, 5610, 7300], [0.32, 0.3, 0.16, 0.09, 0.05], [1, 0.8, 0.45, 0.35, 0.2], 0.00008, ph=0)
    dn = pulse(seg(0.16, [(0, 1046), (0.16, 523)], log=True), pw=0.4) * dec(0.16, 0.06, 0.001)
    return room(mix(d, (unit(b), 0.75), (flt(dn, ('lp', 4000)), 0.25), (body(0.3, 180, 75, 0.014, 0.045), 0.6), (crack(0.02, 0.0015, 3000, 12000, 2), 0.4)), 0.5, 0.15, 0.6)


@snd('spawn', 1, loud=-15.5, squash=6, fade=0.2)
def _(i):
    # Printed into existence: carriage passes, each lower and heavier, and a tear-off.
    d = 1.15
    y = np.zeros(ns(d))
    for k in range(4):
        L = 0.19
        f = seg(L, [(0, 900 - 150 * k), (L, 1500 - 200 * k)], log=True)
        p = pulse(f, pw=0.2) * (0.5 + 0.5 * np.sign(sine(np.full(ns(L), 92.0 - 9 * k))))
        n = unit(burst(L, 0.4, 1200, 9000)) * (0.5 + 0.5 * np.sign(sine(np.full(ns(L), 92.0 - 9 * k))))
        add(y, (flt(p, ('bp', 2200, 0.8)) * 0.9 + 0.35 * n) * swell(L, 0.01, 0.02, 1), ns(0.02 + 0.2 * k), 0.6 + 0.13 * k)
        add(y, clack(1100, 0.012, 380), ns(0.2 * k + 0.195), 0.6)
    lo = sweepf(saw(seg(0.85, [(0, 38), (0.85, 92)], log=True)), 'lp', seg(0.85, [(0, 200), (0.85, 1600)], log=True), 1) * swell(0.85, 0.75, 0.05, 1.5)
    return room(glue(mix(d, (y, 0.9), (unit(lo), 0.6), (body(0.3, 210, 65, 0.016, 0.06), 1.1, 0.84), (unit(tear(0.16, 1500, dec(0.16, 0.06))), 0.7, 0.845), (unit(paper(0.25, 3000, dec(0.25, 0.06))), 0.4, 0.85)), 0.45, 0.82, 1.4, 2.2, 170, 1), 0.35, 0.14, 0.5)


@snd('orb_loop', 1, loud=-22, loop=True)
def _(i):
    d = 1.5
    n = ns(d)
    x = sum(a * sine(f + 6 * sine(4 / d, d), None) for f, a in ((220.0, 1), (330.0, 0.6), (442.0, 0.5), (1320.0, 0.15)))
    x = x * (0.7 + 0.3 * sine(12, d))
    s = unit(scatter(d, 500, [burst(0.003, 0.0004, 3000, 14000) for _ in range(4)], 1.6, True))
    w = unit(flt(noise(d, 0, 500, 8000), ('bp', 1700, 3), circ=True)) * (0.5 + 0.5 * sine(8 / d, d))
    return unit(x) + 0.25 * s + 0.3 * w


@snd('fireball_loop', 1, loud=-21, loop=True)
def _(i):
    d = 1.6
    x = unit(noise(d, -4, 50, 5000)) * lfo_noise(d, 16, 0.35, 1)
    w = unit(flt(noise(d, -1, 300, 9000), ('bp', 900, 1.0), circ=True)) * lfo_noise(d, 9, 0.2, 1)
    return x + 0.5 * w + 0.35 * unit(embers(d, 900, circ=True))


@snd('beam_loop', 1, loud=-19, loop=True)
def _(i):
    d = 1.0
    n = ns(d)
    x = saw(np.full(n, 110.0)) + 0.8 * saw(np.full(n, 221.0)) + 0.6 * pulse(np.full(n, 441.0), pw=0.3) + 0.4 * saw(np.full(n, 663.0))
    x = np.tanh(1.5 * flt(x, ('pk', 1300, 2, 8), ('lp', 5000), circ=True)) * (0.75 + 0.25 * np.sign(sine(60, d)))
    s = unit(scatter(d, 1400, [burst(0.003, 0.0004, 2500, 15000) for _ in range(4)], 1.5, True))
    return flt(unit(x) + 0.35 * s + 0.2 * unit(noise(d, 0, 2000, 12000)), ('hp', 90), circ=True)
