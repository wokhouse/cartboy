"""Check the actual U12 supply junction, not DRC success or the old Gerber line numbers."""
from copper import D, R, Point, LineString, box, read, sh, drills
import json, math, hashlib, sys
assert __debug__

def spans(copper):
    gaps=[]
    for x in (92.71,92.74,92.775,92.81,92.85):
        y=x-46.8
        scan=LineString([(x-.11,-y+.11),(x+.11,-y-.11)])
        # Two sided copper required. Do not call a moved or missing conductor a wider channel.
        spans=sorted((min(scan.project(Point(p))for p in segment.coords),max(scan.project(Point(p))for p in segment.coords))
                     for segment in sh.get_parts(copper.intersection(scan)) if segment.length>1e-7)
        gaps.append([round(b[0]-a[1],8)for a,b in zip(spans,spans[1:])if b[0]-a[1]>1e-7])
    return gaps

def check(copper):
    old=spans(copper); print('bounded openings at five historical sections (mm):',old)
    if any(0<v<.25 for group in old for v in group):
        raise ValueError('sub-0.25 mm supply channel still present')
    # Check both strips and confirm an uninterrupted bridge.
    for label,wanted in [('horizontal',box(92.42,-46.16,94.054,-45.84)),
                         ('vertical',box(92.44,-46.78,92.76,-46.35)),
                         ('overlap',box(92.76,-46.24,92.94,-46.04))]:
        missing=wanted.difference(copper).area
        print(label,'missing area mm2',missing)
        if missing>1e-7:raise ValueError('missing '+label+' metal at supply junction')
    # A hidden pocket between the tracks also fails, even if all five sections miss it.
    region=box(92.1,-47.1,94.6,-45.2)
    rail,=[p for p in sh.get_parts(copper.intersection(region))if p.covers(Point(94.054,-46))]
    if len(rail.interiors):raise ValueError('enclosed slot at supply junction')
    return old

if __name__=='__main__':
    holes=sh.union_all(drills(True)+drills(False));window=box(91.5,-47.1,95,-44.6)
    front=sh.union_all([p for p in read('gtl')if p.intersects(window)]).difference(holes).intersection(window)
    try:check(front)
    except ValueError as exc:sys.exit('REJECT: '+str(exc))
    for label,blade in [('horizontal',box(93.46,-46.18,93.51,-45.82)),('vertical',box(92.43,-46.64,92.77,-46.59)),
                        ('overlap',box(92.77,-46.23,92.93,-46.20))]:
        try:check(front.difference(blade))
        except ValueError as e:assert str(e)=='missing '+label+' metal at supply junction',str(e)
        else:raise AssertionError('cut not detected')
        print('rejected missing',label,'strip')
