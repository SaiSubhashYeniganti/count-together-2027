"""Sydney, 99c. Metric harbour elevations. No images or time-dependent choices.

Use only from the verified Voyager shot worker. See City4.md for references,
scope and the limitations of the plan data and inferred sections.
"""
from importlib.util import module_from_spec, spec_from_file_location
from math import ceil, cos, hypot, pi, sin
from pathlib import Path
from random import Random

# Isolate the previous construction register so both studies remain importable
# together. city3 performs its own worker check before importing Blender.
_spec = spec_from_file_location('_warrane_for_99c', str(Path(__file__).with_name('city3.py')))
b = module_from_spec(_spec)
_spec.loader.exec_module(b)
_oldwall, _oldtree, _oldcity = b.envelope, b.tree, b.architecture

_PIANO = (1068760240, 1068760241, 1068760242)
_SHANGRI = 335697864
_FOUR_SEASONS = 538102315
_HIGHGATE = 335696954
_CROWN = 786410713
_SHORT = 786410714
_PODIUM = 581013658


def _harbour(xy):
    # Fixed map sector through Bennelong Point to Millers Point. Includes
    # ample returns for laterally displaced observers and reflected rays.
    x, y = xy
    return abs(.934*y - .357*x + 38.) < 338. and y < 130.


