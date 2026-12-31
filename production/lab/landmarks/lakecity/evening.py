"""District finishes for the private 99c comparison. See Evening.md.

reaches imports district07b, including its Voyager request and GPU guard.
Only district materials and local practical lights change in this study.
"""
from lakecity import reaches as base
from math import floor

src=base.src
SP, CREDIT, CAM=base.SP, base.CREDIT, base.CAM
read_map, centre, cycle, dot, ring=base.read_map,base.centre,base.cycle,base.dot,base.ring


def palette(d):
    """Physical colours in scene-linear light before the shared camera response."""
    def finish(name,parent,power,colour,albedo=None,grained=False):
        mat=d.mat[parent].copy()
        mat.name="Dubai · evening · "+name
        nt=mat.node_tree
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        port=bs.inputs.get("Emission Color")
        if port is None:
            port=bs.inputs["Emission"]
        port.default_value=(*colour,1.)
        bs.inputs["Emission Strength"].default_value=power*src.GAIN
        if albedo:
            bs.inputs["Base Color"].default_value=(*albedo,1.)
            mat.diffuse_color=(*albedo,1.)
        if hasattr(mat,"cycles") and hasattr(mat.cycles,"emission_sampling"):
            mat.cycles.emission_sampling="NONE"
        if grained:
            # Irregular streaks in anodised metal. Location and scale are
            # material coordinates on the actual recess, independent of lens.
            coord=nt.nodes.new("ShaderNodeTexCoord")
            mapping=nt.nodes.new("ShaderNodeVectorMath")
            mapping.operation="MULTIPLY"
            mapping.inputs[1].default_value=(.817,.713,.204)
            noise=nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=1.23
            noise.inputs["Detail"].default_value=4.3
            noise.inputs["Roughness"].default_value=.571
            ramp=nt.nodes.new("ShaderNodeValToRGB")
            low,high=ramp.color_ramp.elements
            low.position=.222
            high.position=.782
            low.color=(*(c*.072 for c in albedo),1.)
            high.color=(*(c*1.39 for c in albedo),1.)
            nt.links.new(coord.outputs["Object"],mapping.inputs[0])
            nt.links.new(mapping.outputs[0],noise.inputs["Vector"])
            nt.links.new(noise.outputs["Fac"],ramp.inputs[0])
            nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
            nt.links.new(ramp.outputs[0],port)
            bs.inputs["Metallic"].default_value=.64
            bs.inputs["Roughness"].default_value=.287
        d.mat[name]=mat

    # Dark warm recesses have a faint self-light from their original
    # cabinet lining. Relieved metal inside each frame catches local glints.
    for key,power,albedo in (
        ("umber",.336,(.131,.052,.027)),("ash",.173,(.112,.099,.076)),
        ("wine",.385,(.173,.054,.039)),("black bronze",.132,(.117,.076,.042)),
        ("pewter",.259,(.067,.083,.101)),("antique",.449,(.227,.127,.053))):
        finish(key,"retail louvre",power,(1.,.669,.419),albedo,True)
    finish("shaded nickel","silver",.004,(.527,.633,.886),(.119,.144,.153))
    finish("shaded guard","glass",.004,(.512,.65,.846),(.009,.021,.029))
    finish("shade edge","retail shadow",.012,(.528,.638,.747))
    finish("grey mirror","retail mirror",.019,(.682,.746,.83))
    finish("case bronze","brass",.128,(1.,.66,.34))
    finish("cut metal","brass",1.68,(1.,.773,.446))
    finish("cut silver","retail mirror",2.37,(.86,.949,1.))
    finish("store rail","quay brass",.409,(1.,.793,.46))
    finish("lit rail","quay brass",4.31,(1.,.799,.507))
    finish("bank glow","slate window",.29,(.711,.808,1.))
    finish("sandstone edge","coping",.101,(1.,.793,.518))
    finish("cove shadow","terrace lip",1.14,(1.,.893,.724))
    finish("cove pearl","terrace lip",8.18,(1.,.913,.758))
    finish("cove bright","terrace cove",14.91,(1.,.931,.796))
    for family,parent,colour in (
        ("icewhite","white lens",(.712,.907,1.)),
        ("lamplight","opal lens",(1.,.805,.454)),
        ("clear","white lens",(1.,.976,.907)),
        ("golden","apricot lens",(1.,.594,.163))):
        for i,power in enumerate((.113,.893,3.36,11.7,34.,93.,273.,537.)):
            finish(family+str(i),parent,power,colour)


