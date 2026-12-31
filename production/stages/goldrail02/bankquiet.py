"""At midnight many office floors have already gone dark. Match
the subdued bank in the real and reflected versions of the opening."""
from junction import *
import southbank as sb,farbank,hinge
def dim():
    previous=sb.past
    def late(name,g):
        if name=='wheel' and g in (7.331,3.87):
            g*=.241 if g>5. else .366
        return previous(name,g)
    sb.past=late
    # Desaturate the varnish under warm lamplight. A worn timber finish
    # reflects more of the blue spill from the river on the hinge of the leaf.
    base=sb.finish
    def paint(name,tex,c,*a,**k):
        if name in ('Casement','Room side paint','Reveal in the corner'):
            c={'Casement':'D6DDF3','Room side paint':'BDCCE6','Reveal in the corner':'393342'}[name]
        return base(name,tex,c,*a,**k)
    sb.finish=paint
    # Keep the cool-side fill at the start and inside the sash through Five.
    old=sb.frame
    def fix(*a,**kw):
        old(*a,**kw)
        for n,h,v in [('By the lamp','FFE2BA',.86),('Outside','AFCEFF',1.219)]:
            obj=b.data.objects.get(n)
            if obj is None:continue
            obj.data.energy*=v
            obj.data.color=ink(h)[:3]
    sb.frame=fix
def control():
    dim()
    farbank.study()
def window():
    dim()
    hinge.run()
