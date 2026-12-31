"""99c foreground, fourth boat study. Local k is a picture number at 24 Hz.

No camera, sound, event handlers, water or renderer. Both cameras observe
the same physical track. Ship axes are X bow, Y port, Z up. Units are metres.

Stage with vessels.py. In the trial driver import near102 as near, then set
_E, _F, _R, _AZ from the start station as in wait01. Call build once in a
fresh scene, register *roots() and call pose(k) for absolute subframes too.
Use phones=False with both hulls and the same lights for the clean control.
Sources and model assumptions in Near99.md apply. This is a lighting and
placement study, with no new claims about the real charter or its passengers.
"""
import os
import sys
from pathlib import Path


def _voyager():
    uid = os.environ.get("NY27_CLOUD_GPU","")
    if (sys.platform!="linux" or os.environ.get("NY27_PROVIDER")!="Voyager"
            or not uid.startswith("GPU-") or not Path("/dev/nvidiactl").exists()
            or not Path(os.environ.get("NY27_REQUEST_FILE","")).is_file()):
        raise RuntimeError("Verified Voyager GPU required. Pause and notify owner.")
    import subprocess
    if subprocess.check_output(["nvidia-smi","--query-gpu=uuid","--format=csv,noheader"],
                               text=True).splitlines()!=[uid]:
        raise RuntimeError("Voyager GPU identity changed. Pause and notify owner.")
    return uid


_GPU = _voyager()
import bpy
from math import sin,cos,atan2,radians,pi,hypot,isfinite
from mathutils import Vector as V
from . import vessels as hull

_E = V((2040.,536.,5.5))
_C = V((9.,-37.35,27.45))
_Z = V((0.,0.,1.))
_F = V((_C.x-_E.x,_C.y-_E.y,0.)).normalized()
_R = _F.cross(_Z)
_AZ = atan2(_F.y,_F.x)
_FLOOR = 2.959
_CAP = _FLOOR+1.36
_TRACK_R = 3.11
_MASK = (-.661,-.562,-5.186,.874)
_DIMS = {"a":(.0776,.1630,.00825), "b":(.0776,.1628,.00820)}
_GLOBAL = {}
_O = {}
_P = {}
_MAT = {}
_DYNAMIC = []
_HULLS = {}
_COL = None
_K = None


def _e(x,a,b):
    q = min(1.,max(0.,(x-a)/(b-a)))
    return q*q*q*(10.+q*(-15.+6.*q))


def _mark(name,obj,p):
    _P[name] = (obj,V(p))


def _material(name,c,r,*,metal=0.,coat=0.,power=0.,colour=None,weave=False,
              direct=False):
    mat = bpy.data.materials.new("Near 102 | "+name)
    mat.use_nodes = True
    g = mat.node_tree
    p = g.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*c,1.)
    p.inputs["Roughness"].default_value = r
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = .168
    if power:
        p.inputs["Emission Color"].default_value = (*(colour or c),1.)
        p.inputs["Emission Strength"].default_value = power
        if name in ("white","port","starboard"):
            # Sector fresnels glow only on the outside face.
            geom=g.nodes.new("ShaderNodeNewGeometry")
            factor=g.nodes.new("ShaderNodeMath")
            factor.operation='MULTIPLY_ADD'
            g.links.new(geom.outputs['Backfacing'],factor.inputs[0])
            factor.inputs[1].default_value=-power
            factor.inputs[2].default_value=power
            g.links.new(factor.outputs[0],p.inputs["Emission Strength"])
        if hasattr(mat,"cycles") and not direct:
            mat.cycles.emission_sampling = "NONE"
    if weave:
        n = g.nodes.new
        link = g.links.new
        tc = n("ShaderNodeTexCoord")
        previous = None
        # A coarser tension pattern under the fine weave. Coordinates stay
        # with the boat, including fractional shutter positions.
        for scale,depth,weight in ((12.3,.0042,.266),(196.,.00086,.193)):
            f,b = n("ShaderNodeTexNoise"),n("ShaderNodeBump")
            f.inputs["Scale"].default_value = scale
            f.inputs["Detail"].default_value = 2.15
            b.inputs["Strength"].default_value = weight
            b.inputs["Distance"].default_value = depth
            link(tc.outputs["Object"],f.inputs["Vector"])
            link(f.outputs["Fac"],b.inputs["Height"])
            if previous is not None:
                link(previous,b.inputs["Normal"])
            else:
                ramp = n("ShaderNodeValToRGB")
                for el,w in zip(ramp.color_ramp.elements,(.56,1.39)):
                    el.color = (*(v*w for v in c),1.)
                link(f.outputs["Fac"],ramp.inputs[0])
                link(ramp.outputs[0],p.inputs["Base Color"])
            previous = b.outputs["Normal"]
        link(previous,p.inputs["Normal"])
    _MAT[name] = mat
    return mat