def code(a,b,c,seed):
    """Stable circuit variation for adjacent rooms and lamp groups."""
    value=(int(a)*17497+int(b)*20887+int(c)*19793+seed*1031)&0xffffffff
    value=(value^(value>>13))*0x45d9f3b
    return ((value^(value>>17))&65535)/65536.


def cell(x,y,z):
    """One local retail circuit, with shorter spans towards the old wing."""
    if x>256.:
        return code(floor((.632*x-.778*y)/5.97),floor(z/5.95),0,826)
    if x>223.:
        return code(floor((.853*x-.414*y)/4.79),floor(z/4.754),1,648)
    return code(floor(x/5.71),floor(y/10.168),floor(z/5.144),721)


def middle(V):
    n=len(V)
    return tuple(sum(v[i] for v in V)/n for i in (0,1,2))


class West(base.RoomLight):
    """Group inhabited bays and leave gaps on the long west elevations."""
    def face(self,key,*v):
        if key in ("tower cream","tower silver","silver","nickel","brushed chrome",
                   "glass","aqua","behind curtain","tower smoke"):
            # Keep the actual section and its reflections. The horizontal
            # metallic caps were outlining large blocks between occupied bays.
            if abs(v[-1][2]-v[0][2])<.54 and v[0][2]>14.:
                key="shaded nickel" if key in ("tower cream","tower silver","silver",
                                               "nickel","brushed chrome") else "shaded guard"
        elif key[-1:].isdigit() and key[:-1] in ("opal","sky","blue","flax","honey","tungsten"):
            height=abs(v[-1][2]-v[0][2])
            span=abs(complex(v[0][0]-v[1][0],v[0][1]-v[1][1]))
            if .112<height<4.77 and .145<span<5.2 and 7.6<v[0][2]<301.:
                x,y,z=middle(v)
                # Some suites cover two or three adjoining glazing units.
                # Their curtains and internal light should agree broadly.
                level=floor(z/3.972)
                bank=code(floor(x/12.2),floor(y/12.2),level,813)
                occupant=code(floor(x/3.32),floor(y/3.59),level,270)
                strip=code(floor(x/53.),floor(y/47.),level,31)
                g=int(key[-1])
                if bank<.32 or strip<.105:
                    g=max(0,g-(3 if occupant<.78 else 1))
                elif bank>.868:
                    g=min(5,g+(1 if occupant<.83 else 2))
                elif occupant<.33:
                    g=max(0,g-1)
                if bank>.976 and occupant>.62 and height<.9:
                    key="clear4" if strip>.6 else "icewhite4"
                elif g==0 and occupant<.67:
                    key="shaded guard"
                else:
                    key=key[:-1]+str(g)
        super().face(key,*v)


class East(base.ShopFront):
    """Preserve the contours, reduce the flat panels and select small glints."""
    def face(self,key,*v):
        if key in ("terrace lip","terrace cove"):
            x,y,z=middle(v)
            # The real long wave is close to warm white below the curved
            # rail. Keep a darker arc above the lobby and vary the remaining
            # sections. The projecting nose remains continuous.
            lane=cell(x,y,z)
            if (194.<x<208. and 14.<z<19.) or (x>230. and z<7. and lane<.63):
                key="cove shadow"
            elif x<175. or lane>.527:
                key="cove bright" if (z>24. or lane>.841) else "cove pearl"
        elif key in ("retail plum","retail cobalt","retail silk","retail oak","retail shadow",
                     "retail green","retail ivory","retail cove","rib glint","brass","lit recess"):
            x,y,z=middle(v)
            if x>259. and 16.7<z<25.76:
                bay=self.circuit(complex(x,y),z)
                if bay in (0,7):
                    if key=="rib glint":
                        key="black bronze"
                elif key in ("retail plum","retail cobalt","retail oak","retail green","retail shadow"):
                    key=("umber","wine","black bronze","pewter","ash","umber",
                         "wine","ash","black bronze","pewter","wine")[bay]
                elif key in ("retail cove","brass","retail ivory","retail silk"):
                    # Small facets inside the existing sculpted displays.
                    # Their edge catches light that the broad back does not.
                    r=code(floor(x*2.),floor(y*2.),floor(z),948)
                    key=("cut silver" if bay in (2,5,8) else "cut metal") if r>.78 else (
                        "case bronze" if r>.199 else "grey mirror")
                    if r>.942 and len(v)==3:
                        key="clear3"
        elif key in ("cyan sign","shop frosted","shop blue","shop filament",
                     "dining opal","dining amber","dining cool","lamp aqua","rail pin"):
            x,y,z=middle(v)
            if x>121. and z<15.72:
                s=cell(x,y,z)
                if s<.22:
                    key="shade edge"
                elif s>.75:
                    key="icewhite4" if key in ("cyan sign","shop frosted","shop blue",
                                               "dining cool") else "lamplight3"
                elif key in ("shop blue","cyan sign"):
                    key="icewhite2"
        super().face(key,*v)


