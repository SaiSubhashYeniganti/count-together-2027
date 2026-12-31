"""A second countdown party, beyond the brass latch on the right."""
from junction import *
import tinsel,headturn,ordinary,rubyglass
def watch(method=ordinary.look):
    old=headturn.ca
    def ca(f):
        old(f)
        c=st.S.camera
        if 204.<f<224.4:
            k=e(f,204.87,215.37)
            c.data.dof.focus_distance=1./mix(.151+2.116+.472*e(f,204.7,211.2),.145-.039*e(f,215.,224.336),k)
    headturn.ca=ca
    old1=tinsel.release
    tinsel.release=lambda door=0:old1(door,bright=door==1)
    method()
def run():watch()

