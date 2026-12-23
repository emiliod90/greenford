import numpy as np, sys, json
from lib import *
from scipy.interpolate import PchipInterpolator as PC
from dec import decimate
from skimage.measure import marching_cubes
import fast_simplification
P_=lambda pts:(lambda f,lo,hi:(lambda t:f(np.clip(t,lo,hi))))(PC(*zip(*pts)),pts[0][0],pts[-1][0])
def smax(a,b,k): h=np.maximum(k-abs(a-b),0)/k; return np.maximum(a,b)+h*h*h*k/6
def smin(a,b,k): return -smax(-a,-b,k)
sst=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1))
class Body:
    """Implicit car body. All coordinates in metres, y>=0 half."""
    def __init__(s,p): s.p=p; s.h=p['L']/2
    def F(s,X,part=0):
        p=s.p; x,y,z=X[...,0],np.abs(X[...,1]),X[...,2]; h=s.h; W=p['W']/2
        pw=p['plan'](x); belt=p['belt'](x); t=y/W
        # flank profile
        d=p['flank'](z-p.get('drop',lambda x:0*x)(x)); shoulder=p['shoulder'](x); d=d+p['tum']*.075*np.logaddexp(0,(z-shoulder)/.018)*.24*p.get('sk',1)
        for wx in p['wx']:
            r=np.hypot(x-wx,z-p['R']); R=p['R']+p['gap']; d=d-p['flare']*np.exp(-(np.maximum(r-R,0)/.085)**2)
        side=(y-pw+d)*.97
        top=z-p['deck'](x)+p['crown']*t**2.4+(-p.get('ridge',.012)*(sst((y-p.get('ry',.46))/.09)-sst((y-p.get('ry',.46)-.10)/.16))*sst((-x-.7)/.4) if p.get('ridge',1) else 0)
        nose=(-h+p['nose'](z)+p['ncurve']*t**2.6-x)*.95; tail=(x-h+p['tail'](z)+p['tcurve']*t**2.8)*.95
        f=smax(side,top,p['kst']); f=smax(f,nose,p['kn']); f=smax(f,tail,p['kt']); f=smax(f,p['bot'](x)-z,.07)
        if part==1: return f
        # greenhouse
        g=p['ghw'](x); zb=belt; yy=g-p['tumble']*np.maximum(z-zb,-.03)-p.get('tcv',.10)*np.maximum(z-zb,0)**2
        gs=(y-yy)*.95; gr=z-p['roof'](x)+p['rcrown']*(y/.65)**2.2; ws=(p['ws'](z)+p['wcurve']*(y/.68)**2.2-x)*p['wsn']; rs=(x-p['rs'](z)+p['rcurve']*(y/.68)**2.4)*p['rsn']
        g=smax(gs,gr,p['ksr']); g=smax(g,ws,p.get('kws',.10)); g=smax(g,rs,p.get('krs',.09)); g=smax(g,p.get('ghbot',.7)-z,.05)
        return smin(f,g,p.get('kj',.03))
    def G(s,X,e=.003):
        N=np.stack([s.F(X+np.eye(3)[i]*e)-s.F(X-np.eye(3)[i]*e) for i in range(3)],-1); return N/np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9)
    def project(s,V,it=6):
        for _ in range(it):
            e=.003; g=np.stack([(s.F(V+np.eye(3)[i]*e)-s.F(V-np.eye(3)[i]*e))/(2*e) for i in range(3)],-1); z0=V[:,1]<1e-5; g[z0,1]=0
            V=V-g*(s.F(V)/np.maximum((g*g).sum(-1),1e-6))[:,None]; V[z0,1]=0
        return V
    def mesh(s,tris,vox=.022):
        h=s.h+.04; xs=np.arange(-h,h+vox,vox); ys=np.arange(0,s.p['W']/2+.1,vox); zs=np.arange(.05,s.p['H']+.08,vox); X=np.stack(np.meshgrid(xs,ys,zs,indexing='ij'),-1); v,f,_,_=marching_cubes(s.F(X),0,spacing=(vox,)*3); v=v+[-h,0,.05]
        v,f=fast_simplification.simplify(v.astype('f4'),f.astype('i4'),target_count=tris,agg=3); v=v.astype(float); v[v[:,1]<vox*.35,1]=0; v=s.project(v); T=v[f]
        T=T[np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)>1e-9]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); g=s.G(T.mean(1)); fl=(n*g).sum(1)<0; T[fl]=T[fl][:,::-1]; return T
