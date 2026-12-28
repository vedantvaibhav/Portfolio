"""Bakes the headphones into his frames and crops the player's layers for previews/walkman.
usage: python3 tools/pack_walkman.py SEQDIR HEADPHONES WALKMAN OUTDIR [bust|player|record|hold|all] [TURNTABLE SLEEVES | HAND POCKET]
SEQDIR holds manifest.json and bust/; TURNTABLE and SLEEVES are the folders tools/turntable.py and tools/sleeves.cjs wrote (for record);
HAND and POCKET are those of tools/hand.py and tools/pocket.py (for hold)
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
if WHAT == 'record':
    TT, SL = sys.argv[6:8]; near = []                                    # the pad on the left of the picture, for a cord that runs to his right hand side
    for i in range(N):
        a = np.asarray(Image.open(f'{HP}/front_{i:03d}.png').convert('RGBA')).astype(int); lab, n = ndimage.label(ndimage.binary_closing((a[..., 3] > 200) & (a[..., 0] > 150) & (a[..., 0] - a[..., 2] > 90), iterations=3))
        xs = [(ndimage.center_of_mass(lab == k)[1], np.where((lab == k).any(1))[0].max()) for k in range(1, n + 1) if (lab == k).sum() > 250]; near.append(min(xs) if xs else None)
    ang = np.array([-90 + i * 180 / (N - 1) for i in range(N)]); good = [i for i in range(N) if near[i] and ang[i] < 20]; X, Y = (np.interp(range(N), good, [near[i][j] for i in good]) for j in (0, 1)); X = X + (543 - X) * np.clip((ang - 20) / 45, 0, 1)
    scene['bust']['padsL'] = [[round(float(x), 1), round(float(y) - 8, 1)] for x, y in zip(ndimage.gaussian_filter1d(X, 1.2, mode='nearest'), ndimage.gaussian_filter1d(Y, 1.2, mode='nearest'))]
    def crop(im, name): b = im.getbbox(); im.crop(b).save(f'{OUT}/{name}.webp', quality=86, method=6); return [b[0], b[1], b[2] - b[0], b[3] - b[1]]
    def shade(im, dx, dy, blur, a): k = Image.new('L', im.size); k.paste(im.getchannel('A').point(lambda v: int(v * a)), (dx, dy)); s = Image.new('RGBA', im.size, (22, 18, 40, 0)); s.putalpha(k.filter(ImageFilter.GaussianBlur(blur))); return s
    deck = Image.open(f'{TT}/deck.png').convert('RGBA'); big = lambda im: (lambda c: (c.paste(im, (0, 0)), c)[1])(Image.new('RGBA', (im.width, im.height + 60)))
    L = {'deck': crop(deck, 'deck'), 'deck_shadow': crop(shade(big(deck), 6, 34, 24, .5), 'deck_shadow')}
    for i in range(6): im = Image.open(f'{TT}/arm_{i}.png').convert('RGBA'); L[f'arm_{i}'] = crop(im, f'arm_{i}'); L[f'armsh_{i}'] = crop(shade(im, 9, 20 if i in (0, 5) else 34, 6, .42), f'armsh_{i}')
    C = {n: crop(Image.open(f'{TT}/{n}.png').convert('RGBA'), n) for n in ('crate_back', 'crate_front')}
    for f in glob.glob(f'{SL}/*.png'): im = Image.open(f).convert('RGBA'); n = os.path.basename(f)[:-4]; (im.convert('RGB').resize((640, 640), Image.LANCZOS) if n.startswith('sleeve') else im.resize((300, 300), Image.LANCZOS)).save(f'{OUT}/{n}.webp', quality=88, method=6)
    # the record: grooves, track gaps, and the bow-tie sheen that stays put while it turns
    n = 900; y, x = np.mgrid[:n, :n] * 2. / (n - 1) - 1; r = np.hypot(x, y); th = np.arctan2(y, x); rng = np.random.default_rng(3); g = ndimage.gaussian_filter1d(rng.normal(size=1400), .7); g = np.interp(r, np.linspace(0, 1.42, 1400), g)
    sheen = sum(a * np.exp(-((np.angle(np.exp(1j * (th - c)))) / w) ** 2) for a, c, w in ((.42, -2.2, .20), (.42, .94, .20), (.16, -1.2, .30), (.16, 1.94, .30)))
    v = .055 + .012 * g + sheen * (.72 + .30 * g) * np.clip((r - .36) / .1, 0, 1) * np.clip((.985 - r) / .03, 0, 1)
    for q in (.40, .56, .74, .955): v = np.where(abs(r - q) < .006, v * .35 + .02, v)
    v = np.where(r > .975, .13 + .2 * np.exp(-((th + 2.2) / .5) ** 2), v); rgb = np.stack([v * .98, v * .98, v * 1.06], -1).clip(0, 1); al = np.clip((1 - r) * n / 2, 0, 1)
    Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8)).save(f'{OUT}/disc.webp', quality=90, method=6)
    im = Image.open(f'{OUT}/tape_motion.webp').convert('RGBA'); c = Image.new('RGBA', (im.width + 120, im.height + 120)); c.paste(im, (60, 60)); shade(c, 0, 0, 16, .5).save(f'{OUT}/tape_shadow.webp', quality=80)
    scene['record'] = json.load(open(f'{TT}/turntable.json')) | {'size': list(deck.size), 'layers': L, 'crate': {'size': [900, 420], **C}}
if WHAT == 'hold':
    HD, PK = sys.argv[6:8]; h = Image.open(f'{HD}/hand.png').convert('RGBA'); b = h.getbbox(); h.crop(b).save(f'{OUT}/hand.webp', quality=88, method=6)
    body = Image.new('L', h.size); body.paste(Image.open(f'{WM}/body.png').convert('RGBA').getchannel('A'), (0, 100)); k = Image.new('L', h.size); k.paste(h.getchannel('A').point(lambda v: v * 120 // 255), (-16, 26))
    a = ImageChops.multiply(k.filter(ImageFilter.GaussianBlur(15)), body); s = Image.new('RGBA', h.size, (60, 24, 12, 0)); s.putalpha(a); c = a.getbbox(); s.crop(c).save(f'{OUT}/hand_shadow.webp', quality=80, method=6)
    at = lambda q: [q[0], q[1] - 100, q[2] - q[0], q[3] - q[1]]
    # the pocket rides just outside the left edge of the shirt's graphic, which is measured in every frame
    E, T = [], []
    for i in range(N):
        g = np.asarray(Image.open(f'{SEQ}/bust/{i:03d}.webp').convert('RGBA')).astype(int)[1080:1465]; q = ndimage.binary_opening((g[..., 3] > 200) & (g[..., :3].max(-1) > 125), iterations=3); lab, n = ndimage.label(ndimage.binary_closing(q, iterations=10)); q = lab == 1 + int(np.argmax(ndimage.sum(q, lab, range(1, n + 1)))); ys, xs = np.where(q)
        E.append(min(xs[(ys >= a0) & (ys < a0 + 50)].min(initial=9999) for a0 in (60, 280))); T.append(ys.min() + 1080)
    E, T = ndimage.gaussian_filter1d(np.array(E, float), 1.5, mode='nearest'), ndimage.gaussian_filter1d(np.array(T, float), 2, mode='nearest'); CW, CH, CX0, CY0 = 230, 320, 115, 30; M = len(glob.glob(f'{PK}/pocket_*.png')); sheet = Image.new('RGBA', (CW * 9, CH * -(-M // 9)))
    for i in range(M): sheet.paste(Image.open(f'{PK}/pocket_{i:03d}.png').convert('RGBA').crop((CX0, CY0, CX0 + CW, CY0 + CH)), (i % 9 * CW, i // 9 * CH))
    sheet.save(f'{OUT}/pocket.webp', quality=88, method=6); yaw = np.radians(-90 + np.arange(N) * 180 / (N - 1) + 20)
    scene['hold'] = {'hand': at(b), 'hand_shadow': at(c), 'pocket': {'cell': [CW, CH], 'cols': 9, 'count': M, 'mid': [230 - CX0, 230 - CY0], 'at': [[round(float(E[i] - 32 * np.cos(yaw[i])), 1), round(float(T[i] + 70), 1)] for i in range(N)]}}
json.dump(scene, open(f'{OUT}/scene.json', 'w'), separators=(',', ':')); print(sorted(scene), scene.get('player', {}).get('jack'), [p for p in scene['bust']['pads'][::13]] if 'bust' in scene else '')
