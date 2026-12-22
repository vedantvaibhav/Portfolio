"""Lay the eight views out as one character sheet.

usage: python3 tools/make_sheet.py character-sheet/v4/views OUT.jpg

Every view is scaled and shifted so the top of the hair and the bottom of the
bust sit on the same two lines, on one flat backdrop. The aligned pictures are
also written to VIEWS/../frames (1350x1800 PNG): those are what the video clips
start and end on.
"""
import sys
from pathlib import Path
import cv2, numpy as np

VIEWS = ['00_front', '01_front34_left', '02_profile_left', '03_back34_left',
         '04_back', '05_back34_right', '06_profile_right', '07_front34_right']
W, H, TOP, BOTTOM = 1350, 1800, 125, 1672                   # frame size, hair line, bust line
BG = np.array([210, 217, 222], np.float32)                  # #DED9D2, BGR


def cut(im):
    """Soft mask of the figure on its plain backdrop."""
    f = cv2.GaussianBlur(im, (0, 0), 1.2).astype(np.float32)
    edge = np.concatenate([f[:30].reshape(-1, 3), f[:, :30].reshape(-1, 3), f[:, -30:].reshape(-1, 3)])
    d = np.abs(f - np.median(edge, 0)).max(2)
    m = (d > 16).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    c, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = cv2.drawContours(np.zeros_like(m), c, -1, 1, -1)
    # gaps in the fringe show the backdrop too (only looked for above the eyes: teeth, eyes and print are pale)
    top = np.where(m.any(1))[0][0]; hole = ((d < 14) & (m > 0)).astype(np.uint8); hole[top + int(.2 * (len(m) - top)):] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(hole)
    for i in range(1, n):
        if st[i, 4] > 150: m[cv2.dilate((lab == i).astype(np.uint8), np.ones((5, 5))) > 0] = 0
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.4)


src, out = Path(sys.argv[1]), Path(sys.argv[2])
frames = src.parent / 'frames'; frames.mkdir(parents=True, exist_ok=True)
sheet = np.empty((H // 2, W // 2 * len(VIEWS) * 7 // 10, 3), np.uint8); sheet[:] = BG
for i, v in enumerate(VIEWS):
    im = cv2.imread(str(next(src.glob(v + '.*'))))
    m = cut(im); ys, xs = np.where(m > .5)
    s = (BOTTOM - TOP) / (ys.max() - ys.min())
    cx = (xs[ys > ys.max() - .3 * np.ptp(ys)].min() + xs[ys > ys.max() - .3 * np.ptp(ys)].max()) / 2
    M = np.float32([[s, 0, W / 2 - s * cx], [0, s, TOP - s * ys.min()]])
    kw = dict(flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    a = cv2.warpAffine(m, M, (W, H), **kw)[..., None].clip(0, 1)
    p = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REPLICATE, **kw).astype(np.float32)
    f = (p * a + BG * (1 - a)).round().astype(np.uint8)
    cv2.imwrite(str(frames / f'{v}.png'), f)
    print(v, im.shape[1::-1], 'scale %.3f' % s, 'width', round(np.ptp(xs) * s))
    t = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); k = W * 7 // 20
    o = (W // 2 - k) // 2; sheet[:, i * k:(i + 1) * k] = np.minimum(sheet[:, i * k:(i + 1) * k], t[:, o:o + k])
    for side, x0 in ((slice(0, o), i * k - o), (slice(o + k, None), (i + 1) * k)):   # sleeves that reach past the column
        part = t[:, side]
        if 0 <= x0 and x0 + part.shape[1] <= sheet.shape[1]:
            sheet[:, x0:x0 + part.shape[1]] = np.minimum(sheet[:, x0:x0 + part.shape[1]], part)
sheet = cv2.copyMakeBorder(sheet, 0, 0, 70, 70, cv2.BORDER_CONSTANT, value=BG.tolist())
cv2.imwrite(str(out), sheet, [cv2.IMWRITE_JPEG_QUALITY, 93])
