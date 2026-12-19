"""Power and interruption feasibility constraints. Not firmware or a switch model."""
from itertools import product
from math import exp, log
from dataclasses import dataclass, replace


def rail(load_mA, cap_uF, ramp_ms):
    # Explicit requirements, not guaranteed minima. Include every consumer and bypass.
    vlo, vhi = 3.3 * .95, 3.3 * 1.05
    falling = 2.93 * .98
    rising = 2.93 * 1.02 * 1.015
    to_input = vhi / (4.5 * .75)
    demand = (load_mA + cap_uF * vhi / ramp_ms) * to_input + 10
    fall = cap_uF * 1000 / load_mA
    abort = 50 + 2 + .4
    slack = (falling - 2.7) * fall - abort
    cmin = max(4, load_mA * max(100, abort / (falling - 2.7)) / 1000)
    cmax = min(20, ((90 - 10) / to_input - load_mA) * ramp_ms / vhi)
    return dict(load_mA=load_mA, cap_uF=cap_uF, ramp_ms=ramp_ms,
                original_release_mV=1000 * (vlo - 3.07 * 1.015 * 1.025),
                release_mV=1000 * (vlo - rising), falling_min_V=falling,
                erratum30_nominal_mV=1000 * (3.3 * .92 - rising),
                por_demand_mA=demand, por_reserve_mA=90 - demand,
                por_excess_vs_95_max_mA=demand - 95, fall_us_per_V=fall,
                abort_slack_us=slack, cmin_uF=cmin, cmax_uF=cmax,
                conditional=(cmin <= cap_uF <= cmax and vlo > rising
                             and load_mA + cap_uF * vhi / ramp_ms <= 200
                             and ramp_ms * 1000 / vhi >= 30))


def window(top=120000, mid=2000, low=10000, tol=.004, load=50e-9):
    """TPS3701. A is the upper tap, B the lower. Both inputs load the chain."""
    corners = list(product(*[(r*(1-tol), r*(1+tol)) for r in (top, mid, low)],
                           (-load, load), (-25e-9, 25e-9)))

    def span(pin, vmin, vmax):
        hits = []
        for x, y, z, ia, ib in corners:
            for v in (vmin, vmax):
                if pin == 'A':
                    hits.append(v + x * (ia + (v + ib*z)/(y+z)))
                else:
                    hits.append(v + (x+y) * (v/z + ib) + x*ia)
        return min(hits), max(hits)

    uv, uf = span('A', .400, .413), span('A', .397, .403)
    ov, of = span('B', .397, .403), span('B', .387, .400)
    return dict(corners=len(corners), uv_rise=uv, uv_fall=uf, ov_rise=ov, ov_fall=of,
                ok=uf[0] > 4 and uv[1] < 4.75 and of[0] > 5.05 and ov[0] > 5.05 and ov[1] < 5.4)


@dataclass(frozen=True)
class Input:
    # True at each raw request, after lock/record authorizations, not a clock generator.
    bus: float = 5
    ok: bool = True
    live: bool = True
    clock_a: bool = True
    clock_b: bool = True
    empty_a: bool = False
    empty_b: bool = False
    pmic: bool = True
    commit: bool = False


@dataclass
class Memory:
    second: bool = False
    last_commit: bool = False
    confirms: tuple = (False,False)
    last: tuple = (False, False)
    arms: tuple = (False, False)


@dataclass(frozen=True)
class State:
    window: bool
    clears_n: str
    clocks: str
    stored: str
    confirms: str
    gates: str
    can_charge: bool


def bits(states):
    return ''.join('1' if x else '0' for x in states)


