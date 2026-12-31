"""Paired camera-ray textures. Existing geometry, bounce and light paths stay put."""
from plan import P, HERE, verified, require, gate
verified()
import bpy
import numpy as np
import OpenImageIO as oi
from functools import lru_cache
from math import pi

switches = []
materials = []
stocks = {}
# Map identities from the earlier verified Modal receipt, before decoding.
locked = {
    "blue_plaster_weathered_disp_2k.jpg": "089dd72d84745a6375e965c32d4ddf34e80718e828b601663f7524e65aef77bc",
    "red_plaster_weathered_disp_2k.jpg": "631fc8d11ee65741d6e69a77c59a99bf0ce3f243dcc4e0505656552e0ed7f122",
    "red_plaster_weathered_nor_gl_2k.jpg": "d9c187c76bef912c92fe07176b058e16f9755ed45ebb3894ee388a23e3f2b234",
    "blue_plaster_weathered_nor_gl_2k.jpg": "3865f6257ca1b74ad0a83e5e3be6a20d135003fa93abad5e7a730270a1f835cf",
    "red_plaster_weathered_diff_2k.jpg": "2868cf4e90ad9fde121a3696aedca294dccb916fb253fe7cfdf5c199639a7730",
    "blue_plaster_weathered_rough_2k.jpg": "7a126bd5b8edb2d8ef3f053cbb184bc924c9f2b208a2e6dd31d9faa4870c65f2",
    "blue_plaster_weathered_diff_2k.jpg": "eed0bd3b1484730adb8e79ee767ba9119beeb14ea80d348e4f4ac35e0c530ed9",
    "old_sandstone_02_diff_2k.jpg": "6cb1d16af8cbcfccc72e1466e3f288f1e74a8befb1281460b8520ab754becb0a",
    "red_plaster_weathered_rough_2k.jpg": "2f499ab94b2fddb4dc8e26e2715c3d758fbe63110c5b838d94d14c66d502b927",
    "plastered_wall_04_nor_gl_2k.png": "c0ec103c836fa4ee0a70857f7ca3243fbab5401e7bd3ef4816c5f594eb0c1261",
    "plastered_wall_04_disp_2k.png": "62bcb57812b65b13060d52aca30e46b156f93812c41bd03df38072e4b4030a20",
    "plastered_wall_04_rough_2k.png": "4b3fb74e355b7dc03cea7d18b00ccaf75203e8f1667b5e01a8e774f8b929d42e",
    "plastered_wall_04_diff_2k.jpg": "aaf0e693291d51d13531480625a942f950fed23f6b1d1008ee0e91f2a23a7b1e",
    "coated_pine_nor_gl_2k.jpg": "ff84c4c858c54074eba887aaf2213a1f57c0e34ec3548693792dbd0b7a3f3f6b",
    "coated_pine_diff_2k.jpg": "377fa07523a1d2a52fb4a3b099eba0e81a6167038210cdd9791c07a0f1d39497",
    "coated_pine_rough_2k.jpg": "d007a8bc135aa4787d8d508b2425577a0422d22b6e09020607c77b4854c2c6fe",
    "cotton_jersey_disp_2k.png": "817cca5cda0ad26dd7b17c1e204d05ec6486b50bcaac0a11d954b0c19977957b",
    "cotton_jersey_rough_2k.png": "cdb70e71b0b0eab3792d98a862cf38ae5f5ac272bc102ceab0c29fd877195b91",
    "cotton_jersey_diff_2k.jpg": "ddaedb1e9d7d903eac532f7f8722fbb397a9efb0da82801b97002bada416d2d0",
    "cotton_jersey_nor_gl_2k.png": "fea9a168b27ce3532b02c327ad7b61efa35a1e0f6abbd8c5ab7734ef3c24f053",
}
RED, BLUE, STONE, SKIM, YARN='red_plaster_weathered','blue_plaster_weathered','old_sandstone_02','plastered_wall_04','cotton_jersey'

