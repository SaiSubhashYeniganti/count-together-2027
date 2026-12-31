"""Two breaths. A bent paper sleeve remembered as a spiral.
Material distance is invariant. Positive out along the barrel, left when seen
from its other end. World translation and rotation of the unseen mouth are
independent of camera motion. Millimetre details printed on the paper."""
import studio as st
from studio import *
from surface import stage,grid,normal
import numpy as np
from functools import lru_cache
from mathutils import Matrix
def breathe(f):
    # Compression leads the unrolling by several tens of milliseconds.
    # A second laughing breath follows the look up.
    puff=e(f,191.63,197.78)-e(f,205.32,212.3)+e(f,239.964,245.03)-e(f,283.19,292.36)
    pressure=e(f,190.62,195.21)-e(f,203.59,210.17)+e(f,239.42,242.93)-e(f,280.21,290.8)
    trem=bell(f,200,6.25)*sin(1.07*(f-197.23))
    d=.0192+.1697*puff+.0158*bell(f,197.7,1.277)-.0058*bell(f,244,2)+.0027*trem+.0032*bell(f,273,19.1)*sin(.251*f)
    drop=e(f,197.605,203.4)-e(f,204.02,212.96)
    return d,pressure,drop,trem
def setup(f):
    d,p,h,k=breathe(f)
    turn=e(f,213.54,242.75)
    ready=e(f,182.89,192.14)
    up=e(f,236.83,245.46)
    drop=e(f,293.11,307.35)
    anticipation=bell(f,196.7,2.788)
    lifted=bell(f,245,4.86)
    tired=sat((f-250)/51.)
    trem=bell(f,210.7,5.193)
    # The head has its own moving centre. The lips roughly follow an arc.
    lift=-.12*(1-ready)+.003*anticipation-.0025*h+.0224*bell(f,203.49,5.139)+.0031*cos(f*.619)*trem-.0286*bell(f,216.,5.094)
    centre=(.155-.087*ready+.004*h+.077*turn+.127*(e(f,208.11,219.67)-e(f,232.31,246.11))+1.135*(1.-e(f,143.03,181.56))+.247*(1.-e(f,172.36,190.02))-.023*up+.011*sin(.149*f)*turn+.14*drop+.017*bell(f,219,7.4)+.093*up,
            .312-.235*turn+.047*turn+turn*(.011*cos(.207*f)-.002*lifted+.009*tired)+.011*h-.0062*anticipation+.0042*up-.037*e(f,278.3,290.7),
            -.301+lift+.358*turn+.013*lifted+.018*sin(.296*f+.461)*turn-.038*drop+.118*up)
    # Yaw is changing before the second breath. Keep the collar outside the
    # upper aperture even at full extension. Roll is from a real sideways tilt.
    yaw=-.663+.119*(1-ready)+.0277*h-.009*k+.048*trem+.913*turn-.166*lifted
    elevation=.17+.016*anticipation-.034*h+.022*sin(f*.672)*trem+.019*cos(.24*f)
    a=np.array([sin(yaw)*cos(elevation),cos(yaw)*cos(elevation),sin(elevation)])
    b=np.array([-.118+.047*sin(.18*f+.28)+.236*drop,
                 -.102+.037*sin(.152*f+.511)+.12*drop-.047*lifted,
                 .991-.081*drop])
    c=normal(a*(1.-turn)+b*turn)
    u=np.array([0.,0.,1.])*(1.-turn)+np.array([-.99,-.152,.147])*turn
    y=normal(np.cross(u,c));z=normal(np.cross(c,y))
    rough=.113+.043*sin(.099*f)-.11*trem+.267*turn
    return np.array(centre),c,y*cos(rough)+z*sin(rough),z*cos(rough)-y*sin(rough)
