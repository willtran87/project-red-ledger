"""Runs inside Blender: float arrays to Ogg Vorbis, then checks what came out.
encode.py -- TMP AUDIODIR kind/name ..."""
import os
import sys

import aud
import numpy as np

tmp, out, *names = sys.argv[sys.argv.index('--') + 1:]
for q in names:
    kind, name = q.split('/')
    x = np.load(os.path.join(tmp, f'{kind}_{name}.npy')).T.astype(np.float32)
    d = os.path.join(out, kind)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name + '.ogg')
    aud.Sound.buffer(np.ascontiguousarray(x), 48000).write(p, 48000, 2, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 192000 if kind == 'music' else 128000)
    y = aud.Sound.file(p).data()
    ok = len(y) == len(x)
    e = float(np.sqrt(np.mean((y[:len(x)] - x[:len(y)]) ** 2)) / (np.sqrt(np.mean(x ** 2)) + 1e-9))
    with open(os.path.join(tmp, 'encode.log'), 'a') as f:
        f.write(f'{q} {"ok" if ok else "LENGTH"} {len(y)}/{len(x)} err {e:.3f} peak {np.abs(y).max():.3f} {os.path.getsize(p) / 1e6:.2f}MB {os.path.getsize(p) * 8 / (len(x) / 48000) / 1000:.0f}kbps\n')
