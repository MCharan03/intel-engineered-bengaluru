from PIL import Image,ImageDraw
from pathlib import Path
import sys
folder=Path('evidence/renaissance')/sys.argv[1]
files=sorted(folder.glob('*.jpg'))
sheet=Image.new('RGB',(1200,250*((len(files)+2)//3)))
for i,f in enumerate(files):
    im=Image.open(f);im.thumbnail((400,225))
    x,y=i%3*400,i//3*250;sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x,y+225),f.stem)
sheet.save(folder.parent/(folder.name+'.png'))
