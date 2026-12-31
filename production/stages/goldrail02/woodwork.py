"""Salt air and warm windows. Jambs, painted surfaces, glass, practical lights."""
import studio as st
from studio import *
from functools import lru_cache
from curtains import *
import os
WOOD='coated_pine';WALL='worn_plaster_wall';PEEL='distressed_painted_planks'
@lru_cache(None)
def finish(name,stock=WOOD,tint='5A2D22',vert=False,sc=.65,bright=1.5,wet=.2):
    # A local XYZ to UV projection. Corners and reveals retain the texture.
    m=pbr(name,tint,rough=.47,metal=.043 if stock!=WALL else .00,coat=wet)
    tree=m.node_tree;N=tree.nodes.new;L=tree.links.new
    p=tree.nodes['Principled BSDF']
    xyz=N('ShaderNodeTexCoord')
    map=N('ShaderNodeMapping')
    m['wrap']=1
    m['turn']=bool((vert and stock==WOOD) or (not vert and stock==PEEL))
    L(xyz.outputs['UV'],map.inputs[0])
    offset=random.Random(str(name))
    map.inputs['Location'].default_value=(offset.uniform(0,1),offset.uniform(0,1),offset.uniform(0,1))
    map.inputs['Rotation'].default_value=(0,0,0)
    map.inputs['Scale'].default_value=(sc,sc,sc)
    def sample(which):
        t=N('ShaderNodeTexImage')
        t.image=b.data.images.load(str(ROOT/'assets'/'material'/f'{stock}_{which}_2k.jpg'),check_existing=True)
        if which!='diff':t.image.colorspace_settings.name='Non-Color'
        t.projection='FLAT';t.interpolation='Linear'
        L(map.outputs[0],t.inputs[0])
        return t
    diff=sample('diff');norm=sample('nor_gl');rough=sample('rough')
    avg=N('ShaderNodeMixRGB');avg.blend_type='MULTIPLY';avg.inputs[0].default_value=1
    L(diff.outputs[0],avg.inputs[1])
    mul=tuple(c*bright for c in rgb(tint))+(1.,)
    avg.inputs[2].default_value=mul
    L(avg.outputs[0],p.inputs['Base Color'])
    n=N('ShaderNodeNormalMap');n.space='TANGENT';n.inputs['Strength'].default_value=.631 if stock!=WALL else .79
    n.uv_map='grain'
    L(norm.outputs[0],n.inputs['Color']);L(n.outputs[0],p.inputs['Normal'])
    r=N('ShaderNodeMath');r.operation='MULTIPLY_ADD';r.inputs[1].default_value=.773-wet*.76;r.inputs[2].default_value=.14
    L(rough.outputs[0],r.inputs[0]);L(r.outputs[0],p.inputs['Roughness'])
    p.inputs['Coat Roughness'].default_value=.16
    return m
def glass(name="Rained-on glazing",tint='C5D9E0',level=.113,rough=.038):
    # Thin pane with a wavy, polished exterior. A ray emerging from an
    # optically thin sheet continues parallel to its incoming direction.
    m=b.data.materials.new(name);m.use_nodes=True
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    g=N('ShaderNodeBsdfAnisotropic');g.inputs['Color'].default_value=ink(tint);g.inputs['Roughness'].default_value=rough
    pas=N('ShaderNodeBsdfTransparent');pas.inputs[0].default_value=ink('F1F4F8')
    tc=N('ShaderNodeTexCoord')
    rain=N('ShaderNodeTexNoise');rain.inputs['Scale'].default_value=7.1;rain.inputs['Detail'].default_value=3;rain.inputs['Roughness'].default_value=.571
    L(tc.outputs['Object'],rain.inputs[0])
    n=N('ShaderNodeBump');n.inputs['Strength'].default_value=.092;n.inputs['Distance'].default_value=.0021
    L(rain.outputs[0],n.inputs['Height']);L(n.outputs[0],g.inputs['Normal'])
    f=N('ShaderNodeFresnel');f.inputs[0].default_value=1.515
    add=N('ShaderNodeMath');add.operation='ADD';add.inputs[1].default_value=level
    L(f.outputs[0],add.inputs[0])
    mx=N('ShaderNodeMixShader');L(add.outputs[0],mx.inputs[0]);L(pas.outputs[0],mx.inputs[1]);L(g.outputs[0],mx.inputs[2])
    L(mx.outputs[0],tr.nodes['Material Output'].inputs[0])
    return m
