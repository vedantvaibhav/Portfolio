"""Put the real small art (emblem lettering, sleeve tag) back where a clip redrew it.

usage: python3 tools/hold_art.py FRAMES_DIR SHEET_VIEW.png first|last OUT_DIR  x0,y0,x1,y1[:from-to] ...

The clip begins (first) or ends (last) on SHEET_VIEW, so there every pixel sits
where the sheet has it. From that end the pixels are followed through the clip;
each box (in clip pixels, at that end) must hold one cream-coloured patch on
skin or cloth. The patch is found in the sheet, its movement is smoothed to a
gentle bend, and it is laid back over the clip's own, in the clip's light.
"""
import cv2, glob, os, sys
import numpy as np
from multiprocessing import Pool
from scipy import ndimage

cream = lambda b: (b.min(2) > 118) & (b.max(2) - b.min(2) < 75)          # paper, not skin, not black cloth


def tidy(m):
    """Close lettering, drop thin strips (the blurred rim of the figure looks cream too)."""
    d = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); m = np.pad(m, 9).astype(np.uint8)
    return cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, d(7)), cv2.MORPH_OPEN, d(4))[9:-9, 9:-9] > 0


def own_patch(q, bg, near):
    """The cream patch the clip itself shows, close to where it is expected."""
    m = cv2.morphologyEx((cream(q) & (np.abs(q - bg).max(2) > 9) & near).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    m = tidy(m) & near; lab, n = ndimage.label(m)
    return ndimage.binary_fill_holes(lab == 1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1)))) if n else m


def patch(sheet, box, bg):
    """The cream patch in the box: its filled outline."""
    x0, y0, x1, y1 = box; b = sheet[y0:y1, x0:x1].astype(int)
    m = cream(b) & (np.abs(b - bg).max(2) > 9)
    m = tidy(m); lab, n = ndimage.label(m)
    m = ndimage.binary_fill_holes(lab == 1 + np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    M = np.zeros(sheet.shape[:2], bool); M[y0:y1, x0:x1] = m; return M


def basis(x, y, c, s): u, v = (x - c[0]) / s, (y - c[1]) / s; return np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1)


