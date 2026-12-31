"""Sydney from the water. Static metric fabric for a private spatial study.

Use city.build() from the project worker after the shot is initialised.
The source JSON stays offline and frame independent. See README.md for
the exact inputs, attributions, estimates and inspection boundaries.
"""
import os
import sys
from pathlib import Path


def _worker():
    if (sys.platform != 'linux' or not os.environ.get('NY27_CLOUD_GPU', '').startswith('GPU-')
            or not Path('/dev/nvidiactl').exists()):
        raise RuntimeError('Verified NY27 cloud GPU required. Stop without local fallback.')


_worker()

import bpy
import json
from math import cos, sin, hypot, pi, ceil, sqrt, floor, isfinite
from random import Random
from mathutils import Vector, geometry, kdtree
from collections import defaultdict, Counter


ROOT = Path(__file__).resolve().parent
ORIGIN = (-33.8568, 151.2153)
TAU = 2.0 * pi
SITE = 'Warrane | City'


def xy(lat, lon):
    return ((lon - ORIGIN[1]) * 92541., (lat - ORIGIN[0]) * 110926.)


def point(row):
    return xy(row['lat'], row['lon'])


def line(row):
    return [point(v) for v in row.get('geometry', ()) if v]


def load(name):
    return json.loads((ROOT / name).read_bytes())


def number(v, fallback=0.):
    try:
        x = float(str(v).split(';')[0].strip().rstrip('m').strip())
        return x if isfinite(x) else fallback
    except (ValueError, TypeError):
        return fallback


def gap(a, b):
    return hypot(a[0] - b[0], a[1] - b[1])


def along(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def drift(p, w, dx, h=0.):
    return p[0] + dx*w[0] - h*w[1], p[1] + dx*w[1] + h*w[0]


def edges(ring):
    return zip(ring, ring[1:] + ring[:1])


def area(ring):
    return .5 * sum(a[0]*b[1] - b[0]*a[1] for a, b in edges(ring))


def clean(points, tol=.09):
    ring = []
    for p in points:
        if not ring or gap(ring[-1], p) > tol:
            ring.append(p)
    if len(ring) > 1 and gap(ring[0], ring[-1]) < tol:
        ring.pop()
    if area(ring) < 0:
        ring.reverse()
    return ring


def reduce_corners(ring, tolerance):
    result = list(ring)
    for i in range(len(result) - 1, -1, -1):
        if len(result) < 4:
            break
        a, p, b = result[i-1], result[i], result[(i+1) % len(result)]
        d = gap(a, b)
        if d < .06 or gap(a, p) + gap(b, p) > d + .25:
            continue
        if abs((b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])) < tolerance*d:
            result.pop(i)
    return result


def middle(ring):
    # The centre of the survey envelope is stable under vertex thinning.
    x, y = zip(*ring)
    return ((min(x)+max(x))*.5, (min(y)+max(y))*.5)


def ellipse(p, rx, ry, count=32, angle=0., phase=0.):
    w = cos(angle), sin(angle)
    return [drift(p, w, cos(i*TAU/count + phase)*rx, sin(i*TAU/count + phase)*ry)
            for i in range(count)]


def square(p, dx, dy, w=(1., 0.)):
    return [drift(p, w, i*dx*.5, j*dy*.5) for i, j in ((-1,-1),(1,-1),(1,1),(-1,1))]


def strip(a, b, size):
    length = max(.001, gap(a,b))
    return square(along(a,b,.5), length, size, ((b[0]-a[0])/length, (b[1]-a[1])/length))


def inside(p, ring):
    x, y = p
    state = False
    for (x0,y0),(x1,y1) in edges(ring):
        if (y0 > y) != (y1 > y) and x < (x1-x0)*(y-y0)/(y1-y0)+x0:
            state = not state
    return state


def zpoint(p,z):
    return p[0], p[1], z


def sample_path(points, step):
    carry = 0.
    for a,b in zip(points, points[1:]):
        d = gap(a,b)
        if d < .01:
            continue
        while carry < d:
            yield along(a,b,carry/d)
            carry += step
        carry -= d


class Surface:
    """Finite material set. Colours in linear scene space. No image access."""

    def __init__(self, scale):
        self.items = []

        def paint(label, colour, rough=.54, metal=0., light=0.):
            m = bpy.data.materials.new('WH | ' + label)
            m.use_nodes = True
            m.diffuse_color = (*colour, 1.)
            p = m.node_tree.nodes.get('Principled BSDF')
            p.inputs['Base Color'].default_value = (*colour, 1.)
            p.inputs['Roughness'].default_value = rough
            p.inputs['Metallic'].default_value = metal
            if light:
                p.inputs['Emission Color'].default_value = (*colour, 1.)
                p.inputs['Emission Strength'].default_value = light * scale
                # Windows still transport light on BSDF paths. Do not put
                # thousands of subpixel room faces in the light sampler.
                if hasattr(m, 'cycles') and hasattr(m.cycles, 'emission_sampling'):
                    m.cycles.emission_sampling = 'NONE'
            self.items.append(m)
            return len(self.items)-1

        self.steel = paint('Galvanised edges', (.161,.177,.187), .31,.64)
        self.rib = paint('Aluminium blades', (.34,.375,.395), .29,.54,.035)
        self.ivory = paint('Pale concrete', (.34,.297,.254), .6,.01,.018)
        self.gold = paint('Anodised champagne', (.45,.251,.087), .26,.5,.14)
        self.sand = paint('Sandstone', (.269,.175,.094), .71,.0,.022)
        self.stone = paint('Grey granite', (.122,.134,.143), .51,.04)
        self.dark = paint('Mechanical screens', (.032,.038,.047), .44,.32)
        self.brick = paint('Red brick', (.167,.069,.038), .68,.01,.011)
        self.wall = paint('Wet wharf', (.097,.073,.051), .49)
        self.glass = [paint('Solar glass '+str(i), c, .16+i*.013, .38,.071) for i,c in enumerate((
            (.017,.040,.059), (.022,.056,.052), (.033,.033,.041), (.041,.067,.085),
            (.038,.032,.025), (.018,.026,.034)))]
        self.blue = paint('Azimuth blue', (.038,.123,.283), .24,.15,1.31)
        self.bronze = paint('Smoked curtain', (.101,.068,.034), .29,.34,.056)
        self.red = paint('Obstruction beacon', (.95,.011,.006), .28,.02,14.)
        self.marine = paint('Marine LED', (.59,.805,.953), .22,.01,13.4)
        self.lamp = paint('Globe', (.96,.597,.244), .29,.02,13.3)
        self.tungsten = paint('Canopy', (.99,.672,.366), .32,.02,3.55)
        self.walk = paint('Paving', (.174,.149,.117), .62)
        self.frame = paint('Black steel', (.018,.021,.018), .38,.58)
        self.green = paint('Lawn', (.038,.061,.022), .69)
        self.road = paint('Asphalt', (.041,.045,.048), .45)
        self.timber = paint('Trunks', (.086,.058,.031), .79)
        self.woods = [paint('Canopy '+str(i), c,.78) for i,c in enumerate((
            (.021,.057,.018), (.013,.038,.017), (.029,.049,.017),
            (.04,.082,.016), (.057,.088,.033), (.021,.057,.036)))]
        self.rooms = []
        for i, c in enumerate(((.96,.472,.181), (.98,.696,.391), (.934,.844,.647),
                               (.759,.855,.854), (.556,.742,.955), (.717,.855,.692))):
            self.rooms.append([paint('Room %d.%d'%(i,j), c,.22,.14,r)
                               for j,r in enumerate((.012,.093,.354,1.05,2.41,7.7))])


