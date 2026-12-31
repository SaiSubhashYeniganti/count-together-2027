"""World-space Sydney spectator boats for the private 98 opening study.

All dimensions in metres. +X forward and +Y port on each hull. World X east,
Y north, Z up. See Flotilla.md for the chart assumptions and build contract.
"""
import os
import sys
from pathlib import Path


def _worker():
    if (sys.platform != "linux"
            or not os.environ.get("NY27_CLOUD_GPU", "").startswith("GPU-")
            or not Path("/dev/nvidiactl").exists()):
        raise RuntimeError("Verified NY27 cloud GPU required. Pause and notify owner.")


_worker()
from collections import namedtuple
from math import atan2, cos, degrees, exp, hypot, isfinite, pi, radians, sin, sqrt, tanh
from random import Random

import bpy
from mathutils import Vector as V

_Shape = namedtuple("_Shape", "length beam draft freeboard air")
# Fleet envelopes. Air includes an estimate for the anchor light or whip.
_TYPES = {
    "launch": _Shape(14.56, 4.57, 1.16, 1.51, 6.20),
    "weekender": _Shape(8.94, 3.00, .68, 1.19, 3.94),
    "hardtop": _Shape(13.35, 4.21, 1.06, 1.39, 4.92),
    "flybridge": _Shape(12.68, 4.15, 1.08, 1.31, 6.57),
    "sloop": _Shape(12.87, 4.18, 1.95, 1.13, 18.33),
    "daycat": _Shape(11.60, 6.50, 1.10, 1.17, 16.25),
    "charter": _Shape(18.65, 7.08, 1.34, 1.49, 7.62),
}
_UP = V((0., 0., 1.))
_TAU = pi * 2.
_fleet = []
_options = None
_collection = None
_report = None
_book = {}
_palette = {}


def _mix(a, b, t):
    return a + t * (b - a)


def _smooth(a, b, t):
    f = max(0., min(1., (t-a)/(b-a)))
    return f*f*(3.-2.*f)


def _material(name, colour, rough=.4, metal=0., emission=0., tint=None, coat=0.):
    m = bpy.data.materials.new("Moorings | " + name)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*colour, 1.)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = .142
    if emission:
        p.inputs["Emission Color"].default_value = (*(tint or colour), 1.)
        p.inputs["Emission Strength"].default_value = emission * _options["light_scale"]
        if hasattr(m, "cycles"):
            m.cycles.emission_sampling = "NONE"
    _palette[name] = m
    return m


class _View:
    """Initial camera only. No dependency on the current Blender camera."""
    def __init__(self,eye,aim,lens):
        self.eye,self.aim = V(eye),V(aim)
        self.mm = float(lens)
        if (len(self.eye)!=3 or len(self.aim)!=3 or not all(isfinite(a)
                for a in (*self.eye,*self.aim,self.mm)) or self.mm<=0 or self.eye.z<=0):
            raise ValueError("Expected an above-water view and positive focal length")
        self.axis = (self.aim-self.eye).normalized()
        self.right = self.axis.cross(_UP).normalized()
        if self.right.length < .9:
            raise ValueError("Camera needs a horizontal sightline")
        self.forward = _UP.cross(self.right)
        self.up = self.right.cross(self.axis)

    def xy(self,u,depth):
        p = self.eye + self.forward*depth + self.right*((u-.5)*36.*depth/self.mm)
        return float(p.x),float(p.y)

    def project(self,p):
        d = V(p)-self.eye
        depth = d.dot(self.axis)
        if depth<=.01:
            return None
        return (.5+self.mm*d.dot(self.right)/(36.*depth),
                .5-self.mm*d.dot(self.up)/(20.25*depth))

    def ground(self,x,y):
        p = V((x,y,0.))-self.eye
        return p.dot(self.forward),p.dot(self.right)


def _zone(x,y,length):
    """Conservative interiors estimated by eye from the 31 Dec 2026 map.

    Deliberately leaves the central channel and the NE ferry lane empty.
    The returned distance is to the inset study polygons, not a legal limit.
    """
    edge = 16.+length*.54
    limits = {
        "Neutral Bay approach": min(x-526.,1448.-x,831.-y,
                                    (y-670.+.18*x)/1.017,(y-.71*x+438.)/1.227),
        "Athol Bay approach": min(x-1490.,2206.-x,856.-y,
                                  (y-693.+.192*x)/1.019,(.746*x-624.-y)/1.248),
        "Farm Cove": min(x-226.,464.-x,y+470.,-133.-y,(38.-.33*x-y)/1.054)
                     if length<=15. else -1.e5,
    }
    zone = max(limits,key=limits.get)
    return (zone,limits[zone]) if limits[zone]>=edge else (None,None)


def _world(x,y,h,local):
    a,b,c = local
    return (x+a*cos(h)-b*sin(h),y+a*sin(h)+b*cos(h),c)


def _probe(view,row):
    # Approximate screen envelope, independent from the actual rendered proof.
    x,y,h = row["x"],row["y"],radians(row["heading"])
    kind = row["kind"]
    s = _TYPES[kind]
    def project(a,b,z):
        return view.project(_world(x,y,h,(a,b,z)))
    high = {"launch":3.36,"weekender":2.93,"hardtop":3.17,"flybridge":5.14,
            "sloop":2.94,"daycat":3.31,"charter":6.16}[kind]
    points = [project(s.length*t,s.beam*j,k) for t in (-.5,.5)
              for j in (-.5,.5) for k in (0.,s.freeboard)]
    points.extend(project(s.length*t,s.beam*j,high)
                  for t in (-.304,.218) for j in (-.424,.424))
    if None in points:
        return None
    us,vs = zip(*points)
    mast = project(s.length*(.078 if kind in ("sloop","daycat") else -.065),0.,s.air)
    if mast is None:
        return None
    depth,side = view.ground(x,y)
    u,v = project(0.,0.,2.13)
    clear = not ((min(us)<.668 and max(us)>.331 and min(vs)<.717)
                 or (min(us)<.56 and max(us)>.44 and min(vs)<.835)
                 or (.309<mast[0]<.692 and mast[1]<.711))
    return dict(depth=depth,lateral=side,u=u,v=v,rect=[min(us),min(vs),max(us),max(vs)],
                mast=list(mast),clear=clear,visible=max(us)>0. and min(us)<1.
                and max(vs)>0. and min(mast[1],min(vs))<1.)


def _row(kind,x,y,heading,role,variant,phase):
    s = _TYPES[kind]
    zone,margin = _zone(x,y,s.length)
    if not zone:
        return None
    return dict(kind=kind,x=float(x),y=float(y),heading=float(heading),role=role,
                variant=int(variant),phase=float(phase),zone=zone,margin=margin)


def _fits_water(view,row):
    depth,side = view.ground(row["x"],row["y"])
    radius = _TYPES[row["kind"]].length*.6+3.
    return (abs(side)+radius<_options["sea_width"]*.5
            and depth>radius+3. and depth+radius<_options["sea_length"]-16.)


def _separate(row,others):
    for q in others:
        d = hypot(row["x"]-q["x"],row["y"]-q["y"])
        # The drawn anchorage is an instant under a common fetch. Swinging
        # circles, depth clearances and holding ground are not surveyed here.
        if d < 7.15+.57*(_TYPES[row["kind"]].length+_TYPES[q["kind"]].length):
            return False
    return True


def _try(view,kind,u,d,heading,role,variant,phase,others):
    x,y = view.xy(u,d)
    row = _row(kind,x,y,heading,role,variant,phase)
    if not row or not _fits_water(view,row) or not _separate(row,others):
        return None
    p = _probe(view,row)
    if p and p["clear"]:
        return row,p
    return None


