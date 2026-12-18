"""1s: bring two U12 supply paths into intentional overlap, in mm top view."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent
assert __debug__
def load(name,digest):
    data=(D/name).read_bytes();assert hashlib.sha256(data).hexdigest()==digest
    return json.loads(data)
b=load('board.json','142199574d3f64b73886395f7bb1a597aa68ba33c8a265bb8f137e11308269dc')
r=load('control/routes-1r.json','e5dc52eeb6ca7f2a945afd40dd7d398421863851e3138a90ca119cbfa5992191')
assert len(r)==612

def pad(idx):
    p=b['pads'][idx]; assert p['net']=='V33'
    return [p['x'],p['y'],0]
assert [(r[i]['net'],r[i]['a'],r[i]['b'],r[i]['width'])for i in [34,92,284]]==[
    ('V33',367,370,.32),('V33',367,378,.32),('V33',344,367,.32)]
# C24 joins U12 directly. The supply branch runs along the lower edge of the
# same strip before turning south. Keep the third incoming branch unchanged.
r[34]['path']=[pad(367),pad(370)]
assert r[92]['path'][6]==[92.6,50,0]
r[92]['path']=[pad(367),[93.7,46,0],[93.6,45.9,0],[93.5,45.9,0],
               [93.4,45.8,0],[92.95,46.25,0],[92.7,46.25,0],[92.6,46.35,0]]+r[92]['path'][6:]
(D/'routes.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
(D/'unrouted.json').write_text('[]')
