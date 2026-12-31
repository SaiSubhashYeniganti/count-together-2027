"""167. Copy the parallel picture renders and conform the isolated Sydney cue on Modal."""
import sys, os, json, re, io, hashlib, subprocess as sp, base64, tempfile, struct, shutil
from pathlib import Path as P
from fractions import Fraction as Q

def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def uuid(s):
    return isinstance(s,str) and re.fullmatch(
        r'GPU-[\da-fA-F]{8}-[\da-fA-F]{4}-[\da-fA-F]{4}-[\da-fA-F]{4}-[\da-fA-F]{12}',s)

def card(label):
    return isinstance(label,str) and re.search(r'\b(?:L4|L40S|A100|H100|H200|B200|RTX[\s_-]*PRO[\s_-]*6000)\b', label, re.I)

def gpu():
    check(sys.platform == 'linux' and os.getenv('MODAL_TASK_ID') and os.getenv('NY27_PROVIDER') == 'Modal'
          and os.getenv('NY27_JOB_ID') and P('/dev/nvidiactl').is_char_device(), 'Modal required')
    ident=os.environ['NY27_CLOUD_GPU']
    rows=sp.check_output(['nvidia-smi','--query-gpu=uuid,name','--format=csv,noheader'],text=True).strip().splitlines()
    check(uuid(ident) and len(rows)==1, 'Expected exactly one assigned Modal GPU')
    found,model=[s.strip() for s in rows[0].split(',',1)]
    check(found==ident and 'NVIDIA' in model.upper() and card(model),'Incorrect Modal GPU identity '+str(rows))
    return ident

GPU=gpu()
import numpy as np
import soundfile as sf
from PIL import Image

def digest(b):
    return hashlib.sha256(b).hexdigest()

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

SRC='12f320d0ff0a51a0191ce4be61e5a8c755c056dc7b886ef09f20b5a60979c3c1'
REC='Production/Midnight/records/'
out=P('records/release167')
if __name__=='__main__':out.mkdir(exist_ok=False)
movie=out/'167.mp4'
R=dict(gpu=GPU,provider='Modal',job_id=os.environ['NY27_JOB_ID'],prior=SRC,
       source_receipts={},segments=[],frames=432,fps=24,seconds=18,width=1920,height=1080,
       method='Native 1920x1080 Blender renders in verified segment order. Video stream copy during assembly.',
       sound='One Sydney laugh removed at source. Preserve clocks, score and final laugh.')
def file(tag,key):
    check(re.fullmatch(r'[a-z][a-z0-9_]{1,42}',tag),'Invalid tag')
    root=P('records/cloud')/tag
    run=root/'run.json'
    r=json.loads(run.read_bytes())
    check(r['request']==tag and r['remote']=='Modal' and r['rc']==0 and card(r['card'])
          and uuid(r['gpu']) and r['task_id'].startswith('ta-')
          and r['commands'] and not any(t['rc'] for t in r['commands']),tag+' receipt')
    R['source_receipts'][tag]=dict(sha=sha(run),gpu=r['gpu'],job=r['request_id'],remote_task=r['task_id'])
    p=root/'files'/key
    check(p.is_file() and not p.is_symlink() and r['outputs'][key]==[p.stat().st_size,sha(p)],'Receipt differs '+key)
    return p

def probe(path,*args):
    return json.loads(sp.check_output(['ffprobe','-v','error','-of','json',*args,str(path)]))

ff=['ffmpeg','-hide_banner','-v','error','-xerror','-nostdin','-n']
def produce(*args):
    sp.run([*ff,*map(str,args)],check=True)

def pcm(path):
    data=sp.check_output([*ff,'-i',str(path),'-map','0:a:0','-c:a','pcm_f32le','-f','f32le','pipe:1'])
    w=np.frombuffer(data,dtype='<f4').reshape(-1,2)
    check(len(w) in (864000,864256) and np.isfinite(w).all(),'Decoded length')
    return w