def _arrange(view,seed,max_boats,yaw,reply_xy):
    rng = Random(seed)
    chosen,probes = [],[]
    notes = []
    if max_boats==0:
        return chosen,notes
    if reply_xy is not None:
        x,y = reply_xy
        first = _row("launch",x,y,yaw,"reply",0,1.83)
        if not first or not _fits_water(view,first):
            raise ValueError("reply_xy falls beyond the chart or modelled water")
        p = _probe(view,first)
        if not p or not p["clear"] or not p["visible"]:
            raise ValueError("reply_xy does not leave a clear, visible first view")
        chosen.append(first)
        probes.append(p)
    else:
        # Aim for the aft opening around the right fifth. The bow may be off
        # screen. Reject a better composition if the chart does not support it.
        best = None
        for j in range(93):
            d = 31.+j*4.25
            for u in (.926,.942,.91,.965,.887,.859,.989,1.019,.826):
                trial = _try(view,"launch",u,d,yaw,"reply",0,1.83,chosen)
                if trial is None:
                    continue
                row,p = trial
                left,top,right,bottom = p["rect"]
                if (not p["visible"] or bottom<.765 or p["v"]>.941 or left>.88
                        or left<.675 or right-left<.156 or right-left>.636):
                    continue
                # The actual sliding door is aft of midships.
                sx,sy = view.project(_world(row["x"],row["y"],radians(yaw),
                                            (-2.38,-.52,2.03)))
                if not .686<sx<.973 or sy>.95:
                    continue
                penalty = (abs(sx-.852)*2.8+abs(sy-.823)*2.1+
                           abs((right-left)-.414)*.85+max(0.,bottom-.984)*1.6+
                           d*.00022+abs(left-.715)*.35)
                if best is None or penalty<best[0]:
                    best = penalty,row,p
        if best:
            chosen.append(best[1])
            probes.append(best[2])
        else:
            notes.append("No right-edge reply fits this camera and chart. Do not infer a near source.")
    near_d = probes[0]["depth"] if probes else 0.
    if near_d and len(chosen)<max_boats:
        best = None
        for j in range(61):
            d = near_d*1.205+j*5.5
            for u in (.148,.12,.093,.182,.212,.075):
                trial = _try(view,"weekender",u,d,yaw-13.2,"call",1,4.18,chosen)
                if trial is None:
                    continue
                row,p = trial
                if not p["visible"] or p["rect"][3]<.673:
                    continue
                penalty = abs(d/near_d-1.79)+abs(u-.152)*2.4
                if best is None or penalty<best[0]:
                    best = penalty,row,p
        if best:
            chosen.append(best[1])
            probes.append(best[2])
        else:
            notes.append("No distinct farther left launch in the chart patch.")
    # Populate small independent knots with varying space between them.
    # Sample in screen coordinates once, then keep every location in metres.
    far = min(_options["sea_length"]-44.,2400.)
    minimum = max(near_d*1.114,38.,view.mm*.588)
    kinds = ("weekender","weekender","weekender","hardtop","hardtop",
             "flybridge","flybridge","sloop","sloop","daycat","charter")
    anchors = []
    candidates = []
    for i in range(min(3200,max_boats*62)):
        if far<=minimum:
            break
        if anchors and rng.random()<.44:
            u,d = rng.choice(anchors)
            u += rng.uniform(-.19,.19)
            d += rng.uniform(-55.,55.)
        else:
            u = rng.uniform(-.286,1.286)
            d = _mix(minimum,far,rng.random()**2.48)
        if d<minimum or d>far or u<-.32 or u>1.32:
            continue
        kind = rng.choice(kinds)
        if d<near_d*1.335 and kind in ("flybridge","sloop","daycat","charter"):
            continue
        trial = _try(view,kind,u,d,yaw+rng.uniform(-19.,21.),"company",
                     rng.randrange(3),rng.random()*_TAU,chosen)
        if trial is None:
            continue
        row,p = trial
        if p["rect"][1]>.985 or p["rect"][3]<.592:
            continue
        if len(anchors)<10 and rng.random()<.22:
            anchors.append((u,d))
        candidates.append((rng.random()+(.0 if p["visible"] else 1.),i,row,p))
    for _,_,row,p in sorted(candidates):
        if len(chosen)>=max_boats:
            break
        if not _separate(row,chosen):
            continue
        too_close = False
        a,top,b,bottom = p["rect"]
        for other,q in zip(chosen,probes):
            c,_,e,_ = q["rect"]
            overlap = min(b,e)-max(a,c)
            # Some lapping masts are natural, a solid wall of repeated
            # windows behind the reply is not useful in this narrow view.
            if overlap>min(b-a,e-c)*(.24 if other["role"]=="reply" else .76):
                too_close = True
                break
        if not too_close:
            chosen.append(row)
            probes.append(p)
    if sum(p["visible"] for p in probes)<4:
        notes.append("Sparse field. Compare a deeper or wider view before judging boat-light density.")
    return chosen,notes


def _materials():
    _material("milk", (.717, .734, .711), .262, coat=.29)
    _material("bone", (.54, .508, .411), .32, coat=.16)
    _material("mist", (.375, .465, .493), .34, coat=.22)
    _material("blue", (.021, .048, .081), .25, .18, coat=.48)
    _material("ink", (.016, .023, .033), .28, .28, coat=.32)
    _material("wet", (.009, .015, .018), .32, .08)
    _material("rubber", (.013, .015, .017), .59)
    _material("steel", (.58, .607, .62), .191, .89)
    _material("brushed", (.35, .388, .392), .34, .78)
    _material("canvas", (.023, .047, .076), .76)
    _material("rope", (.279, .27, .238), .74)
    _material("linen", (.577, .544, .463), .66)
    _material("pad", (.362, .394, .368), .57)
    _material("teak", (.276, .125, .056), .52)
    _material("seam", (.052, .028, .019), .64)
    _material("coffee", (.11, .042, .016), .35, coat=.24)
    _material("glass", (.009, .023, .036), .145, .41, coat=.29)
    for i, (value, tint) in enumerate((
            (.026, (.563,.694,.733)), (.071, (.97,.499,.209)),
            (.153, (.98,.672,.369)), (.306, (1.,.469,.184)),
            (.51, (.97,.67,.411)), (.38, (.762,.803,.748)),
            (.76, (.98,.463,.172)))):
        _material("bay%d" % i, (.023,.03,.033), .175, .25, value, tint, .16)
    _material("curtain", (.54,.323,.177), .689, 0., .298, (.952,.41,.151))
    _material("pleat", (.35,.18,.079), .689, 0., .142, (.904,.341,.127))
    _material("cove", (.742,.455,.158), .37, .07, 2.7, (1.,.469,.152))
    _material("opal", (.792,.664,.497), .293, .03, 6.81, (1.,.639,.331))
    _material("step", (.87,.734,.48), .22, .01, 3.85, (.941,.476,.218))
    _material("anchor", (.812,.85,.87), .159, .07, 17.7, (.863,.928,.985))
    _material("pearl", (.86,.842,.807), .167, .07, 13.25, (.991,.888,.733))


