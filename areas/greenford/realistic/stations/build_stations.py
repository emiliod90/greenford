# Central line stations west of Greenford. Working axes: x = east (towards Greenford), y = NORTH, z = up, rail top = 0. Written out as glTF (x, z, -y).
# run: /home/claude/v/bin/python build_stations.py [northolt southruislip ruislipgardens westruislip]
import json, math, struct, sys, os
import numpy as np
import bpy  # makes mathutils available
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
OUT=os.path.dirname(os.path.abspath(__file__))+'/'; reg=json.load(open(OUT+'signs3.json'))
TILE=dict(redbrick=1.8,brownbrick=1.8,whitebrick=1.8,buffstone=2.6,slabs=1.8,blockpave=2.0,creamtile=1.2,rooftile=2.6,asphalt=3.2,platfloor=3.2,floortile=1.2,ballast=2.4,corrug=1.8,concrete=3.0,grass=4.0)
COL=dict(white=(.80,.79,.75),navy=(.035,.05,.22),black=(.02,.02,.022),dark=(.07,.075,.085),teal=(.18,.42,.42),steel=(.42,.43,.44),yellow=(.80,.58,.10),shutter=(.36,.37,.38),red=(.52,.03,.03),wood=(.24,.13,.07),glow=(1,.93,.78),glassc=(.2,.25,.25),glassdark=(.02,.025,.03),darkgreen=(.02,.085,.05),leaf=(.10,.22,.05))
GALV='col_98_102_105'; BAND='col_190_88_12'; POST='col_96_92_82'; CABLE='col_12_12_13'; CABLE2='col_92_52_50'; SLAT='col_52_24_18'
P=.78; lerp=lambda a,b,t:a+(b-a)*t
BUFF=(1,.80,.50); PAVE=(1,.82,.70); WARM=(.86,.84,.80)
# ---------------------------------------------------------------- geometry helpers (after class B / Face of build.py, plus tint and subdivision)
class B:
    def __init__(s): s.q=[]; s.sub=3.0; s.tint=(1,1,1); s.rng=np.random.default_rng(2)
    def poly(s,pts,mat,uv=None,nrm=None,sub=None,tint=None):
        p=[Vector(a) for a in pts]; n=Vector((0,0,0))
        for a in range(1,len(p)-1): n+=(p[a]-p[0]).cross(p[a+1]-p[0])
        if n.length<1e-10: return
        n=n.normalized()
        if uv is None:
            k=1/TILE.get(mat,2.0)
            if abs(n.z)>.97: uv=[(a.x*k,a.y*k) for a in p]
            else: t=Vector((0,0,1)).cross(n).normalized(); w=n.cross(t); uv=[(a.dot(t)*k,a.dot(w)*k) for a in p]
        s.q.append((p,mat,uv,nrm or [n]*len(p),sub or s.sub,tint or s.tint))
    def box(s,c,size,mat,rot=0,skip='b',top=None,**k):
        x,y,z=c; a,b,h=size[0]/2,size[1]/2,size[2]; ca,sa=math.cos(rot),math.sin(rot); p=lambda u,v,w:(x+u*ca-v*sa,y+u*sa+v*ca,z+w)
        F=dict(s=[p(-a,-b,0),p(a,-b,0),p(a,-b,h),p(-a,-b,h)],e=[p(a,-b,0),p(a,b,0),p(a,b,h),p(a,-b,h)],n=[p(a,b,0),p(-a,b,0),p(-a,b,h),p(a,b,h)],w=[p(-a,b,0),p(-a,-b,0),p(-a,-b,h),p(-a,b,h)],t=[p(-a,-b,h),p(a,-b,h),p(a,b,h),p(-a,b,h)],b=[p(-a,b,0),p(a,b,0),p(a,-b,0),p(-a,-b,0)])
        for f,q in F.items():
            if f not in skip: s.poly(q,top if (f=='t' and top) else mat,**k)
    def bar(s,a,b,w,h,mat,h2=None,caps=True,**k):
        """beam from a to b (centre of the top edge), w wide, h deep (h2 deep at b)"""
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); r=d.cross(Vector((0,0,1))); r=(r.normalized() if r.length>1e-4 else Vector((1,0,0)))*w/2; h2=h if h2 is None else h2; D=Vector((0,0,-1)) if abs(d.z)<.9 else Vector((0,1,0))
        A=[a+r,a-r,a-r+D*h,a+r+D*h]; C=[b+r,b-r,b-r+D*h2,b+r+D*h2]
        for i in range(4): j=(i+1)%4; s.poly([A[i],C[i],C[j],A[j]][::-1],mat,**k)
        if caps: s.poly(A,mat,**k); s.poly(C[::-1],mat,**k)
    def cyl(s,c,r,h,mat,n=10,r2=None,caps='t',axis='z',**k):
        r2=r if r2 is None else r2; x,y,z=c; M=(lambda u,v,t:(x+u,y+v,z+t)) if axis=='z' else (lambda u,v,t:(x+u,y+t,z-v)) if axis=='y' else (lambda u,v,t:(x+t,y+u,z+v)); N=lambda u,v:Vector(M(u,v,0))-Vector((x,y,z))
        for i in range(n):
            a,b=2*math.pi*i/n,2*math.pi*(i+1)/n; e=lambda t,R:(R*math.cos(t),R*math.sin(t)); s.poly([M(*e(a,r),0),M(*e(b,r),0),M(*e(b,r2),h),M(*e(a,r2),h)],mat,nrm=[N(*e(a,1)),N(*e(b,1)),N(*e(b,1)),N(*e(a,1))],**k)
        if 't' in caps: s.poly([M(r2*math.cos(2*math.pi*i/n),r2*math.sin(2*math.pi*i/n),h) for i in range(n)],mat,**k)
        if 'b' in caps: s.poly([M(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),0) for i in range(n)][::-1],mat,**k)
    def sign(s,f,u0,u1,w0,w1,d,name,**k): r=reg[name]; s.poly(f.q(u0,u1,w0,w1,d),'signs3',[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])],sub=9,**k)
class Face:
    """u along A to B, w up, d outward (right-hand side of A->B)"""
    def __init__(s,A,B): s.A=A; s.L=math.dist(A,B); s.t=((B[0]-A[0])/s.L,(B[1]-A[1])/s.L); s.n=(s.t[1],-s.t[0]); s.rot=math.atan2(s.t[1],s.t[0])
    def p(s,u,w,d=0): return (s.A[0]+s.t[0]*u+s.n[0]*d,s.A[1]+s.t[1]*u+s.n[1]*d,w)
    def q(s,u0,u1,w0,w1,d=0): return [s.p(u0,w0,d),s.p(u1,w0,d),s.p(u1,w1,d),s.p(u0,w1,d)]
    def box(s,b,u0,u1,w0,w1,d0,d1,mat,**k): b.box(s.p((u0+u1)/2,w0,(d0+d1)/2),(u1-u0,abs(d1-d0),w1-w0),mat,rot=s.rot,**k)
    def wall(s,b,w0,w1,mat,holes=(),rev=.18,**k):
        us=sorted({0,s.L,*[h[0] for h in holes],*[h[1] for h in holes]}); ws=sorted({w0,w1,*[h[2] for h in holes],*[h[3] for h in holes]})
        for a,c in zip(us[:-1],us[1:]):
            run=None
            for e,g in zip(ws[:-1]+[None],ws[1:]+[None]):
                if e is None or any(h[0]<=a+1e-6 and h[1]>=c-1e-6 and h[2]<=e+1e-6 and h[3]>=g-1e-6 for h in holes):
                    if run: b.poly(s.q(a,c,*run),mat,**k)
                    run=None
                else: run=(run[0],g) if run else (e,g)
        for a,c,e,g in holes:
            for q in([s.p(a,e,-rev),s.p(a,e),s.p(a,g),s.p(a,g,-rev)],[s.p(c,e),s.p(c,e,-rev),s.p(c,g,-rev),s.p(c,g)],[s.p(a,g),s.p(c,g),s.p(c,g,-rev),s.p(a,g,-rev)],[s.p(a,e,-rev),s.p(c,e,-rev),s.p(c,e),s.p(a,e)]): b.poly(q[::-1],mat,**k)
    def window(s,b,u0,u1,w0,w1,d=-.1,mat='white',cols=2,top=0,fr=.06,glass='glassdark'):
        b.poly(s.q(u0,u1,w0,w1,d),glass)
        for a,c,e,g in((u0,u1,w0,w0+fr),(u0,u1,w1-fr,w1),(u0,u0+fr,w0,w1),(u1-fr,u1,w0,w1),*[(lerp(u0,u1,i/cols)-fr/2,lerp(u0,u1,i/cols)+fr/2,w0,w1) for i in range(1,cols)],*([(u0,u1,w1-top,w1-top+fr*.8)] if top else [])): s.box(b,a,c,e,g,d,d+.05,mat)
