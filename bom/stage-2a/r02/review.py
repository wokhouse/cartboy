"""Offline, read-only by default. --emit recreates the derived tables for this revision."""
import argparse
import csv
from collections import Counter
from decimal import Decimal as D
from itertools import product
import io
import json
import math
from pathlib import Path
from datetime import datetime
from contract import exercise, command_trials

HERE=Path(__file__).resolve().parent
STAGE=HERE.parent
ROOT=STAGE.parents[1]
R01=ROOT/'schematic/stage-2a/r01'
if not __debug__: raise SystemExit('Run without -O; assertions are checks.')


def read(p):
    with (HERE/p).open(encoding='utf-8',newline='') as f:
        rows=list(csv.DictReader(f,strict=True))
    assert rows and all(None not in r and None not in r.values() for r in rows),p
    return rows


def csvtext(records):
    f=io.StringIO()
    w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
    w.writeheader();w.writerows(records)
    return f.getvalue()


def catalog_data():
    a=[json.loads(row,parse_float=D) for row in (HERE/'evidence/catalog.jsonl').read_text().splitlines()]
    lookup={r['query']:r for r in a}
    assert len(lookup)==len(a)
    return lookup

CAT=catalog_data()

def catalog(code): return CAT[code]


def validate_quote(record):
    assert len(record['rows'])==1 and record['page_model']
    s,d=record['rows'][0],record['detail']
    assert record['query']==s['componentCode']
    assert all(s[k]==d[k] for k in ('componentCode','componentModelEn','componentProductType','componentLibraryType','tiers'))
    assert d['tiers'] and all(p>0 for _,_,p in d['tiers'])
    assert len(record['service'])==2
    assert ('Standard Only' in record['service'] or 'Economic and Standard' in record['service'])
    assert {'SMT':'SMT Assembly','THT':'Wave Soldering'}[d['assemblyProcess']] in record['service']
    times=[datetime.fromisoformat(record[k]) for k in ('searchPT','detailPT','pagePT')]
    assert times==sorted(times) and all(t.utcoffset() is not None for t in times)


def subset(step):
    return [r for r in read('inventory.csv') if int(r['step'])<=step and r['quantity']!='?']


def counts(items):
    assert all(r['quantity']=='1' for r in items)
    n=Counter(r['family'] for r in items)
    assert n.keys()<={'S','N','P'}
    return n['S'],n['N']+n['S'],len(items)


