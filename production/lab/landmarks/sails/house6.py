"""Bennelong Point. Private 99c. Compare the east face against the 2024
Pinchgut view, DXR's 2023 view and Arup 1973 figs. 20, 26, 28 and 3 (glazing).
Derived from house5 for the sydneyvault01 comparison. See House 5.md.
Retain all nominal surveyed points. Repair the longitudinal panel gaps,
taper the central supports, seat the sills, model the recessed restaurant
and light the foyer in galleries. Interior details remain estimates.
Spherical roofs and rib grids are procedural. No image planes, image textures
or backdrops. Coordinates in metres ENU. See Local survey.md for accuracy.
"""
from pathlib import Path
import os,sys
if sys.platform!='linux' or os.environ.get('NY27_PROVIDER')!='Voyager' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not Path('/dev/nvidiactl').exists():raise SystemExit('Requires cloud GPU')
import json
import bpy
import studio as st
from mathutils import Vector as V
from math import *
import numpy as np
import random
from datum2 import shapes, R, HALF, PITCH

def hall(tip,bearing):
    a=radians(bearing)
    i=V((cos(a),-sin(a),0.))
    j=V((-sin(a),-cos(a),0.))
    k=V((0.,0.,1.))
    tip=V((*tip,0.))
    def proj(x,y=None,z=None):
        if y is None:x,y,z=x
        return tip+i*float(x)+j*float(y)+k*float(z)
    return proj
A=hall((-27.36,50.97),2.14)
B=hall((40.19,30.31),24.37)
# The smaller restaurant on the west edge of the podium, not another hall.
C=hall((-52.44,-63.02),12.87)
M={'A':A,'B':B,'C':C}
O=hall((-34.28,-134.5),13.26)

def half(x,sign):
    return V((x[0]*sign,x[1],x[2]))
