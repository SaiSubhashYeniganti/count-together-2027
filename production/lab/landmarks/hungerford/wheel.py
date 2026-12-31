"""Fixed, isolated London Eye assembly in metres. See Wheel.md for sources.
+Y is landward, +X is upstream. The bearing centre is above the local origin.
No scene reset, camera, environment, playback, external file or render operations.
"""
from guard99 import verified
from math import cos, sin, radians, pi, tau, sqrt, atan2, tan, floor
import bpy
from mathutils import Vector as V

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
O = V((0, 0, 0))
STEP = tau / 64
BOTH = (-1, 1)


def radial(a):
    return Z * cos(a) + X * sin(a)


def tangent(a):
    return X * cos(a) - Z * sin(a)


def rgb(colour):
    """A hex triplet is sRGB. Three numerical components are scene linear."""
    if isinstance(colour, str):
        def channel(q):
            v = int(q, 16) / 255
            return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
        return tuple(channel(colour.lstrip('#')[j:j + 2]) for j in (0, 2, 4))
    return tuple(float(q) for q in colour)


def finish(name, colour, rough, metal=0, *, coat=0, transmission=0, grain=None,
           luminous=None, power=0):
    m = bpy.data.materials.new('Eye | ' + name)
    m.diffuse_color = (*rgb(colour), 1.)
    m.use_nodes = True
    tree = m.node_tree
    shader = tree.nodes.get('Principled BSDF')
    s = shader.inputs
    s['Base Color'].default_value = (*rgb(colour), 1.)
    s['Roughness'].default_value = rough
    s['Metallic'].default_value = metal
    s['Coat Weight'].default_value = coat
    s['Coat Roughness'].default_value = .24
    s['IOR'].default_value = 1.515 if transmission else 1.47
    s['Transmission Weight'].default_value = transmission
    if luminous is not None:
        s['Emission Color'].default_value = (*rgb(luminous), 1.)
        s['Emission Strength'].default_value = power
    if grain:
        # Object coordinates retain a consistent physical texture scale.
        scale, low, high, relief = grain
        uv = tree.nodes.new('ShaderNodeTexCoord')
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = scale
        noise.inputs['Detail'].default_value = 3.2
        tree.links.new(uv.outputs['Object'], noise.inputs['Vector'])
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        for e, q in zip(ramp.color_ramp.elements, (low, high)):
            e.color = (*rgb(q), 1.)
        tree.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        tree.links.new(ramp.outputs[0], s['Base Color'])
        if relief:
            bump = tree.nodes.new('ShaderNodeBump')
            bump.inputs['Strength'].default_value = .24
            bump.inputs['Distance'].default_value = relief
            tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
            tree.links.new(bump.outputs['Normal'], s['Normal'])
    return m


def finishes(cabin_colour, cabin_level, rim_colour, rim_level):
    return dict(
        enamel=finish('Cool white topcoat', 'D8DBD9', .33, coat=.16,
                      grain=(.48, 'C1C6C6', 'E9EBE8', .00018)),
        white=finish('Brighter weldment', 'E0E1DC', .29, coat=.11),
        grey=finish('Powder coat', 'B6BEBF', .37, coat=.12),
        fairing=finish('Pod fairing', '919BA5', .275, .24, coat=.19),
        belt=finish('Lower sill enamel', 'AC2455', .29, coat=.17),
        aluminium=finish('Machined aluminium', 'ADB7BC', .27, .79),
        steel=finish('Stainless', 'B1B8BB', .205, .89),
        wire=finish('Spiral strand', '8C9295', .39, .6),
        rail=finish('Friction surface', '605F5F', .67, .12),
        seal=finish('Bond line', '151C21', .48),
        rubber=finish('Tyre', '24252A', .64),
        red=finish('Drive casting', 'AD3C30', .37, .12, coat=.1),
        amber=finish('Later machinery guards', 'DD953E', .38, .1, coat=.13),
        bronze=finish('Conductor', 'AB7C4E', .32, .78),
        shroud=finish('Dark shroud', '38474E', .32, .22),
        glazing=finish('Curved laminate', 'DCEFF0', .028, transmission=1),
        frit=finish('Roof sun band', '53676C', .16, transmission=.49),
        deck=finish('Cabin tread', '555B5E', .56),
        oak=finish('Bench', 'A47A52', .44, grain=(18., '76543A', 'C8A77F', .0003)),
        concrete=finish('Plinth', '989895', .76, grain=(1.2, '757575', 'BCB9B2', .006)),
        cabin=finish('Cabin diffuser', 'D5E0E1', .28, luminous=cabin_colour,
                     power=cabin_level),
        lens=finish('QLX optic', 'CDD5D7', .17, luminous=rim_colour, power=rim_level),
    )


class Parts:
    """Indexed mesh batches. No operators or context-dependent selection."""
    def __init__(self):
        self.vertices, self.faces = [], []
        self.slots, self.ids, self.smooth = {}, [], []

    def row(self, points):
        start = len(self.vertices)
        self.vertices.extend(tuple(p) for p in points)
        return tuple(range(start, len(self.vertices)))

    def face(self, indices, mat, smooth=False):
        self.faces.append(tuple(indices))
        self.ids.append(self.slots.setdefault(mat, len(self.slots)))
        self.smooth.append(smooth)

    def bridge(self, a, b, mat, smooth=True, closed=True):
        n = len(a)
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            self.face((a[j], a[k], b[k], b[j]), mat, smooth)

    def turn(self, p, axis, profile, mat, n=32, *, hollow=False):
        """Lathe (axial, radius) rows. For a bore, wind back along the inside."""
        u = axis.orthogonal().normalized()
        v = axis.cross(u).normalized()
        circle = [cos(tau * j / n) * u + sin(tau * j / n) * v for j in range(n)]
        rows = [self.row(p + axis * d + w * r for w in circle) for d, r in profile]
        for j in range(len(rows) if hollow else len(rows) - 1):
            k = (j + 1) % len(rows)
            self.bridge(rows[j], rows[k], mat, profile[j][0] != profile[k][0])
        if not hollow:
            self.face(reversed(rows[0]), mat)
            self.face(rows[-1], mat)

    def tube(self, a, b, r, mat='enamel', n=14, r_end=None):
        arm = b - a
        self.turn(a, arm.normalized(), ((0, r), (arm.length, r if r_end is None else r_end)), mat, n)

    def ring(self, p, axis, inner, outer, length, mat, n=56):
        h = length * .5
        self.turn(p, axis, ((-h, outer), (h, outer), (h, inner), (-h, inner)), mat, n, hollow=True)

    def box(self, c, dims, mat, u=X, v=Y):
        """Centre, full edge lengths, first two orthonormal axes."""
        i, j, k = u * (dims[0] * .5), v * (dims[1] * .5), u.cross(v) * (dims[2] * .5)
        a = self.row(c - k + q for q in (-i-j, i-j, i+j, -i+j))
        b = self.row(c + k + q for q in (-i-j, i-j, i+j, -i+j))
        self.bridge(a, b, mat, False)
        self.face(reversed(a), mat)
        self.face(b, mat)

    def mesh(self, title, palette):
        mesh = bpy.data.meshes.new('Eye | ' + title)
        mesh.from_pydata(self.vertices, [], self.faces)
        for name in self.slots:
            mesh.materials.append(palette[name])
        mesh.polygons.foreach_set('material_index', self.ids)
        mesh.polygons.foreach_set('use_smooth', self.smooth)
        mesh.update()
        return mesh