def sample(memory, i, fault='ok'):
    # Stimuli stay clear of both hysteresis bands. Reject an ambiguous test point.
    w = window()
    win = w['uv_rise'][1] < i.bus < w['ov_fall'][0]
    if not (win or i.bus < w['uv_fall'][0] or i.bus > w['ov_rise'][1]):
        raise ValueError('resolve history and corner first')
    sensed = win or fault == 'window_high'
    live = i.live or fault == 'live_high'
    clks = (i.clock_a, i.clock_b)
    qs, paths, releases, confirms = [], [], [], []
    pulse = i.commit and not memory.last_commit and fault != 'commit_stuck'
    for k, lane in enumerate('AB'):
        # Separate 3-input gates and stores. A miss does not modify the other clock.
        enable = (sensed and i.ok and live) or fault in ('shared_clear_high', 'clr'+lane)
        releases.append(enable)
        q = memory.arms[k]
        if not enable and fault != 'miss'+lane:
            q = False
        elif enable and clks[k] and not memory.last[k]:
            q = True
        if fault in ('shared_q_high', 'q'+lane):
            q = True
        qs.append(q)
        # Independent N-channel pairs. A body diode conducts pack -> PMIC only.
        confirm = memory.confirms[k]
        if not clks[k] and fault != 'miss_release_'+lane:
            confirm = False
        elif pulse:
            # Use the previously settled Q, never a simultaneously arriving clock.
            assert memory.last == clks, 'commit cannot coincide with raw transition'
            confirm = memory.arms[k]
        confirms.append(confirm)
        sink = (confirm if memory.second else clks[k]) and (enable if fault == 'wire_only' else q)
        empty = (i.empty_a, i.empty_b)[k] or fault == 'proof'+lane
        bypass = fault == 'mechanical' and empty
        paths.append(bypass or sink or fault in ('weld'+lane, lane+'_high', 'shortD'+lane))
    memory.last_commit = i.commit
    memory.confirms = tuple(confirms)
    memory.last = clks
    memory.arms = tuple(qs)
    # Do not use the PMIC's UV/OV shutdown as a third credited stop. Count a
    # possible path even if that input would normally shut the PMIC down.
    fed = i.bus > 0 and (i.pmic or fault == 'ce')
    return State(win, bits(releases), bits(clks), bits(qs), bits(confirms), bits(paths), fed and all(paths))


TRIPS = {'uv': dict(bus=4.1), 'ov': dict(bus=5.6), 'cc': dict(live=False),
         'reset': dict(ok=False), 'thermal': dict(live=False)}


def trace(reason, fault='ok', second=False):
    # Deliberately keep the PMIC path enabled even when commands must stop.
    m = Memory(second=second)
    high = Input()
    low = replace(high, clock_a=False, clock_b=False)
    sequence = [('reset', replace(low, ok=False, live=False)), ('qualified', low),
                ('clock', high), ('start', replace(high,commit=True)), ('trip', replace(high, **TRIPS[reason])), ('held', high),
                ('idle', replace(low, live=False)), ('qualified_again', low), ('new_clock', high), ('fresh', replace(high,commit=True))]
    return {name: sample(m, event, fault) for name, event in sequence}


def grant(cc1, cc2, status, bus):
    # Decoded comparator status and independent narrow voltage bands must match.
    def channel(v):
        if 0 <= v <= .12:
            return 0
        if .78 <= v <= 1.10:
            return 2
        if 1.44 <= v <= 1.92:
            return 3
        return -1
    a, b = channel(cc1), channel(cc2)
    return (4.80 <= bus <= 5.00 and (a,b) in ((2,0),(3,0),(0,2),(0,3))
            and status == a + 4*b)


def budget():
    # 320 mA request, 20 mA logic target, not the r03 rail. No guaranteed Imin.
    high = 4.10*1.01
    i_high = .320*1.10
    r_total = .174*2 + .010 + .1
    release = 2.93*1.02*1.015
    required = release + 2*.350 + .05 + .10
    precharged = 2.2*1.10
    excess = high - 2.90
    return dict(cell_margin_mV=1000*(4.2-high), input_margin_mA=500-495-1,
                demand_mA=1000*i_high + 20*3.465/(.75*4.5) + 10,
                cv_headroom_mV=1000*(4.5-high-.060-r_total*i_high),
                thermal_W=(5.05-2.90)*i_high, held_5h_mAh=i_high*5000,
                restart_level_V=4.10*.95, fast_current_max_mA=1000*i_high,
                return_mV={str(v): (v-required)*1000 for v in (3.30,3.60,4.10)},
                dropout_needed_V=required, reserve_mV_fast_pair=1000*(3.60-required+2*(.350-.20)),
                cap_peak_A_at_100mOhm=excess/.100,
                cap_mismatch_uJ=.5*precharged*excess**2,
                cap_excess_uC=precharged*excess,
                cap_energy_lost_uJ=.5*precharged*(high**2-2.90**2),
                crossover_us=.100*precharged*log(100),
                error_suggested_A=15e-6/.010, oc_one_ms_mC=i_high,
                raw_cap_uF=1.10, vset_kohm=[330*.99,330*1.01])


