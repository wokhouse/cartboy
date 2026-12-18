# commercial 510 comparison · 18 dec 2026

Use Sandwave for the interface and Ziva Pro for diagnostics, not as electrical specifications. Separate desired behavior from the implementation in 1s. The original Palm photos do not give a total component count. No confirmed MCU marking on the target draw-only products. No demonstrated safety equivalence, approved design, or physical tests.

- [model matrix](parity/matrix.csv) · [manual evidence](parity/findings.md)
- [basic teardown](simple/findings.md) · [display teardown](screen/findings.md)
- [fixed controllers](asic/findings.md) · [programmable silicon](programmable/findings.md) · [puff switches](puff/findings.md)
- [measurements](electrical/findings.md) · [standards](standards/findings.md)
- [assembly](factory/findings.md): C914983 has 125 in both snapshots. Additional exact AK1008Q20-A3 query had zero matches; AK1008 returned unrelated parts. See factory JSON. No demonstrated programming path for either integrated candidate in this project.

Compare one dedicated MCU plus signal-output puff switch against a programmable integrated controller. Keep independent physical protection and game isolation. Require a usable toolchain, pin budget and whole-circuit placement count before changing controller. A voltage label alone cannot establish regulated output. Separate startup, timeout, retry, short, thermal and charge-inhibit evidence from UI claims. Do not credit savings before a complete comparison. Reports archived with selected data only; references to local images, PDFs and scripts refer to original research scratch, not bundled materials.
