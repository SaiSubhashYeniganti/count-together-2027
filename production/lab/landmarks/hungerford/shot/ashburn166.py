"""Scanned surfaces. No imagery of a landmark or the setting."""
import bpy,os
from pathlib import Path as P
import studio as st
import taking165 as t
from guard99 import verified,sha,GPU
if not os.getenv('MODAL_TASK_ID') or verified()!=GPU: raise RuntimeError('Only on the verified GPU')
USED={}
def scan(stem,role):
    directory='linen166' if stem=='cotton_jersey' else 'wood166'
    path,=(P('assets')/directory).glob(stem+'_'+role+'_*')
    path=path.resolve()
    if path not in USED:
        img=bpy.data.images.load(str(path),check_existing=True)
        # The scans supply relative dye and fibre masks, coloured by linear material palettes.
        img.colorspace_settings.name='Non-Color'
        if min(img.size)<1024:raise RuntimeError(('Check surface file',path))
        USED[path]=(img,sha(path))
    return USED[path][0]

class Surface:
    def __init__(self,m):
        self.m=m
        self.N=m.node_tree.nodes.new
        self.L=m.node_tree.links.new
        self.s=m.node_tree.nodes.get('Principled BSDF')
        self.I=self.s.inputs
        self.uv=self.N('ShaderNodeTexCoord').outputs
        self.coord=self.uv['Object']
        self.rnd=self.N('ShaderNodeObjectInfo').outputs['Random']
    def put(self,v,i):
        if isinstance(v,(float,int,tuple,list)):i.default_value=v
        else:self.L(v,i)
    def build(self,name,args):
        q=self.N('ShaderNode'+name)
        for k,v in enumerate(args):self.put(v,q.inputs[k])
        return q
    def calc(self,op,a,b):
        q=self.build('Math',(a,b));q.operation=op;return q.outputs[0]
    def mul(self,x,y):return self.calc('MULTIPLY',x,y)
    def add(self,x,y):return self.calc('ADD',x,y)
    def vec(self,op,x,y):
        q=self.build('VectorMath',(x,y));q.operation=op;return q.outputs[0]
    def xyz(self,x,y,z):return self.build('CombineXYZ',(x,y,z)).outputs[0]
    def split(self,v):return tuple(self.build('SeparateXYZ',(v,)).outputs)
    def mono(self,c):return self.build('RGBToBW',(c,)).outputs[0]
    def ramp(self,v,items):
        n=self.build('ValToRGB',(v,));r=n.color_ramp
        r.elements.remove(r.elements[1]);r.interpolation='LINEAR'
        for i,(k,rgb) in enumerate(items):
            e=r.elements.new(k) if i else r.elements[0]
            e.position=k;e.color=st.ink(rgb)
        return n.outputs[0]
    def remap(self,*args):
        n=self.build('MapRange',args);n.clamp=True;return n.outputs[0]
    def mix(self,a,b,f,op='MIX'):
        n=self.build('MixRGB',(f,a,b));n.blend_type=op;return n.outputs[0]
    def noise(self,v,sc,d=3.4,warp=.016):
        n=self.N('ShaderNodeTexNoise');self.L(self.vec('MULTIPLY',v,sc),n.inputs['Vector'])
        n.inputs['Scale'].default_value=1.;n.inputs['Detail'].default_value=d
        n.inputs['Roughness'].default_value=.635;n.inputs['Distortion'].default_value=warp
        return n.outputs['Fac']
    def tex(self,stem,role,uv):
        n=self.build('TexImage',(uv,));n.image=scan(stem,role)
        n.interpolation='Linear';n.extension='REPEAT'
        return n.outputs['Color']
    def bump(self,v,depth,strength,old=None):
        n=self.N('ShaderNodeBump');n.inputs['Strength'].default_value=strength
        n.inputs['Distance'].default_value=depth;self.L(v,n.inputs['Height'])
        if old is not None:self.L(old,n.inputs['Normal'])
        return n.outputs['Normal']

CAL={}
def limits(stem):
    if stem not in CAL:
        import numpy as np
        img=scan(stem,'diff')
        px=np.empty(len(img.pixels),dtype=np.float32)
        img.pixels.foreach_get(px)
        vals=px.reshape(img.size[1],img.size[0],4)[::13,::11,:3]
        scale=vals@np.array([.2126,.7152,.0722])
        lo,hi=np.percentile(scale,[4,96])
        if not .00001<lo<hi<1.01:raise ValueError((stem,lo,hi))
        CAL[stem]=[float(lo),float(hi)]
        print('READY texture limits',stem,CAL[stem],flush=True)
    return CAL[stem]

