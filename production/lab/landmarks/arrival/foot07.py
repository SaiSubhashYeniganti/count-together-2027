"""Special event lighting study. The Opera House plans establish the
stone edge. Placement and intensity of fittings and wiring are hypotheses."""
from guard99 import *
import studio as st, bpy, random
from mathutils import Vector as V
from math import *
def prepare(h):
    run=random.Random(5721)
    fx=[]
    hues=['FFC16B','FDEABD','FFAB4F','FFF8E3','BDD6FF','FF9945','FFCC81','D3E2FF','FF7F31']
    def practical(c,p):
        m=st.emission('Bennelong event fittings',c,p)[0]
        if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
        return m
    for c,w in zip(hues,(4.,13.,.63,38.,1.43,5.,1.7,9.91,.36)):
        fx.append(practical(c,w))
    for o in list(bpy.data.objects):
        if not o.name.startswith('Opal lamp on the Broadwalk'):continue
        n=run.choices(range(9),[6,3,7,1,3,4,4,3,6])[0]
        o.data.materials[0]=fx[n]
        if n in [2,4,8]:o.scale.z=.51
        if n in (0,1,3,6,7):
            st.point('Lamp on public side',o.location+V((0.,0.,-.383)),
                     (2.2,8.,0,17.,0,0.,1.64,12.,0)[n],hues[n],.326)
    q=h.Batch('Rail, temporary terrace lanterns and footlights')
    # Install optics under the top flange of the east handrail.
    deck=[practical(c,w) for c,w in [('FFF2CF',2.46),('FFE7A1',11.2),('FFBD69',6.78),
              ('F5F9FF',56.),('FF974D',2.32),('FF5D24',4.2),('EA301A',8.4),('ACDCFF',31.8)]]
    gloss=st.pbr('Brushed handrail','967C57',.32,.53)
    down=V((0.,0.,-1.))
    east=h.unitx(h.O)
    for start,stop,n,lit in [
            (23.17,41.3,7,2),(42.3,54.,8,4),(55.52,74.83,11,6),
            (78.44,85.4,4,1),(86.,104.32,10,0),(107.2,121.4,9,4)]:
        for j in range(n):
            a=h.O(48.714,-start-(stop-start)*j/n,13.729)
            b=h.O(48.714,-start-(stop-start)*(j+.94)/n,13.729)
            p=h.mix(a,b,.5)
            q.rod(gloss,a,b,.111,.112)
            q.rod(h.iron,a,h.lift(a,-.91),.034,.073)
            if (j+1)%5!=0:
                off=down*.068+east*.047
                j0=run.random()
                emit=deck[lit if j%4!=3 else 4]
                q.rod(emit,h.mix(a,b,.034+j0*.19)+off,h.mix(a,b,.89-j0*.314)+off,.052,.069)
            if j in (2,5,7):
                o=st.area('Return under the rail',p+east*.15+down*.112,p-east*.02+down*1.09,
                         7.1,('FFA25E' if lit!=6 else 'FF4022'),(.851,.071))
                o.data.spread=radians(103.)
    # Cluster small hoods in pairs at event service stations on the broadwalk.
    for count,(stage,height,hue,intensity) in enumerate([
        (21.,3.81,'FFCE88',44.),(37.3,2.44,'FFB34C',70.),(42.6,2.71,'FFEFBE',49.),
        (68.4,4.72,'F89E50',148.),(69.9,4.09,'EF6431',60.),(89.6,3.6,'EED192',16.),
        (115.4,5.22,'CFEBFF',48.),(119.41,2.58,'FFDEAB',29.)]):
        base=h.O(51.116,-stage,3.606)
        cap=h.lift(base,height)
        q.rod(h.shade,base,cap,.072,.047)
        q.box(h.iron,base,.524,.577,.187,13.26)
        q.rod(h.iron,cap,h.lift(cap,.262),.389,.364)
        for j in (-1,1):
            p=cap+V((.189,j*.091,.151))
            q.box(deck[(3,2,1,6,4,2,7,1)[count]],p,.113,.101,.176,13.26)
        st.area('Down onto water side',cap+east*.25,h.lift(base+east*.94,.025),
                intensity,hue,.264)
    q.finish()
    return dict(label='Event wash 06',opals=len(fx),footlight_runs=6,stations=8)
