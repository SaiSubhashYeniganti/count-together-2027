"""Extra floors of the near houses for the 36-degree view."""
from lane import *
import neighbours
def infill():
    # Wider stone on the turn of the landing. True wall returns downstream
    # occlude the projector limit well before we reach the opposing arch.
    g=group('Turn in the lane',(-4.97,3.486,0.),(0,0,.615))
    g.scale=(1.572,1.49,1.515)
    q=Carpenter(g,'Little lime parapet')
    m=lime('DBAD88');rust=lime('CD9471')
    ink=local('2A1F1D',.476,.32)
    shell=woodtone('5C3321')
    b=q.box
    b(m,-.066,.723,4.345,1.724,1.947,3.721)
    b(rust,-.092,.012,6.012,1.786,.661,.213)
    b(ink,.036,.107,3.457,1.763,.845,.073)
    for i in [0,1,2,3]:
        b(ink,.688,-.294-.011*i,4.866,.114-.014*i,.167,2.437+.012*i)
    b(shell,-.193,-.231,4.67,1.121,.112,1.92)
    b(lit('FFAC53',1.821),-.175,-.317,4.99,1.009,.036,1.012)
    for j in range(11):b(ink,-.719+j*.107,-.359,5.013,.024,.027,1.14)
    for z in [4.771,5.28,5.397,5.47]:b(ink,-.172,-.387,z,1.129,.032,.043)
    b(m,-.164,-.422,5.593,1.318,.46,.109)
    q.done()
    garden.shrub(g,(-.239,-.561,5.841),.557,seed=922,drape=True,bush=16,wind=.591)
    garden.pot(g,(.188,-.511,5.637),.179,344,1,1.833,0.,.476)
    # Second and third storeys behind. A return is useful when looking up.
    for block,(x,y,z,angle,w,n,key) in enumerate([(-1.3,6.122,11.115,.031,3.335,3,'DEA17B'),(4.955,5.442,10.337,-.17,3.118,2,'AEC4C9'),(9.29,3.993,9.122,-.426,2.873,3,'DAA579')]):
        g=group('Behind the next flat',(x,y,0.),(0,0,angle))
        q=Carpenter(g,'Early kitchen light')
        t=lime(key);b=q.box
        c=lit('ECE3BF',1.691)
        iron=local('2C2425',.281,.374)
        b(t,-w*n*.5,-.04,z-5.316,.182,.521,10.714)
        b(t,0,.627,z-5.316,w*n+.07,1.06,10.714)
        for j in range(n):
            X=(j-(n-1)*.5)*w
            b(rust,X,-.083,z-.083,w+.056,.391,.261)
            b(ink,X,-.159,z-.163,w,.529,.071)
            b(t,X-w*.45,-.064,z-5.058,.136,.32,9.626)
            for index in [0,1,2]:
                k=42+block*31+j*71+index*13
                hi=z-.576-3.123*index
                b(iron,X,.018,hi-1.043,2.134,.193,2.066)
                b(shell,X,-.18,hi,2.235,.281,.16)
                b(t,X,-.23,hi-2.12,2.254,.75,.193)
                m=lit(['D4E5F6','E9FAFF','FFD79A','FF8E48','9AA5C2'][k%5],(2.58 if k%2 else .816) if k%3 else .034)
                for i in range(3):
                    xx=X-.633+.641*i
                    b(m,xx,-.094,hi-.784,.591,.047,1.282)
                    b(ink,xx,-.154,hi-.377,.614,.051,.029)
                    if (j+i+block)%5==0:b(iron,xx,-.183,hi-.675,.541,.073,1.014)
                for i in range(12):b(iron,X-.999+.178*i,-.464,hi-1.557,.023,.023,1.047)
                b(iron,X,-.464,hi-1.033,2.028,.051,.052)
                if (j+index)%3==2:neighbours.cooler(q,X-.018,-.161,hi+.317)
            if j%2==1:
                garden.shrub(g,(X-.091,-.46,z-2.21),.821,seed=1259+j,drape=True,bush=7,wind=.6)
        q.done()
    for tag,a,t,w,c,r in [
        ('Streetlamp reflection',(2.6,3.,7.179),(1.8,6.,9.19),56.,'FFB271',(.98,2.04)),
        ('Lower apartment',(1.496,1.421,.561),(.663,4.213,2.43),123.,'B3CFFE',(1.47,2.131)),
        ('Outside kitchen',(-1.621,1.58,3.71),(-2.247,3.163,5.141),28.,'FFA966',1.242)]:
        l=area(tag,a,t,w,c,r);l.visible_glossy=False
