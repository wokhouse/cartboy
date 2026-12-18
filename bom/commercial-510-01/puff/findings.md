# puff | what a round can hides

no exact capsule-to-510 match found. no physical teardown or legible sensor marking established diaphragm construction, supplier, reset or independent interruption in a named 510. do not infer any of these from shape or pin count.

## commercial evidence

- the vaping vibe review hosted by ccell (palm pro, opening paragraph) reports 510 auto-draw, adjustable airflow, three voltage settings **and preheat**; not evidence of regulation or the required no-preheat behavior.[5]
- hamilton devices, automatic vs manual and puff instructions: air passes through the battery; excess suction can drive oil into the cartridge chimney and clog it. no port drawing or pressure transfer measurement.[7]
- weaker: discount vape pen, paragraph naming palm and m3 plus, attributes unintended firing to condensate, oil or debris in the pressure channel. retailer troubleshooting, not a confirmed failure analysis or electrical reset specification.[6]

## supplier evidence, not identified 510 parts

- xingang ECM table, Ø6 × 2.5 mm: TN6025NOPN-XX is two-pin capacitive; TN6025ECPN-XX is three-pin digital with no load specified. even TN6025ETPN-XX is called digital but lists three pins, −100 to −300 Pa, constant 3.6 V and 1.5 Ω. treat that as a load-control lead, not a logic pin specification. LED, protection, charging, oil-proof and anti-self-start claims are family-level; no exact suffix sheet, oil protocol or demonstration of a complete standalone system found.[1]
- etek ET601/603, ordering table, over-absorption and electrical characteristics: detector IC, not capsule. ET601BHB high-level versus ET601BFB frequency; timeout stops **signal**, tTO 13/15/17 s at 4.2 V. no verified release-before-restart guarantee.[3]
- pinteng PT8087 v1.3, SW/OUT description and TBLOW: capacitance threshold raises logic output; power-on and low-voltage reset. 8 s is reverse-blow rejection, not draw cutoff.[8]
- svsens ML-0625-RPGB-EC01 v1.0 pp. 1–5 deliberately mimics a round 6 mm capsule with MEMS plus ASIC. pin 3 G drives MCU, normally low, high on draw; −300 to −100 Pa start, TOP_MAX **typical** 14 s, normal mode directly at power-up. reset reliability claim is not a held-draw startup sequence. humidity and salt tests do not establish oil tolerance.[2]
- hotchip MS2203AB-M08 description and pin table: MEMS plus detection IC, switch output, 2.7 × 1.8 mm surface mount. same functional class as a logic can, not pneumatic interchangeability.[4]

## inference for parity

choose by output contract, not appearance. a signal switch leaves regulation and interruption elsewhere. a fixed-output controller does not demonstrate three selectable regulated levels. grant neither independent shutoff credit. unresolved: pressure reference and seals, oil ingress, blocked vent, release hysteresis, timeout under sustained suction, brownout with suction held, stuck output and fresh idle rearm.

## Sources

[1] http://www.xingangsd.com/enproduct/index_23.html
[2] http://www.svsens.com/uploads/ueditor/20220314/8c1b2ccc90a7a44f08c935aaa3813979.pdf
[3] https://www.etekmicro.com/wp-content/uploads/2025/09/ET601BFB.pdf?v=1761014305
[4] https://hotchiptech.com/ms2203ab-m08
[5] https://www.ccell.com/guides/ccell-palm-pro-review
[6] https://discountvapepen.com/cart-battery-keeps-firing
[7] https://hamiltondevices.com/educational/auto-draw-510-battery-vs-manual
[8] http://pintengtech.com/upload/202504/29/PT8087%E8%A7%84%E6%A0%BC%E4%B9%A6V1.3.pdf
