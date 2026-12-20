"""Sculpt the soft clay head toward the character sheet, in Blender.

usage: python3 tools/sculpt_head.py assets/head/src/soft.glb.gz OUT.blend [--config assets/head/sculpt.json]

The source is the full-resolution output of tools/build_head.py. The generated
head has droopy almond eyes, lumpy teeth and a short, tight bust. This:

  - wipes the old eyes, eye bags, brows and mouth back to clean skin;
  - wraps round, wide-open eyelids over bigger eyeballs;
  - embosses chunky brows;
  - carves the grimace and fills it with two rows of clean teeth;
  - lengthens and loosens the T-shirt.

It writes a .blend holding `head`, `eye_L`, `eye_R` and `teeth`, which
tools/blender_render.py renders. All numbers live in the config file.
Coordinates are Blender's: z up, the face looks toward -y, +x is his left.
"""
import argparse, json, math, os
import bpy, bmesh
import numpy as np
from scipy import sparse, ndimage
from scipy.sparse.linalg import splu
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--config', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '../assets/head/sculpt.json'))
a = ap.parse_args()
C = json.load(open(a.config))

def lin(h):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ load
src = a.src
if src.endswith('.gz'):                      # the repo keeps the soft head gzipped
    import gzip, tempfile
    src = os.path.join(tempfile.mkdtemp(), 'soft.glb')
    open(src, 'wb').write(gzip.open(a.src).read())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
head = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
head.name = 'head'
bpy.context.view_layer.objects.active = head
head.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = head.data

# more triangles where the features go, so their edges come out crisp
bm = bmesh.new(); bm.from_mesh(me)
box = C['detail_box']
def in_box(f):
    c = f.calc_center_median()
    return abs(c.x) < box['x'] and box['z'][0] < c.z < box['z'][1] and c.y < box['y']
edges = list({e for f in bm.faces if in_box(f) for e in f.edges})
bmesh.ops.subdivide_edges(bm, edges=edges, cuts=C.get('detail_cuts', 2), use_grid_fill=True)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(me); bm.free()

n = len(me.vertices)
co = np.zeros(n * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
nl = len(me.loops)
lv = np.zeros(nl, 'i'); me.loops.foreach_get('vertex_index', lv)
ca = me.color_attributes[0]
lc = np.zeros(nl * 4, 'f'); ca.data.foreach_get('color', lc); lc = lc.reshape(-1, 4)
col = np.zeros((n, 3)); col[lv] = lc[:, :3]
tri = lv.reshape(-1, 3)
print(f'head: {n} vertices, {len(tri)} triangles')

# uniform graph Laplacian, L = I - D^-1 A
i = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2], tri[:, 1], tri[:, 2], tri[:, 0]])
j = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0], tri[:, 0], tri[:, 1], tri[:, 2]])
A = sparse.csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)); A.data[:] = 1
deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
L = sparse.identity(n, format='csr') - sparse.diags(1 / deg) @ A

def relax(values, mask, lam):
    """smooth `values` inside `mask`, holding everything outside fixed.
    lam = inf gives the harmonic fill (a clean patch from the rim inward)."""
    m = np.where(mask)[0]; b = np.where(~mask)[0]
    if not len(m): return values
    Lmm, Lmb = L[m][:, m], L[m][:, b]
    if math.isinf(lam):
        lu = splu(sparse.csc_matrix(Lmm)); rhs = -(Lmb @ values[b])
    else:
        lu = splu(sparse.csc_matrix(sparse.identity(len(m)) + lam * Lmm)); rhs = values[m] - lam * (Lmb @ values[b])
    out = values.copy(); out[m] = lu.solve(rhs)
    return out