class Assembly:
    def __init__(self, origin, heading, palette, parent_collection):
        self.palette = palette
        self.collection = bpy.data.collections.new('London Eye | isolated assembly')
        parent_collection.children.link(self.collection)
        self.root = bpy.data.objects.new('London Eye | datum', None)
        self.collection.objects.link(self.root)
        self.root.location = origin
        self.root.rotation_euler.z = radians(heading)
        self.root.empty_display_type = 'PLAIN_AXES'
        self.root.empty_display_size = 3
        self.meshes = {}

    def add(self, title, parts, location=O, angle=0, *, bevel=0):
        if isinstance(parts, Parts):
            parts = parts.mesh(title, self.palette)
            self.meshes[parts.name] = len(parts.polygons)
        o = bpy.data.objects.new('Eye | ' + title, parts)
        self.collection.objects.link(o)
        o.parent = self.root
        o.location = location
        o.rotation_euler.y = angle
        if bevel:
            b = o.modifiers.new('Machined edges', 'BEVEL')
            b.width = bevel
            b.segments = 2
            b.limit_method = 'ANGLE'
            b.angle_limit = .63
        return o


def clevis(parts, a, b, diameter, *, heavy=False):
    """Straight prestressed run, tapered terminal sockets, lock rings and pins."""
    axis = (b - a).normalized()
    parts.tube(a, b, .5 * diameter, 'wire', 12)
    for end, inward in ((a, axis), (b, -axis)):
        length = 1.46 if heavy else .78
        s = diameter * 1.46
        parts.turn(end, inward, ((0, s), (.5*length, s), (.85*length, s*.65),
                                 (length, diameter*.585)), 'grey', 16)
        parts.ring(end + inward * (.29 * length), inward, s * .94, s * 1.17,
                   length * .095, 'steel', 16)
        pin = inward.cross(Y).normalized()
        parts.tube(end - 1.55*s*pin, end + 1.55*s*pin, s*.59, 'steel', 12)


def faceted(parts, centre, phase, radius, offset, profile, mat, smooth):
    """Closed section along straight 64-gon chords with mitred ends.
    Section vertices are (axial offset, radial offset), wound Y toward radial.
    """
    rows = []
    for j in range(64):
        a = phase + j * STEP
        rows.append(parts.row(centre + (offset + y)*Y + (radius + r / cos(STEP/2))*radial(a)
                              for y, r in profile))
    for j in range(64):
        parts.bridge(rows[j], rows[(j + 1) % 64], mat, smooth)


def round_section(r, n=20):
    return [(r*cos(tau*j/n), r*sin(tau*j/n)) for j in range(n)]


def flat_section(width, thick):
    a, b = width / 2, thick / 2
    return [(-a, -b), (a, -b), (a, b), (-a, b)]


