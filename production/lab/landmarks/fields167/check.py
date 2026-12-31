"""Modal GPU only. Run from Production/Midnight after print167/nativefinish.py.

Read each native picture once per medium. Preserve all pixel and field histories
through the five joins and the hypothetical restart. The old 360p diagnostic
fields are tripled in each dimension. All translations are at one HD pixel.
No playback, image output, or certification.
"""
import ctypes as C
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as Q
import gzip
import hashlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path as P
import re
import subprocess as sp
import sys
import time


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def identity():
    uid = os.getenv("NY27_CLOUD_GPU", "")
    task = os.getenv("MODAL_TASK_ID", "")
    job = os.getenv("NY27_JOB_ID", "")
    require(sys.platform == "linux" and os.getenv("NY27_PROVIDER") == "Modal"
            and task.strip() and job and P("/dev/nvidiactl").is_char_device()
            and re.fullmatch(r"GPU-[0-9a-fA-F-]{36}", uid),
            "No verified Modal GPU. Stop and notify owner.")
    rows = sp.check_output(["nvidia-smi", "--query-gpu=uuid,name,driver_version",
                            "--format=csv,noheader"], text=True).splitlines()
    require(len(rows) == 1, "Expected exactly one assigned Modal GPU")
    found, name, driver = [s.strip() for s in rows[0].split(",", 2)]
    require(found == uid and "NVIDIA" in name, "Modal device changed")
    info = dict(provider="Modal", gpu=uid, task=task, job_id=job, card=name, driver=driver)
    if os.getenv("NY27_REQUEST_FILE"):
        info["request_sha256"] = sha(P(os.environ["NY27_REQUEST_FILE"]))
    return info


WORKER = identity()
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
import cv2
import numpy as np
cv2.setNumThreads(1)

