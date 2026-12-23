from cars import *
ws=P_([(1.15,-1.93),(1.28,-1.76),(1.50,-1.50),(1.75,-1.22),(1.98,-.93),(2.2,-.60)]); rs=P_([(1.0,2.60),(2.3,2.565)])
p=dict(L=5.28,W=2.02,H=2.26,wx=(-1.66,1.56),R=.345,gap=.050,rim=.212,tw=.215,track=1.74,tris=4200,van=1,mirror_black=1,wstyle='steel',
  plan=P_([(-2.64,.87),(-2.2,.955),(-1.7,.988),(-.6,.998),(1.5,1.0),(2.2,.995),(2.64,.975)]),belt=P_([(-2.0,1.16),(-1.0,1.18),(2.6,1.2)]),
  flank=P_([(.18,.07),(.30,.028),(.40,.012),(.50,.016),(.60,.022),(.75,.018),(.90,.006),(1.0,0),(1.2,.0),(1.4,.01),(2.3,.06)]),shoulder=P_([(-2.64,2.2),(-1.9,2.4),(2.6,2.5)]),tum=.6,sk=1.,flare=.018,
  deck=P_([(-2.64,.98),(-2.5,1.02),(-2.25,1.09),(-1.95,1.17),(-1.6,1.21),(2.6,1.21)]),crown=.08,ry=.55,ridge=.012,
  nose=P_([(.16,.13),(.28,.04),(.40,.006),(.55,0),(.75,.012),(.90,.045),(1.02,.10),(1.1,.17)]),ncurve=.24,tail=P_([(.2,.05),(.34,.01),(.45,0),(.6,.03),(1.0,.04),(2.3,.08)]),tcurve=.045,
  kst=.11,kn=.15,kt=.05,bot=P_([(-2.5,.25),(-2.1,.22),(1.9,.24),(2.64,.32)]),
  ghw=P_([(-2.0,.92),(-1.5,.965),(-.8,.985),(1.5,.99),(2.64,.975)]),tumble=.045,tcv=.055,roof=P_([(-1.3,1.99),(-.9,2.10),(-.5,2.17),(0,2.215),(.8,2.24),(2.0,2.235),(2.64,2.21)]),rcrown=.035,
  ws=ws,wcurve=.20,wsn=.68,rs=rs,rcurve=.025,rsn=1.,ksr=.13,kws=.11,krs=.05,kj=.02,
  dlo_z0=.02,dlo_top=.24,dlo_x=(-1.0,-.62),apil=.10,dlo_end=[(-.60,1.20),(-.59,1.5),(-.60,1.85)],pillars=[],
  ws_z=(1.255,1.965),ws_edge=lambda z:.075,ws_dip=.03,
  mirror=(-1.32,1.22,1),mirror_size=(.075,.115,.155),handles=[(-.72,1.06)],cabin=(-1.7,-.30),dash=(-1.30,1.19),floor=.55,whip=-.55,
  seats=[dict(x=-.78,y=.50,z=.86),dict(x=-.78,y=-.42,z=.86,W=.92,rear=True,back=.60)],nose_box=(.3,.90),plates=((.44,3,.0),(.70,2,.004)),reg='IY71 QZC',proj=[(.755,.87,.050)],darklamp=1,tcvx=0)
