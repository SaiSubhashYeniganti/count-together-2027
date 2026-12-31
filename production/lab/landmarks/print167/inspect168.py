from master167 import gpu,GPU,check,sp,sys
from concurrent.futures import ThreadPoolExecutor
check(gpu()==GPU,"wrong worker")
def run(name):
    sp.run([sys.executable,'-B',name],check=True)
with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(run,['lab/landmarks/print167/proof168.py','lab/landmarks/print167/player168.py','lab/landmarks/fields167/check168.py']))
check(gpu()==GPU,"worker changed")
