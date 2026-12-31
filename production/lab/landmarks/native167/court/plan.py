"""The seven archived set-ups and 117 negative identities, Modal worker only."""
from pathlib import Path
import hashlib
import json
import os
import sys

P = Path
HERE = P(__file__).resolve().parent
if (not __debug__ or sys.platform != 'linux' or not os.getenv('MODAL_TASK_ID')
        or os.getenv('NY27_PROVIDER') != 'Modal' or not P('/dev/nvidiactl').is_char_device()
        or HERE != P.cwd() / 'lab/landmarks/native167/court'):
    raise RuntimeError('Verified Modal GPU required. Stop and notify the owner.')
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent.parent / 'arrival'))
import guard99 as gate


def require(ok, msg):
    if not ok:
        raise RuntimeError('Courtyard 167 withheld. ' + msg)


def verified():
    require(gate.verified() == gate.GPU, 'The Modal GPU changed.')


verified()
EDIT = P('records/smallhours01.edit.json')
PROOF = P('../../Reviews/Midnight/Tests/Evidence/7c1406c708b5-preencode.json')
SRC = 'afeb92574e0931d7cca9977833ad0eb33c39ac320a6816d894208d5748665065'
EXPORT = '7c1406c708b5b737e6872ab7c0731949da3d7ff8cda5b7f73b647c6683540404'
# Each archive includes handles outside the edit. Keep those identical,
# especially f213–222 in the support interval of the vertical move.
# tuple = method, edit in/out, original Blender range, objects/materials/rig/surfaces
EDL = {
    'goldrail02': ('edgecatch.test', 144, 178, 144, 186, (1576, 432, 314, 14)),
    'steadyleft01': ('steadycompany.first', 178, 186, 178, 186, (1576, 432, 314, 14)),
    'steadyright01': ('steadycompany.second', 186, 197, 186, 207, (1574, 431, 314, 14)),
    'answerback01': ('withfriends.near', 197, 207, 197, 207, (1574, 431, 314, 14)),
    'recoil02': ('shortbreath.after', 207, 213, 207, 223, (2069, 498, 434, 14)),
    'answerback02': ('withfriends.high', 213, 223, 213, 223, (2069, 498, 434, 14)),
    'vertical01': ('straightup.run', 223, 240, 213, 240, (2069, 498, 434, 14)),
}
edit = json.loads(EDIT.read_text())
proof = json.loads(PROOF.read_text())
require((edit['name'], edit['first'], edit['end']) == ('smallhours01', 48, 336)
        and proof['hash'] == SRC and proof['paired_export'] == EXPORT
        and (proof['width'], proof['height'], proof['fps'], proof['frames']) == (640, 360, 24, 288),
        'The archived 117 source record changed.')
shots = {s['take']: s for s in edit['shots'][2:9]}
require(list(shots) == list(EDL), 'Wrong 164 edit.')
for take, (_, first, stop, *_) in EDL.items():
    require((shots[take]['start'], shots[take]['end']) == (first, stop),
            'Wrong edit boundaries for ' + take)


def job(tag, lo, hi, take):
    req = json.loads(P(os.environ['NY27_REQUEST_FILE']).read_text())
    first, stop = EDL[take][1:3]
    require(req['request'] == tag and __import__('re').fullmatch('earth167[a-z0-9_]*', tag)
            and first <= int(lo)-96 < int(hi)-96 <= stop, 'Unassigned request.')
    return list(range(int(lo)-96, int(hi)-96))


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def previous(f):
    name = 'finish165a' if f < 192 else 'finish165b'
    root = P('records/cloud') / name / 'files/Production/Midnight/records' / name
    summary = json.loads((root / 'report.json').read_text())
    require(summary['tag'] == name and summary['provider'] == 'Modal'
            and summary['count_changed'] == summary['outside_mask_changed'] == 0,
            'No clean material control from 165.')
    row = summary['frames'][f-(144 if f < 192 else 192)]
    path = root / 'report.json'
    require(row['f'] == f and row['k'] == f+96
            and row['outside_source_sha256'] == row['outside_result_sha256']
            and row['source_rgb'] == proof['records'][f-48]['rgb'], 'Wrong 165 control.')
    return path, row


def archive(take):
    root = P('stages') / take
    checks = shots[take]['checks']
    for name in ('conditions.json', 'script.zip', 'work.jsonl'):
        require(gate.sha(root / name) == checks[name], 'Changed take file ' + str(root / name))
    method, first, stop, a, b, counts = EDL[take]
    old = json.loads((root / 'work.jsonl').read_text())
    settings = json.loads((root / 'conditions.json').read_text())
    shutter, samples = (.548, 118) if first < 207 else (.624, 88)
    require((settings['width'], settings['shutter'], settings['samples']) == (640, shutter, samples)
            and old['rc'] == 0 and not old['missing'] and old['frames'] == list(range(a, b))
            and old['command'][-6:-3] == [method, f'{a}:{b}', str(root)]
            and 'STAGE ' + method + ' ' + ' '.join(map(str, counts)) in old['device'],
            'Different archived range or camera setup for ' + take)
    return root / 'script.zip', settings