@lru_cache(None)
def plate(id, channel):
    path = {RED: HERE.parent.parent/'court166/earth/mineral', BLUE: HERE.parent.parent/'court166/earth/mineral', STONE: HERE.parent.parent/'court166/earth/mineral',
            SKIM: P.cwd()/'assets/mud166', YARN: P.cwd()/'assets/linen166'}.get(id,P.cwd()/'assets/material')
    ext = 'png' if id in (SKIM, YARN) and channel != 'diff' else 'jpg'
    path = path / f'{id}_{channel}_2k.{ext}'
    require(path.is_file(), 'Material absent ' + str(path))
    require(path.name in locked and gate.sha(path)==locked[path.name], 'Map differs from locked original '+path.name)
    image=bpy.data.images.load(str(path),check_existing=True)
    if channel!='diff': image.colorspace_settings.name='Non-Color'
    data = dict(sha256=gate.sha(path),source=str(path.relative_to(P.cwd())),interpretation=image.colorspace_settings.name)
    if channel=='diff':
        f=oi.ImageInput.open(str(path))
        require(f is not None, 'Unreadable colour scan.')
        # Use the same explicit byte-to-linear path as the clay166 proof.
        pixels=f.read_image(format=oi.UINT8)
        f.close()
        require(pixels is not None and pixels.dtype==np.uint8 and pixels.ndim==3
                and pixels.shape[2]==3 and image.colorspace_settings.name=='sRGB',
                'Expected the locked RGB JPEG in sRGB '+path.name)
        step=6 if id=='coated_pine' else 7
        raw=pixels[::step,::step,:3].astype('f')/255.
        rgb=np.where(raw<=.04045,raw/12.92,((raw+.055)/1.055)**2.4)
        y=rgb @ np.array([.2126,.7152,.0722])
        avg=np.mean(rgb,axis=(0,1)).tolist()
        require(np.isfinite(avg).all() and max(avg)<=1. and float(y.std())>0.,
                'Nonfinite or flat colour scan '+str((path.name,avg)))
        if id=='coated_pine':
            # Pine is sampled directly, never divided by its channel means.
            # Require the calibrated response on the same sampling grid
            # as the successful clay166 control in addition to its identity.
            require(abs(float(y.mean())-.06077860122446112)<.000001
                    and abs(float(y.std())-.019581579208767685)<.000001,
                    'Pine calibration differs '+str((avg,float(y.mean()),float(y.std()))))
        else:
            require(min(avg)>.0025,'Unusable channel divisor '+str((path.name,avg)))
        print('MAP_CALIBRATED',path.name,avg,float(y.mean()),flush=True)
        data.update(rgb=avg,mean=float(y.mean()),spread=float(y.std()))
    stocks[path.name]=data
    return image,data

def holder(hue):
    return BLUE if hue in ('D5B492','BF9883','E5C19A','D9B890','AD7751') else RED

def wall_uv(hue,u,v):
    freq={'D5B492':.568,'C98D6C':.431,'BF9883':.517,
          'CE9763':.407,'E5C19A':.522,'BA8259':.391,'AD7751':.389}.get(hue,.472)
    return (freq,1.045*freq,1.),(v+.113,1.21-u,0.)


def select(active):
    for tree, output, control, coat in switches:
        tree.links.new(coat if active else control, output)
        tree.update_tag()
    bpy.context.view_layer.update()


