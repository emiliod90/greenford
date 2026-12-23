import numpy as np, heapq
from scipy.spatial import cKDTree
def decimate(S,tol=.0017,btol=.0009,maxlen=.40,ndot=.94,target=None):
    T=S.T.reshape(-1,3); tr=cKDTree(T); par=np.arange(len(T))
    for i,j in tr.query_pairs(1.5e-4):
        a,b=i,j
        while par[a]!=a: a=par[a]
        while par[b]!=b: b=par[b]
        if a!=b: par[max(a,b)]=min(a,b)
    for i in range(len(par)):
        r=i
        while par[r]!=r: r=par[r]
        par[i]=r
    u,inv=np.unique(par,return_inverse=True); V=T[u]; F=inv.reshape(-1,3); tg=S.tag; ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); F=F[ok]; tg=tg[ok]; n=len(F)
    NV=S.B.G(V); F=F.tolist(); tg=list(tg); inc=[set() for _ in V]
    for i,f in enumerate(F):
        for v in f: inc[v].add(i)
    alive=n
    def nbrs(v): return {w for i in inc[v] for w in F[i]}-{v}
    def feat(v):
        d={}
        for i in inc[v]:
            for w in F[i]:
                if w!=v: d.setdefault(w,[]).append(tg[i])
        return [w for w,t in d.items() if len(t)!=2 or t[0]!=t[1]]
    H=[]
    def push(v):
        for w in nbrs(v):
            l=float(np.linalg.norm(V[v]-V[w]))
            if l<maxlen: heapq.heappush(H,(l,v,w))
    for v in range(len(V)): push(v)
    B=S.B
    while H:
        if target and alive<=target: break
        l,v,w=heapq.heappop(H)
        if not inc[v] or not inc[w]: continue
        if w not in nbrs(v): continue
        ff=feat(v)
        if len(ff)==2:
            if w not in ff: continue
            o=ff[0] if ff[1]==w else ff[1]; d=V[o]-V[w]; L=np.linalg.norm(d)
            if L<1e-9: continue
            t=(V[v]-V[w])@d/L/L
            if not 0<=t<=1 or np.linalg.norm(V[v]-V[w]-d*t)>btol: continue
        elif ff: continue
        if NV[v]@NV[w]<ndot: continue
        sh=inc[v]&inc[w]
        if len(nbrs(v)&nbrs(w))!=len(sh): continue
        rest=inc[v]-sh; new=[[w if q==v else q for q in F[i]] for i in rest]
        if not new: continue
        P=V[np.array(new)]; O=V[np.array([F[i] for i in rest])]; cn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); co=np.cross(O[:,1]-O[:,0],O[:,2]-O[:,0]); ln=np.linalg.norm(cn,axis=1); lo=np.linalg.norm(co,axis=1)
        if (ln<2e-8).any(): continue
        big=lo>1e-7
        if ((cn*co).sum(1)[big]<.8*(ln*lo)[big]).any(): continue
        NN=NV[np.array(new)].mean(1)
        if ((cn*NN).sum(1)<.75*ln).any(): continue
        q=np.concatenate([P.mean(1),(P[:,0]+P[:,1])/2,(P[:,1]+P[:,2])/2,(P[:,0]+P[:,2])/2])
        if abs(B.F(q)).max()>tol: continue
        for i in sh:
            for q_ in F[i]: inc[q_].discard(i)
            alive-=1
        for i,f in zip(rest,new): F[i]=f; inc[w].add(i)
        inc[v]=set(); push(w)
        for q_ in nbrs(w): heapq.heappush(H,(float(np.linalg.norm(V[q_]-V[w])),q_,w)) if np.linalg.norm(V[q_]-V[w])<maxlen else None
    live=sorted({i for s in inc for i in s}); S.T=V[np.array([F[i] for i in live])]; S.tag=np.array([tg[i] for i in live],object); S.n=S.B.G(S.T.mean(1)); print('  skin',n,'->',len(live))
