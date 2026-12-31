"""Sydney 166. Light and finish in metres on the existing 09 scene only."""
import bpy
import studio as st
from math import sin,radians
from guard99 import verified,GPU


def mapped(g,src,a,b,lo=.29,hi=.71):
    n=g.nodes.new('ShaderNodeMapRange')
    n.clamp=True
    for key,val in [('From Min',lo),('From Max',hi),('To Min',a),('To Max',b)]:
        n.inputs[key].default_value=val
    g.links.new(src,n.inputs[0])
    return n.outputs[0]


def variation(g,pos,scale,detail,rough,dist=0.):
    v=g.nodes.new('ShaderNodeVectorMath')
    v.operation='MULTIPLY'
    g.links.new(pos,v.inputs[0])
    v.inputs[1].default_value=scale
    n=g.nodes.new('ShaderNodeTexNoise')
    g.links.new(v.outputs[0],n.inputs['Vector'])
    for key,val in [('Scale',1.),('Detail',detail),('Roughness',rough),('Distortion',dist)]:
        n.inputs[key].default_value=val
    return n.outputs[0]


def mix(g,weight,a,b):
    # Scalar modulation for a correlated roughness and pigment field.
    n=g.nodes.new('ShaderNodeMath')
    n.operation='MULTIPLY'
    g.links.new(a,n.inputs[0])
    n.inputs[1].default_value=weight
    m=g.nodes.new('ShaderNodeMath')
    m.operation='MULTIPLY_ADD'
    g.links.new(b,m.inputs[0])
    m.inputs[1].default_value=1.-weight
    g.links.new(n.outputs[0],m.inputs[2])
    return m.outputs[0]


def cap(m,key,r0,r1,tone,depth):
    # All coordinates belong to the rigid hull. Along the transom, grain
    # runs port to starboard (+Y). At the lens the broad wear covers ~8–25
    # pixels. Finer pores belong in reflection width, not rusty black lines.
    g=m.node_tree
    new,link=g.nodes.new,g.links.new
    p=g.nodes['Principled BSDF'].inputs
    pos=new('ShaderNodeTexCoord').outputs['Object']
    timber=key in ('teak','cedar')
    metal=key in ('brass','chrome','aluminium','darkmetal')
    area=variation(g,pos,(3.21,3.28,6.81),2.12,.48)
    if timber:
        veins=variation(g,pos,(84.,2.45,96.),3.35,.57,.28)
        grain=variation(g,pos,(12.,1.69,18.),2.1,.53,.19)
        dye=mix(g,.67,grain,veins)
        mask=mix(g,.59,area,dye)
        p['Coat Weight'].default_value=.358
    else:
        veins=variation(g,pos,(37.,6.31,57.) if metal else (31.,23.,49.),2.55,.49,.042)
        mask=mix(g,.76,area,veins)
        dye=mask
    # Linked brightness and gloss vary in opposite directions on varnish
    # and oxidised metal. The metal's remaining bright islands are smoother.
    tint=new('ShaderNodeValToRGB')
    original=p['Base Color'].default_value[:3]
    for elt,val,stop in zip(tint.color_ramp.elements,tone,(.321,.679)):
        elt.position=stop
        elt.color=tuple(min(1.,x*val) for x in original)+(1.,)
    link(dye,tint.inputs[0])
    link(tint.outputs[0],p['Base Color'])
    link(mapped(g,mask,r1,r0,.34,.665),p['Roughness'])
    if not metal:
        link(mapped(g,mask,max(.084,r0*.64),r1*.79,.32,.68),p['Coat Roughness'])
    # Broad rolled profile catches a pooled return, a second finer scale
    # only roughens the reflected image. No change to silhouette or mesh.
    normal=None
    for field,distance,strength in [(area,depth,.56),(veins,depth*.21,.31)]:
        bump=new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=distance
        bump.inputs['Strength'].default_value=strength
        link(field,bump.inputs['Height'])
        if normal is not None:
            link(normal,bump.inputs['Normal'])
        normal=bump.outputs['Normal']
    link(normal,p['Normal'])
    if not metal:
        link(normal,p['Coat Normal'])


