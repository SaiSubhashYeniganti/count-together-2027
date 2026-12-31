"""Stationary London Eye fixture study. Mounts and optical surfaces only.

Use the verified Voyager bench, with hungerford and arrival on sys.path.
See Beam02.md for controls, source tables, assumptions and scope.
"""
from guard99 import verified, sha
from math import cos, sin, radians, degrees, pi, tan, isfinite
import bpy
import wheel


# Philips Color Kinetics, 2013 QLX sheets, p. 2. One-foot, RGB, candela.
# Each row is a polar angle off axis. Columns are azimuths 0 to 90 by 22.5.
# C0 is treated as transverse to the housing. A plane has no edge-on area.
POLAR = (0, 5, 15, 25, 35, 45, 55, 65, 75, 85, 90)
OPTICS = {
    '10x60': (408, (10.8, 71.4), (
        (1376,)*5, (749,822,1041,1280,1371), (88,107,184,585,1313),
        (14,19,49,203,1116), (5,7,14,82,721), (3,3,6,28,278),
        (2,2,3,10,64), (1,2,2,4,19), (1,1,1,2,6), (0,0,1,0,1), (0,)*5)),
    '30x60': (396, (29.2, 74.8), (
        (579,)*5, (537,542,556,569,574), (278,306,385,488,539),
        (79,97,175,341,459), (21,26,55,179,328), (11,11,17,68,172),
        (8,7,8,22,63), (5,5,5,8,19), (2,2,2,3,5), (1,)*5, (0,)*5)),
    '60x30': (411, (71.9, 29.6), (
        (609,)*5, (606,599,585,571,565), (565,512,406,325,298),
        (474,353,187,108,88), (321,180,61,29,23), (154,66,20,12,11),
        (51,22,9,7,7), (13,8,5,4,4), (4,3,2,2,2), (2,1,1,0,0), (0,)*5)),
}
K = 177.83  # Cycles IES convention, lm per radiometric W for assumed D65
RIM, CABIN = 'F8FAFF', 'E8F6FF'  # H01 neutral bench tints


def _luma(colour):
    return sum(c*w for c, w in zip(wheel.rgb(colour), (.2126, .7152, .0722)))


def _integral(table):
    """Integral of the piecewise bilinear intensity over the front hemisphere."""
    # Azimuth mean for four mirrored quadrants. Exact polar integral of each
    # linear segment multiplied by sin(theta), including the solid-angle term.
    mean = [(row[0]+2*sum(row[1:-1])+row[-1])/8 for row in table]
    angles = tuple(map(radians, POLAR))
    total = 0.
    for a, b, x, y in zip(angles, angles[1:], mean, mean[1:]):
        total += x*cos(a) - y*cos(b) + (y-x)*(sin(b)-sin(a))/(b-a)
    return 2*pi*total


def _surface(mat):
    """Make a one-sided source on the original diffuse and glossy surface."""
    tree = mat.node_tree
    mat.cycles.emission_sampling = 'FRONT'
    geo = tree.nodes.new('ShaderNodeNewGeometry')
    power = tree.nodes.get('Principled BSDF').inputs['Emission Strength']

    def op(kind, a, b=0.):
        node = tree.nodes.new('ShaderNodeMath')
        node.operation = kind
        for i, arg in enumerate((a, b)):
            if isinstance(arg, (int, float)):
                node.inputs[i].default_value = arg
            else:
                tree.links.new(arg, node.inputs[i])
        return node.outputs[0]

    front = op('SUBTRACT', 1., geo.outputs['Backfacing'])
    return tree, geo, op, front, power


