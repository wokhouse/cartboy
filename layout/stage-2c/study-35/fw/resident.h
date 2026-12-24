/* U103 charge-only lease client; no heater authority, no boot grant.
 * Called every nominal 5 ms after sampling via U117. No GPIO assumptions
 * about a dead resident. Request is local app intent, NOT VBUS level. */
#ifndef RESIDENT_H
#define RESIDENT_H
#include <stdbool.h>
#include <stdint.h>
typedef struct {bool run,request; uint16_t cc[2],bus,ts;} Request;
typedef struct {bool ce,arm;} Lines;
typedef struct {bool low,active; uint8_t side;uint16_t age;} Resident;
/* Client plausibility gate, not a VG measurement. Compare raw same-reference
 * channels without assuming a precise D102 drop. U118 also measures VG ratios. */
static inline bool plausible(Request s){
    uint32_t v=100UL*s.ts;
    return s.bus>=190 && s.bus<=285 && v>=275UL*s.bus && v<=455UL*s.bus;
}
static inline Lines resident(Resident *c,Request s){
    unsigned side=0;
    if(s.bus>=190&&s.bus<=285)for(unsigned i=0;i<2;i++)
        if(s.cc[i]>=750&&s.cc[i]<=2100&&s.cc[1-i]<90)side=i+1;
    if(!s.run||!side||!s.request){
        *c=(Resident){.low=s.run&&side&&!s.request};return (Lines){0};
    }
    if(!c->active&&c->low){*c=(Resident){.active=true,.side=(uint8_t)side};}
    if(!c->active||c->side!=side)goto stop;
    unsigned t=c->age++;
    if(t<240){if(s.ts>80)goto stop;return (Lines){0};}
    if(t<246)return (Lines){.arm=true};
    if(t<258){if(t>249&&!plausible(s))goto stop;return (Lines){0};}
    if(t<264){if(!plausible(s))goto stop;return (Lines){.ce=true};}
    if(t>=270&&(s.ts<260||s.ts>580))goto stop;
    if(c->age==296)c->age=280;
    return (Lines){.ce=true,.arm=((t-264)&8)==0};
stop:
    *c=(Resident){0};return (Lines){0};
}
#endif