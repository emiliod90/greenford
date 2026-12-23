# ---------- inside the station (layout from the street map's own paths, stairs and lift) ----------
reg2=json.load(open(HERE+'reg2.json')); FLOORS=[]; GATES=[]; ESC={}
def sg(f,b,u0,u1,w0,w1,d,name,back=True):
    b.poly(f.q(u0,u1,w0,w1,d),'signs2',[(reg2[name][0],reg2[name][1]),(reg2[name][2],reg2[name][1]),(reg2[name][2],reg2[name][3]),(reg2[name][0],reg2[name][3])])
def frame(f,u0,u1,w0,w1,name,d=0,fr=.04,mat='steel'): f.box(S,u0-fr,u1+fr,w0-fr,w1+fr,d,d+.035,mat); sg(f,S,u0,u1,w0,w1,d+.04,name)
def hang(c,w,h,name,axis='x',both=None,mat='white',rod=None):
    """hanging double-sided sign centred at c (x,y,z bottom)"""
    x,y,z=c
    if axis=='x': S.box((x,y,z),(w,.07,h),mat); A,B_=Face((x-w/2,y-.037),(x+w/2,y-.037)),Face((x+w/2,y+.037),(x-w/2,y+.037))
    else: S.box((x,y,z),(.07,w,h),mat); A,B_=Face((x+.037,y-w/2),(x+.037,y+w/2)),Face((x-.037,y+w/2),(x-.037,y-w/2))
    sg(A,S,.02,w-.02,z+.02,z+h-.02,.002,name); sg(B_,S,.02,w-.02,z+.02,z+h-.02,.002,both or name)
    if rod:
        for s in(-.4,.4): p=(x+s*w,y) if axis=='x' else(x,y+s*w); S.box((p[0],p[1],z+h),(.025,.025,rod),'dark')
def cseg(a,b,z=(-1,8)): COLL.append(dict(p=[[round(a[0],2),round(a[1],2)],[round(b[0],2),round(b[1],2)]],z=z))
def cpath(p,z=(-1,8)): [cseg(a,b,z) for a,b in zip(p[:-1],p[1:])]
def cbox(x0,x1,y0,y1,z=(-1,8)): cpath([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)],z)
def caphole(b,outer,hole,z,mat,up=True):
    pts=outer+hole; T=tessellate_polygon([[Vector((*p,0)) for p in outer],[Vector((*p,0)) for p in hole]])
    for t in T:
        q=[(*pts[i],z) for i in t]; a=(Vector(q[1])-Vector(q[0])).cross(Vector(q[2])-Vector(q[0])).z
        if abs(a)<1e-9: continue
        if (a>0)!=up: q=q[::-1]
        b.poly(q,mat)
Hp=[(-17,-27.6),(-27.5,-27.3),(-31.6,-25.8),(-35.8,-23.8),(-38.4,-21.8),(-40.7,-19),(-41.9,-16),(-42.1,-14.4),(-33.6,-14.4),(-32.9,-16.4),(-31.2,-17.9),(-28.6,-18.5),(-26.2,-17.8),(-24.8,-16.4),(-17,-16.2)]
ZL=3.7; nH=len(Hp)
# floors
S.cap(Hp,K+.004,'floortile')
for y0,y1 in((-27.2,-24.2),(-20.4,-18.0)): S.poly([(-17,y0,K+.004),(nx,y0,K+.004),(nx,y1,K+.004),(-17,y1,K+.004)],'floortile')
FLOORS.append(dict(p=Hp,z=K)); FLOORS.append(dict(p=[(-17.2,-27.2),(nx+.4,-27.2),(nx+.4,-18),(-17.2,-18)],z=K))
def tiled(f,u0=0,u1=None,z1=ZL,z0=K):
    u1=f.L if u1 is None else u1; f.wall(S,z0,z1,'creamtile',u0=u0,u1=u1); f.box(S,u0,u1,z0,z0+.2,.0,.02,'black',skip='b')
for i in range(nH):
    a,b=Hp[i],Hp[(i+1)%nH]; f=Face(a,b)
    if i==7: # opening to the gates
        f.wall(S,3.3,6.1,'white'); continue
    if i==nH-1: # east side, two ways in from the street
        for y0,y1,z0 in((-16.2,-18.0,K),(-18.0,-20.4,3.36),(-20.4,-24.2,K),(-24.2,-27.2,3.36),(-27.2,-27.6,K)): (tiled if z0==K else(lambda f,u0,u1:f.wall(S,3.36,ZL,'creamtile',u0=u0,u1=u1)))(f,-16.2-y0,-16.2-y1)
        for y0,y1 in((-16.2,-18.0),(-20.4,-24.2),(-27.2,-27.6)): cseg((-17,y0),(-17,y1))
    else: tiled(f); cseg(a,b)
    f.box(S,0,f.L,ZL-.02,ZL+.1,-.05,.12,'white')
    m=.22; hole=(m,f.L-m,ZL+.3,5.75); f.wall(S,ZL,6.1,'white',[hole],.1)
    off=lambda p:(p[0]-f.n[0]*.22,p[1]-f.n[1]*.22); fo=Face(off(b),off(a)); fo.wall(S,ZL,6.35,'white',[(m,fo.L-m,ZL+.3,5.75)],.1)
    P.poly(f.q(hole[0],hole[1],hole[2],hole[3],-.11),'glassblock'); w=hole[1]-hole[0]; n=max(2,round(w/.33)); 
    for j in range(n+1): u=hole[0]+w*j/n; f.box(S,u-.022,u+.022,hole[2],hole[3],-.17,-.05,'white')
    for j in range(6): z=lerp(hole[2],hole[3],j/5); f.box(S,hole[0],hole[1],z-.022,z+.022,-.168,-.052,'white')
