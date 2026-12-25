"""Builds the game's sound in parallel processes.

  build.py list                 what there is and how big it is
  build.py sfx [name ...]       effects (all, or those starting with a name)
  build.py voice [id ...]
  build.py music [id ...]       renders stems, mixes, encodes
  build.py amb [id ...]
  build.py all

Run it with the Python inside Blender (it has numpy):
  /Applications/Blender.app/Contents/Resources/*/python/bin/python3* art/audio/build.py sfx
Ogg files need Blender itself for its encoder; this script calls it.
--jobs N limits the number of processes (default 2), --shard i/n does a part, so
that no single command has to run for more than about a minute.
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault('OMP_NUM_THREADS', '1')
os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')

BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
ROOT = os.path.dirname(os.path.dirname(HERE))
AUDIO = os.path.join(ROOT, 'assets', 'audio')
TMP = os.environ.get('RL_AUDIO_TMP', os.path.join(os.environ.get('TMPDIR', '/tmp'), 'red_ledger_audio'))


def do_sfx(job):
    import sfx
    sfx.load()
    sfx.render(*job)
    return job[2]


def do_voice(i):
    import voice
    voice.render(i)
    return i


def do_track(job):
    kind, name = job
    import dsp
    dsp.C.sr = 48000
    import tracks
    t = time.time()
    tracks.render(kind, name, TMP)
    return f'{name} {time.time() - t:.0f}s'


def encode(names):
    if names:
        subprocess.run([BLENDER, '-b', '--factory-startup', '-P', os.path.join(HERE, 'encode.py'), '--', TMP, AUDIO] + names,
                       check=True, stdout=subprocess.DEVNULL)


def main():
    a = sys.argv[1:]
    jobs, shard = 2, (0, 1)
    if '--jobs' in a:
        i = a.index('--jobs')
        jobs = int(a[i + 1])
        del a[i:i + 2]
    if '--shard' in a:
        i = a.index('--shard')
        p, q = a[i + 1].split('/')
        shard = (int(p), int(q))
        del a[i:i + 2]
    what = a[0] if a else 'list'
    pats = a[1:]

    def pick(xs, key=lambda x: x):
        xs = [x for x in xs if not pats or any(key(x).startswith(p) for p in pats)]
        return xs[shard[0]::shard[1]]
    t = time.time()
    with ProcessPoolExecutor(jobs) as ex:
        if what in ('sfx', 'all'):
            import sfx
            sfx.load()
            n = list(ex.map(do_sfx, pick(sfx.files(), lambda x: x[2]), chunksize=3))
            print(len(n), 'effects', f'{time.time() - t:.0f}s')
        if what in ('voice', 'all'):
            import voice
            n = list(ex.map(do_voice, pick(voice.ids())))
            print(len(n), 'lines', f'{time.time() - t:.0f}s')
        for kind in ('music', 'amb'):
            if what in (kind, 'all'):
                import tracks
                names = pick(tracks.names(kind))
                for r in ex.map(do_track, [(kind, n) for n in names]):
                    print(r, flush=True)
                encode([f'{kind}/{o}' for n in names for o in tracks.outputs(kind, n)])
                print(kind, f'{time.time() - t:.0f}s')
    if what == 'list':
        tot = 0
        for d in ('sfx', 'voice', 'music', 'amb'):
            p = os.path.join(AUDIO, d)
            fs = [f for f in sorted(os.listdir(p)) if f.endswith(('.wav', '.ogg'))] if os.path.isdir(p) else []
            s = sum(os.path.getsize(os.path.join(p, f)) for f in fs)
            tot += s
            print(f'{d:6s} {len(fs):4d} files {s / 1e6:7.1f} MB')
        print(f'total {tot / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
