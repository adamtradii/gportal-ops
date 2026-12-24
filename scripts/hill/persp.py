#!/usr/bin/env python3
"""persp.py - a picture from inside, as a player sees it (real perspective, eye height), from the same block looks as render3d. Light = the block light of the scene, soft like in the game.
    import persp; persp.shot(scene, 'out.png', eye=(-1206, 70.62, 4845), look=(-1206, 71, 4786), fov=75, size=(1600, 900))"""
import time
import numpy as np
from hilllib import R
import r3d_draw as D
from PIL import Image, ImageFilter
fP = np.array([(0, 0, 1), (0, 1, 0), (1, 1, 0), (0, 1, 1), (0, 1, 0), (1, 1, 1)], np.float32); fA = np.array([(1, 0, 0), (1, 0, 0), (-1, 0, 0), (1, 0, 0), (0, 0, 1), (0, 0, -1)], np.float32)
fB = np.array([(0, 0, -1), (0, 0, 1), (0, -1, 0), (0, -1, 0), (0, -1, 0), (0, -1, 0)], np.float32); N6 = np.array([(0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0), (1, 0, 0)], np.float32)
SHADE = np.array([.62, 1., .86, .86, .76, .76], np.float32)


def shot(scene, out, eye, look, fov=75, size=(1600, 900), far=170, day=True, ss=1, ambient=.2):
    t0 = time.time(); K = D.looks(); G = scene.ids; Ls = []
    for q in scene.states: Ls.append(K.look(q))
    n = len(Ls); kind = np.array([q.kind for q in Ls], np.uint8); emit = np.array([q.emit for q in Ls], np.float32) / 15; solid = np.array([q.solid for q in Ls]); leaf = np.array([q.group == 'leaves' for q in Ls])
    tex = np.zeros((n, 6), np.int64); uv = np.zeros((n, 6, 6), np.float32)
    for i, q in enumerate(Ls):
        if q.kind in (1, 3) and q.tex is not None: tex[i] = q.tex; uv[i] = q.uv
    T = np.stack(K.tex).astype(np.float32); light = R.light_levels(scene).astype(np.float32); sky = D.sky_levels(scene, day).astype(np.float32) if day else np.zeros_like(light); lit = np.maximum(light, sky)
    W, H = size[0] * ss, size[1] * ss; e = np.array(eye, float) - (scene.x0, scene.y0, scene.z0); f = np.array(look, float) - np.array(eye, float); f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); k = np.tan(np.radians(fov) / 2)
    X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); d = f[None, None] + r[None, None] * (X * k)[..., None] + u[None, None] * (Y * k * H / W)[..., None]; d = d.reshape(-1, 3).astype(np.float32); d /= np.linalg.norm(d, axis=1)[:, None]; m = len(d)
    col = np.zeros((m, 3), np.float32); up = d[:, 1]; skyc = np.stack([150 - 60 * np.clip(up, 0, 1), 185 - 45 * np.clip(up, 0, 1), 225 - 10 * np.clip(up, 0, 1)], 1); col[:] = skyc; glow = np.zeros((m, 3), np.float32); dist = np.full(m, far, np.float32)
    d[np.abs(d) < 1e-7] = 1e-7; c = np.tile(np.floor(e).astype(np.int32), (m, 1)); st = np.sign(d).astype(np.int32); tm = ((c + (st > 0)) - e.astype(np.float32)) / d; td = np.abs(1 / d); act = np.arange(m); shp = np.array(G.shape)[[2, 0, 1]]
    ny, nz, nx = G.shape
    def shade(i, cell, p, nrm, rgb, em):
        q = p + nrm * .5 - .5; b = np.floor(q).astype(int); w = q - b; tot = np.zeros(len(i), np.float32); sw = np.zeros(len(i), np.float32)
        for a in range(8):
            o = np.array((a & 1, a >> 1 & 1, a >> 2 & 1)); cc = b + o; ww = np.prod(np.where(o == 1, w, 1 - w), 1); ins = (cc >= 0).all(1) & (cc < shp).all(1); cc = np.clip(cc, 0, shp - 1); s_ = G[cc[:, 1], cc[:, 2], cc[:, 0]]; op = ins & ~solid[s_]; ww2 = ww * op; tot += ww2 * lit[cc[:, 1], cc[:, 2], cc[:, 0]]; sw += ww2; 
        l = tot / np.maximum(sw, 1e-3); ao = .55 + .45 * np.clip(sw, 0, 1); f_ = np.abs(nrm) @ np.array((.78, 1., .88), np.float32); f_ = np.where(nrm[:, 1] < -.5, .7, f_); br = np.clip(ambient + (1 - ambient) * (l / 15) ** 1.35, 0, 1) * f_ * ao; br = np.maximum(br, em * 1.05); col[i] = rgb * br[:, None]; glow[i] = rgb * (em * (em > .6))[:, None]
    for step in range(int(far * 2.2)):
        if not len(act): break
        ax = np.argmin(tm[act], 1); t = tm[act, ax]; c[act, ax] += st[act, ax]; tm[act, ax] += td[act, ax]; cc = c[act]; ins = (cc >= 0).all(1) & (cc < shp).all(1) & (t < far); act, ax, t, cc = act[ins], ax[ins], t[ins], cc[ins]
        if not len(act): break
        s = G[cc[:, 1], cc[:, 2], cc[:, 0]]; kd = kind[s]; hit = np.zeros(len(act), bool); h1 = (kd == 1) | (kd == 3)
        if h1.any():
            j = np.nonzero(h1)[0]; a_ = ax[j]; sg = st[act[j], a_]; face = np.where(a_ == 0, np.where(sg > 0, 4, 5), np.where(a_ == 1, np.where(sg > 0, 0, 1), np.where(sg > 0, 2, 3))); p = e + d[act[j]] * t[j][:, None]; loc = p - cc[j] - fP[face]; a = np.clip((loc * fA[face]).sum(1), 0, .9999); b = np.clip((loc * fB[face]).sum(1), 0, .9999)
            q = uv[s[j], face]; U = (q[:, 0] + a * q[:, 2] + b * q[:, 4]).astype(int) % 16; V = (q[:, 1] + a * q[:, 3] + b * q[:, 5]).astype(int) % 16; tx = T[tex[s[j], face], V, U]; ok = tx[:, 3] > 100; j2 = j[ok]
            if len(j2): shade(act[j2], cc[j2], p[ok].astype(np.float32), N6[face[ok]], tx[ok, :3], emit[s[j2]]); dist[act[j2]] = t[j2]; hit[j2] = True
        h2 = kd == 2
        if h2.any():
            for sid in np.unique(s[h2]):
                j = np.nonzero(h2 & (s == sid))[0]; Q = Ls[sid].q; o = (e - cc[j]).astype(np.float32); dd = d[act[j]]; best = np.full(len(j), 1e9, np.float32); bc = np.zeros((len(j), 3), np.float32); bn = np.zeros((len(j), 3), np.float32)
                for g in range(len(Q['tex'])):
                    P, A, B, N = Q['P'][g], Q['A'][g], Q['B'][g], Q['N'][g]; den = dd @ N; w = np.abs(den) > 1e-6; tt = np.where(w, ((P - o) @ N) / np.where(w, den, 1), 1e9); pt = o + dd * tt[:, None] - P; aa, bb, ab = A @ A, B @ B, A @ B; det = aa * bb - ab * ab
                    if abs(det) < 1e-9: continue
                    pa, pb = pt @ A, pt @ B; a = (pa * bb - pb * ab) / det; b = (pb * aa - pa * ab) / det; ok = w & (tt > 1e-3) & (tt < best) & (a >= 0) & (a <= 1) & (b >= 0) & (b <= 1) & ((a + b <= 1) if Q['tri'][g] else True)
                    if not ok.any(): continue
                    q = Q['uv'][g]; U = np.clip(q[0] + a * q[2] + b * q[4], 0, 15.99).astype(int); V = np.clip(q[1] + a * q[3] + b * q[5], 0, 15.99).astype(int); tx = T[Q['tex'][g], V, U]; ok &= tx[:, 3] > 60; best[ok] = tt[ok]; bc[ok] = tx[ok, :3]; bn[ok] = np.where((den[ok] > 0)[:, None], -N, N)
                ok = best < 1e8; jj = j[ok]
                if len(jj): shade(act[jj], cc[jj], (e + d[act[jj]] * best[ok][:, None]).astype(np.float32), bn[ok], bc[ok], np.full(len(jj), emit[sid])); dist[act[jj]] = best[ok]; hit[jj] = True
        act = act[~hit]
    im = np.clip(col, 0, 255).reshape(H, W, 3); gl = Image.fromarray(np.clip(glow, 0, 255).reshape(H, W, 3).astype(np.uint8)); b1 = np.asarray(gl.filter(ImageFilter.GaussianBlur(W / 180)), np.float32); b2 = np.asarray(gl.filter(ImageFilter.GaussianBlur(W / 45)), np.float32); im = 255 - (255 - im) * (1 - .35 * b1 / 255) * (1 - .45 * b2 / 255)
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); im = im.resize(size, Image.LANCZOS) if ss > 1 else im
    if out: im.save(out)
    print('perspective picture', out, round(time.time() - t0, 1), 's'); return im
