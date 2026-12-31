"""A single suspended field of incandescent points and showers.
World is measured in metres. Each pocket begins inside the outline of
one numeral. A warm afterimage in the gas remains behind for the hold."""
from junction import *
import blaze,hand,streetlight
from surface import stage

cloud=None
def sparks(seed=431054):
    rng=np.random.default_rng(seed)
    # Stratification is important in the thin stroke at the top of 0.
    triangles=[]
    for shape in hand.ink.values():
        V0=np.array(sum(shape['edges'],[]))
        triangles.extend(V0[shape['triangles']])
    triangles=np.array(triangles)
    side=triangles[:,1:,:]-triangles[:,0:1,:]
    weights=abs(np.linalg.det(side))
    M=2193
    i=np.searchsorted(np.cumsum(weights/weights.sum()),(np.arange(M)+rng.random(M))/M)
    v=rng.exponential(size=(M,3))
    co=(triangles[i]*v[:,:,None]).sum(axis=1)/v.sum(axis=1,keepdims=True)
    h=rng.uniform(91.31,95.89,M)
    xyz=np.c_[(co-[320.,180.])*h[:,None]/F,h]
    if cloud is not None:cloud(xyz)
    # Each little source has its own flare, a slight current of displaced gas,
    # three temperature ranges and a time-varying area at constant colour.
    R=rng.uniform(.153,.431,M)*h/F
    phase=rng.uniform(0,tau,M)
    frequency=rng.uniform(7.4,32.9,M)
    depth=rng.uniform(.13,.48,M)
    direction=rng.normal([.062,.025,-.021],[.046,.062,.088],(M,3))
    x=xyz[:,0];y=xyz[:,1]
    lapse=rng.random(M)
    taper=rng.uniform(1.6,4.6,M)
    angles=2*pi/6*np.arange(6)[None,:]+phase[:,None]
    shape=np.stack([np.cos(angles),np.sin(angles),np.zeros_like(angles)],axis=-1)
    def scatter(f):
        t=max(0.,(f-239.74)/24.)
        drift=1.-math.exp(-t*.94)
        w=phase+t*frequency
        p=xyz+direction*drift
        p[:,0]+=.027*drift*np.sin(3.711*t+.8*y)
        p[:,1]+=.019*drift*np.sin(3.11*t-.62*x)
        p[:,2]-=t*.211
        radius=(1.015+.339*math.exp(-3.91*t))*(1.-.066*t)*(1.+depth*np.sin(w)+.216*np.sin(.58*w-1.4))
        radius*=(1.-.693*lapse*np.clip((t-taper)*3.,0,1))
        return p[:,None,:]+shape*(R*radius if f>239.623 else R*0.0001)[:,None,None]
    faces=np.arange(M*6).reshape(M,6).tolist()
    mats=[]
    for c,watt in [('FFEDCF',38.21),('FFBF5D',18.393),('FF831A',12.65),('FF6218',8.26),('FFFCF7',86.43)]:
        mats.append(lit(c,watt))
    o=stage('Burning fragments',scatter,scatter(243.),mats,faces,steps=2)
    o.visible_diffuse=False;o.visible_shadow=False
    o.data.polygons.foreach_set('material_index',rng.choice([0,0,1,1,1,2,2,3,4],M).astype('i'))
    def on(f,sh):
        o.hide_render=f<239.623
    pellicle.frameset.append(on)

def couple():
    # Bright every night on this side of the cloth, then a moment of light
    # from far above and behind. Aim it at the folds rather than the viewer.
    g=b.data.objects['Open to the kitchen']
    a=area('Sky through the kitchen',(.144,.058,5.84),(-.61,-1.31,4.766),3.,'CCE5FF',(.628,.961),g)
    c=area('On the iron',(-.527,-3.18,7.513),(-.36,-1.767,3.541),3.,'FFDFB4',.728,g)
    a.visible_glossy=False
    def turn(f,sh):
        if f<239.61:k=0.
        else:
            t=max(0.,(f-239.92)/24.)
            k=.042+math.exp(-t*3.677)*(.718+.282*np.cos(t*10.26))+.069*math.exp(-t*1.6)
        a.data.energy=1824.37*k
        c.data.energy=1149.72*k
    pellicle.frameset.append(turn)

def golden():
    blaze.date()
    m=b.data.materials['Ivory fire'];tr=m.node_tree
    r=next(i for i in tr.nodes if i.type=='VALTORGB')
    e0=next(i for i in tr.nodes if i.type=='EMISSION')
    noise=next(i for i in tr.nodes if i.type=='TEX_NOISE')
    ramp=r.color_ramp.elements
    ramp[0].position=.319;ramp[1].position=.537;ramp[2].position=.681
    ramp[0].color=( .115,.049,.0076,1)
    ramp[2].color=(1.,.595,.161,1.)
    noise.inputs['Scale'].default_value=.774
    def cool(f,sh):
        t=max(0.,(f-240.)/24.)
        burst=exp(-4.961*t)
        ramp[1].color=(.428+.336*burst,.185+.303*burst,.042+.242*burst,1.)
        e0.inputs[1].default_value=2.604+14.9*burst+.484*e(f,272.,321.)
        noise.inputs['W'].default_value=.64*t
    pellicle.frameset.append(cool)
    sparks()
    couple()
import math
def burn():
    blaze.date_saved=blaze.date
    def active():
        blaze.date=blaze.date_saved
        golden()
    blaze.date=active
    streetlight.cheer()

