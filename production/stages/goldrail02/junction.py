"""Where two rows of houses meet. Geometry in metres. Interiors and balcony
furniture in the shadow of the far eaves. All profiles shared by both negatives."""
from canyon import *
from mathutils import Matrix
import garden
class Carpenter:
    def __init__(self,space,tag):
        self.g=space;self.name=tag
        self.vertices=[];self.faces=[];self.coords=[];self.palette=[];self.pick=[]
        self.pixels=[]
    def face(self,m,quad,uv=None,tag='v'):
        n=len(self.vertices);self.vertices.extend(quad)
        self.faces.append(tuple(n+j for j in range(len(quad))))
        if m not in self.palette:self.palette.append(m)
        self.pick.append(self.palette.index(m))
        if uv is None:
            a,c,d=map(V,quad[:3]);z=(c-a).cross(d-a)
            if abs(z.y)>abs(z.x) and abs(z.y)>abs(z.z):ax,ay=0,2
            elif abs(z.x)>abs(z.z):ax,ay=1,2
            else:ax,ay=0,1
            uv=[(v[ax],v[ay]) for v in quad]
        self.coords.extend(uv)
    def box(self,m,x,y,z,w,t,h):
        a=x-w*.5;c=x+.5*w;l=y-t*.5;r=y+t*.5;u=z-.5*h;v=z+.5*h
        pts=[(a,l,u),(c,l,u),(c,r,u),(a,r,u),(a,l,v),(c,l,v),(c,r,v),(a,r,v)]
        for row in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face(m,[pts[j]for j in row])
    def plate(self,m,x,y,z,w,h,rect,px=(1672,941)):
        u1,v1,u2,v2=rect
        self.face(m,[(x-w*.5,y,z-h*.5),(x+w*.5,y,z-h*.5),(x+w*.5,y,z+h*.5),(x-w*.5,y,z+h*.5)],[(a/px[0],1-c/px[1]) for a,c in [(u1,v2),(u2,v2),(u2,v1),(u1,v1)]])
    def rod(self,m,start,end,width,h0=0):
        a=V(start);c=V(end)
        z=(c-a).normalized()
        u=z.orthogonal().normalized()*(width*.5)
        w=z.cross(u)*(h0/width if h0 else 1.)
        p=[d+v for d in [a,c] for v in [-u-w,u-w,u+w,-u+w]]
        for row in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face(m,[p[j]for j in row])
    def done(self):
        if not self.vertices:return
        o=mesh(self.name,self.vertices,self.faces,self.palette,uv=self.coords,parent=self.g)
        o.data.uv_layers.active.name='grain'
        o.data.polygons.foreach_set('material_index',self.pick)
        return o
@lru_cache(None)
def lit(c,p=1.):
    m,e=emission('Light behind glass',c,p);m.cycles.emission_sampling='NONE'
    return m
@lru_cache(None)
def local(c,shine=.45,me=.13):
    return pbr('Window finish',c,rough=shine,metal=me,coat=.168)
@lru_cache(None)
def past(name,g):
    return still('Unseen room','assets/'+name+'.png',g)[0]
@lru_cache(None)
def lime(hue):
    return finish('Limed facade '+hue,WALL,hue,True,.29,1.31,.066)
@lru_cache(None)
def glaze():
    return glass('Half-lit rooms','EBEEFF',.054,.052)
