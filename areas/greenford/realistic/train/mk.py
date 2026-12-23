"""small mesh kit in glTF axes (Y up). Every primitive carries its own normals; winding is fixed from them at the end."""
import numpy as np, math
from scipy.interpolate import CubicSpline
V=lambda *a:np.array(a,float)
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
class Mesh:
    def __init__(s): s.p=[];s.n=[];s.uv=[];s.c=[];s.t=[];s.m=[];s.z=[];s.k=0
    def add(s,p,n,t,mat,uv=None,col=(1,1,1),zone='in'):
        p=np.asarray(p,float).reshape(-1,3); n=nz(np.broadcast_to(np.asarray(n,float),p.shape)); t=np.asarray(t,int).reshape(-1,3)
        if uv is None: uv=np.zeros((len(p),2))
        g=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]); ar=np.linalg.norm(g,axis=1); f=(g*n[t].sum(1)).sum(1)<0; t=t.copy(); t[f]=t[f][:,::-1]; t=t[ar>1e-9]
        s.p.append(p);s.n.append(n);s.uv.append(np.asarray(uv,float).reshape(-1,2));s.c.append(np.broadcast_to(np.asarray(col,float),p.shape).copy());s.t.append(t+s.k);s.m+=[mat]*len(t);s.z+=[zone]*len(p);s.k+=len(p)
    def done(s): s.P=np.concatenate(s.p);s.N=np.concatenate(s.n);s.UV=np.concatenate(s.uv);s.C=np.concatenate(s.c);s.T=np.concatenate(s.t);s.M=np.array(s.m);s.Z=np.array(s.z);return s
    # ---- plain solids
    def box(s,c,size,mat,b=.006,R=None,uvs=None,hide=(),**k):
        """bevelled box: 24 corner vertices with flat face normals, chamfers interpolate between them. hide: faces like '-y'"""
        h=np.array(size)/2; b=min(b,h.min()*.9); P=[];N=[];U=[];T=[];idx={}
        for a in range(3):
            for sg in(-1,1):
                if ('-' if sg<0 else '+')+'xyz'[a] in hide: continue
                o=[i for i in range(3) if i!=a]
                for i,j in((-1,-1),(1,-1),(1,1),(-1,1)):
                    q=np.zeros(3); q[a]=sg*h[a]; q[o[0]]=i*(h[o[0]]-b); q[o[1]]=j*(h[o[1]]-b); n=np.zeros(3); n[a]=sg
                    sc=[0,0,0]; sc[a]=sg; sc[o[0]]=i; sc[o[1]]=j; idx[(a,tuple(sc))]=len(P); P.append(q);N.append(n);U.append((q[o[0]],q[o[1]]))
                l=len(P); T+=[(l-4,l-3,l-2),(l-4,l-2,l-1)]
        if b>.0011:
            for a in range(3):
                o=[i for i in range(3) if i!=a]
                for i in(-1,1):
                    for j in(-1,1):
                        def key(e): sc=[0,0,0]; sc[a]=e; sc[o[0]]=i; sc[o[1]]=j; return tuple(sc)
                        q=[idx.get((o[0],key(-1))),idx.get((o[0],key(1))),idx.get((o[1],key(1))),idx.get((o[1],key(-1)))]
                        if None not in q: T+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]
            for i in(-1,1):
                for j in(-1,1):
                    for l in(-1,1):
                        q=[idx.get((a,(i,j,l))) for a in range(3)]
                        if None not in q: T.append(tuple(q))
        P=np.array(P);N=np.array(N)
        if R is not None: P=P@R.T;N=N@R.T
        s.add(P+np.array(c),N,T,mat,np.array(U)*(uvs or 1),**k)
    def grid(s,P,mat,ref,uv=None,N=None,**k):
        """P[m,n,3]; ref = direction (3,) or same-shape vectors the normals should agree with"""
        P=np.asarray(P,float); m,n=P.shape[:2]
        if N is None:
            a=np.gradient(P,axis=0) if m>1 else 0; b=np.gradient(P,axis=1); N=nz(np.cross(a,b))
        N=np.where(((N*np.broadcast_to(ref,P.shape)).sum(-1,keepdims=True))<0,-N,N); i=np.arange(m*n).reshape(m,n); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
        s.add(P,N.reshape(-1,3),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]),mat,uv,**k)
    def quad(s,o,a,b,mat,uvr=(0,0,1,1),nu=1,nv=1,**k):
        """o = corner, a = along u, b = along v (image top is v=0 -> b points up from the bottom)"""
        o,a,b=map(lambda q:np.array(q,float),(o,a,b)); u=np.linspace(0,1,nu+1);v=np.linspace(0,1,nv+1); P=o+u[None,:,None]*a+v[:,None,None]*b
        UV=np.stack([np.broadcast_to(uvr[0]+(uvr[2]-uvr[0])*u[None],(nv+1,nu+1)),np.broadcast_to(uvr[3]+(uvr[1]-uvr[3])*v[:,None],(nv+1,nu+1))],-1); n=np.cross(a,b); s.grid(P,mat,n,UV,N=np.broadcast_to(nz(n),P.shape).copy(),**k)
    def tube(s,path,r,mat,seg=8,caps=True,**k):
        p=np.array(path,float); d=nz(np.gradient(p,axis=0)); r=np.broadcast_to(r,(len(p),))
        u=np.cross(d[0],(0,1,0) if abs(d[0][1])<.9 else (1,0,0)); u=nz(u); th=np.arange(seg+1)*2*np.pi/seg; P=[];N=[]
        for i in range(len(p)):
            u=nz(u-d[i]*np.dot(u,d[i])); w=np.cross(d[i],u); n=np.cos(th)[:,None]*u+np.sin(th)[:,None]*w; N.append(n);P.append(p[i]+n*r[i])
        P,N=np.array(P),np.array(N); s.grid(P,mat,N,N=N,**k)
        if caps:
            for e,q in((0,-1),(-1,1)): s.add(P[e][:-1],d[e]*q,[(0,i,i+1) for i in range(1,seg-1)],mat,**k)
    def lathe(s,c,ax,prof,mat,seg=16,**k):
        """prof: (r,t) along the axis; hard edges between segments"""
        ax=nz(np.array(ax,float)); u=nz(np.cross(ax,(0,1,0) if abs(ax[1])<.9 else (1,0,0))); w=np.cross(ax,u); th=np.arange(seg+1)*2*np.pi/seg; rd=np.cos(th)[:,None]*u+np.sin(th)[:,None]*w
        for (r0,t0),(r1,t1) in zip(prof[:-1],prof[1:]):
            n=rd*(t1-t0)-ax*(r1-r0); P=np.array([np.array(c)+rd*r0+ax*t0,np.array(c)+rd*r1+ax*t1]); s.grid(P,mat,np.array([n,n]),N=nz(np.array([n,n])),**k)
    # ---- surfaces with holes
    def sheet(s,surf,lev,L,R,holes,d,mat,sub=(),flip=1,uv=None,mats=None,**k):
        """flat sheet in (u,v) of surf at offset d, between L(v) and R(v), minus rounded-rect holes. mats: f(v)->material by strip"""
        lev=sorted(set(np.round(list(lev)+[v for h in holes for v in hlev(h) if lev[0]-1e-9<v<max(lev)+1e-9],6))); ev=[]
        for v in lev:
            pts=set()
            for h in holes:
                if h[2]-1e-6<=v<=h[3]+1e-6: i=inset(h,v); pts|={round(h[0]+i,6),round(h[1]-i,6)}
            a,b=L(v),R(v); pts|={round(x,6) for x in sub if a+1e-3<x<b-1e-3}; ev.append((a,b,sorted(pts)))
        U=[];T={}
        def pt(u,v): U.append((u,v)); return len(U)-1
        for q,(v0,v1) in enumerate(zip(lev[:-1],lev[1:])):
            act=sorted([h for h in holes if h[2]<=v0+1e-6 and h[3]>=v1-1e-6]); ch=[]
            for v,(a,b,pts) in((v0,ev[q]),(v1,ev[q+1])):
                e=[a]
                for h in act: i=inset(h,v); e+=[h[0]+i,h[1]-i]
                ch.append((v,e+[b],pts))
            tl=T.setdefault(mats((v0+v1)/2) if mats else mat,[])
            for j in range(0,len(act)*2+2,2):
                row=[]
                for v,e,pts in ch: a,b=e[j],e[j+1]; row.append([pt(u,v) for u in [a]+[x for x in pts if a+1e-4<x<b-1e-4]+[b]])
                A,B=row; i=l=0
                while i<len(A)-1 or l<len(B)-1:
                    if l==len(B)-1 or (i<len(A)-1 and U[A[i+1]][0]<=U[B[l+1]][0]): tl.append((A[i],A[i+1],B[l])); i+=1
                    else: tl.append((A[i],B[l+1],B[l])); l+=1
        U=np.array(U); P,N=surf.at(U[:,0],U[:,1],d); uu=uv(U[:,0],U[:,1]) if uv else surf.uv(U[:,0],U[:,1])
        for m,t in T.items():
            t=np.array(t); w,inv=np.unique(t,return_inverse=True); s.add(P[w],N[w]*flip,inv.reshape(-1,3),m,uu[w],**k)
    def loft(s,surf,h,seq,mat,lev=(),mats=None,**k):
        """sweep (offset,d) pairs around the outline of rounded rect h. walk from outside the hole to the inside -> normals face out"""
        B=outline(h,lev); n=len(B); I=np.append(np.arange(n),0)
        for j,((o0,d0),(o1,d1)) in enumerate(zip(seq[:-1],seq[1:])):
            u0,v0=(B[:,:2]+B[:,2:]*o0).T;u1,v1=(B[:,:2]+B[:,2:]*o1).T; P0,N0=surf.at(u0,v0,d0);P1,N1=surf.at(u1,v1,d1); Tu,Tv=surf.tan(B[:,0],B[:,1]); D=Tu*B[:,2:3]+Tv*B[:,3:4]
            a,b=d1-d0,-(o1-o0); q=nz(D*a+N0*b); s.grid(np.array([P0[I],P1[I]]),mats[j] if mats else mat,np.array([q[I],q[I]]),np.array([surf.uv(u0,v0)[I],surf.uv(u1,v1)[I]]),N=np.array([q[I],q[I]]),**k)
    def plate(s,surf,h,d0,d1,mat,b=.004,holes=(),lev=(),uv=None,edge=None,sg=1,**k):
        """raised plate on surf from d0 to d1 (sg=-1: on the inner side, d0>d1)"""
        s.loft(surf,h,[(0,d0),(0,d1-b*sg),(-b,d1)] if sg>0 else [(-b,d1),(0,d1-b*sg),(0,d0)],edge or mat,lev=lev,**k)
        g=(h[0]+b,h[1]-b,h[2]+b,h[3]-b)+tuple(max(r-b,0) for r in rr(h)); lv=[g[2]]+hlev(g)+[v for v in lev if g[2]<v<g[3]]+[g[3]]
        s.sheet(surf,lv,lambda v:g[0]+inset(g,v),lambda v:g[1]-inset(g,v),holes,d1,mat,uv=uv,flip=sg,**k)
