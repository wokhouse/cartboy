# 2a steps 4–5 | independent electrical desk check

**hold.** direct pack temperature enforcement fails both ways. no guaranteed loaded preset, charge rate or independent stop follows from the nine roles. keep the candidates for inert characterization only. this is a paper screen, not permission for hardware, a real pack or a cartridge. product decisions a–i, architecture-02 boundaries/gates and commercial-delta-01 coverage rows 1–11 control. core-01 support is provisional. no high-current feed topology, load tolerance or loss budget is established in these inputs.

## pack and charge

- LPHD7430085 drawing FD_6121_10 p1: 1S1P, 3.7 V nominal, 2.75–4.20 V operating, 2.75 V discharge cutoff; standard/max charge 1/2 A, discharge 2.5/5 A. ambient charge +10…+45 °C, discharge −20…+60 °C. do not substitute ambient for cell temperature. protection trips: 4.225–4.325 V after 0.7–1.3 s (release 4.025–4.125); 2.70–2.80 V after 14–26 ms (resume 3.00–3.10); 6–6.5 A after 8–16 ms. these allow excursions beyond operating limits and early disconnect near empty. no 5–6 A permission, short clearing energy, recovery guarantee or pulse duty follows. neither <200 mΩ unspecified impedance nor 22 AWG establishes loaded DC sag, mating contact capability or harness protection. require exact assembly, polarity, return, contacts, temperature and fault coordination.
- BQ25185DLHR SLUSF65B pp4,8,17–18, TS/MR6 to GND5, adapter present. fixed B3435 model, R25 ±1%, 36.5–39.5 µA, no return shift. +10 °C gives 665.3–734.5 mV **below even cold exit min 777.5**, much less entry 957.5–1057.5. +45 gives 175.1–193.4 mV **above even hot exit max 145**, much greater than entry 105–125. cold entry/exit crossings −0.42…3.94 / 4.13…8.68 °C; hot entry/exit 55.26…64.07 / 50.66…58.40 °C. thus unsafe start/continuation and premature recovery are possible, not just inaccurate nominal trips. these ranges omit curve, beta error, gradients and delay. for guaranteed direct entry by the edges the model would need cold minimum R >28.973 kΩ and hot maximum R <2.6583 kΩ (use unrounded crossings). require true permitted interval including uncertainty and lag contained in pack range for every start, continued charge and restart; distinct discharge and local board/port/output limits remain open. reject unknown sensor/return, open, short, misleading in-range and shared failures; TS low also invokes button behavior. no discharge veto credit.
- pp7,12,16: 4.2 V selection ±0.5% gives 4.179–4.221 V at BAT2. fits drawing “Max. Charge Voltage” 4.20 ±0.05 by 29 mV at top, **exceeds operating ceiling by 21 mV**, just 4 mV below earliest protection detection before offsets/transients. not an unconditional pass. require actual cell upper bound ≤4.20 V pending reconciliation and below earliest protection threshold; no assumed lead-drop credit near termination. no alternative voltage selected. fast charge ±10% at 5 V ≥40 mA plus external programming tolerance; 1 A nominal is not a guaranteed 1 A ceiling. include precharge (20% typical, rising transition 2.9–3.1 V), depleted/absent pack, trickle, taper and recharge. termination near 10% requires dominant constant-voltage loop; input/system limiting or thermal regulation can defeat termination. recharge ~100 mV below regulation resets timers. 360 min typical, quarter precharge, TS suspension and CE/input reset are not retained protection. CE4 high disables charge, not SYS or supplement. verify actual positive pack current ceases independently with CE forced low, including replug, resets and recovery. status toggles can be an absent pack capacitor.

## source and rails

