"""A dark, freestanding iron tower beyond an ordinary rooftop.
No installed lighting. Drawn from the proportions of the three floors.
The four axes are surveyed in the square at ground level and transported
up tapered 3D corner piers. All dimensions park metres until perspective."""
from junction import *
def paris():
    # An adjoining street has a different radial gravity. Lift the axis
    # toward the eye a little so that all four legs contribute to the arch.
    q=Carpenter(None,'Above the washing')
    ox=915.;oy=743.7;top=581.6
    z0=65.32
    def pos(x,y,z):
        a=.0771
        xx=x*cos(a)-y*sin(a)
        yy=x*sin(a)+y*cos(a)
        X=ox+xx*.729-(z/330)*20.581
        Y=oy-(oy-top)*z/330-yy*(.144-.087*z/330)
        Z=z0+yy*.039+z*.055
        return proj(X*640/1672,Y*360/941,Z)
    iron=local('504443',.428,.39);bronze=local('9C6241',.453,.42)
    dark=local('191821',.501,.617);chrom=local('A67846',.431,.524)
    widths=np.array([[0,62.5,46.71],[15,55.,40.21],[31,47,33.61],[46,40.34,26.43],[57,36.12,23.432],[71,31.,18.661],[87,26.952,14.34],[102,23.47,11.542],[115,20.,8.33],[124,17.683,6.86],[149,15.03,4.576],[175,12.68,3.04],[204,10.91,2.21],[233,9.013,1.57],[258,6.969,1.42],[278,5.757,.9],[291,5.692,.7]])
    def r(z,j):return float(np.interp(z,widths[:,0],widths[:,j]))
    def beam(A,B,m=iron,w=1.16):
        q.rod(m,pos(*A),pos(*B),w*.0543)
    def floor(a,z,w,m):
        low=[pos(x*a,y*a,z)for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        top=[pos(x*a,y*a,z+w)for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        for i in range(4):q.face(m,[low[i-1],low[i],top[i],top[i-1]])
        q.face(dark,low);q.face(iron,top)
    for k in range(4):
        cos0=round(cos(k*pi/2));sin0=round(sin(k*pi/2))
        def pt(u,v,w):
            return (u*cos0-v*sin0,u*sin0+v*cos0,w)
        def P(u,z):return pt(u,r(z,1),z)
        levels=[0,9,18,27,34,40,46,52,57,65,74,81,89,97,104,110,115,122,128,137,146,155,164,172,181,189,197,206,215,224,233,242,251,260,269,277,285,291]
        for s in [-1,1]:
            for lo,hi in zip(levels,levels[1:]):
                A=P(s*r(lo,1),lo);B=P(s*r(lo,2),lo)
                C=P(s*r(hi,1),hi);D=P(s*r(hi,2),hi)
                beam(A,C,bronze if k==0 else iron,2.579 if lo<116 else 2.01)
                beam(B,D,dark,2.088 if lo<115 else 1.137)
                beam(A,B,iron,1.44)
                beam(A,D,iron,1.244 if lo<115 else .893)
                beam(B,C,iron,1.171 if lo<115 else .866)
                if lo>=119:
                    beam(B,P(-s*r(hi,2),hi),iron,1.07)
                    beam(A,P(-s*r(hi,1),hi),bronze,1.19)
                    beam(A,P(-s*r(lo,1),lo),dark,1.361)
        # Bellied arch, cornice and open triangular spandrel
        A=B=None
        for i in range(35):
            u=(i-17)/17.*1.163
            x=45.*sin(u)
            z=43.77-42.15*(1-cos(u))
            a=P(x,z);b=P(x*.953,z+4.457)
            if A:
                beam(A,a,bronze,2.23);beam(B,b,dark,1.992);beam(A,b,iron,.944)
            beam(a,b,iron,.923)
            if i%2==1:beam(b,P(x*.837,52.174),iron,.923)
            A=a;B=b
        for i in range(21):
            x=(i-10)*3.49
            beam(P(x,51.9),P(x,58.5),chrom if i%2 else dark,1.232)
        for z in [58,61,113,120,125,279]:
            l=37.6 if z<100 else 21 if z<133 else 7.81
            beam(pt(-l,l,z),pt(l,l,z),bronze,2.031)
    for z,l,hue,d in [(49,36.92,dark,3.07),(52,37.97,iron,3.7),(56.1,38.14,bronze,1.67),(109.56,20.41,dark,5.81),(116,21.77,bronze,1.68),(119,20.19,iron,4.39),(123,20.24,bronze,1.61),(273.16,7.81,dark,7.37),(280.53,7.67,bronze,3.08),(283.67,5.13,iron,8.72),(292.37,6.39,bronze,2.63)]:
        floor(l,z,d,hue)
    beam((0,0,289),(0,0,303),dark,6.59)
    beam((0,0,300),(0,0,330),iron,3.49)
    for x in (-4.,4.):
        beam((x,3,293),(x,3,299),bronze,1.633)
    o=q.done()
    # Original sky outside this fictitious block shines across bare steel.
    a=area('The other side of the street',proj(287,241,61),pos(0,0,117),807.,'F7D8AE',5.47)
    a.visible_glossy=False
    def shine(f,sh):
        import blaze
        a.data.energy=341.51*blaze.heat(f)
    pellicle.frameset.append(shine)
    return o