def normals():
    fn = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
    vn = np.zeros_like(co)
    for k in range(3): np.add.at(vn, tri[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)

def grow(mask, rings):
    for _ in range(rings): mask = mask | (A @ mask.astype(float) > 0)
    return mask

RES = 6000.0   # px per unit for shape rasters
def sdf(poly, u, v, pad=0.09):
    """signed distance (negative inside) from each (u, v) to the polygon `poly`"""
    poly = np.asarray(poly)
    lo = poly.min(0) - pad; hi = poly.max(0) + pad
    W, H = int((hi[0] - lo[0]) * RES), int((hi[1] - lo[1]) * RES)
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([((p[0] - lo[0]) * RES, (p[1] - lo[1]) * RES) for p in poly], fill=255)
    inside = np.asarray(im) > 0
    d = (ndimage.distance_transform_edt(~inside) - ndimage.distance_transform_edt(inside)) / RES
    px = np.clip((u - lo[0]) * RES, 0, W - 1); py = np.clip((v - lo[1]) * RES, 0, H - 1)
    out = ndimage.map_coordinates(d, [py, px], order=1, mode='nearest')
    far = (u < lo[0]) | (u > hi[0]) | (v < lo[1]) | (v > hi[1])
    out[far] = np.maximum(out[far], pad)
    return out

front = co[:, 1] < C['front_y']
x, y, z = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy()

# ------------------------------------------------------------------ shapes
E = C['eyes']
def eye_frame(s):
    """a point on the skin where the eye goes (E['y'] is a rough skin depth) and
    the eye's own axes: w points out of the face (turned outward by `yaw`),
    u is across the eye (toward +x)"""
    psi = math.radians(E['yaw']) * s
    c = np.array([s * E['x'], E['y'], E['z']])
    uax = np.array([math.cos(psi), math.sin(psi), 0.0])
    wax = np.array([math.sin(psi), -math.cos(psi), 0.0])
    return c, uax, wax

def eye_poly():
    th = np.linspace(0, 2 * math.pi, 240, endpoint=False)
    cs, sn = np.cos(th), np.sin(th); e = 2 / E['round']
    u = E['a'] * np.sign(cs) * np.abs(cs) ** e
    v = np.where(sn >= 0, E['b_up'], E['b_dn']) * np.sign(sn) * np.abs(sn) ** e
    t = math.radians(E.get('tilt', 0))          # outer corner up (+) or down (-)
    return np.stack([u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t)], 1)

B = C['brows']
def brow_poly(s):
    p0, p1, p2 = (np.array(B[k]) for k in ('inner', 'mid', 'outer'))
    t = np.linspace(0, 1, 60)[:, None]
    c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t ** 2 * p2
    d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    h = (B['thick_inner'] + (B['thick_outer'] - B['thick_inner']) * t[:, 0] ** B.get('taper', 1.3))[:, None]
    top, bot = c + nrm * h, c - nrm * h
    # blunt, rounded inner end
    cap = [c[0] + h[0] * (-d[0] * math.sin(q) + nrm[0] * math.cos(q)) for q in np.linspace(0, math.pi, 12)[1:-1]]
    poly = np.concatenate([top[::-1], np.array(cap), bot])
    poly[:, 0] *= s
    return poly

M = C['mouth']
def mouth_edges(xx):
    q = np.clip(np.abs(xx) / M['a'], 0, 1)
    top = M['z'] + M['up'] * np.cos(q * math.pi / 2) ** M['top_pow']
    bot = M['z'] - M['down'] * np.cos(q * math.pi / 2) ** M['bot_pow']
    return top, bot
def mouth_poly():
    xx = np.linspace(-M['a'], M['a'], 160)
    top, bot = mouth_edges(xx)
    return np.concatenate([np.stack([xx, top], 1), np.stack([xx[::-1], bot[::-1]], 1)])

# ------------------------------------------------------------------ 1. wipe the old features
d_mouth = sdf(mouth_poly(), x, z)
d_mouth[~front] = 1
wipe = np.zeros(n, bool); wipe_geo = np.zeros(n, bool)
for s in (-1, 1):
    c, uax, wax = eye_frame(s)
    q = co - c; u = q @ uax; v = q[:, 2]
    r = np.hypot(u / E['wipe'][0], (v - E['wipe'][2]) / E['wipe'][1])
    wipe |= front & (r < 1); wipe_geo |= front & (r < 1.05)
