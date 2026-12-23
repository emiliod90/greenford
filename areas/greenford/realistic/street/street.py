from lib import *
import json
out={}
def save(n,nodes,mats=None,imgs=None,**k):
    if isinstance(nodes,Mesh): nodes=[(n,nodes,(0,0,0))]
    r=write(n+'.glb',nodes,mats,imgs); r.update(k); out[n+'.glb']=r; print(n,r['triangles'],r['size_m'])
def rb(x0,z0,x1,z1,r,q=4): return sbox(x0+r,z0+r,x1-r,z1-r).buffer(r,quad_segs=q)
XF=lambda o:frame(o,[1,0,0],[0,1,0]) # local x->+Y, y->+Z, z->+X
B='BLACK_PAINT'
# ---------------- signal
m=Mesh(); m.cyl(B,(0,0,0),(0,0,3.74),.057,n=20,cap=False); m.lathe(B,[[(.057,3.74),(.05,3.755),(0,3.765)]],20); m.lathe(B,[[(.085,0),(.085,.02),(.060,.045)]],20)
m.box('SHUT',(-.0575,0,.62),(.004,.05,.14),.0); 
zc=[3.30,2.985,2.67]; hx=.10
for z in(3.28,2.69): m.box(B,(.075,0,z),(.10,.07,.05),.008); m.lathe('STEEL',[[(.061,-.02),(.061,.02)]],20,frame([0,0,z],[0,0,1]))
bd=rb(-.325,2.985-.60,.325,2.985+.60,.06); m.poly(B,bd,-.004,.004,XF([.125,0,0])); ring=bd.difference(bd.buffer(-.045)); m.poly('WHITE',ring,.0055,None,XF([.125,0,0]))
m.box(B,(.19,0,2.985),(.13,.30,.955),.03)
for z in zc:
    m.box(B,(.258,0,z),(.018,.285,.300),.012); m.lathe(B,[[(.118,0),(.118,.016),(.108,.018),(.106,.0)]],28,frame([.264,0,z],[1,0,0]))
    # hood: 285deg open below
    a=np.linspace(np.radians(-52),np.radians(232),25); L=np.interp(np.sin(a),[-.8,-.2,1],[.05,.13,.205]); r0,r1=.116,.121
    P=lambda r,x,rr:A([[.27+x_,r*np.cos(t),z+r*np.sin(t)*1.0] for t,x_ in zip(a,x)])
    o=np.stack([P(r1,0*L,0),P(r1*1.01,L,0)],1); i=np.stack([P(r0,0*L,0),P(r0*1.01,L,0)],1); m.grid(B,o); m.grid('PLASTIC_BLACK',i,flip=True)
    for k in range(24): m.quad(B,o[k,1],o[k+1,1],i[k+1,1],i[k,1])
nodes=[('signal',m,(0,0,0))]
for z,c in zip(zc,'RAG'):
    g=Mesh(); g.lathe('SIG_'+c,[[(.105,0),(.09,.010),(.06,.018),(.03,.022),(0,.023)]],28,frame([0,0,0],[1,0,0])); nodes.append(('sig_'+c.lower(),g,(.268,0,z)))
