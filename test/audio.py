"""Measures the sound: clicks where loops join, how even the voices are, and whether they can be made out.

  Blender -b --factory-startup -P test/audio.py
"""
import aud, glob, os, json
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')
db = lambda v: 20 * np.log10(max(float(v), 1e-9))


def read(f):
    s = aud.Sound(f)
    d = s.data()
    return d.astype(np.float64), int(s.specs[0])


def band(x, sr, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))


def windows(x, n):
    k = len(x) // n
    return np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1))


print('LOOPS: the jump where the end meets the start, against the biggest ordinary step')
bad = 0
for f in sorted(glob.glob(A + '/sfx/*_loop.wav') + glob.glob(A + '/amb/*.ogg') + glob.glob(A + '/music/*.ogg')):
    d, sr = read(f)
    # High-pass by second difference: a click is a corner.
    step = np.abs(np.diff(d, axis=0)).max(1)
    jump = np.abs(d[0] - d[-1]).max()
    k = jump / max(np.percentile(step, 99.9), 1e-6)
    n = int(sr * .02)
    ends = db(np.sqrt((d[:n] ** 2).mean())) - db(np.sqrt((d[-n:] ** 2).mean()))
    flag = '  CLICK' if k > 1.5 and jump > .01 else ''
    bad += bool(flag)
    if flag:
        print('  %-28s jump %.3f  %.1f times ordinary  ends differ %.1f dB%s' % (os.path.basename(f), jump, k, ends, flag))
print('  %d wrong' % bad)

print('VOICES')
lines = json.load(open(os.path.join(A, '..', '..', 'src', 'story', 'lines.json')))
who, lev = {}, {}
for f in sorted(glob.glob(A + '/voice/*.wav')):
    d, sr = read(f)
    x = band(d.mean(1), sr, 300, 3400)
    w = windows(x, int(sr * .05))
    talk = w[w > w.max() * .12]
    i = os.path.basename(f)[:-4]
    lev[i] = db(np.sqrt((talk ** 2).mean()))
    who.setdefault(lines.get(i, {}).get('who', '?'), []).append(i)
for p, ids in who.items():
    v = np.array([lev[i] for i in ids])
    m = np.median(v)
    print('  %-8s %d lines  middle %.1f dB  quietest %.1f  loudest %.1f   off by over 3 dB: %s' % (p, len(ids), m, v.min(), v.max(), [i for i in ids if abs(lev[i] - m) > 3]))

print('VOICES OVER MUSIC, 300 to 3400 Hz, music turned down 7 dB under speech as in the game')
gain = 20 * np.log10(.75 * .8) - 7
for f in sorted(glob.glob(A + '/music/*.ogg')):
    d, sr = read(f)
    w = windows(band(d.mean(1), sr, 300, 3400), sr)
    loud = db(np.percentile(w, 95)) + gain
    worst = {p: min(lev[i] for i in ids) - loud for p, ids in who.items()}
    print('  %-20s loudest second %.1f dB   voices above it by at least %s%s' % (os.path.basename(f), loud, {p: round(float(v), 1) for p, v in worst.items()}, '   MASKED' if min(worst.values()) < 6 else ''))
print('EFFECTS OVER VOICES: the loudest quarter second of common fight sounds, in the same band')
for n in ['staple_fire', 'riveter_fire', 'repeater_fire', 'launcher_fire', 'copier_fire', 'explosion', 'officer_fire', 'beam_loop', 'director_attack', 'uninsurable_attack']:
    for f in sorted(glob.glob(A + '/sfx/%s*.wav' % n))[:1]:
        d, sr = read(f)
        w = windows(np.pad(band(d.mean(1), sr, 300, 3400), (0, sr // 4)), sr // 4)
        print('  %-22s %.1f dB' % (n, db(w.max())))
