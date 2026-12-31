"""99c through k191. Lake-facing foot of the Burj in metres, east/north/up.

On the verified Voyager worker, call build() once after the tower, its
lights and evening.build(). See Plinth08.md for evidence and limitations.
"""
import os
import re
import sys
from pathlib import Path


def _worker():
    env = os.environ
    if (sys.platform != 'linux' or env.get('NY27_PROVIDER') != 'Voyager'
            or not re.fullmatch(r'ny27-[0-9a-f]{32}', env.get('NY27_JOB_ID', ''))
            or not re.fullmatch(r'GPU-[0-9a-fA-F-]{36}', env.get('NY27_CLOUD_GPU', ''))
            or not Path('/dev/nvidiactl').exists()
            or not Path(env.get('NY27_REQUEST_FILE', '')).is_file()):
        raise SystemExit('Verified Voyager GPU required. Pause and notify owner.')


_worker()
from copy import copy
from math import asin, atan2, cos, hypot, pi, radians, sin
from random import Random
import bpy
from mathutils import Vector
from gulf import burj5 as B
from gulf.burj5 import at, ccw, cw, dot, mix, mul, minus, plus, shift, unit

TITLE = 'BK 08 | Grand Terrace and office pavilion'
LOBBY = 'BK · lower lobby, pavilions and canopy'
WARM = (1., .707, .401)
PEARL = (.769, .871, 1.)
SILVER = (.248, .496, 1.)


class Base:
    """Own the new meshes and lighting. Borrow finishes without editing them."""
    def __init__(self, tower, gain):
        self.collection = bpy.data.collections.new(TITLE)
        bpy.context.scene.collection.children.link(self.collection)
        self.root = bpy.data.objects.new(TITLE, None)
        self.collection.objects.link(self.root)
        self.root.parent = tower.root
        self.root['map'] = '© OpenStreetMap contributors, ODbL 1.0. See Plinth08.md.'
        self.gain = gain
        self.vertices = self.polygons = self.panels = self.panes = 0
        self.arch = []
        self.sources = self.linked = self.placed_faces = 0
        self.rng = Random(940718)  # same first draw as burj5.footing
        m = self.m = copy(tower.m)
        m.materials = list(tower.m.materials)
        m.rig = self
        m.cable_glass = m.pane(81, .068, .861)
        m.wenge = m.solid('08 dark timber', '432E27', .43, .04, dimple=.082)
        m.sycamore = m.solid('08 soffit', 'C5A178', .51, .08, dimple=.055)
        m.stone = m.solid('08 flamed granite', '796D63', .66, .045, dimple=.19)
        m.wet = m.solid('08 polished granite', '292D32', .135, .19, dimple=.023)
        m.wood = m.solid('08 terrace floor', '8F6554', .55, .085, dimple=.091)
        m.leaf = [m.solid('08 frangipani %s' % c, c, .67, .018)
                  for c in ('344628', '56662B', '24361D', '4B5C2F')]
        m.bark = m.solid('08 bark', '776654', .76, .014, dimple=.17)
        m.opal = m.solid('08 table light', 'D9C0A7', .28, .06, glow=('FFCB89', 65.))
        m.flute = m.solid('08 rear diffuser', 'CFBD9D', .38, .02, glow=('FFDDAC', 1.16))
        m.threshold = m.solid('08 floor slot', 'EFE3BD', .31, .07, glow=('FFE7BC', 9.2))
        m.flood = m.solid('08 projector', 'DDE7FF', .28, .15, glow=('B9DFFF', 32.))
        m.wash = m.solid('08 low uplight', 'E9DAC0', .3, .08, glow=('FFDBA1', 47.))
        m.ice = m.solid('08 room cove', 'C0C9D6', .37, .035, glow=('D1E5FF', 5.4))

    def spot(self, *args):
        # The original entrance and terrace lamps still exist on the tower.
        # Replaying the untouched portions of the lobby must not double them.
        pass

    def lamp(self, name, point, target, power, colour, cone, radius=.126):
        kind = 'SPOT' if target else 'POINT'
        lamp = bpy.data.lights.new('BK 08 | ' + name, kind)
        lamp.energy = 0.
        lamp.color = colour
        lamp.shadow_soft_size = radius
        lamp.use_shadow = True
        obj = bpy.data.objects.new(lamp.name, lamp)
        self.collection.objects.link(obj)
        obj.parent = self.root
        obj.location = point
        if target:
            lamp.spot_size = radians(cone)
            lamp.spot_blend = .81
            d = Vector(target) - Vector(point)
            obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        self.arch.append((lamp, 'energy', power))
        self.sources += 1
        return obj

    def instance(self, obj, p, z, theta, width=1., height=1.):
        if obj.get('placed'):
            linked = bpy.data.objects.new(obj.name, obj.data)
            self.collection.objects.link(linked)
            linked.parent = self.root
            self.linked += 1
            self.placed_faces += len(obj.data.polygons)
        else:
            linked = obj
            obj['placed'] = True
        linked.location = at(p, z)
        linked.rotation_euler.z = theta
        linked.scale = (width, width, height)


