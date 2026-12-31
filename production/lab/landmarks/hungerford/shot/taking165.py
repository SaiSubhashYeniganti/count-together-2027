"""Private 165. j120:168 corresponds to 165 k192:240, 164 k240:288, return03 f96:144."""
from guard99 import verified
from math import atan2,hypot,sin,cos,pi,exp,radians
from mathutils import Vector as V
import studio as st

# Eye coordinates are upstream, inland, up in metres. The pupil is fixed.
# Match the apparent wheel size and vertical composition in return03.
# Use the 29.53 mm lens, hold the head and leave the bay mechanism live.
PUPIL=(16.,-386.,17.68)
DEPTH=hypot(*PUPIL[:2])
OFFSET=.00045
ANGLE=-atan2(PUPIL[0],-PUPIL[1])+OFFSET
ROOT=(-DEPTH*sin(OFFSET),DEPTH*cos(OFFSET),-PUPIL[2])
LENS,SENSOR=29.53,36.
PITCH,ROLL=radians(7.51),.00631
F=LENS*640./SENSOR
STOP,FOCUS=16.,1.70
FORWARD=V((0.,cos(PITCH),sin(PITCH)))
RIGHT=V((cos(ROLL),-sin(PITCH)*sin(ROLL),cos(PITCH)*sin(ROLL)))
UP=V((-sin(ROLL),-sin(PITCH)*cos(ROLL),cos(PITCH)*cos(ROLL)))
COUNT_DEPTH=.831
COUNT_XY=(320.1,177.9)
CENTRE=tuple((FORWARD+RIGHT*((COUNT_XY[0]-320.)/F)+UP*((180.-COUNT_XY[1])/F))*COUNT_DEPTH)
LINTEL=.8295
BAY_EYE=V((-.6422,-.2226,1.8))
BAY_ANGLE=pi/4
RIGHT_X=.8125
LEAF=(-.861,.856,.017)
HANDLE=(.783,-.078,1.646)
BOTTOM=1.051
THICK=.044

def world(x,y,z):
    return V((ROOT[0]+x*cos(ANGLE)-y*sin(ANGLE), ROOT[1]+x*sin(ANGLE)+y*cos(ANGLE),z-PUPIL[2]))

def room(x,y,z):
    a=V((x,y,z))-BAY_EYE
    return V((cos(BAY_ANGLE)*a.x-sin(BAY_ANGLE)*a.y,
              sin(BAY_ANGLE)*a.x+cos(BAY_ANGLE)*a.y,a.z))

def project(p):
    v=V(p)
    d=FORWARD.dot(v)
    return (320.+F*RIGHT.dot(v)/d,180.-F*UP.dot(v)/d)

def optical_blur(depth):
    return F*(LENS*.001)*abs(depth-FOCUS)/(depth*STOP*(FOCUS-LENS*.001))

def fit():
    cam=st.lens((0.,0.,0.),FORWARD,LENS,FOCUS,STOP,roll=ROLL)
    cam.data.clip_start=.041
    cam.data.clip_end=3600.
    return dict(pupil_in_Eye_m=PUPIL,yaw_radians=ANGLE,offset_radians=OFFSET,
        lens_mm=LENS,gate_mm=SENSOR,pitch=PITCH,roll=ROLL,fstop=STOP,
        focus_m=FOCUS,c_o_c_diameter_px=[optical_blur(d) for d in (COUNT_DEPTH,1.14,DEPTH)],
        pupil_world=(0,0,0),pupil_in_room=tuple(BAY_EYE),count_world_m=CENTRE,
        wheel_hub_xy=project(world(0.,0.,70.)),crown_xy=project(world(0.,0.,135.)),
        upstream_chord_xy=project(world(60.,0.,70.)),
        downstream_chord_xy=project(world(-60.,0.,70.)),count_xy=project(CENTRE))

# Same four displacements and acceleration spans as return03/src/leftbay.step.
# The tiny preload is against the sealing brush on the last syllable of Six.
KNOTS=[(.0026,115.,118.1),(.016,123.23,127.33),(.329,126.42,142.15),(.061,135.7,146.77)]

def travel(j,control):
    if control=='hold':return 0.
    return sum(d*st.e(j-24.,a,b) for d,a,b in KNOTS)

def point(j,control,xyz):
    return room(LEAF[0]+xyz[0]-travel(j,control),LEAF[1]+xyz[1],LEAF[2]+xyz[2])

def draft(j,control):
    if control=='hold':return 0.
    return .464*st.e(j,149.56,162.94)+.536*st.e(j,157.77,169.95)

DRAPE_TRAVEL=.1254

def cloth_edge(j,control):
    return (.3202-DRAPE_TRAVEL*draft(j,control),.436,.0583)

def track(j,control):
    edge=point(j,control,(RIGHT_X,.019,1.741))
    brass=point(j,control,HANDLE)
    def x(f):return project(cloth_edge(f,control))[0]
    return dict(glass_translation_m=-travel(j,control),edge_x=project(edge)[0],
                handle_xy=project(brass),handle_world_m=tuple(brass),
                upright_front_m=tuple(edge),return_xy=project(cloth_edge(j,control)),
                return_velocity_px_per_frame=(x(j+.01)-x(j-.01))/.02,
                corner_xy=project(room(.023,.784,1.94)))