# push button unit, facing +X
m.box('PLASTIC_BLACK',(.088,0,1.13),(.075,.115,.30),.012); m.box('YELLOW',(.127,0,1.19),(.004,.095,.15),.0015); m.box(B,(.129,0,1.215),(.004,.07,.055),.0015); m.box('LAMP_RED_DARK',(.1315,0,1.215),(.002,.055,.022)); m.lathe('CHROME',[[(.030,0),(.030,.006),(.024,.009)],[(.022,.004),(.021,.012),(0,.014)]],20,frame([.126,0,1.045],[1,0,0]))
save('signal',nodes,None,None,lamp_nodes=['sig_r','sig_a','sig_g'],faces='+X',note='Pole 3.75 m. Change emissive on SIG_R / SIG_A / SIG_G to light a lamp.')
# ---------------- lamp
G='GALV'; m=Mesh(); m.lathe(G,[[(.092,0),(.088,.02),(.084,.05),(.084,1.55)],[(.084,1.55),(.080,1.60),(.060,1.66),(.057,1.70)],[(.057,1.70),(.038,7.55)]],24)
m.box(G,(.080,0,.85),(.012,.095,.50),.004); m.box('SHUT',(.0795,0,.85),(.011,.103,.508)); m.cyl('STEEL',(.084,0,.98),(.088,0,.98),.012,n=8)
t=np.linspace(0,np.pi/2*.97,9); arm=[(0,0,7.45),(0,0,7.55)]+[(.55*(1-np.cos(a)),0,7.55+.55*np.sin(a)) for a in t[1:]]+[(.80,0,8.115),(1.02,0,8.125)]; m.tube(G,arm,.030,14); m.lathe(G,[[(.038,7.50),(.044,7.505),(.044,7.62),(.032,7.65)]],20)
hd=Polygon([(-.05,-.045),(.06,-.115),(.18,-.15),(.50,-.145),(.60,-.10),(.62,0),(.60,.10),(.50,.145),(.18,.15),(.06,.115),(-.05,.045)]).buffer(.012).buffer(0)
def loft(rings,mat):
    K=A(rings); m.grid(mat,np.concatenate([K,K[:,:1]],1).transpose(1,0,2)[::1],closeu=False)
c=A(hd.exterior.coords)[:-1]; c=c if hd.exterior.is_ccw else c[::-1]; o=c.mean(0); R=lambda s,z:[(1.0+o[0]+(x-o[0])*s,o[1]+(y-o[1])*s,z) for x,y in c]
loft([R(.94,8.075),R(1,8.09),R(1,8.12),R(.95,8.145),R(.78,8.17),R(.4,8.185),R(.02,8.19)],'GALV'); 
m.flat('GALV',[[A(R(.94,8.075))[i],A(R(.94,8.075))[i-1],[1.0+o[0],0,8.075]] for i in range(len(c))]); m.poly('LENS',rb(1.16,-.105,1.50,.105,.03),0,None,np.diag([1,-1,-1,1.])@frame([0,0,-8.071],[0,0,1])); m.cyl('PLASTIC_BLACK',(1.10,0,8.17),(1.10,0,8.215),.035,n=14,bev=.008)
for x in np.linspace(1.20,1.46,7):
    for y in(-.06,0,.06): m.lathe('LAMP_BULB',[[(.014,0),(.008,.006),(0,.007)]],6,frame([x,y,8.0705],[0,0,-1]))
save('lamp',m,None,None,note='LED lantern on +X arm; column 8.2 m to the top')
# ---------------- guard rail
def post(m,x):
    m.box(B,(x,0,.555),(.05,.05,1.11),.004); m.box(B,(x,0,1.114),(.056,.056,.010),.003); m.box(B,(x,0,.006),(.11,.11,.012),.003)
    for a,b in((1,1),(1,-1),(-1,1),(-1,-1)): m.cyl('STEEL',(x+a*.041,b*.041,.012),(x+a*.041,b*.041,.022),.008,n=6)
m=Mesh(); post(m,0); x0,x1=.055,1.845
for z,h in((1.045,.04),(.865,.03),(.13,.03)): m.box(B,((x0+x1)/2,0,z),(x1-x0,.03,h),.003)
for x in(x0+.013,x1-.013): m.box(B,(x,0,.585),(.025,.03,.95),.003)
for z in(1.0,.25):
    for x in(.0375,1.8625): m.box('STEEL',(x,0,z),(.035,.012,.03),.002)
