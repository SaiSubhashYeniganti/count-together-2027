"""Private 99c opening only. Control and first hearing. 384000 pairs."""
from guard99 import *
import base64,io,re,datetime
import numpy as np
import soundfile as sf
from scipy import signal,ndimage
from functools import lru_cache
from importlib.metadata import version
out=P('records/wake')
out.mkdir()
FS=48000
END=8*FS
FR=2000
NEW=P('records/cloud/arrivalhearing01/files/Production/Midnight/records/audition')
OLD=P('records/cloud/sailsmix98a/files/Production/Midnight/lab/landmarks/hearing/out')
M=P('../../Audio/Midnight')
WHERE={i:NEW/f'{i}.mp3' for i in (362954,456800,493717)}
for i,uid in [(843242,7529214),(686975,341440),(834339,9616576)]:
    WHERE[i]=P('lab/landmarks/hearing/sources')/f'{i}_{uid}-hq.mp3'
for i in [259900,573624,783728]:
    WHERE[i]=M/'real'/('259900-full.mp3' if i==259900 else f'{i}.mp3')
WHERE[458101]=M/'foley/field/458101.mp3'
WHERE[399931]=M/'foley/table/399931-5691987-5751963.wav'
WHERE[411638]=P('lab/landmarks/hearing/sources/411638_2940947-hq.mp3')
WHERE[238638]=M/'real/238638.mp3'
WHERE[641975]=P('records/cloud/arrivalhearing02/files/Production/Midnight/records/audition/641975.wav')
src=json.loads((NEW/'sources.json').read_text())
prev=json.loads((OLD/'checks.json').read_text())
Q={'sources':{},'version':'wake09','gpu':GPU,'request':sha(os.environ['NY27_REQUEST_FILE']),'script':sha(__file__),
   'clock':dict(rate=FS,pairs=END,step=FR,ten=144,nine=168),
   'imported':{},'files':{},'versions':{k:version(k) for k in ('numpy','scipy','soundfile')}}
CUES=Q['cues']=[]
def n(t):return round(t*FS)
def db(x):return float(20.*np.log10(max(1.e-12,float(x))))
def amp(x):return np.power(10.,np.asarray(x)/20.)
def rms(x):return db(np.sqrt(np.mean(x*x,dtype='f8')))
def check(v,msg):
    if not v:raise ValueError(msg)
def pcm(x):return hashlib.sha256(np.ascontiguousarray(x,dtype='<f4').tobytes()).hexdigest()
def blank():return np.zeros((END,2),dtype='f8')
B={name:blank() for name in ('wash','air','mur','laugh','clap','ten','near','crowd','break','giggle','breath','shore')}
@lru_cache(None)
def read(i):
    p=WHERE[i]
    if str(i) in src and 'sha' in src[str(i)]:check(src[str(i)]['sha']==sha(p),'Unexpected sound')
    stop={573624:53.702,783728:1.892}.get(i,21.)
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(p),'-map','0:a:0','-t',str(stop),'-ar','48000','-ac','2','-f','f64le','-'])
    x=np.frombuffer(raw,'<f8').reshape(-1,2)
    check(np.isfinite(x).all(),'Invalid source')
    Q['sources'][str(i)]=dict(file=str(p),sha=sha(p),pairs=len(x),digest=pcm(x))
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


def part(name):
    data=prev['parts'][name]
    file=OLD/'parts'/(name+'.wav')
    x,r=sf.read(str(file),always_2d=True,dtype='float64')
    check(sha(file)==data['sha256'] and pcm(x)==data['samples_f32le_sha256'] and r==FS,'Changed stem')
    Q['imported'][name]=data
    return x
# 0-6. Preserve room for a genuine caught breath.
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
boat=blank()
# The boat bed is made of the recorded water alone on this version.
t=np.arange(END)/FS
boat*=amp(np.interp(t,[5.,5.21,5.53,5.97,6.42,7.32,7.88],[-15.6,-16.,-14.9,-15.45,-14.71,-15.72,-16.45]))[:,None]
place('wash',843242,14.98,18.33,4.65,-36.54,-.15,.043,1.06,81,3040,.388,.015,
       [(0.,-.94),(.47,.35),(1.09,.16),(1.74,-.49),(2.43,-1.93),(3.35,-4.72)])
