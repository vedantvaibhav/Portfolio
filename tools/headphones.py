"""Foam headphones that turn with his head: one picture per frame of the side-to-side set, in front of him and behind him.
usage: python3 tools/headphones.py OUTDIR [frame ...]      1 unit = 100 px of the 977x1500 frames, seen straight on
"""
import bpy, math, sys, os
import numpy as np
from mathutils import Vector, Matrix
OUT = sys.argv[1]; N = 79; PX = 100.; CX, CY, R, BACK = 493., 552., 2.36, .52
# where his ear is in the frame (measured), against where a ring of radius R would put it: the difference is applied as a shift
RIGHT = {0: 439, 5: 398, 10: 355, 14: 339, 18: 330, 24: 302, 30: 280, 39: 258}; LEFT = {39: 729, 48: 696, 54: 675, 57: 661, 63: 640, 68: 615, 73: 582, 78: 540}
yaw = lambda i: math.radians(-90 + i * 180 / (N - 1))
def model(i, s): t = yaw(i); return CX + s * R * PX * math.cos(t) + BACK * PX * math.sin(t)
K = {}
for i, x in RIGHT.items(): K.setdefault(i, []).append(x - model(i, -1))
for i, x in LEFT.items(): K.setdefault(i, []).append(x - model(i, 1))
ks = sorted(K); SH = np.interp(range(N), ks, [np.mean(K[k]) for k in ks]); SH = np.convolve(np.pad(SH, 3, 'edge'), np.hanning(9)[1:-1] / np.hanning(9).sum(), 'valid')

bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 977, 800, 100; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'; S.render.use_persistent_data = True
def mat(name, col, rough, metal=0, bump=0, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    if bump:
        n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 26; n.inputs['Detail'].default_value = 3; u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .05; t.links.new(n.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
    return m
FOAM = mat('foam', (.93, .17, .03), .95, bump=.55); STEEL = mat('steel', (.72, .74, .78), .22, 1); SHELL = mat('shell', (.90, .89, .86), .28, coat=.5); DARK = mat('dark', (.03, .035, .045), .4)
def smooth(o, m, bevel=0):
    o.data.materials.append(m)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 5
    for f in o.data.polygons: f.use_smooth = True
    return o
root = bpy.data.objects.new('root', None); S.collection.objects.link(root); PAD, BAND = {-1: [], 1: []}, {-1: [], 1: []}
TOP = 5.34                                                              # band height above the ears
for s in (-1, 1):
    x = s * (R + .10)
    def disc(r, d, off, m, bevel):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=d, location=(s * (R + off), BACK, 0), rotation=(0, math.pi / 2, 0)); PAD[s].append(smooth(bpy.context.object, m, bevel))
    disc(.84, .46, .13, FOAM, .2); disc(.60, .16, .41, SHELL, .06); disc(.40, .05, .50, DARK, .02); disc(.30, .05, .535, STEEL, .02)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(s * (R + .40), BACK, .92)); o = bpy.context.object; o.scale = (.17, .34, .62); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); PAD[s].append(smooth(o, SHELL, .06))
    # half of the band, from the top of his hair down to the slider: a flat steel strip
    W = R + .40; pts = [(s * W * math.sin(a) ** .80 if a > 0 else -s * .12, 1.0 + (TOP - 1.0) * math.cos(a) ** .86 if a < math.pi / 2 - 1e-6 else 1.0) for a in np.linspace(0, math.pi / 2, 60)]
    me = bpy.data.meshes.new('b'); V, F = [], []
    for x_, z_ in pts:
        for y_ in (-.17, .17): V.append((x_, BACK * (1 - .15 * (z_ - 1) / TOP) + y_, z_))
    for j in range(len(pts) - 1): F.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
    me.from_pydata(V, [], F); o = bpy.data.objects.new('band', me); S.collection.objects.link(o); d = o.modifiers.new('s', 'SOLIDIFY'); d.thickness = .07; d.offset = 0; BAND[s].append(smooth(o, STEEL, .02))
for o in sum(PAD.values(), []) + sum(BAND.values(), []): o.parent = root
# his head, seen only as something that hides what is behind it
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=(0, -.35, -.2)); HEAD = bpy.context.object; HEAD.scale = (2.28, 2.75, 3.4); HEAD.is_holdout = True; HEAD.parent = root
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-6, -9, 9), 1500, 5, (1, .97, .92)); lamp((8, -7, 3), 520, 5, (.9, .95, 1)); lamp((0, 6, 9), 700, 5)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .83, .86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 9.77; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam; cam.rotation_euler = (math.pi / 2, 0, 0)
cam.location = ((977 / 2 - CX) / PX, -30, (CY - 400) / PX)               # the picture's top 800 rows
for i in (map(int, sys.argv[2:]) if len(sys.argv) > 2 else range(N)):
    t = yaw(i); near = -1 if t < 0 else 1; root.matrix_world = Matrix.Translation((SH[i] / PX, 0, 0)) @ Matrix.Rotation(-t, 4, 'Z')
    for name, show, hold in (('front', PAD[near] + BAND[near] + PAD[-near], True), ('back', BAND[-near], False)):
        f = f'{OUT}/{name}_{i:03d}.png'
        if os.path.exists(f) and len(sys.argv) == 2: continue
        for o in sum(PAD.values(), []) + sum(BAND.values(), []): o.hide_render = o not in show
        HEAD.hide_render = not hold; S.render.filepath = f; bpy.ops.render.render(write_still=True)
