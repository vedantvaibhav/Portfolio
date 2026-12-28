"""His turning head on the jacket's front view: no new pictures needed.
usage: python3 tools/jacket_rig.py BUSTDIR TAKE.jpg OUTDIR     BUSTDIR: the 79 frames with headphones; TAKE: a front view in the jacket (1752x2336)
Writes head/NNN.webp (head and neck only), body/NN.webp (the jacket swaying from -SWAY to SWAY) and rig.json. Frame size is 977x1500; the body is drawn at BK times that.
"""
import sys, os, json, cv2, numpy as np
from multiprocessing import Pool
from scipy import ndimage
from PIL import Image, ImageFilter
BUST, TAKE, OUT = sys.argv[1:4]; N, W, H = 79, 977, 1500; K, TX, TY = 1.419, 183.525, 101.61; BK = 1.25; POSES = 25; SWAY = 13
smooth = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def skin(rgb):                                                              # warm and saturated, unlike the shirt, the collar and the jacket
    r, g, b = [rgb[..., i].astype(float) for i in range(3)]; return ((r - b) > 34) & (r > 62) & ((r - b) / (r + 1) > .36) & (r > g * 1.22)
def head(job):
    i, edge = job
    a = np.asarray(Image.open(f'{BUST}/{i:03d}.webp').convert('RGBA')).copy(); rgb, al = a[..., :3], a[..., 3]; s = (skin(rgb) & (al > 128)).astype(np.uint8); s[:800] = 0; s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(s); k = 1 + int(np.argmax(st[1:, 4])); neck = cv2.morphologyEx((lab == k).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); ys = np.where(neck.any(1))[0]
    # the shirt starts where the outline suddenly widens below the jaw; above that everything is head
    row = [np.where(al[y] > 128)[0] for y in range(H)]; wd = np.array([len(q) for q in row]); nk = 800 + int(np.argmin(wd[800:960])); lim = nk - 6
    # below the jaw the neck is rebuilt: its own edges carried on and flared into the shoulders, real skin kept where the frame has it
    q = np.where(neck[nk + 14:nk + 26].mean(0) > .5)[0]
    o = np.where(al[lim - 4:lim].min(0) > 128)[0]; near = lambda a, b: int(b) if abs(int(a) - int(b)) < 48 else int(a)      # his outline is the neck's edge, except where the chin hangs past it
    if edge is None: return [nk, int(o.min()) if i < 20 else near(q.min(), o.min()), int(o.max()) if i > 58 else near(q.max(), o.max())]                  # first pass: only measure, so the edges can be evened out over the turn
    l, r = edge; ok = q[(q > l + 9) & (q < r - 9)]
    prof = cv2.GaussianBlur(rgb[nk + 10:nk + 22, ok].astype(np.float32).mean(0)[None], (0, 0), 7)[0]; low = cv2.erode(neck, np.ones((15, 15), np.uint8)); low[:nk + 55] = 0; base = np.median(rgb[low > 0], 0) if low.sum() > 400 else prof.mean(0); edge = 1 - .34 * np.abs(np.linspace(-1, 1, len(prof)))[:, None] ** 3; res = rgb.astype(np.float32); out = al.astype(np.float32); out[lim:] = np.where(neck[lim:] > 0, al[lim:], 0); out[912:] = 0; X = np.arange(W)
    for y in range(lim, H - 300):
        e = 30 * smooth(y, 872, 922) + .1 * max(0, y - 922); L, R = l - e, r + e; u = np.clip((X - L) / (R - L), 0, 1) * (len(prof) - 1); f = smooth(y, 875, 950); pr = prof * (1 - f) + base * edge * f; c = np.stack([np.interp(u, np.arange(len(prof)), pr[:, j]) for j in range(3)], 1); m = np.clip(np.minimum(X - L, R - X) + .5, 0, 1); own = (neck[y] > 0) & (y < 912); res[y] = np.where((own & (m < 1))[:, None], rgb[y], c * (1 - .12 * smooth(y, 900, 1040))); out[y] = np.maximum(out[y], 255 * m)
    k = cv2.erode(neck, np.ones((23, 23), np.uint8)); k = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 9)[..., None]; own = (neck > 0) | ((al > 200) & (rgb.max(-1) > 105) & (np.arange(H)[:, None] < lim + 30)); k = np.maximum(k, own[..., None] * (1 - smooth(np.arange(H), lim + 6, lim + 30))[:, None, None]); k[:lim] = 0; res[lim:] = (rgb * k + res * (1 - k))[lim:]
    Image.fromarray(np.dstack([res.clip(0, 255), out]).astype(np.uint8)).save(f'{OUT}/head/{i:03d}.webp', quality=88, method=4); return [nk, l, r]