class Work:
    """Bounded mesh batches. No active-object, world, camera or time operators."""

    def __init__(self, collection, paints, label):
        self.collection = collection
        self.p = paints
        self.label = label
        self.v, self.f, self.pick = [], [], []
        self.total = 0
        self.objects = []

    def flush(self, label=None, tag=None):
        if not self.f:
            return
        name = 'WH | ' + (label or self.label)
        m = bpy.data.meshes.new(name)
        m.from_pydata(self.v, [], self.f)
        used = sorted(set(self.pick))
        mapping = {mat:i for i,mat in enumerate(used)}
        for mat in used:
            m.materials.append(self.p.items[mat])
        m.polygons.foreach_set('material_index', [mapping[k] for k in self.pick])
        m.update()
        o = bpy.data.objects.new(name, m)
        self.collection.objects.link(o)
        if tag:
            o['source_way'] = str(tag)
        self.objects.append(o)
        self.total += len(self.f)
        self.v, self.f, self.pick = [], [], []

    def limit(self):
        if len(self.v) > 145000:
            self.flush()

    def plane(self, mat, pts):
        start = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(start, len(self.v))))
        self.pick.append(mat)

    def solid(self, mat, ring, lo, hi, roof=None):
        if hi <= lo or len(ring)<3:
            return
        self.loft(mat, [zpoint(p,lo) for p in ring], [zpoint(p,hi) for p in ring], roof)

    def loft(self, mat, bottom, top, roof=None, caps=True):
        n = len(bottom)
        k = len(self.v)
        self.v.extend(bottom)
        self.v.extend(top)
        for i in range(n):
            j = (i+1)%n
            self.f.append((k+i,k+j,k+n+j,k+n+i))
            self.pick.append(mat)
        if caps:
            self.f.extend([tuple(range(k+n-1,k-1,-1)), tuple(range(k+n,k+n*2))])
            self.pick.extend([mat,mat if roof is None else roof])

    def beam(self, mat, a, b, thickness, taper=1., sides=4):
        x = Vector(a)
        y = Vector(b)
        d = y-x
        if d.length_squared < .000001:
            return
        d.normalize()
        s = d.cross(Vector((0.,0.,1.)) if abs(d.z)<.9 else Vector((1.,0.,0.))).normalized()
        u = d.cross(s)
        ring = [(s*cos(TAU*i/sides + pi/4) + u*sin(TAU*i/sides + pi/4)) *
                (thickness*.5/cos(pi/sides)) for i in range(sides)]
        self.loft(mat, [tuple(x+v) for v in ring], [tuple(y+v*taper) for v in ring])

    def post(self, mat, p, z0,z1,r, n=8):
        self.solid(mat, ellipse(p,r,r,n), z0,z1)

    def pin(self, mat, p, z, r):
        self.post(mat,p,z-r,z+r,r,6)


def seawall():
    ways = {w['id']:line(w) for w in load('coast.json')['elements']}
    # Traverse Mrs Macquaries Point to the eastern quay, across the
    # forecourt handoff and west around Circular Quay. Maintain the
    # separate geometry of wharves projecting into the cove.
    east = ways[2956960] + ways[281967522][1:] + ways[151419538][1:]
    quay = [p for p in ways[151419541] if p[1] < -175.]
    west = ways[385081634] + ways[151429621][1:]
    # The primary relation follows individual ferry wharves here. Keep
    # the deck edge on its landward chord and build each pier from its way.
    linework = east + quay + west
    coast = [linework[0]]
    for p in linework[1:]:
        if gap(p,coast[-1]) > .13:
            coast.append(p)
    return coast


class Relief:
    """Interpolate ground from NSW AHD contours, with a fixed quay datum."""

    def __init__(self):
        self.coast = seawall()
        self.bound = clean(self.coast + [(-687.,272.),(-962.,132.),(-1371.,70.),
                    (-1486.,-330.),(-1504.,-2220.),(717.,-2220.),(717.,-595.)])
        self.levels = defaultdict(list)
        for feature in load('levels.geojson')['features']:
            g = feature.get('geometry')
            if not g:
                continue
            z = number(feature['properties'].get('elevation'))
            if not 1.9 <= z <= 110:
                continue
            sets = [g['coordinates']] if g['type']=='LineString' else g['coordinates']
            for line_ in sets:
                if len(line_) < 2:
                    continue
                pts = [xy(v[1],v[0]) for v in line_]
                if (min(v[0] for v in pts)>800 or max(v[0] for v in pts)<-1600 or
                        min(v[1] for v in pts)>410 or max(v[1] for v in pts)<-2330):
                    continue
                self.levels[z].extend(p for p in sample_path(pts,7.)
                                      if -1650<p[0]<827 and -2350<p[1]<451)
        if not self.levels:
            raise RuntimeError('Missing NSW elevation data')
        self.quay = 2.25
        self.levels[self.quay].extend(sample_path(self.coast,3.))
        self.indices = {}
        for z, vertices in self.levels.items():
            if not vertices:
                continue
            index = kdtree.KDTree(len(vertices))
            for i,p in enumerate(vertices):
                index.insert(zpoint(p,0.),i)
            index.balance()
            self.indices[z] = index
        self.memo = {}

    def ground(self,p):
        if p in self.memo:
            return self.memo[p]
        co = zpoint(p,0.)
        values = sorted((tree.find(co)[2],z) for z,tree in self.indices.items())
        d, z = values[0]
        k = self.indices[self.quay].find(co)[2]
        if k < 8.:
            h = self.quay
        else:
            # Closest contour wins at its own elevation. Do not blend a
            # high ridge into a shoreline across an intervening contour.
            q = [(1./(1.+dist**1.6), level) for dist,level in values[:3]
                 if abs(z-level)<=12. or dist < d*1.25]
            h = sum(w*level for w,level in q)/sum(w for w,_ in q)
            h = min(h, self.quay + max(0.,k-8.)*.48)
        self.memo[p] = h
        return h

    def form(self, work):
        p = work.p
        sites = list(self.bound)
        for x in range(-1490,710,14):
            for y in range(-2200,252,14):
                sites.append((float(x),float(y)))
        for v in sample_path(self.coast,4.):
            sites.append(v)
        verts, _, tris, *_ = geometry.delaunay_2d_cdt(
            [Vector(p_) for p_ in sites], [], [list(range(len(self.bound)))], 1, .001)
        if not tris:
            raise RuntimeError('Missing Sydney land mesh')
        used = sorted({i for tri in tris for i in tri})
        remap = {n:j for j,n in enumerate(used)}
        for n in used:
            pt = tuple(verts[n][:2])
            work.v.append(zpoint(pt,self.ground(pt)))
        for face in tris:
            work.f.append(tuple(remap[i] for i in face))
            x, y = verts[face[0]][:2]
            green = (x > -182. and y>-940.) or (x < -560. and y>-50.)
            work.pick.append(p.green if green else p.road)
        work.flush('NSW ground')
        for a,b in zip(self.coast, self.coast[1:]):
            # The chain runs with land on the left.
            work.plane(p.wall,[zpoint(a,-1.8),zpoint(b,-1.8),zpoint(b,2.28),zpoint(a,2.28)])
            work.solid(p.sand,strip(a,b,.73),2.25,2.49)
            work.solid(p.dark,strip(a,b,.24),.27,.48)
        work.flush('Cove sandstone')


class Front:
    """Wall-local metres. Positive depth is outside the wall on a CCW loop."""

    def __init__(self,work,a,b):
        self.w = work
        self.a = a
        self.b = b
        self.span = gap(a,b)
        self.u = (b[0]-a[0])/self.span, (b[1]-a[1])/self.span
        self.n = self.u[1], -self.u[0]

    def at(self,x,z,d):
        return (*drift(self.a,self.u,x,-d),z)

    def panel(self,mat,x,y,l,h,d):
        if y-x>.015 and h-l>.015:
            self.w.plane(mat,[self.at(x,l,d),self.at(y,l,d),self.at(y,h,d),self.at(x,h,d)])

    def lip(self,mat,x,y,z,d0,d1,h=.13,drop=0.):
        if y-x<.05:
            return
        a = self.at(x,z,d0)
        b = self.at(y,z,d0)
        c = self.at(x,z-drop,d1)
        e = self.at(y,z-drop,d1)
        self.w.plane(mat,[a,c,e,b])
        self.panel(mat,x,y,z-h-drop,z-drop,d1)
        self.w.plane(mat,[self.at(x,z-h,d0),self.at(y,z-h,d0),
                          self.at(y,z-h-drop,d1),self.at(x,z-h-drop,d1)])

    def joint(self,mat,x,z0,z1,width,depth):
        if z1-z0<.08:
            return
        self.panel(mat,x-width*.5,x+width*.5,z0,z1,depth)
        for j in (-.5,.5):
            a = x+j*width
            ring = [self.at(a,z0,.01),self.at(a,z0,depth),
                    self.at(a,z1,depth),self.at(a,z1,.01)]
            self.w.plane(mat,ring if j>0 else ring[::-1])

    def bar(self,mat,lo,hi,diameter,depth):
        self.w.beam(mat,self.at(*lo,depth),self.at(*hi,depth),diameter)


