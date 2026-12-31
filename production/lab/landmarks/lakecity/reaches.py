"""99c. Separate Dubai waterfront light and section study for Voyager.

district07b checks the worker request and GPU before importing Blender.
The district is the only collection built here. Metres east, north and up.
See Reaches.md for evidence, credit, scope and uncertain construction.
"""
from lakecity import district07b as src
from math import sin, cos, floor
from random import Random

# The camera survey uses these as well as build().
SP, CREDIT, CAM = src.SP, src.CREDIT, src.CAM
read_map, centre, cycle, dot, ring = src.read_map, src.centre, src.cycle, src.dot, src.ring
unit, lerp, xyz = src.unit, src.lerp, src.xyz
along, stations, frontage = src.along, src.retail_stations, src.frontage

# Independent fittings and surface finishes, reused across the built meshes.
# All brightness values are before the single global city exposure control.
def finishes(d):
    def tint(name, source, power, colour):
        mat=d.mat[source].copy()
        mat.name="Dubai · "+name
        bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        port=bs.inputs.get("Emission Color")
        if port is None:
            port=bs.inputs["Emission"]
        port.default_value=(*colour,1.)
        bs.inputs["Emission Strength"].default_value=power*src.GAIN
        # Tiny visible lenses with separately modelled lights. Avoid sampling
        # them as additional area lights with the same effective aperture.
        if hasattr(mat,"cycles") and hasattr(mat.cycles,"emission_sampling"):
            mat.cycles.emission_sampling="NONE"
        d.mat[name]=mat
    for i,power in enumerate((.024,.089,.275,.629,1.42,3.52,6.74)):
        tint("rib "+str(i),"gilded frame",power,(1.,.57+.031*i,.19+.043*i))
    for i,power in enumerate((.38,1.31,2.91,4.72,7.19,10.81)):
        tint("edge "+str(i),"terrace cove",power,(.853+.026*i,.89+.019*i,1.))
    for key,material,power,rgb in (
        ("recess lining","retail silk",.48,(1.,.612,.282)),
        ("smoked recess","retail oak",.103,(1.,.484,.116)),
        ("plum silk","retail plum",.433,(.865,.149,.087)),
        ("copper silk","bronze frame",.75,(1.,.527,.163)),
        ("jade silk","retail green",.49,(.061,.495,.71)),
        ("quay tile","old pier",.069,(1.,.726,.433)),
        ("limestone return","wadi grain",.086,(1.,.683,.244)),
        ("buttermilk","slate window",3.16,(1.,.705,.299)),
        ("pearl wash","retail pearl",1.22,(1.,.843,.651)),
        ("cool wash","retail ivory",2.78,(.761,.937,1.)),
        ("mauve glass","retail cobalt",2.35,(.612,.298,.756)),
        ("mint glass","retail green",3.16,(.305,1.,.914)),
        ("mercury","white lens",52.3,(.756,.901,1.)),
        ("sunburst","opal lens",43.4,(1.,.859,.519)),
        ("hot amber","apricot lens",27.7,(1.,.538,.117)),
        ("ice","peacock lens",37.9,(.186,.781,1.)),
        ("pressed brass","brass",.081,(1.,.559,.217)),
        ("pale crown","ivory",9.13,(1.,.912,.803)),
        ("night gold","crown brass",4.74,(1.,.704,.319)),
        ("distant rib","fin tip",.74,(1.,.698,.447)),
        ("distant rib low","fin tip",.203,(1.,.673,.378)),
        ("blue soffit","slate window",.61,(.502,.817,1.)),
        ("violet soffit","violet opal",2.56,(.706,.526,1.)),
    ):
        tint(key,material,power,rgb)


class ShopFront(src.Batch):
    """Address the built-in lighting by projection onto the actual facade."""
    def __init__(self,d,title):
        super().__init__(d,title)
        P=frontage(ring(d.w[47515677]),262-44j,324-122j)
        self.start=P[0]
        self.axis=unit(P[-1]-P[0])
        self.tops=[dot(p-P[0],self.axis) for p in stations(P,
            (0,.163,.237,.311,.385,.459,.533,.607,.773,.851,.928,1.))]
        self.bottoms=[dot(p-P[0],self.axis) for p in stations(P,
            (0,.073,.142,.209,.278,.347,.417,.487,.557,.621,.688,.753,.817,.88,.94,1.))]

    def circuit(self,p,z):
        s=dot(p-self.start,self.axis)
        marks=self.tops if z>16.12 else self.bottoms
        return next((j for j,k in enumerate(marks[1:]) if s<k),len(marks)-2)

    def face(self,key,*v):
        if key in ("gilded frame","lit recess","rib uplight","rib glint",
                   "shop filament","gold reveal","terrace lip","terrace cove"):
            x=sum(p[0] for p in v)/len(v)
            y=sum(p[1] for p in v)/len(v)
            z=sum(p[2] for p in v)/len(v)
            if key in ("terrace lip","terrace cove"):
                # Retain the white wave across the bend. A section in the
                # shadow of the returns has a deeper rebate and softer light.
                k=min(range(6),key=lambda i:abs((5.6,11.,16.3,21.3,26.1,30.6)[i]-z))
                f=sin(.118*x+.034*y+1.38*k)+.57*cos(.27*x-.148*y+.95*k)
                g=(3,4,2,3,4,3)[k]
                if f<-.83:
                    g-=2
                elif f<-.2:
                    g-=1
                elif f>1.11:
                    g+=1
                if x>231 and k==0:
                    g=max(1,g-1)
                key="edge "+str(g)
            elif x>254.:
                k=self.circuit(complex(x,y),z)
                if z>16.12:
                    g=(1,4,2,1,4,5,3,1,3,4,1)[k]
                elif z>6.12:
                    g=(2,1,4,2,3,5,3,4,1,2,3,1,2,4,2)[k]
                else:
                    g=(2,4,3,0,1,3,1,2,4,1,0,2,3,1,2)[k]
                if key=="gilded frame":
                    if z<6.12 and z>5.50:
                        g=max(0,g-2)
                    key="rib "+str(g)
                elif key=="rib glint":
                    key="pressed brass"
                elif key=="lit recess":
                    key="rib "+str(min(2,max(0,g-2)))
                elif key=="rib uplight":
                    key="rib 3" if z>24 else "rib 1"
                elif key=="gold reveal":
                    key="rib 2"
                elif z>16.12 and k in (0,7):
                    key="rib 5" if z>25. else "rib 2"
        super().face(key,*v)


