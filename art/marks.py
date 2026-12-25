"""Decals and paper scraps: bullet marks, ink, scorches, the stamp.  Blender -b --factory-startup -P art/marks.py"""
import bpy, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from texlib import *
OUT = os.path.join(HERE, '..', 'assets', 'tex', 'fx')
os.makedirs(OUT, exist_ok=True)
FONT = os.path.join(HERE, '..', 'assets', 'fonts', 'Inter.woff2')


def save(name, rgb_, a):
    h, w = a.shape
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = 'Non-Color'
    im.alpha_mode = 'CHANNEL_PACKED'
    c = np.dstack([np.broadcast_to(np.asarray(rgb_, F), (h, w, 3)), a.astype(F)])
    im.pixels.foreach_set(np.clip(c, 0, 1)[::-1].astype(F).ravel())
    im.update()
    im.filepath_raw = os.path.join(OUT, name + '.png')
    im.file_format = 'PNG'
    im.save()


def glowing(name, rgb_, a):
    """The same mark on black, for the part that emits."""
    save(name + '_e', np.asarray(rgb_, F) * a[..., None], np.ones_like(a))


def words(lines, w, h):
    """Rasterises text to an array. lines: [(string, size, x, y, bold)] in pixels, centred."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module='cycles')
    s = bpy.context.scene
    f = bpy.data.fonts.load(FONT)
    mt = bpy.data.materials.new('e')
    mt.use_nodes = True
    nt = mt.node_tree
    e = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
    for t, size, x, y, bold in lines:
        c = bpy.data.curves.new('t', 'FONT')
        c.body, c.size, c.font, c.align_x, c.align_y, c.offset = t, size, f, 'CENTER', 'CENTER', bold * size
        c.materials.append(mt)
        o = bpy.data.objects.new('t', c)
        o.location = (x - w / 2, h / 2 - y, 0)
        s.collection.objects.link(o)
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = max(w, h)
    cam.location.z = 10
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine = 'CYCLES'
    s.cycles.samples = 8
    s.render.resolution_x, s.render.resolution_y = w, h
    s.view_settings.view_transform = 'Raw'
    p = '/tmp/_rl_words.png'
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p)
    a = np.empty(w * h * 4, F)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1, :, 0].copy()


def pad(a, n):
    h, w = a.shape
    b = np.zeros((n, n), F)
    b[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = a
    return b


def disc(n):
    u, v = grid(n)
    return np.hypot(u - .5, v - .5) * 2, np.arctan2(v - .5, u - .5), u, v


def stamp(name, text, col):
    w, h, n = 1024, 460, 1024
    t = words([(text, 306 if len(text) < 8 else 236, w / 2, h / 2 - 6, .02)], w, h)
    y, x = np.mgrid[0:h, 0:w].astype(F)
    d = np.minimum(np.minimum(x - 20, w - 20 - x), np.minimum(y - 40, h - 40 - y))
    frame = ((d > 0) & (d < 22)) | ((d > 32) & (d < 38))
    m = pad(np.maximum(t, frame.astype(F)), n)
    m = blur(m, 1.2)
    ragged = spectral(n, 1.2, 3) * .06 + spectral(n, 2.2, 4) * .05
    m = step(m + ragged, .42, .56)
    worn = step(u01(spectral(n, 1.3, 5, lo=12)) * .6 + u01(spectral(n, 2.6, 6)) * .4, .30, .46)
    u, v = grid(n)
    press = .72 + .28 * u01(spectral(n, 3, 7))
    save(name, rgb_ := srgb(rgb(col)), m * (.25 + .75 * worn) * press)
    glowing(name, rgb_, m * (.25 + .75 * worn) * press)


R = rng(5)
if __name__ == '__main__':
    stamp('denied', 'DENIED', '#d4141f')
    stamp('approved', 'APPROVED', '#12813a')
    n = 256
    d, a, u, v = disc(n)
    rough = spectral(n, 1.8, 11)
    # A hole in plaster or steel: dark centre, pale broken lip.
    hole = 1 - step(d + rough * .03, .16, .24)
    lip = (1 - step(d + rough * .07, .34, .52)) * (1 - hole)
    save('hole', mix(np.ones((n, n, 3), F) * .62, np.zeros(3, F) + .02, hole), np.clip(hole + lip * .75, 0, 1))
    n = 512
    d, a, u, v = disc(n)
    for i in range(4):
        # Ink: a body, fingers and satellites.
        s = 20 + i * 9
        arms = sum(np.cos(a * k + R.random() * 6.3) * R.uniform(.03, .1) for k in (3, 5, 7, 11, 17))
        body = 1 - step(d + arms + spectral(n, 2, s) * .05, .34, .38)
        f1, _, idv = worley(u, v, 22, 22, s + 1)
        drops = (1 - step(f1, .18 + .2 * idv, .24 + .2 * idv)) * (idv > .55 + .4 * d) * (d < .95)
        rays = (1 - step(np.abs(np.sin(a * 9 + rough.mean())) * d * 3, .05, .12)) * (d < .8) * u01(spectral(n, 2, s + 2)) * .8
        save(f'ink_{i}', np.array([.02, .018, .024], F) if i < 2 else np.array([.34, .01, .02], F), np.clip(np.maximum(np.maximum(body, drops), rays) , 0, 1))
    soot = np.clip(1 - d, 0, 1) ** 1.2 * (.55 + .6 * u01(spectral(n, 2.4, 31))) * (.7 + .3 * np.abs(np.sin(a * 13 + spectral(n, 2, 32))))
    save('scorch', np.array([.012, .011, .010], F), np.clip(soot * 1.5, 0, 1) * step(1 - d, 0, .1))
    # Approval ring for arrivals.
    ring = np.exp(-((d - .82) / .02) ** 2) + np.exp(-((d - .70) / .008) ** 2) + (np.abs(np.sin(a * 24)) > .93) * ((d > .72) & (d < .8))
    save('ring', np.array([1, .1, .13], F), np.clip(ring, 0, 1))
    glowing('ring', np.array([1, .1, .13], F), np.clip(ring, 0, 1))
    # Scraps of forms, 4 x 4, for everything that bursts.
    n = 1024
    c = np.ones((n, n, 3), F)
    k = n // 4
    fib = u01(spectral(n, 1.4, 41))
    c *= np.array([.93, .91, .86], F) * (.93 + .1 * fib)[..., None]
    al = np.zeros((n, n), F)
    for cy in range(4):
        for cx in range(4):
            x0, y0 = cx * k, cy * k
            q = c[y0:y0 + k, x0:x0 + k]
            y = 26
            if R.random() < .5:
                q[14:22, 20:R.integers(90, 200)] = (.75, .06, .09)
            while y < k - 20:
                x = 20
                hh = int(R.choice([4, 4, 5, 8]))
                while x < k - 30:
                    L = int(R.integers(8, 42))
                    if R.random() < .82:
                        q[y:y + hh, x:min(x + L, k - 20)] = (.16, .16, .18)
                    x += L + 6
                y += int(R.choice([12, 14, 20]))
            if R.random() < .35:
                q[k // 2:k // 2 + 40, 40:200] = q[k // 2:k // 2 + 40, 40:200] * .25 + np.array([.6, .02, .05]) * .75
            if R.random() < .3:
                q[:, k // 3:k // 3 + 2] = (.5, .55, .6)
            yy, xx = np.mgrid[0:k, 0:k].astype(F) / k
            e = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
            tear = np.abs(np.interp(xx, np.linspace(0, 1, 24), R.random(24))) * .12 + np.interp(yy, np.linspace(0, 1, 24), R.random(24)) * .1
            al[y0:y0 + k, x0:x0 + k] = (e > .02 + tear * (R.random() * .9)).astype(F)
    save('scraps', c, al)
    print('marks done')
