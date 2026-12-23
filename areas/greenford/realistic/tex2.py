src=open('tex.py').read().split("brick('redbrick'")[0]; exec(src)
import json,glob
_n=noise
brick('creamtile',[(.88,.85,.75),(.87,.84,.735),(.895,.865,.77)],(.60,.57,.50),cols=8,rows=8,joint=4,offs=0,seed=81,var=.012,rough=.16,depth=.7,tone=.008,soot=.02)
from PIL import Image,ImageDraw,ImageFont
brick('floortile',[(.66,.66,.62),(.64,.64,.60),(.68,.68,.635)],(.30,.29,.27),cols=4,rows=4,joint=9,offs=0,seed=181,var=.02,rough=.30,depth=.6,tone=.015,soot=.05)
# ballast: overlapping stones
r=default_rng(5); H=np.zeros((N,N),'f4'); C=np.zeros((N,N,3),'f4')+.2
for i in range(9000):
    x,y=r.integers(0,N,2); a=r.uniform(9,19); pts=(np.stack([np.cos(t:=np.sort(r.uniform(0,6.283,7))),np.sin(t)],1)*a*r.uniform(.75,1.1,(7,1)));c=np.array([.50,.46,.42])*r.uniform(.55,1.25)*np.array([1+r.uniform(-.04,.10),1,1-r.uniform(0,.08)]); h=r.uniform(.3,1)+i/9000
    for ox in(-N,0,N):
        for oy in(-N,0,N):
            if -20<x+ox<N+20 and -20<y+oy<N+20: P=(pts+[x+ox,y+oy]).astype(np.int32); cv2.fillPoly(C,[P],c.tolist(),cv2.LINE_AA); cv2.fillPoly(H,[P],float(h*3))
C*=(1+.12*noise(beta=.4,seed=6))[:,:,None]; save('ballast',C*.95,cv2.GaussianBlur(H,(0,0),1.2),.92+0*H,s=1.1)
w=np.sin(X/N*2*np.pi*12); g=1+.05*noise(beta=1.4,seed=8); save('corrug',np.dstack([(.62+.13*w)*g,(.585+.12*w)*g,(.52+.11*w)*g]),w*9,.6+0*w,s=.35)
# gutter dirt strip (alpha across) and litter
g=np.linspace(0,1,64)[None,:]**1.7; n1=cv2.resize(noise(512,1.2,9).astype('f4'),(64,1024)); a=np.clip(g*(.62+.28*n1),0,.85); im=np.zeros((1024,64,4),'f4'); im[:,:,:3]=np.array([.07,.085,.10]); im[:,:,3]=a; cv2.imwrite('tex/gutter.png',(im*255).astype('u1'))
# signs atlas 2
G='/usr/share/fonts/truetype/adf/GilliusADF-Bold.otf'; LB='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
S2=2048; im=Image.new('RGB',(S2,1536),(200,200,200)); reg={}; cur=[4,4,0]; navy=(28,38,120)
def place(n,w,h,f):
    if cur[0]+w+8>S2: cur[0]=4; cur[1]+=cur[2]+8; cur[2]=0
    x,y=cur[0],cur[1]; t=Image.new('RGB',(w,h),(244,244,242)); f(t,ImageDraw.Draw(t)); im.paste(t,(x,y)); cur[0]+=w+8; cur[2]=max(cur[2],h); reg[n]=[(x+1)/S2,1-(y+h-1)/1536,(x+w-1)/S2,1-(y+1)/1536]
def txt(q,s,box,fill=navy,font=G,al='c'):
    z=int((box[3]-box[1])*1.3)
    while 1:
        f=ImageFont.truetype(font,z); b=q.textbbox((0,0),s,font=f)
        if b[2]-b[0]<=box[2]-box[0] and b[3]-b[1]<=box[3]-box[1]: break
        z-=1
    x=(box[0]+box[2]-(b[2]-b[0]))/2 if al=='c' else box[0]; q.text((x-b[0],(box[1]+box[3]-(b[3]-b[1]))/2-b[1]),s,font=f,fill=fill)
def arrow(q,cx,cy,s,ang,fill=navy):
    c,d=np.cos(ang),np.sin(ang); R=lambda x,y:(cx+x*c-y*d,cy+x*d+y*c); q.line([R(-s,0),R(s*.8,0)],fill=fill,width=int(s*.32)); q.line([R(0,-s*.8),R(s*.9,0),R(0,s*.8)],fill=fill,width=int(s*.32),joint='curve')
def name(t,q): q.rectangle([0,70,700,170],fill=navy); txt(q,'GREENFORD',(60,92,640,148),(255,255,255))
place('name',700,240,name)
def dirn(s,a=None,bg=(244,244,242),fg=navy,band=None):
    def f(t,q):
        W,H=t.size; q.rectangle([0,0,W,H],fill=bg)
        if band: q.rectangle([0,0,W,14],fill=band)
        x=20
        if a is not None: arrow(q,56,H/2+4,26,a,fg); x=108
        txt(q,s,(x,26,W-20,H-20),fg,al='l' if a is not None else 'c')
    return f
