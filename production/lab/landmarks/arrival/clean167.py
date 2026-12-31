"""167 Sydney. Rebuild only the first five wake09 cues and mute the laugh bus."""
from guard99 import GPU, verified, P, sha
import os, json, io, hashlib, base64, datetime, subprocess as sp
from functools import lru_cache
from importlib.metadata import version

if os.getenv('NY27_PROVIDER')!='Modal' or not os.getenv('MODAL_TASK_ID') or verified()!=GPU:
    raise RuntimeError('Stop. Verified Modal GPU required.')

import numpy as np
import soundfile as sf
from scipy import signal, ndimage

FS=48000
FR=2000
END=8*FS
OUT=P('records/voice167')
OUT.mkdir()
REQUEST=P(os.environ['NY27_REQUEST_FILE'])
Q=dict(version='clean167',provider='Modal',gpu=GPU,job=os.environ['NY27_JOB_ID'],
       request=sha(REQUEST),script=sha(__file__),task=os.environ['MODAL_TASK_ID'],
       utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
       versions={k:version(k) for k in ('numpy','scipy','soundfile')},
       clock=dict(rate=FS,pairs=18*FS,fps=24,channels=2),sources={},files={},receipts={},monitors={})
CUES=[]

# Reproduce the original bus arithmetic, including stereo reflection delays.
def n(t):return round(t*FS)
def db(x):return float(20.*np.log10(max(1.e-12,float(x))))
def amp(x):return np.power(10.,np.asarray(x)/20.)
def rms(x):return db(np.sqrt(np.mean(x*x,dtype='f8')))
def check(v,msg):
    if not v:raise ValueError(msg)
def pcm(x):return hashlib.sha256(np.ascontiguousarray(x,dtype='<f4').tobytes()).hexdigest()
def blank():return np.zeros((END,2),dtype='f8')
B={k:blank() for k in ('wash','air','mur','laugh')}
@lru_cache(None)
def read(i):
    row=parts['sources'][str(i)]
    p=P(row['file'])
    check(sha(p)==row['sha'],'Changed source '+str(p))
    stop=21.
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(p),'-map','0:a:0','-t',str(stop),'-ar','48000','-ac','2','-f','f64le','-'])
    x=np.frombuffer(raw,'<f8').reshape(-1,2)
    check(np.isfinite(x).all(),'Invalid source')
    Q['sources'][str(i)]=dict(file=str(p),sha=sha(p),pairs=len(x),digest=pcm(x))
    check(Q['sources'][str(i)] == row,'Decoded input changed '+str(i))
    return x
def band(x,lo=0,hi=0):
    for hz,k in [(lo,'highpass'),(hi,'lowpass')]:
        if hz: x=signal.sosfilt(signal.butter(2,hz,fs=FS,btype=k,output='sos'),x,axis=0)
    return x

def level(x,d=.080):
    q=ndimage.uniform_filter1d(np.mean(x*x,axis=1),n(d),mode='constant')
    return db(np.sqrt(q.max()))

def taper(x,a,b):
    y=x.copy()
    for edge,count in ((y,n(a)),(y[::-1],n(b))):
        if count: edge[:count]*=(.5-.5*np.cos(np.linspace(0,np.pi,count)))[:,None]
    return y

def pan(x,p,w):
    center=np.mean(x,axis=1,keepdims=True)
    theta=(1.+np.asarray(p))*np.pi/4.
    return (center+w*(x-center))*np.sqrt(2.)*np.column_stack((np.cos(theta),np.sin(theta)))

def place(bus,i,source_in,source_out,t,level_db,p0,p1,width,hp,lp,fade_in,fade_out,ride,
          returns=(),peak_ceiling=-11.5):
    # Keep direct audio at its original speed. Every reflection comes from this
    # exact take with an independent route to the other side of the listener.
    start,stop=n(source_in),n(source_out)
    x=read(i)[start:stop]
    check(len(x)==stop-start and n(t)+len(x)<=END,'Source cut '+str(i))
    y=band(x,hp,lp)
    y=taper(y,fade_in,fade_out)
    g=np.arange(len(x))/FS
    position=p0+(p1-p0)*(.5-.5*np.cos(g*np.pi/g[-1]))
    y=pan(y,position,width)
    trim=level_db-level(y)
    y*=amp(trim+np.interp(g,*zip(*ride)))[:,None]
    reduction=min(0.,peak_ceiling-db(abs(y).max()))
    y*=amp(reduction)
    dst=B[bus]
    s=n(t)
    dst[s:s+len(y)]+=y
    reflected=[]
    for delay,p,gain,cutoff in returns:
        at=s+n(delay)
        # A short low reflection from water, an intermittent response off
        # nearby hulls, then a softer spread of the same sound across the bay.
        z=pan(band(y,233,cutoff),p,.16)*amp(gain)
        end=min(len(dst),at+len(z))
        if at<end: dst[at:end]+=z[:end-at]
        reflected.append(dict(delay_pairs=n(delay),pan=p,db=gain,lowpass_hz=cutoff))
    CUES.append(dict(bus=bus,source=i,source_pairs=[start,stop],seconds=[source_in,source_out],
                     output_pairs_direct=[s,s+len(y)],local_frames_direct=[s/FR,(s+len(y))/FR],
                     highpass=hp,lowpass=lp,pan=[p0,p1],width=width,edges=[fade_in,fade_out],
                     ride=ride,trim_db=trim+reduction,max_rms_80ms_dbfs=level(y),
                     peak_dbfs=db(abs(y).max()),peak_pair=s+int(np.argmax(abs(y).max(axis=1))),
                     reflections=reflected))


