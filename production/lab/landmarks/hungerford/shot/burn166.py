"""Warm side of the view. Timber04 sections, running gear and real lamp circuit."""
from guard99 import GPU, verified, sha
from pathlib import Path
from math import sin,cos,pi,tau,radians
import random
import numpy as np
import bpy
import studio as st
import rigsix as sockets
import timber04 as joinery
from mathutils import Vector as V
import taking165 as t
import surface

def counter():
    # Suspend just the lamps used by at least one digit. The type files
    # address a physical switch. No masks are mapped onto the scene.
    banks={k:Path('post/type/%d.npy'%k) for k in (5,6)}
    drawings={k:np.load(p,allow_pickle=False)[:,:,0] for k,p in banks.items()}
    bus=st.group('Fixed feed | two core clamp')
    g=st.group('Two wire lamp net',t.CENTRE,(-.026,.008,.097),bus)
    rng=random.Random(1735)
    pitch=.00676
    cells=[]; strips={}; rows={}
    wardrobe=[('FFFAEE',1.17),('FFEBD2',.91),('FFF4E4',1.33),('FFF2DB',1.68),
              ('FFD4A3',.72),('FFF3D8',1.24),('FFE4CF',1.07),('FFF7E8',1.41)]
    outfits={k:[st.emission('Inside opal | %d/%02d'%(k,i),hue,power)[0]
               for i,(hue,power) in enumerate(wardrobe)] for k in (5,6)}
    powered={5:0,6:0}
    for i in range(-7,8):
        shim=rng.uniform(-.056,.054)
        bow=rng.uniform(-.15,.12)
        for j in range(11,-12,-1):
            p=((i+.089*sin(.19*j+.383*i)+.008*j)*pitch,
               -.00145+bow*pitch*(1.-(j/11.)**2)+j*.000047,
               (j+shim+.109*(i/8.)**2)*pitch)
            aperture=rng.uniform(.366,.387)*pitch
            c=sockets.Cell(V(p),aperture)
            for k,key in [(5,'five'),(6,'six')]:
                if drawings[k][round(179-j*4.18),round(320+i*4.18)]>.435:
                    setattr(c,key,rng.choice(outfits[k]))
                    powered[k]+=1
            if c.five is not None or c.six is not None:
                cells.append(c)
                strips.setdefault(i,[]).append(c)
                rows.setdefault(j,[]).append((i,c))
    if powered!={5:156,6:169}:
        raise RuntimeError(('Unexpected switch pattern from 147',powered))
    # The rig uses one network and identical material slots in both states.
    # Keep a single physical assembly in the scene at the switch.
    carriers=[]
    for k in (5,6):
        ob=st.mesh('Live bank | %d'%k,[(0,0,0),(.001,0,0),(0,0,.001)],[(0,1,2)],
                   outfits[k],parent=g)
        carriers.append(ob)
    net=sockets._sockets(g,cells,carriers)
    net.name=f'{len(cells)} closed opal sockets'
    # A slender top spreader takes the load. Paired conductors terminate at
    # the last occupied socket in each column. No bottom rail or side frame.
    brass=st.pbr('Oxidised brass spreader','836746',.33,.73)
    cord=st.pbr('Copper in silk braid','5D493B',.532,.117,sheen=.074)
    thread=st.pbr('Cross thread','483726',.54,.06)
    z=max(c.center.z+1.15*c.radius for c in cells)+.00102
    ends=[V((col[0].center.x,.00026,z)) for col in strips.values()]
    st.line('Spreader',ends,.00062,brass,g,res=4)
    def rear(c):
        return c.center+V((0.,.00121,0.))
    for top,col in zip(ends,strips.values()):
        for offset in (-.00026,.00026):
            path=[top]+[rear(c)+V((offset,0.,0.)) for c in col]
            st.line('Insulated flex',path,.000149,cord,g,res=2)
    for row in rows.values():
        for (i,c),(k,d) in zip(row,row[1:]):
            if k==i+1:
                st.line('Rear cross tie',[rear(c),rear(d)],.00013,thread,g,res=1)
    bpy.context.view_layer.update()
    anchors=[]
    for sign in (-1,1):
        q=V((sign*.023,.00026,z))
        st.cylinder('Rolled crimp',q,.00104,.00224,brass,g,n=18,rounding=.00014)
        p=g.matrix_world@q
        anchor=V((p.x+sign*.015,p.y+.002,t.LINTEL-.0038))
        st.line('Fine braided supply',[p,anchor],.000539,cord,res=3)
        st.cylinder('Ceiling cleat',anchor,.0069,.0078,brass,n=24,rounding=.00047)
        anchors.append(tuple(anchor))

    def latch(j):
        for k,ob in zip((5,6),carriers):
            ob.hide_render=(k != (6 if j<144 else 5))
    latch(120)
    return latch,dict(type='opal net, two feeds, no backing', cells=len(cells),
                      powered=powered,diagrams={k:sha(p) for k,p in banks.items()},
                      pitch_m=pitch, sockets=sha(sockets.__file__),
                      flex_direction='from spreader through occupied sockets',
                      columns=len(strips),anchors_m=anchors,
                      front_y_m=min((g.matrix_basis@c.center).y for c in cells),
                      back_y_m=max((g.matrix_basis@c.center).y for c in cells)+.0014)