class RoomLight(src.Batch):
    """Additional interior lintels only inside actual lit rooms of district07b."""
    def __init__(self,d,title):
        super().__init__(d,title)
        self.club=title.startswith("Burj Khalifa · The Offices")
        self.hotel=title.startswith("Kempinski The Boulevard")
        self.primo=title.startswith("Il Primo")
        self.forte=title.startswith("Forte")
        self.sky=title.startswith("Address Sky View")
        self.dense=title.startswith(("Address Residences","Burj Vista","Grande","Boulevard Plaza"))
        self.sparse=title.startswith(("Opera Grand","Kempinski Central"))
        self.rng=Random(31547+sum(ord(c)*(j+3) for j,c in enumerate(title)))
        self.layers={}

    def line(self,p,q,z,h,key):
        W,H=abs(q-p),h-z
        if key in ("fin tip","hotel seam") and self.hotel and H>45.:
            # The metal blades and crossed bands stay in place. Separate
            # the weaker channels below the occupied crown from its lights.
            i=floor((p.real+.28*p.imag)*.4)
            key=("distant rib","distant rib low","rib 4","distant rib",
                 "rib 5","distant rib low","rib 4")[i%7]
        if key=="incandescent" and self.primo and H>100.:
            key="rib 5" if p.imag%17.<11. else "rib 4"
        if self.forte and key=="incandescent" and W>4.:
            key="rib 5"
        if self.sky and key=="violet opal":
            key="violet soffit"
        if self.sky and key=="pool white" and z>144.:
            key="edge 4"
        if self.primo and key in ("flax3","flax4") and z>=341. and H>7.:
            key="pale crown" if key=="flax4" else "edge 4"
        if key in ("warm glass","tower pane") and .55<W<4.5 and 1.02<H<5.9:
            # Luminaires lie inside, behind the existing glass and ahead
            # of some blinds. Switch by shared room group, then by fixture.
            rng=self.rng
            floor_id=(round(h*2.),floor((p.real+.31*p.imag)/28.))
            if floor_id not in self.layers:
                self.layers[floor_id]=rng.random()
            phase=self.layers[floor_id]
            fraction=(.77 if self.club else .53 if self.dense else
                      .245 if self.primo else .23 if self.hotel else
                      .20 if self.sparse else .384)
            if phase<.142:
                fraction*=.04
            elif phase>.84:
                fraction*=1.69
            if rng.random()<fraction:
                u=unit(q-p)
                n=-1j*u
                c=lerp(p,q,rng.uniform(.39,.61))-n*rng.uniform(.262,.481)
                w=W*rng.uniform(.12,.379)
                hi=h-H*rng.uniform(.099,.28)
                depth=H*rng.uniform(.068,.171)
                tint=("flax" if rng.random()<.73 else "honey") if key=="warm glass" else rng.choice(("sky","opal","opal"))
                grade=rng.choices((2,3,4,5,6),(.21,.32,.29,.15,.03))[0]
                if self.club:
                    grade=min(6,grade+1)
                super().line(c-u*w,c+u*w,hi-depth,hi,tint+str(grade))
                if self.club or (self.dense and grade>=4):
                    # Short illuminated reveal down one jamb.
                    a=c-u*w
                    super().line(a,a+n*.18,z+.22*H,hi-depth,tint+str(max(1,grade-2)))
        super().line(p,q,z,h,key)

    def face(self,key,*v):
        if self.forte and key=="incandescent":
            key="rib 5"
        elif self.hotel and key=="crown brass":
            key="night gold"
        elif self.hotel and key=="rib inset":
            key="rib 5"
        elif self.primo and key=="flax4" and any(abs(v[0][2]-h)<.33 for h in (216.92,312.92,327.92)):
            key="rib 3"
        elif self.sky and key=="pool white" and v[0][2]>192.:
            key="edge 4"
        super().face(key,*v)


