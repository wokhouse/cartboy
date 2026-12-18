"""Board-specific conductive partition from flat Gerbers + Excellon. No net attributes used.
All plated tools here are through. Only accepts this build's primitive subset.
"""
from collections import defaultdict
from pathlib import Path
import csv,json,sys,math
import gerbonara as g
import shapely as sh
from shapely.geometry import Point, Polygon, LineString, box
D=Path(__file__).resolve().parent;R=D/'review';F=R/'film'

def shape(p):
    assert p.polarity_dark
    match type(p).__name__:
        case 'Circle':return Point(p.x,p.y).buffer(p.r,quad_segs=48)
        case 'Line':return LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=48)
        case 'Rectangle':
            assert not p.rotation
            return box(p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2)
        case 'ArcPoly':
            assert not any(c is not None for c in p.arc_centers)
            # Flatten KiCad's zero-width bridges to inner contours; reject area changes.
            poly=Polygon(p.outline); clean=poly.buffer(0)
            assert clean.is_valid and abs(clean.area-poly.area)<1e-7 and clean.geom_type=='Polygon'
            return clean
        case 'Arc':
            # Only the three circular fiducials are drawn as two opposite half-arcs.
            assert (p.cx,-p.cy) in [(3,3),(126,3),(126,81)]
            theta=math.atan2(p.y1-p.cy,p.x1-p.cx);rad=math.hypot(p.y1-p.cy,p.x1-p.cx)
            points=[(p.cx+rad*math.cos(t),p.cy+rad*math.sin(t)) for t in
                    [theta+math.pi*i/96*(-1 if p.clockwise else 1)for i in range(97)]]
            assert math.dist(points[-1],(p.x2,p.y2))<1e-6
            return LineString(points).buffer(p.width/2,quad_segs=48)
        case _:raise ValueError(type(p).__name__)

def read(ext):
    path,=F.glob('*.'+ext)
    for obj in g.GerberFile.open(path).objects:
        assert obj.polarity_dark
        for v in obj.to_primitives(g.MM):yield shape(v)

def drills(plated):
    f=F/('cart-PTH.drl' if plated else 'cart-NPTH.drl')
    return [shape(p) for obj in g.ExcellonFile.open(f,plated=plated).objects for p in obj.to_primitives(g.MM)]

def check(mode):
    assert mode in ('intact','bridge','cut')
    b=json.loads((D/'board.json').read_text());pad=b['pads'];parts=b['parts']
    assert sorted(i for p in parts.values() for i in p['pads'])==list(range(len(pad)))
    for r,p in parts.items():
        for i in p['pads']:
            assert pad[i]['ref']==r and p['pins'][str(pad[i]['pin'])]==pad[i]['net']
    tab={(p['ref'],p['pin']):p for p in pad};assert len(tab)==len(pad)
    native=json.loads((D/'dist/cart/circuit.json').read_text());sid={p['source_component_id']:p for p in native if p['type']=='source_component'}
    components=[(sid[a['source_component_id']],a) for a in native if a['type']=='pcb_component']
    assert len(components)==len(parts)==len({s['name'] for s,a in components})
    fit=set()
    for s,a in components:
        r=s['name'];m=parts[r];assert m['mpn']==s['manufacturer_part_number']
        if m['code']:assert [m['code']]==s['supplier_part_numbers']['jlcpcb']
        assert a['do_not_place']==(not m['code'] or m['hold'])
        if not a['do_not_place']:fit.add(r)
    bom=[(r,row['LCSC Part #'],row['Comment'])for row in csv.DictReader((R/'bench-bom.csv').open()) for r in row['Designator'].split(',')]
    assert sorted(bom)==sorted((r,parts[r]['code'],parts[r]['mpn'])for r in fit)
    assert sorted(fit)==sorted(row['Designator'] for row in csv.DictReader((R/'bench-cpl.csv').open()))
    barrels=drills(True);npth=drills(False);tools=sh.union_all(barrels+npth)
    # The routed circular socket is a profile cut, not a plated hole.
    tools=tools.union(Point(111,-20).buffer(5.25,quad_segs=192))
    islands=[];trees=[];parent={}
    def root(i):
        while parent[i]!=i:i=parent[i]
        return i
    def join(i,j):parent[root(j)]=root(i)
    def lookup(layer,p):
        idx=trees[layer].query(p,predicate='intersects')
        assert len(idx)==1,(layer,p.bounds,list(idx))
        return (layer,int(idx[0]))
    for l,ext in enumerate(['gtl','g1','g2','gbl']):
        metal=sh.union_all(list(read(ext)))
        if l==0 and mode=='cut': # isolate the actual U2.16 land, not the terminal data
            metal=metal.difference(box(9.48,-42.52,10.42,-42.18).difference(box(9.54,-42.46,10.36,-42.24)))
        if l==0 and mode=='bridge':metal=metal.union(box(11.83,-44.69,12.27,-44.61))
        layer=metal.difference(tools)
        assert layer.is_valid and layer.geom_type=='MultiPolygon'
        islands.append(list(layer.geoms));trees.append(sh.STRtree(islands[l]))
        for j in range(len(islands[l])):parent[l,j]=(l,j)
    for hole in barrels:
        # Require complete surviving collars, not just a copper pixel near the hole centre.
        band=hole.buffer(.015).difference(hole.buffer(.002));nodes=[]
        for l in range(4):
            node=lookup(l,band);nodes.append(node);assert islands[l][node[1]].covers(band),(l,hole.bounds)
        for other in nodes[1:]:join(nodes[0],other)
    groups=defaultdict(set);labels=defaultdict(set);owners={}
    for (r,i),p in tab.items():
        x,y=p['x'],p['y'];probes=[(x,y)]
        if 'slot' in p:probes=[(x,y+.39),(x,y-.39)]
        if r=='U8' and i in [1,4,7,10]:
            a=1 if x>60 else -1;d=1 if y>18 else -1
            probes=[(60+a*.90,18+d*.70),(60+a*.725,18+d*1.0125)]
        nodes={root(lookup(0,Point(a,-b).buffer(.008))) for a,b in probes};assert len(nodes)==1
        key=f'{r}.{i}';node=nodes.pop();owners[key]=node
        name=p['net'] or 'NC:'+key
        if key in ('U2.16','U2.17'):name='GND'
        labels[node].add(name); groups[name].add(node)
    for names in labels.values():
        if len(names)>1:sys.exit('SHORT '+' '.join(sorted(names)))
    for key in ('U2.16','U2.17'):
        if owners[key]!=owners['U2.13']:sys.exit('OPEN GND '+key)
    for name,nodes in groups.items():
        if len(nodes)!=1:sys.exit('OPEN '+name)
    marks={root(lookup(0,Point(x,-y))) for x,y in [(3,3),(126,3),(126,81)]}
    assert len(marks)==3 and {root(k)for k in parent}-labels.keys()==marks
    blank=sum(k.startswith('NC:') for k in groups)
    report=dict(terminals=len(tab),nets=len(groups)-blank,isolated=blank,untied_fiducials=len(marks),
       drilled_barrels=len(barrels),npth=len(npth),fitted=len(fit),
       U2_16_17_same_ground=owners['U2.16']==owners['U2.17']==owners['U2.13'],
       U2_14_15_not_grounded=len({owners[k]for k in ('U2.14','U2.15','U2.13')})==3,
       layer_islands=[len(l) for l in islands])
    assert mode=='intact'
    (R/'copper.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS',report)
if __name__=='__main__':check(sys.argv[1])
