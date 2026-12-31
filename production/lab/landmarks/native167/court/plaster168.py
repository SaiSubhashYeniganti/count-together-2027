"""168. Preserve actual focus and original returned pixels. Keep the lime coat through the focus pull."""
import os, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import (P, HERE, EDL, shots, job, previous, archive, sha, require, verified, gate)
verified()
import importlib, json, tempfile, time, zipfile
import bpy, _cycles, OpenImageIO as oi
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import finishes, coats

sys.path.insert(0, str(P.cwd() / 'src'))
import studio as st


def source(take, temp):
    path, settings = archive(take)
    # Only the scene modules are needed. The old launchers stay in the
    # archive. Use the current guarded studio module for Cycles and CUDA.
    with zipfile.ZipFile(path) as z:
        for entry in z.namelist():
            p = P(entry)
            if len(p.parts) != 2 or p.parts[0] != 'src' or p.suffix != '.py':
                continue
            if p.name in ('studio.py', 'take.py'):
                continue
            with (temp / p.name).open('xb') as dst:
                dst.write(z.read(entry))
    sys.path.insert(0, str(temp))
    return settings


def require_cuda(scene):
    verified()
    st.before_exposure()
    prefs = bpy.context.preferences.addons['cycles'].preferences
    require(prefs.compute_device_type == 'CUDA' and [d.type for d in prefs.devices if d.use] == ['CUDA']
            and (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage,
                 scene.render.fps, scene.render.fps_base) == (1920, 1080, 100, 24, 1.)
            and scene.render.use_motion_blur and scene.cycles.use_denoising
            and scene.cycles.denoiser == 'OPENIMAGEDENOISE' and scene.cycles.denoising_use_gpu,
            'CUDA, shutter, cadence, gate or denoiser changed.')


def setup(settings):
    require(bpy.app.version == (5, 3, 1) and _cycles.set_device_override('CUDA'),
            'Expected pinned Blender 5.3.1 and verified CUDA.')
    s = st.init(1920, settings['samples'], True, False, settings['shutter'], True)
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'CUDA'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == 'CUDA'
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu = True
    s.render.fps_base = 1.
    require_cuda(s)
    return s


def layers(path):
    fi = oi.ImageInput.open(str(path))
    require(fi is not None, 'The Cycles negative is missing.')
    spec = fi.spec()
    channels = list(spec.channelnames)
    image = fi.read_image(format=oi.FLOAT)
    fi.close()
    require(image.shape[:2] == (1080, 1920), 'Wrong multilayer gate.')
    def collect(name):
        idx = []
        for suffix in 'RGB':
            matches = [i for i, value in enumerate(channels)
                       if value.endswith('.' + name + '.' + suffix) or value == name + '.' + suffix]
            require(len(matches) == 1, 'Channel mismatch ' + name + ' ' + repr(channels))
            idx.append(matches[0])
        data = np.ascontiguousarray(image[:, :, idx])
        require(np.isfinite(data).all(), 'Non-finite samples in ' + name)
        return data
    return collect('Combined'), {name: collect(name) for name in finishes.FIELDS}


def net_bounds(s, f):
    # Leave the complete grid untouched, even between adjacent caps. Margin
    # accounts for defocus, the filter width, and motion across the shutter.
    o = bpy.data.objects['The wire at midnight']
    points = [world_to_camera_view(s, s.camera, o.matrix_world @ Vector((x, y, z)))
              for x in (-.5, .5) for y in (-.073, .045) for z in (-1.085, .032)]
    px = [p.x * 1920. for p in points]
    py = [(1. - p.y) * 1080. for p in points]
    pad = 3*(15 if f >= 218 else 7)
    box = [max(0, int(min(px))-pad), max(0, int(min(py))-pad),
           min(1920, int(max(px))+pad+1), min(1080, int(max(py))+pad+1)]
    a, b, c, d = box
    mask = np.zeros((1080, 1920), bool)
    if c > a and d > b:
        mask[b:d, a:c] = True
    return box, mask


