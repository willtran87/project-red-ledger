"""The band: guitar, bass, drums, keys and the office itself, at 48 kHz.

Everything is written into circular buffers one loop long, and every filter, amp,
reverb and compressor wraps, so the last bar rings into the first.
"""
import os
from functools import lru_cache

from dsp import *
from dsp import _at, _circle
from sfx_weapons import clack, crack, hiss, stamp as sfx_stamp, staple as sfx_staple, blast, spring
from sfx_player import bellk

F32 = np.float32
DEBUG = bool(os.environ.get('RL_DEBUG'))


def ltas(x):
    """Energy per octave band from 31 Hz to 16 kHz, in dB relative to the loudest."""
    m = x if x.ndim == 1 else x.mean(0)
    n = 1 << 15
    k = len(m) // n
    P = (np.abs(np.fft.rfft(m[:k * n].reshape(k, n) * np.hanning(n))) ** 2).mean(0)
    f = np.fft.rfftfreq(n, 1 / C.sr)
    e = np.array([P[(f >= c / 2 ** .5) & (f < c * 2 ** .5)].sum() for c in (31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)])
    d = 10 * np.log10(e / e.max() + 1e-9)
    return ' '.join(f'{v:4.0f}' for v in np.maximum(d, -99))


# ---------------------------------------------------------------- strings

def string(f, dur, t60=6.0, bright=0.5, pick=0.13, damp=1, hard=5000.0, scoop=True):
    """Plucked string (Karplus-Strong), computed one period at a time.
    bright: loop brightness 0..1. damp: taps of extra loop smoothing (palm on the bridge)."""
    n = ns(dur)
    N = C.sr / f
    s = 0.5 * (1 - bright)
    k = np.array([1.0])
    for _ in range(damp):
        k = np.convolve(k, [1 - s, s])
    D = N - damp * s
    di = int(D) - 1
    fr = D - di
    # third order Lagrange keeps the pitch right and the top end even between notes
    lg = np.array([-(fr - 1) * (fr - 2) * (fr - 3) / 6, fr * (fr - 2) * (fr - 3) / 2, -fr * (fr - 1) * (fr - 3) / 2, fr * (fr - 1) * (fr - 2) / 6])
    k = np.convolve(k, lg) * 10 ** (-3 / (f * t60))
    P = int(N) + 1
    ex = noise(max(P, 400), -1.5, 30, hard)[:P]
    ex = ex - ex.mean()
    ex *= np.hanning(P + 2)[1:-1] ** 0.25
    y = np.zeros(n + P + len(k) + di + 8)
    o = di + len(k) + 2
    y[o:o + P] = ex
    B = di - 1
    i = o + P
    # the first period repeats into itself through the loop filter
    end = o + n
    j = o + di
    y2 = y
    pos = o + P
    while pos < end + 1:
        m = min(B, len(y) - pos)
        if m <= 0:
            break
        a = pos - di
        seg_ = y2[a - len(k) + 1:a + m]
        y2[pos:pos + m] = np.convolve(seg_, k, 'valid')[:m]
        pos += m
    y = y2[o:o + n]
    p = max(1, int(pick * N))
    z = y.copy()
    z[p:] -= 0.9 * y[:-p]
    return z / (np.abs(z[:ns(0.03)]).max() + 1e-9)


SHAPES = {'o': (0, 7, 12), 'm': (0, 7), 's': (0,), 'x': (0,), 'd': (0, 6, 12), 'f': (0, 5), 'n': (0, 3, 12), 'j': (0, 4, 12), 'k': (0, 12), 't': (0, 7), 'q': (0,), 'w': (0, 7, 14), 'u': (0, 8, 12)}


@lru_cache(None)
def gtr_note(root, semi, art, steps, step, rr, seedname):
    """One attack of a drop-tuned guitar, direct signal. art:
    m palm mute, x dead note, s single, o fifth, d tritone, f fourth, n/j thirds,
    k octave, t tremolo-picked fifth, q squealing harmonic."""
    seed(f'{seedname}{root}{semi}{art}{steps}{rr}')
    dur = steps * step / C.sr + 0.012
    y = np.zeros(ns(dur))
    if art == 't':  # tremolo picking in 32nds
        h = step // 2
        for i in range(steps * 2):
            add(y, _pick(root, semi, SHAPES['t'], h / C.sr + 0.004, False, 0.55), i * h, 0.9 if i % 2 else 1.0)
        return hann_fade(y, 0, 0.004)
    if art == 'x':
        return hann_fade(string(mtof(root + semi) * 1.5, min(dur, 0.06), 0.05, 0.2, 0.2, 3) * dec(min(dur, 0.06), 0.018), 0, 0.01) * 0.7
    if art == 'q':
        f = float(mtof(root + semi + 12))
        z = string(f, dur, 5, 0.8, 0.2)
        t = tt(dur)
        vib = np.cumsum(1 + 0.012 * np.sin(TAU * 5.8 * t) * np.clip(t / 0.15, 0, 1)) - 1
        h = sum(a * np.sin(TAU * f * q * vib / C.sr) for q, a in ((3, 0.9), (4, 0.6), (5, 1.0), (6, 0.3))) * np.exp(-t / 0.9)
        z = np.interp(vib, np.arange(len(z)), z)
        return hann_fade(0.35 * z + 0.4 * h, 0.001, 0.012)
    if art == 'm':  # the hand stops the string before the next stroke
        dur = min(dur, 0.78 * step / C.sr + (steps - 1) * step / C.sr)
        return hann_fade(_pick(root, semi, SHAPES[art], dur, True, 1.0), 0, 0.02)
    return hann_fade(_pick(root, semi, SHAPES[art], dur, False, 1.0), 0, 0.012)


