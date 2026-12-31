"""167. Native 1920 by 1080. The same 24 frames from lake113d_scallop. Finish only.

Mapped bridge, projective display, source metrology, 24 Hz timing and
shot geometry from lake113.py. Staged only via modal99. See mineral.py.
"""
import subprocess, tempfile, shutil
from pathlib import Path as P
import os, sys, re, json, time, hashlib


def worker():
    env=os.environ
    if (sys.platform!='linux' or env.get('NY27_PROVIDER')!='Modal' or not env.get('MODAL_TASK_ID')
        or not re.fullmatch(r'ny27-[0-9a-f]{32}',env.get('NY27_JOB_ID',''))
        or not re.fullmatch(r'GPU-[0-9a-fA-F-]{36}',env.get('NY27_CLOUD_GPU',''))
        or not P('/dev/nvidiactl').is_char_device()
        or not P(env.get('NY27_REQUEST_FILE','')).is_file()):
        raise SystemExit('Verified Modal GPU required. Pause and notify owner.')
    info=subprocess.check_output(['nvidia-smi','--query-gpu=uuid,name','--format=csv,noheader'],text=True).strip().splitlines()
    if len(info)!=1 or info[0].split(',')[0].strip()!=env['NY27_CLOUD_GPU'] or 'L40S' not in info[0]:
        raise SystemExit('Modal L40S assignment lost. Pause and notify owner.')


worker()
HERE=P(__file__).resolve().parent
ROOT=HERE.parents[1]
# Work in a throwaway, guarded module copy on the verified Modal worker.
# The legacy source and the original provider receipts stay unchanged.
cache=tempfile.TemporaryDirectory(prefix='dune167-')
target=P(cache.name)/'lakecity'
target.mkdir()
(target/'__init__.py').touch()
for f in ('district07b','plinth08','shore08','shore09','evening','reaches'):
    p=ROOT/'lakecity'/(f+'.py')
    t=p.read_text()
    if f in ('district07b','plinth08') and not ('NY27_PROVIDER' in t and 'Voyager' in t):
        raise RuntimeError('Unrecognised district provider guard.')
    (target/p.name).write_text(t.replace('Voyager','Modal'))
shutil.copyfile(ROOT/'lakecity'/'downtown.osm',target/'downtown.osm')
sys.path[:0]=[cache.name,str(HERE),str(ROOT),str(P('src').resolve())]
from math import sin,cos,tan,radians,degrees,atan2,hypot
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
import bpy
import numpy as np
import studio as st, surface, ambient4 as ambient, pellicle, air
from gulf import burj5 as burj, light13 as light
os.environ['NY27_CITY_GAIN']='.65'
from lakecity import shore08 as downtown, plinth08
sys.path.insert(0,str(ROOT/'arrival'))
import glass_native as glass99,sea99

if bpy.app.version[:3]!=(5,3,1):
    raise SystemExit('Use the verified 5.3.1 build.')
tag,global_start,global_stop=sys.argv[sys.argv.index('--')+1:]
if not re.fullmatch(r'dune167[a-z0-9_]*',tag):
    raise RuntimeError('Expected an explicit native Dubai take.')
kind,samples,first,stop='lake113d_scallop',1664,int(global_start)-120,int(global_stop)-120
args=re.fullmatch(r'lake113([abcd])(_travel|_together|_shape|_silver|_crest|_boost|_rim|_gold|_tide|_blush|_bend|_pocket|_scallop|_bay)(_marks)?',kind)
if not args or not 0<=int(first)<int(stop)<=24 or int(samples)<1:
    raise ValueError('Expected lake113[a|b|c][_travel][_marks], positive spp, local [first,stop) inside 0:24.')
frames=list(range(first,stop))
if not frames:
    raise ValueError('No technical marks in this interval.')

