"""Check rendered takes, capture times and GPU identities before finishing. Modal worker only."""
import json, os, sys, hashlib
from pathlib import Path as P

def need(x, m):
    if not x:
        raise RuntimeError('Capture check failed. '+str(m))

def read(p):
    return json.loads(p.read_bytes())

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def validate(order, reference, root):
    need(sys.platform=='linux' and os.getenv('MODAL_TASK_ID') and os.getenv('NY27_PROVIDER')=='Modal'
         and os.getenv('NY27_CLOUD_GPU','').startswith('GPU-') and P('/dev/nvidiactl').is_char_device(), 'Modal only')
    record=[]
    identities=set()
    repairs=[]
    for item in order:
        name,lo,hi=item['job'],item['first'],item['stop']
        d=root/name
        worker=read(d/'worker.json')
        run=read(d/'run.json')
        meta=read(d/'seg.json')
        take=read(d/'sources'/'take.json')
        need(run['job']==worker['request']==name and worker['remote']=='Modal' and
             worker['gpu']==run['gpu']==take['gpu'] and worker['task_id']==run['task'] and
             worker['card']==run['card'] and worker['rc']==0 and worker['blender']=='5.3.1' and
             worker['request_id']==take.get('job_id',take.get('job')), ('worker',name))
        need(len(worker['commands'])==1 and worker['commands'][0]['args']==item['cmd'] and
             worker['commands'][0]['rc']==0 and item['cmd'][4:7]==[name,str(lo),str(hi)], ('command',name))
        need(take.get('tag',take.get('request'))==name and take['fps']==24 and
             take.get('dimensions',[take.get('width'),take.get('height')])==[1920,1080],('native',name))
        need([x['k'] for x in take['frames']]==list(range(lo,hi))==[x['k'] for x in meta['frames']],('range',name))
        count=take.get('samples',take.get('spp',take.get('control_samples')))
        for t,a in zip(take['frames'],meta['frames'],strict=True):
            k=t['k']
            need(t['rgb']==a['rgb'] and t.get('png',t.get('sha256'))==a['png'], ('take/segment',k))
            need(t['rgb'] not in identities, ('duplicate',k))
            identities.add(t['rgb'])
            prev=reference[k]
            need(prev['k']==k and prev['f']==k-96,('old clock',k))
            if k<120:
                need(name.startswith('bay167') and count==t['spp']==2304 and t['native']==k+48
                     and t['digit']==(10 if k>=96 else None),('Sydney',k))
                native=t['native']
            elif k<144:
                need(name.startswith('dune167') and t['number']==9 and t['j']==k-120 and
                     t['legacy_k']==k+48 and count==1664,('Dubai',k,count))
                native=t['legacy_k']
            elif k<192:
                need(name.startswith('fac167') and count==1024 and t['j']==k-72 and
                     t['number']==(8 if k<168 else 7),('New York',k))
                native=t['j']
            elif k<240:
                need(name.startswith('oak167') and count==1536 and t['j']==k-72 and
                     t['digit']==(6 if k<216 else 5),('London',k))
                native=t['j']
            elif k<336:
                shot=next(title for upper,title in ((274,'goldrail02'),(282,'steadyleft01'),(293,'steadyright01'),
                    (303,'answerback01'),(309,'recoil02'),(319,'answerback02'),(336,'vertical01')) if k<upper)
                need(name.startswith('earth167') and count>=192 and t['take']==take['take']==shot==item['cmd'][7]
                     and t['f']==k-96 and t['source_k164']==k+48,('courtyard',k))
                native=t['f']
                if k in (253,259,264,291,312):
                    repairs.append(k)
            else:
                need(name.startswith('sky167') and take['stage']=='assembled02' and count==128
                     and t['source_frame']==t['f']==k-96,('reveal',k))
                native=t['f']
            need(native==prev['native'],('old exposure',k,native,prev['native']))
        record.append(dict(job=name,first=lo,stop=hi,gpu=run['gpu'],task=run['task'],samples=count,
                           take_sha256=digest(d/'sources'/'take.json'),worker_sha256=digest(d/'worker.json'),
                           shot=take.get('take'),script=worker['commands'][0]['args'][2]))
    need(len(identities)==432 and repairs==[253,259,264,291,312],'coverage')
    return dict(segments=record,frames=len(identities),repair_positions=repairs,
        scope='Timing, take, sample settings and distinct RGB identities. Exact source bytes checked independently in the light-change pass.')
