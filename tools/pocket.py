"""A chest pocket with a small tape player in it, one picture per frame, turned to match the shirt.
usage: python3 tools/pocket.py OUTDIR FONTDIR [frame ...]     1 unit = 100 px of his frames; each picture is 460x460 around the pocket's middle
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
OUT, FONTS = sys.argv[1:3]; N = 79; LAST = 62; ROUND = 20                # ROUND: how far the chest curves away at the pocket
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = True; S.render.film_transparent = True
S.render.resolution_x = S.render.resolution_y = 460; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'; S.render.use_persistent_data = True
def mat(n, col, rough=.35, metal=0, coat=0, weave=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    if weave:
        x = t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = 5; x.inputs['Detail'].default_value = 9; r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .72; r.color_ramp.elements[0].color = (*[c * .72 for c in col], 1); r.color_ramp.elements[1].color = (*[c * 1.75 for c in col], 1)
        t.links.new(x.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], I['Base Color']); y = t.nodes.new('ShaderNodeTexNoise'); y.inputs['Scale'].default_value = 90; u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .01; t.links.new(y.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], I['Normal'])
    return m
CREAM = mat('cream', (.83, .79, .68), .32, coat=.6); KEY = mat('key', (.90, .13, .02), .3, coat=.6); DARK = mat('dark', (.018, .02, .026), .5); METAL = mat('metal', (.7, .72, .75), .25, 1); GREY = mat('grey', (.35, .36, .38), .45); CLOTH = mat('cloth', (.026, .028, .028), .95, weave=1); THREAD = mat('thread', (.10, .105, .10), .9)
root = bpy.data.objects.new('root', None); S.collection.objects.link(root)
def add(o, m, bevel=0, seg=5):
    o.data.materials.append(m); o.parent = root
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); n.keep_sharp = True; return o
def box(x, y, z, w, h, d): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w, h, d); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def cyl(x, y, z, r, d, rot=(0, 0, 0)): bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=d, location=(x, y, z), rotation=rot); return bpy.context.object
W, H = 1.62, 1.62                                                      # x right, y up, z out of the chest; the pocket's mouth is at y = .55
top, low = .55, .55 - H
# the pocket: a cloth face that bulges over the player and meets the shirt at its edges
nx, ny = 40, 40; V, F = [], []
for j in range(ny + 1):
    for i in range(nx + 1):
        u, v = i / nx * 2 - 1, j / ny; y = top - v * H; r = .20; half = W / 2
        d = (v * H) - (H - r)
        if d > 0: half = W / 2 - r + math.sqrt(max(0, r * r - d * d))
        edge = min(1, (1 - abs(u)) / .16) * min(1, (1 - v) / .13); edge = edge * edge * (3 - 2 * edge); z = .03 + .50 * edge + .035 * math.sin(u * 5 + 1.2) * math.sin(v * 6) * edge
        V.append((u * half, y - .035 * (1 - u * u) * (1 - v), z))
for j in range(ny):
    for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + nx + 1, a + nx + 2, a + 1))
me = bpy.data.meshes.new('p'); me.from_pydata(V, [], F); o = bpy.data.objects.new('p', me); S.collection.objects.link(o); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .035; s.offset = 1; add(o, CLOTH)
def stitch(row, inset):
    for i in range(3, nx - 2, 2): a, b = Vector(V[row * (nx + 1) + i]), Vector(V[row * (nx + 1) + i + 1]); m = a.lerp(b, .4); k = box(m.x, m.y, m.z + .04, .034, .012, .012); add(k, THREAD)
stitch(3, 0); stitch(4, 0)
# the player, standing in it
X, Y0 = .02, .52; add(box(X, Y0, .25, 1.24, 1.9, .40), CREAM, .09, 6)
for i, x in enumerate((-.40, -.14, .12)): add(box(X + x, Y0 + .985, .27, .22, .10, .22), KEY if i < 2 else GREY, .025)
add(cyl(X + .42, Y0 + .92, .25, .16, .16), DARK, .02)
add(box(X, Y0 + .47, .452, 1.00, .50, .02), DARK, .01); add(box(X, Y0 + .47, .462, .93, .43, .02), mat('tape', (.03, .09, .62), .3, coat=.8), .01)
for x in (-.2, .2): add(cyl(X + x, Y0 + .45, .478, .085, .03), mat('white', (.9, .9, .87), .4), .01)
add(box(X, Y0 + .60, .475, .86, .11, .01), mat('paper', (.92, .87, .77), .6)); add(cyl(X + .5, Y0 + .845, .455, .03, .03), KEY)
c = bpy.data.curves.new('t', 'FONT'); c.body = 'VEDANT'; c.size = .125; c.extrude = .003; c.font = bpy.data.fonts.load(os.path.abspath(f'{FONTS}/Familjen_Grotesk.ttf')); t = bpy.data.objects.new('t', c); S.collection.objects.link(t); t.location = (X - .5, Y0 + .80, .455); c.materials.append(DARK); t.parent = root
# the shirt, only to hide what is inside it
sh = box(0, -.6, -.55, 5, 6, 1.1); sh.is_holdout = True; sh.parent = root
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-6, 9, 9), 1250, 5, (1, .97, .92)); lamp((8, 3, 7), 480, 5, (.9, .95, 1)); lamp((0, 9, -4), 400, 5)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .83, .86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 4.6; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam; cam.location = (0, 0, 30)
for i in (map(int, sys.argv[3:]) if len(sys.argv) > 3 else range(LAST + 1)):
    f = f'{OUT}/pocket_{i:03d}.png'; a = -90 + i * 180 / (N - 1) + ROUND
    if os.path.exists(f) and len(sys.argv) == 3: continue
    root.matrix_world = Matrix.Rotation(math.radians(-a), 4, 'Y') @ Matrix.Rotation(math.radians(-5), 4, 'X') @ Matrix.Rotation(math.radians(2), 4, 'Z'); S.render.filepath = f; bpy.ops.render.render(write_still=True)
