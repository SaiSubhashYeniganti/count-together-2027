"""Private sound stage for the passage of 94. 24 frames, 48k stereo.
Times in this file are picture frame numbers or sample-accurate in-points.
Do not overwrite mixes. All rendered elements carry actual source offsets.
Intelligible sound comes from recordings of groups counting aloud.
"""
from pathlib import Path
import sys, os, math, json, hashlib, shutil, datetime
from functools import lru_cache
import numpy as np
import soundfile as sf
from scipy import signal,ndimage
fs=48000
first=48
stop=336
audio=Path('../../Audio/Midnight')
frames=(stop-first)*2000
def db(x):return 20*np.log10(np.maximum(1e-8,x))
def amp(x):return np.power(10.,np.asarray(x)/20.)
def level(x):return db(np.sqrt(np.mean(x*x)))
def n(t):return int(round(t*fs))
def at(f):return int(round((f-first)*2000))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def filt(x,f,mode='lowpass',q=2):
    return signal.sosfilt(signal.butter(q,f,btype=mode,fs=fs,output='sos'),x,axis=0)
def lo(x,hz):return filt(x,hz) if hz else x
def hi(x,hz):return filt(x,hz,'highpass') if hz else x
def balance(x,c=0,w=1.):
    if x.ndim==1:x=x[:,None]
    a=np.pi/4.+np.pi/4.*c
    m=x.mean(axis=1,keepdims=True)
    return (m+(x-m)*w)*np.array([np.cos(a),np.sin(a)])[None,:]*np.sqrt(2.)
def gain(x,p,start=0,rate=fs):
    return x*amp(np.interp(start+np.arange(len(x))/rate,*zip(*p)))[:,None]
def taper(x,r=.005,s=.039):
    y=np.array(x,copy=True)
    for a,m in [(y,n(r)),(y[::-1],n(s))]:
        if m>0:
            m=min(m,len(x))
            a[:m]*=(.5-.5*np.cos(np.linspace(0.,np.pi,m)))[:,None]
    return y
def stamp(x,y,k):
    st=max(0,k);end=min(len(x),k+len(y))
    if end>st:x[st:end]+=y[st-k:end-k]
def fit(x,db0,v=.095):
    # Reference a loud syllable, never the time between phrases.
    e=np.mean(x*x,axis=1)
    m=ndimage.uniform_filter1d(e,min(len(x),n(v)),mode='constant')
    g=amp(db0-.5*db(m.max()))
    return x*g
def source(k):
    places=[audio/'real',audio/'foley'/'field',audio/'foley'/'crowd',audio.parent/'Tide'/'practical'/'field',audio/'score']
    for d in places:
        for p in d.glob(str(k)+'*'):
            if p.suffix in ('.mp3','.ogg','.wav'):return p
    raise FileNotFoundError(k)
