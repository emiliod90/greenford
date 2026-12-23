# Greenford Station street, built in Blender. X = east along the viaduct, Y = north up Oldfield Lane, Z = up. Metres.
import bpy, json, math, sys, os
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
HERE='/home/claude/gw/'; reg=json.load(open(HERE+'reg.json'))
TILE=dict(redbrick=1.8,brownbrick=1.8,bluebrick=1.8,whitebrick=1.8,buffstone=2.6,slabs=1.8,blockpave=2.0,creamtile=1.2,rooftile=2.6,asphalt=3.2,platfloor=3.2,floortile=1.2,ballast=2.4,corrug=1.8,concrete=3.0,grass=4.0)
COL=dict(white=(.80,.79,.75),navy=(.035,.05,.22),black=(.02,.02,.022),dark=(.07,.075,.085),teal=(.18,.42,.42),steel=(.42,.43,.44),yellow=(.80,.58,.10),line=(.72,.71,.68),yline=(.72,.55,.16),kerb=(.45,.44,.42),
  shutter=(.36,.37,.38),frameblue=(.05,.09,.17),red=(.52,.03,.03),awnred=(.50,.05,.05),awngreen=(.06,.26,.16),postbox=(.55,.02,.02),wood=(.24,.13,.07),door=(.05,.16,.13),pvc=(.86,.86,.85),binblue=(.03,.12,.42),
  carblue=(.02,.09,.36),carsilver=(.50,.52,.54),cargrey=(.10,.11,.13),carred=(.36,.02,.025),carwhite=(.80,.80,.80),carblack=(.015,.016,.02),tyre=(.02,.02,.02),rim=(.48,.49,.50),lampw=(.85,.85,.82),lampr=(.45,.01,.01),lampa=(.8,.3,.02),bark=(.16,.12,.09),
  glassblock=(.72,.78,.70),glassdark=(.02,.025,.03),whitetile=(.76,.76,.74),tactile=(.50,.43,.38),darkgreen=(.02,.085,.05),rust=(.16,.085,.05),skin1=(.52,.33,.23),skin2=(.22,.12,.075),skin3=(.62,.42,.31),cloth1=(.05,.07,.13),cloth2=(.30,.31,.33),cloth3=(.40,.08,.08),cloth4=(.62,.60,.55),cloth5=(.07,.20,.14),cloth6=(.55,.38,.10),denim=(.07,.11,.20),chino=(.33,.27,.19),hair1=(.025,.018,.014),hair2=(.12,.07,.035),paper=(.70,.68,.62),shopwall=(.55,.52,.46),counter=(.30,.18,.10),bagblue=(.05,.14,.40),btgreen=(.05,.13,.08),trainwhite=(.78,.79,.80),trainblue=(.03,.07,.30),glow=(1,.93,.78),roofgrey=(.30,.30,.31),render=(.70,.66,.58))
