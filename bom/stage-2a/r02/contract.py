"""Finite policy examples, not device models, electronics or controller code.
Events assert physical predicates, e.g. 'clear' already excludes a bypassed cover.
'end' includes off-current, decay and absence of any concurrent fault. No time scale.
"""
from dataclasses import dataclass
from itertools import product


@dataclass
class Policy:
    bug: str = ''
    state: str = 'locked'
    clean: bool = True
    empty: bool = False
    idle: bool = False
    contact: bool = False
    grant: bool = False
    service_released: bool = False
    room: bool = True
    demand: str = 'off'
    valid: bool = True

    def stop(self, state):
        self.state = state
        self.clean = state != 'service'
        self.idle = False
        self.service_released = False

    def event(self, e):
        active = self.state in ('charge','draw','preheat','pending','bias')
        if e == 'boot':
            self.stop('locked' if self.clean or self.bug=='forget' else 'service')
            self.empty = self.grant = self.contact = False
            self.valid = self.room = True
        elif e in ('severe','unknown','short','sense-lost','interrupted','miss','fault+end','fault+service'):
            self.stop('service')
        elif self.state == 'service':
            if e=='service-release': self.service_released = True
            if e=='service-at-rest' and self.service_released or e=='remote' and self.bug=='remote':
                self.stop('locked')
            if e=='retry' and self.bug=='retry': self.state='draw'
        elif self.state in ('hard-stop','stopping'):
            if e in ('cable','dead','partial','weld','lost-cc','double-rp'):
                self.empty=self.grant=False
            if e=='timed-off' and self.state=='hard-stop' or e=='decayed' and self.state=='stopping':
                self.stop('locked')
            if e=='room':
                self.room=True
                if self.bug=='restore' and self.state=='stopping': self.state='draw'
        elif e in ('cable','dead','partial','weld','lost-cc','double-rp'):
            self.empty=False
            self.grant=False
            if not (e=='lost-cc' and self.bug=='cc' and self.state=='charge'):
                self.stop('locked' if not active else 'stopping')
        elif e=='clear': self.empty=True
        elif e=='idle' and not active: self.idle=True
        elif e=='contact': self.contact=True
        elif e in ('bad-contact','no-room','invalid','wrong-level','thermal','reset-veto'):
            if e=='bad-contact': self.contact=False
            if e=='no-room': self.room=False
            if e=='invalid': self.valid=False
            if e in ('wrong-level','thermal'): self.stop('service')
            elif not (e=='bad-contact' and self.bug=='contact'):
                self.stop('stopping' if active else 'locked')
        elif e=='room': self.room=True
        elif e=='unlock' and self.state=='locked' and self.empty and self.idle:
            self.state='unlocked'; self.idle=False
        elif e=='arm' and self.state=='unlocked' and self.idle and self.contact and self.room and self.valid:
            self.state='armed'
        elif e=='grant' and not self.empty and self.state=='locked': self.grant=True
        elif e=='fresh-charge' and self.grant and not self.empty and self.state=='locked':
            self.clean=False; self.state='bias'
        elif e=='both-temperature-proofs' and self.state=='bias' and self.grant:
            self.state='charge'
        elif e=='timeout':
            if active and self.bug!='timeout': self.stop('hard-stop')
        elif e=='end' and self.state in ('draw','preheat','charge'):
            self.stop('locked' if self.state=='charge' else 'unlocked')
        elif e in ('link-loss','cancel') and self.state=='preheat': self.stop('stopping')
        elif e in ('draw','preheat'):
            if self.state in ('draw','preheat') and e!=self.state:
                self.state=e if self.bug=='transfer' else 'stopping'
            elif self.state=='armed' and (self.contact or self.bug=='contact') and self.empty and self.room and self.valid:
                self.clean=False; self.state=e
        elif e=='stuck-one' and self.bug=='arm' and self.state=='armed': self.state='draw'
        elif e=='dirty' and self.state=='armed': self.state='pending'; self.clean=False
        elif e in ('held','retry','stuck-one','remote','service-at-rest','service-release','pg-high','watch-low','mcu-stall','release','late-bias','fresh-charge','both-temperature-proofs','decayed','timed-off','unlock','arm','end','grant','link-loss','cancel','idle'): pass
        else: raise ValueError(e)
        # No grant survives a stop lacking independent off confirmation.
        if self.state in ('hard-stop','stopping'): self.clean=False
        self.demand={'draw':'01','preheat':'00'}.get(self.state,'off')
        return self.state


