"""Red Ledger HD synth library. Pure numpy, no samples.

Signals are float arrays with time on the last axis, so stereo is (2, n).
C.sr is the working sample rate: 44100 for effects and voice, 48000 for music.
Filters are applied in the frequency domain. With circ=True they wrap around,
which is what makes loops seamless: a tail that runs past the end lands on the
start.
"""
import struct
import wave
import zlib
from functools import lru_cache

import numpy as np


class C:
    sr = 44100


R = np.random.default_rng(1)
TAU = 2 * np.pi


def seed(name):
    """Every asset seeds itself from its own name, so builds are repeatable."""
    R.bit_generator.state = np.random.default_rng(zlib.crc32(str(name).encode())).bit_generator.state


def ns(sec):
    return int(round(sec * C.sr))


def tt(dur):
    return np.arange(ns(dur)) / C.sr


def db(x):
    return 10 ** (x / 20)


def todb(x):
    return 20 * np.log10(max(float(x), 1e-9))


def rnd(a, b):
    return R.uniform(a, b)


def lrnd(a, b, n=None):
    """Random, evenly spread in pitch."""
    return np.exp(R.uniform(np.log(a), np.log(b), n))


def mtof(m):
    return 440.0 * 2 ** ((np.asarray(m, float) - 69) / 12)


# ------------------------------------------------------------- envelopes

def seg(dur, pts, log=False):
    """Breakpoint envelope [(time, value), ...]. log=True for pitches."""
    t = tt(dur) if not isinstance(dur, np.ndarray) else dur
    p = np.array(pts, float)
    if log:
        return np.exp(np.interp(t, p[:, 0], np.log(np.maximum(p[:, 1], 1e-6))))
    return np.interp(t, p[:, 0], p[:, 1])


def dec(dur, tau, att=0.0004):
    """Struck envelope: near-instant smooth attack, exponential fall."""
    t = tt(dur)
    return (1 - np.exp(-t / max(att, 1e-5))) * np.exp(-t / tau)


def swell(dur, a, r, curve=2.0):
    """Rise for a seconds, fall for r seconds at the end."""
    t = tt(dur)
    up = np.clip(t / max(a, 1e-5), 0, 1) ** curve
    dn = np.clip((dur - t) / max(r, 1e-5), 0, 1) ** curve
    return up * dn


def hann_fade(x, a=0.0, r=0.0):
    x = np.array(x, float)
    n = x.shape[-1]
    na, nr = min(ns(a), n), min(ns(r), n)
    if na > 1:
        x[..., :na] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(na) / na)
    if nr > 1:
        x[..., -nr:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, nr + 1) / nr)
    return x


# ------------------------------------------------------------ oscillators

def phase(f, n, ph=0.0):
    f = np.broadcast_to(np.asarray(f, float), (n,))
    p = np.empty(n)
    p[0] = 0
    np.cumsum(f[:-1] / C.sr, out=p[1:])
    return p + ph


def _n(f, dur):
    return len(f) if dur is None else ns(dur)


def sine(f, dur=None, ph=0.0):
    return np.sin(TAU * phase(f, _n(f, dur), ph))


def _blep(p, dt):
    y = np.zeros_like(p)
    m = p < dt
    x = p[m] / dt[m]
    y[m] = x + x - x * x - 1
    m = p > 1 - dt
    x = (p[m] - 1) / dt[m]
    y[m] = x * x + x + x + 1
    return y


def saw(f, dur=None, ph=0.0):
    n = _n(f, dur)
    p = phase(f, n, ph) % 1.0
    dt = np.broadcast_to(np.asarray(f, float) / C.sr, (n,))
    return 2 * p - 1 - _blep(p, dt)


def pulse(f, dur=None, pw=0.5, ph=0.0):
    n = _n(f, dur)
    p = phase(f, n, ph) % 1.0
    dt = np.broadcast_to(np.asarray(f, float) / C.sr, (n,))
    return np.where(p < pw, 1.0, -1.0) + _blep(p, dt) - _blep((p - pw) % 1.0, dt) - (2 * pw - 1)


def tri(f, dur=None, ph=0.0):
    p = phase(f, _n(f, dur), ph) % 1.0
    return 4 * np.abs(p - 0.5) - 1


def fm(fc, ratio, index, dur=None, ph=0.0):
    n = _n(fc, dur)
    f = np.broadcast_to(np.asarray(fc, float), (n,))
    m = np.sin(TAU * phase(f * ratio, n))
    return np.sin(TAU * phase(f, n, ph) + index * m)


