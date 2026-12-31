"""Private restoration. Recut the entry of the group. Keep the 117 master entire."""
from guard99 import GPU, sha, P
import os, json, io, hashlib, base64, datetime
from importlib.metadata import version

if os.getenv('NY27_PROVIDER') != 'Modal' or not os.getenv('MODAL_TASK_ID'):
    raise RuntimeError("Stop. Verified Modal GPU required.")

import numpy as np
import soundfile as sf
from scipy import signal, ndimage

FS = 48000
END = 384000
WAKE = P('records/cloud/wake09cast/files/Production/Midnight/records/wake')
CAST = P('records/cloud/realcount02/files/Production/Midnight/records/cast')
ROOF = P('../../Audio/Midnight/mix/roof09')
OUT = P('records/wake')
OUT.mkdir()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pcm(x):
    return digest(np.ascontiguousarray(x, '<f4').tobytes())


def n(t):
    return int(round(t * FS))


def db(lin):
    return float(20 * np.log10(max(1.e-12, float(lin))))


def amp(value):
    return np.power(10., np.asarray(value) / 20.)


def rms(x):
    return db(np.mean(np.square(x, dtype='f8')) ** .5)


def peak4(x):
    return db(abs(signal.resample_poly(x, 4, 1, axis=0, window=('kaiser', 9.3))).max())


def section(x, a, b):
    return x[n(a):n(b)]


def read_record(file):
    return json.loads(file.read_text())


base = read_record(WAKE / 'record.json')
cast = read_record(CAST / 'sources.json')
roof = read_record(ROOF / 'manifest.json')
require(base['version'] == 'wake09' and base['chosen'] == 'p'
        and base['script'] == 'f4cdf835044928d86280844a44d704d9ad0648da4ccb2bfa7660c0ceba8b68d8'
        and base['request'] == '4f596e668fedc554ac5ce0b3795f6af2d5c12c4bbcc3e08ce022d5025699bd0e',
        'Unexpected casting record')
Q = dict(version='wake10', chosen='r', gpu=GPU, provider='Modal',
         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         request=sha(os.environ['NY27_REQUEST_FILE']), script=sha(__file__),
         job=os.environ['NY27_JOB_ID'], clock=dict(rate=FS, pairs=END, step=2000, ten=144, nine=168),
         versions={k: version(k) for k in ('numpy', 'scipy', 'soundfile')},
         receipts={str(f): sha(f) for f in (WAKE/'record.json', CAST/'sources.json', ROOF/'manifest.json')},
         sources={}, files={}, monitors={}, cast={}, credits='Reviews/Midnight/Readings/Evidence/164-opening-audio-sources.md')


def load(path, expected, pairs, rate=FS, channels=2, exact=None):
    filehash = sha(path)
    require(filehash == expected, 'File mismatch ' + str(path))
    x, sr = sf.read(str(path), always_2d=True, dtype='float64')
    require(sr == rate and x.shape == (pairs, channels) and np.isfinite(x).all(), str(path))
    identity = pcm(x)
    require(exact is None or identity == exact, 'Wrong PCM ' + str(path))
    Q['sources'][str(path)] = dict(sha=filehash, pcm=identity, rate=sr, pairs=pairs, channels=channels)
    return x


def stem(name):
    row = base['files'][name]
    return load(WAKE / (name + '.wav'), row['sha'], END, exact=row['pcm'])


earlier = stem('claps')
require(pcm(earlier) == 'eeaf4dcae74c4b98b34148a1e0894793f03d28c6977e3b94ac5a48e8da3e0a1e',
        'Expected p')
ten, nine = stem('ten'), stem('alone9')
street, low_ten = stem('source1'), stem('word433696')
roofhash = 'a7a5aa79eaee303cdbe0bcb42980990ae2005706ae2b14c3459797b8b2446988'
require((roof['first'], roof['stop']) == (48, 336) and
        next(r for r in roof['outputs'] if r['path'] == 'mix.wav')['sha256'] == roofhash, 'Wrong 117')
later = load(ROOF/'mix.wav', roofhash, 576000)

