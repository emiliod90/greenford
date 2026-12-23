import sys,json,math,struct,time; sys.path.insert(0,'/home/claude/gw/new/train')
import bpy
from mk import *; import mk
from mathutils.bvhtree import BVHTree
from mathutils import Vector
OUT='/home/claude/gw/new/train/'; TX=OUT+'tex/'; REG=json.load(open(TX+'signs.json')); QUICK='quick' in sys.argv; ONLY=[a[5:] for a in sys.argv if a[:5]=='only=']
FL=.78; TI=.06; PITCH=16.2; HALF=7.95; IN=7.87      # floor, wall thickness, half length outside/inside
DTOP=2.66; W0,W1=1.64,2.27
DD=[(-5.75,.375),(-2.6,.83),(2.6,.83),(5.75,.375)]  # doorway centre, half width
WIN=[(-1.55,-.045),(.045,1.55),(3.66,5.14),(-5.14,-3.66)]; BH=-6.42   # BH = cab bulkhead (saloon side)
SF,SD=S(FL),S(DTOP); SKB=S(.46); SBL=S(.735)
_d=np.linspace(0,SMAX,3000)
_ip,_=Side(1).at(0*_d,_d,-TI); zi=lambda y:float(np.interp(y,_ip[:,1],_ip[:,2])); yi=lambda z:float(np.interp(-z,-_ip[900:,2],_ip[900:,1])); LEV=levels(12,[S(.46),S(.735),S(.78)]+hlev((0,1,S(W0),S(W1),.07)))
A={'BLACK':('TRAIN_WHITE',.025),'DOORRUB':('TRAIN_RED',.03),'LINE':('TRAIN_WHITE',.10),'CAB':('UNDER',1.6),'GREY':('CEILING',.55),'LGREY':('CEILING',.78)}
def groove(m,surf,h,d=.0032,w=.004,lev=(),**k): m.loft(surf,h,[(w,d),(-w,d)],'LINE',lev=lev or LEV,zone='ext',**k)
def endcap(m,f,dr,r,d,s0,holes,mat,ringmat=None,mats=None,inner=False,zone='ext',cov=2):
    """closes the body section. returns (levels, x where the side skin must stop as f(s))"""
    base=np.linspace(s0,SMAX,3000); n=Side(1).at(0*base,base,d-r)[0]; yin,zin=n[:,1],n[:,2]
    hl=[v for h in holes for v in hlev(h)]; ls=sorted(set(np.round([l for l in LEV if l>s0+.02]+[s0,SMAX]+[float(np.interp(v,yin,base)) for v in hl]+([S(1.41),S(1.40)] if ringmat else []),6)))
    ls=[a for i,a in enumerate(ls) if i==0 or a-ls[i-1]>1e-4]; ls=np.array(ls); Yi=np.interp(ls,base,yin); Zi=np.maximum(np.interp(ls,base,zin),0)
    zof=lambda y:float(np.interp(y,yin,np.maximum(zin,0)))
    fl=-1 if inner else 1
    for sg in(1,-1):
        O,N=Side(sg).at(0*ls,ls,d); fx=f(Zi*sg,Yi); rows=[];NR=[]
        for t in np.linspace(0,math.pi/2,cov+1):
            p=O-N*(r*(1-math.cos(t))); p=p.copy(); p[:,0]=fx-dr*r*(1-math.sin(t)); rows.append(p); NR.append((N*math.cos(t)+np.array([dr,0,0])*math.sin(t))*fl)
        rows,NR=np.array(rows),np.array(NR); uv=np.stack([np.broadcast_to(rows[...,2]/8+.4,rows.shape[:2]),np.broadcast_to(1-ls/SMAX,rows.shape[:2])],-1)
        if ringmat:
            k=int(np.argmin(abs(ls-S(1.405))))
            for a,b in((0,k+1),(k,len(ls))): m.grid(rows[:,a:b],ringmat((ls[a]+ls[b-1])/2),NR[:,a:b],uv[:,a:b],N=NR[:,a:b],zone=zone)
        else: m.grid(rows,mat,NR,uv,N=NR,zone=zone)
    c=Cap(f,dr*fl)
    lv=list(Yi); m.sheet(c,lv,lambda v:-zof(v),zof,holes,0,mat,mats=mats,zone=zone,sub=(-.78,-.42,.42,.78) if zone=='in' else ())
    g=lambda s:float(f(max(0,float(np.interp(s,base,zin))),float(np.interp(s,base,yin)))-dr*r)
    return c,g
def decal(m,sg,x0,x1,s0,s1,d,reg,nu=1,nv=1,mat='SIGNS',**k):
    """picture on the inner face of a side, reading correctly from inside"""
    u=np.linspace(0,1,nu+1);v=np.linspace(0,1,nv+1); X,Sg=np.meshgrid(x0+(x1-x0)*u,s0+(s1-s0)*v); P,N=Side(sg).at(X,Sg,d); U,Vv=np.meshgrid(u if sg<0 else 1-u,v); UV=np.stack([reg[0]+(reg[2]-reg[0])*U,reg[3]+(reg[1]-reg[3])*Vv],-1); m.grid(P,mat,-N,UV,N=-N,**k)