class District(src.District):
    def batch(self,title):
        if title.startswith("Dubai Mall · lake"):
            return ShopFront(self,title)
        if title.startswith(("Kempinski","Address ","Boulevard Plaza","Forte","Il Primo",
                             "Burj Vista","Opera Grand","Grande","Burj Khalifa · The Offices")):
            return RoomLight(self,title)
        return super().batch(title)


def showcase(b,c,u,z,h,w,finish,white,sign=1):
    """A real cabinet behind the glazing, with return, shelf and louvred head."""
    n=-1j*u
    a,r=c-u*w*.5,c+u*w*.5
    b.bar(a-n*.184,r-n*.184,z,h,.263,"black steel")
    b.bar(a+u*.067,r-u*.067,z+.067,h-.074,.124,finish)
    for p in (a,r):
        b.bar(p-n*.307,p+n*.451,z,h,.069,"pressed brass")
    b.bar(a+n*.081,r+n*.081,z,z+.154,.719,"retail pearl")
    b.bar(a+n*.093,r+n*.093,h-.12,h,.728,"black steel")
    b.line(a+n*.447,r+n*.447,z+.15,h-.118,"arcade glazing")
    b.bar(a+n*.4+u*.078,r+n*.4-u*.073,h-.205,h-.122,.056,white)
    for i in range(1,4):
        low=z+(h-z)*(.17+i*.136)
        x=c+u*w*(i-2)*(.206*sign)
        b.post(x+n*.24,z+.154,low,w*.054,"retail ivory",8,w*.085)
        b.post(x+n*.24,low,low+w*.226,w*.082,"washed brass",9,w*.051)
    b.bar(a+n*.477,r+n*.477,z+.248,z+.274,.057,"brushed chrome")


def older_wing(d,P):
    """Original wing and its deep return cases. The commercial relief stays blank."""
    path=frontage(P,262-44j,324-122j)
    low=stations(path,(0,.073,.142,.209,.278,.347,.417,.487,.557,
                       .621,.688,.753,.817,.88,.94,1.))
    high=stations(path,(0,.163,.237,.311,.385,.459,.533,.607,.773,.851,.928,1.))
    b=d.batch("Older wing · metallic reliefs behind dark and illuminated glass")
    # The six bays between the fluted sections form a group, with cladding
    # visible beyond the gold trim. Aperture starts slightly behind the art.
    for i,(a,q) in enumerate(zip(high,high[1:])):
        u=unit(q-a)
        n=-1j*u
        if i in (0,7):
            # A true shadow gap above long fluted metal. One angled source
            # at the top of alternating recesses. The returns stay quite dark.
            for m in (0,1,3,4,6,7,8,10):
                c=lerp(a,q,(m+.231)/12.)+n*.847
                b.bar(c-u*.113,c+u*.113,25.681,25.78,.224,"rib 5")
                if m in (1,4,7):
                    src.shop_spot(b,c,25.527,c-n*.79-u*.12,21.55,
                                  124.+8.*m,(1.,.573,.143),36.,.076)
            b.bar(a+n*1.092,q+n*1.092,25.956,26.342,.533,"dark slab")
            continue
        p=a+u*1.14
        r=q-u*1.14
        finish=("smoked recess","plum silk","jade silk","retail shadow",
                "copper silk","plum silk","recess lining","smoked recess",
                "retail shadow","plum silk","jade silk")[i]
        b.bar(p-n*.383,r-n*.383,17.05,25.44,.044,finish)
        b.bar(p+n*.322,r+n*.322,17.11,17.23,.169,"pressed brass")
        if i in (1,2,5,6,9):
            side=p+u*.238 if i%2 else r-u*.238
            x=side+n*.275
            b.post(x,17.42,23.86,.051,"rib 3",7)
            b.bar(p+u*.205+n*.186,r-u*.243+n*.186,25.091,25.172,.287,
                  "rib 4" if i%3 else "edge 3")
            src.shop_spot(b,x,24.851,lerp(p,r,.49)-n*.25,19.414,
                          175.+31.*(i%3),(.727,.822,1.) if i==2 else (1.,.718,.376),43.,.121)
    for j,(a,q) in enumerate(zip(low,low[1:])):
        u=unit(q-a)
        n=-1j*u
        w=abs(q-a)
        mid=lerp(a,q,.5)
        # Deep blank return faces. Different depths, light and hanging
        # glass at each shop interrupt the rhythm of the free-standing piers.
        for f,z in enumerate((.145,6.21)):
            if f and j in (5,6,7):
                continue
            style=((1,0,2,1,3,0,2,3,1,3,0,2,0,3,1),
                   (3,2,0,3,2,0,2,3,2,1,3,2,0,1,3))[f][j]
            reach=(.46,-.26,1.27,.12)[style]
            cold=(j,f) in ((0,1),(2,0),(7,0),(8,1),(9,0),(11,1),(13,0))
            finish,lens=(("cool wash","mercury") if cold else ("recess lining","hot amber"))
            if not style or (j,f) in ((1,1),(3,1),(8,0),(6,0),(13,1)):
                # A partly closed grille is recessed from the glazing.
                # Rotate blades one by one around a vertical axis.
                for k in range(10):
                    p=lerp(a,q,.065+k*.047)+n*(reach-.358)
                    b.bar(p,p+.12*n+u*.206,z+.244,z+4.206,.061,
                          "dark slab" if k%4 else "bronze frame")
                continue
            place=lerp(a,q,.239 if (j+f)%2 else .718)
            pos=place+n*(reach-.696)
            showcase(b,pos,u,z+.305,z+3.317,min(w*.231,1.477),finish,lens,
                     -1 if j%3 else 1)
            if (j,f) in ((0,0),(2,0),(4,0),(7,0),(9,0),(11,0),(0,1),(4,1),(8,1)):
                # Bright cheek of the door at the leading end of a shop.
                start=lerp(a,q,.094)+n*(reach+.121)
                end=start+n*(1.41 if style==2 else 2.184)
                b.bar(start,end,z+.278,z+4.165,.111,"black steel")
                b.bar(start+u*.081,end+u*.081,z+.557,z+3.796,.039,finish)
                b.bar(start+u*.127,end+u*.127,z+3.297,z+3.519,.07,lens)
                b.bar(end+u*.127,end+u*.239,z+.881,z+3.526,.089,"rib 4")
                col=(.597,.892,1.) if cold else (1.,.662,.288)
                src.fitting(b,mid+n*(reach+.97),z+4.143,u,
                            pos+n*.401,z+1.02,1.831,.318,329.,col,
                            "white lens" if cold else "opal lens","Showcase",104.)
            if not f and j in (0,2,3,7,9,11):
                # A slightly pitched canopy in front of the old transom,
                # showing different soffit, front lip, glass and support.
                c=mid+n*(4.37 if j%2 else 4.12)
                sw=w*(.424 if j%3 else .483)
                p,q0=c-u*sw,c+u*sw
                v=n*1.766
                b.face("shopfront",xyz(p,5.19),xyz(q0,5.19),
                       xyz(q0+v,4.951),xyz(p+v,4.951))
                b.bar(p+v,q0+v,4.764,4.97,.15,"bronze frame")
                b.bar(p+v+n*.049,q0+v+n*.049,4.681,4.77,.238,"black steel")
                for t in (.08,.45,.929):
                    loc=lerp(p,q0,t)
                    b.post(loc+v,4.916,5.752,.036,"nickel",7,.036,loc-n*.321)
                point=lerp(p,q0,.734 if j%3 else .347)+v
                b.bar(point-u*.487+n*.163,point+u*.487+n*.163,4.767,4.909,.058,
                      "ice" if cold else "sunburst")
                src.shop_spot(b,point,4.617,point+n*.954,.13,
                              267.+42.*(j%3),(.53,.872,1.) if cold else (1.,.733,.361),68.,.148)
        # First-floor break between the two independent runs of cases.
        if j in (0,2,3,4,8,9,11):
            c=mid+n*2.42
            b.bar(c-u*w*.422,c+u*w*.422,15.701,15.77,.244,"blackened")
            loc=c+u*w*(.019 if j%2 else -.152)
            b.bar(loc-u*.971,loc+u*.773,15.57,15.702,.394,
                  "edge 3" if j in (3,9) else "rib 4")
            b.bar(c-u*.551,c+u*.551,12.18,13.214,.588,"retail oak")
            b.bar(c-u*.591,c+u*.591,13.19,13.48,.672,"retail pearl")
            for k in range(3):
                b.post(c+(k-1)*u*.411,13.476,13.847,.092,"cafe amber",8)
        elif j in (5,6,7):
            p=mid+n*3.262
            b.bar(p-u*w*.32,p+u*w*.32,7.14,14.961,.028,
                  ("copper silk","smoked recess","plum silk")[j-5])
    b.finish()


