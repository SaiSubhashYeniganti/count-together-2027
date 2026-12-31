"""Four, three. One roof is lower than the next. Two neighbouring banks of
flats, looking over a concrete parapet. The upper landings meet the tower."""
from junction import *
from surface import stage,grid
from woodwork import lampline
import near
@lru_cache(None)
def woodtone(key):
    return finish("An old window "+key,WOOD,key,True,.52,1.592,.238)
@lru_cache(None)
def cloth(col):
    return pbr('Door hanging',col,.737,sheen=.32,translucent=.189)
def drape(g,x,y,z,W,H,sign,cue=0,colour='AD5942',pull=.62,seed=31):
    # Real pleated cloth on hooks. The lower corner is caught first and lags
    # when the rings meet. Air from the outside lifts it part-way clear.
    u,v=np.meshgrid(np.linspace(0,1,91),np.linspace(0,1,33))
    darts=5+int(2.9*W);phase=seed*.73
    freq=tau*(u*darts+.114*np.sin(u*8.+phase))
    def move(f):
        t=f-cue if cue else -411.
        k=e(t,-.031,8.12)
        air=(.236+.764*e(t,1.,18.)) if cue else .391
        move=(t-5.) if cue else -100.
        lift=np.exp(-((move-6.1*v)/5.31)**2)
        # grip just below sightline, elastic delay at top and bottom
        lag=t-1.1-6.07*(v-.43)**2-.988*u
        amt=np.clip(lag/10.63,0.,1.)
        amt=amt*amt*(3.-2*amt)*pull
        trem=np.sin((lag-8.41)*.48+u*1.931)*np.exp(-np.maximum(0,lag-9.)*.107)*k
        amt+=.067*trem
        wav=np.cos((1.-v)*4.27+f*.196+u*2.23+phase)*air
        beta=freq+.829*np.sin(9.42*u+.86*v)+.481*np.cos(u*19.81-phase+v*2.9)+(1.-v)*(.691*np.sin(3.64*v+phase)+.621*wav)+.393*lift
        compression=np.clip(amt/.769,0.,1.)*u
        wide=W*(1.-amt)+(.121*wav)*(1.-v)**1.61
        X=x+sign*(wide*u+.0283*np.sin(beta*1.052)*u*(1.17-.83*compression)+.0061*wav)
        sag=.0137*(1.-np.cos(u*51.6))+.012*np.sin(v*14.622+u*35.467)+.0181*np.sin(beta*1.411+v)
        Y=y+.084*(1.142+.511*amt)*(np.sin(beta)+.211*np.sin(1.83*beta+.2)+.058*np.cos(2.642*beta+.31+v))
        Y+=.0071*np.sin(9.12*v+.179*u+1.71*beta+.414*wav)+.0083*np.sin(23.19*v+2.177*beta+.713*wav+21*u)
        Y+=.039*lift*np.sin(1.33*beta+v*41.31-6.74*u)
        Y-=(1.-v)**.996*(.047+.148*wav-.094*lift)
        Z=z+H*v-sag+(.07*lift+.036*trem)*(1-v)*u
        Z+=.012*(1.-v)*np.sin(u*16.51+f*.184)
        return np.stack([X,Y,Z],axis=-1)
    top=grid(*u.shape)
    uv=np.stack([u,v],axis=-1).reshape(-1,2).tolist()
    o=stage('A drawn curtain',move,move(144),[cloth(colour),cloth('CDA06A')],top,uv=uv,smooth=True,parent=g)
    ij=np.mgrid[0:u.shape[0]-1,0:u.shape[1]-1]
    o.data.polygons.foreach_set('material_index',np.where((ij[0]==2)|(ij[1]==86),1,0).ravel().astype('i'))
    return o

@lru_cache(None)
def sliderPane(smoke=True):
    m=glass('Blue room' if smoke else 'Clear room','BDDBEB' if smoke else 'E9F8FB',.194 if smoke else .109,.064 if smoke else .073)
    passthrough=next(k for k in m.node_tree.nodes if k.type=='BSDF_TRANSPARENT')
    passthrough.inputs[0].default_value=ink('638598' if smoke else 'D7DFDE')
    return m