def fog_amount(j):
    # A quick exhalation on calling Six, then its damp patch begins to thin.
    return (.47*st.e(j,122.5,130.4)+.23*st.e(j,127.1,139.9))*(1.-.37*st.e(j,141.7,171.4))

# Offset from the closing edge, and height on the sliding light, in metres.
BREATH=(-.157,1.916)

def damp_surface(pane, material, leaf):
    # Object coordinates in metres stay pinned to the operating light at all
    # shutter samples. Only the inside face wets. The volume remains 4 mm.
    tree=material.node_tree
    N,L=tree.nodes.new,tree.links.new
    out=tree.nodes['Material Output']
    clear=out.inputs['Surface'].links[0].from_node
    uv=N('ShaderNodeTexCoord')
    uv.object=leaf
    obj=uv.outputs['Object']
    def op(kind,a,b=0.):
        n=N('ShaderNodeMath'); n.operation=kind
        for i,q in enumerate((a,b)):
            if isinstance(q,(int,float)): n.inputs[i].default_value=q
            else: L(q,n.inputs[i])
        return n.outputs[0]
    def offset(v,delta):
        a=N('ShaderNodeVectorMath'); a.operation='SUBTRACT'
        L(v,a.inputs[0]); a.inputs[1].default_value=delta
        return a.outputs[0]
    def scale(v,factors):
        a=N('ShaderNodeVectorMath'); a.operation='MULTIPLY'
        L(v,a.inputs[0]); a.inputs[1].default_value=factors
        return a.outputs[0]
    def noise(v,f,d):
        a=N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=f
        a.inputs['Detail'].default_value=d
        L(v,a.inputs[0])
        return a.outputs['Fac']
    def lobe(x,z,wide,high):
        d=offset(obj,(t.RIGHT_X+x,0.,z))
        v=scale(d,(1./wide,0.,1./high))
        n=N('ShaderNodeVectorMath'); n.operation='DOT_PRODUCT'
        L(v,n.inputs[0]); L(v,n.inputs[1])
        return op('POWER',.36787944,n.outputs['Value'])
    mass=lobe(*BREATH,.087,.062)
    trail=lobe(BREATH[0]-.043,BREATH[1]+.046,.082,.052)
    crown=lobe(BREATH[0]+.018,BREATH[1]+.07,.048,.039)
    density=op('ADD',mass,op('ADD',op('MULTIPLY',trail,.47),op('MULTIPLY',crown,.22)))
    # Windward cold glass is streaked. The edge resolves into smaller beads,
    # with a warmer dense core only where the exhaled moisture reaches it.
    whirl=noise(scale(obj,(1.11,.1,.875)),29.,4.34)
    drips=noise(scale(obj,(1.,1.,.213)),313.,3.3)
    beads=noise(obj,935.,2.31)
    stain=op('ADD',op('MULTIPLY',whirl,.71),op('MULTIPLY',drips,.29))
    breakup=op('MAXIMUM',0.,op('ADD',.114,op('MULTIPLY',stain,1.82)))
    humidity=N('ShaderNodeValue').outputs[0]
    deposit=op('MULTIPLY',op('MULTIPLY',humidity,breakup),density)
    irregular=op('MULTIPLY',deposit,op('ADD',.32,op('MULTIPLY',beads,1.29)))
    film=op('MINIMUM',1.,op('MAXIMUM',0.,op('SUBTRACT',irregular,.022)))
    geom=N('ShaderNodeNewGeometry')
    split=N('ShaderNodeSeparateXYZ')
    L(obj,split.inputs[0])
    facing=op('MULTIPLY',op('SUBTRACT',1.,geom.outputs['Backfacing']),
              op('LESS_THAN',split.outputs['Y'],.0002))
    wet=op('MULTIPLY',film,facing)
    rough=clear.inputs['Roughness']
    old=rough.links[0].from_socket
    L(op('ADD',old,op('MULTIPLY',wet,.264)),rough)
    # Return a modest portion diffusely through the microdroplets. The
    # remaining paths still refract through the roughened float interface.
    veil=N('ShaderNodeBsdfDiffuse'); veil.inputs['Color'].default_value=st.ink('BED6ED')
    veil.inputs['Roughness'].default_value=.51
    mx=N('ShaderNodeMixShader')
    L(op('MULTIPLY',wet,.125),mx.inputs[0])
    L(clear.outputs[0],mx.inputs[1]); L(veil.outputs[0],mx.inputs[2])
    L(mx.outputs[0],out.inputs['Surface'])
    return humidity



