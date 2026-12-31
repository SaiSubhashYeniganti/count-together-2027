"""Wave operators. Their entire geometry lives outside the view,
behind a diffusing textile. Only projected light is photographed."""
import studio as st
from studio import *
from mathutils import Matrix
from functools import lru_cache
import json,struct
def voile(name,w,h,pos,parent=None,fold=.026,color="F7D2A3",weight=.83,seed=2,ripple=.12,open_gap=0):
    # Loom and paper. Warped thread directions follow the vertical gathers.
    m=pbr(name+' cotton',color,.791,sheen=.17)
    nodes=m.node_tree.nodes;L=m.node_tree.links.new
    N=nodes.new
    sh=nodes.get('Principled BSDF')
    coords=N('ShaderNodeTexCoord')
    texture=N('ShaderNodeTexNoise');texture.inputs['Scale'].default_value=873;texture.inputs['Detail'].default_value=2.5
    L(coords.outputs['Object'],texture.inputs[0])
    wash=N('ShaderNodeMixRGB');L(texture.outputs[0],wash.inputs[0])
    wash.inputs[1].default_value=tuple(c*.42 for c in rgb(color))+(1.,)
    wash.inputs[2].default_value=ink(color)
    L(wash.outputs[0],sh.inputs[0])
    tr=N('ShaderNodeBsdfTranslucent')
    L(wash.outputs[0],tr.inputs[0])
    mx=N('ShaderNodeMixShader')
    mx.inputs[0].default_value=weight
    L(sh.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2])
    L(mx.outputs[0],nodes['Material Output'].inputs[0])
    vs=[];fs=[];nx=231;ny=45
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx;v=j/ny
            x=(u-.5)*w;z=(v-.5)*h
            a=2*pi*(x*(6.22+.171*sin(seed)+.22*v)+.28*sin(4*x+v+seed)+.21*v+.041*sin(12*x+seed+2*v))
            y=fold*(.69*sin(a)+.272*sin(2.05*a+1.04)+.38*sin(a*.503+seed)+.3*sin(a*.276+.61*v))
            y*=1-.5*v+.31*sin(9*x+4*v+seed)
            x+=open_gap*(1-v)**1.25*cos(v*2.9)
            y+=ripple*(1-v)**2*(.056*sin(x*5+v*2+seed)+.1)
            z+=.00329*sin(x*15+seed)
            vs.append((x,y,z));a1=len(vs)-1
            if i*j:fs.append((a1-nx-2,a1-nx-1,a1,a1-1))
    o=mesh(name,vs,fs,m,smooth=True,parent=parent)
    o.location=pos
    return o