class _Mesh:
    """One mesh per local design. Discrete trim and seams share material slots."""
    def __init__(self):
        self.v, self.faces, self.mi, self.smooth = [], [], [], []
        self.slots = {}

    def _face(self, ids, name, smooth=False):
        self.faces.append(tuple(ids))
        self.mi.append(self.slots.setdefault(name, len(self.slots)))
        self.smooth.append(smooth)

    def _append(self, row):
        start = len(self.v)
        self.v.extend(tuple(p) for p in row)
        return tuple(range(start, len(self.v)))

    def panel(self, row, name):
        self._face(self._append(row), name)

    def loft(self, rows, name, *, smooth=False, cap=True, stripes=None):
        # Rings run anticlockwise looking back down the increasing axis.
        old = None
        for row in rows:
            ids = self._append(row)
            if old is not None:
                for j in range(len(ids)):
                    k = (j+1) % len(ids)
                    mat = stripes[j] if stripes is not None else name
                    self._face((old[j], old[k], ids[k], ids[j]), mat,
                               smooth and (stripes is None or mat == name))
            elif cap:
                self._face(reversed(ids), name)
            old = ids
        if old is not None and cap:
            self._face(old, name)

    def box(self, centre, size, name, corner=0., fillet=0.):
        x,y,z = centre
        a,b,c = (s*.5 for s in size)
        fillet = min(fillet, c*.9, a*.6, b*.6)
        rings = [(-c,0.), (c,0.)]
        if fillet > 0:
            rings = [(-c,fillet), (-c+fillet,0.), (c-fillet,0.), (c,fillet)]
        self.loft([_plan(x-a+d, x+a-d, b-d, b-d, z+dz,
                         max(.0003,corner-d) if corner else 0., y)
                   for dz,d in rings],name)

    def rod(self, a, b, radius, name, end=None, n=6):
        a,b = V(a),V(b)
        axis = b-a
        if axis.length < .00001:
            return
        axis.normalize()
        rv = axis.cross(_UP if abs(axis.z)<.95 else V((1.,0.,0.))).normalized()
        uv = axis.cross(rv)
        ring = [cos(_TAU*i/n)*rv + sin(_TAU*i/n)*uv for i in range(n)]
        self.loft([[a+r*radius for r in ring], [b+r*(radius if end is None else end)
                  for r in ring]], name, smooth=True)

    def rail(self, nodes, r, name, n=5):
        # Parallel-transport section along the handrail. No exposed pipe joints.
        nodes = [V(p) for p in nodes]
        rings, old = [], None
        for i,p in enumerate(nodes):
            t = (nodes[min(i+1,len(nodes)-1)]-nodes[max(i-1,0)]).normalized()
            if old is None:
                old = t.cross(_UP if abs(t.z)<.92 else V((1.,0.,0.)))
            side = (old-t*old.dot(t)).normalized()
            v = t.cross(side)
            rings.append([p+r*(side*cos(_TAU*j/n)+v*sin(_TAU*j/n)) for j in range(n)])
            old = side
        self.loft(rings,name,smooth=True)

    def turn(self, x, y, profile, name, n=12):
        self.loft([[(x+r*cos(_TAU*j/n),y+r*sin(_TAU*j/n),z)
                    for j in range(n)] for z,r in profile], name, smooth=True)

    def finish(self, name):
        data = bpy.data.meshes.new("Moorings | " + name)
        data.from_pydata(self.v, [], self.faces)
        for mat in self.slots:
            data.materials.append(_palette[mat])
        data.polygons.foreach_set("material_index", self.mi)
        data.polygons.foreach_set("use_smooth", self.smooth)
        data.update()
        return data


def _plan(x0,x1,b0,b1,z,r=0.,cy=0.):
    if not r:
        return [(x0,cy-b0,z),(x1,cy-b1,z),(x1,cy+b1,z),(x0,cy+b0,z)]
    r = min(r, (x1-x0)*.448, b0*.83, b1*.83)
    row = []
    for i,(x,y) in enumerate(((x1-r,cy+b1-r),(x0+r,cy+b0-r),
                              (x0+r,cy-b0+r),(x1-r,cy-b1+r))):
        for j in range(4):
            a = pi*.5*(i+j/3.)
            row.append((x+r*cos(a), y+r*sin(a),z))
    return row


def _lid(m, tail, nose, b0, b1, z, thick, name, r=.23):
    s = min(.034,thick*.215)
    m.loft([_plan(tail+d,nose-d,b0-d,b1-d,z+dz,r-d)
            for dz,d in ((0.,s),(s,0.),(thick*.65,0.),(thick,s))], name)


class _Body:
    """V bottom, rolled bilge, chine, boot top, flare and a recessed cockpit."""
    def __init__(self, kind, cy=0.):
        self.kind = kind
        self.shape = s = _TYPES[kind]
        self.sail = kind in ("sloop","daycat")
        self.twin = kind in ("daycat","charter")
        self.cy = cy
        self.b = .5*s.beam if not self.twin else (.713 if self.sail else .881)
        self.x0 = -s.length*.5 + dict(launch=.88,weekender=.79).get(kind, .35)
        self.x1 = s.length*.5 - (.17 if kind=="launch" else .105)
        self.len = self.x1-self.x0
        self.draft = .71 if kind=="sloop" else s.draft

    def frame(self,t):
        # Longitudinal stations move forward. The maximum beam is just aft
        # of midships. Stem rake follows the depth of each waterline.
        x = self.x0 + t*self.len
        m = .025 if self.twin else (.156 if self.sail else .062)
        shoulder = 1.-m*(1.-_smooth(0.,.41,t))
        start = .57 if self.twin else (.375 if self.sail else .425)
        a = max(0.,(t-start)/(1.-start))
        width = self.b*shoulder*(1.-.988*a**(2.58 if self.twin else 2.08))
        rise = (.12 if self.sail else .263)*_smooth(.275,1.09,t)
        z = self.shape.freeboard*(1.+rise+.028*(1.-_smooth(0.,.19,t)))
        floor = _mix(.61 if not self.sail else .72,z-.038,_smooth(.328,.652,t))
        if self.twin:
            floor = z-.03
        rake = self.len*(.027 if self.twin else (.039 if self.sail else .084))*t**4
        return x,width,z,floor,rake

    def edge(self,t,sign,off=0.,dz=0.):
        x,w,z,_,_ = self.frame(t)
        return V((x,self.cy+sign*(w+off),z+dz))

    def row(self,t):
        x,w,z,f,r = self.frame(t)
        depth = self.draft*(.77+.23*sin(t*pi))*(1.-.64*t**5)
        chine = .88-.13*t*t
        half = [
            (x-r*.87,w*.426,-.714*depth),
            (x-r*.76,w*chine,-.314*depth),
            (x-r*.671,w*(chine+.027),max(-.099,-.205*depth)),
            (x-r*.582,w*(chine+.056),.053),
            (x-r*.536,w*(chine+.066),.115),
            (x-r*.421,w*.972,.261*z),
            (x-r*.147,w*1.006,.788*z),
            (x,w,z-.087),
            (x,w*1.001,z-.045),
            (x,w*.997,z),
            (x,w*.924,z),
            (x,w*.888,f)]
        row = [(x-r,self.cy,-depth)]
        row.extend((a,self.cy+b,c) for a,b,c in half)
        row.extend((a,self.cy-b,c) for a,b,c in reversed(half))
        return row

    def make(self,m,skin,near=False):
        side = ["wet","wet","wet","wet","ink","milk",skin,skin,"steel","milk","milk","bone"]
        stripes = side+["teak" if near else "bone"]+list(reversed(side))
        steps = 42 if near else 17
        m.loft([self.row(i/steps) for i in range(steps+1)],skin,
               stripes=stripes,smooth=True)
        if self.kind=="sloop":
            m.loft([_plan(-.87,.39,.067,.068,-1.95,.044),
                    _plan(-1.07,.81,.12,.122,-.43,.06)],"wet")
        if self.twin:
            return
        for sign in (-1,1):
            if near:
                m.rail([self.edge(i/36.,sign,.008,-.069)
                        for i in range(37)],.021,"steel",7)
                self.portlight(m,.407,.64,.338,.621,sign)
                self.portlight(m,.249,.359,.591,.721,sign)
            elif self.kind != "weekender":
                self.portlight(m,.367,.64,.36,.623,sign)

    def portlight(self,m,start,end,bottom,top,sign):
        # Follow the sloping side rather than place a flat label on the chine.
        def face(t,f,out):
            a,b = (V(self.row(t)[i]) for i in (6,7))
            p = a.lerp(b,(f-.261)/(.788-.261))
            p.y = self.cy + sign*(p.y-self.cy+out)
            return p
        for k,material in enumerate(("steel","rubber","glass")):
            q = (.0,.016,.042)[k]
            a,b = start+.13*q,end-.13*q
            z0,z1 = bottom+q,top-q
            def corner(u,z):
                return face(_mix(a,b,u)+(z-.5)*.073, z,.013+.006*k)
            for i in range(8):
                pts = [corner(i/8.,z0),corner((i+1)/8.,z0),
                       corner((i+1)/8.,z1),corner(i/8.,z1)]
                m.panel(pts if sign<0 else pts[::-1],material)


