"""A physical gobo with two rounded strokes and a ring.
Numerals are ray directions at the source, never camera-space decals.
"""
from pathlib import Path as P
import os,sys
if sys.platform!='linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-') or not P('/dev/nvidiactl').exists():raise SystemExit('Cloud GPU required')
import studio as st
from mathutils import Vector as V
import math
import bpy

def survey(source,dest,ref,h,r,height):
    """Fit a fixed optical keystone to the ceramic lid, entirely in model space."""
    import numpy as np
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    tree=bpy.context.evaluated_depsgraph_get()
    axis=(dest-ref).normalized()
    def ray(point):
        ok,p,n,i,obj,matrix=scene.ray_cast(tree,ref,(point-ref).normalized(),
                                             distance=(point-ref).length+83.)
        if not ok or (p-point).length>63.:return None
        return p,obj.name
    hit=ray(dest)
    if not hit:raise ValueError('Projection datum missed shell')
    target=hit[1]
    grid=[]
    names={}
    for u in np.linspace(-.59,.59,12):
        for v in np.linspace(-.55,.55,13):
            res=ray(dest+height*(float(u)*h+float(v)*r))
            if not res:continue
            p,key=res
            names[key]=names.get(key,0)+1
            if key!=target:continue
            d=(p-source).normalized()
            patch=source+d*((dest-source).dot(axis)/d.dot(axis))-dest
            grid.append([patch.dot(h)/height,patch.dot(r)/height,float(u),float(v)])
    if len(grid)<25:raise RuntimeError('Need more single-shell correspondences '+str(names))
    x,y,u,v=np.array(grid).T
    # Preserve the crown curvature and surface response.
    inplane=np.column_stack([x,y,np.ones(len(x))])
    uv=np.column_stack([u,v])
    coeff=np.linalg.lstsq(inplane,uv,rcond=None)[0]
    final=.961*coeff+.039*np.array([[1.,0.],[0.,1.],[0.,0.]])
    residual=np.linalg.norm((inplane@final-uv)*height,axis=1)
    return final.tolist(),dict(surfaces=names,lid=target,point=list(hit[0]),n=len(grid),
                degree=1,solution=final.tolist(),error_m=np.percentile(residual,[50,90,100]).tolist())

def install(eye=(275.,78.,13.6),target=(32.,-32.,28.),height=16.,level=1.,angle=0.,hue='FFEAC6'):
    source=V(eye)
    dest=V(target)
    the=dest-source
    throw=the.length
    n=the.normalized()
    u=n.cross(V((0.,0.,1.))).normalized()
    v=u.cross(n)
    a=math.radians(angle)
    i=u*math.cos(a)+v*math.sin(a)
    j=v*math.cos(a)-u*math.sin(a)
    power=level*(throw**2)*4*math.pi
    p=st.point('Projection lantern',source,power,hue,.043)
    p.rotation_euler=n.to_track_quat('-Z','Y').to_euler()
    p.data.type='SPOT'
    p.data.spot_size=2.*math.atan(1.41*height/throw)
    p.data.spot_blend=.166
    p.data.use_shadow=True
    p.data.use_nodes=True
    nt=p.data.node_tree
    nt.nodes.clear()
    def node(c):return nt.nodes.new('ShaderNode'+c)
    link=nt.links.new
    gin=node('NewGeometry')
    def vm(a):
        x=node('VectorMath')
        x.operation='DOT_PRODUCT'
        x.inputs[1].default_value=a
        link(gin.outputs['Incoming'],x.inputs[0])
        return x.outputs['Value']
    def m(op,*arg):
        x=node('Math');x.operation=op
        for k,w in enumerate(arg):
            if type(w) in (int,float):x.inputs[k].default_value=w
            else:link(w,x.inputs[k])
        return x.outputs[0]
    def sub(x,b):return m('SUBTRACT',x,b)
    def plus(x,b):return m('ADD',x,b)
    def mul(x,b):return m('MULTIPLY',x,b)
    def absolute(x):return m('ABSOLUTE',x)
    def hyp(x,y):return m('SQRT',plus(mul(x,x),mul(y,y)))
    def low(x,y):return m('MINIMUM',x,y)
    def high(x,y):return m('MAXIMUM',x,y)
    # Optical keystone correction. The physical lens at a service barge
    # off on the harbour side focuses on a fixed tangent plane through the
    # centre of the curved tile field. This alignment never references the camera.
    ref=V((301.,28.,11.85))
    axis=(dest-ref).normalized()
    across=axis.cross(V((0.,0.,1.))).normalized()
    rise=across.cross(axis)
    h=across*math.cos(a)+rise*math.sin(a)
    r=rise*math.cos(a)-across*math.sin(a)
    X=plus(mul(m("DIVIDE",the.dot(axis)/height,vm(axis)),vm(h)),(source-dest).dot(h)/height)
    Y=plus(mul(m("DIVIDE",the.dot(axis)/height,vm(axis)),vm(r)),(source-dest).dot(r)/height)
    z=vm(n)
    scale=m("DIVIDE",throw/height,z)

    global calibration
    coefficients,calibration=survey(source,dest,ref,h,r,height)
    def tiltfix(index):
        return plus(plus(mul(X,coefficients[0][index]),mul(Y,coefficients[1][index])),coefficients[2][index])
    X,Y=tiltfix(0),tiltfix(1)
    def tube(x0,y0,x1,y1):
        u,v=x1-x0,y1-y0
        dx,dy=sub(X,x0),sub(Y,y0)
        d=plus(mul(dx,u),mul(dy,v))
        rate=high(0.,low(1.,mul(d,1./(u*u+v*v))))
        return hyp(sub(dx,mul(rate,u)),sub(dy,mul(rate,v)))
    # Simple local lettering, round foot and a small shoulder on the one.
    one=low(tube(-.282,-.416,-.282,.407),tube(-.463,.274,-.282,.407))
    oval=hyp(sub(X,.198),high(0.,sub(absolute(Y),.15)))
    ring=absolute(sub(oval,.267))
    stroke=low(one,ring)
    outer=sub(.082,stroke)
    # Finite focus and pupil falloff in the projector. At a 304 m throw
    # the transition is ~0.3 m, projected over the actual tile grid.
    rim=high(0.,low(1.,plus(.5,mul(outer,32.7))))
    circle=plus(mul(sub(X,.17),sub(X,.17)),mul(plus(Y,.105),plus(Y,.105)))
    fall=m('DIVIDE',1.035,plus(1.,mul(1.132,circle)))
    centre=m('POWER',high(0.,sub(1.,mul(absolute(outer),4.14))),2.)
    halo=mul(.051,centre)
    mask=mul(fall,plus(rim,halo))
    em=node('Emission')
    em.inputs['Color'].default_value=(1.,1.,1.,1.)
    link(mask,em.inputs['Strength'])
    output=node('OutputLight')
    link(em.outputs[0],output.inputs[0])
    p['nominal_watts']=power
    p['aim_xyz']=tuple(target)
    p['screen_m']=height
    return p
