"""Light scattered in suspended deposits around the little fountains."""
from pinwheels import *
import gala
import ctypes
gas=r"""
extern "C" void mantle(float*out,int w,int h,float samples,float frame,float shutter,int count, float*points){
    using namespace sky;
    Photo p;
    p.L=(Vec*)out;p.W=w;p.H=h;p.scale=samples;
    p.T=(frame-239.861f)/24.f;p.sh=shutter/24.f;
    float t=p.T;
    if(t<0.f)return;
    Random r(471);
    // The deposits are at their own depths. Hot ejecta separate and disperse.
    // Vectors in metres, life and motion in seconds, camera axis parallel to Z.
    for(int j=0;j<count;j++){
        Vec origin(points[3*j],points[3*j+1],points[3*j+2]);
        if(j%4==0){
            const Vec colour=mix(gold,champagne,r.range(.34f,1.f));
            float strength=(.082f*expf(-.331f*t)+.151f*expf(-5.09f*t))*r.range(.381f,1.521f);
            float a=r.range(-.967f,.52f);
            Vec transported=origin+Vec(.64f+.32f*sinf(.417f*origin.x),-.429f+a,-.244f+a)*t;
            Vec v=p.screen(transported);
            float size=(1.f+.52f*t)*r.range(.653f,1.617f);
            p.haze(v,colour*(strength/(size*size)),size*v.z);
            if(j%8==0){
                Vec y=origin+Vec(.41f,.46f,.013f)*cosf(t*.661f+origin.x*3.19f);
                y=p.screen(y);
                p.haze(y,champagne*(strength*.151f),y.z*r.range(1.48f,3.532f));
            }
        }
    }
    // The first instant is almost continuous, a fine shimmering fringe.
    // A few longer jets persist after that first heat.
    for(int n=0;n<774;n++){
        Random k(8823+n*177);
        int j=int(k()*float(count-.001f))%count;
        Vec o(points[3*j],points[3*j+1],points[3*j+2]);
        float time=t-(n<302?k.range(-.021f,.19f):k.range(.017f,4.677f));
        float duration=k.range(.32f,1.12f);
        if(time<0.f||time>duration+.21f)continue;
        float theta=k.range(.232f,2.847f);
        if(k()<.269f)theta=-theta;
        float s=k.range(1.77f,7.868f)*(n<302?1.94f:1.41f);
        Vec v=Vec{cosf(theta),sinf(theta),k.range(-.836f,.296f)}*s;
        float d=k.range(.891f,2.35f);
        auto position=[&](float u){
            float g=(1.f-expf(-d*u))/d;
            return o+v*g+Vec(1.316f*u*u,.916f*u*u,-9.81f*(u-g)/d);
        };
        float u=min(time,duration);
        float lifetime=k.range(.087f,.471f);
        Vec colour=mix(Vec(1,.137f,.003f),Vec(1,.513f,.118f),k());
        float strength=k.range(.446f,2.916f);
        float hot=sq(sat((duration-time)/duration));
        if(time<duration){
            p.stroke(position(max(0.f,time-p.sh*.5f)),position(time+p.sh*.5f),.0176f,mix(colour,white,.224f)*strength*(.214f+.786f*hot));
        }
        float at=time;
        Vec prev=position(at);
        for(int i=1;i<=9;i++){
            float prevt=max(.0f,time-i*lifetime/9.f);
            Vec q=position(prevt)+Vec(.233f,-.013f,-.182f)*(time-prevt);
            if(at<duration&&at>0.f&&at>prevt){
                float dy=sq(sat(1.f-(time-prevt)/lifetime));
                p.stroke(prev,q,.012f,colour*(dy*strength*.779f*(.154f+hot)));
            }
            if(prevt<=0.f)break;
            prev=q;at=prevt;
        }
    }
}
"""
def haze(centres):
    global mantle
    import highsky
    gala.core+=gas
    src=highsky.light
    dots=np.ascontiguousarray(centres,dtype='f')
    def coat(f,sh,s,w,h):
        a=src(f,sh,s,w,h)
        func=gala.dll()[0].mantle
        func.restype=None
        func.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_void_p]
        func(a.ctypes.data,a.shape[1],a.shape[0],s,f,sh,len(dots),dots.ctypes.data)
        return a
    highsky.light=coat
def party():
    import pinwheels
    pinwheels.cloud=haze
    burn()

def separate():
    import tinsel
    first=streetlight.web
    def reply():
        first()
        tinsel.release(2)
    streetlight.web=reply
    party()


def stillair():
    # Control. The same heat, spill, close release and ambient smoke.
    # Omit only the letter faces themselves, jets and their luminous wakes.
    # Keep all other falling light, even the fine shower under the date.
    base=streetlight.post.printone
    def ivory(a,f,*rest,**kwargs):
        if f>=240:a=streetlight.post.letter(a,'ivory')
        return base(a,f,*rest,**kwargs)
    streetlight.post.printone=ivory
    def source():
        blaze.light()
        couple()
    blaze.date=source
    import tinsel
    first=streetlight.web
    def reply():
        first()
        tinsel.release(2)
    streetlight.web=reply
    streetlight.cheer()


def warm():
    # Quiet control at the same original depth and projection. Hand-lettered
    # ivory without the coloured fill of the aerial. Keep the common shower.
    def render():
        blaze.light()
        couple()
        m,l=emission('Quiet', 'FFDC9A', 8.47)
        m.cycles.emission_sampling='NONE'
        items=[]
        for shape in hand.ink.values():
            o=mesh('A year', [proj(x,y,blaze.H) for row in shape['edges'] for x,y in row], shape['triangles'],m)
            o.visible_shadow=False;o.visible_diffuse=False
            items.append(o)
        def switch(f,sh):
            for o in items:o.hide_render=f<239.7
        pellicle.frameset.append(switch)
    blaze.date=render
    import tinsel
    first=streetlight.web
    def reply():
        first()
        tinsel.release(2)
    streetlight.web=reply
    streetlight.cheer()

