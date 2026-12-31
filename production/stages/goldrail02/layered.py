"""Rephotography. Projected source luminance at infinity. No frame interpolation.
Accompanying hues from the scene air and interactive light fall on nearby rooms."""
from studio import *
from functools import lru_cache
import pellicle,gala
import numpy as np
@lru_cache(None)
def levels(which):
    x=np.arange(256)/255.
    if which=='plumes':
        return (x**2.28*.76+x**9*.91+x**16*.916).astype('f')
    return (x**2.42*3.6+x**8*5.29+x**25*11.13).astype('f')
def field(name,frame,w,h):
    file=ROOT/'assets'/'field'/name/f'{frame:04d}.png'
    r=pellicle.oi.ImageInput.open(str(file))
    if not r:raise RuntimeError(str(file))
    a=r.read_image(format=pellicle.oi.UINT8)
    r.close()
    y=(a.shape[0]-h)//2;x=(a.shape[1]-w)//2
    assert y>=0 and x>=0
    sample=a[y:y+h,x:x+w,:3]
    return levels(name)[sample]
def city(f,sh,quality,w,h,weight=1.):
    # Two elements observed in a stationary frame, incorporated as incident
    # light into the same animated atmosphere as the simulated sparks.
    k=round(f)
    a=gala.radiance(f,sh,quality,w,h,1)
    if k<240:return a
    H,W=a.shape[:2]
    old=field('plumes',k,W,H)
    stars=field('violet',k,W,H)
    old*=np.array([1.,.725,.32],dtype='f')
    old*=.721*(1-e(f,269,292))
    stars*=np.array([1.041,.89,.81],dtype='f')
    stars*=.92+.47*e(f,261,305)
    haze=1.-.132*e(f,240,269)
    a*=haze
    a+=old*weight
    a+=stars*weight
    possible=e(f,281,306)
    if possible>0:
        a+=gala.radiance(f,sh,quality,w,h,2)*(.316*possible)
    return a


def gold(f,sh,quality,w,h):
    k=round(f);a=gala.radiance(f,sh,quality,w,h,1)
    if k<240:return a
    H,W=a.shape[:2]
    old=field('willow',k,W,H)
    old*=np.array([.888,.939,.797],dtype='f')
    old*=.816
    # Timed print exposure on the original single ignition. Colour ratios
    # remain intact, the material in flight is the same exposure, with a
    # steeper shoulder in the shell's white centre.
    if k==268:
        y=old[:,:,0]*.238+old[:,:,1]*.701+old[:,:,2]*.061
        slope=np.interp(y,[0.,1.0897,3.1145,6.473,9.7,13.217,18.],[0.,.106,.169,.389,2.08,8.31,12.52]).astype('f')
        old*=(slope/np.maximum(y,1.e-7))[:,:,None]
    stars=field('violet',k,W,H)
    stars*=np.array([1.,.836,.794],dtype='f')
    stars*=.418+.31*e(f,264,287)
    if k in (274,276):
        q=stars.max(axis=2)
        c=(.293 if k==274 else .497)+(.189 if k==274 else .264)*np.minimum(q*.08,1.)
        stars*=c[:,:,None]
    g=.773+.262*e(f,251,277)+.473*e(f,277,320)
    a*=g
    a+=old
    a+=stars
    return a

