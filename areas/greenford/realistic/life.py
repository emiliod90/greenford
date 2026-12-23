# ---------- better cars, people, trees, shop rooms, street clutter ----------
def catmull(P,n):
    out=[]; m=len(P)
    for i in range(m-1):
        p0,p1,p2,p3=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,m-1)]
        for k in range(n):
            t=k/n; out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3) for a,b,c,d in zip(p0,p1,p2,p3)))
    return out+[P[-1]]
def loft(b,secs,mat,n=12,cap=True):
    """secs: (z,cx,cy,rx,ry) up the limb"""
    R=[[(cx_+rx*math.cos(2*math.pi*j/n),cy+ry*math.sin(2*math.pi*j/n),z) for j in range(n)] for z,cx_,cy,rx,ry in secs]
    for A,C in zip(R[:-1],R[1:]):
        for j in range(n): k=(j+1)%n; b.poly([A[j],A[k],C[k],C[j]],mat,smooth=True)
    if cap: b.poly(R[-1],mat,smooth=True); b.poly(R[0][::-1],mat,smooth=True)
# person parts, each around its own joint; facing +x
def person():
    out={}
    t=B(); loft(t,catmull([(.90,0,0,.115,.165),(.98,0,0,.12,.172),(1.10,.005,0,.108,.155),(1.25,.012,0,.122,.172),(1.36,.006,0,.112,.180),(1.43,-.004,0,.088,.158),(1.475,-.006,0,.064,.095),(1.51,-.006,0,.052,.058)],4),'P_top',18); loft(t,[(.86,0,0,.112,.162),(.93,0,0,.122,.172),(.965,0,0,.121,.171)],'P_leg',18)
    loft(t,catmull([(1.47,-.005,0,.055,.056),(1.53,0,0,.050,.052),(1.57,.008,0,.053,.054)],3),'P_skin',14)
    loft(t,catmull([(1.545,.022,0,.03,.03),(1.565,.022,0,.063,.052),(1.61,.016,0,.082,.066),(1.67,.008,0,.094,.075),(1.73,0,0,.094,.076),(1.775,-.005,0,.070,.060),(1.795,-.008,0,.02,.02)],4),'P_skin',18)
    loft(t,catmull([(1.60,-.052,0,.045,.066),(1.65,-.030,0,.074,.081),(1.705,-.014,0,.092,.083),(1.735,-.004,0,.101,.083),(1.775,-.006,0,.083,.070),(1.806,-.008,0,.03,.03)],3),'P_hair',18)
    t.poly([(.108,-.013,1.625),(.108,.013,1.625),(.098,.007,1.67),(.098,-.007,1.67)],'P_skin'); t.box((.098,0,1.622),(.028,.026,.02),'P_skin')
    for s in(-1,1): t.box((.0905,s*.031,1.668),(.012,.022,.010),'dark'); t.box((.092,s*.032,1.690),(.012,.032,.007),'P_hair'); t.box((-.002,s*.077,1.64),(.03,.014,.045),'P_skin')
    t.box((.090,0,1.592),(.014,.036,.006),'skinlip'); out['torso']=t
    g=B(); loft(g,catmull([(-.44,0,0,.058,.056),(-.30,.004,0,.066,.064),(-.10,.004,0,.084,.082),(.02,0,0,.090,.090)],3),'P_leg',14); out['thigh']=g
    h=B(); loft(h,catmull([(-.385,-.006,0,.048,.046),(-.24,-.012,0,.056,.054),(-.08,-.004,0,.060,.058),(.03,0,0,.057,.056)],3),'P_leg',14)
    loft(h,[(-.455,.045,0,.128,.046),(-.43,.045,0,.130,.048),(-.405,.028,0,.105,.046),(-.375,-.002,0,.056,.048)],'P_shoe',14); out['shin']=h
    a=B(); loft(a,catmull([(-.27,0,0,.040,.038),(-.12,0,0,.047,.045),(-.02,0,0,.055,.053),(.03,0,0,.047,.050),(.058,0,-.004,.022,.026)],3),'P_top',12); out['upper']=a
    e=B(); loft(e,catmull([(-.24,.0,0,.029,.026),(-.10,0,0,.038,.036),(.02,0,0,.040,.038)],3),'P_top',12); loft(e,catmull([(-.40,.008,0,.012,.010),(-.36,.008,0,.032,.016),(-.30,.004,0,.036,.018),(-.235,0,0,.024,.021)],3),'P_skin',10); out['fore']=e
    k=B(); loft(k,catmull([(.95,-.155,0,.07,.13),(1.02,-.175,0,.085,.15),(1.25,-.175,0,.085,.145),(1.40,-.150,0,.05,.12)],3),'bagblue',12); out['pack']=k
    return out
