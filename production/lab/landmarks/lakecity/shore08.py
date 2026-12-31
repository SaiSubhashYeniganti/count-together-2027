"""The Opera district and the straight older shopping wing. 99c, k168–191.

Importing evening imports reaches and district07b, including the mandatory
Voyager worker guard. See Shore08.md for the camera, evidence and limits.
"""
from math import floor

from lakecity import evening

base, src = evening.base, evening.src
SP, CREDIT, CAM = evening.SP, evening.CREDIT, evening.CAM
read_map, centre, cycle, dot, ring = (
    evening.read_map, evening.centre, evening.cycle, evening.dot, evening.ring)
unit, lerp, xyz = src.unit, src.lerp, src.xyz
code, middle = evening.code, evening.middle


def finishes(d):
    # Copies only. A new illuminated cap must never change its namesake
    # on the central building, the wave of restaurants or the western Souk.
    for key, parent, power, rgb in (
        ("crown honey", "brass", 5.6, (1., .548, .186)),
        ("crown screen", "brass", .353, (1., .526, .154)),
        ("crown glass", "bronze glass", .132, (1., .62, .26)),
        ("champagne", "brass", 6.1, (1., .752, .452)),
        ("pearl rib", "silver", 3.7, (1., .856, .663)),
        ("steel return", "silver", .068, (.569, .786, .956)),
        ("cool aperture", "opal lens", 13., (.593, .848, 1.)),
        ("cream aperture", "opal lens", 8.6, (1., .83, .584)),
        ("drawn shade", "behind curtain", .008, (.724, .748, .771)),
        ("dusk linen", "tower shade", .041, (1., .674, .351)),
        ("arcade champagne", "gilded frame", 1.35, (1., .668, .288)),
        ("arcade amber", "gilded frame", .388, (1., .511, .192)),
        ("arcade bronze", "bronze frame", .036, (1., .568, .213)),
        ("arcade frost", "slate window", .39, (.525, .808, 1.)),
        ("arcade opal", "retail pearl", .471, (1., .744, .427)),
        ("arcade linen", "retail silk", .125, (1., .55, .232)),
    ):
        m = d.mat[parent].copy()
        m.name = "Dubai · shore 08 · " + key
        bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bs.inputs["Emission Color"].default_value = (*rgb, 1.)
        bs.inputs["Emission Strength"].default_value = power * src.GAIN
        if hasattr(m, "cycles") and hasattr(m.cycles, "emission_sampling"):
            m.cycles.emission_sampling = "NONE"
        d.mat[key] = m


# Occupied elevations as modelled in district07b.opera_district. The axis
# follows the long direction of each plan. Keys for groups of rooms are
# fixed in that space, independent of the camera, time and point of view.
# (way, base, occupied top, storeys, tangent, suite span, drawn %, warm %)
_HOUSES = {
    "Grande": ((1047612077, 0., 270., 70, 1j, 7.6, .39, .28),),
    "Opera Grand": ((1047612078, 0., 241.2, 65, 1j, 8.6, .56, .49),),
    "Il Primo": ((1047612082, 17.9, 330., 75, 21+42j, 10.9, .51, .78),),
    "Forte": ((723560002, 11.8, 170., 47, 1j, 7.2, .49, .35),
              (723560003, 11.8, 275.3, 67, 5.6+56.5j, 8.2, .27, .56)),
    "Address Residences": (
        (1047612084, 16.8, 245., 60, 41.5+21.9j, 5.7, .12, .67),
        (1047612085, 16.8, 215., 50, 15.8+45.7j, 6.4, .21, .41)),
}
_ROOMS = ("opal", "sky", "blue", "flax", "honey", "tungsten")


