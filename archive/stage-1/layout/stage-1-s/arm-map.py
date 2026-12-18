"""Trace two arm networks from the numbered pins across the drilled top and bottom artwork."""
from copper import *
from PIL import Image,ImageDraw,ImageFont
from shapely.ops import nearest_points
import csv,hashlib,collections
assert __debug__ and hashlib.sha256((D/'board.json').read_bytes()).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
with (R/'terminals.csv').open()as f:pins={t['Ref']+'.'+t['Pin']:Point(float(t['X_mm']),-float(t['Y_down_mm'])) for t in csv.DictReader(f)}
ph=drills(True);cut=sh.union_all(ph+drills(False));outer=[sh.union_all(list(read(ext))).difference(cut)for ext in ('gtl','gbl')]
# No signal track may use either inner layer. Full stack partition is checked by copper.py.
assert {p[2]for t in json.loads((D/'routes.json').read_bytes()) if t['net'] in ('ARM_A','ARM_B')for p in t['path']}=={0,3}
tree=[sh.STRtree(list(layer.geoms))for layer in outer];neighbors=defaultdict(set);vias={}
def at(i,point):
    j,=tree[i].query(point,predicate='intersects');return i,int(j)
for hole in ph:
    rim=hole.buffer(.011).difference(hole.buffer(.004));a,b=at(0,rim),at(1,rim)
    neighbors[a].add(b);neighbors[b].add(a);vias[hole]=(a,b)
sets=[];metal=[];through=[]
for source,endpoints in [('U1.16',{'TP31.1','U20.13','R61.1'}),('U1.27',{'TP18.1','U23.13','R30.1'})]:
    linked=set();todo=[at(0,pins[source])]
    while todo:
        a=todo.pop();linked.add(a);todo+=list(neighbors[a]-linked)
    targets={k for k,v in pins.items()if k.startswith(('U1.','R30.','R61.','TP18.','TP31.','U20.','U23.')) and at(0,v) in linked}
    assert targets==endpoints|{source};sets.append(linked)
    metal.append([sh.union_all([tree[s].geometries[j]for i,j in linked if i==s])for s in range(2)])
    through.append([h for h,(a,b) in vias.items() if a in linked]);print(source,sorted(targets),len(through[-1]),'vias')
assert not sets[0].intersection(sets[1])
for i in range(2):
    a,b=[z[i]for z in metal];print(('top','bottom')[i],'separation in plane mm',round(a.distance(b),6),[tuple(round(c,4)for c in p.coords[0])for p in nearest_points(a,b)]);assert a.distance(b)>=.15-1e-6
W,H=1910,936;S=34;bg='#101b29';light='#edf3fa';grey='#a2b6c8';colors=['#5ce1c0','#ffbc63']
im=Image.new('RGB',(W,H),bg);g=ImageDraw.Draw(im)
def text(pos,v,sz=26,c=light,anchor='lm',bold=False):g.text(pos,v,fill=c,font=ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',sz),anchor=anchor)
def xy(x,y):return round(66+(x-22.8)*S),round(144+(-y-39)*S)
def paint(geom,c):
    # A redundant collinear vertex can move an edge by a pixel after rounding.
    # Strip those points only in the illustration, never in the tests or films.
    view=geom.intersection(box(22.8,-60,75,-39))
    ink=sh.simplify(sh.normalize(view),1e-9,preserve_topology=True)
    assert view.symmetric_difference(ink).area<1e-7
    for u in sh.get_parts(ink):
        if not hasattr(u,'exterior'):continue
        g.polygon([xy(*p)for p in u.exterior.coords],c)
        for h in u.interiors:g.polygon([xy(*p)for p in h.coords],bg)
text((62,54),'1s    /    receiver pull-downs',44,bold=True);text((1843,54),'review only    /    no cell or heater',29,grey,'rm')
text((64,106),'component side    /    brighter: front copper    /    darker: rear copper    /    white rings: vias on A and B',25,grey)
paint(outer[1],'#1b2c40');paint(outer[0],'#2b4055')
for i,tint in [(1,['#2f907e','#ae743f']),(0,colors)]:
    for j in (0,1):paint(metal[j][i],tint[j])
for group in through:
    for h in group:g.circle(xy(h.centroid.x,h.centroid.y),5.5,bg,light,width=2)
for k,i,dx,dy,lab in [('U1.27',1,10,-80,'U1.27   PB12'),('U1.16',0,63,-108,'U1.16   PA5'),('R61.1',0,-64,94,'R61'),('TP31.1',0,-8,110,'TP31'),('U20.13',0,0,-113,'U20.13'),('U23.13',1,124,28,'U23.13'),('TP18.1',1,-63,-105,'TP18'),('R30.1',1,-100,-12,'R30')]:
    pos=xy(*pins[k].coords[0]);x,y=pos[0]+dx,pos[1]+dy;c=colors[i];g.line([pos,(x,y)],c,2);g.circle(pos,4,light)
    width=int(g.textlength(lab,font=ImageFont.truetype('DejaVuSans-Bold.ttf',26))/2)+12;g.rounded_rectangle((x-width,y-23,x+width,y+23),6,bg);text((x,y),lab,26,c,'mm',True)
text((68,892),'A    /    ARM_A',28,colors[0],bold=True);text((444,892),'B    /    ARM_B',28,colors[1],bold=True);text((1842,892),'drilled artwork    /    1s    /    dimensions in mm',24,grey,'rm')
g.line((935,890,1105,890),light,4);text((918,890),'5 mm',22,light,'rm')
im.resize((1528,749),Image.Resampling.LANCZOS).save(R/'arm-map.png')