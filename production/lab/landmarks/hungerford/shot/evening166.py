"""166 | South Bank. Lighting and surface changes to evening165 only.
Same modelled sections, positions, draw order and selection of occupied rooms.
Local coordinates in metres in wheel.H01. No images or reflected-light cards.
"""
from guard99 import verified,sha
from math import sin,cos,atan2,radians,degrees,sqrt,pi,tau,exp
from mathutils import Vector as V
import random
import bpy
import studio as st
import taking165 as t
import wheel,beam02,meter04
from wheel import X,Y,Z

def flood(label,p,target,flux,col,size,angle):
    ob=st.area(label,t.world(*p),t.world(*target),flux,col,size)
    ob.data.spread=radians(angle)
    return ob

def finish_variation(material,scale,roughness,lit=False):
    """A fixed material field in metres, including linked wheel sections.

    The width seen from across the Thames calls for variations on the scale
    of a bay or part of a storey. Avoid aliasing subpixel procedural grain.
    """
    nt=material.node_tree
    new,link=nt.nodes.new,nt.links.new
    bs=nt.nodes['Principled BSDF']
    position=new('ShaderNodeNewGeometry').outputs['Position']
    metres=new('ShaderNodeVectorMath')
    metres.operation='MULTIPLY'
    link(position,metres.inputs[0])
    metres.inputs[1].default_value=scale
    field=new('ShaderNodeTexNoise')
    field.inputs['Scale'].default_value=1.
    field.inputs['Roughness'].default_value=.514
    field.inputs['Detail'].default_value=2.16
    link(metres.outputs[0],field.inputs['Vector'])
    def vary(lo,hi,inp):
        q=new('ShaderNodeMapRange')
        q.inputs['From Min'].default_value=.326
        q.inputs['From Max'].default_value=.673
        q.inputs['To Min'].default_value=lo
        q.inputs['To Max'].default_value=hi
        q.clamp=True
        link(field.outputs['Fac'],q.inputs['Value'])
        link(q.outputs[0],bs.inputs[inp])
    vary(*roughness,'Roughness')
    if lit:
        # Keep a darker specular at the window. Vary the luminance
        # behind the glazing, including inside a single occupied room.
        strength=bs.inputs['Emission Strength'].default_value
        vary(.175*strength,1.94*strength,'Emission Strength')

