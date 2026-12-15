"""Acquire CC0 Poly Haven scans and prepare compact district material maps.

Development tool. The game uses the processed assets offline. The original
downloads are cached outside the shipped project in the OS temporary folder.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import gettempdir
from hashlib import md5
from io import BytesIO
import json
import requests
import cv2
import numpy as np
from PIL import Image, ImageEnhance
CACHE=Path(gettempdir())/'bengaluru-polyhaven'
OUT=Path(__file__).resolve().parents[1]/'assets'/'renaissance'/'district'
CACHE.mkdir(exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
surface_ids={'asphalt':'asphalt_04','stone':'pavement_04','plaster':'plastered_wall_04','shutter':'rusty_metal_shutter','soil':'brown_mud','brick':'brick_wall_001'}
model_ids=['cement_bag','painted_wooden_bench','plastic_crate_01','wooden_crate_02','concrete_road_barrier','shrub_02','jacaranda_tree']
sky_ids={'sky':'kloofendal_38d_partly_cloudy_puresky','storm_sky':'kloofendal_overcast_puresky'}

def metadata(k):
    path=CACHE/(k+'.json')
    if not path.exists():
        response=requests.get('https://api.polyhaven.com/files/'+k,timeout=30);response.raise_for_status();path.write_text(response.text)
    return json.loads(path.read_text())

def fetch(entry):
    name=entry['url'].split('/')[-1];dest=CACHE/name
    if not dest.exists() or dest.stat().st_size!=entry['size']:
        response=requests.get(entry['url'],timeout=120);response.raise_for_status()
        if md5(response.content).hexdigest()!=entry['md5']:raise ValueError(name)
        dest.write_bytes(response.content)
    return dest

def surface(item):
    target,k=item;meta=metadata(k)
    images={}
    for name,options in [('color',['Diffuse','diff','diffuse']),('arm',['arm']),('normal',['nor_gl'])]:
        key=next(i for i in options if i in meta)
        path=fetch(meta[key]['1k']['jpg'])
        images[name]=Image.open(path).convert('RGB')
    color=np.asarray(images['color']).astype(np.float32)/255
    arm=np.asarray(images['arm']).astype(np.float32)/255
    ao=.69+.31*arm[:,:,0:1]
    color=np.uint8(np.clip(color*ao*255,0,255))
    images['normal'].resize((512,512),Image.Resampling.LANCZOS).save(OUT/(target+'_normal.jpg'),quality=88)
    images['arm'].resize((512,512),Image.Resampling.LANCZOS).save(OUT/(target+'_arm.jpg'),quality=87)
    Image.fromarray(color).save(OUT/(target+'.jpg'),quality=92)

def sky(item):
    target,k=item;meta=metadata(k)
    p=fetch(meta['hdri']['2k']['hdr'])
    bgr=cv2.imread(str(p),cv2.IMREAD_UNCHANGED)
    # One global exposure per capture, a soft highlight curve and sRGB output.
    linear=bgr[:,:,::-1].clip(0,100)
    sampled=linear[int(linear.shape[0]*.20):int(linear.shape[0]*.48)]
    exposure=.74/max(.01,float(np.median(sampled)))
    x=linear*exposure
    x=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)
    srgb=np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
    # Dome starts ten degrees below the horizon; source is equirectangular.
    im=Image.fromarray(np.uint8(np.clip(srgb,0,1)*255))
    im.crop((0,0,im.width,int(im.height*.551))).save(OUT/(target+'.jpg'),quality=91)
    
def model(k):
    meta=metadata(k);entry=meta['gltf']['1k']['gltf'];fetch(entry)
    for n,v in entry['include'].items():
        if n.endswith('.bin') or '_diff_' in n or '_arm_' in n:fetch(v)
    if k=='jacaranda_tree':fetch(meta['leaves_alpha']['1k']['jpg'])
    if k=='shrub_02':fetch(meta['Alpha']['1k']['jpg'])

if __name__=='__main__':
    with ThreadPoolExecutor(8) as pool:
        jobs=[pool.submit(surface,x) for x in surface_ids.items()]+[pool.submit(sky,x) for x in sky_ids.items()]+[pool.submit(model,x) for x in model_ids]
        for f in jobs:
            try:f.result()
            except Exception as e:print('Asset failed',repr(e),flush=True)
    print('Assets ready at',OUT)
