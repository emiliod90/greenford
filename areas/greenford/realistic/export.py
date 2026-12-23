import sys; sys.path.insert(0,'/home/claude/gw'); from common import *
bpy.ops.wm.open_mainfile(filepath=HERE+'scene_uv.blend')
import bmesh
for n in['props','train','tree','tree2']+[o.name for o in bpy.data.objects if o.name.startswith('man_')]:
    me=bpy.data.objects[n].data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0008); bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=math.radians(38))
me=bpy.data.objects['inside'].data
for v in me.vertices:
    if abs(v.co.z-.129)<.0015: v.co.z=.146
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=HERE+'site/world.glb',export_format='GLB',export_materials='EXPORT',export_image_format='NONE',export_normals=True,export_tangents=False,export_texcoords=True,export_yup=True,export_animations=False)

import gzip,base64,shutil
b=open(HERE+'site/world.glb','rb').read(); z=gzip.compress(b,9); t=base64.b64encode(z).decode(); json.dump({'glb':[t[i:i+100000] for i in range(0,len(t),100000)]},open(HERE+'site/model.json','w')); print('glb',len(b)/1e6,'gz',len(z)/1e6)
p=HERE+'site/walk.js'; j=open(p).read(); j=re.sub(r"Math\.min\(5, n / [\w.]+\)","Math.min(5, n / %d)"%(len(t)/5),j); open(p,'w').write(j)
for n in('creamtile','floortile','ballast','corrug'):
    for k in'cnr': shutil.copy(HERE+f'tex/{n}_{k}.jpg',HERE+'site/')
for f in('signs2.jpg','gutter.png'): shutil.copy(HERE+'tex/'+f,HERE+'site/')
shutil.copy(HERE+'world.json',HERE+'site/')
