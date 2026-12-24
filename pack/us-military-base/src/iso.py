"""Voxel preview renderer in plain numpy: parallel rays marched through a grid of coloured blocks."""
import math
import numpy as np
from PIL import Image
SHADE = np.array([.78, 1, .62], np.float32)
def draw(v, W, H, D, yaw, pitch, s, cx, cy, cz, w, h, bg=(176, 200, 224)):
    """v: rows of x y z r g b a. Returns a w x h picture."""
    v = np.asarray(v, dtype=np.int64).reshape(-1, 7); k = v[:, 0]+W*(v[:, 1]+H*v[:, 2])
    col = np.zeros((W*H*D, 3), np.float32); al = np.zeros(W*H*D, np.float32); col[k] = v[:, 3:6]; al[k] = v[:, 6]/255
    a, p = math.radians(yaw), math.radians(pitch); d = np.array([math.sin(a)*math.cos(p), -math.sin(p), -math.cos(a)*math.cos(p)]); d[abs(d) < 1e-9] = 1e-9
    R = np.array([math.cos(a), 0, math.sin(a)]); U = np.cross(R, d); B = np.array([W, H, D])
    i, j = np.meshgrid(np.arange(w), np.arange(h)); o = np.array([cx, cy, cz])+np.outer(((i-w/2)/s).ravel(), R)+np.outer((-(j-h/2)/s).ravel(), U)-d*400
    a0, a1 = (0-o)/d, (B-o)/d; lo, hi = np.minimum(a0, a1), np.maximum(a0, a1); t0, t1 = lo.max(1), hi.min(1); n = w*h
    out = np.zeros((n, 3), np.float32); left = np.ones(n, np.float32); r = np.nonzero(t0 < t1)[0]
    ax = lo[r].argmax(1); o = o[r]; q = np.clip(np.floor(o+d*(t0[r]+1e-6)[:, None]).astype(np.int64), 0, B-1); st = np.where(d > 0, 1, -1); td = abs(1/d); tm = (q+(d > 0)-o)/d; acc = np.ones(len(r), np.float32)
    while len(r):
        c = q[:, 0]+W*(q[:, 1]+H*q[:, 2]); A = al[c]; m = np.nonzero(A)[0]
        out[r[m]] += (acc[m]*A[m]*SHADE[ax[m]])[:, None]*col[c[m]]; acc[m] *= 1-A[m]
        ax = tm.argmin(1); e = np.arange(len(r)); q[e, ax] += st[ax]; tm[e, ax] += td[ax]
        live = (acc > .02) & (q[e, ax] >= 0) & (q[e, ax] < B[ax])
        if not live.all(): left[r[~live]] = acc[~live]; r, q, tm, acc, ax = r[live], q[live], tm[live], acc[live], ax[live]
    return Image.fromarray(np.clip(out+left[:, None]*np.array(bg, np.float32), 0, 255).astype(np.uint8).reshape(h, w, 3))
