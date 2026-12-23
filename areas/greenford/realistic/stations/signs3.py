# Draws signs3.jpg (own artwork: generic signs, invented posters, platform edge tiles) and signs3.json (uv rects u0,v0,u1,v1 with v up)
import json, numpy as np
from PIL import Image,ImageDraw,ImageFont
G='/usr/share/fonts/truetype/adf/GilliusADF-Bold.otf'; GR='/usr/share/fonts/truetype/adf/GilliusADF-Regular.otf'; LB='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
W,H=2048,1720; im=Image.new('RGB',(W,H),(170,170,168)); reg={}; RC=[]
navy=(28,38,120); red=(214,38,30); wh=(243,243,240); yel=(250,206,40); blk=(18,18,20)
Q=[]
def place(*a): Q.append(a)
def _place(n,w,h,f,bg=wh):
    x,y=min(((x,y) for x in sorted({6,*[r[2]+12 for r in RC]}) for y in sorted({6,*[r[3]+12 for r in RC]}) if x+w+6<=W and y+h+6<=H and all(x>=r[2]+12 or x+w+12<=r[0] or y>=r[3]+12 or y+h+12<=r[1] for r in RC)),key=lambda p:(p[1],p[0])); RC.append((x,y,x+w,y+h))
    t=Image.new('RGB',(w,h),bg); f(t,ImageDraw.Draw(t))
    im.paste(t.resize((w+8,h+8)),(x-4,y-4)); im.paste(t,(x,y)); reg[n]=[(x+1)/W,1-(y+h-1)/H,(x+w-1)/W,1-(y+1)/H]
def txt(q,s,box,fill=navy,font=G,al='c'):
    z=int((box[3]-box[1])*1.4)
    while 1:
        f=ImageFont.truetype(font,z); b=q.textbbox((0,0),s,font=f)
        if b[2]-b[0]<=box[2]-box[0] and b[3]-b[1]<=box[3]-box[1]: break
        z-=1
    x=(box[0]+box[2]-(b[2]-b[0]))/2 if al=='c' else box[2]-(b[2]-b[0]) if al=='r' else box[0]; q.text((x-b[0],(box[1]+box[3]-(b[3]-b[1]))/2-b[1]),s,font=f,fill=fill)
def arrow(q,cx,cy,s,ang,fill=navy):
    c,d=np.cos(ang),np.sin(ang); R=lambda x,y:(cx+x*c-y*d,cy+x*d+y*c); q.line([R(-s,0),R(s*.8,0)],fill=fill,width=max(2,int(s*.32))); q.line([R(0,-s*.8),R(s*.9,0),R(0,s*.8)],fill=fill,width=max(2,int(s*.32)),joint='curve')