KR=lambda r:1 if r<.016 else 2 if r<.045 else 3 if r<.095 else 4
rr=lambda h:tuple(0 if r<.0105 else r for r in((h[4],h[5]) if len(h)>5 else (h[4],h[4])))
def hlev(h):
    r0,r1=rr(h); a=lambda K:[i*math.pi/2/K for i in range(K+1)]; return [h[2]+r0-r0*math.cos(t) for t in a(KR(r0))]+[h[3]-r1+r1*math.cos(t) for t in a(KR(r1))]
def inset(h,v):
    r0,r1=rr(h); a,b=v-h[2],h[3]-v
    if r0>0 and a<r0: return r0-math.sqrt(max(0,r0*r0-(r0-max(a,0))**2))
    if r1>0 and b<r1: return r1-math.sqrt(max(0,r1*r1-(r1-max(b,0))**2))
    return 0
def outline(h,lev=()):
    x0,x1,y0,y1=h[:4]; r0,r1=rr(h); o=[]; mid=sorted(v for v in lev if y0+r0+1e-4<v<y1-r1-1e-4); K0,K1=KR(r0),KR(r1); a0=[i*math.pi/2/K0 for i in range(K0+1)]; a1=[i*math.pi/2/K1 for i in range(K1+1)]
    def arc(cx,cy,r,ths,m):
        if r<=0: o.append((cx,cy)+m); return
        for t in ths: o.append((cx+r*math.cos(t),cy+r*math.sin(t),math.cos(t),math.sin(t)))
    p=math.pi/2
    arc(x1-r0,y0+r0,r0,[-p+t for t in a0],(1,-1)); o+=[(x1,v,1,0) for v in mid]; arc(x1-r1,y1-r1,r1,a1,(1,1)); arc(x0+r1,y1-r1,r1,[p+t for t in a1],(-1,1)); o+=[(x0,v,-1,0) for v in mid[::-1]]; arc(x0+r0,y0+r0,r0,[2*p+t for t in a0],(-1,-1)); return np.array(o)