def seatrun(m,x0,x1,n,sg):
    sec=np.array([(.775,1.12),(.725,1.145),(.70,1.185),(.712,1.222),(.755,1.243),(.88,1.234),(1.06,1.208),(1.112,1.232),(1.132,1.34),(1.158,1.54),(1.168,1.60),(1.21,1.625)])
    sec[:,0]+=.005; t=np.gradient(sec,axis=0); sn=nz(np.stack([-t[:,1],t[:,0]],-1)); w=(x1-x0)/n; L=np.r_[0,np.cumsum(np.hypot(*np.diff(sec,axis=0).T))]
    for i in range(n):
        a,b=x0+i*w+.002,x0+(i+1)*w-.002; rows=[];U=[]
        for x,e in((a,.024),(a+.028,0),(b-.028,0),(b,.024)):
            q=sec-sn*e; rows.append(np.stack([0*L+x,q[:,1],sg*q[:,0]],-1)); U.append(np.stack([0*L+x*sg/.52,-L/.52],-1))
        ref=np.stack([0*L,sn[:,1],sg*sn[:,0]],-1); m.grid(rows,'SEAT',np.broadcast_to(ref,(4,)+ref.shape),np.array(U))
    bk=[3,5,6,7,8,10]; q=(sec-sn*.03)[bk]; m.grid([np.stack([0*q[:,0]+x,q[:,1],sg*q[:,0]],-1) for x in(x0,x1)],'RUBBER',np.broadcast_to(ref[bk],(2,len(q),3)),zone='fix')
    m.box(((x0+x1)/2,1.105,sg*.98),(x1-x0,.05,.40),'GREY',.001,hide=('+y',))
    k=max(2,round((x1-x0)/.35)); m.quad((x0 if sg<0 else x1,FL,sg*.80),((x1-x0)*(-sg),0,0),(0,.33,-sg*.02),'GREY',nu=k,nv=3)
    c=(x0+x1)/2; g=REG['grille']
    for q in([-.8,.8] if n>4 else [0]): m.quad((c+q+sg*.42,FL+.07,sg*.7935),(-sg*.84,0,0),(0,.16,-sg*.0097),'SIGNS',g,nu=2)
    for i in range(n+1):
        x=min(max(x0+i*w,x0+.03),x1-.03); m.box((x,1.445,sg*.955),(.046,.034,.33),'RUBBER',.012,hide=('-y','+z' if sg>0 else '-z')); m.box((x,1.34,sg*.83),(.022,.19,.022),'STEEL',.001,hide=('-y','+y'))
def screen(m,x,sg):
    a0,a1=.70,zi(1.2)
    for q in(-1,1): m.quad((x+q*.013,FL,sg*(a0 if q*sg>0 else a1)),(0,0,sg*(a1-a0)*(1 if q*sg>0 else -1)),(0,.80,0),'LGREY',nu=2,nv=4)
    y0,y1=1.60,2.27; m.quad((x,y0,sg*a0),(0,0,sg*(zi(1.75)-a0)),(0,y1-y0,0),'GLASS',zone='fix')
    m.tube([(x,y0-.01,sg*a0),(x,y0-.01,sg*(a1+.02))],.014,'POLE',6,False)
    m.tube([(x,y1-.10,sg*(a0+.003)),(x,y1-.03,sg*(a0+.02)),(x,y1,sg*(a0+.09)),(x,y1,sg*(zi(y1)+.01))],.012,'POLE',6,False)
    pole(m,x,sg*a0)
def pole(m,x,z):
    yt=yi(abs(z)); m.tube([(x,FL,z),(x,1.5,z),(x,yt+.005,z)],.0175,'POLE',8,False)
    m.lathe((x,yt+.004,z),(0,-1,0),[(.036,0),(.034,.014),(.018,.022)],'STEEL',8)
def strap(m,x,y,z,sg):
    m.tube([(x-.022,y,z),(x+.022,y,z)],.0225,'RUBBER',6,False); m.box((x,y-.075,z),(.026,.12,.006),'RUBBER',.001,hide=('-y','+y'))
    p=[(x+a,y-.13-b,z) for a,b in((-.022,0),(.022,0),(.05,.085),(-.05,.085),(-.022,0))]; m.tube(p,.0075,'RUBBER',4,False)
def bogie(m,xc):
    k=dict(zone='ext')
    for dx in(-1.0,1.0):
        x=xc+dx; m.tube([(x,.385,-.95),(x,.385,.95)],.06,'STEEL',10,**k)
        for sg in(-1,1):
            m.lathe((x,.385,sg*.7175),(0,0,sg),[(.05,.075),(.14,.07),(.17,.035),(.32,.045),(.385,.065),(.388,-.055),(.412,-.07)],'STEEL',12,**k)
            m.box((x,.40,sg*1.0),(.26,.24,.17),'UNDER',.02,**k); m.lathe((x,.40,sg*1.08),(0,0,sg),[(.09,0),(.085,.03),(0,.034)],'UNDER',10,**k)
    for sg in(-1,1):
        m.box((xc,.56,sg*1.0),(2.5,.13,.13),'UNDER',.001,**k); m.box((xc,.45,sg*1.0),(.9,.14,.12),'UNDER',.001,**k); m.tube([(xc-.32,.36,sg*1.08),(xc+.32,.60,sg*1.08)],.03,'STEEL',8,**k)
        m.box((xc,.17,sg*.7175),(.5,.07,.09),'UNDER',.01,**k)
    m.box((xc,.48,0),(.5,.22,1.9),'UNDER',.02,**k); m.box((xc-.52,.40,0),(.45,.36,.8),'UNDER',.04,**k); m.box((xc+.52,.40,0),(.45,.36,.8),'UNDER',.04,**k)