class Cases(src.Batch):
    """Darkened interior finishes and smaller bright fitted lenses."""
    lining=("plum silk","jade silk","recess lining","copper silk","smoked recess","retail shadow")
    lamps=("ice","mercury","sunburst","hot amber","edge 4","edge 3","rib 5",
           "opal lens","white lens","buttermilk","dining amber","cool wash",
           "mint glass","pearl wash","mauve glass","blue soffit")
    def __init__(self,d,title):
        super().__init__(d,title)
        self.old=title.startswith("Older wing")
        self.bend=title.startswith("Inside bend")
        self.arc=title.startswith("Fashion Avenue")
        self.souk=title.startswith("Souk ·")

    def face(self,key,*v):
        if key in self.lining and self.old:
            x,y,z=middle(v)
            if z>16.8 or (7.<z<15. and key in ("copper silk","smoked recess","plum silk")):
                # These linings lie just behind the physical relief. Their
                # narrow metal returns should remain legible through glass.
                key={"plum silk":"wine","jade silk":"pewter","copper silk":"antique",
                     "smoked recess":"black bronze","recess lining":"ash",
                     "retail shadow":"umber"}[key]
        elif key in self.lamps:
            x,y,z=middle(v)
            if self.arc:
                # Upper venues sit below long, bright fasciae. A few hot
                # downward facing hoods, many amber tables, dark intervals.
                group=cell(x,y,z)
                if key in ("ice","mercury","sunburst","hot amber"):
                    if group<.327:
                        key="lamplight1"
                    elif group<.566:
                        key="golden3" if z>8. else "lamplight4"
                    elif group<.816:
                        key="lamplight5" if z<12. else "clear4"
                    else:
                        key="icewhite6" if z<8. else "clear5"
                elif key in ("cool wash","mint glass","buttermilk","mauve glass","pearl wash"):
                    key=("shade edge" if group<.328 else "lamplight1" if group<.765
                         else "clear2" if z>9. else "icewhite3")
                elif key in ("white lens","opal lens"):
                    key="lamplight2" if group<.361 else "clear4"
            elif self.bend:
                if key=="mercury":
                    key="icewhite6" if x<246. else "clear5"
                elif key=="sunburst":
                    key="lamplight4"
                elif key in ("blue soffit","cool wash"):
                    key="bank glow" if x<237. else "clear2"
            elif self.old and z<15.84:
                s=cell(x,y,z)
                if key in ("ice","mercury","sunburst","hot amber"):
                    if s<.20:
                        key="clear1"
                    elif s<.57:
                        key="lamplight3" if z>5. else "clear4"
                    elif s<.805:
                        key="lamplight4" if z>5. else "icewhite5"
                    else:
                        key="clear5" if z>5. else "icewhite6"
                elif key=="cool wash":
                    key="bank glow" if s<.67 else "clear2"
                elif key=="rib 5":
                    key="case bronze" if s<.429 else "lit rail"
            elif self.souk:
                # The lit restaurant and its arcaded corner retain amber
                # light. The existing cool shop is an isolated highlight.
                if key=="ice":
                    key="icewhite5"
                elif key=="hot amber":
                    key="lamplight5" if x<263.5 else "golden4"
                elif key=="buttermilk" and z>3.43:
                    key="lamplight3" if x<259. or x>267. else "lamplight1"
        super().face(key,*v)


