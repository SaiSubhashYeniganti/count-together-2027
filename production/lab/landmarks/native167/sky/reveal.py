"""Native 1920 x 1080 Cycles exposure of the unaltered assembled02 set.
Film time 336..431 is original stage time 240..335, including the shutter.
This worker accepts no completed frame or background made from a prior cut.
"""
from pathlib import Path as P
import hashlib, json, os, re, sys, tempfile, time, zipfile

HERE=P(__file__).resolve().parent
if (not __debug__ or sys.platform!='linux' or not os.getenv('MODAL_TASK_ID')
        or os.getenv('NY27_PROVIDER')!='Modal' or not P('/dev/nvidiactl').is_char_device()
        or HERE!=P.cwd()/'lab/landmarks/native167/sky'):
    raise RuntimeError('Verified Modal GPU required. Stop and notify the owner.')
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'arrival'),str(P.cwd()/'src')]
import guard99 as gate


def require(ok,msg):
    if not ok:
        raise RuntimeError('Sky 167 withheld. '+msg)


require(gate.verified()==gate.GPU,'GPU changed.')
import bpy, _cycles, numpy as np
import studio as st
import lettering

OLD=P('stages/assembled02')
MAPPING=P('records/smallhours01.edit.json')
METHOD='nextstreet.run'
SOURCE='110c98181318409bde64d38edbe94a0cfb243e4f4e520e3748cdfe00ee216c0c'


def archived(temp):
    edit=json.loads(MAPPING.read_bytes())
    shot=edit['shots'][-1]
    require((edit['name'],shot['take'],shot['start'],shot['end'])==
            ('smallhours01','assembled02',240,336) and len(shot['frames'])==96
            and shot['checks']['script.zip']==SOURCE,'Wrong source stage.')
    for name in ('script.zip','conditions.json','work.jsonl'):
        require(gate.sha(OLD/name)==shot['checks'][name],name+' identity.')
    settings=json.loads((OLD/'conditions.json').read_bytes())
    command=json.loads((OLD/'work.jsonl').read_text().splitlines()[0])['command']
    require(command[-6:]==[METHOD,'240:336',str(OLD),'640','128','.512']
            and (settings['width'],settings['samples'],settings['shutter'])==(640,128,.512),
            'Archived exposure does not match.')
    # Restore only the scene code. Keep the current guarded studio driver.
    with zipfile.ZipFile(OLD/'script.zip') as z:
        for entry in z.namelist():
            part=P(entry)
            if (len(part.parts)!=2 or part.parts[0]!='src' or part.suffix!='.py'
                    or part.name in ('studio.py','take.py')):
                continue
            code=z.read(entry)
            if part.name=='pellicle.py':
                # Preserve the same lens diffusion radii and mirror extent
                # on the three-times wider sensor raster. No change to weights.
                for before,after in [(b'P=56',b'P=168'),
                                     (b'(.6,1.2),(.3,5.),(.1,16.)',
                                      b'(.6,3.6),(.3,15.),(.1,48.)')]:
                    require(code.count(before)==1,'Unexpected filter.')
                    code=code.replace(before,after)
            with (temp/part.name).open('xb') as dst:
                dst.write(code)
    sys.path.insert(0,str(temp))
    return settings


def cuda(scene):
    require(gate.verified()==gate.GPU,'GPU changed.')
    st.before_exposure()
    prefs=bpy.context.preferences.addons['cycles'].preferences
    r=scene.render
    require(prefs.compute_device_type=='CUDA' and [d.type for d in prefs.devices if d.use]==['CUDA']
            and (r.resolution_x,r.resolution_y,r.resolution_percentage,r.fps,r.fps_base)==
                (1920,1080,100,24,1.) and not r.use_border and r.use_motion_blur
            and scene.cycles.use_denoising and scene.cycles.denoising_use_gpu
            and scene.cycles.denoiser=='OPENIMAGEDENOISE','Exposure or device changed.')