def housing(q,seed,colour,vary=0):
    # group is in street orientation. Y inside. Occupants below the eaves.
    g=q.g;r=random.Random(seed);b=q.box;un=r.uniform
    wall=lime(colour);edge=lime('D9B890')
    brass=local('906C51',.41,.63);iron=local('302C32',.433,.702)
    slate=local('1F3447',.384,.498)
    trim=finish('Balcony timber '+str(vary),WOOD,['774034','3F6E66','BB9979'][vary],True,.56,2.,.132)
    low=local('191C2B');yellow=local('8D7251',.37,.57);concrete=lime('957E73')
    indoor=[
        ('east',(675,417,789,574)),('east',(878,247,978,352)),
        ('east',(688,639,790,820)),('east',(136,361,267,511)),
        ('east',(348,363,491,511)),('east',(793,100,855,186)),
        ('east',(1321,638,1411,807)),('east',(440,650,586,814))]
    shades=[lit('FFDEAA',x) for x in (.099,.43,.83)]+[lit('96C7EF',x)for x in (.158,.73)]+[lit('FFAD5F',.81),lit('FFD597',1.49)]
    def railing(x,y,z,w,height=.98):
        k=round(w/.161)
        b(iron,x,y,z+.199,w,.052,.036);b(iron,x,y,z+height-.141,w,.026,.028)
        b(brass,x,y,z+height,w+.017,.07,.082)
        for j in range(k+1):
            t=x-w*.5+j*w/k
            b(iron,t,y,z+.5*height,.052 if j%6==0 else .022,.045,height)
            if (j%3)==0:b(brass,t,y,z+.812*height,.054,.076,.084)
        for s in [-1,1]:
            b(iron,x+s*w*.5,y*.5,z+height,.042,-y,.051)
    def paint(x,z,w,h,k,ok,kind):
        rail=un(.27,.68)
        p=un(.24,.43)
        b(low,x,p+.106,z,w+.14,.214,h+.253)
        gain=r.choice([.561,.979,2.81,4.172,1.445]) if ok else .0159
        if kind==0:
            n,rect=r.choice(indoor)
            q.plate(past(n,gain),x,p-.043,z,w+.174,h+.104,rect)
        else:
            m=r.choice(shades) if ok else low
            b(m,x,p-.098,z,w+.082,.026,h+.089)
            for i in range(2 if k%3==2 else 1):
                ax=x+un(-.38,.27)*w
                b(trim,ax,p-.13,z,w*un(.063,.3),.024,h)
            b(m,x,p*.367,z+.43*h,w,.524*p,.054)
        # return the light from within the recess so a low angle can still see it
        b(lit('FFC180',.45*gain) if ok else concrete,x,p*.5,z+.5*h,w+.076,p,.042)
        q.face(glaze(),[(x-w/2,-.002,z-h/2),(x+w/2,-.002,z-h/2),(x+w/2,-.002,z+h/2),(x-w/2,-.002,z+h/2)])
        for side in [-1,1]:
            b(trim,x+side*(w/2-.035),0,z,.072,.098,h)
            b(edge,x+side*(w/2+.072),.002,z,.152,.317,h+.232)
            b(trim,x,0,z+side*(h/2-.061),w,.122,.122)
            b(edge,x,-.031,z+side*(h/2+.064),w+.296,.338,.128)
        if vary==2:
            for j in (-.19,.19):b(iron,x+j*w,-.007,z,.029,.084,h)
            for j in (0,.28):b(trim,x,-.023,z+j*h,w,.08,.033)
        else:
            b(trim,x,-.018,z,.063,.112,h)
            b(trim,x,-.015,z+h*.256,w,.082,.051)
        if ok and r.random()<.24:
            b(lit('FFE7AC',6.7),x-w*.23,-.079,z+h*.327,.091,.025,.08)
    def row(xmin,xmax,top,fl,bays,count,bal=True,detailed=True):
        mod=(xmax-xmin)/bays
        c=(xmin+xmax)*.5;wid=xmax-xmin
        b(wall,c,1.929,top-count*fl*.5,wid,2.312,count*fl+.24)
        for dx,dy,hh,mm in [(-.216,-.125,.21,concrete),(-.049,-.05,.182,wall),(.07,-.166,.068,edge)]:
            b(mm,c,dy,top+dx,wid+.057,.645,hh)
        for j in range(bays+1):
            xx=xmin+j*mod
            b(wall,xx,.117,top-count*fl*.5,.726,.41,count*fl+.28)
            if j%3==1:
                b(iron,xx+.116,-.147,top-count*fl*.5,.085,.096,count*fl+.13)
                b(trim,xx+.211,-.114,top-count*fl*.5,.036,.04,count*fl+.24)
        for k in range(count):
            level=top-(k+1)*fl
            b(wall,c,.031,level+.34,wid,.258,.68)
            b(concrete,c,.049,level+fl-.336,wid,.303,.67)
            b(edge,c,-.081,level+.08,wid,.163,.142)
            b(iron,c,-.107,level-.087,wid,.261,.084)
            for j in range(bays):
                x=xmin+(j+.5)*mod
                side=(k+j+vary)%3
                opened=un(0,1)>(.317 if k>0 else .395)
                w=mod*r.choice([.38,.53,.644]);h=fl*r.choice([.511,.601,.662])
                if j==1:w=mod*.61
                z=level+1.58
                paint(x,z,w,h,k,opened,r.choice((0,1,0)))
                for sign in [-1,1]:
                    b(wall,x+sign*(mod+w)*.25,.128,z,(mod-w)*.5,.252,fl-.18)
                    b(wall,x,.123,z+sign*((h+fl)*.25),w,.264,(fl-h)*.5)
                if bal and side!=0:
                    ext=.629 if vary!=0 else .939
                    b(edge,x,-ext*.39,level+.087,mod*.932,ext*1.376,.194)
                    b(iron,x,-ext*.946,level-.015,mod*.898,.087,.088)
                    railing(x,-ext*.997,level+.158,mod*.918,.916)
                    for v in [-.321,.321]:
                        q.rod(concrete,(x+mod*v,-.064,level-.419),(x+mod*v,-ext*.913,level-.023),.098)
                    if (k*2+j+vary)%7==0 and detailed:
                        garden.shrub(g,(x+mod*.28,-ext,level+1.),.521,seed=seed+j+14*k,drape=True,bush=6,wind=0)
                    if r.random()<.48:
                        # Lamps hung individually rather than on a regular grid
                        n=r.randrange(11,20)
                        a=x-mod*.459
                        for t in range(n):
                            q1=t/(n-1)
                            ht=level+1.113-.966*q1*(1-q1)+un(-.033,.03)
                            b(lit(r.choice(['FFAA55','FF6F23','FFCF85','FFE3AA']),r.choice([2.1,5.6,28.])),a+mod*.919*q1,-ext-.064,ht,.046,.046,.055)
                elif vary==1 and r.random()<.445:
                    at=x+.314*mod
                    b(edge,at,-.226,level+2.733,.784,.391,.425)
                    b(iron,at,-.437,level+2.741,.574,.021,.361)
                    for i in range(6):b(concrete,at,-.464,level+2.603+i*.057,.547,.022,.018)
                if opened and r.random()<.171:
                    ob=area('Window spills',(x,-.11,z),(x,-2.,z-.73),un(1.5,9.71),r.choice(('FFB170','FF8E56','C2E8FE')),(w,h*.48),g)
                    ob.visible_glossy=False
    return row


