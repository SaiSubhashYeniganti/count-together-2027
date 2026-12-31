"""A moving glass occluder, two sets in three dimensions, linear film
at native resolution. The gap is rendered as a physical holdout.
This preserves a single optical shutter on the street in the distance."""
from junction import *
import threshold as w,southbank as sb,breezeway,riveredge,farbank,river
def aperture():
    g=group('Across the two sets',(3.634,3.633,1.91),(0.,0.,-pi/4))
    m=b.data.materials.new('Empty space');m.use_nodes=True
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    ray=N('ShaderNodeLightPath')
    gate=N('ShaderNodeMath');gate.operation='LESS_THAN';gate.inputs[1].default_value=.5
    L(ray.outputs['Transparent Depth'],gate.inputs[0])
    mx=N('ShaderNodeMixShader')
    clear=N('ShaderNodeBsdfTransparent')
    hole=N('ShaderNodeHoldout')
    L(gate.outputs[0],mx.inputs[0])
    L(clear.outputs[0],mx.inputs[1]);L(hole.outputs[0],mx.inputs[2])
    L(mx.outputs[0],tr.nodes['Material Output'].inputs[0])
    q=Carpenter(g,'One opening')
    q.plate(m,0.,0.,0.,41.,39.,(0,0,640,360),(640,360))
    ob=q.done();ob.visible_diffuse=ob.visible_shadow=ob.visible_glossy=ob.visible_transmission=False
    # When the camera can see clear of the river, the ordinary night still
    # has a colour. Leave film alpha only for the space through the casement.
    sky=sphere('The last dark blue',(.0,.0,0.),681.,lit('162442',.69),n=30)
    sky.visible_shadow=False;sky.visible_diffuse=False
    st.S.render.film_transparent=True
def rebate(m):
    # Partially silvered glass in the bay. Render the external interface
    # on both the fixed and moving leaves. Never rely on internal reflection.
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    glossy=next(o for o in tr.nodes if o.type=='MIX_SHADER').inputs[0]
    n=N('ShaderNodeMath');n.operation='MULTIPLY_ADD'
    L(glossy.links[0].from_socket,n.inputs[0])
    n.inputs[1].default_value=.321
    n.inputs[2].default_value=.674
    L(n.outputs[0],glossy)
    glass=next(o for o in tr.nodes if o.type=='BSDF_TRANSPARENT')
    glass.inputs[0].default_value=ink('7D8FA1')
def run():
    riveredge.curtain()
    farbank.ground()
    setgrade()
    sky('162442',.871)
    st.S.cycles.max_bounces=5;st.S.cycles.glossy_bounces=4
    st.S.cycles.sample_clamp_indirect=74.
    sb.angle=w.latch
    sb.frame(3);breezeway.handle();sb.breeze()
    sb.wheel(3);sb.bank(3);river.body()
    o=b.data.objects['River in the window']
    o.data.flip_normals()
    rebate(b.data.materials['Rained-on glazing Side'])
    aperture()
    @tick
    def ca(f):w.exposure(f,True)
    def printone(a,f):
        u=e(f,129.,140.)
        gap=1.-np.minimum(1.,a[:,:,3:4])
        print('GAP',f,np.round(gap.mean(),6),np.round(gap.max(),6),np.sum(gap>.4),np.sum(gap<.4),flush=True)
        src=a[:,:,:3].copy()
        if f<129:assert gap.max()<.02,(f,gap.max())
        if f>=129:
            path=ROOT/'stages'/w.plates/('%04d.exr'%int(round(f)))
            outside=pellicle.negative(path)
            src+=gap*outside[:,:,:3]
        return pellicle.printframe(src,f,ev=mix(-.336,-.384,u),glow=mix(.068,.081,u),grain=mix(.659,.593,u))
    printone.matte=True
    pellicle.camera(output=printone)
