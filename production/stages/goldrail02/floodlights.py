"""A separate wash on the floodlit face of the Hall. The lamps in the
windows stay warm. The water responds to each source through the glass."""
from junction import *
def building(gain=9.):
    m,x,src=still('County Hall','assets/wheel.png',gain)
    t=m.node_tree;N=t.nodes.new;link=t.links.new
    # Use a blue-violet wash on the stone and the original temperature
    # on the hot white windows and pin lights in the source.
    mono=N('ShaderNodeRGBToBW');link(x.outputs[0],mono.inputs[0])
    ramps=N('ShaderNodeValToRGB')
    ramp=ramps.color_ramp
    ramp.elements[0].color=(.0016,.002,.004,.999)
    for u,r,g,b in [(.012,.013,.017,.063),(.046,.028,.051,.193),(.139,.097,.164,.438),(.267,.289,.341,.791),(.41,.697,.613,.959),(.747,1.146,.856,.741)]:
        a=ramp.elements.new(u);a.color=(r,g,b,1)
    link(mono.outputs[0],ramps.inputs[0])
    mix1=N('ShaderNodeMixRGB')
    mix1.inputs[0].default_value=.84
    link(x.outputs[0],mix1.inputs[1]);link(ramps.outputs[0],mix1.inputs[2])
    link(mix1.outputs[0],src.inputs[0])
    return m
def embankment(q):
    # A dark row of winter trees breaks up the direct shore.
    # Parallax stems from separate distances along the quay.
    r=random.Random(1027)
    wood=lit('281E22',.389);twig=lit('49312B',.477)
    tip=lit('CA8031',2.78)
    lamp=lit('F98C33',21.36)
    for i in range(16):
        ang=.038+.026*i+r.uniform(-.011,.011)
        z=r.uniform(-14.91,-13.82)
        d=r.uniform(193.,197.)
        x=V((d*sin(ang),d*cos(ang),z))
        size=r.uniform(.637,1.074)
        top=x+V((r.uniform(-.461,.694),r.random(),size*3.86))
        q.rod(wood,x,top,.541)
        def reach(a,y,ud,w0,k):
            z1=a+V((cos(y)*cos(ud),sin(y)*cos(ud),sin(ud)))*w0
            q.rod(wood if k>2 else twig,a,z1,.036+.0121*k*k)
            if k<2:
                if r.random()<.071:q.rod(tip,z1,z1+V((.091,.03,.13)),.113)
                return
            for s in (-1,1):
                reach(z1,y+s*r.uniform(.164,1.242),min(1.581,max(.231,ud+s*r.uniform(.164,.609))),w0*r.uniform(.589,.876),k-1)
        for j in range(5):
            reach(top,j*1.256+r.random(),r.uniform(.4,1.471),r.uniform(2.683,4.571)*size,4)
        if i%3==1:
            loc=x+V((1.24,-1.415,3.617))
            q.rod(wood,loc,loc-V((0.,0.,4.711)),.13)
            q.rod(lamp,loc,loc+V((0.,0.,.547)),.416)