n=16
for i in range(1,n): x=x0+.013+(x1-x0-.026)*i/n; m.cyl(B,(x,0,.14),(x,0,.855),.0065,n=8,cap=False)
for i in range(3): x=x0+.013+(x1-x0-.026)*(i+1)/4; m.cyl(B,(x,0,.87),(x,0,1.03),.0065,n=8,cap=False)
save('railing',m,None,None,note='Repeat every 1.9 m along +X, close with railpost.glb'); m=Mesh(); post(m,0); save('railpost',m)
# ---------------- bollard
m=Mesh(); m.lathe(B,[[(.115,0),(.115,.10),(.110,.115)],[(.110,.115),(.092,.125),(.086,.15)],[(.086,.15),(.066,.72)],[(.066,.72),(.080,.728),(.084,.742),(.080,.756),(.068,.764)],[(.068,.764),(.060,.79),(.058,.825)],[(.058,.825),(.076,.833),(.082,.848),(.076,.863),(.060,.872)],[(.060,.872),(.072,.895),(.076,.925),(.068,.96),(.046,.987),(.02,.997),(0,.999)]],28)
m.lathe('WHITE',[[(.0752,.565),(.0725,.645)]],28); save('bollard',m)
# ---------------- litter bin
m=Mesh(); a=np.linspace(0,2*np.pi,73); fl=.262+.006*(np.arange(73)%3==0); m.lathe(B,[[(.27,0),(.27,.05),(.262,.065)]],36)
P=A([[(fl[i]*np.cos(t),fl[i]*np.sin(t),z) for z in(.065,.80)] for i,t in enumerate(a)]); m.grid('GREY_PAINT',P)
m.lathe('GREY_PAINT',[[(.262,.80),(.276,.805),(.280,.82),(.276,.835),(.262,.84)],[(.262,.84),(.250,.845),(.245,.80)]],36); m.lathe('DARK',[[(0,.70),(.245,.70)]],24)
m.lathe('SHUT',[[(.245,.84),(.245,.70)]],24)
for k in range(4): t=k*np.pi/2+np.pi/4; w=.30; aa=np.linspace(t-w,t+w,5); g=lambda r,z:A([(r*np.cos(q),r*np.sin(q),z) for q in aa]); m.grid('GREY_PAINT',np.stack([g(.262,.83),g(.262,1.08)],1)); m.grid('GREY_PAINT',np.stack([g(.245,.83),g(.245,1.08)],1),flip=True); [m.quad('GREY_PAINT',*(p if s else p[::-1])) for s,e in((0,0),(1,-1)) for p in[[g(.262,.83)[e],g(.245,.83)[e],g(.245,1.08)[e],g(.262,1.08)[e]]]]
m.lathe('GREY_PAINT',[[(.245,1.08),(.276,1.08)],[(.276,1.08),(.282,1.09),(.282,1.115),(.274,1.125)],[(.274,1.125),(.255,1.16),(.20,1.20),(.11,1.225),(.0,1.232)]],36); m.lathe('STEEL',[[(.075,1.2285),(.072,1.240),(0,1.242)]],20)
m.lathe('YELLOW',[[(.2835,1.095),(.2835,1.11)]],36); m.lathe('DARK',[[(.245,.70),(.18,.74),(.0,.76)]],20)
save('bin',m,dict(GREY_PAINT=((.022,.024,.026),1,.1,.42,{})))
# ---------------- pillar box
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(256,320),(238,238,232)); d=ImageDraw.Draw(im); f=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',s); d.rectangle((0,0,256,52),fill=(150,14,16)); d.text((128,27),'COLLECTIONS',font=f(28),fill='white',anchor='mm')
for i,(l,r) in enumerate((('Monday to Friday','5.30pm'),('Saturday','12 noon'),('Sunday','none'))): d.text((14,82+i*44),l,font=f(18),fill=(30,30,30),anchor='lm'); d.text((242,82+i*44),r,font=f(18),fill=(30,30,30),anchor='rm'); d.line((14,104+i*44,242,104+i*44),fill=(170,170,165))
for i in range(6): d.line((14,222+i*14,242-(i%3)*34,222+i*14),fill=(120,120,118),width=3)
b=io.BytesIO(); im.save(b,'JPEG',quality=88); R='RED_PAINT'; m=Mesh()
m.lathe(B,[[(.262,0),(.262,.16),(.255,.18),(.235,.19)]],40); m.lathe(R,[[(.235,.19),(.228,.21),(.225,.24)],[(.225,.24),(.225,1.26)],[(.225,1.26),(.232,1.268),(.234,1.285),(.228,1.30)],[(.228,1.30),(.228,1.345)],[(.228,1.345),(.262,1.36),(.268,1.375)]],40)
N=96; a=np.linspace(0,2*np.pi,N+1); r_=.268+.006*np.cos(a*24); m.grid(R,A([[(r*np.cos(t),r*np.sin(t),z) for z in(1.375,1.425)] for r,t in zip(r_,a)])); m.lathe(R,[[(.268,1.425),(.262,1.44),(.235,1.455)],[(.235,1.455),(.20,1.49),(.13,1.525),(.05,1.54),(0,1.542)]],40)
def patch(mat,y0,y1,z0,z1,r,n=8,uv=False): # curved patch on barrel facing -X
    t=np.linspace(y0,y1,n+1)/.225; P=A([[(-r*np.cos(q),r*np.sin(q),z) for z in(z0,z1)] for q in t]); U=A([[(1-i/n if 0 else i/n,1),(i/n,0)] for i in range(n+1)])[::-1]; m.grid(mat,P,flip=True,uv=U)
