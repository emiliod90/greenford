# rebuilds only the small things (props) and the placement list, leaving the light-baked street untouched
import re,sys
t=open('/home/claude/gw/build.py').read()
a=t.index('def lamp(x,y,rot'); b=t.index('for a in((-5.35,-30.4,0)')
new='''PUT=[]
def put(k,x,y,r=0,z=K,s=None): PUT.append([k,round(float(x),3),round(float(y),3),round(float(r),4),z]+([s] if s else []))
def sq(x,y,r): coll([(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r)])
def lamp(x,y,rot,h=8.2): put('lamp',x,y,rot); sq(x,y,.12)
def bollard(x,y): put('bollard',x,y); rect(x-.1,x+.1,y-.1,y+.1)
def rail(a,b):
    n=max(1,round(math.dist(a,b)/1.9)); r=math.atan2(b[1]-a[1],b[0]-a[0])
    for i in range(n): put('railing',lerp(a[0],b[0],i/n),lerp(a[1],b[1],i/n),r,K,math.dist(a,b)/n/1.9)
    put('railpost',b[0],b[1],r); dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy); nx_,ny_=-dy/l*.08,dx/l*.08; coll([(a[0]+nx_,a[1]+ny_),(b[0]+nx_,b[1]+ny_),(b[0]-nx_,b[1]-ny_),(a[0]-nx_,a[1]-ny_)])
def signal(x,y,rot,z=K): put('signal',x,y,rot); sq(x,y,.1)
'''
t=t[:a]+new+t[b:]
t=re.sub(r"def binn\(x,y\):.*","def binn(x,y): put('bin',x,y); rect(x-.3,x+.3,y-.3,y+.3)",t); t=re.sub(r"def postbox\(x,y\):.*","def postbox(x,y): put('postbox',x,y); rect(x-.26,x+.26,y-.26,y+.26)",t)
a=t.index("for y in(by-2,by,by+2): P.box"); b=t.index("P.cyl((5.2,-57.8,K),.05,3.0"); t=t[:a]+"put('shelter',bx+.35,by); rect(bx+.5,bx+1.0,by-2.1,by+2.1); put('cabinet',-12.9,-47.6,.1); rect(-13.2,-12.6,-48.2,-47.0)\n"+t[b:]
a=t.index("def bus(x,y,rot):"); b=t.index("# trees (built once"); t=t[:a]+t[b:]
t=t.replace("exec(open(HERE+'life.py').read())","""exec(open(HERE+'life.py').read())
def car(x,y,rot,col,kind='hatch',z=0):
    if abs(x-cx(y))<3.2 and kind!='x' and not -13<x<-8.5: return   # the ones on the road now drive
    put('car_'+kind,x,y,rot,z,col); L,W=dict(hatch=(4.05,1.8),saloon=(4.65,1.85),suv=(4.5,1.9),van=(5.3,2.0))[kind]; c,s=math.cos(rot),math.sin(rot); coll([(x+u*c-v*s,y+u*s+v*c) for u,v in((-L/2,-W/2),(L/2,-W/2),(L/2,W/2),(-L/2,W/2))])""",1)
t=t.replace("esc=ESC),open(HERE+'world.json'","esc=ESC,put=PUT,cp=CP),open(HERE+'site3/world.json'").replace("bpy.ops.wm.save_as_mainfile(filepath=HERE+'scene.blend')","")
g=dict(__name__='x'); exec(compile(t,'build3','exec'),g)
import bpy,math,gzip,base64,json,bmesh
def out(name,f):
    p='/home/claude/gw/new/'+f; bpy.ops.export_scene.gltf(filepath=p+'.glb',export_format='GLB',export_materials='EXPORT',export_image_format='NONE',export_normals=True,export_texcoords=True,export_yup=True,export_animations=False,use_selection=True)
    b=open(p+'.glb','rb').read(); s=base64.b64encode(gzip.compress(b,9)).decode(); json.dump({'glb':[s[i:i+100000] for i in range(0,len(s),100000)]},open('/home/claude/gw/site3/'+f+'.json','w')); print(f,len(b)/1e6,len(s)/1e6)
me=bpy.data.objects['props'].data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0008); bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=math.radians(38))
bpy.ops.object.select_all(action='DESELECT'); bpy.data.objects['props'].select_set(True); out('props','props')
# the main model again, without the old props, train and people
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/home/claude/gw/site/world.glb')
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.name in('inside','static','far','tree','tree2'): o.select_set(True); print(o.name,[u.name for u in o.data.uv_layers])
out('model','model')
print(len(g['PUT']),g['PUT'][:3])