def car(cab):
    m=Mesh(); E=dict(zone='ext'); F=dict(zone='fix')
    fl=lambda x:(lambda z,y:x+0*np.asarray(z,float)*0+0*np.asarray(y,float))
    front=lambda z,y:-7.95+.10*(np.asarray(z)/1.28)**2+.21*np.maximum(np.asarray(y,float)-1.2,0)**2/(np.maximum(np.asarray(y,float)-1.2,0)+.2)
    EW=(-.21,.21,1.62,2.27,.07); CW=(-.27,.27,1.50,2.40,.07); SWs=[(.37,.97,1.50,2.24,.10),(-.97,-.37,1.50,2.24,.10)]
    cl,gl=(endcap(m,front,-1,.09,0,SKB,[CW]+SWs,None,ringmat=lambda s:'TRAIN_RED' if s<S(1.405) else 'TRAIN_WHITE',mats=lambda y:'TRAIN_RED' if y<1.40 else 'BLACK' if y<2.47 else 'TRAIN_WHITE',cov=4) if cab else endcap(m,fl(-HALF),-1,.04,0,SKB,[EW],'TRAIN_WHITE'))
    cr,gr=endcap(m,fl(HALF),1,.04,0,SKB,[EW],'TRAIN_WHITE')
    wins=WIN+[(6.35,7.60)]+([(-7.22,-6.76)] if cab else [(-7.60,-6.35)])
    WH=[(a,b,S(W0),S(W1),.07) for a,b in wins]; DH=[(c-h,c+h,SF,SD,0,.07) for c,h in DD]
    x_in0=BH if cab else -IN
    # inner ends
    ci=[]; f0=fl(BH if cab else -IN); a,gi=endcap(m,f0,-1,.10,-TI,SF,[EW],'CEILING',inner=True,zone='in',cov=3); ci.append(a); b,gj=endcap(m,fl(IN),1,.10,-TI,SF,[EW],'CEILING',inner=True,zone='in',cov=3); ci.append(b)
    for sg in(1,-1):
        sd=Side(sg,0)
        m.sheet(sd,[SKB,SBL]+[l for l in LEV if l>SKB+.02],gl,gr,DH+WH,0,None,mats=lambda s:'TRAIN_BLUE' if s<SBL else 'TRAIN_WHITE',**E)
        sub=list(np.arange(-7.7,7.8,.7))+[c+q*(h+.03) for c,h in DD for q in(-1,1)]
        inw=[h for h in WH if not cab or h[0]>BH]
        m.sheet(sd,[SF]+[l for l in LEV if l>SF+.02],gi,gj,DH+inw,-TI,'CEILING',sub=sub,flip=-1)
        for h in WH:
            m.loft(sd,h,[(.029,0),(.022,.006),(0,.003),(0,-TI-.004),(.030,-TI-.0005)],'RUBBER',lev=LEV,**F)
            hv=sorted(set(hlev(h)+[l for l in LEV if h[2]<l<h[3]])); m.sheet(sd,hv,lambda v:h[0]+inset(h,v),lambda v:h[1]-inset(h,v),[],-.024,'GLASS',**F)
        for h,(c,w) in zip(DH,DD):
            m.loft(sd,h,[(.022,.001),(0,.007),(0,-TI-.007),(.038,-TI-.001)],None,mats=['RUBBER','STEEL','LGREY'],lev=LEV)
            m.box((c,FL-.004,sg*1.235),(2*w,.018,.11),'STEEL',.001,hide=('-y',))
            m.quad((c-w-.02 if sg>0 else c+w+.02,FL+.003,sg*1.18),((2*w+.04)*sg,0,0),(0,0,-sg*.12),'SIGNS',REG['yellow'] if w<.5 else REG['yellow'],nu=5 if w>.5 else 3)
            m.plate(sd,(c-.05,c+.05,SD+.035,SD+.06,.006),-TI,-TI-.012,'DOORLAMP',.003,sg=-1,**F); m.plate(sd,(c-.07,c+.07,SD+.024,SD+.071,.008),-TI,-TI-.005,'GREY',.002,sg=-1)
            m.plate(sd,(c-.045,c+.045,S(2.735)+.05,S(2.735)+.085,.008),0,.014,'DOORLAMP',.003,**F)
            if w>.5:
                s0=SD+.095; m.plate(sd,(c-.86,c+.86,s0-.008,s0+.123,.006),-TI,-TI-.006,'LGREY',.003,sg=-1); q=[(c-.85,c),(c,c+.85)]; 
                for (p0,p1),n in zip(q,('line_a','line_b') if sg<0 else ('line_b','line_a')): decal(m,sg,p0,p1,s0,s0+.116,-TI-.0075,REG[n],nu=2)
        # outside trims
        r0=-6.32 if cab else -7.7
        m.plate(sd,(-6.32,6.32,S(2.702),S(2.735),0),0,.052,'TRAIN_WHITE',.004,**E); m.plate(sd,(-6.32,6.32,S(.672),S(.692),0),0,.050,'STEEL',.003,**E)
        for x in(-3.52,3.52,-6.25,6.25):
            for a,b in((SBL,S(2.70)),) : m.sheet(sd,[a]+[l for l in LEV if a<l<b]+[b],lambda v:x-.003,lambda v:x+.003,[],.0032,'LINE',**E) if x else None
        for y,(a,b) in((1.52,(-1.74,1.74)),(1.52,(3.46,5.34)),(1.52,(-5.34,-3.46)),(1.52,(6.16,7.88)),(1.52,(-7.6 if cab else -7.88,-6.16))): m.sheet(sd,[S(y),S(y)+.006],lambda v:a,lambda v:b,[],.0032,'LINE',**E)
        for z in(.30,.56): m.plate(sd,(-7.45 if cab else -7.8,7.8,SZ(z),SZ(z)+.028,0),0,.012,'TRAIN_WHITE',.004,**E)
        for x in(-6.9,-4.6,-2.3,0,2.3,4.6,6.9):
            if not cab or x>-6: s0=S(2.775); m.sheet(sd,[s0]+[l for l in LEV if l>s0+.01],lambda v:x-.03,lambda v:x+.03,[],.004,'TRAIN_WHITE',**E)
        m.sheet(sd,[SKB,S(.70)],lambda v:-7.7,lambda v:7.9,[],-.03,'UNDER',flip=-1,**E); m.grid([[(x,.46,sg*1.218),(x,.46,sg*1.185)] for x in(-7.7,7.9)],'UNDER',(0,-1,0),**E)
        m.plate(sd,(-.09,.09,S(2.40),S(2.45),.012),0,.02,'STEEL',.004,**E); m.plate(sd,(-.07,.07,S(2.408),S(2.442),.01),.02,.032,'DOORLAMP',.004,**F)
        # light strips, coving joints, adverts, straps, seats
        sl=SZ(.50); X0,X1=(BH+.16 if cab else -7.70),7.70
        m.plate(sd,(X0,X1,sl-.075,sl+.075,.01),-TI,-TI-.010,'LGREY',.004,sg=-1); m.plate(sd,(X0+.02,X1-.02,sl-.05,sl+.05,.01),-TI-.008,-TI-.026,'GLOW',.012,sg=-1,lev=[sl],**F)
        m.sheet(sd,[S(2.30)-.004,S(2.30)+.004],lambda v:X0,lambda v:X1,DH,-TI-.002,'GREY',flip=-1)
        bays=[(-1.77,1.77,6),(3.43,5.375,3),(-5.375,-3.43,3),(6.125,IN-.02,3)]+([] if cab else [(-IN+.02,-6.125,3)]); ad=0 if sg>0 else 3
        for a,b,n in bays:
            end=abs(a)>6 or abs(b)>6; lo=a+(.06 if a!=-IN+.02 else 0); hi=b-(.06 if b!=IN-.02 else 0); seatrun(m,lo+.02,hi-.02,n,sg)
            for x,q in((lo,a!=-IN+.02),(hi,b!=IN-.02)):
                if q: screen(m,x,sg)
            if n>4: pole(m,0,sg*.69)
            else: pass
            yr=2.545; m.tube([(lo,yr,sg*.70),(hi,yr,sg*.70)],.016,'POLE',8,False)
            if end: q=hi if hi>7 else lo; m.lathe((q,yr,sg*.70),(-1 if q>0 else 1,0,0),[(.04,0),(.04,.012),(.018,.022)],'STEEL',10)
            for i in range(n*2//3):
                x=lo+(hi-lo)*(i+.5)/(n*2//3); strap(m,x,yr,sg*.70,sg)
            s0=S(2.30)+.018; H=.205; wd=H*340/150; k=6 if n>4 else 3; g=((hi-lo)-k*wd)/(k+1)
            for a0,a1 in((s0-.016,s0+.002),(s0+H-.002,s0+H+.016)): m.plate(sd,(lo+.03,hi-.03,a0,a1,0),-TI,-TI-.007,'STEEL',.002,sg=-1)
            for i in range(k):
                x=lo+g+wd/2+i*(wd+g); decal(m,sg,x-wd/2,x+wd/2,s0,s0+H,-TI-.0045,REG[f'ad{ad*5%8}'],nv=2); ad+=1
        for c,w in DD[1:3]:
            for q in(-1,1): x=c+q*(w+.13); m.plate(sd,(x-.05,x+.05,S(1.92),S(1.92)+.1,.004),-TI,-TI-.003,'LGREY',.001,sg=-1); decal(m,sg,x-.047,x+.047,S(1.92)+.003,S(1.92)+.097,-TI-.0045,REG['doors'])
        for q in(-1,1):
            x=q*5.255; decal(m,sg,x-.075,x+.075,S(1.92),S(1.92)+.072,-TI-.003,REG['prio'])
        if cab:
            m.sheet(sd,[SF]+[l for l in LEV if l>SF+.02],lambda s:gl(s)+.0,lambda s:BH-.05,[h for h in WH if h[0]<BH],-TI,'CAB',flip=-1,**E)
            groove(m,sd,(-7.32,-6.66,S(.80),S(2.45),.05),lev=LEV); 
            for x in(-7.42,-6.56): p=[sd.at(x,S(y),d)[0] for y,d in((1.02,0),(1.05,.05),(1.55,.055),(1.95,.05),(1.98,0))]; m.tube(p,.012,'STEEL',8,**E)
            m.box((-6.75,1.30,sg*1.283),(.10,.03,.02),'STEEL',.004,**E)
    # floor, underside
    xs=list(np.arange(math.ceil(x_in0/.4)*.4,IN,.4)); xs=[x_in0]+[x for x in xs if x>x_in0+.05]+[IN]; zs=[-1.215,-1.02,-.78,-.42,0,.42,.78,1.02,1.215]
    m.grid([[(x,FL,z) for z in zs] for x in xs],'FLOOR',(0,1,0),np.array([[(x/.4,z/.4) for z in zs] for x in xs]))
    m.grid([[(x,.70,z) for z in(-1.2,0,1.2)] for x in np.linspace(-7.6,7.9,9)],'UNDER',(0,-1,0),**E)
    # ceiling vents
    yc=yi(.19)-.004
    for x in(-5.75,-2.6,0,2.6,5.75): m.box((x,yc,0),(1.10,.02,.36),'LGREY',.006,hide=('+y',)); [m.quad((x+q-.25,yc-.0115,-.15),(.5,0,0),(0,0,.30),'SIGNS',REG['grille']) for q in(-.265,.265)]
    # end walls
    for c,dr,xx in((ci[0],-1,x_in0),(ci[1],1,IN)):
        m.loft(c,(-.34,.34,FL+.01,2.50,.05),[(.022,0),(.010,.010),(-.010,0)],'STEEL'); m.box((xx-dr*.02,1.62-.42,.27*dr),(.03,.14,.03),'STEEL',.006); m.tube([(xx-dr*.0,1.2,.27*dr),(xx-dr*.05,1.2,.27*dr),(xx-dr*.05,1.2,.17*dr)],.009,'STEEL',8)
        m.loft(c,EW,[(.028,0),(.022,.007),(0,.007),(0,-.078)],'RUBBER',**F)
        # reading direction from inside: u grows with z*dr
        def pic(z0,z1,y0,y1,n): 
            m.box((xx,(y0+y1)/2,(z0+z1)/2),(.024,y1-y0+.02,z1-z0+.02),'LGREY',.004); m.quad((xx-dr*.0135,y0,z0 if dr>0 else z1),(0,0,(z1-z0)*dr),(0,y1-y0,0),'SIGNS',REG[n])
        pic(.45*1,.63,1.75,1.93,'alarm'); m.box((xx-dr*.03,1.795,.54),(.03,.02,.12),'POLE',.006); pic(-.88,-.43,1.78,1.98,'ad5' if dr>0 else 'ad7')
        m.sheet(c,[EW[2]]+hlev(EW)+[EW[3]],lambda v:EW[0]+inset(EW,v),lambda v:EW[1]-inset(EW,v),[],-.03,'GLASS',**F)
    for c,dr in((cr,1),)+(() if cab else((cl,-1),)):
        m.loft(c,EW,[(.028,0),(.022,.006),(0,.006),(0,-.002)],'RUBBER',**F); groove(m,c,(-.36,.36,.80,2.46,.05)); m.box((dr*(HALF+.02),.72,0),(.10,.05,.7),'STEEL',.008,**E)
        for z in(-.5,.5): m.tube([(dr*HALF,.62,z),(dr*(HALF+.08),.50,z*.9),(dr*(HALF+.16),.47,z*.86)],.028,'RUBBER',8,**F)
        m.box((dr*(HALF+.02),.52,0),(.28,.16,.20),'STEEL',.02,**E)
    if cab:
        sc=[CW]+SWs
        fi=lambda z,y:front(z,y)+.07
        endcap(m,fi,-1,.05,-TI,SF,sc,'CAB',inner=True,cov=2)
        for h in sc:
            m.loft(cl,h,[(.030,0),(.025,.007),(.004,.007),(0,0),(0,-.07)],'RUBBER',**F); hv=[h[2]]+hlev(h)+[1.7,1.9,2.1,h[3]]; m.sheet(cl,hv,lambda v:h[0]+inset(h,v),lambda v:h[1]-inset(h,v),[],-.018,'GLASS',sub=[-.8,-.65,-.5,-.15,0,.15,.5,.65,.8],**F)
        groove(m,cl,(-.325,.325,.80,2.44,.05),lev=[1.0,1.2,1.4,1.6,1.8,2,2.2])
        def fr(z,y,d): return cl.at(np.array(z),np.array(y),d)[0]
        # destination panel
        z=np.linspace(-.24,.24,5); zz,yy=np.meshgrid(z,[2.488,2.560]); P,N=cl.at(zz,yy,.004); r=REG['dest']; UV=np.stack([r[0]+(zz/.48+.5)*(r[2]-r[0]),np.where(yy<2.5,r[3],r[1])],-1); m.grid(P,'SIGNS',N,UV,N=N,**F)
        m.loft(cl,(-.25,.25,2.480,2.568,.01),[(.012,0),(.008,.010),(0,.010),(-.004,.002)],'RUBBER',**F)
        for q in(-1,1):
            h=(min(q*.62,q*1.0),max(q*.62,q*1.0),.935,1.115,.05); m.plate(cl,h,0,.016,'RUBBER',.006,sg=1,**F)
            for z0,r0 in((.90,.068),(.72,.052)):
                p,n=cl.at(np.array(q*z0),np.array(1.025),.016); m.lathe(p,n,[(r0+.012,0),(r0+.010,.014),(r0,.016),(r0-.002,.004)],'STEEL',18,**E); m.lathe(p,n,[(r0,.004),(r0*.6,.009),(0,.011)],'STEEL',18,col=(.45,.45,.48),**F)
            m.tube([fr(q*.42,.95,0),fr(q*.42,.96,.05),fr(q*.42,1.15,.055),fr(q*.42,1.34,.05),fr(q*.42,1.35,0)],.012,'STEEL',8,**E)
            m.tube([fr(q*.88,1.46,.012),fr(q*.80,1.62,.022),fr(q*.60,2.02,.016)],.007,'RUBBER',6,**F); m.tube([fr(q*.50,1.80,.012),fr(q*.70,2.24,.012)],.006,'RUBBER',6,**F)
            m.box((-7.86,.60,q*.80),(.16,.10,.34),'STEEL',.015,**E)
            m.tube([fr(q*.30,.70,-.02),fr(q*.33,.58,.09),fr(q*.42,.52,.10),fr(q*.52,.66,-.02)],.022,'RUBBER',8,**F)
        m.tube([fr(.08,1.46,.012),fr(.02,1.75,.02),fr(-.10,2.1,.016)],.007,'RUBBER',6,**F)
        m.box((-7.98,.50,0),(.46,.20,.24),'STEEL',.03,**E); m.box((-8.16,.50,0),(.08,.28,.34),'STEEL',.03,**E); m.box((-8.03,.35,0),(.24,.07,.16),'UNDER',.01,**E); m.box((-7.75,.48,0),(.3,.30,2.1),'UNDER',.03,**E)
        # cab interior
        m.quad((-7.85,FL,-1.2),(1.4,0,0),(0,0,2.4),'CAB',**E); m.sheet(Cap(fl(BH-.05),-1),[FL,1.4,1.62,1.9,2.27,2.5,2.62,2.72,2.78],lambda v:-zi(v),lambda v:zi(v),[EW],0,'CAB',**E)
        m.box((-7.44,1.22,0),(.42,.30,2.2),'CAB',.05,**E); m.box((-7.40,1.42,.55),(.36,.12,.95),'UNDER',.04,**E); m.box((-6.85,1.18,.55),(.44,.10,.44),'CAB',.04,**E); m.box((-6.66,1.55,.55),(.09,.66,.42),'CAB',.04,**E); m.box((-6.85,.95,.55),(.12,.36,.12),'STEEL',.01,**E)
        m.box((-6.60,1.4,-.75),(.24,1.2,.6),'CAB',.02,**E)
    for x in(-5.0,5.0): bogie(m,x)
    for x,z,sx,sy,sz in((-2.5,.72,1.5,.38,.62),(-.8,.76,1.3,.30,.55),(1.0,.72,1.7,.40,.62),(2.75,.76,1.1,.28,.52),(-2.2,-.74,1.9,.40,.60),(0,-.76,1.6,.32,.55),(2.2,-.72,2.0,.38,.62)):
        m.box((x,.69-sy/2,z),(sx,sy,sz),'UNDER',.001,**E); s=np.sign(z); [m.box((x+q*sx/4,.69-sy/2,z+s*sz/2),(sx/2-.08,sy-.08,.02),'UNDER',.001,col=(1.5,1.5,1.5),**E) for q in(-1,1)]
    for z in(-.25,.25): m.tube([(-3.7,.64,z),(3.7,.64,z)],.03,'STEEL',6,**E)
    return m
def leaf(kind,sg=-1):
    """kind 'a' (left of a pair on the L side, meeting edge at +x) or 's' single. origin: leaf centre, floor level"""
    m=Mesh(); sd=Side(sg); w=.4275 if kind=='a' else .405; h=(-w,w,S(.715),S(2.695),.012,.03); E=dict(zone='ext')
    ww=.275 if kind=='a' else .245; W=(-ww,ww,S(1.50),S(2.33),.09); lv=levels(17,[S(.715)]+hlev(W),.006)
    m.plate(sd,h,.012,.044,'TRAIN_RED',.005,[W],lv,edge='DOORRUB',**E); g=(h[0],h[1],h[2],h[3],.012,.03)
    m.sheet(sd,sorted(set([g[2]]+hlev(g)+[l for l in lv if g[2]<l<g[3]])),lambda v:g[0]+inset(g,v),lambda v:g[1]-inset(g,v),[W],.012,'TRAIN_RED',flip=-1)
    m.loft(sd,W,[(.026,.044),(.004,.050),(0,.010),(.026,.0118)],'DOORRUB',lev=lv,zone='fix')
    hv=sorted(set(hlev(W)+[l for l in lv if W[2]<l<W[3]])); m.sheet(sd,hv,lambda v:W[0]+inset(W,v),lambda v:W[1]-inset(W,v),[],.028,'GLASS',zone='fix')
    s0,s1=S(.74),S(2.66)
    for e in((w-.026,w-.002),) if kind=='a' else((-w+.002,-w+.02),(w-.02,w-.002)): m.sheet(sd,[s0]+[l for l in lv if s0<l<s1]+[s1],lambda v:e[0],lambda v:e[1],[],.0462,'DOORRUB',zone='fix'); m.sheet(sd,[s0]+[l for l in lv if s0<l<s1]+[s1],lambda v:e[0],lambda v:e[1],[],.0098,'DOORRUB',flip=-1,zone='fix')
    return m
def finish(m):
    m.done()
    for k,(t,c) in A.items():
        q=m.M==k; v=np.unique(m.T[q]) if q.any() else []; m.C[v]*=c; m.M[q]=t
    return m
# ---------------- light baking: two-pass gather by ray casting
ALB={'CEILING':.75,'FLOOR':.10,'SEAT':.10,'POLE':.30,'TRAIN_RED':.18,'TRAIN_WHITE':.6,'STEEL':.4,'SIGNS':.5,'RUBBER':.04,'GLOW':.8,'UNDER':.08,'TRAIN_BLUE':.1,'DOORLAMP':.4}
def bake(m,others,name,rays=160):
    """m + list of (mesh, offset, rot180) occluders; fills m.C"""
    if QUICK or (ONLY and name not in ONLY): return stale(m,name)
    raw=np.ones(len(m.P)); Ps=[m.P];Ts=[];Ms=[]; keep=(m.M!='GLASS'); Ts.append(m.T[keep]);Ms.append(m.M[keep]); k=len(m.P)
    for o,off,rot in others: q=o.P*(np.array([-1,1,-1]) if rot else 1)+off; g=o.M!='GLASS'; Ps.append(q);Ts.append(o.T[g]+k);Ms.append(o.M[g]); k+=len(q)
    P=np.concatenate(Ps);T=np.concatenate(Ts);M=np.concatenate(Ms); bv=BVHTree.FromPolygons([tuple(p) for p in P],[tuple(map(int,t)) for t in T],all_triangles=True)
    alb=np.array([ALB[x] for x in M]); glow=M=='GLOW'
    # sample points: nudge every vertex into its triangles
    cen=np.zeros_like(m.P); cnt=np.zeros(len(m.P)); tc=m.P[m.T].mean(1)
    for i in range(3): np.add.at(cen,m.T[:,i],tc); np.add.at(cnt,m.T[:,i],1)
    d=cen/np.maximum(cnt,1)[:,None]-m.P; l=np.linalg.norm(d,axis=1,keepdims=True); org=m.P+d/np.maximum(l,1e-9)*np.minimum(l*.3,.03)+m.N*.004
    def gather(sel,fn,nr):
        ii=np.arange(nr)+.5; r=np.sqrt(ii/nr); ph=ii*2.399963; loc=np.stack([r*np.cos(ph),r*np.sin(ph),np.sqrt(1-ii/nr)],-1)
        key={}; out=np.zeros(len(sel))
        for a,i in enumerate(sel):
            k=tuple(np.round(m.P[i],3))+tuple(np.round(m.N[i],1)); 
            if k in key: out[a]=key[k]; continue
            n=m.N[i]; u=np.cross(n,(0,1,0) if abs(n[1])<.9 else (1,0,0)); u/=np.linalg.norm(u); w=np.cross(n,u); t=0.; c,s=math.cos(t),math.sin(t); D=(loc[:,:1]*c-loc[:,1:2]*s)*u+(loc[:,:1]*s+loc[:,1:2]*c)*w+loc[:,2:]*n; o=Vector(org[i]); tot=0
            for q in D: h=bv.ray_cast(o,Vector(q),30); tot+=fn(h[2],h[3],q)
            out[a]=key[k]=tot/nr
        return out
    inn=np.where(m.Z=='in')[0]; ex=np.where(m.Z=='ext')[0]
    if len(inn):
        nv=len(m.P); E=np.zeros(len(P)); SK=.55
        f1=lambda j,t,q:(SK if q[1]>-.2 else .2) if j is None else (7. if glow[j] else .10*alb[j]/.75)
        e1=gather(inn,f1,56); E[inn]=e1; Et=np.zeros(len(T)); Et=E[np.minimum(T,nv-1)].mean(1)*(T.max(1)<nv); Et[T.max(1)>=nv]=np.median(e1); Et=Et*alb; Et[glow]=7.
        f2=lambda j,t,q:(SK if q[1]>-.2 else .2) if j is None else Et[j]*(1. if glow[j] else min(1,.35+t*1.3))
        e2=gather(inn,f2,rays); ref=np.percentile(e2[m.N[inn][:,1]>.9],85) if m.N[inn][:,1].max()>.9 else 1.0
        print('  ref',round(float(ref),3),'pct',np.round(np.percentile(e2,[5,25,50,75,95]),2)); m.e2=e2; m.inn=inn
        raw[inn]=e2; c=curve(e2,m.N[inn],m.P[inn]); m.C[inn]*=c[:,None]*np.array([1,.99,.97])**(1-c[:,None]*.5)
    if len(ex):
        g=lambda j,t,q:(1. if q[1]>-.05 else .30) if j is None else .12+.3*min(1,t/3)
        e=gather(ex,g,72); raw[ex]=e; m.C[ex]*=(np.clip(e*1.06,0,1)**1.15)[:,None]
    np.savez('/tmp/bake_'+name,P=m.P,N=m.N,Z=m.Z,raw=raw)
def stale(m,name):
    from scipy.spatial import cKDTree
    d=np.load('/tmp/bake_'+name+'.npz')
    for z in('in','ext'):
        a,b=np.where(d['Z']==z)[0],np.where(m.Z==z)[0]
        if len(a) and len(b):
            e=d['raw'][a][cKDTree(np.c_[d['P'][a],d['N'][a]*.3]).query(np.c_[m.P[b],m.N[b]*.3])[1]]; c=curve(e,m.N[b],m.P[b]) if z=='in' else np.clip(e*1.06,0,1)**1.15; m.C[b]*=c[:,None]*(np.array([1,.99,.97])**(1-c[:,None]*.5) if z=='in' else 1)
REF,LOW=.36,.06
def curve(e,N,P): return np.clip((e*(1+1.1*np.clip(-N[:,1],0,1))/REF)**.72,LOW,1.)
# ---------------- write glb
MATS={ # name:(rgb linear, metal, rough, tex, normal, emissive)
'TRAIN_WHITE':((.80,.81,.81),0,.34,'paint',None,None),'TRAIN_RED':((.50,.018,.022),0,.30,'paint',None,None),'TRAIN_BLUE':((.018,.045,.24),0,.36,'paint',None,None),
'GLASS':((.030,.036,.036),0,.04,None,None,None),'FLOOR':((1,1,1),0,.62,'floor','floor_n',None),'SEAT':((1,1,1),0,.93,'seat','seat_n',None),'POLE':((.50,.024,.018),0,.34,None,None,None),
'CEILING':((.82,.82,.79),0,.45,None,None,(.05,.049,.046)),'GLOW':((1,1,1),0,.6,None,None,(1,.965,.88)),'RUBBER':((.016,.016,.017),0,.62,None,None,None),'STEEL':((.58,.58,.57),.55,.40,None,None,None),
'UNDER':((.10,.095,.09),.1,.85,'under',None,None),'SIGNS':((1,1,1),0,.38,'signs',None,None),'DOORLAMP':((.85,.28,.03),0,.35,None,None,(.0,.0,.0)),
'HEAD_L':((1,1,1),0,.2,'lamp',None,(1,1,1)),'HEAD_R':((1,1,1),0,.2,'lamp',None,(1,1,1))}
class GLB:
    def __init__(s): s.b=bytearray();s.j=dict(asset=dict(version='2.0',generator='gw train kit'),scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],accessors=[],bufferViews=[]);s.tris=[]; s.tx={}
    def view(s,d,t=None):
        while len(s.b)%4: s.b.append(0)
        v=dict(buffer=0,byteOffset=len(s.b),byteLength=len(d)); 
        if t: v['target']=t
        s.b+=d; s.j['bufferViews'].append(v); return len(s.j['bufferViews'])-1
    def tex(s,n):
        if n not in s.tx: i=s.view(open(TX+n+'.jpg','rb').read()); s.j['images'].append(dict(name=n,mimeType='image/jpeg',bufferView=i)); s.j['textures'].append(dict(source=len(s.j['images'])-1,sampler=0)); s.tx[n]=len(s.j['textures'])-1
        return dict(index=s.tx[n])
    def mats(s):
        for n,(c,me,ro,t,nm,em) in MATS.items():
            d=dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*c,.30 if n=='GLASS' else 1],metallicFactor=me,roughnessFactor=ro))
            if t: d['pbrMetallicRoughness']['baseColorTexture']=s.tex(t)
            if nm: d['normalTexture']=dict(s.tex(nm),scale=.8)
            if em: d['emissiveFactor']=list(em)
            if n[:4]=='HEAD': d['emissiveTexture']=s.tex('lamp')
            if n=='GLASS': d['alphaMode']='BLEND'; d['doubleSided']=True
            s.j['materials'].append(d)
    def acc(s,a,ct,ty,t,mm=False,norm=False):
        d=dict(bufferView=s.view(a.tobytes(),t),componentType=ct,count=len(a),type=ty)
        if mm: d['min'],d['max']=a.min(0).tolist(),a.max(0).tolist()
        if norm: d['normalized']=True
        s.j['accessors'].append(d); return len(s.j['accessors'])-1
    def mesh(s,name,m):
        pr=[]; names=list(MATS)
        for n in names:
            t=m.T[m.M==n]
            if not len(t): continue
            w,inv=np.unique(t,return_inverse=True); dat=np.concatenate([m.P[w].round(5),m.N[w].round(3),m.UV[w].round(5),m.C[w].round(3)],1); u,i2=np.unique(dat,axis=0,return_inverse=True); i=i2.reshape(-1)[inv.reshape(-1)]; u=u.astype(np.float32)
            col=np.c_[(u[:,8:11].clip(0,1)*255).round(),np.full(len(u),255)].astype(np.uint8); nn=nz(u[:,3:6]).astype(np.float32)
            pr.append(dict(attributes=dict(POSITION=s.acc(u[:,:3].copy(),5126,'VEC3',34962,True),NORMAL=s.acc(nn,5126,'VEC3',34962),TEXCOORD_0=s.acc(u[:,6:8].copy(),5126,'VEC2',34962),COLOR_0=s.acc(col,5121,'VEC4',34962,norm=True)),indices=s.acc(i.astype(np.uint16 if len(u)<65535 else np.uint32),5123 if len(u)<65535 else 5125,'SCALAR',34963),material=names.index(n)))
        s.j['meshes'].append(dict(name=name,primitives=pr)); s.tris.append(len(m.T)); return len(s.j['meshes'])-1
    def node(s,name,mesh,t,rot=False):
        d=dict(name=name,mesh=mesh,translation=[round(float(x),5) for x in t]); 
        if rot: d['rotation']=[0,1,0,0]
        s.j['nodes'].append(d); s.j['scenes'][0]['nodes'].append(len(s.j['nodes'])-1)
    def save(s,p):
        s.j['buffers']=[dict(byteLength=len(s.b))]; j=json.dumps(s.j,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); b=bytes(s.b)+b'\0'*(-len(s.b)%4)
        open(p,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b); return 28+len(j)+len(b)