# the hole his neck comes through, traced on the take
HOLE = [(725, 1180), (725, 1330), (722, 1355), (712, 1380), (696, 1398), (684, 1404), (680, 1415), (683, 1434), (700, 1464), (722, 1489), (760, 1522), (800, 1539), (840, 1550), (880, 1553), (920, 1552), (960, 1542), (1000, 1521), (1040, 1484), (1060, 1457), (1072, 1434), (1072, 1404), (1062, 1395), (1047, 1378), (1036, 1355), (1030, 1325), (1029, 1180)]
def body():
    A = Image.open(TAKE).convert('RGB'); rgb = np.asarray(A); m = np.zeros((A.height + 2, A.width + 2), np.uint8); cv2.floodFill(rgb.copy(), m, (5, 5), (0, 0, 0), (3,) * 3, (3,) * 3, 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
    cut = cv2.morphologyEx(np.where(m[1:-1, 1:-1] > 0, 0, 255).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    for l, dx in ((True, .31), (False, -.31)):                               # sleeves end above the stitched hem
        z = np.zeros_like(cut); z[1700:, :462] = l; z[1700:, 1292:] = not l; cut = np.where(z > 0, np.minimum(cut, cv2.warpAffine(cut, np.float32([[1, 0, dx * 62], [0, 1, -.95 * 62]]), A.size)), cut)
    big = np.zeros((A.height * 2, A.width * 2), np.uint8); cv2.fillPoly(big, [np.int32(HOLE) * 2], 255, cv2.LINE_AA); hole = cv2.GaussianBlur(cv2.resize(big, A.size, interpolation=cv2.INTER_AREA), (0, 0), 1); cut[:1298] = 0; al = np.minimum(cut, 255 - hole)
    # the inside of the collar and shirt, behind his neck
    back = np.zeros((A.height, A.width, 4), np.float32); yy, xx = np.mgrid[0:A.height, 0:A.width].astype(np.float32); arc = 1292 + 12 * ((xx - 877) / 150) ** 2 + 2.2 * np.maximum(0, abs(xx - 877) - 166); shape = np.clip(yy - arc, 0, 1) * (abs(xx - 877) < 200) * np.clip(1560 - yy, 0, 1)
    rib = 1 + .10 * np.sin((yy - arc) * .75); tone = (.95 - .45 * smooth(yy - arc, 0, 90)) * rib; back[..., :3] = np.array([72, 52, 45]) * tone[..., None]; back[..., 3] = shape * 255; keep = np.zeros_like(cut); keep[1280:1560, 660:1095] = 1; back[..., 3] *= keep
    M = np.float32([[BK / K, 0, -TX * BK / K], [0, BK / K, -TY * BK / K]]); size = (int(W * BK), int(H * BK)); f = np.dstack([rgb, al]).astype(np.float32); f[..., :3] *= f[..., 3:] / 255; f = cv2.warpAffine(f, M, size, flags=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:size[1], 0:size[0]].astype(np.float32); fx, fy = xx / BK, yy / BK; cx = 490
    # how far each bit of cloth stands in front of his spine; the neckline hardly moves, the open front moves most
    bk = cv2.warpAffine(np.dstack([back[..., :3] * back[..., 3:] / 255, back[..., 3]]).astype(np.float32), M, size, flags=cv2.INTER_AREA); q = np.clip(bk[..., 3:], 1, 255); Image.fromarray(np.dstack([bk[..., :3] / q * 255, bk[..., 3]]).clip(0, 255).astype(np.uint8)[int(820 * BK):]).save(f'{OUT}/back.webp', quality=86, method=4)
    depth = 300 * np.sqrt(np.clip(1 - ((fx - cx) / 520) ** 2, 0, 1)) * (.18 + .82 * smooth(fy, 900, 1130))
    for p in range(POSES):
        a = np.radians(-SWAY + 2 * SWAY * p / (POSES - 1)); u = cv2.remap(f, xx + (np.sin(a) * depth * BK).astype(np.float32), yy, cv2.INTER_CUBIC, borderValue=0); q = np.clip(u[..., 3:], 1, 255); c = np.dstack([np.clip(u[..., :3] / q * 255, 0, 255), np.clip(u[..., 3], 0, 255)]).astype(np.uint8); y0 = int(820 * BK); Image.fromarray(c[y0:]).save(f'{OUT}/body/{p:02d}.webp', quality=86, method=4)
    return [0, 820, W, H - 820]
if __name__ == '__main__':
    for d in ('head', 'body'): os.makedirs(f'{OUT}/{d}', exist_ok=True)
    with Pool(4) as po:
        b = po.apply_async(body); raw = np.array(po.map(head, [(i, None) for i in range(N)]), float); nk = raw[:, 0]
        ev = lambda v: ndimage.gaussian_filter1d(ndimage.median_filter(v, 15, mode='nearest'), 3, mode='nearest'); L, R = ev(raw[:, 1]), ev(raw[:, 2]); hd = po.map(head, [(i, (int(round(L[i])), int(round(R[i])))) for i in range(N)]); box = b.get()
    json.dump({'neck': hd, 'body': {'box': box, 'poses': POSES, 'sway': SWAY, 'cx': 490}}, open(f'{OUT}/rig.json', 'w')); print(hd[::13], box)
