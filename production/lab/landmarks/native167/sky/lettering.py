"""Re-expose the hand-drawn HAPPY NEW YEAR strokes from press.inscription.

Flat caps, bevel joins and optical centering from the original messageG.
Only the final letterpress artwork is rasterised here. The 2027 aerials and
the bulbs retain their original three-dimensional construction in Cycles.
"""
from pathlib import Path
import os, sys

if (sys.platform != 'linux' or not os.getenv('MODAL_TASK_ID')
        or os.getenv('NY27_PROVIDER') != 'Modal' or not Path('/dev/nvidiactl').is_char_device()):
    raise RuntimeError('Modal GPU workers only.')
import guard99 as gate
import numpy as np
from functools import lru_cache


def contours():
    # lab/press.py inscription and lab/ivory.py label. Units in the 640-wide gate.
    sz,y,width,wid,gap = 12.62,122.46,1.52,1.174,8.831
    def segments(*paths):
        return [np.asarray(p, dtype=float).reshape(-1,2) for p in paths]
    def roundpart(cx,cy,rx,ry):
        t=np.linspace(-90.,90.,43)*np.pi/180
        return np.column_stack((cx+rx*np.cos(t),cy+ry*np.sin(t)))
    uc={
        'H':(14,segments((0,0,0,20),(14,0,14,20),(0,9.67,14,9.67))),
        'A':(16,segments((-.29,20.34,7.61,.024,8.4,.024,16.21,20.34),(3.03,13.91,13.273,13.91))),
        'P':(13,segments((0,20,0,.2,7.249,.2),roundpart(7.214,5.883,5.861,5.682),(7.29,11.565,0,11.565))),
        'Y':(16,segments((-.153,-.328,8,11.374,16.203,-.328),(8,10.971,8,20))),
        'N':(14.33,segments((0,20,0,.281,.32,.281,14.21,19.74,14.47,19.74,14.47,0))),
        'E':(12.79,segments((12.542,.232,0,.232,0,19.768,12.79,19.768),(0,9.759,11.24,9.759))),
        'W':(23.8,segments((-.122,-.13,5.38,19.86,6.,19.86,11.94,.2,17.86,19.86,18.39,19.86,23.923,-.13))),
        'R':(13.6,segments((0,20,0,.2,7.142,.2),roundpart(7.12,5.577,5.921,5.378),(7.157,10.954,0,10.954),(7.04,10.95,13.927,20.472))),
        ' ':(6.,[])
    }
    x=0
    pieces=[]
    for a,b in zip(' HAPPY NEW YEAR','HAPPY NEW YEAR'):
        w,forms=uc[b]
        x+=gap-{'YE':.323,'PY':1.37,'HA':.62,'AP':.48,'AR':.642,'EA':.34}.get(a+b,0)
        for form in forms:
            stroke=form*[sz/20*wid,sz/20]+[x,0]
            prev=None
            for p,q in zip(stroke,stroke[1:]):
                dx,dy=q-p
                normal=np.array([-dy,dx])*(width*.5/np.hypot(dx,dy))
                pieces.append(np.array([p-normal,q-normal,q+normal,p+normal]))
                if prev is not None:
                    for sign in (-1,1):
                        pieces.append(np.array([p,p+prev*sign,p+normal*sign]))
                prev=normal
        x+=w*sz/20*wid
    pts=np.concatenate(pieces)
    center=(pts.min(axis=0)+pts.max(axis=0))*.5
    return [(v-center+[320,y])*3 for v in pieces]


def blur(a,sigma):
    radius=round(sigma*4)
    g=np.exp(-.5*(np.arange(-radius,radius+1)/sigma)**2)
    g=(g/g.sum()).astype('f')
    for axis in (0,1):
        a=np.apply_along_axis(np.convolve,axis,a,g,'same')
    return a


@lru_cache(1)
def label():
    if gate.verified()!=gate.GPU:
        raise RuntimeError('GPU lost.')
    # The generous crop is outside the entire 4-sigma support of the shade.
    left,top,right,bottom=450,264,1470,471
    N=8
    h,w=bottom-top,right-left
    aa=np.zeros((h*N,w*N),dtype=np.uint8)
    for poly in contours():
        v=(poly-[left,top])*N
        l,t=np.floor(v.min(axis=0)).astype(int)
        r,b=np.ceil(v.max(axis=0)).astype(int)
        X=np.arange(l,r)[None,:]+.5
        Y=np.arange(t,b)[:,None]+.5
        side=np.stack([(q[0]-p[0])*(Y-p[1])-(q[1]-p[1])*(X-p[0])
                       for p,q in zip(v,np.roll(v,-1,axis=0))])
        aa[t:b,l:r]|=(side>=0).all(axis=0)|(side<=0).all(axis=0)
    a=aa.reshape(h,N,w,N).mean(axis=(1,3),dtype=np.float32)
    pen=blur(a,.355)
    expanded=np.maximum.reduce([np.roll(pen,(j,i),axis=(0,1))
                                for i in range(-3,4) for j in range(-3,4)])
    edge=blur(expanded,.824*3)
    shade=blur(expanded,4.53*3)
    shade/=max(.21,shade.max())
    out=np.zeros((1080,1920,3),dtype='f')
    out[top:bottom,left:right]=np.stack([pen,edge,shade],axis=-1).astype('f2')
    return tuple(out[:,:,i:i+1] for i in range(3))
