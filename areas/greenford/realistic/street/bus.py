from cars import wheel,plate
from busparts import load
from lib import *
from PIL import Image,ImageDraw,ImageFont
S=10.6/11.27; SZ=4.35/4.30; DX=-.01
def T(V): return V*A([S,1,SZ])+A([DX*S,0,0])
D=load(); M=Mesh()
def add(k,mat,keep=None):
    V,N,_=D[k]; c=V.mean(1)
    if keep is not None: q=keep(c); V,N=V[q],N[q]
    M.add(mat,T(V),N/A([S,1,SZ]))
add('BUS_pintura','RED_PAINT'); add('BUS_vidrio','GLASS'); add('BUS_negro','PLASTIC_BLACK'); add('BUS_faros','LAMP_BULB'); add('BUS_pilotos','LAMP_RED'); add('BUS_ambar','LAMP_AMBER'); add('BUS_metal','STEEL')
add('BUS_blanco','LAMP_BULB',lambda c:(c[:,0]>5.6)&(abs(c[:,1])>.55)); add('BUS_amarillo','POLE_YELLOW',lambda c:abs(c[:,1])<1.24); add('BUS_amarillo','PLASTIC_BLACK',lambda c:abs(c[:,1])>=1.24); add('BUS_interior','BUS_TRIM'); add('BUS_suelo','FLOOR'); add('BUS_asiento','BUS_SEAT')
im=Image.new('RGB',(1024,192),(4,4,4)); d=ImageDraw.Draw(im); F='/usr/share/fonts/truetype/adf/GilliusADFNo2-Bold.otf'
d.text((24,96),'E6',font=ImageFont.truetype(F,176),fill=(255,214,120),anchor='lm'); d.text((262,100),'Greenford Station',font=ImageFont.truetype(F,85),fill=(255,214,120),anchor='lm'); b=io.BytesIO(); im.save(b,'JPEG',quality=90)
imgs=dict(blind=(b.getvalue(),'image/jpeg'),pf=plate('IG21 QBU',0),pr=plate('IG21 QBU',1)); mats=dict(BLIND=((1,1,1),1,0,.3,dict(tex='blind',emtex='blind',k=.9)),PLATE_FRONT=((1,1,1),1,0,.35,dict(tex='pf')),PLATE_REAR=((1,1,1),1,0,.35,dict(tex='pr')),GLASS=((.012,.016,.018),.44,0,.04,{}),BUS_TRIM=((.30,.29,.27),1,0,.7,{}))
R_=D['BUS_rotulo'][0].reshape(-1,3); lo,hi=T(R_.min(0)),T(R_.max(0)); # letter plane: fit slope
c=R_[:,2]; low=R_[c<c.min()+.05][:,0].min(); up=R_[c>c.max()-.05][:,0].min(); x0,x1=low*S+DX*S-.012,up*S+DX*S-.012; zc=(lo[2]+hi[2])/2; w,h=1.72,1.72*192/1024; sl=(x1-x0)/(hi[2]-lo[2]); X=lambda z:x0+sl*(z-lo[2])
za,zb=zc-h/2,zc+h/2; M.quad('BLIND',(X(za),w/2,za),(X(za),-w/2,za),(X(zb),-w/2,zb),(X(zb),w/2,zb),uv=[(0,1),(1,1),(1,0),(0,0)]); print('blind',x0,x1,lo,hi)
for x,sg,mt,y0 in((-5.625*S-.012,-1,'PLATE_FRONT',0),(5.655*S+.004,1,'PLATE_REAR',.05)):
    m=Mesh(); m.box('PLASTIC_BLACK',(0,0,-.012),(.535,.125,.022),.004); a,b_=.26,.0555; m.quad(mt,(-a,-b_,.0012),(a,-b_,.0012),(a,b_,.0012),(-a,b_,.0012),uv=[(0,1),(1,1),(1,0),(0,0)]); M.merge(m,frame([x,y0,.50],[sg,0,0],[0,sg,0]))
# headlamp bezels and lenses
V=T(D['BUS_faros'][0]); 
for sg in(1,-1):
    q=V[V.mean(1)[:,1]*sg>0].reshape(-1,3); c=(q.min(0)+q.max(0))/2; r=(q[:,2].max()-q[:,2].min())/2; fr=frame([q[:,0].min()-.004,c[1],c[2]],[-1,sg*.0,0]); M.lathe('CHROME',[[(r*1.10,-.03),(r*1.12,.004),(r*1.02,.014),(r*.95,.0)]],24,fr); M.lathe('LAMP_CLEAR',[[(r,.004),(r*.6,.02),(0,.026)]],20,fr); M.lathe('CHROME',[[(r*.45,.001),(r*.35,.012),(0,.013)]],16,fr)
R=.475
for x in(-3.035,3.17):
    for sg in(1,-1):
        cx=x*S+DX*S; r=.565; a=np.linspace(-.35,np.pi+.35,17); G=A([[(cx+r*np.cos(t),sg*y,R+r*np.sin(t)) for y in(.62,1.215)] for t in a]); M.grid('DARK',G,flip=sg<0); M.flat('DARK',[[(cx,sg*.62,R),tuple(G[i][0]),tuple(G[i+1][0])][::sg] for i in range(16)])
def bw(front):
    w=wheel(R,.285,.28,'steel',30); f=.14-.022; m=Mesh(); m.lathe('STEEL',[[(.105,f-.02),(.105,f+.03),(.09,f+.055),(0,f+.065)]] if front else [[(.12,f-.02),(.12,f-.004),(.10,f+.01),(0,f+.015)]],20)
    for i in range(10): t=i*np.pi/5+.15; c=(.145*np.cos(t),.145*np.sin(t)); m.cyl('STEEL',(*c,f-.02),(*c,f+.022),.015,n=6)
    return w.merge(m,frame([0,0,0],[0,-1,0]))
nodes=[('body',M,(0,0,0))]; wc={}
for nm,x,sg in(('fl',-3.035,-1),('fr',-3.035,1),('rl',3.17,-1),('rr',3.17,1)):
    w=bw(nm[0]=='f'); w=w if sg<0 else Mesh().merge(w,np.diag([-1,-1,1,1.])); c=(x*S+DX*S,sg*1.03,R); nodes.append(('wheel_'+nm,w,c)); wc['wheel_'+nm]=[round(c[0],3),R,round(-c[1],3)]
r=write('bus.glb',nodes,mats,imgs); r['wheels']=dict(radius=R,centres_xyz=wc,axis='z'); print(r); json.dump({'bus.glb':r},open('_bus.json','w'))
