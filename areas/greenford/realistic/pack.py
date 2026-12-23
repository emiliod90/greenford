import numpy as np,cv2,os,sys,pyoidn
from pyoidn.denoise import denoise
def dn(n):
    x=np.clip(np.nan_to_num(np.load(n)[:,:,:3]),0,20).astype('f4'); return denoise(np.ascontiguousarray(x),hdr=True,filter_type=pyoidn.OIDN_FILTER_TYPE_RT_LIGHTMAP)
def small(raw,den,npz):
    # tiny parts: use the true average of their samples instead of a guess from neighbours
    N=raw.shape[0]; d=np.load(npz); out=den.copy(); k=0
    for s,t in zip(d['s'],d['t']):
        p=d['u'][s:s+t]*N; w=p.max(0)-p.min(0); q=cv2.minAreaRect(p.astype('f4'))[1]
        if min(q)>11 or max(q)<.01: continue
        x0,y0=np.maximum(np.floor(p.min(0)).astype(int)-4,0); x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+5,N); m=np.zeros((y1-y0,x1-x0),'u1'); cv2.fillConvexPoly(m,np.round(p-[x0,y0]-.5).astype('i4'),1)
        r=raw[y0:y1,x0:x1]; ok=(m>0)&(r.sum(2)>0)
        if ok.sum()<1: continue
        L=max(q); 
        if L<45: c=np.median(r[ok],0)*.35+r[ok].mean(0)*.65 if ok.sum()>12 else r[ok].mean(0); v=np.broadcast_to(c.astype('f4'),r.shape)
        else:
            w_=ok.astype('f4'); b=cv2.GaussianBlur(r*w_[:,:,None],(0,0),9); v=b/np.maximum(cv2.GaussianBlur(w_,(0,0),9),1e-4)[:,:,None]
        g=cv2.dilate(m,np.ones((5,5),'u1'))>0; g&=(out[y0:y1,x0:x1].sum(2)<1e-6)|(m>0)|True; out[y0:y1,x0:x1][g]=v[g]; k+=1
    mk=np.zeros((N,N),'u1')
    for s,t,f in zip(d['s'],d['t'],d['soft']):
        if f: cv2.fillPoly(mk,[np.round(d['u'][s:s+t]*N-.5).astype('i4')],1)
    if mk.any():
        lum=out.mean(2); big=cv2.GaussianBlur(lum*mk,(0,0),40)/np.maximum(cv2.GaussianBlur(mk.astype('f4'),(0,0),40),1e-3); w=((mk>0)&(lum>big*.62)).astype('f4'); b=cv2.GaussianBlur(out*w[:,:,None],(0,0),7)/np.maximum(cv2.GaussianBlur(w,(0,0),7),1e-3)[:,:,None]; keep=lum>big*1.9; g=(cv2.dilate(mk,np.ones((3,3),'u1'))>0)&~keep; out[g]=b[g]
    print('small parts',k); return out
RAW=lambda n:np.clip(np.nan_to_num(np.load(n)[:,:,:3]),0,20).astype('f4')
for tag,out in(('in','light2'),('st','light')):
    if not os.path.exists(f'lm_{tag}_sky.npy'): continue
    r=RAW(f'lm_{tag}_sky.npy'); l=dn(f'lm_{tag}_sky.npy'); s=f'lm_{tag}_sun.npy'
    if os.path.exists(s): l=l+dn(s); r=r+RAW(s)
    l=small(r,l,{'in':'uv_inside.npz','st':'uv_static.npz'}[tag])
    print(tag,np.percentile(l,[50,90,99,99.9])); e=np.sqrt(np.clip(l/2,0,1)); cv2.imwrite(f'site/{out}.jpg',(e[::-1,:,::-1]*255+.5).astype('u1'),[1,92])
