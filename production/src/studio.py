"""Photographic miniature stage for Just as Loud. Coordinates in metres.
x right, y away from the lens, z upwards. All cues expressed in absolute frames."""
import bpy as b, sys, os, math, random, time
from pathlib import Path
from math import *
from mathutils import Vector, Quaternion, Euler
ROOT=Path(__file__).resolve().parent.parent
S=b.context.scene
V=Vector
radians31=pi/180
D=pi/180
tau=2*pi
def sat(t):return max(0,min(1,t))
def ramp(t,a,c):return sat((t-a)/(c-a))
def smooth(t):return t*t*(3-2*t)
def e(t,a,c):return smooth(ramp(t,a,c))
def q(t,a,c):return 1-(1-ramp(t,a,c))**3
def mix(a,z,u):return (1-u)*a+u*z
def bell(t,m,w):return exp(-((t-m)/w)**2)
def curve(t,*v):
    if t<v[0][0]:return v[0][1]
    for (a,x),(c,y) in zip(v,v[1:]):
        if t<c:return mix(x,y,e(t,a,c))
    return v[-1][1]
def lin(a):
    a/=255.
    return a/12.92 if a<.04045 else ((a+.055)/1.055)**2.4
def rgb(a):
    if isinstance(a,str):
        a=a.lstrip('#')
        return tuple(lin(int(a[i:i+2],16)) for i in (0,2,4))
    return tuple(a)[:3]
def ink(a):return rgb(a)+(1.,)
def link(o):
    S.collection.objects.link(o)
    return o
def place(o,pos=(0,0,0),rot=(0,0,0),parent=None):
    if parent:o.parent=parent
    o.location=pos;o.rotation_euler=rot
    return o
def group(name,pos=(0,0,0),rot=(0,0,0),parent=None):
    return place(link(b.data.objects.new(name,None)),pos,rot,parent)
def mesh(name,verts,faces,mat=None,uv=None,smooth=False,parent=None,uvf=None):
    data=b.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    o=link(b.data.objects.new(name,data))
    if parent:o.parent=parent
    if mat:
        if isinstance(mat,(list,tuple)):
            for item in mat:o.data.materials.append(item)
        else:o.data.materials.append(mat)
    if uv is not None or uvf:
        layer=data.uv_layers.new(name="film")
        for poly in data.polygons:
            for j in poly.loop_indices:
                idx=data.loops[j].vertex_index
                layer.data[j].uv=uv[idx] if uv is not None else uvf(verts[idx])
    if smooth:
        for p in data.polygons:p.use_smooth=True
    return o
def bevel(o,r=.0006,steps=3,norm=True):
    if not r:return o
    m=o.modifiers.new('Catch edge','BEVEL');m.width=r;m.segments=steps
    m.limit_method='ANGLE';m.angle_limit=.49;m.harden_normals=norm
    if norm:o.modifiers.new('Face weight','WEIGHTED_NORMAL')
    return o
def solid(o,t=.00025):
    m=o.modifiers.new('Paper gauge','SOLIDIFY');m.thickness=t;m.offset=-.5
    return o