def display(d,P):
    """A cool two-storey glazed return at the junction of the two wings."""
    path=frontage(P,224-37j,259-54j)
    u=unit(path[-1]-path[0])
    n=-1j*u
    depth=max(dot(p-path[0],n) for p in path)+1.58
    a=path[0]+u*1.93+n*(depth+.74)
    q=path[-1]-u*1.93+n*(depth+.74)
    b=d.batch("Inside bend · staggered ceilings, displays and central void")
    for i in (1,2,3,4,6,7,8,10,11,12):
        c=lerp(a,q,(i+.5)/14)
        for j,z in enumerate((14.86,19.29)):
            if j and i in (3,4,6,10):
                continue
            h=(18.85,24.76)[j]
            L=(1.07,.81,1.24,.89)[i%4]
            v=c-n*(1.112 if j==0 else 1.61)
            if j or i in (1,6,7,10):
                b.bar(v-u*L,v+u*L,h-.49,h-.07,.643,"black steel")
                b.bar(v-u*L*.869+n*.331,v+u*L*.814+n*.331,h-.452,h-.183,.048,
                      ("sunburst" if i%3 else "buttermilk") if j else
                      ("mercury" if i in (6,7) else "cool wash"))
            if i in (2,3,7,10,11):
                p=c-n*3.46
                b.bar(p-u*.612,p+u*.612,z-.093,h-.57,.141,
                      "recess lining" if j else "blue soffit")
                for k in (0,1,2):
                    y=z+1.211+.613*k
                    b.bar(p+n*.425-u*.606,p+n*.425+u*.606,y,y+.09,.757,"retail ivory")
                    b.post(p+n*.703,y+.081,y+.432,.131,"brass" if j else "silver",10,.098)
            if not j and i in (1,2,4,7,8,11,12):
                b.post(c-n*.653,14.79,18.109,.085,"cool wash",8)
                b.post(c-n*.653,18.092,18.495,.061,"mercury",8)
            if i in (2,7,8,11):
                src.fitting(b,c-n*1.822,h-.531,u,c-n*3.26,z+.493,
                            1.222,.26,291. if j else 518.,
                            (1.,.808,.528) if j else (.491,.779,1.),
                            "opal lens" if j else "white lens","Corner window",112.)
    b.finish()


