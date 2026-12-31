"""One Times Square. Fixed tower, translating carriage, DMX values per socket."""
from guard99 import verified, sha, GPU
from pathlib import Path
from math import pi, sqrt, sin, cos
import hashlib
import numpy as np
import bpy
from mathutils import Vector
import studio as st
import cells05
import assembly03
import carriage


LAYOUT = Path('lab/landmarks/skyshot/positions.json')
BENCH = {
    LAYOUT: 'd0143cc5c92a7325c9fdaed904f85fc288f0406710c298c35645c6cfa49a0c63',
    Path(cells05.__file__): '574824e09904d6a234d1e35c0cd9c419f8889df0eeff38bf5b7ea8a00e459b4e',
    Path(assembly03.__file__): 'e31a58eda62b1ee894bdded54e926178f12628c21589a221de3906a58e9762fd',
    Path(assembly03.cells.__file__): '8c7dbcab38f03c4a99b9a9e8c42b37e38be265838a39a907337aea13058b077b',
    Path(carriage.__file__): 'ca3edae7285088ee35305d0d423901995efb35fbadd8f3ec9c626ed72343ccc3',
}
RADIUS = 1.905
SPEED = .4572
SOURCE_LIMIT = 256.


def centre(j):
    # The height datum is the inferred centre at the end of the guided run.
    return Vector((0., 0., SPEED * (264. - j) / 24.))


def source(tier, colour, drive):
    # The same five active materials and optical interfaces as inspect08.
    # Instance color carries a linear radiance vector, scaled against a
    # fixed full-scale current. Nothing emits on the face, bezel or wall.
    mesh = cells05.create(tier, colour=(1., 1., 1.), drive=SOURCE_LIMIT,
                          stack='chips', wall='opal', face='rear',
                          polish='clear', cup='plain')
    assert len(mesh.materials) == 14 and int(mesh['cluster'][0]) == (7, 19, 37)[tier]
    for slot in (3, 7, 8, 9, 13):
        mat = mesh.materials[slot]
        tree = mat.node_tree
        current = tree.nodes.new('ShaderNodeObjectInfo')
        led = tree.nodes['Principled BSDF']
        tree.links.new(current.outputs['Color'], led.inputs['Emission Color'])
        assert led.inputs['Emission Strength'].default_value > 0.
    return mesh


def separate_mast(record, root):
    """Split only at the disconnected vertex groups authored by carriage."""
    old = bpy.data.objects[record['object']]
    mesh = old.data
    shaft = old.vertex_groups['Hollow mast'].index
    labels = [v.groups[0].group == shaft for v in mesh.vertices]
    n = 0
    for group, name, parent in ((True, 'Fixed satin mast', None),
                                (False, 'Guide seats, returns and travelling lead', root)):
        ids = [i for i, label in enumerate(labels) if label == group]
        remap = {i: ix for ix, i in enumerate(ids)}
        verts = []
        for i in ids:
            x, y, z = mesh.vertices[i].co
            if group:
                # Carry the buried and overhead ends past all three lenses.
                # Keep the actual 16 m sleeve profile, thickness and crease.
                z += (34.3672 - 8.) if z > 0. else 0.
            verts.append((x, y, z))
        polys = [p for p in mesh.polygons if labels[p.vertices[0]] == group]
        faces = [tuple(remap[v] for v in p.vertices) for p in polys]
        piece = st.mesh(name, verts, faces, list(mesh.materials), parent=parent)
        piece.data.polygons.foreach_set('material_index', [p.material_index for p in polys])
        piece.data.polygons.foreach_set('use_smooth', [p.use_smooth for p in polys])
        if group:
            # Reference surface is a painted, used guide. Catch the joint,
            # leave the adjacent cable on the actual moving carriage.
            coat=piece.data.materials[0].node_tree.nodes.get('Principled BSDF')
            coat.inputs['Metallic'].default_value=.159
            coat.inputs['Coat Weight'].default_value=.094
            tex=piece.data.materials[0].node_tree.nodes
            nt=piece.data.materials[0].node_tree
            grain=next(o for o in tex if o.type=='TEX_NOISE')
            bump=tex.new('ShaderNodeBump')
            bump.inputs['Distance'].default_value=.00058
            bump.inputs['Strength'].default_value=.38
            nt.links.new(grain.outputs['Fac'],bump.inputs['Height'])
            nt.links.new(bump.outputs['Normal'],coat.inputs['Normal'])
        piece.data.update()
        n += len(polys)
    assert n == len(mesh.polygons)
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return dict(section_faces=n, shaft_length_m=42.3672, tube_base_z_m=-8.,
                tube_top_z_m=34.3672, fixed='Hollow mast',
                follows=['Pole returns and liner', 'Lower sheathed run'])


