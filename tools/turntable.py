"""The turntable, its arm and the record crate, as layers for previews/walkman.
usage: python3 tools/turntable.py OUTDIR FONTDIR [layer ...]      1 unit = 1 cm. Also writes turntable.json: where the record lies in the picture.
"""
import bpy, math, sys, os, json
from mathutils import Vector, Matrix
OUT, FONTS, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = True; S.render.film_transparent = True
S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'; S.render.use_persistent_data = True
def mat(n, col, rough=.35, metal=0, coat=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .08; return m
CREAM = mat('cream', (.83, .79, .68), .32, coat=.6); KEY = mat('key', (.90, .13, .02), .3, coat=.6); DARK = mat('dark', (.018, .02, .026), .5); METAL = mat('metal', (.72, .74, .77), .22, 1); GREY = mat('grey', (.35, .36, .38), .45); CRATE = mat('crate', (.86, .12, .02), .42, coat=.25); FELT = mat('felt', (.05, .05, .06), .95)
roots = {n: bpy.data.objects.new(n, None) for n in ('deck', 'crate')}; G = {}
for r in roots.values(): S.collection.objects.link(r)
def add(o, group, m, bevel=0, parent='deck', seg=5):
    o.data.materials.append(m); o.parent = roots[parent] if isinstance(parent, str) else parent; G.setdefault(group, []).append(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); n.keep_sharp = True; return o
def box(x, y, z, w, h, d, turn=0): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w, h, d); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.rotation_euler[2] = math.radians(turn); return o
def cyl(x, y, z, r, d, v=96): bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=(x, y, z)); return bpy.context.object
def rod(a, b, r):
    a, b = Vector(a), Vector(b); bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=(b - a).length, location=(a + b) / 2); o = bpy.context.object; o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); return o
def cut(o, holes):
    for k in holes: m = o.modifiers.new('c', 'BOOLEAN'); m.object = k; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; k.hide_render = True; k.parent = o.parent
def text(s, x, y, z, size, m):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = .03; c.font = bpy.data.fonts.load(os.path.abspath(f'{FONTS}/Familjen_Grotesk.ttf')); o = bpy.data.objects.new('t', c); S.collection.objects.link(o); o.location = (x, y, z); c.materials.append(m); o.parent = roots['deck']; G.setdefault('deck', []).append(o)
# --- turntable: x right, y back, z up; top of the plinth at z = 0
CX, CY, PV = -5., 1.9, Vector((17.6, 11.2, 0))
p = box(0, 0, -3, 46, 36, 6); b = p.modifiers.new('r', 'BEVEL'); b.width = 2.2; b.segments = 10; b.limit_method = 'NONE'; b.affect = 'EDGES'; b.limit_method = 'ANGLE'; add(p, 'deck', CREAM)
for w_, h_ in ((46.2, 31.8), (41.8, 36.2)): add(box(0, 0, -5.3, w_, h_, .55), 'deck', KEY)
for x in (-20.9, 20.9):
    for y in (-15.9, 15.9): add(cyl(x, y, -5.3, 2.2, .55), 'deck', KEY)
for x in (-17, 17):
    for y in (-13, 13): add(cyl(x, y, -6.9, 2.4, 2), 'deck', DARK, .3)
