"""Downtown Dubai from the Souk Al Bahar bridge. Seventh independent revision.
Geometry derived from © OpenStreetMap contributors, ODbL. See District07.md.
build() adds the district only. No changes to the camera, world, Burj or lake.
"""
import os
import sys
import re
from pathlib import Path

if (sys.platform!="linux" or os.environ.get("NY27_PROVIDER")!="Voyager"
        or not re.fullmatch(r"ny27-[0-9a-f]{32}",os.environ.get("NY27_JOB_ID",""))
        or not re.fullmatch(r"GPU-[0-9a-fA-F-]{36}",os.environ.get("NY27_CLOUD_GPU",""))
        or not Path("/dev/nvidiactl").exists()
        or not Path(os.environ.get("NY27_REQUEST_FILE","")).is_file()):
    raise SystemExit("Verified Voyager GPU required. Pause and notify owner.")

import bpy
from mathutils import Matrix, Vector
from math import pi, sin, cos, atan2, radians, ceil, sqrt, exp
from random import Random
from xml.etree import ElementTree as ET

SP = 25.197220, 55.274155
CAM = complex(310, -194)
TAU = 2*pi
WATER = -1.35
CREDIT = "© OpenStreetMap contributors, ODbL 1.0 • https://www.openstreetmap.org/copyright"
GAIN = float(os.environ.get("NY27_CITY_GAIN", "1.0"))


def xyz(p,z):
    return p.real, p.imag, z


def unit(p):
    return p/max(1.e-9, abs(p))


def dot(p,q):
    return (p.conjugate()*q).real


def lerp(p,q,t):
    return p+(q-p)*t


def cycle(P):
    return zip(P, P[1:]+P[:1])


def winding(P):
    return sum((p.conjugate()*q).imag for p,q in cycle(P))


def ring(P):
    Q=[]
    for p in P:
        if not Q or abs(p-Q[-1])>.003:
            Q.append(p)
    if len(Q)>1 and abs(Q[0]-Q[-1])<.003:
        Q.pop()
    return Q if winding(Q)>0 else Q[::-1]


def centre(P):
    return complex((min(p.real for p in P)+max(p.real for p in P))/2,
                   (min(p.imag for p in P)+max(p.imag for p in P))/2)


def shrink(P,scale,c=None):
    c=centre(P) if c is None else c
    return [c+(p-c)*scale for p in P]


def expand(P,d):
    Q=[]
    for i,p in enumerate(P):
        a=unit(p-P[i-1])*(-1j)
        b=unit(P[(i+1)%len(P)]-p)*(-1j)
        Q.append(p+(a+b)*d/max(.65,1+dot(a,b)))
    return Q


def circle(c,r,n=32,phase=0):
    return [c+r*complex(cos(phase+TAU*i/n),sin(phase+TAU*i/n)) for i in range(n)]


def rectangle(c,u,L,W):
    a=u*(L*.5)
    b=u*(.5j*W)
    return [c-a-b, c+a-b, c+a+b, c-a+b]


def along(P,step,closed=False,shift=.5):
    line=P+P[:1] if closed else P
    t=step*shift
    for a,b in zip(line,line[1:]):
        d=abs(b-a)
        if d<.001:
            continue
        while t<d:
            yield a+(b-a)*t/d,(b-a)/d
            t+=step
        t-=d


def read_map():
    src=Path(__file__).resolve().with_name("downtown.osm")
    if not src.exists():
        src=Path("lab/landmarks/lakecity/downtown.osm")
    root=ET.parse(src).getroot()
    def tags(w):
        return {t.get("k"):t.get("v") for t in w.findall("tag")}
    nodes={}
    points=[]
    for n in root.findall("node"):
        p=complex((float(n.get("lon"))-SP[1])*100810,
                  (float(n.get("lat"))-SP[0])*110770)
        nodes[n.get("id")]=p
        if n.find("tag") is not None:
            points.append((p,tags(n)))
    ways={}
    meta={}
    for w in root.findall("way"):
        k=int(w.get("id"))
        ways[k]=[nodes[e.get("ref")] for e in w.findall("nd")]
        meta[k]=tags(w)
    return ways,meta,points


def palette():
    out={}
    def material(key,color,rough=.43,metal=.05,lux=0,em=None,bump=0.):
        m=bpy.data.materials.new("Dubai · "+key)
        m.diffuse_color=(*color,1)
        m.use_nodes=True
        nt=m.node_tree
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value=(*color,1)
        bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
        if lux:
            socket=bs.inputs.get("Emission Color")
            if socket is None:
                socket=bs.inputs["Emission"]
            socket.default_value=(*(color if em is None else em),1)
            bs.inputs["Emission Strength"].default_value=lux*GAIN
            # Retain camera, mirror and bounce visibility. Exclude the faint
            # background and tiny pin lights from explicit lamp sampling.
            if (lux<.28 or lux>=12) and hasattr(m,"cycles") and hasattr(m.cycles,"emission_sampling"):
                m.cycles.emission_sampling="NONE"
        if bump:
            coord=nt.nodes.new("ShaderNodeTexCoord")
            noise=nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=3.6
            noise.inputs["Detail"].default_value=2.
            b=nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value=.22
            b.inputs["Distance"].default_value=bump
            nt.links.new(coord.outputs["Object"],noise.inputs["Vector"])
            nt.links.new(noise.outputs["Fac"],b.inputs["Height"])
            nt.links.new(b.outputs["Normal"],bs.inputs["Normal"])
        out[key]=m
    material("stone",(.30,.227,.158),.73,.02,.021,(1.,.69,.43),.026)
    material("coping",(.58,.49,.345),.48,.025,.036,(1.,.76,.51),.009)
    material("travertine",(.43,.32,.212),.54,.03,.066,(1.,.64,.33),.012)
    material("lime",(.43,.388,.33),.48,.06,.025,(.80,.87,1.))
    material("paving",(.21,.168,.121),.67,.04,.014,(.92,.72,.53),.013)
    material("road",(.044,.047,.056),.73,.08)
    material("black",(.017,.020,.028),.52,.24)
    material("bronze",(.185,.088,.043),.31,.76,.012,(1.,.58,.27))
    material("brass",(.455,.29,.134),.26,.73,.04,(1.,.56,.23))
    material("nickel",(.30,.36,.40),.245,.78,.023,(.61,.75,.91))
    material("silver",(.49,.52,.56),.29,.64,.035,(.66,.80,1.))
    material("spandrel",(.026,.046,.062),.225,.42,.009,(.31,.47,.64))
    material("glass",(.022,.06,.084),.135,.51,.018,(.32,.51,.71))
    material("aqua",(.045,.135,.154),.146,.44,.028,(.31,.65,.78))
    material("smoke",(.082,.088,.088),.164,.39,.019,(.7,.69,.62))
    material("guard",(.06,.111,.138),.125,.54,.03,(.35,.53,.65))
    material("wood",(.157,.059,.019),.48,.02,.033,(1.,.54,.21),.008)
    material("bezel",(.14,.082,.04),.3,.51,.091,(1.,.50,.235))
    material("marina",(.011,.070,.089),.105,.26,.105,(.05,.47,.55))
    material("grass",(.029,.082,.032),.81,0.,.011,(.30,.67,.30),.035)
    material("stem",(.126,.069,.035),.84,0.,.05,(.95,.60,.27),.04)
    material("leaf",(.036,.112,.043),.67,0.,.023,(.43,.83,.32))
    material("lit leaf",(.093,.176,.054),.65,0.,.070,(.66,.93,.34))
    material("palm",(.018,.049,.024),.85,0.,.009,(.22,.31,.145))
    material("sandstone",(.392,.244,.123),.54,.02,.196,(1.,.506,.166),.024)
    material("deep gold",(.214,.115,.045),.5,.46,.056,(1.,.489,.121),.01)
    material("gold reveal",(.31,.19,.08),.35,.43,.66,(1.,.49,.148),.008)
    # Source widths and colour vary by installation. These local values
    # precede the same district-wide exposure control as the previous study.
    material("gold seam",(.44,.35,.22),.27,.31,4.7,(1.,.570,.235))
    material("sunset",(.30,.19,.10),.34,.39,2.1,(1.,.548,.255))
    material("incandescent",(.42,.31,.16),.27,.25,7.25,(1.,.745,.493))
    material("ivory",(.31,.35,.39),.27,.41,5.62,(1.,.896,.734))
    material("diode",(.29,.33,.37),.24,.37,5.35,(.811,.905,1.))
    material("tiny",(.40,.28,.17),.24,.45,17.4,(1.,.663,.294))
    material("cool tiny",(.32,.34,.38),.24,.45,20.3,(.53,.69,1.))
    material("crown brass",(.34,.26,.19),.31,.46,9.6,(1.,.717,.415))
    material("street edge",(.33,.35,.37),.29,.41,3.64,(1.,.818,.604))
    material("hotel seam",(.41,.32,.20),.31,.48,3.41,(1.,.655,.295))
    material("fin tip",(.34,.30,.21),.28,.45,3.48,(1.,.785,.501))
    material("rib inset",(.37,.31,.23),.24,.33,7.83,(1.,.775,.473))
    material("terrace cove",(.401,.402,.422),.32,.18,6.42,(.93,.962,1.))
    material("terrace lip",(.372,.381,.395),.32,.18,5.11,(1.,.926,.83))
    material("soffit",(.212,.233,.24),.55,.23,.026,(.804,.846,.91))
    material("jade wash",(.05,.18,.192),.37,.16,.36,(.21,.766,.83))
    material("table linen",(.433,.338,.252),.42,.19,.154,(1.,.777,.563))
    material("pool white",(.29,.33,.37),.24,.37,2.81,(.82,.90,1.))
    material("atrium roof",(.31,.32,.35),.23,.37,1.42,(.803,.883,1.))
    material("dark slab",(.113,.122,.131),.42,.38,.010,(.73,.77,.89))
    material("brushed chrome",(.202,.251,.283),.32,.62,.022,(.62,.72,.86))
    material("sun glass",(.035,.039,.058),.095,.51,.007,(.39,.48,.63))
    material("cobalt",(.024,.042,.061),.154,.37,.014,(.225,.5,.708))
    material("bronze glass",(.047,.044,.037),.19,.445,.009,(.831,.623,.473))
    material("behind curtain",(.052,.054,.060),.485,.26,.042,(.61,.58,.49))
    material("lining",(.171,.096,.040),.735,.06,.073,(1.,.542,.199))
    material("grille",(.033,.041,.047),.425,.67,.011,(.64,.77,.83))
    material("store brass",(.168,.092,.046),.43,.45,.159,(1.,.514,.141))
    material("sunlit wood",(.328,.242,.171),.42,.17,.53,(1.,.598,.23))
    material("pearl",(.28,.33,.35),.385,.24,.408,(.688,.843,1.))
    material("film grey",(.087,.098,.104),.38,.24,.079,(.62,.81,1.))
    material("cafe amber",(.212,.113,.060),.22,.24,1.36,(1.,.589,.28))
    material("rail pin",(.226,.165,.084),.28,.46,11.8,(1.,.766,.439))
    material("cyan sign",(.12,.23,.30),.26,.38,4.7,(.238,.757,1.))
    material("bluestone",(.035,.055,.072),.40,.21,.027,(.39,.63,1.),.011)
    material("cream",(.44,.40,.35),.49,.11,.071,(1.,.847,.68),.009)
    material("vein",(.11,.122,.15),.32,.49,.089,(.86,.96,1.))
    material("blackened",(.035,.025,.019),.46,.36,.009,(1.,.52,.29))
    material("slate",(.035,.041,.047),.58,.22,.028,(1.,.79,.59),.014)
    material("shade",(.233,.189,.155),.59,.01,.24,(1.,.677,.39))
    material("porcelain",(.72,.61,.49),.32,.1,.40,(1.,.794,.52))
    material("leaf shadow",(.025,.052,.014),.83,.01,.018,(.37,.53,.11))
    material("street canopy",(.041,.12,.021),.72,.02,.057,(.601,.75,.17))
    material("uplighted",(.115,.171,.034),.71,.02,.159,(.9,.86,.31))
    material("glass wall",(.024,.061,.076),.116,.32,.024,(.25,.64,.83))
    material("shopfront",(.023,.037,.061),.083,.33,.008,(.16,.5,.72))
    # The following finishes and lenses are exclusive to the waterfront.
    material("retail shadow",(.018,.027,.035),.58,.06,.006,(.36,.68,.8))
    material("retail oak",(.21,.106,.041),.36,.18,.018,(1.,.483,.19),.005)
    material("retail silk",(.48,.327,.193),.39,.13,.029,(1.,.693,.363))
    material("retail ivory",(.493,.482,.433),.35,.12,.022,(.79,.873,1.))
    material("retail green",(.015,.125,.129),.26,.37,.052,(.134,.626,.78))
    material("retail cobalt",(.016,.032,.083),.29,.21,.057,(.19,.42,1.))
    material("retail plum",(.099,.028,.035),.57,.043,.036,(1.,.241,.159))
    material("retail cove",(.27,.238,.179),.46,.13,.203,(1.,.67,.32))
    material("retail louvre",(.3,.184,.085),.32,.66,.029,(1.,.577,.19))
    material("lit recess",(.31,.192,.08),.41,.42,.342,(1.,.524,.12))
    material("gilded frame",(.55,.384,.243),.23,.56,3.89,(1.,.646,.272))
    material("shop blue",(.095,.24,.25),.28,.11,7.47,(.146,.785,1.))
    material("shop frosted",(.28,.31,.37),.24,.26,8.34,(.78,.919,1.))
    material("shop filament",(.34,.229,.134),.23,.38,8.81,(1.,.596,.192))
    material("arcade glazing",(.022,.053,.056),.055,.46,.004,(.165,.51,.72))
    material("showcase glazing",(.039,.036,.053),.078,.59,.008,(.313,.484,.64))
    # Mostly reflected colour. Let the nearby fixtures model the returns.
    material("wadi",(.394,.244,.128),.76,.018,.011,(1.,.558,.243),.009)
    material("wadi joint",(.148,.093,.059),.74,.01,.006,(1.,.532,.209))
    material("wadi ochre",(.338,.174,.062),.81,.02,.008,(1.,.442,.156),.012)
    material("wadi lime",(.56,.417,.258),.69,.022,.014,(1.,.695,.34),.006)
    material("wadi grain",(.485,.327,.193),.64,.02,.014,(1.,.587,.25),.009)
    material("wadi shade",(.184,.077,.024),.65,.046,.011,(1.,.42,.15),.008)
    material("cedar",(.085,.031,.015),.39,.05,.006,(1.,.36,.152),.003)
    material("teak",(.171,.066,.028),.32,.08,.008,(1.,.452,.182),.004)
    material("washed brass",(.281,.138,.042),.273,.682,.007,(1.,.461,.219),.002)
    material("black steel",(.022,.023,.024),.27,.721)
    material("reed shade",(.33,.191,.081),.61,.024,.01,(1.,.52,.201),.003)
    material("saffron linen",(.369,.124,.024),.75,0.,.018,(1.,.339,.076),.002)
    material("saffron bulb",(.32,.235,.097),.27,.096,11.8,(1.,.537,.113))
    material("frost lantern",(.31,.20,.096),.23,.21,3.68,(1.,.529,.163))
    material("souk inset",(.08,.054,.034),.231,.38,.074,(.97,.457,.169))
    material("bronze frame",(.28,.152,.071),.368,.58,.013,(1.,.53,.196),.004)
    material("beach stone",(.36,.313,.23),.48,.11,.017,(.88,.732,.59),.012)
    material("riverstone",(.077,.071,.066),.318,.212,.007,(.857,.848,.811),.009)
    material("old pier",(.134,.117,.096),.46,.084,.014,(.733,.706,.684),.018)
    material("slate window",(.036,.092,.109),.103,.43,.011,(.324,.595,.872))
    material("lamp aqua",(.075,.178,.198),.214,.24,8.42,(.145,.759,1.))
    material("pier ivory",(.422,.379,.312),.29,.202,5.64,(1.,.85,.638))
    material("pier reed",(.115,.186,.057),.663,.02,.012,(.58,.861,.275))
    material("frond",(.058,.118,.031),.57,.03,.012,(.376,.75,.196))
    material("backlit frond",(.123,.175,.031),.61,.03,.043,(.725,.83,.21))
    material("leaf tip",(.269,.221,.088),.67,.02,.022,(.925,.72,.204))
    material("date trunk",(.17,.106,.06),.684,.05,.023,(.838,.611,.264),.016)
    material("mirror lintel",(.077,.082,.094),.165,.762,.012,(.649,.747,.916))
    material("tower slate",(.043,.081,.105),.171,.467,.020,(.301,.603,.91))
    material("tower smoke",(.068,.081,.103),.158,.426,.013,(.685,.745,.822))
    material("tower silver",(.28,.30,.32),.287,.654,.042,(.54,.68,.86))
    material("tower cream",(.417,.356,.232),.347,.344,.043,(.887,.748,.575))
    material("tower shade",(.105,.083,.061),.68,.025,.045,(1.,.619,.396))
    material("blue drape",(.097,.135,.16),.74,.031,.058,(.432,.618,.87))
    material("souk pane",(.018,.038,.044),.069,.515,.004,(.229,.502,.66))
    material("tower pane",(.04,.066,.079),.083,.69,.008,(.333,.502,.691))
    material("tower rail",(.031,.084,.109),.129,.58,.013,(.346,.668,.821))
    material("warm glass",(.051,.044,.032),.088,.51,.01,(.78,.557,.391))
    material("retail mirror",(.104,.112,.139),.098,.796,.009,(.561,.732,.836))
    material("retail pearl",(.483,.388,.263),.41,.307,.043,(1.,.692,.407),.004)
    material("rib uplight",(.49,.296,.093),.39,.26,1.664,(1.,.488,.106))
    material("rib glint",(.36,.192,.073),.313,.542,.17,(1.,.524,.167))
    material("dining cool",(.124,.262,.231),.169,.115,1.68,(.181,.853,1.))
    material("dining opal",(.31,.322,.339),.214,.148,2.48,(.747,.854,1.))
    material("dining amber",(.342,.153,.098),.226,.111,2.36,(1.,.431,.119))
    # Finite diffuser surfaces on the actual fitted equipment. Separate
    # photometric proxies at the mouths of the fittings handle direct light.
    material("apricot lens",(.39,.266,.134),.244,.143,15.5,(1.,.515,.145))
    material("white lens",(.349,.367,.396),.304,.126,18.,(.803,.896,1.))
    material("opal lens",(.457,.386,.256),.277,.205,13.7,(1.,.775,.437))
    material("peacock lens",(.098,.228,.302),.214,.151,16.2,(.135,.702,1.))
    material("shade lining",(.449,.336,.202),.463,.06,.119,(1.,.579,.269))
    material("cool lining",(.178,.254,.271),.39,.18,.081,(.419,.717,1.))
    material("apricot glass",(.18,.095,.04),.18,.24,1.42,(1.,.395,.105))
    material("quay brass",(.315,.253,.143),.27,.681,.033,(1.,.616,.283))
    material("violet opal",(.229,.198,.256),.36,.34,1.175,(.701,.468,1.))
    # Object coordinates are metres at this site. A slow mineral variation
    # runs through the stone as well as the finer grain of the actual faces.
    for key in ("wadi","wadi lime","wadi grain","wadi ochre","beach stone",
                "old pier","riverstone","date trunk","teak","bronze frame",
                "retail pearl","tower slate","tower smoke","tower silver"):
        m=out[key]
        rgb=m.diffuse_color[:3]
        nt=m.node_tree
        node=nt.nodes.new
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        coords=node("ShaderNodeTexCoord")
        vein=node("ShaderNodeTexNoise")
        vein.inputs["Scale"].default_value=.237 if key.startswith("tower") else .71
        vein.inputs["Detail"].default_value=4.
        vein.inputs["Roughness"].default_value=.644
        nt.links.new(coords.outputs["Object"],vein.inputs["Vector"])
        tint=node("ShaderNodeValToRGB")
        dark,light=tint.color_ramp.elements
        dark.position=.186
        dark.color=(rgb[0]*.511,rgb[1]*.496,rgb[2]*.46,1.)
        light.position=.79
        light.color=(rgb[0]*1.20,rgb[1]*1.24,rgb[2]*1.349,1.)
        nt.links.new(vein.outputs["Fac"],tint.inputs["Fac"])
        nt.links.new(tint.outputs["Color"],bs.inputs["Base Color"])
    # Thin panes transmit the physical display recess and its furniture,
    # with a larger reflection fraction at grazing angles.
    for key,ratio in (("glass wall",.18),("shopfront",.09),
                      ("arcade glazing",.032),("showcase glazing",.119),
                      ("souk pane",.066),("warm glass",.12),
                      ("tower pane",.187),("tower rail",.27)):
        nt=out[key].node_tree
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        target=next(n for n in nt.nodes if n.type=="OUTPUT_MATERIAL")
        mix=nt.nodes.new("ShaderNodeMixShader")
        transparent=nt.nodes.new("ShaderNodeBsdfTransparent")
        transparent.inputs["Color"].default_value=(.80,.865,.97,1.)
        if key in ("arcade glazing","showcase glazing","souk pane","warm glass"):
            transparent.inputs["Color"].default_value=(.946,.966,.991,1.)
        facing=nt.nodes.new("ShaderNodeFresnel")
        facing.inputs["IOR"].default_value=1.50
        blend=nt.nodes.new("ShaderNodeMath")
        blend.operation="ADD"
        blend.inputs[1].default_value=ratio
        blend.use_clamp=True
        nt.links.new(facing.outputs[0],blend.inputs[0])
        nt.links.new(blend.outputs[0],mix.inputs[0])
        nt.links.new(transparent.outputs[0],mix.inputs[1])
        nt.links.new(bs.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],target.inputs["Surface"])
    for key,colour in (("flax",(1.,.696,.417)),("tungsten",(1.,.441,.142)),
                       ("opal",(.903,.924,1.)),("blue",(.40,.677,1.)),
                       ("honey",(1.,.55,.238)),("sky",(.65,.865,1.))):
        for i,strength in enumerate((.067,.201,.61,1.58,3.8,10.0,27.,57.)):
            material(key+str(i),(.066,.075,.085),.20,.245,strength,colour)
    return out


class Batch:
    """Collect architectural components as dimensioned meshes in a single district."""
    def __init__(self,district,title):
        self.ctx=district
        self.title=title
        self.mats={}
        self.verts=[]
        self.faces=[]
        self.indices=[]

    def face(self,key,*vertices):
        if key not in self.ctx.mat:raise ValueError(f"Non-material on waterfront geometry {key!r}")
        if len(vertices)<3:
            return
        j=len(self.verts)
        self.verts.extend(vertices)
        self.faces.append(tuple(range(j,j+len(vertices))))
        self.indices.append(self.mats.setdefault(key,len(self.mats)))

    def lid(self,P,z,key):
        self.face(key,*(xyz(p,z) for p in P))

    def join(self,P,z,Q,h,key):
        for (p,q),(r,s) in zip(cycle(P),cycle(Q)):
            self.face(key,xyz(p,z),xyz(q,z),xyz(s,h),xyz(r,h))

    def skin(self,P,z,h,key):
        self.join(P,z,P,h,key)

    def solid(self,P,z,h,key,top=None,under=False):
        self.skin(P,z,h,key)
        self.lid(P,h,top or key)
        if under:
            self.lid(P[::-1],z,key)

    def bar(self,a,b,z,h,width,key):
        if abs(b-a)<.003:
            return
        u=unit(b-a)
        v=u*(.5j*width)
        self.solid([a-v,b-v,b+v,a+v],z,h,key,under=True)

    def post(self,p,z,h,r,key,n=8,end=None,q=None):
        lo=circle(p,r,n)
        hi=circle(q if q is not None else p,end if end is not None else r,n)
        self.join(lo,z,hi,h,key)
        self.lid(hi,h,key)

    def lip(self,P,z,h,d,key,outer=None):
        Q=outer if outer is not None else expand(P,d)
        self.join(P,z,Q,z,key)
        self.skin(Q,z,h,key)
        self.join(Q,h,P,h,key)
        return Q

    def line(self,a,b,z,h,key):
        self.face(key,xyz(a,z),xyz(b,z),xyz(b,h),xyz(a,h))

    def finish(self):
        if not self.faces:
            return
        mesh=bpy.data.meshes.new(self.title)
        mesh.from_pydata(self.verts,[],self.faces)
        for k in self.mats:
            mesh.materials.append(self.ctx.mat[k])
        mesh.polygons.foreach_set("material_index",self.indices)
        mesh.update()
        obj=bpy.data.objects.new(self.title,mesh)
        self.ctx.coll.objects.link(obj)
        obj["Geodata"]=CREDIT
        self.ctx.faces+=len(self.faces)
        self.verts.clear()
        self.faces.clear()
        self.indices.clear()
        return obj


