# 1k and 1l · both commands can return without a new grant

**bench review only.** this test extends the earlier `U31` check to a longer disagreement between the arm receivers. the 1h control uses the accepted trial-b circuit. neither current board has a connected heater path.

| after a normal draw and release | 1h | 1k and 1l |
|---|---|---|
| both `U31` outputs high, 6 ms partial low | `11` | `00` |
| both `U31` outputs high, 40 ms partial low | `11` | `11` |
| healthy `U31`, 40 ms partial low | `00` | `00` |
| only `U31.3` high, 40 ms partial low | `10` | `10` |
| only `U31.6` high, 40 ms partial low | `01` | `01` |

read each result as `STOP_A/STOP_B` on the next draw. `11` requests both stages. this is not a current measurement. the table uses 12 ms per timer on the current boards. 1h has no such timers.

1. reset the model. grant permission at idle. the first draw produces `11` and release produces `00`.
2. apply the listed stuck-high fault after release. hold `ARM` high at the run inputs `U20.13/U23.13`. apply low only at `U32.1/U33.1` on 1k and 1l. on 1h the equivalent renewal inputs are `U27.1/U28.1`. the mask is `0011` in this order.
3. restore high everywhere, omit `REARM` and model the next draw. the failing trace is `11 → 00 → 00 → 00 → 11`.

when both timers complete, `KEEP_A/B` clears the spent memories. both run inputs stayed high, so readiness survived. a healthy `U31` still checks the release guards. forcing both outputs high bypasses those checks. **this requires two conditions:** the output fault and the receiver disagreement. the test does not show that a single physical fault causes both.

[results](restart.csv) cover 720 cases per circuit. the current boards agree in all cases. both commands return in 27 cases per current board. each case requires both output faults and the observer-only mask for at least the longer modeled delay. equality assumes completion first and has no timing reserve. the counts do not estimate field probability. in all final samples `BOTH_DRAW` and `BOTH_OK` are high. neither signal reports the actual command pair at `TP11/TP12`.

[existing timing checks](../stage-1-l/electrical.md) still apply. the old 6 ms test remains valid. its result does not cover an interval long enough for both timers to finish. the design needs independent review of how each branch discards readiness when only the renewal inputs see a full interval.

## reproduce

run from this directory. the scripts use the [existing model](../stage-1-l/timed.py), not a second electrical simulation. the last command must reject the current boards with `both drives can reassert without rearm`.

```sh
set -e
sha256sum -c --strict SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-restart.XXXXXXXX")
python3 -B replay.py "$work/result.csv"
cmp restart.csv "$work/result.csv"
python3 -B reject.py "$work/result.csv"
```
