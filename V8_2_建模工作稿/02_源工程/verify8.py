import sys,json,bpy,os
from pathlib import Path
from mathutils import Vector as V
from collections import Counter
D=Path(__file__).resolve().parent;Q=D.parent/'03_校对'
sys.path.insert(0,str(D))
from path8 import *
sc=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
strict='full' in sys.argv or 'recheck' in sys.argv
paths=routes8()
Z=V((0,0,1));hits={};cnt=0;tests=0
from spatial8 import index8
accel=index8(deps,sc) if 'direct' not in sys.argv else None

def err(name,kind,o,p,extra):
 k=name+' '+kind+' '+(o.name if o else '-')
 d=hits.setdefault(k,[0,[]]);d[0]+=1
 if len(d[1])<2:d[1].append([*[round(a,3) for a in p],extra])
def ray(a,d,l):
 global cnt
 cnt+=1
 if accel and cnt%503!=1:return accel(a,d,l)
 return sc.ray_cast(deps,a,d,distance=l)
def floor(p):
 ok,g,_,_,o,_=ray(p+.32*Z,-Z,.69)
 return (g.z if ok else None),o
def stairs(name,pts):
 ss=[]
 for p in pts:
  g,o=floor(V(p));ss.append(round(g,3) if g!=None else '-')
 print(name,ss,flush=True)
 if strict and '五级' in name:assert all(abs(abs(b-a)-.15)<.015 for a,b in zip(ss,ss[1:])),ss
stairs('电话五级',[at(7.7,v,.004+i*.15)for i,v in enumerate([.78,1.07,1.45,1.83,2.23,2.58])])
for y in [244-14.487*6/7,244+14.487*6/7]:stairs('场侧五级',[ (x,y,-i*.15)for i,x in enumerate([-34.68,-35.03,-35.434,-35.83,-36.24,-36.71])])
stairs('睿学五级',[(-44.81,y,-i*.15) for i,y in enumerate([222.45,222.94,223.37,223.78,224.17,224.58])])
stairs('桥下',[S(-8.8,v,.013)for v in range(-98,-83)])
stairs('二号门',[(-33.6,y,grade(-33.6,y))for y in range(23,85,5)])
stairs('男一',[(x,81.08,grade(x,81.08)) for x in range(5,-34,-3)])
stairs('十字路口',[(-104.5,y,grade(-104.5,y))for y in range(129,223,7)])
if 'recheck' in sys.argv:
 paths={'03 电话墙至明德楼':paths['03 电话墙至明德楼'],'第一多媒体外廊':paths['第一多媒体外廊'],'10 跑饭':[run8(i/12) for i in [*range(147,190)]], '电话墙跑饭':[run8(i/12) for i in range(480,550)]}
for name,pts in paths.items():
 if not strict and 'outdoor' in sys.argv and name[:1]!='0' and not name[0].isdigit(): continue
 worst=0;last={};worstwhere=None
 for a,b in zip(pts,pts[1:]):
  d=V(b)-V(a)
  if d.length<.0001:continue
  lat=V((-d.y,d.x,0)).normalized()
  for dx in ([0,-.198,.198] if strict or name[:1]=='0' else [0]):
   for h in ([.34,.91,1.6,1.8] if strict else [.36,1.78]):
    ok,g,_,_,o,_=ray(V(a)+lat*dx+h*Z,d.normalized(),d.length)
    if ok:err(name,'碰撞',o,g,h)
   num=max(1,ceil(d.length/(.094 if strict else .168)))
   for j in range(num+1):
    p=V(a)+lat*dx+d*(j/num)
    tests+=1;f,o=floor(p)
    if f==None or abs(f-p.z)>.251:err(name,'地面',o,p,str(f));continue
    if dx in last and abs(f-last[dx])>worst:worst=abs(f-last[dx]);worstwhere=tuple(round(a,3)for a in p)
    last[dx]=f
    ok,g,_,_,o,_=ray(V((p.x,p.y,f+.069)),Z,1.838)
    if ok:err(name,'净高',o,p,round(g.z,3))
 print('STEP',name,round(worst,3),worstwhere if worst>.221 else '',flush=True)
if strict and 'recheck' not in sys.argv:
 cam=next(c for c in sc.objects if c.name.startswith('97 '))
 cvs=[next(fc for fc in cam.animation_data.action.fcurves if fc.data_path=='location' and fc.array_index==i) for i in range(3)]
 prev=None;delta=0
 for fr in range(97,2834):
  t=(fr-97)/24;p=V([fc.evaluate(fr) for fc in cvs]);pt=V(run8(t))
  if prev!=None:
   d=p-prev;delta=max(delta,d.length)
   if d.length>.001:
    ok,g,_,_,o,_=ray(prev,d.normalized(),d.length)
    if ok:err('跑饭','相机',o,g,fr)
  prev=p
  f,o=floor(pt)
  if f==None:err('跑饭','脚下',o,p,fr)
 print('Camera frames',2737,round(delta,4))
 assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
 assert len([o for o in sc.objects if o.type=='MESH' and o.users_collection[0].name.startswith('18 ')])==sc['教室数量']==105
 assert sc['独立门扇']==210
 assert sc.frame_end==2889 and len(sc.timeline_markers)==153
print('CHECKS',len(paths),tests,cnt,'issues',len(hits),'cameras',len(sc.timeline_markers),flush=True)
(Q/('spot8.json' if 'recheck' in sys.argv else 'final8.json')).write_text(json.dumps(hits,ensure_ascii=False),encoding='utf8')
for k,a in hits.items():print(k,*a,flush=True)
if strict:assert not hits