def glyph(x, y, number):
    """Signed distance to a stroke in the front sector of the event rig."""
    x,y=x*1.076,y*1.085
    if number == 8:
        top = np.abs(np.hypot(x * .961, y - .233) - .225) - .071
        foot = np.abs(np.hypot(x * .914, y + .239) - .243) - .076
        return np.minimum(top, foot)
    # A strongly planted cap and a bent diagonal, both with level ends.
    cap = np.maximum(np.abs(x + .003) - .337, np.abs(y - .437) - .078)
    h = np.clip((.414 - y) / .965, 0., 1.)
    move = .236 - .477*h - .043*np.sin(pi*h)
    leg = np.maximum(np.abs(x - move) - (.085 - .012*h),
                     np.maximum(y - .453, -.55 - y))
    return np.minimum(cap, leg)


def coverage(d, right, up, facing):
    # The mask is etched into a fixed address table in the moving shell.
    # Integrate across the actual projected crystal, including obliquity.
    # There is no second projection on the back hemisphere.
    n = d[:, :3] / cells05.SHELL_RADIUS
    r = np.asarray(cells05.DIAMETERS)[d[:, 3].astype(int)] / (2. * RADIUS)
    u = np.cross(n, [0., 0., 1.])
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(n, u)
    result = {}
    for number in (8, 7):
        value = np.zeros(len(d))
        for i in range(41):
            a = i * 2.3999632297
            offset = (cos(a)*u + sin(a)*v) * (sqrt((i + .5)/41.) * r)[:, None]
            patch = n + offset
            # A little electrical feather over less than half a socket pitch.
            sd = glyph(patch @ right, patch @ up, number)
            value += np.clip(.5 - sd / .0175, 0., 1.)
        result[number] = np.where(n @ facing > .5, value / 41., 0.)
    return result


