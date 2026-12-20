/* Standalone prototype. This unit is independent of the clock, hardware and NVM driver.
 * One completed scan every 5 ms, synthetic inert-load calibration only. */
#include <stdint.h>
#include "controller.h"

enum mode { LOCKED, REST, IDLE, READY_PRE, READY_DRAW, START_PRE, RUN_DRAW, RUN_PRE, CHARGE, SERVICE };
enum index { PACK, CC1, CC2, BUS, TEMP, SHUNT, LEAD, GATE, BUTTON, VALID };
enum key { NONE, NEXT, DOUBLE, LONG };
static struct state {
    unsigned mode, level, age, rest, quiet, usb_age, mark, warning, drain, stopped;
    unsigned ignore, down, gap, taps, delivered, previous;
} s;

static unsigned first = KILL, last = KILL;
void restart(unsigned blocked) {
    first = last = KILL;
    s=(struct state){.mode=blocked?SERVICE:LOCKED,.mark=!!blocked,.ignore=1};
}
unsigned retained(void) {return s.mark;}
void late(void) {s.mode=SERVICE; s.mark=1;}
static unsigned button(unsigned pressed) {
    if(s.ignore) {
        s.taps=s.down=s.gap=0;
        if(!pressed)s.ignore=0;
        return NONE;
    }
    if(pressed) {
        if(s.down<1000)s.down++;
        return NONE;
    }
    if(s.down) {
        unsigned d=s.down;
        s.down=0;
        if(d>=160) {s.taps=s.gap=0;return LONG;}
        if(d>=6) {
            if(s.taps && s.gap>=4 && s.gap<60) {s.taps=s.gap=0;return DOUBLE;}
            s.taps=1;s.gap=0;
        }
    }
    if(s.taps && ++s.gap>=60) {s.taps=0;return NEXT;}
    return NONE;
}
static unsigned between(unsigned x, unsigned a,unsigned b){return x>=a && x<=b;}
static unsigned profile(void) {
    if(s.mode==READY_PRE || s.mode==START_PRE || s.mode==RUN_PRE) return 0;
    return s.level;
}
static unsigned pattern(void) {
    const unsigned level=profile();
    const unsigned pins[3]={A|B,A,0};
    const unsigned lamp[3]={GREEN,BLUE,RED};
    unsigned bits=pins[level];
    if(s.mode==SERVICE) return KILL|RED|BLUE|bits;
    if(s.mode==CHARGE) {
        unsigned y=(s.usb_age>=20?ARM:0)|(s.usb_age>=22?FEED:0)|(s.usb_age>=27?CE:0);
        return bits|KILL|y|(y&CE?BLUE:RED);
    }
    if(s.mode==LOCKED || s.mode==REST || s.mode==READY_PRE) bits|=KILL;
    if(s.mode==START_PRE || s.mode==RUN_PRE) bits|=PRE;
    if(s.mode==RUN_PRE || s.mode==RUN_DRAW) bits|=WANT;
    if(s.warning) {s.warning--;bits|=RED|GREEN;}
    else if(s.mode==LOCKED) bits|=RED;
    else if(s.mode==RUN_PRE) bits|=RED|GREEN|BLUE;
    else bits|=lamp[level];
    return bits;
}
static unsigned stop(unsigned mode){
    s.mode=mode;s.age=0;s.ignore=1;s.rest=0;
    s.drain=32; s.delivered=0; s.taps=s.gap=s.down=0;
    return pattern();
}
static unsigned good_output(const uint16_t *x){
    const int target[3]={2779,3179,3578};
    int delta=2*(int)x[LEAD]-(int)x[SHUNT]-target[profile()];
    return delta>=-148 && delta<=148 && between(x[SHUNT],30,93);
}
static unsigned elevated(unsigned x){return between(x,940,1320)||between(x,1727,2355);}
static unsigned cable(const uint16_t *x) {
    unsigned ok=((elevated(x[CC1]) && x[CC2]<60)||(elevated(x[CC2]) && x[CC1]<60)) &&
        between(x[BUS],2780,3100) && between(x[PACK],1450,2470);
    if(s.mode!=CHARGE){
        if(s.mode!=LOCKED || s.drain || s.mark || s.stopped || !ok) {
            if(s.mode!=LOCKED)return stop(LOCKED);
            return pattern();
        }
        s.mode=CHARGE;s.usb_age=0;
    }
    if(!ok || x[GATE] || x[BUTTON] || (s.usb_age<22 && !between(x[TEMP],263,323)) ||
       (s.usb_age>=26 && !between(x[TEMP],366,423))) {
        s.stopped=1;s.usb_age=0;return stop(LOCKED);
    }
    if(s.usb_age<1000) s.usb_age++;
    return pattern();
}
static unsigned decide(const uint16_t *x) {
    const unsigned starts[3]={2009,2127,2186};
    unsigned prior=s.previous; s.previous=x[GATE];
    for(unsigned i=0;i<7;i++) if(x[i]>=4095) late();
    if(x[VALID]!=1 || x[GATE]>1 || x[BUTTON]>1)late();
    if(s.mode==SERVICE)return pattern();
    if(s.drain) s.drain--;
    if(!s.drain && s.mode!=RUN_DRAW && s.mode!=RUN_PRE){
        if(x[LEAD]>55 || x[SHUNT]>20){late();return pattern();}
        s.mark=0;
    }
    if(x[BUS]>=60 || x[CC1]>=60 || x[CC2]>=60){
        s.quiet=0;s.ignore=1;
        return cable(x);
    }
    if(s.mode==CHARGE) {s.stopped=1;s.usb_age=0;return stop(LOCKED);}
    if(s.quiet<260)s.quiet++;
    if(s.quiet>=260)s.stopped=0;
    unsigned g=x[GATE], p=x[BUTTON], k=NONE;
    if(s.mode==RUN_DRAW || s.mode==RUN_PRE){
        if(p || g!=(s.mode==RUN_DRAW))return stop(REST);
        if(!between(x[PACK],profile()==2?2050:1890,2488) || !between(x[TEMP],263,323))return stop(LOCKED);
        if(!good_output(x)){late();return pattern();}
        if(++s.age>=(s.mode==RUN_DRAW?200u:100u))return stop(REST);
        return pattern();
    }
    if(s.mode==READY_PRE || s.mode==START_PRE || s.mode==READY_DRAW){
        if(g!=(s.mode==READY_DRAW)||p||!between(x[PACK],starts[profile()],2488)||!between(x[TEMP],263,323))return stop(REST);
        if(s.mode==READY_PRE){
            if(!s.delivered){s.delivered=1;return (pattern() & ~KILL);}
            s.mode=START_PRE;return pattern();
        }
        s.mark=1;s.mode=s.mode==READY_DRAW?RUN_DRAW:RUN_PRE;s.age=0;return pattern();
    }
    if(g && s.mode!=IDLE){s.ignore=1;s.rest=0;return pattern();}
    k=button(p);
    if(s.mode==LOCKED){
        if(k==LONG && s.quiet>=260 && !s.drain && !s.mark)return stop(REST);
        return pattern();
    }
    if(k==LONG)return stop(LOCKED);
    if(s.mode==REST){
        if(p || s.taps)s.rest=0;
        else if(++s.rest>=260)s.mode=IDLE;
        return pattern();
    }
    if(k==NEXT && !g){s.level=(s.level+1)%3;return stop(REST);}
    if(g && (p || s.taps || prior || k!=NONE))return stop(REST);
    if(g || k==DOUBLE){
        unsigned idx=g?s.level:0;
        if(!between(x[PACK],starts[idx],2488)||!between(x[TEMP],263,323)){
            s.warning=60;return stop(REST);
        }
        if(!g)return stop(READY_PRE);
        s.mode=READY_DRAW;
    }
    return pattern();
}

unsigned step(const uint16_t *x) {
    const unsigned next = decide(x);
    /* The inhibit acts first, before request, selector or mode changes.
     * A falling arm clears the two charge grants before clock withdrawal. */
    first = last | (next & KILL);
    if (!(next & ARM)) first &= ~ARM;
    last = next;
    return next;
}

unsigned writes(unsigned phase) {
    if (phase == 0) return first;
    return phase == 1 ? last : KILL;
}