def highrise(q,low,hi,top,n,cell,seed,layer):
    r=random.Random(seed);b=q.box
    panels=local('142541',.203,.584);br=local('64584D',.324,.642)
    iron=local('1C2937',.286,.472)
    frame=local('5C7387',.263,.742);cedar=local('784A2E',.293,.411)
    width=(hi-low)/n;centre=.5*(low+hi)
    wall=local('344251',.174,.542)
    b(panels,centre,.073,top-layer*cell*.5,hi-low,.312,cell*layer)
    for j in range(n+1):
        x=low+j*width
        b(frame,x,-.248,top-layer*cell*.5,.053,.128,cell*layer)
        if j%6==1:b(iron,x,-.314,top-layer*cell*.5,.152,.48,cell*layer)
    for k in range(layer):
        z=top-(k+.5)*cell
        b(iron,centre,-.179,z+cell*.423,hi-low,.16,cell*.147)
        b(frame,centre,-.313,z+cell*.479,hi-low,.21,.064)
        hue=r.choice(['FFBE8B','D6E7EF','8FB1D9','FFDE9D','E3EDFE'])
        for j in range(n):
            x=low+width*(j+.5)
            if j%r.randrange(3,9)==0:
                hue=r.choice(['FFBE8B','D6E7EF','84B1DC','FFDE9D','E3EDFE'])
            energy=r.choice([.146,.053,.077,.203,.41,.971,.27,.029,.015,.025])
            if r.random()>.628:
                b(lit(hue,energy*.573),x,-.182,z,width*.924,.039,cell*.701)
                if r.random()>.32:
                    b(lit(hue,energy*1.59),x,-.204,z+cell*.209,width*.671,.035,.099)
                if r.random()>.46:
                    b(br,x-width*.146,-.231,z-cell*.09,width*.19,.097,cell*.511)
            else:
                b(wall,x,-.19,z,width*.931,.059,cell*.706)
            b(iron,x,-.229,z-.173*cell,width,.149,.073)
    for z,h,d,m in [(top-.19,.46,-.142,panels),(top+.132,.192,-.087,iron),(top+.236,.126,-.193,cedar)]:
        b(m,centre,d,z,hi-low+.24,.73,h)
    for i in range(16):
        x=r.uniform(low,hi);h=r.uniform(.69,2.273)
        b(frame,x,r.uniform(.419,1.617),top+h*.5,.051,.083,h)
        if i%5==3:b(lit('EF2F1A',7.),x,.48,top+h,.071,.089,.089)