def _distribution(mat, table, level):
    """Set angular radiance on one physical aperture, with no proxy light."""
    tree, geo, op, front, power = _surface(mat)
    link, new = tree.links.new, tree.nodes.new
    incoming = geo.outputs['Incoming']
    normal = geo.outputs['True Normal']
    tangent = new('ShaderNodeVectorTransform')
    tangent.vector_type = 'VECTOR'
    tangent.convert_from = 'OBJECT'
    tangent.convert_to = 'WORLD'
    tangent.inputs[0].default_value = (1., 0., 0.)
    along = tangent.outputs[0]
    cross = new('ShaderNodeVectorMath')
    cross.operation = 'CROSS_PRODUCT'
    link(normal, cross.inputs[0])
    link(along, cross.inputs[1])

    def component(axis):
        node = new('ShaderNodeVectorMath')
        node.operation = 'DOT_PRODUCT'
        link(incoming, node.inputs[0])
        link(axis, node.inputs[1])
        return node.outputs['Value']

    cosine = op('MINIMUM', 1., op('MAXIMUM', 0., component(normal)))
    polar = op('MULTIPLY', 2/pi, op('ARCCOSINE', cosine))
    u = op('ABSOLUTE', component(along))
    v = op('ABSOLUTE', component(cross.outputs['Vector']))
    azimuth = op('MULTIPLY', 8/pi, op('ARCTAN2', u, v))
    peak = table[0][0]
    total = 0.
    for k in range(5):
        node = new('ShaderNodeValToRGB')
        node.label = 'QLX C%g' % (k*22.5)
        ramp = node.color_ramp
        ramp.interpolation = 'LINEAR'
        for angle, row in zip(POLAR, table):
            if angle == 0:
                element = ramp.elements[0]
            elif angle == 90:
                element = ramp.elements[-1]
            else:
                element = ramp.elements.new(angle/90)
            element.color = (row[k]/peak,)*3 + (1.,)
        link(polar, node.inputs['Fac'])
        distance = op('ABSOLUTE', op('SUBTRACT', azimuth, k))
        weight = op('MAXIMUM', 0., op('SUBTRACT', 1., distance))
        total = op('ADD', total, op('MULTIPLY', weight, node.outputs['Color']))
    # Candela describes intensity. Cycles already projects each emitter's
    # physical area onto the outgoing direction, so undo that cosine once.
    strength = op('DIVIDE', op('MULTIPLY', level, total), op('MAXIMUM', .0001, cosine))
    link(op('MULTIPLY', front, strength), power)


def _linked(collection, title, count):
    meshes = [o.data for o in collection.objects if o.name.startswith('Eye | '+title)]
    if len(meshes) != count or len({m.name for m in meshes}) != 1:
        raise RuntimeError('Unexpected linked H01 geometry for '+title)
    return meshes[0]


def _slot(mesh, title):
    (index,) = [i for i, m in enumerate(mesh.materials) if m.name.startswith('Eye | '+title)]
    return index


def _mounts(mesh, shape, toe, drop):
    """Pivot only the four housings in the linked bay. Keep root contacts fixed."""
    X, Y, Z = wheel.X, wheel.Y, wheel.Z
    half = shape['axial_chord_spacing']/2
    top = shape['outer_chord_radius']*cos(wheel.STEP/2)
    inside = shape['inner_chord_radius']
    placements = []
    # Same order, axes and parts as H01 luminaires(). Preserve its faces and
    # slots. A moved pivot requires a changed bracket length and orientation.
    q = wheel.Parts()
    for side in wheel.BOTH:
        outer = Y*side*half + Z*top
        inner = Z*inside
        for count, length, x in ((2, .610, -.94*side), (3, .914, .77*side)):
            lower = count == 2
            base = (inner + Y*side*.44 - Z*.052 if lower
                    else outer - Y*side*.35 - Z*.45)
            opposite, near = (outer, inner) if lower else (inner, outer)
            old_axis = (opposite-base).normalized()
            pivot = base - old_axis*.019
            if not lower:
                pivot -= drop*Z
            aim = opposite.lerp(near, toe)
            n = (aim-pivot).normalized()
            v = n.cross(X)
            origin = pivot + X*x + n*.019
            placements.append(dict(feet=count, side=side, pivot=tuple(pivot+X*x),
                                   axis=tuple(n), target_plane_point=tuple(aim+X*x),
                                   turn_deg=degrees(old_axis.angle(n))))
            q.box(origin, (length, .071, .069), 'aluminium', X, v)
            for k in range(count):
                pane = origin + X*length*((k+.5)/count-.5) + n*.035
                u1, v1 = X*(length/count-.012)/2, v*.022
                q.face(q.row(pane+w for w in (-u1-v1, u1-v1, u1+v1, -u1+v1)), 'lens')
            for sign in wheel.BOTH:
                edge = origin + v*(sign*.033) + n*.049
                q.box(edge, (length, .004, .042), 'grey', X, v)
                dx = x + sign*(length/2-.083)
                support = inner-Z*abs(dx)*tan(wheel.STEP/2) if lower else outer
                q.tube(pivot+X*dx, support+X*dx, .019, 'grey', 8)
    if (len(mesh.vertices) != len(q.vertices) or len(mesh.polygons) != len(q.faces)
            or any(tuple(p.vertices) != f for p, f in zip(mesh.polygons, q.faces))):
        raise RuntimeError('H01 fitting topology changed. Check pivots before proceeding.')
    if toe or drop:
        mesh.vertices.foreach_set('co', [c for xyz in q.vertices for c in xyz])
        mesh.update()
    return placements


