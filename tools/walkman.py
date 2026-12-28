"""The tape player and its cassettes, as layers that sit on top of each other: body, tape, reels, door (open to shut).
usage: python3 tools/walkman.py OUTDIR FONTDIR [layer ...]        1 unit = 1 cm; every layer has the same frame
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
OUT, FONTS, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]; ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stickers', 'chosen')
TAPES = {'product': ('Product', (.022, .075, .62), 'mysa', '#2b55e6'), 'motion': ('Motion', (.80, .035, .06), 'sloosh', '#ea3440'), 'code': ('Code', (.012, .03, .03), 'shopos_icon', '#10b981'), 'me': ('Me', (.98, .55, .02), 'pug', '#f5a300')}

def label(key):
    """The paper label: stripes in the tape's colour, the name in marker, one of his stickers."""
    name, _, art, col = TAPES[key]; W, H = 1410, 780; im = Image.new('RGB', (W, H), '#f7f1e3'); d = ImageDraw.Draw(im); mk = ImageFont.truetype(f'{FONTS}/Caveat_Brush.ttf', 250); sm = ImageFont.truetype(f'{FONTS}/Familjen_Grotesk.ttf', 50)
    d.rectangle([0, 300, W, 780], fill=col)
    for i in range(4): d.rectangle([0, 262 - i * 22, W, 270 - i * 22] if i else [0, 258, W, 300], fill=col)
    d.text((44, -28), name, font=mk, fill='#1b1b22'); d.text((44, 690), 'side A', font=sm, fill='#fff'); d.text((W - 44, 690), 'Vedant', font=sm, fill='#fff', anchor='ra')
    s = Image.open(f'{ART}/{art}.png').convert('RGBA'); s.thumbnail((330, 292)); s = s.rotate(-7, expand=True, resample=Image.BICUBIC); im.paste(s, (W - s.width - 40, max(0, (300 - s.height) // 2)), s); f = f'{OUT}/label_{key}.png'; im.save(f); return f

bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 64; S.cycles.use_denoising = True; S.render.film_transparent = True; S.cycles.film_transparent_glass = True
S.render.resolution_x, S.render.resolution_y = 1300, 1040; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'; S.render.use_persistent_data = True
def mat(n, col, rough=.35, metal=0, coat=0, alpha=1, img=None, trans=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Alpha'].default_value = alpha; I['Coat Roughness'].default_value = .08
    if img: x = t.nodes.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(os.path.abspath(img)); t.links.new(x.outputs[0], I['Base Color'])
    return m
CREAM = mat('cream', (.83, .79, .68), .32, coat=.6); KEY = mat('key', (.90, .13, .02), .3, coat=.6); DARK = mat('dark', (.018, .02, .026), .5); METAL = mat('metal', (.7, .72, .75), .25, 1); GREY = mat('grey', (.35, .36, .38), .45); GLASS = mat('glass', (.75, .92, .95), .06, coat=1, alpha=.16); WHITE = mat('white', (.88, .88, .85), .35); BROWN = mat('tape', (.05, .022, .012), .35)
root = bpy.data.objects.new('root', None); S.collection.objects.link(root); G = {}
def add(o, group, m, bevel=0, seg=5, parent=None):
    o.data.materials.append(m); o.parent = parent or root; G.setdefault(group, []).append(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    for f in o.data.polygons: f.use_smooth = True
    n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); n.keep_sharp = True; return o
def box(x, y, z, w, h, d): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z)); o = bpy.context.object; o.scale = (w, h, d); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def cyl(x, y, z, r, d, v=64, axis='Z'): bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=(x, y, z), rotation={'Z': (0, 0, 0), 'X': (0, math.pi / 2, 0), 'Y': (math.pi / 2, 0, 0)}[axis]); return bpy.context.object
def cut(o, *by):
    for k in by: m = o.modifiers.new('c', 'BOOLEAN'); m.object = k; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; k.hide_render = True; k.parent = root
def rounded(o, r): b = o.modifiers.new('r', 'BEVEL'); b.width = r; b.segments = 8; b.limit_method = 'ANGLE'; return o
def text(s, x, y, z, size, group, m, font='Familjen_Grotesk'):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = .012; c.font = bpy.data.fonts.load(os.path.abspath(f'{FONTS}/{font}.ttf')); o = bpy.data.objects.new('t', c); S.collection.objects.link(o); o.location = (x, y, z); c.materials.append(m); o.parent = root; G.setdefault(group, []).append(o)
# x right, y up, z towards us; front face of the body at z = 0
# --- body
body = box(0, 0, -1.7, 15, 10.4, 3.4); well = rounded(box(-1.1, -.15, 0, 11.3, 7.5, 3.0), .3); cut(body, well); add(body, 'body', CREAM, .42, 8)
add(box(-1.1, -.15, -1.52, 11.2, 7.4, .06), 'body', DARK)
for x in (-1.1 - 2.12, -1.1 + 2.12):
    add(cyl(x, .1, -1.2, .30, .7), 'body', METAL, .04)
    for a in range(3): o = box(x, .1, -1.0, .78, .12, .3); o.rotation_euler[2] = a * math.pi / 3; add(o, 'body', WHITE)
for i, x in enumerate((-5.6, -3.5, -1.4, .7)): add(box(x, 5.35, -1.6, 1.8, .62, 1.7), 'body', KEY if i < 3 else GREY, .14)
wheel = cyl(4.9, 5.05, -1.6, 1.0, .9, 80, 'Z'); add(wheel, 'body', DARK, .08)
for j in range(7): add(box(6.05, -2.9 + j * .36, .0, 1.25, .13, .05), 'body', DARK, .03)
add(cyl(6.05, 3.35, .03, .62, .12), 'body', METAL, .04); add(cyl(6.05, 3.35, .10, .42, .10), 'body', KEY, .05); add(cyl(6.05, 1.65, .02, .13, .06), 'body', KEY, .02)
text('stereo', 5.42, .72, .005, .46, 'body', DARK); text('VEDANT', -6.6, -4.72, .005, .62, 'body', DARK); text('tape player', -3.75, -4.72, .005, .46, 'body', GREY)
add(cyl(7.55, -3.6, -1.7, .42, .35, 48, 'X'), 'body', METAL, .05); add(cyl(7.95, -3.6, -1.7, .26, .8, 48, 'X'), 'body', DARK, .06)
# --- door (positions 5 to 7 are framed 200 px further left, see pack_walkman.py), hinged on the left like a book
hinge = bpy.data.objects.new('hinge', None); S.collection.objects.link(hinge); hinge.location = (-7.05, 0, .1); hinge.parent = root
frame = box(5.95, -.15, .16, 12.0, 8.2, .34); hole = rounded(box(5.95, .1, .16, 9.2, 5.2, 1), .5); cut(frame, hole); hole.parent = hinge; add(frame, 'door', CREAM, .13, 6, hinge)
add(box(5.95, .1, .14, 9.5, 5.5, .10), 'door', GLASS, parent=hinge); add(box(11.55, -.15, .40, .3, 1.7, .22), 'door', KEY, .07, parent=hinge)
c = box(5.95, -3.42, .335, 6.2, .10, .02); add(c, 'door', KEY, parent=hinge)
# --- cassettes, sitting in the well
for key, (name, col, art, _) in TAPES.items():
    if ONLY and key not in ONLY and f'tape_{key}' not in ONLY: continue
    sh = mat('shell' + key, col, .28, coat=.7); X, Y, Z = -1.1, -.15, -.62; b = box(X, Y, Z, 10.2, 6.4, .95); H = [cyl(X + s * 2.12, Y + .25, Z, .52, 3) for s in (-1, 1)]; win = rounded(box(X, Y + .25, Z + .4, 2.2, 1.15, .5), .16); cut(b, *H, win); add(b, 'tape_' + key, sh, .16)
    pl = box(X, Y + .55, Z + .487, 9.4, 4.75, .03); H2 = [cyl(X + s * 2.12, Y + .25, Z, .60, 3) for s in (-1, 1)]; w2 = rounded(box(X, Y + .25, Z + .4, 2.4, 1.35, 2), .2); cut(pl, *H2, w2); lm = mat('l' + key, (1, 1, 1), .55, img=label(key)); add(pl, 'tape_' + key, lm)
    uv = pl.data.uv_layers.active or pl.data.uv_layers.new()
    for p in pl.data.polygons:
        for li in p.loop_indices: v = pl.data.vertices[pl.data.loops[li].vertex_index].co; uv.data[li].uv = (v.x / 9.4 + .5, v.y / 4.75 + .5)
    for s in (-1, 1): add(cyl(X + s * .72, Y + .25, Z + .28, .75, .05), 'tape_' + key, BROWN)
    add(box(X, Y + .25, Z + .44, 2.2, 1.15, .03), 'tape_' + key, GLASS)
    foot = box(X, Y - 2.62, Z + .52, 7.0, 1.12, .16)
    for v in foot.data.vertices:
        if v.co.y > 0: v.co.x *= .92
    add(foot, 'tape_' + key, sh, .06)
    for x, y in ((-4.75, 2.85), (4.75, 2.85), (-4.75, -2.85), (4.75, -2.85)): add(cyl(X + x, Y + y, Z + .48, .16, .05, 32), 'tape_' + key, METAL, .01)
    for x in (-2.4, 2.4): add(cyl(X + x, Y - 2.62, Z + .6, .26, .06, 32), 'tape_' + key, DARK)
# --- reels
for s in (-1, 1):
    X, Y, Z = -1.1 + s * 2.12, .1, -.42; ring = cyl(X, Y, Z, .50, .5); inn = cyl(X, Y, Z, .37, 2); cut(ring, inn); add(ring, 'reel', WHITE, .02)
    for a in range(6): t = a * math.pi / 3; o = box(X + .33 * math.cos(t), Y + .33 * math.sin(t), Z, .17, .11, .5); o.rotation_euler[2] = t; add(o, 'reel', WHITE, .015)
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-14, 18, 20), 5200, 10, (1, .97, .92)); lamp((18, 4, 16), 1500, 10, (.9, .95, 1)); lamp((-4, -16, 14), 500, 10)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .88, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 19.5; c.clip_end = 200; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam; cam.location = (-.4, .1, 60)
M = Matrix.Rotation(math.radians(17), 4, 'X') @ Matrix.Rotation(math.radians(-24), 4, 'Y'); root.matrix_world = M
def shoot(name, *groups):
    if ONLY and name not in ONLY: return
    for g, os_ in G.items():
        for o in os_: o.hide_render = g not in groups
    S.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
shoot('body', 'body')
for k in TAPES:
    if 'tape_' + k in G: shoot('tape_' + k, 'tape_' + k)
bpy.context.view_layer.update(); base = [o.matrix_basis.copy() for o in G['reel']]
for f in range(6):                                                      # 60 degrees brings the six teeth round to where they began
    for n, o in enumerate(G['reel']): T = Matrix.Translation((-1.1 + (-2.12 if n < 7 else 2.12), .1, 0)); o.matrix_basis = T @ Matrix.Rotation(math.radians(-10 * f), 4, 'Z') @ T.inverted() @ base[n]
    shoot(f'reel_{f}', 'reel')
for f, a in enumerate((0, 10, 24, 42, 62, 82, 98, 108)): hinge.rotation_euler[1] = -math.radians(a); cam.location.x = -.4 - (3 if f > 4 else 0); shoot(f'door_{f}', 'door')
p = [M @ Vector(q) for q in ((8.35, -3.6, -1.7), (0, 0, 0), (0, 1, 0), (-1.1, -.15, -.62))]; k = 1300 / 19.5; print('PX', [(round((v.x + .4) * k + 650, 1), round(520 - (v.y - .1) * k, 1)) for v in p])