class _Hotel:
    """Retain the original draw order on every non-pavilion panel.

    burj5.curtain starts each bay with the dark sill. Route all four
    rooms' remaining calls to the original emitter except at the swept
    entrance arc, where there is a single uninterrupted cable-net hall.
    """
    def __init__(self, out, arc, sill_z):
        self.out, self.arc, self.sill_z = out, arc, sill_z
        self.omitted, self.in_hall = 0, False

    def wall(self, a, b, z, h, mat):
        if z == self.sill_z and mat == self.out.rig.m.dark:
            self.in_hall = a in self.arc
            self.omitted += int(self.in_hall)
        if not self.in_hall:
            self.out.wall(a, b, z, h, mat)

    def beam(self, *args):
        if not self.in_hall:
            self.out.beam(*args)

    def face(self, *args):
        if not self.in_hall:
            self.out.face(*args)

    def box(self, *args):
        if not self.in_hall:
            self.out.box(*args)


def _base_shell(r):
    """Rebuild only burj5's sub-22 m mesh, leaving its lamps in place."""
    plan = list(B.PLINTH)
    edges = [B.sample([a, b], 1.492) for a, b in B.edges(plan)]
    outline = [p for e in edges for p in e]
    arc = {p for e in edges[7:15] for p in e}
    out = B.Facets(r, 'BK 08 | lobby flanks and original porticos')
    m = r.m
    out.prism(outline, -.094, .183, m.podium, m.deck)
    for i, (a, b) in enumerate(B.edges(outline)):
        if a in arc:
            continue
        t = unit(minus(b, a))
        n = cw(t)
        out.box(shift(a, n, .018), t, .129, .31, .146, 22., m.alu)
        if i % 4 == 1:
            out.box(shift(a, n, -.59), t, .504, .68, 0., 21.97, m.podium)
    floors = (.183, 5.76, 10., 15.94, 22.)
    for k, (lo, hi) in enumerate(zip(floors, floors[1:])):
        hotel = _Hotel(out, arc, lo)
        B.curtain(r, hotel, outline, lo, hi, -40-k, -3)
        if hotel.omitted != len(arc):
            raise RuntimeError('Check pavilion openings against the registered lobby.')
    B.terrace(r, out, outline, B.trunk(-2), 22., -3)
    B.porticos(r, out)
    out.finish()
    return len(arc)