lum = col @ np.array([0.2126, 0.7152, 0.0722])
old_brow = front & (np.abs(x) < B['old_box']['x']) & (z > B['old_box']['z'][0]) & (z < B['old_box']['z'][1]) & (lum < B['old_box']['dark'])
old_brow = grow(old_brow, 8)
wipe |= old_brow; wipe_geo |= grow(old_brow, 3)
mouth_area = (d_mouth < M['wipe']) & (z < M['wipe_top'])    # stop short of the nose
wipe |= mouth_area; wipe_geo |= mouth_area
col = relax(col, wipe, math.inf)
co = relax(co, wipe_geo, C['wipe_smooth'])
x, y, z = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy()
skin = np.median(col[wipe], 0)
# tone down the red cheeks and nose: pull the skin's colour toward its median, keeping light and dark
lum = col @ np.array([0.2126, 0.7152, 0.0722])
is_skin = (z > C.get('skin_from_z', 0.33)) & (lum > 0.1) & (col[:, 0] > col[:, 2] * 1.6)
flat = skin[None] * (lum / (skin @ np.array([0.2126, 0.7152, 0.0722])))[:, None]
k = C.get('blush', 0) * is_skin
col = col * (1 - k[:, None]) + flat * k[:, None]
# blend the wiped patches into the skin round them (but stay clear of the hair)
dark = grow(lum < 0.1, 8)
col = relax(col, front & is_skin & ~dark & (z > 0.38), C.get('skin_blend', 150))
hair = np.median(col[(z > 0.9) & (lum < 0.05)], 0)
# the generator's colours smear hair into the forehead: push in-between colours to one side or the other
H = C.get('hairline')
if H:
    axis = skin - hair
    t = np.clip((col - hair) @ axis / (axis @ axis), 0, 1)
    t2 = sstep(H['lo'], H['hi'], t)
    zone = (z > H['from_z'])[:, None]
    col = np.where(zone, col + (t2 - t)[:, None] * axis, col)

# ------------------------------------------------------------------ 2. eyes
# Each eyeball is fitted behind the skin where its opening goes, so the lids
# stay part of the face instead of bulging out round the ball.
from scipy.optimize import least_squares
eye_objs = []
for s in (-1, 1):
    _, uax, wax = eye_frame(s)
    spot = front & (np.hypot(x - s * E['x'], z - E['z']) < 0.004)
    p0 = np.array([s * E['x'], np.median(y[spot]), E['z']])       # centre of the opening, on the skin
    q = co - p0; u = q @ uax; v = q[:, 2]; w = q @ wax
    d = sdf(eye_poly() * np.array([s, 1]), u, v)
    R, t = E['r'], E['lid']
    rim = front & (np.abs(d) < 0.006) & (w > -0.03)
    c = least_squares(lambda cc: np.linalg.norm(co[rim] - cc, axis=1) - (R + t), p0 - wax * R).x
    print(f"eye {'L' if s > 0 else 'R'}: centre {np.round(c, 4)}")
    q = co - c; r = np.linalg.norm(q, axis=1)
    region = front & (w > -0.04) & (r < R + 0.05)
    lidw = sstep(E['reach'], E['rim'], d)                         # 1 at the rim, 0 away from it
    r_new = r * (1 - lidw) + (R + t) * lidw                       # the rim sits on the ball
    r_new = np.maximum(r_new, R + 0.0008)                         # and the ball never pokes through
    inw = sstep(0.0, -E['edge'], d)                               # inside the opening: tuck behind the ball
    r_new = r_new * (1 - inw) + (R - 0.01) * inw
    co[region] = (c + q / r[:, None] * r_new[:, None])[region]
    near = region & (d < E['reach'] * 2)
    # lash line on the upper lid, a soft shade under the lower one, a faint crease above
    upper = sstep(-0.35 * E['b_dn'], 0.2 * E['b_up'], v)
    lash = sstep(E['lash'], E['lash'] * 0.4, d) * near * upper * E.get('lash_strength', 0.9)
    col = col * (1 - lash[:, None]) + lin(E['lash_color']) * lash[:, None]
    low = sstep(E['lash'], 0.0, d) * near * (1 - upper)
    col *= (1 - E.get('lower_shade', 0.3) * low)[:, None]
    crease = np.exp(-((d - E['crease']) / 0.0022) ** 2) * near * sstep(0.0, 0.5 * E['b_up'], v)
    col *= (1 - E.get('crease_strength', 0.2) * crease)[:, None]
    # the eyeball
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=R, location=tuple(c))
    e = bpy.context.object; e.name = 'eye_L' if s > 0 else 'eye_R'
    for p in e.data.polygons: p.use_smooth = True
    e['iris_deg'] = math.degrees(math.asin(E['iris'] / R)); e['pupil_deg'] = math.degrees(math.asin(E['pupil'] / R))
    e['rest'] = [float(k) for k in (p0 - c) / np.linalg.norm(p0 - c)]   # looks out through the middle of the opening
    eye_objs.append(e)
