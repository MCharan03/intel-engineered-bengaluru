"""Make a three-build street and water comparison from recorded renders."""
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/bengaluru/b3'
for name,files in {
  'comparison-market.png':[
    ROOT/'evidence/renaissance/original/street.jpg',
    OUT/'comparison-b1b2-street.jpg',OUT/'01-dawn-market.png'],
  'comparison-water.png':[
    ROOT/'evidence/renaissance/original/water.jpg',
    OUT/'comparison-b1b2-water.jpg',OUT/'05-floodwater-closeup.png']}.items():
    tile_w,tile_h=640,360
    canvas=Image.new('RGB',(tile_w*3,(tile_h+34)),'#09191d');draw=ImageDraw.Draw(canvas)
    for i,(path,label) in enumerate(zip(files,('Renaissance','B1/B2','B3 candidate'))):
        image=Image.open(path).convert('RGB');image.thumbnail((tile_w,tile_h))
        thumb=Image.new('RGB',(tile_w,tile_h),'#10282d');thumb.paste(image,((tile_w-image.width)//2,(tile_h-image.height)//2))
        canvas.paste(thumb,(i*tile_w,0));draw.text((i*tile_w+14,tile_h+10),label,fill='#e6f1e8')
    canvas.save(OUT/name)
    print(name,canvas.size)