class Fabric(b.Surface):
    """Glass is a single thin optical layer. Back pans, room walls, drapes,
    cove fittings, balconies, jambs and transoms sit at their own depths.
    """
    def __init__(self, scale):
        super().__init__(scale)

        def material(name, base, rough, metal, fill, mottling=0., transmission=None):
            m = b.bpy.data.materials.new('WH4 | ' + name)
            m.use_nodes = True
            m.diffuse_color = (*base, 1.)
            if hasattr(m, 'cycles') and hasattr(m.cycles, 'emission_sampling'):
                m.cycles.emission_sampling = 'NONE'
            tree = m.node_tree
            link, node = tree.links.new, tree.nodes.new
            bs = tree.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = (*base, 1.)
            bs.inputs['Roughness'].default_value = rough
            bs.inputs['Metallic'].default_value = metal
            bs.inputs['Emission Color'].default_value = (*fill, 1.)
            bs.inputs['Emission Strength'].default_value = scale
            if mottling:
                # Low-frequency variation in diffuse spill, world metres.
                n = node('ShaderNodeTexNoise')
                n.inputs['Scale'].default_value = mottling
                n.inputs['Detail'].default_value = 2.3
                link(node('ShaderNodeNewGeometry').outputs['Position'], n.inputs['Vector'])
                t = node('ShaderNodeMapRange')
                t.inputs['From Min'].default_value = .17
                t.inputs['From Max'].default_value = .83
                t.inputs['To Min'].default_value = .38*scale
                t.inputs['To Max'].default_value = 1.62*scale
                link(n.outputs['Fac'], t.inputs['Value'])
                link(t.outputs[0], bs.inputs['Emission Strength'])
            if transmission:
                # Keep nearby panes and the reflected skyline coherent. Increase
                # reflection towards tangency. No refraction of a distant thin pane.
                v = node('ShaderNodeBsdfTransparent')
                v.inputs['Color'].default_value = (*transmission, 1.)
                f = node('ShaderNodeFresnel')
                f.inputs['IOR'].default_value = 1.51
                w = node('ShaderNodeMath')
                w.operation = 'MULTIPLY_ADD'
                w.inputs[1].default_value = .78
                w.inputs[2].default_value = .20
                link(f.outputs[0], w.inputs[0])
                mix = node('ShaderNodeMixShader')
                link(w.outputs[0], mix.inputs[0])
                link(v.outputs[0], mix.inputs[1])
                link(bs.outputs[0], mix.inputs[2])
                link(mix.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
            self.items.append(m)
            return len(self.items)-1

        self.pan = [
            material('Recess in steel', (.029,.055,.083), .24,.53,(.006,.011,.018),.051),
            material('Grey green backpan', (.043,.075,.077), .26,.46,(.010,.016,.018),.046),
            material('Cut aluminium', (.12,.161,.205), .29,.74,(.016,.023,.031),.032),
            material('Under slab', (.051,.047,.048), .53,.12,(.005,.006,.008),.06),
            material('Bronze insulated panel', (.125,.092,.072), .28,.59,(.019,.015,.014),.052)
        ]
        self.cap = material('Folded alloy', (.42,.47,.53), .24,.68,(.046,.054,.064),.039)
        self.steel4 = material('Vent blades', (.19,.204,.212), .28,.58,(.018,.023,.026),.042)
        self.ashlar = material('Quarry blocks', (.445,.305,.175), .69,0.,(.062,.043,.031),.154)
        self.clay = material('Brickwork', (.203,.083,.046), .76,0.,(.030,.017,.013),.149)
        self.sills = material('Precast reveals', (.43,.424,.382), .56,.02,(.045,.041,.037),.058)
        self.cement = material('Weathered floor edges', (.275,.268,.242), .68,0.,(.022,.023,.025),.116)
        self.stone4 = material('Stone piers', (.194,.167,.163), .45,.12,(.028,.024,.024),.071)
        self.sheet = [
            material('Clear cavity', (.23,.32,.40),.109,.77,(.016,.026,.036),
                     transmission=(.83,.9,.92)),
            material('Spectrally selective', (.17,.29,.44),.119,.81,(.020,.034,.056),
                     transmission=(.69,.81,.88)),
            material('Grey glass', (.27,.292,.324),.126,.64,(.021,.027,.032),
                     transmission=(.8,.819,.823)),
            material('Bronze return', (.353,.274,.22),.135,.73,(.030,.025,.022),
                     transmission=(.828,.793,.735))]
        self.quiet = [
            material('Blue blinds', (.057,.088,.111), .62,.025,(.009,.015,.023),.049),
            material('Pale drapes', (.25,.241,.224), .72,0.,(.021,.023,.026),.091),
            material('Inside shade', (.048,.041,.037), .75,0.,(.006,.006,.009),.081),
            material('Dusk voile', (.133,.121,.101), .67,.025,(.020,.015,.012),.088),
            material('Reflected harbour', (.091,.134,.185), .41,.19,(.011,.025,.039),.056)]
        self.shine = [material('Silvery spandrel %d' % i, (.12,.193,.255), .181,.67,
                               (.013*r,.025*r,.040*r))
                      for i,r in enumerate((.54,.77,1.,1.29,1.68,2.25))]
        self.trunk4 = material('Fig bark', (.151,.102,.066), .84,0.,(.018,.014,.011),.237)
        self.leaf = [
            material('Canopy %d'%i, base, .77,.0, spill,.63)
            for i,(base,spill) in enumerate((
                ((.029,.055,.026),(.005,.009,.008)),
                ((.041,.079,.039),(.007,.013,.011)),
                ((.027,.043,.034),(.004,.007,.007)),
                ((.068,.094,.041),(.016,.018,.010)),
                ((.083,.111,.042),(.026,.025,.011)),
                ((.041,.073,.063),(.008,.014,.016))))]
        # Coherent families from shaded table lamps through cool office coves.
        # Indices 0..2 are sheers and dim interiors. The last two indices
        # appear only on small physical fittings and exposed ceiling strips.
        self.light = []
        for k,tint in enumerate(((1.,.507,.242),(1.,.693,.435),(.992,.831,.665),
                                  (.905,.926,.91),(.689,.852,1.),(.808,.927,.791))):
            levels = []
            for j,power in enumerate((.047,.112,.238,.47,.92,1.57,3.19,6.28)):
                levels.append(material('Interior %d.%d'%(k,j),
                    tuple(.38*c for c in tint),.64,0.,tuple(power*c for c in tint)))
            self.light.append(levels)


def _tenancies(floors, seed, home, masonry, occupation, walkup):
    # Tenancies can occupy consecutive levels. Rooms have individual switches.
    r = Random(seed*727+91)
    if occupation is None:
        occupation = r.uniform(.28,.47) if home else r.uniform(.245,.48)
        if masonry and not home:
            occupation *= .74
    data = []
    for k in range(floors):
        if not k or r.random() < .353:
            colour = r.choice((1,1,2,2,3)) if home else r.choice((2,3,3,3,4,4,5))
            active = r.choice((.13,.25,.56,.97,1.45,1.68))
        if home:
            density = occupation*r.uniform(.64,1.26)
            power = r.choice((1,2,2,3,3,4))
        else:
            density = occupation*active*r.uniform(.65,1.38)
            power = r.choice((1,2,2,3,3,4,4))
            if k and (k+seed)%13 == 0:
                density = .022
        if k == 0 and walkup:
            density, power, colour = .71, 3, r.choice((1,2,2,3))
        if seed == _SHANGRI and k >= floors-2:
            density, colour, power = .83, 2, 3
        if seed == _PODIUM:
            density, colour = .65, 2
        data.append((min(density,.92), colour, power))
    return data


def _reveal(f, x, lo, hi, back, front, mat):
    f.w.plane(mat, [f.at(x,lo,back), f.at(x,lo,front), f.at(x,hi,front), f.at(x,hi,back)])


def _room(f, x0, x1, sill, head, tint, level, back, r, home, finish):
    # A recessed return, partial drape, lit wall and separate ceiling light.
    # At oblique incidence the partition masks most of the end window.
    p = f.w.p
    length, h = x1-x0, head-sill
    if length <= .06 or h < .18:
        return
    lamps = p.light[tint]
    f.panel(lamps[level],x0,x1,sill,head,back)
    if r.random() < (.87 if home else .48):
        width = r.uniform(.11,.61)*length
        a, z = ((x0, x0+width) if r.randrange(2) else (x1-width, x1))
        f.panel(lamps[max(0,level-r.choice((1,2,3)))],a,z,sill,head,.49*back)
        if home and width > .65:
            f.panel(finish,a+.09,a+.19,sill,head,.45*back)
    if home:
        if level >= 2 and r.random() < .62 and length>.8:
            centre = x0+r.uniform(.27,.73)*length
            radius = min(.31,.14*length)
            z = sill+h*r.uniform(.25,.64)
            f.panel(lamps[min(7,level+3)],centre-radius,centre+radius,z-.11,z+.23,back*.69)
        if r.random() < .53:
            f.panel(finish,x0,x1,sill,sill+r.uniform(.12,.39)*h,.34*back)
    else:
        if r.random()<.46:
            f.panel(finish,x0,x1,head-r.uniform(.16,.53)*h,head,.42*back)
        f.panel(lamps[min(7,level+2)],x0+.14,x1-.14,head-.36,head-.16,back*.73)
        if length>3. and r.random()<.73:
            f.panel(finish,x0,x1,sill,sill+r.uniform(.11,.28)*h,.36*back)
    if level>1 and r.random()<.56:
        f.panel(lamps[min(level+1,6)],x0,x1,head-.123,head-.035,.26*back)


def envelope(work, ring, low, high, floors, seed, kind='office', detail=1, buried=0.,
             mat=None, occupation=None, block=-1, walkup=False):
    """Fixed harbour-facing elevation mesh. No camera-space omission of lots."""
    if not _harbour(b.middle(ring)) or kind == 'quay':
        return _oldwall(work, ring, low, high, floors, seed, kind, detail, buried,
                        mat, occupation, block, walkup)
    p = work.p
    r = Random(seed)
    shangri, piano = seed == _SHANGRI, seed in _PIANO
    residential = kind in ('hotel','sandhotel','balcony','apartment')
    heritage = kind in ('civic','warehouse') or (high-low < 17. and kind == 'apartment')
    hotel = kind in ('hotel','sandhotel')
    masonry = heritage or hotel or kind in ('limestone','granite') or seed == _HIGHGATE
    balcony = kind == 'balcony' or seed == _HIGHGATE
    rich = detail == 2 or high-low > 34.
    if kind == 'plant' or high-low < 2.35:
        work.solid(p.pan[3],ring,low-buried,high,p.steel4)
        for wall in b.faces(work,ring):
            if wall.span > 2. and wall.n[0]*.93+wall.n[1]*.36>0.:
                wall.lip(p.steel4,0.,wall.span,high,.0,.16,.11)
                for i in range(min(10,int((high-low)*3.))):
                    wall.panel(p.pan[2],0.,wall.span,high-.27-i*.3,high-.19-i*.3,.042)
        return
    floors = min(84, max(1,int(floors)), max(1,int((high-low)/2.32)))
    pitch = (high-low)/floors
    plan = _tenancies(floors,seed,residential,heritage,occupation,walkup)
    pane = (p.sheet[0] if piano else p.sheet[2] if heritage or shangri else
            p.sheet[3] if kind in ('chifley','sandhotel') else p.sheet[r.randrange(3)])
    stone = (p.clay if mat == p.brick else p.ashlar if heritage or mat == p.sand else
             p.stone4 if kind in ('limestone','granite','chifley') else
             p.sills if hotel or seed == _HIGHGATE else p.cement)
    spandrel = (stone if masonry else p.pan[0] if piano else
                p.pan[4] if kind == 'chifley' else r.choice(p.pan[:3]))
    frame = p.steel4 if masonry or kind=='glass' else p.cap
    # Solid below the first occupied floor. From here up a closed skin
    # with openings. Nothing opaque in front of the room and its returns.
    if buried > .01:
        work.solid(stone,ring,low-buried,low,p.pan[3])
    else:
        work.plane(p.pan[3],[b.zpoint(q,low) for q in ring[::-1]])
    work.plane(p.steel4,[b.zpoint(q,high) for q in ring])
    for side,(a,q) in enumerate(b.edges(ring)):
        if b.gap(a,q)<.005:
            continue
        f = b.Front(work,a,q)
        n = f.span
        incidence = .928*f.n[0]+.372*f.n[1]
        if incidence < -.07 or n < .61 or (not rich and incidence < .035):
            f.panel(spandrel,0.,n,low,high,0.)
            continue
        # Window modules belong to a specific material system. A hotel
        # bay includes a pair of lights. Office suites span several modules.
        width = (1.48 if piano else 3.87 if shangri else 3.43 if hotel else
                 3.08 if heritage else 3.63 if balcony else 1.58 if residential else
                 r.choice((1.52,1.72,1.96)))
        count = max(1, round(n/width))
        bay = n/count
        pier = min(.39*bay, .72 if heritage else .41 if shangri else
                   .45 if masonry else .165 if balcony else .087)
        # At curved corners the footprint has short straight segments.
        # Put a single room between returns, preserving those short chords.
        depth = -.12-min(.88,.23*n,.33*bay) if heritage or hotel else -.14-min(1.21,.29*n)
        front = .026
        # Recess is closed on every side. The spandrel return also forms
        # the ceiling of the level beneath. One angle of light per facet.
        flank = p.pan[3] if masonry else p.pan[0]
        _reveal(f,0.,low,high,depth,.0,flank)
        _reveal(f,n,low,high,depth,.0,flank)
        if incidence < .22:
            sp = stone if heritage else p.pan[0] if masonry else p.pan[1]
        elif shangri:
            sp = p.sills if abs(f.n[0])>.36 else p.cement
        elif piano:
            sp = p.shine[min(4,int(incidence*4.)+seed%2)]
        else:
            sp = spandrel
        for u in range(count+1):
            x = min(n-.5*pier,max(.5*pier,u*bay))
            if masonry or (rich and u%3==0):
                f.joint(sp if masonry else frame,x,low,high,pier,.188 if masonry else .122)
                _reveal(f,x,low,high,depth,.038,flank)
            else:
                f.panel(frame,x-.5*pier,x+.5*pier,low,high,.104)
            if (hotel or balcony or heritage) and u<count and bay>1.63:
                x = (u+.5)*bay
                f.panel(p.steel4,x-.044,x+.044,low,high,.079)
        if seed == _HIGHGATE:
            # Original broad piers and outside returns of the converted slab.
            for u in (0., n):
                f.joint(p.cement,u,low,high,.42,.66)
        for j,(prob,tone,level) in enumerate(plan):
            z0,z1 = low+j*pitch,low+(j+1)*pitch
            foot = (min(.96,pitch*.26) if heritage else pitch*.192 if hotel else
                    .23 if piano else .34 if masonry else .175)
            band = (pitch*.19 if heritage else .47 if hotel else
                    .38 if piano else pitch*.13 if balcony else pitch*.225)
            sill, head = z0+foot, z1-band
            f.panel(sp,0.,n,z0,sill,.0)
            f.panel(sp,0.,n,head,z1,.0)
            # Actual reveals, lower edge, top return and a single unbroken
            # layer of coated glass. Joints are further out from the coat.
            work.plane(p.pan[3],[f.at(x,z,d) for x,z,d in (
                (0.,sill,depth),(n,sill,depth),(n,sill,.0),(0.,sill,.0))])
            work.plane(p.pan[3],[f.at(x,z,d) for x,z,d in (
                (0.,head,.0),(n,head,.0),(n,head,depth),(0.,head,depth))])
            f.panel(pane,0.,n,sill,head,front)
            if rich or heritage:
                f.panel(frame,0.,n,head-.087,head+.039,.057)
                f.panel(p.pan[3],0.,n,z1-.103,z1-.017,.067)
            if balcony or piano or kind in ('bligh','ribbon','cylinder'):
                garden = (balcony and (seed!=_HIGHGATE or n>7.)) or (piano and n>10.)
                d = (1.04 if seed == _HIGHGATE else 1.32) if balcony and garden else .29 if piano else .46
                f.lip(stone if balcony else frame,0.,n,z0+.143,.0,d,.19 if balcony else .117)
                if garden:
                    # Enclosed winter gardens on OSH sit behind the clear
                    # cavity. Only projecting balconies have an outboard rail.
                    if balcony:
                        f.panel(p.sheet[1],.04,n-.04,z0+.167,z0+1.08,d-.071)
                        f.panel(p.cap,.02,n-.02,z0+1.08,z0+1.157,d-.046)
                        for u in range(0,count+1,2):
                            x = min(n-.07,max(.07,u*bay))
                            f.panel(p.steel4,x-.05,x+.05,z0+.16,z0+1.07,d-.032)
                    else:
                        f.panel(p.steel4,.04,n-.04,z0+.293,z0+.402,.069)
                        f.panel(p.cap,.04,n-.04,z0+1.04,z0+1.095,depth*.31)
            elif hotel or heritage:
                f.lip(stone,0.,n,sill+.03,.0,.291 if heritage else .211,.131)
                if shangri:
                    f.panel(p.steel4,0.,n,head+.055,head+.207,.09)
            elif rich:
                f.lip(p.steel4,0.,n,z1-.131,.0,.215,.103)
            # The rooms switch by partition. Several dark rooms can share
            # a bank of drawn blinds. Occupied suites expose a ceiling or
            # a lamp with enough depth for an oblique view to cut it off.
            i = 0
            while i<count:
                step = (1 if hotel or heritage else r.choice((1,1,2)) if balcony else
                        r.choice((2,2,3,4,5)) if residential else r.choice((2,3,4,6,7)))
                k = min(count,i+step)
                x0,x1 = i*bay,k*bay
                lit = r.random() < prob
                drape = (p.quiet[2] if incidence<.18 else
                         r.choice((p.quiet[0],p.quiet[1],p.quiet[2],p.quiet[3])) if masonry else
                         r.choice((p.quiet[0],p.quiet[0],p.quiet[4],p.quiet[1],p.quiet[2])))
                if lit:
                    colour = tone
                    if residential and r.random()<.56:
                        colour = r.choice((0,1,1,2,2,3,4))
                    l = max(0,min(5,level+r.choice((-2,-1,-1,0,0,0,1))))
                    _room(f,x0,x1,sill,head,colour,l,depth,r,residential or heritage,drape)
                else:
                    f.panel(drape,x0,x1,sill,head,depth)
                    if rich and r.random()<.29:
                        f.panel(p.quiet[r.randrange(5)],x0,x1,
                                sill+(head-sill)*r.uniform(.22,.81),head,.32*depth)
                if i and not masonry and (lit or rich):
                    _reveal(f,x0,sill,head,depth,.012,flank)
                i = k
            if walkup and not j and n>5.5 and (heritage or seed==_PODIUM):
                f.lip(stone,0.,n,head,.0,1.025,.174,.15)
                f.panel(p.light[1][4],.19,n-.19,head-.31,head-.245,.88)
        # Cornice, coping and vent slot belong to the physical roofline.
        f.lip(stone if masonry else frame,0.,n,high,.0,.44 if heritage else .29,.21)
        if heritage and n>3.:
            f.lip(p.ashlar,0.,n,high-.46,.0,.31,.159)
        if rich and n>4. and floors>8:
            f.panel(p.pan[3],0.,n,high-.37,high-.26,.115)
        work.limit()


def _whole_outline(ring, wing):
    """Cancel the two copies of the party line. Both map parts share nodes."""
    border = {}
    for chain in (ring,wing):
        for a,q in b.edges(chain):
            if (q,a) in border:
                del border[(q,a)]
            else:
                border[(a,q)] = None
    next_vertex = {a:q for a,q in border}
    v = min(next_vertex)
    vertices = []
    for i in range(len(border)):
        vertices.append(v)
        v = next_vertex[v]
    if v != vertices[0] or len(set(vertices)) != len(vertices):
        raise ValueError('Changed Crown map topology')
    return vertices


def _ribbon(points):
    # Cold-curved unit spacing. Relax short angular survey chords. Retain
    # the long southeast tip, re-entrant corners and asymmetric section.
    perimeter = sum(b.gap(a,q) for a,q in b.edges(points))
    step = perimeter/max(24,round(perimeter/1.435))
    ring = list(b.sample_path(points+[points[0]],step))
    if b.gap(ring[-1],ring[0])<.4*step:
        ring.pop()
    for _ in range(3):
        ring = [b.along(q,b.along(ring[i-1],ring[(i+1)%len(ring)],.5),.47)
                for i,q in enumerate(ring)]
    return ring


def petals(work, ring, datum):
    """Crown. Joined lower petals and paired continuation on a fixed core.
    The twist and envelope heights are the constraints. Intermediate plates
    and the direction and profile of the terminal cut are interpolations.
    """
    p = work.p
    c = b.middle(ring)
    exterior = _whole_outline(ring,p.short_outline)
    r = Random(_CROWN)

    def facade(chain, base, roof, floors, upper):
        perimeter = _ribbon(chain)
        n = len(perimeter)

        def section(z):
            t = (z-40.)/231.3
            u = pi*t/3.
            axis = cos(u),sin(u)
            # A broad convex turn up into the residences followed by a
            # narrowing of the head. No sideways displacement of the core.
            scale = 1.+.084*sin(pi*t)-.221*t**3
            cut = max(0., (t-.865)/.135)
            result = []
            for x,y in perimeter:
                xy = b.drift(c,axis,(x-c[0])*scale,(y-c[1])*scale)
                zcut = cut*max(0.,min(1.,.5+(x-c[0])/44.))*13.1
                result.append((*xy,datum+z-zcut))
            return result

        def mix(a,q,t):
            return tuple(v+t*(w-v) for v,w in zip(a,q))

        bottom = section(base)
        for i in range(floors):
            top = section(base+(roof-base)*(i+1)/floors)
            quiet_floor = (upper and i in (0,1,21,22,floors-2,floors-1)) or (not upper and i==floors-1)
            density = .017 if quiet_floor else r.uniform(.175,.393) if upper else r.uniform(.29,.49)
            remaining = 0
            for j in range(n):
                k = (j+1)%n
                a,q,y,d = bottom[j],bottom[k],top[j],top[k]
                width = max(.15,b.gap(a,q))
                nx,ny = (q[1]-a[1])/width,(a[0]-q[0])/width
                # Exposure changes gradually across a turning metal or
                # fritted strip. The real sky and nearby mesh also reflect.
                dusk = .5+.5*(.81*ny-.587*nx)
                value = min(5,max(0,int(5.96*dusk)))
                pan = p.shine[value]
                outlook = .93*nx+.369*ny
                if outlook < -.23:
                    work.plane(pan,[a,q,d,y])
                    remaining = 0
                    continue

                def quad(material, u0, u1, v0, v1, offset=0.):
                    # A common scaling of each ring about the core keeps
                    # neighbours joined even on a turning section.
                    def pt(u,v):
                        x0,y0,z0 = mix(mix(a,q,u),mix(y,d,u),v)
                        return x0+(x0-c[0])*offset, y0+(y0-c[1])*offset, z0
                    work.plane(material,[pt(u0,v0),pt(u1,v0),pt(u1,v1),pt(u0,v1)])

                if remaining == 0:
                    run = r.choice((3,4,4,5,6)) if upper else r.choice((2,3,3,4))
                    remaining = run
                    lit = r.random() < density
                    tint = r.choice((1,1,2,2,2,3,3,4)) if upper else r.choice((0,1,1,2,2,3))
                    level = r.choice((1,1,2,2,2,3,3,4,4,5))
                    shade = r.choice((.12,.18,.29,.57,.73))
                    curtain = r.choice((p.quiet[0],p.quiet[0],p.quiet[4],p.quiet[1],p.quiet[2]))
                    lamp = r.randrange(run)
                sill,head = (.094,.838) if upper else (.132,.819)
                if quiet_floor:
                    quad(pan,0.,1.,0.,1.)
                    quad(p.pan[0],0.,1.,.45,.67,.001)
                    quad(p.steel4,0.,1.,.29,.345,.002)
                else:
                    quad(pan,0.,1.,0.,sill)
                    quad(pan,0.,1.,head,1.)
                    quad(p.sheet[1],0.,1.,sill,head)
                    if lit:
                        lamps = p.light[tint]
                        dim = remaining == run or remaining == 1
                        quad(lamps[max(0,level-int(dim))],0.,1.,sill-.04,head+.04,-.046)
                        quad(curtain,0.,1.,sill,min(head-.03,shade+.046),-.019)
                        if remaining == lamp+1 and level>1:
                            quad(lamps[min(7,level+2)],.207,.83,.722,.801,-.013)
                    else:
                        quad(curtain,0.,1.,sill-.04,head+.04,-.046)
                    if remaining == run:
                        # Radial partition behind a floor-to-floor joint.
                        aa, yy = mix(a,y,sill),mix(a,y,head)
                        def rear(v):
                            return (*b.along(v,c,.046),v[2])
                        work.plane(p.pan[0],[aa,yy,rear(yy),rear(aa)])
                # Horizontal shadow and cap. Hotel has deeper mullions.
                quad(p.pan[0],0.,1.,.918,.991,.0017)
                quad(p.cap,0.,1.,.866,.914,.0022)
                strip = min(.162,.076/width)
                quad(p.cap if not upper else p.steel4,0.,strip,.002,.996,.0044)
                if not upper and j%2 == 0:
                    work.beam(p.cap,a,y,.139)
                if upper and (abs(nx*.789-ny*.614)>.976 or width<.96):
                    work.beam(p.steel4,a,d,.073)
                remaining -= 1
            # Close the entire floor. The inward room returns terminate
            # here, allowing a ground-level observer to see a soffit.
            work.plane(p.pan[3],top)
            bottom = top
            work.limit()
        for a,q in b.edges(bottom):
            work.beam(p.cap,a,q,.213)
        return bottom

    facade(exterior,40.,110.,20,False)
    peak = facade(ring,109.96,271.3,47,True)
    tip = max(peak,key=lambda v:v[2])
    b.beacon(work,tip[:2],tip[2],.133)


_SIRIUS = 554445041
_SOUTH = 570569150
_CENTRAL = 570569155
_SETTLEMENT = 55218511


def _sirius(work, f, base, peak, count, seed):
    """Sirius, east. Each mapped offset is the face of an individual bay.
    The replacement of old roof plant only occupies the two highest parts.
    """
    p = work.p
    n = f.span
    incidence = .928*f.n[0]+.372*f.n[1]
    concrete = p.cement if incidence<.44 else p.sills
    copper = p.pan[4]
    if seed == _CENTRAL+2:
        f.panel(copper,0.,n,base,peak,0.)
        f.lip(p.steel4,0.,n,peak,.0,.18,.14)
        for j in range(8):
            f.panel(p.pan[3],.21,n-.21,base+.23+j*.328,base+.416+j*.328,.04)
        return
    if n<2.43 or f.n[0]<.27:
        f.panel(concrete,0.,n,base,peak,.0)
        if n>.59 and incidence>.22:
            for k in range(count):
                q = base+(peak-base)*(k+1)/count
                f.panel(p.pan[3],.0,n,q-.28,q-.195,.012)
        return
    r = Random(seed+int(13*abs(f.a[1])))
    bays = max(1,round(n/4.11))
    pitch = (peak-base)/count
    for j in range(count):
        z0 = base+j*pitch
        z1 = z0+pitch
        for i in range(bays):
            added = seed == _CENTRAL+1 or (j == count-1 and count < 10 and seed%3==0)
            mat = copper if added else concrete
            x,y = i*n/bays,(i+1)*n/bays
            sill,head = z0+.398,z1-.36
            f.panel(mat,x,y,z0,sill,.0)
            f.panel(mat,x,y,head,z1,.0)
            f.panel(mat,x,x+.316,sill,head,.0)
            f.panel(mat,y-.316,y,sill,head,.0)
            f.panel(p.pan[3],x+.311,y-.311,sill,head,-1.12)
            _reveal(f,x+.315,sill,head,-1.12,.018,mat)
            _reveal(f,y-.315,sill,head,-1.12,.018,mat)
            # Glass set back behind the concrete reveals and sill.
            f.panel(p.sheet[2],x+.31,y-.31,sill,head,-.22)
            f.lip(mat,x,y,sill,-1.12,.235,.186)
            f.lip(mat,x,y,head+.082,-1.12,.22,.082)
            f.panel(p.steel4,x+.897,x+.989,sill,head,-.157)
            f.panel(p.steel4,y-.91,y-.827,sill,head,-.157)
            if r.random()<.435:
                _room(f,x+.32,y-.32,sill,head,r.choice((1,1,2,2,3)),
                      r.choice((1,2,2,3,4)),-1.046,r,True,p.quiet[3])
            else:
                f.panel(r.choice(p.quiet),x+.32,y-.32,sill,head,-.85)
            if j%3==1 and count > 4:
                f.panel(p.sheet[0],x+.16,y-.16,sill,sill+.873,.127)
                f.panel(p.steel4,x+.13,y-.13,sill+.875,sill+.96,.162)
            if added:
                f.joint(copper,x+.146,z0,z1,.26,.38)
                f.joint(copper,y-.146,z0,z1,.26,.38)
    f.lip(p.steel4,.0,n,peak,.0,.253,.154)


def _sirius_parts(work,ways):
    p = work.p
    # Tallest comparison points from the MOD 4 northern elevation. RLs
    # on this hill are absolute. The upper two OSM parts overlap in plan.
    for ident in range(_SOUTH,_SOUTH+21):
        if ident not in ways:
            continue
        row = ways[ident]
        if not row.get('tags',{}).get('building:part'):
            continue
        pts = b.clean(b.line(row))
        count = int(b.number(row['tags'].get('building:levels'),1))
        base = 21.9
        peak = base+3.03*count
        if ident == _CENTRAL:
            peak = 57.1
        elif ident == _CENTRAL+1:
            base,peak,count = 57.1,64.,2
        elif ident == _CENTRAL+2:
            base,peak,count = 64.,67.3,1
        elif count == 2:
            peak = 30.8
            count = 3
        if ident not in (_CENTRAL+1,_CENTRAL+2):
            work.solid(p.stone4,pts,4.,base,p.pan[3])
        for f in b.faces(work,pts):
            _sirius(work,f,base,peak,count,ident)
        work.plane(p.steel4,[b.zpoint(a,peak) for a in pts])
        if 32.<peak<56.:
            face = b.frontage(work,pts,(1.,0.))
            if face.span>2.8:
                face.panel(p.sills,.0,face.span,peak,peak+.241,-.11)
                for t in (.27,.5,.76):
                    spot = face.at(t*face.span,peak+.382,-.491)
                    b.clump(work,spot,.69,.48,.49,p.leaf[1],Random(ident+int(t*100)))
    work.flush('Sirius | Cumberland Street and Gloucester Walk',_SIRIUS)


def _observatory(work,ring,datum):
    # The two domes run N-S along the west end of the footprint.
    # The square time tower projects very slightly from the south front.
    p = work.p
    cx,cy = b.middle(ring)
    for j,(x,y) in enumerate(((-11.64,-6.94),(-11.65,6.71))):
        centre = cx+x,cy+y
        radius = 3.28 if j == 0 else 3.12
        work.post(p.ashlar,centre,datum+6.4,datum+9.26,radius,20)
        work.post(p.sills,centre,datum+9.18,datum+9.56,radius+.149,20)
        for q in range(7):
            a,q1 = .5*pi*q/7.,.5*pi*(q+1)/7.
            def parallel(angle):
                r = max(.045,radius*cos(angle))
                z = datum+9.56+radius*sin(angle)
                return [b.zpoint(t,z) for t in b.ellipse(centre,r,r,20)]
            work.loft(p.pan[1],parallel(a),parallel(q1),caps=False)
        work.pin(p.steel4,centre,datum+9.56+radius,.106)
    c = cx,cy-7.545
    top = datum+14.54
    work.solid(p.ashlar,b.square(c,5.63,5.67),datum+6.51,top)
    for f in b.faces(work,b.square(c,5.63,5.67)):
        f.lip(p.sills,.0,f.span,top+.197,.0,.365,.366)
        f.lip(p.sills,.0,f.span,top-4.049,.0,.211,.202)
        for x in (1.52,2.83,4.14):
            f.panel(p.pan[3],x-.36,x+.36,top-3.32,top-.82,.049)
    work.solid(p.pan[1],b.square(c,3.56,3.56),top,top+.736)
    work.post(p.steel4,c,top+.731,top+5.11,.10,8)
    work.pin(p.bronze,c,top+1.85,.59)


def architecture(work,ways,land):
    work.p.short_outline = b.clean(b.line(ways[_SHORT]))
    occupied,tally,anchors = _oldcity(work,ways,land)
    # Retain the parent polygon as the exclusion for mapped planting.
    pts = b.clean(b.line(ways[_SIRIUS]))
    xx,yy = zip(*pts)
    for i in range(int(min(xx)//24.),int(max(xx)//24.)+1):
        for j in range(int(min(yy)//24.),int(max(yy)//24.)+1):
            occupied[i,j].append(pts)
    _sirius_parts(work,ways)
    anchors['Sirius'] = [_SIRIUS,*b.middle(pts),21.9,45.4]
    anchors['Crown | three petals'][-1] = 271.3
    band = b.clean(b.line(ways[_SETTLEMENT]))
    _observatory(work,band,land.ground(b.middle(band)))
    work.flush('Observatory Hill | dome and time signal',_SETTLEMENT)
    # The original planting filter ended before the Observatory. Collect
    # exclusions for the mapped grove on that second hill.
    exclusions = []
    for row in ways.values():
        tags = row.get('tags',{})
        if not ('building' in tags or 'building:part' in tags):
            continue
        parts = b.line(row)
        if len(parts)<4:
            continue
        x,y = b.middle(parts)
        if -1198.<x<-736. and -571.<y<21.:
            exclusions.append(b.clean(parts))
    work.p.west_lots = exclusions
    return occupied,tally,anchors


_oldplanting = b.green_and_light


def tree(work, pos, h, z, seed, palm=False):
    if palm or not _harbour(pos):
        return _oldtree(work,pos,h,z,seed,palm)
    p = work.p
    r = Random(seed)
    fig = -1108.<pos[0]<-892. and -410.<pos[1]<-169.
    if fig:
        crown = min(15.8,max(6.,h*r.uniform(.556,.79)))
    else:
        crown = h*r.uniform(.236,.482)
    lean = r.uniform(0.,b.TAU)
    axis = cos(lean),sin(lean)
    xy = b.drift(pos,axis,crown*r.uniform(.048,.226))
    fork = b.zpoint(xy,z+h*r.uniform(.177,.376))
    bole = h*r.uniform(.059,.108) if fig else h*r.uniform(.029,.052)
    work.beam(p.trunk4,b.zpoint(pos,z-.92),fork,bole,.694,6)
    limbs = r.randrange(6,10) if fig else r.randrange(4,8)
    walk = b.TAU/limbs
    spot = r.randrange(0,3)
    for j in range(limbs+1):
        angle = lean+j*walk+r.uniform(-.281,.281)
        u = cos(angle),sin(angle)
        radial = crown*r.uniform(.39,.788) if j else .121*crown
        ht = z+h*(r.uniform(.476,.791) if j else r.uniform(.74,.86))
        kink = b.zpoint(b.drift(xy,u,radial*.57,r.uniform(-.12,.13)*crown),
                        fork[2]+(ht-fork[2])*r.uniform(.29,.68))
        branch = b.zpoint(b.drift(xy,u,radial),ht)
        work.beam(p.trunk4,fork,kink,bole*.574,.637)
        work.beam(p.trunk4,kink,branch,bole*.369,.323)
        length = crown*r.uniform(.32,.561)
        height = min(z+h-ht,h*r.uniform(.14,.235))
        tone = r.choice((spot,0,1,2,5))
        b.clump(work,branch,length,length*r.uniform(.54,1.06),height,p.leaf[tone],r)
        # Separate lateral fronds. Holes persist between these and the
        # heavier clumps. The outer silhouettes are clusters, never discs.
        for k in range(r.randrange(2,5)):
            turn = angle+r.uniform(-1.58,1.58)
            v = cos(turn),sin(turn)
            ext = length*r.uniform(.49,.974)
            tip = b.zpoint(b.drift(branch,v,ext),ht+height*r.uniform(-.385,.654))
            width = length*r.uniform(.247,.586)
            colour = r.choice((spot,tone,5,1,3) if k else (0,1,1,3,4))
            b.clump(work,tip,width,width*r.uniform(.49,1.17),
                    min(z+h-tip[2],height*r.uniform(.266,.652)),p.leaf[colour],r)
            for m in range(3):
                side = r.uniform(-.96,.96)*width
                here = b.drift(tip,v,r.uniform(.27,.81)*width,side)
                t = r.uniform(.09,.41)*width
                level = tip[2]+r.uniform(-.205,.302)*height
                work.plane(p.leaf[r.choice((tone,1,colour))],[
                    b.zpoint(b.drift(here,v,-t,-t),level-.48*t),
                    b.zpoint(b.drift(here,v,t,-.8*t),level-.96*t),
                    b.zpoint(b.drift(here,v,.73*t,t),level+.67*t),
                    b.zpoint(b.drift(here,v,-.73*t,.81*t),level+1.16*t)])


def planting(work,shore,occupied,land):
    counts,lamps = _oldplanting(work,shore,occupied,land)
    p = work.p
    planted = []
    for record in shore:
        if record['type']!='node':
            continue
        tags = record.get('tags',{})
        if tags.get('natural')!='tree':
            continue
        pos = b.point(record)
        if not (-1114.<pos[0]<=-825. and -462.<pos[1]<-119. and _harbour(pos)):
            continue
        if not b.inside(pos,land.bound) or any(b.inside(pos,lot) for lot in p.west_lots):
            continue
        if any(b.gap(pos,q)<3.2 for q in planted):
            continue
        planted.append(pos)
        seed = record['id']
        r = Random(seed)
        h = b.number(tags.get('height'),r.uniform(9.2,18.6))
        palm = any(w in (tags.get('species','')+' '+tags.get('genus','')).lower()
                   for w in ('phoenix','washingtonia','livistona','palm'))
        tree(work,pos,max(4.,min(22.,h)),land.ground(pos),seed,palm)
        work.limit()
    counts['western_surveyed'] = len(planted)
    work.flush('Observatory Park and Millers Point | mapped crowns')
    return counts,lamps


b.Surface = Fabric
b.architecture = architecture
b.envelope = envelope
b.petals = petals
b.tree = tree
b.green_and_light = planting
b.PARTS.update({
    _PIANO[0]:(247.,72,'apartment',''),
    _PIANO[1]:(230.,68,'apartment',''),
    _PIANO[2]:(104.,29,'apartment',''),
    _HIGHGATE:(100.,28,'apartment',''),
    _SETTLEMENT:(7.95,2,'civic',''),
})
b.RESERVED.update((_SHORT,_SIRIUS))
b.RESERVED.update(range(_SOUTH,_SOUTH+21))


def build(light_scale=.63):
    """Add a single static city to the active, verified Voyager scene."""
    return b.build(light_scale)