W, H, N, RATE = 1920, 1080, 432, 24
PIX = W*H
TICKS = N+RATE
JOINS = [120, 144, 192, 240, 336]
BEATS = list(range(24, 337, 24)) + [355, N]
TRACKS = ["srgb_light", "srgb_red", "sdr_1886_light", "red_boundary_watch", "tvred", "tvbound"]
FIELDS = [(1920, 1080), (639, 480), (318, 240), (312, 234), (300, 225), (288, 216)]
FLOORS = [w*h//4+1 for w, h in FIELDS]
METRICS = ["instant", "at_least_4", "at_least_7", "dense_ticks", "sustained_4_ticks"]
REGIONS = {
    "left96": (53, 135, 96, 72), "left100": (49, 134, 100, 75),
    "ten106": (263, 144, 106, 80), "ten96": (268, 148, 96, 72),
    "nine106": (267, 138, 106, 80), "nine96": (272, 142, 96, 72),
    "pane": (391, 245, 106, 80), "lower": (147, 280, 106, 80),
    "centre": (195, 140, 250, 75), "left_a": (57, 136, 96, 72),
    "left_b": (58, 135, 96, 72), "left_c": (48, 129, 106, 80),
    "paper": (367, 236, 106, 80), "wheel": (444, 176, 106, 80),
    "smoke": (65, 14, 106, 80), "whole": (0, 0, 640, 360),
}
REGIONS = {name: tuple(3*z for z in box) for name, box in REGIONS.items()}
ORDER = P("records/hdorder167.json")
VOLUME = P("/export167")
BASE = P("records/release167")
MOVIE, PRINT = BASE/"167.mp4", BASE/"report.json"
OUT = P("records/fields167")
FILTER = ("zscale=matrixin=709:matrix=gbr:rangein=limited:range=full:"
          "chromalin=left:filter=spline36,format=gbrp16le")
WARNING = ("Rapid brightness and colour changes, fireworks and a large bright transition at "
           "14 seconds. Preserve the owner-only, single manual start restriction. Disable "
           "autoplay, replay and looping. No simultaneous motion comparison or sharing.")
LIMITS = ("Numerical prompts for independent review only. No viewing permission or safety, "
          "compliance, photography, rights or release finding. No device playback, pattern "
          "analysis, viewing geometry, motion compensation, human response or sound review. "
          "An isolated change or pooled activity can cross a prompt. A search without a "
          "prompt cannot establish safety. Reassess other outputs separately.")


# One word holds three integral images. A whole HD picture has fewer than 2^21
# pixels, so the sums cannot carry into a neighbouring channel. All colour,
# luminance and threshold comparisons use double precision without fast math.
CUDA = r"""
typedef unsigned long long U;
typedef unsigned int I;
typedef unsigned char B;
constexpr int W=1920,H=1080,P=W*H;
constexpr I ALL=0xffffffffu, M24=0xffffffu;
constexpr double EPS=1e-12,D=.1-EPS;
constexpr U MASK=(1ull<<21)-1;
__device__ __constant__ int widths[6]={1920,639,318,312,300,288};
__device__ __constant__ int heights[6]={1080,480,240,234,225,216};

// Largest count, then earliest upper-left position in raster order.
__device__ __forceinline__ void peak(U* p,I n,int i) {
    I m=__reduce_max_sync(ALL,n);
    if(!m) return;
    I eq=__ballot_sync(ALL,n==m);
    if((i&31)==0) {
        U c=((U)m<<21)|(P-i-__ffs(eq));
        if(c>*((volatile U*)p)) atomicMax(p,c);
    }
}
__device__ __forceinline__ void tally(U* p,bool hit) {
    I n=__popc(__ballot_sync(ALL,hit));
    if(n && !(threadIdx.x&31)) atomicAdd(p,(U)n);
}
__device__ __forceinline__ void save(int layer,int i,bool up,bool down,
        I count,I fresh,B* masks,U* out) {
    U* q=out+layer*8;
    tally(q,up); tally(q+1,down); tally(q+3,count<7 && fresh>=7);
    I combined=count>fresh ? count : fresh;
    peak(q+2,combined,i);
    masks[layer*P+i]=(up||down)|((combined>=4)<<1)|((combined>=7)<<2);
}
struct Red { I sat,qualified,boundary; int dir,last; };
struct Light { double lo,hi; int dir; I events; };

extern "C" __global__ void colour(const B* pixels,int src,const double* lut,int t,
        double* Y,double* uv,Red* state,B* masks,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    int m=blockIdx.y;
    const unsigned short* gbr=(const unsigned short*)pixels;
    lut+=m*65536;
    double r=lut[src?pixels[3*i]*257:gbr[2*P+i]];
    double g=lut[src?pixels[3*i+1]*257:gbr[i]];
    double b=lut[src?pixels[3*i+2]*257:gbr[P+i]];
    Y[(m*25+t%25)*P+i]=.2126*r+.7152*g+.0722*b;
    double sum=r+g+b;
    bool red=sum>0 && r>=.8*sum;
    double X=.4124564*r+.3575761*g+.1804375*b;
    double y=.2126729*r+.7151522*g+.0721750*b;
    double Z=.0193339*r+.1191920*g+.9503041*b;
    double d=X+15*y+3*Z;
    double u=d>0 ? 4*X/d : .19783981, v=d>0 ? 9*y/d : .46833631;
    uv+=m*50*P+i;
    int s=m*P+i;
    Red a={0,0,0,0,0};
    if(t) {
        a=state[s];
        bool was=(a.sat&1)!=0,hit=false;
        // The last crossing is a possible endpoint. Earlier samples are not.
        if((red && a.dir<=0)||(!red && a.dir>=0)) {
            int l=t-a.last; if(l>24) l=24;
            I candidates=(red ? ~a.sat : a.sat)&((1u<<l)-1);
            while(candidates) {
                int lag=__ffs(candidates), slot=(t-lag)%25;
                double du=u-uv[slot*P], dv=v-uv[(25+slot)*P];
                if(du*du+dv*dv>.2*.2+EPS) {hit=true;break;}
                candidates&=candidates-1;
            }
        }
        if(hit) {a.last=t; a.dir=red?1:-1;}
        a.qualified=((a.qualified<<1)|hit)&M24;
        a.boundary=((a.boundary<<1)|(was!=red))&M24;
        save(m?4:1,i,red&&hit,!red&&hit,__popc(a.qualified),0,masks,out);
        save(m?5:3,i,red&&!was,!red&&was,__popc(a.boundary),0,masks,out);
    }
    a.sat=((a.sat<<1)|red)&M24;
    state[s]=a;
    uv[(t%25)*P]=u; uv[(25+t%25)*P]=v;
}

__device__ int reflect(int x,int n) {
    return x<0?-x:(x>=n?2*n-2-x:x);
}
extern "C" __global__ void blur(double* Y,int t) {
    int i=blockIdx.x*blockDim.x+threadIdx.x, m=blockIdx.y;
    int x=i%W,y=i/W;
    double* src=Y+(m*25+t%25)*P;
    double small=0,large=0;
    for(int a=-2;a<=2;++a) {
        int row=reflect(y+a,H)*W;
        for(int b=-2;b<=2;++b) {
            double v=src[row+reflect(x+b,W)];
            large+=v;
            if(a>=-1&&a<=1&&b>=-1&&b<=1) small+=v;
        }
    }
    src[(2+m)*25*P+i]=small/9;
    src[(3+m)*25*P+i]=large/25;
}
__device__ __forceinline__ int excursion(double y,double& lo,double& hi,int& dir) {
    bool up=dir<=0 && lo<.8 && y-lo>=D;
    bool dn=dir>=0 && y<.8 && hi-y>=D;
    if(up) dir=1;
    if(dn) dir=-1;
    lo=(dn || y<lo)?y:lo;
    hi=(up || y>hi)?y:hi;
    return (int)up-(int)dn;
}
extern "C" __global__ void light(const double* Y,int t,Light* state,I* rises,
        B* masks,B* rawfresh,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x,l=blockIdx.y,s=l*P+i;
    Y+=l*25*P+i;
    double y=Y[(t%25)*P];
    if(!t) {
        state[s]=Light{y,y,0,0};
        if(!l) rises[i]=0;
        return;
    }
    Light a=state[s];
    int step=excursion(y,a.lo,a.hi,a.dir);
    a.events=((a.events<<1)|(step!=0))&M24;
    state[s]=a;
    I count=__popc(a.events),fresh=count;
    if(t>24) {
        int start=(t-24)%25;
        double lo=Y[start*P],hi=lo;
        int dir=0;
        fresh=0;
        #pragma unroll 4
        for(int k=1;k<=24;k++) {
            int slot=start+k; if(slot>=25) slot-=25;
            fresh+=excursion(Y[slot*P],lo,hi,dir)!=0;
        }
    }
    if(l<2) {
        if(!l) rises[i]=((rises[i]<<1)|(step>0))&M24;
        save(l*2,i,step>0,step<0,count,fresh,masks,out);
        rawfresh[s]=fresh>=7;
    } else {
        // Layers 6/7 = sRGB 3/5. Layers 8/9 = power 2.4 3/5.
        masks[(l+4)*P+i]=(fresh>=7)|(((fresh>=7)||(count>=7))<<1);
    }
}

// All 1..24 lag pairs in both directions. Total counts permit exact pruning
// when even the entire mask cannot exceed a field's quarter-area threshold.
extern "C" __global__ void lags(const double* Y,int t,B* masks,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x, l=blockIdx.y;
    double now=Y[(t%25)*P+i],past=Y[((t-l-1)%25)*P+i];
    bool up=now-past>=D && past<.8,down=past-now>=D && now<.8;
    masks[(10+l)*P+i]=up|(down<<1);
    tally(out+400+2*l,up); tally(out+401+2*l,down);
}
__device__ __forceinline__ bool skip(int layer,const U* out) {
    return layer>=10 && out[400+2*(layer-10)]<=15552 && out[401+2*(layer-10)]<=15552;
}
__device__ __forceinline__ U warpSum(U a) {
    int lane=threadIdx.x&31;
    for(int k=1;k<32;k*=2) {
        U b=__shfl_up_sync(ALL,a,k);
        if(lane>=k) a+=b;
    }
    return a;
}
extern "C" __global__ void rows(const B* masks,const B* rawfresh,U* table,const U* out) {
    int l=blockIdx.y;
    if(skip(l,out)) return;
    int tx=threadIdx.x,warp=tx/32,lane=tx&31;
    int pos=blockIdx.x*W+tx*4,base=l*P+pos;
    __shared__ U sums[15];
    U partial[4],sum=0;
    #pragma unroll
    for(int j=0;j<4;j++) {
        U v=masks[base+j];
        if(l==6||l==8) v|=(U)rawfresh[((l-6)/2)*P+pos+j]<<2;
        sum+=(v&1)|((v&2)<<20)|((v&4)<<40);
        partial[j]=sum;
    }
    U inclusive=warpSum(sum);
    if(lane==31) sums[warp]=inclusive;
    __syncthreads();
    if(!warp) {
        U a=lane<15?sums[lane]:0;
        U s=warpSum(a);
        if(lane<15) sums[lane]=s-a;
    }
    __syncthreads();
    U before=inclusive-sum+sums[warp];
    #pragma unroll
    for(int j=0;j<4;j++) table[base+j]=before+partial[j];
}
extern "C" __global__ void columns(U* table,const U* out) {
    int l=blockIdx.y;
    if(skip(l,out)) return;
    int x=blockIdx.x*blockDim.x+threadIdx.x;
    table+=l*P+x;
    U sum=0;
    #pragma unroll 8
    for(int y=0;y<H;y++) {
        sum+=table[y*W];
        table[y*W]=sum;
    }
}
__device__ __forceinline__ U rect(const U* table,int x,int y,int w,int h) {
    int e=(y+h-1)*W+x+w-1;
    U a=table[e];
    if(x) a-=table[e-w];
    if(y) a-=table[e-W*h];
    if(x && y) a+=table[e-W*h-w];
    return a;
}
extern "C" __global__ void fields(const U* table,int t,I* dense,unsigned short* runs,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x,x=i%W,y=i/W,l=blockIdx.z,j=blockIdx.y;
    int w=widths[j],h=heights[j];
    if(y>H-h || (x&~31)>W-w) return;
    U q=x<=W-w ? rect(table+l*P,x,y,w,h):0;
    I a=q&MASK,b=(q>>21)&MASK,c=q>>42;
    int s=(l*6+j)*P+i;
    U* dst=out+64+(l*6+j)*5;
    peak(dst,a,i); peak(dst+1,b,i); peak(dst+2,c,i);
    if(l<6) {
        I limit=w*h/4;
        I bits=(((t>1?dense[s]:0)<<1)|(a>limit))&M24;
        I n=(b>limit)?(t>1?runs[s]+1:1):0;
        dense[s]=bits; runs[s]=n;
        peak(dst+3,__popc(bits),i);
        peak(dst+4,n,i);
    }
}

// For each field placement and direction retain the latest qualifying
// start+1. Opposite intervals may share an endpoint. All history indices
// followed by the search are inside the 25-sample ring.
extern "C" __global__ void opposing(const U* table,int t,I* history,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x,x=i%W,y=i/W,j=blockIdx.y;
    int w=widths[j],h=heights[j],cut=w*h/4;
    if(y>H-h || (x&~31)>W-w) return;
    history+=j*25*P+i;
    int best=0;
    if(x<=W-w) {
        I prev=t>1 ? history[((t-1)%25)*P] : 0;
        int up=prev&65535,down=prev>>16;
        int last=t<24?t:24;
        for(int l=0;l<last;l++) {
            int start=t-l;
            if(up>=start&&down>=start) break;
            bool a=up<start && out[400+2*l]>cut;
            bool b=down<start && out[401+2*l]>cut;
            if(!a&&!b) continue;
            U q=rect(table+(10+l)*P,x,y,w,h);
            if(a&&(q&MASK)>cut) up=start;
            if(b&&((q>>21)&MASK)>cut) down=start;
        }
        history[(t%25)*P]=up|(down<<16);
        for(int sign=0;sign<2;sign++) {
            int k=(sign?down:up)-1,count=0;
            while(k>=t-last) {
                count++;
                if(k==t-last) break;
                I state=history[(k%25)*P];
                k=(int)((state>>((sign^(count&1))*16))&65535)-1;
            }
            if(count>best) best=count;
        }
    }
    peak(out+384+j,best,i);
}

// The first fifteen boxes have local direction histories. The whole field
// needs a mean only, as its absolute counts are already in the trace.
extern "C" __global__ void localStats(const int* regions,const Light* state,const I* rises,
        const B* masks,const B* rawfresh,const double* Y,int t,U* out) {
    int i=blockIdx.x*blockDim.x+threadIdx.x,j=blockIdx.y;
    const int* r=regions+4*j;
    int size=r[2]*r[3];
    if((i&~31)>=size) return;
    int k=(r[1]+i/r[2])*W+r[0]+i%r[2];
    U* q=out+512+128*j;
    double a=i<size?Y[(t%25)*P+k]:0;
    for(int d=16;d;d/=2) a+=__shfl_down_sync(ALL,a,d);
    if(!(i&31)) atomicAdd((double*)(q+100),a);
    if(!t || size==P) return;
    bool recurrent=i<size && (masks[k]&4);
    tally(q+96,recurrent);
    tally(q+97,i<size && rawfresh[k]);
    I up=i<size?rises[k]:0,down=i<size?state[k].events & ~up:0;
    for(int l=0;l<24 && l<t;l++) {
        bool u=(up>>l)&1,d=(down>>l)&1;
        tally(q+l,u); tally(q+l+24,d);
        tally(q+l+48,u&&recurrent); tally(q+l+72,d&&recurrent);
    }
}
"""


class Device:
    """Minimal driver binding using the NVRTC wheel, with no CUDA toolkit path."""
    def __init__(self):
        self.driver = C.CDLL("libcuda.so.1")
        self.fn = {}
        self.buffers = []
        self.bytes = 0
        self.call("cuInit", 0)
        dev = C.c_int()
        self.call("cuDeviceGet", C.byref(dev), 0)
        uid = C.create_string_buffer(16)
        self.call("cuDeviceGetUuid", uid, dev)
        require(uid.raw.hex() == WORKER["gpu"][4:].replace("-", "").lower(), "CUDA UUID mismatch")
        self.ctx = C.c_void_p()
        self.call("cuDevicePrimaryCtxRetain", C.byref(self.ctx), dev)
        self.call("cuCtxSetCurrent", self.ctx)
        dist = metadata.distribution("nvidia-cuda-nvrtc-cu12")
        library = next(x for x in dist.files if x.name.startswith("libnvrtc.so.12"))
        compiler = C.CDLL(str(dist.locate_file(library)))
        self.version = dist.version
        program = C.c_void_p()
        require(compiler.nvrtcCreateProgram(C.byref(program), CUDA.encode(), b"fields.cu",
                                            0, None, None) == 0, "NVRTC initialization")
        args = (C.c_char_p*3)(b"--std=c++14", b"--gpu-architecture=compute_80", b"--fmad=false")
        rc = compiler.nvrtcCompileProgram(program, len(args), args)
        n = C.c_size_t()
        if rc:
            compiler.nvrtcGetProgramLogSize(program, C.byref(n))
            log = C.create_string_buffer(n.value)
            compiler.nvrtcGetProgramLog(program, log)
            raise RuntimeError("NVRTC failed "+log.value.decode(errors="replace"))
        require(compiler.nvrtcGetPTXSize(program, C.byref(n)) == 0, "PTX size")
        ptx = C.create_string_buffer(n.value)
        require(compiler.nvrtcGetPTX(program, ptx) == 0, "PTX output")
        compiler.nvrtcDestroyProgram(C.byref(program))
        self.module = C.c_void_p()
        self.call("cuModuleLoadData", C.byref(self.module), ptx)

    def call(self, name, *args):
        status = getattr(self.driver, name)(*args)
        if status:
            msg = C.c_char_p()
            self.driver.cuGetErrorString(status, C.byref(msg))
            raise RuntimeError(f"CUDA {name} returned {status} {msg.value!r}")

    def alloc(self, size):
        ptr = C.c_void_p()
        self.call("cuMemAlloc_v2", C.byref(ptr), C.c_size_t(size))
        self.buffers.append(ptr)
        self.bytes += size
        return ptr

    def put(self, dst, a):
        if isinstance(a, bytes):
            self.call("cuMemcpyHtoD_v2", dst, C.c_char_p(a), C.c_size_t(len(a)))
        else:
            require(a.flags.c_contiguous, "Expected a contiguous picture")
            self.call("cuMemcpyHtoD_v2", dst, C.c_void_p(a.ctypes.data), C.c_size_t(a.nbytes))

    def constant(self, a):
        ptr = self.alloc(a.nbytes)
        self.put(ptr, a)
        return ptr

    def launch(self, name, grid, block, *args):
        if name not in self.fn:
            func = C.c_void_p()
            self.call("cuModuleGetFunction", C.byref(func), self.module, name.encode())
            self.fn[name] = func
        values = [C.c_int(a) if isinstance(a, int) else a for a in args]
        params = (C.c_void_p*len(values))(*[C.addressof(a) for a in values])
        self.call("cuLaunchKernel", self.fn[name], *grid, block, 1, 1, 0, None, params, None)


class Scan:
    def __init__(self):
        d = self.dev = Device()
        u = np.arange(65536, dtype=np.float64)/65535
        self.lut = d.constant(np.stack((np.where(u<=.04045, u/12.92, ((u+.055)/1.055)**2.4), u**2.4)))
        self.regions = d.constant(np.asarray(list(REGIONS.values()), dtype=np.int32))
        self.raw = d.alloc(6*PIX)
        self.y = d.alloc(6*25*PIX*8)
        self.uv = d.alloc(2*2*25*PIX*8)
        self.red = d.alloc(2*PIX*20)
        self.light = d.alloc(6*PIX*24)
        self.rises = d.alloc(PIX*4)
        self.masks = d.alloc(34*PIX)
        self.fresh = d.alloc(2*PIX)
        self.table = d.alloc(34*PIX*8)
        self.dense = d.alloc(36*PIX*4)
        self.runs = d.alloc(36*PIX*2)
        self.history = d.alloc(6*25*PIX*4)
        self.result = d.alloc(4096*8)
        print("CHECKPOINT fields CUDA", d.version, d.bytes, "bytes", flush=True)

    def frame(self, src, t, raw):
        d = self.dev
        out = self.result
        blocks = PIX//256
        d.put(self.raw, raw)
        d.call("cuMemsetD8_v2", out, 0, C.c_size_t(4096*8))
        d.launch("colour", (blocks, 2, 1), 256, self.raw, int(src), self.lut, t,
                 self.y, self.uv, self.red, self.masks, out)
        d.launch("blur", (blocks, 2, 1), 256, self.y, t)
        d.launch("light", (blocks, 6, 1), 256, self.y, t, self.light, self.rises,
                 self.masks, self.fresh, out)
        if t:
            n = min(t, RATE)
            d.launch("lags", (blocks, n, 1), 256, self.y, t, self.masks, out)
            d.launch("rows", (H, 10+n, 1), 480, self.masks, self.fresh, self.table, out)
            d.launch("columns", (W//128, 10+n, 1), 128, self.table, out)
            d.launch("fields", (blocks, 6, 10), 256, self.table, t, self.dense, self.runs, out)
            d.launch("opposing", (blocks, 6, 1), 256, self.table, t, self.history, out)
        d.launch("localStats", (blocks, len(REGIONS), 1), 256, self.regions, self.light,
                 self.rises, self.masks, self.fresh, self.y, t, out)
        result = np.empty(4096, dtype=np.uint64)
        d.call("cuMemcpyDtoH_v2", C.c_void_p(result.ctypes.data), out, C.c_size_t(result.nbytes))
        return result


def clock():
    def probe(*args):
        proc = sp.run(["ffprobe", "-v", "error", "-select_streams", "v", *args, "-of", "json",
                       str(MOVIE)], check=True, capture_output=True)
        require(not proc.stderr, proc.stderr)
        return json.loads(proc.stdout)

    tags = dict(width=W, height=H, pix_fmt="yuv420p", color_range="tv", color_space="bt709",
                color_transfer="iec61966-2-1", color_primaries="bt709", chroma_location="left")
    names = ",".join(tags)
    fields = ("stream=codec_name,field_order,sample_aspect_ratio,time_base,avg_frame_rate,"
              "r_frame_rate,start_pts,duration_ts,nb_frames,"+names+":stream_side_data=rotation:"
              "frame=pts,duration,pkt_duration,interlaced_frame,repeat_pict,"+names+
              ":frame_side_data=rotation")
    data = probe("-show_streams", "-show_frames", "-show_entries", fields)
    stream, = data["streams"]
    tb = Q(stream["time_base"])
    require(stream["codec_name"] == "h264" and stream["field_order"] == "progressive"
            and stream.get("sample_aspect_ratio") in (None, "N/A", "1:1")
            and int(stream["nb_frames"]) == len(data["frames"]) == N
            and int(stream["start_pts"]) == 0 and int(stream["duration_ts"])*tb == 18
            and Q(stream["avg_frame_rate"]) == Q(stream["r_frame_rate"]) == RATE, "Video stream")
    for k, item in enumerate([stream, *data["frames"]], -1):
        require(all(item.get(key) == expected for key, expected in tags.items())
                and not any(float(row.get("rotation", 0)) for row in item.get("side_data_list", [])),
                f"Frame tags at {k}")
        if k >= 0:
            lengths = {int(item[name])*tb for name in ("duration", "pkt_duration") if name in item}
            require(lengths == {Q(1, RATE)} and int(item["pts"])*tb == Q(k, RATE)
                    and item["interlaced_frame"] == item["repeat_pict"] == 0, f"Frame timing {k}")
    packets = probe("-show_packets", "-show_entries", "packet=pts,dts,duration")["packets"]
    require(len(packets) == N and all(int(a["dts"]) < int(b["dts"])
            for a, b in zip(packets, packets[1:])), "Video packet sequence")
    for k, pkt in enumerate(sorted(packets, key=lambda row: int(row["pts"]))):
        require(int(pkt["pts"])*tb == Q(k, RATE) and int(pkt["duration"])*tb == Q(1, RATE),
                f"Packet timing {k}")
    return stream


def sources(report):
    order = json.loads(ORDER.read_bytes())
    require(report["order_sha256"] == sha(ORDER) and report["provider"] == "Modal"
            and report["complete"] and report["all_positions_and_pts_verified"]
            and report["all_segment_decodes_match"] and report["movie_sha256"] == sha(MOVIE)
            and (report["width"], report["height"], report["frames"], report["fps"],
                 report["seconds"]) == (W, H, N, RATE, 18), "Final print receipt")
    records = []
    for item, seg in zip(order, report["segments"], strict=True):
        job, start, stop = item["job"], item["first"], item["stop"]
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,126}", job)
                and start == len(records) and start < stop <= N
                and (job, start, stop) == (seg["tag"], seg["first"], seg["stop"]), "Segment order")
        root = VOLUME/job
        meta = (root/"seg.json").read_bytes()
        require(digest(meta) == report["source_receipts"][job]["meta_sha"], "Segment metadata")
        for k, rgb, row in zip(range(start, stop), seg["native_rgb_sha256"],
                               json.loads(meta)["frames"], strict=True):
            require(k == row["k"] and rgb == row["rgb"], f"Source manifest {k}")
            records.append((root/"sources"/f"{k:04d}.png", row["png"], rgb))
    require(len(records) == N, "Missing native pictures")
    return records


def read_png(entry):
    path, png_sha, rgb_sha = entry
    blob = path.read_bytes()
    require(not path.is_symlink() and digest(blob) == png_sha and blob[:8] == b"\x89PNG\r\n\x1a\n"
            and blob[24:26] == bytes((8, 2)), f"PNG identity or format {path}")
    bgr = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_UNCHANGED)
    require(bgr.shape == (H, W, 3) and bgr.dtype == np.uint8, f"Source dimensions {path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    require(digest(rgb) == rgb_sha, f"Source RGB mismatch {path}")
    return rgb, rgb_sha


def originals(entries):
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(read_png, entry) for entry in entries[:8]]
        for k in range(N):
            current = pending.pop(0)
            if k+8 < N:
                pending.append(pool.submit(read_png, entries[k+8]))
            yield current.result()