def validate(items):
    d={r['id']:r for r in items}
    assert len(d)==len(items)
    for v in CAT.values(): validate_quote(v)
    orig={(r['proposed'],r['jlc']) for r in read(STAGE/'commercial-delta-01/commercial-delta.csv') if r['proposed']}
    assert len(orig)==9
    support=read(STAGE/'core-01/support.csv')
    assert sum(int(r['quantity']) for r in support if r['class']=='reference')==19
    a=[r for r in items if r['step']=='0']
    assert counts(a)==(5,9,28) and {(r['mpn'],r['code']) for r in a if r['family']!='P'}==orig
    support_ids='C1 C2 C5 C6 C7 C8 R12 R13 L1 C10 C11 C12 C13 L2 C18 C19 R35 R36 C22'.split()
    assert {r['id'] for r in a if r['family']=='P'}==set(support_ids)
    assert [r['id'] for r in items if r['step']=='1']==['C20']
    assert d['C19']['code']==d['C20']['code']=='C15850'
    assert d['R35']['code']=='C22984' and d['R12']['code']=='C22795' and d['RN1']['code']=='C874126'
    checks={'R10 R11':'C25819','Ruv':'C23356','Rov':'C23003','Rovb Ruvb Rce Rceb R36':'C25804',
            'R13':'C23228','R37 R38':'C23058','R17 R18':'C22901','R19 R20':'C22893'}
    for group,code in checks.items(): assert all(d[i]['code']==code for i in group.split())
    for r in items:
        assert all(r.values())
        if r['status']=='open':
            assert r['id'].startswith('H') and r['quantity']==r['code']==r['mpn']==r['family']=='?'
            continue
        assert r['quantity']=='1' and r['status']==('reference' if int(r['step'])<2 else 'conditional')
        k=r['id']
        assert r['family']==('P' if k.startswith(('R','C','L')) else 'S' if k.startswith(('U','Q','D')) and k!='D1' else 'N')
        if r['code']=='?': assert r['mpn']=='?'
        else:
            c=catalog(r['code'])['detail']
            assert [r['mpn'],r['manufacturer'],r['package']]==[c['componentModelEn'],c['componentBrandEn'],c['componentSpecificationEn']]
    prior=read(R01/'requirements.csv');gaps=read('coverage.csv')
    assert [x['gap'] for x in gaps]==[str(i) for i in range(1,13)]==[x['gap'] for x in read(STAGE/'commercial-delta-01/coverage.csv')]
    assert {r['outcome'] for r in gaps}=={r['id'] for r in read(STAGE/'requirements-01/matrix.csv')}=={'USB','CHARGE','FAULT','TEMP','LEVEL'}
    for now,then in zip(gaps,prior,strict=True):
        assert all(now[k]==then[k] for k in ('gap','outcome','bundle')) and now['status']=='HOLD'
        assert all(now.values()) and set(now['anchors'].split())<=set(d)
        assert all(now['gap'] in d[k]['gaps'].split() for k in now['anchors'].split())
    assert {r['id'] for r in items if r['status']=='open'}=={f'H{i:02}' for i in range(1,14)}
    pins=read('pins.csv')
    wch={r['ref.pin'].split('.')[1]:r['function'] for r in read(R01/'terminals.csv') if r['ref.pin'].startswith('U1.')}
    assert [r['pin'] for r in pins]==list(map(str,range(1,29)))
    assert {r['pin']:r['pad'] for r in pins}==wch and len({r['role'] for r in pins})==28


def quote(rows,mode='consumed'):
    lines=[]
    frequencies=Counter(r['code'] for r in rows if r['code']!='?')
    for code,n in sorted(frequencies.items()):
        x=catalog(code); a=x['rows'][0];b=x['detail']
        kinds={r['family'] for r in rows if r['code']==code}
        assert len(kinds)==1
        m=max(b['leastNumber'] or 0,b['leastPatchNumber'] or 0);l=b['lossNumber'] or 0; p=b['minPurchaseNum'] or 0
        q=5*n
        units={'consumed':q,'pooled':max(m,q+l),'after_min':max(m,q)+l,'purchase':max(m,p,q+l)}[mode]
        tier=[D(price) for lo,hi,price in b['tiers'] if lo<=units and (hi in (None,-1) or units<=hi)]
        assert len(tier)==1,(code,units)
        stock=min(a['stockCount'],b['stockCount'])
        lines.append(dict(scenario=mode,code=code,per_board=n,kind=kinds.pop(),five_need=q,minimum=m,loss=l,purchase_min=p,
                          units=units,tier_USD=tier[0],five_USD=units*tier[0],stock=stock,sufficient=stock>=units,
                          library=b['componentLibraryType'],preferred=a.get('preferredComponentFlag'),xray=b.get('xrayFlag'),
                          service=' / '.join(x['service']),page_check_PT=x['pagePT'],url='https://jlcpcb.com/partdetail/'+code))
    return lines


def budget(step):
    items=subset(step);semi,non,n=counts(items);priced=quote(items)
    known=sum(x['per_board'] for x in priced)
    noncost=sum(x['five_USD'] for x in priced if x['kind']!='P')/5
    total=sum(x['five_USD'] for x in priced)/5
    checks=dict(semis=semi,nonpassives=non,placements=n,non_USD=noncost,parts_USD=total)
    def flags(t): return ' '.join(k for k,v in zip(checks,t) if checks[k]>v) or '-'
    return dict(step=step,**checks,priced=known,missing=n-known,codes=len(priced),over_target=flags([10,15,50,5,8]),review=flags([15,20,65,8,12]))


