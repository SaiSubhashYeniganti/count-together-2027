"""The street at the design eye. World Z is up, projected X right, projected Y down.
Photograph real thickness and surfaces. Uncovered regions are the sky itself."""
import studio as st
from studio import *
from cutlist import plan
import pellicle
from exposure import operator
import numpy as np
from functools import lru_cache
from woodwork import finish,glass,WOOD,WALL,PEEL,setgrade
MM=20.42
F=MM*640/36.
PULSE=240.
def proj(x,y,h):return V(((x-320.)*h/F,(y-180.)*h/F,h))
def uv(v):return v.x*F/v.z+320.,v.y*F/v.z+180.
def mat(c,p=0):
    if p:
        m,e0=emission('Household',c,p)
        m.cycles.emission_sampling='NONE'
        return m
    return pbr('Porch',c,.482)
def overhead(f,lock=False):
    c=st.S.camera
    t=f-PULSE
    # Tilt from a terrace. Absolute movement, subframe shutter, static control available.
    r=e(t,-33,-2)
    q=e(t,-29,-2)
    d=e(t,-21,-.6)
    a=1.-r
    s=e(t,2,40);u=e(t,30,105)
    c.location=(-.112*a+.023*s-.012*u,-.035*a-.018*s+.023*u,.069*a+.018*s-.006*u)
    c.rotation_quaternion=Euler((pi-.984*a+.004*s-.007*u,.032*(1.-q)+.004*s-.002*u,-.072*(1.-d)+.004*u),'XYZ').to_quaternion()
    c.data.lens=MM+.09*s-.18*u
    c.data.dof.use_dof=True;c.data.dof.focus_distance=1./(.12+.422*(1-q));c.data.dof.aperture_fstop=4.66
    if not lock:operator(f-240,.396,'THE_CLOSEUP',95)
def roof(p,paints,r=.009):
    h=p['level'];dep=p['depth'];m=p['style']
    pts=np.array(p['points'],dtype='f8')
    t=p['shift'];N=len(pts)
    # Place the face nearest to the observer, backing recessed. Each return has width.
    delta=pts.mean(axis=0)-pts
    inset=delta*(.68/np.maximum(1.,np.linalg.norm(delta,axis=-1,keepdims=True)))
    verts=[proj(x,y,h)for x,y in pts]+[proj(x,y,h+dep) for x,y in pts+inset]
    f=[]
    for tri in p['faces']:
        a,h1,u=[verts[i]for i in tri]
        if (h1-a).cross(u-a).z>0:tri=tri[::-1]
        f.append(tuple(tri));f.append(tuple(N+i for i in tri[::-1]))
    for i in range(N):
        j=(i+1)%N
        f.append((j,i,i+N,j+N))
    obj=mesh(p['name'],verts,f,paints[m])
    layer=obj.data.uv_layers.new(name='grain')
    for poly in obj.data.polygons:
        for j in poly.loop_indices:
            t=verts[obj.data.loops[j].vertex_index]
            layer.data[j].uv=(t.x,t.y+.38*t.z)
    return bevel(obj,r,2)
def palette():
    return [finish('Underside of steel',PEEL,'28506A',False,.54,1.73,.147),
            finish('Lime plaster',WALL,'B78966',False,.336,1.27,.09),
            finish('Enamel',WOOD,'335B4D',False,.527,2.41,.21),
            finish('Rose stone',WALL,'CC9072',False,.478,.89,.22),
            finish('Dark iron',PEEL,'765647',False,.43,.93,.169)]
def lighting(pale=False):
    setgrade(0,'None')
    st.S.cycles.max_bounces=4
    st.S.cycles.diffuse_bounces=1
    sky('FFBE69',3.94 if not pale else .013)
    u=area('Yard light',(1.87,4.1,-.5),(.0,.0,11.),141.,'EF995B',3.8)
    v=area('Kitchen strip',(-5.91,-3.,1.),(-2.198,-2.01,7.4),93.,'6BAAE2',2.125)
    w=area('Landing',(9.12,-4.41,7.61),(4.71,-1.235,9.814),132.,'DECEE2',3.18)
    for ob in [u,v,w]:ob.visible_glossy=False
def blockin(plain=False,pale=False):
    lighting(pale)
    paints=palette()
    for p in plan[str(int(plain))]:
        roof(p,paints)
    @tick
    def shoot(f):overhead(f,True)
    pellicle.camera(ev=-.384,gr=.62)
def index():blockin()
def empty():blockin(True)
def night():blockin(False,True)