from ashburn166 import oak,metal,linen,glancing
def pull(leaf):
    # Profiles of strike.pull, mapped to the running leaf's own axes.
    # At the end of the grip the strike continues well below the field.
    plate=metal('Worn bronze',0)
    dark=st.pbr('Screw recess','261D1A',.38,.21)
    bevel=metal('Bright cut',1)
    grip=metal('Old brass return',2)
    sleeve=st.pbr('Lock shaft','443631',.463,.55)
    x=.783
    hi,lo=t.HANDLE[2],1.224
    for h in (hi,lo):
        st.block('Recessed ash striker',(x,-.049,h),(.057,.048,.146),dark,.0036,leaf)
        st.block('Mortise',(x,-.071,h),(.052,.012,.141),plate,.0043,leaf)
        for s in (-1.,1.):
            z=h+s*.0521
            st.cylinder('Cup',(x,-.077,z),.0062,.0023,dark,leaf,(pi/2,0,0),28)
            st.cylinder('Brass slot',(x,-.078,z),.00457,.0028,bevel,leaf,(pi/2,0,0),28)
            st.block('Slotted fastener',(x,-.07965,z),(.0088,.00087,.0015),dark,
                     .00015,leaf,(0.,.331+.568*s,0.))
        for y,r,w,m in [(-.078,.021,.006,dark),(-.082,.019,.004,bevel),
                (-.087,.0163,.007,sleeve),(-.092,.0145,.0047,bevel),(-.096,.013,.004,dark)]:
            st.cylinder('Spindle',(x,y,h),r,w,m,leaf,(pi/2,0,0),52,.0005)
    rr=.038;far=-.145;stem=far+rr
    profile=[(x,-.093,hi)]
    for q in np.linspace(0.,pi/2,29):
        profile.append((x,stem-rr*sin(q),hi-rr*(1.-cos(q))))
    for q in np.linspace(0.,pi/2,29):
        profile.append((x,stem-rr*cos(q),lo+rr*(1.-sin(q))))
    profile.append((x,-.093,lo))
    st.line('Returned pull',profile,.0124,grip,leaf,res=6)
    for h in (hi-.043,lo+.043):
        st.cylinder('Ferrule',(x,far,h),.01279,.00233,sleeve,leaf,n=40)
    st.block('Weathered tongue',(.787,-.028,1.84),(.028,.007,1.434),oak(True,False,True),.00078,leaf)
    st.block('Tarnished lip',(.803,-.0315,1.845),(.0039,.0044,1.43),grip,.00051,leaf)
    st.block('Bronze rake',(.764,-.0276,1.84),(.0061,.004,1.46),sleeve,.00061,leaf)
    for z in (1.41,2.126):
        st.block('Strike strap',(.786,-.033,z),(.041,.01,.073),plate,.00138,leaf)
        st.cylinder('Keeper pin',(.786,-.0386,z),.0041,.0023,bevel,leaf,(pi/2,0,0),28)

