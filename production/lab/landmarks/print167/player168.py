"""One silent, clocked A/V run of the actual print on a verified Modal GPU worker.
Uses the same low-level FFplay receipt collector as 166. No customer display is touched."""
from master167 import GPU, gpu, sha, check, movie, pcm, probe, sp, json, P, Q, np, sys
sys.path.insert(0,str(P('lab/landmarks/print166').resolve()))
import clock18 as c
movie=P("records/patch168/168.mp4")
R=json.loads(P('records/patch168/report.json').read_bytes())
check(gpu()==GPU==c.gpu and sha(movie)==R['movie_sha256'],'Print identity')
tb=Q(probe(movie,'-select_streams','v:0','-show_streams')['streams'][0]['time_base'])
log={'sha256':R['movie_sha256'],'gpu':GPU,'limits':'SDL dummy filter receipts. Technical transport only. No perceptual or device verdict.'}
audio=pcm(movie)
checks=[]
with sp.Popen(['ffmpeg','-v','error','-nostdin','-xerror','-threads','4','-i',str(movie),'-map','0:v:0',
        '-an','-fps_mode','passthrough','-pix_fmt','yuv420p','-threads:v','1','-f','rawvideo','pipe:1'],
        stdout=sp.PIPE) as proc:
    for k in range(432):
        buf=proc.stdout.read(3110400)
        check(c.sha(buf)==R['video_decode_sha256'][k],'Independent YUV decode '+str(k))
        checks.append(c.checksum(buf))
    check(not proc.stdout.read(1) and proc.wait()==0,'Unexpected frame count')
print('CHECKPOINT independent 432-frame decode identical, virtual playback starting',flush=True)
args,elapsed,frames,sounds,vs,ats,stderr,clock=c.collect(movie)
vbase=Q(clock) if clock else tb
bad_v=[]
for k,(pic,stamp) in enumerate(zip(frames,vs,strict=True)):
    idx,sec,size,fmt,checksum,arrival=pic
    if k>=432 or idx!=k or stamp[:1]!=[k] or Q(stamp[1])*vbase!=Q(k,24) or abs(sec-k/24.)>.000051 or (
        size,fmt,checksum)!=('1920x1080','yuv420p',checks[k]):
        bad_v.append(k)
cursor=0
bad_a=[]
for j,(row,stamp) in enumerate(zip(sounds,ats,strict=True)):
    index,pts,num,rate,fmt,checksum,arrival=row
    part=audio[pts:pts+num]
    ver=c.checksum((part.T if fmt=='fltp' else part).tobytes(order='C'))
    if (index!=j or pts!=cursor or not 0<num<=1024 or rate!=48000 or fmt not in ('flt','fltp') or
        stamp[:2]!=[j,pts] or stamp[3]!=2 or abs(stamp[2]-pts/48000)>.000051 or ver!=checksum):bad_a.append(j)
    cursor=pts+num
seconds=np.array([q[-1] for q in frames])
ok=(len(frames)==432 and not bad_a and not bad_v and cursor==len(audio) and 17.5<=elapsed<=19.5)
log.update(complete=ok,args=args,seconds=elapsed,frames=len(frames),audio_blocks=len(sounds),audio_pairs=cursor,
    pairs_in_film=864000,decoded_pairs=len(audio),errors=[bad_v,bad_a],trace_sha256=stderr,
    video_pts=vs,audio_pts=ats,tb=str(vbase),wall_gaps_ms=c.summary(1000*np.diff(seconds)),
    gap_over_63ms=(np.where(np.diff(seconds)>.063)[0]+1).tolist())
check(gpu()==GPU and sha(movie)==R['movie_sha256'],'GPU or file changed')
P('records/patch168/clock.json').write_text(json.dumps(log,allow_nan=False))
print('COMPLETE player transport',len(frames),cursor,elapsed,ok,flush=True)
check(ok,'Review the virtual player trace before handing over the print')