S.cap(Hp,6.1,'white',False)
cenH=(-29,-21); big=[(p[0]+(p[0]-cenH[0])/math.dist(p,cenH)*.55,p[1]+(p[1]-cenH[1])/math.dist(p,cenH)*.55) for p in Hp]; big[0]=(-16.6,-28); big[-1]=(-16.6,-15.8); S.wall(big+big[:1],6.33,6.6,'concrete',flip=True); S.cap(big,6.6,'concrete'); S.cap(big,6.33,'white',False)
for a,b in(((-20.5,-16.3),(-21,-27.5)),((-26.2,-17.8),(-27.0,-27.3)),((-28.6,-18.5),(-31.6,-25.8)),((-31.2,-17.9),(-38.4,-21.8)),((-32.9,-16.4),(-41.6,-16.6))):
    l=math.dist(a,b); S.box(((a[0]+b[0])/2,(a[1]+b[1])/2,5.72),(l,.34,.4),'white',rot=math.atan2(b[1]-a[1],b[0]-a[0]),skip='t')
for x,y,r in((-19,-22,1.57),(-19,-26,1.57),(-24,-25,1.57),(-24,-20,1.57),(-31.5,-23.6,1.0),(-39.5,-16,.1),(-29.2,-22.3,1.2),(-34.2,-20.6,.7),(-37.5,-17.6,.2)): S.box((x,y,5.98),(2.6,.22,.1),'white',rot=r); S.box((x,y,5.95),(2.5,.16,.03),'glow',rot=r)
# passages in from the street
S.poly([(-17,-24.2,K),(nx,-24.2,K),(nx,-24.2,3.36),(-17,-24.2,3.36)][::-1],'creamtile'); S.poly([(-17,-27.2,K),(nx,-27.2,K),(nx,-27.2,3.36),(-17,-27.2,3.36)],'creamtile'); S.poly([(-17,-18,K),(nx,-18,K),(nx,-18,3.36),(-17,-18,3.36)][::-1],'creamtile'); S.poly([(-17,-20.4,K),(nx,-20.4,K),(nx,-20.4,3.36),(-17,-20.4,3.36)],'creamtile')
for y in(-27.2,-24.2,-20.4,-18): cseg((-17,y),(nx,y))
cpath([(-14.0,-32.7),(-13.95,-27.5),(nx,-27.4),(nx,-27.2)]); cseg((nx,-24.2),(nx,-20.4)); cpath([(-28,-32.7),(-14.0,-32.7)]); cpath([(nx,-18)]+cs+[(-6.2,-14.7),(-6.1,-10.8)])
for y0,y1 in((-27.2,-24.2),(-20.4,-18.0)): S.box((-15.8,(y0+y1)/2,3.3),(.16,1.4,.05),'glow')
# drum wall: ticket machines, office door, notices
f=Face(Hp[11],Hp[12]); 
f=Face(Hp[10],Hp[11]); f.box(S,.35,1.35,K,2.25,0,.05,'wood'); f.box(S,.27,1.43,2.25,2.34,0,.07,'concrete'); f.box(S,.65,1.05,1.35,1.95,.05,.06,'glassdark'); frame(f,1.62,2.25,1.0,2.0,'times')
f=Face(Hp[9],Hp[10])
for u in(.25,1.25): f.box(S,u,u+.85,K,2.25,0,.10,'dark'); sg(f,S,u+.04,u+.81,.95,2.2,.105,'ticketm')
sg(f,S,.35,2.0,2.55,2.95,.03,'tickets'); f=Face(Hp[13],Hp[14]); 
for i,n in enumerate(('ad1','ad3','ad0','ad2')): frame(f,.7+i*1.75,1.75+i*1.75,1.0,2.55,n)
f=Face(Hp[12],Hp[13]); frame(f,.35,1.35,1.05,2.45,'ad2')
# outer wall: kiosk, line map, posters, door
f=Face(Hp[0],Hp[1]); f.box(S,1.2,4.6,K,1.0,0,.06,'dark'); f.box(S,1.2,4.6,2.45,2.95,0,.08,'dark'); sg(f,S,1.4,4.4,2.5,2.9,.085,'kiosk'); S.atlas(f.q(1.25,4.55,1.0,2.45,.03),'interior',reg['i']['6']); f.box(S,2.85,2.92,1.0,2.45,.03,.07,'dark')
frame(f,5.4,6.45,1.0,2.55,'ad0'); f.box(S,7.2,8.15,K,2.2,0,.05,'white'); f.box(S,7.12,8.23,2.2,2.28,0,.07,'steel'); frame(f,8.7,9.75,1.0,2.55,'ad3')
f=Face(Hp[1],Hp[2]); frame(f,.5,3.9,1.25,2.15,'linemap'); f=Face(Hp[2],Hp[3]); frame(f,.6,1.65,1.0,2.55,'ad1'); frame(f,2.2,2.85,1.1,2.05,'times'); f=Face(Hp[3],Hp[4]); frame(f,1.0,2.05,1.0,2.55,'ad2'); f=Face(Hp[4],Hp[5]); frame(f,1.2,2.25,1.0,2.55,'ad3')
f=Face(Hp[7],Hp[8]); sg(f,S,1.2,7.3,3.36,3.36+.80,.02,'trains')
P.cyl((-24.5,-26.9,K),.28,.95,'dark',14); P.cyl((-24.5,-26.9,K+.95),.3,.1,'black',14); cbox(-24.8,-24.2,-27.2,-26.6)
# gates and corridor
S.poly([(-42.1,-14.4,K+.004),(-33.6,-14.4,K+.004),(-33.6,-10.65,K+.004),(-42.1,-10.65,K+.004)],'floortile'); S.poly([(-42.1,-14.4,3.3),(-33.6,-14.4,3.3),(-33.6,-10.65,3.3),(-42.1,-10.65,3.3)][::-1],'white')
FLOORS.append(dict(p=[(-42.1,-14.6),(-33.6,-14.6),(-33.6,-10.4),(-42.1,-10.4)],z=K))
tiled(Face((-42.1,-14.4),(-42.1,-10.65)),z1=3.3); tiled(Face((-33.6,-10.65),(-33.6,-14.4)),z1=3.3); f=Face((-42.1,-10.72),(-33.6,-10.72)); f.wall(S,K,3.3,'creamtile',[(1.7,7.3,K,3.0)],.08); 
cpath([(-42.1,-14.4),(-42.1,-10.65),(-40.4,-10.65)]); cpath([(-33.6,-14.4),(-33.6,-10.65),(-34.8,-10.65)])
gx=[-41.95+i*1.17 for i in range(8)]
for i,x in enumerate(gx):
    S.box((x,-13.1,K),(.26,1.7,.98),'steel',top='dark'); S.box((x,-13.95,K+.98),(.2,.24,.05),'yellow'); S.box((x,-12.25,K+.98),(.2,.24,.05),'yellow'); S.box((x,-13.1,K),(.27,1.71,.1),'black'); cbox(x-.13,x+.13,-13.95,-12.25,(-1,3))
    if i<7: GATES.append([round(x+.13,3),-13.1,.91])
