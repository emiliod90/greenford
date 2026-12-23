# Greenford -> West Ruislip: true route and distances. Writes out/line.json for the page. World coords of the page: x east, y up, z south.
import json,math,random
import numpy as np, cv2
random.seed(4); RY=9.32
d=json.load(open('/home/claude/review/gf/data/osm.json')); O=(-81.5,-31.5);u=(0.934,0.3573);n=(0.3573,-0.934)
L=lambda p:((p[0]-O[0])*u[0]+(p[1]-O[1])*u[1],-((p[0]-O[0])*n[0]+(p[1]-O[1])*n[1]))
# centre line z(x): straight through each station
ST=[('Greenford',33,1.4,0),('Northolt',-1760,-2.5,0),('South Ruislip',-4001,-106,.055),('Ruislip Gardens',-4872,-148,.065),('West Ruislip',-7006,-407,.125)]
K=[(1100,1.4,0),(133,1.4,0),(-130,1.4,0),(-480,-2,0),(-1650,-2.5,0),(-1870,-2.5,0),(-2900,-2.5,0)]
for _,x,z,m in ST[2:]: K+=[(x+100,z+100*m,m),(x-100,z-100*m,m)]
K.append((-7600,-407-594*.125,.125)); K.sort()
def cz(x):
    for (a,za,ma),(b,zb,mb) in zip(K[:-1],K[1:]):
        if a<=x<=b:
            h=b-a;t=(x-a)/h; return za*(2*t**3-3*t*t+1)+ma*h*(t**3-2*t*t+t)+zb*(-2*t**3+3*t*t)+mb*h*(t**3-t*t)
xs=np.arange(1100,-7600,-1.0); zs=np.array([cz(x) for x in xs]); s=np.concatenate([[0],np.cumsum(np.hypot(np.diff(xs),np.diff(zs)))]); s-=np.interp(-33,-xs,s)
S=np.arange(-1040,s[-1]-5,20.0); path=[[round(float(np.interp(a,s,xs)),3),round(float(np.interp(a,s,zs)),3)] for a in S]
stops=[dict(name=k,s=round(float(np.interp(-x,-xs,s)),2)) for k,x,z,m in ST]; print(stops)
so=lambda x:float(np.interp(-x,-xs,s))
def P(a,off): # point at s=a, off = metres south of the centre line
    x=np.interp(a,s,xs);z=np.interp(a,s,zs);x2=np.interp(a+1,s,xs);z2=np.interp(a+1,s,zs);tx,tz=x2-x,z2-z;l=math.hypot(tx,tz);tx/=l;tz/=l; return x+tz*off,z-tx*off,math.atan2(tz,tx)
