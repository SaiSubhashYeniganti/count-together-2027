"""Details of lived-in flats. Off-axis light, a dresser, a cane seat and
plants in one room, direct light from the upstairs kitchen in the other."""
from lane import *
def seat(q,x,y,z,light=False):
    wood=woodtone('8C4828' if light else '462619')
    top=local('AA6648' if light else '573226',.536,.103)
    rope=local('CBA274',.48,.268)
    b=q.box
    for side in [-1,1]:
        pos=x+.235*side
        b(wood,pos,y-.217,z+.298,.044,.042,.573)
        b(wood,pos,y+.204,z+.49,.043,.039,1.024)
        q.rod(wood,(pos,y-.203,z+.616),(pos,y+.187,z+.641),.034)
    b(top,x,y,z+.481,.529,.518,.082)
    b(wood,x,y+.215,z+.982,.511,.054,.153)
    for i in range(6):
        b(rope,x+.061*(i-2.5),y+.205,z+.826,.021,.041,.27)
def homes(q,x,z,w,h,mode):
    b=q.box;g=q.g
    warm=lime('F7CA86')
    mint=lime('A0C9C0')
    m=local('245048',.578,.136)
    teak=woodtone('914B2A')
    if mode=='draw':
        # Angular threshold to a kitchen, with its own light source.
        X=x-.636
        b(warm,X+.474,1.776,z+1.238,.37,.226,2.61)
        for s in [-1,1]:
            b(teak,X+.38*s,1.622,z+1.241,.079,.177,2.4)
        b(teak,X,1.706,z+2.254,.801,.101,.146)
        b(mint,X-.116,2.36,z+2.296,.982,.85,.183)
        q.plate(past('parlour',4.312),X,2.717,z+1.217,1.68,2.53,(1391,146,1652,767))
        b(m,X-.297,1.992,z+1.154,.083,.789,2.37)
        b(m,X+.298,2.069,z+1.154,.087,.738,2.37)
        p=area('A second light',(X-.125,1.837,z+2.181),(X+.289,1.631,z+1.019),58.,'C1F4F2',(.361,.392),g)
        p.visible_glossy=False
        front=group('Just left',(x-.247,.813,z),(0,0,-.439),g)
        seats=Carpenter(front,'Cane chair')
        seat(seats,0,0,0,True);seats.done()
        seat(q,x+.883,1.265,z,False)
        b(teak,x+.641,1.187,z+.862,1.438,.888,.061)
        # A tin and stacked cups below the hanging lamp, a drying rack at the back.
        plate=local('D6A153',.334,.61)
        blue=local('E2E3DE',.183,.28)
        for i,h in enumerate([.073,.108,.126,.161,.19]):
            cylinder('Nested cups',(x+.337,.986,z+.89+h),.056,.071,blue,g,n=13)
        cylinder('Jag on the table',(x-.023,1.177,z+1.018),.111,.247,plate,g,n=17)
        b(woodtone('4B2315'),x+.176,2.128,z+1.848,1.124,.16,.054)
        for i,j in enumerate((.091,.106,.193,.047)):
            b(lime(('B0895D','F6D459','D6C4AA','B49852')[i]),x-.094+i*.149,2.09,z+1.901+j*.48,.112,.109,j)
        b(lit('A86542',.197),x-.082,1.42,z+1.675,.114,.064,.217)
        b(lit('F0E4D7',.746),x-.077,1.388,z+1.668,.071,.019,.156)
        garden.shrub(g,(x+.31,1.534,z+.789),.458,seed=176,bush=8,wind=.12)
    elif mode=='slide':
        X=x-1.028
        b(warm,X,1.399,z+1.313,1.141,.136,2.813)
        b(teak,X+.176,1.136,z+.911,1.056,.387,1.93)
        q.plate(past('east',7.86),X+.179,.927,z+1.42,.979,1.16,(651,417,796,582))
        for a in [-1,1]:b(teak,X+.178+a*.461,.921,z+1.47,.067,.031,1.02)
        for u in range(3):
            b(teak,X+.178,.914,z+.924+u*.529,.941,.034,.048)
        X=x-.317
        b(mint,X,1.568,z+1.194,.32,.467,2.617)
        b(woodtone('592012'),X+.148,1.282,z+1.109,.055,.131,2.497)
        a=area('Blue tube',(x-.634,.518,z+1.79),(X-.561,1.267,z+1.54),39.14,'A2F0E3',(.251,.422),g)
        a.visible_glossy=False
        seat(q,x-.47,.363,z)
        # Glazed wooden cupboard against a pale yellow wall further in.
        b(lime('F5D18C'),x+.901,1.834,z+1.385,1.61,.181,2.784)
        b(teak,x+.366,1.716,z+1.218,.127,.221,2.416)
        b(teak,x+1.244,1.601,z+1.38,.16,.37,2.617)
        b(teak,x+.841,1.367,z+.857,1.467,.742,.08)
        b(woodtone('C7865E'),x+.841,1.543,z+.389,1.379,.42,.778)
        tube=area('Kitchen',(x+.77,.76,z+1.98),(x+.654,1.84,z+1.47),54.13,'FFF3D7',(.84,.741),g)
        tube.visible_glossy=False
        b(lit('FFF4CE',5.71),x+.34,1.367,z+2.245,.367,.074,.036)
        for a1 in (0.,.11,.218):
            b(local('567B70',.12,.56),x+.673+a1,1.079,z+.976,.07,.09,.174)
        garden.shrub(g,(x+1.143,1.158,z+.899),.46,seed=110,bush=5,wind=.079)
    elif mode=='inward':
        b(lime('F2BD91'),x+.268,1.82,z+1.232,1.64,.169,2.496)
        b(warm,x+.748,1.154,z+1.294,.133,1.149,2.617)
        for i in [1.21,1.459,1.708]:
            b(teak,x-.146,1.622,z+i,.877,.179,.047)
        b(lit('FAB647',.626),x-.431,1.752,z+1.425,.31,.506,1.161)