# ---- the body section
PR=[(1.218,.46),(1.243,.62),(1.262,.78),(1.283,1.1),(1.288,1.4),(1.276,1.72),(1.244,2.0),(1.188,2.2),(1.105,2.375),(1.0,2.515),(.87,2.63),(.71,2.72),(.53,2.788),(.34,2.838),(.17,2.866),(0,2.875),(-.17,2.866)]
_z,_y=np.array(PR).T; _s=np.r_[0,np.cumsum(np.hypot(np.diff(_z),np.diff(_y)))]; _cz,_cy=CubicSpline(_s,_z),CubicSpline(_s,_y); SMAX=_s[-2]
_ss=np.linspace(0,SMAX,4000); S=lambda y:float(np.interp(y,_cy(_ss),_ss)); SZ=lambda z:float(np.interp(-z,-_cz(_ss)[900:],_ss[900:]))
_ang=np.unwrap(np.arctan2(_cy(_ss,1),_cz(_ss,1)))
def levels(step=11,must=(),sag=.0022):
    """shared section levels: keep `must`, then split gaps until the chord error and the angle are small"""
    an=lambda v:float(np.interp(v,_ss,_ang)); o=[0.]
    for v in sorted(set(np.round(list(must)+[SMAX],6))):
        a=o[-1]; 
        if v-a<1e-5: continue
        t=abs(an(v)-an(a)); n=1
        while t/n>math.radians(step) or (v-a)/n*t/n/8>sag: n+=1
        o+=[float(a+(v-a)*k/n) for k in range(1,n)]+[float(v)]
    return o