def sliding(g,x,z,w,h,move=0,colour='215452',s=-1):
    # the grip is below the parapet, just inside the room
    mint=woodtone(colour)
    rim=local('171E2A',.31,.348)
    alloy=local('968058',.291,.651)
    def unit(side):
        wid=w*.5081
        ajar=move!=0 and side==s
        Y=.004 if ajar else .079
        c=group('Sliding light',(x+side*w*.245,Y,z),parent=g)
        box=Carpenter(c,'Bronze and rolled steel')
        bar=box.box
        for i in [-1,1]:
            a=i*(wid*.5-.025)
            bar(mint,a,0,0,.061,.073,h+.023)
            bar(rim,a+.022*i,-.044,0,.012,.019,h)
            bar(mint,0,0,i*(h*.5-.035),wid,.072,.089)
            bar(alloy,0,-.039,i*(h*.5-.046),wid,.015,.014)
        bar(mint,0,0,h*.29,wid,.051,.044)
        bar(rim,side*(wid*.5-.05),-.043,-h*.078,.036,.028,.212)
        box.face(sliderPane(True),[(a*wid*.481,.0,b*h*.479)for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        box.done()
        if ajar:
            moving(c)
            @tick
            def shift(f):
                k=f-move
                # The hand first breaks a sticky seal. The heavier sash runs
                # on after the push, then takes a very short second push.
                d=.047*e(k,-3.81,.61)+.771*e(k,-.2,11.36)-.016*e(k,10.51,12.28)+.071*e(k,14,19.91)
                c.location.x=x+side*w*.245-side*d
    unit(-1);unit(1)
def swing(g,x,z,w,h,value):
    # Back of a painted inward-opening door. Behind it, the operator is
    # outside the line of sight from the roof.
    c=group('At home',(x-w*.5,.023,z),parent=g)
    c.scale.x=-1.
    frame=woodtone('4D2620');light=woodtone('703626')
    q=Carpenter(c,'Timber')
    q.box(frame,-w*.5,0,0,w,.059,h)
    for i in [-1,1]:
        for j in [-1,1]:
            q.box(light,-w*.5+i*w*.201,-.034,j*h*.23,w*.326,.026,h*.391)
            q.box(frame,-w*.5+i*w*.201,-.064,j*h*.23,w*.263,.038,h*.334)
    q.box(local('BA9850',.208,.701),-w+.109,-.112,-.213,.061,.123,.213)
    q.done()
    moving(c)
    @tick
    def enter(f):
        t=f-value
        c.rotation_euler.z=.031+1.156*e(t,-.631,19.638)+.247*e(t,14.37,22.69)-.047*bell(t,18.1,2.027)
def room(q,x,lo,w,h,k,mode,bright,project):
    g=q.g;b=q.box
    m=lime(['CF8A66','F5D2A5','ADC09F','FDF5DA','EEE8D6'][k%5])
    d=3.038 if mode!='inward' else 2.04
    if not bright:
        b(local('151923'),x,.795,lo+h*.5,w+.163,.438,h+.262)
        return
    base=[
        ('room',(0,0,1672,941),5.31),
        ('parlour',(0,0,1672,941),3.147),
        ('east',(134,347,403,530),1.369),
        ('west',(677,388,803,510),4.9),
        ('parlour',(1206,15,1671,800),1.663),
        ('room',(819,11,1672,889),1.64),
        ('east',(672,415,796,574),2.041),
        ('west',(1307,332,1411,473),2.27),
        ('east',(339,353,484,506),.947)]
    which={'slide':1,'draw':0,'inward':4}.get(mode,2+(k*13)%7)
    name,rect,gain=base[which]
    hh=3.1;ww=(rect[2]-rect[0])/(rect[3]-rect[1])*hh
    # The card is the wall of the space beyond. Recesses and side lamps
    # occlude it. The profile responds to a change in viewpoint.
    offset=(.187*x if project else .036*x)
    ww=max(w+.81,ww)
    # Trim the distant wall to the room footprint, keeping the original texel scale.
    length=w+.587
    mid=max(-1.,min(1.,(x*.108)))
    if mode=='draw':mid=1.6
    if mode=='slide':mid=-.35
    left=max(0,min(ww-length,(ww-length)*.5-mid*.88))/ww
    r0,r1,r2,r3=rect
    rect=(r0+(r2-r0)*left,r1,r0+(r2-r0)*(left+length/ww),r3)
    q.plate(past(name,gain*(1.82 if project else .71)),x,d,lo+1.27,length,hh,rect)
    for j in [-1,1]:
        b(m,x+j*(w*.5+.407),d*.5,lo+h*.493,.112,d+.057,h+.209)
        b(m,x,d*.5,lo+h*.5+j*(h*.51+.026),w+.721,d,.108)
    tone=('FFA058','FFBE58','FAC378','F8A253','F1F2FF','FFB24D','9BDEFF','F2E1CF')[k%8]
    if project:
        # The bounced kitchen light exists independently of the movement.
        K='D6F5F2' if mode=='slide' else 'FFC571' if mode=='draw' else 'FFCD88'
        lum=area('Soft window',(x+.179,.584,lo+1.771),(x-.106,1.886,lo+1.66),184.61 if mode=='slide' else 117.93 if mode=='inward' else 105.,K,(1.419,.921),g)
        lum.visible_glossy=False
        side=-1 if x<0 else 1
        cap=local('AB5D2F',.337,.608)
        X=x+side*w*(.295 if mode=='inward' else .124)
        z=lo+h*(.774 if side>0 else .806)
        b(cap,X,.814,z+.272,.014,.014,.548)
        b(lit('FFBC57',4.1),X,.814,z,.246,.21,.071)
        b(cap,X,.814,z+.057,.254,.224,.073)
        q.rod(cap,(X-.092,.814,z+.068),(X,.814,z+.16),.069)
        key=point('Pendant',(X,.793,z-.087),29.51 if mode=='inward' else 42.51,'FFAE43',.137,g)
        key.visible_glossy=False
        fill=area('Room light',(x,.951,lo+1.76),(x,-.63,lo+1.24),71.48,tone,(w*.751,1.031),g)
        fill.visible_glossy=False
    else:
        b(lit(tone,.517),x,.272,lo+h-.127,w*.982,.279,.224)
        b(lit(tone,.121),x,.983,lo+1.18,w*.211,.12,h*.924)
        if k%2==0:
            lamp=area('Ceiling bounced',(x,.241,lo+h-.184),(x,-.826,lo+1.23),13.713,tone,(w*.761,.273),g)
            lamp.visible_glossy=False
def bay(q,x,z,cell,fl,mode,k,bright,tone,side):
    g=q.g;b=q.box
    hero=mode in ('slide','draw','inward')
    W=cell-(.751 if side else .731)
    H=2.369
    if mode=='inward':W=1.231
    if mode=='slide':W=1.912
    if mode=='dark':W=cell*.461
    # lintel and set-backs
    step=.119
    lo=z+step;hi=lo+H
    b(tone,x,.03,.5*(z+lo),cell,.311,step)
    b(tone,x,.077,.5*(hi+z+fl),cell,.282,fl+z-hi)
    for j in [-1,1]:
        b(tone,x+j*(W+cell)*.25,.076,z+fl*.5,(cell-W)*.5,.289,fl-.061)
    b(woodtone('573827'),x,-.08,hi-.052,W+.136,.117,.122)
    shadow=local('262731',.51,.117)
    b(shadow,x,-.02,lo,W+.061,.099,.043)
    for j in [-1,1]:
        b(woodtone('332C29'),x+j*(W*.5+.014),-.006,(hi+lo)*.5,.096,.161,H)
    room(q,x,lo,W,H,k,mode,bright,hero)
    if hero:
        import supper
        supper.homes(q,x,lo,W,H,mode)
    if mode=='slide':sliding(g,x,(hi+lo)*.5,W,H,145.125,'276363',1)
    elif mode=='draw':
        drape(g,x+.503*W,.218,lo+.144,W*.921,H-.12,-1,157.63,'4E7278',.746,58)
        drape(g,x-.497*W,.263,lo+.132,W*.168,H-.109,1,0,'A36831',0,146)
    elif mode=='inward':swing(g,x,(lo+hi)*.5,W,H,171.153)
    elif mode=='fixed':
        sliding(g,x,(hi+lo)*.5,W,H,0,'3A554D' if side else '365C58')
    elif bright:
        lightbox=lit(['FFDFBA','DBE8F7','FFE6D8','BCBDCE'][k%4],.624 if k%5 else .74)
        b(lightbox,x,.711,(hi+lo)*.5,W+.621,.041,H)
        b(lime('BEA475'),x-.071*W,.299,hi-.163,.157*W,.622,.38)
        b(woodtone('372421'),x-.217*W,.369,lo+.981,W*.61,.201,.234)
        b(lit('FFF2BC',4.148),x-.192*W,.178,lo+1.84,.196,.173,.071)
        for i in range(8):
            b(shadow,x-.41+i*.058,.084,lo+.905,.017,.026,.721)
        for j in [-1,0,1]:
            b(woodtone('312C2F'),x+j*.261*W,-.06,lo+H*.51,.037,.044,H)
        b(woodtone('312C2F'),x,-.013,lo+H*.75,W,.049,.051)
        b(shadow,x-.244*W,.067,lo+H*.31,.131*W,.09,H*.62)
    else:
        b(woodtone('3B4544'),x,-.01,(hi+lo)*.5,W,.089,H)
        for i in range(8):b(shadow,x,-.067,hi-.164-i*.118,W*.947,.064,.042)
    # room light leaking beneath a ceiling
    if bright and mode=='inward':
        b(lit('FAD087',2.047),x-.161,-.083,hi+.083,.351,.08,.067)

def terrace(q,x,z,cell,fl,mode,k,side,main):
    # A solid waist-high front on one house. A lighter steel railing on the other.
    b=q.box;g=q.g
    w=cell-.075
    r=random.Random(561+13*k)
    stone=lime('DAB297' if side else 'D1C19B')
    edge=lime('D3A687' if side else 'C4D7CC')
    rail=local('1D3031',.404,.484)
    red=local('724828',.392,.493)
    shade=local('272B36',.537,.26)
    paint=woodtone('78442E')
    d=1.191 if not side else .94
    b(stone,x,-d*.478,z,w,d+.273,.217)
    b(edge,x,-d-.118,z+.03,w+.022,.098,.124)
    b(shade,x,-d-.097,z-.071,w,.091,.097)
    for j in [-1,1]:
        a=x+.451*j*w
        b(stone,a,-d*.501,z-.113,.191,d+.021,.224)
        q.rod(stone,(a,-d*.93,z-.093),(a,.011,z-.778),.139)
    if side:
        b(stone,x,-d,z+.381,w,.191,.682)
        b(shade,x,-d-.11,z+.19,w,.082,.093)
        b(edge,x,-d,z+.706,w+.036,.23,.079)
        b(rail,x,-d-.029,z+.884,w,.063,.073)
        b(red,x,-d-.029,z+1.14,w,.067,.063)
        for i in range(14):
            b(rail,x+w*(i/13-.5),-d,z+.919,.033,.063,.408)
    else:
        b(stone,x,-d,z+.613,w,.158,1.107)
        b(edge,x,-d,z+1.18,w+.029,.207,.08)
        b(rail,x,-d+.035,z+1.278,w,.041,.061)
        b(shade,x,-d-.081,z+.297,w,.017,.068)
        for j in [-1,0,1]:b(rail,x+j*.445*w,-d+.035,z+1.223,.036,.041,.168)
        if k%3!=0 and (main or k%2==1):
            for i in range(13):
                b(shade,x+w*(i/16-.377),-d-.085,z+.808,.074,.034,.23)
    for j in [-1,1]:
        X=x+j*(.5*w-.086)
        b(rail,X,-d*.5,z+1.16,.081,d,.069)
        b(stone,X,-d*.48,z+.497,.118,d,.821)
        if side:b(stone,X,-d-.021,z+fl*.5,.151,.22,fl-.017)
    if main and (mode in ('slide','inward') or k%7==2 and mode!='draw'):
        near.strand(g,(x-w*.478,-d-.141,z+1.321),(x+w*.464,-d-.162,z+1.414),14,.318,(.046,-.131,.02),.763,k+361)
    if main and mode in ('draw','inward','slide','fixed'):
        X=x+r.choice([-1,1])*.307*w if mode!='draw' else x+.336*w
        garden.pot(g,(X,-d+.229,z+.171),.189,k+237,1,1.24,0,.556)
        garden.shrub(g,(X,-d-.041,z+1.155),.393,k+73,drape=True,bush=8,wind=.72)
    if mode=='fixed' and k%2==0:
        # A towel goes over the rail.
        X=x+w*.124
        z0=z+(1.169 if side else 1.313);y=-d-.134
        b(cloth('9E3A27'),X,y,z0-.359,.698,.074,.723)
        for h in [.069,.107]:
            b(cloth('DB9644'),X,y-.044,z0-.716+h,.699,.031,.018)
        b(cloth('A54F3D'),X,-d-.057,z0,.701,.192,.059)
def column(left):
    X0=-1.857 if left else .696
    face0=8.695 if left else 7.476
    span=3.655 if left else 3.399
    fl=3.218 if left else 3.489
    level=-1.962 if left else -1.291
    end=5 if left else 3
    bulk=9 if left else 7
    g=group('From the terrace',(X0,face0,0),(0,0,-.1776 if left else .141))
    q=Carpenter(g,'Side-by-side')
    b=q.box
    r=random.Random(282 if left else 597)
    warm=lime('A8A383' if left else 'D39172')
    cool=lime('BFC7AC' if left else 'AE9885')
    dark=local('282C38',.338,.468)
    salient=local('A79E82',.361,.522)
    sign=-1 if left else 1
    for h in range(-2,end):
        z=level+h*fl
        n=4
        for j in range(n):
            k=100*(1+int(left))+h*13+j
            X=(j+.5)*span*sign
            typical='fixed' if r.random()<.38 else 'dark'
            mark={ (True,0,0):'slide',(False,0,0):'draw',(False,1,0):'inward' }.get((left,j,h),typical)
            bright=r.random()<.485
            if mark in ('slide','draw','inward'):bright=True
            if left and j==1 and h==0:bright=True
            if not left and j==0 and h==1:bright=False
            if j==0 and h<0 and not left:bright=False
            if left and j==0 and h==1:bright=True;mark='fixed'
            bay(q,X,z,span,fl,mark,k,bright,warm if j%3!=1 else cool,not left)
            main=j<2 and h in (-1,0,1)
            if j!=2 or not left:terrace(q,X,z,span,fl,mark,k,not left,main)
            # Concrete ends and a short duct. Never in front of a moving light.
            b(cool,X,.071,z+fl-.049,span,.41,.192)
            if j%2==0:
                pos=X+sign*.43*span
                b(cool,pos,-.136,z+fl*.5,.093,.115,fl)
                b(salient,pos,-.228,z+.371,.11,.103,.205)
                b(dark,pos,-.185,z+fl*.5,.107,.067,fl)
            if h in (0,1,2,-1) and j==1 and (left or h!=0):
                pos=X+sign*.37*span
                b(cool,pos,-.246,z+2.61,.821,.458,.451)
                b(dark,pos,-.491,z+2.61,.633,.069,.331)
                for i in range(6):
                    b(salient,pos,-.551,z+2.478+i*.052,.634,.036,.026)
        at=1.946*sign*span
        b(cool,sign*.119,2.16,z+fl*.5,.253,4.716,fl)
        b(warm,sign*2.05,3.43,z+fl*.5,4.14,.38,fl)
        b(warm,sign*.067,-.207,z+fl*.5,.218,.681,fl)
        if left:
            b(dark,-.045,-.226,z+fl*.5,.079,.096,fl)
            for u in [.41,1.83]:b(salient,-.049,-.22,z+u,.122,.115,.061)
    q.done()
    import neighbours
    neighbours.services(g,left,X0,face0,fl,level,span)
def street():
    import supper
    column(True);column(False)
    supper.stair();supper.here()
    import neighbours
    neighbours.other()
    # Through the opening. A layer of inhabited rooftops below a deep sky.
    d=Carpenter(None,'A moment farther down the lane')
    d.plate(past('neighbours',2.326),-.131,47.61,1.39,91.21,68.46,(379,32,1341,756))
    d.done()
    frame=Carpenter(None,'Opposite windows')
    frame.plate(past('neighbours',2.43),.101,-16.27,.174,59.79,33.639,(64,2,1591,855))
    o=frame.done();o.visible_camera=False;o.visible_shadow=False;o.visible_diffuse=False
    for name,loc,aim,hue,power,size in [
        ('Sodium lamp',(-5.968,3.738,-2.427),(-5.781,8.467,.138),'FF9946',122.5,1.899),
        ('Tube at the landing',(6.716,4.433,2.93),(6.016,7.619,.411),'A4B5FB',95.,(.542,2.09)),
        ('Street spill',(-.689,1.61,3.266),(1.357,6.621,1.174),'749BFD',40.,(4.71,3.05)),
        ('Balcony to balcony',(3.719,3.248,-2.537),(2.881,7.96,-.331),'FFA35F',46.87,(1.76,.634)),
        ('Another window',(-2.9,4.13,2.178),(-3.19,8.21,2.167),'FCAA6B',14.1,(2.216,1.358)),
    ]:
        a=area(name,loc,aim,power,hue,size);a.visible_glossy=False
    near.strand(None,(-1.887,7.623,2.618),(.748,6.447,3.392),12,.46,(.018,-.137,.03),.53,367,False)
def camera(f):
    import above
    above.turn(f)
    c=st.S.camera
    if f<217:
        q=c.rotation_quaternion
        s=1-e(f,148.27,187.1)
        d=1-e(f,140.,154.)
        u=bell(f,164.3,11.7)
        p=bell(f,193.22,7.41)*(1.-e(f,196,212))
        m=1-e(f,165.,215.)
        c.location+=V((-.163*s-.287*d,-.775*s-.276*d,.047*s-.014*d+.026*u-.029*p))
        c.rotation_quaternion=q@Euler((.061*d-.023*s+.013*u-.021*p,.044*s+.034*d-.012*m,-.024*s-.013*d+.003*u-.007*p),'XYZ').to_quaternion()
        c.data.lens+=-1.07*m+1.312*s+1.492*d
def start():
    import kalam
    houseLight();street()
    kalam.lamp();kalam.party()
    @tick
    def record(f):camera(f)
    pellicle.camera(ev=-.384,glow=.019,gr=.593,swatch=True)