def stair():
    # The end of a further building. Side stairwell above a dark rooftop,
    # separate pools from discharge tubes behind the return.
    g=group('The stairs',(-.571,20.79,0),(.0,0,.151))
    q=Carpenter(g,'Landings');b=q.box
    stone=lime('D8C1AA');dark=lime('938879');steel=local('24333F',.36,.551)
    rear=lime('7D978C')
    b(dark,-2.663,1.07,.771,4.14,2.011,17.83)
    b(rear,.288,2.732,.311,2.416,.281,15.33)
    for k in range(-2,3):
        z=k*3.149-1.216
        b(stone,.672,.799,z,2.298,2.758,.216)
        b(stone,-.462,.917,z+1.531,.281,1.87,3.14)
        b(stone,1.427,.916,z+1.533,.327,1.87,3.158)
        b(dark,.473,-.216,z+.397,1.951,.218,.638)
        b(steel,.473,-.243,z+1.184,2.063,.055,.076)
        for j in range(8):
            b(steel,-.41+.259*j,-.221,z+.891,.023,.062,.536)
            b(stone,.62,.159+j*.248,z+.047+.188*j,1.047,.328,.12)
        q.rod(steel,(-.092,.026,z+.908),(-.092,1.972,z+2.399),.074)
        b(lit('DCF1FF',2.16),-.084,.388,z+2.881,.873,.158,.061)
        a=area('Landing light',(.28,.98,z+2.817),(-.61,1.78,z+.72),73.6 if k else 143.28,'DADDEE',(.81,.421),g);a.visible_glossy=False
    b(stone,.367,.837,8.151,2.69,3.11,.173)
    b(steel,.572,.834,8.503,.046,.097,.811)
    q.done()
def here():
    # We have slipped out on a roof. Two departures at unequal heights.
    g=group('On the roof')
    stone=lime('B67E51')
    w=woodtone('593B30')
    jade=local('192C27',.348,.57)
    q=Carpenter(g,'Parapet')
    b=q.box
    b(stone,0,1.84,-1.295,8.03,.171,.913)
    b(lime('D69D70'),0,1.84,-.811,8.091,.263,.074)
    b(jade,0,1.913,-.736,8.082,.024,.028)
    b(jade,-1.855,1.932,-.484,.039,.064,.627)
    b(jade,-1.855,1.901,-.211,.054,.081,.063)
    b(jade,1.822,1.928,-.549,.032,.032,.633)
    b(jade,1.822,1.917,-.271,.059,.081,.071)
    q.done()
    # A low sling, just at the edge of exposure, not across the faces.
    near.strand(g,(-1.855,1.873,-.214),(1.821,1.941,-.282),18,.348,(.031,-.104,-.008),.549,578,True)
    garden.pot(g,(-1.821,1.831,-.774),.138,762,1,.851,0,.41)
    garden.shrub(g,(-1.819,1.785,-.544),.463,seed=172,bush=8,wind=.44)
    # Locations of the ligatures. Thin dark service wires above head level.
    for i in range(3):
        line('Old cables',[(-5.513+11.63*v,6.611+.171*sin(v*2.)+i*.136,4.92-1.435*v-2.64*v*(1.-v)+i*.109) for v in np.linspace(0,1,37)],.00739 if i==1 else .00367,jade,res=1)

