"""Sydney. Native 1920 × 1080 Cycles exposure of the approved 166 clean scene.
Movie positions 0..119 retain original animation and illumination ticks 48..167.
Camera and boat survey values remain in the original 640 × 360 reference grid.
"""
import sys
from pathlib import Path as P
own=P(__file__).resolve().parent
p=own.parent.parent
here=p/'arrival'
sys.path[:0]=[str(own),str(p/'sails'/'finish166'),str(here),str(p/'sails'),str(p),str(P('src').resolve())]
from guard99 import *
import bpy,tempfile,re
def check_worker():
    if (verified()!=GPU or os.getenv('NY27_PROVIDER')!='Modal' or not os.getenv('MODAL_TASK_ID')
            or bpy.app.version!=(5,3,1) or not P('/dev/nvidiactl').is_char_device()
            or 'L40S' not in sp.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True)):
        raise RuntimeError('Verified Modal L40S and Blender 5.3.1 required')
check_worker()
# Isolated worker-side provider adaptation, preserving UUID and guard checks.
scratch=tempfile.TemporaryDirectory(prefix='bay167-')
staging=P(scratch.name)
(staging/'flotilla').mkdir()
(staging/'flotilla'/'__init__.py').write_text('')
for rel in ['flotilla/vessels.py','flotilla/company.py','flotilla/near101.py',
            'flotilla/near102.py','sails/house6.py']:
    dst=staging/rel if rel.startswith('flotilla/') else staging/'house6.py'
    raw=(p/rel).read_text()
    dst.write_text(raw.replace('Voyager','Modal'))
sys.path.insert(0,str(staging))
import course06 as c
from flotilla import near102 as near, vessels
import math
def setup_course(x,y,z=5.684):
    c.EYE=c.V((x,y,z))
    c.F=c.V((c.CENTER.x-x,c.CENTER.y-y,0.)).normalized()
    c.R=c.F.cross(c.UP)
    c.START=c.TARGET-c.R*14.45+c.UP*1.91
    c.LENS=257.
    near._E=c.EYE.copy()
    near._F=c.F.copy()
    near._R=c.R.copy()
    near._AZ=math.atan2(c.F.y,c.F.x)
setup_course(2173.,341.)
from course06 import *
import sea99 as sea, trim166 as cuts166, water166
sea.facet_material=water166.facet_material
import studio as st, surface, pellicle, beam08 as beam, ambient4 as ambient, air
import numpy as np,time,math
import house6 as house
import coveglow3 as cove
cove.house=house
start=time.time()
tag,first_arg,stop_arg=sys.argv[sys.argv.index('--')+1:]
first,stop=int(first_arg),int(stop_arg)
if (not __debug__ or not re.fullmatch(r'bay167[a-z0-9_]*',tag)
        or not (0<=first<stop<=120)
        or json.loads(P(os.environ['NY27_REQUEST_FILE']).read_bytes())['request']!=tag):
    raise ValueError('Unexpected job or image interval')
mode,quality,take,supported='clean',2304,'full',False
frames=list(range(first+48,stop+48))
out=P('records')/tag
out.mkdir(parents=True,exist_ok=True)
scene=st.init(1920,int(quality),True,False,.493,False)
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.refresh_devices()
for card in prefs.devices:
    card.use=card.type=='CUDA' and 'L40S' in card.name
def check():
    st.before_exposure()
    selected=[(d.name,d.type) for d in prefs.devices if d.use]
    if (len(selected)!=1 or 'L40S' not in selected[0][0] or selected[0][1]!='CUDA'
            or scene.cycles.denoiser!='OPENIMAGEDENOISE' or not scene.cycles.denoising_use_gpu
            or scene.render.resolution_x!=1920 or scene.render.resolution_y!=1080
            or scene.render.resolution_percentage!=100 or not scene.render.use_motion_blur
            or abs(scene.render.motion_blur_shutter-.493)>1.e-6
            or scene.cycles.seed!=36 or scene.cycles.use_animated_seed
            or scene.cycles.use_adaptive_sampling or not scene.cycles.use_denoising
            or scene.cycles.samples!=2304 or scene.render.fps!=24):
        raise RuntimeError('Lost the verified GPU, OIDN or native sample settings')
    return selected
