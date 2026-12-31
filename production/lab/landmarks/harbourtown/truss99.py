"""99c. Surveyed context east and west of the House for Voyager tests.

Call build() once after harbourtown.city4.build() in a new scene.
No camera, water, time, frame or world changes. See Truss99.md.
"""
from math import cos, sin, pi, radians
from random import Random
from harbourtown.city4 import b

# The position of the optic from mapped.earth / OSM 6086844044 is
# distinct from the surveyed GNSS antenna at the southwest end.
_LIGHT = b.xy(-33.85475,151.22590)
_CORS = b.xy(-33.855052058,151.225250928)
_NE = (cos(radians(39.)),sin(radians(39.)))
_FOOT = .3048
_CENTRES = (198.+7./12.)*_FOOT
_STEEL = (193.+7./12.)*_FOOT
_DEPTH = (34.+10./12.)*_FOOT
_TRACK = 98.5*_FOOT
_WIDTH = 160.*_FOOT
# Bridge centreline. OSM way 382401361 bounds at southern pylon.
_PYLON = b.xy(-33.85453875,151.20926035)
# Southern end of the surveyed straight carriageway (171978153).
_SOUTH = b.xy(-33.8569318,151.2077178)
_AXIS = tuple((a-q)/b.gap(_PYLON,_SOUTH) for a,q in zip(_PYLON,_SOUTH))
# The truss seats enter the landward side of the masonry pier.
_JOINT = b.drift(_PYLON,_AXIS,-14.2)
_APPROACH = b.drift(_JOINT,_AXIS,-5.*_CENTRES)


def _fort(x,y,z):
    return (*b.drift(_LIGHT,_NE,x,y),z)


def _deck(x,y=0.,h=0.):
    # Approximate absolute approach RL. Up to the north at 1 in 40.
    return (*b.drift(_APPROACH,_AXIS,x,y),43.2+x/40.+h)


def witnesses():
    """World-space points for the director's camera projection. Metres."""
    pts = {
        'Fort | station': (*_CORS,5.13),
        'Fort | western slip wall': _fort(-73.,12.,3.52),
        'Fort | southwest bastion': _fort(-77.,-7.,5.23),
        'Fort | front of bastion': _fort(-70.,-14.3,5.23),
        'Fort | southwest waterline': _fort(-70.,-14.3,0.),
        'Fort | east crest': _fort(-20.,-14.,5.6),
        'Fort | palm': _fort(-39.,9.4,12.6),
        'Fort | staff': _fort(-59.,-7.,16.6),
        'Fort | optic': (*_LIGHT,19.),
        'Fort | north parapet': _fort(5.,7.6,15.38),
        'Fort | south parapet': _fort(-5.,-7.6,15.38),
        'Fort | northeast waterline': _fort(5.6,8.4,0.),
        'Bridge | pylon outside study': (*_PYLON,89.),
        'Bridge | retaining wall': _deck(-145.,-23.8,1.2),
    }
    for i in range(6):
        for sign in (-1,1):
            pts['Bridge | road %s %d'%('east' if sign<0 else 'west',i)] = _deck(
                i*_CENTRES,sign*_WIDTH*.5,1.25)
        pts['Bridge | bottom chord %d'%i] = _deck(i*_CENTRES,-.5*_TRACK,-2.42-_DEPTH)
    return pts