def build_window(control):
    # World space matches the first position of hung02. The original camera
    # drift is held out. The post divides two physically perpendicular panes.
    bay=st.group('Diagonal bay',t.room(0.,0.,0.),(0.,0.,t.BAY_ANGLE))
    frame=st.group('Box bay',(.029,.002,0.),parent=bay)
    leaf=st.group('Horizontal oak leaf',t.LEAF,parent=bay)
    grain=oak(True)
    stain=oak(True,True)
    head=oak(False)
    bead=oak(True,False,True)
    bed=st.pbr('Bedding compound','2D2925',.741)
    putty=st.pbr('Old exterior putty','857B6F',.609,bump=(382.,.38,.00018))
    leather=st.pbr('Sweep seal','221F1F',.61,.098)
    iron=st.pbr('Catch shadow','52493F',.312,.52)
    brass=st.pbr('Brass bead','AA8458',.278,.721)
    # Exact corner and reveal stock sizes, with a separate outside rebate.
    # Neither the camera nor any edge is fitted anew after Six.
    for m,x,y,w,d in [
            (grain,-.036,.874,.072,.115),(stain,-.056,.841,.031,.071),
            (grain,-.039,.798,.064,.035),(bead,-.011,.844,.021,.091),
            (leather,.016,.848,.014,.053),(iron,-.073,.794,.009,.013),
            (stain,-.03,-.049,.181,.102),(stain,.013,.016,.047,.032),
            (grain,-.037,-.019,.054,.082),(stain,-.033,-.129,.251,.116),
            (leather,-.019,.023,.05,.011)]:
        st.block('Corner rebate',(x,y,1.779),(w,d,1.934),m,.00149,frame)
    for m,p,dims in [(stain,(-.751,.824,1.011),(1.43,.169,.131)),
            (head,(-.751,.853,2.632),(1.43,.135,.127)),
            (head,(.019,.462,2.628),(.135,1.049,.132)),
            (head,(.019,.423,1.043),(.181,1.052,.229)),
            (grain,(-1.343,.874,1.683),(.094,.109,1.925)),
            (grain,(-1.413,.864,1.645),(.043,.113,1.891)),
            (stain,(-1.441,.822,1.679),(.013,.036,1.794)),
            (stain,(-.805,.965,1.83),(.035,.072,1.571)),
            (grain,(-.72,.963,1.83),(.064,.076,1.571)),
            (brass,(-.801,.971,1.83),(.005,.027,1.568)),
            (grain,(.012,.032,1.83),(.094,.092,1.641)),
            (brass,(-.037,.064,1.83),(.005,.009,1.548))]:
        st.block('Deep reveal',p,dims,m,.00117,frame)
    # The large fixed return looks directly over the water. Its adjacent
    # operating pane is to camera left, so no opaque stile crosses the count.
    view=joinery._float()
    nt=view.node_tree
    rough=next(n for n in nt.nodes if n.type=='BSDF_GLASS').inputs['Roughness']
    factor=nt.nodes.new('ShaderNodeMath'); factor.operation='MULTIPLY'; factor.inputs[1].default_value=.30
    nt.links.new(rough.links[0].from_socket,factor.inputs[0])
    nt.links.new(factor.outputs[0],rough)
    st.block('Standing light | over the water',(.044,.405,1.812),(.004,.813,1.561),
             view,.00019,bay)
    st.block('Rear pocket light',(-1.101,.962,1.836),(.626,.004,1.532),
             joinery._float(),.00019,bay)
    for z in (1.064,2.592):
        st.block('Bronze track',(-.705,.854,z),(1.305,.085,.01),brass,.00093,bay)
        st.block('Parting bead',(-.705,.891,z),(1.305,.012,.046),bead,.00083,bay)
    st.block('Soft end stop',(-.045,.852,1.83),(.008,.045,1.498),leather,.00037,bay)
    m={'v':grain,'h':head,'glass':joinery._float(),'trim':bead,'bed':bed,'putty':putty}
    joinery.CUT=1124.
    save=set(bpy.data.objects)
    active=joinery._leaf('Running',0.,t.RIGHT_X*1000.,68.,67.,-25.,2566.,m)
    for ob in set(bpy.data.objects)-save:ob.parent=leaf
    st.block('Deep bottom rail',(.40625,-.003,1.088),(.8125,.044,.072),head,.00073,leaf)
    st.block('Shaped upper rebate',(.40625,-.005,2.517),(.692,.037,.017),bead,.00061,leaf)
    st.block('Inner seal',(.740,-.008,1.835),(.012,.019,1.478),leather,.00043,leaf)
    st.block('Outer reveal',(.772,.021,1.835),(.043,.005,1.458),iron,.00037,leaf)
    for x in (.085,.723):
        st.cylinder('Runner',(x,-.003,1.063),.0103,.011,brass,leaf,(pi/2,0,0),24,.00035)
    pull(leaf)
    pane=bpy.data.objects[active['object']]
    humidity=damp_surface(pane,m['glass'],leaf)
    st.moving(leaf)
    @st.tick
    def slide(j):
        leaf.location.x=t.LEAF[0]-t.travel(j,control)
    def moisten(j):
        humidity.default_value=fog_amount(j) if control!='dry' else 0.
        pos=t.point(j,control,(t.RIGHT_X+BREATH[0],0.,BREATH[1]))
        return dict(moisture=humidity.default_value,damp_centre_xy=t.project(pos),
                    damp_centre_world=tuple(pos),exposed_width_m=t.travel(j,control),
                    pane='moving left return',open_at_right=True)
    return moisten,dict(source=sha(joinery.__file__),active=active,
                        standing='4 mm fixed, perpendicular to moving return',
                        glass_thickness_m=.004,global_frame_origin=tuple(bay.location),
                        leaf_closed_m=t.LEAF,leaf_plane_in_bay=t.LEAF[1],
                        anchor_z_m=t.LINTEL,track_bottom_m=1.064,
                        left_stop_m=-1.32,rig_reference='hung02, leftbay and strike')

