"""The room is on a fictitious return of the Thames. Geometric argument,
visually measured precedents, rights and optical checks in Along the river.
Overall height from the pier 135m. 120m rim, not including the pods."""
from junction import *
import exposure,floodlights
from surface import stage,grid
import sys
sys.path.insert(0,str(ROOT/'post'))
import finish as post
def wheel(stage=False):
    g=group('South of the river',(-275.77,276.19,56.8),(0.,0.,pi/4))
    q=Carpenter(g,'Tapered spokes')
    steel=local('203044',.311,.544)
    cold=lit('AE9DEC',5.351)
    shell=lit('FFAE66',4.253)
    ring,dimmer=emission('Lower rim','FF964B',17.59)
    ring.cycles.emission_sampling='NONE'
    pod=local('657993',.316,.691)
    spot=lit('FFEEE2',31.91)
    rods=lit('826383',.419)
    dark=local('173048',.213,.594)
    n=128
    def at(a,r=60,y=0):return V((r*cos(a),y,r*sin(a)))
    # Turning the rim is not part of the lighting cue. No ride at midnight.
    beams=[]
    for i in range(n):
        a=i*tau/n;c=(i+1)*tau/n
        d=.5*(a+c)
        if i%4==0:
            m,l=emission('Lamps in the truss','FFDF9E',54.)
            m.cycles.emission_sampling='NONE'
            beams.append((l,a))
        for u in [-1.261,1.261]:
            q.rod(m,at(a,60,u),at(c,60,u),.356)
            q.rod(shell if u<0 else cold,at(a,60,u),at(d,56.1),.196)
            q.rod(shell if u<0 else ring,at(c,60,u),at(d,56.1),.208)
            q.rod(cold,at(a,60,u),at(a,60,-u),.091)
        q.rod(ring,at(d-tau/n,56.1),at(d,56.1),.325)
        if not i%4:
            for s in [-1,1]:
                q.rod(rods,at(d,56.1,0),at(d,.761,s*6.826),.093)
                q.rod(cold if i%12==4 else steel,at(a+.014*s,60.,-.532),at(a,61.77),.145)
            px=at(a,62.21)
            capsule=sphere('Unlit capsule',px,2.,pod,g,scale=(1.162,2.056,.896),n=20)
            for y0 in [-2.572,-1.31,1.98]:
                line('Capsule ring',[px+V((2.16*cos(t),y0,1.835*sin(t)))for t in np.linspace(0.,tau,26)],.13,lit('FAE4CB',1.43 if i%16 else .593),g)
            q.rod(cold if i%12==0 else steel,px+V((-2.021,-3.174,-.96)),px+V((2.07,-3.174,-.96)),.262)
            q.rod(dark,px+V((-2.526,-2.736,.341)),px+V((2.526,-2.736,.341)),.18)
            for s in [-1,1]:
                cp=at(a,61.32,-3.68)+V((s*1.313,0,.119))
                if i in (0,4,12,24,32,40,56,60,72,76,88,100,116,124):sphere('A running light',cp,.268 if i%8 else .513,spot,g,n=12)
    for side in [-1,1]:
        root=V((side*17.949,15.201,-72.311))
        end=V((0,5.391,.38))
        q.rod(lit('ECA467',1.29 if stage==3 else 2.417),root,end,1.624)
        q.rod(lit('FFD175',2.476 if stage==3 else 6.447),root+V((.503,-.837,0)),end+V((0,-.536,.24)),.841)
    for z in (.341,-.341):
        q.rod(dark,(-5.,4.412,-72.118),(2.,16.,-72.151),1.328)
    cylinder('The spindle',(0.,.119,0.),2.846,14.571,steel,g,rot=(pi/2,0,0),n=44)
    cylinder('Brass hub',(0.,-7.569,0.),2.577,.883,lit('C59C72',2.16),g,rot=(pi/2,0,0),n=51)
    q.done()
    if stage:
        import six
        q=Carpenter(g,'The last few seconds')
        six.curtain(q,g)
        q.done()
    def sectors(f,sh):
        t=f-96.
        
        dimmer.inputs[1].default_value=18.67-17.34*e(t,18.78,28.74)
        for l,a in beams:
            k=e(t,-17.,11.)*(.764+.229*cos(3.94*a-.089*t+.18))
            p=.5+.5*sin(a+2.73-.073*t)
            l.inputs[0].default_value=ink('FFDB9B') if t<-.1 else tuple(mix(np.array(ink('FFD598')),np.array(ink('E84EA8')),k))
            step=e(t,16.63+3.174*(1.+cos(a)),26.+3.083*cos(a))
            l.inputs[1].default_value=(12.3+30.7*p+59.39*bell((a-.171*t+pi*1.76)%tau,pi,.459))*(1.-.984*step)*(.91+.306*cos(1.11*a+.372))
    pellicle.frameset.append(sectors)
    # County Hall, dark glass and intermittent lamps occupy the far bank.
    # The sampled window structure is clear of the wheel in the design.
    q=Carpenter(g,'Along the embankment')
    q.plate(floodlights.building(1.09 if stage==3 else 1.462 if stage else 5.138),216.,31.,-39.377,311.83,61.72,(991,532,1672,645))
    q.plate(past('wheel',7.331 if stage else 12.579),-223.,43.,-26.77,325.8,93.277,(0,437,667,646))
    q.plate(past('wheel',3.87 if stage==3 else 5.62 if stage else 8.73),5.314,56.671,-55.976,151.568,31.572,(134,544,521,640))
    import trimmings
    trimmings.oldhall(q)
    q.plate(past('bay',2.13),-104.,78.,84.171,896.271,274.82,(0,0,1139,399))
    q.box(local('0A0F22'),-2.738,12.,-71.251,709.1,7.163,5.137)
    r=random.Random(176)
    for i in range(-90,91):
        x=4.36*i+.06
        v=r.uniform(1.,1.46)
        q.rod(steel,(x,4.111,-70.671),(x,4.111,-64.321),.091)
        d=r.uniform(.119,.409)
        sphere('Lamplight',(x,3.611,-64.31),d,lit('FFB84F',(14.03 if i%3 else 8.23) if stage==3 else (32.3 if i%3 else 10.4) if stage else (98.61 if i%3 else 26.)),g,n=8)
        if i%2:q.rod(lit('FF912C',8.27 if stage==3 else 26.37),(x,4.37,-68.244),(x+.971,4.37,-68.19),.127)
    q.done()
