"""Regression checks against 1b, before routing and again at the compiled boundary."""
from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent
b=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else D/'board.json').read_text())
p=b['parts']; failures=[]
def check(ok,msg):
    if not ok: failures.append(msg)
def n(r,i):return p.get(r,{}).get('pins',{}).get(str(i))
def ends(net):return {f'{r}.{i}' for r,z in p.items()for i,v in z['pins'].items() if v==net}
for i in [8,13,16,17,18,21]:check(n('U2',i)=='GND',f'U2.{i}: mandatory GND tie')
for i in [14,15]:check(n('U2',i)=='',f'U2.{i}: reserved system SBU, not GND')
check(p['R40']['mpn']=='0603WAF1872T5E' and n('R40',1)=='V33' and n('R40',2)=='RESET_N','reset pull-up tolerance')
for r,net,i in [('R19','BUCK_PG',22),('R45','BRK_PG',23)]:
    check({n(r,1),n(r,2)}=={'GND',net} and n('U1',i)==net and p[r]['code']=='C21190',f'{net}: false good bias with absent driver')
check(n('U10',3)!=n('U11',3),'both clocks share one draw conditioner')
check(n('U13',12)!=n('U14',12),'both level gates share one draw conditioner')
check(n('U1',20)!=n('U10',3) and n('U1',21)!=n('U9',1),'MCU directly on draw clock or timeout node')
check(n('R48',1)==n('U24',3)=='BOTH_OK' and n('R48',2)==n('U1',21)=='OK_SENSE','monitor isolation R48')
check(n('R49',1)==n('U24',6)=='BOTH_DRAW' and n('R49',2)==n('U1',20)=='DRAW_SENSE','monitor isolation R49')
for ref in ['R48','R49']:check(p.get(ref,{}).get('code')=='C23162',f'{ref} must be 4k7')
for ch,inv,tm,mem,g,clk,idle,ok,other,front,voter,pull,down in [
 ('A','U12','U9','U10','U13','DRAW','IDLE','OK','OK_B','U20','U19','R25','R32'),
 ('B','U21','U22','U11','U14','DRAW_B','IDLE_B','OK_B','OK','U23','U24','R46','R47')]:
    for r,code in [(inv,'C37361'),(tm,'C70288'),(pull,'C25804'),(down,'C25803')]:
        check(p.get(r,{}).get('code')==code and not p[r]['hold'],f'{r} fit')
    check([n(inv,i) for i in range(1,7)]==['RAW','GND',idle,clk,'V33',idle],ch+' conditioner topology')
    check([n(tm,i) for i in range(1,7)]==[ok,'GND',idle,'V33','GND','GND'],ch+' timer start, output or strap')
    check(n(mem,3)==n(g,12)==n(down,1)==clk and n(down,2)=='GND' and n(mem,12)=='ENTRY_'+ch,ch+' clock and idle sample')
    check(n(pull,1)=='V33' and n(pull,2)==n(g,1)==ok,ch+' local clear')
    for r in [front,voter,g]:
        check(p.get(r,{}).get('code')=='C5217079' and not p[r]['hold'] and n(r,14)=='V33' and n(r,7)=='GND',r+' fitted quad AND')
    check([n(front,i) for i in range(1,15)]==f'RESET_N CABLE_FREE ACCESS_{ch} HOT_OK COLD_OK TEMP_{ch} GND SAFE_{ch} TEMP_{ch} ACCESS_{ch} RUN_{ch} SAFE_{ch} ARM_{ch} V33'.split(),ch+' front-end independence')
    check([n(voter,i) for i in (9,10,8)]==['RUN_A','RUN_B','PERMIT_'+ch],ch+' independent vote')
    check([n(g,i) for i in range(1,15)]==f'{ok} {other} BASE_{ch} BASE_{ch} RETAIN_{ch} HEALTH_{ch} GND VALID_{ch} QUAL_{ch} READY_{ch} STOP_{ch} {clk} EDGE_{ch} V33'.split(),ch+' direct timer veto and edge control')
    safe='U29' if ch=='A' else 'U30'
    check(p.get(safe,{}).get('code')=='C5217079' and not p[safe]['hold'],ch+' local AND package')
    check([n(safe,i) for i in range(1,15)]==f'{ok} {other} TIMERS_{ch} TIMERS_{ch} RUN_{ch} LIVE_{ch} GND WINDOW_{ch} LIVE_{ch} FRESH_{ch} CLEAR_{ch} WINDOW_{ch} VALID_{ch} V33'.split(),ch+' run, fresh and timer gates')
    check(n(mem,1)==n(safe,11)=='CLEAR_'+ch and n(mem,13)==n(g,6)=='HEALTH_'+ch,ch+' both latch clears')
    used,cap=('U27','C41') if ch=='A' else ('U28','C42')
    check([n(mem,i) for i in range(1,16)]==[f'CLEAR_{ch}',f'READY_{ch}',clk,'V33',f'EDGE_{ch}','','GND','',f'READY_{ch}','V33','REARM',f'ENTRY_{ch}',f'HEALTH_{ch}','V33','GND'],ch+' use requires a new edge')
    check([n(used,i)for i in range(1,16)]==[f'KEEP_{ch}','V33',idle,'V33','',f'FRESH_{ch}','GND',f'GUARD_{ch}','','V33',idle,'V33',f'READY_{ch}','V33','GND'],ch+' independent release memory')
    check(ends(f'GUARD_{ch}')=={used+'.8','U31.2' if ch=='A' else 'U39.5'},ch+' second release veto')
    check(ends(f'QUAL_{ch}')=={g+'.9','U31.3' if ch=='A' else 'U39.6'},ch+' local run and guard')
    check(ends(f'READY_{ch}')=={mem+'.9',mem+'.2',g+'.10',used+'.13'},ch+' guard clear from actual readiness')
    check(ends(f'FRESH_{ch}')=={used+'.6',safe+'.10'},ch+' spent veto')
    for ref in [mem,used]:check(p.get(ref,{}).get('code')=='C2919014' and not p[ref]['hold'],ref+' fitted memory')
