"""A glance from outside the first open window to the sky. The previous
eye and lip relationship is expressed in the new direction of the lane."""
from junction import *
import above,kalam,lane
turnover=.63941
def point(f):
    t=f-240.
    # Eyeline settles a fraction BEFORE the shout. The hand is still moving.
    k=e(f,213.631,240.74)
    r=.298*e(f,214.34,240.394)+.702*e(f,221.72,240.282)
    r+=.01274*bell(t,.482,2.351)-.00446*bell(t,6.147,3.61)
    u=1.-e(f,216.11,239.33)
    a=1-r
    s=e(t,2.148,36.311);p=e(t,31,105)
    lift=bell(t,-12.014,6.31)
    relax=e(t,2.09,9.64)-e(t,9.24,27.26)
    angle=turnover*a
    loc=V((-.209*(1-k)+.028*lift+.018*s-.012*p,-.103*(1-k)+.19*sin(angle)+.019*lift-.015*s+.021*p,.12*(k-1)+.141*(cos(angle)-1)+.024*s-.011*p))
    q=Euler((pi-angle+.0073*relax+.003*s-.0061*p,-.026*u+.012*lift+.004*s-.002*p,-.043*lift-.014*u+.0027*relax+.0021*p),'XYZ').to_quaternion()
    return loc,q,s,p
def ca(f):
    c=st.S.camera
    c.location,q,s,p=point(f)
    c.rotation_quaternion=q
    c.data.lens=MM+.067*s-.123*p
    operator(f-240,.329,'THE_CLOSEUP',95)
    c.data.dof.use_dof=True
    c.data.dof.aperture_fstop=3.329+1.04*e(f,221.,240.)+3.62*e(f,237.44,245.69)
    c.data.dof.focus_distance=1./mix(.151+2.116*e(f,187.62,195.01)+.472*e(f,204.7,211.2),.106,e(f,210.81,224.336))
    if f<216:
        q=c.rotation_quaternion
        a=1-e(f,146.311,187.04)
        d=1-e(f,140.34,154.21)
        y=bell(f,165.73,11.731)
        p=bell(f,193.27,7.32)*(1.-e(f,196,212))
        m=1-e(f,165.,215.)
        c.location+=q@V((-.248*a-.251*d,.029*a-.062*d+.024*y-.021*p,.418*a+.181*d))
        c.rotation_quaternion=q@Euler((.043*d-.021*a+.005*y-.022*p,.034*a+.033*d-.011*m,-.034*a-.009*d+.004*y-.003*p),'XYZ').to_quaternion()
        c.data.lens+=-1.06*m+1.182*a+1.143*d
def translate(f):
    # The move of the person with the horn starts as the camera reacts,
    # but the two settle at separate moments. Never attached to the lens.
    a=(turnover-1.5143)*(1.-e(f,212.84,240.71))
    old=V((-.209,-.103+.19*sin(1.5143),-.12+.141*(cos(1.5143)-1.)))
    new=V((-.209,-.103+.19*sin(turnover),-.12+.141*(cos(turnover)-1.)))
    rot=Euler((-a,0.,0.),'XYZ').to_quaternion()
    delta=(new-rot@old)*(1.-e(f,212.46,241.84))
    return rot,delta
def company():
    setup=kalam.setup
    def shift(f):
        p,a,c,d=setup(f)
        q,z=translate(f)
        return tuple(np.array(q@V(x)+(z if i==0 else V((0,0,0)))) for i,x in enumerate([p,a,c,d]))
    kalam.setup=shift
    kalam.lamp();kalam.party()
