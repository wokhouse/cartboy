/* ATtiny1616 VQFN20 review. Assumes a verified 20 MHz oscillator selection,
 * /2 prescale, qualified always-active brownout detection and unlocked WDT.
 * Never provision CLEAN here. No target I/O has been exercised. */
#include <avr/io.h>
#include <avr/eeprom.h>
#include <avr/wdt.h>
#include "guard.h"
static uint8_t EEMEM risk;
static uint16_t slot;
enum { PERIOD=781, LATE=64 };
static uint16_t age(void){return (uint16_t)(TCA0.SINGLE.CNT-slot);}
static void output(uint8_t c){
    PORTB.OUT=(c==ISO_EN)?PIN2_bm:((c==FEED_EN)?PIN3_bm:0);
}
static bool test_active;
static void probe(bool active){
    test_active=active;
    if(active){PORTA.OUTSET=PIN2_bm;PORTA.DIRSET=PIN2_bm;}
    else {PORTA.DIRCLR=PIN2_bm;PORTA.OUTCLR=PIN2_bm;}
}
static void reset_lut(void){
    /* PA4 fallback GPIO: inverted zero = physical high = sink EN.
     * Disable the block before editing an enable-protected register. */
    CCL.CTRLA=0;
    CCL.LUT0CTRLA=0;
    CCL.LUT1CTRLA=0;
}
static bool released(void){
    /* INVEN applies to input too. Read the actual pin (synchronized). */
    return !!(PORTA.IN&PIN4_bm);
}
static void kick(void){
    /* Disabled at reset/abandonment. No interrupt, peripheral event source
     * or CCL output other than LUT0 is enabled. No software path to K. */
    CCL.SEQCTRL0=CCL_SEQSEL_JK_gc;
    CCL.LUT1CTRLB=CCL_INSEL0_AC0_gc|CCL_INSEL1_AC1_gc;
    CCL.LUT1CTRLC=CCL_INSEL2_AC2_gc;
    CCL.TRUTH1=ODD_TRUTH;
    CCL.LUT0CTRLB=CCL_INSEL0_EVENT0_gc|CCL_INSEL1_LINK_gc;
    CCL.LUT0CTRLC=0;CCL.TRUTH0=EVEN_TRUTH;
    CCL.LUT1CTRLA=CCL_ENABLE_bm;
    CCL.LUT0CTRLA=CCL_ENABLE_bm|CCL_OUTEN_bm;
    CCL.CTRLA=CCL_ENABLE_bm;
    __builtin_avr_delay_cycles(16);
    EVSYS.ASYNCSTROBE=1;
}
static bool record(uint8_t mark){
    /* All callers have both supply commands off. Rebase the idle schedule
     * only after read-back, never while a supply is enabled. */
    eeprom_update_byte(&risk,mark);eeprom_busy_wait();
    bool ok=eeprom_read_byte(&risk)==mark;slot=TCA0.SINGLE.CNT;return ok;
}
static uint16_t scaled_pair(ADC_t *a,uint8_t mux,uint16_t ref){
    a->MUXPOS=mux;
    for(uint8_t i=0;i<2;i++){
        a->INTFLAGS=ADC_RESRDY_bm;a->COMMAND=ADC_STCONV_bm;
        while(!(a->INTFLAGS&ADC_RESRDY_bm)){}
    }
    return (uint32_t)a->RES*ref/1024u;
}
static uint16_t mv(uint8_t i){return scaled_pair(&ADC0,i,2500);}
static Inputs again(void){
    Inputs s={0};
    s.ce=mv(3)>600;s.game=mv(9)>500;s.pulse=mv(10)>800;s.gate=mv(11)>800;
    s.arm=scaled_pair(&ADC1,6,1500)>900;
    s.cc[0]=mv(7);s.cc[1]=mv(8);s.bus=mv(6);s.ts=mv(5);
    if(test_active){
        /* Do not touch DAC/AC references. Only switch ADC0 while idle. Discard
         * first result per channel, and after switching back to INTREF. */
        uint8_t prev=ADC0.CTRLC;
        ADC0.CTRLC=ADC_REFSEL_VDDREF_gc|ADC_SAMPCAP_bm|ADC_PRESC_DIV16_gc;
        s.fraction=scaled_pair(&ADC0,5,1024);
        s.pin=scaled_pair(&ADC0,2,1024);
        ADC0.CTRLC=prev;
        (void)mv(5);
    }else{
        s.pin=mv(2);
    }
    uint8_t a=AC0.STATUS,b=AC1.STATUS,c=AC2.STATUS;
    /* An AC edge is additional evidence, not the active veto mechanism. */
    s.trip=!!((a|b|c)&AC_CMP_bm);
    if(a&AC_CMP_bm)AC0.STATUS=AC_CMP_bm;
    if(b&AC_CMP_bm)AC1.STATUS=AC_CMP_bm;
    if(c&AC_CMP_bm)AC2.STATUS=AC_CMP_bm;
    if(((a&AC_STATE_bm)&&s.cc[1]<90)||((b&AC_STATE_bm)&&s.cc[0]<90)||
       ((c&AC_STATE_bm)&&s.bus<90))s.trip=true;
    s.valid=age()<PERIOD-LATE;
    return s;
}
int main(void){
    output(0);PORTB.DIRSET=PIN2_bm|PIN3_bm;
    PORTA.OUTCLR=PIN4_bm;PORTA.PIN4CTRL=PORT_INVEN_bm;PORTA.DIRSET=PIN4_bm;
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB,CLKCTRL_PDIV_2X_gc|CLKCTRL_PEN_bm);
    _PROTECTED_WRITE(WDT.CTRLA,WDT_PERIOD_32CLK_gc);
    Guard g;boot(&g,eeprom_read_byte(&risk));
    PORTA.PIN2CTRL=PORTA.PIN3CTRL=PORTA.PIN5CTRL=PORTA.PIN6CTRL=PORTA.PIN7CTRL=PORT_ISC_INPUT_DISABLE_gc;
    PORTB.PIN0CTRL=PORTB.PIN1CTRL=PORTB.PIN4CTRL=PORTB.PIN5CTRL=PORT_ISC_INPUT_DISABLE_gc;
    PORTC.PIN0CTRL=PORT_ISC_INPUT_DISABLE_gc;
    EVSYS.ASYNCCH0=0;EVSYS.ASYNCUSER2=EVSYS_ASYNCUSER2_ASYNCCH0_gc;
    VREF.CTRLA=VREF_ADC0REFSEL_2V5_gc|VREF_DAC0REFSEL_0V55_gc;
    VREF.CTRLC=VREF_ADC1REFSEL_1V5_gc|VREF_DAC1REFSEL_0V55_gc;
    VREF.CTRLD=VREF_DAC2REFSEL_0V55_gc;
    DAC0.DATA=DAC1.DATA=DAC2.DATA=48;
    DAC0.CTRLA=DAC1.CTRLA=DAC2.CTRLA=DAC_ENABLE_bm;
    AC0.MUXCTRLA=AC_MUXPOS_PIN1_gc|AC_MUXNEG_DAC_gc; /* PB5 CC2 */
    AC1.MUXCTRLA=AC_MUXPOS_PIN0_gc|AC_MUXNEG_DAC_gc; /* PA7 CC1 */
    AC2.MUXCTRLA=AC_MUXPOS_PIN0_gc|AC_MUXNEG_DAC_gc; /* PA6 bus */
    AC0.CTRLA=AC1.CTRLA=AC2.CTRLA=AC_ENABLE_bm|AC_INTMODE_BOTHEDGE_gc;
    ADC0.CTRLC=ADC1.CTRLC=ADC_REFSEL_INTREF_gc|ADC_PRESC_DIV16_gc;
    ADC0.SAMPCTRL=ADC1.SAMPCTRL=31;ADC0.CTRLA=ADC1.CTRLA=ADC_ENABLE_bm;
    /* Free-running, not a collapsible overflow bit. CLK_PER/64, no ISR. */
    TCA0.SINGLE.PER=65535;
    TCA0.SINGLE.CTRLA=TCA_SINGLE_CLKSEL_DIV64_gc|TCA_SINGLE_ENABLE_bm;
    slot=TCA0.SINGLE.CNT;
    for(;;){
        while(age()<PERIOD){}
        slot+=PERIOD;
        if(age()>LATE)cancel(&g,true);
        else update(&g,again());
        if(age()>=PERIOD)cancel(&g,true);
        wdt_reset();
    }
}