"""A round brilliant-cut diamond stud, rendered once per ear per view. az = which way the stone faces (0 = camera, minus = image left)."""
import bpy,bmesh,math,sys
from mathutils import Vector,Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=72; S.cycles.max_bounces=16; S.cycles.transmission_bounces=16; S.cycles.use_denoising=False
S.render.film_transparent=True; S.cycles.film_transparent_glass=False; S.render.resolution_x=S.render.resolution_y=160; S.view_settings.view_transform='Standard'; S.render.image_settings.color_mode='RGBA'
def mat(n,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); o=t.nodes.new('ShaderNodeOutputMaterial'); b=t.nodes.new(k.pop('kind'))
    for a,v in k.items(): b.inputs[a].default_value=v
    t.links.new(b.outputs[0],o.inputs[0]); return m
glass=mat('d',kind='ShaderNodeBsdfGlass',IOR=2.2,Roughness=0.0,Color=(1,1,1,1)); metal=mat('m',kind='ShaderNodeBsdfAnisotropic',Color=(.86,.87,.9,1),Roughness=.12)
bm=bmesh.new(); P=lambda r,a,z:bm.verts.new((r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z))
for i in range(8): P(.56,45*i,.36); P(.80,45*i+22.5,.23); P(.22,45*i+22.5,-.68)
for i in range(16): P(1,22.5*i,.02); P(1,22.5*i,-.02)
P(0,0,-.88); bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.dissolve_limit(bm,angle_limit=.02,verts=bm.verts,edges=bm.edges)
me=bpy.data.meshes.new('d'); bm.to_mesh(me); gem=bpy.data.objects.new('d',me); me.materials.append(glass); S.collection.objects.link(gem); parts=[gem]
for i in range(4):
    a=math.radians(45+90*i); bpy.ops.mesh.primitive_cylinder_add(radius=.095,depth=.62,location=(1.0*math.cos(a),1.0*math.sin(a),-.17)); parts.append(bpy.context.object)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.125,location=(.96*math.cos(a),.96*math.sin(a),.14)); parts.append(bpy.context.object)
bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=.5,radius2=.98,depth=.6,location=(0,0,-.42)); parts.append(bpy.context.object)
for o in parts[1:]:
    o.data.materials.append(metal)
    for f in o.data.polygons: f.use_smooth=True
root=bpy.data.objects.new('r',None); S.collection.objects.link(root)
for o in parts: o.parent=root
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; T=w.node_tree; bg=T.nodes['Background']; bg.inputs[1].default_value=1.0
co=T.nodes.new('ShaderNodeTexCoord'); v=T.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=2.6; r=T.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation='CONSTANT'
sep=T.nodes.new('ShaderNodeSeparateColor'); T.links.new(co.outputs['Generated'],v.inputs['Vector']); T.links.new(v.outputs['Color'],sep.inputs[0]); T.links.new(sep.outputs[0],r.inputs[0]); T.links.new(r.outputs[0],bg.inputs[0])
E=r.color_ramp.elements; E[0].position=0; E[0].color=(.10,.13,.20,1); E[1].position=.22; E[1].color=(.42,.52,.68,1)
for p,c in ((.45,(.85,.92,1,1)),(.68,(1.5,1.5,1.5,1)),(.86,(1.15,.95,.8,1)),(.93,(.75,.95,1.3,1))): e=E.new(p); e.color=c
def lamp(d,size,e,c=(1,1,1)):
    l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=e; l.color=c; o=bpy.data.objects.new('l',l); S.collection.objects.link(o); v=Vector(d).normalized()*6; o.location=v; o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
for d,s,e,c in [(d,s,e*.45,c) for d,s,e,c in [((-3,4,4),2.2,900,(1,1,1)),((3,3,5),1.4,500,(1,.97,.93)),((0,-2,6),1,160,(.85,.92,1)),((5,0,2),1.6,420,(.9,.95,1)),((-5,-1,2),1.6,420,(1,.95,.95)),((1,6,1),2,400,(1,1,1)),((-1.5,1,6),.7,220,(1,1,1))]]: lamp(d,s,e,c)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=3; co=bpy.data.objects.new('c',cam); co.location=(0,0,10); S.collection.objects.link(co); S.camera=co
A={'0L':-50,'0R':50,'7':-8,'1':8,'6':38,'2':-38,'5':78,'3':-78}
for k,az in A.items():
    if len(sys.argv)>2 and k not in sys.argv[2:]: continue
    root.matrix_world=Matrix.Rotation(math.radians(az),4,'Y')@Matrix.Rotation(math.radians(-6),4,'X')@Matrix.Rotation(math.radians(9),4,'Z'); S.render.filepath=f'{sys.argv[1]}/{k}.png'; bpy.ops.render.render(write_still=True)