def edge(y0,y1,z0,z1,r,w): patch('SHUT',y0,y1,z0,z0+w,r); patch('SHUT',y0,y1,z1-w,z1,r); patch('SHUT',y0,y0+w,z0,z1,r,1); patch('SHUT',y1-w,y1,z0,z1,r,1)
edge(-.165,.165,.33,1.08,.2262,.005); patch('SHUT',-.115,.115,1.150,1.185,.2262)
t=np.linspace(-.135,.135,11)/.225; H=lambda r0,z:A([(-r0*np.cos(q),r0*np.sin(q),z) for q in t]); m.grid(R,np.stack([H(.225,1.215),H(.243,1.21),H(.256,1.195),H(.258,1.185)],1),flip=True); m.grid(R,np.stack([H(.258,1.185),H(.225,1.188)],1),flip=True); m.grid(R,np.stack([H(.225,1.140),H(.240,1.143)],1),flip=True); m.grid(R,np.stack([H(.240,1.143),H(.236,1.152),H(.225,1.153)],1),flip=True)
patch('CHROME',-.088,.088,.80,1.035,.2275); patch('NOTICE',-.080,.080,.808,1.027,.2285,uv=True); m.cyl('CHROME',(-.222,.125,.70),(-.236,.127,.70),.017,n=16); m.cyl('SHUT',(-.234,.127,.70),(-.2365,.127,.70),.005,n=8)
for z in(.45,.95): m.cyl(R,(-.155,-.172,z-.04),(-.155,-.172,z+.04),.010,n=8)
save('postbox',m,dict(NOTICE=((1,1,1),1,0,.3,dict(tex='notice'))),dict(notice=(b.getvalue(),'image/jpeg')),faces='-X (aperture)')
# ---------------- shelter  (long along y, open -X, back +X)
m=Mesh(); F='DARK_FRAME'; bx=.55
for y in(-2.15,-.72,.72,2.15): m.box(F,(bx,y,1.17),(.07,.07,2.34),.008); m.box(F,(bx,y,.008),(.16,.16,.016),.004)
for y in(-2.15,-.72,.72,2.15): # roof brackets
    m.tube(F,[(bx,y,2.24),(bx-.25,y,2.345),(-.35,y,2.40),(-.80,y,2.415)],[.034,.034,.026,.018],8)