def _materials():
    _material("pearl",(.667,.689,.633),.29,coat=.386)
    _material("blue",(.084,.113,.146),.213,metal=.16,coat=.41)
    _material("wet",(.013,.025,.029),.176,coat=.353)
    _material("glass",(.017,.031,.043),.167,metal=.316,coat=.402)
    _material("aluminium",(.444,.481,.489),.241,metal=.783)
    _material("chrome",(.599,.621,.647),.163,metal=.926)
    _material("darkmetal",(.043,.057,.062),.337,metal=.56)
    _material("vinyl",(.021,.025,.033),.523)
    _material("marine",(.044,.056,.082),.713,weave=True)
    _material("hemming",(.249,.269,.274),.594,weave=True)
    _material("charcoal",(.026,.035,.043),.648,weave=True)
    _material("weathercloth",(.151,.181,.207),.743,weave=True)
    _material("gunwale",(.356,.371,.36),.343,coat=.263)
    _material("slate",(.099,.143,.177),.407,coat=.139)
    _material("bound",(.201,.187,.155),.457,weave=True)
    _material("brass",(.417,.242,.092),.362,metal=.694)
    _material("teak",(.271,.122,.049),.414,coat=.237)
    _material("cedar",(.154,.068,.029),.367,coat=.296)
    _material("oyster",(.421,.388,.302),.588,weave=True)
    _material("rope",(.163,.154,.114),.751)
    g = _GLOBAL["light_scale"]
    for name,c,strength in (
            ("warm",(1.,.417,.127),6.15),("gold",(1.,.583,.224),5.52),
            ("amber",(1.,.334,.111),4.32),("milk",(1.,.738,.417),5.84),
            ("white",(.89,.95,1.),13.7),("port",(.89,.035,.014),3.84),
            ("starboard",(.024,.658,.221),3.23),("shade",(.89,.483,.236),.184)):
        _material(name,tuple(a*.638 for a in c),.217,coat=.224,power=strength*g,
                  colour=c,direct=name in ("warm","gold","amber","milk"))
    _material("caseA",(.081,.087,.099),.193,metal=.58,coat=.414)
    _material("caseB",(.172,.159,.13),.241,metal=.696,coat=.326)
    _material("sensor",(.006,.011,.023),.106,metal=.33,coat=.615)
    # A dim, nonverbal preview. The optical filter receives light from
    # actual glass and an emitting active area. No plate, icons or animation.
    if _GLOBAL["phones"]:
        for label,tone,powr in (("a",(.516,.746,.969),.754),("b",(.897,.816,.675),.605)):
            m = _material("screen_"+label,(.041,.064,.077),.141,coat=.523,
                          power=powr*_GLOBAL["screen_gain"],colour=tone,direct=True)
            g = m.node_tree
            n,link = g.nodes.new,g.links.new
            tc,sep,ramp = n("ShaderNodeTexCoord"),n("ShaderNodeSeparateXYZ"),n("ShaderNodeValToRGB")
            link(tc.outputs["Object"],sep.inputs[0])
            rng = n("ShaderNodeMapRange")
            rng.inputs["From Min"].default_value = -.079
            rng.inputs["From Max"].default_value = .079
            link(sep.outputs["Z"],rng.inputs["Value"])
            link(rng.outputs[0],ramp.inputs["Fac"])
            cr = ramp.color_ramp
            # Keep the lower exposed glass luminous right down to the
            # occluding edge. Avoid an isolated hot band at the centre.
            line = .628 if label=="a" else .593
            for i,(k,w) in enumerate(((0.,.245),(.28,.39),(.46,.523),(line,.793),
                                       (line+.089,.549),(.89,.247),(1.,.133))):
                a = cr.elements[i] if i<2 else cr.elements.new(k)
                a.position = k
                a.color = (*(v*w for v in tone),1.)
            cr.interpolation = "EASE"
            link(ramp.outputs[0],g.nodes.get("Principled BSDF").inputs["Emission Color"])


def _attach(name,m,*,parent=None,moving=False):
    data = bpy.data.meshes.new("Near 102 | "+name)
    data.from_pydata(m.v,[],m.faces)
    for key in m.slots:
        data.materials.append(_MAT[key])
    data.polygons.foreach_set("material_index",m.mi)
    data.polygons.foreach_set("use_smooth",m.smooth)
    data.update()
    o = bpy.data.objects.new(data.name,data)
    _COL.objects.link(o)
    o.rotation_mode = "XYZ"
    if parent:
        o.parent = _O[parent]
    _O[name] = o
    if moving:
        _DYNAMIC.append(o)
    return o


def _practical(parent,name,p,q,watts,c,width,height):
    d = bpy.data.lights.new("Near 102 | "+name,"AREA")
    d.color = c
    d.energy = watts*_GLOBAL["light_scale"]
    d.shape = "RECTANGLE"
    d.size = width
    d.size_y = height
    d.spread = radians(128.)
    o = bpy.data.objects.new(d.name,d)
    _COL.objects.link(o)
    o.parent = _O[parent]
    o.location = p
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = (V(q)-V(p)).to_track_quat("-Z","Y")
    _mark("lamp."+name,parent,p)


def _shell(m,x0,x1,cy,b,depth,sheer,skin):
    # Keel, immersed chine, painted boot top and flared stem. Station rows
    # wrap anticlockwise around the positive local X axis.
    rows = []
    for i in range(33):
        t = i/32.
        x = x0+(x1-x0)*t
        w = b*(.949+.051*_e(t,0.,.28))*(1.-.979*max(0.,(t-.544)/.456)**2.36)
        rise = _e(t,.5,1.)*.264
        rake = (x1-x0)*.048*t**4
        z = sheer+rise
        draft = depth*(.773+.207*sin(t*pi))*(1.-.534*t**5)
        half = [(.47*w,-draft*.723,.921),(.837*w,-draft*.306,.8),
                (.919*w,.032,.652),(.943*w,.149,.531),(.969*w,.217,.469),
                (1.001*w,.694*z,.217),(w,z-.09,0.),(.992*w,z-.039,0.),
                (.967*w,z,0.)]
        rows.append([(x-rake,cy,-draft)]+[(x-d*rake,cy+y,q) for y,q,d in half]
                    +[(x-d*rake,cy-y,q) for y,q,d in reversed(half)])
    side = ["wet","wet","wet","blue","pearl",skin,skin,"aluminium","pearl"]
    m.loft(rows,skin,smooth=True,stripes=side+["pearl"]+list(reversed(side)))


def _outline(name,points,z):
    _HULLS[name] = [(x,y,z) for x,y in points]
    for i,p in enumerate(_HULLS[name]):
        _mark(name+".hull.%02d"%i,name,p)


