/* Host-only digital review. Flow and storage are the target implementation. */
#ifdef NDEBUG
#error Host assertions must be enabled.
#endif
#include <assert.h>
#include <stdio.h>
#include "guard.h"
#include "resident.h"
static Guard g;
static Inputs in,after;
static unsigned grant,writes,kicks,starts;
static uint8_t nv;
static bool latched,probe_on,bad_write,inject;
/* State equation for the programmed JK, not AC flags or scan logic. */
static void edge(bool event,int levels){
    bool k=(ODD_TRUTH>>levels)&1, j=(EVEN_TRUTH>>((k<<1)|event))&1;
    assert(k==(levels!=0));assert(j==(event&&!k));
    latched=(j&&!latched)||(!k&&latched);
}
static bool released(void){return latched;}
static void reset_lut(void){latched=false;}
static void kick(void){assert(!grant&&!latched);kicks++;edge(true,0);}
static void probe(bool on){assert(!on||!grant);probe_on=on;}
static void output(uint8_t c){
    assert(c!=3);if(c){assert(nv==DIRTY);assert(!probe_on);}
    if(c==ISO_EN)assert(latched);
    if(c==FEED_EN){assert(!latched);starts++;}grant=c;
}
static bool record(uint8_t n){assert(!grant);writes++;if(bad_write)return false;nv=n;return true;}
static Inputs again(void){if(inject)return after;return in;}
static unsigned tick(void){
    in.fraction=probe_on?180:0;in.pin=probe_on?1023:in.ts;
    update(&g,in);return grant;
}
static void repeat(int k,unsigned want){while(k-->0)assert(tick()==want);}
static void init(int n){bad_write=inject=false;nv=n;kicks=writes=starts=0;boot(&g,n);in=(Inputs){.valid=true};}
static void rest(void){in=(Inputs){.valid=true};repeat(26,0);}
static void ready(bool pre){in.arm=1;assert(!tick());in.arm=0;assert(!tick());if(pre){in.arm=1;assert(!tick());in.arm=0;assert(!tick());}else{in.gate=1;assert(!tick());}in.arm=in.pulse=1;}
static unsigned pair(bool bus){return 10u*(in.pulse&&!bus&&latched)+(grant==ISO_EN);}
static void heat(bool pre){
    for(int levels=1;levels<8;levels++){
        init(CLEAN);rest();ready(pre);assert(tick()==ISO_EN);assert(kicks==1);
        unsigned before=pair(false);edge(0,levels);unsigned during=pair(levels&4);edge(0,0);unsigned back=pair(false);
        assert(!tick());unsigned seen=pair(false);
        assert(before==11&&during==1&&back==1&&seen==0);
        if(levels==4)printf("%s BUCK_EN/ISO %02u %02u %02u %02u\n",pre?"preheat":"draw",before,during,back,seen);
        repeat(250,0);assert(kicks==1);rest();ready(pre);assert(tick()==ISO_EN);
        in.arm=0;assert(!tick());assert(!latched);in.arm=1;repeat(250,0);
        init(CLEAN);rest();ready(pre);edge(0,levels);edge(0,0);repeat(250,0);assert(kicks==1);
        init(CLEAN);rest();edge(true,levels);edge(false,0);assert(!latched&&!grant);
    }
    for(int i=0;i<10;i++){
        init(CLEAN);rest();ready(pre);assert(tick()==ISO_EN);
        switch(i){case 0:in.bus=234;break;case 1:in.cc[0]=230;break;case 2:in.cc[1]=820;break;
         case 3:in.valid=false;break;case 4:in.ce=true;break;case 5:in.arm=false;break;case 6:in.gate=pre;break;
         case 7:in.trip=true;break;case 8:in.pulse=false;break;default:boot(&g,nv);break;}
        assert(!tick());assert(!latched);in.valid=true;in.bus=0;in.cc[0]=in.cc[1]=0;in.arm=in.pulse=1;in.gate=!pre;in.ce=in.trip=0;repeat(250,0);
    }
    init(CLEAN);rest();ready(pre);repeat(pre?PRE_TICKS:DRAW_TICKS,ISO_EN);assert(!tick());assert(!latched&&g.lock&&nv!=CLEAN);
    init(CLEAN);rest();ready(pre);inject=true;after=in;after.bus=235;assert(!tick()&&!latched&&g.lock);
    init(CLEAN);rest();ready(pre);bad_write=true;assert(!tick()&&g.lock&&!latched);
    init(CLEAN);rest();ready(pre);assert(tick()==ISO_EN);bad_write=1;in.pulse=0;assert(!tick()&&g.lock&&nv==DIRTY);
}
static void plug(int side){in=(Inputs){.valid=true,.bus=235};in.cc[side]=850;}
static void arm_charge(void){
    repeat(205,0);in.arm=1;repeat(5,0);in.arm=0;repeat(5,0);assert(probe_on);
    in.ts=810;repeat(9,0);in.ce=true;repeat(4,0);in.arm=true;
}
static void charge(int side){
    init(CLEAN);plug(side);in.ts=400;repeat(200,0);in.ce=1;assert(!tick());in.ce=0;repeat(200,0);assert(starts==0);
    init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=400;assert(tick()==FEED_EN);in.ce=false;repeat(200,0);assert(starts==1);
    printf("CC%d CE_N forced low, CE_GATE withdrawn: renewals after 200 scans = %u\n",side+1,starts-1);
    for(int i=0;i<11;i++){
        init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=400;
        switch(i){case 0:in.game=1;break;case 1:in.cc[side]=370;break;case 2:in.bus=0;break;
         case 3:in.cc[1-side]=820;break;case 4:in.valid=false;break;case 5:in.ts=0;break;
         case 6:in.ts=1100;break;case 7:in.pulse=1;break;case 8:in.gate=1;break;case 9:in.ce=0;break;case 10:in.trip=1;break;}
        assert(!tick()&&!probe_on);plug(side);repeat(400,0);assert(starts==1);
    }
    for(int i=0;i<8;i++){
        init(CLEAN);plug(side);arm_charge();inject=true;after=in;
        switch(i){case 0:after.ts=0;break;case 1:after.ts=1500;break;case 2:after.game=1;break;case 3:after.ce=0;break;
        case 4:after.arm=0;break;case 5:after.valid=0;break;case 6:after.cc[side]=0;break;case 7:after.bus=0;break;}
        assert(!tick()&&starts==0&&g.lock&&!probe_on);
    }
    for(int v=0;v<2;v++){
        init(CLEAN);plug(side);repeat(201,0);in.arm=1;repeat(4,0);in.arm=0;repeat(5,0);in.ts=v?1300:0;repeat(15,0);in.ce=in.arm=true;repeat(205,0);assert(!starts);
        init(CLEAN);plug(side);in.cc[side]=v?370:0;repeat(300,0);in.arm=1;repeat(9,0);in.arm=0;repeat(9,0);in.ce=in.arm=true;repeat(210,0);
    }
    init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=395;repeat(39,FEED_EN);assert(!tick()&&g.lock);boot(&g,nv);assert(g.lock);
    init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=397;
    for(int i=0;i<1000;i++){if(i%9==0)in.arm=!in.arm;assert(tick()==FEED_EN);}
    in.ce=0;assert(!tick());plug(side);repeat(400,0);assert(starts==1);arm_charge();assert(tick()==FEED_EN&&starts==2);
}
static void both(int side){
    for(int shift=0;shift<6;shift++){
        Resident c={0};init(CLEAN);plug(side);repeat(shift,0);
        for(int i=0;i<720;i++){
            uint16_t ts=probe_on?810:(grant?390:0);
            Request r={.run=true,.request=i>=10,.bus=235,.ts=ts};r.cc[side]=850;
            Lines z=resident(&c,r);in.arm=z.arm;in.ce=z.ce;in.ts=ts;
            tick();if(i>360)assert(grant==FEED_EN);
        }
        assert(starts==1);
        Lines l=resident(&c,(Request){0});assert(!l.ce&&!l.arm);in.arm=in.ce=false;assert(!tick());
        for(int i=0;i<500;i++){
            Request req={.request=true,.run=true,.bus=235,.ts=0};req.cc[side]=850;
            Lines z=resident(&c,req);in.arm=z.arm;in.ce=z.ce;in.ts=0;assert(!tick());
        }
        assert(starts==1);
    }
}
static void legacy(void){
    init(CLEAN);repeat(20,0);ready(false);assert(tick()==ISO_EN);
    unsigned before=pair(false);edge(false,4);unsigned on=pair(true);edge(false,0);unsigned back=pair(false);
    in.trip=true;assert(!tick());assert(before==11&&on==1&&back==1&&pair(false)==0);
    init(CLEAN);plug(0);in.ts=400;repeat(200,0);in.ce=true;assert(!tick());in.ce=false;repeat(200,0);assert(starts==0);
    for(int i=0;i<16;i++){
        latched=i&1;edge(false,1+(i%7));assert(!latched);edge(false,0);assert(!latched);
    }
    for(int side=0;side<2;side++){
        init(CLEAN);plug(side);arm_charge();bad_write=true;assert(!tick()&&g.lock&&!grant&&!probe_on);
        init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);boot(&g,nv);repeat(450,0);assert(g.lock);
        init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=400;in.cc[side]=0;in.cc[1-side]=850;assert(!tick());
        init(CLEAN);plug(side);arm_charge();assert(tick()==FEED_EN);in.ts=390;in.valid=0;in.ce=false;assert(!tick()&&g.lock&&nv==DIRTY);
        init(CLEAN);plug(side);repeat(200,0);in.arm=1;repeat(2,0);in.arm=0;in.ts=812;repeat(5,0);in.ts=0;in.ce=true;repeat(5,0);in.arm=true;repeat(250,0);
        init(CLEAN);plug(side);repeat(200,0);in.arm=true;repeat(80,0);assert(!probe_on&&!starts);
        init(CLEAN);plug(side);in.game=true;in.arm=true;repeat(420,0);assert(!starts);
        init(CLEAN);plug(side);in.game=true;repeat(250,0);in.arm=true;repeat(10,0);in.arm=false;in.ts=810;repeat(9,0);in.ce=true;repeat(4,0);in.arm=true;repeat(200,0);
        init(CLEAN);in.arm=in.pulse=true;repeat(500,0);assert(kicks==0);
    }
}
int main(void){
    legacy();
    for(unsigned i=0;i<256;i++)if(i!=CLEAN){init(i);rest();ready(0);repeat(40,0);assert(g.lock);}
    for(int i=0;i<2;i++){heat(i);charge(i);both(i);}
    init(CLEAN);plug(0);repeat(1200,0);assert(!probe_on&&!starts); /* no resident */
    init(CLEAN);rest();in.valid=false;assert(!tick()&&g.lock&&nv!=CLEAN);boot(&g,nv);assert(g.lock);
    puts("guard and resident review: PASS; captured samples only, not a load test");
}