"""Measures every finished file, because nobody can listen to four hundred of them twice.

  analyse.py [sfx|voice|music|amb ...] [--names a,b] [--bad]

One line per file: length, peak, RMS, loudness (loudest 200 ms for effects and voice,
integrated BS.1770 for music and ambience), crest factor, spectral centroid, silence
before the first sound, and for loops the step across the seam against the steps the
signal takes anyway (1.0 = as large as its 99.9th percentile; under about 1 cannot be
heard as a click). '!' marks what breaks a rule; --bad prints only those.

Wav files are read directly. Ogg files need Blender's decoder, so for those run
  Blender -b --factory-startup -P art/audio/analyse.py -- music amb
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dsp  # noqa
from dsp import *  # noqa

AUDIO = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'audio')
NOT_LOOPED = {'epilogue'}


def load(path):
    if path.endswith('.wav'):
        return read_wav(path)
    import aud
    s = aud.Sound(path)
    return np.asarray(s.data(), float).T, int(s.specs[0])


def measure(path, kind):
    x, sr = load(path)
    C.sr = sr
    name = os.path.basename(path).rsplit('.', 1)[0]
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(0)
    pk = m.max()
    long_ = kind in ('music', 'amb')
    loop = (long_ and name not in NOT_LOOPED) or name.endswith('_loop')
    l = lufs(x) if long_ else loud(x)
    rms = np.sqrt(np.mean(x ** 2))
    mono = x if x.ndim == 1 else x.mean(0)
    X = np.abs(np.fft.rfft(mono[:sr * 30])) ** 2
    f = np.fft.rfftfreq(len(mono[:sr * 30]), 1 / sr)
    cent = (X * f).sum() / X.sum()
    start = np.argmax(m > pk * db(-40)) / sr * 1000
    d = np.abs(np.diff(x, axis=-1))
    if x.ndim > 1:
        d = d.max(0)
    ends = np.abs(x[..., 0] - x[..., -1]).max()
    seam = ends / (np.quantile(d, .999) + 1e-9) if loop else 0
    clip = int(np.sum(m >= 0.999))
    dc = float(np.abs(x.mean(-1)).max())
    bad = []
    if todb(pk) > (-0.3 if long_ else -2.9):
        bad.append('peak')
    if clip:
        bad.append('clipped')
    if dc > 0.002:
        bad.append('dc')
    if loop and seam > 1.5:
        bad.append('seam')
    if not loop and max(m[0], m[-1]) > 0.004:
        bad.append('ends')
    if not loop and not long_ and start > (40 if kind == 'voice' else 12) and not SLOW(name):
        bad.append('late')
    return (name, len(m) / sr, todb(pk), todb(rms), l, todb(pk) - todb(rms), cent, start, seam if loop else None, ' '.join('!' + b for b in bad))


def SLOW(name):
    """Sounds that are meant to swell in."""
    return any(k in name for k in ('charge', 'swing', 'whoosh', 'dash', 'recover', 'water_drain', 'lift', 'spawn', 'low_health', 'thunder', 'alert'))


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    only_bad = '--bad' in a
    names = None
    if '--names' in a:
        i = a.index('--names')
        names = a[i + 1].split(',')
        del a[i:i + 2]
    kinds = [k for k in a if k in ('sfx', 'voice', 'music', 'amb')] or ['sfx', 'voice']
    n = nb = 0
    for k in kinds:
        d = os.path.join(AUDIO, k)
        print(f'-- {k}: name, s, peak, rms, loudness, crest, centroid Hz, start ms, seam')
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(('.wav', '.ogg')) or names and not any(fn.startswith(q) for q in names):
                continue
            r = measure(os.path.join(d, fn), k)
            n += 1
            nb += bool(r[-1])
            if r[-1] or not only_bad:
                print(f'{r[0]:24s} {r[1]:7.2f} {r[2]:6.1f} {r[3]:6.1f} {r[4]:6.1f} {r[5]:5.1f} {r[6]:6.0f} {r[7]:5.0f} ' + (f'{r[8]:5.2f} ' if r[8] is not None else '    - ') + r[9])
    print(f'{n} files, {nb} flagged')


if __name__ == '__main__':
    main()