for z,h in((.14,.05),(2.12,.06)): m.box(F,(bx,0,z),(.045,4.30,h),.006)
xs=np.linspace(-.85,.72,9); zz=lambda x:2.455-.05*((x+.1)/.8)**2
top=A([[(x,y,zz(x)+.012) for y in(-2.2,2.2)] for x in xs]); m.grid('ROOF_GLASS',top); m.grid('ROOF_GLASS',top-A([0,0,.012]),flip=True)
for y in(-2.2,2.2,-.72,.72): m.tube(F,[(x,y,zz(x)+.004) for x in xs],.020 if abs(y)>2 else .014,6)
for x in(-.85,.72): m.box(F,(x,0,zz(x)+.0),(.07,4.44,.06),.012)
for a,b_ in((-2.10,-.77),(-.67,.67),(.77,2.10)): m.box('PANEL_GLASS',(bx,(a+b_)/2,1.13),(.010,b_-a,1.90)); [m.box('STEEL',(bx-.008,y,z),(.03,.05,.05),.006) for y in(a+.0,b_-.0) for z in(.35,1.9)]
for z in(1.40,1.50): # visibility manifestation
    for a,b_ in((-2.08,-.79),(-.65,.65),(.79,2.08)): m.box('WHITE',(bx-.0062,(a+b_)/2,z),(.0015,b_-a,.012))