def mix(a,b,f):return a+(b-a)*f
def up(a,z):return V((a[0],a[1],z))
def lift(p,h):return p+V((0,0,h))
class Batch:
    def __init__(self,label):
        self.label=label
        self.v=[]
        self.f=[]
        self.m=[]
        self.s=[]
        self.slots=[]
        self.ids={}
    def face(self,m,pts,smooth=False,flip=False):
        name=m.name
        if name not in self.ids:
            self.ids[name]=len(self.slots)
            self.slots.append(m)
        k=len(self.v)
        self.v.extend(tuple(a) for a in pts)
        self.m.append(self.ids[name])
        self.s.append(smooth)
        q=tuple(range(k,len(self.v)))
        self.f.append(q[::-1] if flip else q)
    def strip(self,m,a,b,flip=False):
        for p,q,r,s in zip(a,a[1:],b,b[1:]):
            self.face(m,[p,q,s,r],False,flip)
    def solid(self,m,plan,floor,top,edge=None):
        a,b=([up(p,h) for p in plan] for h in (floor,top))
        self.face(m,a,flip=True)
        self.face(m,b)
        self.strip(edge or m,a+[a[0]],b+[b[0]])
    def box(self,m,p,w,d,h,bearing=0):
        form=hall(tuple(p)[:2],bearing)
        self.solid(m,[form(i*w*.5,j*d*.5,0) for i,j in [(-1,1),(1,1),(1,-1),(-1,-1)]],p.z-h*.5,p.z+h*.5)
    def rod(self,m,a,b,w,d=None):
        if (b-a).length<1e-6:return
        n=(b-a).normalized()
        u=n.cross(V((0,0,1)) if abs(n.z)<.98 else V((1,0,0))).normalized()
        v=n.cross(u)
        corners=[u*x*w*.5+v*y*(w if d==None else d)*.5 for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        s,t=([p+x for x in corners] for p in (a,b))
        self.strip(m,s+[s[0]],t+[t[0]])
        self.face(m,s,flip=True)
        self.face(m,t)
    def ridge(self,m,path,w,d=None):
        for a,b in zip(path,path[1:]):self.rod(m,a,b,w,d)
    def finish(self,centre=None):
        if not self.f:return None
        ob=st.mesh(self.label,self.v,self.f,self.slots,smooth=centre is not None)
        ob.data.polygons.foreach_set('material_index',np.array(self.m,dtype=np.int32))
        if centre is not None:
            # Faces belonging to different lid materials have independent
            # vertices. Use their actual sphere normals through the joint.
            normals=[tuple((V(v)-centre).normalized()) for v in self.v]
            ob.data.normals_split_custom_set_from_vertices(normals)
        ob.data.update()
        self.v.clear();self.f.clear();self.s.clear();self.m.clear()
        return ob

Z=V((0.,0.,1.))
BEARING={'A':2.14,'B':24.37,'C':12.87}
def unitx(tr):
    return tr(1.,0.,0.)-tr(0.,0.,0.)
def unity(tr):
    return tr(0.,1.,0.)-tr(0.,0.,0.)
def clipped(t):
    return max(0.,min(t,1.))
def seq(n):
    return [i/n for i in range(n+1)]
def palette():
    global granite,flush,jamb,patina,cavity,soffit,birch,pool,silk,grout
    global tile,tile2,tile3,cream,sand,tarana,black,iron,gold,shade,glazing,back,glasslit,spill,spots,tilejoint,arc,concrete
    tile=st.pbr('Glazed cream white','E8E4D9',.372,.008,bump=(8.33,.151,.0019),noise=(.55,'DEDAD1','F6F4EB'),coat=.145)
    tile2=st.pbr('Matt biscuit border','D5D0C3',.539,.009,bump=(12,.062,.0013),coat=.03)
    tile3=st.pbr('Winter white glazed','E2DED5',.369,.011,bump=(8.33,.12,.002),coat=.19)
    cream=st.pbr('Cast roof arris','D9D1C0',.57,noise=(1.47,'BBB6AD','E4DED4'))
    concrete=st.pbr('Underside of rib','9D998C',.79,noise=(2.2,'90857E','CCC0B6'))
    tilejoint=st.pbr('Tile lid seam','615952',.75)
    sand=st.pbr('Aggregate returns','B79888',.68,noise=(1.61,'937769','D8BFB2'))
    tarana=st.pbr('Sawn Tarana aggregate','B89F93',.607,noise=(.78,'9A7D6E','DABCB1'),bump=(12,.141,.0021))
    black=st.pbr('Inside the halls','271E1A',.73)
    shade=st.pbr('Bronze sun breaker','5F4735',.328,.64)
    iron=st.pbr('Worn glazing spars','34281E',.263,.714)
    gold=st.pbr('Lobby brass','BD9663',.243,.58)
    back=st.pbr('Brush box panels','966039',.58,bump=(1.95,.088,.028))
    # Thin tinted pane with angle-dependent reflection.
    # The tinted transparent lobe carries the view of the gallery.
    # A single neutral highlight carries both surfaces' Fresnel response.
    glazing=st.pbr('Demi topaze laminate','E2E5E7',.107,1.)
    g=glazing.node_tree
    n=g.nodes.new
    lk=g.links.new
    emit=n("ShaderNodeBsdfTransparent")
    emit.inputs[0].default_value=(.789,.665,.532,1.)
    # Air on both sides of a thin laminate. Drive the dielectric reflection
    # by the absolute angle to the sheet, including rays from the rooms.
    geom=n("ShaderNodeNewGeometry")
    dot=n("ShaderNodeVectorMath")
    dot.operation='DOT_PRODUCT'
    lk(geom.outputs['Incoming'],dot.inputs[0])
    lk(geom.outputs['Normal'],dot.inputs[1])
    def op(kind,x,y=0.):
        node=n("ShaderNodeMath")
        node.operation=kind
        lk(x,node.inputs[0])
        node.inputs[1].default_value=y
        return node.outputs[0]
    cosi=op('ABSOLUTE',dot.outputs['Value'])
    edge=op('ADD',op('MULTIPLY',cosi,-1.),1.)
    fac=op('POWER',edge,5.)
    add=n("ShaderNodeMath")
    add.operation='MULTIPLY_ADD'
    add.inputs[1].default_value=.906
    add.inputs[2].default_value=.078
    blend=n('ShaderNodeMixShader')
    lk(fac,add.inputs[0])
    lk(add.outputs[0],blend.inputs[0]);lk(emit.outputs[0],blend.inputs[1])
    lk(g.nodes['Principled BSDF'].outputs[0],blend.inputs[2])
    lk(blend.outputs[0],g.nodes['Material Output'].inputs[0])
    glasslit=[st.pbr('Distant amber interior','FFC175',.53,.06,glow=s) for s in (.13,.195,.287,.485,.71,1.41)]
    spill=st.emission('Inside the foyer','FFCC91',4.61)[0]
    spots=st.emission('Bulbs on the water','FFDDAC',42.72)[0]
    arc=st.emission('White on the return','EBF6FF',5.84)[0]
    # The long course carries common weathering across the sawn pieces.
    # Use a stone-coloured joint here. The ceramic joint belongs overhead.
    granite=[st.pbr('Tarana panel '+str(i),c,.617+.007*i,
                  bump=(7.45,.111,.0015),noise=(.235,'AF9085',c))
             for i,c in enumerate(('CFB3A5','D1B2A5','CFB2A6','D0B4A7','CFB1A5','CBAFA2'))]
    grout=st.pbr('Dry stone joint','977B70',.788,noise=(.91,'806F65','AF9488'))
    flush=st.pbr('Edge cap','CEC3B3',.481,.19)
    jamb=st.pbr('Graphite bronze rail','514C49',.321,.656)
    patina=st.pbr('Weathered bronze blades','433D39',.461,.521)
    cavity=st.pbr('Dark bronze lining','231F1F',.462,.14)
    soffit=st.pbr('Pale soffit boards','D6C8B9',.601)
    birch=st.pbr('Warm return panels','B47B4E',.56,noise=(.52,'774B2F','D09963'))
    pool=st.emission('Recessed foyer lamps','FFDCA1',7.21)[0]
    silk=st.emission('Frosted interior strip','FFE1B1',2.18)[0]
    for item in [pool,silk,spill,spots,arc]+glasslit:
        if hasattr(item,'cycles'):item.cycles.emission_sampling='NONE'

def vault(D,s,details=True):
    tr=M[D.name[0]]
    def at(q,v,l=0):
        return tr(half(D.pos(q,v,l),s))
    name='West ' if s==-1 else 'East '
    tag=name+D.name
    qtop=Batch('Outer skin '+tag)
    q=Batch('Ribs and soffit '+tag)
    rng=random.Random('lids '+D.name+str(s))
    bounds=[0.]+[D.offset+(i+.5)*PITCH for i in range(D.count-1)]+[D.alpha]
    def face_norm(m,a,b,c,d):
        qtop.face(m,[a,b,c,d],flip=s>0)
    for index,(a,b) in enumerate(zip(bounds,bounds[1:])):
        t=[a, a+(b-a)*.078, (a+b)*.5, b-(b-a)*.078, b]
        end=[D.end(x) for x in t]
        widths=[sin(e)*R*(b-a) for e in end]
        runs=[R*e-D.measure for e in end]
        num=max(7,int(round(runs[2]/2.273)))
        def lid(j,pad,off):
            f=j/num
            curve=min(1.,f*4.,(1.-f)*4.)
            depth=.324*widths[2]*curve*(.14+.86*f)
            # The chevron points toward each springing. Sidelines stay radial.
            return [at(a+(x-a)*.990+(b-a)*.005, f+(pad-depth*w)/r,off)
                    for x,r,w in zip(t,runs,[0,.156,1.,.156,0])]
        # Carry both edges of each lid into a returned ceramic course.
        # The underside extends behind the same joints across the fan.
        prev=None
        paths=[[],[]]
        for j in range(num):
            o=rng.uniform(-.002,.002)
            bot=lid(j,.015 if j else 0.,o)
            middle=lid(j+.5,0.,o)
            top=lid(j+1,-.015 if j<num-1 else 0.,o)
            glaze=tile if rng.random()<.915 else tile3
            for u,v in ((bot,middle),(middle,top)):
                for i in range(4):
                    face_norm(tile2 if i in (0,3) else glaze,u[i],u[i+1],v[i+1],v[i])
            if prev is not None:qtop.strip(tilejoint,prev,bot,flip=s>0)
            for k in (0,-1):
                paths[k].extend([bot[k],middle[k],top[k]])
            prev=top
        centre=tr(half(D.ctr,s))
        for path in paths:
            q.strip(tilejoint,path,[p-(p-centre).normalized()*.164 for p in path])
        # Side edges abrade gently, inside webs converge on the springing.
        nsub=32
        base=[[at(x,j/nsub,-.085) for j in range(nsub+1)] for x in (a,b)]
        q.strip(tilejoint,*base)
        web=[at((a+b)*.5,j/nsub,-.58-.92*j/nsub) for j in range(nsub+1)]
        q.strip(concrete,base[0],web)
        q.strip(concrete,web,base[1])
        if details:
            q.ridge(cream,web,.111,.248)
            q.ridge(tilejoint,[at(a,j/num,-.018) for j in range(num+1)],.033,.042)
    # End arch has visible thickness and a stepped inset to the glazing.
    for t in [0.,D.alpha]:
        # Thickened arch, six independent nested returns before the shadow
        # line at the glazing. At a profile break the ceramic lip catches
        # the exterior lights, the soffit remains behind it.
        lines=[]
        sg=1. if t==0. else -1.
        for pos,depth,mat in [(0.,.0,tile),(-.042,-.221,tile2),(.069,-.27,tilejoint),
                (.11,-.561,cream),(.248,-.621,concrete),(.366,-.66,iron),(.468,-1.25,concrete),(.795,-1.419,shade)]:
            lane=[at(t,j/64,depth*(.786+.361*j/64))+tr(0.,sg*pos,-.083*pos)-tr(0.,0.,0.) for j in range(65)]
            if lines:q.strip(mat,lines[-1],lane)
            lines.append(lane)
        q.ridge(cream,lines[0],.102,.138)
        q.ridge(tilejoint,lines[2],.041,.051)
        q.ridge(shade,lines[5],.078,.062)
        if sg>0 and D.name[0]!='C':
            q.ridge(tile2,lines[6],.153,.194)
            for j in range(7,64,3):
                q.rod(shade,lines[6][j],lines[7][j],.11,.074)
                q.rod(cream,lines[0][j],lines[2][j],.077,.06)
    # The rib fan lands in a narrowing precast shoe, not a free edge.
    footline=[at(D.alpha*u,0.) for u in seq(12)]
    endline=[up(mix(p,tr(s*D.foot[0],*D.foot[1:]),.24),D.foot[2]-.62) for p in footline]
    q.strip(concrete,footline,endline)
    q.ridge(tilejoint,endline,.081,.067)
    q.strip(concrete,endline,[p-unitx(tr)*s*1.18 for p in endline])
    qtop.finish(centre)
    q.finish()
def apex(D):
    tr=M[D.name[0]]
    east=[D.pos(D.alpha*i/48,1) for i in range(49)]
    p=Batch('Stitched crown '+D.name)
    bands=[[tr(x,u[1],u[2]+lift) for u in east] for x,lift in [(-.618,-.048),(-.51,.014),(0,.09),(.51,.014),(.618,-.048)]]
    for v,w in zip(bands,bands[1:]):p.strip(tile,v,w)
    lower=[[lift(i,-1.64) for i in vs] for vs in (bands[0],bands[-1])]
    for k,b in enumerate([0,-1]):
        p.strip(cream,lower[k],bands[b])
        p.ridge(cream,bands[b],.112,.103)
        p.rod(concrete,lift(lower[0][b],.73),lift(lower[1][b],.73),.64,1.42)
    p.strip(concrete,*lower)
    # Small centre caps close the ends of the hollow box beam.
    for k in (0,-1):
        p.face(cream,[u[k] for u in bands]+[lower[1][k],lower[0][k]])
    # The fine interrupted ridge line is visible on both eastern controls.
    sp=[lift(x,.128) for x in bands[2]]
    p.ridge(jamb,sp,.032,.029)
    for k in range(0,len(sp),3):
        p.rod(jamb,bands[2][k],sp[k],.027)
    p.finish()


def spherical_panel(peak,a,b):
    """Patch on a 75 m sphere through three estimated side-shell corners.
    Rays from an interior point slightly displaced off centre cut oblique
    planes through the edges. Each edge then follows a small circle.
    """
    e=(b-a).normalized()
    n=e.cross(peak-a).normalized()
    if n.x+.34*n.z<0.:n=-n
    g=n.cross(e)
    m=(b-a).length*.5
    y=(peak-a).dot(g)
    p=a+m*e+g*((peak-a).length_squared-2.*m*(peak-a).dot(e))/(2.*y)
    radius2=R*R-(p-a).length_squared
    if radius2<=0.:raise ValueError('Side-shell corners outside nominal sphere')
    centre=p-n*sqrt(radius2)
    offset=n*17.5
    eye=centre+offset
    def position(u,v):
        if v>=1.:return peak
        ray=(mix(mix(a,b,u),peak,v)-eye).normalized()
        l=offset.dot(ray)
        return eye+ray*(sqrt(R*R-offset.length_squared+l*l)-l)
    return position

def tile_triangle(q,place,peak,a,b):
    """Arup Fig 28. Staggered tile lids and slender joining arches."""
    f=spherical_panel(peak,a,b)
    rows=max(4,round((peak-mix(a,b,.5)).length/2.28))
    nu=14
    us=seq(nu)
    # Keep the two margins and the centre band on the same seam.
    def courses(t):
        row=[]
        for u in us:
            deviation=.027*min(1.,min(t,1.-t)*5.)*max(0.,1.-abs((u-.37)/.29))
            row.append(place(f(u,t-deviation)))
        return row
    last=None
    for k in range(rows*2+1):
        v=k/(rows*2)
        line=courses(v)
        if last is not None:
            if k==rows*2:
                for i in range(nu):
                    q.face(tile,[last[i],last[i+1],line[i]])
            else:
                q.strip(tile3 if (k-1)//2%7==2 else tile,last,line)
        if k==0:
            lip=line
        if k%2==0 and 0<k<rows*2:
            q.ridge(tilejoint,line,.022,.026)
        if k%2==0 and k>0 and k<rows*1.52:
            q.rod(tilejoint,low[4 if k%4 else 7],line[7 if k%4 else 4],.023,.023)
        if k%2==0:low=line
        last=line
    return f,lip

def warped_arch(q,place,src,dst,span):
    # A ruled closure between a meridian of the fan and the side shell.
    n=max(8,round(span/2.28))*2
    a=[place(src(t)) for t in seq(n)]
    b=[place(dst(t)) for t in seq(n)]
    underside=[lift(x,-.293) for x in b]
    q.strip(tile2,a,b)
    q.strip(concrete,b,underside)
    q.ridge(cream,b,.071,.069)
    q.ridge(tilejoint,a,.042,.058)
    for i in range(2,n,2):q.rod(tilejoint,a[i],b[i],.019,.022)

def side_windows(q,tr,s,roof,ground,rng):
    """Two planes of glass below D5–8. See DXR and the eastern elevation."""
    outward=unitx(tr)*s
    # The soffit and projecting low sill flank a real opening. The
    # warm rear wall and handrail are visible through two rows of panes.
    # The landing returns to the interior at every change of the sill.
    # Carry the projecting stone course down to a continuous shadow joint.
    nose=[p+outward*.328 for p in ground]
    rear=[p-outward*3.86 for p in ground]
    for edge in (nose,rear):
        q.strip(tarana,[lift(p,-.492) for p in edge],[lift(p,-.021) for p in edge])
    q.strip(tarana,[lift(p,-.021) for p in nose],[lift(p,-.021) for p in rear])
    q.strip(concrete,[lift(p,-.492) for p in nose],[lift(p,-.492) for p in rear])
    q.ridge(grout,[lift(p,-.362) for p in nose],.061,.046)
    q.ridge(flush,[lift(p,-.048) for p in nose],.075,.068)
    for k in (0,-1):
        q.rod(sand,lift(nose[k],-.261),lift(rear[k],-.261),.644,.512)
    change=0
    last=None
    for i,p in enumerate(roof):
        base=ground[i]
        sill=base+outward*.145
        head=lift(p,-.186)-outward*.33
        if head.z<sill.z+.101:head=up(head,sill.z+.101)
        transom=mix(sill,head,.413)+outward*.238
        foot=sill-outward*.69
        column=[foot,transom,head]
        high=up(p-outward*3.127,head.z+.36)
        low=up(high,sill.z-.22)
        if last:
            prev,lip,u,v,lo=last
            q.strip(glazing,prev,column)
            q.strip(soffit,[lip,p],[u,high])
            q.strip(cream,[lip,p],[prev[2],head])
            q.face(tarana,[lo,sill,foot,prev[0]])
            q.rod(flush,lip,p,.177,.236)
            q.rod(jamb,prev[2],head,.149,.154)
            q.rod(jamb,prev[1],transom,.141,.148)
            q.rod(flush,lift(prev[1],.078),lift(transom,.078),.063,.038)
            q.rod(shade,prev[0],foot,.103,.102)
            if i>change:
                lining=rng.choice([birch,birch,back,glasslit[0],glasslit[1]])
                change=i+rng.randrange(3,7)
            q.face(lining,[u,high,low,v])
            q.rod(sand,up(u,low.z+.121),up(high,low.z+.121),1.42,.221)
            if min(high.z-v.z,u.z-v.z)>1.34 and lining in glasslit:
                q.rod(silk,lift(u,-.343),lift(high,-.343),.135,.076)
            if i%3==0 and head.z-sill.z>1.26:
                q.rod(gold,u+outward*.611,v+outward*.611,.171,.214)
        if i%2==0:
            q.ridge(jamb,column,.063,.091)
        q.rod(iron,head,mix(head,high,.51),.075,.103)
        last=column,p,high,low,sill
    for k in [0,-1]:
        q.rod(concrete,ground[k],roof[k],.67,.71)
    q.ridge(iron,[lift(p,.093) for p in ground],.117,.105)
    q.ridge(tarana,[lift(p,-.117) for p in ground],.467,.213)

def side(d,f,s):
    # Work first on the unmirrored positive half of each hall.
    tr=M[d.name[0]]
    q=Batch('Tiled side shells and window '+d.name+' '+str(s))
    rng=random.Random('Wing '+d.name+str(s))
    is_a=d.name[0]=='A'
    is_c=d.name[0]=='C'
    sc=1. if is_a else .775 if not is_c else .55
    paired=d.tip1==f.tip0
    def place(p):
        return tr(s*p.x,p.y,p.z)
    def front(t):
        return V(d.pos(d.alpha,t))
    def rear(t):
        return V(f.pos(0.,t))
    # This is the point shared by the tile flank, the top of the side
    # triangle, and either the next main fan or a two-rib louvre shell.
    peak=front(1.)
    floorz=9.14 if is_c else 12.8
    h0=max(floorz,d.foot[2])
    h1=max(floorz,f.foot[2])
    p0=front(.0)
    p1=rear(.0)
    if paired:
        # The large side opening has two sloping heads which descend to
        # a central strut, the two wings share a crown and an inside hip.
        t0=.291 if is_a else .314
        t1=.273 if is_a else .285
        if is_c:t0,t1=.273,.273
        l=front(t0)+V((-.16,1.427*sc,-.097))
        r=rear(t1)+V((-.16,-1.427*sc,-.097))
        cen=mix(l,r,.5)
        cen.y=d.tip1[0]
        cen.z=floorz+(4.07 if is_a else 3.17 if not is_c else 2.32)
        cen.x+=.613*sc
        ex=V((.05,.425*sc,.012))
        wing0,lo0=tile_triangle(q,place,peak,l,cen-ex)
        wing1,lo1=tile_triangle(q,place,peak,cen+ex,r)
        warped_arch(q,place,lambda t:wing0(1.,t),lambda t:wing1(.0,t),(cen-peak).length)
        warped_arch(q,place,lambda t:front(t0+(1.-t0)*t),lambda t:wing0(0.,t),(peak-l).length)
        warped_arch(q,place,lambda t:rear(t1+(1.-t1)*t),lambda t:wing1(1.,t),(peak-r).length)
        # Inclined central pier visible in the southeast photograph.
        # The head widens below the join of the two tiled triangular wings.
        foot=up(cen,floorz)+V((.392,-.371,0.))*sc
        sections=[]
        for t,w,h in ((0.,1.39,1.36),(.141,1.26,1.27),(.824,.99,1.12),(1.,1.42,1.51)):
            p=mix(foot,cen,t)
            frame=[place(p+V((x*w,y*h,0.))*sc) for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
            frame.append(frame[0])
            if sections:q.strip(concrete,sections[-1],frame)
            sections.append(frame)
        q.face(concrete,sections[0][:-1])
        q.face(cream,sections[-1][:-1])
        q.ridge(cream,sections[-1],.091,.111)
        q.rod(tarana,lift(place(foot),-.23),lift(place(foot),.081),1.78*sc,1.64*sc)
        q.rod(concrete,place(cen-ex),place(cen+ex),.57*sc,.584*sc)
        # The deep structural haunches below the arches terminate on both
        # pedestals and frame the glazed opening, without closing it in.
        for edge,t,tip in ((front,t0,l),(rear,t1,r)):
            start=edge(0.)
            outline=[place(edge(t*u)) for u in seq(9)]
            q.strip(tile2,outline,[place(mix(start,tip,u)) for u in seq(9)])
            inner=[p-unitx(tr)*s*.617*sc for p in outline]
            q.strip(concrete,outline,inner)
            leg=[place(mix(start,tip,u)) for u in seq(9)]
            q.strip(concrete,leg,[p-unitx(tr)*s*.617*sc for p in leg])
            q.rod(cream,place(start),place(tip),.436,.392)
        roof=[place(p0)]+lo0+lo1+[place(p1)]
    else:
        # C9 and C10 return from the ridge towards the big arch. The
        # old steel/bronze infill covered most of the tiled triangle.
        yk,zk,into={'A4':(34.93,43.73,.396),'B4':(24.81,35.83,.334),
                    'A3':(55.74,50.1,.239),'B3':(39.61,41.67,.221)}[d.name]
        high=V((HALF,yk,zk))
        box=p1+V((-.42,-.372*sc,.033))
        point=p1+V((-.586,.452*sc,.025))
        # The opening behind the inclined tiled sill is screened by
        # separate vertical bronze blades. It is not a glass foyer.
        def sill(u,t):
            a=mix(box,point,u)
            b=mix(peak,high,u)
            dy=b-a
            axis=dy.normalized()
            n=V((1.,0.,.48))
            n=(n-axis*axis.dot(n)).normalized()
            sag=sqrt(R*R-dy.length_squared*(t-.5)**2)-sqrt(R*R-dy.length_squared*.25)
            return mix(a,b,t)+n*sag
        t0=.205 if d.name[-1]=='4' else .161
        t1=.184 if d.name[-1]=='4' else .161
        l=front(t0)+V((-.11,1.163*sc,-.156))
        r=sill(0.,t1)+V((-.19,-1.154*sc,-.04))
        wing,lo=tile_triangle(q,place,peak,l,r)
        warped_arch(q,place,lambda t:front(t0+(1.-t0)*t),lambda t:wing(0.,t),(l-peak).length)
        warped_arch(q,place,lambda t:sill(0.,t1+(1.-t1)*t),lambda t:wing(1.,t),(r-peak).length)
        for edge,t,tip in ((front,t0,l),(lambda t:sill(0.,t),t1,r)):
            q.strip(tile2,[place(edge(t*u)) for u in seq(8)],[place(mix(edge(0.),tip,u)) for u in seq(8)])
            q.rod(cream,place(edge(0.)),place(tip),.386,.437)
        roof=[place(p0)]+lo+[place(box)]
        last=None
        n=round((high-point).length/2.28)
        for j,v in enumerate(seq(n*2)):
            row=[place(sill(i/4.,v-(.017 if i%2 else 0.)*sin(pi*v))) for i in range(5)]
            if last:
                q.strip(tile,last,row)
                q.rod(tilejoint,last[2],row[2],.048,.047)
                q.rod(cream,last[-1],row[-1],.131,.173)
            if j%2==0:q.ridge(tilejoint,row,.024,.021)
            last=row
        # Bronze infill reaches a rib several metres behind the nose.
        a0=a1=None
        for i,v in enumerate(seq(49)):
            a=place(sill(1.,v))
            b=place(V(f.pos(f.alpha*into,v,-1.03)))
            if i:
                q.strip(cavity,[a0,a],[b0,b])
                width=(a-a0).length*.28
                direction=unity(tr)*-.141+unitx(tr)*(.041*s)
                q.face(patina,[a,b,b+direction,a+direction])
                q.rod(jamb,a+direction,b+direction,min(.094,width),.061)
            a0,b0=a,b
        q.rod(concrete,place(point),place(p1),.511,.56)
        if s==1:
            for a,b,m in ((peak,high,tile2),(high,V(f.pos(f.alpha*into,1.,-1.03)),cavity)):
                q.face(m,[place(a),place(b),tr(-b.x,b.y,b.z),tr(-a.x,a.y,a.z)])
    ground=[up(p,h0+(h1-h0)*clipped((k/(len(roof)-1)-.28)/.72)) for k,p in enumerate(roof)]
    side_windows(q,tr,s,roof,ground,rng)
    q.finish()



def foyer(d):
    """North glass walls, two ruled fans below a vertical cylinder.

    A4 and B4 differ in depth, number of bays and landing height. The
    structural line is at the fourth rib. Angles and cuts are estimates.
    """
    name=d.name
    tr=M[name[0]]
    major=name=='A4'
    scale=1. if major else .756
    yaw=BEARING[name[0]]
    q=Batch('Harbour glass and northern foyer '+name)
    rng=random.Random('Demi topaze '+name)
    across=unitx(tr)
    inward=unity(tr)
    qj=3.*PITCH+d.offset
    qj=min(.342*d.alpha,qj)
    count=22 if major else 17
    zdeck=18.52 if major else 16.
    zfirst=27.53 if major else 23.55
    zlip=20.42 if major else 17.91
    # Wider pools fall across several bays. Keep luminaires behind the
    # bronze framing and inside the timber mezzanine. Each wing has its
    # own span, rather than a source directly behind every fifth pane.
    groups=({-15:(3.26,337.),-8:(3.62,419.),-1:(3.94,482.),
              8:(3.72,361.),15:(2.95,289.)} if major else
            {-12:(2.5,292.),-5:(3.14,361.),3:(3.39,447.),11:(2.76,323.)})
    run=0
    last=None
    for i in range(-count,count+1):
        t=i/count
        t2=t*t
        xsign=-1 if i<0 else 1
        t1=abs(t)
        # Each glazing bar starts at a tooth of the structural soffit.
        a=d.pos(qj,1.-t1*.976,-1.14)
        x=xsign*a[0] if i else 0.
        y=a[1]+.15
        head=tr(x,y,a[2]-.126)
        neck=tr(x,y,max(zlip+.81,min(head.z-.097,zfirst-3.78*scale*t2)))
        if neck.z>head.z:neck=lift(head,-.041)
        # A4's 54 m projecting rim makes a single arc with short,
        # inward-folding corner returns. The apron is shallow beyond
        # the central fall of glass. The V supports go down to the toe.
        lip=tr((26.72*t+.56*t**5)*scale,(.05+4.86*t2+6.12*t**14)*scale,zlip+.911*scale*t2)
        toe=tr((23.53*t+.42*t**5)*scale,(1.36+4.42*t2+7.19*t**14)*scale,zdeck+.094*t2)
        b=tr((20.07*t+1.37*t**5)*scale,(4.56+4.32*t2+4.85*t**8)*scale,
             min(neck.z-.106,zlip+scale*(1.87+.246*t2)))
        heel=lift(toe,-.112)+inward*.102
        # Frame tips and triangular rear closing panes follow this fold.
        col=[head,neck,b,lip,toe]
        q.ridge(jamb,col,.077,.106)
        q.ridge(shade,[p+inward*.138 for p in col],.102,.144)
        q.rod(cream,head,lift(head,.389),.194,.23)
        # Interrupted vertical timber panelling behind the public
        # galleries. Rake the returns in plan and include the mezzanine.
        return_depth=5.62*scale
        centre=tr(x*.932,y+return_depth,zdeck+2.95*scale)
        high=up(centre,max(head.z+.54,zdeck+2.64))
        base=up(centre,zdeck-.127)
        mid=up(centre,min(zfirst-.42,high.z-.187))
        ledge=mix(neck,mid,.53)
        light=mix(mid,neck,.23)
        light.z-=.416
        toe_in=toe+inward*(4.301*scale)-across*t**5*1.882
        if last is not None:
            prev,oh,om,ob,ol,oe,oti=last
            q.strip(glazing,prev,col)
            # The dark return begins behind the cut at the front of
            # the vault. No lamps are placed on the exterior glazing.
            q.rod(concrete,prev[0],head,.368,.451)
            q.rod(iron,prev[1],neck,.188,.192)
            q.rod(flush,lift(neck,.089),lift(prev[1],.089),.049,.04)
            q.rod(shade,prev[2],b,.113,.092)
            q.rod(jamb,prev[3],lip,.174,.161)
            q.rod(flush,lift(prev[3],.077),lift(lip,.077),.06,.048)
            q.rod(patina,prev[4],toe,.331,.273)
            q.rod(tarana,lift(prev[4],-.185),lift(toe,-.185),.267,.276)
            q.rod(cream,lift(prev[4],-.052),lift(toe,-.052),.088,.092)
            for k in (0,1,2):
                # Glazing bar on the inclined fold, finer silicone
                # joints staggered in the cylinder above it.
                n=max(1,ceil(max((prev[k+1]-prev[k]).length,(col[k+1]-col[k]).length)/3.89))
                for j in range(1,n):
                    v=(j+.153*(i%3-1))/n
                    q.rod(iron,mix(prev[k],prev[k+1],v),mix(col[k],col[k+1],v),.024,.039)
            if i%2:
                foot=lift(mix(prev[4],toe,.5),-.036)+inward*.096
                q.rod(shade,foot,prev[3],.123,.166)
                q.rod(shade,foot,lip,.123,.166)
            # Staggered lateral breaks. A solid rear wall caps the
            # foyer, with gallery lights embedded in the underside.
            if i+count>run:
                run=i+count+rng.randrange(4,9)
                lining=rng.choice([birch,back,birch])
                if abs(i)<count*.63:
                    q.rod(shade,ob,oh,.284,.48)
            q.face(lining,[oh,high,mid,om])
            q.face(birch if abs(i)>count*.44 else back,[om,mid,base,ob])
            q.face(concrete,[oh,prev[0],head,high])
            q.face(sand,[ob,base,toe,prev[4]])
            q.rod(patina,oh,ob,.124,.164)
            q.rod(shade,prev[0]+inward*.58,up(prev[0]+inward*.58,zdeck),.133,.226)
            q.rod(birch,prev[0]+inward*.59,oh,.151,.296)
            q.rod(soffit,lift(toe_in,.818),lift(oti,.818),.23,.225)
            q.rod(jamb,lift(toe_in,1.71),lift(oti,1.71),.078,.084)
            if i%2==0:q.rod(jamb,toe_in,lift(toe_in,1.741),.08,.092)
            if min(head.z,prev[0].z)>zfirst+.764:
                q.strip(soffit,[oe,ledge],[om,mid])
                q.rod(birch,oe,ledge,.451,.486)
                q.rod(gold,lift(oe,.924),lift(ledge,.924),.072,.096)
                q.rod(jamb,ledge,lift(ledge,.962),.067,.085)
                if -.73<t<-.37 or -.26<t<.41 or .54<t<.71:
                    q.rod(silk,ol,light,.157,.101)
            if i in groups:
                extent,power=groups[i]
                lamp=mix(mid,neck,.343)
                lamp.z=min(mid.z-.57,head.z-.93)
                q.box(shade,lift(lamp,.171),extent+.222,.57,.193,yaw)
                q.box(silk,lift(lamp,.052),extent,.31,.073,yaw)
                st.area('Gallery downlight '+name,lamp,mix(centre,base,.67),power*scale,
                        'FFD1A0' if i<5 else 'FFE2BD',(extent,.739))
                # Washing the brush box behind the glazing leaves the
                # gallery edge dark without exposing an array of bare bulbs.
                near=mix(toe_in,base,.317)
                near.z=min(lamp.z-.45,zdeck+2.21*scale)
                st.area('Recess behind northern apron '+name,near,
                        lift(base,1.22*scale),.298*power*scale,'FFC387',(extent,.673))
                q.box(patina,lift(near,.219),extent+.26,.582,.191,yaw)
                q.box(soffit,lift(near,.104),extent,.293,.055,yaw)
        if i in (-count,count):
            rt=[v+inward*(1.78*scale)-across*(1.09*xsign) for v in col]
            q.strip(glazing,col,rt)
            q.ridge(iron,rt,.144,.169)
            q.strip(patina,rt,[up(base,p.z) for p in rt])
            q.rod(cream,toe,head,.348,.489)
        if i%3==0:
            q.rod(flush,b+inward*.31,up(b+inward*.31,zdeck),.129,.142)
            q.rod(gold,b+inward*.31,lip,.084,.107)
        last=col,high,mid,base,light,ledge,toe_in
    q.finish()



def ribbon(q,a,b,out,lo,hi,depth,rng,hood=False):
    """Recess, jambs, actual glazing, overhead strip and an inner wall."""
    d=(b-a).length
    count=max(1,round(d/1.13))
    edge=[up(p,lo) for p in (a,b)]
    glass=[p-out*depth for p in edge]
    q.strip(tarana,edge,glass)
    q.strip(soffit,[up(p,hi) for p in edge],[up(p,hi) for p in glass])
    q.rod(flush,edge[0],edge[1],.168,.112)
    q.rod(jamb,up(a,hi-.091),up(b,hi-.091),.118,.079)
    extension=.57 if hi-lo<1.31 else 1.42
    for wall,inner in zip(edge,glass):
        q.face(tarana,[wall,inner,up(inner,hi),up(wall,hi)])
    endbay=0
    for i in range(count):
        u,v=[mix(*glass,k/count) for k in (i,i+1)]
        q.face(glazing,[u,v,up(v,hi),up(u,hi)])
        q.rod(jamb,u,up(u,hi),.076,.091)
        if i==count-1:q.rod(iron,v,up(v,hi),.071,.082)
        l=u-out*extension
        r=v-out*extension
        if i>=endbay:
            endbay=i+rng.randrange(3,8)
            mat=rng.choice([black,birch,glasslit[0]] if hi-lo<1.31 else
                           [birch,glasslit[0],glasslit[1],glasslit[2]])
        q.face(mat,[l,r,up(r,hi),up(l,hi)])
        q.face(soffit,[up(p,hi) for p in [u,v,r,l]])
        q.face(tarana,[u,v,r,l])
        if i%3==1:q.rod(shade,l,up(l,hi),.127,.129)
        if mat in glasslit:
            bar=out*(.59*extension)
            q.rod(silk,up(l+bar,hi-.165),up(r+bar,hi-.165),.104,.074)
    if hood:
        canopy(q,up(a,hi+.767),up(b,hi+.767),out,.993,.831)

def canopy(q,a,b,out,run,fall):
    n=max(1,round((a-b).length/1.225))
    tip=out*run-Z*fall
    for i in range(n):
        u,v=[mix(a,b,k/n) for k in (i,i+1)]
        q.face(sand,[u,v,v+tip,u+tip])
        q.rod(flush,u,u+tip,.052,.044)
        if i%3==1:q.rod(jamb,lift(u,-fall-.06),u+tip,.082,.09)
    q.rod(tarana,a+tip,b+tip,.154,.129)
    for p in [a,b]:
        q.face(tarana,[p,p+tip,lift(p,-fall)])
        q.rod(jamb,p,p+tip,.051,.032)

def water_decks(name,spec):
    """Different northern terraces and the return into the broadwalk."""
    tr=M[name]
    major=name=='A'
    q=Batch('Water terraces '+name)
    rng=random.Random('Foyer levels '+name)
    yaw=BEARING[name]
    shapes=[spec[name+k] for k in '4321']
    foot=[d.foot for d in shapes]
    top=18.52 if major else 16.
    span=foot[0][0]
    backline=foot[0][1]+.61
    xax,yax=unitx(tr),unity(tr)
    def terrace(w,y,z,h,lit=False):
        step=round(w/1.17)
        front=[tr(w*t,y+(3.72 if major else 2.96)*t*t,z) for t in np.linspace(-1.,1.,2*step+1)]
        left,right=tr(-w,backline,z),tr(w,backline,z)
        def parts(u,v):
            return [mix(u,v,t) for t in seq(max(1,round((v-u).length/1.22)))]
        arc=parts(left,front[0])[:-1]+front+parts(front[-1],right)[1:]
        if lit:
            # Return the inner wall around both bends as one piece.
            # Independent offsets at these corners left open wedges.
            origin=tr(0.,(y+backline)*.5,z)
            inner=[p-xax*((p-origin).dot(xax)*.139)-yax*((p-origin).dot(yax)*.276)
                   for p in arc]
            endbay=0
            for k,(u,v) in enumerate(zip(arc,arc[1:])):
                # Deep window walls return around the corners. Supporting
                # posts are behind the glass, interrupted by wider stone bays.
                if k<3 or k>len(arc)-5:
                    q.face(sand,[u,v,up(v,h),up(u,h)])
                else:
                    q.face(glazing,[u,v,up(v,h),up(u,h)])
                    q.rod(iron,u,up(u,h),.085,.112)
                    q.rod(jamb,up(u,h-.191),up(v,h-.191),.165,.139)
                    q.rod(gold,lift(u,.166),lift(v,.166),.091,.081)
                    a,b=inner[k],inner[k+1]
                    if k>=endbay:
                        endbay=k+rng.randrange(4,10)
                        mat=rng.choice([glasslit[1],birch,back,glasslit[2],glasslit[3],glasslit[4]])
                        q.rod(iron,a,up(a,h),.324,.37)
                    q.face(mat,[a,b,up(b,h),up(a,h)])
                    if k==3:q.face(sand,[u,a,up(a,h),up(u,h)])
                    if k==len(arc)-5:q.face(sand,[v,b,up(b,h),up(v,h)])
                    if k%5==1:
                        c=mix(u,a,.393)
                        q.rod(cream,c,up(c,h),.299,.324)
                    if mat in glasslit:
                        a,b=mix(a,u,.34),mix(b,v,.34)
                        q.rod(silk,up(a,h-.38),up(b,h-.38),.168,.121)
                    if k%3:
                        q.rod(jamb,lift(u,.91),lift(v,.91),.057,.057)
            q.solid(soffit,arc,h-.137,h+.018)
            q.solid(tarana,arc,z-.107,z+.029)
        else:
            q.solid(tarana,arc,z,h)
            for k,(u,v) in enumerate(zip(arc,arc[1:])):
                n=Z.cross(v-u).normalized()
                a,b=(u+n*.048),(v+n*.048)
                q.face(rng.choice(granite),[a,b,up(b,h),up(a,h)])
                q.rod(grout,a,up(a,h),.019,.021)
            q.ridge(cream,[up(p,h-.024) for p in arc],.194,.088)
            q.ridge(shade,[up(p,z+.041) for p in arc],.136,.076)
            if 5.6<=z<=6.7:
                for a,b in zip(front,front[1:]):
                    n=Z.cross(b-a).normalized()
                    canopy(q,lift(a,.828),lift(b,.828),n,.839,.783)
        return front
    # Pink wall is substantially taller on the Opera Theatre side.
    if major:
        terrace(22.65,-3.99,3.595,5.97,True)
        terrace(24.88,-5.01,5.941,9.21)
        terrace(22.26,-2.88,9.19,11.24,True)
        terrace(23.05,-3.73,11.221,14.08)
        terrace(21.16,-1.31,14.067,16.87,True)
        terrace(22.09,-2.04,16.835,top)
    else:
        terrace(17.57,-3.69,3.595,5.88,True)
        terrace(19.21,-4.78,5.851,12.63)
        terrace(16.63,-1.95,12.598,14.553,True)
        terrace(17.57,-3.33,14.531,top)
    # Continuous inhabited foyer floor spans between the visible apron
    # and the first springing. Kirribilli and Athol see different returns.
    for s in (-1.,1.):
        roots=[tr(x*s,y,max(z,12.8)) for x,y,z in foot]
        spine=[tr(0.,y,max(z,12.8)) for _,y,z in foot]
        q.strip(sand,roots,spine)
        p=tr(s*(span+.615),6.19,top)
        h=tr(s*(span+.615),backline,top)
        q.face(tarana,[p,h,roots[0],up(spine[0],top),tr(0.,6.19,top)])
        strip=[p]+roots
        q.strip(tarana,[up(p,12.61) for p in strip],strip)
        q.ridge(jamb,strip,.176,.182)
        for x,y,z in foot:
            base=tr(s*x,y,z)
            q.box(concrete,lift(base,-.29),1.46,4.811,1.036,yaw)
            if z>13.:
                q.box(tarana,up(base,(12.52+z)*.5),1.644,4.79,z-12.52,yaw)
    # Keep the hidden core back from the eastern slot glazing.
    inset=1.1 if major else 3.35
    west=[tr(-x-.12,y,0.) for x,y,z in foot]
    east=[tr(x-inset,y,0.) for x,y,z in foot]
    plan=west+list(reversed(east))
    q.solid(sand,plan,3.551,12.752)
    # The upper galleries rise under each opening in three short flights.
    for s in (-1.,1.):
        for a,b in zip(foot[:2],foot[1:3]):
            x0,y0,z0=a
            x1,y1,z1=b
            z1=max(z1,12.8)
            z0=max(z0,12.8)
            n=round((z0-z1)/.161)
            def edge(t):
                y=y0+(y1-y0)*t
                x=x0+(x1-x0)*t
                return tr(s*(x+1.28),y,z0+(z1-z0)*clipped((t-.24)/.574))
            for k in range(n):
                p0,p1=[edge(.24+.574*j/n) for j in (k,k+1)]
                q.rod(tarana,lift(p0,-.124),up(p1,p0.z-.124),2.51,.289)
            path=[edge(i/20.) for i in range(21)]
            for u,v in zip(path,path[1:]):
                q.rod(tarana,lift(u,-.516),lift(v,-.516),2.57,.739)
            rail=[p+xax*s*1.215 for p in path]
            q.ridge(jamb,[lift(p,1.018) for p in rail],.063)
            for p in rail[::2]:q.rod(iron,p,lift(p,1.018),.043)
    if major:
        screen=[V((x,y,0.)) for x,y in [(-58.532,-12.768),(-63.844,-11.625),(-73.829,-54.298),(-68.693,-55.563),(-63.28,-32.745)]]
        q.solid(sand,screen,7.29,8.8)
        for t in seq(10):
            u=mix(screen[1],screen[2],t)
            q.rod(tarana,up(u,3.53),up(u,7.93),.383,.409)
            q.box(glasslit[4],up(u,7.35),.811,.313,.316,yaw)
        ribbon(q,screen[1],screen[2],-xax,3.64,7.12,.447,rng)
    q.finish()



def eastern_podium():
    """Window proposal Fig. 8, existing east elevation and 2024 photograph.

    Alongshore stations start at the bronze disc. Panel width and set-backs
    are estimates. The two abandoned additional slots are deliberately absent.
    """
    q=Batch('Eastern accommodation wall')
    rng=random.Random('Stone at Bennelong Point')
    xeast=unitx(O)
    ynorth=-unity(O)
    def face(d,z,dx=0.):
        return O(48.63+.155*max(0.,d-125.)+dx,-d,z)
    def coping(d):
        if d<23.:return 3.62+9.18*(d-1.32)/21.68
        keys=((23.,12.8),(124.9,12.8),(135.5,15.54),(141.2,15.54),
              (154.73,18.28),(158.5,18.28),(163.2,16.),(170.5,16.))
        for (a,b),(c,e) in zip(keys,keys[1:]):
            if d<=c:return b+(e-b)*(d-a)/(c-a)
        return 16.
    # One original high slit breaks at the two changes of wall. The
    # wider picture window and grille lie back toward the public steps.
    windows=[(24.8,35.62,4.54,6.46,True),(36.9,54.45,8.59,10.89,True),
             (40.68,55.83,5.26,6.16,False),(78.51,103.47,9.93,10.61,False),
             (104.16,124.65,9.93,10.61,False),(126.12,133.32,9.93,10.61,False),
             (144.87,146.32,3.591,5.874,True)]
    stations=[1.92,23.,61.,125.,135.5,141.2,154.73,158.5,163.2]
    stations=sorted(set(stations+[x for hole in windows for x in hole[:2]]))
    def slab(u,v,z,top0,top1,m):
        a,b=face(u,z),face(v,z)
        distance=1.13 if u>=146. else 2.11
        high=[up(a,top0),up(b,top1)]
        low=[a,b]
        strip=[a,b,high[1],high[0]]
        back=[p-xeast*distance for p in strip]
        q.face(m,strip)
        q.face(sand,back,flip=True)
        q.strip(sand,strip+[a],back+[back[0]])
        q.rod(grout,a,high[0],.019,.022)
    for a,b in zip(stations,stations[1:]):
        holes=[win for win in windows if win[0]<=a and b<=win[1]]
        n=max(1,round((b-a)/1.204))
        for k in range(n):
            u=a+(b-a)*k/n
            v=a+(b-a)*(k+1)/n
            m=rng.choice(granite)
            z=3.561
            for _,_,lo,hi,_ in sorted(holes,key=lambda w:w[2]):
                if lo>z+.1:slab(u,v,z,lo,lo,m)
                z=hi
            slab(u,v,z,coping(u),coping(v),m)
            p,r=face(u,coping(u)),face(v,coping(v))
            q.rod(jamb,p,r,.145,.147)
            q.rod(tarana,lift(p,-.143),lift(r,-.143),.438,.221)
            if 23.<u<125.:
                q.rod(iron,p,lift(p,1.026),.051,.062)
                for h in (.451,1.009):q.rod(jamb,lift(p,h),lift(r,h),.061,.054)
    for u,v,lo,hi,hood in windows:
        ribbon(q,face(u,0.),face(v,0.),xeast,lo,hi,.423,rng,hood)
    for k in (120.,127.):
        canopy(q,face(k-1.27,13.44),face(k+1.27,13.44),xeast,1.29,1.32)
    # The enclosed stair rises behind the slim sloping parapet. Its
    # tread line and returns remain in silhouette above the coping.
    steps=56
    d0,d1=131.75,157.4
    for i in range(steps):
        a,b=[d0+(d1-d0)*k/steps for k in (i,i+1)]
        z=3.613+8.98*(i+1)/steps
        p,r=face(a,z,1.43),face(b,z,1.43)
        q.rod(tarana,lift(p,-.162),lift(r,-.162),2.91,.324)
        if i%3==0:
            start=face(a,z,2.794)
            q.rod(jamb,start,lift(start,1.032),.053,.065)
        if i%2==0:
            c=a+2.*(b-a)
            high=[face(a,z+.635,2.862),face(c,z+.952,2.862)]
            q.strip(rng.choice(granite),[up(p,3.572) for p in high],high)
            q.rod(iron,*high,.156,.141)
    q.rod(jamb,face(d0,4.831,2.814),face(d1,13.81,2.814),.078,.091)
    q.rod(tarana,face(d1,12.43,1.43),face(162.95,12.43,1.43),2.92,.361)
    # Return to the curved north wall. The screened side bands meet the
    # high walk on the south side of the bend, clear of the A and B feet.
    for a,b in [(23.,89.),(89.,124.9),(124.9,135.5),(135.5,141.2),(141.2,154.73),(154.73,158.5),(158.5,163.2)]:
        cap=[face(d,coping(d)-.071) for d in (a,b)]
        q.strip(tarana,cap,[p-xeast*9.14 for p in cap])
        q.strip(sand,[p-xeast*9.14 for p in cap],[up(p-xeast*9.14,3.55) for p in cap])
    for a,b in [(face(163.2,0.),B(19.21,14.376,0.)),(face(157.4,0.,2.862),B(19.21,14.376,0.))]:
        q.strip(sand,[up(p,3.56) for p in (a,b)],[up(p,12.61) for p in (a,b)])
    a,b=face(163.2,0.),B(17.57,14.376,0.)
    q.strip(tarana,[up(p,12.56) for p in (a,b)],[up(p,16.) for p in (a,b)])
    # Light poles on this face are narrow and back from the seawall.
    for k,d in enumerate((23.,53.,90.,116.,148.)):
        p=face(d,3.6,5.6 if d>127. else 3.26)
        q.rod(jamb,p,lift(p,6.31),.111,.109)
        for i in range(5):
            for s in (-1.,1.):
                loc=lift(p,5.4+.243*i)+ynorth*(s*.161)
                q.box(iron,loc,.179,.198,.13,13.26)
                q.box(silk,loc-xeast*.103,.041,.167,.091,13.26)
        st.point('Bennelong service gate',lift(p,4.89)-xeast*.34,
                 186. if k%3 else 142.,'FFDEB7' if k%2 else 'E4ECF8',.369)
    q.finish()


def landing():
    q=Batch('Man O War headland')
    for i,(cap,pts) in enumerate([
        (3.58,[(50.43,-138.31),(49.56,-141.11),(42.06,-155.99),(38.47,-162.17),(32.03,-167.85),(28.,-161.05),(33.36,-157.96),(36.78,-151.13),(42.72,-140.24),(41.18,-130.72),(43.04,-130.43),(42.31,-125.62),(40.45,-125.91),(39.67,-121.12),(47.22,-120.23)]),
        (1.51,[(48.15,-114.84),(57.13,-102.04),(66.06,-108.25),(57.07,-121.05)]),
        (1.51,[(57.61,-150.05),(62.36,-135.17),(71.59,-138.09),(66.84,-152.97)])]):
        outline=[V((x,y,0.)) for x,y in pts]
        q.solid(sand,outline,cap-(.77 if not i else 1.97),cap,black)
        for a,b in zip(outline,outline[1:]+outline[:1]):
            for j in range(ceil((a-b).length/4.51)):
                p=mix(a,b,j/ceil((a-b).length/4.51))
                q.rod(iron,up(p,-1.),up(p,cap+.97),.417,.417)
                q.box(cream,up(p,cap+.913),.454,.454,.23)
            q.rod(cream,up(a,cap-.093),up(b,cap-.093),.253,.28)
            q.rod(gold,up(a,cap+.911),up(b,cap+.911),.11)
    for a,b in [((49.96,-139.81,3.6),(59.92,-142.73,1.53)),((46.73,-125.71,3.6),(52.36,-117.83,1.52))]:
        v=V(a)
        w=V(b)
        n=(v-w).cross(V((0,0,1.))).normalized()*1.43
        q.rod(tarana,v,w,3.,.336)
        for s in (-1.,1.):
            for j in range(13):
                p=mix(v,w,j/12)+n*s
                q.rod(iron,p,lift(p,1.2),.08)
            q.rod(cream,lift(v+n*s,1.2),lift(w+n*s,1.2),.083)
    q.finish()

def prom():
    # The dressed water edge bends in front of both halls.
    q=Batch('Sea wall and broadwalk')
    surface=st.pbr('Splashed stone','5F5447',.887,bump=(1.2,.13,.15),noise=(.296,'493D37','9C897D'))
    salt=st.pbr('Limestone course','D5C8AE',.79,bump=(4.46,.29,.035))
    deck=st.pbr('Mauve broadwalk','A28579',.78,bump=(1.37,.12,.01))
    matte=st.pbr('Marine rail','312B2A',.4,.61)
    base=[(-92,-175.),(-93,-147),(-86,-125),(-80.9,-114.6),(-77.1,-113.),(-72.6,-52.1),(-69.2,46.2),(-68.,52.24)]
    base.extend((x,64.5-.00321*(x+23)**2-.11*(x+23)) for x in np.linspace(-63.,1.5,18))
    base.extend([(9.5,48.25),(14.784,48.)])
    base.extend((x,49.17-.358*(x-17.)-.00723*(x-17.)**2) for x in np.linspace(17.,65.1,21))
    base.extend([(64.,10.1),(61.4,-7.),(61.24,-42.),(55.9,-73.34),(53.48,-86.71),(43.28,-106.12),(40.07,-119.39),(42.05,-139.78),(28.33,-166.75),(27.83,-175.)])
    pl=[V((x,y,0)) for x,y in base]
    q.solid(deck,pl,-3.7,3.6,surface)
    centre=V((-8.,-12.,0.))
    pieces=random.Random('Sea wall stone')
    for a,b in zip(pl,pl[1:]):
        axis=(b-a).normalized()
        right=V((-axis.y,axis.x,0))
        if right.dot(a-centre)<0:right=-right
        for z,w,h,m in [(.198,.127,.639,black),(.727,.083,.356,surface),(3.326,.276,.242,salt),(3.55,.461,.126,sand)]:
            q.rod(m,lift(a,z),lift(b,z),w,h)
        span=(a-b).length
        count=ceil(span/1.292)
        for i in range(count):
            p=mix(a,b,i/count)
            t=mix(a,b,(i+1)/count)
            q.strip(pieces.choice(granite),
                    [up(p+right*.029,.785),up(t+right*.029,.785)],
                    [up(p+right*.029,3.352),up(t+right*.029,3.352)])
            q.rod(grout,p+right*.032,lift(p+right*.032,3.23),.019,.021)
            p-=right*.21
            q.rod(matte,lift(p,3.61),lift(p,4.74),.057,.062)
        for z in [3.89,4.26,4.74]:q.rod(matte,lift(a-right*.21,z),lift(b-right*.21,z),.057,.061)
    sp=0.
    for a,b in zip(pl,pl[1:]):
        d=b-a
        v=d.normalized()
        normal=V((-v.y,v.x,0.))
        if normal.dot(a-centre)<0:normal=-normal
        while sp<d.length:
            p=a+v*sp-normal*2.274
            sp+=8.94
            q.rod(matte,up(p,3.574),up(p,5.94),.079,.079)
            q.box(black,up(p,5.93),.193,.179,.134)
            st.sphere('Opal lamp on the Broadwalk',up(p,6.138),.177,pool,n=6)
            st.point('Broadwalk lamp',up(p,5.883),pieces.uniform(65.,79.),'FFE0B7',.209)
        sp-=d.length
    # Convergent axes open onto a sloped monumental approach.
    tr=O
    # The restaurant lands at +9.14. The principal podium stands at
    # +12.80 and returns around it. A full-width slab cuts straight
    # across the lower curtain wall on the Bennelong side.
    def block(x0,x1,d0,d1,z):
        q.box(sand,tr((x0+x1)*.5,-(d0+d1)*.5,(3.341+z)*.5),
              x1-x0,d1-d0,z-3.341,13.26)
    block(-14.54,46.705,20.345,84.015,12.794)
    block(-46.705,-14.54,68.24,84.015,12.794)
    block(-46.705,-14.54,20.345,68.24,9.119)
    for k in range(22):
        start=-21.49+6.95*k/22.
        stop=-21.49+6.95*(k+1)/22.
        z=9.14+3.66*(k+1)/22.
        q.box(tarana,tr((start+stop)*.5,-44.292,(z+9.084)*.5),
              stop-start,47.894,z-9.084,13.26)
        if k%3==0:
            for d in (23.1,45.3,65.98):
                p=tr(stop,-d,z)
                q.rod(jamb,p,lift(p,1.04),.069)
    for d in (23.1,45.3,65.98):
        q.rod(jamb,tr(-21.49,-d,10.18),tr(-14.54,-d,13.84),.073)
    for i in range(57):
        z=3.6+9.2*(i+1)/57.
        y=-.3365*i-.991*(i//19)+.85
        for x0,x1,level in ((-45.349,-21.49,9.14),(-21.49,-14.54,12.8),
                            (-14.54,-.051,12.8),(.051,45.349,12.8)):
            h=min(z,level)
            x=(x0+x1)*.5
            q.box(tarana,tr(x,y,h-.235),x1-x0,.421,.465,13.26)
            if i%19==18:q.box(sand,tr(x,y-.69,h-.315),x1-x0,1.18,.612,13.26)
        for x in [-45.217,-21.49,-11.77,.0,11.77,45.217]:
            level=9.14 if x<=-21.49 else 12.8
            p=tr(x,y,min(z,level))
            if i%4==0:
                q.rod(gold,p,lift(p,.907),.072)
            if i>0:
                q.rod(gold,lift(p,.906),tr(x,yp,min(z-9.2/57.,level)+.906),.083)
        yp=y
    q.finish()
    landing()



def south_glass(d,north=False):
    tr=M[d.name[0]]
    restaurant=d.name[0]=='C'
    q=Batch('Foyer return '+d.name)
    num=13 if restaurant else 19
    level=9.14 if restaurant else 12.8
    sign=1. if north else -1.
    inset=.167 if restaurant else .447
    plane=d.alpha*(inset if north else 1.-inset)
    last=None
    for i in range(-num,num+1):
        t=abs(i)/num
        p=d.pos(plane,1.-t*.972,-1.117)
        x=p[0] if i>0 else -p[0] if i<0 else 0.
        y=p[1]+.17*sign
        a=tr(x,y,max(level+.348,p[2]))
        b=tr(x,y,min(a.z-.158,level+2.76))
        c=tr(x*.959,y-1.23*sign,level+.127)
        if restaurant:
            # Inclined timber and bronze brow over the Bennelong doors,
            # visible in DXR's photograph from the south-east.
            xx=i/num
            edge=0. if north else d.tip1[0]
            b=up(a,min(a.z-.119,level+6.139-1.414*t*t))
            outer=tr(12.24*xx,edge+sign*(8.97*t*t+3.17*t**12-.418),
                     min(b.z-.051,level+2.724+.19*t*t))
            c=tr(11.84*xx,edge+sign*(8.51*t*t+3.836*t**12+.317),level+.072)
            col=[a,b,outer,c]
        else:
            col=[a,b,c]
        q.ridge(iron,col,.084,.105)
        ret=tr(x*.86,y+3.41*sign,min(a.z+.06,level+9.4))
        low=up(ret,level)
        if last:
            prev,wall,fl=last
            q.strip(glazing,prev,col)
            q.rod(cream,prev[0],a,.224,.291)
            q.rod(gold,prev[-1],c,.175,.142)
            q.face(birch if abs(i)<num*.38 else glasslit[0],[fl,low,ret,wall])
            q.face(concrete,[prev[0],a,ret,wall])
            q.rod(patina,b,prev[1],.127,.166)
            if restaurant:
                q.rod(back,b,outer,.213,.32)
                q.rod(jamb,prev[2],outer,.222,.197)
                q.rod(flush,lift(prev[2],.094),lift(outer,.094),.057,.059)
                q.face(tarana,[prev[-1],c,low,fl])
                if abs(i)<num*.72:
                    q.rod(silk,lift(fl,2.28),lift(low,2.28),.119,.078)
            elif i%3==0:q.rod(silk,lift(wall,-.422),lift(ret,-.422),.121,.086)
        last=col,ret,low
    q.finish()

def podium_rear():
    q=Batch('Under the steps and Bennelong')
    q.box(tarana,C(0.,19.43,8.97),23.42,40.43,.34,12.87)
    for sign in (-1.,1.):
        for y in (13.58,25.45):
            q.box(concrete,C(sign*11.5,y,9.23),1.498,3.617,.651,12.87)
            q.box(cream,C(sign*11.5,y,9.494),1.513,3.631,.117,12.87)
    for x in np.arange(-44.5,45.,5.1):
        q.box(tarana,O(x,-17.4,6.36),.85,1.18,5.57,13.26)
        q.box(glasslit[1],O(x,-18.8,6.3),4.7,.47,4.96,13.26)
        q.rod(cream,O(x-2.55,-17.7,9.36),O(x+2.55,-17.7,9.36),1.3,.48)
    q.finish()

def make(details=True):
    palette()
    data=shapes()
    for d in data.values():
        for s in (-1,1):vault(d,s,details)
        apex(d)
    for g,order in [('A',['4','3','2','1']),('B',['4','3','2','1']),('C',['12','11'])]:
        group=[data[g+k] for k in order]
        for d,f in zip(group,group[1:]):
            for s in (-1,1):side(d,f,s)
        south_glass(group[-1])
        if g in ('A','B'):
            foyer(group[0])
            water_decks(g,data)
        else:
            south_glass(group[0],True)
    prom()
    eastern_podium()
    podium_rear()
    return {k:d.audit() for k,d in data.items()}