def bank(stage=False):
    # Continuous south / eastern horizon. No rectangular backing over the water.
    q=Carpenter(None,'The river beyond the glass')
    floodlights.embankment(q)
    r=random.Random(1690);rr=r.uniform
    sky0=past('bay',.844)
    def pt(a,h,d=663.):
        return V((d*sin(a),d*cos(a),h))
    for i in range(156):
        a=-2.473+i*.031;u=(i%56)/56.*.5
        k=(i//56)%2
        if k:u=.661-u
        b0=u+(.5/56. if not k else -.5/56.)
        q.face(sky0,[pt(a,-28),pt(a+.031,-28),pt(a+.031,216),pt(a,216)],[(u,.487),(b0,.487),(b0,.999),(u,.999)])
    # Real space between truss and shoreline. Triangular pediments and returns.
    def shore(i,a0,a1,d,cut,lit1,hi,sill=-15.236,crop=0):
        l,t,w,h=cut
        end=pt(a1,hi,d)
        left=pt(a0,hi,d)
        dark=local('332D37',.314,.293)
        tile=local('362C27',.37,.262)
        q.face(lit1,[pt(a0,sill,d),pt(a1,sill,d),end,left],[(l/1672,1.-h/941),(w/1672,1.-h/941),(w/1672,1.-t/941),(l/1672,1.-t/941)])
        q.rod(dark,left,end,.741)
        q.rod(dark,pt(a0,sill,d),pt(a1,sill,d),4.63)
        q.face(tile,[left,end,end+V((0.,0.,1.87)),left+V((0.,0.,1.87))])
        n=int((a1-a0)*d/5.36)
        for j in range(1,n):
            u=j/n
            m=left.lerp(end,u)
            if r.random()<.207:q.box(tile,m.x,m.y,m.z+1.499,1.49,1.821,rr(3.,6.948))
            if j%9==0:q.rod(dark,m,m+V((0,0,rr(3.,11.21))),.213)
        for j in range(n+1):
            at=a0+(a1-a0)*j/n
            v=pt(at,rr(-10.33,-8.931),d-7.)
            q.rod(tile,v-V((0,0,5.81)),v,.144)
            q.rod(bright if j%2 else street,v,v+V((0,0,.316)),rr(.283,.673))
            if j%3==0:
                o=pt(at,-2.64,d-2.)
                q.rod(lit('FFE39B',6.7),o,o+V((.158,.036,1.371)),.111)
    street=lit('FFCA7B',66.714);bright=lit('FFC781',19.231)
    rows=[
        (-.308,-.056,316.,(40,562,319,638),14.774,1.22),
        (-.074,.091,308.,(1114,547,1349,643),11.533,1.117),
        (.039,.397,213.,(1044,550,1467,646),4.457,.956),
        (.341,.593,236.,(1449,549,1672,647),9.719,.834),
        (.48,.638,262.,(1049,559,1332,642),9.515,1.367),
        (.611,.866,271.,(56,547,354,638),8.392,.875),
        (.816,1.07,247.,(1276,569,1599,643),.893,.821),
        (1.031,1.293,306.,(8,568,267,639),9.166,.633),
        (1.273,1.465,263.,(1332,543,1604,648),7.923,.716)]
    for i,(a,b1,d,cut,h,power) in enumerate(rows):
        shore(i,a,b1,d,cut,past('wheel',power*(.482 if stage==3 else .623 if stage else 1.)),h)
    # Layered rooflines, varied office lights, one single blue clock point
    # and numberless signs, outside and inside the reflected field.
    cards=[(421,551,518,626),(485,524,539,616),(569,467,629,616),
        (296,574,377,631),(1543,551,1628,641)]
    for i in range(59):
        a=rr(-.224,1.927)
        g=group('One street',pt(a,0.,rr(338.,436.)),(0,0,-a))
        bg=Carpenter(g,'Arc of roofs')
        h=rr(18.,32.)if i%6 else rr(38.,56.)
        w=rr(14.,42.)
        lo=-16.7
        sky1=pbr('Slate','2C3144',.89,glow=rr(.31,.464))
        bg.box(sky1,0.,4.917,(lo+h)/2,w+1.731,9.668,h-lo+2.163)
        cut=r.choice(cards)
        bg.plate(past('wheel',rr(.236,.957)),0.,-.292,(lo+h)/2,w,h-lo,cut)
        if i%7==0:
            bg.rod(sky1,(.0,.091,h),(.0,.091,h+9.621),.226)
            bg.box(lit('E63D27',7.164),0.,.091,h+9.892,.52,.503,.49)
        bg.done()
    q.done()
def water():
    # Microfacet tilt on the water at distance. The light arrives at its own angle.
    mat=pbr('Stepped water','162539',.216,.752,coat=.417)
    tr=mat.node_tree;N=tr.nodes.new;L=tr.links.new
    p1=tr.nodes.get('Principled BSDF')
    geo=N('ShaderNodeNewGeometry')
    t=N('ShaderNodeMapping');L(geo.outputs['Position'],t.inputs[0])
    t.inputs['Scale'].default_value=(.991,2.851,1.31)
    wind=N('ShaderNodeTexNoise')
    low=N('ShaderNodeTexNoise')
    for n,scale in [(wind,1.733),(low,.329)]:
        n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=2.573
        n.inputs['Roughness'].default_value=.47;L(t.outputs[0],n.inputs[0])
    b1=None
    for n,s,v in [(low,.46,.083),(wind,.48,.049)]:
        n1=N('ShaderNodeBump');n1.inputs[0].default_value=s;n1.inputs['Distance'].default_value=v
        if b1:L(b1.outputs[0],n1.inputs['Normal'])
        L(n.outputs[0],n1.inputs['Height']);b1=n1
    L(n1.outputs[0],p1.inputs['Normal']);L(n1.outputs[0],p1.inputs['Coat Normal'])
    p1.inputs['Coat Roughness'].default_value=.123
    dist=mesh('Water between the two banks',[(-463.,9.,-17.171),(431.,9.,-17.171),(431.,303.,-17.171),(-463.,303.,-17.171)],[(0,1,2,3)],mat)
    def drift(f,sh):
        u=(f-96.)/24.
        t.inputs['Location'].default_value=(.341*u,-.982*u,.176*u)
    pellicle.frameset.append(drift)
def timber():
    # The fibres run along the stile. Original coating survives in the rebate.
    return finish('Room side paint',WOOD,'EAB78B',True,.772,1.248,.183)
def angle(f,stage=False):
    if stage:
        t=f-(128.62 if stage==2 else 124.24 if stage==3 else 120.)
        pulse=.063*e(t,-3.3,.32)-.059*e(t,.28,2.)+.083*e(t,3.1,7.82)
        if stage==2:
            return radians(.071*e(t,-10.,-8.24)-.062*e(t,-8.,-4.27)+.311*e(t,-1.24,7.14)+2.78*e(t,5.22,16.43)+9.861*e(t,11.17,27.11))
        return radians(pulse+5.66*e(t,7.667,17.68)+14.442*e(t,12.19,27.114))
    t=f-120.
    # Use a small give in the catch, then accelerate, pass six degrees
    # and turn with diminishing effort. The push continues past the cut.
    angle=.102*e(t,-4.33,-2.7)-.091*e(t,-2.77,-1.609)+.427*e(t,-1.84,1.75)
    angle+= .268*e(t,1.6,3.11)+13.874*e(t,2.24,10.73)+21.76*e(t,6.471,28.93)
    return radians(angle)
def makeglass(label='Inside',t=.021):
    metal=glass('Rained-on glazing '+label,'F6F4F9',.0,t)
    nd=metal.node_tree.nodes
    next(k for k in nd if k.type=='BUMP').inputs['Strength'].default_value=.017
    return metal
def frame(stage=False):
    rasp=timber()
    wax=finish('Casement',WOOD,'F9D2AB',True,1.382,1.032,.193)
    groove=finish('Reveal in the corner',WOOD,'3F2419',True,1.374,.641,.163)
    leather=local('201C21',.417,.147);nick=local('72523C',.248,.66)
    brass=local('C58637',.204,.721)
    slate=local('445463',.417,.342)
    q=Carpenter(None,'Box bay')
    b1=q.box
    # Corner, return and seal. Thick timber attenuates the street.
    for key,x,y,wide,d in [(wax,-.036,.874,.072,.115),(groove,-.056,.841,.031,.071),
          (rasp,-.039,.798,.064,.035),(wax,-.011,.844,.021,.091),
          (leather,.016,.848,.014,.053),(nick,-.073,.794,.009,.013),
          (rasp,-.03,-.049,.181,.102),(groove,.013,.016,.047,.032),
          (wax,-.037,-.019,.054,.082),(wax,-.033,-.129,.251,.116),
          (leather,-.019,.023,.05,.011)]:
        b1(key,x,y,1.779,wide,d,1.934)
    b1(groove,-.751,.824,1.011,1.43,.169,.131)
    b1(wax,-.751,.853,2.632,1.43,.135,.127)
    b1(wax,.019,.462,2.628,.135,1.049,.132)
    b1(wax,.019,.423,1.043,.181,1.052,.229)
    b1(wax,-1.343,.874,1.683,.094,.109,1.925)
    b1(wax,-1.413,.864,1.645,.043,.113,1.891)
    b1(groove,-1.441,.822,1.679,.013,.036,1.794)
    # No opaque bar through the reflection. Glazing sits behind the seal.
    mat=makeglass('Front',.0091)
    q.face(mat,[(-1.39,.896,1.011),(-.062,.896,1.011),(-.062,.896,2.587),(-1.39,.896,2.587)])
    b1(leather,-.038,.782,1.441,.083,.034,.078)
    for h in (1.431,1.454):
        b1(brass,-.037,.758,h,.061,.012,.016)
    bevel(q.done(),.00125,2)
    # Leaf thickness sits on the outside of its pivot. A wood step shows
    # both the dark seal and a cool exterior edge as it opens.
    leaf=group('Open the window')
    moving(leaf)
    @tick
    def swing(f):leaf.rotation_euler.z=-angle(f,stage)
    q=Carpenter(leaf,'Moving timber')
    for d in (0.,.743):
        q.box(wax,.007,d+.039,1.828,.066,.068,1.581)
        q.box(groove,.002,d+.014,1.828,.071,.012,1.576)
        q.box(rasp,-.026,d+.041,1.828,.008,.042,1.571)
        q.box(brass,-.032,d+.059,1.828,.004,.004,1.563)
        q.box(leather,.004,d+.073,1.828,.026,.012,1.569)
        q.box(slate,.048,d+.046,1.828,.016,.051,1.521)
    q.box(leather,.029,.819,1.839,.043,.009,1.533)
    q.box(wax,.017,.416,2.533,.082,.838,.091)
    q.box(rasp,.017,.416,1.167,.082,.838,.122)
    bevel(q.done(),.0014,2)
    plate=panel('River in the window',(0.,.409,1.836),.741,1.52,makeglass('Side',.014),leaf,(0.,0.,pi*.5))
    exposure.thin_pane(.0)
    import trimmings
    trimmings.details(leaf)
    # A few small raindrops caught under the eave.
    k=group('Exposed face',(.006,.427,1.861),(0.,0.,pi/2),leaf)
    exposure.drops(k,w=.738,h=1.449,n=1129,seed=536)
    # A short brass stay and keeper. Position the hand well below the picture.
    for h in (1.413,2.341):
        cylinder('Pin',(-.021,.036,h),.009,.095,nick,leaf,n=21)
        for hd in [-.029,.031]:
            cylinder('Knuckle',(-.021,.036,h+hd),.00934,.022,brass,leaf,n=13)
    for h in (1.398,1.469):
        cylinder('Lock',(-.035,.781,h),.014,.067,nick,leaf,rot=(0,pi*.5,0),n=19)
        cylinder('Screw',(-.073,.781,h),.0056,.006,brass,leaf,rot=(0,pi*.5,0),n=13)
    # Amber room behind us. Marks are still, out of the sightline of the opening.
    q=Carpenter(None,'Floor of the bay')
    b1=q.box
    b1(lime('CB9671'),-1.896,-1.022,1.71,.188,4.396,3.339)
    b1(groove,-1.,.088,.086,3.,5.166,.158)
    b1(rasp,-.98,.191,2.693,3.36,2.388,.127)
    q.plate(past('parlour',4.97),-1.122,-1.653,1.148,4.069,2.228,(0,0,1672,941))
    q.done()
    for name,loc,target,w,t,s in [
       ('By the lamp',(-.96,-.721,1.521),(-.011,.587,1.752),19.68,'FFCD99',.672),
       ('Warm ceiling',(-.572,.391,2.591),(-.168,.527,1.791),1.238,'FFB14D',.331),
       ('Outside',(.616,1.473,1.971),(-.14,.372,1.76),9.381,'91B8FF',1.134)]:
        ob=area(name,loc,target,w,t,s)
        ob.visible_glossy=False
def breeze():
    # Pleated curtain just at the other side of the hinge catches the draught.
    X,Y=49,63
    u,v=np.meshgrid(np.linspace(0,1,X),np.linspace(0,1,Y))
    def shape(f):
        t=f-120.
        d=.42*e(t,5.56,19.)+.61*e(t,13.77,26.)+.057*sin(t*.31)
        puff=(.464+.536*v**.87)*d*(1.+.23*np.sin(5.311*v-.334*t+3.221*u))
        a=24.734*u+.132*np.sin(5.343*v+.233*u+.076*t)+.149*np.cos(18.*u+v)+.191*puff
        x=-.174+.037*np.cos(a)-.027*v-.071*puff
        y=-.357+.344*u+.016*np.sin(a)+.011*v+.194*puff
        z=2.684-1.645*v+.003*np.sin(a)*v+.011*puff
        return np.stack([x,y,z],axis=-1)
    muslin=pbr('Curtain','CC9F75',.826,sheen=.35,translucent=.32,noise=(63.,'725133','FFCD91'),bump=(176.,.128,.0012))
    top=pbr('Old hem','572924',.59,sheen=.12)
    ob=stage('A little draught',shape,shape(96),[muslin,top],grid(Y,X),np.stack([u,v],axis=-1).reshape(-1,2).tolist(),True)
    a,b1=np.mgrid[:Y-1,:X-1]
    ob.data.polygons.foreach_set('material_index',np.where((b1==X-2)|(b1==X-5)|(b1==X-8),1,0).ravel().astype('i'))
def position(f,still=False):
    t=f-96.
    k=e(t,16.176,45.173)if not still else 0.
    u=e(t,26.43,54.176)if not still else 0.
    d=bell(t,12.31,5.417)if not still else 0.
    lean=bell(t,40.27,8.731)if not still else 0.
    eye=V((-.64347+.069*k,-.22347+.081*k,1.8-.028*u-.008*d+.007*lean))
    yaw=pi/4+.017*lean-.033*u
    pitch=radians(7.77+.19*d-2.34*k-1.807*u)
    target=eye+V((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
    lens(eye,target,29.53,2.821-1.085*e(t,21.,39.),7.961,.00631+.0094*lean)
    if not still:operator(t,.386,'THE_CLOSEUP',172)
def take(still=False,stage=False):
    setgrade()
    sky('162442',.871)
    st.S.cycles.max_bounces=5
    st.S.cycles.glossy_bounces=4
    st.S.cycles.sample_clamp_indirect=74.
    import river
    frame(stage);breeze();wheel(stage);bank(stage);river.body()
    @tick
    def ca(f):position(f,still)
    def expose(a,f):
        return pellicle.printframe(a if stage else post.letter(a,10-f//24),f,ev=-.336,glow=.068,grain=.659)
    pellicle.camera(output=expose)
def run():take()
def show():take(stage=True)
def match():take(stage=2)
def draught():take(stage=3)
def hold():take(True)
