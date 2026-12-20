/* Desk-only control kernel. No GPIO, flash driver, charger driver or ISR.
 * Sample previous physical indications before changing either requested drive. */
#include <stdint.h>

enum mode { LOCKED, WAIT, IDLE, SELECT, DRAW, SERVICE };
enum action { NONE, UNLOCK, LOCK, CANCEL, LOW, MID, HIGH, PREHEAT };
enum { OFF = 0, ALLOW = 1, FIRE = 3 };
/* Reject implausible measurements; this is not cell overvoltage protection. */
enum { PACK_MAX = 2695 };

typedef struct {
    uint32_t mode, level, remaining, quiet, rest, severe, drives, mask;
} State;

typedef struct {
    uint32_t pack, cc1, cc2, bus, lead, shunt, gate, window_n;
    uint32_t healthy, severe, service, charging, action;
} Sample;

void boot(State *s, uint32_t record) {
    *s = (State){.mode = record ? SERVICE : LOCKED, .severe = !!record};
}

static void set_mode(State *s, uint32_t mode) {
    s->mode = mode;
    s->drives = mode == DRAW ? FIRE : (mode == IDLE || mode == SELECT ? ALLOW : OFF);
    if (mode != DRAW) s->remaining = 0;
}

/* Twelve-bit samples. These are study thresholds, not a target ADC calibration. */
static const uint32_t start[3] = {2241, 2309, 2445};
static const uint32_t run[3] = {2063, 2063, 2127};
static const uint32_t mask[3] = {0, 1, 3}; /* bit 0 PB8, bit 1 PB7: sink or float only */
static const uint32_t lower[3] = {2459, 2911, 3364};
static const uint32_t upper[3] = {2731, 3233, 3736};

int level_matches(uint32_t level, uint32_t lead, uint32_t shunt) {
    if (level > 2 || lead >= 4095 || shunt >= 4095 || shunt < 26) return 0;
    int diff = 2 * (int)lead - (int)shunt;
    return diff >= (int)lower[level] && diff <= (int)upper[level];
}

static int bad_return(const State *s, const Sample *x) {
    if (x->window_n > 1 || x->lead >= 4095 || x->shunt >= 4095) return 1;
    if (s->mode != DRAW) return !x->window_n || x->lead > 25 || x->shunt > 25;
    /* A real release may already have cleared the latch before this sample. */
    if (!x->gate) return 0;
    return x->window_n || !level_matches(s->level,x->lead,x->shunt);
}

/* Logical drives, not GPIO levels. For the U11 version invert allow at PB12.
 * Always submit this state before the final one, with the old selector retained.
 * There must be time to propagate: software order is not electrical proof. */
uint32_t first_write(uint32_t prior, uint32_t next) {
    return prior == FIRE && next != FIRE ? 2u : next;
}

void step(State *s, const Sample *x) {
    unsigned rested = s->rest;
    s->rest = 0;
    unsigned cable = x->cc1 >= 60 || x->cc2 >= 60 || x->bus >= 300;
    unsigned invalid = x->pack > PACK_MAX || x->gate > 1 || x->healthy != 1;
    unsigned blocked = cable || x->charging || invalid || x->service;
    if (x->severe || s->level > 2 || s->mode > SERVICE ||
        ((s->mode != DRAW || !blocked) && bad_return(s,x))) s->severe = 1;
    if (cable || x->charging) s->quiet = 25;
    else if (s->quiet) {
        if (blocked || x->gate || x->action || x->severe) s->quiet = 25;
        else --s->quiet;
    }
    unsigned clean = !invalid && !s->quiet && !cable && !x->charging && !x->gate &&
                     !x->action && !x->severe && x->pack >= start[0] &&
                     x->window_n == 1 && x->lead <= 25 && x->shunt <= 25;
    s->rest = clean && !x->service;
    if (s->severe) {
        if (s->mode == SERVICE && clean && rested && x->service == 1 && s->level <= 2) {
            s->severe = 0;
            set_mode(s, LOCKED);
        } else set_mode(s, SERVICE);
        return;
    }
    if (blocked || s->quiet || x->action == LOCK) {
        set_mode(s, LOCKED);
    } else if (s->mode == LOCKED) {
        if (rested && !x->gate && x->action == UNLOCK && x->pack >= start[s->level])
            set_mode(s, WAIT);
    } else if (x->action == CANCEL) {
        set_mode(s, WAIT);
    } else if (s->mode == WAIT) {
        if (s->rest) set_mode(s, IDLE);
    } else if (s->mode == IDLE && !x->gate) {
        if (x->action >= LOW && x->action <= HIGH && x->pack >= start[x->action - LOW]) {
            s->level = x->action - LOW;
            s->mask = mask[s->level];
        }
    } else if (!x->gate || (s->mode == IDLE && x->action)) {
        set_mode(s, WAIT);
    } else if (x->pack < (s->mode == DRAW ? run : start)[s->level]) {
        set_mode(s, LOCKED);
    } else if (s->mode == IDLE) {
        set_mode(s, SELECT);
    } else if (s->mode == SELECT) {
        set_mode(s, DRAW);
        s->remaining = 299; /* the first of 300 requested samples is this one */
    } else if (s->remaining) {
        --s->remaining;
    } else set_mode(s, WAIT);
}

/* Separate charge requests: bit 0 TS probe, bit 1 input feed, bit 2 CE.
 * No automatic retry of a denied session; hardware overrides both commands.
 * Supply only settled, synchronous samples. A step is NOT a delay guarantee. */
typedef struct { uint32_t phase, previous, quiet; } Charge;
enum { DETACHED, CHECK_OFF, PROBE, OVERLAP, RELEASE_PROBE, CHARGING, BLOCKED };

uint32_t charge(Charge *c, const State *s, const Sample *x, uint32_t ts, uint32_t prime) {
    unsigned a = x->cc1, b = x->cc2;
    if (a > b) { unsigned swap = a; a = b; b = swap; }
    unsigned rest = !s->drives && !s->severe && !x->gate && !x->service &&
                    !x->severe && x->healthy == 1 && x->pack <= PACK_MAX &&
                    x->window_n == 1 && x->lead <= 25 && x->shunt <= 25;
    unsigned valid = x->bus >= 2950 && x->bus <= 3216 && a <= 147 && b >= 990 && b <= 2383;
    if (rest && b < 60 && x->bus < 300 && !x->action && !x->charging) {
        if (c->quiet < 25) ++c->quiet;
        if (c->quiet == 25) c->phase = DETACHED;
        else if (c->phase != DETACHED) c->phase = BLOCKED;
        return 0;
    }
    c->quiet = 0;
    if (!rest || !valid || s->mode != LOCKED || ts >= 4095) {
        if (c->phase != DETACHED) c->phase = BLOCKED;
        return 0;
    }
    switch (c->phase) {
    case DETACHED: c->phase = CHECK_OFF; return 0;
    case CHECK_OFF: c->phase = PROBE; return 1;
    case PROBE:
        if (ts < 290 || ts > 496) break;
        c->previous = ts; c->phase = OVERLAP; return 3;
    case OVERLAP:
        if (ts < c->previous + 100) break;
        c->previous = ts; c->phase = RELEASE_PROBE; return 2;
    case RELEASE_PROBE:
        if (c->previous < ts + 100) break;
        c->phase = CHARGING;
        /* fall through */
    case CHARGING:
        if (!prime && ts >= 310 && ts <= 580) return 6;
        break;
    default: break;
    }
    c->phase = BLOCKED;
    return 0;
}
