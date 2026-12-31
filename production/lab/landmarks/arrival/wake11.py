"""Private correction, 164b. Keep the close Nine. Drop the isolated laugh before Eight."""
from guard99 import GPU, sha, P
import os, io, json, base64, hashlib, datetime
from importlib.metadata import version

if os.getenv('NY27_PROVIDER') != 'Modal' or not os.getenv('MODAL_TASK_ID'):
    raise RuntimeError('Stop. Verified Modal GPU required.')

import numpy as np
import soundfile as sf
from scipy import signal

FS = 48000
END = 384000
BEFORE = P('records/cloud/voices164/files/Production/Midnight/records/wake')
PARTS = P('records/cloud/wake09cast/files/Production/Midnight/records/wake')
ROOF = P('../../Audio/Midnight/mix/roof09')
OUT = P('records/wake')
OUT.mkdir()


def check(v, what):
    if not v:
        raise ValueError(what)


def n(t):
    return int(round(t * FS))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pcm(x):
    return digest(np.ascontiguousarray(x, dtype='<f4').tobytes())


def db(x):
    return float(20. * np.log10(max(float(x), 1.e-12)))


def rms(x):
    return db(np.sqrt(np.mean(np.square(x, dtype='f8'))))


def peak4(x):
    return db(abs(signal.resample_poly(x, 4, 1, axis=0, window=('kaiser', 9.3))).max())


old = json.loads((BEFORE/'record.json').read_text())
parts = json.loads((PARTS/'record.json').read_text())
roof = json.loads((ROOF/'manifest.json').read_text())
check(old['version'] == 'wake10' and old['chosen'] == 'r' and
      old['script'] == '1e9133f40786837d12458117645f4229b29ae696739cd4633c916a734cc190fb' and
      old['request'] == '824256c45954da60d4d9173337c00bf94567cf2011203868beb20dfd0ce72e36',
      'Different 164 opening')
check(parts['version'] == 'wake09' and parts['chosen'] == 'p' and
      parts['request'] == '4f596e668fedc554ac5ce0b3795f6af2d5c12c4bbcc3e08ce022d5025699bd0e',
      'Different original stems')
Q = dict(version='wake11', chosen='s', gpu=GPU, provider='Modal',
         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         request=sha(os.environ['NY27_REQUEST_FILE']), script=sha(__file__),
         job=os.environ['NY27_JOB_ID'], clock=dict(rate=FS, pairs=END, step=2000, ten=144, nine=168),
         versions={k: version(k) for k in ('numpy','scipy','soundfile')},
         receipts={str(f): sha(f) for f in (BEFORE/'record.json', PARTS/'record.json', ROOF/'manifest.json')},
         sources={}, files={}, monitors={}, cast=old['cast'], balance=old['balance'], credits=old['credits'])


def load(path, sha256, pairs, identity=None):
    check(sha(path) == sha256, 'Changed file ' + str(path))
    x, rate = sf.read(str(path), dtype='float64', always_2d=True)
    check(rate == FS and x.shape == (pairs, 2) and np.isfinite(x).all(), 'Format ' + str(path))
    sig = pcm(x)
    check(identity is None or sig == identity, 'Changed PCM ' + str(path))
    Q['sources'][str(path)] = dict(sha=sha256, pcm=sig, pairs=pairs)
    return x


def stem(key):
    row = parts['files'][key]
    return load(PARTS/(key+'.wav'), row['sha'], END, row['pcm'])


earlier = load(BEFORE/'claps.wav', 'aafee0ba0f404e1f4d95fe3ce51dd1792775abc7d5a1aef036e7080054669a60',
               END, 'e3daf5b2a8124d3eec0a64c4f5109043e50fdbec4a12d86e0be8bb2c61ea770c')
later = load(ROOF/'mix.wav', 'a7a5aa79eaee303cdbe0bcb42980990ae2005706ae2b14c3459797b8b2446988',
             576000, old['joined']['roof09'])
check((roof['first'], roof['stop']) == (48,336) and
      pcm(np.concatenate((earlier,later))) == old['joined']['pcm'], 'Prior join drift')

# wake09 wrote count = edge(ten + alone9 + break). The same endpoint operator
# applies to the two isolated calls. Remove only the residual after its cue.
# This leaves both performances added in wake10 completely alone.
count, ten, nine = stem('count'), stem('ten'), stem('alone9')
cue = next(c for c in parts['cues'] if c['bus'] == 'break')
begin = cue['output_pairs_direct'][0]
check(cue['source'] == 238638 and begin == n(7.31), 'Moved laughter cue')
residual = count - ten - nine
check(abs(residual[:begin]).max() < 2.e-7, 'Unexpected earlier residual')
residual[:begin] = 0.
clean = earlier - residual
Q['removed'] = dict(bus='break', source=238638, first=begin, pcm=pcm(residual),
                    peak_pair=int(np.argmax(abs(residual).max(axis=1))), peak_dbfs=db(abs(residual).max()),
                    old_direct_peak=cue['peak_pair'], old_source_seconds=cue['seconds'])

