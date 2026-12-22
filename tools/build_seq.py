"""Turn a turntable video (or a folder of angle images) into web frames.

  python3 tools/build_seq.py SET SOURCE [--turn 360|180] [--frames 72] [--size 1200]

SET     name of the frame set, e.g. bust or close
SOURCE  an .mp4/.mov turntable (rotating to his left: front -> his left
        profile -> back ...), or a folder of images sorted by angle
--turn  how far the source turns over its length (360 = full turn; 180 =
        front to back, the player mirrors it for the other side)
--frames how many frames to keep (evenly over the turn)

Writes assets/seq/SET/000.webp ... with the background removed, every frame
cropped by the same box, and records the set in assets/seq/manifest.json,
including where the head sits in the frame (so the player can line up two
sets, e.g. when it cross-fades from the bust to the close-up).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, glob
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('set'); ap.add_argument('source')
ap.add_argument('--turn', type=float, default=360)
ap.add_argument('--frames', type=int, default=72)
ap.add_argument('--size', type=int, default=1200, help='output height in px')
ap.add_argument('--fade-bottom', type=float, default=0, help='fade the bottom N (0-1) of each frame out, for sets cut off by the frame edge')
ap.add_argument('--quality', type=int, default=82)
ap.add_argument('--front', type=int, default=0, help='which frame faces the front (the head is measured there)')
a = ap.parse_args()

root = os.path.join(os.path.dirname(__file__), '..', 'assets', 'seq')
out = os.path.join(root, a.set)
tmp = tempfile.mkdtemp()

# ---- 1. source frames ----
if os.path.isdir(a.source):
    src = sorted(f for f in glob.glob(os.path.join(a.source, '*')) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')))
    pick = src if len(src) <= a.frames else [src[round(i * (len(src) - 1) / (a.frames - 1))] for i in range(a.frames)]
    full = a.turn == 360 and len(pick) > 1  # images: last one is not a repeat of the first
else:
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', a.source, os.path.join(tmp, '%05d.png')], check=True)
    allf = sorted(glob.glob(os.path.join(tmp, '*.png')))
    # a full turn ends where it began: drop the end so frames cover [0, 360)
    n = a.frames
    span = len(allf) - 1
    pick = [allf[min(span, round(i * span / (n if a.turn == 360 else n - 1)))] for i in range(n)]
print(f'{a.set}: {len(pick)} frames from {a.source}')

# ---- 2. cut out ----
from scipy import ndimage


def smooth_edge(al):
    """Round off stair-steps in a cut-out edge and pull it in a touch (less backdrop glow)."""
    b = ndimage.gaussian_filter(al.astype(float), 1.4) / 255
    return (np.clip((b - .38) / .5, 0, 1) * 255).round().astype(np.uint8)


sess = None                        # the cut-out model, loaded only if a frame needs it
cut = []
for i, f in enumerate(pick):
    src = Image.open(f)
    if src.mode == 'RGBA' and src.getchannel('A').getextrema()[0] < 8:
        cut.append(src)            # already cut out (e.g. a Blender render): keep its alpha
        continue
    im = src.convert('RGB')
    if sess is None:
        from rembg import remove, new_session
        sess = new_session('isnet-general-use')
    rgba = remove(im, session=sess, post_process_mask=True)
    # rembg sometimes keeps a strip of backdrop (e.g. where the bust is cut
    # off at the frame edge): clear anything backdrop-coloured that touches
    # the border
    px = np.asarray(im).astype(int)
    corners = np.concatenate([px[:8, :8].reshape(-1, 3), px[:8, -8:].reshape(-1, 3)])
    bg = np.median(corners, 0)
    near = np.abs(px - bg).max(2) < 26
    lab, _ = ndimage.label(near)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    drop = np.isin(lab, edge[edge > 0])
    al = np.asarray(rgba.getchannel('A')).copy()
    al[ndimage.binary_dilation(drop, iterations=1)] = 0
    al = smooth_edge(al)
    rgba.putalpha(Image.fromarray(al))
    cut.append(rgba)
    print(f'  cut {i + 1}/{len(pick)}', end='\r')
print()

# ---- 3. one crop box for every frame (so the turn doesn't jump) ----
boxes = np.array([np.array(c.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()) for c in cut])
x0, y0 = boxes[:, 0].min(), boxes[:, 1].min()
x1, y1 = boxes[:, 2].max(), boxes[:, 3].max()
pad = int(0.03 * (y1 - y0))
W, H = cut[0].size
x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
scale = a.size / (y1 - y0)
size = (round((x1 - x0) * scale), a.size)

# ---- 4. where the head is, from the front frame: top of hair to the neck ----
alpha = np.asarray(cut[a.front].crop((x0, y0, x1, y1)).getchannel('A')) > 100
rows = np.where(alpha.any(1))[0]
top, bot = rows.min(), rows.max()
width = alpha.sum(1).astype(float)
band = np.arange(int(top + 0.35 * (bot - top)), int(top + 0.85 * (bot - top)))
neck = band[np.argmin(width[band])] if len(band) else bot
cols = np.where(alpha[top:neck].any(0))[0]
head = {'cx': round(float(cols.mean() / alpha.shape[1]), 4) if len(cols) else 0.5,
        'top': round(float(top / alpha.shape[0]), 4),
        'neck': round(float(neck / alpha.shape[0]), 4)}

# ---- 5. write ----
shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
ramp = None
if a.fade_bottom:
    yy = np.arange(size[1]) / size[1]
    ramp = np.clip((1 - yy) / a.fade_bottom, 0, 1)[:, None]
    ramp = ramp * ramp * (3 - 2 * ramp)
def write(job):
    i, c = job
    c = c.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS)
    if ramp is not None:
        al = np.asarray(c.getchannel('A')).astype(float) * ramp
        c.putalpha(Image.fromarray(al.astype(np.uint8)))
    c.save(os.path.join(out, f'{i:03d}.webp'), quality=a.quality, method=5)


from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as pool: list(pool.map(write, enumerate(cut)))
shutil.rmtree(tmp, ignore_errors=True)

mpath = os.path.join(root, 'manifest.json')
man = json.load(open(mpath)) if os.path.exists(mpath) else {'sets': {}}
man['sets'][a.set] = {'count': len(cut), 'turn': a.turn, 'mirror': a.turn < 360,
                      'w': size[0], 'h': size[1], 'head': head}
json.dump(man, open(mpath, 'w'), indent=1)
print(f'wrote {len(cut)} frames to {out}; head {head}')
