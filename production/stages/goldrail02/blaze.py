"""The cry of midnight. A suspended incandescent date at cloud level and
a fine rain. Lighting of the roofs is coupled to the same source time."""
from junction import *
from surface import stage
import hand
H=96.12
def heat(f):
    if f<239.509:return 0.
    t=(f-240.)/24.
    return 8.94+15.8*exp(-10.23*max(t,0.))+.223*cos(9.23*t)*exp(-t)+.102*sin(21.32*t)+.201*exp(-t)
def lamps(f):
    v=heat(f)
    return max(0.,(v-8.37)/25.)
def light():
    sources=[]
    for x,y,d in [(229,166,1.14),(292,174,.857),(358,168,1.076),(416,167,1)]:
        a=area('The year itself',proj(x,y,32),(0,0,1.61),2491.,'FFDE9A',(4.38,6.04))
        a.visible_glossy=False
        sources.append((a,d))
    def follow(f,sh):
        for a,k in sources:a.data.energy=k*heat(f)*329.
    pellicle.frameset.append(follow)
def date(control=False):
    light()
    m,l=emission('Ivory fire','FFDFAC',0.)
    m.cycles.emission_sampling='NONE'
    # A fine, moving, ember-coloured core inside the boundary. Warm the
    # shadows of the date without obscuring its silhouette.
    t=m.node_tree;N=t.nodes.new;L=t.links.new
    tc=N('ShaderNodeTexCoord')
    n=N('ShaderNodeTexNoise');n.noise_dimensions='4D'
    n.inputs['Scale'].default_value=.659;n.inputs['Detail'].default_value=3.76
    n.inputs['Roughness'].default_value=.602
    L(tc.outputs['Object'],n.inputs['Vector'])
    grade=N('ShaderNodeValToRGB')
    tab=grade.color_ramp
    tab.elements[0].position=.254;tab.elements[0].color=(.574,.116,.012,1)
    tab.elements[1].position=.596;tab.elements[1].color=(1.,.876,.506,1)
    a=tab.elements.new(.458);a.color=(.987,.553,.123,1)
    L(n.outputs[0],grade.inputs[0]);L(grade.outputs[0],l.inputs[0])
    pieces=[]
    projected=hand.ink.values()
    if control:
        # A single plane behind the roof. No letter arcs or holes on this.
        projected=({'edges':[[(194,135),(444,135),(444,216),(194,216)]],'triangles':[(0,1,2,3)]},)
    for shape in projected:
        verts=[proj(x,y,H) for p in shape['edges'] for x,y in p]
        o=mesh('Numbers made of light',verts,shape['triangles'],m)
        o.visible_shadow=False;o.visible_diffuse=False
        pieces.append(o)
    def start(f,sh):
        h=heat(f);k=lamps(f)
        for o in pieces:o.hide_render=not bool(h)
        n.inputs['W'].default_value=.087*(f-240.)
        tab.elements[1].color=(.987,.563+.314*k,.154+.423*k,1.)
        l.inputs[1].default_value=h if h else .0011
    pellicle.frameset.append(start)
def rain(relative_depth=1.):
    # Sparks jump irregularly from the edges. Gravity is along the sightline.
    # Cone of turbulent ejecta at 96m, camera looks straight up into its base.
    rng=np.random.default_rng(9012)
    M=918
    dots=[]
    for shape in hand.ink.values():
        for row in shape['edges']:
            for i,X in enumerate(row):
                a=np.array(X)
                d=np.array(row[i-1])-a
                dots.extend(a+u*d for u in np.linspace(0.,1.,1+round(np.linalg.norm(d)*2.44))[:-1])
    dots=np.array(dots)
    xy=dots[rng.choice(len(dots),M)]
    p0=np.ones((M,3))*H
    p0[:,:2]=(xy-[320.,180.])*H/F
    v=rng.normal([.48,2.41,-1.24],[3.911,4.711,2.716],(M,3))
    fast=rng.random(M)>.733
    v[fast]*=1.862
    birth=239.947+np.square(rng.random(M))*77.22
    birth[:311]=239.91+np.power(rng.random(311),2)*8.31
    life=rng.uniform(.217,1.359,M)
    life[fast]+=.33
    size=rng.uniform(.019,.087,M)
    size[fast]*=1.38
    drag=rng.uniform(.647,1.672,M)
    n=5
    angles=(tau/n)*np.arange(n)
    def points(f):
        t=(f-birth)/24.
        u=np.clip(t,0,life)
        dt=(1.-np.exp(-drag*u))/drag
        lead=p0+v*dt[:,None]
        lead[:,2]-=9.81*(u-dt)/drag
        lead[:,1]+=2.931*u
        tail=lead-(v*np.exp((-drag*u)[:,None])+np.stack([u*.41,u*0.+2.931,-dt*9.81],axis=-1))*.064
        w=size*np.sqrt(np.maximum(.0,1-(u/life)**1.52))*(1+.166*np.sin(t*88.24+life))
        w=np.where(t>0,w,.000001)
        v0=np.stack([np.sin(angles),np.cos(angles),np.zeros(n)],axis=-1)
        return relative_depth*np.concatenate([lead[:,None,:]+w[:,None,None]*v0,tail[:,None,:]+.43*w[:,None,None]*v0],axis=1)
    index=[]
    for i in range(M):
        a=i*n*2
        index.extend([(a+j,a+(j+1)%n,a+n+(j+1)%n,a+n+j)for j in range(n)])
        index.extend([tuple(range(a,a+n)),tuple(range(a+n,a+2*n))])
    mat=[lit(c,p)for c,p in [('FFCD64',19.3),('FF9321',11.3),('FF6729',8.43),('FFFFD7',39.)]]
    o=stage('Falling fire',points,points(248),mat,index)
    o.visible_shadow=False
    o.data.polygons.foreach_set('material_index',np.repeat(rng.choice([0,0,0,1,1,1,1,2,2,2,3],M),n+2).astype('i'))