def packets(path):
    table=probe(path,'-select_streams','a:0','-show_packets','-show_entries','packet=pts,duration,pos,size')['packets']
    check(len(table)==845 and all(int(r['pts'])==(i-1)*1024 for i,r in enumerate(table)),'AAC clock')
    with path.open('rb') as f:
        def read(r):
            f.seek(int(r['pos']))
            return f.read(int(r['size']))
        return [read(r) for r in table],table

def preserve_tail(old,encoded,work):
    # Packet 48 of 166 B and the clean re-encode is bit-for-bit identical.
    # AAC-LC overlap from that common packet is the same on packet 49.
    # Confirm post-join PCM identity after decoding rather than inferring it.
    src,src_table=packets(old)
    new,table=packets(encoded)
    changed=[i for i,(a,b) in enumerate(zip(src,new,strict=True)) if a!=b]
    check(changed and changed[0]==7,'Unexpected opening change')
    R['first_encode_changed_packets']=len(changed)
    cut=49
    check(src[cut-1]==new[cut-1], 'AAC anchor packet 48 differs')
    R['common_aac_anchor']=dict(index=48,sha256=digest(src[48]),original_suffix_starts=49)
    data=encoded.read_bytes()
    first=int(table[0]['pos'])
    sizes=[len(x) for x in new]
    end=first+sum(sizes)
    stsz=data.find(b'stsz',end)
    u=lambda x:struct.pack('>I',x)
    if (data[first-4:first]!=b'mdat' or data[end+4:end+8]!=b'moov' or
        data[first:end]!=b''.join(new) or stsz<end or
        data[stsz+8:stsz+16]!=u(0)+u(len(sizes)) or
        data[stsz+16:stsz+16+len(sizes)*4]!=b''.join(map(u,sizes))):
        return encoded,src
    patched=new[:cut]+src[cut:]
    payload=b''.join(patched)
    retained=work/'retained.m4a'
    retained.write_bytes(data[:first-8]+u(8+len(payload))+b'mdat'+payload+
                         data[end:stsz+16]+b''.join(u(len(x)) for x in patched)+data[stsz+16+len(sizes)*4:])
    check(packets(retained)[0]==patched,'AAC preservation')
    R['tail_mode']='Identical common AAC boundary at packet '+str(cut)
    return retained,src

def framehash(path,n):
    # Native ordered decode including B-frame reordering. No temporal sampling.
    stream=sp.check_output([*ff,'-threads','4','-i',str(path),'-map','0:v:0','-an','-fps_mode','passthrough',
        '-pix_fmt','yuv420p','-enc_time_base','1:24','-c:v','rawvideo','-threads:v','1','-f','framehash','-hash','sha256','pipe:1'],text=True)
    frames=[line.split(',') for line in stream.splitlines() if line and not line.startswith('#')]
    check(len(frames)==n and all(int(r[2])==k and int(r[4])==3110400 for k,r in enumerate(frames)), 'Video decode clock '+str(path))
    return [r[5].strip() for r in frames]

