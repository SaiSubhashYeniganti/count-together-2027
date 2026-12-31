"""A static Constellation Ball optical cell. See Cells04.md for assumptions.

Build once per size and steady light setting, then instance the returned
Mesh. The mounting point is at the origin, +Z faces out. Units are metres.
"""
from guard99 import GPU

from math import cos, isfinite, pi, sin, sqrt, tau
from operator import index

import bpy


DIAMETERS = (.0381, .0762, .1016)
SHELL_RADIUS = 1.835
TOP = .070
COLLARS = (.006, .004, .004)
_TIPS = (.0560, .0690, TOP)
_THICK = (.0086, .0105, .0110)
_SOURCE_Z = (.024, .027, .027)
_SOURCE_R = (.0120, .0255, .0330)
_STEPS = (96, 144, 192)
_BODY, _SEAT, _RING, _LAMP, _DISC, _SIDE = range(6)
_INNER, _SHOULDER, _MID, _OUTER = range(6, 10)
_GROUND, _COVER, _FROST = range(10, 13)
# Fractional radii on one planar diffuser. All boundaries are concentric
# regular polygons at the same phase, giving exactly these area ratios.
_ZONE = (.29, .46, .75, 1.)


def _drives(stack, drive):
    if stack == 'broad':
        return (drive,) * 4
    if stack != 'core':
        raise ValueError("Use stack='broad' or 'core'")
    # Piecewise constant radiant exitance. Keep the shoulder, two annuli
    # and central source coplanar to avoid changing the accepted cone.
    weights = (1., .355, .11, .035)
    area = [outer**2-inner**2 for inner, outer in zip((0.,)+_ZONE, _ZONE)]
    mean = sum(a*w for a, w in zip(area, weights))
    return tuple(drive*w/mean for w in weights)


def _solid(name, colour, metal, rough, emission=None):
    mat = bpy.data.materials.new('Cell 05 | ' + name)
    mat.use_nodes = True
    mat.diffuse_color = (*colour, 1.)
    surface = mat.node_tree.nodes.get('Principled BSDF')
    surface.inputs['Base Color'].default_value = (*colour, 1.)
    surface.inputs['Metallic'].default_value = metal
    surface.inputs['Roughness'].default_value = rough
    if emission is not None:
        rgb, gain = emission
        surface.inputs['Emission Color'].default_value = (*rgb, 1.)
        surface.inputs['Emission Strength'].default_value = gain
        # Skip direct-light sampling of a recessed source behind glass.
        # Paths through either optical surface still reach the source.
        if hasattr(mat, 'cycles'):
            mat.cycles.emission_sampling = 'NONE'
    return mat


