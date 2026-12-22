"""Pick evenly spaced frames from a turn clip, so scrolling turns the head at a steady pace.

usage: python3 tools/even_turn.py CLIP.mp4|FRAMES_DIR OUT_DIR [COUNT]

Generated clips ease in and out: the head holds still at both ends and moves in
the middle. This measures how much each frame moves, drops the still ends, and
saves COUNT frames (default 12) that are the same amount of movement apart.
The first and last frames are always kept, so neighbouring clips join up.
"""
import os, sys
import cv2, numpy as np

src, out = sys.argv[1], sys.argv[2]
count = int(sys.argv[3]) if len(sys.argv) > 3 else 12
if os.path.isdir(src): F = [cv2.imread(os.path.join(src, f)) for f in sorted(os.listdir(src))]
else:
    cap = cv2.VideoCapture(src); F = []
    while True:
        ok, f = cap.read()
        if not ok: break
        F.append(f)
small = [cv2.GaussianBlur(cv2.resize(f, (312, 416), interpolation=cv2.INTER_AREA), (0, 0), 1.5).astype(float) for f in F]
step = np.array([np.abs(b - a).mean() for a, b in zip(small, small[1:])])
floor = min(np.percentile(step, 20) * 1.5, step.min() * 1.3)   # what a still frame measures (noise); a clip that never stops has none
path = np.r_[0, np.cumsum(np.clip(step - floor, 0, None))]
want = np.linspace(0, path[-1], count)
pick = [int(np.abs(path - w).argmin()) for w in want]
pick[0], pick[-1] = 0, len(F) - 1
pick = sorted(set(pick))                                 # a fast moment can ask for the same frame twice
os.makedirs(out, exist_ok=True)
for i, k in enumerate(pick): cv2.imwrite(os.path.join(out, f'{i:03d}.png'), F[k])
print(f'{len(F)} frames, moving part {np.where(path > 0)[0][0]}-{np.where(path < path[-1])[0][-1]}, kept {pick}')
