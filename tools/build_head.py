"""Turn the raw generated head into the soft clay head used on the page.

The generator bakes in lots of detail (wrinkles, eye bags, eyebrow hairs, hair
strand grooves, a detailed texture). This keeps the big forms and drops the rest:

1. bakes the node transform, normalises (1 tall, bottom at y=0, face +Z) and
   welds vertices by position (UV seams no longer matter: no texture is kept)
2. colour moves from the texture onto the vertices and is blurred over the
   surface
3. finds the painted eyes, fits an eyeball sphere to each, paints the eye
   opening the eyeball's white and sinks it just behind the sphere, so real,
   moving eyeballs sit in the sockets with the lids framing them
4. one implicit smoothing solve melts the surface: strongest on hair and
   shirt, softer on skin, barely on lips, teeth and eyes; the cut edge of the
   shirt stays put
5. writes an untextured GLB with vertex colours (simplify and compress it
   afterwards: tools/build_head.sh) and prints the eye settings for
   assets/head/scene.json

usage: python3 tools/build_head.py raw.glb out.glb [skin=120] [hair=200] [shirt=300] [colour_passes=40]
"""
import io, json, sys
import numpy as np
import pygltflib, trimesh
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import Delaunay
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
SKIN, HAIR, SHIRT = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((3, 120), (4, 200), (5, 300)))
CP = int(sys.argv[6]) if len(sys.argv) > 6 else 40

g = pygltflib.GLTF2().load(src)
blob = g.binary_blob()
node = next(nd for nd in g.nodes if nd.mesh is not None)
prim = g.meshes[node.mesh].primitives[0]

def read(i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    k = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a.type]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a.componentType]
    size = np.dtype(dt).itemsize; stride = bv.byteStride or k * size
    arr = np.lib.stride_tricks.as_strided(
        np.frombuffer(blob, dt, offset=(bv.byteOffset or 0) + (a.byteOffset or 0), count=1),
        shape=(a.count, k), strides=(stride, size))
    return arr.astype(np.float64 if dt == np.float32 else np.int64)

pos = read(prim.attributes.POSITION); uv = read(prim.attributes.TEXCOORD_0)
faces = read(prim.indices).reshape(-1, 3)

# ---- 1. orient, normalise, weld ----
if node.rotation:
    x, y, z, w = node.rotation
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    pos = pos @ R.T

def normalise(P):
    lo, hi = P.min(0), P.max(0)
    return (P - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]) / (hi[1] - lo[1])

pos = normalise(pos)
img = g.images[g.textures[g.materials[prim.material].pbrMetallicRoughness.baseColorTexture.index].source]
bv = g.bufferViews[img.bufferView]
tex = Image.open(io.BytesIO(blob[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength])).convert('RGB')
tex = np.asarray(tex.filter(ImageFilter.GaussianBlur(2))).astype(np.float64) / 255
H, W = tex.shape[:2]
col = tex[np.clip((uv[:, 1] % 1) * (H - 1), 0, H - 1).astype(int), np.clip((uv[:, 0] % 1) * (W - 1), 0, W - 1).astype(int)]

key = np.round(pos * 2e5).astype(np.int64)
_, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
inv = inv.ravel(); n = len(first)
cnt = np.bincount(inv, minlength=n)[:, None]
P = np.zeros((n, 3)); np.add.at(P, inv, pos); P /= cnt
C = np.zeros((n, 3)); np.add.at(C, inv, col); C /= cnt
F = inv[faces]
F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
print('welded to', n, 'verts,', len(F), 'faces')

i = np.r_[F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]]
j = np.r_[F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]]
A = sp.coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr(); A.data[:] = 1
deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
L = sp.diags(1 / deg) @ A

# boundary (the cut edge of the shirt): edges used by one face
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
ue, ec = np.unique(E, axis=0, return_counts=True)
boundary = np.zeros(n, bool); boundary[ue[ec == 1].ravel()] = True

lum, sat = C.mean(1), C.max(1) - C.min(1)

# ---- 3. eyes (on the unsmoothed surface) ----
def fit_sphere(Q):
    M = np.c_[2 * Q, np.ones(len(Q))]; b = (Q ** 2).sum(1)
    s, *_ = np.linalg.lstsq(M, b, rcond=None); c = s[:3]
    return c, float(np.sqrt(s[3] + c @ c))