night=True
light.RELEASE=0. if args[2]=='_flat' else 1.
ripples=True
light.RETURNS=True
light.COLOUR=args[2] in ('_together','_crest','_gold','_blush')
light.RELIEF=args[2] in ('_shape','_silver','_crest','_gold','_rim','_tide','_blush','_tide','_blush')
light.CREST=args[2] in ('_crest','_gold','_blush')
light.BOOST=args[2] in ('_gold','_boost','_rim','_tide','_blush')
light.FLUTES=args[2] in ('_tide','_blush')
light.TRAVEL=True
if args[2] in ('_bend','_pocket','_scallop','_bay'):
    light.COLOUR=args[2]!='_bay'
    light.RELIEF=light.BOOST=light.FLUTES=True
    light.CREST=light.COLOUR
    light.POCKET=args[2] in ('_pocket','_scallop','_bay')
    light.SEATING=args[2] in ('_scallop','_bay')
start=time.monotonic()
def elapsed():
    return round(time.monotonic()-start,3)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def plain(v):
    if hasattr(v,'to_list'):
        return v.to_list()
    if isinstance(v,np.generic):
        return v.item()
    if isinstance(v,(np.ndarray,V)):
        return list(v)
    raise TypeError(str(type(v)))


out=P('records')/tag
out.mkdir(exist_ok=True,parents=True)
request=P(os.environ['NY27_REQUEST_FILE']).read_bytes()
job=json.loads(request)
if job['request']!=tag:
    raise RuntimeError('Submission and take disagree.')
SCALE=3
W,H=1920,1080
# One optical centre on the projecting apron of mapped way 906557187.
# Neither the screen calibration nor a mesh follows the camera.
eye=(310.,-194.,3.72)
distance=hypot(*eye[:2])
flat=V((-eye[0]/distance,-eye[1]/distance,0.))
right=V((flat.y,-flat.x,0.))
tilt={'a':15.5,'b':20.5,'c':11.8,'d':13.55}[args[1]]
a=radians(tilt)
axis=flat*cos(a)+V((0.,0.,sin(a)))
up=right.cross(axis)
aim=(0.,0.,eye[2]+distance*tan(a))
# Native off-axis window inside a 35.6 x 23.8 mm gate with a rectilinear
# 8.28 mm objective in D. No scaling, warping, perspective fix or resampling.
mm={'c':8.16,'d':8.28}.get(args[1],9.)
gate=31.
full=(35.6,23.8)
F=W*mm/gate
fn=6.3
target=(W*.50+(.45*SCALE if night else 0.),H*.51)
scene=st.init(W,int(samples),True,False,.493,True)
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='CUDA'
pref.refresh_devices()
for device in pref.devices:
    device.use=device.type=='CUDA' and 'L40S' in device.name
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.denoising_use_gpu=True


def device_lock():
    worker()
    st.before_exposure()
    allowed=[d for d in pref.devices if d.use]
    if (len(allowed)!=1 or allowed[0].type!='CUDA' or 'L40S' not in allowed[0].name
        or (scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage,scene.render.fps,scene.cycles.samples)!=(W,H,100,24,1664)
        or not scene.cycles.use_denoising or scene.cycles.denoiser!='OPENIMAGEDENOISE' or not scene.cycles.denoising_use_gpu):
        raise RuntimeError('CUDA L40S and GPU denoising required. Pause and notify owner.')
    return (allowed[0].name,allowed[0].type)


print('DEVICE locked',device_lock(),flush=True)
cam=scene.camera
cam.data.clip_start=.13
cam.data.clip_end=10000.
cam.data.sensor_width=gate
cam.data.sensor_height=gate*H/W
cam.data.sensor_fit='HORIZONTAL'
cam.data.dof.aperture_blades=5
scene.cycles.max_bounces=6
scene.cycles.transparent_max_bounces=12
scene.cycles.sample_clamp_indirect=8.
scene.cycles.glossy_bounces=3
scene.cycles.filter_width=1.212
scene.cycles.seed=813
scene.cycles.use_animated_seed=False
scene.render.image_settings.file_format='OPEN_EXR'
scene.render.image_settings.color_depth='16'
scene.render.image_settings.color_mode='RGB'
scene.render.image_settings.exr_codec='ZIP'
# The camera stays supported. At 8.28 mm and f/6.3 the spread of focus
# encompasses both shore and tower with the focus fixed on the display.
st.lens(eye,aim,mm,fp=(0.,0.,230.),fn=fn)
burj.NINE_DRIVE=.90
light.UNDERDRIVE=.84 if args[2] else 1.24
light.RAKE=.644
light.PINNACLE=.787
if night:
    light.UNDERDRIVE=.682
    light.TINT=.61
    light.FLOW=.65
    light.POINTS=.78
    light.RIM=.893
    light.PINNACLE=1.54
    light.RAKE=.588
    burj.NINE_DRIVE=1.041
