"""Transverse and longitudinal checks on saved meshes. Works on the staged copy or the shipped blend."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector as V
D=Path(__file__).resolve().parent;Q=D.parent/'03_校对'
sys.path.insert(0,str(D))
from path8 import *
sc=bpy.context.scene;deps=bpy.context.evaluated_depsgraph_get()
report={};bad=[]
Z=V((0,0,1))
def grid(name,f,us,vs,zs):
 rows=[]
 for u in us:
  row=[]
  for v,h in zip(vs,zs):
   p=V(f(u,v,h));ok,g,_,_,o,_=sc.ray_cast(deps,p+.30*Z,-Z,distance=.58)
   if not ok or abs(g.z-p.z)>.012:bad.append((name,u,v,round(g.z,4),o.name if o else '-'))
   row.append(round(g.z,4) if ok else None)
   if ok:
    hit,a,_,_,ob,_=sc.ray_cast(deps,g+.05*Z,Z,distance=1.851)
    if hit:bad.append((name,'top',u,v,round(a.z,3),ob.name))
  rows.append([round(u,3),row])
 report[name]=rows
 print(name,len(rows),rows[len(rows)//2],flush=True)
def seq(a,b,n):return [a+(b-a)*i/(n-1)for i in range(n)]
grid('rear',lambda u,v,h:(u,v,h),seq(-47.97,-41.62,15),[222.45,222.94,223.37,223.78,224.17,224.58],[0,-.15,-.3,-.45,-.6,-.75])
for k,y in [('A',244-14.487*6/7),('B',244+14.487*6/7)]:
 grid(k,lambda u,v,h:(v,u,h),seq(y-1.58,y+1.58,13),[-34.68,-35.03,-35.434,-35.83,-36.24,-36.71],[0,-.15,-.3,-.45,-.6,-.75])
grid('phone',at,seq(.4,width-.42,23),[.78,1.07,1.45,1.83,2.23,2.58],[.004+i*.15 for i in range(6)])
grid('bridge',S,seq(-9.57,-8.03,7),seq(-97.6,-88.9,24),[.013]*24)
grid('fitness',lambda u,v,h:(u,v,h),seq(-38.108,-37.65,3),seq(232,256,45),[-.75]*45)
for line,center in [('A',244-14.487*6/7),('B',244+14.487*6/7)]:
 for y in seq(center-1.75,center+1.75,29):
  for h in [.3,1.05,1.82]:
   hit,a,_,_,o,_=sc.ray_cast(deps,V((-35.06,y,h)),V((1,0,0)),distance=1.39)
   if hit:bad.append((line,'gate',y,h,o.name))
print('Combined',sum(len(row[1]) for rs in report.values() for row in rs),'gate probes',174,'notes',len(bad),bad[:9],flush=True)
(Q/'sections8.json').write_text(json.dumps(dict(samples=report,notes=bad),ensure_ascii=False),encoding='utf8')


assert not bad
