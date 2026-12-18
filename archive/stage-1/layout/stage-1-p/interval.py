"""Fail-closed control: after a completed draw, short disarms do not add up."""
import itertools,csv,sys,hashlib,json
from pathlib import Path
from timed import Device
D=Path(__file__).resolve().parent
H=D/'control/board-1h.json';B=Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json'
assert not sys.flags.optimize and hashlib.sha256(H.read_bytes()).hexdigest()=='433047c2acca86f1e40e0e580cb46a92f13526783dd02612acfcf6dba989faf4'
# Tokens: R = asserted reset; A = arm high; D = pressure; K = rearm. Width in us.
# Mask order: U20.13 U23.13 and the two arm-monitor inputs. 1 = receiver sees low.
def run(f,events,delay=(12000,12000),force=None):
    dev=Device(f,delay=delay,force=force)
    return [dev.drive(*e)for e in events]
prime=[('R',1000),('-',40000),('A',1000),('AK',1000),('A',1000),('AD',1000),('A',1000)]
grant=[('A',1000),('AK',1000),('A',1000),('AD',1000)]
base=prime+[('A',6000,'0011'),('A',1000),('A',6000,'1100')]+grant
old=run(H,base);assert old[5]==old[-1]=='11' and old[6]=='00',old
new=run(B,base);assert new[:7]==old[:7]
if new[-1]!='00':sys.exit('REJECT split pulse restart '+new[-1])
if run(B,prime+[('-',6000),('A',1000),('-',6000)]+grant)[-1]!='00':sys.exit('REJECT accumulated short intervals')
assert run(B,prime+[('-',40000)]+grant)[-1]=='11'
print('split 0011+1100 1h',old[-1],'candidate',new[-1],'full quiet disarm and new grant accepted')
