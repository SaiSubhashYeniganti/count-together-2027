"""Window boxes and shutter leaves, in local window coordinates. Each spray
has its own stem, curvature, venation, tip curl and response to the air."""
from woodwork import *
from mathutils import Matrix
def bundle(name,material,rings,parent=None):
    # rings = list of (points, width in points, material index)
    pts=[];faces=[];mats=[]
    for v,row,k in rings:
        m=len(pts)
        pts.extend(v)
        for i in range(row,len(v)):
            if i%row:
                h=i+m;faces.append((h-row-1,h-row,h,h-1));mats.append(k)
    o=mesh(name,pts,faces,material,parent=parent,smooth=True)
    o.data.polygons.foreach_set('material_index',mats)
    return o
@lru_cache(None)
def gardenmats():
    return [pbr('Foliage',tone,.383,coat=.27,translucent=.112,bump=(712,.27,.00019),noise=(137,a,b1)) for tone,a,b1 in [
        ('557535','123417','859335'),('95AD49','446220','C9C253'),('26512B','0C2B23','708D2D'),('223C22','15351A','6A8120'),('87A534','244521','A7AC37')]]
def shrub(parent,where,s,seed=12,drape=False,blossom=0,wind=1,bush=13):
    r=random.Random(seed);leaf=gardenmats()
    g=group('Window garden',where,parent=parent)
    green=leaf[0]
    sprays=[]
    for j in range(bush):
        u=j/bush;alpha=j*2.3999632297
        root=V((.113*sin(alpha),.069*cos(alpha),0))*s
        height=r.uniform(.57,1.)*(1-u*.45) if not drape else r.uniform(.8,1.5)
        bow=r.uniform(.43,.681)*sqrt(u)
        hinge=group('Stem at soil',root,parent=g)
        def path(t):
            # Annual shoots left to trail on the balcony
            if drape:
                return V((sin(alpha)*.34*(1-exp(-3*t))+.09*sin(t*5+alpha)*t,-.27*(1-exp(-6*t))+.061*cos(alpha*3)*t,.20*(1-exp(-11*t))-height*t**1.43))*s
            return V((sin(alpha+.29*t)*bow*t,cos(alpha-.23*t)*bow*.653*t,height*t-.146*bow*t**3))*s
        line('Small stem',[path(k/16) for k in range(17)],r.uniform(.0026,.0056)*s,green,hinge,res=1)
        petals=[]
        leaves=[]
        size=12 if not drape else 18
        for idx in range(size):
            t=(idx+r.uniform(.27,.95))/size
            pos=path(t)
            length=r.uniform(.167,.32)*s*(1.-.495*t*t) if not drape else r.uniform(.146,.24)*s
            width=length*r.uniform(.294,.569)
            a=alpha+idx*2.39996+.26*r.random()
            tilt=r.uniform(-.32,.71)+t*.36 if not drape else r.uniform(-.61,.14)
            side=V((cos(a),sin(a),0))
            axis=V((-sin(a)*cos(tilt),cos(a)*cos(tilt),sin(tilt)))
            side=Quaternion(axis,r.uniform(-.89,.81))@side
            nr=side.cross(axis)
            arc=r.uniform(.07,.35);curl=r.uniform(-.22,.29)
            vs=[]
            for k in range(9):
                v=k/8;wave=sin(pi*v)**(.622 if not drape else .52)
                p=pos+length*(axis*v+arc*nr*(.72*v-1.256*v*v)+side*curl*v*v)
                for dx in [-1.,-.16,0,.16,1.]:
                    off=width*wave*(1.17-.412*v)
                    vs.append(p+off*(side*dx+nr*(.312*abs(dx)+.116*dx*sin(12*v+j)+.026*cos(16*v+j))))
            leaves.append((vs,5,r.randrange(len(leaf))))
        bundle('Basil' if not drape else 'Heart vine',leaf,leaves,hinge)
        if blossom>0 and r.random()<blossom:
            petals=[]
            for bidx in range(r.randint(8,19)):
                pos=path(.988)+s*V((r.uniform(-.091,.092),r.uniform(-.071,.081),r.uniform(-.071,.104)))
                a0=r.uniform(-pi,pi)
                q=Euler((r.uniform(.27,1.92),r.uniform(-.91,.72),a0)).to_matrix()
                rad=r.uniform(.028,.057)*s
                for k in range(5):
                    B=k*2*pi/5
                    row=[]
                    for v in [0.,.37,.76,.93,1.]:
                        for X in [-1.,-.47,0.,.47,1.]:
                            a=B+.763*X
                            row.append(pos+q@(V((v*cos(a),v*sin(a),.55*v+.31*sin(v*pi)+.148*cos(3*X+v)))*rad*(1-.14*X*X)))
                    petals.append((row,5,r.randint(0,3)))
            bundle('Geraniums',blooms(int(blossom*10)%2),petals,hinge)
        if wind:
            sprays.append((hinge,r.uniform(.016,.087)*wind,alpha,seed*.22,r.uniform(1.2,3.2)))
            moving(hinge)
    if wind:
        @tick
        def shiver(f):
            t=f/24
            for o,w,alpha,d,rate in sprays:
                o.rotation_euler.x=w*(.4*sin(3.11*t+alpha)+.16*sin(7.56*t+rate))
                o.rotation_euler.y=w*(sin(2.06*t+d)+.4*sin(rate*t+alpha)+.169*sin(5.4*t+alpha*2)+.12*sin(t*9.2+d))
    return g