def regions(S,p,h):
    R=p['R']; S.cut(sbox(-9,0,9,.30),side,lambda n,c:n[:,2]<-.3,'UNDER')
    S.cut(unary_union([sbox(-9,0,-2.0,.36),sbox(-1.3,0,1.2,.33),sbox(1.9,0,9,.40)]),side,isside,'CLAD',only=['PAINT']); S.cut(rbox(-1.18,.60,1.12,.685,.02),side,isside,'MOULD',only=['PAINT']); S.cut(rbox(2.0,.60,2.55,.685,.02),side,isside,'MOULD',only=['PAINT'])
    C=corner(-h+.62,.30,-1); L=lambda n,c:c[:,0]<-h+.8; lamp=rnd(Polygon(spl([(.50,.80),(.75,.775),(1.0,.80),(1.18,.90),(1.30,1.03)]).tolist()+spl([(1.30,1.03),(1.12,1.035),(.85,.985),(.56,.92),(.50,.80)]).tolist()[1:]).buffer(0),.012); S.cut(lamp,C,L,'HEAD')
    S.cut(LineString([(.56,.822),(.75,.800),(.98,.825)]).buffer(.008),C,L,'DRLX',only=['HEAD']); S.tag[S.tag=='DRLX']='DRL'
    S.cut(Polygon([(-1,.05),(1.2,.05),(1.2,.50),(.80,.52),(.66,.64),(-1,.66)]),front,isfront,'CLAD',only=['PAINT']); S.cut(rnd(Polygon([(-1,.70),(.50,.70),(.56,.80),(.50,.89),(-1,.915)]),.03),front,isfront,'GRILLE',only=['PAINT'])
    for z in(.745,.80,.855): S.cut(sbox(-1,z-.010,.7,z+.010),front,isfront,'BARS',only=['GRILLE'])
    S.cut(rnd(Polygon([(-1,.50),(.52,.50),(.52,.60),(-1,.60)]),.02),front,isfront,'LOWER',only=['CLAD']); S.cut(rnd(Polygon([(-1,.27),(.62,.27),(.55,.37),(-1,.37)]),.02),front,isfront,'LOWER',only=['CLAD'])
    # cowl panel
    S.cut(sbox(-1.90,0,-1.72,.74),topv,lambda n,c:(n[:,2]>.4)&(c[:,2]<1.24)&(c[:,2]>1.1),'COWL',only=['PAINT'])
    # rear: lamps vertical at corners, bumper, door glass blanks
    Rr=lambda n,c:n[:,0]>.15; tl=rbox(.845,.92,.945,1.38,.02); C2=corner(h-.30,.60,1); tl=rnd(Polygon([(.52,.92),(1.12,.92),(1.12,1.36),(.52,1.36)]),.02); q=lambda n,c:c[:,0]>h-.45
    S.cut(tl,C2,q,'TAIL'); S.cut(sbox(.56,1.03,1.08,1.10),C2,q,'TAILW',only=['TAIL']); S.cut(sbox(.56,1.13,1.08,1.20),C2,q,'TAILA',only=['TAIL']); S.cut(tl.difference(tl.buffer(-.010)).union(sbox(0,1.02,2,1.03)).union(sbox(0,1.20,2,1.21)),C2,q,'TAILD',only=['TAIL','TAILW','TAILA'])
    S.cut(sbox(-1,.1,1.2,.52),front,isrear,'CLAD',only=['PAINT']); S.cut(rbox(.62,.42,.84,.45,.01),front,isrear,'REFL',only=['CLAD'])
    for a,b in((.09,.70),): S.cut(rbox(a,1.36,b,1.86,.05),front,isrear,'RSR',only=['PAINT']); S.cut(rbox(a+.03,1.39,b-.03,1.83,.03),front,isrear,'VG',only=['RSR'])
def extra(m,p,B):
    # rear door handle + hinges, side rail
    for sg in(1,-1):
        for z in(.75,1.30,1.95): q=B.surf((3,sg*.86,z),(-1,0,0)); m.box('PAINT',q+A([.004,0,0]),(.03,.07,.06),.008)
        xs=np.linspace(.62,2.42,7); pts=[B.surf((x,sg*1.3,1.13),(0,-sg,0)) for x in xs]; m.tube('SHUT',pts,.013,5)
    q=B.surf((3,-.10,1.02),(-1,0,0)); m.box('PLASTIC_BLACK',q+A([.008,0,0]),(.03,.13,.05),.01)
    m.quad('INTERIOR',(-.30,-.95,.4),(-.30,.95,.4),(-.30,.86,2.08),(-.30,-.86,2.08)); m.quad('INTERIOR',(-.30,.95,.4),(-.30,-.95,.4),(-.30,-.86,2.08),(-.30,.86,2.08))
if __name__=='__main__':
    h=p['L']/2; p['regions']=regions; p['extra']=extra; p['emit']=dict(MOULD=('PLASTIC_BLACK',.006,'PLASTIC_BLACK'),VG=('GLOSS_BLACK',-.004,'RUBBER'))
    p['shut_side']=[spl([(-1.20,.33),(-1.22,.62),(-1.32,.90),(-1.40,1.10),(-1.40,1.17)]),spl([(-.50,.33),(-.50,1.1),(-.505,1.6),(-.53,2.0)]),spl([(-.505,2.0),(-.75,1.975),(-.93,1.90)]),[(-1.20,.345),(-.50,.345)],
       spl([(.60,.33),(.60,1.2),(.59,2.06)]),[(-.50,2.06),(.59,2.06)],spl([(-2.17,.52),(-2.23,.64),(-2.27,.80)]),[(-.36,.88),(-.20,.88),(-.20,1.04),(-.36,1.04),(-.36,.88)],[(2.42,.55),(2.43,.92)],[(2.42,1.38),(2.41,2.08)]]
    p['shut_top']=[spl([(-h+.12,.62),(-2.35,.78),(-2.1,.845),(-1.80,.87)])]
    p['shut_rear']=[[(0.0,.52),(0.0,2.13)],[(-.1,2.135),(.86,2.10)],[(-.1,.53),(.95,.53)]]
    r=build('car_van',p,'car_van.glb'); json.dump({'car_van.glb':r},open('_van.json','w'))