def _left():
    # The stern of an anchored launch just crosses the sightline. A sealed
    # aft weather curtain remains behind the catenary, never a lit empty room.
    m = hull._Mesh()
    _shell(m,-.228,14.164,0.,2.526,1.223,1.437,"blue")
    hull._lid(m,-.782,.187,2.093,2.21,.419,.146,"teak")
    hull._lid(m,-.09,10.314,2.402,1.914,1.37,.154,"pearl")
    hull._lid(m,.011,9.821,2.419,1.887,2.388,.228,"pearl")
    m.loft([hull._plan(.158,9.824,2.373,1.798,1.497,.191),
            hull._plan(.152,9.218,2.32,1.831,2.463,.181)],"blue")
    m.loft([hull._plan(4.241,9.508,2.218,1.844,2.517,.362),
            hull._plan(4.417,8.943,2.064,1.769,4.751,.285)],"pearl")
    m.loft([hull._plan(4.223,9.306,2.223,1.879,3.562,.173),
            hull._plan(4.365,9.049,2.134,1.844,4.623,.211)],"glass")
    for sign in (-1,1):
        for j in range(5):
            x = .087+j*1.116
            m.rod((x,sign*2.216,2.594),(x+.026,sign*2.336,4.814),
                  .031,"chrome",n=9)
        m.rod((.084,sign*2.249,3.701),(4.575,sign*2.249,3.701),.027,"aluminium")
        m.rail([(8.651,sign*1.953,1.461),(9.524,sign*1.921,2.093),
                (11.252,sign*1.559,2.206),(13.643,sign*.291,2.331)],.021,"chrome")
    # An aluminium bow fitting and the visible reach of the loaded rode.
    m.box((14.014,0.,1.705),(.523,.236,.103),"pearl",.057)
    m.rail([(14.241,0.,1.742),(14.463,0.,1.134),(14.696,0.,.363),
            (15.073,0.,-.934),(15.365,0.,-2.451)],.014,"darkmetal")
    m.rod((6.91,0.,4.716),(6.827,0.,6.236),.053,"chrome",end=.027)
    m.turn(6.825,0.,[(6.222,.056),(6.335,.056),(6.349,.031)],"white")
    m.turn(7.301,0.,[(4.819,.156),(5.142,.338),(5.344,.339),(5.381,.283)],"pearl")
    hull._lid(m,4.103,9.246,2.319,1.982,4.71,.193,"pearl")
    _attach("left",m,moving=True)
    _outline("left",[(-.782,-2.093),(6.34,-2.538),(10.581,-2.029),
                     (14.353,-.182),(14.353,.182),(10.581,2.029),
                     (6.34,2.538),(-.782,2.093)],0.)
    m = hull._Mesh()
    def curtain(u,z):
        p = (z-2.569)/2.201
        fullness = (.32+.68*sin(pi*p)**.55)*(.69+.31*sin(pi*u/1.116)**2)
        y = (2.19+.143*p + fullness*(.039*sin(u*13.37+1.81*p)
             +.019*sin(u*25.73-1.063*p)+.007*sin(u*58.33+2.51*p)))
        return V((.106+u,y,z))
    # The very top of the cloth is fastened under a batten. Folds fill
    # out lower down and gather across each of the four zipped panels.
    spans = (2.569,3.11,3.61,3.986,4.159,4.284,4.388,4.479,4.571,4.675,4.766)
    for j in range(192):
        a,b = j*.02325,(j+1)*.02325
        for z0,z1 in zip(spans,spans[1:]):
            m.panel([curtain(a,z1),curtain(b,z1),curtain(b,z0),curtain(a,z0)],
                    "weathercloth" if j%48 else "hemming")
    m.box((.154,-.017,3.689),(.052,4.536,2.197),"marine",.019)
    for j in range(5):
        x = .139+j*1.116
        m.rod((x,2.317,3.882),(x,2.381,4.798),.024,"aluminium",n=12)
        m.rail([curtain(j*1.116,h)+V((.007,.007,0.)) for h in spans],.007,"bound",7)
        for z in (4.205,4.588,4.639):
            y = 2.317+.064*(z-3.882)/.916
            m.turn(x,y,[(z-.016,.024),(z-.01,.029),(z+.01,.029),(z+.016,.024)],
                   "brass" if z==4.639 else "darkmetal",12)
        m.rod((x,2.368,4.644),(x+.107,2.384,4.769),.012,"chrome",n=9)
    # Curved canopy with a stitched perimeter, separate return and edge welt.
    def roof(x,y):
        z = (4.837+.119*(1.-(y/2.425)**2)-.033*abs(sin(x*pi/1.161))
             -.034*(1.-_e(x,.026,.396)))
        return V((x,y,z))
    for i in range(28):
        a,b = .026+i*.16,.026+(i+1)*.16
        for j in range(12):
            c,d = (j-6)*2.425/6.,(j-5)*2.425/6.
            m.panel([roof(a,c),roof(b,c),roof(b,d),roof(a,d)],"marine")
        for sign in (-1,1):
            p,q = roof(a,2.425*sign),roof(b,2.425*sign)
            row = (p,q,q-.113*_Z,p-.113*_Z)
            m.panel(row if sign>0 else row[::-1],"hemming")
            m.rod(p-.114*_Z,q-.114*_Z,.009,"aluminium",n=9)
            m.rod(p-.092*_Z,q-.092*_Z,.006,"bound",n=7)
    for j in range(12):
        p,q = roof(.026,(j-6)*2.425/6.),roof(.026,(j-5)*2.425/6.)
        m.panel([p,q,q-.113*_Z,p-.113*_Z],"marine")
    m.rail([roof(.026,(j-6)*2.425/6.)-.113*_Z for j in range(13)],.012,"chrome")
    # A task light under the bimini sits BEHIND its returned lip. The
    # four battens carry compact opal fittings. A high viewer gets a soft
    # falloff on the curtain and scattered reflections from the tube clamps.
    for j in range(4):
        x = .663+j*1.116
        z = roof(x,2.425).z-.116
        m.box((x,2.389,z+.041),(.703,.066,.089),"aluminium",.017,.009)
        m.box((x,2.389,z-.005),(.576,.037,.013),"shade",.005,.003)
        m.box((x,2.424,z+.007),(.713,.014,.085),"hemming",.005,.003)
        m.rod((x-.36,2.428,z-.036),(x+.36,2.428,z-.036),.007,"bound",n=7)
        _practical("left","Awning %d"%j,(x,2.393,z-.017),(x,2.307,z-.288),
                   (.073,.089,.079,.081)[j],(1.,.574,.312),.553,.021)
    _attach("canopy",m,parent="left")
    for name,p in (("aft.port",roof(.026,2.425)),("aft.crown",roof(.026,0.)),
                   ("aft.starboard",roof(.026,-2.425)),("fore.port",roof(4.506,2.425))):
        _mark("left.canopy."+name,"left",p)
    m = hull._Mesh()
    def wire(t):
        return V((.102+4.115*t,2.456+.018*sin(2.9*t),
                  4.684-.237*4*t*(1.-t)+.045*t))
    for t in (0.,1.):
        q = wire(t)
        m.rod((q.x,2.357,4.818),q,.015,"aluminium")
    m.rail([wire(i/32.) for i in range(33)],.008,"rope",8)
    m.rail([wire(i/32.)-.009*_Z for i in range(33)],.005,"vinyl",6)
    for i,t in enumerate((.004,.106,.208,.311,.414,.519,.618,.728,.828,.927,.999)):
        q = wire(t)
        a = q-V((.002,.001,.061+(.004 if i%3 else -.003)))
        m.rod(q,a,.012,"vinyl",end=.018,n=10)
        m.rod(q-.008*_Z,q+.009*_Z,.016,"brass",n=10)
        m.turn(a.x,a.y,[(a.z-.013,.017),(a.z-.009,.02),(a.z+.009,.021),
                         (a.z+.021,.017)],"brass",12)
        centre = a-.036*_Z
        x,y,z = centre
        # Frosted 50 mm globe. Cycles samples this actual surface to light
        # the upward-facing fittings as well as the closest cloth folds.
        m.turn(x,y,[(z-.029,.005),(z-.026,.013),(z-.019,.021),
                    (z-.008,.025),(z+.004,.024),(z+.015,.018),(z+.027,.012)],
               ("gold","warm","amber","warm","gold","milk")[i%6],16)
        _mark("left.bulb.%02d"%i,"left",centre)
        _mark("left.socket.%02d"%i,"left",q)
        _mark("left.bulb.%02d.edge"%i,"left",centre+V((-.025,0.,0.)))
    _attach("bulbs",m,parent="left")