def _pavilion(r):
    """Concentric double skin, underlit threshold and a cantilevered roof."""
    m = r.m
    out = B.Facets(r, 'BK 08 | cable wall and cantilever to the Grand Terrace')
    left, crown, right = (B.PLINTH[j] for j in (7, 11, 15))
    mid = mix(left, right, .5)
    axis = cw(unit(minus(right, left)))
    s = dot(minus(crown, mid), axis)
    half = hypot(*minus(right, mid))
    radius = (s*s + half*half) / (2.*s)
    origin = shift(mid, axis, s-radius)
    angle = asin(half / radius)

    def direction(a):
        return plus(mul(axis, cos(a)), mul(ccw(axis), sin(a)))

    def place(a, offset=0.):
        return shift(origin, direction(a), radius+offset)

    # The existing roof seat is +22. The office supports land one deck
    # below concourse, at the -4.15 + .32 basement slab in district07b.
    spring, head = -3.83, 21.17
    dr = -2.12
    pitch = 2.*asin(1.70 / (radius+dr))
    if pitch*4.5 > angle:
        raise ValueError('Office roof column centres fall outside the plan.')
    for j in range(10):
        a = (j-4.5)*pitch
        p = place(a, dr)
        out.tube(p, .262, spring, head, m.dark, 16)
        out.tube(p, .301, .166, .477, m.rail, 16)
        out.tube(p, .323, head-.47, head+.07, m.steel, 16)
        out.beam(place(a, -5.38), place(a, 2.96), head-.069, head+.292, .172, m.alu)
    bays = 24
    for j in range(bays):
        a, b = (j*2./bays-1.)*angle, ((j+1)*2./bays-1.)*angle
        u, v = direction(a), direction(b)
        p, q = place(a), place(b)
        t = unit(minus(q, p))
        # Clear doors on the lower floor beneath the old glass canopy.
        # The outer and inner cylindrical glazing continue over the canopy.
        door = 9 <= j <= 14
        for layer in (0., -1.50):
            x, y = place(a, layer), place(b, layer)
            out.wall(x, y, 3.68 if door else .185, head, m.cable_glass)
            if door:
                slip = -.31 if j in (10, 13) else -.045
                l, h = shift(x, u, slip), shift(y, v, slip)
                out.wall(l, h, .184, 3.68, m.entry)
                out.box(l, t, .055, .082, .183, 3.68, m.rail)
                out.beam(x, y, 3.62, 3.76, .105, m.bronze)
            out.beam(x, y, .184, .293, .118, m.steel)
            out.beam(x, y, 20.94, head+.066, .20, m.steel)
            if j:
                out.tube(place(a, layer+(-.054 if not layer else .054)), .017,
                         .223, head, m.rail, 6)
        for level in (3.68, 6.74, 9.66, 12.58, 15.50, 18.42):
            out.beam(place(a, -.74), place(b, -.74), level-.024, level+.024,
                     .042, m.rail)
            out.beam(place(a, -1.47), place(a, -.028), level-.021, level+.021,
                     .041, m.steel)
        # Rear wall and suspended wood ceiling. Short slats on opposite
        # sides of the entrance keep the light box behind the colonnade.
        x, y = place(a, -6.97), place(b, -6.97)
        out.wall(x, y, .18, head, m.wenge)
        if j < 8 or j >= 16:
            out.wall(place(a, -6.86), place(b, -6.86), .62, 4.29, m.flute)
            for l in range(11):
                z = .64 + .323*l
                out.beam(place(a, -6.74), place(b, -6.74), z, z+.094, .186, m.bronze)
        out.fold(p, q, u, v, [(-6.98, 18.9), (-4.65, 19.76), (-2.13, 20.38),
                               (-.035, head), (3.37, head+.34), (3.4, 21.88),
                               (3.28, 21.974), (-.098, 21.974)],
                 (m.sycamore, m.sycamore, m.sycamore, m.ceiling, m.dark, m.trim, m.alu))
        out.beam(place(a, dr), place(b, dr), head-.48, head+.061, .608, m.dark)
        out.beam(place(a, 3.382), place(b, 3.382), 21.48, 21.53, .062, m.steel)
        if not door:
            x, y = place(a, -.81), place(b, -.81)
            out.beam(x, y, .184, .234, .278, m.dark)
            out.beam(mix(x, y, .119), mix(x, y, .881), .233, .252, .192, m.threshold)
            if j in (1, 4, 7, 16, 19, 22):
                c = .5*(a+b)
                r.lamp('Low cavity', at(place(c, -.81), .427),
                       at(place(c, -2.7), 12.6), 486., WARM, 41., .154)
        if j in (1, 5, 8, 15, 19, 22):
            x = place((a+b)*.5, 2.24)
            out.tube(x, .146, 21.313, 21.46, m.dark)
            out.tube(x, .122, 21.302, 21.318, m.wash)
            r.lamp('Eave', at(x, 21.099), at(place((a+b)*.5, -.78), 10.2),
                   180., WARM, 56.)
    for a in (-angle, angle):
        out.wall(place(a, -6.97), place(a), .181, head, m.dark)
        out.beam(place(a, -2.26), place(a, 3.36), head, 21.976, .161, m.dark)
    out.finish()
    return radius, bays