class Residences(evening.West):
    """Control the lighting behind actual built panes, one household at a time."""
    def __init__(self, d, title, house):
        super().__init__(d, title)
        self.house = house
        self.plans = [(centre(d.poly(way)), way, bottom, top,
                       (top-bottom)/count, unit(axis), span, drawn, warm)
                      for way, bottom, top, count, axis, span, drawn, warm
                      in _HOUSES[house]]

    def interior(self, p, q, z, h):
        c, w, height = (p+q)*.5, abs(q-p), h-z
        origin, way, bottom, top, pitch, axis, span, closed, amber = min(
            self.plans, key=lambda plan: abs(c-plan[0]))
        if z < bottom or h > top+.01 or w < .31 or height < .62:
            return
        # 'h' lies at the same soffit even when the visible sill height
        # differs between panes. The side of the building separates suites.
        level = floor((h-bottom)/pitch)
        across = dot(c-origin, axis)
        side = int(dot(c-origin, axis*1j) > 0)
        room = floor((across+span*.37)/span)
        unit_id = way*2 + side
        occupied = code(level, room, unit_id, 137)
        tone = code(level, room, unit_id, 832)
        floor_use = code(level, 0, unit_id, 286)
        pane = code(floor(c.real*2), floor(c.imag*2), level, 247)
        u, n = unit(q-p), -1j*unit(q-p)
        covered = occupied < closed or floor_use < .074
        if self.primo and (abs(across) < 9. or h < 75.):
            covered = occupied < .86
        if self.house == "Grande" and level in (23, 45, 46, 65):
            covered = False
            tone = .91
        warm = tone < amber
        # A real, partly drawn inner curtain in front of the recessed room.
        # Near-complete closure is common on the hotel-like corner stacks.
        end = .976 if covered else (.034 + .57*pane**2)
        a, b = (p, lerp(p, q, end)) if tone < .54 else (lerp(q, p, end), q)
        src.Batch.line(self, a-n*.082, b-n*.082, z, h,
                       "drawn shade" if covered or not warm else "dusk linen")
        if covered:
            return
        # Compact hot highlights are set inside the room, behind the
        # curtain and the actual balcony return. The floor is never a strip.
        focus = code(level, room, unit_id, 903)
        if pane > .9 or (focus < .245 and floor_use < .75):
            return
        if self.house == "Address Residences":
            focus = min(1., focus+.112)
        if self.primo and abs(across) > 13. and h > 198.:
            focus = min(1., focus+.193)
        if focus > .928:
            key = "lamplight4" if warm else "icewhite4"
        elif focus > .73:
            key = "cream aperture" if warm else "cool aperture"
        elif focus > .446:
            key = "lamplight2" if warm else "icewhite2"
        else:
            key = "lamplight1" if warm else "clear1"
        pos = (.67 if tone < .54 else .33) + .21*(pane-.49)
        half = w*min(.117+.267*focus, .96-pos, pos-.04)
        v = lerp(p, q, pos) - n*(.23+.31*tone)
        head = h-height*(.135+.21*pane)
        src.Batch.line(self, v-half*u, v+half*u, head-height*(.073+.116*focus), head, key)
        if focus > .718 and pane < .565:
            # Warm spill on one perpendicular return below an exposed lamp.
            edge = v+half*u if tone > .54 else v-half*u
            src.Batch.line(self, edge, edge-n*.42, z+height*.24, head-height*.2,
                           "lamplight1" if warm else "clear1")

    def line(self, p, q, z, h, key):
        if key in ("tower pane", "warm glass"):
            self.interior(p, q, z, h)
            # Do not also fit the per-window lamp from reaches.RoomLight.
            return src.Batch.line(self, p, q, z, h, key)
        if self.primo and key == "incandescent" and h-z > 100.:
            # The concave elevation carries paired flutes. Retain continuity
            # along each one, including the return around its upper edge.
            key = "champagne" if p.imag < -110. or p.imag > -93. else "pearl rib"
        if self.primo and key in ("flax3", "flax4") and z > 341.:
            key = "crown honey" if key == "flax4" else "champagne"
        return super().line(p, q, z, h, key)

    def face(self, key, *v):
        z = v[0][2]
        h = abs(v[-1][2]-z)
        if self.house == "Opera Grand" and z >= 254.45:
            if key == "guard":
                key = "crown glass"
            elif key == "gold reveal":
                key = "crown honey"
        if self.primo and key == "ivory" and z > 330.:
            key = "crown screen"
        if self.forte and key == "incandescent":
            # The aperture in the taller slab remains a complete rectangle.
            key = "champagne" if h > 100. else "pearl rib"
        if self.forte and key == "gold reveal" and z > 274.:
            key = "arcade champagne"
        if key[-1:].isdigit() and key[:-1] in _ROOMS:
            w = abs(complex(v[1][0]-v[0][0], v[1][1]-v[0][1]))
            # These long accents are the metal caps, not room sources.
            if self.house in ("Grande", "Address Residences"):
                if h > 15. or (key == "flax2" and w > 4.):
                    key = "steel return" if self.house == "Grande" else "shaded nickel"
                elif self.house == "Grande" and 270. < z and key == "flax3":
                    key = "steel return"
            if self.primo and key == "flax4" and any(
                    abs(z-level) < .3 for level in (216.92, 312.92, 327.92)):
                key = "arcade champagne"
            if key[-1:].isdigit() and key[:-1] in _ROOMS and .045 < h < 3.9 and w < 4.2:
                # Dim wall, blind and ceiling planes behind the new lights.
                # Keep their colour. No second set of independent hot dots.
                grade = int(key[-1])
                if self.house == "Grande" and key[:-1] in ("flax", "honey"):
                    key = "opal" + str(grade)
                key = key[:-1] + str(max(0, min(3, grade-1)))
                return src.Batch.face(self, key, *v)
        super().face(key, *v)


