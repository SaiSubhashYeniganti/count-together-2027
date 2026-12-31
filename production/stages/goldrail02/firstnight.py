"""A moving atmosphere at its own distance beyond the roofs.
The star textures carry surface radiance, energy reaching glass is ray traced."""
from skyline import *
import gala
def skyScene(direct=False,quality=2,slice=0,w=704,h=430,new=False,response=None):
    # One far photographic horizon, in the scene, never carried by the camera.
    z=248.173
    img=b.data.images.new('Right over us',w*quality,h*quality,alpha=True,float_buffer=True)
    img.colorspace_settings.name='Linear Rec.709'
    light,beam=emission('The last instant','E9F7FF',1.)
    tr=light.node_tree
    tx=tr.nodes.new('ShaderNodeTexImage')
    tx.image=img;tx.extension='EXTEND';tx.interpolation='Linear'
    tr.links.new(tx.outputs[0],beam.inputs[0])
    light.cycles.emission_sampling='NONE'
    skycard=mesh('Midnight air',[proj(320+x*w/2,180+y*h/2,z)for x,y in [(-1,1),(1,1),(1,-1),(-1,-1)]],[(0,1,2,3)],light,[(0,0),(1,0),(1,1),(0,1)])
    skycard.visible_shadow=False;skycard.visible_diffuse=False
    rgba=np.ones((h*quality,w*quality,4),dtype=np.float32)
    def refresh(f,sh):
        if f<239.6 and response is not None:
            import highsky
            x,y=highsky.space(w,h,quality)
            b0=highsky.power(x,y,391,282,178,87)
            a=np.array([.0027,.0054,.0121],dtype='f')+b0*np.array([.003,.005,.009],dtype='f')
        elif new=='garden':
            import highsky
            a=highsky.light(f,sh,quality,w,h)
        elif new=='park':
            a=gala.radiance(f,sh,quality,w,h,4)
        elif new:
            import layered
            a=(layered.city if new is True else layered.gold)(f,sh,quality,w,h)
        else:a=gala.radiance(f,sh,quality,w,h,slice)
        rgba[:,:,:3]=a[::-1,:]
        img.pixels.foreach_set(rgba.reshape(-1))
        img.update();img.update_tag()
        beam.inputs[1].default_value=1.
        if response is not None:response(f,a)
        if direct:print('ENERGY',round(f,2),float(a.min()),float(a.max()),float(a[:,:,1].mean()),flush=True)
    pellicle.frameset.append(refresh)
def level():
    houseLight()
    b.data.objects['Unlit sky'].hide_render=True
def study(plain=False,swatch=False,bare=False):
    if not bare:
        level()
        community(False)
        if not plain:
            roofs();fixture()
    skyScene(direct=True)
    @tick
    def ca(f):overhead(f,bare)
    pellicle.camera(ev=-.384,glow=.031,gr=.623,swatch=swatch)
def only():study(bare=True)
def full():study(swatch=True)
def common():study(plain=True,swatch=True)