- BQ pp5–7,10,14–16,23: intersection of recommended 2.7–5.5, electrical 3.6–18 and application 3.3–18 is **3.6–5.5 V at IN10**, necessary not sufficient for charging. require above rising start (3.15 max), sleep exit differential (up to 262 mV at BAT=4 V, tracking inactive), and above actual input regulation threshold after losses. pp6/14 give 330/300 mV typical tracking, not maxima; nontracking 3.6 V. at 4.221 V plus 330 mV, only 449 mV from 5 V before limiting. input FET 470 mΩ max only at 5 V/1 A; check SYS and BAT headroom separately, not another drop ahead of IN. SYS1 4.41–4.59 V only at specified 5 V, BAT 3.6 V, 100 Ω condition. not battery-only output. input overvoltage trip 18–19 V is not port protection at 5.5 V.
- pp6,15–16: 4.2 V map 24/18/13 kΩ → ILIM100/500/1100; at 5 V limits 80–98 / 450–498 / 995–1100 mA (last electrical row labeled 1050). require grant ≥ worst complete port draw including outside paths and attachment/inrush; nominal 100/500 mA grants leave only 2 mA each outside limiter in steady state. no grant proven by receptacle. for no clipping require worst charge + simultaneous SYS input demand + overhead ≤ low limit, avoiding double count. 500 mA example can demand 550 mA, 52 above even 498 before logic. reducing charge or supplement is not full-rate pass. pp5,8,17: hypothetical 800 mA at 5→3.8 V, no other load, 0.96 W, 110.57 °C at 45 °C using JEDEC 68.3 °C/W, above typical 100 °C foldback. sensitivity only, not board temperature. die shutdown auto-recovers.
- battery-only: pp5–8,16,23 require BAT above actual disconnect and restart thresholds as applicable; screen >3.15 V per application guidance, not a guarantee. falling 3 V typical, rising hysteresis 90–210 mV without IN, 110–190 with IN. 2.75 V pack floor does not promise SYS. BAT→SYS ≤3.125 A total, not guaranteed usable: 3.13 A typical reverse trip at 4 V, 18% accuracy row at 27 °C does not bound whole range. 140 mΩ max only at 4.5 V/400 mA, outside pack range. do not transfer to multiamp conditions.
- TPS63031DSKR SLVS696D pp4–5,8–9: VIN/VINA 1.8–5.5 V, startup worst 2.0 V (1.9 at 0–85 °C); PS/SYNC high 3.267–3.333 V, low 3.201–3.498 V static. 0.9–1.3 A average switch limit at 3.6 V/25 °C is not available output. verify logic load, startup, rail dips, reset and off-state injection. CH32X035 v2.3 PDF p32 table 3-23 **rated ADC 3.0–5.3 V**, degraded possible 2.5–5.5; use ≥3.0 for rated claims, not core's 2.5 floor. sensor 2.4–4.2 per core. no game reserve.

## inert load admission

TPS62827ADMQR SLVSEF9I pp3–6,9–14. only cable vacant, no USB power credit. distinguish loaded BAT B, buck VIN6 U after upstream losses, regulated node W before downstream loss, dummy terminals V across R. all voltages include return drops. for each candidate band and all corners require:

1. 2.5 ≤ U ≤ 5.5 V, 0.6 ≤ W ≤ 4 V, I=V/R plus other output demand ≤4 A. require positive verified regulation reserve `Umin − Wmax − Imax*(Rhigh,max + DCRmax)` after transient/error allowance (§7.3.3). equality is ideal dropout boundary, not demonstrated regulation. 26 mΩ typical only. at loaded 3.15 V even lossless 3.3 impossible; 3.7 leaves 400 mV for 3.3; 4.2 leaves 200 mV for 4.0, itself with zero upper tolerance room. 594–606 mV FB in PWM is not socket accuracy; include divider, leakage, ripple, selection and contacts. PG watches FB, not requested level.
2. steady source demand `W*I/(efficiency*U)` at buck input plus concurrent upstream loads must fit each actual path; include surge separately. if all via SYS, ideal upper power `3.125*B` before logic and losses; if not, only actual SYS loads use that limit and no BATFET protection credit outside it. total pack ≤5 A and within verified lower source/harness/thermal limits. no efficiency floor established. synthetic examples, **not presets or FCC01 values**: 4 V/1 Ω needs 16 W, impossible via SYS even at 4.2 V (13.125 W); 3.3 V/1.1 Ω needs 9.9 W, leaves 1.6625 W for everything else at 3.7 V through SYS (aggregate efficiency ≥85.62%). 1.8 V/0.45 Ω needs 7.2 W, not excluded by ideal power at 3.7 but exactly 4 A, no current tolerance. latter two not proven reachable. no representative resistance interval supplied.
3. peak below 4.8 A minimum static high-side limit and qualified inductor boundary; at 4 A require ripple <1.6 A peak-to-peak absent transients. nominal 0.47 µH/2.2 MHz at 4.2→1.8 gives 0.995 A pp, not bounded. 6.4 A maximum DC trip is not peak clamp (propagation delay). after 32 limiting cycles buck retries after ~100 µs off; BQ BAT fault retries ~250 ms, 4–7 consecutive within 2 s before latch, SYS short has separate adapter retries. neither meets no-retry.
4. require measured terminal interval including uncertainty wholly inside requested band, distinguishable from each wrong state, and independently below hazard limits. one divider is one setting. require healthy reachable cases for all three and fixed preheat; refuse invalid load, unavailable or unknown before activation, interrupt loss of permission without fallback. prove independent actual interruption before first retry and within separate mode deadlines under stalled control, failed switch, short, wrong level, dead plug through withdrawal and rail loss. count residual energy and any repeated pulses at load (`integral v*i dt`; include stored energy if outside observation). prove held request cannot restart, severe fault survives cycling until local service to locked; fresh idle/unlock/action, no preheat handoff. no numeric accuracy, thermal guard, deadline, allowable leakage, energy or clearing bound can be inferred here. isolated limited emulator and inert evidence only; no physical test performed.

## reproduction

