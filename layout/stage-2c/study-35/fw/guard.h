/* Private review 2c.35 study. Only U118 owns ISO, CHARGE_OK, PROBE and LUT0. */
#ifndef GUARD_H
#define GUARD_H
#include <stdint.h>
#include <stdbool.h>

enum { ISO_EN=1, FEED_EN=2, CLEAN=0x3c, DIRTY=0xa5,
       DRAW_TICKS=180, PRE_TICKS=85, ODD_TRUTH=0xfe, EVEN_TRUTH=0x22 };
typedef struct {
    uint16_t cc[2],ts,bus; /* measured mV, not attach or thermal permission bits */
    uint16_t fraction,pin; /* Driven: ADC0 AIN5 and AIN2 with VDD ref, in counts.
                              Floating: AIN2 in mV; fraction unused. */
    bool valid,ce,game,pulse,gate,arm,trip;
} Inputs;
typedef struct {
    uint16_t timer, quiet, seen;
    uint8_t edges,cmd,phase,source,lease,good;
    bool lock,arm,gate,draw,pre;
} Guard;
static void output(uint8_t);
static bool record(uint8_t);
static Inputs again(void);
static void probe(bool);
static void reset_lut(void);
static bool released(void);
static void kick(void);

static void boot(Guard *g,uint8_t mark){
    output(0); reset_lut(); probe(false);
    *g=(Guard){.lock=mark!=CLEAN};
}
static void cancel(Guard *g,bool severe){
    /* Never restore Q or assert a new J during cancellation or storage. */
    reset_lut(); output(0); probe(false);
    bool fault=g->lock||severe;
    if(!g->lock && severe) (void)record(DIRTY);
    if(g->cmd && !fault && !record(CLEAN)) fault=true;
    *g=(Guard){.lock=fault};
}
static uint8_t source(Inputs s){
    if(s.bus<190||s.bus>285||s.game||s.gate||s.pulse)return 0;
    for(uint8_t i=0;i<2;i++)
        if(s.cc[i]>=750&&s.cc[i]<=2100&&s.cc[1-i]<90)return i+1;
    return 0;
}
static bool attached(Inputs s){return s.bus>=90||s.cc[0]>=90||s.cc[1]>=90;}
static bool hotpath(Inputs s,bool pre){
    return !attached(s)&&s.arm&&s.pulse&&!s.ce&&(s.gate!=pre)&&released();
}
/* Provisional 10k/B3435 contract. Check pin drive and a separate absolute
 * conversion against the ratio. No inferred temperature from USB presence. */
static bool test_window(Inputs s){
    if(s.pin<1000 || s.pin>1023 || s.fraction<160 || s.fraction>229)return false;
    uint32_t mv=1024UL*s.ts;
    return mv>=3900UL*s.fraction && mv<=5450UL*s.fraction;
}
static bool running(Inputs s){
    /* R124 should carry negligible current with PA2 floating. Catch a pin
     * held high or low even if the common TS reading appears plausible. */
    return s.ts>=260 && s.ts<=580 && s.pin>=s.ts-55 && s.pin<=s.ts+55;
}
static void begin(Guard *g,uint8_t cmd){
    if(!record(DIRTY)){cancel(g,true);return;}
    Inputs s=again(); /* includes elapsed/edge faults after DIRTY readback */
    bool ok=cmd==ISO_EN ? hotpath(s,g->pre) :
        source(s)==g->source&&g->source&&s.ce&&s.arm&&test_window(s);
    if(!ok||!s.valid||s.trip){cancel(g,true);return;}
    /* Test bias must never deliberately overlap the charger current source. */
    probe(false);
    g->cmd=cmd;g->lease=40;g->arm=true;output(cmd);
}
static void handshake(Guard *g,Inputs s){
    uint8_t cable=source(s);
    if(!cable||g->edges||g->quiet|| (g->source&&g->source!=cable)){
        cancel(g,false);return;
    }
    g->source=cable;
    if(!g->phase){
        if(s.ce||s.ts>80){cancel(g,false);return;}
        if(s.arm){
            if(g->seen<200){cancel(g,false);return;}
            probe(true);g->phase=1;g->timer=50;
        }else if(g->seen<200)g->seen++;
        return;
    }
    if(!--g->timer){cancel(g,false);return;}
    if(g->phase==1){
        if(s.ce){cancel(g,false);return;}
        if(!s.arm)g->phase=2;
        return;
    }
    if(g->phase==2){
        if(s.arm){cancel(g,false);return;}
        if(!s.ce){
            if(test_window(s)){if(g->good<4)g->good++;}
            else g->good=0;
            return;
        }
        if(g->good<4||!test_window(s)){cancel(g,false);return;}
        g->phase=3;return;
    }
    if(!s.ce||!test_window(s)){cancel(g,false);return;}
    if(s.arm)begin(g,FEED_EN);
}
static void update(Guard *g,Inputs s){
    if(g->lock)return;
    if(!s.valid || (g->cmd==FEED_EN&&!running(s))){cancel(g,true);return;}
    if(s.trip){cancel(g,false);return;}
    if(g->cmd==ISO_EN){
        if(!hotpath(s,g->pre))cancel(g,false);
        else if(!--g->timer)cancel(g,true);
        return;
    }
    if(g->cmd==FEED_EN){
        if(!s.ce||source(s)!=g->source){cancel(g,false);return;}
        if(g->arm!=s.arm)g->lease=40;
        else if(!--g->lease){cancel(g,true);return;}
        g->arm=s.arm;return;
    }
    if(attached(s)){handshake(g,s);return;}
    if(g->source||g->phase||s.ce||(g->edges&&!released())){cancel(g,false);return;}
    if(g->quiet<20){
        if(s.arm||s.gate||s.pulse)cancel(g,false);
        else g->quiet++;
        return;
    }
    if(s.pulse){
        if(!s.arm||g->arm||!g->timer||(!g->draw&&g->edges!=2)||s.gate!=g->draw){cancel(g,false);return;}
        g->pre=!g->draw;g->timer=g->pre?PRE_TICKS:DRAW_TICKS;begin(g,ISO_EN);return;
    }
    if(s.arm&&!g->arm){
        if(s.gate||g->draw||g->edges>=2){cancel(g,false);return;}
        /* Single J strobe on the FIRST edge only. Supply remains isolated. */
        if(!g->edges)kick();
        g->edges++;g->timer=30;
    }
    if(s.gate&&!g->gate){
        if(g->edges!=1||s.arm){cancel(g,false);return;}
        g->draw=true;
    }
    if(g->draw&&!s.gate){cancel(g,false);return;}
    g->arm=s.arm;g->gate=s.gate;
    if(g->timer&&!--g->timer)cancel(g,false);
}
#endif