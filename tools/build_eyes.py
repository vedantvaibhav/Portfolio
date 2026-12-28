"""Lift the irises out of a frame set so the page can move the eyes.

usage: python3 tools/build_eyes.py SET [--dir assets/seq] [--debug FILE.jpg]

Run it after build_seq.py. For every frame that shows the eyes it
- cuts the two eye openings out of the face (soft edges),
- paints a clean eye-white to sit behind each one,
- saves each iris as its own little picture.
The player stacks them white, iris, face, so an iris slides under the eyelids
when it moves. With no movement the result is the original picture.

Writes SET/eyes.webp and an `eyes` entry in manifest.json, and rewrites the
frames with the openings cut out. Frames that are already cut are refused.
"""
import argparse, glob, json, os, sys
import cv2, numpy as np
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument('set'); ap.add_argument('--dir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'seq'))
ap.add_argument('--quality', type=int, default=90); ap.add_argument('--debug')
a = ap.parse_args()
mpath = os.path.join(a.dir, 'manifest.json'); man = json.load(open(mpath)); S = man['sets'][a.set]
if 'eyes' in S: sys.exit('this set already has its eyes cut: rebuild it with build_seq.py first')
files = sorted(f for f in glob.glob(os.path.join(a.dir, a.set, '[0-9]*.webp')))
H, W = S['h'], S['w']; hd = S['head']
hh = (hd['neck'] - hd['top']) * H                          # head height, the unit for sizes below
band = (int((hd['top'] * H) + .42 * hh), int((hd['top'] * H) + .68 * hh))


def fill(img, known, rounds=400):
    """Smoothly continue the known pixels into the unknown ones."""
    idx = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
    out = img[idx[0], idx[1]].astype(np.float32)
    for _ in range(rounds):
        b = cv2.blur(out, (3, 3)); out = np.where(known[..., None], img, b).astype(np.float32)
    return out


def soft(m, grow, blur):
    """A mask grown (or shrunk) by some pixels, with a soft edge."""
    d = ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)
    return np.clip((d + grow) / blur + .5, 0, 1)


