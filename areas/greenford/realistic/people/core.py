import numpy as np, json, struct, io, glob, cv2, os
from PIL import Image
from scipy.spatial.transform import Rotation as Ro, Slerp
J=['Pelvis','Spine','Spine1','Spine2','Neck','Head']+[f'{s} {b}' for s in 'LR' for b in('Clavicle','UpperArm','Forearm','Hand')]+[f'{s} {b}' for s in 'LR' for b in('Thigh','Calf','Foot','Toe0')]
JI={k:i for i,k in enumerate(J)}
PAR={'Spine':'Pelvis','Spine1':'Spine','Spine2':'Spine1','Neck':'Spine2','Head':'Neck'}
for s in 'LR': PAR.update({f'{s} Clavicle':'Spine2',f'{s} UpperArm':f'{s} Clavicle',f'{s} Forearm':f'{s} UpperArm',f'{s} Hand':f'{s} Forearm',f'{s} Thigh':'Pelvis',f'{s} Calf':f'{s} Thigh',f'{s} Foot':f'{s} Calf',f'{s} Toe0':f'{s} Foot'})
P=[JI[PAR[k]] if k in PAR else -1 for k in J]
ORDER=[]; 
def _o(i):
    ORDER.append(i); [ _o(c) for c in range(len(J)) if P[c]==i]
_o(0)
def anim(n):
    d=np.load(f'x/an_{n}.npz'); I={k[6:]:i for i,k in enumerate(d['names'])}; ix=[I[k] for k in J]
    return d['R'][:,ix].astype(float),d['T'][:,ix].astype(float),d,I
def ang(A,B): return np.degrees(np.arccos(np.clip((np.einsum('...ij,...ij->...',A,B)-1)/2,-1,1)))
def orth(M):
    U,_,Vt=np.linalg.svd(M); return U@Vt
