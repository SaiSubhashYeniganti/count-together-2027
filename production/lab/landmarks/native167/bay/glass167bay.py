"""Night on water, native 1080p. Inputs are linear. No image-space keys."""
from guard99 import *
import numpy as np
import pellicle as pl
from functools import lru_cache

@lru_cache(6)
def psf(h,w,width):
    s=np.fft.fftfreq(h)[:,None]**2+np.fft.rfftfreq(w)[None,:]**2
    def core(r):return np.exp(-2*np.pi**2*s*(r*width)**2)
    # Redistribute a small fraction of the energy rather than making
    # copies of haloes. A broader flare carries a faint veil into shadow.
    # Keep the sampling core in native pixels and optical halos in angular units.
    return (.936*core(.362)+.042*core(3.*1.45)+.016*core(3.*5.8)+.006*core(3.*21.)).astype('f')
def lens(v,width):
    n=186
    p=np.pad(v,((n,n),(n,n),(0,0)),mode='reflect')
    h,w=p.shape[:2]
    y=np.fft.irfft2(np.fft.rfft2(p,axes=(0,1))*psf(h,w,width)[:,:,None],s=(h,w),axes=(0,1)).real
    return np.maximum(y[n:-n,n:-n],0.).astype('f')
def film(v,k,ev=.13,aperture=1.,grain=1.,roll=1.):
    # Global exposure. Preserve point contrast and the chroma of the source.
    h,w=v.shape[:2]
    y=lens(np.maximum(v,0).astype('f'),aperture)
    m=(pl.mask(h,w)**.74)*float(2**ev)
    y=np.ascontiguousarray(y*m,dtype='f')
    pl.processor('AgX','').applyRGB(y)
    l=(y[:,:,0]*.213+y[:,:,1]*.715+y[:,:,2]*.072)
    scale=np.maximum(l,.00001)
    chroma=1.+.207/(1.+(scale/.639)**4)
    g=np.clip(l,0.,1.)
    # Smooth black point. One curve through the same scene-linear exposure.
    ratio=(g+.005)/(.995+g*.016)
    lift=.00485+.987*(ratio**1.074)
    lift*=1.-.58*np.exp(-1.*(g/.057)**2)
    lift+=roll*.02*np.sin((g-.385)*5.)*np.minimum(g/.147,1.)
    y=(y-l[:,:,None])*(chroma*lift/scale)[:,:,None]+lift[:,:,None]
    rand=np.random.default_rng(772547+k)
    # Read noise follows exposure. Same clock and shape for every variant.
    p=rand.normal(size=(h,w))*(.66+np.sqrt(g*(1.-g))*2.29)
    c=rand.normal(size=(h,w,3))*.25
    noise=grain*(p[:,:,None]+c)
    return np.round(np.clip(y*255.+noise,0.,255.)).astype('uint8')