length=.232
n=321
m=23
collar=.084
@lru_cache(32)
def sleeve(f):
    # Baked moments from accumulated arc length. An Archimedean roll of
    # diminishing radius swells to a tube only behind the pressure front.
    base,x,y,z=setup(f)
    D,P,H,S=breathe(f)
    L=length;ds=L/(n-1)
    u=np.linspace(0,L,n)
    radius=.00676
    b=.00154/tau
    swirl=.117*sin(.188*f)+.153*H+.411*S
    def angle(a):
        v=np.minimum(a,D)
        rad=np.sqrt(radius**2+2*b*(L-v))
        lift=np.maximum(0.,a-D)
        ramp=1.-np.exp(-lift/.00326)
        phi=(rad-np.sqrt(radius**2+2*b*(L-a)))/b
        tan=np.clip(v/max(.01,D),0,1)
        w=v/L
        droop=.069*sin(.536*f)-.127*P-.59*H-.069*S-.391*bell(f,284.,4.8)+.067*bell(f,205.43,1.93)
        recovery=.046*np.sin(52.*v-1.63*f+.399)*np.exp(-.113*max(0,f-195.81))
        # Weight pulls down. The last few centimetres at the flattened tip react first.
        return w**1.14*droop+.022*np.sin(v*57+swirl)*P+w*recovery+phi*ramp
    mid=angle(u[:-1]+ds*.5)
    at=angle(u)
    swivel=swirl*np.sin(u*pi/L)*.163
    pan=swirl*np.sin((u[:-1]+ds*.5)*pi/L)*.163
    vx=np.r_[0,np.cumsum(np.cos(mid)*np.cos(pan))*ds]
    vz=np.r_[0,np.cumsum(np.sin(mid)*np.cos(pan))*ds]
    vy=np.r_[0,np.cumsum(np.sin(pan))*ds]
    o=base[None,:]+x*(collar+vx[:,None])+z*vz[:,None]+y*vy[:,None]
    a=at[:,None]
    vel=(x*np.cos(a)+z*np.sin(a))*np.cos(swivel[:,None])+y*np.sin(swivel[:,None])
    v=normal(np.cos(a)*z-np.sin(a)*x)
    w=normal(np.cross(v,vel))
    roll=(u/L*(.172*sin(.104*f)-.093*S)+.018*np.sin(u*84.17))[:,None]
    A=w*np.cos(roll)+v*np.sin(roll)
    B=v*np.cos(roll)-w*np.sin(roll)
    p=np.clip((D-u-.001)/.026,0,1)
    p=p*p*(3.-2*p)
    p*=.851+.149*P
    p=np.maximum(p,(1.-np.clip(u/.015,0,1))**1.3*.991)
    width=.01731-.00569*p
    rad=.000561+.01074*p
    t=np.linspace(0,tau,m)
    c=np.cos(t)[None,:];s=np.sin(t)[None,:]
    creases=np.sin(u[:,None]*991.+np.sin(t*4.02-.66)[None,:])*np.cos(u[:,None]*47.+t[None,:]*2.03)
    working=(.999+.017*creases+.019*np.sin(t*3.013+u[:,None]*83.))
    # The folded corners remain sharper on the uninflated material.
    cv=np.sign(c)*np.abs(c)**(.91+.09*p[:,None])
    h1=rad[:,None]*s*working
    wd=width[:,None]*cv*(1.+.007*creases)
    return o[:,None,:]+A[:,None,:]*wd[:,:,None]+B[:,None,:]*h1[:,:,None]
def inks():
    def paper(c,second,me=.131,rough=.413):
        mat=pbr('Blowout',c,rough,me,coat=.424 if me<.5 else .193,sheen=.188,translucent=.117 if me<.5 else 0)
        nd=mat.node_tree;L=nd.links.new;N=nd.nodes.new
        t=N('ShaderNodeTexCoord');scale=N('ShaderNodeMapping')
        L(t.outputs['UV'],scale.inputs[0]);scale.inputs[3].default_value=(14.51,2.56,1)
        noise=N('ShaderNodeTexNoise')
        L(scale.outputs[0],noise.inputs[0]);noise.inputs['Scale'].default_value=14.
        noise.inputs['Detail'].default_value=3.;noise.inputs['Roughness'].default_value=.6
        avg=N('ShaderNodeValToRGB')
        avg.color_ramp.elements[0].color=ink(c);avg.color_ramp.elements[0].position=.239
        avg.color_ramp.elements[1].color=ink(second);avg.color_ramp.elements[1].position=.768
        L(noise.outputs[0],avg.inputs[0])
        bump=N('ShaderNodeBump');bump.inputs['Distance'].default_value=.000123
        bump.inputs['Strength'].default_value=.443;L(noise.outputs[0],bump.inputs['Height'])
        p=nd.nodes['Principled BSDF']
        L(avg.outputs[0],p.inputs[0]);L(bump.outputs[0],p.inputs['Normal'])
        if me<.5:
            tx=next(t for t in nd.nodes if t.type=='BSDF_TRANSLUCENT')
            L(avg.outputs[0],tx.inputs[0])
        return mat
    return [paper('B40713','F72C0E'),paper('EA8924','FFDC80',.72,.347),paper('FFF6C7','FFE0AB',.19,.386),paper('871025','BA1117')]
