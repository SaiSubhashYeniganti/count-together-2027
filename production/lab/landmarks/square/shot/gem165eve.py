"""165 New York. Second lighting setup on the unchanged guided run and lens."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gem165camera as take
import hashlib
import bpy
import numpy as np
from random import Random
from math import sin,cos,pi,exp
from gem165camera import drum, st, pl, glass99, Fabrication, lamp, paint, glazing, paper


setup_original = take.setup
strokes_original = take.strokes


def setup():
    scene = setup_original()
    scene.cycles.filter_width = 1.71
    scene.cycles.sample_clamp_indirect = 94.
    return scene


def lettering(x,y,digit):
    if digit==8:
        a = np.abs(np.hypot(.953*x,y-.231)-.232)-.098
        b = np.abs(np.hypot(.922*x,y+.237)-.247)-.1
        return np.minimum(a,b)
    return strokes_original(x,y,digit)


class Constellation(take.Show):
    def step(self,j):
        x,y,z = self.field
        r = np.hypot(x,y)
        t = (j-72.)/24.
        roll = st.e(j,86.,112.)
        spread = drum.ease((r-.381)/.482)
        outer = drum.ease((r-.579)/.372)
        # Compensate the outer tiers for the view across the lip of
        # each crystal. Leave a broad, quiet pocket inside the bowls.
        silver = np.array([1.,.856,.757])
        azure = np.array([.043,.149,1.])
        violet = np.array([.454,.068,.949])
        red = np.array([1.,.053,.095])
        gold = np.array([1.,.578,.326])
        west = .5+.5*np.cos(4.37*x-3.14*y+.439*t+.4*z)
        angle = .5+.5*np.cos(5.13*x+3.78*y+2.12-.321*t)
        cool = azure+(violet-azure)*(.209+.778*west[:,None])
        rose = drum.ease((.68*x-1.05*y-.286+.182*angle)/.573)
        first = cool+(red-cool)*rose[:,None]
        # A gradual return from the southern shoulder to the whole
        # circumference. No repeating electric wave or global pulse.
        warm = gold+(silver-gold)*(.166+.676*angle[:,None])
        reach = drum.ease((r+.097*west-.417)/.461)
        end = first+(warm-first)*reach[:,None]
        tint = first+(end-first)*roll
        white = np.clip(.107+.117*self.scatter+.036*np.cos(self.offset),0.,.418)
        tint += (silver-tint)*(white*(.47+.53*spread))[:,None]
        grain = np.exp(.563*np.clip(self.scatter,-1.98,2.03))
        grain *= np.where(self.gap,.16,1.)
        energy = (.735+spread*1.89+outer*1.98)*(.871+.216*west)
        energy += roll*(2.62*spread+9.54*outer+6.93*outer**3)
        field = tint*(grain*energy)[:,None]
        field += silver*(.056+.165*outer+roll*outer**3*2.14)[:,None]
        # Preserve the same blue-noise selection for the entire descent.
        # The additional light remains confined to the actual chip stacks.
        stars = self.peak*(2.77+.454*outer)*drum.ease((r-.367)/.235)
        field += np.array([1.,.903,.798])*stars[:,None]
        number = 8 if j<96 else 7
        mask = self.etch[number][:,None]**1.45
        core = np.clip(106.+7.84*self.scatter,87.,123.)*self.size
        colour = field*(1.-mask)+mask*core[:,None]*np.array([1.,.907,.774])
        power = np.clip(colour,0.,drum.SOURCE_LIMIT).astype('f')
        values = np.ones((len(power),4),dtype='f')
        values[:,:3] = power/drum.SOURCE_LIMIT
        for cell,value in zip(self.cells,values.tolist()):
            cell.color = value
        return hashlib.sha256(power.tobytes()).hexdigest()


def west():
    # Real reveals and vertical fins on curved cabinets. Above them,
    # the return of the darker tower has a second radius.
    q = Fabrication('Marquee and upper service gallery',(-19.97,10.17,0.))
    zinc = paint('655869',.307,.62)
    black = paint('151825',.37,.56)
    frame = paint('2D242B',.289,.412)
    glass = paper('24293A',.133)
    rng = Random(6521)
    r = 12.64
    top,low = 7.072,.384
    da = .031
    for i in range(40):
        a = -.953+da*i
        def strip(mat,rad,z,d,h,gap=0.):
            q.box(mat,rad*cos(a),rad*sin(a),z,rad*da-gap,d,h,a+.5*pi)
        strip(black,r-.15,3.235,.268,7.883)
        strip(black,r+.011,top+.123,.292,.245)
        strip(zinc,r+.145,top+.226,.081,.066)
        strip(lamp('FFCEDE',.231),r+.182,top+.197,.043,.034)
        strip(black,r+.046,low-.149,.225,.293)
        strip(zinc,r+.143,low-.037,.088,.061)
        strip(black,r+.074,low+.749,.188,.107)
        # Narrow module joints carry into the service gallery.
        if i%3==0:
            u = a-.5*da
            x,y = (r+.036)*cos(u),(r+.036)*sin(u)
            q.pipe(black,(x,y,low),(x,y,top),.0161)
        level = rng.uniform(.967,1.038)*(.157+.843*st.e(-a,-.022,.417))
        for k in range(33):
            z = low+(k+.5)*(top-low)/33.
            val = .874+.123*cos(a*6.2+z*.336)
            val += .519*exp(-((z-5.21+.46*cos(a*3.8))/.427)**2)
            red = min(1.,.84+.186*st.e(z,1.2,5.4))
            blue = .042-.041*st.e(z,2.1,5.7)
            rgb = '%02X0D%02X'%(round(255.*red**.45),round(255.*blue**.45))
            mat = lamp(rgb,round(.982*val*level,2))
            strip(mat,r,z,.027,(top-low)/33.+.0003,.007)
        strip(glass,r-.023,9.76,.18,4.98)
        for z in (7.79,8.26,8.713,9.66,10.14):
            strip(frame,r+.061,z,.136,.057)
        if i%2==0:
            strip(black,r+.109,9.61,.093,4.788,.342)
        if i%4!=2:
            strip(lamp(rng.choice(['FFBC69','FFE5B5','FFBB67']),rng.choice((.486,1.37,2.96))),
                  r+.086,8.83,.037,rng.uniform(.069,.136),rng.uniform(.034,.149))
        if i%4==0:
            strip(lamp('FFBFA2',.24),r+.097,8.147,.031,.026,.287)
    q.finish()


def offices(name,pos,yaw,bays,width,pitch,pools,seed):
    # A small number of occupied suites across the narrow sightlines.
    # Lit practicals sit inside the glazing, behind real partitions.
    q = Fabrication(name,pos,yaw)
    rng = Random(seed)
    dark = paper('243042',.161)
    metal = paint('3F4251',.337,.714)
    frame = paint('221D22',.422,.49)
    panel = paint('6E5D51',.51,.3)
    rail = paint('172738',.402,.411)
    for floor in range(-3,4):
        z = floor*pitch
        centre = bays*width*.5
        q.box(dark,centre,1.27,z,bays*width,.1,pitch)
        q.box(frame,centre,.51,z-.5*pitch,bays*width,1.24,.217)
        q.box(metal,centre,-.107,z-.5*pitch+.135,bays*width,.061,.044)
        for i in range(bays):
            x = (i+.5)*width
            q.box(rail,x-width*.5,.083,z,.068,.391,pitch)
            q.pane(glazing('E1D8D0',.086,.064),x,z,width-.046,pitch-.149,rng,False)
            if (i,floor) in pools:
                tint = rng.choice(('FFD183','FFCE96','FFE3B4','FFB266'))
                hue = rng.choice((.129,.278,.459,.733))
                q.box(lamp(tint,hue),x,1.09,z+.166,width-.038,.053,pitch-.533)
                if (i+floor)%4!=1:
                    q.box(panel,x-.035+.168*sin(2.3*i+floor),.84,z-.362,.23+.067*cos(3*i-floor),.24,.41+.113*cos(i+floor))
                for row in range(1+int((i-floor)%3!=0)):
                    q.box(lamp(tint,rng.choice((1.26,2.31,3.73,4.28))),
                          x+.061,.463+.311*row,z+pitch*.5-.257-row*.188,
                          width*rng.uniform(.372,.89),.089,.079)
                q.box(metal,x,.14,z+.26,width,.064,.039)
                if i%2==0:
                    q.box(frame,x-.149,.269,z,.043,.1,pitch-.138)
            elif rng.random()<.394:
                q.box(lamp('FBCB94',rng.uniform(.164,.438)),x-.063,.391,z-.422,
                      rng.uniform(.12,.4),.052,.047)
            if rng.random()<.509:
                q.box(rail,x,.161,z-.177,width,.084,.081)
    q.finish()


def fresnels():
    q = Fabrication('Reflected lights above the avenue',(0.,-9.71,0.))
    rng = Random(2509)
    # Break the hard vertical reflection boundaries without painting
    # anything on the glass. The two strips are staggered in depth.
    for i in range(61):
        x = rng.uniform(-6.77,10.47)
        h = rng.uniform(.042,.147)
        z = rng.uniform(8.2,20.3)
        tint = rng.choice(['FFAB54','FFE5AA','99CBFF','98D8FF','FFC095'])
        q.box(lamp(tint,rng.uniform(.79,3.148)),x,rng.uniform(-.81,.49),z,
              rng.uniform(.136,.796),.062,h)
    q.box(lamp('63B2F2',.632),-1.79,.59,17.58,5.32,.074,1.22)
    q.box(lamp('FA325C',.77),-4.291,.51,10.68,1.337,.064,9.921)
    q.box(lamp('62B9ED',.686),5.94,.61,10.42,1.47,.081,7.78)
    q.finish()


class Broadway(take.Avenue):
    def __init__(self):
        super().__init__()
        self.rim = []
        for obj in tuple(bpy.data.objects):
            if obj.type!='LIGHT' or not obj.name.startswith('Square spill'):
                continue
            x = obj.location.x
            if obj.location.y>6.:
                obj.visible_glossy = False
                obj.data.energy *= .65
            elif x < -4.:
                obj.data.energy = 82.
                obj.data.color = st.rgb('879DFF')
            elif x > 3.:
                obj.data.color = st.rgb('FFB3A0')
                obj.data.energy = 114.
            elif x > 1.8:
                obj.data.energy *= .69
        # Warm grazing light on the glass edges as the Ball reaches Seven.
        for pos,aim,hue,dim,full,size in (
            ((-3.33,.86,3.776),(0.,0.,3.034),'FFBD8E',19.,291.,(1.04,2.47)),
            ((3.27,.763,3.497),(0.,0.,3.125),'FFEADB',21.,277.,(1.37,3.13)),
            ((.71,.248,6.943),(0.,0.,3.156),'FFE7C9',16.,238.,(2.663,.82)),
            ((.324,-.441,-.968),(0.,0.,3.027),'FFA379',32.,187.,(2.41,.78))):
            obj = st.area('Shoulder reflection',pos,aim,dim,hue,size)
            self.rim.append((obj,dim,full))
        offices('West cut',(-10.924,23.16,9.19),.061,5,.758,2.236,
                {(4,2),(3,2),(4,0),(3,-2),(4,-2),(1,1),(2,2)},4676)
        offices('East cut',(3.945,37.62,12.5),-.16,6,.816,2.126,
                {(1,2),(2,2),(1,-1),(2,-1),(3,-1),(3,-2),(4,2),(5,2),
                 (4,1),(5,1),(0,0)},6583)
        fresnels()
        # Leaning return catches the other side of the square.
        q = Fabrication('East glints',(4.843,17.14,6.471),.73)
        for k in range(10):
            q.box(lamp('FC4151' if k%3 else '67B3D3',.272 if k%4 else .633),
                  .19,-.094,-2.08+.407*k,.347,.026,.349)
        q.finish()

    def step(self,j):
        super().step(j)
        for obj,low,high in self.rim:
            obj.data.energy = low+(high-low)*st.e(j,86.,111.)


def expose(scene,path,j):
    scene.render.filepath = str(path.resolve())
    take.check()
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise RuntimeError('Incomplete exposure')
    raw = pl.negative(path)
    path.unlink()
    if raw.shape!=(360,640,3) or not np.isfinite(raw).all():
        raise RuntimeError('Invalid negative')
    # A broad, fixed veil about the optical axis. The fine focus stays
    # on the front of the glass, with no second display-space filter.
    y,x = np.mgrid[:360,:640].astype('f')
    air = 1.+1.02*np.exp(-((x-337.)**2+(y-193.)**2)/(156.**2))
    raw = raw*.978+air[:,:,None]*np.array([.0099,.0127,.0228],dtype='f')
    return glass99.film(raw,j,ev=take.EV,aperture=take.APERTURE,grain=.641)


if __name__=='__main__':
    take.JOBS = dict(gem165a=list(range(72,96)),
                     gem165b=list(range(96,120)))
    take.setup = setup
    take.strokes = lettering
    take.Show = Constellation
    take.marquee = west
    take.Avenue = Broadway
    take.expose = expose
    take.SAMPLES = 1024
    take.APERTURE = 1.21
    take.EV = -.258
    take.main()
