"""Native London 166. Modal CUDA only. Global film index k = j + 72."""
from pathlib import Path as P
import sys
HERE=P(__file__).resolve().parent
LAB=HERE.parent.parent
sys.path[:0]=[str(HERE),str(LAB/'hungerford'/'shot'),str(LAB/'hungerford'),
              str(LAB/'arrival'),str(LAB/'sash'),
              str(LAB),str(P('src').resolve())]
from guard99 import verified,sha,GPU
import guard99
import time,hashlib,os,json,re
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector as V
import numpy as np
import studio as st, surface, pellicle, glass167 as glass99, sea99, air, ambient4
import rigsix,timber04,wheel,beam02,meter03,meter04
import ashburn166 as ash166
import taking165 as taking,burn166 as parlour,evening166 as embankment,reach166 as reach

def check():
    if (GPU!=verified() or bpy.app.version!=(5,3,1) or not os.getenv('MODAL_TASK_ID')
            or os.getenv('NY27_PROVIDER')!='Modal'):
        raise RuntimeError('Verified Modal Blender pin required. Stop and notify owner.')
    st.before_exposure()
    on=[(d.type,d.name,d.id) for d in bpy.context.preferences.addons['cycles'].preferences.devices if d.use]
    if len(on)!=1 or on[0][0]!='CUDA' or 'L40S' not in on[0][1]:
        raise RuntimeError('Single Modal CUDA device required. Stop and notify owner.')
    c=bpy.context.scene.cycles
    r=bpy.context.scene.render
    if (r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,c.samples)!=(1920,1080,100,24,1536):
        raise RuntimeError('Native London gate, cadence or sample count changed')
    if c.use_denoising and (c.denoiser!='OPENIMAGEDENOISE' or not c.denoising_use_gpu):
        raise RuntimeError('GPU OIDN denoising required. Stop and notify owner.')
    return on

def expose(spp):
    scene=st.init(1920,spp,True,False,.548,False)
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='CUDA'
    pref.refresh_devices()
    for card in pref.devices:
        card.use=(card.type=='CUDA' and 'L40S' in card.name)
    check()
    c=scene.cycles
    c.max_bounces=13
    c.diffuse_bounces=3
    c.transmission_bounces=10
    c.transparent_max_bounces=16
    c.glossy_bounces=7
    c.sample_clamp_direct=5.25
    c.sample_clamp_indirect=5.25
    c.blur_glossy=.081
    c.caustics_reflective=False
    c.caustics_refractive=False
    c.filter_width=1.0
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_use_gpu=True
    c.seed=817
    c.use_animated_seed=False
    check()
    r=scene.render.image_settings
    r.file_format='OPEN_EXR'
    r.color_mode='RGB'
    r.color_depth='16'
    r.exr_codec='ZIP'
    return scene

def digest(v):
    return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()

def measure(scene,point):
    v=world_to_camera_view(scene,scene.camera,V(point))
    # taking165 stores all projection tolerances and marks on the original 640 x 360 chart.
    return np.array([float(v.x)*640.,360.*(1.-float(v.y))])