def foil(mats):
    # Fine crepe fringe torn unevenly. Separate strips deform under inertia and
    # short gusts from moving quickly for the view.
    r=np.random.default_rng(118)
    N=41
    strip=14
    phase=np.arange(N)*tau/N+r.uniform(-.047,.047,N)
    length=r.uniform(.021,.049,N)
    width=r.uniform(.00113,.00351,N)
    sw=r.uniform(.28,.831,N)
    curl=r.uniform(-2.3,2.26,N)
    spin=r.uniform(0,6.283,N)
    u=np.linspace(0,1,strip)[None,:]
    def plume(f):
        centre,x,y,z=setup(f)
        d,p,h,recoil=breathe(f)
        time=.25*f*sw[:,None]
        phase0=phase[:,None]+.107*np.sin(6.137*u+time+spin[:,None])
        perp=np.cos(phase0[:,:,None])*y+np.sin(phase0[:,:,None])*z
        other=np.cross(perp,x)
        curl0=curl[:,None]*u+.41*np.sin(spin[:,None]+time+u*8)
        twist=perp*np.sin(curl0[:,:,None])+other*np.cos(curl0[:,:,None])
        tip=.0073+(np.sin(u*2.1)*.576+sw[:,None]*u)*length[:,None]*.667
        delta=length[:,None]*u
        centre=centre+x*collar
        # Real vertical. The paper stays attached to the collar.
        gravity=(.026+np.sin(time+spin[:,None])*.22+.11*recoil)*u*delta
        pos=centre+x*delta[:,:,None]*(.59+p*.159)+perp*tip[:,:,None]
        pos[:,:,2]-=gravity+.0136*u*u
        pos+=other*(np.sin(time+spin[:,None]+u*4.71)*u*.004)[:,:,None]
        tangent=twist*(width*.5)[:,None,None]
        return np.stack([pos-tangent,pos+tangent],axis=2)
    faces=[]
    for j in range(N):faces.extend([(k-2,k-1,k+1,k)for k in range(j*2*strip+2,(j+1)*2*strip,2)])
    o=stage('Tinsel',plume,plume(194),mats,faces,uv=np.tile([(t,v)for t in np.linspace(0,1,strip)for v in (0,1)],(N,1)).tolist(),smooth=True)
    o.data.polygons.foreach_set('material_index',np.repeat(r.choice([0,1,1,1,2,3],N),strip-1).astype('i'))
def party():
    # The stripes are printed at rest in the material frame.
    mats=inks()
    uv=[(u,t)for u in np.linspace(0,1,n)for t in np.linspace(0,1,m)]
    t=stage('Tissue tube',sleeve,sleeve(191),mats,grid(n,m),uv,True)
    i,j=np.mgrid[:n-1,:m-1]
    u=(i+.5)/(n-1)
    v=(j+.5)/(m-1)
    a=(u*4.167+v)%1
    which=np.where((a<.181)|((a>.393)&(a<.457)),1,np.where((a>.212)&(a<.317),2,0))
    which=np.where((v<.039)|(np.abs(v-.5)<.026),3,which)
    t.data.polygons.foreach_set('material_index',which.ravel().astype('i'))
    g=group('Mouthpiece')
    g.rotation_mode='QUATERNION'
    moving(g)
    plastic=pbr('A painted whistle','B71023',.239,.143,coat=.542)
    brass=pbr('Glazed band','EE9A2D',.291,.611,coat=.278)
    qa=(0,pi/2,0)
    lathe('Reed shell',(0,0,0),[(.009,0),(.0085,.024),(.0067,.037),(.0073,.059),(.009,.072),(.01,.087),(.0087,.087)],plastic,41,g,qa)
    for i in [.052,.066,.078,.085]:
        cylinder('Ring',(i,0,0),.00854+i*.03,.00394,brass,g,qa,n=41,rounding=.0003)
    @tick
    def lift(f):
        pos,x,y,z=setup(f);g.location=pos
        g.rotation_quaternion=Matrix([x,y,z]).transposed().to_quaternion()
    foil(mats)


def lamp():
    pale=area('Lantern',(.317,.688,-.089),(.096,.21,-.269),5.7,'FFBD7C',(.211,.302))
    pale.visible_glossy=False
    spill=area('Street',(-.729,-.118,.521),(.0,.28,-.29),13.04,'FFE4C8',(.503,.261));spill.visible_glossy=True
def test():
    from above import turn
    import pellicle
    sky('6B90B7',.148);lamp()
    party()
    @tick
    def shoot(f):
        turn(f)
        c=st.S.camera;c.data.dof.use_dof=True
        if f<232:c.data.dof.focus_distance=.324;c.data.dof.aperture_fstop=3.931
    pellicle.camera(ev=-.384,glow=.019,gr=.516)

