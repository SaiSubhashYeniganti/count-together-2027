"""A domestic, open lamp matrix in the bay. Private London 129 opt-in.

Call test() in a fresh process after studio.init, or upgrade() just after
soundings.test() and before studio.animate. Nothing runs at import time.
All physical dimensions below are metres. inourroom's parent has a scale
other than one, so lengths measured on the prop are converted once.
"""
from dataclasses import dataclass
from math import cos, pi, sin, tau
import bpy
from mathutils import Vector
import studio as st


@dataclass
class Cell:
    center: Vector
    radius: float
    # A missing material means the lamp is present but off.
    five: object = None
    six: object = None


@dataclass
class Drop:
    cord: object
    lower: Vector
    anchor: Vector
    shoe: object
    ferrule: object
    eye: object
    loop: object
    feed: object
    terminal: object


@dataclass
class Rig:
    root: object
    cells: list
    displays: tuple
    rails: tuple
    straps: object
    drops: list
    fixtures: list


# Scale on radius, distance back from the 129 luminous centre, intensity.
# The dodecagonal face now rolls down into a deeper socket. The raised
# lip hides grazing paths. The back closes before the vertical flex.
PROFILE = (
    (.445, .000000, 1.38),
    (.719, .000049, 1.16),
    (.927, .000143, .77),
    (1.00, .000211, .34),
    (1.044, -.000218, 0.),
    (1.093, -.000231, 0.),
    (1.143, -.000129, 0.),
    (1.143, .000359, 0.),
    (.950, .000778, 0.),
    (.734, .001060, 0.),
    (.722, .001198, 0.),
)
N = 12
FRONT = 3
CORD_RADIUS = .001124
EYE_MAJOR = .00287
EYE_MINOR = .00053
LOOP_RADIUS = .00059
BRAID_RADIUS = .001098  # 22 micrometres of nominal compression at the bearing
CEILING = 2.693 - .127 / 2.
FIELD = "frosted diffuser"