def setgrade(exposure=0,look='AgX - Medium High Contrast'):
    st.S.view_settings.view_transform='AgX'
    st.S.view_settings.look=look
    st.S.view_settings.exposure=exposure
    st.S.cycles.sample_clamp_indirect=8.1
    st.S.cycles.max_bounces=6;st.S.cycles.diffuse_bounces=2;st.S.cycles.glossy_bounces=3
def reflection(parent=None,y=-8,z=-.391,size=24,seed=713,gain=1):
    # The reflection and its degree of blur come from the same ray as the glass.
    r=random.Random(seed)
    g=group('Street behind us',(0,y,z),parent=parent)
    stripe,tex,em=still('Opposite side','assets/bay.png',gain*1.498)
    s=panel('Across the water',(0,.0,.2),size,size*.5625,stripe,g)
    s.visible_camera=False;s.visible_shadow=False;s.visible_diffuse=False
    colors=['FFC08B','FF6622','B8D9FF','FFDA9B','DFE7FF','FFD369','EE7049','FFE8AC','FFFAEE','FF6E24']
    mats=[]
    for i,hue in enumerate(colors):
        m=emission('Opposite bulbs',hue,r.uniform(1.3,10.3)*gain)[0]
        if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
        mats.append(m)
    for i in range(99):
        x=r.uniform(-.381,.381)*size
        y=r.uniform(.02,.04)*size
        z=r.uniform(-.218,.173)*size if i>29 else (-.023+.023*sin(.68*x)+r.uniform(-.016,.016))*size
        w=r.uniform(.00056,.0036)*size
        o=disk('Street lamp across',(x,y,z),w,mats[r.randrange(len(mats))],g,(pi/2,0,0),n=12)
        o.visible_camera=False;o.visible_shadow=False;o.visible_diffuse=False
    return g
def lampline(start,end,drop,n,parent=None,seed=970,lit=1,bulb=.0081,tone=None,hang=.04,arc=.0,wild=1,lead=.0):
    cord=pbr('Braided wire','291E19',.521,.18,bump=(509,.152,.00023))
    copper=pbr('Patinated copper','825338',.36,.611)
    r=random.Random(seed)
    def spot(u):return V(start).lerp(V(end),u)+V((0,-4*u*(1-u)*arc,-4*u*(1-u)*drop+wild*.004*sin(48*u+.7)))
    g=group('Treasured light string',parent=parent)
    line('Double twist',[spot(k/62) for k in range(63)],min(.004,bulb*.179),cord,g,res=2)
    colors=tone if tone else ('FFAE55','FFF2C6','FF9229','FFD677','FF9A45','FFE0A3')
    filaments=[emission('Warm filament',c,lit*r.uniform(2.59,13.55)) for c in colors]
    for m,e1 in filaments:
        if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    for j in range(n):
        u=(j+r.uniform(.28,.78))/n
        p=spot(u);x=hang*wild*r.uniform(-.15,.15);y=wild*hang*r.uniform(-.33,.18);z=-hang*r.uniform(.38,1.366)
        sh=group('Socket',p,(r.uniform(-.45,.37)*wild,r.uniform(-.94,.35)*wild,r.uniform(-3,3)),g)
        mat,energy=r.choice(filaments)
        line('Lead',[(0,0,0),(x,y,z)],bulb*.14,cord,sh,res=1)
        cylinder('Fitting',(x,y,z),bulb*.59,bulb*1.447,copper,sh,n=11,rounding=0)
        o=sphere('Bulb',(x,y,z-bulb*1.42),bulb*r.uniform(.68,1.124),mat,sh,scale=(.799,.799,1.47),n=7)
        if j%3==1 and lit>.001 and bulb>.006:
            point('Tiny pool of light',(x,y,z-bulb*1.68),bulb*lit*2.741,r.choice(colors),bulb*2.9,sh)
    return g