PEOPLE=person()

# cars: same measurements, smoother skin, real gaps, lights that follow the body
def car(x,y,rot,col,kind='hatch',z=0):
    prof=dict(hatch=dict(L=4.05,W=1.76,H=1.47,b=.93,hood=.97,ws=(-.98,-.16),rf=(1.28,1.90),tail=1.0),saloon=dict(L=4.65,W=1.83,H=1.43,b=.92,hood=.94,ws=(-1.02,-.12),rf=(1.0,1.78),tail=1.0),suv=dict(L=4.5,W=1.88,H=1.68,b=1.06,hood=1.10,ws=(-.98,-.24),rf=(1.62,2.12),tail=1.1),van=dict(L=5.3,W=2.0,H=2.35,b=1.28,hood=1.25,ws=(-1.78,-1.0),rf=(2.5,2.6),tail=2.2))[kind]
    L,W,Ht,b=prof['L'],prof['W'],prof['H'],prof['b']; h=L/2; ca,sa=math.cos(rot),math.sin(rot)
    T=lambda p:(x+p[0]*ca-p[1]*sa,y+p[0]*sa+p[1]*ca,z+p[2]); w0,w1=prof['ws']; r0,r1=prof['rf']; r1=min(r1,h-.03)
    keys=[-h,-h+.02,-h+.06,-h+.12,-h+.22,-h+.36,-h+.55,-h+.8]+list(np.linspace(-h+1.0,w0-.03,4))+list(np.linspace(w0,w1,6))+list(np.linspace(w1+.07,.40,5))+[.45,.52]+list(np.linspace(.62,r0-.1,3))+[r0-.05]+list(np.linspace(r0,r1,6))+[r1+(h-r1)*q for q in(.25,.5,.75,.9,1)]; xs=sorted(set(round(k,4) for k in keys))
    q=lambda t:1-(1-max(0,min(1,t)))**2.6
    def sec(s):
        e=q((s+h)/.62); e2=q((h-s)/.5); wd=W/2*(.74+.26*e)*(.80+.20*e2); hd=lerp(.66,prof['hood'],q((s+h)/1.15)*.8+.2*min(1,(s+h)/1.2)) if s<w0 else prof['hood'] if s<r1 else prof['tail']; belt=lerp(.64,b,q((s+h)/1.15)); belt=min(belt,hd-.012) if (s<w0-.01 or s>r1) else belt
        sm=lambda t:t+.10*math.sin(math.pi*t)
        if s<=w0: top=hd
        elif s<w1: top=lerp(hd,Ht-.035,sm((s-w0)/(w1-w0)))
        elif s<=r0: u=(s-w1)/(r0-w1); top=Ht-.035+.035*math.sin(math.pi*min(1,u*1.05)**.8)-.03*u*u
        elif s<r1: u=(s-r0)/(r1-r0); top=lerp(Ht-.065,prof['tail'],u*u*.35+u*.65)
        else: top=prof['tail']-(s-r1)*.10
        bo=.19+.10*(1-e)+.10*(1-e2); g=max(0,top-belt)/(Ht-b); gw=wd*(.945-.185*g); wsw=.02*math.sin(math.pi*min(1,max(0,(s+h)/L)))
        lower=catmull([(0,bo),(wd*.80,bo),(wd*.965,bo+.10),(wd*1.0,.46),(wd*(.995+wsw),.64),(wd*.965,belt-.05),(wd*.945,belt)],3); upper=catmull([(wd*.940,belt+.004),(lerp(wd*.94,gw,.5)+.012*g,lerp(belt,top,.5)),(gw,top-.05*g-.004),(gw*.86,top+.004*g),(gw*.5,top+.026),(0,top+.034)],3)
        return [(s,a,c) for a,c in lower+upper],len(lower),wd,belt
    D=[sec(s) for s in xs]; nl=D[0][1]; nn=len(D[0][0]); glassj=range(nl,nl+7)
    for (A,_,wa,ba),(C,_,_,_),s0,s1 in zip(D[:-1],D[1:],xs[:-1],xs[1:]):
        m=(s0+s1)/2
        for j in range(nn-1):
            mat=col; zc=(A[j][2]+C[j+1][2])/2; yc=(A[j][1]+C[j+1][1])/2
            side=w0+.16<m<r1-.04 and not(.40<m<.53) and not(r0-.11<m<r0 and kind!='van') and not(kind=='van' and m>.42)
            if nl<=j<nl+5 and side: mat='carglass'
            elif nl-1<=j<nl+6 and w0+.10<m<r1 and .40<m<.53 or (nl<=j<nl+5 and w0<m<=w0+.16): mat='dark' if not(kind=='van' and m>.42) else col
            if j>=nl+6 and w0<m<w1: mat='carglass'
            if j>=nl+6 and r0<m<r1 and kind!='van': mat='carglass'
            if j<6: mat='black' if j<4 else 'dark'
            if -h+.05<m<-h+.36 and 13<=j<=15: mat='lampw'
            if m>h-.20 and 12<=j<=16: mat='lampr'
            for sg_ in(1,-1):
                f=[T((p[0],sg_*p[1],p[2])) for p in(A[j],C[j],C[j+1],A[j+1])]; P.poly(f[::-1] if sg_>0 else f,mat,smooth=mat!='lampw')
    for S_,fl in((D[0][0],1),(D[-1][0],0)):
        f=[T(p) for p in S_]+[T((p[0],-p[1],p[2])) for p in S_[::-1][1:-1]]; P.poly(f if not fl else f[::-1],col)
    # shut lines, sills, handles
    for s in([w0+.18,.465]+([r0-.02] if kind in('hatch','suv','saloon') else [])):
        R=sec(s)[0][5:nl]; 
        for sg_ in(1,-1):
            for a,c in zip(R[:-1],R[1:]): f=[T((s+o,sg_*(p[1]+.003),p[2])) for p,o in((a,-.005),(a,.005),(c,.005),(c,-.005))]; P.poly(f if sg_<0 else f[::-1],'black')
    for sg_ in(1,-1):
        for u in(.33,1.02): 
            if u<r0: P.box(T((u,sg_*(W/2-.008),b-.17)),(.17,.03,.026),col,rot=rot)
        P.box(T((w0+.42,sg_*(W/2+.03),b+.02)),(.05,.14,.03),'dark',rot=rot)
        mc=T((w0+.42,sg_*(W/2+.13),b)); P.box(mc,(.10,.17,.13),col,rot=rot); P.box(T((w0+.475,sg_*(W/2+.13),b+.015)),(.006,.145,.10),'rim',rot=rot)
        for wx in(-h+.80,h-.78):
            R_=.325 if kind!='suv' else .36; c=T((wx,sg_*(W/2-.085),R_)); ax=(-sa*sg_,ca*sg_)
            def ringp(ra,rb,oa,ob,mat,n=28,z0=0):
                for i in range(n):
                    t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n; p=lambda r_,o,t_:(c[0]+ax[0]*o+r_*math.cos(t_)*ca,c[1]+ax[1]*o+r_*math.cos(t_)*sa,max(z+.004,c[2]+r_*math.sin(t_)))
                    f=[p(ra,oa,t0),p(ra,oa,t1),p(rb,ob,t1),p(rb,ob,t0)]; P.poly(f if sg_>0 else f[::-1],mat,smooth=True)
            ringp(0.001,R_+.055,.060,.088,'black'); ringp(R_*.70,R_*.97,.095,.108,'tyre'); ringp(R_*.97,R_,.108,.085,'tyre'); ringp(R_*.63,R_*.70,.074,.100,'rim'); ringp(.001,R_*.64,.052,.052,'black'); ringp(.001,R_*.15,.098,.096,'rim')
            for i in range(5):
                t0=2*math.pi*i/5+.31*(1 if wx<0 else 2); p=lambda r_,dt,o:(c[0]+ax[0]*o+(r_*math.cos(t0)-dt*math.sin(t0))*ca,c[1]+ax[1]*o+(r_*math.cos(t0)-dt*math.sin(t0))*sa,c[2]+r_*math.sin(t0)+dt*math.cos(t0)); f=[p(R_*.10,-.032,.097),p(R_*.66,-.021,.088),p(R_*.66,.021,.088),p(R_*.10,.032,.097)]; P.poly(f if sg_>0 else f[::-1],'rim')
    P.box(T((-h+.055,0,.27)),(.14,W*.52,.17),'black',rot=rot); P.box(T((-h+.05,0,.50)),(.10,W*.36,.07),'black',rot=rot); P.box(T((-h+.045,0,.575)),(.10,.13,.05),'rim',rot=rot)
    fr=Face(T((-h-.032,.26,0))[:2],T((-h-.032,-.26,0))[:2]); P.box(T((-h+.0,0,.405)),(.05,.54,.12),'dark',rot=rot); P.atlas(fr.q(0,.52,z+.41,z+.52,0),'signs',reg['s']['plateF']); fr=Face(T((h+.014,-.26,0))[:2],T((h+.014,.26,0))[:2]); P.atlas(fr.q(0,.52,z+.60,z+.71,0),'signs',reg['s']['plateR']); P.box(T((h-.03,0,.24)),(.08,W*.72,.16),'dark',rot=rot)
    coll([T((a,b_,0))[:2] for a,b_ in((-h,-W/2),(h,-W/2),(h,W/2),(-h,W/2))])

