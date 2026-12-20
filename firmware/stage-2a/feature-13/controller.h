#pragma once
#include <stdint.h>
enum pins { KILL=1, WANT=2, PRE=4, ARM=8, FEED=16, CE=32, A=64, B=128,
            RED=256, GREEN=512, BLUE=1024 };
void restart(unsigned blocked);
void late(void);
unsigned retained(void);
unsigned step(const uint16_t *scan);
/* Logical pin frames, not register addresses. Apply phase 0 before phase 1. */
unsigned writes(unsigned phase);
