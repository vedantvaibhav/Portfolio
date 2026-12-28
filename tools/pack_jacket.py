"""Puts the clip-on player's pictures on one sheet per category and adds them to rig.json.
usage: python3 tools/pack_jacket.py RENDERS ASSETS     RENDERS/<category>/clip_-NNN.png from tools/clip_player.py, ASSETS holds the output of tools/jacket_rig.py
"""
import sys, glob, os, json
from PIL import Image
SRC, OUT = sys.argv[1:3]; BOX = (120, 120, 480, 500); COLS = 5
for d in sorted(glob.glob(f'{SRC}/*/')):
    f = sorted(glob.glob(d + 'clip_*.png'), key=lambda p: int(p[-8:-4])); w, h = BOX[2] - BOX[0], BOX[3] - BOX[1]; s = Image.new('RGBA', (w * COLS, h * -(-len(f) // COLS)))
    for i, p in enumerate(f): s.paste(Image.open(p).convert('RGBA').crop(BOX), (i % COLS * w, i // COLS * h))
    s.save(f'{OUT}/clip_{os.path.basename(d[:-1])}.webp', quality=88, method=5)
r = json.load(open(f'{OUT}/rig.json')); r['clip'] = {'cell': [w, h], 'cols': COLS, 'count': len(f), 'mid': [300 - BOX[0], 300 - BOX[1]]}; json.dump(r, open(f'{OUT}/rig.json', 'w'))
