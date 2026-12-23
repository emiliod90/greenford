import cv2,numpy as np,json,glob
from PIL import Image,ImageDraw,ImageFont,ImageFilter
# colour corrections to believable albedo (sRGB)
def adj(n,mul,sat,add=0):
    f=f'tex/{n}_c.jpg'; a=cv2.imread(f).astype('f4')/255; g=a.mean(2,keepdims=True); a=(g+(a-g)*sat)*np.array(mul)[::-1]+add
    cv2.imwrite(f,(np.clip(a,0,1)*255).astype('u1'),[1,88])
ONLY=1
if not ONLY: adj('redbrick',(1.08,1.12,1.1),.72)
if not ONLY: adj('brownbrick',(1.3,1.27,1.25),.8); adj('bluebrick',(1.5,1.47,1.40),.65,.03)
if not ONLY: adj('buffstone',(1.12,1.12,1.12),.75,.03); adj('slabs',(1.28,1.27,1.24),1); adj('blockpave',(1.3,1.32,1.32),.72); adj('asphalt',(1.3,1.3,1.3),1,.185)
if not ONLY: adj('concrete',(1.1,1.1,1.1),.9); adj('rooftile',(1.35,1.3,1.3),.8); adj('grass',(1.25,1.2,1.3),.72,.03); adj('whitebrick',(1.05,1.05,1.05),.8)
G='/usr/share/fonts/truetype/adf/'; gill=[f for f in glob.glob(G+'*') if 'illiusADF-Bold.' in f][0]
F='/usr/share/fonts/truetype/google-fonts/ofl/'; ff=lambda k:sorted(glob.glob(F+k+'/*.ttf'))[0]
S=2048; im=Image.new('RGB',(S,S),(120,120,120)); d=ImageDraw.Draw(im); reg={}; cur=[4,4,0]
def place(name,w,h,draw):
    if cur[0]+w+8>S: cur[0]=4; cur[1]+=cur[2]+8; cur[2]=0
    x,y=cur[0],cur[1]; t=Image.new('RGB',(w,h)); draw(t,ImageDraw.Draw(t)); im.paste(t,(x,y)); cur[0]+=w+8; cur[2]=max(cur[2],h)
    reg[name]=[(x+1)/S,1-(y+h-1)/S,(x+w-1)/S,1-(y+1)/S]
def fit(dr,txt,font,box,fill,track=0):
    x0,y0,x1,y1=box; s=int((y1-y0)*1.25)
    while True:
        f=ImageFont.truetype(font,s); b=dr.textbbox((0,0),txt,font=f)
        if b[2]-b[0]<=x1-x0 and b[3]-b[1]<=y1-y0: break
        s-=1
    dr.text(((x0+x1-(b[2]-b[0]))/2-b[0],(y0+y1-(b[3]-b[1]))/2-b[1]),txt,font=f,fill=fill)
def sign(name,txt,bg,fg,font,w=760,h=104,sub=None,border=None):
    def dr(t,q):
        q.rectangle([0,0,w,h],fill=bg)
        if border: q.rectangle([5,5,w-6,h-6],outline=border,width=4)
        if sub: fit(q,txt,font,(30,12,w-30,h*.62),fg); fit(q,sub[0],font,(60,h*.70,w-60,h*.92),sub[1])
        else: fit(q,txt,font,(30,22,w-30,h-24),fg)
    place(name,w,h,dr)
A=ff('anton');R=ff('archivoblack');M=ff('montserrat');B=ff('bitter');P='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf';L='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
navy=(28,38,120)
def st(t,q): q.rectangle([0,0,900,100],fill=navy); fit(q,'GREENFORD  STATION',gill,(40,24,860,76),(245,245,245))
place('station',900,90,st)
for a in [('food','FOOD & WINE',(150,24,28),(250,245,230),R),('fruit','FRUITERERS',(24,84,48),(245,225,120),P),('barber','THE BARBERS',(24,26,32),(235,235,235),A),('laund','LAUNDERETTE',(228,232,236),(28,70,150),R),('cafe','LANE CAFE',(236,222,190),(110,40,28),P),('nails','NAILS & BEAUTY',(206,120,150),(255,255,255),M),('take','PIZZA & GRILL',(196,60,24),(255,236,180),R),('hard','HARDWARE',(230,186,40),(30,30,30),R),
 ('cars','CAR SALES',(18,92,62),(240,240,240),L),('fish','FISH & CHIPS',(226,120,30),(250,240,60),R),('deli','OLDFIELD DELI',(70,30,34),(235,215,170),P),('hair','HAIR SALON',(40,42,46),(220,200,160),M),('phone','PHONE REPAIRS',(20,110,190),(255,255,255),L),('bake','BAKERY',(240,232,215),(120,60,24),P),('news','NEWS',(34,36,42),(235,235,235),R),('flow','FLOWERS',(232,222,196),(60,84,50),P)]: sign(*a)
sign('pharm','PHARMACY',(236,236,230),(20,84,60),P,sub=('DRY CLEANERS',(170,28,30)))
def panel(t,q):
    q.rectangle([0,0,260,400],fill=(238,238,238)); q.rounded_rectangle([30,40,230,170],14,fill=navy); fit(q,'GREENFORD',gill,(44,60,216,150),(255,255,255))
    q.rounded_rectangle([60,200,200,340],26,fill=(190,30,34)); q.rounded_rectangle([84,218,176,300],14,fill=(240,240,240)); q.rectangle([96,232,164,264],fill=(190,30,34)); q.ellipse([98,274,114,290],fill=(190,30,34)); q.ellipse([146,274,162,290],fill=(190,30,34)); q.line([92,322,80,336],fill=(240,240,240),width=7); q.line([168,322,180,336],fill=(240,240,240),width=7)
