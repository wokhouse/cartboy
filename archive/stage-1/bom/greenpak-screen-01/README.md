# 1s · two programmable logic packages · desk study only

**not an assembly option.** no hardware, compilation, configuration image, layout or safety approval. keep the battery and heater disconnected. run `python3 -B study.py` here. the script verifies the 1s board and simulation hashes and rewrites the three csv tables. no layout files change.

## candidate for a logic fit check

one SLG46824G per channel. replace A: U10 U13 U27 U29, B: U11 U14 U28 U30 and split U38 and U40 between the two chips. retain U36/U37 and U31/U39 as drawn. this is ten existing logic packages versus two proposed, not a net placement count or savings estimate. leave the controller, draw conditioning, two wait timers, charge controls and power stages unchanged. no new level selection behavior is claimed.

per chip: eleven inputs, four outputs, five state bits. the TSSOP-20 has thirteen bidirectional pins and two output-only pins besides the programming interface (renesas rev 3.20 §§2.2,5.2–5.4). all fifteen would be occupied. DFF4–8 are possible state resources; the equations use three three-input functions, two two-input functions (clear and stop) and an inversion. this is a resource count, not proof of routability. check configuration access, address straps, blank and programming states, output defaults, startup, both supplies, support parts and clear timing before claiming a fit. do not give an application processor write access to the two safety roles.

## checks and rejections

compare steady-state gate equations, data, clocks, clear and inversion to the pinned 1s pin model. conservative: 65,536 combinations per channel. this includes arbitrary state bits. no timing proof. fault tests reuse the original settled 1s model with outputs grouped according to the proposed package boundaries; these are not simulations of renesas silicon. post-release faults force all visible outputs of one chip to each binary vector. transient recovery restores the reference model's state, not arbitrary hidden fault state. timer values are illustrative model inputs, not component guarantees. `11` means both commands requested, not measured current. `10` and `01` are not off.

- `conservative.csv`: 896 cases without a full wait or new grant: 672 `00`, 112 `10`, 112 `01`, zero `11`. separate unchanged U20/U23 control: eight `11` in 448 negative cases. this is a subset of the existing 1s screen, not additional failures. example: U20 pins 3/6/8/11 fixed to 0010 with ARM-low mask 01, then restore and grant. one RUN reads low despite the corresponding ARM remaining high.
- `faults.csv`: reject moving WAIT into the same package as STOP. four `11` in 224 negative cases. example: after a valid use and release, A stuck at STOP/GUARD/WAIT = 101. A's timer completes early. 15 ms of disarm completes B's 12 ms wait but falls short of A's 28 ms requirement. both report done. a fresh grant and draw bring `10` to `11`. the external-wait control has zero `11` in 112 negative cases.
- `split.csv`: reject repacking QUIET and WAIT with the remaining observer gates at U31/U39. either repacked chip can imitate the wait and retain permission for a fresh grant. each gave four `11` in 224 negative cases. original U31/U39/U36/U37 controls each gave zero in the same timing sweep. distinguish these from the separate ARM masking screen.

sources: [assembly listing](https://jlcpcb.com/partdetail/C3272900) · [renesas datasheet](https://www.renesas.com/en/document/dst/slg46824-datasheet) · [programming guide](https://www.renesas.com/en/document/mat/system-programming-guide-slg468246) · [1s holds](../../layout/stage-1-s/README.md)
