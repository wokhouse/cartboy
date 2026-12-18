"""Compare the actual Gerber geometry of the two assembly options. Front view, same scale."""
from copper import *
from PIL import Image,ImageDraw,ImageFont
old=Path(sys.argv[1]);z=2
im=Image.new('RGB',(1430*z,1028*z),'#F4F4F1');d=ImageDraw.Draw(im)
def label(x,y,s,size,color='#132F34',bold=False,anchor='lm'):
    d.text((x*z,y*z),s,font=ImageFont.truetype('DejaVuSans'+('-Bold'if bold else '')+'.ttf',size*z),fill=color,anchor=anchor)
label(44,50,'U2 and U3    /    pad width at 0.40 mm pitch',31,bold=True)
label(1385,53,'BENCH   /   NOT FOR ORDER',17,'#A5432E',True,'rm')
label(42,106,'1k     /     reference width',23,bold=True);label(742,106,'1l     /     wider copper trial',23,bold=True)
for i,parent in enumerate([old,D]):
    f=parent/'review/film';b=json.loads((parent/'board.json').read_bytes());x=43+i*698
    def shapes(ext):return [shape(v)for obj in g.GerberFile.open(next(f.glob('*.'+ext))).objects for v in obj.to_primitives(g.MM)]
    cu=sh.union_all(shapes('gtl'));mask=sh.union_all(shapes('gts'));paste=sh.union_all(shapes('gtp'))
    for j,r in enumerate(['U2','U3']):
        y=140+j*365;u=b['parts'][r]['x'];v=b['parts'][r]['y']+(1.4 if r=='U2' else 1.05);scale=270
        clip=box(u-1.196,-v-.56,u+1.196,-v+.56)
        def point(pt):return (z*(x+(pt[0]-u+1.196)*scale),z*(y+(-pt[1]-v+.56)*scale))
        def draw(geometry,col,edge=False):
            for p in sh.get_parts(geometry.intersection(clip)):
                if p.geom_type!='Polygon':continue
                vertices=[point(c)for c in p.exterior.coords]
                if edge:d.line(vertices,fill=col,width=2*z)
                else:d.polygon(vertices,fill=col)
        draw(clip,'#123138');draw(cu,'#47827D');draw(cu.intersection(mask),'#EFBB70');draw(paste,'#FEF5DF');draw(mask,'#68E2DA',True)
        for k in range(5):
            label(x+scale*(1.196+.40*(k-2)),y+151,str(k+1),17,'#132F34',True,'mm')
        label(x,y+328,r+'   /   pins 1–5',18,bold=True)
        p=[o for o in b['pads'] if o['ref']==r and o['pin']==3][0];width=p['w'];web=.4-width-2*(.02 if i else .025)
        label(x+645,y+328,f'{width:.2f} pad    /    {.4-width:.2f} gap    /    {web:.2f} mask strip',18,anchor='rm')
for a,t,color in [(47,'covered copper','#47827D'),(363,'exposed copper','#EFBB70'),(718,'paste','#FEF5DF'),(922,'mask opening edge','#68E2DA')]:
    d.rectangle((a*z,898*z,(a+26)*z,922*z),fill=color,outline='#365E62',width=z);label(a+40,910,t,19)
label(46,973,'front view   /   dimensions in mm   /   reference paste width: 0.20 mm in both plots',19,'#365E62')
im.resize((1430,1028),Image.Resampling.LANCZOS).save(R/'pad-trial.png')