def dining(d,P):
    """Occupied pockets towards the outer parts of the six curved floors."""
    main=frontage(P,120-43j,224-37j)
    side=frontage(P,224-37j,259-54j)
    soft=src.eased(main)
    full=src.eased(main+side[1:])
    extend=src.run_length(full)-src.run_length(soft)
    heights=(.12,5.92,11.36,16.58,21.61,26.45,30.96)
    reaches=((7.45,8.57,8.12,6.96,7.07),(6.34,7.47,6.28,5.30,5.95),
             (5.38,6.72,5.25,4.53,5.13),(5.14,6.34,5.56,4.81,5.34),
             (4.86,5.88,5.16,4.67,5.07),(4.99,6.07,5.33,4.96,5.44))
    # Along the curve the nose projects in front of the next row of doors.
    # In the two lower levels the return under the large window continues
    # further to the east. Preserve the real gaps below the top soffits.
    b=d.batch("Fashion Avenue · dining bays, shaded corners and terrace spill")
    rng=Random(61729)
    prior=None
    for j,(z,h) in enumerate(zip(heights,heights[1:])):
        rim=src.lake_edge(full if j<2 else soft,reaches[j],extend if j<2 else 0.)
        seats=[]
        if prior is not None:
            for m,(loc,axis) in enumerate(along(src.parallel(prior,-1.47),3.38,shift=.66)):
                if (m%8 in (0,1,2) and j in (1,3,4)) or (m%6==4 and j in (1,2,4,5)):
                    seats.append(loc)
        prior=rim
        # The structures hung from these soffits stay inside the upper lip.
        # Keep the visible outer rail on the floor below in its own position.
        bank=src.parallel(rim,-2.055 if j<2 else -1.456)
        for i,(p,u) in enumerate(along(bank,4.03,shift=(.43,.62,.35,.49,.82,.33)[j])):
            n=-1j*u
            if dot(n,unit(CAM-p))<.085:
                continue
            x=p.real
            occupied=any(abs(p-loc)<2.34 for loc in seats)
            # Select dining clusters by frontage and floor. Dark intermediate
            # sections separate the venues in the AFP bridge-side photograph.
            rooms=(((133,145),(151,164),(172,182),(192,205),(221,232),(238,256)),
                   ((142,147),(158,164),(175,193),(202,209),(224,229),(239,252)),
                   ((133,141),(154,174),(190,194),(210,217)),
                   ((147,158),(167,173),(180,189),(204,222)),
                   ((151,162),(170,190),(198,208),(214,222)),
                   ((142,149),(160,170),(184,191),(202,217)))[j]
            slot=next((k for k,(a,q) in enumerate(rooms) if a<x<q),None)
            if slot is None:
                if not occupied and (i+j)%5 in (0,3):
                    # Tall planted panel in a folded shutter. A thin rail and
                    # a real shadow under the fascia remain visible outdoors.
                    c=p-n*.214
                    for m in range(6):
                        v=c+u*(m-2.5)*.21
                        b.bar(v,v+n*.257+u*.082,z+.121,h-.69,.068,"bronze frame")
                    b.bar(c-u*.721,c+u*.721,z+.091,z+.736,.862,"dark slab")
                    for m in range(4):
                        src.leaves(b,c+u*(m-1.5)*.324,z+.697,rng.uniform(.231,.447),rng)
                continue
            if rng.random()<.117:
                continue
            cold=(j<2 and x>218.) or (j in (2,3,4) and slot==1) or (j==0 and slot==1)
            rose=j in (3,5) and slot in (0,2)
            pearl=(slot+j)%4==2 and not cold
            wash=("mint glass" if j==1 and x>225. else "cool wash") if cold else (
                   "mauve glass" if rose else "pearl wash" if pearl else "buttermilk")
            lens=("ice" if x>234 and j==1 else "mercury") if cold else (
                  "hot amber" if rose else "sunburst")
            col=(.41,.731,1.) if cold else ((1.,.422,.302) if rose else (1.,.751,.416))
            # The long side of the illuminated cabinet faces the room. Its
            # short return and the small, much brighter sources face the lake.
            w=rng.uniform(.342,.879)
            c=p+u*rng.uniform(-.52,.637)
            l=(-1 if (i+j)%2 else 1)
            side=c+u*l*1.195
            H=h-z
            if not occupied and rng.random()<(.473 if j<4 else .34):
                b.bar(side,side-n*1.472,z+.046,h-.522,.143,"blackened")
                b.bar(side-u*.091*l,side-u*.091*l-n*1.347,z+.439,z+H*.61,.039,wash)
                b.bar(side+u*.042,side-u*.042,z+.618,z+H*.548,.147,"edge 4" if cold else "rib 5")
            if j==0 and x>203.:
                # Glazed entry onto the promenade. Door leaves and their
                # overhead pelmet are forward of the deep shop glazing.
                for sign in (-1,1):
                    edge=c+u*1.032*sign
                    tip=edge-n*.805-u*.384*sign
                    b.line(edge,tip,z+.13,z+2.77,"arcade glazing")
                    b.post(tip,z+.11,z+2.798,.048,"brushed chrome",8)
                    b.post(edge,z+.018,z+3.32,.083,"black steel",7)
                b.bar(c-u*1.372,c+u*1.372,z+2.8,z+3.22,1.371,"grille")
                b.bar(c-u*1.12+n*.693,c+u*.637+n*.693,z+2.901,z+3.109,.05,lens)
            elif not occupied:
                x0,y0=c-u*w,c+u*w
                b.bar(x0,y0,z+.053,z+1.03,.845,"retail oak" if not cold else "slate")
                b.bar(x0-u*.031,y0+u*.031,z+1.03,z+1.131,.931,"retail pearl")
                b.bar(x0+n*.434,y0+n*.434,z+.372,z+.668,.037,wash)
                for k in range(3):
                    v=c+u*(k-1)*w*.576+n*.195
                    b.post(v,z+1.13,z+1.412+rng.uniform(.01,.211),.083,
                           "retail ivory" if k%2 else "quay brass",7,.053)
            if rng.random()<.628:
                # Face of a suspended hood. No horizontal light directly on
                # the front of the ledge. Keep each room visually separate.
                base=h-rng.uniform(1.29,1.704)
                t=c+n*.31
                b.bar(t-u*1.32,t+u*1.32,base,base+.326,.798,"brushed chrome")
                b.bar(t-u*.854+n*.411,t+u*.647+n*.411,base+.041,base+.248,.042,
                      lens if (j+i)%4 in (1,3) else wash)
                for s in (-1,1):
                    b.post(t+s*u*1.11,base+.313,h-.465,.031,"black steel",6)
                if (j+i)%3!=1:
                    src.fitting(b,t,base-.055,u,c-n*.367,z+1.063,
                                1.163,.363,rng.uniform(136.,289.),col,
                                "white lens" if cold else "opal lens","Terrace hood",96.)
            else:
                # Suspended opal globes have separate bright cores. Their
                # uneven heights distinguish the restaurants above the rail.
                for m in (-1,0,1):
                    a=c+u*.702*m+n*rng.uniform(-.325,.263)
                    y=rng.uniform(z+2.441,h-1.25)
                    b.post(a,y+.244,h-.47,.019,"black steel",6)
                    b.post(a,y-.188,y-.037,.128,wash,10,.283)
                    b.post(a,y-.037,y+.106,.282,lens if m==0 else wash,10,.265)
                    b.post(a,y+.106,y+.248,.265,wash,10,.068)
                src.point_light(d,c+n*.391,z+2.31,128. if j<2 else 76.,.39,col)
    b.finish()


