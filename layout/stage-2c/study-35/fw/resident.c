/* CH32X035G8R6, application-side review object. No clocks, setup or programming. */
#include "resident.h"
/* Supplied by reviewed board support code before any hardware trial.
 * Configure PB6 low before ARM, drop CE_GATE first on exit. PB9 stays low
 * throughout this mode, PB12 enables U117 before the settled measurements. */
extern void drive_arm_pa12_pc14_pin4(bool);
extern void drive_pb6_pin21(bool);
extern void hold_pb9_pin24_low(void);
extern void sample_pb12_pin27(bool);
void charge_tick(Resident *state,Request mv){
    hold_pb9_pin24_low();
    Lines v=resident(state,mv);
    if(!v.ce) drive_pb6_pin21(false);
    drive_arm_pa12_pc14_pin4(v.arm);
    if(v.ce)drive_pb6_pin21(true);
    sample_pb12_pin27(mv.run);
}