# real rooms behind the glass
def room(f,u0,u1,name,k,depth=3.4,z1=2.9,base=K):
    f.w=u1-u0; r_=np.random.default_rng(k*7+3); a,b=u0+.12,u1-.12; q=lambda pts:pts
    S.poly([f.p(a,base+.01,-.1),f.p(b,base+.01,-.1),f.p(b,base+.01,-depth),f.p(a,base+.01,-depth)],['floortile','wood','slabs'][k%3]); S.poly([f.p(a,z1,-.1),f.p(b,z1,-.1),f.p(b,z1,-depth),f.p(a,z1,-depth)][::-1],'white')
    S.poly([f.p(a,base,-depth),f.p(a,base,-.1),f.p(a,z1,-.1),f.p(a,z1,-depth)][::-1],'shopwall'); S.poly([f.p(b,base,-.1),f.p(b,base,-depth),f.p(b,z1,-depth),f.p(b,z1,-.1)][::-1],'shopwall'); S.poly(f.q(a,b,base,z1,-depth),'shopwall')
    for i in range(2): f.box(S,a+(b-a)*(.28+.44*i)-.7,a+(b-a)*(.28+.44*i)+.7,z1-.07,z1-.03,-depth*.62,-depth*.62+.16,'glow')
    pal=['carred','awngreen','yellow','carblue','carwhite','lampa','bagblue','cloth6','teal','paper']
    if name in('food','news','pharm','fruit','hard','deli','bake','phone','flow'):
        for u in np.arange(a+.15,b-.9,1.05):
            for h_ in(.35,.8,1.25,1.7): 
                f.box(P,u,u+.95,base+h_,base+h_+.03,-depth+.02,-depth+.38,'shutter'); x_=u+.03
                while x_<u+.86: w_=r_.uniform(.06,.14); f.box(P,x_,x_+w_,base+h_+.03,base+h_+.03+r_.uniform(.14,.33),-depth+.08,-depth+.32,pal[int(r_.integers(0,10))]); x_+=w_+.012
        for v in np.arange(.55,depth-1.0,.8):
            for h_ in(.35,.85,1.35): 
                c=f.p(a+.2,base+h_,-v-.4); P.box(c,(.34,.75,.03),'shutter',rot=f.rot)
                for j in range(5): c=f.p(a+.2,base+h_+.03,-v-.1-j*.15); P.box(c,(.24,.11,r_.uniform(.14,.34)),pal[int(r_.integers(0,10))],rot=f.rot)
        f.box(S,b-1.7,b-.35,base,base+1.0,-depth+1.5,-depth+2.05,'counter')
    else:
        for i in range(3):
            u=a+(b-a)*(i+.5)/3; 
            if name in('cafe','take','fish'):
                P.cyl(f.p(u,base,-1.3),.03,.72,'dark',8); P.cyl(f.p(u,base+.72,-1.3),.36,.035,'counter',18)
                for d_ in(-.75,-1.85): f.box(P,u-.2,u+.2,base+.42,base+.46,d_-.2,d_+.2,'wood'); [f.box(P,u+o-.015,u+o+.015,base,base+.42,d_+e-.015,d_+e+.015,'dark') for o in(-.17,.17) for e in(-.17,.17)]
            elif name=='laund': f.box(P,u-.65,u-.02,base,base+1.0,-depth+.02,-depth+.65,'white'); f.box(P,u+.02,u+.65,base,base+1.0,-depth+.02,-depth+.65,'white'); [P.cyl(f.p(u+o,base+.55,-depth+.66),.2,.02,'glassdark',16,axis='z') if 0 else f.box(P,u+o-.2,u+o+.2,base+.35,base+.75,-depth+.65,-depth+.67,'glassdark') for o in(-.33,.33)]
            else: f.box(P,u-.28,u+.28,base+.42,base+.55,-1.9,-1.35,'black'); f.box(P,u-.28,u+.28,base+.55,base+1.15,-1.98,-1.88,'black'); P.cyl(f.p(u,base,-1.62),.05,.42,'rim',8); f.box(S,u-.35,u+.35,base+.95,base+2.0,-depth+.02,-depth+.05,'glassdark')
        f.box(S,a+.2,b-.2,base,base+1.05,-depth+.05 if name!='laund' else -depth+1,-depth+.6 if name!='laund' else -depth+1.02,'counter') if name in('cafe','take','fish') else None
        if name in('cafe','take','fish'): f.box(S,a+.3,b-.3,base+1.95,base+2.6,-depth+.02,-depth+.06,'dark')