# Move the existing voices into the space already heard under Eight. Use the
# diffuse part of the 117 square response, without the individual slap taps.
# No speech or score is copied forward. Only reflections of this group's Nine.
def diffuse(x):
    offset = .124
    length = 2.72
    z = np.maximum(0., np.arange(n(length + .248))/FS - offset)
    impulse = np.random.default_rng(47).normal(size=(len(z), 2))
    impulse *= ((1. - np.exp(-z/.047)) * np.exp(-6.9*z/length))[:,None]
    for cutoff, mode in [(162.,'highpass'), (3410.,'lowpass')]:
        impulse = signal.sosfilt(signal.butter(2, cutoff, btype=mode, fs=FS, output='sos'), impulse, axis=0)
    impulse /= np.sqrt(np.sum(impulse**2)/2.)
    feed = .55*x + .45*x.mean(axis=1, keepdims=True)
    return signal.oaconvolve(feed, impulse, axes=(0,))[:len(feed)]


origin = n(6.94)
window = nine[origin:].copy()
window[:n(.024)] *= (.5-.5*np.cos(np.linspace(0.,np.pi,n(.024))))[:,None]
return_bus = np.zeros_like(clean)
return_bus[origin:] = diffuse(window)
# Open behind the vowel and decay toward the shared zero at Eight. A very low
# last 50 ms avoids the perceptual cut caused by the separate foreground voice.
def swell(t0, t1):
    return .5-.5*np.cos(np.pi*np.clip((np.arange(END)-n(t0))/(n(t1)-n(t0)-1), 0., 1.))


motion = swell(7.37, 7.64) * (1.-swell(7.839, 8.))
return_bus *= motion[:,None]
audible = slice(n(7.59),n(7.878))
level = rms(return_bus[audible])
target = float(np.clip(rms(later[:n(.45)]) - 11.7, -34.5, -32.3))
gain = min(target - level, -19. - db(abs(return_bus).max()))
return_bus *= 10.**(gain/20.)
Q['return'] = dict(source='alone9', preset='roof09 square diffuse only', seed=47,
                   seconds=[7.37,7.64,7.839,8.], level=level, trim=gain,
                   final_window_rms=rms(return_bus[audible]), pcm=pcm(return_bus))
mix = (clean + return_bus).astype('<f4')
mix[:begin] = earlier[:begin]
check(pcm(mix[:begin]) == pcm(earlier[:begin]), 'Earlier edit')
check(not np.any(mix[[0,-1]]) and not np.any(later[0]) and peak4(mix) < -.6, 'Unsafe join')
joined = np.concatenate((mix, later))
check(pcm(joined[END:]) == old['joined']['roof09'], '117 altered')
Q['joined'] = dict(pcm=pcm(joined), roof09=pcm(later), first_unchanged_pairs=begin,
                   first_unchanged_hash=pcm(mix[:begin]), peak4=peak4(joined), join=END,
                   edge=joined[END-2:END+2].tolist(), direct_step=float(abs(joined[END]-joined[END-1]).max()))


def save(name, x):
    path = OUT/(name+'.wav')
    sf.write(str(path), x, FS, subtype='FLOAT')
    loaded, rate = sf.read(str(path), always_2d=True, dtype='float32')
    check(rate == FS and x.shape == (END,2) and np.array_equal(loaded,x), 'Stem mismatch')
    Q['files'][name] = dict(path=path.name, sha=sha(path), pcm=pcm(x), peak=db(abs(x).max()),
                             rms=rms(x), seconds=[rms(x[i:i+FS]) for i in range(0, END, FS)])


save('claps', mix)
save('fx', mix)
save('score', np.zeros_like(mix))
Q['files']['claps']['peak4'] = peak4(mix)
Q['files']['s'] = dict(Q['files']['claps'], alias='claps')


def monitor(name, a, b):
    x = joined[n(a):n(b)]
    buf = io.BytesIO()
    sf.write(buf, x, FS, format='WAV', subtype='PCM_16')
    raw = buf.getvalue()
    path = OUT/(name+'.b64')
    path.write_bytes(base64.b64encode(raw))
    Q['monitors'][name] = dict(first_pair=n(a), pairs=len(x), pcm_f32le=pcm(x), file=path.name,
                               wav_sha=digest(raw), b64_sha=sha(path), format='48kHz stereo PCM16')


monitor('joined', 0., 20.)
monitor('crossing', 4.5, 10.5)
monitor('opening', 0., 8.)
Q['timed'] = []
for a,b in [(6.,6.45),(7.,7.31),(7.31,7.45),(7.45,7.59),(7.59,7.75),(7.75,7.9),
            (7.9,7.97),(7.97,8.),(8.,8.1),(8.,8.45),(8.45,9.)]:
    s = slice(n(a),n(b))
    v = joined[s]
    Q['timed'].append(dict(seconds=[a,b], rms=rms(v), peak=db(abs(v).max()),
                           peak_pair=n(a)+int(np.argmax(abs(v).max(axis=1))),
                           previous_rms=rms(earlier[s]) if b<=8 else None,
                           removed_rms=rms(residual[s]) if b<=8 else None,
                           diffuse_rms=rms(return_bus[s]) if b<=8 else None))
Q['limits'] = 'The objection is perceptual. Recheck the transition by listening at speed.'
(OUT/'record.json').write_text(json.dumps(Q, indent=1, allow_nan=False)+'\n')
print('CHECKPOINT removed', Q['removed'], flush=True)
print('CHECKPOINT joined', Q['joined'], flush=True)