def centrework(assembly, h, hub_width, spindle_length, saddle_y, pin_z, foot_span,
               lean_deg, anchor_y, base_z):
    centre = Z * h
    flange = hub_width / 2
    nose = -flange - .42
    tail = nose + spindle_length
    spindle = Parts()
    # The outboard location bearing can be removed to reach the inboard float.
    spindle.turn(centre, Y, ((nose, .97), (nose+.12, 1.02), (0, 1.02), (.15, 1.05),
                           (flange+.12, 1.05), (flange+.52, 1.29), (saddle_y, 1.42),
                           (tail-.75, 1.08), (tail, 1.19)), 'enamel', 80)
    spindle.ring(centre + Y*saddle_y, Y, 1.25, 1.58, 1.95, 'white', 72)
    spindle.ring(centre + Y*(tail-.29), Y, 1.04, 1.43, .62, 'white', 72)
    for y in (flange+.7, saddle_y+1.23, tail-3.9, tail-1.):
        r = 1.29 if y < saddle_y else 1.42 - .34*(y-saddle_y)/(tail-.75-saddle_y)
        spindle.ring(centre+Y*y, Y, r-.03, r+.038, .065, 'grey', 64)
    spindle.tube(centre + Y*(nose-.026), centre + Y*nose, .96, 'shroud', 72)
    spindle.ring(centre + Y*(nose-.03), Y, .91, 1.05, .085, 'aluminium', 72)
    assembly.add('Fixed spindle and end cover', spindle)

    hub = Parts()
    hub.ring(centre, Y, 1.14, 1.699, hub_width-1.39, 'enamel', 84)
    for side in BOTH:
        normal = side * Y
        end = centre + normal * flange
        bore, od = (2.04, 2.66) if side < 0 else (2.1, 2.625)
        hub.ring(end-normal*.36, Y, bore/2, od/2, .4, 'steel', 80)
        hub.turn(end, normal, ((-1.27, 1.58), (-.81, 1.75), (-.54, 2.05),
                              (-.5, 2.21), (-.08, 2.21), (0, 2.12),
                              (0, 1.31), (-.64, 1.31), (-1.27, 1.42)),
                 'enamel', 96, hollow=True)
        hub.ring(end-normal*.066, Y, bore/2, 1.47, .149, 'shroud', 80)
        hub.ring(end+normal*.03, Y, 1.26, 1.34, .094, 'steel', 80)
        hub.ring(end+normal*.06, Y, 1.46, 1.91, .142, 'grey', 96)
        for j in range(32):
            b = end + radial(j*tau/32)*1.76
            hub.tube(b + normal*.124, b + normal*.18, .054, 'steel', 6)
    # Rear slip ring kept separate from the suspension lugs.
    hub.ring(centre + Y*(flange+.17), Y, 1.92, 2.0, .15, 'shroud', 96)
    hub.ring(centre + Y*(flange+.246), Y, 1.93, 1.98, .02, 'bronze', 96)
    assembly.add('Rotating boss and both bearing housings', hub)
    # Stationary access below the bare spindle, plus the short forward basket.
    access = Parts()
    y0, y1 = flange+.62, tail-.23
    deck = centre-Z*2.86 + Y*((y0+y1)/2)
    access.box(deck, (3.16, y1-y0, .145), 'grey')
    for sign in BOTH:
        for j in range(10):
            y = y0+j*(y1-y0)/9
            heel = centre+sign*X*1.51 + Y*y-Z*2.86
            access.tube(heel, heel+Z*1.13, .034, 'grey', 10)
            if j in (0, 3, 6, 9):
                access.tube(heel, centre+sign*X*.53+Y*y-Z*.84, .085, 'white')
        for z in (-2.87, -2.21, -1.73):
            v = centre+sign*X*1.51+Z*z
            access.tube(v+Y*y0, v+Y*y1, .055 if z < -2.5 else .031, 'white')
    prow = centre+Y*(nose-.47)-Z*.787
    access.box(prow, (1.57, 1.05, .091), 'grey')
    for sign in BOTH:
        w = prow+sign*X*.747-Y*.49
        access.tube(w, w+Z*1.09, .036, 'white')
        access.tube(w+Z*.98, w+Z*.98+Y*1.05, .032, 'white')
        for j in range(9):
            v = w+Y*.62+Z*(.23*j)
            access.tube(v, v+Y*.306, .023, 'white', 8)
        access.tube(w+Y*.62, w+Y*.62+Z*2.06, .029, 'white')
    for z in (.55, 1.09):
        v = prow-Y*.49+Z*z
        access.tube(v-X*.747, v+X*.747, .029, 'white')
    assembly.add('Spindle walk and outboard access', access)

    columns, anchors, feet = Parts(), Parts(), Parts()
    pivot_z = h - 1.22
    foot_y = saddle_y + (pivot_z - pin_z) / tan(radians(lean_deg))
    head = V((0, saddle_y, pivot_z))
    columns.tube(head-X*2.27, head+X*2.27, .75, 'enamel', 56)
    for side in BOTH:
        foot = V((side*foot_span/2, foot_y, pin_z))
        top = head + side * X * 1.48
        shaft = (top-foot).normalized()
        length = (top-foot).length
        # Symmetrical taper, transition welds and reinforced heels.
        profile = ((0, .4), (1., .54), (length*.24, 1.12),
                   (length*.46, 1.30), (length*.54, 1.30),
                   (length*.76, 1.12), (length-1., .63), (length, .5))
        columns.turn(foot, shaft, profile, 'enamel', 56)
        for (q, r), (s, w) in zip(profile[1:-1], profile[2:]):
            d = (s + q) / 2
            rr = (r + w) / 2
            columns.ring(foot + shaft*d, shaft, rr-.025, rr+.018, .05, 'grey', 48)
        columns.ring(top, X, .46, .865, .72, 'white', 48)
        columns.tube(top - X*.54, top + X*.54, .46, 'steel', 48)
        columns.tube(top + X*(side*.7), top + X*(side*.85), .54, 'aluminium', 48)
        columns.ring(foot, X, .22, .30, .218, 'steel', 40)
        columns.ring(foot, X, .3, .64, .6, 'grey', 40)
        columns.tube(foot-X*1.17, foot+X*1.17, .22, 'steel', 40)
        for k in BOTH:
            p = foot + k*X*.752
            columns.box(p - Z*.59, (.34, 1.34, 1.23), 'grey')
            columns.tube(p-X*.19, p+X*.19, .49, 'white', 32)
            columns.tube(p+X*(k*.4), p+X*(k*.51), .33, 'aluminium', 36)
        z = pin_z - base_z - 1.19
        feet.box(foot - Z*(1.19+z/2), (3.25, 3.75, z), 'concrete')
        feet.box(foot - Z*1.182, (2.7, 2.65, .138), 'shroud')
        for j in range(3):
            # A pair from the spindle tail, four from the trunnion saddle.
            if j == 0:
                head_pin = V((side*.59, tail-.27, h-1.16))
            else:
                head_pin = V((side*(.38+.45*j), saddle_y+.84, pivot_z-.16))
            tie = V((side*(1.24+.92*j), anchor_y+.57*j, base_z+.78))
            anchors.box(head_pin, (.31, .7, .63), 'grey')
            anchors.box(tie - Z*.21, (.58, .87, .77), 'grey')
            axis = (head_pin-tie).normalized()
            anchors.ring(tie + axis*2.56, axis, .08, .175, 2.53, 'white', 28)
            clevis(anchors, head_pin, tie, .125, heavy=True)
    feet.box(V((0, anchor_y+.57, base_z+.16)), (8., 3.16, .56), 'concrete')
    assembly.add('Landward hinged A frame', columns)
    assembly.add('Six backstays', anchors)
    assembly.add('Trunnion plinths and tie anchorage', feet, bevel=.027)
    return dict(spindle_y=[nose, tail], top_pivot_z=pivot_z, foot_y=foot_y,
                leg_between_pins=length, angle_in_side_elevation_deg=lean_deg)


