import sys; sys.path.insert(0,'/tmp/w')
from core import *
OUT='/home/claude/gw/new/people/'
TX=lambda a,k:(glob.glob(f'/tmp/dl/rb/Assets/Avatars/Adults/{a}/Textures/*{k}.tga') or [None])[0]
def rd(a,k): return np.array(Image.open(TX(a,k)))
def rs(im,n): return cv2.resize(im,(n,n) if np.isscalar(n) else n,interpolation=cv2.INTER_AREA)
def jpg(im,q):
    b=io.BytesIO(); Image.fromarray(np.clip(im,0,255).astype('u1')).save(b,'JPEG',quality=q,optimize=True,subsampling=2); return b.getvalue()
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def hsvshift(im,mask,h=None,sat=1,val=1):
    x=cv2.cvtColor(im.astype('f4')/255,cv2.COLOR_RGB2HSV)
    if h is not None: x[...,0]=h
    x[...,1]=np.clip(x[...,1]*sat,0,1); x[...,2]=np.clip(x[...,2]*val,0,1)
    y=cv2.cvtColor(x,cv2.COLOR_HSV2RGB)*255; m=mask[...,None]; return im*(1-m)+y*m
def grey(im,mask,gain,bias,tint=(1.03,1,.95)):
    l=im.astype('f4').mean(-1,keepdims=True)*gain+bias; return im*(1-mask[...,None])+l*np.array(tint)*mask[...,None]
