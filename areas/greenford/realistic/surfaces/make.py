"""Build the surface set from CC0 scans. usage: make.py <dir with downloaded 2K maps> <out dir> [names...]"""
import sys,os,numpy as np,cv2
from numpy.random import default_rng
D,O=sys.argv[1],sys.argv[2]; N=1024
OLD=dict(redbrick=(120,73,57),brownbrick=(92,67,55),bluebrick=(94,90,89),whitebrick=(176,168,149),buffstone=(138,123,100),slabs=(129,125,116),blockpave=(104,74,65),creamtile=(217,210,186),rooftile=(89,47,36),asphalt=(99,98,96),concrete=(160,153,140),grass=(67,78,43),floortile=(157,157,147),ballast=(109,98,86),corrug=(158,149,132))
def load(i,S=2048):
    """stack: rgb(0:3) 0..1, normal xyz(3:6) -1..1, rough 6, ao 7"""
    def g(k,f):
        p=f'{D}/{i}_2_{k}.jpg'
        if not os.path.exists(p): return None
        a=cv2.imread(p,f); return cv2.resize(a,(S,S),interpolation=cv2.INTER_AREA) if a.shape[:2]!=(S,S) else a
    c=g('c',1)[:,:,::-1]/255.; n=g('n',1)[:,:,::-1]/127.5-1; r=g('r',0)/255.; a=g('a',0); a=np.ones((S,S)) if a is None else a/255.
    return np.dstack([c,n,r,a]).astype('f4')
