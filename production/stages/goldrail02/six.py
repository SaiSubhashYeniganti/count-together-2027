"""A bank of suspended lights on this imaginary river show.
They can only be seen by reflection in the moving glass. The night in the
room has a reason to change on Five. The real wheel is stationary."""
from junction import *
import sys
sys.path.insert(0,str(ROOT/'post'))
import finish as post

def curtain(q,group):
    R=np.random.default_rng(671)
    circles=10
    # staggered, broad little haloes. Lights are in three uneven circuits
    # so the same field cannot pulse with every single lamp.
    bank={}
    at={k:Carpenter(group,'Bank '+str(k)) for k in [5,6]}
    def diodes(k,idx):
        m,l=emission('Lamps over the river','FFDD98',89.)
        m.cycles.emission_sampling='NONE'
        bank[k,idx]=(m,l)
    for k in [5,6]:
        for i in range(4):diodes(k,i)
    for i in range(-17,18):
        for j in range(-23,24):
            x=i*2.021;y=(j+.5*(i%2))*1.93
            px=round(x+320);py=round(y+179)
            for k in (6,5):
                cover=post.plates(k)[0][py,px,0]
                if cover<.229:continue
                idx=R.choice(4,p=[.224,.477,.126,.173])
                pos=V((-x*.722,-9.22+.086*cos(.471*x),-y*.719-1.949))
                rad=(.498+.245*cover)*R.uniform(.916,1.041)
                m=bank[k,idx][0]
                v=[pos+(V((cos(a)*rad,.0,sin(a)*rad))) for a in np.arange(circles)*(tau/circles)]
                at[k].face(m,v)
    row={k:v.done() for k,v in at.items()}
    def show(f,sh):
        for k,r in row.items():r.hide_render=(6 if f<119.501 else 5)!=k
        for (k,i),(m,l) in bank.items():
            on=(6 if f<119.501 else 5)==k
            l.inputs[0].default_value=ink(['FFEBA4','FFF2E0','BFE2FF','FFAA61'][i])
            l.inputs[1].default_value=[8.914,16.32,29.4,20.312][i]*(.947+.111*cos(f*.183+2.73*i))*(1.-.784*e(f,131.,138.)) if on else 0.
    pellicle.frameset.append(show)

