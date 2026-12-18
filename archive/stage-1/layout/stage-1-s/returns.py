"""Challenge the other end of each pull-down on the plotted front copper."""
import sys,json,hashlib
from copper import D,box,sh,Point,drills,read
assert __debug__
b=(D/'board.json').read_bytes();assert hashlib.sha256(b).hexdigest()=='142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc'
pads=json.loads(b)['pads'];pin={p['ref']+'.'+str(p['pin']):p for p in pads}
bores=drills(True);tools=sh.union_all(bores+drills(False)+[Point(111,-20).buffer(5.25)])
front=sh.union_all(list(read('gtl'))).difference(tools)
lands=sh.union_all([box(p['x']-p['w']/2,-p['y']-p['h']/2,p['x']+p['w']/2,-p['y']+p['h']/2)for p in pads]);rims=sh.union_all(bores).buffer(.012)
# The copper.py intact control includes both ground planes and every ground pin.
assert json.loads((D/'review/copper.json').read_bytes())['drilled_barrels']==len(bores)==675
failed=[]
for ref,blade in [('R61.2',box(51.69,-50.355,52.01,-50.305)),('R30.2',box(57.675,-59.82,57.725,-59.50))]:
    p=pin[ref];assert p['net']=='GND';pos=Point(p['x'],-p['y'])
    original,=[part for part in sh.get_parts(front)if part.covers(pos)]
    assert original.intersects(rims) and not blade.intersects(rims) and not blade.intersects(lands)
    width={'R61.2':.16,'R30.2':.22}[ref]
    assert abs(original.intersection(blade).area-.05*width)<1e-6 and abs(front.intersection(blade).area-.05*width)<1e-6
    new,=[part for part in sh.get_parts(original.difference(blade))if part.covers(pos)]
    others=[k for k,v in pin.items()if k!=ref and new.covers(Point(v['x'],-v['y']))]
    trapped=not new.intersects(rims) and not others
    print(ref,'mm x,y down',round(blade.centroid.x,3),round(-blade.centroid.y,3),'ground land stranded',trapped,'other land centers',others)
    if trapped:failed.append(ref)
if '--gate' in sys.argv and failed:sys.exit('REJECT: a return break can isolate the ground end of a pull-down')