for r in ('R9','R30','R31','R44','R61'):
    check(p.get(r,{}).get('code')=='C25804' and p[r]['mpn']=='0603WAF1002T5E' and not p[r]['hold'] and n(r,2)=='GND',r+' 10k bench bias')
check(p.get('U31',{}).get('code')=='C5217079' and not p['U31']['hold'] and [n('U31',i)for i in range(1,15)]==['RUN_A','GUARD_A','QUAL_A','PERMIT_B','KEEP_B','RETAIN_B','GND','OBS_A','CROSS_LOW_A','CROSS_LOW_B','STOPPED_A','OFF_A','OBS_A','V33'],'direct stop guard gate pin map')
check(p.get('U39',{}).get('code')=='C5217079' and not p['U39']['hold'] and [n('U39',i)for i in range(1,15)]==['PERMIT_A','KEEP_A','RETAIN_A','RUN_B','GUARD_B','QUAL_B','GND','OFF_B','NOT_RUN_A','NOT_RUN_B','STOPPED_B','OFF_B','OBS_B','V33'],'crossed readiness gate pin map')
for c,gate,driver,observer,used,mem in [('A','U13','U39.3','U39.2','U27','U40'),('B','U14','U31.6','U31.5','U28','U40')]:
    check(ends('RETAIN_'+c)=={driver,gate+'.5'},c+' fresh permission required')
    check(ends('KEEP_'+c)=={mem+('.6'if c=='A'else '.4'),used+'.1',observer},c+' time completion clears old readiness')
for ref,code,signals in [
    ('U40','C37361','BOTH_A GND BOTH_B KEEP_B V33 KEEP_A'),
    ('U41','C5217079','NOT_RUN_A NOT_RUN_B OFF_A CROSS_LOW_A CROSS_LOW_B OBS_B GND - GND GND - GND GND V33'),
    ('U32','C37361','RUN_B GND RUN_A NOT_RUN_A V33 CROSS_LOW_A'),
    ('U33','C37361','RUN_A GND RUN_B NOT_RUN_B V33 CROSS_LOW_B'),
    ('U36','C5217079','IDLE SAFE_A QUIET_A QUIET_A STOPPED_A WAIT_A GND BOTH_A DONE_A DONE_B ENTRY_A IDLE CREDIT_A V33'),
    ('U37','C5217079','IDLE_B SAFE_B QUIET_B QUIET_B STOPPED_B WAIT_B GND BOTH_B DONE_A DONE_B ENTRY_B IDLE_B CREDIT_B V33')]:
    check(p.get(ref,{}).get('code')==code and not p[ref]['hold']and [n(ref,i+1)or '-' for i in range(len(signals.split()))]==signals.split(),ref+' disarm pin map')
