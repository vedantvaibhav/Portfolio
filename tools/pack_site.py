"""Lighter copies of his pictures for phones. usage: python3 tools/pack_site.py site/assets     writes ASSETS/small/{head,body}"""
import sys, glob, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
A = sys.argv[1]; K = .62
def one(p):
    o = p.replace(A, A + '/small'); os.makedirs(os.path.dirname(o), exist_ok=True); i = Image.open(p).convert('RGBA'); i.resize((round(i.width * K), round(i.height * K)), Image.LANCZOS).save(o, quality=72, method=5)
with ThreadPoolExecutor(4) as x: list(x.map(one, sorted(glob.glob(A + '/head/*.webp') + glob.glob(A + '/body/*.webp'))))