place('mur',834339,7.584,9.340,4.236,-34.72,-.039,-.011,1.08,168,2300,.303,.417,
       [(0.,-.85),(.45,-.19),(.83,-.42),(1.325,-1.89),(1.75,-4.42)])
place('breath',411638,2.455,2.726,5.669,-37.52,-.154,-.096,.859,264,7740,.038,.088,
       [(0.,-3.27),(.113,.15),(.281,-1.33)])
whistle=blank()
whistle[2*FS:5*FS]=part('whistles')
quiet=blank()
quiet[7*FS:]=part('voices')[5*FS:]
# Recorded hands, not a metronome. No pitch or speed change.
def clap(src,peak,hit,level,side,tail,low,thickness):
    t=hit-.038
    place('clap',src,peak-.038,peak+tail,t,level,side,side,thickness,111,low,.011,tail*.43,
          [(0.,0.),(.08,-.1),(.4,-1.)],
          [(.0029,side*.44,-15.1,5460),(.02465,-side,-17.71,5360),
           (.06722,.35,-21.47,4760),(.13698,-.61,-24.22,3930),(.2483,-.25,-28.26,3310)],-8.4)
clap(362954,.141,3.,-26.28,.212,.187,9360,.63)
clap(362954,1.069,4.,-26.49,.195,.212,9621,.69)
clap(456800,1.253,4.026,-27.63,-.37,.42,8479,.76)
clap(456800,8.637,3.946,-30.19,.48,.399,7240,.68)
clap(362954,1.995,5.,-26.44,.185,.214,9440,.71)
clap(456800,3.707,4.987,-29.,-.278,.377,9209,.76)
clap(456800,16.068,5.013,-28.56,.438,.424,7800,.69)
clap(456800,11.132,5.044,-29.7,-.485,.444,6980,.93)
clap(493717,.048,5.025,-26.63,-.047,.417,8300,1.14)
clap(456800,6.182,5.085,-30.45,.12,.376,6590,.68)
water=[(.012,.41,-15.71,7340),(.042,-.3,-16.33,5310),(.087,.32,-17.41,4761),
       (.166,-.57,-19.32,4595),(.2574,.513,-21.74,3844),(.364,-.29,-24.56,3062)]
# Separate the close pair from the crowd for the first word.
B['pair']=blank()
B['street']=blank()
place('pair',783728,.045,.931,5.979,-25.27,.198,.137,.868,276,10410,.043,.183,
      [(0.,-1.3),(.078,-.31),(.164,.41),(.27,.24),(.44,-.32),(.685,-.87)],water[:3])
place('street',573624,51.939,52.466,5.932,-19.78,-.185,-.08,.979,133,9032,.062,.093,
      [(0.,-1.42),(.103,.05),(.29,.18),(.51,.487),(.663,-.28),(.795,-.43)],
      [(.018,.27,-18.74,7160),(.038,-.34,-19.41,6010),(.087,.36,-21.16,5060),
      (.145,-.28,-22.44,4510),(.188,.32,-24.06,4110),(.287,-.41,-25.2,3920),
      (.312,.2,-26.41,3180),(.397,-.17,-27.43,3061)],-7.68)

def tails(x):
    x=x.copy()
    # Quiet tail without a distinct echo. Both channels use the same original voices.
    rng=np.random.default_rng(4056)
    h=np.arange(n(.963))/FS
    circulation=np.clip((h-.045)/.132,0.,1.)*np.exp(-5.1*np.maximum(0.,h-.134))
    circulation*=np.clip((h[-1]-h)/.162,0.,1.)
    segment=x[n(5.914):].mean(axis=1)
    for ci in range(2):
        river=rng.standard_normal(len(h))*circulation
        river=river*np.power(10.,-12.7/20.)/np.sqrt(np.sum(river**2))
        wake=signal.fftconvolve(band(segment,319,4145),river)[:len(segment)]
        x[n(5.914):,ci]+=wake
    Q['diffuse']=dict(seed=4056,initial_ms=45,power=-12.7,filter=[319,4145])
    
    
    return x
place('crowd',573624,52.797,53.702,6.907,-20.24,-.179,-.092,.978,118,7970,.044,.078,
      [(0.,-1.18),(.113,.23),(.32,.63),(.51,-1.01),(.66,-3.45),(.82,-4.19)],
      [(.023,.31,-13.13,7340),(.067,-.37,-15.17,5491),(.141,.41,-18.19,5140),(.236,-.55,-19.23,4340)],-5.4)
