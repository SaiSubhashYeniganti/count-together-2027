from woodwork import *
import json
def skylight(asset="modern_buildings_night",gain=.0087,spin=.67):
    w=b.data.worlds.new('Harbour light probe');st.S.world=w
    w.use_nodes=True
    nd=w.node_tree.nodes;N=nd.new;L=w.node_tree.links.new
    n=N('ShaderNodeTexEnvironment')
    n.image=b.data.images.load(str(ROOT/'assets'/'material'/(asset+'_1k.hdr')),check_existing=True)
    t=N('ShaderNodeTexCoord')
    mapping=N('ShaderNodeMapping');mapping.inputs['Rotation'].default_value[2]=spin
    L(t.outputs['Generated'],mapping.inputs[0]);L(mapping.outputs[0],n.inputs[0])
    bg=nd['Background'];L(n.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=gain
    w.cycles_visibility.camera=False
    w.cycles_visibility.glossy=False
    w.cycles_visibility.transmission=False
    return bg
@lru_cache(None)
def data():
    return json.loads((ROOT/'motion/lens.json').read_text())
def operator(f,amount=.176,src='THE_CLOSEUP',first=1):
    # Measured operator movement applied relative to the rig before shutter integration
    if amount==0:return
    c=st.S.camera;q=c.rotation_quaternion.copy()
    frames=data()[src]
    k=f+first
    idx=max(0,min(len(frames)-2,int(k)))
    v=[(mix(x,y,sat(k-idx))-z)*amount for x,y,z in zip(frames[idx],frames[idx+1],frames[first])]
    c.location+=q@V(v[:3])
    c.rotation_quaternion=q@Euler(v[3:],'XYZ').to_quaternion()
def drops(parent,centre=(0,.073,0),w=1.52,h=1.45,n=485,seed=54):
    # In the eaves the glass stays mostly dry. Random small beads merge in the corners.
    r=random.Random(seed)
    wat=b.data.materials.new('Rain')
    wat.use_nodes=True
    tr=wat.node_tree;N=tr.nodes.new;L=tr.links.new
    mix1=N('ShaderNodeMixShader')
    transparent=N('ShaderNodeBsdfTransparent');g=N('ShaderNodeBsdfGlass')
    g.inputs['Roughness'].default_value=.041;g.inputs['IOR'].default_value=1.333
    mix1.inputs[0].default_value=.556
    L(transparent.outputs[0],mix1.inputs[1]);L(g.outputs[0],mix1.inputs[2]);L(mix1.outputs[0],tr.nodes['Material Output'].inputs[0])
    v=[];fs=[]
    for i in range(n):
        x=r.uniform(-.49,.49)*w;z=r.uniform(-.49,.49)*h
        if i<n*.51 and z>-.387:continue
        if i>n*.29 and abs(x)<.355:continue
        m=r.uniform(.00071,.0023)*(2.63 if i%23==2 else 1)
        a=r.uniform(.83,1.28)+(m-.002)*161
        for j in range(5):
            rad=m*sin(.5*pi*j/4)
            for k in range(9):
                t=tau*k/8
                he=a*rad*sin(t)
                v.append((x+rad*cos(t)*(.97-.237*he/(a*m)),.0005-m*.792*cos(pi*j/8),z+he))
                if j*k:
                    b1=len(v)-1
                    fs.append((b1-10,b1-9,b1,b1-1))
    o=mesh('Beads near corners',v,fs,wat,smooth=True,parent=parent)
    o.location=centre
    o.visible_shadow=False
    return o
def low_lights(parent=None,seed=3630,xy=(-.94,-2.819),height=-.276,slant=-.21,power=.86):
    # Two out-of-focus garlands between the camera and the balcony
    x,y=xy
    return lampline((x-.84,y+.10,height+slant),(x+1.365,y-.08,height-slant),.158,19,parent,seed=seed,lit=power,bulb=.006,hang=.025,arc=.319,wild=1.38)
def spots(parent,sources):
    # Small frosted lamps are visible to reflections but never to the lens
    for x,y,z,size,c,w in sources:
        m,e1=emission('Reflected filament',c,w);m.cycles.emission_sampling='NONE'
        o=disk('Spill',(x,y,z),size,m,parent,(pi/2,0,0),n=16)
        o.visible_camera=False;o.visible_diffuse=False;o.visible_shadow=False
def thin_pane(level=.0):
    for m in b.data.materials:
        if not m.name.startswith("Rained-on glazing"):continue
        tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
        f=tr.nodes.get('Fresnel');mx=tr.nodes.get('Mix Shader')
        # Internal double reflections of an optically thin, tinted single pane
        twice=N('ShaderNodeMath');twice.operation='MULTIPLY';twice.inputs[1].default_value=2.
        den=N('ShaderNodeMath');den.operation='ADD';den.inputs[1].default_value=1.
        ratio=N('ShaderNodeMath');ratio.operation='DIVIDE'
        L(f.outputs[0],twice.inputs[0]);L(f.outputs[0],den.inputs[0])
        L(twice.outputs[0],ratio.inputs[0]);L(den.outputs[0],ratio.inputs[1])
        add=N('ShaderNodeMath');add.operation='ADD';add.inputs[1].default_value=level
        L(ratio.outputs[0],add.inputs[0]);L(add.outputs[0],mx.inputs[0])


def scatter(strength=.19,size=.097,threshold=1.174):
    # Linear light lens diffusion before the display transform
    tr=b.data.node_groups.new('Lens diffusion','CompositorNodeTree')
    tr.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    out=tr.nodes.new('NodeGroupOutput')
    reader=tr.nodes.new('CompositorNodeRLayers')
    glare=tr.nodes.new('CompositorNodeGlare')
    i=glare.inputs;i['Type'].default_value='Fog Glow'
    i['Quality'].default_value='High';i['Threshold'].default_value=threshold
    i['Strength'].default_value=strength;i['Size'].default_value=size;i['Saturation'].default_value=.713
    tr.links.new(reader.outputs['Image'],glare.inputs[0]);tr.links.new(glare.outputs[0],out.inputs[0])
    st.S.compositing_node_group=tr
    return tr
def paper_lamp(obj):
    # Silk around a warm source. Woven warp and light falloff through pleats.
    m=pbr('Cream linen','FFDFA6',rough=.64,sheen=.61,translucent=.62,bump=(694,.227,.00019))
    obj.data.materials[0]=m
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    e=N('ShaderNodeEmission');e.inputs[0].default_value=ink('FFAA57');e.inputs[1].default_value=.653
    a=N('ShaderNodeAddShader');out=tr.nodes.get('Material Output')
    L(out.inputs[0].links[0].from_socket,a.inputs[0]);L(e.outputs[0],a.inputs[1]);L(a.outputs[0],out.inputs[0])
    obj.visible_shadow=True
    bulb=b.data.objects.get('Under the shade')
    bulb.location=(-.401,.857,-.023)
    bulb.data.energy=4.6;bulb.data.shadow_soft_size=.046
    # Don't let our small practical throw a second silhouette.
    obj.visible_shadow=False
    for i,(d,z) in enumerate([(.181,-.125),(.117,.086)]):
        trim=torus('Lamp binding',(-.402,.863,z),d,.0048,pbr('Braided silk','CB743F',.54),obj.parent,n=72,p=7)
        trim.visible_shadow=False