def read_129():
    """Recover actual masks, cell centres, radii, circuit shaders and motion.

    This reads physical model coordinates, never a picture or a mask derived
    from the projection. One source of truth for the existing pulse and count.
    """
    objects = bpy.data.objects
    g = objects['New Year in the parlour']
    dark = objects['Milk glass']
    masks = (objects['Milk glass.001'], objects['Milk glass.002'])
    if (len(g.children) != 19 or 'Closed cups' not in objects or
            [len(o.data.polygons) for o in (dark, *masks)] != [345, 156, 169]):
        raise RuntimeError('Expected a fresh reach02 scene with the 129 cups')
    cells = []
    for o in (dark, *masks):
        if o.parent != g:
            raise RuntimeError('Unrecognised counter hierarchy')
        for p in o.data.polygons:
            if len(p.vertices) != N:
                raise RuntimeError('Unexpected face on 129 counter')
            a, c = (o.data.vertices[p.vertices[i]].co.copy() for i in (0, N//2))
            center = (a+c)*.5
            r = (a-c).length*.5
            if o == dark:
                # inourroom places the wax plate this far behind the emitter,
                # in unscaled model units.
                center.y -= .00038
                cells.append(Cell(center, r))
                continue
            cell = min(cells, key=lambda item: (item.center-center).length_squared)
            if (cell.center-center).length > 1e-7 or abs(cell.radius-r) > 1e-7:
                raise RuntimeError('A 129 luminous cell has no corresponding socket')
            prop = 'five' if o == masks[0] else 'six'
            if getattr(cell, prop) is not None:
                raise RuntimeError('Duplicate original circuit at a cell')
            setattr(cell, prop, o.data.materials[p.material_index])
            # Preserve the luminous plane exactly at the centre of the lens.
            cell.center = center
    return g, cells, masks


def _light(mat):
    """Keep the original emission node and its live strength callback."""
    graph = mat.node_tree
    add = graph.nodes.new
    connect = graph.links.new
    emitter = next(n for n in graph.nodes if n.type == 'EMISSION')
    colour = tuple(emitter.inputs[0].default_value)
    a = add('ShaderNodeAttribute')
    a.attribute_type = 'GEOMETRY'
    a.attribute_name = FIELD
    scale = add('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    scale.inputs[0].default_value = colour[:3]
    connect(a.outputs['Fac'], scale.inputs['Scale'])
    connect(scale.outputs['Vector'], emitter.inputs['Color'])
    lens = graph.nodes['Principled BSDF']
    lens.inputs['Base Color'].default_value = st.ink('493B31')
    lens.inputs['Roughness'].default_value = .351
    lens.inputs['Coat Weight'].default_value = .105
    both = add('ShaderNodeAddShader')
    connect(lens.outputs[0], both.inputs[0])
    connect(emitter.outputs[0], both.inputs[1])
    connect(both.outputs[0], graph.nodes['Material Output'].inputs['Surface'])
    # Closed, outward wound caps. Direct sampling for actual local returns.
    # The shader still uses the original animated strength, colour and phase.
    mat.cycles.emission_sampling = 'FRONT'


def _normalization():
    # Integrate a piecewise linear vertex attribute on the actual triangles,
    # in orthographic frontal projection. Each annulus is two triangles per
    # sector. The constant dodecagon area factor cancels with the original.
    norm = PROFILE[0][0]**2 * PROFILE[0][2]
    for (a, _, u), (b, _, v) in zip(PROFILE[:FRONT], PROFILE[1:FRONT+1]):
        norm += (b-a) * (a*(2*u+v) + b*(u+2*v))/3.
    return 1. / norm


def _sockets(g, cells, masks):
    # Both count states reference ONE mesh. Only the per-object material
    # bindings differ. Existing 129 hide_render flags remain mutually exclusive.
    for o in masks:
        for m in o.data.materials:
            _light(m)
    dark = st.pbr('Unpowered opal lens', '493B31', .351, coat=.105)
    gasket = st.pbr('Graphite lip', '342F2B', .39, .25)
    bezel = st.pbr('Stamped flange', 'B49B7D', .34, .67)
    can = st.pbr('Pressed casing', '3C3432', .397, .425)
    vertices, faces, index, pairs, gains = [], [], [], [], []
    k = 1. / g.scale.x
    norm = _normalization()

    def face(points, material):
        pair = material if isinstance(material, tuple) else (material, material)
        if pair not in pairs:
            pairs.append(pair)
        faces.append(points)
        index.append(pairs.index(pair))

    for cell in cells:
        m = (cell.five or dark, cell.six or dark)
        sections = []
        for radius, y, gain in PROFILE:
            sections.append(list(range(len(vertices), len(vertices)+N)))
            for i in range(N):
                a = tau*i/N
                r = radius*cell.radius
                vertices.append(cell.center+Vector((r*cos(a), y*k, r*sin(a))))
                gains.append(norm*gain)
        face(sections[0], m)
        for h, (u, v) in enumerate(zip(sections, sections[1:])):
            for i in range(N):
                # Front looks along -local Y. This winding also leaves
                # the rear cap and all the recessed walls outward-facing.
                quad = (u[i-1], v[i-1], v[i], u[i])
                if h < FRONT:
                    face(quad[:3], m)
                    face((quad[0], quad[2], quad[3]), m)
                else:
                    face(quad, gasket if h == FRONT else bezel if h in (4,5) else can)
        face(list(reversed(sections[-1])), can)

    data = bpy.data.meshes.new('345 closed opal sockets')
    data.from_pydata(vertices, [], faces)
    for left, _ in pairs:
        data.materials.append(left)
    data.polygons.foreach_set('material_index', index)
    attr = data.attributes.new(FIELD, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', gains)
    data.update()
    for side, o in enumerate(masks):
        previous = o.data
        o.data = data
        for slot, pair in zip(o.material_slots, pairs):
            slot.link = 'OBJECT'
            slot.material = pair[side]
        if previous.users == 0:
            bpy.data.meshes.remove(previous)
    # The grey lens objects must receive ordinary scene light even when off.
    # All visibility flags and the original camera and power programme survive.
    return data


def _strip(g, cells, rails):
    """Thin insulated flex down every column, with the solder side at +Y."""
    k = 1. / g.scale.x
    # Rows need clearance in front of both turned edges. Preserve the actual
    # wood and inlay, shift each pair by the minimum equal amount.
    # Same seating for the original 129 cup in the supports-only comparison.
    span = max(abs(c.center.z) + 1.178*c.radius for c in cells)
    inside = span + .00063*k
    for rail in rails:
        half = abs(rail.data.vertices[0].co.z)
        target = (inside + half) * (1 if rail.location.z > 0 else -1)
        inlay = next(o for o in g.children if o.name.startswith('Inside cord')
                     and o.location.z*target > 0)
        inlay.location.z += target - rail.location.z
        rail.location.z = target
    dark = st.pbr('Brown flexible circuit', '322B24', .5, .175)
    edge = st.pbr('Tinned termination', '968670', .39, .59)
    vertices, faces, assignments = [], [], []

    def trace(points, half, material):
        start = len(vertices)
        w, t = half
        for p in points:
            for x, y in ((-w,-t), (w,-t), (w,t), (-w,t)):
                vertices.append(p + Vector((k*x, k*y, 0.)))
        faces.append((start+3, start+2, start+1, start))
        for j in range(len(points)-1):
            a = start + 4*j
            for i in range(4):
                b, c = a+i, a+(i+1)%4
                faces.append((b,c,c+4,b+4))
        a = len(vertices)-4
        faces.append((a,a+1,a+2,a+3))
        assignments.extend([material]*(4*(len(points)-1)+2))

    for i in range(15):
        row = cells[23*i:23*(i+1)]
        if any(a.center.z >= b.center.z for a,b in zip(row, row[1:])):
            raise RuntimeError('Cannot route a non-monotone lamp strip')
        mid = [c.center + Vector((0., k*.001302, 0.)) for c in row]
        a, b = mid[0].copy(), mid[-1].copy()
        a.z, b.z = -inside - .00135*k, inside + .00135*k
        trace([a, *mid, b], (.000473, .000166), 0)
        for sign, terminal in ((-1, a), (1, b)):
            j, h = terminal.copy(), terminal.copy()
            j.z, h.z = sorted((sign*(inside-.00048*k), sign*(inside+.00061*k)))
            trace([j, h], (.000825, .000397), 1)

    obj = st.mesh('Fifteen flex tails', vertices, faces, [dark, edge], parent=g)
    obj.data.polygons.foreach_set('material_index', assignments)
    return obj


def _drop_mesh(label, braid, seam):
    # Cabled thread described with a very shallow moving rib. Keep the
    # silhouette quiet at a distance. The long axis has unit length before
    # its two endpoints are set. There is no animated texture.
    count, steps = 16, 372
    vertices, faces, index = [], [], []
    for j in range(steps+1):
        t = j/steps
        for i in range(count):
            u = tau*i/count
            a = u + tau*29*t
            r = CORD_RADIUS*(.982+.018*cos(4.*u))
            vertices.append((r*cos(a),r*sin(a),t))
        if j:
            p, q = (j-1)*count, j*count
            for i in range(count):
                a = (i+1)%count
                faces.append((p+i,p+a,q+a,q+i))
                index.append(1 if i in (4, 12) else 0)
    faces += [tuple(reversed(range(count))), tuple(range(steps*count,(steps+1)*count))]
    obj = st.mesh('Twisted drop '+label, vertices, faces, [braid,seam], smooth=True)
    obj.data.polygons.foreach_set('material_index', index+[0,0])
    obj.rotation_mode = 'QUATERNION'
    st.moving(obj)
    return obj


def _suspend(g, upper):
    k = 1. / g.scale.x
    top = upper.location.z + abs(upper.data.vertices[0].co.z)
    brass = st.pbr('Burnished eye', 'A77B4C', .317, .664, coat=.133)
    sleeve = st.pbr('Pressed antique brass', '826346', .37, .588)
    braid = st.pbr('Woven power cord', '442626', .604, sheen=.224)
    thread = st.pbr('Warm linen thread', '956846', .563, sheen=.18)
    shoe_mat = st.pbr('Ceiling clamp', '4D4035', .448, .26)
    # 129 has a ceiling slab and a solid header close to the right drop.
    # Use fixed clamps on the underside. Do not rotate them with the count.
    home = g.parent.location
    insulation = st.pbr('Cable jacket', '2D2121', .50, .068)
    drops = []
    for label, x in (('west', -.02243), ('east', .02719)):
        cen = Vector((x*k, 0., top+.00380*k))
        # rigid seating of the eye pin in the wooden edge
        st.cylinder('Threaded pin '+label, (x*k,0.,top-.00006*k),
                    .00084*k, .00250*k, brass, g, n=20, rounding=.00010*k)
        eye = st.torus('Fixed eye '+label, cen, EYE_MAJOR*k, EYE_MINOR*k,
                       brass, g, (pi/2.,0.,0.), 40, 12)
        # The cord bight goes through the opening. Its semicircle bears
        # against the inner surface of the top of the brass ring.
        def pt(y, z):
            return cen + Vector((0., y*k, z*k))
        curve = [pt(-.00069,.00782), pt(-BRAID_RADIUS,.00458)]
        for i in range(25):
            angle = pi + i*pi/24.
            curve.append(pt(BRAID_RADIUS*cos(angle), EYE_MAJOR+BRAID_RADIUS*sin(angle)))
        curve.extend((pt(BRAID_RADIUS,.00458),pt(.00069,.00782)))
        loop = st.line('Bight '+label, curve, LOOP_RADIUS*k, braid, g, res=3)
        ferrule = st.cylinder('Crimp '+label, pt(0.,.00855), .001555*k,
                              .00451*k, sleeve, g, n=24, rounding=.000242*k)
        # A conductor continues from the back of each ferrule into the
        # upper bus. The crimp takes strain separately from the eye and
        # flexible lead. Neither the eye nor the textile braid is a contact.
        tail = [pt(y, z) for y, z in (
            (.00120, .00918), (.00245, .00868), (.00344, .00797),
            (.00401, .00687), (.00422, .00548), (.00419, .00328),
            (.00381, .00053), (.00355, -.00158), (.00353, -.00351))]
        feed = st.line('Insulated tail '+label, tail, .000384*k, insulation, g, res=2)
        terminal = st.cylinder('Grommet '+label, pt(.00353,-.00370),
                               .000884*k,.00146*k, sleeve,g,n=20,rounding=.00014*k)
        lower = pt(0., .01026)
        pivot = home + g.matrix_basis @ lower
        shoe = st.block('Twist lock '+label, (pivot.x,pivot.y,CEILING-.00594),
                        (.0125,.0125,.012), shoe_mat, .0016)
        anchor = Vector((pivot.x, pivot.y, CEILING-.01095))
        cord = _drop_mesh(label, braid, thread)
        drops.append(Drop(cord, lower, anchor, shoe, ferrule, eye, loop, feed, terminal))

    @st.tick
    def tension(f):
        transform = g.parent.matrix_basis @ g.matrix_basis
        for line in drops:
            start = transform @ line.lower
            d = line.anchor - start
            line.cord.location = start
            line.cord.rotation_quaternion = Vector((0.,0.,1.)).rotation_difference(d)
            line.cord.scale.z = d.length
    tension(96)
    return drops


def upgrade(*, optics=True):
    """Fit the existing timber, retain the original object motion and cues.

    With optics=False swap only the supports and flex in a 129 test.
    Original opaque backs and luminous surfaces then survive unchanged.
    """
    bpy.context.view_layer.update()
    g, cells, masks = read_129()
    rails = tuple(sorted((o for o in g.children if o.name.startswith('Outside rim')),
                         key=lambda o: o.location.z))
    if len(rails) != 2:
        raise RuntimeError('Expected the two 129 rails')
    retired = {'The socket backs', 'Red twist', 'Carrying eye', 'Return knot'}
    if optics:
        retired.update({'Closed cups', 'Milk glass'})
    for o in tuple(g.children):
        if o.name.split('.')[0] in retired and o not in masks:
            bpy.data.objects.remove(o, do_unlink=True)
    if optics:
        _sockets(g, cells, masks)
    straps = _strip(g, cells, rails)
    drops = _suspend(g, rails[-1])
    bpy.context.view_layer.update()
    fixtures = list(g.children) + [o for d in drops for o in (d.shoe, d.cord)]
    return Rig(g, cells, masks, rails, straps, drops, fixtures)


def test():
    import soundings
    soundings.test()
    return upgrade()


def supports():
    import soundings
    soundings.test()
    return upgrade(optics=False)
