"""Registry and runner for effects.

@snd('name', count, loud=..)  marks a recipe. It is called once per variant with
the variant number and returns a signal; finish() does the rest.
"""
import os
import sys
import time

import numpy as np

import dsp

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'audio', 'sfx')
REG = {}


def snd(name, n=1, loud=-16.0, loop=False, peak=-3.0, squash=8.0, fade=0.02, numbered=None):
    def deco(fn):
        REG[name] = dict(fn=fn, n=n, loud=loud, loop=loop, peak=peak, squash=squash, fade=fade,
                         numbered=(n > 1) if numbered is None else numbered)
        return fn
    return deco


def files():
    out = []
    for k, r in REG.items():
        for i in range(r['n']):
            out.append((k, i, f'{k}_{i}' if r['numbered'] else k))
    return out


def render(name, i, fname):
    r = REG[name]
    dsp.C.sr = 44100
    dsp.seed(fname)
    x = r['fn'](i)
    x = dsp.finish(x, r['loud'], r['peak'], r['fade'], circ=r['loop'], squash=r['squash'])
    os.makedirs(OUT, exist_ok=True)
    dsp.write_wav(os.path.join(OUT, fname + '.wav'), x, r['loop'])
    return x


def load():
    import sfx_weapons, sfx_player, sfx_enemies, sfx_world  # noqa


if __name__ == '__main__':
    sys.modules['sfx'] = sys.modules['__main__']
    load()
