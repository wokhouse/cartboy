"""Exercise exact drilled-board acceptance and deliberately corrupted scratch geometries."""
from pathlib import Path
import json,subprocess,sys
from barrels import physical
D=Path(__file__).resolve().parent

def run():
    b=json.loads((D/'board.json').read_text())
    for mode,expect in [('intact','PASS'),('cut','OPEN GND U2.16'),('bridge','SHORT CC1 CC2')]:
        p=subprocess.run([sys.executable,'-B',str(D/'copper.py'),mode],cwd=D,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if not (p.returncode==(0 if mode=='intact' else 1) and expect in p.stdout.splitlines()[-1]):
            raise AssertionError((mode,expect,p.stdout[-720:]))
        print(mode,p.stdout.splitlines()[-1])
    t=json.loads((D/'review/copper.json').read_text())
    assert t['terminals']==len(b['pads']) and t['nets']==len({q['net'] for q in b['pads']} - {''})
    assert t['isolated']==sum(not q['net'] for q in b['pads'])
    assert t['drilled_barrels']==len(physical(json.loads((D/'dist/cart/circuit.json').read_text())))+4
    assert t['U2_16_17_same_ground'] and t['U2_14_15_not_grounded']
if __name__=='__main__':run()