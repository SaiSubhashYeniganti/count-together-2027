"""One static mast section and the through-bore of the Constellation Ball.

Metres, origin at the Ball centre, Z up. See Carriage.md before using the
dimensions. The actual lifting gear is outside the scope of this section.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'arrival'))
from guard99 import verified

from math import ceil, cos, isfinite, pi, sin, sqrt, tau
import bpy


_MAST, _STEEL, _BAFFLE, _GUIDE, _LEAD, _WRAP, _BIND = range(7)


def _finish(name, rgb, metal, roughness, coat=0.):
    mat = bpy.data.materials.new('Mast | ' + name)
    mat.diffuse_color = (*rgb, 1.)
    mat.use_nodes = True
    sockets = mat.node_tree.nodes.get('Principled BSDF').inputs
    sockets['Base Color'].default_value = (*rgb, 1.)
    sockets['Metallic'].default_value = metal
    sockets['Roughness'].default_value = roughness
    sockets['Coat Weight'].default_value = coat
    sockets['Coat Roughness'].default_value = .28
    return mat


def _palette():
    silver = _finish('Pale grey coating', (.46, .47, .466), .46, .38, .18)
    tree = silver.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    # A small variation in the finish along the length of the tube. All
    # broad highlights, the shadow underneath and any spill come from outside.
    tex = tree.nodes.new('ShaderNodeTexCoord')
    scale = tree.nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (12., 12., 1.6)
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 1.
    grain.inputs['Detail'].default_value = 3.
    colour = tree.nodes.new('ShaderNodeValToRGB')
    colour.color_ramp.elements[0].color = (.417, .427, .422, 1.)
    colour.color_ramp.elements[1].color = (.503, .513, .510, 1.)
    rough = tree.nodes.new('ShaderNodeMath')
    rough.operation = 'MULTIPLY_ADD'
    rough.inputs[1].default_value = .115
    rough.inputs[2].default_value = .325
    for node, xy in ((tex, (-1280, 0)), (scale, (-1080, 0)), (grain, (-860, 0)),
                     (colour, (-610, 180)), (rough, (-590, -130))):
        node.location = xy
    link = tree.links.new
    link(tex.outputs['Object'], scale.inputs[0])
    link(scale.outputs[0], grain.inputs['Vector'])
    link(grain.outputs['Fac'], colour.inputs[0])
    link(grain.outputs['Fac'], rough.inputs[0])
    link(colour.outputs[0], bsdf.inputs['Base Color'])
    link(rough.outputs[0], bsdf.inputs['Roughness'])
    return (
        silver,
        _finish('Inside tube', (.130, .139, .144), .71, .51),
        _finish('Charcoal return', (.014, .016, .019), .27, .49),
        _finish('Bore liner', (.022, .024, .026), .12, .53),
        _finish('Flexible jacket', (.009, .009, .011), 0., .55),
        _finish('Blue sleeve', (.013, .034, .089), 0., .45),
        _finish('Binding', (.004, .005, .006), 0., .38),
    )


class _Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []
        self.groups = {}

    def loop(self, points):
        start = len(self.vertices)
        self.vertices.extend(points)
        return range(start, len(self.vertices))

    def face(self, points, slot):
        self.faces.append(tuple(points))
        self.slots.append(slot)

    def join(self, a, b, slot):
        for i in range(len(a)):
            self.face((a[i-1], a[i], b[i], b[i-1]), slot)

    def section(self, profile, angles):
        """Closed radial section, each row identifies its outgoing finish."""
        loops = []
        for radius, z, slot in profile:
            radii = (radius(a) for a in angles) if callable(radius) else [radius] * len(angles)
            ring = self.loop((r*cos(a), r*sin(a), z) for a, r in zip(angles, radii))
            loops.append((ring, slot))
        for i in range(len(loops)):
            previous, slot = loops[i-1]
            self.join(previous, loops[i][0], slot)

    def group(self, name):
        start = sum(len(g) for g in self.groups.values())
        self.groups[name] = range(start, len(self.vertices))

    def link(self):
        data = bpy.data.meshes.new('Mast | section through poles')
        data.from_pydata(self.vertices, [], self.faces)
        for mat in _palette():
            data.materials.append(mat)
        data.polygons.foreach_set('material_index', self.slots)
        data.polygons.foreach_set('use_smooth', [len(f) == 4 for f in self.faces])
        data.update()
        obj = bpy.data.objects.new('Constellation | mast and bore', data)
        bpy.context.scene.collection.objects.link(obj)
        for name, indices in self.groups.items():
            obj.vertex_groups.new(name=name).add(list(indices), 1., 'REPLACE')
        return obj


def _tube(mesh, radius, end, angles, seam):
    # A shallow axial crease, with closely spaced edges confined to the fold.
    def skin(a):
        return radius - .00085 * max(0., 1. - abs(a - seam) / .005)

    mesh.section([
        (radius-.016, -end, _STEEL), (radius-.002, -end, _MAST),
        (skin, -end+.002, _MAST), (skin, -end+.005, _MAST),
        (skin, end-.005, _MAST), (skin, end-.002, _MAST),
        (radius-.002, end, _STEEL), (radius-.016, end, _STEEL),
        (radius-.018, end-.002, _STEEL), (radius-.018, end-.005, _STEEL),
        (radius-.018, -end+.005, _STEEL), (radius-.018, -end+.002, _STEEL),
    ], angles)
    mesh.group('Hollow mast')


def _bore(mesh, s, o, h, k, angles):
    # Local clearance at -X for the sheathed bundle. Only the bottom has
    # this throat. The broad underside folds into it without a separate rim.
    def relieved(clearance, pocket):
        def radius(angle):
            arc = abs(angle-pi) * (s + .062*k)
            f = max(0., min(1., (.084*k - arc) / (.028*k)))
            return s + k*(clearance + (pocket-clearance)*f*f*(3.-2.*f))
        return radius

    # Upper and lower seats touch the tube along two concealed lines.
    # Keep the bearing surfaces inside the opening, well back from the lips.
    seat = [
        (.016, .127), (.016, .143), (.006, .151), (.002, .161),
        (.000, .178), (.002, .195), (.006, .205), (.016, .214),
        (.119, .214), (.126, .220), (.128, .235),
    ]
    mesh.section([
        # Lower return, then the back of the underskirt.
        (relieved(.015, .115), -h+.041, _BAFFLE),
        (relieved(.016, .116), -h+.034, _BAFFLE),
        (relieved(.022, .122), -h+.030, _BAFFLE),
        (s+.132*k, -h+.012, _BAFFLE),
        (o-.012*k, -h+.004, _BAFFLE),
        (o-.004*k, -h+.001, _BAFFLE),
        (o, -h, _BAFFLE),
        (o, -h+.012, _STEEL),
        (o-.014*k, -h+.017, _STEEL),
        (s+.150*k, -h+.030, _STEEL),
        (s+.142*k, -h+.039, _STEEL),
        (s+.142*k, -h+.050, _STEEL),
        # Outer wall behind the shell and narrow return at the upper pole.
        (s+.142*k, h-.091, _STEEL),
        (s+.147*k, h-.079, _STEEL),
        (o-.018*k, h-.066, _STEEL),
        (o-.013*k, h-.022, _STEEL),
        (o, h-.013, _BAFFLE),
        (o, h, _BAFFLE),
        (o-.006*k, h-.002, _BAFFLE),
        (o-.017*k, h-.014, _BAFFLE),
        (o-.024*k, h-.049, _BAFFLE),
        (o-.030*k, h-.055, _BAFFLE),
        (s+.025*k, h-.071, _BAFFLE),
        (s+.017*k, h-.078, _BAFFLE),
        (s+.016*k, h-.086, _GUIDE),
        # Inner wall. Its entire length is open along the mast.
        *((s+r*k, h-z, _GUIDE) for r, z in seat),
        *((s+r*k, -h+z, _GUIDE) for r, z in reversed(seat)),
        (s+.014*k, -h+.116, _GUIDE),
        (relieved(.020, .113), -h+.116, _GUIDE),
        (relieved(.016, .115), -h+.108, _GUIDE),
    ], angles)
    mesh.group('Pole returns and liner')


def _bundle(mesh, s, h, end, k):
    # Stations are distances downwards from the lower cut. The upper end
    # seats on the underside of the internal land. Radii include the jacket.
    stations = [
        (-.116, .036, _LEAD), (-.100, .036, _LEAD),
        (-.065, .043, _BIND), (.019, .043, _BIND),
        (.030, .040, _LEAD), (.131, .037, _LEAD),
        (.231, .037, _BIND), (.238, .040, _BIND),
        (.272, .040, _WRAP), (.281, .038, _WRAP),
        (.433, .038, _BIND), (.439, .040, _BIND),
        (.458, .040, _WRAP), (.463, .038, _WRAP),
        (.679, .038, _WRAP), (.684, .036, _LEAD),
    ]
    stop = end - h
    d = 1.30
    while d < stop:
        stations.extend(((d, .036, _BIND), (d+.005, .038, _BIND),
                         (d+.032, .038, _BIND), (d+.037, .036, _LEAD)))
        d += 1.11 + .095*sin(2.3*d)
    stations.append((max(stop, stations[-1][0])+.01, .036, _LEAD))
    angles = [tau*i/48 for i in range(48)]

    def ring(distance, radius):
        # The loose run moves a little away from the pole below the boot.
        u = max(0., distance-.105)
        x = -s - k*(.062 + .008*(1.-cos(3.7*u)) + .003*sin(9.1*u))
        y = k*(.013*sin(2.9*u) - .006*sin(5.7*u))
        z = -h - distance
        return mesh.loop((x+radius*k*cos(a), y+radius*k*sin(a), z) for a in angles)

    last = ring(*stations[0][:2])
    mesh.face(last, _LEAD)
    for (a, r, slot), (b, q, _) in zip(stations, stations[1:]):
        if a >= stop:
            break
        n = ceil((min(stop, b)-a)/.055)
        for j in range(1, n+1):
            t = a + (min(stop, b)-a)*j/n
            current = ring(t, r+(q-r)*(t-a)/(b-a))
            mesh.join(current, last, slot)
            last = current
    mesh.face(reversed(last), _LEAD)
    mesh.group('Lower sheathed run')


def build(shaft_radius=.425, opening_radius=.630, outer_radius=1.905,
          shell_radius=1.835, length=12.):
    """Link one static mesh at the origin. Return JSON-safe study metadata."""
    gpu = verified()
    if not all(map(isfinite, (shaft_radius, opening_radius, outer_radius, shell_radius, length))):
        raise ValueError('Nonfinite mast section dimensions')
    if not (.018 < shaft_radius < opening_radius < shell_radius < outer_radius < length/2):
        raise ValueError('Check the tube, polar cut, shell, glass and section length in metres')
    h = sqrt(shell_radius**2 - opening_radius**2)
    if h <= .235:
        raise ValueError('The two concealed guide seats need more axial room')
    k = min(1., (opening_radius-shaft_radius)/.205)
    seam = 266*tau/384
    angles = sorted([i*tau/384 for i in range(384)] +
                    [seam+a for a in (-.008, -.005, .005, .008)])
    mesh = _Mesh()
    _tube(mesh, shaft_radius, length/2, angles, seam)
    _bore(mesh, shaft_radius, opening_radius, h, k, angles)
    _bundle(mesh, shaft_radius, h, length/2, k)
    obj = mesh.link()
    return dict(
        study='Constellation Ball | mast section 01', gpu=gpu, units='m',
        root=obj.name, object=obj.name, origin=[0., 0., 0.], up='+Z',
        shaft_radius=shaft_radius, opening_radius=opening_radius,
        shell_radius=shell_radius, outer_radius=outer_radius, length=length,
        pole_cut_z_m=[-h, h], guide_contact_z_m=[-h+.178, h-.178],
        cable_side='-X below only', radial_detail_scale=k,
        groups=list(mesh.groups), faces=len(mesh.faces),
        source_record='lab/landmarks/square/Carriage.md',
        assumptions=['Shaft width, finish, shell section and cable path inferred.',
                     'Hidden seats represent contact only. No claim of mechanical equivalence.'])
