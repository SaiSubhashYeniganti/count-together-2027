from junction import *
from blocks import skyline
def roofs():
    q=Carpenter(None,'Beyond the street')
    watchers=[]
    def lit(hue,watts):
        m,l=emission('Roof windows',hue,watts)
        m.cycles.emission_sampling='NONE'
        watchers.append((l,hue,watts))
        return m
    paints=[
        local('131823',.468,.693),local('31374B',.323,.574),local('172439',.296,.43),
        local('161E28',.317,.61),lime('91694F'),lime('BBA397'),local('4A5861',.361,.61),
        local('172734',.314,.317),local('69422A',.447,.527),local('8D6E4C'),local('9D786A'),
        local('312723'),lit('FFAD5E',.0297),lit('FFCB8B',.072),lit('FAB365',.143),
        lit('DD9B44',.039),lit('D2AA86',.078),lit('BDDCF9',.039),
        lit('8CBAFF',.234),lit('539095',.115),lit('9CB3E9',.009),lit('FFD18C',.28),
        lit('FFBB76',.94),lit('FFE5BC',1.91)]
    for n,parts in skyline:
        for m,bump,close,poly in parts:
            face=[proj(x,y,z-bump)for x,y,z in poly]
            q.face(paints[m],face)
            if not close:continue
            back=[proj(x,y,z+(.003 if bump else .27))for x,y,z in poly]
            for i,(a,k) in enumerate(zip(face,back)):
                q.face(paints[7],(a,face[i-1],back[i-1],k))
    q.done()
    @tick
    def reflect(f):
        # Dark glazing before the burst. A few lights stay in the offices.
        u=e(f,239.44,239.65)
        for i,(l,hue,w) in enumerate(watchers):
            pilot=(.271 if i==1 or i==6 else .0031 if i==9 or i==10 else .0051)
            l.inputs[1].default_value=w*(pilot+u*(.39-.245*e(f,240,259))*(.88+.216*cos(.133*f+.54*i)))
def fixture():
    # Suspended arc light seen directly from below
    metal=local('17221F',.396,.477);bronze=local('74512D',.286,.791)
    edge=local('563425',.43,.692);wire=local('36252D',.369,.5)
    R=4.293
    for name,x,y,w,h,z,paint in [('Housing',254,175.5,45.3,112,R,metal),('Copper bezel',254,175.5,40.,107.,R-.092,bronze),('Reflection',254,175,35.51,102.,R-.128,metal)]:
        def arc2(a,b):
            return [(x+w*.5*cos(t),y+(.5*h-w*.5)*sin(a+pi/2)+w*.5*sin(t)) for t in np.linspace(a,b,29)]
        grid=arc2(-pi,0)+arc2(0,pi)
        fg=[proj(x,y,z) for x,y in grid]
        bg=[proj(x,y,z+.129) for x,y in grid]
        m=len(bg)
        bevel(mesh(name,fg+bg,[tuple(range(m-1,-1,-1)),tuple(range(m,m*2))]+[(i,(i+1)%m,(i+1)%m+m,i+m)for i in range(m)],paint),.0117,3)
    for y in []:
        for r,c in [(14,bronze),(12,wire),(10,edge),(8,bronze),(7,lit('FF8F28',.36)),(5,metal),(3.43,lit('FFAB4E',4.12))]:
            disk('Arc glass',proj(254,y,R-.128-(17-r)*.004),r*R/F,c,n=45)
        for xy in np.arange(0,360,45):
            u=sin(xy*D);v=cos(xy*D)
            line('Guard',[proj(254+u*14,y+v*14,R-.188),proj(254+u*6,y+v*6,R-.212)],.0041,wire,res=1)
    # Raised enamel street clock. Keep the far timing silent until the minute.
    h=R-.223
    centre=proj(254,174,h)
    iron=local('172433',.383,.412)
    ochre=local('C9A15A',.323,.623)
    amber=lit('FFCF81',.883)
    for dx in [-1,1]:
        for dy in [-1,1]:
            for i in range(3):
                x=254+dx*(i+1)*3.97
                y=174+dy*(31-1.84*i)
                line('Pressed ribs',[proj(x,t,R-.149) for t in [y,y+dy*(12-i*.93)]],.0084,bronze)
            sphere('Flat head',proj(254+dx*12.33,174+dy*32.4,R-.14),.01128,ochre,n=7)
    for r,c in [(23.87,bronze),(20.816,iron),(18.696,ochre),(17.573,iron)]:
        disk('Enamel',centre+V((0,0,.0017*r)),r*h/F,c,n=64)
    for i in range(60):
        a=tau*i/60
        strong=i%5==0
        line('Minute marks',[centre+V((sin(a),-cos(a),0))*j*h/F for j in [14.21 if strong else 15.76,16.42]],.0061 if strong else .0036,amber if strong else ochre,res=1)
    line('Hour',[centre+V((0,v,-.013)) for v in [-.14,.0312]],.0097,amber)
    g=group('Final sweep',centre+V((0,0,-.032)))
    line('Seconds',[(0,-.181,0),(0,.054,0)],.0042,lit('FF9B62',1.8),g)
    sphere('Pin',centre+V((0,0,-.039)),.0231,bronze,n=12)
    moving(g)
    @tick
    def watch(f):
        value=(f-240)/24.
        g.rotation_euler.z=value*tau/60
    for t in (-1,1):
        x0=254+t*11.31
        traj=[proj(x0+2*sin(x*tau/3),174+t*(35+x),R-.154) for x in np.linspace(0,8.531,27)]
        line('Art Deco vent',traj,.00572,ochre,res=1)
    for x,y,X,Y,H in [(254,128,242,54,6.74),(254,227,278,291,8.8),(244,139,196,22,9.7)]:
        loc=proj(x,y,R+.057);end=proj(X,Y,H)
        path=[mix(loc,end,t)+V((0,0,-.611*t*(1.-t)))for t in np.linspace(0,1,22)]
        line('Electric',path,.00691,wire,res=1)
def demo(plain=False):
    houseLight()
    community(False)
    if not plain:roofs();fixture()
    @tick
    def shoot(f):overhead(f)
    pellicle.camera(ev=-.384,gr=.62)
def test():demo()
def open():demo(True)
