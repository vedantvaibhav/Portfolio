"""Bakes the headphones into his frames and crops the player's layers for previews/walkman.
usage: python3 tools/pack_walkman.py SEQDIR HEADPHONES WALKMAN OUTDIR [bust|player|all]     SEQDIR holds manifest.json and bust/
"""
import sys, os, json, glob, math, shutil
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter, ImageChops
from scipy import ndimage
SEQ, HP, WM, OUT = sys.argv[1:5]; WHAT = sys.argv[5] if len(sys.argv) > 5 else 'all'; os.makedirs(f'{OUT}/bust', exist_ok=True)
m = json.load(open(f'{SEQ}/manifest.json'))['sets']['bust']; N = m['count']

def bake(i):
    him = Image.open(f'{SEQ}/bust/{i:03d}.webp').convert('RGBA'); A = np.asarray(him).astype(float)
    def layer(n): c = Image.new('RGBA', him.size); c.alpha_composite(Image.open(f'{HP}/{n}_{i:03d}.png').convert('RGBA')); return c
    front, back = layer('front'), np.asarray(layer('back')).copy()
    inside = ndimage.binary_fill_holes(A[..., 3] > 8); back[inside & (A[..., 3] < 8)] = 0          # keep the eye openings open
    sh = np.asarray(ImageChops.offset(front.getchannel('A').filter(ImageFilter.GaussianBlur(16)), 4, 14)) / 255. * (np.arange(him.height) > 300)[:, None]
    A[..., :3] *= 1 - .42 * sh[..., None]; out = Image.fromarray(back); out.alpha_composite(Image.fromarray(A.astype(np.uint8))); out.alpha_composite(front)
    out.save(f'{OUT}/bust/{i:03d}.webp', quality=82, method=4)

scene = json.load(open(f'{OUT}/scene.json')) if os.path.exists(f'{OUT}/scene.json') else {}
if WHAT in ('bust', 'all'):
    with ThreadPoolExecutor(3) as ex: list(ex.map(bake, range(N)))
    shutil.copy(f'{SEQ}/bust/eyes.webp', f'{OUT}/eyes.webp')
    pads = []                                                            # the pad on the right of the picture, where the cord starts
    for i in range(N):
        a = np.asarray(Image.open(f'{HP}/front_{i:03d}.png').convert('RGBA')).astype(int); ang = -90 + i * 180 / (N - 1)
        orange = (a[..., 3] > 200) & (a[..., 0] > 150) & (a[..., 0] - a[..., 2] > 90); lab, n = ndimage.label(ndimage.binary_closing(orange, iterations=3))
        xs = [(ndimage.center_of_mass(lab == k)[1], np.where((lab == k).any(1))[0].max()) for k in range(1, n + 1) if (lab == k).sum() > 250]
        pads.append([*max(xs), ang] if xs else None)
    # the far pad is out of sight on the dog's side: slide it round behind his head to where the near pad is
    good = [i for i in range(N) if pads[i] and pads[i][2] > -20]
    X = np.interp(range(N), good, [pads[i][0] for i in good]); back = np.array([min(1, max(0, (-20 - (-90 + i * 180 / (N - 1))) / 45)) for i in range(N)]); X = X + (440 - X) * back; Y = np.interp(range(N), good, [pads[i][1] for i in good]); X, Y = (ndimage.gaussian_filter1d(v, 1.2, mode='nearest') for v in (X, Y))
    scene['bust'] = {k: m[k] for k in ('count', 'w', 'h', 'head', 'eyes')} | {'pads': [[round(float(x), 1), round(float(y) - 8, 1), int(-90 + i * 180 / (N - 1) > 22)] for i, (x, y) in enumerate(zip(X, Y))]}
if WHAT in ('player', 'all'):
    L = {os.path.basename(f)[:-4]: Image.open(f).convert('RGBA') for f in glob.glob(f'{WM}/*.png') if 'label' not in f}; S = L['body'].size
    k = Image.new('L', S); k.paste(L['body'].getchannel('A').point(lambda v: v * 130 // 255), (10, 34)); a = k.filter(ImageFilter.GaussianBlur(26)); sh = Image.new('RGBA', S, (22, 18, 40, 0)); sh.putalpha(a); L['shadow'] = sh
    tb = [L[n].getbbox() for n in L if n.startswith('tape_')]; tb = (min(b[0] for b in tb), min(b[1] for b in tb), max(b[2] for b in tb), max(b[3] for b in tb)); layers = {}
    for n, im in L.items():
        b = tb if n.startswith('tape_') else im.getbbox()
        im.crop(b).save(f'{OUT}/{n}.webp', quality=86, method=6)
        if not n.startswith('tape_'): layers[n] = [b[0] - (200 if n in ('door_5', 'door_6', 'door_7') else 0), b[1], b[2] - b[0], b[3] - b[1]]
        else: layers[n] = [tb[0], tb[1], tb[2] - tb[0], tb[3] - tb[1]]
    bb = layers['body']; a = np.asarray(L['body'])[..., 3]; right = np.where(a.any(0))[0].max(); rows = np.where(a[:, right - 3] > 128)[0]
    scene['player'] = {'size': S, 'tape': layers['tape_motion'], 'body': bb, 'jack': [int(right), int(rows.mean())], 'layers': layers}
json.dump(scene, open(f'{OUT}/scene.json', 'w'), separators=(',', ':')); print(sorted(scene), scene.get('player', {}).get('jack'), [p for p in scene['bust']['pads'][::13]] if 'bust' in scene else '')
