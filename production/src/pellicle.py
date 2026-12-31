"""Private render operator for moving light, 36 mm gate and blended filtration.
Integrate scene-linear samples before the show transform. No resampling of frames."""
import studio as st
import bpy as b
import PyOpenColorIO as ocio, OpenImageIO as oi
from functools import lru_cache
from math import floor
import numpy as np, tempfile,os,time
from pathlib import Path

@lru_cache(8)
def kernel(H,W):
    x=np.fft.rfftfreq(W)[None,:]
    y=np.fft.fftfreq(H)[:,None]
    k=x*x+y*y
    return sum(a*np.exp((-2.*np.pi**2*s*s)*k)for a,s in [(.6,1.2),(.3,5.),(.1,16.)]).astype('f')
def diffusion(scene,weight=.005):
    if weight<=0:return scene
    # Extend by reflection for a conservative finite light field.
    P=56
    m=np.pad(scene,((P,P),(P,P),(0,0)),mode='reflect')
    H,W=m.shape[:2]
    z=np.fft.irfft2(np.fft.rfft2(m,axes=(0,1))*kernel(H,W)[:,:,None],s=(H,W),axes=(0,1)).real
    return scene*(1.-weight)+z[P:-P,P:-P,:]*weight
@lru_cache(8)
def processor(view='AgX',look=''):
    config=ocio.GetCurrentConfig()
    t=ocio.DisplayViewTransform()
    t.setSrc(config.getRoleColorSpace('scene_linear'))
    t.setDisplay('sRGB');t.setView(view)
    if not look:return config.getProcessor(t).getDefaultCPUProcessor()
    a=ocio.LookTransform();a.setSrc(t.getSrc());a.setDst(t.getSrc());a.setLooks(look)
    return config.getProcessor(ocio.GroupTransform(transforms=[a,t])).getDefaultCPUProcessor()
@lru_cache(8)
def mask(H,W):
    # Mild lens falloff, referenced to the long edge.
    x,y=np.meshgrid(np.linspace(-.5,.5,W),np.linspace(-H/(2*W),H/(2*W),H))
    return np.clip((1.+.297*(x*x+y*y))**-2.,.73,1.)[:,:,None].astype('f')
def printframe(radiance,frame,ev=-.384,view='AgX',glow=.005,look='',grain=.684):
    m=diffusion(np.maximum(0.,radiance).astype('f'),glow)
    h,w=m.shape[:2]
    rgb=np.ascontiguousarray((m*mask(h,w)*2.**ev),dtype=np.float32)
    processor(view,look).applyRGB(rgb)
    # D-Max is finite. A soft shoulder near maximum dye density retains
    # the colour of bright practicals without telegraphing details in deep shade.
    luma=rgb[:,:,0]*.265+rgb[:,:,1]*.628+rgb[:,:,2]*.107
    toe=np.exp(-np.maximum(0.,luma/.067)**3)
    rgb=rgb*(.989-.971*toe[:,:,None])+.011
    # Fine monochromatic fluctuation and enough dither to avoid 8-bit banding.
    norm=np.random.default_rng(19521+int(frame))
    y=np.clip(.21*rgb[:,:,0]+.72*rgb[:,:,1]+.07*rgb[:,:,2],0,1)
    g=norm.standard_normal((h,w),dtype='f')*(.63+np.sqrt(y*(1.-y))*1.41)*grain
    v=rgb*255.+g[:,:,None]+norm.uniform(-.5,.5,size=(h,w,1))
    return np.clip(np.round(v),0,255).astype('uint8')
def save(name,x,kind=oi.UINT8):
    h,w,c=x.shape
    o=oi.ImageOutput.create(str(name));spec=oi.ImageSpec(w,h,c,kind)
    if str(name).endswith('.png'):spec.attribute('png:compressionLevel',4);spec.attribute('oiio:ColorSpace','sRGB')
    if not o.open(str(name),spec):raise RuntimeError(o.geterror())
    if not o.write_image(x):raise RuntimeError(o.geterror())
    o.close()
def negative(name,channels=3):
    a=oi.ImageInput.open(str(name))
    if not a:raise RuntimeError(oi.geterror())
    v=a.read_image(format=oi.FLOAT)
    a.close()
    return np.ascontiguousarray(v[:,:,:channels],dtype=np.float32)
frameset=[]
def camera(integrate=None,swatch=False,ev=-.384,glow=.005,gr=.788,view='AgX',output=None):
    import surface
    def run(kind,frames,out):
        S=st.S
        print('STAGE',kind,len(b.data.objects),len(b.data.materials),len(st.dynamic),len(surface.surfaces),flush=True)
        out.mkdir(parents=True,exist_ok=True);start=time.monotonic()
        st.animate(range(min(frames)-9,max(frames)+10))
        # Half-float is sufficient for these lighting tests. No display look is baked.
        S.render.image_settings.file_format='OPEN_EXR'
        S.render.image_settings.color_depth='16'
        S.render.image_settings.color_mode='RGBA' if getattr(output,'matte',False) else 'RGB'
        S.render.image_settings.exr_codec='ZIP'
        shutter=S.render.motion_blur_shutter if S.render.use_motion_blur else 0.
        samples=S.cycles.samples
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw.exr'
            for f in frames:
                for fn in surface.surfaces:fn(f)
                N=integrate(f) if integrate else 1
                S.cycles.samples=max(8,round(samples/N))
                S.render.motion_blur_shutter=shutter/N
                a=None
                for j in range(N):
                    s=f+shutter*((j+.5)/N-.5)
                    S.frame_set(floor(s),subframe=s-floor(s));st.pose(s)
                    for func in frameset:func(s,shutter/N)
                    b.context.view_layer.update()
                    S.render.filepath=str(p)
                    st.before_exposure()
                    b.ops.render.render(write_still=True)
                    sample=negative(p,4 if getattr(output,"matte",False) else 3);p.unlink()
                    if not np.isfinite(sample).all():raise RuntimeError('Bad radiance')
                    if a is None:a=sample
                    else:a+=sample
                a*=1./N
                if swatch:save(out/('%04d.exr'%f),a,oi.HALF)
                save(out/('%04d.png'%f),printframe(a,f,ev=ev,view=view,glow=glow,grain=gr) if output is None else output(a,f))
                print('EXPOSED',f,N,S.cycles.samples,round(float(a.max()),3),round(time.monotonic()-start,3),flush=True)
        print('DONE',kind,len(frames),round(time.monotonic()-start,3),flush=True)
    st.run=run

