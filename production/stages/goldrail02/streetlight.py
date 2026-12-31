"""A count hung up between two balconies, on a permeable web.
The shape is lit into the net only once each second. Millimetres in texture
variation, metres for stage distance. No matte, no keyframed graphic."""
from junction import *
import sys
sys.path.insert(0,str(ROOT/'post'))
import finish as post
fifth=False
def web():
    # wiring overhead. Fix both ends of a thin balsawood spar on the span.
    anchor=V((-.245,1.984,3.336))
    g=group('The wire at midnight',anchor)
    moving(g)
    rn=random.Random(174)
    u=.0392
    lead=local('3C2A21',.441,.42);ink0=local('271B20',.383,.27)
    zinc=local('807F73',.453,.48);bronze=local('B97B43',.481,.739)
    wire=local('202022',.441,.469)
    q=Carpenter(g,'Hand-assembled light grid')
    for s in (-1.,1.):
        start=anchor+V((s*.481,0.,.01))
        end=V((-3.714,2.426,4.37)) if s<0 else V((4.48,2.614,4.819))
        def at(t):return start.lerp(end,t)+V((0,0,-.332*t*(1.-t)))
        line('Shared cord',[at(t)for t in np.linspace(0,1,17)],.00562,wire)
        for j in range(1,8 if s<0 else 10):
            t=(j+rn.uniform(-.132,.122))/(8 if s<0 else 10)
            y=rn.uniform(.07,.135)
            base=at(t);p=base+V((.0023,-.031,-y))
            line('Flex',[base,p],.0037,wire)
            cylinder('Tungsten holder',p,.012,.025,ink0,n=7)
            sphere('A string light',p+V((0.,0.,-.029)),rn.uniform(.0141,.0229),lit(rn.choice(['FFDCA4','FFA148','FFCD83']),rn.uniform(10.,27.)),scale=(1,1,1.26),n=9)
    for z,d in [(0.,1.),(-1.045,.68)]:
        q.box(lead,0.,0.,z,.974,.014*d,.018*d)
        q.box(bronze,.013,-.002,z+.004,.876,.012*d,.0064*d)
        for side in (-1,1):
            q.box(zinc,side*.444,.001,z,.015,.023*d,.023*d)
    # Two small self-tensioning ties support the lower spar. The cord
    # passes behind a nearby balcony rail and a knot catches the end.
    for side in (-1.,1.):
        end=V((2.43*side-.186,3.693,2.438))
        start=anchor+V((.447*side,.579,-.876))
        positions=[start.lerp(end,t)+V((0.,0.,-.162*t*(1.-t))) for t in np.linspace(0.,1.,24)]
        line('Tension cord',positions,.00376,wire)
        q.box(ink0,.444*side,-.006,-1.047,.037,.029,.021)
    # Estimate illuminance optically. Each cell has a broken diffuse core
    # and a narrow, much brighter window nearest the lens.
    drives={};cases={}
    def new(mask,idx):
        c=['FFDFB0','FFCD82','FFF6DD','FFEFCA','FFD397'][idx]
        m,l=emission('One little bulb',c,0.)
        m.cycles.emission_sampling='NONE'
        drives[(mask,idx)]=(m,l)
        case,bulb=emission('Translucent surround',c,0.)
        case.cycles.emission_sampling='NONE'
        cases[(mask,idx)]=(case,bulb)
        return m
    def hand(x,y):
        # original masters. optically centre each lamp on the stroke
        return sum((1<<k)for k in range(1,6 if fifth else 5)if post.plates(k)[0][int(round(y)),int(round(x)),0]>.304)
    nc=9
    for i in range(-10,11):
        x=i*u
        dx=rn.uniform(-.004,.003)
        knots=[]
        for j in range(27):
            y=rn.uniform(-.003,.003)-.008*cos(i*1.41+j*.362)
            z=-.012-j*u-(i%2)*u*.5
            p=V((x+dx+.0026*cos(j*.51+i*.351),y,z))
            knots.append(p)
            value=hand(320.+x*93.,179.+(-z-.53)*93.)
            idx=rn.choice([0,1,2,2,3,3,3,4])
            m=drives.get((value,idx))
            if not m:m=new(value,idx)
            else:m=m[0]
            q.box(wire,*p,.009,.0034,.013)
            a=rn.uniform(.01462,.01612)
            s=p+V((0.,-.032,.0))
            v=p+V((0.,-.041,.0))
            q.face(cases[(value,idx)][0],[s+V((cos(t)*.02348,0.,sin(t)*.02348))for t in np.arange(nc)*tau/nc])
            q.face(m,[v+V((cos(t)*a,0.,sin(t)*a))for t in np.arange(nc)*tau/nc])
        for a,c in zip(knots,knots[1:]):
            q.rod(ink0,a,c,.00224)
    q.done()
    roll=area('On the old balustrades',anchor+V((.0,.19,.016)),(-.269,4.124,4.75),15.,'FFB963',(.706,1.173))
    roll.visible_glossy=False
    def bright(f,sh):
        count=10-int(f//24)
        for (v,i),(m,c) in drives.items():
            c.inputs[1].default_value=([4.337,6.876,8.972,10.981,16.34][i]) if 1 <= count <= (5 if fifth else 4) and v & (1<<count) else .0121
            cases[(v,i)][1].inputs[1].default_value=2.271 if c.inputs[1].default_value>1. else .03348
        roll.data.energy=[0.,10.768,19.472,19.73,17.76,18.13][count] if 1 <= count <= (5 if fifth else 4) else .01
    pellicle.frameset.append(bright)
    @tick
    def breeze(f):
        t=(f-144.)/24.
        # The net is suspended under a taut lower restraint. It twists
        # slightly in the current of air coming across from the street.
        g.rotation_euler.x=.599+.036*cos(4.194*t+.22)-.031*sin(3.392*t-.465)+.014*cos(7.5*t)
        g.rotation_euler.y=-.011+.0094*sin(t*2.731+.24)
        g.rotation_euler.z=-.029+.0248*sin(t*3.52-.912)+.0171*sin(t*4.822)
        g.location.z=anchor.z+.0037*sin(4.5*t)
    return g
def run(with_extra=None):
    import court,balcony,headturn
    start=headturn.company
    def build():
        start()
        web()
        if with_extra:with_extra()
    headturn.company=build
    def develop(a,f):
        if f<240:return post.printframe(a,f,ev=-.384,glow=.081,grain=.593)
        return post.printone(a,f,'0','G')
    court.printshot=develop
    balcony.test()
def count():run()
def cheer():
    import tinsel
    run(lambda:tinsel.release(1))