def inspect(path,n):
    meta=probe(path,'-show_streams','-show_format')
    v=next(s for s in meta['streams'] if s['codec_type']=='video')
    need=dict(codec_name='h264',width=1920,height=1080,pix_fmt='yuv420p',color_space='bt709',
              color_primaries='bt709',color_transfer='iec61966-2-1',color_range='tv')
    check(all(v.get(k)==x for k,x in need.items()),'Video tags '+str(v))
    check(Q(v['avg_frame_rate'])==Q(v['r_frame_rate'])==24 and int(v['nb_frames'])==n
          and int(v['start_pts'])==0 and Q(v['time_base'])*int(v['duration_ts'])==Q(n,24)
          and v.get('sample_aspect_ratio') in (None,'N/A','1:1'),'Video timing')
    tab=probe(path,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration,flags')['packets']
    check(sorted(int(row['pts'])*Q(v['time_base']) for row in tab)==[Q(k,24) for k in range(n)]
          and all(int(row['duration'])*Q(v['time_base'])==Q(1,24) for row in tab),'Frame timeline')
    return meta


VOLUME=P('/export167')
ORDER=P('records/hdorder167.json')

def schedule():
    raw=ORDER.read_bytes()
    order=json.loads(raw)
    check(isinstance(order,list) and 4<=len(order)<=432,'Expected native schedule with four or more segments')
    check(VOLUME.is_dir(),'Missing mounted /export167')
    cursor=0
    seen=set()
    for item in order:
        job,first,stop=item['job'],item['first'],item['stop']
        check(isinstance(job,str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,126}',job)
              and job not in seen,'Unsafe or repeated native job '+str(job))
        check(type(first)==type(stop)==int and first==cursor and first<stop<=432,
              'Incomplete native sequence '+job+' expected first '+str(cursor))
        cursor=stop
        seen.add(job)
    check(cursor==432,'Native sequence must end at position 432')
    R['order_sha256']=digest(raw)
    return order

def native_clip(idx,item,work):
    job,start,end=item['job'],item['first'],item['stop']
    directory=VOLUME/job
    video,meta,receipt=[directory/f for f in ['seg.mp4','seg.json','run.json']]
    check(not directory.is_symlink() and all(p.is_file() and not p.is_symlink() for p in (video,meta,receipt)),
          'Missing or linked native files for '+job)
    raw=receipt.read_bytes()
    run=json.loads(raw)
    check((run['job'],run['first'],run['stop'])==(job,start,end)
          and run['provider']=='Modal' and uuid(run['gpu']) and card(run['card'])
          and isinstance(run['task'],str) and run['task'] and run.get('rc',0)==0,
          'Unverified native receipt '+job)
    raw_metadata=meta.read_bytes()
    check(digest(raw_metadata)==run['meta_sha'],'Metadata checksum '+job)
    info=json.loads(raw_metadata)
    check((info['first'],info['stop'])==(start,end),
          'Native metadata interval '+job)
    check((info.get('width',1920),info.get('height',1080),Q(str(info.get('fps',24))))==(1920,1080,24),
          'Native raster mismatch '+job)
    rows=info['frames']
    check([v['k'] for v in rows]==list(range(start,end)) and
          all(isinstance(v.get('rgb'),str) and re.fullmatch(r'[0-9a-fA-F]{64}',v['rgb']) for v in rows),
          'Missing native RGB identities or positions '+job)
    target=work/f's{idx:04d}.mp4'
    shutil.copyfile(video,target)
    check(sha(target)==run['sha256'],'Native video checksum '+job)
    check(receipt.read_bytes()==raw,'Native producer modified a committed receipt '+job)
    clip=inspect(target,end-start)
    check(len(clip['streams'])==1,'Expected a video-only native segment '+job)
    decoded=framehash(target,end-start)
    doc=dict(sha=digest(raw),gpu=run['gpu'],card=run['card'],job=job,remote_task=run['task'],
             sha256=run['sha256'],meta_sha=run['meta_sha'])
    segment=dict(tag=job,first=start,stop=end,source_match=True,
                 source_scope='Native receipt, metadata, segment bytes and ordered frame identities',
                 sha=run['sha256'],decoded_sha=digest(''.join(decoded).encode()),
                 native_rgb_sha256=[v['rgb'] for v in rows])
    return target,decoded,doc,segment

def join_list(order,work):
    # Explicit duration avoids accumulation of individually rounded MP4
    # durations at offsets that fall between milliseconds. Each segment
    # starts at the nearest microsecond to its absolute frame clock.
    def micros(k):
        return (1_000_000*k+12)//24
    from concurrent.futures import ThreadPoolExecutor
    check(gpu()==GPU,'GPU changed before native assembly')
    joins=['ffconcat version 1.0']
    expected=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(native_clip,i,p,work) for i,p in enumerate(order)]
        for idx,future in enumerate(jobs):
            target,decoded,doc,seg=future.result()
            expected.extend(decoded)
            R['segments'].append(seg)
            R['source_receipts'][seg['tag']]=doc
            delta=micros(seg['stop'])-micros(seg['first'])
            joins.extend(['file '+target.name,f"duration {delta//1_000_000}.{delta%1_000_000:06d}"])
            print('CHECKPOINT verified native',seg['tag'],seg['first'],seg['stop'],flush=True)
    check(len(expected)==432 and gpu()==GPU,'Incomplete native film')
    playlist=work/'film.ffconcat'
    playlist.write_text('\n'.join(joins)+'\n')
    R.update(segment_count=len(order),ffconcat=joins,native_raster=[1920,1080],
             source_identity='RGB hashes from checksum-bound native manifests. The encoded YUV decode is checked independently.')
    return playlist,expected