class Skin:
    """triangle soup partitioned into tagged regions by projected polygons"""
    def __init__(s,B,T): s.B=B; s.T=T; s.tag=np.array(['PAINT']*len(T),object); s.N()
    def N(s): s.n=s.B.G(s.T.mean(1)) if len(s.T) else s.T
    def cut(s,pg,view,sel,name,only=None):
        """view: fn(points)->2D. sel: fn(normal,centroid)->mask"""
        c=s.T.mean(1); Q=view(s.T.reshape(-1,3)).reshape(-1,3,2); b=pg.bounds; m=sel(s.n,c)&(Q[...,0].max(1)>b[0])&(Q[...,0].min(1)<b[2])&(Q[...,1].max(1)>b[1])&(Q[...,1].min(1)<b[3])
        if only is not None: m&=np.isin(s.tag,list(only))
        pr=prep(pg); idx=np.where(m)[0]; keep=np.ones(len(s.T),bool); nT=[];nt=[];nn=[]
        for i in idx:
            q=Q[i]; ar=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[1,1]-q[0,1])*(q[2,0]-q[0,0])
            if abs(ar)<1e-10: continue
            t=Polygon(q)
            if pr.contains(t): s.tag[i]=name; continue
            if not pr.intersects(t): continue
            ins=t.intersection(pg)
            if ins.area<1e-9: continue
            keep[i]=False; Mi=np.linalg.inv(np.stack([q[1]-q[0],q[2]-q[0]],1)); E=np.stack([s.T[i,1]-s.T[i,0],s.T[i,2]-s.T[i,0]],1)
            for g,tg in((ins,name),(t.difference(pg),s.tag[i])):
                for pp in polys(g):
                    tt=triang(pp); 
                    if ar<0: tt=tt[:,::-1]
                    ab=(tt-q[0])@Mi.T; nT+=list(s.T[i,0]+ab@E.T); nt+=[tg]*len(tt); nn+=[s.n[i]]*len(tt)
        if nT: s.T=np.concatenate([s.T[keep],A(nT)]); s.tag=np.concatenate([s.tag[keep],np.array(nt,object)]); s.n=np.concatenate([s.n[keep],A(nn)])
    def emit(s,m,tag,mat,off=0,wall=None,flip=False,keep_tag=True):
        """add region to mesh at offset (negative=inside), with walls to surface"""
        T=s.T[s.tag==tag]
        if not len(T): print('  empty region',tag); return
        Nn=s.B.G(T.reshape(-1,3)).reshape(-1,3,3); V=T+Nn*off
        if flip: m.add(mat,V[:,::-1],-Nn[:,::-1])
        else: m.add(mat,V,Nn)
        if wall:
            K={}; r=np.round(T,4)
            for t in range(len(T)):
                for e in range(3):
                    a,b=tuple(r[t,e]),tuple(r[t,(e+1)%3])
                    if (b,a) in K: del K[(b,a)]
                    else: K[(a,b)]=(t,e)
            for (a,b),(t,e) in K.items():
                if a[1]<1e-4 and b[1]<1e-4: continue
                i,j=e,(e+1)%3; q=[T[t,j],T[t,i],V[t,i],V[t,j]]; q=q if off<0 else q; m.quad(wall,q[0],q[1],q[2],q[3]) if off<0 else m.quad(wall,q[1],q[0],q[3],q[2])
side=lambda X:X[:,[0,2]]
front=lambda X:X[:,[1,2]]
topv=lambda X:X[:,[0,1]]
def corner(xc,yc,sg): return lambda X:np.stack([np.arctan2(X[:,1]-yc,sg*(X[:,0]-xc)),X[:,2]],1)
isside=lambda n,c:n[:,1]>.12
HL=[2.]
isfront=lambda n,c:(n[:,0]<-.10)&(c[:,0]<-HL[0]+.75)
isrear=lambda n,c:(n[:,0]>.10)&(c[:,0]>HL[0]-.70)
istop=lambda n,c:n[:,2]>.25
def spl(pts,n=8):
    P=A(pts,float); k=len(P); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; q=np.linspace(0,t[-1],n*(k-1)+1); return np.stack([PC(t,P[:,0])(q),PC(t,P[:,1])(q)],1)
