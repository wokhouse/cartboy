prefer forced switching for validation. archived TI TPS63031 §7.5 and TPS3808 §6.6 (cart-sourcing-3Mx2PIte/power; bom/component-screen-01/power/findings.md item 7): conservative rising threshold 3.07 × 1.015 × 1.025 = 3.194 V. prior power-save floor 3.201 V leaves just 7 mV. PS/SYNC high raises the specified floor to 3.267 V, leaving 73 mV under table conditions. neither proves startup or transient margin. check standby penalty, effective capacitance, cold start through charger SYS, ripple, routing drops and load steps.

hold reset qualification: verify falling threshold and assertion latency against every receiver, release with actual MCU filter, probe and debug loading, and locked recovery without retry. use programmer RESET_N access; MCU support elsewhere. independent charge and load paths must default off even below supervisor validity. reset is not maintained interruption.

JLC references stale (Dec 17–18 2026); recheck before release. desk selection only; no power or orders.
