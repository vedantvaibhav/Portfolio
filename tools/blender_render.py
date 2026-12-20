"""Render the clay head in Blender (Cycles): stills and a turntable image sequence.

usage: python3 tools/blender_render.py HEAD.glb OUT_DIR [--turn N] [--size PX]
       [--samples S] [--stills] [--subsurf 1]

HEAD.glb is the softened head from tools/build_head.py (vertex colours, eye
openings painted white). The eyeballs are added here from
assets/head/scene.json. Frames are rendered on transparency, so they drop
straight into the image-sequence player (tools/build_seq.py).

Needs the `bpy` package (pip install bpy==5.3.1).
"""
import argparse, json, math, os, sys
import bpy
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser()
ap.add_argument('head'); ap.add_argument('out')
ap.add_argument('--turn', type=int, default=0, help='frames for a 360 turntable (0 = none)')
ap.add_argument('--size', type=int, default=900)
ap.add_argument('--samples', type=int, default=48)
ap.add_argument('--stills', action='store_true')
ap.add_argument('--only', default='', help='comma-separated still names to render')
ap.add_argument('--eye-limit', type=float, default=20, help='how far (degrees) the eyes follow the camera')
ap.add_argument('--shot', default='bust', choices=['bust', 'close'], help='framing of the turntable')
ap.add_argument('--subsurf', type=int, default=1)
ap.add_argument('--look', default='AgX - Medium High Contrast')
a = ap.parse_args()
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
scene_cfg = json.load(open(os.path.join(root, 'assets/head/scene.json')))
os.makedirs(a.out, exist_ok=True)

def hexc(h, alpha=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [alpha]

def three(v):  # three.js (y up, face toward +z) -> Blender (z up, face toward -y)
    return Vector((v[0], -v[2], v[1]))

# ---- head: a sculpted .blend (tools/sculpt_head.py) or the plain soft .glb ----
if a.head.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.head))
    head = bpy.data.objects['head']
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.head)
    head = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
sc = bpy.context.scene
for p in head.data.polygons: p.use_smooth = True
if a.subsurf:
    m = head.modifiers.new('subsurf', 'SUBSURF'); m.levels = m.render_levels = a.subsurf
col = head.data.color_attributes[0].name

def principled(name):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    return mat, mat.node_tree.nodes['Principled BSDF'], mat.node_tree

mat, bsdf, nt = principled('clay')
vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = col
# the painted colours read a little pink under warm light: nudge toward a
# warmer brown. A touch of subsurface makes the clay glow at the edges.
hsv = nt.nodes.new('ShaderNodeHueSaturation')
hsv.inputs['Hue'].default_value = 0.505
hsv.inputs['Saturation'].default_value = 1.05
hsv.inputs['Value'].default_value = 0.86
nt.links.new(vc.outputs['Color'], hsv.inputs['Color'])
nt.links.new(hsv.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.25)
bsdf.inputs['Roughness'].default_value = 0.55
bsdf.inputs['Subsurface Weight'].default_value = 0.12
bsdf.inputs['Subsurface Scale'].default_value = 0.012
bsdf.inputs['Specular IOR Level'].default_value = 0.35
bsdf.inputs['Sheen Weight'].default_value = 0.15
bsdf.inputs['Sheen Roughness'].default_value = 0.5
head.data.materials.clear(); head.data.materials.append(mat)

# ---- turntable rig: everything that turns hangs off this empty ----
rig = bpy.data.objects.new('rig', None); sc.collection.objects.link(rig)
head.parent = rig

# ---- eyeballs ----
eyes_cfg = scene_cfg['eyes']; iris = eyes_cfg['iris']
emat, ebsdf, ent = principled('eye')
tc = ent.nodes.new('ShaderNodeTexCoord')
nrm = ent.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
sep = ent.nodes.new('ShaderNodeSeparateXYZ')
ramp = ent.nodes.new('ShaderNodeValToRGB')
ent.links.new(tc.outputs['Object'], nrm.inputs[0])
ent.links.new(nrm.outputs['Vector'], sep.inputs[0])
ent.links.new(sep.outputs['Z'], ramp.inputs['Fac'])     # z = cos(angle from the gaze)
cr = ramp.color_ramp; cr.interpolation = 'EASE'
# big cartoon irises like the character sheet: dark rim, amber toward the pupil
sculpted = [bpy.data.objects.get(k) for k in ('eye_R', 'eye_L')]
sculpted = [o for o in sculpted if o]
iris_a = math.radians(sculpted[0]['iris_deg'] if sculpted else 33)
pupil_a = math.radians(sculpted[0]['pupil_deg'] if sculpted else 13)
ci, cp = math.cos(iris_a), math.cos(pupil_a)
stops = [(0.0, iris['sclera']), (ci - 0.015, iris['sclera']),
         (ci, iris['irisDark']), (ci + 0.3 * (cp - ci), iris['iris']),
         (cp - 0.12 * (cp - ci), '#8a5226'), (cp, '#0b0604'), (1.0, '#0b0604')]
