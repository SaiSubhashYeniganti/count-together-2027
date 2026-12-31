"""A few hand-thrown paper rectangles. Integrate their tumbling positions on
a common airflow at 240 Hz. Small reflected and transmitted patches only."""
from surface import stage,grid
from studio import *
import numpy as np
def direction(z):
    return z/(np.linalg.norm(z,axis=1,keepdims=True)+1e-10)
fan_on=False
def release(door=0,bright=False):
    fan=fan_on and door==1 and bright
    r=np.random.default_rng(85541 if door!=2 else 35074)
    M=97 if fan else 197 if not door else ((61 if bright else 76) if door==1 else 113)
    k=np.arange(M)
    hi=k<101
    # Left of the lens, and from a different terrace. Originating below the frame.
    origin=np.where(hi[:,None],[-.867,.578,-.08],[1.716,.912,.183])
    origin+=r.normal(0,.03,(M,3))
    velocity=np.where(hi[:,None],[1.543,-1.523,7.39],[-1.648,-.947,7.827])+r.normal(0,[.973,1.023,1.127],(M,3))
    time=np.where(hi,243.58,266.72)+r.normal(0,.562,M)
    mass=r.uniform(.91,1.97,M)
    width=r.uniform(.0054,.0153,M)
    length=width*r.uniform(1.48,3.77,M)
    if door:
        # The top of an open doorway facing the street. Two sizes of
        # handmade tissue in an untidy, crosswise fan towards the balcony.
        origin[:]=[2.114,4.332,5.117]
        origin+=r.normal(0.,.025,(M,3))
        velocity[:]=[-1.441,-3.317,5.821]
        velocity+=r.normal(0,[1.683,.981,1.092],(M,3))
        time[:]=209.417+r.normal(0.,.322,M)
        mass[:]=r.uniform(.619,1.837,M)
        width[:]=r.uniform(.0201,.0352,M)
        length[:]=width*r.uniform(1.541,2.812,M)
        for i in range(5):length[i]=width[i]*6.43
    if door==1 and bright:
        # The far terrace. Cut some broad sweets wrappers, a few narrower strips.
        # Each drifts by its own orientation. Warmer foil coloured by the room.
        width[:]=r.uniform(.0235,.0479,M)
        length[:]=width*r.uniform(1.735,2.632,M)
        length[:9]=width[:9]*r.uniform(3.97,5.11,9)
        origin[:]=[2.114,4.396,4.864]
        origin+=r.normal(.0,.059,(M,3))
        velocity[:]=[-.211,-2.344,6.021]
        velocity+=r.normal(0,[2.312,.666,1.093],(M,3))
        time[:]=209.424+r.normal(0.,.561,M)
        mass[:]=r.uniform(.687,1.473,M)
    if fan:
        # A few pieces adhere to the hand and lift late. The first
        # visible handful should curve across the opening, away from
        # the retreating blower. The throw starts behind the rail.
        delayed=k>=73
        later=r.normal(1.781,.719,M)*delayed
        time[:]=209.349+r.normal(0.,.407,M)+later
        origin[:]=[2.246,4.33,4.797]
        origin+=r.normal(.0,[.057,.031,.028],(M,3))
        origin+=np.outer(time-209.349,[-.055,-.063,.093])
        velocity[:]=[-2.806,-2.62,6.14]
        velocity+=r.normal(0,[1.244,.768,.927],(M,3))
        velocity+=np.outer(delayed,[1.842,.38,-1.417])
        mass[:]=r.uniform(.76,1.57,M)
        width[:]=r.uniform(.0329,.058,M)
        length[:]=width*r.uniform(1.69,2.76,M)
        length[:7]=width[:7]*r.uniform(3.77,5.51,7)
        length[76:79]=width[76:79]*4.512
    if door==2:
        # The kitchen's turn. Hidden just to the left of the gathered folds.
        # Scraps of tissue in two sizes from a single throw through the gap.
        origin[:]=[-3.541,1.114,4.553]
        origin+=r.normal(0.,.038,(M,3))
        velocity[:]=[6.08,.16,4.939]
        velocity+=r.normal(0.,[1.492,.636,1.43],(M,3))
        time[:]=273.113+r.normal(0.,.467,M)
        mass[:]=r.uniform(1.127,2.913,M)
        width[:]=r.uniform(.0151,.0417,M)
        length[:]=width*r.uniform(1.351,2.746,M)
        length[:7]=width[:7]*4.61
    yaw=r.uniform(0,tau,M)
    tumble=r.uniform(1.947,6.183,M)*r.choice([-1,1],M)
    phase=r.uniform(-pi,pi,M)
    curl=r.normal(.0,.533,M)
    def pose(s):
        p=s*tau*tumble+yaw+.73*np.sin(8.317*s+phase)
        q=phase+14.354*s+.932*np.cos(yaw-6.381*s)
        t=2.451*s+2.021*np.sin(3.721*s+phase)+yaw
        v=np.stack([np.cos(p)*np.cos(q),np.cos(p)*np.sin(q),np.sin(p)],axis=-1)
        w=np.stack([-np.sin(q),np.cos(q),np.zeros(M)],axis=-1)
        h=v*np.cos(t[:,None])+w*np.sin(t[:,None])
        j=-v*np.sin(t[:,None])+w*np.cos(t[:,None])
        return h,j,np.cross(h,j)
    N=1360;rate=240
    dt=1./rate
    coords=np.empty((N,M,3))
    coords[0]=origin
    v=velocity.copy()
    for i in range(N-1):
        pos=coords[i]
        h,j,n=pose(i*dt)
        # Broadside drag is strong. A diagonal breeze turns back over the rail.
        air=np.stack([.246+.257*np.sin(pos[:,2]*2.004-i*dt*2.136),-.113+.163*np.cos(pos[:,0]*3.61-2.54*i*dt),.037+.071*np.sin(.79*i*dt-pos[:,1])],axis=-1)
        relative=v-air
        speed=np.linalg.norm(relative,axis=1)[:,None]
        face=np.sum(n*relative,axis=1)[:,None]
        force=-(.37*speed*relative+.99*np.abs(face)*face*n)/mass[:,None]
        force-=direction(np.cross(n,h))*(.431*face*speed)
        v+=dt*(force+np.array([0.,0.,-9.808]))
        coords[i+1]=pos+dt*v
    u,w=np.meshgrid(np.linspace(-.5,.5,5),np.array([-.5,.5]))
    u=u.reshape(1,-1,1);w=w.reshape(1,-1,1)
    def shape(f):
        t=np.clip((f-time)/24,0,(N-1.01)*dt)
        i=np.floor(t*rate).astype(int)
        pos=coords[i,k]+(coords[i+1,k]-coords[i,k])*(t*rate-i)[:,None]
        a,c,n=pose(t)
        # Turnover along the creased axis changes the returning colour.
        turn=.051*np.sin(21.34*t+phase)
        fi=(turn+curl)[:,None,None]*u
        tangent=a[:,None,:]*np.cos(fi)+n[:,None,:]*np.sin(fi)
        skin=pos[:,None,:]+u*tangent*length[:,None,None]+w*c[:,None,:]*width[:,None,None]
        # In a closed fist until release. Behind the camera as it descends.
        hidden=(f<time)|(pos[:,2]<-.41)
        skin[hidden]=origin[hidden,None,:]-.001
        return skin
    mats=[pbr('Mylar',c,rough=.297,metal=m,sheen=.09,coat=.241,translucent=.093)for c,m in [('FFE2B3',.244),('C93C12',.58),('EDAF32',.671),('F66845',.416),('FCE6C2',.412)]]
    if door:
        mats=[pbr('Very light paper',c,rough=.517,metal=m,sheen=.092,coat=.161,glow=power*(.263 if bright else .502),translucent=.191) for c,m,power in [('FFEDB0',.26,1.174),('E9552D',.41,1.423),('FFB62A',.66,.811),('FA5A4B',.175,1.184),('E4DDC4',.35,1.631)]]
    if door==2:
        mats=[pbr('Paper from home',c,rough=.376,metal=m,sheen=.18,coat=.267,glow=power,translucent=.294) for c,m,power in [('F9DE81',.43,.816),('FF362A',.22,.77),('F9CC28',.599,.764),('FC3667',.18,.946),('FFF0C8',.37,1.196)]]
    if door==1 and bright:
        # Uncoated coloured tissue, by the bookcase across the street.
        mats=[pbr('Thin coloured tissue',c,rough=.646,metal=m,sheen=.049,coat=.043,glow=power,translucent=.219) for c,m,power in [('F5D386',.127,.395),('D82930',.095,.537),('EE862C',.112,.398),('E12850',.095,.479),('79B7E8',.186,.442)]]
    if fan:
        mats=[pbr('Foil and pink tissue',c,rough=.512,metal=m,sheen=.068,coat=.127,glow=power,translucent=.216) for c,m,power in [('FFDF62',.372,.717),('F92236',.088,.625),('FF4562',.062,.627),('DB2B67',.12,.673),('FFF3C8',.338,.962)]]
    faces=[(o,o+1,o+6,o+5)for i in range(M) for o in range(10*i,10*i+4)]
    o=stage('The air is full of paper',shape,shape(254),mats,faces,smooth=True)
    o.data.polygons.foreach_set('material_index',np.repeat(r.choice([0,0,0,1,2,2,2,3,3,4],M),4).astype('i'))