place('totem',260,400,panel)
def plate(c):
    def f(t,q): q.rectangle([0,0,260,56],fill=c); fit(q,'GF26 LNE' if c[2]<120 else 'UB06 GFD',L,(14,10,246,46),(16,16,16))
    return f
place('plateR',260,56,plate((242,196,30))); place('plateF',260,56,plate((240,240,240)))
def atm(t,q): q.rectangle([0,0,160,240],fill=(60,64,70)); q.rectangle([12,8,148,40],fill=(20,20,24)); fit(q,'cash',L,(30,12,130,34),(235,235,235)); q.rectangle([30,60,130,130],fill=(60,120,170)); [q.rectangle([44+i*20,146+j*16,58+i*20,156+j*16],fill=(180,184,188)) for i in range(4) for j in range(4)]; q.rectangle([30,216,130,226],fill=(15,15,15))
place('atm',160,240,atm)
rr=np.random.default_rng(4)
def poster(k):
    def f(t,q):
        c=[(200,60,40),(30,120,140),(230,170,50),(90,60,140),(40,90,60)][k]; q.rectangle([0,0,200,300],fill=(245,245,240)); q.rectangle([10,10,190,190],fill=c)
        for i in range(5): x,y=rr.integers(20,150,2); s=rr.integers(20,50); q.ellipse([x,y,x+s,y+s],fill=tuple(int(v) for v in rr.integers(60,255,3)))
        [q.rectangle([20,210+i*18,int(rr.integers(110,180)),218+i*18],fill=(70,70,74)) for i in range(4)]
    return f
for k in range(5): place(f'poster{k}',200,300,poster(k))
def bus(t,q): q.rectangle([0,0,520,96],fill=(10,10,10)); fit(q,'E6',L,(14,14,120,82),(255,170,40)); fit(q,'Greenford Station',L,(140,24,506,74),(255,170,40))
place('bus',520,96,bus)
def bst(t,q): q.rectangle([0,0,160,200],fill=(240,240,240)); q.rectangle([12,12,148,100],fill=(190,30,34)); fit(q,'BUS',L,(24,24,136,56),(255,255,255)); fit(q,'STOP',L,(24,60,136,92),(255,255,255)); fit(q,'E6  92  105',L,(14,120,146,150),(20,20,20))
place('busstop',160,200,bst)
im.save('tex/signs.jpg',quality=93)
# interiors
W,H=512,340; I=Image.new('RGB',(2048,1360)); ireg={}
for k in range(16):
    t=Image.new('RGB',(W,H),(34,30,27)); q=ImageDraw.Draw(t); warm=k%3!=1
    for y in range(H): v=int(70-38*y/H); q.line([0,y,W,y],fill=(v+16*warm,v+6,v))
    q.polygon([(0,0),(W,0),(W-90,70),(90,70)],fill=(120,115,104)); 
    for i in range(4): x=130+i*70; q.rectangle([x,22+(i%2)*3,x+46,30+(i%2)*3],fill=(255,250,232))
    q.polygon([(0,H),(W,H),(W-90,250),(90,250)],fill=(92,84,74)); q.rectangle([90,70,W-90,250],fill=(104,96,84))
    for s in range(4):
        y=92+s*42; x=96
        while x<W-110:
            w=int(rr.integers(7,20)); h=int(rr.integers(16,32)); c=rr.integers(50,200,3); g=c.mean(); c=tuple(int(g*.55+v*.38) for v in c); q.rectangle([x,y+32-h,x+w,y+32],fill=c); x+=w+int(rr.integers(1,5))
        q.rectangle([92,y+32,W-92,y+36],fill=(60,54,46))
    for side in (0,1):
        for s in range(3):
            for j in range(6):
                x=4+j*13; y=int(110+s*62-(j*3)*(s-1)); c=rr.integers(50,190,3); g=c.mean(); c=tuple(int(g*.5+v*.35) for v in c); X=x if side==0 else W-x-12; q.rectangle([X,y,X+11,y+44-j*2],fill=c)
    if k%2: q.rectangle([150,206,370,300],fill=(120,82,52)); q.rectangle([150,200,370,210],fill=(180,160,130))
    t=t.filter(ImageFilter.GaussianBlur(1.6)); q=ImageDraw.Draw(t)
    for i in range(int(rr.integers(1,4))): x=int(rr.integers(10,430)); y=int(rr.integers(170,250)); poster(int(rr.integers(0,5))); c=tuple(int(v) for v in rr.integers(90,250,3)); q.rectangle([x,y,x+52,y+72],fill=(238,236,230)); q.rectangle([x+5,y+5,x+47,y+44],fill=c); q.rectangle([x+8,y+52,x+40,y+57],fill=(60,60,60))
    x,y=(k%4)*W,(k//4)*H; I.paste(t,(x,y)); ireg[str(k)]=[(x+2)/2048,1-(y+H-2)/1360,(x+W-2)/2048,1-(y+2)/1360]
I.save('tex/interior.jpg',quality=90)
json.dump({'s':reg,'i':ireg},open('reg.json','w'))