def crowns(d):
    b = d.batch("Opera district · two residential crowns and the Grande service decks")
    # Narrow blades rise from Opera Grand's elliptical upper taper. The
    # smaller curved face returns around the north and south ends. Keep
    # dark reveals between the fixtures on the existing supporting posts.
    P = d.poly(1047612078)
    c = centre(P)
    for p, u in src.along(P, 2.21, True):
        n = -1j*u
        lower = lerp(c, p, .85) + n*.136
        upper = lerp(c, p, .66) + n*.129
        foot = src.rectangle(lower, u, .403, .154)
        tip = src.rectangle(upper, u, .327, .127)
        b.join(foot, 254.66, tip, 266.02, "crown screen")
        b.lid(tip, 266.02, "bronze frame")
        b.face("champagne" if n.real > .4 else "arcade champagne",
               xyz(lower-u*.094+n*.082, 254.66), xyz(lower+u*.094+n*.082, 254.66),
               xyz(upper+u*.071+n*.069, 266.02), xyz(upper-u*.071+n*.069, 266.02))

    # Grande's mechanical levels are set out from the existing outer
    # spandrel. Vary occupied runs along the elevation, not per pixel.
    c = centre(d.poly(1047612077))
    for z, intervals in (
            (91., ((-20.9, -12.6), (-9.2, 3.1), (12., 18.6))),
            (178., ((-17., -14.3), (-6.7, 9.2), (10.7, 12.), (15.4, 22.))),
            (257., ((-21., -12.9), (-6.4, -1.2)))):
        for lo, hi in intervals:
            a, q = c + 17.57 + lo*1j, c + 17.57 + hi*1j
            b.bar(a, q, z+.05, z+.763, .38, "grille")
            b.line(a+.209, q+.209, z+.123, z+.484,
                   "cool aperture" if z == 91. else "clear2")
            for p, u in src.along([a, q], 1.38):
                b.bar(p-.34, p+.32, z+.049, z+.793, .18, "steel return")
    b.finish()


# Thresholds along the mapped 47515677 return. The high displays span a
# different set of piers from the units below, as seen in the elevated view.
_LOW = (0, .073, .142, .209, .278, .347, .417, .487, .557,
        .621, .688, .753, .817, .88, .94, 1.)