def hum(f0, dur, amps, jitter=0.0):
    """Steady harmonic tone. amps is a list per harmonic. Loops when f0*dur is whole."""
    t = tt(dur)
    y = np.zeros(len(t))
    for k, a in enumerate(amps, 1):
        if a:
            y += a * np.sin(TAU * f0 * k * t + R.uniform(0, TAU))
    return y


# ------------------------------------------------------------------ noise

def noise(dur, slope=0.0, lo=20.0, hi=20000.0):
    """Noise with a spectral slope in dB/octave, band limited. Loops by construction."""
    n = ns(dur) if not isinstance(dur, (int, np.integer)) or dur < 400 else int(dur)
    n = max(n, 8)
    X = np.fft.rfft(R.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / C.sr)
    g = np.zeros_like(f)
    m = f > 0
    g[m] = (f[m] / 1000.0) ** (slope / 6.0206)
    g[m] *= 1 / np.sqrt(1 + (lo / f[m]) ** 8) / np.sqrt(1 + (f[m] / hi) ** 8)
    y = np.fft.irfft(X * g, n)
    return y / (np.std(y) + 1e-12)


def lfo_noise(dur, rate, lo=0.0, hi=1.0):
    """Slow random curve between lo and hi. Loops."""
    n = ns(dur)
    k = max(3, int(round(dur * rate)))
    v = R.uniform(0, 1, k)
    x = np.arange(n) / n * k
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return lo + (hi - lo) * (v[i % k] * (1 - f) + v[(i + 1) % k] * f)


# ---------------------------------------------------------------- filters

def bq(kind, f, q=0.7071, g=0.0):
    """RBJ biquad coefficients. f, q, g may be arrays (one filter per frame)."""
    f = np.clip(np.asarray(f, float), 5.0, C.sr * 0.49)
    w = TAU * f / C.sr
    c, s = np.cos(w), np.sin(w)
    al = s / (2 * np.asarray(q, float))
    A = 10 ** (np.asarray(g, float) / 40)
    if kind == 'lp':
        b = ((1 - c) / 2, 1 - c, (1 - c) / 2)
        a = (1 + al, -2 * c, 1 - al)
    elif kind == 'hp':
        b = ((1 + c) / 2, -(1 + c), (1 + c) / 2)
        a = (1 + al, -2 * c, 1 - al)
    elif kind == 'bp':
        b = (al, 0 * al, -al)
        a = (1 + al, -2 * c, 1 - al)
    elif kind == 'nt':
        b = (1 + 0 * al, -2 * c, 1 + 0 * al)
        a = (1 + al, -2 * c, 1 - al)
    elif kind == 'pk':
        b = (1 + al * A, -2 * c, 1 - al * A)
        a = (1 + al / A, -2 * c, 1 - al / A)
    elif kind in ('ls', 'hs'):
        r = 2 * np.sqrt(A) * al
        k = 1 if kind == 'ls' else -1
        b = (A * ((A + 1) - k * (A - 1) * c + r), k * 2 * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - r))
        a = ((A + 1) + k * (A - 1) * c + r, -k * 2 * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - r)
    else:
        raise ValueError(kind)
    return b, a


def resp(kind, f, q=0.7071, g=0.0, z=None):
    """Complex response on the unit circle points z (= exp(-jw))."""
    if kind in ('lp4', 'hp4', 'lp8', 'hp8'):
        qs = (0.5412, 1.3066) if kind[2] == '4' else (0.5098, 0.6013, 0.9, 2.5629)
        h = 1
        for qq in qs:
            h = h * resp(kind[:2], f, qq, 0, z)
        return h
    b, a = bq(kind, f, q, g)
    if np.ndim(b[0]):
        b = [np.asarray(v)[:, None] for v in b]
        a = [np.asarray(v)[:, None] for v in a]
    return (b[0] + z * (b[1] + z * b[2])) / (a[0] + z * (a[1] + z * a[2]))


def _good(n):
    """Next length with only small prime factors."""
    while True:
        m = n
        for p in (2, 3, 5, 7):
            while m % p == 0:
                m //= p
        if m == 1:
            return n
        n += 1