def souk_edge(d):
    """Left gallery, stone that returns around the corner and projecting walk."""
    P=d.poly(65460387)
    a,q=[min(P,key=lambda p:abs(p-x)) for x in (285.6-232.6j,252.6-213.7j)]
    u=unit(q-a)
    n=-1j*u
    line=stations([a,q],(0,.087,.185,.278,.369,.459,.553,.641,.722,.812,.905,1.))
    b=d.batch("Souk · corner stone, overlapping shades and dining rooms")
    for j,(p,r) in enumerate(zip(line,line[1:])):
        c=lerp(p,r,.5)
        w=abs(r-p)
        # Deep amber interiors below the first-floor terrace. Cobalt and
        # aqua glass around a single set of cases break the warm run.
        if j in (1,3,6,7,9,10):
            cold=j==9
            lens="ice" if cold else "hot amber"
            loc=c+n*.116-u*.264
            b.bar(loc-u*.62,loc+u*.62,.24,1.063,.612,"teak")
            b.bar(loc-u*.67,loc+u*.67,1.051,1.141,.769,"retail pearl")
            for k in range(4):
                v=loc+u*(k-1.5)*.294
                b.post(v,1.135,1.57+.132*(k%2),.082,"brass" if k%2 else "porcelain",8,.05)
            v=loc+n*.371
            b.bar(v-u*.476,v+u*.486,.687,.902,.046,"mint glass" if cold else "buttermilk")
            glow=c+n*.638+u*.353
            b.post(glow,2.434,3.551,.024,"washed brass",7)
            b.post(glow,2.368,2.53,.28,"pressed brass",10,.148)
            b.post(glow,2.271,2.378,.212,lens,12)
            b.post(glow,2.09,2.272,.088,"dining cool" if cold else "dining amber",8,.21)
            src.point_light(d,glow+n*.087,2.008,66.,.32,(.168,.724,1.) if cold else (1.,.627,.211))
        if j in (1,2,5,6,8,9,10):
            # Separate pendant heights and an open warm back room. The
            # projecting rail and dark timber fascia pass across the light.
            p0=lerp(p,r,.253)+n*.282
            r0=lerp(p,r,.878)+n*.282
            b.bar(p0,r0,4.153,4.94,.731,"cedar")
            b.bar(p0,r0,4.921,5.024,.814,"wadi lime")
            b.bar(p0+n*.386,r0+n*.386,4.563,4.793,.033,
                  "recess lining" if j in (5,10) else "buttermilk")
            b.bar(p0,r0,5.885,6.027,.334,"apricot glass")
            for k in (0,1):
                t=lerp(p0,r0,.232+.56*k)+n*.261
                b.post(t,5.04,5.362,.11,"copper silk" if k else "pearl wash",8,.074)
            src.shop_spot(b,c+n*1.076,6.231,c+n*.604,4.74,
                          137.+17.*(j%3),(1.,.598,.229),83.,.106)
            # A return blind folded at one end of a bay, at varying drops.
            loc=p+n*3.465
            drop=(.45,.21,.84,.56)[j%4]
            for k in range(5):
                x=loc+u*(.16+k*.212)+n*.04*cos(2.912*k)
                b.bar(x,x+u*.213+n*.031,6.107-drop,6.203,.036,"cedar" if k==4 else "reed shade")
            b.bar(loc+u*.144,loc+u*1.23,6.081-drop,6.123-drop,.103,"teak")
        # Carved side returns catch light beside the dark upper openings.
        # A projecting sill shades the band of stone beneath it.
        if j>1:
            p0=p+n*.664
            b.bar(p0+u*w*.26,p0+u*w*.75,7.362,7.502,.481,"limestone return")
            for t in (.281,.719):
                v=p0+u*w*t
                b.bar(v-n*.31,v,7.487,9.173,.082,"washed brass")
            if j in (2,3,5,8,10):
                lamp=p+n*1.794+u*.266
                b.post(lamp,6.97,7.246,.127,"bronze frame",8)
                src.shop_spot(b,lamp,7.301,p+n*.528+u*.37,9.014,54.,
                              (1.,.603,.211),63.,.11)
            if j in (4,5,8,9,10):
                for z,h in ((9.722,12.16),(12.461,14.727)):
                    loc=c+n*.295
                    b.post(loc,h-.652,h,.027,"black steel",6)
                    b.post(loc,h-.836,h-.628,.163,"dining amber",10,.109)
                    src.shop_spot(b,c+n*1.735,h-.141,p+n*.748,z+.97,
                                  124.+42.*(j%2),(1.,.658,.283),72.,.123)
    b.finish()