def folder(job):
    return P('records/cloud')/job/'files/Production/Midnight/records'


def manifest(path, expected=None):
    signature=sha(path)
    check(expected is None or signature == expected,'Changed receipt '+str(path))
    Q['receipts'][str(path)]=signature
    return json.loads(path.read_bytes())


parts=manifest(folder('wake09cast')/'wake/record.json',
               '7669c5be31a3639fb54a6eade17db1188803f4adf78510c8fef195800e238859')
edl=manifest(folder('voices165')/'wake/record.json',
             '2cd28627e3c206e0ef6d70e1090c3b2204a457568a98d80aa59733e99adf6bc9')
old=manifest(P('records/cloud/inside166b/run.json'))
film='12f320d0ff0a51a0191ce4be61e5a8c755c056dc7b886ef09f20b5a60979c3c1'
check(old['rc']==0 and old['request']=='inside166b' and old['remote']=='Modal'
      and old['outputs']['Reviews/Midnight/Tests/166.mp4'][1]==film,'Different 166 film')
Q['picture_reference']=film
check(parts['version']=='wake09' and parts['common_gain']==1 and edl['version']=='wake12','Cue lineage')
place('wash',843242,2.391,8.371,0.,-36.69,-.15,-.04,.921,95,3470,.008,.391,
       [(0.,.14),(.91,-.09),(2.7,.77),(3.7,-1.29),(4.91,-.8),(5.2,-4.),(5.95,-10.)])
place('air',259900,.3,5.54,0.,-36.01,.033,.095,1.08,93,924,.008,.28,
      [(0.,-.26),(2.51,.54),(3.61,-.73),(4.93,-.59),(5.16,-4.)])
place('mur',686975,1.33,6.016,0.,-28.95,.018,.092,.98,138,3280,.007,.517,
      [(0.,.78),(.87,.05),(2.05,.37),(2.78,-2.),(3.43,-3.31),(4.45,-6.18)])
place('mur',834339,8.171,9.855,.305,-32.49,-.39,-.33,.87,182,4270,.18,.39,
      [(0.,-.55),(.4,.67),(1.08,-.61),(1.6,-1.17)])
place('laugh',458101,.052,.984,1.249,-26.97,-.277,-.235,.783,131,10710,.027,.117,
      [(0.,-.26),(.185,.06),(.54,-.25),(.86,-1.95)],
      [(.00634,.18,-14.35,7040),(.03775,-.53,-19.83,4680),(.1043,.17,-22.04,3510)])

# The old wide return and hands do not enter these two source intervals.
laugh=CUES[-1]
check(laugh['source']==458101 and laugh['peak_pair']==next(
    c['peak_pair'] for c in parts['cues'] if c['bus']=='laugh'),'Different close laugh')
check(len(laugh['reflections'])==3,'Return mismatch')
check(all(c['bus'] in ('air','wash','mur','laugh') or
          c['output_pairs_direct'][0]>=n(2.955) for c in parts['cues']),'Overlapping cue')
Q['omitted']=laugh
Q['retained_cues_before_claps']=CUES[:-1]


def load(p,digest,length):
    check(sha(p)==digest,'Changed input '+str(p))
    a,rate=sf.read(p,dtype='float32',always_2d=True)
    check(a.shape==(length,2) and rate==FS and np.isfinite(a).all(),'Changed format '+str(p))
    Q['sources'][str(p)]={'sha':digest,'pcm':pcm(a),'pairs':length}
    return a


root=folder('inside166b')/'music'
prior={}
for k in ('mix','fx','score'):
    name=k+'.wav'
    prior[k]=load(root/name,old['outputs']['Production/Midnight/records/music/'+name][1],18*FS)
    check(pcm(prior[k])==edl['matched'][k]['master'],'166 no longer matches 165 '+k)
previous=load(folder('voices164b')/'wake/claps.wav',
              '100e3e904a5860cba1c4411e327482501b12fd72f7f11b4223624e6ac64283ba',END)