for x in(-39.9,-36): S.box((x,-12.0,3.24),(2.4,.2,.05),'glow')
S.box((gx[-1]+.42,-13.1,K),(.55,.12,1.05),'steel'); cseg((gx[-1],-13.1),(-33.6,-13.1),(-1,3))
# lobby under the tracks
LX0,LX1,LY0,LY1=-41.5,-30.0,-10.65,3.3
S.poly([(LX0,LY0,K+.004),(-8.9,LY0,K+.004),(-8.9,LY1,K+.004),(LX0,LY1,K+.004)] if 0 else [(LX0,LY0,K+.004),(LX1+.5,LY0,K+.004),(LX1+.5,LY1,K+.004),(LX0,LY1,K+.004)],'floortile'); S.poly([(LX0,LY0,3.3),(LX1,LY0,3.3),(LX1,LY1,3.3),(LX0,LY1,3.3)][::-1],'white')
FLOORS.append(dict(p=[(LX0,LY0-.3),(LX1+.6,LY0-.3),(LX1+.6,LY1),(LX0,LY1)],z=K))
tiled(Face((LX0,LY0),(LX0,LY1)),z1=3.3); tiled(Face((LX0,LY1),(LX1,LY1)),z1=3.3); f=Face((-34.7,LY0+.07),(LX0,LY0+.07)); f.wall(S,K,3.3,'creamtile',[(.1,5.7,K,3.0)],.08); g=Face((LX1,-4.9),(LX1,-8.6)); tiled(g,z1=3.3); tiled(Face((LX1,-8.6),(-34.7,-8.6)),z1=3.3); tiled(Face((-34.7,-8.6),(-34.7,LY0)),z1=3.3)
cpath([(-40.4,-10.65),(LX0,LY0),(LX0,LY1),(LX1,LY1),(LX1,2.9)]); cpath([(-34.8,-10.65),(-34.7,-8.6),(LX1,-8.6),(LX1,-4.9)])
f=Face((LX0,LY0),(LX0,LY1)); [frame(f,1.2+i*2.0,2.25+i*2.0,1.0,2.55,n) for i,n in enumerate(('ad3','ad0','ad2','ad1','ad3','ad0'))]; f=Face((LX0,LY1),(LX1,LY1)); frame(f,1.2,5.6,1.2,2.35,'linemap'); frame(f,6.4,7.05,1.1,2.05,'times'); frame(f,7.6,8.65,1.0,2.55,'ad2'); frame(g,.5,1.55,1.0,2.55,'ad1'); frame(g,2.1,3.15,1.0,2.55,'ad2')
for x in(-39.4,-35.4,-31.6):
    for y in(-7.6,-3,1.2): S.box((x,y,3.24),(.2,1.9,.05),'glow')