class District:
    def __init__(self):
        self.w,self.t,self.points=read_map()
        self.coll=bpy.data.collections.new("Dubai · Downtown and fountain basin")
        bpy.context.scene.collection.children.link(self.coll)
        self.coll["Geodata"]=CREDIT
        self.coll["Datum"]="25.197220, 55.274155. +X east, +Y north, metres"
        self.mat=palette()
        self.faces=0

    def poly(self,k):
        return ring(self.w[k])

    def batch(self,title):
        return Batch(self,title)


def room(R,occupancy,warmth,commercial=False):
    if R.random()>occupancy:
        return R.choice(("glass","glass","smoke","spandrel","aqua"))
    colour=R.choice(("honey","flax","flax","tungsten")) if R.random()<warmth else R.choice(("opal","blue","sky","opal"))
    f=R.random()
    level=(0 if f<.23 else 1 if f<.48 else 2 if f<.78 else 3 if f<.95 else 4)
    return colour+str(level+int(commercial))


def blinds(b,p,q,n,low,high,key,R):
    """An inside blind leaves a variable clear opening under a shadowed reveal."""
    width=abs(q-p)
    u=unit(q-p)
    height=high-low
    opening=R.uniform(.21,.73)
    left=R.random()<.52
    edge=lerp(p,q,opening if left else 1.-opening)
    tint=R.choice(("behind curtain","bronze glass","smoke","dark slab","lining"))
    a,r=(p,edge) if left else (edge,q)
    b.line(a+n*.008,r+n*.008,low,high,tint)
    b.line(edge-.019*u+n*.011,edge+.019*u+n*.011,low,high,"grille")
    s,t=(r,q) if left else (p,a)
    if width>.8:
        b.line(s+n*.012,t+n*.012,high-height*R.uniform(.026,.12),high,
               key[:-1]+str(min(4,int(key[-1])+1)))
    if R.random()<.28:
        b.line(p+n*.018,q+n*.018,high-height*.26,high,"dark slab")


def suite(b,p,q,n,z,h,key,private,office,detail):
    """A recessed room behind a thin reflective curtain wall."""
    u=unit(q-p)
    H=h-z
    W=abs(q-p)
    # Continuous light varies within a room. The source is high and
    # recessed, with dimmer masonry, drapes and a low sill in front.
    grade=int(key[-1])
    group=key[:-1]
    warm=group in ("flax","tungsten","honey")
    behind=group+str(max(0,grade-1))
    panel=group+str(min(4,grade+1))
    line=group+str(min(5,grade+2))
    shade="tower shade" if warm else "blue drape"
    pane="warm glass" if warm else "tower pane"
    depth=detail.uniform(1.35,2.26) if private else detail.uniform(1.02,1.67)
    left=p-n*depth
    right=q-n*depth
    b.line(left,right,z,h,behind)
    b.line(left,p,z,h,shade)
    if detail.random()<.32:
        b.line(q,right,z,h,"tower smoke")
    b.face("tower shade",xyz(left,h),xyz(right,h),xyz(q,h),xyz(p,h))
    # Lamps at different depths and heights read through the rail as
    # narrow or broad highlights rather than a uniformly glowing pane.
    a=detail.uniform(.03,.28)
    c=detail.uniform(.68,.987)
    l=lerp(left,right,a)+n*.065
    r=lerp(left,right,c)+n*.065
    low=detail.uniform(.154,.49)
    b.line(l,r,z+H*low,h-H*.15,key)
    offset=n*depth*detail.uniform(.32,.67)
    b.line(l+offset,r+offset,h-H*.217,h-H*.131,line if office else panel)
    if grade>1 and detail.random()<.63:
        v=lerp(l,r,.26)+n*depth*.69
        b.line(v-u*.151,v+u*.151,z+.37*H,z+.59*H,line)
    if detail.random()<.66:
        f=.19+.345*detail.random()
        l,r=(p,lerp(p,q,f)) if detail.random()>.5 else (lerp(p,q,1.-f),q)
        b.line(l-n*.196,r-n*.196,z,h,shade)
        if W>1.2:
            b.line(l-n*.192,l+u*.108-n*.192,z,h,"behind curtain")
    b.line(p,q,z,h,pane)


