"""Control. The wheel itself across the water. Match the reflected
composition by looking at the same bank from the opposite room, changing
the sign of the design x of the entire block, including the lights."""
from junction import *
import southbank as sb,breezeway,river,six

def swing(f,stage=False):
    t=f-119.76
    pulse=.066*e(t,-3.21,.57)-.059*e(t,.61,2.39)+.083*e(t,3.17,7.58)
    return radians(pulse+7.716*e(t,6.62,16.09)+42.321*e(t,10.31,27.63))
def shade(gain=.526):
    save=set(b.data.objects);mats=set(b.data.materials)
    # The count keeps its luminance when the frame crosses Five.
    old=six.curtain
    def shift(q,g):
        old(q,g)
        previous=pellicle.frameset.pop()
        pellicle.frameset.append(lambda f,sh:previous(min(f,130.),sh))
    six.curtain=shift
    sb.wheel(3);sb.bank(3)
    cross=group('The other side of the water')
    new=set(b.data.objects)-save-{cross}
    for o in new:
        if o.parent is None:o.parent=cross
    cross.scale.x=-1.
    for mat in set(b.data.materials)-mats:
        if not mat.use_nodes:continue
        g=mat.node_tree
        for node in list(g.nodes):
            if node.type!='EMISSION':continue
            v=node.inputs[0]
            # Dim the radiance striking the eye. Most of the existing
            # lights are programmed on the strength input. A few change
            # colour too, so attenuate after the emission node.
            m=g.nodes.new('ShaderNodeMixShader')
            m.inputs[0].default_value=gain
            for l in list(node.outputs[0].links):g.links.new(m.outputs[0],l.to_socket)
            g.links.new(node.outputs[0],m.inputs[2])
    river.body()
def frame():
    sb.angle=swing
    sb.frame(3);breezeway.handle();sb.breeze()
def control():
    setgrade()
    sky('162442',.871)
    st.S.cycles.max_bounces=5
    st.S.cycles.glossy_bounces=4
    st.S.cycles.sample_clamp_indirect=74.
    shade()
    frame()
    o=b.data.objects['River in the window']
    o.data.flip_normals()
    @tick
    def ca(f):sb.position(f,False)
    pellicle.camera(ev=-.336,glow=.068,gr=.659)