hang((-30.15,-1.2,2.62),4.4,.58,'trains','y',mat='white')
S.box((-40.9,-3.6,K),(.45,.45,1.35),'yellow'); S.box((-40.66,-3.6,1.1),(.03,.3,.3),'glow')
# shaft: lift, stairs, escalator
X0,X1,Z0,Z1=-29.5,-11.0,K,10.1; sl=(Z1-Z0)/(X1-X0); zl=lambda x:Z0+(min(max(x,X0),X1)-X0)*sl; YA,YB=-4.9,2.9
top=[(-30,4.4),(-20.5,10.6),(-20.5,12.55),(-8.9,12.55)]
for y,fl in((YA,0),(YB,1)):
    for (xa,za),(xb,zb) in zip(top[:1]+top[1:2],top[1:2]+[(-8.9,12.55)]) if 0 else (((-30,4.4),(-25.25,7.5)),((-25.25,7.5),(-20.5,10.6)),((-20.5,12.55),(-14.7,12.55)),((-14.7,12.55),(-8.9,12.55))):
        q=[(xa,y,K),(xb,y,K),(xb,y,zb),(xa,y,za)]; S.poly(q[::-1] if fl==0 else q,'whitetile')
    # posters following the slope, as in the photo
    for i in range(11):
        x=-28.2+i*1.5; z=zl(x)+1.55; q=[(x,y+(.03 if fl==0 else -.03),z),(x+.62,y+(.03 if fl==0 else -.03),z+.62*sl),(x+.62,y+(.03 if fl==0 else -.03),z+.62*sl+.95),(x,y+(.03 if fl==0 else -.03),z+.95)]; r=reg2[f'ad{(i*3+fl)%4}']; uv=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])]
        if fl==0: q=[q[1],q[0],q[3],q[2]]
        S.poly(q,'signs2',uv)
S.poly([(-30,YB,K),(-30,LY1,K),(-30,LY1,3.3),(-30,YB,3.3)][::-1],'creamtile'); S.poly([(-30,YA,3.3),(-30,YB,3.3),(-30,YB,4.4),(-30,YA,4.4)],'white')
S.poly([(-30,YA,4.4),(-20.5,YA,10.6),(-20.5,YB,10.6),(-30,YB,4.4)][::-1],'corrug'); S.poly([(-20.5,YA,10.6),(-20.5,YA,12.55),(-20.5,YB,12.55),(-20.5,YB,10.6)][::-1],'white')
for y0,y1 in((YA,-2.2),(-.2,YB)): S.poly([(-20.5,y0,12.55),(-8.9,y0,12.55),(-8.9,y1,12.55),(-20.5,y1,12.55)][::-1],'corrug')
P.poly([(-20.5,-2.2,12.7),(-8.9,-2.2,12.7),(-8.9,-.2,12.7),(-20.5,-.2,12.7)],'glassc')
for x in np.arange(-20.3,-8.9,1.9): S.box((x,-1,12.3),(.09,7.8,.12),'teal'); S.box((x,-1,11.75),(.07,7.8,.08),'teal'); [P.tube([(x,yy,11.8),(x,yy+.65,12.32),(x,yy+1.3,11.8)],.022,'teal',4) for yy in np.arange(YA,YB-.2,1.3)]
for x,z in((-27.5,5.75),(-24.6,7.65),(-21.9,9.4)): [S.box((x,y,z),(.24,1.5,.06),'glow',rot=0) for y in(-3.4,1.1)]
for x in(-18,-14,-10.2):
    for y in(-3.6,1.3): S.box((x,y,12.42),(1.4,.2,.05),'glow')
