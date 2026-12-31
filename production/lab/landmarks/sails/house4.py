"""A reconstruction of the exterior visible from the harbour.
Spherical roofs and rib grids are procedural. No image planes, image textures
or backdrops. Coordinates in metres ENU. See Local survey.md for accuracy.
"""
from pathlib import Path
import os,sys
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not Path('/dev/nvidiactl').exists():raise SystemExit('Requires cloud GPU')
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
    def finish(self):
        if not self.f:return None
        ob=st.mesh(self.label,self.v,self.f,self.slots)
        ob.data.polygons.foreach_set('material_index',np.array(self.m,dtype=np.int32))
        ob.data.update()
        self.v.clear();self.f.clear();self.s.clear();self.m.clear()
        return ob

def palette():
    global tile,tile2,tile3,cream,sand,tarana,black,iron,gold,shade,glazing,back,glasslit,spill,spots,tilejoint,arc,concrete
    tile=st.pbr('Glazed cream white','EEEADC',.328,.021,bump=(7,.115,.0011),noise=(.44,'EAE5D9','FAF6ED'),coat=.19)
    tile2=st.pbr('Matt biscuit border','DAD2BD',.496,.014,bump=(12,.062,.0013),coat=.03)
    tile3=st.pbr('Winter white glazed','F0EDE6',.325,.012,coat=.22)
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
    glazing=st.pbr('Demi topaze unlit','573E2E',.086,.58,coat=.71)
    g=glazing.node_tree
    n=g.nodes.new
    lk=g.links.new
    emit=n("ShaderNodeBsdfTransparent")
    emit.inputs[0].default_value=(.747,.58,.397,1.)
    fac=n("ShaderNodeFresnel")
    fac.inputs[0].default_value=1.535
    add=n("ShaderNodeMath");add.operation='MULTIPLY_ADD'
    add.inputs[1].default_value=.84;add.inputs[2].default_value=.132
    blend=n('ShaderNodeMixShader')
    lk(fac.outputs[0],add.inputs[0])
    lk(add.outputs[0],blend.inputs[0]);lk(emit.outputs[0],blend.inputs[1])
    lk(g.nodes['Principled BSDF'].outputs[0],blend.inputs[2])
    lk(blend.outputs[0],g.nodes['Material Output'].inputs[0])
    glasslit=[st.pbr('Distant amber interior','FFC175',.53,.06,glow=s) for s in (.13,.195,.287,.485,.71,1.41)]
    spill=st.emission('Inside the foyer','FFCC91',4.61)[0]
    spots=st.emission('Bulbs on the water','FFDDAC',42.72)[0]
    arc=st.emission('White on the return','EBF6FF',5.84)[0]
    for item in [spill,spots,arc]+glasslit:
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
        qtop.face(m,[a,b,c,d],flip=s<0)
    for index,(a,b) in enumerate(zip(bounds,bounds[1:])):
        t=[a, a+(b-a)*.078, (a+b)*.5, b-(b-a)*.078, b]
        end=[D.end(x) for x in t]
        widths=[sin(e)*R*(b-a) for e in end]
        runs=[R*e-D.measure for e in end]
        num=max(7,int(round(runs[2]/2.273)))
        def lid(j,pad,off):
            f=j/num
            curve=min(1.,f*4.,(1.-f)*4.)
            depth=.245*widths[2]*curve*(.14+.86*f)
            # The chevron points toward each springing. Sidelines stay radial.
            return [at(a+(x-a)*.994+(b-a)*.003, f+(pad-depth*w)/r,off)
                    for x,r,w in zip(t,runs,[0,.156,1.,.156,0])]
        for j in range(num):
            o=rng.uniform(-.005,.005)
            bot=lid(j,.012 if j else 0.,o)
            top=lid(j+1,-.012 if j<num-1 else 0.,o)
            glaze=tile if rng.random()<.915 else tile3
            for i in range(4):
                face_norm(tile2 if i in (0,3) else glaze,bot[i],bot[i+1],top[i+1],top[i])
            if j<num-1:
                qtop.strip(tilejoint,top,lid(j+1,.012,o))
        # Side edges abrade gently, inside webs converge on the springing.
        nsub=18
        base=[[at(x,j/nsub,-.085) for j in range(nsub+1)] for x in (a,b)]
        q.strip(tilejoint,*base)
        web=[at((a+b)*.5,j/nsub,-.58-.92*j/nsub) for j in range(nsub+1)]
        q.strip(concrete,base[0],web)
        q.strip(concrete,web,base[1])
        if details:
            q.ridge(cream,web,.111,.248)
            q.ridge(tilejoint,[at(a,j/num,-.025) for j in range(num+1)],.026,.036)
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
                if j>14 and j%4:
                    q.rod(glasslit[4],lines[4][j-2],lines[4][j],.048,.057)
    qtop.finish()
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
    p.finish()