x, y, z = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy()

# ------------------------------------------------------------------ 3. brows
vn = normals()
brow_col = lin(B['color']) if B.get('color') else hair
for s in (-1, 1):
    d = sdf(brow_poly(s), x, z); d[~front] = 1
    up = sstep(B['soft'], -B['soft'] * 1.2, d)
    co += vn * (B['height'] * up)[:, None]
    wcol = sstep(B['soft'] * 0.5, -B['soft'] * 0.5, d)
    col = col * (1 - wcol[:, None]) + brow_col * wcol[:, None]
x, y, z = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy()

# ------------------------------------------------------------------ 4. mouth
d = d_mouth
lower = sstep(M['z'] + 0.004, M['z'] - 0.006, z)               # 0 on the upper lip, 1 on the lower
lw = M['lip_up'] + (M['lip_down'] - M['lip_up']) * lower
lip_c = lin(M['lip_up_color'])[None] * (1 - lower[:, None]) + lin(M['lip_down_color'])[None] * lower[:, None]
mixw = (sstep(1.0, 0.55, d / lw) * (d > -M['edge'] * 1.5) * M.get('lip_strength', 0.8))[:, None]
col = col * (1 - mixw) + lip_c * mixw
bulge = np.sin(np.clip(d / lw, 0, 1) * math.pi) ** 0.8 * (d > 0) * (d < lw)
co += vn * ((M['lip_bulge_up'] + (M['lip_bulge_down'] - M['lip_bulge_up']) * lower) * bulge)[:, None]
inw = sstep(0.0, -M['edge'], d)
co[:, 1] += M['depth'] * inw                                     # the cavity
cav = sstep(-M['edge'] * 0.3, -M['edge'], d)
col = col * (1 - cav[:, None]) + lin(M['cavity_color']) * cav[:, None]

# the dental arch follows the face, a little behind the lips
band = front & (np.abs(z - M['z']) < 0.012) & (np.abs(x) < M['a'] + 0.03)
cfit, y0 = np.polyfit(x[band] ** 2, y[band], 1)
cfit *= M.get('arch_curve', 1.0)
arc_y = lambda xx: y0 + cfit * xx ** 2 + M['teeth_back']
_xs = np.linspace(0, 0.2, 4001)
_len = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_xs), np.diff(arc_y(_xs))))])
x_at = lambda arclen: np.interp(arclen, _len, _xs)               # along the arch, not across the face

