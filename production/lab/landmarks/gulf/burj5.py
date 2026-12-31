"""Burj Khalifa. Private three-dimensional spatial study, in metres.

In a fresh Blender scene on the verified worker call build(), then optionally
illuminate(). X east, Y north, Z up. Spire axis (0,0). Local lowest entry z=0.
No camera, world, film, timer, handlers, texture files or image planes.
Measurements in Gulf.md. See Burj3.md for sleeve and lobby provenance,
Burj4.md for the rolled upper returns and Burj5.md for this study.
Use the same module instance in light6 on the verified Voyager worker.
"""
from pathlib import Path
import os
import sys


def _cloud():
    if (sys.platform != 'linux' or os.environ.get('NY27_PROVIDER')!='Voyager'
            or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-')
            or not Path(os.environ.get('NY27_REQUEST_FILE','')).is_file()
            or not Path('/dev/nvidiactl').exists()):
        raise RuntimeError('Cloud GPU required. Pause and notify owner. No local fallback.')


_cloud()
from array import array
from math import sin, cos, atan2, pi, sqrt, hypot, radians, degrees, floor, ceil
from random import Random
import bpy
import numpy as np
from mathutils import Vector


TAU=2.*pi
AXES=(306.,66.,186.)
# Reconcile old construction +0 (upper ground) and the nominal 818 m
# schedule with 452/456 for the two decks and 584.5 for highest occupancy.
DATUM=10.
# Architectural tier, first occupied or technical level, top of supporting
# slab in the legacy design coordinates. See Gulf.md for datum uncertainty.
LEVELS=(7,19,26,34,43,53,64,76,87,99,111,124,139,144,148,152,156,159)
SEATS=(27.40,72.00,94.40,120.,152.,185.6,220.8,261.,300.50,343.70,
       390.10,442.10,502.50,526.50,545.70,564.90,585.70,604.90,
       624.10,643.30,662.50,681.70,700.90,720.10,739.30,748.90,758.50,
       768.10,777.70,787.30,796.90,818.00)
Z=tuple(round(z+DATUM,3) for z in SEATS)
# The z locations above level 155 are cladding courses, not added lettable floors.
PLANT={17,18,40,41,42,73,74,75,109,110,136,137,138,155}
LOBBIES={43,76,122,123,124,125,148,152,153,154}
STA=(310.,-194.,4.)
RANGE=hypot(*STA[:2])
LAKE=STA[0]/RANGE,STA[1]/RANGE
ACROSS=-LAKE[1],LAKE[0]
DISPLAY_ANGLE=radians(32.55)
PITCH=.025
HEAD=829.8
# Trim of the live field only. The exposure phase and calibrated shape
# stay fixed. Use 1.0 for the matched trial.
NINE_DRIVE=1.
# Fixed at build. 0 removes the graded columns from the count. 1 is
# the proposed registered programme. The original 16 masks stay intact.
COLUMN_CONTRAST=1.
FADER='Lake address mix'
_CURRENT=None


def plus(a,b):
    return a[0]+b[0],a[1]+b[1]


def minus(a,b):
    return a[0]-b[0],a[1]-b[1]


def mul(a,t):
    return a[0]*t,a[1]*t


def mix(a,b,t):
    return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]


def unit(a):
    return mul(a,1./max(1.e-10,hypot(*a)))


def cw(a):
    return a[1],-a[0]


def ccw(a):
    return -a[1],a[0]


def bearing(az):
    return sin(radians(az)),cos(radians(az))


def at(a,z):
    return a[0],a[1],z


def shift(p,u,s,v=(0.,0.),t=0.):
    return p[0]+u[0]*s+v[0]*t,p[1]+u[1]*s+v[1]*t


def local(az,x,y):
    a=bearing(az)
    return shift((0.,0.),a,x,ccw(a),y)


def norm(x):
    return min(1.,max(0.,x))


def edges(ring):
    return zip(ring,ring[1:]+ring[:1])


def sample(path,pitch,steps=None):
    """Equal arc lengths on the plan. Suppress the last point at joints."""
    legs=[hypot(*minus(b,a)) for a,b in zip(path,path[1:])]
    length=sum(legs)
    n=max(1,round(length/pitch)) if steps is None else steps
    j=0
    start=0.
    out=[]
    for k in range(n):
        s=length*k/n
        while j<len(legs)-1 and s>=start+legs[j]:
            start+=legs[j]
            j+=1
        out.append(mix(path[j],path[j+1],(s-start)/max(legs[j],1.e-9)))
    return out


def quadcurve(a,mid,b,n):
    # Mid is the position on the curve at t=.5.
    k=minus(mul(mid,2.),mul(plus(a,b),.5))
    return [mix(mix(a,k,i/n),mix(k,b,i/n),i/n) for i in range(n+1)]


# Long pilasters end on the transverse 9 m walls. Each side of a bay
# rounds out between its wall positions. Dimensions are joint centrelines.
SCALLOPS=((9.72,13.65),(18.28,12.54),(27.34,11.22),(36.40,9.68),
          (45.55,8.21),(55.10,7.74),(64.72,8.16))
TIPS=(0.,25.30,34.35,43.05,52.05,62.62,72.04)
CORE=18.27


def cornerarc(start,r0,r1,spacing):
    # Sixty degrees about the spire. Retain a crisp prow where one
    # corner rises farther than the adjacent corner.
    def pt(t):
        d=(r1-r0)
        f=t**2.16 if d>=0 else (1.-(1.-t)**2.16)
        return mul(bearing(start-60.*t),r0+d*f)
    return sample([pt(i/26.) for i in range(27)],spacing)


def bay(az,n):
    """A, B or C wing, from one core-tip rib counterclockwise to the next."""
    if n==0:
        return cornerarc(az+60.,CORE,14.94,1.51)+cornerarc(az,14.94,CORE,1.51)
    u,w=SCALLOPS[0]
    paths=[[(.5*CORE,-CORE*sqrt(3.)*.5),(9.43,-14.47),(u,-w)]]
    for k in range(n):
        a,wa=SCALLOPS[k]
        b,wb=SCALLOPS[k+1]
        bow=(.918,1.08,1.04,1.08,1.27,1.07)[k]
        paths.append(quadcurve((a,-wa),(.5*(a+b),-(wa+wb)*.5-bow),(b,-wb),14))
    a,w=SCALLOPS[n]
    b=TIPS[n]
    paths.append(quadcurve((a,-w),(a+(b-a)*.608,-w*.565),(b,0.),18))
    half=[]
    for p in paths:
        half.extend(sample(p,1.50))
    both=half+[(b,0.)]+[(x,-y) for x,y in reversed(half[1:])]
    return [local(az,x,y) for x,y in both]