@lru_cache(2)
def _circle(m):
    return np.exp(-1j * TAU * np.arange(m // 2 + 1) / m)


def flt(x, *specs, circ=False, tail=0.0):
    """Cascade of static filters, e.g. flt(x, ('hp', 80), ('pk', 900, 2, 6))."""
    n = x.shape[-1]
    m = n if circ else _good(n + ns(max(tail, 0.25)))
    X = np.fft.rfft(x, m)
    z = _circle(m)
    h = 1
    for s in specs:
        h = h * resp(*s, z=z)
    if X.dtype == np.complex64:
        h = h.astype(np.complex64)
    X *= h
    y = np.fft.irfft(X, m)
    return y[..., :n + (0 if circ else ns(tail))]


def tvf(x, fn, hop=128, win=512, nfft=4096, circ=False):
    """Time-varying filter. fn(times, z) returns the response, one row per frame.

    Each windowed grain gets the exact filter of its moment and rings on into
    the next ones, so fast sweeps stay clean.
    """
    n = len(x)
    w = 0.5 - 0.5 * np.cos(TAU * np.arange(win) / win)
    w /= win / hop / 2
    z = np.exp(-1j * TAU * np.arange(nfft // 2 + 1) / nfft)
    if circ:
        k = int(round(n / hop))
        starts = np.round(np.arange(k) * n / k).astype(int)
        pad = 0
        w = w * (n / k / hop)
    else:
        pad = win
        x = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
        starts = np.arange(0, len(x) - win + 1, hop)
    out = np.zeros(len(x) + nfft + win)
    for c in range(0, len(starts), 512):
        st = starts[c:c + 512]
        ix = st[:, None] + np.arange(win)
        g = x[ix % n if circ else ix] * w
        tm = (st + win / 2 - pad) / C.sr
        if circ:
            tm = tm % (n / C.sr)
        Y = np.fft.irfft(np.fft.rfft(g, nfft) * fn(tm, z), nfft)
        for i, s0 in enumerate(st):
            out[s0:s0 + nfft] += Y[i]
    if circ:
        y = out[:n].copy()
        for c in range(n, len(out), n):
            e = out[c:c + n]
            y[:len(e)] += e
        return y
    return out[pad:pad + n]


def _at(env, tm):
    if np.ndim(env) == 0:
        return np.full(len(tm), float(env))
    i = np.clip((tm * C.sr).astype(int), 0, len(env) - 1)
    return np.asarray(env)[i]


def sweepf(x, kind, f, q=0.7071, circ=False):
    """Swept filter; f and q may be envelopes of the length of x."""
    return tvf(x, lambda tm, z: resp(kind, _at(f, tm), _at(q, tm), 0, z), circ=circ)


def conv(x, ir, circ=False, keep=False):
    n = x.shape[-1]
    if circ:
        if ir.shape[-1] > n:
            k = int(np.ceil(ir.shape[-1] / n))
            ir = np.pad(ir, [(0, 0)] * (ir.ndim - 1) + [(0, k * n - ir.shape[-1])])
            ir = ir.reshape(ir.shape[:-1] + (k, n)).sum(-2)
        ir = ir.astype(x.dtype)
        return np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    m = _good(n + ir.shape[-1])
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    return y[..., :n + ir.shape[-1] - 1] if keep else y[..., :n]


def minphase(mag, n):
    """Minimum-phase impulse response from a magnitude curve on rfft bins of size n."""
    c = np.fft.irfft(np.log(np.maximum(mag, 1e-6)), n)
    c[1:n // 2] *= 2
    c[n // 2 + 1:] = 0
    return np.fft.irfft(np.exp(np.fft.rfft(c)), n)


# ------------------------------------------------------------- nonlinear

def oversample(x, fn, k=4, circ=False):
    """Run fn at k times the rate. fn must be memoryless."""
    n = x.shape[-1]
    p = 0 if circ else min(256, n)
    m = n if circ else _good(n + 2 * p)
    if not circ:
        x = np.concatenate([np.zeros(x.shape[:-1] + (p,)), x, np.zeros(x.shape[:-1] + (m - n - p,))], -1)
    X = np.fft.rfft(x)
    U = np.zeros(X.shape[:-1] + (m * k // 2 + 1,), complex)
    U[..., :X.shape[-1]] = X
    if m % 2 == 0:
        U[..., X.shape[-1] - 1] *= 0.5
    y = fn(np.fft.irfft(U, m * k) * k)
    y = np.fft.irfft(np.fft.rfft(y)[..., :X.shape[-1]], m) / k
    return y if circ else y[..., p:p + n]


def drive(x, g, bias=0.0, k=4, circ=False):
    """Soft saturation, level kept roughly constant for quiet input."""
    o = np.tanh(bias)
    return oversample(x, lambda u: (np.tanh(g * u + bias) - o) / np.tanh(g), k, circ)


def crush(x, bits, hold=1):
    q = 2.0 ** (bits - 1)
    y = np.round(x * q) / q
    return np.repeat(y[::hold], hold)[:len(x)] if hold > 1 else y


# --------------------------------------------------------------- dynamics

_CR = 64


def envf(x, att, rel, circ=False, mode='peak'):
    """Envelope follower at control rate, returned per block of 64 samples."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(0)
    n = len(m)
    k = -(-n // _CR)
    m = np.pad(m, (0, k * _CR - n)).reshape(k, _CR)
    v = m.max(1) if mode == 'peak' else np.sqrt((m ** 2).mean(1))
    ca = np.exp(-_CR / C.sr / max(att, 1e-5))
    cr = np.exp(-_CR / C.sr / max(rel, 1e-5))
    e = 0.0
    out = np.empty(k)
    for _ in range(2 if circ else 1):
        for i, a in enumerate(v.tolist()):
            c = ca if a > e else cr
            e = a + (e - a) * c
            out[i] = e
    return out


def _up(g, n):
    x = (np.arange(n) - _CR / 2) / _CR
    return np.interp(x, np.arange(len(g)), g)


def comp(x, thr=-18, ratio=4, att=0.005, rel=0.12, makeup=0.0, circ=False, side=None, knee=6.0, mode='rms'):
    e = 20 * np.log10(envf(x if side is None else side, att, rel, circ, mode) + 1e-9)
    o = e - thr
    k = knee / 2
    over = np.where(o <= -k, 0, np.where(o >= k, o, (o + k) ** 2 / (4 * k + 1e-9)))
    g = 10 ** ((over * (1 / ratio - 1) + makeup) / 20)
    return x * _up(g, x.shape[-1])


def _slmax(v, w, circ):
    """Sliding maximum over w samples centred."""
    h = w // 2
    p = np.pad(v, (h, h), mode='wrap' if circ else 'edge')
    k = 1
    while k * 2 <= 2 * h + 1:
        p = np.maximum(p[:-k], p[k:])
        k *= 2
    r = 2 * h + 1 - k
    if r:
        p = np.maximum(p[:-r], p[r:])
    return p


def limit(x, ceil=-3.0, look=0.0015, rel=0.03, circ=False):
    """Look-ahead limiter: nothing passes the ceiling and nothing clicks."""
    c = db(ceil)
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(0)
    if m.max() <= c:
        return x
    over = np.maximum(m / c, 1.0)
    w = max(3, ns(look) * 2 + 1)
    n = len(m)
    red = np.log(_slmax(over, 2 * w + 1, circ))
    # hold then release: a second wider smoothing of the held curve
    wr = max(3, ns(rel) | 1)
    k = np.hanning(w + 2)[1:-1]
    k /= k.sum()
    kr = np.exp(-np.arange(wr * 3) / wr)
    # fast part guarantees the ceiling, slow part keeps the level from pumping
    fast = _sm(red, k, circ)
    slow = np.maximum(fast, _relmax(red, wr, circ))
    g = np.exp(-_sm(np.maximum(_slmax(slow, w, circ), 0), k, circ))
    return x * g


def _sm(v, k, circ):
    h = len(k) // 2
    p = np.pad(v, (h, h), mode='wrap' if circ else 'edge')
    m = _good(len(p) + len(k))
    y = np.fft.irfft(np.fft.rfft(p, m) * np.fft.rfft(k, m), m)
    return y[2 * h:2 * h + len(v)]


def _relmax(v, rel, circ):
    """Exponential release at control rate."""
    k = -(-len(v) // _CR)
    b = np.pad(v, (0, k * _CR - len(v)), mode='edge').reshape(k, _CR).max(1)
    c = np.exp(-_CR / rel)
    e = 0.0
    o = np.empty(k)
    for _ in range(2 if circ else 1):
        for i, a in enumerate(b.tolist()):
            e = a if a > e else a + (e - a) * c
            o[i] = e
    return _up(o, len(v))


# ----------------------------------------------------------- struck things

BAR = np.array([((2 * k + 1) / 3.0112) ** 2 for k in range(1, 16)])


def plate(n, r=0.72):
    m = np.array(sorted((a * a + (b * r) ** 2) for a in range(1, 12) for b in range(1, 12)))
    return (m / m[0])[:n]


def modes(dur, f, tau, a, hard=0.0003, ph=None):
    """Sum of ringing modes. hard is the contact time: short is a hard hit."""
    t = tt(dur)
    y = np.zeros(len(t))
    f, tau, a = np.broadcast_arrays(np.asarray(f, float), np.asarray(tau, float), np.asarray(a, float))
    for i in range(len(f)):
        if f[i] > C.sr * 0.46 or f[i] < 15:
            continue
        x = f[i] * hard
        g = 1 / (1 + (2.2 * x) ** 2)
        m = min(len(t), int(tau[i] * 9 * C.sr) + 8)
        p = R.uniform(0, 0.15) if ph is None else ph
        y[:m] += a[i] * g * np.exp(-t[:m] / tau[i]) * np.sin(TAU * (f[i] * t[:m] + p))
    att = min(max(8, int(hard * C.sr * 0.6)), len(y))
    y[:att] *= np.sin(np.linspace(0, np.pi / 2, att))
    return hann_fade(y, 0, dur * 0.25)


def metal(dur, f0, n=12, tau=0.2, hard=0.0002, kind='plate', loose=0.03, damp=0.45, tilt=0.25):
    """Struck steel. damp: how much faster high modes die. tilt: how much quieter they are."""
    r = {'plate': plate(n, rnd(0.6, 0.85)), 'bar': BAR[:n], 'bell': np.array([0.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.16, 5.43, 6.8, 8.2])[:n]}[kind]
    n = len(r)
    f = f0 * r * (1 + loose * R.standard_normal(n))
    a = r ** -tilt * R.uniform(0.5, 1.0, n)
    a[0] *= 0.45  # a clamped part never rings mostly on its lowest mode
    T = tau * r ** -damp * R.uniform(0.7, 1.2, n)
    T[0] *= 0.6
    return modes(dur, f, T, a, hard)


def wood(dur, f0, tau=0.035, hard=0.0008, n=9):
    r = np.array([1, 1.7, 2.4, 3.1, 4.3, 5.6, 7.1, 8.8, 11])[:n]
    f = f0 * r * (1 + 0.05 * R.standard_normal(n))
    return modes(dur, f, tau * r ** -0.7, r ** -0.6 * R.uniform(0.6, 1, n), hard)


def glass(dur, f0, n=14, tau=0.12, hard=0.00008):
    f = f0 * np.sort(R.uniform(1, 6.5, n))
    f[0] = f0
    return modes(dur, f, tau * (f0 / f) ** 0.5 * R.uniform(0.5, 1.3, n), R.uniform(0.3, 1, n), hard)


def thump(dur, f1, f0, drop=0.02, tau=0.1, att=0.0008, ph=0.0):
    """Pitch-dropping low body, the core of anything heavy."""
    t = tt(dur)
    f = f0 + (f1 - f0) * np.exp(-t / drop)
    return np.sin(TAU * phase(f, len(t), ph)) * dec(dur, tau, att)


def burst(dur, tau, lo=20, hi=20000, slope=0.0, att=0.0002):
    n = noise(dur, slope, lo, hi)
    return n * dec(dur, tau, att)


# ---------------------------------------------------------- material grains

def scatter(dur, dens, kernels, power=1.6, circ=False):
    """Random clicks at a density (per second, may be an envelope) with a
    power-law of loudness, each ringing through one of a few small kernels.
    This is what crumpled paper, gravel, embers and rain have in common."""
    n = ns(dur)
    d = np.broadcast_to(np.asarray(dens, float), (n,)) / C.sr
    hit = np.flatnonzero(R.random(n) < d)
    a = np.minimum(R.pareto(power, len(hit)) + 0.15, 9.0) * R.choice([-1, 1], len(hit))
    which = R.integers(0, len(kernels), len(hit))
    L = max(len(k) for k in kernels)
    m = n if circ else _good(n + L)
    Y = 0
    for i, k in enumerate(kernels):
        s = np.zeros(m)
        np.add.at(s, hit[which == i], a[which == i])
        Y = Y + np.fft.rfft(s) * np.fft.rfft(k, m)
    return np.fft.irfft(Y, m)[:n]


def paper_k(n=10, lo=1200, hi=8000, tau=0.0012):
    """Little stiff snaps with a broad resonance: sheet paper."""
    out = []
    for _ in range(n):
        d = 0.016
        f = lrnd(lo, hi)
        k = noise(d, 0, f * 0.5, min(f * 2.2, 18000)) * dec(d, tau * rnd(0.5, 2.5), 0.00005)
        k = k + 0.7 * modes(d, [f, f * rnd(1.3, 1.9)], tau * rnd(1, 3), [1, 0.5], 0.00003)
        out.append(k / np.sqrt(np.sum(k ** 2)))
    return out


def paper(dur, dens=900, env=None, lo=1200, hi=8000, tau=0.0012, power=1.7, circ=False):
    """Crumpling paper. dens around 200 is a slow fold, 3000 is a fist."""
    y = scatter(dur, dens, paper_k(10, lo, hi, tau), power, circ)
    if env is not None:
        y = y * env
    return y


def tear(dur, rate, env=None, lo=700, hi=9000):
    """Ripping: fibres letting go in a fast uneven ratchet, pitch follows speed."""
    n = ns(dur)
    r = np.broadcast_to(np.asarray(rate, float), (n,)) * (1 + 0.35 * np.interp(np.arange(n), np.arange(0, n + 200, 200), R.standard_normal(len(np.arange(0, n + 200, 200)))))
    p = np.floor(np.cumsum(np.maximum(r, 20) / C.sr))
    hit = np.flatnonzero(np.diff(p, prepend=0) > 0)
    s = np.zeros(n)
    s[hit] = R.uniform(0.3, 1.0, len(hit)) * R.choice([-1, 1], len(hit), p=[0.3, 0.7])
    ks = paper_k(4, lo, hi, 0.0009)
    y = sum(conv(s * (R.random(n) < 0.6), k) for k in ks)
    y = y + 0.35 * noise(n, -2, lo, hi) * np.abs(conv(np.abs(s), dec(0.01, 0.002)))[:n]
    return y if env is None else y * env


def bubble(f, tau=0.03, rise=0.8, dur=None):
    """One bubble: a damped ping whose pitch climbs as it reaches the surface."""
    dur = dur or tau * 6
    t = tt(dur)
    fr = f * (1 + rise * t / tau * 0.3)
    return np.sin(TAU * phase(np.minimum(fr, 9000), len(t))) * dec(dur, tau, 0.0008)


def bubbles(dur, count, lo=200, hi=1800, env=None, circ=False):
    n = ns(dur)
    y = np.zeros(n)
    p = None if env is None else np.asarray(env) / np.sum(env)
    for _ in range(int(count)):
        i = R.integers(0, n) if p is None else R.choice(n, p=p)
        f = lrnd(lo, hi)
        b = bubble(f, rnd(4, 12) / f, rnd(0.3, 1.6)) * rnd(0.2, 1) * (lo / f) ** 0.3
        add(y, b, i, circ=circ)
    return y


def add(buf, x, at, gain=1.0, circ=False):
    """Mix x into buf at sample `at`, wrapping when circ."""
    n = buf.shape[-1]
    m = x.shape[-1]
    if circ:
        at %= n
        i = 0
        while i < m:
            k = min(m - i, n - at)
            buf[..., at:at + k] += gain * x[..., i:i + k]
            i += k
            at = 0
        return buf
    if at < 0:
        x, m, at = x[..., -at:], m + at, 0
    k = min(m, n - at)
    if k > 0:
        buf[..., at:at + k] += gain * x[..., :k]
    return buf


def mix(dur, *layers):
    """mix(dur, (signal, gain, time), ...)"""
    y = np.zeros(ns(dur))
    for l in layers:
        g = l[1] if len(l) > 1 else 1.0
        add(y, l[0], ns(l[2]) if len(l) > 2 else 0, g)
    return hann_fade(y, 0, min(0.06, dur * 0.2))


def body(dur, f1, f0, drop, tau, grit=0.6, g=2.5, att=0.0005):
    """Weight without the 808: the falling tone is roughened by low noise, so it
    reads as mass moving air and not as a note."""
    x = thump(dur, f1, f0, drop, tau, att)
    n = noise(dur, -4, f0 * 0.8, f0 * 7) * dec(dur, tau * 0.7, att)
    return np.tanh(g * (x + grit * unit(n))) * dec(dur, tau * 2.5, att)


def glue(x, lo=0.55, hi=0.8, g_lo=1.6, g_hi=2.6, fc=170, tilt=8):
    """Two-band saturation: the low end cannot modulate the crack, and each half
    sits at a level that is chosen, not left over."""
    a = flt(x, ('lp4', fc))
    b = flt(x - a, ('hs', 800, 0.6, tilt), ('hp', fc * 0.9))
    return lo * drive(unit(a), g_lo, k=2) + hi * drive(unit(b), g_hi)


def bands(x, dur=0.2):
    """Share of energy (dB) in sub / low / mid / high / air, and the centroid."""
    x = x[:ns(dur)]
    P = np.abs(np.fft.rfft(x, max(len(x), 8192))) ** 2
    f = np.fft.rfftfreq(max(len(x), 8192), 1 / C.sr)
    e = [P[(f >= a) & (f < b)].sum() for a, b in ((20, 90), (90, 300), (300, 2000), (2000, 6000), (6000, 22000))]
    return [round(10 * np.log10(v / P.sum() + 1e-9)) for v in e], int((P * f).sum() / P.sum())


def unit(x):
    return x / (np.max(np.abs(x)) + 1e-12)


# ------------------------------------------------------------- resonators

def throat(dur, f0, forms, rough=0.3, breath=0.2, open_=0.6, sub=0.0, jit=0.02, circ=False):
    """Creature voice: a buzzing source with jitter and growl through moving formants.

    forms: list of (freq env, bandwidth, gain)."""
    n = ns(dur)
    f = np.broadcast_to(np.asarray(f0, float), (n,))
    k = np.arange(0, n + 240, 240)
    f = f * (1 + jit * np.interp(np.arange(n), k, R.standard_normal(len(k))))
    p = phase(f, n)
    x = np.maximum(0, np.sin(TAU * p)) ** (1 + 3 * open_)
    x = np.diff(x, prepend=0)
    x /= np.std(x) + 1e-9
    if sub:
        x = x * (1 + sub * np.sign(np.sin(TAU * p / 2)) * 0.8)
    if rough:
        x = x * (1 + rough * lfo_noise(dur, 55, -1, 1) * 1.6)
    x = x + breath * noise(n, -3, 100, 9000) * (0.4 + 0.6 * np.abs(np.sin(np.pi * p)))

    def H(tm, z):
        h = 0
        for i, (ff, bw, g) in enumerate(forms):
            fr = _at(ff, tm)
            h = h + g * (-1) ** i * resp('bp', fr, fr / bw, 0, z)
        return h
    return tvf(x, H, circ=circ)


# ----------------------------------------------------------------- spaces

def space(t60, bright=0.4, pre=0.0, early=10, size=0.02, stereo=False, density=1.0, low=1.0):
    """Synthetic room: early reflections, then noise that darkens as it decays."""
    dur = t60 * 1.1 + pre + size
    n = ns(dur)
    t = np.arange(n) / C.sr
    out = []
    bands = [(20, 200, low), (200, 800, 1.0), (800, 2500, 0.55 + 0.45 * bright), (2500, 7000, 0.25 + 0.55 * bright), (7000, 18000, 0.1 + 0.4 * bright)]
    for ch in range(2 if stereo else 1):
        y = np.zeros(n)
        for lo, hi, k in bands:
            y += noise(n, 0, lo, hi) * np.exp(-6.9 * t / (t60 * k)) * np.sqrt((hi - lo) / 18000.0) * (0.35 + 0.65 * k)
        y *= np.clip(t / max(size, 1e-4), 0, 1) ** 1.5 * density
        y /= np.sqrt(np.sum(y ** 2)) + 1e-12
        for _ in range(early):
            d = lrnd(max(size * 0.12, 0.0008), size * 2.2)
            i = ns(d)
            if i < n:
                y[i] += R.choice([-1, 1]) * 0.35 * np.exp(-d / (size * 1.6))
        out.append(np.concatenate([np.zeros(ns(pre)), y])[:n])
    return np.array(out) if stereo else out[0]


def room(x, t60=0.3, wet=0.2, bright=0.4, size=0.012, tail=None, circ=False, pre=0.0, low=1.0):
    ir = space(t60, bright, pre, 10, size, low=low)
    if circ:
        return x + wet * conv(x, ir, circ=True)
    tail = t60 * 0.8 if tail is None else tail
    p = np.concatenate([x, np.zeros(ns(tail))])
    return p + wet * conv(p, ir)


# --------------------------------------------------------------- loudness

def kweight(x):
    n = x.shape[-1]
    return flt(np.concatenate([x, np.zeros(x.shape[:-1] + (ns(0.05),))], -1), ('hs', 1682, 0.7072, 4.0), ('hp', 38.1, 0.5003))[..., :n]


def loud(x, win=0.2):
    """Loudest stretch, K-weighted, in LUFS-like dB. For effects."""
    e = kweight(x) ** 2
    if e.ndim > 1:
        e = e.sum(0)
    w = ns(win)
    c = np.concatenate([[0], np.cumsum(e)])
    if len(e) <= w:
        return 10 * np.log10(c[-1] / w + 1e-12) - 0.691
    return 10 * np.log10(np.max(c[w:] - c[:-w]) / w + 1e-12) - 0.691


def lufs(x):
    """Integrated loudness, BS.1770 gating."""
    e = kweight(x) ** 2
    if e.ndim > 1:
        e = e.sum(0)
    w, h = ns(0.4), ns(0.1)
    c = np.concatenate([[0], np.cumsum(e)])
    if len(e) < w:
        return 10 * np.log10(c[-1] / max(len(e), 1) + 1e-12) - 0.691
    i = np.arange(0, len(e) - w + 1, h)
    b = (c[i + w] - c[i]) / w
    l = 10 * np.log10(b + 1e-12) - 0.691
    g = b[l > -70]
    if not len(g):
        return -99.0
    r = 10 * np.log10(g.mean()) - 0.691 - 10
    return 10 * np.log10(b[(l > -70) & (l > r)].mean()) - 0.691


# ---------------------------------------------------------------- finish

def finish(x, target=-14.0, peak=-3.0, fade=0.02, circ=False, squash=8.0, trim=True, floor=-58):
    """Make an effect ready to ship: no DC, starts at once, ends clean, sits at its
    family's loudness. If the peak ceiling is in the way it is limited (at most
    squash dB), if it is louder than its family it is turned down."""
    x = np.asarray(x, float)
    x = flt(x, ('hp', 24, 0.6), circ=circ)
    if circ:
        x = x - x.mean()
    if not circ and trim:
        m = np.abs(x)
        pk = m.max()
        i = int(np.argmax(m > pk * 0.012))
        x = x[max(0, i - 12):]
        m = np.abs(x)
        last = len(m) - int(np.argmax(m[::-1] > pk * db(floor)))
        x = x[:min(len(x), last + ns(0.004))]
    x = x / (np.abs(x).max() + 1e-12) * db(peak)
    win = 0.2 if not circ else min(1.0, len(x) / C.sr)
    for _ in range(4):
        need = target - loud(x, win)
        if need <= 0.15:
            break
        red = min(need, squash)
        squash -= red
        x = limit(x * db(red), peak, circ=circ)
        if squash <= 0.05:
            break
    over = loud(x, win) - target
    if over > 0:
        x = x * db(-over)
    if not circ:
        x = hann_fade(x, 0.00025, min(fade, len(x) / C.sr * 0.3))
    return x


# --------------------------------------------------------------------- io

def write_wav(path, x, loop=False):
    d = np.clip(np.round(x * 32767 + (R.random(len(x)) - R.random(len(x))) * 0.5), -32768, 32767).astype('<i2')
    if not loop:
        d[0] = 0
        d[-1] = 0
    data = d.tobytes()
    ch = b'fmt ' + struct.pack('<IHHIIHH', 16, 1, 1, C.sr, C.sr * 2, 2, 16)
    if loop:
        # 'smpl' chunk: Godot and most tools pick the loop points up from here
        ch += b'smpl' + struct.pack('<I9I6I', 60, 0, 0, int(1e9 / C.sr), 60, 0, 0, 0, 1, 0, 0, 0, 0, len(d) - 1, 0, 0)
    ch += b'data' + struct.pack('<I', len(data)) + data
    with open(path, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 4 + len(ch)) + b'WAVE' + ch)


def read_wav(path):
    with wave.open(path) as w:
        n, c, sr = w.getnframes(), w.getnchannels(), w.getframerate()
        d = np.frombuffer(w.readframes(n), '<i2').astype(float) / 32768
    return (d if c == 1 else d.reshape(-1, c).T), sr


def png(path, a):
    a = np.asarray(a, np.uint8)
    h, w = a.shape[:2]
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()

    def ck(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2 if a.ndim == 3 else 0, 0, 0, 0)) + ck(b'IDAT', zlib.compress(raw, 6)) + ck(b'IEND', b''))
