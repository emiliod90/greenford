# copies the parts made by the helpers into the page folder
import json,gzip,base64,os,shutil,glob
N='new/';S='site3/'
def pk(a,b):
    if not os.path.exists(a): print('missing',a); return
    t=base64.b64encode(gzip.compress(open(a,'rb').read(),9)).decode(); json.dump({'glb':[t[i:i+60000] for i in range(0,len(t),60000)]},open(S+b,'w'),separators=(',',':')); print(b,round(os.path.getsize(S+b)/1e6,2))
pk(N+'train/train.glb','train.json'); shutil.copy(N+'train/meta.json',S+'train_meta.json')
for k in('northolt','southruislip','ruislipgardens','westruislip'): pk(N+f'line/stations/{k}.glb',k+'.json')
shutil.copy(N+'line/stations/signs3.jpg',S); shutil.copy(N+'line/stations/stations.json',S)
for i in range(1,9): pk(N+f'people/person_{i}.glb',f'person_{i}.json')
shutil.copy(N+'people/manifest.json',S+'people.json'); shutil.copy(N+'line/out/line.json',S)
import re
for f in sorted(glob.glob(N+'street/[a-z]*.glb')): pk(f,os.path.basename(f).replace('.glb','.json'))
for f in glob.glob(N+'surfaces/*_[cnr].jpg')+glob.glob(N+'surfaces/leaf.png'): shutil.copy(f,S)
