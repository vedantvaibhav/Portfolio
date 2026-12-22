"""Cut a figure off a perfectly flat backdrop, by colour. Sharper than a model and it never bites into ears.

usage: python3 tools/cut_flat.py FRAMES_DIR OUT_DIR
"""
import glob, os, sys
from multiprocessing import Pool
import cv2, numpy as np


def one(job):
    f, out = job
    im = cv2.imread(f); g = cv2.GaussianBlur(im, (0, 0), .8).astype(np.float32)
    bg = np.median(np.concatenate([g[:30].reshape(-1, 3), g[:, :30].reshape(-1, 3), g[:, -30:].reshape(-1, 3)]), 0)
    d = np.abs(g - bg).max(2)
    m = cv2.morphologyEx((d > 13).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    solid = cv2.drawContours(np.zeros_like(m), cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1)
    # backdrop showing through the hair (only above the eyes: teeth, eyes and print are pale too)
    top = np.where(solid.any(1))[0][0]; hole = ((d < 9) & (solid > 0)).astype(np.uint8); hole[top + int(.17 * (len(m) - top)):] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(hole)
    for i in range(1, n):
        if st[i, 4] > 60: solid[cv2.dilate((lab == i).astype(np.uint8), np.ones((3, 3))) > 0] = 0
    a = ((cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 1.3) - .42) / .46).clip(0, 1)
    # take the backdrop colour back out of the soft edge
    A = a[..., None]; rgb = np.where(A > .02, (im - bg * (1 - A)) / np.maximum(A, .25), im); rgb = np.where(A >= .999, im, rgb).clip(0, 255)
    cv2.imwrite(os.path.join(out, os.path.basename(f)), np.dstack([rgb, a * 255]).round().astype(np.uint8))


if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    with Pool(4) as p: p.map(one, [(f, out) for f in sorted(glob.glob(os.path.join(src, '*.png')))])
