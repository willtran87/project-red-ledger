"""Building blocks for tileable PBR surfaces. Used by textures.py. Needs only numpy."""
import numpy as np

F = np.float32


def rng(seed):
    return np.random.default_rng(seed)


def spectral(n, beta, seed, ax=1.0, ay=1.0, lo=0):
    """Periodic gaussian noise with a 1/f^beta spectrum. Small ay stretches it along v, small ax along u."""
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n, indexing='ij')
    f = np.sqrt((fx * ay) ** 2 + (fy * ax) ** 2)
    f[0, 0] = 1
    f = np.maximum(f, .15)
    amp = f ** (-beta / 2)
    amp[0, 0] = 0
    if lo:
        amp *= 1 - np.exp(-(f / lo) ** 4)
    r = rng(seed)
    ph = np.exp(2j * np.pi * r.random(f.shape)) * (r.normal(size=f.shape) ** 2 + .2)
    a = np.fft.irfft2(amp * ph, s=(n, n)).astype(F)
    a -= a.mean()
    return a / (a.std() + 1e-9)


def u01(a, k=2.2):
    return np.clip(a / (2 * k) + .5, 0, 1)


def blur(a, s):
    n = a.shape[0]
    fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.rfftfreq(n), indexing='ij')
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy)), s=a.shape).astype(F)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def grid(n):
    v = (np.arange(n, dtype=F) + .5) / n
    return np.meshgrid(v, v)


def sample(a, u, v):
    n = a.shape[0]
    x = u * n - .5
    y = v * n - .5
    x0 = np.floor(x).astype(int)
    y0 = np.floor(y).astype(int)
    fx = (x - x0).astype(F)
    fy = (y - y0).astype(F)
    x1 = (x0 + 1) % n
    y1 = (y0 + 1) % n
    x0 %= n
    y0 %= n
    if a.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy


def worley(u, v, kx, ky, seed, jitter=.9):
    r = rng(seed)
    jx = r.random((ky, kx))
    jy = r.random((ky, kx))
    ids = r.random((ky, kx)).astype(F)
    x = u * kx
    y = v * ky
    cx = np.floor(x).astype(int)
    cy = np.floor(y).astype(int)
    f1 = np.full(u.shape, 9, F)
    f2 = f1.copy()
    idv = np.zeros(u.shape, F)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            gx = cx + dx
            gy = cy + dy
            mx = gx % kx
            my = gy % ky
            px = gx + .5 + (jx[my, mx] - .5) * jitter
            py = gy + .5 + (jy[my, mx] - .5) * jitter
            d = np.hypot(px - x, py - y).astype(F)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            f1 = np.where(near, d, f1)
            idv = np.where(near, ids[my, mx], idv)
    return f1, f2, idv


def rgb(h):
    """Hex sRGB to linear."""
    h = h.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(F)


def ramp(t, stops):
    xs = [s[0] for s in stops]
    cs = np.array([rgb(s[1]) if isinstance(s[1], str) else s[1] for s in stops], F)
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1).astype(F)


def mix(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


def tint(c, m):
    """Multiply a colour (3,) or image by a scalar field."""
    return (c if np.ndim(c) == 3 else np.asarray(c, F)[None, None, :]) * np.asarray(m, F)[..., None]


def cracks(n, k, seed, width=.02, cover=.5):
    u, v = grid(n)
    w1 = spectral(n, 2.6, seed) * .035
    w2 = spectral(n, 2.6, seed + 1) * .035
    f1, f2, _ = worley(u + w1, v + w2, k, k, seed + 2)
    e = f2 - f1
    return (1 - step(e, width * .25, width)) * step(u01(spectral(n, 3.2, seed + 3)), 1 - cover, 1 - cover + .15)


def scratches(n, count, seed, length=.18, angle=None, jitter=.16):
    a = np.zeros((n, n), F)
    r = rng(seed)
    for _ in range(count):
        x, y = r.random(2) * n
        t = r.random() * np.pi if angle is None else angle + r.normal() * jitter
        L = length * n * (.3 + r.random())
        m = max(int(L * 1.5), 2)
        s = np.linspace(0, L, m)
        bend = r.normal() * .0006 * 1024 / n
        xs = x + np.cos(t) * s - np.sin(t) * bend * s * s
        ys = y + np.sin(t) * s + np.cos(t) * bend * s * s
        val = r.random() * .8 + .2
        fade = np.sin(np.linspace(0, np.pi, m)) ** .5 * val
        np.maximum.at(a, (ys.astype(int) % n, xs.astype(int) % n), fade.astype(F))
    return np.clip(blur(a, .7) * 1.8, 0, 1)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)


def normal(h, metres_per_tile, depth_m):
    """Height 0..1 to a tangent-space normal (OpenGL, +Y up in v) for a surface depth_m deep."""
    n = h.shape[0]
    px = metres_per_tile / n
    k = depth_m / (2 * px)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    z = 1 / np.sqrt(1 + dx * dx + dy * dy)
    return -dx * z, dy * z, z


def cavity(h, n, strength=1.0):
    """Cheap multi-scale ambient occlusion from a height field."""
    o = np.zeros_like(h)
    for s, w in ((n / 340, .5), (n / 110, .35), (n / 36, .25)):
        o += np.clip(blur(h, s) - h, 0, 1) * w
    return np.clip(1 - o * 5 * strength, 0, 1)
