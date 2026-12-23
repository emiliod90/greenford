import numpy as np, cv2
from numpy.random import default_rng
R=default_rng(7); N=1024
def noise(n=N,beta=1.0,seed=0,lo=1):
    r=default_rng(seed); f=np.fft.fft2(r.normal(size=(n,n))); k=np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n)); k[0,0]=1
    f*=np.where(k<lo,0,k**-beta); f[0,0]=0; a=np.fft.ifft2(f).real; return a/a.std()
def norm(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s
    v=np.dstack([-dx,dy,np.ones_like(h)]); v/=np.linalg.norm(v,axis=2,keepdims=True); return v*.5+.5
def save(name,col,h,rough,s=1.2,q=88):
    cv2.imwrite(f'tex/{name}_c.jpg',(np.clip(col,0,1)[:,:,::-1]*255).astype('u1'),[1,q])
    n=norm(h,s); cv2.imwrite(f'tex/{name}_n.jpg',(n[:,:,::-1]*255).astype('u1'),[1,q])
    cv2.imwrite(f'tex/{name}_r.jpg',cv2.resize((np.clip(rough,0,1)*255).astype('u1'),(512,512)),[1,84])
Y,X=np.mgrid[0:N,0:N].astype('f4')
def bricks(cols,rows,joint,offs=.5,jit=1.2,seed=1,header=False):
    """returns id map, edge distance (px)"""
    ch=N/rows; wob=noise(beta=1.6,seed=seed+50)*jit; wob2=noise(beta=1.6,seed=seed+51)*jit
    yy=(Y+wob)%N; r=np.floor(yy/ch).astype(int)%rows; fy=yy-r*ch
    cw=N/cols; xx=(X+wob2+(r%2)*offs*cw)%N; c=np.floor(xx/cw).astype(int)%cols; fx=xx-c*cw
    d=np.minimum(np.minimum(fx,cw-fx),np.minimum(fy,ch-fy))-joint/2
    idm=r*cols+c
    return idm,d,rows*cols
def brick(name,pal,mortar,cols=8,rows=24,joint=6.5,seed=1,var=.10,offs=.5,rough=.86,depth=1.5,soot=.0,tone=.05):
    idm,d,n=bricks(cols,rows,joint,offs,seed=seed); r=default_rng(seed)
    pc=np.array(pal)[r.integers(0,len(pal),n)]*(1+r.normal(0,var,(n,1)))
    m=np.clip(d/2.2+.5,0,1)[:,:,None]; fine=noise(beta=.45,seed=seed+2); mid=noise(beta=1.3,seed=seed+3); 
    face=pc[idm]*(1+tone*fine[:,:,None]+(.07 if var>.03 else .015)*mid[:,:,None])
    pits=np.clip(noise(beta=.7,seed=seed+9)-2.0,0,1); face*=(1-.45*pits)[:,:,None]
    mo=np.array(mortar)*(1+.09*fine+.1*mid)[:,:,None]
    col=face*m+mo*(1-m); col*=1-soot*np.clip(noise(beta=1.9,seed=seed+4),0,2)[:,:,None]
    h=np.clip(d/3.5,-.2,1)*depth+(r.normal(0,.25,n))[idm]*m[:,:,0]+fine*.12-pits*.5
    save(name,col,h,rough+.05*fine*m[:,:,0]+.08*(1-m[:,:,0])); return
brick('redbrick',[(.50,.19,.11),(.56,.23,.13),(.45,.16,.10),(.60,.27,.16),(.40,.15,.10)],(.50,.44,.38),seed=11)
brick('brownbrick',[(.27,.17,.12),(.32,.20,.14),(.22,.14,.11),(.36,.23,.16),(.19,.13,.11)],(.38,.34,.30),seed=21)
brick('bluebrick',[(.17,.17,.20),(.21,.21,.235),(.14,.14,.165),(.26,.25,.27),(.30,.28,.27)],(.33,.32,.31),seed=31,rough=.62,soot=.12)
brick('whitebrick',[(.72,.68,.58),(.66,.62,.53),(.76,.72,.63)],(.50,.47,.42),seed=41,var=.05)
brick('buffstone',[(.50,.43,.31),(.55,.47,.34),(.46,.39,.28),(.58,.51,.38)],(.33,.29,.23),cols=4,rows=8,joint=9,seed=51,var=.07,soot=.16,tone=.07,depth=1.6)
brick('slabs',[(.47,.455,.43),(.43,.42,.40),(.51,.49,.46),(.40,.385,.365)],(.20,.19,.175),cols=2,rows=3,joint=8,seed=61,var=.05,soot=.10,depth=1.0,tone=.06)
brick('blockpave',[(.42,.24,.19),(.37,.21,.17),(.46,.28,.22),(.34,.22,.19)],(.20,.17,.15),cols=10,rows=20,joint=5,seed=71,soot=.12,depth=1.2,tone=.07)
brick('creamtile',[(.80,.75,.60),(.78,.73,.58),(.82,.77,.63)],(.52,.48,.40),cols=8,rows=8,joint=4,offs=0,seed=81,var=.015,rough=.2,depth=.7,tone=.012)
# roof tiles
idm,d,n=bricks(10,16,3,seed=91); r=default_rng(91); ch=N/16; fy=(Y%ch)/ch
pc=np.array([(.34,.15,.10),(.29,.13,.09),(.38,.18,.12),(.26,.13,.10)])[r.integers(0,4,n)]*(1+r.normal(0,.09,(n,1)))
f=noise(beta=.5,seed=92); mos=np.clip(noise(beta=1.6,seed=93)-.8,0,1)
col=pc[idm]*(1+.07*f)[:,:,None]*(.55+.45*np.clip(fy*5,0,1))[:,:,None]*np.clip(d/2+.6,.4,1)[:,:,None]; col=col*(1-.35*mos[:,:,None])+np.array([.22,.22,.13])*.35*mos[:,:,None]
save('rooftile',col,fy*4+np.clip(d,-1,2)*.4+f*.1,.85+0*f,s=1.0)
# asphalt
s=noise(beta=.15,seed=101); m1=noise(beta=1.7,seed=102); m2=noise(beta=1.0,seed=103,lo=6)
v=.155*(1+.20*s+.10*m1+.05*m2); st=np.clip(s-1.7,0,1.5); v=v+st*.10
cr=np.abs(noise(beta=1.9,seed=104,lo=3)); cr=np.clip(1-cr/.012,0,1)*(noise(beta=2,seed=105)>.5); v*=1-.4*cr
save('asphalt',np.dstack([v*1.03,v,v*.965]),s*.55-cr*2,.90-.08*st+.02*m1,s=.8)
# concrete
f=noise(beta=.6,seed=111); m=noise(beta=1.8,seed=112); g=noise(beta=1.2,seed=113)
streak=cv2.GaussianBlur(np.tile(default_rng(5).normal(size=(1,N)),(N,1)).astype('f4'),(5,1),0)*3+noise(beta=1.5,seed=114)*.6
v=1+.045*f+.07*m+.05*g-.06*np.clip(streak,0,3); pit=np.clip(noise(beta=.8,seed=115)-2.3,0,1)
save('concrete',np.dstack([v*.60,v*.575,v*.52])*(1-.4*pit)[:,:,None],f*.35+m*.3-pit*3,.85+.04*g,s=.8)
v=1+.02*f+.035*m; save('plain',np.dstack([v*.9]*3),f*.08+m*.06,.55+.05*g+.04*m,s=.6)
# grass
a=noise(beta=.35,seed=121); b=noise(beta=1.5,seed=122); t=np.clip(.5+.18*a+.16*b,0,1)[:,:,None]
save('grass',np.array([.10,.16,.045])*(1-t)+np.array([.29,.35,.12])*t,a,.95+0*a,s=1.2)
# grime / macro noise  (r: broad, g: streaks, b: fine blotch)
q=noise(512,1.6,131); q2=noise(512,1.1,132); st=cv2.GaussianBlur(noise(512,.9,133).astype('f4'),(1,91),0); st/=st.std()
cv2.imwrite('tex/macro.jpg',np.clip(np.dstack([q2,st,q])*42+128,0,255).astype('u1'),[1,90])
# leaves card
L=np.zeros((1024,1024,4),'f4'); r=default_rng(3)
for i in range(1500):
    a=r.uniform(0,6.283); rad=(r.uniform(0,1)**.6)*440; cx,cy=512+rad*np.cos(a),512+rad*np.sin(a)
    if r.uniform()<np.clip((rad-280)/220,0,.8): continue
    ln=r.uniform(20,36); th=r.uniform(0,6.283); w=ln*.36; t=np.linspace(0,np.pi*2,14)
    px=ln*np.cos(t); py=w*np.sin(t)*(1-.3*np.cos(t)); P=np.stack([cx+px*np.cos(th)-py*np.sin(th),cy+px*np.sin(th)+py*np.cos(th)],1).astype(np.int32)
    k=r.uniform(.5,1.25)*(.55+.45*i/1500); c=np.array([.17,.29,.065])*k+np.array([.05,.03,0])*r.uniform(0,1)
    cv2.fillPoly(L,[P],(*c[::-1].tolist(),1.0),cv2.LINE_AA); q0=(int(cx-ln*np.cos(th)*.8),int(cy-ln*np.sin(th)*.8)); q1=(int(cx+ln*np.cos(th)*.8),int(cy+ln*np.sin(th)*.8)); cv2.line(L,q0,q1,(*(c[::-1]*1.35).tolist(),1.0),1,cv2.LINE_AA)
al=L[:,:,3]; bg=np.array([.06,.2,.12]); L[:,:,:3]=np.where(al[:,:,None]>.02,L[:,:,:3],bg); cv2.imwrite('tex/leaf.png',(np.clip(cv2.resize(L,(512,512),interpolation=cv2.INTER_AREA),0,1)*255).astype('u1'))
# sky equirect: x -> azimuth, y -> elevation. stored linear in .hdr, plus sRGB jpg
W,H=4096,2048
def fbm3(p,seed,octs=6):
    pass
el=(0.5-(np.arange(H)+.5)/H)*np.pi; az=(np.arange(W)+.5)/W*2*np.pi
E,A=np.meshgrid(el,az,indexing='ij'); E=E.astype('f4');A=A.astype('f4')
sund=np.array([-0.342*.743,-0.940*.743,.669]) # local X,Y,Z  alt 42
dx,dy,dz=np.cos(E)*np.sin(A),np.cos(E)*np.cos(A),np.sin(E)   # A=0 -> +Y (north), A=90 -> +X
cs=dx*sund[0]+dy*sund[1]+dz*sund[2]; z=np.clip(dz,0,1)
hz=np.exp(-z*4.2)[:,:,None]; sky=np.array([.085,.20,.52])*(1-hz)+np.array([.50,.66,.88])*hz
glow=np.clip(cs,0,1); sky=sky+np.array([1,.93,.8])*(.10*glow**6+.35*glow**60)[:,:,None]
# clouds on plane
big=noise(2048,1.75,201,lo=2).astype('f4'); det=noise(2048,1.15,202,lo=8).astype('f4')
k=1/(np.clip(dz,.035,1)+.09); px=dx*k*250; py=dy*k*250
def samp(t,sx,sy): return cv2.remap(t,(sx%2048).astype('f4'),(sy%2048).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def dens(ox,oy): return samp(big,px*1.0+ox,py*1.0+oy)+.33*samp(det,px*1.6+ox*1.6,py*1.6+oy*1.6)
D=dens(600,900); c=np.clip((D-.55)/.75,0,1); c=c*c*(3-2*c)
D2=dens(600+sund[0]*26,900+sund[1]*26); sh=np.clip((D2-D)*.55+.42+(D-1.2)*.22,0,1)
cc=np.array([1.0,.985,.95])*(1-sh)[:,:,None]*1.12+np.array([.52,.58,.68])*sh[:,:,None]
fade=np.clip((dz-.01)/.10,0,1)*c*.95; sky=sky*(1-fade[:,:,None])+cc*fade[:,:,None]
gr=np.clip(-dz*30,0,1)[:,:,None]; sky=sky*(1-gr)+np.array([.23,.22,.20])*gr
sky=np.clip(sky,0,1.6).astype('f4')
cv2.imwrite('tex/sky.hdr',cv2.resize(sky,(1024,512),interpolation=cv2.INTER_AREA)[:,:,::-1])
srgb=np.where(sky<.0031308,sky*12.92,1.055*np.clip(sky/1.25,0,1)**(1/2.4)-.055); cv2.imwrite('tex/sky.jpg',np.clip(srgb[:,:,::-1]*255,0,255).astype('u1'),[1,88])