_HIGH = (0, .163, .237, .311, .385, .459, .533, .607, .773, .851, .928, 1.)
# 0 is a shaded or closed unit, 1 warm and dim, 2 open, 3 a cool display,
# 4 a prominent warm storefront. These choices stay fixed as Nine changes.
_GROUND = (2, 0, 3, 1, 1, 0, 1, 4, 2, 3, 0, 1, 0, 2, 1)
_GALLERY = (1, 1, 0, 0, 2, 1, 2, 1, 3, 1, 1, 0, 0, 1, 0)
_UPPER = (1, 2, 1, 0, 1, 2, 2, 1, 2, 1, 1)
_FRAMES = ("arcade bronze", "arcade amber", "arcade champagne", "pearl rib", "champagne")
_SOFT = ("drawn shade", "arcade linen", "arcade opal", "arcade frost", "lamplight1")
_LENS = ("shade edge", "lamplight1", "lamplight2", "icewhite3", "lamplight3")
_STRONG = ("arcade bronze", "lamplight2", "lamplight3", "icewhite4", "lamplight4")


def circuit(front, x, y, z):
    bay = front.circuit(complex(x, y), z)
    states = _UPPER if z > 16.12 else _GALLERY if z > 6.12 else _GROUND
    return bay, states[bay]


def lights(d):
    return {ob.name for ob in d.coll.objects if ob.type == "LIGHT"}


class Arcade(evening.East):
    """Only the southerly front of the shared mall mesh is relit."""
    def __init__(self, d, title):
        super().__init__(d, title)
        self.before = None

    def bar(self, a, b, z, h, width, key):
        # district07b.mall builds the wave, then the glazed bend and finally
        # southerly_front in ONE batch. Its first wall has a unique section.
        # Mark the boundary once so that neither faces nor lamps of either
        # earlier structure are caught by a loose coordinate test.
        if self.before is None and (z, h, width, key) == (15.82, 27.11, 1.18, "deep gold"):
            self.before = lights(self.ctx)
        super().bar(a, b, z, h, width, key)

    def finish(self):
        if self.before is None:
            raise RuntimeError("The older mall wing no longer starts at the surveyed wall.")
        self.ctx.shop_lamps.update(lights(self.ctx)-self.before)
        return super().finish()

    def face(self, key, *v):
        if self.before is None:
            return super().face(key, *v)
        x, y, z = middle(v)
        i, state = circuit(self, x, y, z)
        # The folds of the metal screens catch the high shelf light, with
        # a very weak return near the base. No glowing line up every fold.
        if z > 16.12 and i in (0, 7):
            if key in ("gilded frame", "rib glint", "lit recess", "rib uplight"):
                if z > 24.96:
                    key = "champagne" if key == "rib uplight" else "arcade champagne"
                elif z > 24.1:
                    key = "arcade amber"
                else:
                    key = "arcade bronze" if z > 17.4 else "arcade amber"
            elif key == "shop filament":
                key = "lamplight3" if z > 24. else "arcade amber"
            return src.Batch.face(self, key, *v)
        if len(v) == 3 and z > 6.46:
            # Facets of separate, non-lettered reliefs. Keep the lamp on
            # the metal, removing the repeated white self-lit star centres.
            if key in ("retail cove", "lit recess", "retail ivory", "retail silk",
                       "brushed chrome", "retail louvre", "brass", "retail green"):
                finish = ("black bronze", "case bronze", "antique", "grey mirror",
                          "cut metal")[state]
                if key == "retail cove" and state >= 2:
                    finish = "cut silver" if state == 3 else "cut metal"
                return src.Batch.face(self, finish, *v)
        if key == "gilded frame":
            # Light the underside more than the stone coping and verticals.
            if z > 16.12 and z > 25.67:
                key = "champagne" if state == 2 else "arcade champagne"
            elif z < 6.12 and z > 5.48:
                key = "arcade bronze"
            else:
                key = _FRAMES[state]
        elif key in ("lit recess", "rib uplight", "rib glint", "gold reveal"):
            key = "arcade champagne" if z > 24.7 and state else (
                "arcade amber" if state >= 2 and key != "rib glint" else "arcade bronze")
        elif key in ("cyan sign", "shop frosted", "shop filament", "shop blue",
                     "dining amber", "dining cool", "dining opal", "rail pin",
                     "cafe amber", "opal3", "opal2", "flax4"):
            key = _LENS[state]
        elif key in ("white lens", "opal lens", "apricot lens"):
            key = _STRONG[state]
        elif key in ("retail cove", "shade lining", "cool lining") and z < 16.12:
            key = _SOFT[state]
        else:
            return super().face(key, *v)
        return src.Batch.face(self, key, *v)


