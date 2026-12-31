"""Isolated, stationary London Eye. See Meter03.md for the two comparisons."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'arrival'), str(Path('src').resolve())]
import guard99
from guard99 import GPU, sha, verified

import hashlib
import json
import os
import time
import bpy
import numpy as np
from mathutils import Vector
import studio as st
import pellicle
import wheel
import beam02


OUT = Path('records/meter03')
OLD = Path('records/cloud/timing152c')
PREFIX = 'Production/Midnight/'
STOPS = (0, 2, 3, 4, 5)
SKY = .027
TINT = '97AFD1'
VIEWS = {
    'front': ((0., -385., 67.), (0., 0., 68.), 51., 9.),
    'side': ((168., -328., 74.), (0., 0., 68.), 49., 9.),
    'capsule': ((87., -43., 67.), (61., 0., 70.), 71., 13.),
}
PATCH = (568, 156, 616, 204)  # left, top, right exclusive, bottom exclusive
QUANTILES = (1, 10, 50, 90, 99, 100)
WEIGHTS = np.array((.2126, .7152, .0722), dtype=np.float64)


def gpu():
    if verified() != GPU:
        raise RuntimeError('Voyager device changed. Pause and notify the owner.')
    st.before_exposure()


def digest(array):
    return hashlib.sha256(array.tobytes(order='C')).hexdigest()


def previous():
    """Check the historical evidence on the worker before taking any new readings."""
    receipt = OLD / 'run.json'
    run = json.loads(receipt.read_text())
    if (run['remote'] != 'Voyager' or run['request'] != 'timing152c' or run['rc']
            or run['blender'] != '5.3.1' or not run['gpu'].startswith('GPU-')
            or run['request_sha'] != '883db86e9e2ec03a01f43ec39a0bca6a913da3add9fe3fbdfdc862e1a180a728'):
        raise ValueError('Unexpected pins02 receipt')
    paths = [Path(m.__file__) for m in (guard99, st, pellicle, beam02, wheel)]
    paths.append(HERE.parent / 'arrival' / 'pins02.py')
    inputs = {}
    for path in paths:
        name = path.resolve().relative_to(Path.cwd().resolve()).as_posix()
        inputs[name] = sha(path)
        if inputs[name] != run['inputs'][PREFIX + name]:
            raise ValueError('Changed control source ' + name)
    inputs[Path(__file__).resolve().relative_to(Path.cwd().resolve()).as_posix()] = sha(__file__)
    inputs[str(receipt)] = sha(receipt)

    def archived(name):
        key = PREFIX + 'records/apparatus/' + name
        path = OLD / 'files' / key
        inputs[str(path)] = sha(path)
        if run['outputs'][key] != [path.stat().st_size, inputs[str(path)]]:
            raise ValueError('Changed archive ' + key)
        return path

    prior = json.loads(archived('lit.json').read_text())
    if (prior['gpu'], prior['job'], prior['worker_request']) != (
            run['gpu'], run['request_id'], run['request_sha']):
        raise ValueError('Mismatch between old assembly and receipt')
    pairs = {}
    for row in prior['rows']:
        key = row['case'].removeprefix('lit-')
        eye, target, fl, fn = VIEWS[key]
        if (tuple(row['eye']), tuple(row['centre']), row['fl'], row['fn'], row['ev'],
                row['n_samples'], row['settings']['params']) != (eye, target, fl, fn, 0, 960, {}):
            raise ValueError('Old instrument settings changed')
        p = archived(row['case'] + '.png')
        codes = np.rint(pellicle.negative(p)*255.).astype(np.uint8)
        if sha(p) != row['png'] or digest(codes) != row['rgb']:
            raise ValueError('Old print does not reproduce its receipt')
        pairs[key] = (row, codes)
    if set(pairs) != {'front', 'side'}:
        raise ValueError('Missing matched views')
    return inputs, prior, pairs


def setup():
    """Preserve the pins02 lit assembly, lens gate, sampling and half-float format."""
    s = st.init(640, 960, True, False, 0., False)
    gpu()
    c = s.cycles
    c.max_bounces = 15
    c.glossy_bounces = 9
    c.transmission_bounces = 12
    c.diffuse_bounces = 3
    c.sample_clamp_indirect = 0.
    c.filter_width = 1.31
    c.blur_glossy = .05
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    s.render.image_settings.color_mode = 'RGB'
    s.render.use_motion_blur = False
    st.sky('6D7892', .091)
    sky = st.sky(TINT, SKY)
    assembly = beam02.build()
    if assembly['gpu'] != GPU or bpy.app.version[:3] != (5, 3, 1):
        raise RuntimeError('Unexpected worker or Blender build')
    if any(o.type == 'LIGHT' for o in s.objects) or s.render.film_transparent:
        raise ValueError('Expected the opaque background and attached luminous surfaces only')
    settings = {k: getattr(c, k) for k in (
        'device', 'samples', 'seed', 'use_animated_seed', 'use_adaptive_sampling',
        'use_denoising', 'max_bounces', 'glossy_bounces', 'transmission_bounces',
        'diffuse_bounces', 'sample_clamp_indirect', 'sample_clamp_direct', 'filter_width',
        'blur_glossy', 'caustics_reflective', 'caustics_refractive')}
    prefs = bpy.context.preferences.addons['cycles'].preferences
    settings['enabled'] = [(d.name, d.type) for d in prefs.devices if d.use]
    return s, sky, assembly, settings


def material_class(obj, face):
    """First visible surface at the ideal pupil centre, for measurements only."""
    if obj.type != 'MESH' or face < 0 or face >= len(obj.data.polygons):
        return 'other'
    slot = obj.data.polygons[face].material_index
    mat = obj.material_slots[slot].material
    name = mat.name.removeprefix('Eye | ') if mat else ''
    mesh = obj.data.name.removeprefix('Eye | ')
    if name.startswith('QLX '):
        return 'rim aperture'
    if name == 'Downward cabin diffuser':
        return 'cabin aperture'
    if name == 'Cool white topcoat':
        if mesh == 'Tube lattice and ties':
            return 'white webs'
        if mesh == 'Three polygonal chords':
            return 'white chords'
    if mesh == 'Curved glazing and belly':
        return {'Curved laminate': 'pod glass', 'Pod fairing': 'pod casing',
                'Roof sun band': 'roof glass'}.get(name, 'other')
    if mesh == 'Mounting rings':
        return 'pod carriers'
    if mesh == 'Grip strips and collectors':
        return 'outer track'
    if mesh == 'Main prestressed spokes' and name == 'Spiral strand':
        return 'spokes'
    if name == 'Bond line':
        return 'seals'
    return 'other'


def probe(s, key):
    """Sample a fixed grid once, reused for all measurements at this station."""
    graph = bpy.context.evaluated_depsgraph_get()
    cam = s.camera
    centre = cam.matrix_world.translation.copy()
    q = cam.matrix_world.to_quaternion()
    gate = cam.data.sensor_width
    if (gate, cam.data.sensor_fit, cam.data.type, cam.data.shift_x, cam.data.shift_y,
            s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage,
            s.render.pixel_aspect_x, s.render.pixel_aspect_y) != (
            36., 'HORIZONTAL', 'PERSP', 0., 0., 640, 360, 100, 1., 1.):
        raise ValueError('Probe projection requires the original inspection gate')
    length = cam.data.lens*640/gate

    def cast(x, y):
        ray = q @ Vector((x+.5-320., 180.-y-.5, -length)).normalized()
        ok, _, _, face, obj, _ = s.ray_cast(graph, centre, ray, distance=cam.data.clip_end)
        return material_class(obj.evaluated_get(graph), face) if ok else 'open'

    x0, y0, x1, y1 = PATCH
    for y in range(y0, y1, 6):
        for x in range(x0, x1, 6):
            if cast(x, y) != 'open':
                raise ValueError('Sky check is obstructed in ' + key)
    close = key == 'capsule'
    left, top, right, bottom, step = (166, 2, 450, 359, 3) if close else (152, 8, 492, 344, 4)
    classes = {}
    for y in range(top, bottom, step):
        for x in range(left, right, step):
            if not close and (x-320)**2 + (y-175)**2 < 96**2:
                continue
            classes[x, y] = cast(x, y)
    points = {}
    for (x, y), label in classes.items():
        if label in ('open', 'other'):
            continue
        points.setdefault(label, []).append((x, y))
        if close and all(classes.get(p) == label for p in
                         ((x-step, y), (x+step, y), (x, y-step), (x, y+step))):
            points.setdefault(label + ' interior', []).append((x, y))
        if not close and label in ('white webs', 'white chords'):
            points.setdefault(label + (' left' if x < 320 else ' right'), []).append((x, y))
    if not points:
        raise ValueError('The geometry grid found no supported surfaces')
    indices = {label: tuple(np.asarray(xy, dtype=np.int32).T[::-1]) for label, xy in points.items()}
    report = dict(grid=(left, top, right, bottom, step), central_exclusion_px=0 if close else 96,
                  grid_rays=len(classes), xy=points, sky_clear_samples=64,
                  gate_mm=gate, focus_m=cam.data.dof.focus_distance, camera=VIEWS[key])
    return report, indices


def radiance(s, name):
    path = OUT / (name + '.exr')
    s.render.filepath = str(path.resolve())
    bpy.context.view_layer.update()
    gpu()
    start = time.monotonic()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Incomplete exposure ' + name)
    gpu()
    raw = pellicle.negative(path)
    if raw.shape != (360, 640, 3) or not np.isfinite(raw).all():
        raise ValueError('Unexpected linear image')
    info = dict(file=path.name, sha256=sha(path), decoded_f32=digest(raw),
                elapsed_s=time.monotonic()-start,
                pins02_channel_quantiles=np.percentile(raw, (0, 50, 95, 99, 99.9, 100)).tolist())
    return raw, info


def measures(raw, codes, indices):
    out = {}
    for label, yx in indices.items():
        values = raw[yx]
        paint = codes[yx]
        out[label] = dict(n=len(values),
                          raw_y=np.percentile(values @ WEIGHTS, QUANTILES).tolist(),
                          code_y=np.percentile(paint @ WEIGHTS, QUANTILES).tolist(),
                          any_ge_250=int(np.count_nonzero(paint.max(axis=1) >= 250)),
                          all_le_4=int(np.count_nonzero(paint.max(axis=1) <= 4)))
    return out


def differences(codes, other):
    diff = np.abs(codes.astype(np.int16)-other.astype(np.int16))
    return dict(different_pixels=int(np.count_nonzero(diff.max(axis=-1))),
                max_code_difference=int(diff.max()), mean_code_difference=float(diff.mean()))


def run():
    started = time.monotonic()
    inputs, prior, pairs = previous()
    s, sky, assembly, settings = setup()
    # JSON canonically expresses tuples as lists. The worker identity may differ.
    current = json.loads(json.dumps(assembly))
    same = {k: current.get(k) == prior['report'].get(k)
            for k in sorted(set(current) | set(prior['report'])) if k != 'gpu'}
    if not all(same.values()):
        raise ValueError('The lit control assembly changed ' + str(same))
    OUT.mkdir(parents=True, exist_ok=False)
    report = dict(study='London Eye / steady Beam02 gain and world irradiance',
                  units='m', shot=False, gpu=GPU, job=os.environ['NY27_JOB_ID'],
                  provider='Voyager', worker_request=sha(os.environ['NY27_REQUEST_FILE']),
                  blender=bpy.app.version_string, inputs=inputs, assembly=assembly,
                  previous_job=prior['job'], previous_fields_equal=same,
                  cycles=settings, gate_px=(640, 360), exr='RGB half',
                  sky_srgb=TINT, sky_linear_rgb=tuple(sky.inputs[0].default_value),
                  baseline_world=SKY, sky_patch_xyxy=PATCH, quantiles=QUANTILES,
                  print_settings=dict(view='AgX', glow=0, grain=0, dither_index=0),
                  cameras={}, negatives=[], prints=[], repeats={})
    grids, baseline = {}, {}
    x0, y0, x1, y1 = PATCH
    patch = np.s_[y0:y1, x0:x1, :]
    for reduction in STOPS:
        sky.inputs[1].default_value = SKY/(2**reduction)
        for key, (eye, target, fl, fn) in VIEWS.items():
            st.lens(eye, target, fl, fn=fn)
            bpy.context.view_layer.update()
            if reduction == 0:
                report['cameras'][key], grids[key] = probe(s, key)
            name = f'{key}-world{reduction}'
            raw, neg = radiance(s, name)
            neg.update(station=key, world_ev=-reduction, world_strength=sky.inputs[1].default_value)
            report['negatives'].append(neg)
            for ev in (STOPS if reduction == 0 else (reduction,)):
                series = 'matched' if reduction else 'gain'
                codes = pellicle.printframe(raw, 0, ev=ev, view='AgX', glow=0., grain=0.)
                p = OUT / f'{key}-{series}{ev}.png'
                pellicle.save(p, codes)
                if ev == 0:
                    baseline[key] = raw[patch].copy(), codes[patch].copy()
                    if key in pairs:
                        old, im = pairs[key]
                        report['repeats'][key] = dict(
                            old=old, png_equal=sha(p) == old['png'], rgb_equal=digest(codes) == old['rgb'],
                            **differences(codes, im))
                reference, old_sky = baseline[key]
                scaled = raw[patch]*(2.**ev)
                delta = np.abs(scaled-reference)
                check = dict(scene_gain_rgb_median=np.median(scaled, axis=(0, 1)).tolist(),
                             max_abs_linear_change=float(delta.max()),
                             code_rgb_median=np.median(codes[patch], axis=(0, 1)).tolist(),
                             **differences(codes[patch], old_sky))
                report['prints'].append(dict(station=key, series=series, gain_ev=ev,
                    world_ev=-reduction, negative=neg['file'], png=p.name, sha256=sha(p),
                    rgb=digest(codes), sky_vs_gain0=check,
                    probes=measures(raw, codes, grids[key])))
            print('CHECKPOINT', name, neg['elapsed_s'], 'seconds', flush=True)
    gpu()
    if len(report['negatives']) != 15 or len(report['prints']) != 27:
        raise ValueError('Incomplete steady comparisons')
    report['elapsed_s'] = time.monotonic()-started
    report['matched_sky_code_identical'] = all(
        row['sky_vs_gain0']['different_pixels'] == 0
        for row in report['prints'] if row['series'] == 'matched')
    (OUT / 'meter.json').write_text(json.dumps(report, allow_nan=False, separators=(',', ':')))
    print('CHECKPOINT', 'old RGB equality', {k: v['rgb_equal'] for k, v in report['repeats'].items()},
          'matched sky equality', report['matched_sky_code_identical'], flush=True)


if __name__ == '__main__':
    run()