def blade_coordinates(ob):
    # Local axes of each blade and petal from the archived garden.bundle
    # topology. Supply texture coordinates only. The points never move here.
    petal = ob.name.startswith('Geraniums')
    height = 5 if petal else 9
    count = len(ob.data.vertices)
    require(count % (5*height) == 0, 'Unexpected leaf or petal topology.')
    j = np.arange(count)
    x = np.array((-1.,-.47,0.,.47,1.) if petal else (-1.,-.16,0.,.16,1.))[j%5]
    y = np.array((0.,.37,.76,.93,1.) if petal else np.arange(9)/8.)[(j//5)%height]
    tint = ((j//(5*height))*0.618034 + .208) % 1.
    data = ob.data.attributes.new('Midrib166','FLOAT_VECTOR','POINT')
    data.data.foreach_set('vector', np.ascontiguousarray(np.column_stack((x,y,tint)),dtype='f').reshape(-1))


def coat(m, name, field):
    t = m.node_tree
    new, link = t.nodes.new, t.links.new
    out = t.nodes['Material Output'].inputs['Surface']
    old = out.links[0].from_socket
    source = t.nodes['Principled BSDF']
    p = new('ShaderNodeBsdfPrincipled')

    def put(port,item):
        if hasattr(item,'bl_idname'):
            link(item,port)
        else:
            port.default_value=item

    def value(n):
        return n.links[0].from_socket if n.is_linked else tuple(n.default_value)

    for src, dst in zip(source.inputs, p.inputs):
        if src.is_linked:
            link(src.links[0].from_socket, dst)
        elif hasattr(src,'default_value'):
            dst.default_value=src.default_value

    def calc(op,*args,clip=False):
        n=new('ShaderNodeMath')
        n.operation=op
        n.use_clamp=clip
        for i,arg in enumerate(args): put(n.inputs[i],arg)
        return n.outputs[0]

    def scale(x,a,b=0.,clip=False): return calc('MULTIPLY_ADD',x,a,b,clip=clip)
    def mul(x,y): return calc('MULTIPLY',x,y)
    def ramp(x,a,b): return scale(x,1./(b-a),-a/(b-a),True)
    def mix(a,b,v,mode='MIX'):
        n=new('ShaderNodeMixRGB')
        n.blend_type=mode
        for i,arg in enumerate((v,a,b)):put(n.inputs[i],arg)
        return n.outputs[0]

    def prod(a,b):return mix(a,b,1.,'MULTIPLY')
    def grey(x):return (x,x,x,1.)
    def blend(a,b,v):
        n=new('ShaderNodeMixShader')
        for i,arg in enumerate((v,a,b)):put(n.inputs[i],arg)
        return n.outputs[0]

    def mapat(pos,sc,off,rot=0.):
        n=new('ShaderNodeMapping')
        link(pos,n.inputs[0])
        n.inputs['Scale'].default_value=sc
        n.inputs['Location'].default_value=off
        n.inputs['Rotation'].default_value=(0.,0.,rot)
        return n.outputs[0]

    def scan(stock,channel,at):
        n=new('ShaderNodeTexImage')
        n.image=plate(stock,channel)[0]
        link(at,n.inputs[0])
        return n.outputs[0]

    def balanced(id,at):
        mean=plate(id,'diff')[1]['rgb']
        reflected=prod(scan(id,'diff',at),tuple(1./v for v in mean)+(1.,))
        n=new('ShaderNodeRGBToBW')
        link(reflected,n.inputs[0])
        return mix(n.outputs[0],reflected,.39),n.outputs[0]

    def normal_at(id,at,power,uv_name):
        n=new('ShaderNodeNormalMap')
        n.space='TANGENT'
        n.uv_map=uv_name
        n.inputs['Strength'].default_value=power
        link(scan(id,'nor_gl',at),n.inputs['Color'])
        return n.outputs[0]

    def cloud(pos,sc,off=(.213,.767,.43),detail=2.61):
        n=new('ShaderNodeTexNoise')
        link(mapat(pos,sc,off),n.inputs['Vector'])
        n.inputs['Scale'].default_value=1.
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.51
        return n.outputs[0]

    def axis(pos,k):
        n=new('ShaderNodeSeparateXYZ')
        link(pos,n.inputs[0])
        return n.outputs[k]

    def bump(h,power,depth,normal=None):
        n=new('ShaderNodeBump')
        link(h,n.inputs['Height'])
        if normal is not None:link(normal,n.inputs['Normal'])
        n.inputs['Strength'].default_value=power
        n.inputs['Distance'].default_value=depth
        return n.outputs[0]

    def setp(key,val):put(p.inputs[key],val)
    def scatter(colour,v):
        n=new('ShaderNodeBsdfTranslucent')
        put(n.inputs[0],colour)
        return blend(p.outputs[0],n.outputs[0],v)

    tex=new('ShaderNodeTexCoord')
    space,uv=tex.outputs['Object'],tex.outputs['UV']
    base=value(source.inputs['Base Color'])
    hue=name.split()[-1]
    finish=p.outputs[0]
    if field in ('Lime165','Pine165'):
        mapper=next(n for n in t.nodes if n.type=='MAPPING')
        u,v,_=mapper.inputs['Location'].default_value
        pigment=tuple(base.node.inputs[2].default_value)
        normal=source.inputs['Normal'].links[0].from_socket

    if field=='Lime165':
        # Adapt the India in Motion bell and red oxide floor materials to
        # the existing warm house colours and the same metric chart as 117.
        # Loss is driven by measured relief and pigment on the same texels.
        id=holder(hue)
        at=mapat(uv,*wall_uv(hue,u,v))
        top=mapat(uv,(.3125,.3125,1.),(.241-u,v+.223,0.))
        low=mapat(uv,(.87,.92,1.),(u-.13,v+.45,0.))
        paint,density=balanced(id,at)
        lime,white=balanced(SKIM,top)
        rock,under=balanced(STONE,low)
        relief=scan(id,'disp',at)
        rough=scan(id,'rough',at)
        height=scan(SKIM,'disp',top)
        grit=scan(SKIM,'rough',top)
        slab,washed,tint={
            'D5B492':(4.043,.37,(1.011,1.187,1.312,1.)),
            'C98D6C':(3.741,.23,(1.131,1.127,1.122,1.)),
            'BF9883':(3.366,.51,(1.016,1.139,1.256,1.)),
            'CE9763':(3.393,.33,(1.125,1.209,1.362,1.)),
            'BA8259':(4.043,.18,(.952,1.017,1.061,1.)),
            'AD7751':(4.043,.21,(.891,.978,1.104,1.))
        }.get(hue,(3.741,.35,(1.062,1.133,1.191,1.)))
        # A thin lime skim, worn through at small, real mineral pits.
        # Separate contact and runoff from intrinsic surface variation.
        joint=calc('FLOORED_MODULO',calc('SUBTRACT',slab,axis(space,2)),3.108)
        drip=ramp(calc('SUBTRACT',scale(white,-2.1,2.15),joint),-.31,.042)
        face=mix(paint,lime,washed)
        tone=prod(prod(pigment,tint),grey(.214))
        colour=prod(face,tone)
        dried=prod(colour,mix(grey(1.),(.735,.707,.684,1.),drip))
        loss=mul(ramp(density,.735,.358),ramp(relief,.638,.186))
        bed=prod(rock,(.087,.059,.034,1.))
        setp('Base Color',mix(dried,bed,mul(loss,.76)))
        wear=scale(rough,1.-washed,mul(grit,washed))
        setp('Roughness',scale(wear,.309,.565,True))
        n0=normal_at(id,at,.896,'grain')
        n1=normal_at(SKIM,top,.826,'grain')
        unit=new('ShaderNodeVectorMath')
        unit.operation='NORMALIZE'
        link(mix(n0,n1,washed),unit.inputs[0])
        coat=bump(height,.239,.0025,unit.outputs[0])
        setp('Normal',bump(relief,.398,.0034,coat))
        setp('Coat Weight',.009)
        setp('Specular IOR Level',.258)
    elif field=='Pine165':
        upright=hue in {'4D2620','703626','215452','332C29','46302E','3B4544','312C2F','583E33','45281B','5C3321'}
        at=mapat(uv,(.781,.459,1.) if upright else (.463,.816,1.),(v+.19,.13-u,0.),pi*.5 if upright else 0.)
        pine=scan('coated_pine','diff',at)
        dull=ramp(scan('coated_pine','rough',at),.262,.384)
        scuff=ramp(cloud(space,(8.7,6.1,2.18) if upright else (1.79,4.1,9.7),(u,v,0.)),.494,.684)
        wear=mul(scuff,scale(dull,.631,.358))
        dark=max(pigment[:3])<.187
        stain=tuple(min(.89,h*(2.86 if dark else 1.76)+.029) for h in pigment[:3])+(1.,)
        timber=mix(prod(pine,stain),prod(pine,(.793,.611,.522,1.)),mul(wear,.514))
        setp('Base Color',mix(base,timber,.81))
        setp('Roughness',scale(dull,.369,.261))
        setp('Coat Weight',scale(wear,-.188,.248))
        setp('Coat Roughness',scale(dull,.205,.121))
        setp('Normal',bump(pine,.316,.00194,normal))
    elif field=='Iron165':
        patch=ramp(cloud(space,(4.26,4.99,3.18)),.451,.643)
        oxide=ramp(cloud(space,(18.63,14.41,9.11),(.93,.217,.79)),.464,.672)
        dull=mul(oxide,scale(patch,.72,.26))
        paint=prod(base,(1.25,1.34,1.48,1.))
        rubbed=(.136,.096,.059,1.) if base[0]>base[2] else (.095,.106,.11,1.)
        exposed=mix(paint,rubbed,mul(patch,.455))
        setp('Base Color',mix(exposed,(.132,.051,.019,1.),mul(dull,.776)))
        setp('Roughness',scale(dull,.417,.266))
        setp('Metallic',scale(dull,-.595,.679))
        setp('Coat Weight',scale(dull,-.133,.174))
        setp('Normal',bump(oxide,.318,.000735))
    elif field=='Cotton166':
        # The older rig is pinned over 2.235 m and drops 2.199 m. The
        # cotton scan is 263.6 x 263.8 mm. The existing UVs retain the
        # threads through every turn. No exaggerated visible weave.
        at=mapat(uv,(2.235/.2636,2.199/.2638,1.),(.237,.721,0.))
        cotton,threads=balanced(YARN,at)
        rough=scan(YARN,'rough',at)
        height=scan(YARN,'disp',at)
        fabric=normal_at(YARN,at,.216,'')
        thickness=cloud(uv,(16.4,1.71,1.),(.42,.18,.1),1.13)
        wash=cloud(uv,(5.83,1.62,1.),(.391,.361,.371),1.28)
        band=name!='Voile'
        shade=(.033,.101,.233,1.) if not band else (.161,.192,.266,1.)
        fade=(.128,.211,.326,1.) if not band else (.264,.294,.379,1.)
        dye=mix(shade,fade,ramp(wash,.345,.758))
        dye=mix(base,dye,.753 if not band else .388)
        yarn=prod(prod(dye,mix(grey(1.),cotton,.542)),scale(thickness,.312,.834))
        setp('Base Color',yarn)
        setp('Roughness',scale(rough,.284,.49))
        setp('Sheen Weight',scale(thickness,.107,.152))
        setp('Sheen Roughness',.684)
        setp('Specular IOR Level',.141)
        setp('Normal',bump(height,.145,.00022,fabric))
        tissue=scatter(prod(yarn,(.94,1.008,1.049,1.)),scale(thickness,-.115,.533))
        trans=new('ShaderNodeBsdfTransparent')
        trans.inputs[0].default_value=(.409,.553,.753,1.)
        finish=blend(tissue,trans.outputs[0],scale(thickness,-.067,.334 if not band else .267))
    else:
        attr=new('ShaderNodeAttribute')
        attr.attribute_name='Midrib166'
        local=attr.outputs['Vector']
        x=calc('ABSOLUTE',axis(local,0))
        length=axis(local,1)
        age=axis(local,2)
        if field=='Leaf166':
            # Local midrib follows each individual blade and trails with it.
            # Muted jade young leaves and darker, cooler old leaves. A wide
            # central fold gives way to thinner translucent tissue beside it.
            rib=mul(ramp(x,.218,.019),ramp(length,1.07,.63))
            shoulder=mul(ramp(x,.62,.97),ramp(length,.12,.74))
            side=axis(local,0)
            light=scale(age,.539,scale(length,.385,.054))
            leaf=mix((.017,.062,.039,1.),(.209,.357,.087,1.),light)
            leaf=mix(leaf,base,.24)
            leaf=mix(leaf,(.42,.513,.199,1.),mul(rib,.42))
            leaf=mix(leaf,(.151,.085,.026,1.),mul(mul(shoulder,age),.607))
            leaf=prod(leaf,scale(side,.231,.917))
            setp('Base Color',leaf)
            setp('Normal',bump(rib,.28,.00039))
            setp('Roughness',scale(age,.239,.354))
            setp('Coat Weight',scale(age,-.09,.133))
            setp('Coat Roughness',.223)
            finish=scatter(prod(leaf,(1.23,1.13,.69,1.)),scale(age,-.107,.281))
        else:
            throat=ramp(length,.61,.046)
            blush=mul(ramp(x,.5,1.),ramp(length,.35,.879))
            pigment=mix(base,(.289,.036,.013,1.),mul(throat,.746))
            pigment=mix(pigment,(.976,.472,.32,1.),mul(blush,.376))
            pigment=prod(pigment,scale(age,.644,.753))
            setp('Base Color',pigment)
            setp('Roughness',.63)
            setp('Sheen Weight',.129)
            finish=scatter(pigment,scale(length,.244,.104))

    path=new('ShaderNodeLightPath')
    direct=mul(path.outputs['Is Camera Ray'],calc('LESS_THAN',path.outputs['Transparent Depth'],.5))
    candidate=blend(old,finish,direct)
    switches.append((t,out,old,candidate))
    materials.append(name)