def _arc(m,centre,angle,spread,mat,r=.052):
    # Horizontal sector lens in an opaque housing. The body axes face ahead.
    x,y,z = centre
    a = radians(angle-.5*spread)
    d = radians(spread)/16.
    m.turn(x,y,[(z-.081,r*1.126),(z-.046,r),(z+.046,r),(z+.081,r*1.122)],
           "darkmetal",20)
    def point(t,h):
        return (x+(r+.001)*cos(t),y+(r+.001)*sin(t),z+h)
    for i in range(16):
        u,v = a+i*d,a+(i+1)*d
        m.panel([point(u,-.045),point(v,-.045),point(v,.045),point(u,.045)],mat)


def _crown(y):
    # Flat over both seated positions, easing down towards the side return
    # and the lower boarding rail. The highest point is always _CAP.
    return _CAP-.146*_e(y,.508,.952)-.164*_e(-y,.688,1.438)


def _aft_screen():
    """Continuous solid aft panel with rounded rails and shielded courtesy lamps."""
    m = hull._Mesh()
    a,b,l,r = _MASK
    stations = [l,-1.438]
    stations += [-1.438+.750*i/24. for i in range(1,25)]
    stations += [.508+.366*i/20. for i in range(21)]
    def band(profile,mat):
        # Clockwise section in XZ gives an outward surface running in +Y.
        m.loft([[(x,y,_crown(y)-h) for x,h in profile] for y in stations],mat)

    # Leave a continuous opaque web under the crown, including inside the
    # two coves. None of the apertures is a hole into the occupied deck.
    m.loft([[(a,y,_FLOOR),(a,y,_crown(y)),(b,y,_crown(y)),(b,y,_FLOOR)]
            for y in stations],"slate")
    band(((a-.046,.037),(a-.046,.012),(a-.036,.002),
          (b+.004,.002),(b+.009,.008),(b+.009,.037)),"vinyl")
    band(((a-.013,.084),(a-.038,.067),(a-.044,.048),(a-.041,.033),
          (a-.034,.027),(b+.016,.027),(b+.016,.074)),"teak")
    band(((a-.026,.093),(a-.026,.077),(a-.014,.073),
          (a+.007,.073),(a+.007,.093)),"gunwale")
    # A rolled fender just outside the teak projects far enough to take
    # the upward grazing light all the way to the edge under the glass.
    for x,depth,radius,mat in ((a-.049,.021,.019,"gunwale"),(a-.066,.029,.005,"aluminium"),
                               (a-.041,.061,.009,"brass"),
                               (a-.015,.099,.006,"darkmetal"),(a-.009,.31,.008,"bound")):
        m.rail([(x,y,_crown(y)-depth) for y in stations],radius,mat,12)
    # Soft-sided pads on the hard return. Edge welts, fasteners, and
    # shallow compression at the centre of each pad catch the grazing light.
    joins = (l,-4.411,-3.619,-2.782,-1.941,-1.086,-.331,.534,r)
    for j,(start,end) in enumerate(zip(joins,joins[1:])):
        def pad(t,v):
            y = start+(end-start)*t
            c = _crown(y)
            swell = (.0126+.0018*sin(6.1*t+j))*sin(pi*t)*sin(pi*v)
            wrinkle = .0019*sin(19.8*t+j+v*1.63)*sin(pi*v)
            return (a-.004-swell-wrinkle,y,c-.099-v*(c-_FLOOR-.149))
        for i in range(16):
            u,v = i/16.,(i+1)/16.
            for h0,h1 in ((0.,.073),(.073,.183),(.183,.347),(.347,.575),(.575,.837),(.837,1.)):
                m.panel([pad(u,h0),pad(v,h0),pad(v,h1),pad(u,h1)],
                        "weathercloth" if h0<.347 else "marine")
    for y in joins:
        z = _crown(y)
        m.rod((a-.012,y,_FLOOR+.055),(a-.012,y,z-.082),.012,"bound",n=9)
        for h in (.143,.287,.71):
            m.rod((a-.029,y,z-h),(a-.013,y,z-h),.009,"chrome",n=9)
    for y in (.795,-1.139,-3.582,-5.118):
        z = _crown(y)
        m.rod((a-.029,y,_FLOOR+.034),(a-.029,y,z-.077),.029,"aluminium",n=14)
        for h in (.114,.562):
            m.turn(a-.029,y,[(z-h-.027,.032),(z-h-.020,.039),
                               (z-h+.02,.039),(z-h+.027,.032)],"darkmetal",12)
    # The upper wash comes from recessed lights in the outside locker
    # coaming. A projecting flange shields the lens from the higher boat.
    # No pin sources follow the handsets or animate with the count.
    for j,(y,w,depth,watts,colour) in enumerate((
            (.019,.523,.394,.179,(1.,.55,.279)),
            (-.757,.288,.455,.102,(.672,.829,1.)),
            (-2.405,.422,.397,.126,(1.,.55,.279)),
            (-4.196,.454,.397,.149,(1.,.55,.279)))):
        z = _crown(y)-depth
        m.box((a-.081,y,z-.036),(.163,w+.099,.053),"slate",.018,.009)
        for sign in (-1.,1.):
            m.box((a-.091,y+sign*(w+.071)*.5,z-.013),(.142,.024,.086),
                  "slate",.008,.003)
        m.box((a-.156,y,z-.013),(.025,w+.096,.094),"teak",.009,.006)
        m.box((a-.154,y,z+.035),(.024,w+.096,.011),"aluminium",.008,.003)
        m.box((a-.104,y,z-.006),(.036,w+.012,.013),"shade",.006,.002)
        _practical("right","Recess %d"%j,(a-.105,y,z+.008),(a-.025,y,z+.236),
                   watts*2.45,colour,w,.018)
        _mark("mask.recess.%d.lip"%j,"right",(a-.154,y,z+.041))
    # A separate low output downlight under the short port return reveals
    # the round upright, stitching and the corner where the two decks meet.
    y = .639
    z = _crown(y)-.145
    m.box((a-.078,y,z+.025),(.157,.152,.05),"gunwale",.021,.009)
    m.box((a-.146,y,z+.004),(.024,.151,.063),"slate",.009,.006)
    m.box((a-.098,y,z-.002),(.034,.11,.009),"shade",.005,.003)
    _practical("right","Port return",(a-.098,y,z-.011),(a-.026,y,z-.22),
               .21,(1.,.468,.204),.103,.019)
    # Aft safety line along the flybridge. The return and cleat reflect
    # the launch's own afterdeck lights, far below the handsets.
    for j,y in enumerate((.783,-.795,-1.861,-2.99,-4.085,-5.02)):
        z=_crown(y)-.433
        m.rod((a-.021,y,z-.19),(a-.194,y,z+.11),.019,"chrome",n=10)
        m.rod((a-.228,y,z+.123),(a-.152,y,z+.123),.029,"darkmetal",n=10)
        for dy in (-.019,.019):
            m.rod((a-.209,y+dy,z+.127),(a-.169,y+dy,z+.127),.033,"rope",n=10)
    m.rail([(a-.196,y,_crown(y)-.303) for y in stations],.021,"gunwale",14)
    m.rail([(a-.218,y,_crown(y)-.310) for y in stations],.006,"chrome",9)
    m.rail([(a-.044,y,_crown(y)-.079) for y in stations],.011,"cedar",12)
    # Soft spill returned by the separate aft deck, one warm pool and a
    # cooler indirect strip under a projecting tread.
    _practical("right","Transom spill",(-1.86,.609,3.021),(-.66,.031,4.17),
               2.14,(1.,.602,.302),1.16,.346)
    _practical("right","Gangway spill",(-1.61,-1.88,3.397),(-.66,-1.461,3.801),
               1.42,(.50,.66,1.),1.66,.219)
    _attach("mask",m,parent="right")
    for tag,y in (("port",r),("port_quarter",.63),("middle",0.),
                  ("starboard_quarter",-.689),("starboard",l)):
        _mark("mask."+tag+".top","right",(a,y,_crown(y)))
        _mark("mask."+tag+".foot","right",(a,y,_FLOOR))