def rim(assembly, centre, phase, outer, width, depth, chords, hub_width, spoke_layout):
    """Two planes of suspension converge to the third, inner, chord."""
    rings, rails, webs, dampers = Parts(), Parts(), Parts(), Parts()
    spokes, torque, nodes = Parts(), Parts(), Parts()
    inside, half, flange = outer-depth, width/2, hub_width/2
    od, keel, web = chords
    # Alternate the two rows of weld nodes by half a bay.
    apex_phase = phase + STEP/2
    faceted(rings, centre, apex_phase, inside, 0, round_section(keel/2), 'enamel', True)
    for side in BOTH:
        faceted(rings, centre, phase, outer, side*half, round_section(od/2), 'enamel', True)
        faceted(rails, centre, phase, outer, side*(half+.35),
                flat_section(.56, .238), 'grey', False)
        for sign in BOTH:
            faceted(rails, centre, phase, outer+sign*.125, side*(half+.409),
                    flat_section(.361, .014), 'rail', False)
        faceted(rails, centre, phase, outer-.24, side*(half-.06),
                flat_section(.17, .142), 'shroud', False)
        for strand in range(5):
            faceted(rails, centre, phase, outer-.316, side*(half-.125+.032*strand),
                    flat_section(.016, .018), 'bronze', False)
    for j in range(64):
        a = phase+j*STEP
        mid = radial(a+STEP/2)
        e = tangent(a+STEP/2)
        apex = centre + mid*inside
        p = centre + radial(a)*outer
        q = centre + radial(a+STEP)*outer
        for side in BOTH:
            end = Y*half*side
            for w in (p, q):
                webs.tube(w+end, apex, web/2, 'enamel', 16)
            # Cable tray drops and drive rail shoe at each polygon turn.
            webs.box(p+end-radial(a)*.128, (.283, .24, .32), 'grey', tangent(a), Y)
            webs.tube(p + end - radial(a)*.15, p + end + side*Y*.36,
                      .06, 'grey', 12)
        webs.tube(p-Y*half, p+Y*half, web*.46, 'enamel', 14)
        k = 1 if j%2 else -1
        for sign in BOTH:
            webs.tube(p+sign*half*Y, q-sign*half*Y, web*.345, 'enamel', 14)
        for sign in BOTH:
            nodes.ring(apex+e*.44*sign, e, keel*.435, keel*.617, .052, 'white', 24)
            nodes.ring(p+Y*sign*(half-.33), Y, web*.391, web*.662, .083, 'white', 20)
        nodes.box(apex, (.792, keel*.87, keel*.87), 'enamel', e, Y)
        # Enclosed proxy for the mechanism, one tuned mass in each bay.
        heel = (p+q)*.5 + Y*(half-.62)*k - mid*.42
        dampers.box(heel, (1.06, .34, .31), 'grey', e, Y)
        for sign in BOTH:
            u = heel + e*(.36*sign)
            dampers.tube(u, u + Y*.62*k + mid*.42, .048, 'shroud', 10)
        # Four site connections on the otherwise welded inner ring.
        if j % 16 == 0:
            nodes.ring(apex, e, keel*.475, keel*.69, .17, 'grey', 36)
            for b in range(12):
                v = apex + (Y*cos(tau*b/12)+mid*sin(tau*b/12))*keel*.598
                nodes.tube(v-.12*e, v+.12*e, .029, 'steel', 6)
        # One cable per node, or a bifurcated pair at alternate nodes.
        if spoke_layout == 'paired':
            faces = BOTH if j%2 == 0 else ()
        else:
            faces = (k,)
        for side in faces:
            off = side * (.165 if spoke_layout == 'paired' else .052)
            heel = centre + mid * 2.242 + side*(flange-.295)*Y
            head = apex-mid*(keel*.5+.08)+off*Y
            nodes.box(heel, (.208, .29, .4), 'white', e, Y)
            nodes.box(head + mid*.124, (.214, .21, .35), 'grey', e, Y)
            clevis(spokes, heel, head, .07)
        if j % 8 == 0:
            for side in BOTH:
                # Opposite lead on the two hub faces, with an in-plane moment arm.
                lead = a + radians(53.44)*side
                heel = centre + radial(lead)*2.19 + Y*side*(flange-.055)
                head = p + Y*half*side - radial(a)*(od*.5+.136)
                nodes.box(heel, (.208, .216, .43), 'grey', tangent(lead), Y)
                nodes.box(head + radial(a)*.11, (.27, .27, .41), 'grey', tangent(a), Y)
                clevis(torque, heel, head, .065)
    assembly.add('Three polygonal chords', rings)
    assembly.add('Grip strips and collectors', rails)
    assembly.add('Tube lattice and ties', webs)
    assembly.add('Tuned mass housings', dampers, bevel=.01)
    assembly.add('Inner ring hangers and joints', nodes)
    assembly.add('Main prestressed spokes', spokes)
    assembly.add('Opposed torque cables', torque)


