# sourcing · prefer b pending system evidence

cached JLCPCB snapshots, 2026-12-18 pacific. exact code search / detail times and stock; usd each for five boards, one controller each. both Extended, SMT Assembly (`smtWeld`), Economic and Standard. manufacturer, model, package, code and all six price bands matched within each pair.

- a · CHIPSEA `CSU32M11-SOP16` [C914983](https://jlcpcb.com/partdetail/C914983), SOP-16. 11:22:24 / 11:22:33, 125 / 125. $0.3272 (1–49).
- b · WCH(Jiangsu Qin Heng) `CH32X035G8R6` [C49118551](https://jlcpcb.com/partdetail/C49118551), QSOP28. 10:49:29 / 10:49:32, 903 / 903. $0.5387 (1–9). supersedes earlier 960 in `bom/stage-1-r1/core-bom.csv`.

body comparison: b 9.9 × 3.9 = 38.61 mm²; a 9.90 × 3.90 = 38.6100 mm²; a minus b = +0.0000 mm². nominal or midpoint dimensions, excluding leads, lands and clearance. no demonstrated board-area or placement saving.

a saves $0.2115 per controller ($1.0575 for five), before support parts, assembly fees and programming. stock not reserved. factory placement does not establish programming, fit or net savings. retain independent interruption and all protections.

evidence: `bom/commercial-510-01/factory/` (C914983 JSON pair, findings, linked chipsea manual table 7-2 p134 and table 9-1); `bom/component-screen-01/mcu/findings.md`, prior `cart-sourcing-3Mx2PIte/mcu/` C49118551 search/detail JSON and `regulator/ch32x035.txt` package table.