rec=dict(kind=kind,tag=tag,edition=167,source="dune166",width=W,height=H,first=first+120,stop=stop+120,fps=24,device=device_lock(),provider=os.environ['NY27_PROVIDER'],request=job['request'],
         job=os.environ['NY27_JOB_ID'],request_sha=digest(request),
         gpu=os.environ['NY27_CLOUD_GPU'],blender=bpy.app.version_string,
         spp=scene.cycles.samples,seed=813,shutter=scene.render.motion_blur_shutter,
         denoise=bool(scene.cycles.use_denoising),filter_width=scene.cycles.filter_width,
         clock='24 Hz. film k=120+j. legacy k=168+j. f=24+j. No handles.',
         marks=False,positions=frames,rendered=[120+j for j in frames],
         gate_mm=[gate,gate*H/W],full_gate_mm=full,clip_m=[.13,10000.],
         eye=eye,aim=aim,tilt=tilt,focal=mm,equivalent_36mm=36.*mm/gate,
         f_stop=fn,focus_distance=cam.data.dof.focus_distance,city_gain=.65,
         blue=light.UNDERDRIVE,release=light.RELEASE,short_crests=ripples,nine_drive=burj.NINE_DRIVE,
         rake=light.RAKE,pinnacle=light.PINNACLE,geodata=downtown.CREDIT,
         spectrum=light.COLOUR,crossing=light.TRAVEL,pictures=[])

tower=burj.build()
optics=light.install()
rec['burj']=dict(tower.items())
rec['fixtures']=dict(optics.items())
if (sum(tower['core_column_histogram']) != 77916 or not 769.<optics['active_front_top_m']<771.
        or min(optics['turned_edge_runs'],optics['setback_turns'])<=0):
    raise RuntimeError('Unexpected address distribution or edge placement')
if (tower['active_aperture_count']!=77916 or tower['aperture_faces']!=233748
        or tower['fin_courses']!=2982 or tower['panel_bays']!=24596):
    raise RuntimeError('The registered tower and active address map have changed.')
if args[2] in ('_silver','_crest','_gold','_rim','_bend','_pocket','_scallop','_bay'):
    from lakecity import shore09 as downtown
rec['edge_slats']=downtown.__name__
rec['new_rims']=light.RELIEF
rec.update(new_colours=light.CREST,pocket=light.POCKET,seating=light.SEATING)
rec['brighter_fold']=light.BOOST
city=downtown.build()
rec['drive_at_foot']=light.RETURNS
if args[2]!='_shore':
    rec['plinth']=plinth08.build()
lake=ambient.water(eye,(0.,0.,0.),moving=True,frame=0,slope=.058 if night else None)
if night:
    # Low disturbance of a shallow basin. No programmed jets.
    m=lake.data.materials[0].node_tree
    for u in m.nodes:
        if u.type=='BUMP':u.inputs['Distance'].default_value=.032
        if u.type=='BSDF_PRINCIPLED':
            u.inputs['Roughness'].default_value=.081
            u.inputs['Base Color'].default_value=st.ink('0F3434')
if ripples:
    # Vary the slopes independently at the same water level and mesh.
    ripple=sea99.facet_material(.923)
    ripple.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=st.ink('0F3434')
    lake.data.materials[0]=ripple
air.air(True,sigma=.000452,colour=(.017,.023,.036))
ambient.dome().inputs[1].default_value=.125
import mineral
rec['finish']=mineral.install(ripple,glass99)
if any(i.source=='FILE' and i.filepath for i in bpy.data.images):
    raise RuntimeError('Unexpected file image in spatial comparison.')
