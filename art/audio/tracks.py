"""Registry of long pieces: music and ambience."""
import os

import numpy as np

import dsp

REG = {'music': {}, 'amb': {}}
CEIL = -1.6


def track(name, kind='music', **k):
    def deco(fn):
        REG[kind][name] = (fn, k)
        return fn
    return deco


def _load():
    import music_a, music_b, music_c, amb  # noqa


def names(kind):
    _load()
    return list(REG[kind])


def outputs(kind, name):
    return [name]


def render(kind, name, tmp):
    _load()
    dsp.C.sr = 48000
    dsp.seed(name)
    fn, k = REG[kind][name]
    x = fn(**k)
    os.makedirs(tmp, exist_ok=True)
    np.save(os.path.join(tmp, f'{kind}_{name}.npy'), x.astype(np.float32))
    print(f'{name}: {x.shape[1] / 48000:.3f}s  {dsp.lufs(x):.1f} LUFS  peak {dsp.todb(np.abs(x).max()):.1f}', flush=True)