@lru_cache(None)
def blooms(k):
    return [pbr('Petal',c,.52,translucent=.25,sheen=.23) for c in (('F83B48','C82646','FC976D','D41623') if k==0 else ('FFB031','FF7711','EAC445','E45B19'))]
def pot(g,xyz,rad,seed=83,shape=1,plant=1.,blossom=.0,wind=1):
    clay=pbr('Unglazed rim','CB6A3D',.687,noise=(287,'712D1D','F59766'),bump=(534,.121,.00032),coat=.041)
    blue=pbr('Glazed earthenware','214F56',.24,noise=(27,'1D3A37','317174'),bump=(233,.163,.00037),coat=.633)
    sand=pbr('Potting soil','24150D',.738,bump=(36,.799,.000387))
    g1=group('Earthen pot',xyz,parent=g)
    pr=[(.1,0),(.701,0),(.73,.023),(.71,.039),(.917,1.012),(.968,1.019),(.99,1.04),(1.,1.28),(.97,1.31),(.88,1.31),(.856,1.08),(.80,1.02),(.66,.073),(0,.073)]
    if shape!=1:pr=[(0,0),(.64,0),(.7,.041),(.687,.116),(.87,.213),(.978,.505),(1.,.73),(.91,1.),(.79,1.09),(.8,1.181),(.86,1.19),(.87,1.29),(.772,1.31),(.751,1.12),(.689,.7),(0,.1)]
    lathe('Glazed pot',(0,0,0),[(a*rad,h*rad) for a,h in pr],clay if shape==1 else blue,n=52,parent=g1,warp=lambda x,y,z,t,j:(x*(1+.009*sin(3*t+seed)),y,z+.0008*sin(5*t+seed)))
    cylinder('Earth',(0,0,1.12*rad),.858*rad if shape==1 else .751*rad,.041*rad,sand,g1)
    shrub(g1,(0,0,1.129*rad),rad*plant*2.929,seed,blossom=blossom,wind=wind)
def shutters(g,x,z,w,h,left=True,style='blue',slant=.122,depth=.07):
    sign=-1 if left else 1
    p=group('Folding shutters',(x,-.13,z),(0,0,-sign*slant),g)
    c,d=('44817C','547F78') if style=='blue' else ('9A4A38','9E4631')
    hx=finish('Stripped shutter paint',PEEL,c,False,.227,2.54,.157)
    vx=finish('Old shutter paint',PEEL,d,True,.257,2.41,.136)
    ed=finish('Shutter stiles',WOOD,'6D4932',True,.251,2.,.16)
    dark=pbr('Age-blackened hinge','241F1E',.36,.42)
    for j in [0,1]:
        a=.042 if j==0 else w-.042
        block('Vertical rail',(sign*a,0,0),(.081,depth,h),vx,.0037,p)
        block('Inner lip',(sign*(a+(.038 if j==0 else -.038)),-depth/2,.0),(.016,.021,h),hx,.002,p)
        block('Cross rail',(sign*w/2,0,(j-.5)*(h-.077)),(w-.15,depth,.076),hx,.0041,p)
        block('Hinge strap',(sign*.084,-.038,(.5-j)*h*.82),(.141,.014,.039),dark,.002,p)
        cylinder('Hinge pin',(.0,-.05,(.5-j)*h*.82),.012,.13,dark,p,n=14)
    block('Centre rail',(sign*w/2,0,-.076),(w-.15,depth,.085),hx,.0032,p)
    for zlo,zhi in [(-h*.5+.084,-.112),(-.038,h*.5-.083)]:
        n=round((zhi-zlo)/.041)
        for i in range(n):
            t=(i+.5)/n
            block('Louvre',(sign*w/2,0,mix(zlo,zhi,t)),(w-.153,.012,.068),hx,.0012,p,(.537+.013*sin(i*4.76),0,0))
    return p

