"""Compare the full-width copper in the two front films at the same scale, looking down."""
from PIL import Image,ImageFont,ImageDraw
from delta import films,film
from copper import sh,R,F,drills,Point,box,read
import json,math
bg='#0c1721';pane='#142636';base='#486276';metal='#6acacb';new='#86e5b4';hi='#ffc27d';txt='#f4f7f9';light='#acbfcc'
im=Image.new('RGB',(1810,1000),bg);g=ImageDraw.Draw(im)
def text(x,y,s,size=24,col=txt,bold=False,anchor='lm'):
    g.text((x,y),s,font=ImageFont.truetype('DejaVuSans'+('-Bold'if bold else '')+'.ttf',size),fill=col,anchor=anchor)
text(45,51,'U12    /    3.3 V junction',41,bold=True);text(1765,51,'front copper    /    bench review only',25,light,False,'rm')
holes=sh.union_all(drills(True)+drills(False));mask=sh.union_all(list(read('gts')))
scale=235;top=167;bottom=819;left=45;w=837;cx,cy=93.05,45.98
region=box(cx-w/(2*scale),-cy-(bottom-top)/(2*scale),cx+w/(2*scale),-cy+(bottom-top)/(2*scale))
for col,plotted in enumerate(films(0)):
    layer=plotted.difference(holes).intersection(region)
    supply,=[p for p in sh.get_parts(layer)if p.covers(Point(94.054,-46))]
    assert supply.covers(Point(92.42,-46))
    a=left+col*881
    text(a,121,['1r    /    diagonal branches','1s    /    joined supply tracks'][col],29,[metal,new][col],True)
    def xy(i,j):return round(a+w/2+(i-cx)*scale), round((top+bottom)/2+(-j-cy)*scale)
    def draw(m,c):
        for part in sh.get_parts(m):
            if part.geom_type!='Polygon' or part.area<1e-8:continue
            g.polygon([xy(i,j)for i,j in part.exterior.coords],c)
            for hole in part.interiors:g.polygon([xy(i,j)for i,j in hole.coords],pane)
    g.rectangle([a,top,a+w,bottom],pane);draw(layer,base);draw(supply,[metal,new][col]);draw(supply.intersection(mask),'#d4ece6')
    for name,x,y in [('C24.1',92.42,46),('U12.5',94.054,46),('U12.4',94.054,45.35),('U12.6',94.054,46.65)]:
        px,py=xy(x,-y);text(px,py,name,24,bg if y==46 else txt,True,'mm')
    x,y=xy(*[(92.82,-45.93),(92.82,-45.93)][col]);g.ellipse([x-61,y-61,x+61,y+61],outline=hi if not col else txt,width=3)
    text(a,872,['0.03355 mm gap','continuous copper across the gap'][col],27,[hi,new][col],True)
    text(a,922,['U12.5 to C24.1     /     2.180 mm','U12.5 to C24.1     /     1.634 mm'][col],23,light)
    g.line([a+w-scale,908,a+w,908],txt,4);text(a+w-scale//2,933,'1 mm',20,txt,False,'mm')
im.save(R/'junction.png')
