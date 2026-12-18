"""Side-by-side detail from actual front copper, plated bores and nominal bodies."""
from copper import *
from PIL import Image,ImageDraw,ImageFont
from shapely.ops import nearest_points
from pathlib import Path
from statistics import mean
import local
s=2;img=Image.new('RGB',(1360*s,862*s),'#F1F5F2');d=ImageDraw.Draw(img)
def text(x,y,t,size,color='#172E31',bold=False,align='lm'):
    f=ImageFont.truetype('DejaVuSans'+('-Bold'if bold else '')+'.ttf',size*s);d.text((x*s,y*s),t,fill=color,font=f,anchor=align)
def line(a,b,col,w=1):d.line([a,b],fill=col,width=w*s)
def dot(o,n,fill):
    x,y=o;d.ellipse([x-n*s,y-n*s,x+n*s,y+n*s],fill)
text(44,44,'U2 / C5     clearance at the USB protection circuit',29,bold=True)
text(1315,45,'BENCH   /   HOLD',16,'#AE4F35',True,'rm')
for off,src,tag,col in [(43,Path(sys.argv[1]),'1j','#A8412B'),(691,D,'1k','#0B6759')]:
    board=json.loads((src/'board.json').read_bytes());refs=json.loads((src/'envelopes.json').read_bytes())['bodies']
    scale=64;f=src/'review/film';bg='#102C31';clip=box(8.7,-45.65,18.45,-36.40)
    def xy(pt):return (s*(off+(pt[0]-8.7)*scale),s*(144+(-pt[1]-36.4)*scale))
    def paint(gm,ink):
        p=gm.intersection(clip)
        for t in sh.get_parts(p):
            if t.geom_type=='Polygon':d.polygon([xy(q)for q in t.exterior.coords],fill=ink)
    def rect(r):
        a,b,w,h=refs[r];return box(a-w/2,-b-h/2,a+w/2,-b+h/2)
    pads={}
    paint(clip,bg)
    for o in g.GerberFile.open(f/'cart-F_Cu.gtl').objects:
        for n in o.to_primitives(g.MM):
            z=shape(n)
            if not clip.intersects(z):continue
            paint(z,'#49847E')
            if type(n).__name__=='Rectangle':pads[round(n.x,6),round(-n.y,6)]=z
    for z in pads.values():paint(z,'#8DB4A9')
    for obj in g.ExcellonFile.open(f/'cart-PTH.drl',plated=True).objects:
        for n in obj.to_primitives(g.MM):
            if clip.intersects(shape(n)):paint(shape(n),'#031419')
    bounds=[]
    for key in ('U2','C5'):
        lands=[pads[p['x'],p['y']]for p in board['pads']if p['ref']==key]
        for land in lands:paint(land,'#EDBD74')
        body=rect(key);bounds.append(sh.union_all([body]+lands));a,b,w,h=refs[key]
        d.line([xy(p)for p in body.exterior.coords],fill='#FCF3DE',width=2*s)
        x,y=xy((a,-b));d.rounded_rectangle((x-22*s,y-15*s,x+22*s,y+15*s),5*s,'#142D30');text(x/s,y/s,key,18,'#FFFAF0',True,'mm')
    gap=bounds[0].distance(bounds[1]);assert abs(gap-local.spacing(board))<1e-6
    a,b=[xy(p.coords[0])for p in nearest_points(*bounds)];ink='#FF9975'if tag=='1j'else '#89F5C6'
    line(a,b,'#11252A',7);line(a,b,ink,3);dot(a,5,ink);dot(b,5,ink)
    text(off,105,tag+'   /   '+('before'if tag=='1j'else 'revised'),22,bold=True);text(off+624,105,f'{gap:.3f} mm',26,col,True,'rm')
    if tag=='1k':
        for point in [(14.5,-37.5),(16.35,-38.55)]:
            x,y=xy(point);d.ellipse((x-20*s,y-20*s,x+20*s,y+20*s),outline='#88F1FC',width=2*s)
    x0=off+24;y0=708;d.rectangle(((x0-9)*s,(y0-29)*s,(x0+75)*s,(y0+11)*s),bg);line((x0*s,y0*s),((x0+scale)*s,y0*s),'white',2);text(x0+32,y0-15,'1 mm',14,'white',True,'mm')
text(44,778,'front copper   /   cream outlines show nominal bodies. the line joins the closest body or pad edges.',19)
text(44,817,'blue rings mark the two new ground vias. the rear connection and internal planes are not shown.',19,'#3C6262')
img.resize((1360,862),Image.Resampling.LANCZOS).save(R/'clearance.png')