def _right():
    # Open upper deck of a 16 m power cat. The local origin is at water
    # level beneath the pair. Nothing in this craft follows camera motion.
    m = hull._Mesh()
    cy = -2.16
    for sign in (-1,1):
        y = cy+sign*2.334
        _shell(m,-1.99,13.906,y,.819,1.198,1.28,"pearl")
        m.box((-1.679,y,.667),(.732,1.438,.413),"teak",.077)
        m.rail([(-1.843,y+.522,1.174),(-1.841,y+.522,1.643),
                (-1.811,y+.491,1.742),(-1.812,y-.564,1.742),
                (-1.822,y-.587,1.279)],.025,"chrome")
    # The lower bridgedeck and cabin move together. Hull draft and the
    # 1.36 m screen above the flying deck stay the same as the first study.
    m.loft([hull._plan(-1.826,11.426,2.994,2.535,.611,.143,cy),
            hull._plan(-1.891,11.644,3.104,2.643,.892,.184,cy)],"pearl")
    m.loft([hull._plan(-.794,9.893,2.942,2.596,.848,.237,cy),
            hull._plan(-.672,9.721,2.91,2.489,1.781,.187,cy)],"pearl")
    m.loft([hull._plan(-.669,9.736,2.897,2.506,1.761,.174,cy),
            hull._plan(-.576,9.182,2.861,2.414,_FLOOR-.148,.146,cy)],"glass")
    for sign in (-1,1):
        for i in range(9):
            x = -.61+i*1.151
            y = cy+sign*(2.9-.043*i)
            m.rod((x,y,1.729),(x-.023,y-sign*.06,_FLOOR-.116),.03,"aluminium")
    m.loft([hull._plan(-.793,9.773,3.063,2.685,_FLOOR-.187,.127,cy),
            hull._plan(-.791,9.791,3.079,2.682,_FLOOR,.141,cy)],"pearl")
    m.box((1.386,-1.666,_FLOOR+.017),(3.972,4.893,.034),"teak",.069)
    # Low upholstered bench beneath the opaque, full-width aft screen.
    m.box((-.269,-.364,_FLOOR+.231),(.446,2.245,.405),"marine",.069,.041)
    m.box((-.259,-.364,_FLOOR+.457),(.451,2.28,.097),"oyster",.088,.042)
    m.box((-.461,-.364,_FLOOR+.675),(.121,2.224,.561),"charcoal",.045,.019)
    # A lower side rail lets a lens, held just over the rear panel, clear
    # the port side and see the House. No roof passes over the two seats.
    for sign in (-1,1):
        y0 = cy+sign*2.996
        y1 = cy+sign*2.482
        def rail(u):
            return V((-.603+10.021*u,y0+u*(y1-y0),
                      _FLOOR+1.024+.151*(1.-_e(u,.001,.084))))
        for i in range(11):
            q = rail(i/10.)
            m.rod((q.x,q.y,_FLOOR),q,.024,"chrome")
        m.rail([rail(i/20.) for i in range(21)],.029,"chrome")
        for h in (.317,.669):
            m.rail([rail(i/20.)-h*_Z for i in range(21)],.012,"aluminium")
        for i in range(4):
            p,q = rail(i/10.),rail((i+1)/10.)
            m.panel([p-.039*_Z,q-.039*_Z,(q.x,q.y,_FLOOR+.005),(p.x,p.y,_FLOOR+.005)],"marine")
    # Helm and radio stay to starboard. The masthead and sidelights are
    # shielded from astern. The stern lamp sits at main deck level.
    m.box((7.446,-3.452,3.594),(1.814,1.775,1.162),"pearl",.147,.061)
    m.loft([hull._plan(7.132,8.314,.93,.79,4.14,.082,-3.44),
            hull._plan(7.23,8.094,.866,.76,4.603,.087,-3.44)],"glass")
    antenna=cy-2.346
    m.rod((8.02,antenna,2.96),(8.018,antenna,6.091),.041,"aluminium",end=.029)
    m.rod((8.018,antenna-.34,5.404),(8.018,antenna+.625,5.404),.028,"chrome")
    m.turn(8.016,antenna+.481,[(5.366,.177),(5.439,.249),(5.583,.231)],"pearl",12)
    _arc(m,(8.018,antenna,6.081),0.,225.,"white")
    _arc(m,(8.317,cy+2.479,3.58),56.25,112.5,"port")
    _arc(m,(8.317,cy-2.479,3.58),-56.25,112.5,"starboard")
    _arc(m,(-.837,cy,2.563),180.,135.,"white")
    _attach("right",m,moving=True)
    _outline("right",[(-2.057,-5.309),(7.473,-5.323),(11.462,-4.941),
                      (13.943,-4.554),(13.943,.218),(11.462,.583),
                      (7.473,1.006),(-2.057,.994)],0.)
    for key,p in (("deck",(.0,0.,_FLOOR)),("port_stem",(13.906,cy+2.334,1.544)),
                  ("starboard_stem",(13.906,cy-2.334,1.544)),("mast",(8.018,antenna,6.162)),
                  ("port_side_a",(-.603,.836,4.199)),("port_side_b",(.399,.785,4.048)),
                  ("port_side_c",(3.405,.63,4.048)),("port_side_d",(9.418,.322,4.048))):
        _mark("right."+key,"right",p)
    # Separate solid mesh so a ray test can distinguish occlusion by the
    # windbreak from clipping by another hull or the edge of the picture.
    _aft_screen()


