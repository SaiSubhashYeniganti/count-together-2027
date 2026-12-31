"""One Times Square, private j72–119. Supported elevated station.

Jtalvy's wide and detail stills supply the order and approximate angular
scales of the buildings. The NYC press tour and July street views inform
the lights and reflection breaks. The depths and interiors are estimates.
Only original geometry and shaders. No photographic input or display text.
"""
from guard99 import verified, GPU
from math import cos, sin, pi, tau
from random import Random
from functools import lru_cache
import bpy
from mathutils import Vector as V
import studio as st


@lru_cache(None)
def paint(colour, r=.45, m=.08):
    return st.pbr('Finish '+colour, colour, rough=r, metal=m)


@lru_cache(None)
def lamp(colour, gain):
    mat, node = st.emission('Architectural light '+colour, colour, gain)
    mat.cycles.emission_sampling = 'NONE'
    return mat


@lru_cache(None)
def glazing(tint, strength, rough):
    # Refractive displacement through parallel sheets is subpixel here.
    # Combine both coated interfaces into a single directional return.
    mat = bpy.data.materials.new('Insulated glazing '+tint)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    through = add('ShaderNodeBsdfTransparent')
    through.inputs['Color'].default_value = st.ink(tint)
    face = add('ShaderNodeBsdfAnisotropic')
    face.inputs['Color'].default_value = st.ink('BCD9F6')
    face.inputs['Roughness'].default_value = rough
    angle = add('ShaderNodeFresnel')
    angle.inputs['IOR'].default_value = 1.535
    coat = add('ShaderNodeMath')
    coat.operation = 'MULTIPLY_ADD'
    coat.inputs[1].default_value = 1. - strength
    coat.inputs[2].default_value = strength
    link(angle.outputs[0], coat.inputs[0])
    combine = add('ShaderNodeMixShader')
    link(coat.outputs[0], combine.inputs[0])
    link(through.outputs[0], combine.inputs[1])
    link(face.outputs[0], combine.inputs[2])
    link(combine.outputs[0], add('ShaderNodeOutputMaterial').inputs['Surface'])
    return mat


class Fabrication:
    """Batch watertight members and tessellated glazing in one mesh per run."""
    def __init__(self, name, pos=(0.,0.,0.), yaw=0.):
        self.name, self.pos, self.yaw = name, pos, yaw
        self.v, self.p, self.m, self.s = [], [], [], []
        self.palette = {}

    def face(self, mat, ids, smooth=False):
        self.p.append(tuple(ids))
        self.m.append(self.palette.setdefault(mat, len(self.palette)))
        self.s.append(smooth)

    def box(self, mat, x, y, z, w, d, h, yaw=0.):
        n = len(self.v)
        a, b = .5*w*cos(yaw), .5*w*sin(yaw)
        c, f = -.5*d*sin(yaw), .5*d*cos(yaw)
        for k in (-.5, .5):
            for i, j in ((-1,-1), (1,-1), (1,1), (-1,1)):
                self.v.append((x+i*a+j*c, y+i*b+j*f, z+k*h))
        for order in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(mat, [n+i for i in order])

    def pipe(self, mat, a, b, r, sides=9):
        n = len(self.v)
        axis = (V(b)-V(a)).normalized()
        e = axis.orthogonal().normalized()
        f = axis.cross(e)
        for base in (V(a), V(b)):
            for i in range(sides):
                t = tau*i/sides
                self.v.append(tuple(base + e*(r*cos(t)) + f*(r*sin(t))))
        for i in range(sides):
            j = (i+1) % sides
            self.face(mat, (n+i,n+j,n+j+sides,n+i+sides), True)
        self.face(mat, reversed(range(n,n+sides)))
        self.face(mat, range(n+sides,n+2*sides))

    def pane(self, mat, x, z, w, h, rand, freq):
        # Each edge sits in the same gasket. Millimetres of centre bow and
        # a smaller installation skew break up reflections between units.
        nw, nh = (11,17) if freq else (5,8)
        bow = rand.uniform(-.0076,.0061)
        skew, lean = rand.uniform(-.006,.005), rand.uniform(-.0045,.0045)
        a, b = rand.uniform(-.42,.42), rand.uniform(-.24,.24)
        for j in range(nh+1):
            t = 2*j/nh - 1.
            for i in range(nw+1):
                s = 2*i/nw - 1.
                y = (1.-s*s)*(1.-t*t)*bow*(1.+a*s+b*t) + skew*s + lean*t
                n = len(self.v)
                self.v.append((x + w*.5*s, y, z + h*.5*t))
                if j and i:
                    self.face(mat, (n-nw-2, n-nw-1, n, n-1), True)

    def finish(self):
        node = st.mesh(self.name, self.v, self.p, list(self.palette))
        node.data.polygons.foreach_set('material_index', self.m)
        node.data.polygons.foreach_set('use_smooth', self.s)
        node.data.update()
        return st.place(node, self.pos, (0.,0.,self.yaw))