def machinery(assembly, centre, phase, outer, width, base_z, station_deg):
    """North grip drives and south electrical pickups on paired restraint towers."""
    half = width*.5
    towers, railings, drives, pickup = Parts(), Parts(), Parts(), Parts()
    stations = {}

    def contact(angle, r=outer):
        # Intersection with the actual flat rail, including its phase at the stop.
        mid = phase + (floor((angle - phase) / STEP) + .5)*STEP
        return centre + radial(angle)*(r*cos(STEP/2)/cos(angle-mid)), radial(mid), tangent(mid)

    for bank, station in ((-1, 'north'), (1, 'south')):
        a = pi-bank*radians(station_deg)
        ref, _, _ = contact(a)
        stations[station] = tuple(ref)
        for side in BOTH:
            axle = Y*side
            support = ref + axle*(half+1.81)
            slab = support - Z*2.03
            # Machine decks terminate on their own pile-cap blocks. No pier.
            low = V((support.x, support.y, base_z))
            towers.box(low + Z*.154, (6.3, 2.03, .39), 'concrete')
            towers.box(slab, (6.39, 2.19, .22), 'grey')
            towers.box(slab + Z*.135, (6.3, 2.14, .05), 'rail')
            for k in BOTH:
                v = axle*.69*k
                for j in BOTH:
                    x = X*2.32*j
                    towers.tube(low+x+v, slab+x+v, .195, 'enamel', 20)
                    towers.tube(low+x+v, slab+v, .088, 'grey')
                towers.tube(slab+v-X*3.1-Z*.15, slab+v+X*3.1-Z*.15, .177)
            for j in range(7):
                post = slab+axle*1.01 + X*(j-3)
                railings.tube(post, post+Z*1.24, .029, 'steel', 10)
            for j in range(1, 60):
                if j % 10:
                    w = slab+axle*1.01+X*(j*.1-3)
                    railings.tube(w+Z*.154, w+Z*1.095, .007, 'grey', 6)
            w = slab+axle*1.01+Z*1.095
            railings.tube(w-X*3, w+X*3, .018, 'grey', 8)
            for z in (.65, 1.24):
                end = slab+axle*1.01 + Z*z
                railings.tube(end-3*X, end+3*X, .028, 'steel', 10)
                for j in BOTH:
                    railings.tube(end+j*X*3, end+j*X*3-axle*1.8, .028, 'steel', 10)
                    if z > 1:
                        railings.tube(end+j*X*3-axle*1.8, end+j*X*3-axle*1.8-Z*z,
                                      .028, 'steel', 10)
            # Edge restraint rollers on axes normal to the friction strip.
            for k in (-1, 0, 1):
                pt, n, e = contact(a + k*.39/outer)
                roller = pt + axle*(half+.8)
                drives.tube(roller-.112*n, roller+.112*n, .17, 'rubber', 32)
                drives.tube(roller-.21*n, roller+.21*n, .063, 'steel', 24)
                drives.tube(roller + n*.173, roller+n*.173+axle*.6, .044, 'grey')
            towers.box(support-axle*.41-Z*.81, (1.2, .71, 2.22), 'grey')
            if bank < 0:
                for end in BOTH:
                    # Two drive sets on this face, two opposed tyre pairs in each.
                    pt, n, e = contact(a + end*1.74/outer)
                    plate = pt + axle*(half+1.33)
                    drives.box(plate, (1.95, .264, 1.56), 'red', e, Y)
                    shelf = V((plate.x, plate.y, slab.z))
                    towers.tube(shelf, plate, .242, 'grey', 20)
                    spine = plate + axle*.664 - n*.44
                    drives.box(spine, (1.72,1.32,.224), 'amber', e, Y)
                    upright = V((spine.x, spine.y+.386*side, slab.z))
                    drives.tube(upright, spine+axle*.386, .178, 'red', 20)
                    for j in range(3):
                        v = plate+axle*.168-e*(.632-j*.1)+n*.32
                        drives.tube(v, v+axle*.686, .025, 'steel', 10)
                        drives.tube(v+axle*.686, v+axle*.686-n*.637, .025, 'steel', 10)
                    for index in BOTH:
                        point, tangent_normal, axis = contact(a + (end*1.74+index*.555)/outer)
                        for face in BOTH:
                            wheel = point + axle*(half+.409) + tangent_normal*face*(.46+.132)
                            drives.turn(wheel, axle, ((-.137,.278),(-.138,.379),(-.095,.46),
                                                      (.095,.46),(.138,.379),(.137,.278),
                                                      (.133,.254),(-.133,.254)),
                                        'rubber', 40, hollow=True)
                            drives.tube(wheel-.129*axle, wheel+.138*axle, .257, 'aluminium', 36)
                            drives.tube(wheel-.16*axle, wheel+.72*axle, .119, 'steel', 24)
                            drives.tube(wheel+.257*axle, wheel+.72*axle, .218, 'red', 28)
                            bracket = wheel+.635*axle
                            drives.tube(bracket, plate + face*n*.44, .122, 'red', 24)
                            piston = plate + axle*.174 + face*n*.62
                            drives.tube(piston, piston+axis*index*.69, .078, 'steel')
            else:
                for end in BOTH:
                    point, n, e = contact(a + end*1.19/outer)
                    head = point + axle*(half-.06) - .38*n
                    pickup.box(head, (1.06,.235,.115), 'bronze', e, Y)
                    # Articulated shoe extends over the track to reach the bus bars.
                    swing = head - n*.315
                    rear = swing + axle*1.54
                    pickup.tube(head, swing, .086, 'shroud')
                    pickup.tube(swing, rear, .093, 'grey')
                    pickup.tube(rear, support-axle*.45, .115, 'grey')
                    pickup.box(support+X*1.52*end-Z*.86, (1.24,.88,2.06), 'enamel')
                    for j in range(6):
                        pickup.box(support+X*1.52*end-Z*(.35+j*.061)+axle*.445,
                                   (.84,.014,.023), 'shroud')
    assembly.add('Restraint towers and machine decks', towers)
    assembly.add('Guard rails', railings)
    assembly.add('North hydraulic drives and edge rollers', drives)
    assembly.add('South current collection', pickup)
    return stations


# Axial profile from the rounded river window to the closed landward doors.
# The twin bearing shrouds bound the short central barrel in the cabin reference.
# This is an estimated contour inside the overall envelope specified by SEMER.
SKIN = (
    (-4., .09), (-3.966, .293), (-3.895, .514), (-3.783, .717),
    (-3.648, .917), (-3.48, 1.084), (-3.28, 1.244), (-3.06, 1.39),
    (-2.8, 1.523), (-2.5, 1.642), (-2.21, 1.733), (-1.96, 1.802),
    (-1.72, 1.855), (-1.46, 1.897), (-1.31, 1.919), (-1.05, 1.948),
    (-.73, 1.977), (-.36, 1.992), (0, 1.996), (.36, 1.992), (.73, 1.977),
    (1.05, 1.948), (1.31, 1.919), (1.46, 1.897), (1.72, 1.855),
    (1.96, 1.802), (2.21, 1.733), (2.5, 1.642), (2.8, 1.523),
    (3.06, 1.39), (3.28, 1.244), (3.48, 1.084), (3.648, .917),
    (3.783, .717), (3.895, .514), (3.966, .293), (4., .09)
)
LAMINATE = .0132
RACE_Y = 1.18


def skin_radius(y):
    for (a, ra), (b, rb) in zip(SKIN, SKIN[1:]):
        if a <= y <= b:
            return ra + (rb-ra)*(y-a)/(b-a)
    raise ValueError('Outside cabin profile')


def door_surface(x, z):
    r = sqrt(x*x + z*z)
    for (a, ra), (b, rb) in zip(SKIN, SKIN[1:]):
        if a >= 0 and rb <= r <= ra:
            return V((x, a+(b-a)*(ra-r)/(ra-rb), z))
    return V((x, 4., z))


