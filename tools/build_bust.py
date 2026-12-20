"""Build the layered clay bust for the site from one front-view render.

Inputs (full-size, kept out of the repo): the render and its background-removed cut-out.
Outputs into assets/bust/: head.webp, body.webp, iris-*.png, eye-*-mask.png,
eye-*-shade.png and layout.json (all coordinates in output pixels).
"""
import json, os, sys
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

SRC, CUT, CFG, OUT = sys.argv[1:5]
os.makedirs(OUT, exist_ok=True)

# ---- per-render settings (full-res pixel coords), see tools/bust.json ----
C = json.load(open(CFG))
CROP = tuple(C['crop'])                 # x0, y0, x1, y1
SCALE = C.get('scale', 0.6)
EYE_BOXES = C['eye_boxes']              # search boxes for each eye
EARRINGS = C['earrings']                # rough centre of each stud
JAW = C['jaw']                          # left corner, chin, right corner
NECK_X = C['neck_x']
SMOOTH = C.get('smooth', 0.85)          # how much to smooth the skin (0-1)
SCLERA = np.array([236, 231, 220], np.float32)

src = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
alpha = np.asarray(Image.open(CUT))[..., 3].astype(np.float32) / 255
H, W = alpha.shape
mx, mn = src.max(-1), src.min(-1)
sat = (mx - mn) / (mx + 1e-6)
yy, xx = np.mgrid[:H, :W]
rgb = src.copy()

# ---- 1. smooth the skin (keep edges, lose fine wrinkles) ----
hsv = cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hue = hsv[..., 0]
skin = (alpha > .5) & (hue >= 3) & (hue <= 22) & (sat > .28) & (mx > 70) & (yy < JAW[1][1] + 300)
skin = ndimage.binary_opening(skin, iterations=2)
sm = cv2.edgePreservingFilter(src.astype(np.uint8), flags=cv2.RECURS_FILTER, sigma_s=60, sigma_r=0.18).astype(np.float32)
sm = cv2.bilateralFilter(sm, 9, 20, 9)
w = ndimage.gaussian_filter(skin.astype(np.float32), 6)[..., None] * SMOOTH
rgb = rgb * (1 - w) + sm * w

# ---- 2. eyes: opening mask, iris sprite, painted-in whites ----
layout = {'eyes': {}, 'earrings': {}}
eye_masks = {}
for k, (x0, y0, x1, y1) in EYE_BOXES.items():
    sub = (slice(y0, y1), slice(x0, x1))
    scl = (mx[sub] > 165) & (sat[sub] < .2)
    lab, n = ndimage.label(scl); s = ndimage.sum(scl, lab, range(1, n + 1))
    comp = lab == (np.argmax(s) + 1)
    hull = cv2.convexHull(np.argwhere(comp)[:, ::-1].astype(np.int32))
    m = np.zeros(comp.shape, np.uint8); cv2.fillPoly(m, [hull], 1)
    full = np.zeros((H, W), bool); full[sub] = m > 0
    full = ndimage.binary_dilation(full, iterations=3)
    iris = full[sub] & ~scl & (mx[sub] < 160)
    iris = ndimage.binary_opening(iris, iterations=3)
    lab, n = ndimage.label(iris); s = ndimage.sum(iris, lab, range(1, n + 1)); iris = lab == (np.argmax(s) + 1)
    iy, ix = np.nonzero(iris)
    cx, cy = ix.mean() + x0, iy.mean() + y0
    r = (ix.max() - ix.min() + iy.max() - iy.min()) / 4 + 1
    eye_masks[k] = full
    # iris sprite, straight from the render (fully visible here)
    R = int(np.ceil(r)) + 2
    patch = src[int(cy) - R:int(cy) + R, int(cx) - R:int(cx) + R]
    py, px = np.mgrid[:2 * R, :2 * R]
    d = np.hypot(px + int(cx) - R - cx, py + int(cy) - R - cy)
    a = np.clip(r - 1.5 - d, 0, 1)
    spr = np.dstack([patch, a * 255]).astype(np.uint8)
    spr = Image.fromarray(spr).resize((round(2 * R * SCALE),) * 2, Image.LANCZOS)
    spr.save(OUT + f'iris-{k}.png')
    # paint the eye white under everything
    ring = ndimage.binary_dilation(full, iterations=4) & ~full
    rgb[ring] = rgb[ring] * 0.55 + np.array([70, 40, 30]) * 0.45
    rgb[full] = SCLERA
    # mask + shading overlay, cropped to the eye
    ys, xs = np.nonzero(full)
    bx0, by0, bx1, by1 = xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5
    mf = ndimage.gaussian_filter(full.astype(np.float32), 1.5)[by0:by1, bx0:bx1]
    mm = (np.clip(mf * 1.5 - .25, 0, 1) * 255).astype(np.uint8)
    sub_m = full[by0:by1, bx0:bx1]
    h_, w_ = sub_m.shape
    top = np.full(sub_m.shape, 1e9, np.float32); bot = top.copy()
    for x in range(w_):
        c = np.nonzero(sub_m[:, x])[0]
        if len(c):
            top[:, x] = np.arange(h_) - c.min(); bot[:, x] = c.max() - np.arange(h_)
    nx = np.abs((np.arange(w_) - w_ / 2) / (w_ / 2))[None, :]
    sa = .55 * np.exp(-np.clip(top, 0, None) / 22) + .30 * nx ** 3 + .18 * np.exp(-np.clip(bot, 0, None) / 10)
    sa = np.clip(sa, 0, .8)
    shade = np.zeros((h_, w_, 4), np.uint8); shade[..., :3] = (70, 42, 30); shade[..., 3] = sa * 255
    sz = (round(w_ * SCALE), round(h_ * SCALE))
    Image.fromarray(np.dstack([np.full_like(mm, 255)] * 3 + [mm])).resize(sz, Image.LANCZOS).save(OUT + f'eye-{k}-mask.png')
    Image.fromarray(shade).resize(sz, Image.LANCZOS).save(OUT + f'eye-{k}-shade.png')
    X0, Y0 = CROP[:2]
    S = lambda v: round(v * SCALE, 2)
    layout['eyes'][k] = {
        'box': [S(bx0 - X0), S(by0 - Y0), S(bx1 - bx0), S(by1 - by0)],
        'iris': [S(int(cx) - R - X0), S(int(cy) - R - Y0), S(2 * R), S(2 * R)],
    }

