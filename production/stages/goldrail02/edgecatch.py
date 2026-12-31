"""Glancing light on the moving rail. No people or hands in view.
Keep the glass, framing and movement. Use existing pocket and handle.
"""
from junction import *
import answer,lane
def brass():
    prev=lane.sliding
    def inlay(g,x,z,w,h,move=0,colour='215452',s=-1):
        first=set(g.children)
        prev(g,x,z,w,h,move,colour,s)
        if not move:return
        found=[v for v in g.children if v not in first and v.name.startswith('Sliding light') and v.location.y<.034]
        assert len(found)==1
        c=found[0]
        # A highlight running down the vertical rail is brightest where the
        # warm light from the hall catches it, then falls away into shadow.
        xs=w*.25405-.037
        sheen,drive=emission('Catch on the rail','FFE4A6',.002)
        q=Carpenter(c,'Worn edge beside the latch')
        q.box(sheen,xs+.001,-.039,.122,.031,.002,h-.366)
        q.done()
        candle=area('Hall bounce',(.858,.587,z+.27),(.612,.96,z+1.057),41.,'FFB472',(.836,.475),g)
        candle.visible_glossy=False
        def bounce(f,sh):
            a=1.-e(f,151.97,160.24)
            drive.inputs[1].default_value=.002+a*(.63+1.67*bell(f,149.83,2.85))
            candle.data.energy=172.*(1.-e(f,158.,181.74))
        pellicle.frameset.append(bounce)
    lane.sliding=inlay
def test():
    brass()
    answer.live()