def retaining(d):
    lake=d.poly(175110538)
    b=d.batch("Lake edge · shadow joints, overlapping stone caps and inset lights")
    rng=Random(568387)
    # Traverse with the land on the left. Keep the present water datum
    # and cap elevation, with the final coping projecting over the joints.
    for k,(a,q) in enumerate(((288.4-225.6j,252.5-205.4j),
                              (252.5-205.4j,173.8-250.5j),
                              (35.1-188.5j,150.9-112.4j),
                              (150.9-112.4j,302.7-136.2j))):
        path=frontage(lake,a,q)
        for p,r in zip(path,path[1:]):
            u=unit(r-p)
            n=-1j*u
            count=max(1,round(abs(r-p)/(2.44 if k<2 else 3.48)))
            for j in range(count):
                start=lerp(p,r,j/count)+u*.018
                end=lerp(p,r,(j+1)/count)-u*.018
                # Physical cap, pilaster, undercut, ledge and wet stone.
                b.bar(start+n*.254,end+n*.254,-1.36,-.926,.095,"riverstone")
                b.bar(start+n*.246,end+n*.246,-.916,-.18,.069,
                      "quay tile" if k<2 or rng.random()<.74 else "beach stone")
                b.bar(start+n*.287,end+n*.287,-.263,-.178,.145,"wadi joint")
                b.bar(start+n*.304,end+n*.304,-.166,-.078,.215,"beach stone")
                b.bar(start+n*.362,end+n*.362,-.072,.065,.133,"coping")
                b.bar(start+n*.341,start+n*.141,-1.181,.084,.091,"bronze frame")
                if k<2:
                    b.bar(start+n*.199,end+n*.199,.117,.491,.113,"limestone return")
                    b.bar(start+n*.221,end+n*.221,.513,.599,.176,"wadi grain")
                    b.bar(start+n*.253,end+n*.253,.601,.65,.213,"quay tile")
                    b.post(start+n*.209,.621,1.58,.062,"black steel",7)
                    if j%3==1:
                        b.post(start+n*.209,1.579,1.617,.096,"washed brass",8)
            if k<2:
                b.bar(p+n*.209,r+n*.209,1.54,1.617,.114,"black steel")
        for i,(p,u) in enumerate(along(path,(3.69,5.119,7.23,5.38)[k],shift=.714)):
            n=-1j*u
            hot=i in ((3,4,7,8,10),(0,2,4),(0,3,4,7,9,13,14),
                      (0,4,7,10,11,12,15,21,22,24,26,28,33,34,36,37))[k]
            if not hot:
                continue
            cold=k==3 and ((208<p.real<251) or i==36)
            col=(.373,.681,1.) if cold else (1.,.623,.264)
            key="white lens" if cold else "opal lens"
            # Housing under the coping with a short hot line on its cheek.
            c=p+n*.391
            w=.321 if k<2 else rng.uniform(.43,.739)
            b.bar(c-u*w,c+u*w,-.246,-.086,.15,"bronze frame")
            b.bar(c-u*.59*w+n*.086,c+u*.59*w+n*.086,-.208,-.135,.031,
                  "edge 4" if cold else "rib 5")
            src.fitting(b,c+n*.022,-.271,u,p+n*.291,-.756,w*1.397,.077,
                        rng.uniform(16.,34.),col,key,"Coping",105.)
            if k>1 and (i%3 or i in (0,3)):
                pos=p-n*1.179
                b.post(pos,.066,.221,.223,"old pier",10,.178)
                b.post(pos,.217,.916,.132,"bronze frame",8,.089)
                b.post(pos,.917,1.229,.118,"cool wash" if cold else "buttermilk",9,.154)
                b.post(pos,1.208,1.297,.174,"black steel",8,.081)
                src.point_light(d,pos+n*.223,1.036,rng.uniform(109.,173.),.277,col)
                if k==3 and i in (7,12,22,26,33,36):
                    # A break behind the rail. Low planting interrupts the
                    # glass doors without hiding the different floor levels.
                    src.planter(b,p-u*1.09-n*1.908,u,.06,2.65,rng)
    b.finish()