class Person:
    def __init__(s,av,height,curl_from,morph=None):
        a=np.load(f'x/{av}.npz'); n=[k[6:] for k in a['names']]; par=[k[6:] for k in a['par']]; I={k:i for i,k in enumerate(n)}
        V=a['V'].copy(); W=a['W'].astype(float); R=a['R'];T=a['T']; W/=W.sum(1,keepdims=True)
        # relaxed finger curl baked into the bind mesh
        cR,cT,d,DI=anim(curl_from); M=np.tile(np.eye(4),(len(n),1,1)); newG={}
        def G(i,Rm,Tm): m=np.eye(4); m[:3,:3]=Rm; m[:3,3]=Tm; return m
        for i,k in enumerate(n):
            if 'Finger' in k:
                p=par[i]; pi=I[p]; dp=DI[p]
                f=len(d['R'])//2
                loc=d['R'][f,dp].T@d['R'][f,DI[k]]
                pg=newG.get(p,G(pi,R[pi],T[pi])); lt=R[pi].T@(T[i]-T[pi]); g=pg@G(i,orth(loc),lt); newG[k]=g
                M[i]=g@np.linalg.inv(G(i,R[i],T[i]))
        VN=a['N'].copy(); lv=a['lv']
        B=np.einsum('vj,jab->vab',W,M); V=np.einsum('vab,vb->va',B[:,:3,:3],V)+B[:,:3,3]
        VN=np.einsum('nab,nb->na',B[lv][:,:3,:3],VN); VN/=np.linalg.norm(VN,axis=1,keepdims=True)
        # merge weights to the 22 exported joints
        w=np.zeros((len(V),len(J)))
        for i,k in enumerate(n):
            q=k
            while q not in JI: q=par[I[q]]
            w[:,JI[q]]+=W[:,i]
        ix=[I[k] for k in J]; s.R=R[ix].copy(); s.T=T[ix].copy()
        if morph: V=morph(V,w,s.T)
        k=height/V[:,1].max(); s.k=k; V*=k; s.T*=k; s.V=V; s.w=w; s.VN=VN; s.lv=lv; s.uv=a['uv']; s.L=a['L']; s.M=a['M']; s.mats=[m.split('_')[1] for m in a['mats']]
        s.off=np.stack([s.R[P[i]].T@(s.T[i]-s.T[P[i]]) if P[i]>=0 else s.T[i] for i in range(len(J))])
        s.leg=s.T[JI['L Thigh'],1]-s.T[JI['L Foot'],1]; s.extra=[]
    def fk(s,Rg,root):
        F=len(Rg); T=np.zeros((F,len(J),3)); T[:,0]=root
        for i in ORDER[1:]: T[:,i]=T[:,P[i]]+np.einsum('fab,b->fa',Rg[:,P[i]],s.off[i])
        return T
    def skin(s,Rg,T,V=None,w=None):
        V=s.V if V is None else V; w=s.w if w is None else w
        D=np.einsum('fjab,jcb->fjac',Rg,s.R); t=T-np.einsum('fjab,jb->fja',D,s.T)
        return np.einsum('vj,fjab,vb->fva',w,D,V,optimize=True)+np.einsum('vj,fja->fva',w,t)
    def walk(s,name,cyc,arm_out=0):
        Rg,T,_,_=anim(name); F=len(Rg)-1; Rg=orth(Rg)
        leg=np.linalg.norm(T[0,JI['L Thigh']]-T[0,JI['L Calf']])+np.linalg.norm(T[0,JI['L Calf']]-T[0,JI['L Foot']])
        ml=np.linalg.norm(s.T[JI['L Thigh']]-s.T[JI['L Calf']])+np.linalg.norm(s.T[JI['L Calf']]-s.T[JI['L Foot']]); r=ml/leg
        stride=(T[-1,0,0]-T[0,0,0]); u=np.arange(F+1)/F
        root=T[:,0].copy(); root[:,0]-=root[0,0]+stride*u; root[:,2]-=root[:,2].mean(); root[:,0]-=root[:,0].mean(); root*=r; stride*=r
        root[-1]=root[0]; Rg[-1]=Rg[0]
        TT=s.fk(Rg,root); feet=np.flatnonzero((s.w[:,[JI[k] for k in('L Foot','R Foot','L Toe0','R Toe0')]]).sum(1)>.6)
        sk=s.skin(Rg,TT,s.V[feet],s.w[feet]); mn=sk[...,1].min(1); g=np.percentile(mn,40); 
        # keep the supporting sole on the ground: remove smoothed residual
        res=mn[:-1]; ker=np.array([1,4,6,4,1])/16; sm=sum(ker[j]*np.roll(res,j-2) for j in range(5)); sm=np.append(sm,sm[0]); root[:,1]-=sm
        TT=s.fk(Rg,root); sk=s.skin(Rg,TT,s.V[feet],s.w[feet]); mn=sk[...,1].min(1)
        # foot slip: speed of contact vertices relative to ground moving at -v
        v=stride/cyc; dt=cyc/F; vel=np.diff(sk,axis=0)/dt; low=(sk[:-1,:,1]<.012)&(sk[1:,:,1]<.012); vx=vel[...,0][low]+v; vz=vel[...,2][low]
        s.w_info=dict(v=v,sole=(mn.min(),mn.max()),slip=float(np.sqrt((vx**2).mean())),bias=float(np.median(vx)),slipz=float(np.sqrt((vz**2).mean()))); s.walk_t=u*cyc
        s.walkR=Rg; s.walkRoot=root; return v
    def idle(s,name,a,L,fade=20):
        Rg,T,_,_=anim(name); Rg=orth(Rg); r=np.linalg.norm(s.T[JI['L Thigh']]-s.T[JI['L Foot']])/np.linalg.norm(T[0,JI['L Thigh']]-T[0,JI['L Foot']])
        X=Rg[a:a+L+1].copy(); root=T[a:a+L+1,0].copy()
        for f in range(1,fade+1):   # blend tail toward the frames before the start
            k=f/fade; k=k*k*(3-2*k); i=L-fade+f; src=a-fade+f
            for j in range(len(J)):
                X[i,j]=Slerp([0,1],Ro.from_matrix([X[i,j],Rg[src,j]]))(k).as_matrix()
            root[i]=root[i]*(1-k)+T[src,0]*k
        root[:,[0,2]]-=root[:,[0,2]].mean(0); root*=r
        X=X[::3]; root=root[::3]; assert (L%3)==0
        TT=s.fk(X,root); feet=np.flatnonzero((s.w[:,[JI[k] for k in('L Foot','R Foot','L Toe0','R Toe0')]]).sum(1)>.6)
        sk=s.skin(X,TT,s.V[feet],s.w[feet]); root[:,1]-=np.median(sk[...,1].min(1)); c=TT[:,[JI['L Foot'],JI['R Foot']]].mean((0,1)); root[:,[0,2]]-=c[[0,2]]*[1,1]; root[:,0]-=.06
        s.idleR=X; s.idleRoot=root; s.idle_t=np.arange(len(X))*.1; s.i_info=dict(foot=float(np.ptp(TT[:,[JI['L Foot'],JI['R Foot']]],0).max()),sole=float((sk[...,1].min(1)-np.median(sk[...,1].min(1))).min()))
    def local(s,Rg):
        q=np.stack([Ro.from_matrix(Rg[:,i] if P[i]<0 else np.einsum('fba,fbc->fac',Rg[:,P[i]],Rg[:,i])).as_quat() for i in range(len(J))],1)
        for f in range(1,len(q)): q[f]*=np.sign((q[f]*q[f-1]).sum(-1,keepdims=True)+1e-12)
        return q
    def export(s,path,mats,images,name):
        """mats: list of dict(gltf material); s.M index -> mats"""
        buf=bytearray(); views=[]; acc=[]
        def add(b,target=None):
            while len(buf)%4: buf.append(0)
            v={'buffer':0,'byteOffset':len(buf),'byteLength':len(b)}; 
            if target: v['target']=target
            buf.extend(b); views.append(v); return len(views)-1
        def A(x,ct,ty,target=None,mm=False,norm=False):
            d={'bufferView':add(x.tobytes(),target),'componentType':ct,'count':len(x),'type':ty}
            if norm:d['normalized']=True
            if mm: y=x.reshape(len(x),-1); d['min']=y.min(0).tolist(); d['max']=y.max(0).tolist()
            acc.append(d); return len(acc)-1
        prims=[]; tris=0
        parts=[(m,s.V,s.w,s.VN,s.lv,s.uv,s.L[s.M==m]) for m in range(len(s.mats)) if (s.M==m).any()]+[(len(s.mats)+i,)+e for i,e in enumerate(s.extra)]
        for m,V,w,VN,lv,uv,L in parts:
            l=L.reshape(-1); key=np.concatenate([lv[l][:,None],np.round(uv[l]*8192),np.round(VN[l]*40)],1).astype(np.int64)
            _,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1)
            # keep order for cache friendliness
            o=np.argsort(fi); rk=np.empty_like(o); rk[o]=np.arange(len(o)); c=l[fi[o]]; ind=rk[inv]; v=lv[c]
            ww=w[v]; top=np.argsort(-ww,1)[:,:4]; tw=np.take_along_axis(ww,top,1); tw/=tw.sum(1,keepdims=True); q=np.floor(tw*255); q[:,0]+=255-q.sum(1); top[q==0]=0
            at={'POSITION':A(V[v].astype('<f4'),5126,'VEC3',34962,True),'NORMAL':A(VN[c].astype('<f4'),5126,'VEC3',34962),
                'TEXCOORD_0':A(np.stack([uv[c][:,0],1-uv[c][:,1]],1).astype('<f4'),5126,'VEC2',34962),'JOINTS_0':A(top.astype('u1'),5121,'VEC4',34962),'WEIGHTS_0':A(q.astype('u1'),5121,'VEC4',34962,norm=True)}
            prims.append({'attributes':at,'indices':A(ind.astype('<u2'),5123,'SCALAR',34963),'material':m}); tris+=len(L)
        nJ=len(J); ibm=np.zeros((nJ,4,4)); 
        for i in range(nJ): m=np.eye(4); m[:3,:3]=s.R[i]; m[:3,3]=s.T[i]; ibm[i]=np.linalg.inv(m).T
        ib=A(ibm.astype('<f4').reshape(nJ,16),5126,'MAT4')
        q0=s.local(s.idleR); qw=s.local(s.walkR)
        nodes=[{'name':name,'children':[1,2]},{'name':name+'_body','mesh':0,'skin':0},{'name':'hips_root','children':[3]}]
        for i,k in enumerate(J):
            n={'name':k.replace(' ','_'),'rotation':q0[0,i].tolist(),'translation':(s.idleRoot[0] if i==0 else s.off[i]).tolist()}
            ch=[3+c for c in range(nJ) if P[c]==i]; 
            if ch:n['children']=ch
            nodes.append(n)
        an=[]
        for nm,t,q,root in(('walk',s.walk_t,qw,s.walkRoot),('idle',s.idle_t,q0,s.idleRoot)):
            ti=A(t.astype('<f4'),5126,'SCALAR',mm=True); sm=[];ch=[]
            sm.append({'input':ti,'output':A(root.astype('<f4'),5126,'VEC3'),'interpolation':'LINEAR'}); ch.append({'sampler':0,'target':{'node':3,'path':'translation'}})
            for i in range(nJ):
                sm.append({'input':ti,'output':A(q[:,i].astype('<f4'),5126,'VEC4'),'interpolation':'LINEAR'}); ch.append({'sampler':len(sm)-1,'target':{'node':3+i,'path':'rotation'}})
            an.append({'name':nm,'samplers':sm,'channels':ch})
        im=[{'mimeType':mt,'bufferView':add(b),'name':n} for n,mt,b in images]
        g={'asset':{'version':'2.0','generator':'greenford people','copyright':'Avatar and motion: Microsoft Rocketbox, (c) 2020 Microsoft, MIT License'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':nodes,'meshes':[{'name':name,'primitives':prims}],
           'skins':[{'joints':list(range(3,3+nJ)),'inverseBindMatrices':ib,'skeleton':2}],'animations':an,'materials':mats,'images':im,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'textures':[{'source':i,'sampler':0} for i in range(len(im))],
           'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':0}]}
        while len(buf)%4: buf.append(0)
        g['buffers'][0]['byteLength']=len(buf); js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
        open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(buf),0x004E4942)+buf)
        s.tris=tris; return tris