class Cases(evening.Cases):
    """The second set of return cabinets shares the tenant's circuit."""
    def face(self, key, *v):
        x, y, z = middle(v)
        i, state = circuit(self.ctx.front, x, y, z)
        if key in ("hot amber", "ice", "sunburst", "mercury", "white lens", "opal lens"):
            return src.Batch.face(self, _STRONG[state], *v)
        if key in ("rib 3", "rib 4", "rib 5", "edge 3", "edge 4"):
            k = "lamplight3" if i in (0, 7) and z > 25. else _FRAMES[state]
            return src.Batch.face(self, k, *v)
        if z < 6.12 and key in ("cool wash", "recess lining"):
            return src.Batch.face(self, _SOFT[state], *v)
        super().face(key, *v)


def returns(d, P):
    """Doors, sun screens and shop lights on the recessed older wing."""
    path = src.frontage(P, 262-44j, 324-122j)
    low = src.retail_stations(path, _LOW)
    high = src.retail_stations(path, _HIGH)
    b = d.batch("Older arcade · door returns and light behind the metal fins")
    # The first and eighth units have tall flutes. Set a small directional
    # pool at the head of individual grooves. Leave the long fillets dark.
    for i in (0, 7):
        a, q = high[i:i+2]
        u = unit(q-a)
        n = -1j*u
        for j in (0, 2, 3, 6, 9, 10):
            v = lerp(a, q, (j+.21)/12) + n*.511
            b.bar(v-u*.182, v+u*.182, 25.87, 26.06, .312, "bronze frame")
            src.fitting(b, v, 25.836, u, v-n*.726, 22.34, .243, .108,
                        51. if j in (2, 3, 9) else 31., (1., .559, .206),
                        "lamplight3", "Recess under fluting", 78.)
    for i in (1, 5, 10, 12):
        a, q = low[i:i+2]
        u = unit(q-a)
        n = -1j*u
        # These particular bays in promenade_shop have closed panes .46 m
        # forward of the wall. A folded bronze screen and end stop sit just
        # behind the glass, well inside the projecting canopy.
        p = lerp(a, q, .106) + n*.314
        length = abs(q-a) * (.744 if i in (1, 10) else .478)
        r = p + u*length
        b.bar(p, r, .326, 4.466, .048, "drawn shade")
        count = max(2, round(length/.334))
        for j in range(count):
            s = lerp(p, r, (j+.12)/count)
            b.bar(s+n*.032, s+n*.106+u*.156, .358, 4.436, .026,
                  "arcade bronze" if j%4 else "blackened")
        b.bar(p, r, .261, .358, .142, "riverstone")
        b.bar(p, r, 4.438, 4.566, .15, "black steel")
        b.post(r+n*.064, .348, 4.44, .056, "washed brass", 7)
    # Narrow, staggered vertical returns stand across the line of vision
    # into selected stores. Use dark sides against an opening and a hot
    # downward light near just one jamb. Keep the middle of the doors open.
    for i, t, offset, length in ((0, .81, .24, 1.26), (2, .813, 1.62, 1.53),
                                  (4, .145, .51, .96), (7, .837, .44, 1.77),
                                  (9, .801, .51, 1.11), (11, .851, 1.63, 1.34)):
        a, q = low[i:i+2]
        u = unit(q-a)
        n = -1j*u
        p = lerp(a, q, t) + n*offset
        r = p + n*length
        state = _GROUND[i]
        b.bar(p, r, .276, 4.39, .119, "arcade bronze")
        b.bar(p+n*.07+u*.069, r-n*.074+u*.069, .579, 3.896, .016, _SOFT[state])
        b.bar(r-u*.084, r+u*.086, .377, 4.396, .188, "black steel")
        b.bar(p+n*.079+u*.13, r-n*.093+u*.13, 3.919, 4.052, .116, _LENS[state])
        if state < 2:
            continue
        tip = r-n*.311+u*.211
        hue = (.57, .823, 1.) if state == 3 else (1., .688, .373)
        src.fitting(b, tip, 4.084, n, tip+n*.15-u*.151, 1.281, .369,
                    .166, 126. if state == 3 else 84., hue,
                    "icewhite5" if state == 3 else "lamplight4",
                    "Display return", 101.)
    b.finish()