SN,SS,SG,SW=[q['s'] for q in stops[1:]]
gap=[[-1040,2.0],[-560,2.0],[-260,7.35],[190,7.35],[560,2.1]]
for a in(SN,SS,SG,SW): gap+=[[a-300,2.1],[a-95,5.65],[a+95,5.65],[a+300,2.1]]
# ground below (-) or above (+) the rails
G=[[-1040,-9.27],[165,-9.27],[790,-6],[850,-6],[1150,-2],[1450,0],[1600,3],[2060,3],[2160,2.5],[2500,-.5],[3300,-1],[3850,-5],[5150,-5],[5700,-1.5],[6300,0],[6750,3],[7600,3]]
FN=[[-1040,25],[163,25],[560,20],[SS-560,20],[SS-300,32],[7700,32]]
main=[dict(off=[[-1040,-21.7],[-97,-21.7],[163,-21.7],[520,-17],[SS-600,-17],[SS-300,-20]],s0=-1040,s1=SS-300,rust=1),dict(off=[[0,-20]],s0=SS-300,s1=7600),dict(off=[[0,-24]],s0=SS-300,s1=7600)]
g=lambda a:float(np.interp(a,[q[0] for q in G],[q[1] for q in G])); fn=lambda a:float(np.interp(a,[q[0] for q in FN],[q[1] for q in FN]))
foot=lambda a,side:(fn(a) if side<0 else 10.5)+abs(g(a)+.55)*1.8
# ---- what stands beside the line
W=1200; R=lambda poly:np.array([[(x+7700)/2,(z+800)/2] for x,z in poly],np.float32).round().astype(np.int32)
Z={k:np.zeros((800,4700),np.uint8) for k in('res','ind','wood','open','bld','road')}
kind=lambda t:'res' if t.get('landuse')=='residential' else 'ind' if t.get('landuse') in('industrial','commercial','retail','construction') else 'wood' if t.get('natural') in('wood','scrub') else 'open' if t.get('leisure') in('park','pitch','playground') or t.get('landuse') in('farmland','allotments','recreation_ground') else None
bld=[];roads=[];trees=[];semis=[];sheds=[];pitch=[]
for w in d['ways']:
    p=[L(q) for q in w['p']];t=w['t']
    if min(q[0] for q in p)>-100: continue
    k=kind(t)
    if k: cv2.fillPoly(Z[k],[R(p)],255)
    if t.get('landuse')=='allotments': pitch.append(p)
    if t.get('highway') in('primary','secondary','tertiary','unclassified','residential'):
        hw=7 if t['highway']in('primary','secondary','tertiary') else 5; cv2.polylines(Z['road'],[R(p)],False,255,8)
        q=[a for a in p if -7600<a[0]<-105 and abs(a[1])<420]
        if len(q)>1 and not t.get('bridge'): roads.append([hw]+[[round(a,1) for a in b] for b in q])
at=lambda k,x,z:0<=int((z+800)/2)<800 and 0<=int((x+7700)/2)<4700 and Z[k][int((z+800)/2),int((x+7700)/2)]>0
for w in d['ways']:
    t=w['t']
    if not t.get('building'): continue
    p=[L(q) for q in w['p']][:-1]; mx=max(q[0] for q in p);a=so(np.clip(p[0][0],-7500,1000)); off=p[0][1]-float(np.interp(a,s,zs))
    if mx>-105 or abs(off)>330 or min(abs(q[1]-float(np.interp(-q[0],-xs,zs))) for q in p)<12: continue
    ty=t['building']; h=float(t.get('height',0) or 0) or (float(t.get('building:levels',0) or 0)*3+1) if t.get('height') or t.get('building:levels') else {'house':6,'apartments':11,'industrial':9,'warehouse':10,'retail':7,'school':7,'church':9}.get(ty,7)
    bld.append([ty[:3] if ty in('industrial','warehouse','retail','house','apartments') else 'oth',round(h,1),[[round(a,1) for a in q] for q in p]]); cv2.fillPoly(Z['bld'],[R(p)],255); cv2.polylines(Z['bld'],[R(p)],True,255,4)
print('real buildings',len(bld),'roads',len(roads))
# far west has no map data here: ordinary suburb, with the depot side open at Ruislip Gardens
def zone(a,off,x,z):
    if x>-3150:
        for k in('wood','ind','open','res'):
            if at(k,x,z): return k
        return 'open'
    if off>0 and 3300<a<3800: return 'open'
    if off>0 and SG-250<a<SG+1300: return 'open'      # airfield side
    if off<0 and SG+150<a<SG+900: return 'ind'        # depot side
    if off<0 and SS-900<a<SS-150: return 'ind'
    if off>0 and SW-900<a<SW-350: return 'wood'
    return 'res'