def park(d):
    """Separate the gardens and the lower reflecting pools along the sightline."""
    b=d.batch("Tower Park · terraces, light among the planting and pool coping")
    rng=Random(532836487)
    for k in (532836487,1266478424,532836486,496577154,496577153,532836508):
        P=d.poly(k)
        for i,(p,u) in enumerate(along(P,9.866,True,.556)):
            n=-1j*u
            if dot(n,unit(CAM-p))<.16:
                continue
            s=p-n*.87
            b.bar(s-u*2.463,s+u*2.463,.176,.504,.713,"old pier")
            b.bar(s-u*2.551,s+u*2.551,.501,.589,.786,"beach stone")
            b.bar(s-u*2.517+n*.352,s+u*2.517+n*.352,.237,.291,.062,"pressed brass")
            for t in range(7):
                a=s+u*(t-3)*.619-n*.442
                src.leaves(b,a,.497,rng.uniform(.327,.992),rng)
            if (i+k)%3:
                v=s+n*.397+u*.826
                b.bar(v-u*.961,v+u*.517,.337,.448,.067,"rib 5")
                x=s+n*.623
                src.fitting(b,x,.332,u,x+n*1.26,.059,
                            1.147,.093,77.,(1.,.642,.258),"opal lens","Garden walk",137.)
            if (i+2*k)%4==1:
                loc=s-n*1.314
                b.post(loc,.092,.718,.594,"old pier",14)
                src.waterfront_tree(b,loc,rng.uniform(4.54,6.09),rng)
                v=loc+n*.71
                b.post(v,.419,.829,.147,"black steel",9)
                src.shop_spot(b,v,.897,loc+u*.194,4.057,538.,
                              (1.,.782,.431),62.,.173)
    for k,z in ((173629571,.24),(173629575,.51),(173629581,.35),(173629578,.8),
                (173629580,1.17),(173629573,.54),(173629582,.92)):
        P=d.poly(k)
        for i,(p,u) in enumerate(along(P,5.78,True,.28)):
            n=-1j*u
            if dot(n,unit(CAM-p))<.124 or (k+i)%4==3:
                continue
            # A dark bronze blade projects beyond the coping. Spot the
            # underside locally, leaving the basin and water plane intact.
            v=p+n*.339
            w=rng.uniform(.411,1.391)
            b.bar(v-u*w,v+u*w,z-.157,z+.038,.23,"bronze frame")
            b.bar(v-u*w*.916+n*.125,v+u*w*.916+n*.125,z-.102,z-.025,.049,
                  "edge 3" if i%3 else "rib 5")
            if (i+k)%6==1:
                src.point_light(d,v+n*.249,z+.107,61.,.283,
                                (.437,.737,1.) if i%3 else (1.,.674,.427))
    b.finish()


def build():
    """Add the district once to a fresh Voyager scene. Return its collection."""
    d=District()
    finishes(d)
    # Use the director's repaired module throughout. Add mesh work in
    # separate collections of faces after the surveyed construction.
    for step in (src.shore,src.bridge,src.fountain,src.landscape,src.podium,
                 src.annexes,src.mall,src.souk,src.promenade,src.district_quay,
                 src.opera,src.opera_district,src.sky_view,src.plaza,
                 src.boulevard,src.surroundings):
        step(d)
        print("LAKECITY",step.__name__,d.faces,"faces so far",flush=True)
    # Same two east-return survey points that join the original mall shell.
    P=ring(d.w[47515677]+[complex((x-SP[1])*100810,(y-SP[0])*110770)
        for x,y in ((55.2825636,25.1971966),(55.2825339,25.1971690))])
    for step in (older_wing,display,dining):
        step(d,P)
        print("REACHES",step.__name__,d.faces,"faces so far",flush=True)
    for step in (souk_edge,retaining,park):
        step(d)
        print("REACHES",step.__name__,d.faces,"faces so far",flush=True)
    d.coll["Face count"]=d.faces
    d.coll["Lake surface"]="supplied separately, waterline -1.35 m"
    return d.coll