def pod_shell():
    p = Parts()
    # The lower chassis band meets the floor at a constant world elevation.
    # A shaped row puts material boundaries precisely on that band.
    outside, inside = [], []
    for i, (y, r) in enumerate(SKIN):
        y0, r0 = SKIN[max(0, i-1)]
        y1, r1 = SKIN[min(len(SKIN)-1, i+1)]
        slope = (r1-r0)/(y1-y0)
        dr = LAMINATE/sqrt(1+slope*slope)
        low = min(.79, .84/r)
        split = atan2(sqrt(1-low*low), -low)
        ticks = (0, radians(19), radians(48), radians(83), split, pi)
        angles = []
        for a, b, count in zip(ticks, ticks[1:], (5, 7, 9, 6, 11)):
            angles.extend(a+(b-a)*k/count for k in range(count))
        angles += [pi] + [tau-a for a in reversed(angles[1:])]
        outside.append(p.row(Y*y+radial(a)*r for a in angles))
        inside.append(p.row(Y*(y+slope*dr)+radial(a)*(r-dr) for a in angles))
    n = len(outside[0])
    for i, (y, _) in enumerate(SKIN[:-1]):
        for k in range(n):
            l = (k+1) % n
            j = min(k, n-1-k)
            if 1.05 <= abs((y+SKIN[i+1][0])*.5) <= 1.31:
                material = 'fairing'
            elif j >= 27 and -3.648 <= y < 3.648:
                material = 'fairing'
            elif j < 12 and abs(y) < 1.1:
                material = 'fairing'
            elif j < 5 and -3.06 <= y < 3.48:
                material = 'frit'
            else:
                material = 'glazing'
            for rings, flip in ((outside, False), (inside, True)):
                f = (rings[i][k], rings[i][l], rings[i+1][l], rings[i+1][k])
                p.face(f[::-1] if flip else f, material, True)
    # Close both shells. The end planes face opposite ways on the inner skin.
    p.face(reversed(outside[0]), 'glazing')
    p.face(inside[0], 'glazing')
    p.face(outside[-1], 'glazing')
    p.face(reversed(inside[-1]), 'glazing')
    return p


def pod_trim():
    p = Parts()
    for y in (-3.576, -2.54, 2.54, 3.576):
        r = skin_radius(y)
        p.ring(Y*y, Y, r-.04, r+.019, .043, 'seal', 64)
        for sign in BOTH:
            for angle in (48, 83):
                n = radial(sign*radians(angle))
                v = Y*y+n*r
                p.tube(v, v+n*.034, .052, 'aluminium', 12)
    for sign in BOTH:
        for angle in (48, 83):
            q = radial(radians(angle)*sign)
            for (a, ra), (b, rb) in zip(SKIN, SKIN[1:]):
                p.tube(Y*a + ra*q, Y*b + rb*q, .023, 'seal', 8)
        # Horizontal lower sill, inner perimeter handrail and supports.
        for (a, ra), (b, rb) in zip(SKIN, SKIN[1:]):
            if min(ra, rb) >= .917:
                lo = Y*a + sign*X*sqrt(ra*ra-.84**2)-Z*.84
                hi = Y*b + sign*X*sqrt(rb*rb-.84**2)-Z*.84
                p.tube(lo, hi, .047, 'aluminium', 12)
                if min(ra, rb) >= 1.084:
                    for d, radius, mat in ((.734,.074,'seal'),(.634,.046,'belt')):
                        u0 = Y*a+sign*X*sqrt(ra*ra-d*d) - Z*d
                        u1 = Y*b+sign*X*sqrt(rb*rb-d*d) - Z*d
                        p.tube(u0, u1, radius, mat, 10)
                p.tube(Y*a + sign*X*(ra-.16)+Z*.09,
                       Y*b + sign*X*(rb-.16)+Z*.09, .024, 'steel', 10)
        for y in (-3.06, -2.54, -1.18, 1.18, 2.54, 3.06):
            r = skin_radius(y)
            p.tube(Y*y+sign*X*(r-.16)+Z*.09, Y*y+sign*X*(r-.41)-Z*.922,
                   .022, 'steel', 10)
        # Lower fairing vents on either side of both mounting rings.
        for end in BOTH:
            for j in range(3):
                z = -.956-j*.071
                def vent(y):
                    return V((sign*sqrt(skin_radius(y)**2-z*z), end*y, z))
                for y0, y1 in ((1.48,1.83), (1.83,2.19), (2.25,2.55), (2.55,2.82)):
                    p.tube(vent(y0), vent(y1), .027, 'seal', 8)
        for x in (.66*sign, .022*sign):
            for j in range(20):
                z = -.9+j*.102
                p.tube(door_surface(x,z), door_surface(x,z+.102), .023, 'seal', 8)
        # Strip diffusers face the central bench from the upper edge of the frit.
        for y in (-1.64, 0, 1.64):
            lamp = Y*y+X*sign*.469+Z*(skin_radius(y)-.198)
            p.box(lamp, (.127, .842, .061), 'grey')
            p.box(lamp-Z*.041, (.09,.81,.023), 'cabin')
    for j in range(10):
        x = -.66+.132*j
        p.tube(door_surface(x,1.14), door_surface(x+.132,1.14), .055, 'grey', 12)
    p.box(Y*3.665 - Z*.934, (1.49,.67,.112), 'aluminium')
    p.box(Y*3.994 - Z*.892, (1.41,.011,.031), 'seal')
    p.box(Y*.38 + Z*1.981, (.32, .515, .071), 'fairing')
    p.box(Y*.38 + Z*2.015, (.225, .442, .011), 'shroud')
    # A low opaque floor hides the drive shaft and trim motor in the belly.
    upper, lower = [], []
    for y, r in SKIN:
        if r > .986:
            upper.append(V((sqrt(r*r-.917**2), y, -.88)))
            lower.append(V((sqrt(r*r-1.043**2), y, -1.02)))
    def outline(points):
        return points + [V((-w.x, w.y, w.z)) for w in reversed(points)]
    a = p.row(outline(lower))
    b = p.row(outline(upper))
    p.bridge(a, b, 'fairing', False)
    p.face(reversed(a), 'grey')
    p.face(b, 'deck')
    p.tube(Y*(-RACE_Y)-Z*1.51, Y*RACE_Y-Z*1.51, .095, 'steel', 18)
    p.box(-Z*1.253, (.58, .89, .47), 'shroud')
    for side in BOTH:
        p.box(Y*side*.76-Z*.681, (.533,.223,.408), 'aluminium')
        p.tube(Y*side*(RACE_Y-.16)-Z*1.51, Y*side*(RACE_Y+.16)-Z*1.51, .18, 'steel', 28)
    for j in range(-5, 6):
        p.box(X*(j*.076) - Z*.442, (.069, 2.64 - j*j*.012, .074), 'oak')
    return p