def track(job):
    """For each frame: a smooth map from the patch in the sheet to the frame."""
    files, M, order = job; F = [cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2GRAY) for f in files]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0); dis.setPatchSize(12); dis.setPatchStride(3)
    ys, xs = np.where(ndimage.binary_dilation(M, iterations=3)); k = slice(None, None, max(1, len(ys) // 4000)); ys, xs = ys[k].astype(np.float32), xs[k].astype(np.float32)
    c, s = (xs.mean(), ys.mean()), max(np.ptp(xs), np.ptp(ys)) / 2; B = basis(xs, ys, c, s); P = {order[0]: np.stack([xs, ys], 1)}; C = {}
    p = P[order[0]].copy(); C[order[0]] = np.linalg.lstsq(B, p, rcond=None)[0]
    for a, b in zip(order, order[1:]):
        x0, y0 = np.maximum(p.min(0) - 60, 0).astype(int); x1, y1 = (p.max(0) + 60).astype(int); w = np.s_[y0:y1, x0:x1]
        fl = dis.calc(F[a][w].copy(), F[b][w].copy(), None); q = (p - [x0, y0]).astype(np.float32)
        d = np.stack([cv2.remap(fl[..., i], q[:, 0], q[:, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0] for i in (0, 1)], 1); p = p + d
        W = np.ones(len(p))
        for _ in range(5):                                              # robust fit: ignore what was redrawn
            c_ = np.linalg.lstsq(B * W[:, None], p * W[:, None], rcond=None)[0]; r = np.hypot(*(p - B @ c_).T); W = 1 / (1 + (r / (np.median(r) * 2 + .3)) ** 2)
        p = B @ c_; C[b] = c_
    return c, s, C


def seat(job):
    """Nudge one frame's map until the patch's outline matches the one the clip shows."""
    f, M, c, s, C, bg = job; q = cv2.imread(f).astype(int); e = np.concatenate([p.reshape(-1, 2) for p in cv2.findContours(M.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]]).astype(float)
    X = basis(e[:, 0], e[:, 1], c, s) @ C; x0, y0 = np.maximum(X.min(0).astype(int) - 25, 0); x1, y1 = X.max(0).astype(int) + 26; q = q[y0:y1, x0:x1]
    pred = cv2.fillPoly(np.zeros(q.shape[:2], np.uint8), [(X - [x0, y0]).round().astype(np.int32)], 1); near = cv2.dilate(pred, np.ones((19, 19), np.uint8)) > 0
    own = own_patch(q, bg, near); fig = np.abs(q - bg).max(2) > 9
    if own.sum() < .3 * pred.sum(): return None
    back = ndimage.binary_dilation(ndimage.binary_opening(np.abs(q - bg).max(2) <= 9, iterations=3), iterations=5)      # beyond the figure: can't tell
    sd = cv2.GaussianBlur((ndimage.distance_transform_edt(own) - ndimage.distance_transform_edt(~own)).clip(-20, 20).astype(np.float32), (0, 0), 1); E = basis(e[:, 0], e[:, 1], c, s)[::3]
    on = np.where(own & ~ndimage.binary_erosion(own) & ~back); on = np.stack(on[::-1], 1)[::3] + [x0, y0]
    from scipy.spatial import cKDTree
    def cost(d):
        p = E @ (C + d.reshape(6, 2)); u = (p - [x0, y0]).astype(np.float32); r = cv2.remap(sd, u[:, 0], u[:, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, 0]
        hid = cv2.remap(back.astype(np.float32), u[:, 0], u[:, 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1)[:, 0]
        w = np.array([.3, 1., 1., 4., 4., 4.]).repeat(2)                                            # shift freely, bend reluctantly
        return np.r_[r * (1 - hid), cKDTree(p).query(on)[0] * .7, d * w]
    from scipy.optimize import least_squares
    return C + least_squares(cost, np.zeros(12), loss='soft_l1', f_scale=1.5, diff_step=1e-2, x_scale=2., max_nfev=40).x.reshape(6, 2)


def lay(job):
    f, out, items, bg = job; im = cv2.imread(f); res = im.astype(np.float32)
    for M, sheet, c, s, C in items:
        if C is None: continue
        ys, xs = np.where(M); X = basis(xs.astype(float), ys.astype(float), c, s) @ C
        x0, y0 = np.maximum(X.min(0).astype(int) - 14, 0); x1, y1 = np.minimum(X.max(0).astype(int) + 15, im.shape[1::-1])
        gx, gy = np.meshgrid(np.arange(x0, x1, .5), np.arange(y0, y1, .5)); u = np.stack([gx, gy], -1); g = np.full(u.shape, 0.) + c     # invert the map
        for _ in range(12):
            q = basis(g[..., 0], g[..., 1], c, s) @ C; t = ((g[..., 0] - c[0]) / s, (g[..., 1] - c[1]) / s)
            J = np.stack([(C[1] + 2 * C[3] * t[0][..., None] + C[4] * t[1][..., None]) / s, (C[2] + C[4] * t[0][..., None] + 2 * C[5] * t[1][..., None]) / s], -1)
            det = J[..., 0, 0] * J[..., 1, 1] - J[..., 0, 1] * J[..., 1, 0]; det = np.where(np.abs(det) < .05, .05, det); e = u - q
            g += np.clip(np.stack([(J[..., 1, 1] * e[..., 0] - J[..., 0, 1] * e[..., 1]) / det, (J[..., 0, 0] * e[..., 1] - J[..., 1, 0] * e[..., 0]) / det], -1), -40, 40)
        g = g.astype(np.float32); al = cv2.remap(M.astype(np.float32), g[..., 0], g[..., 1], cv2.INTER_LINEAR); art = cv2.remap(sheet, g[..., 0], g[..., 1], cv2.INTER_CUBIC).astype(np.float32)
        half = lambda a: cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA); al, art = half(al), half(art)
        q = res[y0:y1, x0:x1]; near = cv2.dilate((al > .5).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0; own = own_patch(q.astype(int), bg, near)
        flat = np.abs(q - bg).max(2) <= 7; lab, k = ndimage.label(cv2.morphologyEx(flat.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
        size = ndimage.sum(flat, lab, range(1, k + 1)) if k else []; back = np.isin(lab, [1 + j for j in range(k) if size[j] > 900])                    # the backdrop beyond him
        far = ndimage.distance_transform_edt(~back); rest = ndimage.binary_dilation(own, iterations=2) & (al < .6) & (far > 7) & (ndimage.distance_transform_edt(al < .5) + ndimage.distance_transform_edt(al >= .5) < 7)      # what would peek out from under it
        q = np.where(rest[..., None], cv2.inpaint(q.round().astype(np.uint8), rest.astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32), q)
        al = al * ((far - 1.2) / 1.6).clip(0, 1)
        inside = ndimage.binary_erosion(own & (al > .95), iterations=1).astype(np.float32); G = lambda a, z: cv2.GaussianBlur(a, (0, 0), z)
        if inside.sum() < 40: continue
        a_, b_ = (np.array([np.percentile(v[inside > 0][:, j], 70) for j in range(3)]) for v in (q, art)); z = 16; I = G(inside, z)[..., None]      # same white, same falling light
        r = (q.mean(2) / a_.mean() / np.maximum(art.mean(2) / b_.mean(), .3)).clip(.7, 1.2) * inside; light = a_ / b_ * (1 + .8 * (G(r, z)[..., None] / (I + 1e-3) - 1) * (I / .25).clip(0, 1))
        res[y0:y1, x0:x1] = q * (1 - al[..., None]) + art * light.clip(.6, 1.3) * al[..., None]
    cv2.imwrite(os.path.join(out, os.path.basename(f)), res.clip(0, 255).round().astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])


if __name__ == '__main__':
    src, view, end, out = sys.argv[1:5]; files = sorted(glob.glob(src + '/*.png')); os.makedirs(out, exist_ok=True); n = len(files); h, w = cv2.imread(files[0]).shape[:2]
    sheet = cv2.resize(cv2.imread(view), (w, h), interpolation=cv2.INTER_AREA); bg = np.median(cv2.imread(files[0])[:30].reshape(-1, 3), 0); jobs, rng = [], []
    for b in sys.argv[5:]:
        b, _, r = b.partition(':'); lo, hi = map(int, r.split('-')) if r else (0, n - 1); order = list(range(hi, lo - 1, -1)) if end == 'last' else list(range(lo, hi + 1)); jobs.append((files, patch(sheet, list(map(int, b.split(','))), bg), order)); rng.append(order)
    done = []
    with Pool(4) as pool:
        T = pool.map(track, jobs)
        for (c, s, C), o in zip(T, rng):                                # steady over time
            j = len(done); done.append(1); S = pool.map(seat, [(files[i], jobs[j][1], c, s, C[i], bg) for i in sorted(o)]); o = sorted(o)
            good = [k for k in range(len(o)) if S[k] is not None]; K = np.array([S[k] - C[o[k]] for k in good]).reshape(len(good), 12)      # steady corrections
            K = np.stack([np.interp(range(len(o)), good, K[:, z]) for z in range(12)], 1).reshape(-1, 6, 2) + np.array([C[i] for i in o])
            K = ndimage.gaussian_filter1d(ndimage.median_filter(K, (3, 1, 1), mode='nearest'), .8, axis=0, mode='nearest'); C.update(zip(o, K))
            for k in range(len(o)):
                if S[k] is None and k < min(good): C[o[k]] = None          # not in sight yet
        pool.map(lay, [(f, out, [(j[1], sheet, t[0], t[1], t[2].get(i)) for j, t in zip(jobs, T)], bg) for i, f in enumerate(files)])
