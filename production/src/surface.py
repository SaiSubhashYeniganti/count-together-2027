"""Material surfaces for the two practical studies. One mesh per material group.
Each time sample is world space before projection and before shutter integration."""
import studio as st
from studio import *
import numpy as np
import time, sys, os, json
from functools import lru_cache

base=ROOT/'practical'
PREP=36
surfaces=[]
def stage(name,shape,verts,mat,faces,uv=None,smooth=False,sub=0,steps=3,parent=None):
    verts=np.asarray(verts,dtype=np.float32).reshape(-1,3)
    obj=mesh(name,verts.tolist(),faces,mat,uv,smooth,parent)
    obj.cycles.use_motion_blur=True
    obj.cycles.use_deform_motion=True
    obj.cycles.motion_steps=steps
    if sub:
        mod=obj.modifiers.new('Material folds','SUBSURF')
        mod.levels=mod.render_levels=sub
        mod.boundary_smooth='PRESERVE_CORNERS'
    # The support keys cover the shutter, not the interval between whole frames.
    # Shape samples are refreshed before each exposure, never during the shutter.
    ks=[obj.shape_key_add(name='Exposure %i'%i,from_mix=False) for i in range(5)]
    key=obj.data.shape_keys;key.use_relative=False
    for k in ks:k.interpolation='KEY_LINEAR'
    f=key.driver_add('eval_time')
    f.driver.type='SCRIPTED'
    f.driver.expression='20.0+40.0*(frame-floor(frame+0.5))'
    def expose(t):
        for i,k in enumerate(ks):
            co=np.ascontiguousarray(shape(t+(i-2)*.25),dtype=np.float32).reshape(-1)
            if not np.isfinite(co).all() or co.size!=verts.size:raise ValueError('Invalid vertices '+name+' at '+str(t))
            k.data.foreach_set('co',co)
        key.update_tag();obj.data.update()
    surfaces.append(expose)
    return obj

def run(kind,frames,out):
    S=st.S
    print('STAGE',kind,len(b.data.objects),len(b.data.materials),len(dynamic),len(surfaces),flush=True)
    out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    st.animate(range(min(frames)-9,max(frames)+10))
    for f in frames:
        for fn in surfaces:fn(f)
        S.frame_set(f);pose(f);b.context.view_layer.update()
        S.render.filepath=str(out/('%04d.png'%f))
        st.before_exposure()
        b.ops.render.render(write_still=True)
    print('DONE',kind,len(frames),round(time.monotonic()-start,3),flush=True)
st.run=run

def fibre(name,hue,high,absorb=.32,shine=.025):
    # UV-locked creping follows the fold under deformation, including the backlight.
    m=pbr(name,hue,.684,0,coat=shine,sheen=.093,translucent=absorb)
    g=m.node_tree;N=g.nodes.new;L=g.links.new
    t=N('ShaderNodeTexCoord')
    k=N('ShaderNodeMapping');k.inputs[3].default_value=(8,122,1)
    L(t.outputs['UV'],k.inputs[0])
    n=N('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value=2.18;n.inputs['Detail'].default_value=4
    n.inputs['Roughness'].default_value=.63
    L(k.outputs[0],n.inputs[0])
    r=N('ShaderNodeValToRGB')
    a,b1=r.color_ramp.elements
    a.position=.26;a.color=ink(hue);b1.position=.71;b1.color=ink(high)
    L(n.outputs[0],r.inputs[0])
    p=g.nodes['Principled BSDF'];tr=next(x for x in g.nodes if x.type=='BSDF_TRANSLUCENT')
    for x in [p,tr]:
        L(r.outputs[0],x.inputs[0])
    bump=N('ShaderNodeBump');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.00076
    L(n.outputs[0],bump.inputs['Height'])
    for x in (p,tr):L(bump.outputs[0],x.inputs['Normal'])
    return m

def normal(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-8)

def grid(n,w):
    return [(i-w-1,i-w,i,i-1) for j in range(1,n) for i in range(j*w+1,(j+1)*w)]

def ribbon(geometry,width,n,w=5):
    u=np.linspace(0.,1.,n)
    v=np.linspace(-1.,1.,w)
    a,z=np.meshgrid(u,v,indexing='ij')
    uv=np.stack([z*.5+.5,a*6.216],axis=-1).reshape(-1,2).tolist()
    # Very small physical edge imperfections and folding memory.
    corr=np.sin(17.34*a+1.72*z)+.31*np.sin(58.52*a+z)+.37*np.sin(a*168.)
    height=(np.square(z)-.25)*corr*width*.024
    wid=z*width*.5*(1.+.0071*np.sin(414*a+z*4.8)+.004*np.sin(118*a+z))
    def shape(f):
        x,d=geometry(f);d=normal(d)
        t=np.gradient(x,axis=0)
        N=normal(np.cross(d,t))
        fade=np.clip((x[:,2]+.00014+np.clip(x[:,1]-.114,0,.51))/.016,0.,1.)
        return x[:,None,:]+d[:,None,:]*wid[:,:,None]+N[:,None,:]*height[:,:,None]*fade[:,None,None]
    return shape,grid(n,w),uv
@lru_cache(None)
def red(m):
    file=base/'measure'/('span%i.bin'%m)
    start,end,n,rate,sub,mode=np.fromfile(file,dtype='<i4',count=6)
    assert mode==m and start==-12 and n==197 and rate==4
    grab=np.fromfile(file,dtype='<f4',offset=24).reshape(-1,n,8)
    return grab
def nearpass(m=1,when=None):
    t=red(m)
    def geo(f):
        s=f-PREP if when==None else when(f-PREP)
        p=max(0.,min((s+12.)*4.,len(t)-1.00001))
        j=int(p)
        row=t[j]+(t[j+1]-t[j])*(p-j)
        return row[:,:3],row[:,3:6]
    mat=fibre('Poppy red','B30016','FF3D30',.346,.031)
    sh,fs,uv=ribbon(geo,.052,197)
    return stage('Our end',sh,sh(PREP),mat,fs,uv,True,1)