cr.elements[0].position, cr.elements[0].color = stops[0][0], hexc(stops[0][1])
cr.elements[1].position, cr.elements[1].color = stops[-1][0], hexc(stops[-1][1])
for pos, c in stops[1:-1]:
    e = cr.elements.new(pos); e.color = hexc(c)
ent.links.new(ramp.outputs['Color'], ebsdf.inputs['Base Color'])
ebsdf.inputs['Roughness'].default_value = 0.35
ebsdf.inputs['Coat Weight'].default_value = 1.0
ebsdf.inputs['Coat Roughness'].default_value = 0.03

eye_objs = list(sculpted)
if not eye_objs:
    for s in eyes_cfg['spheres']:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=s['r'] * eyes_cfg.get('scale', 1))
        e = bpy.context.object; e.location = three(s['c'])
        for p in e.data.polygons: p.use_smooth = True
        eye_objs.append(e)
for e in eye_objs:
    e.parent = rig
    e.data.materials.clear(); e.data.materials.append(emat)
    # each eye has its own target: at rest it looks out through the middle of its
    # opening (`rest`, set by the sculpt), and both turn together to follow the camera
    tg = bpy.data.objects.new('look_' + e.name, None); sc.collection.objects.link(tg); tg.parent = rig
    t = e.constraints.new('TRACK_TO'); t.target = tg; t.track_axis = 'TRACK_Z'; t.up_axis = 'UP_Y'
    e['_target'] = tg.name
eye_mid = sum((e.location for e in eye_objs), Vector()) / len(eye_objs)

# ---- teeth (sculpted heads only) ----
teeth = bpy.data.objects.get('teeth')
if teeth:
    tmat, tb, _ = principled('teeth')
    tb.inputs['Base Color'].default_value = hexc('#f1eadc')
    tb.inputs['Roughness'].default_value = 0.3
    tb.inputs['Subsurface Weight'].default_value = 0.3
    tb.inputs['Subsurface Radius'].default_value = (1.0, 0.8, 0.6)
    tb.inputs['Subsurface Scale'].default_value = 0.006
    tb.inputs['Coat Weight'].default_value = 0.4
    tb.inputs['Coat Roughness'].default_value = 0.15
    teeth.data.materials.clear(); teeth.data.materials.append(tmat)
    teeth.parent = rig
gums = bpy.data.objects.get('gums')
if gums:
    gmat, gb, _ = principled('gums')
    gb.inputs['Base Color'].default_value = hexc('#a8504c')
    gb.inputs['Roughness'].default_value = 0.4
    gb.inputs['Subsurface Weight'].default_value = 0.2
    gb.inputs['Subsurface Radius'].default_value = (1.0, 0.4, 0.3)
    gb.inputs['Subsurface Scale'].default_value = 0.006
    gums.data.materials.clear(); gums.data.materials.append(gmat)
    gums.parent = rig

# ---- lights (warm key, cool rim/fill, soft sky) ----
def sun(name, color, strength, direction_from, angle):
    d = bpy.data.lights.new(name, 'SUN'); d.color = hexc(color)[:3]; d.energy = strength; d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.rotation_euler = (-Vector(direction_from)).to_track_quat('-Z', 'Y').to_euler()
    return o
