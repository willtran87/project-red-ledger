"""Contact sheets: waveform over log-frequency spectrogram, for judging by eye.

look.py OUT.png [--from s --to s] file.wav ...        (python bundled with Blender)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsp

W, H1, H2 = 420, 60, 170


_G = dict(zip('abcdefghijklmnopqrstuvwxyz0123456789_.-', (
    '2575 6656 3443 6556 7467 7464 3457 5575 7227 1153 5655 4447 5775 7555 2552 6564 2563 6565 3426 7222 5557 5552 5577 5225 5522 7247 '
    '7557 2627 6247 6216 5571 7462 3474 7122 7272 7571 0007 0002 0070').split()))


def text(img, x, y, s, size=2):
    """4-row, 3-column pixel letters; each digit is a row of three bits."""
    for ch in s.lower():
        g = _G.get(ch)
        if g:
            for r, d in enumerate(g):
                for c in range(3):
                    if int(d) >> (2 - c) & 1:
                        img[y + r * size:y + r * size + size, x + c * size:x + c * size + size] = 235
        x += 4 * size
    return img


def cmap(v):
    v = np.clip(v, 0, 1)[..., None]
    pts = np.array([[8, 8, 16], [60, 20, 90], [190, 40, 60], [250, 160, 40], [255, 255, 220]], float)
    i = np.minimum((v * 4).astype(int), 3)
    f = v * 4 - i
    return (pts[i[..., 0]] * (1 - f) + pts[i[..., 0] + 1] * f).astype(np.uint8)


def spec(x, sr, w, h, fmin=30, fmax=None, win=None):
    fmax = fmax or sr / 2 * 0.95
    n = win or (1024 if len(x) < sr * 1.0 else 2048)
    nf = max(n * 2, 4096)
    c = np.linspace(0, max(len(x) - 1, 1), w).astype(int)
    p = np.pad(x, (n // 2, n // 2))
    g = p[c[:, None] + np.arange(n)] * np.hanning(n)
    S = np.abs(np.fft.rfft(g, nf)) / n * 4
    fr = np.geomspace(fmin, fmax, h)[::-1]
    b = fr / sr * nf
    i = b.astype(int)
    V = S[:, i] * (1 - (b - i)) + S[:, np.minimum(i + 1, nf // 2)] * (b - i)
    d = 20 * np.log10(V.T + 1e-7)
    return cmap((d + 85) / 70)


def panel(path, a=None, b=None, w=W, h=H2, label=True):
    x, sr = dsp.read_wav(path) if path.endswith('.wav') else (np.load(path), 48000)
    if x.ndim > 1:
        x = x.mean(0)
    a0 = 0 if a is None else a
    x = x[int(a0 * sr):(None if b is None else int(b * sr))]
    img = np.full((H1 + h + 20, w, 3), 24, np.uint8)
    e = np.array_split(x, w) if len(x) >= w else [x] * w
    for i, s in enumerate(e):
        lo, hi = s.min(), s.max()
        y0, y1 = int((1 - hi) * H1 / 2), int((1 - lo) * H1 / 2)
        img[20 + max(0, y0):20 + min(H1 - 1, y1) + 1, i] = (150, 200, 230)
    img[20 + H1:20 + H1 + h] = spec(x, sr, w, h)
    dur = len(x) / sr
    step = next(s for s in (0.02, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20) if dur / s <= 10)
    for k in range(1, int(dur / step) + 1):
        img[20 + H1:20 + H1 + 6, min(w - 1, int(k * step / dur * w))] = 255
    for f in (100, 1000, 10000):
        yy = int(np.log((sr / 2 * 0.95) / f) / np.log(sr / 2 * 0.95 / 30) * h)
        img[20 + H1 + yy, ::6] = (110, 110, 110)
    if label:
        img = text(img, 4, 5, f'{os.path.basename(path)[:-4]}  {dur:.2f}s  tick {step}  pk {dsp.todb(np.abs(x).max()):.1f}')
    return img


def sheet(paths, out, cols=4, **k):
    ps = [panel(p, **k) for p in paths]
    while len(ps) % cols:
        ps.append(np.zeros_like(ps[0]))
    rows = [np.concatenate([np.pad(p, ((0, 6), (0, 6), (0, 0))) for p in ps[i:i + cols]], 1) for i in range(0, len(ps), cols)]
    dsp.png(out, np.concatenate(rows))


if __name__ == '__main__':
    av = sys.argv[1:]
    k = {}
    for o, n in (('--from', 'a'), ('--to', 'b')):
        if o in av:
            i = av.index(o)
            k[n] = float(av[i + 1])
            del av[i:i + 2]
    cols = 4
    if '--cols' in av:
        i = av.index('--cols')
        cols = int(av[i + 1])
        del av[i:i + 2]
    if '--w' in av:
        i = av.index('--w')
        k['w'] = int(av[i + 1])
        del av[i:i + 2]
    if '--h' in av:
        i = av.index('--h')
        k['h'] = int(av[i + 1])
        del av[i:i + 2]
    sheet(av[1:], av[0], cols, **k)
