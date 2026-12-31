"""Couple broad spill sources to the high-dynamic-range plate.
Four sectors cover the hemisphere. Light from the opening hits the roofs,
light reflected by the flats colours the underside of the nearest spans.
Specular light from the sky itself is already traced."""
from junction import *
def spill():
    lights=[]
    for tag,loc,tgt,w,c,s,section in [
        ('Teashop',(-5.84,-3.66,7.16),(-3.77,-3.016,16.91),62.,'FF8753',(.619,2.82),None),
        ('Night pharmacy',(8.43,2.18,9.821),(5.1,.81,17.34),109.,'3A83EE',(1.521,.719),None),
        ('Beneath a lamp',(-.823,-.56,2.124),(-.82,.01,4.36),2.87,'FFB35F',.761,None),
        ('Upstream',(-18.,-10.,38.),(5.9,4.,11.),10620.,'FFFFFF',16.7,0),
        ('Downstream',(19.,-13.47,41.),(-7.,5.,11.7),11610.,'FFFFFF',19.6,1),
        ('By the tower',(-13.,12.,32.),(6.,-4.,8.),9310.,'FFFFFF',12.9,2),
        ('River',(15.,14.,41.),(-10.,-5.,9.),13180.,'FFFFFF',13.67,3),
        ('Deck reflection',(-6.,-3.7,7.64),(7.,-.4,18.61),1786.,'FFDCBD',8.42,1),
        ('Colonnade',(4.644,4.3,6.65),(-2.,2.,17.53),1567.,'FFD5B0',5.63,2),
        ('On the cornice',(.15,1.08,1.44),(.164,-.8,10.31),539.,'D4EAFF',3.416,3),
        ('Near paper',(-.56,.581,1.41),(.149,.147,-.164),14.12,'FFEBDC',1.37,1),
    ]:
        q=area(tag,loc,tgt,w,c,s)
        q.visible_glossy=False
        if section is not None:
            lights.append((q.data,w,np.array(q.data.color),section))
    def change(f,a):
        # Texture top is north in image space. Work on linear energy.
        h,w=a.shape[:2];hh=h//2;hw=w//2
        energy=np.minimum(a,24.).reshape(2,hh,2,hw,3).mean(axis=(1,3),dtype='d').reshape(4,3)
        mean=energy.mean(axis=0,keepdims=True)
        power=(.662*energy+.338*mean)
        magn=np.max(power,axis=1,keepdims=True)
        for q,watt,colour,k in lights:
            d=power[k]*colour
            value=float(d.max())
            q.color=tuple(d/max(value,.000001))
            q.energy=watt*(.000077 if f<239.6 else 1.129*(value/(4.75+value))**.876)
    return change