class Fabric:
    def __init__(self, scale):
        self.items = []

        def paint(label, colour, spill, rough=.69, metal=0., grain=None):
            m = b.bpy.data.materials.new('Dawes | '+label)
            m.use_nodes = True
            m.diffuse_color = (*colour,1.)
            if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):
                m.cycles.emission_sampling = 'NONE'
            tree = m.node_tree
            link, node = tree.links.new,tree.nodes.new
            bs = tree.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = (*colour,1.)
            bs.inputs['Roughness'].default_value = rough
            bs.inputs['Metallic'].default_value = metal
            bs.inputs['Emission Color'].default_value = (*spill,1.)
            bs.inputs['Emission Strength'].default_value = scale
            if grain:
                n = node('ShaderNodeTexNoise')
                n.inputs['Scale'].default_value = grain
                n.inputs['Detail'].default_value = 3.
                link(node('ShaderNodeNewGeometry').outputs['Position'],n.inputs['Vector'])
                v = node('ShaderNodeMapRange')
                v.inputs['From Min'].default_value = .26
                v.inputs['From Max'].default_value = .74
                v.inputs['To Min'].default_value = .44*scale
                v.inputs['To Max'].default_value = 1.49*scale
                link(n.outputs['Fac'],v.inputs['Value'])
                link(v.outputs[0],bs.inputs['Emission Strength'])
            self.items.append(m)
            return len(self.items)-1

        self.shadow = paint('Shadow',(.033,.03,.029),(.0017,.0018,.0021))
        self.stone = [paint('Sydney sandstone %d'%i, tuple(t*a for a in (.363,.321,.263)),
                            tuple(t*a for a in (.023,.019,.016)),grain=.64)
                      for i,t in enumerate((.761,.875,.933,1.,1.105,1.23))]
        self.wet = paint('Tidal stain',(.088,.067,.058),(.006,.005,.0049),.46,grain=.84)
        self.course = paint('Sandstone coping',(.443,.401,.327),(.044,.038,.031),grain=.53)
        self.granite = paint('Granite pier',(.28,.267,.254),(.015,.014,.014),grain=.26)
        self.iron = paint('Steel',(.088,.101,.122),(.0058,.0072,.0091),.42,.41)
        self.edge = paint('Girder flange',(.202,.222,.238),(.015,.018,.024),.3,.39)
        self.curb = paint('Edge concrete',(.34,.32,.272),(.024,.022,.019),grain=.31)
        self.pale = paint('Painted fitting',(.62,.59,.514),(.074,.066,.052),.41,.22)
        self.wood = paint('Old timber',(.11,.067,.045),(.0086,.0059,.0043))
        self.garden = paint('Battery grass',(.064,.096,.023),(.005,.0076,.003),grain=.691)
        self.glass = paint('Lantern glass',(.115,.142,.176),(.042,.061,.073),.21,.18)
        self.soffit = paint('Soffit',(.057,.046,.042),(.0036,.0033,.0034),grain=.24)
        self.light = paint('Road lamp',(.831,.803,.73),(5.81,4.62,3.21),.22)
        self.rim = paint('Lamp downlight',(.632,.552,.416),(.775,.52,.256),.29)
        self.window = paint('Inside barracks',(.674,.537,.408),(.282,.154,.074),.39)
        self.beacon = paint('K2666 glass core',(.597,.71,.82),(.091,.104,.119),.26)
        self.navigation = paint('Deck marker housing',(.117,.129,.159),(.028,.028,.027),.28)


def _box(work,mat,at,axis,w,d,lo,hi,top=None):
    work.solid(mat,b.square(at,w,d,axis),lo,hi,top)


def _angle(c,a,r,z):
    return (c[0]+r*cos(a),c[1]+r*sin(a),z)


def _rate(a,q,t):
    return tuple(x+t*(y-x) for x,y in zip(a,q))


def _course_wall(work,outline,base,top,seed):
    """Blocks on the exposed perimeter, with alternating joints and wet foot."""
    p = work.p
    r = Random(seed)
    ring = b.clean([_fort(a,q,base)[:2] for a,q in outline])
    work.solid(p.wet,ring,base,top,p.garden)
    for w in b.faces(work,ring):
        if .99*w.n[0]+.21*w.n[1] < -.33:
            continue
        low = max(.326,base)
        count = max(1,round((top-.174-low)/.482))
        pitch = (top-.174-low)/count
        for j in range(count):
            z = low+j*pitch
            x = 0.
            while x<w.span-.035:
                x1 = min(w.span,x+r.uniform(.72,1.72))
                mat = (p.wet if z<.74 else r.choice(p.stone[:3] if z<1.31 else p.stone))
                w.panel(mat,x+.011,x1-.012,z+.011,z+pitch-.004,r.uniform(.019,.039))
                x = x1
        w.lip(p.course,0.,w.span,top,.0,.123,.18)
    return ring