def orders():
    summary=[];lines=[]
    for mode in ('consumed','pooled','after_min','purchase'):
        q=quote(subset(5),mode);lines+=q
        total=sum(c['five_USD'] for c in q);non=sum(c['five_USD'] for c in q if c['kind']!='P')
        summary.append(dict(scenario=mode,pieces=sum(c['units'] for c in q),nonpassive_five_USD=non,parts_five_USD=total,
                            nonpassive_per_board_USD=non/5,parts_per_board_USD=total/5,stock_short=' '.join(c['code'] for c in q if not c['sufficient']) or '-'))
    return summary,lines


def extremes(top,bot,vl,vh,il=0):
    # kOhm, volts, microamp; independent resistor limits. Positive leakage enters sense input.
    v=[th*(1+t/b)+i*t/1000 for th,t,b,i in product((vl,vh),(top*.99,top*1.01),(bot*.99,bot*1.01),(-il,il))]
    return [min(v),max(v)]


def screen():
    cv=4.1*1.005
    # Model parameters in engineering.md; no absolute safety or timing claims.
    n=lambda t:10000*math.exp(3435*(1/(t+273.15)-1/298.15))
    ce=[v*b/(t+b) for t,b,v in product((9.9,10.1),(9.9,10.1),(3.6,5.5))]
    z=3.07*1.015*1.025
    return dict(ov_rise_V=extremes(33.2,10,1.183,1.223,.1),ov_fall_V=extremes(33.2,10,1.076,1.116,.1),
        uv_rise_V=extremes(26.1,10,1.183,1.223,.1),uv_fall_V=extremes(26.1,10,1.076,1.116,.1),
        uv_old_fall_V=extremes(18.2,10,1.076,1.116,.1),
        uv_after_two_switches_example_V=extremes(26.1,10,1.076,1.116,.1)[0]-.498*.1-1.15*.045,
        ov_recovery_upper_V=5.5/1.223*1.076,ov_required_ceiling_V=5/1.076*1.223,
        grant_room_mA=1500-498,default_room_mA=500-498,breaker_room_mA=850-498,
        CV_high_V=cv,cv_margin_mV=(4.2-cv)*1000,headroom_before_losses_V=5-cv-.330,
        charge_high_mA=300000*1.1/(680*.99),low_limit_deficit_mA=300000*1.1/(680*.99)-450,
        CE_divider_V=[min(ce),max(ce)],CE_5V_nominal=5/2,CE_2V7_min=2.7*9.9/20,
        CE_rejected_18k2_min_3V6=3.6*9.9/(18.2*1.01+9.9),CE_rejected_15k_min_2V95=2.95*9.9/(15*1.01+9.9),
        CE_min_supply_before_leak=1.3*20/9.9,
        cold_TS_miss_mV=777.5-n(10)*39.5*1.01/1000,hot_TS_miss_mV=n(45)*36.5*.99/1000-145,
        indicated_15_40_ohms=[n(t) for t in [15,40]],logic_release_max_V=z,logic_headroom_mV=(3.267-z)*1000,
        adcin_old_ohms=100000*1.01/2,adcin_new_ohms=10000*1.01/2+4.5,ADC_room_ohms=6140-10000*1.01/2-4.5,
        BAT_divider_uA_at_4V2=4.2/20000*1e6,divider_mAh_day=4.2/20000*24000,
        on_leak_error_mV=50e-9*5050*1000,off_risk_mV=2e-6*100000*1000,
        two_contact_uA=2*3.3/47000*1e6,min_per_contact_uA=3.267/47470*1e6,
        two_contact_mAh_day=2*3.3/47000*24000,prior_two_contact_uA=2*3.3/10000*1e6,dead_start_bound_V=2.0,
        nominal_tail_100us_V=3.3*math.exp(-100e-6/(225*4.7e-6)),time_to_2V5_us=225*4.7*math.log(3.3/2.5),
        stored_in_uJ=.5*4.7*4.1**2,stored_out_uJ=.5*20*3.27959**2,
        wet_peak_not_assessed=True)