def reveal(pos,w,h,parent,style='blue',height=.31):
    pt=group('Recessed sash',pos,parent=parent)
    palette={'blue':('4A857F','386C67','F7D6A5'), 'rose':('83372E','693423','FDE1AC'), 'oak':('D49D73','8A5D46','EAD3B2'),'slate':('596A79','556376','DBC085')}
    c,d,stone=palette[style]
    vx=finish('Longitudinal paint',PEEL,c,True,.288,2.65,.162)
    hx=finish('Stretcher paint',PEEL,d,False,.312,2.12,.181)
    umber=finish('Dripstone',WALL,stone,False,.68,2.31,.013)
    spl=finish('Lower edge',WOOD,'713E2B',False,.26,2.1,.27)
    brass=pbr('Oxidised latch','AD7853',.34,.636,bump=(344,.185,.00027),noise=(28,'2A1610','EDB285'),coat=.26)
    dark=pbr('Gasket','190F0C',.87)
    for s in (-1,1):
        for r,Y,q,z,m in [(.112,.036,.223,.10,umber),(.062,-.073,.048,.047,umber),(.035,-.095,.043,.011,umber),(.021,.058,.088,-.017,dark),(.041,.031,.077,-.027,vx),(.013,.011,.038,-.053,vx),(.01,.022,.017,-.064,hx)]:
            block('Surround return',(s*(w*.5+z),Y,0),(r,q,h+.148),m,.0037,pt)
        for k in [-.32,.32]:
            block('Sash hinge',(s*(w*.5-.016),-.013,h*k),(.045,.019,.078),brass,.004,pt)
            cylinder('Hinge pin',(s*(w*.5-.029),-.025,h*k),.008,.107,brass,pt,n=20)
            for z1 in [-.026,.026]:
                sphere('Screw',(s*(w*.5-.002),-.023,h*k+z1),.0045,brass,pt,(1,.6,1),8)
        for r,Y,q,z,m in [(.095,.071,.218,.099,umber),(.064,-.056,.18,.089,umber),(.028,-.092,.169,.051,umber),(.085,.041,.127,.005,vx),(.02,.042,.066,-.041,hx)]:
            block('Cross trim',(0,Y,s*(h*.5+z)),(w+.23,q,r),m,.00437,pt)
    for id,(r,Y,q,z,m) in enumerate([(.046,-.038,.327,-.04,spl),(.036,-.153,.313,-.087,hx),(.069,-.182,.336,-.128,umber),(.033,-.118,.252,-.189,umber)]):
        block('Sill',(0,Y,-h*.5+z),(w+.33-id*.012,q,r),m,.0047,pt)
    if height>0:
        for r,Y,q,z,m in [(.046,.027,.064,0,vx),(.022,.006,.047,.032,hx),(.011,.032,.04,-.028,hx)]:
            block('Transom',(0,Y,h/2-height+z),(w,q,r),m,.0026,pt)
    block('Latch plate',(0,-.021,-h/2+.017),(.096,.02,.025),brass,.0033,pt)
    panel('Pane',(0,.073,0),w,h,glass(level=.133,rough=.027),pt)
    return pt
def wall(g,x,z,w,h,tone='BF7650',depth=.17):
    m=finish('Pigmented lime plaster'+tone,WALL,tone,True,.312,2.48,.017)
    return block('Wall',(x,.0,z),(w,depth,h),m,.00322,g)
def shell(g,x,z,w,h,tone='BF7650',Width=5.56,Height=5.57):
    for side in (-1,1):
        wall(g,x+side*(w+Width)*.25,z,(Width-w)*.5,Height,tone)
        wall(g,x,z+side*(h+Height)*.25,w,(Height-h)*.5,tone)
def streetlight(g=None):
    sky('7996D5',.036)
    area('Blue clouds',(-1.45,-2.83,2.689),(0,0,0),49,'73A7E7',(3.11,2.08),g)
    area('Sodium vapour',(.851,-1.891,-1.384),(.31,.04,-.361),7.25,'FF802F',(.577,.49),g)
    area('From the left',(-1.79,-.86,.37),(-.45,.023,.114),3.71,'FFB066',(.463,1.129),g)
    area('Cold street',(.97,-1.4,.41),(.55,.15,.06),3.04,'6894CB',(.138,.84),g)
    for obj in b.data.objects:
        if obj.type=='LIGHT' and obj.location.y<0 and obj.name.startswith(('Blue','Sodium','From the','Cold')):
            obj.data.specular_factor=.0
            if hasattr(obj,'visible_glossy'):obj.visible_glossy=False
    reflection(g,y=-8.2,z=2.54,size=14,seed=853,gain=1.61)