def _foredeck(m,h,near):
    stations = [.445,.523,.613,.714,.804,.883,.946,.988] if near else [.5,.664,.798,.928,.99]
    for side in (-1,1):
        top,mid = [],[]
        for i,t in enumerate(stations):
            rise = .618 * (.18 if i==0 else (.81 if i==1 else 1.))
            base = h.edge(t,side,-.074)
            head = h.edge(min(1.,t+.013),side,-.034, rise)
            top.append(head)
            mid.append(base.lerp(head,.485))
            m.rod(base,head,.0165 if near else .021,"steel")
            if near:
                m.rod(base-(_UP*.008),base+_UP*.033,.036,"brushed",n=8)
        end = V((h.x1+.08,side*.067,top[-1].z))
        m.rail(top+[end],.018 if near else .022,"steel",7 if near else 5)
        m.rail(mid[1:],.009 if near else .013,"steel")
    m.rod((h.x1+.08,-.067,top[-1].z),(h.x1+.08,.067,top[-1].z),.018,"steel")
    z = h.frame(1.)[2]
    m.box((h.x1-.115,0.,z-.019),(.526,.274,.089),"milk",.073)
    m.rod((h.x1+.121,-.096,z+.022),(h.x1+.121,.096,z+.022),.056,"steel")
    _rode(m,h.x1+.137,0.,z+.076,near)


def _rode(m,x,y,z,near=False):
    # Visible reach of a loaded bow rode. Submerged end continues below the
    # surface. Nothing at the stern and no wash ribbon behind a stationary hull.
    m.rail([(x,y,z),(x+.102,y,z-.094),(x+.271,y,z-.47),
            (x+.543,y,z-1.094),(x+1.034,y,z-2.395),(x+1.52,y,z-4.27)],
           .016 if near else .018,"brushed")


def _white(m,x,y,z,v=0,near=False):
    r = .053 if near else .062
    n = 12 if near else 7
    m.turn(x,y,[(z-.022,r*.62),(z,r*1.025),(z+.015,r*.975)],"brushed",n)
    m.turn(x,y,[(z+.015,r*.965),(z+.103,r*.965),(z+.121,r*.682)],
           "pearl" if v==2 else "anchor",n)
    m.turn(x,y,[(z+.121,r*.813),(z+.14,r*.66)],"milk",n)


def _windows(m,tail,front,w,z0,z1,design,*,rake=.52,panes=4,near=False):
    # Canted windows and pitched screen. All glazing is fixed. A low cabin
    # glow behind dark glass persists through the silence before Ten.
    dx = front-tail
    q = (.086 if near else .074)
    for sign in (-1,1):
        def point(t,h,d=0.):
            return V((_mix(tail+.097*h,front-rake*h,t),
                      sign*(w*(1.-.057*h-.064*t*t)+d),_mix(z0,z1,h)))
        def quad(a,b,l,u,d,mat):
            p = [point(a,l,d),point(b,l,d),point(b,u,d),point(a,u,d)]
            m.panel(p if sign<0 else p[::-1],mat)
        for i in range(panes):
            a,b = i/panes,(i+1)/panes
            quad(a,b,0.,1.,0.,"rubber")
            light = design[i%len(design)]
            mat = "glass" if light is None else "bay%d" % light
            quad(a+.039/dx,b-.039/dx,.048,.952,.011,mat)
            if near and i in (0,1):
                # A narrow interior shade and lower opening track.
                quad(a+.044/dx,b-.044/dx,.813 if i==0 else .892,.947,.017,
                     "bay1" if i==0 else "bay0")
                m.rod(point(a,.221,.016),point(b,.221,.016),.009,"brushed")
            if i and near:
                m.rod(point(a,0.,.012),point(a,1.,.012),.018,"ink")
        for t in (0.,1.):
            m.rod(point(t,0.),point(t,1.),q,"milk",end=q*1.38,n=8)
        for h in (0.,1.):
            m.rail([point(i/panes,h) for i in range(panes+1)],.038,"ink")
    y = w*.936
    def screen(t,h):
        return V((front-rake*h+.147*(1.-t*t),t*(y-w*.057*h),_mix(z0,z1,h)))
    for i in range(-2,2):
        a,b = i*.5,(i+1)*.5
        m.panel([screen(a,0.),screen(b,0.),screen(b,1.),screen(a,1.)],
                "bay0" if i in (-1,0) else "glass")
        if i != -2:
            m.rod(screen(a,0.),screen(a,1.),.029,"ink")
    if near:
        for t in (-.68,-.1,.46):
            shift = V((.017,0.,.016))
            p,q = screen(t,.046)+shift,screen(t+.217,.562)+shift
            m.rod(p,q,.012,"rubber")
            m.rod(q,screen(t+.3,.832)+shift,.016,"rubber")


def _domes(m,x,z,high,v,near=False):
    # Pole light sits clear of the scanner housing and satcom dome.
    m.rod((x,0.,z),(x-.134,0.,z+.488),.094,"brushed",.062)
    m.box((x-.096,0.,z+.428),(.866,.584,.066),"milk",.058)
    m.turn(x+.068,.047,[(z+.433,.221),(z+.474,.278),(z+.641,.289),
                        (z+.695,.261)],"milk")
    m.turn(x+.068,.047,[(z+.559,.292),(z+.58,.292)],"brushed")
    if near:
        m.turn(x-.344,-.29,[(z+.448,.213),(z+.49,.251),(z+.716,.252),
                            (z+.82,.227),(z+.899,.162),(z+.948,.08),(z+.957,.01)],
               "milk",20)
        for sign in (-1,1):
            a = V((x-.582,.884*sign,z))
            b = a+V((-.889,.088*sign,2.45 if sign<0 else 2.276))
            m.rod(a,a.lerp(b,.059),.036,"steel",end=.018)
            m.rod(a.lerp(b,.05),b,.013,"bone",end=.004)
            m.box((x+.873,.58*sign,z+.054),(.25,.101,.097),"brushed",.024)
    m.rod((x-.432,0.,z+.448),(x-.56,0.,high-.14),.022,"steel",.017)
    _white(m,x-.56,0.,high-.14,v,near)


