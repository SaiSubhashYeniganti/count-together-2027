"""Small traces of maintenance. Pipe brackets bend just away from the
painted wall. Condensers are boxed and rough. Cut through the distant landing
with a different small house. Lamp pools keep a hierarchy of bright and dark."""
from lane import *
def cooler(q,x,y,z,metal=0):
    b=q.box
    cream=lime('CFD5C9')
    tint=local('1F272A',.426,.518)
    zinc=local('4F4C48',.522,.517)
    rim=local('A3927F',.377,.36)
    L=.836
    b(cream,x,y,z,L,.346,.507)
    b(tint,x+.317,y-.179,z-.071,.172,.037,.286)
    for k in range(11):
        b(zinc,x+.317,y-.218,z+.052-.026*k,.193,.027,.021)
    cylinder('Fan enclosure',(x-.079,y-.183,z),.219,.038,tint,q.g,(pi*.5,0,0),n=33)
    cylinder('Impeller',(x-.079,y-.219,z),.064,.063,zinc,q.g,(pi*.5,0,0),n=13)
    for j in range(-8,9):
        x0=j*.023
        h=sqrt(max(.001,.222**2-x0*x0))*2.
        b(rim,x-.079+x0,y-.238,z,.005,.017,h)
    for j in [-1,1]:
        a=x+j*.326
        b(tint,a,y+.035,z-.293,.053,.471,.056)
        b(tint,a,y+.21,z-.451,.049,.05,.423)
        q.rod(zinc,(a,y+.22,z-.642),(a,y-.129,z-.306),.047)
    line('Refrigerant',[(x+.419,y,z+.021),(x+.541,y+.049,z+.031),(x+.614,y+.246,z-.099),(x+.667,y+.276,z-.348),(x+.736,y+.148,z-.34),(x+.721,y+.167,z+.871)],.029,zinc,q.g,'NURBS')
def pipe(q,x,y,lo,hi):
    light=lime('D7C0AB')
    dark=local('351B10',.368,.249)
    q.box(dark,x,y+.043,(hi+lo)*.5,.134,.103,hi-lo)
    cylinder('Water line',(x,y,(lo+hi)*.5),.058,hi-lo,light,q.g,n=11)
    for n in np.arange(lo+.268,hi-.059,2.43):
        for z,d,m in [(n,.107,dark),(n+.096,.091,light)]:
            cylinder('Pipe joint',(x,y,z),.082,d,m,q.g,n=11)
        q.box(dark,x,y+.09,n,.192,.216,.027)
def basket(q,x,y,z,w,material,slant=.1):
    # Hanging fabric at rest, rounded over the rail.
    paths=np.linspace(0,1,17);lines=np.linspace(0,1,43)
    guide=[(.092,.173),(.091,.072),(.067,-.028),(.037,-.053),(.0,-.061),(-.045,-.047),(-.077,-.008)]
    guide+=[(-.078-s*.067+.032*sin(s*3.5),.741*s)for s in paths[1:]]
    for i,((a,c),(u,v)) in enumerate(zip(guide,guide[1:])):
        def p(d,h,t):
            return (x+w*(t-.5)+h*slant,y+d+.019*sin(t*17.28+h*5)+.014*sin(t*29.-h*3.11),z-h+.034*cos(t*9.16-.873)+t*.031)
        for i1,i2 in zip(lines,lines[1:]):
            q.face(material if i not in (18,20) else cloth('DF9F4D'),[p(a,c,i1),p(u,v,i1),p(u,v,i2),p(a,c,i2)])
def services(g,left,X0,face,fl,level,span):
    q=Carpenter(g,'Remaining cables and drains')
    b=q.box
    if left:
        pipe(q,-.159,-.321,level-4,12.441)
        pipe(q,-6.912,-1.317,-4.9,13.311)
        cooler(q,-2.984,-1.557,level+fl+.494)
        cooler(q,-5.35,-1.547,level+.079)
        basket(q,-2.591,-1.256,level+fl+1.287,.519,cloth('60382D'),.043)
        # The upper curtain hangs under a concrete lip.
        for k in range(3):
            Y=-1.398
            X=-1.927+k*.697
            b(local('211F20',.36,.541),X,Y,level-.46,.021,.036,1.16)
            b(local('1C2022'),X,Y,level-.133,.115,.081,.184)
    else:
        pipe(q,3.379,-.657,-4.4,8.96)
        pipe(q,3.563,-.583,-4.4,8.96)
        cooler(q,1.265,-1.263,level+fl+.449)
        basket(q,2.707,-1.076,level+1.161,.484,cloth('A69B7F'),-.037)
        # Narrow grill, an unused hook, no visible people.
        for j in range(8):
            u=.28+.382*j
            b(local('282C2A',.43,.54),u,-.247,level+fl+1.574,.022,.051,2.262)
    wire=local('1F2024',.49,.302)
    for v in [0,1]:
        for start,finish in ([(-7.016,-.157)] if left else [(3.669,11.235)]):
            z0=level+fl+.371+.05*v
            line('Coax',[(mix(start,finish,uu),-(1.626 if left else 1.296)+sin(uu*2.75)*.116, z0+.188*uu-uu*(1-uu)*(2.06+v*.198))for uu in np.linspace(0,1,43)],.0093 if v==0 else .0063,wire,g)
    q.done()
def other():
    g=group('Between the two homes',(-1.09,15.925,-1.86))
    q=Carpenter(g,'Across the landing')
    b=q.box
    stone=lime('968578')
    b(stone,0,.156,-1.714,3.722,.478,3.429)
    b(lime('B2A58C'),0,.191,.051,3.761,.603,.175)
    b(stone,1.699,0,.391,.148,.157,.739)
    b(stone,-1.564,0,.517,.143,.142,.979)
    metal=local('1D2D32',.471,.46)
    cylinder('Water drum',(-.842,.218,.624),.544,1.18,metal,g,n=28)
    for h in [.246,.385,.835,.93,1.16]:
        cylinder('Tank band',(-.842,.218,h),.553,.037,metal,g,n=21)
    q.done()
    line('Tank feeder',[(-.389,.243,.012),(-.386,.245,1.39),(-.634,.232,1.395),(-.619,.202,1.132)],.043,metal,g)

