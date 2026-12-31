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
    # Patchy breezes break up individual light trails. Wavelengths shorter
    # than the projected pixel are integrated by the microfacet lobe.
    drift=vec('SCALE',geo.outputs['Normal'],0.)
    drift=vec('ADD',drift,(.48,-.32,0.))
    adv=vec('SUBTRACT',here,vec('SCALE',drift,now))
    spread=N('ShaderNodeTexNoise')
    L(adv,spread.inputs[0])
    spread.inputs['Scale'].default_value=.071
    spread.inputs['Detail'].default_value=2.45
    spread.inputs['Roughness'].default_value=.51
    breeze=op('ADD',op('MULTIPLY',spread.outputs[0],1.55),.22)
    perturb=vec('SCALE',perturb,op('MULTIPLY',breeze,amount))
    perturbed=vec('ADD',geo.outputs['Normal'],perturb)
    unit=N('ShaderNodeVectorMath'); unit.operation='NORMALIZE'
    L(perturbed,unit.inputs[0]);L(unit.outputs[0],bs.inputs['Normal'])
    L(op('ADD',op('MULTIPLY',breeze,.037),.038),bs.inputs['Roughness'])
    return m

def build(camera,aim,frame=0,rms=.035,micro=.9,animate=True):
    # Nearly square FFT cells. A coarser extension only outside all close hulls.
    # No random short-scale perturbations to the transmitted buoyancy field.
    width,length=465.,max(740.,hypot(camera[0],camera[1])+215.)
    nx,ny=600,3072
    rng=np.random.default_rng(29931)
    cx,cy=camera[:2]
    dx,dy=aim[0]-cx,aim[1]-cy
    fx,fy=dx/hypot(dx,dy),dy/hypot(dx,dy)
    rx,ry=fy,-fx
    x,y=np.meshgrid(np.linspace(-width/2,width/2,nx,endpoint=False,dtype='f'),
                    np.linspace(-14.,length-14.,ny,endpoint=False,dtype='f'))
    xy=np.stack([cx+fx*y+rx*x,cy+fy*y+ry*x,np.zeros_like(x)],axis=2).astype('f')
    kx,ky=np.meshgrid(2*pi*np.fft.fftfreq(nx,d=width/nx),2*pi*np.fft.fftfreq(ny,d=length/ny))
    k=np.maximum(.001,np.hypot(kx,ky))
    invk=1./k
    limit=(np.maximum(np.abs(kx)/(pi*nx/width),np.abs(ky)/(pi*ny/length)))
    band=np.exp(-1.8*(limit/.76)**6)
    # Longer wakes from across the harbour break at a distinct angle to the
    # local breeze. Avoid a single long fetch or a rolling high sea.
    spectrum=0.
    for angle,sharp,peak,spread,gain in [
          (1.16,6.7,.46,.28,.42),(-.61,4.6,.94,.49,.70),
          (2.43,2.25,1.66,.44,.53),(-2.3,4.8,2.03,.33,.43)]:
        dot=(kx*cos(angle)+ky*sin(angle))*invk
        power=np.exp(sharp*(dot-1.)-.5*(np.log(k/peak)/spread)**2)
        a=(np.sqrt(power)*invk**2)*band
        a=a*(rng.normal(size=k.shape)+1j*rng.normal(size=k.shape))
        spectrum+=a*(gain/np.sqrt(np.sum(np.abs(k*a)**2)))
    spectrum[0,0]=0.
    spectrum*=nx*ny*rms/sqrt(np.sum(np.abs(k*spectrum)**2)*.5)
    speed=np.sqrt((9.81*k+7.28e-5*k**3)*np.tanh(k*10.3))+.089*ky-.165*kx
    weight=.911+.089*np.cos(.036*x-.058*y)+.091*np.cos(.112*x+.027*y)
    spectrum=spectrum.astype('complex64')
    speed=speed.astype('f')
    @lru_cache(5)
    def depth(t):
        h=np.fft.ifft2(spectrum*np.exp(-1j*speed*(t+10.7/24.))).real
        # Second-order crest asymmetry, small relative to the primary swells.
        return np.ascontiguousarray(weight*h*(1.+.74*h),dtype='f')
    def elevation(east,north,seconds):
        e,n=east-cx,north-cy
        i,j=(e*rx+n*ry+.5*width)*nx/width,(e*fx+n*fy+14.)*ny/length
        a,b=floor(i),floor(j)
        if not (0<=a<nx-1 and 0<=b<ny-1):raise ValueError('Hull outside water')
        u,v=i-a,j-b
        field=depth(round(float(seconds),8))
        return float((1.-v)*(field[b,a]*(1.-u)+field[b,a+1]*u)+v*(field[b+1,a]*(1.-u)+field[b+1,a+1]*u))
    global height_at
    height_at=elevation
    def waves(f):
        result=xy.copy()
        result[:,:,2]+=depth(round(f/24.,8))
        return result
    m=facet_material(micro)
    if animate:
        obj=surface.stage('Crosscurrents',waves,waves(frame),m,surface.grid(ny,nx),smooth=True,steps=3)
    else:
        obj=st.mesh('Crosscurrents',waves(frame).reshape((-1,3)).tolist(),surface.grid(ny,nx),m,smooth=True)
    return obj,dict(nx=nx,ny=ny,dx=width/nx,dy=length/ny,estuary_slope=rms,micro=micro,
                    rms_z_0=float(np.std(depth(0.))),moving=animate)