def eye():
    # The truss and the six cabin diffusers retain the tested optical lobes.
    # Colour and drive replace the bench neutral. All 32 cabins stay parked.
    beam02.RIM='FFC37D'
    beam02.CABIN='D1E1F2'
    rec=beam02.build(origin=t.world(0.,0.,0.),heading_deg=degrees(t.ANGLE),
                     optic='10x60',toe=.35,drop_m=.55,rim_drive=.974,cabin_lm=547.)
    for name,colour in [('Lower sill enamel','575053'),('Drive casting','89704D')]:
        m=bpy.data.materials['Eye | '+name]
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=st.ink(colour)
    for name,limits in [('Cool white topcoat',(.248,.437)),('Brighter weldment',(.224,.343)),
                        ('Powder coat',(.253,.473)),('Pod fairing',(.208,.342)),
                        ('Stainless',(.153,.279)),('Machined aluminium',(.206,.354)),
                        ('Curved laminate',(.022,.051))]:
        finish_variation(bpy.data.materials['Eye | '+name],(.42,.38,.166),limits)
    # The bank-facing lamps in the night reference are strongest to the
    # left. Vary current at the mounted optics, retaining the measured
    # distribution, occlusion by the shields and steel, and real reflections.
    groups=[o for o in bpy.data.collections[rec['collection']].objects
            if o.name.startswith('Eye | Four fixed rim luminaires')]
    factors=[]
    for ob in groups:
        a=ob.rotation_euler.y
        factor=.846-.123*sin(a)+.019*cos(4.*a)+.012*sin(13.*a)
        # Small variations in output from successive optical units. Preserve
        # the 165 aggregate drive and the low contribution of the rear lamps.
        factor*=1.+.068*sin(5.*a+.71)+.058*cos(17.*a-.32)+.044*sin(23.*a)
        # At the cool end of the warm circuit a trace of blush sits
        # behind the forward-facing tungsten units. Keep a single cue.
        blush=max(0.,-.76*sin(a)-.23*cos(a))**2
        colour=(1.,.494-.199*blush,.188+.395*blush,1.)
        ob.color=tuple(k*factor for k in colour[:3])+(1.,)
        factors.append((a,factor,colour))
    optics=[m for m in groups[0].data.materials if m.name.startswith('Eye | QLX 10x60')]
    if len(groups)!=64 or len(optics)!=2:
        raise ValueError('Unexpected QLX bay assembly')
    for m in optics:
        nt=m.node_tree
        source=nt.nodes['Principled BSDF'].inputs['Emission Strength']
        info=nt.nodes.new('ShaderNodeObjectInfo')
        nt.links.new(info.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Emission Color'])
        xyz=nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'],xyz.inputs[0])
        side=nt.nodes.new('ShaderNodeMath'); side.operation='GREATER_THAN'; side.inputs[1].default_value=.5
        nt.links.new(xyz.outputs['Y'],side.inputs[0])
        gain=nt.nodes.new('ShaderNodeMath'); gain.operation='MULTIPLY_ADD'; gain.inputs[1].default_value=-2.38; gain.inputs[2].default_value=2.85
        nt.links.new(side.outputs[0],gain.inputs[0])
        level=nt.nodes.new('ShaderNodeMath'); level.operation='MULTIPLY'
        nt.links.new(source.links[0].from_socket,level.inputs[0])
        nt.links.new(gain.outputs[0],level.inputs[1]); nt.links.new(level.outputs[0],source)
    rec['light']['rim']['rear_drive_factor']=.47/2.85
    # An event lighting cue, estimated independently from real fixture output.
    rec['light']['rim']['event_bank_gain']=2.85
    rec['light']['rim']['relative_levels_by_bay_rad']=factors
    # The bench return at Z=-44 must not enter the Thames. Place the narrow
    # and wide lights on real service decks instead, with opaque housings.
    rec['basis']='H01, Beam02 and evening165. Existing optical units, surface and light changes only.'
    rec['field_floods']=[]
    steel=st.pbr('Projector housing','403C43',.31,.63)
    foot_y=rec['structure']['foot_y']
    for s in (-1.,1.):
        foot=V((10.*s,foot_y,10.4))
        top=V((1.48*s,7.6,68.78))
        for family,source,dest,drive in [
            ('boss',(s*32.1,-8.8,6.9),V((0.,.4,70.)),.735),
            ('legs',(s*21.5,7.9,6.23),foot.lerp(top,.31),.632),
            ('legs',(s*21.5,6.9,6.23),foot.lerp(top,.73),.875)]:
            span,lm,cd=meter04.FLOODS[family]
            p=t.world(*source)
            n=(t.world(*dest)-p).normalized()
            power=2*pi*cd/lm-1.
            controls,spec=meter04.aperture('Eye flood | '+family,p,n,(.692,.384),power)
            hue='FFE0AA' if family=='legs' else 'FFDAA6'
            controls[0].default_value=st.ink(hue)
            controls[1].default_value=drive*2.*cd/(spec['area_m2']*beam02.K*beam02._luma(hue))
            st.block('Long throw optical unit',p-.112*n,(.752,.526,.21),steel,.023,
                     rot=n.to_track_quat('Z','Y').to_euler())
            plinth=t.world(source[0],source[1],5.4)
            st.cylinder('Projector standard',(p+plinth)*.5-.14*n,.078,(p-plinth).length,
                        steel,n=14,rounding=.002)
            rec['field_floods'].append(dict(family=family,spread=span,drive=drive,
                  hue=hue,source_local_m=source,target_local_m=tuple(dest),normal=tuple(n)))
    return rec

def palette():
    p={}
    def paint(name,col,rough,metal=.01,grain=None):
        p[name]=st.pbr('Riverside | '+name,col,rough,metal,noise=grain)
    paint('limestone','BCB6AB',.68,grain=(.78,'9B958C','D3CDC2'))
    paint('portland','E1DCCC',.65,grain=(1.149,'A9A69D','E9E2D5'))
    paint('pedestal','82776C',.736,grain=(1.31,'72645A','A39284'))
    paint('cupola','557B72',.48,.41,grain=(2.12,'476960','648A7D'))
    paint('slate','282932',.49,.145,grain=(2.4,'181D27','43434A'))
    paint('casement','404950',.39,.52)
    paint('pane','101822',.143,.047)
    paint('dark','181719',.62,.17)
    paint('seat','DCCCB0',.35,.27)
    paint('iron','444247',.424,.596)
    paint('stainless','B7B7AE',.27,.751)
    paint('rail','9A9590',.326,.463)
    paint('truss','C7C2B1',.334,.217)
    paint('quay','484040',.733,grain=(.412,'342B26','756860'))
    paint('wet','292327',.288,.145,grain=(.767,'161315','372F32'))
    paint('tree','3A3028',.823)
    paint('hedge','1D2D23',.84)
    paint('render','AEAAAA',.67,grain=(.27,'918F93','BBB4AE'))
    paint('pier','E6E2D3',.482,.13)
    paint('paint','886043',.464,.14)
    paint('bullnose','2C3442',.543,.12)
    paint('tile','433836',.61,.04,grain=(.413,'2B2528','5A4A43'))
    for name,limits in [('limestone',(.461,.821)),('portland',(.468,.789)),
                        ('render',(.401,.774)),('pane',(.066,.224)),
                        ('wet',(.106,.493)),('iron',(.274,.551)),('quay',(.416,.86))]:
        finish_variation(p[name],(.237,.209,.088),limits)
    # Hundreds of tiny sources retain BSDF response and their own radiance.
    # Direct sampling is reserved for the more powerful real floodlights.
    for label,hue,radiance in [
        ('lantern','FFB464',2.27),('pearl','FFE4B3',3.41),('beacon','FFB353',1.87),
        ('broad','FFF1BC',.738),('tungsten','FFC884',.209),('sodium','FFA35F',.079),
        ('bar','FFF9E3',.192),('work','CBDDF5',.107),('shaded','FFC07F',.056),
        ('dim','D1A17B',.0085),('blue','7185A7',.011),('low','CD845F',.0021),
        ('vault','8FB7FF',.276),('deck','FFC566',.532),('gold','FFA65A',.189),
        ('nearwhite','D9ECFF',3.25),('grain','FFCF80',.188),('pilot','FFCB7B',1.96),
        ('opal','FFE6BB',.065),('lined','D1C8BE',.0123),('honey','FFCE88',.077),
        ('rimclear','FFF2D7',6.28),('rimweak','FFDD9E',1.92),('rimdeep','FFBA7B',.52),
        ('banklight','FFDA92',1.62),('opalwhite','FFEFCE',2.96),('rose','FFCEBF',.68),
        ('shielded','EDB878',.312),('oldlamp','FFB35E',1.26),('gallery','FFD291',1.72),
        ('landing','FFF3DC',3.95),('quartz','E5EFFF',2.62),('grille','FFD898',.362),
        ('clearbulb','FFF5E2',4.97),('rimpearl','FFF4DC',4.89),('rimbrass','FFC376',1.11)]:
        window=label in ('dim','shaded','work','low','opal','lined','honey','tungsten','blue','sodium','grille')
        mat=st.pbr('Riverside | '+label,'18202A' if window else '766859',
                   .147 if window else .31,.028 if window else .19)
        bs=mat.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=st.ink(hue)
        bs.inputs['Emission Strength'].default_value=radiance
        if window:
            finish_variation(mat,(.553,.417,1.04),(.084,.237),lit=True)
        mat.cycles.emission_sampling='NONE'
        p[label]=mat
    return p

class Model:
    def __init__(self,root,mats,seed):
        self.root,self.mats=root,mats
        self.r=random.Random(seed)
        self.q=wheel.Parts()
        self.record={}
    def commit(self,label):
        geom=self.q.mesh(label,self.mats)
        ob=st.link(bpy.data.objects.new('South Bank | '+label,geom))
        ob.parent=self.root
        self.record[label]=dict(polygons=len(geom.polygons),vertices=len(geom.vertices))
        self.q=wheel.Parts()
    def box(self,p,dim,mat,angle=0.):
        a=V((cos(angle),sin(angle),0.))
        b=V((-sin(angle),cos(angle),0.))
        self.q.box(V(p),dim,mat,a,b)
    def tube(self,a,b,r,mat,n=8,tip=None):
        self.q.tube(V(a),V(b),r,mat,n,tip)
    def span(self,a,b,w,d,mat):
        a,b=V(a),V(b)
        v=(b-a).normalized()
        u=Z.cross(v).normalized() if abs(v.z)<.9999 else X
        self.q.box((a+b)*.5,((b-a).length,w,d),mat,v,u)
    def window(self,pt,width,height,mat,ornate=False,angle=0.):
        p=V(pt)
        u=V((cos(angle),sin(angle),0.))
        out=V((sin(angle),-cos(angle),0.))
        h=height
        self.box(p,(width,.18,h),mat,angle)
        if not ornate:return
        # Recessed hotel glazing, sash rails and flashed stone reveals.
        for s in (-1.,1.):
            self.box(p+u*(width*.5+.096)*s+out*.178,(.19,.573,h+.24),'portland',angle)
            self.box(p+Z*s*(h*.5+.097)+out*.223,(width+.62,.633,.21),'portland',angle)
        self.box(p+out*.131,(.066,.096,h),'casement',angle)
        self.box(p+out*.133+Z*h*.136,(width,.093,.095),'casement',angle)
    def arch(self,centre,w,height,depth,mat):
        # Arch lies in XZ with the spring line passing through the centre.
        c=V(centre)
        old=None
        for i in range(15):
            a=i/14.*pi
            p=c+X*(w*cos(a))+Z*(height*sin(a))
            if old is not None:self.span(old,p,depth,.328,mat)
            old=p

def hall(b):
    # The long Portland front, shallow concave centre, giant order, rooftop
    # belfry, repeated projecting dormers and swept, steep slate pitch.
    q=b.q
    centre,front=141.7,38.9
    b.box((centre,front+26.,16.85),(205.,34.,24.9),'limestone')
    def line(x):
        u=(x-centre)/30.8
        return front+(7.82*(1-u*u) if abs(u)<1. else 0.)
    def angle(x):
        return atan2(line(x+.2)-line(x-.2),.4)
    l,r=centre-102.6,centre+102.6
    b.box((centre,front+4.6,6.36),(207.,13.,3.06),'pedestal')
    for i in range(57):
        x=l+(i+.5)*3.6
        y=line(x); theta=angle(x)
        central=abs(x-centre)<30.45
        a=3.6/cos(theta)
        b.box((x,y+5.65,17.65),(a+.03,11.22,20.54),'limestone',theta)
        for z,h,reach,mat in [(7.96,.32,.41,'pedestal'),(12.37,.43,.32,'portland'),
                              (12.76,.13,.245,'portland'),(24.67,.48,.28,'portland'),
                              (25.42,.16,.21,'portland'),(27.32,.66,.81,'portland'),
                              (27.87,.27,.94,'limestone'),(28.2,.15,1.07,'portland')]:
            b.box((x,y-reach*.5,z),(a+.05,reach+.28,h),mat,theta)
        b.box((x-a*.415,y-.19,18.48),(.43,.58,11.98),'limestone',theta)
        b.box((x,y-.124,25.916),(.96,.42,.602),'pedestal',theta)
        if central:
            b.tube((x,y-.448,25.902),(x,y-.513,25.902),.305,
                  'shaded' if i%4 else 'tungsten',12)
        for z,h in [(10.046,3.54),(15.72,3.45),(20.88,2.71)]:
            level=b.r.choices(['pane','low','blue','dim','shaded','tungsten','bar'],
                                 [32,24,4,12,12,5,2])[0]
            b.window((x,y-.016,z),1.812,h,level,True,theta)
            if z<17.:
                b.arch((x,y-.415,z+h*.5+.153),1.142,.44,.336,'portland')
        if central:
            px=x-.093
            y0=y-1.67
            q.turn(V((px,y0,0)),Z,((7.96,.89),(9.52,.89),(9.88,.78),(10.21,.66),
                       (22.98,.53),(23.23,.61),(23.46,.69),(23.98,.81),(24.53,.88)),
                       'portland',18)
            b.box((px,y0,24.47),(1.84,1.84,.58),'limestone',theta)
            if i%2==0:b.tube((px,y-.543,28.),(px,y-.543,31.9),.036,'rail')
        # Sloping roof plane with a ridge cap and perpendicular-seamed dormers.
        start=V((x,y-1.114,28.23)); end=V((x,front+12.3,38.61))
        d=end-start
        q.box((start+end)*.5,(a+.19,d.length,.412),'slate',
              X,d.normalized())
        b.box((x,front+12.3,38.46),(a+.12,.89,.579),'slate')
        b.box((x,y+.534,29.231),(1.96,2.675,2.43),'slate',theta)
        top=b.r.choices(['pane','dim','low','shaded','bar','tungsten'],[48,21,12,11,6,4])[0]
        b.window((x,y-.867,29.44),1.293,1.69,top,False,theta)
        b.box((x,y+.37,30.489),(2.164,3.38,.218),'iron',theta)
        if i in (3,11,18,38,45,53):
            for h,w,d,z,mat in [(7.,1.65,1.65,36.84,'pedestal'),
                                 (.41,2.08,2.06,40.42,'portland'),(.29,1.81,1.77,40.9,'limestone')]:
                b.box((x,front+8.2,z),(w,d,h),mat)
            for s in (-1.,1.):
                b.tube((x+s*.453,front+8.2,41.03),(x+s*.453,front+8.2,41.89),.288,'tile')
    for x in (l+3.4,centre-33.6,centre+33.6,r-3.4):
        b.box((x,front+1.09,17.943),(9.34,7.06,20.55),'limestone')
        b.box((x,front-2.29,28.17),(10.27,1.92,.721),'portland')
        b.window((x,front-2.66,16.641),4.,13.29,'pane',False)
        b.arch((x,front-2.854,23.28),2.067,2.136,.634,'portland')
        for s in (-1,1):
            b.box((x+s*2.49,front-2.885,16.27),(.638,.826,14.89),'portland')
            b.box((x+s*.892,front-2.84,16.921),(.148,.296,12.25),'rail')
        for z in (13.29,19.681):
            b.box((x,front-2.918,z),(4.86,.52,.37),'portland')
        b.window((x,front-2.54,29.273),3.24,1.72,'shaded',False)
        b.arch((x,front-2.744,29.22),1.985,1.574,.592,'limestone')
    # Modelling of the central campanile follows the visible clockless stage,
    # copper corner columns and three stepped roofs in the day reference.
    p=V((centre,front+11.68,0.))
    for w,z,h,mat in [(5.91,38.94,6.47,'cupola'),(6.63,42.08,.67,'cupola'),
                      (4.51,42.992,1.77,'cupola'),(3.12,46.23,5.24,'dark'),
                      (5.35,49.06,.64,'cupola'),(4.59,49.47,.36,'cupola')]:
        b.box(p+Z*z,(w,w,h),mat)
    for i in range(8):
        a=i*tau/8
        w=V((cos(a),sin(a),0))
        b.tube(p+Z*43.42+w*2.019,p+Z*48.886+w*2.019,.224,'cupola',12)
    q.turn(p,Z,((49.62,2.91),(50.17,2.81),(50.48,2.34),(51.18,1.91),
                (51.62,1.69),(52.96,.54),(53.64,.37),(53.71,.77),(54.19,.33),
                (55.43,.148),(56.89,.078)),'cupola',18)
    b.tube(p+Z*55.446,p+Z*56.79,.106,'rail')
    # The 165 wash was almost uniform. In this cue the returns either side
    # of the projecting stonework are less exposed. Keep a short reach of
    # cool stone beyond the Eye, then tungsten across the entrance arcade.
    washers=[
        ('7F8DB4',.77),('859ECF',1.53),('99AED8',1.68),('809BCB',.95),
        ('757DA4',.56),('AD9E98',.78),('C4A58F',1.24),('F8C591',1.42),
        ('DEB28B',1.26),('E8BC96',1.11),('EBC398',1.36),('A7989D',.82),
        ('798BAD',.59),('8E9DC3',1.21),('859FCB',1.37),('94A4C5',.87),
        ('BD9F80',1.23),('BD967D',.73)]
    for i in range(18):
        x=l+2.72+i*11.304
        colour,level=washers[i]
        d=line(x)
        flux=b.r.uniform(113.,235.)*level
        flood('Wall washer',(x,d-9.69,7.36),(x+.62,d,17.78),flux,colour,(1.057,.357),75.)
        b.box((x,d-9.69,7.045),(1.14,.63,.598),'iron')
        b.box((x,d-9.69,7.381),(1.09,.381,.092),'blue')
    flood('Copper belfry',(centre-5.17,front+1.,34.2),p+Z*44.7,121.,'FFD298',.616,44.)
    # Keep the same stalls and the same occupied windows. The extended
    # soffit lights reflect in the water beneath their own pools of light.
    for i in range(30):
        x=l+(i+.5)*6.81
        y=front-5.881
        b.box((x,y,8.49),(6.8,4.,.16),'slate')
        soffit=b.r.choice(['shaded','grain','low','dark'])
        if i in (4,5,6,13,14,15) and soffit!='dark':
            soffit='grille' if i in (4,6,13) else 'gallery'
        b.box((x,y-2.02,8.39),(6.8,.049,.078),soffit)
        for j in (-1,0,1):
            glow=b.r.choice(['dim','sodium','pane','low','low','honey','pane','shaded'])
            if glow in ('honey','shaded','sodium') and i in (4,5,6,13,14,15):
                glow='grille' if glow!='sodium' else 'deck'
            b.box((x+2.03*j,y-.1,7.481),(1.793,.17,1.85),glow)
        if i in (1,5,7,14,15,20,23,24,28):
            length=b.r.uniform(1.1,3.4)
            original=b.r.choice(['deck','broad','work'])
            glow={1:'quartz',5:'landing',7:'deck',14:'gallery',15:'pearl',
                  23:'opalwhite',24:'oldlamp'}.get(i,original)
            b.box((x+.241,y-2.023,8.227),(length,.093,.183),glow)
        for s in (-1.,1.):
            b.tube((x+s*3.11,y-1.84,6.11),(x+s*3.11,y-1.84,8.46),.052,'rail')
    b.commit('County Hall, copper lantern and arcaded river front')

def offices(b):
    # The Shell Centre sits behind Jubilee Gardens, to the north of the
    # great order. Thin vertical bays, recessed slab ends and a dark top storey.
    def tower(name,x,y,w,d,levels,ht,skin,step,flooded=False,offset=0.):
        height=levels*ht+7.85
        b.box((x,y+d*.5,5.32+height*.5),(w,d,height),skin)
        for side in [0,1,-1]:
            nx=round((w if not side else d)/step)
            pitch=(w if not side else d)/nx
            tangent=(X if not side else Y*side)
            normal=(-Y if not side else X*side)
            base=V((x,y,0.)) if not side else V((x+side*w*.5,y+d*.5,0.))
            direction=atan2(tangent.y,tangent.x)
            for j in range(nx+1):
                point=base+tangent*((j-nx*.5)*pitch)
                b.box(point+Z*(height*.5+5.)+normal*.31,
                      (.51 if j%5 else .73,.911,height),skin,direction)
            for i in range(levels):
                z=10.12+(i+.52)*ht
                b.box(base+Z*(z-ht*.466)+normal*.164,
                      (pitch*nx,.64,.741),skin,direction)
                # A few suites stay late. The remainder are dark, or show
                # light only through the top of a blind or an internal door.
                occupancy=b.r.random()**1.41
                if i in (levels-1,levels-2) or i%8==3: occupancy*=.087
                if not flooded:occupancy*=.83
                patch=-1
                for j in range(nx):
                    p=base+tangent*((j+.5-nx*.5)*pitch)+Z*z
                    if j>=patch:
                        patch=j+b.r.choice((1,2,2,3,3,4,5))
                        mode=b.r.random()
                        suite=b.r.choice((('honey','shaded','dim','opal'),
                                          ('opal','lined','work','blue'),
                                          ('honey','dim','dim','low')))
                        blind=b.r.uniform(-.02,.33)
                    if mode<.92-occupancy*.6:
                        lamp=b.r.choice(('pane','pane','low','pane','dark','dark'))
                    elif mode<.99-.3*occupancy:
                        lamp=b.r.choice(('low','dim','blue','lined','pane'))
                    else:lamp=b.r.choice(suite)
                    h=ht*.533
                    b.window(p+normal*.056,pitch-.66,h,lamp,False,direction)
                    b.box(p+normal*.221-Z*(h*.5+.067),(pitch-.531,.486,.16),skin,direction)
                    if lamp in ('shaded','work','honey','opal') and b.r.random()<.474:
                        b.box(p+normal*.161+Z*ht*b.r.uniform(.108,.19),
                              (pitch*b.r.uniform(.31,.615),.026,b.r.uniform(.119,.291)),
                              b.r.choice(('bar','tungsten','work','bar','shaded')),direction)
                    if blind>0. and lamp not in ('pane','dark'):
                        cover=h*(blind+b.r.uniform(.031,.329))
                        b.box(p+normal*.188+Z*((h-cover)*.5),
                              (pitch-.661,.042,cover),b.r.choice(('casement','lined','pane')),direction)
                    if flooded:
                        b.box(p+normal*.22,(.074,.266,ht*.597),'casement',direction)
        cap=5.32+height
        b.box((x,y+d*.5,cap+.227),(w+1.342,d+1.11,.45),'rail')
        b.box((x,y+d*.55,cap+1.26),(w*.72,d*.68,2.46),'slate')
        for j in range(4):
            a=x+w*(j*.174-.263)
            b.box((a,y+d*.42,cap+2.56),(3.28,4.16,b.r.uniform(.74,2.1)),'iron')
        if flooded:
            for j in range(4):
                a=x+w*(j-1.5)/4
                flood('Tower lift',(a,y-20.,16.6),(a,y,51.7),
                      (71.,184.,147.,66.)[j],('BC9065','E9B772','DBA363','CFAB87')[j],1.02,39.)
            flood('Tower spill',(x-27.,y-26.,76.),(x-9.,y,81.),73.,'CDAC92',1.33,59.)
        elif offset:
            a=V((x+offset,y+d*.39,cap+1.94))
            b.tube(a,a+Z*7.2,.118,'rail',8)
            b.tube(a+Z*7.2,a+Z*7.4,.183,'beacon',8)
        b.commit(name)
    tower('Shell Centre',-106.,218.,46.,31.8,25,3.71,'render',2.49,True)
    tower('North block of the York Road group',-154.67,205.2,34.9,33.,18,3.39,'render',3.03)
    tower('Darker return at the gardens',-73.,264.,33.,47.,13,3.29,'slate',3.15)
    tower('Behind the upper terrace',-197.,175.,46.,33.,8,3.34,'limestone',3.31)
    tower('Far glass between roofs',-51.,476.,54.,43.,18,3.6,'casement',3.48,offset=11.)
    tower('Low broad northern roof',-245.,166.,54.,52.,10,3.13,'pedestal',2.94,offset=-11.)
    tower('Broken roof at the downriver end',-379.,338.,56.,42.,21,3.06,'slate',3.41,offset=14.)
    for i in range(19):
        if i in (2,6,7,12,13,17):continue
        x=-427.+i*35.58
        w=b.r.uniform(19.,39.)
        y=b.r.uniform(365.,587.)
        d=b.r.uniform(24.,44.)
        h=b.r.uniform(18.,43.)
        b.box((x,y,h*.5+4.),(w,d,h),b.r.choice(('casement','slate','pedestal')))
        for j in range(5):
            b.box((x+b.r.uniform(-w*.35,w*.35),y,h+5.48),
                  (b.r.uniform(1.,7.),d*.5,b.r.uniform(2.1,5.9)),'iron')
        for j in range(6):
            z=11.+j*(h-9.)/6
            x0=x-w*.49
            while x0<x+w*.37:
                span=b.r.uniform(1.06,5.42)
                b.box((x0,y-d*.5-.064,z),(span,.143,b.r.uniform(.49,1.27)),
                      b.r.choice(('pane','low','lined','dim','pane','low','shaded','dark')))
                x0+=span+b.r.uniform(.98,3.1)
    b.commit('Distant office and railway roofs')

def gardens(b):
    # Embankment wall in long lengths, dark intertidal courses, shadowed
    # parapets, individual mooring piles and the line of lamps at the rail.
    # The old and replacement lanterns share a mounting. Different sleeves
    # and throw leave breaks in the neat row of reflections at County Hall.
    sleeves={
        -35:('shielded',.38,'FFC079'), -31:('pearl',1.27,'FFDC9B'),
        -27:('oldlamp',.61,'FFB96B'), -23:('shielded',.49,'FDC784'),
        -19:('nearwhite',1.19,'D6E2FB'), -15:('oldlamp',.83,'FFBD74'),
        -11:('clearbulb',1.67,'FFE7C4'), -7:('lantern',.75,'FFBA6D'),
        5:('shielded',.46,'FFC584'), 9:('quartz',1.54,'DCEAFF'),
        13:('oldlamp',.59,'FFB762'), 17:('shielded',.36,'FFCC8B'),
        21:('clearbulb',1.78,'FFE9B5'), 25:('lantern',.93,'FFD096')}
    b.box((-40.,215.,1.67),(780.,398.,8.49),'quay')
    b.box((128.,17.,5.437),(272.,5.,.865),'pedestal')
    for i in range(-55,49):
        x=i*6.65
        b.box((x,15.64,.849),(6.64,.844,3.91),'wet')
        b.box((x,15.43,3.842),(6.642,1.106,2.064),'quay')
        b.box((x,15.05,5.116),(6.649,1.466,.543),'pedestal')
        b.box((x,15.01,5.78),(6.643,1.33,.365),'quay')
        for j in range(6):
            a=x+(j-2.5)*1.104
            b.tube((a,15.31,5.81),(a,15.31,7.01),.028,'iron')
        for z in (6.107,6.529,7.006):
            b.tube((x-3.325,15.31,z),(x+3.325,15.31,z),.044,'iron')
        if i%4==1:
            b.tube((x,15.34,5.17),(x,15.34,9.97),.092,'iron',10)
            previous=b.r.choice(('lantern','pearl','nearwhite','broad'))
            sleeve,power,hue=sleeves.get(i,(previous,1.,'FFD096'))
            b.tube((x,15.34,9.37),(x,15.34,9.93),.23,sleeve,10,.297)
            b.tube((x,15.34,9.93),(x,15.34,10.151),.343,'iron',10,.048)
            if -250.<x<220. and not (-27.<x<27.):
                flood('Promenade lantern',(x,15.195,9.492),(x+.72,12.5,4.41),
                      8.72*power,hue,.359,139.)
        if i%4==0:
            b.tube((x,13.81,-1.52),(x,13.81,5.91),.43,'wet',12)
            b.tube((x,13.81,5.91),(x,13.81,6.059),.468,'pier',12)
        if x>33.:
            b.box((x,14.25,6.58),(6.584,.046,.042),'dark')
            for j in range(6):
                a=x+(j-2.5)*1.091
                z=6.549+.14*cos(j*tau/6.)
                lamp=b.r.choice(('broad','honey','lantern','tungsten','dark'))
                if lamp!='dark':
                    if i in (8,9,10): lamp='quartz' if lamp=='broad' else 'opalwhite'
                    elif i in (12,13,19,20,21): lamp='clearbulb' if lamp=='lantern' else 'oldlamp'
                    elif i in (5,6,15,16,17,18): lamp='shaded'
                b.tube((a,14.16,z),(a,14.16,z+.097),.055,lamp,8)
    # The landing and Jubilee Gardens are deeper than the low platform under
    # the Eye. Lamps between branches should stay isolated from the sky.
    for i in range(54):
        x=b.r.uniform(-273.,-29.)
        y=b.r.uniform(24.,108.)
        h=b.r.uniform(6.2,14.)
        root=V((x,y,5.49))
        top=root+V((b.r.uniform(-.71,.71),b.r.uniform(-.58,.58),h*.57))
        b.tube(root,top,.286,'tree',8,.105)
        for k in range(6):
            a=b.r.random()*tau
            u=V((cos(a),sin(a),0.))
            w=V((-sin(a),cos(a),0.))
            p=top+u*h*.174+Z*h*.173
            b.tube(top-Z*b.r.random(),p,.127,'tree',7,.053)
            for j in (-1.,1.):
                q=p+w*j*h*.118+Z*h*b.r.uniform(.09,.246)+u*h*.109
                b.tube(p,q,.055,'tree',6,.024)
                for m in (-1.,1.):
                    b.tube(q-.036*h*u,q+w*h*.13*m+Z*.113*h,.024,'tree',5,.009)
            if i%4==0 and k%2==0:
                b.tube(top+u*.13*h,top+u*.13*h+Z*.49*h,.19*h,'hedge',8,.051*h)
    for i in range(34):
        x=-278.+i*7.14
        a=b.r.uniform(24.,32.)
        b.box((x,a,7.97),(6.96,5.89,4.569),b.r.choice(('quay','dark','slate')))
        for k in (-1,0,1):
            lamp=b.r.choice(('dim','lined','shaded','low','pane','pane','dark'))
            if lamp in ('lined','shaded','dim') and i in (8,9,10,15,27,28,30):
                lamp='grille' if lamp!='lined' else 'work'
            b.box((x+k*2.196,a-3.12,8.257),(2.081,.4,1.743),lamp)
        for n in range(6):b.box((x-3.28+n*1.317,a-3.32,8.184),(.12,.17,1.92),'iron')
        b.box((x,a-1.3,10.546),(7.77,4.89,.449),'slate')
        lamp=b.r.choice(('dark','iron','shaded','low'))
        if lamp in ('low','shaded') and i in (8,9,10,14,15,27,28,29):
            lamp='broad' if i in (9,10,15,27) else 'grain'
        b.box((x,a-3.801,10.082),(6.74,.091,.079),lamp)
    b.commit('Jubilee Gardens, embankment lamps and parapet')

def pier(b):
    # Driven piles and canopy, steel bowstrings, fenders and ramps. The
    # floating landing sits forward of the two solid approach decks.
    b.box((0.,5.3,5.104),(72.,25.4,.63),'quay')
    for s in (-1.,1.):
        x=32.1*s
        b.box((x,-8.31,5.004),(2.21,4.17,.829),'quay')
        b.tube((x,-8.81,-2.),(x,-8.81,4.89),.546,'iron',12)
    for i in range(-5,6):
        x=6.5*i
        for y in (-6.71,3.4,12.24):
            b.tube((x,y,-2.1),(x,y,4.93),.537,'iron',12)
        if i<5:
            b.tube((x,-6.7,1.5),(x+6.5,-6.7,4.91),.133,'iron')
            b.tube((x,-6.7,4.91),(x+6.5,-6.7,1.5),.133,'iron')
    b.box((-.26,-4.07,6.84),(42.8,5.26,2.936),'casement')
    for i in range(-16,17):
        light=b.r.choice(('dim','grain','pane','lined','shaded','pane'))
        b.box((i*1.293,-6.76,6.674),(1.19,.163,1.873),light)
        b.box((i*1.293,-6.871,7.748),(1.11,.127,.09),b.r.choice(('low','grain','dark','gold')))
        if -6<=i<=7 or i in (-15,-14,11,12):
            b.box((i*1.293,-6.87,7.353),(1.064,.083,.378),
                  b.r.choice(('banklight','opalwhite','deck','grain','rose')))
    b.box((0.,-5.89,8.333),(44.,6.826,.345),'rail')
    # Two independent access bridges. Only the northern one extends beyond
    # the covered pier on the left.
    for s in (-1.,1.):
        a=V((s*35.18,15.62,6.13))
        z=V((s*11.66,-19.44,1.73))
        b.span(a,z,3.417,.271,'slate')
        v=Z.cross(z-a).normalized()
        for bank in (-1.,1.):
            offset=v*bank*1.62
            for h in (0.,1.44):
                b.tube(a+offset+h*Z,z+offset+h*Z,.123,'truss',10)
            for j in range(15):
                u=a.lerp(z,j/15)+offset
                w=a.lerp(z,(j+1)/15)+offset
                b.tube(u,w+Z*1.44,.061,'truss')
                b.tube(u+Z*1.44,w,.061,'truss')
                b.tube(u+Z*1.39,w+Z*1.39,.029,'grain')
    b.box((-23.,-20.,.662),(114.,10.41,1.72),'wet')
    b.box((-23.,-20.,1.61),(114.,10.12,.17),'iron')
    # The uncovered part of the floating landing carries warm boarding
    # lights, shielded above eye level. Their reflections share the real
    # changing water and the gold path beneath the lit legs of the Eye.
    for i,x in enumerate((-11.4,-7.8,-5.6,-1.6,.45,2.9,6.8,11.3)):
        p=V((x,-24.91,3.76+.062*sin(1.73*i)))
        length=(.88,1.23,1.16,1.55,1.75,1.11,1.31,.82)[i]
        b.tube((x,-24.91,1.64),p,.087,'iron',10)
        b.box(p,(length+.153,.32,.436),'iron')
        b.box(p-Y*.167,(length,.036,.266),
              ('rose','banklight','broad','pearl','opalwhite','banklight','deck','grain')[i])
        b.box(p+Z*.211-Y*.131,(length+.21,.481,.055),'rail')
        if i in (1,4,6):
            flood('Pontoon working light',p-Y*.214-Z*.026,p-Y*4.-Z*3.6,
                  {1:4.51,4:9.2,6:3.87}[i],'FFCD84',(.49,.191),79.)
    for i in range(-14,6):
        x=i*5.39
        b.box((x,-25.14,1.09),(.61,.53,1.46),'dark')
        if i%4==1:
            b.tube((x,-25.49,-2.746),(x,-25.49,6.49),.374,'iron',12)
            b.tube((x,-25.49,6.49),(x,-25.49,6.923),.395,'pier',12,.024)
        if i>=0:continue
        b.tube((x,-22.37,1.714),(x,-22.37,4.68),.095,'truss')
        for j in (-1.,1.):
            b.tube((x,-22.37,2.867),(x+1.44*j,-22.37,4.71),.107,'truss')
        for j in range(6):
            u=(x+(j-3.)*.897,-20.4,4.623+.385*sin(j*pi/6))
            v=(x+(j-2.)*.897,-20.4,4.623+.385*sin((j+1)*pi/6))
            b.span(u,v,6.408,.155,'pier')
        glass=b.r.choice(('dim','low','honey','blue'))
        canopy=b.r.choice(('dim','shaded','grain','tungsten'))
        if i in (-13,-12,-11,-6):
            if glass in ('blue','honey'): glass='work' if glass=='blue' else 'grille'
            canopy={-13:'opalwhite',-12:'quartz',-11:'gallery',-6:'broad'}[i]
        b.box((x,-20.85,3.06),(5.29,.36,2.29),glass)
        b.box((x,-23.52,4.469),(4.99,.153,.097),canopy)
        if i in (-13,-12,-11,-6):
            b.box((x,-23.67,4.225),(2.11,.164,.211),
                  {-13:'gallery',-12:'clearbulb',-11:'landing',-6:'oldlamp'}[i])
    for x,y in [(48.,-13.),(-94.,-25.81),(-164.,-19.1)]:
        b.tube((x,y,-2.),(x,y,3.31),.38,'iron')
        b.tube((x,y,3.31),(x,y,3.68),.179,'beacon')
        b.tube((x,y,3.68),(x,y,4.81),.09,'rail')
        b.tube((x,y,4.79),(x,y,5.14),.13,'pilot')
    for i in (-1,1):
        flood('Wheel landing',(i*24.,-8.,6.71),(i*15.74,-12.,3.95),15.54,
              'FFCA84',.437,102.)
        flood('Loading apron',(i*8.73,-.87,6.1),(i*16.,-4.,11.78),42.6,
              'FFCEA0',.7,68.)
    b.commit('Floating landing and station')

def glints(b):
    # The periodic fittings visible in both reference angles are separate
    # from the wash. Tiny apertures on the brackets, never painted hot tubes.
    # The fittings on the crown produce a few distinct points. Farther
    # round to the right the shields obscure more of the lamp than the
    # steel it lights. Leave the angular rim legible between the bright tips.
    levels=[]
    for i in range(64):
        a=i*tau/64.
        r=wheel.radial(a)
        centre=Z*70+r*58.72-Y*3.903
        b.tube(centre+Y*.32,centre-Y*.11,.144,'iron',10)
        b.tube(centre+Y*.28,centre+Y*.09+r*1.21,.055,'iron')
        zone=sin(a)-.69*cos(a)
        label='rimclear' if zone<-.25 else ('rimweak' if zone<.44 else 'rimdeep')
        if i in (1,5,20,32,40,47,54,58,61):
            label='rimbrass'
        elif i in (3,7,10,26,38,44,51,56,63):
            label='rimpearl'
        elif i in (13,18,24,29):
            label='rimweak'
        levels.append(label)
        b.tube(centre-Y*.11,centre-Y*.142,.113,label,12)
    b.commit('Small service fitting apertures')
    return levels

def cradles(b):
    # The two metre radius bearing fits inside six pixels. One small
    # shielded grazing source from the front shoe of each carrier catches
    # a shoulder. Its opposite edge, glazed middle and sky stay separate.
    values=[]
    for i in range(32):
        a=i*tau/32.
        r=wheel.radial(a)
        e=wheel.tangent(a)
        q=Z*70.+r*60.04-Y*3.958+e*1.49
        p=q+r*.448+Y*.122
        target=Z*70.+r*62.63-Y*1.35+e*1.886
        normal=(target-p).normalized()
        b.tube(q,p,.071,'iron',10)
        b.tube(p-.147*normal,p-.012*normal,.145,'dark',14)
        power=1.07+.155*cos(a*3.)+.118*sin(a*7.1)
        flood('Carrier grazing lamp',p,target,power,'FFE0B2',.191,49.)
        values.append(power)
    b.commit('Capsule light brackets')
    return dict(count=len(values),flux_W=values,aim='near bearing shoulder, inferred')

def build():
    verified()
    rec=eye()
    stage=st.group('Embankment datum',t.world(0,0,0),(0,0,t.ANGLE))
    b=Model(stage,palette(),146273)
    hall(b)
    offices(b)
    gardens(b)
    pier(b)
    rec['light']['service_apertures']=glints(b)
    rec['light']['cradles']=cradles(b)
    return dict(eye=rec,shore_meshes=b.record,
                references='wake07field eye-day and eye-night, 48fe6b and 377e5c for light distribution only.',
                treatment='166, 165 placements. Varied existing window, pier and arcade light and material response.',
                metres=True, camera_local=t.PUPIL,
                envelope={'Shell Centre':(-106.,218.,46.,31.8,25,3.71),
                          'County Hall':(141.7,38.9,205.2,28.2,38.61,56.89)},
                hall_xy=t.project(t.world(141.7,50.58,56.89)),
                tower_xy=t.project(t.world(-106.,218.,106.)),
                uncertainties=['No survey of the room, Embankment bearing, tide or current operation',
                    'Inferred extents and subdivisions, office occupancy, pier returns and tree cover',
                    'Coloured light outputs, beam mounting, small service apertures and stationary phase estimated',
                    'No geographic, safety, motion or photographic verdict'])
