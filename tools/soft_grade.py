"""Mute a character picture towards a soft, hazy, matte look.

usage: python3 tools/soft_grade.py IN OUT [--amount 1.0] [--pink 0]

Skin loses its shine and orange glow, blacks lift to a cool charcoal, contrast
drops a little. The flat backdrop is left alone. The same numbers every time, so
it can also be run over a whole frame sequence without flicker.
"""
import argparse
import cv2, numpy as np

ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--amount', type=float, default=1.0); ap.add_argument('--pink', type=float, default=0.0)
a = ap.parse_args(); k = a.amount
im = cv2.imread(a.src).astype(np.float32) / 255
s = im.shape[0] / 2336                                      # sizes below are for a 2336 px tall picture
lab = cv2.cvtColor(im, cv2.COLOR_BGR2Lab); L, A, B = [lab[..., i].copy() for i in range(3)]
bg = np.median(lab[:int(40 * s) + 1].reshape(-1, 3), 0)
fg = cv2.GaussianBlur((np.abs(lab - bg).max(2) > 5).astype(np.float32), (0, 0), 2 * s)
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
skin = ((hsv[..., 0] < 34) | (hsv[..., 0] > 345)) & (hsv[..., 1] > .28) & (hsv[..., 2] > .32)
skin = cv2.GaussianBlur(cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5))).astype(np.float32), (0, 0), 5 * s)
# shine: anything on the skin brighter than its surroundings comes down
base = cv2.GaussianBlur(L * skin, (0, 0), 45 * s) / (cv2.GaussianBlur(skin, (0, 0), 45 * s) + 1e-3)
shine = np.clip(L - base - 1.5, 0, None) * skin
L2 = L - .55 * k * shine
# skin: less glow, same brown tone (hue and depth are kept)
A2 = A - k * skin * .20 * A; B2 = B - k * skin * .17 * B
L2 = L2 - k * skin * 1.0
A2 = A2 + a.pink * skin * 3.2; B2 = B2 - a.pink * skin * 4.2       # rosier, same depth
# everything: lifted cool blacks, gentler contrast
dark = np.clip(1 - L2 / 45, 0, 1)
L2 = L2 + k * (dark * 5.5 - .06 * (L2 - 52)); A2 = A2 - k * dark * 2.2; B2 = B2 - k * dark * 2.6
out = np.dstack([L2, A2, B2]) * fg[..., None] + lab * (1 - fg[..., None])
rgb = np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_Lab2BGR), 0, 1)
glow = cv2.GaussianBlur(rgb, (0, 0), 14 * s); w = (.14 * k * fg)[..., None]
rgb = rgb * (1 - w) + (1 - (1 - rgb) * (1 - glow * .55)) * w
cv2.imwrite(a.out, (rgb * 255).round().astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