def exercise(bug=''):
    arm='clear contact idle unlock idle arm '
    charge='cable grant fresh-charge both-temperature-proofs '
    tests=[('unused credit',arm,'armed'),('false gate',arm+'stuck-one','armed'),
           ('loss after arm',arm+'bad-contact contact draw','locked'),
           ('invalid 10',arm+'invalid draw','locked'),('valid charge',charge,'charge'),
           ('TS late','cable grant fresh-charge late-bias','bias'),
           ('early enable','cable fresh-charge both-temperature-proofs','locked'),
           ('two Rp','double-rp fresh-charge both-temperature-proofs','locked'),
           ('source cut',charge+'lost-cc','stopping'),
           ('source bounce',charge+'lost-cc decayed grant held','locked'),
           ('clean recovery',charge+'end boot '+charge,'charge'),
           ('dirty before use',arm+'dirty boot','service'),
           ('torn end',arm+'draw interrupted boot','service'),
           ('bounce before decay',arm+'draw dead cable clear boot','service'),
           ('hard expiry interrupted',arm+'preheat timeout cable boot','service'),
           ('severe dominates end',arm+'draw fault+end boot','service'),
           ('severe dominates service','short service-release fault+service boot','service'),
           ('denied remote','severe remote','service'),('service held','severe boot service-at-rest','service'),
           ('local clear','severe boot service-release service-at-rest','locked'),
           ('no idle after unlock','clear contact idle unlock arm draw','unlocked'),
           ('held pressure',arm+'draw end held arm draw','unlocked'),
           ('new edge',arm+'draw end idle arm draw','draw'),
           ('room restore',arm+'draw no-room room','stopping'),
           ('room no new grant',arm+'draw no-room room decayed draw','locked'),
           ('loss and new session',arm+'draw no-room room decayed '+arm+'draw','draw'),
           ('preheat cancel',arm+'preheat cancel','stopping'),
           ('preheat link',arm+'preheat link-loss','stopping'),
           ('ordinary peer absent',arm+'draw link-loss','draw'),
           ('no retry',arm+'draw short retry','service')]
    for mode,other in [('draw','preheat'),('preheat','draw')]:
        ready=arm+mode+' '
        tests.extend([(mode,ready,mode),(mode+' transfer',ready+other,'stopping'),
                      (mode+' stalled clock input',ready+'mcu-stall watch-low timeout','hard-stop'),
                      (mode+' expiry',ready+'timeout timed-off held '+mode,'locked'),
                      (mode+' expiry with collapse',ready+'timeout boot','service'),
                      (mode+' wrong with PG',ready+'pg-high wrong-level','service')])
        for s in ('dead','partial','weld','cable'):
            tests.extend([(mode+' '+s,ready+s+' decayed clear held '+mode,'locked'),
                          ('block '+mode+' '+s,arm+s+' '+mode,'locked')])
    for start in (charge,arm+'draw ',arm+'preheat '):
        for fail in ('thermal','short','sense-lost','miss','unknown'):
            tests.append((start.split()[-1]+' '+fail,start+fail+' boot clear idle unlock arm draw','service'))
    result=[]
    for case,seq,expected in tests:
        p=Policy(bug=bug)
        trace=[p.event(e) for e in seq.split()]
        result.append(dict(case=case,events=seq.strip(),expected=expected,observed=p.state,trace=' '.join(trace)))
    return result


def command_trials():
    # Ideal series permissions. A stuck request is applied to the actuator, not its observed status.
    trials=[]
    for path,event,stuck in product(('charge','draw','preheat'),('stop','return-held','off-fresh-edge-without-arm'),('neither','A','B')):
        a,b=int(stuck=='A'),int(stuck=='B')
        trials.append(dict(path=path,event=event,failed_high=stuck,healthy_before='11',required_after=f'{a}{b}',
                           meaning='feed/CE-pull' if path=='charge' else 'feed/buck-enable',
                           simultaneous=bool(a and b),actual_current='UNKNOWN'))
    return trials
