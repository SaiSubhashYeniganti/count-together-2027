"""166 | Retain the 165 tide, mesh and motion. Change the light and surface only."""
from guard99 import verified
from math import sin,cos,sqrt,pi
from functools import lru_cache
import numpy as np
import studio as st
import surface,sea99,ambient4,air
import taking165 as t

def sky():
    # Moving source elevations are unnecessary in this two-second interval.
    # All light paths see the same softly mottled nocturnal sky.
    world=ambient4.dome(True)
    gain=.0123
    world.inputs['Strength'].default_value=gain
    graph=st.S.world.node_tree
    gradient=next(n for n in graph.nodes if n.type=='VALTORGB')
    for el,color in zip(gradient.color_ramp.elements,
                        ('B79B82','887672','56596A','303C53','202635')):
        el.color=st.ink(color)
    fade=next(n for n in graph.nodes if n.type=='MAP_RANGE')
    fade.inputs['From Max'].default_value=-.309
    # Broken, shallow cloud above the southern bank. Long axes run along
    # the horizon. The same low sky lights metal, glass and the river.
    new,link=graph.nodes.new,graph.links.new
    direction=new('ShaderNodeTexCoord').outputs['Normal']
    mapping=new('ShaderNodeVectorMath'); mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=(1.88,1.65,4.21)
    link(direction,mapping.inputs[0])
    clouds=new('ShaderNodeTexNoise')
    clouds.inputs['Scale'].default_value=2.49
    clouds.inputs['Detail'].default_value=6.7
    clouds.inputs['Roughness'].default_value=.578
    clouds.inputs['Distortion'].default_value=.279
    link(mapping.outputs[0],clouds.inputs['Vector'])
    amount=new('ShaderNodeMapRange')
    amount.inputs['From Min'].default_value=.362
    amount.inputs['From Max'].default_value=.69
    amount.inputs['To Max'].default_value=.364
    amount.clamp=True
    link(clouds.outputs['Fac'],amount.inputs[0])
    grey=new('ShaderNodeMixRGB'); grey.blend_type='ADD'
    link(amount.outputs[0],grey.inputs[0])
    link(world.inputs[0].links[0].from_socket,grey.inputs[1])
    # Low broken cloud catches warmth from the riverside. The upper
    # surface reflected in curved glass and in the troughs stays cooler.
    tint=new('ShaderNodeMixRGB')
    link(fade.outputs[0],tint.inputs[0])
    tint.inputs[1].default_value=st.ink('94735D')
    tint.inputs[2].default_value=st.ink('435270')
    link(tint.outputs[0],grey.inputs[2])
    link(grey.outputs[0],world.inputs[0])
    density=.000245
    source=(.00213,.00276,.00458)
    mist=air.air(True,density,source)
    mist.location=(0.,704.,167.)
    mist.scale=(.702,.394,.414)
    return dict(world_gain=gain,extinction_per_m=density,source=source,
                boundary_m=tuple(mist.location),scaling=tuple(mist.scale))

def short_wave_response(water):
    """Dress only the unresolved air/water interface. No painted light paths.

    The carrier waves are still the 165 FFT. Retain every phase, direction
    and velocity of sea99's short waves as well. Vary the local response to
    that wind over longer, oblique bands of rough and sheltered water.
    """
    nt=water.node_tree
    new,link=nt.nodes.new,nt.links.new
    bs=nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=st.ink('030609')
    rough=bs.inputs['Roughness']
    # Use exactly the moving fetch coordinates of sea99. The additional
    # texture has no clock, keyframes, displacement or camera dependence.
    breeze=next(n for n in nt.nodes if n.type=='TEX_NOISE')
    adv=breeze.inputs['Vector'].links[0].from_socket
    def axis(vector):
        q=new('ShaderNodeVectorMath')
        q.operation='DOT_PRODUCT'
        link(adv,q.inputs[0])
        q.inputs[1].default_value=vector
        return q.outputs['Value']
    oblique=new('ShaderNodeCombineXYZ')
    link(axis((.0163,-.0065,0.)),oblique.inputs[0])
    link(axis((.0182,.0458,0.)),oblique.inputs[1])
    oblique.inputs[2].default_value=.829
    patch=new('ShaderNodeTexNoise')
    patch.inputs['Scale'].default_value=1.
    patch.inputs['Detail'].default_value=3.43
    patch.inputs['Roughness'].default_value=.547
    patch.inputs['Distortion'].default_value=.089
    link(oblique.outputs[0],patch.inputs['Vector'])
    def respond(lo,hi):
        q=new('ShaderNodeMapRange')
        q.inputs['From Min'].default_value=.341
        q.inputs['From Max'].default_value=.668
        q.inputs['To Min'].default_value=lo
        q.inputs['To Max'].default_value=hi
        q.clamp=True
        link(patch.outputs['Fac'],q.inputs['Value'])
        return q.outputs[0]
    # Water between gusts reflects tiny hard fragments. In the more
    # exposed patches these spread sideways, crossing other highlights.
    # Apply this to the short ripple slope alone, never to the mesh normal.
    unit=bs.inputs['Normal'].links[0].from_node
    total=unit.inputs[0].links[0].from_node
    if unit.operation!='NORMALIZE' or total.operation!='ADD':
        raise ValueError('Expected the original sea99 facet directions')
    slope=total.inputs[1]
    wind=new('ShaderNodeCombineXYZ')
    link(respond(.77,1.68),wind.inputs[0])
    link(respond(.72,1.18),wind.inputs[1])
    wind.inputs[2].default_value=1.
    change=new('ShaderNodeVectorMath')
    change.operation='MULTIPLY'
    link(slope.links[0].from_socket,change.inputs[0])
    link(wind.outputs[0],change.inputs[1])
    link(change.outputs[0],slope)
    # These shorter wavelengths are integrated into the microfacet lobe.
    # Keep the dielectric Fresnel response and IOR of the real interface.
    chop=new('ShaderNodeMath')
    chop.operation='MULTIPLY'
    link(rough.links[0].from_socket,chop.inputs[0])
    link(respond(.434,1.16),chop.inputs[1])
    link(chop.outputs[0],rough)

