import numpy as np, cv2, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O='/home/claude/gw/new/train/tex/'; I='/usr/share/fonts/opentype/inter/Inter-%s.otf'; F=lambda s,w='Bold':ImageFont.truetype(I%w,s)
rng=np.random.default_rng(3)
def noise(h,w,cells,oct=4):
    out=np.zeros((h,w),np.float32); a=1
    for o in range(oct):
        cy,cx=max(1,int(cells*h/w))*2**o,cells*2**o; g=rng.random((cy,cx)).astype(np.float32); g=np.pad(g,((2,2),(2,2)),'wrap')
        b=cv2.resize(g,None,fx=w/cx,fy=h/cy,interpolation=cv2.INTER_CUBIC); py,px=int(2*h/cy),int(2*w/cx); out+=a*(b[py:py+h,px:px+w]-.5); a*=.55
    return out
def nrm(h,k,p):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*k
    n=np.dstack([-gx,gy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); Image.fromarray(((n*.5+.5)*255).astype(np.uint8)).save(p,quality=90)
# --- moquette: own design. staggered cells, each with a small set of chips
S=1024; im=Image.new('RGB',(S*2,S*2),(24,42,104)); d=ImageDraw.Draw(im); N=8; c=S*2//N
B,R,W,Y,L=(24,42,104),(176,30,38),(214,216,220),(226,168,34),(52,92,172)
for j in range(N):
    for i in range(N):
        x,y=i*c,j*c; k=(i+2*j)%4
        d.rectangle((x,y,x+c,y+c),fill=(20,36,92) if (i+j)%2 else (28,49,118))
        q=c//8
        def P(*p,f): d.polygon([(x+a*q,y+b*q) for a,b in p],fill=f)
        if k==0: P((1,1),(5,1),(5,2),(2,2),(2,5),(1,5),f=R); P((4,4),(7,4),(7,7),f=L); P((5.6,2.6),(6.8,2.6),(6.8,3.4),(5.6,3.4),f=W)
        if k==1: P((1,7),(4,4),(5,5),(2,8),f=W); P((5,1),(7,1),(7,3),f=Y); P((1,1),(3,1),(3,1.8),(1,1.8),f=L)
        if k==2: P((3,2),(6,2),(6,3),(4,3),(4,6),(3,6),f=L); P((5,5),(7,5),(6,7),f=R); P((1,6.4),(2.4,6.4),(2.4,7.2),(1,7.2),f=Y)
        if k==3: P((1,2),(3,1),(3,4),f=Y); P((4,3),(7,3),(7,3.8),(4,3.8),f=R); P((4,5),(5,5),(5,7),(4,7),f=W); P((5.6,5.6),(7,5.6),(7,7),(5.6,7),f=L)
a=np.asarray(im.resize((S,S),Image.LANCZOS)).astype(np.float32)/255
yy,xx=np.mgrid[0:S,0:S]; w=S/170
weave=.5+.25*np.sin(2*np.pi*xx*128/S)*np.cos(2*np.pi*yy*128/S)+.25*np.sin(2*np.pi*(yy)*128/S)
fuzz=rng.random((S,S)); fuzz=cv2.GaussianBlur(fuzz.astype(np.float32),(3,3),.8)
a=a*(.72+.34*weave+.35*(fuzz-.5))[...,None]*(1+.10*noise(S,S,4))[...,None]+.012
Image.fromarray((a.clip(0,1)*255).astype(np.uint8)).save(O+'seat.jpg',quality=88)
nrm(cv2.resize((weave+fuzz*.8).astype(np.float32),(512,512),interpolation=cv2.INTER_AREA),.9,O+'seat_n.jpg')
# --- floor: speckled vinyl; ribs are in the normal map (one tile = 0.4 m, 16 ribs)
S=512; yy,xx=np.mgrid[0:S,0:S]
sp=rng.random((S,S)); n=noise(S,S,3,5); base=np.ones((S,S,3),np.float32)*np.array([.265,.258,.25]); rib=np.clip(1.6*np.sin(2*np.pi*yy*14/S)+.3,-1,1)*.5+.5
f=base*(1+.09*n)[...,None]; f*=(.80+.22*rib)[...,None]; f[sp>.985]+=.13; f[sp<.012]*=.55
for _ in range(26):
    x,y=rng.integers(0,S,2); l=rng.integers(10,70); an=rng.random()*3.14; o=f.copy(); cv2.line(o,(int(x),int(y)),(int(x+l*np.cos(an)),int(y+l*np.sin(an))),(.36,.37,.38),1,cv2.LINE_AA); f=f*.6+o*.4
Image.fromarray((f.clip(0,1)*255).astype(np.uint8)).save(O+'floor.jpg',quality=88); nrm(rib.astype(np.float32)*3+.15*n,.33,O+'floor_n.jpg')
# --- exterior paint grime, multiplied with the paint colour. u = 8 m, v: 0 = roof centre at top .. 1 = skirt bottom
H,Wd=1024,1024; g=np.ones((H,Wd),np.float32); v=np.linspace(0,1,H)[:,None]
n1=noise(H,Wd,6,5); n2=noise(H,Wd,24,3)
st=cv2.resize(np.pad(rng.random((1,256)).astype(np.float32),((0,0),(0,0))),(Wd,1),interpolation=cv2.INTER_CUBIC); st=np.repeat(st,H,0)
def S01(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
g-= .30*S01(.80,1.0,v)*(1+.9*n1)            # brake dust, low
g-= .22*(1-S01(.12,.40,v))*(1+1.0*n1)        # roof film
g-= .10*np.clip(st-.55,0,1)*S01(.36,.5,v)*(1-S01(.55,.95,v))*2   # rain streaks
g-= .035*(n1+.4)+.02*n2
g=g.clip(.2,1); tint=np.array([1,.965,.91]); k=(1-g)[...,None]; t3=g[...,None]*(1-k*(1-tint)*1.6)
Image.fromarray((t3.clip(0,1)*255).astype(np.uint8)).save(O+'paint.jpg',quality=86)
# --- underframe grime
S=256; n=noise(S,S,4,5); u=np.ones((S,S,3))*np.array([.5,.46,.42])*(1+.7*n)[...,None]; Image.fromarray((u.clip(0,1)*255).astype(np.uint8)).save(O+'under.jpg',quality=85)
# --- SIGNS atlas 1024
A=Image.new('RGB',(1024,1024),(240,240,238)); REG={}
def put(n,im,x,y): A.paste(im,(x,y)); REG[n]=[x/1024,y/1024,(x+im.width)/1024,(y+im.height)/1024]
ST=['West Ruislip','Ruislip Gardens','South Ruislip','Northolt','Greenford','Perivale','Hanger Lane','North Acton','East Acton','White City']
D=Image.new('RGB',(2048*2,140*2),(247,247,244)); d=ImageDraw.Draw(D); red=(214,32,36); xs=[190+i*413 for i in range(10)]
d.rectangle((xs[0],186,xs[-1],208),fill=red); d.polygon([(xs[-1]+20,178),(xs[-1]+20,216),(xs[-1]+64,197)],fill=red)
for i,(x,s) in enumerate(zip(xs,ST)):
    here=s=='Greenford'; end=i in(0,9)
    if here: d.rounded_rectangle((x-190,36,x+190,136),18,fill=red); d.ellipse((x-34,163,x+34,231),fill=(20,20,24)); d.ellipse((x-20,177,x+20,217),fill=(255,255,255))
    elif end: d.rectangle((x-10,160,x+10,234),fill=red)
    else: d.rectangle((x-9,208,x+9,238),fill=red)
    fs=64 if here else 52; f=F(fs,'Bold' if here else 'SemiBold'); w=d.textlength(s,font=f); d.text((max(14,min(4082-w,x-w/2)),86-fs*.62),s,font=f,fill=(255,255,255) if here else (22,30,70))
D=D.resize((2048,140),Image.LANCZOS); put('line_a',D.crop((0,0,1024,140)),0,0); put('line_b',D.crop((1024,0,2048,140)),0,140)
def ad(bg,fn):
    im=Image.new('RGB',(680,300),bg); d=ImageDraw.Draw(im); fn(im,d); return im.resize((340,150),Image.LANCZOS)
def grad(im,a,b):
    t=np.linspace(0,1,300)[:,None,None]; im.paste(Image.fromarray((np.broadcast_to(np.array(a)*(1-t)+np.array(b)*t,(300,680,3))).astype(np.uint8)))
T=lambda d,x,y,s,z,c,w='Bold':d.multiline_text((x,y),s,font=F(z,w),fill=c,spacing=6)
def a1(i,d): grad(i,(20,60,120),(240,150,90)); d.ellipse((470,120,600,250),fill=(255,220,140)); d.polygon([(330,300),(470,150),(560,240),(620,190),(680,250),(680,300)],fill=(24,40,70)); T(d,30,34,'Somewhere\nquieter.',66,(255,255,255)); T(d,32,240,'Marlow & Finch walking holidays',26,(255,240,220),'Medium')
def a2(i,d): [d.ellipse((440+k*62,70+(k%2)*60,560+k*62,190+(k%2)*60),fill=c) for k,c in enumerate([(230,70,50),(250,190,60),(90,150,70)])]; T(d,30,40,'Dinner,\nsorted.',74,(30,60,40)); T(d,32,232,'Pippin Box. Veg from nearby.',28,(30,60,40),'Medium')
def a3(i,d): d.rounded_rectangle((470,36,610,268),20,fill=(20,20,30)); d.rounded_rectangle((482,54,598,250),8,fill=(120,220,190)); T(d,30,50,'Learn a language\nbetween stops',50,(255,255,255)); T(d,32,214,'Parolo. Ten minutes a day.',30,(210,200,255),'Medium')
def a4(i,d): [d.rectangle((400+k*44,260-h,436+k*44,260),fill=(250,205,70)) for k,h in enumerate((60,95,80,140,170,210))]; T(d,30,36,'Your savings,\nup a notch',52,(255,255,255)); T(d,32,220,'Oakbridge Mutual',32,(250,205,70),'SemiBold')
def a5(i,d): grad(i,(250,235,215),(240,200,170)); d.ellipse((450,60,640,250),fill=(255,255,255)); d.ellipse((475,85,615,225),fill=(90,50,30)); d.arc((520,100,590,190),20,250,fill=(220,180,130),width=9); T(d,30,50,'The 7:52\nneeds this.',64,(80,40,25)); T(d,32,230,'Kettle Lane Coffee',30,(80,40,25),'SemiBold')
def a6(i,d): T(d,30,40,'Lost a glove?',66,(20,30,60)); T(d,32,130,'Lost property is open\nMonday to Friday',36,(20,30,60),'Medium'); d.rounded_rectangle((540,70,620,220),34,fill=(200,50,60)); d.rounded_rectangle((512,130,560,180),20,fill=(200,50,60))
def a7(i,d): grad(i,(10,10,24),(60,20,70)); [d.line((340+k*22,300,510,60),fill=(200,90+k*8,200),width=3) for k in range(16)]; T(d,30,40,'NIGHT\nORCHARD',70,(255,255,255),'ExtraBold'); T(d,32,232,'A new play. The Lantern Rooms',26,(230,190,240),'Medium')
def a8(i,d): d.rectangle((0,220,680,300),fill=(0,110,120)); T(d,30,40,'Please offer your seat',50,(0,80,90)); T(d,30,110,'to someone who needs it more',38,(0,80,90),'Medium'); T(d,30,238,'Not every reason to sit is visible',32,(255,255,255),'SemiBold')
for k,(bg,f) in enumerate([((0,0,0),a1),((244,238,214),a2),((84,60,170),a3),((14,70,60),a4),((0,0,0),a5),((250,210,70),a6),((0,0,0),a7),((235,246,246),a8)]): put(f'ad{k}',ad(bg,f),(k%3)*342,284+(k//3)*152)
# row 3 slot 3 -> misc
im=Image.new('RGB',(340,150),(44,46,50)); d=ImageDraw.Draw(im); [d.rounded_rectangle((8+k*17,10,16+k*17,140),4,fill=(8,8,9)) for k in range(19)]; put('grille',im,684,588)
im=Image.new('RGB',(400,60),(10,9,8)); t=Image.new('L',(100,15),0); ImageDraw.Draw(t).text((50,7),'WEST RUISLIP',font=ImageFont.truetype(I%'Medium',13),fill=255,anchor='mm'); t=np.asarray(t); d=ImageDraw.Draw(im)
for y in range(15):
    for x in range(100): d.ellipse((x*4,y*4,x*4+3.4,y*4+3.4),fill=(255,150,20) if t[y,x]>110 else (26,20,14))
put('dest',im,0,744)
im=Image.new('RGB',(200,200),(200,30,34)); d=ImageDraw.Draw(im); d.rectangle((8,8,191,191),outline=(255,255,255),width=4); T(d,22,18,'Passenger\nalarm',28,(255,255,255)); d.rounded_rectangle((30,108,170,140),8,fill=(120,10,14)); T(d,22,146,'Pull the handle\nin an emergency',15,(255,255,255),'SemiBold'); put('alarm',im,404,744)
im=Image.new('RGB',(200,200),(250,250,250)); d=ImageDraw.Draw(im); d.ellipse((50,14,150,114),outline=(205,25,30),width=13); d.line((68,32,132,96),fill=(205,25,30),width=12); T(d,20,126,'Keep clear of\nclosing doors',24,(20,20,30)); put('doors',im,608,744)
im=Image.new('RGB',(200,96),(26,52,130)); d=ImageDraw.Draw(im); T(d,14,14,'Priority seat',28,(255,255,255)); T(d,14,54,'Please give this seat up',14,(255,255,255),'SemiBold'); put('prio',im,812,744)
im=Image.new('RGB',(256,64)); q=np.zeros((64,256,3),np.float32); q[:]=np.array([222,170,22]); q*=(1-.25*(np.sin(np.arange(256)*2*np.pi/16)>.2))[None,:,None]; q*=(1+.16*noise(64,256,4))[...,None]; put('yellow',Image.fromarray(q.clip(0,255).astype(np.uint8)),0,810)
im=Image.new('RGB',(200,96),(232,232,230)); d=ImageDraw.Draw(im); d.ellipse((14,20,70,76),fill=(30,130,60)); T(d,82,20,'Door\ncontrol',26,(30,30,30)); put('ctl',im,812,844)
A.save(O+'signs.jpg',quality=93); import json; json.dump(REG,open(O+'signs.json','w'))
# lamps: left half white, right half red
im=np.zeros((32,64,3),np.uint8); im[:,:32]=(255,246,225); im[:,32:]=(255,24,12); Image.fromarray(im).save(O+'lamp.jpg',quality=95,subsampling=0)
sh=Image.new('RGB',(2048,1024)); sh.paste(A,(0,0)); sh.paste(Image.open(O+'seat.jpg').resize((512,512)),(1024,0)); sh.paste(Image.open(O+'paint.jpg').resize((512,512)),(1536,0)); sh.paste(Image.open(O+'floor.jpg'),(1024,512)); sh.paste(Image.open(O+'floor_n.jpg'),(1536,512)); sh.save('/tmp/sheet_tr.jpg',quality=85)
