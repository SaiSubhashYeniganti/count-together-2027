"""Original skyline effects, atmosphere in angular radiance at the camera pupil.
Camera looks up Z, X right and Y down. Lengths in metres and time in seconds.
No per-figure controls. Prior and present light all share the same atmosphere.
The C++ core never reads a file or calls out to a service."""
import ctypes,tempfile,subprocess,sys,os
from pathlib import Path
import numpy as np
from functools import lru_cache
core=r"""
#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <thread>
using namespace std;
namespace sky {
using k32=uint32_t;
using d=double;
constexpr d tau=6.283185307179586;
constexpr float f=363.0222222f;
inline float sat(float x){return max(0.f,min(1.f,x));}
inline float step(float a,float b,float x){float s=sat((x-a)/(b-a));return s*s*(3.f-2.f*s);}
inline float sq(float x){return x*x;}
inline float lerp1(float a,float b,float p){return a+p*(b-a);}
struct Vec{
    float x,y,z;
    constexpr Vec(float a=0,float b=0,float c=0):x(a),y(b),z(c){}
    Vec operator+(Vec v) const{return {x+v.x,y+v.y,z+v.z};}
    Vec operator-(Vec v) const{return {x-v.x,y-v.y,z-v.z};}
    Vec operator*(float v) const{return {x*v,y*v,z*v};}
    Vec operator*(Vec v) const{return {x*v.x,y*v.y,z*v.z};}
    Vec operator/(float v) const{return {x/v,y/v,z/v};}
    Vec& operator+=(Vec v){x+=v.x;y+=v.y;z+=v.z;return *this;}
    float dot(Vec b) const{return x*b.x+y*b.y+z*b.z;}
    float norm2() const{return x*x+y*y+z*z;}
    Vec unit() const{return *this/sqrtf(max(1.e-11f,norm2()));}
};
constexpr Vec gold{1,.254f,.0191f},champagne{1,.469f,.138f},white{1,.798f,.609f};
constexpr Vec lavender{.097f,.0641f,1.f},blood{1.f,.0017f,.027f},lime{.097f,.969f,.67f};
Vec mix(Vec a,Vec b,float p){return a+(b-a)*p;}
struct Random{
    k32 s;
    Random(k32 n):s(n){}
    float operator()(){
        s^=s<<13;s^=s>>17;s^=s<<5;return (s>>8)*(1.f/16777216.f);
    }
    float range(float a,float b){return lerp1(a,b,(*this)());}
    float norm(){return (range(-1.f,1.f)+range(-1.f,1.f)+range(-1.f,1.f))*1.134f;}
    Vec dir(){
        float v=range(-1,1),u=range(0,tau),r=sqrtf(1-v*v);
        return {cosf(u)*r,sinf(u)*r,v};
    }
};
const int k=64;
struct field{
    float n[k*k*k];
    field(){
        Random g(5910421);
        for(auto&v:n)v=g();
    }
    float at(int i,int j,int h)const{return n[(i&63)+((j&63)<<6)+((h&63)<<12)];}
    inline float tri(Vec p)const{
        int i=floorf(p.x),j=floorf(p.y),h=floorf(p.z);
        float a=step(0,1,p.x-i),b=step(0,1,p.y-j),c=step(0,1,p.z-h);
        auto l=[&](int s){
            return lerp1(lerp1(at(i,j,s),at(i+1,j,s),a),lerp1(at(i,j+1,s),at(i+1,j+1,s),a),b);
        };
        return lerp1(l(h),l(h+1),c);
    }
    inline float plume(Vec p)const{
        float t=tri(p);
        p={p.x+p.y*.23f,p.y-.12f*p.x,p.z+2.2f*t};
        return t*.51f+.28f*tri(p*2.141f)+.128f*tri(p*4.476f)+.059f*tri(p*9.62f)+.023f*tri(p*20.47f);
    }
};
const field noise;
constexpr Vec drift{3.176f,-1.412f,1.16f};
struct Light{Vec at,color;float r2;};
struct Moment{float at,dt;Vec o;float speed,glow,life;int count;Vec colour,sparks;float res;int key;};
struct Flight{
    Vec p,v;
    float drag,amount;
    Vec pos(float s)const{
        float j=log1pf(s*drag)/drag;
        return p+v*j+Vec(0,0,-4.70f*s*s/(1.f+s*.17f))+drift*((s-j)*amount);
    }
    Vec speed(float s)const{return v/(1.f+drag*s)+Vec(0,0,-9.4f*s/(1.f+.21f*s))+drift*(1-1.f/(1.f+s*drag));}
};
struct Photo{
    Vec* L;
    int W,H;
    float scale,T,sh;
    vector<Light> lamps;
    vector<Moment> cue;
    void push(float frame,int i,float a,float b,float h,Vec c,int n,float v,float life,float g,float length,Vec other=champagne){
        float at=(frame-240.f)/24.f;
        float t=T-at;
        Vec p={(a-320)*h/f,(b-180)*h/f,h};
        cue.push_back(Moment{at,t,p,v,g,life,n,c,other,length,i});
        if(t+sh*.5f<0.f)return;
        float hot=(.052f+.591f*expf(-21*max(t,0.f)))*step(life*1.17f,life*.18f,t);
        lamps.push_back(Light{p,mix(c,white,.0267f)*(8214.f*hot*g),56.f+sq(min(45.f,t*v*.55f))});
    }
    bool street=false;
    void higher(){
        // Viewed directly upwards. Keep the four great luminous figures clear.
        street=true;
        push(239.92f,207,149,45,196,champagne,193,85,2.49f,.604f,1.17f,gold);
        push(246.601f,761,487,217,184,Vec(1,.235f,.163f),113,48,2.68f,.617f,.826f,champagne);
        push(254.91f,879,411,71,192,white,32,27,1.151f,.119f,.46f,gold);
        push(259.08f,31,184,201,221,champagne,46,26,1.828f,.144f,.487f,white);
        push(266.93f,90,242,247,194,white,41,31,1.422f,.16f,.426f,champagne);
        push(278.91f,132,510,121,231,white,31,37,1.483f,.14f,.399f,gold);
        push(282.44f,231,448,245,199,champagne,118,69,2.373f,.388f,.877f,gold);
        push(290.25f,811,104,57,222,Vec(1,.279f,.131f),83,38,1.71f,.205f,.641f,champagne);
        push(297.33f,531,206,46,190,champagne,127,65,2.492f,.457f,1.19f,gold);
        push(310.36f,321,362,243,223,white,31,26,1.336f,.096f,.44f,champagne);
        push(322.1f,115,496,68,219,champagne,109,56,1.84f,.266f,.745f,gold);
    }
    void distance(){
        street=true;
        push(248.83f,934,397,73,182,white,63,19,1.416f,.085f,.566f,gold);
        push(253.781f,781,170,211,224,champagne,68,17,1.453f,.139f,.364f,white);
        push(283.181f,286,508,125,176,white,48,17,1.449f,.083f,.403f,champagne);
        push(281.317f,518,204,254,211,champagne,67,17,1.574f,.093f,.448f,gold);
        push(294.581f,97,46,89,233,Vec(1,.199f,.074f),27,18,1.517f,.04f,.671f,champagne);
        push(303.733f,267,421,62,191,champagne,62,30,1.937f,.122f,.396f,white);
        push(314.392f,514,367,281,201,white,77,29,1.758f,.136f,.616f,champagne);
    }
    void set(){
        // The dominant event starts just before the first exposure. Other voices
        // join it at different scales, some hidden by the neighbouring roof.
        push(239.678f,128,289,137,179,champagne,238,89,2.19f,1.47f,.47f,gold);
        push(241.19f,317,143,171,157,gold,121,58,2.39f,1.11f,.855f,champagne);
        push(243.18f,120,535,163,171,white,126,59,2.112f,1.19f,.632f,gold);
        push(251.48f,502,387,249,185,Vec(1,.081f,.025f),143,58,1.72f,1.f,.39f,champagne);
        push(258.2f,1921,209,62,164,champagne,133,76,1.81f,.96f,.411f,white);
        push(269.62f,688,475,73,165,lavender,146,46,1.85f,1.42f,.445f,champagne);
        push(274.03f,821,62,124,179,blood,98,43,1.73f,.761f,.17f,white);
        push(284.91f,95,234,203,208,gold,156,71,2.313f,1.24f,.776f,champagne);
        push(289.17f,56,564,217,167,champagne,113,47,2.49f,.833f,.754f,gold);
        push(293.33f,81,372,132,187,white,72,26,1.36f,.729f,.232f,champagne);
        push(300.62f,677,111,202,166,Vec(1,.183f,.059f),113,43,2.116f,.842f,.266f,white);
        push(311.48f,1821,419,181,216,champagne,226,74,2.47f,.98f,.84f,gold);
        push(320.27f,72,297,28,183,white,89,51,1.61f,.86f,.532f,gold);
        push(338.03f,553,169,225,180,champagne,105,43,1.89f,.65f,.363f,gold);
    }
    Vec bounce()const{
        if(T<-.013f)return {};
        float s=max(T,0.f);
        if(street)return Vec(.012f,.029f,.061f)*(.861f+.144f*cosf(4.51f*s))+Vec(.511f,.674f,1.f)*(.133f*expf(-8.116f*s)+.00678f);
        return (mix(white,champagne,.782f)*(.0221f+1.93f*expf(-8.61f*s))
          +Vec(.027f,.181f,1.41f)*(.31f+.051f*cosf(4.57f*s)))*(.59f+.41f*step(5.79f,3.6f,s));
    }
    Vec atmosphere(float x,float y)const{
        Vec ray={x/f,y/f,1.0};Vec view=ray.unit();
        Vec radiance={.000257f,.000413f,.000563f};
        if(T<-.013f)return radiance*(.979f+.039f*noise.tri(ray*3.7f));
        Vec sky=bounce();Vec col;
        // Integrate large old plumes, and the air at the height of the new
        // launches. Sampling is fixed in world space to avoid crawling texture.
        float tau=1.f;
        for(int i=0;i<12;i++){
            float z=78.f+i*13.8f;
            Vec P=ray*z;
            Vec p=(P-drift*(T*(.87f+.17f*cosf(z*.052f))))*.054f;
            p.z+=.153f*T;
            float u=noise.plume(p);
            float dd=step(.367f,.806f,u);
            float dens=(dd*dd*1.276f+.014f)*(.043f+.103f*step(85.f,183.f,z));
            Vec light;
            if(i<7){
                for(int j=-1;j<=1;j++){
                    Vec d=Vec(119.f*j,0,201.f)-P;
                    float d2=d.norm2()+92.f;
                    float f=1.041616f-.408f*d.dot(view)/sqrtf(d2);
                    light+=sky*(2712.f/(d2*f*sqrtf(f)));
                }
            }else{
                light+=sky*.411f;
            }
            for(const Light& a:lamps){
                Vec d=a.at-P;
                float d2=d.norm2()+a.r2;
                float f=1.071f-.533f*d.dot(view)/sqrtf(d2);
                light+=a.color*((street?.134f:1.f)/(d2*f*sqrtf(f)));
            }
            float dep=1.f-expf(-dens/view.z);
            col+=light*(dep*tau);
            tau*=1.f-dep;
        }
        if(street){
            float haze=noise.plume(ray*4.83f-drift*T*.056f);
            float deep=step(.32f,.74f,haze);
            Vec evening=Vec(.039f,.067f,.125f);
            return radiance+sky*.091f+col*( .098f+1.47f*deep)+evening*(.043f+.192f*deep);
        }
        return radiance+sky*.341f+col;
    }
    void cloud(int threads){
        // Haze has a low spatial bandwidth independent of particle sampling.
        int div=max(1,int(scale));
        int a=W/div+2,b=H/div+2;
        vector<Vec> volume(a*b);vector<thread> work;
        for(int j=0;j<threads;j++)work.emplace_back([&,j](){
            for(int y=j;y<b;y+=threads){
                for(int x=0;x<a;x++)volume[y*a+x]=atmosphere((x*div+.5f-W*.5f)/scale,(y*div+.5f-H*.5f)/scale);
            }
        });
        for(auto& v:work)v.join();
        for(int i=0;i<H;i++)for(int j=0;j<W;j++){
            int a0=j/div,b0=i/div,k=b0*a+a0;
            float u=(j-a0*div)/float(div),v=(i-b0*div)/float(div);
            L[i*W+j]=mix(mix(volume[k],volume[k+1],u),mix(volume[k+a],volume[k+a+1],u),v);
        }
    }
    Vec screen(Vec p)const{
        float d=scale*f/max(1.f,p.z);
        return Vec(p.x*d+.5f*W-.5f,p.y*d+.5f*H-.5f,d);
    }
    void haze(Vec p,Vec power,float r){
        float x=p.x,y=p.y;
        float h=3.37f*r;
        int xl=max(0,int(floorf(x-h))),xr=min(W-1,int(ceilf(x+h)));
        int yl=max(0,int(floorf(y-h))),yr=min(H-1,int(ceilf(y+h)));
        float a=-.5f/(r*r);
        for(int j=yl;j<=yr;j++){
            Vec g=power*expf(a*sq(j-y));
            for(int i=xl;i<=xr;i++)L[j*W+i]+=g*expf(a*sq(i-x));
        }
    }
    void stroke(Vec u,Vec v,float metres,Vec p){
        // Radius in metres. Energy per path unaffected by the subdivision.
        Vec a=screen(u),b=screen(v);
        float r=sqrtf(sq((a.z+b.z)*.5f*metres)+sq(.196f*scale));
        float l=sqrtf(sq(a.x-b.x)+sq(a.y-b.y));
        int m=max(1,int(1.f+l/max(r*1.08f,.726f)));
        Vec z=p*(.15915494f*scale*scale/(r*r*m));
        for(int i=0;i<m;i++)haze(mix(a,b,(i+.5f)/m),z,r);
    }


    void sparks(const Moment& event){
        const float elapsed=event.dt;
        if(elapsed<-.5f*sh||elapsed>event.life*1.53f+event.res+.471f)return;
        Random r(event.key*821+(event.key%19)*2903);
        Vec burst=screen(event.o);
        if(elapsed<.852f){
            float u=max(0.f,elapsed);
            float strength=event.glow*expf(-13.4f*u);
            if(strength>.0003f){
                Vec radiance=mix(white,event.colour,.99f)*strength;
                haze(burst,radiance*21.5f,(6.3f+u*16.f)*scale);
                haze(burst,radiance*2.73f,(22.43f+u*21.f)*scale);
                haze(burst,radiance*411.f,1.24f*scale);
            }
        }
        for(int i=0;i<event.count;i++){
            float birth=r.range(-.00371f,.0183f);
            float age=elapsed-birth;
            float k=r.range(.55f,1.63f);
            float speed=event.speed*(1.f+.125f*r.norm());
            float radius=r.range(.061f,.233f);
            float fuel=event.life*r.range(.562f,1.365f);
            float burn1=r.range(.533f,1.569f);
            float power=r.range(1.026f,3.914f)*(r()>.881f?2.4f:.86f);
            float stream=event.res*r.range(.681f,1.084f);
            float lag=r.range(.732f,1.231f);
            float cycle=r.range(19.f,48.f);
            float seed=r.range(0,tau);
            Vec colour0=mix(event.colour,event.sparks,r()>.746f?.742f:r.range(.014f,.29f));
            Vec colour=mix(colour0,white,r.range(.0f,.22f));
            float fade=r.range(.444f,.886f);
            Vec vel=r.dir()*speed+Vec(.43f,-.67f,4.46f);
            Flight a{event.o,vel,k,r.range(.17f,.57f)};
            if(age<-.5f*sh||age>fuel+stream+.413f)continue;
            auto light=[&](float v){
                float phase=v/fuel;
                float y=powf(sat(1.02f-phase),burn1)*(.943f+.12f*cosf(seed+cycle*v));
                return mix(colour,colour0,step(.3f,fade,phase))*(power*y*event.glow);
            };
            float low=max(0.f,age-.5f*sh),high=age+.5f*sh;
            if(low<fuel&&high>0.f){
                Vec p=a.pos(low),q=a.pos(high);
                Vec I=light((low+high)*.5f)*((high-low)/sh*38.731f);
                stroke(p,q,radius,I);
                stroke(p,q,radius*2.81f,I*.192f);
            }
            // Traces contain the past position of hot gas, dimming as it
            // entrains the wind. The star retains momentum and pulls ahead.
            if(low<.00001f)continue;
            int n=1+int(stream/.0123f);
            float ds=stream/n;
            Vec end=a.pos(low);
            for(int j=1;j<=n;j++){
                float interval=min(j*ds,low);
                float u=min(low,ds*(j-.5f));
                float past=low-u;
                Vec p=a.pos(low-interval)+drift*(interval*.592f)+Vec(0,0,-3.14f*sq(interval));
                float flicker=.63f+.319f*cosf(past*191.4f+seed);
                Vec glow=light(past)*mix(white,gold,sat(.41f+u/stream))*powf(sat(1-u/stream),2.719f);
                if(past<fuel){
                    stroke(p,end,radius*(.638f+.87f*u/stream),
                        glow*(ds*429.f*lag*flicker*sat((low-interval+ds)/ds)));
                }
                end=p;
                if(interval>=low)break;
            }
            Random leak((i+11)*8192+event.key);
            for(int j=0;j<79;j++){
                float a0=fuel*sq(leak());
                float life=leak.range(.113f,.532f),time=age-a0;
                Vec shoot=leak.dir()*leak.range(.021f,.974f);
                float follow=leak.range(.03f,.573f);
                float watt=leak.range(.89f,5.72f);
                if(time>life+.5f*sh||time<-.5f*sh)continue;
                Flight g{a.pos(a0),a.speed(a0)*follow+shoot,3.41f,.71f};
                float b=max(0.f,time-.5f*sh),c=min(life,time+.5f*sh);
                Vec p=g.pos(b),q=g.pos(c);
                Vec I=mix(event.sparks,gold,sat(time/life))*(power*watt*sq(sat(1-time/life))*((c-b)/sh));
                stroke(p,q,radius*.358f,I);
            }
            // A small density deposit expands and catches both this flash
            // and distant light. Older plumes receive light from exhaust.
            Random smoke(881*(i+9201)+event.key);
            if(smoke()<.17f &&age>0){
                for(int j=0;j<10;j++){
                    float f0=smoke.range(.011f,1.f);
                    float born=f0*fuel*.57f;
                    float s=age-born;
                    Vec wobble=smoke.dir()*.243f;
                    if(s<0)continue;
                    Vec world=a.pos(born)+drift*(.86f*s)+wobble*(1.f+s);
                    Vec p=screen(world);
                    float rad=.493f+s*2.43f;
                    Vec I;
                    for(auto& l:lamps)I+=l.color/((l.at-world).norm2()+l.r2);
                    haze(p,(I+gold*.031f)*(.0183f/(.25f+rad*rad)),p.z*rad);
                }
            }
        }
    }
};
}
extern "C" void render(float*out,int w,int h,float samples,float frame,float shutter,int nt,int part){
    sky::Photo p;
    p.L=(sky::Vec*)out;p.W=w;p.H=h;p.scale=samples;p.T=(frame-240.f)/24.f;p.sh=shutter/24.f;
    if(part>=8){p.distance();part-=8;}else if(part>=4){p.higher();part-=4;}else p.set();
    if(part!=2)p.cloud(nt);
    if(part!=1)for(auto& z:p.cue)p.sparks(z);
}
"""
@lru_cache(1)
def dll():
    cache=tempfile.TemporaryDirectory(prefix='perspective')
    suffix='.dylib' if sys.platform=='darwin' else '.so'
    path=Path(cache.name)/('colour'+suffix)
    cc='clang++' if sys.platform=='darwin' else 'g++'
    s=subprocess.run([cc,'-std=c++17','-O3','-ffast-math','-pthread','-shared','-fPIC','-o',str(path),'-x','c++','-'],input=core.encode(),capture_output=True)
    if s.returncode:raise RuntimeError(s.stderr.decode()[:1300])
    lib=ctypes.CDLL(str(path))
    lib.render.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_float,ctypes.c_int,ctypes.c_int]
    lib.render.restype=None
    return lib,cache
def radiance(frame,sh=.424,factor=2,w=704,h=430,part=0):
    a=np.zeros((h*factor,w*factor,3),dtype=np.float32)
    dll()[0].render(a.ctypes.data,a.shape[1],a.shape[0],factor,frame,sh,4 if sys.platform=='darwin' else 3,part)
    assert np.isfinite(a).all() and a.min()>=0.
    return a
if __name__=='__main__':
    import time
    for f in [239,240,248,268,271,307,333,348]:
        t=time.monotonic()
        a=radiance(f)
        print(f,round(time.monotonic()-t,3),np.round(np.percentile(a[144:512:2,193:1211:2,1],[2,25,50,75,98,100]),3),flush=True)