def find(rgb, alpha):
    """The two eye openings and their irises, left to right in the picture.

    Starts from the pupils (round, near-black, ringed by the iris), because
    nothing else on the face looks like one, then works outward."""
    c = rgb.astype(int); hi, lo = c.max(2), c.min(2)
    pupils = []
    # the darker brown at the top of an iris can merge with its pupil: try several cut-offs
    for level in (62, 50, 40, 30):
      black = (hi < level) & (alpha > 250); black[:band[0]] = False; black[band[1]:] = False
      lab, n = ndimage.label(ndimage.binary_opening(black, iterations=2))
      for i, b in enumerate(ndimage.find_objects(lab), 1):
        if any(b[1].start - 9 < q[1] < b[1].stop + 9 for q in pupils): continue
        h, w = b[0].stop - b[0].start, b[1].stop - b[1].start
        area = (lab[b] == i).sum()
        if .022 * hh < h < .075 * hh and .012 * hh < w < .075 * hh and area > .5 * h * w and .4 < w / h < 1.7:
            pupils.append((area, (b[1].start + b[1].stop) / 2, (b[0].start + b[0].stop) / 2))
    pale = (lo > 105) & (hi - lo < .28 * hi) & (alpha > 250)
    r0 = .033 * hh
    Y, X = np.mgrid[:rgb.shape[0], :rgb.shape[1]]
    eyes = []
    for _, px, py in sorted(pupils, reverse=True):
        r = .033 * hh                                       # roughly one iris radius
        near = np.hypot(X - px, Y - py)
        ring = c[(near > .5 * r) & (near < .75 * r)]            # his irises are brown: skips eyes drawn on stickers
        if np.median(ring[:, 0] - ring[:, 2]) < 14 or np.median(ring[:, 0] - ring[:, 1]) < 5: continue
        lab, n = ndimage.label(ndimage.binary_opening(pale & (np.abs(X - px) < 3.2 * r) & (np.abs(Y - py) < 1.6 * r)))
        keep = [k for k in range(1, n + 1) if near[lab == k].min() < 1.35 * r and (lab == k).sum() > .12 * r * r]
        white = np.isin(lab, keep)
        if white.sum() < 1.2 * r * r: continue
        hull_of = lambda m: cv2.fillConvexPoly(np.zeros(m.shape, np.uint8), cv2.convexHull(cv2.findNonZero(m.astype(np.uint8))), 1) > 0
        dark = ndimage.binary_opening(hull_of(white) & (near < 1.5 * r) & (lo < 105), iterations=2)
        l2, k = ndimage.label(dark)
        if not k: continue
        iris = l2 == 1 + np.argmax(ndimage.sum(dark, l2, range(1, k + 1)))
        cont = max(cv2.findContours(iris.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)
        if len(cv2.convexHull(cont)) < 5: continue
        (cx, cy), (d1, d2), ang = cv2.fitEllipse(cv2.convexHull(cont))
        if not .7 * r < (d1 + d2) / 4 < 1.4 * r: continue
        eyes.append(dict(hull=hull_of(white | iris), cx=cx, cy=cy, d1=d1, d2=d2, ang=ang))
    # both or none (one moving eye looks cross-eyed), and each must sit well inside the face:
    # near the side views the far eye runs into the backdrop and the opening would take skin with it
    face = ndimage.binary_erosion(alpha > 250, iterations=7)
    good = [e for e in eyes[:2] if face[e['hull']].all() and e['hull'].sum() < 11 * r0 * r0]
    return sorted(good, key=lambda e: e['cx']) if len(good) == 2 else []


def cut_frame(f):
    im = np.asarray(Image.open(f).convert('RGBA')).copy(); rgb, al = im[..., :3], im[..., 3].astype(float)
    top = min(H, band[1] + 40)                              # work on the head only: much faster
    eyes = find(rgb[:top], al[:top]); tiles, row = [], []
    for e in eyes:
        yy, xx = np.where(e['hull']); p = 8
        x0, x1, y0, y1 = max(0, xx.min() - p), xx.max() + p + 1, yy.min() - p, yy.max() + p + 1
        crop = rgb[y0:y1, x0:x1].astype(np.float32); hull = e['hull'][y0:y1, x0:x1]
        el = lambda g: cv2.ellipse(np.zeros(hull.shape, np.uint8), ((e['cx'] - x0, e['cy'] - y0), (e['d1'] + g, e['d2'] + g), e['ang']), 1, -1) > 0
        # eye white: what surrounds the iris, continued underneath it and past the lids
        white = fill(crop, ndimage.binary_erosion(hull, iterations=2) & ~el(9)); wa = soft(hull, 4, 3)
        # iris: its own pixels, with its edge colour continued outward so no white rim travels along
        iris = fill(crop, el(-4), 40)
        gy, gx = np.mgrid[:hull.shape[0], :hull.shape[1]].astype(float); gx -= e['cx'] - x0; gy -= e['cy'] - y0
        t = np.radians(e['ang']); u, v = gx * np.cos(t) + gy * np.sin(t), gy * np.cos(t) - gx * np.sin(t)
        ia = np.clip(.5 + (1 - np.hypot(2 * u / e['d1'], 2 * v / e['d2'])) * (e['d1'] + e['d2']) / 4 / 2, 0, 1)
        # where the iris touched a lid, its dark rim is part of the face: paint the lid over it
        rim = el(10) & ~ndimage.binary_erosion(hull, iterations=3)
        skin = fill(crop, ~el(10) & ~hull, 120); k = cv2.GaussianBlur(rim.astype(np.float32), (0, 0), .8)[..., None]
        k[~el(14)] = 0
        rgb[y0:y1, x0:x1] = (crop * (1 - k) + skin * k).round().astype(np.uint8)
        ys, xs = np.where(el(6)); a0, a1, b0, b1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        tiles += [np.dstack([white, wa * 255]), np.dstack([iris, ia * 255])[b0:b1, a0:a1]]
        row.append([[int(x0), int(y0)], [int(x0 + a0), int(y0 + b0)], round(float(e['cx']), 1), round(float(e['cy']), 1), round(float((e['d1'] + e['d2']) / 4), 1),
                    [int(xx.min()), int(xx.max())]])
        al[y0:y1, x0:x1] *= 1 - soft(hull, -1, 2)
    look = None
    if a.debug:
        look = rgb[:top].copy()
        for e in eyes:
            look[e['hull'] ^ ndimage.binary_erosion(e['hull'])] = [0, 255, 0]
            cv2.ellipse(look, ((e['cx'], e['cy']), (e['d1'], e['d2']), e['ang']), (0, 160, 255), 1)
        look = look[band[0]:band[1], int(.15 * W):int(.75 * W)]
    return tiles, row, look, Image.fromarray(np.dstack([rgb, al.round().astype(np.uint8)]))


def job(f): return f, cut_frame(f)


def even_irises(done):
    """Clips drift a little in iris colour: bring every iris to the running average of its neighbours, so joins don't show."""
    def brown(t):                                         # the coloured part: not pupil, not highlight
        c = t[..., :3]; m = (t[..., 3] > 200) & (c.max(2) > 45) & (c.max(2) < 190) & (c[..., 0] - c[..., 2] > 12)
        return np.median(c[m], 0) if m.sum() > 40 else None
    rows = [(n, k, brown(t[k])) for n, (_, (t, *_)) in enumerate(done) for k in range(1, len(t), 2)]; rows = [r for r in rows if r[2] is not None]
    if not rows: return
    at = np.array([r[0] for r in rows]); col = np.array([r[2] for r in rows])
    for n, k, c in rows:
        w = np.exp(-((at - n) / 7.) ** 2 / 2)[:, None]; g = ((col * w).sum(0) / w.sum() / c).clip(.6, 1.6); t = done[n][1][0][k]; v = t[..., :3]
        s = ((v.max(2) - v.min(2) - 6) / 25).clip(0, 1)[..., None]; t[..., :3] = (v * (1 + (g - 1) * s)).clip(0, 255)


from multiprocessing import Pool
tiles, meta, looks = [], [], []
with Pool(min(4, os.cpu_count() or 1)) as pool: done = pool.map(job, files)
even_irises(done)
for f, (t, row, look, _) in done:
    tiles += t; meta.append(row); looks.append(look)
print('eyes found per frame:', [len(r) for r in meta])
for f, (_, _, _, im) in done: im.save(f, quality=a.quality, method=4)
if a.debug: Image.fromarray(np.vstack(looks[::max(1, len(looks) // 7)])).save(a.debug)

# pack the little pictures into one sheet, row by row
AW = 1024; x = y = h = 0; pos = []
for t in tiles:
    th, tw = t.shape[:2]
    if x + tw > AW: x, y, h = 0, y + h + 2, 0
    pos.append((x, y, tw, th)); x += tw + 2; h = max(h, th)
sheet = np.zeros((y + h, AW, 4), np.float32)
for t, (x, y, tw, th) in zip(tiles, pos): sheet[y:y + th, x:x + tw] = t
Image.fromarray(sheet.clip(0, 255).round().astype(np.uint8)).save(os.path.join(a.dir, a.set, 'eyes.webp'), quality=94, method=6, exact=True)
k = 0
for row in meta:
    for r in row: r[0] = [*pos[k], *r[0]]; r[1] = [*pos[k + 1], *r[1]]; k += 2
# per frame, per eye: [white: sheet x y w h, frame x y], [iris: same], iris centre x, y, radius, [opening left, right]
S['eyes'] = meta
json.dump(man, open(mpath, 'w'), separators=(',', ':'))
print('wrote eyes for', len(meta), 'frames; sheet', sheet.shape[1::-1])