def _setbacks(r):
    """Two receding noses, silver vision units and the upper guard glazing."""
    m = r.m
    out = B.Facets(r, 'BK 08 | south and east room returns')
    roofs = B.Facets(r, 'BK 08 | first two setback windscreens')
    # Select rooms by distance down a physical wing. Share a fitting or
    # blind over adjoining panes, independently of camera and cue.
    rooms = {
        186.: (((21., 29., 0), (38., 49., 2), (58., 63., 1)),
               ((28., 32., 2), (47., 54., 1), (63., 71., 0)),
               ((18., 26., 1), (37., 42., 0), (53., 60., 2)),
               ((22., 27., 1), (42., 51., 2))),
        66.:  (((24., 31., 2), (43., 50., 1)),
               ((17., 21., 1), (37., 42., 2), (54., 65., 0)),
               ((28., 36., 0), (48., 55., 1)),
               ((16., 22., 2), (32., 39., 1), (56., 61., 2))),
    }
    posts = details = projectors = 0
    for tier, z, h in ((-2, 22., 30.), (-1, 30., B.Z[0])):
        outer, inner = B.trunk(tier), B.trunk(tier+1)
        mitres = B._mitres(outer)
        for j, a, b, u, v in B._joints(outer, mitres):
            mid = mix(a, b, .5)
            station, az = max((dot(mid, B.bearing(k)), k) for k in B.AXES)
            if az not in rooms:
                continue
            axis = B.bearing(az)
            side = ccw(axis)
            t = unit(minus(b, a))
            n = cw(t)
            if dot(n, B.bearing(126.)) > -.13:
                for l in range(2):
                    idx = 2*(tier+2) + l
                    bottom = z + (h-z)*l/2.
                    top = bottom + (h-z)/2.
                    # A turned metal cheek in the spandrel zone. Leave
                    # the 37.4 m blue rail, its fixings and sightline clear.
                    out.fold(a, b, u, v, ((.014, top-.59), (.094, top-.53),
                                         (.145, top-.433), (.146, top-.329),
                                         (.061, top-.286), (.012, top-.28)),
                             (m.dark, m.fold, m.trim, m.steel, m.dark))
                    choice = next((c for low, high, c in rooms[az][idx]
                                   if low < station < high), None)
                    if choice is None:
                        continue
                    pa, pb = shift(a, u, -.618), shift(b, v, -.618)
                    gl = (m.ice, m.threshold, m.flute)[choice]
                    # Recessed lamp, wall return and roller below the
                    # ceiling, all inside the original 1.56 m deep room.
                    y = top-1.089
                    out.beam(pa, pb, y-.058, y+.071, .122, m.wenge)
                    out.beam(mix(pa, pb, .064), mix(pa, pb, .936), y-.157,
                             y-.049, .161, gl)
                    x, w = shift(a, u, -1.091), shift(b, v, -1.091)
                    if choice == 2:
                        out.wall(x, w, bottom+.464, y-.24, m.room[1][1])
                    else:
                        out.wall(x, w, bottom+.324, bottom+.66, m.wenge)
                    out.box(shift(pa, t, .117), t, .11, .263, bottom+.198, y, m.bronze)
                    details += 1
            if not B.exposed(mid, inner):
                continue
            # Stay directly above the old 1.26 m interior guard and keep
            # all new glass on exposed slabs. Adjacent chords share posts.
            p, q = shift(a, u, -.185), shift(b, v, -.185)
            high = h+3.048
            roofs.wall(p, q, h+1.275, high-.091, m.screen_glass)
            roofs.box(p, t, .064, .089, h+1.234, high-.025, m.rail)
            roofs.fold(p, q, u, v, ((-.063, high-.111), (.068, high-.092),
                                   (.076, high-.038), (.033, high), (-.084, high)),
                       (m.dark, m.rail, m.fold, m.trim))
            posts += 1
            if tier == -2:
                # This lower cap has no powered blue fascia. The steel
                # rolls under onto a darker return at the window head.
                roofs.fold(a, b, u, v, ((.01, h-.226), (.164, h-.148),
                                        (.184, h-.055), (.141, h+.036), (-.06, h+.053)),
                           (m.nose, m.trim, m.fold, m.dark))
            if (dot(n, axis) <= .41 or dot(n, B.bearing(126.)) < .05
                    or j % 3 == (1 if az == 186. else 0)):
                continue
            # Support from the dry side of the windscreen's head.
            c = mix(p, q, .5)
            pos = shift(c, n, -.247)
            roofs.beam(c, pos, high-.094, high-.027, .087, m.alu)
            # Match the 135 mm head width of the architectural refit.
            roofs.box(pos, t, .135, .207, high-.158, high+.023, m.dark)
            roofs.box(pos, t, .111, .176, high+.021, high+.054, m.flood)
            # At the topmost screen the display is already active. Only
            # use the new throws on the dark, unaddressed wall below it.
            if tier == -2:
                prow = max(dot(k, axis) for k in inner)
                x = dot(pos, side)
                target = B.local(az, prow-.38*abs(x), x*.79)
                head = r.lamp('Setback glass', at(pos, high+.146), at(target, h+5.66),
                              392. if az == 186. else 281., SILVER, 28., .061)
                head.scale = (1., .481, 1.)
                projectors += 1
    roofs.finish()
    out.finish()
    return posts, details, projectors