rec.update(faces=sum(len(m.polygons) for m in bpy.data.meshes),
           meshes=len(bpy.data.meshes),city_faces=city['Face count'],
           build_seconds=elapsed())
print('CONSTRUCTED',elapsed(),rec['faces'],flush=True)


def array(items,key,dtype,n=1):
    a=np.empty(len(items)*n,dtype=dtype)
    items.foreach_get(key,a)
    return a.reshape((-1,n)) if n>1 else a


def addresses():
    """Physical centres, directions and grades for the brighter core
    of each finite fitted address. Geometry is registered directly in ENU.
    No ID pass, render material substitution or image matching.
    """
    lights={burj._CURRENT.m.materials[i].name:(bank,grade)
            for (bank,grade),i in burj._CURRENT.m.led.items()}
    poses=[]
    for obj in burj._CURRENT.collection.objects:
        if obj.type!='MESH' or 'tier' not in obj:
            continue
        mesh=obj.data
        keys=np.asarray([lights.get(m.name,(-1,0)) for m in mesh.materials])
        if not (keys[:,1]>0).any():
            continue
        ids=array(mesh.polygons,'material_index',np.int32)
        lit=np.flatnonzero(keys[ids,1]>0)
        if len(lit)%3:
            raise RuntimeError('Incomplete diffuser shoulders.')
        core=lit[1::3]
        starts=array(mesh.polygons,'loop_start',np.int32)[core]
        link=array(mesh.loops,'vertex_index',np.int32)
        xyz=array(mesh.vertices,'co',np.float32,3)
        q=xyz[link[starts[:,None]+np.arange(4)]].astype(float)
        normal=np.cross(q[:,1]-q[:,0],q[:,3]-q[:,0])
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        poses.append(np.column_stack((q.mean(axis=1),normal,keys[ids[core]])))
    data=np.concatenate(poses)
    if len(data)!=tower['active_aperture_count'] or not np.isfinite(data).all():
        raise RuntimeError('Inconsistent physical core count or direction.')
    return data


def project(points,origin=eye,xaxis=right,yaxis=up,look=axis):
    p=np.atleast_2d(np.asarray(points,dtype=float))-np.asarray(origin)
    d=p@np.asarray(look)
    if np.any(d<=0.):
        raise ValueError('Geometry behind camera.')
    x=W*.5-W*cam.data.shift_x+F*(p@np.asarray(xaxis))/d
    y=H*.5+W*cam.data.shift_y-F*(p@np.asarray(yaxis))/d
    return np.column_stack((x,y,d))


def centre(q,w):
    return np.average(q[:,:2],axis=0,weights=w)


def box(q):
    return [*q[:,:2].min(axis=0),*q[:,:2].max(axis=0)]


def reception(a,e,d):
    direction=np.asarray(e)-a[:,:3]
    lengths=np.linalg.norm(direction,axis=1)
    mu=np.clip(np.sum(a[:,3:6]*direction,axis=1)/lengths,0.,1.)
    # Foreshortened projected area in the off-axis image, multiplied by
    # the physical beam response. Excludes occlusion, air and reflections.
    return (a[:,7]/16.)**1.42 * mu**1.30 * lengths/d**3


data=addresses()
points=data[:,:3]
cam.data.shift_x=cam.data.shift_y=0.
opening=project(points)
weights=reception(data,eye,opening[:,2])
cx,cy=centre(opening,weights)
# A single fixed registration for every frame. Reserve the outer
# 0.15 mm around the gate. Both views retain the same focal length.
sx=(cx-target[0])/W
sy=(target[1]-cy)/W
sx_limit=(full[0]/2.-.15)/gate-.5
sy_limit=(full[1]/2.-.15)/gate-H/(2.*W)
cam.data.shift_x=max(-sx_limit,min(sx_limit,sx))
cam.data.shift_y=max(-sy_limit,min(sy_limit,sy))
q=project(points)
sx,sy=cam.data.shift_x,cam.data.shift_y
xp=(.5+abs(sx))*gate
yp=(.5*H/W+abs(sy))*gate
if xp>full[0]/2. or yp>full[1]/2.:
    raise RuntimeError('Shift exceeds full gate.')


