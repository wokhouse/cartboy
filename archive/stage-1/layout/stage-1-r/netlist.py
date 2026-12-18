"""Stage 1r. Positions in mm, component side; angles clockwise about the library datum."""
from pathlib import Path
import json,csv,math
D=Path(__file__).resolve().parent
lands=json.loads((D/'lands.json').read_text())
base={r:v for v in csv.DictReader((D/'core-bom.csv').open()) if v['fit']=='JLCPCB only' for r in v['refs'].split()}
parts={}; pads=[]
# carried from b: separate inhibit/charge path, pulldowns & test isolation.
for k,src in {'U19':'U13','C33':'C25','R37':'R25','R39':'R30','R40':'R34','R41':'R25','R42':'R30','R44':'R30','R45':'R10','R19':'R10','U20':'U13','C34':'C25'}.items():base[k]=base[src]
# Replicate B conditioning and timing, not the common input or supply.
for k,src in {'U21':'U12','U22':'U9','R46':'R25','R47':'R30','C35':'C24','C36':'C21','R48':'R1','R49':'R1'}.items():base[k]=base[src]
for k,src in {'U23':'U13','U24':'U13','C37':'C25','C38':'C25','R50':'R42'}.items():base[k]=base[src]
# Separate temperature, decision and sinking elements for CE, no power-site stuffing.
for k,src in {'U25':'U13','C39':'C25','U26':'U18','C40':'C32','R51':'R37','R53':'R33','R54':'R34','R55':'R35','R56':'R36'}.items():base[k]=base[src]
for k,code in [('Q2','C20917'),('Q3','C20917'),('R38','C22961'),('R52','C22961')]:
    base[k]={'jlc_code':code,'mpn':json.loads((D/'inventory.json').read_text())[code]['mpn']}
