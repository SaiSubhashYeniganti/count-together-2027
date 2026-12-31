"""New York 165. Single taking lens, j72–119, nominal metres.

The station, movement and focal pull are from the Eight/Seven take in leadin08.
The carrier, hollow guide, driver clusters, crystals and socket survey are
from the benchlight08 build. The avenue is modelled for this viewpoint.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1]/'arrival'),
                str(Path('src').resolve())]
sys.dont_write_bytecode = True
from guard99 import verified, sha, GPU
import os
import json
import hashlib
import time
import tempfile
from math import pi, sin, cos, sqrt, exp
from random import Random
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector as V, Euler
import numpy as np
import studio as st
import pellicle as pl
import glass99
import drum02 as drum
from canyon02 import Fabrication, Frontage, glazing, paint, lamp, paper


JOBS = {'gem165test':[82,109], 'gem165a':list(range(72,96)),
        'gem165b':list(range(96,120))}
FRAME = Path('motion/lens.json')
SHUTTER = .524
SAMPLES = 768
OFFSET = 6.*drum.SPEED
EV = -.328
APERTURE = 1.78


def check():
    if (not os.getenv('MODAL_TASK_ID') or os.getenv('NY27_PROVIDER')!='Modal'
            or verified()!=GPU or tuple(bpy.app.version)!=(5,3,1)):
        raise RuntimeError('Verified Modal GPU and pinned Blender required')
    st.before_exposure()
    prefs = bpy.context.preferences.addons['cycles'].preferences
    selected = [(d.type,d.name) for d in prefs.devices if d.use]
    c = st.S.cycles
    if (len(selected)!=1 or selected[0][0]!='CUDA' or 'L40S' not in selected[0][1]
            or not c.use_denoising or c.denoiser!='OPENIMAGEDENOISE'
            or not c.denoising_use_gpu):
        raise RuntimeError('Single CUDA L40S and GPU OIDN required')
    return selected[0]


def setup():
    scene = st.init(640,SAMPLES,True,False,SHUTTER,False)
    pref = bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='CUDA'
    pref.refresh_devices()
    for d in pref.devices:
        d.use = d.type=='CUDA' and 'L40S' in d.name
    c = scene.cycles
    c.max_bounces = 14
    c.transmission_bounces = 11
    c.glossy_bounces = 8
    c.diffuse_bounces = 2
    c.transparent_max_bounces = 16
    c.blur_glossy = .063
    c.sample_clamp_indirect = 38.
    c.use_light_tree = True
    c.seed = 2401
    c.use_animated_seed = False
    c.filter_width = 2.14
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = True
    check()
    r = scene.render
    r.fps_base = 1.
    r.use_persistent_data = True
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '16'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.exr_codec = 'ZIP'
    st.sky('1B385F',.79)
    return scene


def station(scene):
    # Exact integer samples of the measured operator movement from the
    # previous lens. The carriage now has a world datum at midnight.
    move = json.loads(FRAME.read_text())['THE_CLOSEUP']
    for j in range(70,122):
        f = j-24
        t = f-48
        k = st.e(f,49.,90.)
        z = .54-.511*st.e(f,64.,94.)
        eye = (8.1-.264*k,-96.61,-24.34+.271*k+OFFSET)
        aim = (-.141*(1.-st.e(t,-3.,27.)),.061,z+.031*sin(.12*t)+OFFSET)
        cam = st.lens(eye,aim,222.84+13.237*st.e(f,43.,93.),None,2.061,
                      roll=.0036+.0196*(1.-st.e(t,-.526,27.)))
        shift = [.034*(a-b) for a,b in zip(move[t+122],move[122])]
        q = cam.rotation_quaternion.copy()
        cam.location += q@V(shift[:3])
        cam.rotation_quaternion = q@Euler(shift[3:],'XYZ').to_quaternion()
        for prop in ('location','rotation_quaternion'):
            cam.keyframe_insert(data_path=prop,frame=j)
        cam.data.keyframe_insert(data_path='lens',frame=j)
        cam.data.keyframe_insert(data_path='dof.focus_distance',frame=j)
    scene.frame_set(95)
    bpy.context.view_layer.update()
    return cam


def strokes(x,y,digit):
    # Stroke widths in carrier radii. Each disc receives the integral of
    # the stroke across its own projected cut via drum.coverage.
    if digit==8:
        upper = np.abs(np.hypot(.953*x,y-.229)-.225)-.105
        lower = np.abs(np.hypot(.919*x,y+.235)-.239)-.107
        return np.minimum(upper,lower)
    cap = np.maximum(np.abs(x+.014)-.363,np.abs(y-.442)-.105)
    h = np.clip((.419-y)/.975,0.,1.)
    spine = .218-.427*h-.031*np.sin(np.pi*h)
    leg = np.maximum(np.abs(x-spine)-(.118-.012*h),np.maximum(y-.442,-.552-y))
    return np.minimum(cap,leg)


class Show(drum.Drive):
    def __init__(self,eye):
        old = drum.glyph
        try:
            drum.glyph = strokes
            super().__init__(eye)
        finally:
            drum.glyph = old
        x,y,facing = self.field
        # Select peaks once in the installed array. The visible ones have
        # dark neighbours on all sides even at grazing angles.
        rng = np.random.default_rng(421752)
        order = rng.permutation(len(x))
        pts = np.column_stack((x,y))
        keep = []
        self.peak = np.zeros_like(x)
        for i in order:
            if facing[i]<.17 or len(keep)>=106:
                continue
            if keep and np.min(np.sum((pts[keep]-pts[i])**2,axis=1))<.091**2:
                continue
            self.peak[i] = rng.uniform(18.,57.)
            keep.append(i)
        self.record['held_highlights'] = len(keep)

    def step(self,j):
        number = 8 if j<96 else 7
        x,y,depth = self.field
        t = (j-72.)/24.
        drift = st.e(j,84.,114.)
        r = np.hypot(x,y)
        edge = drum.ease((r-.465)/.468)
        phase = self.offset
        # One slow chromatic crossing. The outer return goes warm first.
        # No per-frame shuffling of peaks and no luminous bands crossing
        # the counters. Only the number changes state at j96.
        silver = np.array([1.,.862,.699])
        blue = np.array([.143,.249,1.])
        lilac = np.array([.49,.187,.847])
        blush = np.array([1.,.309,.198])
        warm = np.array([1.,.644,.387])
        v = .5+.5*np.cos(4.42*x-3.1*y+.48*t+.63*depth)
        cool = blue+(lilac-blue)*v[:,None]
        gold = drum.ease((.65*x-.79*y-.36+.16*v)/.69)
        tint = cool+(blush-cool)*gold[:,None]
        ivory = warm+(silver-warm)*(.39+.55*v)[:,None]
        mix = edge*(.075+drift*.745)
        tint += (ivory-tint)*mix[:,None]
        # A few cool facets remain in the champagne on the last beat.
        sparkle = np.clip(.19+.22*self.scatter+.06*np.cos(phase),0.,.67)
        tint += (silver-tint)*(sparkle*(.45+.55*edge))[:,None]
        shadow = drum.ease((r-.375)/.374)
        energy = (.54+shadow*(1.17+1.41*edge))*(.92+.17*v)
        energy *= np.exp(.468*np.clip(self.scatter,-1.81,2.16))
        energy *= np.where(self.gap,.23,1.)
        energy *= 1.+.071*np.sin(.865*t+phase)
        energy *= (1.+.33*drift*edge)
        colors = tint*energy[:,None]
        # A warm return on the forward rim, including the metal at the
        # shoulder. The central wells retain their blue-violet shadow.
        colors += silver*(.064+.49*edge**2)[:,None]
        gleam = self.peak*(.855+.143*np.cos(phase+1.06*t))
        gleam *= drum.ease((r-.451)/.189)
        colors += silver*gleam[:,None]
        mask = self.etch[number][:,None]**1.36
        core = np.clip(64.+4.36*self.scatter,54.,74.)*self.size
        colors = colors*(1.-mask)+mask*core[:,None]*np.array([1.,.912,.795])
        power = np.clip(colors,0.,drum.SOURCE_LIMIT).astype('f')
        levels = np.ones((len(power),4),dtype='f')
        levels[:,:3] = power/drum.SOURCE_LIMIT
        for cell,value in zip(self.cells,levels.tolist()):
            cell.color = value
        return hashlib.sha256(power.tobytes()).hexdigest()


def marquee():
    # Curved modular LED run. A reveal and the support lip follow the
    # same radius. Grazing units darken towards the cabinet returns.
    q = Fabrication('Curved west sign',(-19.97,10.17,0.))
    rail = paint('505460',.27,.64)
    steel = paint('17202C',.26,.48)
    led = lamp('FFB9AB',.47)
    r = 12.64
    top,low = 7.09,.86
    rng = Random(7125)
    for i in range(40):
        da = .031
        a = -.953+da*i
        def strip(mat,rad,z,d,h,space=0.):
            q.box(mat,rad*cos(a),rad*sin(a),z,rad*da-space,d,h,a+.5*pi)
        strip(steel,r-.136,3.41,.252,7.94)
        strip(steel,r-.082,top+.086,.316,.17)
        strip(rail,r+.044,top+.171,.089,.056)
        strip(led,r+.037,top+.134,.021,.022)
        strip(rail,r+.003,low-.055,.185,.117)
        strip(steel,r+.019,low-.216,.196,.208)
        strip(steel,r+.033,low+.752,.164,.082)
        # Smoothly varying local current in rows of curved cabinets.
        factor = rng.uniform(.941,1.057)*(.34+.66*st.e(-a,-.13,.41))
        for k in range(22):
            z = low+(k+.5)*(top-low)/22.
            fall = .934+.14*cos(a*5.72+z*.26)
            fall += .436*exp(-((z-5.37+.34*cos(a*3.))/.66)**2)
            hue = 'FB1938' if k<12 else 'FF181D'
            mat = lamp(hue,round(1.39*factor*fall,2))
            strip(mat,r,z,.027,(top-low)/22.+.0004,.008 if i%4 else .025)
    q.finish()


def offices():
    # The principal seven bays have a continuous floor, independently
    # crowned insulated glass units and a stepped suspended ceiling.
    q = Fabrication('Broadway curtain wall',(-6.441,15.75,6.383),.0876)
    rng = Random(4127)
    w,h = 1.554,3.471
    iron = paint('122135',.334,.68)
    alu = paint('5E7083',.24,.79)
    bronze = paint('655043',.366,.576)
    gasket = paint('071326',.474,.372)
    wall = paper('525F7B',.155)
    cool = paper('436A91',.175)
    dark = paper('233954',.104)
    glass = [glazing(*spec) for spec in (
        ('AAC0DD',.148,.046),('A8C4EA',.116,.042),
        ('A1C0DD',.183,.057),('94B7DD',.158,.037))]
    for floor in range(-2,3):
        z = floor*h
        high = z+h*.5
        low = z-h*.5
        q.box(iron,w*3.5,2.47,low,7*w,5.036,.361)
        q.box(iron,w*3.5,-.021,low,7*w+.038,.228,.42)
        q.box(alu,w*3.5,-.142,low+.161,w*7,.062,.032)
        q.box(bronze,w*3.5,-.127,low-.152,w*7,.066,.023)
        q.box(dark,w*3.5,2.81,high-.236,w*7,4.95,.113)
        for i in range(7):
            x = (i+.5)*w
            lit = (floor==1 and i<3 or floor==0 and i>4 or floor==-1 and i<3)
            depth = rng.uniform(2.28,4.51)
            q.box(wall if lit else rng.choice([dark,dark,cool]),x,depth,z,
                  w+.012,.118,h-.21)
            q.box(gasket,x-w*.5,.033,z,.124,.289,h)
            q.box(alu,x-w*.5,-.089,z,.051,.092,h)
            q.box(iron,x-w*.5+.014,-.147,z,.039,.029,h)
            q.pane(rng.choice(glass),x,z,w-.085,h-.364,rng,True)
            if not lit:
                if i in (1,4) or (i+floor)%4==1:
                    q.box(iron,x,.74,z+.617,w-.036,.085,.124)
                    q.box(alu,x-.48,.964,z,.047,.221,2.909)
                continue
            lamp_y = .68 if floor==-1 else 1.52 if floor==0 else .82
            light = lamp(rng.choice(['FFE2AD','FFDBAA','BDDFFD']),rng.choice((1.85,2.91,3.16)))
            for k in range(3):
                xc = x-.476+.472*k
                q.box(alu,xc,lamp_y,high-.305,.45,.207,.058)
                if (k+i+floor*3)%8!=2 and (i,k,floor) not in ((1,1,-1),(6,2,0),(0,2,1),(2,1,1)):
                    q.box(light,xc,lamp_y,high-.358,rng.uniform(.28,.435),.152,.052)
            # Inside the offices are blinds, half-height screens,
            # worktops, storage and a diagonally braced service stair.
            q.box(iron,x,.756,z-.568,w,.129,.075)
            q.box(alu,x+.403,1.31,z,.064,.18,2.841)
            q.box(bronze,x-.198,1.65,z-.708,.934,.52,.104)
            if (floor+i)%4!=0:
                q.box(iron,x-.139+.153*sin(3.73*i+floor),1.49,z-.326,.352+.07*cos(i),.113,.51+.084*sin(floor-i),.33*cos(floor+i))
            if floor==0:
                q.pipe(iron,(x-.776,1.082,z-.965),(x+.776,1.082,z-.334),.074)
            if i==1 or (i==0 and floor<0):
                for k in range(13):
                    q.box(alu,x,.351,z+1.144-.077*k,w-.044,.175,.021)
            if i in (1,6):
                xx = -6.441+x*cos(.0876)
                yy = 15.75+x*sin(.0876)
                st.area('Desk return',(xx,yy+.83,z+7.55),(xx,yy+3.11,z+6.271),
                        19.,'C2DDFF' if floor==0 else 'FFE1C2',(2.034,.31))
    q.box(iron,7*w,-.014,0.,.19,.27,5*h)
    q.box(iron,7*w+.156,1.77,0.,.371,3.622,5*h)
    q.finish()


def reflected_square():
    # Above the viewing cone, real opposing signs and their interrupted
    # edges in the glass. Lens rays reach these surfaces via a reflection.
    q = Fabrication('Across Broadway', (0.,-12.,0.))
    signs = []
    for x,z,w,h,hue,gain in (
        (-4.44,11.1,1.78,9.6,'FB2856',1.11),
        (-2.52,14.2,2.03,13.6,'52A5E1',1.02),
        (-.21,15.9,2.58,16.4,'3672C2',.61),
        (2.71,13.9,.74,13.1,'9BDDFF',1.86),
        (4.84,14.8,2.61,14.2,'4D99D6',1.48),
        (7.31,10.1,1.68,7.3,'2985E0',1.18),
        (9.48,14.8,.618,13.1,'FF4A42',1.76)):
        mat,em = st.emission('Reflected sign',hue,gain)
        mat.cycles.emission_sampling = 'NONE'
        q.box(mat,x,0.,z,w,.051,h)
        signs.append((em,gain))
    rng = Random(14177)
    for i in range(44):
        x = rng.uniform(-6.2,10.8)
        z = rng.uniform(8.65,20.9)
        hue = rng.choice(['FFCF89','6CE3FC','B6DEFD','E87E76'])
        q.box(lamp(hue,rng.choice((.516,1.12,2.97))),x,.665,z,
              rng.uniform(.096,.81),.046,rng.uniform(.031,.097))
    q.box(paint('121E2C',.74),.561,.44,16.13,8.178,.22,.677)
    q.box(paint('1B2C3E',.52),-.412,.638,11.66,.137,.063,7.133)
    q.finish()
    return signs


def service():
    q = Fabrication('Landing and guard')
    steel = paint('4F6477',.316,.67)
    iron = paint('162433',.47,.439)
    q.box(iron,0.,-.17,-1.996,5.2,2.51,.274)
    for k in range(5):
        x = -2.356+k*1.174
        q.pipe(steel,(x,-1.43,-1.978),(x,-1.43,-1.104),.024)
    for z in (-1.104,-1.562):
        q.pipe(steel,(-2.36,-1.43,z),(2.35,-1.43,z),.024)
    # Fixed trim stops short of the range traversed by the guide seats.
    for k in range(12):
        a = k*pi/6.
        x,y = .425*cos(a),.425*sin(a)
        if k==6:
            continue
        for z0,z1 in ((-2.11,.87),(5.46,11.26)):
            q.pipe(steel if k%3 else iron,(x,y,z0),(x,y,z1),.009 if k%3 else .015)
    for z in (-.788,.536,5.46,7.086):
        for i in range(80):
            a,b = i*pi/40.,(i+1)*pi/40.
            q.pipe(steel,(.426*cos(a),.426*sin(a),z),(.426*cos(b),.426*sin(b),z),.013,7)
    q.finish()


class Avenue:
    def source(self,name,pos,aim,watts,tint,span,channel,weight):
        return st.area(name,pos,aim,watts,tint,span)

    def __init__(self):
        marquee()
        offices()
        service()
        self.signs = reflected_square()
        # Separate sight lines either side of the closer curtain wall.
        Frontage('Masonry court',(-14.76,28.42,9.27),.117,6,3.47,1.42,
                 357,range(-3,4),self)
        Frontage('Uptown corner',(3.97,51.17,15.74),-.293,7,3.84,1.336,
                 418,range(-3,4),self)
        Frontage('Trading floor',(-15.29,90.42,25.67),.036,18,3.36,1.61,
                 331,range(-3,4),self)
        q = Fabrication('Narrow corner', (4.75,17.51,7.1),.68)
        iron = paint('202B37',.286,.62)
        q.box(iron,.284,0.,0.,.558,.22,18.)
        for i in range(5):
            q.box(lamp('B62532',.48 if i%2 else .126),.344,-.127,i*1.11-2.61,.427,.032,1.078)
            q.box(iron,.224,-.147,i*1.11-2.083,.562,.064,.062)
        q.finish()
        q = Fabrication('Eastern return',(6.67,20.1,6.19),-.82)
        q.box(iron,1.208,.041,-2.53,2.572,.294,7.099)
        q.box(lamp('13C9AD',.647),1.21,-.119,-2.51,2.426,.044,6.878)
        q.finish()
        for pos,aim,power,hue,size in (
            ((-4.97,-1.76,5.128),(0.,0.,3.5),242.,'FF936F',(1.55,4.3)),
            ((1.93,1.77,7.93),(0.,0.,3.65),233.,'70AEFF',1.374),
            ((3.61,-.836,.22),(0.,0.,1.33),144.,'FFDFB4',(1.04,2.33)),
            ((1.381,-5.497,4.132),(0.,0.,3.413),44.,'C2D6FF',(2.21,3.43)),
            ((-1.82,-1.613,-1.05),(0.,0.,2.018),37.,'7BAEFF',1.761),
            ((-5.63,8.41,5.44),(-2.1,15.76,6.413),216.,'A0BFFF',(3.61,7.4)),
            ((6.34,11.04,10.76),(5.4,17.53,7.23),112.,'FEBD93',(2.34,4.34)),
            ((-10.31,19.3,9.37),(-9.56,27.6,9.42),332.,'FFD1A4',(4.4,7.6))):
            st.area('Square spill',pos,aim,power,hue,size)

    def step(self,j):
        for i,(node,power) in enumerate(self.signs):
            node.inputs[1].default_value = power*(.953+.109*sin((j-72)*.062-.781*i))


def expose(scene,path,j):
    scene.render.filepath = str(path.resolve())
    check()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Incomplete exposure')
    raw = pl.negative(path)
    path.unlink()
    if raw.shape!=(360,640,3) or not np.isfinite(raw).all():
        raise RuntimeError('Invalid negative')
    # A single, fixed optical filtration in linear light. Preserve the
    # separation of bright points before the display shoulder.
    raw = raw*.985+np.asarray([.008,.0105,.019],dtype='f')
    return glass99.film(raw,j,ev=EV,aperture=APERTURE,grain=.607)


def main():
    tag, = sys.argv[sys.argv.index('--')+1:]
    frames = JOBS[tag]
    request = Path(os.environ['NY27_REQUEST_FILE'])
    if json.loads(request.read_text())['request']!=tag:
        raise RuntimeError('Wrong request')
    out = Path('records')/tag
    out.mkdir(parents=True,exist_ok=False)
    began = time.monotonic()
    scene = setup()
    cam = station(scene)
    rig = Show(cam.location.copy())
    world = Avenue()
    log = dict(edition=165,request=tag,request_sha=sha(request),job=os.environ['NY27_JOB_ID'],
               gpu=GPU,device=check(),denoiser='GPU OIDN',samples=SAMPLES,
               fps=24,dimensions=[640,360],clock='165 k = j + 72, original f = j - 24',
               requested=frames,gate_mm=36.,shutter=SHUTTER,stop=2.061,
               aperture=APERTURE,ev=EV,assembly=rig.record,movement=sha(FRAME),frames=[])
    print('READY gem165',tag,check(),len(rig.cells),flush=True)
    with tempfile.TemporaryDirectory() as root:
        for j in frames:
            start = time.monotonic()
            scene.frame_set(j)
            drive = rig.step(j)
            world.step(j)
            bpy.context.view_layer.update()
            centre = drum.centre(j)
            if (rig.root.matrix_world.translation-centre).length>.00005:
                raise RuntimeError('Lost guided travel')
            u,v,d = world_to_camera_view(scene,cam,centre)
            rad = (640.*cam.data.lens/36.)*drum.RADIUS/sqrt(d*d-drum.RADIUS**2)
            report = dict(j=j,k=j+72,number=8 if j<96 else 7,eye=list(cam.location),
                          rotation=list(cam.rotation_quaternion),lens_mm=cam.data.lens,
                          focus_m=cam.data.dof.focus_distance,centre_m=list(centre),
                          centre_px=[640*u,360*(1.-v)],radius_px=rad,drive=drive)
            rgb = expose(scene,Path(root)/'negative.exr',j)
            png = out/f'{j:04d}.png'
            pl.save(png,rgb)
            if not np.array_equal(np.rint(255.*pl.negative(png)).astype('uint8'),rgb):
                raise RuntimeError('RGB print differs on disk')
            report.update(png=sha(png),seconds=round(time.monotonic()-start,3))
            log['frames'].append(report)
            print('EXPOSED gem165',j,report['centre_px'],rad,report['seconds'],flush=True)
    check()
    log['elapsed'] = round(time.monotonic()-began,3)
    (out/'take.json').write_text(json.dumps(log,allow_nan=False,indent=1))
    print('COMPLETE gem165',tag,len(frames),log['elapsed'],flush=True)


if __name__=='__main__':
    main()