def lantern():
    # The low copper pavilion beyond the service platform. Fine standing
    # seams run up all four slopes to the small vent and its metal cap.
    pos = (-8.54, 134., -22.61)
    yaw = -.252
    q = Fabrication('Patinated pavilion', pos, yaw)
    rim = paint('647C73',.34,.6)
    stone = paint('91826E',.61)
    cover = st.pbr('Weathered copper sheet','416B62',rough=.393,metal=.41,
                   noise=(.91,'335752','96B7A7'),bump=(10.,.13,.004))
    half, width, height = 5.71, 3.8, 2.64
    q.box(stone,0.,0.,-3.54,10.7,6.91,7.)
    q.box(rim,0.,0.,-.097,11.51,7.77,.235)
    low = [V((x*half,y*width,0.)) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    high = [V((x*1.58,y*.37,height)) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for k in range(4):
        j=(k+1)%4
        n=len(q.v)
        q.v.extend([low[k],low[j],high[j],high[k]])
        q.face(cover,(n,n+1,n+2,n+3))
        q.pipe(rim,low[k],high[k],.044)
        count = 19 if k%2==0 else 12
        for i in range(1,count):
            t=i/count
            q.pipe(rim,low[k].lerp(low[j],t),high[k].lerp(high[j],t),.022)
    q.box(rim,0.,0.,height,3.20,.78,.147)
    q.box(stone,-.62,0.,height+.327,1.35,1.13,.601)
    for i in range(5):
        q.box(rim,-.62,0.,height+.102+.09*i,1.419,1.29,.051)
    q.box(stone,-.62,0.,height+.688,1.57,1.33,.131)
    q.pipe(rim,(-.62,0.,height+.71),(-.62,0.,height+1.45),.079)
    q.pipe(paint('A69875',.29,.67),(-.62,0.,height+1.33),(-.62,0.,height+1.57),.173,12)
    for i in range(6):
        x=-4.3+1.69*i
        q.box(paint('202934'),x,-3.481,-1.57,1.14,.056,1.76)
        q.box(lamp('FFBF7A',.63 if i in (0,3) else .043),x,-3.52,-1.57,.97,.065,1.49)
    q.finish()
    st.area('Pavilion uplight',(-11.,127.,-21.55),(-9.,133.,-20.42),361.,'FFE3B2',(2.2,1.05))
    return pos


def terrace():
    # Centre is 1.97 m above the landing clearance at the inferred stop.
    floor = -1.97
    metal = paint('87898B',.283,.761)
    cold = paint('646F78',.277,.695)
    dark = paint('182028',.346,.52)
    rubber = paint('12141A',.573,.07)
    deck = st.pbr('Steel deck','56616C',rough=.54,metal=.39,noise=(2.1,'34383D','7B7D79'))
    q = Fabrication('One Times Square | fixed platform')
    # A sleeved channel at the foot keeps the travelling bundle clear.
    q.box(deck,-3.33,0.,floor-.09,5.34,9.04,.18)
    q.box(deck,3.33,0.,floor-.09,5.34,9.04,.18)
    for side in (-1.,1.):
        q.box(deck,0.,side*2.59,floor-.09,1.32,3.86,.18)
    q.box(dark,0.,0.,floor-1.47,11.82,8.93,2.56)
    q.box(rubber,0.,0.,floor-5.64,11.68,8.66,5.78)
    for i in range(-7,8):
        q.box(cold,i*.79,-4.53,floor-3.64,.037,.088,7.1)
    # The railing across the far side is a horizontal witness of travel.
    for y in (-4.39,4.39):
        for height, radius in ((.084,.025),(.941,.016),(1.09,.034)):
            q.pipe(metal,(-5.98,y,floor+height),(5.98,y,floor+height),radius,12)
        for i in range(87):
            x = -5.94 + i*11.88/86
            q.pipe(cold,(x,y,floor+.08),(x,y,floor+1.066),.0094 if i%8 else .026)
            if not i%8:
                q.box(dark,x,y,floor+.026,.142,.146,.052)
        q.box(cold,0.,y,floor+.078,11.9,.069,.117)
    for x in (-5.98,5.98):
        for height in (.099,1.09):
            q.pipe(metal,(x,-4.39,floor+height),(x,4.39,floor+height),.032)
        for i in range(64):
            y=-4.31+i*8.62/63.
            q.pipe(cold,(x,y,floor+.04),(x,y,floor+1.08),.01 if i%9 else .023)
    for i in range(96):
        t, s = tau*i/96.,tau*(i+1)/96.
        x, y = 2.466*cos(t),2.466*sin(t)
        for height,r in ((1.073,.029),(.073,.026)):
            q.pipe(metal,(x,y,floor+height),(2.466*cos(s),2.466*sin(s),floor+height),r)
        q.pipe(metal,(x,y,floor+.09),(x,y,floor+1.062),.009 if i%8 else .025)
    # Hoods, clamps, truss and cable sag on the service side in the still.
    for i in range(7):
        y=1.31+.355*i
        x=-4.43
        q.box(dark,x,y,floor+.41,.56,.307,.672)
        q.box(rubber,x,y,floor+.726,.488,.287,.085)
        q.box(cold,x+.028,y,floor+.63,.576,.336,.091)
        q.pipe(metal,(x-.18,y,floor),(x-.18,y,floor+.786),.027)
        q.box(lamp('C8DCEB',1.68),x+.304,y,floor+.642,.038,.196,.059)
    for x,y,top in ((-4.61,1.29,1.06),(-4.45,3.62,1.16)):
        q.pipe(dark,(x,y,floor),(x,y,top),.044)
        for z in (floor+.34,floor+.72,.26,.85,top):
            q.pipe(cold,(x,y,z-.021),(x,y,z+.026),.058)
        q.box(dark,x+.06,y,top,.307,.224,.109)
        q.box(rubber,x+.07,y,top+.128,.238,.29,.164)
    q.pipe(dark,(-4.61,1.29,.974),(-4.45,3.62,1.057),.038)
    for i in range(4):
        pts = [(-4.57+.017*i+.024*sin(t*.83),1.29+t*.1165,
                .92+.005*t - (.31+.041*i)*sin(pi*t/20.)) for t in range(21)]
        st.line('Strapped signal run',pts,.009,rubber,res=1)
    for x in (-3.71,2.95,5.46):
        q.box(dark,x,3.89,floor+.411,.446,.454,.822)
        q.box(cold,x,3.89,floor+.836,.451,.468,.028)
        for i in range(7):
            q.box(rubber,x,3.66,floor+.382+.04*i,.26,.035,.015)
    q.finish()
    return dict(floor_m=floor, inner_rail_r_m=2.466, rear_rail=(0.,4.39,floor+1.09),
                landing_clearance_m=round(1.97-1.905,4))



def air():
    # A single homogeneous district volume. Emission models ambient
    # airlight per metre while absorption damps distant window contrast.
    m=bpy.data.materials.new('Winter air beyond the mast')
    m.use_nodes=True
    t=m.node_tree
    t.nodes.clear()
    density=.00155
    a=t.nodes.new('ShaderNodeVolumeAbsorption')
    a.inputs['Color'].default_value=(.036,.09,.21,1.)
    a.inputs['Density'].default_value=density
    e=t.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value=(.044,.074,.128,1.)
    e.inputs['Strength'].default_value=density
    e2=t.nodes.new('ShaderNodeAddShader')
    t.links.new(a.outputs[0],e2.inputs[0])
    t.links.new(e.outputs[0],e2.inputs[1])
    t.links.new(e2.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs['Volume'])
    m.cycles.emission_sampling='NONE'
    st.block('Street air',(0.,173.,-21.),(211.,322.,226.),m)


@lru_cache(None)
def paper(tint, level):
    # The very low continuous component represents a room's exit lighting.
    # Each occupied suite has its own fixture and actual, shadowed throw.
    mat = st.pbr('Plaster in reflected light', tint, .73, glow=level)
    mat.cycles.emission_sampling='NONE'
    return mat


class Frontage:
    """A contiguous set of rooms, partitions and cladding on a shared slab."""

    def __init__(self, form, pos, yaw, bays, pitch, bay, seed, rows, owner):
        self.form, self.pos, self.yaw = form, pos, yaw
        self.owner, self.rows = owner, rows
        self.q = Fabrication(form, pos, yaw)
        self.rng = Random(seed)
        self.n, self.h, self.w, self.length = bays, pitch, bay, bays*bay
        self.fen = form in ('Uptown corner','Polished chamfer','Glass ribbon')
        self.hotel = form == 'Masonry court'
        self.angled = form == 'Receding side'
        self.office = form == 'Trading floor'
        self.sp = (.77 if self.hotel else 1.03 if form=='Uptown corner' else
                   1.08 if form=='Glass ribbon' else .63 if self.office else .61)
        self.gap = .225 if self.hotel else .057 if self.office else .084
        self.depth = 4.7 if self.hotel else 7.3 if self.office else 5.9
        self.stone = st.pbr('Ash brick and precast', 'AA9190', .62,
                            noise=(1.7,'8E7678','C3AE9F'),bump=(18.,.23,.0036))
        self.frame = paint('506074',.26,.65)
        self.gasket = paint('151D26',.41,.14)
        self.flashing = paint('8C9699',.258,.66)
        self.dark = paint('262D34',.473,.24)
        self.cream = paint('CDC6B5',.62,.036)
        self.blind = paint('A9AFAD',.61,.048)
        self.partition = paint('8C8A80',.72,.04)
        self.wood = paint('8D6A50',.51)
        self.oxide = paint('9B4E48',.52,.11)
        self.steel = st.pbr('Rolled stainless facing','83939C',.317,.58,
                            noise=(2.2,'738085','9DA6A7'))
        self.bronze = st.pbr('Oxidised panel','7B706D',.314,.47,
                             noise=(.72,'625758','968C84'))
        self.glass = [glazing(t, f0, r) for t,f0,r in (
            ('DAE5E7',.083,.049),('C5D7E0',.142,.041),('D4E6EE',.117,.032),
            ('C0D2D7',.161,.039),('CBD9DB',.156,.056),('DBE3E2',.137,.067))]
        self.shell()
        self.q.finish()
        self.info = dict(name=form,at=pos,yaw=yaw,bays=bays,levels=len(rows),
                         bay_width=bay,storey=pitch,extent=[rows.start,rows.stop])

    def point(self,x,y,z):
        return (self.pos[0]+cos(self.yaw)*x-sin(self.yaw)*y,
                self.pos[1]+sin(self.yaw)*x+cos(self.yaw)*y,self.pos[2]+z)

    def wash(self,name,loc,aim,watts,tint,span,channel,weight):
        return self.owner.source(name,self.point(*loc),self.point(*aim),
                                 watts,tint,span,channel,weight)

    def shell(self):
        q, rng, w, h, n = self.q, self.rng, self.w, self.h, self.n
        b=q.box
        for floor in self.rows:
            z = floor*h
            sill, head = z+.54*self.sp, z+h-.46*self.sp
            high, mid = head-sill, (sill+head)*.5
            b(self.dark,self.length/2.,self.depth/2.+.045,z,
              self.length,self.depth,.219)
            b(self.cream,self.length/2.,self.depth/2.+.282,head+.081,
              self.length,self.depth-.38,.133)
            b(self.frame,self.length/2.,.132,z,self.length,.206,self.sp-.074)
            # A structural break, cap, drainage slot and pair of rolled lips.
            # The lips continue across rooms and turn the tower's corner.
            b(self.flashing,self.length/2.,-.042,sill,self.length,.148,.047)
            b(self.gasket,self.length/2.,-.051,sill+.033,self.length,.039,.024)
            b(self.gasket,self.length/2.,-.034,head,self.length,.141,.052)
            if self.fen or self.angled:
                b(self.flashing,self.length/2.,-.131,sill-.074,self.length,.121,.027)
                b(self.frame,self.length/2.,-.069,head+.061,self.length,.115,.024)
            if self.fen and floor%3==2:
                b(self.frame,self.length/2.,-.149,sill-.12,self.length,.336,.084)
                for i in range(n):
                    b(lamp('93AED9' if floor<0 else 'AFCAEA',
                           rng.choice((.26,.41,.55,.87))),
                      (i+.5)*w,-.322,sill-.128,w-.044,.032,.018)
            i=0
            while i<n:
                length = (rng.choice((1,2,2,2,3)) if self.hotel else
                          rng.choice((3,4,5,6,8)) if self.office else
                          rng.choice((2,3,4,5)))
                length=min(length,n-i)
                self.interior(i,length,floor,sill,head)
                i+=length
            for i in range(n):
                x=(i+.5)*w
                if self.hotel:
                    b(self.stone,x,-.043,z,w-.011,.279,self.sp-.061)
                    b(self.oxide,x,-.129,sill-.174,w-.025,.227,.268)
                    b(self.frame,x,-.028,sill+.612,w-.165,.069,.047)
                    b(self.gasket,x+w*.244,.006,mid,.04,.069,high)
                    b(self.stone,i*w,-.123,mid,self.gap,.369,h-.012)
                    b(self.flashing,i*w+self.gap*.53,-.229,mid,.031,.195,h-.03)
                    if i in (2,9,12):
                        b(self.cream,i*w,-.272,mid,.354,.401,h-.015)
                    if floor in (-2,2):
                        b(self.stone,x,-.248,z-.04,w-.021,.174,.382)
                elif self.office:
                    # Dark glass apron covers the floor structure.
                    b(self.dark,x,.05,z,w-.005,.061,self.sp)
                    b(self.frame,x,-.02,z+.016,w-.023,.072,self.sp-.064)
                    b(self.flashing,x,-.063,z-.217,w-.009,.078,.028)
                    if i%3==0:
                        b(self.frame,i*w,-.077,mid,.057,.11,h)
                else:
                    if self.form=='Glass ribbon':
                        # Folded nickel bands on the left. The outer row
                        # tucks behind the darker glazing every other floor.
                        cladding=self.steel
                        for s in range(4):
                            b(cladding,x,-.061,z-.45*self.sp+.245*self.sp*(s+.5),
                              w-.022,.12,self.sp*.217)
                    elif self.form=='Uptown corner':
                        b(self.bronze,x,-.048,z+.04,w-.035,.129,self.sp-.083)
                        b(self.frame,x,-.035,sill+.596,w,.099,.058)
                    elif self.form=='Polished chamfer':
                        b(self.steel,x,-.048,z+.04,w-.018,.122,self.sp-.059)
                    else:
                        b(self.frame,x,-.032,z+.015,w-.015,.094,self.sp-.037)
                b(self.gasket,i*w,.041,mid,self.gap+.011,.128,high+.013)
                if not self.hotel:
                    b(self.frame,i*w,-.051,mid,self.gap,.152,h-.008)
                    if self.fen or self.angled or i%4==0:
                        b(self.flashing,i*w-.018,-.134,mid,.017,.056,h-.019)
                if self.form=='Polished chamfer':
                    mat=glazing('96A2B0',.486,.028)
                elif self.hotel:
                    mat=self.glass[rng.choice((0,0,1,2,5))]
                else:
                    mat=self.glass[rng.choice((0,1,1,2,2,3,4,5))]
                q.pane(mat,x,mid,w-self.gap+.001,high-.029,rng,
                       self.fen or self.angled)
            b(self.frame,self.length,-.059,mid,.08,.134,h-.003)

    def interior(self,first,count,floor,sill,head):
        rng, q = self.rng,self.q
        b=q.box
        high, mid = head-sill, (head+sill)*.5
        width=self.w*count
        x0=first*self.w
        x=x0+width*.5
        back=rng.uniform(self.depth*.60,self.depth-.2)
        # The active floors are composed for one sightline. Partial rooms,
        # light behind interior partitions and blinds survive on dark floors.
        forced=()
        if self.hotel:
            forced=(-2,2)
        if self.office:
            forced=(3,-2)
        if self.form=='Uptown corner':
            forced=(1,-1)
        if self.form=='Glass ribbon':
            forced=(0,2)
        on = floor in forced or rng.random()<(.34 if self.hotel else .286)
        if self.form=='Polished chamfer':
            on=False
        if self.form=='Uptown corner' and floor==0:
            on=False
        warm = self.hotel or (self.form=='Uptown corner' and floor==-1)
        if not warm:
            warm=(rng.random()<.27 and self.form!='Uptown corner')
        pale=rng.choice(('FFE3BE','FFD197','FFB270','FFC181') if warm else
                        ('B8D5F0','D0DDE3','CBD9EA','D8ECFF','BED6D9'))
        level = (rng.choice((.021,.034,.045,.073)) if on else
                 rng.choice((.007,.011,.018,.025)))
        wall=paper(pale if on else '9CB9CA',level)
        b(wall,x,back,mid,width,.147,high+.147)
        b(self.partition,x0+.022,self.depth*.5+.32,mid,.091,self.depth-.459,high+.112)
        if first+count==self.n:
            b(self.dark,x0+width-.026,self.depth*.5+.15,mid,.106,self.depth-.207,high+.105)
        if self.angled:
            return
        # Reserve full furnishing for the camera and sensor fields.
        fine=(abs(floor)<=4 if (self.office or self.hotel) else abs(floor)<=3)
        if not fine:
            if on:
                b(lamp(pale,.61),x,back-.094,mid+.419,width*.66,.112,.622)
            return
        if count>1:
            step=x0+width*rng.uniform(.24,.65)
            b(self.cream if on else self.partition,step,back-.418,mid,
              .17,.722,high-.004)
            b(self.wood,x0+width*.636,back-.125,mid+.077,width*.453,.153,high*.468)
            b(wall,x0+width*.636,back-.221,mid+.077,width*.418,.06,high*.425)
        if self.hotel:
            # Different wall depths, cornices and drapes. A shaded practical
            # meets the wall at table height and leaves the upper corner dark.
            sign=rng.choice((-1.,1.))
            xx=x+sign*(width*.5-.442)
            yy=back-.763
            b(self.wood,xx,yy,sill+.35,.65,.521,.71)
            q.pipe(self.frame,(xx,yy,sill+.704),(xx,yy,sill+1.174),.022)
            q.pipe(lamp(pale,rng.choice((1.36,2.68,3.57))) if on else self.partition,
                   (xx,yy,sill+1.02),(xx,yy,sill+1.323),.179,12)
            if on:
                st.point('Hotel lamp',self.point(xx,yy+.192,sill+1.24),
                         rng.uniform(3.8,16.),pale,.139)
                b(lamp(pale,.281),x,back-.312,head-.188,width*.623,.177,.093)
            if count>1:
                b(self.wood,x-sign*.437,back-.5,sill+.409,width*.36,.217,.884)
                b(self.cream,x-sign*.437,back-1.08,sill+.348,width*.35,1.353,.24)
        else:
            # A strip may cross four bays or be cut by a fire partition.
            # The casing is a real luminous object at the suspended ceiling.
            level=head-rng.uniform(.147,.331)
            if on:
                lamp_power = rng.choice((3.1,4.7,7.6,9.8,14.2))
                luminous=lamp(pale,lamp_power)
                cut=rng.uniform(.12,.41)
                for row in range(rng.choice((1,1,2,2,3))):
                    y=.59+1.54*row
                    if y>back-.6:
                        continue
                    lum_w=width-2.*cut
                    if rng.random()<.56:
                        b(self.flashing,x,y,level+.035,lum_w,.13,.083)
                        b(luminous,x,y-.046,level-.019,lum_w-.11,.148,.054)
                        for d in (-.33,.33):
                            q.pipe(self.frame,(x+lum_w*d,y,level),
                                   (x+lum_w*d,y,head),.009)
                    else:
                        for k in range(count):
                            if rng.random()<.15:
                                continue
                            xx=x0+self.w*(k+.5)
                            b(luminous,xx,y,level-.021,rng.uniform(.375,.86),.417,.069)
                # Balance a real patch of light on rear finishes with an
                # intervening row of darker desks, chairs and acoustic fins.
                offset=rng.uniform(-.218,.165)*width
                watts=rng.uniform(18.,51.)*min(count,4)
                st.area('Office ceiling',self.point(x+offset,1.084,head-.211),
                        self.point(x-offset,back-.14,mid-.216),
                        watts,pale,(min(4.26,width*.752),.875))
                if self.fen and count>1:
                    st.area('Return from corridor',self.point(x0+width-.349,back-.524,mid+.882),
                            self.point(x,1.32,sill+.48),18.,'F5D9B1' if warm else 'A7C9E7',(1.04,.442))
            for k in range(max(1,count//2)):
                xx=x0+self.w*(k*2.+(.853 if count>1 else .5))
                yy=rng.uniform(1.04,2.38)
                length=min(1.834,width*.774)
                b(self.wood,xx,yy,sill+.493,length,.826,.087)
                for d in (-.422,.422):
                    b(self.frame,xx+length*d,yy,sill+.248,.085,.72,.498)
                if rng.random()<.53:
                    b(self.gasket,xx,yy,sill+.728,.071,.058,.381)
                    tilt=rng.uniform(-.46,.63)
                    b(self.dark,xx,yy,sill+.99,.68,.095,.393,tilt)
                    if on and rng.random()<.64:
                        b(lamp('A6C8E9',rng.uniform(.082,.57)),xx+.068*sin(tilt),
                          yy-.068*cos(tilt),sill+.99,.62,.022,.347,tilt)
                else:
                    for i in range(rng.randint(2,6)):
                        b(self.cream if i%3==0 else self.partition,xx-.34+.131*i,yy,
                          sill+.715,.099,.274,rng.uniform(.253,.412),.132)
                b(self.dark,xx+.31,yy-.427,sill+.751,.53,.127,.576,rng.uniform(-.61,.19))
                b(self.frame,xx+.31,yy-.39,sill+.357,.091,.091,.68)
            if count>2 and rng.random()<.76:
                for k in range(2):
                    b(self.blind,x0+width*(.3+.524*k),.749,mid,
                      .056,1.32,high-.018,.088)
        # Coverage varies within one continuous room, not just by floor.
        closed=rng.random() < (.53 if self.hotel else .343)
        shade=rng.uniform(.09,.944)
        for k in range(first,first+count):
            xx=(k+.5)*self.w
            if self.hotel:
                for d in (-1.,1.):
                    u=self.w*rng.uniform(.087,.34 if closed else .161)
                    xc=xx + d*(self.w-u-self.gap)*.5
                    b(self.blind if on else self.partition,xc,.316,mid,u,.051,high)
                    for f in (-.31,.0,.26):
                        b(self.cream if on else self.dark,xc+u*f,.266,mid,.036,.068,high)
            elif closed:
                dh=high*min(.976,max(.13,shade+rng.uniform(-.14,.173)))
                b(self.blind if on else self.partition,xx,.284,head-dh*.5,
                  self.w-.092,.049,dh)
                b(self.frame,xx,.24,head-dh,self.w-.09,.071,.045)
                if self.fen:
                    for j in range(int(dh/.059)):
                        b(self.cream if on else self.frame,xx,.239,head-.059*j,
                          self.w-.109,.05,.011)


def led(colours, phase, slope, scale):
    """A travelling, curved colour field across one modular off-axis display."""
    mat, emit = st.emission('Moving light on advertising tiles','FFFFFF',scale)
    mat.cycles.emission_sampling='NONE'
    t=mat.node_tree
    add,link=t.nodes.new,t.links.new
    xyz=add('ShaderNodeSeparateXYZ')
    link(add('ShaderNodeTexCoord').outputs['Generated'],xyz.inputs[0])
    def fn(operation, a, b=None):
        op=add('ShaderNodeMath')
        op.operation=operation
        for i,v in enumerate((a,b)):
            if v is None:
                continue
            if isinstance(v,(float,int)):
                op.inputs[i].default_value=v
            else:
                link(v,op.inputs[i])
        return op.outputs[0]
    x,z=xyz.outputs['X'],xyz.outputs['Z']
    movement=add('ShaderNodeValue')
    movement.outputs[0].default_value=phase
    m=movement.outputs[0]
    lobe=fn('SINE',fn('ADD',fn('MULTIPLY',x,4.65),fn('MULTIPLY',m,3.24)))
    gradient=fn('ADD',z,fn('MULTIPLY',fn('SUBTRACT',x,.5),slope))
    u=fn('ADD',fn('ADD',gradient,fn('MULTIPLY',lobe,.081)),m)
    ramp=add('ShaderNodeValToRGB')
    stops=ramp.color_ramp.elements
    ramp.color_ramp.interpolation='EASE'
    for i,(level,tint,power) in enumerate(colours):
        e=stops[0] if i==0 else stops[1] if i==1 else stops.new(level)
        e.position=level
        e.color=tuple(c*power for c in st.rgb(tint))+(1.,)
    link(u,ramp.inputs[0])
    link(ramp.outputs[0],emit.inputs[0])
    return mat,emit,movement


EMBER = ((0.,'4B1530',.28),(.17,'EB4535',.43),(.216,'EB6D3D',.362),
         (.231,'FFD68F',.85),(.25,'BC3032',.21),(.338,'3B314B',.17),
         (.483,'5F241F',.136),(.659,'F77549',.57),(.704,'FFD492',.86),
         (.721,'CF3937',.31),(.826,'491940',.21),(1.,'54182F',.29))
RIVER = ((0.,'2343A7',.34),(.19,'4AACD5',.24),(.28,'5467B6',.12),
         (.369,'85CFEE',.37),(.415,'BEE4FF',.84),(.431,'61BEFA',.68),
         (.483,'376CB9',.43),(.663,'141C4F',.14),(.817,'467DD3',.31),
         (.873,'85B5E0',.53),(1.,'151D4B',.16))
PEARL = ((0.,'644130',.25),(.199,'AD7A51',.39),(.235,'FFA265',.69),
         (.252,'FFE3BA',.77),(.276,'C6764E',.27),(.427,'2D3D54',.26),
         (.639,'346795',.347),(.814,'87C8D7',.79),(.827,'5A7E99',.36),
         (.866,'5C5A75',.27),(1.,'613C52',.41))


def reflection(owner, target, channel, distance, width, height, style,
               gain, slope, phase, velocity):
    """Place hardware on the actual specular ray. No camera-space keys.

    The backing offices are a second, more distant source of reflection.
    The changing screens extend only partway over the glazing and leave
    interrupted windows and a genuine unlit perimeter in the same panes.
    """
    from math import atan2
    wall,x,z=target
    start=V(wall.point(x,0.,z))
    normal=V((sin(wall.yaw),-cos(wall.yaw),0.))
    eye=st.S.camera.location.copy()
    if eye.length<25.:
        eye=V((0.,-74.8,13.9))
    ray=(start-eye).normalized().reflect(normal)
    yaw=atan2(ray.x,-ray.y)
    pos=start+ray*distance
    batch=Fabrication('LED return '+str(channel),tuple(pos),yaw)
    q=batch.box
    steel=paint('586371',.31,.58)
    shadow=paint('20262B',.41,.37)
    base=paint('3B434D',.31,.49)
    material,emit,movement=led(style,phase,slope,gain)
    owner.signs.append((emit,gain))
    owner.electrical.append((movement,phase,velocity,channel))
    q(shadow,0.,-.21,0.,width+.365,.39,height+.28)
    cols=max(3,round(width/.735))
    rows=max(5,round(height/.917))
    w,h=width/cols,height/rows
    for j in range(rows):
        z0=-height*.5+(j+.5)*h
        for i in range(cols):
            x0=-width*.5+(i+.5)*w
            q(material,x0,.02,z0,w-.013,.069,h-.015)
        if j%6==1:
            q(steel,0.,.095,z0-h*.5,width+.37,.13,.095)
    # Two runs of front structure mask different parts of each sign.
    for side in (-1.,1.):
        xx=side*(width*.5+.103)
        q(steel,xx,.133,0.,.147,.187,height+.55)
        q(lamp('FFD5AE' if side>0 else 'D7EDFF',gain*.73),
          xx,.253,-height*.251,.038,.074,height*.413)
        if side<0.:
            for k in range(5):
                z0=(-.5+k*.2)*height
                batch.pipe(steel,(xx,.462,z0),(xx+width*.26,.495,z0+.157*height),.085)
    q(shadow,.22*width,.237,0.,.148,.159,height+.184)
    batch.finish()

    tower=Fabrication('Opposite offices '+str(channel),tuple(pos+ray*16.),yaw+.058)
    b=tower.box
    rng=Random(615+channel)
    b(base,0.,-.469,0.,48.,.702,55.)
    for row in range(14):
        zz=-25.+row*3.8
        b(steel,0.,.05,zz,48.,.484,.42)
        tint=rng.choice(('9DBFE6','B5CCF3','FDC891','FFE0B5'))
        for k in range(28):
            xx=(k-13.5)*1.67
            b(shadow,xx-.8,.138,zz+1.57,.086,.292,3.38)
            if rng.random()<.51:
                continue
            power=rng.choice((.048,.081,.196,.32,.563,1.18))
            b(lamp(tint,power),xx,.068,zz+1.72,1.483,.227,2.76)
            if power>.18:
                b(lamp(tint,3.81),xx,.225,zz+2.772,1.16,.151,.089)
    tower.finish()
    return dict(plane=wall.form,source_centre=list(pos),width=width,height=height,
                target=list(start),colour_channel=channel,travel=velocity)


def pavilion_detail():
    f=Fabrication('Pavilion | copper apron, glazing and vent',(-8.54,134.,-22.61),-.252)
    copper=paint('577A73',.387,.496)
    zinc=paint('708781',.31,.59)
    brass=paint('AE935F',.26,.81)
    ash=paint('C4B493',.56,.09)
    shadow=paint('1B242A',.51,.21)
    b=f.box
    for sign in (-1.,1.):
        b(copper,0.,sign*3.85,-.128,11.49,.106,.177)
        f.pipe(zinc,(-5.793,sign*3.89,-.043),(5.793,sign*3.89,-.043),.054)
        for i in range(19):
            b(zinc,-5.5+i*.611,sign*3.874,-.179,.056,.116,.197)
        f.pipe(copper,(sign*5.18,-3.8,-.149),(sign*5.18,-3.8,-4.416),.092)
    for i in range(6):
        x=-4.3+1.69*i
        for side in (-1.,1.):
            b(ash,x+side*.59,-3.59,-1.57,.098,.216,1.83)
        b(shadow,x,-3.584,-1.57,.048,.065,1.51)
        b(copper,x,-3.58,-1.295,1.17,.064,.073)
        b(zinc,x,-3.596,-.689,1.32,.247,.097)
        b(ash,x,-3.642,-2.516,1.32,.347,.135)
    for x in (-1.23,-.005):
        b(ash,x,-.65,2.93,.087,.149,.635)
    f.pipe(brass,(-.62,0.,4.185),(-.62,0.,5.517),.032)
    for z,r in ((3.49,.312),(3.66,.222),(4.193,.182)):
        f.pipe(brass,(-.62,0.,z),(-.62,0.,z+.065),r,18)
    f.finish()


def deck_detail():
    f=Fabrication('Round pens and work lights')
    steel=paint('AFB2AE',.263,.75)
    lead=paint('333B49',.337,.32)
    black=paint('13171B',.42,.24)
    # Small clamps and feet break the regular rising outline of the rail.
    for k in range(11):
        x=-5.94+8.*k*11.88/86.
        f.box(steel,x,4.39,-1.042,.068,.065,.072)
        f.box(lead,x,4.39,-1.765,.085,.084,.074)
        if k in (1,3,8,9):
            f.box(black,x,4.304,-1.315,.144,.133,.202)
            f.box(steel,x,4.227,-1.311,.103,.035,.108)
    for x in (-4.58,-3.72,2.95,5.46):
        f.box(lead,x,3.835,-1.043,.357,.326,.136)
        f.box(black,x,3.662,-1.024,.334,.053,.126)
        f.box(lamp('FFDFB4' if x<0 else 'ADD9FA',1.11),x,3.628,-1.036,.229,.014,.042)
        for side in (-1.,1.):
            f.pipe(steel,(x+side*.171,3.847,-1.253),(x+side*.171,3.847,-1.015),.012)
    for i in range(3):
        path=[(-5.71+.343*k,4.182+.014*i,-1.381+.127*sin(k*.587+.163*i)) for k in range(34)]
        st.line('Feeder loom',path,.012,black,res=1)
    f.finish()


class Square:
    def source(self,name,pos,aim,gain,tint,span,channel,weight):
        light=st.area(name,pos,aim,gain,tint,span)
        self.lights.append((light,gain))
        self.modulators.append((channel,weight))
        return light

    def __init__(self):
        if verified()!=GPU:
            raise RuntimeError('Lost the verified Voyager GPU. Pause and tell the owner.')
        self.lights,self.signs,self.modulators,self.electrical=[],[],[],[]
        st.sky((.059,.104,.191),.55)
        # Keep the main broad sources in the same order as the first take.
        # Set-specific floods below give the surrounding architecture its own
        # incident light without increasing the drive of the crystal lamps.
        for spec in (
            ('East wall',(-13.,-14.,8.7),(0.,0.,3.1),1262.,'C6E8FF',(5.1,13.5),0,.65),
            ('Light from avenue',(12.3,-11.,-4.3),(0.,0.,3.2),1167.,'FDBC8B',(4.8,10.4),6,.73),
            ('Deck wash',(-2.9,-3.34,-1.26),(0.,0.,3.1),78.,'86A9EF',(1.38,.52),4,.54),
            ('Far work lights',(3.74,3.7,-.97),(0.,0.,3.04),121.,'EAD8B9',(1.44,.47),7,.57),
            ('Cloud return',(1.43,-3.2,21.8),(0.,0.,.6),683.,'B6D0F3',(18.,12.),0,0.),
        ):
            self.source(*spec)
        # At the supported station the horizontal ordering is a shallow
        # return, a receding hotel, the narrow steel reveal, offices on
        # another block, and an angled mirror over the right corner.
        glass = Frontage('Glass ribbon',(-31.055,87.656,-10.69),-.216,
                          13,3.846,1.511,121,range(-7,8),self)
        tip=glass.point(glass.length,0.,0.)
        side = Frontage('Receding side',tip,1.568,
                         13,3.846,1.511,358,range(-7,8),self)
        court = Frontage('Masonry court',(-20.374,221.8,-30.614),.514,
                          12,3.136,1.661,216,range(-10,11),self)
        centre = Frontage('Steel reveal',(-2.122,146.4,-20.766),-.397,
                           3,3.874,1.447,39,range(-9,10),self)
        far = Frontage('Trading floor',(-5.71,287.,-40.813),-.076,
                        22,3.923,1.443,84,range(-11,12),self)
        edge = Frontage('Polished chamfer',(8.381,99.14,-13.484),-.293,
                         1,3.964,1.538,987,range(-7,8),self)
        corner = Frontage('Uptown corner',edge.point(edge.length,0.,0.),.232,
                           11,3.964,1.459,11,range(-7,8),self)
        distance = Frontage('Far setback',(-45.2,362.,-51.21),.042,
                             30,3.828,1.598,541,range(-11,12),self)
        walls=(glass,side,court,centre,far,edge,corner,distance)
        self.info=dict(buildings=[w.info for w in walls],roof=lantern(),deck=terrace(),
                       atmosphere_per_m=.00155,reference='Jtalvy overall, November 2025',
                       fit='Estimated elevated bearing, wall offsets, colours and occupancy')
        pavilion_detail()
        deck_detail()
        air()
        self.info['returns']=[
            reflection(self,(glass,glass.length-1.085,1.67),0,
                       61.,6.25,19.3,EMBER,2.74,.34,.031,-.119),
            reflection(self,(court,7.93,2.34),2,
                       89.,13.36,28.4,PEARL,1.04,-.38,-.214,.164),
            reflection(self,(far,18.37,2.59),4,
                       141.,13.8,38.5,RIVER,.83,.41,.142,-.105),
            reflection(self,(edge,.779,1.92),6,
                       58.,4.49,22.7,EMBER,1.47,-.235,.091,-.17),
            reflection(self,(corner,2.52,1.23),7,
                       72.,10.86,19.61,RIVER,2.46,-.55,-.175,.196),
        ]
        # Illumination falls on the walls, mullions, aprons, local flags
        # and desk fronts at different angles. No window changes occupancy.
        glass.wash('Slate edge', (16.,-8.75,2.7), (19.4,0.,1.8),
                   1178.,'C1DEF9',(4.,9.27),0,.94)
        glass.wash('Left screen', (22.,-7.31,-6.), (18.1,0.,-.57),
                   763.,'FF935F',(3.66,7.),0,1.09)
        side.wash('Corner spill',(6.5,-7.,5.7),(6.8,0.,2.3),
                  823.,'B4DCFF',(5.,9.),3,.94)
        court.wash('Brick across the street', (2.,-9.51,-3.71), (6.6,0.,3.8),
                   1617.,'D0DFFF',(6.,12.),2,.77)
        court.wash('Canopy light on brick', (16.64,-7.67,5.3), (12.36,0.,-.47),
                   757.,'FFA474',(6.71,3.68),5,.9)
        centre.wash('Service return',(-1.94,-7.25,3.4),(3.3,0.,-.397),
                    486.,'98BADC',(3.66,8.),3,.31)
        far.wash('Uplight on distant windows',(15.4,-12.42,-5.63),(16.,0.,3.42),
                 1794.,'ACC4EC',(8.,10.),4,.44)
        corner.wash('Upper amber',(-2.,-7.1,9.04),(3.17,0.,1.71),
                    961.,'FFCD96',(3.6,7.23),7,.79)
        corner.wash('East edge',(6.18,-7.81,-4.21),(2.33,0.,1.39),
                    1432.,'A6D1F8',(4.08,9.4),7,.92)
        for spec in (
            ('Raking copper light',(-2.6,126.4,-15.81),(-8.1,133.,-21.13),
             981.,'9CCFF4',(3.4,5.8),2,.77),
            ('Light across cornice',(-15.42,132.38,-17.81),(-9.33,133.,-19.48),
             215.,'FFBD72',(1.96,2.6),1,.7),
            ('Light under eaves',(-7.08,128.11,-26.3),(-9.33,130.5,-23.41),
             101.,'F8CA9E',(2.06,1.35),1,.42),
            ('Outboard rail spill',(-7.05,1.27,.9),(-4.05,3.74,-1.35),
             169.,'FFD0A0',(2.34,1.16),6,.96),
            ('Back rail spill',(6.64,4.88,1.04),(1.86,3.27,-1.26),
             267.,'B4D7FF',(2.71,1.15),7,.96),
            ('Deck fill',(-.85,5.81,2.34),(0.,3.74,-1.23),
             102.,'9FB7D8',(5.44,1.08),8,.84),
            ('Low work lamp',(2.74,3.58,-.96),(1.21,2.15,-1.86),
             11.,'FFE0AA',(.416,.194),9,.31),
        ):
            self.source(*spec)

    def step(self,j):
        t=(j-72.)/24.
        # A common source drives the soft spill and the moving reflected
        # detail. The latter is bent and obscured by the actual glass.
        amounts=[.946+.189*cos(2.156*t-.624*i)+.118*sin(1.39*t+1.451*i)
                 for i in range(10)]
        for (emit,gain),(phase,origin,velocity,channel) in zip(self.signs,self.electrical):
            emit.inputs[1].default_value=gain*amounts[channel]
            phase.outputs[0].default_value=origin+velocity*t
        for (light,gain),(channel,weight) in zip(self.lights,self.modulators):
            light.data.energy=gain*(1.+weight*(amounts[channel]-1.))
        return amounts




