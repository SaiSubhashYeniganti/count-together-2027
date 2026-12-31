"""Rebuild the houses in space, projected from a single design viewpoint.
Unit is one metre. The ray of an overhead lens measures the silhouettes
in coordinates of the architectural study. No sky or type in the plans.
Every roof, open truss, mullion and pier has its own depth."""
from junction import *
import blaze
from mathutils.geometry import tessellate_polygon
R=640/1672.
S=360/941.
def p(x,y,z):return proj(x*R,y*S,z)
def wire(q,a,c,z,w,m):
    q.rod(m,p(*a,z),p(*c,z),z*w*R/F)
def glass(name,factor=1.,hotel=False):
    # The colour photographed at the design eye is fixed to the stone.
    # Preserve straight lines at grazing angles using a real projector.
    m,tx,em=still('A shared street - '+name,'assets/roof.png',factor)
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    def port(a,i,v):
        if hasattr(v,'bl_idname'):L(v,a.inputs[i])
        else:a.inputs[i].default_value=v
    def nd(kind,op,*args):
        a=N('ShaderNode'+kind)
        if op:a.operation=op
        for i,v in enumerate(args):port(a,i,v)
        return a
    geo=N('ShaderNodeNewGeometry')
    sx,sy,sz=nd('SeparateXYZ',None,geo.outputs['Position']).outputs
    def single(v,sc):
        x=nd('Math','DIVIDE',v,sz).outputs[0]
        return nd('Math','MULTIPLY_ADD',x,sc,.5).outputs[0]
    uv=nd('CombineXYZ',None,single(sx,F/640),single(sy,-F/360),0.)
    L(uv.outputs[0],tx.inputs[0])
    def v2(op,a,c):return nd('VectorMath',op,a,c).outputs[0]
    col=tx.outputs[0]
    def scale(x,k):return v2('MULTIPLY',x,(k,k,k))
    def power(x,k):return v2('POWER',x,(k,k,k))
    # A separate density for a warm room that was already alight before midnight.
    peak=power(col,5.12)
    base=power(col,1.062)
    ent=v2('ADD',v2('ADD',scale(base,1.53),scale(power(col,2.4),.633)),scale(peak,3.64))
    tint=N('ShaderNodeMixRGB')
    tint.blend_type='MULTIPLY'
    tint.inputs[0].default_value=1.
    L(ent,tint.inputs[1])
    # The kitchen practicals hold, even when the plaster changes colour.
    max0=nd('SeparateXYZ',None,col).outputs
    M=nd('Math','MAXIMUM',max0[0],max0[1]).outputs[0]
    M=nd('Math','MAXIMUM',M,max0[2]).outputs[0]
    gate=N('ShaderNodeMapRange')
    gate.interpolation_type='SMOOTHERSTEP'
    L(M,gate.inputs[0])
    gate.inputs[1].default_value=.272
    gate.inputs[2].default_value=.891
    k=N('ShaderNodeMixRGB')
    L(gate.outputs[0],k.inputs[0])
    L(k.outputs[0],tint.inputs[2])
    L(tint.outputs[0],em.inputs[0])
    a=N('ShaderNodeBsdfPrincipled')
    L(scale(col,.586),a.inputs['Base Color'])
    a.inputs['Roughness'].default_value=.502
    a.inputs['IOR'].default_value=1.43
    a.inputs['Specular IOR Level'].default_value=.232
    rt=N('ShaderNodeAddShader')
    L(em.outputs[0],rt.inputs[0]);L(a.outputs[0],rt.inputs[1])
    L(rt.outputs[0],tr.nodes['Material Output'].inputs[0])
    def cue(f,sh):
        r=blaze.lamps(f)
        dusk=1.-e(f,239.41,239.57)
        w=.69+.023*cos(f*.112)+.014*sin(f*.278)+.353*r
        hot=.967+.022*r
        facing=.129*dusk+(1.-dusk)*w
        k.inputs[1].default_value=(.953*facing,.947*facing,1.06*facing,1.)
        k.inputs[2].default_value=(hot,hot*.965,hot*.983,1.)
        em.inputs[1].default_value=factor
    pellicle.frameset.append(cue)
    return m
