from prepare_scans import model,metadata,fetch,OUT
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from PIL import Image
def interiors(k):
    data=metadata(k)
    hdr=cv2.imread(str(fetch(data['hdri']['2k']['hdr'])),cv2.IMREAD_UNCHANGED)[:,:,::-1]
    y,x=np.mgrid[-1:1:320j,-1:1:768j];width,height=hdr.shape[1],hdr.shape[0]
    for i,ang in enumerate([.2,2.0]):
        lon=(np.arctan(x*1.45)+ang)/(2*np.pi)+.5
        lat=.5+np.arctan(y*.7/np.sqrt(1+(x*1.45)**2))/np.pi
        out=cv2.remap(hdr,np.float32(lon%1*width),np.float32(lat*height),cv2.INTER_LINEAR)
        out*=.28/max(.0001,float(np.median(out)));out=out/(1+out)
        Image.fromarray(np.uint8(out.clip(0,1)**(1/2.2)*255)).save(OUT/f'{k}{i}.jpg',quality=89)
with ThreadPoolExecutor(5) as pool:
    jobs=[pool.submit(model,'modular_urban_apartments_facade')]+[pool.submit(interiors,k) for k in ['decor_shop','phone_shop','carpentry_shop_01']]
    for job in jobs:job.result()