def ease(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


class Drive:
    def __init__(self, camera, show_numbers=True):
        assert verified() == GPU
        for path, expected in BENCH.items():
            if sha(path) != expected:
                raise RuntimeError('Source changed since benchlight08 ' + str(path))
        gear, table, report = assembly03.assemble(LAYOUT, source)
        self.cells = gear
        self.root = st.group('Two-line guided descent')
        self.show_numbers = show_numbers
        fixed = separate_mast(report['gear'], self.root)
        for name in ('Panels', 'Seam webs'):
            bpy.data.objects[name].parent = self.root
        for cell in self.cells:
            cell.parent = self.root
            cell.color = (0., 0., 0., 1.)
        # No rotating skin or speed change on the voice cue.
        for j in range(70, 122):
            self.root.location = centre(j)
            self.root.keyframe_insert(data_path='location', frame=j)
        data = np.asarray(table['cells'], dtype=float)
        normal = data[:, :3]/table['radius']
        facing = np.asarray((camera - centre(95.5)).normalized())
        right = np.cross([0., 0., 1.], facing)
        right /= np.linalg.norm(right)
        up = np.cross(facing, right)
        self.field = (normal @ right, normal @ up, normal @ facing)
        self.etch = coverage(data, right, up, facing)
        self.z = normal[:, 2]
        rng = np.random.default_rng(20271231)
        self.scatter = rng.normal(0., 1., len(gear))
        self.offset = rng.uniform(0., 2.*pi, len(gear))
        self.gap = rng.uniform(size=len(gear)) < .101
        self.size = np.asarray([1.13, 1.04, .963])[data[:, 3].astype(int)]
        self.record = dict(bench='benchlight08', geometry=report, moving_parts=fixed,
                           chip_counts=[7, 19, 37], carrier_m=table['radius'],
                           bore_m=table['pole_hole_radius'], diameters_m=cells05.DIAMETERS,
                           speed_m_s=SPEED, full_scale=SOURCE_LIMIT, display=show_numbers,
                           chip_program='Original electrical cue, front sector only',
                           socket_counts={n: int((self.etch[n] > .5).sum()) for n in (7, 8)})

    def step(self, j):
        """Quiet fields of colour crossing a fixed, irregularly sampled surface."""
        t = (j - 72.)/24.
        x, y, depth = self.field
        phase = self.offset
        # Each cued belt sweeps the actual polar returns. Keep banks in
        # between deliberately dark so the house colours catch exposed glass.
        u = self.z - .168*x + .106*np.cos(3.13*depth+1.1*t) - .344*t
        gauss=lambda ctr,r:np.exp(-((u-ctr)/r)**2)
        a,b,c,d=gauss(-.558,.099),gauss(-.004,.071),gauss(.602,.142),gauss(-1.204,.137)
        wave=a+b+c+d
        roll=.5+.5*np.cos(4.2*x+2.13*self.z-1.45*t+.64*depth)
        cobalt=np.array([.002,.052,1.])
        ice=np.array([.018,.59,1.])
        fuchsia=np.array([.892,.017,.296])
        ember=np.array([1.,.255,.033])
        white=np.array([1.,.935,.837])
        band1=cobalt+(.35+.57*roll)[:,None]*(ice-cobalt)
        band2=fuchsia+(.28*roll+.63*ease((t-1.)/.88))[:,None]*(ember-fuchsia)
        gold=ease((.526*t-.571*x+.20*y-.308)/.748)
        tone=band1 + (gold+.175*b*(1.-gold))[:,None]*(band2-band1)
        # Primary colour remains in the bands. Highlights live at
        # individual sockets, with scattered white points on the rises.
        beads=.5+.5*np.cos(11.7*x+5.3*depth-.64+1.63*t)
        peaks=np.maximum(0.,np.cos(phase+1.93*t+1.03*y))**8
        output=(.318+.446*roll+wave*(14.55+10.2*beads))*np.exp(.486*self.scatter)
        output+=peaks*(.417+39.8*wave)
        output=np.minimum(128.,output)*np.where(self.gap,.033,1.)
        quiet=1.-ease((abs(x)-.238)/.337)
        quiet*=1.-ease((abs(y)-.396)/.252)
        quiet*=ease((depth-.26)/.42)
        output*=1.-.971*quiet
        colour=tone*output[:,None]
        glint=np.maximum(0.,self.scatter-.792)**2*peaks*(1.4+19.*wave)
        colour+=(np.minimum(84.,glint)*(1.-quiet)*~self.gap)[:,None]*white
        number = 8 if j < 96 else 7
        if self.show_numbers:
            mask = self.etch[number][:, None]
            current = np.clip(28. + 7.*self.scatter + 10.*peaks, 11., 65.) * self.size
            colour = colour*(1.-mask) + mask*white*current[:, None]
        colour = np.ascontiguousarray(np.clip(colour, 0., SOURCE_LIMIT), dtype='f')
        values = np.ones((len(colour), 4), dtype='f')
        values[:, :3] = colour / SOURCE_LIMIT
        for lamp, value in zip(self.cells, values.tolist()):
            lamp.color = value
        return dict(number=number if self.show_numbers else None,
                    centre_m=list(centre(j)), travel_remaining_m=float(centre(j).z),
                    drive_sha=hashlib.sha256(colour.tobytes()).hexdigest(),
                    drives=np.percentile(colour.max(axis=1), [0., 50., 90., 99., 100.]).tolist())
