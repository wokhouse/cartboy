/* vape-14: normal-use host replay, not a flash image or a safety timer.
 * tick = one completed 5 ms scan, not an interrupt. Scan indices are NOT pin
 * numbers. Return mask bit (n-1) = request at physical U3 lead n. Select first,
 * pulse last. Boot is called after logic supply is valid. Leave time for the
 * U17 inputs to settle.
 */
#include <stdint.h>
#define PIN(n) (UINT32_C(1) << ((n) - 1))
enum {
  RED = PIN(12),
  GREEN = PIN(18),
  BLUE = PIN(19),
  CE = PIN(21),
  B = PIN(22),
  A = PIN(23),
  PULSE = PIN(24),
  SAMPLE = PIN(27)
};
enum { PACK, CC1, CC2, BUS, TS, DRAW, KEY, PG, STAT1, STAT2, VALID };
enum { IDLE, PREP_DRAW, PREP_LOW, RUN_DRAW, RUN_LOW };
enum { NONE, SINGLE, DOUBLE, LONG };
static const uint32_t selection[] = {A | B, A, 0};
static const uint32_t color[] = {GREEN, BLUE, RED};
static struct control {
  unsigned lock, level, mode, quiet, held, gap, pause, discard, age, attach;
  uint32_t bits;
} s;

uint32_t boot(void) {
  s = (struct control){.lock = 1, .discard = 1};
  return SAMPLE;
}
static unsigned inside(unsigned n, unsigned lo, unsigned hi) {
  return n >= lo && n <= hi;
}
static unsigned elevated(unsigned n) {
  return inside(n, 950, 1320) || inside(n, 1730, 2350);
}
static void clear_key(void) {
  s.held = 0;
  s.gap = 0;
  s.discard = 1;
}
static unsigned key(unsigned pressed) {
  if (s.discard) {
    if (!pressed)
      s.discard = 0;
    return NONE;
  }
  if (pressed) {
    if (s.held < 320)
      ++s.held;
    return NONE;
  }
  if (s.held) {
    unsigned d = s.held;
    s.held = 0;
    if (d >= 160) {
      s.gap = 0;
      return LONG;
    }
    if (d >= 6 && d <= 60) {
      if (s.gap >= 4 && s.gap < 60) {
        s.gap = 0;
        return DOUBLE;
      }
      s.gap = 1;
      return NONE;
    }
    s.gap = 0;
    return NONE;
  }
  if (s.gap && ++s.gap >= 60) {
    s.gap = 0;
    return SINGLE;
  }
  return NONE;
}
static uint32_t stop(unsigned lock) {
  s.lock = lock;
  s.mode = IDLE;
  s.age = 0;
  s.pause = 20;
  s.attach = 0;
  clear_key();
  /* Retain both selector pins across the falling edge. */
  return SAMPLE | s.bits | (lock ? RED : 0);
}
static uint32_t cable(const uint16_t x[]) {
  s.quiet = 0;
  if (!s.lock || s.mode != IDLE)
    return stop(1);
  clear_key();
  unsigned ok = ((elevated(x[CC1]) && x[CC2] < 60) ||
                 (elevated(x[CC2]) && x[CC1] < 60)) &&
                inside(x[BUS], 280, 321) && inside(x[PACK], 865, 1325) &&
                inside(x[TS], 300, 555) && x[STAT1] && !x[DRAW] && !x[KEY];
  if (!ok)
    s.attach = 0;
  else if (s.attach < 20)
    ++s.attach;
  if (s.attach < 20)
    return SAMPLE | RED;
  /* STAT1,2 = high,low means charging. High,high alone cannot identify a full
   * cell. */
  return SAMPLE | CE | (x[STAT2] ? BLUE : GREEN);
}
uint32_t tick(const uint16_t x[]) {
  if (x[VALID] != 1) {
    s.quiet = 0;
    return stop(1);
  }
  for (unsigned i = 0; i < VALID; i++)
    if (x[i] > (i < DRAW ? 4094 : 1)) {
      s.quiet = 0;
      return stop(1);
    }
  if (x[BUS] >= 60 || x[CC1] >= 60 || x[CC2] >= 60)
    return cable(x);
  s.attach = 0;
  if (s.quiet < 20)
    ++s.quiet;
  if (s.mode != IDLE) {
    unsigned draw = (s.mode == PREP_DRAW || s.mode == RUN_DRAW);
    unsigned target = draw ? s.level : 0;
    if (x[KEY] || x[DRAW] != draw)
      return stop(0);
    if (!inside(x[PACK], target == 2 ? 1080 : 1030, 1325))
      return stop(1);
    if (s.age >= 2 && !x[PG])
      return stop(1);
    if (s.age >= (draw ? 200u : 100u))
      return stop(0);
    s.mode = draw ? RUN_DRAW : RUN_LOW;
    ++s.age;
    return SAMPLE | s.bits | PULSE | (draw ? color[target] : (RED | GREEN));
  }
  if (s.pause || s.quiet < 20) {
    if (x[DRAW] || x[KEY])
      s.pause = 20;
    else if (s.pause)
      --s.pause;
    clear_key();
    return SAMPLE | (s.lock ? RED : 0);
  }
  if (x[DRAW] && (s.lock || x[KEY] || s.discard || s.held || s.gap))
    return stop(s.lock);
  unsigned action = key(x[KEY]);
  if (action == LONG)
    return stop(!s.lock);
  if (s.lock)
    return SAMPLE | RED;
  if (action == SINGLE) {
    s.level = (s.level + 1) % 3;
    return stop(0);
  }
  if (x[DRAW] || action == DOUBLE) {
    unsigned target = x[DRAW] ? s.level : 0;
    if (!inside(x[PACK], target == 2 ? 1130 : 1080, 1325))
      return stop(1);
    s.bits = selection[target];
    s.mode = x[DRAW] ? PREP_DRAW : PREP_LOW;
    return SAMPLE | s.bits | color[target];
  }
  return SAMPLE | color[s.level];
}