def drape(control):
    # The loose return at the far right catches the same draught. Its
    # leading welt continues moving through the cut just as in hung02.
    # Keep the room-side mounted top fixed throughout the shutter.
    nx,ny=71,65
    u,v=np.meshgrid(np.linspace(0.,1.,nx),np.linspace(0.,1.,ny))
    z=.823-1.55*v
    def sheet(j):
        d=t.draft(j,control)
        pressure=np.clip((.823-z)/(.823-.0583),0.,1.35)**.792
        wave=u*.29*np.sin(3.42*v+.137*j+5.*u)
        sag=d*pressure*(1.+wave)
        angle=8.1*pi*u+.41*u*v*d*np.sin(4.93*v-.15*j)+u*.31*sag
        x=.3202+.421*u-t.DRAPE_TRAVEL*sag+.0051*np.sin(angle)
        y=.436+.037*np.sin(angle)+.012*(1.-np.cos(angle))+.012*u*sag
        h=z+.0045*(1.-np.cos(angle))*v+.009*sag*u
        return np.stack((x,y,h),axis=-1)
    material=linen(False)
    facing=linen(True)
    obj=surface.stage('Hem following the opening',sheet,sheet(120.),[material,facing],
             surface.grid(ny,nx),np.stack((u,v),axis=-1).reshape(-1,2).tolist(),True,steps=3)
    a,i=np.mgrid[:ny-1,:nx-1]
    obj.data.polygons.foreach_set('material_index',
            np.where((i==0)|(i==2)|(i==3),1,0).ravel().astype('i'))
    st.cylinder('Curtain pole',(.535,.436,.82),.009,.478,
                st.pbr('Rod','49362A',.401,.51),rot=(0.,pi/2,0.),n=20)

