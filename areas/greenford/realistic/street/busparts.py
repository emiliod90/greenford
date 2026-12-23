import trimesh,numpy as np
from lib import *
def load():
    s=trimesh.load('/home/claude/gw/new/street/src/london-bus.glb'); out={}
    for n in s.graph.nodes_geometry:
        if 'LOD' in n: continue
        T,g=s.graph[n]; m=s.geometry[g]; V=m.vertices@T[:3,:3].T+T[:3,3]; N=m.vertex_normals@T[:3,:3].T; R=A([[0,0,-1],[-1,0,0],[0,1,0.]]); V=V@R.T; N=N@R.T
        out[m.visual.material.name]=(V[m.faces],N[m.faces],m)
    return out
if __name__=='__main__':
    M=Mesh(); cols={}
    mp=dict(BUS_pintura='RED_PAINT',BUS_vidrio='GLASS',BUS_goma='TYRE',BUS_negro='PLASTIC_BLACK',BUS_llanta='STEEL',BUS_faros='WHITE',BUS_pilotos='LAMP_RED',BUS_ambar='LAMP_AMBER',BUS_blanco='WHITE',BUS_rotulo='YELLOW',BUS_metal='CHROME',BUS_amarillo='YELLOW',BUS_interior='INTERIOR',BUS_suelo='FLOOR',BUS_asiento='BUS_SEAT')
    for k,(V,N,m) in load().items():
        print(k,len(V),m.visual.material.baseColorFactor,V.reshape(-1,3).min(0).round(2),V.reshape(-1,3).max(0).round(2)); 
        if k in mp: M.add(mp[k],V,N)
    write('/home/claude/gw/new/street/_bus0.glb',[('b',M,(0,0,0))])