def _launch():
    # Aft starboard quarter, warm sliding door, low canopy. The angle lets
    # the unseen company be behind the screen or just past the frame edge.
    m = _Mesh()
    h = _Body("launch")
    h.make(m,"blue",True)
    _foredeck(m,h,True)
    _lid(m,h.x0-.88,h.x0+.158,1.874,2.019,.347,.176,"milk",.174)
    m.box((h.x0-.397,0.,.536),(.794,3.632,.036),"teak",.135,.007)
    for i in range(-10,11):
        m.box((h.x0-.397,i*.163,.555),(.729,.006,.003),"seam")
    for side in (-1,1):
        m.rail([(h.x0-.66,1.27*side,.514),(h.x0-.66,1.27*side,1.132),
                (h.x0-.641,1.32*side,1.193),(h.x0-.641,1.611*side,1.193),
                (h.x0-.654,1.663*side,1.149),(h.x0-.654,1.663*side,.503)],
               .022,"steel",8)
        m.box((h.x0-.025,1.662*side,1.042),(.27,.574,.943),"milk",.064,.028)
        m.box((h.x0-.171,1.662*side,1.124),(.031,.424,.41),"ink",.014)
        m.box((h.x0-.19,1.662*side,1.42),(.041,.29,.028),"step",.007)
    m.box((h.x0+.014,.379,1.013),(.364,2.287,.893),"milk",.104,.029)
    m.box((h.x0-.169,.379,1.044),(.044,2.062,.518),"blue",.019,.009)
    m.box((h.x0+.082,.357,1.47),(.424,2.34,.132),"pad",.113,.046)
    m.box((h.x0+.423,.392,.812),(.596,2.144,.36),"milk",.062,.029)
    for i in range(3):
        m.box((h.x0+.462,-.316+.702*i,1.052),(.567,.69,.134),
              "linen",.081,.056)
    # Sliding door sill, companionway, counter and physical curtain folds.
    for i in range(-13,14):
        m.box((-4.531,i*.128,.614),(3.424,.005,.004),"seam")
    for side in (-1,1):
        m.box((-4.711,1.835*side,.917),(2.079,.29,.624),"milk",.074,.019)
        m.box((-4.711,1.814*side,1.264),(2.101,.342,.102),"pad",.071,.035)
        m.box((-4.696,1.671*side,.833),(1.522,.024,.029),"step")
    m.box((-1.796,0.,.697),(1.878,3.244,.194),"teak",.042)
    m.box((-2.719,0.,.756),(.067,3.304,.095),"brushed")
    for side in (-1,1):
        m.box((.534,1.513*side,1.316),(5.625,.297,1.304),"milk",.102,.048)
        m.box((.183,1.659*side,1.806),(4.552,.029,.131),"ink",.011)
        for j in range(9):
            m.box((-1.937+j*.062,1.672*side,1.739),(.025,.039,.152),"brushed",.007)
    # Raked forebody beneath the windscreen.
    m.loft([_plan(.48,3.741,1.644,1.223,1.114,.204),
            _plan(.51,3.848,1.668,1.453,1.906,.166),
            _plan(.521,3.792,1.664,1.508,1.976,.136)],"milk")
    _windows(m,-2.273,3.575,1.662,1.967,3.061,[2,1,0,None],
             rake=.921,panes=4,near=True)
    # Dark wing screen aft of the starboard window.
    for side in (-1,1):
        p = [(-3.346,side*1.739,3.043),(-2.27,side*1.65,1.403),
             (-2.222,side*1.634,3.034)]
        m.panel(p if side<0 else p[::-1],"glass")
        m.rail([(-3.562,side*1.75,3.104),(-3.198,side*1.734,2.96),
                (-2.716,side*1.701,2.311),(-2.223,side*1.667,1.34)],
               .068,"milk",8)
        m.rod((-2.661,side*1.733,2.199),(-2.341,side*1.709,1.68),.021,"steel")
    m.box((-2.254,-1.272,1.881),(.124,.721,2.301),"milk",.045)
    m.box((-2.323,-1.27,1.607),(.088,.724,1.644),"coffee",.032)
    m.box((-2.438,-1.254,1.597),(.455,.813,.074),"teak",.039,.016)
    m.box((-2.296,1.341,1.866),(.121,.571,2.303),"bone",.029)
    m.box((-1.454,.072,1.938),(.093,2.523,2.268),"coffee")
    for i in range(20):
        y0 = -1.141+i*.119
        for j in range(2):
            x0,x1 = -1.581-.068*j,-1.649+.068*j
            a,b = y0+j*.0595,y0+(j+1)*.0595
            m.panel([(x0,a,3.015),(x1,b,3.015),(x1-.073,b,.911),(x0-.073,a,.911)],
                    "curtain" if j==0 else "pleat")
    # A partly closed glazed door, dark edge seal and latch, no figures.
    for y in (-.904,.123,1.053):
        m.box((-2.281,y,1.894),(.083,.059,2.242),"steel",.012)
    m.box((-2.261,.589,1.884),(.029,.891,2.184),"bay1")
    m.rail([(-2.304,.233,1.544),(-2.37,.233,1.574),
            (-2.37,.233,1.952),(-2.304,.233,1.983)],.014,"steel",8)
    # Hardtop in three lips. Recessed downlights and two narrow teak returns.
    _lid(m,-4.379,2.979,1.851,1.607,3.047,.149,"milk",.303)
    _lid(m,-4.311,2.91,1.788,1.557,3.023,.028,"bone",.278)
    _lid(m,-3.676,2.696,1.573,1.443,3.175,.136,"milk",.469)
    _lid(m,-2.13,1.623,1.117,1.061,3.304,.044,"ink",.239)
    _lid(m,-2.058,1.562,1.044,.994,3.348,.014,"glass",.192)
    for y in (-1.143,.853):
        m.box((-3.179,y,3.012),(1.778,.086,.038),"teak",.029)
        m.turn(-3.481,y,[(2.993,.077),(3.028,.088)],"brushed")
        m.turn(-3.481,y,[(2.983,.061),(2.994,.062)],"opal")
    m.box((-2.451,-.218,2.952),(.057,1.339,.039),"cove")
    _domes(m,-.658,3.358,4.91,0,True)
    # Forward hatch follows the upward sheer. Hardware remains full size.
    m.loft([_plan(4.176,5.004,.468,.438,1.688,.098),
            _plan(4.176,5.004,.468,.438,1.854,.098)],"milk")
    m.box((4.588,0.,1.86),(.753,.779,.042),"glass",.104,.012)
    m.turn(6.219,0.,[(1.813,.111),(1.885,.164),(1.95,.109),(1.973,.147)],"steel")
    for side in (-1,1):
        for t in (.072,.446,.749,.899):
            p = h.edge(t,side,-.09,.012)
            m.rod(p+V((-.107,0.,.052)),p+V((.107,0.,.052)),.021,"steel",n=8)
            for dx in (-.052,.052):
                m.rod(p+V((dx,0.,-.023)),p+V((dx,0.,.059)),.018,"steel")
        # Two fender ties visible along the answering side. Low cylindrical
        # bumpers stay outside the topsides and end a little above the water.
        for t,dz in ((.126,.038),(.436,-.066)):
            p = h.edge(t,side,.17)
            x,y = p.x,p.y
            m.turn(x,y,[(.366+dz,.045),(.409+dz,.103),(.471+dz,.132),
                        (.941+dz,.132),(1.024+dz,.095),(1.061+dz,.044)],
                   "mist" if t<.2 else "bone",14)
            m.turn(x,y,[(.395+dz,.095),(.443+dz,.127)],"blue",14)
            m.turn(x,y,[(1.016+dz,.109),(1.084+dz,.047)],"blue",14)
            m.rail([h.edge(t-.007,side,-.176,.017),h.edge(t,side,.016,.021),
                    (x,y,1.049+dz)],.012,"rope")
    return m