def side(D,F,s):
    tr=M[D.name[0]]
    q=Batch('Side shells '+D.name+' '+str(s))
    z=12.79 if D.name[0]!='C' else 9.14
    la=D.tip1!=F.tip0
    def loc(d,t,k,off=-.235):
        return tr(half(d.pos(k,t,off),s))
    # Lower two-rib louvre folds back behind the tall arch. Drawn section
    # intersects the upper surface well back from its forward tip.
    tuck=.26 if D.name[1]=='4' else .175
    def between(v,t):
        a=loc(D,t,D.alpha)
        b=loc(F,t,F.alpha*tuck if la else 0)
        return mix(a,b,v)
    across=22
    for j in range(31):
        f=j/30
        a=[]
        for i in range(across+1):
            x=i/across
            start=(.035+.132*pow(sin(pi*x),1.84) if la else .236-.094*(1.-abs(2*x-1)))
            sweep=x if not la else x+.078*sin(pi*x)*sin(pi*f)
            p=between(sweep,start+(1.-start)*f)
            off=4*x*(1.-x)*(1.-f)
            p+=V((s*.34,0,-.571))*off
            if la:
                p+=tr(-s*.534*sin(pi*x)*f,1.11*sin(pi*x)*sin(pi*f),-2.54*sin(pi*x)*f*f)-tr(0.,0.,0.)
            a.append(p)
        if j==0:lower=a
        if j:
            # Two-piece return. The cut between the louvres and the small
            # tiled wing is a continuous taper, never a jagged stair-step.
            def seam(v):
                w=.375*(sin(pi*v)**.55)
                return w
            def joint(row,xx):
                v=xx*across
                lo=min(across-1,int(v))
                return mix(row[lo],row[lo+1],v-lo)
            cut0=seam((j-1)/30) if la else 1.
            cut1=seam(f) if la else 1.
            prev=joint(last,cut0)
            now=joint(a,cut1)
            for k in range(across):
                x=k/across
                y=(k+1)/across
                if x<max(cut0,cut1):
                    q.face(tile if k else tile2,[joint(last,min(x,cut0)),joint(last,min(y,cut0)),joint(a,min(y,cut1)),joint(a,min(x,cut1))])
                if y>min(cut0,cut1):
                    q.face(iron if k%4 else shade,[joint(last,max(x,cut0)),joint(last,max(y,cut0)),joint(a,max(y,cut1)),joint(a,max(x,cut1))])
                    q.rod(shade,joint(last,max(x,cut0)),joint(a,max(x,cut1)),.089,.071)
                elif j%3==0:q.rod(tilejoint,a[k],a[k+1],.022,.018)
            if la:
                q.rod(cream,prev,now,.117,.161)
                q.rod(tilejoint,lift(prev,-.106),lift(now,-.106),.092,.197)
            for l in [0,11,22]:q.rod(cream if not la or l==0 else shade,last[l],a[l],.165,.174)
        last=a
    # Complete the short section across the two meeting ribs.
    if s>0:
        centre=[(p+tr(0,0,0)-tr(1.18,0,0)) for p in last]
        q.strip(shade if la else cream,last,centre)
        q.ridge(cream if not la else iron,last,.191,.18)
    foot=[up(a,z) for a in lower]
    mid=[mix(p,r,.46) for p,r in zip(foot,lower)]
    q.strip(glazing,foot,mid)
    q.strip(glazing,mid,lower)
    q.ridge(iron,mid,.093,.105)
    for i,u in enumerate(foot):
        q.rod(iron,u,lower[i],.098,.16)
        if i:q.rod(gold,lower[i-1],lower[i],.117,.141)
        p=tr(0,0,0)-tr(s*2.09,0,0)
        if i<across:
            q.face([back,black,glasslit[0],back,glasslit[1],back,black,glasslit[0],glasslit[1]][i%9],[u+p,foot[i+1]+p,lower[i+1]+p,lower[i]+p])
    if not la:
        q.rod(sand,foot[across//2],lower[across//2],.489,.31)
    q.finish()

def lobby(D,front=True):
    # A4/B4. Top jamb is set back along the actual profiled arch, followed
    # by a cylindrical wall, two cone segments and the splayed apron below.
    tr=M[D.name[0]]
    q=Batch('Foyer wall '+D.name)
    north=(D.name[0]!='C' and front)
    inset=(.304 if D.name=='A4' else .289 if D.name=='B4' else .132) if front else .449 if D.name[0]!='C' else .18
    end=(inset if front else 1-inset)*D.alpha
    scale=1. if D.name[0]=='A' else .751 if D.name[0]=='B' else .465
    rim=1. if front else -1.
    rng=random.Random('Lobby '+D.name)
    apron=19.86 if north and scale>.8 else 17.34 if north else 10.718 if scale<.5 else 13.113
    b=(D.tip0[0] if front else D.tip1[0])
    wide=(D.foot[0]-.35)
    samples=23 if scale>.8 else 19 if scale>.5 else 11
    last=None
    for i in range(-samples,samples+1):
        t=i/samples
        s=-1 if t<0 else 1
        # The lamination has two sets of mullions in depth. Avoid a flat
        # luminous semicircle by putting a real deeper box behind the glass.
        a=D.pos(end,1.-abs(t)*.973,-1.073)
        x=a[0]*s if t else 0.
        y=a[1]+rim*(.24+.19*abs(t))
        top=tr(x,y,a[2])
        centre=apron+7.71*scale if north else apron+1.44*scale
        bend=tr(x,y,min(a[2]-.24,centre-2.214*abs(t)**2))
        eave=tr(t*(wide+6.87*scale),(b+rim*(.011+4.27*t*t+7.64*t**12)*scale if north else y-rim*1.476*scale),apron+.412+.82*t*t)
        toe=tr(t*(wide+3.77*scale),(b+rim*(1.243+4.32*t*t+8.95*t**12)*scale if north else y-rim*.493*scale),apron-1.613+.102*t*t)
        middle=mix(eave,bend,.541)
        middle.z-=.912*scale*(1.-t*t)
        column=[top,bend,middle,eave,toe]
        q.ridge(iron,column,.088,.107)
        q.rod(cream,lift(top,.234),top,.215)
        behind=tr(-2.*t**5,1.52*rim,0.)-tr(0.,0.,0.)
        section=[up(p,min(p.z,apron+3.12)) for p in column]
        high=top+behind
        low=up(high,apron-1.012)
        if last is not None:
            q.strip(glazing,last,column)
            q.rod(shade,last[3],eave,.135,.138)
            q.rod(iron,last[1],bend,.043,.045)
            q.rod(tarana,last[4],toe,.314,.55)
            q.rod(tarana,last[0],top,.451,.47)
            q.rod(black,up(last[0]+behind,apron-.021),up(high,apron-.021),.426,.513)
            # Reflected louvres, with a few pools of light at the back.
            curtain=[prev,high,low,up(prev,apron-1.012)]
            q.face(rng.choice([back,glasslit[0],glasslit[1],black]),curtain)
            for z0 in np.arange(apron+1.,min(high.z,prev.z)-.51,3.76):
                q.rod(gold,up(high-behind*.89,z0),up(prev-behind*.89,z0),.036,.069)
                if rng.random()<.393:
                    q.rod(spill,up(high-behind*.15,z0),up(mix(high,prev,.68)-behind*.15,z0),.103,.081)
        if i%2==0:
            q.rod(gold,high,low,.21,.25)
        near=up(high-behind*.292,apron-.49)
        q.rod(black,toe,near,.227,.364)
        if i in (-samples,samples):
            inside=[mix(p,up(p+behind,apron-1.6),.18)+behind for p in column]
            q.strip(glazing,column,inside)
            q.ridge(iron,inside,.134,.133)
        if north:
            q.rod(shade,lift(toe,-.058),lift(eave,.03),.122,.115)
            if last is not None and i%2:
                q.rod(gold,toe,last[3],.096)
            # Continuity of the soffit and a pale edge on a drawn blind.
            if i%2:
                q.rod(cream,lift(top,.014),lift(high,.014),.125)
            if abs(t)<.89 and i%3:
                q.rod(spill,lift(near,.138),mix(lift(near,.138),lift(toe,.18),.38),.038)
        if i%2 and abs(t)<.94:
            p=mix(toe,bend,.55)+behind*.22
            q.box(spill,p,.22,.22,.109)
        # The supports and soffit form a deep V around the lower lobby.
        pad=tr(0.,-.318*rim,.0)-tr(0.,0.,0.)
        nose=tr(0.,-1.24*rim,0.)-tr(0.,0.,0.)
        if last is not None:
            q.rod(iron,mix(lift(last[1],.216),lift(last[2],.216),.5),mix(lift(bend,.216),lift(middle,.216),.5),.038,.046)
            q.rod(cream,last[3]+pad,eave+pad,.132,.182)
            q.strip(tarana,[last[3],last[4]],[last[3]+pad,last[4]+pad])
            q.strip(shade,[last[3]+pad,eave+pad],[last[3],eave])
            q.strip(shade,[last[4]+pad,toe+pad],[last[4],toe])
            if north:
                q.rod(iron,last[4]+pad,toe+pad,.166,.219)
                q.rod(cream,lift(last[4]+pad,-.183),lift(toe+pad,-.183),.31,.26)
                q.rod(gold,lift(last[4],-.052),lift(toe,-.052),.154,.078)
                behind2=behind*1.326
                mid=up(mix(toe,last[4],.5)+behind2,apron-1.909)
                q.rod(shade,mid,eave,.128,.16)
                q.rod(shade,mid,last[3],.128,.16)
                if i%4==1:q.box(spots,lift(mid,.273),.184,.217,.14)
                if i in (-samples+1,-samples//2,1,samples//2,samples-1):
                    a1=mix(toe,last[4],.439)+behind*.453
                    b1=up(a1+behind*1.301,apron+3.412)
                    st.point('Emerald foyer',b1,346. if i!=1 else 736.,'FFB566' if i%3 else 'FDE2B8',.428)
                    q.box(spill,b1,.385,.272,.119)
            # Staggered cuts in the glass.
            for k in (0,1,2):
                m0,m1=last[k],last[k+1]
                b0,b1=column[k],column[k+1]
                f=.37+.083*(i%3)
                q.rod(iron,mix(m0,m1,f),mix(b0,b1,f),.037,.089)
            q.rod(iron,last[2],middle,.061,.079)
            q.rod(gold,mix(last[1],last[0],.324),mix(bend,top,.324),.047,.058)
        if north:
            q.rod(cream,toe+pad,up(toe+pad+behind*.97,apron-2.204),.246,.196)
        if i%2==0:
            bol=top+behind*.29
            q.rod(iron,up(bol,apron-1.),bol,.087,.136)
            q.rod(cream,top+behind,top,.136,.129)
        prev=high
        last=column
    q.finish()

def decks(group,spec):
    tr=M[group]
    q=Batch('Stone podium '+group)
    bearing={'A':2.14,'B':24.37,'C':12.87}[group]
    isfront=group!='C'
    tips=[]
    for k in ('4321' if isfront else ('12','11')):
        shape=spec[group+k]
        a,b,c=shape.foot
        tips.append((a,b,c))
        for s in (-1,1):
            base=tr(a*s,b,c)
            q.box(cream,lift(base,-.413),1.68,5.442,1.541,bearing)
            q.box(sand,up(base,(c+3.45)*.5),2.23,5.542,c-3.348,bearing)
    span=tips[0][0]
    treatment=group=='A'
    apron=19.86 if treatment else 17.34 if group=='B' else 10.718
    top=apron-1.34
    base=12.8 if isfront else 9.14
    cap=tips[-1][1]+9.6
    width=max(t[0] for t in tips)
    rng=random.Random('Underfoyer '+group)
    def level(w,y,z,h,dip=0.,f=0.,edge=tarana):
        # The front is a shallow arc in plan. The terraces rise into the hall.
        arc=[tr(w*t,y+3.873*t*t,z) for t in np.linspace(-1.,1.,27)]
        f=f or tips[0][1]+2.
        arc.extend([tr(w,f,z),tr(-w,f,z)])
        if not dip:
            q.solid(sand,arc,z,h,edge)
            q.ridge(cream,[up(p,h-.051) for p in arc[-1:]+arc[:-1]],.164,.11)
            for k,b in enumerate(arc[:-2]):
                if k%2==1:q.rod(sand,b,up(b,h),.052,.049)
        else:
            sides=[]
            for a,b in zip(arc[-1:]+arc,arc):
                n=max(1,int(round((b-a).length/2.1)))
                for i in range(n):sides.append(mix(a,b,i/n))
            for a,b in zip(sides,sides[1:]+[arc[-1]]):
                # Interior wall is itself deeper than the line of glass.
                t=tr(0,14.,0)-tr(0,0,0)
                normal=(b-a).cross(V((0.,0.,1.))).normalized()
                if normal.dot(tr(0,14.,z)-a)<0:normal=-normal
                t=normal*1.153
                light=rng.random()
                q.face(glazing,[a,b,up(b,h),up(a,h)])
                q.rod(iron,a,up(a,h),.117,.132)
                q.rod(gold,up(a,h-.238),up(b,h-.238),.09,.078)
                q.rod(iron,up(a,z+.336),up(b,z+.336),.12,.081)
                skin=black if light<.329 else back if light<.593 else glasslit[rng.randrange(1,5)] if z>7. else glasslit[rng.randrange(1,4)]
                q.face(skin,[a+t,b+t,up(b+t,h),up(a+t,h)])
                if light>.63:
                    q.rod(spill,up(a+t*.78,h-.511),up(mix(a,b,.57)+t*.78,h-.511),.147,.11)
                if light>.91:
                    q.rod(cream,up(a+t*.387,z),up(a+t*.387,h),.33,.28)
            q.solid(black,arc,h-.148,h+.033)
    if isfront:
        mid=tips[0][1]+1.26
        plan=[tr(x,y,0.) for x,y in [(-span-.73,mid),(-width-1.21,tips[2][1]),(-width-.32,cap-8.3),(-width+6.,cap),(width-7.,cap),(width+.323,cap-8.3),(width+1.07,tips[2][1]),(span+.81,mid)]]
        q.solid(tarana,plan,3.575,base,edge=sand)
        if treatment:
            level(span+1.12,-3.482,3.59,5.794,1.)
            level(span+3.147,-5.104,5.79,9.452)
            level(span+1.21,-2.85,9.442,11.46,1.)
            level(span+2.021,-3.137,11.45,14.10)
            level(span+.31,-1.071,14.09,16.87,1.)
            level(span+1.965,-1.726,16.86,top)
        else:
            level(span+1.119,-3.52,3.59,5.694,1.)
            level(span+2.991,-4.702,5.69,12.029)
            level(span+.53,-1.881,12.017,14.568,1.)
            level(span+1.62,-3.61,14.557,top)
        for s in [-1,1]:
            front=tr((span+1.32)*s,3.87,top-.382)
            p1=tr(span*s,tips[0][1],tips[0][2]-.023)
            p2=tr(tips[1][0]*s,tips[1][1],tips[1][2])
            p3=tr(tips[2][0]*s,tips[2][1],base)
            q.face(tarana,[front,p1,p2,p3,up(front,base)])
            q.strip(sand,[p1,p2,p3],[tr(0,b,z) for x,b,z in tips[:3]])
            q.rod(gold,front,p1,.16,.16)
            q.rod(iron,p1,p2,.13,.18)
            q.rod(iron,p2,p3,.13,.18)
            # Side arcade. The lit strip breaks at oblique walks to the south.
            if (treatment and s<0) or (not treatment and s>0):
                start=tips[2][1]+.375
                stop=cap-11.3
                w=width+2.049
                lo=4.0 if treatment else 6.65
                hi=7.42 if treatment else 9.71
                ground=[tr(s*a,y,0) for a,y in [(w,start),(w,stop),(w-3.05,stop),(w-3.05,start)]]
                q.solid(sand,ground,3.55,lo)
                q.solid(tarana,ground,hi,12.81)
                q.rod(tilejoint,tr(s*w,start,hi+.44),tr(s*w,stop,hi+.44),.147,.143)
                for y in np.linspace(start,stop,19):
                    hi1=hi-.1
                    if y<stop:
                        nexty=y+(stop-start)/18.
                        seg=[tr(s*(w-.61),u,z) for u,z in ((y,lo),(nexty,lo),(nexty,hi1),(y,hi1))]
                        q.face(glazing,seg)
                        q.face(rng.choice([black,back,glasslit[3],glasslit[4]]),[a+tr(-.59*s,0,0)-tr(0,0,0) for a in seg])
                        q.rod(iron,seg[0],seg[-1],.13,.11)
                        if rng.random()>.45:q.rod(spill,lift(seg[-1],-.48),lift(seg[-2],-.48),.061,.073)
                for y in np.linspace(start,stop,10):
                    q.box(cream,tr(s*(w-.138),y,.5*(lo+hi)),.362,.331,hi-lo+.13,bearing)
                for z in [lo,hi,12.8]:
                    q.rod(cream,tr(s*w,start,z),tr(s*w,stop,z),.11,.127)
                # Short returns at both ends.
                for y in [start,stop]:
                    q.box(tarana,tr(s*(w-1.37),y,7.79),2.92,1.43,8.601,bearing)
                if treatment:
                    screen=[V((x,y,0.)) for x,y in [(-58.532,-12.768),(-63.844,-11.625),(-73.829,-54.298),(-68.693,-55.563),(-63.28,-32.745)]]
                    q.solid(sand,screen,7.29,8.8)
                    for t in np.linspace(0,1,11):
                        u=mix(screen[1],screen[2],t)
                        q.rod(tarana,up(u,3.53),up(u,7.93),.383,.409)
                        q.box(glasslit[4],up(u,7.35),.811,.313,.316,bearing)
                # A stair cuts the side of the north terraces.
                for k in (0,1):
                    p0=(8.+k*18.82 if treatment else 14.+k*16.28)
                    p1=p0+12.71
                    x=span+4.75-(.51 if k else .0)
                    z0=3.61+k*4.60
                    z1=z0+4.6
                    for i in range(29):
                        y=p0+(i+.5)*(p1-p0)/29
                        t=z0+(i+1)*4.6/29.
                        q.box(tarana,tr(s*x,y,t-.154),3.412,.462,.308,bearing)
                        if i%4==0:
                            u=tr(s*(x+1.616),y,t)
                            q.rod(iron,u,lift(u,.973),.074)
                    q.rod(cream,tr(s*(x+1.621),p0,z0+1.041),tr(s*(x+1.621),p1,z1+1.041),.073)
                    q.rod(tarana,tr(s*(x+1.731),p0,z0-.167),tr(s*(x+1.731),p1,z1-.166),.442,.78)
                    q.rod(sand,tr(s*x,p0,z0-.68),tr(s*x,p1,z1-.68),3.355,1.181)
                    q.box(sand,tr(s*x,p1+2.964,z1-.391),3.404,6.02,.78,bearing)
    else:
        q.box(tarana,tr(0,19.,6.3),23.07,35.27,5.67,bearing)
        for y in [3.15,36.57]:
            q.box(glasslit[2],tr(0,y,6.71),22.56,.47,3.637,bearing)
            q.box(sand,tr(0,y,8.98),23.,3.64,.33,bearing)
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
    for a,b in zip(pl,pl[1:]):
        axis=(b-a).normalized()
        right=V((-axis.y,axis.x,0))
        if right.dot(a-centre)<0:right=-right
        for z,w,h,m in [(.114,.126,.593,black),(.775,.083,.246,surface),(3.326,.415,.323,salt),(3.55,.622,.15,sand)]:
            q.rod(m,lift(a,z),lift(b,z),w,h)
        span=(a-b).length
        for i in range(ceil(span/2.5)):
            p=mix(a,b,i/ceil(span/2.5))
            q.rod(iron,p+right*.041,lift(p+right*.041,3.23),.031,.021)
            p-=right*.21
            q.rod(matte,lift(p,3.61),lift(p,4.74),.073,.083)
        for z in [3.89,4.26,4.74]:q.rod(matte,lift(a-right*.21,z),lift(b-right*.21,z),.057,.061)
    sp=0.
    for a,b in zip(pl,pl[1:]):
        d=b-a
        v=d.normalized()
        normal=V((-v.y,v.x,0.))
        if normal.dot(a-centre)<0:normal=-normal
        while sp<d.length:
            p=a+v*sp-normal*2.274
            sp+=11.5
            q.rod(matte,up(p,3.574),up(p,5.654),.091,.091)
            q.box(black,up(p,5.72),.515,.46,.169)
            q.box(spots,up(p,5.666),.37,.35,.153)
            st.point('Broadwalk lamp',up(p,5.42),77.4,'FFCE8B',.168)
        sp-=d.length
    # Convergent axes open onto a sloped monumental approach.
    tr=O
    q.box(sand,tr(0.,-52.18,8.068),93.41,63.67,9.451,13.26)
    for i in range(57):
        z=3.6+9.2*(i+1)/57.
        y=-.3365*i-.991*(i//19)+.85
        for x in [-22.7,22.7]:
            q.box(tarana,tr(x,y,z-.235),45.298,.421,.465,13.26)
            if i%19==18:q.box(sand,tr(x,y-.69,z-.315),45.31,1.18,.612,13.26)
        for x in [-45.217,-11.77,.0,11.77,45.217]:
            p=tr(x,y,z)
            if i%4==0:
                q.rod(gold,p,lift(p,.907),.072)
            if i>0:
                q.rod(gold,lift(p,.906),tr(x,yp,z+.906-9.2/57.),.083)
        yp=y
    q.finish()
    landing()

def lowarcade():
    q=Batch('Broadwalk at the street')
    tr=O
    rng=random.Random('Water in the interval')
    # Concourse tucked back from the end of the steps.
    for x in np.arange(-44.5,45.,5.1):
        q.box(tarana,tr(x,-17.4,6.36),.85,1.18,5.57,13.26)
        q.box(glasslit[1],tr(x,-18.8,6.3),4.7,.47,4.96,13.26)
        q.rod(cream,tr(x-2.55,-17.7,9.36),tr(x+2.55,-17.7,9.36),1.3,.48)
    # The east wall changes bearing near its junction with the hall base.
    for p1,p2 in [((12.,-29.),(1.39,-65.74)),((1.39,-65.74),(1.14,-80.716)),((1.14,-80.716),(14.49,-113.98))]:
        a,b=V((*p1,0)),V((*p2,0))
        axis=(b-a).normalized()
        x=V((-axis.y,axis.x,0.))
        num=max(1,round((a-b).length/2.01))
        for k in range(num):
            u=mix(a,b,k/num)
            v=mix(a,b,(k+1)/num)
            d=[u+x*2.9,v+x*2.9,v-x*3.14,u-x*3.14]
            q.solid(tarana,d,3.57,8.86)
            q.solid(sand,d,10.26,12.77)
            q.rod(tilejoint,up(d[0],11.87),up(d[1],11.87),.239,.083)
            q.rod(cream,up(d[0],12.77),up(d[1],12.77),.183,.116)
            if k in (0,num-1):
                q.solid(tarana,d,8.835,10.287)
            else:
                u+=x*2.354
                v+=x*2.354
                q.face(glazing,[up(u,8.8),up(v,8.8),up(v,10.27),up(u,10.27)])
                q.rod(iron,up(u,8.76),up(u,10.36),.116,.148)
                q.rod(rng.choice([black,glasslit[1],glasslit[2],glasslit[4]]),up(u-x*.45,9.45),up(v-x*.45,9.45),.41,1.48)
                if k%2:q.rod(spill,up(u-x*.1,10.094),up(v-x*.1,10.094),.09,.1)
        for p in [a,b]:
            q.rod(sand,up(p,3.59),up(p,12.86),1.87,2.15)
    # East ribbon continues down the landing towards the tarred stair.
    for u,v,lo,hi in [(-81.6,-55.68,7.61,9.04),(-54.29,-36.3,7.87,9.30),(-34.48,-20.81,6.16,8.32)]:
        x=48.08
        for a,b in [(3.61,lo),(hi,11.84)]:
            q.box(tarana,tr(x-.446,(u+v)*.5,(a+b)*.5),2.825,v-u,b-a,13.26)
        for z in [lo,hi,11.81]:
            q.rod(cream,tr(x+1.052,u,z),tr(x+1.052,v,z),.276,.151)
        n=ceil((v-u)/1.921)
        for k in range(n):
            y=u+(v-u)*(k+.5)/n
            q.box(glazing,tr(x+.301,y,(lo+hi)*.5),.028,(v-u)/n,hi-lo,13.26)
            q.box(rng.choice([glasslit[2],glasslit[1],back,black,glasslit[4]]),tr(x-.518,y,(lo+hi)*.5),.275,(v-u)/n,hi-lo,13.26)
            at=tr(x+.332,y-(v-u)/n*.5,lo)
            q.rod(iron,at,up(at,hi),.11,.10)
            if k%4==1:
                q.box(spill,tr(x+.243,y,hi-.262),.114,(v-u)*.67/n,.107,13.26)
        for y in [u,v]:
            q.box(tarana,tr(x-.38,y,7.46),2.47,.91,8.02,13.26)
    # A few pools at the corners, low reflections on the actual rail.
    for i,(x,y) in enumerate([(46.,18.),(46.,-8.),(39.,-32.),(36.,-61.),(31.,-83.),(19.,-120.),(13.,-137.),(-2.,49.),(19.,42.),(53.,-43.)]):
        p=V((x,y,6.18 if i%3 else 5.6))
        q.rod(iron,up(p,3.59),p,.102)
        q.box(spots,p,.372,.354,.293)
        st.point('Walkway pool',p,226. if i%2 else 197.,'FFCC9B' if i%3 else 'CDE1FF',.224)
    q.finish()

def make(details=True):
    palette()
    data=shapes()
    for d in data.values():
        for s in [-1,1]:
            vault(d,s,details)
        apex(d)
    for group,order in [('A',['4','3','2','1']),('B',['4','3','2','1']),('C',['12','11'])]:
        indexes=[data[group+k] for k in order]
        for a,b in zip(indexes,indexes[1:]):
            for s in (-1,1):side(a,b,s)
        lobby(indexes[0])
        lobby(indexes[-1],False)
        decks(group,data)
    prom()
    lowarcade()
    return {k:d.audit() for k,d in data.items()}

