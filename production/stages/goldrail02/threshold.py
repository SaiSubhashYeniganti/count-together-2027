"""One take in two stages.
The London bay and the Indian street share an optical path through a
practical hinged opening. One rigid body change of basis relates both sets.
Only rays that miss ALL the glass see the street. Both cameras expose the
same corresponding scene in original 3D with independent shutter samples.
"""
from junction import *
import headturn,southbank as sb,breezeway,riveredge,river,openriver
from mathutils import Quaternion
from functools import lru_cache
import os
plates=os.environ.get('THRESHOLD','across02')
@lru_cache(None)
def relate():
    c=st.S.camera
    sb.position(144.)
    rot=c.rotation_quaternion.copy()
    anchor=V((.282,.987,1.947))
    headturn.ca(144.)
    R=rot@c.rotation_quaternion.inverted()
    return R,anchor-R@c.location
def exposure(f,inside):
    c=st.S.camera
    R,offset=relate()
    sb.position(f)
    eye,q,crop=c.location.copy(),c.rotation_quaternion.copy(),c.data.lens
    near=c.data.dof.focus_distance
    fn=c.data.dof.aperture_fstop
    headturn.ca(f)
    dest=R@c.location+offset
    sel=R@c.rotation_quaternion
    # Step in one beat early, right shoulder a little ahead of the other.
    # Resist the rotation of the pane. Turn slightly toward the open gap.
    t=e(f,117.482,145.97)
    u=e(f,119.431,148.366)
    bridge=bell(f,130.16,5.496)
    x=mix(eye.x,dest.x,t)
    y=mix(eye.y,dest.y,u)+.128*bridge
    z=mix(eye.z,dest.z,t)-.056*bell(f,131.,5.44)+.046*bell(f,138.,3.31)
    p=V((x,y,z)).lerp(dest,e(f,139.,144.))
    w=e(f,134.,143.83)
    gaze=q.slerp(sel,e(f,129.,143.9))
    gaze=gaze@Euler((.023,.069,.012),'XYZ').to_quaternion().slerp(Quaternion((1,0,0,0)),1-bell(f,135.,3.41)*(1.-w))
    c.data.lens=mix(crop,c.data.lens,e(f,131.648,144.68))
    c.data.dof.focus_distance=mix(near,c.data.dof.focus_distance,e(f,133.,142.))
    c.data.dof.aperture_fstop=mix(fn,c.data.dof.aperture_fstop,e(f,134.,143.))
    c.location=p if inside else R.inverted()@(p-offset)
    c.rotation_quaternion=gaze if inside else R.inverted()@gaze
def viewer(f):exposure(f,False)
def street():
    import patchwork,ordinary
    # Before Four all the little lamps are there, waiting to be lit.
    was=headturn.ca
    def begin():
        import court
        q=pellicle.camera
        def expose(**kw):q(swatch=True,**kw)
        pellicle.camera=expose
        old=court.night
        def join(*a,**k):
            court.settle=viewer
            old(*a,**k)
        court.night=join
        ordinary.look()
    begin()
def latch(f,mode=True):return openriver.swing(f)
def air():
    # Use the original scene-linear negative. An exact 1:1 camera window.
    # This material does not take any part in the raytraced reflection.
    w,h=640,360
    g=group('Deep inside the next room',(3.634,3.633,1.91),(0.,0.,-pi/4))
    source=b.data.images.new('The next breath',w,h,alpha=True,float_buffer=True)
    source.colorspace_settings.name='Linear Rec.709'
    m,emit=emission('Beyond the sash','FFDDCC',1.)
    m.cycles.emission_sampling='NONE'
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    coord=N('ShaderNodeTexCoord')
    tx=N('ShaderNodeTexImage');tx.image=source;tx.interpolation='Closest';tx.extension='EXTEND'
    L(coord.outputs['Window'],tx.inputs[0]);L(tx.outputs[0],emit.inputs[0])
    ray=N('ShaderNodeLightPath')
    gate=N('ShaderNodeMath');gate.operation='LESS_THAN';gate.inputs[1].default_value=.5
    L(ray.outputs['Transparent Depth'],gate.inputs[0])
    mx=N('ShaderNodeMixShader')
    clear=N('ShaderNodeBsdfTransparent')
    L(gate.outputs[0],mx.inputs[0])
    L(clear.outputs[0],mx.inputs[1]);L(emit.outputs[0],mx.inputs[2])
    L(mx.outputs[0],tr.nodes['Material Output'].inputs[0])
    q=Carpenter(g,'One opening')
    q.plate(m,0.,0.,0.,41.,39.,(0,0,640,360),(640,360))
    ob=q.done();ob.visible_diffuse=ob.visible_shadow=ob.visible_glossy=ob.visible_transmission=False
    rgba=np.ones((h,w,4),dtype=np.float32)
    def fill(f,sh):
        if f<125:
            ob.hide_render=True;return
        ob.hide_render=False
        path=ROOT/'stages'/plates/('%04d.exr'%int(round(f)))
        a=pellicle.negative(path)
        rgba[:,:,:3]=a[::-1,:,:3]
        source.pixels.foreach_set(rgba.reshape(-1))
        source.update();source.update_tag()
    pellicle.frameset.append(fill)
def inside():
    riveredge.curtain()
    setgrade()
    sky('162442',.871)
    st.S.cycles.max_bounces=5;st.S.cycles.glossy_bounces=4
    st.S.cycles.sample_clamp_indirect=74.
    sb.angle=latch
    sb.frame(3);breezeway.handle();sb.breeze()
    sb.wheel(3);sb.bank(3);river.body()
    air()
    @tick
    def ca(f):exposure(f,True)
    def printone(a,f):
        u=e(f,129.,140.)
        return pellicle.printframe(a,f,ev=mix(-.336,-.384,u),glow=mix(.068,.081,u),grain=mix(.659,.593,u))
    pellicle.camera(output=printone)