def _motor(kind,v):
    m = _Mesh()
    h = _Body(kind)
    s = h.shape
    skin = (("milk","mist","blue"),("blue","milk","ink"),
            ("milk","bone","mist"))[("weekender","hardtop","flybridge").index(kind)][v]
    h.make(m,skin)
    _foredeck(m,h,False)
    small = kind=="weekender"
    tower = kind=="flybridge"
    tail,nose = -.178*s.length,.206*s.length
    a,b = .395*s.beam,.325*s.beam
    sill = 1.589 if small else 1.779
    roof = 2.739 if small else 2.981
    m.loft([_plan(tail,nose+.29,a,b,.609,.132),
            _plan(tail,nose+.24,a,b,sill,.124)],"milk")
    windows = ((2,1,None),(3,2,0),(1,None,None))[v]
    _windows(m,tail,nose,a,sill,roof,windows,rake=.351 if small else .713,panes=3)
    m.box((tail-.021,0.,(roof+sill)*.5),(.058,a*1.73,roof-sill),"bay%d" % (2,4,1)[v])
    m.rod((tail-.053,.27,sill),(tail-.053,.27,roof),.033,"ink")
    over = tail-(.478 if small else 1.014)
    _lid(m,over,nose-.074,a+.118,b+.111,roof-.011,.174,"milk")
    for sign in (-1,1):
        m.rod((over+.111,sign*(a-.08),roof-.039),(over+.111,sign*(a-.08),roof),
              .068,"opal",n=7)
        m.box((h.x0+.173,sign*s.beam*.245,1.044),(.39,s.beam*.364,.891),"milk",.083)
        m.box((h.x0+.178,sign*s.beam*.245,1.518),(.435,s.beam*.361,.108),"pad",.069)
    if small:
        for sign in (-1,1):
            m.box((h.x0-.334,sign*.437, .663),(.723,.592,.842),
                  "ink" if v else "milk",.206,.081)
            m.box((h.x0-.39,sign*.437,.267),(.412,.363,.49),"rubber",.077)
            m.rod((h.x0-.39,sign*.437,.26),(h.x0-.39,sign*.437,-.544),.096,"ink")
        m.rod((tail+.111,0.,roof+.126),(tail-.036,0.,s.air-.14),.029,"steel")
        _white(m,tail-.036,0.,s.air-.14,v)
    elif tower:
        m.box((.12,0.,3.327),(2.811,2.567,.469),"milk",.229,.058)
        m.box((.809,0.,3.818),(1.201,2.213,.606),"glass",.164,.061)
        for sign in (-1,1):
            for x in (-1.316,.81):
                m.rod((x,1.164*sign,3.376),(x-.114,.989*sign,5.012),.035,"steel")
            m.rod((-.663,1.349*sign,3.337),(-2.631,1.778*sign,6.301),
                  .022,"steel",end=.01)
            m.rail([(-3.216,sign*1.799,1.256),(-1.337,sign*1.341,3.26),
                    (-1.337,sign*1.341,3.834)],.029,"steel")
        _lid(m,-1.791,1.207,1.333,1.237,4.986,.109,"canvas" if v else "milk")
        _domes(m,-.118,5.086,s.air,v)
    else:
        _domes(m,.091,roof+.158,s.air,v)
        _lid(m,h.x0-.349,h.x0+.097,1.593,1.722,.344,.159,"milk")
    return m


def _twins(m,kind,v):
    s = _TYPES[kind]
    y = s.beam*.5-(.713 if kind=="daycat" else .881)
    for cy in (-y,y):
        h = _Body(kind,cy)
        h.make(m,("milk","mist","bone")[v])
    aft = h.x0+.396
    fore = h.x1-(2.83 if kind=="daycat" else 1.545)
    _lid(m,aft,fore,y+.457,y+.326,.767,s.freeboard-.721,"milk",.137)
    z = s.freeboard+.05
    m.rod((h.x1-.58,-y,z),(h.x1-.58,y,z),.081,"brushed")
    if kind=="daycat":
        # Trampoline recessed between hulls, never a filled waterline.
        for i in range(15):
            j = _mix(-y+.19,y-.19,i/14.)
            m.rod((fore,j,z),(h.x1-.58,j,z),.013,"rope",n=4)
        for i in range(6):
            j = _mix(fore+.18,h.x1-.704,i/5.)
            m.rod((j,-y,z),(j,y,z),.013,"rope",n=4)
    for sign in (-1,1):
        m.rod((h.x1-.58,sign*y,z),(h.x1+.5,0.,.458),.02,"rope")
        t = sign*(y+.418)
        for i in range(8):
            x = _mix(aft+.11,fore-.056,i/7.)
            m.rod((x,t,z-.071),(x,t,z+.811),.023,"steel")
        for rise in (.387,.811):
            m.rod((aft+.11,t,z+rise),(fore-.056,t,z+rise),.019,"steel")
    _rode(m,h.x1+.5,0.,.458)
    return s


def _sailing(kind,v):
    m = _Mesh()
    twin = kind=="daycat"
    if twin:
        s = _twins(m,kind,v)
    else:
        h = _Body(kind)
        s = h.shape
        h.make(m,("milk","blue","milk")[v])
        _foredeck(m,h,False)
        for sign in (-1,1):
            m.rail([h.edge(i/12.,sign,-.06,.61) for i in range(8)],.013,"steel")
            for i in range(7):
                m.rod(h.edge(i/12.,sign,-.06),h.edge(i/12.,sign,-.06,.61),.018,"steel")
    length = s.length
    x = .086*length
    b = s.beam*.346
    roof = 3.183 if twin else 1.911
    sill = 1.662 if twin else 1.431
    aft = -.274*length
    nose = .199*length
    m.loft([_plan(aft,nose+.123,b,b*.822,s.freeboard-.166,.16),
            _plan(aft,nose,b,b*.804,sill,.134)],"milk")
    _windows(m,aft,nose,b,sill,roof,(2,1,0,1) if v!=2 else (4,2,1,0),rake=.733)
    m.box((aft-.056,0.,(roof+sill)*.5),(.113,1.75*b,roof-sill),"bay%d" % (1,4,2)[v])
    _lid(m,aft-.671,nose-.152,b+.134,b*.94,roof-.016,.133,"milk")
    if not twin:
        _lid(m,aft-1.978,aft+.17,b,b*.939,2.844,.09,"canvas" if v else "bone")
        for sign in (-1,1):
            m.rod((aft-1.696,b*sign,1.),(aft-1.596,b*sign,2.861),.027,"steel")
            m.rod((aft-.08,b*sign,1.),(aft-.234,b*sign,2.861),.027,"steel")
            m.rod((aft-1.272,sign*.893,2.757),(aft-1.272,sign*.893,2.844),.063,"opal")
    high = s.air-.14
    tip = (x-.201,0.,high)
    m.rod((x,0.,s.freeboard),tip,.096,"milk",end=.052,n=8)
    _white(m,*tip,v)
    boom = 3.824 if twin else 3.304
    m.rod((x,0.,boom),(-.393*length,0.,boom+.107),.11,"brushed")
    m.rod((x-.129,0.,boom+.411),(-.391*length,0.,boom+.287),.305,
          "bone" if v==2 else "canvas",end=.159,n=7)
    m.rod(tip,(.462*length,0.,s.freeboard+.092),.033,"bone")
    m.rod(tip,(-.439*length,0.,s.freeboard+.028),.009,"steel",n=4)
    for f in (.438,.708):
        z = _mix(s.freeboard,high,f)
        w = 1.861-f
        m.rod((x-.201*f,-w,z),(x-.201*f,w,z),.034,"milk")
    for sign in (-1,1):
        m.rail([(x-.736,sign*s.beam*.421,s.freeboard),
                (x-.086,sign*1.423,_mix(s.freeboard,high,.438)),
                (x-.146,sign*1.153,_mix(s.freeboard,high,.708)),tip],.012,"steel",4)
    return m


