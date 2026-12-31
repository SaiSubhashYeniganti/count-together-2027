"""165 private sound. Shorten the wait before the first clap, leaving the calls alone."""
from guard99 import P, GPU, sha
import os, io, json, hashlib, base64, datetime
from importlib.metadata import version

if os.getenv('NY27_PROVIDER') != 'Modal' or not os.getenv('MODAL_TASK_ID'):
    raise RuntimeError('Stop. Verified Modal GPU required.')

import numpy as np
import soundfile as sf
from scipy import signal

FS = 48000
END = 6 * FS
SHIFT = 2 * FS
TAKE = P('records/cloud/voices164b/files/Production/Midnight/records/wake')
SOURCE = P('records/cloud/wake09cast/files/Production/Midnight/records/wake')
ROOF = P('../../Audio/Midnight/mix/roof09')
OUT = P('records/wake')
OUT.mkdir()


def ensure(value, why):
    if not value:
        raise ValueError(why)


def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def pcm(x):
    return digest(np.ascontiguousarray(x, dtype='<f4').tobytes())


def n(sec):
    return int(round(sec * FS))


def db(x):
    return float(20.*np.log10(max(float(x), 1.e-12)))


def rms(x):
    return db(np.sqrt(np.mean(np.square(x, dtype='f8'))))


def peak4(x):
    return db(abs(signal.resample_poly(x, 4, 1, axis=0, window=('kaiser', 9.3))).max())


def record(path):
    return json.loads(path.read_text())


old = record(TAKE/'record.json')
parts = record(SOURCE/'record.json')
roof = record(ROOF/'manifest.json')
ensure(old['version'] == 'wake11' and old['chosen'] == 's' and
       old['request'] == '6ab6d5d1188ad61009675851201d7bfb64ed19038b8827f2d9d5850bb87ec66f' and
       old['script'] == '3c943d00bfcfb591fb31fc17d2480428cad6a54156b724110653fcbc441c0ede',
       'The 164 reference must be the corrected mix')
for f in [SOURCE/'record.json', ROOF/'manifest.json']:
    ensure(old['receipts'][str(f)] == sha(f), 'Cue record changed ' + str(f))
Q = dict(version='wake12', chosen='t', gpu=GPU, provider='Modal',
         request=sha(os.environ['NY27_REQUEST_FILE']), job=os.environ['NY27_JOB_ID'],
         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), script=sha(__file__),
         clock=dict(rate=FS, pairs=END, step=2000, ten=96, nine=120),
         versions={k:version(k) for k in ('numpy','scipy','soundfile')},
         receipts={str(f):sha(f) for f in (TAKE/'record.json', SOURCE/'record.json', ROOF/'manifest.json')},
         sources={}, files={}, monitors={}, matched={}, credits='Reviews/Midnight/Readings/Evidence/165-opening-audio-sources.md',
         inherited=dict(voices='voices164b', source_clock_shift_pairs=-SHIFT, cast=old['cast'], balance=old['balance']))


def load(path, wanted, length):
    ensure(sha(path) == wanted, 'Changed input ' + str(path))
    x, rate = sf.read(str(path), always_2d=True, dtype='float32')
    ensure(rate == FS and x.shape == (length,2) and np.isfinite(x).all(), 'Format ' + str(path))
    Q['sources'][str(path)] = dict(sha=wanted, pcm=pcm(x), pairs=length)
    return x


previous = load(TAKE/'claps.wav', '100e3e904a5860cba1c4411e327482501b12fd72f7f11b4223624e6ac64283ba', 8*FS)
silent = np.zeros_like(previous)
ensure(pcm(previous) == old['files']['claps']['pcm'] == old['files']['fx']['pcm']
       == 'a46147ab92e2b7a72077aac187dc4e6f94e4d87f2979dc373885d61fbe0c7b32'
       and pcm(silent) == old['files']['score']['pcm'], 'Original opening stem mismatch')
ensure((roof['first'], roof['stop']) == (48,336), 'Wrong 117 clock')
later = {}
for key in ('mix','fx','score'):
    row = next(r for r in roof['outputs'] if r['path'] == key+'.wav')
    later[key] = load(ROOF/row['path'], row['sha256'], 12*FS)
ensure(pcm(later['mix']) == old['joined']['roof09'] and
       pcm(np.concatenate([previous, later['mix']])) == old['joined']['pcm']
       == '4e274920276914358a0e5bfb99bd327ef207d95e39a8bfa809b0578932baf562',
       'Original master mismatch')

# The first audible response is the actual small laugh, already sitting at
# a believable distance among the original voices, water and boats. Enter
# 1.1 s into 164, preserving the recorded lead-in before that laugh. Blend
# two short passages of the same ambient recording as the laugh subsides.
# Both stereo channels share the curve. Finish before any recorded hands.
entry, begin, end = n(1.10), n(.746), n(.955)
fade = n(.014)
incoming = previous[entry:entry+end].astype('f8')
incoming[:fade] *= (.5-.5*np.cos(np.linspace(0.,np.pi,fade)))[:,None]
mix = previous[SHIFT:].copy()
mix[:begin] = incoming[:begin]
phase = (.5-.5*np.cos(np.linspace(0., np.pi, end-begin)))[:,None] * (np.pi/2.)
mix[begin:end] = incoming[begin:end] * np.cos(phase) + mix[begin:end] * np.sin(phase)
ensure(not np.any(mix[[0,-1]]) and peak4(mix) < -.6, 'Opening endpoint or headroom')
Q['edit'] = dict(source='voices164b', original_start=entry, fade_in=fade,
                 overlap=[begin,end], source_resume=SHIFT+end, original_speed=True,
                 operation='Stereo equal-power blend on the ambient tail before the first clap')