def _tower(work):
    p = work.p
    c = _LIGHT
    # Four large embrasures with glazed timber returns. Leave the recesses
    # open all the way through the front masonry. Ground course is dark.
    rng = Random(1858)
    step = pi/32.
    base = -.023
    levels = (-1.48,.34,.92,1.39,1.86,2.33,2.8,3.27,3.74,4.21,4.68,5.15,
              5.62,6.09,6.56,7.03,7.5,7.97,8.44,8.91,9.38,9.85,10.32,
              10.79,11.26,11.73,12.2,12.67,13.14,13.61,14.08,14.55,15.02,15.38)
    def curve(a,z,dr=0.):
        return _angle(c,a,10.33-.108*z+dr,z)
    for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
        for i in range(64):
            if 7.5<=lo<9.85 and i%16 in (0,1,14,15):
                continue
            a = base+i*step
            m = p.wet if lo<.65 else p.course if lo>=15.02 else rng.choice(p.stone)
            work.plane(m,[curve(a,lo),curve(a+step,lo),curve(a+step,hi),curve(a,hi)])
        if lo >= 1. or lo < .34:
            for i in range(64):
                if 7.5<=lo<9.85 and i%16 in (0,1,14,15):
                    continue
                a = base+i*step
                work.plane(p.stone[0],[curve(a,hi-.022,.009),curve(a+step,hi-.022,.009),
                                      curve(a+step,hi,.009),curve(a,hi,.009)])
    for i in range(4):
        a = base+i*pi*.5
        def bay(w,h,d):
            return (*b.drift(c,(cos(a),sin(a)),d,w),h)
        jamb = [bay(v,h,7.93) for v,h in ((-.722,7.64),(.722,7.64),(.722,9.65),(-.722,9.65))]
        work.plane(p.shadow,jamb)
        for side in (-1,1):
            low = curve(a+side*2.*step,7.5)
            high = curve(a+side*2.*step,9.85)
            work.plane(p.stone[0],[low,high,bay(side*.722,9.65,7.93),bay(side*.722,7.64,7.93)])
        for z,h in ((7.5,7.64),(9.85,9.65)):
            face = [curve(a+k*step,z) for k in range(-2,3)]
            work.plane(p.stone[1],face+[bay(.722,h,7.93),bay(-.722,h,7.93)])
        for v in (-.58,0.,.58):
            work.beam(p.wood,bay(v,7.66,7.96),bay(v,9.63,7.96),.088)
        for z in (7.91,8.42,8.96,9.48):
            work.beam(p.wood,bay(-.6,z,7.96),bay(.6,z,7.96),.072)
    # Broad open platform and the much narrower brick light pedestal.
    work.post(p.stone[1],c,13.81,14.11,8.76,48)
    work.post(p.stone[2],c,14.06,15.38,8.38,48)
    for i in range(64):
        a = base+i*step
        def lip(z,r):
            return _angle(c,a,r,z),_angle(c,a+step,r,z)
        q0,q1 = lip(15.18,8.86)
        v0,v1 = lip(15.38,8.86)
        k0,k1 = lip(15.38,8.18)
        work.plane(p.course,[q0,q1,v1,v0])
        work.plane(p.stone[4],[v0,v1,k1,k0])
    work.post(p.pale,c,15.1,17.62,1.41,24)
    work.post(p.course,c,17.58,17.96,1.81,24)
    work.post(p.iron,c,17.95,18.26,.88,12)
    work.post(p.glass,c,18.25,18.83,.77,12)
    work.post(p.beacon,c,18.81,19.21,.547,12)
    work.post(p.iron,c,19.2,19.31,.844,12)
    work.loft(p.iron,[(*v,19.31) for v in b.ellipse(c,.833,.833,12)],
              [(*v,19.72) for v in b.ellipse(c,.184,.184,12)])
    work.post(p.iron,c,19.7,20.12,.05)
    for i in range(12):
        a = b.TAU*i/12.
        pt = _angle(c,a,1.57,18.91)
        work.beam(p.iron,pt,_angle(c,a,1.57,17.86),.049)
        work.beam(p.iron,pt,_angle(c,a+b.TAU/12.,1.57,18.91),.041)
        if i%2==0:
            work.beam(p.iron,_angle(c,a,.75,18.15),_angle(c,a,.75,19.24),.063)