# mess and small street things
def clutter():
    r_=np.random.default_rng(21)
    for _ in range(150):   # paper, cups, leaves, near kerbs and walls
        side=r_.integers(0,4); y=r_.uniform(-86,-12); x=[xe(y)-r_.uniform(.02,.25),xw(y)+r_.uniform(.02,.25),eastwall(y)-r_.uniform(.1,3) if y<-13 else 6.5,westwall(y)+r_.uniform(.3,1.6) if y<-37 else xw(y)+.2][side]; z=(.016 if side<2 else K+.006); s=r_.uniform(.025,.08); a=r_.uniform(0,6.28); k=r_.integers(0,6); m=['paper','cloth6','bark','bark','paper','carred'][k]
        if side==3 and y>-37: continue
        P.poly([(x+s*math.cos(a+t)*(1 if i%2 else .75),y+s*math.sin(a+t)*(1 if i%2 else .75),z+(.012 if i==1 else 0)) for i,t in enumerate((0,1.6,3.1,4.6))],m)
    for y in(-84,-66,-48,-30,-14,2,18): # gullies
        for x in(xe(y)-.24,xw(y)+.24): P.box((x,y,.0),(.34,.42,.013),'dark'); [P.box((x,y-.15+i*.075,.013),(.28,.028,.002),'black') for i in range(5)]
    for f_,ys_,s in((xe,[y for y in range(-226,25,4)],-1),(xw,[y for y in range(-90,-37,4)]+[y for y in range(-12,40,4)],1)):   # gutter dirt
        for a,b in zip(ys_[:-1],ys_[1:]):
            if b-a>4 or(s<0 and -80<a<-68): continue
            q=[(f_(a),a,.010),(f_(b),b,.010),(f_(b)+s*.75,b,.010),(f_(a)+s*.75,a,.010)]; uv=[(1,a/6),(1,b/6),(0,b/6),(0,a/6)]
            if s>0: q=q[::-1];uv=uv[::-1]
            P.poly(q[::-1],'gutter',uv[::-1])
    for x,y,ro in((8.6,-58.5,0),(-13.6,-61.5,0),(-13.9,-70,0)): P.box((x,y,K),(.42,1.05,1.25),'btgreen',rot=ro); P.box((x,y,K+1.25),(.48,1.1,.05),'btgreen',rot=ro); rect(x-.21,x+.21,y-.53,y+.53)
    for i in range(3): P.box((-13.55+i*.02,-65.2-i*.9,K),(.6,.75,.95),['binblue','dark','awngreen'][i]); P.box((-13.55+i*.02,-65.2-i*.9,K+.95),(.66,.8,.08),['binblue','dark','awngreen'][i]); rect(-13.9,-13.2,-65.6-i*.9,-64.8-i*.9)
    for x,y in((8.9,-38.5),(8.6,-46)): # cycle stands with a bike
        for i in range(3): P.tube([(x,y+i*.9,K),(x,y+i*.9,K+.75),(x+.12,y+i*.9,K+.85),(x+.62,y+i*.9,K+.85),(x+.74,y+i*.9,K+.75),(x+.74,y+i*.9,K)],.025,'rim',8)
        rect(x-.05,x+.8,y-.05,y+1.85)
    def wheel(c,ro):
        n=26; [P.tube([(c[0]+.33*math.cos(t)*math.cos(ro),c[1]+.33*math.cos(t)*math.sin(ro),c[2]+.33*math.sin(t)) for t in np.linspace(0,2*math.pi,n)],.017,'tyre',5)]; [P.tube([c,(c[0]+.32*math.cos(t)*math.cos(ro),c[1]+.32*math.cos(t)*math.sin(ro),c[2]+.32*math.sin(t))],.0025,'rim',3) for t in np.linspace(0,6.283,15)[:-1]]
    for x,y,ro,m in((8.95,-38.35,.1,'carred'),(8.7,-45.0,-.05,'awngreen')):
        U=lambda u,h_:(x+u*math.cos(ro)-.2*math.cos(ro),y+.09+u*math.sin(ro),K+h_); wheel(U(-.5,.34),ro); wheel(U(.55,.34),ro)
        for a,b in((( -.5,.34),(-.1,.30)),((-.1,.30),(-.26,.82)),((-.5,.34),(-.24,.74)),((-.24,.76),(.36,.80)),((-.1,.30),(.38,.72)),((.36,.90),(.55,.34))): P.tube([U(*a),U(*b)],.017,m,6)
        P.box(U(-.29,.84),(.24,.13,.05),'black',rot=ro); P.tube([(U(.34,.98)[0],y+.09-.26,K+1.0),U(.36,.96),(U(.34,.98)[0],y+.09+.26,K+1.0)],.013,'rim',6)
    # aerials, dishes, wall boxes, wires over the shops
    f=Face((-18.3,-86.8),(-14.6,-53.8)); g=Face((-14.6,-53.8),(-12.7,-36.9))
    for q,us in((f,(5,14.5,24)),(g,(4.5,11))):
        for u in us: q.box(P,u-.35,u+.35,5.9,6.4,.02,.32,'white'); c=q.p(u+2.2,6.35,.35); P.cyl(c,.28,.05,'steel',16,r2=.24,axis='x'); q.box(P,u+2.17,u+2.23,6.3,6.4,.0,.32,'dark')
        for h_ in(3.32,6.9): P.tube([q.p(u,h_-.03*math.sin(u*2.1)**2,.09) for u in np.arange(.2,q.L,.7)],.012,'black',4)
    for u,q in((9,f),(20,f),(6,g)): c=q.p(u,10.6,-5); P.tube([c,(c[0],c[1],c[2]+1.9)],.018,'steel',5); [P.tube([(c[0]-.4+i*.02,c[1]-.45+i*.16,c[2]+1.75),(c[0]+.4-i*.02,c[1]-.45+i*.16,c[2]+1.75)],.006,'steel',3) for i in range(6)]
    for x,y,s in((4.0,-70.5,1),(-13.4,-89.5,1)): P.cyl((x+4,y,K),.045,2.3,'steel',8); P.box((x+4,y,K+2.0),(.95,.03,.24),'white')
