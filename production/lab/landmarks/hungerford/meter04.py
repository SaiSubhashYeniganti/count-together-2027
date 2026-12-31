"""Stationary London Eye photometry on Voyager. See Meter04.md."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'arrival'), str(Path('src').resolve())]
import guard99
from guard99 import GPU, sha

from math import acos, degrees, pi
import json
import os
import time
import bpy
import numpy as np
from mathutils import Vector as V
import studio as st
import pellicle
import wheel
import beam02
import meter03 as bench


ARCHIVE = Path('records/cloud/meterguide03')
SOURCE = 'Production/Midnight/'
REFERENCE = SOURCE + 'records/meter03/'
OLD_JSON = '94c54c3a2b9996b5fbb4c14b198cdb96902098c6928099266e26d13460eeeecf'
EV = 3
WORLD = .027 / 8.
LOW, HIGH = 960, 3840
SEED, AGAIN = 817, 2311
HUB_VIEW = ((28., -41., 68.), (0., 3., 69.5), 86., 11.)
RIG_RGB = wheel.rgb(beam02.RIM)
# Nominal spread, measured lm and peak cd for one half-unit. Two halves in parallel.
FLOODS = {'boss': (8, 4680., 172513.), 'legs': (23, 4111., 26059.)}
RETURN_CD_M2 = 2.5


def archive():
    """Check actual Meter03 inputs and the archived matched +3 measurements."""
    receipt = ARCHIVE / 'run.json'
    run = json.loads(receipt.read_text())
    if (run['request'] != 'meterguide03' or run['remote'] != 'Voyager' or run['rc']
            or run['blender'] != '5.3.1' or not run['gpu'].startswith('GPU-')
            or run['outputs'][REFERENCE+'meter.json'][1] != OLD_JSON):
        raise ValueError('Unexpected Meter03 receipt')
    inputs = {str(receipt): sha(receipt)}
    for m in (guard99, st, pellicle, wheel, beam02, bench):
        path = Path(m.__file__).resolve().relative_to(Path.cwd().resolve())
        inputs[str(path)] = sha(path)
        if inputs[str(path)] != run['inputs'][SOURCE+str(path)]:
            raise ValueError('Changed bench source ' + str(path))
    inputs[str(Path(__file__).resolve().relative_to(Path.cwd().resolve()))] = sha(__file__)

    def returned(name):
        path = ARCHIVE / 'files' / (REFERENCE+name)
        inputs[str(path)] = sha(path)
        if run['outputs'][REFERENCE+name] != [path.stat().st_size, inputs[str(path)]]:
            raise ValueError('Historical file changed ' + str(path))
        return path

    old = json.loads(returned('meter.json').read_text())
    if (old['gpu'], old['job'], old['worker_request'], old['matched_sky_code_identical']) != (
            run['gpu'], run['request_id'], run['request_sha'], True):
        raise ValueError('Historical device, request or background control changed')
    pairs = {}
    for key, camera in bench.VIEWS.items():
        if old['cameras'][key]['camera'] != json.loads(json.dumps(camera)):
            raise ValueError('Station changed ' + key)
        (row,) = [r for r in old['prints'] if r['png'] == key+'-matched3.png']
        (neg,) = [r for r in old['negatives'] if r['file'] == row['negative']]
        raw = pellicle.negative(returned(neg['file']))
        png = np.rint(pellicle.negative(returned(row['png'])) * 255.).astype(np.uint8)
        if (row['gain_ev'] != EV or row['world_ev'] != -EV or
                bench.digest(raw) != neg['decoded_f32'] or bench.digest(png) != row['rgb']):
            raise ValueError('Historical pixels or gain changed ' + key)
        pairs[key] = (raw, png)
    return inputs, old, pairs


def instrument(old):
    scene, sky, assembly, settings = bench.setup()
    sky.inputs[1].default_value = WORLD
    if scene.cycles.seed != SEED or scene.cycles.samples != LOW:
        raise ValueError('Unexpected seed or sampling rate')
    before = json.loads(json.dumps(assembly))
    after = old['assembly'].copy()
    before.pop('gpu')
    after.pop('gpu')
    if before != after:
        raise ValueError('Beam02 assembly differs from Meter03')
    for key, value in settings.items():
        if key != 'enabled' and value != old['cycles'][key]:
            raise ValueError('Changed Cycles setting ' + key)
    if tuple(sky.inputs[0].default_value) != tuple(old['sky_linear_rgb']):
        raise ValueError('Changed world colour')
    return scene, sky, assembly, settings


def aim(key):
    eye, target, mm, f = HUB_VIEW if key == 'hub' else bench.VIEWS[key]
    cam = st.lens(eye, target, mm, fn=f)
    bpy.context.view_layer.update()
    return cam


def centres(scene, key):
    """Record central first hits missed by the outer annulus in Meter03."""
    cam = scene.camera
    graph = bpy.context.evaluated_depsgraph_get()
    eye = cam.matrix_world.translation.copy()
    orientation = cam.matrix_world.to_quaternion()
    focal_px = cam.data.lens * 640. / cam.data.sensor_width
    if key == 'hub':
        rect = (0, 0, 640, 360, 5)
    elif key == 'front':
        rect = (286, 158, 354, 312, 1)
    else:
        rect = (293, 154, 408, 322, 1)
    x0, y0, x1, y1, step = rect
    groups = {}
    names = {
        'Fixed spindle and end cover': 'spindle',
        'Rotating boss and both bearing housings': 'bearing',
        'Spindle walk and outboard access': 'access',
        'Six backstays': 'backstays',
    }
    for y in range(y0, y1, step):
        for x in range(x0, x1, step):
            ray = orientation @ V((x+.5-320., 180.-y-.5, -focal_px)).normalized()
            ok, p, _, _, obj, _ = scene.ray_cast(graph, eye, ray, distance=cam.data.clip_end)
            if not ok or obj.type != 'MESH':
                continue
            title = obj.data.name.removeprefix('Eye | ')
            if title == 'Landward hinged A frame':
                part = 'lower' if p.z < 30. else 'middle' if p.z < 50. else 'upper'
                label = 'leg ' + part
                groups.setdefault(label + (' upstream' if p.x >= 0 else ' downstream'),
                                  []).append((x, y))
            else:
                label = names.get(title)
            if label:
                groups.setdefault(label, []).append((x, y))
    if key == 'hub' and 'bearing' not in groups:
        raise ValueError('No hub surface at the instrument station')
    return dict(rect=rect, xy=groups)


def stations(scene, old, views):
    coords, indices = {}, {}
    for key in views:
        cam = aim(key)
        groups = {}
        station = dict(lens=HUB_VIEW if key == 'hub' else bench.VIEWS[key],
                       focus_m=cam.data.dof.focus_distance, gate_mm=cam.data.sensor_width)
        if key != 'hub':
            now, _ = bench.probe(scene, key)
            station['same_meter03_xy'] = json.loads(json.dumps(now['xy'])) == old['cameras'][key]['xy']
            # Reuse the old coordinates even in the event of a borderline ray disagreement.
            groups.update(old['cameras'][key]['xy'])
        if key != 'capsule':
            central = centres(scene, key)
            groups.update(central['xy'])
            station['support_grid_xyxy_step'] = central['rect']
        station['xy'] = groups
        coords[key] = station
        indices[key] = {k: tuple(np.asarray(xy, dtype=np.int32).T[::-1]) for k, xy in groups.items()}
    return coords, indices


def practical_controls():
    """The same meshes, optical shaders and BSDFs stay in place for every ablation."""
    names = {'cabin': ['Downward cabin diffuser'],
             'rim': ['QLX 10x60 2 ft', 'QLX 10x60 3 ft']}
    controls = {}
    for key, materials in names.items():
        controls[key] = []
        for name in materials:
            mat = bpy.data.materials['Eye | '+name]
            shader = mat.node_tree.nodes['Principled BSDF']
            tint = shader.inputs['Emission Color']
            if tint.is_linked or not shader.inputs['Emission Strength'].is_linked:
                raise ValueError('Changed optical shader ' + name)
            controls[key].append((tint, tuple(tint.default_value)))
    return controls


def practicals(controls, cabin, rim):
    for key, drive in (('cabin', cabin), ('rim', rim)):
        for socket, original in controls[key]:
            socket.default_value = tuple(c * drive for c in original[:3]) + (original[3],)


def aperture(title, location, normal, size, exponent=None):
    """Single optical surface. A mesh gives real area, shadows and specular visibility."""
    n = V(normal).normalized()
    u = V((1., 0., 0.)) if abs(n.z) > .9999 else V((0., 0., 1.)).cross(n).normalized()
    v = n.cross(u).normalized()
    u, v = u*(size[0]/2), v*(size[1]/2)
    c = V(location)
    vertices = [tuple(c+delta) for delta in (-u-v, u-v, u+v, -u+v)]
    mat = bpy.data.materials.new('Bench | '+title)
    mat.use_nodes = True
    mat.cycles.emission_sampling = 'FRONT'
    tree = mat.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new
    output = new('ShaderNodeOutputMaterial')
    luminous = new('ShaderNodeEmission')
    link(luminous.outputs[0], output.inputs['Surface'])
    geo = new('ShaderNodeNewGeometry')
    front = new('ShaderNodeMath')
    front.operation = 'SUBTRACT'
    front.inputs[0].default_value = 1.
    link(geo.outputs['Backfacing'], front.inputs[1])
    strength = front.outputs[0]
    if exponent is not None:
        dot = new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        link(geo.outputs['Incoming'], dot.inputs[0])
        link(geo.outputs['True Normal'], dot.inputs[1])
        positive = new('ShaderNodeMath')
        positive.operation = 'MAXIMUM'
        positive.inputs[1].default_value = 0.
        link(dot.outputs['Value'], positive.inputs[0])
        lobe = new('ShaderNodeMath')
        lobe.operation = 'POWER'
        link(positive.outputs[0], lobe.inputs[0])
        lobe.inputs[1].default_value = exponent-1.
        side = new('ShaderNodeMath')
        side.operation = 'MULTIPLY'
        link(strength, side.inputs[0])
        link(lobe.outputs[0], side.inputs[1])
        strength = side.outputs[0]
    # A value node keeps high radiance out of the colour swatch's display range.
    scale = new('ShaderNodeValue')
    scale.outputs[0].default_value = 0.
    multiplier = new('ShaderNodeMath')
    multiplier.operation = 'MULTIPLY'
    link(strength, multiplier.inputs[0])
    link(scale.outputs[0], multiplier.inputs[1])
    link(multiplier.outputs[0], luminous.inputs['Strength'])
    face = st.mesh('Bench | '+title, vertices, [(0, 1, 2, 3)], mat)
    if face.data.polygons[0].normal.dot(n) < .999:
        raise ValueError('Reversed test aperture')
    controls = (luminous.inputs['Color'], scale.outputs[0])
    return controls, dict(name=title, centre_m=tuple(c), normal=tuple(n), size_m=size,
                          vertices_m=vertices, area_m2=face.data.polygons[0].area)


def test_lights(scene, sky, assembly):
    """Fixed, off-field *test* emitters. No claimed site positions or light linking."""
    kits = {'boss': [], 'legs': [], 'return': []}
    records = []
    for side in (-1., 1.):
        foot = V((10.*side, assembly['structure']['foot_y'], 10.4))
        top = V((1.48*side, 7.6, 68.78))
        for title, family, centre, target in (
            ('drum', 'boss', V((19.*side, -48., -25.)), V((0., 1., 70.))),
            ('foot', 'legs', V((18.*side, -26., -24.)), foot.lerp(top, .25)),
            ('shaft', 'legs', V((23.*side, -26., -24.)), foot.lerp(top, .70)),
        ):
            spread, half_lm, half_cd = FLOODS[family]
            # Fit both the angular integral and the measured axial candela.
            power = 2.*pi*half_cd/half_lm-1.
            direction = target-centre
            controls, rec = aperture(title+(' upstream' if side > 0 else ' downstream'),
                                     centre, direction, (.692, .384), power)
            peak = 2.*half_cd/(rec['area_m2']*beam02.K*beam02._luma(beam02.RIM))
            kits[family].append((controls, peak))
            rec.update(family=family, target_m=tuple(target), distance_m=direction.length,
                       nominal_deg=spread, full_lm=2.*half_lm, full_cd=2.*half_cd,
                       intensity_exponent=power, peak_strength=peak,
                       model_fwhm_deg=2*degrees(acos(.5**(1./power))),
                       unoccluded_normal_lux_at_target=2.*half_cd/direction.length_squared)
            records.append(rec)
    # The neutral diffuser replaces just its solid angle of the uniform world.
    # With zero extra return its radiance is identical to that world.
    controls, rec = aperture('Lower return', (0., 0., -44.), (0., 0., 1.), (192., 96.))
    ambient = tuple(c*sky.inputs[1].default_value for c in sky.inputs[0].default_value[:3])
    kits['return'].append((controls, ambient))
    rec.update(family='return', ambient_linear_rgb=ambient, extra_cd_m2=RETURN_CD_M2)
    records.append(rec)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    for rec in records:
        if rec['family'] == 'return':
            continue
        axis = V(rec['normal'])
        start = V(rec['centre_m']) + .01*axis
        hit, p, _, _, obj, _ = scene.ray_cast(graph, start, axis, distance=rec['distance_m']+6.)
        rec['axis_first_object'] = obj.name if hit else None
        rec['axis_first_contact_m'] = tuple(p) if hit else None
    # All optical surfaces must lie strictly below every inspection gate. A
    # corner check suffices for these convex quads and the linear clip plane.
    for key in (*bench.VIEWS, 'hub'):
        cam = aim(key)
        inverse = cam.matrix_world.inverted()
        for rec in records:
            farthest = max(cam.data.lens*p.y - 10.125*p.z
                           for p in (inverse @ V(pt) for pt in rec['vertices_m']))
            if farthest >= 0:
                raise ValueError('Test light enters the '+key+' inspection gate')
            rec.setdefault('below_gate_mm_m', {})[key] = -farthest
    return kits, records


def illuminate(kits, boss, legs, lower):
    for family, drive in (('boss', boss), ('legs', legs)):
        for (colour, power), peak in kits[family]:
            colour.default_value = (*RIG_RGB, 1.)
            power.default_value = peak*drive
    for (colour, power), ambient in kits['return']:
        increment = RETURN_CD_M2*lower/(beam02.K*beam02._luma(beam02.RIM))
        colour.default_value = tuple(x+increment*c for x, c in zip(ambient, RIG_RGB)) + (1.,)
        power.default_value = 1.


# Every named state is a separate static measurement. Values are sampling rate,
# random seed, cabin fraction, rim fraction and optional (hub, legs, lower return).
SOURCES = {
    'repeat': (LOW, SEED, 1, 1, None),
    'repeat-alt': (LOW, AGAIN, 1, 1, None),
    'dense': (HIGH, SEED, 1, 1, None),
    'dense-alt': (HIGH, AGAIN, 1, 1, None),
    'cabin-off': (HIGH, SEED, 0, 1, None),
    'rim-off': (HIGH, SEED, 1, 0, None),
    'ambient': (HIGH, SEED, 0, 0, None),
}
SUPPORTS = {
    'bare': (HIGH, SEED, 1, 1, None),
    'stand': (HIGH, SEED, 1, 1, (0, 0, 0)),
    'lower': (HIGH, SEED, 1, 1, (0, 0, 1)),
    'boss': (HIGH, SEED, 1, 1, (1, 0, 0)),
    'legs': (HIGH, SEED, 1, 1, (0, 1, 0)),
    'support': (HIGH, SEED, 1, 1, (1, 1, 0)),
    'together': (HIGH, SEED, 1, 1, (1, 1, 1)),
    'together-alt': (HIGH, AGAIN, 1, 1, (1, 1, 1)),
}
SOURCE_PAIRS = {
    'noise-960': ('repeat-alt', 'repeat'),
    'noise-3840': ('dense-alt', 'dense'),
    'samples-817': ('dense', 'repeat'),
    'samples-2311': ('dense-alt', 'repeat-alt'),
    'cabin': ('dense', 'cabin-off'),
    'rim': ('dense', 'rim-off'),
    'cabin-alone': ('rim-off', 'ambient'),
    'rim-alone': ('cabin-off', 'ambient'),
}
SUPPORT_PAIRS = {
    'apparatus': ('stand', 'bare'),
    'lower': ('lower', 'stand'),
    'boss': ('boss', 'stand'),
    'legs': ('legs', 'stand'),
    'legs-with-boss': ('support', 'boss'),
    'boss-with-legs': ('support', 'legs'),
    'lower-with-support': ('together', 'support'),
    'noise-together': ('together-alt', 'together'),
}


def residual(diff, grid):
    """Signed differences before gain and display. The same pixels enter both arms."""
    def stats(x):
        a = np.abs(x)
        return dict(n=int(x.size), mean=float(x.mean()), median=float(np.median(x)),
                    mae=float(a.mean()), rms=float(np.sqrt(np.mean(x*x))),
                    abs_p95=float(np.percentile(a, 95)), abs_p99=float(np.percentile(a, 99)),
                    abs_max=float(a.max()))

    y = diff @ bench.WEIGHTS
    return dict(whole=stats(y), probes={k: stats(y[yx]) for k, yx in grid.items()})


def exposure(s, key, case, path, grid, archive_pair):
    aim(key)
    name = key+'-'+case
    raw, negative = bench.radiance(s, name)
    image = pellicle.printframe(raw, 0, ev=EV, view='AgX', glow=0., grain=0.)
    png = path / (name+'.png')
    pellicle.save(png, image)
    info = dict(negative=negative, png=png.name, sha256=sha(png), rgb=bench.digest(image),
                probes=bench.measures(raw, image, grid))
    if archive_pair is not None:
        old_raw, old_image = archive_pair
        x0, y0, x1, y1 = bench.PATCH
        patch = np.s_[y0:y1, x0:x1, :]
        info['sky_vs_meter03'] = bench.differences(image[patch], old_image[patch])
        if case == 'repeat':
            info['repeat_vs_meter03'] = dict(
                display=bench.differences(image, old_image),
                raw_equal=bool(np.array_equal(raw, old_raw)),
                max_abs_raw_rgb=float(np.max(np.abs(raw-old_raw))))
    return (raw, image), info


def compare(mode, views, samples, grids):
    pairs = SOURCE_PAIRS if mode == 'sources' else SUPPORT_PAIRS
    results = {}
    for key in views:
        frames = samples[key]
        results[key] = {}
        for name, (left, right) in pairs.items():
            a, b = frames[left], frames[right]
            results[key][name] = dict(positive=left, negative=right,
                display=bench.differences(a[1], b[1]),
                linear_y=residual(a[0].astype(np.float64)-b[0], grids[key]))
        if mode == 'sources':
            terms = {'dense': 1, 'ambient': 1, 'rim-off': -1, 'cabin-off': -1}
        else:
            terms = {'together': 1, 'stand': 2, 'boss': -1, 'legs': -1, 'lower': -1}
        error = sum(frames[tag][0].astype(np.float64)*w for tag, w in terms.items())
        results[key]['closure'] = dict(linear_weights=terms, linear_y=residual(error, grids[key]))
    return results


def tables(path, report):
    """Provide directly readable worker measurements without local recomputation."""
    med = path / 'levels.tsv'
    dif = path / 'differences.tsv'
    with med.open('w') as stream:
        print('station', 'case', 'first surface', 'n', 'raw Y median', 'code p10',
              'code median', 'code p90', 'one channel >=250', 'all channels <=4',
              sep='\t', file=stream)
        for key, rows in report['images'].items():
            for case, row in rows.items():
                for surface, v in row['probes'].items():
                    print(key, case, surface, v['n'], '%.7g' % v['raw_y'][2],
                          *('%.2f' % x for x in v['code_y'][1:4]),
                          v['any_ge_250'], v['all_le_4'], sep='\t', file=stream)
    with dif.open('w') as stream:
        print('station', 'difference', 'first surface', 'n', 'mean delta Y', 'median delta Y',
              'MAE', 'RMS', 'absolute p95', 'absolute p99', 'absolute max', sep='\t', file=stream)
        for key, rows in report['differences'].items():
            for label, row in rows.items():
                v = row['linear_y']
                for surface, fields in {'whole': v['whole'], **v['probes']}.items():
                    print(key, label, surface, fields['n'],
                          *('%.7g' % fields[k] for k in
                            ('mean', 'median', 'mae', 'rms', 'abs_p95', 'abs_p99', 'abs_max')),
                          sep='\t', file=stream)
    return {p.name: sha(p) for p in (med, dif)}


def run(mode):
    started = time.monotonic()
    if mode not in ('sources', 'supports'):
        raise ValueError('One stationary comparison group required')
    inputs, old, historical = archive()
    s, sky, assembly, settings = instrument(old)
    controls = practical_controls()
    views = list(bench.VIEWS)
    if mode == 'supports':
        views.append('hub')
    plans = SOURCES if mode == 'sources' else SUPPORTS
    out = Path('records/meter04') / mode
    out.mkdir(exist_ok=False, parents=True)
    # Route the imported render helper to this fresh worker folder only.
    bench.OUT = out
    cameras, grids = stations(s, old, views)
    db = dict(study='Steady London Eye / Meter04', comparison=mode, units='m',
              shot=False, provider='Voyager', gpu=GPU, job=os.environ['NY27_JOB_ID'],
              worker_request=sha(os.environ['NY27_REQUEST_FILE']), blender=bpy.app.version_string,
              inputs=inputs, previous_job=old['job'], historical_meter_sha=OLD_JSON,
              assembly=assembly, base_cycles=settings, world_strength=sky.inputs[1].default_value,
              world_linear_rgb=tuple(sky.inputs[0].default_value), ev=EV, gate_px=(640, 360),
              print_settings=old['print_settings'], exr='RGB half', sky_patch_xyxy=bench.PATCH,
              quantiles=bench.QUANTILES, luminance_weights=bench.WEIGHTS.tolist(),
              plan_fields=['spp', 'seed', 'cabin', 'rim', ['boss', 'legs', 'lower']],
              plans=plans, cameras=cameras, images={key: {} for key in views})
    samples = {key: {} for key in views}
    lights = None
    for case, (rate, seed, cabin, rim, test) in plans.items():
        s.cycles.samples, s.cycles.seed = rate, seed
        practicals(controls, cabin, rim)
        if test is not None:
            if lights is None:
                lights, db['bench_sources'] = test_lights(s, sky, assembly)
            illuminate(lights, *test)
        elif lights is not None:
            raise ValueError('A bare control cannot follow installation of the optical stand')
        for key in views:
            pair, row = exposure(s, key, case, out, grids[key], historical.get(key))
            samples[key][case], db['images'][key][case] = pair, row
            print('CHECKPOINT', mode, case, key, rate, seed,
                  round(row['negative']['elapsed_s'], 3), flush=True)
    bench.gpu()
    db['differences'] = compare(mode, views, samples, grids)
    db['tables'] = tables(out, db)
    db['sky_codes_exact_in_original_views'] = all(
        row['sky_vs_meter03']['different_pixels'] == 0
        for key in bench.VIEWS for row in db['images'][key].values())
    db['elapsed_s'] = time.monotonic()-started
    bench.gpu()
    (out/'meter.json').write_text(json.dumps(db, allow_nan=False, indent=1))
    print('CHECKPOINT', mode, len(plans)*len(views), 'static inspections, sky equality',
          db['sky_codes_exact_in_original_views'], round(db['elapsed_s'], 3), flush=True)


if __name__ == '__main__':
    run(sys.argv[sys.argv.index('--')+1])