def building(b,P,z,H,n,seed,*,trim="nickel",edge=.28,glass="glass",bay=2.05,balcony=0,
             lit=.40,warmth=.66,interior=False,heavy=False,accent=None,vista=False):
    """Curtain wall on a surveyed plan. Bands, mullion caps, spandrels and glass
    occupy distinct planes. Floors and adjoining rooms have correlated light."""
    R=Random(seed)
    dz=(H-z)/n
    near=seed in (2082,2077,2078,1515,1557,615,1047612084,1047612085,
                  723560002,723560003,723558047,723558400,532836514,934736560,
                  838984831,838984833,47516030,524929735)
    details=Random(seed+217093)
    if near:
        # Remove the solid outer shell. Real spandrels, room returns and
        # glazing enclose the floors, with a smaller core set inside.
        b.solid(shrink(P,.677),z,H-.174,"tower smoke","grille")
        b.lid(P,H,"road")
        b.lid(P[::-1],z,"tower smoke")
    else:
        b.solid(P,z,H,glass,"road",z>18)
    terrace=expand(P,balcony if balcony else edge)
    highrise=n>=18 or seed==1557
    office=seed in (532836514,934736560,47516030,256580757,1472040128)
    hotel=seed in (1515,1557,723558047,723558400,615,532855115,532833875)
    stacks=Random(51807+seed)
    dark_glass=stacks.choice(("sun glass","cobalt","bronze glass","glass"))
    metal=stacks.choice(("dark slab","brushed chrome","nickel"))
    locked=()
    if highrise:
        # A few breaks in the residential stack. Positions estimated from
        # apparent height and occupancy, with independent zones by property.
        k=stacks.randint(11,22)
        while k<n-3:
            locked+=(k,)
            k+=stacks.randint(13,24)
    for f in range(n):
        h=z+f*dz
        if near:
            b.lid(P,h+.054,"tower smoke")
        key=accent if accent and f in (n-1,0) else trim
        if highrise and f not in (n-1,0):
            key="grille" if f in locked else metal
            if near and f not in locked:
                key="tower silver" if office or f%7<4 else "tower cream"
        if balcony or heavy or f%4==0 or f==n-1:
            b.lip(P,h+.01,h+min(.34,dz*.08),0,key,outer=terrace)
        elif edge:
            b.skin(terrace,h+.04,h+.21,key)
        if balcony:
            guard=dark_glass if highrise else "guard"
            if near:
                guard="tower rail"
            b.skin(terrace,h+.30,h+dz*.255,guard)
            b.skin(terrace,h+dz*.255,h+dz*.255+.057,metal if highrise else "silver")
    if accent:
        b.lip(P,H-.17,H,edge+.20,accent)
    # Selectively dark mechanical floors and a different occupancy regime
    # for each identified property. Curtain width follows the adjacent room.
    density={1515:.334,1557:.307,2082:.224,2077:.383,2078:.387,
             723560002:.29,723560003:.308,723558047:.208,723558400:.231,
             1047612084:.428,1047612085:.347,532836514:.338,934736560:.294,
             47516030:.232,524929735:.278,615:.338}
    lit=density.get(seed,lit*(.53 if H-z>41 else .77))
    floor_use=[]
    for f in range(n):
        v=stacks.random()
        factor=(.092 if v<.12 else .41 if v<.3 else .83 if v<.55 else
                1.24 if v<.82 else 1.85)
        if not highrise:
            factor=stacks.uniform(.55,1.35)
        elif f in locked:
            factor=.01
        elif office and v>.91:
            factor=2.71
        floor_use.append(lit*factor)
    for j,(a,c) in enumerate(cycle(P)):
        u=unit(c-a)
        normal=-1j*u
        L=abs(c-a)
        if L<.34:
            if near:
                b.line(a,c,z,H,"tower smoke")
            continue
        presented=near and dot(normal,unit(CAM-(a+c)*.5))>-.02
        bays=max(1,round(L/bay))
        pitch=L/bays
        if presented:
            for index in range(0,bays,2 if office else 3):
                m=a+u*pitch*index+normal*.147
                spine(b,m,u,z+.11,H-.307,.082,.184,
                      "tower silver" if index%4 else "tower smoke")
        # On small facets keep the corner cap but avoid an inner rail that
        # traverses the adjacent panel.
        if heavy or j%2==0:
            b.solid(rectangle(a+normal*.066,u,.17 if heavy else .108,.21),
                    z+.01,H,trim)
        for k in range(1,bays):
            p=a+u*pitch*k
            if heavy or (k%4==0 and bay<2.8):
                b.solid(rectangle(p+normal*.092,u,.090 if heavy else .125,.19),
                        z,H,"silver" if heavy else trim)
        stack=stacks.uniform(.61,1.25)
        wings=[(stacks.uniform(.38,1.5) if highrise else 1.) for k in range((bays+2)//3)]
        if office and highrise:
            warmth=.31
        elif hotel:
            warmth=.72
        for f in range(n):
            h=z+dz*f
            a0=h+dz*(.11 if interior else .20)
            a1=h+dz*(.92 if heavy else .84)
            if near:
                mat="grille" if f in locked else "tower smoke" if (j+f//7)%4 else "tower slate"
                b.line(a,c,h,a0,mat)
                b.line(a,c,a1,h+dz,"tower slate" if office else mat)
                if presented and balcony and L>1.52:
                    for m in range(0,bays,3):
                        s=a+m*pitch*u+normal*.133
                        t=s+normal*(balcony-.109)
                        b.line(s,t,h+.28,h+dz*.763,"tower silver" if m%2 else "tower smoke")
                        b.line(t-u*.046,t+u*.046,h+.243,h+dz*.278,"tower silver")
                    if f%9 in (1,6) and j%3==0:
                        off=normal*(balcony+.044)
                        b.line(a+off,lerp(a,c,.57)+off,h+.168,h+.274,
                               "flax2" if (j+f)%7 else "sky3")
            key=None
            span=0
            if highrise and f in locked:
                for offset in (.22,.42,.67,.76):
                    b.line(a+.073*normal,c+.073*normal,h+dz*offset,h+dz*offset+.101,"grille")
            for k in range(bays):
                if span<=0:
                    span=R.choices((1,2,3,4,5),
                                   weights=(6,4,3,2,1) if office else (9,6,2,1,0))[0]
                    key=room(R,min(.94,floor_use[f]*stack*wings[k//3]),warmth,interior)
                    if highrise and not key[-1].isdigit():
                        key=dark_glass if R.random()<.70 else R.choice(("sun glass","cobalt","bronze glass"))
                span-=1
                left=a+u*pitch*k
                right=left+u*pitch
                inset=min(.048*pitch,.108)
                p=left+u*inset+normal*.044
                q=right-u*inset+normal*.044
                lo=a0
                if key[-1].isdigit() and R.random()<.18:
                    lo+=dz*R.uniform(.08,.37)
                if near:
                    b.line(left,right,a0-.028,lo+.011,"tower smoke")
                    b.line(left,p,lo,a1,"tower silver" if k%3==1 else "grille")
                    b.line(q,right,lo,a1,"tower smoke")
                if presented and key[-1].isdigit():
                    suite(b,p,q,normal,lo,a1,key,bool(balcony),office,details)
                elif presented and highrise:
                    tint=details.choice(("tower slate","tower smoke","cobalt","sun glass"))
                    b.line(p,q,lo,a1,tint)
                    if details.random()<.164:
                        b.line(p+normal*.026,q+normal*.026,a1-.22,a1,
                               "behind curtain" if office else "tower shade")
                else:
                    b.line(p,q,lo,a1,key)
                if not near and highrise and key[-1].isdigit() and R.random()<.62:
                    blinds(b,p,q,normal,lo,a1,key,R)
                if heavy and key[-1].isdigit() and R.random()<.42:
                    b.line(p+normal*.012,q+normal*.012,a1-.24,a1,
                           key[:-1]+str(min(5,int(key[-1])+1)))
                if vista and (k+f)%2==0 and pitch>1.35:
                    # Staggered projecting white balcony returns at Burj Vista.
                    s=normal*(balcony+.08)
                    A=left+s
                    B=right+s
                    b.face("lime",xyz(A,h+.3),xyz(A+u*.20,h+.3),
                           xyz(A+u*.66,h+dz),xyz(A+u*.44,h+dz))
                    b.face("lime",xyz(B-u*.20,h+.3),xyz(B,h+.3),
                           xyz(B-u*.44,h+dz),xyz(B-u*.66,h+dz))


def crown(b,P,z,H,axis,colour="sky3",trim="silver"):
    """Raked roof glazing. Fall across the plan in the long direction."""
    d=[dot(p,axis) for p in P]
    zs=[z+.1+(H-z-.1)*(q-min(d))/max(.01,max(d)-min(d)) for q in d]
    for i,(p,q) in enumerate(cycle(P)):
        h=zs[i]
        k=zs[(i+1)%len(P)]
        b.face("guard",xyz(p,z),xyz(q,z),xyz(q,k),xyz(p,h))
        N=max(1,round(abs(q-p)/2.4))
        u=unit(q-p)
        for j in range(N):
            t=j/N
            v=lerp(p,q,t)-.08j*u
            b.line(v,v+.16*u,z,lerp(h,k,t),trim)
        off=-.11j*u
        b.face(colour,xyz(p+off,h-.39),xyz(q+off,k-.39),xyz(q+off,k),xyz(p+off,h))
    b.face("nickel",*(xyz(p,h) for p,h in zip(P,zs)))


def spine(b,p,u,z,H,w,d,key,accent=None):
    b.solid(rectangle(p,u,w,d),z,H,key)
    if accent:
        b.line(p-u*(w*.45)-1j*u*(d*.5+.01),p+u*(w*.45)-1j*u*(d*.5+.01),z,H,accent)


def sky_view(d):
    b=d.batch("Address Sky View · terraced towers, bridge and cantilever")
    P=d.poly(1099630420)
    building(b,P,0,10,2,66,glass="aqua",bay=3.2,trim="silver",edge=.8)
    building(b,d.poly(1099630422),10,19.8,2,133,trim="lime",bay=2.3)
    for k,h,n in ((723558047,226,51),(723558400,221,50)):
        P=d.poly(k)
        building(b,P,9.97,h,n,k,glass="aqua",balcony=.70,lit=.43,
                 trim="silver",accent="sky2",warmth=.78)
        # Vertical ribs stop at the first setback.
        for a,u in along(P,7.5,True):
            spine(b,a-.58j*u,u,10,h,.32,.56,"silver","sky1")
        # The narrow luminous slot is on the outer edge of the concrete
        # return. The entire soffit stays opaque. The taller tower has the
        # closely spaced white bands in the available bridge references.
        step=2 if k==723558047 else 3
        for j in range(0,n,step):
            zh=9.97+(h-9.97)*(j+1)/n
            rim=b.lip(P,zh-.24,zh+.045,.76,"dark slab")
            key="opal2" if zh<142 else ("pool white" if k==723558047 else "atrium roof")
            b.skin(expand(rim,.018),zh-.12,zh+.022,key)
    # Each of these mapped parts is a crescent adjoining the next strip.
    # Holding the full footprint to 226 m prevents a stack of overlapping towers.
    for k,h in ((946921563,264),(946921564,257),(946921565,251),
                (946921566,246),(946921567,241),(946921568,236),(946921569,231),
                (934420755,228),(934420756,236)):
        P=d.poly(k)
        z=221 if k<940000000 else 226
        b.solid(P,z,h,"aqua","nickel")
        rim=b.lip(P,h-.33,h,.18,"brushed chrome")
        b.skin(expand(rim,.022),h-.14,h-.023,"diode" if k==946921563 else "pool white")
        for j in range(1,round((h-z)/4)):
            zh=z+j*4
            b.skin(expand(P,.10),zh,zh+.152,"dark slab" if j%2==0 else "opal2")
        # The linked pair appears slightly violet in the reverse lake
        # reference. Keep the leading edges white. The cooler colour sits
        # back in short glazed clerestories under a few of the roof lips.
        for i,(p,u) in enumerate(along(P,4.42,True)):
            if (i+k)%7 in (0,1,4) and dot(-1j*u,CAM-p)>0 and h-z>4.1:
                s=p-.091j*u
                b.line(s-u*1.268,s+u*1.268,h-2.842,h-.563,
                       "violet opal" if i%5 else "sky2")
        for p,u in along(P,2.3,True):
            spine(b,p-.04j*u,u,z,h-.5,.085,.13,"nickel")
    P=d.poly(723558399)
    b.solid(P,198,200,"silver","nickel",True)
    building(b,P,200,219,3,221138,glass="aqua",trim="silver",edge=.33,lit=.76,
             warmth=.65,heavy=True,accent="sky3")
    b.lip(P,198,198.38,.19,"brushed chrome")
    b.solid(P,219,220,"silver","marina")
    for h in (202.,210.25,218.7):
        rim=b.lip(P,h-.18,h+.19,.55,"brushed chrome")
        b.skin(expand(rim,.02),h+.02,h+.133,"pool white")
    deck=rectangle(-350.6+466.5j,unit(76+56j),70,5.8)
    b.solid(deck,220.03,220.5,"sky1","marina")
    Q=d.poly(934665040)
    b.solid(Q,212,220,"guard","nickel",True)
    for h in (212.,219.6):
        b.lip(Q,h,h+.23,.16,"sky2")
    b.finish()


def boulevard(d):
    b=d.batch("Kempinski The Boulevard · elliptical shoulders, fins and paired spires")
    building(b,d.poly(382072013),0,20,5,115,edge=.72,trim="lime",lit=.42,warmth=.91)
    low,mid,top=(d.poly(k) for k in (532836516,1588187547,1588187548))
    building(b,low,19.98,220,50,1515,glass="smoke",trim="lime",
             balcony=1.05,warmth=.83,lit=.46)
    building(b,mid,220,275,15,1557,glass="bronze glass",trim="dark slab",
             balcony=.86,warmth=.76,lit=.55)
    for p,u in along(low,7.5,True):
        spine(b,p-1.01j*u,u,20,220,.52,.56,"silver")
    # A stepped plant enclosure remains visible in the oblique photograph.
    # Set it back behind the independent projecting blade walls on both
    # fronts. The gaps at their tips are open all the way through the model.
    axis=unit(1-.294j)
    c=centre(top)
    def enclosure(P,sx,sy):
        return [c+axis*dot(p-c,axis)*sx+1j*axis*dot(p-c,1j*axis)*sy for p in P]
    lower=enclosure(mid,.77,.74)
    shoulder=enclosure(mid,.55,.71)
    core=enclosure(top,1.,.8)
    for plan,z,h in ((lower,274.98,292.8),(shoulder,292.77,305.),
                     (core,304.97,335.)):
        b.solid(plan,z,h,"sun glass","dark slab")
        b.lip(plan,h-.31,h,.13,"brushed chrome")
        for p,u in along(plan,3.32,True):
            spine(b,p-.08j*u,u,z,h-.35,.135,.20,"grille")
    for k in (1588187549,1588187550):
        P=d.poly(k)
        p=centre(P)
        b.join(P,334.5,shrink(P,.64),338.86,"brushed chrome")
        b.post(p,338.8,361.8,.451,"nickel",10,.275)
        b.post(p,361.78,369.7,.276,"silver",8,.163)
        b.post(p,369.66,370,.225,"opal4",8)
    boulevard_fins(b,low,mid,top)
    b.finish()


def plaza(d):
    b=d.batch("Boulevard Plaza · shared base and two tapered arches")
    building(b,d.poly(382096544),0,18,4,588,trim="lime",edge=1.0,bay=3.6,lit=.33)
    for k,H,n,axis in ((934736560,168,36,unit(1+.033j)),
                       (532836514,141,30,unit(1-.535j))):
        P=d.poly(k)
        c=centre(P)
        # The office towers have pointed arches across the short axis.
        spring=H*.67
        building(b,P,17.95,spring,round(n*.62),k,glass="aqua",
                 trim="nickel",edge=.20,lit=.31,warmth=.41)
        def profile(t):
            factor=max(.015,1-(.14*t+.86*t**2.22))
            return [c+axis*dot(p-c,axis)*(1-.043*t)+axis*1j*dot(p-c,1j*axis)*factor for p in P]
        last=P
        prev=spring
        for j in range(1,21):
            z=lerp(spring,H,j/20)
            Q=profile(j/20)
            b.join(last,prev,Q,z,"glass")
            for i,(a,q) in enumerate(cycle(Q)):
                if abs(q-a)<2.:
                    continue
                u=unit(q-a)
                nrm=-.13j*u
                div=max(1,round(abs(q-a)/2.25))
                for bay in range(1,div):
                    right=lerp(a,q,bay/div)+nrm
                    left=lerp(last[i],last[(i+1)%len(last)],bay/div)+nrm
                    b.face("vein",xyz(left,prev),xyz(left+u*.14,prev),
                           xyz(right+u*.14,z),xyz(right,z))
                    # Short groups of light behind the sloped crown. Avoid
                    # treating a fully glazed elevation as a solid dark panel.
                    if j<17 and j%2 and (i*7+(bay//3)*5+j*11+k)%29<5:
                        b.face("opal2" if (j+bay)%5 else "flax2",
                               xyz(left+u*.19,prev),xyz(left+u*1.76,prev),
                               xyz(right+u*1.76,z-.33),xyz(right+u*.19,z-.33))
            if j%2==0:
                b.lip(Q,z-.18,z,.16,"grille" if j<20 else "sky1")
            for i,p in enumerate(Q):
                b.post(last[i],prev,z,.18,"sky1" if i%3==0 else "nickel",5,.18,p)
            prev=z
            last=Q
        b.lid(last,H,"silver")
        for h in (spring-.54,spring-1.24,spring-2.45):
            b.lip(P,h,h+.23,.27,"nickel")
        for i in range(3):
            x=lerp(min(last,key=lambda p:dot(p,axis)),
                   max(last,key=lambda p:dot(p,axis)),.16+.34*i)
            b.solid(rectangle(x,axis,2.35,.37),H-.19,H+.39,"blackened")
            b.post(x,H+.34,H+.71,.086,"tungsten4",5)
        for p in P:
            spine(b,p,axis,18,spring,.26,.43,"silver")
    b.finish()


def rounded(P,r):
    Q=[]
    for i,p in enumerate(P):
        a=lerp(p,P[i-1],min(.34,r/abs(P[i-1]-p)))
        b=lerp(p,P[(i+1)%len(P)],min(.34,r/abs(P[(i+1)%len(P)]-p)))
        for j in range(7):
            t=j/6
            Q.append(lerp(lerp(a,p,t),lerp(p,b,t),t))
    return Q


def opera_district(d):
    b=d.batch("Address Residences Dubai Opera · paired sails")
    building(b,d.poly(636375464),0,17,4,888,edge=1.1,trim="silver",lit=.46)
    for k,H,n,axis in ((1047612084,260,65,unit(41.5+21.9j)),
                       (1047612085,230,55,unit(15.8+45.7j))):
        P=d.poly(k)
        building(b,P,16.8,H-15,n-5,k,glass="aqua",balcony=.79,
                 trim="silver",bay=1.82,lit=.38,warmth=.58,accent="flax2")
        crown(b,P,H-15,H,axis,"flax2")
        for z in (H-16.3,H-18.4,H-21.6):
            b.lip(P,z,z+.57,.98,"nickel")
        for a,q in cycle(P):
            u=unit(q-a)
            if abs(q-a)<26:
                continue
            for t in (.07,.92):
                p=lerp(a,q,t)-1.03j*u
                b.post(p,H-21,H-15.4,.16,"silver",8)
                b.post(p,H-15.4,H-14.91,.19,"honey4",6)
        for j,(a,q) in enumerate(cycle(P)):
            u=unit(q-a)
            for t in (.035,.51,.965) if abs(q-a)>30 else (.115,.885):
                p=lerp(a,q,t)-1j*u*.82
                spine(b,p,u,17,H-15,.63,.54,"silver","flax2" if t!=.51 else "bezel")
    b.finish()

    b=d.batch("Il Primo · curved glass shaft and mechanical crown")
    building(b,d.poly(1047612083),0,18,4,2024,trim="nickel",lit=.50,bay=2.6,edge=.86)
    P=d.poly(1047612082)
    building(b,P,17.9,330,75,2082,trim="nickel",glass="aqua",
             balcony=.56,lit=.35,warmth=.70,accent="sky2")
    for i,(p,u) in enumerate(along(P,6.6,True)):
        spine(b,p-.66j*u,u,18,330,.42,.50,"silver")
    # These folded silver fin caps carry the three long warm lines on the
    # concave principal elevation and their short return at the crown.
    for axis in (unit(21+42j),unit(-21-42j)):
        for t in (.13,.33,.66,.87):
            p=station(P,centre(P),axis,t,.83)
            spine(b,p,axis,17.8,331.,.37,.72,"silver")
            b.line(p-.422j*axis-axis*.078,p-.422j*axis+axis*.078,18,331.,"incandescent")
            p2=station(d.poly(1597871509),centre(P),axis,t,.19)
            b.post(p,331,342,.124,"ivory",6,.137,p2)
    for h in (111,216,312,327):
        b.lip(P,h,h+.92,.81,"nickel")
        b.lip(P,h+.92,h+1.16,.83,"flax4" if h>=216 else "flax2")
    Q=d.poly(1597871509)
    b.solid(Q,329.9,356,"glass","nickel")
    for i,(p,u) in enumerate(along(Q,1.65,True)):
        spine(b,p-.23j*u,u,330,356,.22,.49,"silver")
        spine(b,p-.23j*u,u,342,356,.40,.68,"silver","flax3" if i%3 else "flax4")
    b.lip(Q,355.49,356,.41,"ivory")
    b.finish()

    b=d.batch("Grande Signature Residences · lake terraces")
    P=rounded(d.poly(1047612077),8.8)
    building(b,P,0,270,70,2077,balcony=1.43,glass="smoke",
             trim="lime",lit=.42,warmth=.74,accent="flax2")
    c=centre(P)
    for side in (-1,1):
        for dy in (-14,-5,5,14):
            p=c+side*17+1j*dy
            spine(b,p,1j*side,0,270,.37,1.02,"lime","flax1")
        for y in (-25.,25.):
            p=c+side*16.77+1j*y
            spine(b,p,1j*side,14,270,.51,.39,"nickel","flax2")
        for z in (91.,178.,257.,266.):
            b.bar(c+side*17.03-23j,c+side*17.03+23j,z,z+.8,.26,"spandrel")
            b.bar(c+side*17.20-23j,c+side*17.20+23j,z+.70,z+.85,.09,"opal2")
    building(b,shrink(P,.87),270,279.2,2,279,trim="silver",edge=.37,accent="flax3")
    b.finish()


    b=d.batch("Opera Grand · elliptical balconies")
    P=d.poly(1047612078)
    building(b,P,0,241.2,65,2078,balcony=1.17,trim="lime",glass="glass",
             lit=.43,warmth=.72,accent="flax2")
    for p,u in along(P,7.15,True):
        spine(b,p-1.1j*u,u,0,241,.31,.4,"silver")
    b.join(P,241.2,shrink(P,.85),254.5,"aqua")
    b.join(shrink(P,.85),254.5,shrink(P,.66),266.6,"guard")
    b.lip(shrink(P,.66),266.05,266.6,.25,"flax3")
    for p,u in along(P,2.21,True):
        mid=lerp(centre(P),p,.85)
        q=lerp(centre(P),p,.66)
        b.post(p,241.2,254.5,.13,"nickel",5,.12,mid)
        b.post(mid,254.5,266.6,.12,"gold reveal",5,.114,q)
    for h in (258.5,261.5,264.5):
        b.lip(shrink(P,lerp(.85,.66,(h-254.5)/12.1)),h,h+.32,.18,"bezel")
    b.lid(shrink(P,.66),266.6,"silver")
    b.finish()

    b=d.batch("Forte · slab towers over the plaza")
    building(b,d.poly(382096515),0,12,3,382,trim="stone",edge=.90,lit=.51)
    for k,H,n in ((723560002,176,47),(723560003,281.3,67)):
        P=d.poly(k)
        building(b,P,11.8,H-6,n,k,trim="lime",bay=2.34,balcony=.96,lit=.45,
                 warmth=.73,accent="flax1")
        b.solid(shrink(P,.92),H-6,H,"nickel")
        b.lip(shrink(P,.92),H-.54,H,.21,"flax3")
        for p in P:
            b.post(p,12,H-6,.55,"lime",6)
        if k==723560003:
            for a,q in cycle(P):
                u=unit(q-a)
                p=a+u*1.52-1.52j*u
                r=q-u*1.52-1.52j*u
                picture_frame(b,p,r,14,H-.74,.71,"silver",1.1)
                picture_frame(b,p-.59j*u,r-.59j*u,16,H-.86,.181,"incandescent",.083)
                b.bar(p-.64j*u,r-.64j*u,H-51.2,H-50.83,.12,"incandescent")
                b.bar(p-.32j*u,r-.32j*u,H-6.33,H-.87,.31,"gold reveal")
                for i in range(1,16):
                    s=lerp(p,r,i/16)-.54j*u
                    spine(b,s,u,H-6.4,H-.8,.108,.23,"silver")
    b.finish()

    b=d.batch("Burj Vista · staggered two-storey balcony returns")
    building(b,d.poly(382072008),0,22,7,1212,trim="lime",bay=2.6,edge=.95,lit=.30)
    for k,H,n in ((838984831,254.6,59),(838984833,98.1,17)):
        P=d.poly(k)
        building(b,P,21.95,H-3.8,n,k,trim="lime",bay=3.28,balcony=1.49,
                 lit=.43,vista=True,warmth=.66)
        b.solid(shrink(P,.93),H-3.8,H,"lime","nickel")
        b.lip(shrink(P,.93),H-.36,H,.25,"sky3")
    b.finish()


def opera(d):
    b=d.batch("Dubai Opera · sloped faceted curtain wall, dhow canopy and rooftop")
    P=d.poly(475848632)
    c=centre(P)
    A=shrink(P,.90)
    R=Random(476)
    b.solid(A,0,2.2,"stone","travertine")
    b.solid(shrink(P,.67),1.9,34.5,"wood","nickel")
    for i,(a,q) in enumerate(cycle(P)):
        p,r=A[i],A[(i+1)%len(P)]
        steps=max(1,round(abs(a-q)/1.77))
        for j in range(steps):
            s=j/steps
            t=(j+1)/steps
            v,w=lerp(p,r,s),lerp(p,r,t)
            x,y=lerp(a,q,s),lerp(a,q,t)
            for f in range(5):
                z=2.2+f*5.56
                k=room(R,.67,.95,True) if f<=2 else room(R,.55,.69)
                b.face(k,xyz(lerp(v,x,f/5),z),xyz(lerp(w,y,f/5),z),
                       xyz(lerp(w,y,(f+1)/5),z+5.56),xyz(lerp(v,x,(f+1)/5),z+5.56))
            b.post(v,2.2,30,.11,"silver" if j%4==0 else "bronze",5,.11,x)
        u=unit(q-a)
        for j in range(1,25):
            z=2.2+j*1.112
            f=(z-2.2)/27.8
            s=lerp(p,a,f)-1j*u*.30
            t=lerp(r,q,f)-1j*u*.30
            b.bar(s,t,z-.065,z+.065,.50,"bezel" if j%5 else "flax2")
    # A continuous rolled edge over the faceted front. The several rings
    # establish real overhang, a soffit and a raised central restaurant.
    Q=expand(P,2.7)
    for k in range(4):
        A0=shrink(Q,1.0-k*.041)
        A1=shrink(Q,1.0-(k+1)*.041)
        for (a,p),(v,w) in zip(cycle(A0),cycle(A1)):
            def elev(x,i):
                t=(x.real-c.real)/68.
                return 31.3+5.9*t*t+.85*i
            za,zp,zv,zw=elev(a,k),elev(p,k),elev(v,k+1),elev(w,k+1)
            b.face("nickel",xyz(a,za),xyz(p,zp),xyz(w,zw),xyz(v,zv))
            if k==0:
                b.face("flax3",xyz(a,za-.47),xyz(p,zp-.47),xyz(p,zp),xyz(a,za))
                b.face("wood",xyz(a,za-1.7),xyz(p,zp-1.7),xyz(p,zp-.47),xyz(a,za-.47))
                b.face("bezel",xyz(a,za-1.7),xyz(lerp(a,c,.12),29.8),
                       xyz(lerp(p,c,.12),29.8),xyz(p,zp-1.7))
            if k==3:
                b.face("guard",xyz(v,30),xyz(w,30),xyz(w,zw),xyz(v,zv))
    b.solid(shrink(P,.831),29.3,35.4,"smoke","lime")
    building(b,shrink(P,.66),35.3,42.8,2,9982,trim="brass",edge=.35,
             glass="smoke",lit=.67,warmth=.94,interior=True)
    b.solid(shrink(P,.69),42.74,44,"silver","nickel",True)
    b.finish()


def surroundings(d):
    # Only measured plans. Choose one outline per shaft or use its mapped parts.
    for title,ids,terrace in (
        ("The Residences and Ramada · Burj Park side",
         (532833871,532833875,532833876,532833852),.86),
        ("Standpoint and The Lofts",
         (532836482,532836483,532855111,532855112,532855113),.75),
        ("Boulevard Heights, Burj Crown and the western return",
         (723559993,723559994,1472040127,1047612079,723560000,723559996),.72),
        ("Executive Towers and Taj Dubai",
         (399871025,399871028,399870245,399870575,399869762,532848582),0),
        ("Sofitel, Al Hikma, 48 Burj Gate and Sheikh Zayed Road",
         (532855114,532855115,532855116,525000568,532855118,1472040128,256580757),0),
        ("Emaar Square and Al Murooj",
         (47516514,47516512,47516513,47516511,47516510,47516520,
          385729971,385729972,385729970,385729973,385729969),0)):
        b=d.batch(title)
        for k in ids:
            P=d.poly(k)
            t=d.t[k]
            n=int(t["building:levels"])
            H=float(t.get("height",3.88*n))
            h=float(t.get("roof:height",max(2.0,H*.026)))
            building(b,P,0,H-h,n,k,trim="lime" if terrace else "nickel",balcony=terrace,
                     bay=2.66,lit=.29+(k%5)*.035,warmth=.77 if terrace else .42,
                     glass=("smoke","glass","aqua")[k%3])
            if t.get("roof:shape")=="skillion":
                crown(b,P,H-h,H,unit(P[1]-P[0]),"flax2")
            else:
                Q=shrink(P,.86)
                b.solid(Q,H-h,H,"nickel","road")
                b.lip(Q,H-.29,H,.18,("sky2","flax2","silver")[k%3])
            if k%3==1:
                for p,u in along(P,11.7,True):
                    spine(b,p-1j*u*max(.25,terrace),u,0,H-h,.29,.31,"silver","flax1")
        b.finish()
    b=d.batch("Kempinski Central Avenue · curved hotel")
    P=d.poly(106309509)
    building(b,P,0,182,42,615,glass="aqua",balcony=.94,lit=.56,warmth=.89,
             trim="lime",accent="flax2")
    crown(b,P,182,192,1j,"flax3")
    b.finish()
    b=d.batch("Wasl · twisted ceramic façade")
    P=rounded(d.poly(1472040129),8.5)
    c=centre(P)
    rng=Random(302)
    def plan(t):
        a=(t-.50)*radians(81)
        factor=complex(cos(a),sin(a))*(1-.09*sin(pi*t))
        return [c+factor*(p-c) for p in P]
    Q=plan(0)
    for j in range(64):
        front=plan((j+1)/64)
        z=j*302/64
        h=(j+1)*302/64
        for (a,p),(v,w) in zip(cycle(Q),cycle(front)):
            N=max(1,round(abs(a-p)/2.63))
            for i in range(N):
                low=lerp(a,p,i/N)
                high=lerp(v,w,i/N)
                b.face(room(rng,.34,.57),xyz(low,z),xyz(lerp(a,p,(i+1)/N),z),
                       xyz(lerp(v,w,(i+1)/N),h),xyz(high,h))
                u=unit(p-a)
                b.face("lime",xyz(low-.06j*u,z),xyz(low-.61j*u,z),
                       xyz(high-.61j*u,h),xyz(high-.06j*u,h))
        b.skin(expand(front,.21),h-.52,h,"silver" if j%12 else "flax2")
        Q=front
    b.lid(Q,302,"nickel")
    b.finish()


def arcade(b,a,q,z,h,depth,key="stone"):
    u=unit(q-a)
    n=-1j*u
    c=(a+q)*.5+n*depth
    N=12
    span=.425*abs(q-a)
    spring=z+(h-z)*.62
    b.solid(rectangle(a+n*depth,u,.33,.43),z,h,key)
    b.solid(rectangle(a+n*depth,u,.54,.59),spring-.16,spring+.13,"coping")
    b.solid(rectangle(a+n*depth,u,.44,.54),z,z+.34,"sandstone")
    for j in range(N):
        def curve(k):
            t=2*k/N-1
            return c+u*span*t, spring+(h-spring-.23)*(1-abs(t)**1.4)**.6
        p,zp=curve(j)
        r,zr=curve(j+1)
        b.face(key,xyz(p,zp),xyz(r,zr),xyz(r,h),xyz(p,h))
        b.face("brass",xyz(p,zp),xyz(p-n*.36,zp),xyz(r-n*.36,zr),xyz(r,zr))
        if j%2==0:
            b.post(p+n*.032,zp+.09,zp+.157,.042,"tiny",5)


def mall(d):
    b=d.batch("Dubai Mall · lake and Fashion Avenue façades")
    # The eastern return is outside the bulk map bbox. Two intermediate points
    # match way 1327211763 in eastern.osm, joining way 47515677 at both ends.
    P=ring(d.w[47515677]+[complex((x-SP[1])*100810,(y-SP[0])*110770)
        for x,y in ((55.2825636,25.1971966),(55.2825339,25.1971690))])
    # Cut the actual building shell back along the shop run. An extrusion
    # all the way out to the mapped frontage would bury the rooms in it.
    side=frontage(P,120-43j,259-54j)
    first=P.index(side[0])
    ordered=P[first:]+P[:first]
    if ordered[1]!=side[1]:
        ordered=ordered[:1]+ordered[:0:-1]
    cut=parallel(eased(side),-7.85)
    wing=frontage(P,262-44j,324-122j)
    # Continue the cut behind the old stone arcade. Preserve the return
    # at the corner where the first gallery meets the newer glazed store.
    behind=parallel(eased(wing),-6.94)
    shell=ring([side[0]]+cut+behind+ordered[ordered.index(wing[-1]):])
    b.solid(shell,0,20,"blackened","road")
    fashion_avenue(b,P)
    upper_store(b,P)
    southerly_front(b,P)
    b.finish()
    b=d.batch("Dubai Mall · eastern terrace")
    # 56.6 m two-floor glass frontage, with 18 folded screens at night.
    c=360.4-132.9j
    arc=lambda i,r: circle_point(c,r,radians(227)+(i/18-.5)*56.6/37.1)
    for i in range(18):
        a,q=arc(i,37.1),arc(i+1,37.1)
        u=unit(q-a)
        v=-1j*u
        b.line(a,q,8.74,19.74,"flax3" if i%6 else "opal2")
        b.line(a+.1*v,q+.1*v,14.15,14.61,"silver")
        b.post(a,8.74,19.74,.078,"nickel",8)
        for h in (8.5,19.55):
            b.bar(a+v*2.75,q+v*2.75,h,h+.30,5.5,"lime")
        b.line(a+v*5.5,q+v*5.5,8.8,9.91,"guard")
        b.bar(a+v*5.5,q+v*5.5,9.91,9.97,.096,"silver")
        for side in (-1,1):
            for k in range(3):
                p=a+v*(2.8+k*.27)+u*(side*.13)
                b.bar(p,p+v*1.27+u*(side*.21),9.,19.48,.065,"silver")
    b.finish()


def circle_point(c,r,a):
    return c+r*complex(cos(a),sin(a))


def deck(b,bounds,z,key):
    """Horizontal slabs with openings. Even-odd rule at each strip's midline."""
    segments=[]
    breaks=set()
    for P in bounds:
        for a,q in cycle(P):
            if abs(a.imag-q.imag)<.000001:
                continue
            breaks.update((a.imag,q.imag))
            if a.imag>q.imag:
                a,q=q,a
            segments.append((a,q))
    ys=sorted(breaks)
    def cross(a,q,y):
        return a.real+(q.real-a.real)*(y-a.imag)/(q.imag-a.imag)
    for y0,y1 in zip(ys,ys[1:]):
        ym=(y0+y1)/2
        E=sorted((cross(a,q,ym),cross(a,q,y0),cross(a,q,y1))
                 for a,q in segments if a.imag<ym<q.imag)
        for (_,x0,x1),(_,x2,x3) in zip(E[::2],E[1::2]):
            verts=ring([complex(x0,y0),complex(x2,y0),complex(x3,y1),complex(x1,y1)])
            if len(verts)>=3:
                b.lid(verts,z,key)


def fitting(b,p,z,u,target,h,width,height,watt,colour,key,label,spread=116.):
    """Closed metal tray, visible diffuser and a shadow-casting area source.

    The long axis follows the architectural tangent in the plane of the lens.
    Fit the emitting rectangle just outside the lip, on the aperture side.
    """
    centre=Vector(xyz(p,z))
    out=Vector(xyz(target-p,h-z)).normalized()
    flat=Vector(xyz(unit(u),0.))
    front=flat-out*flat.dot(out)
    if front.length<.001:
        front=Vector(xyz(unit(u)*1j,0.))
    X=front.normalized()
    Z=-out
    Y=Z.cross(X).normalized()
    def corners(w,r,k):
        return [tuple(centre+X*(a*w*.5)+Y*(t*r*.5)+out*k)
                for a,t in ((-1,-1),(-1,1),(1,1),(1,-1))]
    panel=corners(width,height,.0)
    lip=corners(width+.044,height+.038,.009)
    back=corners(width+.056,height+.047,-.085)
    b.face(key,*panel)
    b.face("black steel",*back[::-1])
    for j in range(4):
        k=(j+1)%4
        b.face("quay brass",panel[j],lip[j],lip[k],panel[k])
        b.face("black steel",lip[j],back[j],back[k],lip[k])
    data=bpy.data.lights.new("Shore · "+label,"AREA")
    data.shape="RECTANGLE"
    data.size=width
    data.size_y=height
    data.color=colour
    data.energy=watt*GAIN
    data.spread=radians(spread)
    data.use_shadow=True
    ob=bpy.data.objects.new("Shore · "+label,data)
    ob.location=centre+out*.018
    ob.rotation_euler=Matrix((X,Y,Z)).transposed().to_euler()
    b.ctx.coll.objects.link(ob)


def stone_course(b,a,q,z,h,D,material="wadi",depth=.22,tiles=4,shift=0.):
    """A real backing and separate laid stone faces, with dark recessed joints."""
    u=unit(q-a)
    n=-1j*u
    b.bar(a+n*(D-depth*.64),q+n*(D-depth*.64),z,h,depth*.69,"wadi joint")
    cuts=[0.]+[(i+shift)/tiles for i in range(tiles+1) if 0.<(i+shift)/tiles<1.]+[1.]
    for j,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        v=n*(D-depth*.5+.005*(j%3))
        p=lerp(a,q,lo)+v+u*.011
        r=lerp(a,q,hi)+v-u*.011
        b.bar(p,r,z+.009,h-.011,depth,material)


def lantern(b,p,z,s=1.,kind="frost lantern"):
    """Shrouded brass lantern with an inset lens."""
    b.post(p,z,z+.113*s,.051*s,"washed brass",8,.162*s)
    b.post(p,z+.113*s,z+.147*s,.181*s,"black steel",8)
    b.post(p,z+.141*s,z+.433*s,.135*s,kind,8,.139*s)
    for a in range(0,8,2):
        loc=circle_point(p,.145*s,a*pi/4.)
        b.post(loc,z+.133*s,z+.456*s,.014*s,"washed brass",5)
    b.post(p,z+.434*s,z+.489*s,.188*s,"black steel",8)
    b.post(p,z+.489*s,z+.643*s,.162*s,"washed brass",8,.029*s)


def souk_arch(b,a,q,z,h,D,upper,lit):
    """A pointed arch with thick lining, bevelled face and separate stone ring."""
    u=unit(q-a)
    n=-1j*u
    mid=(a+q)*.5
    span=abs(q-a)*(.332 if upper else .34)
    ring_width=.178 if upper else .214
    H=h-z
    spring=z+.517*H
    apex=h-(.407 if upper else .524)
    toe=.132 if upper else .21
    # Front/rear jamb, stone base and projecting band at the spring line.
    for sign in (-1.,1.):
        leg=mid+sign*span*u
        end=mid+sign*abs(q-a)*.5*u
        b.bar(leg+n*(D-.437),end+n*(D-.437),z,h,.874,"wadi")
        b.bar(leg+n*(D-.366),leg+n*(D-.366)+u*sign*ring_width,
              z+toe,spring,.874,"wadi lime")
        b.bar(leg+n*(D-.36),end+n*(D-.36),z,z+toe,1.076,"wadi grain")
        b.bar(leg+n*(D-.36),end+n*(D-.36),spring-.129,spring+.023,
              1.079,"wadi lime")
        b.bar(leg+n*(D-.352),end+n*(D-.352),spring-.182,spring-.131,
              1.013,"wadi shade")
        x=leg+u*sign*.064+n*(D+.09)
        b.post(x,z+toe,spring-.167,.056,"wadi grain",8)
        if lit and sign==1:
            lantern(b,leg+u*.30+n*(D+.259),z+.94,.73)
    # Sweep the masonry over the void. Each face has an actual soffit.
    # A pair of off-centre circular arcs gives a pointed central meeting.
    cut=.297*span
    radius=span+cut
    def profile(t,swell=0.,offset=0.):
        r=radius+swell
        dx=(span+swell)*t
        factor=sqrt(max(0.,r*r-(abs(dx)+cut)**2))/sqrt(radius*radius-cut*cut)
        return xyz(mid+u*dx+n*(D+offset),spring+(apex-spring)*factor)
    count=24
    for i in range(count):
        left=2.*i/count-1.
        right=2.*(i+1)/count-1.
        lo=profile(left)
        hi=profile(right)
        L=profile(left,0.,-.867)
        R=profile(right,0.,-.867)
        b.face("wadi shade",L,R,hi,lo)
        b.face("wadi",lo,hi,(hi[0],hi[1],h),(lo[0],lo[1],h))
        b.face("wadi ochre",R,L,(L[0],L[1],h),(R[0],R[1],h))
        dl=left+.0022
        dr=right-.0022
        A=profile(dl,.011,.012)
        B=profile(dr,.011,.012)
        C=profile(dr,.057,.079)
        F=profile(dl,.057,.079)
        b.face("wadi lime",A,B,C,F)
        out=ring_width+(.046 if i in (11,12) else 0.)
        G=profile(dl,out,.079)
        E=profile(dr,out,.079)
        b.face(("wadi grain","wadi lime","wadi grain","wadi")[i%4],F,C,E,G)
        b.face("wadi shade",G,E,profile(dr,out,.01),profile(dl,out,.01))
        if lit and i%3==1:
            x,y,k=profile(.5*(dl+dr),out+.019,.119)
            b.post(complex(x,y),k-.034,k+.034,.038,"saffron bulb",6)


def railing(b,a,q,z,key="black steel",wood=False):
    u=unit(q-a)
    n=-1j*u
    N=max(2,round(abs(q-a)/.139))
    b.bar(a,q,z+.073,z+.153,.069,key)
    b.bar(a,q,z+.791,z+.841,.058,key)
    b.bar(a,q,z+.988,z+1.067,.121,"teak" if wood else "washed brass")
    for i in range(N):
        p=lerp(a,q,i/N)
        if i%9==0:
            b.solid(rectangle(p,u,.078,.107),z,z+1.01,key)
            b.solid(rectangle(p,u,.113,.129),z+.918,z+.972,"washed brass")
        else:
            b.post(p,z+.114,z+1.014,.016 if not wood else .024,key,5)
        if wood and i%2:
            b.post(p,z+.263,z+.421,.045,"teak",6,.028)
            b.post(p,z+.421,z+.536,.027,"teak",6,.043)
    b.bar(a+n*.048,q+n*.048,z+.909,z+.937,.027,key)


def souk_room(b,a,q,z,h,D,j,f,R):
    """Individual recessed rooms around the corner and behind the gallery."""
    u=unit(q-a)
    n=-1j*u
    c=(a+q)*.5
    H=h-z
    W=abs(q-a)
    blue=f==0 and j in (3,9)
    active=blue or (f<2 and j%6!=3) or (f>1 and (j+3*f)%7 in (1,6))
    door=f<2 and (f==1 or j%3==0)
    thresh=D-(1.35 if f>1 else 1.67)-.221*((j+f)%3)
    back=-4.86
    # A visible return on either end, with a recessed stone skirt.
    b.bar(a+n*back,q+n*back,z,h,.169,
          "slate window" if blue else "wadi shade" if active else "retail shadow")
    b.bar(a+n*back,a+n*thresh,z,h,.164,"teak" if f<2 else "wadi ochre")
    b.bar(a+n*(thresh-.123),q+n*(thresh-.123),z,z+.154,.318,"wadi grain")
    for side in (.031,.958):
        pos=lerp(a,q,side)
        b.bar(pos+n*thresh,pos+n*(D-.49),z,h,.163,"wadi ochre")
    for k in range(4):
        p=lerp(a,q,k/4)+n*thresh
        r=lerp(a,q,(k+1)/4)+n*thresh
        if door and k in (1,2):
            hinge=p if k==1 else r
            tip=hinge-n*.83+u*(.24 if k==1 else -.24)
            b.line(hinge,tip,z+.162,z+H*.726,"souk pane")
            spine(b,tip,u,z+.139,z+H*.727,.071,.094,"cedar")
            b.line(p,r,z+H*.724,h-.169,"warm glass")
        else:
            b.line(p,r,z+.134,h-.169,"souk pane" if active else "warm glass")
            spine(b,p+n*.03,u,z+.127,h-.146,.071,.082,"cedar")
        b.bar(p+n*.051,r+n*.051,z+H*.713,z+H*.738,.118,"teak")
    if active:
        # Stone counters and display shelving are separate from the glass.
        shelf=c+n*(back+.36)
        for k in range(3):
            high=z+H*(.29+.141*k)
            b.bar(shelf-u*.39*W,shelf+u*.39*W,high,high+.078,.59,"teak")
            if k in (1,2) and f<2:
                b.bar(shelf-u*.37*W+n*.272,shelf+u*.368*W+n*.272,
                      high-.071,high-.011,.076,"lamp aqua" if blue else "flax3")
            for i in range(4):
                x=shelf+(i-1.45)*u*.15*W+n*.201
                b.post(x,high+.08,high+R.uniform(.157,.361),R.uniform(.053,.095),
                       R.choice(("brass","retail ivory","glass","cedar")),7,.052)
        desk=c-u*.067*W+n*(thresh-1.2)
        b.solid(rectangle(desk,u,W*.61,.784),z,z+.84,"teak","retail ivory")
        b.bar(desk-u*.32*W,desk+u*.32*W,z+.84,z+.915,.834,"retail pearl")
        b.bar(desk-u*.29*W+n*.39,desk+u*.29*W+n*.39,z+.54,z+.624,.074,
              "dining cool" if blue else "retail cove")
        source=c+n*(back+1.39)
        if f<2:
            shop_spot(b,source,h-.24,shelf,z+H*.4,57. if f==0 else 36.,
                      (.19,.743,1.) if blue else (1.,.603,.257),73.)
        base=z+H*.61
        b.post(desk,base+.52,h-.015,.018,"black steel",6)
        lantern(b,desk,base,.891 if f<2 else .624,"dining cool" if blue else "frost lantern")
        if f<2:
            # The outer counter needs a source inside the arcade. The deep
            # shelf lamp can be hidden completely by the row of stone piers.
            col=(.141,.708,1.) if blue else (1.,.669,.302) if f else (1.,.443,.111)
            lens="peacock lens" if blue else "opal lens" if f else "apricot lens"
            fitting(b,c+n*(thresh-.38)-u*.32,h-.327,u,desk,z+1.,
                    W*.47,.235,87.+23.*((j*3+f)%4),col,lens,"Souk counter",99.)
            # Plaster return beside the display catches the edge of the wash.
            p=lerp(a,q,.10 if j%3 else .895)
            b.bar(p+n*(thresh-.15),p+n*(thresh-1.731),z+.26,h-.419,.117,
                  "cool lining" if blue else "shade lining")
            if blue or j in (4,6,7,10):
                p=c+u*.294*W+n*(thresh-.51)
                b.solid(rectangle(p,u,.613,.472),z+.17,z+.933,"teak","wadi lime")
                b.post(p,z+.94,z+1.49,.131,"washed brass",9,.08)
                b.bar(p-u*.348+n*.234,p+u*.348+n*.234,z+.563,z+.881,.036,
                      "dining cool" if blue else "apricot glass")
                b.post(p,z+1.51,z+1.863,.15,lens,11,.09)
        else:
            # High windows are a quieter secondary group. Retain recesses
            # and avoid a row of equally bright squarish window panes.
            fitting(b,c+n*(thresh-.267),h-.274,u,c+n*(thresh-1.13),z+.913,
                    .861,.153,34.+9.*(j%3),(1.,.719,.375),"opal lens","Upper room")
    elif (j+f)%3!=1:
        for k in range(7):
            x=lerp(a,q,.103+.058*k)+n*(thresh-.21)
            spine(b,x,u,z+.17,h-.21,.174,.148,"tower shade" if f!=2 else "slate window")
    if f==2:
        # Set smaller dark window lights in a much wider field of plaster.
        for t in (0.,.69):
            p=lerp(a,q,t)+n*(D-.279)
            b.bar(p,p+u*(W*.31),z,h,.584,"wadi")
        p=lerp(a,q,.30)+n*(D-.285)
        r=lerp(a,q,.70)+n*(D-.285)
        b.bar(p,r,z,z+.59,.602,"wadi grain")
        b.bar(p,r,h-.219,h,.602,"wadi")
        picture_frame(b,p+n*.222,r+n*.222,z+.549,h-.175,.083,"cedar",.307)
        b.bar(p+n*.303,r+n*.303,z+.503,z+.592,.318,"wadi lime")

def souk(d):
    b=d.batch("Souk Al Bahar · five levels, two courtyards and a dining terrace")
    P=d.poly(65460387)
    Q,T=d.poly(126601136),d.poly(126601137)
    deck(b,[P,Q,T],15.,"paving")
    for path in (Q[::-1],T[::-1]):
        b.skin(path,0,15,"wadi")
    R=Random(65460387)
    east=min(P,key=lambda p:abs(p-(285.6-232.6j)))
    corner=min(P,key=lambda p:abs(p-(252.6-213.7j)))
    # The occupied face seen from the bridge is completely open. The
    # other walls bound the original plan and its two mapped courtyards.
    for a,q in cycle(P):
        if (a==east and q==corner) or (q==east and a==corner):
            continue
        b.line(a,q,0,15,"wadi")
        if min(a.imag,q.imag)<-270 or abs(q-a)<3.:
            continue
        count=max(1,round(abs(q-a)/3.49))
        u=unit(q-a)
        n=-1j*u
        for i in range(count):
            p=lerp(a,q,i/count)
            r=lerp(a,q,(i+1)/count)
            for f,(z,h) in enumerate(((.17,3.48),(3.71,6.59),(6.96,9.25),
                                        (9.62,12.03),(12.4,14.82))):
                key="slate window" if (i+f)%7 else "souk inset"
                b.line(p+u*.64+n*.061,r-u*.64+n*.061,z+.271,h-.18,key)
                if f in (0,3,4):
                    souk_arch(b,p,r,z,h,.936,True,False)
                else:
                    picture_frame(b,p+u*.635+n*.10,r-u*.635+n*.10,
                                  z+.261,h-.16,.095,"wadi shade",.166)
                    b.bar(p+n*.54,r+n*.54,z-.2,z,.953,"wadi grain")
    u=unit(corner-east)
    n=-1j*u
    vertices=retail_stations([east,corner],(0,.087,.185,.278,.369,.459,
                                            .553,.641,.722,.812,.905,1))
    levels=(.137,3.779,6.944,9.623,12.361,15.)
    offsets=(1.61,3.12,.394,.72,.823)
    for f,(z,slab) in enumerate(zip(levels,levels[1:])):
        h=slab-.18
        D=offsets[f]
        # The restaurant's projecting, shaded balcony is the only floor
        # with a continuous open run. Smaller upper balconies occur in pairs.
        if f==0:
            b.bar(east+n*.99,corner+n*.99,.015,z,2.78,"beach stone")
        b.bar(east+n*((D-5.19)*.5),corner+n*((D-5.19)*.5),h,slab,D+5.75,"wadi")
        stone_course(b,east,corner,h-.063,slab+.061,D+.324,"wadi grain",.163,23,.21*f)
        b.bar(east+n*(D+.297),corner+n*(D+.297),h-.123,h-.049,.195,"wadi shade")
        b.bar(east+n*(D+.34),corner+n*(D+.34),slab+.026,slab+.099,.199,"wadi lime")
        for j,(a,q) in enumerate(zip(vertices,vertices[1:])):
            c=(a+q)*.5
            W=abs(q-a)
            if f==1:
                # Retract the glass line under the canopy. Set tables forward
                # of the column line with a thin dark handrail at the edge.
                souk_room(b,a,q,z,h,.603,j,f,R)
                loc=c+n*1.567
                table(b,loc,u,z,R)
                b.post(loc,z+.811,z+1.032,.069,"flax4",8)
                railing(b,a+n*2.987,q+n*2.987,z,"black steel",True)
                if j%2==0:
                    spine(b,a+n*2.793,u,z,h,.123,.146,"black steel")
                for t in (.08,.869):
                    p=lerp(a,q,t)
                    b.bar(p-n*.687,p+n*3.47,h-.379,h-.242,.157,"teak")
                b.bar(a+n*1.373,q+n*1.373,h-.298,h-.191,4.35,"reed shade")
                b.bar(a+n*3.521,q+n*3.521,h-.561,h-.216,.172,"cedar")
                b.bar(a+n*3.586,q+n*3.586,h-.593,h-.551,.102,"washed brass")
                for k in range(9):
                    p=lerp(a,q,(k+.5)/9)
                    b.bar(p-n*.88,p+n*3.43,h-.319,h-.293,.09,"cedar")
                if j%3!=1:
                    shop_spot(b,c+n*.83,h-.47,loc,z+.81,53.,(1.,.62,.272),65.)
                # Brass pendants occupy only the busier dining groups.
                # The visible shades send light across the rail and table.
                if j in (1,3,4,6,7,9,10):
                    shade=c+n*(1.053+.178*(j%3))+u*(.434 if j%2 else -.237)
                    high=h-(.932 if j%3 else 1.152)
                    b.post(shade,high+.324,h-.26,.017,"black steel",6)
                    b.post(shade,high,high+.341,.323,"shade lining",12,.143)
                    b.post(shade,high-.057,high,.261,"frost lantern",12)
                    point_light(d,shade+n*.132,high-.174,44.+9.*(j%3),.321,(1.,.588,.218))
                if j in (0,2,4,7,8,10):
                    fitting(b,c+n*2.319,h-.419,u,c-n*.79,z+1.164,
                            W*.62,.162,129.+26.*(j%4),(1.,.618,.241),
                            "opal lens","Reed canopy",105.)
                if j in (2,6,8,10):
                    planter(b,a+u*.55+n*2.43,u,z,1.02,R)
                continue
            souk_room(b,a,q,z,h,D,j,f,R)
            if f==0 or f>=3:
                if f>=3 and j in (2,6,7):
                    # Plaster infill between grouped arched galleries.
                    for t in (0.,.69):
                        x=lerp(a,q,t)+n*(D-.21)
                        b.bar(x,x+.311*W*u,z,h,.43,"wadi")
                    b.bar(a+n*(D-.214),q+n*(D-.214),z,z+.66,.441,"wadi")
                    b.bar(a+n*(D-.214),q+n*(D-.214),h-.39,h,.441,"wadi")
                    b.bar(a+n*D+u*.275*W,a+n*D+u*.72*W,z+.59,z+.69,.298,"wadi lime")
                else:
                    souk_arch(b,a,q,z,h,D,f>=3,f==0 or f==4 or j>7)
                    if f>=3:
                        railing(b,a+u*.15*W+n*(D-.159),q-u*.15*W+n*(D-.159),z,"cedar",True)
                    elif j%2:
                        b.bar(a+n*.952,q+n*.952,z+.12,z+.51,.48,"wadi grain")
                        for k in range(5):
                            pos=lerp(a,q,(k+.67)/5.3)+n*.933
                            leaves(b,pos,z+.48,R.uniform(.18,.304),R)
            if f==0:
                # Shrouded projections place pools of warm light on the
                # stone, separately from the individual festival lamps.
                shop_spot(b,a+n*2.421,z+.297,a+n*1.702,z+2.17,
                          106.+24.*(j%3),(1.,.551,.165),61.,.127)
                if j%2:
                    point_light(d,c+n*.821,h-.624,63.,.217,(1.,.514,.171))
                # The fitting sits below the forward edge of the restaurant
                # deck and throws back towards the arch face. Stray rays
                # fall on the toe of the neighbouring pier and the paving.
                fitting(b,a+n*2.949+u*.202,slab-.518,u,
                        a+n*1.638+u*.331,z+1.778,.639,.131,
                        (126.,73.,169.,97.,119.)[j%5],(1.,.58,.172),
                        "apricot lens","Arch and pier",122.)
                if j in (1,4,5,8,10):
                    fitting(b,c+n*2.152,slab-.514,u,c+n*4.551,.093,
                            1.103,.18,117.,(1.,.705,.351),"opal lens","Souk walk",108.)
            if f in (2,3):
                source=a+n*(D+.574)
                shop_spot(b,source,z+.188,a+n*(D+.087),h-.367,79.+24.*(j%2),
                          (1.,.616,.218),55.,.104)
            if f==2 and j%3!=1:
                # Projecting uplights on top of the lower roof, set behind
                # the restaurant fascia. Their aim clears the floor above.
                fitting(b,a+n*2.761,z+.208,u,a+n*(D+.032),z+1.41,
                        1.29,.156,178.+31.*(j%3),(1.,.633,.246),
                        "apricot lens","Parapet wash",105.)
            if f==4 and j in (1,2,5,6,8,10):
                fitting(b,a+n*1.074,h-.233,u,a+n*.857,z+1.035,
                        .619,.108,41.,(1.,.586,.211),"opal lens","Gallery head",99.)
        # The deck at the first-floor restaurant projects beyond the shops.
        if f==0:
            b.bar(east+n*2.31,corner+n*2.31,slab-.324,slab,1.89,"wadi")
            stone_course(b,east,corner,slab-.427,slab-.143,3.281,"wadi lime",.237,26)
        if f in (0,1,4):
            distance=3.318 if f==0 else D+.48
            for i,(p,_) in enumerate(along([east+n*distance,corner+n*distance],.432)):
                b.post(p,slab-.244,slab-.184,.032,
                       "saffron bulb" if (i+3*f)%9 in (0,4,5,7) else "frost lantern",7)
    # Turn the cornice and terrace at the lake corner.
    p=corner
    railing(b,p-n*.128,p+n*3.071,levels[1],"black steel",True)
    b.bar(p-n*1.1,p+n*3.55,6.23,6.554,.178,"cedar")
    for z,h in ((.137,3.6),(9.623,12.18),(12.36,14.819)):
        b.bar(p-n*.241,p+n*(1.58 if z<1. else .817),z,h,.372,"wadi")
    # Stepped parapet and projecting timber ends at the two top bays.
    stone_course(b,east,corner,15.,15.397,.741,"wadi",.336,24,.38)
    for i in range(44):
        p=lerp(east,corner,(i+.5)/44)+n*.589
        b.solid(rectangle(p,u,.337,.302),15.39,15.62+.072*(i%5==0),"wadi grain")
        b.bar(p-n*.23,p+n*.594,14.986,15.059,.081,"teak")
    b.finish()
    souk_walk(d)

def waterfront_tree(b,p,h,R):
    """Uneven branch structure and leaf sprays on a planted court."""
    slope=complex(R.uniform(-.217,.231),R.uniform(-.25,.18))
    root=p+slope*.73
    b.post(p,.41,h*.59,.127,"date trunk",8,.079,root)
    phase=R.uniform(0.,TAU)
    for i in range(7):
        a=phase+2.39996*i
        n=complex(cos(a),sin(a))
        reach=n*R.uniform(.61,1.36)
        mid=root+reach*.59
        H=h*R.uniform(.844,1.156)
        b.post(root,h*.456,H*.82,.057,"date trunk",6,.031,mid)
        for k in (-1,0,1):
            end=root+reach+1j*n*(k*.338)
            top=H+R.uniform(-.27,.41)
            b.post(mid,H*.762,top,.031,"date trunk",6,.014,end)
            leaves(b,end,top-.311,R.uniform(.358,.661),R)
            for j in range(7):
                v=complex(cos(j*2.343+a),sin(j*2.343+a))*R.uniform(.18,.496)
                loc=end+v
                dz=top+R.uniform(-.201,.356)
                b.face(R.choice(("frond","backlit frond","pier reed")),
                       xyz(end,top),xyz(loc+.227j*v,dz),xyz(loc+v*.518,dz-.077),
                       xyz(loc-.227j*v,dz-.042))


def souk_walk(d):
    b=d.batch("Souk corner · waterfront steps, tree beds and quarry courses")
    lake=d.poly(175110538)
    R=Random(18911)
    p=min(lake,key=lambda v:abs(v-(252.5-205.4j)))
    for endpoint in (288.4-225.6j,173.8-250.5j):
        end=min(lake,key=lambda v:abs(v-endpoint))
        a,q=(end,p) if endpoint.real>250. else (p,end)
        u=unit(q-a)
        n=-1j*u
        N=max(1,round(abs(q-a)/2.81))
        for i in range(N):
            A=lerp(a,q,i/N)
            B=lerp(a,q,(i+1)/N)
            mid=(A+B)*.5
            b.bar(A+n*.056,B+n*.056,WATER-.168,-.853,.177,"riverstone")
            b.bar(A+n*.063,B+n*.063,-.851,-.081,.196,"old pier")
            b.bar(A+n*.088,B+n*.088,-.071,.121,.244,"beach stone")
            b.bar(A+n*.063,B+n*.063,.115,.531,.183,"beach stone")
            b.bar(A+n*.065,B+n*.065,.527,.631,.272,"wadi grain")
            for height in (-.672,-.38,-.127,.478):
                b.bar(A+n*.156,B+n*.156,height,height+.016,.028,"wadi joint")
            b.bar(A+n*.175,A+n*.04,-.995,.622,.062,"wadi shade")
            railing(b,A+n*.028,B+n*.028,.515)
            if i%4==1:
                pos=mid-n*.719
                b.post(pos,.115,.992,.084,"black steel",8,.051)
                lantern(b,pos,.974,.8)
                if endpoint.real>250. or i<6:
                    point_light(d,pos+n*.173,1.187,31.+9.*(i%3),.228,(1.,.642,.297))
            if (endpoint.real>250. and i in (3,7,8,12)) or (endpoint.real<250. and i in (1,5)):
                # Recessed step light under the stone cap, aimed down the
                # retaining face. No horizontal line around the basin.
                fitting(b,mid+n*.274,.474,u,mid+n*.186,-.382,
                        .572,.063,9.3,(1.,.701,.383),"opal lens","Souk cap",107.)
        if endpoint.real>250.:
            for idx,f in enumerate((.436,.666,.894)):
                loc=lerp(a,q,f)-n*(2.12 if idx==1 else 1.937)
                b.post(loc,.059,.471,.918,"old pier",18)
                b.post(loc,.468,.548,.961,"beach stone",18)
                b.post(loc,.547,.581,.837,"grass",22)
                waterfront_tree(b,loc,(3.61,4.99,4.37)[idx],R)
                shop_spot(b,loc+n*.61,.671,loc,3.39,139.,(.89,.751,.442),68.)
                point_light(d,loc+n*.816,.861,38.,.29,(1.,.745,.332))
                if idx!=1:
                    planter(b,loc+u*2.338,u,.086,2.17,R)
    b.finish()


def bridge(d):
    b=d.batch("Souk Al Bahar bridge · arches, viewing apron, posts and deck")
    P=d.poly(906557187)
    b.solid(P,1.42,1.91,"stone","paving",True)
    b.lip(P,1.70,1.86,.126,"coping")
    b.lip(P,1.40,1.48,.160,"bronze")
    # Crossings at the two banks are openings, all remaining returns are guarded.
    for p,q in cycle(P):
        u=unit(q-p)
        n=u*1j
        L=abs(q-p)
        c=(q+p)*.5
        if c.imag< -227 or (c.imag> -182 and u.real*u.imag<0) or L<.46:
            continue
        a=p+n*.21
        t=q+n*.21
        N=max(1,round(L/2.23))
        b.bar(a,t,1.91,2.10,.34,"stone")
        b.bar(a,t,2.10,2.16,.40,"coping")
        b.bar(a,t,2.85,2.91,.11,"bronze")
        b.bar(a,t,2.91,2.995,.14,"wood")
        b.bar(a+n*.045,t+n*.045,2.94,2.969,.065,"brass")
        for j in range(N):
            x=lerp(a,t,j/N)
            y=lerp(a,t,(j+1)/N)
            if j%3==0:
                b.solid(rectangle(x,u,.32,.38),2.15,3.0,"stone")
                b.solid(rectangle(x,u,.41,.45),2.95,3.07,"coping")
            else:
                b.post(x,2.1,2.95,.063,"bronze",8)
            b.bar(x,y,2.22,2.26,.053,"bronze")
            for k in range(1,12):
                node=lerp(x,y,k/12)
                b.post(node,2.21,2.88,.015,"bronze",6)
                if k%3==0:
                    b.post(node,2.51,2.64,.035,"brass",6)
        if abs(c-CAM)<20:
            for j in range(round(L/.79)):
                x=lerp(a,t,(j+.5)*.79/L)
                b.bar(x,x+n*2.65,1.909,1.914,.013,"bronze")
            for x in (.5,1.2,1.9,2.6):
                b.bar(a+n*x,t+n*x,1.909,1.914,.014,"bronze")
    # Longitudinal arches swept across the main deck.
    a,t=d.w[64377959][0],d.w[64377959][-1]
    u=unit(t-a)
    n=u*1j
    for j in range(3):
        start=lerp(a,t,j/3)
        end=lerp(a,t,(j+1)/3)
        b.solid(rectangle(start,u,2.20,15.8),WATER-1.4,1.47,"stone")
        b.solid(rectangle(start,u,2.43,16.05),WATER-.15,WATER+.7,"coping")
        for k in range(18):
            def arc(s):
                return lerp(start,end,s),WATER-.38+2.63*sqrt(max(0,1-(2*s-1)**2))
            p,z=arc(k/18)
            q,h=arc((k+1)/18)
            for sign in (-1.,1.):
                x,y=p+n*7.72*sign,q+n*7.72*sign
                b.face("stone",xyz(x,z),xyz(y,h),xyz(y,1.46),xyz(x,1.46))
                x+=n*.049*sign
                y+=n*.049*sign
                b.face("coping",xyz(x,z),xyz(y,h),xyz(y,h+.32),xyz(x,z+.32))
            b.face("stone",xyz(p+n*7.72,z),xyz(q+n*7.72,h),
                   xyz(q-n*7.72,h),xyz(p-n*7.72,z))
    b.finish()


def point_light(d,p,z,watts,diameter,colour):
    lamp=bpy.data.lights.new("Promenade · local pool","POINT")
    lamp.energy=watts*GAIN
    lamp.color=colour
    lamp.shadow_soft_size=diameter*.5
    ob=bpy.data.objects.new("Promenade pool",lamp)
    ob.location=xyz(p,z)
    d.coll.objects.link(ob)


def shore(d):
    b=d.batch("Burj Khalifa Lake · dry land, quay, coping, rail and promenade")
    lake=d.poly(175110538)
    deck(b,[rectangle(0j,1.,4100.,4100.),lake],0,"paving")
    b.skin(lake[::-1],WATER-3.2,0,"stone")
    for a,q in cycle(lake):
        u=unit(q-a)
        n=u*(-1j)
        L=abs(q-a)
        c=(a+q)/2
        if L<.31 or c.imag< -470:
            continue
        b.bar(a+n*.11,q+n*.11,-.26,.095,.64,"coping")
        b.bar(a-n*.054,q-n*.054,-.84,-.68,.18,"bezel")
        if c.real>360 or (280<c.real<354 and -245<c.imag< -168):
            continue
        if 88<c.real<101 and -163<c.imag< -150:
            continue
        for g in (0.18,.48,.78,1.06):
            b.bar(a+n*.27,q+n*.27,g,g+.047,.05,"bronze" if g<.95 else "nickel")
        N=max(1,round(L/1.84))
        for j in range(N):
            p=lerp(a,q,j/N)+n*.27
            b.post(p,.063,1.10,.044,"nickel",5)
        if abs(c-CAM)<400 and c.imag> -290:
            b.bar(a+n*2.6,q+n*2.6,.001,.012,4.2,"stone")
            b.bar(a+n*4.69,q+n*4.69,.01,.028,.13,"coping")
        for j in range(max(1,round(L/5.))):
            if L<2.8:
                continue
            p=lerp(a,q,(j+.5)/max(1,round(L/5.)))
            if p.real<140 or p.imag< -235:
                b.bar(p-u*.15-n*.16,p+u*.15-n*.16,-.56,-.47,.095,"honey3")
            else:
                b.bar(p-u*.14-n*.16,p+u*.14-n*.16,-.56,-.45,.095,"blackened")
    R=Random(1709)
    for j,(p,u) in enumerate(along(lake,15.6,True)):
        if p.imag< -425 or p.real>334 or abs(p-CAM)<39 or (150<p.real<310 and p.imag> -145):
            continue
        c=p-3.24j*u
        h=R.uniform(3.3,3.9)
        b.post(c,.01,.34,.21,"bronze")
        b.post(c,.33,h,.09,"bronze",8,.052)
        b.post(c,h-.44,h-.34,.215,"brass",8,.17)
        b.post(c,h-.34,h,.151,R.choice(("flax5","flax6","honey5")),8,.17)
        b.post(c,h,h+.19,.22,"bronze",8,.064)
        if j%2==0 and abs(c-CAM)<330:
            point_light(d,c+1.05j*u,h-.39,185.,.64,(1.,.56,.206))
        if -151.<p.real<132. and -361.<p.imag<-141. and j%7 in (0,2,3,6):
            # The far bank had visible lamp lenses but nearly no light
            # reaching the quay. Use a shielded auxiliary under the head.
            lamp=c+.407j*u
            b.bar(c,lamp,h-.413,h-.321,.095,"quay brass")
            fitting(b,lamp,h-.484,u,p-.78j*u,.079,
                    .43,.204,(191.,296.,369.,267.,182.)[j%5],
                    (1.,.687,.34) if j%3 else (.663,.816,1.),
                    "opal lens" if j%3 else "white lens","Park lamp",103.)
    b.finish()

    b=d.batch("Souk and Mall · bridge approaches")
    a,t=d.w[64377959][0],d.w[64377959][-1]
    for start,u in ((a,unit(a-t)),(t,unit(t-a))):
        # Join the raised footway to the pavement at the ends of the span.
        for j in range(12):
            pos=start+u*(j*.46-.37)
            b.bar(pos-7j*u,pos+7j*u,-.1,1.91*(1-j/12),.48,"stone")
    b.finish()


def fountain(d):
    b=d.batch("Dubai Fountain · five submerged nozzle circles and two arcs")
    for k in (503468423,241316875,503468424,503468425,503468426,241316529,489689877):
        P=d.poly(k)
        if k in (241316529,489689877):
            b.solid(P,WATER-.82,WATER-.33,"black","spandrel")
            paths=(expand(P,-.72),)
        else:
            c=centre(P)
            r=sum(abs(p-c) for p in P)/len(P)
            paths=(circle(c,r-.55,96),circle(c,r*.56,72))
            b.post(c,WATER-.75,WATER-.19,1.02,"black",24,.61)
            b.post(c,WATER-.22,WATER-.062,.26,"nickel",12,.17)
        for line in paths:
            for a,q in cycle(line):
                b.bar(a,q,WATER-.50,WATER-.22,.61,"spandrel")
            for i,(p,u) in enumerate(along(line,1.24,True)):
                b.post(p,WATER-.30,WATER-.128,.154,"black",8,.105)
                b.post(p,WATER-.13,WATER-.045,.083,"nickel",8,.064)
                b.post(p,WATER-.05,WATER-.043,.042,"black",8)
                c=p-.18j*u
                b.post(c,WATER-.24,WATER-.15,.086,"guard",8)
    b.finish()

    b=d.batch("Dubai Fountain Boardwalk · floating walkway and access")
    P=d.poly(1047615288)
    h=WATER+.40
    b.solid(P,WATER-.28,h,"spandrel","wood")
    for a,q in cycle(P):
        u=unit(q-a)
        b.bar(a,q,h-.22,h+.06,.14,"nickel")
        b.bar(a,q,h+.52,h+.56,.04,"black")
        b.bar(a,q,h+1.01,h+1.06,.06,"nickel")
    for i,(p,u) in enumerate(along(P,2.,True)):
        b.post(p,h,h+1.07,.036,"nickel",5)
        if i%4==0:
            b.post(p,h+.13,h+.26,.106,"honey4",6)
    for k in (1330380403,1330380402):
        building(b,d.poly(k),.01,2.72,1,k,trim="bronze",edge=.23,
                 glass="smoke",lit=.82,interior=True,bay=1.3)
    b.finish()


def annexes(d):
    b=d.batch("Burj Khalifa · The Offices and The Club")
    P=d.poly(47516030)
    building(b,P,0,49.5,12,47516030,glass="cobalt",bay=1.65,trim="brushed chrome",edge=.57,
             lit=.42,warmth=.42,heavy=True,accent="sky1")
    b.solid(P,49.5,50,"dark slab","nickel")
    for i,(p,u) in enumerate(along(P,4.7,True)):
        spine(b,p-.46j*u,u,.12,50,.22,.32,"nickel")
        for h in (42.42,45.9,48.49):
            b.bar(p-.61j*u-1.90*u,p-.61j*u+1.90*u,h,h+.10,.081,"grille")
        if i%7==3:
            b.bar(p-.64j*u-.47*u,p-.64j*u+.47*u,48.73,48.81,.087,"opal3")
    Q=d.poly(524929735)
    building(b,Q,0,17.5,4,524929735,glass="bronze glass",bay=1.78,balcony=.94,
             trim="brushed chrome",lit=.64,warmth=.81,heavy=True,accent="flax1")
    R=Random(48906)
    for i,(p,u) in enumerate(along(Q,3.84,True)):
        if dot(-1j*u,CAM-p)<0:
            continue
        spine(b,p-1.03j*u,u,.36,17.41,.165,.29,"bronze")
        if i%7 in (1,2,3,6):
            for arc in range(6):
                v=p-1.04j*u+u*(arc*.37-.91)
                z=4.88 if i%7!=6 else .87
                b.solid(rectangle(v,unit(u*(1+.34j)),.114,.187),z,z+7.6,"wood")
        if i%6==2:
            b.bar(p-1.24j*u-.43*u,p-1.24j*u+.43*u,4.18,4.31,.076,"cafe amber")
    b.solid(d.poly(524929736),0,8.78,"glass","silver")
    pool=d.poly(1268975677)
    b.solid(pool,17.50,17.92,"stone","marina")
    b.lip(pool,17.76,17.98,.31,"coping")
    b.skin(Q,17.5,18.57,"glass wall")
    b.lip(Q,18.51,18.58,.14,"nickel")
    for j,(p,u) in enumerate(along(Q,4.32,True)):
        b.post(p,17.52,18.58,.043,"nickel",6)
        if p.imag< -121. and p.real< -13.:
            table(b,p+1.92j*u,u,17.5,R)
            if j%3==1:
                planter(b,p+.70j*u,u,17.5,2.31,R)
    u=unit(1-.13j)
    for p in (-26-116j,-36-114.7j):
        for t in (-2.6,2.6):
            b.post(p+u*1j*t,17.5,20.8,.10,"nickel")
    for j in range(20):
        p=-36-114.7j+u*(j*.53)
        b.bar(p-3.0j*u,p+3.0j*u,20.8,20.94,.24,"wood")
    b.solid(d.poly(1094649646),0,3.94,"bezel","stone")
    b.finish()


def podium(d):
    b=d.batch("Tower Park · basement, arrival rooms and terraces")
    P=circle(0j,133,96)
    for z in (-7.85,-4.15,-.38):
        b.solid(P,z,z+.32,"stone",under=True)
    for j in range(-13,14):
        for k in range(-13,14):
            p=complex(9.5*j,9.5*k)
            if abs(p)<130:
                b.post(p,-7.55,-.38,.35,"stone",6)
    for k in (532836506,1266461082):
        P=d.poly(k)
        c=centre(P)
        b.solid(circle(c,16.8,64),.004,.047,"stone","coping")
        for r in (14.7,11.9,7.1):
            b.lip(circle(c,r,64),.048,.069,.25,"bronze")
        b.solid(P,.048,.59,"stone","marina")
        b.lip(P,.47,.65,.28,"coping")
        for p,u in along(P,1.04,True):
            b.post(p+.27j*u,.52,.67,.072,"flax3")
    for k,z in ((173629571,.24),(173629575,.51),(173629581,.35),
                (173629578,.80),(173629580,1.17),(173629573,.54),(173629582,.92)):
        P=d.poly(k)
        b.solid(P,0,z,"stone","marina")
        b.lip(P,z-.11,z+.056,.195,"coping")
        for a,q in cycle(P):
            u=unit(q-a)
            if abs(q-a)>3 and dot(-1j*u,CAM-a)>0:
                b.line(a-u*.235j,q-u*.235j,z-.21,z-.13,"flax3")


    # Separate ramps lead to the upper two entrances specified by the tower artist.
    for bearing,height in ((6,5.65),(246,9.77)):
        u=complex(sin(radians(bearing)),cos(radians(bearing)))
        c=u*51.
        P=circle(c,16.4,52)
        b.solid(P,0,height-.05,"stone","paving")
        b.lip(P,height-.41,height,.33,"coping")
        b.solid(circle(c,6.,36),height-.05,height+.19,"stone","grass")
        for side in (-1,1):
            def pos(t):
                off=side*1j*u*(12.+18.*sin(t*pi*.85))
                return c+u*99.*t+off,height*(1.-t)+.03
            for j in range(32):
                a,h=pos(j/32)
                q,k=pos((j+1)/32)
                v=unit(q-a)*3.5j
                b.face("road",xyz(a-v,h),xyz(q-v,k),xyz(q+v,k),xyz(a+v,h))
                for x in (v,-v):
                    b.face("stone",xyz(a+x,-.1),xyz(q+x,-.1),xyz(q+x,k+.45),xyz(a+x,h+.45))
                    b.face("coping",xyz(a+x,h+.45),xyz(q+x,k+.45),
                           xyz(q+x*.93,k+.45),xyz(a+x*.93,h+.45))
    b.finish()


def palm(b,c,h,R,detail=False):
    """Curved rachises and folded leaf blades. Seeded once, stable across exposures."""
    u=complex(R.uniform(-.30,.30),R.uniform(-.26,.26))
    if c.real>=247. and -175<c.imag< -40:
        u=0j
    top=c+u
    b.post(c,.12,h,.22,"stem",8,.14,top)
    b.post(c,.03,.27,.42,"stone",8,.35)
    for f in (.26,.59,.88):
        b.post(c+u*f,h*f,h*f+.085,.217,"bezel",7,.214)
    b.post(top,h-.71,h+.26,.29,"palm",8,.32)
    phase=R.uniform(0,TAU)
    leaves=17 if detail else 13
    for j in range(leaves):
        a=phase+2.39996*j
        d=complex(cos(a),sin(a))
        r=R.uniform(2.2,3.7)*min(1,h/6)
        lift=R.uniform(1.45,2.28)
        droop=R.uniform(1.1,2.2)
        if j%4==0:
            lift*=1.34
            r*=.69
        count=6 if detail else 4
        prev=top
        z=h
        w=.055j*d
        key=R.choice(("leaf","palm","leaf","lit leaf"))
        for k in range(1,count+1):
            t=k/count
            p=top+r*t*d
            H=h+lift*4*t*(1-t)*.70+t*(lift-droop*1.42)
            v=1j*d*(.365*sin(pi*t)**.68+.005)
            b.face(key,xyz(prev-w,z-.13),xyz(p-v,H-.13),xyz(p,H),xyz(prev,z))
            b.face("leaf",xyz(prev,z),xyz(p,H),xyz(p+v,H-.13),xyz(prev+w,z-.13))
            if detail and k<count:
                for sign in (-1,1):
                    b.face(key,xyz(prev+w*sign,z-.11),xyz(p+v*sign,H-.11),
                           xyz(p+v*sign*1.93+d*.09,H-.48))
            w=v
            prev=p
            z=H


def landscape(d):
    b=d.batch("Tower Park · lawns, paths, courts and viewing hill")
    b.solid(d.poly(169309443),.01,.16,"stone","grass")
    b.solid(d.poly(1047612071),WATER-.85,3.80,"stone","grass",True)
    b.lip(d.poly(1047612071),3.55,3.87,.36,"coping")
    b.solid(d.poly(1266447789),.02,.11,"paving","coping")
    for k in (181778763,181778765):
        P=d.poly(k)
        b.solid(P,.017,.122,"stone","grass")
        for a,q in cycle(P):
            b.bar(a,q,.12,.128,.099,"lime")
        a,p,q,v=P
        l,r=((a+v)/2,(p+q)/2) if abs(p-a)<abs(v-a) else ((a+p)/2,(q+v)/2)
        b.bar(l,r,.12,1.02,.027,"guard")
        b.bar(l,r,1.02,1.1,.05,"lime")
    shrubs=[]
    rows=[]
    for k,T in d.t.items():
        P=d.w[k]
        if len(P)<2:
            continue
        c=centre(P)
        if abs(c)>240:
            continue
        if T.get("natural")=="tree_row":
            rows.append(P)
        elif T.get("landuse")=="grass" or T.get("leisure")=="garden":
            if len(P)<4 or k==1047612071:
                continue
            Q=d.poly(k)
            b.solid(Q,.011,.15+((k%11)*.004),"stone","grass")
            if T.get("leisure")=="garden":
                shrubs.append(Q)
                b.lip(Q,.165,.24,.105,"coping")
        elif T.get("highway") in ("footway","service","path") and T.get("layer","0")=="0":
            if T.get("tunnel") or T.get("indoor") or T.get("level") or T.get("bridge"):
                continue
            service=T.get("highway")=="service"
            width=5.85 if service else 1.72
            for a,q in zip(P,P[1:]):
                if abs(q-a)>95 or abs(q-a)<.28:
                    continue
                b.bar(a,q,.001,.018+(k%6)*.003,width,"road" if service else "stone")
    b.finish()

    b=d.batch("Date palms · mapped rows and planting beds")
    R=Random(202701)
    positions=[]
    def add(p,h,detail=False):
        if any(abs(q-p)<4.4 for q in positions):
            return
        positions.append(p)
        palm(b,p,h,R,detail)
        if detail and p.real<68 and -208.<p.imag<-144. and len(positions)%5!=3:
            aim=unit(CAM-p)
            pos=p+aim*.753
            b.post(pos,.129,.318,.167,"black steel",8,.141)
            fitting(b,pos,.397,1j*aim,p+aim*.41,h-.633,
                    .17,.105,117.+29.*(len(positions)%4),
                    (1.,.693,.372),"opal lens","Tower Park tree",46.)
    for P in rows:
        for p,u in along(P,8.25):
            add(p,R.uniform(5.1,8.5))
    for p,T in d.points:
        if T.get("natural")=="tree" and -175<p.real<165 and -440<p.imag<110:
            add(p,R.uniform(5.1,8.6))
    for P in shrubs:
        for i,(p,u) in enumerate(along(P,7.84,True)):
            if i%3==0:
                add(p+u*1.21j,R.uniform(4.5,7.3))
            else:
                b.post(p+.63j*u,.10,R.uniform(.49,.86),.96,"leaf",7,.73)
    for i,(p,u) in enumerate(along(d.poly(175110538),10.62,True)):
        if -100<p.real<58 and -198<p.imag< -153:
            c=p-u*6.65j
            add(c,R.uniform(6.5,9.15),True)
            if i%2==0:
                b.post(c+.52j*u,.03,.18,.14,"honey5",8)
    b.finish()


def build():
    """Add the projected streetscape to the active scene and return its collection."""
    d=District()
    for step in (shore,bridge,fountain,landscape,podium,annexes,mall,souk,promenade,district_quay,
                 opera,opera_district,sky_view,plaza,boulevard,surroundings):
        step(d)
        print("LAKECITY",step.__name__,d.faces,"faces so far",flush=True)
    d.coll["Face count"]=d.faces
    d.coll["Lake surface"]="supplied separately, waterline -1.35 m"
    return d.coll


# Reference-led lake elevation. Start and end points are selected on the
# original OSM perimeter in the local east-north frame, never in camera space.
def frontage(P,start,end):
    a=min(range(len(P)),key=lambda i:abs(P[i]-start))
    q=min(range(len(P)),key=lambda i:abs(P[i]-end))
    line=(P+P)[a:a+(q-a)%len(P)+1]
    if len(line)>len(P)//2:
        line=(P+P)[q:q+(a-q)%len(P)+1][::-1]
    return line


def eased(P):
    out=P
    for _ in range(2):
        pts=[out[0]]
        for a,q in zip(out,out[1:]):
            pts.extend((lerp(a,q,.25),lerp(a,q,.75)))
        out=pts+[out[-1]]
    return out


def parallel(path,depth):
    out=[]
    for j,p in enumerate(path):
        a=unit(path[j]-path[j-1]) if j else unit(path[1]-path[0])
        q=unit(path[j+1]-path[j]) if j+1<len(path) else a
        out.append(p-1j*depth*(a+q)/max(1.5,1+dot(a,q)))
    return out


def trim(b,path,depth,z,h,key):
    line=parallel(path,depth)
    for a,q in zip(line,line[1:]):
        b.line(a,q,z,h,key)


def shelf(b,path,z,h,back,front,key,top=None):
    inner=parallel(path,back)
    outer=parallel(path,front)
    for a,q,v,w in zip(inner,inner[1:],outer,outer[1:]):
        b.face(key,xyz(a,z),xyz(q,z),xyz(w,z),xyz(v,z))
        b.line(v,w,z,h,key)
        b.face(top or key,xyz(v,h),xyz(w,h),xyz(q,h),xyz(a,h))
    b.line(inner[0],outer[0],z,h,key)
    b.line(outer[-1],inner[-1],z,h,key)


def picture_frame(b,a,q,z,h,t,key,depth=.15):
    u=unit(q-a)
    b.bar(a-u*t*.5,q+u*t*.5,z,z+t,depth,key)
    b.bar(a-u*t*.5,q+u*t*.5,h-t,h,depth,key)
    for p in (a,q):
        b.solid(rectangle(p,u,t,depth),z+t,h-t,key)


def outlet(b,a,q,z,h,R,bright=False):
    """Three physical planes behind a two-leaf shopfront."""
    u=unit(q-a)
    n=-1j*u
    c=(a+q)/2
    L=abs(a-q)
    colour=R.choice(("tungsten2","flax1","flax2","sky2","honey2","flax3")) if bright else R.choice(("slate","glass","blackened","bezel","smoke","glass"))
    b.line(a+n*.22,q+n*.22,z+.13,h-.04,colour)
    b.bar(a+n*.93,q+n*.93,h-.20,h-.02,1.81,"shade" if bright else "slate")
    if bright:
        b.line(a+n*.26,q+n*.26,h-.44,h-.30,R.choice(("ivory","flax4","honey4","flax4")))
        b.bar(a+u*.26+n*.69,q-u*.26+n*.69,z+.05,z+1.12,1.04,"wood")
        b.bar(a+u*.21+n*.69,q-u*.21+n*.69,z+1.12,z+1.18,1.12,"porcelain")
        for j in range(1,5):
            p=lerp(a,q,j/5)+.77*n
            b.post(p,z+1.18,z+R.uniform(1.32,1.69),R.uniform(.06,.13),
                   R.choice(("bezel","bronze","porcelain","guard")),5)
        for j in range(2):
            pos=lerp(a,q,.21+.46*j)+n*1.07
            b.post(pos,h-1.24,h-.15,.016,"blackened",5)
            b.post(pos,h-1.55,h-1.16,.22,"bezel",8,.06)
            b.post(pos,h-1.59,h-1.53,.16,"honey5",8)
    elif R.random()<.55:
        for j in range(5):
            p=lerp(a,q,j/5)+n*.47
            spine(b,p,u,z+.2,h-.31,.123,.21,"vein")
    b.line(a+n*1.64,q+n*1.64,z+.11,h-.21,"shopfront")
    spine(b,a+n*1.68,u,z,h,.092,.18,"blackened")
    spine(b,c+n*1.68,u,z,h,.047,.11,"nickel")
    b.bar(a+n*1.68,q+n*1.68,h-.96,h-.88,.11,"blackened")
    if L>1.7:
        b.bar(a+n*1.68,q+n*1.68,z+.08,z+.19,.13,"bronze")


def table(b,p,u,z,R):
    b.post(p,z,z+.78,.07,"bronze",5)
    b.post(p,z+.76,z+.83,.48,"shade",8)
    for j in (-1,1):
        q=p+u*j*.69
        b.solid(rectangle(q,u,.43,.43),z+.08,z+.46,"wood")
        b.bar(q+u*(.18*j-.22j),q+u*(.18*j+.22j),z+.43,z+.96,.063,"bronze")
    b.post(p,z+.83,z+1.02,.071,R.choice(("flax4","honey5","porcelain")),6)


def run_length(P):
    return sum(abs(q-a) for a,q in zip(P,P[1:]))


def lake_edge(P,limits,continuation=0.):
    """Individual radii for the projecting nose and the inside bend."""
    L=run_length(P)-continuation
    offsets=parallel(P,1.)
    stations=(0.,.295,.558,.811,1.)
    line=[]
    s=0.
    for i,p in enumerate(P):
        if i:
            s+=abs(p-P[i-1])
        t=min(1.,s/L)
        for j,right in enumerate(stations[1:]):
            if t<=right:
                a=(t-stations[j])/(right-stations[j])
                d=lerp(limits[j],limits[j+1],a*a*(3.-2.*a))
                break
        line.append(p+(offsets[i]-p)*d)
    return line


def deck_section(b,path,rim,h,j):
    """Cantilever, downturned metal return, optical cove and glass rail."""
    key=("terrace lip","terrace cove","terrace lip",
         "terrace cove","terrace cove","terrace lip")[j]
    seat=parallel(path,-8.04)
    # Successive surfaces in one closed section. The emitter sits in a
    # narrow rebate just inside the outer metal edge. The inside of the
    # recess and upper fascia remain separate, opaque surfaces.
    profile=[(seat,h-.49,"soffit"),
             (parallel(rim,-.36),h-.49,"soffit"),
             (parallel(rim,-.097),h-.446,"brushed chrome"),
             (parallel(rim,-.029),h-.391,"silver"),
             (parallel(rim,-.017),h-.259,key),
             (rim,h-.241,"nickel"),
             (rim,h-.078,"dark slab"),
             (parallel(rim,-.057),h,"brushed chrome"),
             (seat,h,"bluestone")]
    for (A,z,_),(Q,k,mat) in zip(profile,profile[1:]):
        for a,q,v,w in zip(A,A[1:],Q,Q[1:]):
            b.face(mat,xyz(a,z),xyz(q,z),xyz(w,k),xyz(v,k))
    for i in (0,-1):
        edge=[xyz(P[i],z) for P,z,key in profile]
        b.face("brushed chrome",*(edge if i==0 else edge[::-1]))
    if j<5:
        trim(b,rim,-.245,h+.057,h+1.135,"glass wall")
        trim(b,rim,-.245,h+.02,h+.085,"blackened")
        trim(b,rim,-.245,h+1.135,h+1.187,"nickel")
        for p,u in along(parallel(rim,-.244),2.15):
            b.post(p,h,h+1.172,.036,"nickel",6)
    for i,(p,u) in enumerate(along(parallel(rim,-1.34),4.24)):
        for sign in (-1,1):
            q=p+u*.178*sign
            b.post(q,h-.529,h-.484,.101,"blackened",8)
            b.post(q,h-.546,h-.524,.074,"rail pin",8)
        if j<2 and i%5==1:
            point_light(b.ctx,p,h-.655,71.,.31,(1.,.77,.53))
        # The paired lamps also have a throw. Group them by the rooms
        # behind each terrace rather than repeating a lit strip below it.
        if (i+3*j)%11 in ((0,3,6,7,10) if j<=1 else (3,6,9)):
            axis=unit(u)
            prev=(.12,5.92,11.36,16.58,21.61,26.45)[j]
            cool=j in (0,1) and p.real>197.
            tint=(.604,.867,1.) if cool else (1.,.773,.441)
            shop_spot(b,p,h-.641,p+axis*1.94j,prev+.56,
                      184.+57.*((i+j)%4),tint,68.,.105)


def shop_spot(b,p,z,target,h,watts,colour,beam=61.,soft=.17):
    """One recessed, directional retail lamp with a physical source radius."""
    data=bpy.data.lights.new("Mall · recessed spot","SPOT")
    data.color=colour
    data.energy=watts*GAIN
    data.spot_size=radians(beam)
    data.spot_blend=.73
    data.shadow_soft_size=soft
    ob=bpy.data.objects.new("Mall · recessed spot",data)
    ob.location=xyz(p,z)
    aim=Vector(xyz(target-p,h-z))
    ob.rotation_euler=aim.to_track_quat("-Z","Y").to_euler()
    b.ctx.coll.objects.link(ob)


def retail_stations(path,fractions):
    """Locate each jamb by length along the original facade."""
    total=run_length(path)
    edges=[]
    left=0.
    for a,q in zip(path,path[1:]):
        right=left+abs(q-a)
        if right>left+.00001:
            edges.append((left,right,a,q))
        left=right
    result=[]
    for f in fractions:
        s=f*total
        for lo,hi,a,q in edges:
            if hi>=s-.00001:
                result.append(lerp(a,q,(s-lo)/(hi-lo)))
                break
        else:
            result.append(path[-1])
    return result


def revolving_entrance(b,c,u,z,h):
    """Curved glazed vestibule beneath the first terrace, with open sectors."""
    n=-1j*u
    arc=[c+u*2.84*sin(pi*t/24)+n*2.84*cos(pi*t/24) for t in range(-12,13)]
    for i,(p,q) in enumerate(zip(arc,arc[1:])):
        b.bar(p,q,h-1.34,h-.29,.285,"brushed chrome")
        b.bar(p+n*.14,q+n*.14,h-1.37,h-1.29,.092,"street edge")
        if not 8<=i<16:
            b.line(p,q,z+.09,h-1.33,"arcade glazing")
            if i%2==0:
                b.post(p,z+.09,h-1.34,.053,"nickel",8)
    b.post(c,z+.035,h-1.21,.48,"brushed chrome",16)
    for angle in (.39,2.48,4.58):
        p=c+2.66*u*complex(cos(angle),sin(angle))
        b.line(c,p,z+.085,h-1.43,"shopfront")
        b.post(p,z+.08,h-1.42,.054,"nickel",8)
    b.post(c,h-1.32,h-1.22,2.77,"retail cove",24)
    shop_spot(b,c+n*1.28,h-1.47,c+n*2.75,z+.14,213.,(1.,.805,.542),73.)
    fitting(b,c+n*2.27,h-1.509,u,c+n*4.217,z+.143,
            1.907,.213,199.,(.685,.858,1.),"white lens","Vestibule threshold",104.)


def shop_section(b,A,B,j,k,z,h,style,R):
    """Ground vestibule, restaurants, window displays and shaded intervening bays."""
    a,n0=A
    q,n1=B
    u=unit(q-a)
    n=-1j*u
    L=abs(q-a)
    # Offset the threshold as well as the partition, and splay the reveals.
    # The floor slab above is independently curved in plan.
    front=(.42,-.75,1.29,.69,-.22,1.1,.33,.87)[style]
    step=(.04,.79,-.34,-.64,.15,-.33,0.,.22)[style]
    back=-R.uniform(4.68,5.82)
    def x(t,d):
        return lerp(a+n0*d,q+n1*d,t)
    def threshold(t):
        return x(t,front+step*(t-.5))
    active=style in (1,2,3,6,7)
    cool=style in (0,3)
    colour=(.355,.797,1.) if cool else (1.,.636,.282)
    wall=("retail shadow","retail oak","retail silk","retail green",
          "sun glass","retail shadow","retail ivory","retail plum")[style]
    edge="shop blue" if cool else "shop filament"
    b.line(x(0.,back),x(1.,back),z+.025,h,wall)
    b.face("paving" if j==0 else "wood",xyz(threshold(0),z+.021),
           xyz(threshold(1),z+.021),xyz(x(1.,back),z+.021),xyz(x(0.,back),z+.021))
    b.face("retail ivory" if active else "soffit",xyz(x(0.,back),h-.066),
           xyz(x(1.,back),h-.066),xyz(threshold(1),h-.066),xyz(threshold(0),h-.066))
    # Jamb returns and freestanding columns do not all meet the window line.
    b.bar(x(0.,-6.6),x(0.,1.67),z,h,.142,"grille" if j else "cream")
    b.bar(x(.014,back+.28),x(.014,front),z+.09,h-.09,.104,wall)
    if k%3==1 or j==0:
        b.post(x(.012,2.05),z,h,.291 if j==0 else .19,
               "nickel" if j else "cream",14)
    if active:
        # Light the back of the room with finite sources, leaving dark
        # sections, instead of putting one emitter across most of the bay.
        t0=R.uniform(.12,.30)
        t1=R.uniform(.68,.90)
        rear=back+.21
        high=h-R.uniform(.62,1.01)
        b.bar(x(t0,rear),x(t1,rear),high-.19,high+.12,.43,"retail shadow")
        b.bar(x(t0,rear+.228),x(t1,rear+.228),high-.14,high-.021,.067,edge)
        shop_spot(b,x(t1-.08,back+2.17),h-.21,x(t1-.24,back+.06),z+1.37,
                  83. if style!=7 else 58.,colour,58.)
        if style in (1,2,7):
            # Copper counter and offset illuminated shelves of a restaurant.
            d=-2.13 if style==1 else -.74
            left=.074 if k%2==0 else .388
            p,v=x(left,d),x(left+.516,d)
            b.bar(p,v,z+.04,z+1.03,.89,"retail oak")
            b.bar(p,v,z+1.03,z+1.15,.99,"retail silk")
            b.bar(p+n*.45,v+n*.45,z+.81,z+.902,.052,"retail cove")
            for r in (.12,.264,.45,.489,.78,.88):
                b.post(lerp(p,v,r),z+1.15,z+R.uniform(1.29,1.62),
                       R.uniform(.053,.127),R.choice(("glass","porcelain","brass")),7)
            for m in range(3):
                out=back+.34
                zl=z+.72+.626*m
                b.bar(x(.08,out),x(.457,out),zl,zl+.091,.51,"retail louvre")
                if m!=1:
                    b.bar(x(.09,out+.252),x(.43,out+.252),zl-.058,zl,.029,
                          "sunset" if style==1 else "flax3")
            for t in (.13,.46,.82):
                pos=lerp(p,v,t)
                drop=h-R.uniform(.87,1.481)
                b.post(pos,drop,h-.075,.021,"grille",5)
                b.post(pos,drop-.39,drop,.344,"retail cove",12,.105)
                b.post(pos,drop-.465,drop-.39,.266,"shop filament",12)
            shop_spot(b,lerp(p,v,.42),h-.25,lerp(p,v,.57),z+1.3,
                      54.,(1.,.685,.335),75.)
            if style==7:
                # Deep metal fins partially screen two adjoining interiors.
                for i in range(7):
                    pos=x(.12+i*.058,front-.35)
                    b.bar(pos-u*.09,pos+n*.62+u*.19,z+.16,h-.33,.073,"retail louvre")
        elif style==3:
            # Cool display beside a clear door, with a lit end wall inset.
            for m,t in enumerate((.16,.385,.77)):
                p=x(t,-1.88+.58*m)
                b.solid(rectangle(p,u,L*.144,.91),z+.03,z+.83+.23*m,
                        "retail green","retail ivory")
                b.bar(p-u*L*.07+n*.46,p+u*L*.07+n*.46,z+.61+.23*m,
                      z+.72+.23*m,.045,"shop blue")
                for i in range(3):
                    q0=p+(i-1)*u*.34
                    b.post(q0,z+.83+.23*m,z+1.17+.28*m,.11,"brass",7,.053)
            v=x(.91,back+.61)
            p=x(.91,-.28)
            b.bar(v,p,z+.28,h-.22,.141,"retail cobalt")
            b.bar(v-u*.08,p-u*.08,h-1.19,h-.81,.043,"shop frosted")
            shop_spot(b,x(.32,-.74),h-.24,x(.18,-1.5),z+.94,81.,(.42,.91,1.),67.)
        else:
            revolving_entrance(b,x(.5,front),u,z,h)
            for t in (.21,.81):
                b.post(x(t,-2.61),z+.19,h-.28,.167,"shop frosted",10)
    elif style in (0,5):
        # Darkness behind tinted glass, with a glimpse of a return at the
        # back. A continuous bright fill here would flatten the whole run.
        v=x(.63,back+.44)
        p=x(.72,front-1.37)
        b.bar(v,p,z+.42,h-.38,.26,"retail green" if cool else "lining")
        if (k+j)%3==1:
            b.bar(v,p,h-1.23,h-1.088,.29,"opal2" if cool else "flax2")
        if j==2 or (j==5 and k%2):
            for i in range(4):
                p=x(.071+.192*i,front-.52)
                b.bar(p,p+u*.354,z+.23,h-.12,.19,"bronze glass")
    # Light the real threshold returns. From the bridge these appear much
    # wider than the far back wall, especially around the inside radius.
    if active and style!=6:
        t=.079 if k%2 else .895
        d=front-.62
        side=x(t,d)
        deep=x(t,back+.76)
        lacquer="retail green" if cool else "bronze frame"
        b.bar(side,deep,z+.247,h-.434,.19,lacquer)
        away=u*(1. if t<.5 else -1.)
        b.bar(side+away*.142,deep+away*.142,h-.941,h-.583,.116,
              "dining cool" if cool else "dining amber")
        for level in (.94,1.64,2.36):
            b.bar(side+away*.24,deep+away*.24,z+level,z+level+.093,.412,"retail pearl")
        # Cornice above the entry and a narrow white cabinet beside the door.
        p=x(.14,front-.268)
        r=x(.78 if style!=7 else .534,front-.268)
        b.bar(p,r,h-.676,h-.21,.724,"retail shadow")
        b.bar(p+n*.371,r+n*.371,h-.592,h-.38,.071,
              "shop blue" if cool else "shop filament" if style==2 else "flax3")
        if j<2 or style==2:
            pos=x(.787 if k%2 else .193,front-.68)
            b.solid(rectangle(pos,u,1.13,.846),z+.071,z+1.22,"retail mirror","retail ivory")
            b.bar(pos-u*.47+n*.431,pos+u*.47+n*.431,z+.853,z+1.147,.038,
                  "dining cool" if cool else "dining opal")
            b.bar(pos-u*.539,pos+u*.539,z+2.508,z+2.611,.693,"retail pearl")
            b.bar(pos-u*.482,pos+u*.482,z+2.416,z+2.517,.63,"pier ivory")
            for k0 in (-1.,1.):
                spine(b,pos+u*(k0*.504),u,z+1.19,z+2.53,.053,.058,"washed brass")
            b.post(pos,z+1.204,z+1.87,.19,"brass",8,.096)
        if j<2 or (j==3 and k%2):
            point_light(b.ctx,x(.41,front+.231),h-1.013,63. if cool else 47.,
                        .386,(.318,.715,1.) if cool else (1.,.647,.261))
    # Pools at human scale. A few conspicuous brass or opal pendants over
    # the nearer counters, with a floor-to-floor change of occupancy.
    if active and style!=6:
        R0=Random(13631+37*j+603*k+style)
        colour=(.238,.74,1.) if cool else (1.,.642,.294)
        lens="peacock lens" if cool else ("opal lens" if style==2 else "apricot lens")
        span=min(3.17,L*R0.uniform(.231,.512))
        loc=x(.42 if k%2 else .563,front-.504)
        # Inside the glass and clear of the transom. The light falls on
        # real shelves, the pale soffit of the inner bay and its counter.
        fitting(b,loc,h-.478,u,x(.551,-2.381),z+1.121,
                span,.293,R0.uniform(184.,309.) if j<2 else R0.uniform(126.,202.),
                colour,lens,"Lake restaurant",106.)
        if j in (0,1,3,5) or style==2:
            side=.812 if k%2 else .204
            pos=x(side,front+.453)
            # Frosted face of a cabinet at one end of the opening only.
            b.bar(pos-u*.563,pos+u*.563,z+.141,z+1.053,.486,"retail louvre")
            b.bar(pos-u*.603,pos+u*.603,z+1.043,z+1.173,.543,"retail pearl")
            b.bar(pos-u*.463+n*.252,pos+u*.463+n*.252,z+.572,z+1.001,.041,
                  "dining cool" if cool else "apricot glass")
            for m in range(3):
                point=pos+u*(m-1)*.308
                b.post(point,z+1.176,z+R0.uniform(1.386,1.803),.111,
                       "brass" if m!=2 else "retail ivory",7,.057)
            fitting(b,pos+n*.28,z+2.423,u,pos,z+1.192,
                    1.241,.23,36.,(.61,.891,1.) if cool else (1.,.762,.465),
                    "white lens" if cool else "opal lens","Merchandise",82.)
            for sign in (-1,1):
                spine(b,pos+u*.589*sign+n*.221,u,z+1.1,z+2.48,.034,.057,"bronze frame")
        if style in (1,2) and (j==3 or k%3!=1):
            for m in range(2 if L<8. else 3):
                p=x(.296+.137*m,front+.614)
                low=h-R0.uniform(1.123,1.763)
                b.post(p,low+.424,h-.056,.019,"black steel",6)
                b.post(p,low,low+.427,.286,"dining amber" if style==1 else "dining opal",10,.193)
                b.post(p,low-.07,low,.253,lens,10)
        # Spill from selected shop heads lights the slab and the glass
        # rail in front. Preserve dark stretches on the uppermost levels.
        if j<2 or (k+2*j)%5 in (0,2):
            target=x(.55,front+2.64)
            fitting(b,x(.55,front+1.45),h-.516,u,target,z+.111,
                    min(2.41,span),.168,R0.uniform(95.,186.),
                    (.482,.817,1.) if cool else (1.,.739,.418),
                    "white lens" if cool else "opal lens","Dining terrace",115.)
    elif style==5 and k%3!=2:
        pos=x(.38,front-.283)
        b.bar(pos-u*.816,pos+u*.816,h-1.552,h-1.294,.233,"cafe amber")
        shop_spot(b,pos,h-1.729,x(.256,front-1.417),z+.764,86.,
                  (1.,.54,.173),55.,.116)
    # A few open fronts extend towards the terrace, others have glass
    # folded back at the threshold and a deep transom casting a shadow.
    count=max(3,round(L/(1.53 if style in (3,5) else 1.98)))
    for i in range(count):
        f=(i+.5)/count
        p=threshold(i/count)
        v=threshold((i+1)/count)
        open_leaf=(style==6 and .15<f<.85) or (style==1 and .21<f<.79)
        if open_leaf:
            if style==1 and (f<.36 or f>.64):
                side=p if f<.5 else v
                free=side-n*1.33+u*(.24 if f<.5 else -.24)
                b.line(side,free,z+.055,h-.84,"arcade glazing")
                spine(b,free,u,z,h-.84,.091,.128,"nickel")
            b.line(p,v,h-.83,h-.05,"arcade glazing")
        else:
            b.line(p,v,z+.061,h-.05,"arcade glazing" if active else "showcase glazing")
            spine(b,p+n*.048,u,z,h,.115 if i%3==0 else .075,.164,"grille")
        b.bar(p+n*.039,v+n*.039,h-.936,h-.816,.17,"grille")
    if active and j in (0,1,3,5) and style!=6:
        # Narrow ceiling insets remain behind the forward overhang.
        s=.12 if k%2 else .56
        d=front+1.08
        b.bar(x(s,d),x(s+.283,d),h-.90,h-.29,.286,"retail shadow")
        b.bar(x(s+.017,d+.176),x(s+.264,d+.176),h-.78,h-.46,.076,
              "shop blue" if cool else "flax4")


def shop_run(b,path,j,z,h,styles,R):
    # The structural divisions group dining rooms of unequal widths. Keep
    # the main column axes at about 30%, 60% and 81% through the bend.
    fractions=((0,.078,.193,.296,.392,.472,.553,.627,.718,.817,.91,.952,1),
               (0,.098,.136,.296,.39,.461,.521,.637,.691,.817,.898,.95,1),
               (0,.095,.189,.296,.347,.468,.549,.602,.718,.817,.882,.934,1),
               (0,.104,.199,.296,.371,.456,.542,.601,.686,.817,.89,.946,1),
               (0,.098,.179,.296,.374,.436,.519,.59,.699,.817,.871,.934,1),
               (0,.082,.154,.296,.396,.483,.517,.613,.713,.817,.865,.945,1))
    stops=fractions[j] if len(styles)>4 else ((0.,.19,.451,.677,1.)
                                            if j==0 else (0.,.318,.472,.717,1.))
    pts=retail_stations(path,stops)
    sections=[(p,unit(r-p)) for p,r in zip(pts,parallel(pts,1.))]
    for k,style in enumerate(styles):
        shop_section(b,sections[k],sections[k+1],j,k,z,h-.492,style,R)
    a,n=sections[-1]
    b.bar(a-n*6.5,a+n*1.78,z,h-.49,.175,"brushed chrome")


def fashion_avenue(b,P):
    R=Random(2638)
    path=frontage(P,120-43j,224-37j)
    extra=frontage(P,224-37j,259-54j)
    soft=eased(path)
    full=eased(path+extra[1:])
    extension=run_length(full)-run_length(soft)
    # Six separate white edges in the higher waterfront view and the
    # installer's upward view. The two bottom floors continue under the
    # double-height display. Upper decks end where it meets the inside bend.
    levels=(.12,5.92,11.36,16.58,21.61,26.45,30.96)
    overhang=((7.45,8.57,8.12,6.96,7.07),
              (6.34,7.47,6.28,5.30,5.95),
              (5.38,6.72,5.25,4.53,5.13),
              (5.14,6.34,5.56,4.81,5.34),
              (4.86,5.88,5.16,4.67,5.07),
              (4.99,6.07,5.33,4.96,5.44))
    # Stable shop groups. Glazed entries, bright and shaded dining, cool
    # displays and closed units occupy different stretches of the same arc.
    stores=((0,4,0,3,3,0,6,7,1,4,2,0),
            (4,0,0,5,3,0,2,1,0,0,7,2),
            (0,0,4,4,0,5,5,0,4,1,2,5),
            (4,5,0,1,7,2,1,5,0,2,2,0),
            (5,0,4,0,0,5,4,0,1,7,2,0),
            (0,4,4,0,0,0,5,1,5,4,3,0))
    trim(b,soft,-7.81,19.89,levels[-1],"blackened")
    # Independent drum above the upper dining floor, with a smaller
    # supporting volume inside the shop perimeter.
    c=153.8-28.1j
    drum=circle(c,31.6,72)
    b.solid(circle(c,22.2,56),19.94,levels[-1]-.04,"blackened","dark slab")
    b.solid(drum,levels[-1]-.06,35.38,"deep gold","dark slab",True)
    b.lip(drum,35.11,35.42,.31,"bronze")
    b.lip(drum,31.09,31.39,.19,"brushed chrome")
    for i,(p,u) in enumerate(along(drum,4.64,True)):
        spine(b,p-.08j*u,u,31.26,35.24,.42,.24,"glass")
        if i%3:
            b.bar(p-.15j*u-u*.23,p-.15j*u+u*.23,35.12,35.25,.12,"brass")
    prior=None
    for j,(z,h) in enumerate(zip(levels,levels[1:])):
        lengthened=j<2
        plan=full if lengthened else soft
        rim=lake_edge(plan,overhang[j],extension if lengthened else 0.)
        deck_section(b,plan,rim,h,j)
        shop_run(b,soft,j,z,h,stores[j],R)
        if lengthened:
            shop_run(b,eased(extra),j,z,h,((4,6,3,0),(0,1,2,3))[j],R)
            # Daylit-looking inner shop under the deep glazed display.
            if j==1:
                ea,eq=retail_stations(eased(extra),(.761,.955))
                n=-1j*unit(eq-ea)
                b.bar(ea+n*1.92,eq+n*1.92,h-1.61,h-.68,.62,"retail shadow")
                b.bar(ea+n*2.26,eq+n*2.26,h-1.47,h-.783,.08,"shop blue")
                shop_spot(b,(ea+eq)*.5+n*2.07,h-1.71,(ea+eq)*.5+n*2.83,
                          z+.08,394.,(.154,.74,1.),78.)
                fitting(b,(ea+eq)*.5+n*2.41,h-1.77,unit(eq-ea),
                        (ea+eq)*.5+n*4.098,z+.095,
                        3.22,.281,241.,(.161,.709,1.),"peacock lens","Cyan shop",107.)
        if prior is not None:
            for i,(p,u) in enumerate(along(parallel(prior,-1.47),3.38,shift=.66)):
                if i%8 in (0,1,2) and j in (1,3,4):
                    table(b,p,u,z,R)
                elif i%6==4 and j in (1,2,4,5):
                    planter(b,p,u,z,2.43,R)
        prior=rim


def upper_store(b,P):
    path=frontage(P,224-37j,259-54j)
    u=unit(path[-1]-path[0])
    n=-1j*u
    # Place the projecting rectangular frame beyond the curved shop datum.
    # Two accessible floors and the rear wall recede behind the glass.
    depth=max(dot(p-path[0],n) for p in path)+1.58
    a=path[0]+n*depth
    q=path[-1]+n*depth
    b.bar(a-n*8.46,q-n*8.46,11.22,28.4,2.81,"slate")
    for p in (a,q):
        b.bar(p-n*7.61,p+n*.45,11.22,28.4,1.47,"slate")
    b.bar(a+n*.41,q+n*.41,11.27,12.97,1.63,"sandstone")
    b.bar(a-n*3.44,q-n*3.44,11.28,14.79,7.36,"slate")
    b.bar(a-n*3.66,q-n*3.66,19.02,19.24,6.94,"brushed chrome")
    b.bar(a-n*3.44,q-n*3.44,25.16,28.39,7.36,"soffit")
    # Deep double-height display with real interior subdivisions and ceiling.
    x=a+u*1.93+n*.74
    y=q-u*1.93+n*.74
    picture_frame(b,x-n*.28,y-n*.28,13.0,27.0,1.77,"cream",2.02)
    b.bar(x-n*.45,y-n*.45,25.2,25.97,1.9,"slate")
    R=Random(21126)
    for j in range(14):
        p=lerp(x,y,j/14)
        r=lerp(x,y,(j+1)/14)
        b.line(p-n*7.43,r-n*7.43,14.79,25.16,R.choice(("opal1","sun glass","bronze glass","pearl","glass","film grey")))
        b.line(p+n*.19,r+n*.19,14.78,25.19,"arcade glazing")
        spine(b,p+n*.232,u,14.77,25.18,.141,.113,"nickel")
        b.bar(p-n*.27,r-n*.27,19.0,19.21,.85,"bronze")
        b.bar(p-n*4.18,r-n*4.18,23.47,23.56,.63,"flax3" if j%3 else "opal2")
        b.bar(p-n*.47,r-n*.47,14.80,15.16,.61,"slate")
        b.bar(p-n*.44,r-n*.44,16.03,16.13,.61,"brushed chrome")
        if 3<=j<=8:
            b.bar(p-n*.27,r-n*.27,15.17,15.79,.52,"film grey")
            b.bar(p-n*.20,r-n*.20,15.79,15.91,.54,"opal3")
            for k in range(3):
                loc=lerp(p,r,(k+.5)/3)-n*.29
                b.post(loc,15.91,16.29,.109,"brass" if k==1 else "shade",5)
        if j%3!=2:
            b.line(p-n*5.63,r-n*5.63,15.01,18.65,R.choice(("retail cobalt","retail ivory","film grey","glass")))
            b.line(p-n*4.84,r-n*4.84,20.01,22.61,R.choice(("bezel","retail silk","retail oak")))
            b.bar(p-n*.03,r-n*.03,18.85,19.04,.91,"silver")
            b.post((p+r)*.5-n*3.83,22.39,22.72,.19,"flax4",8)
        if j in (0,4,9,13):
            b.bar(p-n*7.37,p-n*1.55,14.8,25.09,.115,"grille")
        if j in (2,7,11):
            for height in (18.63,24.32):
                pos=(p+r)*.5-n*3.11
                b.bar(pos-u*.68,pos+u*.68,height,height+.143,.43,
                      "opal4" if height<20 else "flax3")
                shop_spot(b,pos,height-.17,pos-n*1.66,height-2.36,282.,
                          (.65,.85,1.) if height<20 else (1.,.74,.51),69.)
                fitting(b,pos+n*.863,height-.16,u,pos-n*1.24,height-2.76,
                        1.563,.244,132. if height<20 else 97.,
                        (.691,.917,1.) if height<20 else (1.,.694,.382),
                        "white lens" if height<20 else "opal lens","Display mezzanine",111.)
        if j in (2,3,4,9,12):
            # White display island behind the double-height mullions.
            w=(p+r)*.5-n*2.05
            b.solid(rectangle(w,u,1.82,.93),15.3,16.48,"retail ivory")
            b.bar(w-u*.87+n*.48,w+u*.87+n*.48,16.13,16.36,.059,"shop frosted")
            for m in (-1,0,1):
                b.solid(rectangle(w+u*m*.56,u,.4,.42),16.48,
                        17.37-.21*abs(m),"retail cobalt" if m==0 else "silver")
        if j in (1,5,6,10,11):
            v=(p+r)*.5-n*1.71
            b.post(v,21.78,25.12,.031,"nickel",6)
            b.post(v,21.49,21.81,.379,"flax4",10,.233)
        if j in (0,1,8,9,13):
            b.solid(rectangle((p+r)*.5-n*.23,u,1.16,.22),16.68,18.11,"bronze glass")
            b.bar(p-n*.13,r-n*.13,17.53,17.67,.10,"opal3")
    for h in (17.2,19.17,21.35,23.04):
        b.bar(x+n*.283,y+n*.283,h,h+.065,.092,"blackened")
    b.bar(x-n*.85,y-n*.85,27.77,28.12,.62,"nickel")
    # Flank stone walls and slit vents.
    for start,sign in ((a,-1),(q,1)):
        p=start+u*sign*1.48
        b.solid(rectangle(p,u,3.25,1.45),11.36,28.8,"deep gold")
        spine(b,p+n*.736,u,15.43,25.68,.31,.29,"blackened")


def display_case(b,a,q,z,h,kind):
    """Recessed bevel, front glass and original faceted metal relief."""
    u=unit(q-a)
    n=-1j*u
    p=a+u*.53
    r=q-u*.53
    H=h-z
    W=abs(r-p)
    ink=("retail plum","retail cobalt","retail shadow",
         "retail oak","retail plum","retail shadow")[kind]
    b.bar(p-n*.51,r-n*.51,z,h,.18,ink)
    # The returns have their own narrow cove. Oblique views see the dark
    # inner frame, the brass face, then a second setback to the relief.
    picture_frame(b,p,r,z,h,.34,"lit recess",1.19)
    picture_frame(b,p+n*.612,r+n*.612,z+.18,h-.18,.168,"gilded frame",.094)
    picture_frame(b,p+n*.18,r+n*.18,z+.41,h-.41,.106,"brass",.47)
    picture_frame(b,p-n*.054,r-n*.054,z+.57,h-.57,.071,"retail louvre",.39)
    b.line(p+u*.34+n*.469,r-u*.34+n*.469,z+.35,h-.35,"showcase glazing")
    def face(t,d,f):
        return xyz(p+u*t*W+n*d,z+H*f)
    # Non-lettered folded relief replaces printed campaigns and logos. Each
    # case has a different fold centre, colour, fan and depth of reveal.
    cx=(.36,.51,.615,.42,.575,.46)[kind]
    cz=(.433,.648,.407,.561,.548,.46)[kind]
    finish=("retail silk","brushed chrome","brass","retail ivory",
            "retail louvre","retail green")[kind]
    if kind in (0,3,5):
        for i in range(7):
            s=i/6.
            t0=.147+.47*s
            t1=cx+.29*(s-.42)
            t2=.398+.43*s
            y=.24+.086*sin(s*5.+kind)
            top=.765+.084*cos(4.*s+kind)
            root=face(t0,-.32,y)
            ridge=face(t1,.24-.23*abs(2*s-1),cz)
            tip=face(t2,-.26,top)
            joint=face(t1+.057,.029,cz+.074)
            b.face(finish,root,ridge,joint)
            b.face("retail cove" if i in (1,4) else "bronze",ridge,tip,joint)
            b.face("lit recess" if i==2 else "brass",root,face(t0+.028,-.28,y),ridge)
    else:
        # Gem-like facets in front of a coloured backing. Neither the
        # perimeter nor the internal planes form continuous type strokes.
        for i in range(11):
            def facet(t,radius,depth):
                f=TAU*(t/11.+.072*kind)
                return face(cx+radius*.246*cos(f),depth,cz+radius*.163*sin(f))
            scale=.85+.17*cos(i*1.68+kind)
            b.face(finish if i%3 else "retail cove",face(cx,.271,cz),
                   facet(i,.689,.111),facet(i+1,.689,.111))
            b.face("lit recess" if i in (2,7) else "brushed chrome",
                   facet(i,.689,.111),facet(i,scale,-.28),facet(i+1,.689,.111))
        for i in range(4):
            p0=p+u*W*(.19+.155*i)-n*.061
            zh=z+H*(.256 if kind==1 else .751)
            b.post(p0,zh,zh+.18+.067*i,.106,"silver" if i!=2 else "cafe amber",8)
    # Aim at the relief from a recessed, warm light in the top edge.
    lamp=p+u*W*(.27 if kind%2 else .69)+n*.364
    target=p+u*W*cx+n*.047
    shop_spot(b,lamp,h-.52,target,z+H*cz,72. if kind%2 else 109.,
              (.725,.823,1.) if kind in (1,4) else (1.,.701,.414),55.,.104)
    b.bar(p+u*.42+n*.41,r-u*.42+n*.41,h-.56,h-.48,.084,"retail cove")
    # Grazing light from the projecting frame. A fixture at the back
    # cannot reach the bevel or the foremost folded surfaces.
    shop_spot(b,p+u*W*.66+n*1.26,h-.067,p+u*W*.52+n*.008,z+H*.538,
              117.,(1.,.638,.309),48.,.123)
    for sign,t in ((1.,.045),(-1.,.955)):
        v=p+u*W*t
        b.bar(v-u*.087,v+u*.087,z+.52,h-.51,.787,"bronze frame")
        b.bar(v+n*.433,v+n*.533,z+.72,h-.74,.073,"rib glint")
        tip=v+u*sign*.111+n*.497
        for f in range(7):
            base=z+.718+f*(h-z-1.44)/7.
            b.bar(tip,tip+u*sign*.122,base,base+.412,.071,
                  "rib uplight" if f in (0,6) else "rib glint")
    b.bar(p-u*.269+n*.746,r+u*.269+n*.746,h-.126,h+.117,1.18,"retail louvre")
    b.bar(p+n*1.226,r+n*1.226,h-.171,h-.097,.097,"gold reveal")


def arcade_lantern(b,c,u):
    """Pierced lantern at the change from dining gallery to tall cases."""
    n=-1j*u
    b.solid(rectangle(c,u,1.49,1.31),.14,15.91,"retail shadow")
    for side in (-1.,1.):
        p=c+u*(side*.786)+n*.71
        spine(b,p,u,.14,16.47,.139,.16,"brass","gold reveal")
    for f in range(12):
        z=.65+f*1.21
        for j in range(3):
            p=c+n*.702+u*(j-1)*.42
            for sign in (-1,1):
                b.post(p-u*.24*sign,z,z+.598,.041,"store brass",5,.042,p+u*.24*sign)
                b.post(p+u*.24*sign,z+.598,z+1.21,.041,"brass",5,.042,p-u*.24*sign)
            if (f+j)%3:
                b.post(p+n*.052,z+.482,z+.65,.068,"flax4",6)
    b.solid(rectangle(c,u,1.92,1.74),15.41,15.63,"brass")
    b.solid(rectangle(c,u,1.59,1.39),15.63,16.42,"incandescent")
    for i in range(-3,4):
        spine(b,c+u*i*.246+n*.73,u,15.65,16.48,.042,.107,"bronze")
    b.solid(rectangle(c,u,1.86,1.68),16.42,16.65,"retail louvre")


def cafe_gallery(b,a,q,j,R):
    """Outdoor tables behind the projecting parapet and under a fixed canopy."""
    u=unit(q-a)
    n=-1j*u
    c=(a+q)*.5
    b.bar(a-n*2.7,q-n*2.7,12.16,16.21,.221,"retail shadow")
    b.bar(a-n*2.43,q-n*2.43,13.81,14.13,.31,
          "opal2" if j in (0,2,8) else "retail cove")
    b.bar(a+n*3.49,q+n*3.49,12.15,12.84,.61,"dark slab")
    b.line(a+n*3.71,q+n*3.71,12.84,13.43,"arcade glazing")
    b.bar(a+n*3.71,q+n*3.71,13.43,13.49,.105,"brass")
    b.post(a+n*3.7,12.84,13.46,.058,"nickel",6)
    p=c+n*.52
    for side in (-1,1):
        table(b,p+u*(1.49*side),u,12.19,R)
        if (j+int(side))%4!=1:
            c0=p+u*(1.49*side)
            b.post(c0,13.21,13.411,.103,"dining amber",8)
            b.post(c0,13.409,13.461,.14,"washed brass",8)
    if j in (0,1,3,4,8,10,11):
        # Independent lights under canvas. Lower the source beneath the
        # folded fabric skirt so that it reaches the actual table edges.
        p0=p+u*.62+n*.34
        fitting(b,p0,14.716,u,p+u*1.46,13.055,.612,.171,
                67.+23.*(j%3),(1.,.636,.327),"opal lens","Gallery table")
    if j in (0,1,2,4,9,11):
        b.post(p,12.19,15.704,.044,"bronze",6)
        base=rectangle(p,u,3.58,2.48)
        peak=shrink(base,.08,p)
        b.join(base,14.97,peak,15.72,"retail silk" if j%2 else "shade")
        b.skin(base,14.83,14.97,"retail oak")
        b.lid(peak,15.72,"retail silk")
    else:
        b.bar(a+n*1.23,q+n*1.23,15.29,15.63,4.18,"retail shadow")
        b.bar(a+n*3.35,q+n*3.35,15.35,15.47,.09,"bezel")
        b.bar(c+n*1.13-u*1.42,c+n*1.13+u*1.42,15.15,15.27,.236,"opal3")


def promenade_shop(b,a,q,j,z,h,upper,R):
    u=unit(q-a)
    n=-1j*u
    c=(a+q)*.5
    W=abs(q-a)
    style=(1,0,2,1,3,0,2,3,1,3,0,2,0,3,1)[j]
    if upper:
        style=(3,2,0,3,2,0,2,3,2,1,3,2,0,1,3)[j]
    near=(.46,-.26,1.27,.12)[style]
    back=-(4.7+.31*(j%4))
    wall=("retail shadow","retail oak","retail silk","retail cobalt")[style]
    lens=("opal2","shop filament","shop frosted","cyan sign")[style]
    b.bar(a+n*back,q+n*back,z,h,.223,wall)
    b.bar(a+n*back,a+n*1.49,z,h,.38,"retail louvre")
    b.bar(a-n*1.71,q-n*1.71,h-.29,h-.14,6.49,"retail ivory")
    if style:
        # Cabinets and irregular returns behind the threshold.
        left=.13 if j%2 else .39
        p=lerp(a,q,left)+n*(back+.381)
        r=p+u*W*.46
        b.bar(p,r,z+.34,h-.77,.47,"retail green" if style==3 else "retail oak")
        for i in range(4):
            zh=z+1.05+.765*i
            b.bar(p+n*.352,r+n*.352,zh,zh+.11,.45,"retail silk")
            if i in (0,3):
                b.bar(p+n*.57,r+n*.57,zh-.063,zh,.072,lens)
            for k in range(4):
                loc=lerp(p,r,(k+.46)/4)+n*.464
                b.post(loc,zh+.11,zh+R.uniform(.246,.587),.127,
                       "retail ivory" if (i+k)%3 else "brass",6,.097)
        d=c-n*(.67+.29*style)+u*(.71 if j%2 else -.63)
        b.solid(rectangle(d,u,W*.53,1.23),z+.05,z+1.18,"retail oak","retail ivory")
        b.bar(d-u*W*.25+n*.618,d+u*W*.25+n*.618,z+.83,z+.971,.042,"retail cove")
        b.bar(p+n*1.82,r+n*1.82,h-.45,h-.32,.23,lens)
        shop_spot(b,lerp(p,r,.39)+n*1.93,h-.56,lerp(p,r,.67),z+1.84,
                  319. if not upper else 154.,
                  (.417,.78,1.) if style==3 else (1.,.707,.389),65.)
        tint=(.433,.861,1.) if style==3 else (1.,.704,.396)
        # The old rear coves are nearly edge-on at the bridge bearing.
        # An actual shop canopy also illuminates the front island and the
        # short wall perpendicular to this view.
        fitting(b,d+n*.974,h-.616,u,d,z+1.23,
                W*.365,.338,151. if upper else 276.,tint,
                "white lens" if style==3 else "opal lens","Arcade interior",104.)
        if not upper or j in (1,3,8,11):
            shelf_return=lerp(a,q,.836)+n*(near-.676)
            b.bar(shelf_return,shelf_return-n*1.87,z+.376,h-1.64,.097,
                  "cool lining" if style==3 else "shade lining")
            for ht in (.943,1.91,2.743):
                p0=shelf_return-u*.116
                b.bar(p0,p0-n*1.826,z+ht,z+ht+.083,.293,"washed brass")
                if ht>1.:
                    b.bar(p0-u*.149,p0-u*.149-n*1.78,z+ht-.133,z+ht-.038,
                          .057,"dining cool" if style==3 else "dining amber")
            fitting(b,shelf_return-n*.796-u*.48,h-1.631,n,shelf_return-n*.992,z+1.77,
                    1.63,.133,51.,tint,"white lens" if style==3 else "opal lens",
                    "Return shelf",89.)
    for i in range(4):
        p=lerp(a,q,i/4)+n*near
        r=lerp(a,q,(i+1)/4)+n*near
        if upper or style==0 or i in (0,3):
            b.line(p,r,z+.13,h-.317,"showcase glazing" if upper else "arcade glazing")
        else:
            v=p if i==1 else r
            b.line(v,v-n*1.202,z+.063,h-1.31,"arcade glazing")
            b.line(p,r,h-1.32,h-.28,"shopfront")
            spine(b,v-n*1.202,u,z+.04,h-1.33,.073,.142,"nickel")
        if i!=2 or upper:
            spine(b,p+n*.073,u,z,h-.28,.097,.18,"blackened")
    b.bar(a+n*near,q+n*near,h-1.38,h-1.27,.16,"brass")
    # Narrow freestanding stone piers expose the glass on the return.
    # Keep this open behind the front moulding. A solid 3.6 m side wall
    # would occupy almost the entire doorway in the oblique bridge view.
    spine(b,a+n*3.58,u,z,h,.671,.69,"beach stone")
    spine(b,a+n*3.69,u,z+.04,z+.526,.886,.97,"riverstone")
    spine(b,a+n*3.69,u,h-.724,h-.365,.909,1.05,"retail pearl")
    spine(b,a+n*3.94,u,z+.551,h-.73,.28,.145,"bronze frame")
    for m in range(6):
        base=z+.61+(h-z-1.364)*m/6
        spine(b,a+n*3.956,u,base,base+.031,.689,.073,"wadi joint")
    for side in (-1.,1.):
        p=a+u*.425*side
        b.bar(p+n*.22,p+n*3.68,z+.07,z+.293,.183,"riverstone")
        b.bar(p+n*.22,p+n*3.68,h-.641,h-.362,.189,"bronze frame")
        spine(b,p+n*3.931,u,z+.28,h-.27,.115,.177,"rib glint")
        spine(b,p+n*4.029,u,z+.31,h-.34,.066,.064,"gilded frame")
        spine(b,p+n*3.533,u,z+.53,h-.69,.113,.133,"retail mirror")
        spine(b,p+n*3.142,u,z+.293,h-.63,.091,.102,"washed brass")
    # Corner exhibition cabinet. Its glass cheeks face along the quay.
    # Leave several corners open for the doors and the dining terrace.
    if (not upper and j%4!=1) or (upper and j in (0,3,8,10,11,14)):
        loc=a+n*1.774
        pos=a+n*2.944
        start=a+n*.476
        b.solid(rectangle(loc,u,.819,2.51),z+.27,z+.943,"riverstone","retail pearl")
        b.solid(rectangle(loc,u,.863,2.571),h-1.42,h-1.088,"bronze frame","retail mirror")
        b.bar(start,pos,h-1.54,h-1.402,.6,
              "dining cool" if style==3 else "dining amber" if upper else "dining opal")
        for sign in (-1.,1.):
            dx=u*(sign*.403)
            b.line(start+dx,pos+dx,z+.948,h-1.41,"arcade glazing")
            for k in range(3):
                spine(b,lerp(start,pos,k*.5)+dx,u,z+.923,h-1.411,.049,.064,"washed brass")
        for fi,lev in enumerate((1.73,2.589,3.42)):
            b.bar(start,pos,z+lev,z+lev+.074,.768,"retail pearl")
            for c0 in (.19,.53,.764):
                loc=lerp(start,pos,c0)
                b.post(loc,z+lev+.073,z+lev+.423,.119,
                       ("retail ivory","brass","retail cobalt")[(j+fi)%3],8,.074)
        if j in (0,2,3,5,7,9,11,12):
            point_light(b.ctx,lerp(start,pos,.55)+u*.51,h-1.517,
                        24.,.211,(1.,.671,.349) if style!=3 else (.31,.797,1.))
    # Door head with recessed highlights, adjacent metal reveals and
    # separate illuminated returns visible above the shop threshold.
    p=a+u*.773+n*(near+.113)
    r=q-u*.773+n*(near+.113)
    b.bar(p,r,h-1.39,h-.883,.54,"retail shadow")
    b.bar(p+n*.284,r+n*.284,h-1.151,h-1.033,.053,lens)
    if style and (not upper or j%2):
        point_light(b.ctx,c+n*(near+.73),h-1.625,89. if upper else 121.,.407,
                    (1.,.706,.362) if style!=3 else (.227,.679,1.))
        inlay=lerp(p,r,.719)
        b.bar(inlay-u*.644,inlay+u*.644,z+.147,z+1.324,.751,"retail mirror")
        b.bar(inlay-u*.614,inlay+u*.614,z+1.308,z+1.435,.861,"retail pearl")
        for i in range(-1,2):
            b.post(inlay+u*.407*i,z+1.414,z+1.684+.179*(i==0),.133,"brass",9,.084)
    if not upper or j%2:
        shop_spot(b,a+n*4.527,z+.299,a+n*3.96,h-1.112,89.,
                  (1.,.679,.371),37.,.092)
    if style and (not upper or j in (0,1,3,8,10)):
        # External day-to-night spill across the face of the narrow pier.
        # Leave alternate landing bays in shadow. No added contour runs.
        loc=c-u*.166*W+n*2.937
        fitting(b,loc,h-.731,u,a+u*.582+n*2.281,z+1.862,
                1.353,.193,87.+19.*((j+upper)%4),
                (.625,.872,1.) if style==3 else (1.,.712,.409),
                "white lens" if style==3 else "opal lens","Stone return",104.)
    b.bar(a+n*3.62,q+n*3.62,h-.47,h,.69,"deep gold")
    b.bar(a+n*4.022,q+n*4.022,h-.41,h-.285,.108,"gilded frame")
    if not upper:
        # Stone projecting canopies shelter the doors. Tiny light slots
        # sit at different widths and positions in the fascia, without type.
        span=W*(.33 if j%3 else .43)
        c=c+n*(4.17 if j%2 else 3.91)
        b.bar(c-u*span,c+u*span,h-1.26,h-.88,2.35,"dark slab")
        b.bar(c-u*span+n*1.19,c+u*span+n*1.19,h-1.19,h-1.101,.068,"brass")
        b.bar(c-u*span*.64+n*1.253,c+u*span*.45+n*1.253,h-1.12,h-.922,.043,lens)
        for side in (-1,1):
            b.post(c+u*span*.65*side,h-1.324,h-1.24,.139,"rail pin",8)
        if j not in (1,5,10):
            cold=style==3 or j==2
            fitting(b,c+n*.306,h-1.392,u,c+n*2.67,z+.047,
                    1.376+.314*(j%4),.222,178.+53.*(j%4),
                    (.504,.814,1.) if cold else (1.,.673,.312),
                    "white lens" if cold else "opal lens","Arcade paving",102.)
    else:
        b.line(a+n*3.18,q+n*3.18,z+.18,z+1.19,"arcade glazing")
        b.bar(a+n*3.18,q+n*3.18,z+1.19,z+1.27,.11,"brass")
        if j in (0,1,4,9,12):
            b.bar(c-u*1.76+n*.28,c+u*1.76+n*.28,z+2.41,z+3.27,.41,wall)
            b.bar(c-u*1.37+n*.51,c+u*.86+n*.51,z+2.62,z+2.902,.058,lens)

def southerly_front(b,P):
    """The older gold shopping wing. Two facade rhythms share one curved plan."""
    path=frontage(P,262-44j,324-122j)
    R=Random(5217)
    # Separate upper gallery over five smaller shopfronts, then a three-bay
    # taller section and the return. The larger upper display run begins
    # farther along the wall than the shop at the western corner.
    lower=retail_stations(path,(0,.073,.142,.209,.278,.347,.417,.487,
                                .557,.621,.688,.753,.817,.88,.94,1.))
    upper=retail_stations(path,(0,.163,.237,.311,.385,.459,.533,.607,
                                .773,.851,.928,1.))
    for i,(a,q) in enumerate(zip(upper,upper[1:])):
        u=unit(q-a)
        n=-1j*u
        b.bar(a-n*1.16,q-n*1.16,15.82,27.11,1.18,"deep gold")
        b.bar(a-n*.38,q-n*.38,26.27,27.47,1.51,"dark slab")
        b.bar(a-n*3.38,q-n*3.38,26.93,27.22,7.08,"dark slab")
        b.bar(a-n*.38,a+n*.84,15.96,26.39,.59,"retail louvre")
        if i in (0,7):
            # Folded brass screen, lit separately at the upper and lower
            # ends of each valley. Long dark intervals remain in the metal.
            for k in range(12):
                p=lerp(a,q,k/12)
                r=lerp(a,q,(k+1)/12)
                # Independent, separated fins, with actual dark pockets
                # between and luminous tips at opposite ends of each blade.
                middle=lerp(p,r,.55)
                nose=middle+n*1.03
                b.line(p-n*.28,r-n*.28,16.31,26.09,"retail shadow")
                b.bar(middle-n*.29,nose,16.39,25.92,.247,"bronze frame")
                spine(b,nose,u,16.51,25.88,.178,.144,"retail louvre")
                for side in (-1,1):
                    dx=side*u*.136
                    b.line(middle+dx,nose+dx,16.67,25.67,"rib glint")
                    for low0,high0,depth0,finish in (
                            (16.57,16.96,1.08,"rib uplight"),
                            (16.96,17.87,.72,"lit recess"),
                            (24.01,25.27,.68,"lit recess"),
                            (25.27,25.79,1.08,"rib uplight")):
                        b.line(middle+dx*1.031,middle+dx*1.031+n*depth0,
                               low0,high0,finish)
                x=middle-u*.119+n*1.09
                y=middle+u*.119+n*1.09
                b.line(x,y,16.51,17.11,"gilded frame")
                b.line(x,y,24.71,25.84,"gilded frame")
                b.post(p+n*.43,16.453,16.617,.114,"shop filament",8)
                b.post(p+n*.43,25.48,25.72,.106,"shop filament",7)
                shop_spot(b,p+n*.71,25.66,p+n*.012,21.14,39.,
                          (1.,.594,.273),27.,.064)
                if k%2:
                    shop_spot(b,p+n*.691,16.538,p+n*.029,19.85,28.,
                              (1.,.613,.264),36.,.069)
            b.bar(a+n*.42,q+n*.42,16.07,16.42,1.23,"dark slab")
        else:
            display_case(b,a,q,16.32,26.21,(i-1)%6)
    for z,h,front in ((.021,.143,4.27),(5.83,6.21,4.04),
                      (15.79,16.12,1.07)):
        shelf(b,lower,z,h,-7.13,front,"soffit","slate")
    # Recess the gallery support behind the three double-height cases.
    shelf(b,lower[:6],11.86,12.18,-7.13,4.23,"soffit","slate")
    shelf(b,lower[5:9],11.86,12.18,-7.13,2.62,"soffit","slate")
    shelf(b,lower[8:],11.86,12.18,-7.13,4.23,"soffit","slate")
    for j,(a,q) in enumerate(zip(lower,lower[1:])):
        u=unit(q-a)
        n=-1j*u
        promenade_shop(b,a,q,j,.145,5.99,False,R)
        if j in (5,6,7):
            # Three lower cases extend a storey above their neighbours.
            # Their front is well out beyond the line of the six upper cases.
            b.bar(a+n*2.44,q+n*2.44,6.19,16.03,1.128,"retail louvre")
            display_case(b,a+n*3.613,q+n*3.613,6.48,15.72,(j-2)%6)
        else:
            promenade_shop(b,a,q,j,6.21,11.97,True,R)
            cafe_gallery(b,a,q,j,R)
        if j in (5,8):
            arcade_lantern(b,a+n*4.56,u)
        if j in (0,14):
            p=a if j==0 else q
            b.bar(p-n*7.14,p+n*.39,.14,27.31,1.026,"deep gold")
            b.bar(p-n*7.14,p+n*4.22,.14,12.17,.78,"deep gold")
        if j in (0,2,4,7,10,12):
            loc=(a+q)*.5
            shop_spot(b,loc+n*3.51,5.44,loc+n*4.9,.16,81.,
                      (1.,.643,.293),72.,.21)


def leaves(b,p,z,r,R):
    # Uneven crowns composed of offset cupped leaf clusters.
    low=circle(p,.68*r,7,R.random()*.32)
    waist=circle(p,r,7,R.random()*.63)
    top=circle(p+complex(R.uniform(-.21,.21),R.uniform(-.18,.18))*r,.44*r,7)
    for j,(a,q) in enumerate(cycle(low)):
        i=(j+1)%7
        h=z+r*R.uniform(.62,.93)
        key=R.choice(("street canopy","leaf shadow","uplighted","street canopy"))
        b.face(key,xyz(a,z),xyz(q,z),xyz(waist[i],z+.59*r),xyz(waist[j],z+.59*r))
        b.face("leaf",xyz(waist[j],z+.59*r),xyz(waist[i],z+.59*r),
               xyz(top[i],z+1.16*r),xyz(top[j],z+1.16*r))
        b.face(key,xyz(waist[j],h),xyz(top[i],z+1.12*r),xyz(waist[j]*1.0+(a-p)*.52,z+.62*r))
    b.lid(top,z+1.16*r,"leaf shadow")


def planter(b,p,u,z,L,R):
    b.solid(rectangle(p,u,L,.82),z,z+.66,"blackened","grass")
    b.bar(p-u*L*.5-.42j*u,p+u*L*.5-.42j*u,z+.09,z+.14,.033,"flax3")
    for j in range(5):
        leaves(b,p+(j-2)*u*(L*.18),z+.54,R.uniform(.36,.60),R)


def date_palm(b,c,h,R):
    """Ringed date palm, with separate pinnae on arched stems."""
    top=c
    b.post(c,.22,h-.13,.252,"date trunk",12,.154)
    for k in range(0,int((h-.7)/.24)):
        z=.51+k*.24
        radius=.254-.089*z/h
        b.post(c,z,z+.123,radius,"date trunk" if k%4 else "teak",9,radius*.893)
    b.post(top,h-.638,h+.348,.31,"date trunk",12,.246)
    phase=R.uniform(0.,TAU)
    for i in range(22):
        a=phase+2.39996*i
        d=complex(cos(a),sin(a))
        n=1j*d
        group=i%4
        L=R.uniform(2.32,3.51)*(1. if group!=3 else .634)
        rise=R.uniform(1.38,1.806)
        terminal=(-1.338,-.346,.113,1.483)[group]+R.uniform(-.303,.213)
        tilt=R.uniform(-.183,.276)
        def loc(t):
            return (top+L*t*d+n*tilt*t*t,
                    h+rise*3.7*t*(1-t)+terminal*t)
        shade=R.choice(("frond","frond","palm","pier reed"))
        steps=23
        for k in range(steps):
            t=k/steps
            v=(k+1)/steps
            p,z=loc(t)
            q,y=loc(v)
            width=.048*(1.-t)+.006
            b.face("pier reed",xyz(p-n*width,z-.025),xyz(q-n*width,y-.021),
                   xyz(q+n*width,y+.016),xyz(p+n*width,z+.026))
            if k<2:
                continue
            for sign in (-1.,1.):
                size=(.123+.516*sin(pi*t)**.56)*R.uniform(.764,1.043)
                push=d*(.136+size*.432)+n*sign*size
                tip=p+push
                mid=p+push*.63
                sag=size*R.uniform(.39,1.04)
                key=R.choice((shade,shade,"backlit frond","frond"))
                if group==0 and k%6==0:
                    key="leaf tip"
                b.face(key,xyz(p,z),xyz(q,y-.025),xyz(mid+.072*d,z-sag*.39),
                       xyz(mid-.051*d,z-sag*.26))
                b.face(key,xyz(mid-.051*d,z-sag*.26),xyz(mid+.072*d,z-sag*.39),
                       xyz(tip,z-sag))
    for i in range(8):
        p=circle_point(top,.248,phase+i*.7854)
        b.post(p,h-.42,h+.08,.097,"date trunk",6,.036,p+(p-top)*1.75)
    # Shielded fixture at the inner edge of the planter. It aims up into
    # the uneven canopy, leaving dark interstices down to the bark.
    az=unit(CAM-c)
    pos=c+az*.501
    b.post(pos,.39,.611,.123,"black steel",8,.139)
    b.post(pos,.61,.661,.091,"flax4",8)
    shop_spot(b,pos,.733,top+.78*az,h+.31,167.,(1.,.786,.47),39.,.11)
    shop_spot(b,top+az*.47,h-.48,c+az*.32,1.43,41.,(1.,.583,.285),26.,.16)


def planted_edge(b,p,u,length,z,R):
    """Limestone bench, recessed warm underlight and a dark planted slot."""
    n=-1j*u
    a=p-u*.5*length
    q=p+u*.5*length
    b.bar(a,q,z+.083,z+.371,.93,"old pier")
    b.bar(a,q,z+.371,z+.53,1.15,"beach stone")
    b.bar(a+n*.464,q+n*.464,z+.224,z+.29,.076,"flax3")
    b.bar(a-n*.317,q-n*.317,z+.529,z+.603,.479,"grass")
    for i in range(max(4,int(length/.33))):
        loc=lerp(a,q,R.uniform(.027,.973))-n*.329
        leaves(b,loc,z+.546,R.uniform(.212,.391),R)
    for t in (.11,.89):
        pos=lerp(a,q,t)+n*.46
        b.post(pos,z+.017,z+.38,.055,"bronze frame",6)


def district_quay(d):
    b=d.batch("Burj Khalifa Lake · stone retaining edges, damp base and courts")
    lake=d.poly(175110538)
    R=Random(9987518)
    # The mapped mall side follows the shore west to east with land on
    # the left of the traverse. Return the tread at the projecting corners.
    path=frontage(lake,150-112j,302-136j)
    for a,q in zip(path,path[1:]):
        u=unit(q-a)
        n=-1j*u
        if abs(a-q)<.76:
            continue
        count=max(1,round(abs(q-a)/2.86))
        for i in range(count):
            p=lerp(a,q,i/count)
            r=lerp(a,q,(i+1)/count)
            b.bar(p+n*.123,r+n*.123,WATER-.173,-.976,.155,"riverstone")
            stone_course(b,p,r,-.968,-.494,.18,"old pier",.16,2,.46*(i%2))
            stone_course(b,p,r,-.493,-.156,.197,"beach stone",.18,2,.4)
            b.bar(p+n*.208,r+n*.208,-.172,-.048,.145,"riverstone")
            b.bar(p+n*.192,p-n*.106,-.981,.058,.049,"bronze frame")
            if i%4==0 and p.real>244:
                mid=(p+r)*.5
                b.bar(mid-u*.139+n*.209,mid+u*.139+n*.209,-.622,-.535,.046,"lit recess")
    for i,(p,u) in enumerate(along(path,6.9,shift=.617)):
        n=-1j*u
        if p.real>244 and i%3!=2:
            planted_edge(b,p-n*3.684,u,R.uniform(2.9,4.712),.048,R)
        if 173.<p.real<241. and i%3==1:
            planted_edge(b,p-n*4.641,u,R.uniform(3.178,5.1),.054,R)
        # A small number of shrouded pavement lamps create pools along
        # the contact between the dark rail and the projecting coping.
        if i in (2,6,10,11,16,20,22,27,32,34,38):
            pos=p-n*1.797
            b.post(pos,.075,.823,.132,"black steel",8,.094)
            b.post(pos,.822,.964,.102,"pier ivory",8)
            b.post(pos,.963,1.013,.145,"washed brass",8)
            point_light(d,pos+n*.208,.881,52.5,.173,(1.,.781,.468))
        if i in (1,5,7,12,15,16,19,24,27,29,33,36):
            # Short shielded washes picked up on the coping and the darker
            # course just above the lake. Most of the perimeter stays unlit.
            cool=209.<p.real<258. or i==29
            pos=p+n*.287
            b.bar(pos-u*.488,pos+u*.488,-.203,-.124,.136,"riverstone")
            fitting(b,pos+n*.027,-.249,u,p+n*.188,-.782,
                    .403+.138*(i%3),.068,6.8+2.6*(i%4),
                    (.427,.839,1.) if cool else (1.,.699,.362),
                    "white lens" if cool else "opal lens","Low quay light",105.)
    b.finish()


def promenade(d):
    b=d.batch("Fountain Promenade · occupied terraces, wrapped palms and up-lit trees")
    lake=d.poly(175110538)
    A=frontage(lake,150-112j,302-136j)
    R=Random(2912)
    # On this portion of the perimeter the land is to the north.
    for i,(p,u) in enumerate(along(A,8.7,shift=.14)):
        n=unit(1j*u)
        p=p+n*R.uniform(6.7,10.8)
        if p.real>247.:
            h=R.uniform(7.8,10.3)
            date_palm(b,p,h,Random(220669+i))
            # Strings are discrete points set on a spiral, with occasional
            # bare sections and different colours for neighbouring trunks.
            a=R.random()*TAU
            # The strings wind close to the bark. Keep gaps and isolate
            # the beads, so the wrapped trunk does not read as a tube light.
            cable=Random(263831+i)
            count=cable.randint(128,153)
            for k in range(count):
                t=k/count
                angle=a+k*1.71
                x=p+(.282-.086*t)*complex(cos(angle),sin(angle))
                z=.86+t*(h-1.03)
                if cable.random()>.128:
                    b.post(x,z,z+.034,.015,"cool tiny" if i%3 else "tiny",5)
            b.post(p,.01,.24,.68,"stone",14)
            b.post(p,.25,.37,.72,"bronze",14)
            b.post(p,.37,.394,.67,"grass",14)
            if i%5!=1:
                # Turn selected planted pockets towards the lake. The trees
                # retain their original locations and fine warm or cool wrap.
                post=p-n*1.015
                b.post(post,.1,.448,.128,"riverstone",9)
                b.post(post,.446,.516,.143,"quay brass",9)
                fitting(b,post,.56,u,p+u*.54,h-.748,.172,.117,
                        94.+34.*(i%4),(1.,.792,.453),"opal lens","Palm uplight",57.)
        elif p.real<191 or i%2==0:
            h=R.uniform(2.0,3.4)
            b.post(p,.02,.53,1.45,"stone",24)
            b.post(p,.075,.18,1.48,"flax4",24)
            b.post(p,.53,.62,1.54,"coping",24)
            b.post(p,.62,.68,1.24,"grass",24)
            b.post(p,.56,h,.13,"stem",7,.085)
            b.post(p+n*.39,.68,.73,.174,"flax5",6)
            for j in range(10):
                a=R.random()*TAU
                v=complex(cos(a),sin(a))*R.uniform(.23,1.48)
                z=h+R.uniform(.23,1.29)
                b.post(p,h-.84,z,.063,"stem",6,.035,p+v)
                leaves(b,p+v,z-.53,R.uniform(.65,1.18),R)
        if i%2==0:
            planter(b,p+u*2.54,u,.064,2.22,R)
        if abs(p-CAM)>38 and (i%3==1 or p.real<195):
            point_light(d,p-n*.54,.81,87.,.28,(1.,.704,.31))
    for i,(p,u) in enumerate(along(A,2.48,shift=.13)):
        n=u*1j
        for j in range(1,11):
            x=p+n*.29+u*(j-.5)*.233
            b.post(x,.11,1.08,.016,"blackened",4)
        if i%6==1:
            p=p+n*2.64
            b.post(p,.02,.41,.22,"blackened",8,.18)
            b.post(p,.41,4.1,.083,"blackened",8,.061)
            b.post(p,4.08,4.34,.12,"bronze",8,.18)
            b.post(p,4.34,4.98,.091,"flax5",8)
            b.post(p,4.98,5.1,.125,"bronze",8)
            hue=(.521,.795,1.) if 204<p.real<249. else (1.,.733,.401)
            loc=p-n*.274
            b.bar(p,loc,4.878,4.96,.119,"washed brass")
            fitting(b,loc,4.801,u,p-n*1.372,.131,.232,.168,
                    151.+35.*(i%5),hue,
                    "white lens" if hue[0]<.9 else "opal lens","Promenade pole",112.)
    # Bench tops, access rails and low planting on the Grand Terrace.
    for k in (496577154,496577153,532836487,1266713869,532836508,1266478424,532836486):
        for j,(p,u) in enumerate(along(d.poly(k),5.68,True)):
            leaves(b,p+.69j*u,.13,R.uniform(.56,1.23),R)
            if j%4==1:
                b.bar(p-u,p+u,.13,.42,.47,"slate")
                b.bar(p-u,p+u,.42,.53,.57,"wood")
                b.bar(p-u-.28j*u,p+u-.28j*u,.19,.27,.032,"honey4")
    # The inland side of the Grand Terrace is planted in separate beds.
    # Do not add a screen across the entrance on the central axis.
    for k in (496577154,496577153,1266478424,532836486,532836508):
        P=d.poly(k)
        for j,(p,u) in enumerate(along(P,12.1,True,.27)):
            p+=2.12j*u
            h=R.uniform(2.1,3.5)
            b.post(p,.14,h,.133,"stem",7,.086)
            for i in range(7):
                v=circle_point(0j,R.uniform(.32,1.52),2.3999*i+j)
                z=h+R.uniform(-.32,.94)
                b.post(p,h-1.1,z,.060,"stem",5,.018,p+v)
                leaves(b,p+v,z-.22,R.uniform(.73,1.53),R)
            if j%3==1:
                b.post(p+.43j*u,.17,.30,.081,"rail pin",7)
    b.finish()


def station(P,c,axis,f,off):
    """Intersect a cross section with the front returned by the actual plan."""
    n=-1j*axis
    ds=[dot(p-c,axis) for p in P]
    x=lerp(min(ds),max(ds),f)
    out=[]
    for a,q in cycle(P):
        x0=dot(a-c,axis)
        x1=dot(q-c,axis)
        if min(x0,x1)<=x<=max(x0,x1) and abs(x1-x0)>.0001:
            out.append(dot(lerp(a,q,(x-x0)/(x1-x0))-c,n))
    return c+x*axis+(max(out or [0.])+off)*n


def crown_member(b,p,q,z,h,n,width,depth,key):
    """Bent metal channel with an inset diffuser on the exterior face."""
    # True width in the plane of the member even on the steepest diagonals.
    span=abs(q-p)
    length=sqrt(span*span+(h-z)**2)
    dx=unit(q-p)*((z-h)/length)
    dz=span/length
    def edge(p,z,t,s):
        return xyz(p+dx*t+n*s,z+dz*t)
    def strip(t1,s1,t2,s2,mat):
        b.face(mat,edge(p,z,t1,s1),edge(q,h,t1,s1),
               edge(q,h,t2,s2),edge(p,z,t2,s2))
    w=width*.5
    strip(-w,0,w,0,key)
    strip(w,0,w,-depth,"brass")
    strip(-w,-depth,-w,0,"bronze")
    strip(w,-depth,-w,-depth,"brushed chrome")


def crossed_bay(b,a,q,n,left,right,rise,width,key):
    # The bowed diagonals rise from opposite ends and pass at two depths.
    # No horizontal circuit runs through the open spaces above the crossing.
    for up in (True,False):
        def knot(i):
            t=i/6.
            u=t if up else 1.-t
            arch=4*t*(1.-t)
            z=lerp(left,right,t)+rise*(u+.141*arch)
            p=lerp(a,q,t)+n*((.19 if up else -.11)+.29*arch)
            return p,z
        for j in range(6):
            p,z=knot(j)
            r,h=knot(j+1)
            crown_member(b,p,r,z,h,n,width,.247,key)


def boulevard_fins(b,low,mid,top):
    # The shallow shoulder chevrons, five crossed bays above the upper
    # guestrooms and three tall, stepped bays share the same blade positions.
    # Both faces have physical returns. Only the outer channel emits.
    c=centre(top)
    for axis in (unit(1-.294j),unit(-1+.294j)):
        n=-1j*axis
        inner=[station(mid,c,axis,f,1.86)
               for f in (.035,.212,.405,.595,.788,.965)]
        outer=[station(low,c,axis,f,1.91) for f in (.033,.136,.864,.967)]
        pts=outer[:2]+inner+outer[2:]
        caps=(223.7,225.4,296.2,316.4,335.,335.,316.4,296.2,225.4,223.7)
        for i,(p,h) in enumerate(zip(pts,caps)):
            # Each pleated wall extends from the metal edge into the enclosed
            # room stack. Above 275 m the return projects in front of the
            # progressively narrower mechanical core, leaving visible slots.
            rear=p-n*3.38
            wall=[p-axis*.197,p+axis*.197,rear+axis*.4,rear-axis*.4]
            b.solid(wall,20.,min(275.,h),"brushed chrome","nickel")
            if h>275:
                r=c+axis*dot(p-c,axis)*.69
                tail=lerp(p,r,.62)
                base=[p-axis*.198,p+axis*.198,tail+axis*.45,tail-axis*.45]
                upper=[base[0],base[1],tail+axis*.337,tail-axis*.337]
                b.join(base,275.,upper,h,"grille")
                b.lid(upper,h,"nickel")
                b.bar(p,tail,h-.18,h+.012,.38,"brushed chrome")
                b.bar(p-n*.37,tail,275.,275.48,.63,"brushed chrome")
            seam=.068 if i in (0,1,8,9) else .079
            b.line(p+n*.027-axis*seam,p+n*.027+axis*seam,20.12,h-.20,
                   "fin tip" if 1<=i<=8 else "hotel seam")
        for i,(a,q) in enumerate(zip(pts,pts[1:])):
            crossed_bay(b,a+n*.22,q+n*.22,n,217.08,217.08,3.02,.162,"hotel seam")
        for a,q in zip(inner,inner[1:]):
            crossed_bay(b,a+n*.24,q+n*.24,n,275.54,275.54,10.27,.226,"rib inset")
        # The two outer pairs start lower than the centre pair. Their ribs
        # terminate against the long edges of the individual blade walls.
        base=(295.0,306.9,306.9,295.0)
        for i,(a,q) in enumerate(zip(inner[1:4],inner[2:5])):
            crossed_bay(b,a+n*.27,q+n*.27,n,base[i],base[i+1],17.72,.236,"crown brass")
