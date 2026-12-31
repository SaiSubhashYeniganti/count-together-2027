"""Direct comparison to the owner print, computed only in the same verified Modal job.
The 360 view is for inspection of this exact native encode. No operation here edits a frame.
"""
from pathlib import Path as P
import json, hashlib, subprocess as sp
from master167 import GPU,gpu,check,sha,SRC
import cv2 as cv
import numpy as np
cv.setNumThreads(2)
report=json.loads(P('records/release167/report.json').read_bytes())
new=P('records/release167/167.mp4')
ref=P('records/cloud/inside166b/files/Reviews/Midnight/Tests/166.mp4')
check(gpu()==GPU and report['movie_sha256']==sha(new) and sha(ref)==SRC,'Proof identities')
out=P('records/parity167')
out.mkdir(exist_ok=False)
def images(path,w,h):
    filt='zscale=matrixin=709:matrix=gbr:rangein=limited:range=full:chromalin=left:filter=spline36,format=gbrp,format=rgb24'
    cmd=['ffmpeg','-xerror','-v','error','-nostdin','-threads','3','-i',str(path),'-map','0:v:0','-an',
         '-filter_threads','2','-vf',filt,'-fps_mode','passthrough','-c:v','rawvideo','-threads:v','1',
         '-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        for k in range(432):
            data=p.stdout.read(w*h*3)
            check(len(data)==w*h*3,'Missing picture in readback '+str(k))
            yield np.frombuffer(data,np.uint8).reshape(h,w,3)
        check(not p.stdout.read(1) and p.wait()==0,'Unexpected number of decoded pictures')
def rms(img):return float(np.sqrt(np.mean(np.square(img,dtype=np.float32))))
def reduced(rgb):
    return cv.GaussianBlur(cv.cvtColor(rgb,cv.COLOR_RGB2GRAY),(7,7),1.1).astype(np.float32)
def save(name,img):
    check(cv.imwrite(str(out/name),cv.cvtColor(img,cv.COLOR_RGB2BGR),
        [cv.IMWRITE_JPEG_QUALITY,97,cv.IMWRITE_JPEG_SAMPLING_FACTOR,cv.IMWRITE_JPEG_SAMPLING_FACTOR_444]),'Evidence write failed')
segments=report['segments']
boundaries=set(i['first'] for i in segments)
beats=[0,96,120,144,168,192,216,240,264,288,312,336,368,432]
frames=[]
prior=None
tiles=[]
proof=[0,48,95,96,119,120,132,143,144,167,168,191,192,216,225,239,240,253,259,
       264,291,312,318,329,332,335,336,354,368,384,407,431]
for k,(a,full) in enumerate(zip(images(ref,640,360),images(new,1920,1080),strict=True)):
    b=cv.resize(full,(640,360),interpolation=cv.INTER_AREA)
    if k in proof:
        save('pair%04d.jpg'%k,np.concatenate([a,b],axis=1))
    tiles.append(b)
    if len(tiles)==6:
        save('run%03d.jpg'%(k//6),np.vstack([np.hstack(tiles[:3]),np.hstack(tiles[3:])]))
        tiles=[]
    old,hd=reduced(a),reduced(b)
    err=hd-old
    row=dict(k=k,worker_boundary=k in boundaries,scene_average=[old.mean().item(),hd.mean().item()],
             avg_rgb_delta=(b.astype('f')-a.astype('f')).mean(axis=(0,1)).tolist(),
             luminance_delta_rms=rms(err),mae=float(abs(err).mean()),
             max_error=float(abs(err).max()),area_over32=float((abs(err)>32).mean()))
    if prior is not None:
        before,after=prior
        row.update(before_motion=rms(old-before),after_motion=rms(hd-after),
                   delta_motion=rms(err-(after-before)),previous_frame_error=rms(hd-before))
        frames[-1]['next_frame_error']=rms(after-old)
    frames.append(row)
    prior=old,hd
check(len(frames)==432 and not tiles and gpu()==GPU,'Readback coverage')
summary=[]
for lo,hi in zip(beats,beats[1:]):
    part=frames[lo:hi]
    worst=max(part,key=lambda x:x['luminance_delta_rms'])
    motion=max(part[1:],key=lambda x:x['delta_motion'])
    summary.append(dict(first=lo,stop=hi,average_rms=round(np.mean([x['luminance_delta_rms'] for x in part]).item(),3),
        worst=[worst['k'],round(worst['luminance_delta_rms'],3)],worst_motion=[motion['k'],round(motion['delta_motion'],3)],
        maximum_mean_change=round(max(abs(y-x) for x,y in (j['scene_average'] for j in part)),3)))
(out/'data.json').write_text(json.dumps(dict(sha256=sha(new),reference_sha=sha(ref),gpu=GPU,summary=summary,
    frames=frames,limits='All 432 decoded pictures compared for changes after area integration to the reference size. These measures do not assess playback quality or artistic merit.'),allow_nan=False))
print('COMPLETE 432 aligned comparisons and 72 sequential sheets',flush=True)