def _panel(m,x,wide,high,thick,corner,mat):
    # Body has its camera on +X. The user and the observer see the -X panel.
    w,h = wide*.5,high*.5
    ring = hull._plan(-w,w,h,h,0.,corner)
    m.loft([[(d,u,v) for u,v,_ in ring] for d in (x-.5*thick,x+.5*thick)],mat)


def _phone(label):
    w,h,d = _DIMS[label]
    name = "phone_"+label
    trim = "caseA" if label=="a" else "caseB"
    corner = .0116 if label=="a" else .0053
    m = hull._Mesh()
    _panel(m,0.,w,h,d,corner,trim)
    _panel(m,-.5*d-.00026,w-.00094,h-.00103,.0006,corner-.0005,"sensor")
    _panel(m,-.5*d-.00067,w-.0037,h-.0045,.00027,corner-.0014,"screen_"+label)
    # Small optical apertures on the side facing the House. Neither the
    # camera assembly nor the dark clamp under the rail has written marks.
    for y,z in ((-.024,.064),(-.024,.045),(-.007,.054)):
        m.rod((d*.5,y,z),(d*.5+.0028,y,z),.0081,trim,n=14)
        m.rod((d*.5+.0027,y,z),(d*.5+.0031,y,z),.0066,"sensor",n=14)
    m.box((-.5*d-.0009,0.,h*.5-.006),
          (.00036,.016 if label=="a" else .0031,.0031),"sensor",.00014)
    # Case saddle and tether stay behind the windbreak. The hidden hand
    # is represented only by sightline points, never a rendered stand-in.
    m.box((0.,0.,-.069),(.0157,w+.004,.025),"vinyl",.004,.0016)
    m.rod((0.,0.,-.077),(-.021,0.,-.141),.008,"darkmetal")
    m.rail([(-.002,-.021,-.075),(-.014,-.028,-.112),(-.034,-.023,-.155),
            (-.049,0.,-.162),(-.037,.017,-.145)],.0019,"rope")
    _attach(name,m,parent="right",moving=True)
    for side,sign in (("left",1.),("right",-1.)):
        for end,direction in (("top",1.),("bottom",-1.)):
            _mark(name+"."+end+"_"+side,name,(-d*.5-.00081,sign*w*.5,direction*h*.5))
            _mark(name+".glass_"+end+"_"+side,name,
                  (-d*.5-.00081,sign*(w-.0037)*.5,direction*(h-.0045)*.5))
        _mark(name+".grip_"+side,name,(-.009,sign*(w*.5+.003),-.056))
    for key,p in (("lens",(d*.5+.0031,-.024,.064)),("wrist",(-.035,0.,-.142)),
                  ("top",(-d*.5-.0008,0.,h*.5)),("base",(-d*.5-.0008,0.,-h*.5)),
                  ("grip",(0.,0.,-.072))):
        _mark(name+"."+key,name,p)
    y = .296 if label=="a" else -.287
    for key,p in (("seat",(-.261,y,_FLOOR+.51)),("head_limit",(-.291,y,_FLOOR+1.267)),
                  ("eye_limit",(-.247,y,_FLOOR+1.158)),("elbow",(-.153,y,_FLOOR+.935)),
                  ("rail",(_MASK[0],y,_crown(y))),("floor",(-.318,y,_FLOOR))):
        _mark(name+"."+key,"right",p)
    _mark("mask."+label+".rolled_edge","right",(_MASK[0]-.068,y,_crown(y)-.021))