def river():
    # Repeat-free physical region from the foreground blind edge to beneath
    # the quay. The deeper tide runs obliquely, crossing the wind trains.
    verified()
    width,length=534.,421.
    nx,ny=1024,800
    x,y=np.meshgrid(np.linspace(-width/2,width/2,nx,endpoint=False,dtype='f'),
                    np.linspace(47.,47.+length,ny,endpoint=False,dtype='f'))
    base=np.stack([x,y,np.full_like(x,-t.PUPIL[2])],axis=-1)
    fx,fy=np.meshgrid(2*pi*np.fft.fftfreq(nx,d=width/nx),2*pi*np.fft.fftfreq(ny,d=length/ny))
    k=np.maximum(.001,np.hypot(fx,fy))
    roll=np.exp(-1.6*(k/4.17)**6)
    rng=np.random.default_rng(1151374)
    spec=0.
    # The principal train runs across the flow. Longer crests reflect
    # fragments of the bank, with a weaker cross sea interrupting them.
    trains=[(1.59,8.7,.464,.415,.45),(-1.41,7.14,1.011,.493,.463),
            (.42,3.24,1.726,.428,.399),(1.74,5.7,2.441,.441,.383),
            (-2.36,4.67,1.177,.48,.347),(.86,15.2,.748,.283,.278),
            (-.89,5.32,2.903,.307,.285)]
    for theta,sharp,peak,octaves,strength in trains:
        cosine=(fx*cos(theta)+fy*sin(theta))/k
        band=np.exp(sharp*(cosine-1.)-.5*(np.log(k/peak)/octaves)**2)
        phase=rng.normal(size=k.shape)+1j*rng.normal(size=k.shape)
        a=(np.sqrt(band)/(k*k))*phase*roll
        spec+=a*(strength/np.sqrt(np.sum(np.abs(k*a)**2)))
    spec[0,0]=0.
    rms=.049
    spec*=nx*ny*rms/sqrt(np.sum(np.abs(k*spec)**2)*.5)
    spec=spec.astype('complex64')
    omega=(np.sqrt(9.81*k*np.tanh(k*6.45))-.861*fx+.156*fy).astype('f')
    # Small sheltered stretches under the pier break up longer highlights.
    edge=(x*np.sin(t.ANGLE)-(y-t.DEPTH)*np.cos(t.ANGLE))
    damp=np.clip((edge+16.)/29.,.34,1.)
    pressure=(.884+.144*np.cos(.044*x-.026*y)+.132*np.cos(.127*x+.048*y)+
              .077*np.cos(.232*x-.079*y))*damp
    # A low diagonal disturbance from earlier traffic crosses the flowing
    # field. Its component wavelengths propagate at their own phase speeds,
    # with the group advancing more slowly, leaving dark water between them.
    bearing=.435*x+.9004*y
    along=.9004*x-.435*y
    bend=bearing+.0028*(along+39.)**2
    @lru_cache(6)
    def elevation(j):
        time=(j-120.)/24.
        wave=np.fft.ifft2(spec*np.exp(-1j*omega*time)).real
        wake=np.exp(-((bend-146.-1.67*time)/13.6)**2-((along+59.)/76.)**2)
        residual=.0158*np.cos(.866*bend-2.91*time)+.0067*np.sin(1.378*bend-3.67*time)
        return np.asarray(pressure*wave*(1.+.746*wave)+wake*residual,dtype='f')
    def waves(j):
        v=base.copy()
        v[:,:,2]+=elevation(j)
        return v
    water=sea99.facet_material(.502)
    short_wave_response(water)
    surface.stage('The last two seconds on the Thames',waves,waves(120.),water,
                  surface.grid(ny,nx),smooth=True,steps=3)
    return dict(width_m=width,length_m=length,grid=(nx,ny),tide_z_m=-t.PUPIL[2],
                wave_slope=rms,perturbation=.502,current_m_s=(-.861,.156),
                trains=trains,microfacet_roughness_scale=(.434,1.16),oblique_wake=True,
                short_wave_slope_scales=((.77,1.68),(.72,1.18)),
                surface='165 geometry and phases, wind-dependent roughness and short-wave normal',
                initial_height_std_m=float(np.std(elevation(120.))),
                shutter_shape_keys=5,stable_seed=1151374)
