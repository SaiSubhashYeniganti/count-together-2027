"""A static Constellation Ball optical cell. See Cells02.md for assumptions.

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


def _solid(name, colour, metal, rough, emission=None):
    mat = bpy.data.materials.new('Cell 02 | ' + name)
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


def _crystal():
    mat = bpy.data.materials.new('Cell 02 | clear crystal')
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    glass = tree.nodes.new('ShaderNodeBsdfGlass')
    glass.inputs['Color'].default_value = (1., 1., 1., 1.)
    glass.inputs['IOR'].default_value = 1.55
    glass.inputs['Roughness'].default_value = .021
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    output.location.x = 300
    tree.links.new(glass.outputs[0], output.inputs['Surface'])
    return mat


def _window():
    # Two scattering interfaces enclose the panel wall. Its light comes
    # from the cup or the surroundings. There is no emitter on the side.
    mat = _solid('translucent side', (.70, .74, .77), 0., .32)
    tree = mat.node_tree
    coating = tree.nodes.get('Principled BSDF')
    film = tree.nodes.new('ShaderNodeBsdfTranslucent')
    film.inputs['Color'].default_value = (.87, .89, .91, 1.)
    film.location = (-320, -280)
    mix = tree.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .49
    mix.location = (40, 0)
    output = tree.nodes.get('Material Output')
    output.location = (300, 0)
    link = tree.links.new
    link(coating.outputs[0], mix.inputs[1])
    link(film.outputs[0], mix.inputs[2])
    link(mix.outputs[0], output.inputs['Surface'])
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

    def ring(self, radius, z, material, *, radial=None, relief=None, smooth=False):
        # All loops run counter-clockwise viewed from +Z. The first cap
        # faces -Z. The winding also handles the inside of the light cup.
        n = self.steps
        b = len(self.verts)
        for i in range(n):
            height = z if relief is None else z + relief[i]
            width = radius if radial is None else radius + radial[i]
            self.vertex(width, tau*i/n, height)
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


def _housing(section, tier, r, base, front):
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
    ring(inner, lower-.00021, _SIDE)
    ring(inner, .00455, _SIDE, smooth=True)
    ring(inner-.00055, .00395, _BODY)
    ring(aperture+.00275, .00395, _BODY)
    ring(aperture+.00275, lamp-.00125, _BODY, smooth=True)
    ring(aperture+.00195, lamp+.00030, _BODY)
    ring(aperture+.00047, lamp+.00030, _BODY)
    ring(aperture, lamp, _SEAT)
    section.close(_LAMP)
    _claws(section, tier, r, seat, front)


def _v(distance, width):
    """Relief at a given distance from a V cutter, with a short eased root."""
    x = abs(distance) / width
    if x >= 1.:
        return 0.
    return 1. - 5.*x*x if x < .10557 else (1.-x) * 1.0557


def _petals(u, angle, begin, end, repeats, offset, sweep, width, height):
    """Pairs of intersecting wheel cuts that open out and meet at a point."""
    if not begin < u < end:
        return 0.
    t = (u-begin) / (end-begin)
    arc = sin(pi*t)
    x = (repeats*angle/tau-offset-sweep*t+.5) % 1. - .5
    spread = .46 * arc**.80
    depth = height * min(1., 5.5*t, 5.5*(1.-t))
    return depth * _v(abs(x)-spread, width)


def _large(u, angle):
    # The mounted blue photograph has an inner rosette with an offset
    # second row, long pointed outer cuts and a finer cross-cut border.
    centre = _petals(u, angle, 0., .35, 8, 0., .05, .23, .00165)
    inner = _petals(u, angle, .125, .608, 8, .5, -.04, .177, .00312)
    middle = _petals(u, angle, .354, .79, 8, 0., .01, .166, .00388)
    outer = _petals(u, angle, .535, .942, 8, .5, .046, .171, .00387)
    rim = _petals(u, angle, .728, .941, 48, 0., .50, .27, .00083)
    return max(centre, inner, middle, outer, rim)


def _medium(u, angle):
    # Six small repeated fans curve towards the edge around a central
    # star. These are more angular than the loose, labelled large disc.
    centre = _petals(u, angle, .012, .30, 12, 0., .09, .26, .00150)
    inner = _petals(u, angle, .092, .618, 6, .03, .17, .174, .00217)
    outer = _petals(u, angle, .415, .929, 6, .49, -.28, .14, .00317)
    arc = _petals(u, angle, .324, .906, 6, .42, -.26, .115, .00225)
    edge = _petals(u, angle, .598, .927, 12, .27, -.33, .146, .00144)
    return max(centre, inner, outer, arc, edge)


def _small(u, angle):
    centre = _petals(u, angle, .02, .529, 8, 0., -.10, .268, .00108)
    rim = _petals(u, angle, .258, .87, 16, .5, .08, .24, .00135)
    return max(centre, rim)


def _love(u, angle):
    # Separate observation from the labelled loose disc. Six closely
    # spaced sets of scallops enclosing a small pointed centre.
    core = _petals(u, angle, .016, .315, 6, 0., .04, .23, .00165)
    x = (angle*6/tau+.5) % 1. - .5
    y = abs(x)
    depth = max(0., 1. - (2.*y)**5)
    scallop = .275*(1.-sqrt(max(0., 1.-(2.*x)**2))) - .042*x
    ridge = max(_v(u-scallop-.317, .063),
                _v(u-scallop-.458, .078),
                _v(u-scallop-.606, .079),
                _v(u-scallop-.749, .072))
    outer = _petals(u, angle, .704, .938, 6, .51, 0., .132, .00212)
    return max(core, .00381*depth*ridge, outer)


def _disc(section, tier, r, base, front, glass, cut):
    if glass:
        profile = _love if cut == 'love' else (_small, _medium, _large)[tier]
        rings = (20, 29, 35)[tier] if cut != 'love' else 44
        land = r - .00184
        for j in range(1, rings+1):
            radius = land*j/rings
            if j == 1 or j == rings:
                heights = None
            else:
                heights = [profile(radius/r, tau*i/section.steps)
                           for i in range(section.steps)]
            section.ring(radius, base, _DISC, relief=heights)
    # Keep the same outer profile for the flat luminous face control.
    # Only the geometry and material of the glass are changed.
    side = _DISC if glass else _SEAT
    section.ring(r-.00070, base, side)
    section.ring(r-.00016, base+.00042, side)
    section.ring(r, base+.00086, side)
    section.ring(r, front-.00193, side, smooth=True)
    section.ring(r-.00049, front-.00100, side)
    section.ring(r-.00127, front-.00038, side)
    section.ring(r-.00214, front, side)
    section.close(_DISC)


def create(tier, *, colour=(.22, .40, 1.), drive=1., glass=True, cut='mounted'):
    """Return one reusable mesh. Select tier 0/1/2 for 1.5/3/4 inches.

    RGB and steady source strength are scene-linear. Set glass=False for
    the luminous blank control. cut='love' gives the separately observed
    loose four-inch pattern on the identical mount, for that tier only.
    """
    if isinstance(tier, bool):
        raise ValueError('tier must be an integer in 0, 1, 2')
    tier = index(tier)
    if tier not in (0, 1, 2):
        raise ValueError('tier must be an integer in 0, 1, 2')
    if cut != 'mounted' and not (cut == 'love' and tier == 2):
        raise ValueError("Use 'mounted' for any tier or 'love' for tier 2")
    colour = tuple(map(float, colour))
    drive = float(drive)
    if len(colour) != 3 or any(not isfinite(v) or v < 0. for v in (*colour, drive)):
        raise ValueError('Expected three finite nonnegative RGB values and drive')
    r = DIAMETERS[tier] / 2
    front = _TIPS[tier] - .00132
    base = front - _THICK[tier]
    section = _Section(_STEPS[tier])
    _housing(section, tier, r, base, front)
    _disc(section, tier, r, base, front, glass, cut)
    kind = cut if glass else 'flat control'
    mesh = bpy.data.meshes.new(f'Cell 02 | {DIAMETERS[tier]*1000:g} mm | {kind}')
    mesh.from_pydata(section.verts, [], section.faces)
    source = (colour, drive)
    for material in (
            _solid('holder', (.585, .601, .638), .05, .33),
            _solid('seat', (.045, .050, .060), .34, .41),
            _solid('metallised setting', (.66, .69, .73), .97, .135),
            _solid('diffused puck', (.62, .63, .64), 0., .49, source),
            _crystal() if glass else
            _solid('flat control', (.62, .63, .64), 0., .49, source),
            _window()):
        mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index', section.materials)
    mesh.polygons.foreach_set('use_smooth', section.smooth)
    mesh.update()
    return mesh