def _ship(name,origin,heading,seconds):
    obj = _O[name]
    co,si = cos(heading),sin(heading)
    left = name=="left"
    # Reference point at the centre of flotation, independent of the seat.
    cx,cy,dl,db = (6.475,0.,4.176,1.728) if left else (5.403,-2.16,4.884,2.246)
    a,b = origin.x+cx*co-cy*si,origin.y+cx*si+cy*co
    sampler = _GLOBAL["height_at"] or hull._estimate_sea
    def sample(u,v):
        z = float(sampler(a+co*u-si*v,b+si*u+co*v,seconds))
        if not isfinite(z):
            raise ValueError("Invalid water level for "+name)
        return z
    # Integrate longitudinal and transverse water levels. The cat's bridgedeck
    # is mostly clear, so the two outside rows carry almost all the weight.
    wx = (.41,.869,1.,.849,.393)
    wy = (1.,1.19,1.) if left else (1.,.07,1.)
    z = sx = sy = scale = xx = yy = 0.
    for i,u in enumerate((-dl,-dl*.51,0.,dl*.51,dl)):
        for j,v in enumerate((-db,0.,db)):
            w = wx[i]*wy[j]
            level = sample(u,v)
            z += w*level
            sx += w*level*u
            sy += w*level*v
            xx += w*u*u
            yy += w*v*v
            scale += w
    roll = (.594 if left else .453)*atan2(sy,yy)
    roll += .00173*sin(1.44*seconds+.61) if left else .00124*sin(1.148*seconds-1.327)
    pitch = -.667*atan2(sx,xx)
    obj.rotation_euler = (roll,pitch,heading)
    obj.location = V((a,b,z/scale))-obj.rotation_euler.to_matrix()@V((cx,cy,0.))


def _world(name,p):
    o = _O[name]
    p = V(p)
    while o is not None:
        p = o.location+o.rotation_euler.to_matrix()@p
        o = o.parent
    return p


def _local(name,p):
    # Hull roots have no parent or non-unit scale.
    obj = _O[name]
    return obj.rotation_euler.to_matrix().transposed()@(V(p)-obj.location)


def _hold(label,k,t):
    obj = _O["phone_"+label]
    first = label=="a"
    up = _e(k,47.35,69.81) if first else _e(k,58.61,89.48)
    settle = _e(k,63.91,74.31) if first else _e(k,81.63,96.79)
    side = .296 if first else -.287
    # A low grip rises behind the opaque panel, then makes a small correction
    # in angle and height. Body dimensions and the rail never change.
    if first:
        x = .044+.101*up-.016*settle
        y = side+.048*(1.-up)-.023*(up-settle)+.0032*sin(2.391*t+.94)
        z = _CAP-.175+.205*up-.004*settle+.0016*sin(3.05*t)
        roll = -8.36+12.69*up-5.25*settle+.984*sin(2.411*t)
        tilt = 12.189-15.12*up+2.92*settle+.208*sin(3.031*t)
        look = 5.162-7.105*up+2.302*settle+.227*sin(2.41*t)
    else:
        x = .031+.082*up+.009*settle
        y = side-.058*(1.-up)+.017*(up-settle)+.0024*sin(2.83*t-.57)
        z = _CAP-.106+.114*up+.011*settle+.00181*sin(2.679*t+.97)
        roll = 9.68-13.745*up+5.384*settle+.347*sin(2.738*t-1.01)
        tilt = 9.871-7.58*up-2.304*settle+.24*sin(2.632*t+1.62)
        look = -6.151+9.227*up-3.212*settle+.193*sin(3.317*t+1.141)
    obj.location = (x,y,z)
    from mathutils import Euler
    q = _C-_world("right",obj.location)
    world = Euler((radians(roll),-atan2(q.z,hypot(q.x,q.y))+radians(tilt),
                   atan2(q.y,q.x)+radians(look)),"XYZ").to_matrix()
    obj.rotation_euler = (_O["right"].rotation_euler.to_matrix().transposed()@world).to_euler("XYZ")


def pose(k):
    """Absolute local picture, not seconds. No advancing state or camera lookup."""
    global _K
    if _COL is None:
        raise RuntimeError("Call near102.build() once after studio setup")
    _K = float(k)
    if not isfinite(_K):
        raise ValueError("Expected a finite local picture")
    t = _K/24.
    # Anchored at the bow. The stern is the visible end, rotating about the
    # opposite end under a small, continuous yaw. No wake from this craft.
    angle = _AZ+radians(96.)
    delta = .00291*sin(.491*t+.651)+.0017*sin(.729*t-1.433)
    stern = _E+48.335*_F-2.168*_R
    shift = 14.213*V((cos(angle)-cos(angle+delta),sin(angle)-sin(angle+delta),0.))
    _ship("left",stern+shift,angle+delta,t)
    # The second launch is making slow way. It straightens gradually while
    # moving independently of the eye. The supported take sees the same boat.
    f = 59.6+1.327*t
    r = _TRACK_R+.125*t-.0035*t*t
    heading = _AZ-atan2(.125-.007*t,1.327)
    _ship("right",_E+f*_F+r*_R,heading,t)
    if _GLOBAL["phones"]:
        _hold("a",_K,t)
        _hold("b",_K,t)


def roots():
    """Pass once to studio.moving. Includes the local phone animations."""
    return tuple(_DYNAMIC)


