"""Across the balconies and well past the kitchen. Independent sight lines
for the street clock and the roofs of the next block. Radiance travels
through different lengths of illuminated air. Metres in the photograph."""
from junction import *
import ordinary,near,builders,visitors,downstairs,saltair,patchwork,blaze
from mathutils import Matrix
from math import exp

def fixed(o):
    # The glass survey is local to the masonry. Preserve the precise original
    # sample point when the whole row is placed in the upper street.
    for m in o.data.materials:
        if not m.name.startswith('A shared street'):continue
        g=m.node_tree
        node=next(n for n in g.nodes if n.type=='NEW_GEOMETRY')
        links=[a.to_socket for a in node.outputs['Position'].links]
        a=g.nodes.new('ShaderNodeVectorTransform')
        a.vector_type='POINT'
        a.convert_from='WORLD';a.convert_to='OBJECT'
        g.links.new(node.outputs['Position'],a.inputs[0])
        for port in links:g.links.new(a.outputs[0],port)

def gap(old,new,z,turn=0.,scale=1.,further=1.):
    return (Matrix.Translation(proj(*new,z*further)) @ Matrix.Rotation(turn,4,'Z') @
            Matrix.Scale(scale*further,4) @ Matrix.Translation(-proj(*old,z)))

def place_row():
    # Streets meet on a slope. See just the upper stories of the ones behind.
    G=gap((350,39),(246,38),28.7,-.071,1.02,1.044)
    for label in ['Two very late suppers','Verandas above the plaza','The bell and the hour']:
        o=b.data.objects[label]
        fixed(o)
        if label=='Two very late suppers':
            # Tuck the last attic into the return on the plaza.
            o.matrix_world=gap((301,35),(315,35),22.4,.017)@G
        else:o.matrix_world=G
    crown=gap((65,64),(72,52),68.,-.193,.948,1.13)
    taper=gap((520,61),(518,63),71.39,-.19,.973,1.04)
    for label,M in [('The crown',crown),('The taper',taper)]:
        o=b.data.objects[label]
        fixed(o)
        o.matrix_world=M
    aerial=b.data.objects['Two aerials']
    for v in aerial.data.vertices:v.co=(crown if v.co.x<0 else taper)@v.co
    # Look from the other side of the same window. A section of the wheel
    # disappears behind the closer parapet and the iron above the terrace.
    G=gap((526,188),(535,166),45.28,-.103,.943,1.222)
    for o in b.data.objects:
        if o.name.startswith(('Passenger capsule','Hoop','An arc behind an open')):
            o.matrix_world=G@o.matrix_basis
    # A lit house at the intersection. It also closes the return of the plaza.
    family()
    ledge()
def ledge():
    # The near end of an awning, its uprights and flowerpots along the lane.
    # The radiating lines of the high wheel pass through these thin silhouettes.
    g=group('Flowers on the sill',proj(566.,200.,8.771),(0,0,-1.998))
    q=Carpenter(g,'The projecting stone')
    m=lime('BA8669')
    ink=local('231C19',.517,.44)
    red=lime('863523')
    brass=local('B79D67',.387,.754)
    q.box(m,-.02,.115,-.041,1.614,.734,.091)
    q.box(red,-.04,-.182,-.112,1.67,.118,.058)
    q.box(m,-.037,-.146,.024,1.77,.217,.081)
    for x in [-.65,.15,.65]:
        q.rod(ink,(x,.725,-.486),(x,-.212,-.163),.053)
        q.rod(ink,(x,.722,-.644),(x,.721,.123),.074)
        q.box(brass,x,-.231,-.115,.078,.062,.088)
    for h in [.165,.595,.661]:q.box(ink,.0,-.235,h,1.674,.026,.032)
    for i in range(11):
        x=-.798+.158*i
        q.box(ink,x,-.23,.338,.02,.02,.649)
        q.box(brass,x,-.237,.548,.033,.032,.038)
    q.done()
    for x,rad,s,k in [(-.518,.186,444,1.3),(-.197,.136,351,1.194),(.491,.197,141,1.418)]:
        garden.pot(g,(x,.017,.054),rad,s,1,k,.482,1.04)
    garden.shrub(g,(.347,-.279,.474),.657,134,True,.482,.681,16)
    a=area('From the other room',(-.314,-.672,-.831),(.046,.019,.148),13.471,'FFAB5C',.974,g)
    a.visible_glossy=False
