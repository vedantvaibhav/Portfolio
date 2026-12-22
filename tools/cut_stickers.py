"""Cut a sheet of stickers on a flat grey backdrop into separate transparent PNGs.

usage: python3 tools/cut_stickers.py SHEET.jpg OUT_DIR name1 name2 ...   (left to right, top to bottom; "-" skips one)
"""
import sys
from pathlib import Path
import cv2, numpy as np

im = cv2.imread(sys.argv[1]); out = Path(sys.argv[2]); names = sys.argv[3:]; out.mkdir(parents=True, exist_ok=True)
# the white die-cut border is what separates a sticker from the backdrop
white = (im.min(2) > 215).astype(np.uint8)
white = cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((5, 5)))
cs = [c for c in cv2.findContours(white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if cv2.contourArea(c) > 12000]
b = [cv2.boundingRect(c) for c in cs]; o = sorted(range(len(b)), key=lambda i: b[i][1] + b[i][3] / 2)
rows = [[o[0]]]
for i in o[1:]:
    p = rows[-1][-1]
    (rows[-1].append(i) if b[i][1] + b[i][3] / 2 - (b[p][1] + b[p][3] / 2) < 120 else rows.append([i]))
o = [i for r in rows for i in sorted(r, key=lambda i: b[i][0])]
assert len(o) == len(names), f'found {len(o)} stickers, got {len(names)} names'
for i, n in zip(o, names):
    if n == '-': continue
    m = cv2.drawContours(np.zeros(im.shape[:2], np.uint8), cs, i, 255, -1)
    a = cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3))), (0, 0), 1.3)
    rgb = im.copy(); rgb[cv2.erode(m, np.ones((5, 5))) == 0] = 255
    x, y, w, h = b[i]; s = (slice(max(y - 6, 0), y + h + 6), slice(max(x - 6, 0), x + w + 6))
    cv2.imwrite(str(out / f'{n}.png'), np.dstack([rgb, a])[s]); print(n, w, h)