def retail_power(d):
    # Only lamps created by southerly_front and older_wing. The lamps in
    # the adjacent rounded dining building, palms and promenade are separate.
    for obj in d.coll.objects:
        if obj.name not in d.shop_lamps:
            continue
        x, y, z = obj.location
        i, state = circuit(d.front, x, y, z)
        lamp = obj.data
        if z > 16.12 and i in (0, 7):
            lamp.energy *= 1.16 if z > 24. else .314
        elif z > 16.12:
            lamp.energy *= (.115, .412, .88)[state]
            lamp.color = (1., .684, .327) if i != 2 else (.94, .899, .841)
        else:
            lamp.energy *= (.055, .241, .71, 1.17, 1.24)[state]
            lamp.color = ((1., .63, .344), (1., .564, .241), (1., .731, .422),
                          (.669, .873, 1.), (1., .824, .537))[state]


class District(evening.District):
    def __init__(self):
        super().__init__()
        self.shop_lamps = set()
        self.front = None

    def batch(self, title):
        for house in _HOUSES:
            if title.startswith(house):
                return Residences(self, title, house)
        if title.startswith("Dubai Mall · lake"):
            self.front = Arcade(self, title)
            return self.front
        if title.startswith("Older wing ·"):
            return Cases(self, title)
        return super().batch(title)


def build():
    """Preserve evening's order and aliases. Build once in a fresh scene."""
    d = District()
    base.finishes(d)
    evening.palette(d)
    finishes(d)
    for step in (src.shore, src.bridge, src.fountain, src.landscape, src.podium,
                 src.annexes, src.mall, src.souk, src.promenade, src.district_quay,
                 src.opera, src.opera_district, src.sky_view, src.plaza,
                 src.boulevard, src.surroundings):
        step(d)
        print("LAKECITY", step.__name__, d.faces, "faces so far", flush=True)
    P = ring(d.w[47515677]+[complex((x-SP[1])*100810, (y-SP[0])*110770)
             for x, y in ((55.2825636, 25.1971966), (55.2825339, 25.1971690))])
    before = lights(d)
    base.older_wing(d, P)
    d.shop_lamps.update(lights(d)-before)
    base.display(d, P)
    base.dining(d, P)
    for step in (base.souk_edge, base.retaining, base.park):
        step(d)
    evening.circuits(d)
    retail_power(d)
    evening.threshold_lights(d, P)
    evening.gardens(d)
    crowns(d)
    returns(d, P)
    d.coll["Face count"] = d.faces
    d.coll["Lake surface"] = "supplied separately, waterline -1.35 m"
    d.coll["Old wing lamps readdressed"] = len(d.shop_lamps)
    print("SHORE08", d.faces, "faces", len(d.shop_lamps), "old wing lights", flush=True)
    return d.coll