def block(name,pos,size,mat=None,r=0,parent=None,rot=(0,0,0)):
    x,y,z=[v/2 for v in size]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    v=[(a*x,b*y,c*z) for c in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    full=mat and not isinstance(mat,(tuple,list)) and mat.get("wrap")
    if full:
        ob=mesh(name,v,f,mat)
        uv=ob.data.uv_layers.new(name='grain')
        for p in ob.data.polygons:
            s=p.normal
            for j in p.loop_indices:
                a,d,c=V(v[ob.data.loops[j].vertex_index])+V(pos)
                if abs(s.y)>.5: u,w=-s.y*a,c
                elif abs(s.x)>.5: u,w=s.x*d,c
                else: u,w=a,d*s.z
                uv.data[j].uv=(w,-u) if mat.get('turn') else (u,w)
        return bevel(place(ob,pos,rot,parent),r)
    return bevel(place(mesh(name,v,f,mat),pos,rot,parent),r)
def lathe(name,pos,profile,mat,n=88,parent=None,rot=(0,0,0),warp=None):
    verts=[];faces=[];uv=[]
    for j,(r,h) in enumerate(profile):
        for i in range(n+1):
            t=2*pi*i/n
            a=r*cos(t);z=r*sin(t)
            verts.append((a,z,h) if warp is None else warp(a,z,h,t,j))
            uv.append((i/n,j/(len(profile)-1)))
            if i and j:
                t=len(verts)-1
                faces.append((t-n-2,t-n-1,t,t-1))
    o=place(mesh(name,verts,faces,mat,uv,True),pos,rot,parent)
    if isinstance(mat,(tuple,list)):
        for j,row in enumerate(profile[:-1]):
            if len(row)>2:
                for i in range(n):o.data.polygons[j*n+i].material_index=row[2]
    return o
def torus(name,pos,r,s,mat,parent=None,rot=(0,0,0),n=80,p=12):
    return lathe(name,pos,[(r+s*cos(i*tau/p),s*sin(i*tau/p)) for i in range(p+1)],mat,n,parent,rot)
def cylinder(name,pos,r,h,mat,parent=None,rot=(0,0,0),n=60,rounding=.00018):
    return bevel(lathe(name,pos,[(0,-h*.5),(r,-h*.5),(r,h*.5),(0,h*.5)],mat,n,parent,rot),rounding,2)
def line(name,pts,r,mat,parent=None,spline='POLY',res=3):
    crv=b.data.curves.new(name,'CURVE')
    crv.dimensions='3D';crv.bevel_depth=r;crv.bevel_resolution=res;crv.use_fill_caps=True
    s=crv.splines.new(spline)
    if spline=='BEZIER':
        s.bezier_points.add(len(pts)-1)
        for p,pt in zip(s.bezier_points,pts):
            p.co=pt;p.handle_left_type=p.handle_right_type='AUTO'
    else:
        s.points.add(len(pts)-1)
        for p,pt in zip(s.points,pts):p.co=(*pt,1)
    o=link(b.data.objects.new(name,crv))
    if parent:o.parent=parent
    o.data.materials.append(mat)
    return o
def panel(name,pos,width,height,mat,parent=None,rot=(0,0,0),uv=None):
    w=width*.5;h=height*.5
    return place(mesh(name,[(-w,0,-h),(w,0,-h),(w,0,h),(-w,0,h)],[(0,1,2,3)],mat,uv or [(0,0),(1,0),(1,1),(0,1)]),pos,rot,parent)
def disk(name,pos,r,mat,parent=None,rot=(0,0,0),n=32):
    return place(mesh(name,[(r*cos(i*tau/n),r*sin(i*tau/n),0) for i in range(n)],[tuple(range(n))],mat),pos,rot,parent)
def sphere(name,pos,r,mat,parent=None,scale=(1,1,1),n=24):
    o=lathe(name,pos,[(r*sin(pi*i/n),-r*cos(pi*i/n)) for i in range(n+1)],mat,n*2,parent)
    o.scale=scale
    return o
def area(name,pos,target,watts,hue,size,parent=None):
    l=b.data.lights.new(name,'AREA');l.color=rgb(hue);l.energy=watts
    if isinstance(size,tuple):l.shape='RECTANGLE';l.size,l.size_y=size
    else:l.shape='DISK';l.size=size
    o=link(b.data.objects.new(name,l));o.location=pos;o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
    if parent:o.parent=parent
    return o
def point(name,pos,watts,hue,r,parent=None):
    l=b.data.lights.new(name,'POINT');l.color=rgb(hue);l.energy=watts;l.shadow_soft_size=r
    o=link(b.data.objects.new(name,l));o.location=pos
    if parent:o.parent=parent
    return o
def pbr(name,hue,rough=.54,metal=.0,bump=None,noise=None,glow=0,coat=0,sheen=0,translucent=0):
    m=b.data.materials.new(name);m.use_nodes=True;tree=m.node_tree;L=tree.links.new;N=tree.nodes.new
    shader=tree.nodes.get('Principled BSDF');I=shader.inputs
    I['Base Color'].default_value=ink(hue)
    I['Roughness'].default_value=rough
    I['Metallic'].default_value=metal
    I['Coat Weight'].default_value=coat
    I['Sheen Weight'].default_value=sheen
    if glow:
        I['Emission Color'].default_value=ink(hue);I['Emission Strength'].default_value=glow
    if noise or bump:tex=N('ShaderNodeTexCoord')
    if noise:
        scale,dark,bright=noise
        f=N('ShaderNodeTexNoise');f.inputs['Scale'].default_value=scale;f.inputs['Detail'].default_value=5
        f.inputs['Roughness'].default_value=.64;L(tex.outputs['Object'],f.inputs['Vector'])
        a=N('ShaderNodeValToRGB')
        a.color_ramp.elements[0].color=ink(dark);a.color_ramp.elements[0].position=.20
        a.color_ramp.elements[1].color=ink(bright);a.color_ramp.elements[1].position=.8
        L(f.outputs[0],a.inputs[0]);L(a.outputs[0],I['Base Color'])
    if bump:
        sc,st,dist=bump
        f=N('ShaderNodeTexNoise');f.inputs['Scale'].default_value=sc;f.inputs['Detail'].default_value=3.5
        L(tex.outputs['Object'],f.inputs['Vector'])
        bm=N('ShaderNodeBump');bm.inputs[0].default_value=st;bm.inputs['Distance'].default_value=dist
        L(f.outputs[0],bm.inputs['Height']);L(bm.outputs[0],I['Normal'])
    if translucent>0:
        tr=N('ShaderNodeBsdfTranslucent');tr.inputs['Color'].default_value=ink(hue)
        mx=N('ShaderNodeMixShader');mx.inputs[0].default_value=translucent
        L(shader.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2])
        L(mx.outputs[0],tree.nodes.get('Material Output').inputs[0])
    return m
