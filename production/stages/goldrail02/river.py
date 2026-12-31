"""Surface slope built from three travelling wavelengths. World metres."""
from junction import *
def body():
    m=pbr('River','182645',.114,.733,coat=.327)
    t=m.node_tree;N=t.nodes.new;link=t.links.new
    def put(x,v):
        if hasattr(v,'bl_idname'):link(v,x)
        else:x.default_value=v
    def op(code,a,b=None,k=None):
        n=N('ShaderNodeVectorMath');n.operation=code
        put(n.inputs[0],a)
        if b!=None:put(n.inputs[1],b)
        if k!=None:put(n.inputs[3],k)
        return n.outputs[0]
    origin=N('ShaderNodeNewGeometry').outputs['Position']
    x=op('MULTIPLY',origin,(1.,1.,0.))
    r=op('NORMALIZE',x)
    tangent=op('CROSS_PRODUCT',r,(0.,0.,1.))
    # Strips of wind under the bridge travel in the direction of that wind.
    xyz=N('ShaderNodeSeparateXYZ')
    link(x,xyz.inputs[0])
    def math(code,a,b=None):
        n=N('ShaderNodeMath');n.operation=code
        put(n.inputs[0],a)
        if b!=None:put(n.inputs[1],b)
        return n.outputs[0]
    ray=N('ShaderNodeVectorMath');ray.operation='LENGTH';put(ray.inputs[0],x)
    a=math('ARCTAN2',xyz.outputs[0],xyz.outputs[1])
    g=N('ShaderNodeCombineXYZ')
    put(g.inputs[0],math('MULTIPLY',a,78.))
    put(g.inputs[1],ray.outputs[1])
    result=(0.,0.,1.)
    waves=[]
    for i,(scale,extent,v,s,d) in enumerate([((.043,.145,.517),.097,-1.716,.014,.237),((.183,.389,.358),.26,.364,.011,-.443),((.473,.768,1.047),.084,-.394,.012,.183)]):
        space=N('ShaderNodeMapping')
        link(g.outputs[0],space.inputs[0]);space.inputs['Scale'].default_value=scale
        tex=N('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=1.
        tex.inputs['Detail'].default_value=1.317
        tex.inputs['Distortion'].default_value=.188
        link(space.outputs[0],tex.inputs[0])
        red=N('ShaderNodeSeparateXYZ');link(tex.outputs[1],red.inputs[0])
        for j,axis in enumerate((r,tangent)):
            amt=math('MULTIPLY',math('SUBTRACT',red.outputs[j],.5),extent*(1. if not j else .316))
            result=op('ADD',result,op('SCALE',axis,k=amt))
        waves.append((space,v,s,d))
    norm=op('NORMALIZE',result)
    bs=t.nodes['Principled BSDF']
    link(norm,bs.inputs['Normal']);link(norm,bs.inputs['Coat Normal'])
    bs.inputs['Coat Roughness'].default_value=.128
    mesh('Cold moving water',[(-463.,9.,-17.171),(431.,9.,-17.171),(431.,303.,-17.171),(-463.,303.,-17.171)],[(0,1,2,3)],m)
    def drift(f,sh):
        t=(f-96.)/24.
        for i,(o,v,s,d)in enumerate(waves):o.inputs['Location'].default_value=(d*t+(.021 if i else 0)*t*t,t*v,.17*t)
    pellicle.frameset.append(drift)