def objects():
    """Blender mesh handles keyed by left, canopy, bulbs, right, mask, phone_a/b."""
    return dict(_O)


def points():
    """Named world xyz triples for the current analytical pose, before depsgraph."""
    return {key:tuple(_world(name,local)) for key,(name,local) in _P.items()}


def _mask_crossing(eye,p):
    # Segment to the actual handset against the front and rear faces of the
    # opaque windbreak. The panel top is flat over the occupied section.
    # Positive means above the crown. For the rounded ends use a mesh ray
    # for final clearance, including trims outside the structural web.
    a,b,l,r = _MASK
    x0,x1 = _local("right",eye),_local("right",p)
    d = x1-x0
    if d.x<=1.e-9:
        return None
    over = []
    for plane in (a,b):
        t = (plane-x0.x)/d.x
        if not 0.<t<1.:
            continue
        hit = x0+t*d
        if l<=hit.y<=r and hit.z>=_FLOOR:
            over.append((hit.z-_crown(hit.y),hit.y))
    if not over:
        return None
    z,y = min(over)
    return dict(over_m=z,masked=z<=0.,port_margin_m=r-y,starboard_margin_m=y-l)


def _distance(p,a,b):
    v = b-a
    return (p-(a+v*max(0.,min(1.,v.dot(p-a)/max(v.length_squared,1.e-14))))).length


def _separation(eye):
    # Convex, conservative, above-plan envelopes. Use only as clearance leads.
    def loop(poly):
        return list(zip(poly,poly[1:]+poly[:1]))
    def gap(a,b):
        separate = False
        for poly in (a,b):
            for p,q in loop(poly):
                axis = V((p.y-q.y,q.x-p.x))
                ra,rb = [v.dot(axis) for v in a],[v.dot(axis) for v in b]
                if max(ra)<min(rb) or max(rb)<min(ra):
                    separate = True
        if not separate:
            return 0.
        return min(_distance(p,u,v) for aa,bb in ((a,b),(b,a)) for p in aa for u,v in loop(bb))
    a,b = [[_world(key,p).to_2d() for p in _HULLS[key]] for key in ("left","right")]
    q = [V(eye).to_2d()]
    return dict(left_to_right_m=gap(a,b),eye_to_left_m=gap(q,a),eye_to_right_m=gap(q,b))


def sightlines(eye,aim,lens=257.,*,fstop=9.5,focus=None):
    """JSON-friendly foreground observations for one externally supplied camera."""
    view = hull._View(eye,aim,lens)
    focus = (V(aim)-V(eye)).length if focus is None else float(focus)
    world = points()
    screen = {}
    for name,p in world.items():
        uv = view.project(p)
        if uv is None:
            continue
        d = (V(p)-V(eye)).dot(view.axis)
        # Thin-lens geometric defocus diameter on the horizontal 36 mm gate.
        coc = (lens*lens*abs(focus-d)/(fstop*d*(1000.*focus-lens)))*640./36.
        screen[name] = dict(x=uv[0]*640.,y=uv[1]*360.,depth_m=d,coc_px=coc)
    bulbs = [q["x"] for n,q in screen.items() if n.startswith("left.bulb.")]
    result = dict(k=_K,px=screen,clearance=_separation(eye),phones={},
                  rightmost_bulb_px=max(bulbs) if bulbs else None)
    for label in ("a","b"):
        key = "phone_"+label+"."
        if key+"top" not in screen:
            continue
        checks = {name[len(key):]:_mask_crossing(eye,p) for name,p in world.items()
                  if name.startswith(key) and name[len(key):] not in ("rail","floor")}
        def span(n1,n2):
            p,q = screen[key+n1],screen[key+n2]
            return hypot(p["x"]-q["x"],p["y"]-q["y"])
        root = _O["phone_"+label]
        axis = (_O["right"].rotation_euler.to_matrix()
                @root.rotation_euler.to_matrix()@V((1.,0.,0.)))
        result["phones"][label] = dict(
            width_px=span("top_left","top_right"),
            glass_width_px=span("glass_top_left","glass_top_right"),
            height_px=span("top","base"),mask=checks,
            lens_xyz=world[key+"lens"],lens_direction=tuple(axis),
            target_direction=tuple((_C-V(world[key+"lens"])).normalized()))
    return result


def build(*,phones=True,height_at=None,light_scale=1.,screen_gain=1.):
    """Build once in a fresh scene. Use identical parameters for both cameras."""
    global _COL
    if bpy.data.collections.get("Athol | Near 99c") is not None:
        raise RuntimeError("One foreground study per scene")
    if height_at is not None and not callable(height_at):
        raise TypeError("height_at(east,north,seconds) must return metres")
    if not all(isfinite(v) and v>=0. for v in (light_scale,screen_gain)):
        raise ValueError("Finite, nonnegative gains required")
    for table in (_GLOBAL,_O,_P,_MAT,_HULLS,_DYNAMIC):
        table.clear()
    _GLOBAL.update(phones=bool(phones),height_at=height_at,
                   light_scale=float(light_scale),screen_gain=float(screen_gain))
    _COL = bpy.data.collections.new("Athol | Near 99c")
    bpy.context.scene.collection.children.link(_COL)
    _materials()
    _left()
    _practical("left","Companionway",(1.828,3.397,3.681),(.384,2.191,4.434),
               2.41,(1.,.55,.259),2.56,.611)
    _right()
    if phones:
        _phone("a")
        _phone("b")
    pose(0.)
    return dict(version="99c near 102",gpu=_GPU,phones=bool(phones),provider="Voyager",
                phone_dimensions_m=_DIMS if phones else {},screen_gain=screen_gain,
                lamp_gain=light_scale,height_source="supplied" if height_at else "independent swell",
                reference_eye=tuple(_E),reference_centre=tuple(_C),
                start_right_m=_TRACK_R,start_forward_m=59.6,
                mask_local_xy=_MASK,upper_deck_m=_FLOOR,cap_m=_CAP,
                flat_crown_y_m=(-.688,.508),
                root_names=[o.name for o in roots()],meshes=list(_O),points=list(_P),
                faces=sum(len(o.data.polygons) for o in _O.values()))