def _table(r, lit):
    m = r.m
    out = B.Facets(r, 'BK 08 | window table' + (' with lantern' if lit else ''))
    out.tube((0., 0.), .25, -.008, .063, m.dark)
    out.tube((0., 0.), .053, .043, .734, m.bronze)
    out.tube((0., 0.), .493, .716, .765, m.sycamore, 20)
    for s in (-1., 1.):
        for k in (-1., 1.):
            out.box((s*.79, k*.215), (1., 0.), .326, .047, -.006, .46, m.wenge)
        out.box((s*.79, 0.), (1., 0.), .447, .48, .43, .518, m.blind)
        out.box((s*1.02, 0.), (1., 0.), .086, .51, .448, .887, m.wenge)
        out.tube((s*.311, .01), .132, .763, .791, m.trim)
    if lit:
        out.tube((0., 0.), .077, .76, .814, m.bronze)
        out.tube((0., 0.), .045, .813, .927, m.bronze)
        out.tube((0., 0.), .102, .92, 1.047, m.opal)
        out.tube((0., 0.), .114, 1.044, 1.071, m.bronze)
    return out.finish()


def _dining(r):
    """Glazed restaurant edges rooted in the long sides of the two wings."""
    m = r.m
    out = B.Facets(r, 'BK 08 | dining terraces')
    settings = (_table(r, False), _table(r, True))
    rng = Random(2176)
    count = 0
    # OSM 446646206, edges 4 and 17 measured from the start of PLINTH.
    # Stops are metres along the actual flank from its first map joint.
    for row, (edge, start, end, floor, width) in enumerate((
            (4, 2.30, 41.2, .219, 5.08), (4, 10.45, 43.90, 5.76, 3.82),
            (4, 4.74, 29.22, 15.94, 4.12), (17, 8.25, 39.33, 10., 3.94),
            (17, 12.52, 34.1, 15.94, 3.47))):
        a, b = B.PLINTH[edge:edge+2]
        t = unit(minus(b, a))
        n = cw(t)
        def pt(x, y):
            return shift(a, t, x, n, y)
        def front(x):
            return width-.82*(2.*(x-start)/(end-start)-1.)**4
        segments = max(1, round((end-start)/1.56))
        last = None
        for j in range(segments+1):
            x = start + (end-start)*j/segments
            w = front(x)
            p, q = pt(x, -.026), pt(x, w)
            out.box(q, t, .066, .086, floor-.104, floor+1.154, m.steel)
            if last:
                back, fore = last
                out.prism([fore, q, p, back], floor-.405, floor, m.dark, m.wood)
                out.beam(fore, q, floor-.238, floor-.094, .141, m.fold)
                out.wall(fore, q, floor+.021, floor+1.09, m.screen_glass)
                out.beam(fore, q, floor+1.087, floor+1.164, .132, m.bronze)
                if floor > 1. and (j+row)%6 in (1, 2, 3):
                    out.beam(shift(fore, n, -.29), shift(q, n, -.29),
                             floor-.484, floor-.399, .118, m.threshold)
                if j % 3 == 1 and floor > 1.:
                    out.longbar(at(pt(x, .024), floor-1.46),
                                at(pt(x, w*.726), floor-.39), .146, m.steel)
            if j in (0, segments):
                out.wall(p, q, floor, floor+1.10, m.screen_glass)
                out.beam(p, q, floor+1.084, floor+1.16, .13, m.bronze)
            last = p, q
        seats = int((end-start)/3.07)
        for j in range(seats):
            x = start+(j+.5)*(end-start)/seats
            if (j+2*row)%9 == 0:
                continue
            w = front(x)
            fixed = pt(x, w-1.039)
            lit = rng.random() < .577
            r.instance(settings[int(lit)], fixed, floor, atan2(t[1], t[0])+rng.uniform(-.15, .15))
            count += 1
            # Selected concealed fittings over the restaurant doors.
            if (j+2*row)%5 == 1:
                c = pt(x, .846)
                z = floor+3.47
                out.beam(pt(x, .04), c, z+.096, z+.209, .126, m.alu)
                out.box(c, t, .582, .355, z, z+.213, m.dark)
                out.box(c, t, .419, .303, z-.099, z+.006, m.wash)
                r.lamp('Door hood', at(c, z-.237), at(fixed, floor+.394),
                       rng.uniform(149., 288.), WARM if row != 3 else PEARL, 88., .176)
    out.finish()
    return count