def slope(b,y0,y1,h0,h1,mat,xa=X0,xb=X1,topm=None):
    A,C=(xa,zl(xa)),(xb,zl(xb)); b.poly([(A[0],y0,A[1]+h0),(C[0],y0,C[1]+h0),(C[0],y0,C[1]+h1),(A[0],y0,A[1]+h1)],mat); b.poly([(A[0],y1,A[1]+h0),(C[0],y1,C[1]+h0),(C[0],y1,C[1]+h1),(A[0],y1,A[1]+h1)][::-1],mat); b.poly([(A[0],y0,A[1]+h1),(C[0],y0,C[1]+h1),(C[0],y1,C[1]+h1),(A[0],y1,A[1]+h1)],topm or mat)
    b.poly([(A[0],y1,A[1]+h0),(A[0],y0,A[1]+h0),(A[0],y0,A[1]+h1),(A[0],y1,A[1]+h1)],mat); b.poly([(C[0],y0,C[1]+h0),(C[0],y1,C[1]+h0),(C[0],y1,C[1]+h1),(C[0],y0,C[1]+h1)],mat)
sy0,sy1=-2.35,-.05; ey0,ey1=.42,1.52
n=60; rise=(Z1-Z0)/n; land=(20,40); go=(X1-X0-2.4)/n; x=X0; z=Z0; ramp=[[x,z]]
for i in range(n):
    if i in land: S.poly([(x,sy0,z),(x+1.2,sy0,z),(x+1.2,sy1,z),(x,sy1,z)],'platfloor'); ramp+=[[round(x,3),round(z,3)],[round(x+1.2,3),round(z,3)]]; S.poly([(x+.05,sy0,z+.004),(x+.65,sy0,z+.004),(x+.65,sy1,z+.004),(x+.05,sy1,z+.004)],'yellow'); x+=1.2
    S.poly([(x,sy1,z),(x,sy0,z),(x,sy0,z+rise),(x,sy1,z+rise)],'concrete'); z+=rise; S.poly([(x,sy0,z),(x+go,sy0,z),(x+go,sy1,z),(x,sy1,z)],'platfloor'); S.box((x+.028,(sy0+sy1)/2,z-.012),(.06,sy1-sy0,.018),'white'); x+=go
ramp.append([X1,Z1]); S.poly([(X0-.7,sy0,K+.008),(X0-.05,sy0,K+.008),(X0-.05,sy1,K+.008),(X0-.7,sy1,K+.008)],'yellow')
FLOORS.append(dict(p=[(X0-.1,sy0-.05),(X1+.1,sy0-.05),(X1+.1,sy1+.05),(X0-.1,sy1+.05)],r=ramp)); FLOORS.append(dict(p=[(X0,ey0-.1),(X1+.1,ey0-.1),(X1+.1,ey1+.1),(X0,ey1+.1)],r=[[X0,Z0],[X1,Z1]]))
for y0,y1,h in((sy0-.22,sy0,1.05),(sy1,sy1+.2,.95),(ey0-.24,ey0,.95),(ey1,ey1+.26,.95)): slope(S,y0,y1,-.4,h,'steel')
for y in(sy0+.09,(sy0+sy1)/2,sy1-.09):
    P.tube([(X0-.4,y,K+.95),(X0,y,K+.98),(X1,y,Z1+.98),(X1+.4,y,Z1+.98)],.026,'rim',8)
    if y==(sy0+sy1)/2: [P.cyl((xx,y,zl(xx)-.1),.02,1.05,'rim',6) for xx in np.linspace(X0+.3,X1-.3,13)]
for y in(ey0-.12,ey1+.13): P.tube([(X0-.75,y,K+.75),(X0-.8,y,K+.95),(X0-.55,y,K+1.06),(X0,y,K+1.04),(X1,y,Z1+1.04),(X1+.55,y,Z1+1.06),(X1+.8,y,Z1+.95),(X1+.75,y,Z1+.75)],.045,'black',8); S.box((X0-.35,y,K),(.8,.2,.98),'steel'); S.box((X1+.35,y,Z1),(.8,.2,.98),'steel')
slope(S,ey0,ey1,-.8,-.22,'black'); S.box((X0-.4,(ey0+ey1)/2,K),(.8,1.1,.012),'rim'); S.box((X1+.4,(ey0+ey1)/2,Z1),(.8,1.1,.012),'rim')
slope(S,YB-.02-(YB-ey1-.28),YB,-.4,.9,'steel'); slope(S,sy1+.2,ey0-.24,-.4,.86,'steel')
f=Face((X0-.3,ey0-.25),(X0-.9,ey0-.25))
ESC.update(x0=X0,x1=X1,z0=Z0,z1=Z1,y0=ey0,y1=ey1)
# lift lane, right-hand side going up
ly0,ly1=-4.72,-2.72; slope(S,ly0,ly1,-.5,-.12,'concrete'); 
for y in(ly0+.25,ly1-.25): slope(S,y-.05,y+.05,-.12,-.02,'rim')
P.poly([(X0+2.6,ly1+.02,zl(X0+2.6)+1.05),(X1,ly1+.02,Z1+1.05),(X1,ly1+.02,Z1+2.1),(X0+2.6,ly1+.02,zl(X0+2.6)+2.1)],'glassc')
cxl=X0+1.15
for x in(X0,X0+2.3):
    for y in(ly0+.05,ly1-.05): S.box((x,y,K),(.09,.09,2.5),'rim')