class Side:
    """body side: u = x, v = s (arc length up the section), d = outwards"""
    def __init__(s,sg,x0=0): s.sg=sg;s.x0=x0
    def at(s,u,v,d):
        u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); tz,ty=_cz(v,1),_cy(v,1); l=np.hypot(tz,ty); n=np.stack([0*u,-tz/l,s.sg*ty/l],-1); top=v>=SMAX-1e-5; n[top]=(0,1,0); t=np.asarray(d); return np.stack([u,_cy(v),np.where(top,0,s.sg*_cz(v))],-1)+n*(t[...,None] if t.ndim else t),n
    def tan(s,u,v): tz,ty=_cz(v,1),_cy(v,1); l=np.hypot(tz,ty); return np.stack([0*u+1,0*u,0*u],-1),np.stack([0*u,ty/l,s.sg*tz/l],-1)
    def uv(s,u,v): return np.stack([(np.asarray(u)+s.x0)/8+.13*s.sg,1-np.asarray(v)/SMAX],-1)
class Cap:
    """an end wall: u = z, v = y; x = f(z,y); dr = outward x direction"""
    def __init__(s,f,dr): s.f=f;s.dr=dr
    def at(s,u,v,d):
        u,v=np.asarray(u,float),np.asarray(v,float); e=1e-3; fz=(s.f(u+e,v)-s.f(u-e,v))/2/e; fy=(s.f(u,v+e)-s.f(u,v-e))/2/e; n=nz(np.stack([0*u+1,-fy,-fz],-1))*s.dr; return np.stack([s.f(u,v)+0*u,v,u],-1)+n*d,n
    def tan(s,u,v): e=1e-3; return nz(np.stack([(s.f(u+e,v)-s.f(u-e,v))/2/e,0*u,0*u+1],-1)),nz(np.stack([(s.f(u,v+e)-s.f(u,v-e))/2/e,0*u+1,0*u],-1))
    def uv(s,u,v): v=np.asarray(v); return np.stack([np.asarray(u)/8+.4,1-np.interp(v,_cy(_ss),_ss)/SMAX],-1)
