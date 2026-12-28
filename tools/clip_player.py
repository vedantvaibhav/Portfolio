"""A small square clip-on tape player, one picture per angle.
usage: python3 tools/clip_player.py OUTDIR FONTDIR COVER.png ANGLE [ANGLE ...]     1 unit = 100 px; pictures are 600x600, the player's middle in the middle
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
OUT, FONTS, COVER = sys.argv[1:4]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = True; S.render.film_transparent = True
S.render.resolution_x = S.render.resolution_y = 600; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'
def mat(n, col, rough=.35, metal=0, coat=0, img=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; I = t.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06
    if img: x = t.nodes.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(os.path.abspath(img)); t.links.new(x.outputs[0], I['Base Color']); t.links.new(x.outputs[0], I['Emission Color']); I['Emission Strength'].default_value = .32
    return m
CREAM, KEY, DARK, METAL, WHITE = mat('cream', (.83, .79, .68), .32, coat=.6), mat('key', (.90, .13, .02), .3, coat=.6), mat('dark', (.012, .013, .016), .22, coat=1), mat('metal', (.72, .73, .75), .28, 1), mat('white', (.85, .85, .83), .4)
root = bpy.data.objects.new('root', None); S.collection.objects.link(root)
def add(o, m, bevel=0):
    o.data.materials.append(m); o.parent = root
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 6; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); n.keep_sharp = True; return o
def box(x, y, z, w, h, d): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w, h, d); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def cyl(x, y, z, r, d, rot=(0, 0, 0)): bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=d, location=(x, y, z), rotation=rot); return bpy.context.object
W = 2.5
add(box(0, 0, .22, W, W, .44), CREAM, .15); add(box(0, .10, .445, W - .34, W - .54, .03), DARK, .012)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, .10, .4615)); s = bpy.context.object; s.scale = (W - .50, W - .70, 1); add(s, mat('cover', (1, 1, 1), .6, coat=.12, img=COVER))
for i, x in enumerate((-.62, -.18, .26)): add(box(x, W / 2 + .035, .22, .36, .12, .22), KEY if i < 2 else METAL, .035)
add(cyl(.84, W / 2 + .02, .22, .13, .10, (math.pi / 2, 0, 0)), DARK, .02)
add(cyl(W / 2 - .32, -W / 2 + .19, .445, .055, .03), KEY)
c = bpy.data.curves.new('t', 'FONT'); c.body = 'VEDANT'; c.size = .20; c.extrude = .004; c.font = bpy.data.fonts.load(os.path.abspath(f'{FONTS}/Familjen_Grotesk.ttf')); t = bpy.data.objects.new('t', c); S.collection.objects.link(t); t.location = (-W / 2 + .19, -W / 2 + .13, .445); c.materials.append(DARK); t.parent = root
# the clip behind it: a metal tongue on the inner side of the cloth, seen only where it wraps the edge
add(box(-W / 2 - .03, 0, .07, .16, 1.3, .20), METAL, .05)
add(cyl(.55, -W / 2 - .16, .2, .085, .34, (math.pi / 2, 0, 0)), WHITE, .03); add(cyl(.55, -W / 2 - .02, .2, .10, .05, (math.pi / 2, 0, 0)), METAL, .01)
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-6, 9, 9), 1250, 5, (1, .97, .92)); lamp((8, 3, 7), 480, 5, (.9, .95, 1)); lamp((0, 9, -4), 400, 5)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .83, .86, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 6; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam; cam.location = (0, 0, 30)
for a in map(float, sys.argv[4:]):
    root.matrix_world = Matrix.Rotation(math.radians(-a), 4, 'Y') @ Matrix.Rotation(math.radians(-7), 4, 'X') @ Matrix.Rotation(math.radians(-3), 4, 'Z'); S.render.filepath = f'{OUT}/clip_{a:+04.0f}.png'; bpy.ops.render.render(write_still=True)