class Foot(src.Batch):
    """Grade the existing promenade, garden and curtain of park planting."""
    def __init__(self,d,title):
        super().__init__(d,title)
        self.tier=title.startswith("Tower Park · terraces")
        self.park=title.startswith("Tower Park · basement")
        self.lake=title.startswith("Lake edge")
        self.walk=title.startswith("Fountain Promenade")
        self.path=title.startswith("Burj Khalifa Lake · dry")

    def face(self,key,*v):
        if key in ("edge 3","edge 4","rib 5","honey3","honey5","flax3","flax4",
                   "flax5","flax6","opal lens","white lens","buttermilk","cool wash",
                   "coping","beach stone","old pier","quay tile","pier ivory"):
            x,y,z=middle(v)
            if y< -7. and -87.<x<301.:
                group=code(floor(x/11.91),floor(y/7.9),floor(z/2.7),403)
                if self.tier and key in ("edge 3","rib 5"):
                    if group<.156:
                        key="store rail"
                    elif group<.643:
                        key="lamplight3"
                    elif group<.887:
                        key="clear4"
                    else:
                        key="icewhite5"
                elif self.park and key=="flax3":
                    key="store rail" if group<.316 else "lamplight2"
                elif key in ("coping","beach stone","old pier","quay tile"):
                    if self.tier and group>.421:
                        key="sandstone edge"
                    elif self.lake and z<.1 and group<.447:
                        key="riverstone"
                elif self.lake and key in ("cool wash","buttermilk"):
                    key="lamplight2" if group<.542 else "clear4" if group<.886 else "icewhite5"
                elif self.lake and key in ("edge 4","rib 5"):
                    key="store rail" if group<.342 else "lamplight3" if group<.891 else "clear4"
                elif (self.path or self.walk) and key in ("flax5","flax6","honey5") and z>2.:
                    # These are existing, freestanding street lamp lenses.
                    # Keep breaks in light along the landward side of the park.
                    if group<.31:
                        key="lamplight1"
                    elif group<.69:
                        key="lamplight4"
                    elif group<.88:
                        key="clear5"
                    else:
                        key="icewhite6"
                elif self.walk and key in ("opal lens","white lens"):
                    key="clear5" if group>.717 else "lamplight3"
        super().face(key,*v)


class Annex(base.RoomLight):
    """Inside the low club and office annexes to the sides of the tower."""
    def line(self,p,q,z,h,key):
        if key in ("warm glass","tower pane") and h<36.:
            group=code(floor(p.real/6.79),floor(p.imag/6.52),floor(h/4.2),814)
            w=abs(q-p)
            if group>.629 and w>.62 and h-z>1.112:
                # An internal lens just behind one of the actual occupied
                # windows. No changes to the Burj lobby or address geometry.
                u=src.unit(q-p)
                n=-1j*u
                v=(p+q)*.5-n*.163
                half=w*(.28 if group<.82 else .432)
                k="icewhite4" if group>.94 else "clear3" if group>.76 else "lamplight2"
                src.Batch.line(self,v-u*half,v+u*half,h-.633,h-.384,k)
        super().line(p,q,z,h,key)


class District(base.District):
    def batch(self,title):
        if title.startswith("Dubai Mall · lake"):
            return East(self,title)
        if title.startswith(("Address Residences","Grande","Opera Grand","Il Primo",
                             "Forte","Burj Vista","The Residences","Standpoint")):
            return West(self,title)
        if title.startswith(("Older wing","Inside bend","Fashion Avenue","Souk ·")):
            return Cases(self,title)
        if title.startswith(("Tower Park · terraces","Tower Park · basement","Lake edge",
                             "Burj Khalifa Lake · dry","Fountain Promenade")):
            return Foot(self,title)
        if title.startswith("Burj Khalifa · The Offices"):
            return Annex(self,title)
        return super().batch(title)


