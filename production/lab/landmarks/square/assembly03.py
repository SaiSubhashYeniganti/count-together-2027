"""Measured and inferred carrier with optical cells on a test stand. No animation."""
import bpy as b, studio as st, cells02 as cells, carriage
from math import sin,cos,acos,pi,tau
from mathutils import Vector as V
from guard99 import GPU,sha
import json
from pathlib import Path as P
import numpy as np

def carrier(d):
    radius=d['radius']
    stop=acos(d['pole_hole_radius']/radius)
    wall=st.pbr('Painted alloy','7E8491',rough=.36,metal=.53)
    lat=np.linspace(-stop,stop,301)
    st.lathe('Panels',(0,0,0),[(radius*cos(a),radius*sin(a)) for a in lat],wall,n=640)
    lining=st.pbr('Dark gasket','303039',rough=.44,metal=.1)
    p=[];f=[]
    for row in d['segments']:
        line=np.array(row)
        unit=line/np.linalg.norm(line,axis=1,keepdims=True)
        tangent=np.gradient(line,axis=0)
        across=np.cross(tangent,unit)
        across*=.5*d['seam_width']/np.maximum(1e-12,np.linalg.norm(across,axis=1,keepdims=True))
        start=len(p)
        for i,(L,R) in enumerate(zip(line+.00002*unit-across,line+.00002*unit+across)):
            j=start+i*2
            p.extend([tuple(L),tuple(R)])
            if i:f.append((j-2,j-1,j+1,j))
    st.mesh('Seam webs',p,f,lining,smooth=True)
    return carriage.build(length=16.)

def assemble(path,optic):
    d=json.loads(P(path).read_bytes())
    assert d['radius']==cells.SHELL_RADIUS and d['top']==cells.TOP
    assert d['mounting_allowance']==list(cells.COLLARS) and len(d['cells'])==5280
    gear=carrier(d)
    store={}
    instances=[]
    for j,(x,y,z,t,sect) in enumerate(d['cells']):
        if t not in store:store[t]=optic(t,(.082,.219,1.),0.)
        o=st.link(b.data.objects.new('Cut %d / section %02d'%(t,sect),store[t]))
        o.location=(x,y,z)
        o.rotation_mode='QUATERNION'
        o.rotation_quaternion=V(o.location).normalized().to_track_quat('Z','Y')
        instances.append(o)
    b.context.view_layer.update()
    record={'gpu':GPU,'gear':gear,'layout':sha(path),'counts':d['checks']['counts'],
            'instances':len(instances),'faces':[len(store[k].polygons) for k in range(3)],
            'cold_fits':{t:store[t].name for t in store},'static_sources':{}}
    return instances,d,record

def bench_power(group,d,record,optic,colour=(.082,.219,1.),multiplier=1.,single=False):
    """Fixed low-power channel test. Offset bank of connected lights. No symbols."""
    sources={}
    record['static_sources']={}
    if single:
        arr=np.asarray(d['cells'])
        indices=[int(np.argmin(np.linalg.norm(arr[:,:3]-np.array([1.835*sin(angle),-1.835*cos(angle),0.]),axis=1)+(arr[:,3]!=2)*9)) for angle in (.012,1.087)]
        record['isolated']=indices
    for i,(o,(x,y,z,t,sect)) in enumerate(zip(group,d['cells'])):
        value=.46+.26*sin(4.8*x+3.66*z+.64)+.21*cos(4.1*z-2.37*x-1.54)+.09*cos(2.27*y+7.51*x)
        k=3 if value>.844 else 2 if value>.76 else 1 if value>.72 else 0
        if single:k=3 if i in indices else 0
        if (t,k) not in sources:
            sources[t,k]=optic(t,colour,multiplier*(0.,.86,2.45,6.26)[k])
        o.data=sources[t,k]
        record['static_sources'][k]=record['static_sources'].get(k,0)+1
    b.context.view_layer.update()
