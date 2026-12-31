"""One Times Square, 166. Material and light only on the installed 165 set."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gem165eve as eve
from gem165camera import (st,pl,drum,bpy,sha,GPU,check,world_to_camera_view,
                          FRAME,SHUTTER,station)
import hashlib
import json
import os
import time
import tempfile
import numpy as np
from math import sqrt,sin,cos
from random import Random
from mathutils import Vector


JOBS = dict(fac166proof=[82,109,118],fac166a=list(range(72,96)),
            fac166b=list(range(96,120)))


def grain(tree,frequency,detail=2.):
    """Local coordinates carry the finish with the actual member."""
    make,link = tree.nodes.new,tree.links.new
    coords = make('ShaderNodeTexCoord')
    scale = make('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = frequency
    link(coords.outputs['Object'],scale.inputs[0])
    n = make('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 1.
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = .563
    link(scale.outputs[0],n.inputs['Vector'])
    return n.outputs['Fac']


def ramp(tree,value,low,high,a=.26,b=.77):
    curve = tree.nodes.new('ShaderNodeValToRGB')
    for stop,at,rgb in zip(curve.color_ramp.elements,(a,b),(low,high)):
        stop.position = at
        stop.color = (*rgb,1.)
    tree.links.new(value,curve.inputs[0])
    return curve.outputs[0]


def linear(tree,source,gain,base):
    m = tree.nodes.new('ShaderNodeMath')
    m.operation = 'MULTIPLY_ADD'
    m.inputs[1].default_value = gain
    m.inputs[2].default_value = base
    tree.links.new(source,m.inputs[0])
    return m.outputs[0]


def multiply(tree,rgb,modulator):
    m = tree.nodes.new('ShaderNodeMixRGB')
    m.blend_type = 'MULTIPLY'
    m.inputs[0].default_value = 1.
    tree.links.new(rgb,m.inputs[1])
    tree.links.new(modulator,m.inputs[2])
    return m.outputs[0]


def bump(tree,source,distance,strength,target):
    n = tree.nodes.new('ShaderNodeBump')
    n.inputs['Distance'].default_value = distance
    n.inputs['Strength'].default_value = strength
    tree.links.new(source,n.inputs['Height'])
    tree.links.new(n.outputs['Normal'],target)


def mast():
    # Narrow strip returns live inside a broader satin finish. Break up
    # the gloss in the direction of travel rather than adding new joints.
    obj = bpy.data.objects['Fixed satin mast']
    tree = obj.data.materials[0].node_tree
    bs = tree.nodes.get('Principled BSDF').inputs
    bs['Metallic'].default_value = .701
    bs['Coat Weight'].default_value = .212
    bs['Coat Roughness'].default_value = .155
    long = grain(tree,(13.7,13.7,1.14),3.)
    rub = grain(tree,(28.53,28.53,1.69),2.)
    paint = ramp(tree,long,(.188,.211,.235),(.526,.536,.548),.264,.757)
    tree.links.new(paint,bs['Base Color'])
    tree.links.new(linear(tree,rub,.207,.094),bs['Roughness'])
    bump(tree,long,.00124,.581,bs['Normal'])
    # Trim and joints retain the same location and projected width.
    for m in bpy.data.objects['Landing and guard'].data.materials:
        t = m.node_tree
        p = t.nodes.get('Principled BSDF').inputs
        vein = grain(t,(8.33,9.21,3.19),2.3)
        base = tuple(p['Base Color'].default_value[:3])
        t.links.new(ramp(t,vein,tuple(x*.63 for x in base),
                         tuple(x*1.39 for x in base)),p['Base Color'])
        t.links.new(linear(t,vein,.283,.134),p['Roughness'])
        bump(t,vein,.00057,.21,p['Normal'])


def seats():
    # Preserve IOR and the entire optical path through each disc. Cool
    # metal around the lens, less returned white from the gasket and barrel.
    for mat in tuple(bpy.data.materials):
        if not mat.name.startswith('Cell 05 | '):
            continue
        tree = mat.node_tree
        src = mat.name.split('| ')[1].split('.')[0]
        if src=='clear crystal':
            glass = next(n for n in tree.nodes if n.bl_idname=='ShaderNodeBsdfGlass')
            seed = tree.nodes.new('ShaderNodeObjectInfo').outputs['Random']
            tree.links.new(linear(tree,seed,.017,.012),glass.inputs['Roughness'])
        elif src in ('holder','seat','metallised setting','translucent side'):
            bs = tree.nodes.get('Principled BSDF').inputs
            seed = tree.nodes.new('ShaderNodeObjectInfo').outputs['Random']
            if src=='holder':
                bs['Base Color'].default_value = (.373,.399,.455,1.)
                bs['Metallic'].default_value = .211
                tree.links.new(linear(tree,seed,.13,.242),bs['Roughness'])
            elif src=='seat':
                bs['Base Color'].default_value = (.018,.022,.032,1.)
                bs['Metallic'].default_value = .263
            elif src=='metallised setting':
                bs['Base Color'].default_value = (.674,.708,.742,1.)
                tree.links.new(linear(tree,seed,.116,.092),bs['Roughness'])
            else:
                bs['Base Color'].default_value = (.53,.566,.6,1.)
                bs['Roughness'].default_value = .292
    panel = bpy.data.objects['Panels'].data.materials[0]
    coat = panel.node_tree.nodes.get('Principled BSDF').inputs
    coat['Base Color'].default_value = (.133,.155,.192,1.)
    coat['Metallic'].default_value = .684
    coat['Roughness'].default_value = .33


def curtain_wall():
    # The existing crowned panes are separate optical units. Slightly
    # different surface polish carries the real reflected signs across
    # interrupted strips of suspended ceiling.
    for mat in tuple(bpy.data.materials):
        if mat.name.startswith('Insulated glazing '):
            tree = mat.node_tree
            coat = next(n for n in tree.nodes if n.inputs.get('Roughness') is not None
                        and n.inputs.get('Normal') is not None)
            rough = coat.inputs['Roughness'].default_value
            haze = grain(tree,(1.78,1.66,.462),2.2)
            glass = grain(tree,(.829,.88,.547),1.6)
            tree.links.new(linear(tree,haze,.052,max(.01,rough-.023)),coat.inputs['Roughness'])
            tree.links.new(ramp(tree,haze,(.257,.38,.574),(.772,.852,.976),.25,.764),
                           coat.inputs['Color'])
            bump(tree,glass,.00721,.721,coat.inputs['Normal'])
        elif mat.name.startswith('Plaster in reflected light'):
            tree = mat.node_tree
            bs = tree.nodes.get('Principled BSDF').inputs
            colour = tuple(bs['Base Color'].default_value[:3])
            wash = grain(tree,(.732,.484,.853),1.5)
            base = ramp(tree,wash,tuple(.368*c for c in colour),
                        tuple(1.319*c for c in colour))
            tree.links.new(base,bs['Base Color'])
            tree.links.new(base,bs['Emission Color'])
        elif mat.name.startswith('Reflected sign'):
            tree = mat.node_tree
            em = next(n for n in tree.nodes if n.type=='EMISSION')
            tint = tuple(em.inputs[0].default_value[:3])
            knee = grain(tree,(.735,.41,.573),2.)
            result = ramp(tree,knee,tuple(.339*x for x in tint),
                          tuple(1.42*x for x in tint),.247,.765)
            tree.links.new(result,em.inputs['Color'])


def luminous_finish(name,kind):
    """Preserve original face boundaries. Give every light fitting its
    own coverage, keeping the current fixed for the duration of the shot."""
    mesh = bpy.data.objects[name].data
    gains = {}
    for i,mat in enumerate(mesh.materials):
        if not mat or not mat.use_nodes:
            continue
        em = next((n for n in mat.node_tree.nodes if n.type=='EMISSION'),None)
        if em is None:
            continue
        rgb = tuple(em.inputs['Color'].default_value[:3])
        drive = em.inputs['Strength'].default_value
        if kind=='red' and rgb[1]>.022:
            continue
        gains[i] = tuple(a*drive for a in rgb)
    if not gains:
        raise RuntimeError('No original radiance for '+name)
    attr = mesh.color_attributes.new(name='Cabinet colour',type='FLOAT_COLOR',domain='CORNER')
    rng = Random(611+len(name))
    circuits = {}
    current = 0
    for polygon in mesh.polygons:
        if polygon.material_index not in gains:
            continue
        rgb = gains[polygon.material_index]
        if kind=='office':
            # Each fitting was built as a watertight eight-corner box.
            # Panes and pipes can offset box indices. Group by the first
            # of the six consecutive faces, irrespective of previous meshes.
            if polygon.index==0 or mesh.polygons[polygon.index-1].material_index!=polygon.material_index:
                current = polygon.index
            key = (current,(polygon.index-current)//6)
            if key not in circuits:
                circuits[key] = rng.choice((.028,.108,.23,.53,.81,1.023,1.391)) if max(rgb)>1. else rng.uniform(.51,.934)
            rgb = tuple(c*circuits[key] for c in rgb)
        for i in polygon.loop_indices:
            attr.data[i].color = (*rgb,1.)
    if kind=='office':
        m = st.pbr('Office returns','51453D',rough=.614,glow=1.)
        scale,low,high = ((1.383,.66,1.596),(.172,.144,.128),(1.27,1.18,1.09))
    elif kind=='red':
        m = st.pbr('Red LED modules','261820',rough=.358,metal=.138,coat=.19,glow=1.)
        scale,low,high = ((.68,.639,.88),(.447,.533,.765),(1.21,1.127,1.043))
    else:
        m = st.pbr('Green glass fascia','133535',rough=.272,metal=.124,coat=.242,glow=1.)
        scale,low,high = ((.79,.43,.64),(.244,.367,.45),(1.39,1.18,.98))
    m.cycles.emission_sampling = 'NONE'
    t = m.node_tree
    p = t.nodes.get('Principled BSDF').inputs
    base = t.nodes.new('ShaderNodeAttribute')
    base.attribute_name = attr.name
    wash = ramp(t,grain(t,scale,2.7),low,high,.277,.728)
    rgb = multiply(t,base.outputs['Color'],wash)
    if kind!='office':
        grain0 = grain(t,(9.16,11.45,6.88),1.7)
        tint = ramp(t,grain0,(.866,.852,.833),(1.066,1.09,1.103))
        rgb = multiply(t,rgb,tint)
        t.links.new(linear(t,grain0,.225,.166),p['Roughness'])
    t.links.new(rgb,p['Emission Color'])
    for i in gains:
        mesh.materials[i] = m
    mesh.update()


class Lamps(eve.Constellation):
    def __init__(self,eye):
        super().__init__(eye)
        seats()
        x,y,d = self.field
        r = np.hypot(x,y)
        self.north = np.clip(-.691*x+.647*y+.293*d,0.,1.)
        self.east = np.clip(.847*x-.439*y+.263*d,0.,1.)
        self.shoulder = drum.ease((r-.361)/.489)
        self.fixed = .922+.104*np.cos(self.offset)+.078*np.sin(11.7*x+3.93*y)
        self.steady = np.clip(self.peak/18.,0.,1.)*drum.ease((r-.367)/.235)
        self.stroke = np.clip(.754+.139*self.scatter+.094*self.north-
                              .065*np.cos(7.44*x-5.72*y),.421,1.125)
        self.hollow = np.exp(-((x-.057)/.52)**2-((y-.532)/.207)**2)
        self.hollow += np.exp(-((x+.194)/.27)**2-((y+.583)/.233)**2)

    def step(self,j):
        # Preserve the 165 hue cue, held peaks and numeric coverage.
        # Vary intensity in installed space before the actual glass.
        super().step(j)
        raw = np.asarray([tuple(lamp.color)[:3] for lamp in self.cells],dtype=np.float64)
        num = 8 if j<96 else 7
        mask = self.etch[num]**1.45
        roll = st.e(j,86.,112.)
        left,right = self.north,self.east
        fall = .115+.893*left**3.2+.659*right**4.2
        early = (.744+.266*left+.148*right)*self.fixed
        late = (.723-.488*self.shoulder+.805*self.shoulder*fall)*self.fixed
        late *= 1.-.359*self.hollow
        late *= np.where(self.gap,.296,1.)
        amp = early+(late-early)*roll
        amp += self.steady*(1.031-amp)
        amp += (self.stroke-amp)*mask
        power = np.clip(raw*(amp*drum.SOURCE_LIMIT)[:,None],0.,drum.SOURCE_LIMIT).astype('f')
        output = np.ones((len(power),4),dtype='f')
        output[:,:3] = power/drum.SOURCE_LIMIT
        for cell,value in zip(self.cells,output.tolist()):
            cell.color = value
        return hashlib.sha256(power.tobytes()).hexdigest()


class Square(eve.Broadway):
    def __init__(self):
        super().__init__()
        mast()
        curtain_wall()
        luminous_finish('Marquee and upper service gallery','red')
        luminous_finish('Eastern return','teal')
        for name in ('West cut','East cut','Broadway curtain wall'):
            luminous_finish(name,'office')
        # Offset the four returns. Leave the guide dark under the bore.
        specs = (
            ((-3.388,-.786,6.092),(0.,0.,3.413),'FFCC9D',(1.16,2.263),17.,194.),
            ((3.57,.594,1.971),(0.,0.,3.016),'FFE0BB',(.784,1.83),18.,126.),
            ((-.742,-2.334,8.952),(0.,0.,3.364),'CADCFF',(2.61,.593),18.,61.),
            ((1.678,-1.379,-1.184),(0.,0.,2.863),'FFA96A',(1.258,.86),11.,43.))
        adjusted = []
        for (obj,_,_),(pos,aim,hue,span,low,high) in zip(self.rim,specs):
            obj.location = pos
            obj.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
            obj.data.color = st.rgb(hue)
            obj.data.size,obj.data.size_y = span
            adjusted.append((obj,low,high))
        self.rim = adjusted
        # Slim practical returns on the fixed guide. The source positions
        # are asymmetric in height and meridian about the tube.
        for pos,aim,watts,hue,size in (
            ((3.26,-3.62,6.372),(0.,0.,4.542),38.,'D5EAFF',(.281,4.633)),
            ((-4.91,-3.62,4.91),(0.,0.,3.641),29.,'FF7155',(.41,5.265)),
            ((-2.27,-3.602,1.41),(0.,0.,.89),12.,'86B7F2',(.23,1.168)),
            ((3.254,-1.028,1.21),(0.,0.,1.304),16.,'FFD59F',(.296,1.763))):
            st.area('Window edge on guide',pos,aim,watts,hue,size)
        for pos,aim,power,tint,span in (
            ((-3.28,17.18,10.92),(-5.93,18.33,9.76),15.,'FFCC8C',(1.15,.33)),
            ((2.49,17.74,7.18),(4.04,19.52,6.67),22.,'A7C7E0',(.68,.393)),
            ((-4.73,16.14,4.08),(-2.19,18.45,3.65),13.,'FECC93',(.57,.287)),
            ((-8.09,23.42,10.02),(-7.84,24.45,9.34),3.,'FFE9AE',(.34,.16)),
            ((5.34,37.76,11.04),(5.44,38.43,10.37),3.2,'FFA76D',(.44,.12)),
            ((-5.94,10.947,4.341),(-5.56,15.913,6.13),82.,'FF695B',(1.02,3.364)),
            ((4.76,11.582,7.16),(3.597,16.93,6.2),64.,'7EA2CE',(1.23,2.718))):
            source = st.area('Interior spill',pos,aim,power,tint,span)
            source.visible_glossy = False


def main():
    tag, = sys.argv[sys.argv.index('--')+1:]
    frames = JOBS[tag]
    request = Path(os.environ['NY27_REQUEST_FILE'])
    if json.loads(request.read_text())['request']!=tag:
        raise RuntimeError('Wrong request')
    out = Path('records')/tag
    out.mkdir(parents=True,exist_ok=False)
    began = time.monotonic()
    # Same lens, timing, optical filtration, shutter and stop as gem165eve.
    eve.take.strokes = eve.lettering
    eve.take.marquee = eve.west
    eve.take.SAMPLES = 1024
    eve.take.APERTURE = 1.21
    eve.take.EV = -.258
    scene = eve.setup()
    cam = station(scene)
    rig = Lamps(cam.location.copy())
    world = Square()
    log = dict(edition=166,request=tag,request_sha=sha(request),job=os.environ['NY27_JOB_ID'],
               gpu=GPU,device=check(),denoiser='GPU OIDN',samples=eve.take.SAMPLES,
               fps=24,dimensions=[640,360],clock='166 k = j + 72, original f = j - 24',
               requested=frames,gate_mm=36.,shutter=SHUTTER,stop=2.061,
               aperture=eve.take.APERTURE,ev=eve.take.EV,
               assembly=rig.record,movement=sha(FRAME),frames=[])
    print('READY fac166',tag,check(),len(rig.cells),flush=True)
    with tempfile.TemporaryDirectory() as root:
        for j in frames:
            start = time.monotonic()
            scene.frame_set(j)
            drive = rig.step(j)
            world.step(j)
            bpy.context.view_layer.update()
            centre = drum.centre(j)
            if (rig.root.matrix_world.translation-centre).length>.00005:
                raise RuntimeError('Lost guided travel')
            u,v,d = world_to_camera_view(scene,cam,centre)
            rad = (640.*cam.data.lens/36.)*drum.RADIUS/sqrt(d*d-drum.RADIUS**2)
            report = dict(j=j,k=j+72,number=8 if j<96 else 7,eye=list(cam.location),
                          rotation=list(cam.rotation_quaternion),lens_mm=cam.data.lens,
                          focus_m=cam.data.dof.focus_distance,centre_m=list(centre),
                          centre_px=[640*u,360*(1.-v)],radius_px=rad,drive=drive)
            rgb = eve.expose(scene,Path(root)/'negative.exr',j)
            png = out/f'{j:04d}.png'
            pl.save(png,rgb)
            if not np.array_equal(np.rint(255.*pl.negative(png)).astype('uint8'),rgb):
                raise RuntimeError('RGB print differs on disk')
            report.update(png=sha(png),seconds=round(time.monotonic()-start,3))
            log['frames'].append(report)
            print('EXPOSED fac166',j,report['centre_px'],rad,report['seconds'],flush=True)
    check()
    log['elapsed'] = round(time.monotonic()-began,3)
    (out/'take.json').write_text(json.dumps(log,allow_nan=False,indent=1))
    print('COMPLETE fac166',tag,len(frames),log['elapsed'],flush=True)


if __name__=='__main__':
    main()