def _dielectric(name, ior, roughness):
    mat = bpy.data.materials.new('Cell 05 | ' + name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    glass = tree.nodes.new('ShaderNodeBsdfGlass')
    glass.inputs['Color'].default_value = (1., 1., 1., 1.)
    glass.inputs['IOR'].default_value = ior
    glass.inputs['Roughness'].default_value = roughness
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location.x = 300
    tree.links.new(glass.outputs[0], output.inputs['Surface'])
    return mat


def _window(wall):
    # The opal option integrates scattering once across the finite slab.
    # The double option retains both original scattering interfaces.
    mat = _solid('translucent side', (.70, .74, .77), 0., .32)
    tree = mat.node_tree
    coating = tree.nodes.get('Principled BSDF')
    film = tree.nodes.new('ShaderNodeBsdfTranslucent')
    film.inputs['Color'].default_value = (.87, .89, .91, 1.)
    film.location = (-320, -280)
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .49 if wall == 'double' else .60
    mix.location = (40, 0)
    output = tree.nodes.get('Material Output')
    output.location = (300, 0)
    link = tree.links.new
    link(coating.outputs[0], mix.inputs[1])
    link(film.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output.inputs['Surface'])
    return mat


def _inner_skin():
    # The outer wall represents the scatter and reflection of the complete
    # opal sheet. This second geometric boundary adds no second attenuation.
    mat = bpy.data.materials.new('Cell 05 | inside of opal sheet')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    layer = tree.nodes.new('ShaderNodeBsdfTransparent')
    layer.inputs['Color'].default_value = (1., 1., 1., 1.)
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    out.location.x = 300
    tree.links.new(layer.outputs[0], out.inputs['Surface'])
    return mat


class _Section:
    """Sweep a section from the rear centre towards the front centre."""

    def __init__(self, steps):
        self.steps = steps
        self.verts = []
        self.faces = []
        self.materials = []
        self.smooth = []
        self.loop = None

    def vertex(self, r, a, z):
        self.verts.append((r*cos(a), r*sin(a), z))
        return len(self.verts) - 1

    def face(self, vertices, material, smooth=False):
        self.faces.append(vertices)
        self.materials.append(material)
        self.smooth.append(smooth)

    def ring(self, radius, z, material, *, radial=None, relief=None, angles=None, smooth=False):
        # All loops run counter-clockwise viewed from +Z. The first cap
        # faces -Z. The winding also handles the inside of the light cup.
        n = self.steps
        b = len(self.verts)
        for i in range(n):
            height = z if relief is None else z + relief[i]
            width = radius if radial is None else radius + radial[i]
            self.vertex(width, tau*i/n if angles is None else angles[i], height)
        if self.loop is None:
            self.face(tuple(reversed(range(b, b+n))), material)
        else:
            self.bridge(self.loop, b, material, smooth)
        self.loop = b

    def bridge(self, a, b, material, smooth):
        for i in range(self.steps):
            j = (i+1) % self.steps
            self.face((a+i, a+j, b+j, b+i), material, smooth)

    def close(self, material):
        self.face(tuple(range(self.loop, self.loop+self.steps)), material)
        self.loop = None


def _sag(radius):
    return sqrt(SHELL_RADIUS**2 - radius**2) - SHELL_RADIUS


def _claws(section, tier, r, seat, front):
    """Pairs of polished fingers turn over the glass edge at a V notch."""
    count = (4, 5, 5)[tier]
    tip = _TIPS[tier]
    rise = front - seat
    # Each row sets the inner and outer curves in section, then the two
    # distances from the centre of the fork to the edges of one finger.
    rows = (
        (.00050, seat+.00009, .00263, seat,            .00002, .00672),
        (.00044, seat+.00055, .00289, seat+.00052,    .00003, .00642),
        (.00038, seat+.18*rise, .00299, seat+.18*rise,.00005, .00585),
        (.00035, seat+.28*rise, .00302, seat+.28*rise,.00088, .00570),
        (.00032, seat+.70*rise, .00289, seat+.70*rise,.00172, .00621),
        (.00021, front-.00195,.00257, front-.00138,   .00194, .00639),
        (-.00055, front-.00067,.00168, front+.00068,  .00225, .00667),
        (-.00152, front-.00011,.00016, tip-.00021,    .00245, .00669),
        (-.00214, front,       -.00181, tip,           .00253, .00662),
        (-.00315, front+.00010,-.00320, tip-.00008,   .00273, .00645),
        (-.00355, front+.00037,-.00361, tip-.00044,   .00305, .00612))
    # Straight sides separated by small polished bevels.
    octagon = ((.16, 0.), (.84, 0.), (1., .11), (1., .89),
               (.84, 1.), (.16, 1.), (0., .89), (0., .11))
    for k in range(count):
        angle = tau*k/count
        for sign in (-1, 1):
            previous = None
            for ri, zi, ro, zo, a, b in rows:
                left, right = (a, b) if sign == 1 else (-b, -a)
                loop = []
                for f, g in octagon:
                    offset = left + (right-left)*g
                    loop.append(section.vertex(r+ri+(ro-ri)*f,
                                               angle+offset/r, zi+(zo-zi)*f))
                if previous is None:
                    section.face(tuple(reversed(loop)), _RING)
                else:
                    for i in range(8):
                        j = (i+1) % 8
                        section.face((previous[i], previous[j], loop[j], loop[i]), _RING)
                previous = loop
            section.face(tuple(loop), _RING)


def _small_foot(section, r, lower):
    # The small variant has three exposed fixing ears and a finely fluted
    # translucent band. Use a separate, closed dark insert on each ear.
    ring = section.ring
    ears = [.00460*(.5+.5*cos(3*tau*i/section.steps))**6
            for i in range(section.steps)]
    ring(r+.0009, _sag(r+.0009), _BODY)
    ring(r+.0014, .0002, _BODY, radial=ears)
    ring(r+.0014, .0026, _BODY, radial=ears)
    ring(r+.0011, .00295, _BODY, radial=ears)
    ring(r+.00065, .00295, _BODY)
    ring(r+.00065, lower-.00925, _SIDE, smooth=True)
    ring(r+.00245, lower-.00875, _SIDE)
    ribs = [.0005*(i % 2) for i in range(section.steps)]
    ring(r+.00255, lower-.00842, _SIDE, radial=ribs)
    ring(r+.00255, lower-.00065, _SIDE, radial=ribs)
    for k in range(3):
        a = k*tau/3
        x, y = (r+.00324)*cos(a), (r+.00324)*sin(a)
        start = len(section.verts)
        for z, rad in ((.00293, .00104), (.00316, .00127), (.00323, .00103)):
            for i in range(16):
                theta = tau*i/16
                section.verts.append((x+rad*cos(theta), y+rad*sin(theta), z))
        section.face(tuple(reversed(range(start, start+16))), _SEAT)
        for j in (start, start+16):
            for i in range(16):
                u = (i+1) % 16
                section.face((j+i, j+u, j+16+u, j+16+i), _SEAT)
        section.face(tuple(range(start+32, start+48)), _SEAT)


def _housing(section, tier, r, base, front, wall):
    """Central puck on the floor of a tall opal cup with a metal crown."""
    small = tier == 0
    outer = r + (.00305 if small else .004)
    lamp = _SOURCE_Z[tier]
    aperture = _SOURCE_R[tier]
    lower = base - .0101
    seat = base + .00055
    ring = section.ring
    ring(.0049, -.006, _SEAT)
    ring(.0056, -.0054, _SEAT)
    ring(.0056, _sag(.0056), _SEAT)
    if small:
        _small_foot(section, r, lower)
    else:
        ring(outer-.00145, _sag(outer-.00145), _BODY)
        ring(outer-.00050, .00018, _BODY)
        ring(outer, .00102, _SIDE)
        ring(outer, lower-.00065, _SIDE, smooth=True)
    ring(outer-.00052, lower-.00019, _SIDE)
    ring(outer-.00052, lower+.00012, _SEAT)
    ring(outer-.00012, lower+.00047, _RING)
    ring(outer, lower+.00110, _RING)
    ring(outer, base-.00140, _RING, smooth=True)
    ring(r+.00303, base+.00021, _RING)
    ring(r+.00274, seat, _RING)
    ring(r+.00045, seat, _RING)
    ring(r+.00024, base+.00020, _RING)
    ring(r+.00024, base-.00028, _SEAT)
    ring(r-.00112, base, _SEAT)
    ring(r-.00162, base-.00045, _SEAT)
    ring(r-.00162, base-.00186, _BODY)
    ring(r+.00102, base-.00262, _BODY)
    ring(r+.00102, lower+.00050, _BODY)
    # Open cavity around the central light engine in the supplier section.
    inner = r-.00045 if small else r+.00180
    cavity = _SIDE if wall == 'double' else _INNER
    ring(inner, lower-.00021, cavity)
    ring(inner, .00455, cavity, smooth=True)
    ring(inner-.00055, .00395, _BODY)
    ring(aperture+.00275, .00395, _BODY)
    ring(aperture+.00275, lamp-.00125, _BODY, smooth=True)
    ring(aperture+.00195, lamp+.00030, _BODY)
    ring(aperture+.00047, lamp+.00030, _BODY)
    ring(aperture, lamp, _SEAT)
    ring(aperture * _ZONE[2], lamp, _OUTER)
    ring(aperture * _ZONE[1], lamp, _MID)
    ring(aperture * _ZONE[0], lamp, _SHOULDER)
    section.close(_LAMP)
    _claws(section, tier, r, seat, front)


def _cover(section, tier):
    """Closed, air-spaced spreader sitting on the central source rim.

    A clear skirt supports a plano-concave window. The effective emitting
    surface below it, its area and the surrounding air annulus stay fixed.
    """
    lamp = _SOURCE_Z[tier]
    a = _SOURCE_R[tier]
    back = lamp + (.0055, .0105, .0135)[tier]
    centre = back + (.0010, .00135, .0015)[tier]
    sag = (.00135, .00260, .00340)[tier]
    foot = lamp + .00033
    ring = section.ring
    # From the flat underside, descend inside the skirt, turn under its
    # foot and return up the outside. Keep clear of the lamp's shoulder.
    ring(a+.00038, back, _COVER)
    ring(a+.00060, back-.00022, _COVER)
    ring(a+.00060, foot, _COVER, smooth=True)
    ring(a+.00161, foot, _COVER)
    ring(a+.00161, centre+sag-.00026, _COVER, smooth=True)
    ring(a+.00132, centre+sag, _COVER)
    ring(a+.00015, centre+sag, _COVER)
    # The concave exit surface makes a negative lens. Surface scattering
    # happens only on this side. The central closure is a small flat.
    for i in range(16, 0, -1):
        t = i/16.
        ring(a*t, centre+sag*t*t, _FROST, smooth=i < 16)
    section.close(_FROST)


# A short eased root joins two long, almost planar flanks. Cross sections
# are taken across the wheel path. The mesh therefore follows every groove
# instead of sampling a narrow cutter on an unrelated polar lattice.
_CUT = ((-1., 0.), (-.92, .069), (-.16, .905), (-.046, .994),
        (0., 1.), (.046, .994), (.16, .905), (.92, .069), (1., 0.))


def _channel(section, r, base, centre, half, depth):
    """One complete, closed grind. Ordered radial loops, land at each edge."""
    for q, rise in _CUT:
        section.ring(0., base, _DISC,
                     radial=[r*(c+q*h) for c, h in zip(centre, half)],
                     relief=[rise*d for d in depth], smooth=q > -1.)


def _rosette(section, r, base, count, phase, radius, span, width, depth):
    """Two meeting arcs enclose a polished petal in each sector.

    The groove becomes shallow where the petals meet. The small residual
    width and separation keep the rings distinct even at zero relief.
    """
    profile = []
    for i in range(section.steps):
        a = abs(2.*((count*i/section.steps + phase + .5) % 1.) - 1.)
        profile.append(1.-a**1.36)
    half = [width*(.19+.81*s) for s in profile]
    heights = [depth*s**1.35 for s in profile]
    for side in (-1., 1.):
        centre = [radius+side*(width*.23+span*s) for s in profile]
        _channel(section, r, base, centre, half, heights)


def _large(section, r, base):
    # The large installed rosette has bright, offset tiers and a broad
    # transparent rim. Leave a small clear centre above the LED.
    _rosette(section, r, base, 8, 0., .207, .079, .043, .00079)
    _rosette(section, r, base, 8, .5, .485, .080, .047, .00126)
    _rosette(section, r, base, 8, 0., .789, .092, .050, .00152)


def _fans(section, r, base, count, start, end, sweep, depths, steps):
    """Repeated longitudinal flutes swept around the axis of the cutter.

    Vary angular phase with radius while keeping the same vertices on each
    flute from start to finish. Twist dies out at the polished outer land.
    """
    n = section.steps
    lanes = count*len(depths)
    pitch = n//lanes
    profile = []
    for i in range(n):
        x = abs(2.*((i % pitch)/pitch) - 1.)
        height = 1.-x**1.25 if x < 1. else 0.
        profile.append(height*depths[(i//pitch) % len(depths)])
    for j in range(steps+1):
        t = j/steps
        angle = -sweep*2.2*t*(1.-t)
        u = start + t*(end-start)
        # A tapered entry and exit keep longitudinal slopes off the flats.
        lift = sin(pi*t)**1.24 if 0 < j < steps else 0.
        section.ring(r*u, base, _DISC, smooth=j > 0,
                     relief=[lift*d for d in profile],
                     angles=[tau*i/n+angle for i in range(n)])


def _medium(section, r, base):
    _rosette(section, r, base, 6, 0., .174, .053, .037, .00050)
    _fans(section, r, base, 6, .301, .913, .584,
          (.00128, .00067, .00103), 26)


def _small(section, r, base):
    _rosette(section, r, base, 8, 0., .245, .064, .049, .00040)
    _fans(section, r, base, 8, .410, .864, .095, (.00078,), 15)


def _love(section, r, base):
    # Four bowed grinds in each of six sectors on the separate loose
    # pattern. Their analytic paths stay nested all the way to the rim.
    _rosette(section, r, base, 6, .5, .162, .065, .033, .00058)
    path = []
    for i in range(section.steps):
        x = 2.*((6*i/section.steps+.5) % 1.)-1.
        path.append((.131*x*x-.009*x, 1.-x**4))
    for centre, depth in ((.342, .00114), (.481, .00138),
                          (.620, .00145), (.759, .00118)):
        _channel(section, r, base,
                 [centre+c for c, t in path],
                 [.054*(.32+.68*t) for c, t in path],
                 [depth*t**1.3 for c, t in path])


class _Grinds:
    """Record ordered cutter loops so either side can receive the same cuts."""
    def __init__(self, steps):
        self.steps = steps
        self.rows = []

    def ring(self, radius, z, material, *, radial=None, relief=None, angles=None, smooth=False):
        self.rows.append((radius, z, radial, relief, angles, smooth))

    def apply(self, section, z, outer, satin):
        # Every bridge takes the attributes of the later loop in the
        # original cutter path. Reverse both the order and relief on +Z.
        order = range(len(self.rows))
        previous = False
        for i in reversed(order) if outer else order:
            radius, offset, radial, relief, angles, flank = self.rows[i]
            smooth = previous if outer else flank
            previous = flank
            material = _GROUND if satin and smooth else _DISC
            if outer:
                offset = -offset
                relief = [-d for d in relief]
            section.ring(radius, z+offset, material, radial=radial,
                         relief=relief, angles=angles, smooth=smooth)


def _disc(section, tier, r, base, front, glass, cut, face, polish):
    outer = face == 'outer'
    satin = polish == 'satin'
    if glass:
        grinds = _Grinds(section.steps)
        profile = _love if cut == 'love' else (_small, _medium, _large)[tier]
        profile(grinds, r, 0.)
        if not outer:
            grinds.apply(section, base, False, satin)
        section.ring(r-.00184, base, _DISC)
    # Retain the clear cylindrical edge and the two stepped bevels.
    side = _DISC if glass else _SEAT
    section.ring(r-.00070, base, side)
    section.ring(r-.00016, base+.00042, side)
    section.ring(r, base+.00086, side)
    section.ring(r, front-.00193, side, smooth=True)
    section.ring(r-.00049, front-.00100, side)
    section.ring(r-.00127, front-.00038, side)
    section.ring(r-.00214, front, side)
    if glass and outer:
        grinds.apply(section, front, True, satin)
    section.close(_DISC)


def create(tier, *, colour=(.22, .40, 1.), drive=1., glass=True, cut='mounted',
           wall='opal', stack='broad', face='outer', polish='satin', cup='spread'):
    """Return a reusable mesh for tier 0, 1 or 2. Coordinates in metres.

    wall='double' retains the old sidewall response. stack='core' trades
    broad even output for a concentrated centre at the same source flux.
    The optional 'love' pattern applies only to tier 2. The blank in the
    glass=False control retains uniform nominal drive on its exposed face.
    face='rear', polish='clear', cup='plain' restore the 03 construction.
    """
    if isinstance(tier, bool):
        raise ValueError('tier must be an integer in 0, 1, 2')
    tier = index(tier)
    if tier not in (0, 1, 2):
        raise ValueError('tier must be an integer in 0, 1, 2')
    if cut != 'mounted' and not (cut == 'love' and tier == 2):
        raise ValueError("Use 'mounted' for any tier or 'love' for tier 2")
    if wall not in ('opal', 'double'):
        raise ValueError("Use wall='opal' or 'double'")
    if face not in ('rear', 'outer'):
        raise ValueError("Use face='rear' or 'outer'")
    if polish not in ('clear', 'satin'):
        raise ValueError("Use polish='clear' or 'satin'")
    if cup not in ('plain', 'spread'):
        raise ValueError("Use cup='plain' or 'spread'")
    colour = tuple(map(float, colour))
    drive = float(drive)
    if len(colour) != 3 or any(not isfinite(v) or v < 0. for v in (*colour, drive)):
        raise ValueError('Expected three finite nonnegative RGB values and drive')
    array=stack in ('chips','coupled')
    gains=_drives('broad' if array else stack, drive)
    r = DIAMETERS[tier] / 2
    front = _TIPS[tier] - .00132
    base = front - _THICK[tier]
    section = _Section(_STEPS[tier])
    _housing(section, tier, r, base, front, wall)
    if array:
        layers=(1,2,3)[tier]
        factor=.36 if stack=='coupled' else .102
        pitch=_SOURCE_R[tier]/(layers+.46)
        radius=pitch*(.223 if stack=='coupled' else .307)
        count=0
        for row in range(-layers,layers+1):
            for col in range(-layers,layers+1):
                if max(abs(row),abs(col),abs(row+col))>layers:continue
                x,y=pitch*(col+.5*row),pitch*row*sqrt(.75)
                assert sqrt(x*x+y*y)+radius<_SOURCE_R[tier]*.995
                face=[]
                for j in range(16):
                    angle=tau*j/16
                    face.append(len(section.verts))
                    section.verts.append((x+radius*cos(angle),y+radius*sin(angle),_SOURCE_Z[tier]+.00017))
                section.face(tuple(face),13)
                count+=1
        assert count==(7,19,37)[tier]
        share=(count*16*radius**2*sin(tau/16))/(section.steps*_SOURCE_R[tier]**2*sin(tau/section.steps))
        gain_full=(1.-factor*(1.-share))/share
        gains=(drive*factor,)*4
    if cup == 'spread':
        _cover(section, tier)
    _disc(section, tier, r, base, front, glass, cut, face, polish)
    kind = cut if glass else 'flat control'
    name = f'Cell 05 | {DIAMETERS[tier]*1000:g} mm | {kind} | {wall} | {stack}'
    mesh = bpy.data.meshes.new(f'{name} | {face}/{polish}/{cup}')
    mesh.from_pydata(section.verts, [], section.faces)

    def diffuser(name, power):
        return _solid(name, (.62, .63, .64), 0., .49, (colour, power))

    source = diffuser('puck centre', gains[0])
    surround = [diffuser('puck annulus '+str(i), gains[i]) for i in range(1, 4)]
    for material in (
            _solid('holder', (.585, .601, .638), .05, .33),
            _solid('seat', (.045, .050, .060), .34, .41),
            _solid('metallised setting', (.66, .69, .73), .97, .135),
            source,
            _dielectric('clear crystal', 1.55, .021) if glass else diffuser('flat control', drive),
            _window(wall), _inner_skin(), *surround):
        mesh.materials.append(material)
    if (glass and polish == 'satin') or cup == 'spread':
        mesh.materials.append(_dielectric('ground flanks', 1.55, .095))
    if cup == 'spread':
        mesh.materials.append(_dielectric('clear spreader', 1.49, .018))
        mesh.materials.append(_dielectric('frosted exit', 1.49, .435))
    if array:
        while len(mesh.materials)<13:mesh.materials.append(source)
        mesh.materials.append(diffuser('cluster',drive*gain_full))
        mesh['cluster']=[float(count),share,gain_full,factor]
    mesh.polygons.foreach_set('material_index', section.materials)
    mesh.polygons.foreach_set('use_smooth', section.smooth)
    mesh.update()
    return mesh