def blur(a,s):
    if a.ndim==3 and a.shape[2]==1: return blur(a[:,:,0],s)[:,:,None]
    """wrapped gaussian, done small when wide"""
    h,w=a.shape[:2]; f=max(1,int(s//6)); b=cv2.resize(a,(w//f,h//f),interpolation=cv2.INTER_AREA) if f>1 else a
    p=min(int(3*s/f)+2,b.shape[0],b.shape[1]); q=np.pad(b,((p,p),(p,p))+((0,0),)*(b.ndim-2),'wrap'); q=cv2.GaussianBlur(q.astype('f4'),(0,0),s/f)[p:-p,p:-p]
    if f>1:
        q=np.pad(q,((2,2),(2,2))+((0,0),)*(b.ndim-2),'wrap'); q=cv2.resize(q,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC)[2*f:-2*f,2*f:-2*f]
        if q.shape[:2]!=(h,w): q=cv2.resize(q,(w,h),interpolation=cv2.INTER_LINEAR)
    return q.reshape(a.shape)
def cutpath(e):
    """minimum-cost left-right path through e (h,w), closed at the ends"""
    h,w=e.shape; E3=np.hstack([e,e,e]); c=E3[:,0].copy(); B=np.zeros(E3.shape,'i1')
    for x in range(1,3*w):
        u=np.r_[1e9,c[:-1]]; d=np.r_[c[1:],1e9]; k=np.argmin([u,c,d],0); c=np.choose(k,[u,c,d])+E3[:,x]; B[:,x]=k-1
    y=int(np.argmin(c)); P=np.zeros(3*w,int)
    for x in range(3*w-1,-1,-1): P[x]=y; y=min(max(y+int(B[y,x]),0),h-1)
    return P[w:2*w]
def vjoin(S,ch,ov,fe=2.0):
    """stack chunks (y0,y1,xshift) of periodic source S into one vertically periodic image, min-cut seams of band ov"""
    H=S.shape[0]; ov=int(ov)//2*2; h=ov//2; ch=[(int(round(a)),int(round(b)),int(round(s))) for a,b,s in ch]
    get=lambda a,b,s:np.roll(S[np.arange(a,b)%H],-s,1); out=[get(*c) for c in ch]; n=len(ch)
    for i in range(n):
        j=(i+1)%n; A=get(ch[i][1]-h,ch[i][1]+h,ch[i][2]); B=get(ch[j][0]-h,ch[j][0]+h,ch[j][2])
        e=((A[:,:,:3]-B[:,:,:3])**2).sum(2)+.15*((A[:,:,3:6]-B[:,:,3:6])**2).sum(2)+.004*(np.abs(np.arange(ov)-h)/h)[:,None]**2; P=cutpath(cv2.GaussianBlur(e,(0,0),1)+1e-4)
        m=np.clip((np.arange(ov)[:,None]-P[None])/fe+.5,0,1)[:,:,None].astype('f4'); J=A*(1-m)+B*m
        out[i][-h:]=J[:h]; out[j][:h]=J[h:]
    return np.vstack(out)
def tr(S): return S.transpose(1,0,2)
def hjoin(S,ch,ov,fe=2.0): return tr(vjoin(tr(S),ch,ov,fe)).copy()
def fit(S,w=N,h=N):
    S=np.dstack([cv2.resize(S[:,:,i:i+4],(w,h),interpolation=cv2.INTER_AREA if S.shape[0]>=h else cv2.INTER_CUBIC) for i in(0,4)]); return S
def lum(c): return (c@np.array([.3,.59,.11],'f4'))[:,:,None]
def grade(c,name,sat=1,con=1,flat=.5,sig=110,mean=None,gain=1):
    if flat: l=blur(c,sig); c=c*(c.mean((0,1))/np.maximum(l,.02))**flat
    L=lum(c); c=L+(c-L)*sat; t=np.array(OLD[name] if mean is None else mean)/255.*gain; m=c.mean((0,1)); c=c/m; c=1+(c-1)*con
    for _ in range(4): c=np.clip(c,0,None); d=np.clip(c*t,0.01,.97); c=c*(t/d.mean((0,1)))
    return np.clip(c*t,.01,.97).astype('f4')
def enc(im,p,lim,q=90):
    im=(np.clip(im,0,1)*255+.5).astype('u1'); im=im[:,:,::-1] if im.ndim==3 else im
    while 1:
        cv2.imwrite(p,im,[1,q,2,1])           # optimised huffman
        if os.path.getsize(p)<lim or q<=62: return q,os.path.getsize(p)//1024
        q-=2
def save(name,S,c,ns=1,rs=1,ro=0,r=None,ao=.5,nq=350,cq=330):
    c=c*(1-ao*(1-S[:,:,7:8]/max(S[:,:,7].mean(),.3)).clip(0,1)) if ao else c; c=c*(np.array(c.mean((0,1)))*0+1)
    n=S[:,:,3:6].copy(); n[:,:,:2]-=n[:,:,:2].mean((0,1)); z=np.maximum(n[:,:,2:],.15); xy=n[:,:,:2]/z*ns; k=1/np.sqrt(1+(xy**2).sum(2,keepdims=True)); n=np.dstack([xy*k,k])
    r=np.clip((S[:,:,6]*rs+ro) if r is None else r,.03,1)
    a=enc(c,f'{O}/{name}_c.jpg',cq*1024,92); b=enc(n*.5+.5,f'{O}/{name}_n.jpg',nq*1024,90); d=enc(cv2.resize(r,(512,512),interpolation=cv2.INTER_AREA),f'{O}/{name}_r.jpg',70*1024,88)
    print(f'{name:10} rgb {(c.mean((0,1))*255).round()} old {OLD[name]} ratio {c.mean()*255/np.mean(OLD[name]):.2f} rough {r.mean():.2f} | c q,KB {a} n {b} r {d}',flush=True)
def bits(S,thr,edge=2):
    """label separate bricks from a mask (periodic); returns label map, count"""
    k,l=cv2.connectedComponents(thr.astype('u1'),connectivity=4); par=np.arange(k)
    def f(a):
        while par[a]!=a: a=par[a]
        return a
    for A,B in((l[0],l[-1]),(l[:,0],l[:,-1])):
        for a,b in set(zip(A.tolist(),B.tolist())):
            if a and b: par[f(a)]=f(b)
    return np.array([f(i) for i in range(k)])[l],k
def vary(S,mask,amp,seed,tint=.0):
    """per-brick tone variation, soft-edged"""
    l,k=bits(S,mask); r=default_rng(seed); t=1+r.normal(0,amp,k); t[0]=1; q=1+np.outer(r.normal(0,1,k),np.array([1,0,-1])*tint); q[0]=1
    return blur((np.clip(t,.45,1.7)[l][:,:,None]*q[l]).astype('f4'),1.2)
P2=2048
def despeck(c,s=9,t=.10,up=True,dn=False):
    """replace small paint spots brighter (or darker) than their surroundings"""
    L=lum(c); m=blur(L,s); b=np.zeros_like(L)
    if up: b=np.maximum(b,(L-m>t))
    if dn: b=np.maximum(b,(m-L>t))
    b=np.clip(blur(b.astype('f4'),2)*4,0,1); k=np.maximum(blur(1-b,s),.02); return c*(1-b)+blur(c*(1-b),s)/k*b
def scan(i,sig=150,S=N):
    """relative brightness of a stain scan, mean 1"""
    a=lum(load(i,S)[:,:,:3]); a=a/blur(a,sig); return a/a.mean()
def redbrick():   # Bricks101: 24 courses, ~7.5 stretchers per tile already
    S=fit(load('Bricks101')); c=S[:,:,:3]; L=lum(c); g=blur(L,9); k=np.clip(g/blur(L,90),.3,1); d=np.clip((.84-k)/.14,0,1); hu=np.median(c.reshape(-1,3)[::31],0); c=c*(1-d)+hu*(lum(c)/np.maximum(k,.3))/lum(hu[None,None])*.72*d   # pull the few near-black bricks back to dark red
    m=np.clip((blur(c[:,:,0]-c[:,:,2],.8)-.20)/.12,0,1); m=np.maximum(m,np.clip((.40-blur(lum(c)[:,:,0],2))/.06,0,1))[:,:,None]; mo=lum(c)*np.array([1.06,1.0,.90])*.93; c=c*m+mo*(1-m)
    v=vary(S,cv2.erode((m[:,:,0]>.5).astype('u1'),np.ones((3,3),'u1')),.07,3,.02); c=c*v
    save('redbrick',S,grade(c.astype('f4'),'redbrick',1.0,1.05,.6),ns=1.25,rs=.7,ro=.38)
def brownbrick(): # brick_wall_10: 22 courses x 8 -> 24 courses
    S=load('brick_wall_10'); S[:,:,:3]=despeck(S[:,:,:3],14,.22); p=P2/22; o=joint(S,p)
    S=fit(vjoin(S,[(o,o+12*p,0),(o+6*p,o+18*p,P2*3/8)],p*.5)); c=S[:,:,:3]; L=lum(c); m=np.clip((blur(L,.8)-blur(L,30)*1.12)/.05,0,1); c=c*(1-m)+(L*np.array([1.10,1.0,.86])*.92)*m
    save('brownbrick',S,grade(c.astype('f4'),'brownbrick',.82,.92,.5,gain=1.05),ns=1.1)
def joint(S,p,mode='mortar'):
    """row phase of the bed joints from the mean normal/AO profile"""
    g=S[:,:,7].mean(1); g=g-g.mean(); y=np.arange(len(g)); a=np.angle((g*np.exp(-2j*np.pi*y/p)).sum()); return ((a+np.pi)/(2*np.pi)*-1%1)*p
def bluebrick():  # red_brick_floor (smooth dense brick): 28x9 -> 24x8, recoloured
    S=load('red_brick_floor'); p=P2/28; o=joint(S,p); q=P2/9
    S=vjoin(S,[(o,o+12*p,0),(o+14*p,o+26*p,q*2)],p*.5); S=fit(hjoin(S,[(0,8*q,0)],q*.6)); c=S[:,:,:3]
    sat=(c[:,:,0]-c[:,:,2]); m=blur(sat,1)>blur(sat,40)*.72; m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_OPEN,np.ones((5,5),'u1')); v=vary(S,m,.13,5,.018)
    s=scan('plaster_grey_04')
    mk=blur(m.astype('f4'),1)[:,:,None]; L=lum(c); g=L/np.median(L[m>0]); mort=np.array([.40,.385,.365])*(L/np.median(L[m==0])); c=(np.array([.335,.335,.36])*g*v)*mk+mort*(1-mk); c=c*np.clip(s,.5,1.4)**1.3
    save('bluebrick',S,grade(c.astype('f4'),'bluebrick',1.0,.95,.75,60),ns=1.3,r=S[:,:,6]*.35+.38+.25*(1-mk[:,:,0]))
def whitebrick(): # whitewashed_brick: 28x9 -> 24x8, pulled to cream
    S=load('whitewashed_brick'); p=P2/28; o=joint(S,p); q=P2/9
    S=vjoin(S,[(o,o+12*p,0),(o+14*p,o+26*p,q*4)],p*.5); S=fit(hjoin(S,[(0,8*q,0)],q*.6)); c=S[:,:,:3]
    save('whitebrick',S,grade(c,'whitebrick',.42,.95,.7,60),ns=1.2)
def buffstone():  # seaworn_sandstone_brick: 8 courses x 4 blocks
    S=fit(load('seaworn_sandstone_brick')); save('buffstone',S,grade(S[:,:,:3],'buffstone',.80,1.2,.5),ns=.65)
def slabs():      # PavingStones028: 4x4 staggered 450 mm slabs
    S=fit(load('PavingStones028')); c=S[:,:,:3]; m=c.mean((0,1)); c=c/m*m.mean(); s=np.abs(c-lum(c)).max(2,keepdims=True); b=np.clip(blur((s>.10).astype('f4'),4)*5,0,1); c=c*(1-b)+lum(c)*b
    r=load('plaster_grey_04',1024); c=c*np.clip(scan('plaster_grey_04'),.6,1.3)**.6; save('slabs',S,grade(c,'slabs',.5,1.0,.5),ns=.6,rs=.5,ro=.52)
def blockpave():  # brick_pavement_04: 20 courses x 10 blocks of 200x100
    S=fit(load('brick_pavement_04')); c=S[:,:,:3]; L=lum(c); m=cv2.morphologyEx((L[:,:,0]>blur(L,12)[:,:,0]*.86).astype('u1'),cv2.MORPH_OPEN,np.ones((7,7),'u1')); v=vary(S,m,.10,7,.02)
    c=c*v*np.clip(scan('Concrete042A'),.6,1.4)**.9; save('blockpave',S,grade(c.astype('f4'),'blockpave',1.15,1.05,.3),ns=1.15,rs=.8,ro=.08)
def creamtile():  # Tiles027: 6x6 -> 8x8 (150 mm), recoloured cream, glazed
    S=load('Tiles027'); p=P2/6; S=vjoin(S,[(0,3*p,0),(2*p,4*p,2*p),(3*p,6*p,4*p)],p*.10); S=hjoin(S,[(0,3*p,0),(4*p,6*p,3*p),(2*p,5*p,5*p)],p*.10); S=fit(S); c=S[:,:,:3]
    sat=c[:,:,0]-c[:,:,2]; m=np.clip((blur(sat,.8)-.16)/.10,0,1)[:,:,None]; L=lum(c); g=L/L[m[:,:,0]>.9].mean(); hue=(c/L); hue=1+(hue/hue[m[:,:,0]>.9].mean(0)-1)*.18
    f=np.array([.885,.85,.745])*(1+(g-1)*.42)*hue; gr=np.array([.70,.66,.575])*(1+(L/np.median(L[m[:,:,0]<.1])-1)*.9); c=f*m+gr*(1-m)
    S[:,:,3:5]*=(.35*m+1*(1-m)); save('creamtile',S,grade(c.astype('f4'),'creamtile',1,1,.0),ns=.9,r=.15+.5*(1-m[:,:,0])+.10*(S[:,:,6]-S[:,:,6].mean()),ao=.35)
def rooftile():   # red_slate_roof_tiles_01: real plain clay tiles, ridge cropped off, moss mostly removed
    S=load('red_slate_roof_tiles_01'); p=P2/24.45; b=2*ROOF0; c=S[:,:,:3]; L=lum(c)
    g=np.clip(((c[:,:,1]-c[:,:,0])+.03)/.10,0,1)[:,:,None]; hue=c/np.maximum(L,.03); hue=hue/np.median(hue[300:].reshape(-1,3)[::97],0)
    S[:,:,:3]=np.array([1.42,.86,.62])*L*(1+(hue-1)*np.array([.5,.35,.3]))*(1-.12*g)
    S=vjoin(S,[(b,b+13*p,0),(b+7*p,b+20*p,P2*.43)],p*.7); LL=int(P2*16/12.6); S=fit(hjoin(S,[(0,LL,0)],P2/12.6*1.4)); c=S[:,:,:3]; L=lum(c)
    l1=blur(L,.7)[:,:,0]; q=np.pad(l1,((0,0),(12,12)),'wrap'); q=cv2.blur(cv2.blur(q,(1,3)),(19,1))[:,12:-12]; l3=np.pad(l1,((4,4),(0,0)),'wrap'); l3=cv2.blur(l3,(1,7))[4:-4]; m=((blur(L,1.0)>blur(L,14)*.80)[:,:,0]&(l3>q*.955)).astype('u1'); m=cv2.erode(m,np.ones((3,3),'u1')); v=vary(S,m,.17,9,.05); st=scan('plaster_grey_04'); lich=np.clip((st-1.10)/.25,0,1)*.22
    c=c*v*np.clip(st,.6,1.3)**.6; c=c*(1-lich)+lum(c)*np.array([1.15,1.12,.85])*1.25*lich
    save('rooftile',S,grade(c.astype('f4'),'rooftile',.86,.95,.75,70),ns=1.2,ao=.3)
ROOF0=128
def asphalt():
    S=fit(load('asphalt_04')); save('asphalt',S,grade(S[:,:,:3],'asphalt',.7,1.25,.55),ns=1.2)
def concrete():
    S=fit(load('Concrete042A')); save('concrete',S,grade(S[:,:,:3],'concrete',.8,1.0,.5),ns=1.2,ro=.12,ao=.2)
def grass():
    S=fit(load('Grass004')); g=load('leafy_grass',1024)[:,:,:3]; g=blur(g,10); g=g/g.mean((0,1)); c=S[:,:,:3]*g**.8
    save('grass',S,grade(c,'grass',.78,.95,.25),ns=1,r=.88+.25*(S[:,:,6]-S[:,:,6].mean()),ao=.3)
def floortile():  # Tiles039: quarter = 4x4 tiles of 300 mm
    S=load('Tiles039'); S=vjoin(S,[(0,P2/2,0)],60); S=hjoin(S,[(0,P2/2,0)],60); S=fit(S); v=1
    save('floortile',S,grade(S[:,:,:3],'floortile',.35,.95,.5),ns=.35,r=.34+.5*(S[:,:,6]-S[:,:,6].mean()),ao=.3)
def ballast():    # gray_rocks quilted from mirrored / turned copies at 1/5 size so stones are 30-80 mm
    S0=fit(load('gray_rocks'),420,420); fx=S0[:,::-1].copy(); fx[:,:,3]*=-1; fy=S0[::-1].copy(); fy[:,:,4]*=-1; t=S0.transpose(1,0,2).copy(); t[:,:,3],t[:,:,4]=-S0[:,:,4].T,-S0[:,:,3].T
    V=[S0,fx,fy,t]; r=default_rng(4); rows=[]
    for k in range(3):   # each strip: three random windows from different copies side by side, then the strips
        T=np.hstack([np.roll(V[(k+j*(1 if k%2 else 3))%4],(int(r.integers(420)),int(r.integers(420))),(0,1)) for j in range(3)]); T=hjoin(T,[(40+420*j,40+420*j+w,0) for j,w in enumerate((342,341,341))],70); rows.append(T)
    B=np.vstack(rows); B=vjoin(B,[(40+420*j,40+420*j+w,0) for j,w in enumerate((342,341,341))],70); c=B[:,:,:3]; L=lum(c)
    k=np.clip((np.abs(c-L).max(2,keepdims=True)/L-.10)/.10,0,1); c=c*(1-k*.8)+L*np.array([1.07,1,.9])*k*.8   # soil, leaves and weeds back to stone hue
    save('ballast',B,grade(c.astype('f4'),'ballast',.8,1.15,.5,mean=(107,100,91)),ns=1.0,ao=.5)
def corrug():     # asbestos_sheet_02: 12 ridges already
    S=fit(load('asbestos_sheet_02')); c=S[:,:,:3]; L=lum(c); d=blur(L,1); lf=blur(L,22); bad=np.clip((lf*.62-d)/.05,0,1); bad=np.clip(blur(bad,3)*2.5,0,1); c=c*(1-bad)+blur(c*(1-bad),14)/np.maximum(blur(1-bad,14),.05)*bad; S[:,:,:3]=c
    save('corrug',S,grade(c,'corrug',.55,1.05,.4),ns=.6,ao=.35)
def macro():     # B = fine blotch, G = vertical streaks, R = broad stain (cv2 order), mean 128, same layout as the old map
    f=lambda i,s,lo:(lambda a:(a-blur(a,lo)) if lo else a)(blur(lum(load(i,1024)[:,:,:3]),s)); a=[f('SurfaceImperfections015',.8,90),f('Concrete042A',.8,130),f('plaster_grey_04',5,0)]
    st=np.pad(a[1][:,:,0],((60,60),(0,0)),'wrap'); a[1]=cv2.blur(st,(1,61))[60:-60][:,:,None]; o=[]
    for x in a: x=x[:,:,:1]; x=(x-x.mean())/x.std(); o.append(np.clip(x*42+128,0,255))
    cv2.imwrite(f'{O}/macro.jpg',cv2.resize(np.dstack(o),(512,512),interpolation=cv2.INTER_AREA).astype('u1'),[1,90]); print('macro')
if __name__=='__main__':
    for n in sys.argv[3:] or OLD: globals()[n]()