def px(point):
    return project([point])[0,:2].tolist()


def world_ray(x,y):
    return (axis+right*((x-W*.5+W*sx)/F)+up*((H*.5+W*sy-y)/F)).normalized()


def set_position(j):
    for update in surface.surfaces:
        update(j)
    scene.frame_set(j)
    burj.illuminate(time=j/24.,dimming=1.,night=1.,active=True)
    light.cue(j)
    bpy.context.view_layer.update()


set_position(frames[0])
probes={'tip':(0.,0.,burj.HEAD),'crown':(0.,0.,828.),
        'pipe':(0.,0.,778.1),'core':(0.,0.,452.1),
        'shoulder':(0.,0.,310.5),'module':(0.,0.,230.),
        'foot':(0.,0.,0.),'water':tuple(V(eye)+flat*60.-V((0.,0.,eye[2]+1.35)))}
# Compare explicit signed lens geometry to Blender with the real gate,
# shutter camera and shift applied. Include azimuth and both edges.
ways,_,_=downtown.read_map()
flanks=[]
for way,top,title in ((1047612078,266.6,'Opera Grand'),(1047612077,279.2,'Grande'),
         (1047612082,330.,'Il Primo'),(532836516,275.,'Address Boulevard'),
         (106309509,192.,'Kempinski Central Avenue')):
    c=downtown.centre(ways[way])
    p,r=(c.real,c.imag,0.),(c.real,c.imag,top)
    probes[title]=r
    x,y=px(p)
    u,v=px(r)
    flanks.append(dict(name=title,osm_way=way,axis_bottom=[x,y],axis_top=[u,v],
          drift_px=u-x,lean_deg=degrees(atan2(u-x,y-v))))
worst=0.
for key,p in probes.items():
    w=world_to_camera_view(scene,cam,V(p))
    worst=max(worst,float(np.max(np.abs(np.array([W*w.x,H*(1.-w.y)])-px(p)))))
if worst>.035*SCALE:
    raise RuntimeError(f'Camera registration differs by {worst} px.')
spire=px(probes['tip'])
nine=box(q)
if spire[1]<4.*SCALE or min(nine[:2])<0. or nine[2]>W or nine[3]>H:
    raise RuntimeError('The tower or display fell outside the gate.')
rec['optical']=dict(target_xy_px=target,shift_xy=[sx,sy],shift_mm=[sx*gate,sy*gate],
    required_image_circle_mm=2.*hypot(xp,yp),spare_gate_xy_mm=[full[0]*.5-xp,full[1]*.5-yp],
    vertical_coverage_deg=[degrees(atan2(gate*(sy+y),mm))+tilt for y in (-.5*H/W,.5*H/W)],
    level_upper_ray_deg=degrees(atan2(full[1]*.5,mm)),
    spire_angle_deg=degrees(atan2(burj.HEAD-eye[2],distance)),
    distance_m=distance,horizon_y=H*.5+W*sy+F*tan(a),
    ref_axis_max_error_px=worst,projected_px={k:px(v) for k,v in probes.items()},
    cores_bbox_px=nine,core_centre_pre_occlusion=centre(q,weights),
    core_z_m=[points[:,2].min(),points[:,2].max()],lean=flanks,roll_deg=0.)
rec['optical']['critical_widths_px']={
    '1.5 m centre pitch at 230 m':1.5*F/project([probes['module']])[0,2],
    '2.1 m pipe at 778 m':2.1*F/project([probes['pipe']])[0,2],
    '1.2 m pipe at 820 m':1.2*F/project([(0.,0.,820.)])[0,2]}
print('OPTICS',elapsed(),json.dumps(rec['optical'],default=plain),flush=True)


