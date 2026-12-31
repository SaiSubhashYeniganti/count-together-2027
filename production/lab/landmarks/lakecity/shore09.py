"""Folded metal at the heads of the older lakefront screens, 99c k168–191.

shore08 retains the district07b Voyager guard. See Shore09.md. All dimensions
are in metres in the district frame. No dependency on camera or shot time.
"""
from lakecity import shore08 as prev

evening, base, src = prev.evening, prev.base, prev.src
SP, CREDIT, CAM = prev.SP, prev.CREDIT, prev.CAM
read_map, centre, cycle, dot, ring = (
    prev.read_map, prev.centre, prev.cycle, prev.dot, prev.ring)
unit, lerp, xyz = prev.unit, prev.lerp, prev.xyz
SCREENS = (0, 7)


class Arcade(prev.Arcade):
    """Count the actual upper wall sections in southerly_front."""
    def __init__(self, d, title):
        super().__init__(d, title)
        self.upper = -1

    def bar(self, a, b, z, h, width, key):
        if (z, h, width, key) == (15.82, 27.11, 1.18, "deep gold"):
            self.upper += 1
        elif self.upper >= 0 and self.upper not in SCREENS and z > 25.6:
            # Preserve the narrow inner rim of each tall case. The projecting
            # drip above it and the deep plaster lining are separate surfaces.
            key = {"gold reveal": "washed brass", "lit recess": "arcade amber",
                   "gilded frame": "arcade champagne"}.get(key, key)
        super().bar(a, b, z, h, width, key)

    def line(self, a, b, z, h, key):
        if self.upper in SCREENS and z >= 24.:
            # At the head the cheek receives light from a fixture in the
            # trough. The blunt front nose stays in shadow.
            key = {"rib uplight": "fold lining", "lit recess": "fold lining",
                   "gilded frame": "washed brass"}.get(key, key)
        super().line(a, b, z, h, key)

    def post(self, p, z, h, r, key, *args, **kwargs):
        if self.upper in SCREENS and z > 25. and key == "shop filament":
            key = "arcade champagne"
        super().post(p, z, h, r, key, *args, **kwargs)


class Cases(prev.Cases):
    def face(self, key, *v):
        # These are the small upper emitters in reaches.older_wing. Keep
        # their directional spots, dim the frosted glass behind the baffle.
        if key == "rib 5" and min(p[2] for p in v) > 25.6:
            return src.Batch.face(self, "arcade champagne", *v)
        return super().face(key, *v)


class District(prev.District):
    def batch(self, title):
        if title.startswith("Dubai Mall · lake"):
            self.front = Arcade(self, title)
            return self.front
        if title.startswith("Older wing ·"):
            return Cases(self, title)
        return super().batch(title)


def lining(d):
    m = d.mat["lit recess"].copy()
    m.name = "Dubai · enclosed brushed bronze"
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = (.459, .277, .112, 1.)
    bs.inputs["Metallic"].default_value = .39
    bs.inputs["Roughness"].default_value = .46
    bs.inputs["Emission Strength"].default_value = 0.
    d.mat["fold lining"] = m


def head(b, a, q):
    """Recess between a pair of piers. Each flute has its own folded back."""
    u = unit(q-a)
    n = -1j*u
    pitch = abs(q-a)/12
    # The existing slab reaches 1.3585. Turn the flashing down over the
    # fittings and back at both ends, with a hem on the underside.
    p, r = a+n*1.407, q+n*1.407
    b.bar(p, r, 25.387, 26.358, .106, "bronze frame")
    b.bar(p-n*.102, r-n*.102, 25.351, 25.404, .303, "washed brass")
    b.bar(a+n*.297, q+n*.297, 26.099, 26.237, 1.15, "black steel")
    for t, side in ((a, 1.), (q, -1.)):
        x = t+side*u*.086
        b.bar(x-n*.271, x+n*1.365, 23.92, 26.343, .166, "retail louvre")
        b.bar(x+n*1.372, x+n*1.452, 23.925, 25.379, .167, "washed brass")
    for k in range(12):
        root = a+u*(pitch*k)
        m = root+u*(.55*pitch)
        # The leading edge projects progressively under the hood. Chamfered
        # sides return the light to bronze, with a dark, narrow outer nose.
        def section(depth, w):
            return [m-u*.146+n*.968, m-u*.146+n*(depth-.061),
                    m-u*w+n*depth, m+u*w+n*depth,
                    m+u*.146+n*(depth-.061), m+u*.146+n*.968]
        foot, cap = section(1.111, .087), section(1.329, .093)
        b.join(foot, 21.64, cap, 25.37, "washed brass")
        b.lid(foot[::-1], 21.64, "black steel")
        b.lid(cap, 25.37, "black steel")
        # Splayed sides open a shallow V into the dark back. The facets
        # recede into the shadow below the beam, leaving the low ends alone.
        c = root+u*(pitch*.05)
        left = root-u*(pitch*.45)+u*.147 if k else a+u*.171
        right = m-u*.147
        if not k:
            c = (left+right)*.5
        for x, y, dx, dy in ((left, c, .196, -.24), (c, right, -.24, .196)):
            # Start behind the existing back at -.28. The fold disappears
            # inside it without a visible horizontal seam at the foot.
            b.face("fold lining", xyz(x+n*(dx-.512), 19.83),
                   xyz(y+n*(dy-.512), 19.83), xyz(y+n*dy, 25.97),
                   xyz(x+n*dx, 25.97))