def faces(work,ring):
    return [Front(work,a,b) for a,b in edges(ring) if gap(a,b)>.22]


def frontage(work,ring,axis=(0.,1.)):
    # Length projected onto the tangent of the selected elevation.
    return max(faces(work,ring),key=lambda f:f.span*(axis[0]*f.n[0]+axis[1]*f.n[1]))


def envelope(work,ring,low,high,floors,seed,kind='office',detail=1,buried=0.,
             mat=None,occupation=None,block=-1,walkup=False):
    """Masonry/curtain wall, glazed bays, shadow gaps and exposed floor edges.

    A whole level can be quiet. Pools of light on occupied levels follow
    adjacent workstations. At hotels separate rooms carry more warm light.
    """
    p = work.p
    rnd = Random(seed)
    if high-low<.3:
        return
    floors = max(1,min(84,int(floors)))
    hotel = kind in ('hotel','apartment','balcony','sandhotel')
    masonry = kind in ('warehouse','hotel','sandhotel','limestone','civic')
    shade = kind == 'quay'
    bronze = kind in ('chifley','limestone','granite')
    base = mat if mat is not None else (
        p.sand if kind in ('warehouse','civic') else
        p.ivory if kind in ('hotel','sandhotel') else
        p.stone if kind in ('limestone','granite') else
        p.glass[rnd.choice((0,1,2,3,5))])
    work.solid(base,ring,low-buried,high,roof=p.dark)
    if kind == 'plant' or high-low < 2.3:
        return
    scale = (high-low)/floors
    area0 = abs(area(ring))
    if detail == 0 and (area0<70. or floors<2):
        return
    if occupation is None:
        occupation = rnd.uniform(.24,.48) if hotel else rnd.uniform(.26,.59)
        if kind in ('civic','warehouse'):
            occupation *= .56
    frame = p.ivory if masonry else p.rib if shade else p.steel
    glass = p.glass[rnd.randrange(len(p.glass))]
    divider = p.bronze if bronze else p.dark
    ledge = kind in ('balcony','ribbon','cylinder','bligh')
    width = (1.58 if shade else 2.7 if hotel or masonry else rnd.choice((1.39,1.56,1.863)))
    grade = rnd.choice((2,3,3,4,5))
    activity = []
    for k in range(floors):
        # A tenancy can own several floors. Share its luminaire colour.
        if not k or rnd.random() < .33:
            colour = rnd.choice((0,1,1,2)) if hotel or masonry else rnd.choice((grade,grade,2,3,4,5))
        prob = occupation*(rnd.uniform(.65,1.23) if hotel else
                           rnd.choice((.055,.17,.58,1.,1.24,1.57,1.73)))
        if k and not hotel and (k+seed)%16 == 0:
            prob = .015
        if k == 0 and walkup:
            prob = .76
        activity.append((colour,min(.94,prob),rnd.choice((2,3,3,4))))
    for wall in faces(work,ring):
        n = wall.span
        if n < .78:
            continue
        # South and west rear walls retain their solid/reflective construction.
        # Secondary architectural details are bounded to the harbour elevations.
        visible = wall.n[0]*.904 + wall.n[1]*.406
        if visible < (-.58 if detail==2 else -.18):
            continue
        if detail==0 and visible < .14:
            continue
        nbay = max(1,round(n/(width if detail==2 else width*1.13 if detail==1 else width*1.364)))
        bay = n/nbay
        jamb = min(.43*bay, (.45 if masonry else .13 if hotel else .07))
        if detail==2:
            for m in range(0,nbay+1,2 if bay<1.4 else 1):
                if shade or (m%3 and not masonry):
                    continue
                wide = .31 if masonry or bronze else .13
                wall.joint(frame,m*bay,low+.12,high-.04,wide,.28 if bronze else .18)
        for j,(lamp,prob,level) in enumerate(activity):
            bottom = low+j*scale
            z = low + (j+1)*scale
            sill = bottom+scale*(.25 if masonry else .138 if hotel else .081)
            head = z-scale*(.14 if hotel else .211)
            if detail==2 or (detail==1 and floors>5):
                band = p.stone if kind=='granite' else p.ivory if ledge else divider
                wall.panel(band,0.,n,head,z-.03,.088)
                if ledge:
                    depth = 1.18 if kind=='balcony' else .48 if kind=='bligh' else .31
                    wall.lip(frame,0.,n,z-.04,.06,depth,.23 if hotel else .14)
                    if kind=='balcony':
                        wall.panel(glass,.08,n-.08,bottom+.11,bottom+.82,depth-.08)
                        wall.panel(p.rib,.08,n-.08,bottom+.82,bottom+.91,depth-.08)
                elif shade:
                    # 3XN + BVN application 8.1–8.3. Half-shifted frames
                    # change direction between the stacked volumes.
                    shift = ((j if block%2==0 else -j)%3)*4.33
                    x0 = shift-12.99
                    while x0<n:
                        a,b = max(0.,x0),min(n,x0+12.99)
                        deep = .87 if abs(wall.n[1])>.53 else .7
                        slope = .21 if abs(wall.n[0])>.7 else 0.
                        wall.lip(p.rib,a,b,z-.045,.06,deep,.20,slope)
                        if x0>0:
                            wall.joint(p.rib,x0,bottom,z,.24,deep)
                        x0 += 12.99
                elif detail==2:
                    wall.panel(frame,.015,n-.015,z-.15,z-.06,.156)
            group = 0
            tone = lamp
            strength = level
            on = False
            for i in range(nbay):
                if group<=0:
                    group = 1 if hotel else rnd.choice((1,2,2,3,4,5))
                    tone = lamp if rnd.random()<.84 else rnd.randrange(6)
                    strength = min(5,max(0,level+rnd.choice((-2,-1,0,0,0,1))))
                    on = rnd.random()<prob
                group -= 1
                if not on and detail==0:
                    continue
                if on:
                    tint = p.rooms[tone][strength if rnd.random()<.82 else max(0,strength-2)]
                else:
                    tint = glass if rnd.random()<.91 else p.rooms[lamp][0]
                a,b = i*bay+jamb,(i+1)*bay-jamb
                # Allow the unlit glass and returns to remain visible.
                # Five centimetre recesses and multiple shadowed faces,
                # then individual warm coves behind thin vertical mullions.
                if not on:
                    if detail==2:wall.panel(tint,a,b,sill,head,.025)
                    continue
                s1 = rnd.uniform(.03,.22) if hotel else rnd.uniform(.04,.39)
                s2 = rnd.uniform(.035,.205)
                s3 = rnd.uniform(.02,.26)
                left = a+(b-a)*s1
                right = b-(b-a)*s2
                wall.panel(p.rooms[tone][0],a,b,sill,head,.038)
                end=head-s3*(head-sill)
                wall.panel(p.rooms[tone][max(0,strength-2)],left,right,sill,end,.042)
                if rnd.random()>.24:
                    # Most of the light is near the ceilings, interrupted
                    # by the shadow of floors, partitions and blinds.
                    lo=end-(head-sill)*rnd.uniform(.11,.39)
                    wall.panel(tint,left,right,lo,end,.055)
                    if rnd.random()<.31 and not hotel:
                        wall.panel(p.rooms[tone][5],left,right,end-.14,end,.061)
                else:
                    fraction=rnd.uniform(.08,.76)
                    wall.panel(tint,left,right,sill+(end-sill)*fraction,end,.056)
                if detail==2:
                    wall.panel(frame,a,a+.075,sill,head,.149)
                    if rnd.random()<.22:
                        at=(left+right)*.5
                        wall.panel(glass,at,at+.135,sill,head,.156)
        if detail==2:
            wall.lip(frame,0.,n,high+.045,.04,.34,.22)


def scaled(ring,centre,k):
    return [along(centre,v,k) for v in ring]


def trim(work,ring,lo,high,mat=None):
    for face in faces(work,ring):
        face.panel(work.p.rib if mat is None else mat,0.,face.span,lo,high,.32)


def blades(work,ring,ground,roof,spacing,material,w=.35,depth=.68):
    for f in faces(work,ring):
        if f.n[0]+f.n[1] < -.6 or f.span < spacing:
            continue
        bays = max(1,round(f.span/spacing))
        for i in range(bays):
            f.joint(material,(i+.5)*f.span/bays,ground,roof,w,depth)


