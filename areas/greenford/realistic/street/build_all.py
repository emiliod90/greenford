"""Rebuild every GLB + manifest.json.  /home/claude/v/bin/python build_all.py"""
import subprocess,sys,json,os
D=os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
for f in('hatch','saloon','suv','van','bus','street'): subprocess.run([sys.executable,f+'.py'],check=True)
m={}
for f in('_hatch','_saloon','_suv','_van','_bus','_street'): m.update(json.load(open(f+'.json')))
for k,v in m.items():
    v['bytes']=os.path.getsize(k)
    if 'wheels' in v: v.update(front='-X',nearside='+Z (left when facing forward)'); v['wheels'].update(nodes=['wheel_fl','wheel_fr','wheel_rl','wheel_rr'],spin='node.rotation.z += distance/radius when driving towards -X')
    if k.startswith('car_'): v['paint_material']='PAINT'
json.dump(dict(units='metres',up='+Y',origin='ground, centre',files=m),open('manifest.json','w'),indent=1); print(sum(v['bytes'] for v in m.values())/1e6,'MB')