def cradle(outer, width, reach):
    p = Parts()
    span = outer*sin(STEP/2)
    deck = -reach - outer*(1-cos(STEP/2))
    for side in BOTH:
        seat = Y*RACE_Y*side
        # SKF external diameter 3.6 m. Shroud outside, with a separate bright lip.
        p.ring(seat, Y, 1.653, 1.8, .152, 'steel', 72)
        p.ring(seat, Y, 1.79, 2.025, .208, 'enamel', 88)
        for j in BOTH:
            p.ring(seat+.108*j*Y, Y, 1.884, 2.018, .064, 'white', 88)
            p.ring(seat+.148*j*Y, Y, 1.89, 1.995, .033, 'seal', 88)
            p.ring(seat+.132*j*Y, Y, 1.976, 2.036, .024, 'aluminium', 88)
        for j in range(24):
            c = seat + side*Y*.151 + radial(tau*j/24)*1.963
            p.tube(c, c + side*Y*.039, .021, 'aluminium', 6)
        for sign in BOTH:
            # Four separate pads across the two rings, with triangulated legs.
            eye = seat + X*sign*1.22 - Z*1.46
            shoe = X*span*sign + seat + deck*Z
            p.tube(eye, shoe, .131, 'enamel', 20, .108)
            p.tube(eye, X*span*sign + Y*side*(width*.5) + deck*Z,
                   .097, 'enamel', 16)
            p.tube(eye, seat+deck*Z, .073, 'grey')
            p.box(shoe, (.46,.47,.283), 'grey')
            p.tube(eye-Y*.262, eye+Y*.262, .176, 'white', 20)
            p.tube(eye-Y*.301, eye+Y*.301, .091, 'aluminium', 20)
        p.tube(seat-X*span+deck*Z, seat+X*span+deck*Z, .087, 'grey')
    for sign in BOTH:
        c = X*sign*2.28 + Z*(deck+.586)
        p.tube(c-RACE_Y*Y, c+RACE_Y*Y, .068, 'enamel')
    return p


def cage():
    """Optional renewal stand-in. Shape and location require dated confirmation."""
    p = Parts()
    for j in range(10):
        a, b = tau*j/10, tau*(j+1)/10
        p.tube(radial(a)*1.65-Y*RACE_Y, radial(a)*1.65+Y*RACE_Y, .068, 'grey')
        p.tube(radial(a)*1.65-Y*RACE_Y, radial(b)*1.65+Y*RACE_Y, .044, 'grey')
    p.ring(O, Y, 1.565, 1.714, .118, 'grey')
    return p


def capsules(assembly, centre, phase, outer, width, reach, cage_station):
    shell, trim, support = pod_shell(), pod_trim(), cradle(outer, width, reach)
    locations = []
    for j in range(32):
        a = phase+2*j*STEP
        c = centre+radial(a)*(outer+reach)
        locations.append(tuple(c))
        support = assembly.add('Mounting rings', support, c, a).data
        if j == cage_station:
            assembly.add('Temporary renewal cage', cage(), c, a)
        else:
            # Identical linked meshes remain vertical, independently of support roll.
            shell = assembly.add('Curved glazing and belly', shell, c).data
            trim = assembly.add('Empty interior and sash', trim, c).data
    return locations


def shape_beam(material, level):
    """One physical emitter per optical cell. No second source behind it.
    Local X follows the long edge of every fitting. Use a soft elliptical lobe
    as a first approximation of one QLX optic, including foreshortening.
    """
    if not level:
        return
    tree = material.node_tree
    link, new = tree.links.new, tree.nodes.new
    geo = new('ShaderNodeNewGeometry')
    incident = geo.outputs['Incoming']
    local = new('ShaderNodeVectorTransform')
    local.vector_type = 'VECTOR'
    local.convert_from = 'WORLD'
    local.convert_to = 'OBJECT'
    link(incident, local.inputs[0])
    split = new('ShaderNodeSeparateXYZ')
    link(local.outputs[0], split.inputs[0])
    dot = new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    link(incident, dot.inputs[0])
    link(geo.outputs['Normal'], dot.inputs[1])

    def op(name, a, b=0.):
        q = new('ShaderNodeMath')
        q.operation = name
        for k, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                q.inputs[k].default_value = value
            else:
                link(value, q.inputs[k])
        return q.outputs[0]

    cosine, u = dot.outputs['Value'], split.outputs['X']
    v2 = op('SUBTRACT', 1., op('ADD', op('MULTIPLY', cosine, cosine), op('MULTIPLY', u, u)))
    narrow = op('POWER', .0001234098, op('MAXIMUM', v2, 0.))
    wide = op('POWER', op('MAXIMUM', cosine, 0.), 2.28)
    link(op('MULTIPLY', level, op('MULTIPLY', narrow, wide)),
         tree.nodes.get('Principled BSDF').inputs['Emission Strength'])


