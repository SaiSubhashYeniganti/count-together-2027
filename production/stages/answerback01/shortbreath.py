"""A single revision of the first release. Advance only the early breath's
withdrawal, at native simulation time, leaving all spatial paths intact."""
from junction import *
import kalam,downstairs,nextstreet
old=kalam.breathe
setup=kalam.setup
def breath(f):
    # First pressure drop and spring return 5 frames earlier. Same peak.
    d,p,h,k=old(f)
    if 197.605<f<222.:
        d+=.1697*(e(f,205.32,212.3)-e(f,200.32,207.3))
        p+=e(f,203.59,210.17)-e(f,198.59,205.17)
        h=e(f,197.605,200.07)-e(f,200.22,207.96)
    return d,p,h,k
def move(f):
    pos,x,y,z=setup(f)
    # Keep the toy on its own original armature. Align the withdrawal before
    # the opening and keep the subsequent look up on the original beat.
    pos[0]+=.127*(e(f,203.11,214.67)-e(f,208.11,219.67))
    return pos,x,y,z
def install():
    kalam.breathe=breath
    kalam.setup=move
def before():
    install()
    downstairs.test()
def after():
    install()
    nextstreet.run()
