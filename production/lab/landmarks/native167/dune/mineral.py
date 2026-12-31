"""167, native 1080 finish for lake113rise.

A physically fixed location drives every change in surface response. There
are no screen-space selections. The Burj light animation stays in light13.
The only post change here is an energy-preserving adjustment of a whole-lens
scatter kernel in linear light, before AgX. See dubai.py for exposure.
"""
import os,sys
from pathlib import Path
if (sys.platform!='linux' or os.environ.get('NY27_PROVIDER')!='Modal' or
        not os.getenv('MODAL_TASK_ID') or not os.getenv('NY27_CLOUD_GPU','').startswith('GPU-')
        or not Path('/dev/nvidiactl').is_char_device()):
    raise RuntimeError('Verified Modal GPU required. Stop and notify owner.')

from functools import lru_cache
from collections import Counter
from math import sin, cos
import bpy
import numpy as np


@lru_cache(2)
def optics(h,w,width):
    # An appreciable shoulder close to the source, a smaller atmospheric wing.
    # DC gain = 1. The caller pads by 186 pixels to protect frame boundaries.
    s=np.fft.fftfreq(h)[:,None]**2+np.fft.rfftfreq(w)[None,:]**2
    def g(r):
        return np.exp(-2.*np.pi**2*s*(r*width)**2)
    # Native sensor core. Keep the angular extent and energy of every scatter wing.
    return (.912*g(.35)+.048*g(1.34*3)+.025*g(4.9*3)+.015*g(15.*3)).astype('f')


class Surface:
    def __init__(self,m,bs):
        self.new=m.node_tree.nodes.new
        self.link=m.node_tree.links.new
        self.i=bs.inputs

    def field(self,scales,detail=2.4):
        # Scales in inverse world metres. Even the finest variation should hold
        # over a pixel or more on the specific face at the approved distance.
        geo=self.new('ShaderNodeNewGeometry')
        scale=self.new('ShaderNodeVectorMath')
        scale.operation='MULTIPLY'
        scale.inputs[1].default_value=scales
        self.link(geo.outputs['Position'],scale.inputs[0])
        tex=self.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value=1.
        tex.inputs['Detail'].default_value=detail
        tex.inputs['Roughness'].default_value=.526
        self.link(scale.outputs[0],tex.inputs['Vector'])
        return tex.outputs['Fac']

    def band(self,field,dark,bright):
        ramp=self.new('ShaderNodeValToRGB')
        low,high=ramp.color_ramp.elements
        low.position=.285
        high.position=.715
        low.color=(*dark,1.)
        high.color=(*bright,1.)
        self.link(field,ramp.inputs['Fac'])
        return ramp.outputs['Color']

    def range(self,field,a,b):
        n=self.new('ShaderNodeMapRange')
        n.clamp=True
        n.inputs['From Min'].default_value=.276
        n.inputs['From Max'].default_value=.724
        n.inputs['To Min'].default_value=a
        n.inputs['To Max'].default_value=b
        self.link(field,n.inputs[0])
        return n.outputs[0]

    def modulate(self,field,dark,bright,port='Base Color'):
        # Preserve all linked original mineral veins or thin-film colour.
        sock=self.i[port]
        mix=self.new('ShaderNodeVectorMath')
        mix.operation='MULTIPLY'
        if sock.is_linked:
            self.link(sock.links[0].from_socket,mix.inputs[0])
        else:
            mix.inputs[0].default_value=sock.default_value[:3]
        self.link(self.band(field,dark,bright),mix.inputs[1])
        self.link(mix.outputs[0],sock)

    def metal(self,hero):
        # Panels on the tower are several metres tall. Let the grain survive
        # as softly changing reflection width on elongated brushed sections.
        n=self.field((.235,.235,.069) if hero else (.86,.86,.215))
        rough=self.i['Roughness']
        r=rough.default_value
        self.link(self.range(n,.65*r,1.17*r),rough)
        self.modulate(n,(.915,.94,.96) if hero else (.73,.78,.84),
                        (1.12,1.135,1.14) if hero else (1.19,1.26,1.31))
        if not hero:
            self.i['Emission Strength'].default_value*=.71
        if 'Anisotropic IOR Level' in self.i:
            self.i['Anisotropic IOR Level'].default_value=.225
            tan=self.new('ShaderNodeVectorMath')
            tan.operation='CROSS_PRODUCT'
            self.link(self.new('ShaderNodeNewGeometry').outputs['Normal'],tan.inputs[0])
            tan.inputs[1].default_value=(.002,.001,1.)
            unit=self.new('ShaderNodeVectorMath')
            unit.operation='NORMALIZE'
            self.link(tan.outputs[0],unit.inputs[0])
            self.link(unit.outputs[0],self.i['Tangent'])

    def masonry(self,key):
        # Lighter fossil beds alternating with honey-coloured calcite.
        # Keep each real shadow break, joint, bevel and substrate bump.
        n=self.field((.47,.47,1.62))
        self.modulate(n,(.63,.706,.88),(1.033,1.34,1.87))
        self.link(self.range(n,.57,.84),self.i['Roughness'])
        self.i['Emission Strength'].default_value*=.56
        self.i['Metallic'].default_value=.004

    def warm_edge(self):
        n=self.field((.126,.126,.289))
        # Small, brighter lengths of trim must still catch the eye. A whole
        # storey of evenly emitting amber panel reads like a luminous box.
        self.modulate(n,(.18,.205,.29),(1.31,1.41,1.62),'Emission Color')
        self.link(self.range(n,.206,.376),self.i['Roughness'])

    def window(self):
        n=self.field((.14,.14,.29),1.7)
        self.modulate(n,(.71,.78,.865),(1.39,1.34,1.23))
        rough=self.i['Roughness']
        r=rough.default_value
        self.link(self.range(n,.63*r,1.11*r),rough)
        self.i['Emission Strength'].default_value*=.83

    def reflecting_panes(self):
        # Linked nodes include the original panel-specific bow and Fresnel.
        # The lobe width varies at the scale of installation courses only.
        n=self.field((.119,.119,.156),1.8)
        rough=self.i['Roughness']
        r=rough.default_value
        self.link(self.range(n,.77*r,1.32*r),rough)
        self.modulate(n,(.882,.92,.93),(1.115,1.105,1.077),'Color')

    def lake(self):
        # The existing 26 wave trains, drift, moving mesh and sky reflections
        # still drive the surface. Treat the dark body return separately from
        # the reflected light. It vanishes towards a grazing ray.
        self.i['Base Color'].default_value=(.0065,.054,.056,1.)
        rough=self.i['Roughness']
        prior=rough.links[0].from_socket
        scale=self.new('ShaderNodeMath')
        scale.operation='MULTIPLY_ADD'
        self.link(prior,scale.inputs[0])
        scale.inputs[1].default_value=1.315
        scale.inputs[2].default_value=-.027
        self.link(scale.outputs[0],rough)
        fresnel=self.new('ShaderNodeFresnel')
        fresnel.inputs['IOR'].default_value=1.333
        self.link(self.i['Normal'].links[0].from_socket,fresnel.inputs['Normal'])
        body=self.new('ShaderNodeMath')
        body.operation='SUBTRACT'
        body.inputs[0].default_value=1.
        self.link(fresnel.outputs[0],body.inputs[1])
        self.i['Emission Color'].default_value=(.00148,.00432,.00411,1.)
        self.link(body.outputs[0],self.i['Emission Strength'])