def transition(x, a, b):
    w = np.clip((x-a)/(b-a), 0., 1.)
    return w*w*(3.-2.*w)


def appearance(negative, pellicle):
    # The original display transform and toe. No dither or simulated grain
    # enter this differential. The original print carries those unaltered.
    rgb = np.ascontiguousarray(negative * pellicle.mask(1080, 1920) * (2.**(-.384)), dtype='f')
    pellicle.processor('AgX', '').applyRGB(rgb)
    y = rgb[:, :, 0]*.265 + rgb[:, :, 1]*.628 + rgb[:, :, 2]*.107
    toe = np.exp(-np.maximum(0., y/.067)**3)
    return (rgb * (.989 - .971*toe[:, :, None]) + .011)*255.


from functools import lru_cache


@lru_cache(3)
def hd_kernel(h, w):
    k = np.fft.rfftfreq(w)[None,:]**2 + np.fft.fftfreq(h)[:,None]**2
    return sum(gain*np.exp((-2.*np.pi**2*(3*sigma)**2)*k)
               for gain,sigma in ((.6,1.2),(.3,5.),(.1,16.))).astype('f')


def hd_diffusion(scene, weight):
    # Identical angular diffusion at triple sample density.
    pad = 168
    m = np.pad(scene, ((pad,pad),(pad,pad),(0,0)), mode='reflect')
    h,w = m.shape[:2]
    z = np.fft.irfft2(np.fft.rfft2(m,axes=(0,1))*hd_kernel(h,w)[:,:,None],
                      s=(h,w),axes=(0,1)).real
    return scene*(1.-weight) + z[pad:-pad,pad:-pad,:]*weight