place('near',783728,.872,1.892,6.932,-23.89,.172,.15,.848,131,9110,.026,.148,
      [(0.,-.65),(.109,.28),(.54,-.52),(.73,-3.48)],water,-9.5)
place('break',238638,7.169,7.859,7.31,-16.93,.262,.296,.772,172,8600,.061,.048,
      [(0.,-4.16),(.16,-3.27),(.29,-.13),(.411,.64),(.611,-.29)],
      [(.016,-.219,-14.23,5650),(.057,.173,-17.12,4480),(.145,-.42,-18.26,4170)],-6.8)
place('giggle',399931,.382,1.07,7.31,-18.67,.252,.277,.774,174,8800,.081,.068,
      [(0.,-4.22),(.16,-1.73),(.29,.026),(.49,-.24),(.652,-2.7)],
      [(.016,-.219,-16.3,5650),(.057,.173,-17.12,4480),(.145,-.42,-21.41,4170)],-7.8)
# Public HQ input clipped from [7.95,12.21] s. Keep only the group Nine.
place('shore',641975,3.164,4.099,6.985,-23.64,.215,.19,.873,172,6031,.032,.133,
      [(0.,-1.39),(.15,-.33),(.538,-.89),(.895,-4.63)],
      [(.007,-.11,-14.,5590),(.051,-.34,-17.26,5150),(.098,.26,-18.26,4930),(.166,-.51,-20.13,3870)])
def edge(x):return taper(x,.00071,.012)
def peak4(x):return db(abs(signal.resample_poly(x,4,1,axis=0,window=('kaiser',9.3))).max())
def write(key,x,monitor=True):
    y=x.astype('f4')
    check(y.shape==(END,2) and np.isfinite(y).all() and not np.any(y[[0,-1]]),key)
    p=out/(key+'.wav')
    sf.write(str(p),y,FS,subtype='FLOAT')
    info=Q['files'][key]=dict(path=p.name,sha=sha(p),pcm=pcm(y),peak=db(abs(y).max()),rms=rms(y),
        seconds=[round(rms(y[i:i+FS]),2) for i in range(0,END,FS)])

    if monitor:
        q=io.BytesIO()
        sf.write(q,y,FS,format='WAV',subtype='PCM_16')
        (out/(key+'.b64')).write_bytes(base64.b64encode(q.getvalue()))
        info['monitor']=hashlib.sha256(q.getvalue()).hexdigest()
    if key in ('claps','whistles','plain','old','no_laugh'):
        info['peak4']=peak4(y)
        v=sp.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-i',str(p),'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],stdout=sp.PIPE,stderr=sp.PIPE,text=True,check=True)
        info['ebur128']=v.stderr[-338:]
        print(key,info['seconds'],info['peak4'],flush=True)
# A common total across controls. There is no score.
bed=boat+B['air']+B['wash']
nearby=B['mur']+B['laugh']+B['breath']
dxb=B['near']+B['crowd']
reference=tails(B['pair']+B['street'])
span=slice(n(5.94),n(6.58))
t=np.arange(END)/FS
def match(src):
    r=rms(reference[span])-rms(src[span])
    return src*amp(r),float(r)
real=tails(B['street'])
# Ease an early unrelated whoop out before the T. Retain the vowel, attack and time.
env=amp(np.interp(t,[5.95,5.985,6.01,6.041,6.08,6.25,6.34,6.42,6.56],[-14.,-9.,-4.,-.3,0.,.35,-.7,-1.25,-2.]))[:,None]
# Do not transpose anyone. Test the body of the recorded shout.
def rounder(a):
    y=band(a,148,700)
    return .88*a+.46*y