scene.camera.data.clip_start=.13
scene.camera.data.clip_end=8400.
scene.cycles.max_bounces=7
scene.cycles.transparent_max_bounces=16
scene.cycles.sample_clamp_indirect=0. if tag=='noclamp' else 40.
scene.cycles.glossy_bounces=4
scene.cycles.seed=76 if tag=='other' else 36
scene.cycles.filter_width=1.10
scene.cycles.use_denoising=tag!='naked'
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.denoising_use_gpu=True
scene.cycles.use_animated_seed=False
scene.render.image_settings.file_format='OPEN_EXR'
scene.render.image_settings.color_depth='16'
scene.render.image_settings.color_mode='RGB'
db=dict(gpu=GPU,provider='Modal',edition=167,source_edition=166,fps=24,tag=tag,
        width=1920,height=1080,size=[1920,1080],first=first,stop=stop,stop_exclusive=stop,
        native=True,survey_grid=[640,360],gate_mm=36,legacy_offset=48,media='native Cycles RGB',
        sensory_core_px=.362*.907,halo_scale=3.,grain=.847,samples=2304,devices=check(),job=os.environ['NY27_JOB_ID'],mode=mode,quality=int(quality),photos=[])
def compose(k,supported=False):
    e,a,m,r=station(k,supported)
    st.lens(e,a,m,fn=FSTOP,roll=r)
    bpy.context.view_layer.update()
db['views']={}
for controlled in (False,True):
    track=[]
    for k in range(168):
        compose(k,controlled)
        track.append(measure(scene,k,controlled))
    db['views']['fixed' if controlled else 'glide']=track
db['house']=house.make()
if True:
    from harbourtown import city4 as city
    city._harbour=lambda xy:abs(.984*xy[1]-.168*xy[0]+37.)<358. and xy[1]<155.
    db['city']=city.build(light_scale=.9)
    from harbourtown import truss99 as context
    db['context']=context.build(light_scale=.308)
bg=ambient.dome(True)
bg.inputs[1].default_value=.058
mist=air.air(sigma=.000228,colour=(.0063,.0087,.0157))
lamps=cove.build(.93,.81)
for i in range(6,14): lamps[i].data.energy*=.597
baseline=[l.data.energy for l in lamps]
wash=st.area('Soft light returning from east apron',(95.,-15.,38.),(26.,-31.,22.),6500.,'EABDA9',19.8)
wash.data.spread=radians(85)
def light(ratio=1.,soft=True):
    for i,(l,w) in enumerate(zip(lamps,baseline)):
        atten=.56 if i in (30,31,34,37,38,39,55,56) else .22
        if i in (32,33,58,59,60):atten=.969
        if i in (27,28,29):atten=.68
        if i>=61:atten=.015
        l.data.energy=w*(1.-ratio*.982*atten)
        if soft:
            if l.name.startswith('Bounced front') and l.location.y<-40 and l.location.x>40:
                l.data.shadow_soft_size=11.8
            if 18<=i<35 and ('Sails from terraces' in l.name or 'Edge light' in l.name):
                l.data.size=4.7 if 'Edge light' not in l.name else 1.45
                l.data.spread=radians(75.)
            if l.name.startswith('Terrace bounce') and l.location.x>35 and not l.get('widened'):
                l.data.size*=1.84
                l['widened']=1
    wash.data.energy=(6500.-2000.*ratio) if soft else 0.
# Keep reference launch at the original angle only for the isolated control.
lamp_origin=((301.,28.,11.85) if tag=='direct' else
             (415.,-153.,8.19) if tag=='garden' else (436.,198.,8.19))