def blob(cx, back, w, z0, z1, thick, power, taper=0.0):
    """a rounded box (superellipsoid) standing on the dental arch at x = cx"""
    nu, nv = 24, 16
    th = np.linspace(0, 2 * math.pi, nu, endpoint=False); ph = np.linspace(-math.pi / 2, math.pi / 2, nv)
    f = lambda t: np.sign(t) * np.abs(t) ** power
    P = np.array([[f(math.cos(p)) * f(math.cos(t)), f(math.cos(p)) * f(math.sin(t)), f(math.sin(p))] for p in ph for t in th])
    P[:, 0] *= 1 - taper * (P[:, 2] * 0.5 + 0.5) if taper > 0 else 1 + taper * (0.5 - P[:, 2] * 0.5)
    P *= np.array([w / 2, thick / 2, (z1 - z0) / 2])
    yaw = math.atan(2 * cfit * cx); cy, sy = math.cos(yaw), math.sin(yaw)
    P = P @ np.array([[cy, sy, 0], [-sy, cy, 0], [0, 0, 1]])
    P += np.array([cx, arc_y(cx) + back, (z0 + z1) / 2])
    F = [(r * nu + k, r * nu + (k + 1) % nu, (r + 1) * nu + (k + 1) % nu, (r + 1) * nu + k) for r in range(nv - 1) for k in range(nu)]
    return P, F

class Parts:
    def __init__(self): self.v, self.f = [], []
    def add(self, P, F):
        base = sum(len(v) for v in self.v)
        self.v.append(P); self.f.extend([tuple(base + q for q in f) for f in F])
    def obj(self, name):
        m = bpy.data.meshes.new(name); m.from_pydata(np.concatenate(self.v).tolist(), [], self.f); m.update()
        for p in m.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
        return o

T = M['teeth']
upper_edge = lambda cx: M['z'] + T['upper_edge'][0] + T['upper_edge'][1] * (cx / M['a']) ** 2   # biting edge of the top row
tp, gp = Parts(), Parts()
for row, widths in (('upper', T['upper']), ('lower', T['lower'])):
    at = 0.0
    for w in widths:
        for s in (-1, 1):
            cx = s * float(x_at(at + w / 2))
            top, bot = mouth_edges(np.array([cx]))
            if row == 'upper':
                z1 = max(top[0], upper_edge(cx) + 0.004) + T['tuck']; z0 = upper_edge(cx)
                P, F = blob(cx, 0.0, w * T['fill'], z0, z1, T['thick'], T['round'], taper=T['taper'])
                tp.add(P, F)
                gp.add(*blob(cx, T['thick'] * 0.25, w * 1.25, z1 - T['tuck'] - T['gum'], z1 + 0.004, T['thick'] * 0.9, 0.8))
            else:
                z1 = upper_edge(cx) + T['overlap']; z0 = min(bot[0], z1 - 0.006) - T['tuck']
                P, F = blob(cx, T['lower_back'], w * T['fill'], z0, z1, T['thick'] * 0.85, T['round'], taper=-T['taper'])
                tp.add(P, F)
                gp.add(*blob(cx, T['lower_back'] + T['thick'] * 0.25, w * 1.25, z0 - 0.004, z0 + T['tuck'] + T['gum'] * 0.5, T['thick'] * 0.8, 0.8))
        at += w
teeth = tp.obj('teeth'); gums = gp.obj('gums')

# ------------------------------------------------------------------ 5. shirt: longer and looser
S = C['shirt']
below = np.clip((S['from_z'] - co[:, 2]) / S['from_z'], 0, None)        # 0 at the line, 1 at the old bottom
co[:, 2] = np.where(below > 0, S['from_z'] - below * S['from_z'] * S['stretch'], co[:, 2])
wide = 1 + S['flare'] * sstep(0, 1, below) + S['loose'] * sstep(S['collar_z'], S['collar_z'] - 0.08, co[:, 2])
co[:, 0] *= np.where(co[:, 2] < S['collar_z'], wide, 1)
co[:, 1] *= np.where(co[:, 2] < S['collar_z'], 1 + (wide - 1) * 0.6, 1)
co[:, 2] = np.maximum(co[:, 2], co[:, 2].min() + S.get('flat_bottom', 0))     # a clean flat base

# ------------------------------------------------------------------ write back
me.vertices.foreach_set('co', co.astype('f').ravel())
lc[:, :3] = np.clip(col, 0, 1)[lv]
ca.data.foreach_set('color', lc.ravel())
me.update()
for p in me.polygons: p.use_smooth = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out))
print('wrote', a.out)