S.box((cxl,(ly0+ly1)/2,K+2.45),(2.4,2.0,.16),'rim'); S.box((cxl,(ly0+ly1)/2,K+2.40),(1.6,.3,.04),'glow'); S.box((cxl,(ly0+ly1)/2,K),(2.3,1.9,.03),'black')
for y in(ly0+.05,ly1-.05): P.poly([(X0,y,K),(X0+2.3,y,K),(X0+2.3,y,K+2.45),(X0,y,K+2.45)],'glassc')
for s in(-.47,.47): P.box((X0-.02,(ly0+ly1)/2+s,K),(.03,.92,2.4),'glassc')
S.box((X0-.03,(ly0+ly1)/2,K),(.05,.05,2.4),'rim'); S.box((X0-.12,ly1+.12,K),(.1,.1,1.15),'steel')
W=(-1,14); cseg((X0-.05,ly0),(X0-.05,ly1),W); cpath([(X0-.75,sy0-.12),(X1+.3,sy0-.12)],W) ; cpath([(X0-.7,sy1+.1),(X0-.7,ey0-.14)],W); cseg((X0-.7,sy1+.02),(X1+.7,sy1+.02),W); cseg((X0-.7,ey0-.02),(X1+.7,ey0-.02),W); cseg((X0-.7,ey1+.02),(X1+.7,ey1+.02),W); cseg((X0-.7,ey1),(X0-.7,YB),W); cseg((X1+.7,sy1+.02),(X1+.7,ey0-.02),W); cseg((X1+.7,ey1+.02),(X1+.7,YB),W); cpath([(X0-.75,sy0-.12),(X0-.75,ly1),(X0,ly1)],W); cpath([(X1+.3,sy0-.12),(X1+.3,YA)],W); cseg((-30,YB),(-8.9,YB),W); cseg((-30,YA),(-8.9,YA),W)
# top landing and head building
S.poly([(X1,YA,Z1),(-8.9,YA,Z1),(-8.9,YB,Z1),(X1,YB,Z1)],'platfloor'); S.poly([(X1,YA,9),(X1,YB,9),(X1,YB,Z1),(X1,YA,Z1)][::-1],'concrete'); FLOORS.append(dict(p=[(X1,YA),(-8.7,YA),(-8.7,YB),(X1,YB)],z=Z1))
for y,s in((YA-.12,-1),(YB+.12,1)):
    f=Face((-23,y),(-8.9,y)) if s<0 else Face((-8.9,y),(-23,y)); H2=[(.5+i*1.95,2.2+i*1.95,11.15,12.25) for i in range(7)]; f.wall(S,9.1,12.75,'white',H2,.1); [f.window(S,*h,d=-.06,mat='white',cols=3) for h in H2]
S.poly([(-23,YB+.12,9.1),(-23,YA-.12,9.1),(-23,YA-.12,12.75),(-23,YB+.12,12.75)],'white'); 
for y0,y1 in((YA-.4,-2.2),(-.2,YB+.4)): S.poly([(-23.3,y0,12.75),(-8.6,y0,12.75),(-8.6,y1,12.75),(-23.3,y1,12.75)],'roofgrey')
S.poly([(-23.3,-2.2,12.75),(-20.5,-2.2,12.75),(-20.5,-.2,12.75),(-23.3,-.2,12.75)],'roofgrey'); S.box((-16,YA-.42,12.6),(14.8,.06,.3),'teal'); S.box((-16,YB+.42,12.6),(14.8,.06,.3),'teal')
# ---------- platforms ----------
PYa,PYb=-7.2,4.4; BX=33.7
def platform(x0,x1,y0,y1):
    n=max(1,round((x1-x0)/14)); 
    for i in range(n):
        a,b=lerp(x0,x1,i/n),lerp(x0,x1,(i+1)/n); S.poly([(a,y0,Z1),(b,y0,Z1),(b,y1,Z1),(a,y1,Z1)],'platfloor'); S.poly([(a,y0,9.1),(b,y0,9.1),(b,y0,Z1-.12),(a,y0,Z1-.12)],'brownbrick'); S.poly([(a,y0-.0,Z1-.12),(b,y0,Z1-.12),(b,y0,Z1),(a,y0,Z1)],'concrete'); S.poly([(b,y1,9.1),(a,y1,9.1),(a,y1,Z1),(b,y1,Z1)],'brownbrick')
