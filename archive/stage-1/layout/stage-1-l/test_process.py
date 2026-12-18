"""Negative controls. All mutations in memory or a private, disposable work tree."""
from pathlib import Path
from collections import Counter
import subprocess,sys,copy,json,shutil,tempfile,os
from pattern import pattern
from cuts import check
from legend import legend
from copper import D, R, F, read, sh, box, Point
import legend as ink
assert __debug__
b=json.loads((D/'board.json').read_bytes())
pattern(b)
def reject(fn,label):
    try:fn()
    except AssertionError as ex:
        assert label in str(ex),str(ex)
        print('rejected:',label)
    else:raise RuntimeError('accepted '+label)
reject(lambda:pattern(json.loads((D/'control/board-1i.json').read_bytes())), 'pattern span/center error')
reject(lambda:pattern(json.loads((D/'control/board-1k.json').read_bytes())), 'pattern span/center error')
orig=list(read('gtp'));check(b,orig)
# Return the U3 center to the old four-cut arrangement without touching its fingers.
bad=[q for q in orig if not q.covers(Point(16,-13))];assert len(bad)==len(orig)-1
for i in (-1,1):
    for j in (-1,1):
        x,y=16+i*.3825,-13+j*.2295;bad.append(box(x-.285,y-.171,x+.285,y+.171))
reject(lambda:check(b,bad),"'U3'")
# Add one opening over an existing printed stroke, preserving all previous openings.
lines,_,_=ink.ink();at=next(q.centroid for q in lines if 40<q.centroid.x<57 and q.centroid.y<-76)
original=ink.read
def injected(s):
    yield from original(s)
    if s=='gts':yield at.buffer(.2)
try:
    ink.read=injected
    reject(legend,'mask or fiducial clearance')
finally:ink.read=original
assert legend()['mask_gap_mm']>=.15
print('intact legend restored')