class B:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.uv=[];s.sm=[]
    def poly(s,pts,mat,uv=None,smooth=False):
        P=[Vector(p) for p in pts]; i=len(s.v); s.v+=[tuple(p) for p in P]; s.f.append(tuple(range(i,i+len(P)))); s.m.append(mat); s.sm.append(smooth)
        if uv is None:
            n=Vector((0,0,0))
            for a in range(len(P)): n+= (P[a]-P[0]).cross(P[(a+1)%len(P)]-P[0])
            n=n.normalized() if n.length>1e-9 else Vector((0,0,1)); k=1/TILE.get(mat,2.0)
            if abs(n.z)>.97: uv=[(p.x*k,p.y*k) for p in P]
            else:
                t=Vector((0,0,1)).cross(n).normalized(); w=n.cross(t); uv=[(p.dot(t)*k,p.dot(w)*k) for p in P]
        s.uv.append(uv)
    def atlas(s,pts,mat,r,**k): s.poly(pts,mat,[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])],**k)
    def box(s,c,size,mat,rot=0,skip='',top=None):
        x,y,z=c; a,b,h=size[0]/2,size[1]/2,size[2]; ca,sa=math.cos(rot),math.sin(rot)
        p=lambda u,v,w:(x+u*ca-v*sa,y+u*sa+v*ca,z+w)
        F=dict(s=[p(-a,-b,0),p(a,-b,0),p(a,-b,h),p(-a,-b,h)],e=[p(a,-b,0),p(a,b,0),p(a,b,h),p(a,-b,h)],n=[p(a,b,0),p(-a,b,0),p(-a,b,h),p(a,b,h)],w=[p(-a,b,0),p(-a,-b,0),p(-a,-b,h),p(-a,b,h)],t=[p(-a,-b,h),p(a,-b,h),p(a,b,h),p(-a,b,h)],b=[p(-a,b,0),p(a,b,0),p(a,-b,0),p(-a,-b,0)])
        for k,q in F.items():
            if k not in skip: s.poly(q,top if (k=='t' and top) else mat)
    def cap(s,pts2,z,mat,up=True):
        T=tessellate_polygon([[Vector((p[0],p[1],0)) for p in pts2]])
        for t in T:
            q=[(pts2[i][0],pts2[i][1],z) for i in t]; a=(Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])).z
            if (a>0)!=up: q=q[::-1]
            s.poly(q,mat)
    def wall(s,path,z0,z1,mat,flip=False,smooth=False):
        k=1/TILE.get(mat,2.0); u=0
        for a,b in zip(path[:-1],path[1:]):
            l=math.dist(a,b); A=[(a[0],a[1],z0),(b[0],b[1],z0),(b[0],b[1],z1),(a[0],a[1],z1)]; U=[(u*k,z0*k),((u+l)*k,z0*k),((u+l)*k,z1*k),(u*k,z1*k)]
            if flip: A=A[::-1];U=U[::-1]
            s.poly(A,mat,U,smooth); u+=l
    def prism(s,pts,z0,z1,mat,top=None,bottom=None):
        ar=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]));
        if ar<0: pts=pts[::-1]
        s.wall(pts+pts[:1],z0,z1,mat); s.cap(pts,z1,top or mat)
        if bottom: s.cap(pts,z0,bottom,False)
    def cyl(s,c,r,h,mat,n=12,r2=None,caps=True,axis='z',smooth=True):
        r2=r if r2 is None else r2; x,y,z=c
        def P(a,rad,t):
            u,v=rad*math.cos(a),rad*math.sin(a); return (x+u,y+v,z+t) if axis=='z' else (x+u,y+t,z+v) if axis=='y' else (x+t,y+u,z+v)
        for i in range(n):
            a,b=2*math.pi*i/n,2*math.pi*(i+1)/n; q=[P(a,r,0),P(b,r,0),P(b,r2,h),P(a,r2,h)]
            if axis=='y': q=q[::-1]
            s.poly(q,mat,smooth=smooth)
        if caps:
            T=[P(2*math.pi*i/n,r2,h) for i in range(n)]; Q=[P(2*math.pi*i/n,r,0) for i in range(n)][::-1]
            if axis=='y': T,Q=T[::-1],Q[::-1]
            s.poly(T,mat); s.poly(Q,mat)
    def tube(s,pts,r,mat,n=8):
        P=[Vector(p) for p in pts]; R=[]
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); a=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((1,0,0))).normalized(); b=d.cross(a)
            R.append([tuple(p+(a*math.cos(2*math.pi*j/n)+b*math.sin(2*math.pi*j/n))*r) for j in range(n)])
        for A,C in zip(R[:-1],R[1:]):
            for j in range(n): s.poly([A[j],C[j],C[(j+1)%n],A[(j+1)%n]][::-1],mat,smooth=True)
    def obj(s,name):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); ms=sorted(set(s.m))
        for m in ms: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        ix={m:i for i,m in enumerate(ms)}; me.polygons.foreach_set('material_index',[ix[m] for m in s.m]); me.polygons.foreach_set('use_smooth',s.sm)
        l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array([c for f in s.uv for c in f],'f4').ravel());
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
S=B(); P=B(); COLL=[]   # S: static, light baked. P: props.
def coll(pts): COLL.append([[round(a,2) for a in p] for p in pts])
def rect(x0,x1,y0,y1): coll([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def lerp(a,b,t): return a+(b-a)*t
class Face:
    """a wall frame: u along from A to B, w up, d outward (right-hand side of A->B)"""
    def __init__(s,A,B): s.A=A; s.L=math.dist(A,B); s.t=((B[0]-A[0])/s.L,(B[1]-A[1])/s.L); s.n=(s.t[1],-s.t[0]); s.rot=math.atan2(s.t[1],s.t[0])
    def p(s,u,w,d=0): return (s.A[0]+s.t[0]*u+s.n[0]*d,s.A[1]+s.t[1]*u+s.n[1]*d,w)
    def q(s,u0,u1,w0,w1,d=0): return [s.p(u0,w0,d),s.p(u1,w0,d),s.p(u1,w1,d),s.p(u0,w1,d)]
    def box(s,b,u0,u1,w0,w1,d0,d1,mat,**k):
        c=s.p((u0+u1)/2,w0,(d0+d1)/2); b.box(c,(u1-u0,abs(d1-d0),w1-w0),mat,rot=s.rot,**k)
    def wall(s,b,w0,w1,mat,holes=(),rev=.18,revmat=None,u0=0,u1=None):
        u1=s.L if u1 is None else u1; us=sorted({u0,u1,*[h[0] for h in holes],*[h[1] for h in holes]}); ws=sorted({w0,w1,*[h[2] for h in holes],*[h[3] for h in holes]})
        for a,c in zip(us[:-1],us[1:]):
            run=None
            for e,g in zip(ws[:-1],ws[1:]):
                if any(h[0]<=a+1e-6 and h[1]>=c-1e-6 and h[2]<=e+1e-6 and h[3]>=g-1e-6 for h in holes):
                    if run: s._w(b,a,c,run,mat); run=None
                else: run=(run[0],g) if run else (e,g)
            if run: s._w(b,a,c,run,mat)
        for h in holes:
            r=revmat or mat; a,c,e,g=h[:4]
            b.poly([s.p(a,e,-rev),s.p(a,e),s.p(a,g),s.p(a,g,-rev)][::1],r); b.poly([s.p(c,e),s.p(c,e,-rev),s.p(c,g,-rev),s.p(c,g)],r)
            b.poly([s.p(a,g),s.p(c,g),s.p(c,g,-rev),s.p(a,g,-rev)],r); b.poly([s.p(a,e,-rev),s.p(c,e,-rev),s.p(c,e),s.p(a,e)],r)
    def _w(s,b,a,c,run,mat):
        k=1/TILE.get(mat,2.0); e,g=run; b.poly(s.q(a,c,e,g),mat,[(a*k,e*k),(c*k,e*k),(c*k,g*k),(a*k,g*k)])
    def window(s,b,u0,u1,w0,w1,d=-.12,mat='pvc',cols=2,rows=1,fr=.06,interior=None,top=0,glass='glassd',bar=.045):
        s.box(b,u0,u1,w0,w0+fr,d-.05,d+.02,mat); s.box(b,u0,u1,w1-fr,w1,d-.05,d+.02,mat); s.box(b,u0,u0+fr,w0+fr,w1-fr,d-.05,d+.02,mat); s.box(b,u1-fr,u1,w0+fr,w1-fr,d-.05,d+.02,mat)
        for i in range(1,cols): x=lerp(u0,u1,i/cols); s.box(b,x-bar/2,x+bar/2,w0+fr,w1-fr,d-.04,d+.01,mat)
        for i in range(1,rows): z=lerp(w0,w1,i/rows); s.box(b,u0+fr,u1-fr,z-bar/2,z+bar/2,d-.04,d+.005,mat)
        if top: z=w1-top; s.box(b,u0+fr,u1-fr,z-bar/2,z+bar/2,d-.04,d+.012,mat)
        P.poly(s.q(u0+fr*.5,u1-fr*.5,w0+fr*.5,w1-fr*.5,d-.02),glass)
        if interior is not None: P.atlas(s.q(u0,u1,w0,w1,d-.5),'interior',reg['i'][str(interior%16)])
    def sign(s,b,u0,u1,w0,w1,d,name): b.atlas(s.q(u0,u1,w0,w1,d),'signs',reg['s'][name])

# ---------- ground ----------
CP=[(-230,-36),(-130,-17.5),(-95.7,-7.8),(-74.9,-4.2),(-64.8,-2.6),(-55,-1.6),(-34.4,.5),(-26.6,.9),(-15,.9),(26,-.7),(55,-1.5),(69,-1.6),(82,-5),(103,-11.2),(130,-23.4),(188,-48.8)]
def cx(y): return float(np.interp(y,[a for a,_ in CP],[b for _,b in CP]))
def xe(y): return cx(y)+4.7
def xw(y): return cx(y)-4.7-float(np.interp(y,[-90,-84,-42,-37],[0,2.6,2.6,0]))
K=.125
ys=list(range(-230,-12,3))+list(range(-13,27,2))+list(range(27,190,4))
def strip(fa,fb,ys,z,mat,b=S):
    for a,c in zip(ys[:-1],ys[1:]): b.poly([(fa(a),a,z),(fb(a),a,z),(fb(c),c,z),(fa(c),c,z)],mat)
strip(xw,xe,ys,0,'asphalt')
def kerb(f,ys,side,z=K):
    w=.15*side
    for a,c in zip(ys[:-1],ys[1:]):
        A,C=f(a),f(c); q=[(A,a,0),(C,c,0),(C,c,z),(A,a,z)]; S.poly(q if side<0 else q[::-1],'kerb'); t=[(A,a,z),(A+w,a,z),(C+w,c,z),(C,c,z)]; S.poly(t if side>0 else t[::-1],'kerb')
ysE=[y for y in ys if not(-79<y<-69)]
def seg(ys,lo,hi): return sorted({lo,hi,*[y for y in ys if lo<y<hi]})
YE1,YE2=seg(ys,-69,189),seg(ys,-230,-79)
YW1,YW2,YW3=seg(ys,-230,-100),seg(ys,-91,-36),seg(ys,-13,50)
for Yk in (YE1,YE2): kerb(xe,Yk,1)
for Yk in (YW1,YW2,YW3): kerb(xw,Yk,-1)
eastwall=lambda y: float(np.interp(y,[-230,-70,-66,-57,-13,-11,-10.9,24,24.1,30,190],[cx(-230)+12,8,10.3,12,13,13,7.9,7.9,9,8,cx(189)+9]))
def pave(f,g,Y,mat='slabs'): strip(f,g,Y,K,mat)
pave(lambda y:xe(y)+.15,lambda y:xe(y)+(3.2 if y<-79 or y>25 else 0) if (y<-79 or y>25) else eastwall(y)+.2,[y for y in seg(ys,-69,25)])
pave(lambda y:xe(y)+.15,lambda y:xe(y)+3.2,YE2); pave(lambda y:xe(y)+.15,lambda y:xe(y)+3.2,seg(ys,25,189))
pave(lambda y:xw(y)-3.2,lambda y:xw(y)-.15,YW1)
def westwall(y): return float(np.interp(y,[-91,-87,-54,-37,-36],[-19,-18.3,-14.6,-12.7,-12.6]))-.2
pave(westwall,lambda y:xw(y)-.15,YW2); pave(lambda y:-6.1 if y<24.2 else xw(y)-3.2,lambda y:xw(y)-.15,YW3)
# side roads
strip(xe,lambda y:70,[-79,-76,-73,-70,-69],0,'asphalt'); S.wall([(xe(-69),-69),(26,-69)],0,K,'kerb'); S.wall([(26,-79),(xe(-79),-79)],0,K,'kerb',flip=True); S.poly([(xe(-79)+3.2,-83,K),(26,-83,K),(26,-79,K),(xe(-79)+3.2,-79,K)],'slabs')
S.poly([(-60,-100,0),(xw(-95)+.0,-100,0),(xw(-91),-91,0),(-60,-91,0)],'asphalt'); S.poly([(-70,50,0),(xw(50),50,0),(xw(60),60,0),(-70,60,0)],'asphalt')
# big ground
gz=-.03
for x0,x1,y0,y1,m in [(-160,-14,-36,-10,'asphalt'),(13,160,-69,-10,'asphalt')]: S.poly([(x0,y0,gz),(x1,y0,gz),(x1,y1,gz),(x0,y1,gz)],m)
S.poly([(-400,-400,gz-.05),(400,-400,gz-.05),(400,400,gz-.05),(-400,400,gz-.05)],'grass')
S.poly([(-60,24,.05),(-6,24,.05),(-6,50,.05),(-60,50,.05)],'grass'); S.poly([(7.5,24,.05),(70,24,.05),(70,66,.05),(5,66,.05)],'grass')
# station forecourt: red block paving lay-by, slab pavement under the canopy, island
CAN=[(-14.3,-32.6),(-12.6,-32.1),(-11.75,-31.1),(-11.6,-29.8),(-12.0,-28.0),(-12.45,-26.2),(-12.55,-24.2),(-12.3,-22.0),(-11.8,-20.2),(-11.0,-18.5),(-10.0,-17.0),(-8.8,-15.4),(-7.6,-13.6),(-6.6,-11.9),(-6.15,-11.0)]
def smooth(p,n=2):
    for _ in range(n): p=[p[0]]+[q for a,b in zip(p[:-1],p[1:]) for q in ((.75*a[0]+.25*b[0],.75*a[1]+.25*b[1]),(.25*a[0]+.75*b[0],.25*a[1]+.75*b[1]))]+[p[-1]]
    return p
CAN=smooth(CAN); kline=[(x+.55,y) for x,y in CAN if y<-12.2]
fore=[(xw(-36),-36)]+[(xw(y),y) for y in (-32,-28,-24,-20,-16,-13)]+[(kline[-1][0],kline[-1][1])]+kline[::-1]+[(-13.6,-36)]
S.cap(fore,.012,'blockpave')
S.cap(kline+[(-6.1,-11.0),(-20,-11),(-20,-33),(-14,-33)],K,'slabs'); S.wall(kline[::-1],0,K,'kerb')
isl=smooth([(-4.35,-33.6),(-4.0,-29),(-4.05,-25.6),(-4.8,-24.6),(-6.0,-25.4),(-6.6,-28.5),(-6.5,-32.6),(-5.6,-34.0),(-4.35,-33.6)],2); S.prism(isl[:-1],0,K,'kerb',top='blockpave')
# road paint
def dash(f,y0,y1,l,g,w,mat='line',z=.012):
    y=y0
    while y<y1: e=min(y+l,y1); S.poly([(f(y)-w/2,y,z),(f(y)+w/2,y,z),(f(e)+w/2,e,z),(f(e)-w/2,e,z)],mat); y+=l+g
dash(cx,-228,-40,4,2,.12); dash(cx,-10,188,4,2,.12)
for o in(.22,.42): dash(lambda y:xe(y)-o,-68,-12,2.8,0,.075,'yline'); dash(lambda y:xe(y)-o,-228,-80,2.8,0,.075,'yline')
dash(lambda y:xw(y)+.05,-23.5,-14,.6,.35,.13);
for y in (-35.4,-39.2): dash(lambda q:q*0+0,0,0,1,1,1)
for i in range(16):  # signal crossing studs + stop lines
    x=lerp(xw(-37)+.3,xe(-37)-.3,i/15)
    for y in(-35.6,-38.6): S.poly([(x-.06,y-.06,.012),(x+.06,y-.06,.012),(x+.06,y+.06,.012),(x-.06,y+.06,.012)],'line')
S.poly([(cx(-40.5)-4.4,-40.7,.012),(cx(-40.5)-.1,-40.7,.012),(cx(-40.5)-.1,-40.4,.012),(cx(-40.5)-4.4,-40.4,.012)],'line')
S.poly([(cx(-33.6)+.1,-33.9,.012),(cx(-33.6)+4.4,-33.9,.012),(cx(-33.6)+4.4,-33.6,.012),(cx(-33.6)+.1,-33.6,.012)],'line')
dash(lambda y:cx(y)-4.75,-82,-44,2.2,.8,.1)
for y in range(-80,-43,6): S.poly([(xw(y)+.1,y-.05,.012),(cx(y)-4.75,y-.05,.012),(cx(y)-4.75,y+.05,.012),(xw(y)+.1,y+.05,.012)],'line')
for x,y,r in[(2.6,-30,.33),(-1.6,-47,.33),(3.4,-60,.3),(-2.0,-18,.33)]: S.box((x,y,.0),(r*2,r*1.6,.014),'dark',rot=.05)

# ---------- viaduct ----------
YS,YN=-11.0,24.0; ZT=11.1; ZC=8.95
ARC=dict(c=.9,h=6.8,s=4.1,r=3.75)
def arcz(x,a): t=(x-a['c'])/a['h']; return a['s']+a['r']*math.sqrt(max(0,1-t*t)) if abs(t)<=1 else None
def archwall(y,x0,x1,z0,z1,arches,mat,out=-1):
    """wall in plane y with arch openings; out=-1 faces south"""
    k=1/TILE.get(mat,2.0); xs={x0,x1}
    for a in arches:
        for i in range(33): xs.add(a['c']-a['h']*math.cos(math.pi*i/32))
    x=x0
    while x<x1: xs.add(x); x+=6
    xs=sorted(v for v in xs if x0<=v<=x1)
    for a,b in zip(xs[:-1],xs[1:]):
        m=(a+b)/2; za=zb=z0
        for q in arches:
            if abs(m-q['c'])<q['h']: za=arcz(min(max(a,q['c']-q['h']),q['c']+q['h']),q); zb=arcz(min(max(b,q['c']-q['h']),q['c']+q['h']),q)
        p=[(a,y,za),(b,y,zb),(b,y,z1),(a,y,z1)]; u=[(v[0]*k,v[2]*k) for v in p]
        if out>0: p=p[::-1];u=u[::-1]
        S.poly(p,mat,u)
def ring(y,a,th,mat,out=-1,proj=.07,n=48):
    """voussoirs"""
    k=1/TILE.get(mat,2.0); d=proj*out; L=0; pr=None
    for i in range(n+1):
        t=math.pi*i/n; c,s=-math.cos(t),math.sin(t); I=(a['c']+a['h']*c,a['s']+a['r']*s); O=(a['c']+(a['h']+th)*c,a['s']+(a['r']+th)*s)
        if pr:
            Ip,Op=pr; l=math.dist(Op,O); p=[(Ip[0],y+d,Ip[1]),(I[0],y+d,I[1]),(O[0],y+d,O[1]),(Op[0],y+d,Op[1])]; u=[(0,L*k),(0,(L+l)*k),(th*k,(L+l)*k),(th*k,L*k)]
            if out>0: p=p[::-1];u=u[::-1]
            S.poly(p,mat,u); q=[(Op[0],y+d,Op[1]),(O[0],y+d,O[1]),(O[0],y,O[1]),(Op[0],y,Op[1])]; S.poly(q if out<0 else q[::-1],mat); L+=l
        pr=(I,O)
SA=dict(c=15.6,h=3.1,s=3.9,r=2.9); BA=[dict(c=c,h=3.4,s=4.6,r=3.0) for c in(-21.5,-31,-50)]; EA=[dict(c=c,h=3.4,s=4.0,r=3.0) for c in(26,35.5,45)]
archwall(YS,-6.3,9.2,0,ZC,[ARC],'bluebrick'); archwall(YS+.35,9.2,130,0,ZC,[SA]+EA,'buffstone'); archwall(YS+.35,-130,-40.4,0,ZC,BA[2:],'buffstone'); archwall(YS+.35,-40.4,-34.8,3.0,ZC,[],'buffstone'); archwall(YS+.35,-34.8,-6.3,0,ZC,BA[:2],'buffstone')
archwall(YN,-130,130,0,ZC,[ARC],'bluebrick',1)
for a in[ARC]: ring(YS,a,.62,'bluebrick'); ring(YS,a,.12,'concrete',proj=.12); ring(YN,a,.62,'bluebrick',1)
for a in[SA]+BA+EA:
    ring(YS+.35,a,.5,'buffstone',proj=.1)
    S.poly([(a['c']-a['h']-.1,YS+2.2,0),(a['c']+a['h']+.1,YS+2.2,0),(a['c']+a['h']+.1,YS+2.2,9),(a['c']-a['h']-.1,YS+2.2,9)],'bluebrick')
    for i in range(16):
        t,u=math.pi*i/16,math.pi*(i+1)/16; A=(a['c']-a['h']*math.cos(t),a['s']+a['r']*math.sin(t)); C=(a['c']-a['h']*math.cos(u),a['s']+a['r']*math.sin(u)); S.poly([(A[0],YS+.35,A[1]),(A[0],YS+2.2,A[1]),(C[0],YS+2.2,C[1]),(C[0],YS+.35,C[1])],'bluebrick')
    for sx in(-1,1): x=a['c']+sx*a['h']; q=[(x,YS+.35,0),(x,YS+2.2,0),(x,YS+2.2,a['s']),(x,YS+.35,a['s'])]; S.poly(q if sx<0 else q[::-1],'bluebrick')
# opening jambs and tunnel vault
for sx in(-1,1):
    x=ARC['c']+sx*ARC['h']
    for a,b in zip(range(-11,24,5),range(-6,25,5)):
        q=[(x,a,0),(x,b,0),(x,b,ARC['s']),(x,a,ARC['s'])]; S.poly(q[::-1] if sx>0 else q,'bluebrick')
    S.box((x-sx*.06,6.5,ARC['s']-.12),(.22,35.1,.2),'concrete')
for i in range(32):
    t,u=math.pi*i/32,math.pi*(i+1)/32; A=(ARC['c']-ARC['h']*math.cos(t),ARC['s']+ARC['r']*math.sin(t)); C=(ARC['c']-ARC['h']*math.cos(u),ARC['s']+ARC['r']*math.sin(u))
    for a,b in zip(range(-11,24,5),range(-6,25,5)): S.poly([(A[0],a,A[1]),(A[0],b,A[1]),(C[0],b,C[1]),(C[0],a,C[1])],'concrete')
for y in range(-4,24,4): ring(y,dict(ARC,h=ARC['h']-.28,r=ARC['r']-.28),.29,'concrete',proj=.25); ring(y+.5,dict(ARC,h=ARC['h']-.28,r=ARC['r']-.28),.29,'concrete',1,proj=.0)
# piers beside the arch, string course, parapet
S.box((9.1,YS-.25,0),(1.7,.9,ZT-.6),'bluebrick'); S.box((9.1,YS-.27,ZT-.6),(1.95,1.1,.25),'concrete')
for y,o in((YS,-1),(YN,1)):
    yy=y+(.17 if o<0 else 0); S.box((0,yy+o*.02,ZC-.05),(260,.55,.28),'concrete')
    for x0 in range(-130,130,20): S.box((x0+10,yy-o*.12,ZC+.23),(20,.42,ZT-ZC-.45),'buffstone')
    S.box((0,yy-o*.12,ZT-.22),(260,.6,.2),'concrete')
for x in(-34,-58,28,52): S.box((x,YS+.1,ZC+.1),(1.3,.75,ZT-ZC+.12),'buffstone')
# platforms, canopy (teal), booking link
ZR=13.1
for y0,y1,m in((-7.9,-4.6,1),(-4.6,-1.2,-1),(-1.2,1.8,1),(1.8,5.2,-1)):
    za,zb=(ZR+.45,ZR-.05) if m>0 else(ZR-.05,ZR+.45)
    for x0 in range(-7,81,11):
        q=[(x0,y0,za),(x0+11,y0,za),(x0+11,y1,zb),(x0,y1,zb)]; S.poly(q,'roofgrey'); S.poly([(a,b,c_-.1) for a,b,c_ in q][::-1],'corrug')
S.box((37.1,-7.95,ZR+.12),(88,.1,.42),'teal'); S.box((37.1,5.25,ZR+.12),(88,.1,.42),'teal'); S.box((-6.85,-1.3,ZR-.1),(.1,12.6,.62),'teal')
for y in(YS+.35,): # cable rail on parapet
    S.tube([(x,y,ZT+.35) for x in(-130,130)],.025,'steel',6)
    for x in range(-128,130,4): S.cyl((x,y,ZT-.05),.025,.42,'steel',5)
# track
# ---------- station ----------
_l=open(HERE+'life.py').read(); exec(_l[_l.index('# real rooms'):_l.index('# mess and small')])
# tower and curved drum
tw=[(-12.7,-14.6),(-6.35,-14.6),(-6.35,-10.6),(-12.7,-10.6)]; S.prism(tw,3.72,11.75,'redbrick'); S.box((-9.52,-12.6,11.75),(6.6,4.25,.2),'concrete')
S.wall([(-6.35,-14.6),(-6.35,-10.6)],0,3.4,'redbrick'); S.wall([(-8.6,-14.6),(-6.35,-14.6)],0,3.4,'redbrick')
f=Face((-12.7,-14.6),(-6.35,-14.6)); f.box(S,2.0,3.9,7.9,10.85,.0,.12,'white'); f.sign(S,2.05,3.85,7.95,10.8,.13,'totem')
drum=[(-19,-20.4),(-13.6,-20.4)]+[(-13.6+4.6*math.sin(t),-15.8-4.6*math.cos(t)) for t in np.linspace(0,math.pi/2,18)[1:]]+[(-9.0,-14.6)]
S.wall(drum,3.72,6.0,'redbrick'); S.wall([(a,b) for a,b in drum],6.0,6.18,'concrete'); S.cap(drum+[(-19,-14.6)],6.18,'concrete')
# canopy
CB=[(-41.2,-18.9),(-38.3,-22.4),(-36,-24.1),(-31.8,-26.1),(-29,-29),(-28,-32.6)]
S.wall([(-28,-32.6),(-29,-29),(-31.8,-26.4),(-36,-24.4),(-38.8,-22.2),(-41.4,-19.2),(-42.6,-15),(-42.9,-10.7)][::-1],0,3.95,'redbrick')
S.wall([(-17,-32.6)]+CAN,3.36,3.72,'navy',smooth=False); S.wall([(x+.015,y) for x,y in CAN],3.70,3.75,'steel');
def along(path):
    d=[0]
    for a,b in zip(path[:-1],path[1:]): d.append(d[-1]+math.dist(a,b))
    return d
cd=along(CAN)
def pt(path,d,s): return (float(np.interp(s,d,[p[0] for p in path])),float(np.interp(s,d,[p[1] for p in path])))
for s0 in(4.6,15.2):  # curved fascia signs
    r=reg['s']['station']; n=14; w=3.35
    for i in range(n):
        a,b=pt(CAN,cd,s0+w*i/n),pt(CAN,cd,s0+w*(i+1)/n); u0,u1=lerp(r[0],r[2],i/n),lerp(r[0],r[2],(i+1)/n); o=lambda p:(p[0]+.03,p[1]-.004)
        a,b=o(a),o(b); S.poly([(a[0],a[1],3.38),(b[0],b[1],3.38),(b[0],b[1],3.71),(a[0],a[1],3.71)],'signs',[(u0,r[1]),(u1,r[1]),(u1,r[3]),(u0,r[3])])
for s in(1.6,4.5,8.1,12,15.1,18.7,21.5): a=pt(CAN,cd,s); S.box((a[0]+.02,a[1],3.36),(.06,.05,.36),'steel')
# front wall, south to north; faces east
nx=-14.6
A=Face((nx+.5,-32.4),(nx+.5,-27.6)); A.wall(S,K,3.36,'frameblue',[(.3,1.5,K,2.6),(1.7,4.6,.75,2.6)],.15); A.window(S,1.7,4.6,.75,2.6,mat='frameblue',cols=2,glass='glassshop'); A.window(S,.3,1.5,K,2.6,mat='frameblue',cols=1,glass='glassshop'); room(A,.05,4.75,'news',3,2.3,2.75)
A.box(S,.05,4.75,2.72,3.3,0,.12,'dark'); A.sign(S,.4,4.4,2.78,3.24,.13,'news')
C1=Face((nx,-24.0),(nx,-20.6)); C1.wall(S,K,3.36,'creamtile'); S.wall([(nx+.5,-27.6),(nx,-27.6)],K,3.36,'creamtile')
for u in(.75,2.0): C1.box(S,u,u+.72,.85,2.1,0,.12,'steel'); C1.sign(S,u+.04,u+.68,.9,2.05,.125,'atm')
for y in(-27.4,-24.0,-20.6): S.box((nx+.12,y,K),(.5,.42,3.24),'creamtile')
S.wall([(nx,-18),(nx,-18.6),(-13.2,-18.9)],K,3.36,'creamtile')
# curved shop front
cs=[(-13.4,-18.9)]+[(-12.9+3.55*math.sin(t),-15.4-3.5*math.cos(t)) for t in np.linspace(0,math.pi/2,13)]+[(-9.35,-14.6)]
S.wall(cs,K,.85,'creamtile',smooth=False); S.wall(cs,2.75,3.36,'white'); dc=along(cs)
for w in(.85,2.18,2.72):
    S.wall([(x+.02,y-.02) for x,y in cs],w,w+.07,'frameblue')
P.wall(cs,.9,2.75,'glassd');
ci=[(x*.93-.95,y*.93-1.05) for x,y in cs]; L=dc[-1]
for i in range(len(cs)-1):
    r=reg['i']['8']; a,b=cs[i],cs[i+1]; g=lambda p:(p[0]-.45,p[1]+.45); a2,b2=g(a),g(b); P.poly([(a2[0],a2[1],.85),(b2[0],b2[1],.85),(b2[0],b2[1],2.75),(a2[0],a2[1],2.75)],'interior',[(lerp(r[0],r[2],dc[i]/L),r[1]),(lerp(r[0],r[2],dc[i+1]/L),r[1]),(lerp(r[0],r[2],dc[i+1]/L),r[3]),(lerp(r[0],r[2],dc[i]/L),r[3])])
    r=reg['s']['flow']; o=lambda p:(p[0]+.03,p[1]-.03); a3,b3=o(a),o(b); s0,s1=(dc[i]-1.6)/3.2,(dc[i+1]-1.6)/3.2
    if s0>=-.01 and s1<=1.01: S.poly([(a3[0],a3[1],2.84),(b3[0],b3[1],2.84),(b3[0],b3[1],3.28),(a3[0],a3[1],3.28)],'signs',[(lerp(r[0],r[2],s0),r[1]),(lerp(r[0],r[2],s1),r[1]),(lerp(r[0],r[2],s1),r[3]),(lerp(r[0],r[2],s0),r[3])])
for s in np.linspace(.05,L-.05,6): a=pt(cs,dc,s); S.box((a[0],a[1],.85),(.08,.08,1.95),'frameblue')
f=Face((-6.35,-14.4),(-6.35,-11)); f.box(S,.5,1.5,K,2.3,.0,.05,'door'); f.box(S,.42,1.58,2.3,2.42,0,.08,'concrete')
for x,y in((-13.2,-30),(-13.3,-25.5),(-13.2,-22.2),(-12.0,-19.6),(-9.2,-16.6)): P.cyl((x,y,3.27),.16,.09,'glow',12)
exec(open(HERE+'station.py').read())
OUT=CAN+[(-6.15,-10.7),(-42.9,-10.7),(-42.6,-15),(-41.4,-19.2)]+CB[1:]; caphole(S,OUT,Hp,3.72,'roofgrey')
SOF=CAN+[(-6.15,-10.7),(-17,-10.7),(-17,-32.6)]; S.cap(SOF,3.36,'white',False)
# side wall of station yard + side street
W=Face((-28,-32.6),(-14.1,-32.6)); W.wall(S,0,4.2,'redbrick'); W.box(S,0,W.L,4.2,4.32,-.3,.04,'concrete')
for i in range(3): W.box(S,8+i*1.35,9.1+i*1.35,1.2,2.8,0,.05,'steel'); W.sign(S,8.06+i*1.35,9.04+i*1.35,1.26,2.74,.06,f'poster{i}')
S.wall([(-13.95,-32.4),(-13.95,-32.65),(-14.1,-32.65)][::-1],K,3.36,'redbrick',flip=False)
# ---------- viaduct collisions ----------
cpath([(-130,-11.1),(-40.4,-11.1)],(-1,8)); cpath([(-34.8,-11.1),(-5.75,-11.1),(-5.75,24.1),(-130,24.1)],(-1,8)); rect(7.55,130,-11.6,24.1)

# ---------- shops ----------
def shop(f,u0,u1,name,k,mat,h=3.05,shut=False,awn=None,zs=2.45,signmat='dark',door=.5):
    w=u1-u0; f.box(S,u0,u0+.22,K,h,-.02,.1,mat); f.box(S,u1-.22,u1,K,h,-.02,.1,mat)
    f.box(S,u0+.22,u1-.22,zs,h,-.1,.16,signmat); f.sign(S,u0+.3,u1-.3,zs+.05,h-.04,.17,name)
    a,b=u0+.22,u1-.22
    if shut:
        for i in range(24): z=K+(zs-K)*i/24; f.box(S,a,b,z,z+(zs-K)/24*.75,-.12,-.06,'shutter');
        S.poly(f.q(a,b,K,zs,-.12),'dark'); return
    dw=1.0; d0=a+(b-a-dw)*door
    for q0,q1 in((a,d0),(d0+dw,b)):
        if q1-q0<.3: continue
        f.box(S,q0,q1,K,.55,-.12,-.02,mat); f.window(S,q0,q1,.55,zs,d=-.06,mat=mat,cols=max(1,round((q1-q0)/1.4)),top=.45,fr=.07,glass='glassshop')
    f.window(S,d0,d0+dw,K,zs,d=-.45,mat=mat,cols=1,top=.35,fr=.09,glass='glassshop'); room(f,u0,u1,name,k)
    for x in(d0,d0+dw): S.poly([f.p(x,K,-.45),f.p(x,K,-.02),f.p(x,zs,-.02),f.p(x,zs,-.45)][::1 if x==d0 else -1],mat)
    if awn:
        n=max(4,int(w/.45));
        for i in range(n):
            m=awn if i%2==0 else('white' if awn!='awnred' else 'awnred'); x0,x1=lerp(a,b,i/n),lerp(a,b,(i+1)/n); q=[f.p(x0,zs-.45,1.55),f.p(x1,zs-.45,1.55),f.p(x1,zs+.05,.17),f.p(x0,zs+.05,.17)]; S.poly(q,m); S.poly([(p[0],p[1],p[2]-.012) for p in q][::-1],m)
            S.poly([f.p(x0,zs-.68,1.55),f.p(x1,zs-.68,1.55),f.p(x1,zs-.45,1.55),f.p(x0,zs-.45,1.55)],m); S.poly([f.p(x0,zs-.68,1.545),f.p(x1,zs-.68,1.545),f.p(x1,zs-.45,1.545),f.p(x0,zs-.45,1.545)][::-1],m)
def awnframe(f,u,zs): pass
# west parade: 1930s brown brick, tiled roof, centre gable. two runs following the street
W1=[('fruit',2,'awngreen','awngreen',0),('food',7,'awnred',None,0),('barber',11,'dark',None,0)]; W2=[('cafe',5,'wood','awnred',0),('laund',1,'white',None,0),('hard',13,'dark',None,1),('nails',9,'white',None,0),('take',14,'red','awnred',0)]
for (Aa,Bb),shops in((((-18.3,-86.8),(-14.6,-53.8)),W2[::-1]),(((-14.6,-53.8),(-12.7,-36.9)),W1[::-1])):
    f=Face(Aa,Bb); n=len(shops); w=f.L/n
    holes=[]
    for i,(nm,k,m,aw,sh) in enumerate(shops):
        shop(f,i*w+.02,(i+1)*w-.02,nm,k,m,shut=sh,awn=aw,door=.5 if i%2 else .08)
        for c in(.27,.73): u=(i+c)*w; holes.append((u-.62,u+.62,4.05,5.75))
    f.wall(S,3.05,7.15,'brownbrick',holes,.14); f.box(S,0,f.L,3.05,3.22,0,.12,'concrete'); f.box(S,0,f.L,6.55,6.68,0,.07,'brownbrick'); f.box(S,-.05,f.L+.05,7.15,7.3,-.35,.14,'concrete')
    for j,h in enumerate(holes):
        f.window(S,*h,d=-.1,mat='pvc',cols=2,top=.45,interior=None,fr=.07); f.box(S,h[0]-.06,h[1]+.06,h[2]-.09,h[2],-.02,.09,'concrete'); f.box(S,h[0]-.1,h[1]+.1,h[3],h[3]+.22,-.01,.025,'redbrick')
        c=(.62,.60,.55); S.poly(f.q(h[0],h[1],h[2],h[3],-.55),'render' if j%3 else 'dark')
        if j%3!=1: f.box(S,h[0]+.05,h[0]+.42,h[2],h[3],-.36,-.33,'white'); f.box(S,h[1]-.42,h[1]-.05,h[2],h[3],-.36,-.33,'white')
    D=10; r0=7.2; r1=10.6; e0=-.2;
    S.poly([f.p(e0,r0,-.1),f.p(f.L-e0,r0,-.1),f.p(f.L-(0 if Aa[1]<-60 else 3.2),r1,-D/2),f.p(3.2 if Aa[1]<-60 else 0,r1,-D/2)],'rooftile'); S.poly([f.p(f.L,r0,-D),f.p(0,r0,-D),f.p(3.2 if Aa[1]<-60 else 0,r1,-D/2),f.p(f.L-(0 if Aa[1]<-60 else 3.2),r1,-D/2)],'rooftile')
    if Aa[1]<-60: S.poly([f.p(0,r0,-D),f.p(0,r0,0),f.p(3.2,r1,-D/2)],'rooftile'); S.wall([f.p(0,0,-D)[:2],f.p(0,0,0)[:2]],0,7.2,'brownbrick')
    else: S.poly([f.p(f.L,r0,0),f.p(f.L,r0,-D),f.p(f.L-3.2,r1,-D/2)],'rooftile'); S.wall([f.p(f.L,0,0)[:2],f.p(f.L,0,-D)[:2]],0,7.2,'brownbrick')
    S.wall([f.p(f.L,0,-D)[:2],f.p(0,0,-D)[:2]],0,7.2,'brownbrick')
    for u in(f.L*.33,f.L*.8): f.box(S,u-.5,u+.5,r1-1.4,r1+1.1,-D/2-.4,-D/2+.3,'brownbrick'); f.box(S,u-.56,u+.56,r1+1.1,r1+1.2,-D/2-.46,-D/2+.36,'concrete'); [S.cyl(f.p(u+o,r1+1.2,-D/2-.05),.13,.42,'redbrick',10,r2=.1) for o in(-.28,.28)]
    for u in(.12,f.L-.12): f.box(S,u-.05,u+.05,3.2,7.1,.0,.1,'dark')
    coll([f.p(0,0,-.05)[:2],f.p(f.L,0,-.05)[:2],f.p(f.L,0,-D)[:2],f.p(0,0,-D)[:2]])
g=Face((-15.1,-57.6),(-14.55,-51.4)); hol=[(2.1,2.75,8.0,9.0),(3.45,4.1,8.0,9.0),(1.9,4.3,4.0,5.8)]   # gable bay
g.box(S,0,g.L,3.1,7.2,-.6,-.05,'brownbrick'); G=[(0,7.2),(g.L,7.2),(g.L,7.9),(g.L*.78,8.4),(g.L*.68,10.4),(g.L*.32,10.4),(g.L*.22,8.4),(0,7.9)]
q=[g.p(u,w,.12) for u,w in G]; S.poly(q,'brownbrick'); S.poly([g.p(u,w,-.35) for u,w in G][::-1],'brownbrick')
for (a,b) in zip(G[1:],G[2:]+G[:1]): S.poly([g.p(*a,.18),g.p(*a,-.4),g.p(*b,-.4),g.p(*b,.18)],'concrete')
g.box(S,1.9,4.3,4.0,5.8,.0,.13,'concrete');
for h in hol: P.poly(g.q(h[0]+.08,h[1]-.08,h[2]+.08,h[3]-.08,.16),'glassd'); g.box(S,h[0],h[1],h[2],h[3],.05,.145,'pvc')
g.box(S,0,g.L,3.1,7.15,-.05,.12,'brownbrick')
S.poly([g.p(.6,7.3,-.3),g.p(3.1,10.2,-.3),g.p(3.1,10.2,-5),g.p(.6,7.3,-5)][::-1],'rooftile'); S.poly([g.p(3.1,10.2,-.3),g.p(5.6,7.3,-.3),g.p(5.6,7.3,-5),g.p(3.1,10.2,-5)][::-1],'rooftile')
# building set behind (west), next to station yard
S.prism([(-44.7,-60.7),(-36.5,-61.7),(-33.8,-40.5),(-42.1,-39.5)],0,5.2,'brownbrick',top='roofgrey'); S.prism([(-70,-28.7),(-57.5,-28.7),(-57.5,-17),(-70,-17)],0,6.5,'brownbrick',top='roofgrey')

# east parade: 1960s, concrete canopy with open frame above
E=Face((12.6,-13.2),(11.6,-56.2)); names=[('pharm',0,'white',0),('cars',6,'door',0),('fish',10,'awngreen',0),('deli',4,'wood',0),('hair',12,'dark',0),('phone',2,'white',1),('bake',15,'white',0)]
n=len(names); w=E.L/n
for i,(nm,k,m,sh) in enumerate(names): shop(E,i*w+.02,(i+1)*w-.02,nm,k,m,shut=sh,h=3.12,zs=2.42,door=.5 if i%2 else .92)
E.box(S,-.3,E.L+.3,3.12,3.4,-6,.02,'concrete'); E.box(S,-.3,E.L+.3,3.4,3.62,-6,2.85,'concrete'); E.box(S,-.3,E.L+.3,3.4,4.15,2.65,2.87,'concrete')
nb=9; bw=E.L/nb
for i in range(nb+1):
    u=min(max(i*bw,.15),E.L-.15); E.box(S,u-.15,u+.15,3.62,6.15,1.2,1.5,'concrete'); E.box(S,u-.13,u+.13,5.8,6.15,-4.6,1.2,'concrete')
E.box(S,-.3,E.L+.3,5.8,6.2,1.18,1.52,'concrete')
S.poly(E.q(0,E.L,6.6,6.6,0),'concrete') if 0 else None
# maisonettes set back
M=Face(E.p(0,0,-4.6)[:2],E.p(E.L,0,-4.6)[:2]); H=[]
for i in range(nb):
    u=(i+.5)*bw; H+= [(u-1.9,u+.3,4.5,5.75),(u+.75,u+1.65,3.65,5.75)]+[(u-1.7,u-.1,6.8,7.9),(u+.5,u+1.7,6.8,7.9)]
M.wall(S,3.6,8.5,'whitebrick',H,.12)
for j,h in enumerate(H): dr=j%4==1; M.window(S,*h,d=-.09,mat='pvc' if not dr else 'door',cols=1 if dr else 2,top=0 if dr else .38,fr=.08); S.poly(M.q(h[0],h[1],h[2],h[3],-.5),'render' if j%3 else 'dark')
M.box(S,-.2,M.L+.2,6.3,6.6,-.1,.1,'concrete'); M.box(S,-.3,M.L+.3,8.5,8.85,-9.6,.35,'concrete',top='roofgrey')
for u in(0,): pass
S.wall([E.p(0,0,-14)[:2],E.p(0,0,0)[:2]],0,3.4,'whitebrick'); S.wall([M.p(0,0,-9.4)[:2],M.p(0,0,0)[:2]],3.4,8.5,'whitebrick'); S.wall([E.p(E.L,0,0)[:2],E.p(E.L,0,-14)[:2]],0,3.4,'whitebrick'); S.wall([M.p(M.L,0,0)[:2],M.p(M.L,0,-9.4)[:2]],3.4,8.5,'whitebrick'); S.wall([M.p(M.L,0,-9.4)[:2],M.p(0,0,-9.4)[:2]],0,8.5,'whitebrick')
for i in range(1,nb): M.box(S,i*bw-.1,i*bw+.1,3.62,5.5,0,2.2,'whitebrick')
coll([E.p(0,0,-.05)[:2],E.p(E.L,0,-.05)[:2],E.p(E.L,0,-14)[:2],E.p(0,0,-14)[:2]])

# ---------- houses ----------
def semi(c,rot,k):
    ca,sa=math.cos(rot),math.sin(rot); T=lambda u,v:(c[0]+u*ca-v*sa,c[1]+u*sa+v*ca); w,d=11.6,8.2; pts=[T(-w/2,0),T(w/2,0),T(w/2,d),T(-w/2,d)]; m=['render','redbrick','brownbrick'][k%3]
    f=Face(pts[0],pts[1]); hs=[]
    for s in(0,1): o=s*w/2; hs+=[(o+(.6 if s==0 else 2.3),o+(3.5 if s==0 else 5.2),.8,2.3),(o+(.6 if s==0 else 2.3),o+(3.5 if s==0 else 5.2),3.6,4.9),(o+(4.3 if s==0 else .6),o+(5.2 if s==0 else 1.5),.1,2.2),(o+(4.1 if s==0 else .5),o+(5.3 if s==0 else 1.7),3.6,4.9)]
    f.wall(S,0,2.75,'redbrick',[h for h in hs if h[2]<2.7],.12); f.wall(S,2.75,5.5,m,[h for h in hs if h[2]>2.7],.12)
    for i,h in enumerate(hs): f.window(S,*h,d=-.08,mat='pvc' if i%4!=2 else ['door','red','frameblue'][k%3],cols=3 if h[1]-h[0]>2 else 1,top=.35); S.poly(f.q(h[0],h[1],h[2],h[3],-.45),'render' if (i+k)%3 else 'dark')
    S.wall(pts[1:]+pts[:1],0,5.5,m if m!='render' else 'redbrick')
    q=lambda u,v,z:(*T(u,v),z); e=.35; r=2.6
    S.poly([q(-w/2-e,-e,5.4),q(w/2+e,-e,5.4),q(w/2-r,d/2,8.3),q(-w/2+r,d/2,8.3)],'rooftile'); S.poly([q(w/2+e,d+e,5.4),q(-w/2-e,d+e,5.4),q(-w/2+r,d/2,8.3),q(w/2-r,d/2,8.3)],'rooftile'); S.poly([q(-w/2-e,d+e,5.4),q(-w/2-e,-e,5.4),q(-w/2+r,d/2,8.3)],'rooftile'); S.poly([q(w/2+e,-e,5.4),q(w/2+e,d+e,5.4),q(w/2-r,d/2,8.3)],'rooftile')
    f.box(S,-.3,w+.3,5.25,5.42,.0,.38,'white'); S.box((*T(0,d/2),7.6),(.9,.7,2),'redbrick',rot=rot)
    g=Face(T(-w/2,-5.2),T(w/2,-5.2))
    for u in(0,3.4,8.2): g.box(S,u+.1,u+(2.1 if u!=3.4 else 4.3),.1,.95,-.11,.11,'redbrick')
    S.poly([q(-w/2,-5.1,.1),q(w/2,-5.1,.1),q(w/2,0,.1),q(-w/2,0,.1)],'blockpave' if k%2 else 'slabs')
k=0
for y in list(range(-226,-104,13)):
    a=math.atan2(1,(cx(y+6)-cx(y-6))/12)-math.pi/2; semi((cx(y)-4.7-3.4-5.4,y),a-math.pi/2+0,k); k+=1
for y in list(range(-226,-84,13)):
    a=math.atan2(1,(cx(y+6)-cx(y-6))/12)-math.pi/2; semi((cx(y)+4.7+3.4+5.4,y),a+math.pi/2,k); k+=1
for x in range(26,70,13): semi((x,-84),math.pi,k); k+=1
rect(-60,-26,-105,-88) if 0 else None
# north side: office and sheds
S.prism([(-91.7,33.1),(-59.1,33.1),(-53,39.5),(-53,47.3),(-91.7,47.3)],0,12.5,'brownbrick',top='roofgrey'); o=Face((-59.1,33.1),(-91.7,33.1)); o=Face((-91.7,33.1),(-59.1,33.1))
for z in(1.2,4.4,7.6,10.4): P.poly(o.q(.6,o.L-.6,z,z+1.4,.03),'glassd'); [o.box(S,u,u+.12,z,z+1.4,0,.07,'pvc') for u in np.arange(.6,o.L,1.6)]
S.prism([(-30,74),(28,74),(28,110),(-20,110)],0,8,'whitebrick',top='roofgrey') if 0 else None
S.prism([(26,76),(70,76),(70,120),(26,120)],0,9.5,'steel',top='roofgrey'); S.prism([(-70,64),(-24,64),(-24,72),(-70,72)],0,7,'whitebrick',top='roofgrey')

# ---------- props ----------
def lamp(x,y,rot,h=8.2):
    P.cyl((x,y,K),.1,1.6,'dark',10); P.cyl((x,y,K+1.6),.062,h-2.3,'dark',10); d=(math.cos(rot),math.sin(rot)); z=K+h-.7
    P.tube([(x+d[0]*a,y+d[1]*a,z+b) for a,b in((0,0),(.05,.3),(.25,.55),(.6,.68),(1.3,.72))],.045,'dark',8); P.box((x+d[0]*1.6,y+d[1]*1.6,z+.66),(.75,.3,.13),'steel',rot=rot); P.box((x+d[0]*1.6,y+d[1]*1.6,z+.63),(.55,.22,.03),'lampw',rot=rot); coll([(x-.12,y-.12),(x+.12,y-.12),(x+.12,y+.12),(x-.12,y+.12)])
def bollard(x,y): P.cyl((x,y,K if x<-6.7 or x>-4 else K),.075,.85,'black',12,r2=.06); P.cyl((x,y,K+.85),.085,.05,'black',12); P.cyl((x,y,K+.9),.075,.1,'black',12,r2=.02); P.cyl((x,y,K),.1,.12,'black',12); rect(x-.1,x+.1,y-.1,y+.1)
def rail(a,b):
    n=max(1,round(math.dist(a,b)/1.9));
    for i in range(n+1): x,y=lerp(a[0],b[0],i/n),lerp(a[1],b[1],i/n); P.cyl((x,y,K),.045,1.12,'black',10); P.cyl((x,y,K+1.12),.06,.09,'black',10,r2=.02)
    P.tube([(*a,K+1.02),(*b,K+1.02)],.024,'black'); P.tube([(*a,K+.16),(*b,K+.16)],.02,'black'); P.tube([(*a,K+.86),(*b,K+.86)],.016,'black',6); m=int(math.dist(a,b)/.13)
    for i in range(1,m): x,y=lerp(a[0],b[0],i/m),lerp(a[1],b[1],i/m); P.cyl((x,y,K+.16),.008,.7,'black',5,caps=False)
    dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy); nx_,ny_=-dy/l*.08,dx/l*.08; coll([(a[0]+nx_,a[1]+ny_),(b[0]+nx_,b[1]+ny_),(b[0]-nx_,b[1]-ny_),(a[0]-nx_,a[1]-ny_)])
def signal(x,y,rot,z=K):
    P.cyl((x,y,z),.057,3.75,'black',10); d=(math.cos(rot),math.sin(rot)); s=(-d[1],d[0]); coll([(x-.1,y-.1),(x+.1,y-.1),(x+.1,y+.1),(x-.1,y+.1)])
    for zz in(2.35,):
        P.box((x+d[0]*.1,y+d[1]*.1,z+zz),(.09,.5,1.22),'lampw',rot=rot); P.box((x+d[0]*.18,y+d[1]*.18,z+zz+.06),(.14,.38,1.10),'black',rot=rot)
        for i,m in enumerate(('sigg','siga','sigr')): c=(x+d[0]*.262,y+d[1]*.262,z+zz+.24+i*.37); q=[(c[0]+s[0]*.11*math.cos(t),c[1]+s[1]*.11*math.cos(t),c[2]+.11*math.sin(t)) for t in np.linspace(0,2*math.pi,17)[:-1]]; P.poly(q,m if m=='sigg' else 'dark'); P.box((c[0]+d[0]*.07,c[1]+d[1]*.07,c[2]+.115),(.16,.24,.015),'black',rot=rot)
    P.box((x+d[0]*.0,y+d[1]*.0,z+.95),(.17,.17,.32),'yellow',rot=rot)
for a in((-5.35,-30.4,0),(6.9,-24,math.pi),(6.2,-52,math.pi),(-10.7,-49,0),(-12.6,-73,0),(3.0,-88,math.pi),(-9.8,-104,0),(5.4,34,math.pi),(-7.4,44,0),(-6,-128,math.pi),(-25.5,-150,0)): lamp(*a)
rail((-4.35,-33.0),(-4.25,-29.2)); rail((5.55,-33.2),(5.75,-24.5)); rail((5.6,-42.2),(4.75,-51.5))
for x,y in((-4.6,-26.6),(-5.5,-25.7),(-6.2,-27.2),(-11.3,-29.2),(-11.55,-26.2),(-11.5,-23.4),(-10.9,-20.7),(-9.8,-18.3),(-8.2,-15.9),(-6.3,-13.0),(-5.2,-9.6),(-5.0,-5)): bollard(x,y)
signal(-4.55,-34.2,-math.pi/2); signal(5.75,-34.6,-math.pi/2); signal(5.4,-40.0,math.pi/2); signal(xw(-40)-.4,-40,math.pi/2)
def binn(x,y): P.cyl((x,y,K),.27,.95,'dark',14); P.cyl((x,y,K+.95),.3,.12,'black',14); P.cyl((x,y,K+1.07),.3,.14,'black',14,r2=.12); rect(x-.3,x+.3,y-.3,y+.3)
binn(-12.3,-22.9); binn(7.1,-43.5); binn(-11.2,-60)
def postbox(x,y): P.cyl((x,y,K),.23,1.35,'postbox',20); P.cyl((x,y,K),.26,.18,'black',20); P.cyl((x,y,K+1.35),.27,.07,'postbox',20); P.cyl((x,y,K+1.42),.26,.12,'postbox',20,r2=.1); P.box((x-.2,y,K+1.12),(.1,.24,.05),'black'); rect(x-.26,x+.26,y-.26,y+.26)
postbox(7.4,-47.5)
# bus shelter + stop, east side
bx,by=6.3,-61.5
for y in(by-2,by,by+2): P.box((bx+.9,y,K),(.08,.08,2.35),'dark')
P.box((bx+.35,by,K+2.35),(1.5,4.4,.09),'dark'); P.poly([(bx+.9,by+2,K+.3),(bx+.9,by-2,K+.3),(bx+.9,by-2,K+2.2),(bx+.9,by+2,K+2.2)],'glassc'); P.box((bx+.65,by-.4,K+.48),(.32,2.6,.06),'red'); rect(bx+.5,bx+1.0,by-2.1,by+2.1)
P.box((bx+.35,by-2.1,K),(1.1,.12,2.2),'dark'); Fb=Face((bx+.9,by-2.03),(bx-.2,by-2.03)); P.atlas(Fb.q(.08,1.02,K+.25,K+2.05,-.0),'signs',reg['s']['poster2']); Fb=Face((bx-.2,by-2.17),(bx+.9,by-2.17)); P.atlas(Fb.q(.08,1.02,K+.25,K+2.05,0),'signs',reg['s']['poster0'])
P.cyl((5.2,-57.8,K),.05,3.0,'steel',10);
for s in(1,-1): q=[(5.2+s*.0-.28*s,-57.8-s*.06,K+2.3),(5.2+.28*s,-57.8-s*.06,K+2.3),(5.2+.28*s,-57.8-s*.06,K+3.0),(5.2-.28*s,-57.8-s*.06,K+3.0)]; P.atlas(q,'signs',reg['s']['busstop'])
def aboard(x,y,r,p):
    for s in(1,-1): f=Face((x-.32*math.cos(r)*s,y-.32*math.sin(r)*s),(x+.32*math.cos(r)*s,y+.32*math.sin(r)*s)); P.poly([f.p(0,K,.28),f.p(.64,K,.28),f.p(.64,K+1.05,.02),f.p(0,K+1.05,.02)],'binblue'); P.atlas([f.p(.05,K+.12,.262),f.p(.59,K+.12,.262),f.p(.59,K+1.0,.045),f.p(.05,K+1.0,.045)],'signs',reg['s'][p])
aboard(-12.6,-26.6,1.4,'poster2'); aboard(8.7,-17,-1.4,'poster1'); aboard(-10.9,-44,1.6,'poster3')
# fruit boxes outside fruiterers
r=np.random.default_rng(2); f=Face((-14.6,-53.8),(-12.7,-36.9))
for i in range(5):
    for j in range(2):
        c=f.p(11.6+i*.95,0,.5+j*.62); z=K+.75-j*.3; P.box((c[0],c[1],K),(.55,.85,z-K-.05),'dark',rot=f.rot+math.pi/2*0,); P.box((c[0],c[1],z-.05),(.85,.55,.16),'wood',rot=f.rot)
        m=['lampa','awngreen','carred','yellow','awnred'][(i+j*2)%5]
        for a in range(5):
            for b in range(4): q=(c[0]+f.t[0]*(a-2)*.155+f.n[0]*(b-1.5)*.125,c[1]+f.t[1]*(a-2)*.155+f.n[1]*(b-1.5)*.125,z+.08+r.uniform(0,.03)); P.cyl(q,.055,.06,m,7,r2=.075,caps=False); P.cyl((q[0],q[1],q[2]+.06),.075,.035,m,7,r2=.03)
coll([f.p(11,0,0)[:2],f.p(16,0,0)[:2],f.p(16,0,1.4)[:2],f.p(11,0,1.4)[:2]])

# cars
exec(open(HERE+'life.py').read())
up=-math.pi/2; dn=math.pi/2
car(-8.7,-20.6,up+.42+math.pi,'carblue','hatch',.012); car(-9.6,-31.0,up+math.pi+.0,'cargrey','suv',.012)
for y,c,k in((-46,'carsilver','hatch'),(-52,'carred','saloon'),(-58,'carwhite','van'),(-70,'carblack','hatch'),(-76,'carblue','suv')): car(xw(y)+1.15,y,up+(-.07),c,k)
for y,c,k in((-20.5,'carred','saloon'),(-23.0,'carblack','hatch'),(-25.4,'carsilver','saloon')): car(10.4,y,.0+.03,c,k,K) if 0 else None
car(cx(-62)+2.3,-52.5,dn+math.pi*0-.07+math.pi*0,'carsilver','suv') if 0 else None
car(cx(12)-2.4,14,up+math.pi*1,'carwhite','hatch'); car(cx(40)+2.4,40,up,'carred','suv'); car(cx(-112)+2.6,-112,up-.17,'cargrey','saloon'); car(cx(-140)-2.6,-140,dn-.17,'carwhite','suv')
for x in(24,30.5,41): car(x,-66.9,0,['carsilver','carblack','carred'][int(x)%3],'hatch')
# double-decker bus at the stop
def bus(x,y,rot):
    L,W,H=10.6,2.52,4.35; ca,sa=math.cos(rot),math.sin(rot); T=lambda u,v:(x+u*ca-v*sa,y+u*sa+v*ca); r=.38; o=[]
    for (a,b,s) in((-L/2+r,-W/2+r,math.pi),(L/2-r,-W/2+r,1.5*math.pi),(L/2-r,W/2-r,0),(-L/2+r,W/2-r,.5*math.pi)): o+=[T(a+r*math.cos(s+t),b+r*math.sin(s+t)) for t in np.linspace(0,math.pi/2,6)]
    o2=[(x+(p[0]-x)*.985,y+(p[1]-y)*.96) for p in o]
    for z0,z1,m in((.32,.62,'dark'),(.62,1.12,'red'),(1.12,2.1,'carglass'),(2.1,2.62,'red'),(2.62,3.5,'carglass'),(3.5,4.12,'red')): P.wall(o+o[:1],z0,z1,m,smooth=m=='red')
    for a,b in zip(o,o[1:]+o[:1]): pass
    n=len(o)
    for i in range(n): j=(i+1)%n; P.poly([(*o[i],4.12),(*o[j],4.12),(*o2[j],4.32),(*o2[i],4.32)],'red',smooth=True)
    P.poly([(*p,4.32) for p in o2],'red'); P.poly([(*p,.32) for p in o][::-1],'black')
    for v in(-1,1):
        f=Face(T(-L/2,-W/2),T(L/2,-W/2)) if v<0 else Face(T(L/2,W/2),T(-L/2,W/2))
        for i in range(8): u=.75+i*1.3; [f.box(P,u-.05,u+.05,a,b,-.03,.012,'black') for a,b in((1.12,2.1),(2.62,3.5))]
        for wx in(2.6,7.9) if v<0 else (2.7,8.0):
            c=f.p(wx,.48,0)
            for rad,off,m in((.6,.006,'black'),(.47,.012,'tyre'),(.3,.018,'rim'),(.12,.024,'red')): P.poly([(c[0]+f.t[0]*rad*math.cos(t)+f.n[0]*off,c[1]+f.t[1]*rad*math.cos(t)+f.n[1]*off,.48+rad*math.sin(t)) for t in np.linspace(0,2*math.pi,25)[:-1]],m)
    f=Face(T(-L/2,W/2),T(-L/2,-W/2)); P.atlas(f.q(.5,2.02,2.14,2.5,.012),'signs',reg['s']['bus']); [f.box(P,a,a+.36,.72,.9,-.06,.01,'lampw') for a in(.38,1.78)]
    f=Face(T(L/2,-W/2),T(L/2,W/2)); [f.box(P,a,a+.16,.8,1.1,-.06,.01,'lampr') for a in(.42,1.94)]; f.box(P,.3,2.2,1.12,2.1,-.02,.006,'red'); P.atlas(f.q(.9,1.6,.66,.8,.012),'signs',reg['s']['plateR'])
    coll([T(-L/2,-W/2),T(L/2,-W/2),T(L/2,W/2),T(-L/2,W/2)])
bus(cx(-60)+3.05,-60.5,up+math.pi*0-.12+0)

# trees (built once, planted by the page)
Tm=B(); r=np.random.default_rng(12); blobs=[]
def limb(a,d,l,rad,lev):
    p=[a];
    for i in range(3): d=(d+Vector(r.normal(0,.13,3))).normalized(); p.append(p[-1]+d*l/3)
    Tm.tube([tuple(q) for q in p],rad,'bark',7 if lev<2 else 5)
    if lev>=2: blobs.append((p[-1],1.25)); blobs.append((p[-2],1.05)); return
    for i in range(5 if lev==0 else 3): a2=2*math.pi*(i+r.uniform(-.2,.2))/(5 if lev==0 else 3); e=Vector((math.cos(a2),math.sin(a2),r.uniform(.45,1.1))); limb(p[-1] if i%2 else p[-2]+(p[-1]-p[-2])*.6,(e+d*.4).normalized(),l*.68,rad*.55,lev+1)
limb(Vector((0,0,0)),Vector((0,0,1)),3.6,.19,0)
cen=sum((b[0] for b in blobs),Vector())/len(blobs)
for c,s in blobs:
    for i in range(5):
        n=Vector(r.normal(size=3)).normalized(); t=n.cross(Vector((.3,.2,1))).normalized(); u=n.cross(t); q=c+Vector(r.normal(0,.4,3)); w=s*r.uniform(.75,1.15); Tm.poly([tuple(q+(-t-u)*w),tuple(q+(t-u)*w),tuple(q+(t+u)*w),tuple(q+(-t+u)*w)],'leaf',[(0,0),(1,0),(1,1),(0,1)])
TREES=[]
def tree(x,y,s): TREES.append([round(x,1),round(y,1),round(s,2),round(r.uniform(0,6.28),2)])
for x,y,s in((-16,31,1.15),(-22,38,1.3),(-12,46,1.0),(12,31,1.2),(18,40,1.35),(13,52,1.1),(27,34,1.2),(-32,30,1.1),(24,58,1.3),(-30,46,1.2),(35,50,1.1),(-60,-45,1.2),(-52,-38,1.1),(-75,-12,1.2),(-62,-62,1.2),(-50,-78,1.1),(40,-60,1.0),(52,-45,1.1),(45,-20,1.2),(60,-15,1.2),(-95,-30,1.2)): tree(x,y,s)
for y in range(-222,-100,17): tree(cx(y)-22-r.uniform(0,6),y+r.uniform(-4,4),r.uniform(.9,1.3)); tree(cx(y)+24+r.uniform(0,6),y+r.uniform(-4,4),r.uniform(.9,1.3));
for y in range(-214,-104,26): tree(cx(y)+9.3,y,.62); tree(cx(y+9)-9.3,y+9,.6)
for i in range(120):
    a=2*math.pi*i/120; R=r.uniform(150,215); X,Y=R*math.cos(a),R*math.sin(a)-20
    if abs(X-cx(max(-229,min(187,Y))))>16: tree(X,Y,r.uniform(1.3,2.1))
for i in range(40): tree(r.uniform(-120,-40),r.uniform(78,130),r.uniform(1.1,1.7));

# tube train (moves in the page). built around origin along X, floor at z=0
Tr=B()
for i in range(4):
    x0=i*16.2-32.4; n=14; o=[(-1.31,.35),(-1.34,1.2),(-1.28,1.9),(-1.05,2.45),(-.6,2.78),(0,2.88)]; o=o+[(-a,b) for a,b in o[::-1][1:]]
    L0,L1=x0+.12,x0+16.08
    for a,b,k in zip(o[:-1],o[1:],range(20)):
        Tr.poly([(L1,a[0],a[1]),(L0,a[0],a[1]),(L0,b[0],b[1]),(L1,b[0],b[1])][::-1],'trainwhite' if k not in(4,5,3,6) else 'steel',smooth=True)
    for s in(-1,1):
        f=Face((L0,-1.36),(L1,-1.36)) if s<0 else Face((L1,1.36),(L0,1.36)); f.box(Tr,0,f.L,.32,.62,-.03,.0,'trainblue')
        for u in(2.6,7.1,11.6): f.box(Tr,u,u+1.7,.62,2.2,-.05,.012,'red'); Tr.poly(f.q(u+.15,u+.75,1.2,2.0,.02),'carglass'); Tr.poly(f.q(u+.95,u+1.55,1.2,2.0,.02),'carglass')
        for u0,u1 in((.5,2.4),(4.5,6.9),(9.0,11.4),(13.5,15.4)): Tr.poly(f.q(u0,u1,1.2,2.0,.016),'carglass')
    for s,xx in((-1,L0),(1,L1)):
        q=[(xx,a,b) for a,b in o]; q=q if s<0 else q[::-1]; Tr.poly(q[::-1] if 1 else q,'red' if (i==0 and s<0) or (i==3 and s>0) else 'dark')
        if (i==0 and s<0) or(i==3 and s>0):
            f=Face((xx,1.2),(xx,-1.2)) if s<0 else Face((xx,-1.2),(xx,1.2)); Tr.poly(f.q(.2,.85,1.35,2.25,.02),'carglass'); Tr.poly(f.q(.92,1.5,1.35,2.35,.02),'carglass'); Tr.poly(f.q(1.55,2.2,1.35,2.25,.02),'carglass'); f.box(Tr,.2,2.2,.9,1.3,0,.015,'trainwhite'); [f.box(Tr,a,a+.18,.7,.86,0,.03,'lampw') for a in(.3,1.9)]
    Tr.box((x0+8.1,0,-.05),(14,2.2,.4),'black')

bpy.ops.wm.read_factory_settings(use_empty=True)
near,far,inn=B(),B(),B()
def pdist(p,a,c):
    dx,dy=c[0]-a[0],c[1]-a[1]; t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))); return math.dist(p,(a[0]+dx*t,a[1]+dy*t))
