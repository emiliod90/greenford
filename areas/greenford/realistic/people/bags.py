import numpy as np, io, cv2
from PIL import Image
from core import JI
def rays(O,D,tri):           # nearest hit distance per ray
    a,b,c=tri[:,0],tri[:,1],tri[:,2]; e1,e2=b-a,c-a; out=np.full(len(O),np.nan)
    for i,(o,d) in enumerate(zip(O,D)):
        h=np.cross(d,e2); det=(e1*h).sum(1); ok=np.abs(det)>1e-12; f=np.where(ok,1/np.where(ok,det,1),0); s=o-a; u=f*(s*h).sum(1); q=np.cross(s,e1); v=f*(q@d); t=f*(e2*q).sum(1)
        g=ok&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)&(t>1e-4)
        if g.any(): out[i]=t[g].min()
    return out
def finish(V,L,uv,w):
    N=np.zeros_like(V); fn=np.cross(V[L[:,1]]-V[L[:,0]],V[L[:,2]]-V[L[:,0]])
    for k in range(3): np.add.at(N,L[:,k],fn)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; return V,w,N,np.arange(len(V)),uv,L
def join(ps):
    o=0; R=[[] for _ in range(5)]
    for V,w,N,lv,uv,L in ps: R[0].append(V);R[1].append(w);R[2].append(N);R[3].append(uv);R[4].append(L+o); o+=len(V)
    V,w,N,uv,L=[np.concatenate(r) for r in R]; return V,w,N,np.arange(len(V)),uv,L
def rbox(c,size,frame,w,n=7,e=5.,sag=0,uvr=(0,0,1,1)):
    """rounded box; frame columns: out, up, side"""
    Vs=[];Ls=[];U=[];o=0; g=np.linspace(-1,1,n+1)
    for ax in range(3):
        for sg in(-1,1):
            A,B=np.meshgrid(g,g,indexing='ij'); p=np.zeros((n+1,n+1,3)); p[...,ax]=sg; p[...,(ax+1)%3]=A*sg; p[...,(ax+2)%3]=B
            Vs.append(p.reshape(-1,3)); U.append(np.stack([(p[...,2] if ax!=2 else p[...,0])*.5+.5,(p[...,1] if ax!=1 else p[...,0])*.5+.5],-1).reshape(-1,2))
            i=np.arange(n*(n+1)).reshape(n,n+1)[:,:-1].ravel()+o; Ls.append(np.concatenate([np.stack([i,i+n+1,i+n+2],1),np.stack([i,i+n+2,i+1],1)])); o+=(n+1)**2
    P=np.concatenate(Vs); L=np.concatenate(Ls); U=np.concatenate(U); P=P/((np.abs(P)**e).sum(1,keepdims=True)**(1/e))
    key=np.round(P*1e4).astype(int); _,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1)
    P[:,0]*=1+sag*(-P[:,1])*(P[:,0]>0)   # hang heavier at the bottom
    V=c+(P*np.array(size)/2)@np.array(frame).T; fn=np.cross(V[L[:,1]]-V[L[:,0]],V[L[:,2]]-V[L[:,0]]); 
    if (fn*(V[L[:,0]]-c)).sum(1).mean()<0: L=L[:,::-1]
    V_,w_,N,lv,uv,L=finish(V,L,U,np.repeat(w[None],len(V),0)); M=np.zeros((inv.max()+1,3)); np.add.at(M,inv,N); N=M[inv]; N/=np.linalg.norm(N,axis=1,keepdims=True)
    return V,w_,N,lv,np.array(uvr[:2])+U*(np.array(uvr[2:])-np.array(uvr[:2])),L