def inside(u,boundary):
    crossing=0
    for r,t in downtown.cycle(boundary):
        if (t.imag>u.imag)!=(r.imag>u.imag):
            x=r.real+(u.imag-r.imag)*(t.real-r.real)/(t.imag-r.imag)
            crossing+=int(x>u.real)
    return bool(crossing%2)


def nearest(u,boundary):
    def edge(p,r):
        v=r-p
        a=downtown.dot(v,u-p)/max(1.e-12,abs(v)**2)
        v2=p+v*min(1.,max(0.,a))
        return abs(u-v2),v2
    return min((edge(p,r) for p,r in downtown.cycle(boundary)),key=lambda a:a[0])


def hit(src,direction,limit):
    # Geometric first surfaces only. Transparent glass is a hit too.
    dg=bpy.context.evaluated_depsgraph_get()
    direction=V(direction).normalized()
    found,p,n,i,obj,m=scene.ray_cast(dg,V(src),direction,distance=limit)
    if not found:
        return dict(name=None)
    rec=dict(name=obj.name,distance_m=float((p-V(src)).length),at_m=list(p))
    if obj.type=='MESH' and 0<=i<len(obj.data.polygons):
        material=int(obj.data.polygons[i].material_index)
        if material<len(obj.material_slots) and obj.material_slots[material].material:
            rec['finish']=obj.material_slots[material].material.name
    return rec


def bridge():
    p=complex(*eye[:2])
    boundary=downtown.ring(ways[906557187])
    dist,foot=nearest(p,boundary)
    if not inside(p,boundary) or dist<.45:
        raise RuntimeError('Station is outside the bridge apron or inside the guard.')
    az=V((foot.real-eye[0],foot.imag-eye[1],0.)).normalized()
    cap=(eye[0],eye[1],2.95)
    # Same crown and deck in district05. Downward check, actual guard,
    # and camera rays across the bottom at the first supported exposure.
    rail=hit(cap,az,dist+1.)
    deck=hit(eye,(0.,0.,-1.),3.)
    bottom=[dict(x=x*SCALE,hit=hit(eye,world_ray(x*SCALE,H-.5*SCALE),450.))
            for x in (.5,80.,160.,240.,320.,400.,480.,560.,639.5)]
    clear=eye[2]-3.07
    return dict(way=906557187,latlon=[downtown.SP[0]+eye[1]/110770.,
                downtown.SP[1]+eye[0]/100810.],nearest_edge_m=dist,
                edge_xy=[foot.real,foot.imag],guard_axis_inset_m=.21,
                deck_m=1.91,eye_above_deck_m=eye[2]-1.91,
                over_highest_cap_m=clear,deck_check=deck,rail_check=rail,
                first_exposure_bottom=bottom)


def geography():
    # Reproject only. The alternate promenade and east pocket are checks
    # of sightline and fixed hardware. No render, cue or mesh moves here.
    alts=[]
    for name,loc in (
        ('bridge',eye),('Palace shore estimate',
            ((55.27636-downtown.SP[1])*100810.,(25.19401-downtown.SP[0])*110770.,1.7)),
        ('eastern basin estimate',(413.,-201.8,1.7))):
        d=hypot(*loc[:2])
        look=V((-loc[0]/d,-loc[1]/d,0.))
        across=V((look.y,-look.x,0.))
        ahead=look*cos(a)+V((0.,0.,sin(a)))
        v=project(points,loc,across,across.cross(ahead),ahead)
        flux=reception(data,loc,v[:,2])
        p=complex(*loc[:2])
        alt=dict(name=name,eye=loc,distance_m=d,tilt_deg=tilt,
            in_lake_plan=inside(p,ways[175110538]),in_souk_plan=inside(p,ways[65460387]),
            nearest_shore_m=nearest(p,ways[175110538])[0],
            tip_angle_deg=degrees(atan2(burj.HEAD-loc[2],d)),
            centre_pre_occlusion=centre(v,flux),cores_bbox_px=box(v),
            active_flux_ratio_pre_occlusion=float(flux.sum()/weights.sum()),
            foot_ray=hit(loc,V((0.,0.,7.))-V(loc),d+1.),
            mid_ray=hit(loc,V((0.,0.,230.))-V(loc),hypot(d,230.)+1.))
        alts.append(alt)
    return alts