def _frangipani(r, seed):
    """One planted tree with forked branches and terminal leaf whorls."""
    rng = Random(seed)
    out = B.Facets(r, 'BK 08 | frangipani %d' % seed)
    m = r.m
    trunk = (rng.uniform(-.21, .21), rng.uniform(-.15, .15))
    out.longbar((0., 0., -.04), at(trunk, 1.21), .217, m.bark)
    for j in range(6):
        phi = pi*j/3.+rng.uniform(-.18, .18)
        u = (cos(phi), sin(phi))
        fork = shift(trunk, u, rng.uniform(.62, 1.21))
        top = rng.uniform(2.23, 3.17)
        out.longbar(at(trunk, 1.16), at(fork, top), .132, m.bark)
        for k in range(4):
            yaw = phi + .71*(k-1.5) + rng.uniform(-.22, .22)
            n = cos(yaw), sin(yaw)
            tip = shift(fork, n, rng.uniform(.46, 1.012))
            z = top+rng.uniform(.51, .992)
            out.longbar(at(fork, top), at(tip, z), .084, m.bark)
            for l in range(5):
                a = l*pi*.4 + rng.uniform(-.42, .42)
                axis = cos(a), sin(a)
                sprig = shift(tip, axis, rng.uniform(.172, .566))
                h = z+rng.uniform(.083, .558)
                out.longbar(at(tip, z), at(sprig, h), .037, m.bark)
                for blade in range(11):
                    theta = blade*2.4+rng.uniform(-.17, .17)
                    v = cos(theta), sin(theta)
                    w = ccw(v)
                    length = rng.uniform(.23, .469)
                    rise = rng.uniform(-.122, .248)
                    colour = rng.choice(m.leaf)
                    c = shift(sprig, v, .587*length)
                    mid = at(c, h+.56*rise+.065)
                    apex = at(shift(sprig, v, length), h+rise)
                    for side in (-1., 1.):
                        edge = at(shift(c, w, .193*side*length), mid[2]-.029)
                        root, end = (at(sprig, h), apex) if side > 0 else (apex, at(sprig, h))
                        out.face(colour, root, mid, edge)
                        out.face(colour, edge, mid, end)
    return out.finish()