def circuits(d):
    """Vary only lamps already linked to the district, in fixed world positions."""
    for obj in d.coll.objects:
        if obj.type!="LIGHT":
            continue
        x,y,z=obj.location
        light=obj.data
        gain=1.
        if 122.<x<316. and -142.<y<-18. and 0.<z<30.78:
            s=cell(x,y,z)
            gain=(.151 if s<.227 else .59 if s<.411 else 1.442 if s<.717
                  else 2.79 if s<.89 else 3.97)
            if z<5.921:
                gain*=1.46
            if x>260. and z>16.2:
                gain=.48 if s<.367 else .93
            elif x>213. and z<11.44 and s>.735:
                light.color=(.633,.84,1.)
            elif x<211. and s>.48:
                light.color=(1.,.795,.487)
        elif 17.<x<138. and -190.<y<-9. and -.1<z<7. and abs(complex(x,y))>60.:
            g=code(floor(x/12.6),floor(y/16.92),0,678)
            gain=.51 if g<.17 else 1.71 if g<.578 else 3.23
            if g>.813:
                light.color=(.68,.867,1.)
        elif 248.<x<285. and -231.<y<-205. and z<15.:
            g=code(floor(x/5.4),floor(y/7.55),floor(z/3.12),716)
            gain=.484 if g<.23 else 1.41 if g<.83 else 2.17
        light.energy*=gain


def threshold_lights(d,P):
    """Short, bright diffuser faces just inside the existing slab edge."""
    b=d.batch("Evening · return lights beneath the curved dining terraces")
    main=src.frontage(P,120-43j,224-37j)
    extra=src.frontage(P,224-37j,259-54j)
    soft=src.eased(main)
    full=src.eased(main+extra[1:])
    extension=src.run_length(full)-src.run_length(soft)
    # Follow the same ledge as reaches. The three figures in each group
    # give the position along the curved slab, lens width, and finish.
    rows=(
       (5.92,(7.45,8.57,8.12,6.96,7.07),
        ((.162,1.32,"clear5"),(.304,.96,"icewhite7"),(.322,.64,"clear6"),
         (.489,1.12,"lamplight6"),(.759,.87,"clear5"),(.886,1.53,"icewhite6"))),
       (11.36,(6.34,7.47,6.28,5.30,5.95),
        ((.268,.8,"lamplight5"),(.444,1.17,"clear6"),(.782,.73,"clear5"),
         (.912,.82,"icewhite6"))),
       (16.58,(5.38,6.72,5.25,4.53,5.13),
        ((.317,1.433,"lamplight5"),(.688,.784,"lamplight6"))),
       (21.61,(5.14,6.34,5.56,4.81,5.34),
        ((.244,.763,"clear5"),(.513,1.43,"lamplight5"),(.833,.992,"icewhite5"))),
       (26.45,(4.86,5.88,5.16,4.67,5.07),
        ((.387,1.231,"lamplight5"),(.727,.814,"clear5"))),
       (30.96,(4.99,6.07,5.33,4.96,5.44),
        ((.514,.74,"lamplight4"),(.816,1.16,"clear5"))))
    for j,(h,limits,groups) in enumerate(rows):
        rim=src.lake_edge(full if j<2 else soft,limits,extension if j<2 else 0.)
        run=src.parallel(rim,-.742)
        for f,w,lens in groups:
            left,p,right=src.retail_stations(run,(f-.003,f,f+.003))
            u=src.unit(right-left)
            n=-1j*u
            # A housing under the slab discloses a small, warm or white
            # local source. It faces down over the rail and shades its back.
            b.bar(p-u*w*.61,p+u*w*.61,h-.739,h-.479,.312,"black steel")
            b.bar(p-u*w*.529+n*.172,p+u*w*.529+n*.172,h-.728,h-.509,.052,"grey mirror")
            cold=lens.startswith("icewhite")
            col=(.652,.858,1.) if cold else (1.,.803,.446) if lens.startswith("lamp") else (1.,.958,.86)
            src.fitting(b,p+n*.166,h-.76,u,p+n*1.629,h-3.171,
                        w,.197 if j<2 else .151,
                        447. if cold else 315. if j<2 else 122.,col,lens,"Hood return",112.)
    # A few stores along the older wing have cold reveals above fixtures
    # of different width. Neighbouring entrances remain in shadow.
    path=src.frontage(P,262-44j,324-122j)
    bays=src.retail_stations(path,(0,.073,.142,.209,.278,.347,.417,.487,.557,
                                   .621,.688,.753,.817,.88,.94,1.))
    for j,f,lens in ((0,.36,"clear5"),(2,.747,"icewhite6"),(3,.326,"lamplight5"),
                     (7,.393,"clear5"),(9,.648,"icewhite6")):
        a,q=bays[j],bays[j+1]
        u=src.unit(q-a)
        n=-1j*u
        c=src.lerp(a,q,f)+n*(5.483 if j%2 else 5.228)
        b.bar(c-u*.419,c+u*.426,4.463,4.758,.21,"shaded nickel")
        cold=lens.startswith("icewhite")
        src.fitting(b,c+n*.115,4.48,u,c+n*1.73,.25,.676,.216,
                    481. if cold else 264.,(.577,.788,1.) if cold else (1.,.846,.59),
                    lens,"Arcade door",119.)
    b.finish()