run the following standalone with `python3 -B` (SI unless labeled). examples are necessary screens, not selections.

```python
from math import exp, log
for t in (10,45):
    r=10000*exp(3435*(1/(273.15+t)-1/298.15))
    print(t,'C, ohm, mV low/nom/high',r,*[r*i*k/1000 for i,k in [(36.5,.99),(38,1),(39.5,1.01)]])
for name,lo,mid,hi in [('cold entry',957.5,1007.5,1057.5),('cold exit',777.5,820,860),('hot entry',105,115,125),('hot exit',125,135,145)]:
    print(name,'C low/nom/high',*[1/(1/298.15+log(v/(10*i*k))/3435)-273.15 for v,i,k in [(hi,36.5,.99),(mid,38,1),(lo,39.5,1.01)]])
print('required direct cold min R, hot max R (ohm)',1.0575/36.5e-6,.105/39.5e-6)
cv=4.2*1.005
print('CV V',4.2*.995,cv,'margins mV',*[1000*(v-cv) for v in (4.2,4.25,4.275-.05)])
print('DPM V at CV high; remaining from 5 V',cv+.330,5-cv-.330)
print('logic V',3.3*.97,3.3*1.06,'SYS V',4.5*.98,4.5*1.02)
for grant,low,high in [(100,80,98),(500,450,498),(1100,995,1100)]:
    print('grant mA, external room, fast nominal ceiling without other demand',grant,grant-high,low/1.1)
print('500 mA example, deficit vs best and worst limit mA',550-498,550-450)
print('800 mA example at 5/3.8 V; W, JEDEC junction at 45 C', (5-3.8)*.8,45+68.3*(5-3.8)*.8)
for b in (2.75,3.15,3.7,4.2):
    print('loaded BAT V, ideal W through SYS, ideal R floor at 3.3V via SYS, gross V left for 3.3,4', b,b*3.125,3.3**2/(b*3.125),b-3.3,b-4)
for v,i in [(1.8,4),(3.3,3),(4,4)]:
    print('synthetic V,A,R,W,ideal source A at 3.7 and 4.2, typ switch drop V',v,i,v/i,v*i,v*i/3.7,v*i/4.2,.026*i)
print('3.3 V 3 A 3.7 V ideal loss budget via SYS W and required efficiency',3.7*3.125-3.3*3,3.3*3/(3.7*3.125))
print('4 A peak ripple pp boundary',2*(4.8-4),'1.8 V 4.2 V nominal ripple',(1.8*(1-1.8/4.2))/(.47*2.2))
```

input SHA-256 (relative to /home/fungj/projects/gameyboy-cart):
```
9efadea0c384ad87b46f7372b62e55ef01e78aad311d611cb151b38e95d7ae9a  bom/commercial-510-01/product-decisions.md
ad2554927422cab6c8f555de180b42d4cb296cfad4e9299597d3abb2fa394085  bom/architecture-02/README.md
5cfc4f09b54db3ed1808126da46b3ed56cc518595ff13f8bd143d2621da979c1  bom/stage-2a/core-01/README.md
f1fb4e69b3e33d3ce15545b40f66094d4cebefe0f6c709af9a3e6481ce0b6842  bom/stage-2a/core-01/support.csv
fc23a7864c9b9276bc35aae24fc9a94eb60d42b3697a9b48f5b853a46434e2a1  bom/stage-2a/interfaces-01/README.md
a2c6454d98c460e393cc2d5baeb199f2d2e85739b2815a692e5b4f50f18eaebd  bom/stage-2a/commercial-delta-01/README.md
91009e1c6d6fdc40f78a2722deae7e05e1254cf772495e3df172426938f9f1a0  bom/stage-2a/commercial-delta-01/coverage.csv
7a18fc000066a229a70ce59fcde111369264c8a31e16b6a15e41b9da9e981d34  bom/stage-2a/commercial-delta-01/commercial-delta.csv
b10f912efec77ec6cea2d5266880173206173edbcc7ee3fe02552ec801563a30  bom/stage-2a/interfaces-01/evidence/pack.pdf
c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684  /home/fungj/.hermes/cache/scratch/cart-sourcing-3Mx2PIte/power/bq25185.pdf
7332b6b39605281419571ff4564e6bda5217dbaa2458b77b130bb81956d20a54  /home/fungj/.hermes/cache/scratch/cart-sourcing-3Mx2PIte/power/tps63031.pdf
8a309f2a40486a380242d3f178eb4bda3ef4dca3deca647fa82f763d14866f63  /home/fungj/.hermes/cache/scratch/cart-sourcing-3Mx2PIte/regulator/tps62827a.pdf
a3f2a0f66cfc75368ed5d71b44cfba0d18170efe1a3295bc90a8b647a4913aba  /home/fungj/.hermes/cache/scratch/cart-sourcing-3Mx2PIte/regulator/ch32x035.pdf
```