def delivery():
    cmd = ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-noautorotate", "-threads", "3",
           "-filter_threads", "2", "-i", str(MOVIE), "-map", "0:v:0", "-an", "-sn", "-dn",
           "-vf", FILTER, "-fps_mode", "passthrough", "-pix_fmt", "gbrp16le", "-threads:v", "1",
           "-f", "rawvideo", "pipe:1"]
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for k in range(N):
                block = proc.stdout.read(6*PIX)
                require(len(block) == 6*PIX, f"Short decode at {k}")
                yield block, digest(block)
            require(not proc.stdout.read(1), "Extra decoded pictures")
        except BaseException:
            proc.kill()
            raise
        require(proc.wait() == 0, "FFmpeg failed")


def peak(code):
    a = int(code)
    if not a:
        return [0, 0, 0]
    pos = PIX-1-(a & ((1<<21)-1))
    require(0 <= pos < PIX, "Peak position outside picture")
    return [a>>21, pos % W, pos // W]


def device_test(engine):
    # Numerical arrays only. No display or file. One exact small field
    # exercises both red models, spatial translation, tie order and wrap.
    black = np.zeros((H, W, 3), np.uint8)
    red = black.copy()
    x, y, w, h = REGIONS["left96"]
    red[y:y+h, x:x+w, 0] = 255
    for t in range(27):
        stats = engine.frame(True, t, red if t%2 else black)
        if not t:
            continue
        for l in range(6):
            require(int(stats[l*8+(1-t%2)]) == w*h and int(stats[l*8+t%2]) == 0
                    and peak(stats[l*8+2])[0] == min(t, RATE), f"Crossing fixture {l} {t}")
            for j, (fw, fh) in enumerate(FIELDS):
                offset = 64+5*(l*6+j)
                expected = [w*h, max(0, x+w-fw), max(0, y+h-fh)]
                for k, minimum in enumerate((1, 4, 7)):
                    require(peak(stats[offset+k]) == (expected if t >= minimum else [0]*3),
                            f"Translated area fixture {l} {j} {k} {t}")
                wide = w*h >= FLOORS[j]
                require(peak(stats[offset+3])[0] == (min(t, RATE) if wide else 0)
                        and peak(stats[offset+4])[0] == (max(0, t-3) if wide else 0),
                        f"Rolling fixture {l} {j} {t}")
                require(peak(stats[384+j])[0] == (min(t, RATE) if wide else 0),
                        f"Opposing interval fixture {j} {t}")
    print("CHECKPOINT fields device fixture complete", flush=True)


def row_at(t, key, r):
    tracks = {}
    for l, name in enumerate(TRACKS):
        a = 64+30*l
        fields = [[peak(c) for c in r[i:i+5]] for i in range(a, a+30, 5)]
        up, down, pixel, added = r[l*8:l*8+4]
        require(int(up+down) == fields[0][0][0] <= PIX and peak(pixel)[0] <= min(t, RATE),
                f"Whole picture disagreement {t} {name}")
        for j, (w, h) in enumerate(FIELDS):
            values = fields[j]
            require(values[2][0] <= values[1][0] <= w*h and values[0][0] <= w*h
                    and values[3][0] <= min(t, RATE) and values[4][0] <= t
                    and all(x <= W-w and y <= H-h for _, x, y in values),
                    f"Field bounds {t} {name} {j}")
        tracks[name] = dict(up=int(up), down=int(down), pixel=peak(pixel),
                            added_seven_px=int(added), fields=fields)
    spatial = {}
    for model, track, first in (("srgb", "srgb_light", 6), ("power24", "sdr_1886_light", 8)):
        def plane(l, m):
            return [peak(r[64+(l*6+j)*5+m]) for j in range(6)]
        spatial[model+"_1"] = [plane(first, 2), [v[2] for v in tracks[track]["fields"]]]
        spatial[model+"_3"] = [plane(first, 0), plane(first, 1)]
        spatial[model+"_5"] = [plane(first+1, 0), plane(first+1, 1)]
    boxes = {}
    for j, (name, (_, _, w, h)) in enumerate(REGIONS.items()):
        off = 512+128*j
        mean = float(r.view(np.float64)[off+100])/(w*h)
        require(0 <= mean <= 1.000001, f"Mean outside range {name} {t}")
        item = dict(mean=round(mean, 10))
        if name != "whole" and t:
            counts = r[off:off+96].reshape(4, RATE)
            item.update(up=int(counts[0, 0]), down=int(counts[1, 0]),
                        recurrent=int(r[off+96]), fresh=int(r[off+97]),
                        peak_up_down_all_then_recurrent=counts.max(axis=1).tolist(),
                        one_direction_ticks=sorted(t-int(lag) for lag in np.flatnonzero(
                            counts[:2].max(axis=0) > w*h//4)))
        boxes[name] = item
    return dict(t=t, k=t%N, f=t%N-96, decoded_sha256=key, tracks=tracks, spatial=spatial,
                alternating=[peak(q) for q in r[384:390]], boxes=boxes)


def bounded(rows, select, threshold):
    best = [0, 0, 0]
    tick = None
    intervals = []
    for row in rows:
        t = row["t"]
        value = select(row)
        if value[0] > best[0]:
            best, tick = value, t
        if value[0] >= threshold:
            if intervals and intervals[-1][1] == t-1:
                intervals[-1][1] = t
            else:
                intervals.append([t, t])
    return dict(value=best[0], xy=best[1:] if tick is not None else None, t=tick,
                review_end_ticks=intervals)


def summarize(rows):
    require([r["t"] for r in rows] == list(range(TICKS)), "Incomplete scan")
    report = {}
    for phase, section in (("native", rows[1:N]), ("restart", rows[N:])):
        tracks, spatial, opposing = {}, {}, {}
        for name in TRACKS:
            result = {}
            for j, (w, h) in enumerate(FIELDS):
                thresholds = [FLOORS[j]]*3+[7, 120]
                result[f"{w}x{h}"] = {
                    metric: bounded(section, lambda row: row["tracks"][name]["fields"][j][m],
                                    thresholds[m]) for m, metric in enumerate(METRICS)}
            tracks[name] = dict(fields=result,
                pixel=bounded(section, lambda row: row["tracks"][name]["pixel"], 7),
                max_added_seven_px=max(row["tracks"][name]["added_seven_px"] for row in section))
        for name in section[0]["spatial"]:
            spatial[name] = {kind: [
                bounded(section, lambda row: row["spatial"][name][m][j], FLOORS[j])
                for j in range(6)] for m, kind in enumerate(("fresh", "maximum"))}
        for j, (w, h) in enumerate(FIELDS):
            opposing[f"{w}x{h}"] = bounded(section, lambda row: row["alternating"][j], 7)
        report[phase] = dict(ends=[section[0]["t"], section[-1]["t"]], tracks=tracks,
                             spatial_7=spatial, opposing=opposing)
    report["boundary_steps"] = []
    for t in sorted({1, *range(N, TICKS), *(k+d for k in BEATS for d in (-1, 0, 1))}):
        r = rows[t]
        report["boundary_steps"].append(dict(t=t, frame=t%N,
            mean_before=rows[t-1]["boxes"]["whole"]["mean"], mean_after=r["boxes"]["whole"]["mean"],
            up_down={name: [x["up"], x["down"]] for name, x in r["tracks"].items()},
            recurrent_srgb=[f[2] for f in r["tracks"]["srgb_light"]["fields"]]))
    report["left_reveal"] = [dict(t=t, left96=rows[t]["boxes"]["left96"],
        left100=rows[t]["boxes"]["left100"]) for t in range(319, 354)]
    report["opposing_max_by_end_tick"] = {}
    for start, stop in zip([0]+BEATS, BEATS+[TICKS]):
        section = rows[max(start, 1):stop]
        report["opposing_max_by_end_tick"][f"{start}-{stop-1}"] = [
            max(r["alternating"][j][0] for r in section) for j in range(6)]
    return report


def encode(obj):
    return json.dumps(obj, allow_nan=False, separators=(",", ":"))


def medium(engine, src, entries):
    require(identity() == WORKER, "GPU changed before traversal")
    name = "source" if src else "movie"
    seq = originals(entries) if src else delivery()
    head, rows = [], []
    start = time.monotonic()
    for k, (raw, key) in enumerate(seq):
        if k < RATE:
            head.append((raw, key))
        rows.append(row_at(k, key, engine.frame(src, k, raw)))
        if k in (0, 119, 143, 191, 239, 335, 336, 431):
            print("CHECKPOINT fields", name, k, round(time.monotonic()-start, 2), flush=True)
    require(len(rows) == N and len(head) == RATE, "Native picture count")
    for t, (raw, key) in enumerate(head, N):
        require(key == rows[t-N]["decoded_sha256"], "Restart identity")
        rows.append(row_at(t, key, engine.frame(src, t, raw)))
    summary = summarize(rows)
    path = OUT/(name+".jsonl.gz")
    with gzip.open(path, "xt", compresslevel=3) as dst:
        for row in rows:
            dst.write(encode(row)+"\n")
    summary.update(trace=path.name, trace_sha256=sha(path), seconds=round(time.monotonic()-start, 3),
                   decoded_hash_format="rgb24" if src else "gbrp16le",
                   identities_sha256=digest("".join(r["decoded_sha256"] for r in rows[:N]).encode()))
    for track in TRACKS:
        items = summary["native"]["tracks"][track]["fields"]
        hits = {d: v["at_least_7"]["review_end_ticks"] for d, v in items.items()
                if v["at_least_7"]["review_end_ticks"]}
        print("CHECKPOINT fields", name, track, "7+ area", hits, flush=True)
    return summary


def main():
    start = time.monotonic()
    require(P(__file__).resolve().parents[3] == P.cwd().resolve(), "Run from Production/Midnight")
    require(len(sys.argv) == 1 or sys.argv[1:] == ["167"], "Unexpected arguments")
    inputs = {str(path): sha(path) for path in (ORDER, PRINT, MOVIE, P(__file__).resolve())}
    receipt = json.loads(PRINT.read_bytes())
    entries = sources(receipt)
    stream = clock()
    OUT.mkdir(parents=True, exist_ok=True)
    require(not any(OUT.iterdir()), "Preserve existing light records")
    engine = Scan()
    device_test(engine)
    report = dict(version=167, sha256=inputs[str(MOVIE)], inputs=inputs, worker=WORKER,
        nvrtc=engine.dev.version, cuda_source_sha256=digest(CUDA.encode()),
        stream=stream, filter=FILTER, fps=RATE, native_inclusive=[0, N-1],
        frames=N, native_transitions=N-1, restart_ticks=[N, TICKS-1],
        restart="Hypothetical cached first 24 pictures following k431, no history reset",
        first_story_frame=-96, first_light=336, joins=JOINS, fields=FIELDS,
        first_over_quarter=FLOORS, boxes_xywh=REGIONS, metrics=METRICS,
        trace_format="One JSON row per tick including t0 initial state. Peak triples are value,x,y. "
                     "Spatial rows are fresh then maximum, both in fields order.",
        method="All native sites, every integer field placement. Six tracks as in 166. "
               "Double-precision sRGB and power 2.4. Luminance weights 0.2126/0.7152/0.0722, "
               "excursion >=0.10-1e-12, darker end <0.8. Maximum of continuous and fresh "
               "per-site counts across 24 transitions. Red ratio >=0.8 with squared u'v' "
               "distance >0.2²+1e-12, D65 black. Boundary watches omit distance. "
               "Dense watch at 7 pooled ticks, sustained four-change watch at 120 ticks. "
               "Opposing sRGB endpoint lags 1..24 at the same placement. "
               "Windows and regions scaled 3x in x and y. Spatial means use 1,3,5 native "
               "HD pixels with reflected edges. No resampling to 360p.",
        fixture="27 in-memory numerical states verified before film traversal",
        warning=WARNING, limits=LIMITS)
    for name, src in (("movie", False), ("source", True)):
        report[name] = medium(engine, src, entries)
    require(identity() == WORKER and all(sha(P(k)) == v for k, v in inputs.items()),
            "Worker or input changed during analysis")
    report.update(complete=True, elapsed_seconds=round(time.monotonic()-start, 3))
    with (OUT/"report.json").open("x") as out:
        out.write(json.dumps(report, allow_nan=False, indent=1)+"\n")
    print("CHECKPOINT fields complete", report["sha256"], report["elapsed_seconds"], flush=True)


if __name__ == "__main__":
    main()