check(not ends('ARM') and ends('ARM_A')=={'U1.16','U20.13','R61.1','TP31.1'},'ARM_A source and pull')
check(ends('ARM_B')=={'U1.27','U23.13','R30.1','TP18.1'},'ARM_B source and pull')
check(p['U1']['mpn']=='CH32X035G8R6' and [n('U1',i) for i in (15,25,26,28)]==['REARM','','','DIO'],'pin variant and unused pair')
for r in ['C35','C36','C37','C38','C41','C42','C43','C44','C45','C46','C47','C48','C49','C50','C51','C52','C53','C54','C55']:check(p.get(r,{}).get('code')=='C1525' and [n(r,1),n(r,2)]==['V33','GND'],r+' local bypass')
check(ends('CABLE_FREE')=={'R44.1','U20.2','U23.2','TP24.1'} and n('R44',2)=='GND','plug absence must default denied')
check({r for r,a in p.items()if a['hold']}==set('J2 Q2 Q3 F1 U5 U6 U8 L2'.split()),'assembly isolation')
check([n('U24',i)for i in (1,2,4,5,12,13,11)]==['OK','OK_B','DRAW','DRAW_B','CHG_REQ','RESET_N','REQUEST_A'] and n('TP28',1)=='REQUEST_A','paired monitors and request')
check([n('U19',i) for i in (1,2,3,4,5,6,12,13,11)]=='HOT2_OK COLD2_OK TEMP2_A TEMP2_A TEMP_A CHG_GATE CHG_GATE REQUEST_A ALLOW_CHG'.split(),'charge path A')
check([n('U25',i)for i in range(1,15)]=='HOT2_OK COLD2_OK TEMP2_B TEMP2_B TEMP_B CHG_BOTH GND REQUEST_B CHG_REQ RESET_N ALLOW_AUX CHG_BOTH REQUEST_B V33'.split(),'charge path B')
for r,code in [('U25','C5217079'),('U26','C5219772'),('R51','C25804'),('R52','C22961'),('R38','C22961'),('R37','C25804'),('R53','C22901'),('R54','C22893'),('R55','C25804'),('R56','C25804'),('C39','C1525'),('C40','C1525')]:
    check(p.get(r,{}).get('code')==code and not p[r]['hold'],r+' charge circuit part')
for k,expected in [('U26','SET2_H SET2_L GND COLD2_OK V33 HOT2_OK'),('R53','SET2_H GND'),('R54','SET2_L GND'),('R55','V33 HOT2_OK'),('R56','COLD2_OK V33'),('C39','V33 GND'),('C40','V33 GND'),('Q2','CE_GA CE_MID CE_N'),('Q3','CE_GB GND CE_MID'),('R37','ALLOW_CHG CE_GA'),('R38','CE_GA GND'),('R51','ALLOW_AUX CE_GB'),('R52','CE_GB GND')]:
    check([n(k,i+1) for i in range(len(expected.split()))]==expected.split(),k+' charge pins')
check(ends('CE_N')=={'U3.4','R8.2','Q2.3','TP16.1'} and n('R8',1)=='SYS','charger pull and continuity')
for ref,net in [('R26','PERMIT_A'),('R27','PERMIT_B'),('R42','RUN_A'),('R50','RUN_B')]:
    check([n(ref,1),n(ref,2)]==[net,'GND'] and not p[ref]['hold'],ref+' default-low')
if failures: sys.exit('REJECT: '+'; '.join(failures))
print('pin checks: grounded U2; separate clock, timer and direct clear; crossed inhibit; bench bias/omissions')