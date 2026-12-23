import bpy,numpy as np
bpy.ops.wm.open_mainfile(filepath='/home/claude/gw/scene_uv.blend')
for n in('inside','static'):
    me=bpy.data.objects[n].data; u=np.zeros(len(me.loops)*2,'f4'); me.uv_layers['LM'].data.foreach_get('uv',u); s=np.zeros(len(me.polygons),'i4'); t=s.copy(); me.polygons.foreach_get('loop_start',s); me.polygons.foreach_get('loop_total',t); soft=np.array([me.materials[p.material_index].name in('floortile','white') and abs(p.normal.z)>.9 and p.area>1.5 for p in me.polygons]) if n=='inside' else np.zeros(len(me.polygons),bool); np.savez(f'/home/claude/gw/uv_{n}.npz',u=u.reshape(-1,2),s=s,t=t,soft=soft)