def beacon(work,c,z,r=.26):
    work.post(work.p.steel,c,z,z+1.,.1,5)
    work.pin(work.p.red,c,z+1.18,r)


def crownwork(work,ring,ground,h,style):
    p = work.p
    c = middle(ring)
    z = ground+h
    if style=='governor':
        # The four tall separated piers cast deep shadow into the ventilated
        # crown. Slender external ribs continue down past the last offices.
        blades(work,ring,ground+19.,z-16.,6.65,p.stone,.52,.6)
        m = (cos(-.079),sin(-.079))
        core = square(drift(c,m,-2.),27.,28.,m)
        work.solid(p.dark,core,z-16.25,z-3.)
        trim(work,ring,z-17.3,z-16.3,p.rib)
        for sx in (-1,1):
            for sy in (-1,1):
                pos = drift(c,m, -2.+sx*13.,sy*12.)
                cap = square(pos,9.,10.,m)
                work.solid(p.stone,cap,z-16.5,z)
                for dx in (-2.6,0.,2.6):
                    rib = square(drift(pos,m,dx,5.1),.36,.4,m)
                    work.solid(p.rib,rib,z-16.4,z)
                trim(work,cap,z-2.1,z-.87,p.rooms[2][2])
        for y in (0.,5.,10.):
            work.solid(p.steel,square(drift(c,m,-2.,y),36.,.5,m),z-5.,z-4.3)
        aerial = drift(c,m,-7.,-3.)
        work.beam(p.steel,zpoint(aerial,z-3.),zpoint(aerial,ground+254.1),.29,.41,6)
        work.pin(p.red,aerial,ground+254.1,.15)
    elif style=='salesforce':
        glass = scaled(ring,c,.957)
        work.solid(p.glass[0],glass,z-14.4,z,roof=p.dark)
        trim(work,glass,z-1.6,z-.32,p.rib)
        blades(work,glass,z-14.,z,3.6,p.steel,.18,.29)
        f = frontage(work,ring)
        # Branches on the northern elevation follow the pale external frame.
        w = f.span
        tree = p.rib
        for a,b in ((.19,.0),(.39,.17),(.58,.31),(.78,.47),(.956,.62)):
            origin = (w*.145, ground+b*h)
            elbow = (w*.38, ground+(a-.063)*h)
            joint = (w*.57, ground+a*h)
            f.bar(tree,origin,elbow,.75,.83)
            f.bar(tree,elbow,joint,.72,.83)
            f.bar(tree,joint,(w,ground+a*h),.65,.83)
        for t in (.015,.143,.971):
            f.bar(tree,(w*t,ground+4.),(w*t,z-14.),.68,.84)
        beacon(work,glass[0],z,.21)
    elif style=='deutsche':
        # The open truss sits above the offices. Its masts reach 240 m.
        w = (cos(-.107), sin(-.107))
        north = drift(c,w,0.,26.)
        foot = drift(c,w,0.,-25.)
        for l in (-1.,1.):
            a = drift(foot,w,l*13.4)
            b = drift(north,w,l*13.4)
            work.post(p.rib,a,z-.6,ground+239.8,.43)
            work.beam(p.rib,zpoint(b,z),zpoint(a,ground+211.),.78)
            for i in range(4):
                q = i/4
                r = (i+1)/4
                u,v = along(b,a,q),along(b,a,r)
                work.beam(p.steel,zpoint(v,z),zpoint(v,z+51.*r),.48)
                work.beam(p.steel,zpoint(u,z+51.*q),zpoint(v,z),.4)
            beacon(work,a,ground+239.8,.16)
        for i in range(4):
            zl = z+.3+i*12.6
            zh = zl+12.6
            left, right = drift(foot,w,-13.4),drift(foot,w,13.4)
            work.beam(p.rib,zpoint(left,zh),zpoint(right,zh),.62)
            work.beam(p.rib,zpoint(left,zl),zpoint(right,zh),.41)
            work.beam(p.rib,zpoint(left,zh),zpoint(right,zl),.41)
        blades(work,ring,ground+4.,z,13.5,p.rib,.69,.86)
        for i in range(1,7):
            t = ground+i*h/6.
            trim(work,ring,t-.91,t,p.rib)
    elif style=='chifley':
        # KPF's stepped planes. The slender spire is above the last step.
        north = middle(ring)
        for r,top in ((.82,221.),(.54,225.),(.30,228.)):
            work.solid(p.gold,scaled(ring,c,r),z-.2,ground+top)
            z = ground+top
        work.beam(p.steel,zpoint(north,z),zpoint(north,ground+244.),.54,.32)
        beacon(work,north,ground+244.,.18)
    elif style=='ribbon':
        work.solid(p.ivory,scaled(ring,c,.93),z-7.7,z,roof=p.stone)
        for i in range(5):
            trim(work,scaled(ring,c,.94),z-.76-i*.7,z-.49-i*.7,p.dark)
    elif style=='8chifley':
        side = frontage(work,ring,(.88,.45))
        for n in range(5):
            q,t = ground+14.+n*23.,ground+37.+n*23.
            side.bar(p.brick,(0.,q),(side.span,t),.97,.82)
            side.bar(p.brick,(0.,t),(side.span,q),.97,.82)


def eye(work,ring,datum):
    """Observation turret, mast and 56 individually modelled stay lines."""
    p = work.p
    c = middle(ring)
    z = lambda v:datum+v
    work.post(p.steel,c,z(0.),z(289.),3.35,32)
    for rot in (-1,1):
        for i in range(28):
            a = TAU*i/28.
            b = a+rot*.42
            p0 = c[0]+19.1*cos(a), c[1]+19.1*sin(a)
            p1 = c[0]+13.7*cos(b), c[1]+13.7*sin(b)
            work.beam(p.steel,zpoint(p0,z(42.)),zpoint(p1,z(239.)),.074)
    profile = [(218,3.55),(227,6.),(231,9.8),(235,13.6),(238,15.4),(239,15.6)]
    for (h0,r0),(h1,r1) in zip(profile,profile[1:]):
        work.loft(p.bronze,[zpoint(q,z(h0)) for q in ellipse(c,r0,r0,42)],
                  [zpoint(q,z(h1)) for q in ellipse(c,r1,r1,42)])
    ring0 = ellipse(c,15.5,15.5,48)
    envelope(work,ring0,z(239.),z(266.),6,197801072,'cylinder',2,
             mat=p.gold,occupation=.86)
    for h in (239.,243.5,248.,252.5,257.,261.5,266.):
        work.post(p.gold,c,z(h-.38),z(h+.23),15.92,48)
    for r,lo,hi,mat in ((14.9,266.,268.,p.gold),(12.8,268.,272.,p.bronze),
                        (9.4,272.,275.,p.gold),(6.7,275.,280.,p.dark),
                        (5.2,280.,284.,p.gold),(3.7,284.,290.,p.rib),
                        (1.1,290.,297.,p.rib),(.49,297.,309.,p.steel)):
        work.post(mat,c,z(lo),z(hi),r,32)
    for h in (274.,281.,286.,291.):
        work.post(p.tungsten,c,z(h),z(h+.31),6.3 if h<285 else 4.1,24)
    work.pin(p.red,c,z(309.),.33)


def quarter(work,ways,datum):
    """Five office stacks from the supplied part outlines. Fixed northeast cut."""
    p = work.p
    hull = clean(line(ways[312373859]))
    rings = [clean(line(ways[i])) for i in range(1120046335,1120046339)]
    rings.append(hull)
    envelope(work,hull,datum,datum+24.,5,312373859,'quay',2,buried=8.,
             mat=p.glass[0],walkup=True)
    heights = (24.,48.,73.,106.,151.,194.)
    for i,(ring,lo,hi) in enumerate(zip(rings,heights,heights[1:])):
        ring = reduce_corners(ring,.15)
        roof = datum+hi
        base = datum+lo
        envelope(work,ring,base,roof,(6,6,9,12,11)[i],1120046335+i,
                 'quay',2,mat=p.glass[0],occupation=.43,block=i)
        trim(work,ring,base+.15,base+.93,p.dark)
        # Glazed atria interrupt the spandrels at the offset of each block.
        n = frontage(work,ring)
        if n.span>13.:
            d = n.span*.31
            a = .04*n.span if i%2 else .65*n.span
            n.panel(p.glass[3],a,a+d,base+.22,base+6.9,.96)
            for j in range(5):
                n.joint(p.rib,a+j*d/4.,base+.22,base+6.9,.14,1.12)
    cap = rings[-1]
    top = []
    for x,y in cap:
        u = (x-min(p_[0] for p_ in cap))/(max(p_[0] for p_ in cap)-min(p_[0] for p_ in cap))
        top.append((x,y,datum+194.3+11.7*u))
    work.loft(p.glass[0],[zpoint(q,datum+194.) for q in cap],top,p.steel)
    for a,b in edges(top):
        work.beam(p.rib,a,b,.32)
    beacon(work,max(top,key=lambda pt:pt[2])[:2],datum+206.,.2)


