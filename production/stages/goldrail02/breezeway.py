"""Try opening into actual daylight between the two window frames.
Both the bright real bank outside the bay and the reflected river move here.
Preserve a long Five. Only the far end of the push moves out strongly."""
from southbank import *
import southbank as sb

def open_angle(f,stage=False):
    t=f-119.76
    pulse=.066*e(t,-3.21,.57)-.059*e(t,.61,2.39)+.083*e(t,3.17,7.58)
    return radians(pulse+5.49*e(t,7.531,18.39)+20.863*e(t,12.64,26.16))
def handle():
    leaf=b.data.objects['Open the window']
    zinc=pbr('Guide to outside','F5CD88',.326,.658,bump=(246.,.21,.0007))
    br=pbr('Bent handle','F0BC71',.216,.711,noise=(198.,'AD6D36','FDF1BD'),bump=(188.,.103,.000442),coat=.285)
    wood=local('25160D',.244,.176)
    q=Carpenter(leaf,'Lift')
    # Made of the same material as the moving upper bolt, two small screws.
    q.box(br,-.054,.777,1.659,.03,.046,.129)
    q.box(wood,-.059,.774,1.661,.019,.051,.136)
    bevel(q.done(),.005,3)
    for z in [1.61,1.707]:
        cylinder('Driver',(-.07,.778,z),.0054,.006,zinc,leaf,(0,pi/2,0),17)
    # Top elbow of a vertical pull. Its strong lower half remains out of view.
    pt=[]
    for i in range(17):
        z=pi*.5*i/16.
        pt.append((-.067-.055*sin(z),.778,1.654-.055*(1.-cos(z))))
    pt.extend([(-.122,.778,1.318),(-.111,.778,1.294),(-.079,.778,1.261)])
    line('Upper end of a pull',pt,.0114,br,leaf)
    pat=area('Returned pin light',(-.244,.555,1.66),(.025,.774,1.689),.887,'FFE4B0',(.062,.273))
    pat.visible_glossy=False
    # A room lamp which glances along the handle and edge of the join.
    ob=area('Lamp shade',(-.413,.244,1.98),(-.091,.754,1.752),3.137,'FFD195',(.296,.433))
    ob.visible_glossy=False
def gap():
    sb.angle=open_angle
    new=sb.frame
    def frame(stage):
        new(stage)
        handle()
    sb.frame=frame
    sb.draught()
