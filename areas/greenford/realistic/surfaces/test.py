"""test.py <tex dir> <out dir> names... : 6x3 m wall + 12x12 m floor at eye height, sun from the left"""
import bpy,sys,math
T,O=sys.argv[1:3]; M=dict(redbrick=1.8,brownbrick=1.8,bluebrick=1.8,whitebrick=1.8,buffstone=2.6,slabs=1.8,blockpave=2,creamtile=1.2,rooftile=2.6,asphalt=3.2,concrete=3,grass=4,floortile=1.2,ballast=2.4,corrug=1.8)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=8; c.use_denoising=True; c.max_bounces=2; s.render.resolution_x,s.render.resolution_y=640,360; s.render.threads_mode='FIXED'; s.render.threads=2; s.view_settings.view_transform='AgX'
def plane(n,vs,uv):
    m=bpy.data.meshes.new(n); m.from_pydata(vs,[],[(0,1,2,3)]); l=m.uv_layers.new(); [setattr(l.data[i],'uv',uv[i]) for i in range(4)]; o=bpy.data.objects.new(n,m); s.collection.objects.link(o); return o
sq=lambda w,h:[(0,0),(w,0),(w,h),(0,h)]
wall=plane('w',[(-3,0,0),(3,0,0),(3,0,3),(-3,0,3)],sq(6,3)); floor=plane('f',[(-6,-12,0),(6,-12,0),(6,0,0),(-6,0,0)],sq(12,12))
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.6,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
L=bpy.data.lights.new('s','SUN'); L.energy=4.2; L.angle=.01; L.color=(1,.95,.86); lo=bpy.data.objects.new('s',L); s.collection.objects.link(lo); lo.rotation_euler=(math.radians(48),0,math.radians(-58))
cam=bpy.data.cameras.new('c'); cam.lens=24; co=bpy.data.objects.new('c',cam); s.collection.objects.link(co); co.location=(-.9,-5.0,1.6); co.rotation_euler=(math.radians(84),0,math.radians(-10)); s.camera=co
for n in sys.argv[3:] or M:
    m=bpy.data.materials.new(n); m.use_nodes=True; N,K=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/M[n],)*3; K.new(tc.outputs['UV'],mp.inputs[0])
    def im(k,cs):
        t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{T}/{n}_{k}.jpg'); t.image.colorspace_settings.name=cs; K.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    K.new(im('c','sRGB'),b.inputs['Base Color']); K.new(im('r','Non-Color'),b.inputs['Roughness']); nm=N.new('ShaderNodeNormalMap'); K.new(im('n','Non-Color'),nm.inputs['Color']); K.new(nm.outputs[0],b.inputs['Normal'])
    for o in(wall,floor): o.data.materials.clear(); o.data.materials.append(m)
    s.render.filepath=f'{O}/{n}.png'; bpy.ops.render.render(write_still=True)
