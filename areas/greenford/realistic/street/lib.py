"""Mesh toolkit + tiny GLB writer. Authoring space: z up, front -X, nearside -Y. Output: y up."""
import numpy as np, json, struct, io
from shapely.geometry import Polygon, LineString, MultiPolygon, Point, box as sbox
from shapely import affinity
from shapely.ops import unary_union
from shapely.prepared import prep
A=np.array
MAT={ # base(linear), alpha, metal, rough, extra
 'PAINT':((.30,.33,.36),1,.0,.32,dict(coat=1)),'GLASS':((.012,.016,.018),.38,0,.04,{}),'CHROME':((.78,.79,.80),1,1,.13,{}),'MIRROR':((.8,.82,.84),1,1,.03,{}),
 'RUBBER':((.012,.012,.013),1,0,.62,{}),'TYRE':((.016,.016,.017),1,0,.88,{}),'PLASTIC_BLACK':((.022,.022,.024),1,0,.52,{}),'GLOSS_BLACK':((.008,.008,.009),1,0,.12,{}),
 'SHUT':((.004,.004,.004),1,0,.9,{}),'DARK':((.006,.006,.007),1,0,.95,{}),'INTERIOR':((.028,.028,.031),1,0,.85,{}),'SEAT':((.045,.046,.052),1,0,.9,{}),
 'LAMP_CLEAR':((.75,.8,.85),.16,0,.03,{}),'LAMP_BULB':((.95,.95,.93),1,0,.2,dict(em=(.5,.5,.48))),'LAMP_RED':((.36,.006,.008),1,0,.08,dict(em=(.05,0,0))),'LAMP_RED_DARK':((.10,.003,.004),1,0,.06,{}),'LAMP_AMBER':((.75,.20,.01),1,0,.12,{}),
 'ALLOY':((.50,.51,.53),1,.85,.32,{}),'STEEL':((.36,.37,.38),1,1,.42,{}),'DISC':((.30,.29,.28),1,1,.38,{}),'GALV':((.42,.44,.45),1,.8,.55,{}),
 'BLACK_PAINT':((.010,.010,.011),1,0,.34,{}),'GREEN_PAINT':((.012,.050,.028),1,0,.45,{}),'RED_PAINT':((.42,.012,.012),1,0,.26,dict(coat=1)),'WHITE':((.78,.78,.76),1,0,.45,{}),
 'SIG_R':((.55,.01,.01),1,0,.25,{}),'SIG_A':((.60,.22,.01),1,0,.25,{}),'SIG_G':((.01,.42,.20),1,0,.25,{}),
 'YELLOW':((.80,.48,.01),1,0,.4,{}),'WOOD':((.30,.17,.08),1,0,.6,{}),'PANEL_GLASS':((.55,.68,.66),.17,0,.03,{}),'LENS':((.85,.87,.88),.55,0,.15,{}),'FLOOR':((.06,.065,.075),1,0,.8,{}),'BUS_SEAT':((.035,.07,.20),1,0,.85,{}),'POLE_YELLOW':((.75,.40,.01),1,0,.35,{}),
}
class Mesh:
    def __init__(s): s.d={}
    def add(s,mat,V,N,U=None):
        V=np.asarray(V,float).reshape(-1,3,3); 
        if not len(V): return
        N=np.asarray(N,float).reshape(-1,3,3); U=np.zeros((len(V),3,2)) if U is None else np.asarray(U,float).reshape(-1,3,2)
        s.d.setdefault(mat,[]).append((V,N,U))
    def merge(s,o,M=None,mir=False,remap=None):
        for m,L in o.d.items():
            for V,N,U in L:
                if M is not None: V=V@M[:3,:3].T+M[:3,3]; N=N@np.linalg.inv(M[:3,:3])
                if M is not None and np.linalg.det(M[:3,:3])<0: mir_=not mir
                else: mir_=mir
                if mir: V=V*[1,-1,1]; N=N*[1,-1,1]
                if mir_: V=V[:,::-1]; N=N[:,::-1]; U=U[:,::-1]
                s.add((remap or {}).get(m,m),V,N,U)
        return s
    def tris(s): return sum(len(V) for L in s.d.values() for V,_,_ in L)
    def bounds(s): P=np.concatenate([V.reshape(-1,3) for L in s.d.values() for V,_,_ in L]); return P.min(0),P.max(0)
    # --- primitives
    def grid(s,mat,P,flip=False,closeu=False,uv=None,N=None):
        """P[i,j,3] smooth grid"""
        P=np.asarray(P,float)
        if N is None:
            du=np.gradient(P,axis=0) if not closeu else np.roll(P,-1,0)-np.roll(P,1,0)
            if closeu: Q=P[:-1]; d=np.roll(Q,-1,0)-np.roll(Q,1,0); du=np.concatenate([d,d[:1]])
            dv=np.gradient(P,axis=1); N=np.cross(du,dv); l=np.linalg.norm(N,axis=2,keepdims=True); N=N/np.maximum(l,1e-12)
            bad=l[...,0]<1e-9
            if bad.any():
                for j in range(P.shape[1]):
                    if bad[:,j].all(): N[:,j]=N[:,min(j+1,P.shape[1]-1)].mean(0) if j==0 else N[:,j-1].mean(0)
                N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
        if uv is None: uv=np.zeros(P.shape[:2]+(2,))
        q=lambda A_:np.stack([np.stack([A_[:-1,:-1],A_[1:,:-1],A_[1:,1:]],2),np.stack([A_[:-1,:-1],A_[1:,1:],A_[:-1,1:]],2)],2).reshape(-1,3,A_.shape[-1])
        V,NN,U=q(P),q(N),q(uv); ar=np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1)>1e-10; V,NN,U=V[ar],NN[ar],U[ar]
        if flip: V=V[:,::-1]; NN=-NN[:,::-1]; U=U[:,::-1]
        # winding must agree with normal
        s.add(mat,V,NN,U)
    def flat(s,mat,V,U=None):
        V=np.asarray(V,float).reshape(-1,3,3); n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); l=np.linalg.norm(n,axis=1,keepdims=True); k=l[:,0]>1e-12; n=n/np.maximum(l,1e-12)
        s.add(mat,V[k],np.repeat(n[:,None],3,1)[k],None if U is None else np.asarray(U,float).reshape(-1,3,2)[k])
    def quad(s,mat,a,b,c,d,uv=None): s.flat(mat,[a,b,c,a,c,d],None if uv is None else [uv[i] for i in(0,1,2,0,2,3)])
    def box(s,mat,c,size,r=0,M=None,seg=1,uvface=None):
        """rounded box, centre c. smooth bevel r"""
        h=A(size,float)/2; r=min(r,h.min()*.999); m=Mesh()
        for ax in range(3):
            u,v=(ax+1)%3,(ax+2)%3
            for sg in(1,-1):
                if r<=0:
                    P=[]
                    for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): p=np.zeros(3); p[ax]=sg*h[ax]; p[u]=a*h[u]; p[v]=b*h[v]; P.append(p)
                    if sg<0: P=P[::-1]
                    m.quad(mat,*P); continue
                t=[-1+i/seg for i in range(seg+1)]; T=[(x,-1) for x in t]+[(-x,1) for x in t[::-1]]
                P=np.zeros((len(T),len(T),3)); N=np.zeros_like(P)
                for i,(a,sa) in enumerate(T):
                    for j,(b,sb) in enumerate(T):
                        d=np.zeros(3); d[ax]=sg; d[u]=np.tan(a*np.pi/4); d[v]=np.tan(b*np.pi/4); d/=np.linalg.norm(d)
                        p=np.zeros(3); p[ax]=sg*(h[ax]-r); p[u]=sa*(h[u]-r); p[v]=sb*(h[v]-r); P[i,j]=p+d*r; N[i,j]=d
                m.grid(mat,P,N=N if sg>0 else -N,flip=sg<0)
        T=np.eye(4) if M is None else A(M,float).copy(); T2=np.eye(4); T2[:3,3]=c; s.merge(m,T@T2)
    def lathe(s,mat,pieces,n=24,M=None,a0=0,a1=2*np.pi):
        """pieces: list of [(r,z),...] revolved about z; list order bottom->top, outward = right side of travel"""
        if not isinstance(pieces[0],list): pieces=[pieces]
        full=abs(a1-a0-2*np.pi)<1e-6; th=np.linspace(a0,a1,n+1); cs=np.stack([np.cos(th),np.sin(th)],1); m=Mesh()
        for pc in pieces:
            p=A(pc,float); d=np.gradient(p,axis=0) if len(p)>2 else np.repeat(p[1:]-p[:1],2,0); nn=np.stack([d[:,1],-d[:,0]],1); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
            P=np.stack([np.stack([c*p[:,0],q*p[:,0],p[:,1]],1) for c,q in cs]); N=np.stack([np.stack([c*nn[:,0],q*nn[:,0],nn[:,1]],1) for c,q in cs])
            m.grid(mat,P,N=N)
        s.merge(m,M)
    def cyl(s,mat,a,b,r,r2=None,n=12,cap=True,bev=0):
        a,b=A(a,float),A(b,float); L=np.linalg.norm(b-a); r2=r if r2 is None else r2; pc=[]
        if bev: pc=[[(0,0),(r-bev,0)],[(r-bev,0),(r-bev*.3,bev*.3),(r,bev),(r2,L-bev),(r2-bev*.3,L-bev*.3),(r2-bev,L)],[(r2-bev,L),(0,L)]]
        else: pc=([[(0,0),(r,0)]] if cap else [])+[[(r,0),(r2,L)]]+([[(r2,L),(0,L)]] if cap else [])
        s.lathe(mat,pc,n,frame(a,b-a))
    def tube(s,mat,path,r,n=8,closed=False,cap=True):
        P=A(path,float); k=len(P); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True); u=np.cross(T[0],[0,0,1.]); 
        if np.linalg.norm(u)<.1: u=np.cross(T[0],[0,1.,0])
        R=np.broadcast_to(r,(k,)); G=[];NN=[]
        for i in range(k):
            u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u); v=np.cross(T[i],u); a=np.linspace(0,2*np.pi,n+1); d=np.outer(np.cos(a),u)+np.outer(np.sin(a),v); G.append(P[i]+d*R[i]); NN.append(d)
        G,NN=A(G),A(NN)
        if closed: G=np.concatenate([G,G[:1]]); NN=np.concatenate([NN,NN[:1]])
        s.grid(mat,G.transpose(1,0,2),N=NN.transpose(1,0,2))
        if cap and not closed:
            for e,sg in((0,-1),(-1,1)):
                for j in range(n): t=[P[e],G[e][j],G[e][j+1]]; s.flat(mat,t if sg>0 else t[::-1])
    def poly(s,mat,pg,z0,z1=None,M=None,bev=0):
        """extrude shapely polygon in xy from z0 to z1 (z1 None: single face up at z0)"""
        m=Mesh(); top=z0 if z1 is None else z1
        for g in polys(pg):
            t=triang(g); m.flat(mat,[[(x,y,top) for x,y in q] for q in t])
            if z1 is not None:
                m.flat(mat,[[(x,y,z0) for x,y in q[::-1]] for q in t])
                for ring in [g.exterior,*g.interiors]:
                    c=A(ring.coords); e=c[1:]-c[:-1]; 
                    if ring.is_ccw==(ring is not g.exterior): c=c[::-1]; e=c[1:]-c[:-1]
                    nn=np.stack([e[:,1],-e[:,0]],1); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9)
                    for i in range(len(e)):
                        def vn(i,o): 
                            k=(i+o)%len(e); w=nn[i]+nn[k] if nn[i]@nn[k]>.75 else nn[i]; w=w/np.linalg.norm(w); return (*w,0)
                        a,b=c[i],c[i+1]; na,nb=vn(i,-1),vn(i,1); V=[(*a,z0),(*b,z0),(*b,z1),(*a,z0),(*b,z1),(*a,z1)]; m.add(mat,V,[na,nb,nb,na,nb,na])
        s.merge(m,M)
