"""Stitches the "not everybody gets me." tag from his T-shirt sleeve onto the jacket sleeve of a front take, before tools/jacket_rig.py.
usage: python3 tools/jacket_tag.py BUSTDIR TAKE.jpg OUT.png
"""
import sys, cv2, numpy as np
B, T, O = sys.argv[1:4]
tag = cv2.imread(f'{B}/078.webp')[1278:1342, 500:642]; t = cv2.imread(T); H, W = t.shape[:2]
h, w = tag.shape[:2]; K = 4; tag = cv2.resize(tag, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); tag = cv2.addWeighted(tag, 1.5, cv2.GaussianBlur(tag, (0, 0), 3), -.5, 0)
m = (tag.min(-1) > 105).astype(np.uint8) * 255; m = cv2.morphologyEx(cv2.copyMakeBorder(m, 80, 80, 80, 80, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8))[80:-80, 80:-80]; m = cv2.erode(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((41, 41), np.uint8)), np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8) * 255
x, y, bw, bh = cv2.boundingRect(m); src = np.float32([[x, y], [x + bw, y], [x + bw, y + bh], [x, y + bh]])
dst = np.float32([[1382, 1846], [1476, 1822], [1495, 1891], [1399, 1918]])                                  # where it sits on his left sleeve, turned away from us
M = cv2.getPerspectiveTransform(src, dst); a = cv2.GaussianBlur(cv2.warpPerspective(m, M, (W, H), flags=cv2.INTER_AREA), (0, 0), .8)[..., None] / 255; p = cv2.warpPerspective(tag, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32)
u = np.clip((np.arange(W) - 1382) / 115, 0, 1); p *= (1.0 - .3 * u ** 1.6)[None, :, None]                      # the sleeve rounds away from the light
drop = cv2.GaussianBlur(np.roll(a[..., 0], (7, 3), (0, 1)), (0, 0), 6)[..., None] * .5
cv2.imwrite(O, np.clip(t * (1 - drop * (1 - a)) * (1 - a) + p * a, 0, 255).astype(np.uint8)); print(src.tolist())
