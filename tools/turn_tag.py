"""Sleeve tag for the front-to-left clip: take the garbled one off, turn the real one into view.

usage: python3 tools/turn_tag.py FRAMES_DIR OUT_DIR NEXT_CLIP_FRAME.png
FRAMES_DIR runs from the front to the three-quarter pose; NEXT_CLIP_FRAME is that same pose with the right tag on it.
The sleeve is treated as an upright tube: each bit of cloth comes round its edge as he turns.
"""
import cv2, glob, os, sys
import numpy as np
from multiprocessing import Pool
from scipy import ndimage

src, out, ref = sys.argv[1:4]; files = sorted(glob.glob(src + '/*.png')); os.makedirs(out, exist_ok=True)
X0, X1, Y0, Y1 = 860, 1110, 1290, 1480; R = 118.                       # work window, tube radius
W = np.s_[Y0:Y1, X0:X1]; yy, xx = np.mgrid[0:Y1 - Y0, 0:X1 - X0].astype(np.float32)
bg = np.median(cv2.imread(files[0])[:30].reshape(-1, 3), 0); L = lambda q: q.max(2)


def look(q):
    """Tag outline (warm paper: neither cloth nor backdrop is), the sleeve's right edge for each row, and the tag's top and bottom row."""
    q = cv2.GaussianBlur(q.astype(np.float32), (0, 0), .8); warm = ndimage.binary_opening((q[..., 2] - q[..., 0] > 17) & (q.min(2) > 95), iterations=1)
    t = cv2.morphologyEx(np.pad(warm, 12).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))[12:-12, 12:-12]; t = cv2.morphologyEx(t, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); lab, n = ndimage.label(t)
    t = lab == 1 + np.argmax(ndimage.sum(t, lab, range(1, n + 1))) if n else t > 0
    on = ndimage.binary_opening(np.abs(q - bg).max(2) > 14, structure=np.ones((1, 4))); edge = np.array([np.where(r)[0].max() + .5 if r.any() else 0 for r in on])
    edge = ndimage.gaussian_filter1d(ndimage.median_filter(edge, 15, mode='nearest'), 3, mode='nearest'); rows = np.where(t.any(1))[0]
    if n:                                                              # behind the tag: carry the edge on from above and below it
        a, b = rows.min(), rows.max(); ys = np.r_[max(0, a - 62):a - 16, b + 5:b + 13]; mid = np.arange(a - 16, b + 6); w = np.r_[np.ones(len(ys) - 8), np.full(8, 2.5)]
        edge[mid] = np.polyval(np.polyfit(ys, edge[ys], 2, w=w), mid); edge = ndimage.gaussian_filter1d(edge, 1.5, mode='nearest')
    return t, edge, (rows.min(), rows.max()) if n else None


at = lambda E, y: np.interp(y, np.arange(len(E)), E).astype(np.float32)
small = [cv2.GaussianBlur(cv2.resize(cv2.imread(f), (312, 416), interpolation=cv2.INTER_AREA), (0, 0), 1.5).astype(float) for f in files]
step = np.array([np.abs(b - a).mean() for a, b in zip(small, small[1:])]); path = np.r_[0, np.cumsum(np.clip(step - step.min() * 1.6, 0, None))]; PHI = path / path[-1] * 45
REF = cv2.imread(ref)[W]; TR, ER, (ra, rb) = look(REF); TA = ndimage.binary_erosion(ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(TR, 9), iterations=6)[9:-9, 9:-9]), iterations=1).astype(np.float32)
SPAN = [look(cv2.imread(f)[W])[2] for f in files]; seen = [i for i, s in enumerate(SPAN) if s and i > 2]
TOP, BOTTOM = (np.polyfit(seen, [SPAN[i][j] for i in seen], 3) for j in (0, 1))
print('tag rows', [tuple(map(int, SPAN[i])) for i in seen][::6])


def one(i):
    im = cv2.imread(files[i]); q = im[W].astype(np.float32); t, E, _ = look(q); a, b = (int(round(np.polyval(P, max(i, 3)))) for P in (TOP, BOTTOM)); xs = at(E, yy)
    # 1. cloth back over the old tag: borrowed from just above and just below, along the sleeve's edge
    H = b - a + 20; m = ndimage.binary_dilation(ndimage.binary_closing(t, iterations=5), iterations=5) & (yy > a - 17) & (yy < b + 8); m = m & (i > 0) | (xx > xs - 9) & (yy > a - 17) & (yy < b + 6) & (i > 0)
    k = ((yy - a + 18) / (b - a + 26)).clip(0, 1); near = np.exp(-(xs - xx).clip(0) / 30); G = cv2.GaussianBlur(q, (0, 0), 3)
    def row(im, y):                                                    # that row, slid along with the edge (less so away from it)
        return cv2.remap(im, np.minimum(xx, xs - 7) + near * (at(E, y) - xs), y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    tone = row(G, np.full_like(yy, a - 19)) * (1 - k[..., None]) + row(G, np.full_like(yy, b + 9)) * k[..., None]
    cloth = tone + row(q - G, yy - H).clip(-12, 12); edge = (xs - xx + .5).clip(0, 1)[..., None]; cloth = cloth * edge + bg * (1 - edge)
    al = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]; q = q * (1 - al) + cloth * al
    # 2. the real tag, turned to this angle
    phi = PHI[i]; f = phi / 45; hide = 17 * (1 - f) ** 2; s, sr = .5 + (.28 - .5) * f, .28
    d = xs - xx; az = np.degrees(np.arcsin((1 - (d + hide) / R).clip(-1, 1))) - (45 - phi); dr = R * (1 - np.sin(np.radians(az))); vis = (d > -.5) & (d + hide < 1.9 * R)
    y_ = yy - np.polyval(BOTTOM, max(i, 3)) + rb + sr * dr - s * d; x_ = at(ER, y_) - dr
    A = cv2.remap(TA, x_.astype(np.float32), y_.astype(np.float32), cv2.INTER_LINEAR) * vis * (d + .5).clip(0, 1); art = cv2.remap(REF, x_.astype(np.float32), y_.astype(np.float32), cv2.INTER_CUBIC).astype(np.float32)
    shade = 1 - .22 * np.exp(-d.clip(0) / 7); q = q * (1 - A[..., None]) + art * shade[..., None] * A[..., None]
    im[W] = q.clip(0, 255).round(); cv2.imwrite(os.path.join(out, os.path.basename(files[i])), im, [cv2.IMWRITE_PNG_COMPRESSION, 1])


if __name__ == '__main__':
    print('angles', PHI.round(1).tolist())
    with Pool(4) as p: p.map(one, range(len(files)))
