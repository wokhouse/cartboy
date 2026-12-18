"""Desk screen only. Read a single component temperature trace; never approval.
Input CSV: time_s,temp_c. Time strictly increasing. No smoothing or extrapolation.
Usage: python3 reflow_check.py sdp36 profile.csv --liquidus 217 --passes 1 --last --dry --no-wash
       python3 reflow_check.py ytl profile.csv --liquidus 217 --passes 1 --last --dry --no-wash
"""
import argparse, csv, math, sys
from pathlib import Path

def trace_checks(rows,part,tl):
    if len(rows)<3 or not all(math.isfinite(x)and math.isfinite(y)for x,y in rows) or not math.isfinite(tl) or not 0<tl<300:raise ValueError('missing or nonfinite data')
    t,ys=zip(*rows);peak=max(ys);imax=ys.index(peak);low=min(150,tl)
    if not t[0]>=0 or not (0<imax<len(rows)-1 and ys[0]<=low and ys[-1]<low and peak>max(200,tl)):raise ValueError('incomplete heating and cooling or no reflow')
    if part=='ytl'and ys[0]>25:raise ValueError('need initial rise through 25 °C for YTL')
    segments=list(zip(rows,rows[1:]))
    if any(b<=a or b-a>1.000001 for (a,x),(b,y) in segments):raise ValueError('times must increase, maximum sample interval 1 s (review rule)')
    def above(q,eq=False):
        secs=0
        for (a,x),(b,y)in segments:
            if x==y:secs+=(b-a) if x>q or (eq and x==q) else 0
            else:secs+=(b-a)*max(0,min(1,(max(x,y)-q)/abs(y-x)))
        return secs
    def rise(q):
        if ys[0]==q:return t[0]
        return next(a+(b-a)*(q-x)/(y-x) for (a,x),(b,y)in segments if x<q<=y)
    def entering(q):return sum(1 for (a,x),(b,y)in segments if x<=q<y)
    L=above(tl);up=max((y-x)/(b-a) for (a,x),(b,y) in segments if max(x,y)>tl);down=max((x-y)/(b-a) for (a,x),(b,y) in segments if max(x,y)>tl)
    near=above(peak-5,True)
    rt={'peak C':(peak,peak<=260),'liquidus crossings (up)':(entering(tl),entering(tl)==1),'cooling max above TL C/s':(down,down<=6)}
    if part=='sdp36':
        rt.update({'TL C':(tl,tl<220),'time above TL s':(L,L<150),'time above 200 C s':(above(200),above(200)<=150),'rise max above TL C/s':(up,up<=3),'near-peak proxy s':(near,near<=30)})
    elif part=='ytl':
        if tl!=217:raise ValueError('YTL published curve requires TL 217 C')
        pre=rise(200)-rise(150);ramp=17/(rise(tl)-rise(200));avg=(peak-tl)/(t[imax]-rise(tl));elapsed=t[imax]-rise(25)
        rt.update({'time above TL s':(L,60<=L<=150),'preheat 150 to 200 s':(pre,60<=pre<=180),'rise 200 to TL C/s':(ramp,1.5<=ramp<=2),'avg TL to peak C/s':(avg,avg<=3),'within 5 C of peak s':(near,20<=near<=40),'25 C to peak s':(elapsed,elapsed<=480)})
    else:raise ValueError('unknown part')
    return rt

def run():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('part',choices=('ytl','sdp36'));ap.add_argument('csv',type=Path);ap.add_argument('--liquidus',required=True,type=float);ap.add_argument('--passes',required=True,type=int)
    for k in ['last','dry','no-wash']:ap.add_argument('--'+k,action='store_true')
    cfg=ap.parse_args()
    try:
        with cfg.csv.open(newline='',encoding='utf-8-sig')as f:
            data=csv.DictReader(f)
            if data.fieldnames!=['time_s','temp_c']:raise ValueError('expected time_s,temp_c')
            samples=[(float(row['time_s']),float(row['temp_c'])) for row in data]
        r=trace_checks(samples,cfg.part,cfg.liquidus)
    except (OSError,AssertionError,TypeError,ValueError,StopIteration,KeyError)as e:raise SystemExit('HOLD • invalid/incomplete profile: '+str(e))
    for key,(v,ok)in r.items():print(key,round(v,5),'ok' if ok else 'HOLD')
    print('Piecewise linear estimate, no allowance for measurement uncertainty. Confirm real peak dwell and full oven records.')
    if not (cfg.passes==1 and cfg.last and cfg.dry and cfg.no_wash and all(z[1]for z in r.values())):raise SystemExit('HOLD • thermal or handling condition failed or absent')
    print('Numerical screen only. Reel, stencil, temperature uncertainty and factory approval still required. NOT RELEASED.')

if __name__=='__main__':run()
