"""Higher on the corner. Neighbours across the opening share one two-level ell."""
from lane import *
import supper,neighbours
from surface import stage,grid
def silk(g,x,y,z):
    # Output at 48 Hz including the half frames on both sides of the shutter.
    table=np.load(ROOT/'assets'/'fabric.npy').astype('f')
    def move(f):
        t=np.clip((f-141.)*2,1.,len(table)-2.00001)
        i=int(t);u=t-i
        a,b,c,d=table[i-1:i+3]
        p=b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)))
        return p+np.array([x,y,z])
    u,v=np.meshgrid(np.linspace(0,1,57),np.linspace(0,1,43))
    mats=[]
    for col,lit0 in [('134288','297CAA'),('6B7692','B5B4C3'),('203B75','4A9BB8'),('3963A2','73B2D3')]:
        m=pbr('Voile',col,.674,0,sheen=.284,translucent=.391)
        tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
        t=N('ShaderNodeTexCoord')
        n=N('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=71.;n.inputs['Detail'].default_value=4
        L(t.outputs['UV'],n.inputs[0]);k=N('ShaderNodeValToRGB')
        e0,e1=k.color_ramp.elements
        e0.position=.215;e0.color=ink(col);e1.position=.779;e1.color=ink(lit0)
        L(n.outputs[0],k.inputs[0])
        for a in tr.nodes:
            if a.type in ('BSDF_TRANSLUCENT','BSDF_PRINCIPLED'):L(k.outputs[0],a.inputs[0])
        trn=N('ShaderNodeBsdfTransparent')
        trn.inputs[0].default_value=ink('B4CAED')
        mix=N('ShaderNodeMixShader')
        mix.inputs[0].default_value=.357 if col=='134288' else .271
        out=tr.nodes['Material Output'].inputs[0]
        L(out.links[0].from_socket,mix.inputs[1]);L(trn.outputs[0],mix.inputs[2]);L(mix.outputs[0],out)
        mats.append(m)
    o=stage('Blue',move,move(144.),mats,grid(*u.shape),np.stack([u,v],axis=-1).reshape(-1,2).tolist(),True,parent=g)
    i,j=np.mgrid[0:42,0:56]
    hem=np.where((i==38)|(j==54),1,np.where((i==1)|(i==31)|(i==41)|(j==2),3,np.where((i==39)|(i==40)|(j==53),2,0)))
    o.data.polygons.foreach_set('material_index',hem.ravel().astype('i'))
    return o
def brass(q,x,z,w,d=-.46):
    # The hanging sits outside. This rail recedes away under it.
    cut=local('282527',.375,.517);russet=local('716052',.35,.47)
    for j in range(18):
        a=x+w*(j/17.-.5)
        q.box(cut,a,d,z+.541,.033,.035,1.08)
        q.box(russet,a,d,z+.73,.054,.067,.057)
    for o in [1.083,.989,.215]:q.box(cut,x,d,z+o,w,.071,.061)
    q.box(russet,x,d,z+1.118,w+.03,.075,.044)
def veranda():
    # Local X follows the rail. It faces diagonally along the lane.
    angle=1.087
    g=group('Open to the kitchen',(-4.741,2.588,0),(0,0,angle))
    q=Carpenter(g,'Two uneven hooks')
    b=q.box
    tint=lime('E5C19A');pine=woodtone('45281B');paint=lime('CE9763')
    iron=local('1F2231',.331,.516)
    brass0=local('92632E',.446,.596)
    glow=lit('FFD399',3.761)
    # A break in the railing marks the narrow threshold.
    z=3.393;W=3.083;H=2.61
    room(q,0.,z,W,H,132,'draw',True,True)
    supper.homes(q,0.,z,W,H,'draw')
    for side in [-1,1]:
        b(tint,side*(W*.5+.089),-.371,z+1.39,.178,1.61,2.94)
        b(pine,side*(W*.5-.034),-.167,z+1.364,.133,.473,2.61)
    b(tint,0.,-.271,z-.127,W+.389,1.657,.248)
    b(iron,0.,-1.117,z-.101,W+.389,.096,.062)
    b(tint,0.,-.373,z+2.816,W+.579,1.994,.202)
    b(paint,0.,-1.267,z+2.735,W+.507,.109,.113)
    b(pine,0.,-.185,z+2.564,W,.168,.139)
    b(pine,0.,-.129,z+.018,.051,.092,.12)
    b(tint,-2.185,-.536,4.611,1.29,1.32,3.671)
    b(paint,0.,-.627,z-1.371,W+.412,.663,2.576)
    b(paint,W*.5+.187,-.056,z-1.603,.257,1.94,3.96)
    q.plate(past('room',6.631),-.083,-.48,z+1.536,W-.08,2.255,(854,38,1671,766))
    # The warm transom has brass and dark-painted mullions.
    b(lime('F3D090'),0.,-.582,z+2.302,W-.153,.073,.411)
    b(lime('FFE4C3'),0.,-.831,z+2.434,W-.164,.774,.041)
    for j in range(5):
        o=point('A light inside',(j*.496-1.066,-.974,z+2.097),[19.63,37.29,23.56,18.21,13.39][j],'FFB460',.196,g)
        o.visible_glossy=False
    b(pine,0.,-.912,z+2.205,W-.18,.061,.076)
    b(brass0,-.08,-.763,z+2.371,W-.24,.026,.021)
    for j in range(6):
        b(pine,(j-2.5)*.464,-.667,z+2.369,.038,.519,.427)
    b(paint,0.,-.876,z+2.476,W-.16,.793,.041)
    b(pine,0.,-.864,z+2.413,W-.15,.053,.031)
    b(pine,0.,-.697,z+2.119,W-.1,.392,.046)
    for j in range(4):
        b(brass0,-.91+.612*j,-.892,z+2.457,.065,.091,.102)
    for i in range(8):
        b(pine,W*(i/7-.5),-.567,z+1.251,.049,.105,2.57)
    b(pine,0.,-.62,z+1.978,W,.043,.053)
    brass(q,0.,z,W,-.98)
    # Thick rod visible on the closest soffit
    b(brass0,-.097,-1.286,z+2.522,W,.041,.051)
    for i in (-1.477,1.386):b(iron,i,-1.215,z+2.529,.039,.298,.253)
    b(iron,-.025,-1.369,z+2.639,2.852,.051,.043)
    b(brass0,.057,-1.39,z+2.643,2.687,.016,.021)
    b(pine,.007,-1.281,z+2.495,W-.06,.081,.061)
    rings=[torus('Loop',(k*.311-.991,-1.369,z+2.621),.059,.0103,brass0,g,rot=(.07,pi/2,0),n=24,p=7)for k in range(8)]
    table=np.load(ROOT/'assets'/'fabric.npy').astype('f')
    moving(*rings)
    @tick
    def hook(f):
        t=sat((f-141.)*2/(len(table)-1))*(len(table)-1)
        i=min(int(t),len(table)-2)
        for k,o in enumerate(rings):
            o.location.x=table[i,0,k*8,0]*(1.-(t-i))+table[i+1,0,k*8,0]*(t-i)-.021
    silk(g,-.021,-1.351,z+2.58)
    near.strand(g,(-1.603,-1.685,z+2.934),(1.796,-1.624,z+2.823),7,.132,(.029,-.04,.019),1.543,96)
    garden.shrub(g,(-1.308,-1.448,z+.858),.581,seed=237,drape=True,bush=13,wind=.546)
    garden.shrub(g,(1.368,-1.306,z+.496),.62,seed=173,drape=True,bush=9,wind=.414)
    a=area('Kitchen curtain',(.26,.126,z+1.478),(.116,-2.1,z+1.01),117.2,'FFB169',(1.31,1.191),g);a.visible_glossy=False
    a=area('Lantern below',(.17,-1.876,3.431),(-.419,-.863,6.217),36.,'FFA563',1.342,g);a.visible_glossy=False
    q.done()
    a=area('High reveal',(-.04,-2.854,z+4.36),(-.294,-1.86,z+.724),0.,'FFE6AF',3.416,g)
    a.visible_glossy=False
    h=area('Street blue',(-.319,-3.414,z+1.104),(-.043,-1.101,z+1.464),61.9,'98C4FF',(1.174,1.346),g)
    h.visible_glossy=False
    def rise(f,sh):
        import blaze
        a.data.energy=blaze.heat(f)*19.473
    pellicle.frameset.append(rise)
def rest():
    # The first catch of light and the second swinging door.
    for slot,(x,y,z,angle,width,mode,col,num)in enumerate([
        (-2.826,4.798,4.043,.226,2.894,'slide','D5B492',457),
        (2.123,4.55,3.741,-.277,3.324,'inward','C98D6C',733),
        (4.897,3.219,3.366,-.76,3.051,'fixed','BF9883',394)]):
        g=group('A turned corner',(x,y,0),(0,0,angle))
        q=Carpenter(g,'The next flat')
        wall=lime(col)
        b=q.box
        for j in [-1,0]:
            off=z+3.108*j
            op=mode if j==0 else 'fixed'
            bay(q,0.,off,width,3.108,op,num+j,True,wall,True)
            brass(q,0.,off,width-.061,-.117)
            b(wall,0.,-.219,off-.113,width+.022,.676,.239)
            if j:
                neighbours.cooler(q,.272,.083,off+2.706)
                # Desaturated glimpses of windows opposite on the panes below.
                q.plate(past(('room','parlour','east')[slot],[2.751,1.91,1.09][slot]),-.077,.22,off+1.376,width-.396,2.237,[(0,21,931,862),(896,87,1672,851),(137,344,486,528)][slot])
                b(woodtone('362115'),-.371,.102,off+2.004,width-.082,.097,.087)
                b(wall,-width*.398,-.05,off+.292,.067,.231,1.72)
                b(woodtone('46302E'),.089,-.016,off+1.417,.051,.066,1.958)
                b(wall,0.,-.164,off+.466,width-.031,.21,.834)
        b(wall,0.,-.079,z+3.091,width+.102,.618,.151)
        b(wall,0.,-.374,z+3.071,width+.085,.074,.134)
        b(woodtone('352622'),0.,-.429,z+3.023,width+.082,.085,.062)
        if slot==1:
            near.strand(g,(-1.653,-.534,z+2.988),(1.67,-.49,z+2.851),9,.368,(.037,-.083,.072),.817,818,False)
        else:
            garden.shrub(g,(width*.368,-.341,z+.446),.473,seed=num,bush=10,drape=True,wind=.73)
        q.done()
    q=Carpenter(None,'Wiring by the old landing')
    q.box(lime('BA8259'),-.511,4.914,3.636,2.867,.271,7.213)
    q.box(lime('AD7751'),-.317,4.574,3.855,.269,.573,7.724)
    q.box(lime('A46340'),-.398,4.312,6.932,.902,.739,.103)
    for x,y,r in [(-.53,4.352,.054),(-.32,4.21,.098),(-.2,4.265,.018)]:
        cylinder('Rain pipe',(x,y,3.409),r,6.719,local('392523',.367,.32),n=13)
        for a in range(3):q.box(local('2D1817'),x,y,1.948*a+2.437,.072+2*r,.046+2*r,.061)
    for z in [1.178,3.793,6.485]:
        q.box(woodtone('674531'),-.449,4.389,z,.909,.427,.12)
    q.done()
    for n,pos,aim,p,h,s in [
        ('Glancing',(-3.71,.419,2.633),(-1.81,4.89,5.023),75.,'FFB064',2.35),
        ('At the corner',(1.871,1.42,5.346),(3.61,4.673,4.164),164.,'ADC5EE',2.272),
        ('Low street',(-2.921,2.44,.247),(-4.33,2.1,3.431),86.38,'FF6131',1.173)]:
        ob=area(n,pos,aim,p,h,s);ob.visible_glossy=False
    near.strand(None,(-3.392,2.133,2.097),(3.821,1.878,1.597),20,.41,(.093,.161,-.069),.916,1527,True)
def test():
    import court,headturn,champ,builders,visitors
    def scene():
        veranda()
        rest()
        import landings
        landings.infill();landings.edge();landings.gate()
        champ.paris()
        builders.world();visitors.build()
        headturn.company()
        import tinsel
        tinsel.release()
    court.settle=headturn.ca
    court.night(scene)