sun('key', '#ffd9c6', 3.6, three([5, 8, 5]), 12)
sun('fill', '#9fc6ff', 2.2, three([-5, 4, -4]), 20)
sun('front', '#fff4ec', 0.9, three([-2, 1, 6]), 40)
# a catchlight for the eyes: a bright disc up to our right that only shows in reflections
cl = bpy.data.meshes.new('catch'); clo = bpy.data.objects.new('catch', cl); sc.collection.objects.link(clo)
import bmesh as _bm
b = _bm.new(); _bm.ops.create_circle(b, cap_ends=True, segments=48, radius=0.55); b.to_mesh(cl); b.free()
clo.location = three([1.6, 2.2, 4.0]); clo.rotation_euler = (Vector((0, 0, 0.66)) - clo.location).to_track_quat('Z', 'Y').to_euler()
cm = bpy.data.materials.new('catch'); cm.use_nodes = True
cn = cm.node_tree.nodes; cn.clear()
em = cn.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 14
co_ = cn.new('ShaderNodeOutputMaterial'); cm.node_tree.links.new(em.outputs[0], co_.inputs['Surface'])
cl.materials.append(cm)
for k in ('visible_camera', 'visible_diffuse', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
    setattr(clo, k, False)
world = bpy.data.worlds.new('world'); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; bg = wn['Background']
grad_tc = wn.new('ShaderNodeTexCoord'); gsep = wn.new('ShaderNodeSeparateXYZ'); gramp = wn.new('ShaderNodeValToRGB')
mr = wn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1
world.node_tree.links.new(grad_tc.outputs['Generated'], gsep.inputs[0])
world.node_tree.links.new(gsep.outputs['Z'], mr.inputs['Value'])
world.node_tree.links.new(mr.outputs['Result'], gramp.inputs['Fac'])
gramp.color_ramp.elements[0].color = hexc('#5a5246'); gramp.color_ramp.elements[1].color = hexc('#eef0f2')
world.node_tree.links.new(gramp.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 0.75

# ---- render settings ----
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = a.look
except TypeError: pass

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
sc.camera = cam

def frame_cam(target, dist, lens, yaw=0.0, pitch=0.0, w=None, h=None):
    """camera at `dist` from `target`, orbiting by yaw/pitch (deg) round it"""
    sc.render.resolution_x = w or a.size; sc.render.resolution_y = h or a.size
    cam_d.lens = lens
    y, p = math.radians(yaw), math.radians(pitch)
    off = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p))) * dist
    cam.location = Vector(target) + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()

def set_turn(deg):
    """turn the head `deg` to his left (as seen by us: towards our right), eyes on the camera within limits"""
    rig.rotation_euler = (0, 0, math.radians(-deg))
    bpy.context.view_layer.update()
    # where the camera is, in the head's own frame; the eyes follow it up to --eye-limit
    local = rig.matrix_world.inverted() @ cam.location
    d = local - eye_mid
    yaw = math.atan2(d.x, -d.y); lim = math.radians(a.eye_limit)
    yaw = max(-lim, min(lim, yaw))
    pitch = math.atan2(d.z, max(0.3, math.hypot(d.x, d.y))) * 0.6
    for e in eye_objs:
        rest = Vector(e['rest']) if 'rest' in e.keys() else Vector((0, -1, 0))
        g = Matrix.Rotation(-yaw, 3, 'Z') @ rest
        g.z += math.tan(pitch)
        bpy.data.objects[e['_target']].location = e.location + g.normalized() * 3

def render(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('wrote', path, flush=True)

# a bust from the top of the hair to the bottom of the model
bb = [head.matrix_world @ Vector(c) for c in head.bound_box]
zmin, zmax = min(v.z for v in bb), max(v.z for v in bb)
bust_c = Vector((0, 0, (zmin + zmax) / 2))
face_c = Vector((0, 0, eye_mid.z + 0.01))
CLOSE = 1.75   # camera distance for head close-ups (85 mm)
BUST = max(3.2, (zmax - zmin) * 1.06 / 2 / math.tan(math.atan(18 / 85)))   # far enough to fit the whole bust

if a.stills:
    for name, deg, tgt, dist, lens in [('front_close', 0, face_c, CLOSE, 85), ('34_close', 35, face_c, CLOSE, 85),
                                       ('bust_front', 0, bust_c, BUST, 85), ('profile_close', 90, face_c, CLOSE, 85),
                                       ('bust_34', 35, bust_c, BUST, 85), ('back_bust', 180, bust_c, BUST, 85)]:
        if a.only and name not in a.only.split(','): continue
        frame_cam(tgt, dist, lens)
        set_turn(deg)
        render(os.path.join(a.out, name + '.png'))

if a.turn:
    if a.shot == 'bust': frame_cam(bust_c, BUST, 85, w=int(a.size * 0.75), h=a.size)
    else: frame_cam(face_c, BUST, 85 * BUST / CLOSE)   # same distance as the bust, so the two sets line up when they cross-fade
    d = os.path.join(a.out, a.shot); os.makedirs(d, exist_ok=True)
    for i in range(a.turn):
        set_turn(360 * i / a.turn)
        render(os.path.join(d, f'{i:03d}.png'))
