"""leaf.py <2K maps dir> <out png>: twig clusters built from scanned leaves (LeafSet024 beech, LeafSet014 hornbeam)"""
import sys,os,cv2,numpy as np
D,out=sys.argv[1:3]; r=np.random.default_rng(12); N=2048; SP=[]
for n,rows,cols,sk in(('LeafSet024',3,3,{7,8}),('LeafSet014',2,3,set())):
    c=cv2.imread(f'{D}/{n}_2_c.jpg').astype('f4')/255; a=cv2.imread(f'{D}/{n}_2_o.jpg',0)
    k,l,st,_=cv2.connectedComponentsWithStats((a>128).astype('u1')); big=[i for i in range(1,k) if st[i,4]>30000]
    for j,i in enumerate(sorted(big,key=lambda i:(st[i,1]//500,st[i,0]))):
        if j in sk: continue
        x,y,w,h=st[i,:4]; A=np.where(l[y:y+h,x:x+w]==i,a[y:y+h,x:x+w],0).astype('f4')/255; C=c[y:y+h,x:x+w]; s=260/h
        m=C[A>.9].mean(0); C=C/m*np.array([.30,.62,.42])[[0,1,2]]                # even the two species out, then tint per leaf
        SP.append((cv2.resize(C,None,fx=s,fy=s,interpolation=3).astype('f4'),cv2.resize(A,None,fx=s,fy=s,interpolation=3).astype('f4')))
print(len(SP),'leaves')
rgb=np.zeros((N,N,3),'f4'); al=np.zeros((N,N),'f4')
def over(C,A,x0,y0):
    h,w=A.shape; X0,Y0=max(x0,0),max(y0,0); X1,Y1=min(x0+w,N),min(y0+h,N)
    if X1<=X0 or Y1<=Y0: return
    a=A[Y0-y0:Y1-y0,X0-x0:X1-x0,None]; c=C[Y0-y0:Y1-y0,X0-x0:X1-x0]; s=(slice(Y0,Y1),slice(X0,X1)); rgb[s]=rgb[s]*(1-a)+c*a; al[s]=al[s]*(1-a[:,:,0])+a[:,:,0]
def shadow(A,x0,y0,k=.42,o=14):   # soft contact shade on what lies behind (no fixed sun direction: straight behind)
    h,w=A.shape; p=o*2; B=cv2.GaussianBlur(np.pad(A,p),(0,0),o*.7)*k; x0-=p; y0-=p; h+=2*p; w+=2*p; X0,Y0=max(x0,0),max(y0,0); X1,Y1=min(x0+w,N),min(y0+h,N)
    if X1>X0 and Y1>Y0: rgb[Y0:Y1,X0:X1]*=(1-B[Y0-y0:Y1-y0,X0-x0:X1-x0,None])
def leaf(x,y,th,ln,sh):
    C,A=SP[r.integers(len(SP))]; C,A=(C[:,::-1],A[:,::-1]) if r.random()<.5 else (C,A); h,w=A.shape; s=ln/h; sx=s*r.uniform(.45,1.0); sy=s*r.uniform(.7,1.05)
    M=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])@np.diag([sx,sy]); Z=int(ln*1.35)//2*2; o=np.array([Z/2,Z/2]); T=np.hstack([M,(o-M@np.array([w/2,h]))[:,None]])
    fl=dict(flags=cv2.INTER_AREA,borderMode=cv2.BORDER_CONSTANT); pre=max(s,.05)*1.4
    c2=cv2.GaussianBlur(C,(0,0),.35/pre) if pre<1 else C; W=2*Z; T[:,2]+=Z/2; c=cv2.warpAffine(c2,T,(W,W),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); a=cv2.warpAffine(A,T,(W,W),flags=cv2.INTER_LINEAR)
    g=np.linspace(-1,1,w)[None]; half=1+r.uniform(-.16,.16)*np.tanh(g*8); hm=cv2.warpAffine(np.repeat(half.astype('f4'),h,0),T,(W,W),borderMode=cv2.BORDER_REPLICATE)   # fold along the midrib
    tint=np.array([1+r.normal(0,.10),1,1+r.normal(.0,.10)])*sh*r.uniform(.82,1.16); p=(int(x-W/2),int(y-W/2)); shadow(a,*p); over(np.clip(c*hm[:,:,None]*tint,0,1),a,*p)
def twig(x,y,th,L,w,sh,depth=0):
    n=int(L/16); pts=[(x,y)]; bend=r.normal(0,.012)
    for i in range(n): th+=bend+r.normal(0,.035); x+=16*np.cos(th); y+=16*np.sin(th); pts.append((x,y,))
    A=np.zeros((N,N),'f4'); 
    for i in range(n): cv2.line(A,tuple(int(v*8) for v in pts[i]),tuple(int(v*8) for v in pts[i+1]),1.0,max(1,int(round(w*(1-.7*i/n)))),cv2.LINE_AA,3)
    j=r.uniform(.8,1.1); C=np.full((N,N,3),1,'f4')*np.array([.16,.21,.26],'f4')*sh*j; over(C,A,0,0); L_=[]
    side=1
    for i in range(1 if depth else 3,n,1):
        if r.random()<(.55 if depth else .42):
            a=np.arctan2(pts[min(i+1,n)][1]-pts[i-1][1],pts[min(i+1,n)][0]-pts[i-1][0]); side=-side; L_.append((pts[i],a+side*r.uniform(.5,1.15)))
    L_.append((pts[-1],th)); return pts,L_
CX=N/2; tw=[]
for k in range(20): a=k*2.39996+r.normal(0,.12); q=r.uniform(-330,260); tw.append((CX+q*np.cos(a),CX+q*np.sin(a),a+r.normal(0,.35),r.uniform(560,800)))
for k,(x,y,a,L) in enumerate(tw):
    sh=.62+.45*k/len(tw); pts,Lv=twig(x,y,a,L,11,sh)
    for s in(1,-1,1,-1):
        i=int(r.uniform(.25,.8)*len(pts)); p2,l2=twig(*pts[i],a+s*r.uniform(.45,.95),r.uniform(150,300),6,sh,1); Lv+=l2
    r.shuffle(Lv)
    for (p,t) in Lv: 
        if np.hypot(p[0]-CX,p[1]-CX)<850: leaf(p[0],p[1],t+np.pi/2,r.uniform(105,172),sh)
rgb=np.where(al[:,:,None]>.02,rgb/np.maximum(al,.02)[:,:,None],0)
# reduce, spread colour into the empty area so mip-maps have no dark fringe
a=cv2.resize(al,(1024,1024),interpolation=cv2.INTER_AREA); c=cv2.resize(rgb*al[:,:,None],(1024,1024),interpolation=cv2.INTER_AREA)/np.maximum(a,.004)[:,:,None]
old=cv2.imread('/home/claude/gw/tex/leaf.png',-1); om=old[old[:,:,3]>200][:,:3].mean(0)/255; m=c[a>.8].mean(0); c=c*(om*1.12/m)
f=c*(a>.5)[:,:,None]; w=(a>.5).astype('f4'); fill=np.zeros_like(c); have=np.zeros_like(a)
for s in(2,6,18,60,200): b=cv2.GaussianBlur(f,(0,0),s); q=cv2.GaussianBlur(w,(0,0),s); k=(q>.02)&(have==0); fill[k]=(b/np.maximum(q,1e-6)[:,:,None])[k]; have[k]=1
fill[have==0]=c[a>.8].mean(0); c=np.where((a>.5)[:,:,None],c,cv2.GaussianBlur(fill,(0,0),2)); a=np.clip((a-.08)/.84,0,1)
im=np.dstack([np.clip(c,0,1),a]); im=(im*255+.5).astype('u1'); im[a==0,:3]=(cv2.GaussianBlur(im[:,:,:3],(0,0),12)[a==0]//8*8); 
for q in(1,2,4,6,8):
    o=im.copy(); o[:,:,:3]=np.clip(np.round(im[:,:,:3]/q)*q,0,255); cv2.imwrite(out,o,[cv2.IMWRITE_PNG_COMPRESSION,9]); 
    if os.path.getsize(out)<880*1024: break
print('q',q,os.path.getsize(out)//1024,'KB coverage',(a>.42).mean().round(3),'old',(old[:,:,3]>107).mean().round(3),'mean',c[a>.8].mean(0)[::-1]*255,om[::-1]*255)
