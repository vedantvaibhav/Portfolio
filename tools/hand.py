"""His hand and forearm holding the tape player by its right end, in the same view as tools/walkman.py.
usage: python3 tools/hand.py OUTDIR [samples]      hand.png is 1700x2300 at the player's scale; its top left corner is (0, -100) in the player's picture
"""
import bpy, math, sys
from mathutils import Vector, Matrix, Euler
OUT = sys.argv[1]; SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 64
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = SAMPLES; S.cycles.use_denoising = True; S.render.film_transparent = True
S.render.resolution_x, S.render.resolution_y = 1700, 2300; S.view_settings.view_transform = 'Standard'; S.render.image_settings.color_mode = 'RGBA'
lin = lambda c: tuple((v / 255 / 12.92 if v < 10 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c)
root = bpy.data.objects.new('root', None); S.collection.objects.link(root)
def skin():
    m = bpy.data.materials.new('skin'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; I = b.inputs
    I['Roughness'].default_value = .46; I['Subsurface Weight'].default_value = .22; I['Subsurface Radius'].default_value = (1.0, .32, .18); I['Subsurface Scale'].default_value = .35; I['Coat Weight'].default_value = .06
    a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'warm'; r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*lin((214, 143, 108)), 1); r.color_ramp.elements[1].color = (*lin((222, 134, 106)), 1)
    n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5.5; n.inputs['Detail'].default_value = 5; u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .05; u.inputs['Distance'].default_value = .05
    t.links.new(a.outputs['Fac'], r.inputs[0]); t.links.new(r.outputs[0], I['Base Color']); t.links.new(n.outputs[0], u.inputs['Height']); o = t.nodes.new('ShaderNodeAttribute'); o.attribute_name = 'fold'; v = t.nodes.new('ShaderNodeBump'); v.inputs['Strength'].default_value = .5; v.inputs['Distance'].default_value = .10; v.invert = True
    t.links.new(o.outputs['Fac'], v.inputs['Height']); t.links.new(u.outputs[0], v.inputs['Normal']); t.links.new(v.outputs[0], I['Normal']); return m
def flat(name, c, rough, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Subsurface Weight'].default_value = .1; return m
# a chain of balls, dense enough that the surface between them is smooth: (point, radius) stations
def chain(st, step=.10):
    P = []; pts = [Vector(p) for p, _ in st]; rs = [r for _, r in st]
    for i in range(len(st) - 1):
        a, b = pts[i], pts[i + 1]; p0, p3 = pts[max(0, i - 1)], pts[min(len(st) - 1, i + 2)]; n = max(2, int((b - a).length / step))
        for k in range(n):
            t = k / n; q = .5 * ((2 * a) + (b - p0) * t + (2 * p0 - 5 * a + 4 * b - p3) * t * t + (3 * a - p0 - 3 * b + p3) * t ** 3); P.append((q, rs[i] + (rs[i + 1] - rs[i]) * (t * t * (3 - 2 * t))))
    return P + [(pts[-1], rs[-1])]
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12); proto = bpy.context.object.data; bpy.context.object.hide_render = True; bpy.data.objects.remove(bpy.context.object)
def blob(name, balls, voxel=.10, smooth=6):
    V, F = [], []; pv = [v.co.copy() for v in proto.vertices]; pf = [tuple(p.vertices) for p in proto.polygons]
    for q, r in balls: o = len(V); V += [tuple(q + v * r) for v in pv]; F += [tuple(o + i for i in f) for f in pf]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); ob = bpy.data.objects.new(name, me); S.collection.objects.link(ob); ob.parent = root
    r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True; s = ob.modifiers.new('s', 'SMOOTH'); s.iterations = smooth; s.factor = .5; return ob
# x right, y up, z towards us; the player is 15 x 10.4 x 3.4 with its front at z = 0 and its right end at x = 7.5
Y = [3.55, 1.72, -.08, -1.72]; RAD = [.93, .97, .93, .82]; TIP = [5.35, 4.95, 5.2, 5.75]; KN = [(9.9, 3.1, -3.3), (10.35, 1.2, -3.6), (10.3, -.7, -3.9), (9.9, -2.5, -4.1)]
balls = []; W = Vector((9.9, -9.6, -5.6))
for y, r, tip, k in zip(Y, RAD, TIP, KN):
    balls += chain([((k[0] - .3, k[1] - .5, k[2] - .6), r * 1.18), (k, r * 1.16), ((9.75, y + .05, -1.0), r * 1.0), ((9.35, y, .62), r * 1.13), ((8.35, y - .03, 1.18), r * .94), ((7.35, y - .06, 1.20), r * 1.0), ((6.55, y - .10, 1.06), r * .87), ((tip + .55, y - .14, .92), r * .88), ((tip, y - .17, .80), r * .74)])