front = P[:, 2] > 0.08
whites = front & (P[:, 1] > 0.5) & (P[:, 1] < 0.85) & (lum > 0.72) & (sat < 0.16) & (np.abs(P[:, 0]) > 0.025)
eye_mask = np.zeros(n, bool); eyes = []; sclera_c, iris_c = [], []
for side in (-1, 1):
    w = whites & (np.sign(P[:, 0]) == side)
    cx, cy = np.median(P[w, 0]), np.median(P[w, 1])
    w &= (np.abs(P[:, 0] - cx) < 0.06) & (np.abs(P[:, 1] - cy) < 0.035)
    hull = Delaunay(P[w][:, :2])
    near = front & (np.abs(P[:, 0] - cx) < 0.07) & (np.abs(P[:, 1] - cy) < 0.04)
    inside = near & (hull.find_simplex(P[:, :2]) >= 0)
    inside &= P[:, 2] > np.percentile(P[inside, 2], 5) - 0.02
    c, r = fit_sphere(P[inside])
    sclera_c.append(C[inside & (lum > 0.72) & (sat < 0.16)])
    iris_c.append(C[inside & (lum < 0.45) & (lum > 0.12) & (sat > 0.08)])
    eye_mask |= inside
    eyes.append({'c': c, 'r': r})
sclera = np.median(np.concatenate(sclera_c), 0)
iris = np.median(np.concatenate(iris_c), 0)

# ---- 2. colour: eyes become plain white, everything else blurs over the surface ----
C[eye_mask] = sclera
for _ in range(CP):
    C = 0.5 * C + 0.5 * (L @ C)
    C[eye_mask] = sclera

# ---- 4. implicit smoothing ----
lum, sat = C.mean(1), C.max(1) - C.min(1)
dark = np.clip((0.30 - lum) / 0.15, 0, 1)                  # hair, brows, shirt
mouth = (P[:, 2] > 0.1) & (P[:, 1] > 0.42) & (P[:, 1] < 0.56) & (np.abs(P[:, 0]) < 0.11)
teeth = mouth & (lum > 0.7) & (sat < 0.2)
lips = mouth & (C[:, 0] - C[:, 1] > 0.18)
T = SKIN + (HAIR - SKIN) * dark
T[P[:, 1] < 0.36] = SHIRT
T[lips] = 0.3 * SKIN
T[teeth] = 4
T[eye_mask] = 4
for _ in range(6):                                          # feather zone borders
    T = 0.5 * T + 0.5 * (L @ T)
T[boundary] = 0
Msys = (sp.eye(n) + sp.diags(T) @ (sp.eye(n) - L)).tocsc()
P0 = P.copy()
P = np.column_stack([spsolve(Msys, P[:, k]) for k in range(3)])
for e in eyes:                                              # sink the painted eye behind the eyeball
    m = eye_mask & (np.linalg.norm(P - e['c'], axis=1) < e['r'] * 1.6)
    d = P[m] - e['c']; dist = np.linalg.norm(d, axis=1, keepdims=True)
    P[m] = e['c'] + d / dist * np.minimum(dist, e['r'] * 0.94)
# smoothing shrinks the top a little: re-normalise, moving the eyes with it
lo, hi = P.min(0), P.max(0)
off = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]); sc = 1 / (hi[1] - lo[1])
P = (P - off) * sc
for e in eyes:
    e['c'] = (e['c'] - off) * sc; e['r'] *= sc

# ---- 5. write ----
Clin = np.clip(C, 0, 1) ** 2.2                              # glTF vertex colours are linear
mesh = trimesh.Trimesh(P, F, vertex_colors=np.c_[Clin * 255, np.full(n, 255)].astype(np.uint8), process=False)
mesh.export(dst)
hexc = lambda c: '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in np.clip(c, 0, 1))
print(json.dumps({'spheres': [{'c': [round(float(v), 4) for v in e['c']], 'r': round(e['r'], 4)} for e in eyes],
                  'sclera': hexc(sclera), 'iris': hexc(iris)}))