def detail(combined, candidate, fields, protected, f, pellicle):
    # All coefficients were chosen in surface space. No neighbourhood of
    # the print is sharpened, reshaped, relit or used as a texture.
    old_fields = finishes.FIELDS[:3]
    old_cover = sum(fields[k][:,:,2] for k in old_fields)
    garden_cover = sum(fields[k][:,:,2] for k in finishes.FIELDS[3:])
    total = old_cover + garden_cover
    require(total.min() >= -.005 and total.max() <= 1.005, 'Invalid AOV coverage.')
    # Reject the boundary of any object, including obscuring cloth or paper.
    # A hard change of material can never bleed onto the adjacent surface.
    def inside(coverage):
        p = np.pad(coverage, 1, mode='edge')
        adjacent = np.minimum.reduce((p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]))
        inner = transition(adjacent, .36, .948)
        inner[protected] = 0.
        return inner
    domestic, garden = inside(old_cover), inside(garden_cover)
    # The support around the count is rectangular. Begin the falloff
    # before the holdout to prevent a rectangular change of paint.
    taper=np.ones_like(total)
    if protected.any():
        yy,xx=np.where(protected)
        y,x=np.ogrid[:1080,:1920]
        dx=np.maximum(0,np.maximum(xx.min()-x,x-xx.max()))
        dy=np.maximum(0,np.maximum(yy.min()-y,y-yy.max()))
        taper=transition(np.hypot(dx,dy),.0,25.5).astype('f')
    # Retain the actual rack. In the far plane a little residual fine
    # contrast can look too sharp when the lens is set on the blower.
    lens=bpy.context.scene.camera.data
    # Blur and trail drive dimensionless curves in the original 640-wide lens units.
    blur=(lens.lens**2/(lens.dof.aperture_fstop*1000.))*(640./lens.sensor_width)
    blur*=abs(1./max(.1,lens.dof.focus_distance)-1./5.8)
    resolved=1.-.61*transition(blur,.7,4.1)
    weight = np.zeros_like(total)
    paired = np.zeros_like(total)
    support = np.zeros_like(total, dtype=bool)
    former = np.zeros_like(total, dtype=bool)
    groups = {}
    for field, changes in zip(finishes.FIELDS, ((.306,.139,.995),(.215,.324,.774),(.217,.149,.862),
                                                (.066,.083,.908),(.268,.197,.892),(.418,.293,.943))):
        inner = domestic if field in old_fields else garden
        r, g, cover = np.moveaxis(fields[field], -1, 0)
        eligible = (cover >= .978) & (inner > 0.)
        if f in (152, 188) and field != 'Petal166':
            require((cover > .2).any(), 'No visible ' + field + ' on the matched test.')
        groups[field] = dict(covered_samples_px=float(cover.sum()), eligible_px=int(eligible.sum()),
                             pass_sha256=sha(fields[field].tobytes()))
        strength = (changes[0]*(2.*r-cover) + changes[1]*(2.*g-cover))
        amount = np.clip(strength, -.42, .49) * transition(cover, .978, .999) * inner * resolved
        weight[eligible] += amount[eligible]
        paired[eligible] = changes[2]*transition(cover[eligible], .978, .999)*inner[eligible]
        if field in ('Leaf166','Petal166','Cotton166'):
            paired[eligible]*=.44+.56*resolved
        support |= eligible
        if field in old_fields:
            former |= eligible

    # Matched CUDA control uses the archived scene, shutter, focus, seed and
    # print exposure. Only the local difference in the unscattered component
    # is transferred. Every photon outside the material footprint stays fixed.
    a = np.maximum(0., combined)
    old = hd_diffusion(a, .081)
    # The reference is the native first render in this same exposure.
    archived = pellicle.printframe(old, f, ev=-.384, glow=0., grain=.593)
    prior = appearance(old, pellicle)
    raw_change = np.maximum(0., candidate)-a
    # Suppress noise in deep shadow and limit isolated glossy outliers.
    # Paired negatives use identical shutter paths, radiance and lamp cues.
    plaster=fields['Lime165'][:,:,2]>=.978
    maximum=np.where(plaster,3.04,1.86).astype('f')
    diff = np.clip(raw_change, -.69*a, maximum[:,:,None]*a+.00127)
    relative = np.abs(diff).mean(axis=2) / (.002 + a.mean(axis=2))
    confidence = .26+.74*transition(relative,.012,.109)
    radiance = (a*weight[:,:,None] + diff*(paired*confidence)[:,:,None])*taper[:,:,None]
    now = appearance(np.maximum(.0, old + .919*radiance), pellicle)
    prev_path, rec = previous(f)
    # First-hit eligibility is measured anew on the actual exposure. Unchanged
    # quantised 165 pixels are not holes in an otherwise continuous wall.
    require(not np.any(former & (old_cover < .978)), 'Invalid fresh building coverage.')
    additions = support & ~former
    require(not np.any(additions & (garden_cover < .978)), 'Unexpected new eligibility.')
    bound=np.where(plaster,45.,31.).astype('f')[:,:,None]
    residual = np.rint(bound*np.tanh((now-prior) / bound)).astype(np.int16)
    # The image itself never enters this kernel. Restrict new surfaces to
    # the interior of the measured first-hit area. The archived camera has
    # a genuine focus throw and an upward sweep. At those instants the width
    # of the photographed boundary is greater than one display pixel.
    # Treat motion in screen pixels at the centre of the original lens.
    def rotation(p):
        base=144 if f<192 else 192
        series=json.loads((prev_path.parent/'report.json').read_text())['frames']
        return np.asarray(series[int(np.clip(p-base,0,47))]['camera']['rotation'],dtype=np.float64)
    before,after=rotation(f-1),rotation(f+1)
    cosine=abs(float((before@after)/(np.linalg.norm(before)*np.linalg.norm(after))))
    trail=np.arccos(min(1.,cosine))*640.*lens.lens/lens.sensor_width*bpy.context.scene.render.motion_blur_shutter
    haze=float(transition(np.hypot(trail,blur),.56,4.41))
    def margin(kind,radii):
        # Progressive inward roll-off. Do not cross a wire, balcony edge,
        # curtain or doorway and never extend the permitted coverage.
        p=(support & kind).astype('f')
        m=np.pad(p,((1,0),(1,0)),mode='edge').cumsum(0).cumsum(1)
        full=p.copy()
        v=np.arange(1080)[:,None]
        h=np.arange(1920)[None,:]
        for r,gain in radii:
            r *= 3
            left=np.maximum(0,h-r);right=np.minimum(1920,h+r+1)
            top=np.maximum(0,v-r);bottom=np.minimum(1080,v+r+1)
            count=m[bottom,right]-m[bottom,left]-m[top,right]+m[top,left]
            frac=count/((bottom-top)*(right-left))
            full*=1.-gain*(1.-transition(frac,.533,.992))
        return full
    field_edge=margin(plaster,[(1,.66),(3,.76),(6,.65),(10,.37+.38*haze)])
    other_edge=margin(~plaster,[(1,.39),(3,.28+.49*haze),(6,.76*haze)])
    # Material strength attenuates continuously through the real rack and tilt.
    envelope=(field_edge+other_edge)*(1.-.754*haze)
    envelope*=1.-.47*transition(trail,3.9,10.7)
    # Retain the original reference response, including the full foreground rack.
    reference_residual=np.rint(residual.astype('f')*envelope[:,:,None]).astype(np.int16)
    # Lime has already passed through the real shutter and lens in both renders.
    # Keep its low-frequency pigmentation while defocused. Use the exact 167
    # accumulator for in-focus frames, and do not modify other material layers.
    wall=plaster & support & ~protected
    lens_mix = float(transition(blur,.665,1.61))
    lime_light = diff*paired[:,:,None]*confidence[:,:,None] + a*(weight/resolved)[:,:,None]
    full=appearance(np.maximum(0.,old+.919*lime_light*taper[:,:,None]),pellicle)
    full_res=bound*np.tanh((full-prior)/bound)
    # AOVs already carry spatial bokeh. Keep the protection for every edge
    # but don't attenuate the whole plaster sheet with the depth change.
    fixed_edge=margin(plaster,[(1,.66),(3,.76),(6,.65),(10,.37)])
    surface=np.rint(full_res*fixed_edge[:,:,None]).astype(np.int16)
    residual=reference_residual.copy()
    residual[wall]=np.rint(reference_residual[wall]*(1.-lens_mix)+surface[wall]*lens_mix).astype(np.int16)
    residual[~support] = 0
    out = np.clip(archived.astype(np.int16) + residual, 0, 255).astype(np.uint8)
    changed = np.any(out != archived, axis=2)
    delta = np.abs(out.astype(np.int16)-archived.astype(np.int16))
    for field in finishes.FIELDS:
        chosen = changed & (fields[field][:,:,2] >= .978)
        groups[field].update(changed_px=int(chosen.sum()),
                             mean_abs_changed=float(delta[chosen].mean()) if chosen.any() else 0.)
    require(not np.any(changed & ~support) and not np.any(changed & protected)
            and not np.any(changed & (total < .978)), 'Outside the material footprint.')
    if f < 220:
        require(int(changed.sum()) > 80, 'Insufficient visible building surfaces at ' + str(f))
    idx = np.where(changed)
    bounds = ([int(idx[1].min()), int(idx[0].min()), int(idx[1].max())+1, int(idx[0].max())+1]
              if len(idx[0]) else None)
    proof = dict(fields=groups, footprint_px=int(support.sum()), changed_px=int(changed.sum()),
                 previous_camera=rec['camera'], qualifying_cloth_garden_px=int(additions.sum()),
                 bounds=boundaries(bounds), max_change=int(delta.max()),
                 mean_abs_changed=float(delta[changed].mean()) if changed.any() else 0.,
                 outside_mask_changed=int((changed & ~support).sum()),
                 count_changed=int((changed & protected).sum()), minimum_coverage=.978,
                 footprint_sha256=sha(np.packbits(support).tobytes()),
                 outside_source_sha256=sha(archived[~support].tobytes()),
                 outside_result_sha256=sha(out[~support].tobytes()),
                 surface_margin=dict(blur=float(blur),trail=float(trail),haze=float(haze)),
                 control=dict(rgb=sha(archived.tobytes()), method='native paired original, same pixel grid'))
    # Only the material correction is applied to the original *native* pixels.
    # No changes to the optical blur, backing, highlights, or passing blower.
    source=prior_frame(f+96)
    add=residual-reference_residual
    # Suppress quantisation of the soft material difference within the lens footprint.
    amt=wall.astype('f')
    raw=add.astype('f')*amt[:,:,None]
    for axis in [0,1]:
        raw=(np.roll(raw,-2,axis)+4*np.roll(raw,-1,axis)+6*raw+4*np.roll(raw,1,axis)+np.roll(raw,2,axis))*(1./16)
    add=np.rint(raw).astype(np.int16)
    add[~wall]=0
    out=np.clip(source.astype(np.int16)+add,0,255).astype(np.uint8)
    edit=np.any(out!=source,axis=2)
    require(not (edit & (~wall|protected)).any(),'A pixel outside lime changed')
    proof['wall_fix']=dict(original_rgb=sha(source.tobytes()),changed=int(edit.sum()),mix=lens_mix,
        outside=int((edit & ~wall).sum()),count=int((edit & protected).sum()),control=sha(source[~wall].tobytes()),result=sha(out[~wall].tobytes()))
    return out, proof

