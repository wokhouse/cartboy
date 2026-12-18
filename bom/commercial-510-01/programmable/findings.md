# programmable controllers — evidence boundary

no verified pairing of a programmable vape-specific chip, publicly usable development tools and an identified draw-only 510 battery. no defensible fitted or reference placement count. no evidence that access is exclusively factory-only either.

- physical 510 evidence: the 2012 eGo 510 autopsy (paragraph beginning “Dentro”) describes a button and an unmarked processor; the author's PIC suggestion is speculation, not an identification.[3]
- champic manufacturer matrix, rows JSC0831 / JSC0837: DFN16 4×4, ≥0.8 Ω, no load expansion, selectable charging current, no puff while charging, color LED and programmable child lock using flow or VCC events; JSC0837 advertises more precise battery indication.[1]
- JSC0831 names JSC8P153; its standalone specification §1.1 lists one-time programmable 1K×16 and two 8-bit PWM channels.[1][5]
- JSC0837 names JSC8P002; standalone row lists 2K ROM, seven 12-bit ADC channels, op amp, complementary PWM and low-voltage detection/reset.[1][6]
- do not transfer standalone pin access to the combined package. neither a programmer, compiler, public programming specification, complete external circuit nor independent cutoff verified for either. the charging restriction is behavior, not proof of a hard interlock.

## strongest integrated alternative

guangdong zhianxin AK1008Q20-A3: manufacturer datasheet cover, §§1–2 and 7.8 advertise 4K×14 reprogrammable memory, pressure detection, analog front end, internal power switch, charger, resistance monitoring, dry/low-resistance detection and hardware voltage, effective-value or power control; CBD is an application claim, not a teardown.[4]

fig. 1 labels ADC and undervoltage, overcurrent, thermal and short-circuit protections; features list selectable puff timeout. §§2.2–2.3 expose PB0/VPP, PB1/ICSPDAT and PB2/ICSPCLK; §7 documents software behavior.[4]

no compatible programmer model, public compiler package or end-to-end demonstration verified. pin names alone do not establish PIC tool compatibility. §18 fig. 28 (contents p. 88) is the relevant reference circuit; extraction returned caption only and direct PDF retrieval gave 403, so no passive count.[4]

## public tools, different product class

Hayati Pro Ultra teardown, README “SWD, or not”: author identifies Puya PY32C642F15 and reports programming via Pico/debug interface and pyOCD using a different target description; Blink Makefile specifies arm-none-eabi-gcc.[2][7]

this proves a public example exists, not that this is a vape-specific integrated controller or a 510 implementation. not independently flashed. sinhmicro SS80-series pages were inaccessible to extraction; no tool compatibility credited.

engineering inference: integrated sensing, charging and switching explain how packages can disappear. no source here demonstrates independent interruption after a shorted power switch, three regulated levels across battery discharge, idle-only selection, no preheat or game isolation. credit no removals.

## Sources

[1] https://www.champic.com.cn/kbczgldzykzdl
[2] https://github.com/grahamwhaley/py32c642_vape
[3] https://sfogobenefico.blogspot.com/2012/02/ego-501-battery-autopsia.html
[4] https://www.gdzhianxin.com/uploadfile/file/20260319/1773911188451935.pdf
[5] https://www.champic.com.cn/8_bit_risc_gpio/82.html
[6] https://www.champic.com.cn/8_bit_risc_ad
[7] https://raw.githubusercontent.com/grahamwhaley/py32c642_vape/HEAD/Examples/Blink/Makefile