def family():
    g=group('Friends who missed the last train',proj(377.,29.21,12.38),(0,0,pi-.152))
    post=Carpenter(g,'The balcony for two')
    wall=lime('A68373');cream=lime('CBB696')
    base=local('302E31',.571,.421)
    iron=local('211819',.571,.83)
    frame=finish('Old oak',WOOD,'49291E',True,.492,2.17,.192)
    panes=glaze()
    q=post.box
    # A view into a lit sitting room. Strong lintel, a dark neighbour.
    q(wall,0,.642,-1.974,4.484,1.084,3.918)
    for i,w in [(-1.339,.97),(.357,1.44),(1.653,.726)]:
        h=2.11
        a=-1.126
        post.plate(past('east',5.74 if i>0. else 2.51),i,.071,a,w,h,
                   (675,417,789,574) if i<0. else ((879,247,978,352) if i>1. else (675,417,789,574)),(1672,941))
        for s in (-1.,1.):
            q(frame,i+w*s*.5,-.034,a,.054,.217,h)
            q(cream,i,-.059,a+s*.5*h,w+.132,.208,.081)
        for s in [-.324,.001,.327]:
            q(frame,i+s*w,.003,a,.038,.066,h)
        for z in [.284,.731]:
            q(frame,i,-.048,a+z,w,.093,.041)
        if i>0.:
            q(panes,i,.042,a,w,.015,h)
        shade=lit('FFB064',2.745 if i>.0 else .635)
        if i>.0:
            q(shade,i,.061,a+.48,w-.054,.016,.77)
            q(shade,i-.067,.061,a-.256,w*.61,.016,.592)
    for x in [-2.178,-.624,1.194,2.173]:
        q(cream,x,-.018,-1.626,.241,.195,3.226)
    for z,r,s in [(-.065,.327,.154),(.052,.761,.089),(.122,.634,.087)]:
        q(cream,0.,-.031,z,4.671,r*.878,s)
        q(base,0.,-.033,z+.041,4.731,r*.891+.046,.024)
    # Fragile balcony rail. The far plane continues down behind the eaves.
    for z in [-1.045,-1.108,-1.973]:
        q(iron,.122,-.348,z,4.27,.049,.046)
    for i in range(27):
        x=-1.974+i*.1611
        q(iron,x,-.343,-1.513,.026,.024,.957)
        if i%3==1:q(frame,x,-.351,-1.073,.061,.071,.086)
    q(cream,.0,-.057,-3.71,4.542,.302,.197)
    q(base,.0,-.059,-3.81,4.55,.281,.059)
    # An opening left in the overhead rail, dishes half hidden.
    for z in [.236,.668]:
        q(base,-.99,-.254,z,2.318,.034,.033)
    for i in range(17):q(base,-2.131+i*.1431,-.254,.398,.018,.027,.559)
    for s in [-1.,1.]:q(iron,-1.014+s,-.262,.364,.046,.041,.743)
    post.done()
    for xyz,r,k in [((-1.73,-.019,.157),.153,222),((-1.286,.0,.14),.176,731),((1.29,.16,.156),.125,227),((1.74,-.192,.138),.18,712),((1.873,-.314,-1.968),.111,198)]:
        garden.pot(g,xyz,r,k,1,1.112,.26,1.136)
    near.strand(g,(-2.,-.372,.471),(1.918,-.352,.148),12,.38,(.082,.0,-.018),.857,127,True)
    a=area("Small party against the sky",(.39,-1.89,-1.87),(.51,-.26,-.449),71.97,'FFB86A',1.137,g)
    a.visible_glossy=False

def air():
    # Approximate a short integration of transmitted plus scattered light
    # for the isolated distant buildings. The foreground and sky are kept.
    a={}
    lookup={}
    for o in b.data.objects:
        if o.type not in ['MESH','CURVE']:continue
        n=o.name.split('.')[0]
        if n in ['An arc behind an open window','Hoop','Passenger capsule']:district=1
        elif n in ['South of the harbour','Last lamp','Harbour sandstone','Lamp above the water']:district=2
        elif n in ['The crown','The taper','Two aerials']:district=3
        elif n=='Above the washing':district=4
        elif n in ['The bell and the hour','Verandas above the plaza','Two very late suppers']:district=5
        else:continue
        distance=[0,63.,53.,83.,73.,31.][district]
        beta=[0,.0092,.0069,.0073,.0031,.0043][district]
        tau=exp(-distance*beta)
        for j,material in enumerate(o.data.materials):
            key=(material,district)
            if key not in lookup:
                m=material.copy()
                m.name='Light through air '+str(district)+' '+material.name
                g=m.node_tree;N=g.nodes.new;L=g.links.new
                out=next(t for t in g.nodes if t.type=='OUTPUT_MATERIAL').inputs[0]
                src=out.links[0].from_socket
                fog=N('ShaderNodeEmission')
                fog.inputs[1].default_value=1.
                mix=N('ShaderNodeMixShader')
                mix.inputs[0].default_value=1.-tau
                L(src,mix.inputs[1])
                L(fog.outputs[0],mix.inputs[2])
                L(mix.outputs[0],out)
                m.cycles.emission_sampling='NONE'
                lookup[key]=m
                a.setdefault(district,[]).append(fog)
                # Preserve the existing time-dependent surface animation.
                def follow(f,sh,n=m,y=material):
                    for d in y.node_tree.nodes:
                        if d.type not in ('EMISSION','VECT_MATH','MIX_RGB'):continue
                        dest=n.node_tree.nodes.get(d.name)
                        for ii,p in enumerate(d.inputs):
                            if p.is_linked or p.type not in ('RGBA','VALUE','VECTOR'):continue
                            dest.inputs[ii].default_value=p.default_value
                pellicle.frameset.append(follow)
            o.data.materials[j]=lookup[key]
    def day(f,sh):
        w=0. if f<239.7 else .144+.251*blaze.lamps(f)
        left=b.data.objects['Off the kitchen roof'].data.energy/173.
        right=b.data.objects['Beside the bay'].data.energy/747.
        for k,nodes in a.items():
            q=right*[0,1,.031,.087,.175,.061][k]
            j=left*[0,.00,.379,.328,.064,.161][k]
            col=(.0114+w*.438+q*.812+j*.681,.0189+w*.534+q*.117+j*.532,.0383+w*.741+q*.126+j*.318,1.)
            for n in nodes:n.inputs[0].default_value=col
    pellicle.frameset.append(day)
    print("DISTANCE",len(lookup),flush=True)

def town():
    original=visitors.build
    def world():
        original()
        place_row()
    visitors.build=world
    downstairs.houses()

def run():
    town()
    saltair.run()
    air()
