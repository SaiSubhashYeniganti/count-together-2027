"""Conform only the assigned courtyard segments. All operations require the Modal GPU gate."""
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as P
import master167 as m
from master167 import R, GPU, gpu, VOLUME, ORDER, sha, check, Q, digest

PRIOR = '64715bddbf88c4b05fdbbe5ef4d4191d5e1b2c331f59c8736cbf4c1925d368a9'
ORIGINAL_ORDER = '21fea80a5f07eabc04d55b38cd0473f583649d4f880f7821a1f8ac06aca97aa7'
PATCH = P('records/patch168.json')
OUT = P('records/patch168')
MOVIE = OUT/'168.mp4'

def read(p):
    return json.loads(p.read_bytes())

def indices(item):
    return range(item['first'],item['stop'])

def check_take(item,original_rgb):
    """The replacement has to occupy precisely the same exposure and camera as 167."""
    job = item['job']
    root = VOLUME/job
    run,worker,segment = (read(root/i) for i in ('run.json','worker.json','seg.json'))
    take = read(root/'sources/take.json')
    check(run['gpu']==worker['gpu']==take['gpu'] and worker['task_id']==run['task']
          and worker['rc']==0 and worker['request']==job and worker['remote']=='Modal'
          and worker['blender']=='5.3.1' and worker['request_id']==take['job_id']
          and len(worker['commands'])==1 and worker['commands'][0]['args']==item['cmd']
          and worker['commands'][0]['rc']==0, 'Replacement worker '+job)
    check(take['tag']==job and take['fps']==24 and (take['width'],take['height'])==(1920,1080)
          and take['control_samples']>=192 and take['take']==item['cmd'][-1],
          'Replacement take '+job)
    wall=[]
    for k,row,meta in zip(indices(item),take['frames'],segment['frames'],strict=True):
        check(k==row['k']==meta['k'] and row['f']==k-96 and row['source_k164']==k+48
              and row['take']==take['take'] and row['rgb']==meta['rgb']
              and row['png']==meta['png']==sha(root/'sources'/f'{k:04d}.png'),
              'Replacement exposure '+str(k))
        fix=row['wall_fix']
        check(fix['outside']==fix['count']==0 and fix['control']==fix['result']
              and fix['original_rgb']==original_rgb[k],'Material holdout '+str(k))
        wall.append(dict(k=k,**fix))
    return dict(job=job,first=item['first'],stop=item['stop'],take=take['take'],
                take_sha256=sha(root/'sources/take.json'),worker_sha256=sha(root/'worker.json'),
                samples=take['control_samples'],gpu=run['gpu'],wall=wall)