db['lamp_origin']=lamp_origin
projector=beam.install(eye=lamp_origin,target=tuple(TARGET-c.R*1.68+c.UP*.31),height=11.75,level=32.1,angle=.94,hue='FFE6B2')
xp=projector.data.energy
db['projection_calibration']=beam.calibration
scene.cycles.filter_width=1.51
db['sources']=[]
for i,lamp in enumerate(lamps):
    if lamp.name.startswith(('Sails from terraces','Northern soffit')):
        lamp.data.color=st.rgb('FFDDA1')
    if lamp.name.startswith(('Edge light','Northern edge')):
        lamp.data.color=st.rgb('FFCE76')
    db['sources'].append([i,lamp.name,list(lamp.location),baseline[i],list(lamp.data.color)])
for o in bpy.data.objects:
    if o.type=='LIGHT':
        if o.name.startswith(('Bennelong service','Broadwalk lamp')):o.data.energy*=.076
        if o.name.startswith('Gallery downlight'):o.data.energy*=1.85
for name,ratio in [
    ('Recessed foyer lamps',3.14),('Bulbs on the water',2.8),('Inside the foyer',3.9),
    ('Frosted interior strip',2.17),('White on the return',3.97)]:
    m=bpy.data.materials.get(name)
    if not m:continue
    for n in m.node_tree.nodes:
        if n.type=='EMISSION':n.inputs['Strength'].default_value*=ratio
cfill=st.area('Western return',house.C(55,9,35),house.C(0,17,15),1840.,'FFC887',18.)
def cues(k):
    down=smoothed((k-120.)/23.)
    light(down,True)
    for i,l in enumerate(lamps):
        scale=.45
        if l.name.startswith('Sails from terraces'):scale=.115
        if l.name.startswith('Northern soffit'):scale=.96
        if l.name.startswith('Edge light'):scale=2.596
        if l.name.startswith('Northern edge'):scale=3.09
        if l.name.startswith('Foyer ambient'):scale=2.61
        if l.name.startswith('Bounced front'):scale=.045
        if l.name.startswith('Foyer reveal'):scale=.26
        if l.name.startswith('Terrace bounce'):scale=.092
        if i in (32,33):scale=.214
        if i in (51,52):scale=0.
        elif 40<=i<=52:scale*=.097
        l.data.energy*=scale
    wash.data.energy=953.
    projector.hide_render=k<144
    projector.data.energy=0. if k<144 else xp*(.614+.074*smoothed((k-144)/3.))
    return down,projector.data.energy

for m in bpy.data.materials:
    if not m.name.startswith(('WH4 | ','WH | ')):continue
    b=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
    if b is None:continue
    key=m.name.split(' | ')[-1]
    if key.startswith('Interior'):
        level=int(key[-1])
        scale=(.27,.43,.62,1.02,1.63,1.95,2.28,3.41)[level]
    elif key.startswith('Canopy '):scale=.046
    elif key.startswith(('Marine LED','Globe','Canopy','Obstruction','Azimuth')):scale=3.13
    elif key.startswith('Room'):scale=1.23
    else:scale=.15
    w=b.inputs['Emission Color']
    w.default_value=[v*scale for v in w.default_value[:3]]+[1.]
    if scale<=.2:b.inputs['Base Color'].default_value=[v*.43 for v in b.inputs['Base Color'].default_value[:3]]+[1.]
import foot07
db['practicals']=foot07.prepare(house)
new,db['water']=sea.build(EYE,START,frame=0,rms=.053,micro=2.23)
if mode!='bare':
    from flotilla import company
    db['company']=company.build(EYE,START,LENS,height_at=sea.height_at,studio=st)
    db['near']=near.build(phones=mode!='clean',height_at=sea.height_at,screen_gain=.612)
    st.moving(*near.roots())