def oak(vertical,stain=False,bead=False):
    m=st.pbr('Weathered joinery | scanned','744632',.45,coat=.046)
    a=Surface(m);I=a.I
    I['Coat Roughness'].default_value=.342
    I['Specular IOR Level'].default_value=.334
    x,y,z=a.split(a.coord)
    u=z if vertical else x
    w=a.add(x if vertical else z,a.mul(y,.873))
    offset=a.mul(a.rnd,1.249)
    field=a.noise(a.coord,(5.,6.,3.1),3.3)
    v=a.add(w,a.mul(field,.013))
    p=a.xyz(a.add(a.mul(u,1.335),offset),a.add(a.mul(v,1.37),a.add(.187,a.mul(a.rnd,.419))),.0)
    q=a.xyz(a.add(a.mul(u,.46),offset),a.add(a.mul(v,1.198),a.add(.753,a.mul(a.rnd,.128))),.0)
    A,B='wood_table_worn','dark_wood'
    def diffuse(stem,uv):
        return a.remap(a.mono(a.tex(stem,'diff',uv)),*limits(stem),.0,1.)
    first,second=diffuse(A,p),diffuse(B,q)
    flat=a.add(a.mul(first,.317),a.mul(second,.683))
    ring=a.add(a.mul(flat,.877),a.mul(field,.123))
    colors=('211817','2F211D','3C2A23','533A2F','674939') if stain else ('32221B','463126','573E30','6B4B37','83614A')
    if bead:colors=('3B291F','4A3325','60412F','78503A','986944')
    dry=a.ramp(ring,list(zip((.128,.273,.459,.657,.824),colors)))
    a.L(dry,I['Base Color'])
    rasp=a.add(a.mul(a.mono(a.tex(A,'rough',p)),.68),a.mul(a.mono(a.tex(B,'rough',q)),.32))
    a.L(a.remap(a.add(a.mul(rasp,.62),a.mul(ring,.38)),.21,.74,.365,.596),I['Roughness'])
    worn=a.mono(a.tex(A,'disp',p))
    base=a.bump(worn,.00023,.34)
    relief=a.bump(a.add(a.mul(ring,.85),a.mul(field,.15)),.00021,.286,base)
    a.L(relief,I['Normal'])
    a.L(a.remap(ring,.24,.735,.061,.021),I['Coat Weight'])
    a.L(base,I['Coat Normal'])
    return m

def metal(name,mode):
    m=st.pbr(name,'AF885C',.29,.908)
    a=Surface(m);I=a.I
    p=a.coord
    patina=a.noise(p,(86.,39.,36.),4.3,.238)
    rub=a.noise(p,(13.,14.,325.),2.9,.187)
    pits=a.noise(p,(491.,406.,244.),3.2,.46)
    level=a.add(a.mul(patina,.538),a.add(a.mul(rub,.227),a.mul(pits,.235)))
    shades=[
        ('302F2E','514938','8D7450','AB8D60','E7CCA4'),
        ('453E30','8B7850','C9AD78','EDCD9B','FFF2D5'),
        ('393D36','7B684C','C1A16D','ECD4A6','FFF4D4')][mode]
    a.L(a.ramp(level,list(zip((.27,.41,.51,.595,.713),shades))),I['Base Color'])
    a.L(a.remap(level,.365,.662,.466 if not mode else .385,.213 if not mode else .145),I['Roughness'])
    a.L(a.remap(level,.32,.59,.787,.985),I['Metallic'])
    a.L(a.bump(rub,.000042,.25,a.bump(pits,.000075,.26)),I['Normal'])
    return m

def linen(hem):
    m=st.pbr('Window | turned edge' if hem else 'Window | unbleached cloth','BBAC9C',.68,sheen=.293 if not hem else .192,translucent=.059 if hem else .166)
    a=Surface(m);I=a.I
    I['Sheen Roughness'].default_value=.723
    I['Specular IOR Level'].default_value=.192
    uv=a.vec('MULTIPLY',a.uv['UV'],(1.036,2.48,1.))
    mask=a.remap(a.mono(a.tex('cotton_jersey','diff',uv)),*limits('cotton_jersey'),0.,1.)
    slub=a.noise(uv,(105.,3.3,1.),3.2,.13)
    fill=a.noise(uv,(3.,128.,1.),3.1,.13)
    diffuse=a.add(a.mul(mask,.29),a.add(a.mul(slub,.4),a.mul(fill,.31)))
    cols=('584636','907962','B9A58C','CDBFAF','EDDECA') if not hem else ('392D25','544032','705642','9B826D','BBA58E')
    a.L(a.ramp(diffuse,list(zip((.151,.306,.49,.658,.795),cols))),I['Base Color'])
    relief=a.mono(a.tex('cotton_jersey','disp',uv))
    a.L(a.bump(relief,.00083,.446,a.bump(slub,.00053,.75)),I['Normal'])
    a.L(a.remap(mask,.08,.84,.839,.597),I['Roughness'])
    return m

def glancing():
    # The reflected practical is shared by metal and dry wood.
    col=bpy.data.collections.new('Bay joinery | practical return')
    parents=[bpy.data.objects[k] for k in ('Box bay','Horizontal oak leaf')]
    for obj in list(bpy.data.objects):
        if obj.parent not in parents or obj.type not in ('MESH','CURVE'): continue
        if any(m and m.node_tree and any(n.type=='BSDF_GLASS' for n in m.node_tree.nodes)
               for m in obj.data.materials):continue
        col.objects.link(obj)
    if len(col.objects)<18:raise ValueError(len(col.objects))
    for label,pos,aim,watts,hue,extent in [
        ('Pale underside of shade',(.024,.545,1.605),(-.093,.784,1.683),.019,'FFE4C1',(.032,.341)),
        ('Cool glancing light',(-.614,.616,2.294),(-.121,.829,1.817),.157,'C6DBFF',(.128,.681)),
        ('Warm long return',(-.63,.286,1.502),(-.232,.706,1.72),.071,'FFCA95',(.31,.036))]:
        lamp=st.area(label,t.room(*pos),t.room(*aim),watts,hue,extent)
        lamp.light_linking.receiver_collection=col
        lamp.visible_camera=False
        lamp.visible_transmission=False
        lamp.visible_glossy=True
