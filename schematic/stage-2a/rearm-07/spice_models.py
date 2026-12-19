"""Pin-ordered ideal models. Supply estimates are partial, not inrush limits.

U11.10 uses the event solver's settled U11.13 as one input to break the
algebraic loop. The driver of U11.13 must then reproduce the same bit.
U15 is the physical feed/token package, not persistent fault memory.
"""

MODELS = {
    "Q1": "upper",
    "Q3": "sink",
    "Q4": "sink",
    "U18": "charge_state",
    "U9": "dual221",
    "U17": "veto",
    "U11": "stop02",
    "Q2": "sink",
    "RN5": "pulls",
    "RN6": "pulls",
    "U12": "veto",
    "U13": "choose",
    "U14": "supplygate",
    "U15": "history",
    "U16": "veto08",
}
NOR = """
.subckt dual221 a1 b1 r1 q1b q2 tc tr g a2 b2 r2 q2b q1 ec er rail
* State from pin-driven events. The RC pins here only preserve the DC network.
Bopen q1 g v={openbit*v(rail,g)}
Bopenn q1b g v={(1-openbit)*v(rail,g)}
Bpermit q2 g v={timebit*v(rail,g)}
Bpermitn q2b g v={(1-timebit)*v(rail,g)}
Rdc tc g 1e12
Rraw ec g 1e12
Bload rail g i={v(q2,g)/10k}
.ends dual221
.subckt stop02 y1 a1 b1 y2 a2 b2 g a3 b3 y3 a4 b4 y4 rail
B1 y1 g v={max(v(a1,g),v(b1,g))<1.65 ? v(rail,g) : 0}
B2 y2 g v={max(v(a2,g),v(b2,g))<1.65 ? v(rail,g) : 0}
B3 y3 g v={max(v(a3,g),latched*v(rail,g))<1.65 ? v(rail,g) : 0}
B4 y4 g v={max(v(a4,g),v(b4,g))<1.65 ? v(rail,g) : 0}
Bload rail g i={v(rail,g)>1 ? 2u : 0}
.ends stop02

.subckt veto08 a1 b1 y1 a2 b2 y2 g y3 a3 b3 y4 a4 b4 rail
B1 y1 g v={min(v(a1,g),v(b1,g))>1.65 ? v(rail,g) : 0}
B2 y2 g v={min(v(a2,g),v(b2,g))>1.65 ? v(rail,g) : 0}
B3 y3 g v={min(v(a3,g),v(b3,g))>1.65 ? v(rail,g) : 0}
B4 y4 g v={min(v(a4,g),v(b4,g))>1.65 ? v(rail,g) : 0}
Bload rail g i={v(rail,g)>1 ? 2u : 0}
.ends veto08
"""


SUPPLY = """
.subckt choose g y1 a pr mode b y2 st
* Only 0/5 V bus, clamped valid SYS or off. Both mode pins grounded.
.model path sw(ron=.04 roff=1e12 vt=0 vh=0)
.model low sw(ron=40 roff=1e12 vt=0 vh=0)
Susb a y1 a b path
Ssys b y2 b a path
Sst st g b a low
Rfloor y1 g 1e10
.ends choose
.subckt supplygate y a g on
.model pole sw(ron=.06 roff=1e12 vt=1 vh=0)
.model qod sw(ron=150 roff=1e12 vt=-.35 vh=0)
Sfeed a y on g pole
Sclear y g g on qod
.ends supplygate
.subckt history clr1 d1 clk1 pre1 q1 qb1 g qb2 q2 pre2 clk2 d2 clr2 rail
Bf q1 g v={feedbit*v(rail,g)}
Bnf qb1 g v={v(rail,q1)}
Bh q2 g v={tokenbit*v(rail,g)}
Bnh qb2 g v={v(rail,q2)}
.ends history
* Ideal command-controlled series sink only. Gate referred to board
* ground in this abstraction. No operating Vgs or body-diode credit.
.subckt upper gate source drain
.model topfet sw(ron=.1 roff=1e11 vt=1.4 vh=0)
Supper drain source gate 0 topfet
.ends upper
.subckt charge_state clr1 d1 clk1 pre1 q1 qb1 g qb2 q2 pre2 clk2 d2 clr2 rail
Bpermit q1 g v={cebit*v(rail,g)}
Bbar qb1 g v={v(rail,q1)}
Bsp q2 g v={usedbit*v(rail,g)}
Bfree qb2 g v={v(rail,q2)}
.ends charge_state
Breq request 0 v={reqbit*v(v33)}
Bclk grant 0 v={clockbit*v(v33)}
Rsense v33 prime {source_ohms}
* Positive contributions omitted by the original behavioral source drivers.
Badded v33 0 i={max(0,v(gate,accept))/10k+v(en)/10k+(max(0,v(want,loss))+max(0,v(spent_n,loss))+max(0,v(spent_n,proof))+v(grant)+v(feed)+v(ce_ok))/100k+max(0,v(request,eligible))/10k}
"""