# ---- 3. shinier earrings ----
for k, (ex, ey) in EARRINGS.items():
    sub = (slice(ey - 90, ey + 90), slice(ex - 90, ex + 90))
    m = (sat[sub] < .2) & (alpha[sub] > .5) & (mx[sub] > 60)
    lab, n = ndimage.label(m)
    if n:
        s = ndimage.sum(m, lab, range(1, n + 1)); m = lab == (np.argmax(s) + 1)
    ys, xs = np.nonzero(m)
    cxe, cye = xs.mean() + ex - 90, ys.mean() + ey - 90
    re = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2
    patch = rgb[sub]
    lum = patch.mean(-1, keepdims=True)
    boosted = np.clip((lum - 110) * 1.8 + 150, 0, 255) * np.array([.97, .99, 1.03])
    mf = ndimage.gaussian_filter(m.astype(np.float32), 1.2)[..., None]
    patch = patch * (1 - mf) + boosted * mf
    # specular hot spot, upper-left of the ball
    py, px = np.mgrid[sub]
    d = np.hypot(px - (cxe - re * .32), py - (cye - re * .35))
    spec = np.exp(-(d / (re * .22)) ** 2)[..., None] * mf
    patch = patch * (1 - spec) + 255 * spec
    rgb[sub] = patch
    layout['earrings'][k] = [round((cxe - CROP[0]) * SCALE, 2), round((cye - CROP[1]) * SCALE, 2), round(re * SCALE, 2)]

# ---- 4. split head / body along the jaw ----
(lx, ly), (chx, chy), (rx, ry) = JAW
t = np.clip((xx - lx) / (rx - lx), 0, 1)
jaw_y = np.where((xx >= lx) & (xx <= rx), ly + (chy - ly) * 4 * t * (1 - t), ly)
head_a = alpha * np.clip((jaw_y - yy) / 24 + .5, 0, 1)
keep = ((yy > ly) | ((xx > NECK_X[0]) & (xx < NECK_X[1]) & (yy > ly - 160))).astype(np.float32)
body_a = alpha * ndimage.gaussian_filter(keep, 4)

def save(a, name):
    im = np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(im).crop(CROP)
    im = im.resize((round(im.width * SCALE), round(im.height * SCALE)), Image.LANCZOS)
    im.save(OUT + name + '.webp', quality=86, method=6)
    return im.size

size = save(head_a, 'head'); save(body_a, 'body')
layout['size'] = list(size)
for k in ('slots', 'shots'):
    if k in C: layout[k] = C[k]
js = json.dumps(layout, indent=1, default=float)
open(OUT + 'layout.json', 'w').write(js)
open(OUT + 'layout.js', 'w').write('window.BUST_LAYOUT = ' + js + ';\n')
print(json.dumps(layout))