def run(tag,start,stop):
    start,stop=map(int,(start,stop))
    if not re.fullmatch('[a-z][a-z0-9_]{1,54}',tag) or not 192<=start<stop<=240:
        raise ValueError('Expected job name and film frames within [192,240)')
    if json.loads(P(os.environ['NY27_REQUEST_FILE']).read_bytes())['request']!=tag:
        raise ValueError('Unexpected job name')
    first,last=start-72,stop-72
    spp,control=1536,'slide'
    frames=list(range(first,last))
    out=(P('records')/tag).resolve()
    out.mkdir(parents=True,exist_ok=True)
    report=out/'take.json'
    if report.exists() or any((out/('%04d.%s'%(j+72,ext))).exists() for j in frames for ext in ('png','exr')):
        raise RuntimeError('Choose a fresh output label')
    epoch=time.monotonic()
    scene=expose(spp)
    optics=taking.fit()
    bg=reach.sky()
    water=reach.river()
    district=embankment.build()
    print('SOUTH BANK',len(bpy.data.objects),time.monotonic()-epoch,flush=True)
    wet,window=parlour.build_window(control)
    lights,board=parlour.counter()
    parlour.winter_room(control)
    st.animate(range(119,170))
    scene.frame_set(120)
    st.pose(120.)
    bpy.context.view_layer.update()
    for m in bpy.data.materials:
        if not m.node_tree:continue
        for q in m.node_tree.nodes:
            if q.type!='TEX_IMAGE':continue
            if not m.name.startswith(('Weathered joinery | scanned','Window | ')) or q.image not in [item[0] for item in ash166.USED.values()]:
                raise RuntimeError(('Unapproved image surface',m.name))
    if len(ash166.USED)!=7:raise ValueError(list(ash166.USED))
    for p in [taking.CENTRE,taking.world(0,0,70),taking.world(0,0,135)]:
        d=measure(scene,p)-taking.project(p)
        if np.linalg.norm(d)>.01:raise ValueError(('Projection error',p,d))
    print('VERIFIED PUPIL',optics,flush=True)
    files=[m.__file__ for m in (guard99,st,surface,pellicle,glass99,sea99,air,ambient4,
           rigsix,timber04,wheel,beam02,meter03,meter04,taking,parlour,embankment,reach,ash166)]
    files.append(__file__)
    shot=dict(scene='London | Six and Five',label=tag,tag=tag,edition=167,basis=166,clock='j, zero based. k=j+72, f=j-24',
              timing='164 return03 leftbay.step, f=j-24, same 0.548 shutter, steady camera',
              geometry='londonmove 163, 165 net and camera, scanned material maps on joinery and fabric only',
              material_maps={str(p.relative_to(P.cwd().resolve())):d for p,(img,d) in ash166.USED.items()},
              relative_ranges=ash166.CAL,
              first=start,stop=stop,stop_exclusive=stop,positions=list(range(start,stop)),legacy_j=frames,control=control,
              projection_units='640x360 reference chart. Multiply by 3 for native pixel coordinates.',
              maker_only=True,key_study=False,fps=24,source_rate=scene.render.fps,
              gpu=GPU,backend=check(),blender=bpy.app.version_string,provider='Modal',
              size=(1920,1080),width=1920,height=1080,samples=spp,shutter=scene.render.motion_blur_shutter,
              colour='scene linear half EXR, glass167.film AgX sRGB 8-bit RGB PNG',
              ev=4.04,psf=.62*3.,grain=.659,seed=scene.cycles.seed,
              denoised=scene.cycles.use_denoising,denoiser=scene.cycles.denoiser,
              clamp=(scene.cycles.sample_clamp_direct,scene.cycles.sample_clamp_indirect),
              job=os.environ['NY27_JOB_ID'],request_sha=sha(os.environ['NY27_REQUEST_FILE']),
              inputs={str(P(f).resolve().relative_to(P.cwd().resolve())):sha(f) for f in files},
              optics=optics,board=board,window=window,river=water,sky=bg,district=district,
              camera='164 bay size and height, supported 29.53 mm, fixed tilt and roll',
              knots=taking.KNOTS,frames=[])
    # Fail before an exposure if a record could not be preserved.
    json.dumps(shot,allow_nan=False)
    stick=bpy.data.objects['Horizontal oak leaf']
    for j in frames:
        for animate in surface.surfaces:animate(j)
        scene.frame_set(j)
        st.pose(j)
        lights(j)
        moisture=wet(j)
        bpy.context.view_layer.update()
        gate=taking.track(j,control)
        centre=measure(scene,taking.CENTRE)
        right=float(measure(scene,stick.matrix_world@V((taking.RIGHT_X,.019,1.741)))[0])
        handle=measure(scene,stick.matrix_world@V(taking.HANDLE))
        if (abs(right-gate['edge_x'])>.03 or np.linalg.norm(centre-taking.COUNT_XY)>.03
                or np.linalg.norm(handle-gate['handle_xy'])>.03):
            raise ValueError(('Unexpected sliding path or board movement',j,gate,centre,right))
        if j==167 and control!='hold' and (right>0. or not 558.<gate['return_xy'][0]<600.):
            raise ValueError(('Unexpected slide or loose return at the cut',gate))
        gate.update(projected_edge_x=right,projected_handle_xy=handle.tolist(),count_centre=centre.tolist())
        path=out/('%04d.exr'%(j+72))
        scene.render.filepath=str(path)
        check()
        if bpy.ops.render.render(write_still=True)!={'FINISHED'}:
            raise RuntimeError('Failed exposure %d'%j)
        check()
        linear=pellicle.negative(path)
        if linear.shape!=(1080,1920,3) or not np.isfinite(linear).all():
            raise ValueError(('Negative failed',j))
        rgb=glass99.film(linear,j,ev=shot['ev'],aperture=shot['psf'],grain=shot['grain'])
        png=out/('%04d.png'%(j+72))
        pellicle.save(png,rgb)
        returned=np.rint(pellicle.negative(png)*255.).astype('uint8')
        if not np.array_equal(rgb,returned):raise RuntimeError(('Round trip',j))
        row=dict(j=j,k=j+72,rgb=digest(returned),return03=j-24,digit=6 if j<144 else 5,track=gate,**moisture,
                 png=sha(png),temporary_exr_sha256=sha(path),linear_rgb_f32=digest(linear),
                 rgb8=digest(rgb),linear_percentiles=np.percentile(linear,[0,50,90,99,99.9,100]).tolist(),
                 seconds=time.monotonic()-epoch)
        shot['frames'].append(row)
        path.unlink()
        print('LONDON 167',j+72,gate['edge_x'],row['linear_percentiles'],row['seconds'],flush=True)
    check()
    if [r['k'] for r in shot['frames']]!=list(range(start,stop)):raise RuntimeError('Missing film frames')
    shot['seconds']=time.monotonic()-epoch
    report.write_text(json.dumps(shot,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':
    run(*sys.argv[sys.argv.index('--')+1:])