add(cyl(CX, CY, .25, 15.0, .5), 'deck', DARK, .1); add(cyl(CX, CY, .85, 14.6, 1.0), 'deck', METAL, .12)
for i in range(72): a = i * math.pi / 36; o = box(CX + 14.62 * math.cos(a), CY + 14.62 * math.sin(a), .85, .16, .5, .42, math.degrees(a)); add(o, 'deck', DARK)
add(cyl(CX, CY, 1.4, 14.0, .16), 'deck', FELT, .04); add(cyl(CX, CY, 1.9, .34, 1.0), 'deck', METAL, .1)
add(cyl(-19.2, -14.0, .25, 1.75, .5), 'deck', METAL, .1); add(cyl(-19.2, -14.0, .55, 1.4, .5), 'deck', KEY, .14)
for x in (-15.6, -13.0): add(box(x, -14.6, .2, 2.1, 1.2, .5), 'deck', GREY, .15)
add(box(18.6, -8.5, .05, 1.0, 11, .2), 'deck', DARK, .08); add(box(18.6, -7.2, .55, 2.6, 1.5, .9), 'deck', KEY, .2)
for i in range(7): add(box(20.6, -13 + 1.5 * i, .02, .8, .14, .06), 'deck', DARK)
text('VEDANT', -9.6, -16.2, .02, 1.9, DARK); text('record player', -.9, -16.2, .02, 1.4, GREY)
add(cyl(PV.x, PV.y, .5, 3.0, 1.0), 'deck', METAL, .2); add(cyl(PV.x, PV.y, 1.6, 1.9, 1.6), 'deck', DARK, .2)
add(box(PV.x, -11.0, .9, 1.0, 1.0, 1.9), 'deck', DARK, .2)
# --- arm, drawn over the record
arm = bpy.data.objects.new('arm', None); S.collection.objects.link(arm); arm.location = (PV.x, PV.y, 3.3); arm.parent = roots['deck']
for o, m, bv in ((cyl(0, 0, 0, 1.25, 1.5), METAL, .2), (rod((-4.4, 0, 0), (17.5, 0, 0), .34), METAL, 0), (rod((17.3, 0, 0), (20.6, 1.3, -.4), .34), METAL, 0), (rod((-6.6, 0, 0), (-3.4, 0, 0), 1.45), DARK, .2), (rod((-3.5, 0, 0), (-3.1, 0, 0), 1.48), KEY, .05)): add(o, 'arm', m, bv, arm)
h = box(21.9, 1.8, -.55, 3.7, 1.9, .8, 21.5); add(h, 'arm', KEY, .25, arm); add(box(22.7, 2.1, -1.2, 1.6, 1.0, .8, 21.5), 'arm', DARK, .1, arm)
POSES = [(270, 0), (268, 3.2), (257, 3.4), (246, 3.4), (237.5, 2.6), (237, .1)]
# --- low crate for the sleeves: x right, y up, z towards us
W, H, D, T = 36, 9.5, 17, .9
def panel(z, g, holes=True):
    o = add(box(0, H / 2, z, W, H, T), g, CRATE, .22, 'crate')
    if holes: cut(o, [box(-W / 2 + 4.6 + i * 6.7, y, z, 5.2, 2.7, 4) for i in range(5) for y in (2.7, 6.7)]); o.modifiers.move(len(o.modifiers) - 1, 0)
panel(D / 2, 'crate_front'); panel(-D / 2, 'crate_back')
add(box(0, H - .2, D / 2 + .1, W + 1.2, 1.1, 1.7), 'crate_front', CRATE, .35, 'crate'); add(box(0, H - .2, -D / 2, W + 1.2, 1.1, 1.7), 'crate_back', CRATE, .35, 'crate')
for s in (-1, 1): add(box(s * W / 2, H / 2, 0, T, H, D), 'crate_back', CRATE, .2, 'crate'); add(box(s * W / 2, H - .2, 0, 1.6, 1.1, D), 'crate_back', CRATE, .3, 'crate')
add(box(0, .4, 0, W, .8, D), 'crate_back', CRATE, .2, 'crate')
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-42, 60, 60), 46000, 34, (1, .97, .92)); lamp((56, 14, 48), 13000, 30, (.9, .95, 1)); lamp((-10, -40, 50), 4500, 30)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .88, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.clip_end = 600; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam
M = Matrix.Rotation(math.radians(-50), 4, 'X') @ Matrix.Rotation(math.radians(16), 4, 'Z'); roots['deck'].matrix_world = M; roots['crate'].matrix_world = Matrix.Rotation(math.radians(13), 4, 'X')
def frame(kind):
    if kind == 'deck': S.render.resolution_x, S.render.resolution_y, c.ortho_scale = 1400, 960, 58.; cam.location = (0, -1, 200)
    else: S.render.resolution_x, S.render.resolution_y, c.ortho_scale = 900, 420, 40.; cam.location = (0, 4.6, 200)
def shoot(name, *groups):
    if ONLY and name not in ONLY: return
    for g, os_ in G.items():
        for o in os_: o.hide_render = g not in groups
    S.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
frame('deck'); k = 1400 / 58.; px = lambda v: [round((v.x) * k + 700, 1), round(480 - (v.y + 1) * k, 1)]
C, X, Y = (M @ Vector(q) for q in ((CX, CY, 1.6), (CX + 14, CY, 1.6), (CX, CY + 14, 1.6))); c0, x0, y0 = px(C), px(X), px(Y)
json.dump({'center': c0, 'right': [round(x0[0] - c0[0], 1), round(x0[1] - c0[1], 1)], 'down': [round(c0[0] - y0[0], 1), round(c0[1] - y0[1], 1)], 'jack': px(M @ Vector((23, 9, -3.4)))}, open(f'{OUT}/turntable.json', 'w'))
shoot('deck', 'deck')
for i, (a, up) in enumerate(POSES): arm.rotation_euler = (0, -math.radians(up), math.radians(a)); shoot(f'arm_{i}', 'arm')
frame('crate'); shoot('crate_back', 'crate_back'); shoot('crate_front', 'crate_front')
