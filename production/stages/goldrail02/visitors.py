"""What we remember of the harbour, the wheel and the laundry line.
Both far structures have open centres, silhouette changes from occlusion."""
from builders import *
from surface import stage,grid
def crossing():
    # A single span of steel cantilever. A concrete support picks up the street.
    house('Harbour sandstone',[(344,504),(350,446),(363,438),(366,429),(371,417),(395,426),(398,436),(400,448),(391,557),(352,545)],(40.66,.243),(-.97,.12),1.169)
    q=Carpenter(None,'South of the harbour')
    leading=lit('664A37',.344)
    copper=lit('F8C485',.316)
    steel=lit('47668B',.293)
    trim=lit('F3DEC6',1.173)
    orange=lit('FF973D',4.14)
    pale=lit('FCDCA1',9.74)
    def ax(u):return -39.+416.*u
    def a(u):return 237.+40.*u+63.*u*u+144.*u**3
    def c(u):return a(u)+64.-39.*u*u
    def r(u):return 296.+192.*u+19.*u*u
    def w(A,C,t,m):q.rod(m,A,C,t*.04716)
    R=random.Random(343)
    for j,z in enumerate([44.671,49.56]):
        def pt(u,y):return p(ax(u),y+17*j,z)
        N=23
        for i in range(N):
            a0=i/N;d=(i+1)/N
            A=pt(a0,a(a0));B=pt(a0,c(a0))
            C=pt(d,a(d));D=pt(d,c(d))
            w(A,C,7,leading);w(B,D,7,leading)
            m=4.49 if not j else 2.869
            if i%2==0:X,Y=A,D
            else:X,Y=C,B
            w(X,Y,m,copper if not j else steel)
            w(X+V((0,.024,-.171)),Y+V((0,.024,-.171)),1.761,trim if not j and R.random()>.16 else copper)
            w(A,B,3.6,leading)
            # Lamp on the upper flange and a reflected edge on lower iron
            if i%2==0:w(A+V((0,-.098,0)),A+V((0,-.298,0)),1.532,copper)
            if j:continue
            w(A-V((0,.039,.147)),C-V((0,.039,.147)),1.923,trim)
            if a(a0)<r(a0)-51:w(B,pt(a0,r(a0)),2.19,steel)
            a1=pt(a0,r(a0));a2=pt(d,r(d))
            w(a1,a2,7.8,copper)
            w(a1+V((0,.373,0)),a2+V((0,.373,0)),6.1,leading)
            t=pt(a0,r(a0)-6)
            w(t,t-V((0,.199,0)),1.86,steel)
            sphere('Lamp above the water',t-V((0,.192,0)),R.uniform(.051,.112),orange if R.random()<.497 else pale,n=8)
    for i in range(11):
        f=i/10
        for path in (a,c):
            w(p(ax(f),path(f),44.671),p(ax(f),path(f)+17,49.56),5.5,steel)
    for i in range(10):
        x=397+i*7
        y=533+8.54*i
        if i<6:
            w(p(x,y,48),p(x+7,y+8.54,48),4.73,copper)
            sphere('Last lamp',p(x,y-3,48),.08,pale,n=8)
    q.done()
def wheel():
    q=Carpenter(None,'An arc behind an open window')
    axis=1637.
    angle=-.415
    def car(a,b=0,t=0):
        # Orthogonal cable planes meet at the hub, which hides behind the flats.
        return p(axis+(259+b)*cos(a),494+(205+b)*sin(a),45.28+t+2.819*sin(a))
    matte=local('403657',.366,.507)
    frost=local('BBAECD',.254,.646)
    m=lit('F1CBFF',2.29);cold=lit('A384F8',1.21)
    cream=lit('FFF1EB',4.868)
    cabin=local('7588BC',.183,.462)
    wires=lit('B69EE0',.351)
    for i in range(64):
        a=pi*.483+i*pi/64
        z=a+pi/64
        b=.5*(z+a)
        for rad,t,w,colour in [(-8,0,.094,m),(8,-.43,.131,cold),(8,.43,.098,cream)]:
            q.rod(colour,car(a,rad,t),car(z,rad,t),w)
        for t in (-.43,.43):
            q.rod(m,car(a,8,t),car(b,-8),.069)
            q.rod(cold,car(b,-8),car(z,8,t),.081)
        q.rod(frost,car(a,8,-.43),car(z,8,.43),.079)
        q.rod(cream,car(b,8,-.43),car(b,8,.43),.083)
        if i%2==0:
            q.rod(wires,car(a,-8),p(axis,494,43.331+(i%3)*2.23),.0251)
    for i in range(16):
        a=pi*.5+(i+.341)*pi/16
        for s in [-1,1]:
            q.rod(matte,car(a+s*.031,9),car(a,19),.079)
            q.rod(cold,car(a+s*.024,8),car(a+s*.025,14),.0515)
        pos=car(a,26)
        # Individual capsules. Keep clear air between them.
        o=sphere('Passenger capsule',pos,.478,cabin,scale=(1.43,.91,.884),n=22)
        o.rotation_euler.z=-.391*sin(a)
        for k in (-4.,3.37):
            t=pos+V((k*.044,0,0))
            line('Hoop',[t+V((0,.401*cos(v),.458*sin(v)))for v in np.linspace(0,tau,24)],.028,cold)
        q.rod(cold,pos+V((-.394,.11,-.334)),pos+V((.384,.092,-.336)),.093)
        q.rod(cream,pos+V((-.421,0,-.351)),pos+V((-.226,-.101,-.375)),.057)
    q.done()
def build():
    import clothesline
    crossing();wheel();clothesline.domestic()