clutter()
# finer trees for close up
Tn=B(); r=np.random.default_rng(31); tips=[]
def limb2(a,d,l,rad,lev):
    p=[a]
    for i in range(4): d=(d+Vector(r.normal(0,.12,3))+Vector((0,0,.05))).normalized(); p.append(p[-1]+d*l/4)
    Tn.tube([tuple(q) for q in p],rad,'bark',8 if lev<2 else 4)
    if lev>=1: tips.extend(p[2:])
    if lev>=3: return
    k=[6,4,3][lev]
    for i in range(k): a2=2*math.pi*(i+r.uniform(-.3,.3))/k; e=Vector((math.cos(a2),math.sin(a2),r.uniform(.25,1.0))); j=1+(i%4) if lev else 2+(i%3); limb2(p[min(j,4)],(e+d*.5).normalized(),l*r.uniform(.55,.72),rad*.5,lev+1)
limb2(Vector((0,0,0)),Vector((0,0,1)),3.7,.2,0)
for c in tips:
    for i in range(3):
        n=Vector(r.normal(size=3)).normalized(); t=n.cross(Vector((.3,.2,1))).normalized(); u=n.cross(t); q=c+Vector(r.normal(0,.22,3)); w=r.uniform(.34,.62); Tn.poly([tuple(q+(-t-u)*w),tuple(q+(t-u)*w),tuple(q+(t+u)*w),tuple(q+(-t+u)*w)],'leaf',[(0,0),(1,0),(1,1),(0,1)])