near=lambda a,r=78:any(abs(a-q)<r for q in(SN,SS,SG,SW))
for side in(-1,1):
    for row in range(7):
        base=foot(0,1)
        a=165.0
        while a<7550:
            off=side*(foot(a,side)+16+ (row//2)*66 + (row%2)*30); step=15.5+random.random()*1.5
            x,z,th=P(a,off)
            if zone(a,off,x,z)=='res' and not(near(a) and row<2) and not any(at(q,x+dx,z+dz) for q in('bld','road') for dx,dz in((0,0),(7,0),(-7,0),(0,5),(0,-5))) and (a%212)>14:
                face=(row%2==0)==(side>0); semis.append([round(x,1),round(z,1),round(-th+(math.pi if (face) else 0),3),round(g(a),2),random.randrange(6)])
                cv2.circle(Z['bld'],tuple(R([(x,z)])[0].tolist()),4,255,-1)
                if random.random()<.45: q=P(a+random.uniform(-7,7),off+(-1 if row%2 else 1)*side*random.uniform(9,13)); trees.append([q[0],q[1],random.uniform(.45,.8),g(a)])
            a+=step
    a=300
    while a<7500:
        off=side*(foot(a,side)+28); x,z,th=P(a,off)
        if zone(a,off,x,z)=='ind' and not near(a,110) and not any(at(q,x+dx,z+dz) for q in('bld','road') for dx in(-26,0,26) for dz in(-14,0,14)):
            w,dp,h=random.uniform(28,50),random.uniform(20,32),random.uniform(6.5,11); sheds.append([round(x,1),round(z,1),round(w,1),round(dp,1),round(h,1),round(-th,3),round(g(a),2),random.randrange(5)]); a+=w+9
        else: a+=20
# lineside trees and scrub, thick where the map shows woodland, thinner elsewhere
a=150
while a<7560:
    for side in(-1,1):
        f=foot(a,side); base=fn(a) if side<0 else 10.5
        for r in(0,1,2,3):
            off=side*(f+2+r*7+random.uniform(0,6)); x,z,th=P(a+random.uniform(-4,4),off); k=zone(a,off,x,z); p={'wood':.95,'open':.34,'ind':.30,'res':.38}[k]*(1 if r<2 else .75 if k=='wood' else .25)
            if random.random()<p and not near(a,72) and not at('bld',x,z) and not at('road',x,z): trees.append([x,z,random.uniform(.5,1.15),g(a)])
        if f-base>3 and random.random()<.55 and not near(a,72): off=side*(base+random.uniform(1.5,f-base)); x,z,_=P(a,off); trees.append([x,z,random.uniform(.28,.5),(abs(off)-base)/1.8*(1 if g(a)>0 else -1)-.55])
    a+=8.5
for _ in range(1500): # scattered further off
    a=random.uniform(160,7550);off=random.choice((-1,1))*random.uniform(70,330);x,z,_=P(a,off)
    if abs(off)>foot(a,off)+20 and not at('bld',x,z) and not at('road',x,z): trees.append([x,z,random.uniform(.6,1.25),g(a)])
trees=[[round(a,1),round(b,1),round(c,2),round(e,2)] for a,b,c,e in trees]
bridges=[dict(s=so(-1662),w=16,over=1,name='Mandeville Road',skew=.12),dict(s=so(-2093),w=9,over=1,name='Eastcote Lane',skew=.1),dict(s=so(-5650),w=9,over=1,skew=-.1),dict(s=so(-790),w=30,over=0,name='Grand Union Canal')]
canal=[[round(a,1) for a in L(q)] for w in d['ways'] if w['t'].get('waterway')=='canal' for q in w['p']]; canal=[q for q in canal if -1100<q[0]<-450 and abs(q[1])<700]
out=dict(rail=RY,s0=-1040,ds=20,path=path,stops=stops,gap=gap,ground=G,flatN=FN,flatS=10.5,main=main,semis=semis,sheds=sheds,trees=trees,bld=bld,roads=roads,bridges=bridges,canal=canal)
json.dump(out,open('/home/claude/gw/new/line/out/line.json','w'),separators=(',',':')); import os
print({k:len(v) for k,v in out.items() if isinstance(v,list)},os.path.getsize('/home/claude/gw/new/line/out/line.json'),canal[:12])