def ribbon(P,Nn,width,p,tv,tw,closed=False,uvr=(.03,.30),thick=.006):
    n=len(P); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    Nn=Nn-(Nn*T).sum(1,keepdims=True)*T; Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); S=np.cross(T,Nn); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    pr=[(-.5,-.8),(-.5,.6),(-.3,1),(.3,1),(.5,.6),(.5,-.8)]; m=len(pr)
    V=np.concatenate([P[:,None]+S[:,None]*np.array([a for a,_ in pr])[None,:,None]*width+Nn[:,None]*np.array([b for _,b in pr])[None,:,None]*thick]).reshape(-1,3)
    uv=np.stack([np.repeat(s*2.2%50,m),np.tile(np.linspace(*uvr,m),n)],1); L=[]
    for i in range(n if closed else n-1):
        for j in range(m-1): a,b=i*m+j,((i+1)%n)*m+j; L+=[(a,b,b+1),(a,b+1,a+1)]
    L=np.array(L); d=((P[:,None]-tv[None])**2).sum(-1); ix=np.argsort(d,1)[:,:6]; ww=tw[ix]*(1/(np.take_along_axis(d,ix,1)+1e-4))[...,None]; ww=ww.sum(1)
    for _ in range(2): ww=(np.pad(ww,((1,1),(0,0)),'edge')[2:]+ww+np.pad(ww,((1,1),(0,0)),'edge')[:-2])/3
    ww/=ww.sum(1,keepdims=True); r=finish(V,L,uv,np.repeat(ww,m,0))
    if (r[2]*np.repeat(Nn,m,0)).sum(1).mean()<0: r=finish(V,L[:,::-1],uv,np.repeat(ww,m,0))
    return r
def smooth(P,k=2,closed=False):
    for _ in range(k):
        Q=(np.roll(P,1,0)+P*2+np.roll(P,-1,0))/4
        if not closed: Q[0],Q[-1]=P[0],P[-1]
        P=Q
    return P