# platform edge, 1.6 m along (x) by 1.2 m deep (y; top of the picture is the track side)
def edge(t,q):
    r=np.random.default_rng(3); w,h=t.size; a=np.zeros((h,w,3),'f4'); m=h/1.2; Y=(np.arange(h)+.5)/m; X=(np.arange(w)+.5)/w*1.6
    a[:]=(150,143,131)
    rib=.5+.5*np.cos(Y*2*np.pi/.032); a*=(.80+.2*np.clip(rib*1.6-.2,0,1))[:,None,None]
    for x0 in(0,.8): a[:,np.abs(X-x0)<.006]*=.55
    bl=Y>.80; a[bl]=(186,158,112)
    dx=(X%.0667-.0333)[None]; dy=((Y-.8)%.0667-.0333)[:,None]; d=np.hypot(dx,dy); s=np.clip((dx+dy)/.018,-1,1); dome=(d<.0135)
    a[bl]*=(1+np.where(dome,.17*-s,0)-np.where((d>=.0135)&(d<.019)&(dx+dy>0),.16,0))[bl][:,:,None]
    for x0 in(0,.4,.8,1.2): a[np.ix_(bl,np.abs(X-x0)<.005)]*=.6
    for j in range(4): a[np.ix_(bl,(X>=j*.4)&(X<j*.4+.4))]*=.94+.04*j
    a[(Y>.795)&(Y<.806)]*=.5
    for y0,y1 in((.44,.485),(.50,.545)): a[(Y>y0)&(Y<y1)]=a[(Y>y0)&(Y<y1)]*.25+np.array((226,176,42))*.75
    e=Y<.13; a[e]=(226,224,216); a[(Y>.128)&(Y<.136)]*=.6
    n=r.normal(0,1,(h//8,w//8)); n=np.asarray(Image.fromarray(n.astype('f4')).resize((w,h),3)); a*=(1+.045*n+r.normal(0,.025,(h,w)))[:,:,None]
    t.paste(Image.fromarray(np.clip(a,0,255).astype('u1')))
place('edge',800,600,edge)
def name(s):
    def f(t,q):
        w,h=t.size; q.rectangle([0,0,w-1,h-1],outline=(196,198,200),width=3); q.rectangle([0,430,w,560],fill=navy); txt(q,s,(26,466,w-26,524),(255,255,255)); q.line([0,120,w,120],fill=(214,215,215),width=2)
        txt(q,'Central line',(26,46,200,74),al='l'); q.rectangle([26,86,130,94],fill=red)
    return f
for k,s in dict(N='NORTHOLT',S='SOUTH RUISLIP',R='RUISLIP GARDENS',W='WEST RUISLIP').items(): place('name'+k,440,760,name(s)) if k=='N' else None
def bar(s): return lambda t,q:(q.rectangle([0,54,t.size[0],146],fill=navy),txt(q,s,(24,78,t.size[0]-24,122),(255,255,255)))
def totem(t,q):
    w,h=t.size; q.rectangle([0,0,w,22],fill=red); q.line([w//2,22,w//2,h],fill=(190,192,196),width=3)
    arrow(q,34,86,18,np.pi); txt(q,'Central line',(66,42,200,62),font=GR,al='l'); txt(q,'Westbound',(66,72,260,98),al='l'); txt(q,'platform 1',(66,106,240,132),al='l')
    arrow(q,w-34,86,18,0); txt(q,'Central line',(w-200,42,w-66,62),font=GR,al='r'); txt(q,'Eastbound',(w-260,72,w-66,98),al='r'); txt(q,'platform 2',(w-240,106,w-66,132),al='r'); q.line([0,150,w,150],fill=(200,202,205),width=2)
    ft=ImageFont.truetype(G,17); L=['South Ruislip','Ruislip Gardens','West Ruislip']; R_=['Greenford','Perivale','Hanger Lane','North Acton','East Acton','White City',"Shepherd's Bush",'Holland Park','Notting Hill Gate','Queensway','Lancaster Gate','Marble Arch','Bond Street','Oxford Circus','Tottenham Court Road','Holborn','Chancery Lane',"St Paul's",'Bank','Liverpool Street','Bethnal Green','Mile End','Stratford','Leyton','Leytonstone']
    for S,x,y0 in((L,150,196),(R_,w//2+120,196)):
        q.rectangle([x+16,y0-20,x+140,y0],fill=navy); q.text((x+22,y0-20),'Northolt',font=ft,fill=(255,255,255)); y=y0+24; q.line([x,y0-10,x,y0+24+(len(S)-1)*21],fill=red,width=6)
        for s in S: q.line([x,y,x+10,y],fill=red,width=4); q.text((x+18,y-10),s,font=ft,fill=navy); y+=21
place('totem',680,760,totem)
def hs(a,b,ar,pl=None):
    def f(t,q): w,h=t.size; q.rectangle([0,0,w,16],fill=red); arrow(q,(40 if ar else w-40),h/2+8,20,np.pi if ar else 0) if ar is not None else 0; x=(80 if ar else 20); txt(q,a,(x,26,x+130,46),font=GR,al='l'); txt(q,b,(x,54,x+(w-110),88),al='l')
    return f
place('hangW',420,100,hs('Central line','Westbound platform 1',True)); place('hangE',420,100,hs('Central line','Eastbound platform 2',False))
place('hangW2',420,100,hs('Central line','Westbound platform 1',False)); place('hangE2',420,100,hs('Central line','Eastbound platform 2',True))
def wo(s): return lambda t,q:(q.rectangle([8,8,t.size[0]-9,t.size[1]-9],fill=blk),txt(q,'Way out',((90 if s else 26),26,(t.size[0]-26 if s else t.size[0]-90),t.size[1]-22),yel),arrow(q,(50 if s else t.size[0]-50),t.size[1]/2+2,20,np.pi if s else 0,yel))
place('wayL',330,90,wo(True)); place('wayR',330,90,wo(False))
for k,s in dict(bN='NORTHOLT',bS='SOUTH RUISLIP',bR='RUISLIP GARDENS',bW='WEST RUISLIP').items(): place(k,440,200,bar(s))
def led(rows):
    def f(t,q):
        q.rectangle([0,0,*t.size],fill=(9,9,10)); [q.line([0,y,t.size[0],y],fill=(15,14,13)) for y in range(0,t.size[1],3)]
        for i,(a,b) in enumerate(rows): q.text((24,14+i*42),a,font=ImageFont.truetype(LB,31),fill=(255,146,24)); q.text((606,14+i*42),b,font=ImageFont.truetype(LB,31),fill=(255,146,24),anchor='ra')
    return f
place('ledW',630,150,led([('1 West Ruislip','3 mins'),('2 West Ruislip','12 mins'),('3 West Ruislip','21 mins')])); place('ledE',630,150,led([('1 Epping','2 mins'),('2 Hainault','9 mins'),('3 Epping','17 mins')]))
place('ledT',630,150,led([('1 Epping','4 mins'),('2 Epping','13 mins'),('3 Hainault','22 mins')]))
def closed(t,q): w,h=t.size; q.rectangle([0,0,w,h],fill=(206,30,28)); txt(q,'Way out closed',(24,24,w-24,74),(255,255,255)); txt(q,'Please continue by train',(40,92,w-40,118),(255,255,255),GR)
place('closed',420,140,closed)
def danger(t,q):
    w,h=t.size; q.rounded_rectangle([0,0,w-1,h-1],12,fill=(120,124,128)); y=8
    for c,fc,a,b in((yel,blk,'Danger','Live rails'),((206,30,28),(255,255,255),'Stop','Passengers must not pass'),((30,80,170),(255,255,255),'Staff only','Safety rules apply'),(yel,blk,'Danger','Moving trains')):
        q.rectangle([8,y,w-9,y+88],fill=c); txt(q,a,(66,y+14,w-20,y+42),fc,al='l'); txt(q,b,(66,y+54,w-20,y+72),fc,GR,'l')
        q.polygon([(36,y+20),(14,y+62),(58,y+62)],fill=blk if c==yel else c) if c==yel else q.ellipse([16,y+22,56,y+62],fill=(255,255,255)); y+=92
place('danger',210,380,danger)
place('northolt',900,90,lambda t,q:(txt(q,'NORTHOLT  STATION',(180,24,720,66),(255,255,255))),navy)
def helpp(t,q): w,h=t.size; q.rectangle([0,0,w,64],fill=(20,120,84)); q.rectangle([w//2,0,w,64],fill=navy); txt(q,'SOS',(12,18,w//2-12,46),(255,255,255)); txt(q,'i',(w//2+10,12,w-10,52),(255,255,255)); txt(q,'Help point',(16,84,w-16,108)); q.ellipse([w//2-44,130,w//2+44,218],fill=(225,227,230),outline=(150,152,156),width=4); q.ellipse([w//2-14,146,w//2+14,174],fill=(20,150,90)); q.ellipse([w//2-14,182,w//2+14,210],fill=(40,70,190))
place('help',150,300,helpp)
def poster(k,a,b,c1,c2):
    def f(t,q):
        W_,H_=t.size
        for y in range(H_): m=y/H_; q.line([0,y,W_,y],fill=tuple(int(p*(1-m)+r*m) for p,r in zip(c1,c2)))
        if k==0: [q.ellipse([W_/2-r,H_*.5-r,W_/2+r,H_*.5+r],outline=(255,236,190),width=7) for r in(20,46,74)]
        if k==1: [q.polygon([(i*52-30,H_*.72),(i*52+30,H_*.34+(i*41)%60),(i*52+90,H_*.72)],fill=(26+i*14,74+i*12,84)) for i in range(5)]; q.ellipse([W_*.62,60,W_*.62+44,104],fill=(255,232,140))
        if k==2: [q.rectangle([24+i*34,H_*.7-h,46+i*34,H_*.7],fill=(255,255,255)) for i,h in enumerate((40,80,60,120,95,150))]
        txt(q,a,(16,18,W_-16,54),(255,255,255)); txt(q,b,(20,H_-54,W_-20,H_-26),(255,255,255),GR)
    return f
place('ad0',240,340,poster(0,'Vinyl night','Every Friday, Church Hall',(150,40,90),(60,16,70))); place('ad1',240,340,poster(1,'Walk the canal','Seven miles of green',(240,160,96),(70,100,150))); place('ad2',240,340,poster(2,'Learn a trade','Evening classes, enrol now',(24,124,116),(14,58,86)))
def times(t,q):
    w,h=t.size; q.rectangle([0,0,w,40],fill=navy); txt(q,'First and last trains',(12,10,w-12,30),(255,255,255),al='l')
    for i in range(19):
        for j in range(5): q.rectangle([12+j*44,56+i*14,40+j*44,61+i*14],fill=(120,122,132))
place('times',240,340,times)
[_place(*a) for a in sorted(Q,key=lambda a:-a[2])]
im.save('signs3.jpg',quality=84); json.dump(reg,open('signs3.json','w')); import os; print(max(r[3] for r in RC),os.path.getsize('signs3.jpg'))
