# 08E / footprint evidence

Page numbers count PDF pages from one. Hashes identify the source copies used for this study. The local library contains trial geometry, not a supplier release.

| Site | Drawing and decision | SHA-256 |
|---|---|---|
| U14 | [TPS22917](https://www.ti.com/lit/ds/symlink/tps22917.pdf) pp. 4–7, 27–28. DBV0006A, 0.95 pitch, 2.60 row spacing, 1.10 × 0.60 lands. CT open and QOD tied to output. | `9e428109074d48937f40f0d93237440cfaef04f8fa2d7852ae61d8fa7728ddf3` |
| U13 | [TPS2116](https://www.ti.com/lit/ds/symlink/tps2116.pdf) pp. 3, 10, 23–24. DRL0008A, 0.50 pitch, 1.48 row spacing, 0.67 × 0.30 lands. MODE and PR1 low select the higher input, not unconditional USB priority. | `5babd88afb84e2e65c9c0da23b75f85758c0c730e34102a0fb746ac9573ed1d5` |
| R32 | [RALEC IE-SP-060](https://datasheet.lcsc.com/datasheet/pdf/d616a12203285cb003f0b8dd50e57dde.pdf?productCode=C304388) p. 22, 2512 / 2 W / 4.1–75 mΩ. Each land measures 2.11 × 3.68 with a 3.18 gap. | `e3e016cf625843e04084d70773804619ef23e933e62a9a41018bc62fb716f48e` |
| U1 | [TPS62827A](https://www.ti.com/lit/ds/symlink/tps62827a.pdf) pp. 33–34. DMQ0006A. Pins 4–6 retain 1.00 × 0.20 paste, not the example copper width. | `8a309f2a40486a380242d3f178eb4bda3ef4dca3deca647fa82f763d14866f63` |
| U5 | [BQ25185](https://www.ti.com/lit/ds/symlink/bq25185.pdf) pp. 30–31. DLH0010A. Ten 0.50 × 0.20 paste apertures, one 0.85 × 1.38 centre window. Copper differs from the example. | `c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684` |
| U6 | [TPS63031](https://www.ti.com/lit/ds/symlink/tps63031.pdf) pp. 25–26. DSK0010A. Two 1.13 × 0.89 windows at ±0.55. | `7332b6b39605281419571ff4564e6bda5217dbaa2458b77b130bb81956d20a54` |
| U7 | [TPS22965](https://www.ti.com/lit/ds/symlink/tps22965.pdf) pp. 30–31. DSG0008A. Two 0.90 × 0.70 windows at ±0.45. | `3300eef743d7871f96c752227ae8f958006a902123ce2df351cf0772ec95a7e1` |

Dimensions use millimetres. The [03c project](../route-03/README.md) supplies the other base patterns and illustrative bodies. The [07 schematic](../../../schematic/stage-2a/rearm-07/README.md) supplies symbol templates, not wiring. The component models for `U13`, `U14` and `R32` are local package approximations. The visual map uses each placement boundary with a small inset for legibility.