CORNER={'wadi','wadi lime','wadi ochre','wadi grain','wadi shade',
        'limestone return','sandstone','beach stone','sandstone edge'}
CLADDING={'Folded 316L','Polished rail','Mirror bead','Cap stainless',
          'Clear anodised frame','Embossed spandrel','Brushed cowl','Spire cassette',
          'Brushed return on blade','Crown folded edge','Rolled stainless lip',
          'Return at shoulder','Mast rolled steel','Rolled anodised return'}
RAILS={'bronze','brass','washed brass','bronze frame','brushed chrome',
       'tower silver','arcade bronze','quay brass','stainless','case bronze',
       'steel return','nickel','silver','black bronze','antique','store rail'}
TRIM={'gold reveal','arcade champagne','arcade amber','lit rail','gilded frame',
      'lit recess','rib uplight','rib glint','gold seam','rib inset','fold lining',
      'shop filament','champagne','hotel seam','crown brass','cut metal','rib 5'}
WINDOWS={'glass','slate window','tower pane','souk pane','warm glass','tower rail',
         'shopfront','arcade glazing','showcase glazing','shaded guard','tower slate',
         'tower smoke','bronze glass','grey mirror','tower pane','sun glass'}


def install(lake,glass):
    changes=Counter()
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree:
            continue
        if m.name.startswith('BK | Solar silver 0') and m.name[-1] in '01234':
            bs=next(n for n in m.node_tree.nodes
                    if n.bl_idname in ('ShaderNodeBsdfAnisotropic','ShaderNodeBsdfGlossy')
                    and n.outputs[0].is_linked)
            Surface(m,bs).reflecting_panes()
            changes['vision glass']+=1
            continue
        bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if bs is None:
            continue
        s=Surface(m,bs)
        if m.name.startswith('BK | ') and m.name[5:] in CLADDING:
            s.metal(True)
            changes['tower steel']+=1
        elif m.name.startswith('Dubai · '):
            key=m.name.split(' · ')[-1]
            if key in CORNER:
                s.masonry(key)
                changes['limestone']+=1
            elif key in RAILS:
                s.metal(False)
                changes['shop metal']+=1
            elif key in WINDOWS:
                s.window()
                changes['coated glass']+=1
            elif key in TRIM:
                s.warm_edge()
                changes['lit trim']+=1
    Surface(lake,lake.node_tree.nodes['Principled BSDF']).lake()
    if changes['vision glass']!=5 or changes['tower steel']<8 or changes['limestone']<5:
        raise RuntimeError('Wrong surface inventory')

    # Existing wall-wash fixtures on the Souk side alone. The grouping is
    # in fixed site coordinates. Closely spaced lamps share colour ballast.
    for lamp in bpy.data.objects:
        if lamp.type!='LIGHT' or not any(c.name.startswith('Dubai · Downtown') for c in lamp.users_collection):
            continue
        x,y,z=lamp.location
        if not (243.<x<292. and -239.<y<-201. and .02<z<26.):
            continue
        light=lamp.data
        r,g,b=light.color
        if r<.801 or b>.544 or g>.863:
            continue
        strip=.5+.5*cos(.525*x-.267*y+.683*z)
        factor=(.53+.51*strip) if light.type=='SPOT' else (.74+.439*strip)
        light.energy*=factor
        t=.039+.168*strip
        light.color=(r,g+(r-g)*t,b+(r-b)*t*.68)
        changes['souk fixtures']+=1
    glass.psf=optics
    print('READY materials',dict(changes),flush=True)
    return dict(changes)
