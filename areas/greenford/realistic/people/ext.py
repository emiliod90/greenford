import bpy,glob,numpy as np,sys,os
R='/tmp/dl/rb/Assets/'
C=np.array([[0,-1,0],[0,0,1],[-1,0,0]],float)   # blender Z-up facing -Y  -> Y-up facing +X
def imp(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=p)
def rot(m):
    r=np.array(m)[:3,:3]; r=r/np.linalg.norm(r,axis=0); return r
A="Female_Adult_06 Female_Adult_03 Female_Adult_09 Female_Adult_11 Male_Adult_12 Male_Adult_03 Male_Adult_17 Male_Adult_14 Female_Adult_02".split()
if 'av' in sys.argv:
  for a in A:
    imp(R+f'Avatars/Adults/{a}/Export/{a}.fbx')
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ms=[o for o in bpy.data.objects if o.type=='MESH']
    print(a,[(m.name,len(m.data.polygons)) for m in ms])
    o=[m for m in ms if 'hipoly' in m.name][0]; me=o.data; me.calc_loop_triangles()
    W=np.array(o.matrix_world); V=np.array([v.co[:] for v in me.vertices]); V=(V@W[:3,:3].T+W[:3,3])@C.T
    names=[b.name for b in arm.data.bones]; par=[b.parent.name if b.parent else '' for b in arm.data.bones]
    G=[np.array(arm.matrix_world@b.matrix_local) for b in arm.data.bones]
    Rm=np.stack([C@rot(g) for g in G]); T=np.stack([C@g[:3,3] for g in G])
    gi={g.index:names.index(g.name) if g.name in names else -1 for g in o.vertex_groups}
    WT=np.zeros((len(V),len(names)),np.float32)
    for v in me.vertices:
        for g in v.groups:
            if gi[g.group]>=0: WT[v.index,gi[g.group]]+=g.weight
    lt=me.loop_triangles; L=np.array([t.loops[:] for t in lt]); M=np.array([t.material_index for t in lt])
    lv=np.array([l.vertex_index for l in me.loops]); uv=np.array([u.uv[:] for u in me.uv_layers[0].data])
    N=np.array([n.vector[:] for n in me.corner_normals]); N=N@np.linalg.inv(W[:3,:3]); N=N@C.T; N/=np.linalg.norm(N,axis=1,keepdims=True)
    np.savez(f'x/{a}.npz',V=V,W=WT,names=names,par=par,R=Rm,T=T,L=L,M=M,lv=lv,uv=uv,N=N,mats=[m.name for m in me.materials])
    print(V.min(0),V.max(0),len(L),WT.sum(1).min(),(WT>0).sum(1).max())
if 'an' in sys.argv:
  for p in sorted(glob.glob(R+'Animations/*/*.fbx')):
    n=os.path.basename(p)[:-8]; d='xy' if '_xy/' in p else 'xyz' if '_xyz/' in p else 'st'
    imp(p); s=bpy.context.scene; f0,f1=[int(round(x)) for x in bpy.data.actions[0].frame_range]
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    nm=[b.name for b in arm.data.bones]; Rr=[];Tt=[]
    for f in range(f0,f1+1):
        s.frame_set(f); W=arm.matrix_world
        g=[np.array(W@pb.matrix) for pb in arm.pose.bones]; Rr.append([C@rot(x) for x in g]); Tt.append([C@x[:3,3] for x in g])
    np.savez(f'x/an_{n}.npz',names=nm,R=np.array(Rr,np.float32),T=np.array(Tt,np.float32)); print(n,d,f1-f0,(f1-f0)/30)