def emission(name,hue,power):
    m=b.data.materials.new(name);m.use_nodes=True;tree=m.node_tree
    em=tree.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=ink(hue);em.inputs[1].default_value=power
    tree.links.new(em.outputs[0],tree.nodes.get('Material Output').inputs[0])
    return m,em
def still(name,path,gain=1.,ext='EXTEND',interp='Linear',noshadow=False):
    mat,em=emission(name,'FFFFFF',gain)
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image=b.data.images.load(str((ROOT/path).resolve()),check_existing=True)
    tex.extension=ext;tex.interpolation=interp
    mat.node_tree.links.new(tex.outputs[0],em.inputs[0])
    if hasattr(mat,'cycles'):mat.cycles.emission_sampling='NONE'
    return mat,tex,em
def sky(hue='AAAFFF',strength=.11):
    w=b.data.worlds.new('Bounced light')
    S.world=w;w.use_nodes=True
    bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=ink(hue);bg.inputs[1].default_value=strength
    return bg
def filmcam():
    cam=b.data.cameras.new('A 36mm');cam.type='PERSP';cam.sensor_width=36;cam.sensor_fit='HORIZONTAL'
    cam.clip_start=.001;cam.clip_end=700;cam.dof.aperture_blades=9
    S.camera=link(b.data.objects.new('Dolly',cam));S.camera.rotation_mode='QUATERNION'
    return S.camera
def lens(pos,target,mm=48,fp=None,fn=3.5,roll=0):
    c=S.camera;c.location=pos
    d=(V(target)-V(pos))
    c.rotation_quaternion=d.to_track_quat('-Z','Y')@Quaternion((0,0,1),roll)
    c.data.lens=mm;c.data.dof.use_dof=fn>0
    c.data.dof.aperture_fstop=max(.3,fn)
    c.data.dof.focus_distance=max(.002,d.length if fp==None else fp if isinstance(fp,(int,float)) else d.normalized().dot(V(fp)-V(pos)))
    return c