def _rim(mesh, optic, drive):
    if optic == 'h01':
        return dict(optic=optic, original_strength=115.*drive)
    lumens, widths, table = OPTICS[optic]
    raw = _integral(table)
    cd = table[0][0]*lumens*drive/raw
    index = _slot(mesh, 'QLX optic')
    old = mesh.materials[index]
    panes = [p for p in mesh.polygons if p.material_index == index]
    cells = []
    for count, length in ((2, .610), (3, .914)):
        area = .044*(length/count-.012)
        # In H01 the two-foot units sit on the inner chord and the three-foot
        # units sit by the outer rails. Their tangent offsets have opposite signs.
        selection = [p for p in panes if (p.center.x*p.center.y < 0) == (count == 2)]
        if len(selection) != count*2 or any(abs(p.area-area) > 1e-5 for p in selection):
            raise RuntimeError('Unexpected QLX pane layout or dimensions')
        level = cd/(area*K*_luma(RIM))
        if drive:
            mat = old.copy()
            mat.name = 'Eye | QLX '+optic+' '+str(count)+' ft'
            _distribution(mat, table, level)
            target = len(mesh.materials)
            mesh.materials.append(mat)
            for p in selection:
                p.material_index = target
        cells.append(dict(housing_m=length, pane_m2=area, axial_mesh_strength=level))
    mesh.update()
    return dict(optic=optic, drive=drive, measured_spreads_deg_vertical_horizontal=widths,
                published_cd_per_foot=table[0][0], published_lm_per_foot=lumens,
                integrated_table_lm_per_foot=raw, intensity_scale=lumens*drive/raw,
                axial_cd_per_foot=cd, before_shield_lm=lumens*drive*640, cells=cells)


def _cabin(mesh, lumens):
    if lumens is None:
        return dict(mode='H01 all diffuser faces', original_strength=.85)
    index = _slot(mesh, 'Cabin diffuser')
    plates = [p for p in mesh.polygons if p.material_index == index and p.normal.z < -.999]
    area = sum(p.area for p in plates)
    if len(plates) != 6 or abs(area - 6*.09*.81) > 1e-5:
        raise RuntimeError('Unexpected cabin diffuser layout or area')
    strength = lumens/(K*pi*area*_luma(CABIN))
    if lumens:
        mat = mesh.materials[index].copy()
        mat.name = 'Eye | Downward cabin diffuser'
        tree, _, op, front, power = _surface(mat)
        tree.links.new(op('MULTIPLY', front, strength), power)
        target = len(mesh.materials)
        mesh.materials.append(mat)
        for p in plates:
            p.material_index = target
        mesh.update()
    return dict(mode='six downward Lambertian apertures', estimated_lm_per_capsule=lumens,
                active_area_m2_per_capsule=area, mesh_strength=strength)


def build(*, optic='10x60', rim_drive=1., toe=.35, drop_m=.55, cabin_lm=900., **geometry):
    """Append one isolated H01 wheel with a steady, neutral optical test rig.

    Exact H01 settings use optic='h01', toe=0, drop_m=0, cabin_lm=None.
    Other optics use a fraction of rated flux. toe is the fraction from the
    opposite chord toward the near chord. drop_m is additional inward travel
    of the outer fitting's pivot. Only wheels made by this call are touched.
    """
    gpu = verified()
    if optic not in (*OPTICS, 'h01') or not (0 <= rim_drive <= 1 and
            0 <= toe <= .5 and 0 <= drop_m <= .75):
        raise ValueError('Check QLX type, drive, pivot drop and aiming fraction')
    if cabin_lm is not None and (not isfinite(cabin_lm) or cabin_lm < 0):
        raise ValueError('Expected nonnegative cabin lumens or None for H01')
    report = wheel.build(rim_colour=RIM, cabin_colour=CABIN,
                         rim_level=115.*rim_drive if optic == 'h01' else 0.,
                         cabin_level=.85 if cabin_lm is None else 0., **geometry)
    if gpu != report['gpu']:
        raise RuntimeError('Voyager worker changed. Pause and notify owner.')
    collection = bpy.data.collections[report['collection']]
    fixtures = _linked(collection, 'Four fixed rim luminaires', 64)
    trim = _linked(collection, 'Empty interior and sash', report['capsules']['glazed'])
    positions = _mounts(fixtures, report['structure'], toe, drop_m)
    rig = _rim(fixtures, optic, rim_drive)
    cabin = _cabin(trim, cabin_lm)
    report['study'] = 'London Eye / H01 fixed assembly / Beam02'
    report['source_record'] = 'lab/landmarks/hungerford/Beam02.md'
    report['source_hashes'] = dict(beam02=sha(__file__), wheel=sha(wheel.__file__))
    light = report['light']
    light.pop('rim_level')
    light.pop('cabin_level')
    light.update(mode='stationary mesh emission only', efficacy_lm_per_w=K, rim=rig,
                 cabin=cabin, toe=toe, outer_pivot_drop_m=drop_m, bay_local=positions)
    report['assumptions'].append(
        'QLX optics, hinge positions, shielding and cabin output are hypotheses. '
        'No additional hub or support lighting. No surveyed photometric or clearance result.')
    return report