def edge(x0,x1,y,s):
    n=max(1,round((x1-x0)/14))
    for i in range(n):
        a,b=lerp(x0,x1,i/n),lerp(x0,x1,(i+1)/n)
        for o0,o1,m in((0,.16,'white'),(.16,.55,'tactile'),(.55,.65,'yellow'),(.65,.95,'tactile')):
            q=[(a,y+s*o0,Z1+.004),(b,y+s*o0,Z1+.004),(b,y+s*o1,Z1+.004),(a,y+s*o1,Z1+.004)]; S.poly(q if s>0 else q[::-1],m)
platform(-8.9,BX,PYa,PYb); platform(BX,129,PYa,-2.8); platform(BX,129,.5,PYb); edge(-8.9,129,PYa,1); edge(-8.9,129,PYb,-1); edge(BX+3,129,-2.8,-1); edge(BX+3,129,.5,1)
S.poly([(BX,-2.8,9.1),(BX,.5,9.1),(BX,.5,Z1),(BX,-2.8,Z1)],'concrete')
FLOORS.append(dict(p=[(-9,PYa),(BX,PYa),(BX,PYb),(-9,PYb)],z=Z1)); FLOORS.append(dict(p=[(BX,PYa),(129,PYa),(129,-2.8),(BX,-2.8)],z=Z1)); FLOORS.append(dict(p=[(BX,.5),(129,.5),(129,PYb),(BX,PYb)],z=Z1))
PZ=(8.8,14); cseg((-8.9,PYa+.1),(127,PYa+.1),PZ); cseg((-8.9,PYb-.1),(127,PYb-.1),PZ); cpath([(127,-2.9),(BX,-2.9),(BX,.6),(127,.6)],PZ); cseg((127,PYa),(127,-2.8),PZ); cseg((127,.5),(127,PYb),PZ); cseg((-8.9,PYa),(-8.9,YA),PZ); cseg((-8.9,YB),(-8.9,PYb),PZ)
rail_z=Z1
for a,b in(((-8.9,PYa+.1),(-8.9,YA)),((-8.9,YB),(-8.9,PYb-.1))): [S.box(((a[0]+b[0])/2,(a[1]+b[1])/2,Z1+h),(.05,abs(a[1]-b[1]),.05),'teal') for h in(.5,1.05)]
# canopy steelwork
for y in(-4.6,1.8):
    S.box((37,y,12.86),(88,.16,.22),'teal'); S.box((37,y,12.3),(88,.09,.09),'teal')
    for x in np.arange(-6.5,79,1.3): P.tube([(x,y,12.34),(x+.65,y,12.86),(x+1.3,y,12.34)],.022,'teal',4)
    for x in range(-5,80,7): S.box((x,y,Z1),(.2,.2,2.8),'teal'); S.box((x,y,Z1+1.35),(.215,.215,.35),'white'); S.box((x,y,Z1),(.3,.3,.06),'dark')
for x in range(-5,80,7): S.box((x,-1.35,12.95),(.1,12.4,.14),'teal')
for x in np.arange(-3,79,4.2):
    for y in(-6.2,3.3): S.box((x,y,12.62),(1.5,.18,.08),'white'); S.box((x,y,12.6),(1.4,.13,.03),'glow')
# platform building: white panels, dark green bands
def block(x0,x1,y0,y1):
    for A_,B_ in(((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))):
        f=Face(A_,B_); f.wall(S,Z1+.35,Z1+2.65,'white'); f.box(S,-.01,f.L+.01,Z1,Z1+.35,-.03,.012,'darkgreen'); f.box(S,-.01,f.L+.01,Z1+2.0,Z1+2.3,-.03,.012,'darkgreen'); [f.box(S,u-.008,u+.008,Z1+.35,Z1+2.65,-.01,.006,'steel') for u in np.arange(1.2,f.L,1.2)]
    S.box(((x0+x1)/2,(y0+y1)/2,Z1+2.65),(x1-x0+.3,y1-y0+.3,.1),'concrete'); cbox(x0,x1,y0,y1,PZ)