def house(name,path,z,toward=(0,1),gain=1.,thick=.24,patches=(),hard=False):
    # Construct a wall when the silhouette faces the eye. Taper more remote
    # structures to keep corners reasonable outside the gate.
    if isinstance(z,tuple):z,steep=z
    else:steep=.785
    T=V(toward).normalized()
    x0,y0=np.mean(path,axis=0)
    offset=V((x0*R-320,y0*S-180)).dot(T)
    def level(x,y):
        d=V((x*R-320,y*S-180)).dot(T)
        h=z*offset/max(offset*.3,d) if offset>1 else z
        return z*(1-steep)+steep*h
    def loc(a,h=0):
        x,y=a
        y=min(y,939.68)
        return p(x,y,level(x,y)-h)
    m=glass(name,gain);back=local('272328',.483,.12)
    q=Carpenter(None,name)
    def build(row,h):
        a=[V((x,y,0.))for x,y in row]
        tris=tessellate_polygon([a])
        assert len(tris)>=len(a)-3,(name,len(tris),len(a))
        for tri in tris:
            aa,bb,cc=[loc(row[i],h) for i in tri]
            if (bb-aa).cross(cc-aa).z>0:bb,cc=cc,bb
            q.face(m,[aa,bb,cc])
        for i,t in enumerate(row):
            a,b=loc(t,h),loc(row[i-1],h)
            u=max(.006,h*.99) if h else thick
            dif=V((0,0,u))
            q.face(m if h else back,[a,b,b+dif,a+dif])
    build(path,0.)
    for z1,r in patches:build(r,z1)
    o=q.done()
    return o
def row(name,path,z,stop=-25.,gain=1.,patches=()):
    return house(name,path+[(path[-1][0],stop),(path[0][0],stop)],z,(0,-1 if stop<0 else 1),gain,patches=patches)
def skyline():
    row('Two very late suppers',[(194,0),(211,26),(243,17),(253,23),(283,26),(299,30),(305,39),(325,34),(331,43),(357,38),(370,42),(392,31),(423,29),(465,42),(468,49),(499,52),(502,55),(543,57),(572,71),(604,77),(651,78),(684,81),(688,102),(718,106),(757,108),(783,110),(787,129),(827,131),(832,114),(863,114)],22.37,-40.,1.282,[
        (.563,[(679,-2),(846,-4),(843,110),(691,101)]),(.388,[(586,-2),(664,-7),(677,77),(601,73)])])
    row('Verandas above the plaza',[(984,76),(1014,95),(1046,88),(1101,85),(1113,106),(1172,104),(1172,88),(1183,90),(1186,85),(1202,84),(1208,91),(1256,87),(1304,80),(1307,73),(1361,64),(1456,40)],24.41,-42.,1.43,[
        (.616,[(1026,-2),(1101,-3),(1095,76),(1012,84)]),(.452,[(1208,-5),(1309,1),(1292,76),(1198,82)])])
    row('The bell and the hour',[(845,110),(851,115),(853,136),(870,138),(873,166),(887,166),(886,215),(895,218),(895,228),(904,236),(910,237),(911,246),(915,251),(916,240),(929,235),(938,228),(939,216),(948,214),(944,167),(968,165),(973,137),(992,137),(1019,0)],(30.,.241),-24.,1.274,[
        (.614,[(850,114),(999,113),(994,135),(853,135)]),(.51,[(876,55),(997,55),(985,111),(873,112)])])
    # Manhattan's nickel crown, and across the way the receding setbacks of Dubai
    house('The crown',[(-19,68),(32,77),(89,90),(95,97),(115,102),(123,109),(135,111),(142,118),(163,123),(170,131),(190,137),(201,146),(211,158),(222,170),(246,183),(278,196),(309,209),(265,198),(231,192),(220,199),(207,208),(165,204),(134,203),(131,207),(95,205),(32,193),(-19,187)],(68.,.475),(-1,-.31),1.211)
    house('The taper',[(1581,2),(1603,91),(1518,128),(1498,138),(1482,139),(1466,147),(1418,168),(1408,168),(1395,176),(1367,189),(1322,203),(1298,212),(1289,211),(1269,218),(1237,232),(1219,239),(1183,258),(1212,241),(1258,211),(1290,191),(1309,176),(1337,163),(1340,150),(1374,121),(1395,99),(1379,101),(1403,82),(1439,62),(1459,51),(1491,40)],(71.39,.52),(1,-.62),1.17)
    q=Carpenter(None,'Two aerials')
    wire(q,(277,199),(326,214),74.,1.832,lit('FFF1CE',.861))
    wire(q,(1241,226),(1181,259),88.,1.677,lit('EADAC9',3.425))
    q.done()