def setup(settings):
    require(bpy.app.version==(5,3,1) and _cycles.set_device_override('CUDA'),
            'Expected pinned Blender 5.3.1 and CUDA.')
    scene=st.init(1920,settings['samples'],True,False,settings['shutter'],True)
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='CUDA'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use=d.type=='CUDA'
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    scene.cycles.denoising_use_gpu=True
    scene.render.fps_base=1.
    cuda(scene)
    return scene


def expose(tag,first,stop,temp):
    settings=archived(temp)
    scene=setup(settings)
    # Load finish before the set, since the historical finish operator
    # inserts its own src path. Keep the archived set first for all imports.
    import pellicle, surface
    sys.path.insert(0,str(P.cwd()/'post'))
    import finish
    sys.path.insert(0,str(temp))
    import nextstreet
    require(all(P(mod.__file__).parent==temp for mod in (pellicle,surface,nextstreet)),
            'Stage source shadowed.')
    original_plate=finish.plates
    def plates(name):
        if name=='messageG':
            return lettering.label()
        require(name in (1,2,3,4),'Unassigned artwork '+str(name))
        # These are physical bulb activation maps in layout coordinates.
        return original_plate(name)
    finish.plates=plates
    nextstreet.run()
    counts=[len(bpy.data.objects),len(bpy.data.materials),len(st.dynamic),len(surface.surfaces)]
    require(counts==[2069,498,434,14],'Unmatched stage '+repr(counts))
    # Match the entire original support interval on every independent GPU.
    animate=st.animate
    st.animate=lambda frames:animate(range(231,345))
    started=time.monotonic()
    rows=[]
    output=P('records')/tag
    output.mkdir(parents=True,exist_ok=True)
    save=pellicle.save
    def before(f,shutter):
        cuda(scene)
        require(scene.cycles.samples==128 and abs(shutter-.512)<.00001,
                'Exposure schedule changed.')
    pellicle.frameset.append(before)
    def deliver(path,rgb):
        f=int(P(path).stem)
        k=f+96
        require(k==first+len(rows) and k<stop and rgb.shape==(1080,1920,3)
                and rgb.dtype==np.uint8 and P(path).suffix=='.png','Wrong plate or time.')
        file=output/f'{k:04d}.png'
        save(file,rgb)
        digest=hashlib.sha256(np.ascontiguousarray(rgb).tobytes()).hexdigest()
        rows.append(dict(k=k,f=f,source_frame=f,rgb=digest,sha256=gate.sha(file),
                         lens=float(scene.camera.data.lens),file=file.name,
                         seconds=round(time.monotonic()-started,3)))
        print('SKY167',k,f,digest,rows[-1]['seconds'],flush=True)
    pellicle.save=deliver
    st.run(METHOD,list(range(first-96,stop-96)),temp/'expose')
    cuda(scene)
    require([r['k'] for r in rows]==list(range(first,stop)),'Missing images.')
    take=dict(tag=tag,provider='Modal',gpu=gate.GPU,task=os.getenv('MODAL_TASK_ID'),
              job_id=os.getenv('NY27_JOB_ID'),device='CUDA',blender='5.3.1',
              stage='assembled02',method=METHOD,archive_sha256=SOURCE,counts=counts,
              first=first,stop=stop,width=1920,height=1080,dimensions=[1920,1080],
              samples=128,shutter=.512,fps=24,frames=rows)
    (output/'take.json').write_text(json.dumps(take,indent=2)+'\n')


if __name__=='__main__':
    tag,start,end=sys.argv[sys.argv.index('--')+1:]
    req=json.loads(P(os.environ['NY27_REQUEST_FILE']).read_bytes())
    require(req['request']==tag and re.fullmatch('[a-z][a-z0-9_]{1,42}',tag)
            and 336<=int(start)<int(end)<=432,'Wrong request.')
    with tempfile.TemporaryDirectory(prefix='sky167-') as folder:
        expose(tag,int(start),int(end),P(folder))