if __name__=='__main__':
    t0=time.time(); cab,mid=finish(car(True)),finish(car(False)); la,ls_=finish(leaf('a')),finish(leaf('s')); print('tris cab',len(cab.T),'mid',len(mid.T),'leaf',len(la.T),len(ls_.T),round(time.time()-t0,1),'s')
    if 'stat' in sys.argv:
        for m in(cab,mid): print({n:int((m.M==n).sum()) for n in MATS})
    # leaves: local x of leaf centre per doorway. (mesh, x, rot180)
    # a pair on the L side is mesh A + mesh B; on the R side it is the same two turned by 180 deg, so B needs its own mirrored mesh
    lb=Mesh(); lb.P=la.P*[-1,1,1]; lb.N=la.N*[-1,1,1]; lb.UV=la.UV*[-1,1]; lb.C=la.C.copy(); lb.T=la.T[:,::-1].copy(); lb.M=la.M.copy(); lb.Z=la.Z.copy()
    LM={'a':la,'b':lb,'s':ls_}
    def place(c,h,sg):
        if h<.5: return [('a' if c>0 else 'b','s',c,sg>0)]
        return [('a','a',c-.4295,False),('b','b',c+.4295,False)] if sg<0 else [('a','b',c-.4295,True),('b','a',c+.4295,True)]
    occ=[(LM[k],np.array([x,0,0]),r) for c,h in DD for sg in(-1,1) for _,k,x,r in place(c,h,sg)]
    if 1:
        for n,m in(('mid',mid),('cab',cab)): bake(m,occ,n); print(n,round(time.time()-t0,1),'s',flush=True)
        for k,c in(('a',-2.6-.4295),('s',-5.75)):
            m=LM[k]; REF,LOW=.14,.28; m.P=m.P+[c,0,0]; bake(m,[(mid,np.zeros(3),False)]+[(q,o,r) for q,o,r in occ if q is not m],k); m.P=m.P-[c,0,0]
        lb.C=la.C.copy(); print('leaves',round(time.time()-t0,1),'s')
    G=GLB(); G.mats(); OZ=-1.285
    for m in LM.values(): m.P=m.P-[0,FL,OZ]
    mc,mm=G.mesh('car_cab',cab),G.mesh('car_mid',mid); LI={k:G.mesh('leaf_'+k,m) for k,m in LM.items()}; X=[-1.5*PITCH,-.5*PITCH,.5*PITCH,1.5*PITCH]
    for i,x in enumerate(X): G.node(f'car_{i}',mc if i in(0,3) else mm,(x,0,0),i==3)
    tris=2*(len(cab.T)+len(mid.T)); doors=[]
    for i,x in enumerate(X):
        for sg,sn in((-1,'L'),(1,'R')):
            for n,(c,h) in enumerate(DD):
                for d,k,lx,r in place(c,h,sg):
                    nm=f'door_{i}_{sn}_{n}_{d}'; G.node(nm,LI[k],(x+lx,FL,-OZ if r else OZ),r); tris+=len(LM[k].T); sl=(.83 if h>.5 else .78)*(-1 if d=='a' else 1); doors.append(dict(node=nm,car=i,side=sn,doorway=n,x=round(x+c,4),width=2*h,slide=sl))
    # lamps: lit lens discs in front of the dark ones
    cl=Cap(lambda z,y:-7.95+.10*(np.asarray(z)/1.28)**2+.21*np.maximum(np.asarray(y,float)-1.2,0)**2/(np.maximum(np.asarray(y,float)-1.2,0)+.2),-1)
    for e in 'LR':
        for nm,z0,r0,u in(('head',.90,.064,.25),('tail',.72,.049,.75)):
            m=Mesh()
            for q in(-1,1): p,n=cl.at(np.array(q*z0),np.array(1.025),.016); m.lathe(p,n,[(r0,.008),(r0*.6,.013),(0,.015)],'HEAD_'+e,18)
            m.done(); m.UV[:]=(u,.5); G.node(f'lamp_{nm}_{e}',G.mesh(f'lamp_{nm}_{e}',m),(X[0] if e=='L' else X[3],0,0),e=='R'); tris+=len(m.T)
    sz=G.save(OUT+'train.glb'); print('TRIS',tris,'bytes',sz,'nodes',len(G.j['nodes']),'mats',len(G.j['materials']),round(time.time()-t0,1),'s')
    # ---------------- meta
    cars=[];walk=[];sol=[];cen=[];seats=[]
    for i,x in enumerate(X):
        rot=i==3; cb=i in(0,3); f=-1 if rot else 1; bx=lambda a,b,c,d:dict(zip(('x0','x1','z0','z1'),[round(v,3) for v in(x+min(a*f,b*f),x+max(a*f,b*f),min(c*f,d*f),max(c*f,d*f))])); xa=BH if cb else -IN; xx=[x+xa*f,x+IN*f]
        cars.append(dict(x0=round(x-HALF,3),x1=round(x+HALF,3),inside_x0=round(min(xx),3),inside_x1=round(max(xx),3)))
        walk.append([bx(xa,IN,-.70,.70)]+[bx(c-h,c+h,-1.31,1.31) for c,h in DD]+([bx(BH,-6.125,-1.2,1.2)] if cb else []))
        cen.append([bx(xa+.25,IN-.25,-.42,.42)]+[bx(c-h+.25,c+h-.25,-1.6,1.6) for c,h in DD])
        q=[]
        for s in(-1,1):
            for a,b in[(-1.725,1.725),(3.475,5.33),(-5.33,-3.475),(6.17,IN)]+([] if cb else [(-IN,-6.17)]): q.append(dict(bx(a,b,s*.68,s*1.31),kind='seat'))
            # wall between doorways, so nobody leaves through the body side
            e=[xa]+[v for c,h in DD for v in(c-h,c+h)]+[IN]
            for a,b in zip(e[::2],e[1::2]): q.append(dict(bx(a,b,s*1.20,s*1.31),kind='wall'))
        q.append(dict(bx(IN,HALF,-1.31,1.31),kind='end')); q.append(dict(bx(-HALF,xa,-1.31,1.31),kind='cab' if cb else 'end')); sol.append(q)
        for lx,s in((0.28,1),(-.85,-1),(4.4,-1),(-4.4,1)): seats.append(dict(car=i,x=round(x+lx*f,3),y=1.24,z=round(s*f*.93,3),facing=[0,0,-s*f],eye=1.98))
    json.dump(dict(units='m, glTF axes, origin at train centre on rail top',floor=FL,cars=cars,doors=doors,walk=walk,walk_centre=cen,solids=sol,seats=seats,lamps=dict(L=dict(head='lamp_head_L',tail='lamp_tail_L'),R=dict(head='lamp_head_R',tail='lamp_tail_R')),notes='walk = floor area; walk_centre = where the centre of a 0.25 m radius player may be; slide = x offset of the leaf node when fully open'),open(OUT+'meta.json','w'),indent=1)