def petals(work,ring,datum):
    """Approximate changing three-lobed envelope of Crown on Barangaroo."""
    p = work.p
    c = middle(ring)
    rnd = Random(786410713)

    def section(t):
        centre = (c[0]+4.*t,c[1]-7.*t)
        phase = -.35+1.55*t
        result = []
        for i in range(42):
            u = TAU*i/42
            radius = (23.6-6.7*t+3.6*sin(pi*t))*(1.+.16*cos(3.*u))
            result.append((centre[0]+radius*cos(u+phase),
                           centre[1]+radius*sin(u+phase),
                           datum+39.+t*232.-max(0.,t-.88)*73.*(1.-cos(u))))
        return result
    bottom = section(0.)
    for i in range(64):
        top = section((i+1.)/64.)
        for j in range(42):
            k = (j+1)%42
            def row(t,a,b):
                return tuple(s+(e-s)*t for s,e in zip(a,b))
            a,b = bottom[j],bottom[k]
            c0,d = row(.77,a,top[j]),row(.77,b,top[k])
            profile=rnd.random()
            warmth=rnd.choice((0,1,1,2,2,4))
            def patch(m,u0,u1,v0,v1):
                lo,hi=row(v0,a,top[j]),row(v0,b,top[k])
                end1,end2=row(v1,a,top[j]),row(v1,b,top[k])
                work.plane(m,[row(u0,lo,hi),row(u1,lo,hi),row(u1,end1,end2),row(u0,end1,end2)])
            for m in range(3):
                # Three distinct lights in each sector of the lobed curtain.
                x=m/3.
                patch(p.steel,x,x+.021,.0,.78)
                skin=p.glass[4] if profile>.81 or (i>22 and j%6==3) else p.glass[2]
                if profile>.58 or rnd.random()>.68:
                    patch(skin,x+.021,x+1/3.,0,.78)
                    continue
                low=rnd.uniform(.079,.617)
                patch(skin,x+.021,x+1/3.,0.,low)
                patch(p.rooms[warmth][rnd.choice([0,0,1,2,3])],x+.021,x+1/3.,low,.682)
                patch(p.rooms[warmth][rnd.choice([0,1,2,3,5])],x+.021,x+1/3.,.682,.777)
            work.plane(p.steel,[c0,d,top[k],top[j]])
            if j%7==0 or i<=16:
                work.beam(p.rib,a,top[j],.143)
            if i>26 and j%7 in (3,4):
                work.beam(p.steel,a,top[k],.10)
            if j%6==1 and i>19:
                work.beam(p.glass[0],row(.363,a,top[j]),row(.363,b,top[k]),.105)
        bottom = top
    work.plane(p.dark,bottom)


# Architecture-specific interpretations. A numeric value here can be an
# estimate. The measurement register distinguishes these from surveyed tags.
# Heights above local grade, occupied divisions, facade and optional crown.
PROFILES = {
    'Governor Phillip Tower': (227., 50, 'granite', 'governor'),
    'Governor Macquarie Tower': (145., 41, 'granite', ''),
    'Salesforce Tower': (263., 55, 'glass', 'salesforce'),
    'Deutsche Bank Plaza': (160., 39, 'glass', 'deutsche'),
    'Grosvenor Place': (180., 44, 'ribbon', 'ribbon'),
    'One Bligh Street': (133., 28, 'bligh', ''),
    'Gateway at 1 Macquarie Place': (164., 46, 'glass', ''),
    'AMP Building': (113.9, 26, 'granite', ''),
    '55 Pitt': (230.,55,'glass','topped'),
    'Aurora Place': (160., 41, 'glass', 'aurora'),
    '8 Chifley': (140., 36, 'glass', '8chifley'),
    'Shangri-La Hotel': (127., 37, 'hotel', ''),
    'Hotel Intercontinental': (100., 30, 'hotel', ''),
    'Quay West Apartments': (142., 44, 'balcony', ''),
    'Sydney Harbour Marriott Hotel': (12., 3, 'hotel', 'marriott'),
    'Bennelong Apartments': (46., 15, 'balcony', ''),
    'Pullman Quay Grand Sydney': (48., 15, 'balcony', ''),
    'Opera Quays': (39.,12,'balcony',''),
    'Crown Sydney Hotel Resort': (40., 7, 'ribbon', ''),
    'Museum of Contemporary Art': (24.,5,'civic',''),
    'Overseas Passenger Terminal': (13.,2,'ribbon','terminal'),
    'Park Hyatt Sydney': (15.,4,'balcony',''),
    'Government House': (11.,2,'civic','turrets'),
}
PARTS = {
    544255599: (194.,59,'apartment',''),
    1116329935: (106.,26,'sandhotel',''),
    538102315: (110.,30,'hotel',''),
    538102314: (137.,45,'balcony',''),
    1068760240: (247.,71,'apartment',''),
    1068760241: (230.,68,'apartment',''),
    1068760242: (104.,30,'apartment',''),
    544269335: (195.,42,'chifley',''),
    544269336: (210.,3,'chifley',''),
    544269337: (217.,2,'chifley','chifley'),
    544255597: (16.,4,'apartment',''),
    335687879: (14.,3,'ribbon',''),
    1116329936: (18.,4,'sandhotel',''),
}
# Separate OSM parts built from the parent or from a dedicated profile below.
RESERVED = {197801072,312373859,1120046335,1120046336,1120046337,1120046338,
            1024708692,1024708693,1116329933,1116329934,786410713}


def in_site(pos):
    x,y = pos
    # Transfer plane is landward of the Opera House. Neither that building
    # nor the bridge, its south pylons or a water surface belongs here.
    if -175.<x<143. and y>-176.:
        return False
    if x < -1410. or x>685. or y>209. or y < -2140.:
        return False
    if y>0 and x<-675.:
        return False
    return True


