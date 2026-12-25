"""The player's work gloves, for art/weapons.py.

Takes the right hand of the CC0 MakeHuman body (art/anatomy), rigs the fingers in numpy, closes them
round whatever they hold, and tailors a glove, cuff and sleeve on top. The left hand is the mirror image.

Hand frame (right hand, palm down): origin in the middle of the palm's skin, +y along the fingers,
+z out of the back of the hand, +x towards the little finger, thumb on -x. Metres.

    grip = capsule_box(...)                       # signed distance to the thing being held, in the hand frame or the model's
    h = Glove(at, axes)                           # where the hand is
    h.close(sdf, ...)                             # wrap the fingers
    h.build(m, sleeve=(x, y, z))                  # add it to the current part
"""
import os, math
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 1.13         # a big hand in a thick glove
_rest = None


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def turn(p, o, ax, ang):
    """Rotates points p about the axis ax through o, each by its own angle (radians)."""
    q = p - o
    c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
    return o + q * c + np.cross(ax, q) * s + ax * (q @ ax)[:, None] * (1 - c)


def normals(P, T):
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n = np.zeros_like(P)
    for k in range(3):
        np.add.at(n, T[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


class Rest:
    """The hand at rest: mesh, joints, and which finger each vertex belongs to."""

    def __init__(self):
        v, vt, faces, g, joint = [], [], [], None, {}
        for l in open(os.path.join(HERE, 'anatomy', 'base.obj')):
            p = l.split()
            if not p:
                continue
            if p[0] == 'v':
                v.append([float(q) for q in p[1:4]])
            elif p[0] == 'vt':
                vt.append([float(p[1]), float(p[2])])
            elif p[0] == 'g':
                g = p[1]
            elif p[0] == 'f':
                f = [tuple(int(a) - 1 for a in q.split('/')[:2]) for q in p[1:]]
                if g == 'body':
                    faces.append(f)
                elif g.startswith('joint-r-'):
                    joint.setdefault(g[8:], set()).update(a for a, _ in f)
        v, vt = np.array(v), np.array(vt)
        J = {k: v[sorted(s)].mean(0) for k, s in joint.items()}
        wrist = J['hand']
        arm = unit(wrist - J['elbow'])
        s = (v - wrist) @ arm
        near = np.linalg.norm(v - wrist - s[:, None] * arm, axis=1) < 1.4
        ok = near & (s > -.30) & (v[:, 0] < 0)
        faces = [f for f in faces if all(ok[a] for a, _ in f)]
        # Into the hand frame.
        knuckles = [J[f'finger-{i}-1'] for i in (2, 3, 4, 5)]
        y = unit(np.mean(knuckles, 0) - wrist)
        x = knuckles[3] - knuckles[0]
        x = unit(x - y * (x @ y))
        z = np.cross(x, y)
        R = np.stack([x, y, z])
        o = wrist * .42 + np.mean(knuckles, 0) * .58
        k = .1 * SIZE
        conv = lambda p: (np.asarray(p) - o) @ R.T * k
        used = sorted({a for f in faces for a, _ in f})
        at = {a: i for i, a in enumerate(used)}
        self.P = conv(v[used])
        self.J = np.array([[conv(J[f'finger-{i}-{j}']) for j in (1, 2, 3, 4)] for i in (1, 2, 3, 4, 5)])
        self.wrist = conv(wrist)
        self.arm = unit(R @ -arm)       # from the wrist towards the elbow
        T, U = [], []
        for f in faces:
            for a, b, c in ((0, 1, 2), (0, 2, 3))[:len(f) - 2]:
                T.append([at[f[q][0]] for q in (a, b, c)])
                U.append([vt[f[q][1]] * 1.78 * SIZE for q in (a, b, c)])
        self.T, self.U = np.array(T), np.array(U)
        self._skin()

    def _skin(self):
        P, T, J = self.P, self.T, self.J
        n = len(P)
        E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
        self.E = E

        def lap(A, k, amount=.5):
            for _ in range(k):
                S, c = np.zeros_like(A), np.zeros(n)
                for a, b in ((0, 1), (1, 0)):
                    np.add.at(S, E[:, a], A[E[:, b]])
                    np.add.at(c, E[:, a], 1)
                A = A * (1 - amount) + amount * S / c[:, None]
            return A
        self.lap = lap
        # Move the palm's skin to z = 0 at the origin.
        c = (np.abs(P[:, 0]) < .012) & (np.abs(P[:, 1]) < .012) & (P[:, 2] < 0)
        dz = P[c, 2].mean()
        for A in (P, self.wrist):
            A[..., 2] -= dz
        J[..., 2] -= dz
        # Finger axes: along, dorsal, and the hinge (positive bends towards the palm).
        self.hinge, self.dorsal = np.zeros((5, 3)), np.zeros((5, 3))
        for f in range(5):
            d = unit(J[f, 3] - J[f, 0])
            if f == 0:
                t = P[np.linalg.norm(P - J[0, 3], axis=1) < .016]
                a = unit(J[0, 3] - J[0, 2])
                q = t - t.mean(0)
                q = q - (q @ a)[:, None] * a
                w, e = np.linalg.eigh(q.T @ q)
                up = e[:, 1]                    # thin way through the thumb (the first is its length)
                if up @ np.array([-.6, -.2, 1.]) < 0:
                    up = -up
                d = a
            else:
                up = np.array([0, 0, 1.])
            up = unit(up - d * (up @ d))
            self.dorsal[f] = up
            self.hinge[f] = np.cross(up, d)     # turns up towards along, and along towards the palm
        # Which finger: nearest bone, counting the bone inside the palm.
        D = np.full((n, 5), 9.)
        for f in range(5):
            pts = [self.wrist * .75 + J[f, 0] * .25 if f else J[f, 0]] + list(J[f])
            pts[-1] = J[f, 3] + unit(J[f, 3] - J[f, 2]) * .01
            for a, b in zip(pts, pts[1:]):
                L = b - a
                if L @ L < 1e-10:
                    continue
                t = np.clip((P - a) @ L / (L @ L), 0, 1)
                D[:, f] = np.minimum(D[:, f], np.linalg.norm(P - a - t[:, None] * L, axis=1))
        D[:, 0] *= 1.08
        M = np.eye(5)[D.argmin(1)]
        self.M = lap(M, 5)
        self.N = normals(P, T)


def rest():
    global _rest
    if _rest is None:
        _rest = Rest()
    return _rest


# ---- posing
def deform(p, M, pose):
    """pose: 5 rows (thumb first) of base bend, middle bend, tip bend, spread, twist, in degrees, on top of the rest pose."""
    r = rest()
    out = p * (1 - M.sum(1, keepdims=True))
    for f in range(5):
        if M[:, f].max() < 1e-4:
            continue
        b1, b2, b3, sp, tw = np.radians(pose[f])
        J, h, up = r.J[f], r.hinge[f], r.dorsal[f]
        q = p
        band = (.016, .008, .0065) if f else (.017, .010, .008)
        w = []
        for k in range(3):
            a = unit(J[k + 1] - J[k])
            if k:
                a = unit(a + unit(J[k] - J[k - 1]))
            t = (p - J[k]) @ a
            w.append(smooth((t + band[k]) / (2 * band[k])))
        q = turn(q, J[2], h, b3 * w[2])
        q = turn(q, J[1], h, b2 * w[1])
        if tw:
            q = turn(q, J[0], unit(J[1] - J[0]), tw * w[0])
        q = turn(q, J[0], up, sp * w[0])
        q = turn(q, J[0], h, b1 * w[0])
        out = out + q * M[:, f:f + 1]
    return out


# ---- cloth cutting
def refine(a, T, U):
    """Splits every triangle in four. a: dict of per-vertex arrays with P and N; curved between normals."""
    key, new = {}, {k: [] for k in a}
    n = len(a['P'])
    T2, U2 = [], []

    def mid(i, j):
        q = (min(i, j), max(i, j))
        if q not in key:
            key[q] = n + len(key)
            for k, A in a.items():
                m = (A[i] + A[j]) / 2
                if k == 'P':
                    d = A[j] - A[i]
                    na, nb = a['N'][i], a['N'][j]
                    m = m + (nb * (d @ nb) - na * (d @ na)) / 8
                elif k == 'N':
                    m = unit(m)
                new[k].append(m)
        return key[q]
    for t, u in zip(T, U):
        m = [mid(t[k], t[(k + 1) % 3]) for k in range(3)]
        um = [(u[k] + u[(k + 1) % 3]) / 2 for k in range(3)]
        for k in range(3):
            T2.append([t[k], m[k], m[k - 1]])
            U2.append([u[k], um[k], um[k - 1]])
        T2.append(m)
        U2.append(um)
    return {k: np.concatenate([A, np.array(new[k])]) for k, A in a.items()}, np.array(T2), np.array(U2)


def cut(a, T, U, g):
    """Keeps the part of a mesh where g > 0, cutting cleanly through triangles. g is one value per vertex."""
    a = dict(a, g=g)
    key, new = {}, {k: [] for k in a}
    n = len(g)
    T2, U2 = [], []

    def split(i, j):
        q = (min(i, j), max(i, j))
        t = g[i] / (g[i] - g[j])
        if q not in key:
            key[q] = n + len(key)
            for k, A in a.items():
                new[k].append(A[i] * (1 - t) + A[j] * t)
        return key[q], t
    for t, u in zip(T, U):
        out, uo = [], []
        for k in range(3):
            i, j = t[k], t[(k + 1) % 3]
            if g[i] > 0:
                out.append(i)
                uo.append(u[k])
            if (g[i] > 0) != (g[j] > 0):
                q, s = split(i, j)
                out.append(q)
                uo.append(u[k] * (1 - s) + u[(k + 1) % 3] * s)
        for k in range(1, len(out) - 1):
            T2.append([out[0], out[k], out[k + 1]])
            U2.append([uo[0], uo[k], uo[k + 1]])
    if not T2:
        return None
    a = {k: np.concatenate([A, np.array(new[k]).reshape(-1, *A.shape[1:])]) for k, A in a.items()}
    T2 = np.array(T2)
    used, inv = np.unique(T2, return_inverse=True)
    return {k: A[used] for k, A in a.items()}, inv.reshape(-1, 3), np.array(U2)


def thin(P, M, T, U, ratio):
    """Fewer triangles for the plain parts, keeping the weights."""
    me = bpy.data.meshes.new('thin')
    me.from_pydata([tuple(p) for p in P], [], [tuple(map(int, t)) for t in T])
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.asarray(U, np.float32).ravel())
    o = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('d', 'DECIMATE')
    d.ratio = ratio
    q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    P2 = np.array([tuple(v.co) for v in q.vertices])
    fs = [tuple(p.vertices) for p in q.polygons]
    us = [[np.array(q.uv_layers.active.data[l].uv) for l in p.loop_indices] for p in q.polygons]
    M2 = np.zeros((len(P2), M.shape[1]))
    for i, p in enumerate(P2):
        e = np.linalg.norm(P - p, axis=1)
        k = np.argsort(e)[:4]
        w = 1 / (e[k] + 1e-5)
        M2[i] = (M[k] * w[:, None]).sum(0) / w.sum()
    bpy.data.objects.remove(o)
    return P2, M2, fs, us


def rim(T):
    """Boundary edges, in triangle order."""
    e = {}
    for t in T:
        for k in range(3):
            e[(t[k], t[(k + 1) % 3])] = 1
    return [q for q in e if (q[1], q[0]) not in e]


def loops(edges):
    nxt = {}
    for a, b in edges:
        nxt.setdefault(a, []).append(b)
    out = []
    while nxt:
        s = next(iter(nxt))
        c = [s]
        while c[-1] in nxt:
            q = nxt[c[-1]].pop()
            if not nxt[c[-1]]:
                del nxt[c[-1]]
            if q == s:
                break
            c.append(q)
        out.append(c)
    return out


def softmin(*g, k=.004):
    g = np.stack(g)
    m = g.min(0)
    return m - k * np.log(np.exp(-(g - m) / k).sum(0))


# ---- signed distances to things worth holding (model or hand space, points n x 3)
def sd_box(half, r=0.0, at=(0, 0, 0), R=np.eye(3)):
    half, at = np.array(half, float) - r, np.array(at, float)
    R = np.array(R, float)

    def f(p):
        q = np.abs((p - at) @ R) - half
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def sd_rod(a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    L = b - a

    def f(p):
        t = np.clip((p - a) @ L / (L @ L), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * L, axis=1) - r
    return f


def sd_any(*fs):
    return lambda p: np.min([f(p) for f in fs], 0)


def sd_skin(P, T):
    """Distance to a posed glove, good enough near its surface."""
    N = normals(P, T)
    P2 = (P * P).sum(1)

    def f(p):
        out = np.empty(len(p))
        for a in range(0, len(p), 512):
            q = p[a:a + 512]
            D = (q * q).sum(1)[:, None] + P2 - 2 * q @ P.T
            i = D.argmin(1)
            v = q - P[i]
            dot = (v * N[i]).sum(1)
            far = np.sqrt(np.maximum(D[np.arange(len(q)), i], 0))
            out[a:a + 512] = np.where(far < .006, dot, np.where(far < .016, np.sign(dot) * far, far))
        return out
    return f


# ---- the glove
_glove = None


def _pattern():
    """The glove's pieces, cut out of the hand at rest: [(material, vertices {P, M}, faces, uvs)]."""
    global _glove
    if _glove:
        return _glove
    r = rest()
    P = r.P.copy()
    for _ in range(4):                          # a glove has no fingernails
        P = r.lap(P, 1, .5)
        P = r.lap(P, 1, -.52)
    N = normals(P, r.T)
    M = r.M
    J = r.J
    lab = M.argmax(1)
    along = np.zeros((len(P), 3))               # distance past each finger joint
    for f in range(5):
        for k in range(3):
            along[lab == f, k] = ((P - J[f, k]) @ unit(J[f, k + 1] - J[f, k]))[lab == f]
    L = np.linalg.norm(np.diff(J, axis=1), axis=2)[lab]
    thumb = M[:, 0] > .5
    # Padding: thick fingers, thinner in the palm where it creases, a fuller tip.
    pad = np.where(thumb, .0024, .0023 + .0006 * smooth(along[:, 2] / .012))
    pad = r.lap(np.where(~thumb & (along[:, 0] < 0), .0016, pad)[:, None], 3)[:, 0]
    # Creases where the fingers bend.
    for k in (1, 2):
        pad -= .0007 * np.exp(-(along[:, k] / .0035) ** 2) * (along[:, 0] > .01)
    P = P + N * pad[:, None]
    N = normals(P, r.T)
    back = np.einsum('ij,ij->i', N, unit(M @ r.dorsal))
    back = r.lap(back[:, None], 3)[:, 0]
    a = {'P': P, 'N': N, 'M': M, 'back': back, 'along': along, 'L': L, 'lab': lab.astype(float)}
    T, U = r.T, r.U
    out = []
    y, x = P[:, 1], P[:, 0]
    # White back, from the cuff to just past the knuckles and the root of the thumb.
    end = np.where(thumb, .004 - along[:, 1], .010 - along[:, 0])
    end = r.lap(end[:, None], 2)[:, 0]
    white = softmin((back + .22) * .016, end, k=.0022)
    # The strip of padding over the knuckles.
    knuck = np.where(thumb, -.02, .0088 - np.abs(along[:, 0] - .0005))
    knuck = r.lap(knuck[:, None], 1)[:, 0]
    knuck = softmin(knuck, (back - .30) * .022, k=.0018)

    def panel(mat, g, lo, hi, w=.004, split=0, uv=1.0, also=(), slim=0):
        # also: more fields to cut by, one after the other, so that thin shapes stay clean.
        b, t, u = dict(a), T, U
        for i, h in enumerate(also):
            b[f'c{i}'] = h
        q = cut(b, t, u, g)
        for i in range(len(also)):
            if q is None:
                return None
            q = cut(q[0], q[1], q[2], q[0][f'c{i}'])
            if q is None:
                return None
        b, t, u = q
        if also:
            b['g'] = np.min([b['g']] + [b[f'c{i}'] for i in range(len(also))], 0)
        for _ in range(split):
            b, t, u = refine(b, t, u)
        h = lo + (hi - lo) * np.sqrt(smooth(np.clip(b['g'] / w, 0, 1)))
        n = len(b['P'])
        top = b['P'] + b['N'] * h[:, None]
        low = b['P'] - b['N'] * .0008
        fs = [tuple(q) for q in t]
        us = list(u * uv)
        for i, j in rim(t):
            fs.append((j, i, i + n, j + n))
            us.append([(0, 0), (.003, 0), (.003, .002), (0, .002)])
        P3, M3 = np.concatenate([top, low]), np.concatenate([b['M'], b['M']])
        if slim:
            fs = [t for f in fs for t in (f[:3], (f[0], *f[2:]))[:len(f) - 2]]
            us = [t for f in us for t in (list(f[:3]), [f[0], *f[2:]])[:len(f) - 2]]
            P3, M3, fs, us = thin(P3, M3, np.array(fs), np.array([[tuple(c) for c in u] for u in us]), slim)
        out.append((mat, P3, M3, fs, us))
        return b, t, u, h

    # Charcoal leather everywhere the white is not.
    q = cut(a, T, U, .0012 - white)
    out.append(('cloth_grey', *thin(q[0]['P'], q[0]['M'], q[1], q[2] * 4.5, .52)))
    w = panel('cloth_white', white, .0011, .0017, uv=5)
    panel('rubber', knuck, .0030, .0062, w=.007, split=1, uv=.8, slim=.45)
    # The red line: up the outside of the hand from the cuff, then across under the knuckles.
    corner = .0085
    ax = -.0275
    ay = .0215 - .12 * x
    d = np.where((x < ax + corner) & (y > ay - corner), corner - np.hypot(x - ax - corner, y - ay + corner),
                 np.minimum(x - ax, ay - y))
    panel('cloth_red', d + .0019, .0022, .0030, w=.0015, uv=5, also=(.0019 - d, white - .001))
    # A back plate inside the line, in two quilted halves.
    plate = softmin(d - .0065, y + .034, white - .010, (back - .25) * .03, k=.002)
    for lo, hi in ((-.05, -.0115), (-.0085, .0085), (.0115, .05)):
        panel('cloth_white', plate, .0024, .0056, w=.005, uv=5, also=(x - lo, hi - x))
    # Segments on the backs of the fingers.
    for k, (lo, hi) in enumerate(((.42, .93), (.16, .86))):
        for f in range(5):
            kk = k + 1 if f == 0 else k
            if f == 0 and k == 0:
                lo, hi = .22, .9
            ln = L[:, kk]
            g = np.minimum(along[:, kk] - lo * ln, hi * ln - along[:, kk])
            g = np.where(lab == f, g, -.01)
            panel('rubber', softmin(g, (back - .42) * .012, k=.0012), .0008, .0024, w=.004, uv=.8)
    # Stitches just inside the edge of the white.
    b, t, u = cut(a, T, U, white - .0032)
    sp, sm, sf, su = [], [], [], []
    for lp in loops(rim(t)):
        if len(lp) < 20:
            continue
        pts = b['P'][lp] + b['N'][lp] * .00205
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        run = np.concatenate([[0], np.cumsum(seg)])
        at = np.arange(0, run[-1] - .0045, .0052)
        f = lambda A, s: np.stack([np.interp(s, run, A[:, c]) for c in range(A.shape[1])], 1)
        A, B = f(pts, at), f(pts, at + .0032)
        n = unit(f(b['N'][lp], at + .0016))
        side = unit(np.cross(n, B - A)) * .00055
        m = f(b['M'][lp], at + .0016)
        for i in range(len(at)):
            if (A[i] - r.wrist) @ r.arm > -.012:
                continue
            o = len(sp)
            sp += [A[i] - side[i], B[i] - side[i], B[i] + side[i], A[i] + side[i]]
            sm += [m[i]] * 4
            sf.append((o, o + 1, o + 2, o + 3))
            su.append([(0, 0), (.003, 0), (.003, .001), (0, .001)])
    out.append(('rubber', np.array(sp), np.array(sm), sf, su))
    _glove = out, (P, M, along, lab)
    return _glove


class Glove:
    def __init__(self, at, x, y, left=False):
        """at: where the middle of the palm's skin goes. x, y: the hand's own axes (towards the little finger, along the
        fingers) in model space. For the left hand give the same things for that hand; it is mirrored for you."""
        y = unit(y)
        x = np.array(x, float)
        x = unit(x - y * (x @ y))
        z = np.cross(x, y) * (-1 if left else 1)
        self.R = np.stack([x, y, z])            # rows: hand axes in model space
        self.at, self.left = np.array(at, float), left
        self.pose = np.zeros((5, 5))
        self.arm = None

    def out(self, p):
        return p @ self.R + self.at

    def _bend(self, p, arm):
        """Bends the wrist so the forearm goes the way it should."""
        r = rest()
        a, b = r.arm, unit(self.R @ unit(arm))
        ax = np.cross(a, b)
        s = np.linalg.norm(ax)
        if s < 1e-5:
            return p
        w = smooth(((p - r.wrist) @ a + .016) / .050)
        return turn(p, r.wrist, ax / s, math.atan2(s, a @ b) * w)

    def points(self, p, M):
        q = deform(p, M, self.pose)
        if self.arm is not None:
            q = self._bend(q, self.arm)
        return self.out(q)

    def _palm(self):
        P, M, along, lab = _pattern()[1]
        k = np.where(lab == 0, along[:, 0] < .010, along[:, 0] < -.004) & ((P - rest().wrist) @ rest().arm < -.012)
        return P[k]

    def seat(self, sdf, gap=-.0012, clear=None, along=None):
        """Moves the hand along its own back-to-palm line until the palm rests on the thing.
        clear: something else the palm must stay out of, by sliding the hand in the direction along."""
        q0 = self._palm()
        z = self.R[2]
        for step in range(30):
            q = self.out(q0)
            lo, hi = -.08, .12
            for _ in range(16):
                t = (lo + hi) / 2
                if sdf(q + z * t).min() < gap:
                    lo = t
                else:
                    hi = t
            self.at = self.at + z * hi
            if clear is None or clear(self.out(q0)).min() > -.0035:
                break
            self.at = self.at + np.asarray(along) * .002
        return self

    def close(self, sdf, start=(8, 8, 6), limit=(92, 108, 70), spread=(0, 0, 0, 0), gap=-.0008, only=(1, 2, 3, 4), over={}):
        """Bends each finger joint by joint until the glove meets the thing described by sdf (in model space).
        over: {finger: (base, middle, tip)} fixes the bends of one finger, None entries still close."""
        P, M, along, lab = _pattern()[1]
        for f in only:
            fixed = over.get(f, (None,) * 3)
            mine = (lab == f) & (along[:, 0] > .012)
            top = limit[0]
            best = None
            for attempt in range(14):
                self.pose[f] = [*start, spread[f - 1], 0]
                for k in range(3):
                    if fixed[k] is not None:
                        self.pose[f, k] = fixed[k]
                for k in range(3):
                    if fixed[k] is not None:
                        continue
                    part = mine & (along[:, k] > (.010 if k == 0 else .002))
                    if k < 2:
                        part &= along[:, k + 1] < .003
                    p, m = P[part], M[part]
                    # Start clear of it, opening the joint if need be, then bend until it touches.
                    while self.pose[f, k] > -12 and sdf(self.points(p, m)).min() < gap:
                        self.pose[f, k] -= 3
                    while self.pose[f, k] < (top if k == 0 else limit[k]):
                        self.pose[f, k] += 2
                        if sdf(self.points(p, m)).min() < gap:
                            self.pose[f, k] -= 2
                            break
                deep = sdf(self.points(P[mine], M[mine])).min()
                if best is None or deep > best[0]:
                    best = deep, self.pose[f].copy()
                if deep > -.0022 or fixed[0] is not None:
                    break
                top = self.pose[f, 0] - 5       # the rest of the finger went in: open it at the base and try again
            self.pose[f] = best[1]
        return self

    def skin(self, fingers=(0, 1, 2, 3, 4), past=-1):
        """Signed distance to this hand as it is now, for the other hand to hold."""
        P, M, along, lab = _pattern()[1]
        q = self.points(P, M)
        T = rest().T
        k = np.isin(lab, fingers) & (along[:, 0] > past)
        T = T[k[T].all(1)]
        if self.left:
            T = T[:, ::-1]
        used, inv = np.unique(T, return_inverse=True)
        return sd_skin(q[used], inv.reshape(-1, 3))

    def thumb(self, to, *solids, natural=(6, 14, 14, 20, 0), pull=1.0):
        """Finds a bend for the thumb that brings its tip to a point (model space) without going into anything:
        the solids given, or the hand's own fingers."""
        P, M, along, lab = _pattern()[1]
        r = rest()
        k = (lab == 0) & (along[:, 1] > -.004)
        k &= np.arange(len(P)) % 2 == 0
        p, m = P[k], M[k]
        tip = (r.J[0, 3] + unit(r.J[0, 3] - r.J[0, 2]) * .006)[None]
        tm = np.array([[1.0, 0, 0, 0, 0]])
        solid = sd_any(*solids, self.skin((1, 2, 3, 4), .014))
        lo, hi = np.array([-22, -8, -8, -30, -35.]), np.array([48, 62, 66, 88, 35.])
        nat = np.array(natural, float)
        to = np.asarray(to, float)

        def cost(a):
            self.pose[0] = a
            d = solid(self.points(p, m))
            into = np.maximum(-.0002 - d, 0)
            miss = np.linalg.norm(self.points(tip, tm)[0] - to)
            return 9e4 * (into ** 2).mean() + 40 * into.max() + pull * 60 * miss ** 2 / .02 + .10 * (((a - nat) / 60) ** 2).sum()
        best = None
        rng = np.random.default_rng(5)
        for start in ((6, 14, 14, 20, 0), (0, 20, 20, 60, 0), (24, 30, 30, 40, 0), (-20, 6, 6, 10, 0)):
            a = np.array(start, float)
            c = cost(a)
            step = np.array([16, 14, 14, 18, 12.])
            for _ in range(130):
                b = np.clip(a + rng.normal(size=5) * step, lo, hi)
                e = cost(b)
                if e < c:
                    a, c = b, e
                    step *= 1.12
                else:
                    step *= .965
                step = np.maximum(step, .8)
            if best is None or c < best[0]:
                best = c, a
        self.pose[0] = best[1]
        d = solid(self.points(p, m)).min()
        print(f'  thumb: {(self.points(tip, tm)[0] - to).round(3)} off, deepest {d * 1000:.1f} mm, pose {best[1].round()}', flush=True)
        return self

    def build(self, m, arm, solid=None, length=.52, cuff=True):
        """Adds the glove and sleeve. arm: direction from the wrist to the elbow. solid: sdf the glove may not enter."""
        self.arm = np.array(arm, float)
        flip = self.left
        for mat, p, M, fs, us in _pattern()[0]:
            q = self.points(p, M)
            if solid is not None:
                for _ in range(3):
                    d = solid(q)
                    i = np.nonzero(d < .0003)[0]
                    if not len(i):
                        break
                    e = 2e-4
                    gr = np.stack([solid(q[i] + np.eye(3)[c] * e) - solid(q[i] - np.eye(3)[c] * e) for c in range(3)], 1)
                    q[i] -= unit(gr + 1e-9) * (d[i] - .0003)[:, None]
            if flip:
                fs = [tuple(reversed(f)) for f in fs]
                us = [list(reversed(list(map(tuple, u)))) for u in us]
            m.add(mat, [tuple(v) for v in q], fs, [[tuple(c) for c in u] for u in us], smooth=True, wear=0)
        self._sleeve(m, length)

    def _sleeve(self, m, length):
        """Cuff, hem, shirt and jacket sleeve: made straight along the resting forearm, then bent with the wrist."""
        r = rest()
        rng = np.random.default_rng(3 if self.left else 11)
        d = r.arm
        x = unit(np.array([1.0, 0, 0]) - d * d[0])
        z = np.cross(x, -d)
        P = _pattern()[1][0]
        s = (P - r.wrist) @ d
        ring = P[(s > .004) & (s < .022)]
        qx, qz = (ring - r.wrist) @ x, (ring - r.wrist) @ z
        c = r.wrist + x * (qx.max() + qx.min()) / 2 + z * (qz.max() + qz.min()) / 2
        a, b = (qx.max() - qx.min()) / 2 + .0012, (qz.max() - qz.min()) / 2 + .0012
        flip = self.left

        def place(p):
            return self.out(self._bend(np.atleast_2d(p), self.arm))

        def tube(mat, rows, n=20, uv=1.0, wrinkle=0.0, ribs=0.0):
            """rows: [(distance along the arm, extra radius)]"""
            vs, fs, us = [], [], []
            ph = rng.random(6) * 6.28
            for i, (s, e) in enumerate(rows):
                for j in range(n):
                    t = 2 * math.pi * j / n
                    k = wrinkle * (.55 * math.sin(s * 95 + 2.2 * math.sin(t + ph[0]) + ph[1]) + .45 * math.sin(s * 125 + 3 * math.sin(t * 2 + ph[2]) + ph[3])
                                   + .35 * math.sin(3 * t + s * 30 + ph[4])) * min(1, (s - rows[0][0]) / .05) * min(1, max(.15, 1 - (s - .20) / .10))
                    k += ribs * (j % 2)
                    # Rounder and rounder away from the wrist.
                    g = min(max(s, 0) / .12, 1) * .5
                    ra, rb = a * (1 - g) + (a + b) / 2 * g + e + k, b * (1 - g) + (a + b) / 2 * g + e + k
                    vs.append(c + d * s + x * math.cos(t) * ra + z * math.sin(t) * rb)
            for i in range(len(rows) - 1):
                for j in range(n):
                    p, q = i * n + j, i * n + (j + 1) % n
                    f = (p, p + n, q + n, q)
                    w = 2 * math.pi * (a + rows[i][1]) / n
                    s0, s1 = rows[i][0] * uv, rows[i + 1][0] * uv
                    u = [(w * j * uv, s0), (w * j * uv, s1), (w * (j + 1) * uv, s1), (w * (j + 1) * uv, s0)]
                    fs.append(f if flip else tuple(reversed(f)))
                    us.append(u if flip else u[::-1])
            m.add(mat, [tuple(v) for v in place(np.array(vs))], fs, us, smooth=True, wear=0)
        # Elastic wrist, flared gauntlet, rolled hem.
        tube('rubber', [(-.006, .0), (-.005, .0026), (-.002, .0036), (.008, .0036), (.011, .0026), (.0125, .001)], 20)
        tube('cloth_white', [(.010, .0005), (.012, .0022), (.022, .0036), (.035, .0056), (.048, .0082)], 20, uv=5)
        tube('rubber', [(.0465, .0065), (.047, .0104), (.0495, .0120), (.0530, .0120), (.0555, .0102), (.0560, .005)], 20)
        # Shirt cuff, then the jacket.
        tube('cloth_white', [(.044, .0055), (.066, .0066)], 18, uv=5)
        rows = [(.062, .0050), (.0622, .0096), (.0645, .0108)]
        s = .076
        while s < length:
            k = s / .52
            rows.append((s, .0112 + .024 * k))
            s += .018 if s < .24 else .06
        tube('cloth_black', rows, 20, uv=4, wrinkle=.0027)
        for i in range(3):
            s = .079 + .0125 * i
            t = math.radians(28)
            n = unit(x * math.cos(t) + z * math.sin(t))
            g = min(s / .12, 1) * .5
            e = .0118 + .024 * s / .52
            p = c + d * s + x * math.cos(t) * (a * (1 - g) + (a + b) / 2 * g + e) + z * math.sin(t) * (b * (1 - g) + (a + b) / 2 * g + e)
            q = place(np.array([p, p + n * .01]))
            _disc(m, 'rubber', q[0], unit(q[1] - q[0]), .0050, .0028)


def _disc(m, mat, at, n, rad, h, sides=10):
    n = unit(n)
    u = unit(np.cross(n, [.3, .1, .9]))
    v = np.cross(n, u)
    vs, fs = [], []
    for r, z in ((rad, -.001), (rad, h * .7), (rad * .8, h), (rad * .55, h * .75)):
        for j in range(sides):
            t = 2 * math.pi * j / sides
            vs.append(at + (u * math.cos(t) + v * math.sin(t)) * r + n * z)
    for i in range(3):
        for j in range(sides):
            a, b = i * sides + j, i * sides + (j + 1) % sides
            fs.append((a, b, b + sides, a + sides))
    fs.append(tuple(range(3 * sides, 4 * sides)))
    m.add(mat, vs, fs, smooth=False)
