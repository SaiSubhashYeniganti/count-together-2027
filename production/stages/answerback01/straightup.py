"""Keep the countdown and the impulse to look up. Isolate crosswise curvature."""
from junction import *
import headturn,nextstreet
initial=headturn.ca
def straight(f):
    initial(f)
    if f<=213.35 or f>=239.58:return
    c=st.S.camera
    # Cancel the transient about world vertical under the large tilt, keeping
    # the stable cant, pitch profile, lens, aim on arrival and all translations.
    lift=bell(f,227.986,6.31)
    w=e(f,213.35,219.083)*(1.-e(f,233.151,239.58))
    c.rotation_quaternion=Quaternion((0.,0.,1.),.0421*lift*w)@c.rotation_quaternion
def install():
    headturn.ca=straight
def run():
    install()
    nextstreet.run()
