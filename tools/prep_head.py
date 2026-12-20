"""Prepare the generated head for the web page.

Reads the remeshed GLB, finds the painted eyes from the texture, fits an
eyeball sphere to each, sinks the painted eye surface a little behind that
sphere (so real, moving eyeballs can sit in the sockets with the lids framing
them), patches tooth gaps, writes the result and prints the eye spheres and
teeth arc for assets/head/scene.json.

usage: python3 tools/prep_head.py tools/head_src.glb assets/head/head.glb
"""
import io, json, sys
import numpy as np
import pygltflib
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
g = pygltflib.GLTF2().load(src)
blob = bytearray(g.binary_blob())
prim = g.meshes[0].primitives[0]

def acc(i):
    a = g.accessors[i]; bv = g.bufferViews[a.bufferView]
    n = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a.componentType]
    arr = np.frombuffer(blob, dt, a.count * n, off).reshape(a.count, n) if n > 1 else np.frombuffer(blob, dt, a.count, off)
    return arr.copy(), off

pos, pos_off = acc(prim.attributes.POSITION)
uv, _ = acc(prim.attributes.TEXCOORD_0)
mat = g.materials[prim.material]
img = g.images[g.textures[mat.pbrMetallicRoughness.baseColorTexture.index].source]
bv = g.bufferViews[img.bufferView]
tex = np.asarray(Image.open(io.BytesIO(bytes(blob[bv.byteOffset or 0:(bv.byteOffset or 0) + bv.byteLength]))).convert('RGB')).astype(float) / 255
H, W = tex.shape[:2]
col = tex[((uv[:, 1] % 1) * (H - 1)).astype(int), ((uv[:, 0] % 1) * (W - 1)).astype(int)]
lum, sat = col.mean(1), col.max(1) - col.min(1)

# app space: 1 unit tall, bottom at y=0 (the model is already 1 tall, centred)
lo, hi = pos.min(0), pos.max(0)
v = pos.copy(); v[:, 1] -= lo[1]; v[:, 0] -= (lo[0] + hi[0]) / 2; v[:, 2] -= (lo[2] + hi[2]) / 2

def fit(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x, *_ = np.linalg.lstsq(A, b, rcond=None); c = x[:3]
    return c, float(np.sqrt(x[3] + c @ c))

front = v[:, 2] > 0.1
whites = front & (v[:, 1] > 0.55) & (v[:, 1] < 0.8) & (lum > 0.78) & (sat < 0.15) & (np.abs(v[:, 0]) > 0.03)
eyes = []
eye_win = []
for side in (-1, 1):
    w = whites & (np.sign(v[:, 0]) == side)
    cx, cy = np.median(v[w, 0]), np.median(v[w, 1])
    near = front & (np.abs(v[:, 0] - cx) < 0.05) & (np.abs(v[:, 1] - cy) < 0.025)
    eye = near & (((lum > 0.7) & (sat < 0.2)) | (lum < 0.45))
    eye_win.append((cx, cy))
    c, r = fit(v[eye])
    # sink the painted eye inside the eyeball, so the sphere shows cleanly
    sink = eye.copy()
    d = v[sink] - c
    dist = np.linalg.norm(d, axis=1, keepdims=True)
    v[sink] = c + d / dist * np.minimum(dist, r * 0.85)
    eyes.append({'c': [round(float(x), 4) for x in c], 'r': round(r, 4), 'n': int(eye.sum())})
    print('eye', side, eyes[-1])

# ---- teeth: the generator left dark gaps between some teeth; close them ----
import cv2
idx = acc(prim.indices)[0].reshape(-1, 3)
cen = v[idx].mean(1)
mouth = (cen[:, 1] > 0.47) & (cen[:, 1] < 0.56) & (cen[:, 2] > 0.14) & (np.abs(cen[:, 0] - np.median(v[whites, 0])) < 0.075)
M = np.zeros((H, W), np.uint8)
for t in idx[mouth]:
    cv2.fillPoly(M, [np.c_[uv[t, 0] * W, uv[t, 1] * H].astype(np.int32)], 255)
bgr = (tex[:, :, ::-1] * 255).astype(np.uint8)
L = bgr.mean(2)
T = ((M > 0) & (L > 170)).astype(np.uint8) * 255
closed = cv2.morphologyEx(T, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (17, 5)))
gap = ((closed > 0) & (T == 0) & (M > 0)).astype(np.uint8) * 255
gap = cv2.dilate(gap, np.ones((3, 3), np.uint8))
print('tooth gap pixels filled', int((gap > 0).sum()))
fixed = cv2.inpaint(bgr, gap, 5, cv2.INPAINT_TELEA)