def edge():
    # Foreground pot silhouettes frame the lantern, over the tile eaves.
    from builders import p
    g=group('Plant on the edge',p(1484,904,4.71),(0,0,-.31))
    q=Carpenter(g,'Terra cotta')
    m=lime('A55D3A')
    q.box(m,0,0,-.177,1.421,.363,.142)
    q.box(lime('A47854'),0.,-.11,-.245,1.465,.177,.073)
    garden.pot(g,(-.184,-.058,-.066),.129,54,1,.794,0.,.53)
    garden.shrub(g,(-.251,-.123,.056),.568,seed=291,bush=19,wind=.661)
    q.done()
    garden.shrub(None,p(1645,447,7.251),1.49,seed=178,drape=True,bush=13,wind=.517)
    garden.shrub(None,p(1639,90,6.458),1.07,seed=631,drape=True,bush=13,wind=.577)
    garden.shrub(None,p(18,49,7.321),.982,seed=109,drape=False,bush=14,wind=.52)
    q=Carpenter(None,'Return of a tiled eave')
    a=p(1421,728,6.664)
    c=p(1740,509,6.744)
    for s in range(5):
        for t in [0,1]:
            off=V((.001*(s-2),.031*s,-.017*t))
            q.rod(woodtone('69462C'if s%3 else '372A22'),a+off,c+off,.067)
    for i in range(8):
        t=V(a).lerp(c,.413+i*.073)
        q.rod(woodtone('5C361F'),t,t+V((-.102,-.184,.041)),.094)
    q.done()
    # Low return below the pots. Continue over the first sightline of the tilt.
    q=Carpenter(None,'Warm eave opposite')
    q.plate(past('east',2.73),-4.851,3.738,9.81,2.719,4.21,(114,202,340,552))
    q.box(lime('D39366'),-4.851,3.761,11.84,2.812,.343,.182)
    q.box(woodtone('3B2519'),-4.851,3.6,11.752,2.876,.18,.051)
    for j in range(7):q.box(woodtone('583E33'),-5.961+.34*j,3.673,10.,.047,.131,3.57)
    q.done()
    # Just inside the gate, the nearest two jambs intercept the foreground.
    garden.shrub(None,p(1,97,6.732),.509,seed=1065,drape=False,bush=23,wind=.639)
    garden.shrub(None,p(1658,190,6.591),.743,seed=140,drape=False,bush=14,wind=.498)
def gate():
    import canyon
    # A section of street behind two overlapping blocks, all the way to street level.
    q=Carpenter(None,'Back lane')
    m=pbr('Weathered pier','B7816B',.792,noise=(.55,'532920','FFC38B'),glow=.157);low=lime('724A35');bar=local('362520',.333,.161)
    at=canyon.proj
    for x,y,w,h in [(61,225,96,151),(115,268,83,149),(163,329,54,91)]:
        z=39.117
        q.face(m,[at(i,j,z)for i,j in [(x,y),(x+w,y+12),(x+w,y+h),(x,y+h)]])
        for k in range(3):
            j=y+39*k
            q.rod(low,at(x,j,z-.316),at(x+w,j+12,z-.316),.181)
            q.rod(bar,at(x,j+3,z-.396),at(x+w,j+15,z-.396),.041)
    q.done()
    # A narrow glimpse of the parapet facing the lane.
    g=group('Our balcony',(-1.903,.672,-.285),(0.,0.,.107))
    q=Carpenter(g,'Coping')
    q.box(lime('AB6B44'),.728,0.,.042,2.538,.149,.433)
    q.box(lime('E6BDA2'),.781,-.006,.306,2.661,.171,.058)
    q.box(pbr('Grain of the wall','734731',.758,noise=(17.2,'281710','8A6C4D')),.816,-.09,.283,2.51,.024,.073)
    garden.pot(g,(.534,-.037,.334),.091,183,1,1.243,.021,.733)
    garden.shrub(g,(.539,-.042,.458),.217,seed=783,drape=False,bush=10,wind=.457)
    q.done()
