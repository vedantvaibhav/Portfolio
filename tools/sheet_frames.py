"""Lift each view out of the turnaround sheet as a clean start/end picture for video.

usage: python3 tools/sheet_frames.py [SHEET.jpg] [OUT_DIR]

Each figure is separated whole (sleeves included, no slivers of its neighbours),
placed on the flat backdrop and centred on the shirt, so the character turns in
place from one picture to the next. Output is 3:4, one PNG per view, in sheet
order (45 degrees apart).
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sheet = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, 'character-sheet/v3/turnaround.jpg')
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'character-sheet/v3/frames')
W, H = 1350, 1800
NAMES = ['front', 'front34_left', 'profile_left', 'back34_left', 'back', 'back34_right', 'profile_right', 'front34_right']

im = np.asarray(Image.open(sheet).convert('RGB')).astype(float)
bg = np.median(im[:60].reshape(-1, 3), 0)
solid = ndimage.binary_fill_holes(np.abs(im - bg).max(2) > 26)
solid = ndimage.binary_opening(solid, iterations=2)
lab, n = ndimage.label(solid)
sizes = ndimage.sum(solid, lab, range(1, n + 1))
ids = [i + 1 for i in np.where(sizes > 100000)[0]]
boxes = ndimage.find_objects(lab)
ids.sort(key=lambda i: boxes[i - 1][1].start)
print(f'{len(ids)} figures, backdrop {bg.round()}')
# name figures by where their centre falls; a wide blob is several that overlap in the sheet
centres = np.array([577, 1488, 2237, 2913, 3577, 4261, 4933, 5649]) * im.shape[1] / 6122
jobs = []
for i in ids:
    x = boxes[i - 1][1]
    inside = [k for k, c in enumerate(centres) if x.start < c < x.stop]
    if len(inside) == 1: jobs.append((inside[0], i))
    else: print('skipped, they overlap in the sheet:', ', '.join(NAMES[k] for k in inside))

os.makedirs(out, exist_ok=True)
top = min(boxes[i - 1][0].start for i in ids); bottom = max(boxes[i - 1][0].stop for i in ids)
y0 = (top + bottom) // 2 - H // 2                        # one shared height line
for k, i in jobs:
    name = NAMES[k]
    m = lab == i
    ys, xs = boxes[i - 1]
    low = m[int(ys.start + 0.7 * (ys.stop - ys.start)):ys.stop]
    cols = np.where(low.any(0))[0]
    x0 = int((cols.min() + cols.max()) / 2) - W // 2     # centred on the shirt
    # keep a little of the real edge, then fade to the flat backdrop
    a = np.clip(ndimage.gaussian_filter(ndimage.binary_dilation(m, iterations=3).astype(float), 1.5), 0, 1)
    yy = np.clip(np.arange(y0, y0 + H), 0, im.shape[0] - 1); xx = np.arange(x0, x0 + W)
    ok = (xx >= 0) & (xx < im.shape[1]); xc = np.clip(xx, 0, im.shape[1] - 1)
    al = (a[np.ix_(yy, xc)] * ok)[..., None]
    pic = im[np.ix_(yy, xc)] * al + bg * (1 - al)
    p = os.path.join(out, f'{k:02d}_{name}.png')
    Image.fromarray(pic.round().astype('uint8')).save(p)
    print(name, 'x', xs.start, xs.stop, 'y', ys.start, ys.stop)
