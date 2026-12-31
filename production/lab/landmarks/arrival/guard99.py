from pathlib import Path as P
import sys,os,json,hashlib,subprocess as sp
def verified():
    uid=os.environ.get('NY27_CLOUD_GPU','')
    if (sys.platform!='linux' or os.environ.get('NY27_PROVIDER')!='Voyager'
            or not uid.startswith('GPU-') or not P('/dev/nvidiactl').exists()
            or not P(os.environ['NY27_REQUEST_FILE']).is_file()
            or sp.check_output(['nvidia-smi','--query-gpu=uuid','--format=csv,noheader'],text=True).splitlines()!=[uid]):
        raise RuntimeError('No verified Voyager GPU. Pause and notify owner.')
    return uid
GPU=verified()
def sha(p):
    return hashlib.sha256(P(p).read_bytes()).hexdigest()
