"""Wind on an estuary. Long waves displace the surface. Short waves tilt its facets."""
from guard99 import *
from math import sin,cos,pi,radians,sqrt,hypot,floor,atan2
from functools import lru_cache
import numpy as np
import bpy
import studio as st, surface

def facet_material(amount=1.):
    # A distribution of slopes at the same world position as the heaving sheet.
    m=st.pbr('South of the buoy | estuary','051016',.065)
    g=m.node_tree
    N=g.nodes.new; L=g.links.new
    bs=g.nodes['Principled BSDF']
    bs.inputs['IOR'].default_value=1.333
    def vec(op,a,b):
        n=N('ShaderNodeVectorMath');n.operation=op
        L(a,n.inputs[0])
        idx=3 if op=='SCALE' else 1
        if hasattr(b,'node'): L(b,n.inputs[idx])
        else:n.inputs[idx].default_value=b
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def op(kind,a,b=None):
        n=N('ShaderNodeMath')
        n.operation=kind;L(a,n.inputs[0])
        if b is not None:
            if hasattr(b,'node'): L(b,n.inputs[1])
            else: n.inputs[1].default_value=b
        return n.outputs[0]
    geo=N('ShaderNodeNewGeometry')
    here=vec('SUBTRACT',geo.outputs['Position'],(2040.,738.,0.))
    # Absolute time in seconds.
    now=N('ShaderNodeValue').outputs[0]
    now.driver_add('default_value').driver.expression='(frame+10.7)/24.0'
    # Independent directions. Use three patches with different fetch instead of a
    # single texture scrolling through itself. Gravity plus surface tension.
    rng=np.random.default_rng(485)
    perturb=None
    low=None
    for bearing,spread,nw,minlen,maxlen,normal_rms in [
        (.21,.54,9,.79,3.28,.026),
        (-1.91,.51,9,.25,1.42,.021),
        (1.77,.65,8,.105,.58,.013)]:
        for i in range(nw):
            theta=bearing+rng.normal()*spread
            cx,cy=cos(theta),sin(theta)
            wavelength=minlen*(maxlen/minlen)**((i+rng.uniform())/nw)
            k=2*pi/wavelength
            omega=sqrt(9.81*k+7.28e-5*k**3)+k*(.062*cx-.134*cy)
            phase=op('ADD',vec('DOT_PRODUCT',here,(cx*k,cy*k,0.)),rng.uniform(-pi,pi))
            w=op('COSINE',op('ADD',phase,op('MULTIPLY',now,-omega)))
            amp=normal_rms*sqrt(2./nw)
            combine=N('ShaderNodeCombineXYZ')
            L(op('MULTIPLY',w,-amp*cx),combine.inputs[0])
            L(op('MULTIPLY',w,-amp*cy),combine.inputs[1])
            delta=combine.outputs[0]
            perturb=vec('ADD',perturb,delta) if perturb is not None else delta
        if minlen>.7:
            # The longer train persists in the lee of each gust.
            low=perturb
            perturb=None
    # Patchy breezes break up individual light trails. Wavelengths shorter
    # than the projected pixel are integrated by the microfacet lobe.
    drift=vec('SCALE',geo.outputs['Normal'],0.)
    drift=vec('ADD',drift,(.48,-.32,0.))
    adv=vec('SUBTRACT',here,vec('SCALE',drift,now))
    # Give the shorter waves a separate, oblique envelope. The shorter
    # chop decays sooner between wind streaks than the long heave. Never
    # vary pigment or add an overlay. All glints remain reflected light.
    def field(pos,scales,rough,detail):
        f=N('ShaderNodeTexNoise')
        L(vec('MULTIPLY',pos,scales),f.inputs[0])
        f.inputs['Scale'].default_value=1.
        f.inputs['Detail'].default_value=detail
        f.inputs['Roughness'].default_value=rough
        return f.outputs[0]
    long=field(adv,(.061,.088,.062),.51,2.45)
    # Local patches shear toward the NE. Base wavelengths and time origin
    # remain identical to the full shot, even across job boundaries.
    shear=vec('ADD',adv,vec('SCALE',drift,op('MULTIPLY',now,.42)))
    cross=vec('DOT_PRODUCT',shear,(.453,.892,0.))
    along=vec('DOT_PRODUCT',shear,(.892,-.453,0.))
    axis=N('ShaderNodeCombineXYZ')
    L(along,axis.inputs[0])
    L(cross,axis.inputs[1])
    short=field(axis.outputs[0],(.124,.359,.1),.43,2.2)
    gust=op('ADD',op('MULTIPLY',long,.64),op('MULTIPLY',short,.36))
    ramp=N('ShaderNodeMapRange')
    ramp.interpolation_type='SMOOTHERSTEP'
    for k,v in [('From Min',.301),('From Max',.702),('To Min',.39),('To Max',1.57)]:
        ramp.inputs[k].default_value=v
    L(gust,ramp.inputs[0])
    breeze=ramp.outputs[0]
    slow=op('ADD',op('MULTIPLY',long,1.32),.324)
    scales=vec('ADD',vec('SCALE',low,slow),vec('SCALE',perturb,breeze))
    perturb=vec('SCALE',scales,amount)
    perturbed=vec('ADD',geo.outputs['Normal'],perturb)
    unit=N('ShaderNodeVectorMath'); unit.operation='NORMALIZE'
    L(perturbed,unit.inputs[0]);L(unit.outputs[0],bs.inputs['Normal'])
    L(op('ADD',op('MULTIPLY',breeze,.041),.030),bs.inputs['Roughness'])
    return m
