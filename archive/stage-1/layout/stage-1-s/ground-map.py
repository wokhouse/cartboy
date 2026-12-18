"""One scale and crop per row, component side, from aligned drilled artwork."""
from PIL import Image,ImageDraw,ImageFont
from delta import film, F, sha
from copper import sh,Point,box,D,R,drills
from shapely.affinity import rotate,translate
import json,csv
with (R/'ground-cuts.csv').open()as f:cases={(float(t['x_mm']),float(t['y_down_mm'])):t for t in csv.DictReader(f)if t['test'] in ('old','new')}
old=D/'control/1q/cart-F_Cu.gtl.ref';assert sha(old)=='ef157e35f8478762c2463d514a8c9a6b075e27d77f679441afd3fff6f936dceb'
planes=film(old),film(F/'cart-F_Cu.gtl');holes=sh.union_all(drills(True)+drills(False));a,b=[p.difference(holes)for p in planes]
add=b.difference(a);marks=[(51.85,50.33,90),(57.7,59.66,0)];new=[(52.6,50.60,45),(58.21,60.205,90)]
pads=json.loads((D/'board.json').read_bytes())['pads'];pin={p['ref']+'.'+str(p['pin']):p for p in pads}
bg='#0c1721';blank='#101f2b';base='#334859';trace='#53a5cc';fresh='#58ebba';txt='#edf6ff';muted='#a6b8c8';hot='#ffaf65'
W,H=1680,1110;im=Image.new('RGB',(W,H),bg);g=ImageDraw.Draw(im)
def text(x,y,s,size,col=txt,bold=False,anchor='lm'):
    g.text((x,y),s,font=ImageFont.truetype('DejaVuSans'+('-Bold'if bold else '')+'.ttf',size),fill=col,anchor=anchor)
text(42,54,'pull-down ground paths',45,bold=True);text(W-42,54,'1s   /   bench review only',26,muted,anchor='rm')
text(44,120,'1q    /    single exit',29,trace,True);text(861,120,'1s    /    two exits',29,fresh,True)
for row,(name,xc,yc) in enumerate([('R61.2',51.48,50.37),('R30.2',57.92,59.50)]):
    p=pin[name];x,y=p['x'],p['y'];cx=xc;cy=yc;scale=143
    for col,layer in enumerate((a,b)):
        left=43+col*817;top=157+row*423;w=777;h=397
        xy=lambda i,j:(round(left+w/2+(i-cx)*scale),round(top+h/2+(-j-cy)*scale))
        region=box(cx-w/(2*scale),-cy-h/(2*scale),cx+w/(2*scale),-cy+h/(2*scale))
        def draw(m,c):
            for shape in sh.get_parts(m.intersection(region)):
                if shape.geom_type!='Polygon' or shape.area<1e-8:continue
                g.polygon([xy(i,j)for i,j in shape.exterior.coords],c)
                for hole in shape.interiors:g.polygon([xy(i,j)for i,j in hole.coords],blank)
        g.rectangle((left,top,left+w,top+h),fill=blank);draw(layer,base)
        cur,=[s for s in sh.get_parts(layer) if s.covers(Point(x,-y))];draw(cur,trace)
        if col:draw(add,fresh)
        px,py=xy(x,-y);g.rounded_rectangle((px-50,py-24,px+50,py+24),6,bg);text(px,py,name,23,txt,True,'mm')
        for i,j,theta in [marks[row]]+([new[row]]if col else []):
            cut=translate(rotate(box(-.025,-.16,.025,.16),theta),i,-j)
            case=cases[i,j];assert case['locator']==name
            assert all(abs(a-b)<1e-6 for a,b in zip(cut.bounds,[float(case['left']),-float(case['bottom']),float(case['right']),-float(case['top'])]))
            assert abs(layer.intersection(cut).area-float(case['area_mm2']))<1e-6
            draw(cut,hot)
text(44,1033,'original ground',24,trace,True);text(307,1033,'added copper',24,fresh,True);text(552,1033,'test cuts',24,hot,True)
text(44,1076,'front copper only    /    component side    /    each cut tested separately',22,muted)
g.line([1445,1049,1588,1049],txt,4);text(1429,1049,'1 mm',23,txt,False,'rm')
im.save(R/'ground-map.png')