def obstructions():
    # First intersection on representative count surfaces. The target
    # coordinates here use the original angular programming station.
    p=points-np.asarray(burj.STA)
    side=p@np.array([*burj.ACROSS,0.])
    f=-p@np.array([*burj.LAKE,0.])
    c,s=cos(burj.DISPLAY_ANGLE),sin(burj.DISPLAY_ANGLE)
    z=p[:,2]
    u,v=232.*side/(f*c+z*s),-232.*(z*c-f*s)/(f*c+z*s)
    points9=[]
    for name,x,y in (('top',-.2,-17.6),('left',-9.6,-7.8),
                   ('right',9.3,-7.8),('cross',0.,2.),('turn',8.,7.),
                   ('hook',2.,15.),('tail',-7.,17.)):
        idx=int(np.argmin((u-x)**2+(v-y)**2+.33*((16.-data[:,7])/16.)**2))
        target=V(tuple(points[idx]))
        direction=target-V(eye)
        obstacle=hit(eye,direction,direction.length+.05)
        points9.append(dict(location=name,px=q[idx,:2],to_core_m=direction.length,
                            address_m=list(target),first=obstacle))
    return points9


def beams():
    # Trace the six oblique mast sources and the strongest selected
    # terrace aims from the real fixtures. Clear glass, a fin or a hood
    # can return the first surface. These are checks of geometry only.
    lamps=[o for o in optics.objects if o.type=='LIGHT' and o.data.type=='SPOT']
    rows=[]
    for group in ('Reach','Sweep','Rim','Xenon','Lower mast'):
        subset=[o for o in lamps if o.name.startswith('BK Optic | '+group)]
        subset.sort(key=lambda o:o.data.energy,reverse=True)
        for lamp in subset[:6 if group=='Xenon' else 2]:
            p=lamp.matrix_world.translation
            direction=lamp.matrix_world.to_quaternion()@V((0.,0.,-1.))
            rows.append(dict(name=lamp.name,origin=list(p),energy=lamp.data.energy,
                casts_shadow=bool(getattr(lamp.data,'use_shadow',True)),
                first=hit(p,direction,220.)))
    return rows


rec['bridge']=bridge()
rec['alternates']=geography()
rec['nine_rays']=obstructions()
rec['lighting_rays']=beams()
rec['water']=dict(sheet=lake.name,level_m=-1.35,mesh_resolution=[928,656],steps=3,
    shutter_support='5 surface positions across one tick, 0.493 frame shutter',
    height_at_20m=[float(ambient.height_at(eye[0]+20.*flat.x,eye[1]+20.*flat.y,j/24.))
                   for j in (frames[0],frames[-1])])
print('GEOGRAPHY',elapsed(),json.dumps(rec['bridge'],default=plain),flush=True)


# Camera-fixed regions for measurements only. These never enter the image.
row,col=np.indices((H,W),dtype=float)+.5
bins=np.floor(q[:,:2]).astype(np.int32)
density=np.bincount(bins[:,1]*W+bins[:,0],weights=weights,minlength=W*H).reshape(H,W)
stroke=density>.105*density.max()
aa=burj.DISPLAY_ANGLE
base=flat*cos(aa)+V((0.,0.,sin(aa)))
above=right.cross(base)
loop=px(V(burj.STA)+415.*(base-right*(.21/232.)+above*(7.82/232.)))
mouth=((col-loop[0])**2+(row-loop[1])**2)<(3.2*SCALE)**2
tier=px(probes['shoulder'])
far=((row>=max(0.,spire[1]-1.*SCALE)) & (row<=px(probes['pipe'])[1]+1.*SCALE)
    & (np.abs(col-spire[0])<1.35*SCALE))
below=(row>H-28*SCALE)&(abs(col-W*.5)<W*.19)
upper=((row>=tier[1]-6*SCALE)&(row<=tier[1]+6*SCALE)&(abs(col-W*.5)<6.*SCALE))


