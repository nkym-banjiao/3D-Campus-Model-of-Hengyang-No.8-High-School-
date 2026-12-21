"""Metres. V7 world axes, ground-grade corrections for the teaching precinct only."""
from math import *
H=.75
SHIFT=2.162
GY=-.772
def unit(u):return min(1.,max(0.,u))
def ramp(x,a,b):return unit((x-a)/(b-a))
def ease(x,a,b):
 u=ramp(x,a,b)
 return u*u*(3-2*u)
def S(x,y,z=0):return (52+cos(pi/10)*x+sin(pi/10)*y,242-sin(pi/10)*x+cos(pi/10)*y,z)
def loc(x,y):return ((x-52)*cos(pi/10)-(y-242)*sin(pi/10),(x-52)*sin(pi/10)+(y-242)*cos(pi/10))
A=(-11.92,125.57);B=(-8.058,137.82)
width=dist(A,B);dx=(B[0]-A[0])/width;dy=(B[1]-A[1])/width
def uv(x,y):return ((x-A[0])*dx+(y-A[1])*dy,-(x-A[0])*dy+(y-A[1])*dx)
def at(u,v,z):return (A[0]+dx*u-dy*v,A[1]+dy*u+dx*v,z)
def grade(x,y):
 # Front boundary. The gates, pond, buildings and surfaces outside the three gates stay fixed.
 if y<=26 or x>=4 or (x<=-88.45 and y<=60.95):return 0.
 if y>=215:
  back=H*ramp(y,218.2,214.6)
  if x<-88.8:back=H*ramp(y,220,132)
  elif x<-81:back=max(back,H*ramp(y,220,132))
  if y<=220:return back*ramp(x,-6,-14)
  # The rear road is level at the stair head. Main stair toe stays on that datum.
  fall=ramp(y,222.7,224.1) if x>=-88.8 else ramp(y,222,239)
  east=ramp(x,-34.78,-36.25);west=ramp(x,-105,-95)
  return GY*min(fall,east,west,ramp(y,279,268))
 if y>=129:
  # Long drive between the girls' dorm and Duxing. Retain flat building pads.
  fall=ramp(y,132,220)*min(ramp(x,-80,-87),ramp(x,-110,-106))
  base=H*(1-fall)
  if x<-14.55:return base
  if y<=140:return H*ramp(uv(x,y)[1],.92,2.44)
  return H*ramp(x,-3.4,-9.35)
 if y>122:
  if x<-14.55:return H
  return H*ramp(uv(x,y)[1],.92,2.44)
 if x<=-88.45:return H*ramp(y,61,74)
 if x<-41:
  return H*min(ramp(y,30,58),max(ramp(x,-88.45,-80),ramp(y,61,74)))
 if x<-29.45:return H*ramp(y,26,78)
 # Keep side access at grade along the library. East-west approach climbs independently.
 if 78.28<=y<=83.77:return H*ramp(x,4,-30)
 if y<78.28:
  return H*min(ramp(y,30,61),ramp(x,-5,-10))
 if y<=86.8:return H*ramp(x,4,-30)
 return H*ramp(x,-8 if y<117 else -10.8,-12.15)
def level(x,y):
 if -93<x<-35 and 226<y<268:return GY
 if x<-10 and 216<y<220:return 0
 return grade(x,y)