def mat(name,im,rgb,kind,rough):
    r=np.random.default_rng(3); n=512; a=r.normal(0,1,(n,n)); Y,X=np.mgrid[0:n,0:n]
    if kind=='nylon': t=1+.10*np.sin(X*np.pi/2)*np.sin(Y*np.pi/2)+.05*a+.10*cv2.GaussianBlur(a,(0,0),18)*18
    else: t=1+.9*cv2.GaussianBlur(a,(0,0),2.2)*.35+.35*cv2.GaussianBlur(a,(0,0),30)*30*.35+.03*a
    def line(y0,y1,k): t[y0:y1]*=k
    for y in(150,152): t[y:y+1]*=.6
    e=np.minimum(np.minimum(X,n-1-X),np.minimum(Y,n-1-Y)); t=t*(.72+.28*np.clip(e/38,0,1)); t[(e>20)&(e<23)&((X+Y)//6%2==0)]*=1.6 if kind!='nylon' else 1.5
    if kind=='nylon': t[96:104]*=.45; t[104:106]*=1.8
    o=np.clip(np.array(rgb)*t[...,None],0,255).astype('u1'); b=io.BytesIO(); Image.fromarray(o).resize((384,384),Image.LANCZOS).save(b,'JPEG',quality=84); im.append((name,'image/jpeg',b.getvalue()))
    return {'name':name,'pbrMetallicRoughness':{'baseColorTexture':{'index':len(im)-1},'metallicFactor':0,'roughnessFactor':rough}}
def bag(p,i,im):
    nj=p.w.shape[1]; tor=[JI[k] for k in('Pelvis','Spine','Spine1','Spine2','L Clavicle','R Clavicle','Neck')]; tw=p.w[:,tor].sum(1); legs=p.w[:,[JI['L Thigh'],JI['R Thigh']]].sum(1)
    keep=(tw+legs)>.45; tri=p.V[p.lv[p.L]]; ok=keep[p.lv[p.L]].all(1); tri=tri[ok]; tv=p.V[keep]; w0=p.w[keep].copy(); m=np.zeros(nj); m[tor]=1; m[[JI['L Thigh'],JI['R Thigh']]]=1; w0*=m; w0/=w0.sum(1,keepdims=True)
    wt=lambda **k:np.array([k.get(n.replace(' ','_'),0) for n in JI],float); T=p.T
    if i==5:
        sh=T[JI['L UpperArm'],1]; out=[]
        zb=np.linspace(-.12,.12,5); yb=np.linspace(sh-.36,sh-.02,7); Y,Z=np.meshgrid(yb,zb); O=np.stack([np.full(Y.size,-1.),Y.ravel(),Z.ravel()],1); h=rays(O,np.tile([1.,0,0],(len(O),1)),tri); xb=-1+np.nanmin(h.reshape(5,7),0)
        A=np.polyfit(yb,xb,1); up=np.array([A[0],1,0]); up/=np.linalg.norm(up); side=np.array([0,0,1.]); outw=np.cross(up,side); outw=outw if outw[0]<0 else -outw
        cy=sh-.20; xs=np.polyval(A,cy); dep=.15; c=np.array([xs,cy,0])+outw*(dep/2-.012); W=wt(Spine2=.75,Spine1=.25); fr=np.stack([outw,up,side],1)
        out.append(rbox(c,(dep,.46,.31),fr,W,8,5.5,.10,(0,0,1,1))); out.append(rbox(c+outw*(dep/2+.012)-up*.085,(.06,.21,.24),fr,W,6,5,.08,(.05,.05,.95,.72)))
        out.append(rbox(c+up*.225+outw*.0,(.09,.035,.17),fr,W,4,4,0,(.1,.72,.9,.95)))
        for sg in(-1,1):
            z=sg*.112; cen=np.array([.01,sh-.10,z]); th=np.radians(np.linspace(150,-35,26)); D=np.stack([np.cos(th),np.sin(th),0*th],1); O=cen+D*.6; h=rays(O,-D,tri); P1=O-D*h[:,None]; N1=D.copy()
            y1=P1[-1,1]; ph=np.radians(np.linspace(12,165,20)); D2=np.stack([np.cos(ph),0*ph,sg*np.sin(ph)],1); f=np.linspace(.06,1,20); cn=np.stack([0*f,y1*(1-f)+(cy-.17)*f,sg*(.10-.05*f)],1); O=cn+D2*.6; h=rays(O,-D2,tri); P2=O-D2*h[:,None]
            P=np.concatenate([P1,P2]); N=np.concatenate([N1,D2]); g=np.isfinite(P).all(1); P,N=P[g],N[g]; P=smooth(P,3)+smooth(N,3)*.009; P[0]=c+up*.20+side*z-outw*.05; P[-1]=c-up*.20+side*sg*.13-outw*.04
            out.append(ribbon(P,smooth(N,3),.055,p,tv,w0,uvr=(.35,.6),thick=.007))
        p.extra=[join(out)]; return [mat('backpack',im,(62,70,58),'nylon',.85)]
    if i==6:
        a=np.array([.0,T[JI['L UpperArm'],1]+.03,-.085]); hipy=T[JI['Pelvis'],1]+.0; b=np.array([-.03,hipy,.17]); cen=(a+b)/2+np.array([0,.02,0]); u=(a-b)/np.linalg.norm(a-b); x=np.array([1.,0,0]); x=x-(x@u)*u; x/=np.linalg.norm(x)
        n=56; th=np.arange(n)/n*2*np.pi; D=np.cos(th)[:,None]*u+np.sin(th)[:,None]*x; O=cen+D*.9; h=rays(O,-D,tri); P=O-D*h[:,None]; g=np.isfinite(P).all(1); P,D=P[g],D[g]
        for _ in range(6):   # taut strap: bridge hollows
            q=(np.roll(P,1,0)+np.roll(P,-1,0))/2; P=np.where((((q-P)*D).sum(1)>0)[:,None],q,P)
        P=smooth(P,3,True)+D*.011; N=D
        d=np.array([-.94,0,.34]); O=np.array([0,hipy+.03,.03])+d*.7; h=rays(O[None],-d[None],tri)[0]; s0=O-d*h; up=np.array([0,1.,0]); side=np.cross(d,up); fr=np.stack([d,up,side],1); W=wt(Pelvis=.75,Spine=.25)
        # let the strap end inside the bag, not run underneath it
        c=s0+d*.045-up*.03; k=np.argmin(((P-(c+up*.10))**2).sum(1)); 
        out=[rbox(c,(.085,.21,.27),fr,W,7,5.5,.12),rbox(c+d*.012+up*.03,(.088,.165,.262),fr,W,6,5,0),ribbon(P,N,.026,p,tv,w0,True,(.4,.55),.004)]
        p.extra=[join(out)]; return [mat('shoulder_bag',im,(120,70,42),'leather',.6)]