def measurements(img,raw,j):
    # The printed luma and RGB samples are code values only. Record
    # contrasts on the fitted faces, opening, shaft and surrounding water.
    # No background subtraction, photometric or recognition verdict.
    m=img.astype(float)
    y=m@np.array((.2126,.7152,.0722))
    def summary(mask):
        a=y[mask]
        b=m[mask]
        if len(a)==0:
            return None
        return dict(n=len(a),luma=np.percentile(a,[10,50,90]),
            max_channel_255_fraction=float(np.mean(np.max(b,axis=1)>=255.)),
            mean_rgb=b.mean(axis=0),mean_linear=raw[mask].mean(axis=0))
    def xy(w):
        return [float((v*w).sum()/max(w.sum(),1.e-12)) for v in (col,row)]
    lift=np.maximum(0.,1.-abs(data[:,6]-(1.+9.*j/24.))/3.)
    count=centre(q,weights*(.959+.081*lift))
    x0,y0,x1,y1=nine
    interior=(col>x0-SCALE)&(col<x1+SCALE)&(row>y0-SCALE)&(row<y1+SCALE)
    # Approximate the location of warm direct light near the count.
    # Auxiliary metric only. Core, opening and frame are also retained.
    warm=interior*np.maximum(m[:,:,0]-65.,0.)**2
    return dict(pre_occlusion_core_centre=count,luma_centre_on_cores=xy(y*stroke),
        red_above_65_centre_in_bbox=xy(warm),opening_approx_xy=loop,
        stroke=summary(stroke),opening=summary(mouth),mast=summary(far),
        upper=summary(upper),near_water=summary(below))


metrics=out/'take.json'
if metrics.exists() or any((out/f'{120+j:04d}.png').exists() for j in frames):
    raise FileExistsError('Refusing to replace earlier exposure evidence.')
rec['setup_s']=elapsed()
for j in frames:
    if j!=frames[0]:
        set_position(j)
    k=168+j
    r=out/('linear-%04d.exr'%k)
    scene.render.filepath=str(r.resolve())
    device_lock()
    print('TAKING',120+j,elapsed(),flush=True)
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Exposure failed.')
    device_lock()
    raw=pellicle.negative(r)
    source_hash=digest(r.read_bytes())
    if not args[3]:r.unlink()
    if raw.shape!=(H,W,3) or not np.isfinite(raw).all():
        raise RuntimeError(f'Bad native exposure k{k}.')
    im=glass99.film(raw,k,ev=.247,aperture=.957,grain=.89,roll=.64)

    path=out/f'{120+j:04d}.png'
    pellicle.save(path,im)
    decoded=np.rint(pellicle.negative(path)*255.).astype(np.uint8)
    if not np.array_equal(decoded,im):
        raise RuntimeError(f"Native encode differs at film k{120+j}.")
    stats=np.percentile(raw,[.01,5,50,95,99,99.9,100])
    crest=float(light._STATE.front[0].default_value)
    rec['pictures'].append(dict(global_k=120+j,k=k,f=k-144,j=j,eye=eye,aim=aim,focal=mm,
        gate=gate,shift_x=sx,rise=sy,tilt=tilt,phase=j/24.,nine=True,
        underdrive=light.UNDERDRIVE,crest_m=crest,dimmer=1.,
        measured=measurements(im,raw,j),raw=stats.tolist(),
        exr=source_hash,rgb=digest(decoded.tobytes()),png=digest(path.read_bytes()),elapsed=elapsed()))
    print('TAKE',120+j,elapsed(),stats.round(3).tolist(),flush=True)
rec['seconds']=elapsed()
rec['frames']=[dict(k=120+x['j'],legacy_k=x['k'],j=x['j'],number=9,png=x['png'],rgb=x['rgb'])
               for x in rec['pictures']]
device_lock()
metrics.write_text(json.dumps(rec,indent=1,default=plain,allow_nan=False)+'\n')
print('COMPLETE',tag,frames,metrics.name,elapsed(),flush=True)
