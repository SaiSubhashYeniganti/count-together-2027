"""Two people make the same gesture at two windows.
A supported head at either end of the cut. Leave the tilt alone.
"""
from junction import *
import avenue,bankquiet,openriver,headturn,downstairs,patchwork,lane,balcony
def seat(f,still=False):
    # One axis of movement over the two-second view. No pan around the jamb.
    t=f-96.
    u=e(t,-10.,64.)
    eye=V((-.64347+.026*u,-.22347+.018*u,1.8-.0017*u))
    yaw=pi/4-.0035*u
    pitch=radians(7.77-.137*u)
    target=eye+V((sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)))
    lens(eye,target,29.53,2.821+1.216*e(t,25.71,47.3),7.961,.00631)
    operator(t,.029,'THE_CLOSEUP',172)
def still():
    avenue.grip=seat
    bankquiet.control()
original=headturn.ca
def house(f):
    # Meet the light at Four and stay with the other sash. Only a small,
    # forward follow into the balcony. Recover original vantage before the horn.
    if f>=185.71:
        original(f)
        return
    c=st.S.camera
    u=e(f,133.413,181.899)
    original(181.12)
    rot=c.rotation_quaternion.copy()
    fin=c.location.copy()
    lens1=c.data.lens
    position=fin+rot@V((-.018*(1.-u),.004*(1.-u),.084*(1.-u)))
    rot=rot@Euler((-.0031*(1.-u),.003*(1.-u),0.),'XYZ').to_quaternion()
    original(f)
    follow=e(f,163.113,185.71)
    c.location=position.lerp(c.location,follow)
    c.rotation_quaternion=rot.slerp(c.rotation_quaternion,follow)
    c.data.lens=mix(lens1,c.data.lens,follow)
def live():
    headturn.ca=house
    downstairs.test()

