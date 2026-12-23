import bpy,math,json,re
from mathutils import Vector
HERE='/home/claude/gw/'
src=open(HERE+'build.py').read(); COL=eval(re.search(r'COL=(dict\(.*?\))\nclass',src,re.S).group(1))
SUN=Vector((-0.342*.743,-0.940*.743,.669)).normalized()
def img(p,nc=False):
    i=bpy.data.images.load(HERE+'tex/'+p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
TEX=['redbrick','brownbrick','bluebrick','whitebrick','buffstone','slabs','blockpave','creamtile','rooftile','asphalt','concrete','grass','floortile','ballast','corrug','platfloor']
def mats():
    for m in bpy.data.materials:
        m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0],o.inputs[0]); n=m.name
        b.inputs['Roughness'].default_value=.6
        def tx(f,nc=False): t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(f,nc); return t
        if n in TEX:
            n0=n; n='asphalt' if n=='platfloor' else n; t=tx(n+'_c.jpg'); g=tx('macro.jpg',True); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.09,.09,.09); g.projection='BOX'; g.projection_blend=.3
            nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],g.inputs[0]); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.84; mr.inputs['To Max'].default_value=1.14; nt.links.new(g.outputs[0],mr.inputs[0])
            mx=nt.nodes.new('ShaderNodeVectorMath'); mx.operation='SCALE'; nt.links.new(t.outputs[0],mx.inputs[0]); nt.links.new(mr.outputs[0],mx.inputs['Scale']); nt.links.new(mx.outputs[0],b.inputs['Base Color'])
            r=tx(n+'_r.jpg',True); nt.links.new(r.outputs[0],b.inputs['Roughness']); q=tx(n+'_n.jpg',True); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map='UVMap'; nt.links.new(q.outputs[0],nm.inputs[1]); nt.links.new(nm.outputs[0],b.inputs['Normal'])
        elif n in('signs','signs2','interior'):
            t=tx(n+'.jpg'); nt.links.new(t.outputs[0],b.inputs['Base Color'])
            if n=='interior': nt.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=.45
        elif n=='leaf':
            t=tx('leaf.png'); nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[1],b.inputs['Alpha'])
        elif n in('glassd','glassc','carglass','glassshop','gutter'):
            b.inputs['Base Color'].default_value=(.02,.025,.03,1); b.inputs['Roughness'].default_value=.03; b.inputs['Alpha'].default_value=dict(gutter=0,glassshop=.12,glassd=.35,glassc=.15,carglass=1)[n]
        elif n=='glassblock':
            b.inputs['Alpha'].default_value=.18; b.inputs['Base Color'].default_value=(.8,.84,.78,1)
        elif n=='sigg': b.inputs['Emission Color'].default_value=(.05,1,.35,1); b.inputs['Emission Strength'].default_value=6
        else:
            c=COL.get(n,(.5,.5,.5)); b.inputs['Base Color'].default_value=(*c,1)
            if n.startswith('car') or n in('red',): b.inputs['Coat Weight'].default_value=1; b.inputs['Roughness'].default_value=.35
            if n=='glow': b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=17
def lights(sun=True,sky=True):
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputWorld'); bg=nt.nodes.new('ShaderNodeBackground'); nt.links.new(bg.outputs[0],o.inputs[0]); bg.inputs[1].default_value=1.0 if sky else 0
    e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=img('sky.hdr'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,1); mp.inputs['Rotation'].default_value=(0,0,0)
    # our map: u=az/2pi with az from +Y towards +X. blender: u=atan2(y,-x)/2pi+.5 
    m=nt.nodes.new('ShaderNodeSeparateXYZ'); c=nt.nodes.new('ShaderNodeCombineXYZ'); neg=nt.nodes.new('ShaderNodeMath'); neg.operation='MULTIPLY'; neg.inputs[1].default_value=-1
    nt.links.new(tc.outputs['Generated'],m.inputs[0]); nt.links.new(m.outputs[1],neg.inputs[0]); nt.links.new(m.outputs[0],c.inputs[1]) ; nt.links.new(neg.outputs[0],c.inputs[0]); nt.links.new(m.outputs[2],c.inputs[2]); 
    nt.links.new(c.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0])
    if sun:
        l=bpy.data.lights.new('sun','SUN'); l.energy=5.2; l.color=(1,.93,.82); l.angle=.0095; ob=bpy.data.objects.new('sun',l); sc.collection.objects.link(ob); ob.rotation_mode='QUATERNION'; ob.rotation_quaternion=SUN.to_track_quat('Z','Y')
def plant():
    for n in list(bpy.data.objects):
        if n.name.startswith('man_') or n.name=='tree2': n.hide_render=True
    t=bpy.data.objects['tree']
    for x,y,s,r in json.load(open(HERE+'world.json'))['trees']:
        o=bpy.data.objects.new('t',t.data); bpy.context.scene.collection.objects.link(o); o.location=(x,y,0); o.scale=(s,s,s); o.rotation_euler=(0,0,r)
    t.hide_render=True
