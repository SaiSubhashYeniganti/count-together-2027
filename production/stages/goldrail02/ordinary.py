"""Domestic interruptions along the upper edge of the court.
World-space façades, open rails and a small pot below the lights."""
from junction import *
import rubyglass,builders,near

def lane(x,y,z,phi,tag):
    pos=proj(x,y,z)
    angle=atan2(-pos.x,pos.y)+phi # from +Y to the direction away from camera
    return group(tag,pos,(0,0,angle))

def stair():
    g=lane(52,106,13.611,.211,'Above the little canal')
    q=Carpenter(g,'Eight old steps')
    brick=lime('754638')
    ledge=lime('AB977C')
    tin=local('33251B',.322,.43)
    edge=lit('BF7641',.123)
    # Part of the upper floor. Stagger the coping to break the outer arc.
    m=past('east',1.242)
    u=2.616/161.
    def lamina(x1,x2,y1,y2):
        left=(x1-317)*u;right=(x2-317)*u;h=(y2-y1)*u
        q.box(brick,(left+right)*.5,.164,-(y1+y2)*u*.5,right-left,.318,h)
        q.plate(m,(left+right)*.5,-.003,-(y1+y2)*u*.5,right-left,h,(x1,y1,x2,y2),(640,360))
    a=2
    for x1,x2,y in [(301,333,18),(285,348,33),(269,364,48),(253,379,62),(237,395,83)]:
        lamina(x1+1,x2-1,a,y)
        q.box(ledge,((x1+x2)/2-317)*u,-.019,-a*u,x2*u-x1*u,.154,.057)
        q.box(tin,((x1+x2)/2-317)*u,-.038,-a*u-.032,x2*u-x1*u,.123,.018)
        a=y
    lamina(238,395,83,294)
    for x1,x2,y1,y2 in [(300,336,33,73),(255,307,90,139),(328,379,90,139),(255,307,156,220),(330,378,156,220)]:
        wid=(x2-x1)*u;cx=((x1+x2)*.5-317)*u
        for x in [x1,x2]:q.box(ledge,(x-317)*u,-.028,-.5*(y1+y2)*u,.035,.068,(y2-y1)*u)
        for y in [y1,y2]:q.box(ledge,cx,-.057,-y*u,.032+wid,.107,.034)
        q.box(tin,cx,-.034,-(y1+(y2-y1)*.394)*u,wid,.048,.021)
        q.box(tin,cx,-.04,-(y1+y2)*u*.5,.018,.056,(y2-y1)*u)
        q.box(edge,cx,-.074,-y2*u+.027,wid*.876,.036,.023)
    q.box(tin,0,-.173,-.241,.097,.439,.09)
    q.box(ledge,0,-.333,-.249,.102,.033,.114)
    q.done()
    near.strand(g,(-1.24,-.178,-1.147),(.801,-.129,-1.127),9,.265,(.0,-.029,.0),1.06,529)
    a=area('Evening on brick',(.85,-1.52,-2.20),(.048,-.01,-1.31),27.16,'FFCA89',.948,g)
    a.visible_glossy=False

def opening():
    g=lane(523,26,13.65,-.129,'Window just up the road')
    q=Carpenter(g,'The last rail')
    p=lime('C79F79');dark=local('201C20',.277,.426)
    light=local('9E6043',.416,.18)
    paint=local('346059',.503,.132)
    q.box(p,0,.153,-2.12,3.46,.21,4.21)
    m=past('west',1.46)
    q.plate(m,-.071,.024,-2.071,3.316,3.981,(16,15,211,227),(640,360))
    for y,t,w,h in [(.0,0.,.633,.073),(.03,-.092,.358,.165),(.042,-.248,.241,.172)]:
        q.box(p,.0,y,t,3.586,w,h)
    for c in [-1.166,-.166,.858]:
        q.box(p,c,-.033,-1.458,.782,.124,.062)
        for x in [c-.39,c+.39]:
            q.box(dark,x,-.016,-1.004,.033,.066,1.091)
            q.box(paint,x-.032,-.059,-1.132,.048,.076,.8)
    # Thin iron and the ends of long poles on the upper ledge.
    for zm in [.257,.674,.74]:q.box(dark,.018,-.193,zm,3.323,.047,.031)
    for i in range(19):
        x=-1.631+.183*i
        q.box(dark,x,-.193,.39,.018,.022,.721)
        if i%4==2:q.box(light,x,-.193,.698,.034,.033,.098)
    q.done()
    for pos,r,seed,plant in [(-1.248,.176,241,.846),(-.82,.124,174,.791),(.23,.207,141,1.195),(.682,.148,74,1.39),(1.084,.138,462,1.1)]:
        garden.pot(g,(pos,.054,.052),r,seed,1,plant,.416,.777)
    near.strand(g,(-1.613,-.22,.724),(.921,-.21,.593),11,.273,(.0,-.063,.0),1.01,217,True)
    a=area('Above the bar',(-.36,-1.78,-1.416),(.52,-.05,.16),24.32,'FF8C35',1.182,g)
    a.visible_glossy=False

def middle():
    stair();opening()

def shift(do=middle,dubai=.347,ny=.892):
    old=builders.glass
    def night(name,factor=1.,hotel=False):
        if name=='The taper':factor*=dubai
        if name=='The crown':factor*=ny
        mat=old(name,factor,hotel)
        if name in ('The taper','The crown'):
            g=mat.node_tree
            inp=next(a for a in g.nodes if a.type=='EMISSION').inputs[0]
            total=g.nodes.new('ShaderNodeVectorMath');total.operation='ADD'
            g.links.new(inp.links[0].from_socket,total.inputs[0])
            g.links.new(total.outputs[0],inp)
            def glint(f,sh):
                v=(1.-e(f,238.,240.))*.045+e(f,238.,240.)*(1.036+.9*exp(-max(f-240,0)*.157))
                if name=='The crown':v*=.632
                total.inputs[1].default_value=(.027*v,.041*v,.071*v)
            pellicle.frameset.append(glint)
        return mat
    builders.glass=night
    world=builders.world
    def town():
        world()
        do()
    builders.world=town
def look():
    shift()
    rubyglass.live()