def trunk(tier):
    if tier<12:
        lengths=[4-(tier+2-i)//3 for i in range(3)]
        if tier<0:
            lengths=[5 if tier==-1 else 6]*3
        return [p for i in (0,2,1) for p in bay(AXES[i],lengths[i])]
    # Hexagonal core tips first, then the shortened A/B/C bosses.
    # Values above the top roof are exterior fin/structure envelopes.
    radii=[CORE,14.94]*3
    cuts=((0,11.56),(2,11.56),(4,11.56),(1,8.94),(3,8.94),(5,8.94),
          (0,6.25),(2,6.25),(4,6.25),(0,3.24),(2,3.24),(4,3.24),
          (5,1.62),(1,1.62))
    for k,(slot,r) in enumerate(cuts[:tier-12]):
        if k==9:
            radii=[6.25,4.73]*3
        if k==12:
            radii=[1.62,3.17]*3
        radii[slot]=r
    # Clockwise architectural bearings, counter-clockwise perimeter.
    pitch=1.46 if tier<18 else 1.04 if tier<22 else .58
    return [q for i in (1,0,5,4,3,2)
            for q in cornerarc(6.+60.*i,radii[i],radii[(i-1)%6],pitch)]


def courses(i):
    # Within closed survey bands only the occupied rows are storeys.
    # Distribute residuals over the service mezzanines, preserving the
    # given floor-to-floor heights on the occupied stretches.
    if i>=16:
        n=round((Z[i+1]-Z[i])/3.2)
        return [(Z[i]+k*(Z[i+1]-Z[i])/n,Z[i]+(k+1)*(Z[i+1]-Z[i])/n,156+(i-16)*6+k)
                for k in range(n)]
    keys=range(LEVELS[i],LEVELS[i+1])
    def nominal(f):
        return (3.70 if f<9 else 3.20 if f<76 else 3.50 if f<111 else
                4.0 if f<139 else 4.80)
    diff=Z[i+1]-Z[i]-sum(nominal(f) for f in keys)
    service=[f for f in keys if f in PLANT]
    if not service:
        service=list(keys)
    z=Z[i]
    out=[]
    for f in keys:
        h=nominal(f)+(diff/len(service) if f in service else 0.)
        out.append((z,z+h,f))
        z+=h
    return out


def srgb(s):
    def lin(v):
        return v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4
    return tuple(lin(int(s[k:k+2],16)/255.) for k in (0,2,4))+(1.,)


def column(p,z):
    """One programmed drive on an actual run of sticks.

    Small groups of neighbouring fins share a trough. The second variation
    follows depth into the lobe. A mild trim varies on the stacked sticks.
    Metres across the commissioned frontage. Independent of film camera.
    """
    x=dot(p,ACROSS)
    y=dot(p,LAKE)
    a=TAU*x/6.58+.61*sin(.229*x+.93)+.117*y
    b=TAU*x/4.12-.21*y
    trough=(.5+.5*cos(a))**1.84
    grain=.104*sin(b)+.043*cos(1.93*y+.128*z)
    return norm(.966-.804*trough+grain)


def field(tree):
    # A constant scalar over each optical face. No camera coordinates,
    # UVs or filtered texture lookup. Both types of emitter use this.
    value=tree.nodes.new('ShaderNodeAttribute')
    value.attribute_type='GEOMETRY'
    value.attribute_name=FADER
    return value.outputs['Fac']


def stick_response(nt,source,geometry=None):
    """Angular radiance of the diffuser. SACO's 2019 25 mm family
    sheet gives 106 and 111 degrees at half peak intensity. Projected
    area supplies one cosine in Cycles. A 0.30 radiance exponent gives
    about 108 degrees total. The ray at each hit supplies the direction.
    """
    n,w=nt.nodes.new,nt.links.new
    g=geometry if geometry is not None else n('ShaderNodeNewGeometry')
    dotnode=n('ShaderNodeVectorMath')
    dotnode.operation='DOT_PRODUCT'
    w(g.outputs['Incoming'],dotnode.inputs[0])
    w(g.outputs['Normal'],dotnode.inputs[1])
    def op(name,x,y):
        t=n('ShaderNodeMath')
        t.operation=name
        for k,socket in enumerate((x,y)):
            if isinstance(socket,(int,float)):
                t.inputs[k].default_value=socket
            else:
                w(socket,t.inputs[k])
        return t.outputs[0]
    mu=op('MAXIMUM',dotnode.outputs['Value'],0.)
    beam=op('POWER',mu,.30)
    front=op('SUBTRACT',1.,g.outputs['Backfacing'])
    return op('MULTIPLY',op('MULTIPLY',source,beam),front)


class Finishes:
    def __init__(self,rig):
        self.materials=[]
        self.rig=rig
        self.joint=self.solid('EPDM interlock','11151B',.68,0.)
        self.alu=self.solid('Clear anodised frame','81888B',.29,.69)
        self.steel=self.solid('Folded 316L','9FA7AA',.216,.775)
        self.bright=self.solid('Mirror bead','C4C9C7',.154,.84)
        self.satin=self.solid('Patterned stainless','79858A',.345,.59,dimple=.057)
        self.dark=self.solid('BMU return','3E494E',.422,.58)
        self.rail=self.solid('Polished rail','979C98',.19,.79)
        self.screen=self.solid('Extruded carrier','414A50',.36,.615)
        self.shade=self.solid('Recessed mechanical slot','171F24',.66,.12)
        self.louvre=self.solid('Vent blade','626D70',.44,.54)
        self.crown=self.solid('Cap stainless','B7BFBD',.25,.62,dimple=.033)
        self.concrete=self.solid('Slab edge','726F68',.67,.04)
        self.deck=self.solid('Terrace paving','AEA697',.636,.03,dimple=.128)
        self.podium=self.solid('Warm limestone','C3AD92',.585,.04,dimple=.089)
        self.ceiling=self.solid('Soffit panels','B8AA9A',.55,.06)
        self.bronze=self.solid('Anodised entry','966D45',.276,.684)
        self.blind=self.solid('Unlit fabric','433B37',.93,0.)
        self.interior=self.solid('Partition','352F2C',.81,.0)
        self.glass=[self.pane(i,.3*f,.203) for i,f in enumerate((.927,.972,1.,1.027,1.061))]
        self.entry=self.pane(5,.184,.394)
        self.fence=self.pane(6,.119,.71)
        self.tint=self.pane(7,.29,.136)
        self.room=[]
        for j,col in enumerate(('FFBE80','FFD3A2','FFE1B7','FFE5CD','D9E8FF')):
            self.room.append([self.solid('Room %d grade %d'%(j,k),'756755',.74,0.,
                   glow=(col,p)) for k,p in enumerate((.047,.183,.52,1.27,2.36))])
        self.soffit=self.solid('Cove strip','DED3BC',.5,.07,glow=('FFDFB7',6.35))
        self.lintel=self.solid('Pavilion slot','CDC5B3',.43,.18,glow=('FFDA9D',8.4))
        self.lamp=self.solid('Terrace luminaire','E3DDCA',.27,.12,glow=('FFF1CE',18.5))
        self.spark=self.solid('Finial marker','F3EBE0',.22,.15,glow=('FAFCFF',48.0))
        self.nav=self.solid('Aviation light','72100D',.25,.09,glow=('FF381B',48.0))
        # No emission on the envelope. The formed edges catch the existing
        # terrace lighting and the actual sky at different incidences.
        self.embossed=self.solid('Embossed spandrel','ACB2B1',.378,.673,dimple=.066)
        self.fold=self.solid('Rolled anodised return','B8BDBD',.422,.618)
        self.valance=self.solid('Brushed cowl','BEC1B9',.443,.564)
        self.baffle=self.solid('Silver louvre','939DA0',.507,.507)
        self.reveal=self.solid('Deep return','455054',.52,.507)
        self.flashing=self.solid('Spire cassette','79818A',.302,.724)
        self.shaft=self.solid('Mast rolled steel','ACB6C2',.256,.655,dimple=.009)
        self.groove=self.solid('Lock seam','465261',.326,.72)
        self.cheek=self.solid('Brushed return on blade','ADB9C2',.364,.584)
        self.rib=self.solid('Crown folded edge','D3D9D8',.282,.487)
        self.nose=self.solid('Return at shoulder','AAB1B4',.34,.652)
        self.trim=self.solid('Rolled stainless lip','CED0C8',.403,.58)
        self.screen_glass=self.pane(8,.083,.882)
        self.led={}

    def register(self,m):
        self.materials.append(m)
        return len(self.materials)-1

    def shell(self,name):
        m=bpy.data.materials.new('BK | '+name)
        m.use_nodes=True
        if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):
            # Jobs with many tiny emitters do not need a light-tree
            # entry for every covered lamp. Raking fixtures use real lights.
            m.cycles.emission_sampling='NONE'
        return m

    def solid(self,name,colour,rough,metal,dimple=0.,glow=None):
        m=self.shell(name)
        nt=m.node_tree
        ps=nt.nodes.get('Principled BSDF')
        I=ps.inputs
        I['Base Color'].default_value=srgb(colour)
        I['Metallic'].default_value=metal
        I['Roughness'].default_value=rough
        if dimple:
            tx=nt.nodes.new('ShaderNodeTexCoord')
            grain=nt.nodes.new('ShaderNodeTexNoise')
            grain.inputs['Scale'].default_value=61.
            grain.inputs['Detail'].default_value=2.5
            bump=nt.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value=dimple
            bump.inputs['Distance'].default_value=.0011
            nt.links.new(tx.outputs['Object'],grain.inputs['Vector'])
            nt.links.new(grain.outputs['Fac'],bump.inputs['Height'])
            nt.links.new(bump.outputs[0],I['Normal'])
        if glow:
            I['Emission Color'].default_value=srgb(glow[0])
            self.rig.arch.append((I['Emission Strength'],'default_value',glow[1]))
        return self.register(m)

    def pane(self,i,r,t):
        # Effective optical response of the thin silver/low-E IGU. The
        # light transmitted into the occupied zones traverses real depth.
        m=self.shell('Solar silver %02d'%i)
        nt=m.node_tree
        n,w=nt.nodes.new,nt.links.new
        def scale(socket,f):
            node=n('ShaderNodeMath')
            node.operation='MULTIPLY'
            w(socket,node.inputs[0])
            node.inputs[1].default_value=f
            return node.outputs[0]
        def add(socket,a):
            node=n('ShaderNodeMath')
            node.operation='ADD'
            w(socket,node.inputs[0])
            node.inputs[1].default_value=a
            return node.outputs[0]
        def colour(value,f):
            node=n('ShaderNodeCombineXYZ')
            for k,c in enumerate(f):
                w(scale(value,c),node.inputs[k])
            return node.outputs[0]
        a=n('ShaderNodeFresnel')
        a.inputs['IOR'].default_value=1.518
        # F0 of the bare sheet is about 4.2%. Normalise before mixing
        # the effective measured coating response into grazing incidence.
        g=scale(add(a.outputs[0],-.0423),1.04417)
        rf=add(scale(g,1.-r),r)
        tf=add(scale(g,-t),t)
        mirror=n('ShaderNodeBsdfAnisotropic')
        mirror.inputs['Roughness'].default_value=.073+.0065*(i%4)
        through=n('ShaderNodeBsdfTransparent')
        w(colour(rf,(.882,.991,1.028)),mirror.inputs['Color'])
        w(colour(tf,(.926,1.004,1.02)),through.inputs['Color'])
        mixnode=n('ShaderNodeAddShader')
        w(mirror.outputs[0],mixnode.inputs[0])
        w(through.outputs[0],mixnode.inputs[1])
        w(mixnode.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
        return self.register(m)

    def diode(self,bank,grade):
        key=bank,grade
        if key in self.led:
            return self.led[key]
        m=self.shell('V-stick %02d / %02d'%(bank,grade))
        nt=m.node_tree
        lamp=nt.nodes.new('ShaderNodeEmission')
        nt.links.new(lamp.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
        # The warmest current sits in the brightest cores. The shaded
        # lanes remain on and return more blue. light6 retunes the RGB
        # mix within each bank as the crest passes its own addresses.
        mix=nt.nodes.new('ShaderNodeMixRGB')
        mix.use_clamp=False
        nt.links.new(field(nt),mix.inputs[0])
        base=(.076,.184,.572,1.)
        high=(1.046,.985,.841,1.)
        if grade<5:
            base=(.051,.143,.499,1.)
            high=(.762,.838,.984,1.)
        mix.inputs[1].default_value=base
        mix.inputs[2].default_value=high
        nt.links.new(mix.outputs[0],lamp.inputs['Color'])
        self.rig.palette.append((mix,bank,base,high))
        power=nt.nodes.new('ShaderNodeValue').outputs[0]
        nt.links.new(stick_response(nt,power),lamp.inputs['Strength'])
        self.rig.lights.append((power,bank,grade))
        self.led[key]=self.register(m)
        return self.led[key]


class Facets:
    """One indexed mesh per fabrication zone, no per-cell objects."""
    def __init__(self,rig,name):
        self.rig,self.name=rig,name
        self.xyz=array('f')
        self.loops=array('i')
        self.starts=array('i')
        self.ids=array('i')
        self.mats={}
        self.channels=array('f')

    def slot(self,mat):
        if mat not in self.mats:
            self.mats[mat]=len(self.mats)
        return self.mats[mat]

    def points(self,p):
        off=len(self.xyz)//3
        for q in p:
            self.xyz.extend(q)
        return off

    def surface(self,mat,ix):
        self.starts.append(len(self.loops))
        self.loops.extend(ix)
        self.ids.append(self.slot(mat))

    def drive(self,value):
        # Append a controller value only once the face exists. Pad any
        # intervening non-emitting geometry in this fabrication zone.
        gap=len(self.ids)-len(self.channels)-1
        if gap<0:
            raise RuntimeError('Duplicate optical channel on the same face.')
        if gap:
            self.channels.extend(array('f',[0.])*gap)
        self.channels.append(norm(value))

    def face(self,mat,*p):
        i=self.points(p)
        self.surface(mat,range(i,i+len(p)))

    def wall(self,a,b,z0,z1,mat):
        self.face(mat,at(a,z0),at(b,z0),at(b,z1),at(a,z1))

    def fold(self,a,b,u,v,profile,mats):
        """Sweep a section between two panel joints. u and v displace
        each end in the local outward direction, including the mitre.
        The section is specified from bottom to top in (depth, height).
        """
        k=self.points(at(shift(p,w,d),z) for d,z in profile
                      for p,w in ((a,u),(b,v)))
        for mat in mats:
            self.surface(mat,(k,k+1,k+3,k+2))
            k+=2

    def prism(self,ring,z0,z1,mat,lid=None,end=True):
        n=len(ring)
        a=self.points([at(p,z0) for p in ring]+[at(p,z1) for p in ring])
        for k in range(n):
            i,j=a+k,a+(k+1)%n
            self.surface(mat,(i,j,j+n,i+n))
        if end:
            self.surface(mat,range(a+n-1,a-1,-1))
            self.surface(mat if lid is None else lid,range(a+n,a+2*n))

    def beam(self,a,b,z0,z1,depth,mat):
        v=mul(cw(unit(minus(b,a))),.5*depth)
        self.prism([plus(a,v),plus(b,v),minus(b,v),minus(a,v)],z0,z1,mat)

    def box(self,p,u,width,depth,z0,z1,mat):
        d,e=mul(u,.5*width),mul(ccw(u),.5*depth)
        self.prism([minus(minus(p,d),e),minus(plus(p,d),e),
                    plus(plus(p,d),e),plus(minus(p,d),e)],z0,z1,mat)

    def tube(self,p,r,z0,z1,mat,n=12):
        foot=[shift(p,(cos(TAU*j/n),sin(TAU*j/n)),r) for j in range(n)]
        self.prism(foot,z0,z1,mat)

    def longbar(self,a,b,w,mat):
        # A three-dimensional square section between any two points.
        a,b=Vector(a),Vector(b)
        d=(b-a).normalized()
        x=d.orthogonal().normalized()*(w/2.)
        y=d.cross(x)
        points=[tuple(v+sx*x+sy*y) for v in (a,b)
                for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
        k=self.points(points)
        for j in range(4):
            h=k+(j+1)%4
            self.surface(mat,(k+j,h,h+4,k+j+4))
        self.surface(mat,(k+3,k+2,k+1,k))
        self.surface(mat,(k+4,k+5,k+6,k+7))

    def finish(self):
        if not self.ids:
            return None
        mesh=bpy.data.meshes.new(self.name)
        for mat in self.mats:
            mesh.materials.append(self.rig.m.materials[mat])
        mesh.vertices.add(len(self.xyz)//3)
        mesh.vertices.foreach_set('co',self.xyz)
        mesh.loops.add(len(self.loops))
        mesh.loops.foreach_set('vertex_index',self.loops)
        mesh.polygons.add(len(self.ids))
        mesh.polygons.foreach_set('loop_start',self.starts)
        mesh.polygons.foreach_set('material_index',self.ids)
        if self.channels:
            self.channels.extend(array('f',[0.])*(len(self.ids)-len(self.channels)))
            track=mesh.attributes.new(name=FADER,type='FLOAT',domain='FACE')
            if len(track.data)!=len(self.ids) or track.name!=FADER:
                raise RuntimeError('Address track does not match the built faces.')
            track.data.foreach_set('value',self.channels)
        mesh.update(calc_edges=True)
        obj=bpy.data.objects.new(self.name,mesh)
        self.rig.collection.objects.link(obj)
        obj.parent=self.rig.root
        self.rig.polygons+=len(self.ids)
        self.rig.vertices+=len(self.xyz)//3
        return obj


def _cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def exposed(p,ring):
    # Is the radial ray through this perimeter joint outside the higher
    # footprint? All tower envelopes used here are star-shaped.
    n=unit(p)
    r=hypot(*p)
    for a,b in edges(ring):
        v=minus(b,a)
        h=_cross(n,v)
        if abs(h)<1.e-8:
            continue
        t=_cross(a,v)/h
        s=_cross(a,n)/h
        if -.00001<=s<=1.00001 and t>r-.24:
            return False
    return True


def has_sightline(p,ring):
    d=minus(STA,p)
    for a,b in edges(ring):
        e=minus(b,a)
        v=_cross(d,e)
        if abs(v)<1.e-8:
            continue
        t=_cross(minus(a,p),e)/v
        s=_cross(minus(a,p),d)/v
        if .00001<t<1. and 0.<=s<=1.:
            return False
    return True


def glyph(x,y):
    """Distance in the physical display's reference angular coordinates.
    A single original digit, no font, image, billboard or second surface.
    """
    dist=np.abs(np.hypot((x+.21)/9.48,(y+7.82)/9.82)-1.)*9.64-3.06
    ax,ay=9.27,-7.82
    for k in range(1,34):
        t=k/33.
        s=1.-t
        bx=9.27*s**3+3.*9.64*s*s*t+3.*10.42*s*t*t-8.06*t**3
        by=-7.82*s**3+3.*6.5*s*s*t+3.*21.39*s*t*t+17.15*t**3
        dx,dy=bx-ax,by-ay
        p=np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0.,1.)
        dist=np.minimum(dist,np.hypot(x-(ax+p*dx),y-(ay+p*dy))-3.16)
        ax,ay=bx,by
    return dist


def diodes(rig,out,p,n,z0,z1,trim,plant,lane):
    """Cut finite 25 mm address rows into the lit part of a real carrier.
    The programming is set once at assembly. The addresses never move
    with the shooting camera. Each lit aperture is a separate physical face.
    """
    lo=max(128.,z0+.027)
    hi=min(324.,z1-.027)
    if hi<=lo:
        return
    xx=dot(p,ACROSS)
    d=RANGE-dot(p,LAKE)
    if abs(xx)>29.:
        return
    c,s=cos(DISPLAY_ANGLE),sin(DISPLAY_ANGLE)
    z=np.arange(ceil(lo/PITCH),floor(hi/PITCH)+1,dtype=np.float64)*PITCH
    h=z-STA[2]
    depth=d*c+h*s
    x=232.*(xx/depth)
    y=-232.*(h*c-d*s)/depth
    dist=glyph(x,y)
    keep=np.flatnonzero(dist<.74)
    if not len(keep):
        return
    across=ccw(n)
    # The central 24 mm strip stands 1.6 mm forward of two quieter
    # shoulders. Preserve the envelope, fixture, row centres and opposing
    # glass. Three finite faces per address share their edge vertices.
    lip=tuple(shift(p,across,u,n,s) for u,s in
              ((-.028,0.),(-.012,.0016),(.012,.0016),(.028,0.)))
    # The media file is commissioned against the architecture once. Carry
    # the same relaxed drive across the silver service banks as the blue
    # programme. No mask on the camera or the filmed image.
    output=trim
    if plant:
        roll=np.clip(np.minimum(z-plant[0][0],plant[-1][1]-z)/1.28,0.,1.)
        output=trim*(1.-.216*roll*roll*(3.-2.*roll))
    energy=np.clip((.74-dist)*5.3,1.,8.)/8.
    current=16.*energy*output**(1./1.42)
    # Keep the original masks and each physical row even in the narrow
    # return. Reduce amplitude, with some white left in every column.
    level=.778+(lane-.778)*COLUMN_CONTRAST
    level=norm(level)
    for i in keep:
        zz=float(z[i])
        bank=max(0,min(11,int((zz-146.)/10.5)))
        grade=max(1,min(16,int(round(float(current[i])))))
        side=max(1,round(grade*.382))
        core=rig.m.diode(bank,grade)
        edge=rig.m.diode(bank,side)
        k=out.points(at(q,y) for y in (zz-.011,zz+.011) for q in lip)
        for j,material in enumerate((edge,core,edge)):
            a=k+j
            out.surface(material,(a,a+1,a+5,a+4))
            out.drive(level if j==1 else .841*level)
        rig.lanes[min(7,int(8*level))]+=1
        rig.levels[grade]+=1
        rig.lit+=1
        rig.bounds[0]=min(rig.bounds[0],zz)
        rig.bounds[1]=max(rig.bounds[1],zz)


def fin(rig,out,ring,k,z0,z1,tier):
    p=ring[k]
    prev=ring[k-1]
    nxt=ring[(k+1)%len(ring)]
    tangent=unit(plus(unit(minus(nxt,p)),unit(minus(p,prev))))
    n=cw(tangent)
    m=rig.m
    scale=1. if tier<18 else .762 if tier<24 else .51
    section=((- .044,-.138),(-.063,-.034),(-.094,.028),(-.081,.091),
             (-.031,.246),(-.012,.270),(.012,.270),(.031,.246),
             (.081,.091),(.094,.028),(.063,-.034),(.044,-.138))
    outline=[shift(p,tangent,u*scale,n,v*scale) for u,v in section]
    if tier<8:
        out.prism(outline,z0,z1,m.steel)
    else:
        # The blade turns through a narrow shadow joint, brushed cheek
        # and a brighter folded lip. Keep the original 270 mm envelope
        # and the coordinates of every bracket and front.
        finishes=(m.groove,m.steel,m.cheek,m.cheek,m.rib,m.rail,
                  m.rib,m.cheek,m.cheek,m.steel,m.groove,m.dark)
        for (r,s),finish in zip(edges(outline),finishes):
            out.wall(r,s,z0,z1,finish)
        out.face(m.dark,*[at(q,z0) for q in reversed(outline)])
        out.face(m.rail,*[at(q,z1) for q in outline])
    out.box(shift(p,n,.266*scale),tangent,.026*scale,.014*scale,z0,z1,m.bright)
    rig.fins+=1
    # Approximate the six physical bracket directions. A partner
    # around the back of the tower cannot become a second display.
    if tier<0 or z0>=770. or dot(n,unit(minus(STA,p)))<.018 or dot(unit(p),LAKE)<-.215:
        return
    fin_tip=shift(p,n,.268*scale)
    if not has_sightline(fin_tip,ring):
        return
    see=unit(minus(STA,fin_tip))
    delta=degrees(atan2(dot(see,tangent),dot(see,n)))
    notch=min((-75.,-45.,-15.,15.,45.,75.),key=lambda angle:abs(angle-delta))
    axis=shift((0.,0.),n,cos(radians(notch)),tangent,sin(radians(notch)))
    center=shift(fin_tip,n,.069)
    t=ccw(axis)
    # Correct for projected crowding as successive carriers turn around
    # a corner. The bracket axis and underlying fin normal are different
    # quantities. The seat used here is the original fixed media datum.
    pitch_view=abs(dot(minus(nxt,prev),ccw(see)))/3.
    facing=norm(dot(n,see))
    coverage=norm(.62*facing+.38*pitch_view)
    stop=.179+.821*coverage**2.42
    # Dampen the deep saddle beside the tangent reversals. Keep both
    # wings continuous even across the narrowest facing surface.
    station=max(dot(p,bearing(az)) for az in AXES)
    stop*=.684+.316*norm((station-11.1)/7.4)
    coverage_log=rig.facing.setdefault(tier,[])
    rails=rig.stations.setdefault(tier,[])
    plant=[(a,b) for a,b,f in courses(tier) if f in PLANT]
    high=min(z1,770.)
    z=z0+.024
    while z<high-.06:
        h=min(z+3.198,high-.011)
        out.box(center,t,.071,.045,z,h,m.screen)
        coverage_log.append(coverage)
        lane=column(p,(z+h)*.5)
        rails.append((p,n,lane))
        out.box(shift(fin_tip,n,.030),tangent,.076,.095,z+.01,min(z+.098,h),m.alu)
        if h-z>.85:
            out.box(shift(fin_tip,n,.030),tangent,.070,.095,h-.106,h-.028,m.dark)
        front=shift(center,axis,.02316)
        diodes(rig,out,front,axis,z,h,stop,plant,lane)
        rig.carrier+=h-z
        rig.angles[notch]=rig.angles.get(notch,0)+1
        z=h+.003


def roomrow(rig,out,a,b,z0,z1,mat,blinds,divide,lit,depth):
    # An inset perimeter suite with real floor, ceiling, jambs and
    # wall. Adjoining panes share a room, with grouped occupancy.
    m=rig.m
    bdir=unit(minus(b,a))
    inside=ccw(bdir)
    aa=shift(a,inside,depth)
    bb=shift(b,inside,depth)
    out.wall(aa,bb,z0,z1,mat)
    out.face(m.ceiling,at(aa,z1),at(bb,z1),at(b,z1),at(a,z1))
    out.face(m.interior,at(a,z0),at(b,z0),at(bb,z0),at(aa,z0))
    if divide:
        out.wall(a,aa,z0,z1,m.interior)
    if blinds>0.:
        p=shift(a,inside,.205)
        q=shift(b,inside,.205)
        out.wall(p,q,z1-(z1-z0)*blinds,z1,m.blind)
        out.beam(p,q,z1-(z1-z0)*blinds-.016,z1-(z1-z0)*blinds+.01,.034,m.dark)
    if lit:
        p=shift(mix(a,b,.115),inside,depth*.49)
        q=shift(mix(a,b,.885),inside,depth*.49)
        out.beam(p,q,z1-.076,z1-.037,.09,m.soffit)


def curtain(rig,out,ring,z0,z1,f,tier):
    """The director's lobby and upper podium. Keep the burj2 draws,
    lamp strengths and occlusion exactly here. Tower floors use jacket().
    """
    m=rig.m
    h=z1-z0
    atrium=tier==-3
    rng=rig.rng
    count=0
    blind=0.
    depth=2.65 if atrium else 1.56
    for j,(a,b) in enumerate(edges(ring)):
        t=unit(minus(b,a))
        n=cw(t)
        if count<=0:
            count=rng.randint(3,7)
            warmth=rng.choices((0,1,2,3,4),weights=(15,33,25,16,11))[0]
            cutoff=.418 if atrium else .47
            on=rng.random()<cutoff
            if on:
                grade=rng.choices((1,2,3,4),weights=(9,36,40,15))[0]
                if atrium:
                    grade=max(1,min(grade-1,3))
                back=m.room[warmth][grade]
            else:
                back=m.room[warmth][0] if rng.random()<.23 else m.interior
            blind=(rng.uniform(.13,.85) if rng.random()<.27 and not atrium else 0.)
            divide=True
        else:
            divide=False
        count-=1
        bottom=z0+min(.195,h*.06)
        top=z1-(.29 if atrium else min(.91,.206*h))
        out.wall(a,b,z0,bottom,m.dark)
        # Through-panel lines are physical rails projecting beyond the glass.
        out.beam(shift(a,n,.01),shift(b,n,.01),bottom-.08,bottom+.008,.141,m.alu)
        pane=m.entry if atrium else m.glass[rng.randrange(5)]
        out.wall(a,b,bottom,top,pane)
        roomrow(rig,out,a,b,bottom,top,back,blind,divide,
                on and rng.random()<.31,depth)
        if atrium:
            out.wall(shift(a,n,-.18),shift(b,n,-.18),bottom,bottom+.86,m.interior)
            out.beam(shift(a,n,-.106),shift(b,n,-.106),top-.62,top-.55,.173,m.bronze)
            if j%6==3:
                out.box(shift(a,n,-.283),t,.521,.421,bottom,top,m.bronze)
            if j%7 in (0,1,2) and f in (-40,-42):
                out.beam(shift(a,n,-.47),shift(b,n,-.47),top-.78,top-.69,.12,m.soffit)
        rig.panes+=1
        out.wall(a,b,top,z1,m.satin)
        out.beam(shift(a,n,.019),shift(b,n,.019),top-.022,top+.085,.146,m.steel)
        out.wall(shift(a,n,.012),shift(b,n,.012),z1-.079,z1-.018,m.joint)
        rig.panels+=1


def _mitres(ring):
    # Faces meet at the same offset even where two wings meet. Limit the
    # extension on acute returns to keep the steel behind the fin tips.
    normals=[cw(unit(minus(b,a))) for a,b in edges(ring)]
    out=[]
    for j,n in enumerate(normals):
        d=unit(plus(normals[j-1],n))
        out.append(mul(d,1./max(.834,dot(n,d))))
    return out


def _joints(ring,mitres):
    for j,(a,b) in enumerate(edges(ring)):
        yield j,a,b,mitres[j],mitres[(j+1)%len(ring)]


def _returns(ring,mitres,depth):
    """Common corners for the suite linings. Limit depth in tight prows
    so neither jamb extends halfway past its neighbour on a short chord.
    """
    result=[]
    for j,(p,u) in enumerate(zip(ring,mitres)):
        h=depth
        for q in (ring[j-1],ring[(j+1)%len(ring)]):
            v=minus(p,q)
            h=min(h,.433*dot(v,v)/max(1.e-5,dot(u,v)))
        result.append(shift(p,u,-h))
    return result


def _service(rig,out,ring,mitres,lo,hi,rows,tier,garage):
    """One registered grille per service zone. Eight open channels run
    around the curved cladding. A folded nose and recessed aluminium
    blades respond separately to the existing upward throw. The long
    tracks are only on the three documented maintenance garage banks.
    """
    m=rig.m
    height=hi-lo
    pitch=(height-.21)/8.
    projection=1. if tier<18 else .71 if tier<22 else .427
    h=min(.245,pitch*.278)
    slats=max(2,round((pitch-h)/.214))
    for j,a,b,u,v in _joints(ring,mitres):
        def section(profile,mats):
            out.fold(a,b,u,v,[(projection*d,z) for d,z in profile],mats)
        # The louvres sit forward of the dark plenum, and return daylight
        # down into the gaps even with the architectural lighting off.
        out.wall(shift(a,u,-.288*projection),shift(b,v,-.288*projection),
                 lo,hi,m.shade)
        section(((-.28,lo),(.022,lo+.055),(.022,lo+.105)),
                (m.reveal,m.fold))
        for k in range(8):
            z=lo+.105+k*pitch
            section(((-.164,z),(.024,z),(.171,z+h*.425),(.2,z+h*.736),
                     (.196,z+h*.892),(.026,z+h),(-.15,z+h)),
                    (m.reveal,m.valance,m.fold,m.valance,m.steel,m.baffle))
            stride=(pitch-h)/slats
            for s in range(slats):
                y=z+h+s*stride
                # Downturned leading fold and recessed weather blade.
                section(((-.089,y),(.018,y+stride*.281),(.022,y+stride*.497),
                         (-.152,y+stride*.943)),(m.baffle,m.valance,m.louvre))
        section(((-.164,hi-.105),(.131,hi-.061),(.102,hi),(-.289,hi)),
                (m.valance,m.fold,m.reveal))
        if garage:
            # Narrow paired tubular rails with a support at each second
            # bay. They stay behind the existing V-stick diffusers.
            for z in (lo+.105+h+.123,hi-.318):
                cyl=[(.178+.059*cos(TAU*i/10.),z+.059*sin(TAU*i/10.))
                     for i in range(11)]
                section(cyl,(m.steel,)*10)
                if j%2==0:
                    t=unit(minus(b,a))
                    out.box(shift(mix(a,b,.5),cw(t),.081),t,.105,.203,
                            z-.085,z+.075,m.alu)
        rig.panels+=rows
        rig.grilles+=1
        rig.blades+=8*slats


def _spandrel(out,m,a,b,u,v,z0,z1,bottom,top):
    # Short extruded sill, dark interlock, patterned steel sheet above
    # the glass. Keep the face near flush. The two small inclined returns
    # are separate receivers of the upward beam.
    out.fold(a,b,u,v,((.0,z0),(.012,z0+.044),(.042,bottom-.059),
                      (.02,bottom-.017),(.0,bottom)),
             (m.joint,m.fold,m.alu,m.dark))
    out.fold(a,b,u,v,((.0,top),(.046,top+.033),(.069,top+.106),
                      (.043,top+.141),(.035,z1-.092),(.041,z1-.042),
                      (.0,z1-.025),(.0,z1)),
             (m.fold,m.valance,m.alu,m.embossed,m.fold,m.alu,m.joint))


def _residence(rig,out,ring,mitres,backs,spans,z0,z1,f,tier):
    m=rig.m
    # No following room depends on the number of rays, output frame,
    # podium random state or the number of earlier mechanical courses.
    rng=Random(2731981+211*f)
    h=z1-z0
    bottom=z0+.153
    top=z1-min(.896,.202*h)
    lobby=f in LOBBIES
    probability=.416 if lobby else .173 if f<43 else .139 if f<109 else .092
    remaining=0
    last=-1
    for j,a,b,u,v in _joints(ring,mitres):
        aa,bb=backs[j],backs[(j+1)%len(backs)]
        wing,station,reach=spans[j]
        split=(remaining==0 or wing!=last)
        if split:
            last=wing
            remaining=rng.choice((2,3,3,4,4,5) if not lobby else (4,5,7))
            # A shallow core recess and a curved end suite receive less
            # light from the occupied perimeter. No camera coordinates.
            pocket=.205+.795*norm((station-10.4)/7.65)
            end=.274+.726*norm((reach-station-.87)/7.12)
            activity=(pocket*end if tier<12 else .79)
            if lobby:
                activity=.39+.61*activity
            on=rng.random()<probability*activity
            warm=rng.choices((0,1,2,3,4),weights=(18,35,28,13,6))[0]
            grade=rng.choices((1,2,3,4),weights=(26,50,21,3))[0]
            if lobby:
                grade=max(grade,2)
            if on:
                rig.suites+=1
            fixture=on and rng.random()<(.79 if lobby else .48)
            blind=(rng.uniform(.23,.91) if rng.random()<(.19 if on else .44) else 0.)
            # One or two bays of light in a suite. The far wall takes a
            # quieter value on either side, behind the same glazing.
            focus=rng.randrange(remaining)
        remaining-=1
        centre=(focus==remaining)
        bright=centre or lobby or (abs(remaining-focus)==1 and rng.random()<.336)
        level=grade if bright else max(0,grade-2)
        back=m.room[warm][level] if on else m.interior
        _spandrel(out,m,a,b,u,v,z0,z1,bottom,top)
        out.wall(a,b,bottom,top,m.glass[rng.randrange(5)])
        out.wall(aa,bb,bottom,top,back)
        out.face(m.ceiling,at(aa,top),at(bb,top),at(b,top),at(a,top))
        out.face(m.interior,at(a,bottom),at(b,bottom),at(bb,bottom),at(aa,bottom))
        if split:
            out.wall(a,aa,bottom,top,m.interior)
        if blind>0.:
            p,q=mix(a,aa,.176),mix(b,bb,.176)
            sill=top-(top-bottom)*blind
            out.wall(p,q,sill,top,m.blind)
            out.beam(p,q,sill-.019,sill+.012,.028,m.alu)
        if fixture and (centre or lobby):
            p,q=mix(a,aa,.45),mix(b,bb,.45)
            half=.285 if lobby else .119
            out.beam(mix(p,q,.5-half),mix(p,q,.5+half),top-.122,top-.066,.11,m.soffit)
        if on and bright:
            rig.windows+=1
        rig.panels+=1
        rig.panes+=1


def _cassettes(rig,out,ring,mitres,lo,hi,tier):
    # Communications glass and the vertical silver-clad shaft above.
    # The narrow joint replaces a deep occupied-floor parapet. Existing
    # fins, changes in plan, service deck and terminal mast are retained.
    m=rig.m
    scale=1. if tier<18 else .73 if tier<22 else .48
    for j,a,b,u,v in _joints(ring,mitres):
        face=m.tint if tier==16 else m.flashing
        # Recessed joint below a bent metal drip. The cassettes break the
        # rake into fine horizontal returns around each registered lobe.
        out.fold(a,b,u,v,((-.024*scale,lo),(.078*scale,lo+.023),
                          (.083*scale,lo+.058),(.016*scale,lo+.121),
                          (.016*scale,hi-.091),(-.024*scale,hi-.051),
                          (-.024*scale,hi)),
                 (m.rib,m.cheek,m.fold,face,m.groove,m.joint))
        if tier==16:
            rig.panes+=1
        else:
            rig.cassettes+=1
        rig.panels+=1


def jacket(rig,out,ring,tier):
    mitres=_mitres(ring)
    floors=courses(tier)
    if tier<16:
        backs=_returns(ring,mitres,1.67 if tier<12 else 1.37)
        axes=[bearing(az) for az in AXES]
        extents=[max(dot(p,d) for p in ring) for d in axes]
        spans=[]
        for a,b in edges(ring):
            mid=mix(a,b,.5)
            s,wing=max((dot(mid,d),k) for k,d in enumerate(axes))
            spans.append((wing,s,extents[wing]))
    # Treat the several plant levels behind a single visible louvre bank
    # as one continuous service zone. Above the last occupied level the
    # narrow silver collars are a visual estimate, not a floor schedule.
    service=[]
    for j,(lo,hi,f) in enumerate(floors):
        if f in PLANT or (tier in (17,22,26) and j<2):
            service.append((lo,hi,f))
        elif tier<16:
            _residence(rig,out,ring,mitres,backs,spans,lo,hi,f,tier)
        else:
            _cassettes(rig,out,ring,mitres,lo,hi,tier)
    if service:
        low,high=service[0][0],service[-1][1]
        garage=service[0][2] in (40,73,109)
        _service(rig,out,ring,mitres,low,high,len(service),tier,garage)
        rig.banks.append((round(low,3),round(high,3)))


def terrace(rig,out,ring,next_ring,z,tier):
    m=rig.m
    # Glass is a storey high. The stainless band outside already closes
    # the slab front. Set the walking surface directly into that return.
    out.face(m.deck,*[at(p,z) for p in ring])
    out.face(m.concrete,*[at(mul(p,.98),z-.135) for p in reversed(ring)])
    # The terrace fixtures stand at the windscreen head. The handrail
    # sits lower on the dry side. Keep the podium and access decks.
    wind=0<=tier<15
    if wind or tier>=7:
        mitres=_mitres(ring)
    for j,(a,b) in enumerate(edges(ring)):
        if not exposed(mix(a,b,.5),next_ring):
            continue
        t=unit(minus(b,a))
        n=cw(t)
        if tier>=7:
            # A setback can be the end of a window, a mechanical floor or
            # a clad steel cassette. The formed edge rolls over the actual
            # exposed perimeter only and leaves the glass joint in shadow.
            u,v=mitres[j],mitres[(j+1)%len(ring)]
            s=1. if tier<16 else .74 if tier<21 else .44
            profile=((.031*s,z-.269*s),(.134*s,z-.213*s),
                     (.18*s,z-.152*s),(.178*s,z-.117*s),
                     (.133*s,z-.067*s),(.102*s,z+.023*s),
                     (-.161*s,z+.038*s))
            out.fold(a,b,u,v,profile,(m.nose,m.trim,m.rail,m.fold,m.nose,m.dark))
            rig.edge_m+=hypot(*minus(b,a))
        if wind:
            u,v=mitres[j],mitres[(j+1)%len(ring)]
            p,q=shift(a,u,-.118),shift(b,v,-.118)
        else:
            p,q=shift(a,n,-.185),shift(b,n,-.185)
        h=1.26 if tier<15 else 1.09
        if tier>=24:
            h=.32
        out.beam(p,q,z-.07,z+.144,.28,m.alu)
        if wind:
            head=z+3.048
            # One optical interface as on the vision glass. Keep the
            # formed stainless cap below the centre of the throwing optic.
            out.wall(p,q,z+.14,head-.09,m.screen_glass)
            out.fold(p,q,u,v,((-.045,head-.09),(.034,head-.09),
                                (.042,head-.04),(.016,head),(-.051,head)),
                     (m.reveal,m.steel,m.fold,m.alu))
            out.box(p,t,.055,.062,z+.117,head-.047,m.rail)
            out.beam(shift(a,u,-.207),shift(b,v,-.207),z+h-.025,z+h+.025,.064,m.rail)
            out.beam(p,shift(a,u,-.226),z+h-.04,z+h-.008,.052,m.alu)
            rig.windscreens+=1
        elif tier<16:
            out.beam(p,q,z+.14,z+h-.024,.022,m.fence)
        elif tier<24:
            out.beam(p,q,z+.49,z+.53,.037,m.rail)
        if not wind:
            out.box(p,t,.048,.086,z+.116,z+h,m.rail)
            out.beam(p,q,z+h-.027,z+h+.027,.066,m.rail)
        if tier<16 and j%3==1:
            f=shift(mix(a,b,.5),n,-.34)
            out.box(f,t,.286,.156,z,z+.18,m.dark)
            out.box(f,t,.195,.117,z+.179,z+.194,m.lamp)
        if tier in (-1,3,6,10,11,13,14) and j%2:
            # Retracted service rail at the rear of terrace access.
            h1=shift(mix(a,b,.5),n,-.43)
            out.box(h1,t,.246,.19,z,z+.168,m.alu)
    if tier>=24:
        return
    # Exposed, almost vertical raking lights stand on actual terraces,
    # facing the next, receding tip. Find the exposed tips on each band
    # directly in this registered section.
    for az in (6.,66.,126.,186.,246.,306.):
        d=bearing(az)
        t=ccw(d)
        def nose(ring):
            return max(dot(p,d) for p in ring if abs(dot(t,p))<1.68)
        near=[p for p in ring if abs(dot(t,p))<1.68 and dot(p,d)>0.]
        far=[p for p in next_ring if abs(dot(t,p))<1.68 and dot(p,d)>0.]
        if not near or not far:
            continue
        a,b=nose(ring),nose(next_ring)
        ledge=a-b
        if ledge<=1.54:
            continue
        offset=min(.69*ledge,5.22)
        width=min(4.5,.167*b)
        count=3 if b>17. else 2 if b>6. else 1
        for k in range(count):
            r=(k/(count-1.)-.5)*2. if count>1 else 0.
            pivot=local(az,b+offset,width*r)
            lamp=at(pivot,z+.56)
            target=at(local(az,b-.54,.6*width*r),z+min(24.,ledge*3.65+4.6))
            out.box(pivot,t,.49,.42,z,z+.297,m.dark)
            out.box(pivot,t,.386,.348,z+.296,z+.355,m.lamp)
            watts=(1560. if b>15. else 526.)*(.934+.066*cos(k*2.+tier))
            rig.spot('Prow',lamp,target,watts,(.972,.971,1.),22.4 if b>13. else 18.7)


# Lowest envelope. Metres read from the local ENU frame
# of OSM way 446646206. See Gulf.md for ODbL attribution and changes.
PLINTH=((-17.6,-18.5),(-19.4,-70.1),(-8.7,-94.4),(-4.8,-88.4),
        (5.8,-72.3),(13.3,-20.5),(14.1,-20.8),(15.6,-30.5),
        (19.9,-29.5),(23.9,-27.6),(27.5,-24.9),(30.4,-21.6),
        (32.5,-17.7),(33.9,-13.5),(34.3,-9.1),(33.8,-4.7),
        (24.4,-6.7),(24.1,-5.9),(67.9,14.2),(85.1,34.4),
        (58.8,37.7),(11.6,22.4),(11.5,23.3),(18.7,29.4),
        (15.,32.8),(10.7,35.4),(5.9,36.9),(.9,37.3),(-4.1,36.7),
        (-8.9,35.),(-13.1,32.3),(-6.2,24.7),(-6.5,23.8),
        (-47.,49.7),(-73.3,53.4),(-62.2,29.6),(-24.8,-1.8),
        (-25.7,-2.6),(-34.2,1.2),(-35.6,-3.1),(-35.9,-7.7),
        (-35.3,-12.2),(-33.7,-16.4),(-31.6,-20.4),(-28.7,-23.8),
        (-25.1,-26.5),(-21.,-28.4),(-18.6,-19.1))


def porticos(rig,out):
    m=rig.m
    for az,rr,datum in ((126.,35.,.0),(6.,36.,5.65),(246.,35.9,9.77)):
        axis=bearing(az)
        across=ccw(axis)
        ceiling=datum+6.43
        # Lozenge entrance in the saddle between each pair of legs.
        # A cantilevered laminated canopy on slender framed blades.
        stations=[]
        for i in range(17):
            u=i/8.-1.
            q=rr-3.68*u*u
            p=local(az,q-.96,11.9*u)
            end=local(az,q+5.71-2.08*u*u,11.9*u)
            out.longbar(at(p,ceiling-.12),at(end,ceiling+.047),.119,m.steel)
            stations.append((p,end))
            if i%4==0:
                out.tube(local(az,q+1.05,11.9*u),.148,datum,ceiling,m.alu)
            if i%2==1:
                out.box(mix(p,end,.71),across,.193,.151,ceiling-.173,ceiling-.141,m.lintel)
            s=local(az,q+.44,11.9*u)
            out.box(s,across,.237,.341,datum,datum+.059,m.lamp)
            if i in (2,6,10,14):
                rig.spot('Entrance uplight',at(s,datum+.25),
                         at(local(az,q-.63,11.9*u),ceiling-.15),59.,(1.,.763,.5),37.)
        for (p,a),(q,b) in zip(stations,stations[1:]):
            out.face(m.entry,at(p,ceiling),at(a,ceiling+.164),
                     at(b,ceiling+.164),at(q,ceiling))
            out.beam(a,b,ceiling-.046,ceiling+.263,.185,m.steel)
            out.beam(a,b,ceiling-.081,ceiling-.046,.214,m.lintel)
        # Inner lobby light box with distinct returns and supports.
        for i in range(10):
            p=local(az,rr-3.54,-9.8+i*1.96)
            q=local(az,rr-3.54,-9.8+(i+1)*1.96)
            out.beam(p,q,datum+.15,ceiling-.19,.20,m.room[2][3])
            out.box(q,across,.101,.212,datum,ceiling,m.bronze)
            for k in range(5):
                out.beam(p,q,ceiling-.41*k-.55,ceiling-.41*k-.49,.268,m.bronze)
        # Above-grade lobbies have a platform under the projecting edge.
        if datum>0:
            a,b=stations[0][1],stations[-1][1]
            out.prism([local(az,rr-7.,-12.),a,b,local(az,rr-7.,12.)],
                      0.,datum,m.podium,m.deck)


def footing(rig):
    ring=[p for a,b in edges(list(PLINTH)) for p in sample([a,b],1.492)]
    out=Facets(rig,'BK · lower lobby, pavilions and canopy')
    m=rig.m
    out.prism(ring,-.094,.183,m.podium,m.deck)
    for i,(a,b) in enumerate(edges(ring)):
        n=cw(unit(minus(b,a)))
        t=ccw(n)
        out.box(shift(a,n,.018),t,.129,.31,.146,22.,m.alu)
        if i%4==1:
            out.box(shift(a,n,-.59),t,.504,.68,.0,21.97,m.podium)
    for j,(low,high) in enumerate(((.183,5.76),(5.76,10.),(10.,15.94),(15.94,22.))):
        curtain(rig,out,ring,low,high,-40-j,-3)
    second=trunk(-2)
    terrace(rig,out,ring,second,22.,-3)
    porticos(rig,out)
    out.finish()
    for k,lower,upper,n in ((-2,22.,30.,2),(-1,30.,37.40,2)):
        ring=trunk(k)
        out=Facets(rig,'BK · upper podium %s'%abs(k))
        for j in range(len(ring)):
            fin(rig,out,ring,j,lower,upper,k)
        for j in range(n):
            step=(upper-lower)/n
            curtain(rig,out,ring,lower+step*j,lower+step*(j+1),-12+j,k)
        terrace(rig,out,ring,trunk(k+1),upper,k)
        out.finish()


def buttress(rig):
    """Close views through the perimeter with the central hexagon,
    corridor walls and the transverse webs under the receding prows.
    Approximated internal shell. No full slab or MEP survey available.
    """
    m=rig.m
    core=Facets(rig,'BK · buttressed core and corridor walls')
    for lo,hi,r in ((0.,Z[12],11.21),(Z[12],Z[15],8.4),(Z[15],Z[16],6.29)):
        core.prism([mul(bearing(6.-60.*i),r) for i in range(6)],lo,hi,m.concrete)
    for i,az in enumerate(AXES):
        for k in range(5):
            sta,width=SCALLOPS[k]
            finish=Z[12] if k==0 else Z[1+3*(4-k)+i]
            thick=.58 if k<3 else .43
            if k:
                depart=SCALLOPS[k-1][0]-.24
                for side in (-1.,1.):
                    core.beam(local(az,depart,1.75*side),local(az,sta,1.75*side),
                              .03,finish-.16,thick,m.concrete)
            for side in (-1.,1.):
                x=sta-.28
                core.beam(local(az,x,1.67*side),local(az,x,(width-2.91)*side),
                          .03,finish-.16,thick,m.concrete)
    core.finish()


def steelwork(rig):
    m=rig.m
    frame=Facets(rig,'BK · transition bracing and lift tube')
    for i in range(16,27):
        ring=trunk(i)
        lo,hi=Z[i],Z[i+1]
        r=min(hypot(*p) for p in ring)*.66
        n=max(1,round((hi-lo)/6.4))
        if r>1.4:
            points=[mul(bearing(6.+60*k),r) for k in range(6)]
            for j,(a,b) in enumerate(edges(points)):
                frame.box(a,unit(a),.25,.28,lo,hi,m.dark)
                for k in range(n):
                    z0,z1=lo+(hi-lo)*k/n,lo+(hi-lo)*(k+1)/n
                    frame.beam(a,b,z0,z0+.18,.22,m.alu)
                    if (k+j)%2:
                        frame.longbar(at(a,z0),at(b,z1),.203,m.dark)
                    else:
                        frame.longbar(at(a,z1),at(b,z0),.203,m.dark)
    frame.tube((0.,0.),1.06,694.,Z[27],m.dark,32)
    frame.finish()


def pinnacle(rig):
    m=rig.m
    out=Facets(rig,'BK · stepped needle, crown and aviation markers')
    for k,(r,n) in enumerate(((1.05,42),(.75,36),(.675,32),(.60,32))):
        lo=Z[27+k]
        hi=Z[28+k]
        if k==3:
            hi=827.11
        out.tube((0.,0.),r,lo,hi,m.shaft,n)
        out.tube((0.,0.),r+.055,lo,lo+.089,m.steel,n)
        sections=max(1,round((hi-lo)/3.2))
        for j in range(1,sections):
            zh=lo+(hi-lo)*j/sections
            out.tube((0.,0.),r+.021,zh-.023,zh+.023,m.dark,n)
        for az in AXES:
            a=bearing(az)
            tip=mul(a,r)
            u=ccw(a)
            d=.18 if k==0 else .103 if k==1 else .067
            contour=[shift(tip,u,-.038,a,-.021),shift(tip,u,-.021,a,d),
                     shift(tip,u,.021,a,d),shift(tip,u,.038,a,-.021)]
            out.prism(contour,lo,hi,m.steel)
        # Flush access panels interrupt the steel at the joint lines.
        a=bearing(126.)
        out.box(mul(a,r+.007),ccw(a),.423,.035,lo+.18,lo+1.098,m.dark)
        out.box(mul(a,r+.027),ccw(a),.366,.021,lo+.23,lo+1.074,m.crown)
        if k in (0,2):
            for az in (6.,126.,246.):
                p=mul(bearing(az),r+.146)
                out.tube(p,.122,lo+.062,lo+.23,m.nav,10)
    # Hatch, 1.5 m service deck, safety rail and the terminal mast.
    out.tube((0.,0.),.749,827.08,827.17,m.steel,40)
    out.tube((0.,0.),.45,827.17,827.219,m.dark,24)
    ring=[mul(bearing(6.+i*30.),.719) for i in range(12)]
    for a,b in edges(ring):
        out.tube(a,.019,827.17,828.,m.steel,8)
        out.beam(a,b,827.964,828.,.041,m.bright)
        out.beam(a,b,827.59,827.617,.031,m.steel)
    out.tube((0.,0.),.129,827.215,828.0,m.alu,16)
    out.tube((0.,0.),.061,828.,829.46,m.crown,12)
    out.tube((0.,0.),.029,829.46,HEAD,m.crown,8)
    for k,a in enumerate(ring[::4]):
        out.tube(a,.092,827.834,827.957,m.nav,10)
    # Down-set beacons at the changes of section. No invented illuminated
    # rod above the actual height. Their size in a wide view is uncertain.
    for az in (6.,126.,246.):
        p=mul(bearing(az),.589)
        out.tube(p,.104,827.19,827.288,m.spark,10)
        p=mul(bearing(az),1.503)
        out.box(p,bearing(az),.264,.375,Z[27],Z[27]+.175,m.steel)
        out.box(p,bearing(az),.183,.299,Z[27]+.175,Z[27]+.215,m.lamp)
        rig.spot('Mast',at(p,Z[27]+.36),at(mul(bearing(az),.68),Z[27]+17.),
                 273.,(.912,.947,1.),13.5)
    out.finish()


class Tower:
    def __init__(self):
        self.collection=bpy.data.collections.new('Burj Khalifa | private spatial study')
        bpy.context.scene.collection.children.link(self.collection)
        self.root=bpy.data.objects.new('BK | ENU 25.197220 55.274155',None)
        self.collection.objects.link(self.root)
        self.root.empty_display_type='PLAIN_AXES'
        self.root.empty_display_size=4.
        self.root['source']='Gulf.md, Burj3.md, Burj4.md, Burj5.md. Map registration © OpenStreetMap contributors, ODbL.'
        self.root['architectural_height_m']=828.
        self.root['terminal_tip_m']=HEAD
        self.root['tower_datum_m']=DATUM
        self.root['media_station_m']=list(STA)
        self.root['tier_starts_m']=list(Z[:-1])
        self.arch=[]
        self.lights=[]
        self.palette=[]
        self.stations={}
        self.lanes=[0]*8
        self.angles={}
        self.vertices=0
        self.polygons=0
        self.fins=0
        self.carrier=0.
        self.lit=0
        self.levels=[0]*17
        self.facing={}
        self.bounds=[1000.,-1000.]
        self.panes=0
        self.panels=0
        self.grilles=0
        self.blades=0
        self.windscreens=0
        self.suites=0
        self.windows=0
        self.cassettes=0
        self.edge_m=0.
        self.banks=[]
        self.rng=Random(940718)
        self.m=Finishes(self)

    def spot(self,name,pos,target,power,colour,deg):
        if (Vector(target)-Vector(pos)).length<.05:
            return
        d=bpy.data.lights.new('BK | '+name,'SPOT')
        d.energy=0.
        d.color=colour
        d.spot_size=radians(deg)
        d.spot_blend=.87
        d.shadow_soft_size=.145 if power<100. else .214
        lamp=bpy.data.objects.new('BK | '+name,d)
        self.collection.objects.link(lamp)
        lamp.parent=self.root
        lamp.location=pos
        lamp.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        self.arch.append((d,'energy',power))

    def raise_tier(self,i):
        ring=trunk(i)
        following=trunk(i+1) if i<26 else [mul(bearing(j*15.),1.05) for j in range(24)]
        out=Facets(self,'BK · tier %02d | %.1f–%.1f m'%(i,Z[i],Z[i+1]))
        for k in range(len(ring)):
            fin(self,out,ring,k,Z[i],Z[i+1],i)
        jacket(self,out,ring,i)
        terrace(self,out,ring,following,Z[i+1],i)
        body=out.finish()
        body['tier']=i
        body['base_m']=Z[i]
        body['terrace_m']=Z[i+1]
        body['plan_vertices']=len(ring)
        return body


def build():
    """Build one tower in a fresh verified cloud Blender scene and return
    its parent Empty. The default is evening architectural light, media off.
    No change of camera, unit scale, world, renderer, exposure or timeline.
    An active camera beyond 830 m needs a suitable far clip. See Gulf.md.
    """
    global _CURRENT
    _cloud()
    if 'BK | ENU 25.197220 55.274155' in bpy.context.scene.objects:
        raise RuntimeError('Gulf assembly already present. Use a fresh scene.')
    rig=Tower()
    footing(rig)
    buttress(rig)
    for i in range(27):
        rig.raise_tier(i)
    steelwork(rig)
    pinnacle(rig)
    if not rig.lit:
        raise RuntimeError('No eligible display apertures at this station.')
    root=rig.root
    root['panel_bays']=rig.panels
    root['vision_units']=rig.panes
    root['metal_cassettes']=rig.cassettes
    root['formed_upper_edge_m']=rig.edge_m
    root['louvre_zones_m']=str(rig.banks)
    root['grille_bays']=rig.grilles
    root['recessed_blades']=rig.blades
    root['windscreen_bays']=rig.windscreens
    root['lit_suites_above_podium']=rig.suites
    root['lit_bays_above_podium']=rig.windows
    root['fin_courses']=rig.fins
    root['carrier_m']=rig.carrier
    root['active_aperture_count']=rig.lit
    root['aperture_faces']=3*rig.lit
    root['core_drives_1_to_16']=rig.levels[1:]
    root['column_contrast']=COLUMN_CONTRAST
    root['core_column_histogram']=rig.lanes
    root['active_height_m']=list(rig.bounds)
    root['carrier_aim_counts']=str(rig.angles)
    root['mesh_vertices']=rig.vertices
    root['mesh_faces']=rig.polygons
    _CURRENT=rig
    illuminate(active=False)
    print('GULF BUILD',dict((k,v.to_list() if hasattr(v,'to_list') else v)
                            for k,v in root.items()),flush=True)
    return root


def illuminate(time=0.,dimming=1.,night=1.,active=True):
    """Change only the lights on this assembly. Call after build().

    time is seconds within the held Nine, supplied by the caller after
    setting the exposure. It drives a restrained rise of warm light on
    existing emitters and never changes the numeral, pose or camera.
    dimming sets the media multiplier in [0, 1]. active=False extinguishes
    the addressable strips. night independently sets architectural lights,
    rooms and beacon intensity in [0, 1]. Day inspection uses
    illuminate(active=False,night=0.). No keyframes are installed.
    """
    _cloud()
    if _CURRENT is None:
        raise RuntimeError('Call build before illuminate')
    rig=_CURRENT
    night=norm(float(night))
    drive=norm(float(dimming)) if active else 0.
    phase=norm(float(time))
    for owner,prop,factor in rig.arch:
        setattr(owner,prop,factor*night)
    for socket,bank,grade in rig.lights:
        # The light occupies a small fraction of a panel. These are
        # uncalibrated scene-linear source values, before lens and grade.
        lift=max(0.,1.-abs(bank-(1.+9.*phase))/3.)
        socket.default_value=NINE_DRIVE*drive*(.959+.081*lift)*178.*(grade/16.)**1.42
    for mix,bank,base,high in rig.palette:
        mix.inputs[1].default_value=base
        mix.inputs[2].default_value=high
    rig.root['night']=night
    rig.root['display_drive']=drive
    return rig.root


