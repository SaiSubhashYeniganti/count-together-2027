"""Harbour air and lake under real 3D buildings. No mapped sky or water."""
from pathlib import Path
import sys,os
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not Path('/dev/nvidiactl').exists():raise SystemExit('Cloud GPU required')
import numpy as np
import bpy
from math import *
import studio as st,surface

def dome(harbour=False):
    bg=st.sky('89B6F6',.10)
    tr=st.S.world.node_tree
    n=tr.nodes.new;lk=tr.links.new
    coord=n('ShaderNodeTexCoord')
    split=n('ShaderNodeSeparateXYZ')
    lk(coord.outputs['Normal'],split.inputs[0])
    h=n("ShaderNodeMapRange");h.inputs['From Min'].default_value=0.
    h.inputs['From Max'].default_value= -.139 if harbour else -.824
    h.inputs['To Min'].default_value=.005
    h.inputs['To Max'].default_value=.99
    lk(split.outputs['Z'],h.inputs['Value'])
    stops=[(0,'C2B5A6'),(.135,'957D78'),(.32,'676576'),(.6,'39475D'),(1.,'202940')] if not harbour else [(0,'9D91A3'),(.16,'5F6070'),(.365,'425276'),(.65,'35496F'),(1.,'2B3957')]
    gradient=n('ShaderNodeValToRGB')
    el=gradient.color_ramp.elements
    for ind,(k,c) in enumerate(stops):
        p=el[ind] if ind<2 else el.new(k)
        p.position=k
        p.color=st.ink(c)
    gradient.color_ramp.interpolation='B_SPLINE'
    lk(h.outputs[0],gradient.inputs[0])
    noise=n('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=4.28
    noise.inputs['Detail'].default_value=7.
    noise.inputs['Roughness'].default_value=.58
    mapping=n("ShaderNodeVectorMath");mapping.operation="MULTIPLY"
    mapping.inputs[1].default_value=(.67,1.2,4.7)
    lk(coord.outputs['Normal'],mapping.inputs[0])
    lk(mapping.outputs[0],noise.inputs['Vector'])
    g=n('ShaderNodeMixRGB')
    g.blend_type='MULTIPLY'
    lk(gradient.outputs[0],g.inputs[1])
    lk(noise.outputs[0],g.inputs[2])
    g.inputs[0].default_value=.608 if harbour else .205
    lk(g.outputs[0],bg.inputs[0])
    bg.inputs['Strength'].default_value=.087 if harbour else .255
    return bg

def water(camera,aim,harbour=False,moving=False,frame=0,slope=None):
    # Finite-depth broad wind and a shorter cross-train. The small end is
    # rolled off before the central geometry runs out of resolution.
    nx,ny=((784,1408) if moving else (716,1200)) if harbour else ((928,656) if moving else (816,448))
    width,length=(465.,max(740.,hypot(camera[0],camera[1])+215.)) if harbour else (540.,315.)
    sea=0. if harbour else -1.35
    if slope is None:slope=.072 if harbour else .0367
    rng=np.random.default_rng(642 if harbour else 934)
    cx,cy=camera[:2]
    v=aim[0]-cx,aim[1]-cy
    fx,fy=(float(i)/hypot(*v) for i in v)
    rx,ry=fy,-fx
    x,y=np.meshgrid(np.linspace(-width/2,width/2,nx,endpoint=False),
                      np.linspace(-14,length-14,ny,endpoint=False))
    xy=np.stack([cx+fx*y+rx*x,cy+fy*y+ry*x,np.zeros_like(x)+sea],axis=2).astype('f')
    kx,ky=np.meshgrid(2*pi*np.fft.fftfreq(nx,d=width/nx),2*pi*np.fft.fftfreq(ny,d=length/ny))
    k=np.maximum(.001,np.hypot(kx,ky))
    ux,uy=kx/k,ky/k
    h=0.
    peaks=[(1.1,1.7,.63,.49,.34),(-.4,2.4,1.94,.53,.563),(2.4,1.61,2.93,.38,.37),(-2.6,2.6,3.78,.52,.274)]
    for angle,sharp,peak,spread,gain in peaks:
        dot=ux*cos(angle)+uy*sin(angle)
        if not harbour:peak*=1.42
        power=np.exp(sharp*(dot-1.)-.5*(np.log(k/peak)/spread)**2)
        a=(np.sqrt(power)/k**2)*np.exp(-(k/(pi*nx/width*.816))**6)
        a=a*(rng.normal(size=k.shape)+1j*rng.normal(size=k.shape))
        h+=a*(gain/np.sqrt(np.sum(np.abs(k*a)**2)))
    h[0,0]=0.
    h*=nx*ny*slope/sqrt(np.sum(np.abs(k*h)**2)*.5)
    speed=np.sqrt(9.81*k*np.tanh(k*(8.7 if harbour else 1.612)))
    speed+=.134*ky-.321*kx if harbour else -.027*ky+.056*kx
    # Slowly varying changes of fetch at the edge. Never repeat a tile.
    weight=.83+.106*np.cos(.036*x-.058*y)+.105*np.cos(.112*x+.027*y)
    # One physical sheet. Evaluate the same height field for each
    # buoyancy sample and the shutter positions of the rendered surface.
    from functools import lru_cache
    @lru_cache(3)
    def depth(t):
        return weight*np.fft.ifft2(h*np.exp(-1j*speed*(t+10.7/24.))).real
    def elevation(east,north,seconds):
        ie,inorth=east-cx,north-cy
        i=(ie*rx+inorth*ry+.5*width)*nx/width
        j=(ie*fx+inorth*fy+14.)*ny/length
        a,b=floor(i),floor(j)
        if not (0<=a<nx-1 and 0<=b<ny-1):
            raise ValueError('Hull outside sheet')
        u,v=i-a,j-b
        field=depth(round(float(seconds),8))
        top=field[b,a]*(1.-u)+field[b,a+1]*u
        bottom=field[b+1,a]*(1.-u)+field[b+1,a+1]*u
        return float(sea+top*(1.-v)+bottom*v)
    global height_at
    height_at=elevation
    def waves(f):
        result=xy.copy()
        result[:,:,2]+=depth(round(f/24.,8))
        return result
    mat=st.pbr('Broken light' if harbour else 'Lake at rest','050F1A' if harbour else '071819',.091 if harbour else .066)
    g=mat.node_tree;N=g.nodes.new;L=g.links.new
    p=g.nodes['Principled BSDF']
    p.inputs['IOR'].default_value=1.333
    pos=N('ShaderNodeTexCoord')
    uv=N('ShaderNodeVectorMath');uv.operation='MULTIPLY'
    uv.inputs[1].default_value=(1.,1.526,.01)
    L(pos.outputs['Object'],uv.inputs[0])
    n=N('ShaderNodeTexNoise')
    n.noise_dimensions='4D';n.inputs['Scale'].default_value=2.183 if harbour else 2.963
    n.inputs['Detail'].default_value=2.09
    n.inputs['Roughness'].default_value=.327
    L(uv.outputs[0],n.inputs['Vector'])
    bump=N('ShaderNodeBump');bump.inputs['Strength'].default_value=.263
    bump.inputs['Distance'].default_value=.0381 if harbour else .022
    L(n.outputs[0],bump.inputs['Height']);L(bump.outputs[0],p.inputs['Normal'])
    if moving:
        n.inputs['W'].driver_add('default_value').driver.expression='frame*0.048'
        return surface.stage('Crossing wash',waves,waves(frame),mat,surface.grid(ny,nx),smooth=True,steps=3)
    n.inputs['W'].default_value=frame*.048
    return st.mesh('Water',waves(frame).reshape((-1,3)).tolist(),surface.grid(ny,nx),mat,smooth=True)

def distant_haze(density=.00018):
    material=bpy.data.materials.new("Air between buildings")
    material.use_nodes=True
    t=material.node_tree
    haze=t.nodes.new("ShaderNodeVolumeScatter")
    haze.inputs['Color'].default_value=(.842,.825,.792,1.)
    haze.inputs['Anisotropy'].default_value=.354
    haze.inputs['Density'].default_value=density
    t.links.new(haze.outputs[0],t.nodes['Material Output'].inputs['Volume'])
    for l in list(t.nodes['Material Output'].inputs['Surface'].links):t.links.remove(l)
    return st.block('Harbour atmosphere',(0.,0.,610.),(4510.,4500.,1290.),material)

