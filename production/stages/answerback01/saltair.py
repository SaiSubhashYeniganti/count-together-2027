"""A wind across the burning year. Original plume solver for a broadside
view from directly underneath. Metres, seconds, Z up and away from us.
The two slabs of support straddle actual light sources. Both can cast
light or interrupt a line of sight. No response to the lens position.
"""
import morningair,patchwork,gala
from junction import *
import ctypes
air=r"""
namespace evening {
using namespace sky;
inline Vec flow(Vec q,float t){
    // A Fourier expansion of the curl of a vector potential. Each
    // transverse pair has zero dot product with its wave vector.
    Vec p=q-drift*(.685f*t);
    Vec v=drift*.746f;
    auto eddy=[&](Vec n,Vec r,float a,float w){
        v+=r*(a*sinf(n.dot(p)+w*t));
    };
    eddy({.38f,.23f,.15f},{-.23f,.38f,0},2.67f,.38f);
    eddy({.24f,-.482f,.217f},{.482f,.24f,0},1.99f,-.713f);
    eddy({.457f,.17f,-.59f},{.59f,0,.457f},1.824f,-.277f);
    eddy({-.721f,.82f,.531f},{0,.531f,-.82f},1.256f,.647f);
    eddy({1.24f,.942f,-.379f},{.942f,-1.24f,0},.725f,-1.352f);
    eddy({-1.46f,1.8f,-1.f},{1.f,0,-1.46f},.411f,2.21f);
    eddy({3.21f,-1.711f,.74f},{1.711f,3.21f,0},.138f,.278f);
    eddy({-2.33f,4.14f,-3.42f},{0,3.42f,4.14f},.084f,-2.73f);
    return v;
}
inline Vec carry(Vec p,Vec v0,float t0,float age){
    const float step=.063375f;
    Vec v(0,0,0);
    for(float t=0.f;t<age;t+=step){
        float h=min(step,age-t);
        Vec release=v0*expf(-3.676f*(t+.5f*h));
        v=flow(p,t+t0)+release;
        v=flow(p+v*(.5f*h),t+t0+.5f*h)+release;
        p+=v*h;
    }
    return p;
}
extern "C" void veil(float*skybuf,float*front,int w,int h,float scale,float frame,int count,float*points){
    using namespace sky;
    Photo p;
    const float T=(frame-239.81f)/24.f;
    if(T<0)return;
    int size=w*h;
    vector<Vec> buf(size*2);
    Vec* background=(Vec*)skybuf;
    p.W=w;p.H=h;p.scale=scale;
    Random r(151739);
    for(int j=0;j<count;j++){
        Vec origin(points[3*j],points[3*j+1],points[3*j+2]);
        float fuel=r.range(.089f,1.663f)*(.367f+noise.tri(origin*.914f));
        Vec hub=r.dir()*r.range(.72f,4.089f);
        float temp=r.range(.371f,1.332f);
        for(int n=0;n<8;n++){
            Vec jet=r.dir()*r.range(.42f,3.318f)+hub;
            float t0=n<3?r.range(-.031f,.223f):r.range(.146f,4.249f);
            float age=T-t0;
            float burn=r.range(.215f,1.197f);
            float width=r.range(.071f,.186f);
            float scale=r.range(.877f,1.556f);
            if(age<=0.f)continue;
            // Hot gases begin on either side of the sparks. Dispersion
            // increases with age. A broad material layer rolls up in the breeze.
            Vec at=carry(origin,jet,t0,age);
            Vec v=p.screen(at);
            float r0=width+scale*(.149f*sqrtf(age)+.118f*age);
            float rad=sqrtf(.62f+sq(r0*v.z));
            float rho=(.00286f+.00649f*step(.42f,2.172f,T))*fuel*burn*(n<3?1.769f:1.103f)*step(.0f,.229f,age)*expf(-.159f*age)/(r0*r0+.023f);
            float heat=temp*expf(-1.497f*age);
            float depth=step(91.81f,98.12f,at.z);
            Vec mass(rho,rho*heat,rho*age);
            p.L=buf.data();p.haze(v,mass*(1.f-depth),rad);
            p.L=buf.data()+size;p.haze(v,mass*depth,rad);
        }
    }
    // The same exposure reaches the illuminated and shaded folds.
    auto flash=[&](float start,float duration){
        float t=(frame-start)/duration;
        return step(0,.194f,t)*expf(-1.83f*max(t,0.f));
    };
    float right=flash(255,20)*1.332f+flash(272,12)*.823f+flash(314,25)*.192f;
    float left=flash(247,24)+flash(292,23)+flash(309,14)*.739f;
    float above=flash(261,19)+flash(303,22)+flash(320,18);
    const Vec cool(.057f,.084f,.128f);
    for(int j=0;j<h;j++){
        for(int i=0;i<w;i++){
            int id=i+j*w;
            float x=(i+.5f-.5f*w)/scale,y=(j+.5f-.5f*h)/scale;
            auto fall=[&](float x0,float y0,float sx,float sy){
                return 1.f/(1.f+sq((x-x0)/sx)+sq((y-y0)/sy));
            };
            Vec lamps=cool+Vec(1.f,.129f,.086f)*(right*fall(129,21,53,41)*1.362f)
                +Vec(1.f,.538f,.338f)*(left*fall(-127,-68,69,43)*1.406f)
                +Vec(.73f,.674f,.69f)*(above*fall(44,-85,53,48)*.789f);
            for(int k=1;k>=0;k--){
                Vec v=buf[id+size*k];
                if(v.x<.000008f)continue;
                float heat=v.y/v.x,age=v.z/v.x;
                float z=k?96.f:91.f;
                Vec q=Vec(z*x/f,z*y/f,z)-drift*(T*.731f);
                q+=Vec(.311f*age,.127f*age,.927f*T);
                float l=noise.plume(q*.863f);
                float rho=v.x*(.077f+2.177f*step(.296f,.697f,l));
                float pass=expf(-min(2.81f,rho));
                float red=expf(-1.833f*age)*.476f;
                Vec warm(1.f,.343f+.291f*heat,.126f+.364f*heat);
                float ret=fall(0,0,132,34);
                Vec core=warm*((.076f*ret+red+.532f*heat)*(.667f+.673f*l));
                Vec emit=(lamps*(.401f+.599f*(1.f-step(.91f,2.61f,T)))+core)*(1.f-pass);
                if(k)background[id]=background[id]*pass+emit;
                else{
                    front[4*id]=emit.x;front[4*id+1]=emit.y;front[4*id+2]=emit.z;
                    front[4*id+3]=pass;
                }
            }
        }
    }
}
}
"""
def layers(s,w,h):
    # Secondary only. The camera and the specular response of the houses
    # see this sheet from their own positions. The sheet does not shade
    # the world or change illumination sampling on the existing sources.
    tx=b.data.images.new('Ash and filings',w*s,h*s,alpha=True,float_buffer=True)
    tx.colorspace_settings.name='Linear Rec.709'
    tx.alpha_mode='CHANNEL_PACKED'
    m,l=emission('The air in front','FFFFFF',1.)
    m.cycles.emission_sampling='NONE'
    tr=m.node_tree;N=tr.nodes.new;L=tr.links.new
    tex=N('ShaderNodeTexImage')
    tex.image=tx;tex.extension='EXTEND';tex.interpolation='Linear'
    clear=N('ShaderNodeBsdfTransparent')
    add=N('ShaderNodeAddShader')
    L(tex.outputs[0],l.inputs[0]);L(tex.outputs[1],clear.inputs[0])
    L(clear.outputs[0],add.inputs[0]);L(l.outputs[0],add.inputs[1])
    L(add.outputs[0],tr.nodes['Material Output'].inputs[0])
    card=mesh('A front in the sky',[proj(320+x*w*.5,180+y*h*.5,90.88) for x,y in [(-1,1),(1,1),(1,-1),(-1,-1)]],[(0,1,2,3)],m,[(0,0),(1,0),(1,1),(0,1)])
    card.visible_shadow=card.visible_diffuse=False
    def up(f,sh):
        card.hide_render=f<239.81
    pellicle.frameset.append(up)
    return tx
