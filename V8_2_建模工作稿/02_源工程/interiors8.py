import bpy
from mathutils import Vector as W
sc=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
GY=-.772
assert sc.frame_current==2882 and sc.frame_end==2889
def cast(a,b):
 v=W(b)-W(a);hit,loc,_,_,ob,_=sc.ray_cast(deps,W(a),v.normalized(),distance=v.length)
 return ob.name if hit else ''
for x in (11.1,11.6,12.09):
 for z in (.554,1.74,2.24):assert not cast((x,135.267,z),(x,148.267,z))
 for z in (5.62,9.31,13.01):assert '励志楼' in cast((x,149.4,z),(x,147.82,z))
pts=[(-22.502,28.639),(-17.60,27.94),(-12.85,28.29),(-8.45,29.71),(-1.06,31.50),(6.94,33.60)]
gaps=[]
for a,b in zip(pts,pts[1:]):
 d=W((*b,.31))-W((*a,.31));v=W((-d.y,d.x,0)).normalized()*.363
 for i in range(121):
  p=W((*a,.31))+d*(i/120)
  if not cast(p-v,p+v):
   # At the centre of the existing 0.88 m square gate footing both ray ends
   # lie inside solid stone. Only accept a two-way crossing of the same pier.
   u=v*1.91;left=cast(p-u,p+u);right=cast(p+u,p-u)
   print('deep',i,left,right,tuple(p+u),flush=True)
   if not (i<3 and a==pts[0] and left.startswith('二号门 · 石柱') and right==left):gaps.append((a,i))
print('WALL 605',gaps[:5],'END',cast((6.94,34.39,1.65),(6.94,33.927,1.65)),cast((6.94,33.21,1.65),(6.94,33.925,1.65)))
# Final check after interior samples
# Both copies of the floor lines (normal and net-enabled) use the same visible mesh.
line=next(o for o in sc.objects if o.name.startswith('艺体馆 · 排球场 · 永久'))
net=next(c for c in bpy.data.collections if c.name.startswith('35  体育馆'))
assert net.hide_render and net.hide_viewport and not line.hide_render
# Measure the geometry, including the net while it is hidden.
surface=next(o for o in sc.objects if o.name.startswith('艺体馆 · 中央排球场'))
corners=[surface.matrix_world@v.co for pg in surface.data.polygons if '橘红运动地胶' in surface.data.materials[pg.material_index].name for v in [surface.data.vertices[i] for i in pg.vertices]]
assert abs(max(p.x for p in corners)-min(p.x for p in corners)-9)<.004
assert abs(max(p.y for p in corners)-min(p.y for p in corners)-18)<.004
g=next(iter(net.objects))
assert g.dimensions.x>10 and g.dimensions.y<.3
tt=next(o for o in sc.objects if o.name.startswith('艺体馆 · 三层 · 纵向'))
assert 13.4<tt.dimensions.y<14.6 and tt.dimensions.x<10.5
bn=next(o for o in sc.objects if o.name.startswith('艺体馆 · 三层 · 进门左手'))
bb=[bn.matrix_world@W(v) for v in bn.bound_box]
assert max(v.x+68 for v in bb)<16.937 and min(v.y-244 for v in bb)>8.78 and max(v.y-244 for v in bb)<8.98
assert bn.dimensions.x>5.8 and bn.dimensions.y<.14
for x in [10.014,19.596]:
 for y in [10.187,13.657,17.133,20.602]:
  hit,co,_,idx,obj,_=sc.ray_cast(deps,W((14.833-68,y+244,10.359+GY)),W((1 if x>13 else -1,0,0)),distance=5.26)
  assert hit and abs(co.x+68-x)<.215 and obj==tt and '玻璃' in tt.data.materials[tt.data.polygons[idx].material_index].name,(co,obj,idx)
print('TT double glazing 8, banner on inside of short entry wall',tuple(round(u,2) for u in tt.dimensions))
# Two aligned doors, sheltered cross corridor and open-to-sky east balcony, including the return flights.
def raylocal(a,b):return cast((a[0]-68,a[1]+244,a[2]+GY),(b[0]-68,b[1]+244,b[2]+GY))
for x in [-1.342,1.342]:
 for h in [4.75,5.86,6.242]:
  assert not raylocal((x,-17.864,h),(x,-12.646,h))
for x in [-17,-5,0,4,9,15,17.744]:assert raylocal((x,-15.417,6.143),(x,-15.417,8.036))
for y in [-11.6,-8.948,-6.19,-1.398,1.734,4.671,7.15]:
 assert not raylocal((20.87,y,9.356),(20.87,y,22))
 assert '露天走廊' in raylocal((20.945,y,9.489),(22.45,y,9.489))
 assert not raylocal((20.945,y,10.069),(22.45,y,10.069))
for x,y in [(22.496,15.766),(22.102,17.234),(20.672,16.161),(20.672,13.836),(20.672,10.161)]:
 assert not raylocal((x,y,9.581),(x,y,22))
print('GALLERY aligned openings 2, overhead indoor 7, open sky and parapet 7, upper flight open 5')
for x,y in [(-6.97,y) for y in [-13.46,-7.46,-4.46,-1.46,4.54]]+[(-11.47,-5.521),(-2.47,-5.521)]:
 assert cast((x-68,y+244,4.54+GY),(x-68,y+244,4.28+GY))==line.name
for x,y in [(-4,-4),(-7,4.667),(-7,-11),(-7,-9.677),(-2.112,-4.46),(-13.38,-4.36),(-12.436,-9.231)]:
 hit,co,_,_,obj,_=sc.ray_cast(deps,W((x-68,y+244,4.49+GY)),W((0,0,-1)),distance=.3)
 assert hit and abs(co.z-GY-4.2845)<.0011,(x,y,co,obj)
assert abs(max((line.matrix_world@v.co).z for v in line.data.vertices)-GY-4.2845)<.0011
print('VOLLEYBALL 7 painted lines on floor, net off, flush surfaces, paint under 1 mm')

for fr in range(2834,2890):
 sc.frame_set(fr)
 assert sc.camera.name.startswith(str(fr)),(fr,sc.camera.name)
print('Camera cuts 56, objects',len(sc.objects),'packed',sum(1 for im in bpy.data.images if im.source=='FILE' and im.packed_file))
assert not gaps