# All three beats remain distinct. Conversation, laugh, claps and inhalation are the
# exact old recording. Keep the break into laughter beyond Nine outside the voice ride.
surround = earlier - ten - nine
time = np.arange(END) / FS


def curve(points):
    return amp(np.interp(time, *zip(*points)))[:, None]


def soft_edge(x, fadein, fadeout):
    x = x.copy()
    for edge, count in ((x, n(fadein)), (x[::-1], n(fadeout))):
        edge[:count] *= (.5 - .5 * np.cos(np.linspace(0., np.pi, count)))[:, None]
    return x


def nine_voice(key, start, stop, attack, side):
    # Find the body of the second word in the same recorded countdown as Ten.
    # The two editors' source windows stop before the next word. Preserve the
    # natural breath, consonant, vowel and release. Never stretch or tune.
    row = next(r for r in cast['sources'] if int(r['key']) == key)
    require(row['wav'] == base['cast'][str(key)]['record']['wav'], 'Cast mismatch')
    sr = int(row['original']['sample_rate'])
    x = load(CAST / f'{key}.wav', row['wav'], row['length'], sr,
             row['original']['channels'], row['pcm']).mean(axis=1)
    if sr != FS:
        x = signal.resample_poly(x, FS, sr)
    local = section(x, start, stop)
    envelope = np.sqrt(np.maximum(ndimage.uniform_filter1d(local * local, n(.022)), 0.))
    active = np.flatnonzero(envelope > envelope.max() * amp(-21))
    require(len(active) > n(.045), 'Missing recorded Nine')
    a = max(0, int(active[0]) - n(.038))
    b = min(len(local), int(active[-1]) + n(.076))
    target = n(attack) - (int(active[0]) - a)
    y = signal.sosfilt(signal.butter(2, [95, 7950], btype='bandpass', fs=FS, output='sos'), local[a:b])
    y = soft_edge(y[:, None], .009, .055)
    body = np.sqrt(ndimage.uniform_filter1d(y[:, 0] ** 2, n(.080), mode='constant').max())
    gain = min(-20.1 - db(body), -7.6 - db(abs(y).max()))
    y *= amp(gain)
    dest = np.zeros_like(earlier)
    events = [(0., side, 0.), (.011, -.59 * side, -13.8), (.039, .28, -16.2),
              (.083, -.42, -18.3), (.155, .5, -21.2)]
    for delay, pan, trim in events:
        angle = (1. + pan) * np.pi / 4.
        start_at = target + n(delay)
        count = min(END - start_at, len(y))
        z = y if not delay else signal.sosfilt(signal.butter(2, 4480, fs=FS, output='sos'), y, axis=0)
        dest[start_at:start_at+count] += z[:count] * amp(trim) * np.sqrt(2.) * np.array([np.cos(angle), np.sin(angle)])
    Q['cast'][str(key)] = dict(credit={k: row[k] for k in ('by','notice','page','url','source','wav')},
        word='Nine', window=[start, stop], source_pairs_48k=[n(start)+a, n(start)+b],
        output_direct=[target, target+len(y)], attack_pair=n(attack), gain=gain, routes=events)
    print('CHECKPOINT Nine', key, (n(start)+a)/FS, (n(start)+b)/FS, target/FS, gain, flush=True)
    return soft_edge(dest, .001, .012)


# The lower man's second vowel stays just behind the unison. David enters a little
# earlier on Nine. The same two spatial positions were used on the previous beat.
david = nine_voice(259705, 1.859, 2.889, 6.991, .119)
low_nine = nine_voice(433696, 1.057, 1.913, 7.029, -.092)
# Let the recording of the actual party supply the push, especially after the T.
# The opening whoop and sharp clink lie outside the useful part of the street take.
lift = [(5.93, -56.), (5.99, -36.), (6.036, -18.), (6.118, -9.9),
        (6.289, -8.4), (6.38, -11.8), (6.462, -24.), (6.60, -42.)]
new_ten = ten + street * curve(lift) + .46 * low_ten
new_nine = .98 * nine + .61 * david + .48 * low_nine
Q['balance'] = dict(ten=dict(p=1., extra_street_db=lift, dersuperanton=.46),
                    nine=dict(p=.98, davidbain=.61, dersuperanton=.48))