def _island(work):
    p = work.p
    pos = lambda a,q: _fort(a,q,0.)[:2]
    def slab(m,a,q,x,y,lo,hi,top=None):
        _box(work,m,pos(a,q),_NE,x,y,lo,hi,top)
    def rail(m,a,q,d):
        work.beam(m,_fort(*a),_fort(*q),d)
    # Lower island, rubble, wet ditch, northwest forecourt, slip and wharf.
    _course_wall(work,[(-76.,-4.),(-71.,-12.),(-67.,-14.),(-8.,-14.),
        (2.,-10.),(6.,-6.),(7.,7.),(-3.,13.),(-9.,15.5),(-62.,15.5),
        (-72.,13.),(-77.,6.)],-2.3,1.43,1091)
    rng = Random(741)
    for i in range(75):
        x = -70.+i*.913
        y = -17.3+rng.uniform(-.44,.44)
        _box(work,p.wet,pos(x,y),
             (cos(.63+.17*sin(i)),sin(.63+.17*sin(i))),rng.uniform(.67,1.67),
             rng.uniform(.52,1.56),-1.64,rng.uniform(-.24,.359))
    slab(p.granite,-34.,14.96,53.,.89,1.41,2.73,p.course)
    slab(p.stone[2],-69.,9.1,11.,7.3,1.35,1.78)
    slab(p.stone[3],-73.,9.,1.,8.3,1.71,3.54)
    slab(p.stone[2],-68.,12.55,10.,.72,1.71,3.49)
    for y in (12.74,15.63):
        slab(p.stone[1],-71.,y,10.,.782,-.42,2.84)
    # Wharf position is schematic. All western details are on the back.
    slab(p.wood,-25.,19.95,21.,2.8,.78,1.39)
    slab(p.wood,-25.,17.8,3.2,7.46,1.15,1.41)
    for i in range(9):
        for y in (18.73,21.48):
            work.post(p.wood,pos(-35.+2.5*i,y),-1.31,2.97,.159,8)
    # Grass gun platform, slanted parapet and nine open notches.
    slab(p.stone[1],-35.,-6.64,59.8,14.2,1.42,3.82,p.garden)
    _course_wall(work,[(-66.,-14.),(-7.,-14.),(-6.81,-12.29),(-66.,-12.29)],-1.76,4.496,312)
    for i in range(10):
        x = -66.+i*59./9.
        left,right = max(-66.,x-2.41),min(-7.,x+2.41)
        low = [pos(left,-14.),pos(right,-14.),pos(right+.481,-12.28),pos(left-.481,-12.28)]
        up = [pos(left+.367,-14.),pos(right-.367,-14.),pos(right+.292,-12.28),pos(left-.292,-12.28)]
        work.loft(p.stone[3+i%2],[(*t,4.47) for t in low],[(*t,5.592) for t in up],p.course)
        rail(p.stone[1],(left+.2,-14.023,5.04),(right-.2,-14.023,5.04),.038)
    # Single semicircular bastion beyond the row of guns.
    bastion = [(-67.5+10.2*cos(pi*.5+i*pi/20.),-4.24+10.2*sin(pi*.5+i*pi/20.))
               for i in range(21)]+[(-63.8,-14.44),(-63.8,5.96)]
    _course_wall(work,bastion,-1.76,5.22,742)
    work.post(p.curb,pos(-69.,-4.36),5.16,5.39,2.81,18)
    # Single-storey sandstone barracks and two end rooms, dark membrane.
    slab(p.stone[2],-35.,3.14,48.,7.4,1.4,5.89)
    for x,z in ((-9.25,5.71),(-61.,5.36)):
        slab(p.stone[3],x,5.9,6.77,10.11,1.38,z,p.soffit)
        for k in (-1.,0.,1.):
            slab(p.shadow,x+k*1.084,10.977,.21,.069,3.71,4.37)
    for side in (-1.,1.):
        work.plane(p.soffit,[_fort(x,y,z) for x,y,z in (
            (-59.3,3.14,6.631),(-10.7,3.14,6.631),(-10.7,3.14+side*3.96,5.786),
            (-59.3,3.14+side*3.96,5.786))])
    for i in range(12):
        x = -57.2+i*3.96
        slab(p.window if i in (1,8) else p.shadow,x,6.867,1.12,.081,2.36,4.44)
        slab(p.stone[0],x,6.85,1.33,.149,4.44,4.59)
        slab(p.wood,x,6.943,.088,.091,2.36,4.44)
    _tower(work)
    # Wind-disturbed foliage silhouettes with visible branches. Fixed through
    # the take. Tree positions are informed by the conservation inventory.
    c = pos(-16.9,-7.6)
    shoulder = (*c,6.32)
    work.beam(p.wood,(*c,3.59),shoulder,.55,.67,6)
    for i in range(9):
        a = b.TAU*i/9.
        tip = _angle(c,a,rng.uniform(1.3,3.31),rng.uniform(7.42,9.76))
        work.beam(p.wood,shoulder,tip,.218,.402)
        b.clump(work,tip,rng.uniform(1.82,2.8),rng.uniform(1.62,2.71),
                rng.uniform(1.13,1.779),p.garden,rng)
        for j in (-.34,.42):
            twig = _angle(tip,a+j,rng.uniform(1.29,2.016),tip[2]+rng.uniform(-.92,.824))
            b.clump(work,twig,1.096,.787,.779,p.garden,rng)
    root = _fort(-39.,9.4,1.25)
    tip = _fort(-39.2,9.,11.05)
    work.beam(p.wood,root,tip,.38,.724,7)
    for i in range(21):
        a = b.TAU*i/21.
        h = 11.61+rng.uniform(-.217,1.23)
        end = _angle(tip,a,rng.uniform(2.42,3.54),h-rng.uniform(1.1,2.91))
        pair = [_angle(tip,a+d,1.44,h) for d in (-.19,.19)]
        work.plane(p.garden,[tip,*pair])
        work.plane(p.garden,[end,*pair])
    work.post(p.pale,_CORS,1.78,5.08,.106,8)
    work.pin(p.pale,_CORS,5.13,.136)
    rail(p.pale,(-59.,-7.,3.8),(-59.,-7.,16.6),.157)
    rail(p.pale,(-59.,-8.79,14.01),(-59.,-5.21,14.01),.111)
    for v in (-8.79,-5.21):
        rail(p.iron,(-59.,v,14.01),(-59.,-7.,16.21),.037)
        rail(p.iron,(-59.,v,14.01),(-59.,v,4.03),.029)
    work.flush('Mat-te-wan-ye | front battery and Martello',6086844044)