for k, w in zip(KN, (1.0, .35, -.35, -.95)): balls += chain([(k, 1.28), ((k[0] - .1, k[1] - 3.4, k[2] - .5), 1.55), ((W.x + w * .9, W.y + 1.2, W.z + .1), 1.60)], .22)
balls += chain([((8.9, -3.4, -4.6), 1.7), ((9.3, -6.4, -5.0), 1.9), ((W.x, W.y + .6, W.z), 2.0)], .2)                    # heel of the hand
balls += chain([((8.1, 1.6, -5.0), .9), ((7.9, -1.2, -5.0), 1.25), ((8.6, -4.2, -4.9), 1.5)], .15)                      # thumb, behind the player
arm = lambda dx, r0, r1, r2: chain([((W.x + dx, W.y + 1.4, W.z), r0), ((W.x + dx * 1.05 + .35, W.y - 3.2, W.z - .1), r0 * .98), ((W.x + dx * 1.3 + .9, W.y - 10, W.z - .2), r1), ((W.x + dx * 1.5 + 1.6, W.y - 20, W.z - .4), r2)], .3)
balls += arm(-.55, 1.75, 2.35, 2.85) + arm(.55, 1.75, 2.35, 2.85)
hand = blob('hand', balls); SK = skin(); hand.data.materials.append(SK)
# knuckles and fingertips are a little pinker
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(hand.evaluated_get(dg)); hand.modifiers.clear(); hand.data = me
at = me.attributes.new('warm', 'FLOAT', 'POINT'); warm = [Vector((9.35, y, .9)) for y in Y] + [Vector((t + .2, y - .15, 1.2)) for t, y in zip(TIP, Y)] + [Vector(k) for k in KN]
for i, v in enumerate(me.vertices): at.data[i].value = min(1, sum(math.exp(-((v.co - w).length / .95) ** 2) for w in warm))
fo = me.attributes.new('fold', 'FLOAT', 'POINT')
for i, v in enumerate(me.vertices):
    q = v.co
    if q.z > .9 and q.y > -2.9: fo.data[i].value = min(1, sum(math.exp(-((q.x - x - .10 * math.sin(q.y * 3)) / .055) ** 2) * g for x, g in ((7.62, .7), (7.32, 1), (7.04, .6))) * max(0, 1 - min(abs(q.y - y) for y in Y) / .72))
for p in me.polygons: p.use_smooth = True
NAIL = flat('nail', lin((240, 184, 160)), .22, .5)
for y, r, t in zip(Y, RAD, TIP):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(t + .30, y - .02, .86 + r * .66)); o = bpy.context.object; o.scale = (r * .76, r * .60, r * .27); o.rotation_euler = (math.radians(-10), math.radians(-14), 0); o.data.materials.append(NAIL); o.parent = root
    for p in o.data.polygons: p.use_smooth = True
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1.7)); body = bpy.context.object; body.scale = (15, 10.4, 3.4); body.is_holdout = True; body.parent = root; b = body.modifiers.new('b', 'BEVEL'); b.width = .03
def lamp(p, e, size, c=(1, 1, 1)):
    l = bpy.data.lights.new('l', 'AREA'); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
lamp((-14, 18, 20), 5200, 9, (1, .96, .9)); lamp((20, 2, 14), 1300, 10, (.9, .95, 1)); lamp((-4, -20, 14), 420, 10, (1, .9, .85))
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.86, .88, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
k = 19.5 / 1300; c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2300 * k; c.clip_end = 200; cam = bpy.data.objects.new('c', c); S.collection.objects.link(cam); S.camera = cam
cam.location = (-.4 + (850 - 650) * k, .1 - (-100 + 1150 - 520) * k, 60); root.matrix_world = Matrix.Rotation(math.radians(17), 4, 'X') @ Matrix.Rotation(math.radians(-24), 4, 'Y')
S.render.filepath = f'{OUT}/hand.png'; bpy.ops.render.render(write_still=True)