def prior_frame(k):
    o=next(x for x in json.loads(P('records/order167r.json').read_text()) if x['first']<=k<x['stop'])
    root=P('/export167')/o['job']
    row=json.loads((root/'seg.json').read_text())['frames'][k-o['first']]
    path=root/'sources'/f'{k:04d}.png'
    require(row['k']==k and row['png']==gate.sha(path),'Wrong original native source')
    inp=oi.ImageInput.open(str(path))
    a=inp.read_image(format=oi.UINT8)
    inp.close()
    require(a.shape==(1080,1920,3) and row['rgb']==sha(a.tobytes()),'Original native pixels')
    return a


def boundaries(bounds):
    return dict(xyxy_exclusive=bounds)


def camera(s):
    c = s.camera
    return dict(location=list(c.location), rotation=list(c.rotation_quaternion), lens=c.data.lens,
                sensor=c.data.sensor_width, fstop=c.data.dof.aperture_fstop,
                focus=c.data.dof.focus_distance, shutter=s.render.motion_blur_shutter)


def matched_camera(a, b):
    return set(a)==set(b) and all(np.allclose(a[k], b[k], atol=.000015, rtol=0.) for k in a)


def run(tag, lo, hi, take, temp):
    frames = job(tag, lo, hi, take)
    method, first, stop, a, b, expected = EDL[take]
    settings = source(take, temp)
    s = setup(settings)
    mod, fn = method.split('.')
    module = importlib.import_module(mod)
    require(P(module.__file__).resolve().parent == temp, 'Wrong setup source.')
    getattr(module, fn)()
    import pellicle, surface
    counts = (len(bpy.data.objects), len(bpy.data.materials), len(st.dynamic), len(surface.surfaces))
    require(counts == expected, 'Archived assembly differs ' + repr((counts, expected)))
    require(P(pellicle.__file__).resolve().parent == temp, 'Wrong camera operator.')
    print('READY ', tag, take, method, counts, frames, flush=True)
    note = finishes.install()
    # Same support keys, shape sampling order, world light cues and focus
    # evaluation as the original pellicle.camera operator for these setups.
    st.animate(range(a-9, b+9))
    fmt = s.render.image_settings
    fmt.media_type = 'MULTI_LAYER_IMAGE'
    if fmt.file_format != 'OPEN_EXR_MULTILAYER':
        fmt.file_format = 'OPEN_EXR_MULTILAYER'
    fmt.use_exr_interleave = True
    fmt.color_depth = '16'
    fmt.exr_codec = 'ZIP'
    s.cycles.samples = max(192, settings['samples'])
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_animated_seed = False
    require(s.cycles.seed == 817, 'Unexpected source seed.')
    output = P('records') / tag
    output.mkdir(exist_ok=True)
    samples = []
    negative = temp / 'passes.exr'
    for f in frames:
        require(first <= f < stop < 241, 'Wrong exposure range.')
        before = time.monotonic()
        for callback in surface.surfaces:
            callback(f)
        s.frame_set(f)
        st.pose(f)
        for callback in pellicle.frameset:
            callback(f, settings['shutter'])
        bpy.context.view_layer.update()
        require_cuda(s)
        pose = camera(s)
        require(abs(pose['shutter'] - settings['shutter']) < 1.e-6, 'Wrong original shutter.')
        box, net = net_bounds(s, f)
        require(matched_camera(pose,previous(f)[1]['camera']), 'Changed 165 camera, focus or shutter.')
        if f+96<286:
            o=next(x for x in json.loads(P('records/order167r.json').read_text()) if x['first']<=f+96<x['stop'])
            root=P('/export167')/o['job']/'sources'
            key=f'{f+96:04d}.png'
            base=prior_frame(f+96)
            target=output/key
            __import__('shutil').copyfile(root/key,target)
            row=json.loads((root/'take.json').read_text())['frames'][f+96-o['first']]
            row.update(wall_fix=dict(original_rgb=row['rgb'],changed=0,mix=0.,outside=0,count=0,control=row['rgb'],result=row['rgb']))
            samples.append(row)
            print('COURT_EXPOSED',f,'unaffected original',flush=True)
            continue
        s.render.filepath = str(negative)
        bpy.ops.render.render(write_still=True)
        require_cuda(s)
        beauty, fields = layers(negative)
        negative.unlink()
        lights = [(o.name,tuple(o.matrix_world.translation),o.data.energy) for o in bpy.data.objects if o.type=='LIGHT']
        coats.select(True)
        require_cuda(s)
        bpy.ops.render.render(write_still=True)
        require_cuda(s)
        revised, _ = layers(negative)
        negative.unlink()
        coats.select(False)
        require(matched_camera(camera(s),pose) and s.frame_current==f and lights==[
            (o.name,tuple(o.matrix_world.translation),o.data.energy) for o in bpy.data.objects if o.type=='LIGHT'],
            'A light or camera changed during the paired exposure.')
        finished, stats = detail(beauty, revised, fields, net, f, pellicle)
        target = output / f'{f+96:04d}.png'
        require(not target.exists(), 'Duplicate finished frame.')
        pellicle.save(target, finished)
        inp = oi.ImageInput.open(str(target))
        decoded = inp.read_image(format=oi.UINT8)
        inp.close()
        require(decoded.shape == (1080, 1920, 3) and np.array_equal(decoded, finished), 'PNG round-trip failed.')
        row = dict(f=f, k=f+96, source_k164=f+144, take=take, camera=pose, net_xyxy=box, 
                   source_rgb=stats['control']['rgb'], png=gate.sha(target), rgb=sha(decoded.tobytes()),
                   seconds=time.monotonic()-before, **stats)
        samples.append(row)
        print('COURT_EXPOSED', f, stats['footprint_px'], stats['changed_px'], row['seconds'], flush=True)
    verified()
    data = dict(tag=tag, first=int(lo), stop=int(hi), fps=24, width=1920, height=1080,
                provider="Modal", device="CUDA", job_id=os.getenv("NY27_JOB_ID"), take=take, gpu=gate.GPU, method=method, original=shots[take]['checks'],
                original_counts=counts, original_conditions=settings, control_samples=s.cycles.samples,
                archived_range=[a, b], finish=note, frames=samples)
    with (output / 'take.json').open('x') as file:
        json.dump(data, file, allow_nan=False)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    require(len(args) == 4, 'Expected request, first, stop and take.')
    with tempfile.TemporaryDirectory(prefix='court167-') as folder:
        run(*args, P(folder).resolve())
