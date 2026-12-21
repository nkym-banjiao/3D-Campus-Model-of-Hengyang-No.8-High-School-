"""Broad phase for the saved mesh walkability checks.
Rays stay in world metres. The narrow phase uses evaluated Blender meshes.
"""
from mathutils import Vector as V
from math import floor
from collections import defaultdict
def index8(deps,sc):
 table=defaultdict(list);global_meshes=[]
 for inst in deps.object_instances:
  obj=inst.object
  if obj.type!='MESH' or not inst.show_self or not obj.original.visible_get():continue
  mt=inst.matrix_world.copy()
  bb=[mt@V(c) for c in obj.bound_box]
  x,y,z=[min(p[i]for p in bb)-.0002 for i in range(3)]
  X,Y,Z=[max(p[i]for p in bb)+.0002 for i in range(3)]
  if x>152 or X< -146 or Z< -2.6 or z>31:continue
  inv=mt.inverted_safe()
  record=(x,y,z,X,Y,Z,obj,mt,inv,inv.to_3x3())
  if (X-x)*(Y-y)>72000:
   global_meshes.append(record); continue
  for j in range(floor(x/6),floor(X/6)+1):
   for k in range(floor(y/6),floor(Y/6)+1):table[j,k].append(record)
 print('INDEX',len(table),len(global_meshes),flush=True)
 def ray(a,d,l):
  if l>12:return sc.ray_cast(deps,a,d,distance=l)
  b=a+d*l
  x,X=sorted([a.x,b.x]);y,Y=sorted([a.y,b.y]);z,Z=sorted([a.z,b.z])
  i0=floor(x/6);i1=floor(X/6);j0=floor(y/6);j1=floor(Y/6)
  pool=global_meshes+table[i0,j0]
  if i0!=i1 or j0!=j1:
   used={r[6].name for r in pool}
   for i in range(i0,i1+1):
    for j in range(j0,j1+1):
     for r in table[i,j]:
      if r[6].name not in used:pool.append(r);used.add(r[6].name)
  best=None
  for u,v,w,U,W,T,o,mt,inv,im in pool:
   if x>U or X<u or y>W or Y<v or z>T or Z<w:continue
   dd=im@d
   ok,g,n,idx=o.ray_cast(inv@a,dd,distance=l*dd.length)
   if ok:
    p=mt@g;length=(p-a).length
    if length<=l+.00002:
     best=(True,p,n,idx,o,mt);l=length
  return best if best else (False,V(),None,-1,None,None)
 return ray

