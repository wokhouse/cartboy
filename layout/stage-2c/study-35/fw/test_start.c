/* Host target for the old control and proposed code. No device I/O. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "guard.h"
#include "resident.h"
static Inputs s;
static bool bias, corrupt;
static unsigned cmd, starts;
static uint8_t mark;
static void output(uint8_t v){
    assert(v==0||v==FEED_EN);
    if(v){assert(mark==DIRTY&&!bias);starts++;}
    cmd=v;
}
static void probe(bool on){assert(!on||!cmd);bias=on;}
static bool record(uint8_t v){assert(!cmd);mark=v;return true;}
static void reset_lut(void){}
static bool released(void){return false;}
static void kick(void){assert(0);}
static Inputs again(void){
    Inputs t=s;
#ifdef RATIO_REVIEW
    if(corrupt)t.pin=0;
#endif
    return t;
}
int main(void){
    unsigned side,bus,ts,ratio,active,mode,expect;
    unsigned failures=0,count=0;
    while(scanf("%u%u%u%u%u%u%u",&side,&bus,&ts,&ratio,&active,&mode,&expect)==7){
        assert(side<2&&bus<400&&ts<=5300&&ratio<=1024&&active<=2000&&mode<=9);
        Guard g; Resident c={0};
        mark=CLEAN;cmd=starts=0;bias=false;corrupt=mode==3;
        boot(&g,mark);
        for(unsigned i=0;i<720;i++){
            unsigned sense=bias?ts:(cmd?active:0);
            bool fault=cmd&&i>=320;
            if(fault&&mode==1)sense=390; /* Hot 3k, PA2 held high, misleading in-range reading. */
            if(fault&&mode==2)sense=420; /* Cold bias masked, PA2 held low. */
            Request r={.run=true,.request=i>=10,.bus=bus,.ts=sense};
            r.cc[side]=850;
            if(mode==6&&bias)r.ts=0;
            Lines z=resident(&c,r);
            if(mode==6)assert(!z.ce);
            s=(Inputs){.valid=true,.arm=z.arm,.ce=z.ce,.ts=sense,.bus=bus};
            s.cc[side]=850;
#ifdef RATIO_REVIEW
            s.pin=bias?1023:sense;
            s.fraction=bias?ratio:0;
            if(fault&&mode==1)s.pin=2497;
            if(fault&&mode==2)s.pin=0;
            if(mode==4&&bias)s.fraction=0;
            if(mode==5&&bias)s.pin=700;
            if(mode==7&&bias)s.ts=80;
            if(mode==8&&bias)s.fraction=1023;
            if(mode==9&&fault)s.pin+=120;
#endif
            update(&g,s);
            assert(cmd!=ISO_EN && !(bias&&cmd));
        }
        unsigned outcome=!starts?0:(cmd==FEED_EN&&starts==1&&!g.lock?1:(g.lock&&starts==1&&!cmd?2:3));
        count++;
        if(outcome!=expect){if(failures++<3)printf("CC%u bus=%u test=%u ratio=%u active=%u mode=%u expected=%u got=%u\n",side+1,bus,ts,ratio,active,mode,expect,outcome);}
    }
    assert(feof(stdin)&&count);
    printf("sequences=%u mismatches=%u\n",count,failures);
    return failures?1:0;
}
