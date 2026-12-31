"""The return from a burst off the corner, transmitted through the opposite
window glass. Sources derive their luminance from world radiance by bearing,
independent of viewpoint. Add a softer amber return on the opposite wall."""
from junction import *
import builders,flare,morningair
def follow():
    lights=[]
    # Bounce off neighbours and the river. Keep small worn surfaces
    # and window reflections hotter and much more local than street bounce.
    for tag,loc,target,hue,area0,base,part in [
        ('Beside the bay',(5.263,-1.462,11.07),(11.12,-2.12,14.237),'FF3534',5.21,747.,0),
        ('Off the opposite tiles',(2.69,1.38,6.053),(5.379,2.76,8.86),'FF563E',4.298,174.,0),
        ('The tank glints',(4.218,-1.11,8.4),(2.66,2.686,14.92),'FF6354',4.167,413.,0),
        ('The back rooms',(-.427,1.39,4.71),(-4.21,1.68,4.112),'FFA183',2.679,74.,0),
        ('Glance at the paper',(1.397,-.314,1.976),(.317,.116,.426),'FF5823',1.233,6.7,0),
        ('Off the kitchen roof',(-1.53,-.429,6.16),(-4.141,1.816,4.99),'FFCA84',3.69,173.,1),
        ('Opposite the little street',(-5.397,1.112,8.621),(-12.151,-3.11,19.118),'FFAE72',7.08,1342.,1),
    ]:
        a=area(tag,loc,target,.0,hue,area0)
        a.visible_glossy=tag!='Glance at the paper'
        lights.append((a,base,part))
    sectors={}
    def surface(name):
        if name in ['A high, narrow house','Lantern over the door','A run of little flags','A pot on the roof','Terracotta']:
            return 0
        if name in ['The hillside','The tiles']:return 1
    # In the photographed survey materials the initial chromaticity of a
    # specular response is baked into a glazing sample. Scale the lamp paint
    # independently of a broad optical reflection. A real pane attenuates
    # only part of the received light. Rooms brighter than the lamp hold.
    for name,level in [('A high, narrow house',1.),('Lantern over the door',.71),('A run of little flags',.463),('A pot on the roof',.491),('Terracotta',.26),('The hillside',.814),('The tiles',.771)]:
        mat=b.data.materials['A shared street - '+name]
        graph=mat.node_tree;node=graph.nodes.new;L=graph.links.new
        lamp=next(m for m in graph.nodes if m.type=='EMISSION')
        inlet=lamp.inputs[0].links[0].from_socket
        root=next(m for m in graph.nodes if m.type=='TEX_IMAGE')
        eye=node('ShaderNodeRGBToBW');L(root.outputs[0],eye.inputs[0])
        sep=node('ShaderNodeValToRGB')
        tab=sep.color_ramp
        tab.elements[0].position=.009;tab.elements[0].color=(.036,.036,.036,1.)
        tab.elements[1].position=.894;tab.elements[1].color=(.005,.005,.005,1.)
        for q,a in [(.093,.077),(.29,.236),(.417,.331),(.573,.117),(.73,.018)]:
            stop=tab.elements.new(q);stop.color=(a,a,a,1.)
        L(eye.outputs[0],sep.inputs[0])
        smear=node('ShaderNodeVectorMath');smear.operation='MULTIPLY'
        L(sep.outputs[0],smear.inputs[0])
        total=node('ShaderNodeVectorMath');total.operation='ADD'
        L(inlet,total.inputs[0]);L(smear.outputs[0],total.inputs[1])
        L(total.outputs[0],lamp.inputs[0])
        sectors[name]=(smear,level,surface(name))
    main=flare.base()
    def window(f,a):
        main(f,a)
        h,w=a.shape[:2]
        def region(x,y,dx,dy):
            i,j=round(w*.5+2*(x-320)),round(h*.5+2*(y-180))
            return np.minimum(a[j-dy:j+dy,i-dx:i+dx],4.11).mean(axis=(0,1),dtype='d')
        r=region(511,212,137,123)
        g=region(133,63,161,124)
        # Subtract the dormant night. Work in linear energy before display.
        y=max(.0,r[0]-.49*r[1]-.21*r[2]-.0146)
        z=max(.0,g[0]-.318*g[2]-.009)
        a0=y/(.147+y)
        a1=z/(.087+z)
        if f<248:a0=a1=0.
        # Preserve the first flash of the year.
        a0*=e(f,250,259)*.781
        gains=a0,a1
        for ob,base,p in lights:ob.data.energy=base*gains[p]
        for name,(n,level,p)in sectors.items():
            v=level*gains[p]
            n.inputs[1].default_value=(v*.362,v*.031,v*.034) if p==0 else (v*.397,v*.144,v*.023)
        print('WESTEAST',f,round(a0,4),round(a1,4),flush=True)
    return window

def test(quiet=False):
    flare.base=flare.spill
    flare.spill=follow
    if quiet:morningair.warm()
    else:morningair.separate()
def plain():test(True)
def live():test()