def _pick(root, semi, shape, dur, mute, vel):
    y = np.zeros(ns(dur))
    for i, s in enumerate(shape):
        f = float(mtof(root + semi + s)) * 2 ** (R.normal(0, 2.0) / 1200)
        if mute:
            v = string(f, dur, 0.26 * rnd(0.85, 1.15), 0.5, 0.09 * rnd(0.9, 1.1), 3, 4200)
        else:
            v = string(f, dur, 5.5 * (80 / max(f, 80)) ** 0.5, 0.72, 0.12 * rnd(0.9, 1.15), 1, 5500)
        add(y, v, int(i * rnd(20, 90)), [1, 0.85, 0.7][min(i, 2)] * vel)
    return y / len(shape) ** 0.5


CAB = [(20, -46), (55, -20), (75, -5), (100, 4), (130, 4.5), (180, 3), (300, 0.5), (450, -2), (700, -2), (1100, -1.5), (1700, 0), (2400, 2.5), (3200, 3), (4000, 1), (4800, -5), (6000, -17), (8000, -30), (12000, -48), (24000, -75)]


@lru_cache(None)
def cab(which):
    """A closed 4x12 with one microphone, as a minimum-phase response."""
    seed(f'cab{which}')
    n = 4096
    f = np.fft.rfftfreq(n, 1 / C.sr)
    p = np.array(CAB)
    m = np.interp(np.log(np.maximum(f, 10)), np.log(p[:, 0]), p[:, 1])
    for _ in range(9):  # cone breakup and edge reflections
        c, w, g = lrnd(500, 5000), rnd(0.05, 0.16), rnd(-3.5, 3.0)
        m += g * np.exp(-0.5 * (np.log(np.maximum(f, 10) / c) / w) ** 2)
    ir = minphase(10 ** (m / 20), n)[:2048]
    return ir * np.hanning(4096)[2048:]


def _H(x, k, *specs):
    """Filter inside the oversampled domain (circular)."""
    n = x.shape[-1]
    X = np.fft.rfft(x)
    sr = C.sr
    C.sr = sr * k
    z = _circle(n)
    h = 1
    for s in specs:
        h = h * resp(*s, z=z)
    C.sr = sr
    X *= h.astype(np.complex64)
    return np.fft.irfft(X, n).astype(F32)


