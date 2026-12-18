# 1m fails when only the two timer inputs see a full stop

**reject this board. do not order it.** this is a regression control. the bench list omits `J2 F1 Q2 Q3 U5 U6 U8 L2`. keep the battery and heater disconnected.

[physical pins](review/terminals.csv) · [model](timed.py) · [1k control](control/board-1k.json) · [changes](local.py) · [bench list](review/bench-population.csv)

`U31` checks the release guard on channel a and clears readiness on b. `U39` checks b and clears readiness on a. completion of both timers clears the old grant through `RETAIN_A/B`. [the first screen](review/restart.csv) has no restart in 2,160 cases without another grant. the three groups overlap.

[the wider screen](review/crossed.txt) exposed a regression. after one valid draw and release, both timer inputs saw a low for 40 ms. neither run input saw that low. this is mask `0011` in order `U20.13 U23.13 U32.1 U33.1`. each `1` identifies a receiver that saw low. the model returned both commands on the next draw after a new idle `REARM` edge. the 1k control returned neither with healthy gates. see [the traces](review/crossed.csv).

1m clears readiness and resets the release guards. a timer completion also grants fresh credit. the new edge can now restore readiness without agreement from the run inputs. [controls.py](controls.py) checks that the defect remains reproducible. `python3 -B controls.py --gate` must [reject this control](review/failed-gate.txt).

[two offline builds](review/replay.txt) produced identical decoded artwork and drill primitives. [the layout check](review/all.json) found no violations. [copper](review/copper.json) · [assembly process](review/process.json) · [arm cuts](review/arm-opens.txt) · [limits](review/limits.csv). these results do not establish physical interruption. no hardware test or order. the archive excludes the rejected board and fabrication files.

## reproduce in scratch

use the offline tools in [the build script](verify.sh). copy only the listed inputs before each build. extra files can change the native records. the last script checks the failure, not release readiness.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
cp --parents -- arm-copper.py audit.py bounds.py c5.py missed.py post.sh spacing.py test_process.py controls.py crossed.py process-sources.json timing-sources.json rebuild-inputs.txt "$work/a/"
(cd "$work/a" && bash post.sh)
```