def _garden(r):
    """Landward contours only. Positions from the archived ENU survey."""
    m = r.m
    out = B.Facets(r, 'BK 08 | stepped walks at the reflecting pools')
    # Stone courses against the upper pools, related to the retained
    # liquid elevations. Each flight runs down *away* from its own lip.
    # 173629580, 173629582 and 173629578, respectively.
    courses = (
        (1.17, 6, ((38.4, -78.), (43.9, -73.4), (49.1, -68.4),
                   (54., -63.1), (58.6, -57.5))),
        (.92, 5, ((54., -77.9), (58.6, -77.7), (63.2, -77.2),
                  (67.8, -76.2), (72.2, -74.9), (76.6, -73.1),
                  (80.7, -71.), (84.6, -68.6))),
        (.80, 4, ((63.3, -108.5), (74.2, -98.2), (84.4, -87.1),
                  (93.8, -75.5), (103.3, -64.1))),
    )
    steps = 0
    for index, (z, n, path) in enumerate(courses):
        tangents = [unit(minus(b, a)) for a, b in zip(path, path[1:])]
        side = ccw if index == 0 else cw
        normals = [side(tangents[0])]
        normals.extend(side(unit(plus(a, b))) for a, b in zip(tangents, tangents[1:]))
        normals.append(side(tangents[-1]))
        for j, (a, b) in enumerate(zip(path, path[1:])):
            u, v = normals[j], normals[j+1]
            for k in range(n):
                depth = .208+k*.364
                level = .045 + (z-.077)*(1.-k/n)
                pa, pb = shift(a, u, depth), shift(b, v, depth)
                qa, qb = shift(a, u, depth+.365), shift(b, v, depth+.365)
                ring = [pa, pb, qb, qa] if index == 0 else [qa, qb, pb, pa]
                out.prism(ring, -.012, level, m.wet if not k else m.stone, m.stone)
                steps += 1
                if k == n-2 and (j+index)%3 == 1:
                    x, y = shift(qa, u, .017), shift(qb, v, .017)
                    out.beam(mix(x, y, .15), mix(x, y, .735), level-.082,
                             level-.049, .036, m.threshold)
    # The short rail and return walls between the steps and the lower
    # footpath are inland of the actual lake. OSM ways 1330382417–419.
    path = ((128.3, -100.3), (131.3, -95.1), (133.8, -89.7),
            (135.7, -84.), (137.1, -78.1), (137.7, -72.2))
    for a, b in zip(path, path[1:]):
        out.beam(a, b, .072, .281, .203, m.wet)
        for z in (.486, .778, 1.038, 1.314):
            out.beam(a, b, z, z+.044, .064, m.rail)
        for j in range(4):
            out.tube(mix(a, b, j*.25), .042, .251, 1.356, m.steel)
    for a, b in (((119.1, -116.2), path[0]), (path[-1], (139.1, -62.7)),
                 ((139.1, -62.7), (139.3, -60.))):
        out.beam(a, b, .016, 1.131, .317, m.wet)
        out.beam(a, b, 1.127, 1.196, .376, m.stone)
    # Interior planting pockets in mapped lawns 1266713869, 496577149,
    # 496577153 and 532836509. Maintain the pedestrian and pond openings.
    plants = ((36.2, -62.47, .84), (42.87, -96.94, .98),
              (51.5, -86.84, 1.17), (58.13, -84.05, .92),
              (115.18, -102.1, 1.09), (124.83, -94.74, .91),
              (129.22, -84.33, 1.16), (102.52, -60.24, 1.02))
    trees = [_frangipani(r, i) for i in (3741, 5782, 1067)]
    for j, (x, y, scale) in enumerate(plants):
        p = (x, y)
        out.tube(p, .684, .09, .274, m.wet, 14)
        out.tube(p, .578, .268, .297, m.bark, 14)
        r.instance(trees[j%3], p, .289, j*2.39, scale, scale*(1.+.121*cos(j*1.8)))
        if j in (0, 2, 5, 7):
            n = B.bearing((123., 67., 135., 183.)[j//2])
            x = shift(p, n, .842)
            out.tube(x, .178, .083, .351, m.dark, 10)
            out.tube(x, .121, .347, .372, m.wash, 10)
            r.lamp('Garden', at(x, .484), at(p, 3.7*scale), 169., WARM, 58., .094)
    out.finish()
    return steps, len(plants)


def build(*, pavilion=True, setbacks=True, dining=True, garden=True, gain=1.):
    """Return JSON-ready metadata for one still or sequence. No frame handler.

    Set individual switches false for controlled Voyager comparisons on a
    fresh scene. gain affects new fittings only. Omit the call for control.
    """
    _worker()
    tower = B._CURRENT
    if tower is None:
        raise RuntimeError('Build gulf.burj5 first.')
    if TITLE in bpy.context.scene.objects:
        raise RuntimeError('Build plinth08 once in a fresh scene.')
    old = tower.collection.objects.get(LOBBY)
    if not old or old.type != 'MESH' or old.hide_render:
        raise RuntimeError('Expected original burj5 footing.')
    if not 0. <= float(gain) <= 3.:
        raise ValueError('Check local luminaire gain.')
    r = Base(tower, float(gain))
    data = dict(pavilion=pavilion, setbacks=setbacks, dining=dining, garden=garden,
                gain=r.gain, old_lobby_faces=len(old.data.polygons))
    if pavilion:
        data['swept_bays'] = _base_shell(r)
        radius, bays = _pavilion(r)
        data.update(radius_m=radius, glass_bays=bays, office_columns=10,
                    column_pitch_m=3.4, skin_gap_m=1.5)
    if setbacks:
        posts, rooms, heads = _setbacks(r)
        data.update(screen_posts=posts, furnished_bays=rooms, low_throws=heads)
    if dining:
        data['tables'] = _dining(r)
    if garden:
        steps, plants = _garden(r)
        data.update(step_sections=steps, planted_trees=plants)
    # Commit the revised single lobby only after construction. The
    # original mesh stays available in this scene, outside the render.
    if pavilion:
        old.hide_render = True
        old.hide_viewport = True
    # New sockets follow the existing architectural night control only.
    # Do not modify the old lights, address map or display controllers.
    for owner, prop, power in r.arch:
        watts = power*r.gain
        setattr(owner, prop, watts*float(tower.root['night']))
        tower.arch.append((owner, prop, watts))
    data.update(unique_faces=r.polygons, new_vertices=r.vertices,
                linked_instances=r.linked, linked_faces=r.placed_faces,
                new_lights=r.sources,
                net_visible_faces=r.polygons+r.placed_faces-(
                    len(old.data.polygons) if pavilion else 0))
    print('PLINTH08', data, flush=True)
    return data