def amp(di, gain=1.0, which=0, tight=85, mid=6, k=4):
    """Boost, two preamp stages with coupling filters, power stage, cabinet."""
    x = flt(di, ('hp', tight), ('hp', 60), ('pk', 820, 0.7, mid), ('lp', 6500), circ=True).astype(F32)
    n = len(x)
    X = np.fft.rfft(x)
    U = np.zeros(n * k // 2 + 1, np.complex64)
    U[:len(X)] = X
    u = np.fft.irfft(U, n * k).astype(F32) * k
    del U, X
    u = np.tanh(u * F32(6 * gain) + F32(0.35)) - F32(np.tanh(0.35))
    u = _H(u, k, ('hp', 45), ('lp', 7500))
    u = np.tanh(u * F32(2.6 * gain) - F32(0.2)) + F32(np.tanh(0.2))
    u = _H(u, k, ('hp', 40), ('lp', 9000), ('pk', 520, 0.8, -2.5), ('ls', 300, 0.6, 7))
    u = np.tanh(u * F32(1.5))
    Y = np.fft.rfft(u)[:n // 2 + 1] / k
    y = np.fft.irfft(Y, n)
    return conv(y, cab(which), circ=True)


# -------------------------------------------------------------------- bass

@lru_cache(None)
def bass_note(m, dur, kind, acc, rr):
    seed(f'bass{m}{dur}{kind}{acc}{rr}')
    f = float(mtof(m))
    n = ns(dur)
    t = tt(dur)
    ph = [0.0, 0.31, 0.64]
    if kind == 'saw':  # the detuned growl under the guitars
        x = saw(np.full(n, f * 0.9965), ph=ph[0]) + saw(np.full(n, f * 1.0035), ph=ph[1]) + 0.6 * pulse(np.full(n, f), pw=0.42, ph=ph[2])
        x = sweepf(x, 'lp', 260 + (1500 + 1700 * acc) * np.exp(-t / (0.09 + 0.05 * acc)) + 500, 1.3)
    elif kind == 'acid':  # sequenced, resonant
        x = saw(np.full(n, f)) + 0.5 * pulse(np.full(n, f * 1.002), pw=0.3)
        x = sweepf(x, 'lp', 180 + (900 + 2600 * acc) * np.exp(-t / 0.055), 4.5)
    elif kind == 'reese':
        x = saw(np.full(n, f * 0.992)) + saw(np.full(n, f * 1.008), ph=0.5) + saw(np.full(n, f * 2.003), ph=0.2) * 0.4
        x = flt(x, ('lp', 900, 1.2))
    else:  # 'sub'
        x = np.tanh(1.6 * np.sin(TAU * f * t)) * 1.4 + 0.15 * saw(np.full(n, f * 2))
        x = flt(x, ('lp', 420))
    sub = np.sin(TAU * f * t) * 0.9
    x = 0.55 * x + sub
    e = (1 - np.exp(-t / 0.0015)) * (0.72 + 0.28 * np.exp(-t / 0.08))
    return hann_fade(x * e, 0, min(0.014, dur * 0.2)) * (0.8 + 0.2 * acc)


# ------------------------------------------------------------------- drums

@lru_cache(None)
def kick(v=1.0, rr=0, kind='metal'):
    seed(f'kick{v}{rr}{kind}')
    d = 0.42
    if kind == 'soft':
        return mix(0.6, (thump(0.6, 95, 44, 0.03, 0.16, 0.003), 1), (unit(burst(0.2, 0.02, 50, 500, -4, 0.002)), 0.2)) * v
    f0 = 50 if kind == 'metal' else 43
    b = np.tanh(2.2 * (thump(d, 215, f0, 0.013, 0.085 if kind == 'metal' else 0.15, 0.0005)))
    p = np.tanh(2.5 * thump(d, 480, 105, 0.006, 0.022, 0.0002))
    beater = flt(burst(0.05, 0.0035, 1500, 9000, 0, 0.00008), ('pk', 3600, 1.2, 9))
    shell = unit(burst(d, 0.03, 90, 420, -2))
    x = mix(d, (b, 1.0), (p, 0.55), (unit(beater), 0.95 * v), (shell, 0.18), (modes(0.02, [2900, 4300], 0.003, [1, 0.7], 0.00003), 0.6 * v))
    return drive(unit(x), 1.7) * v


@lru_cache(None)
def snare(v=1.0, rr=0, kind='metal'):
    seed(f'snare{v}{rr}{kind}')
    d = 0.42
    f = 192 if kind == 'metal' else 168
    sh = modes(d, np.array([1, 1.62, 1.79, 2.26, 2.95, 3.6]) * f, [0.075, 0.05, 0.05, 0.035, 0.025, 0.02], [1, 0.7, 0.4, 0.5, 0.35, 0.25], 0.0004) + 0.7 * thump(d, f * 1.9, f, 0.009, 0.05, 0.0004)
    wires = flt(noise(d, 0.5, 900, 15000), ('pk', 2300, 0.9, 5), ('pk', 5200, 1, 5)) * (0.75 * dec(d, 0.055, 0.0006) + 0.25 * dec(d, 0.13, 0.004))
    hit = crack(0.05, 0.0045, 900, 12000, 5)
    x = mix(d, (unit(sh), 0.75), (unit(wires), 0.75 * (0.5 + 0.5 * v)), (hit, 0.75 * v), (modes(0.1, [880, 1370, 2050], 0.02, [0.6, 0.5, 0.4], 0.0001), 0.12))
    if kind == 'trash':  # with a plate of sheet steel on top
        x = mix(0.55, (x, 1), (unit(metal(0.55, 520, 16, 0.11, 0.0001, 'plate', 0.05)), 0.5), (unit(burst(0.3, 0.07, 1500, 11000)), 0.25))
    return drive(unit(x), 2.0) * v


@lru_cache(None)
def hat(v=1.0, rr=0, tau=0.028, f=1.0):
    seed(f'hat{v}{rr}{tau}{f}')
    d = min(1.4, tau * 9 + 0.03)
    # six inharmonic squares, the way every good metal box does it, plus air
    x = sum(pulse(np.full(ns(d), q * f), pw=0.5, ph=rnd(0, 1)) for q in (2053, 3067, 4197, 5243, 6151, 8011)) + 1.6 * noise(d, 1, 3000, 19000)
    x = flt(x, ('hp4', 6800), ('pk', 9500, 1.2, 4), ('lp', 16500))
    e = dec(d, tau * rnd(0.9, 1.1), 0.0004) * 0.8 + 0.2 * dec(d, tau * 0.25, 0.0002)
    return unit(x * e) * v


@lru_cache(None)
def cymbal(kind='crash', rr=0):
    seed(f'cym{kind}{rr}')
    d, base, tau, n = {'crash': (3.2, 330, 0.85, 150), 'crash2': (2.8, 410, 0.7, 150), 'china': (1.6, 270, 0.32, 130), 'ride': (1.6, 420, 0.5, 90), 'bell': (1.4, 620, 0.5, 40), 'splash': (0.9, 560, 0.2, 90)}[kind]
    f = base * np.sort(R.uniform(1, 38, n)) ** 1.0
    f = f[f < 19000]
    T = tau * (1000 / np.maximum(f, 500)) ** 0.45 * R.uniform(0.6, 1.3, len(f))
    a = R.uniform(0.3, 1, len(f)) * np.where(f < 1500, 0.4, 1)
    x = modes(d, f, T, a, 0.00005)
    ns_ = flt(noise(d, 0, 2500, 17000), ('pk', 6500, 0.8, 4))
    env = dec(d, tau * 0.5, 0.004 if kind != 'ride' else 0.0005)
    x = 0.75 * unit(x) + (0.45 if kind in ('ride', 'bell') else 0.9) * unit(ns_ * env) * 0.8
    if kind == 'china':
        x = drive(unit(x), 3)
    if kind in ('ride', 'bell'):
        x = 0.6 * unit(x) + 0.6 * unit(modes(d, [base * 7.9, base * 11.3, base * 5.2], [0.05, 0.03, 0.3 if kind == 'bell' else 0.1], [1, 0.8, 1.2 if kind == 'bell' else 0.4], 0.00004))
    return flt(unit(x), ('hp', 350))


@lru_cache(None)
def tom(f, v=1.0, rr=0):
    seed(f'tom{f}{v}{rr}')
    d = 0.75
    x = mix(d, (np.tanh(1.8 * thump(d, f * 1.75, f, 0.03, 0.16, 0.0006)), 1), (modes(d, [f * 1.59, f * 2.14, f * 2.9], [0.1, 0.07, 0.05], [0.4, 0.25, 0.15], 0.0006), 0.8), (crack(0.05, 0.005, 700, 7000, 3), 0.35), (unit(burst(d, 0.05, 120, 1200, -2)), 0.15))
    return drive(unit(x), 1.5) * v


@lru_cache(None)
def office(kind, rr=0, v=1.0):
    """Percussion found on desks."""
    seed(f'office{kind}{rr}')
    if kind == 'type':  # typebar on platen
        x = mix(0.12, (unit(burst(0.03, 0.002, 1800, 10000)), 0.6), (unit(metal(0.12, rnd(1700, 2100), 9, 0.014, 0.00007, 'bar')), 0.5), (unit(wood(0.1, rnd(380, 460), 0.011, 0.0004)), 0.6))
    elif kind == 'ding':
        x = modes(1.2, [2637, 5274, 6900], [0.35, 0.18, 0.08], [1, 0.4, 0.2], 0.0001, ph=0)
    elif kind == 'stapler':
        x = mix(0.2, (clack(1400 * rnd(0.97, 1.03), 0.011, 380), 1), (clack(2100, 0.006, 700), 0.5, 0.045), (crack(0.03, 0.003, 2000, 11000, 3), 0.5))
    elif kind == 'stamp':
        x = unit(sfx_stamp(rr))
    elif kind == 'lever':  # adding machine handle: pull, clunk, return
        x = np.zeros(ns(0.42))
        for i in range(7):
            add(x, clack(1250 + 40 * i, 0.006, 430), ns(0.012 * i), 0.35)
        add(x, clack(560, 0.035, 180), ns(0.1), 1)
        add(x, thump(0.15, 170, 80, 0.01, 0.03), ns(0.1), 0.7)
        add(x, clack(820, 0.02, 260), ns(0.26), 0.5)
    elif kind == 'key':  # adding machine key
        x = mix(0.1, (clack(980 * rnd(0.95, 1.05), 0.01, 330), 1), (thump(0.05, 220, 130, 0.006, 0.01), 0.5))
    elif kind == 'carriage':
        n = 0.34
        r = np.zeros(ns(n))
        for i in range(17):
            add(r, clack(1900 + 20 * i, 0.004, 700), ns(n * 0.8 * i / 17), 0.5)
        x = r + 0.25 * unit(sweepf(noise(n, 0, 400, 9000), 'bp', seg(n, [(0, 900), (n, 2600)], log=True), 2)) * swell(n, 0.05, 0.08, 1)
    elif kind == 'rivet':
        x = mix(0.35, (unit(sfx_staple(rr, 0.6)), 1), (unit(metal(0.35, 640, 14, 0.09, 0.0001)), 0.4))
    elif kind == 'anvil':
        x = metal(0.8, [410, 455, 380][rr % 3], 18, 0.2, 0.00012, 'plate', 0.04, 0.35, 0.1)
        x = unit(x) + 0.5 * crack(0.8, 0.004, 1000, 9000, 3)
    elif kind == 'pipe':
        x = modes(1.6, np.array([1, 2.76, 5.4, 8.9, 13.3]) * [196, 233, 174][rr % 3], [0.5, 0.3, 0.17, 0.1, 0.05], [1, 0.7, 0.5, 0.3, 0.2], 0.0003)
    elif kind == 'steam':
        x = hiss(0.5, 7000, 3500, 0.004, 0.11)
    elif kind == 'drawer':
        x = mix(0.4, (unit(sweepf(noise(0.16, -1, 200, 6000), 'bp', seg(0.16, [(0, 600), (0.16, 1500)], log=True), 1.5)) * swell(0.16, 0.08, 0.02, 1), 0.3), (clack(460, 0.045, 150), 1, 0.15), (thump(0.2, 160, 65, 0.014, 0.05), 0.9, 0.15))
    elif kind == 'tick':
        x = mix(0.06, (unit(modes(0.05, [2400, 3900], [0.004, 0.003], [1, 0.6], 0.00006)), 1))
    elif kind == 'relay':
        x = clack(1700 * rnd(0.95, 1.05), 0.006, 600)
    else:
        raise KeyError(kind)
    return unit(x) * v


# -------------------------------------------------------------------- keys

@lru_cache(None)
def epiano(m, dur, v=0.7, tine=1.0, wob=0.0):
    """Tine piano by frequency modulation: warm at the bottom, a small bell on top."""
    seed(f'ep{m}{dur}{v}')
    f = float(mtof(m)) * 2 ** (R.normal(0, 1.5) / 1200)
    d = dur + 0.25
    t = tt(d)
    tau = 1.9 * (220 / f) ** 0.4
    e = (1 - np.exp(-t / 0.0012)) * (0.6 * np.exp(-t / tau) + 0.4 * np.exp(-t / (tau * 0.3)))
    a = np.sin(TAU * f * t + (0.9 * v + 0.25) * np.exp(-t / (tau * 0.35)) * np.sin(TAU * f * t))
    b = np.sin(TAU * f * t + 0.6 * v * tine * np.exp(-t / 0.05) * np.sin(TAU * f * 14.0 * t)) if f * 15 < 20000 else a
    x = (0.65 * a + 0.4 * b) * e
    rel = np.clip((dur + 0.22 - t) / 0.2, 0, 1)
    return x * rel ** 1.5 * v


@lru_cache(None)
def musicbox(m, dur=1.6, v=0.7):
    f = float(mtof(m))
    seed(f'mb{m}')
    return modes(dur, [f, f * 2.0, f * 3.0, f * 5.4, f * 8.9], [0.6, 0.35, 0.2, 0.06, 0.03], [1, 0.3, 0.18, 0.2, 0.1], 0.0002, ph=0) * v


@lru_cache(None)
def brass(m, dur, v=0.8, bite=1.0):
    """Section stab or swell: five players, none of them agreeing about the pitch."""
    seed(f'br{m}{dur}{v}{bite}')
    d = dur + 0.08
    n = ns(d)
    t = tt(d)
    x = np.zeros(n)
    for _ in range(4):
        f = float(mtof(m)) * 2 ** (R.normal(0, 5) / 1200)
        fe = f * (1 - 0.03 * np.exp(-t / rnd(0.012, 0.03))) * (1 + 0.0035 * np.sin(TAU * rnd(4.8, 5.8) * t + rnd(0, 6)) * np.clip(t / 0.4, 0, 1))
        x += saw(fe, ph=rnd(0, 1))
    k = float(mtof(m))
    cut = np.minimum(k * (1.5 + 7 * bite * v * (1 - np.exp(-t / 0.02)) * (0.45 + 0.55 * np.exp(-t / 0.12))), 9000)
    x = sweepf(x, 'lp', cut, 0.9)
    x = flt(x, ('pk', 1300, 1.0, 4), ('hp', 90))
    e = (1 - np.exp(-t / 0.012)) * np.clip((d - t) / 0.08, 0, 1) * (0.75 + 0.25 * np.exp(-t / 0.1))
    return np.tanh(1.3 * unit(x)) * e * v


@lru_cache(None)
def pipe(m, dur, v=0.9, reed=0.6):
    """Organ: a rank of flutes and a rank of reeds, slow to speak at the bottom."""
    seed(f'pipe{m}{dur}')
    f = float(mtof(m))
    d = dur + 0.18
    t = tt(d)
    x = sum(a * np.sin(TAU * f * h * t * (1 + R.normal(0, 0.0004)) + R.uniform(0, 6)) for h, a in ((1, 1), (2, 0.7), (3, 0.25), (4, 0.45), (6, 0.18), (8, 0.25)) if f * h < 16000)
    r = sum(saw(np.full(len(t), f * q), ph=rnd(0, 1)) for q in (0.998, 1.002, 0.5))
    r = flt(np.tanh(r), ('lp', min(f * 9, 7000)), ('pk', 700, 1, 4))
    ch = burst(d, 0.03, f, f * 6, 0, 0.004) * 0.12
    a = 0.02 + 0.05 * min(1, 60 / f)
    e = np.clip(t / a, 0, 1) ** 1.2 * np.clip((d - t) / 0.18, 0, 1) ** 1.2
    return (0.4 * x + reed * 0.5 * r + ch) * e * v * 0.5


@lru_cache(None)
def lead(m, dur, m0=None, kind='gtr', v=1.0):
    """Singing single line, sliding in from m0."""
    seed(f'lead{m}{dur}{m0}{kind}')
    d = dur + 0.03
    t = tt(d)
    n = len(t)
    f1 = float(mtof(m))
    f0 = float(mtof(m0)) if m0 is not None else f1 * 0.97
    f = f1 * (f0 / f1) ** np.exp(-t / (0.022 if m0 is not None else 0.012)) * (1 + 0.008 * np.sin(TAU * 5.4 * t) * np.clip((t - 0.12) / 0.25, 0, 1))
    if kind == 'gtr':
        x = 0.7 * saw(f) + 0.5 * pulse(f, pw=0.35)
        e = (1 - np.exp(-t / 0.002)) * (0.7 + 0.3 * np.exp(-t / 0.1))
    elif kind == 'sine':  # glassy, theremin-like
        x = np.sin(TAU * phase(f, n)) + 0.2 * np.sin(2 * TAU * phase(f, n)) + 0.06 * np.sin(3 * TAU * phase(f, n))
        e = np.clip(t / 0.05, 0, 1)
    else:  # 'square'
        x = pulse(f, pw=0.5) + 0.6 * saw(f * 1.004)
        e = (1 - np.exp(-t / 0.004)) * (0.6 + 0.4 * np.exp(-t / 0.2))
    return hann_fade(x * e, 0.001, 0.03) * v


@lru_cache(None)
def pluck(m, dur=0.5, bright=0.5):
    seed(f'pl{m}{bright}')
    return string(float(mtof(m)), dur, 1.2, bright, 0.2, 1, 7000) * np.exp(-tt(dur) / (dur * 0.5))


# ---------------------------------------------------------------- the desk

def smooth_step(want):
    """Samples per sixteenth, within half a percent of the wanted tempo, chosen so
    that the loop length has only small prime factors and transforms stay fast."""
    def big(n):
        m = 1
        for p in range(2, 200):
            while n % p == 0:
                n //= p
                m = p
        return max(m, n)
    c = range(int(want * 0.995), int(want * 1.005) + 1)
    return min(c, key=lambda n: (big(n) > 11, abs(n - want)))


class Song:
    def __init__(self, bpm, bars, div=16, seedname='song'):
        self.step = smooth_step(48000 * 60 / bpm / 4)
        self.bpm = 48000 * 60 / 4 / self.step
        self.bars = bars
        self.n = self.step * 16 * bars
        self.name = seedname
        self.out = np.zeros((2, self.n), F32)
        self.send = np.zeros((2, self.n), F32)    # to the big room
        self.hall = np.zeros((2, self.n), F32)    # to the long one
        self.kicks = []
        seed(seedname)

    @property
    def dur(self):
        return self.n / C.sr

    def at(self, bar, step=0.0):
        return int(round((bar * 16 + step) * self.step))

    def mono(self):
        return np.zeros(self.n, F32)

    # -- writing

    def put(self, buf, x, bar, step=0.0, g=1.0, hum=0.0):
        j = int(R.normal(0, hum) * C.sr) if hum else 0
        add(buf, x, self.at(bar, step) + j, g, circ=True)

    def riff(self, buf, bar, text, root, side, rep=1, tune=0):
        """Guitar tablature. One token per sixteenth: semitone plus articulation
        (see SHAPES), '-' holds, '.' is silence. Bars are separated by '|'."""
        for r in range(rep):
            b = bar
            for line in text.strip().split('|'):
                tk = line.split()
                if not tk:
                    continue
                q = 16 / len(tk)
                i = 0
                while i < len(tk):
                    if tk[i] in '.-':
                        i += 1
                        continue
                    k = i + 1
                    while k < len(tk) and tk[k] == '-':
                        k += 1
                    L = (k - i) * q
                    art = tk[i][-1]
                    semi = int(tk[i][:-1])
                    rr = int(R.integers(0, 4))
                    nst = max(1, int(np.ceil(L)))
                    x = gtr_note(root, semi, art, nst, self.step, rr, side)
                    if nst > L:
                        x = hann_fade(x[:int(L * self.step)], 0, 0.006)
                    acc = 1.0 if (i * q) % 4 == 0 else 0.86
                    self.put(buf, x, b, i * q, acc * rnd(0.92, 1.05), 0.0022)
                    i = k
                b += 1
            bar = b
        return bar

    def bass(self, buf, bar, text, root, kind='saw', rep=1, g=1.0):
        """Same notation; the articulation letter is m (short) or o (full), capital = accent."""
        for r in range(rep):
            for line in text.strip().split('|'):
                tk = line.split()
                if not tk:
                    continue
                q = 16 / len(tk)
                i = 0
                while i < len(tk):
                    if tk[i] in '.-':
                        i += 1
                        continue
                    k = i + 1
                    while k < len(tk) and tk[k] == '-':
                        k += 1
                    art = tk[i][-1]
                    semi = int(tk[i][:-1])
                    L = (k - i) * q * self.step / C.sr
                    if art in 'mMx':
                        L = min(L, 0.62 * q * self.step / C.sr * (k - i) + 0.02)
                    x = bass_note(root + semi, round(L, 4), kind, 1 if art.isupper() or i == 0 else 0, int(R.integers(0, 2)))
                    self.put(buf, x, bar, i * q, g)
                    i = k
                bar += 1
        return bar

    def hits(self, buf, bar, text, fn, rep=1, g=1.0, hum=0.0015, swing=0.0):
        """Drum notation, one character per step: X loud, x normal, o soft, . rest."""
        out = []
        lines = [l.replace(' ', '') for l in text.strip().split('|') if l.strip()]
        for r in range(rep):
            for line in lines:
                q = 16 / len(line)
                for i, c in enumerate(line):
                    if c == '.':
                        continue
                    v = {'X': 1.0, 'x': 0.82, 'o': 0.42, 'g': 0.25}[c]
                    s = i * q
                    if swing and (round(s) % 2):
                        s += swing
                    self.put(buf, fn(v, int(R.integers(0, 3))), bar, s, g * v ** 0.5, hum)
                    out.append(self.at(bar, s))
                bar += 1
        return out

    def melody(self, buf, bar, text, fn, g=1.0, hum=0.0, legato=0.0):
        """'note:length' tokens in sixteenths, r is a rest. fn(midi, seconds, previous)."""
        s = 0.0
        prev = None
        for tk in text.split():
            if tk == '|':
                continue
            a, L = tk.split(':')
            L = float(L)
            if a != 'r':
                m = note(a)
                x = fn(m, round((L + legato) * self.step / C.sr, 4), prev)
                self.put(buf, x, bar, s, g, hum)
                prev = m
            else:
                prev = None
            s += L
        return bar + s / 16

    # -- mixing

    def duck(self, times, depth=0.6, rel=0.09, hold=0.012):
        """Gain curve that makes room for the kick."""
        L = ns(rel * 5)
        t = np.arange(L) / C.sr
        s = depth * np.where(t < hold, np.minimum(1, t / 0.003 + 0.0), np.exp(-(t - hold) / rel))
        g = np.zeros(self.n)
        for a in times:
            i = (a + np.arange(L)) % self.n
            g[i] = np.maximum(g[i], s)
        return (1 - g).astype(F32)

    def bus(self, x, g=1.0, pan=0.0, eq=(), send=0.0, hall=0.0, width=None):
        """To the master: equalise, place, and share with the rooms."""
        x = x.astype(F32, copy=False)
        if eq:
            x = flt(x, *eq, circ=True)
        if x.ndim == 1:
            a = (pan + 1) * np.pi / 4
            x = np.stack([x * F32(np.cos(a) * 2 ** 0.5), x * F32(np.sin(a) * 2 ** 0.5)])
        x = x * F32(g)
        if DEBUG:
            import inspect
            line = inspect.stack()[1].code_context[0].strip()[:58]
            print(f'  {lufs(x):6.1f} LUFS  {ltas(x)}  {line}', flush=True)
        self.out += x
        if send:
            self.send += x * F32(send)
        if hall:
            self.hall += x * F32(hall)
        return x

    def master(self, target=-16.0, ceil=-1.6, room=(0.9, 0.4), hall=(2.6, 0.45), glue_=True, tilt=0.0):
        seed(self.name + 'rooms')
        if np.any(self.send):
            r = conv(self.send, space(room[0], room[1], 0.008, 14, 0.03, True, low=0.7), circ=True)
            self.out += flt(r, ('hp', 140), circ=True)
        if np.any(self.hall):
            r = conv(self.hall, space(hall[0], hall[1], 0.025, 10, 0.07, True, low=0.9), circ=True)
            self.out += flt(r, ('hp', 170), ('lp', 9000), circ=True)
        x = flt(self.out, ('hp', 30, 0.8), ('hs', 6500, 0.6, 1.0 + tilt), circ=True)
        x -= x.mean(-1, keepdims=True)
        x *= db(-18 - lufs(x))
        if glue_:  # two or three dB of bus compression, slow enough to let the drums through
            x = comp(x, -19, 1.8, 0.025, 0.16, 0, circ=True)
        for _ in range(3):
            x = x * db(target - lufs(x))
            x = limit(x, ceil, 0.0012, 0.04, circ=True)
        return x


NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def note(s):
    """'f#4', 'bb3' or a number."""
    if s.lstrip('-').isdigit():
        return int(s)
    m = NOTE[s[0].lower()]
    s = s[1:]
    while s and s[0] in '#b':
        m += 1 if s[0] == '#' else -1
        s = s[1:]
    return m + 12 * (int(s) + 1)


def pad(song, chords, wave='saw', cut=900, q=0.8, det=8, lfo=0.05, att=0.4, voices=3, vowel=None):
    """Long chords. chords: [(bar, bars, [notes])]. Stereo, detuned, breathing."""
    y = np.zeros((2, song.n))
    for bar, L, ms in chords:
        d = L * 16 * song.step / C.sr + 0.5
        n = ns(d)
        t = np.arange(n) / C.sr
        e = np.clip(t / att, 0, 1) ** 1.3 * np.clip((d - t) / 0.5, 0, 1) ** 1.3
        for m in ms:
            f = float(mtof(note(m) if isinstance(m, str) else m))
            for v in range(voices):
                dd = 2 ** (det * (v - (voices - 1) / 2) / 1200) if voices > 1 else 1
                w = f * dd * (1 + 0.0016 * np.sin(TAU * rnd(0.15, 0.5) * t + rnd(0, 6)))
                x = saw(w, ph=rnd(0, 1)) if wave == 'saw' else pulse(w, pw=0.35, ph=rnd(0, 1)) if wave == 'pulse' else np.sin(TAU * phase(w, n, rnd(0, 1)))
                p = (v / max(voices - 1, 1) * 1.6 - 0.8 + 1) * np.pi / 4
                add(y, np.stack([x * np.cos(p), x * np.sin(p)]) * e, song.at(bar), circ=True)
    if vowel:
        y = np.stack([bankf(c, vowel) for c in y])
    c = cut * (1 + lfo * 6 * (lfo_noise(song.dur, 0.12, -1, 1))) if lfo else cut
    if np.ndim(c):
        y = np.stack([tvf(ch, lambda tm, z: resp('lp', _at(c, tm), q, 0, z), 1024, 4096, 8192, True) for ch in y])
    else:
        y = flt(y, ('lp', c, q), circ=True)
    return (y / (np.std(y) + 1e-9) * 0.2).astype(F32)


def bankf(x, forms):
    h = [('bp', f, f / bw) for f, bw, g in forms]
    return sum(g * flt(x, s, circ=True) for s, (f, bw, g) in zip(h, forms))




# ------------------------------------------------------- a band with a mixer

class Band(Song):
    """Song plus named stems and a default mix, so a piece of music is only notes.

    Levels in LEVEL are the starting point; a piece passes its own changes."""
    LEVEL = dict(gtr=0.30, bass=0.29, seq=0.18, kick=0.72, snare=0.95, hat=0.68, ride=0.38, cym=0.48, tom=0.42, type=0.55, desk=0.42, metal=0.35, lead=0.15, brass=0.30, keys=0.2, organ=0.25, pad=0.40, choir=0.2)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.t = {}
        self.pads = []

    def __getitem__(self, k):
        if k not in self.t:
            self.t[k] = self.mono()
        return self.t[k]

    def gtr(self, bar, text, rep=1):
        for side in 'LR':
            self.riff(self['g' + side], bar, text, self.root, side, rep)

    def low(self, bar, text, rep=1, kind='saw', g=1.0):
        self.bass(self['bass'], bar, text, self.root, kind, rep, g)

    def seq(self, bar, text, rep=1, g=1.0):
        self.bass(self['seq'], bar, text, self.root, 'acid', rep, g)

    def drums(self, bar, rep=1, k='', s='', h='', o='', r='', b='', c='', t='', st='metal', kk='metal'):
        """k kick, s snare, h closed hat, o open hat, r ride, b ride bell, c china,
        t toms: digits 1 (high) to 4 (floor)."""
        if k:
            self.kicks += self.hits(self['kick'], bar, k, lambda v, q: kick(v, q, kk), rep)
        if s:
            self.hits(self['snare'], bar, s, lambda v, q: snare(v, q, st), rep)
        if h:
            self.hits(self['hat'], bar, h, hat, rep, 0.8)
        if o:
            self.hits(self['hat'], bar, o, lambda v, q: hat(v, q, 0.15), rep, 0.6)
        if r:
            self.hits(self['ride'], bar, r, lambda v, q: cymbal('ride', q) * v, rep, 0.8)
        if b:
            self.hits(self['ride'], bar, b, lambda v, q: cymbal('bell', q) * v, rep, 0.8)
        if c:
            self.hits(self['ride'], bar, c, lambda v, q: cymbal('china', q) * v, rep, 0.7)
        if t:
            for d, f in (('1', 146), ('2', 112), ('3', 84), ('4', 64)):
                self.hits(self['tom'], bar, ''.join(('x' if ch == d else '|' if ch == '|' else '.' if ch != ' ' else ' ') for ch in t), lambda v, q, f=f: tom(f, v, q), rep)

    def crash(self, *bars):
        for i, b in enumerate(bars):
            self.put(self['cym'], cymbal('crash' if i % 2 == 0 else 'crash2', i % 3), int(b), (b % 1) * 16, 1.0 if i % 2 == 0 else 0.85)

    def perc(self, stem, bar, kind, text, rep=1, g=1.0, hum=0.0015):
        self.hits(self[stem], bar, text, lambda v, q: office(kind, q, v), rep, g, hum)

    def sing(self, bar, text, kind='gtr', g=0.9, stem='lead'):
        self.melody(self[stem], bar, text, lambda m, d, p: lead(m, d, p, kind), g)

    def horns(self, bar, text, voices=(0,), v=0.85, bite=1.0, g=0.5):
        for i, iv in enumerate(voices):
            self.melody(self['brass'], bar, text, lambda m, d, p: brass(m + iv, min(d, 3.0), v, bite), g * (0.85 ** i))

    def organ(self, bar, text, voices=(0,), g=0.5, reed=0.6):
        for iv in voices:
            self.melody(self['organ'], bar, text, lambda m, d, p: pipe(m + iv, d, 0.9, reed), g)

    def choir(self, chords, g=0.6, att=0.25):
        """Voices on 'ah', made from the same chords as everything else."""
        self.pads.append((pad(self, chords, cut=5000, lfo=0, att=att, voices=4, det=16, vowel=[(620, 110, 1), (1080, 130, 0.7), (2650, 260, 0.35), (3400, 350, 0.2)]), g))

    def chords(self, *a, g=1.0, **k):
        self.pads.append((pad(self, *a, **k), g))

    def mixdown(self, target=-16.0, duck=(0.7, 0.075), gain=1.0, room=(0.9, 0.4), hall=(2.6, 0.45), tilt=0.0, lead_amp=True, **lv):
        L = {**self.LEVEL, **lv}
        T = self.t
        dk = self.duck(self.kicks, *duck) if self.kicks else np.ones(self.n, F32)
        if 'gL' in T:
            for side, p in (('gL', -0.85), ('gR', 0.85)):
                a = amp(T.pop(side), gain, 0 if p < 0 else 1)
                self.bus(a * (0.6 + 0.4 * dk), L['gtr'], p, (('hp', 80),), 0.05)
        if 'bass' in T:
            self.bus(drive(T.pop('bass') * 0.8, 2.0, k=2, circ=True) * dk, L['bass'], 0, (('lp', 3000), ('pk', 280, 0.9, -2), ('pk', 900, 0.8, 4)))
        if 'seq' in T:
            self.bus(T.pop('seq') * dk, L['seq'], 0.25, (('hp', 200),), 0.1, 0.1)
        if 'kick' in T:
            self.bus(T.pop('kick'), L['kick'], 0, (('pk', 55, 1.2, 1.5), ('pk', 330, 1, -4)), 0.04)
        if 'snare' in T:
            self.bus(T.pop('snare'), L['snare'], 0, (('hp', 120),), 0.17, 0.03)
        for k, p, eq, sd, hl in (('hat', 0.35, (), 0.03, 0), ('ride', -0.4, (), 0.06, 0), ('cym', 0.1, (('hp', 300),), 0.08, 0.05), ('tom', -0.2, (), 0.2, 0),
                                 ('type', -0.5, (('hp', 350),), 0.08, 0), ('desk', 0.15, (('hp', 100),), 0.14, 0), ('metal', -0.25, (('hp', 160),), 0.2, 0.1),
                                 ('brass', 0.1, (('hp', 110),), 0.12, 0.12), ('keys', -0.1, (('hp', 160),), 0.12, 0.35), ('organ', 0.0, (('hp', 70),), 0.08, 0.2)):
            if k in T:
                self.bus(T.pop(k), L[k], p, eq, sd, hl)
        if 'lead' in T:
            x = T.pop('lead')
            x = amp(x, 0.6, 2, 200, 4) if lead_amp else x
            self.bus(x, L['lead'], 0.12, (('hp', 250), ('lp', 7000)), 0.05, 0.35)
        for p, g in self.pads:
            self.bus(p * (0.35 + 0.65 * dk), L['pad'] * g, eq=(('hp', 180 if target > -19 else 45),), hall=0.28)
        self.extra(dk, L)
        assert not T, f'unmixed stems: {list(T)}'
        return self.master(target, room=room, hall=hall, tilt=tilt, glue_=target > -19)

    def extra(self, dk, L):
        """Hook for odd stems."""

    def drone(self, bar, text, g=1.0):
        """Plain low pulses for the calm versions."""
        self.bass(self['sub'], bar, text, self.root, 'sub', 1, g)


class Calm(Band):
    """The same bars with the lights off."""
    LEVEL = dict(Band.LEVEL, sub=0.23, seq=0.32, soft=0.38, tick=0.26, type=0.45, desk=0.32, metal=0.3, keys=0.27, pluck=0.36, pad=0.36, brass=0.14, organ=0.14, lead=0.05, hat=0.14, tom=0.2, ride=0.1)

    def heart(self, bar, text, rep=1):
        self.kicks += self.hits(self['soft'], bar, text, lambda v, r: kick(v, r, 'soft'), rep)

    def ep(self, bar, text, v=0.6, g=0.85):
        self.melody(self['keys'], bar, text, lambda m, d, p: epiano(m, d, v), g)

    def pl(self, bar, text, L=1.6, g=0.7, bright=0.5):
        self.melody(self['pluck'], bar, text, lambda m, d, p: pluck(m, L, bright), g)

    def extra(self, dk, L):
        T = self.t
        if 'sub' in T:
            self.bus(T.pop('sub'), L['sub'], 0, (('lp', 900),))
        if 'soft' in T:
            self.bus(T.pop('soft'), L['soft'], 0, (), 0.06)
        if 'tick' in T:
            self.bus(T.pop('tick'), L['tick'], 0.4, (), 0.2)
        if 'pluck' in T:
            self.bus(T.pop('pluck'), L['pluck'], 0.3, (('hp', 100),), 0.1, 0.5)

    def mixdown(self, target=-22.0, duck=(0.4, 0.12), room=(1.1, 0.3), hall=(3.4, 0.35), **k):
        if 'keys' in self.t:  # the vibrato of an old suitcase piano
            r = round(4.5 * self.dur) / self.dur
            self.t['keys'] = flt(self.t['keys'], ('lp', 3800), circ=True) * (1 + 0.25 * np.sin(TAU * r * np.arange(self.n) / C.sr))
        return super().mixdown(target, duck, room=room, hall=hall, lead_amp=False, **k)