def other_details(work,ring,d,h,style,ways):
    p = work.p
    c = middle(ring)
    if style=='aurora':
        # The outboard glass blade arches back from the high corner.
        wing = clean(line(ways[1024708692]))
        y0,y1 = min(q[1] for q in wing),max(q[1] for q in wing)
        r = [zpoint(q,d+158.+30.*(q[1]-y0)/(y1-y0)) for q in wing]
        work.loft(p.glass[3],[zpoint(q,d+28.) for q in wing],r,p.steel)
        for a,b in edges(r):
            work.beam(p.rib,a,b,.32)
        fin = clean(line(ways[1024708693]))
        t = middle(fin)
        work.loft(p.steel,[zpoint(q,d+153.) for q in fin],
                  [zpoint(q,d+218.9) for q in scaled(fin,t,.063)])
        work.pin(p.red,t,d+218.9,.15)
        east = frontage(work,ring,(.82,.55))
        work.plane(p.glass[3],[east.at(0.,d+154.,.12),east.at(east.span,d+154.,.12),
                               east.at(east.span,d+184.,.12),east.at(0.,d+155.,.12)])
        for i in range(14):
            u = i/14.
            v = (i+1)/14.
            east.bar(p.rib,(east.span*u,d+155.+29.*u),(east.span*v,d+155.+29.*v),.25,.16)
            if i:
                east.bar(p.steel,(east.span*u,d+155.),(east.span*u,d+155.+29.*u),.15,.18)
    elif style=='topped':
        # Mirvac confirmed topping-out in November 2026. Show the upper
        # structure in fit-out with unoccupied slabs and vertical screening.
        for f in faces(work,ring):
            if f.span<2.:
                continue
            for floor_index in range(5):
                q = d+h-20.+floor_index*4.
                f.panel(p.dark,0.,f.span,q,q+3.56,.24)
                f.lip(p.stone,0.,f.span,q+3.93,.04,.46,.31)
            for j in range(max(1,round(f.span/4.))):
                f.joint(p.steel,.13+j*4.,d+17.,d+h,.24,.47)
        work.solid(p.dark,scaled(ring,c,.68),d+h-.15,d+h+1.65)
        beacon(work,ring[0],d+h)
    elif style=='marriott':
        # The named way tags the three-storey podium only. Keep its tower
        # within that footprint, leaving the Pitt Street frontage exposed.
        s = (cos(-.113),sin(-.113))
        k = drift(c,s,3.,-2.)
        outline = square(k,21.,33.,s)
        envelope(work,outline,d+11.8,d+124.,29,335687066,'hotel',2,
                 mat=p.ivory,occupation=.31)
        work.solid(p.stone,square(k,18.,25.,s),d+124.,d+130.)
        trim(work,square(k,18.,25.,s),d+128.1,d+128.5,p.blue)
    elif style=='terminal':
        face = frontage(work,ring,(1.,0.))
        for i in range(18):
            x = i*face.span/17.
            face.joint(p.rib,x,d,d+h+1.,.39,1.42)
            if i%2==0:
                work.pin(p.tungsten,face.at(x,d+6.,1.65)[:2],d+6.,.25)
        face.lip(p.ivory,0.,face.span,d+h,.12,2.25,.64)
        face.lip(p.steel,0.,face.span,d+5.8,.04,2.05,.35)
        outer = max(ring,key=lambda x:x[1])
        work.post(p.ivory,outer,d-.2,d+16.,4.6,20)
        work.post(p.steel,outer,d+16.,d+16.8,5.1,20)
    elif style=='turrets':
        span = sorted(ring,key=lambda q:q[0])
        for k in (span[0],span[-1],max(ring,key=lambda q:q[1])):
            work.solid(p.sand,square(k,4.4,4.4),d+6.,d+15.5)
            for q in square(k,4.,4.):
                work.solid(p.ivory,square(q,.82,.82),d+15.5,d+16.4)


def architecture(work, ways, land):
    p = work.p
    tally = Counter()
    anchors = {}
    eye_at = middle(line(ways[197801072]))
    for ident, operation, alias, height in ((197801072,eye,'Sydney Tower',309.),
                                    (312373859,quarter,'Quay Quarter Tower',206.),
                                    (786410713,petals,'Crown | three petals',271.)):
        ring = clean(line(ways[ident]))
        c = middle(ring)
        d = land.ground(c)
        if ident == 312373859:
            operation(work,ways,d)
        else:
            operation(work,ring,d)
        work.flush(alias,ident)
        anchors[alias] = [ident,*c,d,height]

    # Structural exclusions shared with the supplemental garden planting.
    occupied = defaultdict(list)
    for ident,row in ways.items():
        tag = row.get('tags',{})
        if ident in RESERVED or not ('building' in tag or 'building:part' in tag):
            continue
        name = tag.get('name','')
        part = tag.get('building:part') or tag.get('building')
        if (part in ('no','underground','bridge','ruins','boat','houseboat') or
                tag.get('location')=='underground' or tag.get('bridge') or
                'Harbour Bridge' in name or 'Opera House' in name or
                number(tag.get('layer'))<0):
            continue
        vertices = line(row)
        if len(vertices)<4 or gap(vertices[0],vertices[-1])>.15:
            continue
        c = middle(vertices)
        x,y = c
        if not in_site(c) or not inside(c,land.bound):
            continue
        if gap(c,eye_at)<8. and number(tag.get('height')) > 220.:
            continue
        ring = clean(vertices)
        if len(ring)<3 or area(ring)<8.:
            continue
        if y>-875. and -810.<x<640.:
            xx,yy = zip(*ring)
            for i in range(floor(min(xx)/24.),floor(max(xx)/24.)+1):
                for j in range(floor(min(yy)/24.),floor(max(yy)/24.)+1):
                    occupied[i,j].append(ring)
        seed = int(ident)
        rng = Random(seed)
        height = number(tag.get('height'))
        floors = round(number(tag.get('building:levels')))
        level = number(tag.get('min_height'),number(tag.get('building:min_level'))*3.43)
        custom = PARTS.get(ident,PROFILES.get(name))
        if name=='Australia Square' and height>130.:
            custom = (170.,50,'cylinder','')
        if name=='25 Martin Place' and height>150.:
            custom = (228.,60,'limestone','')
        if ident in (544269336,544269337):
            level = 195. if ident==544269336 else 210.
        if custom:
            height,floors,kind,style = custom
            tally['individual_profile'] += 1
        else:
            style = ''
            hotel = part in ('residential','apartments','hotel','house','terrace','detached')
            kind = ('hotel' if part=='hotel' else 'apartment') if hotel else 'office'
            if part in ('shed','roof','service','garages','garage','carport','canopy'):
                kind = 'plant'
                if not height:
                    height = max(level+1.,(floors or 1)*3.8)
            if height>0:
                tally['tagged_height'] += 1
            elif floors>0:
                height = floors*(3.12 if hotel else 3.61)+.73
                tally['storey_estimate'] += 1
            else:
                # Limit unmeasured mass to a low block at its real lot.
                floors = 2 if area(ring)<155. else 3 if y>-460. else 4
                height = max(level+2.5,floors*3.54)
                tally['low_block_estimate'] += 1
            if kind!='plant' and height<22. and not hotel:
                kind = 'warehouse'
            if not floors or level>0:
                floors = max(1,round((height-level)/(3.17 if hotel else 3.65)))
        if height-level<.65 or height>320.:
            continue
        # Keep the high southern roofline, suppress only very remote backfill.
        if not custom and ((y < -1480. and height<42.) or (x<-1070. and height<21.)
                           or (y < -900. and height<10.)):
            continue
        detail = 2 if custom else int(height>51. or (-753.<x<200. and y>-477.))
        ring = reduce_corners(ring,.07 if detail==2 else .32)
        if len(ring)<3 or area(ring)<5.:
            continue
        d = land.ground(c)
        if ident in (544269335,544269336,544269337):
            d = land.ground(middle(line(ways[544269335])))
        if name=='Crown Sydney Hotel Resort':
            d = land.ground(middle(line(ways[786410713])))
        if name in ('Overseas Passenger Terminal','Park Hyatt Sydney'):
            d = 2.35
        label = name or 'Part '+str(ident)
        if custom:
            work.flush()
        # Extend walls through uneven terrain. The sill and roof levels remain
        # level in world coordinates even where the lowered street turns a corner.
        skirt = 0. if level>0. else min(18.,max(1.,d+.25))
        skin = None
        if name=='Salesforce Tower':
            skin = p.glass[0]
        elif name=='Gateway at 1 Macquarie Place':
            skin = p.glass[1]
        elif kind=='chifley':
            skin = p.bronze
        elif kind=='sandhotel':
            skin = p.sand
        elif kind=='warehouse' and rng.random()<.63:
            skin = p.brick
        elif name in ('Grosvenor Place','Australia Square'):
            skin = p.glass[2]
        elif kind=='plant':
            skin = p.dark
        roof = d+height
        room_top = roof-{'governor':16.,'salesforce':14.,'ribbon':7.5}.get(style,0.)
        occupation = .105 if ident in (1116329935,544255599) else None
        if style=='topped':
            occupation = .029
        envelope(work,ring,d+level,room_top,floors,seed,kind,detail,skirt,skin,
                 occupation=occupation,
                 walkup=(level==0 and y>-627.))
        if style:
            crownwork(work,ring,d,height,style)
            other_details(work,ring,d,height,style,ways)
        if name=='AMP Building':
            blades(work,ring,d+5.,roof,3.4,p.gold,.21,.43)
            trim(work,ring,roof-1.63,roof-.77,p.rib)
            for f in faces(work,ring):
                if f.n[1]<.51:
                    continue
                for k in range(1,26):
                    sill = d+height*k/26.
                    f.panel(p.gold,.01,f.span-.01,sill-.71,sill-.31,.14)
        if name=='Australia Square' and height>130.:
            blades(work,ring,d+4.,roof,5.,p.ivory,.27,.49)
            work.post(p.stone,c,roof,roof+2.8,15.,34)
        if name=='One Bligh Street':
            blades(work,ring,d+3.,roof,3.4,p.rib,.084,.66)
        if ident==544255599:
            work.solid(p.steel,scaled(ring,c,.59),roof,roof+2.9)
        if kind=='chifley':
            blades(work,ring,d+level,roof,4.6,p.gold,.24,.29)
        if detail and not style and not custom and height>28. and inside(c,ring):
            # Small recessed lift overruns and louvred plant. Stay within
            # the lot and keep service furniture out of the observation tower.
            if rng.random()<.66:
                offset = min(8.,sqrt(abs(area(ring)))*.19)
                plant = square(c,offset*1.45,offset)
                if all(inside(q,ring) for q in plant):
                    work.solid(p.dark,plant,roof,roof+rng.uniform(1.4,3.25),p.steel)
            if height>119. and rng.random()<.31:
                beacon(work,ring[0],roof,.19)
        if custom:
            work.flush(label,ident)
            anchors[label] = [ident,*c,d,height]
        else:
            work.limit()
    work.flush()
    return occupied,dict(tally),anchors


