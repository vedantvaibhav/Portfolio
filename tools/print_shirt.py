"""Put the chest graphic on pictures of the character in a blank t-shirt.

usage: python3 tools/print_shirt.py BLANK_DIR ART.png OUT_DIR [--size 0.85]

The same clean artwork goes on every view, bent to the chest, so size, place and
pixels match from angle to angle. --size 1 is the full width between the sleeves.
"""
import argparse, shutil
from pathlib import Path
import cv2, numpy as np

SS = 3                                                      # draw this many times larger, then shrink
# Where a full-width print sits on each 1752x2336 picture. left/right: points down
# each side edge of the print as (x, y); mid: where the middle of the art lands.
# In the profiles one side is the outline of the chest and only part of the art shows.
V = {
    '00_front': dict(left=[(577, 1689), (580, 1925), (582, 2158)], right=[(1172, 1688), (1171, 1925), (1169, 2158)], mid=.5, bow=16),
    '01_front34_left': dict(left=[(513, 1677), (497, 1890), (493, 2116)], right=[(1029, 1700), (1005, 1930), (1000, 2167)], mid=.43, bow=16),
    '07_front34_right': dict(left=[(740, 1703), (753, 1940), (760, 2173)], right=[(1250, 1679), (1267, 1900), (1280, 2124)], mid=.57, bow=16),
    '02_profile_left': dict(left=[(660, 1663), (571, 1890), (560, 2127)], right=[(729, 1700), (668, 1925), (660, 2153)], show=(.58, 1)),
    '06_profile_right': dict(left=[(1023, 1697), (1085, 1925), (1086, 2153)], right=[(1094, 1663), (1172, 1890), (1192, 2120)], show=(0, .42)),
}
HEM = .785                                                  # how much of a full-width square print shows above the hem


def curve(pts, v):
    """Point at height v (0 top of the print, 1 bottom of the square)."""
    t = v / HEM; p = np.array(pts, float)
    a = 2 * (t - .5) * (t - 1); b = -4 * t * (t - 1); c = 2 * t * (t - .5)
    x = a * p[0, 0] + b * p[1, 0] + c * p[2, 0]
    return np.where(t > 1, p[2, 0] + (t - 1) * (p[2, 0] - p[1, 0]) * 1.2, x), p[0, 1] + t * (p[2, 1] - p[0, 1])


ap = argparse.ArgumentParser(); ap.add_argument('blank'); ap.add_argument('art'); ap.add_argument('out'); ap.add_argument('--size', type=float, default=.85)
a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
art = cv2.bilateralFilter(cv2.imread(a.art), 7, 18, 5); AH, AW = art.shape[:2]
for f in sorted(Path(a.blank).glob('*.jpg')):
    if f.stem not in V:
        shutil.copy(f, out / f.name); continue
    im = cv2.imread(str(f)).astype(np.float32); v = V[f.stem]
    N = 240; q = np.linspace(0, 1, N); U, W = np.meshgrid(q, q)      # art coordinates
    u = .5 + (U - .5) * a.size; w = .035 + W * a.size                # the same, on a full-width print
    if 'show' in v:
        lo, hi = v['show']; s = (u - lo) / (hi - lo)
        g = s.clip(0) ** 1.6 if lo else 1 - (1 - s).clip(0) ** 1.6
        g = np.where((s < 0) | (s > 1), np.nan, g); bow = 0
    else:
        g = u + 4 * (v['mid'] - .5) * u * (1 - u); bow = v['bow']
    lx, ly = curve(v['left'], w); rx, ry = curve(v['right'], w)
    X = lx + (rx - lx) * g; Y = ly + (ry - ly) * np.nan_to_num(g) + bow * w * 4 * np.nan_to_num(g) * (1 - np.nan_to_num(g))
    H, Wd = im.shape[:2]; y0, x0, y1, x1 = 1600, 440, 2300, 1340
    big = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS, 3), np.float32); cov = np.zeros(big.shape[:2], np.float32)
    P = np.dstack([(X - x0) * SS, (Y - y0) * SS]).astype(np.float32)
    A = np.dstack([U * AW, W * AH]).astype(np.float32)
    for i in range(0, N - 1, 6):                                     # small patches, each nearly flat
        for j in range(0, N - 1, 6):
            k, l = min(i + 6, N - 1), min(j + 6, N - 1)
            d = np.float32([P[i, j], P[i, l], P[k, l], P[k, j]]); src = np.float32([A[i, j], A[i, l], A[k, l], A[k, j]])
            if np.isnan(d).any(): continue
            bx, by = np.floor(d.min(0)).astype(int) - 2; ex, ey = np.ceil(d.max(0)).astype(int) + 3
            bx, by = max(bx, 0), max(by, 0); ex, ey = min(ex, big.shape[1]), min(ey, big.shape[0])
            if ex - bx < 3 or ey - by < 3: continue
            o = np.float32([bx, by]); M = cv2.getPerspectiveTransform(src, d - o)
            t = cv2.warpPerspective(art, M, (ex - bx, ey - by), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            m = np.zeros((ey - by, ex - bx), np.uint8); cv2.fillConvexPoly(m, np.round((d - o) * 16).astype(np.int32), 1, shift=4)
            z = m > 0; big[by:ey, bx:ex][z] = t[z]; cov[by:ey, bx:ex][z] = 1
    al = cv2.resize(cov, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    pr = cv2.resize(big * cov[..., None], (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / np.maximum(al, 1e-3)[..., None]
    sub = im[y0:y1, x0:x1]
    # stay on the figure
    bg = np.median(im[:40].reshape(-1, 3), 0); fig = (np.abs(cv2.GaussianBlur(im, (0, 0), 1) - bg).max(2) > 26).astype(np.uint8)
    fig = cv2.morphologyEx(fig, cv2.MORPH_CLOSE, np.ones((9, 9))); fig = cv2.GaussianBlur(cv2.erode(fig, np.ones((3, 3))).astype(np.float32), (0, 0), 1.1)[y0:y1, x0:x1]
    al = al * fig
    # the shirt's own soft light, without its weave
    lum = cv2.GaussianBlur(sub.mean(2) * fig, (0, 0), 14) / np.maximum(cv2.GaussianBlur(fig, (0, 0), 14), .05)
    sh = (lum / np.median(lum[al > .9])) ** .38
    pr = np.clip((pr * .84 + 7) * sh.clip(.72, 1.14)[..., None], 0, 250)
    im[y0:y1, x0:x1] = sub * (1 - al[..., None]) + pr * al[..., None]
    cv2.imwrite(str(out / f.name), im.round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f.stem, 'print %d px wide' % np.nanmax(X[0] - np.nanmin(X[0])))
