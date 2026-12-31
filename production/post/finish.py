"""Print text and colour from the original scene-linear negative. Run in Blender.
Deliberately leave film, camera or title transient events out of the numerals."""
import sys
from pathlib import Path
from functools import lru_cache
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'src'))
from pellicle import *
from studio import e
@lru_cache(None)
def plates(k):
    a=np.load(R/'post'/'type'/(str(k)+'.npy')).astype('f')
    return tuple(a[:,:,i:i+1] for i in range(3))
def letter(a,k,mode='light',opacity=1.):
    pen,edge,shade=plates(k)
    pen=pen**1.438
    b=np.array([1.,.903,.733],dtype='f')
    tint=np.array([.441,.622,1.],dtype='f')
    if mode=='dark':
        sky=(a+(.064+.123*edge)*b*shade)
        lay=sky*(1.-pen)+pen*(tint*.0168+.004*a/(1.+a))
    else:
        date=(k=='year')
        blur=a*np.exp(-(.939*shade+2.15*edge))
        ink=b*(9.016 if date else 5.816)
        lay=blur*(1.-pen)+ink*pen
    return a*(1.-opacity)+lay*opacity
def printone(a,f,control,variant='',length=0):
    if f<240:
        k=10-int(f//24)
        a=letter(a,k)
    else:
        if control!='0':
            a=letter(a,'year','dark' if control=='2' else 'light')
        op=e(f,259.,272.) if not length else length
        if op:a=letter(a,'message'+variant,opacity=op)
    return printframe(a,f,ev=-.384,glow=.019,grain=.593)
def go(args):
    take,design,folder,frames,*rest=args
    flags=(rest+['',''])[:2]
    v=flags[0].replace('_','')
    directory=R/'stages'/folder
    directory.mkdir(exist_ok=True)
    for f in [i for part in frames.split(',')for i in (range(*map(int,part.split(':'))) if ':' in part else [int(part)])]:
        a=negative(R/'stages'/take/('%04d.exr'%f))
        print(f,flush=True)
        save(directory/('%04d.png'%f),printone(a,f,design,v,float(flags[1]or 0)))
if __name__=='__main__':go(sys.argv[sys.argv.index('--')+1:])