def _charter(v):
    m = _Mesh()
    s = _twins(m,"charter",v)
    b = 2.922
    m.box((-.796,0.,1.916),(12.673,b*2,.78),"milk",.24,.044)
    _windows(m,-7.079,5.465,b,2.287,3.773,
             ((3,4,1,2,2,0,5,1,2),(2,1,2,0,1,2,3,1,2),(5,2,0,2,1,5,2,1,0))[v],
             rake=.57,panes=9)
    for i in range(5):
        m.box((-7.099,(i-2)*1.101,3.041),(.074,1.049,1.423),
              ("bay1","bay3","bay2","bay1","bay4")[i])
    _lid(m,-7.726,5.531,3.221,2.999,3.759,.258,"milk")
    m.box((2.274,0.,4.496),(4.019,4.046,.969),"milk",.218,.092)
    _windows(m,.309,4.245,2.01,4.899,5.98,(1,2,0),panes=3)
    m.box((.296,0.,5.443),(.077,3.847,.998),"glass")
    _lid(m,-.386,4.4,2.24,2.134,5.971,.169,"milk")
    _domes(m,1.796,6.128,s.air,v)
    _lid(m,-6.85,.164,2.552,2.477,6.037,.093,"canvas" if v else "bone")
    for sign in (-1,1):
        y = sign*2.43
        for x in (-6.565,-3.39,-.11):
            m.rod((x,y,3.973),(x,y,6.059),.037,"steel")
        for i in range(8):
            x = -7.273+i*1.639
            m.rod((x,sign*2.859,3.953),(x,sign*2.859,4.982),.024,"steel")
            if i<4:
                m.rod((x+.71,sign*2.039,5.956),(x+.71,sign*2.039,6.041),.079,"opal")
            m.rod((x+.113,sign*2.985,3.71),(x+.113,sign*2.985,3.773),.067,"step")
        for z in (4.403,4.982):
            m.rod((-7.273,sign*2.859,z),(4.2,sign*2.859,z),.027,"steel")
    return m


def _geometry(kind,v):
    key = (kind,v)
    if key not in _book:
        if kind=="launch":
            m = _launch()
        elif kind in ("weekender","flybridge","hardtop"):
            m = _motor(kind,v)
        elif kind in ("daycat","sloop"):
            m = _sailing(kind,v)
        else:
            m = _charter(v)
        _book[key] = m.finish("%s %d" % (kind,v))
    return _book[key]


def _practical(parent,name,p,aim,watts,width,colour):
    data = bpy.data.lights.new("Moorings | "+name,"AREA")
    data.shape = "DISK"
    data.size = width
    data.color = colour
    data.energy = watts*_options["light_scale"]
    data.spread = radians(111.)
    lamp = bpy.data.objects.new(data.name,data)
    _collection.objects.link(lamp)
    lamp.parent = parent
    lamp.location = p
    lamp.rotation_mode = "QUATERNION"
    lamp.rotation_quaternion = (V(aim)-V(p)).to_track_quat("-Z","Y")


def _instance(row,i):
    data = _geometry(row["kind"],row["variant"])
    obj = bpy.data.objects.new("Moorings | %02d %s %s" % (i,row["role"],row["kind"]),data)
    _collection.objects.link(obj)
    obj.rotation_mode = "XYZ"
    obj["anchorage"] = row["zone"]
    obj["role"] = row["role"]
    obj["loa_m"] = _TYPES[row["kind"]].length
    if row["role"]=="reply" and _options["practicals"]:
        _practical(obj,"Canopy",(-3.481,-1.143,2.962),(-4.32,-1.46,1.102),
                   6.47,.166,(1.,.551,.261))
        _practical(obj,"Sill",(-2.441,-.249,2.903),(-2.706,-.263,.829),
                   4.84,.336,(1.,.418,.181))
        _practical(obj,"Port return",(-3.481,.853,2.961),(-3.295,1.516,1.037),
                   3.75,.154,(1.,.668,.377))
    _fleet.append((obj,row))


# Long, low wind waves as a fallback when the shot has no height sampler.
# Angular wavenumber, world travel azimuth from +X, height, phase. This is
# an independently phased response estimate in metres, not the FFT surface.
_SWELL = (
    (.239, -2.743, .0173, .441), (.358, -1.711, .0151, 4.638),
    (.447, -2.445, .0132, 2.814), (.621, -2.168, .0095, 5.212),
    (.763,  2.472, .0063, 1.937), (.822, -.283, .0041, 3.18),
)
_MODES = [(k*cos(a),k*sin(a),amp,phi,sqrt(9.81*k*tanh(k*8.7)))
          for k,a,amp,phi in _SWELL]


def _estimate_sea(x,y,t):
    return sum(amp*cos(kx*x+ky*y+phase-omega*t)
               for kx,ky,amp,phase,omega in _MODES)


def surface_sampler(grid_at,eye,aim,*,width=465.,length=None):
    """Optional bridge to an explicitly supplied moving ambient3-style grid.

    grid_at(seconds) must return a (ny,nx,3) array for that subframe. The
    caller owns time conversion and caching across the water and boats.
    The current grid is retained for all hull probes at a given instant.
    """
    view = _View(eye,aim,36.)
    extent = float(length if length is not None else max(740.,hypot(*eye[:2])+215.))
    prior,grid = None,None
    def sample(x,y,t):
        nonlocal prior,grid
        if t!=prior:
            grid = grid_at(t)
            prior = t
        ny,nx,_ = grid.shape
        d,s = view.ground(x,y)
        fx,fy = (.5+s/width)*nx,(d+14.)*ny/extent
        if not 0.<=fx<nx-1 or not 0.<=fy<ny-1:
            raise ValueError("Hull contact falls beyond water samples")
        i,j = int(fx),int(fy)
        a = _mix(float(grid[j,i,2]),float(grid[j,i+1,2]),fx-i)
        b = _mix(float(grid[j+1,i,2]),float(grid[j+1,i+1,2]),fx-i)
        return _mix(a,b,fy-j)
    return sample


