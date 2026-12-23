import sys; sys.path.insert(0,'/home/claude/gw'); from common import *; import numpy as np,time
# usage: bake.py uv | bake.py <object> <size> <samples> <tag>
bpy.ops.wm.open_mainfile(filepath=HERE+('scene.blend' if sys.argv[1]=='uv' else 'scene_uv.blend'))
if sys.argv[1]=='uv':
    for n in('static','inside'):
        bpy.ops.object.select_all(action='DESELECT'); ob=bpy.data.objects[n]; uv=ob.data.uv_layers.new(name='LM'); ob.data.uv_layers.active=uv; bpy.context.view_layer.objects.active=ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,margin_method='FRACTION',island_margin=.0007,area_weight=0,correct_aspect=False,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); ob.data.uv_layers['UVMap'].active_render=True
        print(n,'area',sum(p.area for p in ob.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=HERE+'scene_uv.blend'); sys.exit()
name,N,spp,tag=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
ob=bpy.data.objects[name]; ob.data.uv_layers.active=ob.data.uv_layers['LM']; mats(); plant(); bpy.data.objects['train'].hide_render=True
for m in bpy.data.materials:
    if m.name=='glow': m.cycles.emission_sampling='FRONT_BACK'
    elif m.name=='interior': m.cycles.emission_sampling='NONE'
sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles; c.samples=spp; c.max_bounces=5; c.transparent_max_bounces=8; c.sample_clamp_indirect=2.5; c.use_light_tree=True; c.use_adaptive_sampling=False; b=sc.render.bake; b.use_pass_color=False; b.margin=6; b.use_clear=True
im=bpy.data.images.new('lm',N,N,float_buffer=True,alpha=True)
for m in ob.data.materials: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n; n.select=True
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=ob; ob.select_set(True)
def go(part,sun,sky,d):
    for o in list(bpy.data.objects):
        if o.name.startswith('sun'): bpy.data.objects.remove(o)
    lights(sun,sky); b.use_pass_direct=d; b.use_pass_indirect=True
    if not sky:
        for m in bpy.data.materials:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=0
    t=time.time(); bpy.ops.object.bake(type='DIFFUSE'); a=np.empty(N*N*4,'f4'); im.pixels.foreach_get(a); np.save(HERE+f'lm_{tag}_{part}.npy',a.reshape(N,N,4)); print(tag,part,time.time()-t,flush=True)
go('sky',False,True,True)
if len(sys.argv)<6: go('sun',True,False,False)
