"""Use two different intervals of continuous photographed light.
Element locations off axis. Soft edges for transmission through haze."""
import numpy as np
from firstnight import *
import gala
from functools import lru_cache
@lru_cache(12)
def space(w,h,s):
    return np.meshgrid((np.arange(w*s,dtype='f')+.5)/s-w*.5+320,(np.arange(h*s,dtype='f')+.5)/s-h*.5+180)
def power(x,y,a,b,c,d):
    return np.exp(-(((x-a)/c)**2+((y-b)/d)**2))[:,:,None]
@lru_cache(12)
def feather(W,H):
    x,y=np.meshgrid((np.arange(W,dtype='f')+.5)/W,(np.arange(H,dtype='f')+.5)/H)
    k=np.clip(6.584*np.minimum(np.minimum(1-y,y),np.minimum(1-x,x)),0,1)
    return (k*k*(3-2*k))[:,:,None]
@lru_cache(12)
def lut():
    x=np.arange(256,dtype='f')/255.
    return 2.13*x**2.73+4.86*x**5.11+11.5*x**21
def place(a,k,name,x,y,s,g,c):
    path=ROOT/'assets'/'field'/name/f'{k:04d}.png'
    io=pellicle.oi.ImageInput.open(str(path))
    if not io:raise ValueError(path)
    light=lut()[io.read_image(format=pellicle.oi.UINT8)[:,:,:3]]
    io.close()
    H,W=a.shape[:2]
    h,w=light.shape[:2]
    X=round(H*0.+(x-320)*s+W/2-w/2)
    Y=round((y-180)*s+H/2-h/2)
    assert s==2
    patch=light*feather(w,h)
    U,V=np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f'))
    A=(U+X-W/2)/s+320.;B=(V+Y-H/2)/s+180.
    def soften(u):
        v=np.clip(u,0,1)
        return v*v*(3.-2*v)
    # The luminous smoke and the suspended figures overlap. Their scattering
    # attenuates different parts of the flight with broad irregular penumbras.
    if name=='ruby':
        # Retain thin smoke behind the white tips.
        patch=patch*.536+patch*(.481*np.minimum(np.power(patch*.396,1.03),1.))
        l=soften((k-256.)/13.)
        iris=np.sqrt(((U-329)*.94)**2+((V-159)*1.01)**2)
        m=soften((69.+364.*l-iris)/54.)*soften((k-253.)/3.9)
        offset=7.7*np.sin(B*.0423)+5.3*np.cos(A*.031)
        m*=soften((A-415.+.51*np.maximum(B-214.,0.)+.41*offset-4.)/69.)
        m*=soften((B-139.+4.11*np.cos(A*.071))/40.)
        patch*=m[:,:,None]
    else:
        m=soften(((204.-A)*.39+102.-B+5.*np.sin(.0665*A))/42.)
        patch*=m[:,:,None]
        # Denser smoke in the vicinity of this particular report filled
        # a large angle at once. Roll down its broad component only.
        if k in (292,332):
            L=patch.max(axis=2)
            h0,w0=L.shape
            step=19
            f0=np.pad(L,((step,step),(step,step)),mode="edge")
            summed=np.pad(f0.cumsum(0,dtype='d').cumsum(1,dtype='d'),((1,0),(1,0)))
            r=2*step+1
            mean=((summed[r:,r:]+summed[:-r,:-r]-summed[:-r,r:]-summed[r:,:-r])/(r*r)).astype('f')
            # Preserve the high frequency part of the plume.
            ratio=np.minimum(1.,(mean*2.143+.0014)/(L+.0014))
            # The two reported sub-frame flashes excite a broad, low-frequency
            # field in the filmed smoke that would compete with the lettering.
            # Reduce it locally. Leave the long trails alive on their own tick.
            if k==292:
                keep=1.-(.357+.638*ratio)*(.957+.043*soften(mean/.057))
            else:
                # Second pulse behind the top windows. Reduce the glowing gas
                # but leave the trails of the previous aerial lit.
                v=power(A,B,119.,26.,62.,37.)[:,:,0]
                keep=1.-np.minimum(.986,1.237*v)*(.221+.758*ratio)
            patch*=np.maximum(.009,keep[:,:,None])
        # Distant smoke at the crown stays behind, leaving the needle legible.
        patch*=(1.-.68*power(A,B,104,80,29,11))
    patch*=np.array(c,dtype='f')*g
    # Allow a single rocket to go very hot, but limit the integral
    # in the small part of the shot that can fill with luminous vapour.
    peak=patch.max(axis=2,keepdims=True)
    pct=np.mean(peak)
    gain=.723 if name!='ruby' else .227
    patch*=gain/(1.+.0411*peak)
    a[max(0,Y):min(H,Y+h),max(0,X):min(W,X+w)] += patch[max(0,-Y):min(h,H-Y),max(0,-X):min(w,W-X)]
    return min(.523,pct*gain**.78)
def light(f,sh,s,w,h):
    k=round(f)
    a=gala.radiance(f,sh,s,w,h,8)
    if k<240:return a
    x,y=space(w,h,s)
    aurora=.76+.1*sin((f-239)*.159)+.16*cos((f-241)*.053)
    # The street opens onto a horizon of lit smoke behind the spire.
    mid=power(x,y,346,279,72,39)
    a+=mid*(aurora+.61*e(f,281,308))*np.array([.137,.121,.164],dtype='f')
    a+=power(x,y,316,181,142,56)*np.array([.033,.015,.0019],dtype='f')*(1.+2.3*np.exp(-.19*(f-240)))
    contour=np.array([.0018,.0058,.0183],dtype='f')
    a+=contour*(.563+.73*aurora)
    r=place(a,k-4,'chrysanthemum',118,33,s,.917,[1.,1.284,1.09]) if k>=244 else 0.
    v=place(a,k,'ruby',524,242,s,1.07,[1.,1.426,1.112]) if k>=248 else 0.
    a+=power(x,y,149,53,106,74)*np.array([.21,.141,.103],dtype='f')*r
    a+=power(x,y,484,208,89,77)*np.array([.251,.137,.113],dtype='f')*v
    return a