def enter(pack=3.00, terminal=2.90, *, source=True, any_empty=False, temps=True,
          denial=True, verified_off=True, stale=False, readback=True, busy=False):
    """Screen both closures, not just the final enable. Values at commitment time.

    Require an actual isolated charge terminal to be below the pack by more
    than the 50 mV combined measurement, sampling and command delay budget.
    This is a necessary precondition, not proof of zero residual current.
    """
    return bool(2.95 <= pack <= 4.05 and 2.55 <= terminal <= 4.05
                and .050 < pack-terminal <= .750 and not any_empty
                and source and temps and denial and verified_off
                and readback and not stale and not busy)


def settle(m, i, fault='ok', glitch=False):
    assert m.second
    sample(m, replace(i,commit=m.last_commit), fault)
    clk = all(m.arms)
    if glitch:
        sample(m, replace(i,commit=False), fault)
    return sample(m, replace(i,commit=clk), fault)


def history():
    # Compose the existing journal contract, not its rejected FPGA implementation.
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'r03'))
    try:
        from study import Guard, DIRTY
    finally:
        sys.path.pop(0)
    g = Guard().reboot()
    response = {'clean_boot': g.state}
    mem = Memory(second=True)
    off = Input(clock_a=False, clock_b=False, live=False, pmic=False)
    assert settle(mem, off).gates == '00'
    assert g.idle() and g.commit('charge')
    source = grant(.94, 0, 2, 4.94)
    assert enter(denial=g.journal==DIRTY, source=source)
    assert g.start('charge', empty=False, source_ok=source)
    assert settle(mem, replace(off, live=g.live)).gates == '00'
    response['first'] = settle(mem, replace(off, live=g.live, clock_a=True)).gates
    assert enter(denial=g.journal==DIRTY, source=source)
    bias = settle(mem, Input(live=g.live, pmic=False))
    response['both_before_enable'] = bias.gates
    response['bias_cell_path'] = bias.can_charge
    response['admit'] = settle(mem, Input(live=g.live)).gates
    # ADC loses class. The PMIC reading and both raw requests remain high.
    g.check(cc=grant(.41, 0, 2, 4.94))
    response['detach'] = settle(mem, Input(live=g.live)).gates
    assert not g.finish(off=True, low=False, detached=False)
    g.check(cc=grant(.94, 0, 2, 4.94))
    response['false_return'] = settle(mem, Input(live=g.live)).gates
    response['power_lost'] = settle(mem, Input(bus=0, live=False, ok=False)).gates
    # A dirty record persists without a final write, including after a severe stop.
    assert g.reboot().locked_out
    severe = Guard()
    assert severe.idle() and severe.commit('charge') and severe.start('charge', empty=False)
    severe.check(thermal=False)
    g = severe.reboot()
    response['dirty_boot'] = g.state
    response['strap'] = g.service(True, True)
    assert not g.service(False, True)
    response['remote'] = g.service(True, True, local=False)
    assert not g.service(False, True) and g.service(True, True)
    response['after_local'] = g.state
    return response


# These are local channel failures at a delivered stop, not every physical cause.
SINGLES = ('ok','weldA','weldB','shortDA','shortDB','ce','missA','missB',
           'A_high','B_high','qA','qB','clrA','clrB')
CONTROLS = ('wire_only','shared_q_high','shared_clear_high','window_high','live_high')


def challenge():
    for cause,fault in product(TRIPS,SINGLES+CONTROLS):
        t = trace(cause,fault)
        yield dict(cause=cause,fault=fault,start=t['start'].gates,
                   clear_n=t['trip'].clears_n,trip=t['trip'].gates,held=t['held'].gates,
                   idle=t['idle'].gates,fresh=t['fresh'].gates,
                   blocked=not any(t[s].can_charge for s in ('trip','held','idle')))


def reassert(clear=False):
    m = Memory()
    return [sample(m,i).gates for i in (Input(), Input(clock_a=False,live=not clear),Input())]