def luminaires(assembly, centre, phase, outer, width, depth, level):
    # Prototype a complete bay, then link it 64 times with its local optical axes.
    q = Parts()
    shape_beam(assembly.palette['lens'], level)
    top = outer*cos(STEP/2)
    for side in BOTH:
        for units in (2, 3):
            length = .610 if units == 2 else .914
            x = (-.94 if units == 2 else .77)*side
            lower = Y*side*.44 + Z*(outer-depth-.052)
            upper = Y*side*(width/2-.35) + Z*(top-.45)
            focus = Y*side*(width/2) + Z*top if units == 2 else Z*(outer-depth)
            foot = lower if units == 2 else upper
            origin = foot + X*x
            n = (focus-foot).normalized()
            v = n.cross(X)
            q.box(origin, (length, .071, .069), 'aluminium', X, v)
            for k in range(units):
                pane = origin + X*length*((k+.5)/units-.5) + n*.035
                u1, v1 = X*(length/units-.012)/2, v*.022
                q.face(q.row(pane+w for w in (-u1-v1, u1-v1, u1+v1, -u1+v1)), 'lens')
            for sign in BOTH:
                edge = origin+v*(sign*.033)+n*.049
                q.box(edge, (length, .004, .042), 'grey', X, v)
                bracket = origin + X*sign*(length/2-.083)
                dx = bracket.x
                if units == 2:
                    support = Z*(outer-depth-abs(dx)*tan(STEP/2)) + X*dx
                else:
                    support = Z*top + Y*side*(width/2) + X*dx
                q.tube(bracket - n*.019, support, .019, 'grey', 8)
    for j in range(64):
        q = assembly.add('Four fixed rim luminaires', q, centre, phase + STEP*j).data


def build(*, origin=(0., 0., 0.), heading_deg=0., phase_deg=0., hub_z=70.,
          rim_radius=60., truss_width=8., truss_depth=5., capsule_reach=2.964,
          member_diameters=(.405, .526, .255), hub_width=8., spindle_length=25.,
          saddle_y=7.6, pin_z=10.4, foot_span=20., lean_deg=65., anchor_y=71.,
          base_z=5., station_deg=24., spoke_layout='alternate', cage_station=None,
          rim_colour='F8FAFF', rim_level=115., cabin_colour='E8F6FF',
          cabin_level=.85, collection=None):
    """Append one independent static assembly and return a JSON-ready record.

    All dimensions in metres. Phase describes station zero clockwise from the
    crown as seen from the river. Heading is a right-handed rotation about Z.
    Only the luminaire lenses and cabin diffusers can emit. Both levels are
    scene-linear strengths. Set both to zero for passive material inspection.
    """
    gpu = verified()
    if spoke_layout not in ('alternate', 'paired'):
        raise ValueError('Choose alternate or paired spokes')
    if cage_station is not None and (type(cage_station) is not int or not 0 <= cage_station < 32):
        raise ValueError('cage_station must be None or a zero-based station index')
    if not (0 < lean_deg < 90 and hub_z > pin_z > base_z+1.2 and
            hub_width/2+.6 < saddle_y < spindle_length-hub_width/2-4.4 and
            min(rim_level, cabin_level) >= 0 and len(member_diameters) == 3 and
            min(*member_diameters, capsule_reach, truss_width, truss_depth,
                rim_radius-truss_depth, station_deg) > 0):
        raise ValueError('Invalid structural dimensions or negative light level')
    palette = finishes(cabin_colour, cabin_level, rim_colour, rim_level)
    container = bpy.context.scene.collection if collection is None else collection
    assembly = Assembly(origin, heading_deg, palette, container)
    centre = hub_z*Z
    phase = radians(phase_deg)
    outer_nodes = phase - STEP/2
    frame = centrework(assembly, hub_z, hub_width, spindle_length, saddle_y,
                       pin_z, foot_span, lean_deg, anchor_y, base_z)
    rim(assembly, centre, outer_nodes, rim_radius, truss_width, truss_depth,
        member_diameters, hub_width, spoke_layout)
    stations = machinery(assembly, centre, outer_nodes, rim_radius, truss_width,
                         base_z, station_deg)
    pods = capsules(assembly, centre, phase, rim_radius, truss_width, capsule_reach,
                    cage_station)
    luminaires(assembly, centre, phase, rim_radius, truss_width, truss_depth, rim_level)
    return dict(
        study='London Eye / isolated fixed assembly / H01', gpu=gpu, units='m',
        root=assembly.root.name, collection=assembly.collection.name,
        source_record='lab/landmarks/hungerford/Wheel.md',
        axes_local=['upstream / County Hall', 'landward / Jubilee Gardens', 'up'],
        origin_world=tuple(origin), heading_deg=heading_deg, hub_local=tuple(centre),
        hub_world=tuple(V(origin)+centre), phase_deg=phase_deg,
        structure=dict(
            published_height=135., nominal_diameter=120., outer_chord_radius=rim_radius,
            inner_chord_radius=rim_radius-truss_depth, axial_chord_spacing=truss_width,
            depth=truss_depth, straight_bays=64, diameters_outer_inner_web=tuple(member_diameters),
            damper_housings=64, main_spokes=64, spoke_diameter=.070, layout=spoke_layout,
            opposed_cables_per_face=8, hub_width=hub_width, spindle_length=spindle_length,
            saddle_y=saddle_y, foot_pin_z=pin_z, foot_pin_span=foot_span, base_z=base_z,
            backstays=6, anchor_y=anchor_y, **frame),
        drive=dict(contacts_local=stations, from_nadir_deg=station_deg,
                   hydraulic_tyres=16, drive='north / -X', current='south / +X'),
        capsules=dict(stations=32, glazed=32-int(cage_station is not None),
                      temporary_cage_index=cage_station, centres_local=pods,
                      outward_offset=capsule_reach, nominal_envelope=(8., 4.),
                      bearing_od=3.6, bearing_spacing=2*RACE_Y, laminate=LAMINATE,
                      ring_outer_radius=2.036, nominal_crown=hub_z+rim_radius+capsule_reach+2.036,
                      nominal_sill=hub_z-rim_radius-capsule_reach-.88),
        light=dict(rim_linear_rgb=rgb(rim_colour), rim_level=rim_level,
                   cabin_linear_rgb=rgb(cabin_colour), cabin_level=cabin_level,
                   fixtures_610mm=128, fixtures_914mm=128, one_foot_cells=640,
                   mode='steady mesh emission only'),
        mesh_data_polygons=assembly.meshes, object_count=len(assembly.collection.objects),
        assumptions=[
            'Datum, station phase and chord reference are provisional. No geographic fit.',
            'Arm taper, steel sections, hub envelope, sockets, tie anchors and tower stations estimated.',
            'Suspension indexing, drive contact hardware and truss topology require reference checks.',
            'Cabin contours, framing, fitout, renewal state and orientation inferred.',
            'Emitter mounting, beam response, colours and levels are bench settings.',
            'No photometric or dimensional survey, clearance result or photographic decision.'
        ])