ground=tails(rounder(B['street']*env))
support=tails(B['street']*env+amp(np.interp(t,[6.,6.08,6.16,6.26,6.42],[-12.,-9.,-12.,-26.,-39.]))[:,None]*B['pair'])
drop9=B['crowd']+amp(-9.2)*B['near']
drop9=drop9*amp(rms(dxb[n(6.935):n(7.47)])-rms(drop9[n(6.935):n(7.47)]))
group=bed+nearby+B['clap']+B['break']
old=edge(group+reference+dxb)
assert pcm(old)=='0dc239c3a454c5719de1ae1aa07a33f822c1c184f0fd2d2ced340c7502b58f35',('control drift',pcm(old))
# Keep each natural pitch and word duration. Capture the first word only.
CAST=P('records/cloud/realcount02/files/Production/Midnight/records/cast')
provenance=json.loads((CAST/'sources.json').read_text())
Q['cast']={}
def actor(i,early,late,t0,side,hpf,lpf):
    info=next(x for x in provenance['sources'] if int(x['key'])==i)
    WHERE[i]=CAST/f'{i}.wav'
    assert info['wav']==sha(WHERE[i])
    src=read(i)
    p=src[n(early):n(late)]
    s=n(.006)
    levels=np.sqrt(np.mean(p[:len(p)//s*s].reshape(-1,s*2)**2,axis=1))
    ix=np.where(ndimage.uniform_filter1d((levels>levels.max()*amp(-21.)).astype(float),7)>.39)[0]
    a=int(ix[0])
    b=next((int(ix[j]) for j in range(len(ix)-1) if ix[j+1]-ix[j]>17),int(ix[-1]))
    s0=max(early,early+.006*a-.042)
    s1=min(late,early+.006*b+.122)
    ss=early+.006*a
    key='actor'+str(i)
    B[key]=blank()
    place(key,i,s0,s1,t0-(ss-s0),-20.,side,.86*side,.27,hpf,lpf,.008,.052,
        [(0.,-.7),(.042,.05),(.165,.42),(.32,.0),(.56,-.8)],
        [(.010,-side*.53,-12.83,6240),(.035,.19,-15.25,5120),(.086,-.43,-16.9,4100),(.164,.51,-20.23,3390)],-6.7)
    Q['cast'][str(i)]=dict(record=info,start=s0,end=s1,source=ss,attack=t0,body=.006*(b-a))
    print('CHECKPOINT cut',i,s0,s1,ss,t0,flush=True)
    write('word'+str(i),edge(B[key]))
    return B[key]
d=actor(259705,.79,1.797,5.995,.119,111,8300)
b=actor(161521,.01,.829,6.053,-.271,127,6860)
c=actor(401342,.00,.792,6.076,.352,146,6130)
a=actor(433696,.21,.842,6.021,-.092,105,6970)
back=B['street']*env
gather=tails(.81*d+.51*b+.28*c+.78*back)
shout=tails(1.05*d+.27*b+.24*a+.46*back)
shared=tails(.56*d+.44*b+.6*c+.68*a+.63*back)
wide=tails(.62*d+.31*b+.26*a+1.25*back)
Q['tests']={}
cases={'h':(reference,dxb),'p':(gather,dxb),'q':(shout,dxb),'v':(shared,dxb),'y':(wide,dxb)}
choose=sys.argv[1] if len(sys.argv)>1 else 'p'
for key,(call,other) in cases.items():
    start,gain=match(call)
    mix=edge(group+start+other)
    peak=peak4(mix)
    assert peak < -.3
    Q['tests'][key]=dict(gain=gain,peak=peak,hash=pcm(mix),same_start=pcm(mix[:n(5.932)])==pcm(old[:n(5.932)]),same_end=pcm(mix[n(7.08):])==pcm(old[n(7.08):]),same_nine=pcm(other)==pcm(dxb))
    write(key,mix)
    if key==choose:
        B['ten']=start
        current=other
        print('CHECKPOINT chosen code',key,peak,flush=True)
        write('claps',mix,False)
        write('fx',mix,False)
write('source1',edge(B['street']))
write('source2',edge(B['pair']))
write('alone9',edge(current))
write('ten',edge(B['ten']))
write('voices',edge(nearby+B['ten']+current+B['break']),False)
write('count',edge(B['ten']+current+B['break']),False)
write('score',blank(),False)
write('hands',edge(B['clap']),False)
write('air',edge(bed),False)
write('breath',edge(B['breath']),False)
Q['common_gain']=1.
Q['chosen']=choose
Q['ten_return_after_nine_dbfs']=rms(B['ten'][slice(n(7.),n(7.57))])
Q['control']='h = 159 verified PCM, p = three against live, q = nearer call, v = four evenly spread, y = field in front. No pitch changes or change to Nine.'
(out/'record.json').write_text(json.dumps(Q,indent=1))