ticks=[];dynamic=[]
def tick(fun):
    ticks.append(fun)
    return fun
def moving(*objs):
    dynamic.extend(objs)
def pose(frame):
    for fun in ticks:fun(frame)
def cloud_only():
    if (sys.platform != 'linux' or not os.environ.get('NY27_CLOUD_GPU','').startswith('GPU-')
            or not Path('/dev/nvidiactl').exists()):
        raise RuntimeError('Cloud GPU required. Pause and notify owner. No local fallback.')

def before_exposure():
    cloud_only()
    prefs=b.context.preferences.addons['cycles'].preferences
    allowed=[d for d in prefs.devices if d.use]
    if (S!=b.context.scene or S.render.engine!='CYCLES' or S.cycles.device!='GPU' or not allowed
            or any(d.type not in ('CUDA','OPTIX') or d.type!=prefs.compute_device_type for d in allowed)):
        raise RuntimeError('Cloud GPU unavailable. Pause and notify owner.')

def init(w,samples,gpu,transp=True,blur=0,denoise=True):
    cloud_only()
    b.ops.wm.read_factory_settings(use_empty=True)
    global S
    S=b.context.scene
    S.render.engine='CYCLES'
    S.render.fps=24;S.render.resolution_x=w;S.render.resolution_y=round(w*9/16);S.render.resolution_percentage=100
    S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA' if transp else 'RGB'
    S.render.image_settings.color_depth='8';S.render.image_settings.compression=54
    S.view_settings.view_transform='Standard'
    S.render.film_transparent=transp
    S.render.use_persistent_data=True
    S.cycles.samples=samples;S.cycles.use_adaptive_sampling=False;S.cycles.max_bounces=4
    S.cycles.diffuse_bounces=2;S.cycles.glossy_bounces=3;S.cycles.transmission_bounces=3
    S.cycles.sample_clamp_indirect=3.4;S.cycles.use_denoising=denoise
    S.cycles.seed=817;S.cycles.use_animated_seed=False
    S.cycles.caustics_reflective=False;S.cycles.caustics_refractive=False
    S.render.threads_mode='FIXED';S.render.threads=5
    if gpu or os.environ.get('NY27_CLOUD_GPU'):
        prefs=b.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX','CUDA'):
            prefs.compute_device_type=kind;prefs.refresh_devices()
            if any(d.type==kind for d in prefs.devices):break
        for d in prefs.devices:d.use=d.type==kind
        confirmed=[(d.name,d.type) for d in prefs.devices if d.use]
        if not confirmed:raise RuntimeError("Cannot render without requested GPU")
        print("DEVICE",confirmed,flush=True)
        S.cycles.device='GPU'
    filmcam();sky()
    S.render.use_motion_blur=blur>0
    if blur>0:S.render.motion_blur_shutter=blur
    S.frame_end=1900
    return S
def animate(frames):
    if not S.render.use_motion_blur:return
    obj=[S.camera]+dynamic
    # Create only the support frames local to the submitted chunk.
    for f in sorted({i+d for i in frames for d in [-1,0,1]}):
        pose(f)
        for o in obj:
            for prop in ['location','rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler','scale']:
                o.keyframe_insert(data_path=prop,frame=f)
        S.camera.data.keyframe_insert(data_path='lens',frame=f)
def run(kind,frames,out):
    print('STAGE',kind,len(b.data.objects),len(b.data.materials),len(dynamic),flush=True)
    out.mkdir(parents=True,exist_ok=True)
    animate(frames)
    start=time.monotonic()
    for f in frames:
        S.frame_set(f);pose(f);b.context.view_layer.update()
        S.render.filepath=str(out/('%04d.png'%f))
        before_exposure()
        b.ops.render.render(write_still=True)
    print('DONE',kind,len(frames),round(time.monotonic()-start,3),flush=True)