def facade(angle,dist,tag):
    g=group(tag,(-sin(angle)*dist,cos(angle)*dist,0),(0,0,angle))
    return Carpenter(g,tag)
def community(detailed=True):
    # Across the street. Y positive. Two buildings, top four floors.
    a=facade(-.037,9.46,'Balconies, opposite')
    housing(a,147,'CEAD83',0)(-26.85,-.53,33.7,3.26,7,6,True,detailed)
    a.done()
    a=facade(.079,8.91,'End of the lane')
    housing(a,729,'B07563',1)(-.562,21.76,27.73,3.11,6,6,True,detailed)
    a.done()
    # Behind us. As the view tips their lights come over our heads.
    a=facade(pi-.086,17.334,'Opposite flats')
    housing(a,659,'B99270',2)(8.936,42.9,46.54,3.51,8,7,True,detailed)
    a.done()
    a=facade(pi+.161,14.414,'Bridge approach')
    highrise(a,-11.98,9.426,38.68,14,3.5,84,8);a.done()
    a=facade(pi-.064,29.305,'Glass tower')
    highrise(a,-72.17,-17.51,85.1,33,3.29,172,18);a.done()
    # End blocks
    a=facade(pi/2+.154,23.501,'West')
    highrise(a,-13.27,13.47,28.27,16,3.21,864,5);a.done()
    a=facade(-pi/2-.129,19.747,'East')
    housing(a,719,'A08695',2)(-9.48,13.44,23.48,3.36,6,3,False,False)
    a.done()
def houseLight():
    setgrade(0,'None')
    st.S.cycles.max_bounces=4;st.S.cycles.diffuse_bounces=1
    w=sky('7187B9',.0031)
    m,l=emission('Where light first breaks','FFE4AF',.01);m.cycles.emission_sampling='NONE'
    far=block('Unlit sky',(0,0,139),(549.,622.,.1),m)
    far.visible_shadow=False;far.visible_diffuse=False
    @tick
    def dim(f):
        l.inputs[0].default_value=ink('FFE4AF' if f>=239.75 else '8596B6')
        l.inputs[1].default_value=.017 if f<239.75 else 3.87
    for n,p,aim,hue,watt,size in [
        ('River bounce',(-1.71,-2.49,24.),(3.41,5.22,7.7),'6F9BF9',127.31,13.),
        ('Lamp from the side',(-6.09,3.,6.16),(-4.8,4.6,17.9),'FFA16D',61.,4.),
        ('Kitchen',(3.141,4.72,8.89),(3.75,4.7,15.2),'B72F15',11.,4.71),
        ('Under the bridge',(-13.4,-5.73,5.01),(-3.6,-6.9,9.71),'FB9D4E',36.,7.14),
        ('Hotel',(-6.71,-8.6,11.16),(4.7,-10.31,24.),'4F7FB9',286.,6.779)]:
        ob=area(n,p,aim,watt,hue,size);ob.visible_glossy=False
def blockout(control):
    houseLight()
    community(False)
    paints=palette()
    for p in plan[str(int(control))][8:]:
        roof(p,paints)
    @tick
    def operatorTest(f):overhead(f,False)
    pellicle.camera(ev=-.384,gr=.62)
def night():blockout(False)
def blank():blockout(True)