def staged(drop, revoke=False, fault='ok'):
    """One brief raw withdrawal. Both requests then return before the monitor reacts."""
    m = Memory(second=True)
    high = Input()
    low = Input(clock_a=False, clock_b=False, live=False)
    pulse = replace(high,commit=True)
    loss = replace(high, clock_a='A' not in drop, clock_b='B' not in drop, live=not revoke)
    events = [('init',low), ('qualify',replace(low,live=True)), ('before',high),
              ('admit',pulse), ('steady',high), ('loss',loss), ('restore',high),
              ('return',pulse if fault=='repeat_commit' else high), ('stop',low),
              ('clearance',replace(low,live=True)), ('next',high), ('again',pulse)]
    return {step:sample(m, event, fault).gates for step,event in events}


def chain(first, second, fault='ok', cause=None, persistent=False):
    """Settled first outputs drive Uc.11. Each event lasts beyond RC settling.

    Keep the charging path commanded even when the upstream PMIC should stop.
    Treat an extra second-clock edge as a separate injected fault.
    """
    m = Memory(second=True)
    injection = fault if persistent or not cause else 'ok'
    def drive(i, glitch=False):
        return settle(m, i, injection, glitch).gates
    def drop(who):
        return Input(clock_a='A' not in who, clock_b='B' not in who)
    both_low = drop('AB')
    inactive = replace(both_low,live=False)
    drive(replace(inactive,ok=False))
    drive(both_low)
    result = {'first':drive(drop('B')), 'start':drive(Input())}
    if cause:
        injection = fault
        result['trip'] = drive(replace(Input(), **TRIPS[cause]))
        result['held'] = drive(Input())
    else:
        result['lost'] = drive(drop(first))
        result['back'] = drive(Input(),glitch=fault=='clock_glitch')
        result['lost2'] = drive(drop(second))
        result['back2'] = drive(Input())
    if cause and not persistent:
        injection = 'ok'  # clear the injected fault before the healthy reference cycle
    result['off'] = drive(inactive)
    drive(both_low)
    drive(drop('A'))
    result['new'] = drive(Input())
    return result


def phase(cap=14, load=40):
    # Active budget after port verification only. Conservative 1k load is 970 ohm.
    high = 3.3*1.05
    tr = [-r*c*1e-3*log(1-th) for r,c,th in product((970,1030),(70,120),(.30,.80))]
    return dict(raw_and_store_mA=6*high/.970, including_live_mA=7*high/.970,
                remaining_during_clock_mA=load-8*high/.970,
                bus_mA=352+load*high/(.75*4.5)+10,
                abort_slack_us=cap*1000*(2.93*.98-2.7)/load-52.4,
                settle_us=[min(tr),max(tr)],
                fall_to_10pct_us=1.03*120*log(10))


def elapsed():
    """Ideal Q1/clear, two receiver thresholds, shared exponential RC.

    The stop stimulus is a received raw low, not a claim about pulse propagation.
    """
    results=[]
    for r,c,up_a,up_b,down,duration,lane in product(
            (970,1030),(70,120),(.30,.80),(.30,.80),(.10,.25),(1,50,500),'AB'):
        tau = r*c/1000
        v = 0
        state = [False,False]
        confirmed = [False,False]
        def step(raw, q1, us, clock_fault=False):
            nonlocal v
            dest = float(all(q1) and not clock_fault)
            v = dest+(v-dest)*exp(-us/tau)
            for k,up in enumerate((up_a,up_b)):
                if not raw[k]:
                    confirmed[k] = False
                if v <= down:
                    state[k] = False
                if not state[k] and v >= up:
                    state[k] = True
                    confirmed[k] = bool(q1[k] and raw[k])
            return bits(a and b for a,b in zip(q1,confirmed))
        hi = (True,True)
        lo = (False,False)
        before = step(hi,hi,500)
        during = step((lane!='A',lane!='B'),hi,duration)
        returned = step(hi,hi,500)
        step(hi,hi,500,True)
        glitch = step(hi,hi,500)
        step(lo,lo,500)
        fresh = step(hi,hi,500)
        results.append(dict(r_ohm=r,c_nF=c,high_A=up_a,high_B=up_b,low=down,
                            loss_us=duration,lane=lane,before=before,during=during,
                            returned=returned,glitch=glitch,fresh=fresh))
    return results