for new,orig in [('U27','U10'),('U28','U11'),('C41','C22'),('C42','C23'),('U29','U13'),('U30','U14'),('C43','C25'),('C44','C26')]:base[new]=base[orig]
# Apply after aliases: do not silently change the other copies of R30.
for bias in ['R9','R30','R31','R44']:base[bias]=base['R25']
# release exclusions are intentional, not missing part data
held=set('J2 U5 U6 U8 L2 Q2 Q3'.split())
def add(r,x,y,signals,deg=0,custom=None):
    c=base.get(r,{});code=c.get('jlc_code',''); assert r not in parts
    nets={str(i+1):n if n!='-' else '' for i,n in enumerate(signals.split())}
    xy=[]
    for num,dx,dy,w,h,*opt in (custom or lands[code]):
        for _ in range(deg//90):dx,dy,w,h=-dy,dx,h,w
        extra=opt[0] if opt else {}
        p=dict(pin=num,x=round(x+dx,4),y=round(y+dy,4),w=w,h=h,ref=r,net=nets[str(num)],**extra)
        xy.append(len(pads)); pads.append(p)
    parts[r]=dict(x=x,y=y,angle=deg,pins=nets,pads=xy,code=code,mpn=c.get('mpn','fixture land'),hold=r in held)
def rc(r,x,y,a,b='GND',deg=0):add(r,x,y,a+' '+b,deg)
# HRO drawing: edges measured from rear row; 5.79 mm from post to edge.
conn=[[i+1,u,0,.6 if abs(u)>2 else .3,1.14] for i,u in enumerate([-3.2,-2.4,-1.75,-1.25,-.75,-.25,.25,.75,1.25,1.75,2.4,3.2])]
for i,(dx,dy,l) in enumerate([(-4.325,.57,1.7),(4.325,.57,1.7),(-4.325,4.75,1.4),(4.325,4.75,1.4)]):
    conn.append([13+i,dx,dy,.98,l+.38,dict(slot=[l,.60])])
add('J1',6.86,44,'GND VBUS SBU2 CC1 DM DP DM DP SBU1 CC2 VBUS GND GND GND GND GND',90,conn)
add('U2',11.45,43.15,'SBU1 SBU2 VBIAS CC1 CC2 CC2 CC1 GND PORT_OK V33 RD2 RD1 GND - - GND GND GND DP DM GND')
rc('R2',11,39.3,'RD1');rc('R3',12.5,37.5,'RD2');rc('C4',11.15,46.4,'VBIAS');rc('C5',15.35,39.85,'V33');rc('D1',7,38,'VBUS');
add('Q1',9,29,'BUS_B GND OK');rc('R4',12,27,'VBUS','BUS_B');rc('R5',12,31,'BUS_B')
# WCH G8R6: SWD, USB, PA0/PA1 ADC. PC3 reset option. no game drive.
add('U1',23,46.55,'DCK DM DP PORT_OK STAT2 V33 GND RESET_N ADC_B ADC_O LED_R LED_G LED_B BUTTON REARM ARM_A SELECT1 SELECT2 CHG_REQ DRAW_SENSE OK_SENSE BUCK_PG BRK_PG STAT1 - - ARM_B DIO',90)
rc('C1',18,45.6,'V33','GND',90);rc('C2',16,45.8,'V33','GND',90);rc('C3',18,48,'RESET_N','GND',90);rc('R1',18.35,43.2,'DP','BOOT',270)
add('U17',25,58,'RESET_N GND V33 - V33 V33');rc('C29',21.6,59,'V33','GND',90);rc('R40',26,62,'V33','RESET_N')
# Vertical key per SD-43650-009. Isolated pack feed: F1 remains an open footprint.
add('J2',34,8,'PACK_IN NTC GND - -',0,[[1,3,-1.25,1.27,2.54],[2,0,-1.25,1.27,2.54],[3,-3,-1.25,1.27,2.54],[4,-6.885,2.17,3.43,1.65],[5,6.885,2.17,3.43,1.65]])
add('F1',38,15,'PACK_IN BAT',0,[[1,-2,0,1.9,2.2],[2,2,0,1.9,2.2]]);parts['F1'].update(mpn='open protection allocation',hold=True)
add('U3',16,13,'SYS BAT STAT2 CE_N GND NTC VSET ISET STAT1 VBUS GND');rc('C6',14.2,10,'VBUS','GND',180);rc('C7',16.2,18,'BAT');rc('C8',12,15,'SYS','GND',180)
rc('R6',18,9,'VSET');rc('R7',16.6,6.9,'ISET');rc('R8',19.5,16,'SYS','CE_N',180)
add('RN1',18,23,'STAT1 STAT2 PORT_OK BUTTON V33 V33 V33 V33')
# R8 requests charge disabled when SYS is valid. Keep both switches absent for review.
add('U19',32,19,'HOT2_OK COLD2_OK TEMP2_A TEMP2_A TEMP_A CHG_GATE GND PERMIT_A RUN_A RUN_B ALLOW_CHG CHG_GATE REQUEST_A V33')
# AO3400A: pad 1 gate, 2 source, 3 drain. Drain nearest the charger.
add('Q2',24,15,'CE_GA CE_MID CE_N',270);rc('R37',27.35,16,'ALLOW_CHG','CE_GA',180);rc('R38',24.9,18.5,'CE_GA')
add('Q3',23,9,'CE_GB GND CE_MID',270);rc('R51',29,13.5,'ALLOW_AUX','CE_GB',180);rc('R52',23.7,11.8,'CE_GB')
add('U25',43,19,'HOT2_OK COLD2_OK TEMP2_B TEMP2_B TEMP_B CHG_BOTH GND REQUEST_B CHG_REQ RESET_N ALLOW_AUX CHG_BOTH REQUEST_B V33');rc('C39',40,20.5,'V33','GND',180)
add('U26',8,9,'SET2_H SET2_L GND COLD2_OK V33 HOT2_OK');rc('C40',8.4,7,'V33','GND',180)
rc('R53',6.2,11.5,'SET2_H');rc('R54',9.6,11.5,'SET2_L');rc('R55',5,8,'V33','HOT2_OK');rc('R56',11.5,8,'COLD2_OK','V33')
rc('R39',36,19,'CHG_REQ');rc('C33',29,20.5,'V33','GND',180)
# boost/buck logic island
add('U4',33,29,'V33 L1B GND L1A SYS SYS GND SYS GND V33 GND');add('L1',25.8,29,'L1B L1A',90)
rc('C9',32,32,'SYS');rc('C10',32,26,'V33');rc('C11',32,24,'V33');rc('C12',36.3,29,'SYS','GND',270)
add('U18',53,7,'TEMP_H TEMP_L GND COLD_OK V33 HOT_OK');rc('C32',53.4,5,'V33');rc('R33',51.2,9.5,'TEMP_H','GND',180);rc('R34',54.6,9.5,'TEMP_L');rc('R35',50,6,'V33','HOT_OK');rc('R36',56.5,6,'COLD_OK','V33')
# sensed output stranded on X1A bench lands. no shell current through board.
add('U8',60,18,'STOP_A GND BRK_PG LIMIT BAT BUCK_IN SLEW GND ILIM -');rc('C18',58.5,15,'BAT','GND',180);rc('R20',63,17,'ILIM');rc('C19',63.2,19.5,'SLEW');rc('R41',56.1,20,'LIMIT','BUCK_IN');rc('R45',56,17,'GND','BRK_PG');rc('R28',58,12.3,'STOP_A')
add('U6',74,12,'STOP_B BUCK_PG FB GND SW BUCK_IN');add('L2',77.25,12,'OUT SW');rc('C14',74.8,9.5,'BUCK_IN');rc('C15',80.8,12,'OUT','GND',90);rc('C16',83,12,'OUT','GND',90)
rc('R13',71,14,'OUT','FB');rc('C17',71,16,'OUT','FB');rc('R14',74.8,15,'FB');rc('R29',70.7,9,'STOP_B');rc('R19',70.7,11,'BUCK_PG','GND')
add('U7',74,21,'FB LOW1 SELECT2 GND FB LOW2 SELECT1 V33');rc('R15',78.6,21.3,'LOW1');rc('R16',69,20.7,'LOW2','GND',180);rc('R17',70,24,'SELECT1');rc('R18',78.7,24,'SELECT2');rc('C20',72.3,23.5,'V33');
add('U15',52,36,'OK GND UV OV V33 OK');rc('R21',54,40,'UV','BAT');rc('R23',50,40,'UV','GND',180);rc('R22',56,33.8,'OV','OUT');rc('R24',56,31.8,'OV');rc('C27',51.6,33,'V33','GND',180)
add('U16',93,15,'GND GND OK GND V33 GND');rc('C28',93,13,'V33');
add('RN2',54,61,'BAT GND OUT GND ADC_O ADC_O ADC_B ADC_B');rc('C30',51,58,'ADC_B','GND',180);rc('C31',56.5,58,'ADC_O')
add('U5',108,44,'- RAW V33 GND',0,[[1,.65,.985,.4,.6],[2,0,.985,.3,.6],[3,-.65,.985,.4,.6],[4,0,-1.19,.30,.24,dict(ring=True)]])
rc('C13',105,45,'V33','GND',180);rc('R9',109,47.5,'RAW')
add('SW1',118,73,'BUTTON BUTTON GND GND',0,[[i+1,x,y,1,.75]for i,(x,y)in enumerate([(-3,-1.875),(3,-1.875),(-3,1.875),(3,1.875)])]);add('LED1',118,60,'GND GND GND B_AN R_AN G_AN');rc('R10',121.8,60,'R_AN','LED_R');rc('R11',121.8,62,'G_AN','LED_G');rc('R12',121.8,58,'B_AN','LED_B')
# Independent edge memory, plus sticky inhibit. After a fault REARM must rise while idle.
add('U12',95,46,'RAW GND IDLE DRAW V33 IDLE');rc('C24',92,46,'V33','GND',180)
add('U9',94,56,'OK GND IDLE V33 GND GND');rc('C21',94.5,54,'V33');rc('R25',91,56,'V33','OK')
add('U21',95,63,'RAW GND IDLE_B DRAW_B V33 IDLE_B');rc('C35',92,63,'V33','GND',180)
add('U22',94,69,'OK_B GND IDLE_B V33 GND GND');rc('C36',94.5,67,'V33');rc('R46',91,69,'V33','OK_B')
rc('R47',96,60,'DRAW_B');rc('R48',29,45,'BOTH_OK','OK_SENSE',180);rc('R49',29,47,'BOTH_DRAW','DRAW_SENSE',180)
for ch,y,u,g,dc,gc in [('A',44,'U10','U13','C22','C25'),('B',63,'U11','U14','C23','C26')]:
    clock,idle,ok=('DRAW','IDLE','OK') if ch=='A' else ('DRAW_B','IDLE_B','OK_B')
    add(u,77,y,f'CLEAR_{ch} READY_{ch} {clock} V33 EDGE_{ch} - GND - READY_{ch} V33 REARM ENTRY_{ch} HEALTH_{ch} V33 GND');rc(dc,73.6,y-.3,'V33','GND',180)
    other='OK_B' if ch=='A' else 'OK'
    add(g,68,y,f'{ok} {other} BASE_{ch} BASE_{ch} RETAIN_{ch} HEALTH_{ch} GND VALID_{ch} QUAL_{ch} READY_{ch} STOP_{ch} {clock} EDGE_{ch} V33');rc(gc,65,y+1.5,'V33','GND',180)
    # IDLE rising while ARM is high spends the window. Only dual timing completion clears that memory.
    spent,cap=('U27','C41') if ch=='A' else ('U28','C42')
    add(spent,85,y,f'KEEP_{ch} V33 {idle} V33 - FRESH_{ch} GND GUARD_{ch} - V33 {idle} V33 READY_{ch} V33 GND')
    rc(cap,81.6,y-.3,'V33','GND',180)
    # Section two remembers release until READY actually falls. Keep direct RUN veto here.
    extra,cap,yy=('U29','C43',36) if ch=='A' else ('U30','C44',71.5)
    add(extra,77,yy,f'{ok} {other} TIMERS_{ch} TIMERS_{ch} RUN_{ch} LIVE_{ch} GND WINDOW_{ch} LIVE_{ch} FRESH_{ch} CLEAR_{ch} WINDOW_{ch} VALID_{ch} V33')
    rc(cap,74,yy+1.5,'V33','GND',180)
# Powered USB pulls OK low via Q1; unpowered insertion requires a dry contact
# K1 normally OPEN until a verified mechanical detector closes it with no plug.
# Two front ends and two separate votes. One veto removes both permissions.
for ch,ref,cap,x,y in [('A','U20','C34',54,48),('B','U23','C37',62,56)]:
    add(ref,x,y,f'RESET_N CABLE_FREE ACCESS_{ch} HOT_OK COLD_OK TEMP_{ch} GND SAFE_{ch} TEMP_{ch} ACCESS_{ch} RUN_{ch} SAFE_{ch} ARM_{ch} V33')
    rc(cap,x-3,y+1.5,'V33','GND',180)
add('U24',45,54,'OK OK_B BOTH_OK DRAW DRAW_B BOTH_DRAW GND PERMIT_B RUN_A RUN_B REQUEST_A CHG_REQ RESET_N V33');rc('C38',42,55.5,'V33','GND',180)
rc('R50',62,61,'RUN_B')
rc('R26',62,43,'PERMIT_A','GND');rc('R27',62,46,'PERMIT_B','GND');rc('R30',58.96,59.66,'ARM_B','GND',180);rc('R31',75,51,'REARM');rc('R32',96,49,'DRAW');rc('R42',62,49,'RUN_A');rc('R44',48,48,'CABLE_FREE')
# bare fixture contacts. no paste, no purchasing entries
for i,(n,x,y) in enumerate([('GND',6,76),('V33',9,76),('DIO',12,76),('DCK',15,76),('RESET_N',18,76),('BOOT',21,76),('GND',24,76),('SYS',27,76),('BAT',30,76),('RAW',112,44),('STOP_A',70,39),('STOP_B',70,69),('OK',85,48),('IDLE',91,51),('DRAW',99,51),('CE_N',20.5,6.5),('REARM',78,51),('ARM_B',68,51),('BUCK_IN',65,14),('GND',85,54),('HOT_OK',49,12),('COLD_OK',55,12),('V33',6,34),('CABLE_FREE',9,34),('IDLE_B',88,61),('DRAW_B',100,61),('OK_B',85,66),('REQUEST_A',48,56)],1):
    add('TP'+str(i),x,y,n,0,[[1,0,0,1.2,1.2,{'probe':True}]])
add('X1',90,22,'OUT GND',0,[[1,0,-2,2.8,2.8,{'probe':True}],[2,0,2,2.8,2.8,{'probe':True}]])
# Preserve the old direct RUN stop. U31 is not the sole path for either RUN or release.
base['U31']=base['U13'];base['C45']=base['C25']
add('U31',70,56,'RUN_A GUARD_A QUAL_A PERMIT_B KEEP_B RETAIN_B GND OBS_A CROSS_LOW_A CROSS_LOW_B STOPPED_A OFF_A OBS_A V33')
rc('C45',67,57.5,'V33','GND',180)
# Dual elapsed disarm check. No switching in the live path. MR is active low.
for n,ch,idle,x,y,sx,sy,gx,gy in [(0,'A','IDLE',64,36,56,27,65,29),(1,'B','IDLE_B',61,67,45,66,54,67)]:
    inv,mon,gate=['U'+str(k+n)for k in (32,34,36)]
    for ref,src in [(inv,'U12'),(mon,'U17'),(gate,'U13')]:base[ref]=base[src]
    # Each inverter observes both real RUN outputs. No raw ARM comparator tap.
    cross='B' if ch=='A' else 'A'
    add(inv,x,y,f'RUN_{cross} GND RUN_{ch} NOT_RUN_{ch} V33 CROSS_LOW_{ch}')
    add(mon,sx,sy,f'DONE_{ch} GND WAIT_{ch} - V33 V33')
    add(gate,gx,gy,f'{idle} SAFE_{ch} QUIET_{ch} QUIET_{ch} STOPPED_{ch} WAIT_{ch} GND BOTH_{ch} DONE_A DONE_B ENTRY_{ch} {idle} CREDIT_{ch} V33')
    for ref,px,py in [(46+n,x-3,y),(48+n,sx-3.35,sy+0.7),(50+n,gx-3,gy+1.5)]:
        tag='C'+str(ref);base[tag]=base['C25'];rc(tag,px,py,'V33','GND',180)
    pull,bias='R'+str(57+n),'R'+str(59+n);base[pull]=base['R32'];base[bias]=base['R40']
    rc(pull,sx-3.75,sy-1.5,'V33','DONE_'+ch);rc(bias,sx+3.45,sy-1,'WAIT_'+ch)
    add('TP'+str(29+n),sx,sy-3.6,'DONE_'+ch,0,[[1,0,0,1.2,1.2,{'probe':True}]])
base['U38']=base['U10'];base['C52']=base['C25']
add('U38',42,43,'QUIET_A V33 BOTH_A V33 CREDIT_A - GND - CREDIT_B V33 BOTH_B V33 QUIET_B V33 GND')
rc('C52',38.6,42.7,'V33','GND',180)
# One package per guard / opposite readiness clear. The old local RUN veto stays independent.
base['U39']=base['U13'];base['C53']=base['C25']
add('U39',78,56,'PERMIT_A KEEP_A RETAIN_A RUN_B GUARD_B QUAL_B GND OFF_B NOT_RUN_A NOT_RUN_B STOPPED_B OFF_B OBS_B V33')
rc('C53',75,57.5,'V33','GND',180)
# Disarm qualification only. No changes to the direct vetoes.
base['U40']=base['U12'];base['C54']=base['C25']
add('U40',47,43,'BOTH_A GND BOTH_B KEEP_B V33 KEEP_A')
rc('C54',49.5,43,'V33','GND',180)
base['U41']=base['U13'];base['C55']=base['C25']
add('U41',84,58.3,'NOT_RUN_A NOT_RUN_B OFF_A CROSS_LOW_A CROSS_LOW_B OBS_B GND - GND GND - GND GND V33')
rc('C55',81,60,'V33','GND',180)
# 1r: separate low defaults and observation points; no change of common veto logic.
base['R61']=base['R30']
rc('R61',51.1,50.85,'ARM_A','GND',0)
add('TP31',41.8,50.2,'ARM_A',0,[[1,0,0,1.2,1.2,{'probe':True}]])
board=dict(parts=parts,pads=pads,holes=[[5.79,44-2.89,.6],[5.79,46.89,.6],[108,43.41,.5],[111,20,10.5]],width=130,height=84)
(D/'board.json').write_text(json.dumps(board,indent=1)+'\n')