sheet=[]
@lru_cache(None)
def sound(k):
    file=source(k)
    # Keep the same decode and origin as the native source auditions.
    import subprocess as sp
    spec=sp.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_entries','stream=sample_rate,channels','-of','json',file])
    s=json.loads(spec)['streams'][0]
    r,c=int(s['sample_rate']),int(s['channels'])
    duration=12. if k in [259900,332207,416453] else 68.
    decoded=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',file,'-map','0:a:0','-t',str(duration),'-f','f64le','-'])
    x=np.frombuffer(decoded,dtype='<f8').reshape((-1,c))
    if r!=fs:
        g=math.gcd(fs,r)
        x=signal.resample_poly(x,fs//g,r//g,axis=0,window=('kaiser',10.3))
    return x
def read(k,a,b,velocity=1.):
    x=sound(k)[n(a):n(b)]
    if velocity!=1.:
        from fractions import Fraction
        rate=Fraction(velocity).limit_denominator(500)
        x=signal.resample_poly(x,rate.denominator,rate.numerator,axis=0)
    return x
def blank():return np.zeros((frames,2))
buses={k:blank()for k in ['people','practical','air','release','music']}
aux={k:blank()for k in ['street','roof','flat','square','slap']}
def cue(name,bus,k,start,end,frame,rms,pan=0.,width=1.,hp=65,lp=14900,attack=.02,tail=.067,space=None,velocity=1.,shape=None,env=None):
    assert k
    x=read(k,start,end,velocity)
    assert len(x)>0 and abs(len(x)/fs-(end-start)/velocity)<.007,(k,start,end,len(x)/fs)
    x=lo(hi(x,hp),lp)
    if shape:x=shape(x)
    x=taper(fit(balance(x,pan,width),rms),attack,tail)
    if env:x=gain(x,env,frame,2000)
    stamp(buses[bus],x,at(frame))
    if space:
        for echo,v in space.items():stamp(aux[echo],x*amp(v),at(frame))
    sheet.append(dict(name=name,track=bus,source=k,a=start,b=end,frame=frame,target=rms,pan=pan,width=width,highpass=hp,lowpass=lp,attack=attack,release=tail,send=space,velocity=velocity,shape=shape.__name__ if shape else None,automation=env))
def impulse(key,seed,pr,delays,g0,rt,hz):
    # Inhomogeneous early reflections separated from the late diffuse return.
    # Energetic model for the four listening perspectives, no direct sound.
    rng=np.random.default_rng(seed)
    m=n(rt+.248);t=np.arange(m)/fs
    ir=rng.normal(size=(m,2))
    z=np.maximum(0.,t-pr)
    env=(1.-np.exp(-z/.047))*np.exp(-6.9*z/rt)
    ir*=env[:,None]
    ir=lo(hi(ir,162.),hz)
    ir/=np.sqrt(np.sum(ir**2)/2.)
    ir*=g0
    for ms,p,v in delays:
        for c,d in enumerate([p,-p]):
            i=round(ms*.001*fs+16*d)
            ir[i,c]+=amp(v)*np.sqrt(1.-d)
    return ir
def wet():
    programs=dict(
        flat=(41,.012,[(4.1,-.33,-6.8),(7.7,.73,-8.6),(12.61,-.12,-10.4),(17.36,-.53,-8.3),(26.18,.593,-13)],.856,.44,7300),
        street=(43,.044,[(12.5,-.7,-9.4),(33.81,.83,-5.6),(59.02,-.53,-7.4),(86.11,.05,-12.7)],.96,1.34,5500),
        square=(47,.124,[(62.38,-.42,-8.1),(86.71,.46,-8.9),(143.96,-.04,-10.3),(239.4,.71,-11.6)],1.09,2.72,3410),
        slap=(46,.096,[(72.3,.64,-6.1),(113.,-.21,-9.4),(184.7,-.55,-12)],.63,.974,5600),
        roof=(51,.027,[(5.23,.18,-11.4),(17.904,-.97,-5.36),(27.55,.72,-8.22),(45.87,-.595,-8.71)],.91,.74,6740))
    r=blank()
    for k,pars in programs.items():
        ir=impulse(k,*pars)
        v=aux[k]
        mono=.55*v+.45*v.mean(axis=1,keepdims=True)
        out=signal.oaconvolve(mono,ir,axes=(0,))[:len(r)]
        if k=='square':out=gain(out,[(94,0),(96,-2),(99,-16),(132,-14),(136,-5),(141,0),(152,-4),(212,-2),(237,-4),(245,0)],48,2000)
        r+=out
    return r

def crowd():
    # Maintain a real breath and decay for each call. No vocal stretching.
    # In points include a little air, led by the actual consonant.
    f=(48,72,96,120,144,168,192,216)
    centre=[.196,1.261,2.299,3.412,4.476,5.468,6.49,7.47]
    m_start=[0,1.05,2.162,3.168,4.229,5.321,6.322,7.374]
    m_end=[1.081,2.242,3.196,4.282,5.328,6.373,7.398,8.47]
    room=[2.015,2.984,3.965,5.107,6.078,7.006,7.932,8.991]
    rs=[1.951,2.872,3.89,4.902,5.948,6.916,7.811,8.836]
    re=[2.842,3.846,4.89,5.901,6.889,7.82,8.801,9.818]
    trp_on=[53.813,54.716,55.74,56.571,57.537,58.414,59.237,60.064]
    trp_s=[53.68,54.522,55.529,56.39,57.357,58.22,59.069,59.915]
    trp_e=[54.389,55.227,56.291,57.235,58.197,59.18,59.85,60.692]
    def even(x):
        st=x.std(axis=0)
        return x/st[None,:]
    def clarity(x):return x+.32*hi(x,1812.)
    for i,p in enumerate(f):
        name=['Eight','Seven','Six','Five','Four','Three','Two','One'][i]
        depth=[dict(square=-7.9),dict(square=-8.4),dict(street=-3.),dict(street=-5.),dict(street=-7.8),dict(street=-8.6),dict(street=-6.4),dict(square=-6.6,street=-9.8)][i]
        a=m_start[i]
        cue(name+' down the avenue','people',641975,a,m_end[i],
            p+(a-centre[i])*24.+[.08,-.24,1.79,.51,.61,1.73,.206,-.37][i],
            [-22.7,-22.9,-40.,-27.6,-41.8,-42.6,-36.8,-24.5][i],
            [.056,-.043,-.017,-.08,.148,.064,.082,-.048][i],1.035,116,
            [8930,8410,1011,4427,3520,3510,3881,7700][i],.051,.161,depth,shape=even,
            env=[(119,-12),(129.8,-10),(135.4,.44),(140,4.31)] if i==3 else None)
        if i in [0,1,2,3,4,5,6,7]:
            a=trp_s[i]
            cue(name+' shouted','people',573624,a,trp_e[i],
                p+(a-trp_on[i])*24.+[-.52,.68,.52,1.37,-.41,-.18,.773,.487][i],
                [-26.1,-27.8,-40.,-35.6,-34.7,-34.4,-32.9,-23.6][i],
                [-.26,-.279,.08,-.214,-.28,-.351,-.262,-.139][i],.711,107,
                [4930,2209,748,3450,4788,5232,5774,4741][i],.041,.106,
                [dict(street=-4.),dict(square=-3.7),dict(street=-7.),dict(street=-5.),dict(roof=-5.),dict(roof=-6.),dict(roof=-5.),dict(roof=-7.,street=-10.)][i],shape=even)
        if i in [1,2,3,4,5,6,7]:
            a=rs[i]
            cue(name+' near us','people',783728,a,re[i],
                p+(a-room[i])*24.+[.36,.04,.37,-.26,.17,.22,-.525,-.46][i],
                [-34.,-29.6,-23.7,-23.85,-21.75,-21.86,-22.8,-22.2][i],
                [.21,.239,-.102,-.154,-.374,-.166,.097,.07][i],.817,105,
                [6400,6100,11400,10800,9810,8280,10500,12600][i],.022,.089,
                [dict(street=-5.),dict(square=-6.),dict(flat=-6.1),dict(flat=-6.56),dict(roof=-13.1),dict(roof=-12.4,street=-18.6),dict(roof=-11.6),dict(roof=-9.4)][i],1.,shape=clarity)
    for i,(s,t,off)in enumerate([(4.467,5.318,4.708),(5.392,6.262,5.696),(6.296,7.286,6.543)]):
        cue('Lower voices outside','people',667594,s,t,168+24*i+24*(s-off)+[1.27,.62,1.32][i],
            [-27.81,-27.54,-24.9][i],.376,.819,115,7149,.035,.115,dict(street=-9.6))
def inside():
    cue('Not yet','people',458101,.067,.908,78.994,-31.37,.36,.714,142,6280,.069,.138,dict(street=-6.9))
    # Hurry behind the lens. The muffled layer of city sound stays at
    # its original speed while the aperture lets the higher frequencies through.
    cue('Steps behind us','practical',369835,.373,2.094,80.31,-29.3,-.201,.82,46,12000,.035,.085,dict(flat=-6.7),env=[(85,-4),(94,-2),(105,0),(113,2)])
    cue('Brass bolt','practical',563548,1.124,1.959,99.951,-34.61,-.203,.86,89,13711,.035,.091,dict(flat=-8.62))
    cue('Seal','practical',563548,2.231,2.929,124.37,-34.72,-.137,.74,118,9870,.076,.158,dict(flat=-6.46))
    cue('Before the gap','air',259900,.33,3.9,83.,-36.93,0.,.748,69,871,.626,.45,dict(flat=-9.),env=[(95,-5),(111,0),(130,-2),(145,-11)])
    cue('Outside opens','air',259900,1.902,3.97,129.379,-26.95,.047,1.16,139,8200,.302,.378,dict(flat=-12.),env=[(130,-10),(134,-3),(138,0),(141,1.25),(145,.094),(151,-6),(164,-18)])
    cue('At the pane','practical','Sliding_door',1.963,2.851,141.44,-31.81,-.417,.62,84,4570,.066,.115,dict(roof=-7.6))
    cue('Catch on the rail','practical','Sliding_door',.28,.814,147.31,-35.4,-.401,.87,68,5952,.021,.055,dict(roof=-6.8))
    cue('Cotton','practical',459135,1.771,2.638,156.78,-43.63,-.369,.68,146,7130,.037,.179,dict(roof=-12.3))
    cue('Pull up a chair','practical',455673,6.567,7.458,153.51,-36.71,.288,1.,72,9711,.053,.081,dict(roof=-9.37))
    cue('Across the way','people',616086,.075,1.026,176.47,-29.13,-.48,.764,165,6502,.037,.189,dict(roof=-6.1,street=-10.8))
    cue('There at the door','people',333402,.093,.474,183.086,-29.96,.379,.756,127,8690,.041,.113,dict(roof=-6.9,street=-9.8),env=[(183.,-3),(186.,-.73),(188.,0),(192.,0)])
def company():
    take=dict(roof=-12.93,slap=-16.14)
    def rounded(x):return lo(x,4087)+.173*x
    cue('Rolling paper','practical',416453,.015,.379,191.33,-31.78,.341,.82,349,8595,.043,.096,dict(roof=-12.8))
    cue('Early','practical',203246,16.131,16.821,194.27,-23.84,.293,.679,192,6712,.008,.074,take,shape=rounded)
    cue('Coil','practical',460496,14.639,14.98,205.29,-33.77,.42,.774,223,9186,.015,.036,dict(roof=-13.73))
    cue('Handful','practical',416453,.089,.927,208.68,-29.14,.371,.821,121,7473,.028,.219,dict(roof=-5.66,street=-11.9))
    cue('Pop','practical',459135,3.011,3.34,208.69,-31.81,.373,1.,156,5790,.011,.108,dict(roof=-6.48,street=-13.12))
    cue('Catch','people',238638,12.29,13.284,202.78,-23.83,-.193,.932,119,13273,.064,.095,dict(roof=-12.31),env=[(204,0),(208,0),(211,2.91),(214,4.79),(222,5.52)])
    cue('Inhale','people',333402,.107,.436,229.19,-32.04,.171,1.,173,7543,.023,.075,dict(roof=-12.));
    # Give One its own decay. The shout begins on the date.
    cue('First shout','release',333420,0,.899,240.,-21.38,-.294,.74,118,11539,.012,.262,dict(roof=-7.1,street=-8.7))
    cue('The whole street','release',141253,.74,6.127,198.58,-24.43,.069,1.178,111,9947,.51,.375,dict(street=-6.24),
         env=[(211,-28),(232.5,-23),(239.93,-19.7),(241.67,-1.4),(248.,0),(266.,-.378),(286.,-2.18),(306.,-1.8),(335,-7)])
    cue('Two notes from a house','release',212783,0,.929,245.69,-30.7,.13,.83,161,8354,.021,.133,dict(roof=-9.2,street=-9.8))
    cue('Heard over the corner','release',259900,2.486,6.559,239.52,-34.31,-.168,1.13,76,4314,.318,.287,dict(street=-7.71))
    cue('Expelling paper','practical',459135,1.964,2.411,239.79,-32.91,.39,.89,198,9116,.011,.089,dict(roof=-12.8))
    cue('Again','practical',203246,19.983,22.034,241.8,-23.01,.326,1.,175,6450,.027,.084,take,shape=rounded,env=[(242,-4.51),(249,-2.94),(257,-1.43),(268,-1.91),(277,1.78),(282,2.66),(288,5.69),(291,4.49)])
    cue('Taking up paper','practical',459135,2.43,2.854,284.37,-31.21,.482,.76,135,8974,.075,.067,dict(roof=-13.73))
    cue('The same laugh opens up','people',238638,13.234,14.724,284.623,-24.69,-.17,.91,99,14608,.062,.087,dict(roof=-10.33,street=-16.32))
    cue('Air moving down the street','release',332207,2.47,6.932,234.41,-25.83,-.041,1.23,49,4629,.293,.295,dict(square=-7.3),
         env=[(235,-26),(241,-12),(245,-2.5),(251,0),(265,-3.1),(277,0),(311,-2),(335,-6)])
    cue('Another window','practical',459135,4.053,4.726,272.438,-32.224,-.52,.83,248,9306,.032,.152,dict(roof=-8.8,street=-12.))
    cue('Spinning flakes','practical',459135,4.705,5.792,289.219,-36.54,-.023,1.14,211,8661,.169,.227,dict(roof=-13.97))
    cue('Across and nearer','people',616086,.925,1.579,303.979,-29.73,-.417,.704,197,5493,.089,.112,dict(roof=-5.72,street=-9.21))
    cue('Light paper','practical',416453,1.365,2.766,243.72,-37.11,-.04,1.,139,8947,.145,.179,dict(roof=-8.3))


def score(k):
    path=['music-12s-ccc','music-12s-ccd'][k-1]
    early,end=[(6.21,7.643),(7.466,7.705)][k-1]
    cue('Before','music',path,0,early,48,-23.82,0.,1.05,42,19700,.015,.114,
        env=[(48,6.2),(80,5.71),(94,1.44),(107,-.37),(128,1.6),(146,1.29),(181,1.13),(192,-.34),(208,-1.46),(219,-2.16),(239,0.)])
    cue('Lifting','music',path,end,11.756,240.,-20.43,0.,1.119,38,20200,.023,.62,
        env=[(240,-1.),(246,-.36),(258,0),(270,-1.23),(282,-3.94),(290,-4.26),(306,-4.79),(320,-5.03),(335,-12.76)])
def finish(name):
    target=audio/'mix'/name
    assert not target.exists() and name.isalnum()
    effects=buses['people']+buses['practical']+buses['air']+buses['release']+wet()
    music=buses['music']
    group=effects+music
    protect=np.amax(abs(group),axis=1)
    mx=ndimage.maximum_filter1d(protect,n(.016))
    control=ndimage.gaussian_filter1d(np.minimum(1.,amp(-2.1)/np.maximum(.000001,mx)),n(.0025),truncate=3.)[:,None]
    def save(k,x):
        x=taper(x*control,.009,.179)
        true=float(np.amax(abs(signal.resample_poly(x,4,1,axis=0))))
        print('%-6s integrated RMS %4.2f   max %4.2f   4x %4.2f'%(k,level(x),db(abs(x).max()),db(true)),flush=True)
        assert true<1.
        p=target/(k+'.wav')
        sf.write(p,x,fs,subtype='PCM_24')
        return dict(path=p.name,sha256=sha(p),rate=fs,frames=len(x),peak4=float(db(true)),rms=float(level(x)),corr=float(np.corrcoef(x.T)[0,1]))
    target.mkdir()
    shutil.copy2(__file__,target/'recipe.py')
    used=sorted(set(row['source'] for row in sheet),key=str)
    data=dict(first=first,stop=stop,seconds=(stop-first)/24,code=sha(__file__),
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),max_atten=float(db(control.min())),
        inputs=[dict(id=k,path=str(source(k)),sha256=sha(source(k))) for k in used],
        outputs=[save(k,x)for k,x in [('mix',group),('fx',effects),('score',music)]],cues=sheet)
    (target/'manifest.json').write_text(json.dumps(data,indent=1)+'\n')
    print('attenuation',data['max_atten'])
if __name__=='__main__':
    crowd();inside();company();score(int(sys.argv[2]) if len(sys.argv)>2 else 2)
    finish(sys.argv[1])