place('tickets',420,100,dirn('Tickets')); place('trains',760,100,dirn('Central line   Platforms 1 to 3',-np.pi/2,band=(220,36,31)))
place('wayout',420,100,dirn('Way out',np.pi,bg=(248,206,40),fg=(20,20,20)))
place('p1',560,100,dirn('Westbound   Platform 1',np.pi/2,band=(220,36,31))); place('p3',560,100,dirn('Eastbound   Platform 3',-np.pi/2,band=(220,36,31))); place('p2',760,100,dirn('Platform 2   West Ealing trains',0,band=(90,60,140)))
place('stand',300,90,lambda t,q:(q.rectangle([0,0,300,90],fill=navy),txt(q,'Stand on the right',(16,26,284,64),(255,255,255))))
def led(rows):
    def f(t,q):
        q.rectangle([0,0,*t.size],fill=(8,8,8))
        for i,(a,b) in enumerate(rows): txt(q,a,(20,16+i*46,430,52+i*46),(255,150,20),LB,'l'); txt(q,b,(470,16+i*46,590,52+i*46),(255,150,20),LB)
    return f
place('ledE',610,160,led([('1 Epping','2 mins'),('2 Hainault via Newbury Pk','7 mins'),('3 Epping','12 mins')])); place('ledW',610,160,led([('1 West Ruislip','4 mins'),('2 West Ruislip','14 mins'),('3 West Ruislip','24 mins')]))
def ticketm(t,q): 
    q.rectangle([0,0,300,420],fill=(40,44,52)); q.rectangle([20,16,280,60],fill=navy); txt(q,'Tickets',(60,24,240,52),(255,255,255)); q.rectangle([40,80,260,240],fill=(225,232,240)); q.rectangle([40,80,260,108],fill=(30,60,150))
    for i in range(6): q.rectangle([52+(i%2)*104,120+(i//2)*38,146+(i%2)*104,150+(i//2)*38],fill=(70,120,190))
    q.rectangle([56,262,130,300],fill=(235,200,50)); q.rectangle([170,262,244,276],fill=(10,10,10)); q.rectangle([170,290,244,302],fill=(10,10,10)); q.rectangle([90,330,210,390],fill=(14,14,16))
place('ticketm',300,420,ticketm)
def lmap(t,q):
    W,H=t.size; q.rectangle([0,0,W,H],fill=(248,248,248)); q.rectangle([0,0,W,46],fill=navy); txt(q,'Central line',(20,10,240,38),(255,255,255),al='l'); st=['West Ruislip','Ruislip Gardens','South Ruislip','Northolt','Greenford','Perivale','Hanger Lane','North Acton','East Acton','White City']
    q.line([40,150,W-40,150],fill=(220,36,31),width=12)
    for i,s in enumerate(st):
        x=60+i*(W-120)/9; q.rectangle([x-4,132,x+4,150],fill=(220,36,31)); f=ImageFont.truetype(G,24 if s!='Greenford' else 30); l=Image.new('L',(230,40)); ImageDraw.Draw(l).text((2,4),s,font=f,fill=255); l=l.rotate(52,expand=1); t.paste(navy if s!='Greenford' else (200,20,20),(int(x-8),int(178 if 0 else 160)),l) if 0 else None
        q.text((x-26,172 if i%2 else 100),dict([('West Ruislip','W Ruislip'),('Ruislip Gardens','Ruislip Gdns'),('South Ruislip','S Ruislip'),('Hanger Lane','Hanger Ln'),('North Acton','N Acton'),('East Acton','E Acton')]).get(s,s),font=ImageFont.truetype(G,20),fill=navy)
place('linemap',900,230,lmap)
def tt(t,q):
    q.rectangle([0,0,*t.size],fill=(250,250,250)); q.rectangle([0,0,t.size[0],50],fill=navy); txt(q,'Train times',(14,12,220,40),(255,255,255),al='l')
    for i in range(24):
        for j in range(6): q.rectangle([16+j*44,66+i*14,46+j*44,72+i*14],fill=(110,110,120))
place('times',290,420,tt)
rr=np.random.default_rng(8)
def ad(k,head,sub,c1,c2):
    def f(t,q):
        W,H=t.size
        for y in range(H): m=y/H; q.line([0,y,W,y],fill=tuple(int(a*(1-m)+b*m) for a,b in zip(c1,c2)))
        if k==0: q.ellipse([60,120,240,300],fill=(255,240,200)); q.ellipse([84,144,216,276],fill=(110,60,30)); q.ellipse([240,180,276,240],outline=(255,240,200),width=12)
        if k==1: [q.polygon([(20+i*46,330),(60+i*46,150+(i*37)%90),(100+i*46,330)],fill=(30+i*20,70+i*14,90)) for i in range(5)]; q.ellipse([200,70,250,120],fill=(255,230,120))
        if k==2: [q.rectangle([30+i*42,330-h,62+i*42,330],fill=(255,255,255)) for i,h in enumerate((60,110,90,160,130,190))]
        if k==3: q.rounded_rectangle([95,110,205,320],16,fill=(20,20,26)); q.rectangle([105,128,195,300],fill=(120,220,220)); q.ellipse([130,180,170,220],fill=(255,255,255))
        txt(q,head,(20,28,W-20,84),(255,255,255)); txt(q,sub,(24,H-66,W-24,H-34),(255,255,255))
    return f
for k,a in enumerate([('Proper coffee','Lane Cafe, by the station',(150,90,50),(70,36,22)),('Get out of town','Weekend walks',(240,150,90),(60,90,150)),('Learn something new','Evening classes, enrol now',(30,130,120),(16,60,90)),('Greenford, live','Music every Friday',(170,40,110),(60,20,90))]): place(f'ad{k}',300,440,ad(k,*a))
place('kiosk',620,90,dirn('WATCH & KEY REPAIRS',bg=(24,24,28),fg=(235,235,235)))
im.save('tex/signs2.jpg',quality=92); json.dump(reg,open('reg2.json','w'))
