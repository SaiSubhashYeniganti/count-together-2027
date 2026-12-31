"""A glimpse of warm rooms behind softly lit folds.
Off-axis shadow cutters only affect the light. They never appear to camera,
in glass, transmission, or indirect illumination. World positions in metres."""
from junction import *
import lane,balcony,patchwork
from surface import stage
@lru_cache(None)
def track():
    with np.load(ROOT/'motion'/'housecall.npz') as data:return {k:data[k] for k in data.files}
def cutter(q,g,seq,base,f0,start):
    data={k[len(seq)+1:]:v for k,v in track().items() if k.startswith(seq+'_')}
    P=data
    # Envelopes cover the spine and shoulders. Use the actual span in the
    # performance to orient each upper section in three dimensions.
    pole=(P['Head']-P['Neck1'])
    pole=pole/(np.linalg.norm(pole,axis=1,keepdims=True)+1.e-8)
    shoulder=P['LeftArm']-P['RightArm']
    def roll(x):
        return x/(np.linalg.norm(x,axis=1,keepdims=True)+1.e-8)
    high=roll(P['Spine1']-P['Hips'])
    turn=roll(np.cross(high,shoulder))
    side=roll(np.cross(turn,high))
    bodies=[]
    def segment(a,b,r,s=1.,right=None):
        z=.5*(a+b)
        length=np.linalg.norm(b-a,axis=1,keepdims=True)
        l=roll(b-a)
        e0=roll(np.cross(l,turn if right is None else right))
        e1=roll(np.cross(e0,l))
        bases=np.stack([e0*r,e1*r*s,l*(.5*length+.44*r)],axis=1)
        bodies.append((z,bases))
    head=P['Head']+pole*.061
    segment(head-pole*.099,head+pole*.093,.101,1.084)
    segment(P['Spine1'],head,.079)
    neck=(P['LeftArm']+P['RightArm'])*.5
    segment(neck+.024*high,.6*P['Spine']+.4*P['Hips'],.239,.574)
    segment(P['Hips']-.21*high,P['Spine'],.198,.671)
    for u in ['Left','Right']:
        segment(P[u+'Arm'],P[u+'ForeArm'],.078)
        segment(P[u+'ForeArm'],P[u+'Hand'],.055)
        segment(P[u+'UpLeg'],P[u+'Leg'],.109)
    M=12;N=9
    v,u=np.meshgrid(np.linspace(-pi/2,pi/2,N),tau*np.arange(M)/M,indexing='ij')
    vec=np.stack([np.cos(v)*np.cos(u),np.cos(v)*np.sin(u),np.sin(v)],-1).reshape(-1,3)
    faces=[]
    for p in range(len(bodies)):
        for a in range(N-1):
            at=p*N*M+a*M
            for j in range(M):
                k=(j+1)%M
                faces.append((at+j,at+k,at+k+M,at+j+M))
    A=np.stack([b[0]for b in bodies],1);B=np.stack([b[1]for b in bodies],1)
    zero=P['Head'][start]*[1.,1.,0.]
    def axes(f):
        t=np.clip((f-f0)*5.+start,0,len(A)-1.0001)
        i=int(t);u=t-i
        a=A[i]*(1.-u)+A[i+1]*u
        d=B[i]*(1.-u)+B[i+1]*u
        return a[:,None,:]+(vec@d)+np.asarray(base)-zero
    o=stage('Light cutter only',axes,axes(f0),[local('120E0C')],faces,smooth=True,steps=2,parent=g)
    o.visible_camera=o.visible_diffuse=o.visible_glossy=o.visible_transmission=o.visible_volume_scatter=False
    o.visible_shadow=True
def blind(g,z,width,r):
    # Tapered pinch pleats in cotton voile. A blue-painted sash and another
    # net stand between us and it. No transparency, oblique or direct.
    k=Carpenter(g,'Hanging shade')
    cloth=pbr('Loose cotton','FCE7CA',.798,sheen=.433,translucent=.826)
    hem=pbr('Border','B68A60',.772,translucent=.622)
    line=(np.linspace(0.,1.,151))
    def at(u,v):
        x=width*(u-.5)
        p=(u*(11.94+r*.636)+.083*sin(29*u)+v*.081)*tau
        y=.26+.044*sin(p)+.021*sin(p*1.916)+.02*cos(11.6*u+v)
        return (x,y,z+v)
    marks=[-.071,.07,.094,.99,1.027,2.021,2.045,2.47]
    for i,(a,b) in enumerate(zip(marks,marks[1:])):
        for u,v in zip(line,line[1:]):
            k.face(cloth if i not in [1,5] else hem,[at(u,a),at(v,a),at(v,b),at(u,b)])
    k.done()
def houses():
    place=lane.room
    def below(q,x,lo,w,h,k,mode,bright,project):
        if k not in [456,732] or mode!='fixed' or not .51<lo<1.16:
            return place(q,x,lo,w,h,k,mode,bright,project)
        g=q.g
        print('OCCUPIED',k,g.name,x,lo,w,h,flush=True)
        pale=lime('B18F84')
        for side in [-1,1]:
            q.box(pale,side*(w*.5+.169),1.534,lo+1.241,.097,3.21,2.612)
            q.box(pale,0.,1.54,lo+h*.51+side*1.286,w+.41,3.02,.128)
        q.box(pale,0.,2.713,lo+1.21,w+.342,.118,2.48)
        blind(g,lo,w+.143,k%3)
        a=area('Shaded light',(-.154 if k==732 else .153,1.047,lo+(1.016 if k==732 else .941)),(.147,.126,lo+1.5),
            82.78 if k==732 else 64.72,'FF945A' if k==732 else 'FDEFCF',(.272,.341) if k==732 else (.41,.382),g)
        a.visible_glossy=False
        if k==732:cutter(q,g,'82_12',(-.037,.625,lo),157.22,184)
        else:cutter(q,g,'14_36',(.008,.692,lo),172.76,917)
    lane.room=below
    prev=Carpenter.plate
    def plate(q,m,x,y,z,w,h,rect,px=(1672,941)):
        if q.name=='The next flat' and y==.22 and rect in [(0,21,931,862),(896,87,1672,851)]:return
        return prev(q,m,x,y,z,w,h,rect,px)
    Carpenter.plate=plate
def test():
    houses()
    patchwork.run()