def rnd(pg,r): return pg.buffer(-r).buffer(2*r).buffer(-r)
def rbox(x0,z0,x1,z1,r): return sbox(x0+r,z0+r,x1-r,z1-r).buffer(r,quad_segs=3)
SW=.0032
# ---------------------------------------------------------------- wheel (axis y, outer face toward -y)
def wheel(R,rim,w,style='alloy',n=28,spokes=5):
    m=Mesh(); M=frame([0,0,0],[0,-1,0]); h=w/2; g=.007
    prof=[[(rim-.004,h-.012),(rim+.004,h-.004),(rim+.012,h-.006)][::1]]
    L=lambda mat,pcs,k=n:m.lathe(mat,pcs,k,M)
    s=R-rim
    out=[(R-.004,h-.030),(R-.012,h-.014),(R-.026,h-.004),(rim+s*.52,h+.002),(rim+s*.25,h-.002),(rim+.010,h-.010),(rim-.002,h-.012)]
    tr=[(R,-h+.036)]; pcs=[]
    for c in(-.035,.035): pcs+=[[tr[-1],(R+.001,c-g/2)],[(R+.001,c-g/2),(R-.007,c-.002)],[(R-.007,c-.002),(R-.007,c+.002)],[(R-.007,c+.002),(R+.001,c+g/2)]]; tr.append((R+.001,c+g/2))
    pcs+=[[tr[-1],(R,h-.036)],[(R,h-.036),out[0]]]; L('TYRE',pcs+[out]); L('TYRE',[[(rim,-h+.015),(R-.03,-h),(R-.008,-h+.018),(R,-h+.036)]])
    # rim
    al='ALLOY' if style!='steel' else 'STEEL'
    L(al,[[(rim-.002,h-.012),(rim-.004,h-.004),(rim-.011,h-.004)],[(rim-.011,h-.004),(rim-.016,h-.018),(rim-.024,h-.05),(rim-.028,-h+.02)]])
    L('DARK',[[(0,-.035),(rim-.03,-.035)]],20)
    L('DISC',[[(.075,.004),(rim*.70,.004)],[(rim*.70,.004),(rim*.70,-.02)]],28); L('STEEL',[[(.0,.035),(.062,.030),(.075,.004)][::-1]],20) if 0 else None
    # calliper
    a=np.linspace(-.45,.45,5); r0,r1=rim*.50,rim*.78; G=lambda z:A([[ (r*np.cos(t),r*np.sin(t),z) for r in(r1,r0)] for t in a]); mm=Mesh(); mm.grid('PLASTIC_BLACK',G(.022),flip=True); mm.grid('PLASTIC_BLACK',np.stack([A([(r1*np.cos(t),r1*np.sin(t),-.02) for t in a]),A([(r1*np.cos(t),r1*np.sin(t),.022) for t in a])],1)); m.merge(mm,M)
    f=h-.022 # spoke face depth
    sm=Mesh()
    if style=='steel':
        q=rim-.022
        L('PLASTIC_BLACK' if 0 else al,[[(q,f-.045),(rim*.80,f-.032),(rim*.62,f-.010),(rim*.42,f-.004),(rim*.33,f-.012),(rim*.2,f-.012),(0,f-.012)][::-1]] if 0 else [[(q,f-.045),(rim*.80,f-.032),(rim*.62,f-.010),(rim*.42,f-.004),(rim*.33,f-.012),(rim*.2,f-.012),(0.0,f-.010)]])
        for i in range(10):
            t=i*2*np.pi/10; c=(rim*.74*np.cos(t),rim*.74*np.sin(t),f-.024); sm.cyl('SHUT',c,(c[0]*1.02,c[1]*1.02,f-.019),.015,n=10)
        sm.lathe('PLASTIC_BLACK',[[(.055,f-.012),(.055,f+.004),(.045,f+.012),(0,f+.014)]],18)
    else:
        def spoke(t,w0,w1,twist=0,dz=0):
            rr=[.045,rim*.45,rim*.75,rim-.017]; ww=[w0,(w0+w1)/2*.82,w1*.86,w1*1.25]; zz=[f-.004,f+.004,f+.001,f-.010]; K=[]
            for r,wd,z in zip(rr,ww,zz):
                a=t+twist*(r-.045)/rim; c,q=np.cos(a),np.sin(a); K.append([(r*c+q*o,r*q-c*o,zz_) for o,zz_ in((wd/2+.004,z-.034),(wd/2,z-.004),(wd/2-.004,z),(-wd/2+.004,z),(-wd/2,z-.004),(-wd/2-.004,z-.034))])
            K=A(K)
            for i in range(3):
                for j in range(5): sm.quad(al,K[i,j],K[i,j+1],K[i+1,j+1],K[i+1,j]) if 0 else sm.quad(al,K[i,j],K[i+1,j],K[i+1,j+1],K[i,j+1])
        for i in range(spokes):
            t=i*2*np.pi/spokes+np.pi/2
            if style=='twin': spoke(t-.13,.026,.021,-.09); spoke(t+.13,.026,.021,.09)
            else: spoke(t,.060,.036)
        sm.lathe(al,[[(.074,f-.035),(.070,f-.008),(.064,f-.003),(.034,f+.002)],[(.034,f+.002),(.031,f-.002)]],20); sm.lathe('GLOSS_BLACK',[[(.031,f-.002),(.026,f+.003),(0,f+.005)]],16)
        for i in range(5): t=(i+.5)*2*np.pi/5+np.pi/2; c=(.051*np.cos(t),.051*np.sin(t)); sm.cyl('DARK',(*c,f-.004),(*c,f+.0015),.0085,n=8)
    m.merge(sm,M); return m
