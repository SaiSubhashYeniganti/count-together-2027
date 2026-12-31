"""Native Times Square. The 166 polished scene, with a 1920 x 1080 gate."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'square'/'shot'))
import fac166polish as polish
from fac166 import (eve, pl, bpy, drum, check, sha, GPU, FRAME, SHUTTER,
                    station, world_to_camera_view)
from functools import lru_cache
from math import sqrt
import hashlib
import json
import os
import tempfile
import time
import numpy as np

W, H = 1920, 1080
S = 3


@lru_cache(1)
def psf(h,w,width):
    # The 166 sensor core stays in detector pixels. Preserve the angular
    # spread and energy of the three wider optical lobes at the new pitch.
    s = np.fft.fftfreq(h)[:,None]**2+np.fft.rfftfreq(w)[None,:]**2
    def core(r):
        return np.exp(-2*np.pi**2*s*(r*width)**2)
    return (.936*core(.362)+.042*core(1.45*S)+.016*core(5.8*S)
            +.006*core(21.*S)).astype('f')


def lens(v,width):
    n = 62*S
    p = np.pad(v,((n,n),(n,n),(0,0)),mode='reflect')
    h,w = p.shape[:2]
    y = np.fft.irfft2(np.fft.rfft2(p,axes=(0,1))*psf(h,w,width)[:,:,None],
                      s=(h,w),axes=(0,1)).real
    return np.maximum(y[n:-n,n:-n],0.).astype('f')


def expose(scene,path,j):
    scene.render.filepath = str(path.resolve())
    check()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Incomplete exposure')
    raw = pl.negative(path)
    path.unlink()
    if raw.shape!=(H,W,3) or not np.isfinite(raw).all():
        raise RuntimeError('Invalid native negative')
    # Optical veil in the original gate coordinates, sampling pixel centres.
    y,x = np.mgrid[:H,:W].astype('f')
    x = (x+.5)/S-.5
    y = (y+.5)/S-.5
    air = 1.+1.02*np.exp(-((x-337.)**2+(y-193.)**2)/(156.**2))
    raw = raw*.978+air[:,:,None]*np.array([.0099,.0127,.0228],dtype='f')
    return eve.glass99.film(raw,j,ev=eve.take.EV,aperture=eve.take.APERTURE,grain=.641)


def main():
    tag,first,stop = sys.argv[sys.argv.index('--')+1:]
    first,stop = int(first),int(stop)
    request = Path(os.environ['NY27_REQUEST_FILE'])
    if (not tag.startswith('fac167') or not tag.isalnum()
            or json.loads(request.read_text())['request']!=tag
            or not 144<=first<stop<=192):
        raise RuntimeError('Wrong request or movie frame interval')
    out = Path('records')/tag
    out.mkdir(parents=True,exist_ok=False)
    began = time.monotonic()
    eve.take.strokes = eve.lettering
    eve.take.marquee = eve.west
    eve.take.SAMPLES = 1024
    eve.take.APERTURE = 1.21
    eve.take.EV = -.258
    eve.glass99.lens = lens
    scene = eve.setup()
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    cam = station(scene)
    rig = polish.Lamps(cam.location.copy())
    world = polish.Square()
    log = dict(edition=167,source='fac166polish',request=tag,request_sha=sha(request),
               job=os.environ['NY27_JOB_ID'],gpu=GPU,device=check(),denoiser='GPU OIDN',
               samples=eve.take.SAMPLES,fps=24,dimensions=[W,H],
               clock='k = j + 72, original f = j - 24',requested=list(range(first,stop)),
               gate_mm=36.,shutter=SHUTTER,stop=2.061,aperture=eve.take.APERTURE,
               ev=eve.take.EV,assembly=rig.record,movement=sha(FRAME),frames=[])
    print('READY fac167',tag,check(),len(rig.cells),flush=True)
    with tempfile.TemporaryDirectory() as root:
        for k in range(first,stop):
            start = time.monotonic()
            j = k-72
            scene.frame_set(j)
            drive = rig.step(j)
            world.step(j)
            bpy.context.view_layer.update()
            centre = drum.centre(j)
            if (rig.root.matrix_world.translation-centre).length>.00005:
                raise RuntimeError('Lost guided travel')
            u,v,d = world_to_camera_view(scene,cam,centre)
            rad = (W*cam.data.lens/36.)*drum.RADIUS/sqrt(d*d-drum.RADIUS**2)
            report = dict(j=j,k=k,number=8 if j<96 else 7,eye=list(cam.location),
                          rotation=list(cam.rotation_quaternion),lens_mm=cam.data.lens,
                          focus_m=cam.data.dof.focus_distance,centre_m=list(centre),
                          centre_px=[W*u,H*(1.-v)],radius_px=rad,drive=drive)
            rgb = expose(scene,Path(root)/'negative.exr',j)
            png = out/f'{k:04d}.png'
            pl.save(png,rgb)
            decoded = np.rint(255.*pl.negative(png)).astype('uint8')
            if decoded.shape!=(H,W,3) or not np.array_equal(decoded,rgb):
                raise RuntimeError('RGB print differs on disk')
            report.update(png=sha(png),rgb=hashlib.sha256(decoded.tobytes()).hexdigest(),
                          seconds=round(time.monotonic()-start,3))
            log['frames'].append(report)
            print('EXPOSED fac167',k,report['centre_px'],rad,report['seconds'],flush=True)
    check()
    log['elapsed'] = round(time.monotonic()-began,3)
    (out/'take.json').write_text(json.dumps(log,allow_nan=False,indent=1))
    print('COMPLETE fac167',tag,len(log['frames']),log['elapsed'],flush=True)


if __name__=='__main__':
    main()