def gardens(d):
    """Light from the low steps and paths in front of the tower."""
    b=d.batch("Evening · shielded ground lights on the garden approaches")
    # The first course of fittings is on the dry side of mapped paving.
    # The nearer course lies under the lip of the existing park benches.
    for way,choices in ((1266713867,((.033,"lamplight5"),(.081,"clear5"),
                                       (.219,"icewhite6"),(.249,"clear5"),
                                       (.376,"lamplight5"))),
                        (1268975686,((.118,"clear4"),(.625,"lamplight4"))),
                        (1250723526,((.551,"lamplight5"),(.742,"icewhite6"),
                                      (.768,"clear6"),(.909,"lamplight5")))):
        path=d.w[way]
        for f,lens in choices:
            left,c,right=src.retail_stations(path,(f-.004,f,f+.004))
            u=src.unit(right-left)
            n=-1j*u
            if dot(n,CAM-c)<0:
                n=-n
            p=c-n*.971
            b.post(p,.041,.134,.303,"old pier",10,.291)
            b.post(p,.13,.607,.224,"bronze frame",9,.157)
            b.post(p,.601,.846,.162,"lit rail",9,.21)
            b.post(p,.839,.971,.247,"black steel",9,.13)
            cold=lens.startswith("icewhite")
            src.fitting(b,p+n*.226,.731,u,p+n*1.594,.052,.313,.146,
                        177. if cold else 108.,(.692,.852,1.) if cold else (1.,.766,.41),
                        lens,"Path niche",126.)
    # Select independent sections of the standing benches in reaches.park.
    # The line of sight includes black gaps, stone, brighter metal and palms.
    for k in (532836487,1266478424,532836486,496577154,496577153,532836508):
        P=d.poly(k)
        for j,(p,u) in enumerate(src.along(P,9.866,True,.556)):
            n=-1j*u
            if dot(n,src.unit(CAM-p))<.16 or (k+j)%5 in (0,3):
                continue
            s=p-n*.87
            cool=k in (496577154,532836508) and j%2==1
            pos=s+n*.425-u*1.43
            b.bar(pos-u*.626,pos+u*.629,.28,.496,.154,"black steel")
            col=(.653,.876,1.) if cool else (1.,.792,.428)
            src.fitting(b,pos+n*.098,.371,u,pos+n*1.16,.044,
                        .937,.117,92.,col,"icewhite5" if cool else "lamplight4",
                        "Garden stair",126.)
            # Indirect light on the adjacent planted side of the same ledge.
            src.point_light(d,s-n*.146+u*.537,.965,207. if cool else 144.,.426,col)
    b.finish()


def build():
    """Build the surveyed district once. All fixtures belong to this collection."""
    d=District()
    base.finishes(d)
    palette(d)
    for step in (src.shore,src.bridge,src.fountain,src.landscape,src.podium,
                 src.annexes,src.mall,src.souk,src.promenade,src.district_quay,
                 src.opera,src.opera_district,src.sky_view,src.plaza,
                 src.boulevard,src.surroundings):
        step(d)
        print("LAKECITY",step.__name__,d.faces,"faces so far",flush=True)
    P=ring(d.w[47515677]+[complex((x-SP[1])*100810,(y-SP[0])*110770)
        for x,y in ((55.2825636,25.1971966),(55.2825339,25.1971690))])
    for step in (base.older_wing,base.display,base.dining):
        step(d,P)
    for step in (base.souk_edge,base.retaining,base.park):
        step(d)
    circuits(d)
    threshold_lights(d,P)
    gardens(d)
    print("EVENING",d.faces,"faces",flush=True)
    d.coll["Face count"]=d.faces
    d.coll["Lake surface"]="supplied separately, waterline -1.35 m"
    return d.coll