def east():
    house('A high, narrow house',[(1461,-35),(1732,-35),(1710,1014),(1250,955),(1271,861),(1359,799),(1421,711),(1377,611),(1465,572),(1491,536),(1478,481),(1487,442),(1506,421),(1518,348),(1506,315),(1461,236),(1522,129),(1455,39)],(14.11,.91),(1,.23),1.18,patches=[
        (.293,[(1506,333),(1666,215),(1681,339),(1511,427)]),(.544,[(1491,458),(1675,344),(1679,487),(1504,557)]),
        (.611,[(1377,588),(1476,550),(1512,570),(1414,659)]),(.229,[(1484,217),(1529,137),(1568,136),(1498,246)])])
    house('Lantern over the door',[(1194,742),(1261,718),(1366,679),(1428,646),(1540,566),(1680,502),(1734,440),(1733,1022),(1161,1030)],(8.3,.96),(.41,.882),1.19,patches=[
        (.331,[(1366,689),(1680,511),(1686,541),(1396,716)]),(.528,[(1421,676),(1679,546),(1678,940),(1492,957)])])
def below():
    row('A rooftop kitchen',[(549,680),(577,686),(581,682),(637,709),(640,743),(693,722),(698,702),(705,704),(705,715),(778,680),(859,718),(859,763),(920,743),(947,754),(962,768)],(19.3,.902),1020.,1.324,[
        (.449,[(773,683),(855,718),(851,824),(774,810)]),(.767,[(804,804),(880,828),(876,952),(807,935)])])
    row('A run of little flags',[(917,772),(1088,711),(1210,671),(1257,689),(1320,728)],(13.4,.93),1058.,1.317,[
        (.392,[(930,774),(1221,676),(1223,714),(935,800)]),(.681,[(970,886),(1211,834),(1211,889),(959,930)])])
    house('A pot on the roof',[(1007,690),(1008,653),(1013,649),(1037,642),(1062,645),(1067,650),(1068,689),(1074,701),(1040,706),(1040,724),(1036,726),(1032,707),(1011,713),(991,708)],(15.9,.36),(0,1),1.26)
    q=Carpenter(None,'Tank support')
    for a,c in [((994,705),(994,741)),((1005,707),(1009,734)),((1038,702),(1039,731)),((1068,704),(1064,714)),((1001,733),(1022,699)),((1066,705),(1039,722)),((1025,718),(1001,702))]:wire(q,a,c,15.62,4,local('271D22'))
    q.done()
    house('The tiles',[(457,756),(468,737),(531,712),(560,694),(577,687),(585,700),(582,716),(612,736),(644,778),(730,815),(753,819),(748,845),(713,857),(707,918),(808,938),(839,1030),(488,1058)],(11.441,.823),(-.43,.917),1.23,patches=[
        (.321,[(451,763),(576,691),(611,733),(728,817),(752,825),(731,846),(602,821)]),
        (.461,[(468,817),(713,862),(699,916),(468,905)])])
    row('Terracotta',[(763,940),(889,887),(939,881),(990,859),(1115,850),(1180,863),(1260,922),(1446,871),(1752,839)],(7.623,.874),1047.,1.06)
def west():
    house('The hillside', [(-37,292),(30,312),(89,349),(141,388),(228,432),(307,475),(353,486),(357,512),(375,522),(431,567),(448,600),(465,620),(494,629),(530,636),(542,666),(575,690),(538,711),(438,747),(354,733),(247,620),(-21,345)],(22.374,.759),(-.893,.441),1.36,patches=[
        (.644,[(284,538),(316,523),(354,537),(352,573),(286,568)]),(.816,[(432,669),(498,653),(558,674),(558,699),(437,736)])])
def world():
    skyline()
    east()
    below()
    west()
