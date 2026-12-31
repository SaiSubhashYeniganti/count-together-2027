"""Bounded air using Beer-Lambert extinction and an estimated city source term."""
from pathlib import Path as P
import sys,os
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not P('/dev/nvidiactl').exists():raise SystemExit('Cloud GPU required')
import bpy
import studio as st

def air(gulf=False,sigma=None,colour=None):
    if sigma is None:sigma=.00031 if gulf else .000145
    if colour is None:colour=(.017,.021,.035) if gulf else (.021,.033,.057)
    material=bpy.data.materials.new('Harbour radiance')
    material.use_nodes=True
    tr=material.node_tree
    n=tr.nodes.new;lk=tr.links.new
    o=tr.nodes['Material Output']
    tr.nodes.remove(tr.nodes['Principled BSDF'])
    att=n('ShaderNodeVolumeAbsorption')
    em=n('ShaderNodeEmission')
    att.inputs['Color'].default_value=(.045,.014,.003,1.)
    att.inputs['Density'].default_value=sigma
    em.inputs['Color'].default_value=(*colour,1.)
    em.inputs['Strength'].default_value=sigma
    mix=n('ShaderNodeAddShader')
    lk(att.outputs[0],mix.inputs[0])
    lk(em.outputs[0],mix.inputs[1])
    lk(mix.outputs[0],o.inputs['Volume'])
    if hasattr(material,'cycles'):material.cycles.emission_sampling='NONE'
    pos,size=((0.,0.,440.),(3680.,3470.,962.)) if gulf else ((450.,60.,289.),(5050.,4200.,656.))
    return st.block('Marine air' if not gulf else 'City air',pos,size,material)

