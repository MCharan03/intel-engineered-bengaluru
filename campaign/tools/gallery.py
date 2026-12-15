from pathlib import Path
from PIL import Image,ImageDraw
root=Path('evidence/renaissance')
names=['opening','street','hero','buildings','traffic','trees','vision','nadi','monsoon','water','repair0','before','after','ending','technology']
im=Image.new('RGB',(2400,((len(names)+3)//4)*360),'#0b1e20')
d=ImageDraw.Draw(im)
for i,name in enumerate(names):
 p=root/'renaissance'/f'{name}.jpg'
 if not p.exists():continue
 tile=Image.open(p);tile.thumbnail((594,328))
 x=(i%4)*600+3;y=(i//4)*360
 im.paste(tile,(x,y));d.text((x+8,y+332),name,fill='#eff3e8')
im.save(root/'improved-gallery.jpg',quality=91)
old=root/'original';new=root/'renaissance'
for name in ['street','hero','traffic','trees','water','before','after']:
 if (old/(name+'.jpg')).exists() and (new/(name+'.jpg')).exists():
  a=Image.open(old/(name+'.jpg')).resize((960,540));b=Image.open(new/(name+'.jpg')).resize((960,540))
  Image.new('RGB',(1920,580),'#102123').paste(a,(0,0))
  pair=Image.new('RGB',(1920,580),'#102123');pair.paste(a,(0,0));pair.paste(b,(960,0));ImageDraw.Draw(pair).text((20,550),"Original",fill="white");ImageDraw.Draw(pair).text((980,550),"Renaissance",fill="white")
  pair.save(root/f'compare-{name}.jpg',quality=88)