db["finish"]=cuts166.apply(house,near)
@st.tick
def stage(k):
    e,a,m,r=station(k,supported)
    st.lens(e,a,m,fn=FSTOP,roll=r)
    if mode!='bare':near.pose(k)
# Include the complete original 30-tick animation block(s) with the same
# shutter handles so short parallel jobs do not move interpolation endpoints.
anchors=range(48+30*(first//30),48+30*((stop+29)//30))
st.animate([k+i for k in anchors for i in (-1,0,1)])
db['zones']={}
db['filter']=dict(indirect=scene.cycles.sample_clamp_indirect,seed=scene.cycles.seed,denoiser=scene.cycles.denoiser,enabled=scene.cycles.use_denoising)
for k in (0,83,167):
    e=station(k,supported)[0]
    zone,margin=vessels._zone(e.x,e.y,20.)
    db['zones'][k]=[zone,margin]
    if zone is None:raise ValueError('Outside spectator position')
db['fstop']=FSTOP
db['type']=take
db['request']=sha(os.environ['NY27_REQUEST_FILE'])
db['shutter']=scene.render.motion_blur_shutter
db['date_s']=start
print('READY',tag,round(time.time()-start,1),flush=True)
for k in frames:
    label=f'{k-48:04d}'
    for fn in surface.surfaces:fn(k)
    scene.frame_set(k)
    st.pose(k)
    down,beam_w=cues(k)
    bpy.context.view_layer.update()
    db.setdefault('surveys',{})[k]=dict(fort_cors=projected(scene,(921.,194.,6.)),
        fort_ne=projected(scene,(981.,227.,19.)),fort_sw=projected(scene,(904.,174.,6.)),house=projected(scene,TARGET))
    db['surveys'][k]['projector']=projected(scene,lamp_origin)
    db['surveys'][k]['witness']={x:projected(scene,y) for x,y in context.witnesses().items()}
    dest=out/(label+'.exr')
    if (out/(label+'.png')).exists():raise RuntimeError('Preserve captures')
    scene.render.filepath=str(dest.resolve())
    check_worker()
    check()
    if bpy.ops.render.render(write_still=True)!={'FINISHED'}: raise RuntimeError('Failed exposure')
    check()
    raw=pellicle.negative(dest)
    assert raw.shape==(1080,1920,3) and np.isfinite(raw).all()
    import glass167bay
    master=glass167bay.film(raw,k,ev=.33,aperture=.907,grain=.847)
    pellicle.save(out/(label+'.png'),master)
    if master.shape!=(1080,1920,3) or master.dtype!=np.uint8:
        raise RuntimeError('Printed raster changed')
    if not np.array_equal(np.rint(pellicle.negative(out/(label+'.png'))*255).astype('uint8'),master):
        raise RuntimeError('Changed PNG pixels')
    db['photos'].append(dict(label=label,name=label,k=k,f=k-144,ten=beam_w,dimmer=down,
        ship=near.points() if mode!='bare' else {},rgb=hashlib.sha256(master.tobytes()).hexdigest(),eye=list(scene.camera.location),
        seconds=time.time()-start,spp=scene.cycles.samples,down=down,projector_W=beam_w,
        focal=scene.camera.data.lens,position=projected(scene,TARGET),
        exr=sha(dest),png=sha(out/(label+'.png')),stats=np.percentile(raw,[1,50,95,99,99.9,100]).tolist()))
    dest.unlink()
    print('TAKE',k-48,'legacy',k,round(time.time()-start,1),flush=True)
db['request_sha']=db['request']
db['frames']=[dict(native=t['k'],k=t['k']-48,f=t['f'],png=t['png'],rgb=t['rgb'],label=t['label'],
                   digit=10 if t['k']>=144 else None,spp=t['spp']) for t in db['photos']]
if [r['k'] for r in db['frames']]!=list(range(first,stop)):
    raise RuntimeError('Incomplete Sydney job')
check_worker()
(out/'take.json').write_text(json.dumps(db,indent=1,default=str))