def load():
    scans=[]
    for code,ohms,pack in product(('00','01','10','11'),(1.3,1.4,1.5),(3.3,3.6,4.1)):
        n=code.count('1')
        ideal=.6*(1+30/10+n*30/45.3)
        vs=[v*(1+30*t/(10*b)+n*30*t/(45.3*s)) for v,t,b,s in product((.594,.606),(.99,1.01),(.99,1.01),(.99,1.01))]
        hi=max(vs);current=hi/ohms;budget=(pack-hi)/current
        # Reproduce prior illustrative 26 + 25 mOhm path. Positive does not prove service.
        left=pack-hi-.051*current
        scans.append(dict(code=code,ohms=ohms,pack=pack,nominal_V=round(ideal,6),min_V=round(min(vs),6),max_V=round(hi,6),
            window_min_V=round(ideal*.95,6),window_max_V=round(ideal*1.05,6),corner_A=round(current,6),corner_W=round(hi*current,6),
            path_mohm=round(budget*1000,4),illustrative_left_mV=round(1000*left,3),
            feedforward_nF=round(12*(1/10+n/45.3),5),
            decision='REFUSE' if code=='10' or left<=0 else 'UNPROVEN'))
    return scans


def can_start(placements,resolved): return placements<=65 and resolved


def marker_trials(early_enable=False,early_clean=False):
    """Two byte marker: one addressed write can tear to any byte; other byte stable.
    No proof of storage behavior. A valid clean marker only permits locked startup.
    """
    clean=(0xa5,0x5a);dirty=clean[::-1]
    unsafe=normal=states=0
    for path,stage,index,value in product(('charge','preheat','draw'),('prepare','finish'),(0,1),range(256)):
        was,goal=(clean,dirty) if stage=='prepare' else (dirty,clean)
        after=goal[:index]+(value,)+was[index+1:]
        # In each direction, danger comes from overlapping an unsafe interval with a write.
        at_risk=early_enable if stage=='prepare' else early_clean
        if after==clean:
            normal+=1
            unsafe+=int(at_risk)
        states+=1
    return dict(possible_cut_states=states,locked_boot=normal,service=states-normal,unsafe_reboots=unsafe)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--emit',action='store_true');args=parser.parse_args()
    items=read('inventory.csv');validate(items)
    budget_rows=[budget(i) for i in range(6)];ordrows,prices=orders();p=budget_rows[-1]
    assert not can_start(p['placements'],not any(r['status']=='open' for r in items))
    tests=exercise();commands=command_trials();sweep=load()
    assert not any(r['expected']!=r['observed'] for r in tests) and not any(r['simultaneous'] for r in commands)
    assert len(set(r['case'] for r in tests))==len(tests)
    assert len(sweep)==36
    unique={x['code']:x for x in sweep}
    assert unique['00']['window_max_V']<unique['01']['window_min_V']<unique['01']['window_max_V']<unique['11']['window_min_V']
    crossing=next(i for i,x in enumerate(budget_rows) if x['placements']>65)
    stats=screen();stats.update(marker=marker_trials(),torn_bad_enable=marker_trials(True),torn_bad_finish=marker_trials(False,True),
         first_over_65_step=crossing,open_rows=sum(x['status']=='open' for x in items),
         ledger_kinds=dict(Counter(x['family'] for x in subset(5))),catalog_lines_by_library=dict(Counter(x['library'] for x in prices if x['scenario']=='consumed')),
         decision_counts=dict(Counter(x['decision'] for x in sweep)),contract_cases=len(tests),series_obligations=len(commands),
         nonpassive_unpriced=[x['id'] for x in subset(5) if x['family']!='P' and x['code']=='?'],
         power_ratio_11_over_01=(unique['11']['nominal_V']/unique['01']['nominal_V'])**2,
         verdict='HOLD')
    tables={'counts':budget_rows,'orders':ordrows,'prices':prices,'load':sweep,'challenges':tests,'stops':commands}
    data={k+'.csv':csvtext(v) for k,v in tables.items()}
    data['results.json']=json.dumps(stats,indent=2,sort_keys=True)+'\n'
    for k,v in data.items():
        if args.emit:(HERE/k).write_text(v,encoding='utf-8')
        else:assert (HERE/k).read_text(encoding='utf-8')==v,k
    print('planning data only:',p)
    print('policy examples:',len(tests),'ideal paired-stop obligations:',len(commands),'load corners:',len(sweep),'power schematic: HOLD')

if __name__=='__main__':main()
