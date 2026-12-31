"""Static horizontal timber sash head. See Timber04.md. Verified Voyager only."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'arrival'), str(Path('src').resolve())]
import guard99

import json
import math
import os
import random
import bmesh
import bpy
from mathutils import Vector
import numpy as np
import pellicle
import studio as st


# mm. Looking from inside. Origin at the centre of the opening, head soffit,
# depth zero on the inside face of the near sash. X right, Y outside, Z up.
HALF, CUT = 790., -680.
LEFT, EDGE = -322.5, 485.
GAP = 7.6
OFFSETS = {'near': 10., 'deep': 34.}
YAW, UP = map(math.radians, (26., 22.))
SLOPE = math.tan(UP)/math.cos(YAW)
VIEWS = {'joint': ((485., 18., -57.), .38),
         'modest': ((0., 45., -310.), 4.)}
LUMA = np.array([.2126, .7152, .0722])
OUT = Path('records/timber04')


def _metres(p):
    return Vector(p)*.001


def _box(label, x, y, z, mat, radius=0.):
    lo, hi = (_metres((x[i], y[i], z[i])) for i in range(2))
    if min(hi-lo) <= 0:
        raise ValueError((label, x, y, z))
    return st.block(label, (lo+hi)*.5, hi-lo, mat, radius*.001)


def _sweep(name, sections, mat, radius):
    """Closed polygonal section swept over a straight run or mitred corners."""
    n = len(sections[0])
    vertices = [_metres(p) for section in sections for p in section]
    last = len(vertices)-n
    faces = [tuple(reversed(range(n))), tuple(range(last, last+n))]
    for start in range(0, last, n):
        for i in range(n):
            a, b = start+i, start+(i+1) % n
            faces.append((a, b, b+n, a+n))
    ob = st.mesh(name, vertices, faces, mat)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if any(not e.is_manifold for e in bm.edges) or bm.calc_volume() <= 0:
        raise ValueError(('Open section', name))
    bm.to_mesh(ob.data)
    bm.free()
    return st.bevel(ob, radius*.001)


def _length(name, profile, mat, radius=0.):
    return _sweep(name, [[(x, y, z) for y, z in profile]
                         for x in (-HALF, HALF)], mat, radius)


def _grain(tree, xyz, detail):
    new, link = tree.nodes.new, tree.links.new
    mul = new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = xyz
    link(new('ShaderNodeTexCoord').outputs['Object'], mul.inputs[0])
    n = new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 1.
    n.inputs['Detail'].default_value = detail
    link(mul.outputs[0], n.inputs['Vector'])
    return n.outputs['Fac']


def _wood(vertical):
    mat = st.pbr('Satin timber | '+('upright' if vertical else 'rail'),
                 '725440', .42, coat=.085, noise=(13., '624736', '876852'))
    tree = mat.node_tree
    fine = _grain(tree, (740, 550, 9) if vertical else (9, 550, 740), 3.4)
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .27
    bump.inputs['Distance'].default_value = .000042
    tree.links.new(fine, bump.inputs['Height'])
    shader = tree.nodes.get('Principled BSDF')
    tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    hue = tree.nodes.new('ShaderNodeMixRGB')
    hue.blend_type = 'MULTIPLY'
    hue.inputs[0].default_value = .40
    base = shader.inputs['Base Color']
    tree.links.new(base.links[0].from_socket, hue.inputs[1])
    tree.links.new(fine, hue.inputs[2])
    tree.links.new(hue.outputs[0], base)
    return mat


def _float():
    # Same interface and bulk coefficients as the previous optical bench,
    # applied here to a different physical sheet thickness.
    m = bpy.data.materials.new('Clear replacement float | four millimetres')
    m.use_nodes = True
    tree = m.node_tree
    new, link = tree.nodes.new, tree.links.new
    out = tree.nodes.get('Material Output')
    g = new('ShaderNodeBsdfGlass')
    g.inputs['Color'].default_value = (1, 1, 1, 1)
    g.inputs['IOR'].default_value = 1.52
    link(g.outputs[0], out.inputs['Surface'])
    bulk = new('ShaderNodeVolumeAbsorption')
    bulk.inputs['Density'].default_value = 10.
    bulk.inputs['Color'].default_value = (.05, .42, .175, 1.)
    link(bulk.outputs[0], out.inputs['Volume'])
    add = new('ShaderNodeMath')
    add.operation = 'ADD'
    for i, (xyz, levels, limits) in enumerate([
            ((78., 151., 7.), 3.5, (.53, .79, .003, .031)),
            ((940., 940., 940.), 1.3, (.72, .84, 0., .123))]):
        ramp = new('ShaderNodeMapRange')
        ramp.clamp = True
        link(_grain(tree, xyz, levels), ramp.inputs[0])
        for j, v in enumerate(limits, 1):
            ramp.inputs[j].default_value = v
        link(ramp.outputs[0], add.inputs[i])
    link(add.outputs[0], g.inputs['Roughness'])
    return m


def _leaf(name, x1, x2, left_width, right_width, y, z, m):
    """Upper cut of one light. Structural shoulders continue through the corners."""
    left, right = x1+left_width, x2-right_width
    top = z-46.
    shoulder = 12.4
    for label, a, b in [('left', x1, left-shoulder), ('right', right+shoulder, x2)]:
        _box(name+' | '+label, (a, b), (y, y+44), (CUT, z), m['v'], .86)
    _box(name+' | top rail', (left-shoulder, right+shoulder),
         (y, y+44), (top+shoulder, z), m['h'], .73)

    def trim(label, profile, mat, radius):
        # r increases from the sightline into the wood. The top mitres follow r.
        sections = [[(left-r, y+d, CUT) for r, d in profile],
                    [(left-r, y+d, top+r) for r, d in profile],
                    [(right+r, y+d, top+r) for r, d in profile],
                    [(right+r, y+d, CUT) for r, d in profile]]
        _sweep(name+' | '+label, sections, mat, radius)

    trim('ovolo', [(12.4, .8), (11.3, .8), (11.3, 3.), (9.4, 3.),
                   (7., 3.42), (4.9, 4.6), (3.25, 6.4), (2.3, 8.5),
                   (2., 11.2), (2., 13.), (0., 13.), (0., 23.2), (12.4, 23.2)],
         m['trim'], .31)
    trim('back bed', [(.9, 23.2), (12.4, 23.2), (12.4, 25.), (.9, 25.)],
         m['bed'], .06)
    trim('putty bevel', [(1.35, 29.), (12.4, 29.), (12.4, 41.7), (1.35, 30.25)],
         m['putty'], .16)
    pane = _box(name+' | glazing', (left-10., right+10.), (y+25., y+29.),
                (CUT, top+10.), m['glass'], .18)
    return {'object': pane.name, 'opening_x_mm': [left, right], 'top_mm': top,
            'sash_x_mm': [x1, x2], 'sash_y_mm': [y, y+44],
            'pane_y_mm': [y+25., y+29.], 'pane_edge_cover_mm': 10.,
            'edge_to_timber_mm': shoulder-10., 'top_clearance_mm': -z}


def _pile(y, material):
    """Bunched fibres in the carrier. A fixed, bent form over the top rail."""
    rng = random.Random(841)
    points, faces = [], []
    n = 5
    ring = [(math.cos(math.tau*i/n), math.sin(math.tau*i/n)) for i in range(n)]
    count = 0
    loaded = 0
    clearance = []
    for row in range(6):
        for index in range(3158):
            x = -HALF+.65+index*.5+(.21 if row % 2 else 0)+rng.uniform(-.07, .07)
            root = (row-2.5)*.43+rng.uniform(-.025, .025)
            radius = rng.uniform(.196, .232)
            length = 10.44+rng.uniform(-.155, .155)
            # The compressed tips lean in -X. Leave room to relax at each end.
            t = min(1., max(0., min((x-LEFT+10.)/9., (EDGE+16.-x)/9.)))
            t = t*t*(3.-2.*t)
            dy = (.13*root+rng.uniform(-.11, .11))*(1.-.52*t)
            height = (1.-t)*math.sqrt(length**2-dy**2)+t*(GAP+.72)
            # Two half-length segments. Geometric construction only.
            planar = math.sqrt(length**2-dy**2)
            bend = .72*math.sqrt(max(0., planar**2-height**2))*.5
            lower = planar-math.hypot(bend, height*.5)
            lean = bend+math.sqrt(max(0., lower**2-(height*.5)**2))
            tip = x-lean
            if LEFT-.20 <= tip <= EDGE+.20:
                clearance.append(GAP+.72-height)
                loaded += 1
            base = len(points)
            for h, offset, r in ((0., 0., radius), (.5, bend, radius*.97),
                                 (1., lean, radius*.77)):
                points.extend(((x-offset+r*u)*.001, (y+root+dy*h+r*v)*.001,
                               (.72-height*h)*.001) for u, v in ring)
            faces.append(tuple(range(base, base+n)))
            for start in (base, base+n):
                for i in range(n):
                    a, b = start+i, start+(i+1) % n
                    faces.append((a, a+n, b+n, b))
            faces.append(tuple(reversed(range(base+2*n, base+3*n))))
            count += 1
    if min(clearance) < -1e-6:
        raise ValueError('Brush tips enter rail')
    ob = st.mesh('Head | suspended pile', points, faces, material)
    return {'object': ob.name, 'bundle_count': count, 'over_rail_count': loaded,
            'tip_gap_over_rail_min_max_mm': [min(clearance), max(clearance)],
            'free_projection_nominal_mm': 9.72, 'nominal_base_to_tip_mm': 11.5,
            'working_gap_mm': GAP, 'base_width_mm': 4.8, 'root_z_mm': .72,
            'compression_assumption_mm': 9.72-GAP}


def build(offset):
    if guard99.verified() != guard99.GPU or offset not in OFFSETS.values():
        raise RuntimeError('Verified Voyager and a supported carrier seat required.')
    m = {'v': _wood(True), 'h': _wood(False), 'glass': _float(),
         'trim': st.pbr('Ovolo | varnish', '765640', .386, coat=.115,
                        noise=(77., '614734', '805F48'), bump=(710., .18, .000028)),
         'bed': st.pbr('Bedding', '797268', .78),
         'putty': st.pbr('Linseed putty', 'B4AFA4', .66, bump=(430., .31, .000059))}
    a, b = offset-4., offset+4.
    _length('Head | two rebates',
            [(-17., 0.), (a, 0.), (a, 3.3), (b, 3.3), (b, 0.),
             (47., 0.), (47., 8.), (55., 8.), (55., 0.), (118., 0.),
             (118., 55.), (-17., 55.)], m['h'], .16)
    _length('Head | staff bead',
            [(-17., 0.), (-17., -9.), (-16.5, -11.2), (-15.2, -13.2),
             (-13.4, -14.5), (-11., -15.), (-2., -15.), (-2., 0.)], m['h'], .46)
    _box('Head | parting bead', (-HALF, HALF), (47., 55.), (-16., 8.), m['h'], .51)
    _box('Head | outer stop', (-HALF, HALF), (103., 118.), (-15., 0.), m['h'], .56)
    for side in (-1, 1):
        x = sorted((side*HALF, side*(HALF+48.)))
        _box('Jamb | '+str(side), x, (-17., 118.), (CUT, 55.), m['v'], .87)
    _box('Fixed | top bedding', (-HALF, 17.5), (73., 88.), (-2., 0.), m['bed'])
    outer = _leaf('Fixed', -HALF, 17.5, 50., 35., 57., -2., m)
    inner = _leaf('Inner', LEFT, EDGE, 35., 50., 0., -GAP, m)
    carrier = st.pbr('Keyway | PVC', 'E6E4DA', .44)
    _box('Head | carrier adhesive', (-HALF, HALF), (a+.15, b-.15), (3.2, 3.3), m['bed'])
    section = [(-3.92, 3.2), (3.92, 3.2), (3.92, 0.), (1.56, 0.),
               (1.56, .72), (2.48, .72), (2.48, 1.87), (-2.48, 1.87),
               (-2.48, .72), (-1.56, .72), (-1.56, 0.), (-3.92, 0.)]
    _length('Head | retained carrier', [(offset+d, z) for d, z in section], carrier, .05)
    _box('Head | keyed brush back', (-HALF, HALF), (offset-2.4, offset+2.4),
         (.72, 1.78), carrier, .04)
    pile = _pile(offset, st.pbr('Brush | off white', 'DEDAD0', .8, sheen=.25,
                               translucent=.16))
    return {'inner': inner, 'outer': outer, 'seal': pile, 'carrier_y_mm': offset,
            'slot_y_mm': [a, b], 'slot_depth_mm': 3.3, 'staff_bottom_mm': -15.,
            'staff_overlap_mm': 15.-GAP, 'guide_clearances_mm': [2., 3.],
            'clear_to_right_jamb_mm': HALF-EDGE, 'bottom_cut_z_mm': CUT,
            'glass_ior': 1.52, 'bulk_absorption_rgb_per_m': [9.5, 5.8, 8.25]}


def _device(scene):
    if guard99.verified() != guard99.GPU:
        raise RuntimeError('Voyager GPU changed. Pause and notify owner.')
    st.before_exposure()
    enabled = [d for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use]
    if scene != bpy.context.scene or len(enabled) != 1:
        raise RuntimeError('A single verified Cycles GPU is required. Pause and notify owner.')
    return {'uuid': guard99.GPU, 'device': enabled[0].name, 'backend': enabled[0].type}


def _rig():
    scene = st.init(640, 512, True, False, 0., False)
    _device(scene)
    c = scene.cycles
    c.max_bounces, c.glossy_bounces, c.transmission_bounces, c.diffuse_bounces = 20, 14, 16, 3
    c.sample_clamp_direct = c.sample_clamp_indirect = c.blur_glossy = 0.
    c.caustics_reflective = c.caustics_refractive = True
    c.filter_width = 1.31
    image = scene.render.image_settings
    image.file_format, image.color_depth, image.color_mode, image.exr_codec = 'OPEN_EXR', '32', 'RGB', 'ZIP'
    st.sky('000000', 0.)
    # The reflected boundary crosses the room-facing surface at Z = -130 mm.
    split = -.130+(4.65+.025)*SLOPE
    for label, y, z, h, gain in [('Back', .85, 0., 14., .24),
                                 ('Lower', -4.65, split-3.5, 7., .46),
                                 ('Upper', -4.65, split+3.5, 7., .78)]:
        mat, _ = st.emission(label, 'FFFFFF', gain)
        st.panel(label, (0., y, z), 14., h, mat, rot=(0., 0., math.pi if y < 0 else 0.))
    return scene, split


def _inspect(target, span):
    centre = _metres(target)
    toward_eye = Vector((math.cos(UP)*math.sin(YAW), -math.cos(UP)*math.cos(YAW), -math.sin(UP)))
    cam = st.lens(centre+3.1*toward_eye, centre, 50., fn=0)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = span
    bpy.context.view_layer.update()
    return cam


def _gauge(scene, spec):
    deps = bpy.context.evaluated_depsgraph_get()

    def hit(name, start, direction):
        obj = bpy.data.objects[name].evaluated_get(deps)
        inv = obj.matrix_world.inverted()
        ok, p, _, _ = obj.ray_cast(inv @ _metres(start), inv.to_3x3() @ Vector(direction))
        if not ok:
            raise ValueError(('No gauge contact', name, start))
        return (obj.matrix_world @ p)*1000

    seat = spec['carrier_y_mm']+2.1
    low = hit('Inner | top rail', (0., seat, -3.), (0., 0., -1.)).z
    high = hit('Head | retained carrier', (0., seat, -3.), (0., 0., 1.)).z
    glass = spec['inner']['object']
    front = hit(glass, (340., -10., -99.), (0., 1., 0.)).y
    rear = hit(glass, (340., 60., -99.), (0., -1., 0.)).y
    if abs((high-low)-GAP) > .01 or abs((rear-front)-4.) > .01:
        raise ValueError(('Unexpected evaluated section', low, high, front, rear))
    # Sample occlusion independently from the raster and from the shading.
    # Each point lies on y=0. March from the room towards the physical object.
    rot = scene.camera.matrix_world.to_quaternion()
    forward = rot @ Vector((0., 0., -1.))
    rows = []
    for x in (541., 553., 568., 579., 597.):
        hits = {}
        for i in range(144):
            origin = _metres((x, 0., -3.-.25*(i+.5)))-forward*.32
            ok, _, _, _, obj, _ = scene.ray_cast(deps, origin, forward, distance=.62)
            name = obj.name if ok else 'unobstructed'
            hits[name] = hits.get(name, 0)+1
        depth = .25*hits.get(spec['seal']['object'], 0)
        rows.append({'x_on_datum_mm': x, 'first_hit_counts': hits,
                     'brush_intercepts_px_equivalent': {
                         scale: depth*math.cos(UP)*.640/span for scale, (_, span) in VIEWS.items()}})
    return {'carrier_minus_rail_mm': high-low, 'glass_front_rear_y_mm': [front, rear],
            'ray_z_bounds_mm': [-39., -3.], 'pitch_mm': .25, 'sightlines': rows}


def _sample_map(cam):
    # Native pixel centres intersected with the near face datum. This retains
    # the slope of the head across the sensor without resampling the picture.
    step = cam.data.ortho_scale*1000./640.
    rows, cols = np.mgrid[0:360, 0:640]
    u, v = (cols-319.5)*step, (179.5-rows)*step
    b = np.array(cam.matrix_world.to_3x3(), dtype=float)
    origin = np.array(cam.matrix_world.translation, dtype=float)*1000.
    p = [origin[j]+u*b[j, 0]+v*b[j, 1] for j in range(3)]
    x = p[0]-p[1]*b[0, 2]/b[1, 2]
    z = p[2]-p[1]*b[2, 2]/b[1, 2]
    return x, z, step


def _read(y, coords, scale):
    x, z, step = coords

    def zone(x0, x1, z0, z1):
        mask = (x >= x0) & (x < x1) & (z >= z0) & (z < z1)
        if not mask.any():
            raise ValueError(('Empty sample', x0, x1, z0, z1))
        return mask

    def summary(mask):
        values = y[mask]
        return {'pixels': int(values.size), 'mean_y': float(values.mean()),
                'mean_abs_y': float(np.abs(values).mean()),
                'p05_p50_p95_y': np.percentile(values, [5, 50, 95]).tolist()}

    def profile(mask, distance):
        # Bins of one projected pixel on the datum. Values are native samples.
        b = np.floor(distance[mask]/step).astype(int)
        samples = y[mask]
        return [[int(i), int((b == i).sum()), float(samples[b == i].mean())]
                for i in np.unique(b)]

    head = zone(540., 605., -42., 0.)
    edge = zone(384., 550., -115., -94.)
    patches = {'head': head, 'free_edge': edge, 'clear': zone(351., 395., -115., -94.),
               'air': zone(540., 605., -115., -94.)}
    if scale == 'modest':
        patches.update({'clear_lower': zone(351., 395., -300., -225.),
                        'air_lower': zone(540., 605., -300., -225.)})
    return {'zones': {k: summary(v) for k, v in patches.items()},
            'head_profile': profile(head, -z*math.cos(UP)),
            'edge_profile': profile(edge, (x-EDGE)*math.cos(YAW))}


def _expose(scene, variant, scale):
    target, span = VIEWS[scale]
    cam = _inspect(target, span)
    name = variant+'-'+scale
    exr, png = OUT/(name+'.exr'), OUT/(name+'.png')
    scene.render.filepath = str(exr.resolve())
    device = _device(scene)
    bpy.ops.render.render(write_still=True)
    _device(scene)
    radiance = pellicle.negative(exr)
    if radiance.shape != (360, 640, 3) or not np.isfinite(radiance).all():
        raise ValueError('Invalid exposure')
    linear = np.clip(radiance*2**(-.24), 0., 1.)
    srgb = np.where(linear <= .0031308, 12.92*linear, 1.055*linear**(1/2.4)-.055)
    pellicle.save(png, np.rint(srgb*255.).astype(np.uint8))
    y = radiance @ LUMA
    coords = _sample_map(cam)
    return y, coords, {'stem': name, 'device': device, 'span_m': span,
                       'target_mm': target, 'eye_m': list(cam.location),
                       'face_sightline_px': 50.*math.cos(YAW)*.640/span,
                       'exr_sha256': guard99.sha(exr), 'png_sha256': guard99.sha(png),
                       'radiance': _read(y, coords, scale)}


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    report = {'job': os.environ['NY27_JOB_ID'], 'blender': bpy.app.version_string,
              'request_sha256': guard99.sha(os.environ['NY27_REQUEST_FILE']),
              'input_sha256': {str(Path(p).resolve().relative_to(Path.cwd())): guard99.sha(p)
                               for p in (__file__, guard99.__file__, st.__file__, pellicle.__file__)},
              'control': 'near', 'variable': 'head carrier and groove centre along Y',
              'coordinates': 'mm relative to opening centre on head underside at inner sash face. +Y outside',
              'orthographic_yaw_elevation_deg': [26, 22], 'size': [640, 360],
              'sampling': {'samples': 512, 'seed': 817, 'filter': 1.31,
                           'total_glossy_transmission_diffuse': [20, 14, 16, 3],
                           'clamp': False, 'denoise': False, 'caustics': True, 'display_ev': -.24},
              'field_radiance_back_low_high': [.24, .46, .78],
              'sections': {}, 'exposures': [], 'deep_minus_near': {},
              'limits': 'Static upper cut. Estimated profiles, bundle contact and finish. No installed sample.'}
    controls = {}
    for variant, offset in OFFSETS.items():
        scene, split = _rig()
        report['return_split_z_m'] = split
        spec = build(offset)
        _inspect(*VIEWS['joint'])
        spec['evaluated'] = _gauge(scene, spec)
        report['sections'][variant] = spec
        for scale in VIEWS:
            y, coords, result = _expose(scene, variant, scale)
            report['exposures'].append(result)
            if variant == 'near':
                controls[scale] = y
            else:
                report['deep_minus_near'][scale] = _read(y-controls[scale], coords, scale)
        _device(scene)
    (OUT/'report.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
