"""1r: add two return paths. Do not regenerate or shift the existing traces."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
assert __debug__
def load(f,expected):
    raw=(D/f).read_bytes();assert hashlib.sha256(raw).hexdigest()==expected
    return json.loads(raw)
b=load('board.json','142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc')
r=load('control/routes-1q.json','96a8bf9d5009e02e95d5d787d7f73291ac95a1b4b65ba19265e23c4e6314355f')
assert len(r)==610
def add(start,end,points,follow):
    assert b['pads'][start]['net']==b['pads'][end]['net']=='GND'
    r.append(dict(a=start,b=end,net='GND',width=.22,target=.22,path=[[x,y,0]for x,y in points]+follow))
# R61.2 to U20.7. Join at the existing plated hole, not at the resistor's north exit.
assert r[384]['path'][9]==[53.1,50.1,0] and r[384]['a']==544
add(778,544,[(51.85,50.85),(52.35,50.85)],r[384]['path'][9::-1])
# R30.2 to RN2.2. Join the diagonal at a right angle, away from the west exit.
assert r[355]['path'][3]==[55.9,60.9,0] and r[355]['a']==332
add(591,332,[(58.21,59.66),(58.21,60.35),(57.91,60.65),(57.03,60.65),(56.59,60.21)],r[355]['path'][3::-1])
(D/'routes.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
(D/'unrouted.json').write_text('[]')