def winter_room(control):
    # All returns are rendered from the room. There are no rectangular
    # light panels in the set. The fixed lamps sit beyond the two fields.
    bay=bpy.data.objects['Diagonal bay']
    ceiling=st.pbr('Shadow over table','3D3631',.769,noise=(2.37,'281F1A','665647'))
    wall=st.pbr('Lime plaster in shadow','463D37',.78,noise=(8.,'352921','574E43'))
    rail=oak(False,True)
    st.block('Panelled ceiling',(-.98,.191,2.693),(3.36,2.388,.127),ceiling,.0017,bay)
    st.block('Floor',(-1.2,-.41,.086),(3.44,4.31,.158),rail,.009,bay)
    st.block('Behind us',(-1.11,-1.72,1.41),(4.12,.14,3.62),wall,.0025,bay)
    st.block('Inside wall',(-1.896,-.983,1.71),(.188,4.376,3.339),wall,.003,bay)
    for i in range(9):
        st.block('Recessed door moulding',(-.16-.28*i,-1.63,1.326),
                 (.047,.047,2.576),rail,.0033,bay)
    # Power cord and irregular, hooded festoons sit in front of the return
    # rather than forming a row of unsupported points in its reflection.
    flex=st.pbr('Threaded dark flex','382C26',.588,.16)
    cup=st.pbr('Lamp cap','674D36',.347,.58)
    lit=[st.pbr('Small opal glass',hue,.284,.043,coat=.12,glow=power)
        for hue,power in [('FFDBA8',.52),('FFD18B',.42),('FFE2BA',.736),('FFB671',.37)]]
    def twist(u):
        return .85*V((-.746+.526*u,.917+.116*u,.452+.011*u-.077*sin(pi*u)+.005*sin(5*pi*u)))
    st.line('Low festoon',[twist(k/84.) for k in range(85)],.00136,flex,res=3)
    for u in (0.,1.):
        a=twist(u)
        st.line('Cotton leader',[a,V((a.x,a.y,t.LINTEL))],.00096,flex,res=2)
    for k,u in enumerate((.087,.201,.315,.468,.617,.793,.949)):
        a=twist(u)
        c=a+V((.009*cos(1.81*k),.004*sin(2.41*k),-.013-.019*cos(k*1.482)**2))
        st.line('Flex to socket',[a,c],.00139,flex,res=2)
        st.cylinder('Slim copper holder',c,.00428,.0096,cup,n=24,rounding=.00049)
        st.lathe('Light in the socket',c-V((0.,0.,.0096)),
                 [(0.,-.006),(.0044,-.0056),(.0056,-.001),(.005,.003),
                  (.0032,.0053),(0.,.0055)],lit[(3*k+1)%4],n=24,
                 rot=(0.,.231*sin(k*1.41),.17*cos(k*.691)))
        st.disk('Dark back of the fitting',c+V((0.,.0058,-.008)),
                .00565,cup,rot=(pi/2,0.,0.),n=20)
    # A low warm light rakes the brass. Soft cooler ambient enters from the
    # return overhead. Small spherical sources stay outside the specular
    # cones of both windows and leave their real reflections on the pull.
    for label,loc,flux,hue,r in [
        ('Lamp below the ledge',(-.514,.366,1.158),1.143,'FFE7CB',.079),
        ('Table across the bay',(-1.367,.396,1.109),1.067,'FFD5A9',.097),
        ('Shade over the door',(-.47,-.56,2.54),.757,'F6CD9B',.116),
        ('Window eaves',(.578,1.178,3.235),2.687,'98BCF8',.164),
        ('Worn edge on the pull',(-.346,.439,2.536),.449,'FFDFBB',.041),
        ('Shaded lamp beside the catch',(-.478,.425,1.842),.426,'FFE6CB',.164)]:
        fill=st.point(label,t.room(*loc),flux,hue,r)
        # The room's real bulbs are in the set. Keep artificial fill cards out of glass.
        fill.visible_glossy=False
        fill.visible_transmission=False
        fill.visible_camera=False
    graze=st.area('Soft light along the moving hem',(.388,.262,.241),(.25,.437,.059),.062,'FFF2D8',(.063,.34))
    graze.visible_glossy=False
    graze.visible_camera=False
    drape(control)
    glancing()
