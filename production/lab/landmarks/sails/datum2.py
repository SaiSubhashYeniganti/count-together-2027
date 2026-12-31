"""Public dimensions, checked against two orthogonal engineering sections.
Metres in a hall frame, x across towards the east, y towards the steps,
z above mean water. Northern apex of each hall is y=0. Never run locally.
"""
import os,sys
from pathlib import Path
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not Path('/dev/nvidiactl').exists():raise SystemExit('Requires cloud GPU')
import numpy as np
from math import *
from dataclasses import dataclass

R=75.
HALF=.60
PITCH=radians(3.65)
def unit(v):return v/np.linalg.norm(v)
def ang(a,b):return acos(np.clip(np.dot(unit(a),unit(b)),-1.,1.))
def between(a,b,t):
    theta=ang(a,b)
    if theta<.00001:return unit(a)
    return a*(sin((1.-t)*theta)/sin(theta))+b*(sin(t*theta)/sin(theta))
def center(a,b,c):
    # sphere through three section points. two candidates.
    e=unit(b-a)
    k=unit(np.cross(e,c-a))
    f=np.cross(k,e)
    u=np.linalg.norm(b-a)*.5
    v=(np.linalg.norm(c-a)**2 - 2.*u*np.dot(c-a,e))/(2.*np.dot(c-a,f))
    m=a+u*e+v*f
    w=sqrt(R*R-u*u-v*v)
    return min([m+k*w,m-k*w],key=lambda p:p[0]+.37*p[2])
@dataclass
class Datum:
    name:str
    tip0:tuple
    tip1:tuple
    foot:tuple
    measure:float=6.9
    def solve(self):
        a,b,c=np.array([HALF,*self.tip0]),np.array([HALF,*self.tip1]),np.array(self.foot)
        ctr=center(a,b,c)
        u,v,w=[unit(p-ctr) for p in [a,b,c]]
        # Extend central ray past its intersection with the pedestal
        # until the rib meridians converge at the pole.
        k=w
        for it in range(6):
            tx,ty=[unit(i-k*np.dot(i,k)) for i in [u,v]]
            axis=unit(tx+ty)
            k=unit(w*cos(self.measure/R)-unit(axis-w*np.dot(axis,w))*sin(self.measure/R))
        self.ctr=ctr
        self.pole=k
        self.ex=unit(u-k*np.dot(u,k))
        self.ey=unit(v-k*np.dot(v,k))
        self.alpha=ang(self.ex,self.ey)
        self.count=round(self.alpha/PITCH)
        self.offset=(self.alpha-(self.count-1)*PITCH)/2
        self.dz=(R*ang(k,u)-self.measure,R*ang(k,v)-self.measure)
        self.p=np.array([a,b,c])
        return self
    def axis(self,q):
        return between(self.ex,self.ey,q/self.alpha)
    def end(self,q):
        ax=self.axis(q)
        # intersection of great-circle axis with ridge plane, in radians
        return atan2(ax[0],self.pole[0])+acos(np.clip((HALF-self.ctr[0])/hypot(self.pole[0],ax[0])/R,-1.,1.))
    def pos(self,q,f,surface=0):
        theta=self.measure/R+(self.end(q)-self.measure/R)*f
        return self.ctr+(R+surface)*(self.pole*cos(theta)+self.axis(q)*sin(theta))
    def audit(self):
        return dict(shell=self.name,center=self.ctr.round(3).tolist(),pole=(self.ctr+self.pole*R).round(3).tolist(),
                   ribs=self.count,ratio=round(self.alpha/PITCH,3),margin=round(degrees(self.offset),4),
                   span=round(2*self.foot[0],3),lengths=np.round(self.dz,2).tolist(),
                   rise=round(max(self.tip0[1],self.tip1[1])-self.foot[2],2),
                   errors=[round(float(np.linalg.norm(self.pos(q,f)-a)),5) for q,f,a in [(0.,1,self.p[0]),(self.alpha,1,self.p[1]),(self.alpha*.5,0,self.p[2])]])

# The first six values in the nominal sections are read from scaled
# published elevations, the widths from plans and exterior sightlines.
dimensions=[
 ('A4',(0.,42.55),(29.32,39.12),(21.51,18.63,19.38)),
 ('A3',(23.42,52.61),(48.59,45.55),(24.68,38.57,15.54)),
 ('A2',(40.79,67.0),(84.19,34.12),(28.50,59.68,12.4)),
 ('A1',(84.19,34.12),(121.,40.32),(22.40,106.04,12.4)),
 ('B4',(0.,34.68),(20.26,32.32),(16.12,13.75,18.28)),
 ('B3',(16.7,43.17),(34.57,37.55),(17.80,27.57,15.54)),
 ('B2',(29.89,58.61),(61.84,28.2),(21.80,44.97,12.4)),
 ('B1',(61.84,28.2),(88.64,33.56),(17.11,77.23,12.4)),
 ('C12',(0.,26.63),(19.25,23.40),(11.5,13.58,9.14),5.6),
 ('C11',(19.25,23.40),(39.70,26.63),(11.5,25.45,9.14),5.6)]
def shapes():return {s[0]:Datum(*s).solve() for s in dimensions}

if __name__=='__main__':
    import json
    out=Path("records/survey")
    out.mkdir(exist_ok=True)
    a=[d.audit() for d in shapes().values()]
    print(a[2])
    (out/'vaults.json').write_text(json.dumps(a,indent=1))

