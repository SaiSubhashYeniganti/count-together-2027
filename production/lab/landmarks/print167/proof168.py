"""Compare the affected interval on the Modal worker."""
from master167 import GPU,check,gpu,P,sha,json,sp,np
import cv2 as cv
from concurrent.futures import ThreadPoolExecutor
cv.setNumThreads(2)
base=P('records/patch168')
movie=base/'168.mp4'
before=P('records/cloud/master167r/files/Production/Midnight/records/release167/167.mp4')
receipt=json.loads((base/'report.json').read_text())
check(GPU==gpu() and sha(movie)==receipt['movie_sha256'] and sha(before)==receipt['prior'],'Files changed')
def extract(p):
    cmd=['ffmpeg','-v','error','-nostdin','-xerror','-threads','3','-ss','11.5','-i',str(p),'-filter_threads','2','-an','-frames:v','42','-vf','zscale=matrixin=709:matrix=gbr:rangein=limited:range=full:chromalin=left:filter=spline36,format=gbrp,format=rgb24','-pix_fmt','rgb24','-threads:v','1','-f','rawvideo','pipe:1']
    return np.frombuffer(sp.check_output(cmd),dtype=np.uint8).reshape(42,1080,1920,3)
a,b=extract(before),extract(movie)
check(np.array_equal(a[:6],b[:6]) and np.array_equal(a[33:],b[33:]),'Neighbour mismatch')
def save(p,img):
    check(cv.imwrite(str(base/p),cv.cvtColor(img,cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,98,cv.IMWRITE_JPEG_SAMPLING_FACTOR,cv.IMWRITE_JPEG_SAMPLING_FACTOR_444]),'write')
for j in range(0,42,6):
    tiles=[cv.resize(t,(640,360),interpolation=cv.INTER_AREA) for t in b[j:j+6]]
    save('new%d.jpg'%(276+j),np.vstack([np.hstack(tiles[:3]),np.hstack(tiles[3:])]))
for k in (285,287,290,294,296,300,304,307,309):
    x,y=a[k-276],b[k-276]
    save(f'wall{k}.jpg',np.hstack([im[340:975,582:1362] for im in [x,y]]))
    if k in (290,296,304):save('native%d.jpg'%k,y)
print('COMPLETE wall comparisons',flush=True)