# ---------------------------------------------------------------- AO bake and GLB writer
def ao(P_,N_,bvh,rays=56,far=14):
    r=np.random.default_rng(1); u=(np.arange(rays)+.5)/rays; ph=np.arange(rays)*2.39996; loc=np.stack([np.sqrt(u)*np.cos(ph),np.sqrt(u)*np.sin(ph),np.sqrt(1-u)],1); out=np.zeros(len(P_))
    for i,(p,n) in enumerate(zip(P_,N_)):
        t=np.cross(n,(1,0,0) if abs(n[0])<.7 else (0,1,0)); t/=np.linalg.norm(t); b=np.cross(n,t); D=loc[:,:1]*t+loc[:,1:2]*b+loc[:,2:]*n; o=Vector(p+n*.02); v=0
        for d in D:
            h=bvh.ray_cast(o,Vector(d),far)
            if h[0] is None: v+=1 if d[2]>-.02 else .55   # light bounced off open ground
            else: v+=.30*min(1,h[3]/far*3)+.10
        out[i]=v/rays
    return out
def export(b,name,extra_blockers=()):
    quads=[]
    for p,m,uv,nr,sub,ti in b.q:
        if len(p)==4 and m!='leaf':
            nu=max(1,math.ceil(max((p[1]-p[0]).length,(p[2]-p[3]).length)/sub-1e-6)); nv=max(1,math.ceil(max((p[3]-p[0]).length,(p[2]-p[1]).length)/sub-1e-6))
            bl=lambda Q,a,c:tuple(((1-a)*(1-c))*np.array(Q[0])+(a*(1-c))*np.array(Q[1])+(a*c)*np.array(Q[2])+((1-a)*c)*np.array(Q[3]))
            if nu*nv==1: quads.append((p,m,uv,nr,ti)); continue
            G=[[(bl(p,i/nu,j/nv),bl(uv,i/nu,j/nv),bl(nr,i/nu,j/nv)) for i in range(nu+1)] for j in range(nv+1)]
            for j in range(nv):
                for i in range(nu): c=(G[j][i],G[j][i+1],G[j+1][i+1],G[j+1][i]); quads.append(([x[0] for x in c],m,[x[1] for x in c],[x[2] for x in c],ti))
        else: quads.append((p,m,uv,nr,ti))
    V=[];I={};key={}; PV=[];PN=[];PU=[];PC=[]; bv=[];bf=[]
    for p,m,uv,nr,ti in quads:
        ids=[]
        for a,t,n in zip(p,uv,nr):
            n=np.array(n,float); n/=np.linalg.norm(n); k=(m if m in TILE or m=='signs3' else '',*np.round(a,3),*np.round(n,2),*(np.round(t,4) if m in TILE or m in('signs3','leaf') else (0,0)),*ti)
            if k not in key: key[k]=len(PV); PV.append(np.array(a,float)); PN.append(n); PU.append(t if m in TILE or m in('signs3','leaf') else (0,0)); PC.append(ti)
            ids.append(key[k])
        if len(p)<=4 or len({round(float(x),4) for x in(0,)})==0: tr=[(0,i,i+1) for i in range(1,len(p)-1)]
        else: tr=[(0,i,i+1) for i in range(1,len(p)-1)]
        I.setdefault(m,[]).extend([ids[j] for t in tr for j in t])
        if m not in('glassc','leaf'): o=len(bv); bv+=[tuple(map(float,a)) for a in p]; bf.append(tuple(range(o,o+len(p))))
    for q in extra_blockers: o=len(bv); bv+=q; bf.append(tuple(range(o,o+4)))
    PV=np.array(PV);PN=np.array(PN); A=ao(PV,PN,BVHTree.FromPolygons(bv,bf)); A=np.clip(.22+.80*A,.25,1)
    C=np.clip(np.array(PC)*A[:,None],0,1); C=np.concatenate([C,np.ones((len(C),1))],1); C=np.maximum(C,[.05,.05,.05,1])
    g=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1).astype('<f4'); pos=g(PV);nor=g(PN); uvs=np.array(PU,'<f4'); uvs[:,1]=1-uvs[:,1]; col=(C*255+.5).astype('u1')
    bufs=[];views=[];acc=[]
    def add(raw,target,**k):
        off=sum(map(len,bufs)); bufs.append(raw+b'\0'*(-len(raw)%4)); views.append(dict(buffer=0,byteOffset=off,byteLength=len(raw),target=target)); acc.append(dict(bufferView=len(views)-1,**k)); return len(acc)-1
    n=len(pos); at=dict(POSITION=add(pos.tobytes(),34962,componentType=5126,count=n,type='VEC3',min=pos.min(0).tolist(),max=pos.max(0).tolist()),NORMAL=add(nor.tobytes(),34962,componentType=5126,count=n,type='VEC3'),TEXCOORD_0=add(uvs.tobytes(),34962,componentType=5126,count=n,type='VEC2'),COLOR_0=add(col.tobytes(),34962,componentType=5121,normalized=True,count=n,type='VEC4'))
    mats=[];prims=[]; big=n>65535
    for m in sorted(I):
        c=COL.get(m) or (tuple(float(x)/255 for x in m[4:].split('_')) if m.startswith('col_') else (.6,.58,.54)); d=dict(name=m,pbrMetallicRoughness=dict(baseColorFactor=[*c,.22 if m=='glassc' else 1],metallicFactor=0,roughnessFactor=.7))
        if m=='glassc': d.update(alphaMode='BLEND',doubleSided=True)
        if m=='leaf': d.update(doubleSided=True)
        if m=='glow': d.update(emissiveFactor=list(c))
        mats.append(d); prims.append(dict(attributes=at,indices=add(np.array(I[m],'<u4' if big else '<u2').tobytes(),34963,componentType=5125 if big else 5123,count=len(I[m]),type='SCALAR'),material=len(mats)-1))
    bb=b''.join(bufs); j=json.dumps(dict(asset=dict(version='2.0',generator='build_stations.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name=name)],meshes=[dict(name=name,primitives=prims)],materials=mats,buffers=[dict(byteLength=len(bb))],bufferViews=views,accessors=acc),separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    open(OUT+name+'.glb','wb').write(struct.pack('<III',0x46546c67,2,28+len(j)+len(bb))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(bb),0x4e4942)+bb)
    print(name,'tris',sum(map(len,I.values()))//3,'verts',n,'MB',round(os.path.getsize(OUT+name+'.glb')/1e6,2),'mats',len(mats)); return b
# ---------------------------------------------------------------- shared station parts
class Station:
    def __init__(s,key,name,band=BAND): s.b=B(); s.key=key; s.name=name; s.band=band; s.solids=[]; s.trees=[]; s.gates=[]
    def solid(s,x0,x1,y0,y1): s.solids+=[[round(a,2) for a in q] for q in((x0,-y0,x1,-y0),(x1,-y0,x1,-y1),(x1,-y1,x0,-y1),(x0,-y1,x0,-y0))]
    def platform(s,pave='floortile',tint=PAVE,k=1.35,holes=()):
        b=s.b; r=np.random.default_rng(4); st=1.6; E=1.2; n=round(130/st); st=130/n; e=reg['edge']
        for i in range(n):
            a,c=-65+i*st,-65+(i+1)*st; t=tuple(np.array((1,1,1))*r.uniform(.90,1))
            b.poly([(a,-4.1,P),(c,-4.1,P),(c,-4.1+E,P),(a,-4.1+E,P)],'signs3',[(e[0],e[3]),(e[2],e[3]),(e[2],e[1]),(e[0],e[1])],tint=t); b.poly([(c,4.1,P),(a,4.1,P),(a,4.1-E,P),(c,4.1-E,P)],'signs3',[(e[0],e[3]),(e[2],e[3]),(e[2],e[1]),(e[0],e[1])],tint=t)
        w=5.8/4; n=round(130/k); q=130/n; sc=1/(1.8 if pave=='floortile' else TILE[pave])
        for i in range(n):
            a,c=-65+i*q,-65+(i+1)*q
            for j in range(4):
                y0,y1=-2.9+j*w,-2.9+(j+1)*w; mx,my=(a+c)/2,(y0+y1)/2
                if any(h[0]<mx<h[1] and h[2]<my<h[3] for h in holes): continue
                t=tuple(np.clip(np.array(tint)*r.uniform(.86,1.04),0,1)); b.poly([(a,y0,P),(c,y0,P),(c,y1,P),(a,y1,P)],pave,[(x*sc,y*sc) for x,y in((a,y0),(c,y0),(c,y1),(a,y1))],tint=t)
        for sy in(1,-1):   # nosing and side wall
            f=Face((65,4.1),(-65,4.1)) if sy>0 else Face((-65,-4.1),(65,-4.1)); f.wall(b,P-.11,P,'concrete',tint=WARM); f2=Face((65,3.86),(-65,3.86)) if sy>0 else Face((-65,-3.86),(65,-3.86)); f2.wall(b,-.55,P-.11,'concrete',tint=(.62,.58,.52)); b.poly([f.p(0,P-.11,0),f.p(0,P-.11,-.24),f.p(130,P-.11,-.24),f.p(130,P-.11,0)],'concrete',tint=WARM)
        for x,A,C in((-65,(-65,4.1),(-65,-4.1)),(65,(65,-4.1),(65,4.1))): Face(A,C).wall(b,-.55,P,'concrete',tint=(.62,.58,.52))
        for y0 in(-1.02,): b.box((0,y0,P-.02),(129,.15,.026),'dark',sub=6)
    def post(s,x,y=0,both=True,cam=True):
        b=s.b; b.cyl((x,y,P),.13,.03,GALV,8); b.cyl((x,y,P),.07,4.7,GALV,8,.055,sub=5)
        for h in(1.05,2.05): b.cyl((x,y,P+h),.079,.14,s.band,8,caps='')
        b.bar((x,y-1.75,P+4.55),(x,y+1.75,P+4.55),.055,.055,GALV)
        for sy in(-1,1):
            for d,c in((1.62,.1),(1.95,-.1)): s.lamp(x+c,y+sy*d,P+4.42)
            if cam:  # loudspeakers
                a=Vector((x,y+sy*.16,P+3.92)); b.bar(a,a+Vector((0,sy*.24,-.52)),.13,.11,'white'); b.bar((x,y,P+3.95),(x,y+sy*.3,P+4.02),.03,.03,GALV,caps=False)
        s.solid(x-.1,x+.1,y-.1,y+.1)
    def lamp(s,x,y,z,r=.17):
        """bowl floodlight, z = lens"""
        b=s.b; b.cyl((x,y,z+.03),r,.07,'dark',8,r*.95,caps=''); b.cyl((x,y,z+.10),r*.95,.10,'dark',8,r*.4); b.cyl((x,y,z+.03),r*.6,-.035 if 0 else .001,'glow',8,caps='b'); b.cyl((x,y,z+.031),r,.001,'dark',8,caps='b')
    def bench(s,x,y,side,L=2.3):
        """back towards -side; side=+1 faces north"""
        b=s.b; n=4
        for i in range(5):
            u=x-L/2+L*i/4; end=i in(0,4)
            if i%2==0:
                for v in(.04,.46): b.box((u,y+side*v,P),(.045,.045,.44),'black')
                b.bar((u,y+side*.0,P+.44),(u,y+side*.5,P+.44),.045,.05,'black',caps=False)
            m='yellow' if end else 'black'; b.bar((u,y+side*.02,P+.86),(u,y+side*.10,P+.44),.035,.035,'black',caps=False); b.bar((u,y+side*.06,P+.66),(u,y+side*.44,P+.64),.035,.035,m,caps=False); b.bar((u,y+side*.44,P+.64),(u,y+side*.5,P+.45),.035,.035,m,caps=False)
        for v in(.13,.245,.36,.475): b.box((x,y+side*v,P+.445),(L,.09,.028),s.slat,sub=9)
        for h,v in((.52,.085),(.64,.055),(.76,.03)): b.box((x,y+side*v,P+h),(L,.028,.09),s.slat,sub=9)
    slat=SLAT
    def monolith(s,x,way='wayR',benches=True,col=False,base=.62):
        """tall double sided name board across the platform with benches back to back"""
        b=s.b; h=1.95; z=P+base; w=1.15
        b.box((x,0,z),(w,.30,h),GALV,skip='')
        for A,C,wy in(((x-w/2,-.151),(x+w/2,-.151),way),((x+w/2,.151),(x-w/2,.151),dict(wayR='wayL',wayL='wayR')[way])):
            f=Face(A,C)
            if s.key=='N': b.sign(f,.02,w-.02,z+.02,z+h-.02,.004,'nameN')
            else: b.poly(f.q(.02,w-.02,z+.02,z+h-.02,.004),'white'); b.sign(f,.02,w-.02,z+.62,z+1.12,.008,'b'+s.key)
            b.sign(f,w-.52,w-.06,z+h-.20,z+h-.075,.012,wy)
        if not col: b.box((x,0,P),(.9,.14,base),GALV)
        if benches: s.bench(x,.22,1); s.bench(x,-.22,-1); s.solid(x-1.2,x+1.2,-.78,.78)
        else: s.solid(x-.6,x+.6,-.2,.2)
    def hang(s,x,y,w,h,z,a,c,mat='white',rod=.4,th=.09):
        """sign across the platform, a faces west (seen looking east), c faces east"""
        b=s.b; b.box((x,y,z),(th,w,h),mat,skip='')
        if c: b.sign(Face((x+th/2,y-w/2),(x+th/2,y+w/2)),.02,w-.02,z+.02,z+h-.02,.003,c)
        if a: b.sign(Face((x-th/2,y+w/2),(x-th/2,y-w/2)),.02,w-.02,z+.02,z+h-.02,.003,a)
        for v in(-.38,.38): b.box((x,y+v*w,z+h),(.03,.03,rod),'dark')
    def canopy(s,x0,x1,cols,zc=P+3.15,rise=.62,Y=3.95,cw=.34,skip=(),lamps=True):
        """gull-wing canopy: one row of box columns, twin edge girders with a flat white valley panel, tapered arms rising to the eaves, corrugated sheet"""
        b=s.b; yi=.78; zi=zc+.30; ze=zi+rise; L=x1-x0; W=.42
        for x in cols:
            if x in skip: continue
            b.box((x,0,P),(cw,cw,zc-P+.02),GALV); b.box((x,0,P),(cw+.16,cw+.16,.10),'dark'); s.solid(x-cw/2-.05,x+cw/2+.05,-cw/2-.05,cw/2+.05)
            b.box((x,-cw/2-.012,P),(.10,.02,zc-P),'steel',skip='bt'); b.box((x,cw/2+.012,P),(.10,.02,zc-P),'steel',skip='bt')
            for h in(1.05,1.95): b.box((x,0,P+h),(cw+.05,cw+.05,.15),s.band,skip='')
        for sy in(-1,1):
            b.box(((x0+x1)/2,sy*yi,zc),(L,.16,.32),GALV,skip='')
            b.box(((x0+x1)/2,sy*(yi-.13),zc-.0),(L,.12,.03),GALV,skip='')
        b.box(((x0+x1)/2,0,zc+.16),(L,2*yi-.16,.08),'white',skip='',sub=2)
        b.box(((x0+x1)/2,0,zc+.24),(L,2*yi-.16,.05),'concrete',tint=(.6,.6,.6))
        xs=list(np.arange(cols[0]%3 if 0 else x0+.25,x1,(L-.5)/round((L-.5)/3.0)))
        if xs[-1]<x1-.4: xs.append(x1-.25)
        for x in xs:
            b.box((x,0,zc+.02),(.12,2*yi-.16,.14),GALV,skip='t')
            for sy in(-1,1): b.bar((x,sy*(yi+.08),zi+.0),(x,sy*(Y-.15),ze-.05),.13,.34,GALV,.13)
        pu=[1.75,2.75,Y-.12]
        for sy in(-1,1):
            for v in pu: z=lerp(zi,ze,(v-yi)/(Y-yi)); b.box(((x0+x1)/2,sy*v,z-.03),(L,.07,.09),GALV,skip='')
            q=[(x0,sy*yi,zi+.06),(x1,sy*yi,zi+.06),(x1,sy*Y,ze+.06),(x0,sy*Y,ze+.06)]; k=1/.9   # finer pitch than the wall sheet
            up=q if sy>0 else q[::-1]; uv=lambda Q:[(p[0]*k,p[1]*k) for p in Q]
            b.poly([(p[0],p[1],p[2]+.05) for p in up],'corrug',uv(up),sub=2.4,tint=(.72,.74,.76)); b.poly(up[::-1],'corrug',uv(up[::-1]),sub=1.7,tint=(.86,.88,.9))
            n=int(L/.15)   # crinkled eave
            for i in range(n):
                a,c=x0+L*i/n,x0+L*(i+1)/n; za,zc_=ze+.06+(.035 if i%2 else 0),ze+.06+(0 if i%2 else .035); Q=[(a,sy*(Y+.012),za-.03),(c,sy*(Y+.012),zc_-.03),(c,sy*(Y+.012),zc_+.05),(a,sy*(Y+.012),za+.05)]; b.poly(Q if sy<0 else Q[::-1],'steel')
            for x in(x0,x1): Q=[(x,sy*yi,zi),(x,sy*Y,ze+.02),(x,sy*Y,ze+.12),(x,sy*yi,zi+.12)]; b.poly(Q if (sy>0)==(x==x1) else Q[::-1],'steel')
        if lamps:
            for x in xs[::2]:
                for sy in(-1,1): z=lerp(zi,ze,.5)-.36; s.lamp(x+.2,sy*2.45,z-.08); b.box((x+.2,sy*2.45,z+.09),(.03,.03,.34),'dark',skip='bt')
        return zc,ze
    def gate(s,x,y0,y1,face=1,sgn='danger'):
        """mesh end gate with warning board, seen from the platform side (face=+1: platform lies east of it)"""
        b=s.b; n=max(2,round((y1-y0)/.09))
        for h in(.12,.62,1.12): b.box((x,(y0+y1)/2,P+h),(.04,y1-y0,.04),GALV,skip='')
        b.poly([(x,y0,P+.12),(x,y1,P+.12),(x,y1,P+1.12),(x,y0,P+1.12)],'glassc')
        for i in range(0,n+1,2): b.box((x,lerp(y0,y1,i/n),P+.12),(.014,.014,1.0),GALV,skip='bt')
        for y in(y0,y1): b.box((x,y,P),(.07,.07,1.25),GALV)
        m=(y0+y1)/2; f=Face((x+.03*face,m-.29*face),(x+.03*face,m+.29*face)); f.box(b,-.02,.6,P+.18,P+1.24,0,.025,GALV); b.sign(f,0,.58,P+.2,P+1.22,.03,sgn); s.solids.append([x,round(-y0,2),x,round(-y1,2)])
    def rack(s,x0,x1,y,off=0,step=2.0):
        """line-side cable run: concrete and steel posts with sagging cables"""
        b=s.b; r=np.random.default_rng(abs(int(y*10))+(y>0)); n=round((x1-x0)/step); xs=np.linspace(x0,x1,n+1); sy=1 if y>0 else -1
        for i,x in enumerate(xs):
            w=.10; b.box((x,y+sy*.10,-.55),(w,w,1.30+r.uniform(-.06,.12)),GALV if i%3==0 else POST,skip='b')
            if i%2==0:
                for h in(.12,.42,.68): b.box((x,y-sy*.02,h),(.05,.22,.03),GALV,skip='b')
        def cab(p,q,w,m):   # top and track side only
            p,q=Vector(p),Vector(q); u=Vector((0,0,w/2)); o=Vector((0,-sy*w/2,0)); i=Vector((0,sy*w/2,0))
            for Q in([p+o-u,q+o-u,q+o+u,p+o+u],[p+o+u,q+o+u,q+i+u,p+i+u]): n=(Q[1]-Q[0]).cross(Q[2]-Q[0]); b.poly(Q if n.dot(o+u)>0 else Q[::-1],m,sub=9)
        for h,m,w in((.74,CABLE,.05),(.66,CABLE,.035),(.60,CABLE2,.03),(.52,CABLE,.06),(.44,CABLE,.035),(.36,CABLE2,.035),(.28,CABLE,.06),(.16,CABLE,.04),(.06,CABLE,.05),(-.06,CABLE,.06)):
            z=[h+r.uniform(-.055,.055) for _ in xs]; d=[y-sy*(.02+r.uniform(0,.14)) for _ in xs]; k=int(r.integers(2)); ids=[0]+list(range(1+k,n,2))+[n]
            for i,j in zip(ids[:-1],ids[1:]): p,q=(xs[i],d[i],z[i]),(xs[j],d[j],z[j]); mm=((xs[i]+xs[j])/2,(d[i]+d[j])/2,(z[i]+z[j])/2-r.uniform(.01,.10)); cab(p,mm,w,m); cab(mm,q,w,m)
    def bin(s,x,y): b=s.b; b.cyl((x,y,P),.035,1.05,GALV,6); b.cyl((x+.22,y,P+.95),.19,.03,'dark',10,caps=''); b.cyl((x+.22,y,P+.28),.15,.68,'white',10,.185,tint=(.85,.88,.9)); s.solid(x-.05,x+.42,y-.2,y+.2)
    def planter(s,x,y,m=GALV):
        b=s.b; r=np.random.default_rng(abs(int(x*7))); b.cyl((x,y,P),.23,.45,m,12,.31); b.cyl((x,y,P+.40),.29,.03,'dark',10)
        for i in range(9): a=r.uniform(0,6.28); q=.18; h=r.uniform(.35,.65); c,e=math.cos(a)*.34,math.sin(a)*.34; ox,oy=x+r.uniform(-q,q),y+r.uniform(-q,q); b.poly([(ox-c,oy-e,P+.36),(ox+c,oy+e,P+.36),(ox+c,oy+e,P+.36+h),(ox-c,oy-e,P+.36+h)],'leaf',[(0,0),(1,0),(1,1),(0,1)])
        s.solid(x-.3,x+.3,y-.3,y+.3)
    def helppoint(s,x,y): b=s.b; b.box((x,y,P),(.34,.2,2.0),'white'); b.box((x,y,P+.0),(.36,.22,.12),'dark'); [b.sign(Face((x-d*.17,y-d*.10),(x+d*.17,y-d*.10)),0,.34,P+1.25,P+1.93,.004,'help') for d in(1,-1)]; s.solid(x-.2,x+.2,y-.15,y+.15)
    def finish(s,bridge=None,terrain=None,notes=''):
        g=[[(-300,-9,-.55),(300,-9,-.55),(300,9,-.55),(-300,9,-.55)]]; export(s.b,s.key_file,g)
        return dict(file=s.key_file+'.glb',name=s.name,floor=[dict(p=[[-65,-4.1],[65,-4.1],[65,4.1],[-65,4.1]],y=P)],solids=[[round(float(v),2) for v in q] for q in s.solids],edges=[[-65,-4.0,65,-4.0],[-65,4.0,65,4.0]],trees=s.trees,bridge=bridge,terrain=terrain,notes=notes)
# ---------------------------------------------------------------- NORTHOLT
def northolt():
    s=Station('N','Northolt'); s.key_file='northolt'; b=s.b; r=np.random.default_rng(9)
    s.platform(holes=[(44.2,66,-1.8,1.8),(-61.6,-45.2,-1.8,1.8)])
    # ---- stair building between the platform and the ticket hall
    hw=1.95; X0,X1=44.0,66.0; HF=5.3; sx0,sx1=47.6,57.8; roof=lambda x:float(np.interp(x,[X0,48.2,60.2,X1],[4.28,4.28,8.3,8.3])); fl=lambda x:float(np.interp(x,[X0,sx0,sx1,X1],[P,P,HF,HF])); bnd=lambda x:max(P,fl(x-.6)-.55)
    xs=[X0,45.6,47.2,48.2,49.4,50.6,51.8,53.0,54.2,55.4,56.6,57.8,59.0,60.2,61.6,63.0,64.5,X1]
    for sy in(-1,1):
        for a,c in zip(xs[:-1],xs[1:]):
            o=lambda x,z,d=0:(x,sy*(hw+d),z); pl=lambda Q,m,**k:b.poly(Q if sy<0 else Q[::-1],m,**k); za,zc=bnd(a),bnd(c); wa,wc=za+.95,zc+.95; ta,tc=roof(a)-.28,roof(c)-.28
            if c<=48.21: pl([o(a,P),o(c,P),o(c,tc),o(a,ta)],'whitebrick',tint=BUFF)
            else:
                pl([o(a,P),o(c,P),o(c,zc),o(a,za)],'whitebrick',tint=BUFF); pl([o(a,za,.05),o(c,zc,.05),o(c,wc,.05),o(a,wa,.05)],'concrete',tint=(1,.99,.95)); pl([o(a,wa,.05),o(c,wc,.05),o(c,wc,-.1),o(a,wa,-.1)],'white'); pl([o(a,za,0),o(c,zc,0),o(c,zc,.05),o(a,za,.05)],'concrete')
                if a<60.3: 
                    pl([o(a,wa,-.06),o(c,wc,-.06),o(c,tc,-.06),o(a,ta,-.06)],'glassc'); b.bar(o(a,(wa+ta)/2+.03,-.03),o(c,(wc+tc)/2+.03,-.03),.05,.06,'white'); b.bar(o(a,wa+.08,-.03),o(c,wc+.08,-.03),.06,.08,'white'); b.box(o(c,wc,-.03),(.07,.09,tc-wc),'white')
                    if a<48.3: b.box(o(a+.03,wa,-.03),(.07,.09,ta-wa),'white')
                else: pl([o(a,wa),o(c,wc),o(c,tc),o(a,ta)],'whitebrick',tint=BUFF)
            pl([o(a,ta,.06),o(c,tc,.06),o(c,tc+.34,.06),o(a,ta+.34,.06)],'white'); Q=[o(a,ta,.06),o(c,tc,.06),o(c,tc,-.1),o(a,ta,-.1)]; b.poly(Q[::-1] if sy<0 else Q,'white')
            Q=[(a,sy*(hw-.12),P),(c,sy*(hw-.12),P),(c,sy*(hw-.12),bnd(c)+.95),(a,sy*(hw-.12),bnd(a)+.95)] if c>48.21 else [(a,sy*(hw-.12),P),(c,sy*(hw-.12),P),(c,sy*(hw-.12),tc),(a,sy*(hw-.12),ta)]; b.poly(Q[::-1] if sy<0 else Q,'creamtile',tint=(.95,.95,.92))
        b.box(((X0+X1)/2,sy*(hw+.06),P),(X1-X0,.12,.18),'concrete',tint=(.6,.58,.54))
    for a,c in zip(xs[:-1],xs[1:]): za,zc=roof(a)+.06,roof(c)+.06; b.poly([(a,-hw-.06,za),(c,-hw-.06,zc),(c,hw+.06,zc),(a,hw+.06,za)],'concrete',tint=(.55,.55,.55)); b.poly([(a,hw,za-.2),(c,hw,zc-.2),(c,-hw,zc-.2),(a,-hw,za-.2)],'white')
    n=28; rs=(HF-P)/n; go=(sx1-sx0)/n
    for i in range(n): x=sx0+i*go; z=P+i*rs; b.poly([(x,1.8,z),(x,-1.8,z),(x,-1.8,z+rs),(x,1.8,z+rs)],'concrete',tint=(.55,.54,.52)); b.poly([(x,-1.8,z+rs),(x+go,-1.8,z+rs),(x+go,1.8,z+rs),(x,1.8,z+rs)],'concrete',tint=(.75,.73,.7)); b.box((x+.03,0,z+rs),(.05,3.5,.006),'white',skip='bnswe')
    b.poly([(44,-1.8,P+.002),(sx0,-1.8,P+.002),(sx0,1.8,P+.002),(44,1.8,P+.002)],'floortile',[(x/1.8,y/1.8) for x,y in((44,-1.8),(sx0,-1.8),(sx0,1.8),(44,1.8))],tint=(.7,.62,.54)); b.poly([(sx1,-1.8,HF),(X1+3,-1.8,HF),(X1+3,1.8,HF),(sx1,1.8,HF)],'floortile',tint=(.7,.68,.64))
    for y in(-1.7,0,1.7): b.bar((sx0-.3,y,P+.95),(sx1,y,HF+.95),.05,.05,'yellow',caps=False); b.box((sx0-.3,y,P),(.05,.05,.95),'steel') if y==0 else None
    b.poly([(65.6,1.8,HF),(65.6,-1.8,HF),(65.6,-1.8,8.1),(65.6,1.8,8.1)],'creamtile'); b.box((65.55,0,HF),(.06,1.9,2.2),'dark')
    e=Face((44,hw),(44,-hw)); e.wall(b,P,4.28,'whitebrick',[(.62,3.28,P,P+2.35)],rev=.3,tint=BUFF); e.box(b,.55,3.35,P+2.35,P+2.62,-.02,.05,GALV); b.sign(e,1.3,2.6,P+2.7,P+3.05,.02,'wayR')
    for u in(.62,3.28): e.box(b,u-.05,u+.05,P,P+2.35,-.02,.05,'yellow')
    # closed barrier across the stair foot
    b.box((45.3,0,P+.45),(.05,2.6,.06),'yellow',skip=''); b.box((45.3,0,P+.95),(.05,2.6,.06),'yellow',skip=''); [b.box((45.3,y,P),(.3 if abs(y)>1 else .05,.05,1.0),'yellow') for y in(-1.3,1.3)]; f=Face((45.27,.62),(45.27,-.62)); f.box(b,0,1.24,P+.5,P+.93,0,.02,'white'); b.sign(f,.01,1.23,P+.505,P+.925,.024,'closed')
    s.solids+=[[44,-hw,44,-1.33],[44,1.33,44,hw],[45.2,-1.95,45.2,1.95],[44,-hw,66,-hw],[44,hw,66,hw]]
    # wall furniture along the stair building
    for f in(Face((44,-hw),(66,-hw)),Face((66,hw),(44,hw))):
        m=f.t[0]>0; U=lambda a,w:(a,a+w) if m else (22-a-w,22-a)
        for a,w,z0,h,nm in((.5,.75,.85,1.06,'ad0'),(1.6,1.9,1.15,.86,'bN'),(9.0,1.9,1.05,.86,'bN'),(12.0,.75,.85,1.06,'ad2'),(13.1,.75,.85,1.06,'ad1'),(17.6,1.9,1.05,.86,'bN')): u0,u1=U(a,w); f.box(b,u0-.05,u1+.05,P+z0-.05,P+z0+h+.05,0,.05,GALV,skip=''); b.sign(f,u0,u1,P+z0,P+z0+h,.055,nm)
        for a in(15.0,20.2): u0,u1=U(a,.95); f.box(b,u0,u1,P,P+2.05,0,.03,'steel'); f.box(b,u0+.8*(1 if m else .08),u0+.8*(1 if m else .08)+.05,P+1.0,P+1.15,.03,.07,'dark')
        for a in(8,12.6,17,21): u0,_=U(a,.2); f.box(b,u0,u0+.05,3.75,3.8,0,.5,'dark'); s.lamp(*f.p(u0+.03,3.56,.5))
    # ---- ticket hall on concrete frames across the cutting
    A0,A1=66.0,84.0; Y0,Y1=-16.0,13.5; ZB,ZF=4.6,5.3; WT=7.7
    b.poly([(A0,Y1,ZB),(A1,Y1,ZB),(A1,Y0,ZB),(A0,Y0,ZB)],'concrete',tint=(.55,.53,.5),sub=4)
    for x in(67.5,72,76.5,81): b.box((x,(Y0+Y1)/2,ZB-.0),(.01,.01,.01),'dark') if 0 else None
    W=[Face((A0,Y1),(A0,Y0)),Face((A0,Y0),(A1,Y0)),Face((A1,Y0),(A1,Y1)),Face((A1,Y1),(A0,Y1))]
    for k,f in enumerate(W):
        f.wall(b,ZB,ZF-.0,'concrete',tint=(.80,.78,.72)); j=.006*(k%2); f.box(b,-.05+j,f.L+.05-j,ZF-.08,ZF,0,.05,'concrete')
        if k==2: H=[(12.2,16.4,ZF,ZF+2.3)]
        elif k==0: H=[(a,a+2.1,6.35,7.35) for a in(.9,3.7,6.5,9.0) ]+[(a,a+2.1,6.35,7.35) for a in(17.6,20.4,23.2,26.2)]
        else: H=[(a,a+2.1,6.35,7.35) for a in np.arange(1.2,f.L-2.2,2.9)]
        f.wall(b,ZF,WT,'whitebrick',H,tint=BUFF); f.box(b,-.12+j,f.L+.12-j,WT,WT+.62-j,-.3,.12,'white',skip=''); f.box(b,-.16+j,f.L+.16-j,WT+.62,WT+.70-j,-.3,.17,'concrete')
        for h in H:
            if k==2: b.poly(f.q(h[0],h[1],h[2],h[3],-.6),'dark'); continue
            f.window(b,*h,cols=3,top=.0); f.box(b,h[0]-.06,h[1]+.06,h[2]-.08,h[2],-.1,.07,'concrete')
    f=W[0]
    for u in(1.6,12.6,16.4,27): f.box(b,u,u+.09,ZB+.1,WT,0,.09,'steel')
    f.box(b,3,11,4.75,4.8,0,.05,'dark'); f.box(b,17.5,26,4.72,4.78,0,.05,'dark')
    b.poly([(A0,Y0,WT+.62),(A1,Y0,WT+.62),(A1,Y1,WT+.62),(A0,Y1,WT+.62)],'asphalt',sub=4)
    # clerestory storey
    C0,C1,D0,D1=69.5,81.5,-9.5,6.0; Z2=WT+.62
    for k,f in enumerate((Face((C0,D1),(C0,D0)),Face((C0,D0),(C1,D0)),Face((C1,D0),(C1,D1)),Face((C1,D1),(C0,D1)))):
        j=.006*(k%2)
        f.wall(b,Z2,Z2+.75,'whitebrick',tint=BUFF); f.window(b,0,f.L,Z2+.75,Z2+1.75,d=-.02,cols=round(f.L/1.9),fr=.09); f.box(b,-.35+j,f.L+.35-j,Z2+1.75,Z2+2.35-j,-.3,.35,'white',skip='')
    b.poly([(C0,D0,Z2+2.35),(C1,D0,Z2+2.35),(C1,D1,Z2+2.35),(C0,D1,Z2+2.35)],'concrete',tint=(.7,.7,.7),sub=4)
    def rail(p,z,h=1.0,m=GALV):
        for a,c in zip(p[:-1],p[1:]):
            L=math.dist(a,c); k=max(1,round(L/2)); [b.bar((a[0],a[1],z+t),(c[0],c[1],z+t),.045,.045,m,caps=False,sub=9) for t in(h,h/2)]
            for i in range(k+1): b.box((lerp(a[0],c[0],i/k),lerp(a[1],c[1],i/k),z),(.045,.045,h),m,skip='b')
    rail([(A0+.2,Y1-.2),(A0+.2,Y0+.2),(A1-.2,Y0+.2)],WT+.7); rail([(A0+.2,Y1-.2),(A1-.2,Y1-.2)],WT+.7); rail([(C0,D0),(C0,D1),(C1,D1),(C1,D0),(C0,D0)],Z2+2.35)
    # supports
    for x in(66.45,75,83.55):
        for y in(-9.3,9.3): b.box((x,y,-.6),(.8,.75,ZB+.6),'concrete',tint=(.74,.71,.65))
        b.box((x,13,-.6),(.8,.75,ZB+.6),'concrete',tint=(.74,.71,.65)); b.box((x,0,4.15),(.6,7.0,.45),'concrete',tint=(.7,.68,.62),skip='')
        for sy in(-1,1): b.box((x,sy*11,4.22),(.6,3.2,.38),'concrete',tint=(.7,.68,.62),skip='')
    Face((A0,-13),(A1,-13)).wall(b,-.6,ZB,'concrete',tint=(.6,.58,.52)); Face((A1,-13),(A0,-13)).wall(b,-.6,ZB,'concrete',tint=(.6,.58,.52)); Face((A0,-13),(A0,-16)).wall(b,-.6,ZB,'concrete',tint=(.7,.68,.6))
    for sy in(-1,1): f=Face((A0,-hw),(A1,-hw)) if sy<0 else Face((A1,hw),(A0,hw)); f.wall(b,-.55,ZB,'whitebrick',tint=tuple(.8*v for v in BUFF))
    Face((A1,-hw),(A1,hw)).wall(b,-.55,ZB,'whitebrick',tint=BUFF)
    # street side: canopy and forecourt
    b.box((A1+1.4,-1.7,ZF+2.5),(2.8,9,.5),'navy',skip='',top='concrete'); b.sign(Face((A1+2.81,-6.0),(A1+2.81,2.6)),1.3,7.3,ZF+2.52,ZF+2.98,.004,'northolt'); b.box((A1+3,(Y0+Y1)/2,ZB),(6,Y1-Y0,ZF-ZB-.01),'concrete',skip='',top='slabs',sub=4); rail([(A1,Y1-.1),(90,Y1-.1)],ZF)
    for x in(89.4,): [b.box((x,y,-.6),(.8,.75,ZB+.6),'concrete',tint=(.74,.71,.65)) for y in(-13,-9.3,9.3,13)]
    # ---- canopy, bare frame, furniture
    cols=[13,19,25,31,37]; zc,ze=s.canopy(10.2,46.2,cols)
    x=-3.0; b.box((x,0,P),(.32,.32,4.05),GALV); [b.box((x,0,P+h),(.37,.37,.15),BAND,skip='') for h in(2.62,)]
    for sy in(-1,1):
        b.bar((x,sy*.14,P+3.95),(x,sy*4.0,P+4.62),.16,.46,GALV,.17)
        for v in(3.0,3.6): b.box((x,sy*v,P+3.9),(.04,.04,.55),'dark',skip='bt')
        b.box((x,sy*3.3,P+3.86),(.06,.9,.05),GALV,skip=''); b.box((x+.15,sy*3.5,P+3.66),(.3,.12,.13),'white',skip=''); b.box((x+.15,sy*3.1,P+3.66),(.3,.12,.13),'white',skip='')
    s.monolith(-3.0,'wayR',col=True)
    for x in(-34.5,-19.5): s.monolith(x,'wayR')
    s.monolith(22,'wayR'); s.monolith(34,'wayR',benches=False)
    for x in(-39.5,-31,-23.5,-15.5,-8,4): s.post(x)
    for x in(-27.2,6.9,28): s.bench(x,.22,1); s.bench(x,-.22,-1); s.solid(x-1.2,x+1.2,-.78,.78)
    # line diagram totem on a column
    b.box((37,0,P+.42),(.5,1.75,1.96),GALV,skip=''); f=Face((37.25,-.875),(37.25,.875)); b.sign(f,.02,1.73,P+.44,P+2.36,.004,'totem'); f=Face((36.75,.875),(36.75,-.875)); f.box(b,.02,1.73,P+.44,P+2.36,0,.004,'white'); b.sign(f,.12,.82,P+.95,P+1.94,.008,'ad1'); b.sign(f,.93,1.63,P+.95,P+1.94,.008,'times'); s.solid(36.7,37.3,-.9,.9)
    for x in(20.5,33):
        for y,n in((2.35,'ledE'),(-2.35,'ledW')): s.hang(x,y,2.15,.5,P+2.55,n,n,mat='black',rod=.75,th=.16)
    for x in(41,11.2): s.hang(x,1.9,1.3,.34,P+2.6,'wayR' if x>20 else 'wayL','wayL' if x>20 else 'wayR',rod=.75); s.hang(x,-1.9,1.3,.34,P+2.6,'wayL' if x>20 else 'wayR','wayR' if x>20 else 'wayL',rod=.75)
    s.hang(17.8+.4,2.3,1.6,.38,P+2.55,'hangE2','hangE',rod=.75); s.hang(17.8+.4,-2.3,1.6,.38,P+2.55,'hangW2','hangW',rod=.75)
    # glazed shelter under the canopy
    g0,g1,gw=14.1,17.9,1.3
    for y in(-gw,gw):
        for x in np.linspace(g0,g1,4): b.box((x,y,P),(.07,.07,2.45),GALV)
        for z in(.04,2.35): b.box(((g0+g1)/2,y,P+z),(g1-g0,.08,.1),GALV,skip='')
        b.poly([(g0,y,P+.1),(g1,y,P+.1),(g1,y,P+2.35),(g0,y,P+2.35)],'glassc'); b.box(((g0+g1)/2,y,P+1.35),(g1-g0,.012,.07),'white',skip='')
    b.poly([(g0,-gw,P+.1),(g0,gw,P+.1),(g0,gw,P+2.35),(g0,-gw,P+2.35)],'glassc'); b.box((g0,0,P+2.35),(.08,2*gw,.1),GALV,skip=''); b.box((g1,0,P+2.35),(.08,2*gw,.1),GALV,skip=''); b.box((g1,-.9,P+.1),(.012,.8,2.25),'glassc'); s.bench(16,.1,1); s.bench(16,-.1,-1); s.solid(g0,g1,-gw,gw)
    s.helppoint(26.2,.0); s.helppoint(-12,0)
    for x,y in((30.2,0),(9.2,0),(-25,0),(40.3,1.2)): s.bin(x,y)
    for x,y,m in((-29.6,0,GALV),(-10,.0,'white'),(-6.2,0,GALV),(.6,.1,'white'),(-17,0,GALV)): s.planter(x,y,m)
    for x in(12,30.5,39): # cctv under the eaves
        for sy in(-1,1): b.box((x,sy*3.4,zc+.18),(.04,.04,.45),'dark',skip='bt'); b.box((x+.12,sy*3.4,zc+.06),(.34,.13,.13),'white',skip='')
    # ---- staff building at the country end, buff brick with swept parapets
    x0,x1=-61.8,-45.0; hw=1.9; H=4.05; brick=dict(tint=BUFF)
    for f in(Face((x0,-hw),(x1,-hw)),Face((x1,hw),(x0,hw))):
        L=f.L; east=(lambda u:u) if f.t[0]<0 else (lambda u:L-u)
        d=[(sorted((east(a),east(a+w)))[0],sorted((east(a),east(a+w)))[1],P,P+2.15,k) for a,w,k in((2.2,.95,0),(5.0,1.5,1),(10.2,.95,0),(13.2,.95,0))]
        f.wall(b,P,H,'whitebrick',[q[:4] for q in d],rev=.16,**brick)
        for u0,u1,z0,z1,k in d:
            b.poly(f.q(u0,u1,z0,z1,-.15),'wood' if k else 'steel',tint=(.8,.8,.8) if not k else (.9,.85,.8)); 
            if k: [f.box(b,u0+.15*i,u0+.15*i+.012,z0,z1,-.15,-.135,'black') for i in range(1,10)]
            f.box(b,u0-.08,u1+.08,z1,z1+.12,-.05,.03,'concrete',skip='')
        for a in(0,4.2,8.4,12.6,16.4): u=east(a); u0=min(max(u-.22,-.06),L-.38); f.box(b,u0,u0+.44,P,H+.18,0,.09,'whitebrick',skip='b',**brick); f.box(b,u0-.03,u0+.47,H+.18,H+.26,-.1,.12,'concrete')
        f.box(b,.02,L-.02,H,H+.09,-.22,.05,'concrete',skip=''); f.box(b,0,L,P,P+.24,0,.22,'whitebrick',tint=(.9,.76,.55)); 
        for a,w,z,h,nm in((3.5,.75,.95,1.06,'times'),(7.2,.95,1.15,.43,'bN'),(11.5,.75,.95,1.06,'ad1')): u0=min(east(a),east(a+w)); f.box(b,u0-.05,u0+w+.05,P+z-.05,P+z+h+.05,0,.05,GALV,skip=''); b.sign(f,u0,u0+w,P+z,P+z+h,.055,nm)
        for a in(1.2,6.2,9.6,14.8): u=east(a); f.box(b,u,u+.05,P+2.95,P+3.0,0,.45,'dark'); s.lamp(*f.p(u+.03,P+2.74,.45))
        f.box(b,east(8.0),east(8.0)+.35,P+2.35,P+2.75,0,.03,'dark')
    for f in(Face((x1,-hw),(x1,hw)),Face((x0,hw),(x0,-hw))):   # end walls: swept parapet
        f.wall(b,P,3.62,'whitebrick',**brick); f.box(b,-.02,f.L+.02,3.62,3.78,-.1,.10,'white',skip=''); n=14; top=lambda u:4.02+.82*max(0,abs(u-f.L/2)/(f.L/2)*1.55-.55)**2
        for i in range(n):
            u0,u1=f.L*i/n,f.L*(i+1)/n; b.poly([f.p(u0,3.78),f.p(u1,3.78),f.p(u1,top(u1)),f.p(u0,top(u0))],'whitebrick',**brick); b.poly([f.p(u1,3.78,-.24),f.p(u0,3.78,-.24),f.p(u0,top(u0),-.24),f.p(u1,top(u1),-.24)],'whitebrick',**brick)
            b.poly([f.p(u0,top(u0),.03),f.p(u1,top(u1),.03),f.p(u1,top(u1),-.27),f.p(u0,top(u0),-.27)],'concrete'); b.poly([f.p(u0,top(u0)-.07,.03),f.p(u1,top(u1)-.07,.03),f.p(u1,top(u1),.03),f.p(u0,top(u0),.03)],'concrete')
        for u in(0,f.L): Q=[f.p(u,3.78,0),f.p(u,3.78,-.24),f.p(u,top(u),-.24),f.p(u,top(u),0)]; b.poly(Q if u else Q[::-1],'whitebrick',**brick)
        f.box(b,.15,1.45,P,P+1.55,0,.05,GALV); [f.box(b,.2,1.4,P+.1+i*.12,P+.17+i*.12,.05,.075,'steel') for i in range(12)]
        f.box(b,1.7,1.78,P,3.62,0,.08,'white'); f.box(b,.05,1.78,P+2.2,P+2.28,0,.08,'white')
        for u in(2.2,3.2): f.box(b,u,u+.12,P+2.45,P+2.58,0,.32,'white',skip='')
        f.box(b,2.35,3.1,P+.95,P+2.01,0,.05,GALV,skip=''); b.sign(f,2.39,3.06,P+.99,P+1.97,.055,'ad0')
    b.poly([(x0,-hw+.2,3.86),(x1,-hw+.2,3.86),(x1,0,4.12),(x0,0,4.12)],'corrug',tint=(.9,.95,1)); b.poly([(x0,0,4.12),(x1,0,4.12),(x1,hw-.2,3.86),(x0,hw-.2,3.86)],'corrug',tint=(.9,.95,1))
    s.solid(x0,x1,-hw-.22,hw+.22)
    s.gate(-63.4,-4.0,-2.0,1); s.gate(-63.4,2.0,4.0,1); s.gate(-62.6,-2.0,2.0,1); s.gate(63.6,-4.0,-2.0,-1); s.gate(63.6,2.0,4.0,-1)
    # ---- line side
    s.rack(-95,64,8.35); s.rack(-95,64,-8.35)
    for x,y in((-52,-9.6),(-20,9.7),(24,-9.7),(52,9.8)): b.box((x,y,-.6),(.75,.5,1.75),'steel'); b.box((x,y,1.15),(.85,.6,.05),'dark')
    for x,y in((-46,9.5),(8,9.5)): b.box((x,y,-.6),(.08,.08,2.0),GALV); b.cyl((x+.05,y,1.15),.3,.02,'white',14,axis='x',caps='tb')
    r=np.random.default_rng(12)
    for x in np.arange(-94,62,5.4): s.trees.append([round(float(x+r.uniform(-2,2)),1),round(float(r.uniform(14.5,20)),1),round(float(r.uniform(.75,1.25)),2)])
    for x in np.arange(-96,96,5.0): s.trees.append([round(float(x+r.uniform(-2,2)),1),round(float(-r.uniform(24.5,33)),1),round(float(r.uniform(.8,1.35)),2)])
    return s.finish(terrain=dict(bed=-.55,ground=3.0,pavement_y=5.3),notes='Ticket hall stands on frames over the tracks at x 66..84 (underside y 4.6; piers at z +-9.3, -13; bank wall z 13), forecourt deck x 84..90 at y 5.3, meant to meet the lead\'s Mandeville Road bridge at x 98. Freight track z -17 stays clear (building ends z -13.5). Stairs are real but barred at x 45.2. Cable runs at z +-8.35 from x -95 to 64.')
# ---------------------------------------------------------------- the three plain stations
def basic(key,file,name,band,slat,can,cols,way,stair,extra,ground,led):
    s=Station(key,name,band); s.key_file=file; s.slat=slat; b=s.b; x0,x1,face=stair   # face: +1 the stair mouth looks east, -1 west
    s.platform('slabs',(.92,.88,.84),1.8,holes=[(x0+.3,x1-.3,-1.6,1.6)]); s.canopy(*can,cols)
    # stair enclosure: plain block with a real mouth
    hw=1.75; m=x1 if face>0 else x0; H=P+2.95; wm,wt=extra
    for f in(Face((x0,-hw),(x1,-hw)),Face((x1,hw),(x0,hw))): f.wall(b,P,H,wm,tint=wt); f.box(b,0,f.L,P,P+.15,0,.03,'dark'); L=f.L; [ (f.box(b,L/2-1-.05+o,L/2+1+.05+o,P+1.1,P+2.11,0,.05,GALV,skip=''),b.sign(f,L/2-1+o,L/2+1+o,P+1.15,P+2.06,.055,'b'+key)) for o in(0,)]
    en=Face((m,-hw),(m,hw)) if face>0 else Face((m,hw),(m,-hw)); en.wall(b,P,H,wm,[(.5,3.0,P,P+2.3)],rev=.25,tint=wt); o=x0 if face>0 else x1; ot=Face((o,hw),(o,-hw)) if face>0 else Face((o,-hw),(o,hw)); ot.wall(b,P,H,wm,tint=wt); b.sign(en,1.1,2.4,P+2.4,P+2.75,.01,'wayR' if face>0 else 'wayL')
    b.box(((x0+x1)/2,0,H),(x1-x0+.2,2*hw+.2,.14),'concrete',tint=(.6,.6,.6),skip='')
    up=ground>0; n=20; L=x1-x0-1.4
    for i in range(n):
        a=m-face*(1.0+L*i/n); c=m-face*(1.0+L*(i+1)/n); z0=P+(1 if up else -1)*.16*i; z1=P+(1 if up else -1)*.16*(i+1)
        if up and z1>H-.1: break
        X=sorted((a,c)); zt=z1 if up else z0; b.poly([(X[0],-1.6,zt),(X[1],-1.6,zt),(X[1],1.6,zt),(X[0],1.6,zt)],'concrete',tint=(.75,.73,.7)); xr=a if up else c; Q=[(xr,1.6*face,min(z0,z1)),(xr,-1.6*face,min(z0,z1)),(xr,-1.6*face,max(z0,z1)),(xr,1.6*face,max(z0,z1))]; b.poly(Q[::-1] if up else Q[::-1],'concrete',tint=(.55,.54,.52)); b.poly(Q,'concrete',tint=(.55,.54,.52)) if not up else None
    X=sorted((m,m-face*1.0)); b.poly([(X[0],-1.6,P),(X[1],-1.6,P),(X[1],1.6,P),(X[0],1.6,P)],'slabs')
    zlo=P-3.3 if not up else P
    for sy in(-1,1): Q=[(x0,sy*(hw-.12),zlo),(x1,sy*(hw-.12),zlo),(x1,sy*(hw-.12),H),(x0,sy*(hw-.12),H)]; b.poly(Q[::-1] if sy<0 else Q,'creamtile')
    b.poly([(x0,hw,H-.02),(x1,hw,H-.02),(x1,-hw,H-.02),(x0,-hw,H-.02)],'white'); b.poly([ot.p(3.5,zlo,-.12),ot.p(0,zlo,-.12),ot.p(0,H,-.12),ot.p(3.5,H,-.12)],'creamtile')
    bx=m-face*.55; b.box((bx,0,P+.45),(.05,2.5,.06),'yellow',skip=''); b.box((bx,0,P+.95),(.05,2.5,.06),'yellow',skip=''); f=Face((bx+.03*face,-.6*face),(bx+.03*face,.6*face)); f.box(b,0,1.2,P+.5,P+.92,0,.02,'white'); b.sign(f,.01,1.19,P+.505,P+.915,.024,'closed')
    s.solid(x0,x1,-hw,hw)
    # furniture
    c0,c1=can; mid=[(a+c)/2 for a,c in zip(cols[:-1],cols[1:])]; W=lambda x:'wayR' if x<m else 'wayL'
    for x in mid[::2]: s.monolith(x,W(x))
    for i,x in enumerate(mid[1::2]):
        if i==0:
            for y,nm in((2.35,led[0]),(-2.35,led[1])): s.hang(x,y,2.15,.5,P+2.55,nm,nm,mat='black',rod=.75,th=.16)
        else: s.bench(x,.22,1); s.bench(x,-.22,-1); s.solid(x-1.2,x+1.2,-.78,.78)
    op=[x for x in np.arange(-58,60,8.5) if x<c0-3 or x>c1+3]; op=[x for x in op if not x0-1.5<x<x1+1.5]
    for x in op: s.post(float(x))
    for x in op[::2]:
        if not(c0-2<x+4.2<c1+2 or x0-2<x+4.2<x1+2) and x+4.2<60: s.monolith(float(x+4.2),W(x))
    s.gate(-63.4,-4.0,0,1); s.gate(-63.4,0,4.0,1)
    if not x1>62: s.gate(63.4,-4.0,0,-1); s.gate(63.4,0,4.0,-1)
    return s
def southruislip():
    s=basic('S','southruislip','South Ruislip','col_190_140_14','col_34_30_28',(-14,34),[-11,-5,1,7,13,19,25,31],None,(33,44,-1),('whitebrick',BUFF),-5,('ledE','ledW')); b=s.b
    b.box((56,-20,-5),(18,14,5.0),'whitebrick',tint=BUFF,sub=5,top='asphalt')   # plain block for the ticket hall, street level south of the line
    s.trees=[[x,z,.9] for x,z in((-60,17),(-48,19),(-37,16),(-22,18),(-10,17),(3,19),(16,16),(28,18))]
    return s.finish(terrain=dict(ground=-5),notes='Plain version. Ticket hall is one block at x 47..65, z 13..27, top y 0 (real one is a glazed drum on this side). Main-line platforms, fences and the street bridge are not modelled.')
def ruislipgardens():
    s=basic('R','ruislipgardens','Ruislip Gardens','black','col_70_22_26',(-18,24),[-15,-9,-3,3,9,15,21],None,(-29,-17.5,1),('col_58_14_16',(1,1,1)),-5,('ledE','ledW')); b=s.b
    b.box((-24,-19,-5),(16,10,4.0),'redbrick',sub=5,top='asphalt')
    s.trees=[[x,z,.9] for x,z in((-55,18),(-44,16),(-8,17),(4,19),(17,16),(31,18),(46,17),(57,19),(-50,-38),(-20,-37),(12,-39),(40,-37))]
    return s.finish(terrain=dict(ground=-5),notes='Plain version. Ticket hall is one brick block at x -32..-16, z 14..24, top y -1. The street bridge is not modelled.')
def westruislip():
    s=basic('W','westruislip','West Ruislip','col_190_140_14','col_34_30_28',(-46,-6),[-43,-37,-31,-25,-19,-13,-8.5],None,(-59,-45.5,1),('whitebrick',BUFF),3,('ledT','ledT')); b=s.b
    for y in(-9.6,9.6,13.5,29): b.box((-76,y,-.6),(14,.9,5.2),'concrete',tint=(.74,.71,.65),sub=4)
    b.box((-76,9,4.6),(16,46,1.1),'concrete',skip='',top='asphalt',sub=5); b.box((-83.8,9,5.7),(.3,46,1.0),'whitebrick',tint=BUFF,sub=5); b.box((-71.5,-1,5.7),(7,24,4.0),'whitebrick',tint=BUFF,sub=4,top='asphalt'); b.box((-71.5,-1,9.7),(7.4,24.4,.5),'white',skip='',sub=5)
    b.box((-68.15,21.8,5.7),(.3,20.4,1.0),'whitebrick',tint=BUFF,sub=5)
    s.trees=[[x,z,.95] for x,z in((-50,17),(-38,19),(-24,17),(-8,18),(8,17),(24,19),(40,17),(56,18))]
    return s.finish(bridge=[-84,-68],terrain=dict(ground=3),notes='Plain version. Road deck over all tracks at x -84..-68, z -32..14, underside y 4.6, road y 5.7; piers at z -9.6 9.6 -13.5 -29 (clear of the main line). Ticket hall is one block on the deck. End of the line: next-train boards list eastbound trains on both platforms. Main-line platforms, footbridges and depot are not modelled.')
if __name__=='__main__':
    want=sys.argv[1:] or['northolt','southruislip','ruislipgardens','westruislip']; f=OUT+'stations.json'; J={d['file']:d for d in json.load(open(f))} if os.path.exists(f) else {}
    for w in want: d=globals()[w](); J[d['file']]=d
    json.dump([J[k+'.glb'] for k in('northolt','southruislip','ruislipgardens','westruislip') if k+'.glb' in J],open(f,'w'),separators=(',',':'))