def inpoly(p,P_):
    c=False
    for a,e in zip(P_,P_[1:]+P_[:1]):
        if (a[1]>p[1])!=(e[1]>p[1]) and p[0]<(e[0]-a[0])*(p[1]-a[1])/(e[1]-a[1])+a[0]: c=not c
    return c
def indoor(x,y,z):
    if z<.1 or z>12.6: return False
    if z<6.15 and (inpoly((x,y),Hp) or min(pdist((x,y),a,e) for a,e in zip(Hp,Hp[1:]+Hp[:1]))<.12): return True
    if z<3.4 and -17.1<x<-14.55 and -27.25<y<-17.95: return True
    if z<3.35 and -42.15<x<-33.55 and -14.5<y<-10.6: return True
    if z<3.35 and -41.55<x<-29.9 and -10.6<=y<3.35: return True
    return -30.1<x<-8.85 and -4.93<y<2.93
for p_f,m,uv,sm in zip(S.f,S.m,S.uv,S.sm):
    pts=[S.v[i] for i in p_f]; cxx=sum(p[0] for p in pts)/len(pts); cy=sum(p[1] for p in pts)/len(pts); ext=max(max(p[k] for p in pts)-min(p[k] for p in pts) for k in(0,1))
    cz=sum(p[2] for p in pts)/len(pts); b=inn if indoor(cxx,cy,cz) else far if ext>60 or abs(cxx)>46 or cy<-100 or cy>45 or m in('grass','rooftile') else near
    b.poly(pts,m,uv,sm)
far.obj('far'); inn.obj('inside'); print('inside',len(inn.f)); print('near',len(near.f),'far',len(far.f)); so=near.obj('static'); po=P.obj('props'); to=Tm.obj('tree'); tr=Tr.obj('train'); Tn.obj('tree2'); [b_.obj('man_'+n_) for n_,b_ in PEOPLE.items()]
json.dump(dict(coll=COLL,trees=TREES,floors=FLOORS,gates=GATES,esc=ESC),open(HERE+'world.json','w'),separators=(',',':'))
COLL=COLL; print('static faces',len(S.f),'props',len(P.f),'tree',len(Tm.f),'coll',len(COLL),'trees',len(TREES),'mats',len(set(S.m+P.m)))
bpy.ops.wm.save_as_mainfile(filepath=HERE+'scene.blend')