# ---- painted eyes -> dark socket, so any edge peeking past the eyeball reads as lash shadow ----
E = np.zeros((H, W), np.uint8)
for cx, cy in eye_win:
    inwin = (np.abs(cen[:, 0] - cx) < 0.055) & (np.abs(cen[:, 1] - cy) < 0.028) & (cen[:, 2] > 0.1)
    for t in idx[inwin]:
        cv2.fillPoly(E, [np.c_[uv[t, 0] * W, uv[t, 1] * H].astype(np.int32)], 255)
fl = fixed.astype(float)
Lf = fl.mean(2); Sf = fl.max(2) - fl.min(2)
socket = (E > 0) & (((Lf > 175) & (Sf < 40)) | (Lf < 75))
socket = cv2.dilate(socket.astype(np.uint8), np.ones((3, 3), np.uint8)) & (E > 0)
fixed[socket > 0] = (38, 42, 58)  # BGR: deep warm brown
print('socket pixels painted', int(socket.sum()))
ok, jpg = cv2.imencode('.jpg', fixed, [cv2.IMWRITE_JPEG_QUALITY, 90])
new_img = jpg.tobytes()

# ---- a curved row of teeth behind the mouth, so holes in the mesh read as clenched teeth ----
# (an elliptical arc just behind the visible teeth, wide enough to reach the mouth corners)
tv = (v[:, 1] > 0.44) & (v[:, 1] < 0.58) & (v[:, 2] > 0.1) & (np.abs(v[:, 0]) < 0.12) & (lum > 0.68) & (sat < 0.2)
P = v[tv]
x0, x1 = np.percentile(P[:, 0], [0, 100]); y0, y1 = np.percentile(P[:, 1], [0, 100])
front = np.percentile(P[:, 2], 90)
sx, sz = float(x1 - x0) / 2 + 0.008, 0.052
teeth = {'c': [round(float(x0 + x1) / 2, 4), round(float(y0 + y1) / 2, 4), round(float(front) - 0.008 - sz, 4)],
         'sx': round(sx, 4), 'sz': sz, 'h': round(float(y1 - y0) + 0.015, 4), 'arc': 3.6}
print('teeth', teeth, 'from', int(tv.sum()), 'verts')

# write back in the source's own frame
out = v.copy(); out[:, 1] += lo[1]; out[:, 0] += (lo[0] + hi[0]) / 2; out[:, 2] += (lo[2] + hi[2]) / 2
blob[pos_off:pos_off + out.astype(np.float32).nbytes] = out.astype(np.float32).tobytes()
a = g.accessors[prim.attributes.POSITION]; a.min = out.min(0).tolist(); a.max = out.max(0).tolist()
# smooth vertex normals are stored too: leave them; the sunken patch is hidden by the eyeball
# swap the base-colour image bytes and repack the buffer views
views = [bytes(blob[(b.byteOffset or 0):(b.byteOffset or 0) + b.byteLength]) for b in g.bufferViews]
views[img.bufferView] = new_img
packed = bytearray()
for b, data in zip(g.bufferViews, views):
    packed += b'\0' * (-len(packed) % 4)
    b.byteOffset = len(packed); b.byteLength = len(data)
    packed += data
g.buffers[0].byteLength = len(packed)
g.set_binary_blob(bytes(packed))
g.save_binary(dst)
# paste these into assets/head/scene.json (eyes.spheres and teeth)
print(json.dumps({'spheres': [{'c': e['c'], 'r': e['r']} for e in eyes], 'teeth': teeth}))