# ---------------------------------------------------------------- plates
from PIL import Image,ImageDraw,ImageFont
def plate(txt,yellow):
    im=Image.new('RGB',(512,112),(236,190,20) if yellow else (236,236,230)); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf',104)
    w=[d.textlength(c,font=f) for c in txt]; sp=9; tot=sum(w)+sp*(len(txt)-1); x=256-tot/2
    for c,k in zip(txt,w): d.text((x,54),c,font=f,fill=(12,12,12),anchor='lm'); x+=k+sp
    d.rounded_rectangle((2,2,509,109),10,outline=(60,60,60),width=2); b=io.BytesIO(); im.save(b,'JPEG',quality=88); return b.getvalue(),'image/jpeg'
def seat(m,x,y,z,w=.50,mat='SEAT',back=.62,rear=False,W=None):
    w=W or w; m.box(mat,(x-.04,y,z),(.50,w,.14),.05); t=np.radians(14); M=np.eye(4); M[:3,:3]=[[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]]; M[:3,3]=(x+.20,y,z+.02); m.box(mat,(0,0,back/2),(.12,w*.96,back),.05,M=M)
    for o in((0,) if not rear else (-w*.28,w*.28)): m.box(mat,(.0,o,back+.10),(.09,.25,.17),.04,M=M)
def steering(m,x,y,z,r=.185):
    t=np.radians(62); ax=A([np.cos(np.radians(26)),0,np.sin(np.radians(26))]); M=frame([x,y,z],ax,[0,1,0]); a=np.linspace(0,2*np.pi,19)[:-1]; mm=Mesh(); mm.tube('PLASTIC_BLACK',np.stack([r*np.cos(a),r*np.sin(a),0*a],1),.015,6,closed=True); mm.cyl('PLASTIC_BLACK',(0,0,-.05),(0,0,.0),.06,n=10)
    for k in(0,np.pi,-np.pi/2): mm.box('PLASTIC_BLACK',(r/2*np.cos(k),r/2*np.sin(k),-.01),(r,.035,.015) if k!=-np.pi/2 else(.035,r,.015))
    mm.cyl('PLASTIC_BLACK',(0,0,-.35),(0,0,-.04),.035,n=8); m.merge(mm,M)