start=n(1.10)
shift=n(2.)
begin,end=n(.746),n(.955)
fade=n(.014)
first=n(.149)
check(edl['edit']['original_start']==start and edl['edit']['overlap']==[begin,end]
      and edl['edit']['fade_in']==fade and edl['edit']['source_resume']==shift+end
      and first==edl['timing_pairs']['laugh_direct_start'],'Wrong splice')
check(not np.any(B['laugh'][shift+begin:]),'Laugh in outgoing bed')


def opening(a):
    incoming=a[start:start+end].astype('f8')
    incoming[:fade]*=(.5-.5*np.cos(np.linspace(0.,np.pi,fade)))[:,None]
    result=previous[shift:shift+end].copy()
    result[:begin]=incoming[:begin]
    phase=(.5-.5*np.cos(np.linspace(0.,np.pi,end-begin)))[:,None]*(np.pi/2.)
    result[begin:]=incoming[begin:]*np.cos(phase)+result[begin:]*np.sin(phase)
    return result


bed=B['air']+B['wash']
original=(bed+(B['mur']+B['laugh'])).astype('<f4')
clean=(bed+B['mur']).astype('<f4')
check(pcm(original[start:start+end])==pcm(previous[start:start+end]),'Original 164b cue mismatch')
reference=opening(original)
check(pcm(reference)==pcm(prior['mix'][:end])==pcm(prior['fx'][:end]),'166 opening reconstruction mismatch')
clean_head=opening(clean)
check(pcm(clean_head[:first])==pcm(reference[:first]),'Early change')
Q['edit']=dict(muted_bus='laugh',reference_pcm=pcm(reference),source_splice=edl['edit'],
    expected_window_exclusive=[first,end],unchanged_cues={k:v for k,v in edl['timing_pairs'].items()
                                                         if not k.startswith('laugh')},
    verification='The five-cue control reproduced the 164b source interval and both approved 166 heads bit for bit.')

tracks={}
for k,orig in prior.items():
    result=orig.copy()
    path=OUT/(k+'.wav')
    if k=='score':
        path.write_bytes((root/path.name).read_bytes())
    else:
        result[first:end]=clean_head[first:end]
        sf.write(path,result,FS,subtype='FLOAT')
    y,rate=sf.read(path,dtype='float32',always_2d=True)
    check(rate==FS and y.shape==(18*FS,2) and pcm(y)==pcm(result),'Save mismatch '+k)
    check(pcm(y[:first])==pcm(orig[:first]) and pcm(y[end:])==pcm(orig[end:]),'Outside edit '+k)
    changes=np.flatnonzero(np.any(y.view('<u4')!=orig.view('<u4'),axis=1))
    check((k=='score' and len(changes)==0) or (k!='score' and len(changes)>0),'Unexpected changes '+k)
    Q['files'][k]=dict(path=path.name,sha=sha(path),pcm=pcm(y),pairs=len(y),reference_pcm=pcm(orig),
                       changed_pairs=len(changes),changed_exclusive=[int(changes[0]),int(changes[-1])+1]
                       if len(changes) else None,prefix_identical=True,suffix_identical=True,
                       unchanged_suffix_from=end,suffix_pcm=pcm(y[end:]),peak_dbfs=db(abs(y).max()))
    tracks[k]=y
mix=tracks['mix']
check(np.max(abs(mix.astype('f8')-tracks['fx']-tracks['score']))<1.e-6,'Mix error')
check(not np.any(mix[[0,-1]]) and np.isfinite(mix).all(),'Bad endpoints')
Q['peak4_dbfs']=db(abs(signal.resample_poly(mix,4,1,axis=0,window=('kaiser',9.3))).max())
check(Q['peak4_dbfs']<0,'Overload')
for name,duration in [('first',6),('full',18)]:
    buf=io.BytesIO()
    sf.write(buf,mix[:duration*FS],FS,format='WAV',subtype='PCM_16')
    raw=buf.getvalue()
    path=OUT/(name+'.b64')
    path.write_bytes(base64.b64encode(raw))
    Q['monitors'][name]=dict(first_pair=0,pairs=duration*FS,wav_sha=hashlib.sha256(raw).hexdigest(),
                             b64_sha=sha(path),file=path.name,format='48kHz stereo PCM16')
check(verified()==GPU,'GPU changed')
Q['limits']='Verified the uncompressed sources. The encoded AAC requires separate inspection.'
(OUT/'record.json').write_text(json.dumps(Q,indent=1,allow_nan=False)+'\n')
print('CHECKPOINT removed 458101 and three returns only, changed extent',
      Q['files']['mix']['changed_exclusive'],'peak4',Q['peak4_dbfs'],flush=True)
print('COMPLETE voice167',pcm(mix),flush=True)