# end panel (far end) with frame, glass
for y in(2.15,): m.box(F,(-.55,y,1.17),(.06,.06,2.34),.008); m.box(F,(-.55,y,.008),(.15,.15,.016),.004); m.box(F,(0,y,.16),(1.05,.05,.05),.006); m.box(F,(0,y,2.12),(1.05,.05,.05),.006); m.box('PANEL_GLASS',(0,y,1.14),(1.03,.010,1.90)); m.tube(F,[(-.55,y,2.3),(-.55,y,2.44)],.028,8)
# bench: sloping perch planks on brackets
for y in(-1.35,-.45,.45,1.35): m.box(F,(bx-.14,y,.50),(.26,.035,.05),.006); m.box(F,(bx-.02,y,.42),(.03,.035,.20),.005)
for i in range(3): m.box('SEAT_RED',(bx-.075-.092*i,0,.545-.004*i),(.084,3.1,.032),.010)
for y in(-.5,.5): m.box('STEEL',(bx-.16,y,.64),(.25,.03,.018),.006); m.box('STEEL',(bx-.27,y,.60),(.02,.03,.09),.005); m.box('STEEL',(bx-.05,y,.60),(.02,.03,.09),.005)
# timetable case
m.box(F,(bx-.03,-1.44,1.45),(.03,.50,.72),.008); m.box('PAPER',(bx-.0465,-1.44,1.45),(.002,.44,.66)); [m.box('INK',(bx-.0482,-1.44+dy,1.70-.045*k),(.001,w,.006)) for k in range(11) for dy,w in((-.12,.16),(.09,.20))]
save('shelter',m,dict(DARK_FRAME=((.018,.020,.023),1,.4,.38,{}),ROOF_GLASS=((.25,.30,.32),.55,0,.12,{}),SEAT_RED=((.35,.015,.015),1,0,.38,{}),PAPER=((.75,.75,.72),1,0,.5,{}),INK=((.05,.06,.12),1,0,.6,{})),None,note='Long axis Z, open side -X')
# ---------------- bike + stand
m=Mesh(); a=np.linspace(0,np.pi/2,6); st=[(-.375,0,0),(-.375,0,.62)]+[(-.375+.13*(1-np.cos(t)),0,.62+.13*np.sin(t)) for t in a[1:]]; st=st+[(-x,y,z) for x,y,z in st[::-1]]; m.tube('STEEL',st,.024,12); [m.lathe('STEEL',[[(.07,0),(.07,.008),(.026,.012)]],18,frame([x,0,0],[0,0,1])) for x in(-.375,.375)]
b_=Mesh(); R=.335; r0=R-.016; FR,RR=A([-.52,0,R]),A([.50,0,R]); FC='BIKE_FRAME'
for c in(FR,RR):
    q=np.linspace(0,2*np.pi,37)[:-1]; ring=lambda r:[(c[0]+r*np.cos(t),0,c[2]+r*np.sin(t)) for t in q]; b_.tube('TYRE',ring(r0),.0165,8,closed=True); b_.lathe('ALLOY',[[(R-.045,-.010),(R-.031,-.012),(R-.026,-.009)],[(R-.026,.009),(R-.031,.012),(R-.045,.010)],[(R-.045,.010),(R-.045,-.010)]],36,frame(c,[0,1,0])); b_.lathe('STEEL',[[(.018,-.032),(.012,-.026),(.012,.026),(.018,.032)]],12,frame(c,[0,1,0])); b_.cyl('STEEL',c-A([0,.055,0]),c+A([0,.055,0]),.006,n=8)
    for i in range(28): t=i*2*np.pi/28; sg=1 if i%2 else -1; t2=t+(.42 if (i//2)%2 else -.42); b_.tube('STEEL',[(c[0]+.017*np.cos(t2),sg*.030,c[2]+.017*np.sin(t2)),(c[0]+(R-.044)*np.cos(t),0,c[2]+(R-.044)*np.sin(t))],.0011,3,cap=False)
    q=np.linspace(*((np.radians(38),np.radians(195)) if c is RR else(np.radians(5),np.radians(150))),14); W=[-.024,-.016,0,.016,.024]; hz=[-.010,-.002,.002,-.002,-.010]
    if c is RR: q=np.linspace(np.radians(-10),np.radians(150),14)
    G=A([[(c[0]+(R+.018+h)*np.cos(t),w,c[2]+(R+.018+h)*np.sin(t)) for w,h in zip(W,hz)] for t in q]); b_.grid('PLASTIC_BLACK',G,flip=True); b_.grid('PLASTIC_BLACK',G-A([0,0,0.0]),flip=False)
BB,ST,HT,HB=A([.075,0,.285]),A([.235,0,.735]),A([-.335,0,.775]),A([-.375,0,.645]); up=(ST-BB)/np.linalg.norm(ST-BB); hd_=(HT-HB)/np.linalg.norm(HT-HB)
T=lambda mt,p,r,n=10:b_.tube(mt,p,r,n)
T(FC,[BB,ST],.0155); T(FC,[ST-up*.035,HT-hd_*.02],.0145); T(FC,[BB,HB+hd_*.02],.0175); T(FC,[HB-hd_*.008,HT+hd_*.012],.020,12); b_.cyl(FC,BB-A([0,.036,0]),BB+A([0,.036,0]),.021,n=14)
for s in(1,-1): T(FC,[ST-up*.03+A([0,s*.012,0]),(ST+RR)/2+A([0,s*.035,0]),RR+A([0,s*.052,0])],.0075,8); T(FC,[BB+A([.02,s*.018,0]),(BB+RR)/2+A([-.05,s*.034,0]),RR+A([0,s*.052,0])],.0085,8); T(FC,[HB-hd_*.02+A([0,s*.034,0]),HB-hd_*.12+A([0,s*.048,0]),(HB-hd_*.12)*.35+FR*.65+A([-.004,s*.048,0]),FR+A([0,s*.048,0])],[.012,.0115,.010,.007],8)
b_.box(FC,HB-hd_*.02,(.034,.085,.022),.009)
sp=ST+up*.10; T('ALLOY',[ST-up*.03,sp],.0128); b_.lathe('STEEL',[[(.0185,-.012),(.0185,.012)]],12,frame(ST,up))
xs=np.linspace(-1,1,13); G=[]  # saddle
for u in xs:
    w=.018+.060*(0.5+0.5*np.tanh((u-.25)*4)); th=np.linspace(-np.pi/2,np.pi/2,9); xx=sp[0]+.02+.135*u; z0=sp[2]+.045+.012*u*u-.004*u; e=(1-abs(u)**8)**.5 if abs(u)<1 else .05; G.append([(xx,w*e*np.sin(t),z0-.034*(1-np.cos(t)**.8)) for t in th])
G=A(G); b_.grid('PLASTIC_BLACK',G); b_.grid('PLASTIC_BLACK',G*A([1,.96,1])-A([0,0,.012]),flip=True)
for s in(1,-1): T('STEEL',[sp+A([-.09,s*.012,.032]),sp+A([-.04,s*.022,.005]),sp+A([.05,s*.022,.005]),sp+A([.12,s*.035,.028])],.0035,5)
sm=HT+hd_*.05; T('PLASTIC_BLACK',[HT,sm],.0165,12); cl=sm+A([-.075,0,.018]); T('PLASTIC_BLACK',[sm-hd_*.012,cl],.014,10); b_.cyl('PLASTIC_BLACK',cl-A([0,.022,0]),cl+A([0,.022,0]),.020,n=12)
T('BLACK_PAINT',[cl+A([.035,-.31,.012]),cl+A([.012,-.17,.008]),cl+A([0,-.06,0]),cl+A([0,.06,0]),cl+A([.012,.17,.008]),cl+A([.035,.31,.012])],.0115,10)
for s in(1,-1):
    T('RUBBER',[cl+A([.022,s*.20,.010]),cl+A([.035,s*.315,.012])],.0165,10); b_.box('PLASTIC_BLACK',cl+A([-.004,s*.165,.0]),(.035,.03,.03),.008); T('STEEL',[cl+A([-.02,s*.165,-.004]),cl+A([-.045,s*.20,-.012]),cl+A([-.028,s*.285,-.016])],.005,6)
    T('RUBBER',[cl+A([-.02,s*.16,0]),cl+A([-.08,s*.10,-.02]),HT+A([-.03,s*.03,-.03]),HB+A([-.03+.02,s*.02,-.02]) if s>0 else HT+A([.06,-.02,-.035])],.0025,5)
# drivetrain on +Y (offside: right)
cr=lambda r,z,n=36:[(r,z)]
fr=frame(BB,[0,1,0]); b_.lathe('STEEL',[[(.050,.040),(.085,.040)],[(.085,.040),(.088,.042),(.085,.044)],[(.085,.044),(.050,.044)]],40,fr); b_.lathe('BLACK_PAINT',[[(.0,.050),(.03,.050)],[(.03,.05),(.052,.0445)]][::1],16,fr)
b_.lathe('STEEL',[[(.012,.030),(.045,.030),(.045,.040),(.012,.044)]],24,frame(RR,[0,1,0]))
d=RR-BB; ch=[]; 
for t in np.linspace(np.pi*.48,np.pi*1.52,14): ch.append(BB+A([.087*np.cos(t),.042,.087*np.sin(t)]))
for t in np.linspace(-np.pi*.47,np.pi*.47,10): ch.append(RR+A([.046*np.cos(t),.042,.046*np.sin(t)]))
b_.tube('STEEL',ch,.0042,4,closed=True)
ca=np.radians(20)
for s in(1,-1):
    e=BB+s*A([.17*np.cos(ca),0,-.17*np.sin(ca)])+A([0,s*.068,0]); T('ALLOY',[BB+A([0,s*.05,0]),e],[.013,.009],8); b_.box('PLASTIC_BLACK',e+A([0,s*.055,0]),(.085,.09,.022),.006); b_.cyl('STEEL',e,e+A([0,s*.02,0]),.007,n=8)
b_.box('LAMP_RED',ST+up*.05+A([.026,0,0]),(.022,.035,.045),.006); b_.box('PLASTIC_BLACK',cl+A([-.03,.0,-.035]),(.05,.04,.035),.01); b_.lathe('LENS',[[(.015,0),(0,.004)]],12,frame(cl+A([-.056,0,-.035]),[-1,0,0])); 
# bike rests against the stand, leaning 4 degrees; front wheel turned is skipped
t=np.radians(4.5); L=np.eye(4); L[:3,:3]=[[1,0,0],[0,np.cos(t),-np.sin(t)],[0,np.sin(t),np.cos(t)]]; L[:3,3]=(-.02,-.098,.001); L2=L.copy(); L2[1,3]=.098+0
L[:3,:3]=[[1,0,0],[0,np.cos(t),np.sin(t)],[0,-np.sin(t),np.cos(t)]]; m.merge(b_,L)
# D-lock round frame and stand
y0=-.06; m.tube('BLACK_PAINT',[(-.355,.045,.50),(-.355,.045,.64)],.012,8) if 0 else None
ul=[(-.30,-.125,.60),(-.30,.0,.60),(-.30,.045,.61),(-.31,.06,.66),(-.32,.045,.71),(-.32,.0,.72),(-.32,-.105,.72)]; m.tube('RUBBER',ul,.0085,8); m.cyl('PLASTIC_BLACK',(-.297,-.12,.575),(-.323,-.115,.745),.015,n=10)
save('bikestand',m,dict(BIKE_FRAME=((.02,.075,.12),1,.2,.28,dict(coat=1))),None,note='Stand along X, bicycle leaning on it, front -X')
# ---------------- cabinet: doors face -X, long along y
m=Mesh(); G='GREEN_PAINT'; m.box('CONCRETE',(0,0,.04),(.44,1.26,.08),.008); m.box('DARK',(0,0,.10),(.36,1.16,.06)); m.box(G,(.005,0,.70),(.36,1.18,1.18),.008); m.box(G,(-.005,0,1.312),(.44,1.26,.035),.010); m.box(G,(-.005,0,1.338),(.36,1.16,.03),.012)
for s in(1,-1):
    m.box('SHUT',(-.1755,s*.29,.70),(.006,.578,1.12)); m.box(G,(-.182,s*.29,.70),(.018,.564,1.106),.005)
    for z in(.30,1.10): m.box('STEEL',(-.186,s*.575,z),(.016,.018,.07),.004)
    for k in range(7): z=1.13-k*.028; P=A([[(-.191,s*.29-.15,z-.010),(-.200,s*.29-.15,z-.008),(-.191,s*.29-.15,z+.010)],[(-.191,s*.29+.15,z-.010),(-.200,s*.29+.15,z-.008),(-.191,s*.29+.15,z+.010)]]); m.quad('SHUT',P[1,0],P[0,0],P[0,1],P[1,1]); m.quad(G,P[1,1],P[0,1],P[0,2],P[1,2])
m.box('PLASTIC_BLACK',(-.194,.045,.72),(.012,.035,.16),.004); m.cyl('STEEL',(-.198,.045,.76),(-.206,.045,.76),.010,n=10); m.box('STEEL',(-.2,.045,.69),(.012,.018,.08),.005)
m.box('YELLOW',(-.1918,-.42,.86),(.0015,.075,.065)); m.poly('SHUT',Polygon([(-.442,.835),(-.398,.835),(-.42,.880)]),0,None,frame([-.1929,0,0],[-1,0,0],[0,-1,0])@np.diag([-1,1,1,1.])) if 0 else m.flat('SHUT',[[(-.193,-.398,.837),(-.193,-.442,.837),(-.193,-.42,.882)]])
save('cabinet',m,dict(CONCRETE=((.32,.31,.29),1,0,.9,{})),None,faces='-X (doors), long along Z')
json.dump(out,open('_street.json','w'))
