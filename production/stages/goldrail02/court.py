"""A single look up into a neighbourhood without borders."""
from junction import *
import sys,firstnight,above,flare,blaze
sys.path.insert(0,str(ROOT/'post'))
import finish
def printshot(a,f):
    return finish.printone(a,f,'0','G')
def settle(f):
    above.turn(f)
def night(stand=None,mode=True):
    firstnight.level()
    st.S.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    st.S.cycles.filter_width=1.72
    if stand:stand()
    firstnight.skyScene(w=748,h=498,new='garden',response=flare.spill())
    if mode:
        blaze.date()
        blaze.rain()
    @tick
    def ca(f):settle(f)
    pellicle.camera(ev=-.384,glow=.019,gr=.593,output=printshot)
def date():night()
def iron():
    import champ
    night(champ.paris)
def roof():
    import champ,builders
    def testing():
        champ.paris()
        builders.world()
        import visitors
        visitors.build()
    night(testing)