def station(work,ways):
    """Circular Quay viaduct. Both rails use actual OSM centre lines."""
    p = work.p
    for ident in (51065528,142670304):
        path = line(ways[ident])
        for a,b in zip(path,path[1:]):
            if gap(a,b)<.1:
                continue
            w = ((b[0]-a[0])/gap(a,b),(b[1]-a[1])/gap(a,b))
            work.solid(p.dark,strip(a,b,4.2),9.,9.37)
            for s in (-.7175,.7175):
                work.beam(p.steel,zpoint(drift(a,w,0.,s),9.46),
                          zpoint(drift(b,w,0.,s),9.46),.12)
    # Landward continuation of the road is deliberately bounded before
    # the Harbour Bridge approach. Deck sections are estimated in AHD.
    west = xy(-33.8611365,151.208091)
    east = xy(-33.8615275,151.212567)
    run = gap(west,east)
    w = ((east[0]-west[0])/run,(east[1]-west[1])/run)
    for width,z0,z1,mat in ((20.4,8.32,9.04,p.stone),(22.45,15.76,16.82,p.ivory),
                            (21.45,16.82,17.14,p.road)):
        work.solid(mat,strip(west,east,width),z0,z1)
    for lateral in (-10.82,10.82):
        a,b = drift(west,w,0.,lateral),drift(east,w,0.,lateral)
        work.solid(p.ivory,strip(a,b,.42),16.82,18.1)
        work.beam(p.steel,zpoint(a,18.31),zpoint(b,18.31),.13)
    for k in range(30):
        q = along(west,east,(k+.5)/30.)
        for side in (-1,1):
            v = drift(q,w,0.,side*7.6)
            work.solid(p.stone,square(v,1.31,1.66,w),.4,15.85)
            work.solid(p.ivory,square(v,3.47,2.12,w),7.5,8.34)
            if k%2:
                work.pin(p.tungsten,v,7.25,.29)
        if k%3==0:
            v = drift(q,w,0.,10.53)
            work.post(p.steel,v,17.5,23.45,.074,5)
            work.pin(p.lamp,v,23.47,.22)
    for side in (-1.,1.):
        v = drift(west,w,run*.59,7.32*side)
        work.solid(p.ivory,square(v,177.,5.05,w),9.04,9.99)
        a,b = drift(v,w,-88.2,2.3*side),drift(v,w,88.2,2.3*side)
        work.beam(p.steel,zpoint(a,11.2),zpoint(b,11.2),.12)
        for i in range(32):
            c = along(a,b,i/31.)
            work.post(p.frame,c,9.92,15.86,.11,5)
            if i%6!=0:
                work.solid(p.marine,square(drift(c,w,1.65,-1.45*side),2.55,.27,w),15.13,15.32)
    work.flush('City Circle and Cahill', '51065528,142670304')


def pontoon(work,ring,tag):
    p = work.p
    c = middle(ring)
    if not (-558.<c[0]<-190. and -498.<c[1]<43.) or area(ring)<25.:
        return
    fixed = tag.get('floating')=='no'
    roof = 2.27 if fixed else 1.26
    work.solid(p.wall,ring,-.12,roof,p.walk)
    front = max(faces(work,ring),key=lambda f:f.span,default=None)
    if front is None:
        return
    if front.span < 9.:
        return
    axis = front.u
    if axis[1]<0:
        axis = (-axis[0],-axis[1])
    extent = [axis[0]*(x-c[0])+axis[1]*(y-c[1]) for x,y in ring]
    side = [axis[0]*(y-c[1])-axis[1]*(x-c[0]) for x,y in ring]
    size,across = max(extent)-min(extent),max(side)-min(side)
    for j in (-1.,1.):
        for i in (-1.,0.,1.):
            v = drift(c,axis,size*i*.43,j*across*.416)
            work.post(p.frame,v,-1.,roof+1.25,.24,6)
            work.pin(p.ivory,v,roof+1.25,.27)
            if i>0:
                work.pin(p.lamp,v,roof+1.66,.16)
    if c[1]>-367. or size < 23. or across<7.:
        return
    width,length = min(across*.68,13.4),size*.88
    eave = roof+4.21
    for s in (-1.,1.):
        a,b = drift(c,axis,-length*.5,s*width*.5),drift(c,axis,length*.5,s*width*.5)
        mid0,mid1 = drift(c,axis,-length*.5),drift(c,axis,length*.5)
        work.plane(p.steel,[zpoint(a,eave),zpoint(b,eave),zpoint(mid1,eave+.74),
                           zpoint(mid0,eave+.74)])
        work.beam(p.ivory,zpoint(a,eave),zpoint(b,eave),.32)
        for i in range(7):
            v = along(a,b,i/6.)
            work.post(p.steel,v,roof,eave,.105,5)
            if i<6:
                m = along(a,b,(i+.45)/6.)
                work.solid(p.tungsten,square(m,length*.118,.12,axis),eave-.39,eave-.24)


def streets(work,ways,shore,land):
    p = work.p
    for row in list(ways.values())+shore:
        tag = row.get('tags',{})
        if tag.get('man_made')=='pier':
            v = line(row)
            if len(v)>3 and gap(v[0],v[-1])<.15:
                ring = clean(v)
                if len(ring)>=3:
                    pontoon(work,ring,tag)
            continue
        mode = tag.get('highway')
        if mode not in ('primary','secondary','tertiary','residential','motorway',
                        'trunk','pedestrian','footway'):
            continue
        if (tag.get('tunnel') or tag.get('bridge') or tag.get('indoor') or
            tag.get('area')=='yes' or number(tag.get('layer'))!=0 or tag.get('covered')=='yes'
                or tag.get('access')=='private' or 'Harbour Bridge' in tag.get('name','')):
            continue
        path = line(row)
        foot = mode in ('pedestrian','footway')
        if len(path)<2:
            continue
        x,y = middle(path)
        if (y<-1300. or x<-1050. or (foot and (y<-806. or x<-740.)) or
                not in_site((x,y)) or (x< -450. and y>139.)):
            continue
        width = max(1.65,min(7.,number(tag.get('width'),2.36))) if foot else (
                max(4.7,min(16.,3.16*number(tag.get('lanes'),2.))))
        for a,b in zip(path,path[1:]):
            distance = gap(a,b)
            if distance < .3 or distance > 520.:
                continue
            num = max(1,ceil(distance/12.))
            for k in range(num):
                pa,pb = along(a,b,k/num),along(a,b,(k+1)/num)
                c = along(pa,pb,.5)
                if not in_site(c) or not inside(c,land.bound):
                    continue
                points = strip(pa,pb,width)
                up = .094 if foot else .115
                work.plane(p.walk if foot else p.road,[zpoint(q,land.ground(q)+up) for q in points])
                if not foot and distance > 4.:
                    left,right = points[0],points[1]
                    work.beam(p.stone,zpoint(left,land.ground(left)+.17),
                              zpoint(right,land.ground(right)+.17),.19)
                    if width>7.:
                        a1,b1 = along(pa,pb,.1),along(pa,pb,.51)
                        work.beam(p.ivory,zpoint(a1,land.ground(a1)+.18),
                                  zpoint(b1,land.ground(b1)+.18),.104)
        work.limit()
    work.flush('Ferry pontoons and streets')