def main(work):
    check(gpu()==GPU and sha(ORDER)==sha(P('records/order167r.json'))==ORIGINAL_ORDER,
          'Original worker or order mismatch')
    before = m.file('master167r',m.REC+'release167/167.mp4')
    evidence = m.file('master167r',m.REC+'release167/report.json')
    old = read(evidence)
    check(sha(before)==old['movie_sha256']==PRIOR and old['complete'] and
          old['order_sha256']==ORIGINAL_ORDER and old['all_segment_decodes_match']
          and old['all_positions_and_pts_verified'],'Original print mismatch')
    original = m.schedule()
    old_jobs = {k:item for item in original for k in indices(item)}
    patch = read(PATCH)
    check(isinstance(patch,list) and patch, 'Empty replacement list')
    replaced = set()
    for item in patch:
        check(240<=item['first']<item['stop']<=336 and not replaced.intersection(indices(item))
              and all(old_jobs[k]['cmd'][-1]==item['cmd'][-1] for k in indices(item))
              and item['job'] not in old['source_receipts'], 'Overlapping or unrelated patch '+str(item))
        replaced.update(indices(item))
    retained = [item for item in original if not replaced.intersection(indices(item))]
    merged = sorted(retained+patch,key=lambda x:x['first'])
    OUT.mkdir(exist_ok=False)
    ORDER.write_text(json.dumps(merged,indent=1)+'\n')
    pieces = m.schedule()
    (OUT/'order.json').write_bytes(ORDER.read_bytes())
    print('CHECKPOINT ordered',len(pieces),'segments with',len(replaced),'wall frames',flush=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        orig_rgb=[v for segment in old['segments'] for v in segment['native_rgb_sha256']]
        check(len(orig_rgb)==432,'Source RGB count')
        captures = [pool.submit(check_take,item,orig_rgb) for item in patch]
        before_video = pool.submit(m.framehash,before,432)
        playlist,expected = m.join_list(pieces,work)
        revised_takes = [f.result() for f in captures]
        previous = before_video.result()
    check(previous==old['video_decode_sha256'],'Original decodes differ from receipt')
    for item in retained:
        job=item['job']
        check(R['source_receipts'][job]==old['source_receipts'][job], 'Original receipt changed '+job)
    check(all(previous[k]==expected[k] for k in range(432) if k not in replaced),
          'Old decode differs outside the assigned intervals')
    m.produce('-f','concat','-safe','1','-i',playlist,'-i',before,'-map','0:v:0','-map','1:a:0',
              '-c','copy','-map_metadata','-1','-map_chapters','-1','-video_track_timescale','24000',
              '-movflags','+faststart+write_colr',MOVIE)
    meta=m.inspect(MOVIE,432)
    check(len(meta['streams'])==2 and Q(meta['format']['duration'])==18,'Container clock')
    audio=next(s for s in meta['streams'] if s['codec_type']=='audio')
    check((audio['codec_name'],audio['profile'],audio['channels'],int(audio['sample_rate']),
           audio['time_base'],int(audio['start_pts']),int(audio['duration_ts']))
          ==('aac','LC',2,48000,'1/48000',0,864000),'Audio clock')
    data=MOVIE.read_bytes()
    check(0<data.find(b'moov')<data.find(b'mdat'),'Faststart missing')
    with ThreadPoolExecutor(max_workers=3) as pool:
        decoding=pool.submit(m.framehash,MOVIE,432)
        source_pcm=pool.submit(m.pcm,before)
        final_pcm=pool.submit(m.pcm,MOVIE)
        a,ta=m.packets(before)
        b,tb=m.packets(MOVIE)
        check(a==b and [(t['pts'],t['duration']) for t in ta]==[(t['pts'],t['duration']) for t in tb],
              'Audio packet or timing change')
        pcm=source_pcm.result().tobytes()
        check(pcm==final_pcm.result().tobytes(),'Decoded audio change')
        actual=decoding.result()
    check(actual==expected,'Remux changed native video')
    changed=[k for k in range(432) if previous[k]!=actual[k]]
    check(changed and set(changed)<=replaced,'Missing or out-of-range picture change')
    check(gpu()==GPU and sha(MOVIE)==digest(data) and sha(before)==PRIOR,'Identity changed')
    R.update(edition=168,prior=PRIOR,original_sha256=PRIOR,original_report_sha256=sha(evidence),
             original_order_sha256=ORIGINAL_ORDER,patch_sha256=sha(PATCH),patch=patch,
             replacement_takes=revised_takes,changed_frames=changed,changed_count=len(changed),
             replacement_frames=sorted(replaced),outside_compared=432-len(replaced),outside_changed=0,
             video_decode_sha256=actual,original_video_decode_sha256=previous,
             original_segment_receipts_verified=len(retained),all_positions_and_pts_verified=True,
             all_segment_decodes_match=True,stream_probe=meta,movie_sha256=digest(data),
             size=len(data),faststart=True,complete=True,
             sound='Unchanged master167r audio, direct stream copy.',
             aac=dict(packets=len(a),packet_bytes_identical=True,packet_times_identical=True,
                      pcm_identical=True,decoded_sha256=digest(pcm),packet_sha256=digest(b''.join(a))),
             limits='Technical conformity only. No playback, light, creative or release verdict.')
    (OUT/'report.json').write_text(json.dumps(R,indent=1,allow_nan=False)+'\n')
    print('COMPLETE 168',R['movie_sha256'],len(data),len(changed),'changed pictures, AAC identical',flush=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='wall168-') as folder:
        main(P(folder))