def main(work):
    check(len(sys.argv)==2, 'Expected the audio worker tag')
    voice=sys.argv[1]
    pieces=schedule()
    reference=file('inside166b','Reviews/Midnight/Tests/166.mp4')
    collection=file('inside166b',REC+'print/collection.json')
    check(sha(reference)==SRC and sha(collection)=='f38d05f9b4519aab9858541816d5f69b697d178777c58e01bf38f6313ae5467d','Unknown print')
    original=json.loads(collection.read_bytes())['frames']
    check([f['k'] for f in original]==list(range(432)),'Reference range')
    import trace167
    R['capture_checks']=trace167.validate(pieces,original,VOLUME)
    print('CHECKPOINT take and timing identities checked on 432 frames',flush=True)
    mixfile=file(voice,REC+'voice167/mix.wav')
    def wave(path):
        wave,rate=sf.read(path,dtype='float32',always_2d=True)
        check(rate==48000 and wave.shape==(864000,2) and np.isfinite(wave).all(),'PCM format')
        return wave
    old=wave(file('inside166b',REC+'music/mix.wav'))
    mix=wave(mixfile)
    fx=wave(file(voice,REC+'voice167/fx.wav'))
    score=wave(file(voice,REC+'voice167/score.wav'))
    check(np.max(abs(mix.astype('f8')-fx-score))<1.e-6,'Mix mismatch')
    edits=np.flatnonzero(np.any(old!=mix,axis=1))
    check(len(edits)>0 and edits[0]>=int(.149*48000) and edits[-1]<45840,'Out of scope audio change')
    check(mix[45840:].tobytes()==old[45840:].tobytes(),'Later PCM changed')
    R['source_pcm']=dict(changed_pairs=len(edits),changed_exclusive=[int(edits[0]),int(edits[-1]+1)],
        unchanged_from=45840,unchanged_suffix_sha=digest(mix[45840:].tobytes()),mix_sha=sha(mixfile),
        reference=digest(old.tobytes()),new=digest(mix.tobytes()),stereo_pairs=864000)
    print('CHECKPOINT identical mix after 0.955s',R['source_pcm']['changed_exclusive'],flush=True)

    playlist,expected=join_list(pieces,work)
    encoded=work/'fresh.m4a'
    produce('-i',mixfile,'-map','0:a:0','-ar','48000','-ac','2','-c:a','aac','-b:a','448k',
            '-aac_pns','0','-aac_ms','0','-map_metadata','-1',encoded)
    audio,old_packets=preserve_tail(reference,encoded,work)
    produce('-f','concat','-safe','1','-i',playlist,'-i',audio,'-map','0:v:0','-map','1:a:0','-c','copy',
            '-map_metadata','-1','-map_chapters','-1','-video_track_timescale','24000','-movflags','+faststart+write_colr',movie)
    raw=movie.read_bytes()
    check(0<raw.find(b'moov')<raw.find(b'mdat'),'Faststart missing')
    meta=inspect(movie,432)
    check(len(meta['streams'])==2 and Q(meta['format']['duration'])==18,'Container clock')
    a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    check((a['codec_name'],a['profile'],a['channels'],int(a['sample_rate']),a['time_base'],int(a['start_pts']),int(a['duration_ts']))
          ==('aac','LC',2,48000,'1/48000',0,864000),'Final audio timeline')
    actual=framehash(movie,432)
    check(actual==expected,'Remux changed decoded frame')
    print('CHECKPOINT all 432 pictures match decodes from all native segments',flush=True)
    R.update(video_decode_sha256=actual,all_positions_and_pts_verified=True,all_segment_decodes_match=True,
             faststart=True,stream_probe=meta,movie_sha256=sha(movie),size=len(raw))
    new_packets,_=packets(movie)
    check(new_packets==packets(audio)[0],'Final AAC altered')
    differences=[i for i,(x,y) in enumerate(zip(old_packets,new_packets,strict=True)) if x!=y]
    old_play=pcm(reference)
    played=pcm(movie)
    samples=played[:864000]
    check(len(differences)>0 and abs(samples).max()<1.,'AAC peak or empty edit')
    changed=np.flatnonzero(np.any(samples!=old_play[:864000],axis=1))
    check(len(changed)>0,'Missing audio change')
    check(differences[-1]<48 and changed[-1]<49152 and np.array_equal(samples[49152:],old_play[49152:864000]),'Approved audio tail differs')
    R['identical_audio_since_pair']=49152
    def offset(a,b):
        x=a[45840:].astype('f8')
        y=b[45840:].astype('f8')
        err=[float(((x[8:-8]-y[8+i:len(y)-8+i])**2).mean()) for i in range(-8,9)]
        check(np.argmin(err)==8,'Audio shift')
        return dict(lag=0,rms=float(err[8]**.5),scope='0.955 s to end, eight-sample margin')
    R['aac']=dict(codec='AAC LC',source_bitrate='448k',packet_count=len(new_packets),
        packets_changed=len(differences),changed_packet_range_exclusive=[differences[0],differences[-1]+1],
        decoded_changed_pairs=len(changed),changed_pair_range_exclusive=[int(changed[0]),int(changed[-1])+1],
        against_prior=offset(samples,old_play[:864000]),against_master=offset(samples,mix),
        peak=float(abs(samples).max()),audible_pairs=864000,padding_pairs=len(played)-864000)
    print('CHECKPOINT AAC',R['aac'],flush=True)
    for name,n in (('first',6),('all',18)):
        f=io.BytesIO()
        sf.write(f,samples[:n*48000],48000,format='WAV',subtype='PCM_16')
        (out/(name+'.b64')).write_bytes(base64.b64encode(f.getvalue()))
    positions=[0,96,129,158,202,239,253,259,264,291,312,335,336,383,431]
    choice='+'.join('eq(n\\,'+str(k)+')' for k in positions)
    rgb=sp.check_output([*ff,'-threads','5','-i',str(movie),'-map','0:v:0','-an','-vf','select='+choice,
        '-fps_mode','passthrough','-c:v','rawvideo','-pix_fmt','rgb24','-threads:v','1','-f','rawvideo','pipe:1'])
    panels=np.frombuffer(rgb,dtype=np.uint8).reshape(len(positions),1080,1920,3)
    for k,img in zip(positions,panels,strict=True):
        Image.fromarray(img).save(out/f'k{k:04d}.png',compress_level=2)
    check(gpu()==GPU and sha(movie)==R['movie_sha256'],'Changed output')
    R.update(inspection_frames=positions,complete=True,
             limits='Technical checks. No device playback, flash safety, artistic or rights conclusion.')
    (out/'report.json').write_text(json.dumps(R,indent=1,allow_nan=False)+'\n')
    print('COMPLETE 167',R['movie_sha256'],R['size'],flush=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='join167-') as tmp:
        main(P(tmp))