# ---------------------------------------------------------------- build
def build(name,p,out):
    B=Body(p); h=B.h; HL[0]=h; S=Skin(B,B.mesh(p['tris'])); half=Mesh(); R,gp=p['R'],p['gap']; van=p.get('van')
    W=p['W']/2
    # ----- wheel openings
    for wx in p['wx']:
        arch=Point(wx,R).buffer(R+gp,quad_segs=10).union(sbox(wx-R-gp+.0,-.1,wx+R+gp-.0,R*.8)) ; S.cut(arch,side,lambda n,c:(c[:,1]>W-.36)&((n[:,1]>.05)|(c[:,2]<.45)),'HOLE')
    TT=S.T[S.tag=='HOLE']; K={}
    for t in np.round(TT,4):
        for e in range(3):
            a,b=tuple(t[e]),tuple(t[(e+1)%3])
            if (b,a) in K: K.pop((b,a))
            else: K[(a,b)]=1
    lipm='PLASTIC_BLACK' if p.get('clad') else 'PAINT'
    for a,b in K:
        a,b=A(a),A(b)
        if a[1]>W-.30 and b[1]>W-.30 and max(a[2],b[2])>p['bot'](a[0])+.02:
            na,nb=[A([p_-q_ for p_,q_ in zip((min(p['wx'],key=lambda w:abs(w-v[0])),0,R),(v[0],0,v[2]))]) for v in(a,b)]; na/=np.linalg.norm(na); nb/=np.linalg.norm(nb); i=A([0,-.045,0]); V=[b,a,a+i,b,a+i,b+i]; half.add(lipm,V,[nb,na,na,nb,na,nb])
    S.T=S.T[S.tag!='HOLE']; S.n=S.n[S.tag!='HOLE']; S.tag=S.tag[S.tag!='HOLE']
    for wx in p['wx']:
        r=R+gp+.018; a=np.linspace(-.25,np.pi+.25,15); y0=W-.32; ys=np.linspace(W-.30,W+.05,60); yo=lambda x,z:float(ys[max(0,np.argmax(B.F(np.stack([0*ys+x,ys,0*ys+max(z,float(p['bot'](x))+.05)],1))>-.012)-1)]); G=A([[(wx+r*np.cos(t),y,R+r*np.sin(t)) for y in(y0,yo(wx+r*np.cos(t),R+r*np.sin(t)))] for t in a]); half.grid('DARK',G); half.flat('DARK',[[(wx,y0,R),tuple(G[i][0]),tuple(G[i+1][0])] for i in range(14)][::1]); half.flat('DARK',[[(wx,y0,R),tuple(G[-1][0]),tuple(G[0][0])]])
    # ----- greenhouse openings
    ysz=lambda x,z:float((p['ghw'](x)-p['tumble']*(z-p['belt'](x))-p.get('tcv',.1)*max(z-p['belt'](x),0)**2))
    def wsx(z,o=0): return float(p['ws'](z))+o
    zb0=p['dlo_z0']; ztop=p['dlo_top']; A0,C0=p['dlo_x']
    ap=[]; # A pillar line
    for z in np.linspace(float(p['belt'](A0))+zb0,3,60):
        x=wsx(z)+p['wcurve']*(ysz(wsx(z)+.15,z)/.68)**2.2+p['apil']
        if z<float(p['roof'](x))-ztop: ap.append((x,z))
        else: break
    top=[(x,float(p['roof'](x))-ztop-p.get('dlo_drop',lambda x:0)(x)) for x in np.linspace(ap[-1][0]+.02,C0,14)]
    bot=[(x,float(p['belt'](x))+zb0) for x in np.linspace(ap[0][0],p['dlo_end'][0][0],12)]
    dlo=Polygon(ap+top+p['dlo_end'][::-1]+bot[::-1]).buffer(0); dlo=rnd(dlo,.028); 
    S.cut(dlo.buffer(.016,quad_segs=3),side,isside,'WRUB'); panes=dlo
    for x0,x1,x2,x3 in p['pillars']: panes=panes.difference(Polygon([(x0,.5),(x1,.5),(x3,2.6),(x2,2.6)]))
    panes=unary_union([rnd(q,.018) for q in polys(panes)]); S.cut(panes,side,isside,'WGLASS',only=['WRUB'])
    def screen(q,x_,z0,z1,edge,cen,name,sel):
        zz=np.linspace(z0,z1,9); pts=[(ysz(float(x_(z)),z)-edge(z),z) for z in zz]; pg=Polygon([(-.2,z0-cen)]+[(0,z0-cen)]+[(pts[0][0]*k,z0-cen*(1-k**2)) for k in(.3,.6,.85)]+pts+[(pts[-1][0]*k,z1+p['rcrown']*.8*(1-k**2)) for k in(.85,.6,.3,0)]+[(-.2,z1+p['rcrown']*.8)]).buffer(0); pg=rnd(pg,.05).intersection(sbox(0,0,2,4)); S.cut(pg,front,sel,name+'R'); 
        gl=pg.union(affinity.scale(pg,-1,1,origin=(0,0))).buffer(-.024).intersection(sbox(0,0,2,4)); S.cut(gl,front,sel,name,only=[name+'R']); return pg
    z0,z1=p['ws_z']; screen('w',p['ws'],z0,z1,p.get('ws_edge',lambda z:.045),p.get('ws_dip',.03),'WS',lambda n,c:(n[:,0]<-.2)&(c[:,2]>z0-.12)&(c[:,0]<.6)&(S.B.F(c,1)>.003))
    if p.get('rs_z'): z0r,z1r=p['rs_z']; screen('r',p['rs'],z0r,z1r,p.get('rs_edge',lambda z:.07),p.get('rs_dip',.0),'RS',lambda n,c:(n[:,0]>.15)&(c[:,2]>z0r-.1)&(c[:,0]>.4))
    # ----- all other regions
    p['regions'](S,p,h)
    line=lambda pts,w=SW:LineString(pts).buffer(w,cap_style=2,quad_segs=2)
    PA=['PAINT','CLAD','WRUB']
    for pts in p['shut_side']: S.cut(line(pts),side,isside,'SHUT',only=PA)
    for pts in p.get('shut_top',[]): S.cut(line(pts),topv,lambda n,c:istop(n,c)&(c[:,0]<0),'SHUT',only=PA)
    for pts in p.get('shut_front',[]): S.cut(line(pts),front,isfront,'SHUT',only=PA)
    for pts in p.get('shut_rear',[]): S.cut(line(pts),front,isrear,'SHUT',only=PA)
    decimate(S,**p.get('dec',{}))
    # ----- emit
    half_tags=set(S.tag); E=p.get('emit',{})
    std=dict(PAINT=('PAINT',0,None),CLAD=('PLASTIC_BLACK',0,None),WRUB=('GLOSS_BLACK',0,None),WGLASS=('GLASS',-.005,'RUBBER'),WSR=('GLOSS_BLACK',0,None),WS=('GLASS',0,None),RSR=('GLOSS_BLACK',0,None),RS=('GLASS',0,None),SHUT=('SHUT',-.004,None),UNDER=('DARK',0,None),
      GRILLE=('SHUT',-.05,'GLOSS_BLACK'),BARS=('GLOSS_BLACK',-.012,'GLOSS_BLACK'),CHROMEB=('CHROME',.003,'CHROME'),LOWER=('SHUT',-.05,'PLASTIC_BLACK'),LBARS=('PLASTIC_BLACK',-.015,'PLASTIC_BLACK'),TAIL=('LAMP_RED',.002,'LAMP_RED_DARK'),TAILD=('LAMP_RED_DARK',.002,None),TAILA=('LAMP_AMBER',.002,None),TAILW=('LAMP_BULB',.002,None),DRL=('LAMP_BULB',-.012,None),REFL=('LAMP_RED',.001,None),COWL=('PLASTIC_BLACK',-.006,'PLASTIC_BLACK'),RAIL=('CHROME',.002,'CHROME'),BADGE=('CHROME',.002,None)); std.update(E)
    for t in half_tags:
        if t in('HEAD','PLATEBAY'): continue
        mt,o,w=std[t]; S.emit(half,t,mt,o,w)
    if 'HEAD' in half_tags:
        S.emit(half,'HEAD','LAMP_CLEAR',.0015); S.emit(half,'HEAD','GLOSS_BLACK' if p.get('darklamp',1) else 'ALLOY',-.045,'GLOSS_BLACK')
    if 'PLATEBAY' in half_tags: S.emit(half,'PLATEBAY','PAINT',-.02,'PAINT')
    # lamps inner optics
    def surf(o,d):
        o=A(o,float); d=A(d,float); d/=np.linalg.norm(d); t=np.linspace(0,2.4,2400); f=B.F(o+t[:,None]*d); i=np.argmax(f<=0); return o+d*t[i]
    B.surf=surf
    for y,z,r in p.get('proj',[]):
        q=surf((-h-.3,y,z),(1,0,0)); q=q+A([.030,0,0]); M=frame(q,[-1,.10,0]); half.lathe('CHROME',[[(r*.86,.004),(r,.012),(r*1.08,.0)][::-1]],20,M); half.lathe('ALLOY',[[(r,.006),(r*.6,-.012),(r*.55,-.012)][::1]],18,M); half.lathe('GLOSS_BLACK',[[(r*.62,-.008),(r*.45,.012),(r*.2,.020),(0,.021)]],18,M)
    # mirrors
    mx,mz,ms=p['mirror']; my=ysz(mx,mz)+.02; mm=Mesh(); th=np.linspace(0,2*np.pi,17); ph=np.linspace(0,np.pi,9); pw=lambda v,e:np.sign(v)*abs(v)**e
    big=p.get('mirror_size',(.072,.100,.066)); c=A([mx+.02,my+.05+big[1]*.75,mz+.055+big[2]*.3]); G=A([[c+A([-big[0]*max(pw(np.cos(t),.75)*pw(np.sin(q),.7),-.62)*(1),big[1]*pw(np.sin(t),.75)*pw(np.sin(q),.7),big[2]*pw(np.cos(q),.75)]) for q in ph] for t in th]); mm.grid('PAINT' if not p.get('mirror_black') else 'PLASTIC_BLACK',G,flip=True)
    gx=c[0]+big[0]*.62+.001; pg=affinity.scale(rbox(-1,-1,1,1,.42),big[1]*.86,big[2]*.84,origin=(0,0)); mm.poly('MIRROR',pg,.0,M=frame([gx+.002,c[1],c[2]],[1,0,0],[0,1,0])); mm.poly('PLASTIC_BLACK',pg.buffer(.007),0,M=frame([gx,c[1],c[2]],[1,0,0],[0,1,0]))
    mm.box('PLASTIC_BLACK',(mx+.02,my+.02,mz+.012),(.085,.12,.035),.012); half.merge(mm)
    # handles
    for hx,hz in p['handles']:
        q=surf((hx,W+.2,hz),(0,-1,0)); n=B.G(q[None])[0]; tx=np.cross([0,0,1],n); M=frame(q,n,[1,0,0]); half.lathe('SHUT',[[(.030,.0008),(0,.0012)]],14,M@np.diag([1.25,.62,1,1])); hm='PAINT' if not p.get('mirror_black') else 'PLASTIC_BLACK'
        a=np.linspace(-1,1,7); half.tube(hm,[(M@A([.10*k+.012,0,.006+.020*(1-k**4),1]))[:3] for k in a],[.008,.0125,.013,.013,.013,.0125,.008],7)
    full=Mesh().merge(half).merge(half,mir=True)
    # ----- single parts
    # inner shell (dark trim behind paint) from coarse skin
    c=Skin(B,B.mesh(p.get('intris',900),.05)); c.cut(sbox(-9,0,9,float(p['belt'](0))-.35),side,lambda n,c:c[:,0]==c[:,0],'X'); c.cut(dlo.buffer(.0),side,isside,'X')
    zz=np.linspace(*p['ws_z'],5); 
    c.cut(Polygon([(0,p['ws_z'][0]-.03)]+[(ysz(float(p['ws'](z)),z)-.05,z) for z in zz]+[(0,p['ws_z'][1]+.02)]),front,lambda n,c:(n[:,0]<-.2)&(c[:,0]<.6),'X')
    if p.get('rs_z'): zz=np.linspace(*p['rs_z'],5); c.cut(Polygon([(0,zz[0])]+[(ysz(float(p['rs'](z)),z)-.08,z) for z in zz]+[(0,zz[-1]+.02)]),front,lambda n,c:(n[:,0]>.15)&(c[:,0]>.4),'X')
    c.tag[(c.T.mean(1)[:,0]<float(p['ws'](p['ws_z'][0]))-.05)&(c.tag=='PAINT')]='X'
    im=Mesh(); c.emit(im,'PAINT','INTERIOR',-.035,None,flip=True); full.merge(im).merge(im,mir=True)
    fx0,fx1=p['cabin']; fz=p.get('floor',.32); wi=W-.10; bz=float(p['belt'](0)); 
    for sg in(1,-1): fq=fx0+.32; q=[(fq,sg*wi,fz),(fx1,sg*wi,fz),(fx1,sg*wi,bz+.0),(fq,sg*wi,bz+.0)]; full.quad('INTERIOR',*(q if sg>0 else q[::-1])); full.box('INTERIOR',((fx0+fx1)/2+.17,sg*(wi-.04),bz-.06),(fx1-fx0-.45,.08,.10),.025)
    full.quad('INTERIOR',(fx0,-wi,fz),(fx1,-wi,fz),(fx1,wi,fz),(fx0,wi,fz)); full.quad('INTERIOR',(fx1,wi,fz),(fx1,-wi,fz),(fx1,-wi,bz-.05),(fx1,wi,bz-.05)); full.quad('INTERIOR',(fx0,-wi+.12,fz),(fx0,wi-.12,fz),(fx0,wi-.12,bz-.12),(fx0,-wi+.12,bz-.12))
    dx,dz=p['dash']; full.box('INTERIOR',(dx+.10,0,dz-.12),(.55,2*wi-.26,.24),.08); full.box('INTERIOR',(dx+.10,.36,dz+.02),(.30,.36,.09),.04); full.box('GLOSS_BLACK',(dx+.30,.0,dz-.03),(.03,.24,.13),.01); steering(full,dx+.42,.36,dz-.02)
    full.box('INTERIOR',(dx+.75,0,fz+.16),(1.1,.20,.24),.04)
    for s in p['seats']: seat(full,**s)
    full.box('INTERIOR',(p['ws'](p['ws_z'][1]-.09)+.10,0,p['ws_z'][1]-.10),(.03,.22,.06),.012)
    # wipers
    for y0,y1 in((-.02,.60),(-.62,.0)):
        pts=[]; 
        for k in np.linspace(0,1,6): y=y0+(y1-y0)*k; z=p['ws_z'][0]+.005+.035*k+(.0 if p.get('ws_dip',.03)<0 else -.035*max(0,1-(abs(y)/.6))); q=surf((-h,y,z),(1,0,0)); z+=.02*(q[0]<p['ws'](z)-.1); q=surf((-h,y,max(z,p['ws_z'][0]+.012)),(1,0,0)); n=B.G(q[None])[0]; pts.append(q+n*.014)
        full.tube('PLASTIC_BLACK',pts,.0075,5)
    # plates
    pf,pr=p['plates']; imgs={'pf':plate(p['reg'],0),'pr':plate(p['reg'],1)}; mats=dict(PLATE_FRONT=((1,1,1),1,0,.35,dict(tex='pf')),PLATE_REAR=((1,1,1),1,0,.35,dict(tex='pr')))
    for (z,tilt,off),sg,mt,back in((pf,-1,'PLATE_FRONT','PLASTIC_BLACK'),(pr,1,'PLATE_REAR','PLASTIC_BLACK')):
        q=[surf((sg*(h+.3),0,z+o),(-sg,0,0))[0] for o in(-.05,.05)]; x=(max(q) if sg>0 else min(q))+sg*(.012+off); t=np.radians(tilt); M=frame([x,0,z],[sg*np.cos(t),0,np.sin(t)],[0,sg,0]); full.box(back,(0,0,-.014),(.535,.125,.026),.004,M=M); mm=Mesh(); a,b=.26,.0555; mm.quad(mt,(-a,-b,.0015),(a,-b,.0015),(a,b,.0015),(-a,b,.0015),uv=[(0,1),(1,1),(1,0),(0,0)]); full.merge(mm,M)
    # aerial
    if p.get('fin'): x=p['fin']; z=float(p['roof'](x)); G=[]; full.lathe('PAINT',[[(1,-.01),(.8,.4),(.35,.85),(0,1)]],14,frame([x,0,z-.004],[.45,0,1])@np.diag([.075,.022,.062,1]))
    if p.get('whip'): x=p['whip']; z=float(p['roof'](x)); full.tube('PLASTIC_BLACK',[(x,0,z),(x+.05,0,z+.03),(x+.20,0,z+.22)],[.012,.006,.003],6)
    q=surf((-h-.3,0,.5*(p['nose_box'][0]+p['nose_box'][1])),(1,0,0)); full.box('DARK',(q[0]+.36,0,sum(p['nose_box'])/2),(.25,1.42,p['nose_box'][1]-p['nose_box'][0]))
    p.get('extra',lambda *a:0)(full,p,B)
    # wheels
    whl=wheel(R,p['rim'],p['tw'],p.get('wstyle','alloy'),p.get('wn',28),p.get('spokes',5)); wr=Mesh().merge(whl,np.diag([-1,-1,1,1.])); ty=p['track']/2; nodes=[('body',full,(0,0,0))]; wc={}
    for nm,wx,sg in(('fl',0,-1),('fr',0,1),('rl',1,-1),('rr',1,1)): c_=(p['wx'][wx],sg*ty,R); nodes.append(('wheel_'+nm,whl if sg<0 else wr,c_)); wc['wheel_'+nm]=[round(c_[0],3),round(R,3),round(-c_[1],3)]
    r=write(out,nodes,mats,imgs); r['wheels']=dict(radius=R,centres_xyz=wc,axis='z'); print(name,r['triangles'],r['size_m'],{k:sum(len(v[0]) for v in L) for k,L in full.d.items()},'wheel',whl.tris()); return r
