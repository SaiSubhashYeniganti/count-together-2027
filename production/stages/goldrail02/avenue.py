"""Look into the opening a little before the full sweep. The next
house in the other cut takes over that movement when she steps outside."""
from junction import *
import southbank as sb,openriver,riveredge
def v(f):
    t=f-96.
    k=e(t,16.176,45.173)
    u=e(t,26.43,54.176)
    d=bell(t,12.31,5.417)
    lean=bell(t,40.27,8.731)
    # One small anticipatory adjustment, overcorrect and ease back
    look=e(t,28.48,47.63)+.063*bell(t,44.261,3.81)
    step=e(t,27.07,50.02)
    eye=V((-.64347+.069*k+.017*step,-.22347+.081*k+.092*step,1.8-.028*u-.008*d+.007*lean+.028*step))
    yaw=pi/4+.017*lean-.033*u-.106*look
    pitch=radians(7.77+.19*d-2.34*k-1.807*u+5.3*look)
    target=eye+V((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
    return lens(eye,target,29.53,2.821-.248*e(t,21.,39.)+1.746*look,7.961,.00631+.0094*lean-.026*step)
def grip(f,s=False):
    v(f)
    operator(f-96.,.386,'THE_CLOSEUP',172)
def run():
    sb.position=grip
    riveredge.simple()