def pose(seconds):
    """Set all vessel transforms from elapsed shot seconds, including subframes."""
    if _options is None:
        raise RuntimeError("Call build once after scene setup")
    t = float(seconds)
    if not isfinite(t):
        raise ValueError("Expected a finite elapsed time")
    sample = _options["height_at"] or _estimate_sea
    gain = _options["motion"]
    heave,rock,swing = (_options[k]*gain for k in ("heave","rock","swing"))
    for obj,r in _fleet:
        kind = r["kind"]
        l,b = _TYPES[kind][:2]
        h,p = radians(r["heading"]),r["phase"]
        # Gentle yaw about the loaded bow. No animated track or engine wake.
        yaw = h+swing*(.0101*sin(.247*t+p)+.0049*sin(.409*t+2.21*p))
        surge = swing*(.028*sin(.58*t+p)+.013*sin(.817*t+2.63*p))
        c,s = cos(yaw),sin(yaw)
        x = r["x"]+.481*l*(cos(h)-c)+surge*c
        y = r["y"]+.481*l*(sin(h)-s)+surge*s
        pitch = roll = z = 0.
        if heave or rock:
            # Nine wetted-area probes. The weighted centre gives less leverage
            # to the narrowing ends. A wide cat rests mostly in two rows.
            a,q = .309*l,.338*b
            twin = kind in ("daycat","charter")
            cw = .17 if twin else 1.46
            end_w = .672 if twin else .549
            def height(dx,dy):
                v = float(sample(x+c*dx-s*dy,y+s*dx+c*dy,t))
                if not isfinite(v):
                    raise ValueError("Nonfinite water level at "+obj.name)
                return v
            mid,left,right = height(0.,0.),height(0.,q),height(0.,-q)
            fore,fl,fr = height(a,0.),height(a,q),height(a,-q)
            aft,al,ar = height(-a,0.),height(-a,q),height(-a,-q)
            bow = (fl+fr+cw*fore)/(2.+cw)
            stern = (al+ar+cw*aft)/(2.+cw)
            centre = (left+right+cw*mid)/(2.+cw)
            port = (left+end_w*(fl+al))/(1.+2.*end_w)
            starboard = (right+end_w*(fr+ar))/(1.+2.*end_w)
            # Heavier hulls reject more short chop. Port rising is positive
            # local X rotation. Bow rising is negative local Y rotation.
            response = min(1.06,(12.34/l)**.498)
            z = heave*response*(centre+end_w*(bow+stern))/(1.+2.*end_w)
            pitch = -rock*response*.715*atan2(bow-stern,2.*a)
            roll = rock*response*(.57 if twin else .852)*atan2(port-starboard,2.*q)
            roll += rock*(.0012 if twin else .0027)*sin((1.317+.013*l)*t+p)
        obj.location = (x,y,z)
        obj.rotation_euler = (roll,pitch,yaw)


def roots():
    """Dynamic rigid bodies for studio.moving. Practical lights are children."""
    return tuple(obj for obj,_ in _fleet)


def bind(studio,*,start_frame=-96.,fps=24.):
    """Optional studio clock adapter. Do not also register the same hulls manually."""
    if _options is None or _options.get("bound"):
        raise RuntimeError("Build the fleet first and bind it only once")
    if fps<=0:
        raise ValueError("Positive frame rate required")
    _options["bound"] = True
    studio.moving(*roots())
    def place(frame):
        pose((float(frame)-start_frame)/fps)
    studio.tick(place)
    return place


def sightlines(eye,aim,lens):
    """Cheap chart and unrolled frame projections for the current rigid poses."""
    view = _View(eye,aim,lens)
    results = []
    for obj,r in _fleet:
        current = dict(r,x=obj.location.x,y=obj.location.y,heading=degrees(obj.rotation_euler.z))
        p = _probe(view,current)
        results.append(dict(role=r["role"],kind=r["kind"],projection=p,
                            position=list(obj.location),euler=list(obj.rotation_euler)))
    return results


def _replay(layout,view):
    saved = []
    for r in layout:
        if r["variant"] not in (0,1,2) or r["role"] not in ("reply","call","company"):
            raise ValueError("Unexpected variant or role")
        if (r["role"]=="reply") != (r["kind"]=="launch"):
            raise ValueError("Only the answering boat uses the launch design")
        row = _row(r["kind"],r["x"],r["y"],r["heading"],r["role"],r["variant"],r["phase"])
        if row is None or not _separate(row,saved) or not _fits_water(view,row):
            raise ValueError("Locked placement falls outside the study or overlaps")
        saved.append(row)
    if sum(q["role"]=="reply" for q in saved)>1:
        raise ValueError("Use a single answering launch")
    return saved


def build(eye,aim,lens,*,seed=981207,max_boats=52,heading=149.,reply_xy=None,
          layout=None,light_scale=1.,practicals=True,motion=1.,heave=1.,rock=1.,
          swing=1.,height_at=None,sea_width=465.,sea_length=None,studio=None,
          start_frame=-96.,fps=24.,require_reply=False):
    """Build exactly once in a fresh studio scene. Return a serialisable report.

    The input is the shared initial geographic view, even for separated chunks.
    Optional layout is the previous report's list of world coordinates. Holding
    it fixed keeps camera, grading and sound comparisons on the same boats.
    """
    global _collection,_report,_options
    _worker()
    view = _View(eye,aim,lens)
    if bpy.data.collections.get("Warrane | Spectators") is not None:
        raise RuntimeError("One build per fresh scene. Use pose(seconds) thereafter.")
    if sea_length is None:
        sea_length = max(740.,hypot(*eye[:2])+215.)
    if any(not isfinite(n) or n<0 for n in (light_scale,motion,heave,rock,swing,
                                             sea_width,sea_length,max_boats)):
        raise ValueError("Finite non-negative gain, water extents and count required")
    if not isfinite(heading) or sea_width<=0 or sea_length<=0 or fps<=0:
        raise ValueError("Check heading, water extents and cadence")
    if height_at is not None and not callable(height_at):
        raise TypeError("height_at receives x, y and elapsed seconds")
    if layout is not None and reply_xy is not None:
        raise ValueError("Use either a saved layout or a new reply location")
    _fleet.clear()
    _palette.clear()
    _book.clear()
    _options = dict(light_scale=float(light_scale),practicals=bool(practicals),
                    motion=float(motion),heave=float(heave),rock=float(rock),
                    swing=float(swing),height_at=height_at,sea_width=float(sea_width),
                    sea_length=float(sea_length),bound=False)
    if layout is not None:
        rows,notes = _replay(layout,view),[]
    else:
        rows,notes = _arrange(view,seed,int(max_boats),float(heading),reply_xy)
    if require_reply and not any(r["role"]=="reply" for r in rows):
        raise ValueError("No chart-compatible reply. Compare a different initial geography.")
    _collection = bpy.data.collections.new("Warrane | Spectators")
    bpy.context.scene.collection.children.link(_collection)
    if rows:
        _materials()
    for i,r in enumerate(rows):
        _instance(r,i)
    pose(0.)
    if studio is not None:
        bind(studio,start_frame=start_frame,fps=fps)
    projected = sightlines(eye,aim,lens)
    if any(p["projection"] and not p["projection"]["clear"] for p in projected):
        notes.append("Check the central House and reflection corridor in this view.")
    _report = dict(layout=rows,notes=notes,initial=projected,seed=seed,boats=len(rows),
                   visible=sum(bool(p["projection"] and p["projection"]["visible"])
                               for p in projected),
                   view=dict(eye=list(eye),aim=list(aim),lens=float(lens)),
                   motion_source="supplied water" if height_at else "independent long waves",
                   settings={k:v for k,v in _options.items() if k!="height_at"},
                   timing=dict(start_frame=start_frame,fps=fps),
                   designs={k:dict(v._asdict()) for k,v in _TYPES.items()},
                   meshes=len(_book),faces=sum(len(d.polygons) for d in _book.values()),
                   instanced_faces=sum(len(obj.data.polygons) for obj,_ in _fleet),
                   lights=sum(o.type=="LIGHT" for o in _collection.objects))
    print("FLOTILLA",_report["boats"],_report["visible"],_report["faces"],
          _report["motion_source"],notes,flush=True)
    return _report