def tex(a,edit):
    bc,hc=rd(a,'body_color').astype('f4'),rd(a,'head_color').astype('f4'); bn,hn=rd(a,'body_normal').astype('f4'),rd(a,'head_normal').astype('f4')
    bs,hs=rd(a,'body_specular')[...,0].astype('f4'),rd(a,'head_specular')[...,0].astype('f4')
    op=rd(a,'opacity_color').astype('f4') if TX(a,'opacity_color') else None
    if edit: bc,hc,hn,op=edit(bc,hc,hn,op)
    im=[];
    def orm(s,base,k,m,n=256):
        r=np.clip(base-s/255*k,m,1)*255; r=rs(r,n); return jpg(np.stack([np.full_like(r,255),r,np.zeros_like(r)],-1),80)
    im+=[('body_color','image/jpeg',jpg(rs(bc,1024),90)),('body_normal','image/jpeg',jpg(rs(bn,1024),84)),('body_rough','image/jpeg',orm(bs,.95,1.6,.38)),
         ('head_color','image/jpeg',jpg(rs(hc,1024),92)),('head_normal','image/jpeg',jpg(rs(hn,1024),84)),('head_rough','image/jpeg',orm(hs,.80,1.3,.12))]
    if op is not None:
        h,w=op.shape[:2]; al=op[...,3]; good=(al>=60)&(op[...,:3].max(-1)>14)
        _,lab=cv2.distanceTransformWithLabels((~good).astype('u1'),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
        idx=np.zeros(lab.max()+1,int); src=np.flatnonzero(good.ravel()); idx[lab.ravel()[src]]=src
        rgb=op[...,:3].reshape(-1,3)[idx[lab]]; sz=(1024 if w>h else 512, 512) if w!=h else (512,512)
        if w==4*h: sz=(1024,256)
        if w!=h: sz=(512,int(512*h/w))
        aa=np.clip(rs(al,sz)*1.35,0,255); o=np.dstack([rs(rgb,sz),aa]).clip(0,255).astype('u1'); o[...,:3]=np.where(aa[...,None]<8,(o[...,:3]//16)*16,o[...,:3])
        b=io.BytesIO(); Image.fromarray(o).quantize(256,method=Image.Quantize.FASTOCTREE,dither=0).save(b,'PNG',optimize=True); im.append(('hair_alpha','image/png',b.getvalue()))
    return im
def mats(kinds,im,dbl,extra=()):
    ix={n:i for i,(n,_,_) in enumerate(im)}; M=[]
    for k in kinds:
        if k=='opacity': M.append({'name':'hair','pbrMetallicRoughness':{'baseColorTexture':{'index':ix['hair_alpha']},'metallicFactor':0,'roughnessFactor':.75},'alphaMode':'MASK','alphaCutoff':.4,'doubleSided':True})
        else:
            m={'name':k,'pbrMetallicRoughness':{'baseColorTexture':{'index':ix[k+'_color']},'metallicRoughnessTexture':{'index':ix[k+'_rough']},'metallicFactor':0,'roughnessFactor':1},'normalTexture':{'index':ix[k+'_normal']}}
            if dbl and k=='body' or dbl==2: m['doubleSided']=True
            M.append(m)
    return M+list(extra)
# ---- edits
def e_f09(bc,hc,hn,op):          # woman in her sixties: grey hair, age lines borrowed from the older man's skin (same UV layout)
    o=rd('Male_Adult_03','head_color').astype('f4'); on=rd('Male_Adult_03','head_normal').astype('f4'); s=2048/660
    Y,X=np.mgrid[0:2048,0:2048]/s; g=lambda x,q:cv2.GaussianBlur(x,(0,0),q)
    m=1-ss(np.hypot((X-330)/112,(Y-215)/112),.62,1.0)
    beard=1-.75*np.exp(-(((X-330)/75)**2+((Y-272)/34)**2)**2)      # not the stubble
    for ex in(284,376): beard*=1-np.exp(-(((X-ex)/30)**2+((Y-184)/12)**2)**2); beard*=1-.9*np.exp(-(((X-ex)/36)**2+((Y-166)/9)**2)**2)
    m=(m*beard).astype('f4')
    l=np.log(o.mean(-1)+8); d=g(l,2.5)-g(l,42); hc=hc*np.exp(np.clip(d,-.45,.2)*.7*m)[...,None]
    hn=hn*(1-.5*m[...,None])+on*.5*m[...,None]
    lum=g(hc.mean(-1),5); hair=1-ss(lum,78,112); hair=np.maximum(hair,0)*(1-np.exp(-(((X-330)/100)**2+((Y-215)/92)**2)**4)); hair*=ss(Y,-1,0)*(Y<395)
    hair=np.maximum(hair,((X>440-(Y-470)*1.02)&(Y>455))*1.); hair=g(hair.astype('f4'),4)
    teal=((hc[...,1]>hc[...,0]*1.4))*1.; hc=hsvshift(hc,g(teal.astype('f4'),2),sat=.1,val=.35)
    hc=grey(hc,hair,1.75,28); 
    for ex in(284,376): br=np.exp(-(((X-ex)/30)**2+((Y-163)/9)**2)**2); hc=grey(hc,(br*.6).astype('f4'),1,6)
    hc=hsvshift(hc,(m*.5+0*X).astype('f4'),sat=.8)
    lip=np.exp(-(((X-330)/36)**2+((Y-268)/14)**2)**2).astype('f4'); hc=hsvshift(hc,lip*.7,sat=.72)
    op[...,:3]=grey(op[...,:3],np.ones(op.shape[:2],'f4'),1.75,30); return bc,hc,hn,op
def e_m03(bc,hc,hn,op):          # hair cards dropped (they caught dark bands); short grey hair painted less pink
    s=2048/660; Y,X=np.mgrid[0:2048,0:2048]/s; r=np.abs(X-330); side=ss(r,88,118)*(1-ss(Y,255,300)); ear=np.exp(-(((r-152)/34)**2+((Y-232)/46)**2)**3); top=(1-ss(Y,45,85))*.55
    m=cv2.GaussianBlur(np.clip(np.maximum(side*(1-ear),top),0,1).astype('f4'),(0,0),8); return bc,grey(hc,m*.8,1.0,2),hn,None
def e_m17(bc,hc,hn,op):
    m=np.zeros(bc.shape[:2],'u1'); s=2048; m[int((.28+428/2000)*s):int((.28+478/2000)*s),int((.3+436/2000)*s):int((.3+524/2000)*s)]=255
    b=bc.astype('u1'); black=(b.max(-1)<62); m[~black&(m>0)]=255; k=cv2.dilate(((m>0)&(b.min(-1)>38)).astype('u1')*255,np.ones((9,9)))
    bc=cv2.inpaint(b,k,5,cv2.INPAINT_TELEA).astype('f4'); blue=ss(bc[...,2]-bc[...,0],30,70); bc=hsvshift(bc,blue,h=212,sat=.55,val=.62); return bc,hc,hn,op   # logo off, navy instead of bright blue
def e_f03(bc,hc,hn,op):
    pur=ss(np.minimum(bc[...,0],bc[...,2])-bc[...,1],12,45); pur[int(.27*2048):int(.53*2048),:int(.31*2048)]=0
    return hsvshift(bc,pur,h=352,sat=.62,val=.85),hc,hn,op          # purple top to a softer brick red
def e_f06(bc,hc,hn,op): 
    h=cv2.cvtColor(hc/255,cv2.COLOR_RGB2HSV); w=cv2.GaussianBlur((h[...,1]<.1).astype('f4')*(hc.mean(-1)>40),(0,0),2); T=np.array([.56,.62,.70])
    hc=hc*(1-w[...,None])+hc*T*w[...,None]; op[...,:3]=np.where(op[...,:3].mean(-1,keepdims=True)>55,op[...,:3]*T,op[...,:3]); hs=cv2.cvtColor(bc/255,cv2.COLOR_RGB2HSV); tun=cv2.GaussianBlur((ss(hs[...,0],33,41)*(hs[...,2]>.1)).astype('f4'),(0,0),1.5); return hsvshift(bc,tun,h=205,sat=.45,val=.72),hc,hn,op   # dusty blue scarf, slate tunic
def belly(V,w,T):
    t=w[:,[JI[k] for k in('Pelvis','Spine','Spine1','Spine2')]].sum(1); y=V[:,1]; r=np.exp(-((y-1.09)/.16)**2); V=V.copy(); fr=np.clip((V[:,0]+.02)/.12,0,1); 
    V[:,0]+=.075*r*fr*t; V[:,2]*=1+.13*np.exp(-((y-1.06)/.2)**2)*t; return V
S=[ # id, avatar, height, curl clip, walk, cycle, idle(start,len), edit, double, morph, desc
 (1,'Male_Adult_12',1.84,'m_idle_neutral_02','m_walk_cool_02',1.13,('m_idle_neutral_07',423,165),None,0,None,'Black man, 30s, tall and slim; open denim jacket, white T-shirt, light jeans, white trainers'),
 (2,'Female_Adult_06',1.63,'f_idle_neutral_02','f_walk_neutral_01',1.15,('f_idle_neutral_02',39,165),e_f06,1,None,'Woman, 40s, dusty-blue fringed headscarf, long slate tunic and trousers, flat shoes'),
 (3,'Male_Adult_03',1.74,'m_idle_neutral_02','m_walk_neutral_01',1.15,('m_idle_neutral_05',27,150),e_m03,0,None,'White man, about 70, grey hair; tweed jacket, dark red shirt, black trousers; unhurried walk'),
 (4,'Female_Adult_03',1.61,'f_idle_neutral_02','f_walk_neutral',1.13,('f_idle_neutral_05',267,135),e_f03,0,None,'East Asian woman, 20s, black bob; strappy brick-red summer top, black trousers, flats'),
 (5,'Male_Adult_17',1.77,'m_idle_neutral_02','m_walk_neutral',1.07,('m_idle_neutral_04',315,135),e_m17,0,None,'South Asian man, 20s, goatee and cap; navy and grey zip hoodie, jeans, trainers, backpack'),
 (6,'Female_Adult_09',1.59,'f_idle_neutral_02','f_walk_neutral_03',1.15,('f_idle_neutral_04',27,180),e_f09,0,None,'White woman, 60s, grey hair tied up; long brown cardigan, white shirt, dark trousers, cross-body bag; short steps'),
 (7,'Male_Adult_14',1.73,'m_idle_neutral_02','m_walk_neutral_02',1.09,('m_idle_neutral_09',231,180),None,0,belly,'White man, 50s, heavier build, receding hair; grey shirt, belt, chinos, brown shoes'),
 (8,'Female_Adult_11',1.70,'f_idle_neutral_02','f_walk_self-assured',1.12,('f_idle_neutral_01',75,180),None,1,None,'Mixed-heritage woman, 30s, dark curly hair up; brown knitted jumper and skirt, belt, tall boots'),
]
if __name__=='__main__':
    from bags import bag
    man=[]; os.makedirs(OUT,exist_ok=True); only=[int(x) for x in sys.argv[1:]]
    for (i,av,H,curl,wk,cyc,idl,ed,dbl,mo,desc) in S:
        if only and i not in only: continue
        p=Person(av,H,curl,mo); v=p.walk(wk,cyc); p.idle(*idl); im=tex(av,ed); ex=[]
        kinds=list(p.mats)
        if i==3: k=p.mats.index('opacity'); q=p.M!=k; p.L=p.L[q]; p.M=p.M[q]; p.mats=kinds=[x for x in kinds if x!='opacity']; assert k==2
        if i in(5,6): ex=bag(p,i,im)
        n=p.export(f'{OUT}person_{i}.glb',mats(kinds,im,dbl,ex),im,f'person_{i}'); sz=os.path.getsize(f'{OUT}person_{i}.glb')
        print(i,av,kinds,'tris',n,'KB',sz//1024,{k:len(b)//1024 for k,_,b in im},{k:np.round(x,3).tolist() for k,x in {**p.w_info,**p.i_info}.items()})
        man.append(dict(file=f'person_{i}.glb',height=round(H,2),walkCycle=cyc,walkSpeed=round(float(v),3),idleSeconds=round(float(p.idle_t[-1]),2),triangles=n,bytes=sz,description=desc,source=f'Microsoft Rocketbox {av}; motion {wk}, {idl[0]}'))
    if not only: json.dump({'facing':'+X','up':'+Y','units':'m','animations':['walk','idle'],'people':man},open(OUT+'manifest.json','w'),indent=1); print('total MB',sum(m['bytes'] for m in man)/1e6)