def clump(work,c,rx,ry,h,colour,rnd):
    """Uneven three-dimensional leaf clusters on individual branches."""
    n = 7
    phase = rnd.uniform(0.,1.)
    bottom = []
    for z,scale in ((-.83,.27),(-.19,.97),(.57,.72),(.93,.31)):
        upper = []
        for i in range(n):
            theta = i*TAU/n+phase+rnd.uniform(-.1,.1)
            delta = scale*rnd.uniform(.79,1.19)
            upper.append((c[0]+cos(theta)*rx*delta,c[1]+sin(theta)*ry*delta,
                          c[2]+(z+rnd.uniform(-.1,.1))*h))
        if bottom:
            work.loft(colour,bottom,upper,caps=False)
        else:
            work.plane(colour,upper[::-1])
        bottom = upper
        phase += .19
    work.plane(colour,bottom)


def tree(work,pos,h,z,seed,palm=False):
    p = work.p
    rnd = Random(seed)
    spread = h*rnd.uniform(.25,.4)
    tilt = drift(pos,(1.,0.),rnd.uniform(-.35,.35),rnd.uniform(-.35,.35))
    if palm:
        top = zpoint(tilt,z+h*.89)
        work.beam(p.timber,zpoint(pos,z-.41),top,.45,.73,6)
        for i in range(14):
            angle = i*2.39996
            u = cos(angle),sin(angle)
            r = spread*rnd.uniform(.65,1.)
            dz = rnd.uniform(-.15,.47)*spread
            q = zpoint(drift(tilt,u,r*.53),top[2]+dz)
            q1 = zpoint(drift(tilt,u,r),top[2]+dz-.4*spread)
            sides = [zpoint(drift(q,u,0.,side*.33),q[2]-.16) for side in (-1.,1.)]
            for v in sides:
                work.plane(p.woods[i%4],[top,v,q])
                work.plane(p.woods[i%4],[q,v,q1])
        return
    fork = zpoint(tilt,z+.38*h)
    work.beam(p.timber,zpoint(pos,z-.6),fork,h*.048,.64,6)
    for i in range(6):
        angle = TAU*i/5. + rnd.random()*.44
        r = spread*(rnd.uniform(.36,.79) if i<5 else .09)
        a = tilt[0]+cos(angle)*r,tilt[1]+sin(angle)*r
        tip = zpoint(a,z+h*(rnd.uniform(.52,.77) if i<5 else .829))
        work.beam(p.timber,fork,tip,h*.024,.36)
        clump(work,tip,spread*rnd.uniform(.44,.79),spread*rnd.uniform(.47,.76),
              h*rnd.uniform(.17,.28),rnd.choice(p.woods),rnd)


def green_and_light(work,shore,occupied,land):
    p = work.p
    planted = defaultdict(list)
    lamps = []
    counts = Counter()

    def fits(q):
        x,y = q
        if not (-825.<x<637. and -876.<y<196. and in_site(q) and inside(q,land.bound)):
            return False
        return not any(inside(q,ring) for ring in occupied.get((floor(x/24.),floor(y/24.)),()))

    def insert(q,h,seed,origin,palm=False):
        if not fits(q):
            return
        x,y = q
        a,b = floor(x/14.),floor(y/14.)
        distance = 2.9 if origin=='surveyed' else 7.8
        if any(gap(q,v)<distance for dx in (-1,0,1) for dy in (-1,0,1)
               for v in planted.get((a+dx,b+dy),())):
            return
        planted[a,b].append(q)
        tree(work,q,h,land.ground(q),seed,palm)
        counts[origin]+=1
        work.limit()

    def post(q,h,mat,parameter):
        if any(gap(q,v)<5.4 for v in lamps):
            return
        lamps.append(q)
        z = land.ground(q)
        work.post(p.frame,q,z-.36,z+h,.083,6)
        work.post(p.frame,q,z-.18,z+.58,.198)
        work.post(p.steel,q,z+h-.18,z+h,.205)
        work.pin(mat,q,z+h+.17,.168 if parameter else .206)
        work.post(p.dark,q,z+h+.37,z+h+.435,.22,8)

    for row in shore:
        if row['type']!='node':
            continue
        tag = row.get('tags',{})
        q = point(row)
        ident = row['id']
        if tag.get('natural')=='tree':
            species = (tag.get('species','')+' '+tag.get('genus','')).lower()
            palm = any(t in species for t in ('phoenix','washingtonia','livistona','palm'))
            h = number(tag.get('height'),Random(ident).uniform(8.9,17.3))
            insert(q,min(28.,max(4.1,h)),ident,'surveyed',palm)
        elif tag.get('highway')=='street_lamp' and fits(q):
            post(q, min(10.,number(tag.get('height'),5.6)),p.lamp,1)
    for row in shore:
        if row.get('tags',{}).get('natural')!='tree_row':
            continue
        for i,q in enumerate(sample_path(line(row),9.7)):
            ident = row['id']*137+i
            insert(q,Random(ident).uniform(8.,13.),ident,'row')
    # Botanical plantings fill gaps between isolated mapped trees. Leave
    # open grass at the lip and keep night sky through the irregular crown.
    woods = [
        (-84.,-448.,61.,176.,57),(-17.,-304.,56.,95.,29),
        (72.,-367.,64.,120.,35),(155.,-524.,171.,74.,47),
        (98.,-651.,186.,75.,53),(340.,-737.,128.,70.,33),
        (612.,-554.,68.,228.,39),(-563.,-240.,37.,85.,16),
        (-556.,30.,68.,91.,17),(-666.,119.,80.,99.,17)]
    rng = Random(140878)
    for x,y,rx,ry,n in woods:
        for _ in range(n):
            angle = rng.random()*TAU
            radius = sqrt(rng.random())
            q = (x+radius*rx*cos(angle),y+radius*ry*sin(angle))
            if land.indices[land.quay].find(zpoint(q,0.))[2]>13.:
                insert(q,rng.uniform(8.,21.),rng.randrange(1,100000000),'estimated')
    work.flush('Domain, Gardens and mapped street lights')
    west = [v for v in land.coast if v[0]<-190. and v[1]<65.]
    for i,v in enumerate(sample_path(west,21.8)):
        j = min(range(len(west)-1),key=lambda n:gap(v,west[n])+gap(v,west[n+1]))
        a,b = west[j:j+2]
        w = ((b[0]-a[0])/gap(a,b),(b[1]-a[1])/gap(a,b))
        q = drift(v,w,0.,2.5)
        if fits(q):
            post(q,4.66,p.marine if i%6==0 else p.lamp,0)
            if i%3==0:
                insert(drift(v,w,0.,7.),10.5,i+36000,'estimated',True)
    work.flush('Promenade globes and palms')
    return dict(counts),len(lamps)


def build(light_scale=1.0):
    """Add one stationary city to the active scene. Return a cloud-readable record."""
    _worker()
    if not isfinite(light_scale) or light_scale<0:
        raise ValueError('Invalid window and fixture exposure')
    if bpy.data.collections.get(SITE):
        raise RuntimeError('Sydney city already exists. Use a fresh setup.')
    sources = load('sydney.json')
    shore = load('shoreline.json')
    ways = {w['id']:w for w in sources['elements'] if w['type']=='way'}
    collection = bpy.data.collections.new(SITE)
    bpy.context.scene.collection.children.link(collection)
    collection['map_data'] = '© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright'
    collection['terrain'] = 'NSW Contours © DCS Spatial Services 29 December 2026. Interpolated. CC BY 4.0.'
    collection['origin_lat_lon'] = list(ORIGIN)
    collection['emission_scale'] = float(light_scale)
    surface = Surface(light_scale)
    land = Relief()
    work = Work(collection,surface,'Circular Quay')
    land.form(work)
    work.label = 'Sydney blocks'
    occupied,profile_counts,landmarks = architecture(work,ways,land)
    station(work,ways)
    work.label = 'Streets and piers'
    streets(work,ways,shore['elements'],land)
    work.label = 'Planted skyline'
    planting,lamps = green_and_light(work,shore['elements'],occupied,land)
    work.flush()
    result = dict(collection=collection.name,meshes=len(work.objects),faces=work.total,
                  source_time=sources['osm3s']['timestamp_osm_base'],
                  contour_levels=sorted(land.indices),buildings=profile_counts,trees=planting,
                  lamp_count=lamps,anchors=landmarks)
    print('HARBOURTOWN',json.dumps(result,sort_keys=True),flush=True)
    return result