def _approach(work):
    """Five straight spans between Cumberland Street and the southern pier."""
    p = work.p
    half = _WIDTH*.5
    web = _TRACK*.5
    upper, lower = -2.42,-2.42-_DEPTH

    def beam(m,x,y,a,g,r,h,t):
        work.beam(m,_deck(x,y,a),_deck(g,r,h),t)

    def block(m,x,q,y,h,lo,hi):
        shape = [(x,y),(q,y),(q,h),(x,h)]
        work.loft(m,[_deck(a,w,lo) for a,w in shape],
                    [_deck(a,w,hi) for a,w in shape])

    def shoe(x,y,z0,z1,w,d,m):
        _box(work,m,_deck(x,y)[:2],_AXIS,w,d,_deck(x,y,z0)[2],_deck(x,y,z1)[2])

    # Landward retaining bays up to the southernmost bearing.
    # Stop north of the Argyle cut and continue the deck to the edge.
    block(p.granite,-192.,1.26,-22.6,22.6,-41.,-1.2)
    for h in (-2.41,-4.029,-10.066):
        block(p.curb,-192.,1.25,-22.89,-22.45,h-.166,h)
    for i in range(19):
        x = -189.+10.4*i
        block(p.curb,x,x+.84,-23.02,-22.41,-18.,-3.41)
        block(p.soffit,x+1.29,x+9.82,-22.71,-22.43,-10.23,-5.01)
        for dx in (1.52,4.34,7.14):
            block(p.granite,x+dx,x+dx+2.43,-22.84,-22.68,-10.,-5.57)
    # Independent tapered piers and pairs of cast seats. Footings extend
    # below grade to meet the separate NSW-contour mesh.
    for i in range(6):
        at = i*_CENTRES
        for side in (-1.,1.):
            y = side*web
            c = _deck(at,y)[:2]
            k = _deck(at,y,lower-1.17)[2]
            dx,dy = 14.*_FOOT,17.5*_FOOT
            foot = b.square(c,dx+2.63,dy+2.63,_AXIS)
            neck = b.square(c,dx,dy,_AXIS)
            work.loft(p.granite,[(*v,1.12) for v in foot],[(*v,k) for v in neck])
            for z,a,d in ((-1.93,.43,.23),(-1.44,.88,.61),(-1.11,.556,.14)):
                shoe(at,y,lower+z,lower+z+d,dx+a,dy+a,p.curb)
            for u in (-.5,.5):
                offset = at+u*(_CENTRES-_STEEL)
                shoe(offset,y,lower-1.,lower-.153,1.24,2.21,p.iron)
                shoe(offset,y,lower-.74,lower-.597,1.456,2.34,p.edge)
    # Slab and a pair of outer walkways. The lower flange and adjacent
    # frame are separate on both sides so there is sky through the steel.
    end = 5.*_CENTRES
    block(p.soffit,-192.,end,-half,half,-1.075,-.16)
    block(p.iron,-192.,end,-half,half,-.175,.0)
    for side in (-1.,1.):
        y = side*half
        for offset in (.0,.46,.97):
            beam(p.edge,-192.,y,offset,end,y,offset,.117 if offset>.31 else .37)
        for i in range(242):
            x = -192.+i*(end+192.)/241.
            beam(p.iron,x,y,.0,x,y,1.168,.086)
        beam(p.curb,-192.,side*(half-2.82),.33,end,side*(half-2.82),.33,.548)
        for dy in (.235,1.056):
            k = side*(half-dy)
            beam(p.edge,-192.,k,-.843,end,k,-.843,.147)
        # Screening above the pedestrian parapet.
        for h in (1.257,2.264):
            beam(p.iron,-192.,y,h,end,y,h,.065)
        for i in range(80):
            x = -192.+i*(end+192.)/80.
            beam(p.iron,x,y,.065,x,y,2.288,.097)
    for y in (-19.42,-10.33,-4.36,4.36,10.33,19.42):
        beam(p.iron,.0,y,-1.25,end,y,-1.25,.67)
    for i in range(5):
        x0 = i*_CENTRES+.5*(_CENTRES-_STEEL)
        step = _STEEL/6.
        for j in range(7):
            x = x0+j*step
            for side in (-1.,1.):
                y = side*web
                beam(p.iron,x,y,lower,x,y,upper,.524)
                for h in (upper,lower):
                    shoe(x,y,h-.493,h+.474,1.04,.845,p.iron)
                    if j<6:
                        beam(p.iron,x,y,h,x+step,y,h,.716 if h==upper else .67)
                        beam(p.edge,x,y+.297*side,h+.254,
                             x+step,y+.297*side,h+.254,.115)
                if j<6:
                    h,d = (upper,lower) if j%2==0 else (lower,upper)
                    beam(p.iron,x,y,h,x+step,y,d,.612)
                    beam(p.edge,x,y+.268*side,h+.19,x+step,y+.268*side,d+.19,.084)
                beam(p.iron,x,y,upper,x,side*(half-.441),-.74,.481)
                beam(p.iron,x,y,lower+1.3,x,side*(web-8.93),upper,.298)
            beam(p.iron,x,-half,-1.73,x,half,-1.73,1.117)
            beam(p.edge,x,-half,-1.258,x,half,-1.258,.216)
            beam(p.iron,x,-web,lower+.183,x,web,lower+.183,.29)
            if j in (0,6):
                for y in (-web,web):
                    beam(p.iron,x,y,upper,x,-y,lower,.338)
            if j<6:
                for y in (-web,web):
                    beam(p.iron,x,y,upper,x+step,-y,upper,.246)
    # Two western rail lines, overhead wire and rectangular steel gantries.
    for y in (15.09,19.21):
        for delta in (-.7175,.7175):
            beam(p.edge,-192.,y+delta,.157,end,y+delta,.157,.139)
        beam(p.iron,-192.,y,5.15,end,y,5.15,.046)
    for i in range(-6,10):
        x = (i+.5)*.5*_CENTRES
        for y in (12.7,21.41):
            beam(p.iron,x,y,.0,x,y,6.64,.249)
            beam(p.edge,x,y,5.7,x,17.033,6.473,.117)
        beam(p.iron,x,12.66,6.6,x,21.65,6.6,.341)
    # Warm road lamps on standards, lighter fittings on the outer walk.
    # They remain individual sources on the near and far deck.
    for i in range(-6,10):
        x = (i+.022)*_CENTRES*.5
        for side in (-1.,1.):
            y = side*11.914
            beam(p.edge,x,y,.0,x,y,8.76,.158)
            beam(p.edge,x,y,8.74,x,y-side*1.87,9.27,.125)
            y -= side*1.96
            shoe(x,y,9.176,9.419,.718,1.085,p.edge)
            shoe(x,y,9.032,9.197,.532,.926,p.light)
            if side<0.:
                y = side*(half-.45)
                beam(p.iron,x,y,.0,x,y,4.682,.106)
                shoe(x,y,4.54,4.819,.495,.573,p.rim)
                shoe(x,y,4.8,4.923,.616,.624,p.edge)
    work.flush('Dawes Point | five approach spans',171978153)


def build(light_scale=1.,fort=True,bridge=True):
    """Build static context. Optionally separate the two tests, one per scene."""
    b._worker()
    name = 'Warrane | eastern sightline'
    if b.bpy.data.collections.get(name):
        raise RuntimeError('Use a fresh scene for each study')
    if not b.isfinite(light_scale) or light_scale<0.:
        raise ValueError('Invalid fixture and spill scale')
    target = b.bpy.data.collections.new(name)
    b.bpy.context.scene.collection.children.link(target)
    target['map'] = '© OpenStreetMap contributors. ODbL 1.0. https://www.openstreetmap.org/copyright'
    target['datum'] = 'Fort levels from NSW DECC survey, 2008. Interpreted plan and architectural detail.'
    materials = Fabric(light_scale)
    work = b.Work(target,materials,'Sydney Harbour context')
    if fort:
        _island(work)
    if bridge:
        _approach(work)
    return dict(meshes=len(work.objects),faces=work.total,fort=fort,bridge=bridge,
                light_scale=light_scale,witnesses=witnesses())
