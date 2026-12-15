"""Build original tileable surface studies and shop graphics for the district."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import math
import random

OUT=Path(__file__).resolve().parents[1]/"assets"/"district"
OUT.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(39)
r=random.Random(39)
def noise(n,m,s):
    a=Image.fromarray(rng.integers(0,255,(s,s),dtype=np.uint8))
    return (np.asarray(a.resize((n,m),Image.Resampling.BICUBIC),dtype=float)-128)/64
def surface(name, color, fine, coarse, kind):
    n=512
    q=rng.normal(0,fine,(n,n))+noise(n,n,20)*coarse+noise(n,n,6)*coarse*.7
    im=Image.fromarray(np.uint8(np.clip(np.array(color)+q[:,:,None],0,255)))
    d=ImageDraw.Draw(im)
    if kind=="pave":
        for j in range(8):
            for i in range(-1,5):
                x=i*128+(j%2)*64;y=j*64
                d.line((x,y,x+126,y),fill=(96,90,83),width=3)
                d.line((x,y,x,y+62),fill=(100,95,87),width=3)
                d.line((x+3,y+3,x+125,y+3), fill=(198,187,166),width=2)
    if kind=="road":
        for _ in range(2700):
            x,y=r.randrange(n),r.randrange(n)
            shade=r.randrange(60,106)
            d.line((x,y,x+r.choice([0,1,2]),y),fill=(shade,shade+1,shade+2))
        for _ in range(3):
            x,y=r.randrange(n),r.randrange(n)
            pts=[(x,y)]
            for j in range(17):
                x+=r.randrange(-11,12);y+=r.randrange(3,11);pts.append((x,y))
            d.line(pts,fill=(52,51,50),width=1)
    if kind=="shutter":
        for y in range(0,n,12):
            d.line((0,y,n,y),fill=(112,110,103),width=3)
            d.line((0,y+4,n,y+4),fill=(207,205,194),width=2)
    if kind=="glass":
        for j in range(n):
            f=j/n
            c=(int(121-76*f),int(162-91*f),int(169-82*f))
            d.line((0,j,n,j),fill=c)
        for _ in range(13):
            x=r.randint(-80,n);y=r.randint(190,n-12);w=r.randint(19,85)
            d.rectangle((x,y,x+w,n),fill=r.choice([(67,105,115),(72,111,120),(78,116,122)]))
        for _ in range(2):
            x=r.randrange(n);d.polygon([(x,0),(x+24,0),(x-42,n),(x-57,n)],fill=(122,156,160))
    im.save(OUT/(name+".jpg"),quality=91)
surface("asphalt",(78,78,76),7,4,"road")
surface("stone",(174,164,145),3.5,4,"pave")
surface("plaster",(225,221,207),3,8,"wall")
surface("shutter",(172,171,161),3,4,"shutter")
surface("glass",(100,130,135),0,0,"glass")
surface("soil",(100,89,62),8,12,"soil")
surface("water",(92,132,130),1,5,"water")
n,m=2048,512
cloud=noise(n,m,15)+.52*noise(n,m,43)+.25*noise(n,m,95)
out=np.zeros((m,n,3),np.uint8)
for y in range(m):
    t=y/(m-1)
    base=np.array([85,146,178])*(1-t)+np.array([247,217,178])*t
    weight=np.clip((cloud[y]-.05)*.7,0,.8)*(1-t*.7)
    out[y]=np.uint8(base*(1-weight[:,None])+np.array([241,227,209])*weight[:,None])
Image.fromarray(out).save(OUT/"sky.jpg",quality=90)

shops=[
("ಮಲ್ಲಿಗೆ","MALLIGE","FLOWER MARKET","07 • 30",(37,84,74),(250,225,166)),
("ಉಡುಪಿ ದರ್ಶಿನಿ","UDUPI DARSHINI","COFFEE  /  TIFFIN","EST. 1984",(128,53,40),(255,237,175)),
("ನಗರ ಕೇಂದ್ರ","NADI","URBAN INTELLIGENCE CENTRE","FIELD OFFICE",(22,48,55),(164,239,209)),
("ಪುಸ್ತಕ ಮನೆ","PUSTAKA MANE","BOOKSELLERS  &  STATIONERS","SINCE 1976",(40,71,91),(238,224,185)),
("ಬಸವನಗುಡಿ","BASAVANA","CYCLE WORKS","REPAIRS",(49,84,84),(255,211,127)),
("ಸಹಕಾರಿ","SAHAKARI","HANDLOOM  SOCIETY","NO. 18",(127,68,57),(255,231,192)),
("ಮಾರುಕಟ್ಟೆ","SANTHE","FRESH  PRODUCE","DAILY",(58,96,55),(241,228,185)),
("ಲಕ್ಷ್ಮಿ","LAKSHMI","MEDICAL STORES","24 HOURS",(32,85,87),(227,249,224)),
("ಕೆರೆ ಉದ್ಯಾನ","KERE KATTE","LAKE  WALK","EAST GATE",(39,71,64),(235,216,169)),
("ವಿವೇಕ","VIVEKA","MUSIC  &  RECORDS","SINCE 1968",(98,57,61),(248,218,179))]
def font(n,bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/"+("bahnschrift.ttf" if bold else "segoeui.ttf"),n)
# Kannada line is rasterized by Windows DirectWrite in the second authoring step.
for i,(local,title,sub,detail,bg,fg) in enumerate(shops):
    im=Image.new("RGB",(1024,256),bg);d=ImageDraw.Draw(im)
    d.rectangle((9,9,1014,246),outline=tuple(int(v*.85) for v in fg),width=3)
    d.text((38,79),title,font=font(89,True),fill=fg,stroke_width=1)
    d.text((40,190),sub,font=font(31),fill=fg)
    d.text((980,39),detail,anchor="ra",font=font(27),fill=fg)
    im.save(OUT/f"sign{i}.png")
# Leaf clusters built from individual lanceolate leaves, varied by species.
for species in range(3):
    n=384
    im=Image.new("RGBA",(n,n));d=ImageDraw.Draw(im)
    clusters=[]
    for j in range(22):
        a=r.random()*math.tau;rr=r.random()**.5*.73
        cx=.5+math.cos(a)*rr*.43; cy=.5+math.sin(a)*rr*.43
        clusters.append((cx,cy,r.uniform(.075,.17)))
    leaves=[]
    for cx,cy,rr in clusters:
        for j in range(115):
            a=r.random()*math.tau;ra=rr*r.random()**.6
            x,y=cx+math.cos(a)*ra,cy+math.sin(a)*ra
            b=1.02-.38*y+.22*(1-x)+r.uniform(-.19,.14)
            leaves.append((y,x,b,cy))
    for y,x,b,cy in sorted(leaves,reverse=True):
        src=[(84,106,56),(102,124,68),(64,103,81)][species]
        color=tuple(min(255,int(v*b)) for v in src)+(255,)
        px=x*n;py=y*n;rx=r.uniform(2.6,6.2);ry=r.uniform(1.4,3.9)
        d.polygon([(px-rx,py+ry*.3),(px-.4*rx,py-ry),(px+.48*rx,py-.7*ry),(px+rx,py-.2*ry),(px+.4*rx,py+.8*ry),(px-.35*rx,py+ry)],fill=color)
    im.save(OUT/f"leaves{species}.png")
shadow=Image.new("RGBA",(256,256))
d=ImageDraw.Draw(shadow)
for _ in range(650):
    a=r.random()*math.tau;rr=r.random()**.5*.46
    x=128+math.cos(a)*rr*256;y=128+math.sin(a)*rr*219;w=r.uniform(4,16)
    d.ellipse((x-w,y-w*.62,x+w,y+w*.62),fill=(31,35,27,r.randrange(38,82)))
shadow.filter(ImageFilter.GaussianBlur(1.5)).save(OUT/"shade.png")
