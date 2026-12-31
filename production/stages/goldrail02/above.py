"""The turn onto the night sky and the close, imperfect signs of a party."""
from firstnight import *
def focus(f):
    # The focus puller catches the near end of the paper, waits for the glance
    # up and picks up the high street as the lens settles.
    c=st.S.camera
    r=e(f,232.1,240.37)
    c.data.dof.use_dof=True
    c.data.dof.aperture_fstop=3.03+1.31*e(f,238.,253.)
    c.data.dof.focus_distance=1./mix(.156+2.119*e(f,185.2,194.424)+.47*e(f,204.5,211.2),.102,r)
def turn(f,timing=0):
    c=st.S.camera
    # The physical tilt begins as One starts. A very small roll leads the tilt.
    # Acceleration, travel and recovery do not peak together.
    height=1.5143
    t=f-240.
    k=e(f,213.661,240.876)
    r=.32*e(f,215.94,242.91)+.68*e(f,222.684,242.322) if not timing else e(f,216.116,240.61)
    # The shoulder slows after reaching the mark, a small recovery on the cheer.
    r+=.0414*bell(t,-.654,2.843)-.0049*bell(t,5.13,3.72)
    a=1-r
    u=1-e(f,216.11,239.331)
    drift=e(t,2,38);p=e(t,29,109)
    lift=bell(t,-11.87,6.31)
    relax=e(t,2.74,8.64)-e(t,9.24,27.)
    # Lens position describes a short physical arc behind a small upward step.
    c.location=(-.209*(1-k)+.041*lift+.02*drift-.012*p,-.103*(1-k)+.19*sin(height*a)+.014*lift-.018*drift+.023*p,.12*(k-1)+.141*(cos(height*a)-1)+.029*drift-.013*p)
    c.rotation_quaternion=Euler((pi-height*a+.0083*relax+.004*drift-.007*p,-.028*u+.024*lift+.004*drift-.002*p,-.092*lift-.014*u+.0027*relax+.005*p),'XYZ').to_quaternion()
    c.data.lens=MM+.097*drift-.12*p
    operator(f-240,.362,'THE_CLOSEUP',95)
    focus(f)
def parties(ft):
    # Local metallic glints and spill. Night sources at different elevations.
    source=area('Brass',(-.823,-.56,2.124),(-.82,.01,4.36),4.36,'FFB35F',.761)
    source.visible_glossy=False
    colours=[]
    for n,o,aim,hue,watt,size in [
        ('Coffee shop',(-5.84,-3.66,7.16),(-3.77,-3.016,16.91),'FF8753',794.,(.619,2.82)),
        ('Mercury',(8.43,2.18,9.821),(5.1,.81,17.34),'3A83EE',823.,(1.521,.719)),
        ('Faces left',(-11.,4.,24.61),(5.31,.189,.71),'FFB776',2000.,(7.,2.1)),
        ('Faces right',(14.4,2.84,32.74),(3.15,-2.71,1.73),'6F89FE',2200.,8.9),
        ('Off the roofs',(1.71,2.64,3.71),(-2.16,1.423,16.7),'D9BD9D',1129.,8.2),
    ]:
        ob=area(n,o,aim,watt,hue,size);ob.visible_glossy=n in ('Coffee shop','Mercury')
        colours.append((ob,watt,hue))
    def light(f,sh):
        for i,(ob,val,hue) in enumerate(colours):
            ob.data.energy=val*(.106 if f<239.6 else .7+.285*cos(.157*f+.67*i)+1.89*exp(-(f-240)*.241))
    pellicle.frameset.append(light)
def simple_study(fixture1=True,ctl=False):
    level();community(False)
    if not ctl:
        roofs()
        if fixture1:fixture()
    parties(True);skyScene()
    @tick
    def shoot(f):turn(f)
    pellicle.camera(ev=-.384,glow=.023,gr=.592)
def tilt():simple_study()
def open():simple_study(ctl=True)


def natural(first=False):
    if not first:
        level();community(False)
        roofs();fixture()
        parties(True)
    skyScene(new=True)
    @tick
    def shoot(f):turn(f)
    pellicle.camera(ev=-.384,glow=.0247,gr=.592,swatch=True)
def reel():natural()
def skytest():natural(True)