def smoke(centres):
    import highsky
    base(centres)
    gala.core+=air
    old=highsky.light
    dots=np.ascontiguousarray(centres,dtype='f')
    s,w,h=2,748,498
    tx=layers(s,w,h)
    rgba=np.empty((h*s,w*s,4),dtype=np.float32)
    def coat(f,sh,scale,W,H):
        a=old(f,sh,scale,W,H)
        assert (scale,W,H)==(s,w,h),(scale,W,H)
        rgba[:,:,:3]=0.
        rgba[:,:,3]=1.
        v=gala.dll()[0].veil
        v.restype=None
        v.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_void_p]
        v(a.ctypes.data,rgba.ctypes.data,a.shape[1],a.shape[0],s,f,len(dots),dots.ctypes.data)
        tx.pixels.foreach_set(rgba[::-1].reshape(-1))
        tx.update();tx.update_tag()
        col=rgba[h*s//2-91:h*s//2+91,w*s//2-229:w*s//2+242]
        print('ASH',f,round(float(col[:,:,0].max()),4),np.round(np.percentile(col[:,:,3],[0,2,10,25,50]),4),flush=True)
        return a
    highsky.light=coat
base=morningair.haze
def cloudlight():
    # After the first report, flame remains as centres and seams of heat.
    # Vary the underlying uninterrupted emission and its cooling time.
    import pinwheels
    saved=pinwheels.golden
    def begin():
        saved()
        g=b.data.materials['Ivory fire'].node_tree
        r=next(a for a in g.nodes if a.type=='VALTORGB').color_ramp.elements
        light=next(a for a in g.nodes if a.type=='EMISSION')
        noise=next(a for a in g.nodes if a.type=='TEX_NOISE')
        def end(f,sh):
            a=e(f,249.,289.)
            r[0].position=.319+.079*a
            r[1].position=.537+.043*a
            r[2].position=.681+.032*a
            r[0].color=(.115-.099*a,.049-.046*a,.0076-.0056*a,1)
            r[1].color=tuple(float(c)*(1-.411*a) for c in r[1].color[:3])+(1.,)
            noise.inputs['W'].default_value=noise.inputs['W'].default_value*.632
            light.inputs[1].default_value*=1.-.327*a
        pellicle.frameset.append(end)
    pinwheels.golden=begin
def run():
    cloudlight()
    morningair.haze=smoke
    patchwork.run()