block(2.5,17,-2.6,.2); f=Face((2.5,-2.6),(17,-2.6)); g=Face((17,.2),(2.5,.2)); e=Face((2.5,.2),(2.5,-2.6))
for q in(f,g): sg(q,S,1.0,3.8,Z1+1.15,Z1+1.95,.02,'name'); frame(q,4.6,6.9,Z1+1.1,Z1+1.75,'linemap'); q.box(S,8.0,8.95,Z1,Z1+2.0,0,.04,'steel'); frame(q,9.8,10.75,Z1+.85,Z1+1.95,'ad1'); q.box(S,11.6,12.55,Z1,Z1+2.0,0,.04,'steel')
sg(e,S,.1,1.35,Z1+1.55,Z1+1.85,.02,'p3'); sg(e,S,1.45,2.7,Z1+1.55,Z1+1.85,.02,'p1'); frame(e,.5,1.0,Z1+.7,Z1+1.4,'times'); frame(e,1.5,2.4,Z1+.75,Z1+1.35,'linemap')
wx0,wx1=22,30   # glazed waiting room
for y in(-2.4,.0): S.box(((wx0+wx1)/2,y,Z1),(wx1-wx0,.08,.6),'darkgreen'); S.box(((wx0+wx1)/2,y,Z1+2.3),(wx1-wx0,.1,.2),'teal'); [S.box((x,y,Z1+.6),(.07,.07,1.7),'teal') for x in np.linspace(wx0,wx1,7)]; P.poly([(wx0,y,Z1+.6),(wx1,y,Z1+.6),(wx1,y,Z1+2.3),(wx0,y,Z1+2.3)],'glassc')
S.box((wx1,-1.2,Z1),(.08,2.4,2.5),'white'); S.box(((wx0+wx1)/2,-1.2,Z1+2.5),(wx1-wx0+.3,2.8,.1),'roofgrey'); cpath([(wx0,-2.4),(wx1,-2.4),(wx1,0),(wx0,0)],PZ)
def bench(x,y,l=1.8,s=1):
    for u in(-l/2+.15,l/2-.15): S.box((x+u,y,Z1),(.06,.42,.42),'dark')
    for v in(-.15,0,.15): S.box((x,y+v,Z1+.42),(l,.12,.035),'rim')
    for h in(.62,.78): S.box((x,y+.22*s,Z1+h),(l,.03,.1),'rim')
    cbox(x-l/2,x+l/2,y-.25,y+.25,PZ)
for x in(5.5,11,14.8): bench(x,-2.95,s=1); bench(x,.55,s=-1)
for x in(24,26.5,29): bench(x,-1.9,s=-1)
for x in(45,60,75,95): bench(x,-4.6); bench(x,2.4,s=-1)
for x in(20,38,56,74): P.cyl((x,-5.2 if x>34 else -4.0,Z1),.2,.85,'steel',12); P.cyl((x,2.4+.8,Z1),.2,.85,'steel',12)
for x,y in((36,-5.1),(54,-5.1),(72,-5.1),(90,-4.9),(110,-4.9),(36,2.5),(54,2.5),(72,2.5),(90,2.4),(110,2.4)):  # name boards
    for u in(-.8,.8): S.box((x+u,y,Z1),(.07,.07,2.5),'steel')
    hang((x,y,Z1+1.45),1.75,.6,'name')
hang((-4.5,-5.9,12.0),2.2,.55,'ledW','y','ledW',mat='black',rod=.5); hang((-4.5,3.0,12.0),2.2,.55,'ledE','y','ledE',mat='black',rod=.5); hang((19.5,-5.9,12.0),2.2,.55,'ledW','y',mat='black',rod=.5); hang((19.5,3.0,12.0),2.2,.55,'ledE','y',mat='black',rod=.5)
hang((-7.6,-1.2,12.2),2.1,.5,'wayout','y',rod=.35); hang((0,-1.2,12.2),3.4,.45,'p2','y','wayout',rod=.4); hang((32.4,-1.2,12.1),3.4,.45,'p2','y','wayout',rod=.5)
for x in(84,100,116):
    for y in(-5,2.5): P.cyl((x,y,Z1),.06,4.6,'white',10); S.box((x,y,Z1+4.6),(1.7,.1,.07),'steel'); [S.box((x+u,y,Z1+4.55),(.7,.24,.1),'steel') for u in(-.75,.75)]
# tracks: ballast, sleepers, rails; bay track with buffers
for x0,x1,y0,y1 in((-130,-22.7,-10.95,24),(-8.9,130,-10.95,24),(-22.7,-8.9,-10.95,YA-.1),(-22.7,-8.9,YB+.1,24)):
    n=max(1,round((x1-x0)/27)); [S.poly([(lerp(x0,x1,i/n),y0,9.1),(lerp(x0,x1,(i+1)/n),y0,9.1),(lerp(x0,x1,(i+1)/n),y1,9.1),(lerp(x0,x1,i/n),y1,9.1)],'ballast') for i in range(n)]
def track(yc,x0,x1,tube=True):
    for x in np.arange(x0,x1,.72): P.box((x,yc,9.1),(.25,2.5,.075),'wood' if tube else 'concrete',skip='b')
    for o in(-.755,.755): P.box(((x0+x1)/2,yc+o,9.17),(x1-x0,.07,.15),'rust',top='rim')
    if tube: P.box(((x0+x1)/2,yc,9.2),(x1-x0,.1,.12),'steel'); P.box(((x0+x1)/2,yc+(1.15 if yc>0 else -1.15),9.24),(x1-x0,.1,.13),'steel')
track(-8.75,-129,129); track(5.95,-129,129); track(-1.15,37.5,129,False); track(20.3,-129,129,False)
S.box((36.9,-1.15,9.1),(.5,2.3,1.0),'red'); S.box((36.55,-1.15,9.9),(.12,2.4,.25),'white')
# green fence and scrub on the north side
S.box((0,9.2,9.1),(250,.06,1.25),'dark')