# Meter the full first vowel of Eight as a guide to the new words. Use a modest
# fixed trim on each whole performance, with zero processing on 117.
eight_level = rms(section(later, .018, .47))
for word, layer, t, offset in [('ten', new_ten, 6., -.8), ('nine', new_nine, 7., -.25)]:
    a = rms(section(layer, t+.018, t+.47))
    trim = float(np.clip(eight_level + offset - a, -.9, 1.15))
    layer *= amp(trim)
    Q['balance'][word].update(window_rms=a, trim_db=trim, first_eight_rms=eight_level)

voices = new_ten + new_nine
mix = surround + voices
# A whole-phrase safety trim only if necessary. Never clip individual attacks.
margin = peak4(mix)
if margin > -2.:
    gain = min(0., -2.5 - margin)
    voices *= amp(gain)
    mix = surround + voices
    Q['safety_trim_db'] = gain
mix = mix.astype('<f4')
mix[:n(5.932)] = earlier[:n(5.932)]  # Preserve signed zeros as well as the waveform.
require(pcm(mix[:n(5.932)]) == pcm(earlier[:n(5.932)]), 'Lead-in changed')
require(not np.any(mix[[0,-1]]) and not np.any(later[0]) and peak4(mix) < -.6, 'Unsafe join')


def save(name, x):
    path = OUT / (name + '.wav')
    sf.write(str(path), x, FS, subtype='FLOAT')
    check, fs = sf.read(str(path), always_2d=True, dtype='float32')
    require(fs == FS and x.shape == (END, 2) and np.array_equal(check, x), 'Stem mismatch')
    Q['files'][name] = dict(path=path.name, sha=sha(path), pcm=pcm(x), peak=db(abs(x).max()),
                             rms=rms(x), seconds=[rms(x[i:i+FS]) for i in range(0, END, FS)])


save('claps', mix)
save('fx', mix)
save('score', np.zeros_like(mix))
Q['files']['claps']['peak4'] = peak4(mix)
Q['files']['r'] = dict(Q['files']['claps'], alias='claps')
joined = np.concatenate((mix, later), axis=0)
require(pcm(joined[END:]) == pcm(later), '117 altered')
Q['joined'] = dict(pcm=pcm(joined), roof09=pcm(later), first_unchanged_pairs=n(5.932),
                   peak4=peak4(joined), join=END, edge=joined[END-2:END+2].tolist(),
                   direct_step=float(abs(joined[END]-joined[END-1]).max()))


def monitor(name, x, start):
    b = io.BytesIO()
    sf.write(b, x, FS, format='WAV', subtype='PCM_16')
    raw = b.getvalue()
    path = OUT / (name + '.b64')
    path.write_bytes(base64.b64encode(raw))
    Q['monitors'][name] = dict(first_pair=start, pairs=len(x), pcm_f32le=pcm(x), file=path.name,
                               wav_sha=digest(raw), b64_sha=sha(path), format='48kHz stereo PCM16')


monitor('joined', joined, 0)
monitor('opening', mix, 0)
monitor('crossing', section(joined, 4.5, 10.5), n(4.5))
Q['timed'] = []
for a, b in [(0., 3.), (3., 4.), (4., 5.), (5., 5.93), (5.93, 6.), (6., 6.45),
             (6.45, 6.94), (6.94, 7.), (7., 7.45), (7.45, 7.9), (7.9, 8.),
             (8., 8.1), (8., 8.45), (8.45, 9.), (9., 9.45), (15., 16.), (16., 20.)]:
    v = section(joined, a, b)
    Q['timed'].append(dict(seconds=[a,b], rms=rms(v), peak=db(abs(v).max()),
                           peak_pair=n(a)+int(np.argmax(abs(v).max(axis=1))),
                           previous_rms=rms(section(earlier,a,b)) if b <= 8 else None))
Q['limits'] = 'Measurements only. Judge excitement, continuity and timbre by listening. Private study.'
(OUT/'record.json').write_text(json.dumps(Q, indent=1, allow_nan=False)+'\n')
print('CHECKPOINT restored opening', Q['files']['claps']['seconds'], Q['joined'], flush=True)