def troughs(d, P):
    path = src.frontage(P, 262-44j, 324-122j)
    high = src.retail_stations(path, prev._HIGH)
    b = d.batch("Older arcade · bronze returns and head recesses")
    seats = []
    for i in SCREENS:
        a, q = high[i:i+2]
        head(b, a, q)
        u = unit(q-a)
        pitch = abs(q-a)/12
        for k in range(12):
            root = a+u*(pitch*k)
            seats.append((root-1j*u*.71, root, u, pitch, k))
    b.finish()
    # The initial twelve lamps per screen used to point almost straight
    # past the lining. Put them inside their own pockets and rake the fold.
    count = 0
    for ob in d.coll.objects:
        if ob.name not in d.shop_lamps or ob.data.type != "SPOT":
            continue
        x, y, z = ob.location
        if abs(z-25.527) < .001:
            # Narrow accent lamps in reaches.older_wing, between the rows
            # of diffusers. Retain their longer throw and warmer colour.
            ob.data.energy *= .54
            continue
        if abs(z-25.66) > .001:
            continue
        point = complex(x, y)
        seat, root, u, pitch, k = min(seats, key=lambda row: abs(point-row[0]))
        if abs(point-seat) > .005:
            continue
        n = -1j*u
        t = .31 if k == 0 else .041
        v = root+u*(t*pitch)+n*.693
        target = root+u*((t+.092)*pitch)-n*.142
        ob.location = xyz(v, z)
        ob.rotation_euler = src.Vector(xyz(target-v, 23.53-z)).to_track_quat("-Z", "Y").to_euler()
        ob.data.spot_size = src.radians(36.)
        ob.data.energy *= .83
        count += 1
    d.coll["Screen downlights"] = count


def build():
    """Same construction order, survey, lamp circuits and left bank as 08."""
    d = District()
    base.finishes(d)
    evening.palette(d)
    prev.finishes(d)
    lining(d)
    for step in (src.shore, src.bridge, src.fountain, src.landscape, src.podium,
                 src.annexes, src.mall, src.souk, src.promenade, src.district_quay,
                 src.opera, src.opera_district, src.sky_view, src.plaza,
                 src.boulevard, src.surroundings):
        step(d)
        print("LAKECITY", step.__name__, d.faces, "faces so far", flush=True)
    P = ring(d.w[47515677]+[complex((x-SP[1])*100810, (y-SP[0])*110770)
             for x, y in ((55.2825636, 25.1971966), (55.2825339, 25.1971690))])
    before = prev.lights(d)
    base.older_wing(d, P)
    d.shop_lamps.update(prev.lights(d)-before)
    base.display(d, P)
    base.dining(d, P)
    for step in (base.souk_edge, base.retaining, base.park):
        step(d)
    evening.circuits(d)
    prev.retail_power(d)
    evening.threshold_lights(d, P)
    evening.gardens(d)
    prev.crowns(d)
    prev.returns(d, P)
    troughs(d, P)
    d.coll["Face count"] = d.faces
    d.coll["Lake surface"] = "supplied separately, waterline -1.35 m"
    d.coll["Old wing lamps readdressed"] = len(d.shop_lamps)
    print("SHORE09", d.faces, "faces", d.coll["Screen downlights"],
          "screen downlights", flush=True)
    return d.coll