def aft(near):
    rows=[
        ('gunwale',.176,.394,(.55,1.14),.0035),
        ('teak',.231,.523,(.29,1.75),.0022),
        ('cedar',.213,.495,(.39,1.62),.0019),
        ('aluminium',.124,.314,(.67,1.28),.0014),
        ('brass',.159,.409,(.56,1.15),.0013),
        ('chrome',.081,.218,(.82,1.22),.0008),
        ('darkmetal',.227,.426,(.68,1.27),.0016),
        ('vinyl',.296,.611,(.58,1.22),.0025),
        ('slate',.218,.498,(.64,1.28),.0038)]
    for key,lo,hi,tone,depth in rows:
        cap(near._MAT[key],key,lo,hi,tone,depth)
    # Upholstery is under tension between existing vertical welts. Do not
    # replace its weave. Uneven compression is visible above the blur circle.
    for key in ('weathercloth','bound','marine'):
        g=near._MAT[key].node_tree
        p=g.nodes['Principled BSDF'].inputs
        pos=g.nodes.new('ShaderNodeTexCoord').outputs['Object']
        f=variation(g,pos,(8.14,5.07,13.22),2.53,.57,.31)
        previous=p['Normal'].links[0].from_socket
        b=g.nodes.new('ShaderNodeBump')
        b.inputs['Distance'].default_value=.0092
        b.inputs['Strength'].default_value=.65
        g.links.new(f,b.inputs['Height'])
        g.links.new(previous,b.inputs['Normal'])
        g.links.new(b.outputs['Normal'],p['Normal'])
        g.links.new(mapped(g,f,.523,.837),p['Roughness'])
        p['Sheen Weight'].default_value=.132
        p['Sheen Roughness'].default_value=.592
        p['Sheen Tint'].default_value=(.258,.287,.329,1.)
    # Recesses are narrow, shielded deck lamps, never camera fills. Pull
    # back the strong blue rectangle and soften the hot central return.
    for name,power,width,warm in [('Recess 0',.637,.641,(1.,.591,.337)),
                                  ('Recess 1',.576,.822,(.733,.877,1.)),
                                  ('Recess 2',.857,.753,(1.,.635,.358)),
                                  ('Port return',.782,.824,(1.,.574,.273))]:
        d=bpy.data.lights['Near 102 | '+name]
        d.energy*=power
        d.size*=width
        d.color=warm
    # The deck return supplies the lateral gradients on polished fittings.
    # Keep both sources parented to the cat so the rail glints move with
    # its yaw and roll. Both are narrow compared with the padded faces.
    specs=[
        ('Warm return from the aft stair',(-2.12,.83,4.67),(-.72,-.263,4.225),.472,'FFD4A2',(.441,.052)),
        ('Side return from the gangway',(-1.85,-2.24,4.111),(-.72,-.607,4.22),.391,'BED7EB',(.337,.048))]
    # Two small reflections from the covered deck, aligned with the
    # existing outer rolled rail. The upper one is interrupted by turn-down
    # at the end of the teak. Leave most of the edge in silhouette.
    specs.extend([
        ('Aft stair step return',(-1.236,.162,5.12),(-.722,.162,4.265),.491,'FFE1B1',(.523,.046)),
        ('Edge of the covered landing',(-1.38,-.978,4.901),(-.721,-.965,4.188),.355,'C4DDFA',(.217,.036))])
    # Light grazes the waxed finish of the teak. Existing varnish carries
    # the broader glints, the exposed rolled metal returns the brightest one.
    for name,a,b,w,c,s in specs:
        o=st.area(name,a,b,w,c,s,parent=near._O['right'])
        o.data.spread=radians(82.)
    return dict(finishes=rows,lights=specs)


def interior(m,factor):
    # Model independently fed gallery bays along the House's existing 13°
    # survey axis. Use the actual light source, so a dark bay also reflects
    # on the water. This is stable under motion and through the glazing.
    g=m.node_tree
    new,link=g.nodes.new,g.links.new
    for n in list(g.nodes):
        if n.type not in ('EMISSION','BSDF_PRINCIPLED'):
            continue
        s=n.inputs['Strength' if n.type=='EMISSION' else 'Emission Strength']
        level=s.default_value
        if not level or s.is_linked:
            continue
        p=new('ShaderNodeNewGeometry').outputs['Position']
        v=new('ShaderNodeVectorMath')
        v.operation='DOT_PRODUCT'
        link(p,v.inputs[0])
        v.inputs[1].default_value=(-.183,.778,0.)
        index=new('ShaderNodeMath')
        index.operation='FLOOR'
        link(v.outputs['Value'],index.inputs[0])
        rnd=new('ShaderNodeTexWhiteNoise')
        rnd.noise_dimensions='1D'
        link(index.outputs[0],rnd.inputs['W'])
        dim=mapped(g,rnd.outputs[0],factor[0]*level,factor[1]*level,.086,.941)
        link(dim,s)


def plaza(h):
    interior(h.silk,(.078,1.68))
    interior(h.spill,(.18,1.41))
    for m in h.glasslit:
        interior(m,(.158,1.68))
    # Preserve the number, existing lid material, sail wash and amber roll.
    # Resolve some seats of light below the terrace without raising the
    # global black point or rigging the city as an array of equal dots.
    counts={}
    for o in list(bpy.data.objects):
        if o.type!='LIGHT':
            continue
        for name,gain,swing in [('Broadwalk lamp',3.31,1.29),('Bennelong service gate',2.68,.72),
                                ('Lamp on public side',2.59,.85),('Return under the rail',1.74,1.16)]:
            if o.name.startswith(name):
                o.data.energy*=gain+swing*sin(.489*o.location.y+1.37*o.location.x)
                counts[name]=counts.get(name,0)+1
    for o in list(bpy.data.objects):
        if not o.name.startswith('Opal lamp on the Broadwalk'):
            continue
        # Each installed fitting gets a separate radiance. Their positions
        # and colours are inherited by lamp. Preserve the darkest shades.
        if o.data.users>1:
            o.data=o.data.copy()
        m=o.data.materials[0].copy()
        o.data.materials[0]=m
        for n in m.node_tree.nodes:
            if n.type=='EMISSION':
                s=n.inputs['Strength']
                phase=sin(o.location.y*.845+o.location.x*.384)
                if s.default_value>1.:
                    s.default_value*=2.08+phase*.912
    return counts


def apply(h,near):
    if verified()!=GPU:
        raise RuntimeError('Modal identity changed')
    st.before_exposure()
    if near._GLOBAL['phones']:
        raise RuntimeError('A clean foreground is mandatory')
    return dict(boat=aft(near),plaza=plaza(h),estuary='two correlated wind fields, full sea99 heave')