def frame(o,zdir,xdir=None):
    z=A(zdir,float); z/=np.linalg.norm(z); x=A(xdir if xdir is not None else ([1,0,0] if abs(z[0])<.9 else [0,1,0]),float); x-=z*(x@z); x/=np.linalg.norm(x); M=np.eye(4); M[:3,0]=x; M[:3,1]=np.cross(z,x); M[:3,2]=z; M[:3,3]=o; return M
def polys(g):
    if g.is_empty: return []
    if g.geom_type=='Polygon': return [g] if g.area>1e-10 else []
    return [q for k in getattr(g,'geoms',[]) for q in polys(k)]
import mapbox_earcut as _e
def triang(g):
    rs=[A(g.exterior.coords)[:-1]]+[A(i.coords)[:-1] for i in g.interiors]; v=np.concatenate(rs); e=np.cumsum([len(r) for r in rs]).astype(np.uint32); t=v[_e.triangulate_float64(v,e).reshape(-1,3)]
    d=(t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0]); t[d<0]=t[d<0][:,::-1]; return t[abs(d)>1e-12]
# ---- glb
def write(path,nodes,mats=None,images=None):
    """nodes: list of (name, Mesh, translation(z-up) )"""
    MM={**MAT,**(mats or {})}; bin_=bytearray(); bv=[]; acc=[]; js=dict(asset=dict(version='2.0',generator='greenford street kit'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=[],meshes=[],materials=[],accessors=acc,bufferViews=bv); mi={}; ti={}
    def view(b,tgt=None):
        while len(bin_)%4: bin_.append(0)
        d=dict(buffer=0,byteOffset=len(bin_),byteLength=len(b)); 
        if tgt: d['target']=tgt
        bin_.extend(b); bv.append(d); return len(bv)-1
    def tex(k):
        if k not in ti:
            b,mime=images[k]; js.setdefault('images',[]).append(dict(bufferView=view(b),mimeType=mime,name=k)); js.setdefault('samplers',[dict(magFilter=9729,minFilter=9987)]); js.setdefault('textures',[]).append(dict(source=len(js['images'])-1,sampler=0)); ti[k]=len(js['textures'])-1
        return ti[k]
    def mat(n):
        if n not in mi:
            c,a,me,ro,ex=MM[n]; m=dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*map(float,c),float(a)],metallicFactor=float(me),roughnessFactor=float(ro)))
            if a<1: m['alphaMode']='BLEND'
            if ex.get('tex'): m['pbrMetallicRoughness']['baseColorTexture']=dict(index=tex(ex['tex']))
            if ex.get('mask'): m['alphaMode']='MASK'; m['alphaCutoff']=.5
            if ex.get('em'): m['emissiveFactor']=list(ex['em'])
            if ex.get('emtex'): m['emissiveTexture']=dict(index=tex(ex['emtex'])); m['emissiveFactor']=[ex.get('k',1)]*3
            if ex.get('two'): m['doubleSided']=True
            if ex.get('coat'): m['extensions']=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1,clearcoatRoughnessFactor=.03)); js['extensionsUsed']=['KHR_materials_clearcoat']
            js['materials'].append(m); mi[n]=len(js['materials'])-1
        return mi[n]
    tot=0; lo=A([9e9]*3); hi=-lo
    for name,m,tr in nodes:
        pr=[]
        for mt,L in m.d.items():
            V=np.concatenate([l[0] for l in L]).reshape(-1,3); N=np.concatenate([l[1] for l in L]).reshape(-1,3); U=np.concatenate([l[2] for l in L]).reshape(-1,2)
            N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); lo=np.minimum(lo,V.min(0)+tr); hi=np.maximum(hi,V.max(0)+tr); hasuv=bool(MM[mt][4].get('tex') or MM[mt][4].get('emtex'))
            f=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1); K=np.concatenate([np.round(V,5),np.round(N,2)]+([np.round(U,4)] if hasuv else []),1); _,ix,inv=np.unique(K,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1)
            P=f(V[ix]).astype('<f4'); Q=np.round(f(N[ix])*127).astype('i1'); Q=np.concatenate([Q,np.zeros((len(Q),1),'i1')],1); at={}
            acc.append(dict(bufferView=view(P.tobytes(),34962),componentType=5126,count=len(P),type='VEC3',min=P.min(0).tolist(),max=P.max(0).tolist())); at['POSITION']=len(acc)-1
            N4=f(N[ix]).astype('<f4'); N4/=np.linalg.norm(N4,axis=1,keepdims=True); acc.append(dict(bufferView=view(N4.tobytes(),34962),componentType=5126,count=len(P),type='VEC3')); at['NORMAL']=len(acc)-1
            if hasuv: acc.append(dict(bufferView=view(U[ix].astype('<f4').tobytes(),34962),componentType=5126,count=len(P),type='VEC2')); at['TEXCOORD_0']=len(acc)-1
            tri=inv.reshape(-1,3); tri=tri[(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,0]!=tri[:,2])]; tot+=len(tri); ty=('<u2',5123) if len(P)<65536 else ('<u4',5125)
            acc.append(dict(bufferView=view(tri.astype(ty[0]).tobytes(),34963),componentType=ty[1],count=tri.size,type='SCALAR')); pr.append(dict(attributes=at,indices=len(acc)-1,material=mat(mt)))
        js['meshes'].append(dict(name=name,primitives=pr)); nd=dict(name=name,mesh=len(js['meshes'])-1); t=[float(tr[0]),float(tr[2]),-float(tr[1])]
        if any(t): nd['translation']=t
        js['nodes'].append(nd)
    while len(bin_)%4: bin_.append(0)
    js['buffers']=[dict(byteLength=len(bin_))]; j=json.dumps(js,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    with open(path,'wb') as fh: fh.write(struct.pack('<III',0x46546C67,2,20+len(j)+8+len(bin_))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(bin_),0x004E4942)+bytes(bin_))
    s=hi-lo; return dict(size_m=dict(length_x=round(float(s[0]),3),height_y=round(float(s[2]),3),width_z=round(float(s[1]),3)),triangles=int(tot),materials=list(mi))