chuckle = next(c for c in parts['cues'] if c['bus']=='laugh')
hands = [c for c in parts['cues'] if c['bus']=='clap']
breath = next(c for c in parts['cues'] if c['bus']=='breath')
ensure(chuckle['source']==458101 and fade < chuckle['peak_pair']-entry < begin,
       'Laugh has moved into the splice')
ensure(min(c['output_pairs_direct'][0] for c in hands) - SHIFT > end, 'Blend crosses first hands')
Q['timing_pairs'] = dict(laugh_direct_start=chuckle['output_pairs_direct'][0]-entry,
    laugh_direct_peak=chuckle['peak_pair']-entry, nominal_claps=[FS,2*FS,3*FS],
    actual_hand_peaks=[c['peak_pair']-SHIFT for c in hands],
    breath_direct=[p-SHIFT for p in breath['output_pairs_direct']],
    ten=4*FS, nine=5*FS, eight=6*FS, midnight=14*FS)


def save(key, x):
    path = OUT/(key+'.wav')
    sf.write(str(path), x, FS, subtype='FLOAT')
    test, rate = sf.read(str(path), always_2d=True, dtype='float32')
    ensure(rate == FS and x.shape == (END,2) and pcm(x) == pcm(test), 'Export mismatch')
    Q['files'][key] = dict(path=path.name, sha=sha(path), pcm=pcm(test), peak=db(abs(x).max()),
                           rms=rms(x), seconds=[rms(x[i:i+FS]) for i in range(0, END, FS)])
    return test


heads = dict(mix=save('claps',mix), fx=save('fx',mix), score=save('score',silent[SHIFT:]))
Q['files']['claps']['peak4'] = peak4(mix)
Q['files']['t'] = dict(Q['files']['claps'], alias='claps')
for key, x in heads.items():
    prior = silent if key=='score' else previous
    master = np.concatenate([x, later[key]])
    ref = np.concatenate([prior, later[key]])
    ensure(pcm(master[end:]) == pcm(ref[SHIFT+end:]), 'Changed from first clap through end ' + key)
    ensure(not np.any(master[END-1:END+1]), 'Step before Eight ' + key)
    Q['matched'][key] = dict(prior_master=pcm(ref), master=pcm(master), pairs=len(master),
        exact_from_pair=end, old_start_pair=SHIFT+end, exact_suffix_pcm=pcm(master[end:]),
        count_and_release_from_4s=pcm(master[4*FS:]), roof09=pcm(master[END:]))

joined = np.concatenate([heads['mix'],later['mix']])
Q['joined'] = dict(pcm=pcm(joined), roof09=pcm(later['mix']), join=END,
                   pairs=len(joined), peak4=peak4(joined), edge=joined[END-2:END+2].tolist(),
                   direct_step=float(abs(joined[END]-joined[END-1]).max()))


def monitor(name, a, b):
    x = joined[n(a):n(b)]
    buf = io.BytesIO()
    sf.write(buf, x, FS, format='WAV', subtype='PCM_16')
    raw = buf.getvalue()
    path = OUT/(name+'.b64')
    path.write_bytes(base64.b64encode(raw))
    Q['monitors'][name] = dict(first_pair=n(a), pairs=len(x), pcm_f32le=pcm(x), file=path.name,
                               wav_sha=digest(raw), b64_sha=sha(path), format='48kHz stereo PCM16')


monitor('opening',0.,6.)
monitor('crossing',2.5,8.5)
monitor('joined',0.,18.)
Q['timed']=[]
for a,b in [(0.,.149),(.149,.746),(.746,.955),(.955,1.2),(1.2,1.95),(1.95,2.2),(2.2,2.95),
            (2.95,3.2),(3.2,3.669),(3.669,3.94),(4.,4.45),(5.,5.45),(5.75,5.9),(5.9,6.),(6.,6.45)]:
    v = joined[n(a):n(b)]
    Q['timed'].append(dict(seconds=[a,b], rms=rms(v), peak=db(abs(v).max()),
                           peak_pair=n(a)+int(np.argmax(abs(v).max(axis=1)))))
Q['limits'] = 'Native source verification only. Judge the shorter anticipation and the opening edit by ear.'
(OUT/'record.json').write_text(json.dumps(Q, indent=1, allow_nan=False)+'\n')
print('CHECKPOINT shorter wait', Q['timing_pairs'], flush=True)
print('CHECKPOINT prior stems matched from pair', end, 'through all of 117', flush=True)
print('CHECKPOINT joined', Q['joined'], flush=True)
